#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Uniform vs pressure force export of two fem-shell-contract runs, in the body frame f.

Femshell runs (`CONTRACT=femshell`, iea-smoke.slurm) write the solid trace with
the body-frame force `Fb = (Q(th) R_1)^T F_G` at the reference coordinates of
frame f (solid-trace.dat, 19 columns), while the station CSV pivots and moments
are global. This tool brings the pivots and CSV moments into frame f by a rigid
fit and then reuses the per-element machinery of `validation/tools/
compare_fsi_exports.py` (imported, not duplicated): moment about the element
pivot, spanwise torsion about the pitch axis, residual against the CSV moment
constraint, table/fallback counts.

Frame fit: the pressure run must carry `writeNodePerf true` on its blades
(prepare_iea_case.sh BLADE_ENTRIES); `<owner>_nodes.csv` holds the placed face
centroids (global) in the order of the blade surface faces, i.e. the STL triangle
order. The rigid map frame f -> global at the compared time is the Kabsch fit of
the STL triangle centroids (frame f) to them; its rms/max residual is printed
(it includes the elastic displacement, tiny for the dummy solid).

--copy-check also compares the face centroids of blades 2 and 3 with blade 1:
with `deformationFrom blade1` blades 2/3 are rigid copies of the deformed
blade 1, so the rigid fit residual must stay far below the largest nodal
displacement of the step (it would equal it for an undeformed copy).

    compare_femshell_exports.py UNIFORM_DIR PRESSURE_DIR [--stl FILE]
        [--hub-radius M] [--step N] [--force-lag N] [--blade I] [--csv FILE]
        [--copy-check]

Exit codes: 0 success, 2 bad input.
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_CFE = HERE.parent.parent / "tools" / "compare_fsi_exports.py"
_CC = HERE / "check_coupling.py"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cfe = _load(_CFE, "cfe_for_femshell")
check = cfe.check
InputError = cfe.InputError


