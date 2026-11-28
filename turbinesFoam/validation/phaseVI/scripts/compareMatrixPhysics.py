#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Physics-equality check of the prepared Phase VI matrix cases (check #1).

Per cell (sequence + speed) the prepared ALM, ASM and asm-mesh cases are compared
file by file: system/ (controlDict, fvSchemes, fvSolution, decomposeParDict, ...),
constant/ (physical and turbulence properties), 0/ and 0.org/ (initial and boundary
conditions), mesh identity (constant/polyMesh files hardlinked or byte-equal),
run.json and the installed system/fvOptions. Lines of fvOptions that exist for one
model family only (elementType, nChordwise, surfaceGeometry, anything chordwise,
surface or STL) and the run.json keys that name the model are removed before the
comparison and listed separately.

Across cells, only speed-, TSR-, pitch- and sequence-specific values may differ:
endTime and writeInterval (20 revolutions), uniform inflow values of 0/U, 0/k and
0/omega, freeStreamVelocity, tipSpeedRatio and the blade twist column of
elementData (shifted by the pitch). Everything else must be identical in all cells.

Usage: compareMatrixPhysics.py RUNS_DIR LABEL [--out FILE] [--end-revs 20]
Exit 0 when every cell is SAME and the cross-cell checks pass, 1 otherwise,
2 on unusable input.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path

MODELS = ("alm", "asm", "asm-mesh")
MODEL_ONLY_KEYS = {"elementType", "nChordwise", "surfaceGeometry"}
MODEL_ONLY_PATTERN = re.compile(r"chordwise|surface|stl", re.IGNORECASE)
MODEL_ONLY_RUN_JSON = {"model", "n_chordwise", "staged_stl_sha256"}
VOLATILE_RUN_JSON = {"run_dir", "start_time_utc"}
SPEED_RUN_JSON = {"wind_speed_m_s", "sequence", "pitch_deg"}
MESH_FILES = ("points", "faces", "owner", "neighbour", "boundary")
MODEL_ONLY_DIRS = {"triSurface"}
CASE_RE = re.compile(r"^(asm-mesh|asm|alm)-U(\d+)-coarse(?:-seq([A-Z]))?-(.+)$")
ROW_RE = re.compile(r"^(\s*\()((?:\S+\s+){5})(\S+)(\)\s*)$")


def line_key(line: str) -> str:
    parts = line.split()
    return parts[0] if parts else ""


def is_model_only(line: str) -> bool:
    key = line_key(line)
    return key in MODEL_ONLY_KEYS or bool(MODEL_ONLY_PATTERN.search(key))


def list_files(root: Path) -> dict[str, Path]:
    """Regular files below the case directories that carry physics, keyed by relative path."""
    found: dict[str, Path] = {}
    for top in ("system", "constant", "0", "0.org"):
        base = root / top
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if rel.startswith("constant/polyMesh/"):
                continue
            if rel.startswith("system/fvOptions.") or rel.split("/")[1] in MODEL_ONLY_DIRS:
                continue
            found[rel] = path
    return found


def read_lines(path: Path, strip_model_only: bool) -> tuple[list[str], list[str]]:
    kept: list[str] = []
    removed: list[str] = []
    for line in path.read_text(errors="replace").splitlines():
        if strip_model_only and is_model_only(line):
            removed.append(line.strip())
        else:
            kept.append(line)
    return kept, removed


def load_run_json(path: Path) -> dict:
    return json.loads(path.read_text()) if path.is_file() else {}


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def same_file(a: Path, b: Path) -> bool:
    sa, sb = a.stat(), b.stat()
    if (sa.st_dev, sa.st_ino) == (sb.st_dev, sb.st_ino):
        return True
    return sa.st_size == sb.st_size and digest(a) == digest(b)


