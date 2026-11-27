#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Overview generator of the validation report (T22, S11; analyses X0-X3 of ``odd/tasks/validation-report-review2.md``).

It reads the *outputs* of the two section generators, never their run directories (the cost table excepted):

* ``--phasevi-dir``  ``figures/phasevi``: ``summary.json``, ``table_uncertainty.csv``, ``table_stations.csv``,
  ``table_setup.csv``;
* ``--iea-dir``      ``figures/iea``: ``summary.json`` (the ``multigeom`` block and the numerical-screening scalars);
* ``--blade-table KEY=PATH`` (repeatable, keys ``iea34`` ``iea15`` ``iea22``) the tracked blade tables of the three rotors;
  default ``validation/iea<NN>mw/data/iea<NN>mw_blade.csv`` next to this script; without a table the projection-width
  range is taken from the two radii (r/R 0.75 and 0.9) of the IEA scaling table and no tip value is given;
* for X0 only: ``--phasevi-runs DIR`` (the production matrix, ``alm-U*-m20-r20`` / ``asm-U*-m20-r20``), ``--iea-runs
  KEY=DIR`` (the directory that holds the case directories named in ``multigeom/<key>/cases/*/dir``) and ``--olaf-log
  KEY=PATH`` (an OpenFAST ``run.log``), read with ``run_cost.py``.  Without logs the per-run record
  ``<out>/run_cost.csv`` of an earlier run is used; without that the cost is *not computed* and no table is written.

Analyses (every number is derived from those inputs; a quantity whose input is absent is ``n/a`` and listed on stdout):

X0  ``cost``              wall and core hours per revolution and seconds per step per million cells of every production
                          run (Phase VI ALM and ASM, the IEA cases, OpenFAST OLAF);
X1  ``budget``            numerical, modelling, experimental and reference-side sensitivities of the headline quantities
                          against the +-10 % criterion, with ``fig_budget`` (what was *not* assessed is listed too);
X2  ``validity_phasevi``, ``validity_iea``, ``regime_summary``, ``fig_validity_map``: the validity map;
X3  ``scaling_regimes``, ``fig_epsilon_resolution``: projection width against chord and cell size for Phase VI and the
                          three IEA rotors.

Output: ``<out>/*.png`` (not with ``--tables-only``), ``*.md``, ``*.csv`` and ``summary.json`` (key ``overview``).

``--update-section FILE`` (repeatable; all files or none are written) refreshes in place the blocks that this generator
owns in README.md and Section 4:

    <!-- BEGIN table:NAME -->  ...  <!-- END table:NAME -->           the table ``<out>/NAME.md`` (caption, table, closing line)
    <!-- BEGIN table:NAME|Table 4.3 --> ... <!-- END table:NAME|Table 4.3 -->   the same, number leading the caption
    <!-- BEGIN value:PATH|FMT -->x<!-- END value:PATH|FMT -->        one scalar, ``PATH`` with ``/`` separators in the merged
                                                                      summary ``{phasevi: ..., iea: ..., overview: ...}``

An unknown table or value, an unbalanced or nested marker or a missing file is an error (exit 2) and no file is written;
text outside the markers is left byte-identical; a second run gives the same bytes.

Exit codes: 0 done (possibly with inputs reported missing), 2 unusable input or section error.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import os
import statistics
import sys
import tempfile
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_cost  # noqa: E402

CRITERION_PCT = 10.0                      # the +-10 % acceptance criterion of Section 2.1
ASM_EQUIVALENCE_PCT = 3.0                 # the ASM-against-ALM equivalence criterion set beforehand (Section 4)
ROTORS = (("iea34", "IEA 3.4 MW"), ("iea15", "IEA 15 MW"), ("iea22", "IEA 22 MW"))
CASES = (("alm_ring", "ALM, ring sampling"), ("alm_point", "ALM, point sampling (production)"))
REGIMES = ("attached", "transitional", "stalled")
STATIONS = ("0.30", "0.47", "0.63", "0.80", "0.95")      # the Phase VI stations of the c_n comparison
RANGE_LO, RANGE_HI = 0.30, 0.95           # r/R range of the Phase VI stations, used for every rotor
PV_PATTERNS = {"alm": ("alm-U", "-m20-r20"), "asm": ("asm-U", "-m20-r20")}
COLORS = {"numerical": "#4c78a8", "modelling": "#f58518", "experimental": "#54a24b", "reference": "#b279a2"}
MISSING = "n/a"


# ------------------------------------------------------------------------------------------------------ small helpers

def dig(node, path: str):
    """The value at the ``/``-separated ``path`` of nested dicts (list indexes are integers); ``None`` when absent."""
    for token in path.split("/"):
        try:
            node = node[int(token)] if isinstance(node, list) else node[token]
        except (KeyError, IndexError, ValueError, TypeError):
            return None
    return node


def num(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else None


def fmt(value, spec=".1f"):
    return MISSING if value is None else format(value, spec)


def cells_text(value):
    return MISSING if value is None else f"{value / 1.0e6:.2f} M"


def csv_number(value):
    return "" if value is None else f"{value:.6g}"


def read_csv(path: Path):
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def column(rows, prefix):
    """The key of ``rows[0]`` that starts with ``prefix`` (headers carry units and the mesh size)."""
    for key in (rows[0] if rows else {}):
        if key.startswith(prefix):
            return key
    return None


def to_float(text):
    try:
        return float(str(text).replace(",", "").strip())
    except ValueError:
        return None


class Notes:
    """Inputs found missing, printed at the end and never replaced by a number."""

    def __init__(self):
        self.items = []

    def add(self, what, detail=""):
        self.items.append(f"missing: {what}" + (f" ({detail})" if detail else ""))


class Writer:
    """Tables as ``NAME.md`` (bold caption, table) and ``NAME.csv``; figures as PNG."""

    def __init__(self, out: Path, tables_only: bool = False):
        self.out = out
        self.tables_only = tables_only
        self.written = []

    def table(self, name, caption, header, rows, csv_header=None, csv_rows=None):
        lines = [f"**{caption}**", "", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
        lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
        (self.out / f"{name}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        with (self.out / f"{name}.csv").open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh, lineterminator="\n")
            writer.writerow(csv_header or header)
            writer.writerows(csv_rows if csv_rows is not None else rows)
        self.written += [f"{name}.md", f"{name}.csv"]

    def figure(self, fig, name):
        if self.tables_only:
            plt.close(fig)
            return
        fig.savefig(self.out / f"{name}.png", dpi=140, bbox_inches="tight")
        plt.close(fig)
        self.written.append(f"{name}.png")


# ------------------------------------------------------------------------------------------------------------ inputs

def load_inputs(args, notes: Notes):
    pv_summary = json.loads((args.phasevi_dir / "summary.json").read_text(encoding="utf-8")) \
        if (args.phasevi_dir / "summary.json").is_file() else None
    iea_summary = json.loads((args.iea_dir / "summary.json").read_text(encoding="utf-8")) \
        if (args.iea_dir / "summary.json").is_file() else None
    return pv_summary, iea_summary


def read_blade_table(path: Path):
    """``[(r/R, chord [m])]`` of a tracked blade table (``#`` comment lines, header ``r_over_R,...,chord_m``).

    ``None`` when the file is absent or unusable (no header columns, an unparsable value, a short row, no station)."""
    if not path.is_file():
        return None
    rows, header = [], None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split(",")
        if header is None:
            header = cells
            if "r_over_R" not in header or "chord_m" not in header:
                return None
            continue
        try:
            rows.append((float(cells[header.index("r_over_R")]), float(cells[header.index("chord_m")])))
        except (ValueError, IndexError):          # an unparsable value or a short row: the table is unusable, not the run
            return None
    return rows or None


# --------------------------------------------------------------------------------------------------------------- X3

def analyse_scaling(args, pv_dir: Path, iea, notes: Notes):
    """``(summary, table rows, curves)``: projection width against chord and cell size (X3)."""
    summary, rows, curves = {}, [], {}
    stations = read_csv(pv_dir / "table_stations.csv")
    if stations:
        c_rr, c_chord = column(stations, "r/R"), column(stations, "chord [m]")
        c_cells, c_eps = column(stations, "chord / cell size"), column(stations, "projection width")
        points = [(to_float(r[c_rr]), to_float(r[c_chord]), to_float(r[c_cells]), to_float(r[c_eps])) for r in stations]
        points = [p for p in points if None not in p]
        eps = statistics.median(p[3] for p in points)
        stated = re.search(r"h = [^=]*= ([0-9.]+) m", c_cells or "")           # the exact cell size is in the column header
        h = float(stated.group(1)) if stated else statistics.median(p[1] / p[2] for p in points)
        eps_c = [p[3] / p[1] for p in points]
        cells = [p[1] / h for p in points]
        summary["pv"] = {"epsilon_m": eps, "h_m": h, "eps_over_h": eps / h, "eps_over_c_min": min(eps_c),
                         "eps_over_c_max": max(eps_c), "chord_cells_min": min(cells), "chord_cells_max": max(cells)}
        curves["pv"] = ("Phase VI (production definition)", [(p[0], p[3] / p[1], p[1] / h) for p in points])
        rows.append(("Phase VI (production definition)", f"{h:.3f}", f"{eps:.3f}", f"{eps / h:.1f}",
                     f"{min(eps_c):.2f} to {max(eps_c):.2f}", f"{min(cells):.2f} to {max(cells):.2f}", MISSING))
    else:
        notes.add("Phase VI station table", str(pv_dir / "table_stations.csv"))
    for key, name in ROTORS:
        block = dig(iea, f"multigeom/{key}/scaling") if iea else None
        if not block:
            notes.add(f"scaling of {name}", f"iea summary multigeom/{key}/scaling")
            continue
        h = num(block.get("h_m"))
        entries = []
        for tag in ("r075", "r090"):
            ec, chord = num(dig(block, f"epsilon_over_chord/{tag}")), num(dig(block, f"chord/{tag}"))
            if None not in (ec, chord):
                entries.append((ec, chord))
        if h is None or not entries:
            notes.add(f"scaling of {name}")
            continue
        eps = statistics.mean(ec * chord for ec, chord in entries)
        record = {"epsilon_m": eps, "h_m": h, "eps_over_h": eps / h}
        ring = num(dig(iea, "configuration/iea/sampling_radius_over_epsilon"))
        if ring is not None:
            record["ring_radius_m"] = ring * eps
        blade = read_blade_table(args.blade_tables[key])
        inside = [(rr, c) for rr, c in blade if RANGE_LO <= rr <= RANGE_HI] if blade else []
        tip_text = MISSING
        if inside:
            tip = max(blade)
            curves[key] = (name, [(rr, eps / c, c / h) for rr, c in blade])
        else:                                      # absent, unusable, or without a station in the Phase VI r/R range
            if blade or args.blade_tables[key].is_file() or key in args.blade_given:
                notes.add(f"blade table of {name}", str(args.blade_tables[key]))
            inside = [(0.75, entries[0][1]), (0.9, entries[1][1])] if len(entries) == 2 else [(0.75, entries[0][1])]
            tip = None
        eps_c = [eps / c for _, c in inside]
        cells = [c / h for _, c in inside]
        record.update({"eps_over_c_min": min(eps_c), "eps_over_c_max": max(eps_c),
                       "chord_cells_min": min(cells), "chord_cells_max": max(cells)})
        if tip:
            record["eps_over_c_tip"] = eps / tip[1]
            tip_text = f"{eps / tip[1]:.1f}"
        summary[key] = record
        rows.append((name, f"{h:.3f}", f"{eps:.3f}", f"{eps / h:.1f}", f"{min(eps_c):.2f} to {max(eps_c):.2f}",
                     f"{min(cells):.2f} to {max(cells):.2f}", tip_text))
    return summary, rows, curves


def write_scaling(w: Writer, rows, curves):
    w.table("scaling_regimes",
            f"Projection width against the chord and the cell size (r/R {RANGE_LO:.2f} to {RANGE_HI:.2f}; the last column is "
            "the tip chord of the blade table)",
            ("case", "h [m]", "epsilon [m]", "epsilon / h", "epsilon / c", "chord in cells", "epsilon / c at the tip chord"),
            rows,
            csv_header=("case", "h [m]", "epsilon [m]", "epsilon/h", "epsilon/c", "chord in cells", "epsilon/c at the tip"))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.0))
    for key in [k for k in ("pv", "iea34", "iea15", "iea22") if k in curves]:           # Phase VI, then the rotors in ascending size
        name, points = curves[key]
        style = {"marker": "o", "ms": 5} if key == "pv" else {"lw": 1.6}
        axes[0].plot([p[0] for p in points], [p[1] for p in points], label=name, **style)
        axes[1].plot([p[0] for p in points], [p[2] for p in points], label=name, **style)
    axes[0].axhline(1.0, color="0.5", ls="--", lw=0.8)
    axes[0].set_yscale("log")
    axes[0].set_ylabel(r"$\epsilon / c$")
    axes[1].set_ylabel("chord in cells, $c/h$")
    axes[1].axhline(1.0, color="0.5", ls="--", lw=0.8)
    for ax in axes:
        ax.set_xlabel("r/R")
        ax.set_xlim(0.0, 1.02)
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=8)
    fig.suptitle("Projection width against chord and cell size", y=1.0)
    w.figure(fig, "fig_epsilon_resolution")


# --------------------------------------------------------------------------------------------------------------- X2

def count_text(block):
    if not block or num(block.get("n")) is None or num(block.get("within")) is None:
        return MISSING
    return f"{int(block['within'])} of {int(block['n'])}"


def verdict_of(*blocks):
    """within / partly within / outside from the counts of power and thrust (rule: all, none, otherwise)."""
    within = sum(int(b["within"]) for b in blocks if b and num(b.get("within")) is not None)
    total = sum(int(b["n"]) for b in blocks if b and num(b.get("n")) is not None)
    if not total:
        return MISSING
    return "within" if within == total else ("outside" if within == 0 else "partly within")


def analyse_validity_pv(pv, pv_dir: Path, notes: Notes):
    """Rows of ``validity_phasevi`` and the validity scalars; the case rows of the validity map."""
    rows, summary = [], {}
    uncertainty = read_csv(pv_dir / "table_uncertainty.csv")
    speeds = {}
    if uncertainty:
        c_u, c_regime = column(uncertainty, "U ["), column(uncertainty, "regime")
        for r in uncertainty:
            speeds.setdefault(r[c_regime], set()).add(to_float(r[c_u]))
    else:
        notes.add("Phase VI uncertainty table", str(pv_dir / "table_uncertainty.csv"))
    for regime in REGIMES:
        head = dig(pv, f"headline/{regime}") or {}
        power, thrust, cn = head.get("power"), head.get("thrust"), head.get("cn")
        s = sorted(x for x in speeds.get(regime, ()) if x is not None)
        speed_text = MISSING if not s else (f"{s[0]:g}" if len(s) == 1 else f"{s[0]:g} to {s[-1]:g}")
        unc_p = dig(pv, f"uncertainty/{regime}/power")
        unc_t = dig(pv, f"uncertainty/{regime}/thrust")

        def within_unc(block):
            if not block or num(block.get("within_combined")) is None or num(block.get("n_combined")) is None:
                return MISSING
            return f"{int(block['within_combined'])} of {int(block['n_combined'])}"

        def span(block):
            if not block or num(block.get("min_error_pct")) is None or num(block.get("max_error_pct")) is None:
                return MISSING
            return f"{block['min_error_pct']:+.1f} to {block['max_error_pct']:+.1f}"

        rows.append((regime, speed_text, count_text(power), count_text(thrust),
                     fmt(num((power or {}).get("mean_error_pct")), "+.1f"), fmt(num((thrust or {}).get("mean_error_pct")), "+.1f"),
                     span(power), span(thrust), count_text(cn), within_unc(unc_p), within_unc(unc_t),
                     verdict_of(power, thrust)))
    for tag, regimes in (("cn_attached", ("attached",)), ("cn_5_10", ("attached", "transitional"))):
        for station in STATIONS:
            blocks = [dig(pv, f"cn_stats/{r}/{station}") for r in regimes]
            if all(b and num(b.get("within")) is not None and num(b.get("n")) is not None for b in blocks):
                summary.setdefault(tag, {})["r" + station.replace(".", "")] = {
                    "within": int(sum(b["within"] for b in blocks)), "n": int(sum(b["n"] for b in blocks))}
    attached = dig(pv, "headline/attached") or {}
    within = [num(dig(attached, f"{q}/within")) for q in ("power", "thrust")]
    total = [num(dig(attached, f"{q}/n")) for q in ("power", "thrust")]
    if None not in within + total:
        summary["pv_attached_within"] = int(sum(within))
        summary["pv_attached_n"] = int(sum(total))
    return rows, summary


def analyse_validity_iea(iea, notes: Notes):
    """``(rows, summary)``: the nine-row table and the thrust-position and excess-over-spread scalars."""
    rows, summary = [], {}
    tops = {"ring": [], "point": [], "asm": []}
    ratios = {"ring": [], "point": []}
    for key, name in ROTORS:
        block = dig(iea, f"multigeom/{key}") if iea else None
        if not block:
            notes.add(f"multigeom results of {name}", f"iea summary multigeom/{key}")
            continue
        cases = [(c, label) for c, label in CASES]
        cases.append(("asm_ring", "ASM (any sampling)" if block.get("asm_sampling_identical", True) else "ASM, ring sampling"))
        if not block.get("asm_sampling_identical", True):
            cases.append(("asm_point", "ASM, point sampling"))
        for case, label in cases:
            c = dig(block, f"cases/{case}")
            if not c or c.get("status", "complete") != "complete":
                notes.add(f"{name} {label}", f"case {case} not complete")
                rows.append((name, label, MISSING, MISSING, MISSING, MISSING, MISSING))
                continue
            top, bottom = num(c.get("cp_vs_olaf_top_pct")), num(c.get("cp_vs_olaf_bottom_pct"))
            ct_top, ct_bottom = num(c.get("ct_vs_olaf_top_pct")), num(c.get("ct_vs_olaf_bottom_pct"))
            if None in (ct_top, ct_bottom):
                position = MISSING
            else:
                position = "above" if ct_top > 0 else ("below" if ct_bottom < 0 else "inside")
            ratio = num(dig(c, "excess/cp_excess_over_spread"))
            rows.append((name, label, fmt(top, "+.1f"), fmt(bottom, "+.1f"), fmt(ratio, ".2f"), position, fmt(ct_top, "+.1f")))
            slot = {"alm_ring": "ring", "alm_point": "point", "asm_ring": "asm"}.get(case)
            if slot and ct_top is not None:
                tops[slot].append(ct_top)
            if slot in ratios and ratio is not None:
                ratios[slot].append(ratio)
    for slot, values in tops.items():
        if values:
            summary[f"ct_top_{slot}_min"], summary[f"ct_top_{slot}_max"] = min(values), max(values)
    for slot, values in ratios.items():
        if values:
            summary[f"excess_over_spread_{slot}_n"] = sum(v > 1.0 for v in values)
            summary["excess_over_spread_n_rotors"] = len(values)
    return rows, summary


def iea_range_position(block):
    """``above`` / ``below`` / ``inside`` / ``mixed`` of the rotors of a headline block, ``None`` when it cannot be told.

    The per-rotor convention of the validity table: above when over the top of the OLAF interval, below when under its
    bottom, inside otherwise.  The block gives the range over the rotors of the percentage over the top
    (``cp_top_*``) and over the bottom (``cp_bottom_*``) of the interval."""
    top_lo, top_hi = num(block.get("cp_top_min_pct")), num(block.get("cp_top_max_pct"))
    bottom_lo, bottom_hi = num(block.get("cp_bottom_min_pct")), num(block.get("cp_bottom_max_pct"))
    if top_lo is None or top_hi is None:
        return None
    if top_lo > 0:                                           # every rotor over the top: the bottom is not needed
        return "above"
    if bottom_lo is None or bottom_hi is None:
        return None
    if bottom_hi < 0:
        return "below"
    if top_hi <= 0 and bottom_lo >= 0:
        return "inside"
    return "mixed"


def analyse_regime_summary(pv, iea, validity_rows, notes: Notes):
    """The short regime table of the README: rows."""
    rows = []
    for regime, row in zip(REGIMES, validity_rows):
        speeds = row[1]
        rows.append((f"Phase VI, {regime}, {speeds} m/s", f"power {row[2]}, thrust {row[3]} within the criterion",
                     f"mean power error {row[4]} %, mean thrust error {row[5]} %", row[11]))
    head = dig(iea, "multigeom/headline") if iea else None
    if iea and not head:
        notes.add("IEA headline", "iea summary multigeom/headline")
    for slot, label, what in (("alm_point", "ALM point sampling (production)", "ALM point"), ("alm_ring", "ALM ring sampling", "ALM ring"),
                              ("asm", "ASM (any sampling)", "ASM")):
        if not head:
            continue
        block = head.get(slot) or {}
        position = iea_range_position(block)
        lo, hi = num(block.get("cp_top_min_pct")), num(block.get("cp_top_max_pct"))
        if position is None:
            notes.add(f"IEA headline of the {what}", f"iea summary multigeom/headline/{slot}: cp_top_* (and cp_bottom_* unless above)")
        result = (f"{fmt(lo)} to {fmt(hi)} % over the top of the OLAF interval" if None not in (lo, hi)
                  else f"{MISSING} over the top of the OLAF interval")
        rows.append((f"IEA 3.4, 15, 22 MW, power, {label}", result, "code-to-code; one mesh per rotor",
                     position or MISSING))
    return rows


def write_validity(w: Writer, pv_rows, iea_rows, summary_rows):
    w.table("validity_phasevi", "Phase VI against the measurement by regime (production definition, ALM)",
            ("regime", "speeds [m/s]", "power within", "thrust within", "mean power error [%]", "mean thrust error [%]",
             "power error range [%]", "thrust error range [%]", "c_n within", "power within k=1 uncertainty",
             "thrust within k=1 uncertainty", "verdict"),
            pv_rows)
    w.table("validity_iea", "IEA rotors against the OpenFAST/OLAF interval (20 revolutions, near-tip correction on; point sampling is the Phase VI production definition, ring sampling the IEA sampling)",
            ("turbine", "model", "C_P over OLAF top [%]", "C_P over OLAF bottom [%]", "C_P over the reference spread",
             "C_T against the OLAF interval", "C_T over OLAF top [%]"),
            iea_rows)
    w.table("regime_summary", "Validity at a glance (details in Table 4.1)",
            ("regime and quantity", "result", "reading", "verdict"), summary_rows)


def plot_validity_map(w: Writer, pv, pv_dir: Path, iea_rows, notes: Notes):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2), gridspec_kw={"width_ratios": [1, 1, 1.15]})
    uncertainty = read_csv(pv_dir / "table_uncertainty.csv")
    shading = {"attached": "#d9eadf", "transitional": "#f6ecd2", "stalled": "#f2d9d9"}
    if uncertainty:
        c = {k: column(uncertainty, p) for k, p in (("seq", "seq"), ("u", "U ["), ("regime", "regime"), ("dp", "dP ALM"),
                                                    ("pu", "P uncertainty"), ("dt", "dT ALM"), ("tu", "T uncertainty"))}
        for ax, (dkey, ukey, title) in zip(axes[:2], (("dp", "pu", "power"), ("dt", "tu", "thrust"))):
            for regime, color in shading.items():
                us = [to_float(r[c["u"]]) for r in uncertainty if r[c["regime"]] == regime]
                if us:
                    ax.axvspan(min(us) - 0.5, max(us) + 0.5, color=color, lw=0, label=regime)
            for seq, marker in (("S", "o"), ("H", "s")):
                sel = [r for r in uncertainty if r[c["seq"]] == seq]
                ax.errorbar([to_float(r[c["u"]]) for r in sel], [to_float(r[c[dkey]]) for r in sel],
                            yerr=[to_float(r[c[ukey]]) for r in sel], fmt=marker, capsize=3, ms=5, label=f"sequence {seq}")
            ax.axhspan(-CRITERION_PCT, CRITERION_PCT, color="none", ec="0.35", ls="--", lw=1.0)
            ax.axhline(0.0, color="0.3", lw=0.6)
            ax.set_xlabel("wind speed [m/s]")
            ax.set_ylabel(f"{title} error, ALM [%]")
            ax.set_title(f"Phase VI {title}: error and k=1 experimental uncertainty", fontsize=9)
            ax.grid(alpha=0.3)
        axes[0].legend(fontsize=7, loc="lower left")
    else:
        for ax in axes[:2]:
            ax.text(0.5, 0.5, "no uncertainty table", ha="center", transform=ax.transAxes)
    labels, tops, colors = [], [], []
    palette = {"ALM, ring sampling": "#4c78a8", "ALM, point sampling (production)": "#e45756", "ASM (any sampling)": "#72b7b2"}
    for row in iea_rows:
        value = to_float(row[2]) if row[2] != MISSING else None
        if value is None:
            continue
        labels.append(f"{row[0].replace('IEA ', '')}\n{row[1].split(',')[0].split(' (')[0]}{' ' + row[1].split(',')[1].strip().split(' ')[0] if ',' in row[1] else ''}")
        tops.append(value)
        colors.append(palette.get(row[1], "0.5"))
    axes[2].barh(range(len(tops)), tops, color=colors)
    axes[2].set_yticks(range(len(tops)))
    axes[2].set_yticklabels(labels, fontsize=7)
    axes[2].invert_yaxis()
    axes[2].axvline(CRITERION_PCT, color="0.35", ls="--", lw=1.0)
    axes[2].set_xlabel("C_P over the top of the OLAF interval [%]")
    axes[2].set_title("IEA rotors, code-to-code", fontsize=9)
    axes[2].grid(alpha=0.3, axis="x")
    fig.suptitle(f"Validity map; dashed: the +-{CRITERION_PCT:g} % criterion", y=1.0)
    w.figure(fig, "fig_validity_map")


# --------------------------------------------------------------------------------------------------------------- X1

def budget_rows(pv, iea, notes: Notes):
    """``[(id, scope, group, source, magnitude, unit, basis)]``; magnitude ``None`` when not assessed or missing."""
    def need(label, *values):
        if any(v is None for v in values):
            return False
        return True

    rows = []

    def add(key, scope, group, source, magnitude, unit, basis, paths=()):
        if magnitude is None and paths:
            basis = f"missing input: {', '.join(paths)}"
            notes.add(f"budget row {key}", ", ".join(paths))
        rows.append((key, scope, group, source, magnitude, unit, basis))

    p = lambda path: num(dig(pv, path)) if pv else None
    i = lambda path: num(dig(iea, path)) if iea else None
    # Phase VI, power error, percentage points
    a, b = p("history/window_earlier_max_dp_pct"), p("history/window_later_max_dp_pct")
    add("pv_window", "Phase VI", "numerical", "averaging window inside the production runs (earlier / later window)",
        max(a, b) if need("w", a, b) else None, "pp", "largest change of the power error between the production window and the two shifted windows",
        ("history/window_earlier_max_dp_pct", "history/window_later_max_dp_pct"))
    add("pv_window_shift", "Phase VI", "numerical", "window of the earlier matrix (revolutions 4 to 12) against the production window",
        p("windows/matrix_shift_max_pp"), "pp", "largest shift of the power error over the 12 compared cases; includes the start-up transient",
        ("windows/matrix_shift_max_pp",))
    add("pv_mesh", "Phase VI", "numerical", "mesh refinement", None, "pp", "not assessed: the production definition has one mesh")
    add("pv_timestep", "Phase VI", "numerical", "time step", None, "pp", "not assessed: the production definition has one time step")
    add("pv_epsilon", "Phase VI", "numerical", "projection width epsilon/h from 1 to 8 (earlier definition, 4 revolutions, unconverged)",
        p("projection/asm_dp_rise_pp"), "pp", "change of the ASM power error across the width study; the width is the mesh-imposed one, so this is a numerical term", ("projection/asm_dp_rise_pp",))
    n1, n2, n3 = p("neartip/rev4_12_min_pp"), p("neartip/rev4_12_max_pp"), p("neartip/s5_production_minus_v13_pp")
    add("pv_fcl", "Phase VI", "modelling", "near-tip correction F_Cl on / off, attached flow",
        max(abs(n1), abs(n2), abs(n3)) if need("f", n1, n2, n3) else None, "pp",
        "largest change of the power error (revolutions 4 to 12 and the production window at S5)",
        ("neartip/rev4_12_min_pp", "neartip/rev4_12_max_pp", "neartip/s5_production_minus_v13_pp"))
    add("pv_asm_alm", "Phase VI", "modelling", "ASM instead of ALM", p("asm_vs_alm/max_abs_power_pp"), "pp",
        "largest power-error difference over the 16 pairs", ("asm_vs_alm/max_abs_power_pp",))
    add("pv_repeatability", "Phase VI", "experimental", "repeatability of the 30-s records (attached, power)",
        p("uncertainty/attached/power/repeatability_max_pct"), "%", "largest file-to-file standard deviation",
        ("uncertainty/attached/power/repeatability_max_pct",))
    add("pv_blockage", "Phase VI", "experimental", "tunnel blockage bound (attached, power)", p("uncertainty/attached/power/blockage_pct"),
        "%", "AeroDyn-BEM sensitivity of power to the inflow, or the U^3 bound without it; the largest speed", ("uncertainty/attached/power/blockage_pct",))
    add("pv_sequence", "Phase VI", "experimental", "difference between sequences S and H (power)",
        p("uncertainty/sequence_difference/power_max_abs_pct"), "%", "largest |S - H| / mean; a second, non-independent proxy",
        ("uncertainty/sequence_difference/power_max_abs_pct",))
    # IEA, C_P, percent
    lo, hi, rng = i("multigeom/window_summary/cp_interval_pct_min"), i("multigeom/window_summary/cp_interval_pct_max"), i("multigeom/window_summary/cp_range_pct_max")
    add("iea_window", "IEA", "numerical", "window of the 2-revolution mean and Aitken asymptote (nine runs)",
        max(abs(lo), abs(hi), abs(rng)) if need("w", lo, hi, rng) else None, "%", "largest deviation of a window mean or of the asymptote from the reported mean",
        ("multigeom/window_summary/cp_interval_pct_min", "multigeom/window_summary/cp_interval_pct_max", "multigeom/window_summary/cp_range_pct_max"))
    step = i("mesh/step_pct/2")
    add("iea_mesh", "IEA", "numerical", "mesh screening, finest pair (revolution 4)", abs(step) if step is not None else None, "%",
        "change of C_P from the second finest to the finest mesh; the four meshes are not one family", ("mesh/step_pct/2",))
    dt = i("timestep/direct_pct")
    add("iea_timestep", "IEA", "numerical", "time step halved (one pair, one mesh)", abs(dt) if dt is not None else None, "%",
        "direct change of C_P", ("timestep/direct_pct",))
    cp_ds, cp_g = i("long_runs/t19_alm/cp"), i("long_runs/m3/cp")
    add("iea_tip", "IEA", "modelling", "Dag-Sorensen tip against Glauert tip (ALM, 20 revolutions)",
        abs((cp_ds / cp_g - 1.0) * 100.0) if need("t", cp_ds, cp_g) and cp_g else None, "%", "change of C_P, same mesh and time step",
        ("long_runs/t19_alm/cp", "long_runs/m3/cp"))
    fcl = i("multigeom/iea15/cases/alm_ring/cp_vs_t19_pct")
    add("iea_fcl", "IEA", "modelling", "near-tip correction F_Cl on / off (15 MW, ring sampling)", abs(fcl) if fcl is not None else None, "%",
        "change of C_P", ("multigeom/iea15/cases/alm_ring/cp_vs_t19_pct",))
    s_lo, s_hi = i("multigeom/headline/alm_point_over_ring/cp_min_pct"), i("multigeom/headline/alm_point_over_ring/cp_max_pct")
    add("iea_sampling", "IEA", "modelling", "point sampling instead of ring sampling (ALM)", abs(s_hi) if s_hi is not None else None, "%",
        f"change of C_P; {fmt(s_lo)} to {fmt(s_hi)} % over the three rotors" if need("s", s_lo, s_hi) else "",
        ("multigeom/headline/alm_point_over_ring/cp_max_pct",))
    r_lo, r_hi = i("multigeom/headline/asm_over_alm_ring/cp_min_pct"), i("multigeom/headline/asm_over_alm_ring/cp_max_pct")
    add("iea_asm_ring", "IEA", "modelling", "ASM over ALM, ring sampling", max(abs(r_lo), abs(r_hi)) if need("a", r_lo, r_hi) else None, "%",
        "largest change of C_P over the three rotors", ("multigeom/headline/asm_over_alm_ring/cp_min_pct", "multigeom/headline/asm_over_alm_ring/cp_max_pct"))
    q_lo, q_hi = i("multigeom/headline/asm_over_alm_point/cp_min_pct"), i("multigeom/headline/asm_over_alm_point/cp_max_pct")
    add("iea_asm_point", "IEA", "modelling", "ASM against ALM, point sampling", max(abs(q_lo), abs(q_hi)) if need("a", q_lo, q_hi) else None, "%",
        "largest change of C_P over the three rotors", ("multigeom/headline/asm_over_alm_point/cp_min_pct", "multigeom/headline/asm_over_alm_point/cp_max_pct"))
    ra = i("pairs/ra_over_m3/cp_pct")
    add("iea_ra", "IEA", "modelling", "rotational augmentation on (15 MW, Glauert tip)", abs(ra) if ra is not None else None, "%",
        "change of C_P", ("pairs/ra_over_m3/cp_pct",))
    spreads = [num(dig(iea, f"multigeom/{k}/spread/cp/spread_pct")) for k, _ in ROTORS] if iea else []
    widths = [num(dig(iea, f"multigeom/{k}/spread/cp/olaf_width_pct")) for k, _ in ROTORS] if iea else []
    spreads, widths = [v for v in spreads if v is not None], [v for v in widths if v is not None]
    add("iea_reference_spread", "IEA", "reference", "code-to-code spread of the references (OLAF, CCBlade, WISDEM)",
        max(spreads) if spreads else None, "%", "largest highest-to-lowest C_P spread over the three rotors",
        ("multigeom/*/spread/cp/spread_pct",))
    add("iea_olaf_width", "IEA", "reference", "width of the OLAF interval (reported, loads, force-integrated)",
        max(widths) if widths else None, "%", "largest interval width over the three rotors", ("multigeom/*/spread/cp/olaf_width_pct",))
    return rows


def write_budget(w: Writer, rows):
    md, csv_rows = [], []
    for key, scope, group, source, magnitude, unit, basis in rows:
        fraction = None if magnitude is None else magnitude / CRITERION_PCT
        md.append((scope, group, source, MISSING if magnitude is None else f"{magnitude:.2f}", unit,
                   MISSING if fraction is None else f"{fraction:.2f}", basis))
        csv_rows.append((key, scope, group, source, csv_number(magnitude), unit, csv_number(fraction), basis))
    w.table("budget", f"Sensitivity and uncertainty budget against the +-{CRITERION_PCT:g} % criterion "
            "(magnitudes in percentage points of the power error for Phase VI and in percent of C_P for the IEA rotors)",
            ("scope", "group", "source of variation", "magnitude", "unit", f"fraction of {CRITERION_PCT:g} %", "basis"), md,
            csv_header=("id", "scope", "group", "source", "magnitude", "unit", "fraction_of_criterion", "basis"), csv_rows=csv_rows)
    fig, axes = plt.subplots(1, 2, figsize=(14, 7.0))
    for ax, scope, title in ((axes[0], "Phase VI", "Phase VI: power error [pp]"), (axes[1], "IEA", "IEA rotors: C_P [%]")):
        items = [r for r in rows if r[1] == scope]
        assessed = sorted((r for r in items if r[4] is not None), key=lambda r: -r[4])
        open_items = [r for r in items if r[4] is None]
        ordered = assessed + open_items
        for position, r in enumerate(ordered):
            if r[4] is not None:
                ax.barh(position, r[4], color=COLORS[r[2]])
                ax.text(r[4] * 1.08, position, f"{r[4]:.2f}", va="center", fontsize=7,
                        bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8})
            else:
                ax.text(0.012, position, "not assessed", va="center", fontsize=7, color="0.4")
        ax.set_yticks(range(len(ordered)))
        ax.set_yticklabels([textwrap.fill(r[3], 46) for r in ordered], fontsize=7)
        ax.set_ylim(len(ordered) - 0.4, -0.6)
        ax.set_xscale("log")
        ax.set_xlim(0.01, 60)
        ax.set_xlabel("magnitude [% or pp], logarithmic", fontsize=8)
        ax.axvline(CRITERION_PCT, color="0.25", ls="--", lw=1.0)
        ax.set_title(title, fontsize=10)
        ax.grid(alpha=0.3, axis="x")
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in COLORS.values()]
    fig.legend(handles, list(COLORS), loc="lower center", ncol=4, fontsize=8, frameon=False)
    fig.suptitle(f"Sensitivity and uncertainty budget; dashed: the +-{CRITERION_PCT:g} % criterion", y=0.995)
    fig.subplots_adjust(wspace=0.95, bottom=0.1)
    w.figure(fig, "fig_budget")


