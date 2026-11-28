# SPDX-License-Identifier: GPL-3.0-or-later
"""The generated blocks of the Spanish files are byte-identical to the English ones (T25, S11).

``es/`` is a translation of the prose only: every ``<!-- BEGIN table:... -->`` and ``<!-- BEGIN value:... -->`` block
is refreshed by the same generator command, so its bytes (table cells, headings, values, markers) must be the same in
both languages and in the same number.  A block that differs was edited by hand in one language or the pair drifted.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPORT = Path(__file__).resolve().parents[3] / "docs" / "validation-report"

BLOCK = re.compile(r"<!-- BEGIN (?P<kind>table|value):(?P<name>.+?) -->.*?<!-- END (?P=kind):(?P=name) -->", re.DOTALL)

PAIRS = [
    "README.md", "01-models.md", "02-phasevi-validation.md", "03-iea-numerical.md", "04-validity-and-conclusions.md",
    "appendix-a-models.md", "appendix-b-phasevi.md", "appendix-c-iea.md", "appendix-d-glossary-reproduction.md",
]


def blocks(text):
    return [match.group(0) for match in BLOCK.finditer(text)]


def first_difference(english, spanish):
    """A one-line description of the first pair of blocks that differ, or the count mismatch."""
    if len(english) != len(spanish):
        return f"{len(english)} blocks in English, {len(spanish)} in Spanish"
    for index, (a, b) in enumerate(zip(english, spanish)):
        if a != b:
            return f"block {index + 1} differs: {a[:80]!r} against {b[:80]!r}"
    return ""


@pytest.mark.parametrize("name", PAIRS)
def test_marker_blocks_of_each_pair_are_byte_identical_and_equal_in_number(name):
    english = blocks((REPORT / name).read_text(encoding="utf-8"))
    spanish = blocks((REPORT / "es" / name).read_text(encoding="utf-8"))
    assert not first_difference(english, spanish), first_difference(english, spanish)


def test_every_english_file_with_blocks_has_a_spanish_pair():
    with_blocks = {p.name for p in REPORT.glob("*.md") if blocks(p.read_text(encoding="utf-8"))}
    assert with_blocks <= set(PAIRS)
    assert len(with_blocks) >= 8
    for name in PAIRS:
        assert (REPORT / "es" / name).is_file()


def test_a_changed_cell_and_a_missing_block_are_reported():
    one = "x <!-- BEGIN value:a/b|d -->1<!-- END value:a/b|d --> y"
    two = "x <!-- BEGIN value:a/b|d -->2<!-- END value:a/b|d --> y"
    assert first_difference(blocks(one), blocks(one)) == ""
    assert "block 1 differs" in first_difference(blocks(one), blocks(two))
    assert "1 blocks in English, 0 in Spanish" == first_difference(blocks(one), blocks("sin bloques"))
