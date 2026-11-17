#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Measure the cosine-kernel deposit weight sum of the asm-mesh blade surface.

Why this exists
---------------
``bladeSurfaceSampler::distributeNodeForce`` (cosine kernel, the default) does

    h_i  = cbrt(V of the cell containing node i)           (refreshNodeH)
    w_c  = phi(dx/h) phi(dy/h) phi(dz/h),  |d| <= 2.5 h    (Eq. 8, per axis)
    ff_c -= F_i * w_c / V_c                                 (Eq. 18)

so the force deposited in the flow is ``F_i * Sum_c w_c``: the weight is neither
multiplied by the cell volume nor renormalised. The cosine kernel is a discrete
partition of unity only on a uniform lattice of spacing h; where the support
crosses a refinement interface ``Sum_c w_c`` departs from 1 (over-deposit when
a coarse node sees fine cells, under-deposit in the opposite case). This tool
measures that ratio per node (deposited / target, target = node force):

    ratio     = Sum_c w_c                     what the code deposits
    ratio_vol = Sum_c w_c V_c / h^3           what an integral-consistent kernel
                                              (f_c = F w_c / h^3) would deposit

It is a measurement, not a fix (odd/tasks/fsi-surface-pressure-forces.md T16).

Inputs (read-only)
------------------
* a case with ``postProcess -func writeCellCentres`` and ``-func writeCellVolumes``
  output (``<time>/C`` and ``<time>/V``, ascii or binary, reconstructed mesh);
* the sampler's node CSV (``writeNodePerf true`` -> ``<name>_nodes.csv``,
  columns ``time,node,x,y,z,...,fx,fy,fz,...,station``).

The containing cell of a node is the one whose axis-aligned bounding box
(from ``CASE/constant/polyMesh``, exact for the graded hex cells) holds the node,
as ``findCell`` does; without a polyMesh the cube of side cbrt(V) around each
centre is used (exact only for cubic cells, not for graded ones). A node that no
box holds falls back to the nearest centre and is counted (``not_contained``).

Usage
-----
    python3 validation/tools/deposit_weight_sum.py CASE nodes.csv [nodes2.csv ...]
        [--time T] [--azimuths 0,90,... --axis X Y Z --origin X Y Z] [--out per_node.csv] [--band N] [--json] [--top N]

Exit codes: 0 ok; 1 case or CSV missing; 2 no cell centres/volumes written;
3 requested time or rows not found.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

#: Kernel half-width in units of h (surfaceSamplerBase::kernel, Eq. 8).
SUPPORT = 2.5
#: Relative cell-size difference above which a candidate marks a size jump (a
#: refinement level changes the size by 2 per axis).
SIZE_JUMP = 0.25


class DepositError(Exception):
    """Typed error carrying the CLI exit code."""

    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


def kernel(r):
    """Cosine kernel of ``surfaceSamplerBase::kernel`` (Eq. 8), vectorised."""
    a = np.abs(np.asarray(r, dtype=float))
    pi = np.pi
    inner = 0.25 + np.sin(pi * (2 * a + 1) / 4) / (2 * pi) - np.sin(pi * (2 * a - 1) / 4) / (2 * pi)
    outer = 0.625 - 0.25 * a - np.sin(pi * (2 * a - 1) / 4) / (2 * pi)
    return np.where(a <= 1.5, inner, np.where(a <= SUPPORT, outer, 0.0))


def read_internal_field(path):
    """Parse the nonuniform ``internalField`` of a volScalar/VectorField (ascii or binary)."""
    raw = Path(path).read_bytes()
    head = raw[: raw.find(b"internalField") + 400] if b"internalField" in raw else raw
    m = re.search(rb"internalField\s+(uniform|nonuniform)\s+(?:List<(\w+)>)?\s*(\d*)", raw)
    if not m or m.group(1) == b"uniform":
        raise DepositError("%s: no nonuniform internalField" % path, 2)
    ncomp = 3 if m.group(2) == b"vector" else 1
    n = int(m.group(3))
    binary = re.search(rb"format\s+binary", raw[: m.start()]) is not None
    start = raw.index(b"(", m.end(3)) + 1
    if binary:
        count = n * ncomp
        arr = np.frombuffer(raw, dtype="<f8", count=count, offset=start)
    else:
        end = raw.index(b"\n)\n", start)
        text = raw[start:end].replace(b"(", b" ").replace(b")", b" ")
        arr = np.fromstring(text, sep=" ")
        if arr.size != n * ncomp:
            raise DepositError("%s: expected %d values, parsed %d" % (path, n * ncomp, arr.size), 2)
    return arr.reshape(n, 3) if ncomp == 3 else arr.copy()


