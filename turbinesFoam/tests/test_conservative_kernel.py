# SPDX-License-Identifier: GPL-3.0-or-later
"""Conservative cosine blade-surface kernel (fsi-surface-pressure-forces T17, L28/L30).

The default `kernel cosine` deposits `f_c = -F w_c / V_c` with the dimensionless cosine weight
`w_c`: it is neither volume weighted nor renormalised, so `Sum_c f_c V_c = -F Sum_c w_c` differs from
`-F` where the support of a node is not a uniform cubic stencil (measured 1.4-1.6x on the IEA-15 asm
mesh, T16). `kernel cosineConservative` deposits `f_c = -F w_c / Sum_c'(w_c' V_c')`, so that
`Sum_c f_c V_c = -F` exactly per node (the minus sign is the reaction on the flow).

Fixture: the one-element incompressible AFTAL blade-surface case (`tests/bladeSurfaceAFTAL`) with its
background mesh replaced by two blocks of different cell size (x cells 0.05 m for x < 0.05 and 0.2 m
beyond, y/z 0.1 m), the plate (x = 0) being within the support of the interface. The deposited force
integral is `Sum_c f_c V_c` of the written blade force field (`writeForceField`, 16 digits) and the node
force total is the exported per-vertex force (`fsi { debugFile }`, 16 digits); both of the last
distribution.

Contract:
 - cosineConservative: |Sum f V + Sum F| <= 1e-10 |Sum F| per component, serial and in parallel
   (two ranks cut at x = -0.1, so each node's support has cells on both ranks and the per-node
   denominator is reduced across ranks);
 - default cosine: not conservative on this mesh (documents the defect, deviation > 1e-2);
 - the default kernel result does not depend on the new code path (explicit `kernel cosine` equals
   the default key bit for bit); an unknown kernel name is a fatal error naming the valid kernels.
"""
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

CASE = Path(__file__).resolve().parent / "bladeSurfaceAFTAL"
TIME = "0.002"
TOL = 1e-10

pytestmark = pytest.mark.skipif(
    shutil.which("pimpleFoam") is None, reason="OpenFOAM environment not loaded"
)

BLOCK_MESH = """FoamFile { version 2.0; format ascii; class dictionary; object blockMeshDict; }
convertToMeters 1;
vertices
(
    (-0.5 -0.8 -0.8) (0.05 -0.8 -0.8) (0.05 0.8 -0.8) (-0.5 0.8 -0.8)
    (-0.5 -0.8  0.8) (0.05 -0.8  0.8) (0.05 0.8  0.8) (-0.5 0.8  0.8)
    (1.05 -0.8 -0.8) (1.05 0.8 -0.8) (1.05 -0.8  0.8) (1.05 0.8  0.8)
);
blocks
(
    hex (0 1 2 3 4 5 6 7) (11 16 16) simpleGrading (1 1 1)
    hex (1 8 9 2 5 10 11 6) (5 16 16) simpleGrading (1 1 1)
);
edges ();
boundary
(
    inlet { type patch; faces ((0 4 7 3)); }
    outlet { type patch; faces ((8 9 11 10)); }
    walls
    {
        type wall;
        faces ((0 1 5 4) (1 8 10 5) (3 7 6 2) (2 6 11 9) (0 3 2 1) (1 2 9 8) (4 5 6 7) (5 10 11 6));
    }
);
"""

TOPO = """FoamFile { version 2.0; format ascii; class dictionary; object topoSetDict; }
actions ( { name turbine; type cellSet; action new; source boxToCell; box (-0.5 -0.8 -0.8) (1.05 0.8 0.8); } );
"""

DECOMPOSE = """FoamFile { version 2.0; format ascii; class dictionary; object decomposeParDict; }
numberOfSubdomains 2;
method simple;
simpleCoeffs { n (2 1 1); delta 0.001; }
"""


