#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Published CCBlade performance of the IEA 3.4-130-RWT at the rated operating point.

Reads ``data/source/performance/performance_ccblade.dat`` (12 columns: wind speed,
rotor speed, pitch, electrical and aerodynamic power, thrust, torque, flapwise root
moment, then the electrical-power, power, thrust and torque coefficients) and
tabulates the row at the case wind speed.

The published coefficients are normalised with an area that is not stated in the
file; it is recovered here from the row itself (``A = P / (Cp * 0.5 rho V^3)``,
``rho = 1.225``, the AeroDyn value): the effective radius comes out as 64.7801 m, 0.19 %
below the 64.9085 m (along-blade tip radius) the OpenFOAM and OpenFAST references use. The
dimensional power and thrust are therefore also reported as coefficients on the package
area ``pi R^2``, which is the normalisation of ``metrics.json`` and of the CFD output.

    ccblade_rated_row.py [--table FILE] [--speed U] [--json OUT]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
DEFAULT_TABLE = PACKAGE / "data" / "source" / "performance" / "performance_ccblade.dat"
RATED_U = 9.812675420388173
ROTOR_RADIUS = 64.90852112228899
AIR_DENSITY = 1.225
COLUMNS = (
    "wind_speed_ms", "rotor_speed_rpm", "pitch_deg", "electrical_power_w", "aero_power_w",
    "thrust_n", "aero_torque_nm", "root_flap_moment_nm", "cp_electrical", "cp", "ct", "cq",
)


def read_table(path: Path) -> list[dict[str, float]]:
    rows = []
    for line in path.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        values = [float(v) for v in line.split()]
        if len(values) != len(COLUMNS):
            raise ValueError(f"{path}: expected {len(COLUMNS)} columns, got {len(values)}")
        rows.append(dict(zip(COLUMNS, values)))
    return rows


def row_at(rows: list[dict[str, float]], speed: float) -> dict[str, float]:
    return min(rows, key=lambda r: abs(r["wind_speed_ms"] - speed))


def tabulate(row: dict[str, float], radius: float = ROTOR_RADIUS, rho: float = AIR_DENSITY) -> dict:
    """The published row, the area it implies, and the package-area coefficients."""
    u, rpm = row["wind_speed_ms"], row["rotor_speed_rpm"]
    omega = rpm * 2.0 * math.pi / 60.0
    q = 0.5 * rho * u * u
    area_pub = row["aero_power_w"] / (row["cp"] * q * u)
    area_pub_thrust = row["thrust_n"] / (row["ct"] * q)
    area = math.pi * radius ** 2
    return {
        "source": "performance_ccblade.dat (IEA-3.4-130-RWT repository, WISDEM/CCBlade)",
        "wind_speed_ms": u,
        "rotor_speed_rpm": rpm,
        "pitch_deg": row["pitch_deg"],
        "tip_speed_ratio": omega * radius / u,
        "electrical_power_w": row["electrical_power_w"],
        "aero_power_w": row["aero_power_w"],
        "thrust_n": row["thrust_n"],
        "aero_torque_nm": row["aero_torque_nm"],
        "root_flap_moment_nm": row["root_flap_moment_nm"],
        "published": {"cp": row["cp"], "ct": row["ct"], "cq": row["cq"], "cp_electrical": row["cp_electrical"]},
        "published_area_m2": area_pub,
        "published_effective_radius_m": math.sqrt(area_pub / math.pi),
        "published_area_from_thrust_m2": area_pub_thrust,
        "package_radius_m": radius,
        "package_area_m2": area,
        "air_density": rho,
        "on_package_area": {
            "cp": row["aero_power_w"] / (q * u * area),
            "ct": row["thrust_n"] / (q * area),
            "cq": row["aero_torque_nm"] / (q * area * radius),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--table", type=Path, default=DEFAULT_TABLE)
    parser.add_argument("--speed", type=float, default=RATED_U)
    parser.add_argument("--json", type=Path, default=None, help="write the tabulation here")
    args = parser.parse_args(argv)
    result = tabulate(row_at(read_table(args.table), args.speed))
    text = json.dumps(result, indent=2) + "\n"
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(text)
        print(f"wrote {args.json}")
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
