# SPDX-License-Identifier: GPL-3.0-or-later
"""fem-shell FSI contract, fluid side (fsi-surface-pressure-forces T13a, S8/S10/S11/S12 a-e).

Fixture: the one-element incompressible AFTAL blade-surface case (`tests/bladeSurfaceAFTAL`) with
the twisted closed-ring surface of `test_blade_surface_frame.py` (file in the blade-root frame f,
`surfaceFrame bladeRoot`), a static `azimuthalOffset 30` and `tiltAngle 5`.

No preCICE is needed: the solid-published scalars are the Time-registry fields
`Theta` / `AngularVelocity`, preset from start-time files (`0/Theta`, `0/AngularVelocity`), and the
elastic displacement d_i is injected through the documented femShell test hook: a start-time file
`0/surfaceDisplacement` (READ_IF_PRESENT, femShell only).

Contract under test (S12), th = Theta, Q(th) = rotation about the rotor axis, R_s(th) = rotation
about `solidRotationAxis` (default +y_f):
 (a) the preCICE vertices are the raw f-frame STL vertices, written once;
 (b) the written force is R_s(th) (Q(th) R_1)^T F_G, F_G the legacy global-frame vertex force;
 (c) zero displacement: the placed centroids equal the legacy non-FSI centroids at the same azimuth;
 (d) the azimuth follows Theta, the omega comes from AngularVelocity (no omega integration);
 (e) with `deformationFrom blade1`, blade 2 follows blade 1's u_i = R_s(th)^T d_i with its own
     placement: x = O + Q(th) (R_b (X + u) + t_b - O);
 (f) fatal errors: femShell without `surfaceFrame bladeRoot`, unknown contract, unknown
     deformationFrom target, fsiRotor together with omegaOverrideField.
Default `contract legacy` is bitwise unchanged (explicit == implicit).
"""
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

CASE = Path(__file__).resolve().parent / "bladeSurfaceAFTAL"
NODES = "postProcessing/bladeSurface/turbine.%s.surface_nodes.csv"
TURBINE_CSV = Path("postProcessing/turbines/0/turbine.csv")
OFFSET = 0.30
RADIUS = 0.45
U_INF = 10.0
DT = 0.001
TSR = 12.0
OMEGA = TSR * U_INF / RADIUS  # rad/s, the legacy rotor speed at tipSpeedRatio 12
TH1 = OMEGA * DT  # legacy azimuth after step 1 (rad)
TH2 = 2 * TH1
# The STL reader and the rotor transforms carry single-precision noise (~1e-8 m on a 0.1 m blade)
TOL = 1e-7
# The coordinate file is written with the controlDict writePrecision (6 digits)
FILE_TOL = 2e-6

pytestmark = pytest.mark.skipif(
    shutil.which("pimpleFoam") is None, reason="OpenFOAM environment not loaded"
)


def canonical_surface():
    """(vertices, triangles): twisted rings, +z span 0.31..0.45, chord ~0.1 along -y."""
    n_ring, n_z = 12, 5
    verts = []
    for k in range(n_z):
        z = 0.31 + 0.035 * k
        tw = np.radians(3.0 * k)
        for j in range(n_ring):
            a = 2 * np.pi * j / n_ring
            x = 0.012 * np.sin(a) * (1 + 0.2 * k) + 0.004 * k
            y = 0.025 - 0.05 * (1 + np.cos(a))
            c, s = np.cos(tw), np.sin(tw)
            verts.append([c * x - s * y, s * x + c * y, z])
    tris = []
    for k in range(n_z - 1):
        for j in range(n_ring):
            a = k * n_ring + j
            b = k * n_ring + (j + 1) % n_ring
            c = (k + 1) * n_ring + (j + 1) % n_ring
            d = (k + 1) * n_ring + j
            tris += [(a, b, c), (a, c, d)]
    return np.array(verts), tris


def to_frame_f(verts):
    """Canonical -> f: x_f = y_c, y_f = -x_c, z_f = z_c - OFFSET (inverse of Rz(+90) + shift)."""
    return np.column_stack([verts[:, 1], -verts[:, 0], verts[:, 2] - OFFSET])


