#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Stage the committed IEA 15 MW blade STL into a prepared run directory.

`run_iea15mw_case.sh --model asm-mesh` calls this to copy the committed STL to
``constant/triSurface/iea15mw_blade.stl`` (the case-relative path the
``fvOptions.ASM-MESH`` twin references as ``surfaceGeometry``), verifying the
sha256 against the committed ``geometry/metadata/iea15mw_blade.json``. Staging
keeps a restarted/relocated run self-contained: it resolves the surface inside
its own directory, and a mismatch aborts preparation instead of running with a
stale surface.

The committed STL is in the WindIO case frame (hub centre as origin, +x chord
LE->TE, +y suction, prebend and sweep baked in). The ``fvOptions.ASM-MESH`` twin
reads its surface with ``surfaceFrame bladeRoot`` (the fem-shell / WindIO v2
blade-root frame f: root as origin, +x chord TE->LE), so staging converts it:
f = (-x, y, z - hub radius), a mirror, hence the triangle winding (and the
facet normal) is reversed to keep the normals outward. The conversion was checked
against the fem-shell CLI mesh (``tools/stl_frame_compare.py``: every fem-shell
vertex within 0.15 m of the mapped committed surface, 0.30 m at the tip cap,
i.e. the tessellation of the 1 m fem-shell mesh). The sha256 check is on the
committed (source) file; the printed digest is the source digest.

Usage:
    stage_blade_stl.py --run-dir DIR [--stl PATH] [--metadata PATH]

Exit codes:
    0  the STL was staged and its sha256 matches the metadata
    3  staging failure (missing source/metadata or sha256 mismatch)
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STL = ROOT.parents[1] / "geometry" / "stl" / "iea15mw_blade.stl"
DEFAULT_METADATA = ROOT.parents[1] / "geometry" / "metadata" / "iea15mw_blade.json"
# Case-relative destination: what the ASM-mesh twin references.
STAGED_RELATIVE = Path("constant") / "triSurface" / "iea15mw_blade.stl"
EXIT_STAGING = 3


def _load_hub_radius(geometry_py: Path) -> float:
    spec = importlib.util.spec_from_file_location("_stage_blade_geometry", geometry_py)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return float(module.HUB_RADIUS)


#: Root cap plane (hub radius) of the committed STL; the IEA-22 stager rebinds it.
HUB_RADIUS = _load_hub_radius(ROOT / "tools" / "blade_geometry.py")
#: Tolerance on the root cap plane of the committed STL [m].
ROOT_PLANE_TOL = 1.0e-3


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_triangles(path: Path) -> np.ndarray:
    """(n, 3, 3) float triangle vertices of an ASCII or binary STL."""
    raw = path.read_bytes()
    if raw[:5] == b"solid" and b"facet" in raw[:600]:
        v = np.array(
            re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", raw.decode(errors="ignore")),
            dtype=float,
        )
        return v.reshape(-1, 3, 3)
    n = int.from_bytes(raw[80:84], "little")
    rec = np.frombuffer(
        raw[84 : 84 + 50 * n],
        dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]),
    )
    return rec["v"].astype(float)


def to_blade_root_frame(tris: np.ndarray, hub_radius: float) -> np.ndarray:
    """Case frame -> fem-shell frame f: (-x, y, z - hub radius), winding reversed (a mirror)."""
    out = tris.copy()
    out[:, :, 0] = -out[:, :, 0]
    out[:, :, 2] -= hub_radius
    return out[:, ::-1, :]


def write_binary_stl(path: Path, tris: np.ndarray) -> None:
    """Binary STL with the facet normals recomputed from the winding."""
    tris = tris.astype("<f4")
    nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    length = np.linalg.norm(nrm, axis=1)
    nrm = np.divide(nrm, length[:, None], out=np.zeros_like(nrm), where=length[:, None] > 0)
    rec = np.zeros(
        len(tris), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    )
    rec["n"], rec["v"] = nrm, tris
    with path.open("wb") as stream:
        stream.write(b"blade-root frame f (fem-shell/WindIO v2), staged by stage_blade_stl.py".ljust(80, b" "))
        stream.write(struct.pack("<I", len(tris)))
        stream.write(rec.tobytes())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--stl", type=Path, default=DEFAULT_STL)
    parser.add_argument("--metadata", type=Path, default=DEFAULT_METADATA)
    args = parser.parse_args(argv)

    if not args.stl.is_file():
        print(f"staging failure: blade STL not found: {args.stl}", file=sys.stderr)
        return EXIT_STAGING
    if not args.metadata.is_file():
        print(f"staging failure: metadata not found: {args.metadata}", file=sys.stderr)
        return EXIT_STAGING

    expected = json.loads(args.metadata.read_text(encoding="utf-8")).get("stl_sha256")
    actual = sha256_file(args.stl)
    if not expected or actual != expected:
        print(
            f"staging failure: sha256 mismatch ({actual} != {expected})",
            file=sys.stderr,
        )
        return EXIT_STAGING

    tris = read_triangles(args.stl)
    z_min = float(tris[:, :, 2].min())
    if abs(z_min - HUB_RADIUS) > ROOT_PLANE_TOL:
        print(
            f"staging failure: the STL root plane z={z_min:.4f} is not the hub radius {HUB_RADIUS:.4f}",
            file=sys.stderr,
        )
        return EXIT_STAGING

    destination = args.run_dir / STAGED_RELATIVE
    destination.parent.mkdir(parents=True, exist_ok=True)
    write_binary_stl(destination, to_blade_root_frame(tris, HUB_RADIUS))
    print(actual)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
