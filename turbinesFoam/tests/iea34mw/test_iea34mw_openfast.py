# SPDX-License-Identifier: GPL-3.0-or-later
"""IEA 3.4-130-RWT numerical references (``validation/iea34mw``): OpenFAST templates and
case writer, output extraction, the published CCBlade row, the rated-point check, the
reference-store importer, the committed BEM reference and the Slurm scripts.

Needs neither OpenFAST nor an external repository (inputs are the copies under ``data/source``).
"""

from __future__ import annotations

import csv
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
PACKAGE = TESTS_DIR.parents[1] / "validation" / "iea34mw"
SCRIPTS = PACKAGE / "scripts"
TEMPLATES = PACKAGE / "data" / "openfast-v5-templates"
ANALYSIS = PACKAGE / "analysis"
ROOT = "IEA-3.4-130-RWT-OLAF_rated"

U, RPM, PITCH, R = 9.812675420388173, 11.558109469927391, 0.0, 64.90852112228899


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ccblade = _load("iea34_test_ccblade_rated_row", SCRIPTS / "ccblade_rated_row.py")
builder = _load("iea34_test_build_openfast_templates", SCRIPTS / "build_openfast_templates.py")
runner = _load("iea34_test_openfast_iea34", SCRIPTS / "openfast_iea34.py")
table_check = _load("iea34_test_rated_table_check", SCRIPTS / "rated_table_check.py")
importer = _load("iea34_test_import_olaf_reference", SCRIPTS / "import_olaf_reference.py")


def _text(suffix: str) -> str:
    return (TEMPLATES / f"{ROOT}{suffix}").read_text()


# --- published CCBlade performance --------------------------------------------------
def test_ccblade_row_at_the_rated_point():
    result = ccblade.tabulate(ccblade.row_at(ccblade.read_table(ccblade.DEFAULT_TABLE), U))
    assert (result["wind_speed_ms"], result["rotor_speed_rpm"], result["pitch_deg"]) == (U, RPM, 0.0)
    assert result["electrical_power_w"] == 3.37e6
    assert result["published"]["cp"] == pytest.approx(0.47157, abs=1e-5)
    assert result["published"]["ct"] == pytest.approx(0.80676, abs=1e-5)
    assert result["tip_speed_ratio"] == pytest.approx(8.00626, abs=1e-5)
    # the published normalisation is recovered from the row itself, power and thrust agree
    assert result["published_effective_radius_m"] == pytest.approx(64.78008, abs=1e-4)
    assert result["published_area_m2"] == pytest.approx(result["published_area_from_thrust_m2"], rel=1e-9)
    onpkg = result["on_package_area"]
    assert onpkg["cp"] == pytest.approx(0.46970, abs=1e-5) and onpkg["ct"] == pytest.approx(0.80357, abs=1e-5)
    assert onpkg["cp"] == pytest.approx(result["published"]["cp"] * (64.78007986843994 / R) ** 2, rel=1e-9)


def test_committed_ccblade_tabulation_is_current():
    committed = json.loads((ANALYSIS / "ccblade-rated.json").read_text())
    fresh = ccblade.tabulate(ccblade.row_at(ccblade.read_table(ccblade.DEFAULT_TABLE), U))
    assert committed == json.loads(json.dumps(fresh))


def test_ccblade_reader_rejects_a_malformed_row(tmp_path):
    path = tmp_path / "t.dat"
    path.write_text("# header\n1 2 3\n")
    with pytest.raises(ValueError, match="expected 12 columns"):
        ccblade.read_table(path)


# --- templates --------------------------------------------------------------------------
def test_templates_have_no_absolute_paths_and_no_other_turbine_names():
    for suffix in (".fst", "_ElastoDyn.dat", "_ElastoDyn_tower.dat", "_InflowFile.dat", "_AeroDyn15.dat", "_OLAF.dat"):
        assert "/scratch" not in _text(suffix), suffix
        assert "IEA-15" not in _text(suffix) and "IEA-22" not in _text(suffix), suffix
        assert "IEA 15 MW" not in _text(suffix) and "IEA 22 MW" not in _text(suffix), suffix


