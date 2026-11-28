# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the exported-nodal-force mode of compareChordwiseCp.py (fsi-surface-pressure-forces T5).

Synthetic blade: five element patches (one per Phase VI station), each with
eight faces (four chordwise bins on the upper and four on the lower side),
normals +-z, span along y, chord along x. The exported face force is
F = -Cp q A n (N) with q = 0.5 rho V^2, so the Cp read back from the nodal
forces must be the Cp that generated them.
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

V = 10.0
AREA = 0.1
CP_UPPER = -1.0
CP_LOWER = 0.5
XC = [0.125, 0.375, 0.625, 0.875]
TIMES = (0.001, 0.002)
RADIUS = 5.029


def root_dist(station):
    cut = comparePhaseVI.ROOT_CUTOUT_RADIUS / RADIUS
    return (station - cut) / (1.0 - cut)


def faces(y):
    """(position, normal, chord fraction) of the eight faces of the element at span y."""
    out = []
    for sign in (1.0, -1.0):
        for xc in XC:
            out.append(((-0.5 * xc, y, 0.05 * sign), (0.0, 0.0, sign), xc))
    return out


def face_force(normal, cp, q):
    return tuple(-cp * q * AREA * c for c in normal)


def write_export_run(run, mode, rho=1.0, cp_upper=CP_UPPER, cp_lower=CP_LOWER,
                     moment_columns=True, force_scale=None, node_station=None):
    """A run directory carrying the station CSV, node CSV and element CSVs.

    Node `station` is the node's own span coordinate, as bladeSurfaceSampler writes
    it (not the element centre): by default the element station plus a per-node
    offset inside its Voronoi patch; NODE_STATION(element_station, node) overrides.
    """
    if node_station is None:
        node_station = lambda s, k: s + (-0.3, 0.0, 0.45)[k % 3]  # noqa: E731
    run = Path(run)
    bdir = run / "postProcessing" / "bladeSurface"
    edir = run / "postProcessing" / "actuatorLineElements" / "0"
    bdir.mkdir(parents=True)
    edir.mkdir(parents=True)
    q = 0.5 * rho * V ** 2
    pressure = mode == "pressure"

    station_fields = ["time", "station", "root_dist", "area", "force_x", "force_y",
                      "force_z", "c_ref_n", "c_ref_t", "f_ref_n", "f_ref_t"]
    if pressure and moment_columns:
        station_fields += ["pivot_x", "pivot_y", "pivot_z", "mx", "my", "mz",
                           "cp_used", "cp_reason", "kappa", "kappa_q"]
    node_fields = ["time", "node", "x", "y", "z", "nx", "ny", "nz", "fx", "fy", "fz",
                   "area", "station", "chord_fraction"]
    if pressure:
        node_fields += ["exp_fx", "exp_fy", "exp_fz"]

    with open(bdir / "turbine.blade1.surface.csv", "w", newline="") as sf, \
            open(bdir / "turbine.blade1.surface_nodes.csv", "w", newline="") as nf:
        swriter = csv.writer(sf)
        nwriter = csv.writer(nf)
        swriter.writerow(station_fields)
        nwriter.writerow(node_fields)
        for t in TIMES:
            node = 0
            for e, rr in enumerate(cc.STATIONS):
                y = 1.0 + e
                station = y
                total = np.zeros(3)
                moment = np.zeros(3)
                pivot = np.array([0.0, y, 0.0])
                for pos, n, xc in faces(y):
                    cp = cp_upper if n[2] > 0 else cp_lower
                    f = face_force(n, cp, q)
                    total += f
                    moment += np.cross(np.array(pos) - pivot, f)
                    kin = tuple(c / rho for c in f)  # per unit density (incompressible)
                    row = [t, node, *pos, *n, *(kin if not pressure else (0, 0, 0)),
                           AREA, node_station(station, node), xc]
                    if pressure:
                        row += list(f)
                    nwriter.writerow(row)
                    node += 1
                scale = (force_scale or {}).get(e, 1.0)
                srow = [t, station, root_dist(rr), 8 * AREA, *(total * scale),
                        0, 0, 0, 0]
                if pressure and moment_columns:
                    srow += [*pivot, *moment, 1, "ok", 1.0, 1.0]
                swriter.writerow(srow)
        # element CSVs: relative velocity per time
    for e, rr in enumerate(cc.STATIONS):
        with open(edir / f"turbine.blade1.element{e}.csv", "w") as handle:
            handle.write("time,root_dist,rel_vel_mag,alpha_deg\n")
            for t in TIMES:
                handle.write(f"{t},{root_dist(rr)},{V},5.0\n")
    return run


