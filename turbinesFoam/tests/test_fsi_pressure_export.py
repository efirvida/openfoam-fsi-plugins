# SPDX-License-Identifier: GPL-3.0-or-later
"""Pressure-weighted FSI force export of the asm-mesh blade surface (fsi-surface-pressure-forces T4, S1/S3/S5).

Fixture: the one-element incompressible AFTAL blade-surface case (`tests/bladeSurfaceAFTAL`,
pimpleFoam, two steps, `rho 2.5`) with the plate replaced by a closed-section NACA-0012-like
airfoil (generated here, 80 triangles, span 0.30-0.40 m around the element station 0.35 m,
chord 0.1 m, mount 0.25) and a polar with constant cl 0.8, cd 0.1 and a cm chosen below. The
`fsi` block writes the per-vertex force registry field to `fsiForce.dat` with 12 digits.

Contract of `fsi { forceDistribution pressure; cpTable ...; }`, per element patch:
 - the exported vertex forces sum to the element force (N) and their moment about the quarter
   chord point equals the element pitching moment (cm, about the span axis, N m), both to
   roundoff; the same pair (pivot, mx, my, mz) is in the station CSV
   (`<owner>.surface.csv`, columns appended only in this mode);
 - the chordwise centre of pressure of the exported normal force follows the table when the
   polar cm is consistent with it (attached alpha);
 - a table status other than OK (here `alphaMax` below the element alpha) or no table gives
   the area-uniform split corrected to the same force and moment, counted by reason;
 - only the exported field changes: the flow (element CSV, U) is bitwise that of the default;
 - default and `forceDistribution areaUniform` are bitwise identical in every output (S5).
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
CASE = HERE / "bladeSurfaceAFTAL"
TABLE = HERE.parent / "validation" / "phaseVI" / "data" / "airfoil-cp" / "S809_Re1M_cp.foam"
TABLE_CSV = HERE.parent / "validation" / "phaseVI" / "data" / "airfoil-cp" / "S809_Re1M_cp.csv"
sys.path.insert(0, str(HERE.parent / "validation" / "phaseVI" / "scripts"))

RHO = 2.5
CHORD = 0.1
SPAN = 0.1
OWNER = "turbine.blade1"
STATION_CSV = Path("postProcessing/bladeSurface") / (OWNER + ".surface.csv")
NODE_CSV = Path("postProcessing/bladeSurface") / (OWNER + ".surface_nodes.csv")
ELEMENT_CSV = Path("postProcessing/actuatorLineElements/0") / (OWNER + ".element0.csv")
TIMES = (0.001, 0.002)

pytestmark = pytest.mark.skipif(
    shutil.which("pimpleFoam") is None, reason="OpenFOAM environment not loaded"
)


def airfoil_stl(path, n=20):
    """Closed-section airfoil in the canonical frame (+z span, +y TE->LE, +x lower side)."""
    c = 0.5 * (1 - np.cos(np.pi * np.arange(n + 1) / n))
    yt = 5 * 0.12 * CHORD * (0.2969 * np.sqrt(c) - 0.126 * c - 0.3516 * c**2
                             + 0.2843 * c**3 - 0.1036 * c**4)
    y = 0.025 - CHORD * c
    z0, z1 = 0.30, 0.40
    lines = ["solid airfoil"]
    for side in (+1.0, -1.0):  # +x lower surface, -x upper surface
        x = side * yt
        for k in range(n):
            a, b = np.array([x[k], y[k], z0]), np.array([x[k + 1], y[k + 1], z0])
            c1, d = np.array([x[k + 1], y[k + 1], z1]), np.array([x[k], y[k], z1])
            for tri in ((a, b, c1), (a, c1, d)):
                nrm = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                if nrm[0] * side < 0:
                    tri = (tri[0], tri[2], tri[1])
                    nrm = -nrm
                nrm = nrm / np.linalg.norm(nrm)
                lines.append("  facet normal %.9e %.9e %.9e" % tuple(nrm))
                lines.append("    outer loop")
                for v in tri:
                    lines.append("      vertex %.9e %.9e %.9e" % tuple(v))
                lines.append("    endloop")
                lines.append("  endfacet")
    lines.append("endsolid airfoil")
    path.write_text("\n".join(lines) + "\n")


def run_case(root, cm, fsi_lines=None, extra_files=None, cl=0.8):
    """Run the fixture; fsi_lines None -> no `fsi` block at all; extra_files {name: text} go to system/."""
    case = root / "case"
    shutil.copytree(CASE, case)
    for name in os.listdir(case):
        p = case / name
        if name in ("0", "postProcessing") or name.startswith("log."):
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    airfoil_stl(case / "geometry" / "airfoil.stl")
    shutil.copy(TABLE, case / "system" / TABLE.name)
    for name, text in (extra_files or {}).items():
        (case / "system" / name).write_text(text)
    fv = case / "system" / "fvOptions"
    text = fv.read_text()
    text = text.replace('"geometry/plate.stl"', '"geometry/airfoil.stl"')
    text, n = re.subn(r"data \(\(-180 0 1\.1\)\(180 0 1\.1\)\);",
                      "data ((-180 %.12g 0.1 %.12g)(180 %.12g 0.1 %.12g));" % (cl, cm, cl, cm), text)
    assert n == 1
    block = ""
    if fsi_lines is not None:
        block = '\n                fsi { debugFile "fsiForce.dat"; debugPrecision 12; %s }' % fsi_lines
    text, n = re.subn(r"rho\s+1\.0;", "rho %g;%s" % (RHO, block), text)
    assert n == 1
    fv.write_text(text)
    proc = subprocess.run(["./Allrun"], cwd=case, capture_output=True, text=True)
    log = case / "log.pimpleFoam"
    out = log.read_text() if log.is_file() else ""
    return case, proc.returncode, out + proc.stdout[-2000:] + proc.stderr[-2000:]


def vertex_block(case, time):
    rows, active = [], False
    for line in (case / "fsiForce.dat").read_text().splitlines():
        if line.startswith("# t"):
            active = abs(float(line.split()[2]) - time) < 1e-9
        elif active:
            rows.append([float(v) for v in line.split()[1:7]])
    assert rows, "no vertex block at t=%g" % time
    return np.array(rows)


def station(case, time):
    df = pd.read_csv(case / STATION_CSV)
    return df[np.isclose(df["time"], time)].iloc[0]


def sums(block, pivot):
    f = block[:, 3:6]
    r = block[:, 0:3] - pivot
    mom = np.cross(r, f)
    return f.sum(axis=0), mom.sum(axis=0), np.linalg.norm(mom, axis=1).sum()


def frame(case, time):
    """(chord fraction, upper-normal n_e, exported face force, node time rows) from the node CSV."""
    df = pd.read_csv(case / NODE_CSV)
    d = df[np.isclose(df["time"], time)]
    pts = d[["x", "y", "z"]].to_numpy()
    cf = d["chord_fraction"].to_numpy()
    st = d["station"].to_numpy()
    a = np.column_stack([cf, np.ones_like(cf)])
    u_te = np.linalg.lstsq(a, pts, rcond=None)[0][0]
    a = np.column_stack([st, np.ones_like(st)])
    s_hat = np.linalg.lstsq(a, pts, rcond=None)[0][0]
    u_te, s_hat = u_te / np.linalg.norm(u_te), s_hat / np.linalg.norm(s_hat)
    n_e = np.cross(u_te, s_hat)  # planformNormal = -chordDirection x spanDirection
    # the sign of the span axis is not recoverable from the labels: the upper-side normal is
    # the one the (positive-alpha, positive-lift) element force points to
    fe = station(case, time)[["force_x", "force_y", "force_z"]].to_numpy(float)
    n_e = n_e if n_e @ fe > 0 else -n_e
    exp = d[["exp_fx", "exp_fy", "exp_fz"]].to_numpy() if "exp_fx" in d else None
    return cf, n_e / np.linalg.norm(n_e), exp, d


def table_rows(alpha):
    """(x/c, Cp_upper, Cp_lower) of the committed S809 table at alpha (linear in alpha)."""
    import cpTableToFoam as conv
    _, x, rows = conv.read_table(TABLE_CSV)
    lo = max(a for a in rows if a <= alpha)
    hi = min(a for a in rows if a >= alpha)
    t = 0.0 if hi == lo else (alpha - lo) / (hi - lo)
    up = (1 - t) * np.array(rows[lo][0]) + t * np.array(rows[hi][0])
    lw = (1 - t) * np.array(rows[lo][1]) + t * np.array(rows[hi][1])
    return x, up, lw


def table_cop(alpha):
    x, up, lw = table_rows(alpha)
    dcp = lw - up
    trap = getattr(np, "trapezoid", None) or np.trapz
    return trap(x * dcp, x) / trap(dcp, x)


def table_face_normal_force(case, time, alpha):
    """Normal force per face of -Cp A n (unit dynamic pressure) from the table, same sides."""
    cf, n_e, f, d = frame(case, time)
    x, up, lw = table_rows(alpha)
    n = d[["nx", "ny", "nz"]].to_numpy()
    area = d["area"].to_numpy()
    cp = np.where(n @ n_e > 0, np.interp(cf, x, up), np.interp(cf, x, lw))
    return f @ n_e, -(cp * area) * (n @ n_e)


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    mk = lambda name: tmp_path_factory.mktemp(name)  # noqa: E731
    cm0 = -0.05
    common = "writeNodePerf true;"
    out = {}
    # reference: delivered behaviour (fsi block, no forceDistribution key)
    out["ref"] = run_case(mk("ref"), cm0, "")
    case = out["ref"][0]
    assert out["ref"][1] == 0, out["ref"][2][-2000:]
    el = pd.read_csv(case / ELEMENT_CSV)
    row = el[np.isclose(el["time"], TIMES[0])].iloc[0]
    alpha, vrel = row["alpha_deg"], row["rel_vel_mag"]
    fe = station(case, TIMES[0])[["force_x", "force_y", "force_z"]].to_numpy(float)
    _, n_e, _, _ = frame(case, TIMES[0])
    normal = float(fe @ n_e)
    cm = (0.25 - table_cop(alpha)) * normal / (0.5 * CHORD * SPAN * vrel**2 * RHO)
    out["alpha"], out["cm"], out["normal"] = alpha, cm, normal
    table = 'cpTable "system/%s";' % TABLE.name
    out["uniform"] = run_case(mk("uniform"), cm0, "forceDistribution areaUniform;")
    out["pressure"] = run_case(mk("pressure"), cm, "forceDistribution pressure; " + table)
    out["fallback"] = run_case(
        mk("fallback"), cm, "forceDistribution pressure; alphaMax 5; " + table)
    out["notable"] = run_case(mk("notable"), cm, "forceDistribution pressure;")
    out["bad"] = run_case(mk("bad"), cm, "forceDistribution wrong;")
    # kappa pole (T10): a polar cl far above / below the table cn drives kappa = normalE/sumNormal
    # (the implied dynamic pressure, q at cn_polar = cn_table) out of [1/4, 4] q
    out["poleHigh"] = run_case(mk("poleHigh"), cm, "forceDistribution pressure; " + table, cl=8.0)
    out["poleLow"] = run_case(mk("poleLow"), cm, "forceDistribution pressure; " + table, cl=0.1)
    out["poleWide"] = run_case(
        mk("poleWide"), cm, "forceDistribution pressure; maxKappaRatio 100; " + table, cl=8.0)
    out["poleBad"] = run_case(
        mk("poleBad"), cm, "forceDistribution pressure; maxKappaRatio 0.5; " + table)
    return out


def test_runs_succeed(runs):
    for key in ("ref", "uniform", "pressure", "fallback", "notable"):
        assert runs[key][1] == 0, key + "\n" + runs[key][2][-2000:]


def test_unknown_forceDistribution_is_fatal(runs):
    _, code, log = runs["bad"]
    assert code != 0
    assert "forceDistribution" in log


def test_default_and_area_uniform_are_bitwise_identical(runs):
    """S5: the key off / explicit areaUniform changes no output byte."""
    ref, uni = runs["ref"][0], runs["uniform"][0]
    for rel in ("fsiForce.dat", STATION_CSV, NODE_CSV, ELEMENT_CSV):
        assert (ref / rel).read_bytes() == (uni / rel).read_bytes(), rel
    header = (ref / STATION_CSV).read_text().splitlines()[0]
    assert header.endswith("f_ref_n,f_ref_t")  # no new columns in this mode
    assert "exp_fx" not in (ref / NODE_CSV).read_text().splitlines()[0]


@pytest.mark.parametrize("key", ["pressure", "fallback", "notable"])
def test_flow_is_bitwise_unchanged(runs, key):
    """Only the exported field changes: the deposition (element CSV, U) is untouched."""
    ref, case = runs["ref"][0], runs[key][0]
    assert (ref / ELEMENT_CSV).read_bytes() == (case / ELEMENT_CSV).read_bytes()
    assert (ref / "0.002" / "U").read_bytes() == (case / "0.002" / "U").read_bytes()


@pytest.mark.parametrize("key", ["pressure", "fallback", "notable"])
@pytest.mark.parametrize("time", TIMES)
def test_patch_force_and_quarter_chord_moment_equal_element(runs, key, time):
    case = runs[key][0]
    st = station(case, time)
    pivot = st[["pivot_x", "pivot_y", "pivot_z"]].to_numpy(float)
    fe = st[["force_x", "force_y", "force_z"]].to_numpy(float)
    me = st[["mx", "my", "mz"]].to_numpy(float)
    assert np.linalg.norm(fe) > 1.0 and np.linalg.norm(me) > 1e-6
    force, moment, scale = sums(vertex_block(case, time), pivot)
    np.testing.assert_allclose(force, fe, rtol=1e-9, atol=1e-9 * np.linalg.norm(fe))
    np.testing.assert_allclose(moment, me, rtol=0, atol=1e-8 * max(scale, np.linalg.norm(me)))
    # the element CSV position is the quarter chord (chordMount 0.25) = the pivot
    el = pd.read_csv(case / ELEMENT_CSV)
    row = el[np.isclose(el["time"], time)].iloc[0]
    np.testing.assert_allclose(pivot, [row["x"], row["y"], row["z"]], atol=2e-6)
    # independent magnitude: cm * 0.5 c^2 span |U|^2 rho about the span axis (6-digit CSV)
    cm = runs["cm"]
    expect = abs(0.5 * CHORD**2 * SPAN * cm * row["rel_vel_mag"] ** 2 * RHO)
    np.testing.assert_allclose(np.linalg.norm(me), expect, rtol=1e-4)


def test_area_uniform_moment_differs_from_element_moment(runs):
    """The correction is not a no-op: the uniform split does not carry the element cm."""
    case = runs["pressure"][0]
    stp = station(case, TIMES[0])
    pivot = stp[["pivot_x", "pivot_y", "pivot_z"]].to_numpy(float)
    _, m_uni, scale = sums(vertex_block(runs["uniform"][0], TIMES[0]), pivot)
    me = stp[["mx", "my", "mz"]].to_numpy(float)
    assert np.linalg.norm(m_uni - me) > 1e-3 * scale
    pres = vertex_block(case, TIMES[0])[:, 3:6]
    uni = vertex_block(runs["uniform"][0], TIMES[0])[:, 3:6]
    assert np.abs(pres - uni).max() > 1e-3 * np.abs(uni).max()


def test_centre_of_pressure_follows_table(runs):
    """cm consistent with the table centre of pressure -> the exported normal force is there."""
    case = runs["pressure"][0]
    cf, n_e, f, _ = frame(case, TIMES[0])
    fn = f @ n_e
    assert fn.sum() > 0  # net load toward the upper side (upper = +planform normal)
    cop = (fn * cf).sum() / fn.sum()
    assert abs(cop - table_cop(runs["alpha"])) < 0.03


def test_face_loads_follow_table_shape(runs):
    """The export keeps the table's Cp shape (small correction); the area split does not."""
    for time in TIMES:
        exp, raw = table_face_normal_force(runs["pressure"][0], time, runs["alpha"])
        kappa = exp.sum() / raw.sum()
        assert kappa > 0
        assert np.linalg.norm(exp - kappa * raw) < 0.08 * np.linalg.norm(kappa * raw)
    exp, raw = table_face_normal_force(runs["fallback"][0], TIMES[0], runs["alpha"])
    kappa = exp.sum() / raw.sum()
    assert np.linalg.norm(exp - kappa * raw) > 0.3 * np.linalg.norm(kappa * raw)


