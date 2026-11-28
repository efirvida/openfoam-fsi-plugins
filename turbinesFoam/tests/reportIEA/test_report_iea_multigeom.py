# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of the v1.4 multi-geometry step of ``report_iea.py`` (validation report T17, S10).

The step reads the ``runs-v14`` layout of the IEA 3.4 / 15 / 22 MW rotors (ALM and ASM, ring and
point velocity sampling, 20 revolutions each) and compares each rotor with its own numerical
references (OpenFAST BEM / OLAF, CCBlade, WISDEM).  Every test builds a synthetic data root in a
temporary directory (no real run data) and runs the script as a subprocess, so what is pinned is
what a reader of the report can rely on:

* the rotor-level table, the deviations over the reference intervals and the dimensional power and
  thrust are the ones the inputs imply;
* a case that has not finished is *pending*: it is named, it carries no number, and the plain rerun
  that follows its completion fills it in with no code change;
* a case that is not on disk is reported missing; nothing is invented;
* with no ``runs-v14`` directory at all, every pre-existing output is unchanged;
* the section updater keeps its exit-2 / write-nothing contract for the new tables and values.
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from test_report_iea import (R as R15, TOOL, V as V15, build_data_root, case_dicts, run_tool, table,
                             tree_hash, write)

RHO = 1.225
REQUIRED = 20
ROWS = 40                                       # rows per revolution of the synthetic histories

#: key -> (label of the report, R [m], V [m/s], TSR, run-directory pattern)
GEOMETRIES = {
    "iea34": ("IEA 3.4 MW", 64.908521, 9.81267542, 8.0062602, "20rev-{m}-{s}"),
    "iea15": ("IEA 15 MW", R15, V15, 8.91319, None),
    "iea22": ("IEA 22 MW", 142.0, 11.134927, 9.1532115, "20rev-{m}-{s}"),
}
#: (cp, ct) of the ALM ring case; every other case follows from the two factors below
BASE = {"iea34": (0.5550, 0.8500), "iea15": (0.5630, 0.8230), "iea22": (0.4970, 0.6580)}
ASM_FACTOR = (1.08, 1.02)
POINT_FACTOR = (1.12, 1.07)                     # ALM point over ring (ASM ignores the sampling)

#: reference values of the fixture: (OLAF reported, OLAF shaft, BEM reported, BEM shaft)
REF22 = {"olaf": (0.4639, 0.6629, 0.4560, 0.6529), "bem": (0.4602, 0.6516, 0.4524, 0.6417)}
REF34 = {"olaf": (0.5159, 0.8481, 0.5071, 0.8363), "bem": (0.4908, 0.8235, 0.4824, 0.8121)}
CCBLADE34 = {"published": (0.47157, 0.80676), "on_package_area": (0.46970, 0.80357)}


def values(geo, model, sampling):
    cp, ct = BASE[geo]
    if model == "asm":
        return cp * ASM_FACTOR[0], ct * ASM_FACTOR[1]
    if sampling == "point":
        return cp * POINT_FACTOR[0], ct * POINT_FACTOR[1]
    return cp, ct


def case_name(geo, model, sampling):
    pattern = GEOMETRIES[geo][4]
    if pattern:
        return pattern.format(m=model, s=sampling)
    return f"20rev-{model}-v14" if sampling == "ring" else f"20rev-{model}-point-v14"


def fv_options_mg(radius, velocity, tsr):
    return ("turbine\n{\n    axialFlowTurbineALSourceCoeffs\n    {\n        elementType actuatorLineElement;\n"
            "        nElements 5;\n        meshFactor 1;\n        velocitySampleRadius 3.3;\n        nVelocitySamples 16;\n"
            f"        axis (0 1 0);\n        verticalDirection (0 0 1);\n        freeStreamVelocity (0 {velocity} 0);\n"
            f"        tipSpeedRatio {tsr};\n        rotorRadius {radius};\n"
            "        endEffects\n        {\n            active on;\n            endEffectsModel Glauert;\n"
            "            GlauertCoeffs\n            {\n                tipEffects off;\n"
            "                rootEffects on;\n            }\n        }\n"
            "        tipCorrection\n        {\n            active on;\n            model DagSorensen;\n        }\n"
            "        nearTipCorrection\n        {\n            active on;\n        }\n    }\n}\n")


