# SPDX-License-Identifier: GPL-3.0-or-later
"""IEA 3.4-130-RWT case package (``validation/iea34mw``): radius decision, committed
geometry and polars, provenance manifest, generator constants, mesh proportions and
the four rendered 20-revolution cases (ALM/ASM x ring/point sampling).

Pure Python, no OpenFOAM and no external repository: the read-only inputs are the
copies committed under ``data/source`` (their sha256 are checked against PROVENANCE.md).
"""

from __future__ import annotations

import hashlib
import importlib.util
import math
import re
import subprocess
import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
PACKAGE = TESTS_DIR.parents[1] / "validation" / "iea34mw"
IEA15_PACKAGE = PACKAGE.parent / "iea15mw"
SOURCE = PACKAGE / "data" / "source"
GEOMETRY = PACKAGE / "data" / "iea34mw_blade.csv"
POLARS = PACKAGE / "data" / "polars"


def _load(module_name: str, path: Path):
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


blade_geometry = _load("iea34mw_test_blade_geometry", PACKAGE / "tools" / "blade_geometry.py")
build_polars = _load("iea34mw_test_build_polars", PACKAGE / "scripts" / "buildPolars.py")
generate_case = _load("iea34mw_test_generate_case", PACKAGE / "tools" / "generate_case.py")
mesh_proportions = _load("iea34mw_test_mesh_proportions", PACKAGE / "tools" / "mesh_proportions.py")

RATED_U = 9.812675420388173
RATED_RPM = 11.558109469927391
R = 64.90852112228899


# --- radius decision -----------------------------------------------------------------
def test_radius_decision_is_the_unprojected_tip_radius():
    assert blade_geometry.ROTOR_RADIUS_PUBLISHED == R
    assert blade_geometry.ROTOR_DIAMETER_PUBLISHED == pytest.approx(2.0 * R)
    assert blade_geometry.HUB_RADIUS == 2.0 and blade_geometry.PRECONE_DEG == 3.0
    assert blade_geometry.TIP_RADIUS_STRUCTURAL == pytest.approx(R)
    # R = HubRad + span (ElastoDyn TipRad), NOT the precone projection.
    assert blade_geometry.ROTOR_RADIUS_PUBLISHED != pytest.approx(R * math.cos(math.radians(3.0)), abs=0.05)
    # the windIO nominal diameter is 2 R to 4.8 mm (recorded, not used)
    assert abs(blade_geometry.ROTOR_DIAMETER_WINDIO - 2.0 * R) < 0.005


def test_radius_matches_the_elastodyn_source_copy():
    text = (SOURCE / "openfast" / "IEA-3.4-130-RWT_ElastoDyn.dat").read_text(encoding="utf-8")
    values = {k: float(re.search(rf"^\s*(\S+)\s+{re.escape(k)}\b", text, re.M).group(1)) for k in ("TipRad", "HubRad", "TowerHt")}
    assert values["TipRad"] == R and values["HubRad"] == 2.0 and values["TowerHt"] == 108.0
    assert re.search(r"^\s*-3\.0\s+PreCone\(1\)", text, re.M)


# --- committed geometry --------------------------------------------------------------
def test_geometry_table_shape_and_radius():
    rows = blade_geometry.read_geometry()
    assert len(rows) == 30
    assert [r["airfoil_id"] for r in rows] == list(range(1, 31))
    assert rows[0]["radius_m"] == pytest.approx(2.0) and rows[0]["span_m"] == 0.0
    assert rows[-1]["radius_m"] == pytest.approx(R) and rows[-1]["r_over_R"] == pytest.approx(1.0)
    assert all(b["radius_m"] > a["radius_m"] for a, b in zip(rows, rows[1:]))
    assert all(r["r_over_R"] == pytest.approx(r["radius_m"] / R, rel=1e-8) for r in rows)


