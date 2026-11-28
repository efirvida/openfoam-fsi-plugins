# SPDX-License-Identifier: GPL-3.0-or-later
"""Banned wording in the body of the validation report, English and ``es/`` (T25, S11).

The report states technical reasons, not who decided what or how the text came about, and it has one word for the level
of a result (the mean of the last complete revolutions).  These phrases were removed by the T24 verification and must not
come back:

* "plateau" (and the Spanish "meseta"): the level of a result is the mean over a stated number of revolutions; the
  generator's function ``plateau`` may still be named in an inline code span, which is not prose and is skipped here;
* "project rule" / "owner decision" (and "regla del proyecto" / "decisión de la propietaria o propietario", "decisión del
  propietario"): a reason is given as a technical reason;
* "thesis advisor" ("director de tesis", "orientador"): the report has no addressee in its text;
* "earlier drafts" ("borradores anteriores"): the text states the current criterion and its provenance, not drafting history.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPORT = Path(__file__).resolve().parents[3] / "docs" / "validation-report"

BANNED = (
    "plateau", "project rule", "owner decision", "thesis advisor", "earlier draft",
    "meseta", "regla del proyecto", "decisión de la propietaria", "decisión del propietario", "decisión del dueño",
    "director de tesis", "directora de tesis", "orientador", "borradores anteriores", "borrador anterior",
)

CODE_SPAN = re.compile(r"`[^`\n]*`")
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)

FILES = sorted(REPORT.glob("*.md")) + sorted((REPORT / "es").glob("*.md"))


def prose(text):
    """The text without inline code spans and HTML comments (markers): identifiers and generator syntax are not prose."""
    return CODE_SPAN.sub("", COMMENT.sub("", text))


def offences(text):
    """``[(line number, phrase)]`` of the banned phrases in the prose of ``text``, case-insensitive."""
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        lowered = prose(line).lower()
        found += [(number, phrase) for phrase in BANNED if phrase in lowered]
    return found


@pytest.mark.parametrize("path", FILES, ids=[str(p.relative_to(REPORT)) for p in FILES])
def test_no_banned_phrase_in_the_prose(path):
    found = offences(path.read_text(encoding="utf-8"))
    assert not found, "\n".join(f"{path.relative_to(REPORT)}:{number}: {phrase!r}" for number, phrase in found)


def test_the_scan_covers_the_english_and_the_spanish_files():
    names = {str(p.relative_to(REPORT)) for p in FILES}
    assert {"README.md", "04-validity-and-conclusions.md", "es/README.md", "es/appendix-c-iea.md"} <= names
    assert len(names) >= 20


def test_a_banned_phrase_is_found_and_a_code_span_is_not():
    assert offences("The Plateau is the mean.\nok") == [(1, "plateau")]
    assert offences("excluded by the project rule") == [(1, "project rule")]
    assert offences("adoption awaits an owner decision") == [(1, "owner decision")]
    assert offences("Los borradores anteriores contaban") == [(1, "borradores anteriores")]
    assert offences("the function `plateau` of the generator") == []
    assert offences("<!-- BEGIN value:x/plateau|d -->1<!-- END value:x/plateau|d -->") == []


BREACH_FILES = ("README.md", "04-validity-and-conclusions.md", "es/README.md", "es/04-validity-and-conclusions.md")
BREACH_PHRASE = re.compile(r"equivalence criterion|criterio de equivalencia", re.IGNORECASE)


@pytest.mark.parametrize("name", BREACH_FILES)
def test_the_asm_breach_attribution_is_generated_and_not_hand_written(name):
    """T26 (L37): the rotors on which the ASM breaches the equivalence criterion come from ``overview/asm_breach``."""
    lines = [line for line in (REPORT / name).read_text(encoding="utf-8").splitlines() if BREACH_PHRASE.search(line)]
    assert len(lines) == 1, f"{name}: expected one sentence on the ASM equivalence criterion, found {len(lines)}"
    for key in ("criterion_pct", "point_rotors", "ring_rotors"):
        assert f"value:overview/asm_breach/{key}" in lines[0], f"{name}: no generated {key}"
    for hand_written in ("on the IEA 3.4 MW rotor", "on all three rotors", "en el rotor IEA de 3.4 MW", "en los tres rotores"):
        assert hand_written not in prose(lines[0]), f"{name}: hand-written attribution {hand_written!r}"
