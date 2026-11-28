# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for validation/phaseVI/scripts/cpTableToFoam.py (odd/tasks/asm-chordwise-pressure.md T5).

Converts the airfoil_cp_table.py CSV into the OpenFOAM dictionary read by
`chordwisePressureTable` (ASM chordwise deposition). Checked through the CLI and
the `strip_weights` reference used to cross-check the C++ implementation.
"""
import csv
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

SCRIPT = (Path(__file__).resolve().parents[1] / "validation" / "phaseVI" / "scripts"
          / "cpTableToFoam.py")
sys.path.insert(0, str(SCRIPT.parent))

XS = [0.0, 0.25, 0.5, 0.75, 1.0]
ALPHAS = [0.0, 1.0, 2.0, 3.0, 4.0]
NOT_CONVERGED = {3.0}


def write_csv(path, re=1_000_000, alphas=ALPHAS, xs=XS, scale=1.0):
    with open(path, "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["alpha_deg", "re", "surface", "x_over_c", "cp", "cl", "cd", "cm",
                    "cn_int", "converged"])
        for a in alphas:
            ok = a not in NOT_CONVERGED
            c = (0.2 + 0.1 * a) * scale
            for surface, k in (("upper", -4.0), ("lower", 2.0)):
                for x in xs:
                    w.writerow([a, re, surface, x, (k * c * x * (1 - x)) if ok else "",
                                0, 0, 0, 0.9375 * c if ok else "", 1 if ok else 0])


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                          capture_output=True, text=True)


def parse_list(text, key):
    body = re.search(rf"^\s*{key}\s*\((.*?)\);", text, re.S | re.M).group(1)
    return [float(v) for v in re.findall(r"[-+0-9.eE]+", body)]


def test_converged_rows_only_and_format(tmp_path):
    src, out = tmp_path / "t.csv", tmp_path / "t.foam"
    write_csv(src)
    r = run(src, "--profile", "TOY", "-o", out)
    assert r.returncode == 0, r.stderr
    text = out.read_text()
    assert "FoamFile" in text and re.search(r"object\s+chordwiseCp;", text)
    assert re.search(r"^profile\s+TOY;", text, re.M)
    assert parse_list(text, "x") == XS
    block = text[text.index("tables"):]
    assert parse_list(block, "alpha") == [0.0, 1.0, 2.0, 4.0]  # 3.0 dropped
    assert re.search(r"^\s*Re\s+1000000;", block, re.M)
    # cpUpper/cpLower: one list of len(XS) per kept alpha
    up = re.search(r"cpUpper\s*\((.*?)\n\s*\);", block, re.S).group(1)
    assert len(re.findall(r"\(", up)) == 4
    nums = [float(v) for v in re.findall(r"[-+0-9.eE]+", up)]
    assert len(nums) == 4 * len(XS)
    # alpha 1.0 (second row): c = 0.3, Cp_upper(0.5) = -4*0.3*0.25
    assert nums[len(XS) + 2] == pytest.approx(-0.3, abs=1e-9)


def test_valid_alpha_defaults_to_contiguous_converged_range(tmp_path):
    src, out = tmp_path / "t.csv", tmp_path / "t.foam"
    write_csv(src)
    assert run(src, "-o", out).returncode == 0
    # first gap at 3.0: the attached range ends at the last alpha before it
    assert parse_list(out.read_text(), "validAlpha") == [0.0, 2.0]


def test_valid_alpha_override_and_outside_table_is_rejected(tmp_path):
    src, out = tmp_path / "t.csv", tmp_path / "t.foam"
    write_csv(src)
    assert run(src, "--valid-alpha", "0.5", "1.5", "-o", out).returncode == 0
    assert parse_list(out.read_text(), "validAlpha") == [0.5, 1.5]
    bad = run(src, "--valid-alpha", "0", "9", "-o", tmp_path / "b.foam")
    assert bad.returncode == 2 and "outside" in bad.stderr
    assert not (tmp_path / "b.foam").exists()


def test_multiple_reynolds_numbers_sorted(tmp_path):
    a, b, out = tmp_path / "a.csv", tmp_path / "b.csv", tmp_path / "t.foam"
    write_csv(a, re=2_000_000, scale=1.1)
    write_csv(b, re=500_000)
    assert run(a, b, "-o", out).returncode == 0
    text = out.read_text()
    res = [float(v) for v in re.findall(r"^\s*Re\s+([0-9.eE+]+);", text, re.M)]
    assert res == [500000.0, 2000000.0]


def test_inconsistent_x_grid_is_an_error(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    write_csv(a)
    write_csv(b, re=2_000_000, xs=[0.0, 0.3, 0.5, 0.75, 1.0])
    r = run(a, b, "-o", tmp_path / "t.foam")
    assert r.returncode == 2 and "x/c grid" in r.stderr


def test_x_grid_must_span_leading_to_trailing_edge(tmp_path):
    a = tmp_path / "a.csv"
    write_csv(a, xs=[0.1, 0.3, 0.5, 0.75, 1.0])
    r = run(a, "-o", tmp_path / "t.foam")
    assert r.returncode == 2 and "0 and 1" in r.stderr


def test_missing_input_exit_2(tmp_path):
    r = run(tmp_path / "nope.csv", "-o", tmp_path / "t.foam")
    assert r.returncode == 2 and "not found" in r.stderr


def test_strip_weights_sum_to_one_and_follow_the_shape():
    import cpTableToFoam as mod
    x = np.linspace(0, 1, 101)
    dcp = 6 * x * (1 - x) * 0.4  # parabola, centroid 0.5
    w = mod.strip_weights(x, dcp, 5)
    assert w.sum() == pytest.approx(1.0, abs=1e-14)
    assert w == pytest.approx(w[::-1], abs=1e-12)  # symmetric
    assert w[2] > w[1] > w[0]
    # exact: integral of 6x(1-x) over [0,0.2] = 0.104, total 1
    assert w[0] == pytest.approx(0.104, abs=1e-4)


def test_strip_weights_uniform_dcp_is_uniform_and_n_arbitrary():
    import cpTableToFoam as mod
    x = np.array([0.0, 0.3, 1.0])
    w = mod.strip_weights(x, np.array([2.0, 2.0, 2.0]), 4)
    assert w == pytest.approx([0.25] * 4, abs=1e-14)


def test_strip_weights_zero_load_is_an_error():
    import cpTableToFoam as mod
    with pytest.raises(ValueError):
        mod.strip_weights(np.array([0.0, 1.0]), np.array([0.0, 0.0]), 3)