def write_stl(path, verts, tris):
    lines = ["solid surf"]
    for t in tris:
        p = verts[list(t)]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n = n / np.linalg.norm(n)
        lines.append("  facet normal %.12e %.12e %.12e" % tuple(n))
        lines.append("    outer loop")
        for v in p:
            lines.append("      vertex %.12e %.12e %.12e" % tuple(v))
        lines += ["    endloop", "  endfacet"]
    lines.append("endsolid surf")
    path.write_text("\n".join(lines) + "\n")


def foam_header(cls, obj):
    return (
        "FoamFile\n{\n    version 2.0;\n    format ascii;\n"
        "    class %s;\n    object %s;\n}\n" % (cls, obj)
    )


def uniform_scalar(name, value, dims="[0 0 0 0 0 0 0]"):
    return foam_header("uniformDimensionedScalarField", name) + "dimensions %s;\nvalue %.15g;\n" % (dims, value)


def vector_field(name, values):
    body = "\n".join("(%.15g %.15g %.15g)" % tuple(v) for v in values)
    return foam_header("vectorField", name) + "%d\n(\n%s\n)\n" % (len(values), body)


def rodrigues(axis, th):
    """Right-handed rotation about `axis` by `th` (rad)."""
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * (K @ K)


def matching_brace(text, start):
    i = text.index("{", start)
    depth = 0
    for j in range(i, len(text)):
        depth += text[j] == "{"
        depth -= text[j] == "}"
        if depth == 0:
            return j + 1
    raise AssertionError("unbalanced braces")


def run_case(
    root, stl_verts, tris, extra1="", extra2=None, tsr=TSR, turbine_extra="", files0=None,
    control_extra="", stl2=None,
):
    """Run the fixture; `extra2` (not None) adds a second blade (azimuth 120 deg in its elements).

    `control_extra` is appended to system/controlDict; `stl2` (vertices) gives blade 2 its own
    surface file."""
    case = root / "case"
    shutil.copytree(CASE, case)
    for name in os.listdir(case):
        p = case / name
        if name in ("0", "postProcessing") or name.startswith("log."):
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    write_stl(case / "geometry" / "surface.stl", stl_verts, tris)
    fv = case / "system" / "fvOptions"
    text = fv.read_text()
    text = text.replace('"geometry/plate.stl"', '"geometry/surface.stl"')
    text, n = re.subn(
        r"tipSpeedRatio\s+6\.0;",
        "tipSpeedRatio %s;\n        azimuthalOffset 30;\n        tiltAngle 5;\n        %s" % (tsr, turbine_extra),
        text,
    )
    assert n == 1
    start = text.index("            blade1")
    end = matching_brace(text, start)
    block = text[start:end]
    assert block.count("rho                 1.0;") == 1
    marker = "rho                 1.0;"
    b1 = block.replace(marker, marker + "\n                " + extra1)
    if extra2 is not None:
        b2 = (
            block.replace("blade1", "blade2")
            .replace('#include "elementData"', '#include "elementData2"')
            .replace(marker, marker + "\n                " + extra2)
        )
        ed = (case / "system" / "elementData").read_text()
        rows, n = re.subn(r"\(0\.0(\s+)0\.30(\s+)0\.0 ", r"(0.0\g<1>0.30\g<2>120.0 ", ed)
        rows, m = re.subn(r"\(0\.0(\s+)0\.40(\s+)0\.0 ", r"(0.0\g<1>0.40\g<2>120.0 ", rows)
        assert n == 1 and m == 1
        (case / "system" / "elementData2").write_text(rows)
        if stl2 is not None:
            write_stl(case / "geometry" / "surface2.stl", stl2, tris)
            b2 = b2.replace("geometry/surface.stl", "geometry/surface2.stl")
        b1 = b1 + "\n" + b2
    text = text[:start] + b1 + text[end:]
    fv.write_text(text)
    if control_extra:
        cd = case / "system" / "controlDict"
        cd.write_text(cd.read_text() + control_extra)
    for rel, content in (files0 or {}).items():
        (case / "0.org" / rel).write_text(content)
    proc = subprocess.run(["./Allrun"], cwd=case, capture_output=True, text=True)
    log = case / "log.pimpleFoam"
    out = log.read_text() if log.is_file() else ""
    return case, proc.returncode, out + proc.stdout[-2000:] + proc.stderr[-2000:]


