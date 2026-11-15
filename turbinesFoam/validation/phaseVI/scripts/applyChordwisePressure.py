#!/usr/bin/env python3
"""Switch on the ASM chordwise pressure shape in a rendered Phase VI run.

odd/tasks/asm-chordwise-pressure.md, T5 (S4). Adds, to the profile block of the
rendered `system/fvOptions` (`profileData { <profile> { ... } }`), the opt-in

    chordwisePressure
    {
        active on;
        table "system/<table file>";     // chordwiseCp dictionary (cpTableToFoam.py)
        alphaMax <deg>;                  // only with --alpha-max
        sampleShift on;                  // only with --sample-shift (T7, S5)
    }

and stages the table file into `<run>/system/`. actuatorSurfaceElement then
deposits the normal force over its strips with the tabulated Cp_lower - Cp_upper
shape at the element alpha (and Re) where the table is valid, and falls back to
the uniform split elsewhere (counted in the solver log and in
postProcessing/actuatorLineElementsChordwise). Without this block the ASM is
unchanged.

--sample-shift also moves the inflow sample points with the force centroid of the
strip fractions (actuatorSurfaceElement, opt-in; mid-chord sampling otherwise).

Refused (exit 2, nothing written): a case whose elements are not
actuatorSurfaceElement (ALM), an ASM-mesh case (the blade surface carries the
force there, no strips are deposited), a missing profile or table, and a case
that already has the block.

Usage (from turbinesFoam/validation/phaseVI; runPhaseVI.sh --chordwise-pressure on
calls it):
    python3 scripts/applyChordwisePressure.py --run-dir runs/<id> \\
        --table data/airfoil-cp/S809_Re1M_cp.foam [--profile S809] [--alpha-max 12] [--sample-shift]
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path


class BadInput(Exception):
    """Unusable case or input; exit code 2."""


def block_span(text: str, name: str, start: int = 0, end: int | None = None):
    """(open, close) indices of the `{ ... }` following the word `name` as a key."""
    end = len(text) if end is None else end
    match = re.compile(rf"^[ \t]*{re.escape(name)}\s*\{{", re.M).search(text, start, end)
    if match is None:
        return None
    open_ = match.end() - 1
    depth = 0
    for i in range(open_, end):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return open_, i
    raise BadInput("unbalanced braces in system/fvOptions")


def apply(run_dir: Path, table: Path, profile: str, alpha_max: float | None,
          sample_shift: bool = False) -> str:
    fv_path = run_dir / "system" / "fvOptions"
    if not fv_path.is_file():
        raise BadInput(f"{fv_path} not found")
    if not table.is_file():
        raise BadInput(f"chordwise pressure table not found: {table}")
    text = fv_path.read_text()
    if "elementType actuatorSurfaceElement" not in text:
        raise BadInput("the case has no actuatorSurfaceElement elements (ALM): "
                       "the chordwise pressure shape is an ASM option")
    if "surfaceGeometry" in text:
        raise BadInput("ASM-mesh case: the blade surface carries the force, "
                       "no strips are deposited")
    if "chordwisePressure" in text:
        raise BadInput("the case already has a chordwisePressure block")
    profiles = block_span(text, "profileData")
    if profiles is None:
        raise BadInput("no profileData block in system/fvOptions")
    span = block_span(text, profile, profiles[0], profiles[1])
    if span is None:
        raise BadInput(f"profile {profile} not found in the profileData block")

    inner_indent = re.search(r"\n([ \t]*)\S", text[span[0]:]).group(1)
    pad = inner_indent
    lines = [f"{pad}chordwisePressure", f"{pad}{{", f"{pad}    active on;",
             f'{pad}    table "system/{table.name}";']
    if alpha_max is not None:
        lines.append(f"{pad}    alphaMax {alpha_max:g};")
    if sample_shift:
        lines.append(f"{pad}    sampleShift on;")
    lines.append(f"{pad}}}")
    insert = "\n".join(lines) + "\n"
    close = span[1]
    line_start = text.rfind("\n", 0, close) + 1
    new_text = text[:line_start] + insert + text[line_start:]

    shutil.copyfile(table, run_dir / "system" / table.name)
    fv_path.write_text(new_text)
    return f"chordwisePressure on for profile {profile} (table system/{table.name})"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--table", type=Path, required=True, help="chordwiseCp .foam table")
    parser.add_argument("--profile", default="S809")
    parser.add_argument("--alpha-max", type=float, default=None,
                        help="narrow the table validity range (deg)")
    parser.add_argument("--sample-shift", action="store_true",
                        help="move the inflow sample points with the force centroid")
    args = parser.parse_args(argv)
    try:
        print(apply(args.run_dir, args.table, args.profile, args.alpha_max, args.sample_shift))
    except BadInput as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
