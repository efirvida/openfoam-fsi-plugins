# SPDX-License-Identifier: GPL-3.0-or-later
"""reportPhaseVI.py through its public CLI on a small synthetic run tree.

No real run data is used: every fixture is written into a temporary directory
(system temp, removed by pytest) and has the layout of the retained
``phaseVI/runs`` outputs.  Set ``PHASEVI_REPORT_SCRIPT`` to run the same tests
against a modified copy of the script (used for the non-vacuity checks).
"""

import csv
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(os.environ.get("PHASEVI_REPORT_SCRIPT") or
              Path(__file__).resolve().parents[2] / "validation" / "phaseVI" / "scripts" / "reportPhaseVI.py")
NEARTIP = "-var-tip-pitch-dag-sorensen-total-neartip"
STATIONS = ("0.30", "0.47", "0.63", "0.80", "0.95")

# case -> (power sim, power exp [kW], thrust sim, thrust exp [N], cn errors per station [fraction])
CASES = {
    ("S", 5): (1.70, 2.20, 640.0, 680.0, (-0.107, -0.07, -0.108, -0.094, -0.069)),
    ("S", 7): (5.8982, 6.0304, 1158.4, 1149.5, (0.114, -0.016, -0.018, -0.001, 0.078)),
    ("S", 10): (9.5, 10.1, 1465.0, 1663.0, (-0.404, -0.291, -0.098, -0.046, 0.029)),
    ("S", 13): (6.8558, 9.8798, 1538.8, 2015.7, (-0.57, -0.286, -0.30, -0.094, 0.023)),
    ("H", 7): (5.8104, 5.9458, 1141.2, 1132.1, (0.098, -0.025, -0.020, 0.003, 0.054)),
}
ASM_SHIFT = 0.0005  # ASM differs from ALM by this fraction of the experiment


def dirname(seq: str, speed: int) -> str:
    return f"phasevi-{seq}{speed}" + (NEARTIP if speed > 10 else "")


