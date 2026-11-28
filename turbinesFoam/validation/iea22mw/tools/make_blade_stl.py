#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Loft the IEA 22-280-RWT blade surface STL for the ASM-mesh twin.

odd/tasks/fsi-surface-pressure-forces.md T6c (S1, S3). The ASM-mesh sampler
(``bladeSurfaceSampler``) applies no element pitch, chord or offset to the STL: the
surface must already sit where the elements are. The frame and conventions below
were measured on the committed IEA-15 surface (``geometry/stl/iea15mw_blade.stl``,
exported by AeroElast ``RotorMesh``): section plane ``z = radius_m`` (along-blade
radius, root at HubRad, tip at HubRad + span), pivot at ``(swp_ac_m, crv_ac_m)``
(sweep along x, prebend along y; ``BlCrvAng`` is not applied), the section placed
at ``chord_mount * chord`` from the leading edge, the chord running LE -> TE along
+x rotated counter-clockwise (about +z) by ``twist + collective pitch``
(= ``-pitch`` of the ``elementData`` rows), suction side on +y. Measured on the
IEA-15 STL: chord exact, pivot within 1 mm, chord angle within 0.29 deg of
``-pitch`` (LE -> TE-midpoint bias of the blunt sections). This tool reproduces that
construction for IEA-22 from committed inputs only:

- ``data/iea22mw_blade.csv`` (59 stations: chord, twist, mount, prebend, sweep),
  linearly interpolated in span (10 sections per station segment, every station
  present exactly);
