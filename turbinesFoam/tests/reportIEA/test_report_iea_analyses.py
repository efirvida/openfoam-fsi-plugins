# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the analyses I2-I5 of ``report_iea.py`` (validation report T20a, S11).

All analyses use the results the multi-geometry step already reads; nothing is simulated.

* I2 window sensitivity of the 2-revolution mean (three consecutive windows ending at the last complete
  revolution) and the Aitken asymptote gap, as an uncertainty interval per run;
* I3 the CFD excess over the top of the references in units of the spread of the references, the ratio
  C_P/C_T, and the closure of the references (reported / from loads / force-integrated);
* I4 the nine distinct runs (the ASM ring and point cases are one run when their output is identical);
* I5 the descriptive scaling table (TSR, solidity, epsilon/c and chord in cells at r/R 0.75 and 0.9, next to
  the excesses), n = 3.

Every test builds a synthetic data root in a temporary directory (no real run data) and runs the script as a
subprocess; expected values are recomputed here from the inputs, never read from the tool.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest
from test_report_iea import build_data_root, case_dicts, run_tool, table, tree_hash, write
from test_report_iea_multigeom import (CCBLADE34, GEOMETRIES, REF22, REF34, ROWS, build_multigeom, dyn, fv_options_mg,
                                       pct, rotor_rows, rpm_of, summary_of, values, write_case)

N_BLADES = 3


# ------------------------------------------------------------------------------------- helpers
def series_case(run: Path, geo, cps, cts, cq=0.06):
    """A synthetic case with one level per revolution: ``cps[k]``, ``cts[k]`` for revolution k + 1."""
    _, radius, velocity, tsr, _ = GEOMETRIES[geo]
    period = 60.0 / rpm_of(geo)
    lines = ["time,angle_deg,tsr,cp,cd,ct\n"]
    for rev in range(1, len(cps) + 1):
        for k in range(1, ROWS + 1):
            frac = (rev - 1) + (k - 0.5) / ROWS
            lines.append(f"{period * frac:.6f},{360.0 * frac:.6f},{tsr},{cps[rev - 1]},{cts[rev - 1]},{cq}\n")
    write(run / "postProcessing" / "turbines" / "0" / "turbine.csv", "".join(lines))
    write(run / "system" / "fvOptions", fv_options_mg(radius, velocity, tsr))
    case_dicts(run)


def aitken(a, b, c):
    ratio = (c - b) / (b - a)
    return c + (c - b) * ratio / (1.0 - ratio)


def geometric(level, amplitude, ratio=0.8, revs=20):
    return [level + amplitude * ratio ** (rev - 1) for rev in range(1, revs + 1)]


def mean(values_):
    return sum(values_) / len(values_)


def cases_of(out: Path, geo):
    return summary_of(out)["multigeom"][geo]["cases"]


def blade_csv(path: Path, radius, hub, chords, twists=None):
    """A blade table of the repository layout: stations from the hub to the tip, ``chords`` [m] per station."""
    n = len(chords)
    lines = ["# synthetic\n", "r_over_R,radius_m,span_m,chord_m,twist_deg,pitch_axis,chord_mount,pitch_deg,airfoil_id\n"]
    for i, chord in enumerate(chords):
        r = hub + (radius - hub) * i / (n - 1)
        twist = 0.0 if twists is None else twists[i]
        lines.append(f"{r / radius:.9f},{r:.9f},{r - hub:.9f},{chord},{twist},0.5,0.25,{-twist},{i + 1}\n")
    write(path, "".join(lines))


@pytest.fixture(scope="module")
def an(tmp_path_factory):
    """Nine complete runs; the 22 MW ALM ring series decays geometrically so that the windows differ."""
    base = tmp_path_factory.mktemp("iea_analyses")
    paths = build_multigeom(base, pending_34_alm_point=False)
    cps = geometric(0.4970, 0.0200)
    cts = geometric(0.6580, 0.0100)
    series_case(paths["runs"]["iea22"] / "20rev-alm-ring", "iea22", cps, cts)
    out = base / "out"
    result = run_tool(paths, out)
    return {"base": base, "paths": paths, "out": out, "result": result, "cps": cps, "cts": cts}


