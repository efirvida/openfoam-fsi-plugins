# SPDX-License-Identifier: GPL-3.0-or-later
"""Chordwise pressure shape of the actuator surface element (asm-chordwise-pressure T5, S4).

Builds `tests/asmChordwiseShape` (links libturbinesFoam), feeds it tables written
by scripts/cpTableToFoam.py from a synthetic airfoil and compares the strip
weights with the Python reference (`strip_weights` + the documented alpha / log-Re
interpolation), checks the validity guards (status names) and that the strip
forces sum to the element force to roundoff.

Synthetic shape: dCp(x, a) = c(a) [(1 - b) 6x(1 - x) + b 2(1 - x)], b = a/10,
c(a) = 0.2 + 0.1 a (so cn_int = c): the chordwise shape moves with alpha.
"""
import csv
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

_trapz = getattr(np, "trapezoid", None) or np.trapz
ROOT = Path(__file__).resolve().parents[1]
APP_DIR = Path(__file__).resolve().parent / "asmChordwiseShape"
SCRIPTS = ROOT / "validation" / "phaseVI" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import cpTableToFoam as conv  # noqa: E402

XS = list(np.linspace(0.0, 1.0, 101))
ALPHAS = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
NOT_CONVERGED = {4.0}


def dcp_row(a, shift=0.0):
    b = a / 10.0 + shift
    c = 0.2 + 0.1 * a
    x = np.array(XS)
    return c * ((1 - b) * 6 * x * (1 - x) + b * 2 * (1 - x))


def write_csv(path, re=1_000_000, scale=1.0, shift=0.0):
    with open(path, "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["alpha_deg", "re", "surface", "x_over_c", "cp", "cl", "cd", "cm",
                    "cn_int", "converged"])
        for a in ALPHAS:
            ok = a not in NOT_CONVERGED
            d = dcp_row(a, shift) * scale
            for surface, sign in (("upper", -1.0), ("lower", 0.0)):
                for x, v in zip(XS, d):
                    w.writerow([a, re, surface, x, sign * v if ok else "", 0, 0, 0,
                                float(_trapz(d, XS)) if ok else "", 1 if ok else 0])


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    appbin = tmp_path_factory.mktemp("appbin")
    env = dict(os.environ, FOAM_USER_APPBIN=str(appbin))
    subprocess.check_call(["wmake"], cwd=APP_DIR, env=env)
    return appbin / "asmChordwiseShape", env


def query(app, table, n, alpha, re_value, alpha_max=None):
    exe, env = app
    cmd = [str(exe)]
    if alpha_max is not None:
        cmd += ["-alphaMax", str(alpha_max)]
    cmd += [str(table), str(n), str(alpha), str(re_value)]
    out = subprocess.run(cmd, cwd=APP_DIR, env=env, capture_output=True, text=True)
    return out


def parse(out):
    assert out.returncode == 0, out.stdout + out.stderr
    line = [ln for ln in out.stdout.splitlines() if ln.startswith("status=")][0]
    status = re.search(r"status=(\w+)", line).group(1)
    w = [float(v) for v in re.search(r"w=([^c]*)conservation", line).group(1).split()]
    cons = float(re.search(r"conservation=(\S+)", line).group(1))
    return status, np.array(w), cons


def reference(alpha, n, shifts_re=None, re_value=None):
    """Python reference of the documented interpolation (alpha linear, log Re linear)."""
    def at(shift):
        lo = max(a for a in ALPHAS if a <= alpha and a not in NOT_CONVERGED)
        hi = min(a for a in ALPHAS if a >= alpha and a not in NOT_CONVERGED)
        w_lo = conv.strip_weights(XS, dcp_row(lo, shift), n)
        if hi == lo:
            return w_lo
        t = (alpha - lo) / (hi - lo)
        return (1 - t) * w_lo + t * conv.strip_weights(XS, dcp_row(hi, shift), n)
    if shifts_re is None:
        return at(0.0)
    (re_a, sa), (re_b, sb) = shifts_re
    t = np.log(re_value / re_a) / np.log(re_b / re_a)
    return (1 - t) * at(sa) + t * at(sb)


@pytest.fixture(scope="module")
def table(tmp_path_factory):
    d = tmp_path_factory.mktemp("tab")
    src = d / "t.csv"
    write_csv(src)
    out = d / "t.foam"
    assert conv.main([str(src), "--profile", "TOY", "--valid-alpha", "0", "3", "-o", str(out)]) == 0
    return out


@pytest.mark.parametrize("alpha,n", [(1.5, 5), (0.0, 5), (3.0, 8), (2.25, 12)])
def test_weights_match_python_reference_and_conserve(app, table, alpha, n):
    status, w, cons = parse(query(app, table, n, alpha, 1.0e6))
    assert status == "ok"
    assert len(w) == n
    assert w.sum() == pytest.approx(1.0, abs=1e-14)
    assert w == pytest.approx(reference(alpha, n), abs=1e-10)
    assert cons < 1e-15


