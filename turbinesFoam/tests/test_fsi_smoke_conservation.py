# SPDX-License-Identifier: GPL-3.0-or-later
"""fsi-smoke bench: force/moment conservation, non-matching solid, rigid motion
(fsi-surface-pressure-forces T2, S4).

Pure Python on synthetic trace/coordinate files (no OpenFOAM, no preCICE).

Layout of the synthetic run: a blade along +y with three elements at y = 1, 2, 3
(rotor axis x, origin 0), each owning four fluid vertices. The fluid trace is
`fsi-trace-blade1.dat`, the solid trace `solid-trace.dat` (columns `step mesh
point Fx Fy Fz ux uy uz [x y z]`), the element CSVs `*blade1.element<k>.csv`.
"""
import importlib.util
import math
import struct
import sys
from pathlib import Path

import pytest

SMOKE = Path(__file__).resolve().parents[1] / "validation" / "fsi-smoke"


def load(name, rel):
    path = SMOKE / rel
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


check = load("fsi_check_coupling", "scripts/check_coupling.py")
wire = load("fsi_wire_case", "scripts/wire_case.py")
shell = load("fsi_shell_nodes", "tools/shell_nodes.py")

ELEMENT_Y = (1.0, 2.0, 3.0)
DT = 0.008
N_WIN = 3


def fluid_points():
    pts = []
    for ey in ELEMENT_Y:
        for dy in (-0.3, 0.3):
            for dx in (-0.1, 0.1):
                pts.append((dx, ey + dy, 0.05 * dx + 0.02 * ey))
    return pts


def fluid_forces(scale=1.0):
    out = []
    for i, _ in enumerate(fluid_points()):
        out.append((scale * (1.0 + 0.1 * i), scale * (0.5 - 0.05 * i),
                    scale * (2.0 + 0.3 * i)))
    return out


def rigid_u(p, spec):
    return check.rigid_displacement(p, spec)


def write_fluid_trace(run, pts, forces, disp=None, blade=1):
    lines = []
    for k in range(N_WIN):
        lines.append(f"# t {DT * (k + 1)} n {len(pts)}")
        for i, p in enumerate(pts):
            u = disp[i] if disp is not None else (0.0, 0.0, 0.0)
            if disp is not None and k == 0:
                u = (0.0, 0.0, 0.0)  # nothing read before the first exchange
            lines.append(
                f"{i} {p[0]!r} {p[1]!r} {p[2]!r} "
                f"{forces[i][0]!r} {forces[i][1]!r} {forces[i][2]!r} "
                f"{u[0]!r} {u[1]!r} {u[2]!r}")
    (run / f"fsi-trace-blade{blade}.dat").write_text("\n".join(lines) + "\n")


def write_solid_trace(run, nodes, forces, disp=None, positions=True, blade=1):
    lines = ["# step mesh point Fx Fy Fz ux uy uz x y z"]
    for k in range(N_WIN):
        for i, p in enumerate(nodes):
            u = disp[i] if disp is not None else (1e-6 * forces[i][0], 0.0, 0.0)
            row = (f"{k} Blade{blade}-Solid {i} "
                   f"{forces[i][0]!r} {forces[i][1]!r} {forces[i][2]!r} "
                   f"{u[0]!r} {u[1]!r} {u[2]!r}")
            if positions:
                row += f" {p[0]!r} {p[1]!r} {p[2]!r}"
            lines.append(row)
    (run / "solid-trace.dat").write_text("\n".join(lines) + "\n")


def matching_run(tmp_path):
    pts = fluid_points()
    F = fluid_forces()
    # the existing contract: u = k F on the solid, read back with a lag of one
    # window by the fluid (zero at the first window)
    u_solid = [(1e-6 * f[0], 1e-6 * f[1], 1e-6 * f[2]) for f in F]
    write_solid_trace(tmp_path, pts, F, disp=u_solid)
    lines = []
    for k in range(N_WIN):
        lines.append(f"# t {DT * (k + 1)} n {len(pts)}")
        for i, p in enumerate(pts):
            u = u_solid[i] if k >= 1 else (0.0, 0.0, 0.0)
            lines.append(f"{i} {p[0]!r} {p[1]!r} {p[2]!r} "
                         f"{F[i][0]!r} {F[i][1]!r} {F[i][2]!r} "
                         f"{u[0]!r} {u[1]!r} {u[2]!r}")
    (tmp_path / "fsi-trace-blade1.dat").write_text("\n".join(lines) + "\n")
    return pts, F


def run_check(tmp_path, *extra):
    return check.main(["check_coupling.py", str(tmp_path), *extra])


def patch_sums(pts, F, about):
    """Per element: (force sum, moment about the element position)."""
    out = []
    for e, ey in enumerate(ELEMENT_Y):
        fs = [0.0] * 3
        ms = [0.0] * 3
        for p, f in zip(pts, F):
            if abs(p[1] - ey) < 0.5:
                r = tuple(p[j] - about[e][j] for j in range(3))
                m = (r[1] * f[2] - r[2] * f[1],
                     r[2] * f[0] - r[0] * f[2],
                     r[0] * f[1] - r[1] * f[0])
                fs = [fs[j] + f[j] for j in range(3)]
                ms = [ms[j] + m[j] for j in range(3)]
        out.append((fs, ms))
    return out