# --------------------------------------------------------------------------------------------------------------- X0

COST_FIELDS = ("kind", "key", "model", "run", "steps", "nprocs", "cells", "clock_s", "revs", "core_h_per_rev", "s_per_step_per_mcell")


def collect_cost(args, pv_dir: Path, iea, notes: Notes):
    """Per-run cost records from the logs; ``None`` when no log option was given."""
    if args.phasevi_runs is None and not args.iea_runs and not args.olaf_logs:
        return None
    records = []
    if args.phasevi_runs is not None:
        setup = read_csv(pv_dir / "table_setup.csv")
        per_second = None
        if setup:
            c_item, c_val = column(setup, "item"), column(setup, "value")
            for r in setup:
                if r[c_item].startswith("end time"):
                    parts = [to_float(x) for x in r[c_val].split("/")]
                    if len(parts) == 2 and None not in parts and parts[0]:
                        per_second = parts[1] / parts[0]
        if per_second is None:
            notes.add("Phase VI revolutions per second", str(pv_dir / "table_setup.csv"))
        elif not args.phasevi_runs.is_dir():
            notes.add("Phase VI run directory", str(args.phasevi_runs))
        else:
            for model, (prefix, suffix) in PV_PATTERNS.items():
                for case in sorted(p for p in args.phasevi_runs.iterdir() if p.is_dir() and p.name.startswith(prefix) and p.name.endswith(suffix)):
                    rec = run_cost.run_record(case)
                    if rec is None:
                        notes.add(f"Phase VI log of {case.name}")
                        continue
                    c = run_cost.cost(rec, rec["t_last"] * per_second)
                    records.append(("pv", "pv", model, case.name, c))
    for key, name in ROTORS:
        root = args.iea_runs.get(key)
        block = dig(iea, f"multigeom/{key}") if iea else None
        if root is None or not block:
            continue
        rpm = num(dig(block, "rotor/rpm"))
        for case, _ in CASES + (("asm_ring", ""), ("asm_point", "")):
            directory = dig(block, f"cases/{case}/dir")
            if not directory or not rpm:
                continue
            rec = run_cost.run_record(root / directory)
            if rec is None:
                notes.add(f"{name} log of {directory}", str(root / directory))
                continue
            records.append(("iea", key, case, directory, run_cost.cost(rec, rec["t_last"] * rpm / 60.0)))
    for key, path in sorted(args.olaf_logs.items()):
        rpm = num(dig(iea, f"multigeom/{key}/rotor/rpm")) if iea else None
        rec = run_cost.read_openfast_log(path)
        if rec is None or not rpm:
            notes.add(f"OpenFAST log of {key}", str(path))
            continue
        revs = rec["simulated_s"] * rpm / 60.0
        records.append(("olaf", key, "olaf", Path(path).name,
                        {"steps": None, "nprocs": 1, "cells": None, "clock_s": rec["real_s"], "revs": revs,
                         "core_h_per_rev": rec["cpu_s"] / 3600.0 / revs, "s_per_step_per_mcell": None}))
    return records


