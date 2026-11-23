# SPDX-License-Identifier: GPL-3.0-or-later
"""runExtensionAnalysis.sh: default, RUN_SUFFIX/WINDOW (20-revolution matrix) and MODEL routing.

The script runs from a scratch phaseVI layout with a recording ``python3`` stub
on PATH, so only the commands it renders are checked, never a real comparison.
"""

import os
import shutil
import stat
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "validation" / "phaseVI" / "scripts" / "runExtensionAnalysis.sh"
NT = "var-tip-pitch-dag-sorensen-total-neartip"

STUB = """#!/bin/sh
echo "$*" >> "$CALLS"
out=
while [ $# -gt 0 ]; do
    if [ "$1" = "--out" ]; then out=$2; fi
    shift
done
if [ -n "$out" ]; then mkdir -p "$out" && : > "$out/metrics.json"; fi
exit 0
"""


def layout(tmp: Path, model: str, suffix: str) -> dict:
    (tmp / "scripts").mkdir()
    shutil.copy(SCRIPT, tmp / "scripts" / SCRIPT.name)
    for u in (10, 13):
        (tmp / "runs" / f"{model}-U{u}-coarse-seqS-{NT}{suffix}").mkdir(parents=True)
        (tmp / "runs" / f"{model}-U{u}-coarse-seqS-var-v1.3").mkdir(parents=True)
    (tmp / "runs" / f"{model}-U5-coarse-{NT}-r20").mkdir(parents=True)
    bin_dir = tmp / "bin"
    bin_dir.mkdir()
    stub = bin_dir / "python3"
    stub.write_text(STUB)
    stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
    env = {k: v for k, v in os.environ.items() if k not in ("MODEL", "RUN_SUFFIX", "WINDOW")}
    env["PATH"] = f"{bin_dir}:{env['PATH']}"
    env["CALLS"] = str(tmp / "calls.txt")
    return env


def run(tmp: Path, env: dict, **extra) -> tuple[subprocess.CompletedProcess, list[str]]:
    proc = subprocess.run(["sh", f"scripts/{SCRIPT.name}"], cwd=tmp, env={**env, **extra},
                          capture_output=True, text=True)
    calls_file = tmp / "calls.txt"
    calls = calls_file.read_text().splitlines() if calls_file.is_file() else []
    return proc, calls


def status(tmp: Path, out: str) -> list[str]:
    return (tmp / out / "status.txt").read_text().splitlines()


def test_default_mode_keeps_12_revolution_commands(tmp_path):
    env = layout(tmp_path, "alm", "")
    proc, calls = run(tmp_path, env)
    assert proc.returncode == 0
    assert proc.stderr == ""
    lines = status(tmp_path, "runs/analysis-extension")
    assert lines and all(line.endswith(" exit=0") for line in lines)
    assert "g6-summarize exit=0" in lines
    assert "g2b-phasevi-H5r20 exit=0" in lines
    assert "g6-phasevi-S13-var-v1.3 exit=0" in lines
    g0 = next(c for c in calls if "--out runs/analysis-extension/phasevi-S5" in c)
    assert f"--alm-dir runs/alm-U5-coarse-seqS-{NT} " in g0
    assert "--revolutions 4 12" in g0
    assert any(c.startswith("scripts/summarizeVariants.py --baseline v1.3") for c in calls)


def test_run_suffix_and_window_select_the_20_revolution_matrix(tmp_path):
    env = layout(tmp_path, "alm", "-m20-r20")
    proc, calls = run(tmp_path, env, RUN_SUFFIX="-m20-r20", WINDOW="12 20")
    assert proc.returncode == 0
    assert proc.stderr == ""
    out = "runs/analysis-extension-m20-r20"
    lines = status(tmp_path, out)
    assert lines and all(line.endswith(" exit=0") for line in lines)
    assert f"g6-phasevi-S13-{NT} exit=0" in lines
    assert not any(line.startswith(("g6-summarize", "g2b-")) or "v1.3" in line for line in lines)
    assert not any("summarizeVariants.py" in c or "var-v1.3" in c for c in calls)
    g6 = next(c for c in calls if f"--out {out}/phasevi-S13-{NT}" in c)
    assert f"--alm-dir runs/alm-U13-coarse-seqS-{NT}-m20-r20 " in g6
    assert "--revolutions 12 20" in g6
    compares = [c for c in calls if "--revolutions" in c]
    assert compares and all("--revolutions 12 20" in c for c in compares)
    assert not (tmp_path / "runs" / "analysis-extension").exists()


def test_model_asm_with_suffix_writes_its_own_out(tmp_path):
    env = layout(tmp_path, "asm", "-m20-r20")
    proc, calls = run(tmp_path, env, MODEL="asm", RUN_SUFFIX="-m20-r20", WINDOW="12 20")
    assert proc.returncode == 0
    assert proc.stderr == ""
    g6 = next(c for c in calls if f"--out runs/analysis-extension-m20-r20-asm/phasevi-S13-{NT}" in c)
    assert f"--asm-dir runs/asm-U13-coarse-seqS-{NT}-m20-r20 " in g6


def test_unsupported_model_is_rejected_before_any_command(tmp_path):
    env = layout(tmp_path, "alm", "")
    proc, calls = run(tmp_path, env, MODEL="bem")
    assert proc.returncode == 2
    assert proc.stdout == ""
    assert proc.stderr == "ERROR: unsupported MODEL: bem (alm, asm, asm-mesh)\n"
    assert calls == []
    assert not (tmp_path / "runs" / "analysis-extension").exists()
