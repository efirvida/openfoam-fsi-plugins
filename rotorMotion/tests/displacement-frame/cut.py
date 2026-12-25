#!/usr/bin/env python3
"""Force the zone interface of a serial case onto processor boundaries.

usage: cut.py CASE    (mesh already built)
Zone cells go to ranks 0 and 1, the others to ranks 2 and 3; writes
constant/cellDecomposition and switches decomposeParDict to manual.
"""
import re
import sys

from compare import body

case = sys.argv[1]
mesh = case + "/constant/polyMesh/"
m = re.search(r"movingZone\s*\{.*?List<label>\s*\d+\s*\(([\d\s]*)\)",
              body(mesh + "cellZones"), re.S)
zone = {int(x) for x in m.group(1).split()}
with open(mesh + "owner") as f:
    n = int(re.search(r"nCells:\s*(\d+)", f.read()).group(1))
ranks = [(0 if i in zone else 2) + i % 2 for i in range(n)]
with open(case + "/constant/cellDecomposition", "w") as f:
    f.write("FoamFile { version 2.0; format ascii; class labelList; "
            "object cellDecomposition; }\n")
    f.write("{}\n(\n{}\n)\n".format(n, "\n".join(map(str, ranks))))

path = case + "/system/decomposeParDict"
with open(path) as f:
    text = f.read()
text, count = re.subn(
    r"(?m)^method\s.*$",
    'method manual;\nmanualCoeffs { dataFile "cellDecomposition"; }', text)
assert count == 1
with open(path, "w") as f:
    f.write(text)
