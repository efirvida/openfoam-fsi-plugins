# SPDX-License-Identifier: GPL-3.0-or-later
"""compare_fsi_exports.py: area-uniform vs pressure-weighted FSI export
(fsi-surface-pressure-forces T7, S1/S4).

Synthetic run dirs, blade along +y, rotor axis x, origin 0, two elements with
pivots (0,1,0) and (0,2,0), two nodes each at x = -0.5 / +0.5 (z forces only,
so the moment of a node about the span axis is My = -dx * Fz).

Hand numbers at step 1 (uniform / pressure):
  Fz  a(-.5,1) 1 / 2   b(.5,1) 1 / 0   c(-.5,2) .5 / 1.5   d(.5,2) 1.5 / .5
  element moment about pivot  e0 My 0 / 1.0     e1 My -0.5 / 0.5
  pressure CSV my             e0 1.0            e1 0.4  (residual 0.1)
  element torsion about the y axis through the root pivot = My
  cumulative from tip         e1 -0.5 / 0.5     e0 (root) -0.5 / 1.5
  totals: F = (0,0,4) both; moment about origin My -0.5 / 1.5, Mx 6 / 6
"""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[1]
TOOL = PACKAGE / "validation" / "tools" / "compare_fsi_exports.py"


def _load():
    spec = importlib.util.spec_from_file_location("compare_fsi_exports", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["compare_fsi_exports"] = mod
    spec.loader.exec_module(mod)
    return mod


cfe = _load()

NODES = [(-0.5, 1.0, 0.0), (0.5, 1.0, 0.0), (-0.5, 2.0, 0.0), (0.5, 2.0, 0.0)]
UNIFORM = [1.0, 1.0, 0.5, 1.5]
PRESSURE = [2.0, 0.0, 1.5, 0.5]
OTHER_STEP = [9.0, 9.0, 9.0, 9.0]

HEADER = "# step mesh point Fx Fy Fz ux uy uz x y z\n"


def trace_line(step, i, fz):
    x, y, z = NODES[i]
    return f"{step} Blade1-Solid {i} 0 0 {fz} 0 0 0 {x} {y} {z}\n"


def write_trace(run, steps, partial=()):
    """steps: {step: [Fz per node]}; `partial` steps keep only node 0."""
    run.mkdir(parents=True, exist_ok=True)
    lines = [HEADER]
    for step, fzs in steps.items():
        for i, fz in enumerate(fzs):
            if step in partial and i > 0:
                continue
            lines.append(trace_line(step, i, fz))
    (run / "solid-trace.dat").write_text("".join(lines))


def write_station_csv(run, mode, name="blade1"):
    d = run / "postProcessing" / "bladeSurface"
    d.mkdir(parents=True, exist_ok=True)
    cols = "time,station,root_dist,area,force_x,force_y,force_z"
    if mode == "pressure":
        cols += ",pivot_x,pivot_y,pivot_z,mx,my,mz,cp_used,cp_reason"
    rows = [cols]
    # (time, element, force_z, my) -- step 0 rows carry placeholder moments
    data = [(0.008, 0, 0.0, 77.0), (0.008, 1, 0.0, 77.0),
            (0.016, 0, 2.0, 1.0), (0.016, 1, 2.0, 0.4)]
    for t, k, fz, my in data:
        r = f"{t},{k},{float(k + 1)},0.1,0,0,{fz}"
        if mode == "pressure":
            r += f",0,{k + 1.0},0,0,{my},0,1,ok"
        rows.append(r)
    (d / f"{name}.surface.csv").write_text("\n".join(rows) + "\n")


@pytest.fixture
def runs(tmp_path):
    u, p = tmp_path / "uniform", tmp_path / "pressure"
    write_trace(u, {0: OTHER_STEP, 1: UNIFORM})
    write_trace(p, {0: OTHER_STEP, 1: PRESSURE})
    write_station_csv(u, "uniform")
    write_station_csv(p, "pressure")
    return u, p


def run_cli(u, p, *extra):
    return cfe.main([str(u), str(p), "--origin", "0,0,0", "--axis", "1,0,0",
                     "--span", "0,1,0", *extra])


def analyse(u, p, **kw):
    return cfe.compare(u, p, origin=(0, 0, 0), axis=(1, 0, 0), span=(0, 1, 0), **kw)


def test_element_forces_and_moments(runs):
    res = analyse(*runs)
    assert res["step"] == 1
    e0, e1 = res["elements"]
    assert e0["force_uniform"] == pytest.approx((0, 0, 2))
    assert e0["force_pressure"] == pytest.approx((0, 0, 2))
    assert e1["force_pressure"] == pytest.approx((0, 0, 2))
    assert res["max_force_rel_diff"] == pytest.approx(0.0, abs=1e-14)
    assert e0["moment_uniform"] == pytest.approx((0, 0, 0))
    assert e1["moment_uniform"] == pytest.approx((0, -0.5, 0))
    assert e0["moment_pressure"] == pytest.approx((0, 1.0, 0))
    assert e1["moment_pressure"] == pytest.approx((0, 0.5, 0))
    assert e0["moment_csv"] == pytest.approx((0, 1.0, 0))
    assert e1["moment_csv"] == pytest.approx((0, 0.4, 0))
    assert e0["residual_abs"] == pytest.approx(0.0, abs=1e-14)
    assert e1["residual_abs"] == pytest.approx(0.1)


def test_force_relative_difference_reported(runs):
    u, p = runs
    write_trace(p, {0: OTHER_STEP, 1: [2.0, 0.0, 1.5, 0.5 + 0.2]})
    res = analyse(u, p)
    # element 1: force sum 2.0 (uniform) vs 2.2 -> |0.2| / 2.0
    assert res["max_force_rel_diff"] == pytest.approx(0.1)


def test_torsion_distribution(runs):
    res = analyse(*runs)
    e0, e1 = res["elements"]
    assert e0["torsion_uniform"] == pytest.approx(0.0, abs=1e-14)
    assert e1["torsion_uniform"] == pytest.approx(-0.5)
    assert e0["torsion_pressure"] == pytest.approx(1.0)
    assert e1["torsion_pressure"] == pytest.approx(0.5)
    assert e1["cum_uniform"] == pytest.approx(-0.5)
    assert e0["cum_uniform"] == pytest.approx(-0.5)
    assert e1["cum_pressure"] == pytest.approx(0.5)
    assert e0["cum_pressure"] == pytest.approx(1.5)
    assert e1["cum_diff"] == pytest.approx(1.0)
    assert e0["cum_diff"] == pytest.approx(2.0)
    assert e0["cum_diff_rel"] == pytest.approx(2.0 / 1.5)


def test_totals(runs):
    t = analyse(*runs)["totals"]
    assert t["force_uniform"] == pytest.approx((0, 0, 4))
    assert t["force_pressure"] == pytest.approx((0, 0, 4))
    assert t["moment_uniform"] == pytest.approx((6, -0.5, 0))
    assert t["moment_pressure"] == pytest.approx((6, 1.5, 0))
    assert t["moment_diff"] == pytest.approx((0, 2.0, 0))
    assert t["root_torsion_uniform"] == pytest.approx(-0.5)
    assert t["root_torsion_pressure"] == pytest.approx(1.5)


def test_uniform_csv_without_moment_columns_is_enough(runs):
    u, _ = runs
    header = (u / "postProcessing/bladeSurface/blade1.surface.csv").read_text().splitlines()[0]
    assert "mx" not in header and "pivot_x" not in header
    assert analyse(*runs)["elements"][0]["moment_csv"] == pytest.approx((0, 1.0, 0))


def test_step_selection(runs):
    u, p = runs
    # default = last complete step in both: uniform step 2 incomplete
    write_trace(u, {0: OTHER_STEP, 1: UNIFORM, 2: UNIFORM}, partial=(2,))
    write_trace(p, {0: OTHER_STEP, 1: PRESSURE, 2: PRESSURE})
    assert analyse(u, p)["step"] == 1
    # explicit step
    res = analyse(u, p, step=0)
    assert res["step"] == 0
    assert res["totals"]["force_uniform"] == pytest.approx((0, 0, 36))
    # step 0 CSV rows are the placeholder moments
    assert res["elements"][0]["moment_csv"] == pytest.approx((0, 77.0, 0))


def test_span_derived_from_nodes():
    pts = [(x, y, 0.1 * y) for y in (1.0, 2.0, 3.0, 4.0) for x in (-0.1, 0.1)]
    got = cfe.principal_direction(pts, (0, 0, 0))
    n = (1 + 0.01) ** 0.5
    assert got == pytest.approx((0, 1 / n, 0.1 / n), abs=1e-6)
    # oriented away from the origin even when the cloud sits at negative y
    neg = [(x, -y, 0.0) for x, y, _ in pts]
    assert cfe.principal_direction(neg, (0, 0, 0))[1] == pytest.approx(-1.0, abs=1e-6)


def test_cli_table_and_csv(runs, tmp_path, capsys):
    out = tmp_path / "out.csv"
    assert run_cli(*runs, "--csv", str(out)) == 0
    text = capsys.readouterr().out
    assert "step 1" in text
    assert "max force rel diff" in text
    assert "root torsion" in text
    lines = out.read_text().splitlines()
    assert len(lines) == 3
    assert lines[0].startswith("element,")


def test_non_mutation(runs):
    u, p = runs
    before = {f: f.read_bytes() for d in (u, p) for f in d.rglob("*") if f.is_file()}
    assert run_cli(u, p) == 0
    after = {f: f.read_bytes() for d in (u, p) for f in d.rglob("*") if f.is_file()}
    assert before == after


def test_missing_directory(runs, tmp_path, capsys):
    assert run_cli(runs[0], tmp_path / "nope") == 2
    err = capsys.readouterr().err
    assert "compare_fsi_exports:" in err and "not found" in err


def test_missing_trace(runs, capsys):
    u, p = runs
    (p / "solid-trace.dat").unlink()
    assert run_cli(u, p) == 2
    assert "solid-trace.dat" in capsys.readouterr().err


def test_no_common_step(runs, capsys):
    u, p = runs
    write_trace(u, {1: UNIFORM})
    write_trace(p, {2: PRESSURE})
    assert run_cli(u, p) == 2
    assert "no common complete step" in capsys.readouterr().err


def test_requested_step_missing(runs, capsys):
    assert run_cli(*runs, "--step", "7") == 2
    assert "step 7" in capsys.readouterr().err


def test_no_pivots_anywhere(runs, capsys):
    u, p = runs
    write_station_csv(p, "uniform")
    assert run_cli(u, p) == 2
    assert "pivot" in capsys.readouterr().err
