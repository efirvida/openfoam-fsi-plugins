# SPDX-License-Identifier: GPL-3.0-or-later
"""Contracts for scripts/compareMatrixPhysics.py (Phase VI matrix check #1).

Cases are synthetic and live under pytest's `tmp_path`; the mesh files are shared
by hardlink exactly as the renderer does.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
SCRIPT = TESTS_DIR.parent / "validation" / "phaseVI" / "scripts" / "compareMatrixPhysics.py"
LABEL = "chk-r20"
RADIUS = 5.029
TSR = {5: 7.55, 7: 5.407}
ROWS = [(0.5083, 0.218, -1.815), (1.0, 0.5, -3.0)]


def render(runs: Path, mesh: Path, model: str, seq: str, speed: int, pitch: float = 3.0) -> Path:
    tag = "" if seq == "H" else f"-seq{seq}"
    case = runs / f"{model}-U{speed}-coarse{tag}-{LABEL}"
    for d in ("system", "constant/polyMesh", "0", "0.org"):
        (case / d).mkdir(parents=True, exist_ok=True)
    tsr = TSR[speed]
    end_time = round(20 * 2 * math.pi * RADIUS / (tsr * speed), 6)
    (case / "system/controlDict").write_text(
        f"endTime {end_time};\ndeltaT 0.001;\nwriteControl runTime;\nwriteInterval {end_time / 40:.8g};\nfunctions\n{{\n}}\n")
    for name in ("fvSchemes", "fvSolution", "decomposeParDict"):
        (case / "system" / name).write_text(f"{name} dummy;\n")
    (case / "constant/transportProperties").write_text("nu 1.5e-05;\n")
    (case / "constant/turbulenceProperties").write_text("RASModel kOmegaSST;\n")
    (case / "0/U").write_text(f"internalField   uniform ({speed} 0 0);\nwall\n{{\n    value uniform (0 0 0);\n}}\n")
    (case / "0/k").write_text(f"internalField   uniform {3.75e-5 * speed ** 2:.10g};\n")
    (case / "0/omega").write_text(f"internalField   uniform {0.015879812 * speed:.10g};\n")
    for name in ("U", "k", "omega"):
        (case / "0.org" / name).write_text((case / "0" / name).read_text())
    rows = "".join(f"        ({0} {r:g} 0 {c:g} {t:g} {tw - (pitch - 3.0):g})\n" for r, c, t, tw in [(a, b, c, d) for a, b, d in ROWS for c in (0.5,)])
    lines = [
        "turbine {", f"    freeStreamVelocity ({speed} 0 0);", f"    tipSpeedRatio {tsr};",
        f"    rotorRadius {RADIUS};", "    tipCorrection { model DagSorensen; }",
        "    elementType actuatorLineElement;" if model == "alm" else "    elementType actuatorSurfaceElement;",
    ]
    if model != "alm":
        lines.append("    nChordwise 5;")
    if model == "asm-mesh":
        lines.append('    surfaceGeometry "constant/triSurface/phaseVI_blade.stl";')
    lines += ["    elementData", "    (", rows.rstrip("\n"), "    );", "}"]
    (case / "system/fvOptions").write_text("\n".join(lines) + "\n")
    for name in ("points", "faces", "owner", "neighbour", "boundary"):
        os.link(mesh / name, case / "constant/polyMesh" / name)
    run = {"model": model, "wind_speed_m_s": float(speed), "sequence": seq, "pitch_deg": pitch,
           "blade_dz": 0.05, "mesh": "coarse", "ranks": 84, "run_dir": str(case), "start_time_utc": str(speed),
           "git_commit": "abc", "config_sha256": "def", "n_chordwise": None}
    if model == "asm-mesh":
        run["staged_stl_sha256"] = "1234"
    (case / "run.json").write_text(json.dumps(run))
    return case


def build(tmp_path: Path, cells=(("S", 5), ("S", 7))) -> tuple[Path, Path]:
    mesh = tmp_path / "mesh"
    mesh.mkdir()
    for name in ("points", "faces", "owner", "neighbour", "boundary"):
        (mesh / name).write_text(f"{name}\n")
    runs = tmp_path / "runs"
    for seq, speed in cells:
        for model in ("alm", "asm", "asm-mesh"):
            render(runs, mesh, model, seq, speed)
    return runs, mesh


def run_script(runs: Path, out: Path | None = None) -> subprocess.CompletedProcess:
    cmd = [sys.executable, "-I", str(SCRIPT), str(runs), LABEL]
    if out:
        cmd += ["--out", str(out)]
    return subprocess.run(cmd, capture_output=True, text=True)


def test_identical_physics_is_same(tmp_path):
    runs, _ = build(tmp_path)
    out = tmp_path / "report.txt"
    res = run_script(runs, out)
    assert res.returncode == 0, res.stdout
    assert out.read_text() == res.stdout
    assert "S5     alm,asm,asm-mesh     SAME        SAME             SAME" in res.stdout
    assert "Cells: SAME 2, DIFF 0, INCOMPLETE 0" in res.stdout
    assert "Cross-cell check" in res.stdout and ": PASS" in res.stdout
    assert "RESULT: PASS" in res.stdout


def test_physics_key_difference_is_diff_and_exits_nonzero(tmp_path):
    runs, _ = build(tmp_path)
    cd = runs / f"asm-U7-coarse-seqS-{LABEL}/system/fvSolution"
    cd.write_text("fvSolution changed;\n")
    res = run_script(runs)
    assert res.returncode == 1
    assert "S7     alm,asm,asm-mesh     DIFF        SAME             DIFF" in res.stdout
    assert "S5     alm,asm,asm-mesh     SAME        SAME             SAME" in res.stdout
    assert "system/fvSolution: -fvSolution dummy;" in res.stdout
    assert "system/fvSolution: +fvSolution changed;" in res.stdout
    assert "RESULT: FAIL" in res.stdout


def test_polar_and_tsr_differences_are_reported(tmp_path):
    runs, _ = build(tmp_path)
    fv = runs / f"asm-mesh-U5-coarse-seqS-{LABEL}/system/fvOptions"
    fv.write_text(fv.read_text().replace("tipSpeedRatio 7.55", "tipSpeedRatio 7.0"))
    js = runs / f"alm-U5-coarse-seqS-{LABEL}/run.json"
    data = json.loads(js.read_text())
    data["blade_dz"] = 0.1
    js.write_text(json.dumps(data))
    res = run_script(runs)
    assert res.returncode == 1
    assert "system/fvOptions: -    tipSpeedRatio 7.55;" in res.stdout
    assert "run.json blade_dz: 0.1 != 0.05" in res.stdout


def test_mesh_identity_and_model_only_keys(tmp_path):
    runs, mesh = build(tmp_path)
    res = run_script(runs)
    assert res.returncode == 0
    for entry in ("asm system/fvOptions: nChordwise 5;",
                  "asm-mesh system/fvOptions: elementType actuatorSurfaceElement;",
                  'asm-mesh system/fvOptions: surfaceGeometry "constant/triSurface/phaseVI_blade.stl";',
                  "asm-mesh run.json: staged_stl_sha256='1234'"):
        assert entry in res.stdout
    # a different mesh (new inode, different bytes) is a DIFF
    pts = runs / f"asm-U5-coarse-seqS-{LABEL}/constant/polyMesh/points"
    pts.unlink()
    pts.write_text("other points\n")
    res = run_script(runs)
    assert res.returncode == 1
    assert "mesh points: differs" in res.stdout


def test_cross_cell_unexpected_difference_fails(tmp_path):
    runs, _ = build(tmp_path)
    for model in ("alm", "asm", "asm-mesh"):
        (runs / f"{model}-U7-coarse-seqS-{LABEL}/system/fvSchemes").write_text("fvSchemes other;\n")
    res = run_script(runs)
    assert res.returncode == 1
    assert "Cells: SAME 2, DIFF 0" in res.stdout
    assert "Cross-cell check" in res.stdout and "FAIL" in res.stdout
    assert "system/fvSchemes: non-speed value differs" in res.stdout


def test_wrong_revolution_count_and_pitch_shift_fail(tmp_path):
    runs, mesh = build(tmp_path, cells=(("S", 7),))
    render(runs, mesh, "alm", "J", 7, pitch=6.0)
    res = run_script(runs)
    # alm-only J7 cell compares as INCOMPLETE-free SAME; the pitch shift is consistent
    assert "Cross-cell check" in res.stdout and ": PASS" in res.stdout
    case = runs / f"alm-U7-coarse-seqJ-{LABEL}/system/controlDict"
    case.write_text(case.read_text().replace("endTime", "endTime 1; #"))
    res = run_script(runs)
    assert res.returncode == 1
    assert "revolutions, expected 20" in res.stdout


def test_missing_runs_dir_exits_2(tmp_path):
    res = subprocess.run([sys.executable, "-I", str(SCRIPT), str(tmp_path / "none"), LABEL], capture_output=True, text=True)
    assert res.returncode == 2