def test_aerodyn_template_lists_the_30_polars_and_the_like_for_like_options():
    text = _text("_AeroDyn15.dat")
    assert builder.get_value(text, "NumAFfiles") == "30"
    assert len(re.findall(r'^"Airfoils/IEA-3\.4-130-RWT_AeroDyn15_Polar_\d\d\.dat"', text, re.M)) == 30
    assert builder.get_value(text, "UA_Mod") == "0" and builder.get_value(text, "DBEMT_Mod") == "0"
    assert builder.get_value(text, "AoA34") == "False" and builder.get_value(text, "AFTabMod") == "1"
    assert builder.get_value(text, "BEM_Mod") == "2"  # documented deviation from the source value 1
    assert builder.get_value(text, "TipLoss") == "True" and builder.get_value(text, "HubLoss") == "True"
    assert builder.get_value(text, "NumTwrNds") == "10"
    assert [builder.get_value(text, k) for k in ("TwrPotent", "TwrShadow", "TwrAero")] == ["1", "1", "True"]
    assert builder.get_value(text, "NBlOuts") == "9"


def test_elastodyn_template_is_the_rigid_iea34_rotor_at_the_rated_point():
    text = _text("_ElastoDyn.dat")
    for dof in ("FlapDOF1", "FlapDOF2", "EdgeDOF", "GenDOF", "DrTrDOF", "YawDOF", "TwFADOF1", "TwFADOF2", "TwSSDOF1", "TwSSDOF2"):
        assert builder.get_value(text, dof) == "False", dof
    assert float(builder.get_value(text, "RotSpeed")) == RPM and float(builder.get_value(text, "BlPitch(1)")) == PITCH
    assert float(builder.get_value(text, "TipRad")) == R and float(builder.get_value(text, "HubRad")) == 2.0
    assert float(builder.get_value(text, "PreCone(1)")) == -3.0
    assert float(builder.get_value(text, "ShftTilt")) == 0.0 and float(builder.get_value(text, "OverHang")) == -5.0
    assert float(builder.get_value(text, "TowerHt")) + float(builder.get_value(text, "Twr2Shft")) == pytest.approx(110.0)
    inflow = _text("_InflowFile.dat")
    assert float(builder.get_value(inflow, "HWindSpeed")) == U and float(builder.get_value(inflow, "RefHt")) == 110.0
    assert float(builder.get_value(inflow, "PLexp")) == 0.0
    fst = _text(".fst")
    assert builder.get_value(fst, "AirDens") == "1.225" and float(builder.get_value(fst, "KinVisc")) == pytest.approx(1.4775510204e-5)
    assert builder.get_value(fst, "CompServo") == "0"


def test_templates_are_up_to_date_with_the_source_copies():
    assert builder.main(["--check"]) == 0


def test_builder_check_fails_on_a_stale_template(tmp_path):
    for path in TEMPLATES.glob(f"{ROOT}*"):
        (tmp_path / path.name).write_text(path.read_text())
    stale = tmp_path / f"{ROOT}_InflowFile.dat"
    stale.write_text(stale.read_text().replace("9.812675420388173", "9.0", 1))
    assert builder.main(["--check", "--out", str(tmp_path)]) == 1


def test_tilted_opt_in_values_are_the_source_values():
    src = (PACKAGE / "data" / "source" / "openfast" / "IEA-3.4-130-RWT_ElastoDyn.dat").read_text()
    for key, value in builder.TILTED_ED.items():
        assert float(builder.get_value(src, key)) == pytest.approx(float(value), rel=1e-12), key


def test_tilt_is_an_explicit_opt_in_with_consistent_hub_geometry(tmp_path):
    case = runner.make_case("bem", U, RPM, PITCH, tilt=True, name="t")
    ed = (runner.write_case(case, tmp_path, stage=False) / f"{ROOT}_ElastoDyn.dat").read_text()
    tilt, overhang = float(builder.get_value(ed, "ShftTilt")), float(builder.get_value(ed, "OverHang"))
    assert tilt == pytest.approx(-4.9996, abs=1e-4)
    hub = float(builder.get_value(ed, "TowerHt")) + float(builder.get_value(ed, "Twr2Shft")) + abs(overhang) * math.sin(math.radians(-tilt))
    assert hub == pytest.approx(110.0, abs=1e-3)
    assert overhang * math.cos(math.radians(-tilt)) == pytest.approx(-5.0, abs=1e-3)