def write_element_csvs(directory, pts, F, rho=1.0, with_moment=False,
                       force_scale=1.0):
    directory.mkdir(parents=True, exist_ok=True)
    about = [(0.0, ey, 0.02 * ey) for ey in ELEMENT_Y]
    sums = patch_sums(pts, F, about)
    for e, (fs, ms) in enumerate(sums):
        header = "time,root_dist,x,y,z,rel_vel_mag,Re,alpha_deg,alpha_geom_deg,cl,cd,fx,fy,fz"
        if with_moment:
            header += ",mx,my,mz"
        rows = [header]
        for k in range(N_WIN):
            t = DT * (k + 1)
            row = (f"{t},{ELEMENT_Y[e]},{about[e][0]},{about[e][1]},{about[e][2]},"
                   f"1,1,0,0,0,0,"
                   f"{force_scale * fs[0] / rho},{force_scale * fs[1] / rho},"
                   f"{force_scale * fs[2] / rho}")
            if with_moment:
                row += f",{ms[0] / rho},{ms[1] / rho},{ms[2] / rho}"
            rows.append(row)
        (directory / f"turbine.blade1.element{e}.csv").write_text(
            "\n".join(rows) + "\n")


# ---------------------------------------------------------------- existing


def test_existing_pointwise_checks_pass_with_defaults(tmp_path, capsys):
    matching_run(tmp_path)
    assert run_check(tmp_path, "--static") == 0
    out = capsys.readouterr().out
    assert "check: PASS" in out
    assert "force sum" not in out  # new checks are opt-in


# ------------------------------------------------------------- conservation


def test_conservation_matching_mesh_passes(tmp_path, capsys):
    matching_run(tmp_path)
    assert run_check(tmp_path, "--static", "--conservation") == 0
    out = capsys.readouterr().out
    assert "force sum" in out and "moment" in out
    assert "check: PASS" in out


def test_conservation_detects_lost_force(tmp_path, capsys):
    pts, F = matching_run(tmp_path)
    bad = list(F)
    bad[5] = tuple(0.5 * c for c in F[5])
    write_solid_trace(tmp_path, pts, bad,
                      disp=[(1e-6 * f[0], 1e-6 * f[1], 1e-6 * f[2]) for f in F])
    assert run_check(tmp_path, "--static", "--conservation",
                     "--non-matching") == 1
    out = capsys.readouterr().out
    assert "FAIL" in out and "force sum" in out


def test_moment_detects_misplaced_node_with_equal_force(tmp_path, capsys):
    pts, F = matching_run(tmp_path)
    moved = list(pts)
    moved[0] = (moved[0][0] + 0.05, moved[0][1], moved[0][2] + 0.05)
    write_solid_trace(tmp_path, moved, F,
                      disp=[(1e-6 * f[0], 1e-6 * f[1], 1e-6 * f[2]) for f in F])
    # force sum is fine, the moment is not
    assert run_check(tmp_path, "--static", "--conservation",
                     "--non-matching") == 1
    out = capsys.readouterr().out
    assert "moment" in out and "FAIL" in out
    assert "FAIL: Blade1 total force sum" not in out


def nn_solid(pts, F):
    """Coarser solid node set (two nodes per element) + conservative NN map."""
    nodes = []
    for ey in ELEMENT_Y:
        nodes.append((-0.05, ey - 0.2, 0.0))
        nodes.append((0.05, ey + 0.2, 0.0))
    sf = [[0.0] * 3 for _ in nodes]
    for p, f in zip(pts, F):
        j = min(range(len(nodes)),
                key=lambda n: sum((p[c] - nodes[n][c]) ** 2 for c in range(3)))
        for c in range(3):
            sf[j][c] += f[c]
    return nodes, [tuple(x) for x in sf]


def test_non_matching_mesh_force_exact_moment_within_tolerance(tmp_path, capsys):
    pts, F = matching_run(tmp_path)
    nodes, sf = nn_solid(pts, F)
    write_solid_trace(tmp_path, nodes, sf)
    # point-wise checks cannot apply (different node counts) ...
    assert run_check(tmp_path, "--static") == 1
    capsys.readouterr()
    # ... the sum checks do; NN conserves the force sum, not the moment
    assert run_check(tmp_path, "--static", "--conservation", "--non-matching",
                     "--tol-moment", "1.0") == 0
    assert run_check(tmp_path, "--static", "--conservation", "--non-matching",
                     "--tol-moment", "1e-9") == 1
    out = capsys.readouterr().out
    assert "moment" in out


