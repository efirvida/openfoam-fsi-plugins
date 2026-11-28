#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Is the fem-shell frame-f blade surface placed on the ALM element line?

Usage: surface_placement_check.py <run-dir> <stl> [--root-offset 3.97]
         [--time T] [--angle-deg A] [--every N] [--blade B] [--span x,y,z]

Re-does, in Python, the placement of `surfaceFrame bladeRoot` (bladeSurfaceSampler
rawToCanonical + canonicalToGlobal: canonical = (-y_f, x_f, z_f + offset), global =
origin + x_c*normal + y_c*chord + z_c*span with chord = the reference chord
direction (the direction of motion of the blade at azimuth 0), span = unit(tip - root
element point) and normal = chord ^ span) for a blade at azimuth 0 and compares, per
element, with the element position written to the element CSV at time T (rotated back
by the turbine angle A): the quarter-chord point of the placed section (leading edge
at the +chord end, 0.25 chord behind it) against the element position along the
chord, and the axial offset. Prints the differences [m] and whether the leading edge
faces the chord reference direction (the motion of the blade).
"""
import argparse
import csv
import math
import re
import sys
from pathlib import Path

import numpy as np


def load_stl(path: Path) -> np.ndarray:
    raw = path.read_bytes()
    if raw[:5] == b"solid" and b"facet" in raw[:600]:
        v = np.array(re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)",
                                raw.decode(errors="ignore")), float)
    else:
        n = int.from_bytes(raw[80:84], "little")
        rec = np.frombuffer(raw[84:84 + 50 * n], dtype=np.dtype(
            [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
        v = rec["v"].reshape(-1, 3).astype(float)
    return np.unique(v.round(6), axis=0)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("stl", type=Path)
    ap.add_argument("--root-offset", type=float, default=3.97)
    ap.add_argument("--time", type=float, default=0.0187)
    ap.add_argument("--angle-deg", type=float, default=0.0)
    ap.add_argument("--every", type=int, default=20)
    ap.add_argument("--blade", type=int, default=1)
    ap.add_argument("--chord", default="1,0,0", help="chord reference direction (default 1,0,0)")
    ap.add_argument("--span", default=None,
                    help="span direction of the placement (default: unit(tip - root element point), "
                         "what axialFlowTurbineALSource injects); e.g. the cone-only direction 0,-0.0698,0.9976")
    ap.add_argument("--axis", default="0,1,0", help="rotor axis (default 0,1,0)")
    a = ap.parse_args(argv[1:])

    files = sorted(a.run_dir.glob(
        f"postProcessing/actuatorLineElements/*/turbine.blade{a.blade}.element*.csv"),
        key=lambda f: int(re.search(r"element(\d+)\.csv$", f.name).group(1)))
    pos = {}
    for f in files:
        idx = int(re.search(r"element(\d+)\.csv$", f.name).group(1))
        for r in csv.DictReader(f.open()):
            if abs(float(r["time"]) - a.time) < 1e-9:
                pos[idx] = np.array([float(r["x"]), float(r["y"]), float(r["z"])])
    if not pos or 0 not in pos:
        print("element CSVs (with element0 and the tip) needed; set writeElementPerf for all elements")
        return 1
    # rotate the element positions back to azimuth 0 about the rotor axis
    axis = np.array([float(x) for x in a.axis.split(",")])
    axis /= np.linalg.norm(axis)
    th = -math.radians(a.angle_deg)
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    R = np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K
    pos = {i: R @ p for i, p in pos.items()}
    last = max(pos)
    span = (np.array([float(x) for x in a.span.split(",")]) if a.span
            else pos[last] - pos[0])
    span /= np.linalg.norm(span)
    chord = np.array([float(x) for x in a.chord.split(",")])
    chord /= np.linalg.norm(chord)
    normal = np.cross(chord, span)
    normal /= np.linalg.norm(normal)
    v = load_stl(a.stl)
    xc, yc, zc = -v[:, 1], v[:, 0], v[:, 2] + a.root_offset
    X = np.outer(xc, normal) + np.outer(yc, chord) + np.outer(zc, span)
    print(f"span {np.round(span, 4)} chord {np.round(chord, 4)} normal {np.round(normal, 4)} (elements 0..{last} at t={a.time})")
    print("  elem  d_chord[m]  d_normal[m]  d_span[m]  chord[m]  LE faces +chord")
    for i in sorted(pos):
        if i % a.every:
            continue
        s = X @ span
        s_el = pos[i] @ span
        sel = np.abs(s - s_el) < 0.4
        if sel.sum() < 6:
            print(f"  {i:4d}  too few section vertices")
            continue
        q = X[sel] @ chord
        c = q.max() - q.min()
        # leading edge end: thicker within 15 % of the chord (round nose)
        nn = X[sel] @ normal
        thick_hi = np.ptp(nn[q >= q.max() - 0.15 * c]) if (q >= q.max() - 0.15 * c).sum() > 1 else 0
        thick_lo = np.ptp(nn[q <= q.min() + 0.15 * c]) if (q <= q.min() + 0.15 * c).sum() > 1 else 0
        le_plus = thick_hi > thick_lo
        qc = (q.max() - 0.25 * c) if le_plus else (q.min() + 0.25 * c)
        print(f"  {i:4d}  {pos[i] @ chord - qc:10.3f}  {pos[i] @ normal - nn.mean():11.3f}  "
              f"{s_el - s[sel].mean():9.3f}  {c:8.3f}  {'yes' if le_plus else 'NO'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
