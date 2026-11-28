#!/usr/bin/env python3
"""Restart case of a decomposed Phase VI asm-mesh run with the blade-surface fsi export on.

fsi-surface-pressure-forces T5. Reads SRC (never written), writes DEST (must not
exist): system/ with blade1 carrying `fsi { ... }` and `writeNodePerf true`,
constant/ without the serial polyMesh, and per processor only the latest written
time plus constant/ (the parallel mesh). Relative #include paths in system/ are
rewritten as absolute paths against SRC/system (a missing target exits 2). No preCICE: the fsi dictionary alone
registers the vertex fields and exports the nodal forces to postProcessing/
bladeSurface/turbine.blade1.surface{,_nodes}.csv.

  --mode uniform   fsi { }                           area-uniform export (default)
  --mode pressure  fsi { forceDistribution pressure; cpTable <S809 table>; }

The restart runs `--steps` steps from the latest time (startFrom latestTime,
writeControl none: no field is written). Blade 2 inherits blade 1 and so gets
`#remove fsi;` and `writeNodePerf false;`. Reuses the fsi-smoke wire_case helpers.

Usage:
    python3 scripts/prepareT5ExportRestart.py SRC DEST --mode pressure --steps 6

Exit codes: 0 ok, 2 bad input (missing source/table, DEST exists, steps < 1).
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS.parents[1] / "fsi-smoke" / "scripts"))

import wire_case  # noqa: E402

DEFAULT_TABLE = SCRIPTS.parent / "data" / "airfoil-cp" / "S809_Re1M_cp.foam"


class BadInput(Exception):
    pass


def latest_time(processor: Path) -> str:
    times = []
    for entry in processor.iterdir():
        try:
            times.append((float(entry.name), entry.name))
        except ValueError:
            continue
    times = [t for t in times if t[0] > 0.0]
    if not times:
        raise BadInput(f"{processor}: no written time")
    return max(times)[1]


RELATIVE_INCLUDE = re.compile(r'(#include(?:IfPresent)?\s+")([^"/$<][^"]*)"')


def absolute_includes(text: str, base: Path) -> str:
    """Rewrite relative #include paths (resolved by OpenFOAM against the including
    file's directory) as absolute paths against BASE; $VAR and absolute paths stay."""
    def repl(m):
        target = (base / m.group(2)).resolve()
        if not target.is_file() and "IfPresent" not in m.group(1):
            raise BadInput(f"include target not found: {m.group(2)} (from {base})")
        return f'{m.group(1)}{target}"'
    return RELATIVE_INCLUDE.sub(repl, text)


def rewritten_system(src_system: Path) -> dict:
    """Text of every file of SRC/system with absolute includes (validated before any write)."""
    out = {}
    for f in sorted(src_system.iterdir()):
        if f.is_file():
            try:
                out[f.name] = absolute_includes(f.read_text(), src_system)
            except UnicodeDecodeError:
                continue
    return out


def set_entry(text: str, key: str, value: str) -> str:
    new, n = re.subn(rf"(?m)^{key}\s+[^;]*;", f"{key} {value};", text, count=1)
    if n != 1:
        raise BadInput(f"controlDict has no '{key}' entry")
    return new


def wire_fvoptions(text: str, mode: str, table: Path) -> str:
    extra = ""
    if mode == "pressure":
        extra = ("                forceDistribution pressure;\n"
                 f'                cpTable "{table.resolve()}";\n')
    text = wire_case.insert_after_open(
        text, "blade1", "\n                writeNodePerf true;" + wire_case.fsi_block(1, extra))
    for i in wire_case.blade_indices(text):
        if i > 1:
            text = wire_case.insert_after_inheritance(
                text, f"blade{i}", "\n                #remove fsi;\n                writeNodePerf false;\n")
    return text


def prepare(src: Path, dest: Path, mode: str, steps: int, table: Path) -> None:
    if not (src / "system" / "controlDict").is_file():
        raise BadInput(f"source case not found: {src}")
    processors = sorted(src.glob("processor[0-9]*"), key=lambda p: int(p.name[len("processor"):]))
    if not processors:
        raise BadInput(f"{src}: no processor directories (decomposed case expected)")
    if mode == "pressure" and not table.is_file():
        raise BadInput(f"cpTable not found: {table}")
    if steps < 1:
        raise BadInput("--steps must be >= 1")
    if dest.exists():
        raise BadInput(f"destination exists: {dest}")

    latest = latest_time(processors[0])
    system_text = rewritten_system(src / "system")
    dest.mkdir(parents=True)
    shutil.copytree(src / "system", dest / "system")
    for name, text in system_text.items():
        (dest / "system" / name).write_text(text)
    shutil.copytree(src / "constant", dest / "constant", ignore=shutil.ignore_patterns("polyMesh"))
    for proc in processors:
        out = dest / proc.name
        out.mkdir()
        shutil.copytree(proc / latest, out / latest)
        shutil.copytree(proc / "constant", out / "constant")

    fv = dest / "system" / "fvOptions"
    fv.write_text(wire_fvoptions(fv.read_text(), mode, table))

    cd = dest / "system" / "controlDict"
    text = cd.read_text()
    delta = float(re.search(r"(?m)^deltaT\s+([^;]+);", text).group(1))
    text = set_entry(text, "startFrom", "latestTime")
    text = set_entry(text, "endTime", f"{float(latest) + steps * delta:.8g}")
    text = set_entry(text, "writeControl", "none")
    cd.write_text(text)
    print(f"prepared {dest}: mode {mode}, {len(processors)} processors, "
          f"restart from {latest}, {steps} steps")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("src", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--mode", choices=("uniform", "pressure"), default="uniform")
    parser.add_argument("--steps", type=int, default=6)
    parser.add_argument("--cp-table", type=Path, default=DEFAULT_TABLE,
                        help="S809 .foam Cp table of the pressure mode")
    args = parser.parse_args(argv)
    try:
        prepare(args.src, args.dest, args.mode, args.steps, args.cp_table)
    except BadInput as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
