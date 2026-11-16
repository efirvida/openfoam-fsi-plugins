#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Does the OpenFOAM rotor follow the solid-published Theta? (S11, fem-shell contract)

Compares, step by step, the turbine azimuth of the fluid run
(`postProcessing/turbines/<t>/turbine.csv`, column `angle_deg`, one row per time
step; for implicit coupling the last row of each time) with the Theta the dummy solid published for the same window
(`solid-trace.dat`, column `th`, rad; window k <-> csv time k, i.e. the
window that ends at that time). Angles are compared modulo 360 deg.

Usage:
    check_theta_follow.py <run-dir> [--csv FILE] [--offset-deg D] [--lag N]
                          [--skip N] [--tol-deg T]

  --offset-deg D  azimuth offset of the blade the csv angle refers to
                  (default 0: the turbine angle is the blade 1 azimuth)
  --lag N         row k is compared with the solid step k-N (default 0)
  --tol-deg T     largest accepted |difference| (default 1e-4 deg)

Exit code 0 when every compared step is within tolerance, 1 otherwise.
"""
import argparse
import csv
import math
import sys
from pathlib import Path


def read_theta(path: Path) -> dict[int, float]:
    """{window: Theta [rad]} of a femshell solid trace.

    The trace has one step per coupling iteration; the dummy publishes the same
    Theta throughout a window, so consecutive steps with the same Theta are one
    window (explicit coupling: one step per window)."""
    thetas: list[float] = []
    seen: dict[int, float] = {}
    for line in path.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        v = line.split()
        if len(v) < 19:
            raise SystemExit("check_theta_follow: needs the 19-column solid trace "
                             "of 'solverdummy --contract femshell'")
        seen.setdefault(int(v[0]), float(v[12]))
    for step in sorted(seen):
        if not thetas or abs(seen[step] - thetas[-1]) > 1e-12:
            thetas.append(seen[step])
    return dict(enumerate(thetas))


def read_angles(path: Path) -> list[float]:
    """Angle of the last row of each distinct time (implicit coupling writes one
    row per iteration; the last one is the converged state)."""
    last: dict[str, float] = {}
    with path.open() as fh:
        for r in csv.DictReader(fh):
            last[r["time"]] = float(r["angle_deg"])
    return list(last.values())


def wrap(d: float) -> float:
    return (d + 180.0) % 360.0 - 180.0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--csv", type=Path, default=None)
    ap.add_argument("--offset-deg", type=float, default=0.0)
    ap.add_argument("--lag", type=int, default=0)
    ap.add_argument("--skip", type=int, default=0,
                    help="ignore the first N times (the first window reads the "
                         "initial Theta)")
    ap.add_argument("--tol-deg", type=float, default=1e-4)
    args = ap.parse_args(argv[1:])

    run = args.run_dir.resolve()
    csv_path = args.csv
    if csv_path is None:
        found = sorted(run.glob("postProcessing/turbines/*/turbine.csv"))
        if not found:
            print(f"theta follow: FAIL: no turbine.csv under {run}/postProcessing/turbines")
            return 1
        csv_path = found[0]
    solid_file = run / "solid-trace.dat"
    if not solid_file.is_file():
        print(f"theta follow: FAIL: no {solid_file}")
        return 1

    theta = read_theta(solid_file)
    angles = read_angles(csv_path)
    worst = 0.0
    n = 0
    for k, ang in enumerate(angles):
        if k < args.skip:
            continue
        step = k - args.lag
        if step not in theta:
            continue
        diff = wrap(ang - args.offset_deg - math.degrees(theta[step]))
        worst = max(worst, abs(diff))
        n += 1
    print(f"theta follow: {n} steps compared ({csv_path.name} vs {solid_file.name}, "
          f"lag {args.lag}, offset {args.offset_deg} deg), max |angle - Theta| = {worst:.3e} deg")
    if n == 0:
        print("theta follow: FAIL: no step in common")
        return 1
    if worst > args.tol_deg:
        print(f"theta follow: FAIL: difference above {args.tol_deg} deg")
        return 1
    print("theta follow: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