- ``geometry/airfoils/*.csv`` (WindIO airfoil coordinates, normalised, exported by
  ``validation/tools/windio_airfoils.py export``) and ``geometry/airfoil_position.csv``
  (the WindIO airfoil label grid): the section shape at span fraction ``s`` is the
  linear blend of the two neighbouring labelled airfoils (as WindIO and the polars),
  resampled on a common cosine ``x/c`` grid (upper and lower sides separately), so
  thickness, camber and the blunt trailing edge are the yaml ones, never closed.

The surface is closed: a flat fan cap at the root and at the tip.

Usage:
    make_blade_stl.py                      # (re)write STL + metadata
    make_blade_stl.py --check              # verify the committed artefacts, never writes
    make_blade_stl.py --pitch-deg DEG      # another collective pitch (default rated)
    make_blade_stl.py export-inputs YAML   # refresh geometry/airfoils from a WindIO yaml
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import struct
import sys
import tempfile
from pathlib import Path

import numpy as np

TOOLS_DIR = Path(__file__).resolve().parent
PACKAGE = TOOLS_DIR.parent
TURBINESFOAM = PACKAGE.parents[1]
GEOMETRY_INPUTS = PACKAGE / "geometry"
AIRFOIL_DIR = GEOMETRY_INPUTS / "airfoils"
AIRFOIL_POSITION = GEOMETRY_INPUTS / "airfoil_position.csv"
DEFAULT_STL = TURBINESFOAM / "geometry" / "stl" / "iea22mw_blade.stl"
DEFAULT_METADATA = TURBINESFOAM / "geometry" / "metadata" / "iea22mw_blade.json"
WINDIO_TOOL = PACKAGE.parent / "tools" / "windio_airfoils.py"

#: Rated collective pitch of the case (``generate_case.RATED_PITCH_DEG``; a test
#: pins the equality). The section chord angle is ``twist + collective``.
COLLECTIVE_PITCH_DEG = 4.127462
#: Points per side (LE -> TE) on the common cosine grid.
N_CHORDWISE = 51
#: Sections per station segment (59 stations -> 58 segments).
SUBDIVISIONS = 10
HEADER = b"iea22mw_blade ASM-mesh loft (make_blade_stl.py)".ljust(80, b" ")
MIN_TE_GAP = 1e-9


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _blade_geometry():
    return _load("_iea22mw_make_blade_geometry", TOOLS_DIR / "blade_geometry.py")


def safe_name(name: str) -> str:
    import re

    return re.sub(r"[^A-Za-z0-9_.-]", "_", name)


# ------------------------------------------------------------------ inputs
def read_airfoil(path: Path):
    """``surface,x_over_c,z_over_c`` -> (upper, lower) arrays, each LE -> TE."""
    sides = {"upper": [], "lower": []}
    lines = [l for l in path.read_text().splitlines() if l.strip() and not l.startswith("#")]
    for row in csv.DictReader(lines):
        sides[row["surface"]].append((float(row["x_over_c"]), float(row["z_over_c"])))
    return np.array(sides["upper"]), np.array(sides["lower"])


def read_positions(path: Path = AIRFOIL_POSITION):
    lines = [l for l in path.read_text().splitlines() if l.strip() and not l.startswith("#")]
    return [(float(r["span_fraction"]), r["airfoil"]) for r in csv.DictReader(lines)]


def common_grid(n: int = N_CHORDWISE) -> np.ndarray:
    return 0.5 * (1.0 - np.cos(np.pi * np.linspace(0.0, 1.0, n)))


def resampled_airfoils(names, grid: np.ndarray):
    """{label: (zu, zl)} on the common x/c grid; both sides share the LE point."""
    out = {}
    for name in names:
        upper, lower = read_airfoil(AIRFOIL_DIR / f"{safe_name(name)}.csv")
        zu = np.interp(grid, upper[:, 0], upper[:, 1])
        zl = np.interp(grid, lower[:, 0], lower[:, 1])
        zu[0] = zl[0] = 0.5 * (zu[0] + zl[0])
        out[name] = (zu, zl)
    return out


def blend_labels(positions, s: float):
    """(label_a, label_b, weight_b); same rule as ``windio_airfoils.blend``."""
    grid = [p[0] for p in positions]
    i = max(0, min(len(grid) - 2, int(np.searchsorted(grid, s, side="right")) - 1))
    s0, s1 = grid[i], grid[i + 1]
    w = 0.0 if s1 == s0 else min(1.0, max(0.0, (s - s0) / (s1 - s0)))
    la, lb = positions[i][1], positions[i + 1][1]
    return la, lb, (0.0 if la == lb else w)


def input_files() -> list[Path]:
    geometry = _blade_geometry()
    files = [geometry.BLADE_CSV, AIRFOIL_POSITION]
    files += sorted(AIRFOIL_DIR.glob("*.csv"))
    return files


def input_sha256(collective_pitch_deg: float) -> str:
    digest = hashlib.sha256()
    for path in input_files():
        digest.update(path.name.encode() + b"\0" + path.read_bytes())
    block = f"pitch={collective_pitch_deg!r};n_chordwise={N_CHORDWISE};subdivisions={SUBDIVISIONS}"
    digest.update(block.encode())
    return digest.hexdigest()


# -------------------------------------------------------------------- loft
def section_radii(stations: list[dict[str, float]]) -> np.ndarray:
    radii = [stations[0]["radius_m"]]
    for a, b in zip(stations[:-1], stations[1:]):
        radii += list(np.linspace(a["radius_m"], b["radius_m"], SUBDIVISIONS + 1)[1:])
    return np.array(radii)


def section_loops(collective_pitch_deg: float):
    """(radii, loops) with ``loops[k]`` the (M, 3) closed section loop at radii[k].

    Loop: upper LE -> TE (``N_CHORDWISE`` points) then lower TE -> LE without the LE
    point (``N_CHORDWISE - 1`` points); the last point joins back to the LE.
    """
    stations = _blade_geometry().read_geometry()
    radius = np.array([s["radius_m"] for s in stations])
    table = {
        key: np.array([s[key] for s in stations])
        for key in ("chord_m", "twist_deg", "chord_mount", "crv_ac_m", "swp_ac_m")
    }
    positions = read_positions()
    grid = common_grid()
    shapes = resampled_airfoils({label for _, label in positions}, grid)
    radii = section_radii(stations)
    loops = []
    for r in radii:
        chord, twist, mount, crv, swp = (np.interp(r, radius, table[k]) for k in table)
        la, lb, w = blend_labels(positions, (r - radius[0]) / (radius[-1] - radius[0]))
        zu = (1.0 - w) * shapes[la][0] + w * shapes[lb][0]
        zl = (1.0 - w) * shapes[la][1] + w * shapes[lb][1]
        if abs(zu[-1] - zl[-1]) < MIN_TE_GAP:
            raise ValueError(f"closed trailing edge at r = {r:.3f} m (blunt TE expected)")
        x = np.concatenate([grid, grid[-1:0:-1]])
        z = np.concatenate([zu, zl[-1:0:-1]])
        local_x = (x - mount) * chord
        local_y = z * chord
        angle = math.radians(twist + collective_pitch_deg)
        c, s = math.cos(angle), math.sin(angle)
        px = local_x * c - local_y * s + swp
        py = local_x * s + local_y * c + crv
        loops.append(np.column_stack([px, py, np.full_like(px, r)]))
    return radii, loops


def triangulate(loops):
    """Vertices (V, 3) and triangle index array (F, 3), outward, closed by fan caps."""
    n_rings = len(loops)
    m = len(loops[0])
    vertices = [p for loop in loops for p in loop]
    tris = []
    for i in range(n_rings - 1):
        for j in range(m):
            a, b = i * m + j, i * m + (j + 1) % m
            c, d = (i + 1) * m + (j + 1) % m, (i + 1) * m + j
            tris += [(a, b, c), (a, c, d)]
    for ring, flip in ((0, True), (n_rings - 1, False)):
        centre = len(vertices)
        vertices.append(loops[ring].mean(axis=0))
        for j in range(m):
            a, b = ring * m + j, ring * m + (j + 1) % m
            tris.append((centre, b, a) if flip else (centre, a, b))
    vertices = np.array(vertices)
    tris = np.array(tris, dtype=np.int64)
    tri = vertices[tris]
    volume = np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6.0
    if volume < 0.0:
        tris = tris[:, ::-1]
    return vertices, tris


def stl_bytes(vertices: np.ndarray, tris: np.ndarray) -> bytes:
    tri = vertices[tris]
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    length = np.linalg.norm(normal, axis=1, keepdims=True)
    if (length == 0.0).any():
        raise ValueError("degenerate triangle in the loft")
    normal = normal / length
    record = np.zeros(
        len(tris), dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    )
    record["n"] = normal
    record["v"] = tri.reshape(-1, 9)
    return HEADER + struct.pack("<I", len(tris)) + record.tobytes()


def build(stl_path: Path, metadata_path: Path, collective_pitch_deg: float = COLLECTIVE_PITCH_DEG) -> dict:
    radii, loops = section_loops(collective_pitch_deg)
    vertices, tris = triangulate(loops)
    data = stl_bytes(vertices, tris)
    stl_path.parent.mkdir(parents=True, exist_ok=True)
    stl_path.write_bytes(data)
    metadata = {
        "component": "iea22mw_blade",
        "format_version": 1,
        "generator": "turbinesFoam/validation/iea22mw/tools/make_blade_stl.py (structured loft)",
        "input_sha256": input_sha256(collective_pitch_deg),
        "inputs": {
            "blade_csv": "validation/iea22mw/data/iea22mw_blade.csv",
            "airfoils": "validation/iea22mw/geometry/airfoils/*.csv (WindIO IEA-22-280-RWT.yaml, windio_airfoils.py export)",
            "airfoil_position": "validation/iea22mw/geometry/airfoil_position.csv",
            "collective_pitch_deg": collective_pitch_deg,
            "n_chordwise_per_side": N_CHORDWISE,
            "sections_per_segment": SUBDIVISIONS,
        },
        "n_sections": len(radii),
        "n_triangles": int(len(tris)),
        "note": (
            "Blade surface for the ASM-mesh twin (surfaceGeometry). Case frame as the IEA-15 "
            "STL: section plane z = radius (root at HubRad, tip at HubRad + span), pivot at "
            "(swp_ac, crv_ac), chord LE -> TE along +x rotated by twist + collective pitch "
            "(= -pitch of the elementData rows), suction side +y, flat root and tip caps. "
            "BlCrvAng is not applied (as IEA-15). Run at another collective pitch: regenerate."
        ),
        "span_extent_m": [round(float(radii[0]), 6), round(float(radii[-1]), 6)],
        "stl_sha256": hashlib.sha256(data).hexdigest(),
        "units": "m",
    }
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return metadata


def read_vertices(path: Path) -> np.ndarray:
    data = path.read_bytes()
    count = struct.unpack("<I", data[80:84])[0]
    record = np.frombuffer(
        data[84:], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), count=count
    )
    return record["v"].astype(np.float64)


def check(stl: Path, metadata: Path, tolerance: float = 1e-4) -> list[str]:
    """Problems found comparing the committed artefacts with a regeneration."""
    if not stl.is_file() or not metadata.is_file():
        return [f"missing artefact: {stl if not stl.is_file() else metadata}"]
    committed = json.loads(metadata.read_text(encoding="utf-8"))
    problems = []
    actual = hashlib.sha256(stl.read_bytes()).hexdigest()
    if actual != committed.get("stl_sha256"):
        problems.append(f"stl sha256 {actual} != metadata {committed.get('stl_sha256')}")
    pitch = committed["inputs"]["collective_pitch_deg"]
    with tempfile.TemporaryDirectory() as tmp:
        fresh = build(Path(tmp) / "blade.stl", Path(tmp) / "blade.json", pitch)
        new, old = read_vertices(Path(tmp) / "blade.stl"), read_vertices(stl)
    if fresh["input_sha256"] != committed.get("input_sha256"):
        problems.append("input_sha256 differs: the inputs changed, regenerate")
    if new.shape != old.shape or float(np.abs(new - old).max()) > tolerance:
        problems.append("the committed STL differs from the regenerated surface")
    return problems


# ------------------------------------------------------------ input export
def export_inputs(yaml_path: Path) -> int:
    windio = _load("_iea22mw_windio_airfoils", WINDIO_TOOL)
    data = windio.load_windio(yaml_path)
    AIRFOIL_DIR.mkdir(parents=True, exist_ok=True)
    for old in AIRFOIL_DIR.glob("*.csv"):
        old.unlink()
    for airfoil in data["airfoils"]:
        windio.cmd_export_one(airfoil, AIRFOIL_DIR / f"{safe_name(airfoil['name'])}.csv", yaml_path.name)
    span = max(g for g, _ in data["stations"])
    with AIRFOIL_POSITION.open("w", newline="") as stream:
        stream.write(f"# WindIO airfoil label grid of {yaml_path.name} (span fraction of the blade length)\n")
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["span_fraction", "airfoil"])
        for grid, label in data["stations"]:
            writer.writerow([f"{grid / span:.10g}", label])
    print(f"wrote {len(data['airfoils'])} airfoils + airfoil_position.csv to {GEOMETRY_INPUTS}", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=["build", "export-inputs"], default="build")
    parser.add_argument("yaml", nargs="?", type=Path, help="WindIO yaml (export-inputs)")
    parser.add_argument("--check", action="store_true", help="verify the committed artefacts, never writes")
    parser.add_argument("--pitch-deg", type=float, default=COLLECTIVE_PITCH_DEG)
    parser.add_argument("--stl", type=Path, default=DEFAULT_STL)
    parser.add_argument("--metadata", type=Path, default=DEFAULT_METADATA)
    args = parser.parse_args(argv)
    if args.command == "export-inputs":
        if args.yaml is None:
            parser.error("export-inputs needs the WindIO yaml")
        return export_inputs(args.yaml)
    if args.check:
        problems = check(args.stl, args.metadata)
        for problem in problems:
            print(f"stale: {problem}", file=sys.stderr)
        if not problems:
            print("iea22mw_blade: committed STL and metadata match the inputs")
        return 1 if problems else 0
    metadata = build(args.stl, args.metadata, args.pitch_deg)
    print(f"{metadata['n_triangles']} triangles, {metadata['n_sections']} sections, sha256 {metadata['stl_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