def write_csv(path: Path, header: list, rows: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(header)
        w.writerows(rows)


def write_run(directory: Path, seq: str, speed: int, model: str, shift: float = 0.0, drift: bool = False) -> None:
    ps, pe, ts, te, cn = CASES[(seq, speed)]
    ps += shift * pe
    ts += shift * te
    rows = []
    for q, sim, exp, unit in (("power", ps, pe, "kW"), ("torque", ps * 130.0, pe * 130.0, "Nm"), ("thrust", ts, te, "N")):
        delta = (sim - exp) / exp
        rows.append([model, q, sim, exp, delta, abs(delta), "yes" if abs(delta) <= 0.1 else "no", unit])
    write_csv(directory / "turbine_comparison.csv", ["model", "quantity", "sim", "experiment", "delta_frac", "band_frac", "within_band", "units"], rows)
    span = []
    for st, d in zip(STATIONS, cn):
        d += shift
        span.append([model, st, 1.0 * (1 + d), 1.0, d, 0.08, 0.05, 0.6, 0.0, "yes" if abs(d) <= 0.1 else "no"])
    write_csv(directory / "spanwise_comparison.csv",
              ["model", "r_over_R", "c_ref_n", "cn_exp", "dcn_frac", "c_ref_t", "ct_exp", "dct_frac", "cm_exp_excluded", "within_band"], span)
    (directory / "metrics.json").write_text(json.dumps(
        {"window": {"discard_revolutions": 12, "end_revolutions": 20},
         "models": {model: {"drift": {"flag": drift, "cp": {"variation": 0.02 if drift else 0.002},
                                      "cd": {"variation": 0.01 if drift else 0.001}}}}}))


def write_chordwise(directory: Path, alphas: list, flags: list) -> None:
    rows = []
    for st, a, f in zip(STATIONS, alphas, flags):
        rows.append([st, a, 0.9, 0.9, 0.28, 0.1 + 0.01 * a, 0.12, -0.2, 0.01, f])
    write_csv(directory / "station_metrics.csv",
              ["station", "alpha_sim", "cn_sim", "cn_exp", "xcp_exp", "rms_upper_alpha", "rms_lower_alpha", "cpmin_err_alpha", "xcp_err_alpha", "flags"], rows)
    prof = []
    for st in STATIONS:
        for surface, sign in (("upper", -1.0), ("lower", 0.4)):
            for x in (0.0, 0.1, 0.5, 1.0):
                prof.append([st, surface, x, sign * (1.0 - 0.5 * x), 0.05, sign * (1.0 - 0.45 * x), sign * (1.0 - 0.4 * x)])
    write_csv(directory / "chordwise_comparison.csv", ["station", "surface", "x_over_c", "cp_exp", "cp_std_exp", "cp_sim_alpha", "cp_sim_cnmatched"], prof)


def write_matrix(root: Path, dirname_: str, model: str, shift: float) -> None:
    base = root / dirname_
    for (seq, speed) in CASES:
        write_run(base / dirname(seq, speed), seq, speed, model, shift, drift=(seq, speed) == ("S", 5))
    for seq, speed, alphas, flags in (("S", 7, [8.7, 8.4, 7.3, 6.3, 5.1], [""] * 5),
                                      ("S", 10, [19.7, 16.9, 13.9, 11.7, 9.2], ["beyond-attached:alpha"] * 2 + [""] * 3),
                                      ("H", 7, [8.6, 8.4, 7.3, 6.3, 5.1], [""] * 5)):
        write_chordwise(base / f"chordwise-{seq}{speed}", alphas, flags)
        if model == "asm" and (seq, speed) == ("S", 7):   # the ASM reconstruction of S7 differs slightly from the ALM one
            path = base / f"chordwise-{seq}{speed}" / "station_metrics.csv"
            rows = read_csv(path)
            for r in rows:
                r["rms_upper_alpha"] = str(float(r["rms_upper_alpha"]) + 0.004)
            write_csv(path, list(rows[0]), [list(r.values()) for r in rows])
    write_csv(base / "root-H7" / "root_moment_comparison.csv",
              ["run", "channel", "experiment_nm", "alm_nm", "delta_pct"],
              [["r", "eaerorfb_nm", 1735.9, 1651.6 * (1 + shift), -4.86], ["r", "b1rfb_nm", 1462.4, 1651.6, 12.9]])
    if model == "alm":
        (base / "probe-H7.md").write_text("# Probe vs ALM flow angle\n\n```\n  r/R      exp      ALM    delta  alpha_geom      phi\n"
                                          " 0.34    13.89     8.60    -5.28       12.62    24.55\n 0.51    15.89     8.16    -7.74       11.68    16.41\n```\n")


def write_version_run(directory: Path, p: float, t: float, window=(4, 12)) -> None:
    write_csv(directory / "turbine_comparison.csv", ["model", "quantity", "sim", "experiment", "delta_frac", "band_frac", "within_band", "units"],
              [["alm", "power", 1, 1, p, 0, "yes", "kW"], ["alm", "thrust", 1, 1, t, 0, "yes", "N"]])
    write_csv(directory / "spanwise_comparison.csv", ["model", "r_over_R", "c_ref_n", "cn_exp", "dcn_frac", "c_ref_t", "ct_exp", "dct_frac", "within_band"],
              [["alm", st, 1, 1, 0.1 * i, 0, 0, 0, "yes"] for i, st in enumerate(STATIONS)])
    (directory / "metrics.json").write_text(json.dumps({"window": {"discard_revolutions": window[0], "end_revolutions": window[1]}, "models": {"alm": {"drift": {"flag": False}}}}))


FV_SCHEMES = """\
ddtSchemes
{
    default         backward;
}
gradSchemes
{
    default         Gauss linear;
    grad(U)         cellLimited Gauss linear 1;
}
divSchemes
{
    default         none;
    div(phi,U)      bounded Gauss linearUpwind grad(U);
    div(phi,k)      bounded Gauss upwind;
    div(phi,omega)  bounded Gauss upwind;
}
laplacianSchemes
{
    default         Gauss linear orthogonal;
}
"""

FV_SOLUTION = """\
solvers
{
    p
    {
        solver          GAMG;
        tolerance       1e-7;
        relTol          0.05;
    }
    pFinal
    {
        $p;
        tolerance       1e-8;
        relTol          0;
    }
    "(U|k|omega)"
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-7;
        relTol          0.05;
    }
}
PIMPLE
{
    momentumPredictor          yes;
    nOuterCorrectors           1;
    nCorrectors                2;
    nNonOrthogonalCorrectors   0;
}
relaxationFactors
{
    equations
    {
        U       0.9;
        k       0.7;
        omega   0.7;
    }
}
"""

BLOCK_MESH = """\
vertices
(
    (-50.29 -40.232 -12.953)
    (150.87 -40.232 -12.953)
    (-50.29 40.232 -12.953)
    (150.87 40.232 37.337)
);
"""

AB_SUMMARY = """\
== S U5
variant | model | P | T | cn0.30 | cn0.47 | cn0.63 | cn0.80 | cn0.95 | status / source (errors %, change vs v1.2 in pp)
v1.2 | alm | +26.5 (+0.0) | +15.7 (+0.0) | +17.4 (+0.0) | +16.5 (+0.0) | +13.8 (+0.0) | +18.4 (+0.0) | +16.1 (+0.0) | CONFORMS | S-U5-v12
shen-tip | alm | +33.2 (+6.7) | +22.4 (+6.7) | +9.5 (-7.9) | +16.6 (+0.1) | +14.1 (+0.3) | +22.4 (+4.0) | +51.5 (+35.4) | CONFORMS [not of record] | S-U5-shen-tip
== S U6
variant | model | P | T | cn0.30 | cn0.47 | cn0.63 | cn0.80 | cn0.95 | status / source
v1.2 | alm | +13.5 (+0.0) | +13.2 (+0.0) | +32.5 (+0.0) | +11.6 (+0.0) | +13.6 (+0.0) | +17.2 (+0.0) | +3.2 (+0.0) | CONFORMS | S-U6-v12-w16-24
"""


def make_tree(tmp_path: Path) -> dict:
    runs = tmp_path / "runs"
    write_matrix(runs, "analysis-extension-m20-r20", "alm", 0.0)
    write_matrix(runs, "analysis-extension-m20-r20-asm", "asm", ASM_SHIFT)
    write_version_run(runs / "ab-results-20261022" / "S-U5-v12", 0.265, 0.157, (16, 24))
    write_version_run(runs / "t16t17-20261111" / "S-U5-v13", -0.008, -0.054)
    write_version_run(runs / "t16t17-20261111" / "S-U5-neartip", -0.031, -0.079)
    (runs / "ab-results-20261022" / "summary.txt").write_text(AB_SUMMARY)
    case = runs / "alm-U7-coarse-seqS-var-tip-pitch-dag-sorensen-total-neartip-m20-r20"
    (case / "system").mkdir(parents=True)
    (case / "0").mkdir()
    (case / "constant").mkdir()
    (case / "system" / "controlDict").write_text("deltaT 0.001;\nendTime 16.696948;\nadjustTimeStep off;\n")
    (case / "system" / "fvSchemes").write_text(FV_SCHEMES)
    (case / "system" / "fvSolution").write_text(FV_SOLUTION)
    (case / "system" / "blockMeshDict").write_text(BLOCK_MESH)
    (case / "constant" / "turbulenceProperties").write_text("simulationType RAS;\nRAS\n{\n    RASModel kOmegaSST;\n    turbulence on;\n}\n")
    for field, dims, value, outlet in (("U", "[0 1 -1 0 0 0 0]", "uniform (7 0 0)", "inletOutlet"), ("k", "[0 2 -2 0 0 0 0]", "uniform 0.0018375", "inletOutlet"),
                                       ("omega", "[0 0 -1 0 0 0 0]", "uniform 0.11115868", "inletOutlet"), ("nut", "[0 2 -1 0 0 0 0]", "uniform 0", "inletOutlet"),
                                       ("p", "[0 2 -2 0 0 0 0]", "uniform 0", "fixedValue")):
        inlet = "zeroGradient" if field == "p" else "fixedValue"
        (case / "0" / field).write_text(
            f"dimensions {dims};\ninternalField {value};\nboundaryField\n{{\n    inlet\n    {{\n        type {inlet};\n        value {value};\n    }}\n"
            f"    outlet\n    {{\n        type {outlet};\n        value {value};\n    }}\n"
            + "".join(f"    {n}\n    {{\n        type symmetryPlane;\n    }}\n" for n in ("bottom", "top", "sideMinus", "sidePlus")) + "}\n")
    (case / "system" / "fvOptions").write_text(
        "origin (0 0 12.192);\ntipSpeedRatio 5.407;\nrotorRadius 5.029;\nhubRadius 0.5083;\nnElements 84;\n"
        "profileData\n{\n    S809\n    {\n        Re 1e6;\n        liftReCorrExp 0;\n        GaussianCoeffs\n        {\n"
        "            chordFactor 0.25;\n            dragFactor 1.0;\n            meshFactor 1;\n        }\n    }\n}\n"
        "dynamicStall\n{\n    active off;\n}\ntipCorrection\n{\n    active on;\n    model DagSorensen;\n}\n"
        "tipEffects off;\nrootEffects on;\n"
        "blades\n{\n    blade1\n    {\n        elementData\n        (\n"
        "            (0 0.5 0 0.20 0.5 -4.0)\n            (0 2.5145 0 0.60 0.3 -10.0)\n            (0 5.029 0 0.40 0.3 -2.0)\n        );\n    }\n}\n")
    (case / "run.json").write_text(json.dumps({"wind_speed_m_s": 7.0, "ranks": 84, "mesh": "coarse", "model": "alm", "nacelle": "off"}))
    (runs / "mesh-coarse").mkdir()
    (runs / "mesh-coarse" / "log.checkMesh").write_text("    cells:            6674304\n    hexahedra:     6674304\n"
                                                        "    Max aspect ratio = 9.258135081 OK.\n    Mesh non-orthogonality Max: 0 average: 0\n")
    analysis = tmp_path / "analysis"
    write_csv(analysis / "aerodyn-verification" / "s_curve.csv",
              ["wind_speed_m_s", "rpm", "power_kw", "power_exp_kw", "power_error_pct", "thrust_n", "thrust_exp_n", "thrust_error_pct", "converged"],
              [[5, 71.7, 2.0, 2.2, -9, 600, 680, -11, True], [7, 71.9, 5.9, 6.0, -2, 1170, 1150, 1.7, True], [11, 72.0, 9.5, 9.99, -4.6, 1700, 1736, -2, True],
               [13, 72.1, 7.9, 9.9, -20, 1650, 2016, -18, True]])
    for name, p, t in (("alm-hubfix", -0.1078, -0.0048), ("asm-mf1", -0.1067, -0.0041), ("asm-mf4", -0.0624, -0.0045)):
        write_csv(analysis / "p14" / name / "turbine_comparison.csv", ["model", "quantity", "sim", "experiment", "delta_frac"],
                  [[f"{name}-run", "power", 1, 1, p], [f"{name}-run", "torque", 1, 1, p], [f"{name}-run", "thrust", 1, 1, t]])
    exp = tmp_path / "data" / "experiment" / "uae6-archive"
    for seq, rows in (("S", [(5, 71.68, 7.55, 2.2, 293.1, 681.8), (7, 71.87, 5.407, 6.03, 801.3, 1149.5), (10, 72.1, 3.797, 10.12, 1341.1, 1662.9), (13, 72.09, 2.921, 9.88, 1308.6, 2015.7)]),
                      ("H", [(7, 71.88, 5.408, 5.946, 789.9, 1132.1)])):
        write_csv(exp / f"sequence_{seq}_performance.csv", ["file_name", "sequence", "wind_speed_m_s", "yaw_deg", "rpm", "tsr", "rotpow_kw", "lsstqcor_nm", "eaeroth_n", "rho_kg_m3"],
                  [[f"{seq.lower()}{u}", seq, u, 0.0, rpm, tsr, p, q, t, 1.25] for u, rpm, tsr, p, q, t in rows])
    return {"root": tmp_path, "runs": runs, "analysis": analysis, "exp": exp}


@pytest.fixture()
def tree(tmp_path):
    return make_tree(tmp_path)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """One full CLI run shared by the tests that only read its outputs."""
    t = make_tree(tmp_path_factory.mktemp("report"))
    proc, out = run_cli(t)
    assert proc.returncode == 0, proc.stderr
    return {"tree": t, "out": out, "proc": proc}


def run_cli(tree, *extra, out=None, data_root=None, analysis=True):
    out = out or tree["root"] / "out"
    cmd = [sys.executable, "-I", str(SCRIPT), "--data-root", str(data_root or tree["runs"]), "--out", str(out),
           "--analysis-root", str(tree["analysis"] if analysis else tree["root"] / "none"), "--experiment-root", str(tree["exp"] if analysis else tree["root"] / "none"),
           "--dpi", "40", *extra]
    return subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, "MPLBACKEND": "Agg"}), out


