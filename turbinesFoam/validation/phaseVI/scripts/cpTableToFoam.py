#!/usr/bin/env python3
"""Convert airfoil_cp_table.py CSV tables to the OpenFOAM `chordwiseCp` dictionary.

odd/tasks/asm-chordwise-pressure.md, T5 (S4, with S2/S3 for the table format).
The dictionary is read by the ASM (`chordwisePressureTable`, actuatorSurfaceElement)
to deposit the element normal force over the chordwise strips following
Cp_lower(x/c) - Cp_upper(x/c) at the element angle of attack.

One CSV per Reynolds number (several CSVs give a multi-Re table, interpolated
in log Re by the solver). Only converged alphas are written, so a gap in the
`alpha` list is a non-converged region the solver will not interpolate across.

The table carries Cp_upper and Cp_lower per alpha (not only their difference), so
`chordwisePressureTable::sideProfileAt` / `cpSides` (FSI surface forces, odd/tasks/
fsi-surface-pressure-forces.md T3) return the pressure of either side at any x/c with the
same interpolation and status rules as the strip weights; `cn_int` and `cp_at` below are
the Python references.

With `--fill-gap DEG` (default 0: off, so existing tables regenerate byte for byte; the
IEA generator `windio_airfoils.py tables` passes 1) a single unconverged alpha row bracketed
by converged rows at most DEG away on each side is interpolated linearly in alpha (the same value the solver would
return at that alpha if the gap limit allowed it) instead of ending `validAlpha`
(fsi-surface-pressure-forces T6b, owner decision L9). The row is listed under the optional
key `interpolatedRows ( (Re alpha) ... );` and in a header comment, and the count is printed;
two adjacent unconverged rows, an unconverged edge row, or neighbours further than the limit
keep the gap. Tables without such a row are written exactly as before.

Format (all keys required except `interpolatedRows`):

    profile  S809;
    x        (0 0.000247 ... 1);          // shared x/c grid, LE (0) to TE (1)
    validAlpha (-5 14);                   // attached range of the shape, deg
    tables
    {
        Re1000000
        {
            Re 1000000;
            alpha   (-5 -4.5 ...);        // increasing, converged only
            cpUpper ( (...nx) (...nx) ... );   // one row per alpha
            cpLower ( (...nx) (...nx) ... );
        }
    }

`validAlpha` defaults to the contiguous converged range from the first alpha up
to the first gap; override with --valid-alpha MIN MAX (inside the table). It is
the caller's statement of where the 2D shape is trusted (attached flow; the
S809 evidence is alpha <= 14 deg, compareChordwiseCp.ATTACHED_ALPHA_MAX).

Usage:
    python3 scripts/cpTableToFoam.py data/airfoil-cp/S809_Re1M_cp.csv \\
        --profile S809 --valid-alpha -5 14 -o data/airfoil-cp/S809_Re1M_cp.foam

Exit codes: 0 written, 2 bad input (missing file, inconsistent x/c grid, grid not
spanning 0..1, --valid-alpha outside the converged table, no converged rows).
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np


class BadInput(Exception):
    """Input missing or unusable; exit code 2."""


def strip_weights(x, dcp, n_strips):
    """Fraction of the integral of dcp(x) over [0, 1] falling in each of n equal strips.

    Piecewise-linear dcp on the grid x (exact integral of that interpolant); the
    fractions sum to 1. Reference for chordwisePressureTable::stripWeights (C++).
    """
    x = np.asarray(x, float)
    dcp = np.asarray(dcp, float)
    edges = np.linspace(0.0, 1.0, n_strips + 1)
    seg = 0.5 * (dcp[1:] + dcp[:-1]) * np.diff(x)
    cum = np.concatenate([[0.0], np.cumsum(seg)])

    def cumulative(b):
        i = int(np.clip(np.searchsorted(x, b, side="right") - 1, 0, len(x) - 2))
        h = b - x[i]
        slope = (dcp[i + 1] - dcp[i]) / (x[i + 1] - x[i])
        return cum[i] + dcp[i] * h + 0.5 * slope * h * h

    c = np.array([cumulative(b) for b in edges])
    total = c[-1]
    if abs(total) < 1e-12:
        raise ValueError("integral of the pressure jump is zero; no shape")
    return np.diff(c) / total


def cn_int(x, cp_upper, cp_lower):
    """Integral over x/c in [0, 1] of Cp_lower - Cp_upper (piecewise linear, trapezoid).

    Reference for chordwisePressureTable::sideProfile::cnInt (C++): the normal-force
    coefficient of a row pair, used to scale the tabulated pressures.
    """
    x = np.asarray(x, float)
    dcp = np.asarray(cp_lower, float) - np.asarray(cp_upper, float)
    return float(np.sum(0.5 * (dcp[1:] + dcp[:-1]) * np.diff(x)))


def cp_at(x, cp, x_query):
    """Piecewise-linear Cp at chord fractions x_query, clamped to [0, 1].

    Reference for chordwisePressureTable::sideProfile::cpUpper / cpLower (C++). The
    rows written by this script carry both sides, so Cp_upper(x/c; alpha, Re) and
    Cp_lower(x/c; alpha, Re) are these rows interpolated linearly in alpha and in log Re
    exactly like the strip weights.
    """
    return np.interp(np.asarray(x_query, float), np.asarray(x, float), np.asarray(cp, float))


def read_table(path):
    """-> (re, x, {alpha: (upper, lower)}) over the converged rows of one CSV."""
    path = Path(path)
    if not path.is_file():
        raise BadInput(f"airfoil Cp table not found: {path}")
    data: dict[float, dict] = {}
    re_value = None
    with open(path, newline="") as handle:
        for row in csv.DictReader(handle):
            if str(row["converged"]).strip() not in ("1", "1.0", "True", "true"):
                continue
            re_row = float(row["re"])
            if re_value is None:
                re_value = re_row
            elif re_row != re_value:
                raise BadInput(f"{path}: several Reynolds numbers in one file")
            entry = data.setdefault(float(row["alpha_deg"]), {"upper": [], "lower": []})
            entry[row["surface"]].append((float(row["x_over_c"]), float(row["cp"])))
    if not data:
        raise BadInput(f"{path}: no converged rows")
    alphas = sorted(data)
    x = np.array(sorted(p[0] for p in data[alphas[0]]["upper"]))
    out = {}
    for alpha in alphas:
        rows = []
        for key in ("upper", "lower"):
            pts = sorted(data[alpha][key])
            if len(pts) != len(x) or not np.allclose([p[0] for p in pts], x):
                raise BadInput(f"{path}: alpha {alpha} {key} x/c grid differs")
            rows.append([p[1] for p in pts])
        out[alpha] = tuple(rows)
    return re_value, x, out


def read_unconverged(path):
    """Set of alphas with at least one non-converged row in one CSV."""
    bad = set()
    with open(Path(path), newline="") as handle:
        for row in csv.DictReader(handle):
            if str(row["converged"]).strip() not in ("1", "1.0", "True", "true"):
                bad.add(float(row["alpha_deg"]))
    return bad


def fill_isolated_gaps(rows, unconverged, max_gap):
    """Interpolate single unconverged rows bracketed within max_gap deg; -> [filled alphas].

    `rows` {alpha: (upper, lower)} (converged only) is extended in place. An alpha is filled
    when it is unconverged, its previous and next table alphas (converged or not) are
    converged, and the distances to both are <= max_gap.
    """
    filled = []
    if not max_gap or max_gap <= 0:
        return filled
    known = sorted(set(rows) | set(unconverged))
    for u in sorted(unconverged):
        if u in rows:
            continue
        i = known.index(u)
        if i == 0 or i == len(known) - 1:
            continue
        lo, hi = known[i - 1], known[i + 1]
        if lo not in rows or hi not in rows:
            continue
        tol = 1e-9
        if u - lo > max_gap + tol or hi - u > max_gap + tol:
            continue
        t = (u - lo) / (hi - lo)
        rows[u] = tuple((1 - t) * np.asarray(rows[lo][k], float) + t * np.asarray(rows[hi][k], float)
                        for k in (0, 1))
        filled.append(u)
    return filled


def contiguous_range(alphas, step_tol=1e-9):
    """(first, last) alpha of the run from alphas[0] with the table's modal step."""
    a = list(alphas)
    if len(a) < 2:
        return a[0], a[0]
    steps = np.diff(a)
    step = float(np.min(steps))
    last = a[0]
    for value in a[1:]:
        if value - last > step * (1 + 1e-6) + step_tol:
            break
        last = value
    return a[0], last


