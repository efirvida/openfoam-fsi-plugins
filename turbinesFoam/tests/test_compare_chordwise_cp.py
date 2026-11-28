# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for validation/phaseVI/scripts/compareChordwiseCp.py (synthetic fixtures).

Synthetic airfoil: Cp_upper = -4 c x (1 - x), Cp_lower = +2 c x (1 - x) (shared
LE/TE value 0) with c = alpha^2/50 + 0.2, so cn_int = F c on the 5-node grid and
the table is nonlinear in alpha.
"""
import csv
import sys
from pathlib import Path

import numpy as np
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "validation" / "phaseVI" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import compareChordwiseCp as cc  # noqa: E402
import comparePhaseVI  # noqa: E402

F = 0.9375  # trapezoid of 6 x (1 - x) on XS
XS = [0.0, 0.25, 0.5, 0.75, 1.0]
ALPHAS = [0.0, 5.0, 10.0, 15.0]
NOT_CONVERGED = {10.0}


def c_of(alpha):
    return alpha ** 2 / 50.0 + 0.2


def write_table(path):
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["alpha_deg", "re", "surface", "x_over_c", "cp", "cl", "cd", "cm",
                         "cn_int", "converged"])
        for alpha in ALPHAS:
            ok = alpha not in NOT_CONVERGED
            c = c_of(alpha)
            for surface, k in (("upper", -4.0), ("lower", 2.0)):
                for x in XS:
                    if ok:
                        writer.writerow([alpha, 1000000, surface, x, k * c * x * (1 - x), 0, 0, 0,
                                         F * c, 1])
                    else:
                        writer.writerow([alpha, 1000000, surface, x, "", "", "", "", "", 0])


def write_taps(path, cn_by_station, sequence="S", speed=7):
    """Taps generated from the synthetic airfoil at the c giving cn = cn_by_station."""
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["file_name", "sequence", "wind_speed_m_s", "r_over_R", "tap_id",
                         "surface", "x_over_c", "cp_mean", "cp_std", "qnorm_pa"])
        for station, cn in cn_by_station.items():
            c = cn / F
            tid = 0
            for x in XS:
                for surface, k in (("upper", -4.0), ("lower", 2.0)):
                    if x in (0.0, 1.0):
                        if surface == "lower":
                            continue
                        label = "leading" if x == 0.0 else "trailing"
                    else:
                        label = surface
                    tid += 1
                    writer.writerow(["f", sequence, speed, station, tid, label, x,
                                     k * c * x * (1 - x), 0.01, 100.0])


def write_run(run, alpha_by_station, cn_by_station):
    """Element CSVs whose window mean at each station is the requested alpha / cn (cd = 0)."""
    run = Path(run)
    elem = run / comparePhaseVI.ELEMENT_DIR
    elem.mkdir(parents=True)
    (run / comparePhaseVI.TURBINE_CSV).parent.mkdir(parents=True, exist_ok=True)
    (run / comparePhaseVI.TURBINE_CSV).write_text("time,ct\n0,0\n")
    cut = comparePhaseVI.ROOT_CUTOUT_RADIUS / 5.029
    for i, station in enumerate(cc.STATIONS, start=1):
        root_dist = (station - cut) / (1.0 - cut)
        alpha = alpha_by_station[station]
        cl = cn_by_station[station] / np.cos(np.radians(alpha))  # cn = cl cos(alpha), cd = 0
        with open(elem / f"turbine.blade1.element{i}.csv", "w") as handle:
            handle.write("time,root_dist,alpha_deg,cl,cd,c_ref_n,c_ref_t\n")
            for t in (0.5, 1.0):
                handle.write(f"{t},{root_dist},{alpha},{cl},0,0,0\n")


@pytest.fixture
def table(tmp_path):
    path = tmp_path / "table.csv"
    write_table(path)
    return cc.CpTable.from_csv(path)


def test_alpha_interpolation_skips_non_converged_rows(table):
    # alpha 10 is not converged: interpolate between 5 and 15 only
    _, _, cn, used, extrapolated = table.at_alpha(10.0)
    expected = F * (c_of(5.0) + c_of(15.0)) / 2.0
    assert cn == pytest.approx(expected)
    assert used == 10.0 and not extrapolated
    assert 10.0 not in table.alphas


def test_alpha_outside_converged_range_is_flagged_and_clamped(table):
    _, _, cn, used, extrapolated = table.at_alpha(20.0)
    assert extrapolated and used == 15.0 and cn == pytest.approx(F * c_of(15.0))


def test_scaling_preserves_cn_integral(table):
    up, lo, scale, used, _ = cc.reconstruct_alpha(table, 5.0, 0.9)
    cn, _ = cc.cn_and_xcp(table.x, up, lo)
    assert cn == pytest.approx(0.9)
    assert scale == pytest.approx(0.9 / (F * c_of(5.0)))


def test_cn_matched_inversion(table):
    up, lo, alpha, extrapolated = cc.reconstruct_cnmatched(table, 0.6)
    cn, _ = cc.cn_and_xcp(table.x, up, lo)
    assert cn == pytest.approx(0.6) and not extrapolated
    assert table.at_alpha(alpha)[2] == pytest.approx(0.6)
    # beyond the largest tabulated cn: clamped and flagged
    _, _, alpha_hi, extrapolated = cc.reconstruct_cnmatched(table, 5.0)
    assert extrapolated and alpha_hi == 15.0


def test_centre_of_pressure_of_known_distribution():
    x = np.linspace(0, 1, 2001)
    # dCp = 1 uniform -> x_cp = 0.5; dCp = 2(1-x) -> x_cp = 1/3
    cn, xcp = cc.cn_and_xcp(x, np.zeros_like(x), np.ones_like(x))
    assert cn == pytest.approx(1.0) and xcp == pytest.approx(0.5)
    cn, xcp = cc.cn_and_xcp(x, np.zeros_like(x), 2 * (1 - x))
    assert cn == pytest.approx(1.0) and xcp == pytest.approx(1 / 3, abs=1e-6)


def make_case(tmp_path, monkeypatch, alpha_sim, cn_sim, cn_exp):
    table_path = tmp_path / "table.csv"
    write_table(table_path)
    exp = tmp_path / "exp"
    exp.mkdir()
    write_taps(exp / "chordwise_cp.csv", {s: cn_exp for s in cc.STATIONS})
    run = tmp_path / "run"
    write_run(run, {s: alpha_sim for s in cc.STATIONS}, {s: cn_sim for s in cc.STATIONS})
    monkeypatch.setattr(cc.compareSectionLoads, "converged_window",
                        lambda *a, **k: (0.0, 10.0, {}))
    return table_path, exp, run


def test_cli_end_to_end_perfect_match(tmp_path, monkeypatch, capsys):
    # sim cn == exp cn == table cn at alpha 5 -> both reconstructions reproduce the taps
    cn = F * c_of(5.0)
    table_path, exp, run = make_case(tmp_path, monkeypatch, 5.0, cn, cn)
    out = tmp_path / "out"
    code = cc.main(["--alm-dir", str(run), "--sequence", "S", "--speed", "7",
                    "--experiment-dir", str(exp), "--cp-table", str(table_path),
                    "--out", str(out)])
    assert code == 0
    for name in ("chordwise_comparison.csv", "station_metrics.csv", "report.txt"):
        assert (out / name).is_file()
    rows = list(csv.DictReader(open(out / "station_metrics.csv")))
    assert len(rows) == 5
    for row in rows:
        for method in cc.METHODS:
            assert float(row[f"rms_upper_{method}"]) == pytest.approx(0.0, abs=1e-5)
            assert float(row[f"xcp_err_{method}"]) == pytest.approx(0.0, abs=1e-5)
        assert float(row["scale_alpha"]) == pytest.approx(1.0)
        assert row["flags"] == ""
    comp = list(csv.DictReader(open(out / "chordwise_comparison.csv")))
    assert set(comp[0]) == {"station", "surface", "x_over_c", "cp_exp", "cp_std_exp",
                            "cp_sim_alpha", "cp_sim_cnmatched"}


def test_cli_flags_beyond_attached_range(tmp_path, monkeypatch):
    cn = F * c_of(15.0)
    table_path, exp, run = make_case(tmp_path, monkeypatch, 16.0, cn, cn)
    out = tmp_path / "out"
    assert cc.main(["--alm-dir", str(run), "--experiment-dir", str(exp),
                    "--cp-table", str(table_path), "--out", str(out)]) == 0
    rows = list(csv.DictReader(open(out / "station_metrics.csv")))
    assert all("beyond-attached:alpha_sim" in r["flags"] for r in rows)
    assert all("extrapolated:alpha" in r["flags"] for r in rows)


def test_cn_error_shows_in_alpha_scaling_not_in_pure_table(tmp_path, monkeypatch):
    # sim cn 20 % low: scaled shape errs, cn-matched with the EXPERIMENTAL cn does not
    cn_exp = F * c_of(5.0)
    table_path, exp, run = make_case(tmp_path, monkeypatch, 5.0, 0.8 * cn_exp, cn_exp)
    out = tmp_path / "out"
    assert cc.main(["--alm-dir", str(run), "--experiment-dir", str(exp),
                    "--cp-table", str(table_path), "--out", str(out)]) == 0
    row = list(csv.DictReader(open(out / "station_metrics.csv")))[0]
    assert float(row["rms_upper_alpha"]) > 0.05
    assert float(row["rms_upper_tableexpcn"]) == pytest.approx(0.0, abs=1e-5)


def test_missing_inputs_exit_2(tmp_path, monkeypatch, capsys):
    cn = F * c_of(5.0)
    table_path, exp, run = make_case(tmp_path, monkeypatch, 5.0, cn, cn)
    base = ["--experiment-dir", str(exp), "--cp-table", str(table_path),
            "--out", str(tmp_path / "o")]
    assert cc.main(["--alm-dir", str(tmp_path / "nope")] + base) == 2
    assert "not found" in capsys.readouterr().err
    missing_table = [a if a != str(table_path) else str(tmp_path / "no.csv") for a in base]
    assert cc.main(["--alm-dir", str(run)] + missing_table) == 2
    missing_exp = [a if a != str(exp) else str(tmp_path / "noexp") for a in base]
    assert cc.main(["--alm-dir", str(run)] + missing_exp) == 2
    assert cc.main(["--alm-dir", str(run), "--sequence", "H"] + base) == 2  # no H taps


# ---------------------------------------------------------------------------
# deposited shape (asm-chordwise-pressure T5): the strip loads the ASM applied
# ---------------------------------------------------------------------------
N_STRIPS = 5


def write_deposited(run, w_by_station, used_by_station=None, header_extra=""):
    """Chordwise CSVs (actuatorSurfaceElement shape output) beside the element CSVs."""
    run = Path(run)
    cdir = run / cc.CHORDWISE_DIR
    cdir.mkdir(parents=True)
    cut = comparePhaseVI.ROOT_CUTOUT_RADIUS / 5.029
    for i, station in enumerate(cc.STATIONS, start=1):
        root_dist = (station - cut) / (1.0 - cut)
        w = w_by_station[station]
        used = (used_by_station or {}).get(station, [1, 1])
        with open(cdir / f"turbine.blade1.element{i}.csv", "w") as handle:
            handle.write("time,root_dist,alpha_deg,Re,fn,shape_used,reason,"
                         + ",".join(f"w{k}" for k in range(len(w))) + header_extra + "\n")
            for t, u in zip((0.5, 1.0), used):
                handle.write(f"{t},{root_dist},5,1e6,1,{u},{'ok' if u else 'alphaRange'},"
                             + ",".join(repr(float(v)) for v in w) + "\n")


def shape_weights_exp():
    """Strip fractions of the synthetic airfoil jump 6 x (1 - x) c (the taps' shape)."""
    edges = np.linspace(0, 1, N_STRIPS + 1)
    cum = 3 * edges ** 2 - 2 * edges ** 3
    return np.diff(cum)


def run_cli(tmp_path, monkeypatch, w_by_station, used=None, extra=()):
    cn = F * c_of(5.0)
    table_path, exp, run = make_case(tmp_path, monkeypatch, 5.0, cn, cn)
    if w_by_station is not None:
        write_deposited(run, w_by_station, used)
    out = tmp_path / "out"
    code = cc.main(["--alm-dir", str(run), "--experiment-dir", str(exp),
                    "--cp-table", str(table_path), "--out", str(out), *extra])
    return code, out


def test_deposited_shape_beats_uniform_and_reports_centroid(tmp_path, monkeypatch):
    w = shape_weights_exp()
    code, out = run_cli(tmp_path, monkeypatch, {s: list(w) for s in cc.STATIONS})
    assert code == 0
    rows = list(csv.DictReader(open(out / "station_metrics.csv")))
    mids = (np.arange(N_STRIPS) + 0.5) / N_STRIPS
    for row in rows:
        assert float(row["xcp_deposited"]) == pytest.approx(float(np.dot(w, mids)), abs=1e-5)
        assert float(row["xcp_uniform"]) == pytest.approx(0.5, abs=1e-9)
        assert float(row["rms_dcp_deposited"]) < 0.5 * float(row["rms_dcp_uniform"])
        assert abs(float(row["xcp_err_deposited"])) <= abs(float(row["xcp_err_uniform"])) + 1e-9
        assert float(row["shape_used_fraction"]) == 1.0
        assert int(float(row["n_strips"])) == N_STRIPS
    text = (out / "report.txt").read_text()
    assert "deposited" in text
    comp = list(csv.DictReader(open(out / "chordwise_comparison.csv")))
    assert {"dcp_exp", "dcp_sim_deposited", "dcp_sim_uniform"} <= set(comp[0])


def test_uniform_deposit_equals_uniform_baseline(tmp_path, monkeypatch):
    code, out = run_cli(tmp_path, monkeypatch,
                        {s: [1 / N_STRIPS] * N_STRIPS for s in cc.STATIONS},
                        used={s: [0, 0] for s in cc.STATIONS})
    assert code == 0
    row = list(csv.DictReader(open(out / "station_metrics.csv")))[0]
    assert float(row["rms_dcp_deposited"]) == pytest.approx(float(row["rms_dcp_uniform"]))
    assert float(row["shape_used_fraction"]) == 0.0


def test_shape_used_fraction_is_the_window_fraction(tmp_path, monkeypatch):
    w = list(shape_weights_exp())
    code, out = run_cli(tmp_path, monkeypatch, {s: w for s in cc.STATIONS},
                        used={s: [1, 0] for s in cc.STATIONS})
    assert code == 0
    row = list(csv.DictReader(open(out / "station_metrics.csv")))[0]
    assert float(row["shape_used_fraction"]) == pytest.approx(0.5)


def test_without_chordwise_output_nothing_changes(tmp_path, monkeypatch):
    code, out = run_cli(tmp_path, monkeypatch, None)
    assert code == 0
    row = list(csv.DictReader(open(out / "station_metrics.csv")))[0]
    assert not any("deposited" in k or "uniform" in k for k in row)
    comp = list(csv.DictReader(open(out / "chordwise_comparison.csv")))
    assert set(comp[0]) == {"station", "surface", "x_over_c", "cp_exp", "cp_std_exp",
                            "cp_sim_alpha", "cp_sim_cnmatched"}


def test_malformed_chordwise_output_exit_2(tmp_path, monkeypatch, capsys):
    cn = F * c_of(5.0)
    table_path, exp, run = make_case(tmp_path, monkeypatch, 5.0, cn, cn)
    cdir = run / cc.CHORDWISE_DIR
    cdir.mkdir(parents=True)
    (cdir / "e.csv").write_text("time,root_dist,alpha_deg\n0.5,0.5,5\n")
    code = cc.main(["--alm-dir", str(run), "--experiment-dir", str(exp),
                    "--cp-table", str(table_path), "--out", str(tmp_path / "o")])
    assert code == 2
    assert "w0" in capsys.readouterr().err