def read_csv(path: Path) -> list:
    with path.open() as handle:
        return list(csv.DictReader(handle))


def test_generates_figures_and_tables(built):
    proc, out = built["proc"], built["out"]
    assert proc.stdout.startswith("wrote ")
    for name in ("fig_performance_vs_speed", "fig_spanwise_cn_S", "fig_spanwise_cn_H",
                 "fig_spanwise_ct_S", "fig_spanwise_cn_S_stall", "fig_spanwise_cn_error_heatmap", "fig_chordwise_S7", "fig_chordwise_H7",
                 "fig_chordwise_rms", "fig_root_flap", "fig_probe_angle", "fig_version_evolution", "fig_ablation_v12"):
        png = out / f"{name}.png"
        assert png.is_file(), name
        assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    # the three integrated-load figures are merged into one (Fig. 2.1): the old error plots are no longer written
    assert not (out / "fig_performance_error.png").exists() and not (out / "fig_performance_error_attached.png").exists()
    for name in ("table_turbine_level", "table_turbine_level_full", "table_totals", "table_totals_full", "table_error_stats", "table_error_stats_full",
                 "table_asm_equivalence", "table_spanwise_cn", "table_validity", "table_chordwise_cases", "table_root_flap",
                 "table_probe", "table_setup", "table_setup_sources", "table_provenance", "table_experiment_conditions", "table_versions_P",
                 "table_versions_summary", "table_bem_context", "table_bem_context_full", "table_stall_full", "table_ablation_v12", "table_experiment_limits"):
        assert (out / f"{name}.md").is_file(), name
        assert (out / f"{name}.csv").is_file(), name
    # the stalled cases are in the appendix table only: the body keeps no second copy of them
    assert not (out / "table_stall.md").exists() and not (out / "table_stall.csv").exists()
    manifest = (out / "manifest.md").read_text()
    assert "## Datasets read" in manifest
    assert "match" in manifest