# --- OLAF sizing and case writer ------------------------------------------------------
def test_olaf_sizing_follows_the_guideline_at_the_rated_point():
    size = builder.olaf_sizing(RPM, U)
    period = 60.0 / RPM
    assert size["dt"] == pytest.approx(period / 60.0)  # 6 deg per step
    assert size["near"] == 1223 and size["free"] == 612
    panel = 0.5 * U * size["dt"]  # convection per step at U/2
    assert abs(size["near"] * panel - 4.0 * 2.0 * R) <= 0.5 * panel  # wake length 4 D (rounded to a panel)
    assert size["near"] / 60.0 > 20.0  # > 20 wake revolutions


def test_make_case_bem_and_olaf_time_steps():
    bem = runner.make_case("bem", U, RPM, PITCH)
    assert bem["dt"] == pytest.approx(bem["period_s"] / 72.0) and bem["tmax"] == pytest.approx(4.0 * bem["period_s"])
    olaf = runner.make_case("olaf", U, RPM, PITCH)
    assert olaf["nNWPanels"] == 1223 and olaf["nNWPanelsFree"] == 612
    assert olaf["tmax"] == pytest.approx((1223 + 4 * 60) * olaf["dt"], rel=1e-3)
    assert olaf["wake_revolutions"] == pytest.approx(1223 / 60.0)
    with pytest.raises(ValueError):
        runner.make_case("vortex", U, RPM, PITCH)


def test_write_case_rewrites_the_operating_point_and_options(tmp_path):
    case = runner.make_case("olaf", 8.0, 10.0, 2.5, tower=False, name="w")
    directory = runner.write_case(case, tmp_path, stage=False)
    ed = (directory / f"{ROOT}_ElastoDyn.dat").read_text()
    assert float(builder.get_value(ed, "RotSpeed")) == 10.0 and float(builder.get_value(ed, "BlPitch(2)")) == 2.5
    assert float(builder.get_value((directory / f"{ROOT}_InflowFile.dat").read_text(), "HWindSpeed")) == 8.0
    ad = (directory / f"{ROOT}_AeroDyn15.dat").read_text()
    assert builder.get_value(ad, "Wake_Mod") == "3"
    assert [builder.get_value(ad, k) for k in ("TwrPotent", "TwrShadow", "TwrAero")] == ["0", "0", "False"]
    assert float(builder.get_value((directory / f"{ROOT}.fst").read_text(), "DT")) == pytest.approx(case["dt"], abs=1e-6)
    assert float(builder.get_value((directory / f"{ROOT}_OLAF.dat").read_text(), "DTfvw")) == pytest.approx(case["dt"], abs=1e-6)
    assert json.loads((directory / "case.json").read_text())["tower"] is False


def test_sweep_reads_the_ccblade_table_and_picks_the_nearest_row():
    table = runner.operating_table(runner.DEFAULT_TABLE)
    assert len(table) == 50
    cases = runner.sweep_cases(table, "bem", [9.8, 16.0])
    assert (cases[0]["U"], cases[0]["rpm"], cases[0]["pitch"]) == (U, RPM, 0.0)
    assert cases[1]["pitch"] > 10.0 and cases[1]["rpm"] == pytest.approx(RPM)  # above rated: pitched, rated speed


def test_staging_refuses_a_source_that_is_not_the_recorded_commit(tmp_path):
    base = tmp_path / "openfast"
    (base / "Airfoils").mkdir(parents=True)
    (base / "IEA-3.4-130-RWT_AeroDyn15_blade.dat").write_text("tampered")
    (base / "IEA-3.4-130-RWT_ElastoDyn_blade.dat").write_text("tampered")
    case = tmp_path / "case"
    case.mkdir()
    with pytest.raises(SystemExit, match="sha256 mismatch"):
        runner.stage_inputs(case, tmp_path)


