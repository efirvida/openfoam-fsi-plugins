#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Upper/lower classification of exported blade-surface faces near the leading edge.

fsi-surface-pressure-forces T5 (L35): the pressure export matches the upper taps but
the lower x/c < 0.06 bins carry suction instead of stagnation. For each element
nearest the given r/R, at one exported time, prints the faces with x/c below
--xc-max split by the normal class (n.nE > 0.1, < -0.1, |n.nE| <= 0.1) and by the
centroid-fallback side, with their count, area and area-mean face Cp
(-(F.n)/(A q)), plus one `patch` line per element (x/c range
and span, faces at x/c < 0 and their mean Cp), using the same nE and q as compareChordwiseCp.py --export-run.
Pure reader.

Usage:
    diagnoseExportSides.py runs-t5/pressure --stations 0.30 0.63 0.95 --xc-max 0.1
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compareChordwiseCp as cc  # noqa: E402
import comparePhaseVI  # noqa: E402


def classify(nodes, q, rho):
    n = np.column_stack([nodes["nx"], nodes["ny"], nodes["nz"]])
    pos = np.column_stack([nodes["x"], nodes["y"], nodes["z"]])
    area = np.asarray(nodes["area"], float)
    force = cc.nodal_force(nodes, rho)
    _, vectors = np.linalg.eigh((n * area[:, None]).T @ n)
    nE = vectors[:, -1]
    if float(force.sum(axis=0) @ nE) < 0.0:
        nE = -nE
    ns = n @ nE
    centre = (pos * area[:, None]).sum(axis=0) / area.sum()
    side = (pos - centre) @ nE
    cp = -np.einsum("ij,ij->i", force, n) / (area * q)
    return ns, side, cp, area, np.asarray(nodes["chord_fraction"], float)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    ap.add_argument("--stations", type=float, nargs="+", default=[0.30, 0.63, 0.95])
    ap.add_argument("--xc-max", type=float, default=0.1)
    ap.add_argument("--rho", type=float, default=1.0)
    ap.add_argument("--time", type=float, default=None, help="exported time (default: last)")
    args = ap.parse_args(argv)
    try:
        run = cc.read_export_run(args.run)
    except cc.BadInput as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    t = run.times()[-1] if args.time is None else min(run.times(), key=lambda s: abs(s - args.time))
    radius = float(comparePhaseVI.load_config(comparePhaseVI.DEFAULT_CONFIG)["turbine"]["radius"])
    elements = [(comparePhaseVI.r_over_r_from_root_dist(run.stations[(t, s)]["root_dist"], radius), s)
                for s in run.nodes[t]]
    print(f"{args.run}: t={t:g}, faces with x/c < {args.xc_max}")
    print(f"{'r/R':>5} {'class':>10} {'fallback':>8} {'n':>5} {'area':>10} {'cp_mean':>8} {'xc_min':>6} {'xc_max':>6}")
    for target in args.stations:
        rr, s = min(elements, key=lambda e: abs(e[0] - target))
        nodes = run.nodes[t][s]
        q = 0.5 * args.rho * cc._rel_velocity(run, run.stations[(t, s)]["root_dist"], t) ** 2
        ns, side, cp, area, xc = classify(nodes, q, args.rho)
        near = xc < args.xc_max
        print(f"{rr:5.2f} {'patch':>10} {'x/c':>8} {xc.size:5d} {area.sum():10.3e} {'':>8} "
              f"{xc.min():6.3f} {xc.max():6.3f}  span {xc.max() - xc.min():.3f}, "
              f"faces x/c<0: {int((xc < 0).sum())} (cp {cp[xc < 0].mean() if (xc < 0).any() else float('nan'):.3f})")
        classes = (("ns>+0.1", ns > cc.SIDE_NORMAL_MIN), ("ns<-0.1", ns < -cc.SIDE_NORMAL_MIN),
                   ("|ns|<=0.1", np.abs(ns) <= cc.SIDE_NORMAL_MIN))
        for name, mask in classes:
            for fb_name, fb in (("+", side >= 0.0), ("-", side < 0.0)):
                sel = near & mask & fb
                if not sel.any():
                    continue
                print(f"{rr:5.2f} {name:>10} {fb_name:>8} {int(sel.sum()):5d} {area[sel].sum():10.3e} "
                      f"{(cp[sel] * area[sel]).sum() / area[sel].sum():8.3f} {xc[sel].min():6.3f} {xc[sel].max():6.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
