#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Chord axis and leading-edge side of an blade STL section (ASCII or binary).

Usage: stl_section_le.py <stl> <z> [--tol DZ]

Takes the vertices within DZ (default 0.35 m) of the plane z, finds the axis of
largest extent (the chord) and, for both ends of it, the blade thickness (spread
along the other in-plane axis) at 5 % and 15 % of the chord from the tip of the
section: the leading edge is the end whose thickness grows fastest (round nose),
the trailing edge the end that stays thin. Prints which end is the LE.
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np


def load(path: Path) -> np.ndarray:
    raw = path.read_bytes()
    if raw[:5] == b"solid" and b"facet" in raw[:600]:
        return np.array(re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)",
                                   raw.decode(errors="ignore")), float)
    n = int.from_bytes(raw[80:84], "little")
    rec = np.frombuffer(raw[84:84 + 50 * n], dtype=np.dtype(
        [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return rec["v"].reshape(-1, 3).astype(float)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stl", type=Path)
    ap.add_argument("z", type=float)
    ap.add_argument("--tol", type=float, default=0.35)
    a = ap.parse_args(argv[1:])
    v = np.unique(load(a.stl).round(5), axis=0)
    s = v[abs(v[:, 2] - a.z) < a.tol]
    if len(s) < 8:
        print("too few vertices in the section")
        return 1
    ext = s[:, :2].max(0) - s[:, :2].min(0)
    ci = int(np.argmax(ext))
    ti = 1 - ci
    lo, hi = s[:, ci].min(), s[:, ci].max()
    c = hi - lo
    names = "xy"
    print(f"z {a.z}: {len(s)} vertices, chord axis {names[ci]} (extent {c:.3f} m), "
          f"thickness axis {names[ti]} (extent {ext[ti]:.3f} m)")
    res = {}
    for end, sign in (("min", 1), ("max", -1)):
        row = []
        for frac in (0.05, 0.15):
            lim = lo + frac * c if sign > 0 else hi - frac * c
            m = s[:, ci] <= lim if sign > 0 else s[:, ci] >= lim
            row.append(float(np.ptp(s[m, ti])) if m.sum() > 1 else 0.0)
        res[end] = row
        print(f"  {names[ci]}{end} end: thickness within 5 % / 15 % chord = {row[0]:.3f} / {row[1]:.3f} m")
    le = "min" if res["min"][1] > res["max"][1] else "max"
    print(f"=> leading edge at {names[ci]}{le} (round nose: thicker within 15 % of the end)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
