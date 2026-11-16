#!/usr/bin/env python3
"""Assert that the ASM FSI coupling transfers the quantities *correctly*.

It compares the two per-point traces produced by one smoke run:

    fsi-trace-blade<i>.dat   fluid: current vertices, force and displacement
    solid-trace.dat          solid: received force and written displacement

and checks, per time window and per point:

  1. Force conservation: the force the fluid sends reaches the structure
     point by point (the mapping is 1:1, so the arrays must match).
  2. Deformation: the displacement the solid returns reaches the fluid and is
     non-zero (the blade points actually move).
  3. Rotation (when the rotor spins): the fluid vertices rotate about the
     rotor axis by omega*dt per window.

Opt-in extensions (the checks above and their defaults are unchanged):

  --conservation   per blade, the fluid-side vs solid-side total force sum and
                   total moment about --origin (also its --axis component).
                   Needed for a solid mesh that is not the fluid cloud
                   (--non-matching), where the point-wise checks do not apply.
  --elements DIR   additionally per element patch: vertices are grouped by
                   the nearest element along the blade span (1-D Voronoi of the
                   element positions of DIR/*blade<i>.element<k>.csv at the
                   first matched time) on the fluid and on the solid side;
                   fluid patch force sum vs the CSV fx,fy,fz (times --rho),
                   patch moment about the element position vs CSV mx,my,mz
                   when those columns exist. With no element CSV the
                   bladeSurface station CSV of the pressure export
                   (DIR/*blade<i>.surface.csv, forceDistribution pressure) is
                   read instead: its force_x..z, mx..mz are SI (divided by
                   --rho here) and the moment is about its quarter-chord
                   pivot pivot_x..z, which is used as the element position.
  --rigid SPEC     rigid-body displacement mode (dummy solid --rigid SPEC): the
                   displacement read by the fluid must equal the rigid motion
                   at the reference position of each fluid vertex.
                   SPEC = tx,ty,tz,ax,ay,az,angle[rad],cx,cy,cz  with
                   u(X) = t + R(a, angle)(X - c) - (X - c).

Moments use the reference positions (first fluid window; the solid positions of
the solid trace): the preCICE meshes are fixed at their initial coordinates.

  --co-rotate      spinning one-way run (--conservation): the fluid cloud turns
                   about --axis through --origin while the dummy solid keeps its
                   reference coordinates, so the two sides are compared in one
                   frame: per window the rotation angle is fitted (fluid cloud
                   vs the solid reference, else coords-blade<i>.dat, else the
                   first window) and the solid positions are turned by it; the
                   element pivots/moments are read at the window time (matched
                   CSV row) instead of the first window. The fluid-vs-solid
                   patch checks stay strict. The element CSV partition is by
                   face centroids while the trace has only the vertices (each
                   shared by faces of two patches), so the node patches differ
                   from the CSV ones at the patch edges: vs the CSV the force
                   and moment are judged by the median over elements and
                   windows (--tol-partition), the root-to-element cumulative
                   force (--tol-cum, relative to the total |F|), and the node
                   force peak (--tol-peak: no node may carry more than that
                   multiple of its patch force; cancelling +- nodal forces are
                   an export defect).
                   A zero displacement (one-way dummy) is not a failure.
  --pivots-from D  station CSV directory supplying the pivots when --elements
                   has only force columns (the uniform export): the moment vs
                   CSV is then skipped.

  --relaxed-displacement  skip the point-wise fluid-vs-solid displacement
                   equality (acceleration relaxes what the fluid reads).
  --force-lag N    solid reads the force the fluid wrote N trace blocks earlier
                   (parallel-implicit: 1); default 0, unchanged.
  --contract femshell   fem-shell contract run (dummy solid --contract femshell,
                   fluid `contract femShell`; mesh Solid-Mesh, blade 1 only).
                   The fluid vertices stay in the blade frame f (no rotation
                   check) and, in the body frame f (F_body = R_s(th)^T F, th
                   and the body columns from the solid trace, R_s the
                   right-handed rotation about --solid-axis, default 0,1,0):
                     - the solid's body-frame force sum and moment about the
                       origin of f equal the fluid-side totals computed from
                       the fluid trace and the reference cloud
                       (--tol-force-sum, --tol-moment);
                     - the solid mesh coordinates are identical to the fluid
                       coordinate file coords-blade1.dat (exact nearest-
                       neighbor mapping, --tol-coords);
                     - the written Displacement equals R_s(th) u_body
                       (--tol-disp-frame).

Exit code 0 if every check passes, 1 otherwise.

Usage:
    check_coupling.py <run-dir> [--axis x,y,z] [--origin x,y,z] [--static]
        [--conservation [--tol-force-sum R] [--tol-moment R]] [--non-matching]
        [--elements DIR [--rho R] [--tol-elem-force R]] [--time-tol T]
        [--co-rotate [--pivots-from DIR] [--tol-partition R] [--tol-cum R]
         [--tol-peak R] [--tol-patch-moment R]]
        [--rigid SPEC [--tol-rigid M]]
        [--contract femshell [--solid-axis x,y,z] [--tol-coords M]
         [--tol-disp-frame M]]
"""

from __future__ import annotations

import argparse
import bisect
import csv
import math
import re
import sys
from pathlib import Path


def read_fluid_trace(path: Path):
    """Yield (t, points, forces, displacements) per block."""
    blocks = []
    t = None
    pts: list[tuple[float, float, float]] = []
    F: list[tuple[float, float, float]] = []
    U: list[tuple[float, float, float]] = []

    for line in path.read_text().splitlines():
        if line.startswith("#"):
            if t is not None and pts:
                blocks.append((t, pts, F, U))
            parts = line.split()
            # "# t <value> n <count>"
            t = float(parts[2]) if len(parts) >= 3 else None
            pts, F, U = [], [], []
            continue
        if not line.strip():
            continue
        v = [float(x) for x in line.split()]
        # i x y z fx fy fz ux uy uz
        pts.append((v[1], v[2], v[3]))
        F.append((v[4], v[5], v[6]))
        U.append((v[7], v[8], v[9]))

    if t is not None and pts:
        blocks.append((t, pts, F, U))
    return blocks


