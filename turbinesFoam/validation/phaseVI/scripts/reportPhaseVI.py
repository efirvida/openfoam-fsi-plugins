#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Figures and tables of the Phase VI validation report section.

Builds every figure (PNG) and table (Markdown + CSV) used by
``docs/validation-report/02-phasevi-validation.md`` from the retained run
outputs, never from field data (the processor directories of most runs were
removed by the 2026-11-17 disk cleanup; the ``postProcessing`` histories of the
production runs are kept).  Nothing is recomputed against the experiment here: the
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

Analyses added by the validation-report review (T20b):

* P1 experimental uncertainty: the raw 30-s records of the UAE6 archive (``--archive-root``, ``parquet/`` and
  ``manifest.csv``), through ``quantifyUncertainty.py`` (repeatability, BEM or U^3/U^2 blockage bound with
  ``--openfast-env``, averaging-window term from P2); error bars on Fig. 2.1; the S - H difference as a second proxy;
* P2 per-revolution history and averaging-window sensitivity of the production runs: the ``postProcessing/turbines``
  histories of the runs named by ``run_dir`` in each ``metrics.json`` (resolved under ``--data-root``), read with
  ``validation/tools/window_response.py`` and ``rev_history.py`` (``--tools-dir``);
* P3 c_n error against the element angle of attack (``postProcessing/actuatorLineElements`` of the ALM runs);
* P4 like-for-like decomposition of the BEM / ALM gap (``analysis/aerodyn-verification/s_curve.csv`` and the version runs);
* P6 version evolution split by sequence and regime (from the version runs, ``table_versions_long``);
* ``summary.json`` with every scalar the text and a later overview generator quote; ``<!-- BEGIN value:PATH|FMT -->x<!--
  END value:PATH|FMT -->`` blocks of the ``--update-section`` files are refreshed from it (``/``-separated path, FMT a
  Python format spec; an unknown path is an error).

A production run whose directory, history or element output is absent from the data root is recorded in ``manifest.md``
and skipped; with no ``--archive-root`` the P1 tables are not written.

``--analysis-root`` (default: ``../analysis`` of this script, tracked in the
repository) supplies the AeroDyn BEM S curve (``aerodyn-verification``), the
ASM chordwise-pressure deposition experiment (``asm-v14-cpshape``) and the early
projection-width study (``p14``).  ``--experiment-root`` (default
``../data/experiment/uae6-archive``) supplies the measured operating conditions.

A dataset that is missing is recorded in ``manifest.md`` (and warned on stderr);
its figure/table is skipped, never invented.  Exit codes: 0 ok, 1 with
``--strict`` when something was missing or a ``--update-section`` marker has no
table, 2 when ``--data-root`` or the ALM production directory is absent.

``--update-section FILE`` (repeatable: the body section, its appendix and their translations) replaces,
in place, every block delimited by ``<!-- BEGIN table:NAME -->`` and
``<!-- END table:NAME -->`` by the generated ``NAME.md`` table (idempotent).

