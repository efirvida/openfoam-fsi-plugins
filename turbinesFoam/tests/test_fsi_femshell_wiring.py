# SPDX-License-Identifier: GPL-3.0-or-later
"""fem-shell contract of the fsi-smoke bench (fsi-surface-pressure-forces T13b, S8 S10 S11 S12 d-f).

Covers `wire_case.py --contract femshell`, `precice-config-femshell.xml`,
`check_coupling.py --contract femshell` (synthetic traces) and, when preCICE and
a GCC 14 toolchain are available, the dummy solid `--contract femshell` run
against the fluid stand-in `dummy-solid/fluidstub.cpp` (skipped otherwise).
"""
import importlib.util
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SMOKE = Path(__file__).resolve().parents[1] / "validation" / "fsi-smoke"


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, SMOKE / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


check = load("fsi_femshell_check", "scripts/check_coupling.py")
wire = load("fsi_femshell_wire", "scripts/wire_case.py")

AXIS = (0.0, 1.0, 0.0)
FVOPTIONS = (
    "turbine\n{\n    type axialFlowTurbineALSource;\n"
    "    axialFlowTurbineALSourceCoeffs\n    {\n        tipSpeedRatio 8.9;\n"
    "        blades\n        {\n"
    "            blade1\n            {\n                nElements 3;\n            }\n"
    "            blade2\n            {\n                $blade1;\n                azimuthalOffset 120;\n            }\n"
    "            blade3\n            {\n                $blade1;\n                azimuthalOffset 240;\n            }\n"
    "        }\n    }\n}\n")


def rot(v, th, axis=AXIS):
    return check._rot(v, axis, th)


def make_run(tmp_path, fvoptions=FVOPTIONS):
    run = tmp_path / "run"
    (run / "system").mkdir(parents=True)
    (run / "system" / "fvOptions").write_text(fvoptions)
    (run / "system" / "controlDict").write_text('libs\n(\n    "libturbinesFoam.so"\n);\n')
    return run


def wire_femshell(run, *extra):
    return wire.main(["wire_case.py", "--run-dir", str(run), "--blades", "1",
                      "--contract", "femshell", "--root-offset", "3.97", *extra])


def block(text, name):
    start, _, end = wire.find_block(text, name)
    return text[start:end]


# --- wire_case ---------------------------------------------------------------

def test_wire_femshell_blade_dicts(tmp_path):
    run = make_run(tmp_path)
    assert wire_femshell(run) == 0
    text = (run / "system" / "fvOptions").read_text()
    b1 = block(text, "blade1")
    assert "surfaceFrame      bladeRoot;" in b1
    assert "surfaceRootOffset 3.97;" in b1
    assert "contract          femShell;" in b1
    assert 'coordinateFile    "coords-blade1.dat";' in b1
    assert "deformationFrom" not in b1
    for name in ("blade2", "blade3"):
        b = block(text, name)
        assert b.index("$blade1;") < b.index("#remove fsi;") < b.index("contract         femShell;")
        assert "deformationFrom  blade1;" in b
        assert "surface1" not in b and "coordinateFile" not in b


def test_wire_femshell_turbine_fsi_rotor(tmp_path):
    run = make_run(tmp_path)
    wire_femshell(run)
    coeffs = block((run / "system" / "fvOptions").read_text(),
                   "axialFlowTurbineALSourceCoeffs")
    rotor = block(coeffs, "fsiRotor")
    assert "thetaField Theta;" in rotor and "omegaField AngularVelocity;" in rotor


def test_wire_femshell_precice_dict(tmp_path):
    run = make_run(tmp_path)
    wire_femshell(run)
    d = (run / "system" / "preciceDict").read_text()
    assert re.search(r"(?m)^participant\s+Fluid;", d)
    pc = block(d, "Blade1")
    assert "mesh            Fluid-Mesh;" in pc and "locations       pointCloud;" in pc
    assert "solver_name surface1Forces;" in pc and "solver_name surface1Displacement;" in pc
    assert pc.index("writeData") < pc.index("Force") < pc.index("readData") < pc.index("Displacement")
    g = block(d, "RotorState")
    assert "mesh            GlobalFluidMesh;" in g and "locations       globalData;" in g
    assert g.count("solver_name Theta;") == 1 and g.count("solver_name AngularVelocity;") == 1
    assert "writeData" not in g and "readData" in g
    assert "Blade2" not in d


def test_wire_femshell_installs_config_and_meshes_file(tmp_path):
    run = make_run(tmp_path)
    wire_femshell(run)
    assert (run / "precice-config.xml").read_text() == (SMOKE / "precice-config-femshell.xml").read_text()
    assert (run / "solid-meshes.dat").read_text().splitlines()[1] == "Solid-Mesh coords-blade1.dat"
    assert "preCICE_Adapter" in (run / "system" / "controlDict").read_text()