# ------------------------------------------------------------------------------------------ I2
def test_window_table_gives_three_two_revolution_means_their_range_and_the_aitken_gap(an):
    assert an["result"].returncode == 0, an["result"].stderr
    cps, cts = an["cps"], an["cts"]
    windows = [mean(cps[14:16]), mean(cps[16:18]), mean(cps[18:20])]
    row = {(r["turbine"], r["model"], r["sampling"]): r for r in table(an["out"], "multigeom_window")}[
        ("IEA 22 MW", "ALM", "ring")]
    assert [row[f"C_P window {k}"] for k in (1, 2, 3)] == [f"{w:.4f}" for w in windows]
    asym = aitken(*cps[-3:])
    production = windows[2]
    assert row["C_P window range [%]"] == f"{100 * (max(windows) - min(windows)) / production:.2f}"
    assert row["C_P Aitken gap [%]"] == f"{pct(asym, production):+.2f}"
    lo, hi = min(windows + [asym]), max(windows + [asym])
    assert row["C_P uncertainty interval [%]"] == f"{pct(lo, production):+.2f} to {pct(hi, production):+.2f}"
    ct_windows = [mean(cts[14:16]), mean(cts[16:18]), mean(cts[18:20])]
    assert row["C_T window range [%]"] == f"{100 * (max(ct_windows) - min(ct_windows)) / ct_windows[2]:.2f}"
    assert "15-16" in (an["out"] / "multigeom_window.md").read_text()          # the caption names the revolutions


def test_window_summary_holds_the_means_the_interval_and_the_production_mean(an):
    case = cases_of(an["out"], "iea22")["alm_ring"]
    cps = an["cps"]
    window = case["window"]
    assert window["windows"] == [[15, 16], [17, 18], [19, 20]]
    assert window["cp"]["means"] == pytest.approx([mean(cps[14:16]), mean(cps[16:18]), mean(cps[18:20])], abs=1e-9)
    assert window["cp"]["means"][2] == pytest.approx(case["cp"], abs=1e-9)          # window 3 is the production mean
    asym = aitken(*cps[-3:])
    assert window["cp"]["asymptote"] == pytest.approx(asym, abs=1e-9)
    assert window["cp"]["asymptote_gap_pct"] == pytest.approx(case["asymptote_gap_pct"], abs=1e-9)
    lo, hi = window["cp"]["interval"]
    assert lo == pytest.approx(min(window["cp"]["means"] + [asym]), abs=1e-12)
    assert hi == pytest.approx(max(window["cp"]["means"] + [asym]), abs=1e-12)
    assert window["cp"]["interval_pct"][0] == pytest.approx(pct(lo, case["cp"]), abs=1e-9)


def test_window_summary_holds_the_extremes_over_the_distinct_runs(an):
    multigeom = summary_of(an["out"])["multigeom"]
    stats = [multigeom[geo]["cases"][name]["window"] for geo in ("iea34", "iea15", "iea22")
             for name in ("alm_ring", "alm_point", "asm_ring")]
    summary = multigeom["window_summary"]
    assert summary["n_runs"] == 9
    assert summary["cp_range_pct_max"] == pytest.approx(max(s["cp"]["range_pct"] for s in stats), abs=1e-12)
    assert summary["ct_range_pct_max"] == pytest.approx(max(s["ct"]["range_pct"] for s in stats), abs=1e-12)
    assert summary["cp_interval_pct_min"] == pytest.approx(min(s["cp"]["interval_pct"][0] for s in stats), abs=1e-12)
    assert summary["cp_interval_pct_max"] == pytest.approx(max(s["cp"]["interval_pct"][1] for s in stats), abs=1e-12)
    # the geometric series of the 22 MW ALM ring case is the widest one of the fixture
    assert summary["cp_range_pct_max"] == pytest.approx(multigeom["iea22"]["cases"]["alm_ring"]["window"]["cp"]["range_pct"],
                                                         abs=1e-12)


def test_a_constant_history_has_no_aitken_asymptote_and_a_zero_window_range(an):
    case = cases_of(an["out"], "iea15")["alm_ring"]
    window = case["window"]
    assert window["cp"]["asymptote"] is None and window["cp"]["asymptote_gap_pct"] is None
    assert window["cp"]["range_pct"] == pytest.approx(0.0, abs=1e-9)
    assert window["cp"]["interval"][0] == pytest.approx(window["cp"]["interval"][1], abs=1e-12)
    row = {(r["turbine"], r["model"], r["sampling"]): r for r in table(an["out"], "multigeom_window")}[
        ("IEA 15 MW", "ALM", "ring")]
    assert row["C_P Aitken gap [%]"] == "n/a"
    assert row["C_P uncertainty interval [%]"] == "+0.00 to +0.00"


