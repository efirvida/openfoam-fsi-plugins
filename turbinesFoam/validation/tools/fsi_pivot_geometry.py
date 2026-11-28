#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""ALM pivot line against the blade surface, and implied surface pressure.

Two diagnostics of an asm-mesh FSI smoke (fsi-surface-pressure-forces T7):

``pivots``  per element offset between the ALM pivot (station CSV `pivot_x..z`,
            quarter chord of the element) and the quarter chord of the STL
            section at the same span, split in axial (y, along the rotor axis)
            and tangential (x) components, raw and with the precone removed.
            The turbine source rotates every element point about the
            tangential direction by -coneAngle
            (`axialFlowTurbineALSource.C`, `rotateVector(point, origin_,
            azimuthalDirection_, -coneAngleRadians)`); the STL of
            `geometry/metadata/iea15mw_blade.json` is the unconed blade
            (span 3.97..120.97 m), so the raw axial offset is r sin(cone).
``pressure`` per element max/median of |F_i| / (A_i q) over the exported
            nodal forces of one window (fsi-trace-blade<i>.dat), q = 1/2 rho
            Vrel^2 of the element: the surface pressure in dynamic pressures
            that the export implies. Physical values are 1-3 (|cp| of the
            table); a divergent value is a kappa pole of the pressure export
            (`bladeSurfaceSource.C` kappa = normalE/sumNormal).

Usage:
    fsi_pivot_geometry.py pivots   RUN [--cone 4] [--rpm 7.518] [--time-index 0]
    fsi_pivot_geometry.py pressure RUN STL [--rho 1.225] [--window 0] [--rpm ..]

