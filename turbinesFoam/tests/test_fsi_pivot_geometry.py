# SPDX-License-Identifier: GPL-3.0-or-later
"""fsi_pivot_geometry.py: ALM pivot line vs blade surface, and implied pressure
(fsi-surface-pressure-forces T7 finding 1 and 2).

Synthetic blade: flat sections (chord 2 along x, LE at x=-0.5, TE at x=1.5, so
the quarter chord sits at x=0) stacked along z from 4 to 100, y=0. The ALM pivot
line is the quarter-chord line coned by 4 deg about the tangential axis (-x),
rotating the point to y = -r sin(4), z = r cos(4). Hand numbers:
  raw axial offset (pivot - STL) at r=100: -100 sin(4 deg) = -6.976 m, cone removed: 0
  tangential offset of a +0.3 m shifted pivot: 0.3 m
  implied pressure: |F|/(A q) = 5e3/(0.5*50) = 200
"""
import importlib.util
import math
from pathlib import Path

import numpy as np
import pytest

PACKAGE = Path(__file__).resolve().parents[1]
TOOL = PACKAGE / "validation" / "tools" / "fsi_pivot_geometry.py"


@pytest.fixture(scope="module")
def tool():
    spec = importlib.util.spec_from_file_location("fsi_pivot_geometry", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def blade(zs, shift=0.0):
    pts = []
    for z in zs:
        for x in np.linspace(-0.5, 1.5, 21):
            half = 0.1 * math.sin(math.pi * ((x + 0.5) / 2.0) ** 0.6)
            pts.append((x, half, z))
            pts.append((x, -half, z))
    return np.array(pts)


def coned_pivots(radii, cone_deg, shift=0.0):
    c = math.radians(cone_deg)
    return np.array([(shift, -r * math.sin(c), r * math.cos(c)) for r in radii])


def test_section_chord_finds_le_te_and_quarter_chord(tool):
    pts = blade([50.0])[:, :2]
    le, te, chord = tool.section_chord(pts)
    assert chord == pytest.approx(2.0, abs=1e-6)
    assert le[0] == pytest.approx(-0.5, abs=1e-6)
    assert te[0] == pytest.approx(1.5, abs=1e-6)


def test_cone_is_the_axial_offset_and_removing_it_closes_it(tool):
    radii = [20.0, 60.0, 100.0]
    surf = blade(np.arange(4.0, 101.0, 0.1))
    piv = coned_pivots(radii, 4.0)
    rows = tool.pivot_offsets(piv, surf, cone_deg=4.0)
    assert rows[2]["axial_raw"] == pytest.approx(-100 * math.sin(math.radians(4)), abs=0.05)
    for row in rows:
        assert abs(row["axial_decone"]) < 0.05
        assert abs(row["tangential_decone"]) < 0.05


def test_tangential_offset_reported_after_cone_removed(tool):
    surf = blade(np.arange(4.0, 101.0, 0.1))
    piv = coned_pivots([60.0], 4.0, shift=0.3)
    row = tool.pivot_offsets(piv, surf, cone_deg=4.0)[0]
    assert row["tangential_decone"] == pytest.approx(0.3, abs=0.05)
    assert abs(row["axial_decone"]) < 0.05


def test_azimuth_unrotation_about_axis(tool):
    # pivots and surface rotated by the same 10 deg about -y: offsets unchanged
    surf = blade(np.arange(4.0, 101.0, 0.1))
    piv = coned_pivots([60.0], 4.0)
    th = math.radians(10.0)
    piv_rot = np.array([tool.rotate_about(p, np.array([0, -1.0, 0]), th) for p in piv])
    row = tool.pivot_offsets(piv_rot, surf, cone_deg=4.0, azimuth_deg=10.0)[0]
    assert abs(row["axial_decone"]) < 0.05
    assert abs(row["tangential_decone"]) < 0.05


def test_implied_pressure_flags_the_blown_up_element(tool):
    # two elements, 3 nodes each: element 1 carries a cancelling pair of 5e3 N on A=0.5
    areas = np.array([0.5, 0.5, 0.5, 0.5, 0.5, 0.5])
    forces = np.array([[0, 5.0, 0], [0, 5.0, 0], [0, 5.0, 0],
                       [0, 5e3, 0], [0, -5e3, 0], [0, 5.0, 0]])
    element = np.array([0, 0, 0, 1, 1, 1])
    out = tool.implied_pressure(forces, areas, element, q=np.array([50.0, 50.0]))
    assert out["max"][0] == pytest.approx(5.0 / (0.5 * 50.0))
    assert out["max"][1] == pytest.approx(200.0)
    assert out["max"][1] > 10 * out["max"][0]
