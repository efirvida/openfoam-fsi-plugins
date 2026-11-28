#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Spanwise load-distribution matrix over Phase VI comparison directories.

Each argument is a comparePhaseVI.py or compareYawPitch.py ``--out`` directory
(``metrics.json`` + ``spanwise_comparison.csv``). The tool prints, as markdown:

* the chord-referenced normal-force error ``dcn`` per station (the r3 band
  quantity) with the within-band count per run;
* the rotor-plane split that loads the structure: ``dcth`` (thrust direction,
  flapwise) and ``dctq`` (torque direction, edgewise);
* a per-station summary (mean and max |dcn|, within-band count).

The pressure-tap integrals at r/R 0.30/0.47/0.63/0.80/0.95 are the only
experimental load distribution; this is the FSI-relevant view of the
validation. Errors are (sim - exp) / exp in percent. Exit 2 on a missing input.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path


def load(directory: Path) -> dict:
    span = directory / "spanwise_comparison.csv"
    if not span.is_file():
        raise FileNotFoundError(f"{directory}: no spanwise_comparison.csv")
    case = {}
    metrics = directory / "metrics.json"
    if metrics.is_file():
        case = json.loads(metrics.read_text()).get("case", {})
    with span.open() as handle:
        rows = [r for r in csv.DictReader(handle)]
    pitch = case.get("pitch_deg")
    if pitch is None and case.get("kind") == "pitch":  # compareYawPitch.py metrics
        pitch = case.get("nominal_deg")
    return {
        "sequence": case.get("sequence", "?"),
        "speed": case.get("speed_m_s"),
        "pitch": pitch,
        "rows": rows,
    }


def pct(value: str) -> str:
    return f"{100.0 * float(value):+.1f}"


def fmt_num(value) -> str:
    if value is None:
        return "-"
    return f"{float(value):g}"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("dirs", nargs="+", type=Path)
    args = parser.parse_args(argv)
    try:
        runs = [load(d) for d in args.dirs]
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    stations = [r["r_over_R"] for r in runs[0]["rows"]]
    head = "| seq | U | pitch | " + " | ".join(stations)

    print("## Normal force dcn (%), chord-referenced, r3 band +-10 %\n")
    print(head + " | in band |")
    print("|" + "---|" * (len(stations) + 4))
    for run in runs:
        cells = " | ".join(pct(r["dcn_frac"]) for r in run["rows"])
        inside = sum(r["within_band"] == "yes" for r in run["rows"])
        print(f"| {run['sequence']} | {fmt_num(run['speed'])} | {fmt_num(run['pitch'])} | {cells} | {inside}/{len(run['rows'])} |")

    for title, column in (("Thrust-direction (flapwise) dcth (%)", "dcth_frac"),
                          ("Torque-direction (edgewise) dctq (%)", "dctq_frac")):
        print(f"\n## {title}\n")
        print(head + " |")
        print("|" + "---|" * (len(stations) + 3))
        for run in runs:
            cells = " | ".join(pct(r[column]) for r in run["rows"])
            print(f"| {run['sequence']} | {fmt_num(run['speed'])} | {fmt_num(run['pitch'])} | {cells} |")

    print("\n## Per station, dcn over all runs\n")
    print("| r/R | mean abs (%) | max abs (%) | in band |")
    print("|---|---|---|---|")
    total = inside_total = 0
    for i, station in enumerate(stations):
        errors = [abs(100.0 * float(run["rows"][i]["dcn_frac"])) for run in runs]
        inside = sum(run["rows"][i]["within_band"] == "yes" for run in runs)
        total += len(runs)
        inside_total += inside
        print(f"| {station} | {sum(errors) / len(errors):.1f} | {max(errors):.1f} | {inside}/{len(runs)} |")
    print(f"\ntotal cn bands within +-10 %: {inside_total}/{total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
