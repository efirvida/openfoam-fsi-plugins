# SPDX-License-Identifier: GPL-3.0-or-later
"""Cp_upper / Cp_lower accessor of chordwisePressureTable (fsi-surface-pressure-forces T3, S1/S5).

Builds `tests/chordwiseCpSides` (links libturbinesFoam from FOAM_USER_LIBBIN) and checks
`sideProfileAt` / `cpSides` against the Python reference (rows interpolated linearly in
alpha and log Re, np.interp in x/c), the shared validity statuses, and that the committed
S809 table is exactly what cpTableToFoam.py writes from its CSV (S5: the table format is
unchanged, so the strip weights of existing tables are unchanged).

Synthetic airfoil: dCp(x, a) = c(a) [(1 - b) 6x(1 - x) + b 2(1 - x)], Cp_upper = -0.6 dCp
+ 0.05 sin(pi x), Cp_lower = Cp_upper + dCp, so the sides differ in shape from dCp.
"""
import csv
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = Path(__file__).resolve().parent / "chordwiseCpSides"
SCRIPTS = ROOT / "validation" / "phaseVI" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import cpTableToFoam as conv  # noqa: E402

XS = list(np.linspace(0.0, 1.0, 101))
ALPHAS = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
NOT_CONVERGED = {4.0}


def rows(a, shift=0.0, scale=1.0):
    b = a / 10.0 + shift
    c = (0.2 + 0.1 * a) * scale
    x = np.array(XS)
    d = c * ((1 - b) * 6 * x * (1 - x) + b * 2 * (1 - x))
    upper = -0.6 * d + 0.05 * np.sin(np.pi * x)
    return upper, upper + d


def write_csv(path, re=1_000_000, scale=1.0, shift=0.0):
    with open(path, "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["alpha_deg", "re", "surface", "x_over_c", "cp", "cl", "cd", "cm",
                    "cn_int", "converged"])
        for a in ALPHAS:
            ok = a not in NOT_CONVERGED
            up, lo = rows(a, shift, scale)
            for surface, cp in (("upper", up), ("lower", lo)):
                for x, v in zip(XS, cp):
                    w.writerow([a, re, surface, x, v if ok else "", 0, 0, 0,
                                conv.cn_int(XS, up, lo) if ok else "", 1 if ok else 0])


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    appbin = tmp_path_factory.mktemp("appbin")
    env = dict(os.environ, FOAM_USER_APPBIN=str(appbin))
    subprocess.check_call(["wmake"], cwd=APP_DIR, env=env)
    return appbin / "chordwiseCpSides", env


def query(app, table, alpha, re_value, xq=(0.5,), alpha_max=None, gap=None):
    exe, env = app
    cmd = [str(exe)]
    if alpha_max is not None:
        cmd += ["-alphaMax", str(alpha_max)]
    if gap is not None:
        cmd += ["-gap", str(gap)]
    cmd += ["-x", "(" + " ".join(map(str, xq)) + ")"]
    if float(alpha) < 0:  # a negative angle cannot be a positional argument
        cmd += ["-alpha", str(alpha)]
        alpha = 0
    cmd += [str(table), str(alpha), str(re_value)]
    return subprocess.run(cmd, cwd=APP_DIR, env=env, capture_output=True, text=True)


def parse(out):
    assert out.returncode == 0, out.stdout + out.stderr
    line = [ln for ln in out.stdout.splitlines() if ln.startswith("status=")][0]
    status = re.search(r"status=(\w+)", line).group(1)
    if status != "ok":
        return status, None
    cn = float(re.search(r"cn=(\S+)", line).group(1))
    u = [float(v) for v in re.search(r" u=(.*?) l=", line).group(1).split()]
    lo = [float(v) for v in re.search(r" l=(.*?) one=", line).group(1).split()]
    one = re.search(r"one=(\w+) (\S+) (\S+)", line)
    return status, dict(cn=cn, u=np.array(u), l=np.array(lo),
                        one=(one.group(1), float(one.group(2)), float(one.group(3))))


