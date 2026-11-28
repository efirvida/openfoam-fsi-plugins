#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Time history of one blade element's columns, per revolution, over several runs.

Usage:
    element_history.py --element 125 --rpm 7.518 runs-t19/asm-mesh runs-t19/alm runs-t19/asm
    element_history.py --element 125 --column alpha_deg --first 12 --csv h.csv RUN...

Reads ``postProcessing/actuatorLineElements/<segment>/turbine.blade<B>.element<N>.csv``
(segments joined in numeric timeName order, like rev_history.py), and prints, per
run: the first ``--first`` rows of the column (the start-up transient), then one
row per revolution (mean, min, max, last value) and the change of the revolution
mean from the previous one, which is the settling criterion. ``--tol`` (default
0.1, in the column's unit) decides ``settled``: the last two complete revolutions
differ by less than it. Revolutions are time / (60 / rpm). Pure reader: it
re-derives no calibrated quantity and never writes into a run
(fsi-surface-pressure-forces T19, L31).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path


def _segments(run: Path, blade: int, element: int) -> list[Path]:
    root = run / "postProcessing" / "actuatorLineElements"
    if not root.is_dir():
        raise FileNotFoundError(f"no postProcessing/actuatorLineElements under {run}")
    name = f"turbine.blade{blade}.element{element}.csv"
    found = []
    for d in root.iterdir():
        if (d / name).is_file():
            try:
                found.append((float(d.name), d / name))
            except ValueError:
                found.append((float("inf"), d / name))
    if not found:
        raise FileNotFoundError(f"no {name} under {root}")
    return [p for _, p in sorted(found)]


def read_series(run: Path, blade: int, element: int, column: str) -> list[tuple[float, float]]:
    """(time, value) rows of the joined segments; a later segment wins an overlap."""
    rows: dict[float, float] = {}
    for path in _segments(run, blade, element):
        with path.open(newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames is None or column not in reader.fieldnames:
                raise KeyError(f"column {column!r} not in {path}")
            for row in reader:
                rows[float(row["time"])] = float(row[column])
    return sorted(rows.items())


def per_revolution(series: list[tuple[float, float]], rpm: float) -> list[dict]:
    """Mean/min/max/last per revolution; ``complete`` when the last row reaches its end."""
    period = 60.0 / rpm
    bins: dict[int, list[tuple[float, float]]] = {}
    for t, v in series:
        # a row at exactly k*period closes revolution k
        k = max(int(-(-t // period)) if t > 0 else 1, 1)
        bins.setdefault(k, []).append((t, v))
    out = []
    prev = None
    for k in sorted(bins):
        vals = [v for _, v in bins[k]]
        mean = sum(vals) / len(vals)
        out.append({
            "rev": k,
            "rows": len(vals),
            "mean": mean,
            "min": min(vals),
            "max": max(vals),
            "last": vals[-1],
            "complete": bins[k][-1][0] >= k * period - 1e-9,
            "d_mean": None if prev is None else mean - prev,
        })
        prev = mean
    return out


def settled(revs: list[dict], tol: float) -> bool:
    """The last two complete revolutions differ by less than ``tol``."""
    done = [r for r in revs if r["complete"]]
    return len(done) >= 2 and abs(done[-1]["mean"] - done[-2]["mean"]) < tol


def inspect(run: Path, blade: int, element: int, column: str, rpm: float, first: int, tol: float) -> dict:
    series = read_series(run, blade, element, column)
    revs = per_revolution(series, rpm)
    return {
        "run": str(run),
        "element": element,
        "column": column,
        "rows": len(series),
        "first_time": series[0][0],
        "last_time": series[-1][0],
        "revolutions": series[-1][0] * rpm / 60.0,
        "first": series[:first],
        "per_revolution": revs,
        "settled": settled(revs, tol),
    }


def render(state: dict) -> str:
    lines = [
        f"{state['run']}: element {state['element']} {state['column']}, {state['rows']} rows, "
        f"t {state['first_time']:g}..{state['last_time']:g} s = {state['revolutions']:.3f} rev, "
        f"settled={state['settled']}",
        "  first rows: " + " ".join(f"{v:.3f}" for _, v in state["first"]),
        "  rev  rows     mean      min      max     last   d_mean  complete",
    ]
    for r in state["per_revolution"]:
        d = "      -" if r["d_mean"] is None else f"{r['d_mean']:+7.3f}"
        lines.append(f"  {r['rev']:3d} {r['rows']:5d} {r['mean']:8.3f} {r['min']:8.3f} {r['max']:8.3f} "
                     f"{r['last']:8.3f} {d}  {r['complete']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dirs", nargs="+", type=Path)
    ap.add_argument("--element", type=int, required=True)
    ap.add_argument("--blade", type=int, default=1)
    ap.add_argument("--column", default="alpha_deg")
    ap.add_argument("--rpm", type=float, required=True)
    ap.add_argument("--first", type=int, default=12, help="start-up rows to print (default 12)")
    ap.add_argument("--tol", type=float, default=0.1, help="settling tolerance, column unit (default 0.1)")
    ap.add_argument("--csv", type=Path, help="write run,time,value rows here")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    states = []
    for run in args.run_dirs:
        if not run.is_dir():
            print(f"element_history: {run} not found", file=sys.stderr)
            return 1
        try:
            states.append(inspect(run, args.blade, args.element, args.column, args.rpm, args.first, args.tol))
        except FileNotFoundError as exc:
            print(f"element_history: {exc}", file=sys.stderr)
            return 2
        except KeyError as exc:
            print(f"element_history: {exc}", file=sys.stderr)
            return 3
    if args.csv:
        with args.csv.open("w", newline="") as handle:
            w = csv.writer(handle)
            w.writerow(["run", "time", args.column])
            for run in args.run_dirs:
                for t, v in read_series(run, args.blade, args.element, args.column):
                    w.writerow([str(run), t, v])
    if args.json:
        print(json.dumps(states, indent=2))
    else:
        print("\n\n".join(render(s) for s in states))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