def test_wire_femshell_requires_root_offset_and_blade_one(tmp_path):
    run = make_run(tmp_path)
    with pytest.raises(SystemExit, match="root-offset"):
        wire.main(["wire_case.py", "--run-dir", str(run), "--blades", "1",
                   "--contract", "femshell"])
    with pytest.raises(SystemExit, match="blade 1 only"):
        wire.main(["wire_case.py", "--run-dir", str(run), "--blades", "2",
                   "--contract", "femshell", "--root-offset", "3"])
    with pytest.raises(SystemExit, match="nearest-neighbor"):
        wire_femshell(run, "--mapping", "rbf-global-direct")


def test_wire_femshell_needs_turbine_block(tmp_path):
    run = make_run(tmp_path, "blade1\n{\n    x 1;\n}\n")
    with pytest.raises(SystemExit, match="axialFlowTurbineALSourceCoeffs"):
        wire_femshell(run)


def test_wire_legacy_has_no_femshell_entries(tmp_path):
    run = make_run(tmp_path)
    assert wire.main(["wire_case.py", "--run-dir", str(run), "--blades", "1",
                      "--keep-unwired"]) == 0
    text = (run / "system" / "fvOptions").read_text()
    assert "femShell" not in text and "fsiRotor" not in text and "bladeRoot" not in text
    assert "GlobalFluidMesh" not in (run / "system" / "preciceDict").read_text()
    assert (run / "precice-config.xml").read_text() == (SMOKE / "precice-config.xml").read_text()


# --- preCICE config ------------------------------------------------------------

def test_femshell_config_names_and_flow():
    xml = (SMOKE / "precice-config-femshell.xml").read_text()
    body = re.sub(r"<!--.*?-->", "", xml, flags=re.S)
    for name in ("Force", "Displacement"):
        assert f'<data:vector name="{name}" />' in body
    for name in ("AngularVelocity", "Theta"):
        assert f'<data:scalar name="{name}" />' in body
    for mesh in ("Fluid-Mesh", "Solid-Mesh", "GlobalFluidMesh", "GlobalSolidMesh"):
        assert f'<mesh name="{mesh}" dimensions="3">' in body
    fluid = re.search(r'<participant name="Fluid">(.*?)</participant>', body, re.S).group(1)
    solid = re.search(r'<participant name="Solid">(.*?)</participant>', body, re.S).group(1)
    assert '<write-data name="Force" mesh="Fluid-Mesh" />' in fluid
    assert '<read-data name="Displacement" mesh="Fluid-Mesh" />' in fluid
    assert re.search(r'direction="write"\s+from="Fluid-Mesh"\s+to="Solid-Mesh"\s+constraint="conservative"', fluid)
    assert re.search(r'direction="read"\s+from="Solid-Mesh"\s+to="Fluid-Mesh"\s+constraint="consistent"', fluid)
    assert fluid.count("mapping:nearest-neighbor") == 3
    for name in ("AngularVelocity", "Theta"):
        assert f'<read-data name="{name}" mesh="GlobalFluidMesh" />' in fluid
        assert f'<write-data name="{name}" mesh="GlobalSolidMesh" />' in solid
    assert '<write-data name="Displacement" mesh="Solid-Mesh" />' in solid
    assert '<read-data name="Force" mesh="Solid-Mesh" />' in solid
    assert "<coupling-scheme:parallel-implicit>" in body
    assert '<participants first="Fluid" second="Solid" />' in body
    for name in ("AngularVelocity", "Theta"):
        assert re.search(rf'<exchange data="{name}" mesh="GlobalSolidMesh" from="Solid" to="Fluid" initialize="true" />', body)
    assert '<exchange data="Force" mesh="Solid-Mesh" from="Fluid" to="Solid" />' in body
    assert '<exchange data="Displacement" mesh="Solid-Mesh" from="Solid" to="Fluid" />' in body


# --- check_coupling --contract femshell ----------------------------------------

N_PTS = 5
DT = 0.008
OMEGA = 0.8
SPAN_PTS = [(0.1 * i, 0.2 * i - 0.3, 2.0 + 1.5 * i) for i in range(N_PTS)]
F_W = [(1.0 + i, 0.5 - 0.1 * i, 2.0 + 0.3 * i) for i in range(N_PTS)]


def femshell_run(tmp_path, th_scale=1.0, drop_force=False, shift_coord=0.0,
                 bad_disp=0.0, force_th_offset=0.0):
    run = tmp_path / "fs"
    run.mkdir()
    (run / "coords-blade1.dat").write_text(
        "".join(f"{p[0]!r} {p[1]!r} {p[2]!r}\n" for p in SPAN_PTS))
    fluid, solid = [], ["# step mesh point Fx Fy Fz ux uy uz x y z th Fbx Fby Fbz ubx uby ubz"]
    for k in range(3):
        th = OMEGA * DT * (k + 1) * th_scale
        fluid.append(f"# t {DT * (k + 1)} n {N_PTS}")
        for i, p in enumerate(SPAN_PTS):
            f = F_W[i]
            fb = rot(f, -(th + force_th_offset))
            if drop_force and i == 2:
                fb = tuple(0.9 * c for c in fb)
            ub = tuple(1e-6 * c for c in fb)
            ud = rot(ub, th)
            ud = (ud[0] + bad_disp, ud[1], ud[2])
            x = (p[0] + shift_coord, p[1], p[2])
            vals = f + ud + x + (th,) + fb + ub
            solid.append(f"{k} Solid-Mesh {i} " + " ".join(repr(v) for v in vals))
            fluid.append(f"{i} {p[0]!r} {p[1]!r} {p[2]!r} {f[0]!r} {f[1]!r} {f[2]!r} "
                         f"{ud[0]!r} {ud[1]!r} {ud[2]!r}")
    (run / "fsi-trace-blade1.dat").write_text("\n".join(fluid) + "\n")
    (run / "solid-trace.dat").write_text("\n".join(solid) + "\n")
    return run


