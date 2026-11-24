#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Figures and tables of the Phase VI validation report section.

Builds every figure (PNG) and table (Markdown + CSV) used by
``docs/validation-report/02-phasevi-validation.md`` from the retained run
outputs, never from raw case directories (most were removed by the 2026-11-17
disk cleanup).  Nothing is recomputed against the experiment here: the
quantities calibrated against it (turbine power/torque/thrust, spanwise c_n/c_t,
chordwise Cp, root flap, probe angle) are read from the outputs of the
``comparePhaseVI.py`` / ``compareChordwiseCp.py`` / ``compareRootMoment.py`` /
``compareProbeInflow.py`` family, and the per-case selection and chordwise
statistics reuse ``summarizeExtension.py``.

Inputs (``--data-root`` is the untracked ``phaseVI/runs`` directory; it is only
read):

* ``analysis-extension-m20-r20/`` and ``analysis-extension-m20-r20-asm/``: the
  production matrix (v1.4, 20 revolutions, window rev 12..20), ALM and ASM;
* ``analysis-extension/``, ``ab-results-20261022/``, ``t16t17-20261111/``,
  ``v13-matrix-compare/``: the earlier windows and model versions used for the
  version evolution and the v1.2 ablations.

``--analysis-root`` (default: ``../analysis`` of this script, tracked in the
repository) supplies the AeroDyn BEM S curve (``aerodyn-verification``), the
ASM chordwise-pressure deposition experiment (``asm-v14-cpshape``) and the early
projection-width study (``p14``).  ``--experiment-root`` (default
``../data/experiment/uae6-archive``) supplies the measured operating conditions.

A dataset that is missing is recorded in ``manifest.md`` (and warned on stderr);
its figure/table is skipped, never invented.  Exit codes: 0 ok, 1 with
``--strict`` when something was missing or a ``--update-section`` marker has no
table, 2 when ``--data-root`` or the ALM production directory is absent.

``--update-section FILE`` (repeatable: the body section and its appendix) replaces,
in place, every block delimited by ``<!-- BEGIN table:NAME -->`` and
``<!-- END table:NAME -->`` by the generated ``NAME.md`` table (idempotent).

Reduced tables (``table_turbine_level``, ``table_totals``, ``table_error_stats``,
``table_bem_context``, ``table_stall``, ``table_setup``) are the ones quoted in the
body of the report; the ``*_full`` variants, the per-source ``table_setup_sources``
and ``table_provenance`` belong to the appendix.  Flow regimes are labelled
attached (5-7 m/s), transitional (8-10 m/s) and stalled (>= 13 m/s) everywhere.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import summarizeExtension as se  # noqa: E402

ALM_DIR = "analysis-extension-m20-r20"
ASM_DIR = "analysis-extension-m20-r20-asm"
OLD_DIR = "analysis-extension"
AB_DIR = "ab-results-20261022"
STATIONS = (0.30, 0.47, 0.63, 0.80, 0.95)
BAND = 10.0  # engineering acceptance criterion, percent
MAX_SPEED = se.MAX_SPEED
ATTACHED_MAX = 7  # highest wind speed of the attached regime [m/s]; 8..MAX_SPEED is transitional, above stalled
QUANTITIES = (("power", "P", "Power [kW]"), ("torque", "Q", "Shaft torque [N m]"), ("thrust", "T", "Blade thrust [N]"))
COLORS = {"exp": "black", "alm": "#1f77b4", "asm": "#d62728", "bem": "0.55"}
DEFAULT_CHORDWISE = "S5,S7,S9,S10,H7"
SETUP_CASE = "alm-U7-coarse-seqS-var-tip-pitch-dag-sorensen-total-neartip-m20-r20"  # a retained production case (S, 7 m/s)
SETUP_MESH = "mesh-coarse/log.checkMesh"

# (version label, window, {case: directory relative to --data-root})
VERSION_SOURCES = (
    ("v1.2", {
        "S5": f"{AB_DIR}/S-U5-v12", "S6": f"{AB_DIR}/S-U6-v12-w16-24", "S7": f"{AB_DIR}/S-U7-v12",
        "S8": f"{AB_DIR}/S-U8-v12", "H7": f"{AB_DIR}/H-U7-v12"}),
    ("v1.3", {
        "S5": "t16t17-20261111/S-U5-v13", "S6": "t16t17-20261111/S-U6-v13",
        "S7": "v13-matrix-compare/S-U7-var-tip-pitch-dag-sorensen-total",
        "S8": "t16t17-20261111/S-U8-v13", "S10": f"{OLD_DIR}/phasevi-S10-var-v1.3",
        "S13": f"{OLD_DIR}/phasevi-S13-var-v1.3", "S15": f"{OLD_DIR}/phasevi-S15-var-v1.3",
        "S20": f"{OLD_DIR}/phasevi-S20-var-v1.3", "S25": f"{OLD_DIR}/phasevi-S25-var-v1.3",
        "H7": "t16t17-20261111/H-U7-v13"}),
    ("v1.4 (rev 4..12)", {
        "S5": "t16t17-20261111/S-U5-neartip", "S6": "t16t17-20261111/S-U6-neartip",
        "S7": f"{OLD_DIR}/phasevi-S7", "S8": "t16t17-20261111/S-U8-neartip",
        "S10": f"{OLD_DIR}/phasevi-S10-var-tip-pitch-dag-sorensen-total-neartip",
        "S13": f"{OLD_DIR}/phasevi-S13-var-tip-pitch-dag-sorensen-total-neartip",
        "S15": f"{OLD_DIR}/phasevi-S15-var-tip-pitch-dag-sorensen-total-neartip",
        "S20": f"{OLD_DIR}/phasevi-S20-var-tip-pitch-dag-sorensen-total-neartip",
        "S25": f"{OLD_DIR}/phasevi-S25-var-tip-pitch-dag-sorensen-total-neartip",
        "H7": "t16t17-20261111/H-U7-neartip"}),
)
VERSION_CASES = ("S5", "S6", "S7", "S8", "S10", "S13", "S15", "S20", "S25", "H7")
AB_CASES = (("S", 5), ("S", 7), ("S", 8), ("H", 7))
# early projection-width study (H, 7 m/s, 4 revolutions, window rev 4..12): (label, directory, eps/h)
PROJECTION_RUNS = (
    ("ALM, meshFactor 1", "alm-hubfix", 2.0), ("ASM, meshFactor 0.5", "asm-mf0p5", 1.0), ("ASM, meshFactor 1", "asm-mf1", 2.0),
    ("ASM, meshFactor 2", "asm-mf2", 4.0), ("ASM, meshFactor 4", "asm-mf4", 8.0),
)
DEPOSITION_RUNS = (
    ("uniform split, nChordwise 5", "H7-uniform", "H7-cpshape-cp", "uniform"),
    ("deposited shape, nChordwise 5", "H7-cpshape", "H7-cpshape-cp", "deposited"),
    ("deposited shape, nChordwise 10", "H7-cpshape-nc10", "H7-cpshape-nc10-cp", "deposited"),
)


# ---------------------------------------------------------------- inputs

class Inputs:
    """Read-only access to the data roots with a record of what was used or missing."""

    def __init__(self, data_root: Path, analysis_root: Path, experiment_root: Path | None = None):
        self.data_root = data_root
        self.analysis_root = analysis_root
        self.experiment_root = experiment_root or analysis_root.parent / "data" / "experiment" / "uae6-archive"
        self.used: dict[str, int] = {}
        self.missing: list[str] = []

    def _mark(self, label: str, path: Path, count: int = 1) -> Path | None:
        if path.exists():
            self.used[label] = self.used.get(label, 0) + count
            return path
        if label not in self.missing:
            self.missing.append(label)
        return None

    def data(self, rel: str) -> Path | None:
        return self._mark(f"data-root/{rel}", self.data_root / rel)

    def analysis(self, rel: str) -> Path | None:
        return self._mark(f"analysis-root/{rel}", self.analysis_root / rel)

    def experiment(self, rel: str) -> Path | None:
        return self._mark(f"experiment-root/{rel}", self.experiment_root / rel)


def num(row: dict, key: str) -> float | None:
    try:
        return float(row[key])
    except (KeyError, TypeError, ValueError):
        return None


def regime_of(speed: int) -> str:
    """Flow-state label of a wind speed: attached, transitional or stalled."""
    if speed <= ATTACHED_MAX:
        return "attached"
    return "transitional" if speed <= MAX_SPEED else "stalled"


def case_name(seq: str, speed: int) -> str:
    return f"{seq}{speed}"


def parse_case(name: str) -> tuple[str, int]:
    m = re.fullmatch(r"([SH])(\d+)", name)
    if not m:
        raise ValueError(f"bad case name {name!r}")
    return m.group(1), int(m.group(2))


def load_matrix(inp: Inputs, dirname: str, model: str) -> dict:
    """``{(seq, speed): {perf, span, drift, directory}}`` of one production matrix."""
    base = inp.data(dirname)
    cases: dict = {}
    if base is None or not base.is_dir():
        return cases
    for stall in (False, True):
        for seq, speed, _r20, path in se.discover(base, stall=stall):
            if seq not in ("S", "H"):
                continue
            turb = [r for r in se.read_csv(path / "turbine_comparison.csv") if r["model"] == model]
            span = [r for r in se.read_csv(path / "spanwise_comparison.csv") if r["model"] == model]
            if not turb:
                continue
            perf = {r["quantity"]: (float(r["sim"]), float(r["experiment"])) for r in turb}
            drift, spread, window = False, None, None
            metrics = path / "metrics.json"
            if metrics.is_file():
                data = json.loads(metrics.read_text())
                drift_data = data.get("models", {}).get(model, {}).get("drift", {})
                drift = bool(drift_data.get("flag"))
                spread = (drift_data.get("cp") or {}).get("variation")
                w = data.get("window", {})
                if "discard_revolutions" in w and "end_revolutions" in w:
                    window = (w["discard_revolutions"], w["end_revolutions"])
            cases[(seq, speed)] = {
                "directory": path.name, "perf": perf, "drift": drift, "spread": spread, "window": window,
                "span": [{"r": float(r["r_over_R"]), "cn": float(r["c_ref_n"]), "cn_exp": float(r["cn_exp"]),
                          "dcn": 100.0 * float(r["dcn_frac"]), "ct": float(r["c_ref_t"]), "ct_exp": float(r["ct_exp"]),
                          "dct": 100.0 * float(r["dct_frac"])} for r in span]}
    inp.used[f"data-root/{dirname}/phasevi-* ({model})"] = len(cases)
    return cases


def load_root_flap(inp: Inputs, dirname: str) -> dict:
    out = {}
    base = inp.data(dirname)
    if base is None:
        return out
    for path in sorted(base.glob("root-H*")):
        m = re.fullmatch(r"root-H(\d+)", path.name)
        if not m:
            continue
        for r in se.read_csv(path / "root_moment_comparison.csv"):
            if r["channel"] == "eaerorfb_nm":
                out[("H", int(m.group(1)))] = {"exp": float(r["experiment_nm"]), "sim": float(r["alm_nm"]), "pct": float(r["delta_pct"])}
    return out


def load_probe(inp: Inputs, dirname: str) -> dict:
    out = {}
    base = inp.data(dirname)
    if base is None:
        return out
    for path in sorted(base.glob("probe-H*.md")):
        m = re.fullmatch(r"probe-H(\d+)", path.stem)
        if not m:
            continue
        rows = []
        for line in path.read_text().splitlines():
            parts = line.split()
            if len(parts) >= 6 and re.fullmatch(r"0\.\d\d", parts[0]):
                rows.append({"r": float(parts[0]), "exp": float(parts[1]), "alm": float(parts[2]), "delta": float(parts[3])})
        if rows:
            out[("H", int(m.group(1)))] = rows
    return out