def test_turbine_table_is_reduced_to_power_and_thrust_with_regime_labels(built):
    out = built["out"]
    table = read_csv(out / "table_turbine_level.csv")
    header = list(table[0])
    assert header == ["seq", "U [m/s]", "regime", "P exp", "P ALM", "dP ALM [%]", "T exp", "T ALM", "dT ALM [%]"]
    rows = {(r["seq"], r["U [m/s]"]): r for r in table}
    s7 = rows[("S", "7")]
    assert float(s7["P exp"]) == pytest.approx(6.0304, abs=1e-3)
    assert float(s7["dP ALM [%]"]) == pytest.approx(100 * (5.8982 - 6.0304) / 6.0304, abs=0.01)
    assert rows[("S", "7")]["regime"] == "attached"
    assert rows[("S", "10")]["regime"] == "transitional"
    assert rows[("S", "13")]["regime"] == "stalled"
    md = (out / "table_turbine_level.md").read_text()
    s5_line = next(line for line in md.splitlines() if line.startswith("| S | 5 |"))
    assert "-22.7*" in s5_line          # S5 power outside the +-10 % band is starred
    s7_line = next(line for line in md.splitlines() if line.startswith("| S | 7 |"))
    assert "-2.2 " in s7_line and "-2.2*" not in s7_line


def test_full_turbine_table_keeps_torque_and_asm(built):
    out = built["out"]
    rows = {(r["seq"], r["U [m/s]"]): r for r in read_csv(out / "table_turbine_level_full.csv")}
    s7 = rows[("S", "7")]
    assert float(s7["dP ALM [%]"]) == pytest.approx(100 * (5.8982 - 6.0304) / 6.0304, abs=0.01)
    assert float(s7["dP ASM [%]"]) == pytest.approx(float(s7["dP ALM [%]"]) + 100 * ASM_SHIFT, abs=0.02)
    assert float(s7["dQ ALM [%]"]) == pytest.approx(float(s7["dP ALM [%]"]), abs=0.01)     # Q = P / Omega: same relative error
    assert [rows[k]["regime"] for k in (("S", "7"), ("S", "10"), ("S", "13"))] == ["attached", "transitional", "stalled"]


def test_totals_full_count_attached_cases_only_and_crosscheck_matches(built):
    proc, out = built["proc"], built["out"]
    totals = {(r["group"], r["quantity"]): r for r in read_csv(out / "table_totals_full.csv")}
    # attached S5, S7, S10, H7: power S7, S10, H7 pass; thrust S5, S7, H7 pass (S10 -11.9 %)
    assert totals[("S+H 5-10", "power")]["ALM within +-10 %"] == "3/4"
    assert totals[("S+H 5-10", "thrust")]["ALM within +-10 %"] == "3/4"
    assert totals[("S 13-25 (stalled)", "power")]["ALM within +-10 %"] == "0/1"
    assert totals[("S 5-10", "c_n r/R 0.30")]["ALM within +-10 %"] == "0/3"
    drift = totals[("all runs", "drift flag raised (per-revolution spread > 1 %)")]
    assert drift["ALM within +-10 %"] == "1/5" and drift["ASM within +-10 %"] == "1/5"   # only the S5 fixture carries the flag
    check = totals[("crosscheck", "summarizeExtension.py ALM (power/torque/thrust/cn)")]
    assert check["ASM within +-10 %"] == "match"
    assert "power 3/4" in check["ALM within +-10 %"]


def test_totals_body_table_is_one_row_per_regime(built):
    rows = {r["group"]: r for r in read_csv(built["out"] / "table_totals.csv")}
    assert list(rows) == ["S+H 5-7 (attached)", "S+H 8-10 (transitional)", "S+H 5-10", "S 13-25 (stalled)"]
    att = rows["S+H 5-7 (attached)"]
    assert att["cases"] == "3" and att["power"] == "2/3" and att["thrust"] == "3/3"       # S5 power -22.7 %
    assert att["c_n r/R 0.30"] == "1/3"
    assert att["drift flag raised"] == "1/3"                                             # S5 carries the flag
    assert float(att["max C_P spread per revolution [%]"]) == pytest.approx(2.0, abs=0.01)
    tra = rows["S+H 8-10 (transitional)"]
    assert tra["power"] == "1/1" and tra["thrust"] == "0/1"
    assert float(tra["max C_P spread per revolution [%]"]) == pytest.approx(0.2, abs=0.01)
    assert rows["S+H 5-10"]["power"] == "3/4"
    assert rows["S 13-25 (stalled)"]["power"] == "0/1"


