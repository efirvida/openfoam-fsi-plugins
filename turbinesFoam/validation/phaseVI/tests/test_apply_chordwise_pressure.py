# SPDX-License-Identifier: GPL-3.0-or-later
"""applyChordwisePressure.py: opt-in chordwise pressure shape in a rendered ASM run
(asm-chordwise-pressure T5). Checked through the CLI only."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "applyChordwisePressure.py"
TABLE = ROOT / "data" / "airfoil-cp" / "S809_Re1M_cp.foam"
RUNPHASE = ROOT / "scripts" / "runPhaseVI.sh"


def make_run(tmp_path: Path, twin="fvOptions.ASM") -> Path:
    run = tmp_path / "run"
    (run / "system").mkdir(parents=True)
    shutil.copy(ROOT / "case" / "system" / twin, run / "system" / "fvOptions")
    return run


def apply(run: Path, *extra):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--run-dir", str(run), "--table", str(TABLE), *extra],
        capture_output=True, text=True)


def test_inserts_block_in_the_s809_profile_and_stages_the_table(tmp_path):
    run = make_run(tmp_path)
    before = (run / "system" / "fvOptions").read_text()
    r = apply(run)
    assert r.returncode == 0, r.stderr
    after = (run / "system" / "fvOptions").read_text()
    assert (run / "system" / TABLE.name).read_bytes() == TABLE.read_bytes()
    block = re.search(r"chordwisePressure\s*\{([^}]*)\}", after).group(1)
    assert re.search(r"active\s+on;", block)
    assert f'table "system/{TABLE.name}";' in block
    assert "alphaMax" not in block
    # inside S809, not in cylinder; nothing else changed
    s809 = after[after.rindex("S809\n"):after.rindex("cylinder {")]
    assert "chordwisePressure" in s809
    assert after.replace(re.search(r"\n *chordwisePressure\s*\{[^}]*\}", after).group(0), "") == before


def test_alpha_max_is_written(tmp_path):
    run = make_run(tmp_path)
    assert apply(run, "--alpha-max", "12").returncode == 0
    assert re.search(r"alphaMax\s+12;", (run / "system" / "fvOptions").read_text())


def test_second_application_is_refused_and_leaves_the_case(tmp_path):
    run = make_run(tmp_path)
    assert apply(run).returncode == 0
    snapshot = (run / "system" / "fvOptions").read_text()
    r = apply(run)
    assert r.returncode == 2 and "already" in r.stderr
    assert (run / "system" / "fvOptions").read_text() == snapshot


def test_alm_case_is_refused(tmp_path):
    run = make_run(tmp_path, "fvOptions.ALM")
    before = (run / "system" / "fvOptions").read_text()
    r = apply(run)
    assert r.returncode == 2 and "actuatorSurfaceElement" in r.stderr
    assert (run / "system" / "fvOptions").read_text() == before


def test_asm_mesh_case_is_refused(tmp_path):
    run = make_run(tmp_path, "fvOptions.ASM-MESH")
    r = apply(run)
    assert r.returncode == 2


def test_missing_profile_or_table_exit_2(tmp_path):
    run = make_run(tmp_path)
    r = apply(run, "--profile", "NACA0012")
    assert r.returncode == 2 and "NACA0012" in r.stderr
    r = subprocess.run([sys.executable, str(SCRIPT), "--run-dir", str(run), "--table",
                        str(tmp_path / "nope.foam")], capture_output=True, text=True)
    assert r.returncode == 2 and "not found" in r.stderr


def test_committed_s809_table_is_in_the_foam_format():
    text = TABLE.read_text()
    assert re.search(r"^profile\s+S809;", text, re.M)
    assert re.search(r"^validAlpha\s+\(-5 14\);", text, re.M)


def test_run_script_documents_and_validates_the_flag():
    text = RUNPHASE.read_text()
    assert "--chordwise-pressure" in text
    r = subprocess.run(["sh", str(RUNPHASE), "-m", "alm", "-u", "7", "--chordwise-pressure", "on"],
                       capture_output=True, text=True)
    assert r.returncode == 2 and "ASM" in r.stderr
    r = subprocess.run(["sh", str(RUNPHASE), "-m", "asm", "-u", "7", "--chordwise-pressure", "maybe"],
                       capture_output=True, text=True)
    assert r.returncode == 2 and "on or off" in r.stderr