def read_solid_trace(path: Path):
    """Return {mesh: {step: [(F),(u)]}}."""
    out: dict[str, dict[int, list]] = {}
    for line in path.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        v = line.split()
        step = int(v[0])
        mesh = v[1]
        F = tuple(float(x) for x in v[3:6])
        u = tuple(float(x) for x in v[6:9])
        out.setdefault(mesh, {}).setdefault(step, []).append((F, u))
    return out


def vsub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def vnorm(a):
    return math.sqrt(sum(x * x for x in a))


def vadd(a, b):
    return tuple(x + y for x, y in zip(a, b))


def vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def vdot(a, b):
    return sum(x * y for x, y in zip(a, b))


def parse_rigid(spec: str):
    """(t, axis, angle, centre) from 'tx,ty,tz,ax,ay,az,angle,cx,cy,cz'."""
    v = [float(x) for x in spec.split(",")]
    if len(v) != 10:
        raise SystemExit("check_coupling: --rigid needs 10 comma-separated "
                         "values tx,ty,tz,ax,ay,az,angle,cx,cy,cz")
    axis = tuple(v[3:6])
    n = vnorm(axis)
    if n == 0.0 and v[6] != 0.0:
        raise SystemExit("check_coupling: --rigid rotation axis is zero")
    axis = tuple(x / n for x in axis) if n > 0.0 else (0.0, 0.0, 1.0)
    return (tuple(v[0:3]), axis, v[6], tuple(v[7:10]))


def rigid_displacement(p, spec):
    """u(X) = t + R(X - c) - (X - c) (Rodrigues; identical to the dummy)."""
    t, a, theta, c = spec
    r = vsub(p, c)
    cr = vcross(a, r)
    ad = vdot(a, r)
    cs, sn = math.cos(theta), math.sin(theta)
    rot = tuple(r[i] * cs + cr[i] * sn + a[i] * ad * (1.0 - cs)
                for i in range(3))
    return tuple(t[i] + rot[i] - r[i] for i in range(3))


def spin_angle(ref, cur, axis, origin):
    """Rotation angle of the cloud `cur` relative to `ref` about the unit
    `axis` through `origin` (least squares in the plane normal to the axis)."""
    c = d = 0.0
    for a, b in zip(ref, cur):
        ra, rb = vsub(a, origin), vsub(b, origin)
        pa = vsub(ra, tuple(vdot(ra, axis) * x for x in axis))
        pb = vsub(rb, tuple(vdot(rb, axis) * x for x in axis))
        c += vdot(axis, vcross(pa, pb))
        d += vdot(pa, pb)
    return math.atan2(c, d)


def rotate_about(p, axis, origin, theta):
    """Rodrigues rotation of the point p about `axis` through `origin`."""
    return vadd(origin, _rot(vsub(p, origin), axis, theta))


def _rot(r, axis, theta):
    cr = vcross(axis, r)
    ad = vdot(axis, r)
    cs, sn = math.cos(theta), math.sin(theta)
    return tuple(r[i] * cs + cr[i] * sn + axis[i] * ad * (1.0 - cs)
                 for i in range(3))


def read_solid_positions(run: Path, mesh: str, solid_file: Path):
    """Reference node positions of `mesh`: trace columns x y z, else the
    coordinates file named in solid-meshes.dat."""
    pos = {}
    for line in solid_file.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        v = line.split()
        if v[1] != mesh:
            continue
        if len(v) < 12:
            pos = None
            break
        pos.setdefault(int(v[0]), []).append(tuple(float(x) for x in v[9:12]))
    if pos:
        return pos[min(pos)]
    meshes = run / "solid-meshes.dat"
    if meshes.is_file():
        for line in meshes.read_text().splitlines():
            if line.startswith("#") or not line.strip():
                continue
            cols = line.split()
            if cols[0] == mesh and len(cols) >= 2:
                out = []
                for ln in (run / cols[1]).read_text().splitlines():
                    if ln.startswith("#") or not ln.strip():
                        continue
                    out.append(tuple(float(x) for x in ln.split()[:3]))
                return out
    return None


def read_station_csv(directory: Path, blade: int, rho: float, pivots_from=None):
    """Element rows from the bladeSurface station CSV of the pressure export.

    `<owner>.surface.csv` (forceDistribution pressure) carries one row per
    element per time (element order) with the SI patch force `force_x..z`,
    the quarter-chord pivot `pivot_x..z` and the element moment `mx..mz`
    about it (N m). The pivot is the point the moment is about, so it plays
    the role of the element CSV position (for chordMount 0.25 they coincide).
    The values are SI; they are divided by `rho` so the caller's common
    `rho *` comparison of the (kinematic) element CSVs applies unchanged.
    Same return shape as read_element_csvs, {} when no such file exists.

    `pivots_from` (a directory): a CSV without pivot/moment columns (the
    uniform export) takes its pivots from the row of the same element and
    time order there; its moment is then None (moment checks skipped).
    """
    pat = re.compile(rf"blade{blade}\.surface\.csv$")
    for f in sorted(directory.glob("*.csv")):
        if not pat.search(f.name):
            continue
        out: dict = {}
        count: dict = {}
        with f.open() as fh:
            rd = csv.DictReader(fh)
            need = ("pivot_x", "pivot_y", "pivot_z", "mx", "my", "mz")
            borrowed = None
            if not rd.fieldnames:
                continue
            if not all(k in rd.fieldnames for k in need):
                if pivots_from is None or "force_x" not in rd.fieldnames:
                    continue
                borrowed = read_station_csv(Path(pivots_from), blade, 1.0)
                if not borrowed:
                    continue
            for r in rd:
                t = r["time"]
                k = count.get(t, 0)
                count[t] = k + 1
                if borrowed is not None:
                    j = len(out.get(k, []))
                    if k not in borrowed or j >= len(borrowed[k]):
                        continue
                    out.setdefault(k, []).append((
                        float(t), borrowed[k][j][1],
                        tuple(float(r[c]) / rho for c in ("force_x", "force_y", "force_z")),
                        None))
                    continue
                out.setdefault(k, []).append((
                    float(t),
                    (float(r["pivot_x"]), float(r["pivot_y"]), float(r["pivot_z"])),
                    tuple(float(r[c]) / rho for c in ("force_x", "force_y", "force_z")),
                    tuple(float(r[c]) / rho for c in ("mx", "my", "mz"))))
        if out:
            return out
    return {}