def load_chordwise(inp: Inputs, dirname: str) -> dict:
    """``{case: {stations, profile_path}}`` for the ``chordwise-<S|H><U>`` directories."""
    out = {}
    base = inp.data(dirname)
    if base is None:
        return out
    for path in sorted(base.glob("chordwise-*")):
        m = re.fullmatch(r"chordwise-([SH])(\d+)", path.name)
        if not m or not path.is_dir():
            continue
        rows = se.read_csv(path / "station_metrics.csv")
        if not rows:
            continue
        out[(m.group(1), int(m.group(2)))] = {"stations": rows, "dir": path, "metrics": se.chordwise_row(path)}
    return out


def flagged(row: dict) -> bool:
    return any(t.startswith("beyond-attached:alpha") for t in row.get("flags", "").split(";"))


def run_errors(path: Path, model: str = "alm") -> dict | None:
    """Percent errors and window of one ``comparePhaseVI.py --out`` directory."""
    turb = [r for r in se.read_csv(path / "turbine_comparison.csv") if r["model"] == model]
    if not turb:
        return None
    out = {q: 100.0 * float(r["delta_frac"]) for r in turb for q in [r["quantity"]]}
    for r in se.read_csv(path / "spanwise_comparison.csv"):
        if r["model"] == model:
            out[f"cn{float(r['r_over_R']):.2f}"] = 100.0 * float(r["dcn_frac"])
    window = ""
    metrics = path / "metrics.json"
    if metrics.is_file():
        data = json.loads(metrics.read_text())
        w = data.get("window", {})
        window = f"{w.get('discard_revolutions', '?')}..{w.get('end_revolutions', '?')}"
        out["drift"] = bool(data.get("models", {}).get(model, {}).get("drift", {}).get("flag"))
    out["window"] = window
    return out


def load_versions(inp: Inputs, alm: dict) -> list[dict]:
    rows = []
    for label, sources in VERSION_SOURCES:
        for case in VERSION_CASES:
            rel = sources.get(case)
            if rel is None:
                continue
            path = inp.data(rel)
            data = run_errors(path) if path else None
            if data:
                rows.append({"version": label, "case": case, **data})
    for case in VERSION_CASES:
        seq, speed = parse_case(case)
        entry = alm.get((seq, speed))
        if entry:
            perf = entry["perf"]
            row = {"version": "v1.4 (rev 12..20)", "case": case, "window": "12..20", "drift": entry["drift"]}
            for q, (sim, exp) in perf.items():
                row[q] = 100.0 * (sim - exp) / exp
            for s in entry["span"]:
                row[f"cn{s['r']:.2f}"] = s["dcn"]
            rows.append(row)
    return rows


def parse_variant_summary(path: Path) -> list[dict]:
    """Rows of a ``summarizeVariants.py`` text (``== SEQ Uxx`` blocks, ``name | model | P | T | cn...``)."""
    rows, case = [], None
    for line in path.read_text().splitlines():
        m = re.match(r"^== ([SH]) U(\d+)", line)
        if m:
            case = case_name(m.group(1), int(m.group(2)))
            continue
        cells = [c.strip() for c in line.split("|")]
        if case is None or len(cells) < 9 or cells[0] == "variant":
            continue
        values = []
        for c in cells[2:9]:
            v = re.match(r"([+-]?\d+(?:\.\d+)?)", c)
            values.append(float(v.group(1)) if v else None)
        if None in values:
            continue
        rows.append({"case": case, "variant": cells[0], "P": values[0], "T": values[1],
                     "cn": dict(zip(STATIONS, values[2:7])), "source": cells[-1]})
    return rows


def load_scurve(inp: Inputs) -> list[dict]:
    path = inp.analysis("aerodyn-verification/s_curve.csv")
    if path is None:
        return []
    return [{k: float(v) for k, v in r.items() if k in ("wind_speed_m_s", "power_kw", "power_exp_kw", "thrust_n", "thrust_exp_n")}
            for r in se.read_csv(path)]


# ---------------------------------------------------------------- tables

def md_cell(value) -> str:
    return "-" if value is None else str(value).replace("|", "\\|")