def ok(result):
    case, code, out = result
    assert code == 0, out[-3000:]
    return case


def nodes(case, blade, time):
    df = pd.read_csv(case / (NODES % blade))
    d = df[np.isclose(df["time"], time)]
    assert len(d), "no node rows at t=%g" % time
    return d[["x", "y", "z"]].to_numpy()


def read_trace(path):
    """fsi debug file -> {time: (X, F, u)}."""
    out, cur = {}, None
    for line in Path(path).read_text().splitlines():
        if line.startswith("# t"):
            tok = line.split()
            cur = round(float(tok[2]), 6)
            out[cur] = []
        elif line.strip():
            out[cur].append([float(v) for v in line.split()[1:]])
    return {t: tuple(np.array(r)[:, k:k + 3] for k in (0, 3, 6)) for t, r in out.items()}


def affine_fit(src, dst):
    """(A, b) with dst ~ src @ A.T + b (least squares); returns the residual too."""
    M = np.column_stack([src, np.ones(len(src))])
    sol, *_ = np.linalg.lstsq(M, dst, rcond=None)
    A, b = sol[:3].T, sol[3]
    return A, b, np.abs(M @ sol - dst).max()


def vertex_order(cloud_file, vf):
    """perm with cloud[i] == vf[perm[i]]: the surface reader merges duplicate vertices and
    reorders them, so per-vertex data are matched through the (6-digit) coordinate file."""
    cloud = np.loadtxt(cloud_file, comments="#")
    dist = np.linalg.norm(cloud[:, None, :] - vf[None, :, :], axis=2)
    perm = dist.argmin(axis=1)
    assert dist.min(axis=1).max() < FILE_TOL, "coordinate file is not the raw vertex set"
    assert len(set(perm)) == len(vf), "vertex matching is not one to one"
    return perm


def face_mean(tris, per_vertex):
    return np.array([per_vertex[list(t)].mean(axis=0) for t in tris])


ROOT_F = "surfaceFrame bladeRoot; surfaceRootOffset %g; writeNodePerf true;" % OFFSET
LEGACY_FSI = 'fsi { coordinateFile "coords.dat"; debugFile "fsiForce.dat"; debugPrecision 12; }'
FEMSHELL_FSI = (
    'fsi { contract femShell; coordinateFile "coords.dat"; debugFile "fsiForce.dat"; debugPrecision 12; }'
)
FEMSHELL_DEFORM = "fsi { contract femShell; deformationFrom blade1; }"
ROTOR = "fsiRotor {}"


