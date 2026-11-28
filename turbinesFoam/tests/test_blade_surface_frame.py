# SPDX-License-Identifier: GPL-3.0-or-later
"""Blade-surface input frame and FSI vertex cloud (fsi-surface-pressure-forces T12, S6/S9).

Fixture: the one-element incompressible AFTAL blade-surface case (`tests/bladeSurfaceAFTAL`),
the plate replaced by a twisted, asymmetric closed-ring surface generated here, with a static
`azimuthalOffset 30` and `tiltAngle 5` so the placement is composed with real static transforms.

Contract:
 - default (`surfaceFrame canonical`): the legacy behaviour, the input file is the canonical
   generation frame (+z span, +y chord TE->LE, +x = y ^ z);
 - `surfaceFrame bladeRoot; surfaceRootOffset <m>;`: the file is the blade-root frame f of the
   fem-shell/WindIO v2 mesh (+z span from the root, +x chord TE->LE, +y suction). f -> canonical is
   Rz(+90 deg), z_c = z_f + offset, so a frame-f file gives the same centroids and normals as the
   equivalent canonical file (x_f = y_c, y_f = -x_c, z_f = z_c - offset) read with the legacy option;
 - `surfaceFrame bladeRoot` without `surfaceRootOffset`, or an unknown frame, is a fatal error;
 - FSI at zero displacement: the centroids of every step equal those of the non-FSI run (the
   vertex cloud used by the per-step rebuild is the placed one, not the raw file), the exported
   coordinate file is the placed cloud, and the normals/areas stay those of the placement.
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
NODE_CSV = Path("postProcessing/bladeSurface/turbine.blade1.surface_nodes.csv")
OFFSET = 0.30
TIMES = (0.001, 0.002)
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


def run_case(root, stl_verts, tris, blade_extra="", tsr=None):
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
        "tipSpeedRatio %s;\n        azimuthalOffset 30;\n        tiltAngle 5;" % (6.0 if tsr is None else tsr),
        text,
    )
    assert n == 1
    text, n = re.subn(r"rho\s+1\.0;", "rho 1.0;\n                " + blade_extra, text)
    assert n == 1
    fv.write_text(text)
    proc = subprocess.run(["./Allrun"], cwd=case, capture_output=True, text=True)
    log = case / "log.pimpleFoam"
    out = log.read_text() if log.is_file() else ""
    return case, proc.returncode, out + proc.stdout[-2000:] + proc.stderr[-2000:]


def nodes(case, time):
    df = pd.read_csv(case / NODE_CSV)
    d = df[np.isclose(df["time"], time)]
    assert len(d), "no node rows at t=%g" % time
    return d[["x", "y", "z"]].to_numpy(), d[["nx", "ny", "nz"]].to_numpy(), d["area"].to_numpy()


def read_cloud(path):
    return np.loadtxt(path, comments="#")


def ok(result):
    case, code, out = result
    assert code == 0, out[-3000:]
    return case


FSI = 'fsi { coordinateFile "coords.dat"; debugFile "fsiForce.dat"; debugPrecision 12; }'
ROOT_F = "surfaceFrame bladeRoot; surfaceRootOffset %g;" % OFFSET


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    mk = lambda name: tmp_path_factory.mktemp(name)  # noqa: E731
    verts, tris = canonical_surface()
    vf = to_frame_f(verts)
    out = {"verts": verts, "tris": tris, "vf": vf}
    out["canon"] = ok(run_case(mk("canon"), verts, tris, "writeNodePerf true;"))
    out["canon_explicit"] = ok(
        run_case(mk("canonx"), verts, tris, "writeNodePerf true; surfaceFrame canonical;")
    )
    out["frameF"] = ok(run_case(mk("framef"), vf, tris, "writeNodePerf true; " + ROOT_F))
    out["frameF_fsi"] = ok(run_case(mk("framefsi"), vf, tris, "writeNodePerf true; " + ROOT_F + " " + FSI))
    # static rotor (tsr 0): the FSI cloud at init equals the cloud at every later step
    out["canon_static"] = ok(run_case(mk("canons"), verts, tris, "writeNodePerf true;", tsr=0.0))
    out["frameF_fsi_static"] = ok(
        run_case(mk("framefsis"), vf, tris, "writeNodePerf true; " + ROOT_F + " " + FSI, tsr=0.0)
    )
    return out


def test_frame_f_gives_the_canonical_placement(runs):
    for t in TIMES:
        pc, nc, ac = nodes(runs["canon"], t)
        pf, nf, af = nodes(runs["frameF"], t)
        assert np.allclose(pf, pc, rtol=0, atol=TOL)
        assert np.allclose(nf, nc, rtol=0, atol=TOL)
        assert np.allclose(af, ac, rtol=1e-6, atol=0)


def test_frame_f_root_offset_is_used(runs, tmp_path):
    # a wrong offset moves every centroid by the error along the (placed) span
    verts, tris = runs["verts"], runs["tris"]
    case = ok(run_case(tmp_path, runs["vf"], tris, "writeNodePerf true; surfaceFrame bladeRoot; surfaceRootOffset 0.25;"))
    p, _, _ = nodes(case, TIMES[0])
    pc, _, _ = nodes(runs["canon"], TIMES[0])
    assert np.allclose(np.linalg.norm(p - pc, axis=1), 0.05, atol=TOL)


def test_default_and_explicit_canonical_are_bitwise_identical(runs):
    a = (runs["canon"] / NODE_CSV).read_bytes()
    b = (runs["canon_explicit"] / NODE_CSV).read_bytes()
    assert a == b


def test_fsi_zero_displacement_centroids_match_non_fsi_every_step(runs):
    for t in TIMES:
        pc, nc, ac = nodes(runs["canon"], t)
        pq, nq, aq = nodes(runs["frameF_fsi"], t)
        assert np.allclose(pq, pc, rtol=0, atol=TOL), "FSI centroids differ at t=%g" % t
        assert np.allclose(nq, nc, rtol=0, atol=TOL)
        assert np.allclose(aq, ac, rtol=1e-6, atol=0)


def test_fsi_coordinate_file_is_the_placed_cloud(runs):
    # affine fit raw-canonical centroids -> placed centroids of the (trusted) static legacy run,
    # then the file must be that map applied to the canonical vertices (set comparison)
    verts, tris = runs["verts"], runs["tris"]
    cen = np.array([verts[list(t)].mean(axis=0) for t in tris])
    pc, _, _ = nodes(runs["canon_static"], TIMES[0])
    A = np.column_stack([cen, np.ones(len(cen))])
    M, res, *_ = np.linalg.lstsq(A, pc, rcond=None)
    assert np.abs(A @ M - pc).max() < TOL, "centroid order or placement not affine"
    expected = np.column_stack([verts, np.ones(len(verts))]) @ M
    cloud = read_cloud(runs["frameF_fsi_static"] / "coords.dat")
    assert cloud.shape == expected.shape
    d = np.linalg.norm(cloud[:, None, :] - expected[None, :, :], axis=2).min(axis=1)
    assert d.max() < FILE_TOL, "coordinate file is not the placed cloud (max %g m)" % d.max()
    # the cloud is also what every step rebuilds from: static run, zero displacement
    for t in TIMES:
        pq, _, _ = nodes(runs["frameF_fsi_static"], t)
        assert np.allclose(pq, pc, rtol=0, atol=TOL)


def test_missing_root_offset_is_fatal(runs, tmp_path):
    case, code, out = run_case(tmp_path, runs["vf"], runs["tris"], "surfaceFrame bladeRoot;")
    assert code != 0
    assert "surfaceRootOffset" in out


def test_unknown_frame_is_fatal(runs, tmp_path):
    case, code, out = run_case(tmp_path, runs["vf"], runs["tris"], "surfaceFrame wrong;")
    assert code != 0
    assert "Unknown surfaceFrame 'wrong'" in out