def rpm_of(geo):
    _, radius, velocity, tsr, _ = GEOMETRIES[geo]
    return tsr * velocity / radius * 60.0 / (2.0 * math.pi)


def write_case(run: Path, geo, cp, ct, revs=REQUIRED, last_two=None, cq=0.06):
    """A synthetic case: ``revs`` revolutions of ROWS rows; ``last_two`` = (cp of rev n-1, cp of rev n)."""
    _, radius, velocity, tsr, _ = GEOMETRIES[geo]
    period = 60.0 / rpm_of(geo)
    lines = ["time,angle_deg,tsr,cp,cd,ct\n"]
    for rev in range(1, revs + 1):
        level = cp
        if last_two and rev == revs - 1:
            level = last_two[0]
        elif last_two and rev == revs:
            level = last_two[1]
        for k in range(1, ROWS + 1):
            frac = (rev - 1) + (k - 0.5) / ROWS
            lines.append(f"{period * frac:.6f},{360.0 * frac:.6f},{tsr},{level},{ct},{cq}\n")
    write(run / "postProcessing" / "turbines" / "0" / "turbine.csv", "".join(lines))
    write(run / "system" / "fvOptions", fv_options_mg(radius, velocity, tsr))
    case_dicts(run)


def build_multigeom(base: Path, pending_34_alm_point=True) -> dict:
    paths = build_data_root(base)
    iea22, iea34 = paths["iea22"], base / "iea34mw"
    runs_dirs = {"iea15": paths["root"] / "runs-v14", "iea22": iea22 / "runs-v14", "iea34": iea34 / "runs-v14"}
    for geo, runs in runs_dirs.items():
        for model in ("alm", "asm"):
            for sampling in ("ring", "point"):
                cp, ct = values(geo, model, sampling)
                revs = 3 if (pending_34_alm_point and (geo, model, sampling) == ("iea34", "alm", "point")) else REQUIRED
                write_case(runs / case_name(geo, model, sampling), geo, cp, ct, revs=revs)
    # references of the 22 and 3.4 MW rotors (the 15 MW ones are those of build_data_root)
    for root, ref, geo in ((iea22, REF22, "iea22"), (iea34, REF34, "iea34")):
        _, radius, velocity, tsr, _ = GEOMETRIES[geo]
        rpm = rpm_of(geo)
        for code, (cp_ad, ct_ad, cp, ct) in ref.items():
            metrics = {"U": velocity, "rpm": rpm, "pitch": 0.0, "cp": cp, "ct": ct, "cq": 0.05, "cp_ad": cp_ad, "ct_ad": ct_ad}
            where = (root / "analysis" / "bem-rated-metrics.json" if code == "bem"
                     else root / "runs" / f"iea{geo[3:]}mw-olaf-dp" / "metrics.json")
            write(where, json.dumps(metrics))
    write(iea34 / "analysis" / "ccblade-rated.json", json.dumps({
        "wind_speed_ms": GEOMETRIES["iea34"][2], "rotor_speed_rpm": rpm_of("iea34"),
        "published": {"cp": CCBLADE34["published"][0], "ct": CCBLADE34["published"][1]},
        "on_package_area": {"cp": CCBLADE34["on_package_area"][0], "ct": CCBLADE34["on_package_area"][1]}}))
    paths.update(iea34=iea34, runs=runs_dirs)
    return paths


def summary_of(out: Path) -> dict:
    return json.loads((out / "summary.json").read_text())