def test_window_table_has_the_nine_distinct_runs_only(an):
    keys = {(r["turbine"], r["model"], r["sampling"]) for r in table(an["out"], "multigeom_window")}
    assert len(keys) == 9 and all(k[2] == "any" for k in keys if k[1] == "ASM")


def test_a_window_that_does_not_fit_in_the_run_is_not_computed(tmp_path):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    out = tmp_path / "out"
    result = run_tool(paths, out, "--revs", "7")                 # 3 windows of 7 revolutions need 21 > 20
    assert result.returncode == 0, result.stderr
    row = {(r["turbine"], r["model"], r["sampling"]): r for r in table(out, "multigeom_window")}[
        ("IEA 22 MW", "ALM", "ring")]
    assert set(v for k, v in row.items() if k not in ("turbine", "model", "sampling")) == {"n/a"}
    assert "window" not in cases_of(out, "iea22")["alm_ring"]


# ------------------------------------------------------------------------------------------ I3
def pooled(geo, qty):
    ref = {"iea22": REF22, "iea34": REF34}[geo]
    index = {"cp": (0, 2), "ct": (1, 3)}[qty]
    vals = [ref[code][i] for code in ("olaf", "bem") for i in index]
    if geo == "iea34":
        vals += list(CCBLADE34["published"][:1] if qty == "cp" else CCBLADE34["published"][1:])
        vals += [CCBLADE34["on_package_area"][0 if qty == "cp" else 1]]
    return min(vals), max(vals)


def test_reference_spread_is_the_range_of_all_references_at_the_cfd_point(an):
    spread = summary_of(an["out"])["multigeom"]["iea22"]["spread"]
    lo, hi = pooled("iea22", "cp")
    assert (spread["cp"]["lo"], spread["cp"]["hi"]) == (lo, hi)
    assert spread["cp"]["spread_pct"] == pytest.approx(pct(hi, lo), abs=1e-9)
    olaf = (REF22["olaf"][2], REF22["olaf"][0])
    bem = (REF22["bem"][2], REF22["bem"][0])
    assert spread["cp"]["olaf_width_pct"] == pytest.approx(pct(olaf[1], olaf[0]), abs=1e-9)
    assert spread["cp"]["bem_width_pct"] == pytest.approx(pct(bem[1], bem[0]), abs=1e-9)
    rows = {(r["turbine"], r["quantity"]): r for r in table(an["out"], "multigeom_spread")}
    row = rows[("IEA 22 MW", "C_P")]
    assert row["lowest reference"] == f"{lo:.4f}" and row["highest reference"] == f"{hi:.4f}"
    assert row["spread [%]"] == f"{pct(hi, lo):.2f}"
    lo34, hi34 = pooled("iea34", "ct")                           # the 3.4 MW pool holds both CCBlade normalisations
    assert (summary_of(an["out"])["multigeom"]["iea34"]["spread"]["ct"]["lo"],
            summary_of(an["out"])["multigeom"]["iea34"]["spread"]["ct"]["hi"]) == (lo34, hi34)
    assert len(rows) == 9                                         # 3 rotors x (C_P, C_T, C_P/C_T)


def test_excess_is_over_the_top_of_the_references_in_units_of_their_spread(an):
    cp, ct = 0.4970, 0.6580
    lo, hi = pooled("iea22", "cp")
    lo_t, hi_t = pooled("iea22", "ct")
    cases = cases_of(an["out"], "iea22")
    case = cases["alm_ring"]
    excess = case["excess"]
    assert excess["cp_over_top_pct"] == pytest.approx(pct(case["cp"], hi), abs=1e-9)
    assert excess["cp_excess_over_spread"] == pytest.approx((case["cp"] - hi) / (hi - lo), abs=1e-9)
    assert excess["ct_over_top_pct"] == pytest.approx(pct(case["ct"], hi_t), abs=1e-9)
    assert excess["ct_excess_over_spread"] == pytest.approx((case["ct"] - hi_t) / (hi_t - lo_t), abs=1e-9)
    row = {(r["turbine"], r["model"], r["sampling"]): r for r in table(an["out"], "multigeom_excess")}[
        ("IEA 22 MW", "ALM", "ring")]
    assert row["C_P over top of references [%]"] == f"{pct(case['cp'], hi):+.1f}"
    assert row["C_P excess / spread"] == f"{(case['cp'] - hi) / (hi - lo):.2f}"
    assert cp > 0 and ct > 0
    assert len({(r["turbine"], r["model"], r["sampling"]) for r in table(an["out"], "multigeom_excess")}) == 9


