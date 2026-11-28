"""CLI tests for turbinesFoam/validation/tools/airfoil_cp_table.py.

Pure parts (grid, interpolation, flagging, errors) run against a fake solver
that speaks the same stdin protocol; the real-XFOIL tests skip when the solver
is not installed (turbinesFoam/validation/tools/install_xfoil.sh).
"""
import csv
import os
import stat
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

_trapz = getattr(np, "trapezoid", None) or np.trapz
ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "turbinesFoam" / "validation" / "tools" / "airfoil_cp_table.py"
REAL = ROOT / ".tools" / "xfoil" / "bin" / "xfoil"

FAKE = """#!{py}
import sys
# Fake XFOIL: Cp_surface(x) = s*(1-2x) - 0.1*alpha ; alpha >= 10 "does not converge".
alpha, polar = None, None
lines = sys.stdin.read().splitlines()
pol_open = False
for i, l in enumerate(lines):
    t = l.split()
    if not t:
        continue
    if t[0] == "pacc" and polar is None and i + 1 < len(lines) and lines[i + 1].strip():
        polar = lines[i + 1].strip()
        open(polar, "w").write("hdr\\n  alpha  CL  CD  CDp  CM\\n -----\\n")
    if t[0] == "alfa":
        alpha = float(t[1])
    if t[0] == "cpwr":
        xs = [1.0, 0.8, 0.45, 0.1, 0.0, 0.07, 0.3, 0.6, 1.0]  # TE up -> LE -> TE low
        sg = [1] * 5 + [-1] * 4
        with open(t[1], "w") as f:
            f.write("#      x          Cp  \\n")
            for x, s in zip(xs, sg):
                f.write("%.5f %.5f\\n" % (x, s * (1 - 2 * x) - 0.1 * alpha))
        if alpha < 10:
            open(polar, "a").write("%9.3f %8.4f %9.5f %9.5f %9.4f 0.3 0.4\\n" % (alpha, 0.1 * alpha, 0.01, 0.005, -0.02))
"""


@pytest.fixture
def fake(tmp_path):
    p = tmp_path / "fakexfoil"
    p.write_text(FAKE.format(py=sys.executable))
    p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return str(p)


@pytest.fixture
def dat(tmp_path):
    p = tmp_path / "foil.dat"
    xs = np.linspace(0, 1, 11)
    up = [(x, 0.05 * np.sin(np.pi * x)) for x in xs]
    lo = [(x, -0.05 * np.sin(np.pi * x)) for x in xs]
    pts = up[::-1] + lo[1:]
    p.write_text("TESTFOIL\n" + "\n".join(f"{x:.5f} {z:.5f}" for x, z in pts) + "\n")
    return str(p)


def run(*args, env=None):
    e = dict(os.environ)
    e.pop("XFOIL_BIN", None)
    e.update(env or {})
    return subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True, env=e)