def md_table(headers: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(md_cell(h) for h in headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(md_cell(c) for c in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def pct(value, band: bool = True, digits: int = 1) -> str:
    if value is None:
        return "-"
    return f"{value:+.{digits}f}" + ("*" if band and abs(value) > BAND else "")


def flt(value, digits: int = 2) -> str:
    return "-" if value is None else f"{value:.{digits}f}"


class Writer:
    def __init__(self, out: Path):
        self.out = out
        self.tables: dict[str, str] = {}
        self.figures: list[str] = []
        self.titles: dict[str, str] = {}
        self.written: set[str] = set()       # files written by this run (the manifest lists only these)
        self.table_names: list[str] = []     # every table, including the CSV-only ones

    def table(self, name: str, headers: list[str], rows: list[list], md_rows: list[list] | None = None, markdown: bool = True) -> None:
        with (self.out / f"{name}.csv").open("w", newline="") as handle:
            w = csv.writer(handle)
            w.writerow(headers)
            w.writerows([["" if c is None else c for c in row] for row in rows])
        self.written.add(f"{name}.csv")
        self.table_names.append(name)
        if not markdown:
            return
        text = md_table(headers, md_rows if md_rows is not None else rows)
        (self.out / f"{name}.md").write_text(text)
        self.written.add(f"{name}.md")
        self.tables[name] = text

    def figure(self, fig, name: str, dpi: int, rect=None) -> None:
        if rect is None and fig._suptitle is not None:
            rect = (0, 0, 1, 0.95)
        fig.tight_layout(rect=rect)
        self.figures.append(name)
        self.titles[name] = fig._suptitle.get_text() if fig._suptitle is not None else (fig.axes[0].get_title() if fig.axes else "")
        self.written.add(f"{name}.png")
        fig.savefig(self.out / f"{name}.png", dpi=dpi, bbox_inches="tight")
        plt.close(fig)


def err_pct(pair) -> float:
    sim, exp = pair
    return 100.0 * (sim - exp) / exp


def attached(matrix: dict) -> list[tuple[str, int]]:
    return sorted((k for k in matrix if k[1] <= MAX_SPEED), key=lambda k: (k[0] != "S", k[1]))


def table_turbine(w: Writer, alm: dict, asm: dict) -> None:
    """Integrated loads: the reduced body table (power and thrust, ALM) and the full table (torque and ASM too)."""
    headers = ["seq", "U [m/s]", "regime"]
    for _q, short, _l in QUANTITIES:
        headers += [f"{short} exp", f"{short} ALM", f"{short} ASM", f"d{short} ALM [%]", f"d{short} ASM [%]"]
    rows, md_rows = [], []
    small_headers = ["seq", "U [m/s]", "regime", "P exp", "P ALM", "dP ALM [%]", "T exp", "T ALM", "dT ALM [%]"]
    small_rows, small_md = [], []
    for key in sorted(alm, key=lambda k: (k[0] != "S", k[1])):
        seq, speed = key
        regime = regime_of(speed)
        row, md = [seq, speed, regime], [seq, speed, regime]
        small, small_m = [seq, speed, regime], [seq, speed, regime]
        for q, short, _l in QUANTITIES:
            sim, exp = alm[key]["perf"][q]
            asm_sim = asm.get(key, {}).get("perf", {}).get(q, (None, exp))[0]
            e_alm = err_pct((sim, exp))
            e_asm = err_pct((asm_sim, exp)) if asm_sim is not None else None
            digits = 3 if q == "power" else 0
            row += [round(exp, digits), round(sim, digits), None if asm_sim is None else round(asm_sim, digits), round(e_alm, 2), None if e_asm is None else round(e_asm, 2)]
            md += [f"{exp:.{digits}f}", f"{sim:.{digits}f}", "-" if asm_sim is None else f"{asm_sim:.{digits}f}", pct(e_alm), pct(e_asm)]
            if q != "torque":      # torque = power / rotor speed: the same relative error, stated once in the text
                small += [round(exp, digits), round(sim, digits), round(e_alm, 2)]
                small_m += [f"{exp:.{digits}f}", f"{sim:.{digits}f}", pct(e_alm)]
        rows.append(row)
        md_rows.append(md)
        small_rows.append(small)
        small_md.append(small_m)
    w.table("table_turbine_level", small_headers, small_rows, small_md)
    w.table("table_turbine_level_full", headers, rows, md_rows)


def counts(matrix: dict, keys, quantity: str) -> tuple[int, int]:
    errs = [abs(err_pct(matrix[k]["perf"][quantity])) for k in keys if k in matrix and quantity in matrix[k]["perf"]]
    return sum(1 for e in errs if e <= BAND), len(errs)


def table_totals(w: Writer, alm: dict, asm: dict, alm_dir: Path | None) -> dict:
    """Counts within the +-10 % criterion: the full table (recomputed, cross-checked against summarizeExtension) and the body table."""
    att = attached(alm)
    groups = (("S 5-10", [k for k in att if k[0] == "S"]), ("H 5-10", [k for k in att if k[0] == "H"]), ("S+H 5-10", att),
              ("S 13-25 (stalled)", [k for k in alm if k[1] > MAX_SPEED]))
    rows = []
    for label, keys in groups:
        for q, _s, name in QUANTITIES:
            a, n = counts(alm, keys, q)
            b, m = counts(asm, keys, q)
            rows.append([label, q, f"{a}/{n}", f"{b}/{m}" if m else None])
        for st in STATIONS:
            def cn_count(matrix):
                ok = tot = 0
                for k in keys:
                    for s in matrix.get(k, {}).get("span", []):
                        if abs(s["r"] - st) < 1e-6:
                            tot += 1
                            ok += abs(s["dcn"]) <= BAND
                return ok, tot
            a, n = cn_count(alm)
            b, m = cn_count(asm)
            rows.append([label, f"c_n r/R {st:.2f}", f"{a}/{n}", f"{b}/{m}" if m else None])
    rows.append(["all runs", "drift flag raised (per-revolution spread > 1 %)", f"{sum(1 for e in alm.values() if e['drift'])}/{len(alm)}",
                 f"{sum(1 for e in asm.values() if e['drift'])}/{len(asm)}" if asm else None])
    # cross-check against the existing summary tool over the same directory
    reported = {}
    if alm_dir is not None:
        se_rows = [se.turbine_row(p, alm_dir, s, u, r, "alm") for s, u, r, p in se.discover(alm_dir)]
        se.mark_primary(se_rows)
        for line in se.turbine_table(se_rows, "alm"):
            m = re.match(r"(power|torque|thrust): (\d+)/(\d+) cases", line)
            if m:
                reported[m.group(1)] = (int(m.group(2)), int(m.group(3)))
            m = re.match(r"cn: (\d+)/(\d+) station-cases", line)
            if m:
                reported["cn"] = (int(m.group(1)), int(m.group(2)))
    mine = {q: counts(alm, att, q) for q, _s, _n in QUANTITIES}
    cn_ok = sum(abs(s["dcn"]) <= BAND for k in att for s in alm[k]["span"])
    mine["cn"] = (cn_ok, sum(len(alm[k]["span"]) for k in att))
    rows.append(["crosscheck", "summarizeExtension.py ALM (power/torque/thrust/cn)",
                 " ; ".join(f"{k} {reported[k][0]}/{reported[k][1]}" for k in ("power", "torque", "thrust", "cn") if k in reported) or None,
                 "match" if reported and all(reported.get(k) == v for k, v in mine.items()) else ("MISMATCH" if reported else None)])
    w.table("table_totals_full", ["group", "quantity", "ALM within +-10 %", "ASM within +-10 %"], rows)
    # body table: ALM, one row per regime, power and thrust (the independent load comparisons) and c_n per station
    body_groups = (("S+H 5-7 (attached)", [k for k in alm if k[1] <= ATTACHED_MAX]),
                   ("S+H 8-10 (transitional)", [k for k in alm if ATTACHED_MAX < k[1] <= MAX_SPEED]),
                   ("S+H 5-10", att), ("S 13-25 (stalled)", [k for k in alm if k[1] > MAX_SPEED]))
    body_rows = []
    for label, keys in body_groups:
        keys = sorted(keys, key=lambda k: (k[0] != "S", k[1]))
        row = [label, len(keys)]
        for q in ("power", "thrust"):
            a, n = counts(alm, keys, q)
            row.append(f"{a}/{n}")
        for st in STATIONS:
            vals = [abs(s["dcn"]) <= BAND for k in keys for s in alm[k]["span"] if abs(s["r"] - st) < 1e-6]
            row.append(f"{sum(vals)}/{len(vals)}")
        row.append(f"{sum(1 for k in keys if alm[k]['drift'])}/{len(keys)}")
        spreads = [alm[k]["spread"] for k in keys if alm[k].get("spread") is not None]
        row.append(f"{100.0 * max(spreads):.2f}" if spreads else None)
        body_rows.append(row)
    w.table("table_totals", ["group", "cases", "power", "thrust"] + [f"c_n r/R {st:.2f}" for st in STATIONS] + ["drift flag raised", "max C_P spread per revolution [%]"], body_rows)
    return {"mine": mine, "reported": reported}


def fmt_cell(err, exp, digits=3):
    return f"{err:+.1f}{'*' if abs(err) > BAND else ''} ({exp:.{digits}f})"


def table_spanwise(w: Writer, alm: dict, asm: dict) -> None:
    headers = ["seq", "U [m/s]", "model", "quantity", "r/R", "exp", "sim", "error [%]"]
    long_rows = []
    for key in sorted(alm, key=lambda k: (k[0] != "S", k[1])):
        for model, matrix in (("ALM", alm), ("ASM", asm)):
            for s in matrix.get(key, {}).get("span", []):
                long_rows.append([key[0], key[1], model, "c_n", s["r"], round(s["cn_exp"], 4), round(s["cn"], 4), round(s["dcn"], 2)])
                long_rows.append([key[0], key[1], model, "c_t", s["r"], round(s["ct_exp"], 4), round(s["ct"], 4), round(s["dct"], 2)])
    w.table("table_spanwise_long", headers, long_rows, markdown=False)
    for quantity, field, exp_field, sim_field, name in (("c_n", "dcn", "cn_exp", "cn", "table_spanwise_cn"), ("c_t", "dct", "ct_exp", "ct", "table_spanwise_ct")):
        rows, md = [], []
        for key in sorted(alm, key=lambda k: (k[0] != "S", k[1])):
            span = {round(s["r"], 2): s for s in alm[key]["span"]}
            ok = sum(abs(span[st][field]) <= BAND for st in STATIONS if st in span)
            if quantity == "c_n":
                cells = [fmt_cell(span[st][field], span[st][exp_field]) if st in span else "-" for st in STATIONS]
            else:  # c_t is ~0 where the flow separates: a percent error is meaningless, give the absolute difference
                cells = [f"{span[st][sim_field] - span[st][exp_field]:+.3f} ({span[st][exp_field]:.3f})" if st in span else "-" for st in STATIONS]
            md.append([case_name(*key), *cells] + ([f"{ok}/{len(span)}"] if quantity == "c_n" else []))
            for st in STATIONS:
                if st not in span:
                    continue
                a = next((x for x in asm.get(key, {}).get("span", []) if abs(x["r"] - st) < 1e-6), None)
                rows.append([case_name(*key), key[0], key[1], st, span[st][exp_field], span[st][sim_field], round(span[st][field], 3),
                             None if a is None else a[sim_field], None if a is None else round(a[field], 3)])
        headers = ["case"] + [f"r/R {st:.2f}" for st in STATIONS] + (["in band"] if quantity == "c_n" else [])
        w.table(name, ["case", "seq", "U", "r/R", f"{quantity} exp", f"{quantity} ALM", "error ALM [%]", f"{quantity} ASM", "error ASM [%]"], rows, markdown=False)
        text = md_table(headers, md)
        (w.out / f"{name}.md").write_text(text)
        w.written.add(f"{name}.md")
        w.tables[name] = text
    rows = []
    summary: dict[str, list] = {"power dP": [], "thrust dT": [], "c_n (any station)": []}
    for key in sorted(alm, key=lambda k: (k[0] != "S", k[1])):
        if key not in asm:
            continue
        diffs = [abs(a["dcn"] - b["dcn"]) for a in alm[key]["span"] for b in asm[key]["span"] if abs(a["r"] - b["r"]) < 1e-6]
        pa = abs(err_pct(alm[key]["perf"]["power"]) - err_pct(asm[key]["perf"]["power"]))
        ta = abs(err_pct(alm[key]["perf"]["thrust"]) - err_pct(asm[key]["perf"]["thrust"]))
        rows.append([case_name(*key), f"{pa:.2f}", f"{ta:.2f}", f"{max(diffs):.2f}" if diffs else None])
        summary["power dP"].append((pa, case_name(*key)))
        summary["thrust dT"].append((ta, case_name(*key)))
        for a in alm[key]["span"]:
            for b in asm[key]["span"]:
                if abs(a["r"] - b["r"]) < 1e-6:
                    summary["c_n (any station)"].append((abs(a["dcn"] - b["dcn"]), f"{case_name(*key)} r/R {a['r']:.2f}"))
    w.table("table_asm_vs_alm", ["case", "max |dP ASM-ALM| [pp]", "|dT ASM-ALM| [pp]", "max |dc_n ASM-ALM| [pp]"], rows)
    eq = [[q, f"{max(v)[0]:.2f}", max(v)[1]] for q, v in summary.items() if v]
    if eq:
        w.table("table_asm_equivalence", ["quantity", "largest ASM - ALM difference [pp]", "case"], eq)


def chordwise_tables(w: Writer, chord: dict) -> None:
    rows, md = [], []
    for key in sorted(chord, key=lambda k: (k[0] != "S", k[1])):
        d = chord[key]["metrics"]
        a, v = d["all"], d["valid"]
        row = [case_name(*key), a["n"], a["up"], a["lo"], a["xcp"], a["cpmin"], v["n"], v["up"], v["lo"], v["xcp"], v["cpmin"]]
        rows.append([None if x is None else (round(x, 4) if isinstance(x, float) else x) for x in row])
        md.append([row[0], row[1]] + [flt(x) for x in row[2:6]] + [row[6]] + [flt(x) for x in row[7:]])
    headers = ["case", "stations", "RMS up", "RMS lo", "|xcp err|", "|cpmin err|", "valid stations", "RMS up (valid)", "RMS lo (valid)", "|xcp err| (valid)", "|cpmin err| (valid)"]
    w.table("table_chordwise_cases", headers, rows, md)
    plain = [chord[k]["metrics"] for k in chord]
    pooled = []
    for which, title in (("all", "all stations"), ("valid", "stations inside the attached validity")):
        def avg(key):
            vals = [d[which][key] for d in plain if d[which][key] is not None]
            return sum(vals) / len(vals) if vals else None
        pooled.append([title, len(plain), sum(d[which]["n"] for d in plain), flt(avg("up")), flt(avg("lo")), flt(avg("xcp")), flt(avg("cpmin"))])
    w.table("table_chordwise_pooled", ["selection", "runs", "stations", "RMS up", "RMS lo", "|xcp err|", "|cpmin err|"], pooled)
    rows = []
    for st in STATIONS:
        sel = [r for c in chord.values() for r in c["stations"] if abs(float(r["station"]) - st) < 1e-6]
        ok = [r for r in sel if not flagged(r)]

        def avg(rs, key, absolute=False):
            vals = [num(r, key) for r in rs]
            vals = [abs(v) if absolute else v for v in vals if v is not None]
            return sum(vals) / len(vals) if vals else None
        rows.append([f"{st:.2f}", len(ok), len(sel), flt(avg(ok, "rms_upper_alpha")), flt(avg(ok, "rms_lower_alpha")),
                     flt(avg(ok, "xcp_exp"), 3), flt(avg(ok, "xcp_err_alpha", True), 3), flt(avg(ok, "cpmin_err_alpha", True)),
                     flt(avg(sel, "rms_upper_alpha")), flt(avg(sel, "rms_lower_alpha"))])
    w.table("table_chordwise_stations", ["r/R", "valid", "of", "RMS up", "RMS lo", "x_cp/c exp", "|xcp err|", "|cpmin err|", "RMS up (all)", "RMS lo (all)"], rows)


def table_chordwise_asm(w: Writer, chord: dict, chord_asm: dict) -> None:
    """Largest ASM - ALM difference of the reconstruction statistics (the ASM strips are uniform: expected ~0)."""
    keys = sorted(k for k in chord if k in chord_asm)
    if not keys:
        return
    rows = []
    for label, which in (("all stations", "all"), ("in-validity stations", "valid")):
        for stat, name in (("up", "RMS up"), ("lo", "RMS lo"), ("xcp", "|xcp err|"), ("cpmin", "|cpmin err|")):
            diffs = [abs(chord[k]["metrics"][which][stat] - chord_asm[k]["metrics"][which][stat]) for k in keys
                     if chord[k]["metrics"][which][stat] is not None and chord_asm[k]["metrics"][which][stat] is not None]
            rows.append([label, name, len(diffs), f"{max(diffs):.3f}" if diffs else None])
    w.table("table_chordwise_asm_vs_alm", ["selection", "statistic", "cases", "max abs ASM - ALM difference"], rows)


def table_alpha(w: Writer, chord: dict) -> None:
    rows = []
    for key in sorted(chord, key=lambda k: (k[0] != "S", k[1])):
        alphas = {round(float(r["station"]), 2): num(r, "alpha_sim") for r in chord[key]["stations"]}
        rows.append([case_name(*key)] + [flt(alphas.get(st), 1) for st in STATIONS]
                    + [sum(1 for r in chord[key]["stations"] if flagged(r))])
    w.table("table_alpha", ["case"] + [f"alpha r/R {st:.2f} [deg]" for st in STATIONS] + ["stations beyond attached (alpha > 14 deg)"], rows)


def table_validity(w: Writer, alm: dict, asm: dict, chord: dict) -> list[dict]:
    speeds = sorted({k[1] for k in alm})
    rows, md, regimes = [], [], []
    for u in speeds:
        parts, fails = {}, []
        for seq in ("S", "H"):
            entry = alm.get((seq, u))
            if entry:
                parts[seq] = {q: err_pct(entry["perf"][q]) for q, _s, _l in QUANTITIES}
                fails += [f"{seq} {short}" for q, short, _l in QUANTITIES if abs(parts[seq][q]) > BAND]
        total = sum(len(QUANTITIES) for seq in ("S", "H") if (seq, u) in alm)
        if not fails:
            agreement = "within criterion"
        elif len(fails) == total:
            agreement = "outside criterion"
        else:
            agreement = "partly within criterion: " + ", ".join(fails) + " outside"
        regime = f"{regime_of(u)}; {agreement}"
        alpha = [num(r, "alpha_sim") for r in chord.get(("S", u), {}).get("stations", [])]
        alpha = [a for a in alpha if a is not None]
        row = [u, regime, flt(max(alpha), 1) if alpha else None]
        for seq in ("S", "H"):
            p = parts.get(seq)
            row.append(" / ".join(f"{p[q]:+.1f}" for q, _s, _l in QUANTITIES) if p else None)
        cn = []
        for seq in ("S", "H"):
            e = alm.get((seq, u))
            cn.append(f"{sum(abs(s['dcn']) <= BAND for s in e['span'])}/{len(e['span'])}" if e else None)
        rows.append(row + cn)
        regimes.append({"speed": u, "regime": regime})
    w.table("table_validity", ["U [m/s]", "regime", "max alpha S [deg]", "S: dP / dQ / dT [%]", "H: dP / dQ / dT [%]", "S c_n in band", "H c_n in band"], rows)
    return regimes


def table_root_flap(w: Writer, root_alm: dict, root_asm: dict) -> None:
    rows = []
    for key in sorted(root_alm, key=lambda k: k[1]):
        a, b = root_alm[key], root_asm.get(key)
        rows.append([f"H{key[1]}", round(a["exp"], 1), round(a["sim"], 1), round(a["pct"], 2),
                     None if b is None else round(b["sim"], 1), None if b is None else round(b["pct"], 2)])
    md = [[r[0], r[1], r[2], pct(r[3]), r[4], pct(r[5])] for r in rows]
    w.table("table_root_flap", ["case", "EAERORFB exp [N m]", "ALM [N m]", "ALM [%]", "ASM [N m]", "ASM [%]"], rows, md)


def table_probe(w: Writer, probe: dict) -> None:
    rows = []
    for key in sorted(probe, key=lambda k: k[1]):
        d = probe[key]
        rows.append([f"H{key[1]}"] + [f"{r['delta']:+.1f}" for r in d] + [f"{sum(r['delta'] for r in d) / len(d):+.1f}"])
    stations = next(iter(probe.values()))
    w.table("table_probe", ["case"] + [f"r/R {r['r']:.2f}" for r in stations] + ["mean"], rows)


def table_windows(w: Writer, inp: Inputs, alm: dict) -> None:
    base = inp.data(OLD_DIR)
    if base is None:
        return
    rows = []
    for seq, speed, r20, path in se.discover(base):
        if r20 or seq not in ("S", "H") or (seq, speed) not in alm:
            continue
        old = se.turbine_row(path, base, seq, speed, False)
        new = alm[(seq, speed)]["perf"]
        if "power" not in old:
            continue
        rows.append([case_name(seq, speed), "4..12", pct(old["power"][0], False), pct(old["thrust"][0], False), "yes" if old["drift"] else "no",
                     "12..20", pct(err_pct(new["power"]), False), pct(err_pct(new["thrust"]), False), "yes" if alm[(seq, speed)]["drift"] else "no"])
    if rows:
        w.table("table_windows", ["case", "old window", "dP [%]", "dT [%]", "drift", "production window", "dP [%]", "dT [%]", "drift"], rows)


def table_versions(w: Writer, versions: list[dict]) -> None:
    labels = [v for v, _s in VERSION_SOURCES] + ["v1.4 (rev 12..20)"]
    long_rows = []
    for r in versions:
        long_rows.append([r["version"], r["case"], r.get("window", ""), r.get("power"), r.get("torque"), r.get("thrust")]
                         + [r.get(f"cn{st:.2f}") for st in STATIONS] + [r.get("drift")])
    w.table("table_versions_long", ["version", "case", "window", "dP [%]", "dQ [%]", "dT [%]"] + [f"dcn {st:.2f} [%]" for st in STATIONS] + ["drift"],
            [[round(c, 2) if isinstance(c, float) else c for c in row] for row in long_rows], markdown=False)
    index = {(r["version"], r["case"]): r for r in versions}
    for metric, key, title in (("P", "power", "dP"), ("T", "thrust", "dT"), ("cn0.95", "cn0.95", "dc_n r/R 0.95"), ("cn0.30", "cn0.30", "dc_n r/R 0.30")):
        rows = []
        for case in VERSION_CASES:
            cells = []
            for label in labels:
                r = index.get((label, case))
                cells.append("-" if r is None or key not in r else pct(r[key], True))
            if any(c != "-" for c in cells):
                rows.append([case] + cells)
        w.table(f"table_versions_{metric}", ["case"] + [f"{title}, {l} [%]" for l in labels], rows)
    summary = []
    columns = (("dP", "power", "S5"), ("dP", "power", "S7"), ("dP", "power", "S8"), ("dP", "power", "H7"), ("dc_n 0.95", "cn0.95", "S8"), ("dc_n 0.95", "cn0.95", "H7"))
    for label in labels[:3]:
        summary.append([label] + [pct(index[(label, case)][key], True) if (label, case) in index and key in index[(label, case)] else "-" for _t, key, case in columns])
    w.table("table_versions_summary", ["version"] + [f"{title} {case} [%]" for title, _k, case in columns], summary)
    windows = []
    for case in VERSION_CASES:
        windows.append([case] + [("-" if (l, case) not in index else index[(l, case)].get("window") or "?") for l in labels])
    w.table("table_versions_windows", ["case"] + [f"window {l}" for l in labels], windows)


def table_ablation(w: Writer, rows: list[dict]) -> None:
    out = []
    for r in rows:
        out.append([r["case"], r["variant"], pct(r["P"], False), pct(r["T"], False)] + [pct(r["cn"][st], False) for st in STATIONS])
    w.table("table_ablation_v12", ["case", "variant (v1.2 base)", "dP [%]", "dT [%]"] + [f"dc_n {st:.2f} [%]" for st in STATIONS], out)


def table_deposition(w: Writer, inp: Inputs) -> list[dict]:
    rows, curves = [], []
    for label, turb_dir, cp_dir, which in DEPOSITION_RUNS:
        turb = inp.analysis(f"asm-v14-cpshape/{turb_dir}/turbine_comparison.csv")
        cp = inp.analysis(f"asm-v14-cpshape/{cp_dir}/station_metrics.csv")
        if turb is None or cp is None:
            continue
        power = next((r for r in se.read_csv(turb) if r["quantity"] == "power" and r["model"] == "asm"), None)
        st = se.read_csv(cp)
        rms = [num(r, f"rms_dcp_{which}") for r in st]
        xcp = [num(r, f"xcp_err_{which}") for r in st]
        if power is None or None in rms or None in xcp:
            continue
        rows.append([label, f"{100.0 * float(power['delta_frac']):+.2f}"] + [f"{x:.2f}" for x in rms] + [f"{sum(rms) / len(rms):.2f}", f"{sum(abs(x) for x in xcp) / len(xcp):.3f}"])
        curves.append({"label": label})
    if rows:
        w.table("table_asm_deposition", ["ASM H7 run (rev 4..12)", "dP [%]"] + [f"RMS dCp r/R {s:.2f}" for s in STATIONS] + ["mean RMS dCp", "mean |xcp err|"], rows)
    return curves


def table_stations(w: Writer, inp: Inputs) -> None:
    """Chord and twist of the elements at the five measurement stations, and chord over cell size."""
    case = inp.data(SETUP_CASE)
    if case is None or not (case / "system" / "fvOptions").is_file():
        return
    text = (case / "system" / "fvOptions").read_text()
    radius = foam_value(text, "rotorRadius")
    m = re.search(r"blade1\s*\{.*?elementData\s*\((.*?)\n\s*\);", text, flags=re.S)
    if not radius or not m:
        return
    pts = [tuple(float(x) for x in g.split()) for g in re.findall(r"\(([^()]+)\)", m.group(1))]
    pts = [p for p in pts if len(p) >= 6]
    if len(pts) < 2:
        return
    cell = 2.0 * float(radius) / 32.0  # coarse level: D/32
    mesh_factor = foam_value(text, "meshFactor")
    eps = 2.0 * cell * float(mesh_factor) if mesh_factor else None  # calcProjectionEpsilon: 2 cbrt(V) meshFactor
    rows = []
    for st in STATIONS:
        r = st * float(radius)
        for a, b in zip(pts, pts[1:]):
            if a[1] <= r <= b[1]:
                f = (r - a[1]) / (b[1] - a[1])
                chord = a[3] + f * (b[3] - a[3])
                twist = a[5] + f * (b[5] - a[5])
                rows.append([f"{st:.2f}", f"{r:.3f}", f"{chord:.3f}", f"{twist:.2f}", f"{chord / cell:.2f}",
                             None if eps is None else f"{eps:.3f}", None if eps is None else f"{eps / chord:.2f}", f"{chord / 5 / cell:.2f}"])
                break
    if rows:
        w.table("table_stations", ["r/R", "r [m]", "chord [m]", "element twist [deg]", "chord / cell size h (h = D/32 = %.4f m)" % cell,
                                   "projection width eps [m]", "eps / c", "ASM strip width c/5 over h"], rows)


RANGES = (("5-7 m/s (attached)", 5, 7), ("8-10 m/s (transitional)", 8, 10), ("5-10 m/s", 5, 10), ("13-25 m/s (stalled)", 13, 25))
BODY_RANGES = ("5-7 m/s (attached)", "8-10 m/s (transitional)", "13-25 m/s (stalled)")


def stats(values: list[float]) -> list:
    if not values:
        return [0, None, None, None]
    return [len(values), f"{sum(values) / len(values):+.1f}", f"{sum(abs(v) for v in values) / len(values):.1f}", f"{max(abs(v) for v in values):.1f}"]


def table_error_stats(w: Writer, alm: dict, asm: dict) -> None:
    rows = []
    for label, lo, hi in RANGES:
        for model, matrix in (("ALM", alm), ("ASM", asm)):
            keys = [k for k in matrix if lo <= k[1] <= hi]
            for q, short, _l in QUANTITIES:
                rows.append([label, model, f"d{short}", *stats([err_pct(matrix[k]["perf"][q]) for k in keys])])
            for st in STATIONS:
                vals = [s["dcn"] for k in keys for s in matrix[k]["span"] if abs(s["r"] - st) < 1e-6]
                rows.append([label, model, f"dc_n {st:.2f}", *stats(vals)])
    headers = ["range (S and H)", "model", "quantity", "n", "mean error [%]", "mean abs error [%]", "max abs error [%]"]
    w.table("table_error_stats_full", headers, rows)
    # body table: ALM, S and H together, one block per regime, torque omitted (same relative error as power)
    body = [[r[0]] + r[2:] for r in rows if r[1] == "ALM" and r[0] in BODY_RANGES and r[2] != "dQ"]
    w.table("table_error_stats", [headers[0]] + headers[2:], body)


def table_experiment(w: Writer, inp: Inputs, speeds: dict[str, set]) -> None:
    """Operating conditions and measured turbine loads of the simulated points (archive tables)."""
    rows = []
    for seq in ("S", "H"):
        path = inp.experiment(f"sequence_{seq}_performance.csv")
        if path is None:
            continue
        for r in se.read_csv(path):
            if abs(float(r.get("yaw_deg", 0))) > 0.5:
                continue
            u = int(round(float(r["wind_speed_m_s"])))
            if u in speeds.get(seq, ()) and not any(x[0] == seq and x[1] == u for x in rows):
                rows.append([seq, u, round(float(r["rpm"]), 2), round(float(r["tsr"]), 3), round(float(r["rho_kg_m3"]), 4),
                             round(float(r["rotpow_kw"]), 3), round(float(r["lsstqcor_nm"]), 1), round(float(r["eaeroth_n"]), 1)])
    rows.sort(key=lambda r: (r[0] != "S", r[1]))
    if rows:
        w.table("table_experiment_conditions", ["seq", "U [m/s]", "rotor speed [rpm]", "TSR", "rho [kg/m3]", "ROTPOW [kW]", "LSSTQCOR [N m]", "EAEROTH [N]"], rows)
    by = {(r[0], r[1]): r for r in rows}
    spread = []
    for u in sorted({r[1] for r in rows}):
        a, b = by.get(("S", u)), by.get(("H", u))
        if a and b:
            spread.append([u, *(round(100.0 * (a[i] - b[i]) / b[i], 2) for i in (5, 6, 7))])
    if spread:
        w.table("table_sequence_spread", ["U [m/s]", "S - H, ROTPOW [%]", "S - H, LSSTQCOR [%]", "S - H, EAEROTH [%]"], spread,
                [[r[0]] + [pct(x, False) for x in r[1:]] for r in spread])


def foam_value(text: str, key: str) -> str | None:
    m = re.search(rf"^\s*{key}\s+([^;]+);", text, flags=re.M)
    return m.group(1).strip() if m else None


def foam_block(text: str, name: str) -> str:
    """Body of the first non-nested ``name { ... }`` block of a dictionary text ('' when absent)."""
    m = re.search(rf"^\s*{name}\s*\{{([^{{}}]*)\}}", text, flags=re.M)
    return m.group(1) if m else ""


def foam_entry(text: str, key: str) -> str | None:
    """Value of ``key <value>;`` (``key`` is a regular expression); whitespace collapsed."""
    m = re.search(rf"^\s*{key}\s+([^;]+);", text, flags=re.M)
    return " ".join(m.group(1).split()) if m else None


def patch_types(text: str) -> dict[str, str]:
    """``{patch: type}`` of the ``boundaryField`` of a field file."""
    m = re.search(r"boundaryField\s*\{(.*)\}", text, flags=re.S)
    out = {}
    for name, body in re.findall(r"(\w+)\s*\{([^{}]*)\}", m.group(1) if m else ""):
        t = re.search(r"\btype\s+(\w+);", body)
        if t:
            out[name] = t.group(1)
    return out


def describe_patches(types: dict[str, str]) -> str:
    groups: dict[str, list[str]] = {}
    for name, kind in types.items():
        groups.setdefault(kind, []).append(name)
    return "; ".join(f"{', '.join(names)} {kind}" for kind, names in groups.items())


def read_text(path: Path) -> str:
    return path.read_text() if path.is_file() else ""


def setup_rows(inp: Inputs, alm: dict) -> list[list]:
    """``[item, value, source]`` rows read from one retained production case (S, 7 m/s) and the shared mesh log."""
    case = inp.data(SETUP_CASE)
    if case is None:
        return []
    rows: list[list] = []
    ctl, fvt = read_text(case / "system" / "controlDict"), read_text(case / "system" / "fvOptions")
    schemes, solution = read_text(case / "system" / "fvSchemes"), read_text(case / "system" / "fvSolution")
    meta = json.loads(read_text(case / "run.json") or "{}")
    dt, end = foam_value(ctl, "deltaT"), foam_value(ctl, "endTime")
    tsr, radius, hub = foam_value(fvt, "tipSpeedRatio"), foam_value(fvt, "rotorRadius"), foam_value(fvt, "hubRadius")
    speed = meta.get("wind_speed_m_s")
    # mesh and domain
    mesh_log = inp.data(SETUP_MESH)
    log = read_text(mesh_log) if mesh_log is not None else ""
    cells = re.search(r"^\s*cells:\s+(\d+)", log, flags=re.M)
    if cells:
        rows.append(["background mesh cells (coarse, D/32)", f"{int(cells.group(1)):,}", SETUP_MESH])
    hexa = re.search(r"^\s*hexahedra:\s+(\d+)", log, flags=re.M)
    aspect = re.search(r"Max aspect ratio = ([\d.eE+-]+)", log)
    nonorth = re.search(r"non-orthogonality Max: ([\d.eE+-]+)", log)
    if cells and hexa and aspect and nonorth:
        kind = "hexahedral blockMesh" if hexa.group(1) == cells.group(1) and (case / "system" / "blockMeshDict").is_file() else "mixed mesh"
        rows.append(["mesh type and quality", f"{kind}; max aspect ratio {float(aspect.group(1)):.2f}; max non-orthogonality {nonorth.group(1)}", SETUP_MESH])
    block = read_text(case / "system" / "blockMeshDict")
    verts = re.search(r"vertices\s*\((.*?)\n\s*\);", block, flags=re.S)
    origin = foam_value(fvt, "origin")
    if verts and radius and origin:
        pts = [tuple(float(x) for x in g.split()) for g in re.findall(r"\(([^()]+)\)", verts.group(1))]
        hub_z = float(origin.strip("()").split()[2])
        d = 2.0 * float(radius)
        lo, hi = [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
        rows.append(["domain extent [D]", f"x {lo[0] / d:.1f}..{hi[0] / d:.1f}, y {lo[1] / d:.1f}..{hi[1] / d:.1f}, z about the hub {(lo[2] - hub_z) / d:.1f}..{(hi[2] - hub_z) / d:.1f}",
                     "system/blockMeshDict, system/fvOptions (origin)"])
    # time stepping and run length
    if dt:
        rows.append(["time step deltaT [s]", dt, "system/controlDict"])
        rows.append(["adjustTimeStep", foam_value(ctl, "adjustTimeStep"), "system/controlDict"])
    if dt and end and tsr and radius and speed:
        omega = float(tsr) * float(speed) / float(radius)
        period = 2.0 * 3.141592653589793 / omega
        rows += [["rotor speed [rpm]", f"{omega * 60.0 / (2.0 * 3.141592653589793):.2f}", "tipSpeedRatio * U / R"],
                 ["steps per revolution", f"{period / float(dt):.0f}", "period / deltaT"],
                 ["blade-tip travel per step [m]", f"{omega * float(radius) * float(dt):.4f}", "Omega R deltaT"],
                 ["end time [s] / revolutions", f"{float(end):.3f} / {float(end) / period:.2f}", "controlDict endTime / period"]]
    windows = sorted({e["window"] for e in alm.values() if e.get("window")})
    if len(windows) == 1:
        rows.append(["averaging window [revolutions]", f"{windows[0][0]}..{windows[0][1]} ({windows[0][1] - windows[0][0]} revolutions)", "metrics.json of the comparison outputs"])
    # turbulence, boundary conditions
    turb = read_text(case / "constant" / "turbulenceProperties")
    model, kind = foam_entry(turb, "RASModel"), foam_entry(turb, "simulationType")
    if model and kind:
        rows.append(["turbulence model", f"{model} ({kind})", "constant/turbulenceProperties"])
    described: dict[str, list[str]] = {}
    lateral = set()
    for field in ("U", "k", "omega", "nut", "p"):
        types = patch_types(read_text(case / "0" / field))
        if types:
            described.setdefault(describe_patches(types), []).append(field)
            if field == "U":
                lateral = {kind for name, kind in types.items() if name not in ("inlet", "outlet")}
    for desc, fields in described.items():
        rows.append([f"boundary conditions {', '.join(fields)}", desc, "0/" + ", 0/".join(fields)])
    if lateral:
        rows.append(["tunnel walls and ground", "not represented: all lateral boundaries are symmetryPlane" if lateral == {"symmetryPlane"} else "see the boundary conditions", "0/U"])
    k_in, om_in = foam_entry(read_text(case / "0" / "k"), r"internalField\s+uniform"), foam_entry(read_text(case / "0" / "omega"), r"internalField\s+uniform")
    if k_in and om_in and speed:
        k, om = float(k_in), float(om_in)
        rows.append(["inlet k [m2/s2] / omega [1/s]", f"{k_in} / {om_in}", "0/k, 0/omega"])
        rows.append(["inlet turbulence intensity [%] (derived)", f"{100.0 * (2.0 * k / 3.0) ** 0.5 / float(speed):.2f}", "I = sqrt(2k/3) / U"])
        rows.append(["inlet turbulence length scale [m] (derived)", f"{k ** 0.5 / (0.09 ** 0.25 * om):.2f}", "L = sqrt(k) / (C_mu^(1/4) omega), C_mu = 0.09"])
    # numerical schemes and solver loop
    ddt = foam_entry(foam_block(schemes, "ddtSchemes"), "default")
    if ddt:
        rows.append(["time scheme", ddt, "system/fvSchemes"])
    conv_u, conv_k = foam_entry(schemes, r"div\(phi,U\)"), foam_entry(schemes, r"div\(phi,k\)")
    if conv_u:
        rows.append(["convection U", conv_u, "system/fvSchemes"])
    if conv_k:
        rows.append(["convection k, omega", conv_k, "system/fvSchemes"])
    p_block, pf_block, u_block = foam_block(solution, "p"), foam_block(solution, "pFinal"), re.search(r'"\(U\|k\|omega\)"\s*\{([^{}]*)\}', solution)
    if p_block:
        rows.append(["pressure solver", f"{foam_entry(p_block, 'solver')}, tolerance {foam_entry(p_block, 'tolerance')}, relTol {foam_entry(p_block, 'relTol')} "
                                        f"(final pass {foam_entry(pf_block, 'tolerance')}, relTol {foam_entry(pf_block, 'relTol')})", "system/fvSolution"])
    if u_block:
        rows.append(["U, k, omega solver", f"{foam_entry(u_block.group(1), 'solver')} {foam_entry(u_block.group(1), 'smoother')}, tolerance "
                                           f"{foam_entry(u_block.group(1), 'tolerance')}, relTol {foam_entry(u_block.group(1), 'relTol')}", "system/fvSolution"])
    pimple = foam_block(solution, "PIMPLE")
    if pimple:
        rows.append(["PIMPLE loop", ", ".join(f"{k} {foam_entry(pimple, k)}" for k in ("nOuterCorrectors", "nCorrectors", "nNonOrthogonalCorrectors", "momentumPredictor")), "system/fvSolution"])
    relax = foam_block(solution, "equations")
    if relax:
        rows.append(["equation relaxation", ", ".join(f"{k} {v}" for k, v in re.findall(r"^\s*(\w+)\s+([\d.]+);", relax, flags=re.M)), "system/fvSolution"])
    # rotor, tower, nacelle
    for label, key in (("domain", "domain"), ("mesh", "mesh"), ("solver", "solver"), ("MPI ranks", "ranks"), ("blade_dz [m]", "blade_dz"),
                       ("pitch reference", "pitch_reference"), ("nacelle", "nacelle"), ("OpenFOAM", "openfoam_version"), ("model", "model")):
        if key in meta:
            rows.append([label, meta[key], "run.json"])
    if fvt:
        rows.append(["tower model", "present" if re.search(r"tower", fvt, flags=re.I) else "none", "system/fvOptions"])
    for label, key in (("elements per blade", "nElements"), ("hub radius [m]", "hubRadius"), ("tip-speed ratio (S 7 m/s)", "tipSpeedRatio")):
        value = foam_value(fvt, key)
        if value:
            rows.append([label, value, "system/fvOptions"])
    for label, block_name in (("dynamic stall", "dynamicStall"), ("rotational augmentation", "rotationalAugmentation")):
        m = re.search(rf"{block_name}\s*\{{\s*active\s+(\w+);", fvt)
        if m:
            rows.append([label, m.group(1), "system/fvOptions"])
    m = re.search(r"tipCorrection\s*\{\s*active\s+(\w+);\s*model\s+(\w+);", fvt)
    if m:
        rows.append(["tip correction", f"{m.group(2)} ({m.group(1)})", "system/fvOptions"])
    m = re.search(r"nearTipCorrection\s*\{\s*active\s+(\w+);\s*model\s+(\w+);", fvt)
    if m:
        rows.append(["near-tip correction", f"{m.group(2)} ({m.group(1)})", "system/fvOptions"])
    tips, roots = foam_value(fvt, "tipEffects"), foam_value(fvt, "rootEffects")
    if tips and roots:
        rows.append(["Glauert tip / root factor", f"tip {tips}, root {roots}", "system/fvOptions"])
    re_ref, lift_exp = foam_value(fvt, "Re"), foam_value(fvt, "liftReCorrExp")
    if fvt and re_ref:
        lift = "lift not rescaled" if lift_exp is not None and float(lift_exp) == 0.0 else "lift rescaled"
        rows.append(["polar Reynolds-number rescaling", f"drag rescaled from the declared Re {re_ref}; lift Re exponent {lift_exp if lift_exp is not None else '0.23 (default)'} ({lift})",
                     "system/fvOptions (profileData::updateRe)"])
    mesh_factor = foam_value(fvt, "meshFactor")
    if mesh_factor:
        rows.append(["projection width eps", f"2 cbrt(V) meshFactor with meshFactor {mesh_factor} (eps = {2.0 * float(mesh_factor):g} h)",
                     "system/fvOptions (GaussianCoeffs), calcProjectionEpsilon"])
    return rows


SETUP_APPENDIX_ONLY = ("domain", "mesh", "solver", "MPI ranks", "model")   # run-bookkeeping identifiers: appendix only


def table_setup(w: Writer, inp: Inputs, alm: dict) -> None:
    """Numerical set-up: ``table_setup`` (item, value) for the body and ``table_setup_sources`` (with the source file) for the appendix."""
    rows = setup_rows(inp, alm)
    if rows:
        w.table("table_setup", ["item", "value"], [r[:2] for r in rows if r[0] not in SETUP_APPENDIX_ONLY])
        w.table("table_setup_sources", ["item", "value", "source"], rows)


def load_projection(inp: Inputs) -> list[dict]:
    rows = []
    for label, directory, eps_h in PROJECTION_RUNS:
        path = inp.analysis(f"p14/{directory}/turbine_comparison.csv")
        if path is None:
            continue
        err = {r["quantity"]: 100.0 * float(r["delta_frac"]) for r in se.read_csv(path)}
        if "power" in err and "thrust" in err:
            rows.append({"label": label, "eps_h": eps_h, "power": err["power"], "thrust": err["thrust"]})
    return rows


def table_projection(w: Writer, rows: list[dict]) -> None:
    if rows:
        w.table("table_projection_width", ["run (H 7 m/s, rev 4..12)", "eps/h", "dP [%]", "dT [%]"],
                [[r["label"], r["eps_h"], round(r["power"], 2), round(r["thrust"], 2)] for r in rows],
                [[r["label"], r["eps_h"], pct(r["power"], False), pct(r["thrust"], False)] for r in rows])


def fig_projection(w: Writer, rows: list[dict], dpi: int) -> None:
    asm = [r for r in rows if r["label"].startswith("ASM")]
    if not asm:
        return
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.plot([r["eps_h"] for r in asm], [r["power"] for r in asm], "^--", color=COLORS["asm"], mfc="none", label="ASM dP")
    ax.plot([r["eps_h"] for r in asm], [r["thrust"] for r in asm], "v:", color=COLORS["asm"], label="ASM dT")
    for r in rows:
        if r["label"].startswith("ALM"):
            ax.plot([r["eps_h"]], [r["power"]], "s", color=COLORS["alm"], label="ALM dP (meshFactor 1)")
    ax.axhspan(-BAND, BAND, color="0.85", zorder=0)
    ax.set_xscale("log", base=2)
    ax.set_xlabel("projection width eps / cell size h")
    ax.set_ylabel("error vs experiment [%]")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    ax.set_title("Projection-width sensitivity, H 7 m/s (4 revolutions, early definition)")
    w.figure(fig, "fig_projection_width", dpi)


def table_bem(w: Writer, scurve: list[dict], alm: dict, asm: dict) -> None:
    """Code-to-code context: the AeroDyn BEM S curve (different blade inputs) next to the ALM errors, sequence S."""
    rows, small, small_md = [], [], []
    for r in scurve:
        u = int(round(r["wind_speed_m_s"]))
        key = ("S", u)
        row = [u, round(r["power_exp_kw"], 3), round(r["power_kw"], 3), round(100.0 * (r["power_kw"] - r["power_exp_kw"]) / r["power_exp_kw"], 2)]
        for matrix in (alm, asm):
            row.append(round(err_pct(matrix[key]["perf"]["power"]), 2) if key in matrix else None)
        row += [round(r["thrust_exp_n"], 1), round(100.0 * (r["thrust_n"] - r["thrust_exp_n"]) / r["thrust_exp_n"], 2)]
        for matrix in (alm, asm):
            row.append(round(err_pct(matrix[key]["perf"]["thrust"]), 2) if key in matrix else None)
        rows.append(row)
        if key in alm:        # matrix points only; ALM - BEM in percentage points
            small.append([u, row[1], row[2], row[3], row[4], round(row[4] - row[3], 2), row[6], row[7], row[8], round(row[8] - row[7], 2)])
            small_md.append([u, f"{row[1]:.3f}", f"{row[2]:.3f}", pct(row[3], False), pct(row[4], False), pct(small[-1][5], False),
                             f"{row[6]:.0f}", pct(row[7], False), pct(row[8], False), pct(small[-1][9], False)])
    if rows:
        md = [[r[0], f"{r[1]:.3f}", f"{r[2]:.3f}", pct(r[3], False), pct(r[4], False), pct(r[5], False), f"{r[6]:.0f}", pct(r[7], False), pct(r[8], False), pct(r[9], False)] for r in rows]
        w.table("table_bem_context_full", ["U [m/s]", "P exp [kW]", "P BEM [kW]", "dP BEM [%]", "dP ALM [%]", "dP ASM [%]", "T exp [N]", "dT BEM [%]", "dT ALM [%]", "dT ASM [%]"], rows, md)
    if small:
        w.table("table_bem_context", ["U [m/s]", "P exp [kW]", "P BEM [kW]", "dP BEM [%]", "dP ALM [%]", "dP ALM - BEM [pp]",
                                      "T exp [N]", "dT BEM [%]", "dT ALM [%]", "dT ALM - BEM [pp]"], small, small_md)


def table_stall(w: Writer, alm: dict, asm: dict, versions: list[dict]) -> None:
    index = {(r["version"], r["case"]): r for r in versions}
    rows = []
    for key in sorted((k for k in alm if k[1] > MAX_SPEED), key=lambda k: k[1]):
        case = case_name(*key)
        perf = alm[key]["perf"]
        row = [case, *(f"{err_pct(perf[q]):+.1f}" for q, _s, _l in QUANTITIES)]
        row += [f"{err_pct(asm[key]['perf'][q]):+.1f}" if key in asm else None for q, _s, _l in QUANTITIES[:1]]
        span = {round(s["r"], 2): s["dcn"] for s in alm[key]["span"]}
        row += [pct(span.get(st), False) for st in STATIONS]
        v13 = index.get(("v1.3", case))
        row.append(pct(v13["power"], False) if v13 and "power" in v13 else None)
        rows.append(row)
    if rows:
        w.table("table_stall_full", ["case", "dP ALM [%]", "dQ ALM [%]", "dT ALM [%]", "dP ASM [%]"] + [f"dc_n {st:.2f} [%]" for st in STATIONS] + ["dP v1.3 (rev 4..12) [%]"], rows)
        w.table("table_stall", ["case", "dP ALM [%]", "dT ALM [%]"] + [f"dc_n {st:.2f} [%]" for st in STATIONS], [[r[0], r[1], r[3]] + r[5:10] for r in rows])


# ---------------------------------------------------------------- figures

def shade(ax, lo, hi):
    """Flow-regime bands: attached (green), transitional (amber), stalled (red)."""
    ax.axvspan(lo, ATTACHED_MAX + 0.5, color="#e1f0e1", alpha=0.5, lw=0)
    ax.axvspan(ATTACHED_MAX + 0.5, MAX_SPEED + 0.5, color="#fbe9c6", alpha=0.6, lw=0)
    ax.axvspan(MAX_SPEED + 0.5, hi, color="#f4d9d9", alpha=0.5, lw=0)


def fig_performance(w: Writer, alm: dict, asm: dict, scurve: list[dict], dpi: int) -> None:
    """Power and thrust against wind speed (rows 1 and 3) with their errors against the experiment (rows 2 and 4)."""
    fig, axes = plt.subplots(4, 2, figsize=(11, 12.5), sharex="col")
    rows = (("power", "Power [kW]", False), ("power", "dP [%]", True), ("thrust", "Blade thrust [N]", False), ("thrust", "dT [%]", True))
    for col, seq in enumerate(("S", "H")):
        keys = sorted(k for k in alm if k[0] == seq)
        if not keys:
            continue
        speeds = [k[1] for k in keys]
        for row, (q, label, is_error) in enumerate(rows):
            ax = axes[row][col]
            shade(ax, 4.5, 25.5 if seq == "S" else 10.5)
            if is_error:
                ax.axhspan(-BAND, BAND, color="0.85", zorder=0)
                ax.axhline(0, color="black", lw=0.6)
                ax.plot(speeds, [err_pct(alm[k]["perf"][q]) for k in keys], "s-", color=COLORS["alm"], label="ALM")
                ak = [k for k in keys if k in asm]
                ax.plot([k[1] for k in ak], [err_pct(asm[k]["perf"][q]) for k in ak], "^--", color=COLORS["asm"], mfc="none", label="ASM")
            else:
                if seq == "S" and scurve:
                    field, exp_field = ("power_kw", "power_exp_kw") if q == "power" else ("thrust_n", "thrust_exp_n")
                    ax.plot([r["wind_speed_m_s"] for r in scurve], [r[exp_field] for r in scurve], ":", color="black", lw=1, label="experiment, all S speeds")
                    ax.plot([r["wind_speed_m_s"] for r in scurve], [r[field] for r in scurve], "-", color=COLORS["bem"], lw=1.2, label="AeroDyn BEM (different blade inputs, see text)")
                ax.plot(speeds, [alm[k]["perf"][q][1] for k in keys], "o", color="black", ms=7, label="experiment (matrix points)")
                ax.plot(speeds, [alm[k]["perf"][q][0] for k in keys], "s-", color=COLORS["alm"], label="ALM")
                ak = [k for k in keys if k in asm]
                ax.plot([k[1] for k in ak], [asm[k]["perf"][q][0] for k in ak], "^--", color=COLORS["asm"], mfc="none", label="ASM")
            ax.set_ylabel(label)
            ax.grid(alpha=0.3)
            if row == 0:
                ax.set_title(f"Sequence {seq}" + (" (probes removed)" if seq == "S" else " (with probes)"))
            if row == len(rows) - 1:
                ax.set_xlabel("wind speed [m/s]")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, fontsize=8)
    fig.suptitle("NREL Phase VI: ALM and ASM vs experiment (green: attached 5-7 m/s, amber: transitional 8-10 m/s, red: stalled >= 13 m/s; grey band: +-10 %)")
    w.figure(fig, "fig_performance_vs_speed", dpi, rect=(0, 0.045, 1, 0.97))


def fig_spanwise(w: Writer, alm: dict, asm: dict, seq: str, quantity: str, speeds: list[int], name: str, dpi: int) -> None:
    speeds = [u for u in speeds if (seq, u) in alm]
    if not speeds:
        return
    ncols = 3 if len(speeds) > 4 else 2
    nrows = (len(speeds) + ncols - 1) // ncols
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.0 * ncols, 3.2 * nrows), squeeze=False)
    field, exp_field, label = ("cn", "cn_exp", "c_n") if quantity == "cn" else ("ct", "ct_exp", "c_t")
    for ax, u in zip(axes.flat, speeds):
        span = alm[(seq, u)]["span"]
        r = [s["r"] for s in span]
        exp = [s[exp_field] for s in span]
        if quantity == "cn":
            ax.fill_between(r, [0.9 * e for e in exp], [1.1 * e for e in exp], color="0.85", label="exp +-10 %")
        ax.plot(r, exp, "o", color="black", label="experiment")
        ax.plot(r, [s[field] for s in span], "s-", color=COLORS["alm"], label="ALM")
        if (seq, u) in asm:
            a = asm[(seq, u)]["span"]
            ax.plot([s["r"] for s in a], [s[field] for s in a], "^--", color=COLORS["asm"], mfc="none", label="ASM")
        ax.set_title(f"{seq} {u} m/s")
        ax.grid(alpha=0.3)
        ax.set_xlabel("r/R")
        ax.set_ylabel(label)
    for ax in list(axes.flat)[len(speeds):]:
        ax.axis("off")
    axes.flat[0].legend(fontsize=7)
    regime = "stalled" if min(speeds) > MAX_SPEED else "attached and transitional"
    fig.suptitle(f"Sectional {label} along the blade, sequence {seq}, {regime} speeds" + (" (grey band: +-10 % of the measurement)" if quantity == "cn" else ""))
    w.figure(fig, name, dpi)


def fig_heatmap(w: Writer, alm: dict, asm: dict, dpi: int) -> None:
    keys = attached(alm)
    if not keys:
        return
    import numpy as np
    data = np.array([[next((s["dcn"] for s in alm[k]["span"] if abs(s["r"] - st) < 1e-6), np.nan) for st in STATIONS] for k in keys])
    diff = np.array([[next((a["dcn"] for a in asm[k]["span"] if abs(a["r"] - st) < 1e-6), np.nan) - data[i][j] if k in asm else np.nan
                      for j, st in enumerate(STATIONS)] for i, k in enumerate(keys)])
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), gridspec_kw={"width_ratios": [1.2, 1]})
    for ax, mat, title, lim in ((axes[0], data, "ALM c_n error [%]", 50.0), (axes[1], diff, "ASM - ALM [pp]", 1.0)):
        im = ax.imshow(mat, cmap="RdBu_r", vmin=-lim, vmax=lim, aspect="auto")
        ax.set_xticks(range(len(STATIONS)), [f"{s:.2f}" for s in STATIONS])
        ax.set_yticks(range(len(keys)), [case_name(*k) for k in keys])
        ax.set_xlabel("r/R")
        ax.set_title(title)
        for i in range(mat.shape[0]):
            for j in range(mat.shape[1]):
                if not np.isnan(mat[i][j]):
                    bold = "bold" if (ax is axes[0] and abs(mat[i][j]) > BAND) else "normal"
                    ax.text(j, i, f"{mat[i][j]:+.1f}" if ax is axes[0] else f"{mat[i][j]:+.2f}", ha="center", va="center", fontsize=7, fontweight=bold)
        fig.colorbar(im, ax=ax, shrink=0.8)
    fig.suptitle("Spanwise normal-force coefficient: error vs experiment (bold: outside +-10 %)")
    w.figure(fig, "fig_spanwise_cn_error_heatmap", dpi)