def test_staging_the_committed_copies_copies_blade_polars_and_coordinates(tmp_path):
    runner.stage_inputs(tmp_path, runner.DEFAULT_SOURCE)
    assert (tmp_path / "IEA-3.4-130-RWT_AeroDyn15_blade.dat").is_file()
    assert (tmp_path / f"{ROOT}_ElastoDyn_blade.dat").is_file()
    assert len(list((tmp_path / "Airfoils").glob("IEA-3.4-130-RWT_AeroDyn15_Polar_*.dat"))) == 30
    assert len(list((tmp_path / "Airfoils").glob("IEA-3.4-130-RWT_AF*_Coords.txt"))) == 30


# --- extraction -------------------------------------------------------------------------
def _write_out(case_dir: Path, power_kw=3600.0, thrust_kn=630.0, t_end=21.0, dt=0.07):
    n = 30
    names = ["Time", "RtAeroPwr", "RtAeroFxh", "RtAeroCp", "RtAeroCt", "RtArea"]
    units = ["(s)", "(kW)", "(kN)", "(-)", "(-)", "(m^2)"]
    for node in range(1, n + 1):
        for q, u in (("Alpha", "(deg)"), ("Cn", "(-)"), ("Ct", "(-)")):
            names.append(f"AB1N{node:03d}{q}")
            units.append(u)
    lines = ["Predictions were generated on today", "", "", "", "", "", "\t".join(names), "\t".join(units)]
    t = 0.0
    while t <= t_end + 1e-9:
        row = [t, power_kw, thrust_kn, 0.48, 0.81, 13146.0]
        for node in range(1, n + 1):
            row += [float(node), 0.5 + 0.01 * node, 0.01 * node]
        lines.append("\t".join(f"{v:.7e}" for v in row))
        t += dt
    (case_dir / f"{ROOT}.out").write_text("\n".join(lines) + "\n")


def test_extract_converts_units_and_normalises_with_the_package_radius(tmp_path):
    case = runner.make_case("bem", U, RPM, PITCH, name="e")
    directory = tmp_path / "e"
    directory.mkdir()
    (directory / "case.json").write_text(json.dumps(case))
    _write_out(directory)
    metrics = runner.extract(directory)
    assert metrics["power_w"] == pytest.approx(3.6e6) and metrics["thrust_n"] == pytest.approx(6.3e5)
    q = 0.5 * 1.225 * U ** 2
    area = math.pi * R ** 2
    assert metrics["cp"] == pytest.approx(3.6e6 / (q * U * area))
    assert metrics["ct"] == pytest.approx(6.3e5 / (q * area))
    assert metrics["tip_speed_ratio"] == pytest.approx(8.00626, abs=1e-5)
    assert metrics["converged"] is True
    rows = list(csv.DictReader((directory / "spanwise.csv").open()))
    assert len(rows) == 30
    assert float(rows[0]["r_over_R"]) == pytest.approx(0.03081259541) and float(rows[0]["radius_m"]) == pytest.approx(2.0)
    assert float(rows[-1]["r_over_R"]) == 1.0 and float(rows[-1]["radius_m"]) == pytest.approx(R)
    assert float(rows[29]["Alpha"]) == pytest.approx(30.0) and float(rows[29]["Cn"]) == pytest.approx(0.8)


def test_olaf_short_wake_is_never_converged(tmp_path):
    case = runner.make_case("olaf", U, RPM, PITCH, revs=2, olaf_panels=120, olaf_free=60, name="o")
    directory = tmp_path / "o"
    directory.mkdir()
    (directory / "case.json").write_text(json.dumps(case))
    _write_out(directory, t_end=case["tmax"], dt=case["dt"])
    metrics = runner.extract(directory)
    assert metrics["wake_filled"] is True and metrics["guideline_wake"] is False
    assert metrics["converged"] is False