def compare_cases(ref: Path, other: Path) -> tuple[list[str], dict[str, list[str]]]:
    """Return (differences, model-only entries of `other`) for one pair of cases."""
    diffs: list[str] = []
    model_only: dict[str, list[str]] = {}
    files_ref, files_other = list_files(ref), list_files(other)
    for rel in sorted(set(files_ref) ^ set(files_other)):
        diffs.append(f"{rel}: present only in {'reference' if rel in files_ref else 'other'}")
    for rel in sorted(set(files_ref) & set(files_other)):
        strip = rel == "system/fvOptions"
        a, _ = read_lines(files_ref[rel], strip)
        b, removed = read_lines(files_other[rel], strip)
        if removed:
            model_only[rel] = removed
        if a != b:
            for line in list(difflib.unified_diff(a, b, "reference", "other", n=0, lineterm=""))[2:]:
                if not line.startswith("@@"):
                    diffs.append(f"{rel}: {line.strip()[:160]}")
    for name in MESH_FILES:
        pa, pb = ref / "constant" / "polyMesh" / name, other / "constant" / "polyMesh" / name
        if not pa.is_file() or not pb.is_file():
            diffs.append(f"mesh {name}: missing")
        elif not same_file(pa, pb):
            diffs.append(f"mesh {name}: differs")
    ja, jb = load_run_json(ref / "run.json"), load_run_json(other / "run.json")
    skip = VOLATILE_RUN_JSON | MODEL_ONLY_RUN_JSON
    for key in sorted((set(ja) | set(jb)) - skip):
        if ja.get(key) != jb.get(key):
            diffs.append(f"run.json {key}: {ja.get(key)!r} != {jb.get(key)!r}")
    model_only["run.json"] = [f"{k}={jb[k]!r}" for k in sorted(MODEL_ONLY_RUN_JSON) if k in jb]
    return diffs, model_only


def first_number(text: str, key: str) -> float | None:
    m = re.search(rf"^\s*{key}\s+(\S+?);", text, re.MULTILINE)
    return float(m.group(1)) if m else None


def inflow(path: Path) -> list[float]:
    """Streamwise component of every non-zero uniform vector (the inflow; walls are zero)."""
    vals = [float(m) for m in re.findall(r"uniform \(\s*(\S+)\s+\S+\s+\S+\s*\)", path.read_text())]
    return [v for v in vals if v != 0.0]


def uniform_scalars(path: Path) -> list[float]:
    vals = [float(m) for m in re.findall(r"uniform\s+([-+0-9.eE]+)\s*;", path.read_text())]
    return [v for v in vals if v != 0.0]


def twist_column(path: Path) -> list[float]:
    values = []
    for line in path.read_text().splitlines():
        m = ROW_RE.match(line)
        if m:
            values.append(float(m.group(3)))
    return values


def normalised(path: Path, rel: str) -> list[str]:
    """File lines with every speed-, TSR- and pitch-dependent value blanked."""
    out = []
    for line in path.read_text(errors="replace").splitlines():
        if rel == "system/controlDict" and line_key(line) in ("endTime", "writeInterval"):
            line = f"{line_key(line)} <speed-dependent>;"
        elif rel in ("0/U", "0/k", "0/omega", "0.org/U", "0.org/k", "0.org/omega"):
            line = re.sub(r"uniform\s+(\([^)]*\)|[-+0-9.eE]+)", "uniform <speed-dependent>", line)
        elif rel == "system/fvOptions":
            if is_model_only(line):
                continue
            if line_key(line) in ("freeStreamVelocity", "tipSpeedRatio"):
                line = f"{line_key(line)} <speed-dependent>;"
            else:
                m = ROW_RE.match(line)
                if m:
                    line = f"{m.group(1)}{m.group(2)}<pitch-dependent>{m.group(4)}"
        out.append(line)
    return out


