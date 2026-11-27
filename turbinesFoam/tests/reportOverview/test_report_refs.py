# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of ``validation/tools/report_refs.py``, the cross-reference checker of the validation report (T22, S11).

The checker fails on a section (§), Table, Fig(ure) or Appendix reference whose heading or caption does not exist in
the report, and on a label defined twice.  Every test writes a small synthetic report in a temporary directory.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[2] / "validation" / "tools" / "report_refs.py"
sys.path.insert(0, str(TOOL.parent))

import report_refs  # noqa: E402

FILES = {
    "01-models.md": """# 1 Models

## 1.1 Notation

**Table 1.1 — symbols.**

## 1.2 Models at a glance

See §1.1 and Table 1.1, and §2.1 of the next section; Tables 1.1, 1.1 and App. A.2.
""",
    "02-phasevi-validation.md": """# 2 Phase VI

## 2.1 Criterion

### 2.1.1 Detail

*Table 2.1. A table caption in italics.*

*Figure 2.1. A figure caption.*

Reads §2.1.1, Table 2.1, Fig. 2.1, Figure 2.1 and App. B.1.
""",
    "04-validity-and-conclusions.md": """# 4 Validity

## 4.1 Matrix

**Table 4.1 — matrix.**

# 5 Conclusions

## 5.1 Claims

Uses §4.1 and §5.1 and Table 4.1.
""",
    "appendix-a-models.md": """# Appendix A — Models

## A.1 Provenance

## A.2 History

Back to §1.2.
""",
    "appendix-b-phasevi.md": """# Appendix B. Phase VI

## B.1 Set-up

**Table B.1. Something.**

Refers to Table B.1 and App. A.1.
""",
}


def build(tmp_path, **overrides):
    root = tmp_path / "report"
    root.mkdir()
    files = dict(FILES)
    files.update(overrides)
    for name, text in files.items():
        (root / name).write_text(text)
    return root


def test_a_consistent_report_has_no_problems(tmp_path):
    problems, stats = report_refs.check(build(tmp_path))
    assert problems == []
    assert stats["references"] > 8
    assert stats["definitions"] > 8


@pytest.mark.parametrize("bad,fragment", [
    ("See §2.9 only.", "§2.9"),
    ("See Table 2.7 only.", "Table 2.7"),
    ("See Fig. 2.4 only.", "Fig. 2.4"),
    ("See App. B.9 only.", "App. B.9"),
    ("See App. E only.", "App. E"),
    ("See §6.1 only.", "§6.1"),
])
def test_a_dangling_reference_is_reported_with_file_and_line(tmp_path, bad, fragment):
    root = build(tmp_path, **{"01-models.md": FILES["01-models.md"] + "\n" + bad + "\n"})
    problems, _ = report_refs.check(root)
    assert len(problems) == 1
    assert "01-models.md" in problems[0] and fragment in problems[0]
    assert ":" in problems[0].split(fragment)[0]          # file:line prefix


def test_lists_after_table_and_app_are_all_checked(tmp_path):
    text = FILES["01-models.md"] + "\nTables 1.1, 2.1 and 4.9; App. A.1, B.1, C.7.\n"
    problems, _ = report_refs.check(build(tmp_path, **{"01-models.md": text}))
    joined = "\n".join(problems)
    assert "Table 4.9" in joined and "App. C.7" in joined
    assert len(problems) == 2


def test_a_label_defined_twice_is_reported(tmp_path):
    text = FILES["02-phasevi-validation.md"] + "\n*Table 2.1. A second caption with the same number.*\n"
    problems, _ = report_refs.check(build(tmp_path, **{"02-phasevi-validation.md": text}))
    assert any("defined twice" in p and "Table 2.1" in p for p in problems)


def test_reference_to_an_external_table_after_a_pdf_name_is_ignored(tmp_path):
    text = FILES["01-models.md"] + "\n| source | turbinesFoam/articles/thesis.pdf, Table 4.5 |\n"
    problems, _ = report_refs.check(build(tmp_path, **{"01-models.md": text}))
    assert problems == []


def test_a_caption_inside_a_generated_block_counts_as_a_definition(tmp_path):
    text = ("# 3 IEA\n\n## 3.1 Purpose\n\n<!-- BEGIN table:x|Table 3.1 -->\n**Table 3.1. Caption.**\n\n| a |\n|---|\n| 1 |\n"
            "<!-- END table:x|Table 3.1 -->\n\nSee Table 3.1 and §3.1.\n")
    problems, _ = report_refs.check(build(tmp_path, **{"03-iea-numerical.md": text}))
    assert problems == []


