# SPDX-License-Identifier: GPL-3.0-or-later
"""actuatorLineElement::pitch() rotates about the right point (fsi-surface-pressure-forces T8, L9).

`pitch(radians, chordFraction=0.25)` rotates the element about the chord point
``position + (chordMount - chordFraction) * chordLength * chordDirection`` (metres): the same
point the surface elements (`actuatorSurfaceElement`) and `bladeSurfaceSource.C` use for the
chord fraction ``chordFraction``. `tests/elementPitch` builds one element (position (1,2,3),
span +z, chord direction at an arbitrary angle in the xy plane) and pitches it once; the
printed position/chord/span are compared with the analytic right-handed rotation about that
pivot. For ``chordMount == chordFraction`` the pivot is the element position, so the element
must not move at all (pin).
"""
import math
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

APP_DIR = Path(__file__).resolve().parent / "elementPitch"

pytestmark = pytest.mark.skipif(
    not (os.environ.get("WM_PROJECT_VERSION") and shutil.which("wmake") and shutil.which("blockMesh")),
    reason="OpenFOAM environment not loaded",
)

POS = np.array([1.0, 2.0, 3.0])

CASE_FILES = {
    "system/controlDict": "application x;\nstartFrom startTime;\nstartTime 0;\nstopAt endTime;\n"
    "endTime 1;\ndeltaT 1;\nwriteControl timeStep;\nwriteInterval 1;\n",
    "system/fvSchemes": "ddtSchemes { default Euler; }\ngradSchemes { default Gauss linear; }\n"
    "divSchemes { default none; }\nlaplacianSchemes { default Gauss linear corrected; }\n"
    "interpolationSchemes { default linear; }\nsnGradSchemes { default corrected; }\n",
    "constant/transportProperties": "transportModel Newtonian;\nnu [0 2 -1 0 0 0 0] 1e-05;\n",
    "system/fvSolution": "solvers { }\n",
    "system/blockMeshDict": "convertToMeters 1;\n"
    "vertices ( (-5 -5 -5) (5 -5 -5) (5 5 -5) (-5 5 -5) (-5 -5 5) (5 -5 5) (5 5 5) (-5 5 5) );\n"
    "blocks ( hex (0 1 2 3 4 5 6 7) (2 2 2) simpleGrading (1 1 1) );\nedges ( );\n"
    "boundary ( all { type patch; faces ( (0 4 7 3) (1 2 6 5) (0 1 5 4) (3 7 6 2) (0 3 2 1) (4 5 6 7) ); } );\n",
}


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    appbin = tmp_path_factory.mktemp("appbin")
    env = dict(os.environ, FOAM_USER_APPBIN=str(appbin))
    subprocess.check_call(["wmake"], cwd=APP_DIR, env=env, stdout=subprocess.DEVNULL)
    case = tmp_path_factory.mktemp("case")
    for name, body in CASE_FILES.items():
        path = case / name
        path.parent.mkdir(parents=True, exist_ok=True)
        head = "FoamFile\n{\n    version 2.0;\n    format ascii;\n    class dictionary;\n    object %s;\n}\n" % path.name
        path.write_text(head + body + "\n")
    subprocess.check_call(["blockMesh", "-case", str(case)], env=env, stdout=subprocess.DEVNULL)
    return appbin / "elementPitch", env, case


def run(app, mount, chord, angle_deg, chord_dir, fraction=None):
    exe, env, case = app
    cmd = [str(exe), "-case", str(case), "-mount", str(mount), "-chord", str(chord),
           "-angleDeg", str(angle_deg), "-chordDir", "(%s %s 0)" % chord_dir]
    if fraction is not None:
        cmd += ["-fraction", str(fraction)]
    out = subprocess.run(cmd, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
    line = [ln for ln in out.stdout.splitlines() if ln.startswith("pos=")][0]
    vec = lambda key: np.array([float(v) for v in re.search(key + r"=\((.*?)\)", line).group(1).split()])
    return vec("pos"), vec("chord"), vec("span")


def rot_z(a):
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


def expected(mount, chord, angle_deg, chord_dir, fraction=0.25):
    a = math.radians(angle_deg)
    u = np.array([chord_dir[0], chord_dir[1], 0.0])
    pivot = POS + u * chord * (mount - fraction)
    R = rot_z(a)
    return pivot + R @ (POS - pivot), R @ u, np.array([0.0, 0.0, 1.0])


X, D, E = (1, 0), (0.6, 0.8), (-0.8, 0.6)  # exact short-decimal unit chord directions
CASES = [
    (0.25, 1.0, 12.0, X, None),    # pivot == position: no displacement
    (0.25, 2.0, 12.0, D, None),
    (0.5, 1.0, 12.0, X, None),     # circular root section
    (0.5, 2.0, 12.0, D, None),
    (0.316, 0.8, -7.5, D, None),   # SNL-FFA-W3-500
    (0.316, 3.0, 4.127, E, None),  # IEA-scale chord
    (0.5, 2.0, 12.0, D, 0.5),      # explicit fraction == mount: no displacement
    (0.316, 2.0, 12.0, E, 0.5),    # explicit fraction != 0.25
]


@pytest.mark.parametrize("mount,chord,angle,chord_dir,fraction", CASES)
def test_pitch_rotates_about_the_chord_point_in_metres(app, mount, chord, angle, chord_dir, fraction):
    pos, ch, sp = run(app, mount, chord, angle, chord_dir, fraction)
    ep, ec, es = expected(mount, chord, angle, chord_dir, 0.25 if fraction is None else fraction)
    assert pos == pytest.approx(ep, abs=1e-9)
    assert ch == pytest.approx(ec, abs=1e-9)
    assert sp == pytest.approx(es, abs=1e-9)


@pytest.mark.parametrize("chord", [0.5, 3.0])
def test_element_does_not_move_when_mount_equals_pitch_fraction(app, chord):
    pos, _, _ = run(app, 0.25, chord, 20.0, D)
    assert pos == pytest.approx(POS, abs=1e-12)