def test_geometry_alm_conventions():
    rows = blade_geometry.read_geometry()
    for row in rows:
        assert row["pitch_deg"] == pytest.approx(-row["twist_deg"], abs=1e-8)
        assert row["axial_distance_m"] == pytest.approx(-row["crv_ac_m"], abs=1e-8)
        assert row["curve_angle_deg"] == pytest.approx(row["crv_ang_deg"], abs=1e-8)
        assert 0.25 - 1e-9 <= row["chord_mount"] <= 0.5 + 1e-9
    assert rows[0]["chord_mount"] == 0.5  # cylinder root
    assert rows[-1]["chord_mount"] == 0.25
    assert rows[-1]["axial_distance_m"] == pytest.approx(2.5)  # 2.5 m prebend
    assert rows[-1]["chord_m"] == pytest.approx(0.2)


def test_element_rows_apply_collective_pitch_with_alm_sign():
    base = blade_geometry.element_rows()
    shifted = blade_geometry.element_rows(collective_pitch_deg=2.0)
    assert len(base) == 30 and all(len(row) == 7 for row in base)
    for a, b in zip(base, shifted):
        assert b[5] == pytest.approx(a[5] - 2.0)
        assert b[:5] == a[:5] and b[6] == a[6]


def test_read_blade_table_rejects_wrong_station_count(tmp_path):
    table = tmp_path / "blade.dat"
    table.write_text("header\n" + "\n".join(f"{i} 0 0 0 1 2 {i + 1}" for i in range(29)) + "\n", encoding="utf-8")
    with pytest.raises(blade_geometry.GeometryError, match="expected 30"):
        blade_geometry.read_blade_table(table)


def test_committed_geometry_is_not_stale_and_matches_windio():
    rows = blade_geometry.build_rows(blade_geometry.read_blade_table(), center_grid=blade_geometry.aerodynamic_center_grid())
    assert blade_geometry.render_csv(rows) == GEOMETRY.read_text(encoding="utf-8")
    chord_diff, twist_diff = blade_geometry.windio_cross_check(rows)
    assert chord_diff < 1e-6 and twist_diff < 1e-6
    assert blade_geometry.main(["--check"]) == 0


def test_tower_and_nacelle_readers_follow_the_windio_yaml():
    tower = blade_geometry.read_tower_table()
    assert len(tower) == 11 and tower[0]["z"] == 0.0 and tower[-1]["z"] == 108.0
    assert tower[0]["diameter"] == pytest.approx(5.99) and tower[-1]["diameter"] == pytest.approx(3.0)
    assert {s["cd"] for s in tower} == {0.5}
    assert blade_geometry.read_tower_overhang() == 5.0
    nacelle = blade_geometry.read_nacelle_drivetrain()
    assert nacelle["overhang"] == 5.0 and nacelle["uptilt"] == pytest.approx(math.radians(4.999629720311564))


# --- polars ----------------------------------------------------------------------------
def test_polars_are_committed_current_and_keep_the_drag_re_treatment():
    assert build_polars.main(["--check"]) == 0
    files = sorted(POLARS.glob("polar_*.dat"))
    assert [f.name for f in files] == [f"polar_{i:02d}.dat" for i in range(30)]
    for path in files:
        text = path.read_text(encoding="utf-8")
        # nominal Re of the source header (6 million), lift rescaling off, drag rescaling left active
        assert re.search(r"^Re 6e\+06;$", text, re.M), path.name
        assert re.search(r"^liftReCorrExp 0;$", text, re.M), path.name
        assert "only the drag half of the Re correction stays" in text, path.name
        assert len(re.findall(r"^    \(", text, re.M)) == 200, path.name


def test_polars_pass_the_source_coefficients_through_unchanged():
    source = build_polars.discover_sources()
    for station in (0, 11, 29):
        parsed = build_polars.parse_airfoilinfo(source[station])
        body = (POLARS / f"polar_{station:02d}.dat").read_text(encoding="utf-8")
        rows = [tuple(float(v) for v in m.groups()) for m in re.finditer(r"^    \((\S+) (\S+) (\S+) (\S+)\)$", body, re.M)]
        assert len(rows) == len(parsed["rows"])
        for got, want in zip(rows, parsed["rows"]):
            assert got == pytest.approx(want, rel=1e-6, abs=1e-7)


def test_polar_builder_rejects_an_incomplete_source(tmp_path):
    (tmp_path / "IEA-3.4-130-RWT_AeroDyn15_Polar_00.dat").write_text("x")
    with pytest.raises(build_polars.AirfoilInfoError, match="expected polars 00..29"):
        build_polars.discover_sources(tmp_path)