def fig_chordwise(w: Writer, inp: Inputs, chord: dict, case: str, dpi: int) -> bool:
    key = parse_case(case)
    entry = chord.get(key)
    if entry is None:
        return False
    rows = se.read_csv(entry["dir"] / "chordwise_comparison.csv")
    if not rows:
        return False
    meta = {round(float(r["station"]), 2): r for r in entry["stations"]}
    fig, axes = plt.subplots(1, 5, figsize=(18, 3.8), sharey=True)
    for ax, st in zip(axes, STATIONS):
        for surface, marker, style in (("upper", "o", "-"), ("lower", "s", "--")):
            sel = [r for r in rows if abs(float(r["station"]) - st) < 1e-6 and r["surface"] == surface]
            sel.sort(key=lambda r: float(r["x_over_c"]))
            x = [float(r["x_over_c"]) for r in sel]
            ax.errorbar(x, [float(r["cp_exp"]) for r in sel], yerr=[float(r["cp_std_exp"]) for r in sel], fmt=marker, ms=3, color="black",
                        mfc="black" if surface == "upper" else "none", lw=0.6, label=f"taps, {surface}")
            ax.plot(x, [float(r["cp_sim_alpha"]) for r in sel], style, color=COLORS["alm"], label=f"reconstruction, {surface}")
        m = meta.get(st, {})
        flag = " (beyond attached)" if flagged(m) else ""
        ax.set_title(f"r/R {st:.2f}, alpha {float(m.get('alpha_sim', 'nan')):.1f} deg{flag}", fontsize=9)
        ax.set_xlabel("x/c")
        ax.grid(alpha=0.3)
    axes[0].invert_yaxis()
    axes[0].set_ylabel("Cp")
    axes[0].legend(fontsize=6)
    fig.suptitle(f"Chordwise Cp, {case} (ALM element alpha and c_n + S809 XFOIL table vs 22 taps; consistency check, not a CFD pressure)")
    w.figure(fig, f"fig_chordwise_{case}", dpi)
    return True


