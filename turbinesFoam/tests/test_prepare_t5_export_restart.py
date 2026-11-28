# SPDX-License-Identifier: GPL-3.0-or-later
"""prepareT5ExportRestart.py: restart case of a decomposed asm-mesh run with the fsi export on.

fsi-surface-pressure-forces T5. Synthetic source case (no OpenFOAM needed).
"""
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = (Path(__file__).resolve().parents[1] / "validation" / "phaseVI" / "scripts"
          / "prepareT5ExportRestart.py")

FVOPTIONS = """\
turbine
{
    axialFlowTurbineALSourceCoeffs
    {
        blades
        {
            blade1
            {
                writePerf true;
                surfaceGeometry "constant/triSurface/phaseVI_blade.stl";
            }
            blade2
            {
                $blade1;
                writePerf false;
                azimuthalOffset 180;
            }
        }
    }
}
"""

CONTROL = """\
application pimpleFoam;
startFrom startTime;
startTime 0;
endTime 10.016316;
deltaT 0.001;
writeControl runTime;
writeInterval 0.41734651;
purgeWrite 1;
libs
(
    "libturbinesFoam.so"
);
"""


@pytest.fixture
def source(tmp_path):
    src = tmp_path / "src"
    (src / "system").mkdir(parents=True)
    (src / "system" / "fvOptions").write_text(FVOPTIONS)
    (src / "system" / "controlDict").write_text(CONTROL)
    (src / "constant" / "polyMesh").mkdir(parents=True)
    (src / "constant" / "polyMesh" / "points").write_text("big mesh\n")
    (src / "constant" / "triSurface").mkdir()
    (src / "constant" / "triSurface" / "phaseVI_blade.stl").write_text("solid\n")
    for p in range(2):
        for t in ("0", "9.5", "10.016"):
            d = src / f"processor{p}" / t
            d.mkdir(parents=True)
            (d / "U").write_text(f"U {p} {t}\n")
        (src / f"processor{p}" / "constant" / "polyMesh").mkdir(parents=True)
        (src / f"processor{p}" / "constant" / "polyMesh" / "points").write_text("pts\n")
    table = tmp_path / "S809_Re1M_cp.foam"
    table.write_text("table\n")
    return src, table


def run(src, dest, mode, table, steps="6"):
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(src), str(dest), "--mode", mode,
         "--steps", steps, "--cp-table", str(table)],
        capture_output=True, text=True)


def test_uniform_case(source, tmp_path):
    src, table = source
    dest = tmp_path / "u"
    res = run(src, dest, "uniform", table)
    assert res.returncode == 0, res.stderr
    text = (dest / "system" / "fvOptions").read_text()
    assert "writeNodePerf true;" in text
    assert "forceDistribution" not in text and "cpTable" not in text
    assert text.count("fsi\n") >= 1 and "coordinateFile" in text
    # blade2 inherits blade1: it must not keep the fsi block nor write nodes
    after = text[text.index("blade2"):]
    assert "#remove fsi;" in after and "writeNodePerf false;" in after
    assert after.index("$blade1;") < after.index("#remove fsi;")


def test_pressure_case_and_controldict(source, tmp_path):
    src, table = source
    dest = tmp_path / "p"
    assert run(src, dest, "pressure", table, steps="6").returncode == 0
    text = (dest / "system" / "fvOptions").read_text()
    assert "forceDistribution pressure;" in text
    assert f'cpTable "{table.resolve()}";' in text
    control = (dest / "system" / "controlDict").read_text()
    assert "startFrom latestTime;" in control
    assert "endTime 10.022;" in control
    assert "writeControl none;" in control
    assert "libturbinesFoam.so" in control


def test_copies_only_latest_time_and_processor_mesh(source, tmp_path):
    src, table = source
    dest = tmp_path / "u"
    assert run(src, dest, "uniform", table).returncode == 0
    for p in range(2):
        times = sorted(x.name for x in (dest / f"processor{p}").iterdir())
        assert times == ["10.016", "constant"]
        assert (dest / f"processor{p}" / "10.016" / "U").read_text() == f"U {p} 10.016\n"
    assert not (dest / "constant" / "polyMesh").exists()
    assert (dest / "constant" / "triSurface" / "phaseVI_blade.stl").is_file()


def test_source_is_untouched_and_dest_never_overwritten(source, tmp_path):
    src, table = source
    before = (src / "system" / "fvOptions").read_text()
    dest = tmp_path / "u"
    assert run(src, dest, "uniform", table).returncode == 0
    assert (src / "system" / "fvOptions").read_text() == before
    assert (src / "system" / "controlDict").read_text() == CONTROL
    again = run(src, dest, "uniform", table)
    assert again.returncode == 2 and "exists" in again.stderr


def test_bad_inputs_exit_2(source, tmp_path):
    src, table = source
    assert run(tmp_path / "nope", tmp_path / "a", "uniform", table).returncode == 2
    assert run(src, tmp_path / "b", "pressure", tmp_path / "missing.foam").returncode == 2
    assert run(src, tmp_path / "c", "uniform", table, steps="0").returncode == 2


def test_relative_includes_resolve_against_the_source_case(source, tmp_path):
    # job 11745000: a relative #include copied verbatim no longer resolves from DEST/system
    src, table = source
    polar = tmp_path / "data" / "polars" / "S809_total.dat"
    polar.parent.mkdir(parents=True)
    polar.write_text("(0 0.1 0.01)\n")
    fv = src / "system" / "fvOptions"
    fv.write_text(fv.read_text().replace(
        "writePerf true;",
        'writePerf true;\n                data (#include "../../data/polars/S809_total.dat");\n'
        '                #include "$FOAM_CASE/constant/abs.dat"\n'
        '                #include "/abs/path.dat"'))
    before = fv.read_text()
    dest = tmp_path / "deep" / "er" / "p"
    res = run(src, dest, "pressure", table)
    assert res.returncode == 0, res.stderr
    text = (dest / "system" / "fvOptions").read_text()
    assert f'data (#include "{polar.resolve()}");' in text
    assert '#include "$FOAM_CASE/constant/abs.dat"' in text
    assert '#include "/abs/path.dat"' in text
    assert fv.read_text() == before


def test_missing_relative_include_target_exits_2(source, tmp_path):
    src, table = source
    fv = src / "system" / "fvOptions"
    fv.write_text(fv.read_text().replace(
        "writePerf true;", 'writePerf true;\n                #include "../nowhere.dat"'))
    dest = tmp_path / "m"
    res = run(src, dest, "uniform", table)
    assert res.returncode == 2
    assert "include target not found" in res.stderr and "nowhere.dat" in res.stderr
    assert res.stdout == "" and not dest.exists()