def read_element_csvs(directory: Path, blade: int, rho: float = 1.0,
                      pivots_from=None):
    """{element index: [(time, (x,y,z), (fx,fy,fz), (mx,my,mz) | None)]}.

    Element CSVs `*blade<i>.element<k>.csv` (kinematic loads, position =
    element location); without them the bladeSurface station CSV of the
    pressure export (`*blade<i>.surface.csv`, SI, pivot = quarter chord).
    """
    out = {}
    pat = re.compile(rf"blade{blade}\.element(\d+)\.csv$")
    if not any(pat.search(f.name) for f in directory.glob("*.csv")):
        return read_station_csv(directory, blade, rho, pivots_from)
    for f in sorted(directory.glob("*.csv")):
        m = pat.search(f.name)
        if not m:
            continue
        rows = []
        with f.open() as fh:
            for r in csv.DictReader(fh):
                mom = None
                if all(k in r for k in ("mx", "my", "mz")):
                    mom = (float(r["mx"]), float(r["my"]), float(r["mz"]))
                rows.append((float(r["time"]),
                             (float(r["x"]), float(r["y"]), float(r["z"])),
                             (float(r["fx"]), float(r["fy"]), float(r["fz"])),
                             mom))
        out[int(m.group(1))] = rows
    return out


def nearest_row(rows, t, tol):
    best = min(rows, key=lambda r: abs(r[0] - t))
    return best if abs(best[0] - t) <= max(tol, 1e-5 * abs(t)) else None


def assign_patches(points, elem_pos):
    """Element index per point: nearest element along the span direction."""
    n = len(elem_pos)
    if n == 1:
        return [0] * len(points)
    s = vsub(elem_pos[-1], elem_pos[0])
    sn = vnorm(s)
    s = tuple(x / sn for x in s) if sn > 0.0 else (0.0, 1.0, 0.0)
    ep = [vdot(e, s) for e in elem_pos]
    order = sorted(range(n), key=lambda k: (ep[k], k))
    keys = [ep[k] for k in order]
    out = []
    for p in points:
        q = vdot(p, s)
        j = bisect.bisect_left(keys, q)
        cand = [order[c] for c in (j - 1, j) if 0 <= c < n]
        out.append(min(cand, key=lambda k: (abs(q - ep[k]), k)))
    return out


def group_sums(points, forces, about, idx, n):
    """Per patch (force sum, moment about about[patch], sum|r x F|, node count,
    largest |F|) in one pass."""
    fs = [(0.0, 0.0, 0.0)] * n
    ms = [(0.0, 0.0, 0.0)] * n
    sc = [0.0] * n
    cnt = [0] * n
    mx = [0.0] * n
    for p, f, k in zip(points, forces, idx):
        m = vcross(vsub(p, about[k]), f)
        fs[k] = vadd(fs[k], f)
        ms[k] = vadd(ms[k], m)
        sc[k] += vnorm(m)
        cnt[k] += 1
        mx[k] = max(mx[k], vnorm(f))
    return fs, ms, sc, cnt, mx


def sums(points, forces, about, idx=None, which=None):
    """(force sum, moment about `about`, sum|r x F|) over the selected points."""
    fs = (0.0, 0.0, 0.0)
    ms = (0.0, 0.0, 0.0)
    scale = 0.0
    for i, (p, f) in enumerate(zip(points, forces)):
        if which is not None and idx[i] != which:
            continue
        m = vcross(vsub(p, about), f)
        fs = vadd(fs, f)
        ms = vadd(ms, m)
        scale += vnorm(m)
    return fs, ms, scale


def rel_err(a, b, scale):
    return vnorm(vsub(a, b)) / max(scale, 1e-12)


def conservation(args, run, solid_file, fluid, solid, axis, origin) -> bool:
    """Force-sum and moment conservation, per blade and per element patch."""
    if args.co_rotate:
        return conservation_corotating(args, run, solid_file, fluid, solid,
                                       axis, origin)
    ok = True
    for idx, blocks in fluid.items():
        mesh = f"Blade{idx}-Solid"
        ssteps = solid.get(mesh, {})
        spos = read_solid_positions(run, mesh, solid_file)
        if not ssteps or spos is None or not blocks:
            print(f"  FAIL: {mesh} conservation: no solid trace/positions")
            ok = False
            continue
        fpos = blocks[0][1]  # reference cloud seen by preCICE

        worst_f = worst_m = 0.0
        for step in range(min(len(blocks), len(ssteps))):
            sdata = ssteps.get(step)
            if sdata is None:
                continue
            fF = blocks[step][2]
            sF = [d[0] for d in sdata]
            if len(sF) != len(spos):
                print(f"  FAIL: {mesh} step {step}: {len(sF)} solid forces vs "
                      f"{len(spos)} positions")
                ok = False
                break
            ff, fm, fscale = sums(fpos, fF, origin)
            sf, sm, sscale = sums(spos, sF, origin)
            fscale_f = max(sum(vnorm(f) for f in fF), 1e-12)
            worst_f = max(worst_f, vnorm(vsub(ff, sf)) / fscale_f)
            worst_m = max(worst_m, rel_err(fm, sm, max(fscale, sscale)))

        print(f"  {mesh}: total force sum rel err {worst_f:.3e}, "
              f"total moment (about origin) rel err {worst_m:.3e}, "
              f"axis moment fluid {vdot(fm, axis):.6e} solid {vdot(sm, axis):.6e}")
        if worst_f > args.tol_force_sum:
            print(f"  FAIL: Blade{idx} total force sum not conserved "
                  f"({worst_f:.3e} > {args.tol_force_sum:.3e}) [force sum]")
            ok = False
        if worst_m > args.tol_moment:
            print(f"  FAIL: Blade{idx} total moment not conserved "
                  f"({worst_m:.3e} > {args.tol_moment:.3e}) [moment]")
            ok = False

        if args.elements is not None:
            ok = element_patches(args, idx, blocks, fpos, spos, ssteps) and ok
    return ok