def test_validity_regimes(built):
    proc, out = built["proc"], built["out"]
    rows = {r["U [m/s]"]: r for r in read_csv(out / "table_validity.csv")}
    assert rows["5"]["regime"] == "attached; partly within criterion: S P, S Q outside"
    assert rows["7"]["regime"] == "attached; within criterion"
    assert rows["10"]["regime"] == "transitional; partly within criterion: S T outside"
    assert rows["13"]["regime"] == "stalled; outside criterion"
    assert rows["10"]["max alpha S [deg]"] == "19.7"


def test_chordwise_validity_filters_flagged_stations(built):
    proc, out = built["proc"], built["out"]
    rows = {r["case"]: r for r in read_csv(out / "table_chordwise_cases.csv")}
    assert rows["S10"]["stations"] == "5"
    assert rows["S10"]["valid stations"] == "3"      # two stations carry beyond-attached:alpha
    assert rows["S7"]["valid stations"] == "5"
    alpha = {r["case"]: r for r in read_csv(out / "table_alpha.csv")}
    assert alpha["S10"]["stations beyond attached (alpha > 14 deg)"] == "2"


def test_chordwise_asm_difference_is_reported(built):
    rows = {(r["selection"], r["statistic"]): r for r in read_csv(built["out"] / "table_chordwise_asm_vs_alm.csv")}
    assert rows[("all stations", "RMS up")]["max abs ASM - ALM difference"] == "0.004"
    assert rows[("all stations", "RMS up")]["cases"] == "3"
    assert rows[("all stations", "RMS lo")]["max abs ASM - ALM difference"] == "0.000"


def test_markdown_tables_escape_pipes(built):
    proc, out = built["proc"], built["out"]
    md = (out / "table_chordwise_cases.md").read_text()
    header = md.splitlines()[0]
    assert "\\|xcp err\\|" in header
    assert header.count(" | ") == len(read_csv(out / "table_chordwise_cases.csv")[0]) - 1


def test_version_evolution_and_ablation(built):
    proc, out = built["proc"], built["out"]
    p = {r["case"]: r for r in read_csv(out / "table_versions_P.csv")}
    s5 = p["S5"]
    assert s5["dP, v1.2 [%]"] == "+26.5*"
    assert s5["dP, v1.3 [%]"] == "-0.8"
    assert s5["dP, v1.4 (rev 4..12) [%]"] == "-3.1"
    assert s5["dP, v1.4 (rev 12..20) [%]"] == "-22.7*"      # production fixture value of S5
    windows = {r["case"]: r for r in read_csv(out / "table_versions_windows.csv")}
    assert windows["S5"]["window v1.2"] == "16..24"
    assert windows["S5"]["window v1.4 (rev 12..20)"] == "12..20"
    ab = read_csv(out / "table_ablation_v12.csv")
    shen = next(r for r in ab if r["variant (v1.2 base)"] == "shen-tip")
    assert shen["case"] == "S5" and shen["dc_n 0.95 [%]"] == "+51.5"
    assert {r["case"] for r in ab} == {"S5"}           # S6 is not an ablation case


def test_error_stats_by_range(built):
    rows = {(r["range (S and H)"], r["model"], r["quantity"]): r for r in read_csv(built["out"] / "table_error_stats_full.csv")}
    p57 = rows[("5-7 m/s (attached)", "ALM", "dP")]            # S5 -22.7 %, S7 -2.19 %, H7 -2.28 %
    assert p57["n"] == "3"
    assert float(p57["mean error [%]"]) == pytest.approx((-22.727 - 2.1944 - 2.2817) / 3, abs=0.06)
    assert float(p57["max abs error [%]"]) == pytest.approx(22.7, abs=0.06)
    assert rows[("13-25 m/s (stalled)", "ALM", "dP")]["n"] == "1"
    assert rows[("8-10 m/s (transitional)", "ALM", "dP")]["n"] == "1"
    assert rows[("5-7 m/s (attached)", "ASM", "dc_n 0.30")]["n"] == "3"
    assert ("5-7 m/s (attached)", "ALM", "dQ") in rows


def test_error_stats_body_table_is_alm_by_regime_without_torque(built):
    table = read_csv(built["out"] / "table_error_stats.csv")
    assert list(table[0]) == ["range (S and H)", "quantity", "n", "mean error [%]", "mean abs error [%]", "max abs error [%]"]
    assert [r["range (S and H)"] for r in table if r["quantity"] == "dP"] == ["5-7 m/s (attached)", "8-10 m/s (transitional)"]   # stalled rows: the full table
    assert any(r["range (S and H)"] == "13-25 m/s (stalled)" for r in read_csv(built["out"] / "table_error_stats_full.csv"))
    assert all(r["quantity"] != "dQ" for r in table)
    p = next(r for r in table if r["range (S and H)"] == "5-7 m/s (attached)" and r["quantity"] == "dP")
    assert p["n"] == "3" and float(p["max abs error [%]"]) == pytest.approx(22.7, abs=0.06)


def test_asm_equivalence_summary_names_the_largest_difference(built):
    rows = {r["quantity"]: r for r in read_csv(built["out"] / "table_asm_equivalence.csv")}
    assert set(rows) == {"power dP", "thrust dT", "c_n (any station)"}
    for r in rows.values():
        assert float(r["largest ASM - ALM difference [pp]"]) == pytest.approx(100 * ASM_SHIFT, abs=0.006)
        assert r["case"] != ""


def test_sequence_spread_compares_s_and_h_at_common_speeds(built):
    rows = read_csv(built["out"] / "table_sequence_spread.csv")
    assert [r["U [m/s]"] for r in rows] == ["7"]            # only 7 m/s exists in both fixture sequences
    assert float(rows[0]["S - H, ROTPOW [%]"]) == pytest.approx(100 * (6.03 - 5.946) / 5.946, abs=0.01)
    assert float(rows[0]["S - H, EAEROTH [%]"]) == pytest.approx(100 * (1149.5 - 1132.1) / 1132.1, abs=0.01)


