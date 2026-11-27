# SPDX-License-Identifier: GPL-3.0-or-later
"""Analyses P1-P4, P6 and summary.json of reportPhaseVI.py through its public CLI.

P1 experimental uncertainty from raw 30-s records, P2 per-revolution history and averaging-window
sensitivity of the production runs, P3 c_n error against element angle of attack, P4 like-for-like BEM
decomposition of the stall gap, P6 version evolution split by sequence, and the ``value:`` blocks that read
``summary.json``.  Everything is synthetic: the run tree of ``test_report_phasevi.make_tree`` extended with a
UAE6 parquet archive (+ manifest.csv) and with run directories that hold turbine and element histories whose
per-revolution values are linear in the revolution number, so every expected number is a one-line formula.
"""

import csv
import json
import math
import sys
from pathlib import Path

import pytest

import test_report_phasevi as base

pa = pytest.importorskip("pyarrow")
pq = pytest.importorskip("pyarrow.parquet")
np = pytest.importorskip("numpy")

sys.path.insert(0, str(Path(base.SCRIPT).resolve().parent))
import quantifyUncertainty as qu  # noqa: E402  (reference implementation of the R6 terms)

RUN_SUFFIX = "-var-tip-pitch-dag-sorensen-total-neartip-m20-r20"
ROWS_PER_REV = 20
REVS = 20
ROOT_CUTOUT_FRACTION = 0.5083 / 5.029
FRAMES = 15625
MODELS = {"alm": "analysis-extension-m20-r20", "asm": "analysis-extension-m20-r20-asm"}

# mean element angle of attack in the averaging window at r/R 0.30 ... 0.95 (outside the window: 99)
ALPHA = {
    ("S", 5): (12.0, 11.0, 10.0, 9.0, 8.0),
    ("S", 7): (8.7, 8.4, 7.3, 6.3, 5.1),
    ("H", 7): (8.6, 8.4, 7.3, 6.3, 5.1),
    ("S", 10): (19.7, 16.9, 13.9, 11.7, 9.2),
    ("S", 13): (30.0, 27.0, 24.0, 21.0, 18.0),
}


def cp_of(model, rev):
    return 0.30 + (0.002 if model == "alm" else 0.0015) * rev


def cd_of(model, rev):
    return 0.8 + (0.004 if model == "alm" else 0.003) * rev


def run_name(model, seq, speed):
    return f"{model}-U{speed}-coarse{'-seqS' if seq == 'S' else ''}{RUN_SUFFIX}"


# ---------------------------------------------------------------- fixtures

def write_history(run, model, stub=False):
    """20 revolutions x 20 rows, ``angle_deg`` at the middle of each step, a period of 1 s."""
    path = run / "postProcessing" / "turbines" / "0" / "turbine.csv"
    path.parent.mkdir(parents=True)
    rows = []
    for k in range(REVS * ROWS_PER_REV):
        rev = k // ROWS_PER_REV + 1
        angle = 18.0 * k + 9.0
        rows.append([angle / 360.0, angle, 5.4, cp_of(model, rev), cd_of(model, rev), cp_of(model, rev) / 5.4])
    if stub:      # the run stopped inside revolution 21: one row, not a revolution
        rows.append([20.05, 7218.0, 5.4, 9.0, 9.0, 9.0])
    base.write_csv(path, ["time", "angle_deg", "tsr", "cp", "cd", "ct"], rows)


def write_elements(run, seq, speed):
    alphas = ALPHA[(seq, speed)]
    for i, station in enumerate(base.STATIONS):
        root_dist = (float(station) - ROOT_CUTOUT_FRACTION) / (1.0 - ROOT_CUTOUT_FRACTION)
        rows = []
        for k in range(REVS * ROWS_PER_REV):
            time = (18.0 * k + 9.0) / 360.0
            alpha = alphas[i] if 12.0 <= time <= 20.0 else 99.0
            rows.append([time, root_dist, alpha, 1.0, 0.0, 1.0, 0.1])
        base.write_csv(run / "postProcessing" / "actuatorLineElements" / "0" / f"turbine.blade1.element{i}.csv",
                       ["time", "root_dist", "alpha_deg", "cl", "cd", "c_ref_n", "c_ref_t"], rows)


def attach_run(t, model, seq, speed, stub=False, elements=True, create=True):
    name = run_name(model, seq, speed)
    run = t["runs"] / name
    if create:
        write_history(run, model, stub=stub)
        if elements and model == "alm":
            write_elements(run, seq, speed)
    metrics = t["runs"] / MODELS[model] / base.dirname(seq, speed) / "metrics.json"
    data = json.loads(metrics.read_text())
    data["models"][model]["run_dir"] = f"/elsewhere/main/runs/{name}"     # the data root is not the recorded one
    metrics.write_text(json.dumps(data))
    return run


def write_parquet(path, power, thrust, cn, yaw=0.0, wobble=0.0, vtun=7.0):
    """One 30-s record; ``wobble`` adds a slow oscillation so a single record has an in-file scatter."""
    t = np.arange(FRAMES) * 1.92e-3
    slow = np.sin(2.0 * np.pi * t / 7.3)
    cols = {"ROTPOW": power * (1.0 + wobble * slow), "EAEROTH": thrust * (1.0 + wobble * slow),
            "err": np.full(FRAMES, 128, dtype=np.int64), "RPM": np.full(FRAMES, 72.0), "YAW": np.full(FRAMES, yaw),
            "VTUN": np.full(FRAMES, vtun)}
    for ch, value in zip(("CN30", "CN47", "CN63", "CN80", "CN95"), cn):
        cols[ch] = value * (1.0 + wobble * slow)
    pq.write_table(pa.table(cols), str(path))


