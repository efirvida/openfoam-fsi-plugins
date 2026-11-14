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


DEPOSITED_FIELDS = ("n_strips", "shape_used_fraction", "rms_dcp_deposited", "rms_dcp_uniform",
                    "xcp_deposited", "xcp_uniform", "xcp_err_deposited", "xcp_err_uniform")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--alm-dir", type=Path, required=True)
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