def _list(raw, pos, binary, dtype, ncomp=1):
    """Next ``N ( ... )`` list at or after ``pos``: (flat/(N, ncomp) array, position after it)."""
    m = re.compile(rb"(\d+)\s*\(").search(raw, pos)
    if not m:
        raise DepositError("polyMesh: list not found", 2)
    n = int(m.group(1))
    if binary:
        arr = np.frombuffer(raw, dtype=dtype, count=n * ncomp, offset=m.end())
        end = m.end() + arr.nbytes + 1
    else:
        end = raw.index(b"\n)\n", m.end()) + 3 if n else m.end()
        text = raw[m.end():end - 3].replace(b"(", b" ").replace(b")", b" ")
        arr = np.fromstring(text, dtype=float, sep=" ")
        if dtype.kind == "i":
            arr = arr.astype(np.int64)
    return (arr.reshape(n, ncomp) if ncomp > 1 else arr), end


def _poly_header(raw, path):
    m = re.search(rb'format\s+(\w+);.*?arch\s+"LSB;label=(\d+);scalar=(\d+)"', raw[:1500], re.S)
    if not m:
        raise DepositError("%s: unreadable header" % path, 2)
    return (m.group(1) == b"binary", np.dtype("<i%d" % (int(m.group(2)) // 8)),
            np.dtype("<f%d" % (int(m.group(3)) // 8)))


def read_cell_boxes(poly_dir):
    """Axis-aligned bounding box (lo, hi) of every cell from a polyMesh (ascii or binary).

    Exact for hexahedral cells whatever their grading; a bounding box for
    polyhedral ones.
    """
    poly_dir = Path(poly_dir)
    raws = {}
    for name in ("points", "faces", "owner", "neighbour"):
        f = poly_dir / name
        if not f.is_file():
            raise DepositError("%s: missing" % f, 2)
        raws[name] = f.read_bytes()
    binary, lab, sca = _poly_header(raws["points"], poly_dir / "points")
    points, _ = _list(raws["points"], 0, binary, sca, 3)
    fbin = _poly_header(raws["faces"], poly_dir / "faces")[0]
    if fbin:
        offsets, pos = _list(raws["faces"], 0, True, lab)
        labels, _ = _list(raws["faces"], pos, True, lab)
    else:
        # ascii faceList: N ( 4(a b c d) ... )
        m = re.compile(rb"(\d+)\s*\(").search(raws["faces"], 0)
        nf = int(m.group(1))
        flat = np.fromstring(raws["faces"][m.end():raws["faces"].rindex(b"\n)\n")].replace(b"(", b" ").replace(b")", b" "),
                             dtype=np.int64, sep=" ", count=-1)
        if flat.size == 5 * nf and (flat[::5] == 4).all():
            offsets = np.arange(nf + 1, dtype=np.int64) * 4
            labels = np.delete(flat, np.arange(0, flat.size, 5))
        else:
            offs, labs, i = [0], [], 0
            for _ in range(nf):
                k = int(flat[i])
                labs.append(flat[i + 1:i + 1 + k])
                i += 1 + k
                offs.append(offs[-1] + k)
            offsets, labels = np.array(offs, dtype=np.int64), np.concatenate(labs)
    owner, _ = _list(raws["owner"], 0, _poly_header(raws["owner"], "owner")[0], lab)
    neigh, _ = _list(raws["neighbour"], 0, _poly_header(raws["neighbour"], "neighbour")[0], lab)
    owner, neigh = owner.astype(np.int64), neigh.astype(np.int64)
    labels = labels.astype(np.int64)
    pv = points[labels]
    flo = np.minimum.reduceat(pv, offsets[:-1].astype(np.int64), axis=0)
    fhi = np.maximum.reduceat(pv, offsets[:-1].astype(np.int64), axis=0)
    ncells = int(max(owner.max(), neigh.max() if len(neigh) else -1)) + 1
    idx = np.concatenate([owner, neigh]).astype(np.int64)
    order = np.argsort(idx, kind="stable")
    sidx = idx[order]
    starts = np.flatnonzero(np.r_[True, sidx[1:] != sidx[:-1]])
    lo = np.empty((ncells, 3))
    hi = np.empty((ncells, 3))
    cell_of = sidx[starts]
    lo[cell_of] = np.minimum.reduceat(np.concatenate([flo, flo[: len(neigh)]])[order], starts, axis=0)
    hi[cell_of] = np.maximum.reduceat(np.concatenate([fhi, fhi[: len(neigh)]])[order], starts, axis=0)
    return lo, hi


def find_cell_fields(case):
    """Latest time directory of ``case`` holding both ``C`` and ``V``."""
    case = Path(case)
    best = None
    for d in case.iterdir():
        try:
            t = float(d.name)
        except ValueError:
            continue
        if d.is_dir() and (d / "C").is_file() and (d / "V").is_file() and (best is None or t > best[0]):
            best = (t, d)
    if best is None:
        raise DepositError(
            "%s: no <time>/C and <time>/V (run postProcess -func writeCellCentres -func writeCellVolumes)" % case, 2)
    return best[1]


def read_nodes(path, time=None):
    """Rows of the sampler node CSV at ``time`` (default: the first time written)."""
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise DepositError("%s: no rows" % path, 3)
    times = []
    for r in rows:
        t = float(r["time"])
        if t not in times:
            times.append(t)
    sel = times[0] if time is None else time
    rows = [r for r in rows if abs(float(r["time"]) - sel) <= 1e-9 * max(1.0, abs(sel))]
    if not rows:
        raise DepositError("%s: time %g not found (have %s)" % (path, time, times[:5]), 3)
    pos = np.array([[float(r["x"]), float(r["y"]), float(r["z"])] for r in rows])
    force = (
        np.array([[float(r["fx"]), float(r["fy"]), float(r["fz"])] for r in rows])
        if "fx" in rows[0] else np.ones((len(rows), 3)) / np.sqrt(3.0)
    )
    station = np.array([float(r["station"]) for r in rows]) if "station" in rows[0] else np.zeros(len(rows))
    return sel, pos, force, station


def rotate_about(pos, axis, origin, angle_deg):
    """Right-handed rotation of ``pos`` (N, 3) by ``angle_deg`` about the line through ``origin`` along ``axis``."""
    k = np.asarray(axis, float)
    k = k / np.linalg.norm(k)
    th = np.radians(angle_deg)
    d = np.asarray(pos, float) - np.asarray(origin, float)
    out = d * np.cos(th) + np.cross(k, d) * np.sin(th) + np.outer(d @ k, k) * (1 - np.cos(th))
    return out + np.asarray(origin, float)


_MESH_CACHE = {}


def load_mesh(case, poly=None):
    """Cell centres, volumes and (when a polyMesh is present) cell boxes, cached per process."""
    key = (str(Path(case).resolve()), str(poly))
    if key not in _MESH_CACHE:
        fdir = find_cell_fields(case)
        centres = read_internal_field(fdir / "C")
        vols = read_internal_field(fdir / "V")
        if len(centres) != len(vols):
            raise DepositError("C and V differ in length", 2)
        poly_dir = Path(poly) if poly else Path(case) / "constant" / "polyMesh"
        boxes = None
        if poly_dir.is_dir():
            boxes = read_cell_boxes(poly_dir)
            if len(boxes[0]) != len(centres):
                raise DepositError("polyMesh has %d cells, C has %d" % (len(boxes[0]), len(centres)), 2)
        _MESH_CACHE[key] = (centres, vols, boxes)
    return _MESH_CACHE[key]


def compute(case, nodes_csv, time=None, poly=None, azimuth=None):
    """Per-node deposit weight sums. Returns a dict of numpy arrays.

    ``azimuth = (axis, origin, angle_deg)`` rotates the node positions rigidly
    about that line first (a blade at another rotor azimuth over the same mesh).
    """
    centres, vols, allboxes = load_mesh(case, poly)
    t, pos, force, station = read_nodes(nodes_csv, time)
    if azimuth is not None:
        pos = rotate_about(pos, *azimuth)

    # keep only the cells that can matter: node box + margin of 3 cbrt(Vmax)
    margin = 3.0 * np.cbrt(vols.max())
    lo, hi = pos.min(axis=0) - margin, pos.max(axis=0) + margin
    keep = np.all((centres >= lo) & (centres <= hi), axis=1)
    if not keep.any():
        raise DepositError("no cell centre near the nodes", 3)
    C, V = centres[keep], vols[keep]
    hc = np.cbrt(V)
    boxes = (allboxes[0][keep], allboxes[1][keep]) if allboxes is not None else None
    tree = cKDTree(C, balanced_tree=False, compact_nodes=False)

    nn = len(pos)
    # containing cell: among the centres within the half diagonal of the largest
    # cell (a coarse cell next to a refined region can have many nearer fine
    # centres), the one whose cube of side cbrt(V) holds the node
    reach = (np.linalg.norm(boxes[1] - boxes[0], axis=1).max() if boxes is not None
             else np.sqrt(3.0) * hc.max()) * (1 + 1e-9)
    h = np.empty(nn)
    contained = np.zeros(nn, bool)
    for i in range(nn):
        cand = np.asarray(tree.query_ball_point(pos[i], r=reach), dtype=int)
        if cand.size:
            if boxes is not None:
                tol = 1e-9 * hc[cand, None]
                inside = np.all((pos[i] >= boxes[0][cand] - tol) & (pos[i] <= boxes[1][cand] + tol), axis=1)
            else:
                inside = np.all(np.abs(C[cand] - pos[i]) <= 0.5 * hc[cand, None] * (1 + 1e-9), axis=1)
        if cand.size and inside.any():
            h[i] = hc[cand[np.argmax(inside)]]
            contained[i] = True
        else:
            h[i] = hc[tree.query(pos[i])[1]]

    ratio = np.zeros(nn)
    ratio_vol = np.zeros(nn)
    ncand = np.zeros(nn, int)
    dist_if = np.full(nn, np.nan)
    hmax = np.ones(nn)
    hmin = np.ones(nn)
    for i in range(nn):
        s = SUPPORT * h[i]
        idx = np.asarray(tree.query_ball_point(pos[i], r=s, p=np.inf), dtype=int)
        if idx.size == 0:
            continue
        d = C[idx] - pos[i]
        w = kernel(d[:, 0] / h[i]) * kernel(d[:, 1] / h[i]) * kernel(d[:, 2] / h[i])
        pos_w = w > 0
        ratio[i] = w.sum()
        ratio_vol[i] = (w * V[idx]).sum() / h[i] ** 3
        ncand[i] = int(pos_w.sum())
        rel = hc[idx][pos_w] / h[i]
        hmax[i], hmin[i] = rel.max(), rel.min()
        jump = np.abs(rel - 1.0) > SIZE_JUMP
        if jump.any():
            dist_if[i] = np.sqrt((d[pos_w][jump] ** 2).sum(axis=1)).min() / h[i]
    return {
        "time": t, "azimuth_deg": None if azimuth is None else float(azimuth[2]), "pos": pos, "force": force, "station": station, "h": h,
        "ratio": ratio, "ratio_vol": ratio_vol, "ncand": ncand,
        "contained": contained, "near_interface": ~np.isnan(dist_if),
        "dist_interface_over_h": dist_if, "hmax_over_h": hmax, "hmin_over_h": hmin,
    }


def _q(x):
    return {"min": float(np.min(x)), "median": float(np.median(x)),
            "p95": float(np.percentile(x, 95)), "max": float(np.max(x))}


def _extent(pos):
    if not len(pos):
        return None
    return {"min": [float(v) for v in pos.min(axis=0)], "median": [float(v) for v in np.median(pos, axis=0)],
            "max": [float(v) for v in pos.max(axis=0)]}


def _bands(res, band):
    """Ratio statistics per band of ``band`` of the `station` column (span coordinate, m)."""
    out = []
    st, r = res["station"], res["ratio"]
    for lo in np.arange(np.floor(st.min()), st.max() + band, band):
        m = (st >= lo) & (st < lo + band)
        if m.any():
            out.append({"station_from": float(lo), "station_to": float(lo + band), "n": int(m.sum()),
                        "h_median": float(np.median(res["h"][m])), "min": float(r[m].min()),
                        "median": float(np.median(r[m])), "p95": float(np.percentile(r[m], 95)),
                        "max": float(r[m].max()), "n_gt_1.2": int((r[m] > 1.2).sum()),
                        "n_lt_0.8": int((r[m] < 0.8).sum())})
    return out


def summarise(res, top=10, band=10.0):
    r = res["ratio"]
    fmag = np.linalg.norm(res["force"], axis=1)
    near = res["near_interface"]
    order = np.argsort(-np.abs(r - 1.0))[:top]
    by_station = {}
    stations = np.unique(res["station"])
    for st in stations if len(stations) <= 200 else []:
        m = res["station"] == st
        by_station[float(st)] = {"n": int(m.sum()), "median": float(np.median(r[m])), "max": float(r[m].max()),
                               "min": float(r[m].min())}
    sumF = res["force"].sum(axis=0)
    return {
        "n": int(len(r)),
        "time": res["time"],
        "ratio": _q(r),
        "ratio_vol": _q(res["ratio_vol"]),
        "h": _q(res["h"]),
        "total_deposited_over_target": float((r * fmag).sum() / fmag.sum()) if fmag.sum() > 0 else float("nan"),
        "total_vector_deposited_over_target":
            float(np.linalg.norm((res["force"] * r[:, None]).sum(axis=0)) / np.linalg.norm(sumF))
            if np.linalg.norm(sumF) > 0 else float("nan"),
        "total_vol_deposited_over_target":
            float((res["ratio_vol"] * fmag).sum() / fmag.sum()) if fmag.sum() > 0 else float("nan"),
        "not_contained": int((~res["contained"]).sum()),
        "near_interface": int(near.sum()),
        "ratio_near_interface": _q(r[near]) if near.any() else None,
        "ratio_away_from_interface": _q(r[~near]) if (~near).any() else None,
        "n_ratio_gt_1.2": int((r > 1.2).sum()),
        "n_ratio_lt_0.8": int((r < 0.8).sum()),
        "by_station": by_station,
        "by_band": _bands(res, band),
        "ratio_gt_1.2_extent": _extent(res["pos"][r > 1.2]),
        "ratio_lt_0.8_extent": _extent(res["pos"][r < 0.8]),
        "outliers": [
            {"node": int(i), "x": float(res["pos"][i, 0]), "y": float(res["pos"][i, 1]), "z": float(res["pos"][i, 2]),
             "station": float(res["station"][i]), "h": float(res["h"][i]), "ratio": float(r[i]),
             "ratio_vol": float(res["ratio_vol"][i]),
             "dist_interface_over_h": None if np.isnan(res["dist_interface_over_h"][i])
             else float(res["dist_interface_over_h"][i]),
             "hmax_over_h": float(res["hmax_over_h"][i]), "hmin_over_h": float(res["hmin_over_h"][i])}
            for i in order
        ],
    }


COLUMNS = ["node", "source", "x", "y", "z", "station", "h", "ratio", "ratio_vol", "ncand", "contained",
           "dist_interface_over_h", "hmax_over_h", "hmin_over_h"]


def write_rows(path, results):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for s, res in enumerate(results):
            for i in range(len(res["ratio"])):
                w.writerow([i, s, *("%.9g" % v for v in res["pos"][i]), "%.9g" % res["station"][i],
                            "%.9g" % res["h"][i], "%.9g" % res["ratio"][i], "%.9g" % res["ratio_vol"][i],
                            int(res["ncand"][i]), int(res["contained"][i]),
                            "%.6g" % res["dist_interface_over_h"][i], "%.6g" % res["hmax_over_h"][i],
                            "%.6g" % res["hmin_over_h"][i]])


def _print(s, name):
    f = "min %.3f  median %.3f  p95 %.3f  max %.3f"
    print("== %s: %d nodes at t=%g" % (name, s["n"], s["time"]))
    print("  ratio (deposited/target)  " + f % tuple(s["ratio"][k] for k in ("min", "median", "p95", "max")))
    print("  ratio_vol (w V/h^3)       " + f % tuple(s["ratio_vol"][k] for k in ("min", "median", "p95", "max")))
    print("  h [m]                     " + f % tuple(s["h"][k] for k in ("min", "median", "p95", "max")))
    print("  total deposited/target: %.4f (|F|-weighted)  %.4f (vector)  ratio_vol %.4f"
          % (s["total_deposited_over_target"], s["total_vector_deposited_over_target"],
             s["total_vol_deposited_over_target"]))
    print("  not contained %d; support crosses a size jump: %d; ratio>1.2: %d; ratio<0.8: %d"
          % (s["not_contained"], s["near_interface"], s["n_ratio_gt_1.2"], s["n_ratio_lt_0.8"]))
    for key in ("ratio_near_interface", "ratio_away_from_interface"):
        if s[key]:
            print("  %-26s" % key + f % tuple(s[key][k] for k in ("min", "median", "p95", "max")))
    print("  by band of the node CSV `station` column [span m from surfaceOrigin] (n h_med min median p95 max  n>1.2 n<0.8):")
    for b in s["by_band"]:
        print("    %6.1f-%6.1f %6d %6.2f %6.3f %6.3f %6.3f %6.3f %6d %6d" % (
            b["station_from"], b["station_to"], b["n"], b["h_median"], b["min"], b["median"], b["p95"], b["max"],
            b["n_gt_1.2"], b["n_lt_0.8"]))
    for key in ("ratio_gt_1.2_extent", "ratio_lt_0.8_extent"):
        e = s[key]
        if e:
            print("  %s min/median/max xyz: %s" % (key, " | ".join(
                "%.1f %.1f %.1f" % tuple(e[k]) for k in ("min", "median", "max"))))
    print("  worst nodes (node x y z station h ratio dist_if/h hmax/h hmin/h):")
    for o in s["outliers"]:
        print("    %5d %9.3f %9.3f %9.3f %4d %6.3f %6.3f %s %5.2f %5.2f" % (
            o["node"], o["x"], o["y"], o["z"], o["station"], o["h"], o["ratio"],
            "  none" if o["dist_interface_over_h"] is None else "%6.2f" % o["dist_interface_over_h"],
            o["hmax_over_h"], o["hmin_over_h"]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("case")
    ap.add_argument("nodes", nargs="+")
    ap.add_argument("--time", type=float)
    ap.add_argument("--poly", help="polyMesh directory (default CASE/constant/polyMesh; used for exact cell extents)")
    ap.add_argument("--azimuths", type=lambda v: [float(x) for x in v.split(",")],
                    help="comma-separated angles [deg]: rotate the nodes about --axis/--origin by each (rotor azimuth sweep over the same mesh)")
    ap.add_argument("--axis", type=float, nargs=3, default=(1.0, 0.0, 0.0), metavar=("X", "Y", "Z"))
    ap.add_argument("--origin", type=float, nargs=3, default=(0.0, 0.0, 0.0), metavar=("X", "Y", "Z"))
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--band", type=float, default=10.0, help="width of a band of the `station` column in the spanwise table")
    a = ap.parse_args(argv)
    try:
        if not Path(a.case).is_dir():
            raise DepositError("%s: no such case directory" % a.case, 1)
        for n in a.nodes:
            if not Path(n).is_file():
                raise DepositError("%s: no such file" % n, 1)
        runs = [(n, None if g is None else (tuple(a.axis), tuple(a.origin), g)) for n in a.nodes
                for g in (a.azimuths or [None])]
        results = [compute(a.case, n, a.time, a.poly, az) for n, az in runs]
        names = [n if az is None else "%s @ %g deg" % (n, az[2]) for n, az in runs]
    except DepositError as e:
        print("deposit_weight_sum: %s" % e, file=sys.stderr)
        return e.code
    sums = [dict(summarise(r, a.top, a.band), csv=n, azimuth_deg=r["azimuth_deg"]) for r, n in zip(results, [n for n, _ in runs])]
    if a.out:
        write_rows(a.out, results)
    if a.json:
        print(json.dumps(sums, indent=1))
    else:
        for s, n in zip(sums, names):
            _print(s, n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
