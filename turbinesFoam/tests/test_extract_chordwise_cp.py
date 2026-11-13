# SPDX-License-Identifier: GPL-3.0-or-later
"""Contracts for `extractChordwiseCp.py`, the UAE6 chordwise-Cp extractor.

Everything runs on a tiny synthetic archive written under pytest's `tmp_path`;
the real (gitignored) archive is never required.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

PACKAGE = Path(__file__).resolve().parents[1] / "validation" / "phaseVI"
sys.path.insert(0, str(PACKAGE / "scripts"))

import extractChordwiseCp as cw  # noqa: E402

CHANNELS = [
    ("P0130100", "Pressure #1, 30% span, trailing"),
    ("P043080U", "Pressure #4, 30% span, 80% upper"),
    ("P2130.5U", "Pressure #21, 30% span, 0.5% upper"),
    ("P2230000", "Pressure #22, 30% span, 0% leading"),
    ("P2330.5L", "Pressure #23, 30% span, 0.5% lower"),
    ("P383092L", "Pressure #38, 30% span, 92% lower"),
    ("P0236100", "Pressure #2, 36% span, trailing"),
    ("CN30", "Normal force coefficient at 30% span"),
]


def _archive(tmp_path: Path, qnorm: float = 100.0, err_bad: bool = True) -> Path:
    root = tmp_path / "uae6"
    (root / "parquet").mkdir(parents=True)
    with (root / "channels.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["index", "channel_id", "column_name", "description", "units"])
        for i, (cid, desc) in enumerate(CHANNELS):
            writer.writerow([i, cid, cid, desc, "Pascal"])
    n = 4
    err = np.full(n, 128, dtype="uint8")
    if err_bad:
        err[3] = 7  # flagged frame, must not enter any mean
    cols = {"err": err, "YAW": np.zeros(n), "QNORM30": np.full(n, qnorm)}
    for cid, _ in CHANNELS:
        if cid.startswith("P"):
            cols[cid] = np.array([1.0, 3.0, 5.0, 1e6])
    pq.write_table(pa.table(cols), root / "parquet" / "uae6.z18.00.s0700000.parquet")
    return root


@pytest.mark.parametrize("desc,expected", [
    ("Pressure #8, 30% span, 56% upper", (8, 30, "upper", 0.56)),
    ("Pressure #21, 47% span, 0.5% lower", (21, 47, "lower", 0.005)),
    ("Pressure #1, 30% span, trailing", (1, 30, "trailing", 1.0)),
    ("Pressure #22, 95% span, 0% leading", (22, 95, "leading", 0.0)),
])
def test_parse_description(desc, expected):
    tap = cw.parse_description("PX", desc)
    assert (tap.tap_id, tap.span_pct, tap.surface, tap.x_over_c) == expected


def test_parse_description_rejects_non_pressure():
    assert cw.parse_description("CN30", "Normal force coefficient at 30% span") is None


def test_secondary_stations_are_excluded(tmp_path):
    taps = cw.load_taps(_archive(tmp_path) / "channels.csv")
    assert {t.span_pct for t in taps} == {30}
    assert len(taps) == 6


def test_cp_channels_are_used_as_is_and_err_frames_masked(tmp_path):
    root = _archive(tmp_path)
    rows = cw.extract_point(root, "s0700000", "S", 7.0, cw.load_taps(root / "channels.csv"))
    assert len(rows) == 6
    by_tap = {r["tap_id"]: r for r in rows}
    assert by_tap[4]["cp_mean"] == pytest.approx(3.0)
    assert by_tap[4]["cp_std"] == pytest.approx(np.std([1.0, 3.0, 5.0]))
    assert by_tap[4]["qnorm_pa"] == pytest.approx(100.0)
    assert by_tap[4]["r_over_R"] == 0.30
    assert by_tap[1]["surface"] == "trailing" and by_tap[1]["x_over_c"] == 1.0


def test_pascal_units_divide_by_qnorm(tmp_path):
    root = _archive(tmp_path, qnorm=50.0)
    rows = cw.extract_point(root, "s0700000", "S", 7.0,
                            cw.load_taps(root / "channels.csv"), units="pascal")
    assert {r["tap_id"]: r for r in rows}[4]["cp_mean"] == pytest.approx(3.0 / 50.0)


def test_normal_force_integral_of_a_flat_plate():
    # Cp_upper = -1, Cp_lower = +1 everywhere -> cn = 2
    rows = [{"surface": s, "x_over_c": x, "cp_mean": v}
            for s, v in (("upper", -1.0), ("lower", 1.0)) for x in (0.2, 0.6)]
    rows += [{"surface": "leading", "x_over_c": 0.0, "cp_mean": 0.0},
             {"surface": "trailing", "x_over_c": 1.0, "cp_mean": 0.0}]
    # each surface integrates to 0.1 + 0.4 + 0.2 = 0.7 (corners at 0)
    assert cw.normal_force_integral(rows) == pytest.approx(1.4)


def test_cli_writes_long_table(tmp_path):
    root = _archive(tmp_path)
    out = tmp_path / "out.csv"
    code = cw.main(["--archive", str(root), "--sequences", "S", "--speeds", "7",
                    "--output", str(out)])
    assert code == 0
    with out.open() as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
    assert reader.fieldnames == [
        "file_name", "sequence", "wind_speed_m_s", "r_over_R", "tap_id",
        "surface", "x_over_c", "cp_mean", "cp_std", "qnorm_pa",
    ]
    assert len(rows) == 6 and rows[0]["file_name"] == "s0700000"


def test_cli_missing_archive(tmp_path, capsys):
    code = cw.main(["--archive", str(tmp_path / "nope"), "--output", str(tmp_path / "o.csv")])
    assert code == 2
    assert "archive not found" in capsys.readouterr().err
    assert not (tmp_path / "o.csv").exists()