def scalars(theta):
    return {
        "Theta": uniform_scalar("Theta", theta),
        "AngularVelocity": uniform_scalar("AngularVelocity", OMEGA, "[0 0 -1 0 0 0 0]"),
    }


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    mk = lambda name: tmp_path_factory.mktemp(name)  # noqa: E731
    verts, tris = canonical_surface()
    vf = to_frame_f(verts)
    out = {"verts": verts, "tris": tris, "vf": vf}
    # legacy contract at the physical rotor speed (azimuth by integration)
    out["legacy"] = ok(run_case(mk("legacy"), vf, tris, ROOT_F + " " + LEGACY_FSI))
    out["legacy_explicit"] = ok(
        run_case(mk("legacyx"), vf, tris, ROOT_F + " " + LEGACY_FSI.replace("fsi {", "fsi { contract legacy;"))
    )
    # femShell: dict tipSpeedRatio is 6 (ignored): the rotor follows Theta and AngularVelocity
    out["fs1"] = ok(
        run_case(mk("fs1"), vf, tris, ROOT_F + " " + FEMSHELL_FSI, tsr=6.0, turbine_extra=ROTOR, files0=scalars(TH1))
    )
    out["fs2"] = ok(
        run_case(mk("fs2"), vf, tris, ROOT_F + " " + FEMSHELL_FSI, tsr=6.0, turbine_extra=ROTOR, files0=scalars(TH2))
    )
    # two blades, blade 2 copies blade 1's deformation; zero and injected displacement
    two = dict(extra1=ROOT_F + " " + FEMSHELL_FSI, extra2=ROOT_F + " " + FEMSHELL_DEFORM, turbine_extra=ROTOR)
    out["two_zero"] = ok(run_case(mk("two0"), vf, tris, files0=scalars(TH1), **two))
    d = 0.003 * np.array(
        [[np.sin(i), np.cos(2 * i), np.sin(3 * i + 1)] for i in range(len(vf))]
    )
    out["d"] = d
    out["perm"] = vertex_order(out["fs1"] / "coords.dat", vf)
    files = scalars(TH1)
    # the injected file is in the surface vertex order
    files["surfaceDisplacement"] = vector_field("surfaceDisplacement", d[out["perm"]])
    out["two_disp"] = ok(run_case(mk("twod"), vf, tris, files0=files, **two))
    # the IEA templates silence blades 2/3 (writePerf false) and still ask for their node CSV
    quiet = dict(two, extra2=ROOT_F + " writePerf false; " + FEMSHELL_DEFORM)
    out["two_quiet"] = ok(run_case(mk("twoq"), vf, tris, files0=files, **quiet))
    return out


# ---- (a) vertices -------------------------------------------------------------------------

def test_a_coordinate_file_is_the_raw_frame_f_vertices(runs):
    # same vertex set (the surface reader orders the vertices itself), each one raw
    assert len(runs["perm"]) == len(runs["vf"])
    # contrast: the legacy contract writes the placed (global) cloud, not the raw one
    legacy = np.loadtxt(runs["legacy"] / "coords.dat", comments="#")
    assert np.abs(legacy - runs["vf"]).max() > 0.05


# ---- (b) force transform ------------------------------------------------------------------

def test_b_written_force_is_Rs_QR1_transpose_times_legacy_force(runs):
    legacy = read_trace(runs["legacy"] / "fsiForce.dat")
    fs = read_trace(runs["fs1"] / "fsiForce.dat")
    t = round(DT, 6)
    X_fs, F_fs, _ = fs[t]
    X_lg, F_lg, _ = legacy[t]
    # the femShell cloud (no displacement) sits where the legacy cloud does at the same azimuth
    assert np.abs(X_fs - X_lg).max() < TOL
    # A = Q(th) R_1: raw f vertices -> placed vertices
    A, _, res = affine_fit(runs["vf"][runs["perm"]], X_fs)
    assert res < TOL
    Rs = rodrigues((0, 1, 0), TH1)
    expected = (Rs @ A.T @ F_lg.T).T
    scale = np.abs(F_lg).max()
    assert scale > 0
    assert np.abs(F_fs - expected).max() < 1e-6 * scale
    # the transform is not a no-op: the global and the written forces differ
    assert np.abs(F_fs - F_lg).max() > 1e-2 * scale


# ---- (c) zero displacement placement ------------------------------------------------------

def test_c_zero_displacement_centroids_equal_legacy_at_same_azimuth(runs):
    for t in (DT,):
        assert np.abs(nodes(runs["fs1"], "blade1", t) - nodes(runs["legacy"], "blade1", t)).max() < TOL
    # Theta constant at the legacy step-2 azimuth: every femShell step sits at it
    ref = nodes(runs["legacy"], "blade1", 2 * DT)
    for t in (DT, 2 * DT):
        assert np.abs(nodes(runs["fs2"], "blade1", t) - ref).max() < TOL, "t=%g" % t


# ---- (d) Theta and AngularVelocity drive the rotor -----------------------------------------

