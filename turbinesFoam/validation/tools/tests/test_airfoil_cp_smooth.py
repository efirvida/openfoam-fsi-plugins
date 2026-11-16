"""`airfoil_cp_table.py --smooth` (XFOIL MDES FILT) and its default-off PRESERVE check."""
import stat
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

TOOL = Path(__file__).resolve().parent.parent / "airfoil_cp_table.py"

RECORD = """#!{py}
import sys
open({log!r}, "w").write(sys.stdin.read())
"""


@pytest.fixture
def rec(tmp_path):
    log = tmp_path / "stdin.txt"
    p = tmp_path / "recxfoil"
    p.write_text(RECORD.format(py=sys.executable, log=str(log)))
    p.chmod(p.stat().st_mode | stat.S_IEXEC)
    xs = np.linspace(0, 1, 11)
    pts = [(x, 0.05 * np.sin(np.pi * x)) for x in xs][::-1] + [(x, -0.05 * np.sin(np.pi * x)) for x in xs][1:]
    dat = tmp_path / "f.dat"
    dat.write_text("F\n" + "\n".join(f"{x:.5f} {z:.5f}" for x, z in pts) + "\n")
    return str(p), str(dat), log, tmp_path


def script(rec, *extra):
    xf, dat, log, tmp = rec
    subprocess.run([sys.executable, str(TOOL), dat, "--xfoil", xf, "--alpha-start", "0", "--alpha-stop", "1",
                    "-o", str(tmp / "o.csv"), *extra], capture_output=True, text=True)
    return [l.strip() for l in log.read_text().splitlines()]


def test_smooth_inserts_mdes_filt_before_paneling(rec):
    s = script(rec, "--smooth")
    i = s.index("mdes")
    assert s[i:i + 4] == ["mdes", "filt", "exec", ""]
    assert i > s.index("load airfoil.dat") and i < s.index("pane")


def test_default_has_no_smoothing(rec):
    s = script(rec)
    assert "mdes" not in s and "filt" not in s
    assert s[:4] == ["plop", "g", "", "load airfoil.dat"]
