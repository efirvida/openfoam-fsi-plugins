#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Extract the UAE6 experimental chordwise pressure-coefficient distributions.

Reads the 22 blade pressure taps at each of the five primary stations
(r/R 0.30/0.47/0.63/0.80/0.95) from the raw Parquet archive and writes the
record-mean Cp and its standard deviation per tap as one long table,
`data/experiment/uae6-archive/chordwise_cp.csv`.

Conventions reused from `extractUAE6Reference.py` / `extractYawPitchReference.py`:
stem grammar (`parse_stem`), the `err == 128` frame mask, 0 deg yaw points only,
one canonical row per (sequence, speed) = lowest repetition (`select_pitch`), the
measured-YAW consistency check, and `.10g` number formatting.

Pressure units. `channels.csv` labels the `P...` channels "Pascal", but the
recorded values are already the dimensionless pressure coefficient (the acquisition
normalised them by the station dynamic pressure `QNORM`): integrating them
reproduces the committed `cn` to ~1e-4 (`--check-cn`), whereas dividing by `QNORM`
again would give Cp ~ 1e-3. The default `--pressure-units cp` therefore uses the
channels as they are; `--pressure-units pascal` divides each frame by that frame's
`QNORM<station>` instead, for archives whose taps are genuinely dimensional.

Tap naming (`channels.csv` description): `Pressure #N, SS% span, XX% upper|lower`,
`... trailing` (x/c = 1) and `... 0% leading` (x/c = 0). The 10 secondary
stations (36/41/52/58/69/74/85/90/92/98 % span, 2 taps each) are excluded.

Usage:

    python3 scripts/extractChordwiseCp.py                  # write the table
    python3 scripts/extractChordwiseCp.py --check-cn 10    # also integral check
    python3 scripts/extractChordwiseCp.py --archive PATH --sequences S H --speeds 7 10
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extractUAE6Reference as extract  # noqa: E402
import extractYawPitchReference as yawpitch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
# The archive is gitignored, so a worktree has none: fall back to the main checkout.
MAIN_CHECKOUT_ARCHIVE = Path(
    "/scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/articles/uae6"
)
DEFAULT_ARCHIVE = (extract.ARCHIVE_DIR if extract.ARCHIVE_DIR.is_dir()
                   else MAIN_CHECKOUT_ARCHIVE)
DEFAULT_OUTPUT = extract.OUT_DIR / "chordwise_cp.csv"
DEFAULT_SEQUENCES = ("S", "H", "T", "U", "J", "I")
DEFAULT_SPEEDS = tuple(range(5, 26))
PRIMARY_SPAN_PCT = {int(prefix): fraction for prefix, fraction in extract.STATIONS}
# Committed spanwise tables the integral is checked against.
CN_TABLES = (
    ROOT / "data" / "experiment" / "sequence_S_spanwise.csv",
    ROOT / "data" / "experiment" / "sequence_H_spanwise.csv",
    ROOT / "data" / "experiment" / "yaw-pitch" / "pitch_spanwise.csv",
)

COLUMNS = (
    "file_name", "sequence", "wind_speed_m_s", "r_over_R", "tap_id", "surface",
    "x_over_c", "cp_mean", "cp_std", "qnorm_pa",
)

DESCRIPTION_RE = re.compile(
    r"^Pressure #(?P<tap>\d+), (?P<span>\d+)% span, "
    r"(?:(?P<x>[\d.]+)% (?P<side>upper|lower)|(?:0% )?(?P<edge>leading|trailing))$"
)


@dataclass(frozen=True)
class Tap:
    channel_id: str
    tap_id: int
    span_pct: int
    surface: str  # upper | lower | leading | trailing
    x_over_c: float


def parse_description(channel_id: str, description: str) -> Tap | None:
    """Decode one channel description, or None when it is not a pressure tap."""
    match = DESCRIPTION_RE.match(description.strip())
    if match is None:
        return None
    if match.group("edge") == "leading":
        surface, x = "leading", 0.0
    elif match.group("edge") == "trailing":
        surface, x = "trailing", 1.0
    else:
        surface, x = match.group("side"), float(match.group("x")) / 100.0
    return Tap(channel_id, int(match.group("tap")), int(match.group("span")), surface, x)


def load_taps(channels_csv: Path) -> list[Tap]:
    """Taps of the five primary stations, ordered (station, tap number)."""
    taps = []
    with channels_csv.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            tap = parse_description(row["channel_id"], row["description"])
            if tap is not None and tap.span_pct in PRIMARY_SPAN_PCT:
                taps.append(tap)
    return sorted(taps, key=lambda t: (t.span_pct, t.tap_id))


def find_parquet(archive: Path, name: str) -> Path | None:
    matches = sorted((archive / "parquet").glob(f"uae6.*.*.{name}.parquet"))
    return matches[0] if len(matches) == 1 else None


