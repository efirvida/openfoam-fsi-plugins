#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare a plain pimpleFoam IEA asm-mesh run (no preCICE, no FSI) from a template.

Diagnostic companion of prepare_iea_case.sh (fsi-surface-pressure-forces T7):
the same rendered template, the same flow, but no adapter, no fsi blocks and
the legacy azimuth integration, with a chosen blade surface file and frame, to
separate the surface geometry and the rotor rendering from the FSI path.

    prepare_iea_nofsi.py <template> <run-dir> --stl FILE
        [--frame canonical|bladeRoot] [--root-offset M] [--steps N]
        [--end-effects on|off] [--variant ASM-MESH|ASM|ALM]
        [--replace OLD NEW]... [--blade-entry TEXT]...

<template> is a rendered run (system/, constant/, 0.org). The new run copies
system/ (polar #includes anchored to the template), links every entry of the
template's constant/ except triSurface/, which gets FILE as
iea15mw_blade.stl, and sets startFrom startTime. --frame bladeRoot adds
'surfaceFrame bladeRoot; surfaceRootOffset M;' to blade1 (inherited by the
others). --steps caps endTime at N * deltaT.
"""
import argparse
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wire_case  # noqa: E402


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("template", type=Path)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--stl", type=Path, required=True)
    ap.add_argument("--frame", choices=("canonical", "bladeRoot"), default="canonical")
    ap.add_argument("--root-offset", type=float, default=None)
    ap.add_argument("--steps", type=int, default=10)
    ap.add_argument("--end-effects", choices=("on", "off"), default=None)
    ap.add_argument("--variant", choices=("ASM-MESH", "ASM", "ALM"), default=None,
                    help="start from system/fvOptions.<VARIANT> of the template "
                         "(default: system/fvOptions)")
    ap.add_argument("--replace", nargs=2, action="append", default=[], metavar=("OLD", "NEW"),
                    help="replace the first occurrence of OLD by NEW in fvOptions "
                         "(error if absent); repeatable")
    ap.add_argument("--blade-entry", action="append", default=[], metavar="TEXT",
                    help="extra entry inserted in blade1 (inherited by the other blades); repeatable")
    args = ap.parse_args(argv[1:])

    if args.frame == "bladeRoot" and args.root_offset is None:
        raise SystemExit("prepare_iea_nofsi: --frame bladeRoot needs --root-offset")
    if not args.stl.is_file():
        raise SystemExit(f"prepare_iea_nofsi: {args.stl} not found")
    if args.run_dir.exists():
        raise SystemExit(f"prepare_iea_nofsi: {args.run_dir} exists; refusing to overwrite")

    tpl = args.template.resolve()
    run = args.run_dir.resolve()
    constant = tpl / "constant"
    for need in (tpl / "system" / "fvOptions", tpl / "system" / "controlDict",
                 tpl / "system" / "decomposeParDict", tpl / "0.org", constant):
        if not need.exists():
            raise SystemExit(f"prepare_iea_nofsi: missing {need}")

    run.mkdir(parents=True)
    shutil.copytree(tpl / "system", run / "system")
    shutil.copytree(tpl / "0.org", run / "0.org")
    (run / "constant" / "triSurface").mkdir(parents=True)
    for entry in sorted(constant.iterdir()):
        if entry.name != "triSurface":
            (run / "constant" / entry.name).symlink_to(entry.resolve())
    shutil.copyfile(args.stl, run / "constant" / "triSurface" / "iea15mw_blade.stl")

    fvopts = run / "system" / "fvOptions"
    text = fvopts.read_text()
    if args.variant:
        text = (tpl / "system" / f"fvOptions.{args.variant}").read_text()
    text = text.replace('#include "../', f'#include "{tpl}/system/../')
    if args.frame == "bladeRoot":
        text = wire_case.insert_after_open(
            text, "blade1",
            "\n            surfaceFrame      bladeRoot;\n"
            f"            surfaceRootOffset {args.root_offset:g};\n")
    for old, new in args.replace:
        if old not in text:
            raise SystemExit(f"prepare_iea_nofsi: --replace pattern not found: {old!r}")
        text = text.replace(old, new, 1)
    for entry in args.blade_entry:
        text = wire_case.insert_after_open(text, "blade1", f"\n            {entry}\n")
    if args.end_effects == "off":
        block = wire_case.find_block(text, "endEffects")
        if block is None:
            raise SystemExit("prepare_iea_nofsi: no endEffects block")
        _, brace, end = block
        text = text[:brace] + text[brace:end].replace("active on;", "active off;", 1) + text[end:]
    fvopts.write_text(text)

    cd = run / "system" / "controlDict"
    ctext = cd.read_text()
    ctext = re.sub(r"(?m)^startFrom .*", "startFrom startTime;", ctext)
    ctext = re.sub(r"(?m)^startTime .*", "startTime 0;", ctext)
    m = re.search(r"(?m)^deltaT\s+([0-9.eE+-]+);", ctext)
    dt = float(m.group(1))
    ctext = re.sub(r"(?m)^endTime .*", f"endTime {args.steps * dt:.10g};", ctext)
    cd.write_text(ctext)
    print(f"prepare_iea_nofsi: {args.frame} run in {run} ({args.steps} steps of {dt})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