Reduced tables (``table_turbine_level``, ``table_totals``, ``table_error_stats`` (attached and transitional
only), ``table_bem_context``, ``table_setup`` (``BODY_SETUP_ITEMS``), ``table_versions_summary``,
``table_experiment_limits``) are the ones quoted in the body of the report; the ``*_full`` variants, the
per-source ``table_setup_sources``, ``table_stall_full``, ``table_spanwise_cn``, ``table_windows``,
``table_uncertainty*``, ``table_bem_decomposition``, ``table_versions_split`` and ``table_provenance`` belong
to the appendix.  ``summary.json`` also holds the per-case errors (``cases/<case>/...``), the per-regime
``c_n`` statistics (``cn_stats/...``) and the scalars behind every number the prose quotes.  Flow regimes are labelled
attached (5-7 m/s), transitional (8-10 m/s) and stalled (>= 13 m/s) everywhere.
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
import os
import re
import statistics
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
            drift, spread, window, run = False, None, None, None
            metrics = path / "metrics.json"
            if metrics.is_file():
                data = json.loads(metrics.read_text())
                run = (data.get("models", {}).get(model, {}).get("run_dir") or "") or None
                run = Path(run).name if run else None        # the recorded path is absolute; the data root decides where it is read
                drift_data = data.get("models", {}).get(model, {}).get("drift", {})
                drift = bool(drift_data.get("flag"))
                spread = (drift_data.get("cp") or {}).get("variation")
                w = data.get("window", {})
                if "discard_revolutions" in w and "end_revolutions" in w:
                    window = (w["discard_revolutions"], w["end_revolutions"])
            cases[(seq, speed)] = {
                "directory": path.name, "perf": perf, "drift": drift, "spread": spread, "window": window, "run": run,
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


def chordwise_tables(w: Writer, chord: dict) -> dict:
    """Per-case, pooled and per-station chordwise tables; returns the pooled statistics for ``summary.json``."""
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
    pooled, pooled_values = [], {}
    for which, title in (("all", "all stations"), ("valid", "stations inside the attached validity")):
        def avg(key):
            vals = [d[which][key] for d in plain if d[which][key] is not None]
            return sum(vals) / len(vals) if vals else None
        pooled.append([title, len(plain), sum(d[which]["n"] for d in plain), flt(avg("up")), flt(avg("lo")), flt(avg("xcp")), flt(avg("cpmin"))])
        pooled_values[which] = {"runs": len(plain), "stations": sum(d[which]["n"] for d in plain), "rms_up": avg("up"), "rms_lo": avg("lo"),
                                "xcp": avg("xcp"), "cpmin": avg("cpmin")}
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
    return pooled_values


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


def table_validity(w: Writer, alm: dict, asm: dict, chord: dict, alpha_points: list[dict] | None = None) -> list[dict]:
    """Regime table; the element alpha of the S cases comes from the chordwise output and, where that is absent, from the element histories (P3)."""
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
        alpha = [a for a in alpha if a is not None] or [p["alpha"] for p in alpha_points or [] if p["seq"] == "S" and p["speed"] == u]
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


def window_pairs(inp: Inputs, alm: dict) -> list[dict]:
    """The v1.4 cases of the earlier matrix (revolutions 4..12) paired with the production matrix (12..20); errors in percent."""
    base = inp.data(OLD_DIR)
    pairs = []
    if base is None:
        return pairs
    for seq, speed, r20, path in se.discover(base):
        if r20 or seq not in ("S", "H") or (seq, speed) not in alm:
            continue
        old = se.turbine_row(path, base, seq, speed, False)
        new = alm[(seq, speed)]["perf"]
        if "power" not in old:
            continue
        pairs.append({"case": case_name(seq, speed), "old_dp": old["power"][0], "old_dt": old["thrust"][0], "old_drift": bool(old["drift"]),
                      "new_dp": err_pct(new["power"]), "new_dt": err_pct(new["thrust"]), "new_drift": bool(alm[(seq, speed)]["drift"])})
    return pairs


def table_windows(w: Writer, pairs: list[dict]) -> None:
    rows = []
    for p in pairs:
        rows.append([p["case"], "4..12", pct(p["old_dp"], False), pct(p["old_dt"], False), "yes" if p["old_drift"] else "no",
                     "12..20", pct(p["new_dp"], False), pct(p["new_dt"], False), "yes" if p["new_drift"] else "no"])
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
    for label in labels:
        if not any(r["version"] == label for r in versions):
            continue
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


def table_stations(w: Writer, inp: Inputs) -> list[dict]:
    """Chord and twist of the elements at the five measurement stations, and chord over cell size; returns the station values."""
    case = inp.data(SETUP_CASE)
    if case is None or not (case / "system" / "fvOptions").is_file():
        return []
    text = (case / "system" / "fvOptions").read_text()
    radius = foam_value(text, "rotorRadius")
    m = re.search(r"blade1\s*\{.*?elementData\s*\((.*?)\n\s*\);", text, flags=re.S)
    if not radius or not m:
        return []
    pts = [tuple(float(x) for x in g.split()) for g in re.findall(r"\(([^()]+)\)", m.group(1))]
    pts = [p for p in pts if len(p) >= 6]
    if len(pts) < 2:
        return []
    cell = 2.0 * float(radius) / 32.0  # coarse level: D/32
    mesh_factor = foam_value(text, "meshFactor")
    eps = 2.0 * cell * float(mesh_factor) if mesh_factor else None  # calcProjectionEpsilon: 2 cbrt(V) meshFactor
    rows, values = [], []
    for st in STATIONS:
        r = st * float(radius)
        for a, b in zip(pts, pts[1:]):
            if a[1] <= r <= b[1]:
                f = (r - a[1]) / (b[1] - a[1])
                chord = a[3] + f * (b[3] - a[3])
                twist = a[5] + f * (b[5] - a[5])
                rows.append([f"{st:.2f}", f"{r:.3f}", f"{chord:.3f}", f"{twist:.2f}", f"{chord / cell:.2f}",
                             None if eps is None else f"{eps:.3f}", None if eps is None else f"{eps / chord:.2f}", f"{chord / 5 / cell:.2f}"])
                values.append({"station": st, "chord": chord, "cell": cell, "eps": eps, "chord_cells": chord / cell,
                               "eps_over_c": None if eps is None else eps / chord, "strip_over_h": chord / 5 / cell})
                break
    if rows:
        w.table("table_stations", ["r/R", "r [m]", "chord [m]", "element twist [deg]", "chord / cell size h (h = D/32 = %.4f m)" % cell,
                                   "projection width eps [m]", "eps / c", "ASM strip width c/5 over h"], rows)
    return values


RANGES = (("5-7 m/s (attached)", 5, 7), ("8-10 m/s (transitional)", 8, 10), ("5-10 m/s", 5, 10), ("13-25 m/s (stalled)", 13, 25))
BODY_RANGES = ("5-7 m/s (attached)", "8-10 m/s (transitional)")      # the stalled rows are in the full table (appendix)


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


def table_experiment(w: Writer, inp: Inputs, speeds: dict[str, set]) -> list[list]:
    """Operating conditions and measured turbine loads of the simulated points (archive tables); returns their rows."""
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
    return rows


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


BODY_SETUP_ITEMS = ("background mesh cells (coarse, D/32)", "domain extent [D]", "time step deltaT [s]", "steps per revolution",
                    "blade-tip travel per step [m]", "end time [s] / revolutions", "averaging window [revolutions]", "turbulence model",
                    "inlet turbulence intensity [%] (derived)", "inlet turbulence length scale [m] (derived)", "tunnel walls and ground",
                    "elements per blade")       # the rest (schemes, solvers, boundary types, run bookkeeping) is in table_setup_sources (appendix)


def table_setup(w: Writer, inp: Inputs, alm: dict) -> None:
    """Numerical set-up: ``table_setup`` (item, value) for the body and ``table_setup_sources`` (with the source file) for the appendix."""
    rows = setup_rows(inp, alm)
    if rows:
        w.table("table_setup", ["item", "value"], [r[:2] for r in rows if r[0] in BODY_SETUP_ITEMS])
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


# ---------------------------------------------------------------- figures

def shade(ax, lo, hi):
    """Flow-regime bands: attached (green), transitional (amber), stalled (red)."""
    ax.axvspan(lo, ATTACHED_MAX + 0.5, color="#e1f0e1", alpha=0.5, lw=0)
    ax.axvspan(ATTACHED_MAX + 0.5, MAX_SPEED + 0.5, color="#fbe9c6", alpha=0.6, lw=0)
    ax.axvspan(MAX_SPEED + 0.5, hi, color="#f4d9d9", alpha=0.5, lw=0)


def fig_performance(w: Writer, alm: dict, asm: dict, scurve: list[dict], dpi: int, unc: dict | None = None) -> None:
    """Power and thrust against wind speed (rows 1 and 3) with their errors against the experiment (rows 2 and 4).

    ``unc`` (P1) adds error bars: the experiment repeatability (k = 1) on the measured points, and on the ALM errors
    the root-sum-square of repeatability and averaging-window terms plus the one-sided blockage bound.
    """
    unc = unc or {}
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
                first_error, first_blockage = True, True            # label each bar kind once, on its first drawn bar
                for k in keys:
                    e = unc.get(k)
                    if not e:
                        continue
                    terms = [t for t in (e["rep"][q], e["win"][q]) if t is not None]
                    ax.errorbar(k[1], err_pct(alm[k]["perf"][q]), yerr=math.sqrt(sum(t * t for t in terms)), fmt="none", ecolor=COLORS["alm"], elinewidth=1, capsize=2.5, alpha=0.8,
                                label="ALM error: repeatability and averaging window (k = 1)" if first_error else None)
                    first_error = False
                    if e["blk"][q] is not None:
                        ax.errorbar(k[1] + 0.15, err_pct(alm[k]["perf"][q]), yerr=[[0.0], [e["blk"][q]]], fmt="none", ecolor="0.4", elinewidth=1, capsize=2.5,
                                    label="blockage bound (one-sided)" if first_blockage else None)
                        first_blockage = False
                ak = [k for k in keys if k in asm]
                ax.plot([k[1] for k in ak], [err_pct(asm[k]["perf"][q]) for k in ak], "^--", color=COLORS["asm"], mfc="none", label="ASM")
            else:
                if seq == "S" and scurve:
                    field, exp_field = ("power_kw", "power_exp_kw") if q == "power" else ("thrust_n", "thrust_exp_n")
                    ax.plot([r["wind_speed_m_s"] for r in scurve], [r[exp_field] for r in scurve], ":", color="black", lw=1, label="experiment, all S speeds")
                    ax.plot([r["wind_speed_m_s"] for r in scurve], [r[field] for r in scurve], "-", color=COLORS["bem"], lw=1.2, label="AeroDyn BEM (different blade inputs, see text)")
                ax.plot(speeds, [alm[k]["perf"][q][1] for k in keys], "o", color="black", ms=7, label="experiment (matrix points)")
                bars = [(k[1], alm[k]["perf"][q][1], unc[k]["rep"][q] * abs(alm[k]["perf"][q][1]) / 100.0) for k in keys if k in unc]
                if bars:
                    ax.errorbar([b[0] for b in bars], [b[1] for b in bars], yerr=[b[2] for b in bars], fmt="none", ecolor="black", elinewidth=1, capsize=2.5,
                                label="experiment repeatability (k = 1, raw 30-s records)")
                ax.plot(speeds, [alm[k]["perf"][q][0] for k in keys], "s-", color=COLORS["alm"], label="ALM")
                ak = [k for k in keys if k in asm]
                ax.plot([k[1] for k in ak], [asm[k]["perf"][q][0] for k in ak], "^--", color=COLORS["asm"], mfc="none", label="ASM")
            ax.set_ylabel(label)
            ax.grid(alpha=0.3)
            if row == 0:
                ax.set_title(f"Sequence {seq}" + (" (probes removed)" if seq == "S" else " (with probes)"))
            if row == len(rows) - 1:
                ax.set_xlabel("wind speed [m/s]")
    handles, labels = [], []
    for ax in (axes[0][0], axes[1][0]):
        for handle, label in zip(*ax.get_legend_handles_labels()):
            if label not in labels and not label.startswith("_"):
                handles.append(handle)
                labels.append(label)
    fig.legend(handles, labels, loc="lower center", ncol=3, fontsize=8)
    fig.suptitle("NREL Phase VI: ALM and ASM against the experiment (green: attached, amber: transitional, red: stalled; grey band: +-10 %)")
    w.figure(fig, "fig_performance_vs_speed", dpi, rect=(0, 0.06 if unc else 0.045, 1, 0.97))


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


# ---------------------------------------------------------------- analyses P1-P4 and P6 (inputs and computation)

PRODUCTION_WINDOW = (12, 20)              # discard and end revolutions of the production matrix
WINDOW_OFFSETS_EARLIER = (-4, -2)         # windows that start earlier / later than the production discard
WINDOW_OFFSETS_LATER = (2, 4)
LEGACY_WINDOW = (4, 12)                   # the window of the earlier matrix (Table 2.6), read from the same histories
SETTLED_RANGE = 1.0                       # percent, the drift criterion of comparePhaseVI.py (max - min)/mean
ALPHA_BINS = ((0, 6), (6, 8), (8, 10), (10, 14), (14, 20), (20, None))
VERSION_LABELS = ("v1.2", "v1.3", "v1.4 (rev 4..12)", "v1.4 (rev 12..20)")
VERSION_GROUPS = (("S, 5-10 m/s", "S", 0, MAX_SPEED), ("S, 13-25 m/s", "S", MAX_SPEED + 1, 10 ** 6), ("H, 5-10 m/s", "H", 0, MAX_SPEED))
REGIMES = ("attached", "transitional", "stalled")


def load_tool(inp: Inputs, tools_dir: Path, name: str):
    """Import ``validation/tools/<name>.py`` by file (read-only use of the shared analysis tools)."""
    path = inp._mark(f"tools-dir/{name}.py", tools_dir / f"{name}.py")
    if path is None:
        return None
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, module)
    spec.loader.exec_module(module)
    return module


def label_window(discard: int, end: int) -> str:
    return f"{discard}..{end}"


def mean_of(values) -> float:
    return sum(values) / len(values)


def sd_of(values) -> float:
    m = mean_of(values)
    return math.sqrt(sum((v - m) ** 2 for v in values) / (len(values) - 1))