def cross_cell(cases: dict[tuple[str, str], Path], end_revs: float) -> list[str]:
    """Checks across all prepared cases; returns unexpected differences."""
    problems: list[str] = []
    keys = sorted(cases)
    ref_key = keys[0]
    ref_files = list_files(cases[ref_key])
    ref_norm = {rel: normalised(p, rel) for rel, p in ref_files.items()}
    ref_json = load_run_json(cases[ref_key] / "run.json")
    pitch_by_seq: dict[str, float] = {}
    ref_twist = None
    ratios: dict[str, list[float]] = {"k/U^2": [], "omega/U": []}
    for key in keys:
        cell, model = key
        root = cases[key]
        files = list_files(root)
        if set(files) != set(ref_files):
            problems.append(f"{model} {cell}: file set differs from {ref_key[1]} {ref_key[0]}")
            continue
        for rel in sorted(files):
            n = normalised(files[rel], rel)
            if n != ref_norm[rel]:
                first = next((a, b) for a, b in zip(ref_norm[rel], n) if a != b) if len(n) == len(ref_norm[rel]) else ("<length>", "<length>")
                problems.append(f"{model} {cell} {rel}: non-speed value differs from {ref_key[1]} {ref_key[0]}: {first[0].strip()[:70]!r} vs {first[1].strip()[:70]!r}")
        js = load_run_json(root / "run.json")
        skip = VOLATILE_RUN_JSON | MODEL_ONLY_RUN_JSON | SPEED_RUN_JSON
        for k in sorted((set(js) | set(ref_json)) - skip):
            if js.get(k) != ref_json.get(k):
                problems.append(f"{model} {cell} run.json {k}: {js.get(k)!r} vs {ref_json.get(k)!r}")
        speed = float(js.get("wind_speed_m_s", math.nan))
        fv = (root / "system" / "fvOptions").read_text()
        cd = (root / "system" / "controlDict").read_text()
        tsr, radius = first_number(fv, "tipSpeedRatio"), first_number(fv, "rotorRadius")
        end_time, write_int = first_number(cd, "endTime"), first_number(cd, "writeInterval")
        fs = re.search(r"freeStreamVelocity\s*\(\s*(\S+)\s+\S+\s+\S+\s*\)", fv)
        if fs is None or not math.isclose(float(fs.group(1)), speed, rel_tol=1e-9):
            problems.append(f"{model} {cell}: freeStreamVelocity != run.json speed {speed}")
        for rel in ("0/U", "0.org/U"):
            vals = inflow(root / rel) if (root / rel).is_file() else []
            if any(not math.isclose(v, speed, rel_tol=1e-9) for v in vals) or not vals:
                problems.append(f"{model} {cell} {rel}: inflow values {sorted(set(vals))} != speed {speed}")
        if None in (tsr, radius, end_time, write_int):
            problems.append(f"{model} {cell}: tipSpeedRatio/rotorRadius/endTime/writeInterval not found")
        else:
            revs = end_time * tsr * speed / radius / (2 * math.pi)
            if abs(revs - end_revs) > 0.02:
                problems.append(f"{model} {cell}: endTime covers {revs:.3f} revolutions, expected {end_revs}")
            if not math.isclose(end_time / write_int, 40.0, rel_tol=1e-3):
                problems.append(f"{model} {cell}: endTime/writeInterval = {end_time / write_int:.3f}, expected 40")
        for rel, name, scale in (("0/k", "k/U^2", 2), ("0/omega", "omega/U", 1)):
            vals = uniform_scalars(root / rel) if (root / rel).is_file() else []
            for v in vals:
                ratios[name].append(v / speed ** scale)
        seq = js.get("sequence")
        pitch = js.get("pitch_deg")
        if seq in pitch_by_seq and pitch_by_seq[seq] != pitch:
            problems.append(f"{model} {cell}: pitch_deg {pitch} differs from {pitch_by_seq[seq]} of sequence {seq}")
        pitch_by_seq.setdefault(seq, pitch)
        twist = twist_column(root / "system" / "fvOptions")
        if ref_twist is None:
            ref_twist = (twist, float(pitch))
        elif len(twist) != len(ref_twist[0]):
            problems.append(f"{model} {cell}: elementData rows {len(twist)} != {len(ref_twist[0])}")
        else:
            shift = -(float(pitch) - ref_twist[1])
            bad = [i for i, (a, b) in enumerate(zip(ref_twist[0], twist)) if abs(b - a - shift) > 1e-6]
            if bad:
                problems.append(f"{model} {cell}: twist column is not reference shifted by -(pitch delta) {shift:+.3f} (rows {bad[:5]})")
    for name, vals in ratios.items():
        if vals and max(vals) - min(vals) > 1e-6 * max(abs(v) for v in vals):
            problems.append(f"{name} not constant across cells: min {min(vals):.8g} max {max(vals):.8g}")
    return problems


def discover(runs: Path, label: str) -> dict[tuple[str, str], Path]:
    cases: dict[tuple[str, str], Path] = {}
    for path in sorted(runs.iterdir()):
        m = CASE_RE.match(path.name)
        if not m or m.group(4) != label or not path.is_dir():
            continue
        model, speed, seq = m.group(1), m.group(2), m.group(3) or "H"
        cases[(f"{seq}{speed}", model)] = path
    return cases


def cell_order(cell: str) -> tuple[int, int]:
    return ("SHITUJ".index(cell[0]), int(cell[1:]))


