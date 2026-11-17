#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Is a blade STL the fem-shell blade-root frame f after a rigid map? (fsi-surface-pressure-forces T15)

Usage: stl_frame_compare.py <reference-f.stl> <other.stl> [--root-offset 3.97] [--mirror-x/--no-mirror-x]

Maps `other` by f = (s*x, y, z - root_offset) with s = -1 (default: the legacy IEA STL is the x-mirror of
frame f with the hub centre as origin) and reports, for every vertex of the reference, the distance to the
nearest vertex of the mapped file (and the reverse), in metres: max, 99th percentile and median. A distance
of the order of the coarser tessellation edge means the same surface; metre-sized values mean another frame.
Reads ASCII and binary STL.
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


def load(path: Path) -> np.ndarray:
    raw = path.read_bytes()
    if raw[:5] == b"solid" and b"facet" in raw[:600]:
        v = np.array(re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", raw.decode(errors="ignore")), float)
    else:
        n = int.from_bytes(raw[80:84], "little")
        rec = np.frombuffer(raw[84:84 + 50 * n], dtype=np.dtype(
            [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
        v = rec["v"].reshape(-1, 3).astype(float)
    return np.unique(v.round(6), axis=0)


def map_to_frame_f(v: np.ndarray, root_offset: float, mirror_x: bool) -> np.ndarray:
    out = v.copy()
    if mirror_x:
        out[:, 0] = -out[:, 0]
    out[:, 2] -= root_offset
    return out


def nearest(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return cKDTree(b).query(a)[0]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("reference", type=Path)
    ap.add_argument("other", type=Path)
    ap.add_argument("--root-offset", type=float, default=3.97)
    ap.add_argument("--mirror-x", action=argparse.BooleanOptionalAction, default=True)
    a = ap.parse_args(argv[1:])
    ref = load(a.reference)
    oth = map_to_frame_f(load(a.other), a.root_offset, a.mirror_x)
    for label, d in (("reference -> other", nearest(ref, oth)), ("other -> reference", nearest(oth, ref))):
        print(f"{label}: max {d.max():.4f}  p99 {np.percentile(d, 99):.4f}  median {np.median(d):.4f} m")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
