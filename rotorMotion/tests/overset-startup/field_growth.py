#!/usr/bin/env python3
"""Per written time of a case: largest |cellDisplacement| in the cells and on
one patch, and largest |pointDisplacement|.  usage: field_growth.py CASE [PATCH]"""
import math
import pathlib
import re
import sys

NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
TRIPLE = re.compile(rf"\(({NUM}) ({NUM}) ({NUM})\)")


def largest(text):
    return max((math.sqrt(sum(float(c) ** 2 for c in m)) for m in TRIPLE.findall(text)), default=0.0)


def split(path, patch):
    text = path.read_text()
    internal, _, boundary = text.partition("boundaryField")
    m = re.search(rf"\n\s+{patch}\s*\{{(.*?)\n\s+\}}", boundary, re.S)
    return largest(internal.split("internalField", 1)[1]), largest(m.group(1)) if m else float("nan")


def main():
    case = pathlib.Path(sys.argv[1])
    patch = sys.argv[2] if len(sys.argv) > 2 else "hole"
    times = sorted((d for d in case.iterdir() if re.fullmatch(NUM, d.name) and float(d.name) > 0),
                   key=lambda d: float(d.name))
    print(f"{'time':>8s} {'cells':>10s} {patch + ' faces':>12s} {'points':>10s} {patch + ' points':>12s}")
    for t in times:
        if not (t / "cellDisplacement").exists():
            continue
        c, cb = split(t / "cellDisplacement", patch)
        p, pb = split(t / "pointDisplacement", patch) if (t / "pointDisplacement").exists() else (float("nan"),) * 2
        print(f"{t.name:>8s} {c:10.3e} {cb:12.3e} {p:10.3e} {pb:12.3e}")


if __name__ == "__main__":
    main()