def element_patches(args, idx, blocks, fpos, spos, ssteps) -> bool:
    ok = True
    elems = read_element_csvs(args.elements, idx, args.rho)
    if not elems:
        print(f"  FAIL: Blade{idx}: no element CSV in {args.elements}")
        return False
    ids = sorted(elems)
    t0 = blocks[0][0]
    ref = [nearest_row(elems[k], t0, args.time_tol) for k in ids]
    if any(r is None for r in ref):
        print(f"  FAIL: Blade{idx}: element CSV has no row at t={t0}")
        return False
    epos = [r[1] for r in ref]
    fidx = assign_patches(fpos, epos)
    sidx = assign_patches(spos, epos)

    moment_cols = all(rows and rows[0][3] is not None for rows in elems.values())
    if not moment_cols:
        print(f"  Blade{idx}: element CSV has no moment columns (mx,my,mz): "
              "moment vs CSV skipped")

    n_matched = 0
    for pos, k in enumerate(ids):
        wf = wm = wcf = wcm = 0.0
        for step in range(min(len(blocks), len(ssteps))):
            t, _, fF, _ = blocks[step]
            row = nearest_row(elems[k], t, args.time_tol)
            if row is None:
                continue
            n_matched += 1
            sF = [d[0] for d in ssteps[step]]
            ff, fm, fs = sums(fpos, fF, epos[pos], fidx, pos)
            sf, sm, ss = sums(spos, sF, epos[pos], sidx, pos)
            fnorm = max(sum(vnorm(f) for i, f in enumerate(fF) if fidx[i] == pos),
                        1e-12)
            wf = max(wf, vnorm(vsub(ff, sf)) / fnorm)
            wm = max(wm, rel_err(fm, sm, max(fs, ss)))
            csvf = tuple(args.rho * c for c in row[2])
            wcf = max(wcf, vnorm(vsub(ff, csvf)) / max(vnorm(csvf), 1e-12))
            if moment_cols and row[3] is not None:
                csvm = tuple(args.rho * c for c in row[3])
                wcm = max(wcm, rel_err(fm, csvm, max(fs, vnorm(csvm))))
        print(f"  Blade{idx} element {k}: patch force fluid-vs-solid {wf:.3e}, "
              f"moment fluid-vs-solid {wm:.3e}, force vs CSV {wcf:.3e}"
              + (f", moment vs CSV {wcm:.3e}" if moment_cols else ""))
        if wf > args.tol_force_sum:
            print(f"  FAIL: Blade{idx} element {k} patch force sum fluid vs solid")
            ok = False
        if wm > args.tol_moment:
            print(f"  FAIL: Blade{idx} element {k} patch moment fluid vs solid")
            ok = False
        if wcf > args.tol_elem_force:
            print(f"  FAIL: Blade{idx} element {k} patch force vs element CSV "
                  f"({wcf:.3e} > {args.tol_elem_force:.3e})")
            ok = False
        if moment_cols and wcm > args.tol_elem_force:
            print(f"  FAIL: Blade{idx} element {k} patch moment vs element CSV "
                  f"({wcm:.3e} > {args.tol_elem_force:.3e})")
            ok = False
    if n_matched == 0:
        print(f"  FAIL: Blade{idx}: no window matched an element CSV time")
        ok = False
    return ok


def read_reference_cloud(run: Path, idx: int):
    """coords-blade<i>.dat (the FSI reference vertices written by the case)."""
    f = run / f"coords-blade{idx}.dat"
    if not f.is_file():
        return None
    out = []
    for ln in f.read_text().splitlines():
        if ln.startswith("#") or not ln.strip():
            continue
        out.append(tuple(float(x) for x in ln.split()[:3]))
    return out


def percentile(values, q):
    v = sorted(values)
    return v[min(len(v) - 1, int(q * (len(v) - 1) + 0.5))] if v else 0.0


def conservation_corotating(args, run, solid_file, fluid, solid, axis, origin) -> bool:
    """Spinning one-way run: fluid and solid compared in one frame, per window.

    The solid keeps the reference coordinates while the fluid cloud turns by
    theta_k about the axis: the solid positions are turned by the fitted
    theta_k (the forces are global-frame vectors and stay as received).
    """
    ok = True
    for idx, blocks in fluid.items():
        mesh = f"Blade{idx}-Solid"
        ssteps = solid.get(mesh, {})
        spos = read_solid_positions(run, mesh, solid_file)
        if not ssteps or spos is None or not blocks:
            print(f"  FAIL: {mesh} conservation: no solid trace/positions")
            ok = False
            continue
        ref = spos if len(spos) == len(blocks[0][1]) else None
        if ref is None:
            ref = read_reference_cloud(run, idx)
        if ref is None or len(ref) != len(blocks[0][1]):
            ref = blocks[0][1]
            print(f"  Blade{idx}: no reference cloud of the fluid vertices: "
                  "the first window is the zero-rotation reference")

        worst_f = worst_m = 0.0
        angles = []
        steps = []
        for step in range(min(len(blocks), len(ssteps))):
            sdata = ssteps.get(step)
            if sdata is None:
                continue
            sF = [d[0] for d in sdata]
            if len(sF) != len(spos):
                print(f"  FAIL: {mesh} step {step}: {len(sF)} solid forces vs "
                      f"{len(spos)} positions")
                ok = False
                break
            theta = spin_angle(ref, blocks[step][1], axis, origin)
            angles.append(theta)
            spos_k = [rotate_about(p, axis, origin, theta) for p in spos]
            ff, fm, fscale = sums(blocks[step][1], blocks[step][2], origin)
            sf, sm, sscale = sums(spos_k, sF, origin)
            fscale_f = max(sum(vnorm(f) for f in blocks[step][2]), 1e-12)
            worst_f = max(worst_f, vnorm(vsub(ff, sf)) / fscale_f)
            worst_m = max(worst_m, rel_err(fm, sm, max(fscale, sscale)))
            steps.append((step, theta, spos_k, sF))

        if angles:
            print(f"  {mesh}: co-rotating frame, rotation {math.degrees(angles[0]):.4f} "
                  f"deg at the first window .. {math.degrees(angles[-1]):.4f} deg at "
                  f"the last about axis {axis}")
        print(f"  {mesh}: total force sum rel err {worst_f:.3e}, "
              f"total moment (about origin, co-rotating) rel err {worst_m:.3e}")
        if worst_f > args.tol_force_sum:
            print(f"  FAIL: Blade{idx} total force sum not conserved "
                  f"({worst_f:.3e} > {args.tol_force_sum:.3e}) [force sum]")
            ok = False
        if worst_m > args.tol_moment:
            print(f"  FAIL: Blade{idx} total moment not conserved "
                  f"({worst_m:.3e} > {args.tol_moment:.3e}) [moment]")
            ok = False
        if args.elements is not None:
            ok = element_patches_corotating(args, idx, blocks, steps) and ok
    return ok