def run_fs(run, *extra):
    return check.main(["check_coupling.py", str(run), "--contract", "femshell",
                       "--disp-lag", "0", *extra])


def test_check_femshell_passes_on_consistent_traces(tmp_path, capsys):
    assert run_fs(femshell_run(tmp_path)) == 0
    out = capsys.readouterr().out
    assert "check: PASS" in out and "femshell" in out and "did not rotate" not in out


def test_check_femshell_detects_lost_body_force(tmp_path, capsys):
    # the solid receives the same inertial force (pointwise check passes) but its
    # body-frame force of one node is wrong: body sum/moment must fail
    assert run_fs(femshell_run(tmp_path, drop_force=True)) == 1
    assert "body-frame force sum differs" in capsys.readouterr().out


def test_check_femshell_detects_wrong_solid_rotation(tmp_path, capsys):
    # solid un-rotates with another angle than the one it publishes: totals differ
    assert run_fs(femshell_run(tmp_path, force_th_offset=0.05)) == 1
    assert "body-frame force sum differs" in capsys.readouterr().out


def test_check_femshell_detects_coordinate_mismatch(tmp_path, capsys):
    assert run_fs(femshell_run(tmp_path, shift_coord=1e-4)) == 1
    assert "solid mesh coordinates differ from the fluid coordinate file" in capsys.readouterr().out


def test_check_femshell_detects_displacement_not_rotated(tmp_path, capsys):
    assert run_fs(femshell_run(tmp_path, bad_disp=1e-9)) == 1
    assert "Displacement is not R_s(th) u_body" in capsys.readouterr().out


def test_check_femshell_solid_axis_option(tmp_path, capsys):
    # consistent traces under another axis pass only with that axis
    run = femshell_run(tmp_path)
    assert run_fs(run, "--solid-axis", "0,0,1") == 1


def test_check_legacy_default_unchanged_by_contract_option(tmp_path):
    sys.path.insert(0, str(Path(__file__).parent))
    import test_fsi_smoke_conservation as legacy
    run = tmp_path / "l"
    run.mkdir()
    legacy.matching_run(run)
    assert legacy.run_check(run, "--static") == 0
    assert check.main(["check_coupling.py", str(run), "--static", "--contract", "legacy"]) == 0


# --- the dummy and the fluid stand-in against preCICE --------------------------

GXX = Path(os.environ.get("GXX", "/scratch/app/gcc/14.2.0/bin/g++"))
VENV = Path(os.environ.get("VENV", "/scratch/leahk/eduardo.donestevez/venv"))
GCC_LIB = Path(os.environ.get("GCC_LIB", "/scratch/app/gcc/14.2.0/lib64"))


@pytest.fixture(scope="module")
def binaries(tmp_path_factory):
    if not (GXX.is_file() and (VENV / "include/precice/precice.hpp").is_file()):
        pytest.skip("preCICE headers or GCC 14 not available")
    out = tmp_path_factory.mktemp("femshell-bin")
    for src in ("solverdummy", "fluidstub"):
        r = subprocess.run(
            [str(GXX), "-std=c++17", "-O2", f"-I{VENV}/include", f"-L{VENV}/lib64",
             f"-L{GCC_LIB}", f"-Wl,-rpath,{GCC_LIB}", f"-Wl,-rpath,{VENV}/lib64",
             "-o", str(out / src), str(SMOKE / "dummy-solid" / f"{src}.cpp"), "-lprecice"],
            capture_output=True, text=True)
        if r.returncode != 0:
            pytest.skip(f"cannot build {src}: {r.stderr[-300:]}")
    return out