def test_solid_positions_fall_back_to_meshes_file(tmp_path, capsys):
    pts, F = matching_run(tmp_path)
    write_solid_trace(tmp_path, pts, F, positions=False,
                      disp=[(1e-6 * f[0], 1e-6 * f[1], 1e-6 * f[2]) for f in F])
    (tmp_path / "solid-coords.dat").write_text(
        "\n".join(f"{p[0]!r} {p[1]!r} {p[2]!r}" for p in pts) + "\n")
    (tmp_path / "solid-meshes.dat").write_text(
        "# meshName coordinatesFile\nBlade1-Solid solid-coords.dat\n")
    assert run_check(tmp_path, "--static", "--conservation") == 0


# ---------------------------------------------------------- element patches


def test_element_patches_match_csv_force(tmp_path, capsys):
    pts, F = matching_run(tmp_path)
    write_element_csvs(tmp_path / "elements", pts, F)
    assert run_check(tmp_path, "--static", "--conservation",
                     "--elements", str(tmp_path / "elements")) == 0
    out = capsys.readouterr().out
    assert "element 0" in out and "element 2" in out


def write_station_csv(directory, pts, F, moment_scale=1.0, force_scale=1.0):
    """bladeSurface station CSV of the pressure export: SI, pivot = element position."""
    directory.mkdir(parents=True, exist_ok=True)
    about = [(0.0, ey, 0.02 * ey) for ey in ELEMENT_Y]
    sums = patch_sums(pts, F, about)
    rows = ["time,station,root_dist,area,force_x,force_y,force_z,c_ref_n,c_ref_t,"
            "f_ref_n,f_ref_t,pivot_x,pivot_y,pivot_z,mx,my,mz,cp_used,cp_reason"]
    for k in range(N_WIN):
        t = DT * (k + 1)
        for e, (fs, ms) in enumerate(sums):
            rows.append(
                f"{t},{ELEMENT_Y[e]},0.5,1,"
                + ",".join(repr(force_scale * c) for c in fs) + ",0,0,0,0,"
                + ",".join(repr(c) for c in about[e]) + ","
                + ",".join(repr(moment_scale * c) for c in ms) + ",1,ok")
    (directory / "turbine.blade1.surface.csv").write_text("\n".join(rows) + "\n")


def test_station_csv_of_pressure_export_is_read(tmp_path, capsys):
    """No element CSV: the station CSV (SI, quarter-chord pivot, mx..mz) is the source."""
    pts, F = matching_run(tmp_path)
    write_station_csv(tmp_path / "stations", pts, F)
    assert run_check(tmp_path, "--static", "--conservation",
                     "--elements", str(tmp_path / "stations"), "--rho", "2.5") == 0
    out = capsys.readouterr().out
    assert "moment vs CSV" in out and "element 1" in out
    assert "moment columns" not in out  # not skipped


def test_station_csv_moment_mismatch_fails(tmp_path, capsys):
    pts, F = matching_run(tmp_path)
    write_station_csv(tmp_path / "stations", pts, F, moment_scale=1.01)
    assert run_check(tmp_path, "--static", "--conservation",
                     "--elements", str(tmp_path / "stations"), "--rho", "2.5") == 1
    assert "patch moment vs element CSV" in capsys.readouterr().out


def test_element_csv_force_mismatch_fails(tmp_path, capsys):
    pts, F = matching_run(tmp_path)
    write_element_csvs(tmp_path / "elements", pts, F, force_scale=1.01)
    assert run_check(tmp_path, "--static", "--conservation",
                     "--elements", str(tmp_path / "elements")) == 1
    assert "element" in capsys.readouterr().out


def test_element_csv_rho_scaling(tmp_path):
    pts, F = matching_run(tmp_path)
    write_element_csvs(tmp_path / "elements", pts, F, rho=2.5)
    args = ("--static", "--conservation", "--elements",
            str(tmp_path / "elements"))
    assert run_check(tmp_path, *args) == 1
    assert run_check(tmp_path, *args, "--rho", "2.5") == 0


def test_element_csv_moment_columns_compared_when_present(tmp_path, capsys):
    pts, F = matching_run(tmp_path)
    write_element_csvs(tmp_path / "elements", pts, F, with_moment=True)
    args = ("--static", "--conservation", "--elements",
            str(tmp_path / "elements"))
    assert run_check(tmp_path, *args) == 0
    # corrupt one moment
    p = tmp_path / "elements" / "turbine.blade1.element1.csv"
    text = p.read_text().replace(",mx,my,mz", ",mx,my,mz")
    lines = text.splitlines()
    cols = lines[1].split(",")
    cols[-3] = str(float(cols[-3]) + 10.0)
    lines[1] = ",".join(cols)
    p.write_text("\n".join(lines) + "\n")
    capsys.readouterr()
    assert run_check(tmp_path, *args) == 1
    assert "moment" in capsys.readouterr().out


def test_missing_csv_moment_columns_is_reported_not_failed(tmp_path, capsys):
    pts, F = matching_run(tmp_path)
    write_element_csvs(tmp_path / "elements", pts, F, with_moment=False)
    assert run_check(tmp_path, "--static", "--conservation", "--elements",
                     str(tmp_path / "elements")) == 0
    assert "no moment columns" in capsys.readouterr().out


