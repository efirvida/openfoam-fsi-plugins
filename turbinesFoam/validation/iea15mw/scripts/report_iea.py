#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Figures and tables of the IEA 15-240-RWT / IEA 22-280-RWT / IEA 3.4-130-RWT report section.

Builds, from retained run outputs and committed reference stores, every figure
(PNG) and table (Markdown + CSV) quoted in
``docs/validation-report/03-iea-numerical.md`` (Section 3 of the report) and in
``docs/validation-report/appendix-c-iea.md`` (App. C).  It computes nothing the repository
does not already own: the spanwise reader, the rotor integration, the reference
store and the frame rotation are those of ``compare_spanwise.py``; the revolution
reader (resumed runs split their history) is ``validation/tools/rev_history.py``.

Usage:
    report_iea.py --data-root turbinesFoam/validation/iea15mw \
        --out docs/validation-report/figures/iea/
    report_iea.py --data-root DIR --out DIR --t19-root DIR --iea22-root DIR
    report_iea.py --data-root DIR --out DIR --store FILE
    report_iea.py --data-root DIR --out DIR --iea22-root DIR --iea34-root DIR --v14-iea15 DIR

Inputs under ``--data-root`` (read-only; the generator never writes there):

    data/iea15mw_blade.csv, data/polars/polar_NN.dat      geometry and polars
    analysis/spanwise-references.csv                      CCBlade / OLAF store (or ``--store``)
    reference/olaf-15rev/{rotor_summary,spanwise_olaf,spanwise_bem}.csv
    runs/<run>/{system,postProcessing}                    CFD runs (catalogue below)

``--store`` (default ``<data-root>/analysis/spanwise-references.csv``) names the
reference store explicitly, for a data root whose copy of the store is not the
tracked one under review; a file that does not exist is an input error (exit 2).

``--t19-root`` (default ``<data-root>/runs-t19``) holds the fresh 20-revolution
ALM/ASM pair; ``--iea22-root`` (default ``<data-root>/../iea22mw``) holds the
IEA-22 analysis files and, under ``--iea22-runs`` (default ``<iea22-root>/runs``),
the ALM run and the OpenFAST metrics.  A dataset that is not on disk is reported
in ``data_availability.md`` and skipped; no number is ever substituted.

Multi-geometry check (validation report T17, S10): the v1.4 cases of the three rotors, ALM and ASM, ring and point
velocity sampling, 20 revolutions each, are read from ``--v14-iea15`` (default ``<data-root>/runs-v14``;
``20rev-{alm,asm}-v14`` and ``20rev-{alm,asm}-point-v14``), ``--v14-iea22`` (default ``<iea22-root>/runs-v14``) and
``--v14-iea34`` (default ``<iea34-root>/runs-v14``; ``--iea34-root`` defaults to ``<data-root>/../iea34mw``,
``--iea34-runs`` to ``<iea34-root>/runs``, where the OLAF reference ``iea34mw-olaf-dp/metrics.json`` is read);
the last two are ``20rev-{alm,asm}-{ring,point}``.  Each rotor is compared with its own numerical references at its
operating point (OpenFAST BEM and OLAF, CCBlade, WISDEM; the 15 MW ones are those of ``--data-root``).  The step
writes ``multigeom_{rotor,references,contrasts,convergence,cases}`` and Fig. ``fig13_multigeom_rev_history`` /
``fig14_multigeom_rotor``, and the ``multigeom`` key of ``summary.json``.  A case that has not reached 20 revolutions
is *pending* and a case that is not on disk is *missing*: neither carries a number, and a plain rerun after the case
finishes fills it in.  With none of the three v1.4 directories on disk the step does not run and every other output
is unchanged.  An explicit ``--v14-*`` that is not a directory is an input error (exit 2).

Analyses on the same multi-geometry cases (validation report T20a; existing data only, nothing is simulated):

* I2 ``multigeom_window``: the C_P and C_T means of three consecutive ``--revs``-revolution windows ending at the last
  complete revolution, their range, the Aitken gap and the uncertainty interval they span (the error bars of Fig. 3.6);
* I3 ``multigeom_excess``, ``multigeom_spread``, ``multigeom_closure``: the excess over the top of all references in units
  of their spread, C_P/C_T, and the closure of each code (reported / from its loads / force-integrated from the OLAF
  blade-node forces ``spanwise.csv`` of ``--iea22-runs`` / ``--iea34-runs`` and the blade tables ``data/ieaNNmw_blade.csv``);
