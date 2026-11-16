#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare the FSI force export of two runs of the same case.

Run A is the area-uniform export, run B the pressure-weighted export
(`fsi { forceDistribution areaUniform|pressure; }`), as produced by
`validation/fsi-smoke/scripts/slurm/iea-smoke.slurm` into `<out>/uniform` and
`<out>/pressure`. Both runs must carry the same case, so the same solid nodes.

Inputs per run directory
------------------------
* `solid-trace.dat` (dummy solid): `# step mesh point Fx Fy Fz ux uy uz x y z`,
  force in N, global frame, x y z = node coordinates. The step compared is the
  last *complete* one (every point of the mesh present) in both runs, or
  `--step`.
* `postProcessing/bladeSurface/<owner>.surface.csv` (station CSV). Only the
  pressure run has `pivot_x..z`, `mx..mz`: pivots and element order are taken
  from it (the uniform run is used when it has them and the pressure run has
  not). The CSV time block of a step is the one whose time is nearest to the
  `# t` of the same step in `fsi-trace-blade<i>.dat` (same block rank); with no
  fluid trace it is the block of the same rank (step index among the trace
  steps, clamped to the last block). The CSV is read with
  `check_coupling.read_station_csv` (imported, not duplicated), and nodes are
  assigned to elements with `check_coupling.assign_patches` (nearest pivot
  along the span).

Outputs
-------
1. per element: force sum of the exported nodes in each run (and the max
   relative difference to the uniform run), moment about the element pivot in each run, the
   pressure CSV moment (the constraint) and the residual of the pressure
   export against it (relative to max(|csv|, sum|r x F|));
2. spanwise torsion: per element the span component of
   sum((x - p) x F), p on the pitch axis (line through the root-most pivot,
   direction span), both runs; its cumulative from tip to root (blade torsion
   at the inboard side of each element); difference pressure - uniform,
   absolute and relative to the max |cumulative torsion| of both runs;
3. totals: force and moment about `--origin` in both runs, moment difference,
   root torsion.

4. Summary: median / max / worst element of the force difference, of the
   pressure moment residual against the CSV constraint and of the cumulative
   torsion difference; elements that used the Cp table vs the fallback (counted
   per reason from the pressure CSV `cp_used`, `cp_reason`).

