# SPDX-License-Identifier: GPL-3.0-or-later
"""The rendered IEA-15/IEA-22 rotors turn the physical way (S7, L22-L23).

Real IEA rotors turn clockwise seen from upwind: right-handed about the
downwind axis, so with wind +y and vertical +z the top blade moves to +x (the
fem-shell convention, blade frame +x chord TE->LE, +z span). The tests go
through the public interface of the generators (the rendered ``fvOptions``) and
mirror ``axialFlowTurbineALSource.C`` (azimuthal = axis ^ vertical, element
point: axial offset, radius, chord-mount shift, cone about the tangential,
azimuth about the axis) to check every geometric quantity against the AeroDyn
blade frame (x downwind, y sweep + opposite to rotation, z span, precone -4
upwind).  No OpenFOAM needed.
"""

from __future__ import annotations

import importlib.util
import math
import re
import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
VALIDATION = TESTS_DIR.parent / "validation"


def _load(module_name: str, path: Path):
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _tools(case: str):
    tools = VALIDATION / case / "tools"
    geometry = _load(f"rot_{case}_blade_geometry", tools / "blade_geometry.py")
    generator = _load(f"rot_{case}_generate_case", tools / "generate_case.py")
    return geometry, generator


CASES = {"iea15mw": _tools("iea15mw"), "iea22mw": _tools("iea22mw")}


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b, strict=True))


def _scale(a, s):
    return tuple(x * s for x in a)


def _rot(v, axis, angle):
    """Rodrigues rotation (``actuatorLineElement::rotateVector``)."""
    c, s = math.cos(angle), math.sin(angle)
    k = axis
    return _add(
        _add(_scale(v, c), _scale(_cross(k, v), s)),
        _scale(k, _dot(k, v) * (1.0 - c)),
    )


def _vector(text: str, key: str):
    match = re.search(rf"^\s*{key}\s+\(([^)]*)\);", text, re.M)
    assert match, key
    return tuple(float(v) for v in match.group(1).split())


def _scalar(text: str, key: str) -> float:
    match = re.search(rf"^\s*{key}\s+([-0-9.eE+]+);", text, re.M)
    assert match, key
    return float(match.group(1))


def _rows(text: str, block: str):
    """Rows of the first ``elementData`` list after ``block``."""
    body = text[text.index(block) :]
    body = body[body.index("elementData") :]
    body = body[body.index("(") + 1 :]
    rows = []
    for line in body.splitlines()[1:]:
        match = re.match(r"\s*\(([-0-9.eE+ ]+)\)\s*$", line)
        if not match:
            break
        rows.append([float(v) for v in match.group(1).split()])
    return rows