def num(value):
    return f"{value:.8g}"


def build(paths, profile, valid_alpha, fill_gap=None):
    tables = []
    x_ref = None
    interpolated = []
    for path in paths:
        re_value, x, rows = read_table(path)
        for alpha in fill_isolated_gaps(rows, read_unconverged(path), fill_gap):
            interpolated.append((re_value, alpha))
        if x_ref is None:
            x_ref = x
        elif len(x) != len(x_ref) or not np.allclose(x, x_ref):
            raise BadInput(f"{path}: x/c grid differs from {paths[0]}")
        tables.append((re_value, rows))
    if abs(x_ref[0]) > 1e-9 or abs(x_ref[-1] - 1.0) > 1e-9:
        raise BadInput(f"x/c grid must span 0 and 1, got {x_ref[0]:g}..{x_ref[-1]:g}")
    tables.sort(key=lambda t: t[0])
    if len({t[0] for t in tables}) != len(tables):
        raise BadInput("two tables share the same Reynolds number")
    lo_ok = max(min(rows) for _, rows in tables)
    hi_ok = min(max(rows) for _, rows in tables)
    if valid_alpha is None:
        ranges = [contiguous_range(sorted(rows)) for _, rows in tables]
        valid_alpha = (max(r[0] for r in ranges), min(r[1] for r in ranges))
    elif valid_alpha[0] < lo_ok or valid_alpha[1] > hi_ok or valid_alpha[0] > valid_alpha[1]:
        raise BadInput(
            f"--valid-alpha {valid_alpha[0]:g} {valid_alpha[1]:g} is outside the converged "
            f"table range {lo_ok:g}..{hi_ok:g}")

    out = [
        "FoamFile",
        "{",
        "    version     2.0;",
        "    format      ascii;",
        "    class       dictionary;",
        "    object      chordwiseCp;",
        "}",
        "// Generated by scripts/cpTableToFoam.py from " + ", ".join(Path(p).name for p in paths),
        "",
        f"profile {profile};",
        "x (" + " ".join(num(v) for v in x_ref) + ");",
        f"validAlpha ({num(valid_alpha[0])} {num(valid_alpha[1])});",
    ]
    if interpolated:
        out += [
            "// Interpolated unconverged rows (isolated, bracketed within "
            f"{num(fill_gap)} deg): "
            + ", ".join(f"Re{int(round(r))} alpha {num(a)}" for r, a in interpolated),
            "interpolatedRows (" + " ".join(f"({int(round(r))} {num(a)})" for r, a in interpolated) + ");",
        ]
    out += [
        "",
        "tables",
        "{",
    ]
    for re_value, rows in tables:
        alphas = sorted(rows)
        out += [f"    Re{int(round(re_value))}", "    {", f"        Re {num(re_value)};",
                "        alpha (" + " ".join(num(a) for a in alphas) + ");"]
        for key, idx in (("cpUpper", 0), ("cpLower", 1)):
            out += [f"        {key}", "        ("]
            out += ["            (" + " ".join(num(v) for v in rows[a][idx]) + ")" for a in alphas]
            out += ["        );"]
        out += ["    }"]
    out += ["}", ""]
    return "\n".join(out)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", nargs="+", type=Path, help="airfoil_cp_table.py CSV, one per Re")
    parser.add_argument("--profile", default="airfoil", help="profile name written to the file")
    parser.add_argument("--valid-alpha", nargs=2, type=float, metavar=("MIN", "MAX"), default=None)
    parser.add_argument("--fill-gap", type=float, default=0.0, metavar="DEG",
                        help="interpolate a single unconverged row bracketed within DEG on each "
                             "side (default 0: off; the IEA tables use 1)")
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        text = build(args.csv, args.profile, tuple(args.valid_alpha) if args.valid_alpha else None,
                     args.fill_gap)
    except BadInput as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text)
    n_filled = text.count("\n// Interpolated unconverged rows")
    print(f"wrote {args.output}" + (" (interpolated unconverged rows listed in the header)" if n_filled else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