def test_shape_moves_with_alpha(app, table):
    _, w0, _ = parse(query(app, table, 5, 0.0, 1e6))
    _, w3, _ = parse(query(app, table, 5, 3.0, 1e6))
    # more LE loading at higher alpha (b grows): first-strip weight increases
    assert w3[0] > w0[0] + 0.02


def test_alpha_outside_validity_falls_back(app, table):
    status, w, cons = parse(query(app, table, 5, 3.5, 1e6))
    assert status == "alphaRange" and len(w) == 0 and cons == 0
    assert parse(query(app, table, 5, 3.0001, 1e6))[0] == "alphaRange"


def test_caller_can_narrow_validity(app, table):
    assert parse(query(app, table, 5, 1.5, 1e6, alpha_max=1.0))[0] == "alphaRange"
    assert parse(query(app, table, 5, 1.5, 1e6, alpha_max=2.0))[0] == "ok"


def test_single_re_table_is_used_at_any_re(app, table):
    a = parse(query(app, table, 5, 1.5, 1e5))
    b = parse(query(app, table, 5, 1.5, 1e9))
    assert a[0] == b[0] == "ok" and a[1] == pytest.approx(b[1], abs=1e-15)


def test_non_converged_gap_falls_back(app, tmp_path):
    src, out = tmp_path / "t.csv", tmp_path / "t.foam"
    write_csv(src)
    assert conv.main([str(src), "--valid-alpha", "0", "6", "-o", str(out)]) == 0
    assert parse(query(app, out, 5, 3.5, 1e6))[0] == "alphaGap"
    assert parse(query(app, out, 5, 2.5, 1e6))[0] == "ok"  # 2 and 3 are both converged


def test_low_load_falls_back(app, tmp_path):
    src, out = tmp_path / "t.csv", tmp_path / "t.foam"
    write_csv(src, scale=0.1)  # cn_int 0.02..0.05 < minTotalCn 0.1
    assert conv.main([str(src), "--valid-alpha", "0", "3", "-o", str(out)]) == 0
    status, w, _ = parse(query(app, out, 5, 1.5, 1e6))
    assert status == "lowLoad" and len(w) == 0


def test_multi_re_interpolates_in_log_re(app, tmp_path):
    a, b, out = tmp_path / "a.csv", tmp_path / "b.csv", tmp_path / "t.foam"
    write_csv(a, re=500_000, shift=0.0)
    write_csv(b, re=2_000_000, shift=0.2)
    assert conv.main([str(a), str(b), "--valid-alpha", "0", "3", "-o", str(out)]) == 0
    status, w, _ = parse(query(app, out, 5, 1.5, 1.0e6))
    assert status == "ok"
    assert w == pytest.approx(
        reference(1.5, 5, ((500_000, 0.0), (2_000_000, 0.2)), 1.0e6), abs=1e-10)
    assert parse(query(app, out, 5, 1.5, 1.0e5))[0] == "reRange"
    assert parse(query(app, out, 5, 1.5, 1.0e7))[0] == "reRange"
    # at the table Reynolds numbers the corresponding table is returned
    wa = parse(query(app, out, 5, 1.5, 500_000))[1]
    assert wa == pytest.approx(reference(1.5, 5), abs=1e-10)


def test_missing_table_is_fatal(app, tmp_path):
    out = query(app, tmp_path / "nope.foam", 5, 1.0, 1e6)
    assert out.returncode != 0 and "Cannot open chordwise pressure table" in out.stdout + out.stderr


def test_valid_alpha_outside_table_is_fatal(app, table, tmp_path):
    bad = tmp_path / "bad.foam"
    bad.write_text(re.sub(r"validAlpha \([^)]*\)", "validAlpha (0 99)", table.read_text()))
    out = query(app, bad, 5, 1.0, 1e6)
    assert out.returncode != 0 and "validAlpha" in out.stdout + out.stderr


def shift_of(app, table, n, alpha, re_value=1e6):
    exe, env = app
    out = subprocess.run([str(exe), "-sampleShift", str(table), str(n), str(alpha), str(re_value)],
                         cwd=APP_DIR, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
    return float(re.search(r"shift=(\S+)", out.stdout).group(1))


def test_sample_shift_is_the_force_centroid_minus_half_chord(app, table):
    # T7 (S5): shift = sum_k w_k (k + 0.5)/N - 0.5 of the deposited fractions
    for alpha, n in ((0.0, 5), (3.0, 10), (1.5, 8)):
        _, w, _ = parse(query(app, table, n, alpha, 1e6))
        expected = float(np.sum(w * (np.arange(n) + 0.5) / n) - 0.5)
        assert shift_of(app, table, n, alpha) == pytest.approx(expected, abs=1e-12)
    # the toy shape is LE-loaded and more so with alpha: centroid upstream of mid-chord
    assert shift_of(app, table, 10, 3.0) < shift_of(app, table, 10, 0.0) < 0.0


def test_sample_shift_is_zero_for_the_uniform_split(app, table):
    # a fallback keeps the uniform strip fractions: no shift
    assert shift_of(app, table, 5, 3.5) == 0.0  # alphaRange


def test_sample_shift_line_is_absent_without_the_option(app, table):
    out = query(app, table, 5, 1.5, 1e6)
    assert "shift=" not in out.stdout
