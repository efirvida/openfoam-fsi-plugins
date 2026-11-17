"""Tests for validation/tools/deposit_weight_sum.py (odd/tasks/fsi-surface-pressure-forces.md T16).

Synthetic cases: a uniform lattice (Sum w = 1 exactly, the cosine kernel is a
discrete partition of unity) and a two-level refinement interface (separable,
so the expected value is an independent 1-D sum).
"""
import hashlib
import importlib.util
import json
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent / "deposit_weight_sum.py"


def _load():
    spec = importlib.util.spec_from_file_location("deposit_weight_sum", TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["deposit_weight_sum"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def dws():
    return _load()


def phi1(r):
    """Independent scalar transcription of the Yang-Sotiropoulos Eq. 8 kernel."""
    a = abs(r)
    if a <= 1.5:
        return 0.25 + np.sin(np.pi * (2 * a + 1) / 4) / (2 * np.pi) - np.sin(np.pi * (2 * a - 1) / 4) / (2 * np.pi)
    if a <= 2.5:
        return 0.625 - 0.25 * a - np.sin(np.pi * (2 * a - 1) / 4) / (2 * np.pi)
    return 0.0


def _axis(x0, x1, dx):
    n = int(round((x1 - x0) / dx))
    return x0 + (np.arange(n) + 0.5) * dx


def lattice(xs, ys, zs):
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    return np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])


def write_field(path, name, arr, binary=False):
    arr = np.asarray(arr, dtype=float)
    cls = "volVectorField" if arr.ndim == 2 else "volScalarField"
    typ = "vector" if arr.ndim == 2 else "scalar"
    fmt = "binary" if binary else "ascii"
    head = (
        "FoamFile\n{\n    version 2.0;\n    format %s;\n"
        "    arch \"LSB;label=32;scalar=64\";\n    class %s;\n    object %s;\n}\n\n"
        "dimensions [0 0 0 0 0 0 0];\n\ninternalField nonuniform List<%s>\n%d\n(\n" % (fmt, cls, name, typ, len(arr))
    )
    if binary:
        head = head[:-1]  # OpenFOAM binary lists have no newline after "("
    with open(path, "wb") as f:
        f.write(head.encode())
        if binary:
            f.write(arr.astype("<f8").tobytes())
        else:
            for row in arr:
                if arr.ndim == 2:
                    f.write(("(%.17g %.17g %.17g)\n" % tuple(row)).encode())
                else:
                    f.write(("%.17g\n" % row).encode())
        f.write(b")\n;\n\nboundaryField\n{\n}\n")


def write_case(root, centres, vols, binary=False):
    root.mkdir(parents=True, exist_ok=True)
    t = root / "0"
    t.mkdir(exist_ok=True)
    write_field(t / "C", "C", centres, binary)
    write_field(t / "V", "V", vols, binary)
    return root


def write_nodes(path, pos, forces=None, stations=None, times=(0.1,)):
    with open(path, "w") as f:
        f.write("time,node,x,y,z,nx,ny,nz,fx,fy,fz,area,station,chord_fraction\n")
        for t in times:
            for i, p in enumerate(pos):
                fx = (1.0, 0, 0) if forces is None else forces[i]
                st = 0 if stations is None else stations[i]
                f.write("%g,%d,%.12g,%.12g,%.12g,0,0,1,%.12g,%.12g,%.12g,1,%d,0.5\n" % ((t, i) + tuple(p) + tuple(fx) + (st,)))


def graded(xe, ye, ze):
    """Cell centres/volumes (x-major cell order) and the point/face/cell topology of a structured grid."""
    nx, ny, nz = len(xe) - 1, len(ye) - 1, len(ze) - 1
    cid = lambda i, j, k: (i * ny + j) * nz + k
    pid = lambda i, j, k: (i * (ny + 1) + j) * (nz + 1) + k
    pts = np.array([[xe[i], ye[j], ze[k]] for i in range(nx + 1) for j in range(ny + 1) for k in range(nz + 1)])
    c = np.array([[(xe[i] + xe[i + 1]) / 2, (ye[j] + ye[j + 1]) / 2, (ze[k] + ze[k + 1]) / 2]
                  for i in range(nx) for j in range(ny) for k in range(nz)])
    v = np.array([(xe[i + 1] - xe[i]) * (ye[j + 1] - ye[j]) * (ze[k + 1] - ze[k])
                  for i in range(nx) for j in range(ny) for k in range(nz)])
    faces = {}
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                q = lambda a, b, c_: pid(i + a, j + b, k + c_)
                for f in ((q(0, 0, 0), q(0, 1, 0), q(0, 1, 1), q(0, 0, 1)), (q(1, 0, 0), q(1, 1, 0), q(1, 1, 1), q(1, 0, 1)),
                          (q(0, 0, 0), q(1, 0, 0), q(1, 0, 1), q(0, 0, 1)), (q(0, 1, 0), q(1, 1, 0), q(1, 1, 1), q(0, 1, 1)),
                          (q(0, 0, 0), q(1, 0, 0), q(1, 1, 0), q(0, 1, 0)), (q(0, 0, 1), q(1, 0, 1), q(1, 1, 1), q(0, 1, 1))):
                    faces.setdefault(tuple(sorted(f)), []).append((f, cid(i, j, k)))
    return pts, c, v, list(faces.values())


