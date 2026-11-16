#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare the staged IEA 22 MW blade STL sections with the element rows.

Counterpart of ``validation/iea15mw/tools/check_stl_orientation.py`` (loaded by
path; its section extraction and LE -> TE-midpoint chord angle are reused). The
ASM-mesh sampler applies no element pitch, so the section chord angle baked into the
STL has to equal ``-pitch`` of the case's ``elementData`` rows, i.e. twist plus the
rated collective pitch (``generate_case.RATED_PITCH_DEG``, 4.127462 deg); chord and
pivot (``swp_ac_m``, ``crv_ac_m``) are compared as well (`chord_and_pivot`).

Usage:
    check_stl_orientation.py [--stl PATH] [--min-radius M] [--tolerance DEG]

Exit code 0 when max |difference| over the airfoil stations is below the tolerance.
"""

from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
PACKAGE = TOOLS_DIR.parent
_IEA15_CHECK = PACKAGE.parent / "iea15mw" / "tools" / "check_stl_orientation.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


blade_geometry = _load("_iea22mw_check_blade_geometry", TOOLS_DIR / "blade_geometry.py")
DEFAULT_STL = PACKAGE.parents[1] / "geometry" / "stl" / "iea22mw_blade.stl"
DEFAULT_METADATA = PACKAGE.parents[1] / "geometry" / "metadata" / "iea22mw_blade.json"
#: Rated collective pitch baked into the committed surface (``inputs.collective_pitch_deg``).
COLLECTIVE_PITCH_DEG = json.loads(DEFAULT_METADATA.read_text())["inputs"]["collective_pitch_deg"]
#: Radius [m] below which the section is the circular root / thick flatback (chord angle ill-defined).
AIRFOIL_RADIUS = 20.0
#: Measurement bias of the LE -> TE-midpoint chord on the cambered flatback sections [deg]:
#: the loft itself is within 0.26 deg (LE -> exact TE-gap midpoint, r = 32.7 m); the STL-side
#: measurement (aft 3 % average, farthest-pair LE) adds up to 0.14 deg (0.395 deg at r = 25.6 m).
TOLERANCE_DEG = 0.45


class _Geometry:
    """Rows with the rated collective pitch, in the signature the IEA-15 module calls."""

    BLADE_CSV = blade_geometry.BLADE_CSV

    @staticmethod
    def element_rows(path):
        return blade_geometry.element_rows(path, collective_pitch_deg=COLLECTIVE_PITCH_DEG)


_impl = _load("_iea22mw_check_impl", _IEA15_CHECK)
_impl.blade_geometry = _Geometry
_impl.DEFAULT_STL = DEFAULT_STL
_impl.AIRFOIL_RADIUS = AIRFOIL_RADIUS
_impl.TOLERANCE_DEG = TOLERANCE_DEG

sections = _impl.sections
chord_angle_deg = _impl.chord_angle_deg


def differences(stl: Path = DEFAULT_STL, min_radius: float = AIRFOIL_RADIUS):
    """(radius, STL chord angle, element chord angle) at the airfoil stations."""
    return _impl.differences(stl, min_radius)


def chord_and_pivot(stl: Path = DEFAULT_STL) -> list[dict[str, float]]:
    """Per station: measured chord length and pivot vs the element row.

    Chord = distance from the leading-edge point (minimum along the measured chord
    direction) to the trailing-edge midpoint (mean of the two aftmost points, the blunt-TE corners); pivot =
    the leading edge advanced by ``chord_mount * chord`` along that line; the expected
    pivot is ``(swp_ac_m, crv_ac_m)``.
    """
    measured = sections(stl)
    zs = sorted(measured)
    report = []
    for row, geometry in zip(
        blade_geometry.element_rows(blade_geometry.BLADE_CSV, collective_pitch_deg=COLLECTIVE_PITCH_DEG),
        blade_geometry.read_geometry(),
    ):
        radius = row[1]
        z = min(zs, key=lambda value: abs(value - radius))
        points = measured[z]
        angle = math.radians(chord_angle_deg(points))
        ux, uy = math.cos(angle), math.sin(angle)
        along = [p[0] * ux + p[1] * uy for p in points]
        leading = points[along.index(min(along))]
        aft = [points[i] for i in sorted(range(len(points)), key=lambda i: along[i])[-2:]]
        trailing = (sum(p[0] for p in aft) / len(aft), sum(p[1] for p in aft) / len(aft))
        chord = math.dist(leading, trailing)
        ux, uy = (trailing[0] - leading[0]) / chord, (trailing[1] - leading[1]) / chord
        pivot = (leading[0] + ux * row[4] * chord, leading[1] + uy * row[4] * chord)
        report.append(
            {
                "radius": radius,
                "chord": chord,
                "chord_expected": row[3],
                "pivot_error": math.dist(pivot, (geometry["swp_ac_m"], geometry["crv_ac_m"])),
            }
        )
    return report


def main(argv: list[str] | None = None) -> int:
    code = _impl.main(argv)
    stl = DEFAULT_STL
    if argv:
        for flag, value in zip(argv, argv[1:]):
            if flag == "--stl":
                stl = Path(value)
    report = chord_and_pivot(stl)
    worst_chord = max((r for r in report if r["radius"] >= AIRFOIL_RADIUS), key=lambda r: abs(r["chord"] - r["chord_expected"]))
    worst_pivot = max((r for r in report if r["radius"] >= AIRFOIL_RADIUS), key=lambda r: r["pivot_error"])
    print(
        f"max |STL chord - element chord| (r >= {AIRFOIL_RADIUS:g} m) = {abs(worst_chord['chord'] - worst_chord['chord_expected']):.4f} m "
        f"at r = {worst_chord['radius']:.2f} m"
    )
    print(f"max pivot error (r >= {AIRFOIL_RADIUS:g} m) = {worst_pivot['pivot_error']:.4f} m at r = {worst_pivot['radius']:.2f} m")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
