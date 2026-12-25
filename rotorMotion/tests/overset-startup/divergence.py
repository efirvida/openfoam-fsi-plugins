#!/usr/bin/env python3
"""Summarise diag_divergence.sh: where each run diverges and how its early
mesh compares with the serial run of the same family.  usage: divergence.py WORK"""
import pathlib
import re
import sys

from compare import max_diff, points, values

COURANT = re.compile(r"Courant Number mean: (\S+) max: (\S+)")
LIMIT = 100.0
TIMES = ("0.0002", "0.001")


def history(log):
    """Max Courant number printed in each time step."""
    out, step = [], -1
    for line in log.read_text(errors="replace").splitlines():
        if line.startswith("Time = "):
            step += 1
            out.append(0.0)
        m = COURANT.search(line)
        if m and step >= 0:
            out[step] = float(m.group(2))
    return out


def field(case, time, name):
    path = case / time / name
    if not path.exists():
        return None
    return points(path) if name.endswith("points") else values(path)


def main():
    work = pathlib.Path(sys.argv[1])
    status = dict(l.split("\t") for l in (work / "results/status.tsv").read_text().splitlines())
    print(f"{'run':22s} {'exit':>5s} {'steps':>5s} {'first Co>100':>12s} {'Co step 3':>10s} {'Co last':>10s}")
    for name, rc in status.items():
        log = work / "runs" / name / "log.solver"
        if not log.exists():
            print(f"{name:22s} {rc}")
            continue
        co = history(log)
        first = next((i + 1 for i, c in enumerate(co) if c > LIMIT), None)
        third = co[2] if len(co) > 2 else float("nan")
        last = co[-1] if co else float("nan")
        print(f"{name:22s} {rc:>5s} {len(co):5d} {str(first or '-'):>12s} {third:10.3g} {last:10.3g}")
    print("\nparallel against the serial run of the same family (max abs difference)")
    for name in status:
        family, _, np = name.rpartition("-np")
        serial = work / "runs" / f"{family}-np1"
        case = work / "runs" / name
        if np == "1" or not serial.exists():
            continue
        for t in TIMES:
            row = []
            for key in ("polyMesh/points", "cellDisplacement", "U"):
                a, b = field(case, t, key), field(serial, t, key)
                if a is None or b is None:
                    row.append(f"{key}: missing")
                    continue
                size = max(abs(x) for v in b for x in (v if isinstance(v, tuple) else (v,)))
                row.append(f"{key}: {max_diff(a, b):.3g} (serial max {size:.3g})"
                           if not isinstance(max_diff(a, b), str) else f"{key}: {max_diff(a, b)}")
            print(f"{name:22s} t={t}: " + "; ".join(row))


if __name__ == "__main__":
    main()
