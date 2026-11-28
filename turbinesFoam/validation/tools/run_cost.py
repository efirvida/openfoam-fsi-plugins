#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Solver cost of a finished run, read from its logs (validation report, X0).

A *reader* in the sense of ``README.md``: it reports what the logs say and divides by what the caller supplies, it never
computes a calibrated quantity (``cp``, ``P``, ``T`` ...) and never modifies a run.

OpenFOAM (``log.pimpleFoam``, ``log.decomposePar``):

* ``steps``        number of ``Time = t`` lines;  ``t_first`` / ``t_last`` the first and last of them;
* ``nprocs``       the ``nProcs :`` header line (1 for a serial log);
* ``execution_s``  / ``clock_s``  the last ``ExecutionTime`` / ``ClockTime``; the counters restart at zero when a run is
                   resumed, a decrease is taken as a restart and the segments are summed (``restarts``);
* ``cells``        the sum of the ``Number of cells =`` lines of ``log.decomposePar`` (one per processor), ``None`` when
                   the file or the lines are absent.

``cost(record, revs)`` adds ``clock_h``, ``core_h`` (clock time times ranks), ``core_h_per_rev`` and
``s_per_step_per_mcell`` (wall seconds per step per million cells, ``None`` without a cell count); ``revs`` is the number
of revolutions the log covers, supplied by the caller from its own rotor speed.

OpenFAST (``run.log``): ``read_openfast_log`` returns ``real_s``, ``cpu_s`` and ``simulated_s`` from the closing
``Total Real Time`` / ``Total CPU Time`` / ``Simulated Time`` lines, in seconds.

Command line::

    python3 run_cost.py CASE_DIR [CASE_DIR ...] --revs N [--json]

Exit codes: 0 done, 1 a case directory without a ``log.pimpleFoam``.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RE_EXECUTION = re.compile(rb"^ExecutionTime = ([0-9.eE+-]+) s +ClockTime = (\d+) s", re.M)
RE_TIME = re.compile(rb"^Time = ([0-9.eE+-]+)[ \t]*$", re.M)
RE_NPROCS = re.compile(rb"^nProcs\s*:\s*(\d+)", re.M)
RE_CELLS = re.compile(rb"^\s*Number of cells = (\d+)", re.M)
RE_OPENFAST = {key: re.compile(rb"^\s*" + label + rb":\s+([0-9.eE+-]+)\s+(seconds|minutes|hours|days)", re.M)
               for key, label in (("real_s", b"Total Real Time"), ("cpu_s", b"Total CPU Time"),
                                  ("simulated_s", b"Simulated Time"))}
UNIT_S = {b"seconds": 1.0, b"minutes": 60.0, b"hours": 3600.0, b"days": 86400.0}


def read_pimple_log(path: Path):
    """Steps, time span, ranks and execution / clock time of a ``log.pimpleFoam`` (``None`` when unreadable)."""
    path = Path(path)
    if not path.is_file():
        return None
    data = path.read_bytes()
    times = RE_TIME.findall(data)
    executions = RE_EXECUTION.findall(data)
    if not times or not executions:
        return None
    nprocs = RE_NPROCS.search(data)
    execution_base = clock_base = 0.0
    previous_execution = previous_clock = 0.0
    restarts = 0
    for execution, clock in executions:
        execution, clock = float(execution), float(clock)
        if execution < previous_execution:
            restarts += 1
            execution_base += previous_execution
            clock_base += previous_clock
        previous_execution, previous_clock = execution, clock
    return {"steps": len(times), "t_first": float(times[0]), "t_last": float(times[-1]),
            "nprocs": int(nprocs.group(1)) if nprocs else 1,
            "execution_s": execution_base + previous_execution, "clock_s": int(round(clock_base + previous_clock)),
            "restarts": restarts}


def read_decompose_cells(path: Path):
    """Total cell count of a ``log.decomposePar`` (sum over the processors), ``None`` when not stated."""
    path = Path(path)
    if not path.is_file():
        return None
    counts = RE_CELLS.findall(path.read_bytes())
    return sum(int(n) for n in counts) if counts else None


def read_openfast_log(path: Path):
    """``real_s``, ``cpu_s`` and ``simulated_s`` of a finished OpenFAST ``run.log`` (``None`` when absent)."""
    path = Path(path)
    if not path.is_file():
        return None
    data = path.read_bytes()
    out = {}
    for key, pattern in RE_OPENFAST.items():
        found = pattern.search(data)
        if not found:
            return None
        out[key] = float(found.group(1)) * UNIT_S[found.group(2)]
    return out


def run_record(case_dir: Path, log="log.pimpleFoam", decompose="log.decomposePar"):
    """The record of a case directory (``None`` when it has no readable solver log)."""
    case_dir = Path(case_dir)
    record = read_pimple_log(case_dir / log)
    if record is None:
        return None
    record["cells"] = read_decompose_cells(case_dir / decompose)
    return record


def cost(record, revs: float):
    """The record with the cost figures for ``revs`` revolutions."""
    out = dict(record)
    clock_h = record["clock_s"] / 3600.0
    out["clock_h"] = clock_h
    out["core_h"] = clock_h * record["nprocs"]
    out["revs"] = revs
    out["core_h_per_rev"] = out["core_h"] / revs if revs else None
    cells = record.get("cells")
    out["s_per_step_per_mcell"] = (record["clock_s"] / record["steps"] / (cells / 1.0e6)
                                   if cells and record["steps"] else None)
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("cases", nargs="+", type=Path, help="case directories holding log.pimpleFoam")
    parser.add_argument("--revs", type=float, required=True, help="revolutions covered by each log")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args(argv)
    rows, status = [], 0
    for case in args.cases:
        record = run_record(case)
        if record is None:
            print(f"error: {case}: no readable log.pimpleFoam", file=sys.stderr)
            status = 1
            continue
        rows.append({"case": str(case), **cost(record, args.revs)})
    if args.json:
        print(json.dumps(rows, indent=1, sort_keys=True))
    else:
        for row in rows:
            per_mcell = row["s_per_step_per_mcell"]
            print(f"{row['case']}: {row['steps']} steps, {row['nprocs']} ranks, {row['clock_h']:.2f} h wall, "
                  f"{row['core_h_per_rev']:.1f} core-h/rev, "
                  f"{'n/a' if per_mcell is None else format(per_mcell, '.2f')} s/step/Mcell")
    return status


if __name__ == "__main__":
    sys.exit(main())
