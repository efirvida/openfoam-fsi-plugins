"""Tests for validation/tools/element_history.py (fsi-surface-pressure-forces T19)."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parent.parent / "element_history.py"
spec = importlib.util.spec_from_file_location("element_history", TOOL)
eh = importlib.util.module_from_spec(spec)
sys.modules["element_history"] = eh
spec.loader.exec_module(eh)

RPM = 60.0  # one revolution per second


def make_run(root, segments, element=125, blade=1, column="alpha_deg"):
    """segments: {timeName: [(t, value), ...]}"""
    for name, rows in segments.items():
        d = root / "postProcessing" / "actuatorLineElements" / name
        d.mkdir(parents=True)
        lines = [f"time,root_dist,{column}"] + [f"{t},0.5,{v}" for t, v in rows]
        (d / f"turbine.blade{blade}.element{element}.csv").write_text("\n".join(lines) + "\n")
    return root


def test_per_revolution_bins_and_settling(tmp_path):
    # rev 1: 4 rows at 0.25..1.0 (value 6), rev 2: 8.0 constant, rev 3: 8.02
    rows = [(0.25 * i, 6.0) for i in range(1, 5)]
    rows += [(1 + 0.25 * i, 8.0) for i in range(1, 5)]
    rows += [(2 + 0.25 * i, 8.02) for i in range(1, 5)]
    run = make_run(tmp_path / "r", {"0": rows})
    st = eh.inspect(run, 1, 125, "alpha_deg", RPM, 3, 0.1)
    revs = st["per_revolution"]
    assert [r["rev"] for r in revs] == [1, 2, 3]
    assert [r["rows"] for r in revs] == [4, 4, 4]
    assert revs[0]["mean"] == pytest.approx(6.0)
    assert revs[1]["d_mean"] == pytest.approx(2.0)
    assert all(r["complete"] for r in revs)
    assert st["settled"] is True
    assert st["revolutions"] == pytest.approx(3.0)
    assert [v for _, v in st["first"]] == [6.0, 6.0, 6.0]


def test_not_settled_and_partial_last_revolution(tmp_path):
    rows = [(0.5, 6.0), (1.0, 6.0), (1.5, 8.0), (2.0, 8.0), (2.5, 9.0)]
    st = eh.inspect(make_run(tmp_path / "r", {"0": rows}), 1, 125, "alpha_deg", RPM, 1, 0.1)
    assert st["per_revolution"][-1]["complete"] is False
    assert st["settled"] is False  # complete revs 1, 2 differ by 2


def test_segments_joined_in_numeric_order(tmp_path):
    run = make_run(tmp_path / "r", {"9.5": [(10.0, 2.0)], "10.0": [(10.5, 3.0)], "0": [(0.5, 1.0)]})
    series = eh.read_series(run, 1, 125, "alpha_deg")
    assert [t for t, _ in series] == [0.5, 10.0, 10.5]


def test_cli_errors_and_no_writes(tmp_path):
    run = make_run(tmp_path / "r", {"0": [(0.5, 1.0), (1.0, 2.0)]})
    before = sorted(p.name for p in run.rglob("*"))
    ok = subprocess.run([sys.executable, str(TOOL), "--element", "125", "--rpm", "60", str(run)],
                        capture_output=True, text=True)
    assert ok.returncode == 0 and "1.000 rev" in ok.stdout
    assert sorted(p.name for p in run.rglob("*")) == before
    missing = subprocess.run([sys.executable, str(TOOL), "--element", "7", "--rpm", "60", str(run)],
                             capture_output=True, text=True)
    assert missing.returncode == 2 and "element7" in missing.stderr
    nodir = subprocess.run([sys.executable, str(TOOL), "--element", "125", "--rpm", "60", str(tmp_path / "x")],
                           capture_output=True, text=True)
    assert nodir.returncode == 1
    badcol = subprocess.run([sys.executable, str(TOOL), "--element", "125", "--rpm", "60", "--column", "zz", str(run)],
                            capture_output=True, text=True)
    assert badcol.returncode == 3