def cost_rows_from_records(records):
    out = []
    for kind, key, model, run, c in records:
        out.append({"kind": kind, "key": key, "model": model, "run": run, "steps": c["steps"] if c["steps"] is not None else "",
                    "nprocs": c["nprocs"], "cells": c["cells"] if c["cells"] is not None else "",
                    "clock_s": csv_number(float(c["clock_s"])), "revs": csv_number(c["revs"]),
                    "core_h_per_rev": csv_number(c["core_h_per_rev"]), "s_per_step_per_mcell": csv_number(c["s_per_step_per_mcell"])})
    return out


def analyse_cost(rows):
    """``(summary, table rows)`` from per-run record rows (as read back from ``run_cost.csv``)."""
    f = lambda r, k: to_float(r[k]) if r[k] != "" else None
    summary, table = {}, []
    for model, label in (("alm", "ALM"), ("asm", "ASM")):
        runs = [r for r in rows if r["kind"] == "pv" and r["model"] == model]
        if not runs:
            continue
        per_rev = [f(r, "core_h_per_rev") for r in runs]
        per_cell = [v for v in (f(r, "s_per_step_per_mcell") for r in runs) if v is not None]
        cells = [v for v in (f(r, "cells") for r in runs) if v is not None]
        block = {"n_runs": len(runs), "core_h_per_rev_median": statistics.median(per_rev), "core_h_per_rev_min": min(per_rev),
                 "core_h_per_rev_max": max(per_rev), "nprocs_median": statistics.median(f(r, "nprocs") for r in runs),
                 "wall_h_median": statistics.median(f(r, "clock_s") / 3600.0 for r in runs),
                 "core_h_total": sum(f(r, "core_h_per_rev") * f(r, "revs") for r in runs)}
        if per_cell:
            block["s_per_step_per_mcell_median"] = statistics.median(per_cell)
        if cells:
            block["cells"] = int(statistics.median(cells))
        summary.setdefault("pv", {})[model] = block
        table.append((f"Phase VI {label}, {len(runs)} runs", cells_text(block.get("cells")), f"{block['nprocs_median']:.0f}",
                      f"{block['core_h_per_rev_median']:.1f} ({block['core_h_per_rev_min']:.1f} to {block['core_h_per_rev_max']:.1f})",
                      fmt(block.get("s_per_step_per_mcell_median"), ".2f"), f"{block['wall_h_median']:.1f}"))
    if "alm" in summary.get("pv", {}) and "asm" in summary["pv"]:
        summary["pv"]["asm_over_alm_median"] = summary["pv"]["asm"]["core_h_per_rev_median"] / summary["pv"]["alm"]["core_h_per_rev_median"]
    labels = dict(CASES)
    labels.update({"asm_ring": "ASM, ring sampling", "asm_point": "ASM, point sampling"})
    for key, name in ROTORS:
        for r in (r for r in rows if r["kind"] == "iea" and r["key"] == key):
            cells = f(r, "cells")
            summary.setdefault(key, {})[r["model"]] = {
                "core_h_per_rev": f(r, "core_h_per_rev"), "cells": int(cells) if cells else None, "nprocs": int(f(r, "nprocs")),
                "wall_h": f(r, "clock_s") / 3600.0, "s_per_step_per_mcell": f(r, "s_per_step_per_mcell")}
            table.append((f"{name}, {labels[r['model']]}", cells_text(cells), f"{f(r, 'nprocs'):.0f}",
                          f"{f(r, 'core_h_per_rev'):.1f}", fmt(f(r, "s_per_step_per_mcell"), ".2f"), f"{f(r, 'clock_s') / 3600.0:.1f}"))
    for r in sorted((r for r in rows if r["kind"] == "olaf"), key=lambda r: [k for k, _ in ROTORS].index(r["key"])):
        summary.setdefault("olaf", {})[r["key"]] = {"core_h_per_rev": f(r, "core_h_per_rev"), "wall_h": f(r, "clock_s") / 3600.0}
        name = dict(ROTORS)[r["key"]]
        table.append((f"{name}, OpenFAST OLAF (one core)", MISSING, "1", f"{f(r, 'core_h_per_rev'):.2f}", MISSING,
                      f"{f(r, 'clock_s') / 3600.0:.1f}"))
    ratios = {}
    for key, _ in ROTORS:
        alm, olaf = dig(summary, f"{key}/alm_point/core_h_per_rev"), dig(summary, f"olaf/{key}/core_h_per_rev")
        if alm is not None and olaf:
            ratios[key] = alm / olaf
    if ratios:
        ratios["min"], ratios["max"] = min(ratios.values()), max(ratios.values())
        summary["alm_point_over_olaf"] = ratios
    return summary, table