def test_spanish_labels_are_understood(tmp_path):
    root = build(tmp_path)
    es = root / "es"
    es.mkdir()
    (es / "01-models.md").write_text("# 1 Modelos\n\n## 1.1 Notación\n\n**Tabla 1.1 — símbolos.**\n\nVéase §1.1, Tabla 1.1 y Tabla 1.9.\n")
    problems, _ = report_refs.check(es)
    assert len(problems) == 1 and "Table 1.9" in problems[0]   # labels are reported in their normalised form


def test_cli_exit_codes(tmp_path):
    good = build(tmp_path)
    done = subprocess.run([sys.executable, str(TOOL), str(good)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert "0 problem" in done.stdout
    bad_root = tmp_path / "other"
    bad_root.mkdir()
    (bad_root / "01-models.md").write_text("# 1 Models\n\nSee §1.7 and Table 1.9.\n")
    done = subprocess.run([sys.executable, str(TOOL), str(bad_root)], capture_output=True, text=True)
    assert done.returncode == 1
    assert "§1.7" in done.stdout and "Table 1.9" in done.stdout
    done = subprocess.run([sys.executable, str(TOOL), str(tmp_path / "nowhere")], capture_output=True, text=True)
    assert done.returncode == 2


def test_app_reference_may_name_a_table_of_the_appendix(tmp_path):
    text = FILES["appendix-b-phasevi.md"] + "\nSee App. B.1, App. B.1 and the range App. A.1–B.1.\n"
    problems, _ = report_refs.check(build(tmp_path, **{"appendix-b-phasevi.md": text}))
    assert problems == []


def test_bibliography_files_define_nothing_but_are_checked(tmp_path):
    biblio = "# References\n\n## 1 Section 1\n\nCited in §1.1, §9.9 and App. A.2.\n"
    problems, _ = report_refs.check(build(tmp_path, **{"references.md": biblio}))
    assert len(problems) == 1 and "references.md:5" in problems[0] and "§9.9" in problems[0]


def test_appendix_table_labels_are_checked(tmp_path):
    text = FILES["appendix-b-phasevi.md"] + "\nSee Table B.9 and Table B.1.\n"
    problems, _ = report_refs.check(build(tmp_path, **{"appendix-b-phasevi.md": text}))
    assert len(problems) == 1 and "Table B.9" in problems[0]


# ------------------------------------------------------------------------------------------- bibliography keys

BIBLIO = """# References

## 1. Works

**[Troldborg2008]** N. Troldborg, thesis.

**[UAE6data]** A dataset.

**[OpenFAST-AD]** Documentation.
"""


def test_cited_and_defined_keys_have_no_problem(tmp_path):
    text = FILES["01-models.md"] + "\nCited [Troldborg2008], [UAE6data] and [OpenFAST-AD], once more [Troldborg2008]; [a link](x.md) and [1].\n"
    problems, stats = report_refs.check(build(tmp_path, **{"01-models.md": text, "references.md": BIBLIO}))
    assert problems == []
    assert stats["keys"] == 3


def test_a_cited_key_without_a_definition_is_reported_with_file_and_line(tmp_path):
    text = FILES["01-models.md"] + "\nCited [Troldborg2008], [UAE6data], [OpenFAST-AD] and [Nobody2019].\n"
    problems, _ = report_refs.check(build(tmp_path, **{"01-models.md": text, "references.md": BIBLIO}))
    assert len(problems) == 1
    assert problems[0].startswith("01-models.md:") and "[Nobody2019]" in problems[0] and "not defined" in problems[0]


def test_a_defined_key_that_is_never_cited_is_reported(tmp_path):
    text = FILES["01-models.md"] + "\nCited [Troldborg2008] and [UAE6data].\n"
    problems, _ = report_refs.check(build(tmp_path, **{"01-models.md": text, "references.md": BIBLIO}))
    assert len(problems) == 1 and "[OpenFAST-AD]" in problems[0] and "never cited" in problems[0]


def test_a_citation_in_the_audit_file_does_not_count_as_cited(tmp_path):
    text = FILES["01-models.md"] + "\nCited [Troldborg2008] and [UAE6data].\n"
    audit = "# Audit\n\n[OpenFAST-AD] is discussed here.\n"
    problems, _ = report_refs.check(build(tmp_path, **{"01-models.md": text, "references.md": BIBLIO, "reference-audit.md": audit}))
    assert len(problems) == 1 and "[OpenFAST-AD]" in problems[0]


def test_without_a_bibliography_no_key_is_checked(tmp_path):
    text = FILES["01-models.md"] + "\nCited [Nobody2019].\n"
    problems, stats = report_refs.check(build(tmp_path, **{"01-models.md": text}))
    assert problems == [] and stats["keys"] == 0


def test_several_keys_in_one_bracket_and_a_locator_after_a_key_are_cited(tmp_path):
    text = FILES["01-models.md"] + "\nCited [Troldborg2008; OpenFAST-AD] and [UAE6data, Table 2.1 of the dataset] and [Nobody2019; UAE6data].\n"
    problems, _ = report_refs.check(build(tmp_path, **{"01-models.md": text, "references.md": BIBLIO}))
    assert len(problems) == 1 and "[Nobody2019]" in problems[0]


def test_index_lists_the_files_that_cite_each_key(tmp_path):
    text = FILES["01-models.md"] + "\nCited [Troldborg2008] and [UAE6data].\n"
    root = build(tmp_path, **{"01-models.md": text, "02-phasevi-validation.md": FILES["02-phasevi-validation.md"] + "\n[UAE6data]\n",
                              "references.md": BIBLIO})
    index = report_refs.citation_index(root)
    assert index == {"Troldborg2008": ["01-models.md"], "UAE6data": ["01-models.md", "02-phasevi-validation.md"],
                     "OpenFAST-AD": []}


def test_cli_index_prints_one_line_per_key_and_does_not_check(tmp_path):
    root = build(tmp_path, **{"01-models.md": FILES["01-models.md"] + "\nSee §9.9 and [UAE6data].\n", "references.md": BIBLIO})
    done = subprocess.run([sys.executable, str(TOOL), str(root), "--index"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert "UAE6data: 01-models.md" in done.stdout
    assert "OpenFAST-AD: (not cited)" in done.stdout
    assert "9.9" not in done.stdout


def subdir(tmp_path, name):
    (tmp_path / name).mkdir()
    return tmp_path / name


def test_appendix_letters_beyond_d_are_recognised(tmp_path):
    root = build(tmp_path, **{"appendix-e-extra.md": "# Appendix E. Extra\n\n## E.1 Detail\n\n**Table E.1. Something.**\n",
                              "01-models.md": FILES["01-models.md"] + "\nSee App. E, App. E.1 and Table E.1.\n"})
    problems, _ = report_refs.check(root)
    assert problems == []
    root = build(subdir(tmp_path, "two"), **{"appendix-z.md": "# Appendix Z. Last\n"})
    assert report_refs.check(root)[0] == []
    bad = build(subdir(tmp_path, "three"), **{"01-models.md": FILES["01-models.md"] + "\nSee App. E.2.\n"})
    assert any("App. E.2" in p for p in report_refs.check(bad)[0])


def test_a_bare_integer_after_a_dotted_label_is_not_a_table_reference(tmp_path):
    text = FILES["01-models.md"] + "\nThe runs of Table 1.1 and 3 runs, and Fig. 2.1 and 4 cases, App. B.1 and 2 more.\n"
    problems, _ = report_refs.check(build(tmp_path, **{"01-models.md": text}))
    assert problems == []


def test_a_bare_integer_after_a_dotted_label_is_checked_unless_a_count_noun_follows(tmp_path):
    """T27 (L34): ``Tables 1.1 and 3.`` cites a Table 3; ``Table 1.1 and 3 runs`` counts runs."""
    text = FILES["01-models.md"] + "\nTables 1.1 and 3. Figs. 2.1, 4; Table 1.1 and 5 runs.\n"
    problems, _ = report_refs.check(build(tmp_path, **{"01-models.md": text}))
    assert sorted(p.split(": ", 1)[1] for p in problems) == ["Fig. 4 does not exist", "Table 3 does not exist"]


def test_continuation_labels_of_the_same_form_are_still_checked(tmp_path):
    text = FILES["01-models.md"] + "\nTables 1.1, 2.1 and 2.9; Figs. 2.1, 2.1 and 2.7.\n"
    problems, _ = report_refs.check(build(tmp_path, **{"01-models.md": text}))
    joined = "\n".join(problems)
    assert "Table 2.9" in joined and "Fig. 2.7" in joined and len(problems) == 2


def test_continuation_keeps_integer_lists_and_mixed_dotted_and_appendix_labels(tmp_path):
    files = {"07-x.md": "# 7 X\n\n**Table 5. One.**\n\n**Table 6. Two.**\n\n"
                        "Tables 5 and 6, Tables 1.1, B.1 and B.7, Tables 5 and 9.\n"}
    problems, _ = report_refs.check(build(tmp_path, **files))
    assert sorted(p.split(": ", 1)[1] for p in problems) == ["Table 9 does not exist", "Table B.7 does not exist"]