RUN holds `coords-blade1.dat`, `fsi-trace-blade1.dat`, and
`postProcessing/bladeSurface/*.blade1.surface.csv` (pressure run, with pivots)
and `postProcessing/actuatorLineElements/0/*.blade1.element<e>.csv`.
Patch membership of the nodes is nearest pivot along z of the unrotated
construction frame (approximate: it reproduces the C++ partition to ~5 %).
"""

from __future__ import annotations

import argparse
import csv
import math
import struct
import sys
from pathlib import Path

import numpy as np

AXIS = np.array([0.0, -1.0, 0.0])
VERTICAL = np.array([0.0, 0.0, 1.0])


def rotate_about(p, axis, angle):
    """Rodrigues rotation of `p` about the unit `axis` through the origin."""
    axis = np.asarray(axis, float)
    axis = axis / np.linalg.norm(axis)
    p = np.asarray(p, float)
    return (p * math.cos(angle) + np.cross(axis, p) * math.sin(angle)
            + axis * (p @ axis) * (1.0 - math.cos(angle)))


def section_chord(points_xy, max_points=600):
    """(leading edge, trailing edge, chord) of a section given as (n, 2) points.

    Chord = farthest pair; the leading edge is the end nearer the maximum
    thickness station (thickness peaks before mid chord).
    """
    pts = np.unique(np.round(np.asarray(points_xy, float), 6), axis=0)
    if len(pts) > max_points:
        pts = pts[:: math.ceil(len(pts) / max_points)]
    d2 = ((pts[:, None, :] - pts[None, :, :]) ** 2).sum(-1)
    i, j = np.unravel_index(d2.argmax(), d2.shape)
    a, b = pts[i], pts[j]
    chord = float(np.linalg.norm(b - a))
    u = (b - a) / chord
    n = np.array([-u[1], u[0]])
    t = (pts - a) @ u
    w = np.abs((pts - a) @ n)
    frac = t[w.argmax()] / chord
    return (a, b, chord) if frac < 0.5 else (b, a, chord)


def pivot_offsets(pivots, surface, cone_deg=0.0, azimuth_deg=0.0, band=0.12):
    """Per element offsets of the ALM pivot from the STL quarter chord.

    `pivots` (n, 3) are in the frame of the window (rotated `azimuth_deg` about
    the rotor axis -y); `surface` (m, 3) is the reference STL cloud
    (construction frame). Returns one dict per element with the raw offset and
    the offset after the azimuth and the cone were removed; `axial` is along y
    (rotor axis), `tangential` along x (chord), both pivot minus STL.
    """
    th = math.radians(azimuth_deg)
    azim_dir = np.cross(AXIS, VERTICAL)
    out = []
    for p in np.asarray(pivots, float):
        base = rotate_about(p, AXIS, -th)
        dec = rotate_about(base, azim_dir, math.radians(cone_deg))
        row = {}
        for tag, q in (("raw", base), ("decone", dec)):
            sel = np.abs(surface[:, 2] - q[2]) < band
            if sel.sum() < 10:
                row.update({f"axial_{tag}": math.nan, f"tangential_{tag}": math.nan})
                continue
            le, te, chord = section_chord(surface[sel][:, :2])
            qc = le + 0.25 * (te - le)
            row[f"axial_{tag}"] = float(q[1] - qc[1])
            row[f"tangential_{tag}"] = float(q[0] - qc[0])
            row[f"chord_{tag}"] = chord
        row["z_raw"] = float(base[2])
        row["z_decone"] = float(dec[2])
        out.append(row)
    return out


def implied_pressure(forces, areas, element, q):
    """Per element max / median of |F_i|/(A_i q_e) of the nodal forces."""
    forces = np.asarray(forces, float)
    areas = np.asarray(areas, float)
    element = np.asarray(element)
    q = np.asarray(q, float)
    value = np.linalg.norm(forces, axis=1) / np.maximum(areas, 1e-300) / q[element]
    n = len(q)
    mx = np.full(n, math.nan)
    md = np.full(n, math.nan)
    for e in range(n):
        v = value[element == e]
        if len(v):
            mx[e], md[e] = v.max(), np.median(v)
    return {"max": mx, "median": md}


def read_stl(path):
    """(unique vertices in first-appearance order, vertex areas, area vectors)."""
    data = Path(path).read_bytes()
    n = struct.unpack("<I", data[80:84])[0]
    rec = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype(
        [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    v = rec["v"].reshape(-1, 3).astype(float)
    key = np.round(v * 1e5).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    order = np.argsort(first)
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    tri = rank[inv.ravel()].reshape(-1, 3)
    uniq = v[first[order]]
    p = uniq[tri]
    area = 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    va = np.zeros(len(uniq))
    for k in range(3):
        np.add.at(va, tri[:, k], area / 3.0)
    return uniq, va


def read_blade_csv(run, blade=1, index=0):
    """Pivots, root_dist of the `index`-th time block of the station CSV."""
    files = sorted((Path(run) / "postProcessing" / "bladeSurface").glob(f"*blade{blade}.surface.csv"))
    rows = list(csv.DictReader(files[0].open()))
    times = sorted({r["time"] for r in rows}, key=float)
    sel = [r for r in rows if r["time"] == times[index]]
    piv = np.array([[float(r[k]) for k in ("pivot_x", "pivot_y", "pivot_z")] for r in sel])
    return float(times[index]), piv


def read_trace_window(path, window):
    """Forces (n, 3) of the `window`-th block of an fsi trace."""
    blocks, cur = [], None
    for line in Path(path).read_text().splitlines():
        if line.startswith("# t"):
            cur = []
            blocks.append(cur)
        elif line and not line.startswith("#") and cur is not None:
            cur.append([float(x) for x in line.split()[4:7]])
    return np.array(blocks[window])


def _pivots_cmd(args):
    run = Path(args.run)
    ref = np.loadtxt(run / "coords-blade1.dat")
    t, piv = read_blade_csv(run, 1, args.time_index)
    az = math.degrees(args.rpm * 2 * math.pi / 60.0 * t)
    rows = pivot_offsets(piv, ref, args.cone, az)
    print(f"# t {t} azimuth {az:.4f} deg, cone {args.cone} deg")
    print("# e z_raw axial_raw tang_raw | z_decone axial_decone tang_decone chord")
    for e, r in enumerate(rows):
        print(e, *(f"{r.get(k, math.nan):.3f}" for k in (
            "z_raw", "axial_raw", "tangential_raw", "z_decone",
            "axial_decone", "tangential_decone", "chord_decone")))
    return 0


def _pressure_cmd(args):
    run = Path(args.run)
    uniq, area = read_stl(args.stl)
    t, piv = read_blade_csv(run, 1, args.window)
    az = args.rpm * 2 * math.pi / 60.0 * t
    piv = np.array([rotate_about(p, AXIS, -az) for p in piv])
    forces = read_trace_window(run / "fsi-trace-blade1.dat", args.window)
    vrel = []
    for e in range(len(piv)):
        f = next(iter((run / "postProcessing" / "actuatorLineElements").glob(f"*/*blade1.element{e}.csv")))
        vrel.append(float(next(csv.DictReader(f.open()))["rel_vel_mag"]))
    q = 0.5 * args.rho * np.array(vrel) ** 2
    element = np.abs(uniq[:, 2][:, None] - piv[None, :, 2]).argmin(1)
    out = implied_pressure(forces, area, element, q)
    print("# e max|F|/(A q) median")
    for e in range(len(q)):
        print(e, f"{out['max'][e]:.2f}", f"{out['median'][e]:.2f}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("pivots")
    a.add_argument("run")
    a.add_argument("--cone", type=float, default=4.0)
    a.add_argument("--rpm", type=float, default=7.518)
    a.add_argument("--time-index", type=int, default=0)
    a.set_defaults(func=_pivots_cmd)
    b = sub.add_parser("pressure")
    b.add_argument("run")
    b.add_argument("stl")
    b.add_argument("--rho", type=float, default=1.225)
    b.add_argument("--rpm", type=float, default=7.518)
    b.add_argument("--window", type=int, default=0)
    b.set_defaults(func=_pressure_cmd)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
