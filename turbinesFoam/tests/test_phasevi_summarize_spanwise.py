# SPDX-License-Identifier: GPL-3.0-or-later
"""summarizeSpanwise.py: spanwise load-distribution matrix over comparison dirs
(phasevi-validation-extension T10). Checked through the CLI only."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
SCRIPT = TESTS_DIR.parent / "validation" / "phaseVI" / "scripts" / "summarizeSpanwise.py"
HEADER = ("model,r_over_R,c_ref_n,cn_exp,dcn_frac,c_ref_t,ct_exp,dct_frac,cm_exp_excluded,within_band,"
          "c_ref_n_plane,cth_exp,dcth_frac,c_ref_t_plane,ctq_exp,dctq_frac,within_band_plane")


def make_dir(root: Path, name: str, sequence: str, speed: float, dcn: list[float], pitch=None) -> Path:
    d = root / name
    d.mkdir()
    case = {"sequence": sequence, "speed_m_s": speed}
    if pitch is not None:
        case["pitch_deg"] = pitch
    (d / "metrics.json").write_text(json.dumps({"case": case}))
    rows = [HEADER]
    for r, e in zip(["0.30", "0.47", "0.63", "0.80", "0.95"], dcn):
        band = "yes" if abs(e) <= 0.10 else "no"
        rows.append(f"alm,{r},1,1,{e},0.1,0.1,0.05,0,{band},1,1,{e / 2},0.2,0.2,-0.02,{band}")
    (d / "spanwise_comparison.csv").write_text("\n".join(rows) + "\n")
    return d


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, check=False)


def test_matrix_rows_and_station_summary(tmp_path):
    a = make_dir(tmp_path, "a", "H", 7.0, [0.099, -0.025, -0.019, 0.004, 0.056])
    b = make_dir(tmp_path, "b", "J", 5.0, [-0.30, -0.12, -0.05, 0.02, 0.0], pitch=6)
    result = run(a, b)
    assert result.returncode == 0, result.stderr
    out = result.stdout
    assert "| H | 7 | - | +9.9 | -2.5 | -1.9 | +0.4 | +5.6 | 5/5 |" in out
    assert "| J | 5 | 6 | -30.0 | -12.0 | -5.0 | +2.0 | +0.0 | 3/5 |" in out
    # flapwise (thrust-direction) matrix uses dcth_frac
    assert "| J | 5 | 6 | -15.0 | -6.0 | -2.5 | +1.0 | +0.0 |" in out
    # per-station summary: mean |dcn| and within-band count over both runs
    assert "| 0.30 | 19.9 | 30.0 | 1/2 |" in out
    assert "total cn bands within +-10 %: 8/10" in out


def test_missing_spanwise_file_fails(tmp_path):
    d = tmp_path / "empty"
    d.mkdir()
    result = run(d)
    assert result.returncode == 2
    assert "spanwise_comparison.csv" in result.stderr
    assert result.stdout == ""