class Rotor:
    """Rendered rotor, with the C++ geometry evaluated at azimuth 0."""

    def __init__(self, case: str, flow_axis: str, tmp_path: Path):
        self.geometry, generator = CASES[case]
        case_dir = tmp_path / f"{case}-{flow_axis}"
        assert generator.main(["--case-dir", str(case_dir), "--flow-axis", flow_axis]) == 0
        text = (case_dir / "system" / "fvOptions").read_text(encoding="utf-8")
        self.text = text
        self.axis = _vector(text, "axis")
        self.vertical = _vector(text, "verticalDirection")
        self.flow = _vector(text, "freeStreamVelocity")
        self.cone = math.radians(_scalar(text, "coneAngle"))
        self.sign = _scalar(text, "rotationDirection")
        self.omega = self.sign * _scalar(text, "tipSpeedRatio")
        self.origin = _vector(text, "origin")
        axis_mag = math.sqrt(_dot(self.axis, self.axis))
        self.axis = _scale(self.axis, 1.0 / axis_mag)
        az = _cross(self.axis, self.vertical)
        self.azimuthal = _scale(az, 1.0 / math.sqrt(_dot(az, az)))
        self.blade = _rows(text, "blade1")
        self.tower = _rows(text, "tower")

    @property
    def top_blade_direction(self):
        """Unit direction of motion of the blade pointing up (azimuth 0)."""
        return _scale(self.azimuthal, math.copysign(1.0, self.omega))

    def element(self, row):
        """(point, chord direction) of a blade-1 element, as the C++ builds."""
        axial, radius, azimuth, chord, mount = row[:5]
        point = _add(self.origin, _scale(self.axis, axial))
        point = _add(point, _scale(self.vertical, radius))
        point = _add(point, _scale(self.azimuthal, -(mount - 0.25) * chord))
        point = _rot(point, self.azimuthal, -self.cone)
        point = _rot(point, self.axis, math.radians(azimuth))
        return point, _rot(self.azimuthal, self.axis, math.radians(azimuth))

    def span(self, row):
        """Span direction of a blade-1 element at azimuth 0 (as the C++ builds)."""
        span = _cross(self.azimuthal, _scale(self.flow, 1.0 / math.sqrt(_dot(self.flow, self.flow))))
        span = _scale(span, 1.0 / math.sqrt(_dot(span, span)))
        span = _rot(span, self.azimuthal, -self.cone)
        span = _rot(span, self.azimuthal, math.radians(row[6]))
        return _rot(span, self.axis, math.radians(row[2]))

    def aerodyn_frame(self, x_ad, y_ad, z_ad):
        """AeroDyn blade-frame (x downwind, y opposite rotation, z span)
        vector expressed in the case frame."""
        downwind = _scale(self.flow, 1.0 / math.sqrt(_dot(self.flow, self.flow)))
        opposite = _scale(self.top_blade_direction, -1.0)
        return _add(
            _add(_scale(downwind, x_ad), _scale(opposite, y_ad)),
            _scale(self.vertical, z_ad),
        )


@pytest.fixture(scope="module", params=["iea15mw", "iea22mw"])
def rotor(request, tmp_path_factory):
    return Rotor(request.param, "y", tmp_path_factory.mktemp(request.param))


def test_top_blade_moves_plus_x_with_wind_plus_y(rotor):
    """Clockwise seen from upwind: wind +y, top blade velocity +x."""
    assert rotor.flow[1] > 0 and rotor.flow[0] == 0 and rotor.flow[2] == 0
    assert rotor.vertical == (0.0, 0.0, 1.0)
    direction = rotor.top_blade_direction
    assert direction == pytest.approx((1.0, 0.0, 0.0), abs=1e-12)


def test_rotation_is_right_handed_about_the_downwind_axis(rotor):
    """omega * axis = +downwind: angular velocity along the wind."""
    omega_vector = _scale(rotor.axis, rotor.omega)
    assert omega_vector[1] > 0
    assert omega_vector[0] == pytest.approx(0.0) and omega_vector[2] == pytest.approx(0.0)
    # velocity of the top blade = omega_vector x position
    velocity = _cross(omega_vector, (0.0, 0.0, 1.0))
    assert velocity[0] > 0


def test_power_sign_convention_is_not_flipped(rotor):
    """rotationDirection stays +1: omega positive about the rendered axis, so
    the torque about the axis and the power keep their (positive) sign."""
    assert rotor.sign == 1.0
    assert rotor.omega > 0


def test_leading_edge_moves_first(rotor):
    """Chord reference direction = direction of motion at every element, and
    the chord-mount shift (mount > 0.25) moves the pivot toward the TE, i.e.
    against the motion."""
    for row in rotor.blade:
        _, chord_direction = rotor.element(row)
        assert _dot(chord_direction, rotor.top_blade_direction) > 0.99
    rows = [r for r in rotor.blade if r[4] > 0.3]
    assert rows, "circular root stations expected"
    base = rotor.element([*rows[0][:4], 0.25, *rows[0][5:]])[0]
    shifted = rotor.element(rows[0])[0]
    assert _dot(_add(shifted, _scale(base, -1.0)), rotor.top_blade_direction) < 0