ARCHIVE_FILES = (   # stem tail, sequence, speed, yaw, repetition, power, thrust, cn, wobble
    ("s0700000", "S", 7, 0, 0, 6.03, 1149.5, (0.80, 0.91, 0.95, 0.99, 0.80), 0.0),
    ("s0700001", "S", 7, 0, 1, 6.09, 1152.5, (0.81, 0.92, 0.96, 1.00, 0.81), 0.0),
    ("s0700200", "S", 7, 20, 0, 99.0, 9999.0, (9.0,) * 5, 0.0),          # yawed: excluded
    ("s0500000", "S", 5, 0, 0, 2.20, 682.0, (0.50, 0.60, 0.70, 0.80, 0.90), 0.02),   # single record
    ("h0700000", "H", 7, 0, 0, 5.946, 1132.1, (0.80, 0.91, 0.95, 0.99, 0.80), 0.0),
    ("h0700001", "H", 7, 0, 1, 5.986, 1136.1, (0.80, 0.91, 0.95, 0.99, 0.80), 0.0),
)


def write_archive(t):
    root = t["root"] / "uae6"
    (root / "parquet").mkdir(parents=True)
    rows = []
    for tail, seq, speed, yaw, rep, power, thrust, cn, wobble in ARCHIVE_FILES:
        stem = f"uae6.z18.00.{tail}"
        write_parquet(root / "parquet" / f"{stem}.parquet", power, thrust, cn, yaw=float(yaw), wobble=wobble)
        rows.append([stem, seq, speed, yaw, rep, root / "parquet" / f"{stem}.parquet", "ok"])
    base.write_csv(root / "manifest.csv", ["stem", "sequence", "speed_mps", "yaw_deg", "repetition", "output", "status"], rows)
    t["archive"] = root
    return root


VERSION_ERRORS = {   # (version dir, errors in fraction: P, T)
    "S6": {"ab-results-20261022/S-U6-v12-w16-24": (0.135, 0.132), "t16t17-20261111/S-U6-v13": (0.017, -0.01),
           "t16t17-20261111/S-U6-neartip": (-0.005, -0.02)},
    "S7": {"ab-results-20261022/S-U7-v12": (-0.021, -0.03), "v13-matrix-compare/S-U7-var-tip-pitch-dag-sorensen-total": (0.007, 0.01),
           "analysis-extension/phasevi-S7": (-0.016, 0.009)},
    "S8": {"ab-results-20261022/S-U8-v12": (-0.199, -0.1), "t16t17-20261111/S-U8-v13": (-0.078, -0.04),
           "t16t17-20261111/S-U8-neartip": (-0.104, -0.04)},
    "H7": {"ab-results-20261022/H-U7-v12": (-0.022, 0.01), "t16t17-20261111/H-U7-v13": (0.006, 0.02),
           "t16t17-20261111/H-U7-neartip": (-0.017, 0.009)},
    "S13": {"analysis-extension/phasevi-S13-var-v1.3": (-0.235, -0.2),
            "analysis-extension/phasevi-S13-var-tip-pitch-dag-sorensen-total-neartip": (-0.302, -0.25)},
}


def write_versions(t):
    for entries in VERSION_ERRORS.values():
        for rel, (p, q) in entries.items():
            base.write_version_run(t["runs"] / rel, p, q)


@pytest.fixture(scope="module")
def full(tmp_path_factory):
    """Tree with archive, run histories and version runs, one CLI run shared by the read-only tests."""
    t = base.make_tree(tmp_path_factory.mktemp("analyses"))
    write_archive(t)
    write_versions(t)
    for model in MODELS:
        for seq, speed in base.CASES:
            attach_run(t, model, seq, speed, stub=(model, seq, speed) == ("alm", "S", 7))
    proc, out = base.run_cli(t, "--archive-root", str(t["archive"]))
    assert proc.returncode == 0, proc.stderr
    return {"tree": t, "out": out, "proc": proc, "summary": json.loads((out / "summary.json").read_text())}


def rows_of(full, name):
    return base.read_csv(full["out"] / f"{name}.csv")


def pct_diff(value, reference):
    return 100.0 * (value - reference) / reference


# ---------------------------------------------------------------- P1: experimental uncertainty

def test_repeatability_is_file_to_file_for_two_records_and_excludes_yawed_ones(full):
    rows = {(r["seq"], r["U [m/s]"]): r for r in rows_of(full, "table_uncertainty_full")}
    s7 = rows[("S", "7")]
    assert s7["records"] == "2" and s7["repetitions"] == "0,1"          # the 20-degree record is not counted
    assert "file-to-file" in s7["repeatability method"]
    assert float(s7["P repeatability [%]"]) == pytest.approx(100.0 * (0.06 / math.sqrt(2.0)) / 6.0304, abs=0.01)
    assert float(s7["T repeatability [%]"]) == pytest.approx(100.0 * (3.0 / math.sqrt(2.0)) / 1149.5, abs=0.01)
    assert float(rows[("H", "7")]["records"]) == 2


def test_repeatability_of_a_single_record_is_the_in_file_standard_error(full):
    s5 = {(r["seq"], r["U [m/s]"]): r for r in rows_of(full, "table_uncertainty_full")}[("S", "5")]
    assert s5["records"] == "1" and "in-file" in s5["repeatability method"]
    reference = qu.experiment_repeatability(full["tree"]["archive"] / "parquet", "S", 5)["power"]["u"]
    assert float(s5["P repeatability [%]"]) == pytest.approx(100.0 * reference / 2.20, abs=0.005)
    assert float(s5["P repeatability [%]"]) > 0.0


def test_blockage_is_the_stated_bound_when_no_bem_environment_is_given(full):
    s7 = {(r["seq"], r["U [m/s]"]): r for r in rows_of(full, "table_uncertainty_full")}[("S", "7")]
    assert s7["blockage method"] == qu.BLOCKAGE_BOUND_LABEL
    assert float(s7["P blockage bound [%]"]) == pytest.approx(100.0 * (1.02 ** 3 - 1.0), abs=0.01)
    assert float(s7["T blockage bound [%]"]) == pytest.approx(100.0 * (1.02 ** 2 - 1.0), abs=0.01)


