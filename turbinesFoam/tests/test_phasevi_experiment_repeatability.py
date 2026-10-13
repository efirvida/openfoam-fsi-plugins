"""Contracts for the UAE6 experiment-repeatability script (P2.8).

Synthetic frames pin the arithmetic (file-to-file std, pooling, azimuthal
sectors, grouping); the committed CSVs are checked for schema when present.
"""

from __future__ import annotations

import csv
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

TESTS_DIR = Path(__file__).resolve().parent
PACKAGE = TESTS_DIR.parent / "validation" / "phaseVI"
SCRIPT = PACKAGE / "scripts" / "experimentRepeatability.py"
DATA = PACKAGE / "data" / "experiment"


@pytest.fixture(scope="module")
def rep():
    spec = importlib.util.spec_from_file_location("experimentRepeatability", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["experimentRepeatability"] = module
    spec.loader.exec_module(module)
    return module


def _frames(rep, n=7200, power=2.0, amp=0.0, seed=0):
    """Synthetic file: constant channels, power with a once-per-rev ripple."""
    rng = np.random.default_rng(seed)
    azimuth = np.linspace(0.0, 360.0 * 20, n) % 360.0
    frames = {"err": np.full(n, 128, dtype="uint8"), "B3AZI": azimuth}
    for channel in rep.quantity_channels().values():
        frames[channel] = np.full(n, 1.0)
    frames["ROTPOW"] = power + amp * np.sin(np.radians(azimuth)) + 0 * rng.random(n)
    return frames


def test_flagged_frames_are_masked(rep):
    frames = _frames(rep)
    frames["ROTPOW"][:100] = 1e6
    frames["err"][:100] = 0
    assert rep.file_statistics(frames, 36)["power_kw"]["mean"] == pytest.approx(2.0)


def test_azimuthal_spread_matches_sine_amplitude(rep):
    stats = rep.file_statistics(_frames(rep, amp=0.2), 36)["power_kw"]
    # std of a sine of amplitude a is a / sqrt(2)
    assert stats["azimuthal_std"] == pytest.approx(0.2 / math.sqrt(2), rel=0.02)
    assert rep.file_statistics(_frames(rep), 36)["power_kw"]["azimuthal_std"] == pytest.approx(0.0, abs=1e-9)


def test_two_files_give_abs_difference_over_sqrt2(rep):
    a = rep.file_statistics(_frames(rep, power=2.0), 36)
    b = rep.file_statistics(_frames(rep, power=2.2), 36)
    power = rep.group_statistics([a, b])["power_kw"]
    assert power["mean"] == pytest.approx(2.1)
    assert power["std"] == pytest.approx(0.2 / math.sqrt(2))
    assert power["std_frac"] == pytest.approx(0.2 / math.sqrt(2) / 2.1)
    assert power["range_frac"] == pytest.approx(0.2 / 2.1)


def test_single_file_group_is_rejected(rep):
    with pytest.raises(ValueError):
        rep.group_statistics([rep.file_statistics(_frames(rep), 36)])


def test_pooling_weights_by_degrees_of_freedom(rep):
    rows = [
        {"std_frac": 0.01, "n_files": 2},
        {"std_frac": 0.03, "n_files": 4},
    ]
    expected = math.sqrt((1 * 0.01**2 + 3 * 0.03**2) / 4)
    assert rep.pooled_std_frac(rows) == pytest.approx(expected)
    assert math.isnan(rep.pooled_std_frac([{"std_frac": 0.1, "n_files": 1}]))


def test_compute_groups_replicas_and_lists_singletons(rep, tmp_path):
    (tmp_path / "parquet").mkdir()
    stems = {
        "uae6.z07.00.h0700000": 2.0,
        "uae6.z07.00.h0700001": 2.2,
        "uae6.z07.00.h1000000": 3.0,  # no repetition
        "uae6.z07.00.h0700300": 9.0,  # other yaw, alone
        "uae6.z07.00.h07m0000": 2.5,  # M000 is the same 0 deg condition (Table C-7)
        "uae6.z07.00.hsweep": 9.0,  # not a fixed-yaw stem
    }
    for stem, power in stems.items():
        frames = _frames(rep, n=3600, power=power)
        pq.write_table(pa.table(frames), str(tmp_path / "parquet" / f"{stem}.parquet"))
    rows, single, skipped = rep.compute(tmp_path, 36)
    assert {frozenset(r["files"].split(";")) for r in rows} == {
        frozenset({"h0700000", "h0700001", "h07m0000"})
    }
    assert {(s["wind_speed_m_s"], s["yaw_deg"]) for s in single} == {(10, 0), (7, 30)}
    assert skipped == ["uae6.z07.00.hsweep"]
    summary = rep.summarise(rows)
    power = next(s for s in summary if s["quantity"] == "power_kw" and s["wind_speed_m_s"] == 7)
    powers = np.array([2.0, 2.2, 2.5])
    assert power["std_frac_pooled"] == pytest.approx(np.std(powers, ddof=1) / powers.mean())
    assert power["n_dof"] == 2


def test_committed_tables_schema(rep):
    for name, columns in (
        ("experimentRepeatability_groups.csv", rep.GROUP_COLUMNS),
        ("experimentRepeatability_summary.csv", rep.SUMMARY_COLUMNS),
        ("experimentRepeatability_unreplicated.csv", rep.UNREPLICATED_COLUMNS),
    ):
        path = DATA / name
        if not path.exists():
            pytest.skip(f"{name} not generated yet")
        with path.open() as stream:
            assert tuple(next(csv.reader(stream))) == tuple(columns)