def fig_chordwise_metrics(w: Writer, chord: dict, dpi: int) -> None:
    if not chord:
        return
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharey="row")
    cmap = plt.get_cmap("viridis")
    for col, seq in enumerate(("S", "H")):
        keys = sorted(k for k in chord if k[0] == seq)
        for row, field in enumerate(("rms_upper_alpha", "rms_lower_alpha")):
            ax = axes[row][col]
            for i, st in enumerate(STATIONS):
                xs, ys, ok = [], [], []
                for k in keys:
                    r = next((x for x in chord[k]["stations"] if abs(float(x["station"]) - st) < 1e-6), None)
                    if r and num(r, field) is not None:
                        xs.append(k[1])
                        ys.append(num(r, field))
                        ok.append(not flagged(r))
                color = cmap(i / (len(STATIONS) - 1))
                ax.plot(xs, ys, "-", color=color, lw=0.8)
                ax.scatter(xs, ys, c=[color if o else "none" for o in ok], edgecolors=[color] * len(xs), s=28, label=f"r/R {st:.2f}")
            ax.set_ylabel("RMS dCp " + ("upper" if row == 0 else "lower"))
            ax.set_yscale("log")
            ax.grid(alpha=0.3, which="both")
            if row == 0:
                ax.set_title(f"Sequence {seq}")
            else:
                ax.set_xlabel("wind speed [m/s]")
    axes[0][0].legend(fontsize=7, ncol=2)
    fig.suptitle("Chordwise Cp reconstruction error vs taps (hollow: alpha > 14 deg, outside attached validity)")
    w.figure(fig, "fig_chordwise_rms", dpi)