def test_extract_flags_a_drifting_power(tmp_path):
    case = runner.make_case("bem", U, RPM, PITCH, name="f")
    directory = tmp_path / "f"
    directory.mkdir()
    (directory / "case.json").write_text(json.dumps(case))
    _write_out(directory)
    text = (directory / f"{ROOT}.out").read_text().splitlines()
    head, body = text[:8], [l.split("\t") for l in text[8:]]
    for row in body:
        if float(row[0]) > 21.0 - case["period_s"]:
            row[1] = f"{3900.0:.7e}"
    (directory / f"{ROOT}.out").write_text("\n".join(head + ["\t".join(r) for r in body]) + "\n")
    metrics = runner.extract(directory, revs=1)
    assert metrics["power_change_last_rev_pct"] > 1.0 and metrics["converged"] is False


# --- table plausibility -----------------------------------------------------------------
TABLE = """# Pitch angle vector, 2 entries - x axis (matrix columns) (deg)
0.0   10.0
# TSR vector, 2 entries - y axis (matrix rows) (-)
2.0   4.0
# Wind speed vector - z axis (m/s)
9.8

# Power coefficient

0.1 0.2
0.3 0.4

# Thrust coefficient

1.0 2.0
3.0 4.0

# Torque coefficient

0.01 0.02
0.03 0.04
"""


def test_table_reader_and_bilinear_interpolation(tmp_path):
    path = tmp_path / "t.txt"
    path.write_text(TABLE)
    table = table_check.read_table(path)
    assert table["pitch"] == [0.0, 10.0] and table["tsr"] == [2.0, 4.0]
    assert table["cp"] == [[0.1, 0.2], [0.3, 0.4]] and table["ct"] == [[1.0, 2.0], [3.0, 4.0]]
    assert table_check.bilinear(table["pitch"], table["tsr"], table["cp"], 5.0, 3.0) == pytest.approx(0.25)
    assert table_check.bilinear(table["pitch"], table["tsr"], table["cp"], 99.0, 99.0) == pytest.approx(0.4)  # clamped


def test_rated_table_check_of_the_committed_bem_reference_is_within_the_plausibility_band(capsys):
    assert table_check.main([str(ANALYSIS / "bem-rated-metrics.json")]) == 0
    out = capsys.readouterr().out
    assert "CCBlade row U=9.8127 pitch=0.000" in out and "Cp_Ct_Cq.txt" in out


def test_table_check_exit_status_follows_the_tolerance(tmp_path, capsys):
    table = tmp_path / "t.txt"
    table.write_text(TABLE)
    metrics = tmp_path / "metrics.json"
    base = {"U": U, "rpm": RPM, "pitch": 5.0, "tip_speed_ratio": 3.0, "wake": "bem", "ct": 2.5}
    metrics.write_text(json.dumps({**base, "cp": 0.25}))
    assert table_check.main([str(metrics), "--table", str(table), "--no-ccblade"]) == 0
    metrics.write_text(json.dumps({**base, "cp": 0.40}))
    assert table_check.main([str(metrics), "--table", str(table), "--no-ccblade"]) == 1


# --- committed BEM reference and the store importer ------------------------------------------
def test_committed_bem_reference_is_a_converged_rated_point_run():
    metrics = json.loads((ANALYSIS / "bem-rated-metrics.json").read_text())
    assert metrics["converged"] is True and metrics["wake"] == "bem"
    assert (metrics["U"], metrics["rpm"], metrics["pitch"]) == (U, RPM, PITCH)
    assert metrics["tower"] is True and metrics["tilt"] is False
    assert metrics["cp"] == pytest.approx(0.48242, abs=1e-4) and metrics["ct"] == pytest.approx(0.81207, abs=1e-4)
    assert metrics["cp"] == pytest.approx(metrics["power_w"] / (0.5 * 1.225 * U ** 3 * math.pi * R ** 2))
    published = json.loads((ANALYSIS / "ccblade-rated.json").read_text())["on_package_area"]
    assert abs(metrics["cp"] / published["cp"] - 1.0) < 0.05 and abs(metrics["ct"] / published["ct"] - 1.0) < 0.05