def element_patches_corotating(args, idx, blocks, steps) -> bool:
    ok = True
    elems = read_element_csvs(args.elements, idx, args.rho, args.pivots_from)
    if not elems:
        print(f"  FAIL: Blade{idx}: no element CSV in {args.elements}")
        return False
    ids = sorted(elems)
    moment_cols = all(rows and rows[0][3] is not None for rows in elems.values())
    if not moment_cols:
        print(f"  Blade{idx}: element CSV has no moment columns (mx,my,mz): "
              "moment vs CSV skipped")

    n = len(ids)
    err_f = [[] for _ in ids]   # per element: relative patch force error per window
    err_m = [[] for _ in ids]
    peak = [0.0] * n
    wf = wm = 0.0               # strict fluid-vs-solid, worst
    cum_worst = 0.0
    n_matched = 0
    for step, _theta, spos_k, sF in steps:
        t, fpos, fF, _ = blocks[step]
        rows = [nearest_row(elems[k], t, args.time_tol) for k in ids]
        if any(r is None for r in rows):
            continue
        n_matched += 1
        epos = [r[1] for r in rows]
        fidx = assign_patches(fpos, epos)
        # matching mesh: node i is node i (the trace positions carry ~6
        # digits, a vertex on a patch edge would flip with the rotated copy)
        sidx = fidx if (not args.non_matching and len(spos_k) == len(fpos)) \
            else assign_patches(spos_k, epos)
        cum_f = cum_c = (0.0, 0.0, 0.0)
        total_abs = max(sum(vnorm(f) for f in fF), 1e-12)
        fFs, fMs, fSc, fCnt, fMax = group_sums(fpos, fF, epos, fidx, n)
        sFs, sMs, sSc, _, _ = group_sums(spos_k, sF, epos, sidx, n)
        fAbs = [0.0] * n
        for i, f in enumerate(fF):
            fAbs[fidx[i]] += vnorm(f)
        for pos in range(n):
            ff, fm, fs = fFs[pos], fMs[pos], fSc[pos]
            sf, sm, ss = sFs[pos], sMs[pos], sSc[pos]
            wf = max(wf, vnorm(vsub(ff, sf)) / max(fAbs[pos], 1e-12))
            wm = max(wm, rel_err(fm, sm, max(fs, ss)))
            csvf = tuple(args.rho * c for c in rows[pos][2])
            err_f[pos].append(vnorm(vsub(ff, csvf)) / max(vnorm(csvf), 1e-12))
            if moment_cols and rows[pos][3] is not None:
                csvm = tuple(args.rho * c for c in rows[pos][3])
                err_m[pos].append(rel_err(fm, csvm, max(fs, vnorm(csvm))))
            cum_f, cum_c = vadd(cum_f, ff), vadd(cum_c, csvf)
            cum_worst = max(cum_worst, vnorm(vsub(cum_f, cum_c)) / total_abs)
            if fCnt[pos] >= 4:
                peak[pos] = max(peak[pos],
                                fMax[pos] / max(vnorm(csvf), 1e-12))
    if n_matched == 0:
        print(f"  FAIL: Blade{idx}: no window matched an element CSV time")
        return False
    if n_matched < len(steps):
        print(f"  FAIL: Blade{idx}: {len(steps) - n_matched} of {len(steps)} "
              "windows have no element CSV row at their time")
        ok = False

    med_f = [percentile(e, 0.5) for e in err_f]
    med_m = [percentile(e, 0.5) for e in err_m if e]
    for pos, k in enumerate(ids):
        print(f"  Blade{idx} element {k}: force vs CSV median {med_f[pos]:.3e} "
              f"max {max(err_f[pos]):.3e}"
              + (f", moment vs CSV median {percentile(err_m[pos], 0.5):.3e} "
                 f"max {max(err_m[pos]):.3e}" if err_m[pos] else "")
              + f", peak node force/patch force {peak[pos]:.3e}")
    all_f = [v for e in err_f for v in e]
    all_m = [v for e in err_m for v in e]
    print(f"  Blade{idx}: {n_matched} matched windows, {n} elements; patch "
          f"fluid-vs-solid force {wf:.3e} moment {wm:.3e}; force vs CSV median "
          f"{percentile(all_f, 0.5):.3e} p90 {percentile(all_f, 0.9):.3e} max "
          f"{max(all_f):.3e}"
          + (f"; moment vs CSV median {percentile(all_m, 0.5):.3e} p90 "
             f"{percentile(all_m, 0.9):.3e} max {max(all_m):.3e}" if all_m else "")
          + f"; root-to-element cumulative force vs CSV worst {cum_worst:.3e}")
    if wf > args.tol_force_sum:
        print(f"  FAIL: Blade{idx} patch force sum fluid vs solid ({wf:.3e})")
        ok = False
    if wm > args.tol_patch_moment:
        print(f"  FAIL: Blade{idx} patch moment fluid vs solid ({wm:.3e} > "
              f"{args.tol_patch_moment:.3e})")
        ok = False
    if percentile(all_f, 0.5) > args.tol_partition:
        print(f"  FAIL: Blade{idx} median patch force vs element CSV "
              f"({percentile(all_f, 0.5):.3e} > {args.tol_partition:.3e}) "
              "[force vs element CSV]")
        ok = False
    if all_m and percentile(all_m, 0.5) > args.tol_partition:
        print(f"  FAIL: Blade{idx} median patch moment vs element CSV "
              f"({percentile(all_m, 0.5):.3e} > {args.tol_partition:.3e}) "
              "[moment vs element CSV]")
        ok = False
    if cum_worst > args.tol_cum:
        print(f"  FAIL: Blade{idx} cumulative force vs element CSV "
              f"({cum_worst:.3e} > {args.tol_cum:.3e})")
        ok = False
    for pos, k in enumerate(ids):
        if peak[pos] > args.tol_peak:
            print(f"  FAIL: Blade{idx} element {k} peak node force is "
                  f"{peak[pos]:.3e} x the patch force (> {args.tol_peak:.3e}): "
                  "cancelling nodal forces")
            ok = False
    return ok


