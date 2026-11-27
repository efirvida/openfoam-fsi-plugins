#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Cross-reference checker of the validation report (T22, S11).

Reads the Markdown files of a report directory and fails on

* a section reference ``§2.4.3`` whose heading ``## 2.4.3 ...`` does not exist;
* a ``Table N.M`` / ``Fig. N.M`` (``Figure``) reference whose caption does not exist;
* an appendix reference ``App. B`` / ``App. B.2`` (also in lists, ``App. B.2, C.2``) without that appendix or heading;
* a label (table, figure or section) defined twice;
* with a ``references.md`` present: a citation ``[Key]`` (a key written like ``Author2019``) that ``references.md`` does not
  define, and a key defined there (``**[Key]**``) that no file other than the two bibliography files cites.

``App. C.21`` is accepted when ``C.21`` is a heading or a table / figure caption of the appendix.  The bibliography files
(``references.md``, ``reference-audit.md``) only contribute references: their ``## 1 ...`` headings define nothing.

Definitions: headings ``#``..``######`` that start with a number (``## 2.4 ...``, ``# 5 ...``) or with an appendix letter
(``## B.2 ...``, ``# Appendix B. ...``), and caption lines that start (after ``*`` or ``**``) with ``Table``, ``Fig.`` or
``Figure`` and a label followed by ``.``, ``:`` or a dash.  Appendix letters run A to Z.  In a list (``Tables 2.1, 2.2 and B.3``) a continuation label counts unless it is a
bare integer after a dotted or lettered first label, so that ``Table 2.1 and 3 runs`` does not cite a ``Table 3``.  Spanish files are read the same way (``Tabla``, ``Figura``,
``Apéndice``).  A reference that follows a ``.pdf`` file name (``thesis.pdf, Table 4.5``) points into that document and is
not checked.

    python3 report_refs.py docs/validation-report
    python3 report_refs.py docs/validation-report/es
    python3 report_refs.py docs/validation-report --index      # which files cite each bibliography key (no check)

Exit codes: 0 no problem, 1 at least one problem (each printed as ``file:line: message``), 2 the directory is missing.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

LABEL = r"(?:[A-Z]\.)?\d+(?:\.\d+)*[a-z]?"
TABLE_WORD = r"(?:Tables?|Tablas?)"
FIGURE_WORD = r"(?:Figs?\.|Figures?|Figuras?)"
APP_WORD = r"(?:Apps?\.|Appendix|Appendices|Ap[eé]ndices?)"

HEADING = re.compile(r"^#{1,6}\s+(?:(?:Appendix|Ap[eé]ndice)\s+([A-Z])\b|([A-Z]\.\d+(?:\.\d+)*)\b|(\d+(?:\.\d+)*)\b)")
CAPTION = re.compile(r"^\**\s*(" + TABLE_WORD + r"|" + FIGURE_WORD + r")\s+(" + LABEL + r")\s*(?:[.:]|—|–|-\s)")
SECTION_REF = re.compile(r"§\s*(\d+(?:\.\d+)*)")
TABLE_REF = re.compile(r"\b" + TABLE_WORD + r"\s+(" + LABEL + r")((?:\s*(?:,|and|y|&|–|/)\s*" + LABEL + r")*)")
FIGURE_REF = re.compile(r"\b" + FIGURE_WORD + r"\s+(" + LABEL + r")((?:\s*(?:,|and|y|&|–|/)\s*" + LABEL + r")*)")
APP_REF = re.compile(r"\b" + APP_WORD + r"\s+([A-Z](?:\.\d+)*)\b((?:\s*(?:,|and|y|&|–|/)\s*[A-Z](?:\.\d+)*\b)*)")
LIST_ITEM = re.compile(LABEL)
EXTERNAL = re.compile(r"\.pdf[,)]?\s*$")
FENCE = re.compile(r"^```")
READER_FILES = ("references.md", "reference-audit.md")   # bibliography: references are checked, headings define nothing
MARKER = re.compile(r"<!--.*?-->")
KEY_DEFINITION = re.compile(r"^\*\*\[([^\]\s]+)\]\*\*")
KEY_BRACKET = re.compile(r"\[([^\[\]]+)\](?!\()")          # [Key], [Key1; Key2], [Key, Sec. 3.3]
KEY_LEADING = re.compile(r"\s*([A-Za-z][\w-]*)")
KEY_SHAPE = re.compile(r"[A-Z][A-Za-z-]*\d{4}\w*")      # Author2019, Trigaux2024Thesis; other defined keys are matched by name


def is_bare_integer(label: str) -> bool:
    """``3`` (no dot, no appendix letter, optional suffix letter): a number that may just be a count in the prose."""
    return label[:1].isdigit() and "." not in label


COUNT_NOUN = re.compile(r"\s+[a-z]")      # "and 3 runs", "and 4 cases", "and 2 more": a count, not a label


def continues_list(first: str, label: str, after: str = "") -> bool:
    """Whether ``label`` after a list word (``and``, ``,``) cites a table or figure like ``first`` does.

    A dotted or lettered label (``2.2``, ``B.13``) always does, and so does a bare integer after a bare integer; a bare
    integer after a dotted or lettered label does unless a lowercase word follows it (``after``, the rest of the line), so
    that ``Tables 2.1 and 3.`` cites a ``Table 3`` and ``Table 2.1 and 3 runs`` does not."""
    if not is_bare_integer(label) or is_bare_integer(first):
        return True
    return not COUNT_NOUN.match(after)


def kind_of(word: str) -> str:
    return "Table" if word.lower().startswith("tabl") else "Fig."


def scan(path: Path):
    """``(definitions, references)`` of one file: lists of ``(kind, label, line)``."""
    definitions, references = [], []
    in_fence = False
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        heading = HEADING.match(raw)
        if heading:
            label = heading.group(1) or heading.group(2) or heading.group(3)
            definitions.append(("section", label, number))
        caption = CAPTION.match(raw)
        if caption:
            definitions.append((kind_of(caption.group(1)), caption.group(2), number))
        line = MARKER.sub("", raw)
        for match in SECTION_REF.finditer(line):
            references.append(("section", match.group(1), number))
        for pattern, kind in ((TABLE_REF, "Table"), (FIGURE_REF, "Fig.")):
            for match in pattern.finditer(line):
                if EXTERNAL.search(line[:match.start()]):
                    continue
                first = match.group(1)
                references.append((kind, first, number))
                for item in LIST_ITEM.finditer(match.group(2) or ""):
                    if continues_list(first, item.group(0), line[match.start(2) + item.end():]):
                        references.append((kind, item.group(0), number))
        for match in APP_REF.finditer(line):
            if EXTERNAL.search(line[:match.start()]):
                continue
            for label in [match.group(1)] + re.findall(r"[A-Z](?:\.\d+)*", match.group(2) or ""):
                references.append(("app", label, number))
    return definitions, references


def scan_keys(path: Path):
    """``(defined, cited)`` bibliography keys of one file as lists of ``(key, line)``."""
    defined, cited = [], []
    in_fence = False
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        found = KEY_DEFINITION.match(raw)
        if found:
            defined.append((found.group(1), number))
            raw = raw[found.end():]
        for bracket in KEY_BRACKET.finditer(MARKER.sub("", raw)):
            for part in bracket.group(1).split(";"):
                lead = KEY_LEADING.match(part)
                if lead:
                    cited.append((lead.group(1), number))
    return defined, cited


def check_keys(root: Path):
    """``(problems, number of defined keys)``; nothing is checked without ``references.md``."""
    biblio = root / "references.md"
    if not biblio.is_file():
        return [], 0
    defined = dict(scan_keys(biblio)[0])
    problems, used = [], set()
    for path in sorted(root.glob("*.md")):
        _, cited = scan_keys(path)
        for key, line in cited:
            if key in defined:
                if path.name not in READER_FILES:
                    used.add(key)
            elif KEY_SHAPE.fullmatch(key):
                problems.append(f"{path.name}:{line}: [{key}] is cited but not defined in references.md")
    for key, line in sorted(defined.items(), key=lambda item: item[1]):
        if key not in used:
            problems.append(f"references.md:{line}: [{key}] is defined but never cited")
    return problems, len(defined)


def citation_index(root: Path):
    """``{key: [files that cite it]}`` for every key defined in ``references.md`` (the bibliography files do not count)."""
    root = Path(root)
    biblio = root / "references.md"
    if not biblio.is_file():
        return {}
    index = {key: [] for key, _ in scan_keys(biblio)[0]}
    for path in sorted(root.glob("*.md")):
        if path.name in READER_FILES:
            continue
        for key in {k for k, _ in scan_keys(path)[1]}:
            if key in index:
                index[key].append(path.name)
    return index


def render(kind: str, label: str) -> str:
    if kind == "app":
        return f"App. {label}"
    if kind == "section":
        return f"App. {label}" if label[:1].isalpha() else f"§{label}"
    return f"{kind} {label}"


def check(root: Path):
    """``(problems, stats)`` for the Markdown files directly under ``root``."""
    root = Path(root)
    defined: dict[tuple[str, str], tuple[str, int]] = {}
    problems: list[str] = []
    references: list[tuple[str, str, str, int]] = []
    count = 0
    for path in sorted(root.glob("*.md")):
        definitions, uses = scan(path)
        if path.name in READER_FILES:
            definitions = []
        for kind, label, line in definitions:
            count += 1
            key = (kind, label)
            if key in defined:
                first_file, first_line = defined[key]
                problems.append(f"{path.name}:{line}: {render(kind, label)} defined twice "
                                f"(first at {first_file}:{first_line})")
            else:
                defined[key] = (path.name, line)
        references += [(path.name, kind, label, line) for kind, label, line in uses]
    for name, kind, label, line in references:
        if kind == "app":          # "App. C.21" may name a heading or a table / figure of the appendix
            found = any((k, label) in defined for k in ("section", "Table", "Fig."))
        else:
            found = (kind, label) in defined
        if not found:
            problems.append(f"{name}:{line}: {render(kind, label)} does not exist")
    key_problems, keys = check_keys(root)
    problems += key_problems
    return problems, {"files": len(list(root.glob("*.md"))), "definitions": count, "references": len(references), "keys": keys}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("directory", type=Path, help="directory with the report's Markdown files")
    parser.add_argument("--index", action="store_true",
                        help="print, for every key of references.md, the files that cite it, and do not check")
    args = parser.parse_args(argv)
    if not args.directory.is_dir():
        print(f"error: {args.directory} is not a directory", file=sys.stderr)
        return 2
    if args.index:
        for key, files in citation_index(args.directory).items():
            print(f"{key}: {', '.join(files) if files else '(not cited)'}")
        return 0
    problems, stats = check(args.directory)
    for problem in problems:
        print(problem)
    print(f"{args.directory}: {stats['files']} files, {stats['definitions']} definitions, "
          f"{stats['references']} references, {stats['keys']} bibliography keys, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