def write_cost(w: Writer, rows, table, summary):
    w.written.append("run_cost.csv")                  # the record file itself is written by main (merged, atomically)
    w.table("cost", "Solver cost per revolution of the production runs",
            ("run", "cells", "ranks", "core-h per revolution", "wall s per step per Mcell", "wall h"), table)
    entries = []
    pv = summary.get("pv", {})
    for model, label in (("alm", "Phase VI ALM"), ("asm", "Phase VI ASM")):
        if model in pv:
            entries.append((label, pv[model]["core_h_per_rev_median"], "#4c78a8" if model == "alm" else "#72b7b2"))
    for key, name in ROTORS:
        for case, label, color in (("alm_ring", "ALM ring", "#4c78a8"), ("alm_point", "ALM point", "#e45756"), ("asm_ring", "ASM", "#72b7b2")):
            value = dig(summary, f"{key}/{case}/core_h_per_rev")
            if value is not None:
                entries.append((f"{name.replace('IEA ', '')} {label}", value, color))
        olaf = dig(summary, f"olaf/{key}/core_h_per_rev")
        if olaf is not None:
            entries.append((f"{name.replace('IEA ', '')} OLAF", olaf, "#b279a2"))
    fig, ax = plt.subplots(figsize=(8, 0.32 * len(entries) + 1.6))
    ax.barh(range(len(entries)), [e[1] for e in entries], color=[e[2] for e in entries])
    ax.set_yticks(range(len(entries)))
    ax.set_yticklabels([e[0] for e in entries], fontsize=8)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlabel("core-hours per revolution")
    ax.grid(alpha=0.3, axis="x")
    ax.set_title("Solver cost per revolution", fontsize=10)
    w.figure(fig, "fig_cost")