def test_suction_side_carries_the_load(runs):
    """Upper faces (normal along +n_e) are pulled outward (suction), lower pushed inward."""
    case = runs["pressure"][0]
    cf, n_e, f, d = frame(case, TIMES[0])
    n_face = d[["nx", "ny", "nz"]].to_numpy()
    side = n_face @ n_e
    pull_up = (f[side > 0.3] * n_face[side > 0.3]).sum()
    assert pull_up > 0  # f . n > 0: force along the outward normal = suction on the upper side


def test_fallback_counted_by_reason(runs):
    st = station(runs["fallback"][0], TIMES[0])
    assert int(st["cp_used"]) == 0 and st["cp_reason"] == "alphaRange"
    log = runs["fallback"][2]
    assert re.search(r"pressure export used 0 times, uniform fallback 2 \(alphaRange 2\)", log), log[-1500:]
    st = station(runs["notable"][0], TIMES[0])
    assert int(st["cp_used"]) == 0 and st["cp_reason"] == "noTable"
    assert re.search(r"uniform fallback 2 \(noTable 2\)", runs["notable"][2])
    st = station(runs["pressure"][0], TIMES[0])
    assert int(st["cp_used"]) == 1 and st["cp_reason"] == "ok"
    assert re.search(r"pressure export used 2 times, uniform fallback 0", runs["pressure"][2])