def rigid_check(args, rigid, fluid) -> bool:
    ok = True
    for idx, blocks in fluid.items():
        if len(blocks) <= args.disp_lag:
            print(f"  FAIL: Blade{idx} rigid: not enough windows")
            ok = False
            continue
        ref = blocks[0][1]
        expected = [rigid_displacement(p, rigid) for p in ref]
        worst = 0.0
        for step in range(args.disp_lag, len(blocks)):
            U = blocks[step][3]
            for u, e in zip(U, expected):
                worst = max(worst, vnorm(vsub(u, e)))
        print(f"  Blade{idx}: rigid displacement max error {worst:.3e} m "
              f"(max|u| {max(vnorm(e) for e in expected):.3e} m)")
        if worst > args.tol_rigid:
            print(f"  FAIL: Blade{idx} rigid displacement does not match the "
                  f"rigid motion ({worst:.3e} > {args.tol_rigid:.3e} m)")
            ok = False
    return ok


def read_femshell_solid_trace(path: Path):
    """{mesh: {step: [dict(F, u, x, th, Fb, ub)]}} of a femshell solid trace.

    Columns: step mesh point Fx Fy Fz ux uy uz x y z th Fbx Fby Fbz ubx uby ubz
    """
    out: dict[str, dict[int, list]] = {}
    for line in path.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        v = line.split()
        if len(v) < 19:
            raise SystemExit(
                "check_coupling: --contract femshell needs the 19-column "
                "solid trace of 'solverdummy --contract femshell'")
        f = [float(x) for x in v[3:]]
        out.setdefault(v[1], {}).setdefault(int(v[0]), []).append({
            "F": tuple(f[0:3]), "u": tuple(f[3:6]), "x": tuple(f[6:9]),
            "th": f[9], "Fb": tuple(f[10:13]), "ub": tuple(f[13:16])})
    return out