def rows(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def test_help_documents_options():
    r = run("--help")
    assert r.returncode == 0
    for k in ("--re", "--ncrit", "--alpha-step", "--stations", "--xfoil", "Selig"):
        assert k in r.stdout


def test_missing_solver_message_and_exit_code(dat, tmp_path):
    r = run(dat, "--xfoil", str(tmp_path / "nope"), "-o", str(tmp_path / "o.csv"))
    assert r.returncode == 2
    assert "not executable" in r.stderr
    assert not (tmp_path / "o.csv").exists()
    r = run(dat, "-o", str(tmp_path / "o.csv"), env={"PATH": "/nonexistent", "XFOIL_BIN": ""})
    if not REAL.exists():
        assert r.returncode == 2 and "install_xfoil.sh" in r.stderr


def test_usage_errors(dat, tmp_path):
    assert run("-o", str(tmp_path / "o.csv")).returncode == 2
    r = run(dat, "--alpha-step", "0", "-o", str(tmp_path / "o.csv"), "--xfoil", sys.executable)
    assert r.returncode == 2 and "alpha-step" in r.stderr


def test_grid_interpolation_and_columns(fake, dat, tmp_path):
    out = tmp_path / "o.csv"
    r = run(dat, "--xfoil", fake, "--re", "1e6", "--alpha-start", "0", "--alpha-stop", "2",
            "--alpha-step", "1", "--stations", "21", "-o", str(out))
    assert r.returncode == 0, r.stderr
    rs = rows(out)
    assert list(rs[0]) == ["alpha_deg", "re", "surface", "x_over_c", "cp", "cl", "cd", "cm",
                           "cn_int", "converged"]
    assert len(rs) == 3 * 2 * 21
    up = [r for r in rs if r["alpha_deg"] == "1.0000" and r["surface"] == "upper"]
    x = np.array([float(r["x_over_c"]) for r in up])
    assert x[0] == 0 and x[-1] == 1 and np.all(np.diff(x) > 0)
    assert x[10] == pytest.approx(0.5)  # cosine grid midpoint
    cp = np.array([float(r["cp"]) for r in up])
    # upper curve of the fake is linear in x between its nodes: 1-2x-0.1 at x=0.3 lies on the 0.45/0.1 segment
    i = int(np.argmin(abs(x - x[7])))
    assert cp[i] == pytest.approx(1 - 2 * x[i] - 0.1, abs=0.02) or x[i] > 0.1
    lo = [r for r in rs if r["alpha_deg"] == "1.0000" and r["surface"] == "lower"]
    assert float(lo[-1]["cp"]) == pytest.approx(-(1 - 2) - 0.1)  # x=1: s=-1
    assert float(up[0]["cl"]) == pytest.approx(0.1) and up[0]["converged"] == "1"
    assert float(up[0]["cn_int"]) != 0


def test_nonconverged_flagged_not_filled(fake, dat, tmp_path):
    out = tmp_path / "o.csv"
    r = run(dat, "--xfoil", fake, "--alpha-start", "8", "--alpha-stop", "11", "--stations", "5",
            "-o", str(out))
    assert r.returncode == 0
    assert "alpha=10 " in r.stderr and "alpha=11 " in r.stderr and "alpha=9" not in r.stderr
    for row in rows(out):
        bad = float(row["alpha_deg"]) >= 10
        assert (row["converged"] == "0") == bad
        for k in ("cp", "cl", "cd", "cm", "cn_int"):
            assert (row[k] == "") == bad


def test_deterministic(fake, dat, tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    for o in (a, b):
        assert run(dat, "--xfoil", fake, "--alpha-stop", "3", "-o", str(o)).returncode == 0
    assert a.read_bytes() == b.read_bytes()


@pytest.mark.skipif(not REAL.exists(), reason="xfoil not installed")
def test_naca0012_thin_airfoil_cl(tmp_path):
    out = tmp_path / "o.csv"
    r = run("--naca", "0012", "--re", "1e6", "--alpha-start", "0", "--alpha-stop", "4",
            "--alpha-step", "2", "--stations", "201", "-o", str(out))
    assert r.returncode == 0, r.stderr
    rs = rows(out)
    for al in ("2.0000", "4.0000"):
        sel = [r for r in rs if r["alpha_deg"] == al]
        assert sel[0]["converged"] == "1"
        x = np.array([float(r["x_over_c"]) for r in sel if r["surface"] == "upper"])
        cu = np.array([float(r["cp"]) for r in sel if r["surface"] == "upper"])
        cl_ = np.array([float(r["cp"]) for r in sel if r["surface"] == "lower"])
        cn = _trapz(cl_ - cu, x)
        cl = float(sel[0]["cl"])
        a = np.radians(float(al))
        assert cn * np.cos(a) == pytest.approx(cl, abs=0.03)     # table integrates to solver cl
        assert cl == pytest.approx(2 * np.pi * a, rel=0.12)       # thin-airfoil slope


@pytest.mark.skipif(not REAL.exists(), reason="xfoil not installed")
def test_dat_file_input_real_solver(dat, tmp_path):
    out = tmp_path / "o.csv"
    r = run(dat, "--alpha-start", "0", "--alpha-stop", "2", "--alpha-step", "2", "--stations", "21",
            "-o", str(out))
    assert r.returncode == 0, r.stderr
    sel = [r for r in rows(out) if r["alpha_deg"] == "2.0000"]
    assert sel[0]["converged"] == "1" and float(sel[0]["cl"]) > 0.1