def revolution_series(wr, run: Path) -> list[dict]:
    """Per-revolution means of the turbine coefficients (``window_response`` window means of 360 degrees).

    ``cp`` is the power coefficient and ``cd`` the thrust coefficient of ``turbine.csv``. A revolution
    holding fewer than ``rev_history.PARTIAL_FRACTION`` of the median row count is a stub (the run stopped
    inside it) and is flagged ``partial``: it never enters a window, a range or a drift.
    """
    rows = wr.read_rows(run)
    if not rows:
        raise ValueError(f"{run}: the histories hold no rows")
    means = wr.window_means(rows, 360.0, 0.0, max(r["angle_deg"] for r in rows) + 1.0)
    counts: dict[int, int] = {}
    for r in rows:
        index = int(r["angle_deg"] // 360.0)
        counts[index] = counts.get(index, 0) + 1
    median = statistics.median(counts.values())
    return [{"rev": index + 1, "rows": counts[index], "cp": means[index]["cp"], "cd": means[index]["cd"],
             "partial": counts[index] < wr.rev_history.PARTIAL_FRACTION * median} for index in sorted(means)]


def window_mean(series: list[dict], discard: int, end: int, key: str) -> float | None:
    """Mean of the per-revolution values of revolutions discard+1..end, ``None`` unless all of them exist."""
    values = {s["rev"]: s[key] for s in series if not s["partial"] and discard < s["rev"] <= end}
    if len(values) != end - discard:
        return None
    return mean_of(list(values.values()))


def history_of(wr, model: str, key: tuple, entry: dict, run: Path) -> dict | None:
    """Per-revolution scatter, last-revolution drift and window sensitivity of one production run."""
    series = revolution_series(wr, run)
    discard, end = entry.get("window") or PRODUCTION_WINDOW
    complete = [s for s in series if not s["partial"]]
    inside = [s for s in complete if discard < s["rev"] <= end]
    if len(inside) != end - discard:
        return None
    cp_ref, cd_ref = window_mean(series, discard, end, "cp"), window_mean(series, discard, end, "cd")
    cps, cds = [s["cp"] for s in inside], [s["cd"] for s in inside]
    out = {"model": model.upper(), "key": key, "case": case_name(*key), "regime": regime_of(key[1]), "revolutions": len(complete),
           "window": label_window(discard, end), "series": complete, "cp_ref": cp_ref,
           "range_cp": 100.0 * (max(cps) - min(cps)) / cp_ref, "sd_cp": 100.0 * sd_of(cps) / cp_ref,
           "range_cd": 100.0 * (max(cds) - min(cds)) / cd_ref,
           "drift": 100.0 * (complete[-1]["cp"] - complete[-2]["cp"]) / complete[-2]["cp"] if len(complete) > 1 else None,
           "dp": {}, "dt": {}}
    for offset in WINDOW_OFFSETS_EARLIER + WINDOW_OFFSETS_LATER:
        label = label_window(discard + offset, end)
        cp, cd = window_mean(series, discard + offset, end, "cp"), window_mean(series, discard + offset, end, "cd")
        out["dp"][label] = None if cp is None else 100.0 * (cp - cp_ref) / cp_ref
        out["dt"][label] = None if cd is None else 100.0 * (cd - cd_ref) / cd_ref
    legacy = label_window(*LEGACY_WINDOW)
    cp, cd = window_mean(series, *LEGACY_WINDOW, "cp"), window_mean(series, *LEGACY_WINDOW, "cd")
    out["dp"][legacy] = None if cp is None else 100.0 * (cp - cp_ref) / cp_ref
    out["dt"][legacy] = None if cd is None else 100.0 * (cd - cd_ref) / cd_ref
    out["win_legacy_p"] = None if cp is None else abs(out["dp"][legacy])
    out["win_legacy_t"] = None if cd is None else abs(out["dt"][legacy])
    for tag, offsets in (("earlier", WINDOW_OFFSETS_EARLIER), ("later", WINDOW_OFFSETS_LATER)):
        labels = [label_window(discard + o, end) for o in offsets]
        for q, store in (("p", out["dp"]), ("t", out["dt"])):
            vals = [abs(store[l]) for l in labels if store[l] is not None]
            out[f"win_{tag}_{q}"] = max(vals) if vals else None
    return out


def load_histories(inp: Inputs, wr, matrices: dict) -> list[dict]:
    """History analysis of every production run whose directory is in the data root; the rest is reported missing."""
    results = []
    for model, matrix in matrices.items():
        for key in sorted(matrix, key=lambda k: (k[0] != "S", k[1])):
            entry = matrix[key]
            name = entry.get("run")
            if not name:
                inp.missing.append(f"data-root/{entry['directory']}/metrics.json (no run_dir)")
                continue
            run = inp.data(name)
            if run is None:
                continue
            try:
                result = history_of(wr, model, key, entry, run)
            except (OSError, ValueError, KeyError) as exc:
                print(f"warning: {name}: {exc}", file=sys.stderr)
                inp.missing.append(f"data-root/{name}/postProcessing/turbines")
                continue
            if result is None:
                inp.missing.append(f"data-root/{name}/postProcessing/turbines (revolutions of the production window)")
                continue
            results.append(result)
    return results


def first_root_dist(path: Path) -> float:
    with path.open(newline="", encoding="utf-8") as handle:
        return float(next(csv.DictReader(handle))["root_dist"])


def station_alpha(cpv, wr, run: Path, window: tuple[int, int], radius: float) -> dict | None:
    """Window mean of ``alpha_deg`` interpolated to the five stations, from the two elements that bracket each."""
    element_dir = run / cpv.ELEMENT_DIR
    if not element_dir.is_dir():
        return None
    history = wr.rev_history.read_history(wr.rev_history.history_files(run))
    discard, end = window
    times = [r["time"] for r in history if discard * 360.0 <= r["angle_deg"] <= end * 360.0]
    if not times:
        return None
    start, stop = min(times), max(times)
    placed = sorted((cpv.r_over_r_from_root_dist(first_root_dist(p), radius), p) for p in element_dir.glob("*.csv"))
    if not placed:
        return None
    needed = set()
    for st in STATIONS:
        below = [p for r, p in placed if r <= st]
        above = [p for r, p in placed if r >= st]
        needed.update(below[-1:] + above[:1])
    profile = []
    for r_over_r, path in placed:
        if path not in needed:
            continue
        window_rows = [row for row in cpv.read_rows_resumed(path) if start <= float(row["time"]) <= stop]
        if not window_rows:
            return None
        profile.append((r_over_r, mean_of([float(row["alpha_deg"]) for row in window_rows])))
    return {st: round(cpv.interpolate(profile, st)[0], 6) for st in STATIONS}


def load_alpha_points(inp: Inputs, wr, alm: dict) -> list[dict]:
    """``(case, station)`` rows pairing the c_n error of the ALM matrix with the element alpha of the same window."""
    try:
        import comparePhaseVI as cpv
    except ImportError as exc:        # pragma: no cover - the module sits next to this script
        print(f"warning: comparePhaseVI unavailable: {exc}", file=sys.stderr)
        inp.missing.append("python-modules/comparePhaseVI")
        return []
    radius = float(cpv.load_config(cpv.DEFAULT_CONFIG)["turbine"]["radius"])
    points = []
    for key in sorted(alm, key=lambda k: (k[0] != "S", k[1])):
        entry = alm[key]
        name = entry.get("run")
        run = inp.data(name) if name else None
        if run is None:
            continue
        try:
            alphas = station_alpha(cpv, wr, run, entry.get("window") or PRODUCTION_WINDOW, radius)
        except (OSError, ValueError, KeyError) as exc:
            print(f"warning: {name}: element histories: {exc}", file=sys.stderr)
            alphas = None
        if alphas is None:
            inp.missing.append(f"data-root/{name}/postProcessing/actuatorLineElements")
            continue
        span = {round(s["r"], 2): s["dcn"] for s in entry["span"]}
        for st in STATIONS:
            if round(st, 2) in span:
                points.append({"case": case_name(*key), "seq": key[0], "speed": key[1], "regime": regime_of(key[1]),
                               "station": st, "alpha": alphas[st], "dcn": span[round(st, 2)]})
    return points


def alpha_threshold(pairs: list[tuple[float, float]]) -> dict:
    """Where one station leaves the +-10 % band as alpha grows.

    The points are ordered by alpha (ties by |error|). ``within_up_to`` is the alpha of the last point before the
    first one outside the band, ``first_out`` the alpha of that point, ``crossing`` the alpha at which the straight
    line between them reaches the band edge. A station that never leaves the band has no ``first_out``.
    """
    order = sorted(pairs, key=lambda p: (p[0], abs(p[1])))
    first = next((i for i, p in enumerate(order) if abs(p[1]) > BAND), None)
    inside = [p[0] for p in order if abs(p[1]) <= BAND]
    out = {"n": len(order), "lo": order[0][0], "hi": order[-1][0], "within_up_to": None, "first_out": None, "error_out": None,
           "crossing": None, "inside_above": 0, "last_inside": max(inside) if inside else None}
    if first is None:
        out["within_up_to"] = order[-1][0]
        return out
    out["first_out"], out["error_out"] = order[first]
    out["inside_above"] = sum(1 for p in order[first + 1:] if abs(p[1]) <= BAND)
    if first > 0:
        a0, e0 = order[first - 1][0], abs(order[first - 1][1])
        a1, e1 = order[first][0], abs(order[first][1])
        out["within_up_to"] = a0
        out["crossing"] = a0 + (a1 - a0) * (BAND - e0) / (e1 - e0)
    return out


def bin_label(lo, hi) -> str:
    return f">= {lo}" if hi is None else f"{lo}-{hi}"


def bem_decomposition(scurve: list[dict], versions: list[dict], alm: dict) -> list[dict]:
    """Telescoping split of the production error of each S case with a BEM point and the v1.3 / v1.4 ALM runs.

    error(production) = error(BEM) + [ALM v1.3 - BEM] + [near-tip, v1.4 - v1.3 at revolutions 4..12]
                        + [window, revolutions 12..20 - 4..12], in percent of the experiment / percentage points.
    """
    index = {(r["version"], r["case"]): r for r in versions}
    bem = {int(round(r["wind_speed_m_s"])): r for r in scurve}
    rows = []
    for key in sorted((k for k in alm if k[0] == "S"), key=lambda k: k[1]):
        case = case_name(*key)
        v13, v14a = index.get(("v1.3", case)), index.get(("v1.4 (rev 4..12)", case))
        if key[1] not in bem or not v13 or not v14a or any(q not in v for v in (v13, v14a) for q in ("power", "thrust")):
            continue
        row = {"case": case, "key": key}
        b = bem[key[1]]
        steps = (("p", "power", b["power_kw"], b["power_exp_kw"]), ("t", "thrust", b["thrust_n"], b["thrust_exp_n"]))
        for tag, q, sim, exp in steps:
            e_bem = 100.0 * (sim - exp) / exp
            e_prod = err_pct(alm[key]["perf"][q])
            row[tag] = {"bem": e_bem, "alm": v13[q] - e_bem, "neartip": v14a[q] - v13[q], "window": e_prod - v14a[q], "production": e_prod}
        rows.append(row)
    return rows


def version_groups(versions: list[dict]) -> list[dict]:
    """Version evolution of the cases common to every version of a group (S 5-10, S 13-25, H), error statistics."""
    index = {(r["version"], r["case"]): r for r in versions}
    rows = []
    for group, seq, lo, hi in VERSION_GROUPS:
        candidates = [c for c in VERSION_CASES if c[0] == seq and lo <= parse_case(c)[1] <= hi]
        have = [v for v in VERSION_LABELS if any((v, c) in index for c in candidates)]
        common = [c for c in candidates if all((v, c) in index for v in have)]
        if not common:
            continue
        for version in have:
            sel = [index[(version, c)] for c in common]
            row = {"version": version, "group": group, "cases": common, "n": len(common)}
            for q, tag in (("power", "p"), ("thrust", "t")):
                vals = [r[q] for r in sel if q in r]
                row[f"mean_{tag}"] = mean_of(vals) if vals else None
                row[f"abs_{tag}"] = mean_of([abs(v) for v in vals]) if vals else None
            for st in (0.30, 0.95):
                vals = [r[f"cn{st:.2f}"] for r in sel if f"cn{st:.2f}" in r]
                row[f"cn{st:.2f}"] = mean_of(vals) if vals else None
            cn = [r[f"cn{st:.2f}"] for r in sel for st in STATIONS if f"cn{st:.2f}" in r]
            row["cn_within"] = (sum(abs(v) <= BAND for v in cn), len(cn))
            rows.append(row)
    return rows


# ---- P1: experimental uncertainty from the raw records

def default_archive_root(data_root: Path) -> Path:
    try:
        return data_root.parents[2] / "articles" / "uae6"
    except IndexError:
        return data_root / "articles" / "uae6"


def combined_terms(*terms):
    """Root of the sum of squares; ``None`` as soon as one term is unavailable (no claim without all three)."""
    if any(t is None for t in terms):
        return None
    return math.sqrt(sum(t * t for t in terms))


def load_uncertainty(inp: Inputs, args, alm: dict, histories: list[dict]) -> dict:
    """Repeatability, blockage and averaging-window terms per (sequence, speed), from the raw 30-s records.

    Reuses ``quantifyUncertainty.py``: the record list is the archive manifest's, the repeatability is its
    file-to-file standard deviation (in-file standard error for a single record), the blockage term is the
    AeroDyn-BEM sensitivity for +1 % / +2 % inflow when ``--openfast-env`` is usable and the U^3 / U^2 bound
    otherwise, and the window term is the largest departure of a later-starting window (``histories``).
    """
    root = args.archive_root or default_archive_root(args.data_root)
    parquet = root / "parquet" if (root / "parquet").is_dir() else root
    if inp._mark("archive-root/parquet", parquet, len(list(parquet.glob("*.parquet"))) if parquet.is_dir() else 1) is None:
        return {}
    try:
        import quantifyUncertainty as qu
    except ImportError as exc:        # numpy / pyarrow missing
        print(f"warning: quantifyUncertainty unavailable: {exc}", file=sys.stderr)
        inp.missing.append("python-modules/quantifyUncertainty")
        return {}
    window = {h["key"]: h for h in histories if h["model"] == "ALM"}
    out = {}
    warned = set()
    for key in sorted(alm, key=lambda k: (k[0] != "S", k[1])):
        seq, speed = key
        listed = qu.manifest_files(root, seq, speed)
        files = None if listed is None else [(n, p) for n, p, _r in listed]
        try:
            rep = qu.experiment_repeatability(parquet, seq, speed, files=files)
        except (OSError, ValueError, KeyError) as exc:
            print(f"warning: {case_name(*key)}: raw records: {exc}", file=sys.stderr)
            continue
        names = rep["power"]["files"]
        if not names:
            continue
        repetitions = {n: r for n, _p, r in listed or []}
        blk = None
        if args.openfast_env is not None:
            try:
                blk = qu.blockage_sensitivity(seq, speed, openfast_env=args.openfast_env)
            except qu.BLOCKAGE_ERRORS as exc:
                if str(exc) not in warned:
                    warned.add(str(exc))
                    print(f"warning: blockage: AeroDyn BEM unusable, the U^3 / U^2 bound is used ({exc})", file=sys.stderr)
        blk = blk or qu.blockage_bound()
        entry = {"records": len(names), "repetitions": ",".join(str(repetitions[n]) for n in names if n in repetitions) or None,
                 "method": rep["power"]["method"], "blockage_method": blk["label"], "rep": {}, "blk": {}, "win": {}, "comb": {}, "cn_rep": {}}
        h = window.get(key)
        for q, short in (("power", "p"), ("thrust", "t")):
            exp = abs(alm[key]["perf"][q][1])
            entry["rep"][q] = 100.0 * rep[q]["u"] / exp
            rel = [abs(v[q]) for v in blk["relative"].values() if q in v]
            entry["blk"][q] = 100.0 * max(rel) if rel else None
            entry["win"][q] = None if h is None else h.get(f"win_later_{short}")
            entry["comb"][q] = combined_terms(entry["rep"][q], entry["blk"][q], entry["win"][q])
        cn_exp = {round(s["r"], 2): abs(s["cn_exp"]) for s in alm[key]["span"]}
        for st in STATIONS:
            u = rep[f"cn{st:.2f}"]["u"]
            if u is not None and round(st, 2) in cn_exp:
                entry["cn_rep"][st] = 100.0 * u / cn_exp[round(st, 2)]
        out[key] = entry
    return out


# ---------------------------------------------------------------- analyses P1-P4 and P6 (tables and figures)

def r3(value, digits: int = 3):
    return None if value is None else round(value, digits)


def table_uncertainty(w: Writer, alm: dict, unc: dict, experiment: list[list]) -> None:
    """P1: the uncertainty terms of the experiment and of the averaging window, and the S - H proxy."""
    body, full, cn = [], [], []
    for key in sorted(alm, key=lambda k: (k[0] != "S", k[1])):
        seq, speed = key
        entry = unc.get(key)
        row = [seq, speed, regime_of(speed), entry["records"] if entry else None]
        for q, short in (("power", "P"), ("thrust", "T")):
            err = err_pct(alm[key]["perf"][q])
            comb = entry["comb"][q] if entry else None
            row += [round(err, 2), r3(comb, 2), None if comb is None else ("yes" if abs(err) <= comb else "no")]
        body.append(row)
        if not entry:
            continue
        full.append([seq, speed, entry["records"], entry["repetitions"], entry["method"],
                     r3(entry["rep"]["power"]), r3(entry["rep"]["thrust"]), r3(entry["blk"]["power"]), r3(entry["blk"]["thrust"]), entry["blockage_method"],
                     r3(entry["win"]["power"]), r3(entry["win"]["thrust"]), r3(entry["comb"]["power"]), r3(entry["comb"]["thrust"])])
        cn.append([seq, speed, entry["records"]] + [r3(entry["cn_rep"].get(st), 2) for st in STATIONS])
    headers = ["seq", "U [m/s]", "regime", "records", "dP ALM [%]", "P uncertainty (k=1) [%]", "|dP| within", "dT ALM [%]", "T uncertainty (k=1) [%]", "|dT| within"]
    w.table("table_uncertainty", headers, body, [[r[0], r[1], r[2], r[3], pct(r[4], False), flt(r[5]), r[6], pct(r[7], False), flt(r[8]), r[9]] for r in body])
    w.table("table_uncertainty_full", ["seq", "U [m/s]", "records", "repetitions", "repeatability method", "P repeatability [%]", "T repeatability [%]",
                                       "P blockage bound [%]", "T blockage bound [%]", "blockage method", "P window [%]", "T window [%]", "P combined [%]", "T combined [%]"], full,
            [[r[0], r[1], r[2], r[3], r[4], flt(r[5]), flt(r[6]), flt(r[7]), flt(r[8]), r[9], flt(r[10]), flt(r[11]), flt(r[12]), flt(r[13])] for r in full])
    w.table("table_uncertainty_cn", ["seq", "U [m/s]", "records"] + [f"c_n r/R {st:.2f} repeatability [%]" for st in STATIONS], cn,
            [[r[0], r[1], r[2]] + [flt(c) for c in r[3:]] for r in cn])
    by = {(r[0], r[1]): r for r in experiment}
    rows = []
    for u in sorted({r[1] for r in experiment}):
        a, b = by.get(("S", u)), by.get(("H", u))
        if not (a and b):
            continue
        row = [u] + [round(100.0 * (a[i] - b[i]) / b[i], 2) for i in (5, 7)]
        for q in ("power", "thrust"):
            row += [r3(unc[(seq, u)]["rep"][q], 2) if (seq, u) in unc else None for seq in ("S", "H")]
        rows.append(row)
    if rows:
        w.table("table_uncertainty_proxy", ["U [m/s]", "S - H, ROTPOW [%]", "S - H, EAEROTH [%]", "S repeatability P [%]", "H repeatability P [%]",
                                            "S repeatability T [%]", "H repeatability T [%]"], rows,
                [[r[0], pct(r[1], False), pct(r[2], False)] + [flt(c) for c in r[3:]] for r in rows])


def table_histories(w: Writer, histories: list[dict]) -> None:
    """P2: per-revolution scatter and window sensitivity of the production runs."""
    order = sorted(histories, key=lambda h: (h["model"], h["key"][0] != "S", h["key"][1]))
    rows = [[h["model"], h["case"], h["regime"], h["revolutions"], h["window"], r3(h["range_cp"]), r3(h["sd_cp"]), r3(h["range_cd"]), r3(h["drift"]),
             "yes" if h["range_cp"] < SETTLED_RANGE and h["range_cd"] < SETTLED_RANGE else "no"] for h in order]
    w.table("table_rev_history", ["model", "case", "regime", "revolutions", "window", "C_P range [%]", "C_P scatter (sd) [%]", "C_T range [%]",
                                  "C_P drift, last revolution [%/rev]", "range < 1 %"], rows,
            [[r[0], r[1], r[2], r[3], r[4]] + [flt(c) for c in r[5:9]] + [r[9]] for r in rows])
    discard, end = PRODUCTION_WINDOW
    offsets = WINDOW_OFFSETS_EARLIER + WINDOW_OFFSETS_LATER
    labels = [label_window(discard + o, end) for o in offsets]
    legacy = label_window(*LEGACY_WINDOW)
    rows = [[h["model"], h["case"], h["regime"]] + [r3(h["dp"].get(l)) for l in labels + [legacy]] + [r3(h["dt"].get(l)) for l in labels + [legacy]] for h in order]
    headers = ["model", "case", "regime"] + [f"dP, {l} [%]" for l in labels + [legacy]] + [f"dT, {l} [%]" for l in labels + [legacy]]
    w.table("table_window_sensitivity", headers, rows, [r[:3] + [pct(c, False, 2) for c in r[3:]] for r in rows])
    early = f"discard {discard + WINDOW_OFFSETS_EARLIER[0]} or {discard + WINDOW_OFFSETS_EARLIER[1]}"
    late = f"discard {discard + WINDOW_OFFSETS_LATER[0]} or {discard + WINDOW_OFFSETS_LATER[1]}"
    rows = []
    for regime in REGIMES:
        for model in ("ALM", "ASM"):
            sel = [h for h in histories if h["regime"] == regime and h["model"] == model]
            if not sel:
                continue
            def top(key):
                vals = [h[key] for h in sel if h.get(key) is not None]
                return r3(max(vals)) if vals else None
            rows.append([regime, model, len(sel), r3(max(h["range_cp"] for h in sel)), top("win_earlier_p"), top("win_earlier_t"), top("win_later_p"), top("win_later_t"),
                         top("win_legacy_p"), top("win_legacy_t")])
    w.table("table_window_summary", ["regime", "model", "runs", "max C_P range [%]", f"max |dP|, {early} [%]", f"max |dT|, {early} [%]",
                                     f"max |dP|, {late} [%]", f"max |dT|, {late} [%]", f"max |dP|, window {legacy} [%]", f"max |dT|, window {legacy} [%]"], rows,
            [[r[0], r[1], r[2]] + [flt(c) for c in r[3:]] for r in rows])


def table_alpha_error(w: Writer, points: list[dict]) -> list[dict]:
    """P3: c_n error against element alpha, per station and in alpha bins; returns the per-station thresholds."""
    long_rows = [[p["case"], p["seq"], p["speed"], p["regime"], f"{p['station']:.2f}", round(p["alpha"], 3), round(p["dcn"], 2),
                  "yes" if abs(p["dcn"]) <= BAND else "no"] for p in points]
    w.table("table_alpha_cn_long", ["case", "seq", "U [m/s]", "regime", "r/R", "alpha [deg]", "dc_n [%]", "within"], long_rows, markdown=False)
    thresholds = []
    rows = []
    for st in STATIONS:
        pairs = [(p["alpha"], p["dcn"]) for p in points if p["station"] == st]
        if not pairs:
            continue
        t = alpha_threshold(pairs)
        thresholds.append({"station": st, **t})
        rows.append([f"{st:.2f}", t["n"], f"{t['lo']:.1f}-{t['hi']:.1f}", r3(t["within_up_to"], 2), r3(t["first_out"], 2), r3(t["error_out"], 2),
                     r3(t["crossing"], 2), t["inside_above"] if t["first_out"] is not None else None, r3(t["last_inside"], 2)])
    headers = ["r/R", "points", "alpha range [deg]", "within band up to alpha [deg]", "first outside at alpha [deg]", "error at first outside [%]",
               "crossing alpha (interpolated) [deg]", "points inside above first exit", "highest alpha inside band [deg]"]
    w.table("table_alpha_threshold", headers, rows, [[r[0], r[1], r[2], flt(r[3], 1), flt(r[4], 1), pct(r[5], False), flt(r[6], 1), r[7], flt(r[8], 1)] for r in rows])
    bins = []
    for lo, hi in ALPHA_BINS:
        sel = [p for p in points if lo <= p["alpha"] and (hi is None or p["alpha"] < hi)]
        inside = sum(abs(p["dcn"]) <= BAND for p in sel)
        errs = sorted(abs(p["dcn"]) for p in sel)
        median = None if not errs else (errs[len(errs) // 2] if len(errs) % 2 else 0.5 * (errs[len(errs) // 2 - 1] + errs[len(errs) // 2]))
        bins.append([bin_label(lo, hi), len(sel), inside, None if not sel else round(100.0 * inside / len(sel), 1), r3(median, 2), r3(errs[-1], 2) if errs else None])
    w.table("table_alpha_bins", ["alpha bin [deg]", "points", "within band", "share within band [%]", "median |dc_n| [%]", "max |dc_n| [%]"], bins,
            [[r[0], r[1], r[2], flt(r[3], 1), flt(r[4], 1), flt(r[5], 1)] for r in bins])
    return thresholds


def table_bem_decomposition(w: Writer, rows: list[dict]) -> None:
    headers = ["case", "dP BEM [%]", "P: ALM v1.3 - BEM [pp]", "P: near-tip, v1.4 - v1.3 [pp]", "P: window 12..20 - 4..12 [pp]", "dP production [%]",
               "dT BEM [%]", "T: ALM v1.3 - BEM [pp]", "T: near-tip, v1.4 - v1.3 [pp]", "T: window 12..20 - 4..12 [pp]", "dT production [%]"]
    data = []
    for r in rows:
        data.append([r["case"]] + [round(r["p"][k], 2) for k in ("bem", "alm", "neartip", "window", "production")]
                    + [round(r["t"][k], 2) for k in ("bem", "alm", "neartip", "window", "production")])
    w.table("table_bem_decomposition", headers, data, [[r[0]] + [pct(c, False) for c in r[1:]] for r in data])


def table_versions_split(w: Writer, rows: list[dict]) -> None:
    headers = ["version", "sequence", "cases", "n", "mean dP [%]", "mean |dP| [%]", "mean dT [%]", "mean |dT| [%]",
               "mean dc_n r/R 0.30 [%]", "mean dc_n r/R 0.95 [%]", "c_n within +-10 %"]
    data = [[r["version"], r["group"], " ".join(r["cases"]), r["n"], r3(r["mean_p"], 2), r3(r["abs_p"], 2), r3(r["mean_t"], 2), r3(r["abs_t"], 2),
             r3(r["cn0.30"], 2), r3(r["cn0.95"], 2), f"{r['cn_within'][0]}/{r['cn_within'][1]}"] for r in rows]
    w.table("table_versions_split", headers, data, [r[:4] + [pct(c, False) if i % 2 == 0 else flt(c, 1) for i, c in enumerate(r[4:8])] + [pct(r[8], False), pct(r[9], False), r[10]] for r in data])


def fig_rev_history(w: Writer, histories: list[dict], dpi: int) -> None:
    """Per-revolution C_P of the ALM production runs relative to the mean of the production window."""
    alm = [h for h in histories if h["model"] == "ALM"]
    if not alm:
        return
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    colors = {"attached": "#2e7d32", "transitional": "#f9a825", "stalled": "#c62828"}
    for ax, seq in zip(axes, ("S", "H")):
        runs = [h for h in alm if h["key"][0] == seq]
        for h in runs:
            revs = [s["rev"] for s in h["series"]]
            ax.plot(revs, [100.0 * (s["cp"] - h["cp_ref"]) / h["cp_ref"] for s in h["series"]], "-", color=colors[h["regime"]], lw=1, alpha=0.8)
        if runs:
            discard, end = PRODUCTION_WINDOW
            ax.axvspan(discard + 0.5, end + 0.5, color="0.9", zorder=0)
            ax.axhline(0, color="black", lw=0.5)
        ax.set_title(f"Sequence {seq}")
        ax.set_xlabel("revolution")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("C_P of the revolution relative to the window mean [%] (symlog)")
    handles = [plt.Line2D([], [], color=c, label=l) for l, c in colors.items()]
    axes[1].legend(handles=handles, fontsize=8, loc="upper right")
    for ax in axes:
        ax.set_yscale("symlog", linthresh=0.1)
    fig.suptitle("Per-revolution C_P of the ALM production runs (grey: production window, revolutions 13-20)")
    w.figure(fig, "fig_rev_history", dpi)


def fig_alpha_error(w: Writer, points: list[dict], dpi: int) -> None:
    if not points:
        return
    fig, ax = plt.subplots(figsize=(7.5, 5))
    ax.axhspan(-BAND, BAND, color="0.85", zorder=0)
    ax.axhline(0, color="black", lw=0.5)
    palette = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]
    for st, color in zip(STATIONS, palette):
        sel = [p for p in points if p["station"] == st]
        ax.plot([p["alpha"] for p in sel], [p["dcn"] for p in sel], "o", ms=4, color=color, label=f"r/R {st:.2f}")
    ax.axvline(14.0, color="0.4", ls=":", lw=1)
    ax.text(14.2, ax.get_ylim()[0] * 0.9 if ax.get_ylim()[0] < 0 else 0, "alpha = 14 deg (attached-flow limit)", fontsize=7, color="0.3")
    ax.set_xlabel("window-mean element angle of attack [deg]")
    ax.set_ylabel("c_n error against the experiment [%]")
    ax.set_xlim(left=0)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.suptitle("c_n error against element angle of attack, ALM production runs (grey band: +-10 %)")
    w.figure(fig, "fig_alpha_cn_error", dpi)


def fig_bem_decomposition(w: Writer, rows: list[dict], dpi: int) -> None:
    if not rows:
        return
    stages = ["AeroDyn BEM", "ALM v1.3", "ALM v1.4\n(rev 4-12)", "ALM v1.4 production\n(rev 12-20)"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharex=True)
    cmap = plt.get_cmap("viridis")
    for ax, (tag, title) in zip(axes, (("p", "Power error [%]"), ("t", "Thrust error [%]"))):
        ax.axhspan(-BAND, BAND, color="0.85", zorder=0)
        for i, r in enumerate(rows):
            d = r[tag]
            levels = [d["bem"], d["bem"] + d["alm"], d["bem"] + d["alm"] + d["neartip"], d["production"]]
            ax.plot(range(4), levels, "o-", color=cmap(i / max(1, len(rows) - 1)), lw=1.3, label=r["case"])
        ax.set_xticks(range(4))
        ax.set_xticklabels(stages, fontsize=7)
        ax.set_ylabel(title)
        ax.grid(alpha=0.3)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=len(labels), fontsize=8)
    fig.suptitle("Like-for-like decomposition of the S-sequence error: BEM, v1.3 ALM, near-tip correction, averaging window (grey band: +-10 %)")
    w.figure(fig, "fig_bem_decomposition", dpi, rect=(0, 0.07, 1, 0.95))


# ---------------------------------------------------------------- summary.json and value: blocks

def jnum(value, digits: int = 6):
    """JSON-safe number: ``None`` stays ``None``, anything else is a rounded float."""
    return None if value is None else round(float(value), digits)


def median_of(values):
    return statistics.median(values) if values else None


def regime_keys(matrix: dict, regime: str) -> list[tuple]:
    return [k for k in matrix if regime_of(k[1]) == regime]


def build_summary(alm: dict, asm: dict, histories: list[dict], unc: dict, points: list[dict], thresholds: list[dict],
                  decomposition: list[dict], groups: list[dict], experiment: list[list]) -> dict:
    """Every scalar a later generator (or a value: block) may quote; nested dict, ``/``-separated paths."""
    summary: dict = {"counts": {"runs": {"alm": len(alm), "asm": len(asm), "total": len(alm) + len(asm)},
                                "cases": {r: len(regime_keys(alm, r)) for r in REGIMES}}}
    headline = {}
    for regime in REGIMES:
        keys = regime_keys(alm, regime)
        if not keys:
            continue
        block = {}
        for q in ("power", "thrust"):
            errs = [err_pct(alm[k]["perf"][q]) for k in keys]
            block[q] = {"n": len(errs), "within": sum(abs(e) <= BAND for e in errs), "mean_error_pct": jnum(mean_of(errs)),
                        "mean_abs_error_pct": jnum(mean_of([abs(e) for e in errs])), "max_abs_error_pct": jnum(max(abs(e) for e in errs)),
                        "min_error_pct": jnum(min(errs)), "max_error_pct": jnum(max(errs))}
        cn = [abs(s["dcn"]) <= BAND for k in keys for s in alm[k]["span"]]
        block["cn"] = {"n": len(cn), "within": sum(cn)}
        headline[regime] = block
    summary["headline"] = headline
    both = [k for k in alm if k in asm]
    if both:
        diffs = {q: [abs(err_pct(asm[k]["perf"][q]) - err_pct(alm[k]["perf"][q])) for k in both] for q in ("power", "thrust")}
        diffs["cn"] = [abs(sa["dcn"] - sl["dcn"]) for k in both for sl, sa in zip(alm[k]["span"], asm[k]["span"])]
        summary["asm_vs_alm"] = {"cases": len(both), **{f"max_abs_{q}_pp": jnum(max(v)) for q, v in diffs.items() if v}}
    spreads = [e["spread"] for e in alm.values() if e.get("spread") is not None]
    summary["drift"] = {"alm_flagged": sum(1 for e in alm.values() if e["drift"]), "asm_flagged": sum(1 for e in asm.values() if e["drift"]),
                        "max_cp_spread_pct": jnum(100.0 * max(spreads)) if spreads else None}
    by = {(r[0], r[1]): r for r in experiment}
    common = sorted(u for (s, u) in by if s == "S" and ("H", u) in by)
    if common:
        diff = {q: {u: 100.0 * (by[("S", u)][i] - by[("H", u)][i]) / by[("H", u)][i] for u in common} for q, i in (("power", 5), ("thrust", 7))}
        summary["experiment"] = {"sequence_difference": {"speeds": len(common),
                                 **{f"{q}_max_abs_pct": jnum(max(abs(v) for v in d.values())) for q, d in diff.items()},
                                 **{f"{q}_rms_pct": jnum(math.sqrt(mean_of([v * v for v in d.values()]))) for q, d in diff.items()},
                                 **{f"{q}_rms_attached_pct": jnum(math.sqrt(mean_of([v * v for u, v in d.items() if u <= ATTACHED_MAX])))
                                    for q, d in diff.items() if any(u <= ATTACHED_MAX for u in d)}}}
    if unc:
        u = {"records": {"cases_with_records": len(unc), "files_total": sum(e["records"] for e in unc.values()),
                         "min_per_case": min(e["records"] for e in unc.values()), "max_per_case": max(e["records"] for e in unc.values())},
             "blockage_method": next(iter(unc.values()))["blockage_method"]}
        for regime in REGIMES:
            keys = [k for k in unc if regime_of(k[1]) == regime]
            if not keys:
                continue
            block = {"cases": len(keys)}
            for q in ("power", "thrust"):
                def vals(term):
                    return [unc[k][term][q] for k in keys if unc[k][term][q] is not None]
                with_comb = [k for k in keys if unc[k]["comb"][q] is not None]
                block[q] = {"repeatability_median_pct": jnum(median_of(vals("rep"))), "repeatability_max_pct": jnum(max(vals("rep"), default=None)),
                            "blockage_pct": jnum(max(vals("blk"), default=None)), "window_max_pct": jnum(max(vals("win"), default=None)),
                            "combined_median_pct": jnum(median_of(vals("comb"))), "combined_max_pct": jnum(max(vals("comb"), default=None)),
                            "within_combined": sum(abs(err_pct(alm[k]["perf"][q])) <= unc[k]["comb"][q] for k in with_comb), "n_combined": len(with_comb)}
            u[regime] = block
        if "experiment" in summary:
            u["sequence_difference"] = summary["experiment"]["sequence_difference"]
        summary["uncertainty"] = u
    if histories:
        def top(key):
            return jnum(max((h[key] for h in histories if h.get(key) is not None), default=None))
        summary["history"] = {"runs": len(histories), "max_cp_range_pct": top("range_cp"), "max_cd_range_pct": top("range_cd"),
                              "max_cp_scatter_pct": top("sd_cp"),
                              "max_abs_drift_pct_per_rev": jnum(max((abs(h["drift"]) for h in histories if h["drift"] is not None), default=None)),
                              "settled_runs": sum(1 for h in histories if h["range_cp"] < SETTLED_RANGE and h["range_cd"] < SETTLED_RANGE),
                              "window_later_max_dp_pct": top("win_later_p"), "window_later_max_dt_pct": top("win_later_t"),
                              "window_earlier_max_dp_pct": top("win_earlier_p"), "window_earlier_max_dt_pct": top("win_earlier_t"),
                              "window_legacy_max_dp_pct": top("win_legacy_p"), "window_legacy_max_dt_pct": top("win_legacy_t")}
    if points:
        below = [abs(p["dcn"]) <= BAND for p in points if p["alpha"] < 14.0]
        above = [abs(p["dcn"]) <= BAND for p in points if p["alpha"] >= 14.0]
        regimes = {}
        for regime in REGIMES:
            tops = [max(p["alpha"] for p in points if p["seq"] == "S" and p["speed"] == u) for u in sorted({p["speed"] for p in points if p["seq"] == "S"})
                    if regime_of(u) == regime]
            if tops:
                regimes[regime] = {"s_max_lo_deg": jnum(min(tops), 3), "s_max_hi_deg": jnum(max(tops), 3)}
        a = {"regimes": regimes, "points": len(points), "share_within_below_14_pct": jnum(100.0 * sum(below) / len(below)) if below else None,
             "share_within_above_14_pct": jnum(100.0 * sum(above) / len(above)) if above else None}
        for t in thresholds:
            a[f"station_{t['station']:.2f}"] = {"points": t["n"], "within_up_to_deg": jnum(t["within_up_to"], 3), "first_outside_deg": jnum(t["first_out"], 3),
                                                "crossing_deg": jnum(t["crossing"], 3), "last_inside_deg": jnum(t["last_inside"], 3)}
        summary["alpha"] = a
    if decomposition:
        bem = {}
        for regime in REGIMES:
            rows = [r for r in decomposition if regime_of(r["key"][1]) == regime]
            if not rows:
                continue
            block = {"cases": len(rows)}
            for tag, q in (("p", "power"), ("t", "thrust")):
                sums = {k: sum(r[tag][k] for r in rows) for k in ("bem", "alm", "neartip", "window", "production")}
                block.update({f"{q}_bem_mean_pct": jnum(sums["bem"] / len(rows)), f"{q}_alm_minus_bem_mean_pp": jnum(sums["alm"] / len(rows)),
                              f"{q}_neartip_mean_pp": jnum(sums["neartip"] / len(rows)), f"{q}_window_mean_pp": jnum(sums["window"] / len(rows)),
                              f"{q}_production_mean_pct": jnum(sums["production"] / len(rows)),
                              f"{q}_bem_share_pct": jnum(100.0 * sums["bem"] / sums["production"]) if abs(sums["production"] / len(rows)) >= BAND else None})
            bem[regime] = block
        summary["bem"] = bem
    if groups:
        v = {"split_rows": len(groups)}
        for r in groups:
            group = r["group"].replace(", ", "_").replace(" m/s", "").replace(" ", "")
            version = r["version"].replace(" (rev ", "_rev").replace(")", "").replace(" ", "")
            v.setdefault(group, {})[version] = {"n": r["n"], "mean_dp_pct": jnum(r["mean_p"]), "mean_abs_dp_pct": jnum(r["abs_p"]),
                                                "mean_dt_pct": jnum(r["mean_t"]), "mean_abs_dt_pct": jnum(r["abs_t"])}
        summary["versions"] = v
    return summary


def version_key(label: str) -> str:
    return label.replace(" (rev ", "_rev").replace(")", "").replace(" ", "")


def extra_summary(alm: dict, asm: dict, versions: list[dict], scurve: list[dict], stations: list[dict], pooled: dict | None, probe: dict,
                  root_alm: dict, projection: list[dict], pairs: list[dict]) -> dict:
    """Scalars behind the numbers the body text quotes: per-case errors, per-regime c_n statistics, set-up ratios, window pairs, diagnostics."""
    out: dict = {}
    attached = regime_keys(alm, "attached")
    out["counts"] = {"independent_attached": 2 * len(attached)}
    cases = {}
    for key in sorted(alm, key=lambda k: (k[0] != "S", k[1])):
        perf = alm[key]["perf"]
        d = {"dp_pct": err_pct(perf["power"]), "dt_pct": err_pct(perf["thrust"]), "p_alm_kw": perf["power"][0], "p_exp_kw": perf["power"][1],
             "t_alm_n": perf["thrust"][0], "t_exp_n": perf["thrust"][1]}
        if "torque" in perf:
            d["dq_pct"] = err_pct(perf["torque"])
        for s_ in alm[key]["span"]:
            d[f"cn_{s_['r']:.2f}_pct"] = s_["dcn"]
            d[f"cn_exp_{s_['r']:.2f}"] = s_["cn_exp"]
        d["cn_n"] = len(alm[key]["span"])
        d["cn_within"] = sum(abs(s_["dcn"]) <= BAND for s_ in alm[key]["span"])
        cases[case_name(*key)] = {k: jnum(v, 4) if isinstance(v, float) else v for k, v in d.items()}
    out["cases"] = cases
    diffs = [abs(err_pct(alm[k]["perf"]["torque"]) - err_pct(alm[k]["perf"]["power"])) for k in alm if "torque" in alm[k]["perf"]]
    out["loads"] = {"max_abs_dq_minus_dp_pp": jnum(max(diffs, default=None))}
    stalled = regime_keys(alm, "stalled")
    if stalled:
        pk = [alm[k]["perf"]["power"] for k in stalled]
        out["stall"] = {"p_alm_min_kw": jnum(min(p[0] for p in pk), 4), "p_alm_max_kw": jnum(max(p[0] for p in pk), 4),
                        "p_exp_min_kw": jnum(min(p[1] for p in pk), 4), "p_exp_max_kw": jnum(max(p[1] for p in pk), 4)}
    cn_stats: dict = {}
    for regime in REGIMES:
        keys = regime_keys(alm, regime)
        for st in STATIONS:
            vals = [s_["dcn"] for k in keys for s_ in alm[k]["span"] if abs(s_["r"] - st) < 1e-6]
            if vals:
                cn_stats.setdefault(regime, {})[f"{st:.2f}"] = {
                    "n": len(vals), "within": sum(abs(v) <= BAND for v in vals), "mean_pct": jnum(mean_of(vals)), "mean_abs_pct": jnum(mean_of([abs(v) for v in vals])),
                    "max_abs_pct": jnum(max(abs(v) for v in vals)), "min_pct": jnum(min(vals)), "max_pct": jnum(max(vals))}
    out["cn_stats"] = cn_stats
    ct = [abs(s_["ct"] - s_["ct_exp"]) for k in attached for s_ in alm[k]["span"]]
    ct_outer = [abs(s_["ct"] - s_["ct_exp"]) for k in attached for s_ in alm[k]["span"] if s_["r"] > 0.4]
    if ct:
        out["ct"] = {"attached_max_abs_diff": jnum(max(ct)), "attached_outer_max_abs_diff": jnum(max(ct_outer, default=None))}
    s_curve = [r for r in scurve if 9 <= r["wind_speed_m_s"] <= 25]
    if s_curve:
        low = min(s_curve, key=lambda r: r["power_exp_kw"])
        out["experiment"] = {"s_power_9_25_min_kw": jnum(low["power_exp_kw"], 3), "s_power_9_25_max_kw": jnum(max(r["power_exp_kw"] for r in s_curve), 3),
                             "s_power_9_25_min_at_ms": jnum(low["wind_speed_m_s"], 1)}
    if stations:
        eps_c = [r["eps_over_c"] for r in stations if r["eps_over_c"] is not None]
        out["stations"] = {"chord_cells_min": jnum(min(r["chord_cells"] for r in stations), 3), "chord_cells_max": jnum(max(r["chord_cells"] for r in stations), 3),
                           "strip_over_h_min": jnum(min(r["strip_over_h"] for r in stations), 3), "strip_over_h_max": jnum(max(r["strip_over_h"] for r in stations), 3)}
        if eps_c:
            out["stations"].update({"eps_over_c_min": jnum(min(eps_c), 3), "eps_over_c_max": jnum(max(eps_c), 3),
                                    "eps_over_sigma_min": jnum(4.0 * min(eps_c), 3), "eps_over_sigma_max": jnum(4.0 * max(eps_c), 3),
                                    "eps_over_sigma_sqrt2_min": jnum(4.0 * min(eps_c) / math.sqrt(2.0), 3),
                                    "eps_over_sigma_sqrt2_max": jnum(4.0 * max(eps_c) / math.sqrt(2.0), 3)})
    if pooled:
        out["chordwise"] = {which: {k: jnum(v, 4) if isinstance(v, float) else v for k, v in vals.items()} for which, vals in pooled.items()}
    if probe:
        deltas = [abs(r["delta"]) for rows in probe.values() for r in rows]
        mean_by = {key[1]: sum(r["delta"] for r in rows) / len(rows) for key, rows in probe.items()}
        out["probe"] = {"min_abs_deg": jnum(min(deltas), 2), "max_abs_deg": jnum(max(deltas), 2),
                        "mean_abs_lo_deg": jnum(abs(mean_by[min(mean_by)]), 2), "mean_abs_hi_deg": jnum(abs(mean_by[max(mean_by)]), 2)}
    if root_alm:
        pcts = [r["pct"] for r in root_alm.values()]
        out["rootflap"] = {"min_pct": jnum(min(pcts), 2), "max_pct": jnum(max(pcts), 2), "n": len(pcts), "within": sum(abs(v) <= BAND for v in pcts)}
    asm_rows = sorted((r for r in projection if r["label"].startswith("ASM")), key=lambda r: r["eps_h"])
    if asm_rows:
        out["projection"] = {"eps_h_min": jnum(asm_rows[0]["eps_h"], 3), "eps_h_max": jnum(asm_rows[-1]["eps_h"], 3),
                             "asm_dp_rise_pp": jnum(asm_rows[-1]["power"] - asm_rows[0]["power"], 3),
                             "asm_dt_range_pp": jnum(max(r["thrust"] for r in asm_rows) - min(r["thrust"] for r in asm_rows), 3),
                             "asm_dp_at_eps_h_2_pct": jnum(next((r["power"] for r in asm_rows if abs(r["eps_h"] - 2.0) < 1e-9), None), 3)}
    if pairs:
        shift = [abs(p["new_dp"] - p["old_dp"]) for p in pairs]
        flagged = [abs(p["new_dp"] - p["old_dp"]) for p in pairs if p["old_drift"]]
        out["windows"] = {"cases": len(pairs), "matrix_shift_min_pp": jnum(min(shift), 3), "matrix_shift_max_pp": jnum(max(shift), 3),
                          "flagged_cases": len(flagged), "flagged_shift_min_pp": jnum(min(flagged, default=None), 3),
                          "flagged_shift_max_pp": jnum(max(flagged, default=None), 3)}
    index = {(r["version"], r["case"]): r for r in versions}
    vcases = {}
    for (label, case), r in index.items():
        vcases.setdefault(version_key(label), {})[case] = {k: jnum(r[k], 3) for k in ("power", "thrust", "cn0.30", "cn0.95") if k in r and r[k] is not None}
    if vcases:
        out["version_cases"] = vcases
    cost, stall_cost = [], []
    for case in VERSION_CASES:
        a, b = index.get(("v1.3", case)), index.get(("v1.4 (rev 4..12)", case))
        if a and b and "power" in a and "power" in b:
            (stall_cost if parse_case(case)[1] > MAX_SPEED else cost).append(b["power"] - a["power"])
    prod, v13 = index.get(("v1.4 (rev 12..20)", "S5")), index.get(("v1.3", "S5"))
    near = {}
    if cost:
        near.update({"rev4_12_min_pp": jnum(min(cost), 3), "rev4_12_max_pp": jnum(max(cost), 3)})
    if stall_cost:
        near.update({"stall_rev4_12_min_pp": jnum(min(stall_cost), 3), "stall_rev4_12_max_pp": jnum(max(stall_cost), 3)})
    if prod and v13 and "power" in prod and "power" in v13:
        near["s5_production_minus_v13_pp"] = jnum(prod["power"] - v13["power"], 3)
    if near:
        out["neartip"] = near
    return out


def table_experiment_limits(w: Writer, summary: dict) -> None:
    """What limits the comparison on the experimental side: the known facts, the magnitude estimated here, the direction of the effect."""
    u = summary.get("uncertainty")

    def val(path: str, fmt: str = ".1f") -> str | None:
        try:
            return resolve_value(summary, f"{path}|{fmt}")
        except ValueError:
            return None

    rec_lo, rec_hi = val("uncertainty/records/min_per_case", "d"), val("uncertainty/records/max_per_case", "d")
    rep = None
    blk = None
    if u and "attached" in u:
        names = ("power/repeatability_max_pct", "power/repeatability_median_pct", "thrust/repeatability_max_pct", "thrust/repeatability_median_pct",
                 "power/blockage_pct", "thrust/blockage_pct")
        v = {n: val(f"uncertainty/attached/{n}") for n in names}
        if all(v.values()):
            rep = (f"power at most {v['power/repeatability_max_pct']} % (median {v['power/repeatability_median_pct']} %), thrust at most "
                   f"{v['thrust/repeatability_max_pct']} % (median {v['thrust/repeatability_median_pct']} %) at 5-7 m/s (k = 1)")
            blk = (f"{(u.get('blockage_method') or 'bound')}: up to {v['power/blockage_pct']} % in power and {v['thrust/blockage_pct']} % in thrust "
                   f"for +1 % to +2 % inflow, at 5-7 m/s")
    sd_att, sd_max = val("uncertainty/sequence_difference/power_rms_attached_pct"), val("uncertainty/sequence_difference/power_max_abs_pct")
    if rep and sd_att and sd_max:
        rep += f"; the S - H difference of the measured power has an rms of {sd_att} % at 5-7 m/s and at most {sd_max} % at 5-10 m/s (a second, non-independent proxy)"
    missing = "not computed: no raw records read (--archive-root)"
    rows = [
        ["instruments and conditions",
         "pitch controlled within +-0.1 deg; sonic anemometers (used at first to set the tunnel speed) +-1 % or +-0.05 m/s; no uncertainty stated for power, torque, thrust or the integrated pressure coefficients",
         "a 1 % error in wind speed is up to about 3 % in power if power scales as U^3 (an order of magnitude, not a computed uncertainty)",
         "either sign"],
        ["record repeatability",
         "each point is the mean of one 30-s record (about 36 revolutions at 72 rpm); the raw archive holds "
         + (f"{rec_lo}-{rec_hi}" if rec_lo and rec_hi else "several") + " 0-deg-yaw records per case; the tolerance levels with which the procedure compared the bracketing 0-deg records are not stated in the parts consulted",
         rep or missing, "either sign (random)"],
        ["tunnel blockage",
         "estimated below 2 % in velocity for all conditions and below 1 % for most (Glauert-type method for unyawed operation); the geometric area ratio of rotor and test section is 8.9 %, which is not the aerodynamic blockage",
         blk or missing,
         "measured loads are higher than a free-stream computation gives: the simulation is expected to read low (one-sided); not simulated"],
        ["unsteadiness in stall",
         "the flow is separated and unsteady in the transitional and stalled regimes (dynamic stall is what the experiment was designed to study); the retained load tables carry no standard deviation",
         "not quantified; the simulation is a URANS time mean with a quasi-steady polar and no dynamic-stall model",
         "unknown"],
        ["tower and nacelle", "the experiment has both, with the rotor upwind of them", "not quantified; the simulation has neither", "unknown"],
    ]
    w.table("table_experiment_limits", ["item", "known from the test report and the archive", "magnitude estimated here", "direction of the effect"], rows)


VALUE_RE = re.compile(r"<!-- BEGIN value:([^\n]+?) -->(.*?)<!-- END value:\1 -->")


def resolve_value(summary: dict, spec: str) -> str:
    """``PATH|FMT`` -> the formatted scalar of ``summary`` (``/``-separated path); ``ValueError`` when it cannot be resolved."""
    path, _, fmt = spec.partition("|")
    node = summary
    for token in path.split("/"):
        try:
            node = node[int(token)] if isinstance(node, list) else node[token]
        except (KeyError, IndexError, ValueError, TypeError):
            raise ValueError(f"unknown value path {path!r}") from None
    if isinstance(node, (dict, list)):
        raise ValueError(f"value path {path!r} is not a scalar")
    try:
        return format(node, fmt) if fmt else str(node)
    except (ValueError, TypeError):
        raise ValueError(f"value path {path!r} cannot be formatted with {fmt!r}") from None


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
        "table_experiment_limits": "test report [Hand2001] statements (fixed text); magnitudes: the table_uncertainty sources (summary.json uncertainty/...)",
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
    runs = f"runs/<production run, from run_dir of {alm}/phasevi-*/metrics.json>/postProcessing"
    if name.startswith("table_uncertainty"):
        return ("UAE6 raw 30-s records: archive-root parquet/*.parquet listed by archive-root manifest.csv (quantifyUncertainty.py terms); "
                f"window term from {runs}/turbines; blockage: AeroDyn BEM (--openfast-env) or the U^3 / U^2 bound; S - H: experiment archive tables")
    if name in ("table_rev_history", "table_window_sensitivity", "table_window_summary", "fig_rev_history"):
        return f"{runs}/turbines/*/turbine.csv of the ALM and ASM production runs (validation/tools rev_history.py, window_response.py)"
    if name.startswith(("table_alpha_cn", "table_alpha_threshold", "table_alpha_bins")) or name == "fig_alpha_cn_error":
        return f"{runs}/actuatorLineElements/*/turbine.blade1.element*.csv (alpha_deg) of the ALM production runs; c_n errors: {alm}/phasevi-*/spanwise_comparison.csv"
    if name in ("table_bem_decomposition", "fig_bem_decomposition"):
        return f"analysis/aerodyn-verification/s_curve.csv; version sources (table_versions_long); {alm}"
    if name == "table_versions_split":
        return f"table_versions_long (version sources: runs/{AB_DIR}, runs/t16t17-20261111, runs/v13-matrix-compare, runs/{OLD_DIR}, {alm})"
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
    lines += ["", "## Figures", ""] + [f"- `{name}`: {w.titles[name]}".replace("\n", " ") for name in sorted(w.titles)]
    if extras.get("crosscheck"):
        lines += ["", "## Cross-check", "", extras["crosscheck"]]
    (w.out / "manifest.md").write_text("\n".join(lines) + "\n")


def update_section(path: Path, tables: dict[str, str], summary: dict | None = None) -> list[str]:
    """Refresh the table:NAME and value:PATH|FMT blocks of ``path`` in place; returns the problems found (block left as it was)."""
    text = path.read_text()
    problems = []

    def repl(m):
        name = m.group(1)
        if name not in tables:
            problems.append(f"no table named {name!r}")
            return m.group(0)
        return f"<!-- BEGIN table:{name} -->\n{tables[name]}<!-- END table:{name} -->"

    def repl_value(m):
        try:
            return f"<!-- BEGIN value:{m.group(1)} -->{resolve_value(summary or {}, m.group(1))}<!-- END value:{m.group(1)} -->"
        except ValueError as exc:
            problems.append(str(exc))
            return m.group(0)

    new = re.sub(r"<!-- BEGIN table:([\w.]+) -->.*?<!-- END table:\1 -->", repl, text, flags=re.S)
    new = VALUE_RE.sub(repl_value, new)
    path.write_text(new)
    return problems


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
    parser.add_argument("--archive-root", type=Path, default=None,
                        help="UAE6 archive directory with parquet/ and manifest.csv, the raw 30-s records of P1 "
                             "(default: <data root>/../../../articles/uae6)")
    parser.add_argument("--openfast-env", type=Path, default=None,
                        help="OpenFAST prefix with bin/aerodyn_driver for the BEM blockage estimate of P1 "
                             "(without it the U^3 / U^2 bound is used)")
    parser.add_argument("--tools-dir", type=Path, default=Path(__file__).resolve().parents[2] / "tools",
                        help="validation/tools directory (rev_history.py, window_response.py), read only")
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
    wr = load_tool(inp, args.tools_dir, "window_response")
    histories = load_histories(inp, wr, {"alm": alm, "asm": asm}) if wr else []
    alpha_points = load_alpha_points(inp, wr, alm) if wr else []
    unc = load_uncertainty(inp, args, alm, histories)
    decomposition = bem_decomposition(scurve, versions, alm)
    groups = version_groups(versions)

    args.out.mkdir(parents=True, exist_ok=True)
    w = Writer(args.out)

    table_setup(w, inp, alm)
    stations = table_stations(w, inp)
    experiment = table_experiment(w, inp, {seq: {k[1] for k in alm if k[0] == seq} for seq in ("S", "H")})
    table_turbine(w, alm, asm)
    table_error_stats(w, alm, asm)
    check = table_totals(w, alm, asm, args.data_root / ALM_DIR)
    table_spanwise(w, alm, asm)
    pooled = None
    if chord:
        pooled = chordwise_tables(w, chord)
        table_chordwise_asm(w, chord, chord_asm)
        table_alpha(w, chord)
    table_validity(w, alm, asm, chord, alpha_points)
    if root_alm:
        table_root_flap(w, root_alm, root_asm)
    if probe:
        table_probe(w, probe)
    pairs = window_pairs(inp, alm)
    table_windows(w, pairs)
    if versions:
        table_versions(w, versions)
    if ablation:
        table_ablation(w, ablation)
    table_deposition(w, inp)
    table_bem(w, scurve, alm, asm)
    projection = load_projection(inp)
    table_projection(w, projection)
    table_stall(w, alm, asm, versions)
    if unc:
        table_uncertainty(w, alm, unc, experiment)
    if histories:
        table_histories(w, histories)
    thresholds = table_alpha_error(w, alpha_points) if alpha_points else []
    if decomposition:
        table_bem_decomposition(w, decomposition)
    if groups:
        table_versions_split(w, groups)

    if not args.tables_only:
        fig_performance(w, alm, asm, scurve, args.dpi, unc)
        fig_rev_history(w, histories, args.dpi)
        fig_alpha_error(w, alpha_points, args.dpi)
        fig_bem_decomposition(w, decomposition, args.dpi)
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
    summary = build_summary(alm, asm, histories, unc, alpha_points, thresholds, decomposition, groups, experiment)
    for key, value in extra_summary(alm, asm, versions, scurve, stations, pooled, probe, root_alm, projection, pairs).items():
        summary[key] = {**summary.get(key, {}), **value}
    table_experiment_limits(w, summary)
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
    w.written.add("summary.json")
    table_provenance(w)
    write_manifest(w, inp, args, {"crosscheck": crosscheck})
    for m in sorted(inp.missing):
        print(f"warning: missing dataset {m}", file=sys.stderr)
    status = 0
    for target in args.update_section:
        problems = update_section(target, w.tables, summary)
        for message in problems:
            print(f"error: {message} for {target}", file=sys.stderr)
        status = 1 if problems else status
    if args.strict and inp.missing:
        status = 1
    print(f"wrote {len(w.figures)} figures and {len(w.tables)} tables to {args.out}")
    return status


if __name__ == "__main__":
    sys.exit(main())
