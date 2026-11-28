# SPDX-License-Identifier: GPL-3.0-or-later
"""Chordwise pressure shape in a running actuatorSurfaceElement (asm-chordwise-pressure T5, S4).

`tests/asmChordwisePressure` is the one-blade rotor of asmTipEpsilon with surface
elements, run for two time steps with the committed S809 Re 1e6 table
(valid alpha -5..14 deg) and without the `chordwisePressure` block. The flow angle
falls from the root to the tip, so the tip element is inside the validity range
(shape used) and the others fall back to the uniform split.

 - the shape changes only the chordwise distribution: the element forces of the
   first step (computed before any deposition) are identical, and the integrated
   force field agrees to the kernel-discretisation level (1e-3);
 - the per-element chordwise output carries fractions that sum to one, LE-loaded
   at 12 deg for the tip element and uniform (shape_used 0) elsewhere;
 - no `chordwisePressure` block: no chordwise output (byte-identical behaviour is
   checked against the pre-change library in the T5 log, not here);
 - an unreadable table is a fatal error naming the file.
"""

import csv
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    not (os.environ.get("WM_PROJECT_VERSION") and shutil.which("pimpleFoam")),
    reason="OpenFOAM environment not loaded",
)

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "asmChordwisePressure"
TABLE = HERE.parent / "validation" / "phaseVI" / "data" / "airfoil-cp" / "S809_Re1M_cp.foam"
TIP = "turbine.blade1.element5"
CHORD_DIR = Path("postProcessing") / "actuatorLineElementsChordwise" / "0"
ELEM_DIR = Path("postProcessing") / "actuatorLineElements" / "0"


def run_case(tmp_path, flag, with_table=True):
    case = tmp_path / flag.lstrip("-")
    shutil.copytree(SOURCE, case)
    if with_table:
        shutil.copy(TABLE, case / "system" / TABLE.name)
    proc = subprocess.run(["./Allrun", flag], cwd=case, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, universal_newlines=True)
    log = case / "log.pimpleFoam"
    return case, proc.returncode, log.read_text() if log.is_file() else proc.stdout


def rows(path):
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle))


def first_force_integral(case):
    text = (case / "postProcessing" / "forceIntegral" / "0" / "volFieldValue.dat").read_text()
    line = [ln for ln in text.splitlines() if ln and not ln.startswith("#")][0]
    return [float(v) for v in re.search(r"\(([^)]*)\)", line).group(1).split()]


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("cp")
    shape, rc1, log1 = run_case(tmp, "-shape")
    off, rc2, log2 = run_case(tmp, "-off")
    assert rc1 == 0, log1[-3000:]
    assert rc2 == 0, log2[-3000:]
    return shape, off, log1


def test_tip_element_uses_the_shape_and_the_others_fall_back(runs):
    shape, _, log = runs
    tip = rows(shape / CHORD_DIR / f"{TIP}.csv")
    assert len(tip) == 2
    for row in tip:
        w = [float(row[f"w{k}"]) for k in range(5)]
        assert row["shape_used"] == "1" and row["reason"] == "ok"
        assert sum(w) == pytest.approx(1.0, abs=1e-5)  # CSV carries 6 significant digits
        assert w[0] > 0.4 and w == sorted(w, reverse=True)  # suction-peak, LE-loaded at 12 deg
    inner = rows(shape / CHORD_DIR / "turbine.blade1.element0.csv")
    for row in inner:
        assert row["shape_used"] == "0" and row["reason"] == "alphaRange"
        assert [float(row[f"w{k}"]) for k in range(5)] == pytest.approx([0.2] * 5)
    assert "chordwise pressure shape used 2 times, uniform fallback 0" in log
    assert "uniform fallback 2 (alphaRange 2)" in log


def test_only_the_distribution_changes(runs):
    shape, off, _ = runs
    a = rows(shape / ELEM_DIR / f"{TIP}.csv")[0]
    b = rows(off / ELEM_DIR / f"{TIP}.csv")[0]
    assert a == b  # step 1: force computed before the deposit
    fs, fo = first_force_integral(shape), first_force_integral(off)
    assert fs == pytest.approx(fo, rel=1e-3)
    assert fs != fo  # but the field is not the uniform one


def test_without_the_block_there_is_no_chordwise_output(runs):
    _, off, _ = runs
    assert not (off / "postProcessing" / "actuatorLineElementsChordwise").exists()


def test_unreadable_table_is_fatal_and_names_the_file(tmp_path):
    _, rc, log = run_case(tmp_path, "-shape", with_table=False)
    assert rc != 0
    assert "Cannot open chordwise pressure table" in log and "S809_Re1M_cp.foam" in log


def test_sample_shift_moves_only_the_sampling_after_the_first_step(tmp_path):
    # T7 (S5): sampleShift on shifts the sample points by the centroid of the
    # previous step's fractions; step 1 still has the uniform fractions (no
    # shift), so it equals the default; step 2 differs. Explicit `sampleShift off`
    # is the default (identical element output, no log line).
    shape, _, _ = run_case(tmp_path, "-shape")[0], None, None
    shift, rc, log = run_case(tmp_path, "-shift")
    assert rc == 0, log[-3000:]
    base, rc0, log0 = run_case(tmp_path, "-shiftoff")
    assert rc0 == 0, log0[-3000:]
    a = rows(shift / ELEM_DIR / f"{TIP}.csv")
    b = rows(base / ELEM_DIR / f"{TIP}.csv")
    c = rows(shape / ELEM_DIR / f"{TIP}.csv")
    assert a[0] == b[0]
    assert a[1] != b[1]
    assert b == c  # sampleShift off is bitwise the default
    assert len(re.findall(rf"{re.escape(TIP)}: chordwise sample shift on", log)) == 1
    assert "chordwise sample shift" not in log0
    # LE-loaded fractions (x_c < 0.5): the shift is negative, logged once per element
    m = re.search(rf"{re.escape(TIP)}: chordwise sample shift \(x_c - 0.5\) = (\S+)", log)
    assert m and -0.5 < float(m.group(1)) < 0.0