def write_polymesh(poly, xe, ye, ze, binary=True, label=64):
    pts, c, v, flist = graded(xe, ye, ze)
    internal = [f for f in flist if len(f) == 2]
    boundary = [f for f in flist if len(f) == 1]
    ordered = internal + boundary
    poly.mkdir(parents=True, exist_ok=True)
    lt = "<i%d" % (label // 8)

    def head(cls):
        return ('FoamFile\n{\n    version 2.0;\n    format %s;\n    arch "LSB;label=%d;scalar=64";\n'
                "    class %s;\n    object x;\n}\n\n" % ("binary" if binary else "ascii", label, cls))

    def put(name, cls, n, payload_bin, payload_txt):
        with open(poly / name, "wb") as f:
            f.write(head(cls).encode())
            f.write(("%d\n(" % n).encode() if binary else ("%d\n(\n" % n).encode())
            f.write(payload_bin if binary else payload_txt.encode())
            f.write(b")\n" if binary else b")\n")

    put("points", "vectorField", len(pts), pts.astype("<f8").tobytes(),
        "".join("(%.17g %.17g %.17g)\n" % tuple(p) for p in pts))
    own = np.array([e[0][1] for e in ordered], dtype=lt)
    nb = np.array([e[1][1] for e in internal], dtype=lt)
    put("owner", "labelList", len(own), own.tobytes(), "".join("%d\n" % x for x in own))
    put("neighbour", "labelList", len(nb), nb.tobytes(), "".join("%d\n" % x for x in nb))
    fl = [e[0][0] for e in ordered]
    if binary:
        offs = np.arange(len(fl) + 1, dtype=lt) * 4
        labs = np.array([x for f in fl for x in f], dtype=lt)
        with open(poly / "faces", "wb") as f:
            f.write(head("faceCompactList").encode())
            f.write(("%d\n(" % len(offs)).encode() + offs.tobytes() + b")\n\n")
            f.write(("%d\n(" % len(labs)).encode() + labs.tobytes() + b")\n")
    else:
        put("faces", "faceList", len(fl), b"", "".join("4(%d %d %d %d)\n" % tuple(f) for f in fl))
    return c, v


@pytest.mark.parametrize("binary,label", [(True, 64), (True, 32), (False, 64)])
def test_cell_boxes_from_polymesh(dws, tmp_path, binary, label):
    xe, ye, ze = np.array([0, 2, 4, 4.5, 5.0]), np.array([0, 1, 3]), np.array([0, 0.5, 1.5])
    c, v = write_polymesh(tmp_path / "pm", xe, ye, ze, binary, label)
    lo, hi = dws.read_cell_boxes(tmp_path / "pm")
    np.testing.assert_allclose((lo + hi) / 2, c)
    np.testing.assert_allclose(np.prod(hi - lo, axis=1), v)


def test_graded_mesh_containing_cell_needs_polymesh(dws, tmp_path):
    # x: coarse cells of width 2 then fine of width 0.5; y, z width 1: non-cubic cells
    xe = np.concatenate([np.arange(-6, 0, 2.0), np.arange(0, 3.01, 0.5)])
    ye = ze = np.arange(-3, 3.01, 1.0)
    c, v = write_polymesh(tmp_path / "case" / "constant" / "polyMesh", xe, ye, ze)
    write_case(tmp_path / "case", c, v)
    # node 0.1 inside the coarse cell [-2, 0]; its centre (-1) is farther than the fine centre (0.25)
    write_nodes(tmp_path / "n.csv", np.array([[-0.1, 0.2, 0.3]]))
    res = dws.compute(tmp_path / "case", tmp_path / "n.csv")
    assert res["h"][0] == pytest.approx(np.cbrt(2.0))
    assert res["contained"][0]
    # without the polyMesh the cube approximation picks the (wrong) fine cell
    nopoly = dws.compute(tmp_path / "case", tmp_path / "n.csv", poly=tmp_path / "absent")
    assert nopoly["h"][0] == pytest.approx(np.cbrt(0.5))


@pytest.fixture
def uniform(tmp_path):
    xs = _axis(-8, 8, 1.0)
    c = lattice(xs, xs, xs)
    v = np.ones(len(c))
    case = write_case(tmp_path / "case", c, v)
    rng = np.random.default_rng(3)
    nodes = rng.uniform(-1.2, 1.2, (12, 3))
    write_nodes(tmp_path / "nodes.csv", nodes)
    return case, tmp_path / "nodes.csv", nodes


def test_kernel_matches_scalar_transcription(dws):
    r = np.linspace(-3, 3, 241)
    np.testing.assert_allclose(dws.kernel(r), [phi1(x) for x in r], atol=1e-14)
    assert dws.kernel(np.array([2.6]))[0] == 0.0


def test_uniform_lattice_partition_of_unity(dws, uniform):
    case, csvf, nodes = uniform
    res = dws.compute(case, csvf)
    assert len(res["ratio"]) == len(nodes)
    np.testing.assert_allclose(res["ratio"], 1.0, atol=1e-12)
    # integral-consistent deposit (w V / h^3) is the same on a unit lattice
    np.testing.assert_allclose(res["ratio_vol"], 1.0, atol=1e-12)
    np.testing.assert_allclose(res["h"], 1.0)
    assert not res["near_interface"].any()


def test_support_is_the_axis_aligned_box(dws, uniform):
    case, csvf, nodes = uniform
    res = dws.compute(case, csvf)
    # node-centred box of half width 2.5 h over unit cells: 5 or 6 cells/axis
    assert res["ncand"].min() >= 125 and res["ncand"].max() <= 216


def test_two_level_interface_matches_separable_sum(dws, tmp_path):
    # coarse (dx=1) for x<0, fine (dx=0.5) for x>0; y,z coarse
    xc = _axis(-8, 0, 1.0)
    xf = _axis(0, 8, 0.5)
    yz = _axis(-6, 6, 1.0)
    cc = lattice(xc, yz, yz)
    # cubic fine cells need dy=dz=0.5
    yzf = _axis(-6, 6, 0.5)
    cf = lattice(xf, yzf, yzf)
    c = np.vstack([cc, cf])
    v = np.concatenate([np.ones(len(cc)), np.full(len(cf), 0.125)])
    case = write_case(tmp_path / "case", c, v)
    # node in the coarse cell touching the interface: h = 1, x = -0.3
    # and a node in the fine cell touching it: h = 0.5, x = 0.2
    nodes = np.array([[-0.3, 0.0, 0.0], [0.2, 0.0, 0.0]])
    write_nodes(tmp_path / "n.csv", nodes)
    res = dws.compute(case, tmp_path / "n.csv")
    # independent brute force over the same cells
    exp = []
    for n, h in zip(nodes, res["h"]):
        s = 0.0
        sv = 0.0
        for p, vol in zip(c, v):
            d = (p - n) / h
            w = phi1(d[0]) * phi1(d[1]) * phi1(d[2])
            s += w
            sv += w * vol / h**3
        exp.append((s, sv))
    exp = np.array(exp)
    np.testing.assert_allclose(res["h"], [1.0, 0.5])
    np.testing.assert_allclose(res["ratio"], exp[:, 0], rtol=1e-12)
    np.testing.assert_allclose(res["ratio_vol"], exp[:, 1], rtol=1e-12)
    # the quantity under study: coarse node sees fine cells -> over-deposit
    assert res["ratio"][0] > 1.2
    assert res["near_interface"].all()
    # integral-consistent kernel is conservative to better than the plain sum
    assert abs(res["ratio_vol"][0] - 1.0) < abs(res["ratio"][0] - 1.0)


def test_node_cell_size_by_containment_not_nearest_centre(dws, tmp_path):
    # one coarse cell [0,1]^3 (centre 0.5) next to 8 fine cells of the next block;
    # a node at x=0.95 is inside the coarse cell but nearer a fine centre
    coarse = np.array([[0.5, 0.5, 0.5]])
    fine = lattice(_axis(1, 2, 0.5), _axis(0, 1, 0.5), _axis(0, 1, 0.5))
    c = np.vstack([coarse, fine])
    v = np.concatenate([[1.0], np.full(len(fine), 0.125)])
    case = write_case(tmp_path / "case", c, v)
    write_nodes(tmp_path / "n.csv", np.array([[0.98, 0.25, 0.25]]))
    res = dws.compute(case, tmp_path / "n.csv")
    assert res["h"][0] == pytest.approx(1.0)  # in the coarse cell; nearest centre is a fine one
    assert res["contained"][0]


def test_summary_total_and_station_outliers(dws, uniform):
    case, csvf, nodes = uniform
    f = np.tile([1.0, 2.0, 3.0], (len(nodes), 1))
    write_nodes(csvf, nodes, forces=f, stations=[i // 4 for i in range(len(nodes))])
    res = dws.compute(case, csvf)
    s = dws.summarise(res)
    assert s["n"] == len(nodes)
    for k in ("min", "median", "p95", "max"):
        assert s["ratio"][k] == pytest.approx(1.0, abs=1e-12)
    assert s["total_deposited_over_target"] == pytest.approx(1.0, abs=1e-12)
    assert set(s["by_station"]) == {0, 1, 2}


def test_total_ratio_is_force_weighted(dws, tmp_path):
    # two nodes: one with ratio r1 carrying force 3, one with r2 carrying force 1
    xs = _axis(-8, 8, 1.0)
    xf = _axis(-8, 8, 0.5)
    c = np.vstack([lattice(xs, xs, xs)[:0], lattice(xf, xf, xf)])
    v = np.full(len(c), 0.125)
    case = write_case(tmp_path / "case", c, v)
    nodes = np.array([[0.1, 0.1, 0.1], [0.2, 0.0, 0.3]])
    write_nodes(tmp_path / "n.csv", nodes, forces=[(3, 0, 0), (1, 0, 0)])
    res = dws.compute(case, tmp_path / "n.csv")
    s = dws.summarise(res)
    exp = (3 * res["ratio"][0] + 1 * res["ratio"][1]) / 4
    assert s["total_deposited_over_target"] == pytest.approx(exp, rel=1e-12)


def test_time_selection_and_binary_fields(dws, tmp_path):
    xs = _axis(-6, 6, 1.0)
    c = lattice(xs, xs, xs)
    case = write_case(tmp_path / "case", c, np.ones(len(c)), binary=True)
    nodes = np.array([[0.3, 0.1, -0.2]])
    write_nodes(tmp_path / "n.csv", nodes, times=(0.1, 0.2))
    a = dws.compute(case, tmp_path / "n.csv", time=0.2)
    b = dws.compute(case, tmp_path / "n.csv")
    assert len(a["ratio"]) == 1 and len(b["ratio"]) == 1
    np.testing.assert_allclose(a["ratio"], 1.0, atol=1e-12)
    with pytest.raises(dws.DepositError):
        dws.compute(case, tmp_path / "n.csv", time=9.0)


def test_cli_json_exit_codes_and_non_mutation(uniform, tmp_path):
    case, csvf, _ = uniform

    def digest():
        h = hashlib.sha256()
        for p in sorted(list(case.rglob("*")) + [csvf]):
            if p.is_file():
                h.update(p.read_bytes())
        return h.hexdigest()

    before = digest()
    out = tmp_path / "per_node.csv"
    r = subprocess.run(
        [sys.executable, "-I", str(TOOL), "--json", "--out", str(out), str(case), str(csvf)],
        capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    data = json.loads(r.stdout)
    assert data[0]["ratio"]["max"] == pytest.approx(1.0, abs=1e-9)
    assert out.read_text().splitlines()[0].startswith("node,")
    assert digest() == before
    r = subprocess.run([sys.executable, "-I", str(TOOL), str(tmp_path / "nope"), str(csvf)], capture_output=True, text=True)
    assert r.returncode == 1
    r = subprocess.run([sys.executable, "-I", str(TOOL), str(case), str(tmp_path / "nope.csv")], capture_output=True, text=True)
    assert r.returncode == 1
    empty = tmp_path / "emptycase"
    empty.mkdir()
    r = subprocess.run([sys.executable, "-I", str(TOOL), str(empty), str(csvf)], capture_output=True, text=True)
    assert r.returncode == 2


def test_rotate_about_axis_right_handed(dws):
    p = np.array([[1.0, 0.0, 0.0], [2.0, 1.0, 0.0]])
    out = dws.rotate_about(p, (0, 0, 1), (1.0, 0.0, 0.0), 90.0)
    np.testing.assert_allclose(out, [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], atol=1e-12)
    np.testing.assert_allclose(dws.rotate_about(p, (0, 0, 2), (0, 0, 0), 90.0), [[0, 1, 0], [-1, 2, 0]], atol=1e-12)


def test_azimuth_sweep_on_uniform_lattice_and_cli(dws, uniform, tmp_path):
    case, csvf, nodes = uniform
    res = dws.compute(case, csvf, azimuth=(( 0, 0, 1), (0.0, 0.0, 0.0), 37.0))
    np.testing.assert_allclose(res["ratio"], 1.0, atol=1e-12)
    assert res["azimuth_deg"] == 37.0
    r = subprocess.run([sys.executable, "-I", str(TOOL), "--json", "--azimuths", "0,90", "--axis", "0", "0", "1",
                        "--origin", "0", "0", "0", str(case), str(csvf)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    data = json.loads(r.stdout)
    assert [d["azimuth_deg"] for d in data] == [0.0, 90.0]