def run_pair(binaries, tmp_path, solid_args, windows=4):
    work = tmp_path / "pair"
    work.mkdir()
    cfg = (SMOKE / "precice-config-femshell.xml").read_text()
    cfg = cfg.replace('<max-time-windows value="50" />', f'<max-time-windows value="{windows}" />')
    # no acceleration: the relaxed Displacement the fluid reads is then the
    # solid's written one, so the point-wise fluid-vs-solid check is exact
    cfg = re.sub(r"<acceleration:aitken>.*?</acceleration:aitken>", "", cfg, flags=re.S)
    (work / "precice-config.xml").write_text(cfg)
    (work / "coords-blade1.dat").write_text(
        "".join(f"{p[0]!r} {p[1]!r} {p[2]!r}\n" for p in SPAN_PTS))
    (work / "solid-meshes.dat").write_text("Solid-Mesh coords-blade1.dat\n")
    env = dict(os.environ, LD_LIBRARY_PATH=f"{GCC_LIB}:{os.environ.get('LD_LIBRARY_PATH', '')}")
    fl = subprocess.Popen([str(binaries / "fluidstub"), "precice-config.xml",
                           "coords-blade1.dat", "fsi-trace-blade1.dat"],
                          cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    so = subprocess.Popen([str(binaries / "solverdummy"), "precice-config.xml", "Solid",
                           "solid-meshes.dat", "solid-trace.dat", "--contract", "femshell", *solid_args],
                          cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        so_out = so.communicate(timeout=120)[0]
        fl_out = fl.communicate(timeout=120)[0]
    except subprocess.TimeoutExpired:
        so.kill()
        fl.kill()
        raise
    assert so.returncode == 0, so_out[-1500:]
    assert fl.returncode == 0, fl_out[-1500:]
    return work, so_out, fl_out


def test_dummy_femshell_end_to_end(binaries, tmp_path, capsys):
    omega, theta0 = 0.8, 0.3
    work, so_out, fl_out = run_pair(
        binaries, tmp_path, ["--omega", str(omega), "--theta0", str(theta0)])
    # the fluid reads the solid-published scalars theta0 + omega * t_end (the
    # last read is the end of window 3 or 4: parallel-implicit data lag)
    m = re.search(r"theta ([-0-9.e+]+) omega ([-0-9.e+]+)", fl_out)
    assert float(m.group(1)) in [pytest.approx(theta0 + omega * k * DT, abs=1e-12) for k in (3, 4)]
    assert float(m.group(2)) == pytest.approx(omega)
    solid = check.read_femshell_solid_trace(work / "solid-trace.dat")["Solid-Mesh"]
    th_last = max(r[0]["th"] for r in solid.values())
    assert th_last == pytest.approx(theta0 + omega * 4 * DT, abs=1e-12)
    # math of the contract on every row: F_body = R^T F, u_body = k F_body,
    # Displacement = R u_body (k = 1e-6, no clamp for these forces)
    for rows in solid.values():
        for i, r in enumerate(rows):
            th = r["th"]
            if r["F"] == (0.0, 0.0, 0.0):  # parallel scheme: nothing received yet
                assert r["Fb"] == (0.0, 0.0, 0.0)
                continue
            assert r["F"] == pytest.approx(F_W[i], rel=1e-9)
            assert r["Fb"] == pytest.approx(rot(F_W[i], -th), rel=1e-9, abs=1e-12)
            assert r["ub"] == pytest.approx(tuple(1e-6 * c for c in r["Fb"]), rel=1e-9, abs=1e-15)
            assert r["u"] == pytest.approx(rot(r["ub"], th), rel=1e-9, abs=1e-15)
            assert r["x"] == pytest.approx(SPAN_PTS[i], abs=1e-12)
    # the fluid side saw a nonzero displacement and the checker accepts the run
    assert check.main(["check_coupling.py", str(work), "--contract", "femshell",
                       "--force-lag", "1", "--tol-force-sum", "1e-9",
                       "--tol-moment", "1e-9"]) == 0
    assert check.main(["check_coupling.py", str(work), "--contract", "femshell",
                       "--tol-force-sum", "1e-9"]) == 1  # lag 0: step 0 reads zero


def test_dummy_femshell_rigid_in_body_frame(binaries, tmp_path):
    work, _, _ = run_pair(binaries, tmp_path,
                          ["--omega", "0.5", "--rigid", "0.01,0,0,0,0,1,0,0,0,0"], windows=3)
    solid = check.read_femshell_solid_trace(work / "solid-trace.dat")["Solid-Mesh"]
    for rows in solid.values():
        for r in rows:
            assert r["ub"] == pytest.approx((0.01, 0.0, 0.0), abs=1e-12)
            assert r["u"] == pytest.approx(rot((0.01, 0.0, 0.0), r["th"]), abs=1e-12)


def test_dummy_legacy_mode_trace_format_unchanged():
    src = (SMOKE / "dummy-solid" / "solverdummy.cpp").read_text()
    assert 'trace << "# step mesh point Fx Fy Fz ux uy uz x y z";' in src
    assert "if (contract.femshell)" in src


def test_check_relaxed_displacement_skips_pointwise_equality(tmp_path, capsys):
    run = femshell_run(tmp_path)
    text = (run / "fsi-trace-blade1.dat").read_text()
    lines = text.splitlines()
    # relaxed read: the fluid sees half of the solid's displacement
    for n, ln in enumerate(lines):
        if not ln.startswith("#"):
            v = ln.split()
            lines[n] = " ".join(v[:7] + [repr(0.5 * float(c)) for c in v[7:10]])
    (run / "fsi-trace-blade1.dat").write_text("\n".join(lines) + "\n")
    assert run_fs(run) == 1
    assert "displacement does not match the fluid field" in capsys.readouterr().out
    assert run_fs(run, "--relaxed-displacement") == 0


# --- IEA smoke driver pass-through (fsi-surface-pressure-forces T7) ----------

PREPARE = SMOKE / "scripts" / "prepare_iea_case.sh"
SLURM = SMOKE / "scripts" / "slurm" / "iea-smoke.slurm"
THETA = SMOKE / "scripts" / "check_theta_follow.py"


def make_template(tmp_path):
    tpl = tmp_path / "tpl"
    (tpl / "system").mkdir(parents=True)
    (tpl / "system" / "fvOptions").write_text(FVOPTIONS)
    (tpl / "system" / "controlDict").write_text(
        'startFrom latestTime;\nstartTime 5;\ndeltaT 0.0187;\nendTime 1;\n'
        'libs\n(\n    "libturbinesFoam.so"\n);\n')
    (tpl / "system" / "decomposeParDict").write_text("numberOfSubdomains 4;\n")
    (tpl / "constant" / "polyMesh").mkdir(parents=True)
    (tpl / "constant" / "polyMesh" / "faces").write_text("0\n")
    (tpl / "0.org").mkdir()
    return tpl


def prepare(tmp_path, mode="uniform", **env):
    tpl = make_template(tmp_path)
    run = tmp_path / "run"
    e = {k: v for k, v in os.environ.items() if k not in ("CONTRACT", "ROOT_OFFSET")}
    e.update(env)
    p = subprocess.run(["sh", str(PREPARE), str(tpl), str(run), mode],
                       capture_output=True, text=True, env=e)
    return p, run


def test_prepare_iea_femshell_passes_contract_and_root_offset(tmp_path):
    p, run = prepare(tmp_path, CONTRACT="femshell", ROOT_OFFSET="3.97")
    assert p.returncode == 0, p.stderr
    text = (run / "system" / "fvOptions").read_text()
    assert "surfaceFrame      bladeRoot;" in text and "surfaceRootOffset 3.97;" in text
    assert "contract          femShell;" in block(text, "blade1")
    assert "deformationFrom  blade1;" in block(text, "blade2")
    assert "deformationFrom  blade1;" in block(text, "blade3")
    assert "fsiRotor" in text
    xml = (run / "precice-config.xml").read_text()
    assert "GlobalSolidMesh" in xml
    assert '<time-window-size value="0.0187" />' in xml
    assert "Solid-Mesh" in (run / "solid-meshes.dat").read_text()
    assert (run / "system" / "preciceDict").is_file()


def test_prepare_iea_default_contract_is_legacy_unchanged(tmp_path):
    p, run = prepare(tmp_path)
    assert p.returncode == 0, p.stderr
    text = (run / "system" / "fvOptions").read_text()
    assert "femShell" not in text and "fsiRotor" not in text and "bladeRoot" not in text
    xml = (run / "precice-config.xml").read_text()
    assert "GlobalSolidMesh" not in xml
    assert '<time-window-size value="0.0187" />' in xml
    assert "Blade1-Solid" in (run / "solid-meshes.dat").read_text()


def test_prepare_iea_femshell_requires_root_offset(tmp_path):
    p, run = prepare(tmp_path, CONTRACT="femshell")
    assert p.returncode == 2
    assert "prepare_iea_case.sh: CONTRACT=femshell needs ROOT_OFFSET" in p.stderr
    assert not run.exists()


def test_prepare_iea_rejects_unknown_contract(tmp_path):
    p, run = prepare(tmp_path, CONTRACT="bogus")
    assert p.returncode == 2
    assert "unknown CONTRACT 'bogus'" in p.stderr
    assert not run.exists()


def test_iea_smoke_slurm_femshell_arguments():
    text = SLURM.read_text()
    assert subprocess.run(["sh", "-n", str(SLURM)]).returncode == 0
    assert 'CONTRACT="${CONTRACT:-legacy}"' in text
    assert "--contract femshell --omega" in text and "--theta0" in text
    assert "--contract femshell --force-lag 1 --relaxed-displacement" in text
    assert "check_theta_follow.py" in text
    # the legacy branch keeps its rigid zero-motion dummy and its checks
    assert '--rigid 0,0,0,0,0,1,0,0,0,0' in text
    assert "--conservation --co-rotate" in text


def theta_run(tmp_path, offset_deg=0.0, scale=1.0, lag=0):
    run = tmp_path / "th"
    (run / "postProcessing" / "turbines" / "0").mkdir(parents=True)
    solid = ["# step mesh point Fx Fy Fz ux uy uz x y z th Fbx Fby Fbz ubx uby ubz"]
    rows = ["time,angle_deg,tsr,cp"]
    for k in range(5):
        th = OMEGA * DT * (k + 1)
        solid.append(f"{k} Solid-Mesh 0 " + " ".join(["0"] * 9) + f" {th!r} " + " ".join(["0"] * 6))
        kk = max(k - lag, 0)
        ang = math.degrees(OMEGA * DT * (kk + 1)) * scale + offset_deg
        rows.append(f"{DT * (k + 1)},{ang % 360.0!r},8.9,0.5")
    (run / "solid-trace.dat").write_text("\n".join(solid) + "\n")
    (run / "postProcessing" / "turbines" / "0" / "turbine.csv").write_text("\n".join(rows) + "\n")
    return run


def run_theta(run, *extra):
    return subprocess.run([sys.executable, "-I", str(THETA), str(run), *extra],
                          capture_output=True, text=True)


def test_theta_follow_passes_when_rotor_follows_solid_theta(tmp_path):
    p = run_theta(theta_run(tmp_path))
    assert p.returncode == 0, p.stdout + p.stderr
    assert "theta follow: PASS" in p.stdout


def test_theta_follow_fails_on_wrong_rate_and_reports_error(tmp_path):
    p = run_theta(theta_run(tmp_path, scale=1.5))
    assert p.returncode == 1
    assert "theta follow: FAIL" in p.stdout


def test_theta_follow_lag_option(tmp_path):
    run = theta_run(tmp_path, lag=1)
    assert run_theta(run).returncode == 1
    assert run_theta(run, "--lag", "1").returncode == 0


def test_theta_follow_offset_option(tmp_path):
    run = theta_run(tmp_path, offset_deg=120.0)
    assert run_theta(run).returncode == 1
    assert run_theta(run, "--offset-deg", "120").returncode == 0


def test_prepare_iea_default_coupling_is_the_contract_implicit_scheme(tmp_path):
    p, run = prepare(tmp_path, CONTRACT="femshell", ROOT_OFFSET="3.97")
    assert p.returncode == 0, p.stderr
    xml = (run / "precice-config.xml").read_text()
    assert "coupling-scheme:parallel-implicit" in xml
    assert "<acceleration:aitken>" in xml and "<max-iterations" in xml


def test_prepare_iea_explicit_coupling_drops_the_iteration_machinery(tmp_path):
    p, run = prepare(tmp_path, CONTRACT="femshell", ROOT_OFFSET="3.97", COUPLING="explicit")
    assert p.returncode == 0, p.stderr
    xml = (run / "precice-config.xml").read_text()
    assert "coupling-scheme:parallel-explicit" in xml
    assert "parallel-implicit" not in xml
    for gone in ("acceleration", "max-iterations", "relative-convergence-measure"):
        assert gone not in xml
    # exchanges, window size and the initial global data stay
    assert xml.count("<exchange ") == 4 and 'initialize="true"' in xml
    assert '<time-window-size value="0.0187" />' in xml
    assert xml.count("<coupling-scheme:") == 1 and xml.count("</coupling-scheme:") == 1


def test_prepare_iea_rejects_unknown_coupling(tmp_path):
    p, run = prepare(tmp_path, CONTRACT="femshell", ROOT_OFFSET="3.97", COUPLING="bogus")
    assert p.returncode == 2 and "unknown COUPLING 'bogus'" in p.stderr
    assert not run.exists()


def test_prepare_iea_explicit_coupling_is_femshell_only(tmp_path):
    p, run = prepare(tmp_path, COUPLING="explicit")
    assert p.returncode == 2 and "COUPLING=explicit is a CONTRACT=femshell variant" in p.stderr
    assert not run.exists()


def test_theta_follow_takes_the_last_iteration_of_each_time(tmp_path):
    run = theta_run(tmp_path)
    csvf = run / "postProcessing" / "turbines" / "0" / "turbine.csv"
    lines = csvf.read_text().splitlines()
    # implicit coupling writes one row per iteration: earlier iterations of a
    # time carry a not yet converged angle and must be ignored
    out = [lines[0]]
    for ln in lines[1:]:
        t, ang, rest = ln.split(",", 2)
        out.append(f"{t},{float(ang) - 0.3!r},{rest}")
        out.append(ln)
    csvf.write_text("\n".join(out) + "\n")
    p = run_theta(run)
    assert p.returncode == 0, p.stdout
    assert "5 steps compared" in p.stdout


def test_theta_follow_skip_option_ignores_the_first_rows(tmp_path):
    run = theta_run(tmp_path)
    csvf = run / "postProcessing" / "turbines" / "0" / "turbine.csv"
    lines = csvf.read_text().splitlines()
    t, _, rest = lines[1].split(",", 2)
    lines[1] = f"{t},0.0,{rest}"   # the first window reads the initial Theta
    csvf.write_text("\n".join(lines) + "\n")
    assert run_theta(run).returncode == 1
    p = run_theta(run, "--skip", "1")
    assert p.returncode == 0 and "4 steps compared" in p.stdout


def test_theta_follow_in_implicit_traces_uses_one_theta_per_window(tmp_path):
    run = theta_run(tmp_path)
    solid = (run / "solid-trace.dat").read_text().splitlines()
    # implicit coupling: the solid trace has one step per iteration, with the
    # same Theta throughout a window
    out = [solid[0]]
    n = 0
    for ln in solid[1:]:
        for _ in range(3):
            v = ln.split()
            v[0] = str(n)
            out.append(" ".join(v))
            n += 1
    (run / "solid-trace.dat").write_text("\n".join(out) + "\n")
    p = run_theta(run)
    assert p.returncode == 0, p.stdout
    assert "5 steps compared" in p.stdout


# --- plain (no-FSI) diagnostic preparer (T7 collapse diagnosis) --------------

NOFSI = SMOKE / "scripts" / "prepare_iea_nofsi.py"


def nofsi(tmp_path, *extra):
    tpl = make_template(tmp_path)
    (tpl / "constant" / "triSurface").mkdir()
    (tpl / "constant" / "transportProperties").write_text("x\n")
    stl = tmp_path / "b.stl"
    stl.write_text("solid b\nendsolid b\n")
    run = tmp_path / "plain"
    p = subprocess.run([sys.executable, "-I", str(NOFSI), str(tpl), str(run),
                        "--stl", str(stl), *extra], capture_output=True, text=True)
    return p, run


def test_nofsi_run_has_no_preCICE_and_keeps_the_azimuth_integration(tmp_path):
    p, run = nofsi(tmp_path, "--steps", "7")
    assert p.returncode == 0, p.stderr
    text = (run / "system" / "fvOptions").read_text()
    assert "fsi" not in text and "bladeRoot" not in text
    cd = (run / "system" / "controlDict").read_text()
    assert "preCICE" not in cd and "libpreciceAdapter" not in cd
    assert "startFrom startTime;" in cd and "startTime 0;" in cd and "endTime 0.1309;" in cd
    assert not (run / "precice-config.xml").exists()
    assert (run / "constant" / "triSurface" / "iea15mw_blade.stl").read_text().startswith("solid b")
    assert (run / "constant" / "polyMesh").is_symlink()


def test_nofsi_blade_root_frame_and_requirements(tmp_path):
    p, run = nofsi(tmp_path, "--frame", "bladeRoot", "--root-offset", "3.97")
    assert p.returncode == 0, p.stderr
    b1 = block((run / "system" / "fvOptions").read_text(), "blade1")
    assert "surfaceFrame      bladeRoot;" in b1 and "surfaceRootOffset 3.97;" in b1
    p2, run2 = nofsi(tmp_path / "x" if (tmp_path / "x").mkdir() is None else tmp_path, "--frame", "bladeRoot")
    assert p2.returncode != 0 and "needs --root-offset" in p2.stderr


# --- run_case.sh watchdog (a crashed fluid must not hang the job) ------------

RUN_CASE = SMOKE / "scripts" / "run_case.sh"


def watchdog_setup(tmp_path, fluid_body, solid_body):
    harness = tmp_path / "harness"
    (harness / "dummy-solid").mkdir(parents=True)
    dummy = harness / "dummy-solid" / "solverdummy"
    dummy.write_text("#!/bin/sh\n" + solid_body)
    dummy.chmod(0o755)
    bindir = tmp_path / "bin"
    bindir.mkdir()
    fluid = bindir / "pimpleFoam"
    fluid.write_text("#!/bin/sh\n" + fluid_body)
    fluid.chmod(0o755)
    case = tmp_path / "case"
    (case / "constant" / "polyMesh").mkdir(parents=True)
    (case / "constant" / "polyMesh" / "faces").write_text("0\n")
    (case / "0.org").mkdir()
    (case / "system").mkdir()
    (case / "system" / "controlDict").write_text("deltaT 0.1;\nendTime 1;\n")
    (case / "precice-config.xml").write_text('<max-time-windows value="50" />\n')
    env = dict(os.environ, HARNESS=str(harness), PATH=f"{bindir}:{os.environ['PATH']}",
               WATCHDOG_POLL="1", WATCHDOG_GRACE="3")
    return case, env


def test_run_case_watchdog_stops_a_hung_job_after_a_fluid_floating_point_crash(tmp_path):
    # the fluid prints the FOAM trap and then hangs, as mpirun did after a rank's SIGFPE
    case, env = watchdog_setup(
        tmp_path,
        "touch coords-blade1.dat\necho 'Foam::sigFpe::sigHandler(int)'\nsleep 600\n",
        "sleep 600\n")
    p = subprocess.run(["sh", str(RUN_CASE), str(case)], capture_output=True, text=True,
                       env=env, timeout=60)
    assert p.returncode == 5, p.stdout + p.stderr
    assert "run_case.sh: the fluid crashed (floating point exception" in p.stderr


def test_run_case_watchdog_stops_the_solid_when_the_fluid_exits(tmp_path):
    case, env = watchdog_setup(
        tmp_path, "touch coords-blade1.dat\nsleep 2\nexit 3\n", "sleep 600\n")
    p = subprocess.run(["sh", str(RUN_CASE), str(case)], capture_output=True, text=True,
                       env=env, timeout=60)
    assert p.returncode == 3, p.stdout + p.stderr
    assert "run_case.sh: fluid exit=3" in p.stdout


def test_run_case_normal_completion_keeps_the_fluid_exit_status(tmp_path):
    case, env = watchdog_setup(
        tmp_path, "touch coords-blade1.dat\nsleep 2\necho done\n", "sleep 1\n")
    p = subprocess.run(["sh", str(RUN_CASE), str(case)], capture_output=True, text=True,
                       env=env, timeout=60)
    assert p.returncode == 0, p.stdout + p.stderr


def test_nofsi_variant_replace_and_blade_entry_options(tmp_path):
    tpl = make_template(tmp_path)
    (tpl / "constant" / "triSurface").mkdir()
    (tpl / "system" / "fvOptions.ALM").write_text(
        FVOPTIONS.replace("tipSpeedRatio 8.9;", "velocitySampleRadius 3.3;\n        tipSpeedRatio 8.9;"))
    stl = tmp_path / "b.stl"
    stl.write_text("solid b\nendsolid b\n")
    run = tmp_path / "plain"
    p = subprocess.run(
        [sys.executable, "-I", str(NOFSI), str(tpl), str(run), "--stl", str(stl),
         "--variant", "ALM", "--replace", "velocitySampleRadius 3.3", "velocitySampleRadius 6.6",
         "--blade-entry", "kernel gaussian;"], capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    text = (run / "system" / "fvOptions").read_text()
    assert "velocitySampleRadius 6.6;" in text and "velocitySampleRadius 3.3" not in text
    assert "kernel gaussian;" in block(text, "blade1")
    # an unknown --replace pattern must not pass silently
    run2 = tmp_path / "plain2"
    p2 = subprocess.run(
        [sys.executable, "-I", str(NOFSI), str(tpl), str(run2), "--stl", str(stl),
         "--replace", "nothing here", "x"], capture_output=True, text=True)
    assert p2.returncode != 0 and "--replace pattern not found" in p2.stderr


def test_prepare_iea_kernel_and_mesh_factor_reach_blade1(tmp_path):
    p, run = prepare(tmp_path, CONTRACT="femshell", ROOT_OFFSET="3.97",
                     KERNEL="gaussian", MESHFACTOR="1.5")
    assert p.returncode == 0, p.stderr
    b1 = block((run / "system" / "fvOptions").read_text(), "blade1")
    assert "kernel            gaussian;" in b1 and "meshFactor        1.5;" in b1
    assert b1.index("surfaceRootOffset") < b1.index("kernel")


def test_prepare_iea_default_has_no_kernel_entry(tmp_path):
    p, run = prepare(tmp_path, CONTRACT="femshell", ROOT_OFFSET="3.97")
    assert p.returncode == 0, p.stderr
    text = (run / "system" / "fvOptions").read_text()
    assert "kernel " not in text and "meshFactor" not in text


def test_prepare_iea_kernel_is_femshell_only_and_validated(tmp_path):
    p, _ = prepare(tmp_path, KERNEL="gaussian")
    assert p.returncode == 2 and "KERNEL is a CONTRACT=femshell option" in p.stderr
    p, _ = prepare(tmp_path / "k", CONTRACT="femshell", ROOT_OFFSET="3.97", KERNEL="bogus") if (tmp_path / "k").mkdir() is None else (None, None)
    assert p.returncode == 2 and "unknown KERNEL 'bogus'" in p.stderr


def test_prepare_iea_blade_entries_reach_blade1(tmp_path):
    p, run = prepare(tmp_path, CONTRACT="femshell", ROOT_OFFSET="3.97",
                     BLADE_ENTRIES="writeNodePerf true;")
    assert p.returncode == 0, p.stderr
    b1 = block((run / "system" / "fvOptions").read_text(), "blade1")
    assert "writeNodePerf true;" in b1
    assert b1.index("surfaceRootOffset") < b1.index("writeNodePerf")
    p2, run2 = prepare(tmp_path / "plain", CONTRACT="femshell", ROOT_OFFSET="3.97")
    assert p2.returncode == 0, p2.stderr
    assert "writeNodePerf" not in (run2 / "system" / "fvOptions").read_text()


def test_run_case_waits_for_the_complete_reference_cloud(tmp_path):
    # the sampler's file shows up before it is complete; the solid must see all vertices
    case, env = watchdog_setup(
        tmp_path,
        "printf '# FSI reference vertices (3)\n0 0 0\n' > coords-blade1.dat\n"
        "sleep 3\nprintf '1 1 1\n2 2 2\n' >> coords-blade1.dat\nsleep 2\n",
        "grep -vc '^#' coords-blade1.dat > seen.txt\n")
    p = subprocess.run(["sh", str(RUN_CASE), str(case)], capture_output=True, text=True,
                       env=env, timeout=60)
    assert p.returncode == 0, p.stdout + p.stderr
    assert (case / "seen.txt").read_text().strip() == "3"
