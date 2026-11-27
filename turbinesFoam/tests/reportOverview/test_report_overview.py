# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of ``validation/tools/report_overview.py``, the overview generator of the validation report (T22, S11).

The generator reads the outputs of the two section generators (``figures/phasevi`` and ``figures/iea``: ``summary.json``
and a few CSV tables), the tracked blade tables and, for the cost table only, the logs of the runs.  It writes the overview
figures and tables (X0 cost, X1 uncertainty budget, X2 validity map, X3 projection width against the chord) and owns every
number of README.md and of Section 4 through ``<!-- BEGIN table:NAME|Table 4.2 -->`` and
``<!-- BEGIN value:PATH|FMT -->`` blocks.

Every test builds synthetic inputs in a temporary directory and runs the script as a subprocess; the expected numbers are
recomputed here from the inputs (never copied from a real run).
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import stat
import subprocess
import sys
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[2] / "validation" / "tools" / "report_overview.py"
PNG = b"\x89PNG\r\n\x1a\n"

ROTORS = {
    # key: (name, radius, rpm, h, blade chords at r/R 0.3, 0.75, 0.9, 1.0)
    "iea34": ("IEA 3.4 MW", 65.0, 11.5, 1.0, (4.0, 2.0, 1.6, 0.7)),
    "iea15": ("IEA 15 MW", 120.0, 7.5, 1.9, (5.5, 3.0, 2.3, 0.5)),
    "iea22": ("IEA 22 MW", 140.0, 7.0, 2.2, (5.8, 2.8, 2.4, 0.6)),
}
TOP = {"iea34": (7.0, 20.0, 15.0), "iea15": (6.0, 17.0, 14.0), "iea22": (7.5, 15.0, 13.0)}   # ring, point, ASM over OLAF top
BOTTOM = {"iea34": (10.0, 23.0, 18.0), "iea15": (11.0, 22.0, 19.0), "iea22": (11.0, 18.0, 16.0)}
CT_TOP = {"iea34": (-1.0, 2.0, 1.0), "iea15": (-8.0, -5.0, -6.0), "iea22": (-0.5, 1.5, 0.5)}
CT_BOTTOM = {"iea34": (1.5, 4.5, 3.0), "iea15": (1.0, 4.0, 3.5), "iea22": (2.0, 4.0, 3.0)}
SPREAD = {"iea34": 9.8, "iea15": 15.0, "iea22": 12.0}
RPM_PV = 60.0


def write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1, sort_keys=True))