# --- provenance manifest ---------------------------------------------------------------
def test_provenance_manifest_matches_the_committed_source_copies():
    text = (PACKAGE / "PROVENANCE.md").read_text(encoding="utf-8")
    entries = dict((m.group(2), m.group(1)) for m in re.finditer(r"^([0-9a-f]{64})  (data/source/\S+)$", text, re.M))
    files = sorted(p for p in SOURCE.rglob("*") if p.is_file())
    assert len(files) == 68 and len(entries) == len(files)
    for path in files:
        rel = path.relative_to(PACKAGE).as_posix()
        assert entries[rel] == hashlib.sha256(path.read_bytes()).hexdigest(), rel
    assert "aacff396f46b35f7104d83be095f859684013405" in text


# --- generator constants ---------------------------------------------------------------
def test_operating_point_is_the_ccblade_rated_row_and_the_design_tsr():
    assert generate_case.RATED_SPEED == RATED_U and generate_case.RATED_RPM == RATED_RPM
    assert generate_case.RATED_PITCH_DEG == 0.0
    tsr = RATED_RPM * 2.0 * math.pi / 60.0 * R / RATED_U
    assert tsr == pytest.approx(8.00626, abs=1e-5)
    row = [l.split() for l in (SOURCE / "performance" / "performance_ccblade.dat").read_text().splitlines() if l and not l.startswith("#")]
    rated = next(r for r in row if abs(float(r[3]) - 3.37e6) < 1.0)  # first row at the rated electrical power
    assert float(rated[0]) == RATED_U and float(rated[1]) == RATED_RPM and float(rated[2]) == 0.0


def test_geometry_constants_of_the_generator():
    assert generate_case.ROTOR_RADIUS == R and generate_case.ROTOR_DIAMETER == pytest.approx(2.0 * R)
    assert generate_case.HUB_HEIGHT == 110.0 and generate_case.PRECONE_DEG == 3.0
    assert generate_case.N_ELEMENTS == 3 * 29  # three elements per AeroDyn segment
    assert generate_case.TOWER_N_ELEMENTS % 10 == 0  # a multiple of the 10 tower segments
    assert generate_case.SURFACE_GEOMETRY.endswith("iea34mw_blade.stl")
    assert generate_case.DEFAULT_SHAFT_TILT == "off"


def test_tower_box_reaches_the_ground_and_mesh_is_r_proportional():
    assert generate_case.SNAPPY_TOWER_Z_MIN < -generate_case.HUB_HEIGHT  # refinement box covers the whole tower
    rendered = {p.name: t for p, t in generate_case.outputs(case_dir=Path("case")).items()}
    assert "snappyHexMeshDict" in rendered
    assert mesh_proportions.main() == 0  # every proportional row equals the IEA-15 value in R units


def test_cell_count_and_time_step_follow_the_generator_rule():
    domain = generate_case.domain_spec(upstream=3.0, downstream=7.0, lateral=3.0)
    assert generate_case.cell_count(domain) < generate_case.cell_count()
    dt = generate_case.delta_t(domain, generate_case.RATED_RPM, 2)
    cell = generate_case.hub_cell_size(domain) / 4.0
    tip_speed = generate_case.RATED_RPM * 2.0 * math.pi / 60.0 * R
    assert dt == pytest.approx(0.95 * cell / tip_speed, rel=5e-3)
    assert 0.0120 < dt < 0.0125


