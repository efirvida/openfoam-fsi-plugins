# SPDX-License-Identifier: GPL-3.0-or-later
"""Units and frame of the per-vertex force exported to preCICE (fsi-surface-pressure-forces T1, S2/S5).

Runs the incompressible AFTAL blade-surface fixture (`tests/bladeSurfaceAFTAL`,
pimpleFoam, one element) with density `rho 2.5` in the blade dictionary and an
`fsi { debugFile ...; }` block. The debug file is the per-vertex force registry
field (`surfaceForces`) the adapter reads, in the order of the surface vertices.

Both files carry six significant digits, hence rtol 1e-5.

Contract: the exported field is in newtons, global frame, so the vertex sum is
`rho` times the element force of the element CSV (which is per unit density in
the incompressible solver, m4/s2) component by component, and it scales
linearly with `rho`. The flow does not depend on `rho` (kinematic), so the
element force is identical between densities. Without the `fsi` block no debug
file exists (S5: the layer is off, nothing is exported).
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
ELEMENT_CSV = Path("postProcessing/actuatorLineElements/0/turbine.blade1.element0.csv")
RHO = 2.5

pytestmark = pytest.mark.skipif(
    shutil.which("pimpleFoam") is None, reason="OpenFOAM environment not loaded"
)


def run_case(root, rho, fsi):
    case = root / "case"
    shutil.copytree(CASE, case)
    for name in os.listdir(case):
        p = case / name
        if name in ("0", "postProcessing") or name.startswith("log."):
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    fv = case / "system" / "fvOptions"
    text = fv.read_text()
    text, n = re.subn(r"rho\s+1\.0;", "rho %g;" % rho + ('\n                fsi { debugFile "fsiForce.dat"; }' if fsi else ""), text)
    assert n == 1
    fv.write_text(text)
    proc = subprocess.run(["./Allrun"], cwd=case, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
    return case


def vertex_sum(case, time):
    """Sum of the exported per-vertex force at the first write of `time`."""
    rows = []
    active = False
    for line in (case / "fsiForce.dat").read_text().splitlines():
        if line.startswith("# t"):
            active = abs(float(line.split()[2]) - time) < 1e-9
        elif active:
            rows.append([float(v) for v in line.split()[4:7]])
    assert rows, "no vertex block at t=%g" % time
    return np.sum(rows, axis=0)


def element_force(case, time):
    df = pd.read_csv(case / ELEMENT_CSV)
    row = df[np.isclose(df["time"], time)].iloc[0]
    return np.array([row["fx"], row["fy"], row["fz"]])


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    out = {}
    for rho in (1.0, RHO):
        out[rho] = run_case(tmp_path_factory.mktemp("fsiunits%g" % rho), rho, True)
    return out


@pytest.mark.parametrize("time", [0.001, 0.002])
def test_exported_force_is_newtons_global_frame(runs, time):
    fe = element_force(runs[RHO], time)
    assert np.linalg.norm(fe) > 1.0  # non-trivial load
    np.testing.assert_allclose(vertex_sum(runs[RHO], time), RHO * fe, rtol=1e-5)


def test_exported_force_scales_with_rho(runs):
    t = 0.001
    np.testing.assert_allclose(
        vertex_sum(runs[RHO], t), RHO * vertex_sum(runs[1.0], t), rtol=1e-5
    )
    np.testing.assert_allclose(
        element_force(runs[RHO], t), element_force(runs[1.0], t), rtol=1e-5
    )


def test_fsi_off_exports_nothing_and_flow_unchanged(tmp_path_factory):
    """S5: no `fsi` block -> nothing exported, element loads independent of rho.

    The delivered fixture (rho 1.0, no fsi) and a rho 2.5 run without the fsi
    block must give bitwise equal element CSVs (the flow is kinematic).
    """
    off = run_case(tmp_path_factory.mktemp("fsioff"), RHO, False)
    ref = run_case(tmp_path_factory.mktemp("fsiref"), 1.0, False)
    assert not (off / "fsiForce.dat").exists()
    np.testing.assert_array_equal(
        pd.read_csv(off / ELEMENT_CSV).to_numpy(),
        pd.read_csv(ref / ELEMENT_CSV).to_numpy(),
    )
