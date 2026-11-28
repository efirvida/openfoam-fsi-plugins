#!/usr/bin/env python3
"""Sanity check: cl from the XFOIL table (solver cl and integrated Cp) vs the
tabulated OSU polar, over the alphas where both exist.
Usage: check_vs_polar.py TABLE.csv POLAR.dat [--step N]"""
import argparse
import csv
import re
import sys

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("table")
ap.add_argument("polar")
ap.add_argument("--step", type=float, default=2.0, help="print every N deg (default 2)")
a = ap.parse_args()
pol = np.array([[float(t) for t in m.split()[:3]] for m in re.findall(r"\(([^)]*)\)", "".join(l for l in open(a.polar) if not l.startswith("//")))
                if len(m.split()) >= 3])
pol = pol[np.argsort(pol[:, 0])]
cl, cn, bad = {}, {}, []
for r in csv.DictReader(open(a.table)):
    al = float(r["alpha_deg"])
    if r["converged"] == "1":
        cl[al], cn[al] = float(r["cl"]), float(r["cn_int"])
    else:
        bad.append(al)
lo, hi = pol[0, 0], pol[-1, 0]
rows = [(al, cl[al], cn[al] * np.cos(np.radians(al)), np.interp(al, pol[:, 0], pol[:, 1]))
        for al in sorted(cl) if lo <= al <= hi]
print("alpha  cl_xfoil  cl_int(cn cos a)  cl_polar  d_int  d_polar")
for al, c, ci, cp in rows:
    if abs(al / a.step - round(al / a.step)) < 1e-6:
        print(f"{al:5.1f} {c:9.3f} {ci:12.3f} {cp:11.3f} {ci - c:7.3f} {c - cp:7.3f}")
x = np.array(rows)
for name, m in (("alpha<=8", x[:, 0] <= 8), ("alpha>8", x[:, 0] > 8)):
    if m.any():
        print(f"{name}: n={m.sum()} max|int-xfoil|={abs(x[m,2]-x[m,1]).max():.3f} "
              f"rms(xfoil-polar)={np.sqrt(np.mean((x[m,1]-x[m,3])**2)):.3f}")
print("non-converged alphas:", sorted(set(bad)))