def write_taps(path, cp_upper=CP_UPPER, cp_lower=CP_LOWER):
    with open(path, "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["file_name", "sequence", "wind_speed_m_s", "r_over_R", "tap_id",
                         "surface", "x_over_c", "cp_mean", "cp_std", "qnorm_pa"])
        for station in cc.STATIONS:
            tid = 0
            for x in XC:  # taps at the bin centres: no tap-grid edge effects
                for surface, cp in (("upper", cp_upper), ("lower", cp_lower)):
                    tid += 1
                    writer.writerow(["f", "S", 7, station, tid, surface, x, cp, 0.01, 100.0])


def nodes_of(run, time=TIMES[0], station=1.0):
    """The node arrays of one element at one time, as the analysis reads them."""
    data = cc.read_export_run(run)
    return data, data.nodes[time][station]


# ---------------------------------------------------------------------------
# Cp from nodal forces
# ---------------------------------------------------------------------------
def test_pressure_export_cp_roundtrip(tmp_path):
    run = write_export_run(tmp_path / "p", "pressure", rho=1.0)
    data, nodes = nodes_of(run)
    q = 0.5 * 1.0 * V ** 2
    x, up, lo = cc.element_cp_profile(nodes, q, rho=1.0, nbins=4)
    assert x == pytest.approx(XC)
    assert up == pytest.approx([CP_UPPER] * 4)
    assert lo == pytest.approx([CP_LOWER] * 4)


def test_pressure_mode_reads_exp_columns_not_fx(tmp_path):
    # the fx..fz columns of a pressure run are zero here: only exp_f* carry the load
    run = write_export_run(tmp_path / "p", "pressure", rho=1.0)
    data, nodes = nodes_of(run)
    assert data.has_export
    assert np.all(nodes["fx"] == 0.0) and np.all(nodes["fz"] == 0.0)
    _, up, _ = cc.element_cp_profile(nodes, 0.5 * V ** 2, rho=1.0, nbins=4)
    assert up == pytest.approx([CP_UPPER] * 4)


def test_uniform_mode_scales_kinematic_force_by_rho(tmp_path):
    run = write_export_run(tmp_path / "u", "uniform", rho=2.0)
    data, nodes = nodes_of(run)
    assert not data.has_export
    q = 0.5 * 2.0 * V ** 2
    _, up, lo = cc.element_cp_profile(nodes, q, rho=2.0, nbins=4)
    assert up == pytest.approx([CP_UPPER] * 4)
    assert lo == pytest.approx([CP_LOWER] * 4)
    # the default rho (1) of a rho=2 run halves the apparent pressure: no silent guess
    _, up1, _ = cc.element_cp_profile(nodes, 0.5 * 2.0 * V ** 2, rho=1.0, nbins=4)
    assert up1 == pytest.approx([CP_UPPER / 2.0] * 4)


def test_suction_side_is_found_from_the_load_sign(tmp_path):
    # flip the load: the net normal force points to -z, so the "upper" (suction)
    # side is the one with normal -z and the Cp values keep their meaning
    run = write_export_run(tmp_path / "f", "pressure", rho=1.0,
                           cp_upper=0.5, cp_lower=-1.0)
    _, nodes = nodes_of(run)
    _, up, lo = cc.element_cp_profile(nodes, 0.5 * V ** 2, rho=1.0, nbins=4)
    assert up == pytest.approx([-1.0] * 4)  # side with n.nE > 0 now the -z side
    assert lo == pytest.approx([0.5] * 4)