def test_cp_over_ct_is_the_ratio_of_the_coefficients_of_each_reference_and_of_the_case(an):
    ref = REF22
    ratios = [ref[code][i] / ref[code][i + 1] for code in ("olaf", "bem") for i in (0, 2)]
    summary = summary_of(an["out"])["multigeom"]["iea22"]
    assert summary["spread"]["cp_over_ct"]["lo"] == pytest.approx(min(ratios), abs=1e-12)
    assert summary["spread"]["cp_over_ct"]["hi"] == pytest.approx(max(ratios), abs=1e-12)
    case = summary["cases"]["alm_ring"]
    assert case["excess"]["cp_over_ct"] == pytest.approx(case["cp"] / case["ct"], abs=1e-12)
    assert case["excess"]["cp_over_ct_over_top_pct"] == pytest.approx(pct(case["cp"] / case["ct"], max(ratios)), abs=1e-9)


def test_a_pending_case_has_no_excess_and_no_window(tmp_path):
    paths = build_multigeom(tmp_path, pending_34_alm_point=True)
    out = tmp_path / "out"
    assert run_tool(paths, out).returncode == 0
    case = cases_of(out, "iea34")["alm_point"]
    assert case["status"] == "pending" and "excess" not in case and "window" not in case
    for stem in ("multigeom_window", "multigeom_excess"):
        row = {(r["turbine"], r["model"], r["sampling"]): r for r in table(out, stem)}[("IEA 3.4 MW", "ALM", "point")]
        assert all(v.startswith("pending") for k, v in row.items() if k not in ("turbine", "model", "sampling")), row


def closure_rows(out: Path):
    return {(r["turbine"], r["code"], r["quantity"]): r for r in table(out, "multigeom_closure")}


def test_closure_compares_reported_loads_based_and_force_integrated_coefficients(an):
    rows = closure_rows(an["out"])
    row = rows[("IEA 22 MW", "OLAF (free vortex wake)", "C_P")]
    assert row["reported"] == f"{REF22['olaf'][0]:.4f}" and row["from loads"] == f"{REF22['olaf'][2]:.4f}"
    assert row["loads vs reported [%]"] == f"{pct(REF22['olaf'][2], REF22['olaf'][0]):+.2f}"
    assert row["force-integrated"] == "n/a" and row["force-integrated vs reported [%]"] == "n/a"      # no node forces
    # the 15 MW OLAF carries the force-integrated value the report already derives
    force = [r for r in table(an["out"], "multigeom_references") if r["reference"] == "OLAF, force-integrated"][0]
    row15 = rows[("IEA 15 MW", "OLAF (free vortex wake)", "C_P")]
    assert row15["force-integrated"] == force["C_P"]
    assert row15["reported"] != "n/a" and row15["from loads"] != "n/a"
    closure = summary_of(an["out"])["multigeom"]["iea22"]["closure"]["olaf"]["cp"]
    assert closure["loads_vs_reported_pct"] == pytest.approx(pct(REF22["olaf"][2], REF22["olaf"][0]), abs=1e-9)
    assert closure["force_integrated"] is None


