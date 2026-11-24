#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Figures and tables of the IEA 15-240-RWT / IEA 22-280-RWT report section.

Builds, from retained run outputs and committed reference stores, every figure
(PNG) and table (Markdown + CSV) quoted in
``docs/validation-report/03-iea-numerical.md``.  It computes nothing the repository
does not already own: the spanwise reader, the rotor integration, the reference
store and the frame rotation are those of ``compare_spanwise.py``; the revolution
reader (resumed runs split their history) is ``validation/tools/rev_history.py``.

Usage:
    report_iea.py --data-root turbinesFoam/validation/iea15mw \
        --out docs/validation-report/figures/iea/
    report_iea.py --data-root DIR --out DIR --t19-root DIR --iea22-root DIR
    report_iea.py --data-root DIR --out DIR --store FILE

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

Output: ``<out>/*.png``, ``<out>/*.md``, ``<out>/*.csv`` and ``<out>/summary.json``
(every scalar quoted by the report).  The asm-mesh arm is out of scope and is
neither read nor plotted.

``--update-section FILE`` refreshes, in place, the blocks of a Markdown section that the generator
owns, so the text of the report never holds a hand-copied number:

    <!-- BEGIN table:NAME -->  ...  <!-- END table:NAME -->       the generated table NAME.md (caption,
                                                                  table, source line)
    <!-- BEGIN value:PATH|FMT -->x<!-- END value:PATH|FMT -->    one scalar of summary.json, PATH given
                                                                  with "/" separators (list indexes are
                                                                  integers), FMT a Python format spec

Everything outside the markers is left byte-identical.  An unknown table or value, an unbalanced,
nested or mismatched marker, or a missing file is an error (exit 2) and the file is not written.
Running it twice gives the same bytes.

Exit codes: 0 done (possibly with datasets reported missing), 2 unusable input or section error.
"""

from __future__ import annotations

import argparse
import csv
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


CATALOGUE = (
    Run("m0", "M0 coarse D/32", "runs", "iea15mw-screen-m0-coarse", "ALM"),
    Run("m1", "M1 medium D/48", "runs", "iea15mw-screen-m1-medium", "ALM"),
    Run("m2", "M2 fine D/64", "runs", "iea15mw-screen-m2-fine", "ALM"),
    Run("m3", "M3 snappy L2 (dt arm)", "runs", "iea15mw-screen-m3-l2", "ALM",
        span_time="31.9209", max_rev=20,
        note="revs 1-20 at dt; revs 21-25 are the dt/2 continuation"),
    Run("ctrl", "L2 Glauert, current library", "runs", "iea15mw-l2-ctrl", "ALM",
        note="continuation of M3 from rev 20; only revs 21-23 retained"),
    Run("ds_cont", "L2 D&S continuation", "runs", "iea15mw-l2-ds", "ALM",
        note="continuation of M3 from rev 20; only revs 21-23 retained"),
    Run("ra", "L2 Glauert + Du-Selig RA", "runs", "iea15mw-l2-ra", "ALM"),
    Run("asm_g", "L2 ASM, Glauert", "runs", "iea15mw-asm-l2", "ASM"),
    Run("asm_ds_pre", "L2 ASM, D&S (pre-fix library)", "runs", "iea15mw-asm-l2-ds",
        "ASM", note="superseded: D&S inert on surface elements before the fix"),
    Run("t19_alm", "ALM, D&S + Glauert root (20 rev)", "t19", "20rev-alm", "ALM"),
    Run("t19_asm", "ASM, D&S + Glauert root (20 rev)", "t19", "20rev-asm", "ASM"),
    Run("nac_off", "L2 D&S nacelle off", "runs", "iea15mw-l2-ds-nac-off", "ALM",
        note="revs 24-26 of the continuation chain"),
    Run("nac_on", "L2 D&S nacelle on", "runs", "iea15mw-l2-ds-nac-on", "ALM",
        note="revs 24-26 of the continuation chain"),
)
RUNS = {run.key: run for run in CATALOGUE}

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


def parse_config(run_dir: Path) -> dict:
    """Model switches the run was actually rendered with (read from its fvOptions)."""
    path = run_dir / "system" / "fvOptions"
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8", errors="replace")
    end = block(text, "endEffects")
    tip = block(text, "tipCorrection")
    return {
        "elementType": keyword(text, "elementType"),
        "nElements": keyword(text, "nElements"),
        "nChordwise": keyword(text, "nChordwise"),
        "velocitySampleRadius": keyword(text, "velocitySampleRadius"),
        "endEffects": keyword(end, "active") == "on",
        "glauertTip": keyword(end, "tipEffects"),
        "glauertRoot": keyword(end, "rootEffects"),
        "tipCorrection": keyword(tip, "model") if keyword(tip, "active") == "on" else "off",
        "nearTip": "nearTipCorrection" in text,
        "rotationalAugmentation": keyword(block(text, "rotationalAugmentation"),
                                          "active"),
        "dynamicStall": keyword(block(text, "dynamicStall"), "active"),
    }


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
    """Mean of the last ``window`` complete revolutions (cp, C_Q, C_T) and drift."""
    complete = [e for e in series if not e["partial"]]
    tail = complete[-window:]
    if not tail:
        return None
    drift = [e["drift_cp_pct"] for e in complete[-4:] if e["drift_cp_pct"] is not None]
    return {
        "revs": (tail[0]["rev"], tail[-1]["rev"]),
        "cp": statistics.fmean(e["cp"] for e in tail),
        "cq": statistics.fmean(e["ct"] for e in tail),
        "ct": statistics.fmean(e["cd"] for e in tail),
        "drift_pct_per_rev": statistics.fmean(drift) if drift else None,
        "asymptote": aitken([e["cp"] for e in complete[-3:]]),
    }


def aitken(values):
    """Geometric-decay asymptote of the last three values (None unless monotone)."""
    if len(values) < 3:
        return None
    a, b, c = values[-3:]
    if (b - a) == 0 or (c - b) == 0:
        return None
    ratio = (c - b) / (b - a)
    if not 0.0 < ratio < 1.0:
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
        rows.append((ref["label"], fmt(ref["v"], 3), fmt(ref["rpm"], 3), fmt(ref["cp"], 4),
                     fmt(ref["ct"], 4), fmt(derived_cp, 4), fmt(derived_ct, 4)))
    ctx.table("rotor_references", "Rotor-level numerical references (coefficients as "
              "reported; 'from shaft loads' = ElastoDyn RotTorq/RotThrust over 0.5 rho A V^n, "
              "R = 120.67532 m)",
              ("reference", "V [m/s]", "rpm", "Cp", "C_T", "Cp from shaft torque",
               "C_T from shaft thrust"), rows)
    ctx.summary["references"] = {k: {kk: vv for kk, vv in v.items()
                                     if isinstance(vv, (int, float, str))}
                                 for k, v in refs.items()}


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
              "(AeroDyn15 / ElastoDyn / InflowFile of reference/bem-15rev and reference/olaf-15rev)",
              ("input", "OpenFAST BEM", "OLAF"), rows)
    tilt = found.get("ShftTilt", [None, None])[1]
    summary = {"inputs": found}
    if tilt is not None:
        summary["tilt_deg"] = float(tilt)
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
            ctx.note(run.label, ctx.data_root / "runs" / run.subdir, "missing")
            continue
        table, rows = rev_table(path, max_rev=4)
        dt = step_dt(rows)
        ctx.note(f"{run.label} [mesh screening]", path, "found", f"{len(table)} revs read (screen horizon 4)")
        if len(table) < 4 or dt is None:
            continue
        h = dt * OMEGA * ROTOR_RADIUS / DT_RULE
        series[key] = table
        hs.append(h)
        cps.append(table[3]["cp"])
        cells = cell_count(path)
        cell_counts[key] = cells
        rows_out.append((run.label, f"{cells:,}" if cells else "n/a", fmt(h, 3), fmt(dt, 5), round(60.0 / RPM_RATED / dt),
                         fmt(table[0]["cp"]), fmt(table[1]["cp"]), fmt(table[2]["cp"]),
                         fmt(table[3]["cp"]), fmt(table[3]["cq"], 5), fmt(table[3]["cd"]),
                         fmt(table[3]["drift_cp_pct"], 2, True)))
    if not rows_out:
        return
    ctx.table("mesh_series", "Mesh screening at a common 4-revolution horizon "
              "(h = dt Omega R / 0.95; dt = median step of the run)",
              ("mesh", "cells", "h [m]", "dt [s]", "steps/rev", "cp rev1", "cp rev2", "cp rev3",
               "cp rev4", "C_Q rev4", "C_T rev4", "drift rev4 [%/rev]"), rows_out)
    summary = {"h_m": hs, "cp_rev4": cps, "cells": cell_counts}
    steps = [pct(b, a) for a, b in zip(cps, cps[1:])]
    summary["step_pct"] = steps
    if len(cps) >= 4:
        fit = fit_power_law(hs, cps)
        fit["remainder_pct"] = pct(cps[-1], fit["cp_inf"])
        summary["fit"] = fit
        ctx.table("mesh_fit", "Fit cp(h) = cp_inf + C h^p to the rev-4 values (coupled "
                  "space-time refinement: dt follows h)",
                  ("quantity", "value"),
                  [("p", fmt(fit["p"], 3)), ("cp_inf", fmt(fit["cp_inf"], 4)),
                   ("C", f"{fit['C']:.3e}"), ("rms [cp]", f"{fit['rms']:.2e}"),
                   ("remainder of the finest mesh over cp_inf [%]", fmt(fit["remainder_pct"], 2, True)),
                   ("successive steps [%]", " / ".join(fmt(s, 2, True) for s in steps))])
    ctx.summary["mesh"] = summary
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))
    for key, table in series.items():
        axes[0].plot([e["rev"] for e in table], [e["cp"] for e in table], "o-",
                     label=RUNS[key].label)
    axes[0].set(xlabel="revolution", ylabel="cp", title="Screening, 4 revolutions")
    axes[0].legend(fontsize=7)
    if "fit" in summary:
        f = summary["fit"]
        excess = np.array(cps) - f["cp_inf"]
        keep = excess > 0
        axes[1].loglog(np.array(hs)[keep], excess[keep], "o", color="k", label="rev-4 cp - cp_inf")
        hh = np.geomspace(min(hs) * 0.8, max(hs) * 1.2, 50)
        axes[1].loglog(hh, f["C"] * hh ** f["p"], "--",
                       label=f"fit p={f['p']:.2f}, cp_inf={f['cp_inf']:.4f}")
        axes[1].set(xlabel="finest cell h [m]", ylabel="cp - cp_inf", title="Coupled h, dt refinement")
    else:
        axes[1].plot(hs, cps, "o", color="k", label="rev-4 cp")
        axes[1].set(xlabel="finest cell h [m]", ylabel="cp", title="Coupled h, dt refinement")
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
    ctx.table("timestep_check", "Time-step check on the L2 mesh (M3): dt arm vs dt/2 continuation",
              ("arm", "revolutions", "cp plateau", "drift [%/rev]", "cp asymptote (Aitken)"), rows)
    ctx.summary["timestep"] = {"cp_dt": a["cp"], "cp_half": b["cp"], "direct_pct": direct,
                               "asymptote_dt": a["asymptote"], "asymptote_half": b["asymptote"],
                               "asymptote_pct": asym}
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.plot([e["rev"] for e in arm_dt], [e["cp"] for e in arm_dt], "o-", label="dt")
    ax.plot([e["rev"] for e in arm_half], [e["cp"] for e in arm_half], "s-", label="dt/2")
    ax.set(xlabel="revolution", ylabel="cp", title="L2 mesh: time-step arms")
    ax.grid(alpha=0.3)
    ax.legend()
    ctx.figure(fig, "fig04_timestep.png")


# ---------------------------------------------------------------------- step: long runs
def step_long(ctx: Context):
    refs = ctx.cache["refs"]
    rows, ratios, store = [], [], {}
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
        table, _ = rev_table(path, max_rev=run.max_rev)
        plat = plateau(table, ctx.revs)
        if plat is None:
            ctx.note(run.label, path, "missing", "no complete revolution")
            continue
        cfg = parse_config(path)
        done = [e["rev"] for e in table if not e["partial"]]
        ctx.note(run.label, path, "found",
                 f"revs {done[0]}-{done[-1]} complete" + (f"; {run.note}" if run.note else ""))
        pw, th, tq = rotor_dimensional(plat["cp"], plat["cq"], plat["ct"])
        store[run.key] = plat | {"P_MW": pw, "T_MN": th, "Q_MNm": tq, "config": cfg,
                                 "label": run.label, "model": run.model}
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
                  "(drift = change of the revolution-mean cp from the previous revolution)",
                  ("run", "rev", "cp", "C_T", "C_Q", "cp drift [%]"), hist_rows)
    ctx.table("long_runs", f"Rotor-level results of the retained L2 runs (plateau = last "
              f"{ctx.revs:g} complete revolutions; C_Q from the module 'ct' column, C_T from "
              f"'cd'; P, T, Q from the coefficients with rho = {RHO}, V = {V_RATED})",
              ("run", "model", "tip/root treatment", "revs retained", "plateau revs", "cp",
               "C_T", "C_Q", "P [MW]", "T [MN]", "Q [MN m]", "drift [%/rev]",
               "cp asymptote (Aitken)"), rows)
    for key, label, colour in (("olaf", "OLAF", PALETTE["olaf"]), ("ccblade", "CCBlade", PALETTE["ccblade"]),
                               ("bem", "OpenFAST BEM", PALETTE["bem"]), ("wisdem", "WISDEM", PALETTE["wisdem"])):
        if key in refs:
            ax.axhline(refs[key]["cp"], ls="--", lw=0.9, color=colour, label=f"{label} {refs[key]['cp']:.4f}")
    ax.set(xlabel="revolution", ylabel="cp", title="IEA 15 MW rated point: cp history of the L2 runs",
           ylim=(0.45, 0.70))
    ax.grid(alpha=0.3)
    ax.legend(fontsize=6.5, ncol=2)
    ctx.figure(fig, "fig05_rev_history.png")
    ctx.summary["long_runs"] = {k: {kk: vv for kk, vv in v.items() if kk != "config"}
                                for k, v in store.items()}
    ctx.cache["long"] = store

    # agreement with the references, rotor level
    hdr = ["run"]
    for key in ("olaf", "olaf_int", "ccblade", "bem", "wisdem"):
        if key in refs:
            hdr += [f"cp vs {refs[key]['label']} [%]", f"C_T vs {refs[key]['label']} [%]"]
    for key, res in store.items():
        row = [res["label"]]
        for rk in ("olaf", "olaf_int", "ccblade", "bem", "wisdem"):
            if rk in refs:
                row += [fmt(pct(res["cp"], refs[rk]["cp"]), 1, True),
                        fmt(pct(res["ct"], refs[rk]["ct"]), 1, True)]
        ratios.append(row)
    ctx.table("rotor_agreement", "Rotor-level difference of each run over each reference "
              "(100 (run - ref)/ref)", hdr, ratios)
    brief = ["run"]
    for rk, quantities in (("olaf", ("cp", "C_T")), ("olaf_int", ("cp",)), ("ccblade", ("cp", "C_T")),
                           ("bem", ("cp",)), ("wisdem", ("cp", "C_T"))):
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
                  "cp x cos^3(tilt) is the untilted-rotor estimate of the tilted-rotor cp (not simulated)",
                  ("run", "cp", "cp x cos^3(tilt)", "vs OLAF [%]", "vs OLAF force-integrated [%]"), rows_t)
        ctx.summary["tilt_adjusted"] = adj

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    labels, cpv, ctv, cols = [], [], [], []
    for key in ("t19_alm", "t19_asm", "m3", "asm_g"):
        if key in store:
            labels.append(RUNS[key].label.replace(", ", ",\n"))
            cpv.append(store[key]["cp"])
            ctv.append(store[key]["ct"])
            cols.append(dict(SPANWISE).get(key))
    for key in ("olaf", "olaf_int", "ccblade", "bem", "wisdem"):
        if key in refs:
            labels.append(refs[key]["label"].replace(" (", "\n("))
            cpv.append(refs[key]["cp"])
            ctv.append(refs[key]["ct"])
            cols.append("#bbbbbb")
    x = np.arange(len(labels))
    for ax, vals, name in ((axes[0], cpv, "cp"), (axes[1], ctv, "C_T")):
        ax.bar(x, vals, color=cols)
        ax.set_xticks(x, labels, rotation=60, ha="right", fontsize=6.5)
        ax.set(ylabel=name, ylim=(min(vals) * 0.85, max(vals) * 1.05))
        ax.grid(alpha=0.3, axis="y")
    ctx.figure(fig, "fig06_rotor_coefficients.png")


#: Controlled pairs: (label, run B, run A); the table reports B over A.
PAIRS = (
    ("ASM over ALM, Glauert tip + root", "asm_g", "m3"),
    ("ASM over ALM, D&S tip + Glauert root", "t19_asm", "t19_alm"),
    ("D&S tip over Glauert tip (same library, continuation revs)", "ds_cont", "ctrl"),
    ("Du-Selig rotational augmentation on over off", "ra", "m3"),
    ("nacelle on over off", "nac_on", "nac_off"),
)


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
        ctx.table("model_pairs", "Controlled pairs at the rotor level (B over A; plateau revolutions of B / A)",
                  ("pair", "plateau revs B / A", "cp B", "cp A", "cp [%]", "C_T [%]", "C_Q [%]"), rows)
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
    ctx.table("spanwise_bands", "Spanwise band means of blade 1 over the plateau window; ratios are "
              "run / reference (run c_n, c_t = rotor-plane pair; CCBlade = plane pair; OLAF 15-rev rotated "
              "from the chord frame by compare_spanwise.plane_components)",
              ("run", "band r/R", "stations", "alpha [deg]", "c_n", "c_t",
               "d alpha vs CCBlade [deg]", "c_n / CCBlade", "c_t / CCBlade",
               "d alpha vs OLAF [deg]", "c_n / OLAF", "c_t / OLAF"), band_rows)
    ctx.summary["spanwise_bands"] = summary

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
              ["run", "integrated cp"] + [f"band {n}" for n in names], rows)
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
        ctx.table("torque_excess", "Power-coefficient excess over the force-integrated OLAF profile by band "
                  "(run minus OLAF); last column = share of the total excess lying at r/R >= 0.7",
                  ["run", "total excess"] + [f"band {n}" for n in names] + ["share at r/R >= 0.7 [%]"],
                  excess_rows)
        ctx.summary["torque_excess"] = excess
    axes[0].set(xlabel="r/R", ylabel="dQ/dr, 3 blades [kN m / m]", title="Torque per unit span")
    axes[1].set(xlabel="r/R", ylabel="cumulative cp", title="Cumulative power coefficient")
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
        if path.is_file():
            metrics[key] = json.loads(path.read_text(encoding="utf-8"))
            ctx.note(f"IEA-22 {key} metrics", path, "found")
        else:
            ctx.note(f"IEA-22 {key} metrics", path, "missing")
    rows = []
    for key, label in (("olaf", "OpenFAST OLAF (double precision)"), ("bem", "OpenFAST BEM")):
        if key in metrics:
            m = metrics[key]
            rows.append((label, fmt(m["cp"]), fmt(m["ct"]), fmt(m["cq"], 5),
                         fmt(m.get("cp_ad"), 4), fmt(m.get("ct_ad"), 4)))
    if "alm" in out:
        a = out["alm"]
        rows.append(("turbinesFoam ALM, D&S, L2", fmt(a["cp"]), fmt(a["ct"]), fmt(a["cq"], 5), "", ""))
    if rows:
        ctx.table("iea22_rotor", "IEA-22-280-RWT rated point (11.134927 m/s, 6.853997 rpm, pitch "
                  "4.127462 deg, tilt off): ALM against the OpenFAST references (C_T and C_Q of the ALM "
                  "are the module 'cd' and 'ct' columns; cp_ad / ct_ad are the OpenFAST AeroDyn "
                  "normalisation)", ("case", "cp", "C_T", "C_Q", "cp_ad", "C_T_ad"), rows)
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
                    ylim=(0.5, 1.5), title="IEA-22 ALM vs OpenFAST")
        axes[1].axhline(0.0, color="k", lw=0.6)
        axes[1].set(xlabel="r/R", ylabel="alpha difference [deg]", ylim=(-8, 4))
        for ax in axes:
            ax.grid(alpha=0.3)
            ax.legend(fontsize=7)
        ctx.figure(fig, "fig12_iea22_spanwise.png")
        ctx.table("iea22_bands", "IEA-22 ALM against OpenFAST by r/R band (plateau revs 22-23; "
                  "c_n ratio keeps the historical chord-frame definition of the committed CSV)",
                  ("reference", "band r/R", "stations", "d alpha [deg]", "c_n ratio"), band_rows)
    else:
        plt.close(fig)
    ctx.summary["iea22"] = summary


# ------------------------------------------------------------------------------ main
#: Run directories the repository notes record as deleted by a disk cleanup; the
#: generator checks they are really absent and lists them as lost (never as data).
KNOWN_LOST = (
    ("iea15mw-alm-20rev", "coarse D/32 20-revolution ALM (origin of the quoted cp 0.5591 and of the "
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
              ("source", "V [m/s]", "TSR", "cp", "C_T", "thrust [MN]", "ALM D&S 20-rev cp over it [%]",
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
    """A problem with the section file or one of its markers (reported, nothing written)."""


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


def table_block(out: Path, name: str) -> str:
    if not re.fullmatch(r"\w+", name) or not (out / f"{name}.md").is_file():
        known = sorted(p.stem for p in out.glob("*.md"))
        raise SectionError(f"unknown table {name!r}; generated tables: {', '.join(known)}")
    body = (out / f"{name}.md").read_text(encoding="utf-8")
    return f"{body}\n*Source: `figures/iea/{name}.csv`.*\n"


def update_section(path: Path, out: Path, summary: dict) -> int:
    """Refresh the table/value blocks of ``path`` in place; returns the blocks replaced."""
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
            replacement = f"{begin.group(0)}\n{table_block(out, name)}{end.group(0)}"
        else:
            replacement = f"{begin.group(0)}{resolve_value(summary, name)}{end.group(0)}"
        pieces += [text[cursor:begin.start()], replacement]
        cursor, count, index = end.end(), count + 1, index + 2
    pieces.append(text[cursor:])
    path.write_bytes("".join(pieces).encode("utf-8"))
    return count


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
    parser.add_argument("--store", type=Path, default=None,
                        help="reference store CSV (default <data-root>/analysis/spanwise-references.csv)")
    parser.add_argument("--update-section", type=Path, default=None,
                        help="Markdown file whose table:NAME / value:PATH|FMT blocks are refreshed in place")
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
    if args.update_section is not None and not args.update_section.is_file():
        print(f"error: --update-section: section file {args.update_section} does not exist", file=sys.stderr)
        return 2
    ctx = Context(args)
    ctx.cache["refs"] = load_references(ctx)
    for step in (step_static, step_references, step_setup, step_mesh, step_timestep, step_long, step_pairs,
                 step_spanwise, step_torque, step_iea22, step_literature, step_lost, step_availability):
        step(ctx)
    ctx.out.mkdir(parents=True, exist_ok=True)

    (ctx.out / "summary.json").write_text(json.dumps(plain(ctx.summary), indent=2, sort_keys=True),
                                         encoding="utf-8")
    print(f"wrote {len(ctx.written) + 1} files to {ctx.out}")
    if args.update_section is not None:
        try:
            count = update_section(args.update_section, ctx.out, plain(ctx.summary))
        except SectionError as error:
            print(f"error: --update-section {args.update_section}: {error}", file=sys.stderr)
            return 2
        print(f"updated {count} block(s) in {args.update_section}")
    missing = [d for d in ctx.availability if d["status"] == "missing"]
    for item in missing:
        print(f"missing: {item['dataset']} ({item['path']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
