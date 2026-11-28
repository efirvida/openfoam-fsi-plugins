#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Per-time range of the end-effect angle phi over the element CSVs of one run.

Usage: element_phi_scan.py <run-dir> [--blade N] [--element E]

Reads `postProcessing/actuatorLineElements/*/turbine.blade<N>.element*.csv`
(columns time, root_dist, rel_vel_mag, end_effect_factor, end_effect_phi_deg,
alpha_deg) and prints, for every time, the elements with the smallest phi (the
Glauert factor divides by sin(phi); phi <= 0 overflows exp(), a floating-point
exception) and the ranges of phi, relative velocity and end-effect factor.
"""
import argparse
import csv
import re
import sys
from pathlib import Path


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--blade", type=int, default=1)
    ap.add_argument("--element", type=int, default=None,
                    help="also print the time trace (|relVel|, alpha, phi, fy) of this element")
    args = ap.parse_args(argv[1:])
    files = sorted(args.run_dir.glob(
        f"postProcessing/actuatorLineElements/*/turbine.blade{args.blade}.element*.csv"))
    if not files:
        print("no element CSV found")
        return 1
    per_time: dict[str, list[tuple[int, dict]]] = {}
    for f in files:
        idx = int(re.search(r"element(\d+)\.csv$", f.name).group(1))
        with f.open() as fh:
            for r in csv.DictReader(fh):
                per_time.setdefault(r["time"], []).append((idx, r))
    for t in sorted(per_time, key=float):
        rows = per_time[t]
        phi = [(float(r["end_effect_phi_deg"]), i, float(r["root_dist"])) for i, r in rows]
        rv = [float(r["rel_vel_mag"]) for _, r in rows]
        ef = [float(r["end_effect_factor"]) for _, r in rows]
        lo = min(phi)
        print(f"t {t}: {len(rows)} elements, phi {lo[0]:.3f}..{max(phi)[0]:.3f} deg "
              f"(min at element {lo[1]}, rootDist {lo[2]:.3f}), |relVel| {min(rv):.2f}..{max(rv):.2f}, "
              f"end-effect factor {min(ef):.4f}..{max(ef):.4f}")
    if args.element is not None:
        print(f"element {args.element}: time |relVel| alpha_deg phi_deg fy")
        for t in sorted(per_time, key=float):
            for i, r in per_time[t]:
                if i == args.element:
                    print(f"  {t} {float(r['rel_vel_mag']):.2f} {float(r['alpha_deg']):.3f} "
                          f"{float(r['end_effect_phi_deg']):.3f} {float(r['fy']):.0f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