def build_report(runs: Path, label: str, end_revs: float) -> tuple[str, int]:
    cases = discover(runs, label)
    if not cases:
        return f"no cases matching label {label} in {runs}\n", 2
    cells = sorted({c for c, _ in cases}, key=cell_order)
    lines = [f"Phase VI matrix physics check #1: label {label}, {len(cases)} cases, {len(cells)} cells", ""]
    lines.append(f"{'cell':<6} {'models':<20} {'alm vs asm':<11} {'alm vs asm-mesh':<16} verdict")
    detail: list[str] = []
    model_only_seen: dict[str, dict[str, set[str]]] = {}
    counts = {"SAME": 0, "DIFF": 0, "INCOMPLETE": 0}
    per_family: dict[str, int] = {m: 0 for m in MODELS}
    for cell in cells:
        present = [m for m in MODELS if (cell, m) in cases]
        for m in present:
            per_family[m] += 1
        if "alm" not in present:
            counts["INCOMPLETE"] += 1
            lines.append(f"{cell:<6} {','.join(present):<20} {'-':<11} {'-':<16} INCOMPLETE (no alm reference)")
            continue
        cols = {}
        for m in ("asm", "asm-mesh"):
            if m not in present:
                cols[m] = "-"
                continue
            diffs, only = compare_cases(cases[(cell, "alm")], cases[(cell, m)])
            cols[m] = "SAME" if not diffs else "DIFF"
            for rel, entries in only.items():
                model_only_seen.setdefault(m, {}).setdefault(rel, set()).update(entries)
            if diffs:
                detail.append(f"[{cell}] alm vs {m}: {len(diffs)} difference(s)")
                detail.extend(f"    {d}" for d in diffs[:40])
        verdict = "DIFF" if "DIFF" in cols.values() else "SAME"
        counts[verdict] += 1
        lines.append(f"{cell:<6} {','.join(present):<20} {cols['asm']:<11} {cols['asm-mesh']:<16} {verdict}")
    lines += ["", f"Cells: SAME {counts['SAME']}, DIFF {counts['DIFF']}, INCOMPLETE {counts['INCOMPLETE']}; cases per model: "
              + ", ".join(f"{m} {n}" for m, n in per_family.items())]
    if detail:
        lines += ["", "Within-cell differences (alm = reference):"] + detail
    lines += ["", "Model-only entries (excluded from the comparison; asm family only, relative to alm):"]
    if not model_only_seen:
        lines.append("    none")
    for m in sorted(model_only_seen):
        for rel in sorted(model_only_seen[m]):
            for entry in sorted(model_only_seen[m][rel]):
                lines.append(f"    {m} {rel}: {entry[:150]}")
    lines += ["", "Cell-specific values (alm case; the only values allowed to differ between cells):",
              f"    {'cell':<6} {'U [m/s]':>8} {'TSR':>8} {'pitch':>6} {'endTime [s]':>12}"]
    for cell in cells:
        if (cell, "alm") not in cases:
            continue
        root = cases[(cell, "alm")]
        js = load_run_json(root / "run.json")
        fv = (root / "system" / "fvOptions").read_text()
        cd = (root / "system" / "controlDict").read_text()
        lines.append(f"    {cell:<6} {js.get('wind_speed_m_s')!s:>8} {first_number(fv, 'tipSpeedRatio')!s:>8} "
                     f"{js.get('pitch_deg')!s:>6} {first_number(cd, 'endTime')!s:>12}")
    problems = cross_cell(cases, end_revs)
    lines += ["", f"Cross-cell check (only speed/TSR/pitch/sequence-specific values may differ; {end_revs:g} revolutions): "
              + ("PASS" if not problems else f"FAIL ({len(problems)})")]
    lines.extend(f"    {p}" for p in problems[:200])
    bad = counts["DIFF"] or counts["INCOMPLETE"] or problems
    lines += ["", "RESULT: " + ("FAIL" if bad else "PASS")]
    return "\n".join(lines) + "\n", 1 if bad else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("runs", type=Path)
    parser.add_argument("label")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--end-revs", type=float, default=20.0)
    args = parser.parse_args(argv)
    if not args.runs.is_dir():
        print(f"not a directory: {args.runs}", file=sys.stderr)
        return 2
    text, code = build_report(args.runs, args.label, args.end_revs)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
    print(text, end="")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