def test_committed_spanwise_store_has_the_bem_block_on_the_geometry_nodes():
    rows = list(csv.reader((ANALYSIS / "spanwise-references.csv").open()))
    assert rows[0] == ["source", "quantity", "r_over_R_or_radius_m", "value", "unit", "note"]
    body = rows[1:]
    assert len(body) == 90 and {r[0] for r in body} == {"openfast-bem"} and {r[1] for r in body} == {"alpha_deg", "cn", "ct"}
    geometry = [float(l.split(",")[0]) for l in (PACKAGE / "data" / "iea34mw_blade.csv").read_text().splitlines() if l and not l.startswith(("#", "r_over_R"))]
    assert [float(r[2]) for r in body if r[1] == "cn"] == pytest.approx(geometry, rel=1e-8)
    note = body[0][5]
    assert "V=9.81268 m/s" in note and "11.5581 rpm" in note and "pitch 0 deg" in note and "tower on" in note and "shaft tilt 0" in note


def _imported_case(tmp_path, wake="bem", converged=True):
    case = runner.make_case(wake, U, RPM, PITCH, name="i", **({"olaf_panels": 1223, "olaf_free": 612} if wake == "olaf" else {}))
    directory = tmp_path / "i"
    directory.mkdir()
    (directory / "case.json").write_text(json.dumps(case))
    (directory / "metrics.json").write_text(json.dumps({
        "U": U, "rpm": RPM, "pitch": PITCH, "tower": True, "tilt": False, "revolutions_averaged": 1.0, "converged": converged}))
    with (directory / "spanwise.csv").open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["node", "r_over_R", "radius_m", "Alpha", "Cn", "Ct"])
        for node in range(1, 31):
            writer.writerow([node, node / 30, node * R / 30, node, 0.5, 0.05])
    return directory


def test_importer_writes_a_block_idempotently_and_keeps_foreign_rows(tmp_path):
    directory = _imported_case(tmp_path)
    store = tmp_path / "store.csv"
    store.write_text("source,quantity,r_over_R_or_radius_m,value,unit,note\nccblade-bem,cn,0.5,0.9,-,\"keep, me\"\n")
    assert importer.main([str(directory), "--source", "openfast-bem", "--store", str(store)]) == 0
    once = store.read_text()
    assert importer.main([str(directory), "--source", "openfast-bem", "--store", str(store)]) == 0
    assert store.read_text() == once
    rows = list(csv.reader(store.open()))
    assert rows[1] == ["ccblade-bem", "cn", "0.5", "0.9", "-", "keep, me"]
    block = [r for r in rows if r[0] == "openfast-bem"]
    assert len(block) == 90 and {r[1] for r in block} == {"alpha_deg", "cn", "ct"}
    assert "V=9.81268 m/s" in block[0][5] and "AeroDyn BEMT" in block[0][5]


def test_importer_refuses_smoke_runs_and_wrong_wake(tmp_path):
    store = tmp_path / "store.csv"
    smoke = _imported_case(tmp_path, wake="olaf", converged=False)
    assert importer.main([str(smoke), "--source", "olaf-fvw", "--store", str(store)]) == importer.EXIT_UNCONVERGED
    assert not store.exists()
    assert importer.main([str(smoke), "--source", "olaf-fvw", "--store", str(store), "--allow-unconverged"]) == 0
    assert "1223 near-wake panels" in store.read_text()
    assert importer.main([str(smoke), "--source", "openfast-bem", "--store", str(store), "--allow-unconverged"]) == importer.EXIT_UNCONVERGED


def test_importer_dry_run_writes_nothing(tmp_path):
    directory = _imported_case(tmp_path)
    store = tmp_path / "store.csv"
    assert importer.main([str(directory), "--source", "openfast-bem", "--store", str(store), "--dry-run"]) == 0
    assert not store.exists()