def dyn(geo):
    _, radius, velocity, _, _ = GEOMETRIES[geo]
    q = 0.5 * RHO * math.pi * radius**2 * velocity**2
    return q * velocity, q                      # power [W], thrust [N] normalisers


def pct(a, b):
    return 100.0 * (a - b) / b


def deviation(value, lo, hi):
    position = "above" if value > hi else "below" if value < lo else "inside"
    return f"{pct(value, hi):+.1f} to {pct(value, lo):+.1f} ({position})"


@pytest.fixture(scope="module")
def mg(tmp_path_factory):
    base = tmp_path_factory.mktemp("iea_multigeom")
    paths = build_multigeom(base)
    before = [tree_hash(paths[k]) for k in ("root", "iea22", "iea34")]
    out = base / "out"
    result = run_tool(paths, out)
    again = run_tool(paths, base / "out_again")
    return {"base": base, "paths": paths, "out": out, "result": result, "again": again, "before": before,
            "after": [tree_hash(paths[k]) for k in ("root", "iea22", "iea34")]}


def rotor_rows(out: Path):
    return {(r["turbine"], r["model"], r["sampling"]): r for r in table(out, "multigeom_rotor")}


def test_multigeom_rotor_table_lists_nine_distinct_runs_with_derived_power_and_thrust(mg):
    assert mg["result"].returncode == 0, mg["result"].stderr
    rows = rotor_rows(mg["out"])
    assert len(rows) == 9           # 3 rotors x (ALM ring, ALM point, ASM any sampling); the ASM ring and point are one run
    assert not any(key[1] == "ASM" and key[2] in ("ring", "point") for key in rows)
    for geo, (label, *_rest) in GEOMETRIES.items():
        p_dyn, q_dyn = dyn(geo)
        for model, sampling in (("ALM", "ring"), ("ALM", "point"), ("ASM", "any")):
            if (geo, model, sampling) == ("iea34", "ALM", "point"):
                continue
            cp, ct = values(geo, model.lower(), "ring" if sampling == "any" else sampling)
            row = rows[(label, model, sampling)]
            assert row["C_P"] == f"{cp:.4f}" and row["C_T"] == f"{ct:.4f}"
            assert row["P [MW]"] == f"{cp * p_dyn / 1e6:.2f}"
            assert row["T [MN]"] == f"{ct * q_dyn / 1e6:.3f}"


def test_multigeom_deviation_is_over_the_top_and_the_bottom_of_each_reference_interval(mg):
    rows = rotor_rows(mg["out"])
    summary = summary_of(mg["out"])["multigeom"]
    # IEA 22 MW: OLAF interval = reported and shaft-load coefficients at the CFD point
    cp, ct = values("iea22", "alm", "ring")
    row = rows[("IEA 22 MW", "ALM", "ring")]
    assert row["C_P vs OLAF [%]"] == deviation(cp, min(REF22["olaf"][0], REF22["olaf"][2]),
                                              max(REF22["olaf"][0], REF22["olaf"][2]))
    assert row["C_T vs OLAF [%]"] == deviation(ct, min(REF22["olaf"][1], REF22["olaf"][3]),
                                              max(REF22["olaf"][1], REF22["olaf"][3]))
    assert row["C_P vs BEM [%]"] == deviation(cp, min(REF22["bem"][0], REF22["bem"][2]),
                                             max(REF22["bem"][0], REF22["bem"][2]))
    entry = summary["iea22"]["cases"]["alm_ring"]
    assert entry["cp_vs_olaf_top_pct"] == pytest.approx(pct(cp, 0.4639), abs=1e-9)
    assert entry["cp_vs_olaf_bottom_pct"] == pytest.approx(pct(cp, 0.4560), abs=1e-9)
    assert entry["cp_position"] == "above"
    # IEA 3.4 MW: the BEM class holds the OpenFAST BEM and both CCBlade normalisations
    cp34, _ = values("iea34", "asm", "ring")
    bem = [0.4908, 0.4824, *CCBLADE34["published"][:1], CCBLADE34["on_package_area"][0]]
    assert rows[("IEA 3.4 MW", "ASM", "any")]["C_P vs BEM [%]"] == deviation(cp34, min(bem), max(bem))