def reference(alpha, shifts_re=None, re_value=None):
    """Rows (upper, lower) by the documented interpolation: alpha linear, log Re linear."""
    def at(shift):
        lo = max(a for a in ALPHAS if a <= alpha and a not in NOT_CONVERGED)
        hi = min(a for a in ALPHAS if a >= alpha and a not in NOT_CONVERGED)
        u0, l0 = rows(lo, shift)
        if hi == lo:
            return u0, l0
        t = (alpha - lo) / (hi - lo)
        u1, l1 = rows(hi, shift)
        return (1 - t) * u0 + t * u1, (1 - t) * l0 + t * l1
    if shifts_re is None:
        return at(0.0)
    (re_a, sa), (re_b, sb) = shifts_re
    t = np.log(re_value / re_a) / np.log(re_b / re_a)
    (ua, la), (ub, lb) = at(sa), at(sb)
    return (1 - t) * ua + t * ub, (1 - t) * la + t * lb


def make_table(tmp_path, valid="0 3", fill_gap="0", **kw):  # fill off = converter default
    src, out = tmp_path / "t.csv", tmp_path / "t.foam"
    write_csv(src, **kw)
    assert conv.main([str(src), "--profile", "TOY", "--valid-alpha", *valid.split(),
                      "--fill-gap", fill_gap, "-o", str(out)]) == 0
    return out


@pytest.fixture(scope="module")
def table(tmp_path_factory):
    return make_table(tmp_path_factory.mktemp("tab"))


XQ = [0.0, 0.003, 0.25, 0.5, 0.7312, 0.999, 1.0]


@pytest.mark.parametrize("alpha", [0.0, 1.0, 1.5, 3.0, 2.25])
def test_sides_match_python_reference_at_arbitrary_xc(app, table, alpha):
    status, r = parse(query(app, table, alpha, 1e6, XQ))
    assert status == "ok"
    up, lo = reference(alpha)
    assert r["u"] == pytest.approx(conv.cp_at(XS, up, XQ), abs=1e-7)
    assert r["l"] == pytest.approx(conv.cp_at(XS, lo, XQ), abs=1e-7)
    assert r["cn"] == pytest.approx(conv.cn_int(XS, up, lo), abs=1e-7)


def test_tabulated_alpha_returns_the_stored_row_exactly(app, table):
    _, r = parse(query(app, table, 2.0, 1e6, XS))
    up, lo = rows(2.0)
    assert r["u"] == pytest.approx(up, abs=1e-7)  # file written with %.8g
    assert r["l"] == pytest.approx(lo, abs=1e-7)
    # lower - upper reproduces the dCp whose integral is cn
    assert r["cn"] == pytest.approx(conv.cn_int(XS, up, lo), abs=1e-6)


def test_cp_sides_shortcut_equals_profile(app, table):
    _, r = parse(query(app, table, 1.5, 1e6, [0.3141, 0.9]))
    status, cu, cl = r["one"]
    assert status == "ok"
    assert cu == r["u"][0] and cl == r["l"][0]


def test_x_outside_the_chord_is_clamped(app, table):
    _, r = parse(query(app, table, 1.5, 1e6, [-0.2, 0.0, 1.0, 1.7]))
    assert r["u"][0] == r["u"][1] and r["u"][2] == r["u"][3]
    assert r["l"][0] == r["l"][1] and r["l"][2] == r["l"][3]


def test_statuses_follow_strip_weights_rules(app, table):
    assert parse(query(app, table, 3.5, 1e6))[0] == "alphaRange"
    assert parse(query(app, table, 3.0001, 1e6))[0] == "alphaRange"
    assert parse(query(app, table, 1.5, 1e6, alpha_max=1.0))[0] == "alphaRange"
    assert parse(query(app, table, 1.5, 1e6, alpha_max=2.0))[0] == "ok"
    # single-Re table is used at every Re
    a, b = parse(query(app, table, 1.5, 1e5)), parse(query(app, table, 1.5, 1e9))
    assert a[0] == b[0] == "ok" and a[1]["u"] == pytest.approx(b[1]["u"], abs=1e-15)


def test_non_converged_gap_and_tabulated_row_next_to_it(app, tmp_path):
    out = make_table(tmp_path, valid="0 6")
    assert parse(query(app, out, 3.5, 1e6))[0] == "alphaGap"
    assert parse(query(app, out, 2.5, 1e6))[0] == "ok"
    # exactly at a converged alpha the gap to the neighbour does not matter
    assert parse(query(app, out, 3.0, 1e6))[0] == "ok"
    assert parse(query(app, out, 3.5, 1e6, gap=3.0))[0] == "ok"


