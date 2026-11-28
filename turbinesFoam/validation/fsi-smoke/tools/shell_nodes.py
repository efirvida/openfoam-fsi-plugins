#!/usr/bin/env python3
"""Generate a structural node set that is NOT the fluid point cloud.

The real structural solver (shell MITC3/4) owns its own nodes. To exercise the
non-matching coupling path in the smoke test, this tool samples the same
binary STL the actuator surface reads, but at different, coarser locations:

    --mode cluster --cell h   voxel clustering: the vertices falling in each
                              h-sized cell are replaced by their mean. The STL
                              triangles are remapped to the cluster ids
                              (degenerate/duplicate ones dropped), so a real
                              triangle connectivity is available for
                              nearest-projection mappings (--triangles).
    --mode centroids          one node per STL triangle (its centroid); no
                              connectivity.

Usage:
    shell_nodes.py <input.stl> <nodes.dat> [--mode cluster|centroids]
                   [--cell h] [--triangles triangles.dat]

`nodes.dat` is one "x y z" line per node (same format as stl_vertices.py);
`triangles.dat` is one "i j k" line (0-based node ids) per triangle, read by
the dummy solid as the third column of solid-meshes.dat.
"""

from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path


def read_stl_triangles(path: Path):
    """Return a list of triangles, each a tuple of three (x, y, z) vertices."""
    data = Path(path).read_bytes()
    if len(data) < 84:
        raise ValueError(f"{path}: too short to be a binary STL")
    (n_tri,) = struct.unpack_from("<I", data, 80)
    if len(data) != 84 + n_tri * 50:
        raise ValueError(f"{path}: not a binary STL ({n_tri} triangles declared)")
    tris = []
    off = 84
    for _ in range(n_tri):
        off += 12
        tri = []
        for _v in range(3):
            tri.append(struct.unpack_from("<fff", data, off))
            off += 12
        off += 2
        tris.append(tuple(tri))
    return tris


def centroid_nodes(tris):
    """One node per triangle (its centroid). Returns (nodes, [])."""
    nodes = [
        tuple(sum(v[c] for v in t) / 3.0 for c in range(3)) for t in tris
    ]
    return nodes, []


def cluster_nodes(tris, cell: float):
    """Voxel-cluster the triangle vertices. Returns (nodes, triangles)."""
    if cell <= 0.0:
        raise ValueError("cell must be positive")

    def key(v):
        return tuple(int(v[c] // cell) for c in range(3))

    sums: dict[tuple[int, int, int], list[float]] = {}
    seen_vertices: set[tuple[float, float, float]] = set()
    for t in tris:
        for v in t:
            rv = (round(v[0], 6), round(v[1], 6), round(v[2], 6))
            if rv in seen_vertices:
                continue
            seen_vertices.add(rv)
            s = sums.setdefault(key(v), [0.0, 0.0, 0.0, 0.0])
            s[0] += v[0]
            s[1] += v[1]
            s[2] += v[2]
            s[3] += 1.0

    ids = {k: i for i, k in enumerate(sorted(sums))}
    nodes = [
        (sums[k][0] / sums[k][3], sums[k][1] / sums[k][3], sums[k][2] / sums[k][3])
        for k in sorted(sums)
    ]

    conn = []
    seen: set[tuple[int, int, int]] = set()
    for t in tris:
        tri = tuple(ids[key(v)] for v in t)
        if len(set(tri)) != 3:
            continue
        canon = tuple(sorted(tri))
        if canon in seen:
            continue
        seen.add(canon)
        conn.append(tri)
    return nodes, conn


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("stl", type=Path)
    ap.add_argument("nodes", type=Path)
    ap.add_argument("--mode", choices=("cluster", "centroids"), default="cluster")
    ap.add_argument("--cell", type=float, default=None,
                    help="voxel size [m] (required for --mode cluster)")
    ap.add_argument("--triangles", type=Path, default=None,
                    help="also write the node triangle connectivity here")
    args = ap.parse_args(argv[1:])

    if args.mode == "cluster" and (args.cell is None or args.cell <= 0.0):
        ap.error("--mode cluster requires --cell > 0")

    tris = read_stl_triangles(args.stl)
    if args.mode == "cluster":
        nodes, conn = cluster_nodes(tris, args.cell)
    else:
        nodes, conn = centroid_nodes(tris)

    args.nodes.parent.mkdir(parents=True, exist_ok=True)
    with args.nodes.open("w") as fh:
        fh.write(f"# {args.mode} nodes from {args.stl.name}\n")
        for x, y, z in nodes:
            fh.write(f"{x:.8e} {y:.8e} {z:.8e}\n")

    if args.triangles is not None:
        args.triangles.parent.mkdir(parents=True, exist_ok=True)
        with args.triangles.open("w") as fh:
            fh.write(f"# {len(conn)} triangles (0-based node ids)\n")
            for i, j, k in conn:
                fh.write(f"{i} {j} {k}\n")

    print(f"{args.stl}: {len(tris)} triangles -> {len(nodes)} nodes "
          f"({len(conn)} connectivity triangles)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