def test_multigeom_fifteen_mw_intervals_are_those_of_the_existing_section(mg):
    summary = summary_of(mg["out"])
    olaf = summary["reference_interval"]["cp"]["olaf"]
    ref = summary["multigeom"]["iea15"]["references"]["olaf"]["cp"]
    assert (ref["lo"], ref["hi"]) == (olaf["lo"], olaf["hi"])
    ct_olaf = summary["reference_interval"]["ct"]["olaf"]
    ref_ct = summary["multigeom"]["iea15"]["references"]["olaf"]["ct"]
    assert (ref_ct["lo"], ref_ct["hi"]) == (ct_olaf["lo"], ct_olaf["hi"])
    cos3 = summary["reference_setup"]["cos3_tilt"]
    case = summary["multigeom"]["iea15"]["cases"]["alm_ring"]
    assert case["cp_tilt_adjusted_vs_olaf_pct"] == pytest.approx(
        pct(case["cp"] * cos3, summary["references"]["olaf"]["cp"]), abs=1e-9)
    # the off-point OpenFAST BEM of the 15 MW rotor is listed and never used (existing convention)
    refs = [r for r in table(mg["out"], "multigeom_references")
            if r["turbine"] == "IEA 15 MW" and r["reference"].startswith("OpenFAST BEM")]
    assert refs and all(r["used in interval"] == "no" for r in refs)


def test_fifteen_mw_ring_cases_are_compared_with_the_pair_without_the_near_tip_correction(mg):
    summary = summary_of(mg["out"])
    cases = summary["multigeom"]["iea15"]["cases"]
    for model in ("alm", "asm"):
        before, after = summary["long_runs"][f"t19_{model}"], cases[f"{model}_ring"]
        assert after["cp_vs_t19_pct"] == pytest.approx(pct(after["cp"], before["cp"]), abs=1e-9)
        assert after["ct_vs_t19_pct"] == pytest.approx(pct(after["ct"], before["ct"]), abs=1e-9)
        assert "cp_vs_t19_pct" not in cases[f"{model}_point"]       # the earlier pair was run with the ring only
    assert "cp_vs_t19_pct" not in summary["multigeom"]["iea22"]["cases"]["alm_ring"]


def test_multigeom_references_table_lists_every_value_with_its_provenance(mg):
    rows = table(mg["out"], "multigeom_references")
    mine = [r for r in rows if r["turbine"] == "IEA 22 MW"]
    assert {r["provenance"] for r in mine} == {"reported", "from rotor loads"}
    olaf = {r["provenance"]: r for r in mine if r["reference"].startswith("OLAF")}
    assert olaf["reported"]["C_P"] == "0.4639" and olaf["from rotor loads"]["C_P"] == "0.4560"
    assert all(r["used in interval"] == "yes" for r in mine)
    names34 = {r["reference"] for r in rows if r["turbine"] == "IEA 3.4 MW"}
    assert any(n.startswith("CCBlade") for n in names34) and any(n.startswith("OLAF") for n in names34)