# ------------------------------------------------------------------- rigid

RIGID = "0.01,-0.02,0.03,1,0,0,0.02,0,0,0"


def rigid_run(tmp_path, perturb=0.0):
    pts = fluid_points()
    F = fluid_forces()
    spec = check.parse_rigid(RIGID)
    u = [rigid_u(p, spec) for p in pts]
    write_solid_trace(tmp_path, pts, F, disp=u)
    uf = [(a + perturb, b, c) for a, b, c in u]
    write_fluid_trace(tmp_path, pts, F, disp=uf)
    return pts, F, u


def test_rigid_displacement_formula():
    spec = check.parse_rigid("1,2,3,0,0,1,1.5707963267948966,0,0,0")
    u = check.rigid_displacement((1.0, 0.0, 0.0), spec)
    # +90 deg about z maps (1,0,0) -> (0,1,0): u = t + (-1, 1, 0)
    assert u == pytest.approx((1 - 1, 2 + 1, 3), abs=1e-12)
    spec0 = check.parse_rigid("0,0,0,0,0,1,0,5,5,5")
    assert check.rigid_displacement((9.0, 9.0, 9.0), spec0) == (0.0, 0.0, 0.0)


def test_rigid_mode_passes_when_fluid_reads_rigid_motion(tmp_path, capsys):
    rigid_run(tmp_path)
    assert run_check(tmp_path, "--static", "--rigid", RIGID) == 0
    assert "rigid" in capsys.readouterr().out


def test_rigid_mode_detects_wrong_fluid_displacement(tmp_path, capsys):
    rigid_run(tmp_path, perturb=1e-3)
    assert run_check(tmp_path, "--static", "--rigid", RIGID,
                     "--tol-rigid", "1e-6") == 1
    assert "rigid" in capsys.readouterr().out


def test_rigid_mode_nonmatching_rotation_error_bounded_by_offset(tmp_path):
    """Rigid rotation through an NN map is exact only for the translation part;
    the fluid reads the solid node's value, off by theta*offset."""
    pts = fluid_points()
    F = fluid_forces()
    spec = check.parse_rigid(RIGID)
    nodes, sf = nn_solid(pts, F)
    u_nodes = [rigid_u(n, spec) for n in nodes]
    write_solid_trace(tmp_path, nodes, sf, disp=u_nodes)
    uf = []
    for p in pts:
        j = min(range(len(nodes)),
                key=lambda n: sum((p[c] - nodes[n][c]) ** 2 for c in range(3)))
        uf.append(u_nodes[j])
    write_fluid_trace(tmp_path, pts, F, disp=uf)
    base = ("--static", "--non-matching", "--rigid", RIGID)
    assert run_check(tmp_path, *base, "--tol-rigid", "1e-9") == 1
    assert run_check(tmp_path, *base, "--tol-rigid", "0.02") == 0


# --------------------------------------------------------------- shell nodes


def write_stl(path, tris):
    data = bytearray(80)
    data += struct.pack("<I", len(tris))
    for t in tris:
        data += struct.pack("<fff", 0, 0, 0)
        for v in t:
            data += struct.pack("<fff", *v)
        data += struct.pack("<H", 0)
    path.write_bytes(bytes(data))


def grid_tris(nx=8, ny=8, size=1.0):
    tris = []
    h = size / nx
    for i in range(nx):
        for j in range(ny):
            a = (i * h, j * h, 0.1 * i * h)
            b = ((i + 1) * h, j * h, 0.1 * (i + 1) * h)
            c = ((i + 1) * h, (j + 1) * h, 0.1 * (i + 1) * h)
            d = (i * h, (j + 1) * h, 0.1 * i * h)
            tris.append((a, b, c))
            tris.append((a, c, d))
    return tris


def test_cluster_nodes_are_coarser_and_not_the_fluid_cloud(tmp_path):
    stl = tmp_path / "b.stl"
    write_stl(stl, grid_tris())
    tris = shell.read_stl_triangles(stl)
    fluid = {tuple(round(c, 5) for c in v) for t in tris for v in t}
    nodes, conn = shell.cluster_nodes(tris, cell=0.4)
    assert 0 < len(nodes) < len(fluid)
    same = fluid & {tuple(round(c, 5) for c in n) for n in nodes}
    assert len(same) < len(nodes) / 2  # a lone corner vertex may survive
    assert conn and all(len(t) == 3 and len(set(t)) == 3 for t in conn)
    assert all(0 <= i < len(nodes) for t in conn for i in t)


def test_centroid_nodes_one_per_triangle(tmp_path):
    stl = tmp_path / "b.stl"
    write_stl(stl, grid_tris(4, 4))
    nodes, conn = shell.centroid_nodes(shell.read_stl_triangles(stl))
    assert len(nodes) == 32 and conn == []


