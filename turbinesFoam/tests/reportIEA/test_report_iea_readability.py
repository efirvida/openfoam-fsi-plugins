# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the readability revision of ``report_iea.py`` (validation report T21a, S11).

* D5: the OLAF interval has the same provenance set on the three rotors (reported, from the code's loads and
  force-integrated), and its caption says so once;
* the case-directory and convergence tables list the nine distinct runs (the ASM row is 'any sampling');
* the headline scalars (the production-definition range over the three rotors) are generator-owned;
* the body tables that the revision shortened exist next to the full tables of the appendix;
* native-review findings: the error-bar half-lengths of the window sensitivity are never negative, and a present
  but malformed optional input (OLAF metrics, node forces, blade table, CCBlade table) is skipped with a
  'missing' note instead of aborting the report.

Every test builds a synthetic data root in a temporary directory and runs the script as a subprocess (or imports
a pure function of it); expected values are recomputed here from the inputs.
"""

from __future__ import annotations

import importlib.util
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import pytest
from test_report_iea import TOOL, run_tool, table, write
from test_report_iea_analyses import blade_csv
from test_report_iea_multigeom import (GEOMETRIES, REF22, REF34, build_multigeom, dyn, pct, rotor_rows, rpm_of,
                                       summary_of, values)

N_BLADES = 3
TWIST = [10.0, 6.0, 3.0, 1.0, 0.0]
FN = [50.0, 80.0, 90.0, 70.0, 20.0]
FT = [-10.0, -4.0, 5.0, 9.0, 2.0]


def olaf_dir(paths, geo):
    root = paths[geo]
    return root, root / "runs" / f"iea{geo[3:]}mw-olaf-dp"


def write_nodes(paths, geo, header=None):
    """A blade table and an OLAF node-force file for ``geo``; returns the force-integrated (C_P, C_T) they imply."""
    root, run = olaf_dir(paths, geo)
    _, radius, velocity, _, _ = GEOMETRIES[geo]
    hub = 0.03 * radius
    blade_csv(root / "data" / f"{geo}mw_blade.csv", radius, hub, [4.0, 4.0, 3.0, 2.0, 1.0], twists=TWIST)
    n = 5
    rad = [hub + (radius - hub) * i / (n - 1) for i in range(n)]
    lines = [header or "node,r_over_R,radius_m,Alpha,Cn,Ct,Vrel,AxInd,TnInd,Fn,Ft\n"]
    for i in range(n):
        lines.append(f"{i + 1},{rad[i] / radius:.9f},{rad[i]:.9f},5,1,0.1,70,0,0,{FN[i]},{FT[i]}\n")
    write(run / "spanwise.csv", "".join(lines))
    fx = [FN[i] * math.cos(math.radians(TWIST[i])) - FT[i] * math.sin(math.radians(TWIST[i])) for i in range(n)]
    fy = [FN[i] * math.sin(math.radians(TWIST[i])) + FT[i] * math.cos(math.radians(TWIST[i])) for i in range(n)]
    thrust = N_BLADES * sum(0.5 * (fx[i] + fx[i + 1]) * (rad[i + 1] - rad[i]) for i in range(n - 1))
    torque = N_BLADES * sum(0.5 * (fy[i] * rad[i] + fy[i + 1] * rad[i + 1]) * (rad[i + 1] - rad[i])
                            for i in range(n - 1))
    p_dyn, q_dyn = dyn(geo)
    return torque * rpm_of(geo) * 2.0 * math.pi / 60.0 / p_dyn, thrust / q_dyn


# ------------------------------------------------------------------------------------------ D5
@pytest.fixture(scope="module")
def forced(tmp_path_factory):
    base = tmp_path_factory.mktemp("iea_d5")
    paths = build_multigeom(base, pending_34_alm_point=False)
    expected = {geo: write_nodes(paths, geo) for geo in ("iea22", "iea34")}
    out = base / "out"
    return {"paths": paths, "out": out, "expected": expected, "result": run_tool(paths, out)}


def test_the_olaf_interval_of_the_3_4_and_22_mw_rotors_spans_the_force_integrated_value_too(forced):
    assert forced["result"].returncode == 0, forced["result"].stderr
    for geo, ref in (("iea22", REF22), ("iea34", REF34)):
        cp, ct = forced["expected"][geo]
        interval = summary_of(forced["out"])["multigeom"][geo]["references"]["olaf"]
        reported, loads = ref["olaf"][0], ref["olaf"][2]
        assert interval["cp"]["lo"] == pytest.approx(min(reported, loads, cp), abs=6e-5)
        assert interval["cp"]["hi"] == pytest.approx(max(reported, loads, cp), abs=6e-5)
        ct_set = (ref["olaf"][1], ref["olaf"][3], ct)
        assert interval["ct"]["lo"] == pytest.approx(min(ct_set), abs=6e-5)
        assert interval["ct"]["hi"] == pytest.approx(max(ct_set), abs=6e-5)


def test_the_references_table_lists_the_force_integrated_value_of_each_rotor_as_used(forced):
    rows = [r for r in table(forced["out"], "multigeom_references") if r["provenance"] == "force-integrated"]
    assert sorted(r["turbine"] for r in rows) == ["IEA 15 MW", "IEA 22 MW", "IEA 3.4 MW"]
    assert all(r["used in interval"] == "yes" and r["class"] == "OLAF" for r in rows)
    cp, _ = forced["expected"]["iea22"]
    row = [r for r in rows if r["turbine"] == "IEA 22 MW"][0]
    assert float(row["C_P"]) == pytest.approx(cp, abs=6e-5)


def test_the_deviation_of_a_case_follows_the_widened_olaf_interval(forced):
    cp, _ = values("iea22", "alm", "ring")
    lo_ref = min(REF22["olaf"][0], REF22["olaf"][2], forced["expected"]["iea22"][0])
    entry = summary_of(forced["out"])["multigeom"]["iea22"]["cases"]["alm_ring"]
    assert entry["cp_vs_olaf_bottom_pct"] == pytest.approx(pct(cp, lo_ref), abs=2e-2)


def test_the_rotor_table_caption_states_the_provenance_set_of_the_olaf_interval_once(forced):
    caption = (forced["out"] / "multigeom_rotor.md").read_text().split("\n", 1)[0]
    assert caption.count("force-integrated") == 1
    for word in ("reported", "rotor loads", "force-integrated"):
        assert word in caption


def test_a_rotor_without_node_forces_keeps_its_two_value_interval_and_a_missing_note(tmp_path):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    out = tmp_path / "out"
    assert run_tool(paths, out).returncode == 0
    interval = summary_of(out)["multigeom"]["iea22"]["references"]["olaf"]["cp"]
    assert interval["lo"] == REF22["olaf"][2] and interval["hi"] == REF22["olaf"][0]
    notes = [r for r in table(out, "data_availability") if "force integration" in r["dataset"] and "22" in r["dataset"]]
    assert notes and all(r["status"] == "missing" for r in notes)


# ------------------------------------------------------------------------------- nine-run tables
def test_the_convergence_and_case_tables_list_the_nine_distinct_runs(forced):
    for name in ("multigeom_convergence", "multigeom_cases"):
        rows = table(forced["out"], name)
        assert len(rows) == 9, name
        assert not any(r["model"] == "ASM" and r["sampling"] in ("ring", "point") for r in rows), name
        assert sum(1 for r in rows if r["model"] == "ASM" and r["sampling"] == "any") == 3, name
    cases = {(r["turbine"], r["model"], r["sampling"]): r for r in table(forced["out"], "multigeom_cases")}
    assert cases[("IEA 22 MW", "ASM", "any")]["run directory"] == "20rev-asm-ring, 20rev-asm-point"
    assert cases[("IEA 22 MW", "ALM", "ring")]["run directory"] == "20rev-alm-ring"
    assert summary_of(forced["out"])["multigeom"]["n_cases"] == 12


def test_the_asm_cases_stay_two_rows_in_the_case_table_when_their_output_differs(tmp_path):
    from test_report_iea_multigeom import write_case
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    cp, ct = values("iea22", "asm", "ring")
    write_case(paths["runs"]["iea22"] / "20rev-asm-point", "iea22", cp * 1.01, ct)
    out = tmp_path / "out"
    assert run_tool(paths, out).returncode == 0
    rows = [r for r in table(out, "multigeom_cases") if r["turbine"] == "IEA 22 MW" and r["model"] == "ASM"]
    assert sorted(r["sampling"] for r in rows) == ["point", "ring"]
    assert len(table(out, "multigeom_convergence")) == 10


# ------------------------------------------------------------------------------- headline scalars
def test_the_headline_holds_the_range_over_the_three_rotors_of_each_sampling(forced):
    multigeom = summary_of(forced["out"])["multigeom"]
    head = multigeom["headline"]
    for name, case in (("alm_ring", "alm_ring"), ("alm_point", "alm_point"), ("asm", "asm_ring")):
        tops = [multigeom[g]["cases"][case]["cp_vs_olaf_top_pct"] for g in ("iea34", "iea15", "iea22")]
        bottoms = [multigeom[g]["cases"][case]["cp_vs_olaf_bottom_pct"] for g in ("iea34", "iea15", "iea22")]
        assert head[name]["cp_top_min_pct"] == pytest.approx(min(tops), abs=1e-9)
        assert head[name]["cp_top_max_pct"] == pytest.approx(max(tops), abs=1e-9)
        assert head[name]["cp_bottom_min_pct"] == pytest.approx(min(bottoms), abs=1e-9)
        assert head[name]["cp_bottom_max_pct"] == pytest.approx(max(bottoms), abs=1e-9)
    contrast = [multigeom[g]["contrasts"]["alm_point_over_ring"]["cp_pct"] for g in ("iea34", "iea15", "iea22")]
    assert head["alm_point_over_ring"]["cp_min_pct"] == pytest.approx(min(contrast), abs=1e-9)
    assert head["alm_point_over_ring"]["cp_max_pct"] == pytest.approx(max(contrast), abs=1e-9)


# ------------------------------------------------------------------------- shortened body tables
def test_the_brief_reference_table_holds_only_the_intervals(forced):
    rows = table(forced["out"], "reference_interval_brief")
    assert [r["quantity"] for r in rows] == ["C_P", "C_P", "C_T", "C_T"]
    assert [r["interval"] for r in rows] == ["OLAF", "all codes at the CFD point"] * 2
    for row in rows:                                                     # the provenance is named once, never repeated
        for end in ("lowest is", "highest is"):
            words = [w.strip() for w in row[end].split(",")]
            assert len(words) == len(set(words)), row
    full = table(forced["out"], "reference_interval")
    assert len(rows) < len(full)
    interval = summary_of(forced["out"])["reference_interval"]["cp"]["olaf"]
    assert rows[0]["lowest"] == f"{interval['lo']:.4f}" and rows[0]["highest"] == f"{interval['hi']:.4f}"


# ----------------------------------------------------------------------------- native-review findings
def load_tool():
    """The script as a module (it imports its siblings from its own directory, as when run as a script)."""
    name = "report_iea_under_test"
    spec = importlib.util.spec_from_file_location(name, TOOL)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module                   # dataclasses look the defining module up by name
    sys.path.insert(0, str(TOOL.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(TOOL.parent))
    return module


def test_error_bar_half_lengths_are_never_negative():
    tool = load_tool()
    assert tool.window_error_bar(0.5, (0.4, 0.7)) == pytest.approx((0.1, 0.2))
    assert tool.window_error_bar(0.5 - 1e-12, (0.5, 0.6)) == (0.0, pytest.approx(0.1))        # rounding below the span
    low, high = tool.window_error_bar(0.3, (0.4, 0.7))                  # value outside the span on the low side
    assert low == 0.0 and high == pytest.approx(0.4)
    low, high = tool.window_error_bar(0.9, (0.4, 0.7))                  # and on the high side
    assert low == pytest.approx(0.5) and high == 0.0


MALFORMED = {
    "olaf_metrics_not_json": lambda p: write(olaf_dir(p, "iea22")[1] / "metrics.json", "{not json"),
    "olaf_metrics_without_cp": lambda p: write(olaf_dir(p, "iea22")[1] / "metrics.json",
                                               json.dumps({"U": 11.134927, "rpm": rpm_of("iea22"), "pitch": 0.0})),
    "bem_metrics_not_json": lambda p: write(p["iea22"] / "analysis" / "bem-rated-metrics.json", ""),
    "ccblade_without_values": lambda p: write(p["iea34"] / "analysis" / "ccblade-rated.json", json.dumps({"published": {}})),
}


@pytest.mark.parametrize("which", sorted(MALFORMED))
def test_a_malformed_reference_file_is_skipped_with_a_missing_note(tmp_path, which):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    MALFORMED[which](paths)
    out = tmp_path / "out"
    result = run_tool(paths, out)
    assert result.returncode == 0, result.stderr
    assert ("IEA 22 MW", "ALM", "ring") in rotor_rows(out) and ("IEA 3.4 MW", "ALM", "ring") in rotor_rows(out)
    missing = [r for r in table(out, "data_availability") if r["status"] == "missing"]
    wanted = {"olaf_metrics_not_json": "iea22mw-olaf-dp", "olaf_metrics_without_cp": "iea22mw-olaf-dp",
              "bem_metrics_not_json": "bem-rated-metrics.json", "ccblade_without_values": "ccblade-rated.json"}[which]
    assert any(wanted in r["path"] for r in missing), missing


def malformed_nodes(paths):
    write_nodes(paths, "iea22", header="node,r_over_R,radius_m,Alpha\n")                # no Fn / Ft column


def empty_nodes(paths):
    write_nodes(paths, "iea22")
    write(olaf_dir(paths, "iea22")[1] / "spanwise.csv", "")


def incomplete_metrics(paths):
    write_nodes(paths, "iea22")
    write(olaf_dir(paths, "iea22")[1] / "metrics.json",
          json.dumps({"U": 11.134927, "rpm": rpm_of("iea22"), "cp": REF22["olaf"][2], "ct": REF22["olaf"][3], "cq": 0.05,
                      "cp_ad": REF22["olaf"][0], "ct_ad": REF22["olaf"][1]}))                    # no pitch


def text_blade(paths):
    write_nodes(paths, "iea22")
    write(paths["iea22"] / "data" / "iea22mw_blade.csv", "r_over_R,radius_m,chord_m,twist_deg\nx,y,z,w\n")


@pytest.mark.parametrize("make, where", [(malformed_nodes, "spanwise.csv"), (empty_nodes, "spanwise.csv"),
                                         (incomplete_metrics, "metrics.json"), (text_blade, "iea22mw_blade.csv")])
def test_an_unreadable_or_incomplete_force_integration_input_is_skipped_with_a_missing_note(tmp_path, make, where):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    make(paths)
    out = tmp_path / "out"
    result = run_tool(paths, out)
    assert result.returncode == 0, result.stderr
    rows = {(r["turbine"], r["code"], r["quantity"]): r for r in table(out, "multigeom_closure")}
    assert rows[("IEA 22 MW", "OLAF (free vortex wake)", "C_P")]["force-integrated"] == "n/a"
    assert ("IEA 22 MW", "ALM", "ring") in rotor_rows(out)
    interval = summary_of(out)["multigeom"]["iea22"]["references"]["olaf"]["cp"]
    assert interval["lo"] == REF22["olaf"][2] and interval["hi"] == REF22["olaf"][0]             # the two-value interval
    assert any(where in r["path"] and r["status"] == "missing" for r in table(out, "data_availability"))


def test_olaf_metrics_without_the_rpm_stop_neither_the_report_nor_the_force_integration_note(tmp_path):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    write_nodes(paths, "iea22")
    write(olaf_dir(paths, "iea22")[1] / "metrics.json",
          json.dumps({"U": 11.134927, "pitch": 0.0, "cp": REF22["olaf"][2], "ct": REF22["olaf"][3], "cq": 0.05}))
    out = tmp_path / "out"
    result = run_tool(paths, out)
    assert result.returncode == 0, result.stderr
    assert ("IEA 22 MW", "ALM", "ring") in rotor_rows(out)
    notes = [r for r in table(out, "data_availability") if "metrics.json" in r["path"] and "iea22mw-olaf-dp" in r["path"]]
    assert any(r["status"] == "missing" for r in notes), notes


def test_a_malformed_blade_table_does_not_stop_the_scaling_table(tmp_path):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    write(paths["iea22"] / "data" / "iea22mw_blade.csv", "r_over_R,radius_m,chord_m\nx,y,z\n")
    out = tmp_path / "out"
    result = run_tool(paths, out)
    assert result.returncode == 0, result.stderr
    row = {r["turbine"]: r for r in table(out, "multigeom_scaling")}["IEA 22 MW"]
    assert row["solidity"] == "n/a"
    assert any("iea22mw_blade.csv" in r["path"] and r["status"] == "missing" for r in table(out, "data_availability"))


# --------------------------------------------------------------------------------- appendix C text
APPENDIX_C = TOOL.parents[4] / "docs" / "validation-report" / "appendix-c-iea.md"


@pytest.mark.skipif(not APPENDIX_C.is_file(), reason="the report appendix is not part of this checkout")
def test_appendix_c_has_a_table_index_that_matches_its_captions():
    text = APPENDIX_C.read_text(encoding="utf-8")
    captions = [int(n) for n in re.findall(r"^\*\*Table C\.(\d+)\.", text, flags=re.M)]
    assert captions == list(range(1, len(captions) + 1)), "tables must be numbered in reading order, without gaps"
    index = [int(n) for n in re.findall(r"^\| C\.(\d+) \|", text, flags=re.M)]
    assert index == captions
    assert text.index("**Index of tables and figures.**") < text.index("## C.1 ")          # the index comes first


@pytest.mark.skipif(not APPENDIX_C.is_file(), reason="the report appendix is not part of this checkout")
def test_appendix_c_test_count_is_the_pytest_collection_count():
    stated = int(re.search(r"(\d+) tests on synthetic fixtures", APPENDIX_C.read_text(encoding="utf-8")).group(1))
    result = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider",
                             str(Path(__file__).parent)], capture_output=True, text=True, check=False)
    collected = int(re.search(r"(\d+) tests? collected", result.stdout).group(1))
    assert stated == collected, f"appendix C.1 states {stated} tests, pytest collects {collected}"
