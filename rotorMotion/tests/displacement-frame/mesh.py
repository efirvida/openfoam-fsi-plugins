#!/usr/bin/env python3
"""Write system/blockMeshDict: annuli r = 0.5-2 (movingZone) and 2-3, axis z.

usage: mesh.py CASE split|shared
split: the two annuli do not share the points at r = 2 (patches ifaceIn and
ifaceOut), as at a sliding interface. shared: one connected mesh.
"""
import math
import sys

case, mode = sys.argv[1], sys.argv[2]
assert mode in ("split", "shared")

radii = [0.5, 2.0, 3.0] if mode == "shared" else [0.5, 2.0, 2.0, 3.0]
inner = (0, 1)
outer = (1, 2) if mode == "shared" else (2, 3)
zs = (-0.5, 0.5)
angles = [math.pi / 4 + i * math.pi / 2 for i in range(4)]


def v(ring, i, k):
    return (k * len(radii) + ring) * 4 + i % 4


def point(r, a, z):
    return "({:.17g} {:.17g} {:.17g})".format(r * math.cos(a), r * math.sin(a), z)


verts = [point(r, a, z) for z in zs for r in radii for a in angles]
blocks, edges = [], []
patches = {"body": [], "ifaceIn": [], "ifaceOut": [], "farfield": [], "ends": []}
for (a, b), zone, nr in ((inner, "movingZone", 12), (outer, "", 5)):
    for i in range(4):
        h = [v(a, i, 0), v(b, i, 0), v(b, i + 1, 0), v(a, i + 1, 0),
             v(a, i, 1), v(b, i, 1), v(b, i + 1, 1), v(a, i + 1, 1)]
        blocks.append("hex ({}) {} ({} 10 4) simpleGrading (1 1 1)".format(
            " ".join(map(str, h)), zone, nr))
        low = [h[0], h[4], h[7], h[3]]
        high = [h[1], h[2], h[6], h[5]]
        patches["ends"] += [[h[0], h[3], h[2], h[1]], [h[4], h[5], h[6], h[7]]]
        if zone:
            patches["body"].append(low)
            if mode == "split":
                patches["ifaceIn"].append(high)
        else:
            patches["farfield"].append(high)
            if mode == "split":
                patches["ifaceOut"].append(low)

for k, z in enumerate(zs):
    for ring, r in enumerate(radii):
        for i in range(4):
            edges.append("arc {} {} {}".format(
                v(ring, i, k), v(ring, i + 1, k),
                point(r, angles[i] + math.pi / 4, z)))

with open(case + "/system/blockMeshDict", "w") as f:
    f.write("FoamFile { version 2.0; format ascii; class dictionary; "
            "object blockMeshDict; }\n\nscale 1;\n\n")
    for name, items in (("vertices", verts), ("blocks", blocks), ("edges", edges)):
        f.write("{}\n(\n    {}\n);\n\n".format(name, "\n    ".join(items)))
    f.write("boundary\n(\n")
    for name, faces in patches.items():
        if faces:
            f.write("    {} {{ type patch; faces ({}); }}\n".format(
                name, " ".join("({})".format(" ".join(map(str, q))) for q in faces)))
    f.write(");\n")