def test_d_azimuth_follows_theta_not_the_omega_integration(runs):
    for t in (DT, 2 * DT):
        df = pd.read_csv(runs["fs2"] / TURBINE_CSV)
        row = df[np.isclose(df["time"], t)].iloc[0]
        assert row["angle_deg"] == pytest.approx(np.degrees(TH2), abs=1e-4)
        # omega from AngularVelocity (TSR 12), not the dict tipSpeedRatio 6
        assert row["tsr"] == pytest.approx(TSR, rel=1e-5)
    lg = pd.read_csv(runs["legacy"] / TURBINE_CSV)
    assert lg[np.isclose(lg["time"], DT)].iloc[0]["angle_deg"] == pytest.approx(np.degrees(TH1), abs=1e-4)


# ---- (e) blades 2 and 3 copy blade 1's deformation ----------------------------------------

def test_e_deformationFrom_blade_follows_blade1_elastic_displacement(runs):
    tris, vf = runs["tris"], runs["vf"]
    raw_cen = face_mean(tris, vf)
    u = (rodrigues((0, 1, 0), TH1).T @ runs["d"].T).T  # u = R_s(th)^T d
    ubar = face_mean(tris, u)
    moved = {}
    for blade in ("blade1", "blade2"):
        c0 = nodes(runs["two_zero"], blade, DT)
        A, b, res = affine_fit(raw_cen, c0)
        assert res < TOL, "%s zero-displacement placement is not affine" % blade
        expected = (A @ (raw_cen + ubar).T).T + b
        got = nodes(runs["two_disp"], blade, DT)
        assert np.abs(got - expected).max() < TOL, blade
        moved[blade] = np.abs(got - c0).max()
    assert moved["blade1"] > 1e-3 and moved["blade2"] > 1e-3
    # blade 2 has its own placement: it is not blade 1's cloud
    assert np.abs(nodes(runs["two_disp"], "blade2", DT) - nodes(runs["two_disp"], "blade1", DT)).max() > 0.05


def test_e_deformationFrom_blade_node_csv_with_writePerf_false(runs):
    # T18: writeNodePerf is independent of writePerf; the placed node positions of blade 2 are
    # O + Q(th) (R_2 (X + u) + t_2 - O) with u = R_s(th)^T d, as with writePerf true
    tris, vf = runs["tris"], runs["vf"]
    raw_cen = face_mean(tris, vf)
    ubar = face_mean(tris, (rodrigues((0, 1, 0), TH1).T @ runs["d"].T).T)
    case = runs["two_quiet"]
    assert (case / (NODES % "blade2")).is_file(), "blade2 wrote no node CSV"
    # writePerf false still silences the station CSV
    assert not (case / "postProcessing/bladeSurface/turbine.blade2.surface.csv").exists()
    c0 = nodes(runs["two_zero"], "blade2", DT)
    A, b, res = affine_fit(raw_cen, c0)
    assert res < TOL
    got = nodes(case, "blade2", DT)
    assert np.abs(got - ((A @ (raw_cen + ubar).T).T + b)).max() < TOL
    assert np.abs(got - c0).max() > 1e-3
    # blade 1 and the writePerf-true blade 2 are unchanged
    assert np.abs(nodes(case, "blade1", DT) - nodes(runs["two_disp"], "blade1", DT)).max() < TOL
    assert np.abs(got - nodes(runs["two_disp"], "blade2", DT)).max() < TOL


def test_e_deformationFrom_blade_registers_no_preCICE_fields(runs):
    # one coordinate file, blade 1's: blade 2 owns no preCICE mesh
    assert (runs["two_zero"] / "coords.dat").is_file()
    log = (runs["two_zero"] / "log.pimpleFoam").read_text()
    assert log.count("FSI coupling active") == 1


# ---- legacy bitwise unchanged -------------------------------------------------------------

def test_default_and_explicit_legacy_contract_are_bitwise_identical(runs):
    for rel in (NODES % "blade1", "fsiForce.dat", "coords.dat"):
        assert (runs["legacy"] / rel).read_bytes() == (runs["legacy_explicit"] / rel).read_bytes(), rel


