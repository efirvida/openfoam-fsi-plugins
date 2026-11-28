# SPDX-License-Identifier: GPL-3.0-or-later
"""IEA 22 MW ASM-mesh blade surface: loft, staging and element agreement.

odd/tasks/fsi-surface-pressure-forces.md T6c (S1, S3). Counterpart of
`test_iea15mw_stl_orientation.py` and `test_blade_stage.py`: the committed
`geometry/stl/iea22mw_blade.stl` must be a closed surface whose sections carry
the element chord, twist (+ collective pitch), pivot (prebend/sweep) the
`fvOptions.ASM-MESH` twin uses, and `tools/stage_blade_stl.py` must stage it to
the case-relative path the twin references. Pure Python (no OpenFOAM).
"""

from __future__ import annotations

import collections
import hashlib
import importlib.util
import json
import math
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

TURBINESFOAM = Path(__file__).resolve().parents[1]
PACKAGE = TURBINESFOAM / "validation" / "iea22mw"
TOOLS = PACKAGE / "tools"
STL = TURBINESFOAM / "geometry" / "stl" / "iea22mw_blade.stl"
METADATA = TURBINESFOAM / "geometry" / "metadata" / "iea22mw_blade.json"
TWIN = PACKAGE / "case" / "system" / "fvOptions.ASM-MESH"


def _load(module_name: str, path: Path):
    """Load by path under a private name: `stage_blade_stl`, `generate_case` and
    `check_stl_orientation` also exist in the IEA-15 and Phase VI packages."""
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


stage_blade_stl = _load("iea22mw_test_stage_blade_stl", TOOLS / "stage_blade_stl.py")
orientation = _load("iea22mw_test_check_stl_orientation", TOOLS / "check_stl_orientation.py")
make_blade_stl = _load("iea22mw_test_make_blade_stl", TOOLS / "make_blade_stl.py")
generate_case = _load("iea22mw_test_generate_case", TOOLS / "generate_case.py")

NUMPY = pytest.importorskip("numpy")


def read_stl(path: Path):
    data = path.read_bytes()
    count = struct.unpack("<I", data[80:84])[0]
    assert len(data) == 84 + 50 * count
    record = NUMPY.frombuffer(
        data[84:], dtype=NUMPY.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), count=count
    )
    return record["v"].reshape(-1, 3, 3).astype(NUMPY.float64)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ------------------------------------------------------------------ staging
def test_defaults_point_at_the_committed_geometry():
    assert stage_blade_stl.DEFAULT_STL.resolve() == STL.resolve()
    assert stage_blade_stl.DEFAULT_METADATA.resolve() == METADATA.resolve()
    assert STL.is_file() and METADATA.is_file()
    assert json.loads(METADATA.read_text())["stl_sha256"] == sha256(STL)


def test_staged_path_is_the_one_the_asm_mesh_twin_references():
    match = re.search(r'surfaceGeometry\s+"([^"]+)"', TWIN.read_text())
    assert match is not None
    assert match.group(1) == stage_blade_stl.STAGED_RELATIVE.as_posix()


def test_stage_copies_the_stl_and_prints_the_digest(tmp_path, capsys):
    assert stage_blade_stl.main(["--run-dir", str(tmp_path)]) == 0
    staged = tmp_path / stage_blade_stl.STAGED_RELATIVE
    assert staged.is_file()
    # T15: staging converts the case-frame source to the fem-shell blade frame f
    # (mirror x, shift by the hub radius); the printed digest is the source's.
    expected = stage_blade_stl._impl.to_blade_root_frame(
        stage_blade_stl._impl.read_triangles(STL), stage_blade_stl._impl.HUB_RADIUS
    )
    np.testing.assert_allclose(stage_blade_stl._impl.read_triangles(staged), expected, atol=1e-4)
    assert capsys.readouterr().out.strip() == sha256(STL)


def test_stage_aborts_on_sha256_mismatch(tmp_path, capsys):
    stl = tmp_path / "blade.stl"
    shutil.copyfile(STL, stl)
    with stl.open("r+b") as stream:
        stream.seek(200)
        stream.write(b"\x01")
    code = stage_blade_stl.main(["--run-dir", str(tmp_path / "run"), "--stl", str(stl)])
    assert code == stage_blade_stl.EXIT_STAGING == 3
    assert "sha256 mismatch" in capsys.readouterr().err
    assert not (tmp_path / "run").exists()


def test_stage_aborts_on_missing_source(tmp_path, capsys):
    code = stage_blade_stl.main(["--run-dir", str(tmp_path), "--stl", str(tmp_path / "nope.stl")])
    assert code == 3
    assert "not found" in capsys.readouterr().err