def test_shell_nodes_cli_writes_coords_and_triangles(tmp_path):
    stl = tmp_path / "b.stl"
    write_stl(stl, grid_tris())
    out = tmp_path / "solid.dat"
    tri = tmp_path / "solid-tri.dat"
    rc = shell.main(["shell_nodes.py", str(stl), str(out), "--mode", "cluster",
                     "--cell", "0.3", "--triangles", str(tri)])
    assert rc == 0
    rows = [l for l in out.read_text().splitlines() if not l.startswith("#")]
    trows = [l for l in tri.read_text().splitlines() if not l.startswith("#")]
    assert len(rows) > 3 and len(trows) > 3
    assert all(len(r.split()) == 3 for r in rows)
    assert all(int(i) < len(rows) for r in trows for i in r.split())


def test_shell_nodes_cli_requires_cell_for_cluster(tmp_path):
    stl = tmp_path / "b.stl"
    write_stl(stl, grid_tris(2, 2))
    with pytest.raises(SystemExit):
        shell.main(["shell_nodes.py", str(stl), str(tmp_path / "o.dat"),
                    "--mode", "cluster"])


# ----------------------------------------------------------------- wire_case

CONFIG = (SMOKE / "precice-config.xml").read_text()


def test_default_mapping_keeps_config_bytes():
    assert wire.apply_mapping(CONFIG, "nearest-neighbor",
                              "nearest-neighbor") == CONFIG


def test_apply_mapping_replaces_both_directions():
    out = wire.apply_mapping(CONFIG, "nearest-projection", "rbf-global-direct")
    assert 'mapping:nearest-projection\n      direction="read"' in out.replace(
        "  ", " ").replace(" \n", "\n") or "mapping:nearest-projection" in out
    assert "mapping:rbf-global-direct" in out
    assert "mapping:nearest-neighbor" not in out
    assert out.count('constraint="conservative"') == 1
    assert out.count('constraint="consistent"') == 1


def test_unsupported_mapping_is_rejected():
    with pytest.raises(SystemExit):
        wire.apply_mapping(CONFIG, "linear-cell-interpolation",
                           "nearest-neighbor")


def test_supported_constraint_table_documents_pairs():
    tab = wire.SUPPORTED_MAPPINGS
    for name in ("nearest-neighbor", "nearest-projection", "rbf-global-direct",
                 "rbf-pum-direct"):
        assert {"conservative", "consistent"} <= set(tab[name]["constraints"])
    assert tab["nearest-projection"]["needs_connectivity"] is True
    assert tab["nearest-neighbor"]["needs_connectivity"] is False


def test_meshes_file_uses_given_solid_nodes(tmp_path):
    (tmp_path / "s1.dat").write_text("0 0 0\n1 0 0\n0 1 0\n")
    (tmp_path / "t1.dat").write_text("0 1 2\n")
    wire.write_meshes_file(tmp_path, [1], solid_coords={1: tmp_path / "s1.dat"},
                           solid_triangles={1: tmp_path / "t1.dat"})
    lines = [l for l in (tmp_path / "solid-meshes.dat").read_text().splitlines()
             if not l.startswith("#")]
    assert lines == ["Blade1-Solid solid-coords-blade1.dat solid-triangles-blade1.dat"]
    assert (tmp_path / "solid-coords-blade1.dat").read_text() == "0 0 0\n1 0 0\n0 1 0\n"


def test_meshes_file_default_is_fluid_cloud(tmp_path):
    wire.write_meshes_file(tmp_path, [1, 2])
    lines = [l for l in (tmp_path / "solid-meshes.dat").read_text().splitlines()
             if not l.startswith("#")]
    assert lines == ["Blade1-Solid coords-blade1.dat",
                     "Blade2-Solid coords-blade2.dat"]


def test_projection_mapping_without_triangles_is_rejected(tmp_path):
    with pytest.raises(SystemExit):
        wire.check_mapping_inputs("nearest-projection", "nearest-projection",
                                  solid_triangles={})


def synthetic_run(tmp_path):
    run = tmp_path / "run"
    (run / "system").mkdir(parents=True)
    (run / "system" / "fvOptions").write_text(
        "blade1\n{\n    tipSpeedRatio 3;\n}\nblade2\n{\n    $blade1;\n}\n")
    (run / "system" / "controlDict").write_text(
        'libs\n(\n    "libturbinesFoam.so"\n);\n')
    return run


def test_wire_case_main_non_matching_projection(tmp_path):
    run = synthetic_run(tmp_path)
    (tmp_path / "n.dat").write_text("0 0 0\n1 0 0\n0 1 0\n")
    (tmp_path / "t.dat").write_text("0 1 2\n")
    rc = wire.main(["wire_case.py", "--run-dir", str(run), "--blades", "1",
                    "--static", "--solid-coords", str(tmp_path / "n.dat"),
                    "--solid-triangles", str(tmp_path / "t.dat"),
                    "--mapping", "nearest-projection",
                    "--write-mapping", "rbf-global-direct"])
    assert rc == 0
    cfg = (run / "precice-config.xml").read_text()
    assert "mapping:nearest-projection" in cfg and "mapping:rbf-global-direct" in cfg
    assert "solid-triangles-blade1.dat" in (run / "solid-meshes.dat").read_text()


