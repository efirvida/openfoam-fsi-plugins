# SPDX-License-Identifier: GPL-3.0-or-later
"""summarizeExtension.py: model selection for the ASM / asm-mesh validation matrix."""

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "validation" / "phaseVI" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import summarizeExtension as se  # noqa: E402


def write_case(root: Path, name: str, model: str, power: float) -> None:
    d = root / name
    d.mkdir(parents=True)
    (d / "turbine_comparison.csv").write_text(
        "model,quantity,sim,experiment,delta_frac,band_frac,within_band,units\n"
        f"{model},power,1,1,{power},0,yes,kW\n"
        f"{model},torque,1,1,{power},0,yes,Nm\n"
        f"{model},thrust,1,1,0.01,0,yes,N\n")
    (d / "spanwise_comparison.csv").write_text(
        "model,r_over_R,c_ref_n,cn_exp,dcn_frac,within_band\n"
        f"{model},0.30,1,1,0.12,no\n"
        f"{model},0.47,1,1,-0.02,yes\n")


def run(capsys, argv):
    code = se.main(argv)
    return code, capsys.readouterr()


def test_model_asm_reads_asm_rows(tmp_path, capsys):
    write_case(tmp_path, "phasevi-S7", "asm", -0.0169)
    code, out = run(capsys, [str(tmp_path), "--model", "asm"])
    assert code == 0
    assert out.err == ""
    assert "| S7 | - | -1.7 |" in out.out
    assert "1/2" in out.out
    assert "v1.4 ASM" in out.out


def test_default_model_is_alm_and_ignores_asm_rows(tmp_path, capsys):
    write_case(tmp_path, "phasevi-S7", "alm", -0.0161)
    write_case(tmp_path, "phasevi-H7", "asm", -0.0500)
    code, out = run(capsys, [str(tmp_path)])
    assert code == 0
    assert "| S7 | - | -1.6 |" in out.out
    assert "-5.0" not in out.out
    assert "v1.4 ALM" in out.out


def test_unknown_model_is_rejected(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc:
        se.main([str(tmp_path), "--model", "bem"])
    assert exc.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def test_r20_run_without_base_counts_in_totals(tmp_path, capsys):
    # The ASM matrix ran H5/H6 only as -r20 (no 4..12 base): they still carry the cell.
    write_case(tmp_path, "phasevi-S7", "asm", -0.0169)
    write_case(tmp_path, "phasevi-H5r20", "asm", -0.0670)
    code, out = run(capsys, [str(tmp_path), "--model", "asm"])
    assert code == 0
    assert "power: 2/2 cases" in out.out
    assert "cn: 2/4 station-cases within +-10 % over 2 runs" in out.out


def test_r20_with_base_supersedes_base(tmp_path, capsys):
    write_case(tmp_path, "phasevi-H5", "alm", -0.0580)
    write_case(tmp_path, "phasevi-H5r20", "alm", -0.0660)
    code, out = run(capsys, [str(tmp_path)])
    assert code == 0
    assert "| H5 (superseded by H5r20) |" in out.out
    assert "power: 1/1 cases" in out.out


STALL = "phasevi-S20-var-tip-pitch-dag-sorensen-total-neartip"


def test_stall_case_listed_apart_and_not_counted(tmp_path, capsys):
    write_case(tmp_path, "phasevi-S7", "alm", -0.0161)
    write_case(tmp_path, STALL, "alm", -0.8583)
    code, out = run(capsys, [str(tmp_path)])
    assert code == 0
    assert out.err == ""
    stall = out.out.split("## Stall limitations")[1].split("\n## ")[0]
    assert "| S20 | -85.8 | -85.8 | +1.0 | no |" in stall
    assert "power: 1/1 cases within +-10 %" in out.out
    validation = out.out.split("## Stall limitations")[0]
    assert "| S20 |" not in validation


def test_no_stall_section_without_stall_cases(tmp_path, capsys):
    write_case(tmp_path, "phasevi-S7", "alm", -0.0161)
    code, out = run(capsys, [str(tmp_path)])
    assert code == 0
    assert "Stall limitations" not in out.out
    assert "power: 1/1 cases within +-10 %" in out.out
