#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Spanwise alpha drop per element between two times of one run.

Usage: element_span_ratio.py <run-dir> [--t0 T] [--t1 T] [--every N] [--blade B]

Reads the element CSVs of `postProcessing/actuatorLineElements` and prints, for
every N-th element, its axial position y [m], the angle of attack at t0 and t1
(default the first and the third time written) and alpha(t1)/alpha(t0): the
spanwise pattern of an outboard load collapse (compare with the position of
mesh refinement interfaces).
"""
import argparse
import csv
import re
import sys
from pathlib import Path


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--t0", type=float, default=None)
    ap.add_argument("--t1", type=float, default=None)
    ap.add_argument("--every", type=int, default=10)
    ap.add_argument("--blade", type=int, default=1)
    a = ap.parse_args(argv[1:])
    files = sorted(a.run_dir.glob(
        f"postProcessing/actuatorLineElements/*/turbine.blade{a.blade}.element*.csv"),
        key=lambda f: int(re.search(r"element(\d+)\.csv$", f.name).group(1)))
    if not files:
        print("no element CSV found")
        return 1
    data = {}
    for f in files:
        idx = int(re.search(r"element(\d+)\.csv$", f.name).group(1))
        with f.open() as fh:
            data[idx] = list(csv.DictReader(fh))
    times = sorted({float(r["time"]) for rows in data.values() for r in rows})
    t0 = a.t0 if a.t0 is not None else times[0]
    t1 = a.t1 if a.t1 is not None else times[min(2, len(times) - 1)]
    print(f"alpha(t={t1}) / alpha(t={t0}) per element (every {a.every}th); y = axial position at t0")
    print("  elem   radius_z      y     alpha0  alpha1  ratio")
    for idx in sorted(data):
        if idx % a.every:
            continue
        r0 = next(r for r in data[idx] if abs(float(r["time"]) - t0) < 1e-9)
        r1 = next((r for r in data[idx] if abs(float(r["time"]) - t1) < 1e-9), None)
        if r1 is None:
            continue
        a0, a1 = float(r0["alpha_deg"]), float(r1["alpha_deg"])
        print(f"  {idx:4d}  {float(r0['z']):8.2f} {float(r0['y']):7.2f}  {a0:6.2f}  {a1:6.2f}  {a1 / a0 if a0 else float('nan'):5.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