def test_closure_integrates_the_olaf_node_forces_of_the_3_4_and_22_mw_rotors(tmp_path):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    expected = {}
    for geo, root, run in (("iea22", paths["iea22"], paths["iea22"] / "runs" / "iea22mw-olaf-dp"),
                           ("iea34", paths["iea34"], paths["iea34"] / "runs" / "iea34mw-olaf-dp")):
        _, radius, velocity, tsr, _ = GEOMETRIES[geo]
        hub = 0.03 * radius
        blade_csv(root / "data" / f"{geo}mw_blade.csv", radius, hub, [4.0, 4.0, 3.0, 2.0, 1.0],
                  twists=[10.0, 6.0, 3.0, 1.0, 0.0])
        n = 5
        rad = [hub + (radius - hub) * i / (n - 1) for i in range(n)]
        twist = [10.0, 6.0, 3.0, 1.0, 0.0]
        fn, ft = [50.0, 80.0, 90.0, 70.0, 20.0], [-10.0, -4.0, 5.0, 9.0, 2.0]
        lines = ["node,r_over_R,radius_m,Alpha,Cn,Ct,Vrel,AxInd,TnInd,Fn,Ft\n"]
        for i in range(n):
            lines.append(f"{i + 1},{rad[i] / radius:.9f},{rad[i]:.9f},5,1,0.1,70,0,0,{fn[i]},{ft[i]}\n")
        write(run / "spanwise.csv", "".join(lines))
        fx, fy = [], []
        for i in range(n):
            t = math.radians(twist[i])                                   # pitch 0; the chord-frame to plane rotation
            fx.append(fn[i] * math.cos(t) - ft[i] * math.sin(t))
            fy.append(fn[i] * math.sin(t) + ft[i] * math.cos(t))
        thrust = N_BLADES * sum(0.5 * (fx[i] + fx[i + 1]) * (rad[i + 1] - rad[i]) for i in range(n - 1))
        torque = N_BLADES * sum(0.5 * (fy[i] * rad[i] + fy[i + 1] * rad[i + 1]) * (rad[i + 1] - rad[i])
                                for i in range(n - 1))
        p_dyn, q_dyn = dyn(geo)
        omega = rpm_of(geo) * 2.0 * math.pi / 60.0
        expected[geo] = (torque * omega / p_dyn, thrust / q_dyn)
    out = tmp_path / "out"
    result = run_tool(paths, out)
    assert result.returncode == 0, result.stderr
    rows = closure_rows(out)
    for geo, (cp, ct) in expected.items():
        label = GEOMETRIES[geo][0]
        row = rows[(label, "OLAF (free vortex wake)", "C_P")]
        assert float(row["force-integrated"]) == pytest.approx(cp, abs=6e-5)
        assert float(rows[(label, "OLAF (free vortex wake)", "C_T")]["force-integrated"]) == pytest.approx(ct, abs=6e-5)
        reported = float(row["reported"])
        assert row["force-integrated vs reported [%]"] == f"{pct(float(row['force-integrated']), reported):+.2f}"
    # the integrated value enters the OLAF interval, as on the 15 MW rotor (the same provenance set on all rotors)
    interval = summary_of(out)["multigeom"]["iea22"]["references"]["olaf"]["cp"]
    assert interval["lo"] == pytest.approx(min(REF22["olaf"][2], REF22["olaf"][0], expected["iea22"][0]), abs=6e-5)
    assert interval["hi"] == pytest.approx(max(REF22["olaf"][2], REF22["olaf"][0], expected["iea22"][0]), abs=6e-5)


# ------------------------------------------------------------------------------------------ I4
def test_contrast_table_has_no_asm_point_over_ring_row_and_the_summary_flags_the_identity(an):
    rows = table(an["out"], "multigeom_contrasts")
    assert len(rows) == 9 and not any(r["contrast"] == "ASM: point over ring" for r in rows)
    multigeom = summary_of(an["out"])["multigeom"]
    assert all(multigeom[geo]["asm_sampling_identical"] is True for geo in ("iea34", "iea15", "iea22"))
    assert multigeom["n_cases"] == 12 and multigeom["n_distinct_runs"] == 9


def test_asm_ring_and_point_stay_two_rows_when_their_output_differs(tmp_path):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    cp, ct = values("iea22", "asm", "ring")
    write_case(paths["runs"]["iea22"] / "20rev-asm-point", "iea22", cp * 1.01, ct)       # no longer the same run
    out = tmp_path / "out"
    assert run_tool(paths, out).returncode == 0
    rows = rotor_rows(out)
    assert ("IEA 22 MW", "ASM", "ring") in rows and ("IEA 22 MW", "ASM", "point") in rows
    assert ("IEA 22 MW", "ASM", "any") not in rows and ("IEA 15 MW", "ASM", "any") in rows
    contrasts = {(r["turbine"], r["contrast"]): r for r in table(out, "multigeom_contrasts")}
    assert contrasts[("IEA 22 MW", "ASM: point over ring")]["C_P [%]"] == f"{pct(cp * 1.01, cp):+.2f}"
    multigeom = summary_of(out)["multigeom"]
    assert multigeom["iea22"]["asm_sampling_identical"] is False and multigeom["n_distinct_runs"] == 10