def fig_deposition(w: Writer, inp: Inputs, dpi: int) -> bool:
    path = inp.analysis("asm-v14-cpshape/H7-cpshape-cp/chordwise_comparison.csv")
    if path is None:
        return False
    rows = se.read_csv(path)
    if not rows or "dcp_sim_deposited" not in rows[0]:
        return False
    fig, axes = plt.subplots(1, 5, figsize=(18, 3.6), sharey=True)
    for ax, st in zip(axes, STATIONS):
        sel = sorted((r for r in rows if abs(float(r["station"]) - st) < 1e-6 and r["surface"] == "upper"), key=lambda r: float(r["x_over_c"]))
        x = [float(r["x_over_c"]) for r in sel]
        ax.plot(x, [float(r["dcp_exp"]) for r in sel], "o", color="black", ms=3, label="taps (Cp lower - Cp upper)")
        ax.step(x, [float(r["dcp_sim_deposited"]) for r in sel], where="post", color=COLORS["asm"], label="ASM deposited shape")
        ax.step(x, [float(r["dcp_sim_uniform"]) for r in sel], where="post", color="0.5", ls="--", label="ASM uniform split")
        ax.set_title(f"r/R {st:.2f}", fontsize=9)
        ax.set_xlabel("x/c")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("dCp")
    axes[0].legend(fontsize=6)
    fig.suptitle("ASM H7 strip loads (5 strips): opt-in deposited chordwise shape vs uniform split vs taps (rev 4..12)")
    w.figure(fig, "fig_asm_deposition_H7", dpi)
    return True