def test_unusable_bem_environment_falls_back_to_the_bound_and_says_so(tmp_path):
    t = base.make_tree(tmp_path)
    write_archive(t)
    for seq, speed in base.CASES:
        attach_run(t, "alm", seq, speed)
    proc, out = base.run_cli(t, "--archive-root", str(t["archive"]), "--openfast-env", str(tmp_path / "no-openfast"), "--tables-only")
    assert proc.returncode == 0, proc.stderr
    row = {(r["seq"], r["U [m/s]"]): r for r in base.read_csv(out / "table_uncertainty_full.csv")}[("S", "7")]
    assert row["blockage method"] == qu.BLOCKAGE_BOUND_LABEL
    assert "AeroDyn BEM unusable" in proc.stderr


def test_window_term_is_the_largest_departure_of_a_later_starting_window(full):
    """cp = 0.30 + 0.002 rev, window 12..20 = revolutions 13..20: windows 14..20 and 16..20 move C_P by up to 1.2012 %."""
    s7 = {(r["seq"], r["U [m/s]"]): r for r in rows_of(full, "table_uncertainty_full")}[("S", "7")]
    assert float(s7["P window [%]"]) == pytest.approx(100.0 * 0.004 / 0.333, abs=0.001)
    assert float(s7["T window [%]"]) == pytest.approx(100.0 * 0.008 / 0.866, abs=0.001)


def test_combined_uncertainty_is_the_quadrature_sum_and_the_verdict_compares_with_it(full):
    full_rows = {(r["seq"], r["U [m/s]"]): r for r in rows_of(full, "table_uncertainty_full")}
    s7 = full_rows[("S", "7")]
    expected = math.sqrt(sum(float(s7[k]) ** 2 for k in ("P repeatability [%]", "P blockage bound [%]", "P window [%]")))
    assert float(s7["P combined [%]"]) == pytest.approx(expected, abs=0.01)
    body = {(r["seq"], r["U [m/s]"]): r for r in rows_of(full, "table_uncertainty")}
    row = body[("S", "7")]
    assert row["regime"] == "attached" and row["records"] == "2"
    assert float(row["dP ALM [%]"]) == pytest.approx(pct_diff(5.8982, 6.0304), abs=0.01)
    assert float(row["P uncertainty (k=1) [%]"]) == pytest.approx(expected, abs=0.01)
    assert row["|dP| within"] == "yes"                       # 2.2 % <= 6.3 %
    assert body[("S", "13")]["records"] == "" and body[("S", "13")]["P uncertainty (k=1) [%]"] == ""   # no record in the archive: nothing invented
    assert body[("S", "13")]["|dP| within"] == ""


def test_cn_repeatability_table_has_one_column_per_station(full):
    rows = {(r["seq"], r["U [m/s]"]): r for r in rows_of(full, "table_uncertainty_cn")}
    assert [k for k in rows[("S", "7")] if k.startswith("c_n r/R")] == [f"c_n r/R {s} repeatability [%]" for s in base.STATIONS]
    assert float(rows[("S", "7")]["c_n r/R 0.30 repeatability [%]"]) == pytest.approx(100.0 * (0.01 / math.sqrt(2.0)) / 1.0, abs=0.02)   # relative to the retained c_n of the fixture (1.0)


def test_sequence_difference_is_a_second_proxy_next_to_the_repeatability(full):
    rows = {r["U [m/s]"]: r for r in rows_of(full, "table_uncertainty_proxy")}
    assert float(rows["7"]["S - H, ROTPOW [%]"]) == pytest.approx(pct_diff(6.03, 5.946), abs=0.05)
    assert float(rows["7"]["S repeatability P [%]"]) == pytest.approx(100.0 * (0.06 / math.sqrt(2.0)) / 6.0304, abs=0.01)
    assert float(rows["7"]["H repeatability P [%]"]) == pytest.approx(100.0 * (0.04 / math.sqrt(2.0)) / 5.9458, abs=0.01)


def test_summary_reports_attached_repeatability_and_blockage(full):
    u = full["summary"]["uncertainty"]
    assert u["attached"]["power"]["repeatability_max_pct"] >= u["attached"]["power"]["repeatability_median_pct"] > 0.0
    assert u["attached"]["power"]["blockage_pct"] == pytest.approx(100.0 * (1.02 ** 3 - 1.0), abs=0.01)
    assert u["attached"]["thrust"]["blockage_pct"] == pytest.approx(100.0 * (1.02 ** 2 - 1.0), abs=0.01)
    assert u["attached"]["power"]["window_max_pct"] == pytest.approx(100.0 * 0.004 / 0.333, abs=0.01)
    assert u["records"]["cases_with_records"] == 3      # S5, S7, H7; the archive has no record for S10 and S13
    assert u["sequence_difference"]["power_rms_pct"] > 0.0


def test_figure_21_carries_error_bars_only_when_the_archive_is_given(full, tmp_path):
    with_bars = (full["out"] / "fig_performance_vs_speed.png").read_bytes()
    t = base.make_tree(tmp_path)
    for seq, speed in base.CASES:
        attach_run(t, "alm", seq, speed)
    proc, out = base.run_cli(t)
    assert proc.returncode == 0, proc.stderr
    assert (out / "fig_performance_vs_speed.png").read_bytes() != with_bars
    # the title no longer carries the error-bar legend: the legend of the figure names them (next test)
    line = next(l for l in (full["out"] / "manifest.md").read_text().splitlines() if l.startswith("- `fig_performance_vs_speed`:"))
    assert "error bars" not in line and "+-10 %" in line


