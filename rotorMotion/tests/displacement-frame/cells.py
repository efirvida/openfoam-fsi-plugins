#!/usr/bin/env python3
"""Largest difference of cellDisplacement between a serial and a 4-rank run.

usage: cells.py SERIAL_CASE PARALLEL_CASE    (time 0.25)
Prints max|difference| / max|serial| and the number of cells above 1e-9.
"""
import glob
import re
import sys

from compare import body, dist, labels


def field(path, size):
    text = body(path)
    m = re.search(r"internalField\s+uniform\s+\(([^()]*)\)", text)
    if m:
        return [tuple(map(float, m.group(1).split()))] * size
    m = re.search(r"internalField\s+nonuniform\s+List<vector>\s*\d+\s*\((.*?)\)\s*;\s*boundaryField",
                  text, re.S)
    return [tuple(map(float, x.split())) for x in re.findall(r"\(([^()]*)\)", m.group(1))]


par = {}
for proc in glob.glob(sys.argv[2] + "/processor*"):
    addr = labels(proc + "/constant/polyMesh/cellProcAddressing")
    for g, x in zip(addr, field(proc + "/0.25/cellDisplacement", len(addr))):
        par[g] = x
serial = field(sys.argv[1] + "/0.25/cellDisplacement", len(par))
assert len(par) == len(serial)
diff = [dist(x, par[i]) for i, x in enumerate(serial)]
scale = max(dist(x, (0, 0, 0)) for x in serial)
print("{:.3e}  cells>1e-9: {} of {}".format(
    max(diff) / scale, sum(d > 1e-9 for d in diff), len(diff)))