def write_csv(path: Path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def regime_block(n, within, mean, mean_abs, max_abs, lo, hi):
    return {"n": n, "within": within, "mean_error_pct": mean, "mean_abs_error_pct": mean_abs,
            "max_abs_error_pct": max_abs, "min_error_pct": lo, "max_error_pct": hi}


PV_HEADLINE = {
    "attached": {"power": regime_block(6, 6, -3.0, 3.0, 7.0, -7.0, -1.0), "thrust": regime_block(6, 5, -2.0, 3.0, 8.0, -8.0, 1.0),
                 "cn": {"n": 30, "within": 23}},
    "transitional": {"power": regime_block(6, 3, -9.0, 9.0, 14.0, -14.0, -4.0), "thrust": regime_block(6, 4, -7.0, 7.0, 12.0, -12.0, -1.0),
                     "cn": {"n": 30, "within": 12}},
    "stalled": {"power": regime_block(4, 0, -60.0, 60.0, 85.0, -85.0, -30.0), "thrust": regime_block(4, 0, -20.0, 20.0, 27.0, -27.0, -11.0),
                "cn": {"n": 20, "within": 5}},
}
PV_CASES = {"S5": (-4.0, -8.0), "H5": (-7.0, -7.0), "S8": (-10.8, -4.0), "S13": (-30.0, -11.0)}
PV_UNC = [("S", 5, "attached", 2, -4.0, 7.8, "yes", -8.0, 4.6, "no"),
          ("H", 5, "attached", 4, -7.0, 7.8, "yes", -7.0, 4.6, "yes"),
          ("S", 8, "transitional", 2, -10.8, 3.6, "no", -4.0, 1.7, "no"),
          ("S", 13, "stalled", 2, -30.0, 4.5, "no", -11.0, 0.8, "no")]
STATIONS = ("0.30", "0.47", "0.63", "0.80", "0.95")
CN_WITHIN = {"attached": (1, 6, 5, 4, 6), "transitional": (0, 0, 2, 6, 6)}      # c_n cases within the criterion, per station (6 cases each)
PV_CHORDS = [(0.30, 0.711), (0.47, 0.625), (0.63, 0.544), (0.80, 0.457), (0.95, 0.381)]
PV_H, PV_EPS = 0.3143, 0.6286
PV_CELLS = 1_000_000


def build_phasevi(root: Path, drop=()):
    summary = {
        "headline": PV_HEADLINE,
        "counts": {"independent_attached": 12, "cases": {"attached": 6, "transitional": 6, "stalled": 4}},
        "history": {"window_earlier_max_dp_pct": 0.09, "window_later_max_dp_pct": 0.04, "max_cp_range_pct": 0.13,
                    "window_legacy_max_dp_pct": 0.8},
        "windows": {"matrix_shift_max_pp": 1.6},
        "neartip": {"rev4_12_min_pp": -3.4, "rev4_12_max_pp": -2.2, "s5_production_minus_v13_pp": -3.9},
        "projection": {"asm_dp_rise_pp": 7.5},
        "asm_vs_alm": {"max_abs_power_pp": 0.42},
        "uncertainty": {
            "attached": {"power": {"repeatability_max_pct": 1.6, "blockage_pct": 7.7, "within_combined": 6, "n_combined": 6},
                         "thrust": {"repeatability_max_pct": 1.2, "blockage_pct": 4.6, "within_combined": 4, "n_combined": 6}},
            "sequence_difference": {"power_max_abs_pct": 5.0, "thrust_max_abs_pct": 3.1},
        },
        "cases": {name: {"dp_pct": dp, "dt_pct": dt} for name, (dp, dt) in PV_CASES.items()},
        "cn_stats": {regime: {st: {"n": 6, "within": w} for st, w in zip(STATIONS, WITHIN)} for regime, WITHIN in CN_WITHIN.items()},
    }
    for path in drop:
        node = summary
        *head, last = path.split("/")
        for token in head:
            node = node[token]
        del node[last]
    write_json(root / "summary.json", summary)
    write_csv(root / "table_uncertainty.csv",
              ["seq", "U [m/s]", "regime", "records", "dP ALM [%]", "P uncertainty (k=1) [%]", "|dP| within",
               "dT ALM [%]", "T uncertainty (k=1) [%]", "|dT| within"], PV_UNC)
    write_csv(root / "table_stations.csv",
              ["r/R", "r [m]", "chord [m]", "element twist [deg]", f"chord / cell size h (h = D/32 = {PV_H} m)",
               "projection width eps [m]", "eps / c", "ASM strip width c/5 over h"],
              [(rr, 5.0 * rr, c, -5.0, round(c / PV_H, 2), PV_EPS, round(PV_EPS / c, 2), 0.3) for rr, c in PV_CHORDS])
    write_csv(root / "table_setup.csv", ["item", "value"],
              [("background mesh cells (coarse, D/32)", f"{PV_CELLS:,}"), ("time step deltaT [s]", "0.001"),
               ("end time [s] / revolutions", "0.020 / 20.00")])


def case_block(rotor, index):
    cases = {}
    for k, name in enumerate(("alm_ring", "alm_point", "asm_ring", "asm_point")):
        slot = min(k, 2) if name != "asm_point" else 2
        cases[name] = {"status": "complete", "dir": f"20rev-{name.replace('_', '-')}",
                       "cp_vs_olaf_top_pct": TOP[rotor][slot], "cp_vs_olaf_bottom_pct": BOTTOM[rotor][slot],
                       "ct_vs_olaf_top_pct": CT_TOP[rotor][slot], "ct_vs_olaf_bottom_pct": CT_BOTTOM[rotor][slot],
                       "excess": {"cp_excess_over_spread": TOP[rotor][slot] / SPREAD[rotor]},
                       "window": {"cp": {"range_pct": 0.3 + 0.01 * index, "interval_pct": [-0.3, 0.3 + 0.01 * index]}}}
    if rotor == "iea15":
        cases["alm_ring"]["cp_vs_t19_pct"] = -0.2
    return cases


def build_iea(root: Path, blades: Path):
    multigeom = {"headline": {"alm_point_over_ring": {"cp_min_pct": 7.4, "cp_max_pct": 11.7},
                              "asm_over_alm_ring": {"cp_min_pct": 5.5, "cp_max_pct": 7.6},
                              "asm_over_alm_point": {"cp_min_pct": -4.0, "cp_max_pct": -1.8},
                              "alm_point": {"cp_top_min_pct": min(v[1] for v in TOP.values()),
                                            "cp_top_max_pct": max(v[1] for v in TOP.values()),
                                            "cp_bottom_min_pct": min(v[1] for v in BOTTOM.values()),
                                            "cp_bottom_max_pct": max(v[1] for v in BOTTOM.values()), "n_rotors": 3},
                              "alm_ring": {"cp_top_min_pct": min(v[0] for v in TOP.values()),
                                           "cp_top_max_pct": max(v[0] for v in TOP.values()),
                                           "cp_bottom_min_pct": min(v[0] for v in BOTTOM.values()),
                                           "cp_bottom_max_pct": max(v[0] for v in BOTTOM.values()), "n_rotors": 3},
                              "asm": {"cp_top_min_pct": min(v[2] for v in TOP.values()),
                                      "cp_top_max_pct": max(v[2] for v in TOP.values()),
                                      "cp_bottom_min_pct": min(v[2] for v in BOTTOM.values()),
                                      "cp_bottom_max_pct": max(v[2] for v in BOTTOM.values()), "n_rotors": 3}},
                 "n_distinct_runs": 9, "window_summary": {"cp_range_pct_max": 0.46, "cp_interval_pct_min": -0.43,
                                                          "cp_interval_pct_max": 0.46}}
    for index, (key, (name, radius, rpm, h, chords)) in enumerate(ROTORS.items()):
        eps = 2.0 * h
        multigeom[key] = {
            "cases": case_block(key, index),
            "rotor": {"R": radius, "rpm": rpm, "tsr": 8.0, "V": 10.0},
            "scaling": {"h_m": h, "chord": {"r075": chords[1], "r090": chords[2]},
                        "epsilon_over_chord": {"r075": eps / chords[1], "r090": eps / chords[2]}},
            "contrasts": {"alm_point_over_ring": {"cp_pct": 10.0 - index}, "asm_over_alm_ring": {"cp_pct": 7.0 - index},
                          "asm_over_alm_point": {"cp_pct": -2.0 - index}},
            "spread": {"cp": {"spread_pct": SPREAD[key], "olaf_width_pct": 2.0 + index, "bem_width_pct": 4.0}},
        }
    summary = {"configuration": {"iea": {"sampling_radius_over_epsilon": 3.3}}, "multigeom": multigeom, "mesh": {"step_pct": [-2.5, -0.9, -0.3]}, "timestep": {"direct_pct": -0.35},
               "long_runs": {"t19_alm": {"cp": 0.56}, "m3": {"cp": 0.54}},
               "pairs": {"ra_over_m3": {"cp_pct": 0.74}, "nac_on_over_nac_off": {"cp_pct": 0.27}}}
    write_json(root / "summary.json", summary)
    for key, (name, radius, rpm, h, chords) in ROTORS.items():
        stations = [(0.3, chords[0]), (0.75, chords[1]), (0.9, chords[2]), (1.0, chords[3])]
        path = blades / f"{key}mw" / "data" / f"{key}mw_blade.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# synthetic blade\nr_over_R,radius_m,span_m,chord_m,twist_deg\n"
                        + "".join(f"{rr},{rr * radius},0,{c},0\n" for rr, c in stations))


def build(tmp_path, drop_pv=()):
    pv, iea, blades = tmp_path / "pv", tmp_path / "iea", tmp_path / "validation"
    build_phasevi(pv, drop_pv)
    build_iea(iea, blades)
    blade_args = []
    for key in ROTORS:
        blade_args += ["--blade-table", f"{key}={blades / f'{key}mw' / 'data' / f'{key}mw_blade.csv'}"]
    return pv, iea, blade_args


def run(tmp_path, *extra, drop_pv=(), out=None, with_blades=True, figures=False, after_build=None):
    pv, iea, blade_args = build(tmp_path, drop_pv)
    if after_build:
        after_build(tmp_path)
    out = out or tmp_path / "out"
    cmd = [sys.executable, str(TOOL), "--phasevi-dir", str(pv), "--iea-dir", str(iea), "--out", str(out)]
    if not figures:
        cmd.append("--tables-only")
    if with_blades:
        cmd += blade_args
    cmd += [str(x) for x in extra]
    done = subprocess.run(cmd, capture_output=True, text=True)
    return done, out


def read_csv(path: Path):
    with path.open(newline="") as fh:
        return list(csv.DictReader(fh))


def summary_of(out: Path):
    return json.loads((out / "summary.json").read_text())


def tree_hash(root: Path):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.iterdir()) if p.is_file()}


# ---------------------------------------------------------------------------------------------- outputs and determinism