def test_missing_archive_is_reported_and_no_uncertainty_is_invented(tmp_path):
    t = base.make_tree(tmp_path)
    for seq, speed in base.CASES:
        attach_run(t, "alm", seq, speed)
    proc, out = base.run_cli(t, "--tables-only")
    assert proc.returncode == 0, proc.stderr
    assert not (out / "table_uncertainty.csv").exists() and not (out / "table_uncertainty_full.csv").exists()
    assert "missing dataset archive-root/parquet" in proc.stderr
    assert "archive-root/parquet" in (out / "manifest.md").read_text()
    summary = json.loads((out / "summary.json").read_text())
    assert "uncertainty" not in summary
    strict, _ = base.run_cli(t, "--tables-only", "--strict", out=tmp_path / "out2")
    assert strict.returncode == 1


def test_manifest_is_the_source_of_the_repetition_list(tmp_path):
    t = base.make_tree(tmp_path)
    write_archive(t)
    manifest = t["archive"] / "manifest.csv"
    rows = base.read_csv(manifest)
    for r in rows:      # the manifest says the second record of S7 is repetition 4: the table must follow the manifest
        if r["stem"].endswith("s0700001"):
            r["repetition"] = "4"
    base.write_csv(manifest, list(rows[0]), [list(r.values()) for r in rows])
    for seq, speed in base.CASES:
        attach_run(t, "alm", seq, speed)
    proc, out = base.run_cli(t, "--archive-root", str(t["archive"]), "--tables-only")
    assert proc.returncode == 0, proc.stderr
    row = {(r["seq"], r["U [m/s]"]): r for r in base.read_csv(out / "table_uncertainty_full.csv")}[("S", "7")]
    assert row["repetitions"] == "0,4"


# ---------------------------------------------------------------- P2: per-revolution history and window sensitivity

def test_rev_history_gives_range_scatter_and_last_revolution_drift_per_run(full):
    rows = {(r["model"], r["case"]): r for r in rows_of(full, "table_rev_history")}
    assert len(rows) == 10                                            # 5 cases x ALM and ASM
    r = rows[("ALM", "S7")]
    assert r["revolutions"] == "20" and r["window"] == "12..20" and r["regime"] == "attached"
    assert float(r["C_P range [%]"]) == pytest.approx(100.0 * 0.014 / 0.333, abs=0.001)
    sd = math.sqrt(sum((k - 16.5) ** 2 for k in range(13, 21)) / 7.0)
    assert float(r["C_P scatter (sd) [%]"]) == pytest.approx(100.0 * 0.002 * sd / 0.333, abs=0.001)
    assert float(r["C_P drift, last revolution [%/rev]"]) == pytest.approx(100.0 * 0.002 / 0.338, abs=0.001)
    assert float(rows[("ASM", "S7")]["C_P range [%]"]) == pytest.approx(100.0 * 0.0015 * 7 / (0.30 + 0.0015 * 16.5), abs=0.001)


def test_a_stub_after_the_last_complete_revolution_is_not_a_revolution(full):
    r = {(r["model"], r["case"]): r for r in rows_of(full, "table_rev_history")}[("ALM", "S7")]
    assert r["revolutions"] == "20"                  # the fixture adds one row at revolution 21
    assert float(r["C_P drift, last revolution [%/rev]"]) == pytest.approx(100.0 * 0.002 / 0.338, abs=0.001)


def test_window_sensitivity_is_relative_to_the_production_window(full):
    rows = {(r["model"], r["case"]): r for r in rows_of(full, "table_window_sensitivity")}
    r = rows[("ALM", "S7")]
    for label, delta in (("8..20", -0.004), ("10..20", -0.002), ("14..20", 0.002), ("16..20", 0.004)):
        assert float(r[f"dP, {label} [%]"]) == pytest.approx(100.0 * delta / 0.333, abs=0.001), label
    assert float(r["dT, 16..20 [%]"]) == pytest.approx(100.0 * 0.008 / 0.866, abs=0.001)
    assert float(r["dT, 8..20 [%]"]) == pytest.approx(-100.0 * 0.008 / 0.866, abs=0.001)
    # the earlier matrix window 4..12 (revolutions 5..12, mean revolution 8.5) read from the same history
    assert float(r["dP, 4..12 [%]"]) == pytest.approx(100.0 * (0.30 + 0.002 * 8.5 - 0.333) / 0.333, abs=0.001)


def test_window_summary_groups_by_regime_and_model(full):
    rows = {(r["regime"], r["model"]): r for r in rows_of(full, "table_window_summary")}
    assert set(rows) == {(reg, m) for reg in ("attached", "transitional", "stalled") for m in ("ALM", "ASM")}
    assert rows[("attached", "ALM")]["runs"] == "3" and rows[("stalled", "ASM")]["runs"] == "1"
    assert float(rows[("attached", "ALM")]["max |dP|, discard 14 or 16 [%]"]) == pytest.approx(100.0 * 0.004 / 0.333, abs=0.001)
    assert float(rows[("attached", "ASM")]["max |dP|, discard 14 or 16 [%]"]) == pytest.approx(100.0 * 0.003 / (0.30 + 0.0015 * 16.5), abs=0.001)
    assert float(rows[("attached", "ALM")]["max |dP|, discard 8 or 10 [%]"]) == pytest.approx(100.0 * 0.004 / 0.333, abs=0.001)
    assert float(rows[("attached", "ALM")]["max |dP|, window 4..12 [%]"]) == pytest.approx(100.0 * 0.016 / 0.333, abs=0.001)


