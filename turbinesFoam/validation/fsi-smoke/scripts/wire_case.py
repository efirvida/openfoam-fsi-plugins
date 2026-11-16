#!/usr/bin/env python3
"""Wire the ASM FSI layer into a rendered Phase VI ASM-MESH run directory.

The base case (rendered by phaseVI/scripts/runPhaseVI.sh -m asm-mesh) has no
FSI layer. This tool adds it, reproducibly, for the three smoke cases:

    --blades 1 [--static]     one blade, no rotation
    --blades 2 [--static]     two blades, no rotation
    --blades 2                two blades, rotor spinning

It modifies the run directory in place:

    system/fvOptions     add the 'fsi' block per blade (distinct field names)
    system/preciceDict   one pointCloud interface per blade
    system/controlDict   load the adapter, add the function object
    <case>/precice-config.xml   copied from the harness (mapping selectable)
    solid-meshes.dat     the dummy's mesh list (mesh name + coordinates file
                         [+ triangles file])

Non-matching solid: --solid-coords 'nodes-blade{i}.dat' makes the dummy use its
own node set (see tools/shell_nodes.py) instead of the fluid cloud, and
--mapping / --write-mapping choose the preCICE mapping (SUPPORTED_MAPPINGS).

Fem-shell contract (--contract femshell, opt-in; see README): blade 1 is the
one coupled blade (frame f, 'fsi { contract femShell; ... }'), the other blades
copy its deformation ('deformationFrom blade1'), the turbine gets 'fsiRotor'
(Theta / AngularVelocity registry fields) and the preCICE config / preciceDict
use the fem-shell names (Fluid-Mesh, GlobalFluidMesh).

The blade subdictionaries carry 'surface<i>Coords' etc.; the sampler writes
the reference cloud to 'coords-blade<i>.dat' at FSI init (coordinateFile), so
the dummy registers exactly the fluid point cloud.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[1]


# preCICE v3 (3.4.1, `precice-tools xml`): mapping method -> accepted
# constraints and whether the geometric mapping needs mesh connectivity.
# nearest-projection projects onto the triangles of the mesh that carries
# connectivity (the dummy's solid mesh, via the triangles file); without
# connectivity preCICE falls back to nearest-neighbor. conservative is the
# force constraint (read mapping Fluid -> Solid), consistent the displacement
# constraint (write mapping Solid -> Fluid).
_ALL_CONSTRAINTS = (
    "conservative",
    "consistent",
    "scaled-consistent-surface",
    "scaled-consistent-volume",
)
SUPPORTED_MAPPINGS = {
    "nearest-neighbor": {"constraints": _ALL_CONSTRAINTS,
                         "needs_connectivity": False},
    "nearest-projection": {"constraints": _ALL_CONSTRAINTS,
                           "needs_connectivity": True},
    "rbf-global-direct": {"constraints": _ALL_CONSTRAINTS,
                          "needs_connectivity": False},
    "rbf-pum-direct": {"constraints": _ALL_CONSTRAINTS,
                       "needs_connectivity": False},
}


def apply_mapping(config: str, read_mapping: str, write_mapping: str) -> str:
    """Select the mapping method of the read (force) and write (displacement)
    mappings of a harness preCICE config; constraints are left untouched."""
    for name in (read_mapping, write_mapping):
        if name not in SUPPORTED_MAPPINGS:
            raise SystemExit(
                f"wire_case: unsupported mapping '{name}' "
                f"(choose from {', '.join(SUPPORTED_MAPPINGS)})"
            )

    def repl(m: re.Match) -> str:
        body = m.group(0)
        d = re.search(r'direction="(read|write)"', body)
        if d is None:
            return body
        name = read_mapping if d.group(1) == "read" else write_mapping
        return re.sub(r"<mapping:[A-Za-z0-9-]+", f"<mapping:{name}", body, count=1)

    return re.sub(r"<mapping:[A-Za-z0-9-]+.*?/>", repl, config, flags=re.S)


def check_mapping_inputs(read_mapping: str, write_mapping: str,
                         solid_triangles: dict, blades: list[int] | None = None) -> None:
    """Refuse mappings that need connectivity when no triangles are supplied."""
    needs = [
        n for n in (read_mapping, write_mapping)
        if SUPPORTED_MAPPINGS[n]["needs_connectivity"]
    ]
    if not needs:
        return
    wanted = blades if blades is not None else [1]
    if not solid_triangles or any(i not in solid_triangles for i in wanted):
        raise SystemExit(
            f"wire_case: mapping '{needs[0]}' needs solid mesh connectivity; "
            "pass --solid-triangles (tools/shell_nodes.py --triangles), "
            "otherwise preCICE silently falls back to nearest-neighbor"
        )


def write_meshes_file(run: Path, blades: list[int],
                      solid_coords: dict | None = None,
                      solid_triangles: dict | None = None,
                      solid_mesh_name: str | None = None) -> None:
    """Write solid-meshes.dat; custom node sets are copied into the run dir."""
    solid_coords = solid_coords or {}
    solid_triangles = solid_triangles or {}
    with (run / "solid-meshes.dat").open("w") as fh:
        fh.write("# meshName coordinatesFile [trianglesFile]\n")
        for i in blades:
            coords = f"coords-blade{i}.dat"
            if i in solid_coords:
                coords = f"solid-coords-blade{i}.dat"
                shutil.copyfile(solid_coords[i], run / coords)
            line = f"{solid_mesh_name or f'Blade{i}-Solid'} {coords}"
            if i in solid_triangles:
                if i not in solid_coords:
                    raise SystemExit(
                        f"wire_case: blade {i}: triangles need --solid-coords"
                    )
                tri = f"solid-triangles-blade{i}.dat"
                shutil.copyfile(solid_triangles[i], run / tri)
                line += f" {tri}"
            fh.write(line + "\n")


def _per_blade(pattern: str | None, blades: list[int]) -> dict:
    if pattern is None:
        return {}
    out = {}
    for i in blades:
        p = Path(pattern.format(i=i))
        if not p.is_file():
            raise SystemExit(f"wire_case: {p} not found (pattern '{pattern}')")
        out[i] = p
    return out


def find_block(text: str, name: str) -> tuple[int, int, int] | None:
    """(headerStart, bracePos, end) of the '{ ... }' block named `name`.

    `headerStart` is the beginning of the header line, `bracePos` the opening
    brace and `end` the position just after the matching closing brace.
    """
    m = re.search(
        r"(?m)^[ \t]*" + re.escape(name) + r"\s*\{", text
    )
    if not m:
        return None

    brace = text.index("{", m.start())
    depth = 0
    for i in range(brace, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return (m.start(), brace, i + 1)
    return None


def insert_after_open(text: str, name: str, payload: str) -> str:
    """Insert `payload` right after the opening brace of the `name` block."""
    block = find_block(text, name)
    if block is None:
        raise SystemExit(f"wire_case: block '{name}' not found")
    _, brace, _ = block
    return text[: brace + 1] + payload + text[brace + 1 :]


def insert_after_inheritance(text: str, name: str, payload: str) -> str:
    """Insert `payload` after the '$otherDict;' entry inside the `name` block.

    A subdictionary that inherits with '$blade1;' must override the inherited
    entries AFTER the inclusion: OpenFOAM applies the inclusion in place, so an
    entry written before it would be overwritten by the inherited one.
    """
    block = find_block(text, name)
    if block is None:
        raise SystemExit(f"wire_case: block '{name}' not found")
    _, brace, end = block

    m = re.search(r"\$[A-Za-z0-9_]+;", text[brace:end])
    if not m:
        # no inheritance: fall back to right after the opening brace
        return text[: brace + 1] + payload + text[brace + 1 :]

    pos = brace + m.end()
    return text[:pos] + payload + text[pos:]


def remove_block(text: str, name: str) -> str:
    """Remove the whole `name` block, header line included."""
    block = find_block(text, name)
    if block is None:
        raise SystemExit(f"wire_case: block '{name}' not found")
    header_start, _, end = block
    return text[:header_start] + text[end:].lstrip("\n")


def pressure_entries(tables: Path) -> str:
    """fsi entries of the pressure-weighted export from a table directory.

    Every '<airfoil>_cp.foam' becomes a cpTables entry and
    'stations_airfoils.foam' the station map (absolute paths); airfoils of the
    map without a table fall back to the area-uniform share in the library.
    """
    tables = tables.resolve()
    stations = tables / "stations_airfoils.foam"
    if not stations.is_file():
        raise SystemExit(f"wire_case: {stations} not found (--pressure-tables)")
    lines = [
        "                forceDistribution pressure;\n",
        "                cpTables\n",
        "                {\n",
    ]
    for path in sorted(tables.glob("*_cp.foam")):
        name = path.name[: -len("_cp.foam")]
        lines.append(f'                    "{name}" "{path}";\n')
    lines.append("                }\n")
    lines.append(f'                cpStations "{stations}";\n')
    return "".join(lines)


def fsi_block(blade_index: int, extra: str = "") -> str:
    return (
        "\n            fsi\n"
        "            {\n"
        f"                coordinateField   surface{blade_index}Coords;\n"
        f"                forceField        surface{blade_index}Forces;\n"
        f"                displacementField surface{blade_index}Displacement;\n"
        f'                coordinateFile    "coords-blade{blade_index}.dat";\n'
        f'                debugFile         "fsi-trace-blade{blade_index}.dat";\n'
        + extra
        + "            }\n"
    )


def femshell_blade_entries(root_offset: float) -> str:
    """Blade-level entries of the fem-shell contract (blade 1, inherited)."""
    return (
        "\n            surfaceFrame      bladeRoot;\n"
        f"            surfaceRootOffset {root_offset:g};\n"
    )


def femshell_fsi_block(extra: str = "") -> str:
    """fsi block of the coupled blade 1 (fem-shell contract)."""
    return fsi_block(1, "                contract          femShell;\n" + extra)


FEMSHELL_COPY_FSI = (
    "\n            #remove fsi;\n"
    "            fsi\n"
    "            {\n"
    "                contract         femShell;\n"
    "                deformationFrom  blade1;\n"
    "            }\n"
)

FEMSHELL_ROTOR = (
    "\n        fsiRotor\n"
    "        {\n"
    "            thetaField Theta;\n"
    "            omegaField AngularVelocity;\n"
    "        }\n"
)


def blade_indices(text: str) -> list[int]:
    """Indices of the 'blade<i>' subdictionaries, ascending."""
    return sorted({int(m.group(1)) for m in
                   re.finditer(r"(?m)^[ \t]*blade([0-9]+)\s*\{", text)})


def femshell_interfaces() -> list[str]:
    """Fem-shell contract interfaces: blade 1 point cloud + global data."""
    return [
        """    Blade1
    {
        mesh            Fluid-Mesh;
        locations       pointCloud;
        coordinateField surface1Coords;

        writeData
        (
            Force
            {
                name        Force;
                solver_name surface1Forces;
            }
        );

        readData
        (
            Displacement
            {
                name        Displacement;
                solver_name surface1Displacement;
            }
        );
    };""",
        """    RotorState
    {
        mesh            GlobalFluidMesh;
        locations       globalData;

        readData
        (
            AngularVelocity
            {
                name        AngularVelocity;
                solver_name AngularVelocity;
                dimensions  [0 0 -1 0 0 0 0];
            }
            Theta
            {
                name        Theta;
                solver_name Theta;
                dimensions  [0 0 0 0 0 0 0];
            }
        );
    };""",
    ]


def write_precice_dict(run: Path, blades: list[int],
                       contract: str = "legacy") -> None:
    interfaces = []
    if contract == "femshell":
        interfaces = femshell_interfaces()
        blades = []
    for i in blades:
        interfaces.append(
            f"""    Blade{i}
    {{
        mesh            Blade{i}-Fluid;
        locations       pointCloud;
        coordinateField surface{i}Coords;

        writeData
        (
            Force
            {{
                name        Force;
                solver_name surface{i}Forces;
            }}
        );

        readData
        (
            Displacement
            {{
                name        Displacement;
                solver_name surface{i}Displacement;
            }}
        );
    }};"""
        )

    text = (
        '/*--------------------------------*- C++ -*----------------------------------*\\\n'
        "| =========                 |                                                 |\n"
        "| \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox           |\n"
        "|  \\\\    /   O peration     | Website:  www.openfoam.com                      |\n"
        "|   \\\\  /    A nd           | Version:  v2506                                 |\n"
        "|    \\\\/     M anipulation  |                                                 |\n"
        "\\*---------------------------------------------------------------------------*/\n"
        "FoamFile\n"
        "{\n"
        "    version     2.0;\n"
        "    format      ascii;\n"
        "    class       dictionary;\n"
        "    object      preciceDict;\n"
        "}\n"
        "// Generated by fsi-smoke/scripts/wire_case.py\n\n"
        'preciceConfig "precice-config.xml";\n'
        "participant        Fluid;\n"
        "modules            (generic);\n\n"
        "interfaces\n"
        "{\n"
        + "\n".join(interfaces)
        + "\n};\n"
    )

    (run / "system" / "preciceDict").write_text(text)


def patch_control_dict(run: Path) -> None:
    path = run / "system" / "controlDict"
    text = path.read_text()

    if "libpreciceAdapterFunctionObject.so" not in text:
        text = text.replace(
            'libs\n(\n    "libturbinesFoam.so"\n);',
            'libs\n(\n    "libturbinesFoam.so"\n'
            '    "libpreciceAdapterFunctionObject.so"\n);',
        )

    if "preCICE_Adapter" not in text:
        text += (
            "\nfunctions\n"
            "{\n"
            "    preCICE_Adapter\n"
            "    {\n"
            "        type preciceAdapterFunctionObject;\n"
            "    }\n"
            "}\n"
        )

    path.write_text(text)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--blades", type=int, choices=(1, 2), required=True)
    parser.add_argument("--static", action="store_true",
                        help="zero the tip-speed ratio (no rotation)")
    parser.add_argument("--config", type=Path, default=None,
                        help="preCICE config to install (default per blade count)")
    parser.add_argument("--solid-coords", default=None,
                        help="structural node file per blade, '{i}' = blade "
                             "index (default: the fluid cloud)")
    parser.add_argument("--solid-triangles", default=None,
                        help="structural triangle connectivity per blade "
                             "('{i}' pattern); required by nearest-projection")
    parser.add_argument("--mapping", default="nearest-neighbor",
                        choices=sorted(SUPPORTED_MAPPINGS),
                        help="mapping of the force (read, conservative) "
                             "direction (default nearest-neighbor)")
    parser.add_argument("--write-mapping", default=None,
                        choices=sorted(SUPPORTED_MAPPINGS),
                        help="mapping of the displacement (write, consistent) "
                             "direction (default: same as --mapping)")
    parser.add_argument("--keep-unwired", action="store_true",
                        help="keep the blades that are not coupled (with "
                             "--blades 1, blade2 is otherwise removed); they "
                             "drop the inherited fsi block")
    parser.add_argument("--contract", choices=("legacy", "femshell"),
                        default="legacy",
                        help="femshell: fem-shell preCICE contract (blade 1 "
                             "coupled in the blade frame f, other blades "
                             "copy its deformation, Theta drives the rotor); "
                             "default legacy: unchanged")
    parser.add_argument("--root-offset", type=float, default=None,
                        help="--contract femshell: surfaceRootOffset, the hub "
                             "radius [m] (required there)")
    parser.add_argument("--pressure-tables", type=Path, default=None,
                        help="directory of '<airfoil>_cp.foam' tables and "
                             "stations_airfoils.foam: forceDistribution "
                             "pressure with per-station tables")
    args = parser.parse_args(argv[1:])
    write_mapping = args.write_mapping or args.mapping

    run = args.run_dir.resolve()
    fvopts = run / "system" / "fvOptions"
    if not fvopts.is_file():
        raise SystemExit(f"wire_case: {fvopts} not found (render the base case)")

    femshell = args.contract == "femshell"
    if femshell:
        if args.blades != 1:
            raise SystemExit(
                "wire_case: --contract femshell couples blade 1 only "
                "(--blades 1); the other blades copy its deformation")
        if args.root_offset is None:
            raise SystemExit(
                "wire_case: --contract femshell needs --root-offset "
                "(surfaceRootOffset, the hub radius in m)")
        if (args.mapping != "nearest-neighbor"
                or (args.write_mapping or "nearest-neighbor") != "nearest-neighbor"
                or args.config is not None):
            raise SystemExit(
                "wire_case: --contract femshell uses the fem-shell "
                "nearest-neighbor config (no --mapping/--write-mapping/--config)")

    blades = list(range(1, args.blades + 1))

    solid_coords = _per_blade(args.solid_coords, blades)
    solid_triangles = _per_blade(args.solid_triangles, blades)
    check_mapping_inputs(args.mapping, write_mapping, solid_triangles, blades)

    extra = pressure_entries(args.pressure_tables) if args.pressure_tables else ""

    # ---- fvOptions ---------------------------------------------------------
    text = fvopts.read_text()

    if args.blades == 1 and not args.keep_unwired and not femshell:
        text = remove_block(text, "blade2")

    # blade2 inherits blade1 with '$blade1'; the fsi payload is inserted into
    # blade1, then blade2's explicit override is inserted first so the
    # inheritance does not copy blade1's field names
    if femshell:
        text = insert_after_open(
            text, "blade1",
            femshell_blade_entries(args.root_offset) + femshell_fsi_block(extra))
        if find_block(text, "axialFlowTurbineALSourceCoeffs") is None:
            raise SystemExit(
                "wire_case: block 'axialFlowTurbineALSourceCoeffs' not found "
                "(--contract femshell adds fsiRotor to the turbine)")
        text = insert_after_open(
            text, "axialFlowTurbineALSourceCoeffs", FEMSHELL_ROTOR)
        for i in blade_indices(text):
            if i > 1:
                text = insert_after_inheritance(
                    text, f"blade{i}", FEMSHELL_COPY_FSI)
    else:
        text = insert_after_open(text, "blade1", fsi_block(1, extra))
    if args.blades == 2:
        text = insert_after_inheritance(text, "blade2", fsi_block(2, extra))

    # every remaining uncoupled blade (blade3 of a three-bladed rotor, blade2
    # with --keep-unwired) would inherit blade1's fsi block and register a
    # second sampler with the same field names: drop it after the inclusion
    for i in ([] if femshell else blade_indices(text)):
        if i > args.blades:
            text = insert_after_inheritance(
                text, f"blade{i}", "\n            #remove fsi;\n")

    if args.static:
        text = re.sub(r"tipSpeedRatio\s+[0-9.eE+-]+", "tipSpeedRatio 0", text)

        # The Glauert end-effects model normalises the element velocity
        # (elementVel/mag(elementVel)), which is zero for a non-rotating rotor
        # and raises a floating-point exception. Disable it for the static
        # cases.
        block = find_block(text, "endEffects")
        if block is not None:
            _, brace, end = block
            seg = text[brace:end].replace("active on;", "active off;", 1)
            text = text[:brace] + seg + text[end:]

    fvopts.write_text(text)

    # ---- preciceDict, controlDict, config ---------------------------------
    write_precice_dict(run, blades, args.contract)
    patch_control_dict(run)

    config = args.config
    if config is None:
        config = HARNESS / ("precice-config-femshell.xml" if femshell
                            else "precice-config.xml" if args.blades == 1
                            else "precice-config-2blade.xml")
    if femshell:
        # fem-shell names/mappings are the contract: installed verbatim
        (run / "precice-config.xml").write_text(config.read_text())
    else:
        (run / "precice-config.xml").write_text(
            apply_mapping(config.read_text(), args.mapping, write_mapping)
        )

    # ---- dummy mesh list ---------------------------------------------------
    write_meshes_file(run, blades, solid_coords, solid_triangles,
                      "Solid-Mesh" if femshell else None)

    print(f"wire_case: wired {args.blades} blade(s)"
          f"{' (static)' if args.static else ''} into {run}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