def test_element_locus_matches_aerodyn(rotor):
    """Each lifting station sits where AeroDyn puts it: prebend (BlCrvAC,
    + downwind), sweep (BlSwpAC, + opposite to rotation) and the precone (4 deg
    upwind), within 5 mm. Covers prebend, sweep, cone and tilt-free axis."""
    precone = math.radians(-4.0)
    hub = rotor.geometry.HUB_RADIUS
    source = rotor.geometry.read_geometry()
    assert len(source) == len(rotor.blade)
    checked = 0
    for row, station in zip(rotor.blade, source, strict=True):
        point, _ = rotor.element(row)
        crv, swp, span = station["crv_ac_m"], station["swp_ac_m"], station["span_m"]
        # AeroDyn: root + Ry(precone) (BlCrvAC, BlSwpAC, BlSpn), hub on the axis
        def ry(x, y, z):
            return (
                x * math.cos(precone) + z * math.sin(precone),
                y,
                -x * math.sin(precone) + z * math.cos(precone),
            )

        hx, hy, hz = ry(0.0, 0.0, hub)
        px, py, pz = ry(crv, swp, span)
        expected = rotor.aerodyn_frame(hx + px, hy + py, hz + pz)
        if station["chord_mount"] == pytest.approx(0.25, abs=1e-9):
            # The ALM places the sweep by an azimuth rotation at fixed radius
            # (azimuth = asin(BlSwpAC / r)), AeroDyn by a perpendicular offset:
            # they differ by swp^2 / 2r radially (IEA-22 root sweep ~1.4 m).
            tolerance = 5e-3 + 1.5 * swp**2 / (2.0 * row[1])
            assert math.dist(point, expected) < tolerance, (span, point, expected)
            checked += 1
    assert checked > 30


def test_sweep_is_opposite_to_rotation_and_prebend_upwind(rotor):
    source = rotor.geometry.read_geometry()
    index = max(
        (i for i, s in enumerate(source) if s["chord_mount"] == pytest.approx(0.25)),
        key=lambda i: abs(source[i]["swp_ac_m"]),
    )
    swp = source[index]["swp_ac_m"]
    point, _ = rotor.element(rotor.blade[index])
    # +BlSwpAC is opposite to the motion (+x), so x = -swp.
    assert point[0] == pytest.approx(-swp, abs=1e-2)
    # Tip: prebend (BlCrvAC < 0) and the precone both put it upwind (-y).
    crv_tip = rotor.geometry.read_geometry()[-1]["crv_ac_m"]
    tip, _ = rotor.element(rotor.blade[-1])
    assert crv_tip < 0
    assert tip[1] < crv_tip


def test_curve_angle_tilts_the_span_with_the_prebend_slope(rotor):
    """Span points outward (+z) and leans upwind by precone + BlCrvAng."""
    source = rotor.geometry.read_geometry()
    for row, station in zip(rotor.blade, source, strict=True):
        span = rotor.span(row)
        assert span[2] > 0.9
        expected = math.sin(math.radians(-4.0 + station["crv_ang_deg"]))
        assert span[1] == pytest.approx(expected, abs=1e-6)


def test_cone_tilts_the_blades_upwind(rotor):
    """A coned element (zero prebend, mid-span) is upwind of the rotor plane."""
    row = [0.0, 60.0, 0.0, 4.0, 0.25, 0.0, 0.0]
    point, _ = rotor.element(row)
    assert point[1] < -1.0
    assert point[2] == pytest.approx(60.0 * math.cos(math.radians(4.0)), abs=1e-6)


def test_tower_stands_downwind_of_the_rotor(rotor):
    for row in rotor.tower:
        axial = _scale(rotor.axis, row[0])
        assert axial[1] > 0  # downwind (+y)
        assert axial[1] == pytest.approx(rotor.geometry.read_tower_overhang(), abs=1e-6)


def test_x_flow_orientation_turns_the_same_way(tmp_path):
    """OpenFAST orientation (wind +x): clockwise from upwind moves the top
    blade to -y (right of an observer looking downwind)."""
    rotor = Rotor("iea15mw", "x", tmp_path)
    assert rotor.flow[0] > 0
    assert rotor.top_blade_direction == pytest.approx((0.0, -1.0, 0.0), abs=1e-12)