def test_isolated_gap_filled_by_the_converter_is_valid(app, tmp_path):
    """L9: the default converter interpolates the single unconverged row (4 between 3 and 5)."""
    out = make_table(tmp_path, valid="0 6", fill_gap="1")
    assert "interpolatedRows" in out.read_text()
    status, r = parse(query(app, out, 3.5, 1e6, XQ))
    assert status == "ok"
    u3, l3 = rows(3.0)
    u5, l5 = rows(5.0)
    # alpha 3.5 lies between the converged row 3 and the filled row 4 (= mean of 3 and 5)
    up, lo = 0.75 * u3 + 0.25 * u5, 0.75 * l3 + 0.25 * l5
    assert r["u"] == pytest.approx(conv.cp_at(XS, up, XQ), abs=1e-7)
    assert r["l"] == pytest.approx(conv.cp_at(XS, lo, XQ), abs=1e-7)


def test_low_load_falls_back(app, tmp_path):
    out = make_table(tmp_path, scale=0.1)  # cn_int 0.02..0.05 < minTotalCn 0.1
    assert parse(query(app, out, 1.5, 1e6))[0] == "lowLoad"


def test_multi_re_interpolates_in_log_re(app, tmp_path):
    a, b, out = tmp_path / "a.csv", tmp_path / "b.csv", tmp_path / "t.foam"
    write_csv(a, re=500_000, shift=0.0)
    write_csv(b, re=2_000_000, shift=0.2)
    assert conv.main([str(a), str(b), "--valid-alpha", "0", "3", "-o", str(out)]) == 0
    status, r = parse(query(app, out, 1.5, 1.0e6, XQ))
    assert status == "ok"
    up, lo = reference(1.5, ((500_000, 0.0), (2_000_000, 0.2)), 1.0e6)
    assert r["u"] == pytest.approx(conv.cp_at(XS, up, XQ), abs=1e-7)
    assert r["l"] == pytest.approx(conv.cp_at(XS, lo, XQ), abs=1e-7)
    assert r["cn"] == pytest.approx(conv.cn_int(XS, up, lo), abs=1e-7)
    assert parse(query(app, out, 1.5, 1.0e5))[0] == "reRange"
    assert parse(query(app, out, 1.5, 1.0e7))[0] == "reRange"
    # at a table Reynolds number that table is returned
    _, ra = parse(query(app, out, 1.5, 500_000, XQ))
    assert ra["u"] == pytest.approx(conv.cp_at(XS, reference(1.5)[0], XQ), abs=1e-7)


def test_python_references():
    x = np.array([0.0, 0.5, 1.0])
    assert conv.cn_int(x, [0, 0, 0], [1, 1, 1]) == pytest.approx(1.0)
    assert conv.cn_int(x, [-1, 0, 1], [1, 0, -1]) == pytest.approx(0.0)
    assert list(conv.cp_at(x, [0, 2, 0], [-1, 0.25, 0.5, 2])) == pytest.approx([0, 1, 2, 0])


def test_committed_s809_table_is_what_the_converter_writes(tmp_path):
    """S5: the .foam format is unchanged; the committed table regenerates byte for byte."""
    data = ROOT / "validation" / "phaseVI" / "data" / "airfoil-cp"
    out = tmp_path / "S809_Re1M_cp.foam"
    assert conv.main([str(data / "S809_Re1M_cp.csv"), "--profile", "S809",
                      "--valid-alpha", "-5", "14", "-o", str(out)]) == 0
    assert out.read_text() == (data / "S809_Re1M_cp.foam").read_text()
    text = out.read_text()
    assert "cpUpper" in text and "cpLower" in text


def test_s809_cn_int_matches_the_csv_column(app):
    data = ROOT / "validation" / "phaseVI" / "data" / "airfoil-cp"
    foam = data / "S809_Re1M_cp.foam"
    with open(data / "S809_Re1M_cp.csv", newline="") as handle:
        by_alpha = {}
        for row in csv.DictReader(handle):
            if row["converged"].strip() in ("1", "1.0", "True", "true") and row["cn_int"]:
                by_alpha[float(row["alpha_deg"])] = float(row["cn_int"])
    for alpha in (2.0, 8.0, 12.0):
        status, r = parse(query(app, foam, alpha, 1e6))
        assert status == "ok"
        assert r["cn"] == pytest.approx(by_alpha[alpha], abs=1e-4)


# ---- the C++ loader on every committed IEA table (fsi-surface-pressure-forces T6b) ----
IEA_TABLES = sorted(
    p for rig in ("iea15mw", "iea22mw")
    for p in (ROOT / "validation" / rig / "data" / "airfoil-cp").glob("*_cp.foam"))