COST_IDENTITY = ("kind", "key", "model", "run")    # the columns a record row cannot be merged or read without


def read_cost_record(path: Path):
    """The record rows with every ``COST_FIELDS`` column: a column an older record lacks reads as empty (not computed).

    A record without one of the ``COST_IDENTITY`` columns cannot be merged by run key and is a ``SectionError``.
    """
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        lacking = [f for f in COST_IDENTITY if f not in header]
        if lacking:
            raise SectionError(f"cost record {path} has no column {', '.join(map(repr, lacking))}; "
                               "it cannot be merged by run key (fix or move the file)")
        return [{f: row.get(f) or "" for f in COST_FIELDS} for row in reader]


def run_key(row):
    """What identifies a run in the record: Phase VI runs by case directory, IEA and OLAF runs by rotor and case."""
    return (row["kind"], row["key"], row["model"], row["run"] if row["kind"] == "pv" else "")


def merge_cost_rows(earlier, new):
    """The earlier record with the new rows merged in by run key (a new row wins); runs only in the earlier record stay."""
    merged = {run_key(r): r for r in earlier}
    for row in new:
        merged[run_key(row)] = row                 # an existing key keeps its position, a new one is appended
    return list(merged.values())


def current_umask() -> int:
    mask = os.umask(0)
    os.umask(mask)
    return mask


