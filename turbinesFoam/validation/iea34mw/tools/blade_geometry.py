#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Blade geometry table for the IEA 3.4-130-RWT turbinesFoam case.

Counterpart of ``validation/iea22mw/tools/blade_geometry.py`` (itself a counterpart
of the IEA-15 module): the AeroDyn parsers, the CSV reader and the ALM element-row
conversion are *reused* from the IEA-15 module (loaded by path, parametrised with
the 30-station count); only the turbine constants and the WindIO readers live here.

The AeroDyn15 blade table is the source of truth for chord, twist, span and
prebend; the output columns are those of the IEA-15 table:

    r_over_R, radius_m, span_m, chord_m, twist_deg, pitch_axis, chord_mount,
    pitch_deg, airfoil_id, crv_ac_m, swp_ac_m, crv_ang_deg, axial_distance_m,
    azimuth_deg, curve_angle_deg

Radius decision (see PROVENANCE.md, evidence-based):

    R = 64.90852112228899 m  = ElastoDyn ``TipRad`` = ``HubRad + blade span``

As for the IEA-22 (and unlike the IEA-15), R is the **along-blade** tip radius,
not the precone projection: ``HubRad = 2.0`` m plus the AeroDyn ``BlSpn`` of the
last node (62.90852112228899 m) is exactly the ElastoDyn ``TipRad``. The published
rotor diameter (windIO ``assembly.rotor_diameter`` = 129.82183952 m, nominal 130 m)
is 2 R to 2.4 mm in R; the ElastoDyn / AeroDyn value is used because the OpenFAST
references are built on it. The rotor-plane projection of the tip is
``64.9085*cos(3 deg) = 64.82 m`` (before the 2.5 m prebend) and is *not* what is
called R here. ``r_over_R = radius_m / R`` (tip exactly 1.0).