# ---- (f) fatal errors ---------------------------------------------------------------------

def test_f_femshell_without_blade_root_frame_is_fatal(runs, tmp_path):
    case, code, out = run_case(tmp_path, runs["verts"], runs["tris"], FEMSHELL_FSI, turbine_extra=ROTOR)
    assert code != 0
    assert "contract femShell requires surfaceFrame bladeRoot" in out


def test_f_unknown_contract_is_fatal(runs, tmp_path):
    case, code, out = run_case(
        tmp_path, runs["vf"], runs["tris"], ROOT_F + " " + LEGACY_FSI.replace("fsi {", "fsi { contract wrong;")
    )
    assert code != 0
    assert "Unknown fsi contract 'wrong'" in out
    assert "legacy, femShell" in out


def test_f_unknown_deformation_target_is_fatal(runs, tmp_path):
    case, code, out = run_case(
        tmp_path,
        runs["vf"],
        runs["tris"],
        extra1=ROOT_F + " " + FEMSHELL_FSI,
        extra2=ROOT_F + " " + FEMSHELL_DEFORM.replace("blade1", "blade9"),
        turbine_extra=ROTOR,
    )
    assert code != 0
    assert "Unknown deformationFrom target 'blade9'" in out


def test_f_fsirotor_with_omega_override_is_fatal(runs, tmp_path):
    case, code, out = run_case(
        tmp_path,
        runs["vf"],
        runs["tris"],
        extra1=ROOT_F + " " + FEMSHELL_FSI,
        turbine_extra="fsiRotor {} omegaOverrideField omegaOverride;",
    )
    assert code != 0
    assert "fsiRotor and omegaOverrideField are mutually exclusive" in out


# ---- regressions from the independent verification ----------------------------------------

BUMP = """
functions
{
    bump
    {
        type    coded;
        libs    (utilityFunctionObjects);
        name    bump;
        codeInclude
        #{
            #include "uniformDimensionedFields.H"
        #};
        codeExecute
        #{
            if (mesh().time().timeIndex() >= 1)
            {
                uniformDimensionedScalarField& w = const_cast<uniformDimensionedScalarField&>
                (
                    mesh().time().lookupObject<uniformDimensionedScalarField>("AngularVelocity")
                );
                w.value() = %.15g;
            }
        #};
    }
}
""" % OMEGA
ELEMENT_CSV = Path("postProcessing/actuatorLineElements/0/turbine.blade1.element0.csv")


def rel_vel(case, t):
    df = pd.read_csv(case / ELEMENT_CSV)
    return df[np.isclose(df["time"], t)].iloc[0]["rel_vel_mag"]


def test_zero_omega_at_construction_then_omega(runs, tmp_path_factory):
    # A rotor that starts at rest (or whose omega arrives after construction) must still rotate
    # its elements: the element velocity direction may not depend on the construction omega
    args = (runs["vf"], runs["tris"], ROOT_F + " " + FEMSHELL_FSI)
    kw = dict(tsr=6.0, turbine_extra=ROTOR)
    control = ok(run_case(tmp_path_factory.mktemp("zctl"), *args, files0=scalars(0.0), **kw))
    zero = scalars(0.0)
    zero["AngularVelocity"] = uniform_scalar("AngularVelocity", 0.0, "[0 0 -1 0 0 0 0]")
    late = ok(run_case(tmp_path_factory.mktemp("zlate"), *args, files0=zero, control_extra=BUMP, **kw))
    ref = rel_vel(control, 2 * DT)
    assert ref > 5 * U_INF * 0.5  # the control really sees the blade speed (~92 vs 10 m/s)
    assert rel_vel(late, 2 * DT) == pytest.approx(ref, rel=0.05)