def test_bem_context_table_joins_by_speed(built):
    rows = {r["U [m/s]"]: r for r in read_csv(built["out"] / "table_bem_context.csv")}
    assert set(rows) == {"5", "7", "13"}                     # the BEM speed 11 is not a matrix point: appendix only
    assert float(rows["7"]["dP BEM [%]"]) == pytest.approx(100 * (5.9 - 6.0) / 6.0, abs=0.01)
    assert float(rows["7"]["dP ALM [%]"]) == pytest.approx(100 * (5.8982 - 6.0304) / 6.0304, abs=0.01)
    assert float(rows["13"]["dP ALM - BEM [pp]"]) == pytest.approx(float(rows["13"]["dP ALM [%]"]) - float(rows["13"]["dP BEM [%]"]), abs=0.02)
    assert float(rows["5"]["dT BEM [%]"]) == pytest.approx(100 * (600 - 680) / 680, abs=0.01)
    assert float(rows["5"]["dT ALM - BEM [pp]"]) == pytest.approx(float(rows["5"]["dT ALM [%]"]) - float(rows["5"]["dT BEM [%]"]), abs=0.02)
    assert not any("ASM" in k for k in rows["5"])
    full = {r["U [m/s]"]: r for r in read_csv(built["out"] / "table_bem_context_full.csv")}
    assert set(full) == {"5", "7", "11", "13"}
    assert full["11"]["dP ALM [%]"] == "" and full["13"]["dP ASM [%]"] != ""


def test_station_table_interpolates_chord(built):
    rows = {r["r/R"]: r for r in read_csv(built["out"] / "table_stations.csv")}
    assert set(rows) == {"0.30", "0.47", "0.63", "0.80", "0.95"}
    # r/R 0.5 is the middle knot: chord 0.60 m; h = D/32 = 0.31431 m
    assert float(rows["0.30"]["chord [m]"]) == pytest.approx(0.20 + (0.30 * 5.029 - 0.5) / (2.5145 - 0.5) * 0.40, abs=1e-3)
    assert float(rows["0.95"]["chord [m]"]) == pytest.approx(0.60 - (0.95 * 5.029 - 2.5145) / (5.029 - 2.5145) * 0.20, abs=1e-3)
    ratio = float(rows["0.30"]["chord [m]"]) / (2 * 5.029 / 32)
    assert float(next(v for k, v in rows["0.30"].items() if k.startswith("chord / cell"))) == pytest.approx(ratio, abs=6e-3)
    for st in rows:                       # eps = 2 h meshFactor (meshFactor 1 in the fixture): the width over the chord is the quantity of interest
        assert float(rows[st]["projection width eps [m]"]) == pytest.approx(2 * 2 * 5.029 / 32, abs=1e-3)
        assert float(rows[st]["eps / c"]) == pytest.approx(2 * 2 * 5.029 / 32 / float(rows[st]["chord [m]"]), abs=6e-3)


def test_projection_width_and_ct_tables(built):
    out = built["out"]
    rows = {r["run (H 7 m/s, rev 4..12)"]: r for r in read_csv(out / "table_projection_width.csv")}
    assert set(rows) == {"ALM, meshFactor 1", "ASM, meshFactor 1", "ASM, meshFactor 4"}   # arms absent from the fixture are skipped
    assert rows["ASM, meshFactor 4"]["eps/h"] == "8.0" and rows["ASM, meshFactor 4"]["dP [%]"] == "-6.24"
    assert (out / "fig_projection_width.png").is_file()
    ct = (out / "table_spanwise_ct.md").read_text()
    s7 = next(line for line in ct.splitlines() if line.startswith("| S7 |"))
    assert s7.count("+0.030 (0.050)") == 5               # absolute difference sim - exp, never a percentage of a near-zero value
    assert "%" not in ct and "*" not in ct


def test_missing_asm_is_reported_not_invented(tree):
    import shutil
    shutil.rmtree(tree["runs"] / "analysis-extension-m20-r20-asm")
    proc, out = run_cli(tree, "--tables-only")
    assert proc.returncode == 0, proc.stderr
    assert "missing dataset data-root/analysis-extension-m20-r20-asm" in proc.stderr
    row = next(r for r in read_csv(out / "table_turbine_level_full.csv") if r["seq"] == "S" and r["U [m/s]"] == "7")
    assert row["P ASM"] == "" and row["dP ASM [%]"] == ""
    assert "- `data-root/analysis-extension-m20-r20-asm`" in (out / "manifest.md").read_text()
    strict, _ = run_cli(tree, "--strict", "--tables-only", out=tree["root"] / "out2")
    assert strict.returncode == 1


def test_missing_analysis_root_skips_bem_and_deposition(tree):
    proc, out = run_cli(tree, analysis=False)
    assert proc.returncode == 0, proc.stderr
    assert (out / "fig_performance_vs_speed.png").is_file()
    assert not (out / "fig_asm_deposition_H7.png").exists()
    assert not (out / "table_experiment_conditions.md").exists()
    assert "analysis-root/aerodyn-verification/s_curve.csv" in (out / "manifest.md").read_text()


def test_data_root_errors(tree):
    proc, _ = run_cli(tree, data_root=tree["root"] / "nope")
    assert proc.returncode == 2
    assert "data root not found" in proc.stderr
    empty = tree["root"] / "empty"
    empty.mkdir()
    proc, _ = run_cli(tree, data_root=empty, out=tree["root"] / "out3")
    assert proc.returncode == 2
    assert "no S/H comparison found" in proc.stderr


def digest(root: Path) -> dict:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}


def test_data_roots_are_read_only(tree):
    before = (digest(tree["runs"]), digest(tree["analysis"]), digest(tree["exp"]))
    proc, _ = run_cli(tree)
    assert proc.returncode == 0, proc.stderr
    assert (digest(tree["runs"]), digest(tree["analysis"]), digest(tree["exp"])) == before


