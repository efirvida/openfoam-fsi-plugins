# SPDX-License-Identifier: GPL-3.0-or-later
"""The opt-in near-tip virtual-camber correction (Trigaux et al. 2024, F_Cl only)
in the IEA 15-240-RWT case generator.

The solver reads a ``nearTipCorrection`` block of ``axialFlowTurbineALSourceCoeffs``
(``axialFlowTurbineALSource.C`` forwards it to every blade, ``actuatorLineSource.C``
reads ``active``, ``model``, ``table``, ``kernel`` and ``sigmaOverC`` and computes
F_Cl once per element from the undeformed geometry). The option is off by default:
the block, the table file and every other rendered byte stay as before.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

import pytest

import test_iea15mw_case as base

generate_case = base.generate_case
_parse_foam = base._parse_foam
_coeffs = base._coeffs

TWINS = ("fvOptions", "fvOptions.ALM", "fvOptions.ASM", "fvOptions.ASM-MESH")
TABLE_NAME = "system/trigaux2024_tableC.csv"
TABLE_SOURCE = (
    base.TURBINESFOAM / "validation" / "phaseVI" / "data" / "near-tip-functions"
    / "trigaux2024_tableC.csv"
)
BLOCK = re.compile(r"\n        nearTipCorrection\n        \{\n.*?\n        \}\n", re.S)


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    base._clear_tip_loss_env(monkeypatch)
    monkeypatch.delenv("TURBINE_NEAR_TIP_CORRECTION", raising=False)


def _render(**kwargs) -> str:
    return generate_case.render_fv_options(**kwargs)


class TestOffByDefault:
    def test_default_renders_no_block(self):
        assert "nearTip" not in _render()
        assert "nearTip" not in _render(tip_correction_active="on")

    def test_default_flag_and_resolver_are_off(self):
        assert generate_case.DEFAULT_NEAR_TIP_CORRECTION == "off"
        assert generate_case.resolve_near_tip_correction() == "off"

    def test_explicit_off_is_byte_identical_to_the_default(self):
        for kwargs in ({}, {"tip_correction_active": "on", "end_effects_active": "on"}):
            assert _render(near_tip_correction="off", **kwargs) == _render(**kwargs)

    def test_default_outputs_carry_no_table(self, tmp_path):
        rendered = generate_case.outputs(case_dir=tmp_path)
        assert tmp_path / TABLE_NAME not in rendered
        assert all("nearTip" not in text for text in rendered.values())

    def test_on_differs_only_by_the_block(self):
        for kwargs in ({}, {"tip_correction_active": "on"}, {"element_type": "actuatorSurfaceElement"}):
            on = _render(near_tip_correction="on", **kwargs)
            assert BLOCK.search(on) is not None
            assert BLOCK.sub("", on, count=1) == _render(**kwargs)


class TestOnRendersTheSolverKeys:
    def test_block_keys_and_position(self):
        coeffs = _coeffs(_parse_foam(_render(near_tip_correction="on", tip_correction_active="on")))
        block = coeffs["nearTipCorrection"]
        assert block == {
            "active": "on",
            "model": "TrigauxVirtualCamber",
            "table": '"system/trigaux2024_tableC.csv"',
            "kernel": '"3D"',
            "sigmaOverC": "0.25",
        }
        # Turbine-level key (forwarded to every blade by the source), not per blade.
        assert "nearTipCorrection" not in coeffs["blades"]["blade1"]
        # The Dag & Sorensen block and the Glauert stub are untouched.
        assert coeffs["tipCorrection"]["model"] == "DagSorensen"

    def test_on_changes_no_other_entry(self):
        off = _coeffs(_parse_foam(_render()))
        on = _coeffs(_parse_foam(_render(near_tip_correction="on")))
        assert set(on) - set(off) == {"nearTipCorrection"}
        for key in off:
            assert on[key] == off[key], key

    def test_bad_value_is_rejected(self):
        with pytest.raises(ValueError):
            _render(near_tip_correction="maybe")


class TestCli:
    def test_flag_reaches_every_twin_and_copies_the_table(self, tmp_path):
        case_dir = tmp_path / "case"
        assert generate_case.main(["--case-dir", str(case_dir), "--near-tip-correction", "on"]) == 0
        for name in TWINS:
            text = (case_dir / "system" / name).read_text(encoding="utf-8")
            assert _coeffs(_parse_foam(text))["nearTipCorrection"]["active"] == "on", name
        copied = case_dir / TABLE_NAME
        assert copied.read_text(encoding="utf-8") == TABLE_SOURCE.read_text(encoding="utf-8")

    def test_default_cli_writes_no_table_and_check_passes(self, tmp_path):
        case_dir = tmp_path / "case"
        assert generate_case.main(["--case-dir", str(case_dir)]) == 0
        assert not (case_dir / TABLE_NAME).exists()
        for name in TWINS:
            assert "nearTip" not in (case_dir / "system" / name).read_text(encoding="utf-8")

    def test_check_detects_a_missing_table(self, tmp_path):
        case_dir = tmp_path / "case"
        argv = ["--case-dir", str(case_dir), "--near-tip-correction", "on"]
        assert generate_case.main(argv) == 0
        assert generate_case.main([*argv, "--check"]) == 0
        (case_dir / TABLE_NAME).unlink()
        assert generate_case.main([*argv, "--check"]) == 1

    def test_environment_bridge_and_flag_precedence(self, tmp_path, monkeypatch):
        monkeypatch.setenv("TURBINE_NEAR_TIP_CORRECTION", "on")
        assert generate_case.resolve_near_tip_correction() == "on"
        case_dir = tmp_path / "env"
        assert generate_case.main(["--case-dir", str(case_dir)]) == 0
        assert (case_dir / TABLE_NAME).is_file()
        flag_dir = tmp_path / "flag"
        assert generate_case.main(["--case-dir", str(flag_dir), "--near-tip-correction", "off"]) == 0
        assert not (flag_dir / TABLE_NAME).exists()
        monkeypatch.setenv("TURBINE_NEAR_TIP_CORRECTION", "bogus")
        with pytest.raises(ValueError):
            generate_case.resolve_near_tip_correction()


class TestTableAndGeometry:
    def test_table_has_the_block_the_solver_selects(self):
        rows = [
            row for row in csv.DictReader(
                line for line in TABLE_SOURCE.read_text(encoding="utf-8").splitlines()
                if not line.startswith("#")
            )
            if row["kernel"] == "3D" and abs(float(row["sigma_over_c"]) - 0.25) < 1e-9
        ]
        assert len(rows) == 30
        assert float(rows[0]["d_over_c"]) == 0.0 and float(rows[0]["F_Cl"]) == 0.0

    def test_every_geometry_chord_is_positive_as_the_solver_requires(self):
        coeffs = _coeffs(_parse_foam(_render(near_tip_correction="on")))
        chords = [float(row[3]) for row in coeffs["blades"]["blade1"]["elementData"]]
        assert len(chords) == 50 and min(chords) > 0.0

    def test_influence_zone_is_confined_to_the_outer_tip(self):
        """Mirror of the solver's d_eff chain (``actuatorLineSource.C``): the tabulated
        zone d/c < 3.457 must cover only the outer blade, so F_Cl cannot touch the
        mid-span load. A guard on the geometry assumption, not a re-derivation."""
        import math

        coeffs = _coeffs(_parse_foam(_render()))
        rows = [[float(v) for v in row] for row in coeffs["blades"]["blade1"]["elementData"]]
        pts = [(r[0], r[1], r[2], r[3]) for r in rows]  # axial, radius, azimuth, chord
        # span lengths from the radial column (prebend/sweep add < 1 % over the outer 5 m)
        spans = [pts[i + 1][1] - pts[i][1] for i in range(len(pts) - 1)]
        chords = [p[3] for p in pts]

        def inv(length, c1, c2):
            return length / c1 if abs(c2 - c1) < 1e-12 * max(c1, c2) else length / (c2 - c1) * math.log(c2 / c1)

        d = 0.0
        outer = []
        for j in range(len(spans) - 1, -1, -1):
            d += inv(spans[j], chords[j], chords[j + 1])
            outer.append((pts[j][1], d))
        inside = [radius for radius, dist in outer if dist < 3.457]
        assert inside, "the tip station itself must be inside the table"
        assert min(inside) > 0.9 * generate_case.ROTOR_RADIUS