def test_a_pending_asm_point_case_is_not_merged_with_the_ring_case(tmp_path):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    cp, ct = values("iea22", "asm", "point")
    write_case(paths["runs"]["iea22"] / "20rev-asm-point", "iea22", cp, ct, revs=3)
    out = tmp_path / "out"
    assert run_tool(paths, out).returncode == 0
    rows = rotor_rows(out)
    assert rows[("IEA 22 MW", "ASM", "point")]["C_P"] == "pending"
    assert ("IEA 22 MW", "ASM", "ring") in rows and ("IEA 22 MW", "ASM", "any") not in rows


# ------------------------------------------------------------------------------------------ I5
def scaling_inputs(paths):
    for geo, root in (("iea22", paths["iea22"]), ("iea34", paths["iea34"])):
        _, radius, *_ = GEOMETRIES[geo]
        blade_csv(root / "data" / f"{geo}mw_blade.csv", radius, 0.03 * radius, [4.0 - 0.3 * i for i in range(10)])
    _, radius, *_ = GEOMETRIES["iea15"]
    blade_csv(paths["root"] / "data" / "iea15mw_blade.csv", radius, 0.03 * radius,
              [5.0 - 0.4 * i for i in range(10)])


def blade_of(geo, paths):
    root = paths["root"] if geo == "iea15" else paths[geo]
    path = root / "data" / f"{geo}mw_blade.csv"
    rows = [line.split(",") for line in path.read_text().splitlines() if not line.startswith("#")][1:]
    return [float(r[0]) for r in rows], [float(r[1]) for r in rows], [float(r[3]) for r in rows]


def interp(x, xs, ys):
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
        if x <= x1:
            return y0 + (x - x0) / (x1 - x0) * (y1 - y0)
    raise AssertionError


def test_scaling_table_follows_the_rendered_cases_and_the_blade_tables(tmp_path):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    scaling_inputs(paths)
    out = tmp_path / "out"
    result = run_tool(paths, out)
    assert result.returncode == 0, result.stderr
    rows = {r["turbine"]: r for r in table(out, "multigeom_scaling")}
    assert list(rows) == ["IEA 3.4 MW", "IEA 15 MW", "IEA 22 MW"]
    for geo, (label, radius, velocity, tsr, _) in GEOMETRIES.items():
        rr, rad, chord = blade_of(geo, paths)
        row = rows[label]
        assert row["TSR"] == f"{tsr:.2f}"
        solidity = N_BLADES * sum(0.5 * (chord[i] + chord[i + 1]) * (rad[i + 1] - rad[i])
                                  for i in range(len(rad) - 1)) / (math.pi * radius**2)
        assert row["solidity"] == f"{solidity:.4f}"
        dt = 60.0 / rpm_of(geo) / ROWS
        h = dt * rpm_of(geo) * 2.0 * math.pi / 60.0 * radius / 0.95
        for r_r, key in ((0.75, "0.75"), (0.9, "0.9")):
            c = interp(r_r, rr, chord)
            eps = max(2.0 * h, c / 4.0)
            assert float(row[f"chord at r/R {key} [cells]"]) == pytest.approx(c / h, abs=6e-3)
            assert float(row[f"epsilon/c at r/R {key}"]) == pytest.approx(eps / c, abs=6e-3)
        entry = cases_of(out, geo)
        assert row["ALM ring: C_P over OLAF top [%]"] == f"{entry['alm_ring']['cp_vs_olaf_top_pct']:+.1f}"
        assert row["ALM point: C_P over OLAF top [%]"] == f"{entry['alm_point']['cp_vs_olaf_top_pct']:+.1f}"
        assert row["ASM: C_P over OLAF top [%]"] == f"{entry['asm_ring']['cp_vs_olaf_top_pct']:+.1f}"
        scaling = summary_of(out)["multigeom"][geo]["scaling"]
        assert scaling["tsr"] == pytest.approx(tsr, abs=1e-9) and scaling["solidity"] == pytest.approx(solidity, abs=1e-9)
    text = (out / "multigeom_scaling.md").read_text()
    assert "n = 3" in text and "descriptive" in text


