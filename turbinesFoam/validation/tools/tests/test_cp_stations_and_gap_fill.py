# SPDX-License-Identifier: GPL-3.0-or-later
"""Station map converter and isolated-gap interpolation (fsi-surface-pressure-forces T6b, S1, L9).

`airfoil_cp_stations_to_foam.py` turns `stations_airfoils.csv` (windio_airfoils.py stations) into
the `chordwiseCpStations` dictionary read by the blade surface source; `cpTableToFoam.py`
interpolates a single unconverged alpha row bracketed by converged rows at most 1 deg away on
each side (L9) and says so in the table (`interpolatedRows`), leaving every other table as it was.
"""
import csv
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
DATA = TOOLS.parent
STATIONS_TOOL = TOOLS / "airfoil_cp_stations_to_foam.py"
CP2FOAM = DATA / "phaseVI" / "scripts" / "cpTableToFoam.py"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


conv = load(CP2FOAM, "cpTableToFoam_t6b")
XS = np.linspace(0.0, 1.0, 11)


def write_csv(path, alphas, bad=(), re=1_000_000):
    with open(path, "w", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(["alpha_deg", "re", "surface", "x_over_c", "cp", "cl", "cd", "cm", "cn_int", "converged"])
        for a in alphas:
            ok = a not in bad
            up = -0.1 * a * (1 - XS) + 0.2 * XS
            lo = up + 0.5 + 0.05 * a
            for surface, cp in (("upper", up), ("lower", lo)):
                for x, v in zip(XS, cp):
                    w.writerow([a, re, surface, x, v if ok else "", 0, 0, 0, 0, 1 if ok else 0])


def parse_foam(text):
    valid = tuple(float(v) for v in re.search(r"validAlpha \(([^)]*)\);", text).group(1).split())
    alphas = [float(v) for v in re.search(r"alpha \(([^)]*)\);", text).group(1).split()]
    return valid, alphas


def test_isolated_gap_is_interpolated_and_counted(tmp_path):
    csv_path = tmp_path / "t.csv"
    write_csv(csv_path, [0, 1, 2, 3, 4, 5, 6], bad={4.0})
    text = conv.build([csv_path], "x", None, fill_gap=1.0)
    valid, alphas = parse_foam(text)
    assert alphas == [0, 1, 2, 3, 4, 5, 6]
    assert valid == (0.0, 6.0)
    assert re.search(r"interpolatedRows \(\(1000000 4\)\);", text)
    assert "// Interpolated unconverged rows" in text
    # the filled row is the linear interpolation of its converged neighbours
    rows = re.search(r"cpUpper\s*\((.*?)\n        \);", text, re.S).group(1).strip().splitlines()
    r3, r4, r5 = (np.array(rows[i].strip(" ()").split(), float) for i in (3, 4, 5))
    assert np.allclose(r4, 0.5 * (r3 + r5), atol=1e-7)


def test_fill_is_off_by_default_and_old_range_is_kept(tmp_path):
    csv_path = tmp_path / "t.csv"
    write_csv(csv_path, [0, 1, 2, 3, 4, 5, 6], bad={4.0})
    text = conv.build([csv_path], "x", None)
    valid, alphas = parse_foam(text)
    assert 4.0 not in alphas and valid == (0.0, 3.0)
    assert "interpolatedRows" not in text


@pytest.mark.parametrize("alphas,bad", [
    ([0, 1, 2, 3, 4, 5, 6], {3.0, 4.0}),   # two adjacent unconverged rows
    ([0, 1, 2, 3, 4, 5, 6], {6.0}),        # at the edge: not bracketed
    ([0, 2, 4, 6, 8], {4.0}),              # neighbours 2 deg away on each side
])
def test_not_isolated_or_not_bracketed_is_not_filled(tmp_path, alphas, bad):
    csv_path = tmp_path / "t.csv"
    write_csv(csv_path, alphas, bad=bad)
    text = conv.build([csv_path], "x", None, fill_gap=1.0)
    _, got = parse_foam(text)
    assert not (set(bad) & set(got))
    assert "interpolatedRows" not in text


def test_table_without_gap_is_unchanged(tmp_path):
    csv_path = tmp_path / "t.csv"
    write_csv(csv_path, [0, 1, 2, 3])
    assert conv.build([csv_path], "x", None, fill_gap=1.0) == conv.build([csv_path], "x", None)


def test_committed_s809_is_unchanged_by_gap_fill():
    csv_path = DATA / "phaseVI" / "data" / "airfoil-cp" / "S809_Re1M_cp.csv"
    foam = DATA / "phaseVI" / "data" / "airfoil-cp" / "S809_Re1M_cp.foam"
    assert "interpolatedRows" not in foam.read_text()
    text = conv.build([csv_path], "S809", (-5.0, 14.0), fill_gap=1.0)
    assert text.split("\n", 8)[8:] == foam.read_text().split("\n", 8)[8:]


def split_by_re(csv_path, out_dir):
    rows = list(csv.DictReader(open(csv_path)))
    paths = []
    for r in sorted({x["re"] for x in rows}, key=float):
        p = out_dir / f"re_{r}.csv"
        with open(p, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows([x for x in rows if x["re"] == r])
        paths.append(p)
    return paths


def test_iea22_ffa211_valid_range_extended_by_one_gap(tmp_path):
    base = DATA / "iea22mw" / "data" / "airfoil-cp"
    committed = (base / "FFA-W3-211_cp.foam").read_text()
    valid, alphas = parse_foam(committed)
    assert valid == (-8.0, 16.0), valid
    assert "interpolatedRows ((15000000 8));" in committed
    text = conv.build(split_by_re(base / "FFA-W3-211_cp.csv", tmp_path), "FFA-W3-211", None, fill_gap=1.0)
    assert text.split("\n", 8)[8:] == committed.split("\n", 8)[8:]


def test_windio_tables_default_fills_isolated_gaps():
    out = subprocess.run([sys.executable, str(TOOLS / "windio_airfoils.py"), "tables", "--help"],
                         capture_output=True, text=True).stdout
    assert "--fill-gap" in out and "default 1" in out


def test_cli_fill_gap_option(tmp_path):
    csv_path = tmp_path / "t.csv"
    write_csv(csv_path, [0, 1, 2, 3, 4, 5, 6], bad={4.0})
    for gap, expect in (("1", (0.0, 6.0)), ("0", (0.0, 3.0))):
        out = tmp_path / f"o{gap}.foam"
        proc = subprocess.run([sys.executable, str(CP2FOAM), str(csv_path), "--fill-gap", gap,
                               "-o", str(out)], capture_output=True, text=True)
        assert proc.returncode == 0, proc.stderr
        assert parse_foam(out.read_text())[0] == expect
    proc = subprocess.run([sys.executable, str(CP2FOAM), str(csv_path), "-o", str(tmp_path / "d.foam")],
                          capture_output=True, text=True)
    assert parse_foam((tmp_path / "d.foam").read_text())[0] == (0.0, 3.0)


def test_iea15_ffa211_edge_gap_is_not_bracketed(tmp_path):
    base = DATA / "iea15mw" / "data" / "airfoil-cp"
    committed = (base / "FFA-W3-211_cp.foam").read_text()
    assert parse_foam(committed)[0] == (-7.0, 16.0)
    assert "interpolatedRows" not in committed


def run_stations(csv_path, out):
    return subprocess.run([sys.executable, str(STATIONS_TOOL), str(csv_path), "-o", str(out)],
                          capture_output=True, text=True)


def test_stations_converter_writes_parallel_lists(tmp_path):
    src = DATA / "iea15mw" / "data" / "airfoil-cp" / "stations_airfoils.csv"
    out = tmp_path / "stations.foam"
    proc = run_stations(src, out)
    assert proc.returncode == 0, proc.stderr
    text = out.read_text()
    rows = list(csv.DictReader(open(src)))
    n = len(rows)

    def lst(key):
        m = re.search(key + r" \((.*?)\);", text, re.S)
        return m.group(1).split()

    assert [float(v) for v in lst("spanFrac")] == pytest.approx([float(r["span_frac"]) for r in rows])
    assert lst("airfoilA") == ['"%s"' % r["airfoil_a"] for r in rows]
    assert lst("airfoilB") == ['"%s"' % r["airfoil_b"] for r in rows]
    assert [float(v) for v in lst("weightB")] == pytest.approx([float(r["weight_b"]) for r in rows])
    assert len(lst("spanFrac")) == n == 50
    assert "object      chordwiseCpStations;" in text


def test_stations_converter_input_errors(tmp_path):
    proc = run_stations(tmp_path / "nope.csv", tmp_path / "o.foam")
    assert proc.returncode == 2 and "not found" in proc.stderr
    bad = tmp_path / "bad.csv"
    bad.write_text("station,span_frac\n0,0.1\n")
    proc = run_stations(bad, tmp_path / "o.foam")
    assert proc.returncode == 2 and "airfoil_a" in proc.stderr
    assert not (tmp_path / "o.foam").exists()
    unsorted = tmp_path / "u.csv"
    unsorted.write_text("span_frac,airfoil_a,airfoil_b,weight_b\n0.5,a,b,0\n0.1,a,b,0\n")
    proc = run_stations(unsorted, tmp_path / "o.foam")
    assert proc.returncode == 2 and "increasing" in proc.stderr