def write_cost_record(path: Path, rows):
    """Write the record to a temporary file beside ``path`` and replace ``path`` with it: never a half-written record."""
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=COST_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(temporary, 0o666 & ~current_umask())       # mkstemp creates 0600; give the mode a plain open() would
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


# ----------------------------------------------------------------------------------------------------- sections

def analyse_asm_breach(iea, notes: Notes) -> dict:
    """The rotors on which the ASM differs from the ALM by more than the equivalence criterion, per sampling.

    Read from the per-rotor contrasts ``multigeom/<rotor>/contrasts/asm_over_alm_{point,ring}/cp_pct`` so that the
    prose attribution ("at 3.4 MW") is generated next to the generated range; the rotor names are language-neutral
    ("3.4 MW, 15 MW") so that the English and Spanish blocks stay identical.
    """
    out = {"criterion_pct": ASM_EQUIVALENCE_PCT}
    for sampling in ("point", "ring"):
        names = []
        for key, label in ROTORS:
            path = f"multigeom/{key}/contrasts/asm_over_alm_{sampling}/cp_pct"
            value = num(dig(iea, path)) if iea else None
            if value is None:
                notes.add(f"ASM against ALM, {sampling} sampling, {label}", f"iea summary {path}")
            elif abs(value) > ASM_EQUIVALENCE_PCT:
                names.append(label.removeprefix("IEA "))
        out[f"{sampling}_rotors"] = ", ".join(names) if names else MISSING
        out[f"n_{sampling}"] = len(names)
    return out