def kappa_ratio(case, time):
    """(kappa, kappa/q, q) with q = 0.5 rho |U_rel|^2 of the element CSV."""
    st = station(case, time)
    el = pd.read_csv(case / ELEMENT_CSV)
    row = el[np.isclose(el["time"], time)].iloc[0]
    return float(st["kappa"]), float(st["kappa_q"]), 0.5 * RHO * row["rel_vel_mag"] ** 2


def test_kappa_in_station_csv(runs):
    """kappa (and kappa/q) are columns of the pressure export CSV; in-range kappa is used."""
    header = (runs["pressure"][0] / STATION_CSV).read_text().splitlines()[0]
    assert header.endswith("cp_used,cp_reason,kappa,kappa_q")
    for time in TIMES:
        kappa, kq, q = kappa_ratio(runs["pressure"][0], time)
        assert 0.25 < kq < 4.0
        np.testing.assert_allclose(kappa, kq * q, rtol=1e-4)
    assert not re.search(r"kappaRange", runs["pressure"][2])


@pytest.mark.parametrize("key,high", [("poleHigh", True), ("poleLow", False)])
def test_kappa_out_of_range_falls_back(runs, key, high):
    case, code, log = runs[key]
    assert code == 0, log[-2000:]
    for time in TIMES:
        st = station(case, time)
        assert int(st["cp_used"]) == 0 and st["cp_reason"] == "kappaRange"
        _, kq, _ = kappa_ratio(case, time)
        assert (kq > 4.0) if high else (0 < kq < 0.25)
    assert re.search(r"pressure export used 0 times, uniform fallback 2 \(kappaRange 2\)", log), log[-1500:]
    assert "kappaRange" in log
    # the fallback is the area split corrected to the element force and moment
    for time in TIMES:
        st = station(case, time)
        pivot = st[["pivot_x", "pivot_y", "pivot_z"]].to_numpy(float)
        fe = st[["force_x", "force_y", "force_z"]].to_numpy(float)
        me = st[["mx", "my", "mz"]].to_numpy(float)
        force, moment, scale = sums(vertex_block(case, time), pivot)
        np.testing.assert_allclose(force, fe, rtol=1e-9, atol=1e-9 * np.linalg.norm(fe))
        np.testing.assert_allclose(moment, me, rtol=0, atol=1e-8 * max(scale, np.linalg.norm(me)))


def test_kappa_range_key_widens_the_range(runs):
    """maxKappaRatio is the documented bound: the same pole is used when it is widened."""
    case, code, log = runs["poleWide"]
    assert code == 0, log[-2000:]
    st = station(case, TIMES[0])
    assert int(st["cp_used"]) == 1 and st["cp_reason"] == "ok"
    assert kappa_ratio(case, TIMES[0])[1] > 4.0
    assert "kappaRange" not in log


def test_kappa_ratio_below_one_is_fatal(runs):
    _, code, log = runs["poleBad"]
    assert code != 0
    assert "maxKappaRatio" in log