def parse_foam_table(path):
    """-> (x, validAlpha, {Re: (alphas, upper rows, lower rows)}) from a chordwiseCp file."""
    text = path.read_text()
    x = np.array(re.search(r"\nx \(([^)]*)\);", text).group(1).split(), float)
    valid = tuple(float(v) for v in re.search(r"validAlpha \(([^)]*)\);", text).group(1).split())
    tables = {}
    for m in re.finditer(r"Re(\d+)\s*\{\s*Re [^;]*;\s*alpha \(([^)]*)\);\s*cpUpper\s*\((.*?)\);\s*"
                         r"cpLower\s*\((.*?)\);", text, re.S):
        def grid(block):
            return np.array([[float(v) for v in ln.strip(" ()").split()]
                             for ln in block.strip().splitlines()])
        tables[float(m.group(1))] = (np.array(m.group(2).split(), float), grid(m.group(3)), grid(m.group(4)))
    return x, valid, tables


def table_ref(tables, alpha, re_value):
    def at(t):
        al, up, lo = tables[t]
        i = int(np.clip(np.searchsorted(al, alpha, side="right") - 1, 0, len(al) - 2))
        f = (alpha - al[i]) / (al[i + 1] - al[i])
        return (1 - f) * up[i] + f * up[i + 1], (1 - f) * lo[i] + f * lo[i + 1]
    res = sorted(tables)
    j = int(np.clip(np.searchsorted(res, re_value, side="right") - 1, 0, len(res) - 2))
    t = np.log(re_value / res[j]) / np.log(res[j + 1] / res[j])
    (ua, la), (ub, lb) = at(res[j]), at(res[j + 1])
    return (1 - t) * ua + t * ub, (1 - t) * la + t * lb


@pytest.mark.parametrize("path", IEA_TABLES, ids=lambda p: p.parent.parent.parent.name + "/" + p.stem)
def test_loader_reads_every_iea_table(app, path):
    x, valid, tables = parse_foam_table(path)
    res = sorted(tables)
    assert len(res) == 5 and valid[0] <= -7 and valid[1] >= 7
    xq = [0.0, 0.01, 0.3, 0.77, 1.0]
    # stored row at a tabulated alpha and Re, an interpolated state between two Re, both sides
    for alpha, re_value in ((5.0, res[0]), (5.5, np.sqrt(res[1] * res[2])), (valid[0] + 0.4, res[-1])):
        status, r = parse(query(app, path, alpha, re_value, xq))
        assert status == "ok", (alpha, re_value, status)
        up, lo = table_ref(tables, alpha, re_value)
        assert r["u"] == pytest.approx(conv.cp_at(x, up, xq), abs=2e-6)
        assert r["l"] == pytest.approx(conv.cp_at(x, lo, xq), abs=2e-6)
        assert r["one"][0] == "ok"
        assert r["one"][1] == pytest.approx(r["u"][0], abs=1e-15)
        assert r["cn"] == pytest.approx(conv.cn_int(x, up, lo), abs=2e-5)
    assert parse(query(app, path, valid[1] + 0.5, res[1], xq))[0] == "alphaRange"
    assert parse(query(app, path, 5.0, res[0] * 0.9, xq))[0] == "reRange"
    assert parse(query(app, path, 5.0, res[-1] * 1.1, xq))[0] == "reRange"


def test_iea22_ffa211_valid_through_the_interpolated_alpha(app):
    """L9: alpha 8 deg at Re 15 M was the unconverged row; the table now reaches 16 deg."""
    path = ROOT / "validation" / "iea22mw" / "data" / "airfoil-cp" / "FFA-W3-211_cp.foam"
    x, valid, tables = parse_foam_table(path)
    assert valid == (-8.0, 16.0)
    al, up, lo = tables[15_000_000.0]
    assert 8.0 in al
    for alpha in (7.5, 8.0, 8.5, 12.0, 16.0):
        status, r = parse(query(app, path, alpha, 15e6, [0.2, 0.6]))
        assert status == "ok", (alpha, status)
    i = list(al).index(8.0)
    assert up[i] == pytest.approx(0.5 * (up[i - 1] + up[i + 1]), abs=1e-4)
    assert parse(query(app, path, 16.5, 15e6))[0] == "alphaRange"