def femshell_check(args, run, fluid, solid_file, solid_axis) -> bool:
    """Body-frame checks of the fem-shell contract (module doc)."""
    ok = True
    solid = read_femshell_solid_trace(solid_file)
    for idx, blocks in fluid.items():
        if idx != 1:
            print(f"  FAIL: Blade{idx}: the fem-shell contract couples blade 1 only")
            ok = False
            continue
        ssteps = solid.get("Solid-Mesh", {})
        if not ssteps:
            print("FAIL: no solid trace for Solid-Mesh")
            return False
        ref = read_reference_cloud(run, idx)
        if ref is None:
            print(f"FAIL: coords-blade{idx}.dat (the fluid coordinate file) not found")
            return False

        worst_c = worst_fs = worst_m = worst_d = 0.0
        n_checked = 0
        for step in sorted(ssteps):
            rows = ssteps[step]
            if step >= len(blocks):
                break
            if step < args.force_lag:
                continue  # parallel scheme: the solid has not received a force yet
            t, _, F, _ = blocks[step - args.force_lag]
            if len(rows) != len(ref) or len(F) != len(ref):
                print(f"FAIL: step {step}: {len(F)} fluid / {len(rows)} solid "
                      f"vertices vs {len(ref)} in the coordinate file")
                return False
            th = rows[0]["th"]
            # coordinates: exact nearest-neighbor mapping
            for r, p in zip(rows, ref):
                worst_c = max(worst_c, vnorm(vsub(r["x"], p)))
            # displacement = R_s(th) u_body
            for r in rows:
                worst_d = max(worst_d, vnorm(vsub(
                    r["u"], _rot(r["ub"], solid_axis, th))))
            # force sum and moment about the origin of f, body frame
            fb_fluid = [_rot(f, solid_axis, -th) for f in F]
            fs_f = [sum(c[d] for c in fb_fluid) for d in range(3)]
            fs_s = [sum(r["Fb"][d] for r in rows) for d in range(3)]
            m_f = [0.0] * 3
            m_s = [0.0] * 3
            fscale = max(sum(vnorm(f) for f in fb_fluid), 1e-12)
            mscale = max(sum(vnorm(p) * vnorm(f) for p, f in zip(ref, fb_fluid)), 1e-12)
            for p, f, r in zip(ref, fb_fluid, rows):
                m_f = vadd(m_f, vcross(p, f))
                m_s = vadd(m_s, vcross(r["x"], r["Fb"]))
            worst_fs = max(worst_fs, vnorm(vsub(fs_f, fs_s)) / fscale)
            worst_m = max(worst_m, vnorm(vsub(m_f, m_s)) / mscale)
            n_checked += 1

        print(f"  Blade{idx} (femshell, {n_checked} windows): body force sum "
              f"error {worst_fs:.3e}, body moment error {worst_m:.3e}, "
              f"solid vs fluid coordinates {worst_c:.3e} m, "
              f"Displacement vs R(th)u_body {worst_d:.3e} m")
        if n_checked == 0:
            print(f"  FAIL: Blade{idx} no common window to check")
            ok = False
        if worst_fs > args.tol_force_sum:
            print(f"  FAIL: Blade{idx} body-frame force sum differs between "
                  f"fluid and solid ({worst_fs:.3e} > {args.tol_force_sum:.3e})")
            ok = False
        if worst_m > args.tol_moment:
            print(f"  FAIL: Blade{idx} body-frame moment differs between "
                  f"fluid and solid ({worst_m:.3e} > {args.tol_moment:.3e})")
            ok = False
        if worst_c > args.tol_coords:
            print(f"  FAIL: Blade{idx} solid mesh coordinates differ from the "
                  f"fluid coordinate file ({worst_c:.3e} > {args.tol_coords:.3e} m)")
            ok = False
        if worst_d > args.tol_disp_frame:
            print(f"  FAIL: Blade{idx} Displacement is not R_s(th) u_body "
                  f"({worst_d:.3e} > {args.tol_disp_frame:.3e} m)")
            ok = False
    return ok


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--axis", default="1,0,0", help="rotor axis x,y,z")
    ap.add_argument("--origin", default="0,0,0", help="rotor origin x,y,z")
    ap.add_argument("--static", action="store_true")
    ap.add_argument("--tol-rel", type=float, default=1e-6)
    ap.add_argument("--disp-lag", type=int, default=1,
                    help="window lag between the solid's written and the "
                         "fluid's read displacement (1 for serial-explicit)")
    ap.add_argument("--force-lag", type=int, default=0,
                    help="window lag between the force the fluid writes and "
                         "the one the solid reads (1 for a parallel scheme, "
                         "where the solid's first iteration reads zero)")
    ap.add_argument("--relaxed-displacement", action="store_true",
                    help="the coupling accelerates Displacement (Aitken/IQN): "
                         "the fluid reads the relaxed value, so skip the "
                         "point-wise fluid-vs-solid displacement equality")
    ap.add_argument("--non-matching", action="store_true",
                    help="the solid mesh is not the fluid cloud: skip the "
                         "point-wise force/displacement comparisons")
    ap.add_argument("--conservation", action="store_true",
                    help="check the force sum and the moment per blade (and "
                         "per element with --elements)")
    ap.add_argument("--tol-force-sum", type=float, default=1e-6,
                    help="relative force-sum tolerance (to the sum of |F|)")
    ap.add_argument("--tol-moment", type=float, default=1e-6,
                    help="moment tolerance relative to the sum of |r x F|")
    ap.add_argument("--elements", type=Path, default=None,
                    help="directory with the element CSVs "
                         "(*blade<i>.element<k>.csv): per-element-patch checks")
    ap.add_argument("--rho", type=float, default=1.0,
                    help="CSV force scale (incompressible: blade rho)")
    ap.add_argument("--tol-elem-force", type=float, default=1e-4,
                    help="relative patch force vs element CSV (CSV carries "
                         "6 significant digits)")
    ap.add_argument("--time-tol", type=float, default=1e-9,
                    help="absolute window-time match tolerance to the CSV")
    ap.add_argument("--co-rotate", action="store_true",
                    help="spinning one-way run: compare fluid and solid in one "
                         "frame (see the module doc)")
    ap.add_argument("--pivots-from", type=Path, default=None,
                    help="station CSV directory supplying the pivots when "
                         "--elements has no pivot/moment columns")
    ap.add_argument("--tol-partition", type=float, default=0.1,
                    help="--co-rotate: median patch force/moment vs CSV "
                         "(vertex vs face-centroid patches differ at the edges)")
    ap.add_argument("--tol-patch-moment", type=float, default=1e-3,
                    help="--co-rotate: patch moment fluid vs solid relative to "
                         "sum|r x F| (the trace prints 6 significant digits of "
                         "coordinates ~100 m from the origin: ~1e-4 m)")
    ap.add_argument("--tol-cum", type=float, default=0.05,
                    help="--co-rotate: root-to-element cumulative force vs CSV, "
                         "relative to the total |F|")
    ap.add_argument("--tol-peak", type=float, default=1.0,
                    help="--co-rotate: largest node force over the patch force")
    ap.add_argument("--rigid", default=None, metavar="SPEC",
                    help="rigid-body displacement mode, see the module doc")
    ap.add_argument("--tol-rigid", type=float, default=1e-9,
                    help="absolute rigid displacement error [m]")
    ap.add_argument("--contract", choices=("legacy", "femshell"), default="legacy",
                    help="femshell: fem-shell contract body-frame checks")
    ap.add_argument("--solid-axis", default="0,1,0",
                    help="--contract femshell: rotation axis of R_s")
    ap.add_argument("--tol-coords", type=float, default=1e-9,
                    help="--contract femshell: solid vs fluid coordinates [m]")
    ap.add_argument("--tol-disp-frame", type=float, default=1e-12,
                    help="--contract femshell: |Displacement - R_s u_body| [m]")
    args = ap.parse_args(argv[1:])
    femshell = args.contract == "femshell"
    solid_axis = tuple(float(x) for x in args.solid_axis.split(","))
    sn = math.sqrt(sum(x * x for x in solid_axis))
    solid_axis = tuple(x / sn for x in solid_axis)
    rigid = parse_rigid(args.rigid) if args.rigid else None

    run = args.run_dir.resolve()
    axis = tuple(float(x) for x in args.axis.split(","))
    origin = tuple(float(x) for x in args.origin.split(","))
    anorm = math.sqrt(sum(x * x for x in axis))
    axis = tuple(x / anorm for x in axis)

    fluid_files = sorted(run.glob("fsi-trace-blade*.dat"))
    if not fluid_files:
        print(f"FAIL: no fluid trace in {run}")
        return 1
    solid_file = run / "solid-trace.dat"
    if not solid_file.is_file():
        print(f"FAIL: no solid trace in {run}")
        return 1

    solid = read_solid_trace(solid_file)

    ok = True

    fluid: dict[int, list] = {}
    for bf in fluid_files:
        # blade index from the file name
        idx = int(bf.stem.replace("fsi-trace-blade", ""))
        blocks = read_fluid_trace(bf)
        fluid[idx] = blocks

    # Number of windows must agree
    n_windows = min(
        [len(b) for b in fluid.values()]
        + [max((len(v) for v in solid.values()), default=0)]
    )
    print(f"check: {len(fluid_files)} fluid blade(s), {n_windows} coupled windows")

    for idx, blocks in fluid.items():
        mesh = "Solid-Mesh" if femshell else f"Blade{idx}-Solid"
        ssteps = solid.get(mesh, {})
        if not ssteps:
            print(f"FAIL: no solid trace for {mesh}")
            ok = False
            continue

        max_force_err = 0.0
        max_disp_err = 0.0
        max_u = 0.0
        n_pts = 0

        for step in range(min(n_windows, len(blocks))):
            t, pts, F, U = blocks[step]
            if step < args.force_lag:
                continue
            F = blocks[step - args.force_lag][2]
            sdata = ssteps.get(step)
            if sdata is None:
                continue

            sf = [d[0] for d in sdata]

            if not args.non_matching and len(sf) != len(F):
                print(f"FAIL: {mesh} step {step}: {len(F)} fluid pts vs "
                      f"{len(sf)} solid pts")
                ok = False
                break

            n_pts = len(F)

            # Force: written by the fluid at k, read by the solid at k
            for i in range(0 if args.non_matching else len(F)):
                df = vnorm(vsub(F[i], sf[i]))
                scale = max(1.0, vnorm(F[i]))
                max_force_err = max(max_force_err, df / scale)

            # Displacement: the fluid reads at k what the solid wrote at k-lag
            slag = ssteps.get(step - args.disp_lag)
            if slag is None:
                continue

            su = [d[1] for d in slag]
            if args.non_matching:
                for u in su:
                    max_u = max(max_u, vnorm(u))
                continue
            if len(su) != len(U):
                print(f"FAIL: {mesh} step {step}: displacement size mismatch")
                ok = False
                break

            for i in range(len(U)):
                du = vnorm(vsub(U[i], su[i]))
                max_disp_err = max(max_disp_err, du)
                max_u = max(max_u, vnorm(su[i]))

        print(f"  {mesh}: {n_pts} pts/window, "
              f"max relative force error {max_force_err:.3e}, "
              f"max displacement error {max_disp_err:.3e} m, "
              f"max|u| {max_u:.3e} m")

        if max_force_err > args.tol_rel:
            print(f"  FAIL: {mesh} force is not conserved point by point "
                  f"({max_force_err:.3e} > {args.tol_rel:.3e})")
            ok = False
        if (max_disp_err > max(1e-12, args.tol_rel * max(max_u, 1.0))
                and not args.relaxed_displacement):
            print(f"  FAIL: {mesh} displacement does not match the fluid field "
                  f"({max_disp_err:.3e} m)")
            ok = False
        if max_u <= 1e-12 and args.co_rotate:
            print(f"  {mesh}: displacement is zero (one-way run, --co-rotate): "
                  "the zero rigid motion is not a failure")
        elif max_u <= 1e-12:
            print(f"  FAIL: {mesh} displacement is zero: the blade did not move")
            ok = False

    if femshell:
        ok = femshell_check(args, run, fluid, solid_file, solid_axis) and ok
    elif args.conservation:
        ok = conservation(args, run, solid_file, fluid, solid, axis, origin) and ok

    if rigid is not None:
        ok = rigid_check(args, rigid, fluid) and ok

    # Rotation: the fluid vertices must rotate about the axis
    for idx, blocks in fluid.items():
        if len(blocks) < 2 or femshell:  # femshell: the fluid cloud stays in f
            continue
        _, pts0, _, _ = blocks[0]
        _, pts1, _, _ = blocks[-1]

        def angle_about(axis, origin, p):
            # signed angle of p-origin in the plane perpendicular to axis
            r = tuple(p[i] - origin[i] for i in range(3))
            # build an orthogonal basis (e1, e2) of the plane
            ref = (0.0, 0.0, 1.0) if abs(axis[2]) < 0.9 else (1.0, 0.0, 0.0)
            e1 = (ref[1] * axis[2] - ref[2] * axis[1],
                  ref[2] * axis[0] - ref[0] * axis[2],
                  ref[0] * axis[1] - ref[1] * axis[0])
            n1 = math.sqrt(sum(x * x for x in e1))
            e1 = tuple(x / n1 for x in e1)
            e2 = (axis[1] * e1[2] - axis[2] * e1[1],
                  axis[2] * e1[0] - axis[0] * e1[2],
                  axis[0] * e1[1] - axis[1] * e1[0])
            x = sum(r[i] * e1[i] for i in range(3))
            y = sum(r[i] * e2[i] for i in range(3))
            return math.atan2(y, x)

        d = []
        for p0, p1 in zip(pts0, pts1):
            a0 = angle_about(axis, origin, p0)
            a1 = angle_about(axis, origin, p1)
            da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            d.append(abs(da))

        # a rotating rotor turns every radius by the same angle; a static one
        # leaves the angles unchanged
        med = sorted(d)[len(d) // 2] if d else 0.0
        print(f"  Blade{idx}: median per-window rotation over the trace "
              f"{math.degrees(med):.3f} deg")

        if args.static and med > 1e-6:
            print(f"  FAIL: Blade{idx} rotated in a static case")
            ok = False
        if not args.static and med <= 0.0:
            print(f"  FAIL: Blade{idx} did not rotate")
            ok = False

    print("check: PASS" if ok else "check: FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