def test_run_without_a_history_directory_is_reported_not_invented(tmp_path):
    t = base.make_tree(tmp_path)
    write_archive(t)
    for seq, speed in base.CASES:
        attach_run(t, "alm", seq, speed, create=(seq, speed) != ("S", 10))
    proc, out = base.run_cli(t, "--archive-root", str(t["archive"]), "--tables-only")
    assert proc.returncode == 0, proc.stderr
    assert ("ALM", "S10") not in {(r["model"], r["case"]) for r in base.read_csv(out / "table_rev_history.csv")}
    assert f"missing dataset data-root/{run_name('alm', 'S', 10)}" in proc.stderr
    row = {(r["seq"], r["U [m/s]"]): r for r in base.read_csv(out / "table_uncertainty_full.csv")}.get(("S", "10"))
    assert row is None or row["P window [%]"] == ""          # no history: no window term


def test_rev_history_figure_is_written(full):
    assert (full["out"] / "fig_rev_history.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


# ---------------------------------------------------------------- P3: c_n error against element alpha

def expected_points():
    pts = []
    for (seq, speed), (_ps, _pe, _ts, _te, cn) in base.CASES.items():
        for i, st in enumerate(base.STATIONS):
            pts.append((seq, speed, st, ALPHA[(seq, speed)][i], 100.0 * cn[i]))
    return pts


def test_alpha_is_the_window_mean_at_the_station_and_pairs_with_the_cn_error(full):
    rows = {(r["case"], r["r/R"]): r for r in rows_of(full, "table_alpha_cn_long")}
    assert len(rows) == 25
    r = rows[("S7", "0.30")]
    assert float(r["alpha [deg]"]) == pytest.approx(8.7, abs=1e-6)           # the 99 outside the window is not averaged
    assert float(r["dc_n [%]"]) == pytest.approx(11.4, abs=0.01) and r["within"] == "no"
    assert rows[("S13", "0.95")]["regime"] == "stalled"


def test_alpha_threshold_per_station_reports_last_inside_first_outside_and_the_crossing(full):
    rows = {r["r/R"]: r for r in rows_of(full, "table_alpha_threshold")}
    r30 = rows["0.30"]                                      # sorted by alpha: 8.6 (+9.8, in), 8.7 (+11.4, out)
    assert float(r30["within band up to alpha [deg]"]) == pytest.approx(8.6, abs=1e-6)
    assert float(r30["first outside at alpha [deg]"]) == pytest.approx(8.7, abs=1e-6)
    assert float(r30["error at first outside [%]"]) == pytest.approx(11.4, abs=0.01)
    assert float(r30["crossing alpha (interpolated) [deg]"]) == pytest.approx(8.6 + 0.1 * (10.0 - 9.8) / (11.4 - 9.8), abs=0.01)
    r47 = rows["0.47"]
    assert float(r47["first outside at alpha [deg]"]) == pytest.approx(16.9, abs=1e-6)
    assert float(r47["within band up to alpha [deg]"]) == pytest.approx(11.0, abs=1e-6)
    assert float(r47["crossing alpha (interpolated) [deg]"]) == pytest.approx(11.0 + 5.9 * (10.0 - 7.0) / (29.1 - 7.0), abs=0.01)
    r63 = rows["0.63"]                                       # S5 (10.0, -10.8) leaves the band; S10 (13.9, -9.8) is back inside
    assert float(r63["first outside at alpha [deg]"]) == pytest.approx(10.0, abs=1e-6)
    assert r63["points inside above first exit"] == "1"
    assert r63["error at first outside [%]"].startswith("-10.8")
    assert float(rows["0.30"]["highest alpha inside band [deg]"]) == pytest.approx(8.6, abs=1e-6)
    assert float(r47["highest alpha inside band [deg]"]) == pytest.approx(11.0, abs=1e-6)


def test_alpha_threshold_is_empty_for_a_station_that_never_leaves_the_band(full):
    rows = {r["r/R"]: r for r in rows_of(full, "table_alpha_threshold")}
    for st in ("0.80", "0.95"):
        assert rows[st]["first outside at alpha [deg]"] == "" and rows[st]["crossing alpha (interpolated) [deg]"] == ""
        assert float(rows[st]["within band up to alpha [deg]"]) == pytest.approx(max(p[3] for p in expected_points() if p[2] == st), abs=1e-6)
        assert rows[st]["points"] == "5"


def test_alpha_bins_count_points_and_share_within_the_band(full):
    rows = {r["alpha bin [deg]"]: r for r in rows_of(full, "table_alpha_bins")}
    edges = [(0, 6), (6, 8), (8, 10), (10, 14), (14, 20), (20, 1e9)]
    for lo, hi in edges:
        pts = [p for p in expected_points() if lo <= p[3] < hi]
        label = f"{lo}-{hi}" if hi < 1e8 else f">= {lo}"
        row = rows[label]
        assert int(row["points"]) == len(pts), label
        assert int(row["within band"]) == sum(abs(p[4]) <= 10.0 for p in pts), label
        if pts:
            assert float(row["max |dc_n| [%]"]) == pytest.approx(max(abs(p[4]) for p in pts), abs=0.01), label


def test_regime_table_takes_the_stalled_alpha_from_the_element_histories(full):
    rows = {r["U [m/s]"]: r for r in rows_of(full, "table_validity")}
    assert float(rows["13"]["max alpha S [deg]"]) == pytest.approx(30.0, abs=1e-6)      # no chordwise output at 13 m/s
    assert rows["10"]["max alpha S [deg]"] == "19.7"                                    # the chordwise value is kept where it exists


def test_summary_gives_the_alpha_range_of_each_regime(full):
    r = full["summary"]["alpha"]["regimes"]
    assert (r["attached"]["s_max_lo_deg"], r["attached"]["s_max_hi_deg"]) == (8.7, 12.0)
    assert r["transitional"]["s_max_hi_deg"] == 19.7 and r["stalled"]["s_max_lo_deg"] == 30.0


def test_alpha_figure_is_written(full):
    assert (full["out"] / "fig_alpha_cn_error.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_cases_without_element_histories_are_left_out_of_the_alpha_analysis(tmp_path):
    t = base.make_tree(tmp_path)
    for seq, speed in base.CASES:
        attach_run(t, "alm", seq, speed, elements=(seq, speed) != ("S", 13))
    proc, out = base.run_cli(t, "--tables-only")
    assert proc.returncode == 0, proc.stderr
    cases = {r["case"] for r in base.read_csv(out / "table_alpha_cn_long.csv")}
    assert "S13" not in cases and "S7" in cases


# ---------------------------------------------------------------- P4: like-for-like BEM decomposition

def test_bem_decomposition_telescopes_from_the_bem_error_to_the_production_error(full):
    rows = {r["case"]: r for r in rows_of(full, "table_bem_decomposition")}
    assert set(rows) == {"S5", "S7", "S13"}      # only S cases with a BEM point and all three ALM versions (v1.3, v1.4 at 4..12, production)
    r = rows["S5"]
    bem_p = pct_diff(2.0, 2.2)
    prod_p = pct_diff(1.70, 2.20)
    assert float(r["dP BEM [%]"]) == pytest.approx(bem_p, abs=0.01)
    assert float(r["P: ALM v1.3 - BEM [pp]"]) == pytest.approx(-0.8 - bem_p, abs=0.01)
    assert float(r["P: near-tip, v1.4 - v1.3 [pp]"]) == pytest.approx(-3.1 + 0.8, abs=0.01)
    assert float(r["P: window 12..20 - 4..12 [pp]"]) == pytest.approx(prod_p + 3.1, abs=0.01)
    assert float(r["dP production [%]"]) == pytest.approx(prod_p, abs=0.01)
    total = sum(float(r[k]) for k in ("dP BEM [%]", "P: ALM v1.3 - BEM [pp]", "P: near-tip, v1.4 - v1.3 [pp]", "P: window 12..20 - 4..12 [pp]"))
    assert total == pytest.approx(float(r["dP production [%]"]), abs=0.03)       # rounding of the four terms only
    assert float(r["dT BEM [%]"]) == pytest.approx(pct_diff(600.0, 680.0), abs=0.01)


def test_bem_decomposition_figure_and_summary(full):
    assert (full["out"] / "fig_bem_decomposition.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    stall = full["summary"]["bem"]["stalled"]
    assert stall["cases"] == 1
    assert stall["power_bem_share_pct"] == pytest.approx(100.0 * pct_diff(7.9, 9.9) / pct_diff(6.8558, 9.8798), abs=0.5)


# ---------------------------------------------------------------- P6: versions split by sequence

def test_versions_split_uses_the_cases_common_to_every_version_of_a_group(full):
    rows = {(r["version"], r["sequence"]): r for r in rows_of(full, "table_versions_split")}
    s = rows[("v1.2", "S, 5-10 m/s")]
    assert s["cases"] == "S5 S7" and s["n"] == "2"              # S6/S8 are not in the production fixture, S10 is not in v1.2
    assert float(s["mean dP [%]"]) == pytest.approx((26.5 - 2.1) / 2.0, abs=0.01)
    assert float(s["mean |dP| [%]"]) == pytest.approx((26.5 + 2.1) / 2.0, abs=0.01)
    h = rows[("v1.3", "H, 5-10 m/s")]
    assert h["cases"] == "H7" and float(h["mean dP [%]"]) == pytest.approx(0.6, abs=0.01)
    prod = rows[("v1.4 (rev 12..20)", "S, 5-10 m/s")]
    assert float(prod["mean dP [%]"]) == pytest.approx((pct_diff(1.70, 2.20) + pct_diff(5.8982, 6.0304)) / 2.0, abs=0.01)


def test_versions_split_has_a_stalled_group_only_for_versions_that_have_stalled_runs(full):
    rows = {(r["version"], r["sequence"]) for r in rows_of(full, "table_versions_split")}
    assert ("v1.2", "S, 13-25 m/s") not in rows
    assert {("v1.3", "S, 13-25 m/s"), ("v1.4 (rev 4..12)", "S, 13-25 m/s"), ("v1.4 (rev 12..20)", "S, 13-25 m/s")} <= rows


# ---------------------------------------------------------------- summary.json and value: blocks

def test_summary_headline_errors_and_counts(full):
    s = full["summary"]
    assert s["counts"]["runs"] == {"alm": 5, "asm": 5, "total": 10}
    assert s["counts"]["cases"] == {"attached": 3, "transitional": 1, "stalled": 1}
    att = s["headline"]["attached"]["power"]
    errs = [pct_diff(ps, pe) for (seq, speed), (ps, pe, _t, _e, _c) in base.CASES.items() if speed <= 7]
    assert att["n"] == 3 and att["within"] == 2
    assert att["mean_error_pct"] == pytest.approx(sum(errs) / 3.0, abs=0.001)
    assert att["max_abs_error_pct"] == pytest.approx(max(abs(e) for e in errs), abs=0.001)
    assert s["headline"]["attached"]["thrust"]["within"] == 3
    assert s["headline"]["transitional"]["thrust"]["within"] == 0
    assert s["headline"]["stalled"]["power"]["min_error_pct"] == pytest.approx(pct_diff(6.8558, 9.8798), abs=0.001)
    assert s["asm_vs_alm"]["max_abs_power_pp"] == pytest.approx(0.05, abs=0.005)
    assert s["drift"]["alm_flagged"] == 1 and s["drift"]["asm_flagged"] == 1


def test_summary_carries_the_new_analysis_scalars(full):
    s = full["summary"]
    assert s["history"]["max_cp_range_pct"] == pytest.approx(100.0 * 0.014 / 0.333, abs=0.01)
    assert s["history"]["runs"] == 10
    assert s["history"]["window_later_max_dp_pct"] == pytest.approx(100.0 * 0.004 / 0.333, abs=0.01)
    assert s["alpha"]["points"] == 25
    assert s["alpha"]["station_0.30"]["first_outside_deg"] == pytest.approx(8.7, abs=1e-6)
    assert s["alpha"]["station_0.80"]["first_outside_deg"] is None
    assert s["versions"]["split_rows"] >= 6


def test_summary_json_is_deterministic(full, tmp_path):
    t = full["tree"]
    proc, out = base.run_cli(t, "--archive-root", str(t["archive"]), out=tmp_path / "again")
    assert proc.returncode == 0, proc.stderr
    assert (out / "summary.json").read_bytes() == (full["out"] / "summary.json").read_bytes()
    assert "summary.json" in (full["out"] / "manifest.md").read_text()


def test_value_blocks_are_refreshed_from_summary_json_in_place_and_idempotently(full, tmp_path):
    t = full["tree"]
    doc = tmp_path / "section.md"
    doc.write_text("# T\n\nattached power within: <!-- BEGIN value:headline/attached/power/within|d -->STALE<!-- END value:headline/attached/power/within|d --> of "
                   "<!-- BEGIN value:headline/attached/power/n|d -->?<!-- END value:headline/attached/power/n|d -->, mean "
                   "<!-- BEGIN value:headline/attached/power/mean_error_pct|+.1f -->?<!-- END value:headline/attached/power/mean_error_pct|+.1f -->.\n\n"
                   "<!-- BEGIN table:table_totals -->\nSTALE\n<!-- END table:table_totals -->\ntail\n")
    proc, out = base.run_cli(t, "--archive-root", str(t["archive"]), "--tables-only", "--update-section", str(doc), out=tmp_path / "o")
    assert proc.returncode == 0, proc.stderr
    text = doc.read_text()
    assert text.startswith("# T\n\nattached power within: <!-- BEGIN value:headline/attached/power/within|d -->2<!-- END value:headline/attached/power/within|d --> of ")
    mean = full["summary"]["headline"]["attached"]["power"]["mean_error_pct"]
    assert f"<!-- BEGIN value:headline/attached/power/mean_error_pct|+.1f -->{mean:+.1f}<!-- END" in text
    assert "STALE" not in text and text.endswith("tail\n")
    proc, _ = base.run_cli(t, "--archive-root", str(t["archive"]), "--tables-only", "--update-section", str(doc), out=tmp_path / "o")
    assert doc.read_text() == text


def test_unknown_value_path_fails_and_leaves_the_file_untouched(full, tmp_path):
    t = full["tree"]
    doc = tmp_path / "section.md"
    original = "a <!-- BEGIN value:headline/nowhere/power|d -->keep<!-- END value:headline/nowhere/power|d --> b\n"
    doc.write_text(original)
    proc, _ = base.run_cli(t, "--archive-root", str(t["archive"]), "--tables-only", "--update-section", str(doc), out=tmp_path / "o")
    assert proc.returncode == 1
    assert "unknown value path 'headline/nowhere/power'" in proc.stderr
    assert doc.read_text() == original


def test_new_tables_appear_in_the_provenance_table_with_their_sources(full):
    rows = {r["table or figure"]: r for r in rows_of(full, "table_provenance")}
    for name in ("table_uncertainty", "table_rev_history", "table_alpha_threshold", "table_bem_decomposition", "table_versions_split", "fig_rev_history"):
        assert name in rows, name
    assert "parquet" in rows["table_uncertainty"]["source"] and "manifest" in rows["table_uncertainty"]["source"]
    assert "postProcessing" in rows["table_rev_history"]["source"]
    assert "actuatorLineElements" in rows["table_alpha_threshold"]["source"]
    assert "s_curve" in rows["table_bem_decomposition"]["source"]
    assert "table_versions_long" in rows["table_versions_split"]["source"]


# ---------------------------------------------------------------- T21b: readability revision (tables, figure legend, value scalars)

LIMIT_ITEMS = ["instruments and conditions", "record repeatability", "tunnel blockage", "unsteadiness in stall", "tower and nacelle"]


def test_experiment_limits_table_has_five_items_and_the_p1_values(full):
    rows = {r["item"]: r for r in rows_of(full, "table_experiment_limits")}
    assert list(rows) == LIMIT_ITEMS
    assert list(next(iter(rows.values()))) == ["item", "known from the test report and the archive", "magnitude estimated here", "direction of the effect"]
    u = full["summary"]["uncertainty"]
    att = u["attached"]
    rep = rows["record repeatability"]["magnitude estimated here"]
    assert f"power at most {att['power']['repeatability_max_pct']:.1f} % (median {att['power']['repeatability_median_pct']:.1f} %)" in rep
    assert f"thrust at most {att['thrust']['repeatability_max_pct']:.1f} %" in rep
    assert f"rms of {u['sequence_difference']['power_rms_attached_pct']:.1f} %" in rep and f"{u['sequence_difference']['power_max_abs_pct']:.1f} %" in rep
    blk = rows["tunnel blockage"]["magnitude estimated here"]
    assert u["blockage_method"] in blk and f"up to {att['power']['blockage_pct']:.1f} % in power and {att['thrust']['blockage_pct']:.1f} % in thrust" in blk
    assert "one-sided" in rows["tunnel blockage"]["direction of the effect"] and "not simulated" in rows["tunnel blockage"]["direction of the effect"]
    assert f"{u['records']['min_per_case']}-{u['records']['max_per_case']} 0-deg-yaw records" in rows["record repeatability"]["known from the test report and the archive"]


def test_experiment_limits_table_claims_no_magnitude_without_the_raw_records(tmp_path):
    t = base.make_tree(tmp_path)
    for seq, speed in base.CASES:
        attach_run(t, "alm", seq, speed)
    proc, out = base.run_cli(t, "--tables-only")
    assert proc.returncode == 0, proc.stderr
    rows = {r["item"]: r for r in base.read_csv(out / "table_experiment_limits.csv")}
    assert list(rows) == LIMIT_ITEMS
    assert "not computed" in rows["record repeatability"]["magnitude estimated here"] and "not computed" in rows["tunnel blockage"]["magnitude estimated here"]
    assert "7.7" not in rows["tunnel blockage"]["magnitude estimated here"]


def test_summary_holds_per_case_errors_and_regime_statistics_of_the_prose_numbers(full):
    s = full["summary"]
    s7 = s["cases"]["S7"]
    assert s7["dp_pct"] == pytest.approx(pct_diff(5.8982, 6.0304), abs=0.01) and s7["dt_pct"] == pytest.approx(pct_diff(1158.4, 1149.5), abs=0.01)
    assert s7["p_exp_kw"] == pytest.approx(6.0304) and s7["cn_0.30_pct"] == pytest.approx(11.4, abs=0.01) and s7["cn_within"] == 4 and s7["cn_n"] == 5
    assert s["counts"]["independent_attached"] == 2 * s["counts"]["cases"]["attached"] == 6
    root = s["cn_stats"]["attached"]["0.30"]                       # S5 -10.7, S7 +11.4, H7 +9.8
    assert root["n"] == 3 and root["within"] == 1 and root["mean_pct"] == pytest.approx((-10.7 + 11.4 + 9.8) / 3, abs=0.01)
    assert root["min_pct"] == pytest.approx(-10.7) and root["max_pct"] == pytest.approx(11.4) and root["max_abs_pct"] == pytest.approx(11.4)
    assert s["cn_stats"]["stalled"]["0.30"]["min_pct"] == pytest.approx(-57.0)
    assert s["loads"]["max_abs_dq_minus_dp_pp"] == pytest.approx(0.0, abs=1e-6)     # the fixture torque is the power times a constant
    assert s["stall"]["p_exp_min_kw"] == s["stall"]["p_exp_max_kw"] == pytest.approx(9.8798)


def test_summary_holds_the_diagnostic_and_version_scalars(full):
    s = full["summary"]
    assert s["probe"]["min_abs_deg"] == pytest.approx(5.28) and s["probe"]["max_abs_deg"] == pytest.approx(7.74)
    assert s["probe"]["mean_abs_lo_deg"] == pytest.approx((5.28 + 7.74) / 2, abs=0.01)
    assert s["rootflap"]["n"] == 1 and s["rootflap"]["within"] == 1 and s["rootflap"]["min_pct"] == pytest.approx(-4.86, abs=0.01)
    assert s["chordwise"]["all"]["runs"] == 3 and s["chordwise"]["all"]["stations"] == 15 and s["chordwise"]["valid"]["stations"] == 13
    near = s["neartip"]                                             # v1.4 (rev 4..12) minus v1.3 in power, percentage points
    assert near["rev4_12_min_pp"] == pytest.approx(-2.6, abs=0.06) and near["rev4_12_max_pp"] == pytest.approx(-2.2, abs=0.06)
    assert near["stall_rev4_12_min_pp"] == near["stall_rev4_12_max_pp"] == pytest.approx(-6.7, abs=0.06)
    assert near["s5_production_minus_v13_pp"] == pytest.approx(-22.7 - (-0.8), abs=0.06)
    assert s["version_cases"]["v1.3"]["S5"]["power"] == pytest.approx(-0.8, abs=0.06)


def test_figure_21_legend_names_the_error_bars(monkeypatch):
    sys.path.insert(0, str(Path(base.SCRIPT).resolve().parent))
    import reportPhaseVI as rp
    seen = {}

    class Capture:
        def figure(self, fig, name, dpi, rect=None):
            seen["legend"] = [t.get_text() for t in fig.legends[0].get_texts()]
            seen["title"] = fig._suptitle.get_text()

    alm = {("S", 5): {"perf": {"power": (2.0, 2.2), "thrust": (640.0, 680.0)}}, ("S", 7): {"perf": {"power": (5.9, 6.0), "thrust": (1158.0, 1150.0)}}}
    unc = {k: {"rep": {"power": 1.0, "thrust": 0.5}, "win": {"power": 0.1, "thrust": 0.1}, "blk": {"power": 4.0, "thrust": 2.0}} for k in alm}
    rp.fig_performance(Capture(), alm, {}, [], 40, unc)
    assert "ALM error: repeatability and averaging window (k = 1)" in seen["legend"] and "blockage bound (one-sided)" in seen["legend"]
    assert "experiment repeatability (k = 1, raw 30-s records)" in seen["legend"] and len(seen["legend"]) == len(set(seen["legend"]))
    assert "\n" not in seen["title"] and "green: attached" in seen["title"]
    rp.fig_performance(Capture(), alm, {}, [], 40, None)
    assert not any("repeatability" in label or "blockage" in label for label in seen["legend"])
    unc[("S", 5)] = {**unc[("S", 5)], "blk": {"power": None, "thrust": None}}       # first case has no blockage bound
    rp.fig_performance(Capture(), alm, {}, [], 40, unc)
    assert "blockage bound (one-sided)" in seen["legend"] and len(seen["legend"]) == len(set(seen["legend"]))


def test_body_tables_leave_the_stalled_rows_and_the_decomposition_to_the_appendix(full):
    out = full["out"]
    assert not (out / "table_stall.md").exists()
    assert {r["range (S and H)"] for r in rows_of(full, "table_error_stats")} == {"5-7 m/s (attached)", "8-10 m/s (transitional)"}
    assert any(r["range (S and H)"] == "13-25 m/s (stalled)" for r in rows_of(full, "table_error_stats_full"))
    rows = {r["item"] for r in rows_of(full, "table_setup")}
    assert len(rows) <= 14 and "time step deltaT [s]" in rows
    assert rows_of(full, "table_versions_summary")[-1]["version"] == "v1.4 (rev 12..20)"