def test_tables_only_writes_no_figure(tmp_path):
    done, out = run(tmp_path)
    assert done.returncode == 0, done.stderr
    assert (out / "budget.md").is_file() and (out / "summary.json").is_file()
    assert not list(out.glob("*.png"))


def test_outputs_exist_and_figures_are_png(tmp_path):
    done, out = run(tmp_path, figures=True)
    assert done.returncode == 0, done.stderr
    for name in ("budget", "validity_phasevi", "validity_iea", "scaling_regimes", "regime_summary"):
        assert (out / f"{name}.md").is_file() and (out / f"{name}.csv").is_file(), name
    for name in ("fig_budget", "fig_validity_map", "fig_epsilon_resolution"):
        assert (out / f"{name}.png").read_bytes().startswith(PNG), name
    assert "overview" in summary_of(out)


def test_two_runs_give_identical_bytes(tmp_path):
    done, out = run(tmp_path, figures=True)
    assert done.returncode == 0, done.stderr
    first = tree_hash(out)
    done = subprocess.run([sys.executable, str(TOOL), "--phasevi-dir", str(tmp_path / "pv"), "--iea-dir", str(tmp_path / "iea"),
                           "--out", str(out)] + [a for key in ROTORS for a in
                                                 ("--blade-table", f"{key}={tmp_path / 'validation' / f'{key}mw' / 'data' / f'{key}mw_blade.csv'}")],
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert tree_hash(out) == first


def test_the_inputs_are_not_modified(tmp_path):
    pv, iea, _ = build(tmp_path)
    before = (tree_hash(pv), tree_hash(iea))
    done, _ = run(tmp_path)
    assert done.returncode == 0, done.stderr
    assert (tree_hash(pv), tree_hash(iea)) == before


def test_missing_input_directory_exits_2(tmp_path):
    done = subprocess.run([sys.executable, str(TOOL), "--phasevi-dir", str(tmp_path / "none"), "--iea-dir", str(tmp_path / "none2"),
                           "--out", str(tmp_path / "out")], capture_output=True, text=True)
    assert done.returncode == 2
    assert "none" in done.stderr


# ---------------------------------------------------------------------------------------------------- X1 budget

def budget(out: Path):
    return {row["id"]: row for row in read_csv(out / "budget.csv")}


def test_budget_magnitudes_are_derived_from_the_summaries(tmp_path):
    done, out = run(tmp_path)
    assert done.returncode == 0, done.stderr
    rows = budget(out)
    magnitude = lambda key: float(rows[key]["magnitude"])
    assert magnitude("pv_window") == pytest.approx(max(0.09, 0.04))
    assert magnitude("pv_window_shift") == pytest.approx(1.6)
    assert magnitude("pv_epsilon") == pytest.approx(7.5)
    assert magnitude("pv_fcl") == pytest.approx(max(abs(-3.4), abs(-2.2), abs(-3.9)))
    assert magnitude("pv_asm_alm") == pytest.approx(0.42)
    assert magnitude("pv_repeatability") == pytest.approx(1.6)
    assert magnitude("pv_blockage") == pytest.approx(7.7)
    assert magnitude("pv_sequence") == pytest.approx(5.0)
    assert magnitude("iea_window") == pytest.approx(0.46)
    assert magnitude("iea_mesh") == pytest.approx(0.3)
    assert magnitude("iea_timestep") == pytest.approx(0.35)
    assert magnitude("iea_tip") == pytest.approx((0.56 / 0.54 - 1.0) * 100.0, rel=1e-3)
    assert magnitude("iea_fcl") == pytest.approx(0.2)
    assert magnitude("iea_sampling") == pytest.approx(11.7)
    assert magnitude("iea_asm_ring") == pytest.approx(7.6)
    assert magnitude("iea_asm_point") == pytest.approx(4.0)
    assert magnitude("iea_ra") == pytest.approx(0.74)
    assert magnitude("iea_reference_spread") == pytest.approx(max(SPREAD.values()))
    assert {r["group"] for r in rows.values()} == {"numerical", "modelling", "experimental", "reference"}


def test_budget_lists_what_was_not_assessed_without_a_number(tmp_path):
    done, out = run(tmp_path)
    rows = budget(out)
    for key in ("pv_mesh", "pv_timestep"):
        assert rows[key]["magnitude"] == ""
        assert "not assessed" in rows[key]["basis"]


def test_projection_width_is_a_numerical_term_listed_with_the_numerical_group(tmp_path):
    """D7: the projection width is a numerical term (§2.7, §4.6), not a modelling choice; groups stay contiguous."""
    done, out = run(tmp_path)
    assert done.returncode == 0, done.stderr
    rows = list(read_csv(out / "budget.csv"))
    assert {r["id"]: r["group"] for r in rows}["pv_epsilon"] == "numerical"
    pv_groups = [r["group"] for r in rows if r["scope"] == "Phase VI"]
    changes = [g for i, g in enumerate(pv_groups) if i == 0 or g != pv_groups[i - 1]]
    assert len(changes) == len(set(changes)), f"a group is split in the Phase VI rows: {pv_groups}"


def test_budget_row_with_a_missing_input_is_n_a_and_never_invented(tmp_path):
    done, out = run(tmp_path, drop_pv=("projection/asm_dp_rise_pp",))
    assert done.returncode == 0, done.stderr
    row = budget(out)["pv_epsilon"]
    assert row["magnitude"] == ""
    assert "missing" in row["basis"]
    assert "pv_epsilon" in done.stdout or "projection/asm_dp_rise_pp" in done.stdout


def test_budget_is_read_against_the_criterion(tmp_path):
    done, out = run(tmp_path)
    text = (out / "budget.md").read_text()
    assert "10 %" in text
    ratio = float(budget(out)["pv_blockage"]["fraction_of_criterion"])
    assert ratio == pytest.approx(0.77)


# --------------------------------------------------------------------------------------------- validity tables (X2)

def test_validity_phasevi_counts_and_means_by_regime(tmp_path):
    done, out = run(tmp_path)
    rows = {r["regime"]: r for r in read_csv(out / "validity_phasevi.csv")}
    assert set(rows) == {"attached", "transitional", "stalled"}
    assert rows["attached"]["speeds [m/s]"] == "5"
    assert rows["attached"]["power within"] == "6 of 6"
    assert rows["attached"]["thrust within"] == "5 of 6"
    assert float(rows["attached"]["mean power error [%]"]) == pytest.approx(-3.0)
    assert rows["transitional"]["power within"] == "3 of 6"
    assert rows["stalled"]["power within"] == "0 of 4"
    assert rows["stalled"]["verdict"] == "outside"
    assert rows["attached"]["verdict"] == "partly within"          # thrust 5 of 6


def test_validity_iea_has_nine_rows_in_ascending_rotor_order(tmp_path):
    done, out = run(tmp_path)
    rows = read_csv(out / "validity_iea.csv")
    assert [r["turbine"] for r in rows] == [ROTORS[k][0] for k in ("iea34", "iea15", "iea22") for _ in range(3)]
    assert [r["model"] for r in rows[:3]] == ["ALM, ring sampling", "ALM, point sampling (production)", "ASM (any sampling)"]
    ring15 = rows[3]
    assert float(ring15["C_P over OLAF top [%]"]) == pytest.approx(TOP["iea15"][0])
    assert float(ring15["C_P over OLAF bottom [%]"]) == pytest.approx(BOTTOM["iea15"][0])
    assert ring15["C_T against the OLAF interval"] == "inside"         # top -8.0 % (below the top), bottom +1.0 % (above the bottom)
    point34 = rows[1]
    assert point34["C_T against the OLAF interval"] == "above"         # top +2.0 %
    assert float(rows[0]["C_P over the reference spread"]) == pytest.approx(TOP["iea34"][0] / SPREAD["iea34"], abs=0.01)


def test_validity_iea_asm_row_is_one_run_whatever_the_sampling(tmp_path):
    done, out = run(tmp_path)
    rows = read_csv(out / "validity_iea.csv")
    for first in (2, 5, 8):
        assert rows[first]["model"] == "ASM (any sampling)"
        assert float(rows[first]["C_P over OLAF top [%]"]) == pytest.approx(list(TOP.values())[first // 3][2])


def test_validity_iea_caption_does_not_call_the_ring_rows_the_production_definition(tmp_path):
    """D1 of the review: only point sampling is the production definition; ring sampling is the IEA sampling."""
    done, out = run(tmp_path)
    caption = (out / "validity_iea.md").read_text().splitlines()[0]
    assert "production definition, 20 revolutions" not in caption
    assert "point sampling" in caption and "ring sampling" in caption and "near-tip correction" in caption


def test_regime_summary_rows_come_from_the_headline_counts(tmp_path):
    done, out = run(tmp_path)
    text = (out / "regime_summary.md").read_text()
    assert "6 of 6" in text and "0 of 4" in text and "3 of 6" in text
    assert f"{min(v[1] for v in TOP.values()):.1f}" in text and f"{max(v[1] for v in TOP.values()):.1f}" in text


def edit_iea_summary(tmp_path, edit):
    path = tmp_path / "iea" / "summary.json"
    data = json.loads(path.read_text())
    edit(data["multigeom"]["headline"])
    path.write_text(json.dumps(data))


def regime_rows(out: Path):
    return {r["regime and quantity"]: r for r in read_csv(out / "regime_summary.csv") if r["regime and quantity"].startswith("IEA")}


def test_regime_summary_iea_verdicts_are_derived_from_the_range_sign(tmp_path):
    done, out = run(tmp_path)
    assert done.returncode == 0, done.stderr
    rows = regime_rows(out)
    assert len(rows) == 3
    assert {r["verdict"] for r in rows.values()} == {"above"}                    # every rotor over the top of the interval
    assert "missing" not in done.stdout


@pytest.mark.parametrize("top,bottom,verdict", [
    ((-6.0, -1.0), (-4.0, -0.5), "below"),            # every rotor under the bottom of the interval
    ((-3.0, 0.0), (0.5, 4.0), "inside"),               # every rotor between the bottom and the top
    ((-3.0, 5.0), (0.5, 9.0), "mixed"),                # rotors on both sides
])
def test_regime_summary_iea_verdict_below_inside_and_mixed(tmp_path, top, bottom, verdict):
    def edit(head):
        for slot in ("alm_point", "alm_ring", "asm"):
            head[slot].update({"cp_top_min_pct": top[0], "cp_top_max_pct": top[1],
                               "cp_bottom_min_pct": bottom[0], "cp_bottom_max_pct": bottom[1]})
    done, out = run(tmp_path, after_build=lambda t: edit_iea_summary(t, edit))
    assert done.returncode == 0, done.stderr
    assert {r["verdict"] for r in regime_rows(out).values()} == {verdict}


def test_regime_summary_iea_row_with_a_missing_key_is_n_a_with_a_note(tmp_path):
    done, out = run(tmp_path, after_build=lambda t: edit_iea_summary(t, lambda head: head.pop("asm")))
    assert done.returncode == 0, done.stderr
    row = regime_rows(out)["IEA 3.4, 15, 22 MW, power, ASM (any sampling)"]
    assert row["verdict"] == "n/a"
    assert "n/a to n/a" not in row["result"] and "n/a" in row["result"]
    assert "missing: IEA headline of the ASM" in done.stdout
    others = [r["verdict"] for k, r in regime_rows(out).items() if "ASM" not in k]
    assert others == ["above", "above"]                                          # the other rows are unaffected


def test_regime_summary_iea_row_without_the_bottom_range_is_n_a(tmp_path):
    """Above needs only the top; any other position needs the bottom of the interval, never assumed."""
    def edit(head):
        head["alm_ring"].update({"cp_top_min_pct": -3.0, "cp_top_max_pct": 1.0})
        del head["alm_ring"]["cp_bottom_min_pct"]
    done, out = run(tmp_path, after_build=lambda t: edit_iea_summary(t, edit))
    assert regime_rows(out)["IEA 3.4, 15, 22 MW, power, ALM ring sampling"]["verdict"] == "n/a"
    assert "missing: IEA headline of the ALM ring" in done.stdout


def test_overview_summary_scalars(tmp_path):
    done, out = run(tmp_path)
    ov = summary_of(out)["overview"]
    assert ov["validity"]["pv_attached_within"] == 6 + 5
    assert ov["validity"]["pv_attached_n"] == 12
    assert ov["budget"]["pv_blockage"]["magnitude"] == pytest.approx(7.7)


def test_asm_breach_rotors_are_derived_from_the_per_rotor_contrasts(tmp_path):
    # fixture: ASM over point-sampling ALM -2.0/-3.0/-4.0 %, over ring-sampling ALM 7.0/6.0/5.0 % (3.4/15/22 MW)
    done, out = run(tmp_path)
    assert done.returncode == 0, done.stderr
    breach = summary_of(out)["overview"]["asm_breach"]
    assert breach["criterion_pct"] == 3.0
    assert breach["point_rotors"] == "22 MW"                       # |-3.0| is on the criterion, not beyond it
    assert breach["ring_rotors"] == "3.4 MW, 15 MW, 22 MW"
    assert (breach["n_point"], breach["n_ring"]) == (1, 3)


def test_asm_breach_follows_the_data_and_a_missing_contrast_is_a_note(tmp_path):
    def edit(t):
        path = t / "iea" / "summary.json"
        data = json.loads(path.read_text())
        data["multigeom"]["iea34"]["contrasts"]["asm_over_alm_point"]["cp_pct"] = -4.0
        data["multigeom"]["iea22"]["contrasts"]["asm_over_alm_point"]["cp_pct"] = -1.8
        del data["multigeom"]["iea15"]["contrasts"]["asm_over_alm_ring"]
        path.write_text(json.dumps(data))
    done, out = run(tmp_path, after_build=edit)
    assert done.returncode == 0, done.stderr
    breach = summary_of(out)["overview"]["asm_breach"]
    assert breach["point_rotors"] == "3.4 MW"
    assert breach["ring_rotors"] == "3.4 MW, 22 MW"
    assert "multigeom/iea15/contrasts/asm_over_alm_ring/cp_pct" in done.stdout


def test_normal_force_counts_by_station_for_attached_and_5_to_10_m_s(tmp_path):
    done, out = run(tmp_path)
    v = summary_of(out)["overview"]["validity"]
    for index, tag in enumerate(("r030", "r047", "r063", "r080", "r095")):
        assert v["cn_attached"][tag] == {"within": CN_WITHIN["attached"][index], "n": 6}
        assert v["cn_5_10"][tag] == {"within": CN_WITHIN["attached"][index] + CN_WITHIN["transitional"][index], "n": 12}


def test_thrust_position_ranges_and_excess_counts_over_the_rotors(tmp_path):
    done, out = run(tmp_path)
    v = summary_of(out)["overview"]["validity"]
    for slot, tag in ((0, "ring"), (1, "point"), (2, "asm")):
        assert v[f"ct_top_{tag}_min"] == pytest.approx(min(CT_TOP[k][slot] for k in ROTORS))
        assert v[f"ct_top_{tag}_max"] == pytest.approx(max(CT_TOP[k][slot] for k in ROTORS))
    ratio = lambda k, slot: TOP[k][slot] / SPREAD[k]
    assert v["excess_over_spread_ring_n"] == sum(ratio(k, 0) > 1.0 for k in ROTORS)
    assert v["excess_over_spread_point_n"] == sum(ratio(k, 1) > 1.0 for k in ROTORS)
    assert v["excess_over_spread_n_rotors"] == 3


# --------------------------------------------------------------------------------------------- X3 width against chord

def test_scaling_regimes_from_blade_tables_and_epsilon(tmp_path):
    done, out = run(tmp_path)
    assert done.returncode == 0, done.stderr
    ov = summary_of(out)["overview"]["scaling"]
    # Phase VI: stations table
    pv_eps_c = [PV_EPS / c for _, c in PV_CHORDS]
    assert ov["pv"]["eps_over_c_min"] == pytest.approx(min(pv_eps_c), abs=0.01)
    assert ov["pv"]["eps_over_c_max"] == pytest.approx(max(pv_eps_c), abs=0.01)
    assert ov["pv"]["eps_over_h"] == pytest.approx(PV_EPS / PV_H, abs=0.01)
    # IEA: epsilon = (eps/c at r/R 0.75) x (chord there) = 2 h, taken from the generator output; blade table gives the range
    for key, (name, radius, rpm, h, chords) in ROTORS.items():
        eps = 2.0 * h
        in_range = chords[:3]                                  # r/R 0.3, 0.75, 0.9; the tip chord is reported separately
        assert ov[key]["epsilon_m"] == pytest.approx(eps)
        assert ov[key]["eps_over_h"] == pytest.approx(2.0)
        assert ov[key]["eps_over_c_min"] == pytest.approx(eps / max(in_range), abs=0.01)
        assert ov[key]["eps_over_c_max"] == pytest.approx(eps / min(in_range), abs=0.01)
        assert ov[key]["eps_over_c_tip"] == pytest.approx(eps / chords[3], abs=0.01)
        assert ov[key]["chord_cells_max"] == pytest.approx(max(in_range) / h, abs=0.01)
        assert ov[key]["chord_cells_min"] == pytest.approx(min(in_range) / h, abs=0.01)


def blade_table_after(tmp_path, key, text):
    def write(root):
        (root / "validation" / f"{key}mw" / "data" / f"{key}mw_blade.csv").write_text(text)
    return write


@pytest.mark.parametrize("body", [
    "r_over_R,radius_m,span_m,chord_m,twist_deg\n0.3,19.5,0,4.0,0\nnot-a-number,40,0,2.0,0\n",      # unparsable value
    "r_over_R,radius_m,span_m,chord_m,twist_deg\n0.3,19.5\n",                                          # ragged row
    "r_over_R,radius_m,span_m,chord_m,twist_deg\n0.01,0.5,0,4.0,0\n0.99,60,0,0.5,0\n",                 # no station in r/R 0.30-0.95
])
def test_an_unusable_blade_table_is_a_missing_note_and_not_a_traceback(tmp_path, body):
    done, out = run(tmp_path, after_build=blade_table_after(tmp_path, "iea15", "# synthetic\n" + body))
    assert done.returncode == 0, done.stderr
    assert "Traceback" not in done.stderr
    assert "missing: blade table of IEA 15 MW" in done.stdout
    ov = summary_of(out)["overview"]["scaling"]["iea15"]                       # the two radii of the scaling table take over
    eps = 2.0 * 1.9
    assert ov["eps_over_c_min"] == pytest.approx(eps / 3.0, abs=0.01) and "eps_over_c_tip" not in ov
    assert "iea34" in summary_of(out)["overview"]["scaling"]                   # the other rotors are unaffected


def test_a_usable_blade_table_adds_no_note(tmp_path):
    done, out = run(tmp_path)
    assert "blade table" not in done.stdout


def test_ring_radius_is_the_sampling_factor_times_epsilon(tmp_path):
    done, out = run(tmp_path)
    ov = summary_of(out)["overview"]["scaling"]
    for key, (name, radius, rpm, h, chords) in ROTORS.items():
        assert ov[key]["ring_radius_m"] == pytest.approx(3.3 * 2.0 * h)


def test_scaling_table_has_one_row_for_phase_vi_and_one_per_rotor(tmp_path):
    done, out = run(tmp_path)
    rows = read_csv(out / "scaling_regimes.csv")
    assert [r["case"] for r in rows] == ["Phase VI (production definition)"] + [ROTORS[k][0] for k in ("iea34", "iea15", "iea22")]


def test_without_blade_tables_the_range_is_taken_from_the_two_radii_of_the_scaling_table(tmp_path):
    absent = [a for key in ROTORS for a in ("--blade-table", f"{key}={tmp_path / 'no-such-blade-table.csv'}")]
    done, out = run(tmp_path, *absent, with_blades=False)
    assert done.returncode == 0, done.stderr
    ov = summary_of(out)["overview"]["scaling"]["iea15"]
    eps = 2.0 * 1.9
    assert ov["eps_over_c_min"] == pytest.approx(eps / 3.0, abs=0.01)
    assert ov["eps_over_c_max"] == pytest.approx(eps / 2.3, abs=0.01)
    assert "eps_over_c_tip" not in ov


# ------------------------------------------------------------------------------------------------------- X0 cost

def pimple_log(steps, dt, nprocs, clock_per_step):
    lines = ["Exec   : pimpleFoam -parallel", f"nProcs : {nprocs}", "Starting time loop", ""]
    for i in range(1, steps + 1):
        lines += [f"Time = {round(i * dt, 6):g}", "", f"ExecutionTime = {i * clock_per_step:.2f} s  ClockTime = {int(i * clock_per_step)} s", ""]
    return "\n".join(lines) + "\n"


def decompose_log(cells, nprocs):
    return "".join(f"Processor {i}\n    Number of cells = {cells // nprocs}\n" for i in range(nprocs))


def make_runs(tmp_path):
    pv_runs = tmp_path / "pvruns"
    for name, ranks, per_step in (("alm-U5-coarse-seqS-m20-r20", 10, 2.0), ("alm-U6-coarse-seqS-m20-r20", 10, 4.0),
                                  ("asm-U5-coarse-seqS-m20-r20", 10, 3.0), ("asm-mesh-U5-coarse-seqS-m20-r20", 10, 99.0)):
        d = pv_runs / name
        d.mkdir(parents=True)
        (d / "log.pimpleFoam").write_text(pimple_log(20, 0.001, ranks, per_step))
        (d / "log.decomposePar").write_text(decompose_log(PV_CELLS, ranks))
    iea_roots = {}
    for key in ROTORS:
        root = tmp_path / f"{key}-runs"
        for name in ("alm_ring", "alm_point", "asm_ring", "asm_point"):
            d = root / f"20rev-{name.replace('_', '-')}"
            d.mkdir(parents=True)
            (d / "log.pimpleFoam").write_text(pimple_log(200, 0.1, 96, 1.5))      # 20 s at 60 rpm in test_rpm below
            (d / "log.decomposePar").write_text(decompose_log(3_000_000, 96))
        iea_roots[key] = root
    olaf = tmp_path / "olaf.log"
    olaf.write_text("  Total Real Time:       1.0 hours\n  Total CPU Time:        1.0 hours\n  Simulated Time:        20 seconds\n")
    return pv_runs, iea_roots, olaf


def run_with_cost(tmp_path, out=None):
    pv_runs, iea_roots, olaf = make_runs(tmp_path)
    args = ["--phasevi-runs", pv_runs, "--olaf-log", f"iea15={olaf}"]
    for key, root in iea_roots.items():
        args += ["--iea-runs", f"{key}={root}"]
    return run(tmp_path, *args, out=out)


def force_rpm(tmp_path):
    """The synthetic rotors turn at 60 rpm so that 20 s of simulated time is 20 revolutions."""
    path = tmp_path / "iea" / "summary.json"
    data = json.loads(path.read_text())
    for key in ROTORS:
        data["multigeom"][key]["rotor"]["rpm"] = 60.0
    path.write_text(json.dumps(data))


def test_cost_per_revolution_of_phase_vi_and_iea_runs(tmp_path):
    build(tmp_path)
    force_rpm(tmp_path)
    pv_runs, iea_roots, olaf = make_runs(tmp_path)
    args = ["--phasevi-runs", pv_runs, "--olaf-log", f"iea15={olaf}"]
    for key, root in iea_roots.items():
        args += ["--iea-runs", f"{key}={root}"]
    out = tmp_path / "out"
    cmd = [sys.executable, str(TOOL), "--phasevi-dir", str(tmp_path / "pv"), "--iea-dir", str(tmp_path / "iea"), "--out", str(out)]
    cmd += [str(a) for a in args]
    done = subprocess.run(cmd, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    ov = summary_of(out)["overview"]["cost"]
    # Phase VI: 20 steps of 1 ms = 0.020 s = 20 revolutions (setup table: 0.020 s / 20.00 rev); core-h/rev = clock x ranks / 3600 / 20
    alm = [(20 * 2.0 * 10 / 3600 / 20), (20 * 4.0 * 10 / 3600 / 20)]
    assert ov["pv"]["alm"]["n_runs"] == 2
    assert ov["pv"]["alm"]["core_h_per_rev_median"] == pytest.approx(sum(alm) / 2)
    assert ov["pv"]["alm"]["core_h_per_rev_min"] == pytest.approx(min(alm))
    assert ov["pv"]["alm"]["core_h_total"] == pytest.approx(sum(alm) * 20)      # core-h per revolution x 20 revolutions, summed over the runs
    assert ov["pv"]["asm"]["n_runs"] == 1                                # asm-mesh is out of scope and never read
    assert ov["pv"]["asm"]["core_h_per_rev_median"] == pytest.approx(20 * 3.0 * 10 / 3600 / 20)
    # IEA: 200 steps x 1.5 s on 96 ranks, 20 revolutions (200 steps of 0.1 s at 60 rpm)
    assert ov["iea15"]["alm_ring"]["core_h_per_rev"] == pytest.approx(200 * 1.5 * 96 / 3600 / 20)
    assert ov["iea15"]["alm_ring"]["cells"] == 3_000_000
    # OpenFAST OLAF: 1 h CPU for 20 revolutions, one core
    assert ov["olaf"]["iea15"]["core_h_per_rev"] == pytest.approx(1.0 / 20)
    assert ov["pv"]["asm_over_alm_median"] == pytest.approx((20 * 3.0 * 10 / 3600 / 20) / (sum(alm) / 2))
    rows = read_csv(out / "run_cost.csv")
    assert not any("asm-mesh" in r["run"] for r in rows)
    assert (out / "cost.md").is_file() and (out / "fig_cost.png").read_bytes().startswith(PNG)


def test_cost_ratio_of_the_production_alm_to_the_olaf_run(tmp_path):
    build(tmp_path)
    force_rpm(tmp_path)
    pv_runs, iea_roots, olaf = make_runs(tmp_path)
    out = tmp_path / "out"
    cmd = [sys.executable, str(TOOL), "--phasevi-dir", str(tmp_path / "pv"), "--iea-dir", str(tmp_path / "iea"), "--out", str(out),
           "--phasevi-runs", str(pv_runs), "--olaf-log", f"iea15={olaf}"]
    for key, root in iea_roots.items():
        cmd += ["--iea-runs", f"{key}={root}"]
    done = subprocess.run(cmd, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    ratio = summary_of(out)["overview"]["cost"]["alm_point_over_olaf"]
    # point-sampling ALM: 200 steps x 1.5 s x 96 ranks / 3600 / 20 rev = 0.4 core-h per revolution; OLAF 1 h / 20 rev = 0.05
    assert ratio["iea15"] == pytest.approx(8.0)
    assert ratio["min"] == pytest.approx(8.0) and ratio["max"] == pytest.approx(8.0)
    assert "iea34" not in ratio                                           # no OLAF log for that rotor: not invented


def test_without_run_logs_the_cost_is_not_computed_and_not_invented(tmp_path):
    done, out = run(tmp_path)
    assert done.returncode == 0, done.stderr
    assert not (out / "cost.md").exists()
    assert "cost" not in summary_of(out)["overview"]
    assert "run logs" in done.stdout


def test_an_earlier_run_cost_record_is_reused_when_no_logs_are_given(tmp_path):
    build(tmp_path)
    force_rpm(tmp_path)
    pv_runs, iea_roots, olaf = make_runs(tmp_path)
    out = tmp_path / "out"
    base = [sys.executable, str(TOOL), "--phasevi-dir", str(tmp_path / "pv"), "--iea-dir", str(tmp_path / "iea"), "--out", str(out)]
    args = ["--phasevi-runs", str(pv_runs)] + [a for k, r in iea_roots.items() for a in ("--iea-runs", f"{k}={r}")]
    done = subprocess.run(base + args, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    first = (summary_of(out)["overview"]["cost"], (out / "cost.md").read_text())
    done = subprocess.run(base, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert (summary_of(out)["overview"]["cost"], (out / "cost.md").read_text()) == first


def cost_command(tmp_path, out, *args):
    cmd = [sys.executable, str(TOOL), "--phasevi-dir", str(tmp_path / "pv"), "--iea-dir", str(tmp_path / "iea"), "--out", str(out),
           "--tables-only"] + [str(a) for a in args]
    return subprocess.run(cmd, capture_output=True, text=True)


def full_cost_args(tmp_path):
    pv_runs, iea_roots, olaf = make_runs(tmp_path)
    args = ["--phasevi-runs", pv_runs, "--olaf-log", f"iea15={olaf}"]
    for key, root in iea_roots.items():
        args += ["--iea-runs", f"{key}={root}"]
    return args, pv_runs


def cost_snapshot(out):
    return {name: (out / name).read_bytes() for name in ("run_cost.csv", "cost.md", "summary.json")}


def test_a_mistyped_log_directory_keeps_the_earlier_cost_record(tmp_path):
    build(tmp_path)
    force_rpm(tmp_path)
    args, _ = full_cost_args(tmp_path)
    out = tmp_path / "out"
    assert cost_command(tmp_path, out, *args).returncode == 0
    before = cost_snapshot(out)
    rows = read_csv(out / "run_cost.csv")
    assert {r["kind"] for r in rows} == {"pv", "iea", "olaf"}
    done = cost_command(tmp_path, out, "--phasevi-runs", tmp_path / "no-such-dir", "--iea-runs", f"iea15={tmp_path / 'nowhere'}",
                        "--olaf-log", f"iea15={tmp_path / 'no.log'}")
    assert done.returncode == 0, done.stderr
    assert (out / "run_cost.csv").read_bytes() == before["run_cost.csv"]
    assert (out / "cost.md").read_bytes() == before["cost.md"]
    assert summary_of(out)["overview"]["cost"] == json.loads(before["summary.json"])["overview"]["cost"]
    assert "missing: Phase VI run directory" in done.stdout and "earlier run_cost.csv" in done.stdout


def test_giving_only_one_kind_of_log_keeps_the_other_rows_of_the_record(tmp_path):
    build(tmp_path)
    force_rpm(tmp_path)
    args, pv_runs = full_cost_args(tmp_path)
    out = tmp_path / "out"
    assert cost_command(tmp_path, out, *args).returncode == 0
    before = read_csv(out / "run_cost.csv")
    done = cost_command(tmp_path, out, "--phasevi-runs", pv_runs)
    assert done.returncode == 0, done.stderr
    after = read_csv(out / "run_cost.csv")
    assert after == before                                                         # same logs: the record is unchanged, not shrunk
    cost = summary_of(out)["overview"]["cost"]
    assert "iea15" in cost and "olaf" in cost and "pv" in cost


def test_a_new_log_replaces_its_row_and_the_other_rows_stay(tmp_path):
    build(tmp_path)
    force_rpm(tmp_path)
    args, pv_runs = full_cost_args(tmp_path)
    out = tmp_path / "out"
    assert cost_command(tmp_path, out, *args).returncode == 0
    before = {r["run"]: r for r in read_csv(out / "run_cost.csv")}
    (pv_runs / "alm-U5-coarse-seqS-m20-r20" / "log.pimpleFoam").write_text(pimple_log(20, 0.001, 10, 8.0))
    done = cost_command(tmp_path, out, "--phasevi-runs", pv_runs)
    assert done.returncode == 0, done.stderr
    after = {r["run"]: r for r in read_csv(out / "run_cost.csv")}
    assert set(after) == set(before)
    changed = "alm-U5-coarse-seqS-m20-r20"
    assert float(after[changed]["core_h_per_rev"]) == pytest.approx(4 * float(before[changed]["core_h_per_rev"]), rel=1e-4)
    assert all(after[k] == before[k] for k in before if k != changed)
    pv = summary_of(out)["overview"]["cost"]["pv"]["alm"]
    assert pv["n_runs"] == 2 and "iea15" in summary_of(out)["overview"]["cost"]


def test_the_cost_record_is_written_atomically(tmp_path):
    build(tmp_path)
    force_rpm(tmp_path)
    args, pv_runs = full_cost_args(tmp_path)
    out = tmp_path / "out"
    assert cost_command(tmp_path, out, *args).returncode == 0
    inode = (out / "run_cost.csv").stat().st_ino
    (pv_runs / "alm-U5-coarse-seqS-m20-r20" / "log.pimpleFoam").write_text(pimple_log(20, 0.001, 10, 8.0))
    assert cost_command(tmp_path, out, "--phasevi-runs", pv_runs).returncode == 0
    assert (out / "run_cost.csv").stat().st_ino != inode                          # replaced (os.replace), not truncated in place
    assert sorted(p.name for p in out.iterdir() if p.suffix == ".tmp" or p.name.startswith(".")) == []


def rewrite_record_without(path: Path, column: str):
    rows = read_csv(path)
    header = [c for c in rows[0] if c != column]
    write_csv(path, header, [[r[c] for c in header] for r in rows])


def test_an_earlier_record_with_an_older_header_is_read_and_merged(tmp_path):
    """T27 (L34): a record written before a column was added gives empty cells, not a KeyError."""
    build(tmp_path)
    force_rpm(tmp_path)
    args, pv_runs = full_cost_args(tmp_path)
    out = tmp_path / "out"
    assert cost_command(tmp_path, out, *args).returncode == 0
    rewrite_record_without(out / "run_cost.csv", "s_per_step_per_mcell")
    done = cost_command(tmp_path, out)                                   # reuse path: no log option
    assert done.returncode == 0 and "Traceback" not in done.stderr, done.stderr
    done = cost_command(tmp_path, out, "--phasevi-runs", pv_runs)       # merge path: new rows into the older record
    assert done.returncode == 0 and "Traceback" not in done.stderr, done.stderr
    rows = read_csv(out / "run_cost.csv")
    assert "s_per_step_per_mcell" in rows[0]
    assert {r["kind"] for r in rows} == {"pv", "iea", "olaf"}            # nothing of the earlier record was lost


def test_an_earlier_record_without_an_identity_column_is_an_error_and_is_kept(tmp_path):
    build(tmp_path)
    force_rpm(tmp_path)
    args, pv_runs = full_cost_args(tmp_path)
    out = tmp_path / "out"
    assert cost_command(tmp_path, out, *args).returncode == 0
    rewrite_record_without(out / "run_cost.csv", "run")
    before = (out / "run_cost.csv").read_bytes()
    done = cost_command(tmp_path, out, "--phasevi-runs", pv_runs)
    assert done.returncode == 2 and "Traceback" not in done.stderr, done.stderr
    assert "'run'" in done.stderr and "run_cost.csv" in done.stderr
    assert (out / "run_cost.csv").read_bytes() == before


@pytest.mark.parametrize("option", ["--olaf-log", "--iea-runs"])
def test_a_rotor_key_given_twice_to_a_log_option_is_an_error(tmp_path, option):
    """T27 (L34): two runs of one rotor would collapse to one record row; the option refuses a repeated key."""
    build(tmp_path)
    out = tmp_path / "out"
    done = cost_command(tmp_path, out, option, f"iea15={tmp_path / 'a'}", option, f"iea15={tmp_path / 'b'}")
    assert done.returncode == 2 and "Traceback" not in done.stderr, done.stderr
    assert f"{option}: rotor key 'iea15' given twice" in done.stderr
    assert not out.exists()


@pytest.mark.parametrize("umask", [0o002, 0o077])
def test_the_cost_record_mode_follows_the_umask(tmp_path, umask):
    build(tmp_path)
    force_rpm(tmp_path)
    args, _ = full_cost_args(tmp_path)
    out = tmp_path / "out"
    cmd = [sys.executable, str(TOOL), "--phasevi-dir", str(tmp_path / "pv"), "--iea-dir", str(tmp_path / "iea"), "--out", str(out),
           "--tables-only"] + [str(a) for a in args]
    assert subprocess.run(cmd, capture_output=True, text=True, umask=umask).returncode == 0
    assert stat.S_IMODE((out / "run_cost.csv").stat().st_mode) == 0o666 & ~umask


def test_without_any_record_and_no_log_found_no_empty_record_is_written(tmp_path):
    build(tmp_path)
    out = tmp_path / "out"
    done = cost_command(tmp_path, out, "--phasevi-runs", tmp_path / "no-such-dir")
    assert done.returncode == 0, done.stderr
    assert not (out / "run_cost.csv").exists() and not (out / "cost.md").exists()
    assert "cost" not in summary_of(out)["overview"]


# ------------------------------------------------------------------------------------------------ --update-section

SECTION = """# Test section

Phase VI attached: <!-- BEGIN value:phasevi/headline/attached/power/within|d -->0<!-- END value:phasevi/headline/attached/power/within|d --> of <!-- BEGIN value:phasevi/headline/attached/power/n|d -->0<!-- END value:phasevi/headline/attached/power/n|d -->.
IEA: <!-- BEGIN value:iea/multigeom/headline/alm_point/cp_top_max_pct|+.1f -->0<!-- END value:iea/multigeom/headline/alm_point/cp_top_max_pct|+.1f -->,
overview <!-- BEGIN value:overview/validity/pv_attached_within|d -->0<!-- END value:overview/validity/pv_attached_within|d -->.

<!-- BEGIN table:validity_iea|Table 4.3 -->
stale
<!-- END table:validity_iea|Table 4.3 -->

Hand-written text outside the markers stays.
"""


def with_section(tmp_path, text=SECTION, name="04-test.md"):
    section = tmp_path / name
    section.write_text(text)
    return section


def test_update_section_fills_values_and_tables_from_the_three_namespaces(tmp_path):
    section = with_section(tmp_path)
    done, out = run(tmp_path, "--update-section", section)
    assert done.returncode == 0, done.stderr
    text = section.read_text()
    assert ">6<!--" in text and ">6<" in text
    assert "+20.0" in text                                           # max over the rotors of the point-sampling excess
    assert "<!-- BEGIN value:overview/validity/pv_attached_within|d -->11<!-- END" in text
    assert "**Table 4.3. " in text and "stale" not in text
    assert "*Source: `figures/overview/validity_iea.csv`" in text
    assert text.endswith("Hand-written text outside the markers stays.\n")


def test_update_section_is_idempotent(tmp_path):
    section = with_section(tmp_path)
    run(tmp_path, "--update-section", section)
    first = section.read_bytes()
    done, _ = run(tmp_path, "--update-section", section)
    assert done.returncode == 0, done.stderr
    assert section.read_bytes() == first


@pytest.mark.parametrize("marker,fragment", [
    ("<!-- BEGIN value:phasevi/no/such|d -->0<!-- END value:phasevi/no/such|d -->", "no/such"),
    ("<!-- BEGIN value:phasevi/headline|d -->0<!-- END value:phasevi/headline|d -->", "not a scalar"),
    ("<!-- BEGIN table:nothing -->x<!-- END table:nothing -->", "nothing"),
    ("<!-- BEGIN value:phasevi/headline/attached/power/n|d -->0", "unbalanced"),
    ("<!-- END value:phasevi/headline/attached/power/n|d -->", "unbalanced"),
])
def test_update_section_error_exits_2_and_writes_nothing(tmp_path, marker, fragment):
    good = with_section(tmp_path, name="good.md")
    bad = with_section(tmp_path, text="intro\n" + marker + "\n", name="bad.md")
    before = good.read_bytes(), bad.read_bytes()
    done, _ = run(tmp_path, "--update-section", good, "--update-section", bad)
    assert done.returncode == 2
    assert fragment in done.stderr
    assert (good.read_bytes(), bad.read_bytes()) == before


def test_update_section_missing_file_exits_2(tmp_path):
    done, _ = run(tmp_path, "--update-section", tmp_path / "absent.md")
    assert done.returncode == 2
    assert "absent.md" in done.stderr