def test_update_section_is_in_place_and_idempotent(tree):
    doc = tree["root"] / "section.md"
    doc.write_text("# Title\n\ntext before\n\n<!-- BEGIN table:table_totals -->\nSTALE\n<!-- END table:table_totals -->\n\ntext after\n")
    proc, out = run_cli(tree, "--tables-only", "--update-section", str(doc))
    assert proc.returncode == 0, proc.stderr
    text = doc.read_text()
    assert "STALE" not in text
    assert text.startswith("# Title\n\ntext before\n\n<!-- BEGIN table:table_totals -->\n| group | cases |")
    assert text.endswith("<!-- END table:table_totals -->\n\ntext after\n")
    first = text
    proc, _ = run_cli(tree, "--tables-only", "--update-section", str(doc), out=out)
    assert doc.read_text() == first


def test_update_section_accepts_several_files_and_dotted_table_names(tree):
    body, appendix = tree["root"] / "body.md", tree["root"] / "appendix.md"
    body.write_text("# Body\n<!-- BEGIN table:table_totals -->\nSTALE\n<!-- END table:table_totals -->\n")
    appendix.write_text("# Appendix\n<!-- BEGIN table:table_versions_cn0.95 -->\nSTALE\n<!-- END table:table_versions_cn0.95 -->\n"
                        "<!-- BEGIN table:table_totals_full -->\nSTALE\n<!-- END table:table_totals_full -->\n")
    proc, out = run_cli(tree, "--tables-only", "--update-section", str(body), "--update-section", str(appendix))
    assert proc.returncode == 0, proc.stderr
    assert "STALE" not in body.read_text() and "STALE" not in appendix.read_text()
    assert "| group | cases | power |" in body.read_text()
    assert "| group | quantity | ALM within +-10 % |" in appendix.read_text()
    assert "| case | dc_n r/R 0.95, v1.2 [%] |" in appendix.read_text()
    first = (body.read_text(), appendix.read_text())
    run_cli(tree, "--tables-only", "--update-section", str(body), "--update-section", str(appendix), out=out)
    assert (body.read_text(), appendix.read_text()) == first


def test_update_section_unknown_table_in_second_file_fails_without_touching_it(tree):
    body, appendix = tree["root"] / "body.md", tree["root"] / "appendix.md"
    body.write_text("<!-- BEGIN table:table_totals -->\nSTALE\n<!-- END table:table_totals -->\n")
    original = "<!-- BEGIN table:table_nope -->\nkeep\n<!-- END table:table_nope -->\n"
    appendix.write_text(original)
    proc, _ = run_cli(tree, "--tables-only", "--update-section", str(body), "--update-section", str(appendix))
    assert proc.returncode == 1
    assert "no table named 'table_nope'" in proc.stderr and "appendix.md" in proc.stderr
    assert appendix.read_text() == original


def test_update_section_unknown_table_fails(tree):
    doc = tree["root"] / "section.md"
    original = "a\n<!-- BEGIN table:table_nope -->\nkeep\n<!-- END table:table_nope -->\n"
    doc.write_text(original)
    proc, _ = run_cli(tree, "--tables-only", "--update-section", str(doc))
    assert proc.returncode == 1
    assert "no table named 'table_nope'" in proc.stderr
    assert doc.read_text() == original


def test_setup_table_derives_numbers_from_the_case(built):
    proc, out = built["proc"], built["out"]
    table = read_csv(out / "table_setup.csv")
    assert list(table[0]) == ["item", "value"]                # sources live in table_setup_sources (appendix)
    rows = {r["item"]: r["value"] for r in table}
    assert rows["time step deltaT [s]"] == "0.001"
    assert rows["steps per revolution"] == "835"
    assert rows["end time [s] / revolutions"] == "16.697 / 20.00"
    assert rows["background mesh cells (coarse, D/32)"] == "6,674,304"
    assert rows["elements per blade"] and rows["tunnel walls and ground"].startswith("not represented")
    assert len(rows) <= 14 and "pressure solver" not in rows and "tip correction" not in rows       # the body table is short; the rest is in the appendix
    sources = {r["item"]: r for r in read_csv(out / "table_setup_sources.csv")}
    assert sources["tip correction"]["value"] == "DagSorensen (on)"
    assert sources["Glauert tip / root factor"]["value"] == "tip off, root on"
    assert sources["time step deltaT [s]"]["source"] == "system/controlDict"
    assert sources["background mesh cells (coarse, D/32)"]["source"] == "mesh-coarse/log.checkMesh"


def test_setup_table_states_domain_boundaries_turbulence_schemes_and_solver_loop(built):
    body = {r["item"]: r["value"] for r in read_csv(built["out"] / "table_setup.csv")}
    assert body["domain extent [D]"] == "x -5.0..15.0, y -4.0..4.0, z about the hub -2.5..2.5"
    assert body["averaging window [revolutions]"] == "12..20 (8 revolutions)"
    rows = {r["item"]: r["value"] for r in read_csv(built["out"] / "table_setup_sources.csv")}
    assert rows["mesh type and quality"] == "hexahedral blockMesh; max aspect ratio 9.26; max non-orthogonality 0"
    assert rows["domain extent [D]"] == "x -5.0..15.0, y -4.0..4.0, z about the hub -2.5..2.5"
    assert rows["boundary conditions U, k, omega, nut"] == "inlet fixedValue; outlet inletOutlet; bottom, top, sideMinus, sidePlus symmetryPlane"
    assert rows["boundary conditions p"] == "inlet zeroGradient; outlet fixedValue; bottom, top, sideMinus, sidePlus symmetryPlane"
    assert rows["tunnel walls and ground"] == "not represented: all lateral boundaries are symmetryPlane"
    assert rows["turbulence model"] == "kOmegaSST (RAS)"
    assert rows["inlet k [m2/s2] / omega [1/s]"] == "0.0018375 / 0.11115868"
    k, omega, u = 0.0018375, 0.11115868, 7.0
    assert float(rows["inlet turbulence intensity [%] (derived)"]) == pytest.approx(100 * ((2 * k / 3) ** 0.5) / u, abs=0.006)
    assert float(rows["inlet turbulence length scale [m] (derived)"]) == pytest.approx((k ** 0.5) / (0.09 ** 0.25 * omega), abs=0.006)
    assert rows["time scheme"] == "backward"
    assert rows["convection U"] == "bounded Gauss linearUpwind grad(U)"
    assert rows["convection k, omega"] == "bounded Gauss upwind"
    assert rows["pressure solver"] == "GAMG, tolerance 1e-7, relTol 0.05 (final pass 1e-8, relTol 0)"
    assert rows["PIMPLE loop"] == "nOuterCorrectors 1, nCorrectors 2, nNonOrthogonalCorrectors 0, momentumPredictor yes"
    assert rows["equation relaxation"] == "U 0.9, k 0.7, omega 0.7"
    assert rows["nacelle"] == "off"
    assert rows["tower model"] == "none"
    assert rows["averaging window [revolutions]"] == "12..20 (8 revolutions)"


