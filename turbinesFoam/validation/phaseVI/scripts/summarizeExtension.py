#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Validation-matrix summary of the Phase VI extension analysis directory.

Reads the output of ``runExtensionAnalysis.sh`` (default
``runs/analysis-extension``) and prints, as markdown, the three tables the
feature document needs (odd/tasks/phasevi-validation-extension.md, T8):

* turbine level per case (``phasevi-<S|H><U>[r20]`` and ``pitch-<I|T|U|J><U>``):
  power / torque / thrust error against the experiment (percent, with the r3
  +-10 % verdict), cn bands within +-10 % (n/5), blade-1 root flap error vs
  EAERORFB, and the drift flag; with totals;
* chordwise Cp reconstruction (``chordwise-<case>/station_metrics.csv``): mean
  RMS dCp upper/lower, mean |x_cp/c error| and mean |suction-peak error| of the
  alpha-scaled reconstruction, over all stations and over the stations inside
  the attached-flow validity (no ``beyond-attached:alpha*`` flag);
* probe flow angle (``probe-H<U>[r20].md``): mean exp - ALM and ALM - exp delta.

Stall cases above MAX_SPEED (the G6 ``phasevi-S13..25<arm>`` directories) are
printed in their own ``Stall limitations`` table (P/Q/T error and drift) and
never enter the validation totals; the table is omitted when there are none.

A ``-r20`` rerun (window start moved by 8 revolutions, T12) supersedes its 4..12
base case when both exist: it is the matrix cell and the one the totals count;
the base stays listed as ``<case> (superseded by <case>r20)``.
A directory without a comparison is listed as ``-``. Exit 2 when the analysis
directory is missing. Errors are (sim - exp) / exp in percent.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

NEARTIP = "-var-tip-pitch-dag-sorensen-total-neartip"  # S10 is a G6 directory carrying the arm name
CASE_RE = re.compile(r"^(?:phasevi|pitch)-([SHIJTU])(\d+)(r20)?(?:" + re.escape(NEARTIP) + ")?$")
MODELS = ("alm", "asm", "asm-mesh")  # comparePhaseVI model labels
MAX_SPEED = 10  # S 13-25 m/s are stall limitations (summarizeVariants), not validation
SEQ_ORDER = {"S": 0, "H": 1, "I": 2, "T": 3, "U": 4, "J": 5}
PITCH = {"S": "-", "H": "-", "I": "0", "T": "2", "U": "4", "J": "6"}


