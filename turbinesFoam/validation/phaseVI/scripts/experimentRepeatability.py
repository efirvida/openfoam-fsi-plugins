#!/usr/bin/env python3
"""Repeatability of the UAE6 experiment: file-to-file and azimuthal scatter.

Evidence-register section 4, P2.8. The experimental reference in the comparison
is one number per test point, yet NREL measured several points more than once
(`h0700000` vs `h0700001`). This script turns those repeated files into the
experimental repeatability that P2.9 adds in quadrature to the numerical
uncertainty, and reports which test points were measured only once.

A *group* is (sequence, nominal wind speed, signed yaw angle): the stems that
`extractUAE6Reference.parse_stem` decodes to the same triple, differing only in
the repetition digit. NREL/TP-500-29955 (Table C-7) lists `h0700000`, `h0700001`,
`h07m0000` and `h07m0001` together in the 0 deg column: `M000` is "negative zero
yaw", the same flow condition, so all four are repeats of one point (an `m` file
is never pooled with a non-zero angle, because the angle carries the sign).
Stems that are not fixed-yaw points (yaw sweeps, pitch
variants) are listed, not grouped.

Two independent statistics, both computed from the raw frames (frames whose
error byte is not 128 are masked, as in the extractor):

(a) file to file. Each file is reduced to its mean per quantity; for a group
    of n >= 2 files the sample standard deviation (ddof = 1) of those means is
    divided by the group mean. With n = 2 that is |a - b| / sqrt(2) / mean.
    The headline number is `std_frac`, the pooled (degrees-of-freedom weighted)
    value over the 0 deg groups of a speed.

(b) azimuthal, inside a file. Frames are binned by the blade-3 azimuth `B3AZI`
    in `--azimuth-bins` equal sectors; the standard deviation of the sector
    means divided by the file mean is the once-per-revolution load excursion
    that a rotor-averaged number hides. It is a property of one file, so it is
    averaged over the files of the group.

Quantities: power `ROTPOW`, torque `LSSTQCOR` (the power is derived from it, so
the two scatter alike) and `EAEROTQ`, thrust `EAEROTH`, and CN/CT at the five
instrumented stations. `VTUN` and `RPM` are reported as covariates so a power
scatter can be attributed to the tunnel setting rather than to the rotor.

Usage:

    python3 scripts/experimentRepeatability.py            # write the CSVs
    python3 scripts/experimentRepeatability.py --print    # also print headline
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

SCRIPTS_DIR = Path(__file__).resolve().parent
ROOT = SCRIPTS_DIR.parent
DEFAULT_ARCHIVE = ROOT.parents[1] / "articles" / "uae6"
DEFAULT_OUT = ROOT / "data" / "experiment"

AZIMUTH_CHANNEL = "B3AZI"
DEFAULT_AZIMUTH_BINS = 36
# A sector holding fewer frames than this is too noisy to be part of a spread.
MIN_FRAMES_PER_BIN = 20

SCALAR_QUANTITIES = (
    ("power_kw", "ROTPOW"),
    ("torque_nm", "LSSTQCOR"),
    ("torque_aero_nm", "EAEROTQ"),
    ("thrust_n", "EAEROTH"),
)
COVARIATES = (("vtun_mps", "VTUN"), ("rpm", "RPM"))


def _load_extractor():
    path = SCRIPTS_DIR / "extractUAE6Reference.py"
    spec = importlib.util.spec_from_file_location("extractUAE6Reference", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("extractUAE6Reference", module)
    spec.loader.exec_module(module)
    return module


EXTRACTOR = _load_extractor()
ERR_BYTE_OK = EXTRACTOR.ERR_BYTE_OK
STATIONS = EXTRACTOR.STATIONS


def quantity_channels() -> dict[str, str]:
    """Report name -> archive channel, in report order."""
    channels = dict(SCALAR_QUANTITIES)
    for prefix, _ in STATIONS:
        channels[f"cn{prefix}"] = f"CN{prefix}"
        channels[f"ct{prefix}"] = f"CT{prefix}"
    channels.update(COVARIATES)
    return channels


def azimuthal_spread(
    values: np.ndarray, azimuth_deg: np.ndarray, bins: int
) -> float:
    """Standard deviation of the per-sector means of one channel, absolute.

    `values` and `azimuth_deg` are already masked. Sectors with too few frames
    are dropped; fewer than 3 usable sectors gives NaN.
    """
    sector = np.floor((np.asarray(azimuth_deg, dtype="float64") % 360.0) / (360.0 / bins))
    sector = np.clip(sector.astype(int), 0, bins - 1)
    counts = np.bincount(sector, minlength=bins)
    sums = np.bincount(sector, weights=values.astype("float64"), minlength=bins)
    usable = counts >= MIN_FRAMES_PER_BIN
    if int(usable.sum()) < 3:
        return float("nan")
    return float(np.std(sums[usable] / counts[usable]))


def _fraction(numerator: float, mean: float) -> float:
    if not math.isfinite(numerator) or abs(mean) < 1e-12:
        return float("nan")
    return numerator / abs(mean)


def file_statistics(frames: dict[str, np.ndarray], bins: int) -> dict[str, dict]:
    """Mean and azimuthal spread of every quantity of one file.

    `frames` maps archive channel names (plus `err` and the azimuth channel) to
    full-length arrays. Returns {quantity: {"mean", "azimuthal_std"}}.
    """
    keep = frames["err"] == ERR_BYTE_OK
    if not keep.any():
        raise ValueError("every frame is flagged, nothing to average")
    azimuth = frames[AZIMUTH_CHANNEL][keep]
    out = {}
    for name, channel in quantity_channels().items():
        values = frames[channel][keep].astype("float64")
        out[name] = {
            "mean": float(np.mean(values)),
            "azimuthal_std": azimuthal_spread(values, azimuth, bins),
        }
    return out


def read_file_statistics(parquet: Path, bins: int) -> dict[str, dict]:
    columns = ["err", AZIMUTH_CHANNEL] + sorted(set(quantity_channels().values()))
    table = pq.read_table(str(parquet), columns=columns)
    frames = {n: table.column(n).to_numpy(zero_copy_only=False) for n in columns}
    return file_statistics(frames, bins)


def group_statistics(files: list[dict[str, dict]]) -> dict[str, dict]:
    """File-to-file scatter of one group from its per-file statistics.

    Needs at least two files. `std_frac` is the sample std of the file means
    over the group mean; `range_frac` is (max - min) over the mean;
    `azimuthal_std_frac` is the file-averaged sector spread over the file mean.
    """
    if len(files) < 2:
        raise ValueError("a repeatability needs at least two files")
    out = {}
    for name in files[0]:
        means = np.array([f[name]["mean"] for f in files])
        mean = float(np.mean(means))
        std = float(np.std(means, ddof=1))
        azimuth = [
            _fraction(f[name]["azimuthal_std"], f[name]["mean"]) for f in files
        ]
        out[name] = {
            "mean": mean,
            "std": std,
            "std_frac": _fraction(std, mean),
            "range_frac": _fraction(float(means.max() - means.min()), mean),
            "azimuthal_std_frac": float(np.nanmean(azimuth))
            if not all(math.isnan(a) for a in azimuth)
            else float("nan"),
        }
    return out


def pooled_std_frac(rows: list[dict]) -> float:
    """Degrees-of-freedom weighted RMS of `std_frac` over group rows."""
    num = den = 0.0
    for row in rows:
        frac = row["std_frac"]
        dof = row["n_files"] - 1
        if math.isfinite(frac) and dof > 0:
            num += dof * frac * frac
            den += dof
    return math.sqrt(num / den) if den else float("nan")


def collect_groups(archive: Path):
    """Group parquet stems by (sequence, speed, yaw); return groups + skipped."""
    groups: dict[tuple, list] = defaultdict(list)
    skipped = []
    for parquet in sorted((archive / "parquet").glob("*.parquet")):
        stem = EXTRACTOR.parse_stem(parquet.stem)
        if stem is None:
            skipped.append(parquet.stem)
            continue
        groups[(stem.sequence.upper(), stem.speed, stem.yaw_deg)].append((stem, parquet))
    return groups, skipped


def compute(archive: Path, bins: int):
    """Return (replicated rows, unreplicated rows, skipped stems)."""
    groups, skipped = collect_groups(archive)
    replicated, single = [], []
    for key in sorted(groups):
        sequence, speed, yaw = key
        members = sorted(groups[key], key=lambda m: m[0].repetition)
        if len(members) < 2:
            single.append(
                {
                    "sequence": sequence,
                    "wind_speed_m_s": speed,
                    "yaw_deg": yaw,
                    "stem": members[0][0].name,
                }
            )
            continue
        stats = group_statistics(
            [read_file_statistics(path, bins) for _, path in members]
        )
        files = ";".join(s.name for s, _ in members)
        for quantity, values in stats.items():
            replicated.append(
                {
                    "sequence": sequence,
                    "wind_speed_m_s": speed,
                    "yaw_deg": yaw,
                    "n_files": len(members),
                    "files": files,
                    "quantity": quantity,
                    **values,
                }
            )
    return replicated, single, skipped


GROUP_COLUMNS = (
    "sequence", "wind_speed_m_s", "yaw_deg", "n_files", "files", "quantity",
    "mean", "std", "std_frac", "range_frac", "azimuthal_std_frac",
)
SUMMARY_COLUMNS = (
    "sequence", "wind_speed_m_s", "quantity", "n_groups", "n_dof",
    "std_frac_pooled", "azimuthal_std_frac_mean",
)
UNREPLICATED_COLUMNS = ("sequence", "wind_speed_m_s", "yaw_deg", "stem")


def summarise(rows: list[dict]) -> list[dict]:
    """Pool the 0 deg groups (both `0000` and `m000`) per (sequence, speed, quantity),
    then per sequence. CT crosses zero at high speed, so a CT fraction (and the
    `all` pool of it) is only meaningful where the mean is far from zero."""
    buckets: dict[tuple, list] = defaultdict(list)
    for row in rows:
        if row["yaw_deg"] != 0:
            continue
        buckets[(row["sequence"], row["wind_speed_m_s"], row["quantity"])].append(row)
        buckets[(row["sequence"], "all", row["quantity"])].append(row)
    out = []
    for (sequence, speed, quantity), members in sorted(
        buckets.items(), key=lambda kv: (kv[0][0], str(kv[0][1]) == "all", kv[0][1] if kv[0][1] != "all" else 0, kv[0][2])
    ):
        azimuth = [m["azimuthal_std_frac"] for m in members if math.isfinite(m["azimuthal_std_frac"])]
        out.append(
            {
                "sequence": sequence,
                "wind_speed_m_s": speed,
                "quantity": quantity,
                "n_groups": len(members),
                "n_dof": sum(m["n_files"] - 1 for m in members),
                "std_frac_pooled": pooled_std_frac(members),
                "azimuthal_std_frac_mean": float(np.mean(azimuth)) if azimuth else float("nan"),
            }
        )
    return out


def _fmt(value: object) -> str:
    return f"{value:.6g}" if isinstance(value, float) else str(value)


def write_csv(path: Path, columns: tuple[str, ...], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        stream.write(",".join(columns) + "\n")
        for row in rows:
            stream.write(",".join(_fmt(row[c]) for c in columns) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--azimuth-bins", type=int, default=DEFAULT_AZIMUTH_BINS)
    parser.add_argument("--print", action="store_true", dest="show")
    args = parser.parse_args(argv)

    rows, single, skipped = compute(args.archive, args.azimuth_bins)
    summary = summarise(rows)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.out_dir / "experimentRepeatability_groups.csv", GROUP_COLUMNS, rows)
    write_csv(args.out_dir / "experimentRepeatability_summary.csv", SUMMARY_COLUMNS, summary)
    write_csv(args.out_dir / "experimentRepeatability_unreplicated.csv", UNREPLICATED_COLUMNS, single)
    n_groups = len({(r["sequence"], r["wind_speed_m_s"], r["yaw_deg"]) for r in rows})
    print(
        f"{n_groups} replicated groups, {len(single)} single-file groups, "
        f"{len(skipped)} non-fixed-yaw stems skipped -> {args.out_dir}"
    )
    if args.show:
        for row in summary:
            if row["sequence"] == "H" and row["wind_speed_m_s"] in (7, 10, "all"):
                print(
                    f"{row['sequence']} U={row['wind_speed_m_s']!s:>3} {row['quantity']:<15} "
                    f"std/mean={row['std_frac_pooled']:.4f} azim={row['azimuthal_std_frac_mean']:.4f} "
                    f"(groups={row['n_groups']}, dof={row['n_dof']})"
                )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