def test_setup_table_declares_the_polar_reynolds_treatment(built):
    rows = {r["item"]: r["value"] for r in read_csv(built["out"] / "table_setup_sources.csv")}
    assert rows["polar Reynolds-number rescaling"] == "drag rescaled from the declared Re 1e6; lift Re exponent 0 (lift not rescaled)"
    assert rows["projection width eps"] == "2 cbrt(V) meshFactor with meshFactor 1 (eps = 2 h)"


def test_tables_only_writes_no_figures(tree):
    proc, out = run_cli(tree, "--tables-only")
    assert proc.returncode == 0, proc.stderr
    assert list(out.glob("*.png")) == []
    assert (out / "table_totals.md").is_file() and (out / "manifest.md").is_file()
    assert proc.stdout.startswith("wrote 0 figures")


def test_chordwise_cases_option_limits_figures(tree):
    proc, out = run_cli(tree, "--chordwise-cases", "S7")
    assert proc.returncode == 0, proc.stderr
    assert (out / "fig_chordwise_S7.png").is_file()
    assert not (out / "fig_chordwise_H7.png").exists()
    proc, out = run_cli(tree, "--chordwise-cases", "S6", out=tree["root"] / "out4")
    assert proc.returncode == 0
    assert "data-root/analysis-extension-m20-r20/chordwise-S6" in proc.stderr


def test_regime_labels_are_attached_transitional_stalled_everywhere(built):
    out = built["out"]
    for md in out.glob("*.md"):
        text = md.read_text()
        assert "attached/transition" not in text, md.name
        assert "validated" not in text, md.name
        assert "stall (limitation)" not in text, md.name
    for csv_path in out.glob("*.csv"):
        assert "attached/transition" not in csv_path.read_text(), csv_path.name


def test_manifest_records_figure_titles_and_the_attached_band(built):
    manifest = (built["out"] / "manifest.md").read_text()
    assert "## Figures" in manifest
    line = next(l for l in manifest.splitlines() if l.startswith("- `fig_performance_vs_speed`"))
    assert "green: attached" in line and "amber: transitional" in line and "red: stalled" in line and "+-10 %" in line
    assert "<= 10 m/s" not in manifest and "validated range" not in manifest


def test_manifest_lists_only_files_written_by_this_run(tree):
    out = tree["root"] / "out"
    out.mkdir()
    (out / "fig_performance_error.png").write_bytes(b"stale")
    (out / "table_old.md").write_text("stale")
    proc, _ = run_cli(tree, "--tables-only", out=out)
    assert proc.returncode == 0, proc.stderr
    manifest = (out / "manifest.md").read_text()
    assert "fig_performance_error.png" not in manifest and "table_old.md" not in manifest
    assert "table_totals.md" in manifest
    on_disk = {p.name for p in out.iterdir() if p.suffix in (".png", ".md", ".csv") and p.name != "manifest.md"}
    listed = {l[3:-1] for l in manifest.splitlines() if l.startswith("- `") and l.endswith("`") and "." in l}
    assert {"fig_performance_error.png", "table_old.md"} <= on_disk - listed          # only the stale files are unlisted
    assert on_disk - listed == {"fig_performance_error.png", "table_old.md"}


def test_provenance_table_names_the_source_of_every_generated_table(built):
    out = built["out"]
    rows = {r["table or figure"]: r for r in read_csv(out / "table_provenance.csv")}
    generated = {p.stem for p in out.glob("table_*.csv") if p.stem not in ("table_provenance", "table_spanwise_long", "table_versions_long")}
    assert generated <= set(rows), sorted(generated - set(rows))
    assert "analysis-extension-m20-r20" in rows["table_turbine_level"]["source"]
    assert rows["table_setup"]["file"] == "figures/phasevi/table_setup.csv"
    assert "fig_performance_vs_speed" in rows


def test_totals_table_reports_the_production_window_spread(built):
    table = read_csv(built["out"] / "table_totals.csv")
    assert "max C_P spread per revolution [%]" in table[0]


def test_versions_summary_is_one_small_table(built):
    rows = {r["version"]: r for r in read_csv(built["out"] / "table_versions_summary.csv")}
    assert list(rows) == ["v1.2", "v1.3", "v1.4 (rev 4..12)", "v1.4 (rev 12..20)"]      # the production window is the last row, so each window is stated once
    assert rows["v1.3"]["dP S5 [%]"] == "-0.8" and rows["v1.2"]["dP S5 [%]"] == "+26.5*"
    assert rows["v1.4 (rev 4..12)"]["dP S7 [%]"] == "-"        # the fixture has no S7 version runs
    assert rows["v1.4 (rev 12..20)"]["dP S5 [%]"] == "-22.7*"