* D5 the OLAF interval of every rotor spans the same provenance set (reported, from the code's loads, force-integrated),
  so the force-integrated value of the 3.4 and 22 MW rotors enters ``references`` and the intervals; ``summary["multigeom"]
  ["headline"]`` holds the range over the three rotors of the C_P excess over the top and the bottom of the OLAF interval;
* an optional input that is present but unreadable or incomplete (OLAF ``metrics.json`` or ``spanwise.csv``, a blade or CCBlade
  table) is skipped with a *missing* note in ``data_availability``, like an absent one;
* the body of Section 3 shows ``reference_interval_brief`` (the intervals only) and ``model_pairs_main`` (the blade-model and
  tip-treatment pairs); the full tables ``reference_interval`` and ``model_pairs`` are in App. C.  ``iea22_rotor`` names the
  coefficients AeroDyn itself reports 'reported', as the reference tables do;
* I4 the nine distinct runs: the ASM ring and point cases are one row ('any sampling') when their ``turbine.csv`` histories
  are byte-identical, else two rows (summary key ``asm_sampling_identical``, ``n_distinct_runs``);
* I5 ``multigeom_scaling``: TSR, solidity, chord in cells and epsilon/c at r/R 0.75 and 0.9 next to the C_P excesses (n = 3).

A sub-analysis whose input is not on disk is skipped (cells n/a, a *missing* line in ``data_availability``); no number is
substituted.

Output: ``<out>/*.png``, ``<out>/*.md``, ``<out>/*.csv`` and ``<out>/summary.json``
(every scalar quoted by the report).  The asm-mesh arm is out of scope and is
neither read nor plotted.

``--update-section FILE`` (repeatable: the section and its appendix) refreshes, in place, the blocks
of a Markdown file that the generator owns, so the text of the report never holds a hand-copied number:

    <!-- BEGIN table:NAME -->  ...  <!-- END table:NAME -->       the generated table NAME.md (caption,
                                                                  table, closing line)
    <!-- BEGIN table:NAME|Table 3.4 --> ... <!-- END table:NAME|Table 3.4 -->
                                                                  the same, with the author's number
                                                                  leading the caption ("Table 3.4. ...")
    <!-- BEGIN value:PATH|FMT -->x<!-- END value:PATH|FMT -->    one scalar of summary.json, PATH given
                                                                  with "/" separators (list indexes are
                                                                  integers), FMT a Python format spec

The closing line of a table block is ``Source: figures/iea/NAME.csv`` in a file whose name starts with
``appendix`` and ``Provenance: App. C.1`` in any other file (the body points to the appendix).
Everything outside the markers is left byte-identical.  An unknown table or value, an unbalanced,
nested or mismatched marker, or a missing file is an error (exit 2) and NO file is written.
Running it twice gives the same bytes.

Exit codes: 0 done (possibly with datasets reported missing), 2 unusable input or section error.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import compare_spanwise as cs  # noqa: E402
import rev_history as rh  # noqa: E402

RHO = cs.RHO
V_RATED = cs.V_RATED
RPM_RATED = cs.RPM_RATED
ROTOR_RADIUS = cs.ROTOR_RADIUS
N_BLADES = cs.N_BLADES
OMEGA = RPM_RATED * 2.0 * math.pi / 60.0
TSR_RATED = OMEGA * ROTOR_RADIUS / V_RATED
AREA = math.pi * ROTOR_RADIUS**2
Q_DYN = 0.5 * RHO * AREA * V_RATED**2          # thrust normaliser [N]
P_DYN = Q_DYN * V_RATED                        # power normaliser [W]

#: Provisional acceptance band of the rated C_P set in the Model Definition before the IEA runs.
PROVISIONAL_BAND = (0.476, 0.546)

#: The production definition of the report, quoted from §1.2 (Table 1.2) and §2.3 of the report (the Phase VI
#: column of the configuration table); these are not read from any run and are updated with those sections.
PHASE_VI_DEFINITION = {
    "velocity sampling": "point at the element",
    "tip and root treatment": "Dag-Sorensen tip correction on, Glauert tip factor off; Glauert root (hub-loss) factor on",
    "near-tip correction F_Cl": "Trigaux virtual camber, 3-D kernel, sigma = c/4, on",
    "projection width": "epsilon = 2 m_f h with m_f = 1 (ALM: not below c/4), epsilon/c of order 1 or more along the blade",
    "time step": "fixed dt = 1 ms, 835 steps per revolution; the tip moves 0.0378 m per step against h = 0.3143 m",
    "mesh": "one mesh (D/32, h = 0.3143 m), 6.67 M cells",
    "solver and inflow": "URANS, kOmegaSST; uniform inflow; rotor only (no tower, no nacelle)",
    "averaging": "revolutions 12-20",
    "switched off": "dynamic stall, rotational augmentation, added mass",
}

#: Platform rule of ``generate_case.delta_t()``: dt = 0.95 * finest cell / tip speed.
DT_RULE = 0.95

BANDS = ((0.1, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.0))
POOLED = (0.3, 0.9)

PALETTE = {
    "alm": "#1f77b4", "asm": "#d62728", "glauert": "#2ca02c", "olaf": "#000000",
    "ccblade": "#7f7f7f", "bem": "#9467bd", "wisdem": "#8c564b", "ra": "#ff7f0e",
}


@dataclass(frozen=True)
class Run:
    key: str
    label: str
    root: str            # "runs" or "t19"
    subdir: str
    model: str           # ALM / ASM
    span_time: str = "0"  # timeName folder holding the element CSVs of the plateau
    max_rev: int | None = None
    note: str = ""
    library: str = "current"  # library the run was made with (provenance, App. C.1)


EARLIER = "earlier (before the 2026-10-09 hub-loss change)"

#: Descriptive labels are the only run names of the report body; the map to the run
#: directories is the ``label_map`` table (App. C.1).  No label names a directory,
#: a mesh level (L2) or a campaign tag.
CATALOGUE = (
    Run("m0", "mesh M0 (uniform D/32)", "runs", "iea15mw-screen-m0-coarse", "ALM", library=EARLIER),
    Run("m1", "mesh M1 (uniform D/48)", "runs", "iea15mw-screen-m1-medium", "ALM", library=EARLIER),
    Run("m2", "mesh M2 (uniform D/64)", "runs", "iea15mw-screen-m2-fine", "ALM", library=EARLIER),
    Run("m3", "ALM, Glauert tip, 20 rev", "runs", "iea15mw-screen-m3-l2", "ALM",
        span_time="31.9209", max_rev=20, library=EARLIER,
        note="revs 1-20 at dt; revs 21-25 are the dt/2 continuation; revs 1-4 are also mesh M3 of the screening"),
    Run("ctrl", "ALM, Glauert tip, continuation (revs 21-23)", "runs", "iea15mw-l2-ctrl", "ALM",
        note="continuation of the Glauert-tip run from rev 20 with the current library; only revs 21-23 retained"),
    Run("ds_cont", "ALM, D&S tip, continuation (revs 21-23)", "runs", "iea15mw-l2-ds", "ALM",
        note="continuation of the Glauert-tip run from rev 20; only revs 21-23 retained"),
    Run("ra", "ALM, Glauert tip + rotational augmentation, 20 rev", "runs", "iea15mw-l2-ra", "ALM",
        library=EARLIER),
    Run("asm_g", "ASM, Glauert tip, 20 rev", "runs", "iea15mw-asm-l2", "ASM", library=EARLIER,
        note="library inferred: its inboard band ratios equal those of the earlier-library Glauert-tip ALM"),
    Run("asm_ds_pre", "ASM, D&S tip, superseded library", "runs", "iea15mw-asm-l2-ds",
        "ASM", library="earlier (before the surface-element tip fix)",
        note="superseded: D&S inert on surface elements before the fix"),
    Run("t19_alm", "ALM, D&S tip, 20 rev", "t19", "20rev-alm", "ALM"),
    Run("t19_asm", "ASM, D&S tip, 20 rev", "t19", "20rev-asm", "ASM"),
    Run("nac_off", "ALM, D&S tip, nacelle off (revs 24-26)", "runs", "iea15mw-l2-ds-nac-off", "ALM",
        note="revs 24-26 of the continuation chain"),
    Run("nac_on", "ALM, D&S tip, nacelle on (revs 24-26)", "runs", "iea15mw-l2-ds-nac-on", "ALM",
        note="revs 24-26 of the continuation chain"),
)
RUNS = {run.key: run for run in CATALOGUE}
#: Mesh levels of the screening; M3 is the snappy refinement whose history is also the Glauert-tip run.
MESH_LABELS = {"m0": "mesh M0 (uniform D/32)", "m1": "mesh M1 (uniform D/48)",
               "m2": "mesh M2 (uniform D/64)", "m3": "mesh M3 (snappy refinement)"}
#: The four configurations of the report body, in table order.
MAIN_KEYS = ("t19_alm", "t19_asm", "m3", "asm_g")
MAIN_TAGS = {"t19_alm": "ALM D&S", "t19_asm": "ASM D&S", "m3": "ALM Glauert", "asm_g": "ASM Glauert"}

#: Spanwise comparison arms (key, colour); every other run is rotor-level only.
SPANWISE = (("t19_alm", PALETTE["alm"]), ("t19_asm", PALETTE["asm"]),
            ("m3", PALETTE["glauert"]), ("asm_g", PALETTE["ra"]))
MESH_KEYS = ("m0", "m1", "m2", "m3")


# --------------------------------------------------------------------------- utils
def fmt(value, digits=4, sign=False):
    if value is None or (isinstance(value, float) and not math.isfinite(value)):
        return "n/a"
    return f"{value:+.{digits}f}" if sign else f"{value:.{digits}f}"


def pct(value, reference):
    """Percent difference of ``value`` over ``reference`` (None when undefined)."""
    if value is None or reference in (None, 0):
        return None
    return 100.0 * (value - reference) / reference


class Context:
    def __init__(self, args):
        self.data_root = Path(args.data_root)
        self.out = Path(args.out)
        self.t19_root = Path(args.t19_root) if args.t19_root else self.data_root / "runs-t19"
        self.iea22_root = (Path(args.iea22_root) if args.iea22_root
                           else self.data_root.parent / "iea22mw")
        self.iea22_runs = (Path(args.iea22_runs) if args.iea22_runs
                           else self.iea22_root / "runs")
        self.iea34_root = (Path(args.iea34_root) if args.iea34_root
                           else self.data_root.parent / "iea34mw")
        self.iea34_runs = (Path(args.iea34_runs) if args.iea34_runs
                           else self.iea34_root / "runs")
        self.v14 = {"iea15": Path(args.v14_iea15) if args.v14_iea15 else self.data_root / "runs-v14",
                    "iea22": Path(args.v14_iea22) if args.v14_iea22 else self.iea22_root / "runs-v14",
                    "iea34": Path(args.v14_iea34) if args.v14_iea34 else self.iea34_root / "runs-v14"}
        self.store = (Path(args.store) if args.store
                      else self.data_root / "analysis" / "spanwise-references.csv")
        self.revs = args.revs
        self.summary: dict = {}
        self.availability: list[dict] = []
        self.written: list[str] = []
        self.cache: dict = {}

    # -- availability ------------------------------------------------------------
    def note(self, dataset, path, status, detail=""):
        self.availability.append({"dataset": dataset, "path": str(path),
                                  "status": status, "detail": detail})

    def run_dir(self, run: Run):
        base = self.t19_root if run.root == "t19" else self.data_root / "runs"
        path = base / run.subdir
        return path if (path / "postProcessing" / "turbines").is_dir() else None

    # -- outputs -----------------------------------------------------------------
    def table(self, stem, caption, header, rows):
        self.out.mkdir(parents=True, exist_ok=True)
        with (self.out / f"{stem}.csv").open("w", encoding="utf-8", newline="") as h:
            writer = csv.writer(h)
            writer.writerow(header)
            writer.writerows(rows)
        lines = [f"**{caption}**", "", "| " + " | ".join(header) + " |",
                 "|" + "|".join(["---"] * len(header)) + "|"]
        lines += ["| " + " | ".join("" if c is None else str(c) for c in row) + " |"
                  for row in rows]
        (self.out / f"{stem}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.written += [f"{stem}.csv", f"{stem}.md"]

    def figure(self, fig, name):
        self.out.mkdir(parents=True, exist_ok=True)
        fig.savefig(self.out / name, dpi=150, bbox_inches="tight")
        plt.close(fig)
        self.written.append(name)


# --------------------------------------------------------------------- run readers
def block(text: str, name: str) -> str:
    """Brace-balanced body of the first ``name { ... }`` in an OpenFOAM dictionary."""
    match = re.search(rf"\b{re.escape(name)}\s*\{{", text)
    if not match:
        return ""
    depth, start = 1, match.end()
    for pos in range(start, len(text)):
        depth += {"{": 1, "}": -1}.get(text[pos], 0)
        if depth == 0:
            return text[start:pos]
    return text[start:]


def keyword(text: str, name: str):
    match = re.search(rf"^\s*{re.escape(name)}\s+([^;\s]+)\s*;", text, re.MULTILINE)
    return match.group(1) if match else None


def vector(text: str, name: str):
    match = re.search(rf"^\s*{re.escape(name)}\s+\(([^)]*)\)\s*;", text, re.MULTILINE)
    if not match:
        return None
    try:
        values = [float(v) for v in match.group(1).split()]
    except ValueError:
        return None
    return values if len(values) == 3 else None


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""


def parse_case_dicts(run_dir: Path) -> dict:
    """Solver, turbulence model and inlet condition the run was rendered with."""
    turbulence = read_text(run_dir / "constant" / "turbulenceProperties") or read_text(
        run_dir / "constant" / "momentumTransport")
    simulation = keyword(turbulence, "simulationType")
    model = keyword(block(turbulence, simulation), f"{simulation}Model") if simulation in ("RAS", "LES") else None
    velocity = read_text(run_dir / "0.org" / "U") or read_text(run_dir / "0" / "U")
    inlet = block(velocity, "inlet")
    return {"application": keyword(read_text(run_dir / "system" / "controlDict"), "application"),
            "simulationType": simulation, "turbulenceModel": model,
            "inletType": keyword(inlet, "type"),
            "inletUniform": bool(re.search(r"^\s*value\s+uniform\b", inlet, re.MULTILINE))}


def parse_config(run_dir: Path) -> dict:
    """Model switches the run was actually rendered with (read from its fvOptions and case dictionaries)."""
    path = run_dir / "system" / "fvOptions"
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8", errors="replace")
    end = block(text, "endEffects")
    tip = block(text, "tipCorrection")
    tower = block(text, "tower")
    return parse_case_dicts(run_dir) | {
        "elementType": keyword(text, "elementType"),
        "nElements": keyword(text, "nElements"),
        "nChordwise": keyword(text, "nChordwise"),
        "velocitySampleRadius": keyword(text, "velocitySampleRadius"),
        "nVelocitySamples": keyword(text, "nVelocitySamples"),
        "meshFactor": keyword(text, "meshFactor"),
        "endEffects": keyword(end, "active") == "on",
        "glauertTip": keyword(end, "tipEffects"),
        "glauertRoot": keyword(end, "rootEffects"),
        "tipCorrection": keyword(tip, "model") if keyword(tip, "active") == "on" else "off",
        "nearTip": "nearTipCorrection" in text,
        "rotationalAugmentation": keyword(block(text, "rotationalAugmentation"),
                                          "active"),
        "dynamicStall": keyword(block(text, "dynamicStall"), "active"),
        "addedMass": keyword(text, "addedMass"),
        "tower": keyword(tower, "nElements") is not None,
        "towerInTotalDrag": keyword(tower, "includeInTotalDrag"),
        "nacelle": bool(block(text, "nacelle")),
        "axis": vector(text, "axis"),
        "verticalDirection": vector(text, "verticalDirection"),
        "freeStreamVelocity": vector(text, "freeStreamVelocity"),
    }


SWITCH_ON = ("on", "true", "yes", "1")


def angle_deg(a, b) -> float:
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(x * x for x in b))
    return math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)) / norm))))


def solver_inflow_label(cfg: dict) -> str:
    """'solver and inflow' cell of the configuration table, from the parsed case dictionaries."""
    regime = {"RAS": "URANS", "LES": "LES", "laminar": "laminar"}.get(cfg.get("simulationType"), "n/a")
    solver = ", ".join(x for x in (cfg.get("application") or "n/a", regime, cfg.get("turbulenceModel")) if x)
    if cfg.get("inletType") == "fixedValue" and cfg.get("inletUniform"):
        inflow = ["uniform steady inflow", "no shear"]
    else:
        inflow = [f"inlet {cfg.get('inletType') or 'n/a'}"]
    axis, up, wind = cfg.get("axis"), cfg.get("verticalDirection"), cfg.get("freeStreamVelocity")
    if axis and up and wind:
        tilt = 90.0 - angle_deg(axis, up)
        inflow.append(f"rotor tilt {abs(tilt):.1f} deg" if abs(tilt) > 0.05 else "no tilt")
        dot = sum(x * y for x, y in zip(up, up))
        flat = [[v - sum(p * q for p, q in zip(vec, up)) / dot * u for v, u in zip(vec, up)] for vec in (axis, wind)]
        yaw = angle_deg(*flat)
        inflow.append(f"yaw {yaw:.1f} deg" if yaw > 0.05 else "no yaw")
    else:
        inflow.append("tilt and yaw n/a")
    parts = [solver, ", ".join(inflow)]
    bodies = []
    if cfg.get("tower"):
        excluded = " (excluded from the rotor thrust)" if cfg.get("towerInTotalDrag") in ("false", "off", "no") else ""
        bodies.append(f"tower as an actuator line{excluded}")
    else:
        bodies.append("no tower")
    bodies.append("nacelle on" if cfg.get("nacelle") else "no nacelle")
    return "; ".join(parts + [", ".join(bodies)])


def switched_off_label(headline: dict, others) -> str:
    """Unsteady-aerofoil models off in the headline run; ``others`` is ((label, cfg), ...) of the other runs."""
    models = (("dynamic stall", "dynamicStall"), ("rotational augmentation", "rotationalAugmentation"),
              ("added mass", "addedMass"))
    cells = []
    for name, key in models:
        if str(headline.get(key)).lower() in SWITCH_ON:
            continue
        on = [label for label, cfg in others if str(cfg.get(key)).lower() in SWITCH_ON]
        cells.append(name + (" (on only in " + ", ".join(f'the run "{x}"' for x in on) + ")" if on else ""))
    return "; ".join(cells) or "none"


def tip_label(cfg: dict) -> str:
    if not cfg:
        return "n/a"
    parts = []
    if cfg.get("tipCorrection") not in (None, "off"):
        parts.append("D&S tip")
    if cfg.get("glauertTip") == "on":
        parts.append("Glauert tip")
    if cfg.get("glauertRoot") == "on":
        parts.append("Glauert root")
    if cfg.get("nearTip"):
        parts.append("F_Cl")
    return " + ".join(parts) or "none"


def read_rows(run_dir: Path):
    """All turbine.csv rows of a run (split histories, numeric order)."""
    columns = ("time", "angle_deg", "cp", "cd", "ct")
    rows = []
    for path in rh.history_files(run_dir):
        with path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                try:
                    rows.append({c: float(row[c]) for c in columns})
                except (KeyError, TypeError, ValueError):
                    continue
    return rows


def rev_table(run_dir: Path, max_rev: int | None = None):
    """Per-revolution cp, C_Q (``ct`` column) and C_T (``cd`` column) of a run.

    The revolution grouping, the partial-revolution flag and the drift are those of
    ``rev_history.per_revolution``; the thrust coefficient is grouped the same way.
    """
    rows = read_rows(run_dir)
    series = rh.per_revolution(rows)
    grouped: dict[int, list[float]] = {}
    for row in rows:
        grouped.setdefault(int(row["angle_deg"] // 360.0) + 1, []).append(row["cd"])
    out = []
    for entry in series:
        if max_rev is not None and entry["rev"] > max_rev:
            continue
        values = grouped[entry["rev"]]
        out.append(entry | {"cd": statistics.fmean(values), "cq": entry["ct"]})
    return out, rows


def plateau(series, window):
    """Mean of the last ``window`` complete revolutions (cp, C_Q, C_T) and the drift.

    The drift is the one definition of the report: delta_n = (cp_n - cp_(n-1)) / cp_(n-1)
    in %/rev at the last complete revolution n (``drift_rev``), as ``rev_history`` gives it.
    """
    complete = [e for e in series if not e["partial"]]
    tail = complete[-window:]
    if not tail:
        return None
    out = {
        "revs": (tail[0]["rev"], tail[-1]["rev"]),
        "cp": statistics.fmean(e["cp"] for e in tail),
        "cq": statistics.fmean(e["ct"] for e in tail),
        "ct": statistics.fmean(e["cd"] for e in tail),
        "drift_pct_per_rev": complete[-1]["drift_cp_pct"],
        "drift_rev": complete[-1]["rev"],
        "asymptote": aitken([e["cp"] for e in complete[-3:]]),
    }
    out["asymptote_gap_pct"] = pct(out["asymptote"], out["cp"]) if out["asymptote"] else None
    return out


def aitken(values):
    """Geometric-decay asymptote of the last three values (None unless monotone and decaying).

    A ratio within 1e-6 of 1 is a linear trend, not a geometric decay: the limit would be
    numerical noise divided by zero, so it is refused.
    """
    if len(values) < 3:
        return None
    a, b, c = values[-3:]
    if (b - a) == 0 or (c - b) == 0:
        return None
    ratio = (c - b) / (b - a)
    if not 0.0 < ratio < 1.0 - 1e-6:
        return None
    return c + (c - b) * ratio / (1.0 - ratio)


def cell_count(run_dir: Path):
    """Cell count from ``log.checkMesh`` (``cells:``) or, failing that, the decomposePar sum."""
    check = run_dir / "log.checkMesh"
    if check.is_file():
        match = re.search(r"^\s*cells:\s+(\d+)", check.read_text(errors="replace"), re.MULTILINE)
        if match:
            return int(match.group(1))
    decompose = run_dir / "log.decomposePar"
    if decompose.is_file():
        counts = re.findall(r"Number of cells = (\d+)", decompose.read_text(errors="replace"))
        if counts:
            return sum(int(c) for c in counts)
    return None


def step_dt(rows, revs=4):
    """Median solver time step over the first ``revs`` revolutions of a run."""
    window = [r["time"] for r in rows if r["angle_deg"] < 360.0 * revs]
    deltas = [b - a for a, b in zip(window, window[1:]) if b > a]
    return statistics.median(deltas) if deltas else None


def rotor_dimensional(cp, cq, ct):
    """Power [MW], thrust [MN] and torque [MN m] from the module coefficients."""
    return (cp * P_DYN / 1e6, ct * Q_DYN / 1e6, cq * Q_DYN * ROTOR_RADIUS / 1e6)


# -------------------------------------------------------------------- reference data
def read_csv(path: Path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(line for line in handle if not line.startswith("#")))


def load_references(ctx: Context):
    """Rotor-level references: label -> dict(cp, ct, v, rpm, ...) with provenance."""
    refs = {}
    summary = ctx.data_root / "reference" / "olaf-15rev" / "rotor_summary.csv"
    if summary.is_file():
        for row in read_csv(summary):
            label = row["case"]
            key = ("olaf" if label.startswith("OLAF") else
                   "bem" if "BEM" in label else "wisdem")
            refs[key] = {
                "label": label, "v": float(row["V"]), "rpm": float(row["rpm"]),
                "cp": float(row["Cp"]), "ct": float(row["Ct"]),
                "thrust_N": float(row["thrust_N"]), "torque_Nm": float(row["torque_Nm"]),
                "source": str(summary),
            }
        ctx.note("OLAF/BEM/WISDEM rotor summary", summary, "found")
    else:
        ctx.note("OLAF/BEM/WISDEM rotor summary", summary, "missing",
                 "reference/ is untracked; regenerate with make_olaf_reference.py")
    store = ctx.store
    if store.is_file():
        rows = read_csv(store)
        cpr = [float(r["value"]) for r in rows
               if r["source"] == "ccblade-bem" and r["quantity"] == "cp_rotor"]
        ctr = [float(r["value"]) for r in rows
               if r["source"] == "ccblade-bem" and r["quantity"] == "ct_rotor"]
        if cpr and ctr:
            refs["ccblade"] = {"label": "CCBlade BEM", "v": V_RATED, "rpm": RPM_RATED,
                               "cp": cpr[0], "ct": ctr[0], "source": str(store)}
        ctx.note("spanwise reference store", store, "found")
    else:
        ctx.note("spanwise reference store", store, "missing")
    olaf_span = ctx.data_root / "reference" / "olaf-15rev" / "spanwise_olaf.csv"
    if olaf_span.is_file():
        forces = olaf_force_profile(olaf_span)
        refs["olaf_int"] = {
            "label": "OLAF, force-integrated", "v": V_RATED, "rpm": RPM_RATED,
            "cp": forces["cp"], "ct": forces["ct"], "source": str(olaf_span)}
        ctx.cache["olaf_forces"] = forces
    return refs


def olaf_force_profile(path: Path):
    """OLAF node forces rotated into the rotor plane and integrated over the blade.

    ``Fn``/``Ft`` [N/m] are the AeroDyn chord-frame pair; the plane pair is
    ``compare_spanwise.plane_components`` with ``theta = twist`` (pitch 0).  The
    rotor coefficients use the module normalisation of ``compare_spanwise.integrate``.
    """
    table = cs._twist_table()
    r_over_r, fx, fy = [], [], []
    for row in read_csv(path):
        rr = float(row["r_over_R"])
        x, y = cs.plane_components(float(row["Fn"]), float(row["Ft"]),
                                   cs.theta_deg(rr, 0.0, table))
        r_over_r.append(rr)
        fx.append(x)
        fy.append(y)
    radius = np.array(r_over_r) * ROTOR_RADIUS
    fx, fy = np.array(fx), np.array(fy)
    thrust = N_BLADES * np.trapezoid(fx, radius)
    torque = N_BLADES * np.trapezoid(fy * radius, radius)
    return {"r_over_R": np.array(r_over_r), "radius": radius, "fx": fx, "fy": fy,
            "ct": thrust / Q_DYN, "cp": torque * OMEGA / P_DYN,
            "torque": torque, "thrust": thrust}


# ------------------------------------------------------------------------ step: static
def read_polar(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    re_match = re.search(r"^\s*Re\s+([0-9.eE+-]+)\s*;", text, re.MULTILINE)
    data = [tuple(float(x) for x in m.groups()) for m in re.finditer(
        r"^[ \t]*\([ \t]*(\S+)[ \t]+(\S+)[ \t]+(\S+)[ \t]+(\S+)[ \t]*\)[ \t]*$", text, re.MULTILINE)]
    return (float(re_match.group(1)) if re_match else None), np.array(data)


def step_static(ctx: Context):
    ctx.table("operating_point", "Rated operating point of the IEA 15-240-RWT case",
              ("quantity", "value", "unit"),
              [("inflow V", f"{V_RATED:.3f}", "m/s"), ("rotor speed", f"{RPM_RATED:.3f}", "rpm"),
               ("rotor speed", f"{OMEGA:.6f}", "rad/s"),
               ("rotor radius R (projected)", f"{ROTOR_RADIUS:.5f}", "m"),
               ("tip-speed ratio", f"{TSR_RATED:.5f}", "-"),
               ("air density", f"{RHO:.3f}", "kg/m3"), ("blades", str(N_BLADES), "-"),
               ("swept area pi R^2", f"{AREA:.1f}", "m2"),
               ("0.5 rho A V^2", f"{Q_DYN / 1e6:.4f}", "MN"),
               ("0.5 rho A V^3", f"{P_DYN / 1e6:.4f}", "MW")])
    ctx.summary["operating_point"] = {"tsr": TSR_RATED, "omega": OMEGA, "area": AREA,
                                      "q_dyn_MN": Q_DYN / 1e6, "p_dyn_MW": P_DYN / 1e6}
    blade = ctx.data_root / "data" / "iea15mw_blade.csv"
    if not blade.is_file():
        ctx.note("blade geometry table", blade, "missing")
        return
    ctx.note("blade geometry table", blade, "found")
    rows = read_csv(blade)
    col = lambda name: np.array([float(r[name]) for r in rows])  # noqa: E731
    rr, chord, twist, mount = col("r_over_R"), col("chord_m"), col("twist_deg"), col("chord_mount")
    keep = sorted({0, len(rows) // 8, len(rows) // 4, len(rows) // 2, 3 * len(rows) // 4,
                   7 * len(rows) // 8, len(rows) - 1})
    ctx.table("blade_stations", "Blade geometry at selected stations (AeroDyn blade table)",
              ("station", "r/R", "radius [m]", "chord [m]", "twist [deg]", "chordMount",
               "BlAFID", "prebend BlCrvAC [m]"),
              [(i, fmt(rr[i], 3), fmt(col("radius_m")[i], 2), fmt(chord[i], 3),
                fmt(twist[i], 2), fmt(mount[i], 3), rows[i]["airfoil_id"],
                fmt(col("crv_ac_m")[i], 3) if "crv_ac_m" in rows[0] else "n/a")
               for i in keep])
    ctx.summary["blade"] = {"stations": len(rows), "chord_max_m": float(chord.max()),
                            "r_over_R_chord_max": float(rr[chord.argmax()]),
                            "twist_root_deg": float(twist[0]), "twist_tip_deg": float(twist[-1])}
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
    axes[0].plot(rr, chord, "o-", ms=3)
    axes[0].set(xlabel="r/R", ylabel="chord [m]", title="Chord")
    axes[1].plot(rr, twist, "o-", ms=3, color=PALETTE["asm"])
    axes[1].set(xlabel="r/R", ylabel="twist [deg]", title="Twist")
    axes[2].plot(rr, mount, "o-", ms=3, color=PALETTE["glauert"])
    axes[2].set(xlabel="r/R", ylabel="chordMount [-]", title="Chord mount (aero. centre)")
    for ax in axes:
        ax.grid(alpha=0.3)
    ctx.figure(fig, "fig01_blade_geometry.png")

    polars = sorted((ctx.data_root / "data" / "polars").glob("polar_*.dat"))
    if not polars:
        ctx.note("polars", ctx.data_root / "data" / "polars", "missing")
        return
    ctx.note("polars", ctx.data_root / "data" / "polars", "found", f"{len(polars)} files")
    chosen = sorted({0, len(polars) // 4, len(polars) // 2, 3 * len(polars) // 4, len(polars) - 1})
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    table = []
    for idx in chosen:
        reynolds, data = read_polar(polars[idx])
        if data.size == 0:
            continue
        label = polars[idx].stem.replace("polar_", "station ")
        mask = (data[:, 0] >= -30) & (data[:, 0] <= 30)
        axes[0].plot(data[mask, 0], data[mask, 1], label=label)
        axes[1].plot(data[mask, 0], data[mask, 2], label=label)
        i_max = int(data[:, 1].argmax())
        table.append((label, f"{reynolds:.2e}" if reynolds else "n/a", len(data),
                      fmt(data[i_max, 1], 3), fmt(data[i_max, 0], 1),
                      fmt(data[:, 2].min(), 4)))
    axes[0].set(xlabel="alpha [deg]", ylabel="Cl", title="Lift")
    axes[1].set(xlabel="alpha [deg]", ylabel="Cd", title="Drag")
    for ax in axes:
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=7)
    ctx.figure(fig, "fig02_polars.png")
    ctx.table("polar_summary", "profileData polars at selected stations",
              ("station", "Re (nominal)", "rows", "Cl max", "alpha at Cl max [deg]", "Cd min"),
              table)


# ------------------------------------------------------------------- step: references
def step_references(ctx: Context):
    refs = ctx.cache["refs"]
    rows = []
    for key in ("wisdem", "bem", "ccblade", "olaf", "olaf_int"):
        ref = refs.get(key)
        if not ref:
            continue
        qdyn = 0.5 * RHO * AREA * ref["v"] ** 2
        omega = ref["rpm"] * 2.0 * math.pi / 60.0
        derived_ct = ref["thrust_N"] / qdyn if "thrust_N" in ref else None
        derived_cp = (ref["torque_Nm"] * omega / (qdyn * ref["v"])
                      if "torque_Nm" in ref else None)
        if derived_cp is not None:
            ref["cp_from_torque"], ref["ct_from_thrust"] = derived_cp, derived_ct
            ref["cp_derived_pct"], ref["ct_derived_pct"] = pct(derived_cp, ref["cp"]), pct(derived_ct, ref["ct"])
        ref["same_operating_point"] = same_operating_point(ref)
        point = ("same as CFD" if ref["same_operating_point"]
                 else f"different ({ref['v']:g} m/s, {ref['rpm']:g} rpm)")
        rows.append((ref["label"], fmt(ref["v"], 3), fmt(ref["rpm"], 3), fmt(ref["cp"], 4),
                     fmt(ref["ct"], 4), fmt(derived_cp, 4), fmt(derived_ct, 4), point))
    ctx.table("rotor_references", "Rotor-level numerical references (coefficients as "
              "reported; 'from shaft loads' = ElastoDyn RotTorq/RotThrust over 0.5 rho A V^n, "
              "R = 120.67532 m; the CFD operating point is 10.659 m/s, 7.518 rpm)",
              ("reference", "V [m/s]", "rpm", "C_P", "C_T", "C_P from shaft torque",
               "C_T from shaft thrust", "operating point"), rows)
    ctx.summary["references"] = {k: {kk: vv for kk, vv in v.items()
                                     if isinstance(vv, (int, float, str))}
                                 for k, v in refs.items()}
    reference_interval(ctx, refs)


def same_operating_point(ref) -> bool:
    """True when the reference is at the CFD rated point (10.659 m/s, 7.518 rpm)."""
    return abs(ref["v"] - V_RATED) < 1e-3 and abs(ref["rpm"] - RPM_RATED) < 1e-3


#: Order of the references in the interval table.
INTERVAL_ORDER = ("wisdem", "ccblade", "bem", "olaf_int", "olaf")


def reference_interval(ctx: Context, refs):
    """Every reference value with its provenance, and the intervals they span.

    The reference of the OLAF case does not close (reported coefficients, shaft loads
    and the blade-force integral differ), so a reference is an interval, not a point.
    Two intervals are formed over the values at the CFD operating point: the OLAF one
    (its reported, shaft-load and force-integrated values) and the spread of all codes.
    The OpenFAST BEM row is at another operating point and is listed, not used.
    """
    entries = []        # (quantity, key, label, provenance, value, used)
    for quantity, rep, derived in (("C_P", "cp", "cp_from_torque"), ("C_T", "ct", "ct_from_thrust")):
        for key in INTERVAL_ORDER:
            ref = refs.get(key)
            if not ref:
                continue
            used = "yes" if ref["same_operating_point"] else "no"
            provenance = "force-integrated" if key == "olaf_int" else "reported"
            entries.append((quantity, key, ref["label"], provenance, ref[rep], used))
            if ref.get(derived) is not None:
                entries.append((quantity, key, ref["label"], "from shaft loads", ref[derived], used))
    if not entries:
        return
    rows, brief, summary = [], [], {}
    point = lambda key, ref: ("same as CFD" if ref["same_operating_point"]  # noqa: E731
                              else f"{ref['v']:g} m/s / {ref['rpm']:g} rpm (not the CFD point)")
    for quantity, name in (("C_P", "cp"), ("C_T", "ct")):
        group = [e for e in entries if e[0] == quantity]
        rows += [(q, label, prov, fmt(value, 4), point(key, refs[key]), used)
                 for q, key, label, prov, value, used in group]
        summary[name] = {}
        for tag, title, keys in (("olaf", "interval: OLAF", ("olaf", "olaf_int")),
                                 ("spread", "interval: all codes at the CFD point", None)):
            used = [e for e in group if e[5] == "yes" and (keys is None or e[1] in keys)]
            if not used:
                continue
            lo, hi = min(used, key=lambda e: e[4]), max(used, key=lambda e: e[4])
            summary[name][tag] = {"lo": lo[4], "hi": hi[4], "lo_source": lo[3], "hi_source": hi[3],
                                  "lo_reference": lo[2], "hi_reference": hi[2]}
            rows.append((quantity, title, f"min: {lo[2]}, {lo[3]}; max: {hi[2]}, {hi[3]}",
                         f"{fmt(lo[4], 4)} to {fmt(hi[4], 4)}",
                         "same as CFD", ""))
            named = lambda e: e[2] if e[3] in e[2] else f"{e[2]}, {e[3]}"      # noqa: E731  (no repeated provenance word)
            brief.append((quantity, "OLAF" if tag == "olaf" else "all codes at the CFD point", fmt(lo[4], 4),
                          fmt(hi[4], 4), named(lo), named(hi)))
    ctx.table("reference_interval", "Reference values with their provenance and the intervals they span "
              "(coefficients as reported by the code, re-derived from the OpenFAST shaft torque and thrust, "
              "or integrated from the OLAF blade forces); the OpenFAST BEM run is at another operating "
              "point and is not used in an interval",
              ("quantity", "reference", "provenance", "value", "operating point", "used in interval"), rows)
    ctx.table("reference_interval_brief", "Reference intervals of the IEA 15-240-RWT at the CFD operating point: the OLAF "
              "interval spans the value the code reports, the one from its shaft loads and the one from its integrated "
              "blade forces; the other interval spans all codes at that point (the OpenFAST BEM run is at another "
              "operating point and is not used). Every value with its provenance: App. C.3",
              ("quantity", "interval", "lowest", "highest", "lowest is", "highest is"), brief)
    ctx.summary["reference_interval"] = summary


def interval_text(value, lo, hi) -> str:
    """Percent difference of ``value`` over the top and over the bottom of [lo, hi], with its position."""
    return f"{pct(value, hi):+.1f} to {pct(value, lo):+.1f} ({interval_position(value, lo, hi)})"


def input_value(path: Path, name: str):
    """Value of ``<value> <name> - description`` in an OpenFAST input file (None if absent)."""
    if not path.is_file():
        return None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == name:
            return parts[0]
    return None


#: (file stem suffix, input name) of the setup items compared between the references.
SETUP_ITEMS = (("AeroDyn15", "Wake_Mod"), ("AeroDyn15", "TipLoss"), ("AeroDyn15", "HubLoss"),
               ("AeroDyn15", "UA_Mod"), ("AeroDyn15", "TwrPotent"), ("AeroDyn15", "TwrShadow"),
               ("ElastoDyn", "ShftTilt"), ("ElastoDyn", "PreCone(1)"), ("ElastoDyn", "TipRad"),
               ("ElastoDyn", "HubRad"), ("InflowFile", "HWindSpeed"), ("InflowFile", "PLexp"))


def step_setup(ctx: Context):
    """OpenFAST reference setups (BEM and OLAF) read from their input files."""
    base = ctx.data_root / "reference"
    dirs = {"OpenFAST BEM": base / "bem-15rev", "OLAF": base / "olaf-15rev"}
    rows, found = [], {}
    for suffix, name in SETUP_ITEMS:
        values = []
        for label, directory in dirs.items():
            files = sorted(directory.glob(f"*_{suffix}.dat")) if directory.is_dir() else []
            values.append(input_value(files[0], name) if files else None)
        rows.append((f"{suffix}: {name}", values[0] or "n/a", values[1] or "n/a"))
        found[name] = values
    if all(v is None for vals in found.values() for v in vals):
        ctx.note("OpenFAST reference input files", base, "missing")
        return
    ctx.note("OpenFAST reference input files", base, "found")
    ctx.table("reference_setup", "Setup of the OpenFAST references, read from their input files "
              "(AeroDyn, ElastoDyn and inflow input files of the BEM and OLAF runs)",
              ("input", "OpenFAST BEM", "OLAF"), rows)
    tilt = found.get("ShftTilt", [None, None])[1]
    summary = {"inputs": found}
    if tilt is not None:
        summary["tilt_deg"] = float(tilt)
        summary["tilt_abs_deg"] = abs(float(tilt))
        summary["cos3_tilt"] = math.cos(math.radians(abs(float(tilt)))) ** 3
        summary["cos2_tilt"] = math.cos(math.radians(abs(float(tilt)))) ** 2
    ctx.summary["reference_setup"] = summary


# ------------------------------------------------------------- step: convergence series
def fit_power_law(h, cp):
    """Least-squares ``cp(h) = cp_inf + C h^p`` over a grid of ``p`` (3 parameters)."""
    h, cp = np.asarray(h, float), np.asarray(cp, float)
    best = None
    for p in np.arange(0.05, 8.0, 0.0005):
        design = np.column_stack([np.ones_like(h), h**p])
        coeff, *_ = np.linalg.lstsq(design, cp, rcond=None)
        rms = float(np.sqrt(np.mean((design @ coeff - cp) ** 2)))
        if best is None or rms < best[0]:
            best = (rms, float(p), float(coeff[0]), float(coeff[1]))
    return {"rms": best[0], "p": best[1], "cp_inf": best[2], "C": best[3]}


def step_mesh(ctx: Context):
    series, rows_out, hs, cps, cell_counts = {}, [], [], [], {}
    for key in MESH_KEYS:
        run = RUNS[key]
        path = ctx.run_dir(run)
        if path is None:
            ctx.note(MESH_LABELS[key], ctx.data_root / "runs" / run.subdir, "missing")
            continue
        table, rows = rev_table(path, max_rev=4)
        dt = step_dt(rows)
        ctx.note(f"{MESH_LABELS[key]} [mesh screening]", path, "found",
                 f"{len(table)} revs read (screen horizon 4)")
        if len(table) < 4 or dt is None:
            continue
        h = dt * OMEGA * ROTOR_RADIUS / DT_RULE
        series[key] = table
        hs.append(h)
        cps.append(table[3]["cp"])
        cells = cell_count(path)
        cell_counts[key] = cells
        rows_out.append((MESH_LABELS[key], f"{cells:,}" if cells else "n/a", fmt(h, 3), fmt(dt, 5),
                         round(60.0 / RPM_RATED / dt),
                         fmt(table[0]["cp"]), fmt(table[1]["cp"]), fmt(table[2]["cp"]),
                         fmt(table[3]["cp"]), fmt(table[3]["cq"], 5), fmt(table[3]["cd"]),
                         fmt(table[3]["drift_cp_pct"], 2, True)))
    if not rows_out:
        return
    ctx.table("mesh_series", "Mesh screening at a common 4-revolution horizon (screening, not a convergence "
              "study: transient revolutions, mixed mesh topology, an earlier library; h = dt Omega R / 0.95, "
              "dt = median step of the run)",
              ("mesh", "cells", "h [m]", "dt [s]", "steps/rev", "C_P rev 1", "C_P rev 2", "C_P rev 3",
               "C_P rev 4", "C_Q rev 4", "C_T rev 4", "drift δ_4 [%/rev]"), rows_out)
    ctx.table("mesh_screening", "Mesh screening at revolution 4 (screening, not a convergence study: the "
              "run is still relaxing, the meshes are not one family, dt follows h)",
              ("mesh", "cells", "h [m]", "dt [s]", "steps/rev", "C_P rev 4", "drift δ_4 [%/rev]"),
              [(r[0], r[1], r[2], r[3], r[4], r[8], r[11]) for r in rows_out])
    summary = {"h_m": hs, "cp_rev4": cps, "cells": cell_counts}
    steps = [pct(b, a) for a, b in zip(cps, cps[1:])]
    summary["step_pct"] = steps
    if len(cps) >= 4:
        fit = fit_power_law(hs, cps)
        fit["remainder_pct"] = pct(cps[-1], fit["cp_inf"])
        fit["dof"] = len(cps) - 3
        summary["fit"] = fit
        ctx.table("mesh_fit", "Three-parameter fit C_P(h) = C_P,inf + C h^p to the four rev-4 values "
                  "(1 degree of freedom; screening, not a convergence study; dt follows h, so p is the "
                  "exponent of the coupled space-time refinement and C_P,inf a fit asymptote of the "
                  "transient rev-4 level)",
                  ("quantity", "value"),
                  [("p (coupled space-time)", fmt(fit["p"], 3)),
                   ("C_P fit asymptote (rev 4)", fmt(fit["cp_inf"], 4)),
                   ("C", f"{fit['C']:.3e}"), ("rms [C_P]", f"{fit['rms']:.2e}"),
                   ("degrees of freedom", str(fit["dof"])),
                   ("remainder of the finest mesh over the fit asymptote [%]", fmt(fit["remainder_pct"], 2, True)),
                   ("successive steps [%]", " / ".join(fmt(s, 2, True) for s in steps))])
    ctx.summary["mesh"] = summary
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))
    for key, table in series.items():
        axes[0].plot([e["rev"] for e in table], [e["cp"] for e in table], "o-",
                     label=MESH_LABELS[key])
    axes[0].set(xlabel="revolution", ylabel="C_P", title="Mesh screening, 4 revolutions (transient)")
    axes[0].legend(fontsize=7)
    if "fit" in summary:
        f = summary["fit"]
        excess = np.array(cps) - f["cp_inf"]
        keep = excess > 0
        axes[1].loglog(np.array(hs)[keep], excess[keep], "o", color="k", label="rev-4 C_P - fit asymptote")
        hh = np.geomspace(min(hs) * 0.8, max(hs) * 1.2, 50)
        axes[1].loglog(hh, f["C"] * hh ** f["p"], "--",
                       label=f"fit p={f['p']:.2f} (1 dof)")
        axes[1].set(xlabel="finest cell h [m]", ylabel="C_P - fit asymptote",
                    title="Coupled h, dt refinement (fit to rev 4)")
    else:
        axes[1].plot(hs, cps, "o", color="k", label="rev-4 C_P")
        axes[1].set(xlabel="finest cell h [m]", ylabel="C_P", title="Coupled h, dt refinement")
    axes[1].legend(fontsize=7)
    for ax in axes:
        ax.grid(alpha=0.3, which="both")
    ctx.figure(fig, "fig03_mesh_convergence.png")


def step_timestep(ctx: Context):
    run = RUNS["m3"]
    path = ctx.run_dir(run)
    if path is None:
        return
    table, _ = rev_table(path)
    complete = [e for e in table if not e["partial"]]
    arm_dt = [e for e in complete if e["rev"] <= 20]
    arm_half = [e for e in complete if e["rev"] > 20]
    if len(arm_dt) < 3 or len(arm_half) < 3:
        ctx.note("dt/2 continuation", path, "missing",
                 "fewer than three complete revolutions on one arm")
        return
    a, b = plateau(arm_dt, 1), plateau(arm_half, 2)
    rows = [("dt = 0.0187 s", f"{a['revs'][1]}", fmt(a["cp"], 5), fmt(a["drift_pct_per_rev"], 3, True),
             fmt(a["asymptote"], 5)),
            ("dt/2 = 0.00935 s", f"{b['revs'][0]}-{b['revs'][1]}", fmt(b["cp"], 5),
             fmt(b["drift_pct_per_rev"], 3, True), fmt(b["asymptote"], 5))]
    direct = pct(b["cp"], a["cp"])
    asym = pct(b["asymptote"], a["asymptote"]) if a["asymptote"] and b["asymptote"] else None
    rows.append(("difference dt/2 over dt [%]", "", fmt(direct, 2, True), "", fmt(asym, 2, True)))
    ctx.table("timestep_check", "Time-step check on mesh M3 (ALM, Glauert tip; screening: one mesh, one pair "
              f"of time steps, the dt arm is the mean of its revolution {a['revs'][1]} alone while the dt/2 arm is "
              f"the mean of revolutions {b['revs'][0]}-{b['revs'][1]})",
              ("arm", "revolutions", "C_P, mean of revs", "drift δ_n [%/rev]", "C_P asymptote (Aitken)"), rows)
    ctx.summary["timestep"] = {"cp_dt": a["cp"], "cp_half": b["cp"], "direct_pct": direct,
                               "asymptote_dt": a["asymptote"], "asymptote_half": b["asymptote"],
                               "asymptote_pct": asym}
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.plot([e["rev"] for e in arm_dt], [e["cp"] for e in arm_dt], "o-", label="dt")
    ax.plot([e["rev"] for e in arm_half], [e["cp"] for e in arm_half], "s-", label="dt/2")
    ax.set(xlabel="revolution", ylabel="C_P", title="Mesh M3: time-step arms")
    ax.grid(alpha=0.3)
    ax.legend()
    ctx.figure(fig, "fig04_timestep.png")


# ---------------------------------------------------------------------- step: long runs
def step_long(ctx: Context):
    refs = ctx.cache["refs"]
    rows, ratios, store = [], [], {}
    ctx.summary["model_definition_band"] = {"lo": PROVISIONAL_BAND[0], "hi": PROVISIONAL_BAND[1]}
    fig, ax = plt.subplots(figsize=(9, 4.6))
    colours = {"t19_alm": PALETTE["alm"], "t19_asm": PALETTE["asm"], "m3": PALETTE["glauert"],
               "asm_g": PALETTE["ra"], "ra": "#bcbd22", "ctrl": "#17becf",
               "ds_cont": "#e377c2", "asm_ds_pre": "#aaaaaa"}
    for run in CATALOGUE:
        if run.key in MESH_KEYS and run.key != "m3":
            continue
        path = ctx.run_dir(run)
        if path is None:
            base = ctx.t19_root if run.root == "t19" else ctx.data_root / "runs"
            ctx.note(run.label, base / run.subdir, "missing",
                     "directory or postProcessing/turbines not on disk")
            continue
        table, run_rows = rev_table(path, max_rev=run.max_rev)
        plat = plateau(table, ctx.revs)
        if plat is None:
            ctx.note(run.label, path, "missing", "no complete revolution")
            continue
        cfg = parse_config(path)
        done = [e["rev"] for e in table if not e["partial"]]
        ctx.note(run.label, path, "found",
                 f"revs {done[0]}-{done[-1]} complete" + (f"; {run.note}" if run.note else ""))
        pw, th, tq = rotor_dimensional(plat["cp"], plat["cq"], plat["ct"])
        dt = step_dt(run_rows)
        store[run.key] = plat | {"P_MW": pw, "T_MN": th, "Q_MNm": tq, "config": cfg,
                                 "label": run.label, "model": run.model, "dt_s": dt,
                                 "steps_per_rev": round(60.0 / RPM_RATED / dt) if dt else None,
                                 "revs_complete": f"{done[0]}-{done[-1]}"}
        rows.append((run.label, run.model, tip_label(cfg),
                     f"{done[0]}-{done[-1]}", f"{plat['revs'][0]}-{plat['revs'][1]}",
                     fmt(plat["cp"]), fmt(plat["ct"]), fmt(plat["cq"], 5), fmt(pw, 2), fmt(th, 3),
                     fmt(tq, 2), fmt(plat["drift_pct_per_rev"], 3, True), fmt(plat["asymptote"])))
        if run.key in ("t19_alm", "t19_asm", "m3", "asm_g", "ctrl", "ds_cont"):
            store.setdefault("_history", {})[run.key] = {e["rev"]: e for e in table if not e["partial"]}
        if run.key in colours:
            ax.plot([e["rev"] for e in table if not e["partial"]],
                    [e["cp"] for e in table if not e["partial"]], "-", lw=1.2,
                    color=colours[run.key], label=run.label)
    if not rows:
        return
    history = store.pop("_history", {})
    marks = (1, 2, 4, 8, 12, 16, 20)
    hist_rows = []
    for key, by_rev in history.items():
        for rev in marks:
            if rev in by_rev:
                e = by_rev[rev]
                hist_rows.append((RUNS[key].label, rev, fmt(e["cp"], 4), fmt(e["cd"], 4), fmt(e["cq"], 5),
                                  fmt(e["drift_cp_pct"], 3, True)))
    if hist_rows:
        ctx.table("rev_history_selected", "Per-revolution rotor coefficients at selected revolutions "
                  "(drift = change of the revolution-mean C_P from the previous revolution, "
                  "delta_n = (C_P,n - C_P,n-1)/C_P,n-1)",
                  ("run", "rev", "C_P", "C_T", "C_Q", "C_P drift [%]"), hist_rows)
    ctx.table("long_runs", f"Rotor-level results of the retained runs (mean of revolutions = mean of the "
              f"last {ctx.revs:g} complete revolutions; delta_n = (C_P,n - C_P,n-1)/C_P,n-1 in %/rev at the "
              f"last simulated revolution n; asymptote (Aitken) = geometric extrapolation of the last three "
              f"revolution means; C_Q from the module 'ct' column, C_T from 'cd'; P, T, Q from the "
              f"coefficients with rho = {RHO}, V = {V_RATED})",
              ("run", "model", "tip/root treatment", "revs retained", "mean of revs", "C_P",
               "C_T", "C_Q", "P [MW]", "T [MN]", "Q [MN m]", "drift δ_n [%/rev]",
               "C_P asymptote (Aitken)"), rows)
    interval = ctx.summary.get("reference_interval", {}).get("cp", {})
    if "olaf" in interval:
        ax.axhspan(interval["olaf"]["lo"], interval["olaf"]["hi"], color=PALETTE["olaf"], alpha=0.12,
                   label="OLAF interval (force-integrated / shaft / reported)")
    for key, label, colour in (("olaf", "OLAF reported", PALETTE["olaf"]), ("ccblade", "CCBlade", PALETTE["ccblade"]),
                               ("bem", "OpenFAST BEM (10.59 m/s, 7.56 rpm)", PALETTE["bem"]),
                               ("wisdem", "WISDEM", PALETTE["wisdem"])):
        if key in refs:
            ax.axhline(refs[key]["cp"], ls="--", lw=0.9, color=colour, label=f"{label} {refs[key]['cp']:.4f}")
    ax.set(xlabel="revolution", ylabel="C_P (y-axis truncated)",
           title="IEA 15 MW rated point: C_P history of the runs", ylim=(0.45, 0.70))
    ax.grid(alpha=0.3)
    ax.legend(fontsize=6.5, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.16))   # below the axes: keeps the bands visible
    ctx.figure(fig, "fig05_rev_history.png")
    ctx.summary["long_runs"] = {k: {kk: vv for kk, vv in v.items() if kk != "config"}
                                for k, v in store.items()}
    ctx.cache["long"] = store

    # agreement with the references, rotor level
    hdr = ["run"]
    for key in ("olaf", "olaf_int", "ccblade", "bem", "wisdem"):
        if key in refs:
            hdr += [f"C_P vs {refs[key]['label']} [%]", f"C_T vs {refs[key]['label']} [%]"]
    for key, res in store.items():
        row = [res["label"]]
        for rk in ("olaf", "olaf_int", "ccblade", "bem", "wisdem"):
            if rk in refs:
                row += [fmt(pct(res["cp"], refs[rk]["cp"]), 1, True),
                        fmt(pct(res["ct"], refs[rk]["ct"]), 1, True)]
        ratios.append(row)
    ctx.table("rotor_agreement", "Rotor-level difference of each run over each reference "
              "(100 (run - ref)/ref; the OpenFAST BEM reference is at 10.59 m/s / 7.56 rpm, not the CFD "
              "operating point)", hdr, ratios)
    brief = ["run"]
    for rk, quantities in (("olaf", ("C_P", "C_T")), ("olaf_int", ("C_P",)), ("ccblade", ("C_P", "C_T")),
                           ("bem", ("C_P",)), ("wisdem", ("C_P", "C_T"))):
        if rk in refs:
            brief += [f"{q} vs {refs[rk]['label']} [%]" for q in quantities]
    index = {name: i for i, name in enumerate(hdr)}
    ctx.table("rotor_agreement_brief", "Rotor-level difference of each run over each reference "
              "(100 (run - ref)/ref)", brief, [[row[index[name]] for name in brief] for row in ratios])
    ctx.summary["rotor_agreement"] = {
        key: {rk: {"cp_pct": pct(res["cp"], refs[rk]["cp"]), "ct_pct": pct(res["ct"], refs[rk]["ct"])}
              for rk in refs} for key, res in store.items()}

    cos3 = ctx.summary.get("reference_setup", {}).get("cos3_tilt")
    if cos3 and "olaf" in refs:
        rows_t, adj = [], {}
        for key, res in store.items():
            cp_adj = res["cp"] * cos3
            adj[key] = {"cp_adjusted": cp_adj, "vs_olaf_pct": pct(cp_adj, refs["olaf"]["cp"]),
                        "vs_olaf_int_pct": pct(cp_adj, refs["olaf_int"]["cp"]) if "olaf_int" in refs else None}
            rows_t.append((res["label"], fmt(res["cp"]), fmt(cp_adj), fmt(adj[key]["vs_olaf_pct"], 1, True),
                           fmt(adj[key]["vs_olaf_int_pct"], 1, True)))
        ctx.table("tilt_adjusted", f"First-order shaft-tilt allowance: the references carry a "
                  f"{abs(ctx.summary['reference_setup'].get('tilt_deg', 0)):g} deg shaft tilt, the CFD cases none; "
                  "C_P x cos^3(tilt) is the untilted-rotor estimate of the tilted-rotor C_P (not simulated; "
                  "first order, and the allowance also applies to C_T, alpha and the spanwise loads)",
                  ("run", "C_P", "C_P x cos^3(tilt)", "vs OLAF [%]", "vs OLAF force-integrated [%]"), rows_t)
        ctx.summary["tilt_adjusted"] = adj
    rotor_main(ctx, store, refs)


def interval_position(value, lo, hi) -> str:
    return "above" if value > hi else "below" if value < lo else "inside"


def rotor_main(ctx: Context, store, refs):
    """The four configurations of the report body against the reference intervals (and Fig. 3.1).

    The OLAF reference does not close (reported coefficients, shaft loads and the blade-force
    integral differ): the headline difference is given against the interval those values span,
    from the percentage over its top to the percentage over its bottom, never against one point.
    """
    keys = [k for k in MAIN_KEYS if k in store]
    if not keys:
        return
    interval = ctx.summary.get("reference_interval", {})
    cp_olaf = interval.get("cp", {}).get("olaf")
    ct_olaf = interval.get("ct", {}).get("olaf")
    cp_all = interval.get("cp", {}).get("spread")
    tilt = ctx.summary.get("tilt_adjusted", {})
    rows, summary = [], {}
    for key in keys:
        res, entry = store[key], {}
        cp_text = ct_text = tilt_text = "n/a"
        if cp_olaf:
            cp_text = interval_text(res["cp"], cp_olaf["lo"], cp_olaf["hi"])
            entry.update(cp_vs_olaf_top_pct=pct(res["cp"], cp_olaf["hi"]),
                         cp_vs_olaf_bottom_pct=pct(res["cp"], cp_olaf["lo"]),
                         cp_position=interval_position(res["cp"], cp_olaf["lo"], cp_olaf["hi"]))
        if cp_all:
            entry["cp_vs_spread_top_pct"] = pct(res["cp"], cp_all["hi"])
            entry["cp_vs_spread_bottom_pct"] = pct(res["cp"], cp_all["lo"])
        if ct_olaf:
            ct_text = interval_text(res["ct"], ct_olaf["lo"], ct_olaf["hi"])
            entry.update(ct_vs_olaf_top_pct=pct(res["ct"], ct_olaf["hi"]),
                         ct_vs_olaf_bottom_pct=pct(res["ct"], ct_olaf["lo"]),
                         ct_position=interval_position(res["ct"], ct_olaf["lo"], ct_olaf["hi"]))
        if key in tilt:
            tilt_text = fmt(tilt[key]["vs_olaf_pct"], 1, True)
        summary[key] = entry
        rows.append((res["label"], fmt(res["cp"]), fmt(res["ct"]), fmt(res["P_MW"], 2), fmt(res["T_MN"], 3),
                     fmt(res["drift_pct_per_rev"], 3, True), cp_text, tilt_text, ct_text))
    span = ""
    if cp_olaf and ct_olaf:
        span = (f" (C_P {fmt(cp_olaf['lo'], 4)} to {fmt(cp_olaf['hi'], 4)}, "
                f"C_T {fmt(ct_olaf['lo'], 4)} to {fmt(ct_olaf['hi'], 4)})")
    ctx.table("rotor_main", f"Rotor-level results of the four configurations: mean of the last {ctx.revs:g} "
              "complete revolutions; delta_n = (C_P,n - C_P,n-1)/C_P,n-1 in %/rev at the last simulated "
              "revolution n; 'over OLAF interval' = percent over the top and over the bottom of the interval "
              "spanned by the reported, shaft-derived and force-integrated OLAF values" + span +
              ", with the position of the run against it; the tilt column is the first-order allowance "
              "C_P x cos^3(tilt) over the reported OLAF C_P",
              ("configuration", "C_P", "C_T", "P [MW]", "T [MN]", "drift \u03b4_n [%/rev]",
               "C_P over OLAF interval [%]", "C_P x cos^3(tilt) over OLAF reported [%]",
               "C_T over OLAF interval [%]"), rows)
    ctx.summary["rotor_interval"] = summary
    rotor_figure(ctx, store, refs, keys, interval)


def rotor_figure(ctx: Context, store, refs, keys, interval):
    """Fig. 3.1: C_P and C_T of the four configurations on a zero-based axis, the references as bands."""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6))
    labels = [store[k]["label"].replace(", ", ",\n") for k in keys]
    colours = [dict(SPANWISE).get(k) for k in keys]
    x = np.arange(len(keys))
    for ax, name, qty in ((axes[0], "C_P", "cp"), (axes[1], "C_T", "ct")):
        values = [store[k][qty] for k in keys]
        top = max(values)
        spread, olaf = interval.get(qty, {}).get("spread"), interval.get(qty, {}).get("olaf")
        if spread:
            ax.axhspan(spread["lo"], spread["hi"], color="#d9d9d9", alpha=0.7, zorder=1,
                       label="range of the reference codes (all values)")
            top = max(top, spread["hi"])
        if olaf:
            ax.axhspan(olaf["lo"], olaf["hi"], color="#7f7f7f", alpha=0.45, zorder=2,
                       label="OLAF interval (force-integrated / shaft / reported)")
            top = max(top, olaf["hi"])
        ax.bar(x, values, color=colours, width=0.5, zorder=3)
        for xi, value in zip(x, values):
            ax.text(xi, value, f"{value:.3f}", ha="center", va="bottom", fontsize=7, zorder=4)
        for rk, rlabel, style in (("wisdem", "WISDEM (published)", "-"), ("ccblade", "CCBlade BEM", "-"),
                                  ("bem", "OpenFAST BEM (10.59 m/s, 7.56 rpm: different operating point)", "--")):
            if rk in refs:
                ax.axhline(refs[rk][qty], color=PALETTE[rk], ls=style, lw=1.2, zorder=2,
                           label=f"{rlabel} {refs[rk][qty]:.3f}")
        ax.set_xticks(x, labels, fontsize=7)
        ax.set(ylabel=name, ylim=(0, 1.12 * top), title=f"{name}, mean of the last {ctx.revs:g} revolutions")
        ax.grid(alpha=0.3, axis="y")
        ax.legend(fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    ctx.figure(fig, "fig06_rotor_coefficients.png")


# ----------------------------------------------------------------- step: configuration
def as_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def step_configuration(ctx: Context):
    """What the IEA runs were rendered with, and the projection width against the chord.

    Read from the rendered ``fvOptions`` of the headline ALM run (the D&S 20-revolution run;
    the Glauert-tip run when that one is absent) and from its time step.  The velocity-sampling
    ring radius of the case is ``velocitySampleRadius`` times the projection width epsilon (the
    solver scales it by ``calcProjectionEpsilon()``), not a length in metres.  The projection
    width is ``epsilon = 2 m_f h`` (m_f = ``meshFactor``, h = cube root of the cell volume, the
    finest cell of the rotor region): the mesh branch of the element, which is binding wherever
    the chord branch c/4 is smaller.
    """
    store = ctx.cache.get("long", {})
    key = next((k for k in ("t19_alm", "m3") if k in store), None)
    if key is None:
        return
    res = store[key]
    cfg, dt = res["config"], res.get("dt_s")
    factor = as_float(cfg.get("meshFactor"))
    ratio = as_float(cfg.get("velocitySampleRadius"))
    samples = as_float(cfg.get("nVelocitySamples"))
    summary = {"run": key, "steps_per_rev": res.get("steps_per_rev"), "dt_s": dt, "dt_rule": DT_RULE,
               "tip_correction": cfg.get("tipCorrection"), "glauert_tip": cfg.get("glauertTip"),
               "glauert_root": cfg.get("glauertRoot"), "near_tip": bool(cfg.get("nearTip")),
               "rotational_augmentation": cfg.get("rotationalAugmentation"),
               "dynamic_stall": cfg.get("dynamicStall")}
    if ratio is not None:
        summary["sampling_radius_over_epsilon"] = ratio
    if samples is not None:
        summary["sampling_points"] = int(samples)
    if factor is not None:
        summary["mesh_factor"] = factor
    h = dt * OMEGA * ROTOR_RADIUS / DT_RULE if dt else None
    if h is not None:
        summary["h_m"] = h
    blade = ctx.data_root / "data" / "iea15mw_blade.csv"
    if h is not None and factor is not None and blade.is_file():
        epsilon = 2.0 * factor * h
        summary["epsilon_m"] = epsilon
        if ratio is not None:
            summary["sampling_radius_m"] = ratio * epsilon
        rows = read_csv(blade)
        chord = [float(r["chord_m"]) for r in rows]
        keep = sorted({0, len(rows) // 8, len(rows) // 4, len(rows) // 2, 3 * len(rows) // 4,
                       7 * len(rows) // 8, len(rows) - 1})
        summary["quarter_chord_max_m"] = max(chord) / 4.0
        summary["epsilon_over_chord"] = {str(i): epsilon / chord[i] for i in keep}
        radius = [float(r["r_over_R"]) for r in rows]
        tip = len(rows) - 1
        nearest = lambda target: min(range(len(rows)), key=lambda i: abs(radius[i] - target))  # noqa: E731
        stations = [("maximum chord", chord.index(max(chord))), ("mid-span", nearest(0.5)),
                    ("r/R 0.88", nearest(0.88)), ("tip chord", tip)]
        summary["epsilon_over_chord_stations"] = [
            {"station": name, "index": i, "r_over_R": radius[i], "epsilon_over_chord": epsilon / chord[i]}
            for name, i in stations if name == "tip chord" or i != tip]
        # station-keyed values for the report prose (the index-keyed dicts above depend on the blade file)
        named = dict(zip(("max_chord", "mid_span", "r088", "tip"), (i for _, i in stations)))
        summary["epsilon_over_chord_at"] = {k: epsilon / chord[i] for k, i in named.items()}
        summary["chord_over_h_at"] = {k: chord[i] / h for k, i in named.items()}
        summary["r_over_R_at"] = {k: radius[i] for k, i in named.items()}
        summary["chord_over_h"] = {str(i): chord[i] / h for i in keep}
        summary["chord_over_h_max"] = max(chord) / h
        ctx.table("epsilon_ratio", "Projection width of the IEA runs against the local chord: epsilon = 2 m_f h "
                  "(m_f = meshFactor as rendered, h = finest cell = dt Omega R / 0.95, assuming every element "
                  "lies in the finest refinement region); the ALM velocity-sampling "
                  "ring is concentric with the element and has the radius velocitySampleRadius x epsilon",
                  ("station", "r/R", "chord [m]", "epsilon [m]", "epsilon/c", "chord/h"),
                  [(i, fmt(float(rows[i]["r_over_R"]), 3), fmt(chord[i], 3), fmt(epsilon, 2),
                    fmt(epsilon / chord[i], 2), fmt(chord[i] / h, 2)) for i in keep])
    ctx.summary["configuration"] = {"iea": summary}
    configuration_table(ctx, store, summary)


def configuration_table(ctx: Context, store, summary):
    """The IEA configuration against the production definition (read from the rendered cases)."""
    cells = ctx.summary.get("mesh", {}).get("cells", {}).get("m3")
    sampling = "n/a"
    if "sampling_points" in summary and "sampling_radius_over_epsilon" in summary:
        sampling = (f"ALM: ring: {summary['sampling_points']} points on a circle of radius "
                    f"{summary['sampling_radius_over_epsilon']:.1f} epsilon around the element")
        if "sampling_radius_m" in summary:
            sampling += f" ({summary['sampling_radius_m']:.1f} m with epsilon = {summary['epsilon_m']:.2f} m)"
        sampling += "; ASM: chord strips (the ring is not used)"
    arms = [f"{name}: {tip_label(store[key]['config'])}" for name, key in
            (("D&S arms", "t19_alm"), ("Glauert arms", "m3")) if key in store]
    near = "F_Cl on" if summary["near_tip"] else "none (the three-rotor runs of §3.7 have it)"
    width = "n/a"
    if "epsilon_m" in summary:
        width = (f"epsilon = 2 m_f h with m_f = {summary['mesh_factor']:g} and h = {summary['h_m']:.2f} m the finest "
                 f"cell: {summary['epsilon_m']:.2f} m for ALM and ASM; the chord branch c/4 (at most "
                 f"{summary['quarter_chord_max_m']:.2f} m) is smaller everywhere")
        ratios = []
        for s in summary.get("epsilon_over_chord_stations", []):
            value = f"{s['epsilon_over_chord']:.1f}" if s["station"] == "tip chord" else f"{s['epsilon_over_chord']:.2f}"
            where = (f"at r/R {s['r_over_R']:.2f}" if s["station"] == "r/R 0.88" else
                     f"at the {s['station']}" if s["station"] in ("maximum chord", "tip chord") else f"at {s['station']}")
            if s["station"] in ("maximum chord", "mid-span"):
                where += f" (r/R {s['r_over_R']:.2f})"
            ratios.append(f"{value} {where}")
        if ratios:
            width += "; epsilon/c = " + ", ".join(ratios)
    step = "n/a"
    if summary.get("dt_s"):
        step = (f"fixed dt = {summary['dt_s']:.4f} s from the platform rule dt = {summary['dt_rule']:.2f} x finest "
                f"cell / tip speed: {summary['steps_per_rev']} steps per revolution, the tip moves "
                f"{summary['dt_rule']:.2f} of a cell per step")
    mesh = (f"blockMesh background with snappyHexMesh refinement around the rotor; finest cell "
            f"{summary['h_m']:.2f} m, {cells:,} cells; domain 3 D upstream, 7 D downstream, +-3 D lateral "
            "(D = 2R)") if cells and "h_m" in summary else "n/a"
    averaging = "mean of the last complete revolutions"
    if "t19_alm" in store:
        first, final = store["t19_alm"]["revs"]
        total = store["t19_alm"]["revs_complete"].split("-")[1]
        averaging = f"mean of the last {final - first + 1} revolutions (revs {first}-{final} of {total})"
    headline = store[summary["run"]]["config"]
    others = [(RUNS[k].label, v["config"]) for k, v in store.items() if k != summary["run"] and k in RUNS]
    ref = PHASE_VI_DEFINITION
    rows = [("velocity sampling", sampling, ref["velocity sampling"]),
            ("tip and root treatment", "; ".join(arms) or "n/a", ref["tip and root treatment"]),
            ("near-tip correction F_Cl", near, ref["near-tip correction F_Cl"]),
            ("projection width", width, ref["projection width"]),
            ("time step", step, ref["time step"]),
            ("mesh", mesh, ref["mesh"]),
            ("solver and inflow", solver_inflow_label(headline), ref["solver and inflow"]),
            ("averaging", averaging, ref["averaging"]),
            ("switched off", switched_off_label(headline, others), ref["switched off"])]
    ctx.table("iea_configuration", "The IEA configuration against the production definition. IEA column: read "
              "from the rendered case dictionaries and the time step of the runs; Phase VI column: quoted from "
              "§1.2 and §2.3 of the report",
              ("item", "IEA configuration (this section)", "production definition (Phase VI)"), rows)


def step_label_map(ctx: Context):
    """Label to run-directory map of every run that is on disk (App. C.1)."""
    store = ctx.cache.get("long", {})
    rows = []
    for key in MESH_KEYS:
        run = RUNS[key]
        path = ctx.run_dir(run)
        if path is None:
            continue
        cfg = parse_config(path)
        rows.append((MESH_LABELS[key], run.model, run.subdir, "<data-root>/runs", tip_label(cfg), run.library,
                     "1-4 (screening horizon)",
                     "mesh of the screening" + ("; same directory as the run 'ALM, Glauert tip, 20 rev'"
                                                if key == "m3" else "")))
    for run in CATALOGUE:
        if run.key in MESH_KEYS and run.key != "m3":
            continue
        if run.key not in store:
            continue
        res = store[run.key]
        rows.append((run.label, run.model, run.subdir, "<t19-root>" if run.root == "t19" else "<data-root>/runs",
                     tip_label(res["config"]), run.library, res["revs_complete"], run.note))
    if rows:
        ctx.table("label_map", "Run labels of the report and the run directories they stand for (only runs "
                  "found on disk); library = version of the turbinesFoam library the run was made with",
                  ("label", "model", "run directory", "data root", "tip/root as rendered", "library",
                   "revs complete", "note"), rows)


#: Controlled pairs: (label, run B, run A); the table reports B over A.
PAIRS = (
    ("ASM over ALM, Glauert tip + root", "asm_g", "m3"),
    ("ASM over ALM, D&S tip + Glauert root", "t19_asm", "t19_alm"),
    ("D&S tip over Glauert tip (same library, continuation revs)", "ds_cont", "ctrl"),
    ("Du-Selig rotational augmentation on over off", "ra", "m3"),
    ("nacelle on over off", "nac_on", "nac_off"),
)


#: the pairs of the body table (the blade model and the tip treatment); the others are in the appendix table
MAIN_PAIRS = tuple(label for label, *_ in PAIRS[:3])


def step_pairs(ctx: Context):
    store = ctx.cache.get("long", {})
    rows, summary = [], {}
    for label, b, a in PAIRS:
        if a not in store or b not in store:
            ctx.note(f"pair: {label}", "-", "missing", "one arm of the pair is not on disk")
            continue
        sa, sb = store[a], store[b]
        entry = {"cp_pct": pct(sb["cp"], sa["cp"]), "ct_pct": pct(sb["ct"], sa["ct"]),
                 "cq_pct": pct(sb["cq"], sa["cq"])}
        summary[f"{b}_over_{a}"] = entry
        rows.append((label, f"{sb['revs'][0]}-{sb['revs'][1]} / {sa['revs'][0]}-{sa['revs'][1]}",
                     fmt(sb["cp"], 4), fmt(sa["cp"], 4), fmt(entry["cp_pct"], 2, True),
                     fmt(entry["ct_pct"], 2, True), fmt(entry["cq_pct"], 2, True)))
    if rows:
        header = ("pair", "mean of revs B / A", "C_P B", "C_P A", "C_P [%]", "C_T [%]", "C_Q [%]")
        ctx.table("model_pairs", "Controlled pairs at the rotor level (B over A; mean of the revolutions of B / A)",
                  header, rows)
        ctx.table("model_pairs_main", "Controlled pairs at the rotor level: the blade model and the tip treatment (B over A; "
                  "mean of the revolutions of B / A); the rotational-augmentation and nacelle pairs: App. C.3",
                  header, [row for row in rows if row[0] in MAIN_PAIRS])
    ctx.summary["pairs"] = summary


# -------------------------------------------------------------------- step: spanwise
def run_profile(ctx: Context, run: Run):
    path = ctx.run_dir(run)
    if path is None:
        return None
    elem = path / "postProcessing" / "actuatorLineElements" / run.span_time
    if not elem.is_dir():
        ctx.note(f"{run.label} element CSVs", elem, "missing")
        return None
    profile, _ = cs._read_profile(path, run.span_time, ctx.revs, RPM_RATED)
    ctx.note(f"{run.label} element CSVs", elem, "found", f"{len(profile)} elements, blade 1")
    return profile


def interp_stats(ours_rr, ours_val, ref_rr, ref_val, lo=POOLED[0], hi=POOLED[1]):
    """Station-wise relative difference of ours over the reference interpolated onto
    our stations, for ``lo <= r/R <= hi``."""
    ref_rr, ref_val = np.asarray(ref_rr, float), np.asarray(ref_val, float)
    order = np.argsort(ref_rr)
    ours_rr, ours_val = np.asarray(ours_rr, float), np.asarray(ours_val, float)
    mask = (ours_rr >= lo) & (ours_rr <= hi) & (ours_rr >= ref_rr.min()) & (ours_rr <= ref_rr.max())
    if not mask.any():
        return None
    ref_i = np.interp(ours_rr[mask], ref_rr[order], ref_val[order])
    rel = 100.0 * (ours_val[mask] - ref_i) / ref_i
    diff = ours_val[mask] - ref_i
    return {"n": int(mask.sum()), "mean_pct": float(rel.mean()),
            "rms_pct": float(np.sqrt(np.mean(rel**2))), "max_abs_pct": float(np.abs(rel).max()),
            "r_at_max": float(ours_rr[mask][np.abs(rel).argmax()]),
            "mean_diff": float(diff.mean()), "rms_diff": float(np.sqrt(np.mean(diff**2)))}


def load_plane_reference(path: Path):
    """AeroDyn per-node table -> arrays with the rotor-plane pair (cx, cy).

    ``Cn``/``Ct`` are the chord-frame coefficients; ``compare_spanwise.plane_components``
    rotates them by ``theta = twist`` (pitch 0), exactly as the committed tool does.
    """
    table = cs._twist_table()
    rows = read_csv(path)
    out = {k: [] for k in ("r_over_R", "alpha_deg", "cn", "ct", "cx", "cy")}
    for row in rows:
        rr = float(row["r_over_R"])
        cx, cy = cs.plane_components(float(row["Cn"]), float(row["Ct"]), cs.theta_deg(rr, 0.0, table))
        for key, value in (("r_over_R", rr), ("alpha_deg", float(row["Alpha"])), ("cn", float(row["Cn"])),
                           ("ct", float(row["Ct"])), ("cx", cx), ("cy", cy)):
            out[key].append(value)
    return {k: np.array(v) for k, v in out.items()}


#: reference key -> (label, columns compared with the run's (c_n, c_t)).
REFERENCE_COLUMNS = {"ccblade": ("CCBlade BEM", ("cn", "ct")), "olaf": ("OLAF (15 rev)", ("cx", "cy"))}


def step_spanwise(ctx: Context):
    ref_arr = {}
    store_path = ctx.store
    if store_path.is_file():
        refs = cs.load_reference_profiles(store_path, ("ccblade-bem", "olaf-fvw"))
        ref_arr["ccblade"] = {k: np.array([p.get(k, np.nan) for p in refs["ccblade-bem"]])
                              for k in ("r_over_R", "alpha_deg", "cn", "ct")}
        ref_arr["olaf_store"] = {k: np.array([p.get(k, np.nan) for p in refs["olaf-fvw"]])
                                 for k in ("r_over_R", "alpha_deg", "cn", "ct", "cx", "cy")}
    olaf_path = ctx.data_root / "reference" / "olaf-15rev" / "spanwise_olaf.csv"
    if olaf_path.is_file():
        ref_arr["olaf"] = load_plane_reference(olaf_path)
        ctx.note("OLAF 15-rev spanwise table", olaf_path, "found")
    else:
        ctx.note("OLAF 15-rev spanwise table", olaf_path, "missing")
    bem_path = ctx.data_root / "reference" / "olaf-15rev" / "spanwise_bem.csv"
    if bem_path.is_file():
        ref_arr["bem_of"] = load_plane_reference(bem_path)
        ctx.note("OpenFAST BEM spanwise table", bem_path, "found", "10.59 m/s, 7.56 rpm")
    else:
        ctx.note("OpenFAST BEM spanwise table", bem_path, "missing")
    ctx.cache["span_refs"] = ref_arr

    # provenance check: the olaf-fvw block of the store against the 15-rev table it must be imported from
    if "olaf" in ref_arr and "olaf_store" in ref_arr:
        rows = []
        for lo, hi in BANDS + (POOLED,):
            vals = []
            for key in ("olaf_store", "olaf"):
                ra = ref_arr[key]
                sel = (ra["r_over_R"] >= lo) & (ra["r_over_R"] < hi)
                vals.append([float(np.nanmean(ra[q][sel])) if sel.any() else None
                             for q in ("alpha_deg", "cx", "cy")])
            rows.append((f"{lo:g}-{hi:g}", *[fmt(v, 3) for v in vals[0]], *[fmt(v, 3) for v in vals[1]],
                         *[fmt(pct(b, a), 1, True) for a, b in zip(vals[0], vals[1])]))
        ctx.table("olaf_store_vs_15rev", "Provenance check: 'olaf-fvw' block of the reference store against the "
                  "15-revolution OLAF table (reference/olaf-15rev) it is imported from; band means",
                  ("band r/R", "store alpha [deg]", "store cx", "store cy", "15rev alpha [deg]", "15rev cx",
                   "15rev cy", "alpha diff [%]", "cx diff [%]", "cy diff [%]"), rows)

    profiles, columns = {}, {}
    for key, _colour in SPANWISE:
        run = RUNS[key]
        profile = run_profile(ctx, run)
        if profile is None:
            continue
        profiles[key] = profile
        rr = np.array([cs.r_over_r(e) for e in profile])
        columns[key] = {"rr": rr, "alpha": np.array([e["alpha_deg"] for e in profile]),
                        "cn": np.array([e["c_ref_n"] for e in profile]),
                        "ct": np.array([e["c_ref_t"] for e in profile]),
                        "cl": np.array([e["cl"] for e in profile]),
                        "cd": np.array([e["cd"] for e in profile]),
                        "fn": np.array([e["f_ref_n"] for e in profile]) * RHO,
                        "ft": np.array([e["f_ref_t"] for e in profile]) * RHO}
        ctx.out.mkdir(parents=True, exist_ok=True)
        with (ctx.out / f"spanwise_{key}.csv").open("w", encoding="utf-8", newline="") as h:
            w = csv.writer(h)
            w.writerow(("r_over_R", "alpha_deg", "cl", "cd", "c_n", "c_t", "Fn_N_per_m", "Ft_N_per_m"))
            for i in range(len(rr)):
                c = columns[key]
                w.writerow([f"{c[name][i]:.6g}" for name in ("rr", "alpha", "cl", "cd", "cn", "ct", "fn", "ft")])
        ctx.written.append(f"spanwise_{key}.csv")
    if not profiles:
        return
    ctx.cache["spanwise"] = columns
    live = [k for k in REFERENCE_COLUMNS if k in ref_arr]

    # ASM over ALM, band by band, with the repository's own two-run comparison
    pair_rows, pair_summary = [], {}
    for name_a, name_b, tag in (("t19_alm", "t19_asm", "D&S + Glauert root"), ("m3", "asm_g", "Glauert tip + root")):
        if name_a not in profiles or name_b not in profiles:
            continue
        results = cs.compare_profiles(profiles[name_a], RUNS[name_a].label, profiles[name_b], RUNS[name_b].label,
                                      bands=BANDS)
        for item in results:
            if not item["stations"]:
                continue
            band = f"{item['band'][0]:g}-{item['band'][1]:g}"
            pair_rows.append((tag, band, item["stations"], fmt(item["alpha_a"], 2), fmt(item["alpha_b"], 2),
                              fmt(item["delta_alpha"], 2, True), fmt(item["c_n_ratio"], 3), fmt(item["c_t_ratio"], 3)))
            pair_summary.setdefault(tag, {})[band] = {"d_alpha": item["delta_alpha"],
                                                      "cn_ratio": item["c_n_ratio"], "ct_ratio": item["c_t_ratio"]}
    if pair_rows:
        ctx.table("asm_vs_alm_bands", "ASM over ALM by r/R band (compare_spanwise.compare_profiles; "
                  "alpha difference B - A, c_n and c_t ratios B / A)",
                  ("pair", "band r/R", "stations", "alpha ALM [deg]", "alpha ASM [deg]", "d alpha [deg]",
                   "c_n ASM/ALM", "c_t ASM/ALM"), pair_rows)
        ctx.summary["asm_vs_alm_bands"] = pair_summary

    # band table (band means of the profile and of the reference stations in the band)
    band_rows, summary = [], {}
    for key in profiles:
        c = columns[key]
        for band in BANDS + (POOLED,):
            lo, hi = band
            sel = (c["rr"] >= lo) & (c["rr"] < hi)
            if not sel.any():
                continue
            entry = {"alpha": float(c["alpha"][sel].mean()), "cn": float(c["cn"][sel].mean()),
                     "ct": float(c["ct"][sel].mean())}
            row = [RUNS[key].label, f"{lo:g}-{hi:g}", int(sel.sum()), fmt(entry["alpha"], 2),
                   fmt(entry["cn"], 4), fmt(entry["ct"], 4)]
            for src in REFERENCE_COLUMNS:
                ra = ref_arr.get(src)
                rs = None if ra is None else (ra["r_over_R"] >= lo) & (ra["r_over_R"] < hi)
                if ra is None or not rs.any():
                    row += ["n/a", "n/a", "n/a"]
                    continue
                qn, qt = REFERENCE_COLUMNS[src][1]
                r_alpha = float(np.nanmean(ra["alpha_deg"][rs]))
                r_n, r_t = float(np.nanmean(ra[qn][rs])), float(np.nanmean(ra[qt][rs]))
                entry[src] = {"alpha": r_alpha, "cn": r_n, "ct": r_t, "d_alpha": entry["alpha"] - r_alpha,
                              "cn_ratio": entry["cn"] / r_n, "ct_ratio": entry["ct"] / r_t}
                row += [fmt(entry["alpha"] - r_alpha, 2, True), fmt(entry["cn"] / r_n, 3),
                        fmt(entry["ct"] / r_t, 3)]
            band_rows.append(row)
            summary.setdefault(key, {})[f"{lo:g}-{hi:g}"] = entry
    ctx.table("spanwise_bands", "Spanwise band means of blade 1 over the averaging window (mean of the "
              "last revolutions); ratios are run / reference (run c_n, c_t = rotor-plane pair; CCBlade = plane "
              "pair; OLAF 15-rev rotated from the chord frame by compare_spanwise.plane_components)",
              ("run", "band r/R", "stations", "alpha [deg]", "c_n", "c_t",
               "d alpha vs CCBlade [deg]", "c_n / CCBlade", "c_t / CCBlade",
               "d alpha vs OLAF [deg]", "c_n / OLAF", "c_t / OLAF"), band_rows)
    ctx.summary["spanwise_bands"] = summary
    main_rows = []
    for band in BANDS + (POOLED,):
        name = f"{band[0]:g}-{band[1]:g}"
        row = [name]
        for key in ("t19_alm", "t19_asm", "m3"):
            ratios = summary.get(key, {}).get(name, {}).get("olaf", {})
            row += [fmt(ratios.get("cn_ratio"), 3), fmt(ratios.get("ct_ratio"), 3)]
        main_rows.append(row)
    ctx.table("spanwise_main", "Rotor-plane c_n and c_t of blade 1 over the 15-revolution OLAF profile by "
              "r/R band (ratio run / OLAF; D&S = Dag-Sorensen tip correction; mean of the last revolutions)",
              ("band r/R",) + tuple(f"{MAIN_TAGS[k]} {q}/OLAF" for k in ("t19_alm", "t19_asm", "m3")
                                    for q in ("c_n", "c_t")), main_rows)

    # station-wise agreement statistics on 0.3 <= r/R <= 0.9
    stat_rows, stats = [], {}
    for key in profiles:
        c = columns[key]
        for src in live:
            ra = ref_arr[src]
            qn, qt = REFERENCE_COLUMNS[src][1]
            for name, ours, ref in (("alpha [deg]", c["alpha"], ra["alpha_deg"]),
                                    ("c_n", c["cn"], ra[qn]), ("c_t", c["ct"], ra[qt])):
                st = interp_stats(c["rr"], ours, ra["r_over_R"], ref)
                if st is None:
                    continue
                stats.setdefault(key, {}).setdefault(src, {})[name] = st
                unit_diff = f"{st['mean_diff']:+.3f}" if name.startswith("alpha") else ""
                stat_rows.append((RUNS[key].label, REFERENCE_COLUMNS[src][0], name, st["n"],
                                  fmt(st["mean_pct"], 1, True), fmt(st["rms_pct"], 1),
                                  fmt(st["max_abs_pct"], 1), fmt(st["r_at_max"], 3), unit_diff))
    ctx.table("spanwise_stats", "Station-wise agreement on 0.3 <= r/R <= 0.9 (reference interpolated "
              "onto the run stations; relative difference 100 (run - ref)/ref)",
              ("run", "reference", "quantity", "stations", "mean [%]", "RMS [%]", "max |dev| [%]",
               "r/R at max", "mean alpha diff [deg]"), stat_rows)
    ctx.summary["spanwise_stats"] = stats

    # figures
    styles = {"ccblade": ("--", PALETTE["ccblade"], "CCBlade BEM"),
              "olaf": ("-", PALETTE["olaf"], "OLAF (15 rev)"), "bem_of": (":", PALETTE["bem"],
                                                                         "OpenFAST BEM (10.59 m/s)")}
    for name, ylabel, fig_name in (("cn", "normal coefficient c_n (rotor plane)", "fig07_spanwise_cn.png"),
                                   ("ct", "tangential coefficient c_t (rotor plane)", "fig08_spanwise_ct.png"),
                                   ("alpha", "angle of attack [deg]", "fig09_spanwise_alpha.png")):
        fig, axes = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw={"width_ratios": [3, 1.6]})
        for key, colour in SPANWISE:
            if key in columns:
                c = columns[key]
                axes[0].plot(c["rr"], c[name], color=colour, lw=1.3, label=RUNS[key].label)
        for src, (ls, colour, label) in styles.items():
            ra = ref_arr.get(src)
            if ra is None:
                continue
            col = {"cn": {"ccblade": "cn", "olaf": "cx", "bem_of": "cx"},
                   "ct": {"ccblade": "ct", "olaf": "cy", "bem_of": "cy"},
                   "alpha": {"ccblade": "alpha_deg", "olaf": "alpha_deg", "bem_of": "alpha_deg"}}[name][src]
            axes[0].plot(ra["r_over_R"], ra[col], ls, color=colour, lw=1.1, label=label)
        axes[0].set(xlabel="r/R", ylabel=ylabel, xlim=(0.1, 1.0))
        if name == "alpha":
            axes[0].set_ylim(0, 22)
        axes[0].grid(alpha=0.3)
        axes[0].legend(fontsize=6.5)
        keys = [k for k, _ in SPANWISE if k in columns]
        primary = keys[0]
        c = columns[primary]
        for src in live:
            ra = ref_arr[src]
            qn, qt = REFERENCE_COLUMNS[src][1]
            col = {"cn": qn, "ct": qt, "alpha": "alpha_deg"}[name]
            ref_i = np.interp(c["rr"], ra["r_over_R"], ra[col])
            axes[1].plot(c["rr"], c[name] - ref_i if name == "alpha" else c[name] / ref_i,
                         color=styles[src][1], label=f"{'minus' if name == 'alpha' else 'over'} {REFERENCE_COLUMNS[src][0]}")
        axes[1].axhline(0.0 if name == "alpha" else 1.0, color="k", lw=0.6)
        axes[1].set(xlabel="r/R", ylabel="difference [deg]" if name == "alpha" else "ratio",
                    xlim=(0.1, 1.0), ylim=(-4, 4) if name == "alpha" else (0.5, 1.5))
        axes[1].grid(alpha=0.3)
        axes[1].set_title(RUNS[primary].label, fontsize=7)
        axes[1].legend(fontsize=6)
        ctx.figure(fig, fig_name)

    # band-ratio bars for the primary ALM arm and the ASM arm
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
    bands = [b for b in BANDS if f"{b[0]:g}-{b[1]:g}" in summary.get("t19_alm", {})] or list(BANDS)
    xs = np.arange(len(bands))
    for ax, (qty, title) in zip(axes, (("cn_ratio", "c_n / reference"), ("ct_ratio", "c_t / reference"),
                                       ("d_alpha", "alpha - reference [deg]"))):
        for j, (key, src) in enumerate((("t19_alm", "ccblade"), ("t19_alm", "olaf"),
                                        ("t19_asm", "ccblade"), ("t19_asm", "olaf"))):
            if key not in summary:
                continue
            vals = [summary[key].get(f"{b[0]:g}-{b[1]:g}", {}).get(src, {}).get(qty, np.nan) for b in bands]
            ax.bar(xs + (j - 1.5) * 0.2, vals, width=0.2,
                   label=f"{RUNS[key].model} vs {REFERENCE_COLUMNS[src][0]}")
        ax.set_xticks(xs, [f"{b[0]:g}-{b[1]:g}" for b in bands])
        ax.set(title=title, xlabel="r/R band")
        if qty != "d_alpha":
            ax.axhline(1.0, color="k", lw=0.6)
            ax.set_ylim(0.5, 1.6)
        ax.grid(alpha=0.3, axis="y")
    axes[0].legend(fontsize=6.5)
    ctx.figure(fig, "fig10_band_ratios.png")


# ---------------------------------------------------------------- step: torque split
def step_torque(ctx: Context):
    columns, forces = ctx.cache.get("spanwise"), ctx.cache.get("olaf_forces")
    if not columns or forces is None:
        return
    rows, summary = [], {}
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))
    edges = [(0.0, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.0001)]
    olaf_r = forces["radius"]
    olaf_q = N_BLADES * forces["fy"] * olaf_r
    olaf_cum = N_BLADES * np.concatenate([[0.0], np.cumsum(
        0.5 * (forces["fy"][1:] * olaf_r[1:] + forces["fy"][:-1] * olaf_r[:-1]) * np.diff(olaf_r))])
    axes[0].plot(olaf_r / ROTOR_RADIUS, olaf_q / 1e3, "-", color=PALETTE["olaf"], marker=".",
                 label="OLAF (force-integrated)")
    axes[1].plot(olaf_r / ROTOR_RADIUS, olaf_cum * OMEGA / P_DYN, color=PALETTE["olaf"], label="OLAF")
    dr = cs.BLADE_SPAN / 147.0
    for key, colour in SPANWISE:
        if key not in columns:
            continue
        c = columns[key]
        radius = c["rr"] * ROTOR_RADIUS
        n_el = len(radius)
        dr_el = cs.BLADE_SPAN / n_el if n_el else dr
        dq = N_BLADES * c["ft"] * radius                       # [N] per metre of span
        cum = np.cumsum(dq * dr_el) * OMEGA / P_DYN
        axes[0].plot(c["rr"], dq / 1e3, color=colour, label=RUNS[key].label)
        axes[1].plot(c["rr"], cum, color=colour, label=RUNS[key].label)
        entry = {"cp_integrated": float(cum[-1])}
        for lo, hi in edges:
            sel = (c["rr"] >= lo) & (c["rr"] < hi)
            entry[f"{lo:g}-{min(hi, 1.0):g}"] = float((dq[sel] * dr_el).sum() * OMEGA / P_DYN)
        summary[key] = entry
    olaf_entry = {"cp_integrated": float(olaf_cum[-1] * OMEGA / P_DYN)}

    def olaf_at(edge):
        """Cumulative OLAF torque at ``r/R = edge`` (0 inboard of the first node)."""
        return float(np.interp(edge * ROTOR_RADIUS, olaf_r, olaf_cum, left=0.0))

    for lo, hi in edges:
        olaf_entry[f"{lo:g}-{min(hi, 1.0):g}"] = (olaf_at(min(hi, 1.0)) - olaf_at(lo)) * OMEGA / P_DYN
    summary["olaf"] = olaf_entry
    names = [f"{lo:g}-{min(hi, 1.0):g}" for lo, hi in edges]
    for key, entry in summary.items():
        label = "OLAF (force-integrated)" if key == "olaf" else RUNS[key].label
        rows.append([label, fmt(entry["cp_integrated"], 4)] + [fmt(entry.get(n), 4) for n in names])
    ctx.table("torque_distribution", "Power coefficient contribution per r/R band "
              "(integral of 3 Ft r dr x Omega / (0.5 rho A V^3)); OLAF uses its AeroDyn node forces "
              "rotated into the rotor plane, trapezoid rule",
              ["run", "integrated C_P"] + [f"band {n}" for n in names], rows)
    ctx.summary["torque_distribution"] = summary
    excess_rows, excess = [], {}
    for key, entry in summary.items():
        if key == "olaf":
            continue
        diff = {n: entry.get(n, 0.0) - olaf_entry.get(n, 0.0) for n in names}
        total = entry["cp_integrated"] - olaf_entry["cp_integrated"]
        outboard = sum(diff[n] for n in names if float(n.split("-")[0]) >= 0.7)
        share = 100.0 * outboard / total if total else None
        excess[key] = {"total": total, "bands": diff, "outboard_share_pct": share}
        excess_rows.append([RUNS[key].label, fmt(total, 4, True)] + [fmt(diff[n], 4, True) for n in names]
                           + [fmt(share, 0)])
    if excess_rows:
        ctx.table("torque_excess", "Power-coefficient (C_P) excess over the force-integrated OLAF profile by band "
                  "(run minus OLAF); last column = share of the total excess lying at r/R >= 0.7",
                  ["run", "total excess"] + [f"band {n}" for n in names] + ["share at r/R >= 0.7 [%]"],
                  excess_rows)
        ctx.summary["torque_excess"] = excess
    axes[0].set(xlabel="r/R", ylabel="dQ/dr, 3 blades [kN m / m]", title="Torque per unit span")
    axes[1].set(xlabel="r/R", ylabel="cumulative C_P", title="Cumulative power coefficient")
    for ax in axes:
        ax.grid(alpha=0.3)
        ax.legend(fontsize=6.5)
    ctx.figure(fig, "fig11_torque_distribution.png")


# ------------------------------------------------------------------------- IEA-22
def step_iea22(ctx: Context):
    root, runs = ctx.iea22_root, ctx.iea22_runs
    if not root.is_dir():
        ctx.note("IEA-22 analysis", root, "missing", "no IEA-22 root; section reports the state only")
        return
    out = {}
    alm = runs / "iea22mw-l2-ds"
    if (alm / "postProcessing" / "turbines").is_dir():
        table, _ = rev_table(alm)
        plat = plateau(table, ctx.revs)
        done = [e["rev"] for e in table if not e["partial"]]
        ctx.note("IEA-22 ALM L2 D&S run", alm, "found", f"revs 1-{done[-1]} complete")
        if plat:
            out["alm"] = plat | {"revs_total": table[-1]["rev"]}
    else:
        ctx.note("IEA-22 ALM L2 D&S run", alm, "missing")
    metrics = {}
    for key, path in (("olaf", runs / "iea22mw-olaf-dp" / "metrics.json"),
                      ("bem", root / "analysis" / "bem-rated-metrics.json")):
        data = read_optional_json(ctx, f"IEA-22 {key} metrics", path, required=("cp", "ct", "cq"))
        if data is not None:                      # an unreadable or incomplete file is skipped like an absent one
            metrics[key] = data
            ctx.note(f"IEA-22 {key} metrics", path, "found")
    rows = []
    for key, label in (("olaf", "OpenFAST OLAF (double precision)"), ("bem", "OpenFAST BEM")):
        if key in metrics:
            m = metrics[key]
            rows.append((label, fmt(m["cp"]), fmt(m["ct"]), fmt(m["cq"], 5),
                         fmt(m.get("cp_ad"), 4), fmt(m.get("ct_ad"), 4)))
    if "alm" in out:
        a = out["alm"]
        rows.append(("ALM, D&S tip", fmt(a["cp"]), fmt(a["ct"]), fmt(a["cq"], 5), "", ""))
    if rows:
        ctx.table("iea22_rotor", "IEA-22-280-RWT rated point (11.134927 m/s, 6.853997 rpm, pitch "
                  "4.127462 deg, tilt off), illustrative only (one mesh, one run, no time-step study): ALM against "
                  "the OpenFAST references (C_P, C_T and C_Q of the ALM are the module outputs, those of OpenFAST are "
                  "re-derived from its rotor loads with the CFD normalisation; 'reported' = the coefficients the AeroDyn "
                  "module itself reports)", ("case", "C_P", "C_T", "C_Q", "C_P (reported)", "C_T (reported)"), rows)
    summary = {"alm": {k: v for k, v in out.get("alm", {}).items() if isinstance(v, (int, float, tuple))},
               "metrics": {k: {kk: vv for kk, vv in v.items() if isinstance(vv, (int, float))}
                           for k, v in metrics.items()}}
    if "alm" in out:
        for key in metrics:
            summary.setdefault("alm_vs", {})[key] = {
                "cp_pct": pct(out["alm"]["cp"], metrics[key]["cp"]),
                "ct_pct": pct(out["alm"]["ct"], metrics[key]["ct"])}
    # spanwise ratios from the committed comparison CSVs
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    have = False
    band_rows = []
    for src, label, colour in (("olaf-fvw", "OLAF", PALETTE["olaf"]), ("openfast-bem", "BEM", PALETTE["bem"])):
        path = root / "analysis" / f"alm-vs-{src}-rev22-23.csv"
        if not path.is_file():
            ctx.note(f"IEA-22 spanwise vs {src}", path, "missing")
            continue
        ctx.note(f"IEA-22 spanwise vs {src}", path, "found")
        data = read_csv(path)
        rr = np.array([float(r["r_over_R"]) for r in data])
        da = np.array([float(r["dalpha_deg"]) for r in data])
        cn = np.array([float(r["cn_ratio"]) for r in data])
        axes[0].plot(rr, cn, color=colour, label=f"ALM / {label}")
        axes[1].plot(rr, da, color=colour, label=f"ALM - {label}")
        have = True
        for lo, hi in ((0.1, 0.3), (0.3, 0.5), (0.5, 0.8), (0.8, 0.95), (0.95, 1.0001)):
            sel = (rr >= lo) & (rr < hi)
            if sel.any():
                band_rows.append((label, f"{lo:g}-{min(hi, 1.0):g}", int(sel.sum()),
                                  fmt(da[sel].mean(), 2, True), fmt(cn[sel].mean(), 3)))
                summary.setdefault("bands", {}).setdefault(label, {})[f"{lo:g}-{min(hi, 1.0):g}"] = {
                    "d_alpha": float(da[sel].mean()), "cn_ratio": float(cn[sel].mean())}
    if have:
        axes[0].axhline(1.0, color="k", lw=0.6)
        axes[0].set(xlabel="r/R", ylabel="c_n ratio (ALM plane-normal / AeroDyn chord-normal)",
                    ylim=(0.5, 1.5), title="IEA-22 ALM vs OpenFAST (illustrative only)")
        axes[1].axhline(0.0, color="k", lw=0.6)
        axes[1].set(xlabel="r/R", ylabel="alpha difference [deg]", ylim=(-8, 4))
        for ax in axes:
            ax.grid(alpha=0.3)
            ax.legend(fontsize=7)
        ctx.figure(fig, "fig12_iea22_spanwise.png")
        ctx.table("iea22_bands", "IEA-22 ALM against OpenFAST by r/R band (mean of revs 22-23; "
                  "c_n ratio keeps the historical chord-frame definition of the committed CSV)",
                  ("reference", "band r/R", "stations", "d alpha [deg]", "c_n ratio"), band_rows)
    else:
        plt.close(fig)
    ctx.summary["iea22"] = summary


# ------------------------------------------------------- step: v1.4 multi-geometry (T17, S10)
#: A v1.4 case is 20 revolutions from a fresh start (L13); a case whose last row is short of this angle by
#: more than ``MG_ANGLE_TOL`` is still running (or was cut) and is *pending*, never a result.
MG_REVS = 20
MG_ANGLE_TOL = 1e-3
MG_MODELS = ("alm", "asm")
MG_SAMPLING = ("ring", "point")
#: quantity (summary name, label in tables)
MG_QUANTITIES = (("cp", "C_P"), ("ct", "C_T"))


@dataclass(frozen=True)
class Geometry:
    tag: str
    label: str
    dirs: dict            # sampling -> run-directory template ({m} = alm / asm)


#: The three rotors of the multi-geometry check, in table order.  The 15 MW pair was run first and keeps its names.
GEOMETRIES = (
    Geometry("iea34", "IEA 3.4 MW", {"ring": "20rev-{m}-ring", "point": "20rev-{m}-point"}),
    Geometry("iea15", "IEA 15 MW", {"ring": "20rev-{m}-v14", "point": "20rev-{m}-point-v14"}),
    Geometry("iea22", "IEA 22 MW", {"ring": "20rev-{m}-ring", "point": "20rev-{m}-point"}),
)
MG_CONTRASTS = (
    ("alm_point_over_ring", "ALM: point over ring", ("alm", "point"), ("alm", "ring")),
    ("asm_point_over_ring", "ASM: point over ring", ("asm", "point"), ("asm", "ring")),
    ("asm_over_alm_ring", "ASM over ALM, ring sampling", ("asm", "ring"), ("alm", "ring")),
    ("asm_over_alm_point", "ASM over ALM, point sampling", ("asm", "point"), ("alm", "point")),
)
MG_CLASSES = (("olaf", "OLAF"), ("bem", "BEM"))
MG_CLASS_NAMES = {"olaf": "OLAF", "bem": "BEM-class"}


def case_name(model, sampling):
    return f"{model}_{sampling}"


def case_label(rot: Geometry, model, sampling):
    return f"{rot.label}, {model.upper()}, {sampling} sampling"


def rotor_params(run_dir: Path):
    """R, V, TSR and the rotor speed a case was rendered with (from its fvOptions; None if unreadable)."""
    text = read_text(run_dir / "system" / "fvOptions")
    vec = vector(text, "freeStreamVelocity")
    try:
        radius, tsr = float(keyword(text, "rotorRadius")), float(keyword(text, "tipSpeedRatio"))
    except (TypeError, ValueError):
        return None
    if not vec or radius <= 0.0:
        return None
    speed = math.sqrt(sum(x * x for x in vec))
    if speed <= 0.0:
        return None
    return {"R": radius, "V": speed, "tsr": tsr, "rpm": tsr * speed / radius * 30.0 / math.pi}


def read_mg_case(ctx: Context, rot: Geometry, model, sampling):
    """One case: status ``complete`` / ``pending`` / ``missing`` and, when complete, its rotor-level result."""
    name = rot.dirs[sampling].format(m=model)
    path = ctx.v14[rot.tag] / name
    label = case_label(rot, model, sampling)
    case = {"status": "missing", "dir": name, "label": label}
    if not (path / "postProcessing" / "turbines").is_dir():
        ctx.note(label, path, "missing", "directory or postProcessing/turbines not on disk")
        return case, None
    case["rotor"] = rotor_params(path)
    try:
        table, rows = rev_table(path)
    except FileNotFoundError:
        table, rows = [], []
    max_angle = max((r["angle_deg"] for r in rows), default=0.0)
    case["revs_done"] = int(max_angle / 360.0 + 1e-9)
    plat = plateau(table, ctx.revs)
    if max_angle < 360.0 * MG_REVS * (1.0 - MG_ANGLE_TOL) or plat is None:
        case["status"] = "pending"
        ctx.note(label, path, "pending", f"{case['revs_done']} of {MG_REVS} revolutions complete")
        return case, None
    done = [e["rev"] for e in table if not e["partial"]]
    rotor = case["rotor"]
    case["status"] = "complete"
    case["revs_done"] = done[-1]
    case["revs_complete"] = f"{done[0]}-{done[-1]}"
    case |= {k: v for k, v in plat.items() if k != "revs"} | {"revs": list(plat["revs"])}
    dt = step_dt(rows)
    case["dt_s"] = dt
    if rotor:
        q_dyn = 0.5 * RHO * math.pi * rotor["R"] ** 2 * rotor["V"] ** 2
        case["P_MW"], case["T_MN"] = plat["cp"] * q_dyn * rotor["V"] / 1e6, plat["ct"] * q_dyn / 1e6
        case["steps_per_rev"] = round(60.0 / rotor["rpm"] / dt) if dt else None
    ctx.note(label, path, "found", f"revs {case['revs_complete']} complete")
    digest = hashlib.sha256(b"".join(f.read_bytes() for f in rh.history_files(path))).hexdigest()
    ctx.cache.setdefault("mg", {})[(rot.tag, model, sampling)] = {
        "table": [e for e in table if not e["partial"]], "path": path, "digest": digest, "dt_s": dt}
    return case, [(e["rev"], e["cp"]) for e in table if not e["partial"]]


def finite_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def read_optional_json(ctx: Context, label, path: Path, required=()):
    """The JSON object of an optional input, or None with a *missing* note.

    A file that is absent, unreadable, not an object or without a finite number under every ``required`` key is
    skipped like an absent one: it never aborts the report and never contributes a number.
    """
    if not path.is_file():
        ctx.note(label, path, "missing")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        ctx.note(label, path, "missing", f"unreadable: {error}")
        return None
    lacking = [key for key in required if not isinstance(data, dict) or not finite_number(data.get(key))]
    if not isinstance(data, dict) or lacking:
        ctx.note(label, path, "missing", f"incomplete: no number under {', '.join(lacking) or 'an object'}")
        return None
    return data


def mg_metrics_entries(ctx: Context, rot: Geometry, path: Path, klass, label):
    """Reference entries of an OpenFAST ``metrics.json`` (BEM or OLAF): AeroDyn-reported and loads-based."""
    metrics = read_optional_json(ctx, f"{rot.label} {label} metrics", path, required=("cp", "ct"))
    if metrics is None:
        return []
    ctx.note(f"{rot.label} {label} metrics", path, "found")
    base = {"klass": klass, "label": label, "v": metrics.get("U"), "rpm": metrics.get("rpm")}
    out = []
    if finite_number(metrics.get("cp_ad")) and finite_number(metrics.get("ct_ad")):
        out.append(base | {"provenance": "reported", "cp": metrics["cp_ad"], "ct": metrics["ct_ad"]})
    out.append(base | {"provenance": "from rotor loads", "cp": metrics["cp"], "ct": metrics["ct"]})
    return out


def mg_reference_entries(ctx: Context, rot: Geometry, rotor=None):
    """Every numerical reference value of a rotor, with its provenance (no constant is typed here).

    The OLAF values of the three rotors have the same provenance set: reported, from the code's loads and force-integrated
    (the last one when the node forces can be read; the BEM-class codes have no such value).
    """
    entries = []
    if rot.tag == "iea15":
        refs = ctx.cache.get("refs", {})
        for name in INTERVAL_ORDER:
            ref = refs.get(name)
            if not ref:
                continue
            klass = "olaf" if name in ("olaf", "olaf_int") else "bem"
            base = {"klass": klass, "label": ref["label"], "v": ref["v"], "rpm": ref["rpm"],
                    "flag": ref.get("same_operating_point")}
            entries.append(base | {"provenance": "force-integrated" if name == "olaf_int" else "reported",
                                   "cp": ref["cp"], "ct": ref["ct"]})
            if ref.get("cp_from_torque") is not None:
                entries.append(base | {"provenance": "from shaft loads", "cp": ref["cp_from_torque"],
                                       "ct": ref["ct_from_thrust"]})
        return entries
    if rot.tag == "iea22":
        root, runs = ctx.iea22_root, ctx.iea22_runs
        olaf_path = runs / "iea22mw-olaf-dp" / "metrics.json"
    else:
        root, runs = ctx.iea34_root, ctx.iea34_runs
        olaf_path = runs / "iea34mw-olaf-dp" / "metrics.json"
    entries += mg_metrics_entries(ctx, rot, olaf_path, "olaf", "OLAF (free vortex wake)")
    forced = mg_force_integrated(ctx, rot, rotor)
    if forced:
        entries.append({"klass": "olaf", "label": "OLAF, force-integrated", "v": forced["v"], "rpm": forced["rpm"],
                        "provenance": "force-integrated", "cp": forced["cp"], "ct": forced["ct"]})
    entries += mg_metrics_entries(ctx, rot, root / "analysis" / "bem-rated-metrics.json", "bem", "OpenFAST BEM")
    if rot.tag == "iea34":
        ccblade = root / "analysis" / "ccblade-rated.json"
        data = read_optional_json(ctx, f"{rot.label} CCBlade table", ccblade)
        if data is not None:
            ctx.note(f"{rot.label} CCBlade table", ccblade, "found")
            base = {"klass": "bem", "label": "CCBlade BEM", "v": data.get("wind_speed_ms"),
                    "rpm": data.get("rotor_speed_rpm")}
            for field, provenance in (("published", "published (its own area)"), ("on_package_area", "on pi R^2")):
                values_ = data.get(field)
                if isinstance(values_, dict) and finite_number(values_.get("cp")) and finite_number(values_.get("ct")):
                    entries.append(base | {"provenance": provenance, "cp": values_["cp"], "ct": values_["ct"]})
                elif field in data:
                    ctx.note(f"{rot.label} CCBlade table ({field})", ccblade, "missing", "incomplete: no cp and ct")
    return entries


def mg_same_point(entry, rotor):
    """True when the reference is at the CFD operating point (None: it cannot be told)."""
    if rotor and entry.get("v") is not None and entry.get("rpm") is not None:
        return abs(entry["v"] - rotor["V"]) < 1e-3 and abs(entry["rpm"] - rotor["rpm"]) < 1e-3
    return entry.get("flag")


def mg_interval(entries, klass, qty):
    """Lowest and highest value of the used references of one class (None if there is none)."""
    used = [e for e in entries if e["klass"] == klass and e["used"]]
    if not used:
        return None
    lo, hi = min(used, key=lambda e: e[qty]), max(used, key=lambda e: e[qty])
    return {"lo": lo[qty], "hi": hi[qty], "lo_reference": f"{lo['label']}, {lo['provenance']}",
            "hi_reference": f"{hi['label']}, {hi['provenance']}"}


def mg_deviation(case, intervals, entry):
    """Percent over the top and the bottom of each reference interval and the position; returns the table cells."""
    texts = {}
    for klass, tag in MG_CLASSES:
        for qty, name in MG_QUANTITIES:
            interval = intervals.get(klass, {}).get(qty)
            if interval is None:
                texts[f"{name} vs {tag} [%]"] = "n/a"
                continue
            value = case[qty]
            entry[f"{qty}_vs_{klass}_top_pct"] = pct(value, interval["hi"])
            entry[f"{qty}_vs_{klass}_bottom_pct"] = pct(value, interval["lo"])
            if qty == "cp":
                entry[f"cp_position_{klass}"] = interval_position(value, interval["lo"], interval["hi"])
                if klass == "olaf":
                    entry["cp_position"] = entry["cp_position_olaf"]
            texts[f"{name} vs {tag} [%]"] = interval_text(value, interval["lo"], interval["hi"])
    return texts


def step_multigeom(ctx: Context):
    """The v1.4 multi-geometry check: IEA 3.4 / 15 / 22 MW, ALM and ASM, ring and point sampling, 20 revolutions.

    Rotor-level only (the v1.4 cases write no element files).  Each rotor is compared with its own numerical
    references; a reference is an interval (reported, loads-based and force-integrated values do not close), as
    in the 15 MW comparison.  A case that has not finished is *pending* and a case that is not on disk is
    *missing*: neither carries a number, and a plain rerun after the case finishes fills it in.
    """
    if not any(path.is_dir() for path in ctx.v14.values()):
        return                                           # no v1.4 data root at all: nothing to report
    ident = ("turbine", "model", "sampling")
    rotor_rows, ref_rows, conv_rows, case_rows, contrast_rows = [], [], [], [], []
    summary: dict = {"required_revs": MG_REVS, "window_revs": ctx.revs}
    series, intervals_by_rot, per_rot = {}, {}, {}
    counts = {"complete": 0, "pending": 0, "missing": 0}
    pending = []
    cos3 = ctx.summary.get("reference_setup", {}).get("cos3_tilt")
    olaf_reported = ctx.cache.get("refs", {}).get("olaf")
    for rot in GEOMETRIES:
        cases, rotor = {}, None
        for model in MG_MODELS:
            for sampling in MG_SAMPLING:
                case, rev_series = read_mg_case(ctx, rot, model, sampling)
                cases[(model, sampling)] = case
                rotor = rotor or case.get("rotor")
                series[(rot.tag, model, sampling)] = rev_series
        merged = mg_asm_identical(ctx, rot, cases)
        entries = mg_reference_entries(ctx, rot, rotor)
        for e in entries:
            e["same"] = mg_same_point(e, rotor)
            e["used"] = bool(e["same"])
        intervals = {klass: {qty: mg_interval(entries, klass, qty) for qty, _ in MG_QUANTITIES}
                     for klass, _ in MG_CLASSES}
        intervals_by_rot[rot.tag] = intervals
        for e in entries:
            point = ("same as CFD" if e["same"] else
                     "not comparable" if e["same"] is None else f"{e['v']:g} m/s / {e['rpm']:g} rpm (not the CFD point)")
            ref_rows.append((rot.label, e["label"], e["provenance"], fmt(e["v"], 3), fmt(e["rpm"], 3),
                             fmt(e["cp"]), fmt(e["ct"]), MG_CLASS_NAMES[e["klass"]], point,
                             "yes" if e["used"] else "no"))
        per_rot[rot.tag] = {"cases": cases, "entries": entries, "rotor": rotor, "merged": merged}
        entry_rot = {"rotor": rotor, "asm_sampling_identical": merged,
                     "references": {klass: {qty: iv for qty, iv in by.items() if iv}
                                    for klass, by in intervals.items()},
                     "cases": {}}
        for model in MG_MODELS:
            for sampling in MG_SAMPLING:
                case = cases[(model, sampling)]
                name = case_name(model, sampling)
                base = (rot.label, model.upper(), sampling)
                shown = (rot.label, model.upper(), "any" if merged and model == "asm" else sampling)
                row_wanted = not (merged and (model, sampling) == ("asm", "point"))      # one row for the one ASM run
                counts[case["status"]] += 1
                progress = f"{case.get('revs_done', 0)} of {MG_REVS}"
                directory = (f"{case['dir']}, {cases[('asm', 'point')]['dir']}" if shown[2] == "any" else case["dir"])
                if row_wanted:                               # the nine distinct runs: one row for the one ASM run
                    case_rows.append(shown + (directory, case["status"],
                                              case.get("revs_complete", progress if case["status"] == "pending" else "n/a")))
                entry = {k: v for k, v in case.items() if k not in ("rotor", "label")}
                entry_rot["cases"][name] = entry
                if case["status"] != "complete":
                    text = "pending" if case["status"] == "pending" else "not on disk"
                    if case["status"] == "pending":
                        pending.append(f"{rot.tag}/{name}")
                    if row_wanted:
                        rotor_rows.append(shown + (text,) * 8)
                    if row_wanted:
                        conv_rows.append(shown + ((f"pending ({progress} rev)" if case["status"] == "pending" else text),)
                                         + (text,) * 6)
                    continue
                texts = mg_deviation(case, intervals, entry)
                if rot.tag == "iea15" and cos3 and olaf_reported:
                    entry["cp_tilt_adjusted_vs_olaf_pct"] = pct(case["cp"] * cos3, olaf_reported["cp"])
                earlier = ctx.cache.get("long", {}).get(f"t19_{model}") if (rot.tag, sampling) == ("iea15", "ring") else None
                if earlier:                                  # the ring pair of the IEA configuration, before the near-tip option
                    entry["cp_vs_t19_pct"] = pct(case["cp"], earlier["cp"])
                    entry["ct_vs_t19_pct"] = pct(case["ct"], earlier["ct"])
                if row_wanted:
                    rotor_rows.append(shown + (fmt(case["cp"]), fmt(case.get("P_MW"), 2), fmt(case["ct"]),
                                               fmt(case.get("T_MN"), 3), texts["C_P vs OLAF [%]"],
                                               texts["C_T vs OLAF [%]"], texts["C_P vs BEM [%]"], texts["C_T vs BEM [%]"]))
                if row_wanted:
                    conv_rows.append(shown + (case["revs_complete"], f"{case['revs'][0]}-{case['revs'][1]}",
                                              fmt(case["drift_pct_per_rev"], 3, True), fmt(case["asymptote"]),
                                              fmt(case["asymptote_gap_pct"], 2, True) if case["asymptote"] else "n/a",
                                              fmt(case["dt_s"], 5), case.get("steps_per_rev", "n/a")))
        contrasts = {}
        for cname, title, (m_num, s_num), (m_den, s_den) in MG_CONTRASTS:
            if merged and cname == "asm_point_over_ring":
                continue                                   # the same run: no +0.00 contrast is listed
            num, den = cases[(m_num, s_num)], cases[(m_den, s_den)]
            states = {num["status"], den["status"]}
            if states == {"complete"}:
                values = {f"{qty}_pct": pct(num[qty], den[qty]) for qty, _ in MG_QUANTITIES}
                contrasts[cname] = values
                contrast_rows.append((rot.label, title, fmt(values["cp_pct"], 2, True), fmt(values["ct_pct"], 2, True)))
            else:
                text = "pending" if "pending" in states else "not on disk"
                contrast_rows.append((rot.label, title, text, text))
        entry_rot["contrasts"] = contrasts
        summary[rot.tag] = entry_rot
    summary.update(n_cases=sum(counts.values()), n_complete=counts["complete"], n_pending=counts["pending"],
                   n_missing=counts["missing"], pending=pending)
    ctx.summary["multigeom"] = summary
    summary["n_distinct_runs"] = len({(tag, v["digest"]) for (tag, _, _), v in ctx.cache.get("mg", {}).items()})
    multigeom_analyses(ctx, per_rot, summary)
    summary["headline"] = mg_headline(summary)
    ctx.table("multigeom_rotor",
              f"Rotor-level results of the nine distinct runs on the three IEA rotors (ALM and ASM, ring or point sampling, near-tip correction on): mean of the last {ctx.revs:g} complete "
              f"revolutions of {MG_REVS}; P and T from the coefficients with rho = {RHO} and each rotor's own R and V; the ASM rows are 'any sampling' "
              "(its ring and point cases have identical output and are one run); 'vs OLAF' and 'vs BEM' = percent over the top and over the bottom of the "
              "interval of the numerical references at the CFD operating point, with the position of the run against it. The OLAF interval has the same provenance set on "
              "every rotor: the coefficient 'reported' by the code, the one 'from rotor loads' (3.4 and 22 MW; 'from shaft loads' for the 15 MW) and the force-integrated one; the BEM class is "
              "OpenFAST BEM (3.4 and 22 MW) or CCBlade and WISDEM (15 MW, whose OpenFAST BEM run is at another operating point) and has no such value; "
              "the 15 MW references carry a shaft tilt that the CFD cases do not (App. C.9)",
              ident + ("C_P", "P [MW]", "C_T", "T [MN]", "C_P vs OLAF [%]", "C_T vs OLAF [%]",
                       "C_P vs BEM [%]", "C_T vs BEM [%]"), rotor_rows)
    ctx.table("multigeom_references",
              "Numerical reference values of the three rotors with their provenance: 'reported' = the code's own "
              "coefficient (AeroDyn RtAeroCp / RtAeroCt, or the published CCBlade and WISDEM values), 'from rotor "
              "loads' = OpenFAST rotor power and thrust over 0.5 rho pi R^2 V^n (3.4 and 22 MW), 'from shaft loads' "
              "= ElastoDyn torque and thrust over the same normalisation (15 MW), 'force-integrated' = the OLAF "
              "blade forces integrated; only values at the CFD operating point enter the intervals",
              ("turbine", "reference", "provenance", "V [m/s]", "rpm", "C_P", "C_T", "class", "operating point",
               "used in interval"), ref_rows)
    ctx.table("multigeom_contrasts",
              "Contrasts between the cases of each rotor (100 (first - second)/second of the 20-revolution "
              "coefficients); the ASM does not read the velocity-sampling setting, so its ring and point cases "
              "are the same run and no ASM point-over-ring contrast is listed", ("turbine", "contrast", "C_P [%]", "C_T [%]"), contrast_rows)
    ctx.table("multigeom_convergence",
              "Iterative convergence and time step of the nine distinct three-rotor runs (the ASM row is 'any sampling'): drift = (C_P,n - C_P,n-1)/C_P,n-1 in %/rev at "
              "the last complete revolution n; asymptote = Aitken extrapolation of the last three revolution means; "
              "dt and steps per revolution from the first four revolutions",
              ident + ("revs complete", "window", "drift [%/rev]", "C_P asymptote (Aitken)",
                       "asymptote vs mean [%]", "dt [s]", "steps/rev"), conv_rows)
    ctx.table("multigeom_cases", "Run directory and state of the nine distinct three-rotor runs (the ASM row lists the ring and the point directory, whose output is identical)",
              ident + ("run directory", "status", "revolutions complete"), case_rows)
    multigeom_figures(ctx, series, intervals_by_rot, summary)


def mg_headline(summary):
    """Range over the three rotors of the C_P excess over the OLAF interval of each case, and of the ALM sampling contrast.

    Top = percent over the highest value of the interval, bottom = over its lowest; the report quotes these ranges,
    never a mix of the two ends.  A rotor whose case is not complete does not enter its range.
    """
    out = {}
    for name, case in (("alm_ring", "alm_ring"), ("alm_point", "alm_point"), ("asm", "asm_ring")):
        tops, bottoms = [], []
        for rot in GEOMETRIES:
            entry = summary.get(rot.tag, {}).get("cases", {}).get(case, {})
            if entry.get("status") == "complete" and "cp_vs_olaf_top_pct" in entry:
                tops.append(entry["cp_vs_olaf_top_pct"])
                bottoms.append(entry["cp_vs_olaf_bottom_pct"])
        if tops:
            out[name] = {"n_rotors": len(tops), "cp_top_min_pct": min(tops), "cp_top_max_pct": max(tops),
                         "cp_bottom_min_pct": min(bottoms), "cp_bottom_max_pct": max(bottoms)}
    for name in ("alm_point_over_ring", "asm_over_alm_ring", "asm_over_alm_point"):
        found = [summary[rot.tag]["contrasts"][name]["cp_pct"] for rot in GEOMETRIES
                 if name in summary.get(rot.tag, {}).get("contrasts", {})]
        if found:
            out[name] = {"n_rotors": len(found), "cp_min_pct": min(found), "cp_max_pct": max(found)}
    return out


def mg_asm_identical(ctx: Context, rot: Geometry, cases) -> bool:
    """True when the ASM ring and point cases are both complete and their ``turbine.csv`` histories are byte-identical."""
    cache = ctx.cache.get("mg", {})
    ring, point = cache.get((rot.tag, "asm", "ring")), cache.get((rot.tag, "asm", "point"))
    return bool(ring and point and ring["digest"] == point["digest"]
                and cases[("asm", "ring")]["status"] == cases[("asm", "point")]["status"] == "complete")


def mg_table_cases(merged):
    """(model, sampling, shown sampling) of the rows of a distinct-run table: the ASM is one row when its two cases are one run."""
    out = []
    for model in MG_MODELS:
        for sampling in MG_SAMPLING:
            if merged and (model, sampling) == ("asm", "point"):
                continue
            out.append((model, sampling, "any" if merged and model == "asm" else sampling))
    return out


def mg_not_complete_text(case):
    return "pending" if case["status"] == "pending" else "not on disk"


# ------------------------------------------------------------------------ I2: window sensitivity
#: number of consecutive, non-overlapping averaging windows compared (the production window is the last one)
MG_WINDOWS = 3


def window_stats(table, width):
    """C_P and C_T means of three consecutive ``width``-revolution windows ending at the last complete revolution.

    ``table`` holds the revolutions (``rev_table`` entries; a partial one is ignored).  The uncertainty interval of each
    quantity is spanned by the three window means and the Aitken asymptote of the last three revolutions (when defined);
    it is given in percent of the production mean (the last window, the one quoted in every table).  None when the run has
    fewer than ``MG_WINDOWS * width`` complete revolutions.
    """
    complete = [e for e in table if not e["partial"]]
    if width < 1 or len(complete) < MG_WINDOWS * width:
        return None
    groups = []
    for k in range(MG_WINDOWS):
        end = len(complete) - (MG_WINDOWS - 1 - k) * width
        groups.append(complete[end - width:end])
    out = {"windows": [[g[0]["rev"], g[-1]["rev"]] for g in groups]}
    for qty, key in (("cp", "cp"), ("ct", "cd")):
        means = [statistics.fmean(e[key] for e in g) for g in groups]
        production = means[-1]
        asymptote = aitken([e[key] for e in complete[-3:]])
        spanned = means + ([asymptote] if asymptote is not None else [])
        lo, hi = min(spanned), max(spanned)
        out[qty] = {"means": means, "range_pct": 100.0 * (max(means) - min(means)) / production,
                    "asymptote": asymptote,
                    "asymptote_gap_pct": pct(asymptote, production) if asymptote is not None else None,
                    "interval": [lo, hi], "interval_pct": [pct(lo, production), pct(hi, production)]}
    return out


def mg_window_rows(ctx: Context, per_rot, summary):
    """I2: the window statistics of every complete case (into the summary) and the table of the distinct runs."""
    rows, windows, distinct = [], None, []
    for rot in GEOMETRIES:
        info = per_rot[rot.tag]
        for model in MG_MODELS:
            for sampling in MG_SAMPLING:
                case = info["cases"][(model, sampling)]
                if case["status"] != "complete":
                    continue
                cache = ctx.cache["mg"][(rot.tag, model, sampling)]
                stats = window_stats(cache["table"], ctx.revs)
                if stats is None:
                    ctx.note(f"{case['label']} window sensitivity", cache["path"], "skipped",
                             f"fewer than {MG_WINDOWS * ctx.revs} complete revolutions")
                    continue
                summary[rot.tag]["cases"][case_name(model, sampling)]["window"] = stats
                windows = windows or stats["windows"]
        for model, sampling, shown in mg_table_cases(info["merged"]):
            case = info["cases"][(model, sampling)]
            base = (rot.label, model.upper(), shown)
            if case["status"] != "complete":
                rows.append(base + (mg_not_complete_text(case),) * 9)
                continue
            stats = summary[rot.tag]["cases"][case_name(model, sampling)].get("window")
            if stats is None:
                rows.append(base + ("n/a",) * 9)
                continue
            distinct.append(stats)
            cells = [fmt(m) for m in stats["cp"]["means"]]
            for qty in ("cp", "ct"):
                one = stats[qty]
                cells += [fmt(one["range_pct"], 2), fmt(one["asymptote_gap_pct"], 2, True),
                          f"{one['interval_pct'][0]:+.2f} to {one['interval_pct'][1]:+.2f}"]
            rows.append(base + tuple(cells))
    if distinct:                                           # extremes over the distinct runs, quoted by the report
        summary["window_summary"] = {
            "n_runs": len(distinct), "windows_revs": ctx.revs,
            "cp_range_pct_max": max(d["cp"]["range_pct"] for d in distinct),
            "ct_range_pct_max": max(d["ct"]["range_pct"] for d in distinct),
            "cp_interval_pct_min": min(d["cp"]["interval_pct"][0] for d in distinct),
            "cp_interval_pct_max": max(d["cp"]["interval_pct"][1] for d in distinct),
            "ct_interval_pct_min": min(d["ct"]["interval_pct"][0] for d in distinct),
            "ct_interval_pct_max": max(d["ct"]["interval_pct"][1] for d in distinct)}
    revs = ", ".join(f"{a}-{b}" for a, b in windows) if windows else "n/a"
    ctx.table("multigeom_window",
              f"Window sensitivity of the {ctx.revs:g}-revolution mean of the nine distinct runs: C_P of three consecutive windows of "
              f"{ctx.revs:g} revolutions (revolutions {revs}; window 3 is the mean of the rotor-level results of §3.7); range = 100 (largest - "
              "smallest window mean)/window 3; Aitken gap = 100 (asymptote - window 3)/window 3 of the last three revolutions "
              "(n/a: the revolutions do not decay geometrically); uncertainty interval = the span of the three window means and the "
              "asymptote, in percent of window 3; the same for C_T on the right",
              ("turbine", "model", "sampling", "C_P window 1", "C_P window 2", "C_P window 3", "C_P window range [%]",
               "C_P Aitken gap [%]", "C_P uncertainty interval [%]", "C_T window range [%]", "C_T Aitken gap [%]",
               "C_T uncertainty interval [%]"), rows)


# --------------------------------------------------------------- I3: excess against the reference spread
MG_RATIO = ("cp_over_ct", "C_P/C_T")
MG_SPREAD_QUANTITIES = (("cp", "C_P"), ("ct", "C_T"), MG_RATIO)


def mg_quantity(entry, qty):
    """C_P, C_T or C_P/C_T (= P/(T V): free of the R, rho normalisation) of a reference entry or of a case."""
    if qty == "cp_over_ct":
        return entry["cp"] / entry["ct"] if entry.get("ct") else None
    return entry[qty]


def mg_width(values_):
    return pct(max(values_), min(values_)) if len(values_) > 1 else None


def mg_spread(entries):
    """Range of every reference at the CFD point (all codes, all provenances) and the width of each class interval."""
    used = [e for e in entries if e["used"]]
    out = {}
    for qty, _ in MG_SPREAD_QUANTITIES:
        pairs = [(mg_quantity(e, qty), e) for e in used if mg_quantity(e, qty) is not None]
        if not pairs:
            continue
        lo, hi = min(pairs, key=lambda p: p[0]), max(pairs, key=lambda p: p[0])
        out[qty] = {"lo": lo[0], "hi": hi[0], "spread_pct": pct(hi[0], lo[0]),
                    "lo_reference": f"{lo[1]['label']}, {lo[1]['provenance']}",
                    "hi_reference": f"{hi[1]['label']}, {hi[1]['provenance']}",
                    "olaf_width_pct": mg_width([v for v, e in pairs if e["klass"] == "olaf"]),
                    "bem_width_pct": mg_width([v for v, e in pairs if e["klass"] == "bem"])}
    return out


def mg_excess(case, spread):
    """Excess of a case over the top of all references in percent and in units of the reference spread."""
    out = {"cp_over_ct": mg_quantity(case, "cp_over_ct")}
    for qty, _ in MG_SPREAD_QUANTITIES:
        ref = spread.get(qty)
        if ref is None:
            continue
        value = mg_quantity(case, qty)
        out[f"{qty}_over_top_pct"] = pct(value, ref["hi"])
        out[f"{qty}_excess_over_spread"] = (value - ref["hi"]) / (ref["hi"] - ref["lo"]) if ref["hi"] > ref["lo"] else None
    return out


def mg_force_integrated(ctx: Context, rot: Geometry, rotor):
    """OLAF blade-node forces of the 3.4 / 22 MW reference rotated into the rotor plane and integrated (None if not possible).

    The procedure of ``olaf_force_profile`` (twist and pitch from the blade table, the AeroDyn chord-frame pair rotated into
    the rotor plane, trapezoid over the node radii, no precone and no tilt) with the rotor's own R, V and rpm and the
    normalisation 0.5 rho pi R^2 V^n.  The 15 MW value is the one the report already derives.
    """
    if rot.tag == "iea22":
        root, runs, name = ctx.iea22_root, ctx.iea22_runs, "iea22mw-olaf-dp"
    else:
        root, runs, name = ctx.iea34_root, ctx.iea34_runs, "iea34mw-olaf-dp"
    spanwise, metrics_path = runs / name / "spanwise.csv", runs / name / "metrics.json"
    blade = root / "data" / f"{rot.tag}mw_blade.csv"
    what = f"{rot.label} OLAF node forces (force integration)"
    for part, path in (("OLAF node forces", spanwise), ("blade table", blade)):
        if not path.is_file():
            ctx.note(f"{rot.label} {part} (force integration)", path, "missing")
            return None
    metrics = read_optional_json(ctx, f"{rot.label} OLAF metrics (force integration)", metrics_path)
    if metrics is None:
        return None
    pitch, speed, rpm = metrics.get("pitch"), metrics.get("U"), metrics.get("rpm")
    if not all(finite_number(x) for x in (pitch, speed, rpm)) or not rotor:
        ctx.note(f"{rot.label} OLAF node forces (force integration)", metrics_path, "missing",
                 "metrics.json lacks pitch, U or rpm, or the CFD rotor is unreadable")
        return None
    try:
        table = [(float(r["r_over_R"]), float(r["twist_deg"])) for r in read_csv(blade)]
    except (OSError, KeyError, ValueError) as error:
        ctx.note(f"{rot.label} blade table (force integration)", blade, "missing", f"unreadable or incomplete: {error!r}")
        return None
    radius, fx, fy = [], [], []
    try:
        for row in read_csv(spanwise):
            x, y = cs.plane_components(float(row["Fn"]), float(row["Ft"]), cs.theta_deg(float(row["r_over_R"]), pitch, table))
            radius.append(float(row["radius_m"]))
            fx.append(x)
            fy.append(y)
    except (OSError, KeyError, ValueError) as error:
        ctx.note(what, spanwise, "missing", f"unreadable or incomplete: {error!r}")
        return None
    if len(radius) < 2 or not table:
        ctx.note(what, spanwise, "missing", "fewer than two stations")
        return None
    radius, fx, fy = np.array(radius), np.array(fx), np.array(fy)
    thrust = N_BLADES * np.trapezoid(fx, radius)
    torque = N_BLADES * np.trapezoid(fy * radius, radius)
    q_dyn = 0.5 * RHO * math.pi * rotor["R"] ** 2 * speed ** 2
    cp = float(torque * rpm * 2.0 * math.pi / 60.0 / (q_dyn * speed)) if q_dyn > 0.0 else math.nan
    ct = float(thrust / q_dyn) if q_dyn > 0.0 else math.nan
    if not (math.isfinite(cp) and math.isfinite(ct)):               # e.g. nan/inf node forces of a diverged run
        ctx.note(what, spanwise, "missing", "non-finite node forces or coefficients")
        return None
    ctx.note(what, spanwise, "found")
    return {"cp": cp, "ct": ct, "v": float(speed), "rpm": float(rpm)}


def mg_closure(ctx: Context, rot: Geometry, info, summary_rot):
    """I3: per code, the reported coefficient, the one from the code's loads and the force-integrated one, and their gaps."""
    groups: dict = {}
    for e in info["entries"]:
        if not e["used"]:
            continue
        label = "OLAF (free vortex wake)" if e["provenance"] == "force-integrated" else e["label"]
        slot = ("forced" if e["provenance"] == "force-integrated" else
                "reported" if e["provenance"] == "reported" else
                "loads" if e["provenance"] in ("from rotor loads", "from shaft loads") else None)
        if slot:
            groups.setdefault((e["klass"], label), {})[slot] = e
    rows, closure = [], {}
    for (klass, label), slots in groups.items():
        if len(slots) < 2:
            continue
        for qty, name in MG_QUANTITIES:
            vals = {slot: slots[slot][qty] if slot in slots else None for slot in ("reported", "loads", "forced")}

            def gap(a, b):
                return pct(vals[a], vals[b]) if vals[a] is not None and vals[b] is not None else None
            gaps = {"loads_vs_reported_pct": gap("loads", "reported"),
                    "force_integrated_vs_reported_pct": gap("forced", "reported"),
                    "force_integrated_vs_loads_pct": gap("forced", "loads")}
            closure.setdefault(klass, {})[qty] = {"code": label, "reported": vals["reported"], "loads": vals["loads"],
                                                  "force_integrated": vals["forced"]} | gaps
            rows.append((rot.label, label, name, fmt(vals["reported"]), fmt(vals["loads"]), fmt(vals["forced"]),
                         fmt(gaps["loads_vs_reported_pct"], 2, True), fmt(gaps["force_integrated_vs_reported_pct"], 2, True),
                         fmt(gaps["force_integrated_vs_loads_pct"], 2, True)))
    summary_rot["closure"] = closure
    return rows


# ------------------------------------------------------------------------ I5: scaling of the three rotors
SCALING_STATIONS = ((0.75, "0.75", "r075"), (0.9, "0.9", "r090"))


def read_blade_table(path: Path):
    """(r/R, radius [m], chord [m]) arrays of a repository blade table."""
    rows = read_csv(path)
    return (np.array([float(r["r_over_R"]) for r in rows]), np.array([float(r["radius_m"]) for r in rows]),
            np.array([float(r["chord_m"]) for r in rows]))


def mg_scaling_row(ctx: Context, rot: Geometry, info, summary_rot):
    """I5: TSR, solidity, chord in cells and epsilon/c at r/R 0.75 and 0.9 of one rotor, next to its excesses."""
    root = {"iea15": ctx.data_root, "iea22": ctx.iea22_root, "iea34": ctx.iea34_root}[rot.tag]
    blade_path = root / "data" / f"{rot.tag}mw_blade.csv"
    rotor = info["rotor"]
    scaling: dict = {}
    if rotor:
        scaling["tsr"] = rotor["tsr"]
    cache = ctx.cache.get("mg", {}).get((rot.tag, "alm", "ring"))
    h = factor = None
    if cache and rotor and cache["dt_s"]:
        h = cache["dt_s"] * (rotor["rpm"] * 2.0 * math.pi / 60.0) * rotor["R"] / DT_RULE
        factor = as_float(parse_config(cache["path"]).get("meshFactor"))
        scaling["h_m"] = h
        if factor is not None:
            scaling["mesh_factor"] = factor
    blade = None
    if blade_path.is_file():
        try:
            blade = read_blade_table(blade_path)
            ctx.note(f"{rot.label} blade table", blade_path, "found")
        except (OSError, KeyError, ValueError) as error:
            ctx.note(f"{rot.label} blade table", blade_path, "missing", f"unreadable or incomplete: {error!r}")
    else:
        ctx.note(f"{rot.label} blade table", blade_path, "missing")
    cells = {"r075": "n/a", "r090": "n/a"}
    eps_c = dict(cells)
    solidity = None
    if blade is not None and rotor:
        rr, radius, chord = blade
        solidity = N_BLADES * float(np.trapezoid(chord, radius)) / (math.pi * rotor["R"] ** 2)
        scaling["solidity"] = solidity
        for target, _, key in SCALING_STATIONS:
            if not rr[0] <= target <= rr[-1] or h is None or factor is None:
                continue
            c = float(np.interp(target, rr, chord))
            epsilon = max(2.0 * factor * h, c / 4.0)                    # mesh branch, ALM floor c/4
            scaling.setdefault("chord", {})[key] = c
            scaling.setdefault("chord_over_h", {})[key] = c / h
            scaling.setdefault("epsilon_over_chord", {})[key] = epsilon / c
            cells[key], eps_c[key] = fmt(c / h, 2), fmt(epsilon / c, 2)
    summary_rot["scaling"] = scaling

    def excess(model, sampling):
        case = info["cases"][(model, sampling)]
        entry = summary_rot["cases"][case_name(model, sampling)]
        return fmt(entry.get("cp_vs_olaf_top_pct") if case["status"] == "complete" else None, 1, True)
    return (rot.label, fmt(scaling.get("tsr"), 2), fmt(solidity), fmt(h, 3), cells["r075"], cells["r090"], eps_c["r075"],
            eps_c["r090"], excess("alm", "ring"), excess("alm", "point"), excess("asm", "ring"))


def multigeom_analyses(ctx: Context, per_rot, summary):
    """The analyses I2, I3 and I5 of the review (T20a) on the cases the step has read; nothing is simulated."""
    mg_window_rows(ctx, per_rot, summary)
    excess_rows, spread_rows, closure_rows, scaling_rows = [], [], [], []
    for rot in GEOMETRIES:
        info = per_rot[rot.tag]
        spread = mg_spread(info["entries"])
        summary[rot.tag]["spread"] = spread
        for qty, name in MG_SPREAD_QUANTITIES:
            ref = spread.get(qty)
            if ref is None:
                continue
            spread_rows.append((rot.label, name, fmt(ref["lo"]), fmt(ref["hi"]), fmt(ref["spread_pct"], 2),
                                fmt(ref["olaf_width_pct"], 2), fmt(ref["bem_width_pct"], 2),
                                ref["lo_reference"], ref["hi_reference"]))
        for model in MG_MODELS:
            for sampling in MG_SAMPLING:
                if info["cases"][(model, sampling)]["status"] == "complete":
                    summary[rot.tag]["cases"][case_name(model, sampling)]["excess"] = mg_excess(
                        info["cases"][(model, sampling)], spread)
        for model, sampling, shown in mg_table_cases(info["merged"]):
            case = info["cases"][(model, sampling)]
            base = (rot.label, model.upper(), shown)
            if case["status"] != "complete":
                excess_rows.append(base + (mg_not_complete_text(case),) * 6)
                continue
            excess = summary[rot.tag]["cases"][case_name(model, sampling)]["excess"]
            excess_rows.append(base + (fmt(excess.get("cp_over_top_pct"), 1, True), fmt(excess.get("cp_excess_over_spread"), 2),
                                       fmt(excess.get("ct_over_top_pct"), 1, True), fmt(excess.get("ct_excess_over_spread"), 2),
                                       fmt(excess["cp_over_ct"]), fmt(excess.get("cp_over_ct_over_top_pct"), 1, True)))
        closure_rows += mg_closure(ctx, rot, info, summary[rot.tag])
        if info["cases"][("alm", "ring")]["status"] == "complete":
            scaling_rows.append(mg_scaling_row(ctx, rot, info, summary[rot.tag]))
    ctx.table("multigeom_excess",
              "CFD excess over the references of the nine distinct runs: 'over top of references' = 100 (case - highest reference)/highest "
              "reference over all codes and provenances at the CFD operating point (the spread table of App. C.9); 'excess / spread' = (case - highest "
              "reference)/(highest - lowest reference), the excess in units of the code-to-code spread (above 1: the case lies beyond "
              "the references by more than the references differ among themselves); C_P/C_T = P/(T V), free of the R and rho "
              "normalisation of the coefficients",
              ("turbine", "model", "sampling", "C_P over top of references [%]", "C_P excess / spread",
               "C_T over top of references [%]", "C_T excess / spread", "C_P/C_T", "C_P/C_T over top of references [%]"),
              excess_rows)
    ctx.table("multigeom_spread",
              "Spread of the numerical references of each rotor at the CFD operating point: lowest and highest value over all codes "
              "and provenances (the references table of App. C.9, 'used'), their spread 100 (highest - lowest)/lowest, and the width of the OLAF interval and "
              "of the BEM-class interval on their own; C_P/C_T is the ratio of the two coefficients of each reference",
              ("turbine", "quantity", "lowest reference", "highest reference", "spread [%]", "OLAF interval width [%]",
               "BEM-class interval width [%]", "lowest is", "highest is"), spread_rows)
    ctx.table("multigeom_closure",
              "Closure of the references: for each code at the CFD operating point, the coefficient it reports, the one re-derived from its "
              "own rotor (OpenFAST) or shaft (ElastoDyn) loads over 0.5 rho pi R^2 V^n, and the one integrated from the OLAF blade-node "
              "forces (twist and pitch from the blade table, no precone or tilt); gaps in percent; the three values are the "
              "provenance set of the OLAF interval on every rotor; n/a = the inputs are not available",
              ("turbine", "code", "quantity", "reported", "from loads", "force-integrated", "loads vs reported [%]",
               "force-integrated vs reported [%]", "force-integrated vs loads [%]"), closure_rows)
    ctx.table("multigeom_scaling",
              "Scaling of the excess over the three rotors (descriptive, n = 3: three rotors do not support a fitted trend): tip-speed ratio, "
              "geometric solidity N integral(c dr)/(pi R^2), chord in cells (h = dt Omega R/0.95 of the ALM ring case) and epsilon/c at "
              "r/R 0.75 and 0.9 with epsilon = max(2 m_f h, c/4), next to the C_P of the ALM with ring sampling, the ALM with point "
              "sampling and the ASM over the top of the OLAF interval (rotor-level results of §3.7)",
              ("turbine", "TSR", "solidity", "h [m]", "chord at r/R 0.75 [cells]", "chord at r/R 0.9 [cells]",
               "epsilon/c at r/R 0.75", "epsilon/c at r/R 0.9", "ALM ring: C_P over OLAF top [%]",
               "ALM point: C_P over OLAF top [%]", "ASM: C_P over OLAF top [%]"), scaling_rows)


def window_error_bar(value, interval):
    """Lower and upper half-lengths of the window-sensitivity error bar around ``value``, never negative.

    ``interval`` is the span of the window means and the Aitken asymptote; the production mean lies inside it, but a
    rounding difference or a value taken from another reader must not give matplotlib a negative ``yerr``.
    """
    return max(value - interval[0], 0.0), max(interval[1] - value, 0.0)


def multigeom_figures(ctx: Context, series, intervals_by_rot, summary):
    """C_P history of each rotor's cases, and C_P and C_T of the cases against the reference intervals."""
    colours = {"alm": PALETTE["alm"], "asm": PALETTE["asm"]}
    bands = (("bem", PALETTE["bem"], "BEM-class interval"), ("olaf", PALETTE["olaf"], "OLAF interval"))
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.0), gridspec_kw={"wspace": 0.32})
    for ax, rot in zip(axes, GEOMETRIES):
        lows, highs = [], []
        for klass, colour, tag in bands:
            interval = intervals_by_rot[rot.tag][klass]["cp"]
            if interval:
                ax.axhspan(interval["lo"], interval["hi"], color=colour, alpha=0.18, label=tag)
                lows.append(interval["lo"])
                highs.append(interval["hi"])
        for model in MG_MODELS:
            for sampling in MG_SAMPLING:
                data = series[(rot.tag, model, sampling)]
                style = "--" if sampling == "point" else "-"
                if not data:
                    ax.plot([], [], color=colours[model], ls=style, alpha=0.4,
                            label=f"{model.upper()}, {sampling} (no result: pending or not on disk)")
                    continue
                if model == "asm" and sampling == "point" and series[(rot.tag, "asm", "ring")]:
                    continue                       # the same run as ASM ring (the ASM ignores the sampling)
                label = "ASM (ring and point)" if model == "asm" else f"{model.upper()}, {sampling}"
                ax.plot([r for r, _ in data], [v for _, v in data], color=colours[model], lw=1.2, ls=style, label=label)
                tail = data[3:] or data
                lows.append(min(v for _, v in tail))
                highs.append(max(v for _, v in tail))
        if lows:
            margin = 0.05 * ((max(highs) - min(lows)) or 1.0)
            ax.set_ylim(min(lows) - margin, max(highs) + margin)
        ax.set(xlabel="revolution", ylabel="C_P (y-axis truncated)", title=f"{rot.label}: C_P history")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
    ctx.figure(fig, "fig13_multigeom_rev_history.png")
    fig, axes = plt.subplots(2, 3, figsize=(13, 7.0), gridspec_kw={"wspace": 0.3, "hspace": 0.4})
    for col, rot in enumerate(GEOMETRIES):
        for row, (qty, name) in enumerate(MG_QUANTITIES):
            ax = axes[row][col]
            top, labels, pos = 0.0, [], 0
            for klass, colour, tag in bands:
                interval = intervals_by_rot[rot.tag][klass][qty]
                if interval:
                    ax.axhspan(interval["lo"], interval["hi"], color=colour, alpha=0.25, zorder=1, label=tag)
                    top = max(top, interval["hi"])
            for model, sampling, shown in mg_table_cases(summary[rot.tag]["asm_sampling_identical"]):
                case = summary[rot.tag]["cases"][case_name(model, sampling)]
                labels.append(f"{model.upper()}\n{'any sampling' if shown == 'any' else sampling}")
                if case["status"] == "complete":
                    top = max(top, case[qty])
                    ax.bar(pos, case[qty], color=colours[model], width=0.6, zorder=3,
                           hatch="//" if sampling == "point" else None, edgecolor="white")
                    interval = case.get("window", {}).get(qty, {}).get("interval")
                    label_y = max(case[qty], interval[1]) if interval else case[qty]
                    if interval:                              # window sensitivity and Aitken asymptote (Table 3.14)
                        low, high = window_error_bar(case[qty], interval)
                        ax.errorbar(pos, case[qty], yerr=[[low], [high]], color="black", capsize=3, lw=1.0, zorder=5)
                        top = max(top, interval[1])
                    ax.text(pos, label_y, f"{case[qty]:.3f}", ha="center", va="bottom", fontsize=7, zorder=4)
                else:
                    ax.text(pos, 0.01, case["status"], ha="center", va="bottom", fontsize=7, rotation=90)
                pos += 1
            ax.set_xticks(range(len(labels)), labels, fontsize=7)
            ax.set(ylabel=name, ylim=(0, 1.15 * (top or 1.0)), title=f"{rot.label}: {name}, last {ctx.revs:g} rev")
            ax.grid(alpha=0.3, axis="y")
    handles, names = axes[1][1].get_legend_handles_labels()       # the 15 MW panel holds both bands
    fig.legend(handles, names, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, 0.05), ncol=2)
    ctx.figure(fig, "fig14_multigeom_rotor.png")


# ------------------------------------------------------------------------------ main
#: Run directories the repository notes record as deleted by a disk cleanup; the
#: generator checks they are really absent and lists them as lost (never as data).
KNOWN_LOST = (
    ("iea15mw-alm-20rev", "coarse D/32 20-revolution ALM (origin of the quoted C_P 0.5591 and of the "
     "castellated 0.5366); deleted by the 2026-10-09 cleanup (odd/tasks/iea15mw-alm-convergence-series.md)"),
    ("iea15mw-mconv-*", "M1-M3 20-revolution convergence attempts, superseded by the 4-rev screening; deleted "
     "2026-10-09 (same note)"),
    ("iea15mw-scale-*", "HPC scaling study run directories; only the scale-summary CSVs survive (same note)"),
    ("iea15mw-decomp-*", "decomposition-method study run directories; only decomp-summary.csv survives (same note)"),
    ("iea15mw-asm-mesh-fix", "out of scope (asm-mesh discarded)"),
)


#: Independent turbinesFoam ALM on the same rotor, from the literature (checked in the PDF).
LITERATURE = (
    ("miroux_of", "[Miroux2024] OpenFOAM ALM (turbinesFoam), uniform wind, tower, VolturnUS-S", 10.59, 9.0,
     0.527, 0.804, 2.50, "turbinesFoam/articles/Msc_thesis_Mathis_Miroux_final_draft.pdf, Table 4.5"),
    ("miroux_fast", "[Miroux2024] OpenFAST, same table", 10.59, 9.04, 0.491, 0.806, 2.55,
     "same table"),
)


def step_literature(ctx: Context):
    store = ctx.cache.get("long", {})
    ours = store.get("t19_alm")
    rows, summary = [], {}
    for key, label, v, tsr, cp, ct, thrust, source in LITERATURE:
        row = [label, f"{v:g}", f"{tsr:g}", fmt(cp, 3), fmt(ct, 3), fmt(thrust, 2)]
        entry = {"cp": cp, "ct": ct, "thrust_MN": thrust}
        if ours:
            entry["cp_over_pct"] = pct(ours["cp"], cp)
            entry["ct_over_pct"] = pct(ours["ct"], ct)
            row += [fmt(entry["cp_over_pct"], 1, True), fmt(entry["ct_over_pct"], 1, True)]
        else:
            row += ["n/a", "n/a"]
        rows.append(row + [source])
        summary[key] = entry
    ctx.table("literature_context", "Independent literature values on the same rotor (different wind speed, "
              "tower and floating platform; the ALM of this section is at 10.659 m/s, TSR 8.913)",
              ("source", "V [m/s]", "TSR", "C_P", "C_T", "thrust [MN]", "ALM, D&S tip: C_P over it [%]",
               "C_T over it [%]", "where"), rows)
    ctx.summary["literature"] = summary


def step_lost(ctx: Context):
    runs = ctx.data_root / "runs"
    for pattern, detail in KNOWN_LOST:
        if "asm-mesh" in pattern:
            continue
        present = sorted(p for p in runs.glob(pattern) if p.is_dir()) if runs.is_dir() else []
        ctx.note(f"documented-lost runs {pattern}", runs / pattern,
                 "present" if present else "lost", detail)


def step_availability(ctx: Context):
    ctx.table("data_availability", "Datasets looked for by the generator and their state",
              ("dataset", "path", "status", "detail"),
              [(d["dataset"], d["path"], d["status"], d["detail"]) for d in ctx.availability])
    ctx.summary["availability"] = ctx.availability


class SectionError(Exception):
    """A problem with a section file or one of its markers (reported, nothing written)."""


MARKER = re.compile(r"<!-- (BEGIN|END) (table|value):(.+?) -->")


def resolve_value(summary, spec: str) -> str:
    """``PATH|FMT`` -> the formatted scalar of ``summary`` (``/``-separated path)."""
    path, _, spec_fmt = spec.partition("|")
    node = summary
    for token in path.split("/"):
        try:
            node = node[int(token)] if isinstance(node, list) else node[token]
        except (KeyError, IndexError, ValueError, TypeError):
            raise SectionError(f"unknown value path {path!r} (no {token!r} in summary.json)") from None
    if isinstance(node, (dict, list)):
        raise SectionError(f"value path {path!r} is not a scalar")
    try:
        return format(node, spec_fmt) if spec_fmt else str(node)
    except (ValueError, TypeError) as error:
        raise SectionError(f"value {path!r} cannot be formatted with {spec_fmt!r}: {error}") from None


def table_block(out: Path, name: str, label: str = "", appendix: bool = False) -> str:
    """The generated table ``name`` as a marker block body.

    ``label`` ("Table 3.4") is the author's number and leads the caption; the closing line is the
    CSV source in an appendix file and the pointer to App. C.1 in the body.
    """
    if not re.fullmatch(r"\w+", name) or not (out / f"{name}.md").is_file():
        known = sorted(p.stem for p in out.glob("*.md"))
        raise SectionError(f"unknown table {name!r}; generated tables: {', '.join(known)}")
    body = (out / f"{name}.md").read_text(encoding="utf-8")
    if label:
        if not body.startswith("**"):
            raise SectionError(f"table {name!r} has no caption to number")
        body = f"**{label}. {body[2:]}"
    closing = f"*Source: `figures/iea/{name}.csv`.*" if appendix else "*Provenance: App. C.1.*"
    return f"{body}\n{closing}\n"


def render_section(path: Path, out: Path, summary: dict):
    """The refreshed text of ``path`` and the number of blocks replaced (nothing is written)."""
    if not path.is_file():
        raise SectionError(f"section file {path} does not exist")
    appendix = path.name.startswith("appendix")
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
            replacement = f"{begin.group(0)}\n{table_block(out, table_name, label.strip(), appendix)}{end.group(0)}"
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


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-root", required=True, type=Path,
                        help="turbinesFoam/validation/iea15mw (read-only)")
    parser.add_argument("--out", required=True, type=Path, help="output directory for PNG/MD/CSV")
    parser.add_argument("--t19-root", type=Path, default=None,
                        help="directory with 20rev-alm and 20rev-asm (default <data-root>/runs-t19)")
    parser.add_argument("--iea22-root", type=Path, default=None,
                        help="validation/iea22mw (default <data-root>/../iea22mw)")
    parser.add_argument("--iea22-runs", type=Path, default=None,
                        help="IEA-22 runs directory (default <iea22-root>/runs)")
    parser.add_argument("--iea34-root", type=Path, default=None,
                        help="validation/iea34mw (default <data-root>/../iea34mw)")
    parser.add_argument("--iea34-runs", type=Path, default=None,
                        help="IEA-3.4 runs directory holding the OLAF reference (default <iea34-root>/runs)")
    parser.add_argument("--v14-iea15", type=Path, default=None,
                        help="IEA-15 v1.4 runs (20rev-{alm,asm}[-point]-v14; default <data-root>/runs-v14)")
    parser.add_argument("--v14-iea22", type=Path, default=None,
                        help="IEA-22 v1.4 runs (20rev-{alm,asm}-{ring,point}; default <iea22-root>/runs-v14)")
    parser.add_argument("--v14-iea34", type=Path, default=None,
                        help="IEA-3.4 v1.4 runs (20rev-{alm,asm}-{ring,point}; default <iea34-root>/runs-v14)")
    parser.add_argument("--store", type=Path, default=None,
                        help="reference store CSV (default <data-root>/analysis/spanwise-references.csv)")
    parser.add_argument("--update-section", type=Path, action="append", default=None,
                        help="Markdown file whose table:NAME / value:PATH|FMT blocks are refreshed in place; "
                             "repeat for the section and its appendix (all or none are written)")
    parser.add_argument("--revs", type=int, default=2, help="plateau / spanwise window in revolutions")
    return parser


def plain(obj):
    """JSON-ready copy of the summary (numpy scalars and tuples converted)."""
    if isinstance(obj, dict):
        return {str(k): plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [plain(v) for v in obj]
    if isinstance(obj, (np.floating, np.integer)):
        return obj.item()
    return obj


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if not args.data_root.is_dir():
        print(f"error: --data-root {args.data_root} is not a directory", file=sys.stderr)
        return 2
    if args.store is not None and not args.store.is_file():
        print(f"error: --store {args.store} is not a file", file=sys.stderr)
        return 2
    for option in ("v14_iea15", "v14_iea22", "v14_iea34"):
        given = getattr(args, option)
        if given is not None and not given.is_dir():
            print(f"error: --{option.replace('_', '-')} {given} is not a directory", file=sys.stderr)
            return 2
    for section in args.update_section or ():
        if not section.is_file():
            print(f"error: --update-section: section file {section} does not exist", file=sys.stderr)
            return 2
    ctx = Context(args)
    ctx.cache["refs"] = load_references(ctx)
    for step in (step_static, step_references, step_setup, step_mesh, step_timestep, step_long,
                 step_configuration, step_label_map, step_pairs,
                 step_spanwise, step_torque, step_iea22, step_literature, step_lost, step_multigeom, step_availability):
        step(ctx)
    ctx.out.mkdir(parents=True, exist_ok=True)

    (ctx.out / "summary.json").write_text(json.dumps(plain(ctx.summary), indent=2, sort_keys=True),
                                         encoding="utf-8")
    print(f"wrote {len(ctx.written) + 1} files to {ctx.out}")
    if args.update_section:
        try:
            done = update_sections(args.update_section, ctx.out, plain(ctx.summary))
        except SectionError as error:
            print(f"error: --update-section {error}", file=sys.stderr)
            return 2
        for path, count in done:
            print(f"updated {count} block(s) in {path}")
    missing = [d for d in ctx.availability if d["status"] == "missing"]
    for item in missing:
        print(f"missing: {item['dataset']} ({item['path']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