def read_csv(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with path.open() as handle:
        return list(csv.DictReader(handle))


def case_key(name: str, stall: bool = False):
    """Validation case key; with ``stall`` only the cases above MAX_SPEED."""
    m = CASE_RE.match(name)
    if not m or (int(m.group(2)) > MAX_SPEED) != stall:
        return None
    return m.group(1), int(m.group(2)), bool(m.group(3))


def case_label(seq: str, speed: int, r20: bool) -> str:
    return f"{seq}{speed}{'r20' if r20 else ''}"


def discover(root: Path, stall: bool = False) -> list[tuple[str, int, bool, Path]]:
    found = []
    for path in sorted(root.iterdir()):
        key = case_key(path.name, stall)
        if key and path.is_dir():
            found.append((*key, path))
    found.sort(key=lambda c: (SEQ_ORDER[c[0]], c[1], c[2]))
    return found


def turbine_row(directory: Path, root: Path, seq: str, speed: int, r20: bool, model: str = "alm") -> dict:
    row = {"label": case_label(seq, speed, r20), "pitch": PITCH[seq], "seq": seq, "speed": speed, "r20": r20}
    for r in read_csv(directory / "turbine_comparison.csv"):
        if r["model"] != model:
            continue
        row[r["quantity"]] = (100.0 * float(r["delta_frac"]), r["within_band"] == "yes")
    span = [r for r in read_csv(directory / "spanwise_comparison.csv") if r["model"] == model]
    row["cn_ok"] = sum(1 for r in span if r["within_band"] == "yes")
    row["cn_n"] = len(span)
    row["cn"] = [100.0 * float(r["dcn_frac"]) for r in span]
    metrics = directory / "metrics.json"
    row["drift"] = False
    if metrics.is_file():
        drift = json.loads(metrics.read_text()).get("models", {}).get(model, {}).get("drift", {})
        row["drift"] = bool(drift.get("flag"))
    prefix = "root-" + case_label(seq, speed, r20)
    for r in read_csv(root / prefix / "root_moment_comparison.csv"):
        if r["channel"] == "eaerorfb_nm":
            row["root"] = float(r["delta_pct"])
    return row


def mark_primary(rows: list[dict]) -> None:
    """Set ``primary``: the case that carries the matrix cell and the totals."""
    labels = {r["label"] for r in rows}
    for r in rows:
        if r["r20"]:
            r["primary"] = True  # carries the cell with or without a 4..12 base run
        else:
            r["primary"] = case_label(r["seq"], r["speed"], True) not in labels
            r["superseded"] = not r["primary"]


def fmt(value, signed=True, digits=1) -> str:
    if value is None:
        return "-"
    return f"{value:+.{digits}f}" if signed else f"{value:.{digits}f}"


def cell(pair) -> str:
    if pair is None:
        return "-"
    return f"{pair[0]:+.1f}{'' if pair[1] else '*'}"


def turbine_table(rows: list[dict], model: str = "alm") -> list[str]:
    out = [f"## Turbine level, spanwise bands, root flap (v1.4 {model.upper()}; * = outside the r3 +-10 % band)", "",
           "| case | pitch | P % | Q % | T % | cn in band | root flap % | drift |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        label = f"{r['label']} (superseded by {r['label']}r20)" if r.get("superseded") else r["label"]
        out.append(f"| {label} | {r['pitch']} | {cell(r.get('power'))} | {cell(r.get('torque'))} | "
                   f"{cell(r.get('thrust'))} | {r['cn_ok']}/{r['cn_n']} | {fmt(r.get('root'))} | "
                   f"{'yes' if r['drift'] else 'no'} |")
    primary = [r for r in rows if r["primary"]]
    for quantity in ("power", "torque", "thrust"):
        pairs = [r[quantity] for r in primary if quantity in r]
        out.append("")
        out.append(f"{quantity}: {sum(1 for p in pairs if p[1])}/{len(pairs)} cases within +-10 % "
                   f"(a -r20 rerun counts in place of its 4..12 base)")
    cn_ok = sum(r["cn_ok"] for r in primary)
    cn_n = sum(r["cn_n"] for r in primary)
    out.append("")
    out.append(f"cn: {cn_ok}/{cn_n} station-cases within +-10 % over {len(primary)} runs (a -r20 rerun counts in place of its 4..12 base)")
    roots = [abs(r["root"]) for r in primary if "root" in r]
    if roots:
        out.append(f"root flap vs EAERORFB: {len(roots)} runs, mean |delta| {sum(roots) / len(roots):.1f} %, "
                   f"{sum(1 for x in roots if x <= 10.0)}/{len(roots)} within 10 % (informational)")
    return out


def stall_table(rows: list[dict], model: str = "alm") -> list[str]:
    """Stall cases (above MAX_SPEED): listed for the record, never in the validation totals."""
    if not rows:
        return []
    out = [f"## Stall limitations ({model.upper()}, above {MAX_SPEED} m/s; listed, not counted in the totals above)", "",
           "| case | P % | Q % | T % | drift |", "|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['label']} | {cell(r.get('power'))} | {cell(r.get('torque'))} | "
                   f"{cell(r.get('thrust'))} | {'yes' if r['drift'] else 'no'} |")
    return out


def station_table(root: Path) -> list[str]:
    """Per station mean over every non-ASM chordwise run, in-validity stations only."""
    per: dict[str, list[dict]] = {}
    for path in sorted(root.glob("chordwise-*")):
        if path.name.endswith("-asm"):
            continue
        for r in read_csv(path / "station_metrics.csv"):
            if any(t.startswith("beyond-attached:alpha") for t in r.get("flags", "").split(";")):
                continue
            per.setdefault(r["station"], []).append(r)
    out = ["", "In-validity stations, mean over runs (alpha-scaled reconstruction vs taps):", "",
           "| r/R | n | RMS up | RMS lo | x_cp/c exp | |x_cp/c err| | |cpmin err| |", "|---|---|---|---|---|---|---|"]
    for station in sorted(per, key=float):
        rows = per[station]

        def avg(key, absolute=False):
            vals = [float(r[key]) for r in rows if r.get(key) not in (None, "")]
            vals = [abs(v) for v in vals] if absolute else vals
            return sum(vals) / len(vals) if vals else None
        out.append(f"| {float(station):.2f} | {len(rows)} | {fmt(avg('rms_upper_alpha'), False, 2)} | {fmt(avg('rms_lower_alpha'), False, 2)} | "
                   f"{fmt(avg('xcp_exp'), False, 3)} | {fmt(avg('xcp_err_alpha', True), False, 3)} | {fmt(avg('cpmin_err_alpha', True), False, 2)} |")
    return out


def grid_table(rows: list[dict]) -> list[str]:
    """Sequence x speed grid; cell = P / T / cn in band / root flap (the feature-document matrix)."""
    rows = [r for r in rows if r["primary"]]
    speeds = sorted({r["speed"] for r in rows})
    out = ["## Matrix: sequence x speed, cell = P % / T % / cn in band / root flap % (* = outside r3 band)", "",
           "| seq (pitch) | " + " | ".join(f"{u} m/s" for u in speeds) + " |", "|---|" + "---|" * len(speeds)]
    for seq in SEQ_ORDER:
        line = []
        for u in speeds:
            r = next((x for x in rows if x["seq"] == seq and x["speed"] == u), None)
            if r is None:
                line.append("-")
                continue
            power, thrust = r.get("power"), r.get("thrust")
            line.append(f"{cell(power)} / {cell(thrust)} / {r['cn_ok']}/{r['cn_n']} / {fmt(r.get('root'))}")
        if any(c != "-" for c in line):
            out.append(f"| {seq} ({PITCH[seq]}) | " + " | ".join(line) + " |")
    return out


def chordwise_row(directory: Path) -> dict | None:
    rows = read_csv(directory / "station_metrics.csv")
    if not rows:
        return None

    def num(r, key):
        try:
            return float(r[key])
        except (KeyError, ValueError):
            return None

    def mean(values):
        values = [v for v in values if v is not None]
        return sum(values) / len(values) if values else None

    def stats(subset):
        return {
            "n": len(subset),
            "up": mean([num(r, "rms_upper_alpha") for r in subset]),
            "lo": mean([num(r, "rms_lower_alpha") for r in subset]),
            "xcp": mean([abs(v) if v is not None else None for v in (num(r, "xcp_err_alpha") for r in subset)]),
            "cpmin": mean([abs(v) if v is not None else None for v in (num(r, "cpmin_err_alpha") for r in subset)]),
        }

    valid = [r for r in rows if not any(t.startswith("beyond-attached:alpha") for t in r.get("flags", "").split(";"))]
    return {"all": stats(rows), "valid": stats(valid)}


def chordwise_table(root: Path) -> list[str]:
    out = ["## Chordwise Cp reconstruction (S809 XFOIL table scaled to element cn vs 22 taps/station)", "",
           "| case | stations | RMS up | RMS lo | xcp err | cpmin err | in-validity stations | RMS up | RMS lo | xcp err | cpmin err |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    entries = []
    for path in sorted(root.glob("chordwise-*")):
        if not path.is_dir():
            continue
        data = chordwise_row(path)
        if data:
            entries.append((path.name[len("chordwise-"):], data))

    def order(item):
        name = item[0]
        m = re.match(r"^([A-Z])(\d+)(-asm)?$", name)
        return (SEQ_ORDER.get(m.group(1), 9), int(m.group(2)), bool(m.group(3))) if m else (9, 0, False)

    entries.sort(key=order)
    for name, d in entries:
        a, v = d["all"], d["valid"]
        out.append(f"| {name} | {a['n']} | {fmt(a['up'], False, 2)} | {fmt(a['lo'], False, 2)} | {fmt(a['xcp'], False, 2)} | "
                   f"{fmt(a['cpmin'], False, 2)} | {v['n']} | {fmt(v['up'], False, 2)} | {fmt(v['lo'], False, 2)} | "
                   f"{fmt(v['xcp'], False, 2)} | {fmt(v['cpmin'], False, 2)} |")
    plain = [d for n, d in entries if not n.endswith("-asm")]
    if plain:
        def pooled(key, which):
            values = [d[which][key] for d in plain if d[which][key] is not None]
            return sum(values) / len(values) if values else None
        out.append("")
        for which, title in (("all", "all stations"), ("valid", "in-validity stations")):
            out.append(f"mean over {len(plain)} runs, {title}: RMS up {fmt(pooled('up', which), False, 2)}, "
                       f"RMS lo {fmt(pooled('lo', which), False, 2)}, |x_cp/c err| {fmt(pooled('xcp', which), False, 2)}, "
                       f"|cpmin err| {fmt(pooled('cpmin', which), False, 2)}")
    return out + station_table(root)


def probe_table(root: Path) -> list[str]:
    out = ["## Probe local flow angle (ALM alpha - probe, deg; negative = probe reads higher), diagnostic only", "",
           "| case | ALM-exp at 0.34/0.51/0.67/0.84/0.91 | mean delta |", "|---|---|---|"]
    for path in sorted(root.glob("probe-H*.md"), key=lambda p: (int(re.sub(r"\D", "", p.stem.split("-H")[1].split("r")[0])), "r20" in p.stem)):
        deltas = []
        for line in path.read_text().splitlines():
            parts = line.split()
            if len(parts) >= 6 and re.fullmatch(r"0\.\d\d", parts[0]):
                deltas.append(float(parts[3]))
        if deltas:
            out.append(f"| {path.stem[len('probe-'):]} | {' / '.join(f'{d:+.1f}' for d in deltas)} | "
                       f"{sum(deltas) / len(deltas):+.1f} |")
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("analysis_dir", nargs="?", default="runs/analysis-extension", type=Path)
    parser.add_argument("--model", choices=MODELS, default="alm",
                        help="model rows to read from each comparePhaseVI output (default alm)")
    parser.add_argument("--grid", action="store_true", help="also print the compact sequence x speed matrix")
    args = parser.parse_args(argv)
    root = args.analysis_dir
    if not root.is_dir():
        print(f"{root}: analysis directory not found", file=sys.stderr)
        return 2
    rows = [turbine_row(path, root, seq, speed, r20, args.model) for seq, speed, r20, path in discover(root)]
    mark_primary(rows)
    stall = stall_table([turbine_row(path, root, seq, speed, r20, args.model)
                         for seq, speed, r20, path in discover(root, stall=True)], args.model)
    lines = ((grid_table(rows) + [""] if args.grid else []) + turbine_table(rows, args.model) + [""]
             + (stall + [""] if stall else []) + chordwise_table(root) + [""] + probe_table(root))
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