def test_wire_case_main_projection_without_triangles_exits(tmp_path):
    run = synthetic_run(tmp_path)
    with pytest.raises(SystemExit):
        wire.main(["wire_case.py", "--run-dir", str(run), "--blades", "1",
                   "--mapping", "nearest-projection"])


def test_wire_case_main_default_installs_unchanged_config(tmp_path):
    run = synthetic_run(tmp_path)
    assert wire.main(["wire_case.py", "--run-dir", str(run), "--blades", "1"]) == 0
    assert (run / "precice-config.xml").read_text() == CONFIG


def three_blade_run(tmp_path):
    """IEA layout: blade2 and blade3 inherit blade1 with '$blade1;'."""
    run = tmp_path / "run3"
    (run / "system").mkdir(parents=True)
    (run / "system" / "fvOptions").write_text(
        "blades\n{\n    blade1\n    {\n        tipSpeedRatio 9;\n    }\n"
        "    blade2\n    {\n        $blade1;\n        azimuthalOffset 120;\n    }\n"
        "    blade3\n    {\n        $blade1;\n        azimuthalOffset 240;\n    }\n}\n")
    (run / "system" / "controlDict").write_text(
        'libs\n(\n    "libturbinesFoam.so"\n);\n')
    return run


def block_text(text, name):
    start, _, end = wire.find_block(text, name)
    return text[start:end]


def test_wire_case_unwired_third_blade_drops_inherited_fsi(tmp_path):
    run = three_blade_run(tmp_path)
    assert wire.main(["wire_case.py", "--run-dir", str(run), "--blades", "1"]) == 0
    text = (run / "system" / "fvOptions").read_text()
    assert wire.find_block(text, "blade2") is None          # unchanged default
    b3 = block_text(text, "blade3")
    assert b3.index("$blade1;") < b3.index("#remove fsi;")
    assert "surface1Forces" in block_text(text, "blade1")


def test_wire_case_keep_unwired_keeps_every_blade_without_fsi(tmp_path):
    run = three_blade_run(tmp_path)
    assert wire.main(["wire_case.py", "--run-dir", str(run), "--blades", "1",
                      "--keep-unwired"]) == 0
    text = (run / "system" / "fvOptions").read_text()
    for name in ("blade2", "blade3"):
        b = block_text(text, name)
        assert b.index("$blade1;") < b.index("#remove fsi;")
        assert "surface" not in b
    assert "Blade2" not in (run / "system" / "preciceDict").read_text()


def test_wire_case_keep_unwired_is_inert_for_two_wired_blades(tmp_path):
    run = synthetic_run(tmp_path)
    assert wire.main(["wire_case.py", "--run-dir", str(run), "--blades", "2",
                      "--keep-unwired"]) == 0
    text = (run / "system" / "fvOptions").read_text()
    assert "#remove" not in text and "surface2Forces" in text


def test_wire_case_pressure_tables_adds_station_tables(tmp_path):
    run = three_blade_run(tmp_path)
    tables = tmp_path / "airfoil-cp"
    tables.mkdir()
    for name in ("FFA-W3-211", "FFA-W3-330blend"):
        (tables / f"{name}_cp.foam").write_text("x\n")
    (tables / "stations_airfoils.foam").write_text("x\n")
    assert wire.main(["wire_case.py", "--run-dir", str(run), "--blades", "1",
                      "--keep-unwired", "--pressure-tables", str(tables)]) == 0
    b1 = block_text((run / "system" / "fvOptions").read_text(), "blade1")
    assert "forceDistribution pressure;" in b1
    for name in ("FFA-W3-211", "FFA-W3-330blend"):
        assert f'"{name}" "{(tables / (name + "_cp.foam")).resolve()}";' in b1
    assert f'cpStations "{(tables / "stations_airfoils.foam").resolve()}";' in b1


def test_wire_case_pressure_tables_without_stations_exits(tmp_path):
    run = three_blade_run(tmp_path)
    tables = tmp_path / "empty"
    tables.mkdir()
    with pytest.raises(SystemExit, match="stations_airfoils.foam"):
        wire.main(["wire_case.py", "--run-dir", str(run), "--blades", "1",
                   "--pressure-tables", str(tables)])
    assert "fsi" not in (run / "system" / "fvOptions").read_text()


def test_wire_case_default_fsi_block_has_no_force_distribution(tmp_path):
    run = synthetic_run(tmp_path)
    assert wire.main(["wire_case.py", "--run-dir", str(run), "--blades", "1"]) == 0
    assert "forceDistribution" not in (run / "system" / "fvOptions").read_text()



# --------------------------------------------------------- spinning one-way run
# (T7: the fluid cloud rotates about the rotor axis, the dummy solid keeps the
# reference positions; the station CSV pivots follow the fluid)

SPIN = 0.1  # rad per window about the rotor axis (x)


