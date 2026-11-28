# SPDX-License-Identifier: GPL-3.0-or-later
"""Every ``value:`` marker of the validation report resolves and shows the value it names (T25, S11).

A marker ``<!-- BEGIN value:PATH|FMT -->TEXT<!-- END value:PATH|FMT -->`` is refreshed by a generator from a
``summary.json``.  This test reads the committed report (English and ``es/``) and the three committed summaries and
checks, for every marker, that the path exists in the summary the file is generated from and that TEXT is exactly the
formatted value.  A marker whose path was renamed, or whose text was edited by hand, fails here before a generator run
would fail or silently rewrite it.

Which summary a file reads: Section 2 and Appendix B the Phase VI summary, Section 3 and Appendix C the IEA summary,
README, Section 1, Section 4 and Appendix D the merged ``phasevi`` / ``iea`` / ``overview`` summary of the overview
generator (the paths there carry the prefix).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
REPORT = ROOT / "docs" / "validation-report"
TOOLS = ROOT / "turbinesFoam" / "validation" / "tools"
sys.path.insert(0, str(TOOLS))

import report_overview  # noqa: E402

VALUE = re.compile(r"<!-- BEGIN value:(?P<spec>.+?) -->(?P<text>.*?)<!-- END value:(?P=spec) -->", re.DOTALL)

SOURCE = {
    "README.md": "merged", "01-models.md": "merged", "04-validity-and-conclusions.md": "merged",
    "appendix-a-models.md": "merged", "appendix-d-glossary-reproduction.md": "merged",
    "02-phasevi-validation.md": "phasevi", "appendix-b-phasevi.md": "phasevi",
    "03-iea-numerical.md": "iea", "appendix-c-iea.md": "iea",
}


def load(name):
    return json.loads((REPORT / "figures" / name / "summary.json").read_text(encoding="utf-8"))


def summaries():
    phasevi, iea, overview = load("phasevi"), load("iea"), load("overview")["overview"]
    return {"phasevi": phasevi, "iea": iea, "merged": {"phasevi": phasevi, "iea": iea, "overview": overview}}


def mismatches(text, summary):
    """``[(spec, shown, problem)]`` for the value markers of ``text`` that do not resolve or show another text."""
    found = []
    for match in VALUE.finditer(text):
        spec, shown = match.group("spec"), match.group("text")
        try:
            expected = report_overview.resolve_value(summary, spec)
        except report_overview.SectionError as error:
            found.append((spec, shown, str(error)))
            continue
        if shown != expected:
            found.append((spec, shown, f"shows {shown!r}, the summary gives {expected!r}"))
    return found


FILES = [(language, name) for language in ("en", "es") for name in SOURCE]


def path_of(language, name):
    return REPORT / ("es" if language == "es" else "") / name


@pytest.mark.parametrize("language,name", FILES, ids=[f"{lang}/{name}" for lang, name in FILES])
def test_every_value_marker_resolves_and_shows_the_formatted_value(language, name):
    text = path_of(language, name).read_text(encoding="utf-8")
    problems = mismatches(text, summaries()[SOURCE[name]])
    assert not problems, "\n".join(f"{spec}: {problem}" for spec, _, problem in problems[:10])


def test_the_report_has_value_markers_to_check():
    counts = {name: len(VALUE.findall(path_of("en", name).read_text(encoding="utf-8"))) for name in SOURCE}
    assert counts["README.md"] > 0 and counts["04-validity-and-conclusions.md"] > 0
    assert sum(counts.values()) > 400


def test_a_renamed_path_and_a_hand_edited_value_are_reported():
    summary = {"a": {"b": 12.345}}
    good = "<!-- BEGIN value:a/b|.1f -->12.3<!-- END value:a/b|.1f -->"
    assert mismatches(good, summary) == []
    edited = "<!-- BEGIN value:a/b|.1f -->12.4<!-- END value:a/b|.1f -->"
    assert len(mismatches(edited, summary)) == 1
    renamed = "<!-- BEGIN value:a/c|.1f -->12.3<!-- END value:a/c|.1f -->"
    (spec, _, problem), = mismatches(renamed, summary)
    assert spec == "a/c|.1f" and "unknown value path" in problem