def test_multigeom_pending_case_is_named_and_carries_no_number(mg):
    row = rotor_rows(mg["out"])[("IEA 3.4 MW", "ALM", "point")]
    cells = [v for k, v in row.items() if k not in ("turbine", "model", "sampling")]
    assert all(c.startswith("pending") for c in cells), cells
    cp, ct = values("iea34", "alm", "point")
    assert f"{cp:.4f}" not in "".join(row.values())
    entry = summary_of(mg["out"])["multigeom"]
    assert entry["pending"] == ["iea34/alm_point"] and entry["n_pending"] == 1
    assert entry["n_complete"] == 11 and entry["n_cases"] == 12
    case = entry["iea34"]["cases"]["alm_point"]
    assert case["status"] == "pending" and case["revs_done"] == 2 and "cp" not in case
    contrasts = {(r["turbine"], r["contrast"]): r for r in table(mg["out"], "multigeom_contrasts")}
    assert contrasts[("IEA 3.4 MW", "ALM: point over ring")]["C_P [%]"] == "pending"
    assert contrasts[("IEA 3.4 MW", "ASM over ALM, point sampling")]["C_T [%]"] == "pending"
    status = {r["dataset"]: r for r in table(mg["out"], "data_availability")}
    pending = [r for k, r in status.items() if "IEA 3.4 MW" in k and "ALM" in k and "point" in k]
    assert pending and pending[0]["status"] == "pending"
    assert "2 of 20" in pending[0]["detail"]
    assert (mg["out"] / "fig13_multigeom_rev_history.png").stat().st_size > 0
    assert (mg["out"] / "fig14_multigeom_rotor.png").stat().st_size > 0


def test_plain_rerun_fills_in_the_pending_case_when_it_finishes(tmp_path):
    paths = build_multigeom(tmp_path)
    first = tmp_path / "first"
    assert run_tool(paths, first).returncode == 0
    assert summary_of(first)["multigeom"]["n_pending"] == 1
    cp, ct = values("iea34", "alm", "point")
    write_case(paths["runs"]["iea34"] / "20rev-alm-point", "iea34", cp, ct, revs=REQUIRED)     # the job finishes
    second = tmp_path / "second"
    assert run_tool(paths, second).returncode == 0
    summary = summary_of(second)["multigeom"]
    assert summary["n_pending"] == 0 and summary["pending"] == [] and summary["n_complete"] == 12
    row = rotor_rows(second)[("IEA 3.4 MW", "ALM", "point")]
    p_dyn, q_dyn = dyn("iea34")
    assert row["C_P"] == f"{cp:.4f}" and row["P [MW]"] == f"{cp * p_dyn / 1e6:.2f}"
    contrasts = {(r["turbine"], r["contrast"]): r for r in table(second, "multigeom_contrasts")}
    ring_cp = values("iea34", "alm", "ring")[0]
    assert contrasts[("IEA 3.4 MW", "ALM: point over ring")]["C_P [%]"] == f"{pct(cp, ring_cp):+.2f}"


def test_a_case_that_is_not_on_disk_is_reported_missing(tmp_path):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    shutil.rmtree(paths["runs"]["iea22"] / "20rev-asm-point")
    out = tmp_path / "out"
    result = run_tool(paths, out)
    assert result.returncode == 0, result.stderr
    row = rotor_rows(out)[("IEA 22 MW", "ASM", "point")]
    assert row["C_P"] == "not on disk"
    assert "missing: IEA 22 MW, ASM, point sampling" in result.stdout
    summary = summary_of(out)["multigeom"]
    assert summary["iea22"]["cases"]["asm_point"]["status"] == "missing"
    assert summary["n_missing"] == 1 and summary["n_pending"] == 0


def test_contrasts_are_percent_differences_of_the_complete_cases(mg):
    rows = {(r["turbine"], r["contrast"]): r for r in table(mg["out"], "multigeom_contrasts")}
    cp_r, ct_r = values("iea22", "alm", "ring")
    cp_p, ct_p = values("iea22", "alm", "point")
    cp_a, ct_a = values("iea22", "asm", "ring")
    row = rows[("IEA 22 MW", "ALM: point over ring")]
    assert row["C_P [%]"] == f"{pct(cp_p, cp_r):+.2f}" and row["C_T [%]"] == f"{pct(ct_p, ct_r):+.2f}"
    assert rows[("IEA 22 MW", "ASM over ALM, ring sampling")]["C_P [%]"] == f"{pct(cp_a, cp_r):+.2f}"
    # the ASM does not read the velocity sampling: ring and point are one run, so no +0.00 contrast is listed
    assert not any(c == "ASM: point over ring" for _, c in rows)
    entry = summary_of(mg["out"])["multigeom"]["iea22"]["contrasts"]
    assert "asm_point_over_ring" not in entry
    assert entry["alm_point_over_ring"]["cp_pct"] == pytest.approx(pct(cp_p, cp_r), abs=1e-9)