def test_iea15_helper_is_unchanged_by_loading_the_iea22_one():
    spec_path = TURBINESFOAM / "validation" / "iea15mw" / "tools" / "stage_blade_stl.py"
    text = spec_path.read_text()
    assert 'iea15mw_blade.stl' in text and "iea22" not in text


def test_the_iea15_runner_calls_the_package_stage_helper():
    runner = (TURBINESFOAM / "validation" / "iea15mw" / "scripts" / "run_iea15mw_case.sh").read_text()
    assert 'tools/stage_blade_stl.py --run-dir' in runner
    assert (PACKAGE / "tools" / "stage_blade_stl.py").is_file()


# ------------------------------------------------------------------ surface
def test_surface_is_closed_and_outward_oriented():
    triangles = read_stl(STL)
    metadata = json.loads(METADATA.read_text())
    assert len(triangles) == metadata["n_triangles"] > 50000
    keys = NUMPY.round(triangles.reshape(-1, 3), 4)
    unique, inverse = NUMPY.unique(keys, axis=0, return_inverse=True)
    ids = inverse.reshape(-1, 3)
    edges = collections.Counter()
    for a, b, c in ids:
        assert len({a, b, c}) == 3, "degenerate triangle"
        for p, q in ((a, b), (b, c), (c, a)):
            edges[(min(p, q), max(p, q))] += 1
    assert set(edges.values()) == {2}, collections.Counter(edges.values())
    # Euler characteristic of a sphere-like closed surface: V - E + F = 2.
    assert len(unique) - len(edges) + len(ids) == 2
    volume = sum(NUMPY.dot(v[0], NUMPY.cross(v[1], v[2])) for v in triangles) / 6.0
    assert volume > 0.0


def test_span_extent_is_hub_to_tip_in_the_case_frame():
    triangles = read_stl(STL)
    z = triangles[:, :, 2]
    assert z.min() == pytest.approx(4.2, abs=1e-4)
    assert z.max() == pytest.approx(142.0, abs=1e-3)
    assert json.loads(METADATA.read_text())["span_extent_m"] == [4.2, 142.0]


def test_metadata_collective_pitch_is_the_case_rated_pitch():
    metadata = json.loads(METADATA.read_text())
    assert metadata["inputs"]["collective_pitch_deg"] == generate_case.RATED_PITCH_DEG
    assert metadata["component"] == "iea22mw_blade"


# ------------------------------------------------------------- element match
def test_section_chord_angle_matches_the_element_rows():
    rows = orientation.differences()
    assert len(rows) > 30
    assert max(abs(m - e) for _, m, e in rows) < orientation.TOLERANCE_DEG


def test_outboard_chord_angle_agrees_within_a_tenth_of_a_degree():
    rows = [row for row in orientation.differences() if row[0] >= 100.0]
    assert rows and max(abs(m - e) for _, m, e in rows) < 0.1


def test_a_missing_collective_pitch_would_be_detected():
    rows = orientation.differences()
    shifted = max(abs(m - (e + 4.127462)) for _, m, e in rows)
    assert shifted > 5 * orientation.TOLERANCE_DEG


def test_section_chord_and_pivot_match_the_element_rows():
    report = orientation.chord_and_pivot()
    assert len(report) == 59
    # r < 20 m (circular root, thick flatback) has no measurable chord direction.
    airfoil = [r for r in report if r["radius"] >= orientation.AIRFOIL_RADIUS]
    assert len(airfoil) == 52
    assert max(abs(r["chord"] - r["chord_expected"]) for r in airfoil) < 0.01
    assert max(r["pivot_error"] for r in airfoil) < 0.04


def test_cli_exit_code_follows_tolerance(capsys):
    assert orientation.main([]) == 0
    assert "max |STL chord angle" in capsys.readouterr().out
    assert orientation.main(["--tolerance", "0.0001"]) == 1


# -------------------------------------------------------------- reproducible
def test_committed_surface_is_regenerated_from_the_committed_inputs(tmp_path):
    stl = tmp_path / "blade.stl"
    meta = tmp_path / "blade.json"
    make_blade_stl.build(stl, meta)
    new, old = read_stl(stl), read_stl(STL)
    assert new.shape == old.shape
    assert float(NUMPY.abs(new - old).max()) < 1e-4
    assert json.loads(meta.read_text())["input_sha256"] == json.loads(METADATA.read_text())["input_sha256"]


def test_check_mode_passes_on_the_committed_artefacts():
    result = subprocess.run(
        [sys.executable, str(TOOLS / "make_blade_stl.py"), "--check"],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