@pytest.fixture(scope="module")
def big_theta(tmp_path_factory):
    th = 2.0
    om = th / DT
    tsr = om * RADIUS / U_INF
    mk = lambda name: tmp_path_factory.mktemp(name)  # noqa: E731
    verts, tris = canonical_surface()
    vf = to_frame_f(verts)

    def sc(theta):
        return {
            "Theta": uniform_scalar("Theta", theta),
            "AngularVelocity": uniform_scalar("AngularVelocity", om, "[0 0 -1 0 0 0 0]"),
        }

    fs = ROOT_F + " " + FEMSHELL_FSI
    out = {"th": th, "vf": vf, "tris": tris}
    out["leg"] = ok(run_case(mk("bleg"), vf, tris, ROOT_F + " " + LEGACY_FSI, tsr=tsr))
    out["f0"] = ok(run_case(mk("bf0"), vf, tris, fs, tsr=6.0, turbine_extra=ROTOR, files0=sc(0.0)))
    out["fb"] = ok(run_case(mk("bfb"), vf, tris, fs, tsr=6.0, turbine_extra=ROTOR, files0=sc(th)))
    out["perm"] = vertex_order(out["fb"] / "coords.dat", vf)
    d = 0.003 * np.array([[np.sin(i), np.cos(2 * i), np.sin(3 * i + 1)] for i in range(len(vf))])
    out["d"] = d
    files = sc(th)
    files["surfaceDisplacement"] = vector_field("surfaceDisplacement", d[out["perm"]])
    two = dict(extra1=fs, extra2=ROOT_F + " " + FEMSHELL_DEFORM, turbine_extra=ROTOR)
    out["tz"] = ok(run_case(mk("btz"), vf, tris, files0=sc(th), **two))
    out["td"] = ok(run_case(mk("btd"), vf, tris, files0=files, **two))
    return out


def test_large_theta_sign_force_displacement(big_theta):
    b = big_theta
    th, vf, perm, t = b["th"], b["vf"], b["perm"], round(DT, 6)
    df = pd.read_csv(b["leg"] / TURBINE_CSV)
    assert df[np.isclose(df["time"], DT)].iloc[0]["angle_deg"] == pytest.approx(np.degrees(th), abs=1e-3)
    X0, _, _ = read_trace(b["f0"] / "fsiForce.dat")[t]
    XB, FB, _ = read_trace(b["fb"] / "fsiForce.dat")[t]
    _, FL, _ = read_trace(b["leg"] / "fsiForce.dat")[t]
    A0, _, r0 = affine_fit(vf[perm], X0)
    AB, _, rb = affine_fit(vf[perm], XB)
    assert r0 < TOL and rb < TOL
    # rotor rotation Q recovered from the placed clouds: angle th (right-handed) about the axis
    Q = AB @ np.linalg.inv(A0)
    assert np.arccos((np.trace(Q) - 1) / 2) == pytest.approx(th, abs=1e-6)
    w = np.array([Q[2, 1] - Q[1, 2], Q[0, 2] - Q[2, 0], Q[1, 0] - Q[0, 1]])
    assert (w / np.linalg.norm(w)) @ np.array([1.0, 0, 0]) > 0.99
    expected = (rodrigues((0, 1, 0), th) @ AB.T @ FL.T).T
    assert np.abs(FB - expected).max() < 1e-6 * np.abs(FL).max()
    # displacement, blades 1 and 2 (u = R_s^T d, own placement)
    tris = b["tris"]
    raw_cen = face_mean(tris, vf)
    ubar = face_mean(tris, (rodrigues((0, 1, 0), th).T @ b["d"].T).T)
    for blade in ("blade1", "blade2"):
        c0 = nodes(b["tz"], blade, DT)
        A, off, _ = affine_fit(raw_cen, c0)
        exp = (A @ (raw_cen + ubar).T).T + off
        got = nodes(b["td"], blade, DT)
        assert np.abs(got - exp).max() < 1e-7, blade
        assert np.abs(got - c0).max() > 1e-3


# ---- deformationFrom donor validation ----------------------------------------------------------