# --- the four rendered cases -----------------------------------------------------------
@pytest.fixture(scope="module")
def cases(tmp_path_factory):
    runs = tmp_path_factory.mktemp("iea34-runs")
    result = subprocess.run(
        ["bash", str(PACKAGE / "scripts" / "render_runs_v14.sh")],
        env={"PATH": "/usr/bin:/bin", "RUNS_DIR": str(runs), "PYTHON": sys.executable},
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    return {p.name: p for p in runs.iterdir() if p.is_dir()}


def test_render_script_produces_the_four_case_directories(cases):
    assert sorted(cases) == ["20rev-alm-point", "20rev-alm-ring", "20rev-asm-point", "20rev-asm-ring"]


@pytest.mark.parametrize("name", ["20rev-alm-point", "20rev-alm-ring", "20rev-asm-point", "20rev-asm-ring"])
def test_every_case_carries_the_production_model_definition(cases, name):
    case = cases[name]
    fv = (case / "system" / "fvOptions").read_text()
    # D&S tip, Glauert root only, F_Cl near-tip correction, no dynamic stall, no augmentation
    assert re.search(r"endEffects\s*\{\s*active on;", fv)
    assert re.search(r"tipEffects off;\s*rootEffects on;", fv)
    assert re.search(r"tipCorrection\s*\{\s*active on;", fv)
    assert "model TrigauxVirtualCamber;" in fv and "sigmaOverC 0.25;" in fv
    assert re.search(r"dynamicStall\s*\{\s*active off;", fv)
    assert re.search(r"rotationalAugmentation\s*\{\s*active off;", fv)
    assert "meshFactor 1;" in fv and "meshFactor 0" not in fv  # default eps rule
    assert "coneAngle -3;" in fv and "rotorRadius 64.908521;" in fv
    assert "freeStreamVelocity (0 9.81267542 0);" in fv and "tipSpeedRatio 8.0062602;" in fv
    assert fv.count("nElements 87;") == 1 and re.search(r"tower\s*\{[^}]*nElements 70;", fv)  # blade1 (inherited by 2, 3) + tower
    assert (case / "system" / "trigaux2024_tableC.csv").is_file()
    control = (case / "system" / "controlDict").read_text()
    assert "deltaT 0.0122;" in control and "libturbinesFoam.so" in control
    end_time = float(re.search(r"^endTime (\S+);", control, re.M).group(1))
    period = 60.0 / RATED_RPM
    assert end_time == pytest.approx(20 * period, rel=1e-6)
    assert float(re.search(r"^writeInterval (\S+);", control, re.M).group(1)) == pytest.approx(period, rel=1e-6)
    decompose = (case / "system" / "decomposeParDict").read_text()
    assert "numberOfSubdomains 96;" in decompose and "method simple;" in decompose and "(4 6 4)" in decompose


@pytest.mark.parametrize("model,element", [("alm", "actuatorLineElement"), ("asm", "actuatorSurfaceElement")])
def test_element_type_follows_the_model(cases, model, element):
    for sampling in ("ring", "point"):
        fv = (cases[f"20rev-{model}-{sampling}"] / "system" / "fvOptions").read_text()
        assert f"elementType {element};" in fv
        assert ("nChordwise 5;" in fv) is (model == "asm")


@pytest.mark.parametrize("model", ["alm", "asm"])
def test_ring_samples_16_points_at_3p3_eps_and_point_samples_at_the_node(cases, model):
    ring = (cases[f"20rev-{model}-ring"] / "system" / "fvOptions").read_text()
    point = (cases[f"20rev-{model}-point"] / "system" / "fvOptions").read_text()
    assert "velocitySampleRadius 3.3;" in ring and "nVelocitySamples 16;" in ring
    assert "velocitySampleRadius" not in point and "nVelocitySamples" not in point  # radius 0: point branch
    # the ring/point pair differs in the sampling keys only
    strip = lambda t: re.sub(r"\n\s*(velocitySampleRadius|nVelocitySamples) [^\n]*", "", t)
    assert strip(ring) == strip(point)


def test_render_script_never_overwrites_an_existing_case(cases, tmp_path):
    runs = next(iter(cases.values())).parent
    result = subprocess.run(
        ["bash", str(PACKAGE / "scripts" / "render_runs_v14.sh")],
        env={"PATH": "/usr/bin:/bin", "RUNS_DIR": str(runs), "PYTHON": sys.executable},
        capture_output=True, text=True,
    )
    assert result.returncode == 0 and result.stderr.count("EXISTS") == 4


def test_generator_check_mode_detects_a_stale_file(tmp_path):
    case = tmp_path / "case"
    assert generate_case.main(["--case-dir", str(case)]) == 0
    assert generate_case.main(["--case-dir", str(case), "--check"]) == 0
    controls = case / "system" / "controlDict"
    controls.write_text(controls.read_text().replace("deltaT", "deltaT  ", 1))
    assert generate_case.main(["--case-dir", str(case), "--check"]) == 1