def run_case(root, kernel_line, parallel=False):
    case = root / "case"
    shutil.copytree(CASE, case)
    for name in os.listdir(case):
        p = case / name
        if name in ("0", "postProcessing") or name.startswith("log."):
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    (case / "system" / "blockMeshDict").write_text(BLOCK_MESH)
    (case / "system" / "topoSetDict").write_text(TOPO)
    (case / "system" / "decomposeParDict").write_text(DECOMPOSE)
    cd = case / "system" / "controlDict"
    cd.write_text(cd.read_text().replace("timePrecision   6;", "timePrecision   6;\nwritePrecision  16;"))
    fv = case / "system" / "fvOptions"
    text = fv.read_text()
    text, n = re.subn(r"kernel\s+cosine;", kernel_line, text)
    assert n == 1
    text, n = re.subn(
        r"rho\s+1\.0;",
        'rho 1.0;\n                writeForceField true;\n'
        '                fsi { debugFile "fsiForce.dat"; debugPrecision 16; }',
        text,
    )
    assert n == 1
    fv.write_text(text)
    proc = subprocess.run(
        ["./Allrun"] + (["-parallel"] if parallel else []), cwd=case, capture_output=True, text=True
    )
    log = case / "log.pimpleFoam"
    out = (log.read_text() if log.is_file() else "") + proc.stdout[-2000:] + proc.stderr[-2000:]
    return case, proc.returncode, out