def test_scaling_without_a_blade_table_reports_na_and_a_missing_dataset_never_a_number(tmp_path):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    scaling_inputs(paths)
    (paths["iea22"] / "data" / "iea22mw_blade.csv").unlink()
    out = tmp_path / "out"
    result = run_tool(paths, out)
    assert result.returncode == 0, result.stderr
    row = {r["turbine"]: r for r in table(out, "multigeom_scaling")}["IEA 22 MW"]
    assert row["TSR"] == f"{GEOMETRIES['iea22'][3]:.2f}"
    assert row["solidity"] == "n/a" and row["epsilon/c at r/R 0.9"] == "n/a"
    assert "scaling" in summary_of(out)["multigeom"]["iea22"] and "solidity" not in summary_of(out)["multigeom"]["iea22"]["scaling"]
    assert "missing: IEA 22 MW blade table" in result.stdout


# ---------------------------------------------------------------------- determinism, sections
NEW_TABLES = ("multigeom_window", "multigeom_excess", "multigeom_spread", "multigeom_closure", "multigeom_scaling")


def test_new_tables_are_deterministic_and_the_data_roots_are_not_written(an, tmp_path):
    before = [tree_hash(an["paths"][k]) for k in ("root", "iea22", "iea34")]
    again = tmp_path / "again"
    assert run_tool(an["paths"], again).returncode == 0
    for name in NEW_TABLES:
        assert (an["out"] / f"{name}.md").read_bytes() == (again / f"{name}.md").read_bytes(), name
    assert (an["out"] / "summary.json").read_bytes() == (again / "summary.json").read_bytes()
    assert before == [tree_hash(an["paths"][k]) for k in ("root", "iea22", "iea34")]


SECTION = ("keep\n<!-- BEGIN table:multigeom_window|Table 3.14 -->\nSTALE\n<!-- END table:multigeom_window|Table 3.14 -->\n"
           "<!-- BEGIN table:multigeom_closure|Table C.24 -->\nSTALE\n<!-- END table:multigeom_closure|Table C.24 -->\n"
           "range <!-- BEGIN value:multigeom/iea22/cases/alm_ring/window/cp/range_pct|.2f -->0<!-- END "
           "value:multigeom/iea22/cases/alm_ring/window/cp/range_pct|.2f -->\n"
           "n <!-- BEGIN value:multigeom/n_distinct_runs|d -->0<!-- END value:multigeom/n_distinct_runs|d -->\n")


def test_update_section_fills_the_new_blocks_and_is_idempotent(an, tmp_path):
    section = tmp_path / "appendix-s.md"
    section.write_text(SECTION, encoding="utf-8")
    result = run_tool(an["paths"], tmp_path / "o1", "--update-section", str(section))
    assert result.returncode == 0, result.stderr
    text = section.read_text(encoding="utf-8")
    assert "STALE" not in text and "**Table 3.14. " in text and "*Source: `figures/iea/multigeom_window.csv`.*" in text
    cps = an["cps"]
    windows = [mean(cps[14:16]), mean(cps[16:18]), mean(cps[18:20])]
    assert f">{100 * (max(windows) - min(windows)) / windows[2]:.2f}<" in text and "-->9<!--" in text
    assert run_tool(an["paths"], tmp_path / "o2", "--update-section", str(section)).returncode == 0
    assert section.read_text(encoding="utf-8") == text


@pytest.mark.parametrize("bad, message", [
    ("<!-- BEGIN table:multigeom_nothing -->\n<!-- END table:multigeom_nothing -->\n", "multigeom_nothing"),
    ("<!-- BEGIN value:multigeom/iea34/cases/alm_point/window/cp/range_pct|.2f -->x<!-- END "
     "value:multigeom/iea34/cases/alm_point/window/cp/range_pct|.2f -->\n", "alm_point"),       # pending: no window
])
def test_unknown_analysis_markers_exit_2_and_write_no_file(tmp_path, bad, message):
    paths = build_multigeom(tmp_path)                            # the 3.4 MW ALM point case is pending
    section = tmp_path / "s.md"
    text = "keep\n<!-- BEGIN table:multigeom_window -->\nold\n<!-- END table:multigeom_window -->\n" + bad
    section.write_text(text, encoding="utf-8")
    result = run_tool(paths, tmp_path / "out", "--update-section", str(section))
    assert result.returncode == 2 and message in result.stderr
    assert section.read_text(encoding="utf-8") == text


def test_without_runs_v14_none_of_the_new_outputs_exists(tmp_path):
    paths = build_data_root(tmp_path)
    out = tmp_path / "out"
    assert run_tool(paths, out).returncode == 0
    assert not any((out / f"{name}.md").exists() for name in NEW_TABLES)