ALM conventions are identical to the IEA-15/22 packages (chord mount = section
aerodynamic centre, ``pitch = -(twist + collective)``, prebend
``axialDistance = -BlCrvAC``, sweep ``azimuth = asin(BlSwpAC/radius)``,
``curveAngle = BlCrvAng``).
"""

from __future__ import annotations

import argparse
import functools
import importlib.util
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_IEA15_TOOLS = ROOT.parent / "iea15mw" / "tools" / "blade_geometry.py"


def _load_iea15():
    """Load the IEA-15 geometry module under a private name (no sys.path edit)."""
    name = "_iea15mw_blade_geometry_shared"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, _IEA15_TOOLS)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


_base = _load_iea15()

GeometryError = _base.GeometryError
COLUMNS = _base.COLUMNS
_format = _base._format

#: Committed geometry table.
BLADE_CSV = ROOT / "data" / "iea34mw_blade.csv"

#: The read-only inputs are copied into the package (``data/source/``, sha256 in
#: PROVENANCE.md); the environment variables point at another checkout instead.
_SOURCE = ROOT / "data" / "source"

#: Authoritative AeroDyn15 blade table (override with ``IEA34MW_BLADE_FILE``).
DEFAULT_BLADE_FILE = Path(
    os.environ.get(
        "IEA34MW_BLADE_FILE",
        str(_SOURCE / "openfast" / "IEA-3.4-130-RWT_AeroDyn15_blade.dat"),
    )
)

#: WindIO yaml: airfoil aerodynamic centres, tower, drivetrain and the
#: chord/twist cross-check (override with ``IEA34MW_WINDIO``).
DEFAULT_WINDIO = Path(
    os.environ.get("IEA34MW_WINDIO", str(_SOURCE / "yaml" / "IEA-3.4-130-RWT.yaml"))
)

# --- Radius decision ----------------------------------------------------------
#: Number of AeroDyn blade stations / per-station polars.
N_STATIONS = 30
#: Hub diameter [m] (windIO ``hub.diameter``; ElastoDyn ``HubRad*2``).
HUB_DIAMETER = 4.0
#: Physical hub radius [m] (ElastoDyn ``HubRad``).
HUB_RADIUS = HUB_DIAMETER / 2.0
#: Rotor precone [deg] (windIO ``hub.cone_angle`` = 3; ElastoDyn ``PreCone`` = -3
#: in the OpenFAST sign convention).
PRECONE_DEG = 3.0
#: Shaft tilt [deg] (windIO ``drivetrain.uptilt`` = 4.9996; ElastoDyn ``ShftTilt``
#: = -4.9996).  Not applied to the rotor axis of the case (see README).
SHAFT_TILT_DEG = 4.999629720311564
#: Along-blade span [m] (AeroDyn ``BlSpn`` of the last node).
BLADE_SPAN = 62.90852112228899
#: Structural tip radius [m] = HubRad + blade span (ElastoDyn ``TipRad``).
TIP_RADIUS_STRUCTURAL = HUB_RADIUS + BLADE_SPAN
#: Rotor radius [m] = the along-blade tip radius (NOT the precone projection).
ROTOR_RADIUS_PUBLISHED = 64.90852112228899
#: Rotor diameter [m] used by the case (2 R). The windIO ``assembly.rotor_diameter``
#: is 129.82183952 m (nominal 130 m), 4.8 mm larger.
ROTOR_DIAMETER_PUBLISHED = 2.0 * ROTOR_RADIUS_PUBLISHED
#: windIO ``assembly.rotor_diameter`` [m], recorded for the audit only.
ROTOR_DIAMETER_WINDIO = 129.82183952
#: Hub height [m] (windIO ``assembly.hub_height``).
HUB_HEIGHT = 110.0


def read_blade_table(path: Path | str | None = None) -> list[dict[str, float]]:
    """Parse the 30-station AeroDyn15 blade table."""
    source = Path(path) if path is not None else DEFAULT_BLADE_FILE
    return _base.read_blade_table(source, n_stations=N_STATIONS)


def read_geometry(path: Path | str | None = None) -> list[dict[str, float]]:
    """Read the committed geometry CSV."""
    source = Path(path) if path is not None else BLADE_CSV
    return _base.read_geometry(source, n_stations=N_STATIONS)


@functools.lru_cache(maxsize=2)
def _parse_windio(source: str, mtime_ns: int) -> dict:
    """Parse the (large, ~10 s) WindIO yaml once per file version.

    The result is shared read-only; callers must not mutate it.
    """
    try:
        import yaml
    except ImportError as error:  # pragma: no cover - depends on environment
        raise GeometryError("PyYAML is required to read the WindIO yaml") from error
    return yaml.safe_load(Path(source).read_text(encoding="utf-8"))


def _load_windio(path: Path | str | None = None) -> dict:
    source = Path(path) if path is not None else DEFAULT_WINDIO
    if not source.exists():
        raise FileNotFoundError(f"WindIO yaml not found: {source}")
    return _parse_windio(str(source), source.stat().st_mtime_ns)


def _interp(grid: list[float], values: list[float], x: float) -> float:
    if x <= grid[0]:
        return values[0]
    if x >= grid[-1]:
        return values[-1]
    for i in range(len(grid) - 1):
        if grid[i] <= x <= grid[i + 1]:
            ratio = (x - grid[i]) / (grid[i + 1] - grid[i])
            return values[i] + ratio * (values[i + 1] - values[i])
    raise GeometryError(f"x={x} outside {grid[0]}..{grid[-1]}")


def aerodynamic_center_grid(
    windio: Path | str | None = None,
) -> tuple[list[float], list[float]]:
    """``(span_fraction, aerodynamic_center)`` knots from the WindIO yaml.

    Each ``outer_shape.airfoils[]`` entry pairs a span fraction with an airfoil
    name; the section aerodynamic centre is that airfoil's
    ``airfoils[].aerodynamic_center`` (0.25 for every FFA-W3 / FB section, 0.5
    for the circular root).
    """
    data = _load_windio(windio)
    centers = {a["name"]: float(a["aerodynamic_center"]) for a in data["airfoils"]}
    positions = data["components"]["blade"]["outer_shape"]["airfoils"]
    grid = [float(p["spanwise_position"]) for p in positions]
    values = [centers[p["name"]] for p in positions]
    if any(b < a for a, b in zip(grid, grid[1:])):
        raise GeometryError("WindIO airfoil spanwise_position is not increasing")
    return grid, values


def _asin_degrees(ratio: float) -> float:
    return math.degrees(math.asin(max(-1.0, min(1.0, ratio))))


def build_rows(
    blade: list[dict[str, float]] | None = None,
    collective_pitch_deg: float = 0.0,
    center_grid: tuple[list[float], list[float]] | None = None,
) -> list[dict[str, float]]:
    """Build the documented geometry rows for all 30 stations.

    ``pitch_deg = -(twist_deg + collective_pitch_deg)`` (ALM mount sign).
    ``pitch_axis`` is NaN: the WindIO yaml of the IEA-3.4 carries no structural
    pitch axis (``section_offset_y`` instead), and it is audit-only.
    """
    stations = blade if blade is not None else read_blade_table()
    grid, values = center_grid if center_grid is not None else aerodynamic_center_grid()
    rows: list[dict[str, float]] = []
    for station in stations:
        span_m = station["span"]
        radius_m = HUB_RADIUS + span_m
        rows.append(
            {
                "r_over_R": radius_m / ROTOR_RADIUS_PUBLISHED,
                "radius_m": radius_m,
                "span_m": span_m,
                "chord_m": station["chord"],
                "twist_deg": station["twist"],
                "pitch_axis": float("nan"),
                "chord_mount": _interp(grid, values, span_m / BLADE_SPAN),
                "pitch_deg": -(station["twist"] + collective_pitch_deg),
                "airfoil_id": station["af_id"],
                "crv_ac_m": station["crv_ac"],
                "swp_ac_m": station["swp_ac"],
                "crv_ang_deg": station["crv_ang"],
                "axial_distance_m": -station["crv_ac"],
                "azimuth_deg": _asin_degrees(station["swp_ac"] / radius_m),
                "curve_angle_deg": station["crv_ang"],
            }
        )
    return rows


def element_rows(
    path: Path | str | None = None,
    collective_pitch_deg: float = 0.0,
) -> list[list[float]]:
    """turbinesFoam blade rows ``(axialDistance radius azimuth chord chordMount
    pitch curveAngle)`` for the committed geometry (along-blade radius, to be
    used with ``coneAngle -4``: upwind precone about the downwind rotor axis).

    The rotor axis is the downwind axis (S7, clockwise seen from upwind), so the
    prebend is ``+BlCrvAC`` and the azimuth (sweep) and curveAngle rotations
    take the sign opposite to the legacy CSV columns (see the IEA-15
    ``blade_geometry.element_rows``)."""
    return [
        [
            -row["axial_distance_m"],
            row["radius_m"],
            -row["azimuth_deg"],
            row["chord_m"],
            row["chord_mount"],
            -(row["twist_deg"] + collective_pitch_deg),
            -row["curve_angle_deg"],
        ]
        for row in read_geometry(path)
    ]


def read_tower_table(path: Path | str | None = None) -> list[dict[str, float]]:
    """WindIO tower stations ``{z, diameter, cd}`` (z above sea level, m).

    ``components.tower.reference_axis.z`` and
    ``components.tower.outer_shape.outer_diameter`` share a 31-point grid; the
    tower starts at the transition piece (z = 15 m) and ends at the tower top
    (164.386 m). Duplicated stations (< 1 cm apart) are collapsed.
    """
    tower = _load_windio(path)["components"]["tower"]
    z_values = [float(v) for v in tower["reference_axis"]["z"]["values"]]
    d_values = [float(v) for v in tower["outer_shape"]["outer_diameter"]["values"]]
    if len(z_values) != len(d_values):
        raise GeometryError("tower z and diameter grids differ in length")
    cd = float(tower["outer_shape"]["cd"]["values"][0])
    stations: list[dict[str, float]] = []
    for z, diameter in zip(z_values, d_values):
        if stations and abs(z - stations[-1]["z"]) < 0.01:
            continue
        stations.append({"z": z, "diameter": diameter, "cd": cd})
    return stations


def read_tower_overhang(path: Path | str | None = None) -> float:
    """Hub-to-yaw-axis distance [m] (``drivetrain.outer_shape.overhang``)."""
    drivetrain = _load_windio(path)["components"]["drivetrain"]
    return float(drivetrain["outer_shape"]["overhang"])


def read_nacelle_drivetrain(path: Path | str | None = None) -> dict[str, float]:
    """Nacelle inputs in the IEA-15 reader's contract [m, rad].

    The IEA-3.4 WindIO generator block (DFIG) carries ``rad_ag`` (0.61 m air-gap
    radius) and ``length`` (2.0 m) but no ``h_m/h_yr``; they are returned as 0, so
    ``radius = rad_ag`` is a small generator body (the nacelle is optional and off
    in the validation runs). ``uptilt`` is converted from degrees to radians.
    """
    drivetrain = _load_windio(path)["components"]["drivetrain"]
    shape, generator = drivetrain["outer_shape"], drivetrain["generator"]
    return {
        "overhang": float(shape["overhang"]),
        "uptilt": math.radians(float(shape["uptilt"])),
        "generator_length": float(generator["length"]),
        "rad_ag": float(generator["rad_ag"]),
        "h_m": 0.0,
        "h_yr": 0.0,
    }


HEADER = [
    "# IEA 3.4-130-RWT blade geometry, 30 stations.",
    "# Source of truth: IEA-3.4-130-RWT_AeroDyn15_blade.dat (chord/twist/span/prebend/BlAFID).",
    "# Cross-checked against the WindIO yaml outer_shape chord/twist (see PROVENANCE.md).",
    "#",
    "# Radius decision: R = 64.90852112228899 m = ElastoDyn TipRad = HubRad + span.",
    "# Evidence: HubRad 2.0 + BlSpn(last node) 62.90852112228899 = TipRad exactly; the",
    "# windIO rotor_diameter (129.82184) is 2 R to 2.4 mm in R. UNLIKE the IEA-15, R is NOT",
    "# the precone-projected radius (64.9085*cos(3 deg) = 64.82 m).",
    "# Hub radius = 2.0 m (hub diameter 4.0 m, ElastoDyn HubRad).",
    "#",
    "# radius_m = HubRad + span_m (along-blade, tip 64.9085 m).",
    "# r_over_R = radius_m/R (tip exactly 1.0; no cos(precone) factor).",
    "# twist_deg = BlTwist (positive nose-up towards feather).",
    "# pitch_deg = -(twist_deg + collective_pitch_deg), collective = 0 (ALM mount).",
    "# chord_mount = section aerodynamic centre from the WindIO airfoils (0.25 airfoils,",
    "# 0.5 cylinder), interpolated across outer_shape.airfoils[].spanwise_position.",
    "# pitch_axis is NaN: no structural pitch axis in the IEA-3.4 WindIO yaml (audit only).",
    "# airfoil_id = BlAFID (1..30, per-node AeroDyn15 polar index).",
    "#",
    "# crv_ac_m = BlCrvAC (prebend, tip -2.5 m), swp_ac_m = BlSwpAC, crv_ang_deg = BlCrvAng.",
    "# axial_distance_m = -BlCrvAC (ALM prebend slot), azimuth_deg = asin(BlSwpAC/radius),",
    "# curve_angle_deg = BlCrvAng (ALM section-frame tilt). Same mapping as iea15mw.",
]


def render_csv(rows: list[dict[str, float]] | None = None) -> str:
    """Render the committed geometry CSV (comments start with '#')."""
    data = rows if rows is not None else build_rows()
    lines = list(HEADER)
    lines.append(",".join(COLUMNS))
    for row in data:
        lines.append(",".join(_format(row[key]) for key in COLUMNS))
    return "\n".join(lines) + "\n"


def windio_cross_check(
    rows: list[dict[str, float]], windio: Path | str | None = None
) -> tuple[float, float]:
    """Return ``(max |d chord| [m], max |d twist| [deg])`` against WindIO.

    The WindIO ``outer_shape`` chord/twist are interpolated at
    ``span_m / BLADE_SPAN``; WindIO twist may be in radians or degrees.
    """
    shape = _load_windio(windio)["components"]["blade"]["outer_shape"]
    chord = shape["chord"]
    twist = shape["twist"]
    scale = 180.0 / math.pi if max(abs(v) for v in twist["values"]) < 1.0 else 1.0
    max_chord = max_twist = 0.0
    for row in rows:
        eta = row["span_m"] / BLADE_SPAN
        max_chord = max(
            max_chord,
            abs(row["chord_m"] - _interp(chord["grid"], chord["values"], eta)),
        )
        max_twist = max(
            max_twist,
            abs(
                row["twist_deg"]
                - _interp(twist["grid"], twist["values"], eta) * scale
            ),
        )
    return max_chord, max_twist


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 if the committed geometry CSV is missing or stale",
    )
    parser.add_argument("--blade-file", type=Path, default=None)
    parser.add_argument("--windio", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        blade = read_blade_table(args.blade_file)
        rows = build_rows(blade, center_grid=aerodynamic_center_grid(args.windio))
        chord_diff, twist_diff = windio_cross_check(rows, args.windio)
    except (FileNotFoundError, GeometryError) as error:
        print(str(error), file=sys.stderr)
        return 1
    print(
        f"WindIO cross-check: max chord difference {chord_diff:.3e} m, "
        f"max twist difference {twist_diff:.3e} deg"
    )
    content = render_csv(rows)

    if args.check:
        if not BLADE_CSV.exists():
            print(f"missing geometry file: {BLADE_CSV}", file=sys.stderr)
            return 1
        if BLADE_CSV.read_text(encoding="utf-8") != content:
            print(f"stale geometry file: {BLADE_CSV}", file=sys.stderr)
            return 1
        print(f"geometry up to date: {BLADE_CSV}")
        return 0

    BLADE_CSV.parent.mkdir(parents=True, exist_ok=True)
    BLADE_CSV.write_text(content, encoding="utf-8")
    print(f"wrote {BLADE_CSV.relative_to(ROOT.parent.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