def test_empty_bins_are_nan_not_zero():
    n = 3
    nodes = {
        "x": np.array([0.0, 0.1, 0.2]), "y": np.zeros(n), "z": np.array([0.05, 0.05, -0.05]),
        "nx": np.zeros(n), "ny": np.zeros(n), "nz": np.array([1.0, 1.0, -1.0]),
        "area": np.full(n, AREA), "chord_fraction": np.array([0.1, 0.12, 0.1]),
        "fx": np.zeros(n), "fy": np.zeros(n), "fz": np.array([5.0, 5.0, 5.0]),
    }
    x, up, lo = cc.element_cp_profile(nodes, 50.0, rho=1.0, nbins=4)
    assert np.isnan(up[2]) and np.isnan(lo[3])
    assert up[0] == pytest.approx(-1.0)


# ---------------------------------------------------------------------------
# conservation residuals
# ---------------------------------------------------------------------------
def test_conservation_residual_zero_when_exact(tmp_path):
    run = write_export_run(tmp_path / "p", "pressure")
    rows = cc.conservation_rows(cc.read_export_run(run), rho=1.0)
    assert len(rows) == 5 * len(TIMES)
    assert max(r["force_residual"] for r in rows) < 1e-12
    assert max(r["moment_residual"] for r in rows) < 1e-9
    assert all(r["moment_checked"] for r in rows)


def test_conservation_residual_detects_a_force_defect(tmp_path):
    run = write_export_run(tmp_path / "p", "pressure", force_scale={2: 1.05})
    rows = cc.conservation_rows(cc.read_export_run(run), rho=1.0)
    by_station = {}
    for r in rows:
        by_station.setdefault(r["station"], []).append(r["force_residual"])
    # element 2 has an element force 5 % above the nodal sum: |1 - 1/1.05|
    assert max(by_station[3.0]) == pytest.approx(1 - 1 / 1.05, rel=1e-6)
    assert max(by_station[1.0]) < 1e-12


def test_uniform_moment_needs_a_reference_run(tmp_path):
    uni = write_export_run(tmp_path / "u", "uniform", rho=1.0)
    pre = write_export_run(tmp_path / "p", "pressure", rho=1.0)
    rows = cc.conservation_rows(cc.read_export_run(uni), rho=1.0)
    assert not any(r["moment_checked"] for r in rows)
    assert all(np.isnan(r["moment_residual"]) for r in rows)
    ref = cc.read_export_run(pre)
    rows = cc.conservation_rows(cc.read_export_run(uni), rho=1.0, moment_ref=ref)
    assert all(r["moment_checked"] for r in rows)
    # same synthetic loads: the reference moment is met
    assert max(r["moment_residual"] for r in rows) < 1e-9


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def test_cli_compares_export_runs_with_taps(tmp_path, capsys):
    uni = write_export_run(tmp_path / "u", "uniform", rho=1.0)
    pre = write_export_run(tmp_path / "p", "pressure", rho=1.0)
    exp = tmp_path / "exp"
    exp.mkdir()
    write_taps(exp / "chordwise_cp.csv")
    out = tmp_path / "out"
    code = cc.main(["--export-run", f"uniform={uni}", "--export-run", f"pressure={pre}",
                    "--moment-ref", "pressure", "--cp-bins", "4",
                    "--experiment-dir", str(exp), "--out", str(out)])
    assert code == 0
    with open(out / "export_station_metrics.csv") as handle:
        rows = list(csv.DictReader(handle))
    assert {r["run"] for r in rows} == {"uniform", "pressure"}
    assert len(rows) == 10
    for r in rows:
        assert float(r["rms_upper"]) < 1e-9 and float(r["rms_lower"]) < 1e-9
        # constant dCp over the tap span 0.125..0.875
        assert float(r["cn_tapgrid"]) == pytest.approx((CP_LOWER - CP_UPPER) * 0.75, rel=1e-6)
        assert float(r["cn_tapgrid"]) == pytest.approx(float(r["cn_exp"]), rel=1e-6)
    with open(out / "export_conservation.csv") as handle:
        cons = list(csv.DictReader(handle))
    assert {r["run"] for r in cons} == {"uniform", "pressure"}
    assert max(float(r["force_residual"]) for r in cons) < 1e-9
    assert (out / "export_report.txt").is_file()
    assert (out / "export_cp_comparison.csv").is_file()
    assert "pressure" in capsys.readouterr().out