def rot_x(p, theta):
    c, s_ = math.cos(theta), math.sin(theta)
    return (p[0], c * p[1] - s_ * p[2], s_ * p[1] + c * p[2])


def spinning_run(tmp_path, moment_scale=1.0, force_scale=1.0, lose_force=False):
    """Fluid at rotated positions (and forces), solid at reference positions
    with the same forces, station CSV with the rotated pivots/moments."""
    pts = fluid_points()
    F = fluid_forces()
    solid_lines = ["# step mesh point Fx Fy Fz ux uy uz x y z"]
    fluid_lines = []
    csv_rows = ["time,station,root_dist,area,force_x,force_y,force_z,c_ref_n,c_ref_t,"
                "f_ref_n,f_ref_t,pivot_x,pivot_y,pivot_z,mx,my,mz,cp_used,cp_reason"]
    for k in range(N_WIN):
        th = SPIN * (k + 1)
        t = DT * (k + 1)
        rp = [rot_x(p, th) for p in pts]
        rF = [rot_x(f, th) for f in F]
        fluid_lines.append(f"# t {t} n {len(pts)}")
        for i, p in enumerate(rp):
            fluid_lines.append(f"{i} {p[0]!r} {p[1]!r} {p[2]!r} "
                               f"{rF[i][0]!r} {rF[i][1]!r} {rF[i][2]!r} 0 0 0")
        for i, p in enumerate(pts):
            f = rF[i]
            if lose_force and i == 3:
                f = (0.5 * f[0], f[1], f[2])
            solid_lines.append(f"{k} Blade1-Solid {i} {f[0]!r} {f[1]!r} {f[2]!r} "
                               f"0 0 0 {p[0]!r} {p[1]!r} {p[2]!r}")
        about = [rot_x((0.0, ey, 0.02 * ey), th) for ey in ELEMENT_Y]
        sums = patch_sums(rp, rF, about)
        for e, (fs, ms) in enumerate(sums):
            csv_rows.append(
                f"{t},{ELEMENT_Y[e]},0.5,1,"
                + ",".join(repr(force_scale * c) for c in fs) + ",0,0,0,0,"
                + ",".join(repr(c) for c in about[e]) + ","
                + ",".join(repr(moment_scale * c) for c in ms) + ",1,ok")
    (tmp_path / "fsi-trace-blade1.dat").write_text("\n".join(fluid_lines) + "\n")
    (tmp_path / "solid-trace.dat").write_text("\n".join(solid_lines) + "\n")
    d = tmp_path / "stations"
    d.mkdir()
    (d / "turbine.blade1.surface.csv").write_text("\n".join(csv_rows) + "\n")
    return pts, F


def test_spin_angle_recovers_rotation_about_axis_through_origin():
    pts = fluid_points()
    th = 0.37
    got = check.spin_angle(pts, [rot_x(p, th) for p in pts], (1.0, 0.0, 0.0),
                           (0.0, 0.0, 0.0))
    assert got == pytest.approx(th)
    assert check.spin_angle(pts, pts, (1.0, 0.0, 0.0), (0.0, 0.0, 0.0)) == 0.0


def test_spinning_total_moment_needs_a_common_frame(tmp_path, capsys):
    """Preserved behaviour: the reference-frame comparison flags a spinning rotor."""
    spinning_run(tmp_path)
    assert run_check(tmp_path, "--conservation", "--non-matching") == 1
    assert "[moment]" in capsys.readouterr().out


def test_spinning_total_moment_passes_in_co_rotating_frame(tmp_path, capsys):
    spinning_run(tmp_path)
    assert run_check(tmp_path, "--conservation", "--co-rotate",
                     "--non-matching") == 0
    out = capsys.readouterr().out
    assert "rotation" in out and "FAIL" not in out


def test_spinning_co_rotating_still_detects_lost_force(tmp_path, capsys):
    spinning_run(tmp_path, lose_force=True)
    assert run_check(tmp_path, "--conservation", "--co-rotate",
                     "--non-matching") == 1
    assert "[force sum]" in capsys.readouterr().out


def test_spinning_elements_match_csv_at_matched_times(tmp_path, capsys):
    spinning_run(tmp_path)
    assert run_check(tmp_path, "--conservation", "--co-rotate", "--non-matching",
                     "--elements", str(tmp_path / "stations")) == 0
    out = capsys.readouterr().out
    assert "element 2" in out and "moment vs CSV" in out and "FAIL" not in out


def test_spinning_matching_mesh_uses_node_identity_for_the_solid_patches(tmp_path, capsys):
    """Matching mesh (no --non-matching): same result as the position match."""
    spinning_run(tmp_path)
    assert run_check(tmp_path, "--conservation", "--co-rotate",
                     "--elements", str(tmp_path / "stations")) == 0
    assert "FAIL" not in capsys.readouterr().out


def test_spinning_elements_without_co_rotation_fail_patches(tmp_path, capsys):
    """Preserved: stale first-window pivots mis-assign the rotated nodes."""
    spinning_run(tmp_path)
    assert run_check(tmp_path, "--conservation", "--non-matching",
                     "--elements", str(tmp_path / "stations")) == 1


