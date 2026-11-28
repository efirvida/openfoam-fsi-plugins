# SPDX-License-Identifier: GPL-3.0-or-later
"""summarizeExtension.py: validation matrix over an analysis-extension directory
(phasevi-validation-extension T8). Checked through the CLI only."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "summarizeExtension.py"
NEARTIP = "-var-tip-pitch-dag-sorensen-total-neartip"
SPAN = ("model,r_over_R,c_ref_n,cn_exp,dcn_frac,c_ref_t,ct_exp,dct_frac,cm_exp_excluded,within_band")


def make_case(root: Path, name: str, power: float, thrust: float, dcn: list[float], drift=False) -> None:
    d = root / name
    d.mkdir()
    (d / "metrics.json").write_text(json.dumps({"models": {"alm": {"drift": {"flag": drift}}}}))
    rows = ["model,quantity,sim,experiment,delta_frac,band_frac,within_band,units"]
    for q, v in (("power", power), ("torque", power), ("thrust", thrust)):
        rows.append(f"alm,{q},1,1,{v},{abs(v)},{'yes' if abs(v) <= 0.1 else 'no'},kW")
    (d / "turbine_comparison.csv").write_text("\n".join(rows) + "\n")
    rows = [SPAN]
    for r, e in zip(["0.30", "0.47", "0.63", "0.80", "0.95"], dcn):
        rows.append(f"alm,{r},1,1,{e},0.1,0.1,0.0,0,{'yes' if abs(e) <= 0.1 else 'no'}")
    (d / "spanwise_comparison.csv").write_text("\n".join(rows) + "\n")


def make_root(root: Path, name: str, delta_pct: float) -> None:
    d = root / name
    d.mkdir()
    (d / "root_moment_comparison.csv").write_text(
        "run,channel,delta_pct\nx,eaerorfb_nm," + str(delta_pct) + "\nx,b1rfb_nm,+1.0\n")


def make_chordwise(root: Path, name: str, flags: str) -> None:
    d = root / name
    d.mkdir()
    (d / "station_metrics.csv").write_text(
        "station,rms_upper_alpha,rms_lower_alpha,xcp_exp,xcp_err_alpha,cpmin_err_alpha,flags\n"
        f"0.30,0.40,0.20,0.28,-0.04,-1.0,{flags}\n0.47,0.20,0.10,0.30,0.02,0.5,\n")


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, check=False)


def test_matrix_totals_chordwise_and_probe(tmp_path):
    make_case(tmp_path, "phasevi-H7", -0.017, 0.009, [0.099, -0.025, -0.019, 0.004, 0.056])
    make_case(tmp_path, "pitch-J5", -0.219, -0.19, [-0.43, -0.18, -0.26, -0.30, -0.30], drift=True)
    make_case(tmp_path, "phasevi-S10" + NEARTIP, -0.058, -0.119, [-0.4, -0.3, -0.1, -0.05, 0.03])
    make_case(tmp_path, "phasevi-S13" + NEARTIP, -0.30, -0.2, [-0.5] * 5)  # stall: not in the matrix
    make_case(tmp_path, "phasevi-H5r20", -0.06, -0.06, [-0.11, -0.07, -0.10, -0.09, 0.0], drift=True)
    make_root(tmp_path, "root-H7", -4.7)
    make_root(tmp_path, "root-J5", -24.9)
    make_chordwise(tmp_path, "chordwise-H7", "beyond-attached:alpha")
    make_chordwise(tmp_path, "chordwise-H7-asm", "")
    (tmp_path / "probe-H7.md").write_text("```\n  r/R  exp  ALM  delta\n 0.34 13.89 8.63 -5.26 18.9 31.2\n 0.51 15.89 8.18 -7.72 1 2\n```\n")
    result = run(tmp_path)
    assert result.returncode == 0, result.stderr
    out = result.stdout
    assert "| H7 | - | -1.7 | -1.7 | +0.9 | 5/5 | -4.7 | no |" in out
    assert "| J5 | 6 | -21.9* | -21.9* | -19.0* | 0/5 | -24.9 | yes |" in out
    assert "| S10 | - | -5.8 | -5.8 | -11.9* | 3/5 | - | no |" in out
    assert "S13" not in out
    assert "| H5r20 |" in out
    # totals exclude the r20 reruns: 3 cases, power within band in H7 and S10 only
    assert "power: 2/3 cases within +-10 %" in out
    assert "thrust: 1/3 cases within +-10 %" in out
    assert "cn: 8/15 station-cases within +-10 % over 3 runs" in out
    assert "root flap vs EAERORFB: 2 runs, mean |delta| 14.8 %, 1/2 within 10 %" in out
    # chordwise: flagged station drops out of the in-validity average; asm row kept apart
    assert "| H7 | 2 | 0.30 | 0.15 | 0.03 | 0.75 | 1 | 0.20 | 0.10 | 0.02 | 0.50 |" in out
    assert "| H7-asm | 2 |" in out
    # per-station table: 0.30 is flagged in the only plain run, so only 0.47 remains
    assert "| 0.47 | 1 | 0.20 | 0.10 | 0.300 | 0.020 | 0.50 |" in out
    assert "| 0.30 |" not in out.split("In-validity stations")[1]
    assert "mean over 1 runs, all stations" in out
    assert "| H7 | -5.3 / -7.7 | -6.5 |" in out


def test_missing_directory_fails(tmp_path):
    result = run(tmp_path / "absent")
    assert result.returncode == 2
    assert "analysis directory not found" in result.stderr
    assert result.stdout == ""


def test_grid_option_prints_compact_matrix(tmp_path):
    make_case(tmp_path, "phasevi-H7", -0.017, 0.009, [0.099, -0.025, -0.019, 0.004, 0.056])
    make_case(tmp_path, "pitch-J5", -0.219, -0.19, [-0.43, -0.18, -0.26, -0.30, -0.30])
    make_root(tmp_path, "root-H7", -4.7)
    plain = run(tmp_path)
    assert "## Matrix" not in plain.stdout
    result = run(tmp_path, "--grid")
    assert result.returncode == 0, result.stderr
    assert "| 5 m/s | 7 m/s |" in result.stdout
    assert "| H (-) | - | -1.7 / +0.9 / 5/5 / -4.7 |" in result.stdout
    assert "| J (6) | -21.9* / -19.0* / 0/5 / - | - |" in result.stdout


def test_reprocessed_r20_supersedes_drift_flagged_base(tmp_path):
    """T12: when a -r20 rerun (window start moved by 8 revolutions) exists next to
    its 4..12 base case, the rerun is the matrix cell and the totals count it
    instead of the base; both stay listed in the case table."""
    make_case(tmp_path, "phasevi-H5", -0.058, -0.065, [-0.114, -0.071, -0.102, -0.094, 0.004], drift=True)
    make_case(tmp_path, "phasevi-H5r20", -0.062, -0.068, [-0.11, -0.07, -0.09, -0.09, 0.0])
    make_case(tmp_path, "phasevi-H7", -0.017, 0.009, [0.099, -0.025, -0.019, 0.004, 0.056])
    make_root(tmp_path, "root-H5", -11.0)
    make_root(tmp_path, "root-H5r20", -11.4)
    make_root(tmp_path, "root-H7", -4.7)
    result = run(tmp_path, "--grid")
    assert result.returncode == 0, result.stderr
    out = result.stdout
    assert "| H (-) | -6.2 / -6.8 / 4/5 / -11.4 | -1.7 / +0.9 / 5/5 / -4.7 |" in out
    assert "| H5 (superseded by H5r20) |" in out
    assert "| H5r20 | - | -6.2 | -6.2 | -6.8 | 4/5 | -11.4 | no |" in out
    # totals: H5r20 and H7 (2 cases); the superseded 4..12 base is not counted
    assert "power: 2/2 cases within +-10 %" in out
    assert "cn: 9/10 station-cases within +-10 % over 2 runs" in out