def fig_root_probe(w: Writer, root_alm: dict, root_asm: dict, probe: dict, dpi: int) -> None:
    if root_alm:
        keys = sorted(root_alm, key=lambda k: k[1])
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
        u = [k[1] for k in keys]
        axes[0].plot(u, [root_alm[k]["exp"] for k in keys], "o-", color="black", label="experiment (EAERORFB)")
        axes[0].plot(u, [root_alm[k]["sim"] for k in keys], "s-", color=COLORS["alm"], label="ALM")
        ak = [k for k in keys if k in root_asm]
        axes[0].plot([k[1] for k in ak], [root_asm[k]["sim"] for k in ak], "^--", color=COLORS["asm"], mfc="none", label="ASM")
        axes[0].set_xlabel("wind speed [m/s]")
        axes[0].set_ylabel("root flap moment [N m]")
        axes[0].legend(fontsize=8)
        axes[0].grid(alpha=0.3)
        axes[1].axhspan(-BAND, BAND, color="0.85")
        axes[1].plot(u, [root_alm[k]["pct"] for k in keys], "s-", color=COLORS["alm"], label="ALM")
        axes[1].plot([k[1] for k in ak], [root_asm[k]["pct"] for k in ak], "^--", color=COLORS["asm"], mfc="none", label="ASM")
        axes[1].set_xlabel("wind speed [m/s]")
        axes[1].set_ylabel("error [%] (informational)")
        axes[1].grid(alpha=0.3)
        fig.suptitle("Sequence H root flap bending moment (gauge radius 0.5083 m assumed)")
        w.figure(fig, "fig_root_flap", dpi)
    if probe:
        keys = sorted(probe, key=lambda k: k[1])
        fig, axes = plt.subplots(2, 3, figsize=(12, 6), sharey=True)
        for ax, k in zip(axes.flat, keys):
            r = [x["r"] for x in probe[k]]
            ax.plot(r, [x["exp"] for x in probe[k]], "o-", color="black", label="five-hole probe")
            ax.plot(r, [x["alm"] for x in probe[k]], "s-", color=COLORS["alm"], label="ALM alpha")
            ax.set_title(f"H {k[1]} m/s")
            ax.set_xlabel("r/R")
            ax.set_ylabel("flow angle [deg]")
            ax.grid(alpha=0.3)
        axes.flat[0].legend(fontsize=8)
        fig.suptitle("Probe flow angle vs ALM element alpha (diagnostic only; probe upwash not corrected)")
        w.figure(fig, "fig_probe_angle", dpi)


def fig_versions(w: Writer, versions: list[dict], dpi: int) -> None:
    import numpy as np
    labels = [v for v, _s in VERSION_SOURCES] + ["v1.4 (rev 12..20)"]
    index = {(r["version"], r["case"]): r for r in versions}
    cases = [c for c in ("S5", "S6", "S7", "S8", "H7") if any((l, c) in index for l in labels)]
    if not cases:
        return
    fig, axes = plt.subplots(1, 3, figsize=(15, 4), sharey=False)
    palette = ["#bbbbbb", "#7fb3d5", "#1f77b4", "#0b3d6e"]
    for ax, (key, title) in zip(axes, (("power", "dP [%]"), ("thrust", "dT [%]"), ("cn0.95", "dc_n at r/R 0.95 [%]"))):
        width = 0.2
        for i, label in enumerate(labels):
            ys = [index[(label, c)].get(key, np.nan) if (label, c) in index else np.nan for c in cases]
            ax.bar(np.arange(len(cases)) + (i - 1.5) * width, ys, width, label=label, color=palette[i])
        ax.axhspan(-BAND, BAND, color="0.85", zorder=0)
        ax.axhline(0, color="black", lw=0.6)
        ax.set_xticks(range(len(cases)), cases)
        ax.set_title(title)
        ax.grid(alpha=0.3, axis="y")
    axes[0].legend(fontsize=7)
    fig.suptitle("Model-version evolution (ALM, S and H attached cases; v1.2 S5/S6 window 16..24)")
    w.figure(fig, "fig_version_evolution", dpi)
    stall = [c for c in ("S10", "S13", "S15", "S20", "S25") if ("v1.3", c) in index and ("v1.4 (rev 4..12)", c) in index]
    if stall:
        fig, ax = plt.subplots(figsize=(7, 3.8))
        x = np.arange(len(stall))
        ax.bar(x - 0.2, [index[("v1.3", c)]["power"] for c in stall], 0.4, label="v1.3", color="#7fb3d5")
        ax.bar(x + 0.2, [index[("v1.4 (rev 4..12)", c)]["power"] for c in stall], 0.4, label="v1.4", color="#1f77b4")
        ax.set_xticks(x, stall)
        ax.set_ylabel("dP [%] (rev 4..12)")
        ax.axhspan(-BAND, BAND, color="0.85", zorder=0)
        ax.legend()
        ax.grid(alpha=0.3, axis="y")
        ax.set_title("Stall power error: v1.3 vs v1.4 (F_Cl removes tip lift)")
        w.figure(fig, "fig_version_stall", dpi)