def read_stl_centroids(path: Path) -> np.ndarray:
    """Triangle centroids of an ASCII STL, in file order."""
    text = path.read_text()
    v = np.array([[float(x) for x in m.groups()] for m in re.finditer(
        r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", text)])
    if len(v) == 0 or len(v) % 3:
        raise InputError(f"{path}: no ASCII STL triangles")
    return v.reshape(-1, 3, 3).mean(axis=1)


def read_node_block(run: Path, blade: int, time: float):
    """(time, positions Nx3) of the `_nodes.csv` block nearest to `time`."""
    d = run / "postProcessing" / "bladeSurface"
    f = next((x for x in sorted(d.glob("*_nodes.csv"))
              if x.name.endswith(f"blade{blade}.surface_nodes.csv")), None)
    if f is None:
        raise InputError(f"{d}: no blade{blade}.surface_nodes.csv (needs writeNodePerf true)")
    blocks: dict = {}
    with f.open() as fh:
        for r in csv.DictReader(fh):
            blocks.setdefault(float(r["time"]), []).append(
                (float(r["x"]), float(r["y"]), float(r["z"])))
    t = min(blocks, key=lambda q: abs(q - time))
    return t, np.array(blocks[t])


def kabsch(src: np.ndarray, dst: np.ndarray):
    """R, t with dst ~ src R^T + t (least squares), and per-point residuals."""
    cs, cd = src.mean(axis=0), dst.mean(axis=0)
    h = (src - cs).T @ (dst - cd)
    u, _, vt = np.linalg.svd(h)
    d = np.sign(np.linalg.det(vt.T @ u.T))
    r = vt.T @ np.diag([1.0, 1.0, d]) @ u.T
    t = cd - r @ cs
    res = np.linalg.norm(src @ r.T + t - dst, axis=1)
    return r, t, res


def station_csv_block(run: Path, blade: int, time: float):
    """Per element dict(force, used, reason, kappa, kappa_q) of the CSV block nearest `time`."""
    d = run / "postProcessing" / "bladeSurface"
    f = next((x for x in sorted(d.glob("*.csv")) if x.name.endswith(f"blade{blade}.surface.csv")), None)
    if f is None:
        raise InputError(f"{d}: no blade{blade}.surface.csv")
    blocks: dict = {}
    with f.open() as fh:
        for r in csv.DictReader(fh):
            blocks.setdefault(float(r["time"]), []).append({
                "force": (float(r["force_x"]), float(r["force_y"]), float(r["force_z"])),
                "used": r.get("cp_used"), "reason": r.get("cp_reason"),
                "kappa": r.get("kappa"), "kappa_q": r.get("kappa_q")})
    return blocks[min(blocks, key=lambda q: abs(q - time))]


def body_trace(run: Path):
    """{step: [(Fb, x_ref)]} and {step: th} of the femshell solid trace."""
    tr = check.read_femshell_solid_trace(run / "solid-trace.dat")
    mesh = tr.get("Solid-Mesh")
    if not mesh:
        raise InputError(f"{run}/solid-trace.dat: no Solid-Mesh rows")
    n = max(len(v) for v in mesh.values())
    steps = {s: [(r["Fb"], r["x"]) for r in v] for s, v in mesh.items() if len(v) == n}
    umax = {s: max(np.linalg.norm(r["ub"]) for r in v) for s, v in mesh.items() if len(v) == n}
    return steps, {s: mesh[s][0]["th"] for s in steps}, umax


def compare(uniform: Path, pressure: Path, stl: Path, hub_radius: float,
            step=None, lag=1, blade=1):
    tu, thu, _ = body_trace(uniform)
    tp, thp, _ = body_trace(pressure)
    common = sorted(set(tu) & set(tp))
    if not common:
        raise InputError("no common complete step in the two solid traces")
    if step is None:
        step = max(common)
    elif step not in common:
        raise InputError(f"step {step} is not complete in both runs")
    fu = [f for f, _ in tu[step]]
    fp = [f for f, _ in tp[step]]
    pos = [x for _, x in tu[step]]
    if any(cfe.vnorm(cfe.vsub(a, b[1])) > 1e-9 * (1.0 + cfe.vnorm(a)) for a, b in zip(pos, tp[step])):
        raise InputError("the two runs do not export the same node set")

    # fluid block that produced the force the solid holds at `step`
    fb = cfe.fluid_block(pressure, blade, step - lag)
    if fb is None:
        raise InputError(f"{pressure}: no fluid trace block {step - lag}")
    t_force = fb[0]
    t_node, glob = read_node_block(pressure, blade, t_force)
    body = read_stl_centroids(stl)
    if len(body) != len(glob):
        raise InputError(f"STL has {len(body)} triangles, nodes CSV {len(glob)} faces")
    rot, trans, res = kabsch(body, glob)
    fit = {"time_force": t_force, "time_nodes": t_node, "rms": float(np.sqrt((res ** 2).mean())),
           "max": float(res.max()), "det": float(np.linalg.det(rot)), "th": thp[step]}

    srows = cfe.station_rows(pressure, blade, step - lag, t_force)
    csv_rows = station_csv_block(pressure, blade, t_force)
    if not srows or srows[0][1] is None:
        raise InputError("no pressure station CSV with pivots/moments")
    srows.sort(key=lambda r: float(np.dot(np.array(r[0]) - trans, rot[:, 2])))
    to_body = lambda p: tuple(rot.T @ (np.array(p) - trans))
    pivots = [to_body(r[0]) for r in srows]
    mcsv = [tuple(rot.T @ np.array(r[1])) for r in srows]
    origin = (0.0, 0.0, -hub_radius)
    span = (0.0, 0.0, 1.0)
    idx = check.assign_patches(pos, pivots)
    p_axis = pivots[0]
    vsub, vnorm, vdot = cfe.vsub, cfe.vnorm, cfe.vdot

    elements = []
    for k, piv in enumerate(pivots):
        sel = [i for i in range(len(pos)) if idx[i] == k]
        pts = [pos[i] for i in sel]
        eu, mu, su = cfe.sums(pts, [fu[i] for i in sel], piv)
        ep, mp, sp = cfe.sums(pts, [fp[i] for i in sel], piv)
        _, tou, _ = cfe.sums(pts, [fu[i] for i in sel], p_axis)
        _, top, _ = cfe.sums(pts, [fp[i] for i in sel], p_axis)
        r = vnorm(vsub(mp, mcsv[k]))
        elements.append({
            "element": k, "nodes": len(sel), "pivot": piv,
            "force_uniform": eu, "force_pressure": ep,
            "force_rel_diff": vnorm(vsub(ep, eu)) / max(vnorm(eu), 1e-300),
            "moment_uniform": mu, "moment_pressure": mp,
            "torsion_uniform": vdot(tou, span), "torsion_pressure": vdot(top, span),
            "peak_uniform": max([vnorm(fu[i]) for i in sel] + [0.0]) / max(vnorm(eu), 1e-300),
            "peak_pressure": max([vnorm(fp[i]) for i in sel] + [0.0]) / max(vnorm(ep), 1e-300),
            "moment_csv": mcsv[k], "residual_abs": r,
            "residual_rel": r / max(vnorm(mcsv[k]), sp, 1e-300)})
    cu = cp_ = 0.0
    for e in reversed(elements):
        cu += e["torsion_uniform"]
        cp_ += e["torsion_pressure"]
        e["cum_uniform"], e["cum_pressure"] = cu, cp_
        e["cum_diff"] = cp_ - cu
    cmax = max([abs(e[k]) for e in elements for k in ("cum_uniform", "cum_pressure")] + [1e-300])
    for e in elements:
        e["cum_diff_rel"] = e["cum_diff"] / cmax
    Fu, Mu, _ = cfe.sums(pos, fu, origin)
    Fp, Mp, _ = cfe.sums(pos, fp, origin)
    totals = {"force_uniform": Fu, "force_pressure": Fp, "moment_uniform": Mu,
              "moment_pressure": Mp, "moment_diff": vsub(Mp, Mu),
              "axis_moment_uniform": Mu[2], "axis_moment_pressure": Mp[2],
              "root_torsion_uniform": elements[0]["cum_uniform"],
              "root_torsion_pressure": elements[0]["cum_pressure"]}
    # partition-free closure: the CSV constraint (element force + moment about its
    # pivot) summed over the blade against the exported total, both about the origin
    sf = np.zeros(3)
    sm = np.zeros(3)
    for k, r in enumerate(csv_rows):
        fk = rot.T @ np.array(r["force"])
        sf += fk
        sm += np.array(mcsv[k]) + np.cross(np.array(pivots[k]) - np.array(origin), fk)
    mp_tot = np.array(Mp)
    totals["csv_force"] = tuple(sf)
    totals["csv_moment_about_origin"] = tuple(sm)
    totals["closure_force_rel"] = float(np.linalg.norm(sf - np.array(Fp)) / max(np.linalg.norm(Fp), 1e-300))
    totals["closure_moment_rel"] = float(np.linalg.norm(sm - mp_tot) / max(np.linalg.norm(mp_tot), 1e-300))
    return {"step": step, "mesh": "Solid-Mesh (body frame f)", "span": span, "csv_rows": csv_rows,
            "pitch_axis_point": p_axis, "origin": origin, "axis": span,
            "elements": elements, "fit": fit,
            "max_force_rel_diff": max(e["force_rel_diff"] for e in elements),
            "totals": totals, "summary": cfe.summarise(elements, srows)}


def read_stl_triangles(path: Path) -> np.ndarray:
    """(T, 3, 3) triangle vertices of an ASCII STL, in file order."""
    text = path.read_text()
    v = np.array([[float(x) for x in m.groups()] for m in re.finditer(
        r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", text)])
    if len(v) == 0 or len(v) % 3:
        raise InputError(f"{path}: no ASCII STL triangles")
    return v.reshape(-1, 3, 3)


def face_displacement(tris: np.ndarray, x_ref: np.ndarray, ub: np.ndarray,
                      tol: float = 1e-4) -> np.ndarray:
    """Mean body-frame displacement of each STL triangle's three vertices (the sampler averages
    the vertex displacement over the face); vertices are matched to the solid reference
    coordinates `x_ref` by nearest neighbour."""
    from scipy.spatial import cKDTree

    dist, idx = cKDTree(x_ref).query(tris.reshape(-1, 3))
    if dist.max() > tol:
        raise InputError(f"STL vertex {dist.max():.3e} m from the solid reference mesh")
    return ub[idx].reshape(-1, 3, 3).mean(axis=1)


def copy_errors(raw_centroids: np.ndarray, ubar: np.ndarray, placed: dict):
    """Position error of each blade's placed face centroids against its own rigid placement of
    the deformed shape X + u (S12 c/d: x = O + Q (R_b (X + u) + t_b - O)): Kabsch residual of
    (X + u) -> placed, and the same for the undeformed X (the contrast: what an uncopied
    deformation would give). Returns {blade: (max_with_u, max_without_u)}."""
    out = {}
    for b, pos in placed.items():
        if len(pos) != len(raw_centroids):
            out[b] = None
            continue
        out[b] = (float(kabsch(raw_centroids + ubar, pos)[2].max()),
                  float(kabsch(raw_centroids, pos)[2].max()))
    return out


def copy_check(run: Path, stl: Path, time: float, blades=(1, 2, 3)):
    """Blade placement check against the solid trace: the trace step whose body displacement
    (blade 1) best reproduces blade 1's placed centroids is taken as the one applied at `time`;
    blades 2 and 3 are then checked against the same u. Returns (step, umax, {blade: errors})."""
    tris = read_stl_triangles(stl)
    raw = tris.mean(axis=1)
    tr = check.read_femshell_solid_trace(run / "solid-trace.dat").get("Solid-Mesh")
    if not tr:
        raise InputError(f"{run}/solid-trace.dat: no Solid-Mesh rows")
    placed = {}
    for b in blades:
        placed[b] = read_node_block(run, b, time)[1]
    best = None
    for step, rows in sorted(tr.items()):
        x = np.array([r["x"] for r in rows])
        ub = np.array([r["ub"] for r in rows])
        ubar = face_displacement(tris, x, ub)
        err = copy_errors(raw, ubar, {blades[0]: placed[blades[0]]})[blades[0]]
        if err is not None and (best is None or err[0] < best[0]):
            best = (err[0], step, ubar, float(np.linalg.norm(ub, axis=1).max()))
    if best is None:
        raise InputError("blade 1 face count differs from the STL")
    _, step, ubar, umax = best
    return step, umax, copy_errors(raw, ubar, placed)


def run_copy_check(run: Path, stl: Path, time, tol: float) -> int:
    """Print the blade 2/3 deformation copy check; exit code 1 when a position error exceeds tol."""
    try:
        if time is None:  # the last block
            time = max(float(r["time"]) for r in csv.DictReader(
                next((run / "postProcessing" / "bladeSurface").glob("*blade1.surface_nodes.csv")).open()))
        t_used, _ = read_node_block(run, 1, time)
        step, umax, errs = copy_check(run, stl, t_used)
    except InputError as exc:
        print(f"compare_femshell_exports: {exc}", file=sys.stderr)
        return 2
    print(f"Blade 2/3 deformation copy at node CSV time {t_used:.6g} (solid trace step {step}, "
          f"max |u_body| {umax:.3e} m): placed centroids vs O + Q (R_b (X + u) + t_b - O)")
    bad = False
    for b, e in errs.items():
        if e is None:
            print(f"  blade {b}: face count differs from the STL")
            bad = True
            continue
        flag = "ok" if e[0] <= tol else "FAIL"
        bad |= e[0] > tol
        print(f"  blade {b}: max position error {e[0]:.3e} m (without u: {e[1]:.3e} m)  {flag}")
    return 1 if bad else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("uniform", type=Path)
    ap.add_argument("pressure", type=Path)
    ap.add_argument("--stl", type=Path, default=None,
                    help="blade STL in frame f (default <pressure>/constant/triSurface/iea15mw_blade.stl)")
    ap.add_argument("--hub-radius", type=float, default=3.97)
    ap.add_argument("--step", type=int, default=None)
    ap.add_argument("--force-lag", type=int, default=1)
    ap.add_argument("--blade", type=int, default=1)
    ap.add_argument("--csv", type=Path, default=None)
    ap.add_argument("--copy-check", action="store_true")
    ap.add_argument("--copy-only", action="store_true",
                    help="only the deformation copy check on UNIFORM (PRESSURE is ignored)")
    ap.add_argument("--copy-time", type=float, default=None,
                    help="node CSV time of the copy check (default: the last one)")
    ap.add_argument("--copy-tol", type=float, default=1e-5,
                    help="max placed-position error [m] (default 1e-5: the single-precision STL reader gives ~4e-6 m on the 120 m blade)")
    a = ap.parse_args(argv)
    stl = a.stl or a.pressure / "constant" / "triSurface" / "iea15mw_blade.stl"
    if a.copy_only:
        return run_copy_check(a.uniform, a.stl or a.uniform / "constant" / "triSurface" / "iea15mw_blade.stl",
                              a.copy_time, a.copy_tol)
    try:
        res = compare(a.uniform, a.pressure, stl, a.hub_radius, a.step, a.force_lag, a.blade)
        fit = res["fit"]
        print(f"frame fit f -> global at t {fit['time_nodes']:.6g} (force t {fit['time_force']:.6g}, "
              f"th {fit['th']:.6g} rad): rms {fit['rms']:.3e} m, max {fit['max']:.3e} m, "
              f"det {fit['det']:.6f}")
        print(cfe.report(res))
        tt = res["totals"]
        print(f"  CSV-constraint closure (partition free, body frame about the origin): "
              f"force rel {tt['closure_force_rel']:.3e}, moment rel {tt['closure_moment_rel']:.3e}")
        for key in ("peak_uniform", "peak_pressure"):
            worst = max(res["elements"], key=lambda e: e[key])
            print(f"  max node |F| / element force sum, {key[5:]}: {worst[key]:.3f} "
                  f"(element {worst['element']}, {worst['nodes']} nodes)")
        rows = res["csv_rows"]
        n_kr = sum(1 for r in rows if r["reason"] == "kappaRange")
        print(f"  kappaRange fallbacks: {n_kr} element(s) "
              f"{[k for k, r in enumerate(rows) if r['reason'] == 'kappaRange']}")
        print("  elements 130-140: element used reason kappa kappa_q")
        for k in range(130, min(141, len(rows))):
            r = rows[k]
            print(f"    {k:4d} {r['used']} {r['reason']} {r['kappa']} {r['kappa_q']}")
        if a.csv is not None:
            cfe.write_csv(res, a.csv)
        if a.copy_check:
            print()
            rc = run_copy_check(a.pressure, stl, fit["time_nodes"], a.copy_tol)
            if rc:
                return rc
    except InputError as exc:
        print(f"compare_femshell_exports: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