@pytest.mark.parametrize("script", ["build_openfast_templates.py", "openfast_iea34.py", "rated_table_check.py", "import_olaf_reference.py", "ccblade_rated_row.py", "buildPolars.py"])
def test_help_exits_zero(script):
    result = subprocess.run([sys.executable, "-I", str(SCRIPTS / script), "--help"], capture_output=True, text=True)
    assert result.returncode == 0 and "usage" in result.stdout.lower()


# --- Slurm scripts ----------------------------------------------------------------------------
def _slurm(name: str) -> str:
    return (SCRIPTS / "slurm" / name).read_text()


def test_cfd_slurm_script_uses_96_ranks_only_ntasks_and_the_production_library():
    text = _slurm("v14-20rev.slurm")
    assert "#SBATCH --ntasks=96" in text and "#SBATCH --no-requeue" in text
    assert "--nodes" not in text and "--mem" not in text
    assert "lib-m20-c542af8" in text and "grep -q TrigauxVirtualCamber" in text
    assert 'STEPS="${STEPS:-8510}"' in text  # 20 revolutions of 425.5 steps of 0.0122 s
    assert "numberOfSubdomains ${SLURM_NTASKS:-96}" in text
    assert "-mca pml ucx --mca btl ^openib" in text and "mpirun $mpi_mca -np" in text and "pimpleFoam -parallel" in text


def test_olaf_slurm_script_is_one_task_and_runs_the_package_driver():
    text = _slurm("olaf-dp.slurm")
    directives = [l for l in text.splitlines() if l.startswith("#SBATCH")]
    assert "#SBATCH --ntasks=1" in directives and not any(("--nodes" in l or "--mem" in l) for l in directives)
    assert "openfast_iea34.py setup" in text and "--wake olaf" in text and "openfast_iea34.py run" in text
    assert "openfast-5.0.0-dp/bin/openfast" in text


def _submit(pkg, *args):
    env = {**os.environ, "IEA34_PKG_DIR": str(pkg)}
    return subprocess.run(["sh", str(SCRIPTS / "submit_iea34.sh"), *args], capture_output=True, text=True, cwd="/", env=env)


def test_submit_script_dry_run_prints_balanced_sbatch_lines_and_submits_nothing(tmp_path):
    result = _submit(tmp_path)
    assert result.returncode == 0
    lines = result.stdout.splitlines()
    assert len(lines) == 5 and all(l.startswith("sbatch ") for l in lines)
    cfd = [l for l in lines if "v14-20rev.slurm" in l]
    assert len(cfd) == 4
    parts = [re.search(r"--partition=(\S+)", l).group(1) for l in cfd]
    assert sorted(parts) == ["sequana_cpu", "sequana_cpu", "sequana_cpu_bigmem", "sequana_cpu_bigmem"]
    for line in lines:
        assert "--exclude=sdumont6006,sdumont6009,sdumont6029" in line and "--nodes" not in line and "--mem" not in line
    assert all("--time=24:00:00" in l for l in cfd)
    assert {re.search(r"RUN_DIR=(\S+)", l).group(1) for l in cfd} == {f"runs-v14/20rev-{m}-{s}" for m in ("alm", "asm") for s in ("ring", "point")}
    olaf = [l for l in lines if "olaf-dp.slurm" in l]
    assert len(olaf) == 1 and "--time=04:00:00" in olaf[0] and "OLAF_RUN_DIR=runs/iea34mw-olaf-dp" in olaf[0]
    assert _submit(tmp_path, "bogus").returncode == 2


def test_submit_script_refuses_existing_processor_and_olaf_dirs(tmp_path):
    (tmp_path / "runs-v14" / "20rev-asm-point" / "processor0").mkdir(parents=True)
    (tmp_path / "runs" / "iea34mw-olaf-dp").mkdir(parents=True)
    result = _submit(tmp_path)
    assert result.returncode == 1
    assert "REFUSED runs-v14/20rev-asm-point/processor0 exists" in result.stderr
    assert "REFUSED runs/iea34mw-olaf-dp exists" in result.stderr
    assert result.stderr.count("REFUSED") == 2
    assert len(result.stdout.splitlines()) == 3 and all(l.startswith("sbatch ") for l in result.stdout.splitlines())
