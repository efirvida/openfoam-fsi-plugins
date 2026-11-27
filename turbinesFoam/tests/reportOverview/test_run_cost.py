# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of ``validation/tools/run_cost.py``, the reader of the solver cost of a run (validation report, X0).

The reader turns ``log.pimpleFoam`` (OpenFOAM) and the OpenFAST ``run.log`` into the quantities of the cost table of the
report: steps, simulated time, execution and clock time, ranks, cells, and the cost per revolution.  Every test writes
synthetic logs in a temporary directory; expected values are recomputed here from the numbers written into the logs.
It is a reader: it never computes a calibrated quantity and never modifies a run.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[2] / "validation" / "tools" / "run_cost.py"
sys.path.insert(0, str(TOOL.parent))

import run_cost  # noqa: E402  (path inserted above)


def pimple_log(steps, dt=0.001, nprocs=84, exec_per_step=2.5, clock_per_step=2.6, start=0, header=True):
    lines = []
    if header:
        lines += ["Exec   : pimpleFoam -parallel", f"nProcs : {nprocs}", "Starting time loop", ""]
    for i in range(start + 1, start + steps + 1):
        t = round(i * dt, 6)
        lines += [f"Courant Number mean: 0.0133 max: 0.0222", f"Time = {t:g}", "",
                  "smoothSolver:  Solving for Ux, Initial residual = 1e-05, Final residual = 1e-11, No Iterations 2",
                  f"ExecutionTime = {(i - start) * exec_per_step:.2f} s  ClockTime = {int((i - start) * clock_per_step)} s", ""]
    return "\n".join(lines) + "\n"


def decompose_log(cells_per_proc):
    out = ["Calculating distribution of cells", "Distributing cells to processors", ""]
    for i, n in enumerate(cells_per_proc):
        out += [f"Processor {i}", f"    Number of cells = {n}", "    Number of points = 10", ""]
    return "\n".join(out) + "\n"


def case_dir(tmp_path, name="case", **kwargs):
    d = tmp_path / name
    d.mkdir()
    (d / "log.pimpleFoam").write_text(pimple_log(**kwargs))
    return d


def test_pimple_log_counts_steps_time_and_cost(tmp_path):
    d = case_dir(tmp_path, steps=40, nprocs=96, exec_per_step=2.5, clock_per_step=2.6)
    rec = run_cost.read_pimple_log(d / "log.pimpleFoam")
    assert rec["steps"] == 40
    assert rec["nprocs"] == 96
    assert rec["t_last"] == pytest.approx(0.040)
    assert rec["t_first"] == pytest.approx(0.001)
    assert rec["execution_s"] == pytest.approx(100.0)
    assert rec["clock_s"] == 104
    assert rec["restarts"] == 0


def test_restart_adds_the_segments(tmp_path):
    """The ExecutionTime counter restarts at zero when the run is resumed: the segments are summed."""
    d = tmp_path / "resumed"
    d.mkdir()
    first = pimple_log(steps=10, exec_per_step=3.0, clock_per_step=3.0)
    second = pimple_log(steps=5, exec_per_step=4.0, clock_per_step=4.0, start=10, header=True)
    (d / "log.pimpleFoam").write_text(first + second)
    rec = run_cost.read_pimple_log(d / "log.pimpleFoam")
    assert rec["restarts"] == 1
    assert rec["steps"] == 15
    # second segment: ExecutionTime counts from its own first step, 4 s per step
    assert rec["execution_s"] == pytest.approx(10 * 3.0 + 5 * 4.0)
    assert rec["clock_s"] == 10 * 3 + 5 * 4


def test_cells_are_the_sum_over_the_processors(tmp_path):
    d = case_dir(tmp_path, steps=3)
    (d / "log.decomposePar").write_text(decompose_log([100, 200, 300]))
    assert run_cost.read_decompose_cells(d / "log.decomposePar") == 600
    assert run_cost.read_decompose_cells(d / "missing") is None
    (d / "empty").write_text("nothing here\n")
    assert run_cost.read_decompose_cells(d / "empty") is None


def test_cost_per_revolution_and_per_step_per_mcell(tmp_path):
    d = case_dir(tmp_path, steps=100, nprocs=48, clock_per_step=3.0)
    (d / "log.decomposePar").write_text(decompose_log([50_000] * 48))
    rec = run_cost.run_record(d)
    assert rec["cells"] == 2_400_000
    cost = run_cost.cost(rec, revs=2.0)
    assert cost["clock_h"] == pytest.approx(300 / 3600)
    assert cost["core_h"] == pytest.approx(300 * 48 / 3600)
    assert cost["core_h_per_rev"] == pytest.approx(300 * 48 / 3600 / 2.0)
    assert cost["s_per_step_per_mcell"] == pytest.approx(3.0 / 2.4)


def test_cost_without_cells_has_no_per_cell_figure(tmp_path):
    d = case_dir(tmp_path, steps=10)
    rec = run_cost.run_record(d)
    assert rec["cells"] is None
    assert run_cost.cost(rec, revs=1.0)["s_per_step_per_mcell"] is None


def test_run_record_of_a_missing_log_is_none(tmp_path):
    (tmp_path / "empty").mkdir()
    assert run_cost.run_record(tmp_path / "empty") is None
    assert run_cost.run_record(tmp_path / "nowhere") is None


@pytest.mark.parametrize("unit,factor", [("seconds", 1.0), ("minutes", 60.0), ("hours", 3600.0), ("days", 86400.0)])
def test_openfast_log_units(tmp_path, unit, factor):
    log = tmp_path / "run.log"
    log.write_text(f"  Total Real Time:       2.5 {unit}\n  Total CPU Time:        2.0 {unit}\n"
                   f"  Simulation CPU Time:   1.9 {unit}\n  Simulated Time:        0.5 {unit}\n")
    rec = run_cost.read_openfast_log(log)
    assert rec["real_s"] == pytest.approx(2.5 * factor)
    assert rec["cpu_s"] == pytest.approx(2.0 * factor)
    assert rec["simulated_s"] == pytest.approx(0.5 * factor)


def test_openfast_log_scientific_notation_and_missing(tmp_path):
    log = tmp_path / "run.log"
    log.write_text("  Total Real Time:       5.4058 hours\n  Total CPU Time:        5.382 hours\n"
                   "  Simulated Time:        3.33333E-02 hours\n")
    assert run_cost.read_openfast_log(log)["simulated_s"] == pytest.approx(3.33333e-2 * 3600)
    log.write_text("OpenFAST aborted\n")
    assert run_cost.read_openfast_log(log) is None
    assert run_cost.read_openfast_log(tmp_path / "absent.log") is None


def test_cli_prints_json_and_leaves_the_run_unchanged(tmp_path):
    d = case_dir(tmp_path, steps=20, nprocs=4, clock_per_step=1.0)
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in d.iterdir()}
    done = subprocess.run([sys.executable, str(TOOL), str(d), "--revs", "4", "--json"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    payload = json.loads(done.stdout)
    assert payload[0]["steps"] == 20
    assert payload[0]["core_h_per_rev"] == pytest.approx(20 * 4 / 3600 / 4)
    after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in d.iterdir()}
    assert before == after


def test_cli_missing_run_exits_1(tmp_path):
    done = subprocess.run([sys.executable, str(TOOL), str(tmp_path / "nowhere"), "--revs", "1"],
                          capture_output=True, text=True)
    assert done.returncode == 1
    assert "nowhere" in done.stderr