DONOR_CASES = {
    "donor_legacy": (ROOT_F + " " + LEGACY_FSI, ROOT_F + " " + FEMSHELL_DEFORM, "must have its own fsi block"),
    "donor_without_fsi": (ROOT_F, ROOT_F + " " + FEMSHELL_DEFORM, "must have its own fsi block"),
    "self": (
        ROOT_F + " fsi { contract femShell; deformationFrom blade1; }",
        ROOT_F + " " + FEMSHELL_FSI,
        "Unknown deformationFrom target 'blade1'",
    ),
    "chain": (
        ROOT_F + " fsi { contract femShell; deformationFrom blade2; }",
        ROOT_F + " " + FEMSHELL_DEFORM,
        "must have its own fsi block",
    ),
    "copier_legacy": (
        ROOT_F + " " + FEMSHELL_FSI,
        ROOT_F + " fsi { deformationFrom blade1; }",
        "fsi deformationFrom requires 'contract femShell'",
    ),
}


@pytest.mark.parametrize("name", sorted(DONOR_CASES))
def test_deformationFrom_donor_must_be_femShell(runs, tmp_path, name):
    extra1, extra2, message = DONOR_CASES[name]
    case, code, out = run_case(
        tmp_path, runs["vf"], runs["tris"], extra1=extra1, extra2=extra2,
        turbine_extra=ROTOR, files0=scalars(0.0),
    )
    assert code != 0
    assert message in out


def test_deformationFrom_rejects_a_different_surface_with_the_same_vertex_count(runs, tmp_path):
    case, code, out = run_case(
        tmp_path, runs["vf"], runs["tris"],
        extra1=ROOT_F + " " + FEMSHELL_FSI, extra2=ROOT_F + " " + FEMSHELL_DEFORM,
        turbine_extra=ROTOR, files0=scalars(0.0), stl2=runs["vf"] * 1.01,
    )
    assert code != 0
    assert "vertex coordinates differ" in out


# ---- compare_femshell_exports.py --copy-check (T18 live check) -----------------------------

def test_copy_check_detects_a_missing_or_wrong_deformation_copy():
    import importlib.util
    import sys

    path = Path(__file__).resolve().parents[1] / "validation/fsi-smoke/scripts/compare_femshell_exports.py"
    spec = importlib.util.spec_from_file_location("cfe_copy_check", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["cfe_copy_check"] = mod
    spec.loader.exec_module(mod)

    verts, tris = canonical_surface()
    vf = to_frame_f(verts)
    raw = face_mean(tris, vf)
    u = 3e-3 * np.array([[np.sin(i), np.cos(2 * i), np.sin(3 * i + 1)] for i in range(len(vf))])
    ubar = face_mean(tris, u)
    th = 0.4
    # blade b: x = O + Q(th) (R_b (X + u) + t_b - O), azimuth offsets 0 / 120 / 240 deg
    O = np.array([0.1, 0.0, -0.2])
    t_b = np.array([0.0, 0.0, 0.31])
    placed = {}
    for b, off in ((1, 0.0), (2, 120.0), (3, 240.0)):
        R = rodrigues((0, 0, 1), np.radians(off))
        placed[b] = (rodrigues((0, -1, 0), th) @ ((R @ (raw + ubar).T).T + t_b - O).T).T + O
    err = mod.copy_errors(raw, ubar, placed)
    for b in (1, 2, 3):
        assert err[b][0] < 1e-12, b
        assert err[b][1] > 1e-3, b  # undeformed shape does not fit: the check discriminates
    # blade 3 placed from an undeformed blade 1 (copy missing) is detected
    placed[3] = (rodrigues((0, -1, 0), th) @ ((rodrigues((0, 0, 1), np.radians(240)) @ raw.T).T + t_b - O).T).T + O
    err = mod.copy_errors(raw, ubar, placed)
    assert err[2][0] < 1e-12 and err[3][0] > 1e-3
    # a vertex displacement is averaged over each face
    fu = mod.face_displacement(np.array([vf[list(t)] for t in tris]), vf, u)
    assert np.abs(fu - ubar).max() < 1e-15