def test_convergence_table_reports_drift_window_and_step(tmp_path):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    cp, ct = values("iea22", "alm", "ring")
    write_case(paths["runs"]["iea22"] / "20rev-alm-ring", "iea22", cp, ct, last_two=(0.50, 0.499))
    out = tmp_path / "out"
    assert run_tool(paths, out).returncode == 0
    rows = {(r["turbine"], r["model"], r["sampling"]): r for r in table(out, "multigeom_convergence")}
    row = rows[("IEA 22 MW", "ALM", "ring")]
    assert row["revs complete"] == "1-20" and row["window"] == "19-20"
    assert row["drift [%/rev]"] == f"{pct(0.499, 0.50):+.3f}"
    expected = 60.0 / rpm_of("iea22") / ROWS
    assert float(row["dt [s]"]) == pytest.approx(expected, rel=2e-3)
    assert row["steps/rev"] == str(ROWS)
    summary = summary_of(out)["multigeom"]["iea22"]["cases"]["alm_ring"]
    assert summary["revs"] == [19, 20]
    assert summary["cp"] == pytest.approx((0.50 + 0.499) / 2, abs=1e-9)
    assert summary["drift_pct_per_rev"] == pytest.approx(pct(0.499, 0.50), abs=1e-9)


def test_cases_table_names_each_directory_and_the_body_table_does_not(mg):
    rows = table(mg["out"], "multigeom_cases")
    dirs = {(r["turbine"], r["model"], r["sampling"]): r["run directory"] for r in rows}
    assert dirs[("IEA 15 MW", "ALM", "point")] == "20rev-alm-point-v14"
    assert dirs[("IEA 15 MW", "ASM", "any")] == "20rev-asm-v14, 20rev-asm-point-v14"
    assert dirs[("IEA 3.4 MW", "ASM", "any")] == "20rev-asm-ring, 20rev-asm-point"      # one row for the one ASM run
    assert ("IEA 3.4 MW", "ASM", "point") not in dirs
    body = (mg["out"] / "multigeom_rotor.md").read_text()
    assert "20rev-" not in body


def test_multigeom_reads_no_run_data_it_does_not_own_and_is_deterministic(mg):
    assert mg["after"] == mg["before"]
    assert mg["again"].returncode == 0
    for name in ("multigeom_rotor", "multigeom_references", "multigeom_contrasts", "multigeom_convergence",
                 "multigeom_cases"):
        assert (mg["out"] / f"{name}.md").read_bytes() == (mg["base"] / "out_again" / f"{name}.md").read_bytes()
    assert (mg["out"] / "summary.json").read_bytes() == (mg["base"] / "out_again" / "summary.json").read_bytes()


def test_no_runs_v14_directory_leaves_every_existing_output_unchanged(tmp_path):
    paths = build_data_root(tmp_path)
    out = tmp_path / "out"
    result = run_tool(paths, out)
    assert result.returncode == 0, result.stderr
    assert not list(out.glob("multigeom_*")) and not list(out.glob("fig13*")) and not list(out.glob("fig14*"))
    assert "multigeom" not in summary_of(out)
    assert not any("multigeom" in r["dataset"].lower() or "IEA 3.4" in r["dataset"]
                   for r in table(out, "data_availability"))


def test_explicit_v14_directory_that_does_not_exist_exits_2_and_writes_nothing(tmp_path):
    paths = build_multigeom(tmp_path)
    out = tmp_path / "out"
    result = run_tool(paths, out, "--v14-iea34", str(tmp_path / "typo"))
    assert result.returncode == 2
    assert "--v14-iea34" in result.stderr and "is not a directory" in result.stderr
    assert not out.exists()