def run_post(case, parallel):
    cmd = ["postProcess", "-func", "writeCellVolumes", "-time", TIME]
    if parallel:
        cmd = ["mpirun", "-np", "2"] + cmd[:1] + ["-parallel"] + cmd[1:]
    proc = subprocess.run(cmd, cwd=case, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout[-1500:] + proc.stderr[-1500:]


def read_field(path):
    """Values of a volScalarField/volVectorField internalField file as an array."""
    text = path.read_text()
    m = re.search(r"internalField\s+uniform\s+(\(?[^;]*\)?);", text)
    if m:
        raise AssertionError("uniform field %s (no deposit?)" % path)
    m = re.search(r"internalField\s+nonuniform\s+List<(\w+)>\s*(\d+)\s*\((.*?)\n\)\s*;", text, re.S)
    assert m, "cannot parse %s" % path
    n = int(m.group(2))
    body = m.group(3)
    vals = [float(v) for v in re.findall(r"[-+0-9.eE]+", body)]
    arr = np.array(vals)
    return arr.reshape(n, 3) if m.group(1) == "vector" else arr


def deposited(case, parallel):
    """Sum_c f_c V_c of the written blade force field (all ranks)."""
    run_post(case, parallel)
    dirs = [case / ("processor%d" % r) for r in range(2)] if parallel else [case]
    total = np.zeros(3)
    for d in dirs:
        f = read_field(d / TIME / "force.turbine.blade1")
        v = read_field(d / TIME / "V")
        total += (f * v[:, None]).sum(axis=0)
    return total


def node_force_total(case):
    """Sum of the exported per-vertex force of the last distribution at TIME."""
    rows, active = [], False
    for line in (case / "fsiForce.dat").read_text().splitlines():
        if line.startswith("# t"):
            active = abs(float(line.split()[2]) - float(TIME)) < 1e-9
            rows = [] if active else rows
        elif active:
            rows.append([float(v) for v in line.split()[4:7]])
    assert rows, "no vertex block at t=%s" % TIME
    return np.sum(rows, axis=0)


def ok(result):
    case, code, out = result
    assert code == 0, out[-3000:]
    return case


@pytest.fixture(scope="module")
def serial(tmp_path_factory):
    mk = lambda n: tmp_path_factory.mktemp(n)  # noqa: E731
    return {
        "default": ok(run_case(mk("kdef"), "")),
        "cosine": ok(run_case(mk("kcos"), "kernel cosine;")),
        "conservative": ok(run_case(mk("kcons"), "kernel cosineConservative;")),
    }


def test_conservative_kernel_deposits_the_node_force_exactly(serial):
    case = serial["conservative"]
    F = node_force_total(case)
    assert np.linalg.norm(F) > 1.0  # non-trivial load
    dep = deposited(case, False)
    # the distributed force acts on the flow: the reaction of the blade force
    np.testing.assert_allclose(dep, -F, rtol=0, atol=TOL * np.linalg.norm(F))


def test_default_cosine_is_not_conservative_on_the_refinement_interface(serial):
    case = serial["cosine"]
    F = node_force_total(case)
    dep = deposited(case, False)
    assert np.linalg.norm(dep + F) > 1e-2 * np.linalg.norm(F), (dep, F)


def test_default_key_and_explicit_cosine_are_bitwise_identical(serial):
    a = (serial["default"] / "postProcessing/bladeSurface/turbine.blade1.surface_nodes.csv").read_bytes()
    b = (serial["cosine"] / "postProcessing/bladeSurface/turbine.blade1.surface_nodes.csv").read_bytes()
    assert a == b
    assert (serial["default"] / "fsiForce.dat").read_bytes() == (serial["cosine"] / "fsiForce.dat").read_bytes()


def test_unknown_kernel_is_fatal(tmp_path):
    _, code, out = run_case(tmp_path, "kernel nonsense;")
    assert code != 0
    assert "Unknown blade surface kernel 'nonsense'" in out
    assert "cosineConservative" in out


@pytest.mark.skipif(shutil.which("mpirun") is None, reason="mpirun not available")
def test_conservative_kernel_in_parallel_reduces_the_denominator(tmp_path_factory, serial):
    case = ok(run_case(tmp_path_factory.mktemp("kpar"), "kernel cosineConservative;", parallel=True))
    F = node_force_total(case)
    dep = deposited(case, True)
    np.testing.assert_allclose(dep, -F, rtol=0, atol=TOL * np.linalg.norm(F))
    # the decomposed run is the serial run: same node force total
    np.testing.assert_allclose(F, node_force_total(serial["conservative"]), rtol=1e-6)


# --- fsi-smoke pass-through (no OpenFOAM needed) ---------------------------------------------
def _prepare(tmp_path, template_kernel, **env):
    import test_fsi_femshell_wiring as wiring

    tpl = wiring.make_template(tmp_path)
    fv = tpl / "system" / "fvOptions"
    if template_kernel:
        text = fv.read_text()
        text, n = re.subn(
            r"(\n[ ]*blade1\s*\{)", r"\1\n            kernel            %s;" % template_kernel, text, count=1
        )
        assert n == 1
        fv.write_text(text)
    run = tmp_path / "run"
    e = {k: v for k, v in os.environ.items() if k not in ("CONTRACT", "ROOT_OFFSET", "KERNEL", "MESHFACTOR")}
    e.update(env)
    p = subprocess.run(["sh", str(wiring.PREPARE), str(tpl), str(run), "uniform"],
                       capture_output=True, text=True, env=e)
    return p, run, wiring


def test_fsi_smoke_accepts_the_conservative_kernel_and_replaces_the_template_kernel(tmp_path):
    p, run, wiring = _prepare(tmp_path, "cosineConservative", CONTRACT="femshell", ROOT_OFFSET="3.97",
                              KERNEL="gaussian", MESHFACTOR="1.5")
    assert p.returncode == 0, p.stderr
    b1 = wiring.block((run / "system" / "fvOptions").read_text(), "blade1")
    assert b1.count("kernel ") == 1 and "kernel            gaussian;" in b1
    (tmp_path / "c").mkdir()
    p, run, wiring = _prepare(tmp_path / "c", "cosine", CONTRACT="femshell", ROOT_OFFSET="3.97",
                              KERNEL="cosineConservative")
    assert p.returncode == 0, p.stderr
    b1 = wiring.block((run / "system" / "fvOptions").read_text(), "blade1")
    assert b1.count("kernel ") == 1 and "kernel            cosineConservative;" in b1
    assert "meshFactor" not in b1


def test_fsi_smoke_without_kernel_keeps_the_template_kernel(tmp_path):
    p, run, wiring = _prepare(tmp_path, "cosineConservative", CONTRACT="femshell", ROOT_OFFSET="3.97")
    assert p.returncode == 0, p.stderr
    assert "kernel            cosineConservative;" in (run / "system" / "fvOptions").read_text()
