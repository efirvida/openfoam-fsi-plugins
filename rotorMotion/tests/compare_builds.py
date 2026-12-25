#!/usr/bin/env python3
"""Largest change of each result between two runs directories.

usage: compare_builds.py OLD_RUNS NEW_RUNS
For every case present in both, at the last time of each domain: points,
cellDisplacement, U and p. Hole cells are left out of U and p.
"""
import pathlib
import re
import sys

NUM = r"[-+]?(?:\d+\.?\d*(?:[eE][-+]?\d+)?|nan|inf)"
KEYS = ("polyMesh/points", "cellDisplacement", "U", "p")


def numbers(path):
    """Values of an ascii points list or of the internal field of a vol field."""
    text = path.read_text()
    text = text[text.index("}", text.index("FoamFile")) + 1:]
    if "internalField" in text:
        text = text.split("internalField", 1)[1].split("boundaryField", 1)[0]
        if "nonuniform" not in text:
            return [float(x) for x in re.findall(NUM, text.split("uniform", 1)[1])]
    text = text[text.index("\n(") + 2:text.rindex(")")]
    return [float(x) for x in re.findall(NUM, text)]


def last_time(domain):
    times = [d for d in domain.iterdir()
             if re.fullmatch(r"\d+(\.\d+)?(e-?\d+)?", d.name) and float(d.name) > 0]
    return max(times, key=lambda d: float(d.name), default=None)


def main(old, new):
    worst = {}
    for case in sorted(old.iterdir()):
        other = new / case.name
        if not other.is_dir():
            continue
        out = {}
        for dom in sorted(case.glob("processor*")) or [case]:
            a = last_time(dom)
            if a is None:
                continue
            b = other / dom.relative_to(case) / a.name
            for key in KEYS:
                if not (a / key).exists() or not (b / key).exists():
                    continue
                x, y = numbers(a / key), numbers(b / key)
                if len(x) != len(y):
                    out[key] = float("inf")
                    continue
                keep = range(len(x))
                if key in ("U", "p") and (a / "cellTypes").exists():
                    types = numbers(a / "cellTypes")
                    width = len(x) // len(types)
                    keep = [i for i in keep if types[i // width] != 2]
                d = max((abs(x[i] - y[i]) for i in keep), default=0.0)
                scale = max((abs(x[i]) for i in keep), default=0.0)
                old_d, old_s = out.get(key, (0.0, 0.0))
                out[key] = (max(old_d, d), max(old_s, scale))
        if out:
            print(case.name + ": " + "  ".join(
                "{} {:.2e} (max {:.2e})".format(k.split("/")[-1], *v)
                if isinstance(v, tuple) else "{} size differs".format(k)
                for k, v in out.items()))


main(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
