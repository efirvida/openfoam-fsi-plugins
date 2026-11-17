# SPDX-License-Identifier: GPL-3.0-or-later
"""Construction span injected for a blade-root-frame surface (fsi-surface-pressure-forces T15, S6).

A `surfaceFrame bladeRoot` surface (fem-shell/WindIO v2, frame f) carries prebend and sweep itself, while the
element points of `axialFlowTurbineALSource` already include prebend, sweep and cone. The injected
`surfaceSpanDirection` must therefore be the coned span only (unit radial rotated by the cone, then the blade
azimuth), not `tipPoint - rootPoint` (which would count the prebend twice).

Fixture: the AFTAL blade-surface case (`tests/bladeSurfaceAFTAL`) with a static rotor (tsr 0), 30 deg blade azimuth,
a 10 deg cone, a quadratic prebend in `axialDistance` and a frame-f STL made of regular elliptical rings centred on
the quarter chord of each element geometry row, laid on the prebent line (y_f = axial distance, z_f = radius - root
offset). The mean of the triangle centroids of a ring band is exactly the mean of its two ring centres (regular
polygon), so every placed band centre must lie on the element line (mean of its two row points).

Tolerance 1e-6 m on a 0.45 m rotor: the STL is read in single precision (~1e-8 m here) and the CSV carries six
significant digits; the rings, the rows and the frame are otherwise exactly consistent, so a real placement error
(prebend counted twice: ~1e-2 m) is four orders above it.
"""
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from test_blade_surface_frame import write_stl

CASE = Path(__file__).resolve().parent / "bladeSurfaceAFTAL"
NODE_CSV = Path("postProcessing/bladeSurface/turbine.blade1.surface_nodes.csv")
OFFSET = 0.15  # hub radius: frame-f z = radius - OFFSET
CONE = 10.0
AZIMUTH = 30.0
# axialDistance (prebend), radius: four geometry rows = three elements
ROWS = [(0.00, 0.20), (0.03, 0.28), (0.08, 0.36), (0.15, 0.44)]
N_RING = 16
TOL = 1e-6

pytestmark = pytest.mark.skipif(
    shutil.which("pimpleFoam") is None, reason="OpenFOAM environment not loaded"
)


def frame_f_surface():
    """Rings in planes z_f = r - OFFSET, centre (0, axialDistance), semi-axes 0.05 (chord x) and 0.01 (y)."""
    verts = []
    for a, r in ROWS:
        for j in range(N_RING):
            t = 2 * np.pi * j / N_RING
            verts.append([0.05 * np.cos(t), a + 0.01 * np.sin(t), r - OFFSET])
    tris = []
    for k in range(len(ROWS) - 1):
        for j in range(N_RING):
            a = k * N_RING + j
            b = k * N_RING + (j + 1) % N_RING
            c = (k + 1) * N_RING + (j + 1) % N_RING
            d = (k + 1) * N_RING + j
            tris += [(a, b, c), (a, c, d)]
    return np.array(verts), tris


def rodrigues(v, axis, angle):
    axis = np.asarray(axis, float)
    axis = axis / np.linalg.norm(axis)
    c, s = np.cos(angle), np.sin(angle)
    return v * c + np.cross(axis, v) * s + axis * np.dot(axis, v) * (1 - c)


def element_row_points(cone_deg):
    """Row points as axialFlowTurbineALSource builds them: axis (1 0 0), vertical z, azimuthal axis ^ vertical."""
    axis, azim_dir = np.array([1.0, 0, 0]), np.array([0.0, -1, 0])
    pts = []
    for a, r in ROWS:
        p = a * axis + r * np.array([0.0, 0, 1])
        p = rodrigues(p, azim_dir, -np.radians(cone_deg))
        pts.append(rodrigues(p, axis, np.radians(AZIMUTH)))
    return np.array(pts)


def run_case(root, cone_deg):
    case = root / "case"
    shutil.copytree(CASE, case)
    for name in os.listdir(case):
        p = case / name
        if name in ("0", "postProcessing") or name.startswith("log."):
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    verts, tris = frame_f_surface()
    write_stl(case / "geometry" / "surface.stl", verts, tris)
    ed = case / "system" / "elementData"
    text = ed.read_text()
    head = text[: text.index("(0.0    0.30")]
    body = "\n".join("(%g %g 0.0 0.1 0.25 0.0)" % (a, r) for a, r in ROWS) + "\n"
    ed.write_text(head + body)
    fv = case / "system" / "fvOptions"
    text = fv.read_text()
    text = text.replace('"geometry/plate.stl"', '"geometry/surface.stl"')
    text, n = re.subn(
        r"tipSpeedRatio\s+6\.0;",
        "tipSpeedRatio 0;\n        azimuthalOffset %g;\n        coneAngle %g;" % (AZIMUTH, cone_deg),
        text,
    )
    assert n == 1
    text, n = re.subn(r"nElements\s+1;", "nElements %d;" % (len(ROWS) - 1), text)
    assert n == 1
    text, n = re.subn(
        r"rho\s+1\.0;",
        "rho 1.0;\n                surfaceFrame bladeRoot; surfaceRootOffset %g;" % OFFSET,
        text,
    )
    assert n == 1
    fv.write_text(text)
    proc = subprocess.run(["./Allrun"], cwd=case, capture_output=True, text=True)
    log = case / "log.pimpleFoam"
    out = log.read_text() if log.is_file() else ""
    return case, proc.returncode, out + proc.stdout[-2000:] + proc.stderr[-2000:]


def band_centres(case):
    df = pd.read_csv(case / NODE_CSV)
    d = df[np.isclose(df["time"], df["time"].min())]
    xyz = d[["x", "y", "z"]].to_numpy()
    per = 2 * N_RING
    assert len(xyz) == per * (len(ROWS) - 1)
    return np.array([xyz[k * per:(k + 1) * per].mean(axis=0) for k in range(len(ROWS) - 1)])


@pytest.mark.parametrize("cone", [CONE, 0.0])
def test_placed_quarter_chord_points_lie_on_the_element_line(tmp_path, cone):
    case, code, out = run_case(tmp_path, cone)
    assert code == 0, out[-3000:]
    pts = element_row_points(cone)
    expected = 0.5 * (pts[:-1] + pts[1:])
    err = np.linalg.norm(band_centres(case) - expected, axis=1)
    assert err.max() < TOL, "band centre off the element line by %s m" % np.round(err, 6)