def test_cli_export_errors_exit_2(tmp_path, capsys):
    exp = tmp_path / "exp"
    exp.mkdir()
    write_taps(exp / "chordwise_cp.csv")
    base = ["--experiment-dir", str(exp), "--out", str(tmp_path / "o")]
    assert cc.main(["--export-run", f"a={tmp_path / 'nope'}"] + base) == 2
    assert "not found" in capsys.readouterr().err
    assert cc.main(["--export-run", "no-equals-sign"] + base) == 2
    pre = write_export_run(tmp_path / "p", "pressure")
    assert cc.main(["--export-run", f"a={pre}", "--moment-ref", "zzz"] + base) == 2
    assert cc.main(["--export-run", f"a={pre}", "--sequence", "H"] + base) == 2  # no H taps


def test_cli_still_requires_alm_dir_or_export_run(tmp_path):
    with pytest.raises(SystemExit) as exc:
        cc.main(["--out", str(tmp_path / "o")])
    assert exc.value.code == 2


def test_nodes_join_the_nearest_station_row_ties_to_the_lower(tmp_path):
    # real output: node station is the node span coordinate (job 11745118), the
    # solver patch is the nearest element station, first minimum on a tie
    run = tmp_path / "run"
    write_export_run(run, "pressure", node_station=lambda s, k: s + 0.5 if k % 2 else s - 0.49)
    data = cc.read_export_run(run)
    rows = sorted({s for (t, s) in data.stations if t == TIMES[0]})
    counts = {s: len(data.nodes[TIMES[0]][s]["fx"]) for s in data.nodes[TIMES[0]]}
    n_faces = len(faces(1.0))
    # element e keeps its own -0.49 nodes and receives the +0.5 tie nodes of e (lower wins)
    assert set(counts) <= set(rows)
    assert sum(counts.values()) == n_faces * len(rows)
    assert counts[rows[0]] == n_faces


def test_node_beyond_every_station_row_at_a_time_without_rows_exits_2(tmp_path):
    run = tmp_path / "run"
    write_export_run(run, "pressure")
    sc = run / "postProcessing" / "bladeSurface" / "turbine.blade1.surface.csv"
    lines = sc.read_text().splitlines()
    sc.write_text("\n".join([lines[0]] + [l for l in lines[1:] if not l.startswith(str(TIMES[0]) + ",")]) + "\n")
    with pytest.raises(cc.BadInput, match="no station row"):
        cc.read_export_run(run)


def test_diagnose_export_sides_reports_le_faces_per_class(tmp_path, capsys):
    sys.path.insert(0, str(Path(cc.__file__).resolve().parent))
    import diagnoseExportSides as ds
    run = tmp_path / "run"
    write_export_run(run, "pressure")
    assert ds.main([str(run), "--stations", "0.30", "--xc-max", "0.5"]) == 0
    out = capsys.readouterr().out
    assert "ns>+0.1" in out and "ns<-0.1" in out
    rows = [l.split() for l in out.splitlines() if l.strip().startswith("0.30")]
    cps = {r[1]: float(r[5]) for r in rows}
    assert cps["ns>+0.1"] == pytest.approx(CP_UPPER, abs=1e-9)
    assert cps["ns<-0.1"] == pytest.approx(CP_LOWER, abs=1e-9)
    assert ds.main([str(tmp_path / "missing")]) == 2
