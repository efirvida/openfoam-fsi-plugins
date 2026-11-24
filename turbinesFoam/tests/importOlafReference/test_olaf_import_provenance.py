# SPDX-License-Identifier: GPL-3.0-or-later
"""Provenance note of the OLAF reference importer.

The ``olaf-fvw`` block of ``analysis/spanwise-references.csv`` once claimed a
"converged 15-revolution run" while it had been imported from a 4-revolution
run (``reference/olaf-rated``, Cp 0.5897 instead of 0.5312).  The note was a
fixed string, so nothing tied it to the file that was actually read.

These tests pin that the note is derived from the source directory (its name,
the ``TMax`` of its ``.fst`` input, the OLAF row of its ``rotor_summary.csv``),
that two different source runs give two different notes, and that a source
whose provenance cannot be read fails loudly instead of being labelled by
guesswork.  Sources are synthetic: a fresh clone has no ``reference/``.
"""

from __future__ import annotations

import csv
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[2]
SCRIPT = PACKAGE / "validation" / "iea15mw" / "scripts" / "import_olaf_reference.py"

SOURCE_HEADER = "node,r_over_R,Vrel,Alpha,Vindx,Vindy,Cn,Ct,Fn,Ft,TnInd,AxInd\n"
SUMMARY_HEADER = "case,V,rpm,pitch,window_s,thrust_N,torque_Nm,Cp,Ct,TSR\n"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


importer = _load("import_olaf_reference_provenance", SCRIPT)


def _run_dir(
    base: Path,
    name: str,
    tmax: float,
    window_s: float,
    rpm: float = 7.518,
    wind: float = 10.659,
    fst: bool = True,
    summary: bool = True,
) -> Path:
    """Write a synthetic OLAF run directory; return its spanwise CSV path."""
    run = base / "reference" / name
    run.mkdir(parents=True)
    (run / "spanwise_olaf.csv").write_text(
        SOURCE_HEADER + "AB1N001,0.5,10.0,4.0,0.1,0.2,0.8,0.05,1.0,1.0,0.0,0.0\n"
    )
    if fst:
        (run / "case.fst").write_text(
            "------- OpenFAST INPUT FILE -------\n"
            "synthetic\n"
            "---------------------- SIMULATION CONTROL --------------------------------------\n"
            "False                  Echo        - Echo input data to <RootName>.ech (flag)\n"
            "\"FATAL\"                AbortLevel  - Error level when simulation should abort\n"
            f"{tmax}                 TMax        - Total run time (s)\n"
            "0.005                  DT          - Recommended module time step (s)\n"
        )
    if summary:
        (run / "rotor_summary.csv").write_text(
            SUMMARY_HEADER
            + f"OLAF (free vortex wake),{wind},{rpm},0.0,{window_s},1.0,2.0,0.5,0.8,9.0\n"
            + "OpenFAST BEM (10.59 m/s / 7.56 rpm),10.59,7.56,0.0,39.904,1.0,2.0,0.48,0.8,9.2\n"
        )
    return run / "spanwise_olaf.csv"


def _notes(store: Path) -> set[str]:
    with store.open(encoding="utf-8", newline="") as stream:
        return {row["note"] for row in csv.DictReader(stream)}


def test_note_is_derived_from_the_source_run(tmp_path: Path) -> None:
    source = _run_dir(tmp_path, "olaf-15rev", tmax=120.0, window_s=23.943)
    store = tmp_path / "spanwise-references.csv"

    importer.refresh_reference(source, store)

    (note,) = _notes(store)  # one note, repeated on every row
    for fact in (
        "reference/olaf-15rev/spanwise_olaf.csv",
        "TMax 120 s",
        "15.04 revolutions",
        "last 23.943 s",
        "3.00 revolutions",
        "7.518 rpm",
        "10.659 m/s",
        "OpenFAST v5.0.0",
        "no Prandtl/Glauert tip loss",
        "IEA-15-240-RWT-Monopile",
        "AeroDyn",
    ):
        assert fact in note, fact
    # Nothing of the previous, false provenance survives.
    assert "olaf-rated" not in note
    assert "11605824" not in note
    assert "converged" not in note


def test_a_different_source_run_gives_a_different_note(tmp_path: Path) -> None:
    short = _run_dir(tmp_path, "olaf-rated", tmax=32.0, window_s=7.982)
    store = tmp_path / "spanwise-references.csv"

    importer.refresh_reference(short, store)

    (note,) = _notes(store)
    assert "reference/olaf-rated/spanwise_olaf.csv" in note
    assert "TMax 32 s" in note
    assert "4.01 revolutions" in note
    assert "last 7.982 s" in note
    assert "15-revolution" not in note
    assert "olaf-15rev" not in note


def test_missing_fst_fails_loudly_and_writes_nothing(tmp_path: Path) -> None:
    source = _run_dir(tmp_path, "olaf-15rev", 120.0, 23.943, fst=False)
    store = tmp_path / "spanwise-references.csv"

    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--source-csv", str(source), "--store", str(store)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == importer.EXIT_PROVENANCE_MISSING
    assert importer.EXIT_PROVENANCE_MISSING not in (
        importer.EXIT_SOURCE_MISSING,
        importer.EXIT_COLUMN_MISSING,
        importer.EXIT_STORE_HEADER,
    )
    assert ".fst" in result.stderr and "TMax" in result.stderr
    assert "Traceback" not in result.stderr
    assert not store.exists()


def test_missing_rotor_summary_fails_loudly_and_writes_nothing(tmp_path: Path) -> None:
    source = _run_dir(tmp_path, "olaf-15rev", 120.0, 23.943, summary=False)
    store = tmp_path / "spanwise-references.csv"

    with pytest.raises(importer.OlafImportError) as caught:
        importer.refresh_reference(source, store)

    assert caught.value.code == importer.EXIT_PROVENANCE_MISSING
    assert "rotor_summary.csv" in str(caught.value)
    assert not store.exists()


def test_rotor_summary_without_an_olaf_row_fails_loudly(tmp_path: Path) -> None:
    source = _run_dir(tmp_path, "olaf-15rev", 120.0, 23.943)
    (source.parent / "rotor_summary.csv").write_text(
        SUMMARY_HEADER + "WISDEM (published),10.659,7.518,0.0,,1.0,2.0,0.46,0.77,8.9\n"
    )

    with pytest.raises(importer.OlafImportError) as caught:
        importer.refresh_reference(source, tmp_path / "spanwise-references.csv")

    assert caught.value.code == importer.EXIT_PROVENANCE_MISSING
    assert "OLAF" in str(caught.value)


def test_dry_run_still_requires_readable_provenance(tmp_path: Path) -> None:
    source = _run_dir(tmp_path, "olaf-15rev", 120.0, 23.943, fst=False)

    with pytest.raises(importer.OlafImportError) as caught:
        importer.refresh_reference(source, tmp_path / "s.csv", dry_run=True)

    assert caught.value.code == importer.EXIT_PROVENANCE_MISSING


def test_default_source_is_the_converged_15_revolution_run() -> None:
    assert importer.DEFAULT_SOURCE_CSV.parent.name == "olaf-15rev"
    assert importer.DEFAULT_SOURCE_CSV.name == "spanwise_olaf.csv"