class SectionError(Exception):
    """A problem with a section file or one of its markers (reported, nothing written)."""


MARKER = re.compile(r"<!-- (BEGIN|END) (table|value):(.+?) -->")


def resolve_value(summary, spec: str) -> str:
    path, _, spec_fmt = spec.partition("|")
    node = summary
    for token in path.split("/"):
        try:
            node = node[int(token)] if isinstance(node, list) else node[token]
        except (KeyError, IndexError, ValueError, TypeError):
            raise SectionError(f"unknown value path {path!r} (no {token!r} in the merged summary)") from None
    if isinstance(node, (dict, list)):
        raise SectionError(f"value path {path!r} is not a scalar")
    try:
        return format(node, spec_fmt) if spec_fmt else str(node)
    except (ValueError, TypeError) as error:
        raise SectionError(f"value {path!r} cannot be formatted with {spec_fmt!r}: {error}") from None


def table_block(out: Path, name: str, label: str = "") -> str:
    if not re.fullmatch(r"\w+", name) or not (out / f"{name}.md").is_file():
        known = sorted(p.stem for p in out.glob("*.md"))
        raise SectionError(f"unknown table {name!r}; generated tables: {', '.join(known)}")
    body = (out / f"{name}.md").read_text(encoding="utf-8")
    if label:
        if not body.startswith("**"):
            raise SectionError(f"table {name!r} has no caption to number")
        body = f"**{label}. {body[2:]}"
    return f"{body}\n*Source: `figures/overview/{name}.csv`.*\n"