def test_spinning_elements_csv_moment_mismatch_fails(tmp_path, capsys):
    spinning_run(tmp_path, moment_scale=20.0)
    assert run_check(tmp_path, "--conservation", "--co-rotate", "--non-matching",
                     "--elements", str(tmp_path / "stations")) == 1
    assert "moment vs element CSV" in capsys.readouterr().out


def test_spinning_elements_csv_force_mismatch_fails(tmp_path, capsys):
    spinning_run(tmp_path, force_scale=1.5)
    assert run_check(tmp_path, "--conservation", "--co-rotate", "--non-matching",
                     "--elements", str(tmp_path / "stations")) == 1
    assert "force vs element CSV" in capsys.readouterr().out


def test_spinning_elements_are_compared_at_the_window_time(tmp_path, capsys):
    """A CSV whose rows are shifted by one window does not match."""
    spinning_run(tmp_path)
    f = tmp_path / "stations" / "turbine.blade1.surface.csv"
    lines = f.read_text().splitlines()
    shifted = [lines[0]] + [ln.replace(f"{DT * 3},", f"{DT * 9},", 1) for ln in lines[1:]]
    f.write_text("\n".join(shifted) + "\n")
    assert run_check(tmp_path, "--conservation", "--co-rotate", "--non-matching",
                     "--elements", str(tmp_path / "stations")) == 1


def test_node_force_peak_larger_than_patch_force_is_flagged(tmp_path, capsys):
    """Cancelling nodal forces (+-big, net small) are an export defect."""
    spinning_run(tmp_path)
    t = (tmp_path / "solid-trace.dat").read_text().splitlines()
    fl = (tmp_path / "fsi-trace-blade1.dat").read_text().splitlines()
    # point 0 and 1 (same patch): +-1e4 on top of their force in both traces
    def bump(line, cols, v):
        w = line.split()
        for c, sgn in cols:
            w[c] = repr(float(w[c]) + sgn * v)
        return " ".join(w)
    t = [bump(ln, [(3, 1)], 1e4) if ln.split()[:3][2:] == ["0"] and not ln.startswith("#")
         else bump(ln, [(3, -1)], 1e4) if ln.split()[2:3] == ["1"] and not ln.startswith("#")
         else ln for ln in t]
    fl = [bump(ln, [(4, 1)], 1e4) if not ln.startswith("#") and ln.split()[0] == "0"
          else bump(ln, [(4, -1)], 1e4) if not ln.startswith("#") and ln.split()[0] == "1"
          else ln for ln in fl]
    (tmp_path / "solid-trace.dat").write_text("\n".join(t) + "\n")
    (tmp_path / "fsi-trace-blade1.dat").write_text("\n".join(fl) + "\n")
    assert run_check(tmp_path, "--conservation", "--co-rotate", "--non-matching",
                     "--elements", str(tmp_path / "stations"),
                     "--tol-partition", "1e9", "--tol-cum", "1e9") == 1
    assert "peak node force" in capsys.readouterr().out


def test_uniform_station_csv_takes_pivots_from_the_pressure_run(tmp_path, capsys):
    """The uniform CSV has force_x..z but no pivots/moments."""
    spinning_run(tmp_path)
    src = tmp_path / "stations" / "turbine.blade1.surface.csv"
    uni = tmp_path / "uniform_csv"
    uni.mkdir()
    rows = [ln.split(",") for ln in src.read_text().splitlines()]
    (uni / "turbine.blade1.surface.csv").write_text(
        "\n".join(",".join(r[:11]) for r in rows) + "\n")
    assert run_check(tmp_path, "--conservation", "--co-rotate", "--non-matching",
                     "--elements", str(uni)) == 1
    assert "no element CSV" in capsys.readouterr().out
    assert run_check(tmp_path, "--conservation", "--co-rotate", "--non-matching",
                     "--elements", str(uni), "--pivots-from", str(tmp_path / "stations")) == 0
    out = capsys.readouterr().out
    assert "moment vs CSV median" not in out and "force vs CSV median" in out


def test_co_rotate_is_off_by_default_and_existing_static_run_unchanged(tmp_path, capsys):
    pts, F = matching_run(tmp_path)
    write_station_csv(tmp_path / "stations", pts, F)
    assert run_check(tmp_path, "--static", "--conservation",
                     "--elements", str(tmp_path / "stations"), "--rho", "2.5") == 0
    assert "co-rotating" not in capsys.readouterr().out


@pytest.mark.parametrize("name", ["precice-config.xml", "precice-config-2blade.xml"])
def test_aitken_acceleration_names_its_data(name):
    """preCICE 3 rejects an aitken block without <data> (precice-config-validate)."""
    import re as _re
    text = (SMOKE / name).read_text()
    block = _re.search(r"<acceleration:aitken>(.*?)</acceleration:aitken>", text, _re.S).group(1)
    assert _re.search(r'<data name="Displacement" mesh="Blade1-Fluid" />', block)
