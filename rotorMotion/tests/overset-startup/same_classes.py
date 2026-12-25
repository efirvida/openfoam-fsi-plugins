#!/usr/bin/env python3
"""rotorOversetFvMesh and dynamicOversetFvMesh must give the same fields.

usage: same_classes.py WORK    (reads WORK/runs; exit 1 if any pair differs)
For every wrapper-X/stock-X pair of runs that both ran to the end, at every
written time: points, cellDisplacement, U and p, hole cells left out of U and p.
"""
import pathlib
import sys

from compare import domains, points, values

LIMIT = 1e-10


def differences(ca, cb):
    worst = {}
    for da, db in zip(domains(ca), domains(cb)):
        for time in sorted(da.iterdir()):
            if not (time / "cellTypes").exists() or not (time / "U").exists():
                continue
            for key in ("polyMesh/points", "cellDisplacement", "U", "p"):
                a, b = time / key, db / time.name / key
                if not a.exists():
                    continue
                read = points if key.endswith("points") else values
                x, y = read(a), read(b)
                if key.endswith("points"):
                    x = [c for p in x for c in p]
                    y = [c for p in y for c in p]
                if len(x) != len(y):
                    worst[key] = float("inf")
                    continue
                keep = range(len(x))
                if key in ("U", "p"):
                    types = values(time / "cellTypes")
                    width = len(x) // len(types)
                    keep = [i for i in keep if types[i // width] != 2]
                d = max((abs(x[i] - y[i]) for i in keep), default=0.0)
                worst[key] = max(worst.get(key, 0.0), d)
    return worst


def main(work):
    runs = work / "runs"
    status = dict(l.split("\t") for l in
                  (work / "results/status.tsv").read_text().splitlines())
    failed = 0
    for name, rc in status.items():
        other = name.replace("wrapper-", "stock-", 1)
        if (not name.startswith("wrapper-") or name.endswith("-valgrind")
                or rc != "0" or status.get(other) != "0"):
            continue
        d = differences(runs / name, runs / other)
        ok = bool(d) and max(d.values()) <= LIMIT
        failed += not ok
        print("{:4}  {:45s} {}".format("PASS" if ok else "FAIL", name, " ".join(
            "{}={:.1e}".format(k.split("/")[-1], v) for k, v in d.items())))
    print("{} failed".format(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(pathlib.Path(sys.argv[1])))