def fig_ablation(w: Writer, rows: list[dict], dpi: int) -> None:
    import numpy as np
    variants = []
    for r in rows:
        if r["variant"] not in variants:
            variants.append(r["variant"])
    cases = [case_name(*c) for c in AB_CASES]
    cases = [c for c in cases if any(r["case"] == c for r in rows)]
    if not cases:
        return
    fig, axes = plt.subplots(1, 2, figsize=(13, 4))
    for ax, (key, title) in zip(axes, (("P", "dP [%]"), ("cn0.95", "dc_n at r/R 0.95 [%]"))):
        width = 0.8 / len(variants)
        for i, v in enumerate(variants):
            ys = []
            for c in cases:
                r = next((x for x in rows if x["case"] == c and x["variant"] == v), None)
                ys.append(np.nan if r is None else (r["P"] if key == "P" else r["cn"][0.95]))
            ax.bar(np.arange(len(cases)) + (i - (len(variants) - 1) / 2) * width, ys, width, label=v)
        ax.axhspan(-BAND, BAND, color="0.85", zorder=0)
        ax.set_xticks(range(len(cases)), cases)
        ax.set_title(title)
        ax.grid(alpha=0.3, axis="y")
    axes[0].legend(fontsize=7)
    fig.suptitle("v1.2 A/B bench (2026-10-22): tip, rotational-augmentation and sampling variants on the v1.2 base")
    w.figure(fig, "fig_ablation_v12", dpi)


# ---------------------------------------------------------------- driver

def source_of(name: str) -> str:
    """Where the numbers of a generated table or figure come from (paths relative to the data/analysis/experiment roots)."""
    alm, asm = f"runs/{ALM_DIR}", f"runs/{ASM_DIR}"
    both = f"{alm}/phasevi-*/{{turbine,spanwise}}_comparison.csv; {asm} (same files)"
    if name.startswith("table_setup") or name == "table_stations":
        return "production case (S, 7 m/s) system/ and 0/ files, run.json, mesh-coarse/log.checkMesh"
    table = {
        "table_experiment_conditions": "experiment archive sequence_{S,H}_performance.csv",
        "table_sequence_spread": "experiment archive sequence_{S,H}_performance.csv",
        "table_windows": f"runs/{OLD_DIR} (rev 4..12) and {alm} (rev 12..20)",
        "table_bem_context": "analysis/aerodyn-verification/s_curve.csv; " + both, "table_bem_context_full": "analysis/aerodyn-verification/s_curve.csv; " + both,
        "table_projection_width": "analysis/p14/*/turbine_comparison.csv", "fig_projection_width": "analysis/p14/*/turbine_comparison.csv",
        "table_asm_deposition": "analysis/asm-v14-cpshape/", "fig_asm_deposition_H7": "analysis/asm-v14-cpshape/H7-cpshape-cp/chordwise_comparison.csv",
        "table_ablation_v12": f"runs/{AB_DIR}/summary.txt", "fig_ablation_v12": f"runs/{AB_DIR}/summary.txt",
        "table_root_flap": f"{alm}/root-H*/root_moment_comparison.csv", "fig_root_flap": f"{alm}/root-H*/root_moment_comparison.csv",
        "table_probe": f"{alm}/probe-H*.md", "fig_probe_angle": f"{alm}/probe-H*.md",
        "table_chordwise_asm_vs_alm": f"{asm}/chordwise-*/station_metrics.csv",
    }
    if name in table:
        return table[name]
    if name.startswith(("table_chordwise", "table_alpha", "fig_chordwise")):
        return f"{alm}/chordwise-*/{{station_metrics,chordwise_comparison}}.csv"
    if name.startswith(("table_versions", "fig_version")):
        return f"version sources: runs/{AB_DIR}, runs/t16t17-20261111, runs/v13-matrix-compare, runs/{OLD_DIR}, {alm}"
    if name == "table_provenance":
        return "this run"
    return both


def table_provenance(w: Writer) -> None:
    rows = [[name, f"figures/phasevi/{name}.csv", source_of(name)] for name in sorted(w.table_names)]
    rows += [[name, f"figures/phasevi/{name}.png", source_of(name)] for name in sorted(w.figures)]
    w.table("table_provenance", ["table or figure", "file", "source"], rows)


def write_manifest(w: Writer, inp: Inputs, args, extras: dict) -> None:
    lines = ["# Report manifest", "",
             f"data root: `{args.data_root}`  ", f"analysis root: `{inp.analysis_root}`  ", f"experiment root: `{inp.experiment_root}`", "", "## Datasets read", "",
             "| dataset | items |", "|---|---|"]
    lines += [f"| `{k}` | {v} |" for k, v in sorted(inp.used.items())]
    lines += ["", "## Datasets missing (figure/table skipped, nothing invented)", ""]
    lines += [f"- `{m}`" for m in sorted(inp.missing)] or ["- none"]
    lines += ["", "## Generated", ""]
    lines += [f"- `{name}`" for name in sorted(w.written)]
    lines += ["", "## Figures", ""] + [f"- `{name}`: {w.titles[name]}" for name in sorted(w.titles)]
    if extras.get("crosscheck"):
        lines += ["", "## Cross-check", "", extras["crosscheck"]]
    (w.out / "manifest.md").write_text("\n".join(lines) + "\n")


def update_section(path: Path, tables: dict[str, str]) -> list[str]:
    text = path.read_text()
    missing = []

    def repl(m):
        name = m.group(1)
        if name not in tables:
            missing.append(name)
            return m.group(0)
        return f"<!-- BEGIN table:{name} -->\n{tables[name]}<!-- END table:{name} -->"

    new = re.sub(r"<!-- BEGIN table:([\w.]+) -->.*?<!-- END table:\1 -->", repl, text, flags=re.S)
    path.write_text(new)
    return missing


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-root", required=True, type=Path, help="untracked phaseVI/runs directory (read only)")
    parser.add_argument("--out", required=True, type=Path, help="output directory for figures and tables")
    parser.add_argument("--analysis-root", type=Path, default=Path(__file__).resolve().parents[1] / "analysis",
                        help="tracked analysis directory (AeroDyn S curve, ASM chordwise deposition)")
    parser.add_argument("--experiment-root", type=Path, default=None,
                        help="UAE Phase VI archive tables (default: ../data/experiment/uae6-archive of the analysis root)")
    parser.add_argument("--chordwise-cases", default=DEFAULT_CHORDWISE, help=f"cases with a chordwise Cp figure (default {DEFAULT_CHORDWISE})")
    parser.add_argument("--update-section", type=Path, action="append", default=[],
                        help="Markdown file whose table:NAME blocks are refreshed in place (repeat for the appendix)")
    parser.add_argument("--dpi", type=int, default=140)
    parser.add_argument("--tables-only", action="store_true", help="write the tables and the manifest, skip every figure")
    parser.add_argument("--strict", action="store_true", help="exit 1 when a dataset is missing")
    args = parser.parse_args(argv)

    if not args.data_root.is_dir():
        print(f"{args.data_root}: data root not found", file=sys.stderr)
        return 2
    inp = Inputs(args.data_root, args.analysis_root, args.experiment_root)
    alm = load_matrix(inp, ALM_DIR, "alm")
    if not alm:
        print(f"{args.data_root / ALM_DIR}: no S/H comparison found", file=sys.stderr)
        return 2
    asm = load_matrix(inp, ASM_DIR, "asm")
    chord = load_chordwise(inp, ALM_DIR)
    chord_asm = load_chordwise(inp, ASM_DIR)
    root_alm, root_asm = load_root_flap(inp, ALM_DIR), load_root_flap(inp, ASM_DIR)
    probe = load_probe(inp, ALM_DIR)
    versions = load_versions(inp, alm)
    ab_path = inp.data(f"{AB_DIR}/summary.txt")
    ablation = [r for r in (parse_variant_summary(ab_path) if ab_path else []) if (r["case"][0], int(r["case"][1:])) in AB_CASES]
    scurve = load_scurve(inp)

    args.out.mkdir(parents=True, exist_ok=True)
    w = Writer(args.out)

    table_setup(w, inp, alm)
    table_stations(w, inp)
    table_experiment(w, inp, {seq: {k[1] for k in alm if k[0] == seq} for seq in ("S", "H")})
    table_turbine(w, alm, asm)
    table_error_stats(w, alm, asm)
    check = table_totals(w, alm, asm, args.data_root / ALM_DIR)
    table_spanwise(w, alm, asm)
    if chord:
        chordwise_tables(w, chord)
        table_chordwise_asm(w, chord, chord_asm)
        table_alpha(w, chord)
    table_validity(w, alm, asm, chord)
    if root_alm:
        table_root_flap(w, root_alm, root_asm)
    if probe:
        table_probe(w, probe)
    table_windows(w, inp, alm)
    if versions:
        table_versions(w, versions)
    if ablation:
        table_ablation(w, ablation)
    table_deposition(w, inp)
    table_bem(w, scurve, alm, asm)
    projection = load_projection(inp)
    table_projection(w, projection)
    table_stall(w, alm, asm, versions)

    if not args.tables_only:
        fig_performance(w, alm, asm, scurve, args.dpi)
        fig_spanwise(w, alm, asm, "S", "cn", [5, 6, 7, 8, 9, 10], "fig_spanwise_cn_S", args.dpi)
        fig_spanwise(w, alm, asm, "H", "cn", [5, 6, 7, 8, 9, 10], "fig_spanwise_cn_H", args.dpi)
        fig_spanwise(w, alm, asm, "S", "ct", [5, 6, 7, 8, 9, 10], "fig_spanwise_ct_S", args.dpi)
        fig_spanwise(w, alm, asm, "H", "ct", [5, 6, 7, 8, 9, 10], "fig_spanwise_ct_H", args.dpi)
        fig_spanwise(w, alm, asm, "S", "cn", [13, 15, 20, 25], "fig_spanwise_cn_S_stall", args.dpi)
        fig_heatmap(w, alm, asm, args.dpi)
        for case in [c for c in args.chordwise_cases.split(",") if c]:
            if not fig_chordwise(w, inp, chord, case, args.dpi):
                inp.missing.append(f"data-root/{ALM_DIR}/chordwise-{case}")
        fig_chordwise_metrics(w, chord, args.dpi)
        fig_deposition(w, inp, args.dpi)
        fig_root_probe(w, root_alm, root_asm, probe, args.dpi)
        fig_versions(w, versions, args.dpi)
        fig_ablation(w, ablation, args.dpi)
        fig_projection(w, projection, args.dpi)

    crosscheck = None
    if check["reported"]:
        crosscheck = ("recomputed counts " + ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in check["mine"].items())
                      + "; summarizeExtension.py " + ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in check["reported"].items())
                      + (" (match)" if check["mine"] == check["reported"] else " (MISMATCH)"))
    table_provenance(w)
    write_manifest(w, inp, args, {"crosscheck": crosscheck})
    for m in sorted(inp.missing):
        print(f"warning: missing dataset {m}", file=sys.stderr)
    status = 0
    for target in args.update_section:
        absent = update_section(target, w.tables)
        for name in absent:
            print(f"error: no table named {name!r} for {target}", file=sys.stderr)
        status = 1 if absent else status
    if args.strict and inp.missing:
        status = 1
    print(f"wrote {len(w.figures)} figures and {len(w.tables)} tables to {args.out}")
    return status


if __name__ == "__main__":
    sys.exit(main())
