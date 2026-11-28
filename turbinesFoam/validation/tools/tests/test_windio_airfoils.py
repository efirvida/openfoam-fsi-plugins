"""CLI tests for validation/tools/windio_airfoils.py (odd/tasks/fsi-surface-pressure-forces.md T6).

A tiny synthetic WindIO yaml (both schemas: 1.x `airfoil_position`, 2.x
`outer_shape.airfoils`) and a fake XFOIL speaking the stdin protocol of
airfoil_cp_table.py; no real solver is needed.
"""
import csv
import importlib.util
import stat
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent / "windio_airfoils.py"
CPTOOL = HERE.parent / "airfoil_cp_table.py"

FAKE = """#!{py}
import sys
alpha, polar = None, None
lines = sys.stdin.read().splitlines()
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
        xs = [1.0, 0.8, 0.45, 0.1, 0.0, 0.07, 0.3, 0.6, 1.0]
        sg = [1] * 5 + [-1] * 4
        with open(t[1], "w") as f:
            f.write("#      x          Cp  \\n")
            for x, s in zip(xs, sg):
                f.write("%.5f %.5f\\n" % (x, s * (1 - 2 * x) - 0.1 * alpha))
        if alpha < 10:
            open(polar, "a").write("%9.3f %8.4f %9.5f %9.5f %9.4f 0.3 0.4\\n" % (alpha, 0.1 * alpha, 0.01, 0.005, -0.02))
"""


def _loop(t, gap=0.0, chord=1.0, x0=0.0):
    """Closed loop TE upper -> LE -> TE lower for a thickness-t symmetric foil."""
    b = np.cos(np.linspace(0, np.pi, 41))  # 1 .. -1
    x = 0.5 * (1 + b)
    y = 5 * t * (0.2969 * np.sqrt(x) - 0.126 * x - 0.3516 * x**2 + 0.2843 * x**3 - 0.1036 * x**4)
    y = y + 0.5 * gap * x
    up = list(zip(x, y))
    lo = list(zip(x[::-1][1:], -y[::-1][1:]))
    pts = up + lo
    return [float(x0 + chord * p[0]) for p in pts], [float(chord * p[1]) for p in pts]


def _af(name, t, **kw):
    x, y = _loop(t if t < 0.9 else 0.45, **kw)
    return {"name": name, "relative_thickness": t, "coordinates": {"x": x, "y": y},
            "aerodynamic_center": 0.25}


@pytest.fixture(params=["v1", "v2"])
def windio(request, tmp_path):
    ax, ay = _loop(0.15, chord=2.0, x0=0.3)  # not unit chord, LE not at 0
    thin = {"name": "thin15", "coordinates": {"x": ax, "y": ay}, "aerodynamic_center": 0.25}
    others = [_af("thin21", 0.21), _af("thick40", 0.40), _af("fb", 0.30, gap=0.08),
              _af("circular", 1.0)]
    afs = [thin] + others
    if request.param == "v1":
        thin["relative_thickness"] = 0.15
        d = {"components": {"blade": {"outer_shape_bem": {"airfoil_position": {
            "grid": [0.0, 0.2, 0.6, 1.0],
            "labels": ["circular", "thin21", "thin21", "thin15"]}}}}, "airfoils": afs}
    else:
        thin["rthick"] = 0.15
        for a in afs[1:]:
            a["rthick"] = a.pop("relative_thickness")
        d = {"components": {"blade": {"outer_shape": {"airfoils": [
            {"name": n, "spanwise_position": s, "configuration": ["default"], "weight": [1.0]}
            for n, s in [("circular", 0.0), ("thin21", 0.2), ("thin21", 0.6), ("thin15", 1.0)]]}}},
            "airfoils": afs}
    p = tmp_path / "w.yaml"
    p.write_text(yaml.safe_dump(d))
    return p


@pytest.fixture
def fake(tmp_path):
    p = tmp_path / "fakexfoil"
    p.write_text(FAKE.format(py=sys.executable))
    p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return str(p)


def run(*args):
    return subprocess.run([sys.executable, str(TOOL), *map(str, args)],
                          capture_output=True, text=True)


