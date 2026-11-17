#!/usr/bin/env python3
"""Reconstruct the chordwise Cp of an ALM run from an airfoil table and compare it with the taps.

odd/tasks/asm-chordwise-pressure.md, T4 (S3). Post-processing only: no flow change.

Per primary station r/R 0.30/0.47/0.63/0.80/0.95 the window-mean element alpha
(`alpha_deg`) and chord-referenced normal coefficient `cn = cl cos(alpha) +
cd sin(alpha)` (per row, then averaged, as comparePhaseVI's r3 band) are taken
from the element CSVs, and Cp_upper(x/c), Cp_lower(x/c) are rebuilt from the
2D table (`tools/airfoil_cp_table.py`, XFOIL) two ways:

  alpha       table at the simulated alpha, scaled by cn_sim / cn_int(alpha)
              (the scale factor is reported);
  cn-matched  table at the alpha whose cn_int equals cn_sim, no scaling.

A third reconstruction, `table-expcn` (cn-matched with the EXPERIMENTAL cn), is
the pure-table baseline: it isolates the shape error from the load error.

The table is a SHAPE (XFOIL cl runs 0.04-0.09 above the OSU polar), so the load
is imposed by the element cn. cn_int = integral of (Cp_lower - Cp_upper) dx/c.
Interpolation is linear in alpha between CONVERGED rows only; outside the
converged range the nearest converged alpha is used and the station is flagged
`extrapolated`. Stations with alpha (sim or matched) above 14 deg are flagged
`beyond-attached`: the reconstruction is valid for attached flow only.

When the run carries the ASM chordwise output (`postProcessing/
actuatorLineElementsChordwise/0/*.csv`, written by actuatorSurfaceElement when
the `chordwisePressure` shape is on, T5/S4) the strip loads the ASM actually
deposited are compared too: per station the window-mean strip fractions w_k
(sum 1, from the element normal force) times the station cn give the strip
pressure jump dCp_k = cn w_k N (N strips of width 1/N). Reported per station,
with the uniform split of the existing ASM as baseline: `rms_dcp_deposited` /
`rms_dcp_uniform` (RMS vs the tap dCp on the union tap grid, step function),
`xcp_deposited` = sum_k w_k x_k at the strip centres and `xcp_uniform` = 0.5,
their error against the taps, `shape_used_fraction` (share of window rows where
the table was valid; the others deposited uniformly) and `n_strips`. Only the
net jump dCp exists in the ASM (strips carry the net force), so Cp_upper and
Cp_lower are not available separately. The window-mean of w_k is multiplied by
the window-mean cn (product of means).

Metrics are computed on the experimental tap x/c (reconstruction interpolated
onto the taps; LE/TE taps belong to both surfaces): RMS of dCp per surface,
suction peak (min Cp upper at the taps), centre of pressure
x_cp/c = int x dCp dx / int dCp dx on the union tap grid (sim and exp on the
same grid), and cn (integral on that grid).

Usage (from turbinesFoam/validation/phaseVI):
    python3 scripts/compareChordwiseCp.py --alm-dir runs/alm-U7-coarse-seqS-<variant> \\
        --sequence S --speed 7 --revolutions 4 12

Outputs in --out (default results/chordwise-U<u>-<seq>): chordwise_comparison.csv,
station_metrics.csv, report.txt, chordwise_cp.png (matplotlib Agg if available).

Exit codes:
    0  comparison produced (flags are reported, not hidden)
    2  bad input or missing data (missing run/table/experiment, no matching
       taps, no converged table rows, window shorter than four revolutions,
       cp/cd drift above 1 % without --allow-drift)
    3  configured TSR does not match the run (as comparePhaseVI)
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))

import comparePhaseVI  # noqa: E402
import compareSectionLoads  # noqa: E402

STATIONS = (0.30, 0.47, 0.63, 0.80, 0.95)
ATTACHED_ALPHA_MAX = 14.0
CHORDWISE_DIR = Path("postProcessing") / "actuatorLineElementsChordwise" / "0"
DEFAULT_EXPERIMENT = ROOT / "data" / "experiment" / "uae6-archive"
DEFAULT_TABLE = ROOT / "data" / "airfoil-cp" / "S809_Re1M_cp.csv"
METHODS = ("alpha", "cnmatched", "tableexpcn")
_trapz = getattr(np, "trapezoid", None) or np.trapz


class BadInput(Exception):
    """Input missing or unusable; exit code 2."""


# ----------------------------------------------------------------------------
# airfoil table
# ----------------------------------------------------------------------------
class CpTable:
    """Cp_upper/Cp_lower(x/c) per converged alpha, from the airfoil_cp_table CSV."""

    def __init__(self, alphas, x, upper, lower, cn_int):
        order = np.argsort(alphas)
        self.alphas = np.asarray(alphas, float)[order]
        self.x = np.asarray(x, float)
        self.upper = np.asarray(upper, float)[order]
        self.lower = np.asarray(lower, float)[order]
        self.cn_int = np.asarray(cn_int, float)[order]

    @classmethod
    def from_csv(cls, path: Path) -> "CpTable":
        if not Path(path).is_file():
            raise BadInput(f"airfoil Cp table not found: {path}")
        data: dict[float, dict] = {}
        with open(path, newline="") as handle:
            for row in csv.DictReader(handle):
                if str(row["converged"]).strip() not in ("1", "1.0", "True", "true"):
                    continue
                entry = data.setdefault(
                    float(row["alpha_deg"]),
                    {"upper": [], "lower": [], "cn": float(row["cn_int"])},
                )
                entry[row["surface"]].append((float(row["x_over_c"]), float(row["cp"])))
        if not data:
            raise BadInput(f"{path}: no converged rows")
        alphas = sorted(data)
        x = np.array(sorted(p[0] for p in data[alphas[0]]["upper"]))
        up, lo, cn = [], [], []
        for alpha in alphas:
            for key, store in (("upper", up), ("lower", lo)):
                pts = sorted(data[alpha][key])
                if len(pts) != len(x) or not np.allclose([p[0] for p in pts], x):
                    raise BadInput(f"{path}: alpha {alpha} {key} grid differs")
                store.append([p[1] for p in pts])
            cn.append(data[alpha]["cn"])
        return cls(alphas, x, up, lo, cn)

    def at_alpha(self, alpha: float):
        """(upper, lower, cn_int, alpha_used, extrapolated); clamped to the converged range."""
        lo_a, hi_a = self.alphas[0], self.alphas[-1]
        used = min(max(alpha, lo_a), hi_a)
        extrapolated = used != alpha
        i = int(np.searchsorted(self.alphas, used))
        if i == 0 or self.alphas[min(i, len(self.alphas) - 1)] == used:
            j = min(i, len(self.alphas) - 1)
            return self.upper[j], self.lower[j], float(self.cn_int[j]), used, extrapolated
        a0, a1 = self.alphas[i - 1], self.alphas[i]
        w = (used - a0) / (a1 - a0)
        return (
            (1 - w) * self.upper[i - 1] + w * self.upper[i],
            (1 - w) * self.lower[i - 1] + w * self.lower[i],
            float((1 - w) * self.cn_int[i - 1] + w * self.cn_int[i]),
            used,
            extrapolated,
        )

    def alpha_for_cn(self, cn: float):
        """Smallest alpha whose cn_int equals cn (first crossing); (alpha, extrapolated)."""
        c = self.cn_int
        if cn <= c[0]:
            return float(self.alphas[0]), cn < c[0]
        for i in range(1, len(c)):
            if (c[i - 1] - cn) * (c[i] - cn) <= 0 and c[i] != c[i - 1]:
                w = (cn - c[i - 1]) / (c[i] - c[i - 1])
                return float(self.alphas[i - 1] + w * (self.alphas[i] - self.alphas[i - 1])), False
        return float(self.alphas[int(np.argmax(c))]), True


def reconstruct_alpha(table: CpTable, alpha: float, cn: float):
    """Table at alpha scaled so the integral equals cn. -> (up, lo, scale, flags)."""
    up, lo, cn_tab, used, extrapolated = table.at_alpha(alpha)
    if abs(cn_tab) < 1e-6:
        raise BadInput(f"table cn_int({alpha:.2f}) is ~0; cannot scale")
    scale = cn / cn_tab
    return up * scale, lo * scale, scale, used, extrapolated


def reconstruct_cnmatched(table: CpTable, cn: float):
    """Table at the alpha with cn_int == cn, unscaled. -> (up, lo, alpha, extrapolated)."""
    alpha, extrapolated = table.alpha_for_cn(cn)
    up, lo, _, used, _ = table.at_alpha(alpha)
    return up, lo, used, extrapolated


# ----------------------------------------------------------------------------
# distributions
# ----------------------------------------------------------------------------
def cn_and_xcp(x, cp_upper, cp_lower):
    """(cn, x_cp/c) of a pressure jump dCp = Cp_lower - Cp_upper on one grid."""
    x = np.asarray(x, float)
    dcp = np.asarray(cp_lower, float) - np.asarray(cp_upper, float)
    cn = float(_trapz(dcp, x))
    if abs(cn) < 1e-9:
        return cn, float("nan")
    return cn, float(_trapz(x * dcp, x) / cn)


def tap_curves(rows):
    """Per-surface (x, cp, std) with LE/TE taps shared by both surfaces, sorted by x."""
    out = {}
    for surface in ("upper", "lower"):
        pts = sorted(
            (float(r["x_over_c"]), float(r["cp_mean"]), float(r["cp_std"]))
            for r in rows if r["surface"] in (surface, "leading", "trailing")
        )
        out[surface] = tuple(np.array(col) for col in zip(*pts))
    return out


def on_union_grid(curves, up_fn, lo_fn):
    """Tap-grid jump for exp (interpolating each surface) and for a reconstruction."""
    xs = np.union1d(curves["upper"][0], curves["lower"][0])
    exp_u = np.interp(xs, curves["upper"][0], curves["upper"][1])
    exp_l = np.interp(xs, curves["lower"][0], curves["lower"][1])
    return xs, exp_u, exp_l, up_fn(xs), lo_fn(xs)


# ----------------------------------------------------------------------------
# simulation
# ----------------------------------------------------------------------------
def station_state(alm_dir: Path, speed: float, config_sequence: str, revolutions,
                  allow_drift: bool):
    """{station: (alpha_deg, cn)} window means interpolated to the station r/R."""
    alm_dir = Path(alm_dir)
    if not (alm_dir / comparePhaseVI.ELEMENT_DIR).is_dir():
        raise BadInput(f"element directory not found: {alm_dir / comparePhaseVI.ELEMENT_DIR}")
    if not (alm_dir / comparePhaseVI.TURBINE_CSV).is_file():
        raise BadInput(f"turbine.csv not found: {alm_dir / comparePhaseVI.TURBINE_CSV}")
    start, end, _ = compareSectionLoads.converged_window(
        alm_dir, speed, config_sequence, revolutions, allow_drift)
    cfg = comparePhaseVI.load_config(comparePhaseVI.DEFAULT_CONFIG)
    radius = float(cfg["turbine"]["radius"])
    elements = comparePhaseVI.read_elements(alm_dir / comparePhaseVI.ELEMENT_DIR)
    cn_profile = comparePhaseVI.spanwise_profile(elements, start, end, False, radius)
    alpha_profile = []
    for _, rows in elements:
        window = [r for r in rows if start <= float(r["time"]) <= end]
        alpha_profile.append((
            comparePhaseVI.r_over_r_from_root_dist(
                comparePhaseVI.mean([float(r["root_dist"]) for r in window]), radius),
            comparePhaseVI.mean([float(r["alpha_deg"]) for r in window]),
        ))
    alpha_profile.sort()
    return {
        s: (comparePhaseVI.interpolate(alpha_profile, s)[0],
            comparePhaseVI.interpolate(cn_profile, s)[0])
        for s in STATIONS
    }


def deposited_state(alm_dir: Path, speed: float, config_sequence: str, revolutions,
                    allow_drift: bool):
    """{station: (w_mean array, shape_used_fraction)} from the ASM chordwise output, or None.

    None when the run has no chordwise output directory (shape off / ALM run).
    """
    alm_dir = Path(alm_dir)
    cdir = alm_dir / CHORDWISE_DIR
    if not cdir.is_dir():
        return None
    start, end, _ = compareSectionLoads.converged_window(
        alm_dir, speed, config_sequence, revolutions, allow_drift)
    cfg = comparePhaseVI.load_config(comparePhaseVI.DEFAULT_CONFIG)
    radius = float(cfg["turbine"]["radius"])
    profile = []
    for path, rows in comparePhaseVI.read_elements(cdir):
        keys = []
        while f"w{len(keys)}" in rows[0]:
            keys.append(f"w{len(keys)}")
        if not keys or "shape_used" not in rows[0]:
            raise BadInput(f"{path}: expected columns w0..w<N-1> and shape_used "
                           "(actuatorSurfaceElement chordwise output)")
        window = [r for r in rows if start <= float(r["time"]) <= end]
        if not window:
            raise BadInput(f"{path}: no rows in the averaging window {start:g}..{end:g}")
        profile.append((
            comparePhaseVI.r_over_r_from_root_dist(
                comparePhaseVI.mean([float(r["root_dist"]) for r in window]), radius),
            *[comparePhaseVI.mean([float(r[k]) for r in window]) for k in keys],
            comparePhaseVI.mean([float(r["shape_used"]) for r in window]),
        ))
    profile.sort()
    if len({len(row) for row in profile}) != 1:
        raise BadInput(f"{cdir}: elements disagree on the number of strips")
    out = {}
    for station in STATIONS:
        values = comparePhaseVI.interpolate(profile, station)
        out[station] = (np.array(values[:-1]), float(values[-1]))
    return out


def read_taps(experiment_dir: Path, sequence: str, speed: float):
    path = Path(experiment_dir) / "chordwise_cp.csv"
    if not path.is_file():
        raise BadInput(f"experiment file not found: {path}")
    stations: dict[float, list] = {}
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            if row["sequence"] == sequence and abs(float(row["wind_speed_m_s"]) - speed) < 1e-6:
                stations.setdefault(round(float(row["r_over_R"]), 2), []).append(row)
    missing = [s for s in STATIONS if s not in stations]
    if missing:
        raise BadInput(f"{path}: no taps for sequence {sequence} {speed:g} m/s at r/R {missing}")
    return stations


# ----------------------------------------------------------------------------
# comparison
# ----------------------------------------------------------------------------
def evaluate_station(table: CpTable, station: float, alpha: float, cn_sim: float, tap_rows):
    curves = tap_curves(tap_rows)
    xs_all = np.union1d(curves["upper"][0], curves["lower"][0])
    xe, eu, el, _, _ = on_union_grid(curves, lambda x: x, lambda x: x)
    cn_exp, xcp_exp = cn_and_xcp(xe, eu, el)

    recon = {}
    up, lo, scale, alpha_used, extrap_a = reconstruct_alpha(table, alpha, cn_sim)
    recon["alpha"] = (up, lo, {"scale": scale, "alpha_used": alpha_used}, extrap_a)
    up, lo, a_m, extrap_m = reconstruct_cnmatched(table, cn_sim)
    recon["cnmatched"] = (up, lo, {"alpha_used": a_m}, extrap_m)
    up, lo, a_e, extrap_e = reconstruct_cnmatched(table, cn_exp)
    recon["tableexpcn"] = (up, lo, {"alpha_used": a_e}, extrap_e)

    metrics = {
        "station": station, "alpha_sim": alpha, "cn_sim": cn_sim, "cn_exp": cn_exp,
        "xcp_exp": xcp_exp,
        "cpmin_exp": float(curves["upper"][1].min()),
        "cp_std_peak_exp": float(curves["upper"][2][np.argmin(curves["upper"][1])]),
    }
    flags = []
    series = {}
    for name, (up, lo, info, extrap) in recon.items():
        fu = lambda x, up=up: np.interp(x, table.x, up)  # noqa: E731
        fl = lambda x, lo=lo: np.interp(x, table.x, lo)  # noqa: E731
        xs, _, _, su, sl = on_union_grid(curves, fu, fl)
        cn_t, xcp = cn_and_xcp(xs, su, sl)
        tu = fu(curves["upper"][0])
        tl = fl(curves["lower"][0])
        metrics[f"alpha_used_{name}"] = info["alpha_used"]
        if "scale" in info:
            metrics["scale_alpha"] = info["scale"]
        metrics[f"rms_upper_{name}"] = float(np.sqrt(np.mean((tu - curves["upper"][1]) ** 2)))
        metrics[f"rms_lower_{name}"] = float(np.sqrt(np.mean((tl - curves["lower"][1]) ** 2)))
        metrics[f"cpmin_{name}"] = float(tu.min())
        metrics[f"cpmin_err_{name}"] = float(tu.min() - curves["upper"][1].min())
        metrics[f"cn_tapgrid_{name}"] = cn_t
        metrics[f"xcp_{name}"] = xcp
        metrics[f"xcp_err_{name}"] = xcp - xcp_exp
        if extrap:
            flags.append(f"extrapolated:{name}")
        if info["alpha_used"] > ATTACHED_ALPHA_MAX:
            flags.append(f"beyond-attached:{name}")
        series[name] = (fu, fl)
    if alpha > ATTACHED_ALPHA_MAX:
        flags.append("beyond-attached:alpha_sim")
    metrics["flags"] = ";".join(sorted(set(flags)))
    return metrics, curves, series


def step_function(w, cn):
    """dCp(x) of strips carrying cn w_k over equal widths 1/N (the last strip includes x = 1)."""
    w = np.asarray(w, float)
    n = len(w)
    jump = cn * w * n

    def fn(x):
        idx = np.clip(np.floor(np.asarray(x, float) * n).astype(int), 0, n - 1)
        return jump[idx]
    return fn


def evaluate_deposited(curves, cn_sim, w, used_fraction):
    """Metrics of the deposited strip loads against the taps, with the uniform ASM baseline."""
    xs, eu, el, _, _ = on_union_grid(curves, lambda x: x, lambda x: x)
    dcp_exp = el - eu
    cn_exp, xcp_exp = cn_and_xcp(xs, eu, el)
    n = len(w)
    mids = (np.arange(n) + 0.5) / n
    out = {"n_strips": float(n), "shape_used_fraction": used_fraction}
    series = {}
    for name, weights in (("deposited", np.asarray(w, float)), ("uniform", np.full(n, 1.0 / n))):
        fn = step_function(weights, cn_sim)
        out[f"rms_dcp_{name}"] = float(np.sqrt(np.mean((fn(xs) - dcp_exp) ** 2)))
        out[f"xcp_{name}"] = float(np.dot(weights, mids))
        out[f"xcp_err_{name}"] = out[f"xcp_{name}"] - xcp_exp
        series[name] = fn
    return out, series


def rows_for_station(station, curves, series):
    out = []
    for surface in ("upper", "lower"):
        x, cp, std = curves[surface]
        fu, fl = series["alpha"]
        gu, gl = series["cnmatched"]
        fa = fu if surface == "upper" else fl
        fc = gu if surface == "upper" else gl
        for xi, cpi, si in zip(x, cp, std):
            out.append({
                "station": f"{station:.2f}", "surface": surface, "x_over_c": f"{xi:.5f}",
                "cp_exp": f"{cpi:.6f}", "cp_std_exp": f"{si:.6f}",
                "cp_sim_alpha": f"{float(fa(xi)):.6f}",
                "cp_sim_cnmatched": f"{float(fc(xi)):.6f}",
            })
    return out


def write_figure(path, table, results):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    fig, axes = plt.subplots(1, len(STATIONS), figsize=(4 * len(STATIONS), 4.2), sharey=True)
    for ax, (station, (m, curves, series)) in zip(axes, results.items()):
        for surface, marker in (("upper", "o"), ("lower", "s")):
            x, cp, std = curves[surface]
            ax.errorbar(x, -cp, yerr=std, fmt=marker, ms=3, lw=0.8, color="k",
                        mfc="none" if surface == "lower" else "k",
                        label=f"exp {surface}")
        xg = np.linspace(0, 1, 400)
        for name, style, colour in (("alpha", "-", "C0"), ("cnmatched", "--", "C3")):
            fu, fl = series[name]
            ax.plot(xg, -fu(xg), style, color=colour, lw=1.1, label=f"sim {name}")
            ax.plot(xg, -fl(xg), style, color=colour, lw=1.1)
        ax.set_title(f"r/R {station:.2f}  alpha {m['alpha_sim']:.1f}  cn {m['cn_sim']:.2f}"
                     + (" *" if m["flags"] else ""), fontsize=9)
        ax.set_xlabel("x/c")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("-Cp")
    axes[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return True


# ----------------------------------------------------------------------------
# exported nodal forces (bladeSurface fsi export) -> Cp, conservation
#   odd/tasks/fsi-surface-pressure-forces.md T5 (S1-S4)
# ----------------------------------------------------------------------------
KEY_DIGITS = 9
SIDE_NORMAL_MIN = 0.1  # as bladeSurfaceSource: below it the side comes from the position


def _key(value: float) -> float:
    return round(float(value), KEY_DIGITS)


class ExportRun:
    """Node/station/element output of one blade-surface run with the fsi export on."""

    def __init__(self, path, nodes, stations, elements, has_export, node_columns):
        self.path = Path(path)
        self.nodes = nodes          # {time: {station: {column: ndarray}}}
        self.stations = stations    # {(time, station): {column: float or str}}
        self.elements = elements    # [(root_dist, {time: rel_vel_mag})] sorted by root_dist
        self.has_export = has_export
        self.node_columns = node_columns

    def times(self):
        return sorted(self.nodes)


def _read_csv(path: Path):
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle))


def read_export_run(run_dir, blade: str = "blade1") -> ExportRun:
    """Read `postProcessing/bladeSurface/turbine.<blade>.surface{,_nodes}.csv` and the element CSVs.

    Raises BadInput when the run, the node CSV (needs `writeNodePerf true`), the
    station CSV or the element CSVs are missing.
    """
    run_dir = Path(run_dir)
    if not run_dir.is_dir():
        raise BadInput(f"export run not found: {run_dir}")
    bdir = run_dir / "postProcessing" / "bladeSurface"
    node_csv = bdir / f"turbine.{blade}.surface_nodes.csv"
    station_csv = bdir / f"turbine.{blade}.surface.csv"
    for path, hint in ((node_csv, "needs `writeNodePerf true` on the blade"),
                       (station_csv, "needs `writePerf true` on the blade")):
        if not path.is_file():
            raise BadInput(f"export file not found: {path} ({hint})")

    node_rows = _read_csv(node_csv)
    if not node_rows:
        raise BadInput(f"{node_csv}: no data rows")
    columns = list(node_rows[0])
    has_export = "exp_fx" in columns
    stations = {}
    row_stations: dict = {}  # {time: [station, ...]} in CSV (element index) order
    for row in _read_csv(station_csv):
        t, s = _key(row["time"]), _key(row["station"])
        stations[(t, s)] = {k: (float(v) if k != "cp_reason" else v) for k, v in row.items()}
        row_stations.setdefault(t, []).append(s)
    if not stations:
        raise BadInput(f"{station_csv}: no data rows")

    # A node's `station` is its own span coordinate; the solver patch it belongs to is
    # the element with the nearest station, first minimum on a tie
    # (bladeSurfaceSampler::buildPartition), so nodes join that station row.
    grouped: dict = {}
    for row in node_rows:
        t = _key(row["time"])
        if t not in row_stations:
            raise BadInput(f"{run_dir}: node station {float(row['station']):g} at t={t:g} "
                           "has no station row")
        candidates = row_stations[t]
        s = candidates[int(np.argmin(np.abs(np.asarray(candidates) - float(row["station"]))))]
        grouped.setdefault(t, {}).setdefault(s, []).append(row)
    numeric = [c for c in columns if c != "node"]
    nodes = {
        t: {s: {c: np.array([float(r[c]) for r in rows]) for c in numeric}
            for s, rows in per.items()}
        for t, per in grouped.items()
    }

    elements = []
    files = sorted(run_dir.glob(f"postProcessing/actuatorLineElements/*/turbine.{blade}.element*.csv"))
    if not files:
        raise BadInput(f"element CSVs not found under {run_dir / 'postProcessing/actuatorLineElements'}"
                       " (needed for the dynamic pressure)")
    by_element: dict = {}
    for path in files:
        for row in _read_csv(path):
            by_element.setdefault(path.name, []).append(row)
    for rows in by_element.values():
        elements.append((comparePhaseVI.mean([float(r["root_dist"]) for r in rows]),
                         {_key(r["time"]): float(r["rel_vel_mag"]) for r in rows}))
    elements.sort(key=lambda item: item[0])
    return ExportRun(run_dir, nodes, stations, elements, has_export, columns)


def nodal_force(nodes, rho: float):
    """(n, 3) exported face force in N: the `exp_f*` columns, else rho * the kinematic `f*`."""
    if "exp_fx" in nodes:
        return np.column_stack([nodes["exp_fx"], nodes["exp_fy"], nodes["exp_fz"]])
    return rho * np.column_stack([nodes["fx"], nodes["fy"], nodes["fz"]])


def element_cp_profile(nodes, q: float, rho: float = 1.0, nbins: int = 12):
    """Cp(x/c) of one element patch from its nodal forces: (bin centres, Cp upper, Cp lower).

    Face Cp = -(F . n)/(A q) with n the outward face normal (the export puts F =
    -Cp q A n on a table-driven face). The element normal nE is the dominant
    axis of the area-weighted normals (thickness direction), signed so that the
    net force along it is positive (suction on the nE side, as the export's
    kappa > 0 convention); a face is upper when n . nE > 0 (by position about
    the patch centre when |n . nE| < 0.1, as the export). Bins are uniform in
    x/c, area-weighted; an empty bin is NaN.
    """
    n = np.column_stack([nodes["nx"], nodes["ny"], nodes["nz"]])
    pos = np.column_stack([nodes["x"], nodes["y"], nodes["z"]])
    area = np.asarray(nodes["area"], float)
    force = nodal_force(nodes, rho)

    tensor = (n * area[:, None]).T @ n
    _, vectors = np.linalg.eigh(tensor)
    nE = vectors[:, -1]
    if float(force.sum(axis=0) @ nE) < 0.0:
        nE = -nE

    ns = n @ nE
    centre = (pos * area[:, None]).sum(axis=0) / area.sum()
    upper = np.where(np.abs(ns) > SIDE_NORMAL_MIN, ns > 0.0, (pos - centre) @ nE >= 0.0)
    cp = -np.einsum("ij,ij->i", force, n) / (area * q)

    xc = np.asarray(nodes["chord_fraction"], float)
    idx = np.clip(np.floor(xc * nbins).astype(int), 0, nbins - 1)
    out = {}
    for side, mask in (("upper", upper), ("lower", ~upper)):
        values = np.full(nbins, np.nan)
        for b in range(nbins):
            sel = mask & (idx == b)
            if sel.any():
                values[b] = float((cp[sel] * area[sel]).sum() / area[sel].sum())
        out[side] = values
    return (np.arange(nbins) + 0.5) / nbins, out["upper"], out["lower"]


def _rel_velocity(run: ExportRun, root_dist: float, time: float) -> float:
    """rel_vel_mag of the element nearest in root distance, at the nearest written time."""
    _, series = min(run.elements, key=lambda e: abs(e[0] - root_dist))
    t = min(series, key=lambda s: abs(s - time))
    return series[t]


def run_profiles(run: ExportRun, rho: float, nbins: int, times=None):
    """[(r/R, mean Cp upper, mean Cp lower)] over the window, sorted by r/R, one per element."""
    selected = [t for t in run.times() if times is None or times[0] <= t <= times[1]]
    if not selected:
        raise BadInput(f"{run.path}: no exported time in the window {times}")
    radius = float(comparePhaseVI.load_config(comparePhaseVI.DEFAULT_CONFIG)["turbine"]["radius"])
    acc: dict = {}
    for t in selected:
        for station, nodes in run.nodes[t].items():
            row = run.stations.get((t, station))
            if row is None:
                raise BadInput(f"{run.path}: node station {station:g} at t={t:g} has no station row")
            rd = row["root_dist"]
            q = 0.5 * rho * _rel_velocity(run, rd, t) ** 2
            _, up, lo = element_cp_profile(nodes, q, rho, nbins)
            acc.setdefault(station, [rd, [], []])[1].append(up)
            acc[station][2].append(lo)
    out = []
    for rd, ups, los in acc.values():
        with np.errstate(all="ignore"):
            out.append((comparePhaseVI.r_over_r_from_root_dist(rd, radius),
                        np.nanmean(np.array(ups), axis=0), np.nanmean(np.array(los), axis=0)))
    out.sort(key=lambda item: item[0])
    return out


def station_profile(profiles, station: float):
    """Cp upper/lower at r/R `station`, linear between the bracketing elements (NaN-aware)."""
    rr = np.array([p[0] for p in profiles])
    if station <= rr[0]:
        return profiles[0][1], profiles[0][2]
    if station >= rr[-1]:
        return profiles[-1][1], profiles[-1][2]
    j = int(np.searchsorted(rr, station))
    w = (station - rr[j - 1]) / (rr[j] - rr[j - 1])
    out = []
    for k in (1, 2):
        a, b = profiles[j - 1][k], profiles[j][k]
        with np.errstate(all="ignore"):
            blend = (1 - w) * a + w * b
        blend = np.where(np.isnan(a), b, np.where(np.isnan(b), a, blend))
        out.append(blend)
    return out[0], out[1]


def evaluate_export_station(station, x_bins, cp_upper, cp_lower, tap_rows):
    """Tap-grid metrics of an exported-force Cp profile (same definitions as evaluate_station)."""
    curves = tap_curves(tap_rows)
    ok_u, ok_l = ~np.isnan(cp_upper), ~np.isnan(cp_lower)
    if not ok_u.any() or not ok_l.any():
        raise BadInput(f"r/R {station:.2f}: the exported Cp profile has no filled bin on a side")
    fu = lambda x: np.interp(x, x_bins[ok_u], cp_upper[ok_u])  # noqa: E731
    fl = lambda x: np.interp(x, x_bins[ok_l], cp_lower[ok_l])  # noqa: E731
    xe, eu, el, _, _ = on_union_grid(curves, lambda x: x, lambda x: x)
    cn_exp, xcp_exp = cn_and_xcp(xe, eu, el)
    xs, _, _, su, sl = on_union_grid(curves, fu, fl)
    cn_t, xcp = cn_and_xcp(xs, su, sl)
    tu, tl = fu(curves["upper"][0]), fl(curves["lower"][0])
    metrics = {
        "station": station, "cn_exp": cn_exp, "xcp_exp": xcp_exp,
        "cn_tapgrid": cn_t, "xcp": xcp, "xcp_err": xcp - xcp_exp,
        "rms_upper": float(np.sqrt(np.mean((tu - curves["upper"][1]) ** 2))),
        "rms_lower": float(np.sqrt(np.mean((tl - curves["lower"][1]) ** 2))),
        "cpmin": float(tu.min()),
        "cpmin_err": float(tu.min() - curves["upper"][1].min()),
        "bins_filled_upper": int(ok_u.sum()), "bins_filled_lower": int(ok_l.sum()),
    }
    return metrics, curves, (fu, fl)


def conservation_rows(run: ExportRun, rho: float = 1.0, moment_ref: ExportRun | None = None,
                      times=None):
    """Per (time, element): sum of the nodal forces and of their moment about the quarter-chord
    pivot against the element force (station CSV) and element moment.

    The element moment and pivot come from the run's own station CSV when it has
    `mx..mz`/`pivot_*` (pressure export), else from `moment_ref` (a run of the same
    flow with the pressure export: the flow deposition is unchanged by it), else the
    moment residual is NaN (`moment_checked` False). force_residual = |sum F - F_el| /
    |F_el|; moment_residual = |sum (X - P) x F - M_el| / |M_el| (error also in N m).
    """
    radius = float(comparePhaseVI.load_config(comparePhaseVI.DEFAULT_CONFIG)["turbine"]["radius"])
    rows = []
    for t in run.times():
        if times is not None and not times[0] <= t <= times[1]:
            continue
        for station, nodes in sorted(run.nodes[t].items()):
            srow = run.stations.get((t, station))
            if srow is None:
                raise BadInput(f"{run.path}: node station {station:g} at t={t:g} has no station row")
            force = nodal_force(nodes, rho)
            pos = np.column_stack([nodes["x"], nodes["y"], nodes["z"]])
            f_el = np.array([srow["force_x"], srow["force_y"], srow["force_z"]])
            f_err = float(np.linalg.norm(force.sum(axis=0) - f_el))
            row = {"time": t, "station": station,
                   "r_over_r": comparePhaseVI.r_over_r_from_root_dist(srow["root_dist"], radius),
                   "n_nodes": int(len(force)), "force_error_N": f_err,
                   "force_residual": f_err / max(float(np.linalg.norm(f_el)), 1e-30),
                   "moment_checked": False, "moment_error_Nm": float("nan"),
                   "moment_residual": float("nan")}
            msrc = srow if "mx" in srow else (moment_ref.stations.get((t, station))
                                              if moment_ref is not None else None)
            if msrc is not None and "mx" in msrc:
                pivot = np.array([msrc["pivot_x"], msrc["pivot_y"], msrc["pivot_z"]])
                m_el = np.array([msrc["mx"], msrc["my"], msrc["mz"]])
                m_nodal = np.cross(pos - pivot, force).sum(axis=0)
                m_err = float(np.linalg.norm(m_nodal - m_el))
                row.update(moment_checked=True, moment_error_Nm=m_err,
                           moment_residual=m_err / max(float(np.linalg.norm(m_el)), 1e-30))
            rows.append(row)
    return rows


def parse_export_runs(items):
    out = {}
    for item in items:
        label, sep, path = item.partition("=")
        if not sep or not label or not path:
            raise BadInput(f"--export-run expects LABEL=RUN_DIR, got '{item}'")
        if label in out:
            raise BadInput(f"--export-run label '{label}' given twice")
        out[label] = Path(path)
    return out


def export_main(args) -> int:
    out = args.out or Path("results") / f"chordwise-U{args.speed:g}-{args.sequence}"
    try:
        paths = parse_export_runs(args.export_run)
        if args.moment_ref is not None and args.moment_ref not in paths:
            raise BadInput(f"--moment-ref '{args.moment_ref}' is not one of the --export-run labels")
        taps = read_taps(args.experiment_dir, args.sequence, args.speed)
        window = tuple(args.times) if args.times else None
        runs = {label: read_export_run(path, args.blade) for label, path in paths.items()}
        ref = runs[args.moment_ref] if args.moment_ref else None
        metrics, series, conservation = {}, {}, []
        for label, run in runs.items():
            profiles = run_profiles(run, args.rho, args.cp_bins, window)
            for station in STATIONS:
                up, lo = station_profile(profiles, station)
                x_bins = (np.arange(args.cp_bins) + 0.5) / args.cp_bins
                m, curves, fns = evaluate_export_station(station, x_bins, up, lo, taps[station])
                metrics[(label, station)] = m
                series[(label, station)] = (curves, fns)
            for row in conservation_rows(run, args.rho, ref if ref is not run else None, window):
                conservation.append({"run": label, **row})
    except BadInput as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    out.mkdir(parents=True, exist_ok=True)
    with open(out / "export_station_metrics.csv", "w", newline="") as handle:
        keys = ["run"] + list(next(iter(metrics.values())))
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        for (label, _), m in metrics.items():
            writer.writerow({"run": label, **{k: (f"{v:.6g}" if isinstance(v, float) else v)
                                              for k, v in m.items()}})
    with open(out / "export_conservation.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(conservation[0]))
        writer.writeheader()
        for row in conservation:
            writer.writerow({k: (f"{v:.9g}" if isinstance(v, float) else v) for k, v in row.items()})
    with open(out / "export_cp_comparison.csv", "w", newline="") as handle:
        labels = list(runs)
        writer = csv.writer(handle)
        writer.writerow(["station", "surface", "x_over_c", "cp_exp"]
                        + [f"cp_{label}" for label in labels])
        for station in STATIONS:
            curves = series[(labels[0], station)][0]
            for surface, idx in (("upper", 0), ("lower", 1)):
                x, cp, _ = curves[surface]
                for xi, cpi in zip(x, cp):
                    writer.writerow([f"{station:.2f}", surface, f"{xi:.5f}", f"{cpi:.6f}"]
                                    + [f"{float(series[(label, station)][1][idx](xi)):.6f}"
                                       for label in labels])

    lines = [f"Exported nodal forces -> Cp vs taps: sequence {args.sequence}, {args.speed:g} m/s, "
             f"rho {args.rho:g}, {args.cp_bins} chordwise bins"
             + (f", times {window[0]:g}..{window[1]:g}" if window else ""),
             "Cp = -(F.n)/(A q), q from the element rel_vel_mag; uniform = tangential+normal "
             "share of the element force, so its Cp is what the structure receives, not a pressure.",
             "", f"{'run':>10} {'r/R':>5} {'cn_exp':>7} {'cn_exp_nodal':>12} {'rmsU':>6} {'rmsL':>6} "
             f"{'cpminErr':>8} {'xcp':>6} {'xcpExp':>6}"]
    for (label, station), m in metrics.items():
        lines.append(f"{label:>10} {station:5.2f} {m['cn_exp']:7.3f} {m['cn_tapgrid']:12.3f} "
                     f"{m['rms_upper']:6.3f} {m['rms_lower']:6.3f} {m['cpmin_err']:8.3f} "
                     f"{m['xcp']:6.3f} {m['xcp_exp']:6.3f}")
    lines += ["", "Conservation (all elements, all times): max over rows; moment about the quarter-chord "
              "pivot against the element moment (NaN = no moment source)",
              f"{'run':>10} {'rows':>5} {'force_res_max':>13} {'force_res_mean':>14} "
              f"{'moment_checked':>14} {'moment_res_max':>14} {'moment_res_mean':>15}"]
    for label in runs:
        rows = [r for r in conservation if r["run"] == label]
        fr = np.array([r["force_residual"] for r in rows])
        mr = np.array([r["moment_residual"] for r in rows if r["moment_checked"]])
        lines.append(f"{label:>10} {len(rows):5d} {fr.max():13.3e} {fr.mean():14.3e} "
                     f"{len(mr):14d} {(mr.max() if len(mr) else float('nan')):14.3e} "
                     f"{(mr.mean() if len(mr) else float('nan')):15.3e}")
    (out / "export_report.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    write_export_figure(out / "export_cp.png", runs, series)
    return 0


def write_export_figure(path, runs, series):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("note: matplotlib unavailable, figure skipped", file=sys.stderr)
        return False
    fig, axes = plt.subplots(1, len(STATIONS), figsize=(4 * len(STATIONS), 4.2), sharey=True)
    xg = np.linspace(0, 1, 200)
    first = next(iter(runs))
    for ax, station in zip(axes, STATIONS):
        curves = series[(first, station)][0]
        for surface, marker in (("upper", "o"), ("lower", "s")):
            x, cp, std = curves[surface]
            ax.errorbar(x, -cp, yerr=std, fmt=marker, ms=3, lw=0.8, color="k",
                        mfc="none" if surface == "lower" else "k", label=f"exp {surface}")
        for i, label in enumerate(runs):
            fu, fl = series[(label, station)][1]
            ax.plot(xg, -fu(xg), "-", color=f"C{i}", lw=1.1, label=label)
            ax.plot(xg, -fl(xg), "-", color=f"C{i}", lw=1.1)
        ax.set_title(f"r/R {station:.2f}", fontsize=9)
        ax.set_xlabel("x/c")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("-Cp")
    axes[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return True


DEPOSITED_FIELDS = ("n_strips", "shape_used_fraction", "rms_dcp_deposited", "rms_dcp_uniform",
                    "xcp_deposited", "xcp_uniform", "xcp_err_deposited", "xcp_err_uniform")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--alm-dir", type=Path, default=None,
                        help="ALM/ASM run to reconstruct from the airfoil table "
                             "(required unless --export-run is given)")
    parser.add_argument("--export-run", action="append", default=[], metavar="LABEL=RUN_DIR",
                        help="run with the blade-surface fsi export (writeNodePerf true): convert "
                             "its exported nodal forces to Cp and compare with the taps; repeatable "
                             "(e.g. uniform=... pressure=...)")
    parser.add_argument("--moment-ref", default=None, metavar="LABEL",
                        help="--export-run label whose station CSV (pivot, mx..mz; pressure export) "
                             "supplies the element moment of runs that do not write it")
    parser.add_argument("--rho", type=float, default=1.0,
                        help="blade-dict rho of the export runs (kinematic forces of incompressible "
                             "runs are scaled by it; default 1, the dictionary default)")
    parser.add_argument("--cp-bins", type=int, default=12,
                        help="chordwise bins of the exported-force Cp (default 12)")
    parser.add_argument("--times", nargs=2, type=float, metavar=("T0", "T1"), default=None,
                        help="exported-time window of --export-run (default all)")
    parser.add_argument("--blade", default="blade1", help="blade of --export-run (default blade1)")
    parser.add_argument("--sequence", default="S", help="H, S, T, U, J, I (experiment taps)")
    parser.add_argument("--config-sequence", default=None,
                        help="sequence table for the TSR check (default: S for T/U/J/I, else --sequence)")
    parser.add_argument("--speed", type=float, default=7.0)
    parser.add_argument("--revolutions", nargs=2, type=float, metavar=("DISCARD", "END"),
                        default=None)
    parser.add_argument("--experiment-dir", type=Path, default=DEFAULT_EXPERIMENT)
    parser.add_argument("--cp-table", type=Path, default=DEFAULT_TABLE)
    parser.add_argument("--allow-drift", action="store_true",
                        help="continue (with a WARNING) when cp/cd drift exceeds 1 %%")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    if args.alm_dir is None and not args.export_run:
        parser.error("one of --alm-dir or --export-run is required")
    if args.export_run:
        code = export_main(args)
        if args.alm_dir is None or code != 0:
            return code

    config_sequence = args.config_sequence or (
        args.sequence if args.sequence in ("H", "S") else "S")
    out = args.out or Path("results") / f"chordwise-U{args.speed:g}-{args.sequence}"
    try:
        table = CpTable.from_csv(args.cp_table)
        taps = read_taps(args.experiment_dir, args.sequence, args.speed)
        state = station_state(args.alm_dir, args.speed, config_sequence,
                              args.revolutions, args.allow_drift)
        results = {}
        for station in STATIONS:
            alpha, cn = state[station]
            results[station] = evaluate_station(table, station, alpha, cn, taps[station])
        deposit = deposited_state(args.alm_dir, args.speed, config_sequence,
                                  args.revolutions, args.allow_drift)
        deposited = {}
        if deposit is not None:
            for station in STATIONS:
                w, used = deposit[station]
                deposited[station] = evaluate_deposited(
                    results[station][1], state[station][1], w, used)
                results[station][0].update(deposited[station][0])
    except BadInput as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except FileNotFoundError as exc:
        print(f"error: missing input: {exc}", file=sys.stderr)
        return 2
    except comparePhaseVI.MissingInput as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except comparePhaseVI.ShortWindow as exc:
        print(f"error: short averaging window: {exc}", file=sys.stderr)
        return 2
    except SystemExit as exc:  # window/drift/TSR gates of compareSectionLoads
        return int(exc.code) if isinstance(exc.code, int) else 2

    out.mkdir(parents=True, exist_ok=True)
    with open(out / "chordwise_comparison.csv", "w", newline="") as handle:
        fields = ["station", "surface", "x_over_c", "cp_exp", "cp_std_exp",
                  "cp_sim_alpha", "cp_sim_cnmatched"]
        if deposited:
            fields += ["dcp_exp", "dcp_sim_deposited", "dcp_sim_uniform"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for station, (_, curves, series) in results.items():
            rows = rows_for_station(station, curves, series)
            if deposited:
                dep_series = deposited[station][1]
                for row in rows:
                    x = float(row["x_over_c"])
                    surf = "upper" if row["surface"] == "upper" else "lower"
                    other = curves["lower" if surf == "upper" else "upper"]
                    row["dcp_exp"] = ""  # filled below from the paired surfaces
                    row["dcp_sim_deposited"] = f"{float(dep_series['deposited'](x)):.6f}"
                    row["dcp_sim_uniform"] = f"{float(dep_series['uniform'](x)):.6f}"
                    exp_u = np.interp(x, curves["upper"][0], curves["upper"][1])
                    exp_l = np.interp(x, curves["lower"][0], curves["lower"][1])
                    row["dcp_exp"] = f"{float(exp_l - exp_u):.6f}"
            writer.writerows(rows)
    metric_rows = [m for m, _, _ in results.values()]
    keys = list(metric_rows[0])
    for m in metric_rows:
        keys += [k for k in m if k not in keys]
    with open(out / "station_metrics.csv", "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        for m in metric_rows:
            writer.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in m.items()})

    lines = [f"Chordwise Cp reconstruction: {args.alm_dir}",
             f"sequence {args.sequence}, {args.speed:g} m/s, table {args.cp_table.name}",
             "RMS = RMS(dCp) at the experimental taps; xcp err = sim - exp; "
             f"flags: beyond-attached (alpha > {ATTACHED_ALPHA_MAX:g} deg), extrapolated (outside converged table)",
             "", f"{'r/R':>5} {'alpha':>6} {'cn_sim':>7} {'cn_exp':>7} {'scale':>6} "
             f"{'method':>10} {'rmsU':>6} {'rmsL':>6} {'cpminErr':>9} {'xcp_sim':>8} {'xcp_exp':>8}  flags"]
    for m in metric_rows:
        for name in METHODS:
            lines.append(
                f"{m['station']:5.2f} {m['alpha_sim']:6.2f} {m['cn_sim']:7.3f} {m['cn_exp']:7.3f} "
                f"{m.get('scale_alpha', float('nan')) if name == 'alpha' else float('nan'):6.3f} "
                f"{name:>10} {m[f'rms_upper_{name}']:6.3f} {m[f'rms_lower_{name}']:6.3f} "
                f"{m[f'cpmin_err_{name}']:9.3f} {m[f'xcp_{name}']:8.3f} {m['xcp_exp']:8.3f}"
                f"  {m['flags'] if name == 'alpha' else ''}")
    if deposited:
        lines += ["", "Deposited strip loads (ASM chordwise output) vs taps; uniform = today's ASM split",
                  f"{'r/R':>5} {'N':>3} {'shapeUsed':>9} {'rmsDcpDep':>9} {'rmsDcpUni':>9} "
                  f"{'xcpDep':>7} {'xcpUni':>7} {'xcpExp':>7}"]
        for m in metric_rows:
            lines.append(
                f"{m['station']:5.2f} {int(m['n_strips']):3d} {m['shape_used_fraction']:9.2f} "
                f"{m['rms_dcp_deposited']:9.3f} {m['rms_dcp_uniform']:9.3f} "
                f"{m['xcp_deposited']:7.3f} {m['xcp_uniform']:7.3f} {m['xcp_exp']:7.3f}")
    (out / "report.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    if not write_figure(out / "chordwise_cp.png", table, results):
        print("note: matplotlib unavailable, figure skipped", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