def test_explicit_v14_options_replace_the_defaults(tmp_path):
    paths = build_multigeom(tmp_path, pending_34_alm_point=False)
    moved = tmp_path / "elsewhere"
    moved.mkdir()
    shutil.move(str(paths["runs"]["iea15"]), str(moved / "r15"))
    shutil.move(str(paths["runs"]["iea34"]), str(moved / "r34"))
    out = tmp_path / "out"
    result = run_tool(paths, out, "--v14-iea15", str(moved / "r15"), "--v14-iea34", str(moved / "r34"))
    assert result.returncode == 0, result.stderr
    assert summary_of(out)["multigeom"]["n_complete"] == 12


SECTION = ("keep me\n<!-- BEGIN table:multigeom_rotor|Table 3.12 -->\nSTALE\n<!-- END table:multigeom_rotor|Table 3.12 -->\n"
           "cp is <!-- BEGIN value:multigeom/iea22/cases/alm_ring/cp|.4f -->0<!-- END value:multigeom/iea22/cases/alm_ring/cp|.4f -->"
           " of <!-- BEGIN value:multigeom/n_complete|d -->0<!-- END value:multigeom/n_complete|d -->\n")


def test_update_section_fills_the_new_blocks_and_is_idempotent(mg, tmp_path):
    section = tmp_path / "s.md"
    section.write_text(SECTION, encoding="utf-8")
    out = tmp_path / "out"
    result = run_tool(mg["paths"], out, "--update-section", str(section))
    assert result.returncode == 0, result.stderr
    text = section.read_text(encoding="utf-8")
    assert "STALE" not in text and "**Table 3.12. " in text and "*Provenance: App. C.1.*" in text
    cp = values("iea22", "alm", "ring")[0]
    assert f"-->{cp:.4f}<!--" in text and "-->11<!--" in text
    assert run_tool(mg["paths"], tmp_path / "out2", "--update-section", str(section)).returncode == 0
    assert section.read_text(encoding="utf-8") == text


@pytest.mark.parametrize("bad, message", [
    ("<!-- BEGIN table:multigeom_nope -->\n<!-- END table:multigeom_nope -->\n", "multigeom_nope"),
    ("<!-- BEGIN value:multigeom/iea34/cases/alm_point/cp|.4f -->x<!-- END value:multigeom/iea34/cases/alm_point/cp|.4f -->\n",
     "multigeom/iea34/cases/alm_point/cp"),                 # a pending case has no value to quote
    ("<!-- BEGIN value:multigeom/iea99/cases/alm_ring/cp|.4f -->x<!-- END value:multigeom/iea99/cases/alm_ring/cp|.4f -->\n",
     "iea99"),
])
def test_unknown_multigeom_markers_exit_2_and_write_no_file(mg, tmp_path, bad, message):
    section = tmp_path / "s.md"
    text = "keep me\n<!-- BEGIN table:multigeom_rotor -->\nold\n<!-- END table:multigeom_rotor -->\n" + bad
    section.write_text(text, encoding="utf-8")
    result = run_tool(mg["paths"], tmp_path / "out", "--update-section", str(section))
    assert result.returncode == 2
    assert message in result.stderr
    assert section.read_text(encoding="utf-8") == text


def test_existing_tool_options_are_still_accepted(mg):
    help_text = subprocess.run([sys.executable, "-I", str(TOOL), "--help"], capture_output=True, text=True,
                               check=False).stdout
    for option in ("--data-root", "--out", "--t19-root", "--iea22-root", "--iea22-runs", "--store",
                   "--update-section", "--revs", "--v14-iea15", "--v14-iea22", "--v14-iea34", "--iea34-root",
                   "--iea34-runs"):
        assert option in help_text, option