def test_list_status_and_thickness(windio):
    r = run("list", windio)
    assert r.returncode == 0, r.stderr
    rows = {l.split()[0]: l.split() for l in r.stdout.splitlines()[1:] if l.strip()}
    assert rows["thin15"][1] == "0.150" and rows["thin15"][-1] == "table"
    assert rows["thin21"][-1] == "table"
    assert rows["thick40"][-1] == "fallback:thick"
    assert rows["fb"][-1] == "fallback:flatback"
    assert rows["circular"][-1] == "fallback:circular"


def test_export_normalised_coordinates(windio, tmp_path):
    out = tmp_path / "coords"
    r = run("export", windio, out)
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in out.glob("*.csv")) == [
        "circular.csv", "fb.csv", "thick40.csv", "thin15.csv", "thin21.csv"]
    spec = importlib.util.spec_from_file_location("cp", CPTOOL)
    cp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cp)
    name, up, lo = cp.read_coordinates(out / "thin15.csv")
    assert up[0].tolist() == [0.0, 0.0] and lo[0].tolist() == [0.0, 0.0]
    assert up[:, 0].max() == pytest.approx(1.0) and lo[:, 0].max() == pytest.approx(1.0)
    assert up[:, 1].max() == pytest.approx(0.075, abs=2e-3)  # 0.15 thick, chord 2 -> unit chord
    assert (up[:, 1] >= lo[:, 1].min()).all() and up[:, 1].max() > 0 > lo[:, 1].min()


def test_stations_blend_weights(windio, tmp_path):
    blade = tmp_path / "blade.csv"
    blade.write_text("# comment\nr_over_R,radius_m,span_m,chord_m\n"
                     "0.1,10,0,5.0\n0.2,20,10,5.0\n0.4,40,30,4.0\n0.8,80,60,3.0\n1.0,100,100,1.0\n")
    out = tmp_path / "st.csv"
    r = run("stations", windio, "--blade-csv", blade, "-o", out)
    assert r.returncode == 0, r.stderr
    rows = list(csv.DictReader(open(out)))
    assert [x["span_frac"] for x in rows] == ["0.0000", "0.1000", "0.3000", "0.6000", "1.0000"]
    got = [(x["airfoil_a"], x["airfoil_b"], float(x["weight_b"])) for x in rows]
    assert got[0] == ("circular", "thin21", 0.0)
    assert got[1] == ("circular", "thin21", pytest.approx(0.5))
    assert got[2] == ("thin21", "thin21", 0.0) or got[2][:2] == ("thin21", "thin21")
    assert got[3][:2] == ("thin21", "thin15") and got[3][2] == pytest.approx(0.0)
    assert got[4][:2] == ("thin21", "thin15") and got[4][2] == pytest.approx(1.0)
    assert rows[0]["status_a"] == "fallback:circular" and rows[2]["status_a"] == "table"
    assert rows[2]["table_a"] == "thin21" and rows[1]["table_a"] == ""


def test_tables_with_fake_solver(windio, tmp_path, fake):
    out = tmp_path / "tab"
    r = run("tables", windio, "--out-dir", out, "--re", "3e6,6e6", "--alpha-start", "-2",
            "--alpha-stop", "12", "--alpha-step", "2", "--xfoil", fake, "--stations", 21)
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in out.glob("*_cp.foam")) == ["thin15_cp.foam", "thin21_cp.foam"]
    assert (out / "thin15_cp.csv").exists() and not (out / "thick40_cp.csv").exists()
    foam = (out / "thin15_cp.foam").read_text()
    assert "profile thin15;" in foam and "Re3000000" in foam and "Re6000000" in foam
    conv = list(csv.DictReader(open(out / "convergence.csv")))
    t15 = [c for c in conv if c["airfoil"] == "thin15"]
    assert sorted(c["re"] for c in t15) == ["3000000", "6000000"]
    assert all(c["converged"] == "6" and c["total"] == "8" for c in t15)  # alpha 10, 12 fail (-2..8 ok)
    fb = {c["airfoil"]: c["reason"] for c in csv.DictReader(open(out / "fallback.csv"))}
    assert fb == {"thick40": "thick", "fb": "flatback", "circular": "circular"}


def test_errors(tmp_path):
    r = run("list", tmp_path / "nope.yaml")
    assert r.returncode == 2 and "nope.yaml" in r.stderr
    bad = tmp_path / "bad.yaml"
    bad.write_text("a: 1\n")
    r = run("list", bad)
    assert r.returncode == 2 and "airfoils" in r.stderr
