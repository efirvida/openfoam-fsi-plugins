#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Sanity check of an IEA-3.4 OpenFAST ``metrics.json`` against the published tables.

Two independent references, both from the IEA-3.4-130-RWT repository (copied under
``data/source``):

* ``openfast/IEA-3.4-130-RWT_Cp_Ct_Cq.txt`` (ROSCO tables, 20 pitch x 20 TSR at
  9.863 m/s): interpolated at the case TSR and pitch (cubic spline when SciPy is
  available, bilinear otherwise; the bilinear value is always reported too).
* ``performance/performance_ccblade.dat`` (the CCBlade operating table): the row at the
  case wind speed, with the coefficients on the package area ``pi R^2`` (see
  ``ccblade_rated_row.py``; the published normalisation uses R = 64.78 m).

The tables come from other aerodynamic models (CCBlade/WISDEM), so agreement is a
plausibility check of the setup (units, radius, pitch sign, hub loss), not a
validation, and nothing is tuned towards it.

    rated_table_check.py CASEDIR|metrics.json [--table FILE] [--ccblade FILE | --no-ccblade] [--tolerance 5]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent
sys.path.insert(0, str(HERE))
import ccblade_rated_row as ccblade  # noqa: E402

DEFAULT_TABLE = PACKAGE / "data" / "source" / "openfast" / "IEA-3.4-130-RWT_Cp_Ct_Cq.txt"
SECTIONS = {"cp": "Power coefficient", "ct": "Thrust coefficient", "cq": "Torque coefficient"}


def read_table(path: Path) -> dict:
    """``{pitch: [...], tsr: [...], cp/ct/cq: [[row per TSR]]}`` of a ROSCO performance file."""
    lines = path.read_text().splitlines()
    vectors, key, blocks, current = {}, None, {}, None
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            low = stripped.lower()
            key = "pitch" if "pitch angle vector" in low else "tsr" if "tsr vector" in low else key
            current = next((n for n, title in SECTIONS.items() if title.lower() in low), current if key is None else None)
            if current:
                blocks.setdefault(current, [])
                key = None
            continue
        if not stripped:
            continue
        values = [float(v) for v in stripped.split()]
        if key in ("pitch", "tsr") and key not in vectors:
            vectors[key] = values
        elif current:
            blocks[current].append(values)
    return {**vectors, **blocks}


def bilinear(xs, ys, grid, x, y):
    """``grid[row=y index][col=x index]`` bilinear interpolation (clamped to the table)."""
    def bracket(axis, v):
        v = min(max(v, axis[0]), axis[-1])
        i = max(j for j in range(len(axis) - 1) if axis[j] <= v)
        return i, (v - axis[i]) / (axis[i + 1] - axis[i])
    i, fx = bracket(xs, x)
    j, fy = bracket(ys, y)
    return ((1 - fx) * (1 - fy) * grid[j][i] + fx * (1 - fy) * grid[j][i + 1]
            + (1 - fx) * fy * grid[j + 1][i] + fx * fy * grid[j + 1][i + 1])


def spline(xs, ys, grid, x, y):
    from scipy.interpolate import RectBivariateSpline
    # RectBivariateSpline(x=rows axis, y=cols axis, z[rows][cols])
    return float(RectBivariateSpline(ys, xs, grid, kx=min(3, len(ys) - 1), ky=min(3, len(xs) - 1))(y, x)[0, 0])


def table_values(table: dict, tsr: float, pitch: float) -> dict:
    out = {}
    for name in SECTIONS:
        entry = {"bilinear": bilinear(table["pitch"], table["tsr"], table[name], pitch, tsr)}
        try:
            entry["spline"] = spline(table["pitch"], table["tsr"], table[name], pitch, tsr)
        except ImportError:
            pass
        out[name] = entry
    return out


def ccblade_row(path: Path, speed: float) -> dict:
    """Published CCBlade row at ``speed`` with the coefficients on the package area."""
    result = ccblade.tabulate(ccblade.row_at(ccblade.read_table(path), speed))
    return {"U": result["wind_speed_ms"], "pitch": result["pitch_deg"], **result["on_package_area"],
            "published_cp": result["published"]["cp"], "published_ct": result["published"]["ct"]}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("metrics", type=Path)
    parser.add_argument("--table", type=Path, default=DEFAULT_TABLE)
    parser.add_argument("--ccblade", type=Path, default=ccblade.DEFAULT_TABLE)
    parser.add_argument("--no-ccblade", action="store_true", help="skip the CCBlade operating-table comparison")
    parser.add_argument("--tolerance", type=float, default=5.0, help="plausibility band, percent")
    args = parser.parse_args(argv)
    path = args.metrics / "metrics.json" if args.metrics.is_dir() else args.metrics
    metrics = json.loads(path.read_text())
    values = table_values(read_table(args.table), metrics["tip_speed_ratio"], metrics["pitch"])
    method = "spline" if "spline" in values["cp"] else "bilinear"
    note = ""
    refs = {f"Cp_Ct_Cq.txt ({method})": {n: values[n].get("spline", values[n]["bilinear"]) for n in ("cp", "ct")}}
    if not args.no_ccblade:
        row = ccblade_row(args.ccblade, metrics["U"])
        refs[f"CCBlade row U={row['U']:.4f} pitch={row['pitch']:.3f}"] = {"cp": row["cp"], "ct": row["ct"]}
        note = f"  (CCBlade as published, R = 64.78 m: Cp {row['published_cp']:.5f}  Ct {row['published_ct']:.5f})"
    ok = True
    print(f"case: U {metrics['U']} m/s, {metrics['rpm']} rpm, pitch {metrics['pitch']} deg, TSR {metrics['tip_speed_ratio']:.4f}, "
          f"wake {metrics['wake']}: Cp {metrics['cp']:.5f}  Ct {metrics['ct']:.5f}")
    if note:
        print(note)
    for label, ref in refs.items():
        for name in ("cp", "ct"):
            diff = 100.0 * (metrics[name] - ref[name]) / ref[name]
            flag = "ok" if abs(diff) <= args.tolerance else "OUT"
            ok &= flag == "ok"
            print(f"  vs {label:<44} {name}: {ref[name]:.5f}  diff {diff:+6.2f} %  {flag}")
    print("  bilinear table values:", {n: round(v["bilinear"], 5) for n, v in values.items() if n != "cq"})
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