Frame: the dummy solid keeps the reference coordinates while a spinning rotor
turns the fluid cloud and the CSV pivots, so the node positions are taken from
the fluid trace `fsi-trace-blade<i>.dat` of the same step (the cloud is the
solid's, 1:1) when it exists in the run, else from the solid trace. The node
partition is by the nearest pivot along the span, a vertex partition: the CSV
patches are partitioned by face centroids, so the per-element numbers differ
at the patch edges (the cumulative torsion does not accumulate that error).

Span: root -> tip principal direction of the node cloud unless `--span` is
given (oriented away from `--origin`). Read-only on both run directories.

Exit codes: 0 success, 2 bad input (missing files, no common step, no pivots).

Usage:
    compare_fsi_exports.py UNIFORM_DIR PRESSURE_DIR [--origin x,y,z]
        [--axis x,y,z] [--span x,y,z] [--root x,y,z] [--step N] [--blade I]
        [--mesh NAME] [--csv FILE]
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_CC = HERE.parent / "fsi-smoke" / "scripts" / "check_coupling.py"


class InputError(Exception):
    """Bad input: reported as `compare_fsi_exports: <msg>`, exit code 2."""


def _load_check_coupling():
    spec = importlib.util.spec_from_file_location("fsi_check_coupling_cfe", _CC)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


check = _load_check_coupling()

vsub, vadd, vdot, vcross, vnorm = (check.vsub, check.vadd, check.vdot,
                                   check.vcross, check.vnorm)


def vscale(a, s):
    return tuple(x * s for x in a)


def unit(a, what):
    n = vnorm(a)
    if n == 0.0:
        raise InputError(f"{what} is a zero vector")
    return vscale(a, 1.0 / n)


def read_trace(run: Path, mesh: str):
    """{step: [(F, position)]} in point order from solid-trace.dat."""
    f = run / "solid-trace.dat"
    if not f.is_file():
        raise InputError(f"{f} not found")
    out: dict = {}
    for line in f.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        v = line.split()
        if v[1] != mesh:
            continue
        if len(v) < 12:
            raise InputError(f"{f}: no x y z columns for mesh {mesh}")
        out.setdefault(int(v[0]), {})[int(v[2])] = (
            tuple(float(x) for x in v[3:6]), tuple(float(x) for x in v[9:12]))
    if not out:
        raise InputError(f"{f}: no rows for mesh {mesh}")
    return {s: [pts[i] for i in sorted(pts)] for s, pts in out.items()}


def complete_steps(trace):
    n = max(len(v) for v in trace.values())
    return {s for s, v in trace.items() if len(v) == n}


def principal_direction(points, origin):
    """Root -> tip principal axis of the node cloud (power iteration)."""
    n = len(points)
    c = tuple(sum(p[i] for p in points) / n for i in range(3))
    d = [vsub(p, c) for p in points]
    cov = [[sum(q[i] * q[j] for q in d) for j in range(3)] for i in range(3)]
    v = (1.0, 0.7, 0.4)  # generic start, not an eigenvector of symmetric clouds
    for _ in range(500):
        w = tuple(sum(cov[i][j] * v[j] for j in range(3)) for i in range(3))
        nw = vnorm(w)
        if nw == 0.0:
            raise InputError("node cloud has no extent: cannot derive the span")
        v = vscale(w, 1.0 / nw)
    if vdot(v, vsub(c, origin)) < 0.0:
        v = vscale(v, -1.0)
    return v


def fluid_block(run: Path, blade: int, rank: int):
    """(time, positions) of block `rank` of the fluid trace, or None."""
    f = run / f"fsi-trace-blade{blade}.dat"
    if not f.is_file():
        return None
    blocks = check.read_fluid_trace(f)
    if rank >= len(blocks):
        return None
    return blocks[rank][0], blocks[rank][1]


def station_rows(run: Path, blade: int, rank: int, time=None):
    """[(pivot, moment, cp_used, cp_reason)] per element of one CSV time block.

    The block is the one nearest to `time` when given, else the block of the
    same `rank` (clamped). Returns None when there is no usable CSV.
    """
    d = run / "postProcessing" / "bladeSurface"
    if not d.is_dir():
        return None
    elems = check.read_station_csv(d, blade, 1.0)
    if not elems:
        return None
    first = elems[sorted(elems)[0]]
    if time is not None:
        j = min(range(len(first)), key=lambda q: abs(first[q][0] - time))
    else:
        j = min(rank, len(first) - 1)
    used: dict = {}
    reasons: dict = {}
    f = next((x for x in sorted(d.glob("*.csv"))
              if x.name.endswith(f"blade{blade}.surface.csv")), None)
    if f is not None:
        with f.open() as fh:
            rd = csv.DictReader(fh)
            if rd.fieldnames and "cp_used" in rd.fieldnames:
                seen: dict = {}
                for r in rd:
                    k = seen.get(r["time"], 0)
                    seen[r["time"]] = k + 1
                    if abs(float(r["time"]) - first[j][0]) <= 1e-9 * max(1.0, abs(first[j][0])):
                        used[k] = int(float(r["cp_used"]))
                        reasons[k] = r.get("cp_reason", "")
    rows = []
    for k in sorted(elems):
        row = elems[k][min(j, len(elems[k]) - 1)]
        rows.append((row[1], row[3], used.get(k), reasons.get(k)))
    return rows


def sums(points, forces, about):
    fs = (0.0, 0.0, 0.0)
    ms = (0.0, 0.0, 0.0)
    scale = 0.0
    for p, f in zip(points, forces):
        m = vcross(vsub(p, about), f)
        fs, ms, scale = vadd(fs, f), vadd(ms, m), scale + vnorm(m)
    return fs, ms, scale


def compare(uniform: Path, pressure: Path, origin=(0.0, 0.0, 0.0),
            axis=(1.0, 0.0, 0.0), span=None, root=None, step=None,
            blade=1, mesh=None):
    mesh = mesh or f"Blade{blade}-Solid"
    for d in (uniform, pressure):
        if not Path(d).is_dir():
            raise InputError(f"run directory {d} not found")
    tu, tp = read_trace(Path(uniform), mesh), read_trace(Path(pressure), mesh)
    common = complete_steps(tu) & complete_steps(tp)
    if step is None:
        if not common:
            raise InputError("no common complete step in the two solid traces")
        step = max(common)
    elif step not in common:
        raise InputError(f"step {step} is not a complete step present in both runs")
    rank = sorted(tu).index(step)

    fu = [f for f, _ in tu[step]]
    fp = [f for f, _ in tp[step]]
    pos = [p for _, p in tu[step]]
    if len(fp) != len(fu) or any(vnorm(vsub(a, b[1])) > 1e-9 * (1.0 + vnorm(a))
                                 for a, b in zip(pos, tp[step])):
        raise InputError("the two runs do not export the same node set")

    # spinning rotor: the fluid cloud (and the CSV pivots) at the step time,
    # not the solid's reference coordinates
    t_step = None
    for run in (Path(pressure), Path(uniform)):
        fb = fluid_block(run, blade, rank)
        if fb is not None and len(fb[1]) == len(pos):
            t_step, pos = fb[0], [tuple(q) for q in fb[1]]
            break

    srows = (station_rows(Path(pressure), blade, rank, t_step)
             or station_rows(Path(uniform), blade, rank, t_step))
    if not srows:
        raise InputError("no station CSV with pivot_x..z/mx..mz found in "
                         "<run>/postProcessing/bladeSurface (pressure export "
                         "needed for the element pivots)")
    has_moment = srows[0][1] is not None

    origin = tuple(origin)
    axis = unit(axis, "--axis")
    span = unit(span, "--span") if span is not None else principal_direction(pos, origin)
    srows.sort(key=lambda r: vdot(r[0], span))
    pivots = [r[0] for r in srows]
    idx = check.assign_patches(pos, pivots)
    p_axis = tuple(root) if root is not None else pivots[0]

    elements = []
    for k, piv in enumerate(pivots):
        sel = [i for i in range(len(pos)) if idx[i] == k]
        pts = [pos[i] for i in sel]
        eu, mu, su = sums(pts, [fu[i] for i in sel], piv)
        ep, mp, sp = sums(pts, [fp[i] for i in sel], piv)
        _, tou, _ = sums(pts, [fu[i] for i in sel], p_axis)
        _, top, _ = sums(pts, [fp[i] for i in sel], p_axis)
        e = {"element": k, "nodes": len(sel), "pivot": piv,
             "force_uniform": eu, "force_pressure": ep,
             "force_rel_diff": vnorm(vsub(ep, eu)) / max(vnorm(eu), 1e-300),
             "moment_uniform": mu, "moment_pressure": mp,
             "torsion_uniform": vdot(tou, span), "torsion_pressure": vdot(top, span)}
        if has_moment:
            mc = srows[k][1]
            res = vnorm(vsub(mp, mc))
            e.update(moment_csv=mc, residual_abs=res,
                     residual_rel=res / max(vnorm(mc), sp, 1e-300))
        else:
            e.update(moment_csv=None, residual_abs=None, residual_rel=None)
        elements.append(e)

    cu = cp_ = 0.0
    for e in reversed(elements):  # tip -> root
        cu += e["torsion_uniform"]
        cp_ += e["torsion_pressure"]
        e["cum_uniform"], e["cum_pressure"] = cu, cp_
        e["cum_diff"] = cp_ - cu
    cmax = max([abs(e[k]) for e in elements
                for k in ("cum_uniform", "cum_pressure")] + [1e-300])
    for e in elements:
        e["cum_diff_rel"] = e["cum_diff"] / cmax

    Fu, Mu, _ = sums(pos, fu, origin)
    Fp, Mp, _ = sums(pos, fp, origin)
    totals = {"force_uniform": Fu, "force_pressure": Fp,
              "moment_uniform": Mu, "moment_pressure": Mp,
              "moment_diff": vsub(Mp, Mu),
              "axis_moment_uniform": vdot(Mu, axis),
              "axis_moment_pressure": vdot(Mp, axis),
              "root_torsion_uniform": elements[0]["cum_uniform"],
              "root_torsion_pressure": elements[0]["cum_pressure"]}
    return {"step": step, "mesh": mesh, "span": span, "pitch_axis_point": p_axis,
            "origin": origin, "axis": axis, "elements": elements,
            "max_force_rel_diff": max(e["force_rel_diff"] for e in elements),
            "totals": totals, "summary": summarise(elements, srows)}


def _stat(elements, key):
    """(median, max, element of the max) of elements[key] (None values skipped)."""
    vals = [(e[key], e["element"]) for e in elements if e[key] is not None]
    if not vals:
        return None, None, None
    mx = max(vals)
    return statistics.median(v for v, _ in vals), mx[0], mx[1]


def summarise(elements, srows):
    s = {"elements": len(elements)}
    for key, name in (("force_rel_diff", "force_rel_diff"),
                      ("residual_rel", "residual_rel"),
                      ("cum_diff_rel", "cum_diff_rel")):
        if key == "cum_diff_rel":
            vals = [{"element": e["element"], key: abs(e[key])} for e in elements]
        else:
            vals = elements
        med, mx, who = _stat(vals, key)
        s[f"{name}_median"], s[f"{name}_max"], s[f"{name}_max_element"] = med, mx, who
    used = [r[2] for r in srows]
    known = [u for u in used if u is not None]
    s["table_elements"] = sum(1 for u in known if u == 1)
    s["fallback_elements"] = sum(1 for u in known if u != 1)
    reasons: dict = {}
    for r in srows:
        if r[2] is not None and r[2] != 1:
            reasons[r[3]] = reasons.get(r[3], 0) + 1
    s["fallback_reasons"] = reasons
    s["table_known"] = bool(known)
    return s


def _v(a):
    return "(" + ", ".join(f"{x:.6e}" for x in a) + ")"


def report(res) -> str:
    L = [f"compare_fsi_exports: mesh {res['mesh']} step {res['step']}, "
         f"span {_v(res['span'])}, pitch axis through {_v(res['pitch_axis_point'])}",
         "", "Per element (force N, moment N m about the element pivot)"]
    for e in res["elements"]:
        L.append(f"  element {e['element']} ({e['nodes']} nodes) pivot {_v(e['pivot'])}")
        L.append(f"    force   uniform {_v(e['force_uniform'])} pressure "
                 f"{_v(e['force_pressure'])} rel diff {e['force_rel_diff']:.3e}")
        L.append(f"    moment  uniform {_v(e['moment_uniform'])} pressure "
                 f"{_v(e['moment_pressure'])}")
        if e["moment_csv"] is not None:
            L.append(f"    CSV moment (constraint) {_v(e['moment_csv'])} residual "
                     f"|pressure - CSV| {e['residual_abs']:.3e} "
                     f"(rel {e['residual_rel']:.3e})")
        else:
            L.append("    CSV moment (constraint): columns mx..mz absent")
    L.append(f"max force rel diff {res['max_force_rel_diff']:.3e}")
    L += ["", "Spanwise torsion about the pitch axis (N m), cumulative tip -> root",
          "  elem  torsion_uniform  torsion_pressure  cum_uniform   cum_pressure  "
          "cum_diff(p-u)  rel"]
    for e in res["elements"]:
        L.append(f"  {e['element']:4d}  {e['torsion_uniform']:15.6e}  "
                 f"{e['torsion_pressure']:16.6e}  {e['cum_uniform']:12.6e}  "
                 f"{e['cum_pressure']:12.6e}  {e['cum_diff']:13.6e}  "
                 f"{e['cum_diff_rel']:.3e}")
    sm = res["summary"]
    L += ["", "Summary"]
    L.append(f"  force rel diff uniform vs pressure: median {sm['force_rel_diff_median']:.3e}, "
             f"max {sm['force_rel_diff_max']:.3e} (element {sm['force_rel_diff_max_element']})")
    if sm["residual_rel_max"] is not None:
        L.append(f"  residual vs CSV moment (constraint): median {sm['residual_rel_median']:.3e}, "
                 f"max {sm['residual_rel_max']:.3e} (element {sm['residual_rel_max_element']})")
    L.append(f"  |cumulative torsion difference| rel: median {sm['cum_diff_rel_median']:.3e}, "
             f"max {sm['cum_diff_rel_max']:.3e} (element {sm['cum_diff_rel_max_element']})")
    if sm["table_known"]:
        n = sm["table_elements"] + sm["fallback_elements"]
        L.append(f"  table elements {sm['table_elements']} of {n} "
                 f"({100.0 * sm['table_elements'] / n:.1f} %), fallback "
                 f"{sm['fallback_elements']} {sm['fallback_reasons']}")
    t = res["totals"]
    L += ["", f"Totals (moments about origin {_v(res['origin'])})",
          f"  force   uniform {_v(t['force_uniform'])} pressure {_v(t['force_pressure'])}",
          f"  moment  uniform {_v(t['moment_uniform'])} pressure {_v(t['moment_pressure'])}",
          f"  moment difference (pressure - uniform) {_v(t['moment_diff'])}",
          f"  axis moment uniform {t['axis_moment_uniform']:.6e} pressure "
          f"{t['axis_moment_pressure']:.6e}",
          f"  root torsion uniform {t['root_torsion_uniform']:.6e} pressure "
          f"{t['root_torsion_pressure']:.6e}"]
    return "\n".join(L)


CSV_COLUMNS = ["element", "nodes", "force_rel_diff", "residual_abs", "residual_rel",
               "torsion_uniform", "torsion_pressure", "cum_uniform", "cum_pressure",
               "cum_diff", "cum_diff_rel"]


def write_csv(res, path: Path):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(CSV_COLUMNS)
        for e in res["elements"]:
            w.writerow(["" if e[c] is None else e[c] for c in CSV_COLUMNS])


def vec(text):
    try:
        v = tuple(float(x) for x in text.split(","))
    except ValueError:
        v = ()
    if len(v) != 3:
        raise argparse.ArgumentTypeError("expected x,y,z")
    return v


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("uniform", type=Path)
    ap.add_argument("pressure", type=Path)
    ap.add_argument("--origin", type=vec, default=(0.0, 0.0, 0.0))
    ap.add_argument("--axis", type=vec, default=(1.0, 0.0, 0.0))
    ap.add_argument("--span", type=vec, default=None)
    ap.add_argument("--root", type=vec, default=None,
                    help="point on the pitch axis (default: root-most pivot)")
    ap.add_argument("--step", type=int, default=None)
    ap.add_argument("--blade", type=int, default=1)
    ap.add_argument("--mesh", default=None)
    ap.add_argument("--csv", type=Path, default=None)
    a = ap.parse_args(argv)
    try:
        res = compare(a.uniform, a.pressure, a.origin, a.axis, a.span, a.root,
                      a.step, a.blade, a.mesh)
    except InputError as exc:
        print(f"compare_fsi_exports: {exc}", file=sys.stderr)
        return 2
    print(report(res))
    if a.csv is not None:
        write_csv(res, a.csv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