def render_section(path: Path, out: Path, summary: dict):
    if not path.is_file():
        raise SectionError(f"section file {path} does not exist")
    text = path.read_bytes().decode("utf-8")
    pieces, cursor, count = [], 0, 0
    markers = list(MARKER.finditer(text))
    index = 0
    while index < len(markers):
        begin = markers[index]
        if begin.group(1) != "BEGIN":
            raise SectionError(f"unbalanced marker: {begin.group(0)} at character {begin.start()} has no BEGIN")
        end = markers[index + 1] if index + 1 < len(markers) else None
        if end is None or end.group(1) != "END" or end.group(2) != begin.group(2) or end.group(3) != begin.group(3):
            raise SectionError(f"unbalanced marker: {begin.group(0)} at character {begin.start()} is not "
                               "closed by its own END marker (nesting is not allowed)")
        kind, name = begin.group(2), begin.group(3)
        if kind == "table":
            table_name, _, label = name.partition("|")
            replacement = f"{begin.group(0)}\n{table_block(out, table_name, label.strip())}{end.group(0)}"
        else:
            replacement = f"{begin.group(0)}{resolve_value(summary, name)}{end.group(0)}"
        pieces += [text[cursor:begin.start()], replacement]
        cursor, count, index = end.end(), count + 1, index + 2
    pieces.append(text[cursor:])
    return "".join(pieces), count


def update_sections(paths, out: Path, summary: dict):
    """Refresh every file or none: all are rendered first, then all are written."""
    rendered = []
    for path in paths:
        try:
            rendered.append((path, *render_section(path, out, summary)))
        except SectionError as error:
            raise SectionError(f"{path}: {error}") from None
    for path, text, _ in rendered:
        path.write_bytes(text.encode("utf-8"))
    return [(path, count) for path, _, count in rendered]


# ------------------------------------------------------------------------------------------------------------ main

def key_value(text: str):
    key, sep, value = text.partition("=")
    if not sep or not key or not value:
        raise argparse.ArgumentTypeError(f"expected KEY=PATH, got {text!r}")
    return key, Path(value)


def build_parser():
    validation = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--phasevi-dir", required=True, type=Path, help="figures/phasevi of the Phase VI generator")
    parser.add_argument("--iea-dir", required=True, type=Path, help="figures/iea of the IEA generator")
    parser.add_argument("--out", required=True, type=Path, help="output directory (figures/overview)")
    parser.add_argument("--blade-table", type=key_value, action="append", default=[],
                        help="KEY=PATH of the blade table of iea34, iea15 or iea22 "
                             f"(default {validation}/iea<NN>mw/data/iea<NN>mw_blade.csv)")
    parser.add_argument("--phasevi-runs", type=Path, default=None, help="Phase VI production matrix (cost table only)")
    parser.add_argument("--iea-runs", type=key_value, action="append", default=[],
                        help="KEY=DIR holding the 20-revolution case directories of iea34, iea15 or iea22 (cost table only)")
    parser.add_argument("--olaf-log", type=key_value, action="append", default=[],
                        help="KEY=PATH of the OpenFAST OLAF run.log of a rotor (cost table only)")
    parser.add_argument("--update-section", type=Path, action="append", default=[],
                        help="Markdown file whose table:NAME / value:PATH|FMT blocks are refreshed in place (all or none written)")
    parser.add_argument("--tables-only", action="store_true", help="write the tables and summary.json, skip every figure")
    parser.set_defaults(validation=validation)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    for option, path in (("--phasevi-dir", args.phasevi_dir), ("--iea-dir", args.iea_dir)):
        if not path.is_dir():
            print(f"error: {option} {path} is not a directory", file=sys.stderr)
            return 2
    for section in args.update_section:
        if not section.is_file():
            print(f"error: --update-section: section file {section} does not exist", file=sys.stderr)
            return 2
    args.blade_tables = {key: args.validation / f"{key}mw" / "data" / f"{key}mw_blade.csv" for key, _ in ROTORS}
    args.blade_given = {key for key, _ in args.blade_table}
    for key, path in args.blade_table:
        if key not in args.blade_tables:
            print(f"error: --blade-table: unknown rotor key {key!r}", file=sys.stderr)
            return 2
        args.blade_tables[key] = path
    for option, pairs in (("--iea-runs", args.iea_runs), ("--olaf-log", args.olaf_log)):
        seen = set()
        for key, _ in pairs:
            if key not in dict(ROTORS):
                print(f"error: {option}: unknown rotor key {key!r}", file=sys.stderr)
                return 2
            if key in seen:                                 # two runs of one rotor would collapse to one record row
                print(f"error: {option}: rotor key {key!r} given twice", file=sys.stderr)
                return 2
            seen.add(key)
    args.iea_runs, args.olaf_logs = dict(args.iea_runs), dict(args.olaf_log)

    notes = Notes()
    pv, iea = load_inputs(args, notes)
    if pv is None:
        notes.add("Phase VI summary", str(args.phasevi_dir / "summary.json"))
    if iea is None:
        notes.add("IEA summary", str(args.iea_dir / "summary.json"))
    args.out.mkdir(parents=True, exist_ok=True)
    w = Writer(args.out, args.tables_only)
    overview = {"criterion_pct": CRITERION_PCT}

    scaling, scaling_rows, curves = analyse_scaling(args, args.phasevi_dir, iea, notes)
    if scaling_rows:
        write_scaling(w, scaling_rows, curves)
        overview["scaling"] = scaling
    pv_rows, validity = analyse_validity_pv(pv, args.phasevi_dir, notes)
    iea_rows, iea_validity = analyse_validity_iea(iea, notes)
    validity.update(iea_validity)
    write_validity(w, pv_rows, iea_rows, analyse_regime_summary(pv, iea, pv_rows, notes))
    plot_validity_map(w, pv, args.phasevi_dir, iea_rows, notes)
    overview["validity"] = validity
    rows = budget_rows(pv, iea, notes)
    write_budget(w, rows)
    overview["asm_breach"] = analyse_asm_breach(iea, notes)
    overview["budget"] = {r[0]: {"magnitude": r[4], "unit": r[5], "group": r[2]} for r in rows if r[4] is not None}

    records = collect_cost(args, args.phasevi_dir, iea, notes)
    cost_csv = args.out / "run_cost.csv"
    try:
        earlier = read_cost_record(cost_csv) if cost_csv.is_file() else []
    except SectionError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if records:                                                              # the record never shrinks: new rows are merged in
        write_cost_record(cost_csv, merge_cost_rows(earlier, cost_rows_from_records(records)))
        cost_rows = read_cost_record(cost_csv)                               # round trip: tables come from the record file
    elif records is not None:                                                # log options given, no log found
        cost_rows = earlier
        notes.add("run logs for the cost table", f"none found; the earlier run_cost.csv is kept: {cost_csv}" if earlier
                  else "none found and no earlier run_cost.csv, cost not computed")
    elif earlier:
        cost_rows = earlier
        print(f"cost: no run logs given, using the record {cost_csv}")
    else:
        cost_rows = []
        print("cost: not computed, no run logs given (--phasevi-runs, --iea-runs, --olaf-log) and no earlier run_cost.csv")
    if cost_rows:
        cost_summary, cost_table = analyse_cost(cost_rows)
        write_cost(w, cost_rows, cost_table, cost_summary)
        overview["cost"] = cost_summary

    (args.out / "summary.json").write_text(json.dumps({"overview": overview}, indent=2, sort_keys=True), encoding="utf-8")
    print(f"wrote {len(w.written) + 1} files to {args.out}")
    if args.update_section:
        merged = {"phasevi": pv or {}, "iea": iea or {}, "overview": overview}
        try:
            done = update_sections(args.update_section, args.out, merged)
        except SectionError as error:
            print(f"error: --update-section {error}", file=sys.stderr)
            return 2
        for path, count in done:
            print(f"updated {count} block(s) in {path}")
    for item in notes.items:
        print(item)
    return 0


if __name__ == "__main__":
    sys.exit(main())