def extract_point(archive: Path, name: str, sequence: str, speed: float,
                  taps: list[Tap], units: str = "cp") -> list[dict]:
    """Per-tap record mean/std of Cp for one test point (`err == 128` frames only)."""
    path = find_parquet(archive, name)
    if path is None:
        raise FileNotFoundError(f"{name}: no unique parquet file under {archive}")
    qcols = sorted({f"QNORM{t.span_pct:02d}" for t in taps})
    columns = ["err", "YAW"] + [t.channel_id for t in taps] + qcols
    table = pq.read_table(str(path), columns=columns)
    frames = {c: table.column(c).to_numpy(zero_copy_only=False).astype("float64")
              for c in columns}
    keep = frames["err"] == extract.ERR_BYTE_OK
    if not keep.any():
        raise ValueError(f"{name}: every frame is flagged, nothing to average")
    theta = np.radians(frames["YAW"][keep])
    yaw = float(np.degrees(np.arctan2(np.mean(np.sin(theta)), np.mean(np.cos(theta)))))
    if abs(yaw) > extract.YAW_PARSE_TOLERANCE_DEG:
        raise ValueError(f"{name}: measured YAW {yaw:.3f} deg is not 0 deg")
    rows = []
    for tap in taps:
        qname = f"QNORM{tap.span_pct:02d}"
        q = frames[qname][keep]
        values = frames[tap.channel_id][keep]
        if units == "pascal":
            values = values / q
        rows.append({
            "file_name": name,
            "sequence": sequence,
            "wind_speed_m_s": float(speed),
            "r_over_R": PRIMARY_SPAN_PCT[tap.span_pct],
            "tap_id": tap.tap_id,
            "surface": tap.surface,
            "x_over_c": tap.x_over_c,
            "cp_mean": float(np.mean(values)),
            "cp_std": float(np.std(values)),
            "qnorm_pa": float(np.mean(q)),
        })
    return rows


def select_points(archive: Path, sequences, speeds) -> list[extract.Stem]:
    """Canonical 0 deg stems: lowest repetition per (sequence, speed), sorted."""
    chosen = []
    wanted = {int(s) for s in speeds}
    for sequence in sequences:
        stems = []
        for path in sorted((archive / "parquet").glob(f"uae6.*.*.{sequence.lower()}*.parquet")):
            parsed = extract.parse_stem(path.stem)
            if parsed is not None and parsed.speed in wanted:
                stems.append(parsed)
        chosen += sorted(yawpitch.select_pitch(stems), key=lambda s: s.speed)
    return chosen


def normal_force_integral(rows: list[dict]) -> float:
    """cn = integral over x/c of (Cp_lower - Cp_upper), trapezoids, LE/TE shared."""
    def curve(surface: str) -> tuple[list[float], list[float]]:
        pts = [(r["x_over_c"], r["cp_mean"]) for r in rows
               if r["surface"] in (surface, "leading", "trailing")]
        pts.sort()
        return [p[0] for p in pts], [p[1] for p in pts]

    xl, yl = curve("lower")
    xu, yu = curve("upper")
    return float(np.trapezoid(yl, xl) - np.trapezoid(yu, xu))


def check_cn(rows: list[dict], top: int) -> list[str]:
    """Compare the integral against the committed cn; return a bounded report."""
    reference = {}
    for path in CN_TABLES:
        if path.is_file():
            with path.open(newline="", encoding="utf-8") as handle:
                for r in csv.DictReader(handle):
                    reference.setdefault((r["file_name"], round(float(r["r_over_R"]), 2)),
                                         float(r["cn"]))
    groups: dict[tuple, list[dict]] = {}
    for r in rows:
        groups.setdefault((r["file_name"], round(r["r_over_R"], 2)), []).append(r)
    diffs = []
    for key, taps in groups.items():
        if key in reference:
            integral = normal_force_integral(taps)
            diffs.append((abs(integral - reference[key]), key, integral, reference[key]))
    if not diffs:
        return ["integral check: no committed cn row matches the extracted points"]
    diffs.sort(reverse=True)
    values = np.array([d[0] for d in diffs])
    lines = [f"integral check: {len(diffs)} station rows compared, "
             f"max |dcn| = {values.max():.3e}, median = {np.median(values):.3e}, "
             f"rows > 1e-3: {int((values > 1e-3).sum())}",
             "file_name  r/R   cn_integral  cn_committed  |diff|"]
    lines += [f"{k[0]:9s}  {k[1]:.2f}  {i: .5f}  {c: .5f}  {d:.3e}"
              for d, k, i, c in diffs[:top]]
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--archive", type=Path, default=DEFAULT_ARCHIVE,
                        help="raw archive directory (channels.csv + parquet/)")
    parser.add_argument("--sequences", nargs="+", default=list(DEFAULT_SEQUENCES))
    parser.add_argument("--speeds", nargs="+", type=int, default=list(DEFAULT_SPEEDS))
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--pressure-units", choices=("cp", "pascal"), default="cp")
    parser.add_argument("--check-cn", type=int, metavar="N", default=0,
                        help="print the N worst integral-vs-committed-cn rows")
    args = parser.parse_args(argv)

    if not (args.archive / "channels.csv").is_file() or not (args.archive / "parquet").is_dir():
        print(f"archive not found: {args.archive}", file=sys.stderr)
        return 2
    taps = load_taps(args.archive / "channels.csv")
    rows: list[dict] = []
    for stem in select_points(args.archive, [s.upper() for s in args.sequences], args.speeds):
        try:
            rows += extract_point(args.archive, stem.name, stem.sequence.upper(),
                                  stem.speed, taps, args.pressure_units)
        except (ValueError, KeyError, FileNotFoundError) as exc:
            print(f"skipped {stem.name}: {exc}", file=sys.stderr)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(extract.write_table(COLUMNS, rows), encoding="utf-8")
    print(f"wrote {args.output} ({len(rows)} rows, {len(rows) // max(len(taps), 1)} points)")
    if args.check_cn:
        print("\n".join(check_cn(rows, args.check_cn)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
