# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of ``validation/iea15mw/scripts/report_iea.py`` through its public CLI.

The generator turns retained run outputs into the figures and tables of the IEA
section of the validation report.  Every test builds a small synthetic data root
(no real run data) in a temporary directory and runs the script as a subprocess, so
what is pinned is what a reader of the report can rely on:

* the numbers in the tables are the ones the inputs imply (mean of the last
  complete revolutions, a partial stub is not a revolution, the mesh-fit order is
  recovered, the OLAF profile is read from the converged run and rotated into the
  rotor plane, the band ratios and the integrated power);
* a dataset that is not on disk is reported missing and never invented;
* the data root is read-only and the out-of-scope asm-mesh arm is never read;
* the outputs are deterministic.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[2]
TOOL = PACKAGE / "validation" / "iea15mw" / "scripts" / "report_iea.py"
REAL_BLADE = PACKAGE / "validation" / "iea15mw" / "data" / "iea15mw_blade.csv"

RPM = 7.518
PERIOD = 60.0 / RPM
OMEGA = RPM * 2.0 * math.pi / 60.0
RHO, V, R, HUB, SPAN = 1.225, 10.659, 120.67532, 3.97, 117.0
AREA = math.pi * R**2
Q_DYN = 0.5 * RHO * AREA * V**2
P_DYN = Q_DYN * V

STATIONS = [0.2, 0.35, 0.5, 0.7, 0.95]          # r/R of the synthetic elements
ALPHA = [14.0, 8.0, 7.0, 7.5, 6.5]
CN = [1.5, 1.4, 1.2, 1.25, 1.1]
CT = [0.5, 0.27, 0.16, 0.12, 0.09]
FT = [800.0, 1000.0, 1100.0, 1200.0, 900.0]     # f_ref_t [m2/s2 per m, per unit density]
FN = [2000.0, 5000.0, 8000.0, 10000.0, 9000.0]

TURBINE_HEADER = "time,angle_deg,tsr,cp,cd,ct\n"
ELEMENT_HEADER = ("time,root_dist,alpha_deg,alpha_geom_deg,Re,cl,cd,"
                  "c_ref_n,c_ref_t,f_ref_n,f_ref_t\n")


def twist(rr):
    """Linear interpolation of the repository blade table (independent of the tool)."""
    rows = [line for line in REAL_BLADE.read_text().splitlines() if not line.startswith("#")]
    table = [(float(r.split(",")[0]), float(r.split(",")[4])) for r in rows[1:]]
    for (r0, t0), (r1, t1) in zip(table, table[1:]):
        if rr <= r1:
            return t0 + (rr - r0) / (r1 - r0) * (t1 - t0)
    return table[-1][1]


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def history(folder: Path, spec):
    """Write one turbine.csv; ``spec`` = [(rev, rows, cp, cd, cq)].  Returns the times."""
    lines, times = [TURBINE_HEADER], []
    for rev, rows, cp, cd, cq in spec:
        for k in range(1, rows + 1):
            frac = (rev - 1) + (k - 0.5) / rows
            lines.append(f"{PERIOD * frac:.6f},{360.0 * frac:.6f},8.9131856,{cp},{cd},{cq}\n")
            times.append(PERIOD * frac)
    write(folder / "turbine.csv", "".join(lines))
    return times


def elements(folder: Path, times, scale=1.0):
    for i, rr in enumerate(STATIONS):
        root = (rr * R - HUB) / SPAN
        rows = [ELEMENT_HEADER]
        for t in times:
            rows.append(f"{t:.6f},{root:.9f},{ALPHA[i] * scale},{ALPHA[i] * scale + 1},4e6,1.0,0.01,"
                        f"{CN[i] * scale},{CT[i] * scale},{FN[i]},{FT[i] * scale}\n")
        write(folder / f"turbine.blade1.element{i}.csv", "".join(rows))


def fv_options(tip_effects, d_and_s):
    """fvOptions with the layout of the generated cases (one entry per line)."""
    tip = ("        tipCorrection\n        {\n            active on;\n            model DagSorensen;\n        }\n"
           if d_and_s else "")
    return ("turbine\n{\n    axialFlowTurbineALSourceCoeffs\n    {\n        elementType actuatorLineElement;\n"
            "        nElements 5;\n        velocitySampleRadius 3.3;\n        nVelocitySamples 16;\n"
            "        axis (0 1 0);\n        verticalDirection (0 0 1);\n        freeStreamVelocity (0 10.659 0);\n"
            "        tower\n        {\n            includeInTotalDrag false;\n            nElements 4;\n"
            "            elementProfiles (tower);\n        }\n"
            "        projection\n        {\n            GaussianCoeffs\n            {\n"
            "                meshFactor 1;\n            }\n        }\n        dynamicStall\n        {\n            active off;\n        }\n"
            "        endEffects\n        {\n            active on;\n            endEffectsModel Glauert;\n"
            f"            GlauertCoeffs\n            {{\n                tipEffects {tip_effects};\n"
            "                rootEffects on;\n            }\n        }\n" + tip + "    }\n}\n")


def simple_run(run: Path, cps, stub=True, rows=8, span_time="0", scale=1.0):
    spec = [(i + 1, rows, cp, 0.8 + 0.001 * i, 0.06 + 0.0001 * i) for i, cp in enumerate(cps)]
    if stub:
        spec.append((len(cps) + 1, 1, 9.99, 9.99, 9.99))
    times = history(run / "postProcessing" / "turbines" / span_time, spec)
    elements(run / "postProcessing" / "actuatorLineElements" / span_time, times, scale)
    write(run / "system" / "fvOptions", fv_options(tip_effects="off", d_and_s=True))
    case_dicts(run)


def case_dicts(run: Path):
    """Solver, turbulence and inlet dictionaries with the layout of the generated cases."""
    write(run / "system" / "controlDict", "application pimpleFoam;\nstartFrom startTime;\n")
    write(run / "constant" / "turbulenceProperties", "simulationType RAS;\nRAS\n{\n    RASModel kOmegaSST;\n}\n")
    write(run / "0.org" / "U", "boundaryField\n{\n    inlet\n    {\n        type fixedValue;\n"
          "        value uniform (0 10.659 0);\n    }\n}\n")


def store_text(olaf="agrees", cp_rotor=0.4910) -> str:
    """Reference store; ``olaf='agrees'`` imports the olaf-15rev table, ``'stale'`` doubles its loads."""
    store = ["source,quantity,r_over_R_or_radius_m,value,unit,note\r\n"]
    for i, rr in enumerate(STATIONS):
        for q, v in (("alpha_deg", ALPHA[i] - 0.5), ("cn", CN[i] / 1.04), ("ct", CT[i] / 1.1)):
            store.append(f"ccblade-bem,{q},{rr},{v},-,note\r\n")
    for i, rr in enumerate(STATIONS):
        # the fixture's spanwise_olaf.csv holds Alpha=ALPHA, Cn=1.2, Ct=0.1 at every station
        scale = 1.0 if olaf == "agrees" else 2.0
        for q, v in (("alpha_deg", ALPHA[i]), ("cn", 1.2 * scale), ("ct", 0.1 * scale)):
            store.append(f"olaf-fvw,{q},{rr},{v},-,note\r\n")
    store += [f"ccblade-bem,cp_rotor,,{cp_rotor},-,x\r\n", "ccblade-bem,ct_rotor,,0.7934,-,x\r\n"]
    return "".join(store)


def build_data_root(base: Path) -> dict:
    root = base / "iea15mw"
    write(root / "data" / "iea15mw_blade.csv",
          "# synthetic\n" + "r_over_R,radius_m,span_m,chord_m,twist_deg,pitch_axis,chord_mount,pitch_deg,"
          "airfoil_id,crv_ac_m\n" + "".join(
              f"{0.1 * (i + 1):.3f},{10 * (i + 1)},{9 * i},{5 - 0.4 * i},{10 - i},0.5,0.25,{-(10 - i)},{i + 1},"
              f"{-0.1 * i}\n" for i in range(8)))
    for i in range(5):
        write(root / "data" / "polars" / f"polar_{i:02d}.dat",
              "// synthetic\nRe 3e+06;\ndata\n(\n    (-10 -0.5 0.02 0)\n    (0 0.1 0.01 0)\n"
              f"    (10 {1.0 + 0.1 * i} 0.03 0)\n    (20 0.8 0.2 0)\n);\n")
    write(root / "analysis" / "spanwise-references.csv", store_text())

    ref = root / "reference" / "olaf-15rev"
    write(ref / "rotor_summary.csv",
          "case,V,rpm,pitch,window_s,thrust_N,torque_Nm,Cp,Ct,TSR\n"
          f"OLAF (free vortex wake),10.659,7.518,0.0,23.9,{0.9 * Q_DYN},{0.5 * P_DYN / OMEGA},0.5312,0.8288,8.96\n"
          "OpenFAST BEM (10.59 m/s / 7.56 rpm),10.59,7.56,0.0,39.9,2748258.1,19512328.0,0.48158,0.80263,9.19\n"
          f"WISDEM (published),10.659,7.518,0.0,,{0.7718 * Q_DYN},{0.4618 * P_DYN / OMEGA},0.4618,0.7718,8.91319\n")
    for sub, wake in (("bem-15rev", 1), ("olaf-15rev", 3)):
        write(root / "reference" / sub / "case_AeroDyn15.dat",
              f"{wake}   Wake_Mod - model\nTrue   TipLoss - flag\nFalse   HubLoss - flag\n3   UA_Mod - x\n"
              "1   TwrPotent - x\n1   TwrShadow - y\n")
        write(root / "reference" / sub / "case_ElastoDyn.dat",
              "-6.0   ShftTilt - tilt\n-4.0   PreCone(1) - cone\n120.97   TipRad - r\n3.97   HubRad - h\n")
        write(root / "reference" / sub / "case_InflowFile.dat", "10.659   HWindSpeed - v\n0.0   PLexp - e\n")
    olaf_rows = ["node,r_over_R,Vrel,Alpha,Vindx,Vindy,Cn,Ct,Fn,Ft,TnInd,AxInd\n"]
    for i, rr in enumerate(STATIONS):
        olaf_rows.append(f"AB1N{i + 1:03d},{rr},80,{ALPHA[i]},0,0,1.2,0.1,{FN[i]},{FT[i] / 2},0,0\n")
    write(ref / "spanwise_olaf.csv", "".join(olaf_rows))
    write(ref / "spanwise_bem.csv", "".join(olaf_rows))

    runs = root / "runs"
    # mesh screening: rows/rev N -> h = 2 pi R / (0.95 N); cp(rev4) = 0.5 + 1e-5 h^2 (p = 2)
    write(runs / "iea15mw-screen-m0-coarse" / "log.checkMesh", "Mesh stats\n    cells:            2363760\n")
    write(runs / "iea15mw-screen-m1-medium" / "log.decomposePar",
          "Number of cells = 100\nNumber of cells = 250\n")
    for key, n in (("iea15mw-screen-m0-coarse", 20), ("iea15mw-screen-m1-medium", 40),
                   ("iea15mw-screen-m2-fine", 80)):
        h = 2 * math.pi * R / 0.95 / n
        cp4 = 0.5 + 1e-5 * h**2
        history(runs / key / "postProcessing" / "turbines" / "0",
                [(r, n, cp4 + 0.05 * (4 - r), 0.8, 0.06) for r in range(1, 5)])
    m3 = runs / "iea15mw-screen-m3-l2"
    n = 160
    h = 2 * math.pi * R / 0.95 / n
    cp4 = 0.5 + 1e-5 * h**2
    t0 = history(m3 / "postProcessing" / "turbines" / "0", [(r, n, cp4 + 0.05 * (4 - r), 0.8, 0.06) for r in range(1, 5)])
    # revs 5-20 at dt follow a geometric decay to 0.5 (ratio 0.5), revs 21-25 at dt/2 decay to 0.49
    t1 = history(m3 / "postProcessing" / "turbines" / "31.9209",
                 [(r, n, 0.5 + 0.02 * 0.5 ** (r - 4), 0.8, 0.06) for r in range(5, 21)])
    history(m3 / "postProcessing" / "turbines" / "159.6232",
            [(r, 2 * n, 0.49 + 0.02 * 0.5 ** (r - 20), 0.78, 0.06) for r in range(21, 26)])
    elements(m3 / "postProcessing" / "actuatorLineElements" / "31.9209", t1, 0.9)
    elements(m3 / "postProcessing" / "actuatorLineElements" / "0", t0, 0.9)
    write(m3 / "system" / "fvOptions", fv_options(tip_effects="on", d_and_s=False))
    case_dicts(m3)
    simple_run(runs / "iea15mw-asm-l2", [0.7, 0.62, 0.6, 0.58, 0.58], scale=1.05)
    t19 = base / "runs-t19"
    simple_run(t19 / "20rev-alm", [0.70, 0.62, 0.58, 0.57, 0.565, 0.56])
    simple_run(t19 / "20rev-asm", [0.75, 0.68, 0.64, 0.62, 0.61, 0.60], scale=1.04)
    # the out-of-scope arm: poisoned so that any read shows up in the outputs
    simple_run(t19 / "20rev-asm-mesh", [0.11, 0.11, 0.11, 0.11, 0.11, 0.11])
    simple_run(runs / "iea15mw-asm-mesh-l2-ds-v2", [0.12, 0.12, 0.12, 0.12, 0.12, 0.12])

    iea22 = base / "iea22mw"
    write(iea22 / "analysis" / "alm-vs-olaf-fvw-rev22-23.csv",
          "r_over_R,alpha_deg,ref_alpha_deg,dalpha_deg,cn_ratio,ct_ratio\n"
          "0.2,10,9.5,0.5,0.95,1.0\n0.4,7,6.8,0.2,1.0,1.0\n0.6,6,5.8,0.2,1.02,1.0\n0.99,5,5,0.0,1.0,1.0\n")
    write(iea22 / "analysis" / "alm-vs-openfast-bem-rev22-23.csv",
          "r_over_R,alpha_deg,ref_alpha_deg,dalpha_deg,cn_ratio,ct_ratio\n"
          "0.2,10,9.5,0.5,0.92,1.0\n0.4,7,6.8,0.2,1.0,1.0\n0.6,6,5.8,0.2,1.03,1.0\n0.99,6.4,5,1.4,1.2,1.0\n")
    write(iea22 / "analysis" / "bem-rated-metrics.json",
          json.dumps({"cp": 0.4524, "ct": 0.6417, "cq": 0.0494, "cp_ad": 0.4602, "ct_ad": 0.6516}))
    write(iea22 / "runs" / "iea22mw-olaf-dp" / "metrics.json",
          json.dumps({"cp": 0.4560, "ct": 0.6529, "cq": 0.0498, "cp_ad": 0.4639, "ct_ad": 0.6629}))
    history(iea22 / "runs" / "iea22mw-l2-ds" / "postProcessing" / "turbines" / "0",
            [(r, 8, 0.4968, 0.6577, 0.0543) for r in range(1, 5)])
    return {"root": root, "t19": t19, "iea22": iea22}


def run_tool(paths, out: Path, *extra, t19=True, iea22=True):
    cmd = [sys.executable, "-I", str(TOOL), "--data-root", str(paths["root"]), "--out", str(out)]
    if t19:
        cmd += ["--t19-root", str(paths["t19"])]
    if iea22:
        cmd += ["--iea22-root", str(paths["iea22"])]
    return subprocess.run(cmd + list(extra), capture_output=True, text=True, check=False)


def table(out: Path, stem: str):
    with (out / f"{stem}.csv").open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def tree_hash(root: Path):
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        digest.update(str(path.relative_to(root)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def data_hash(paths):
    return [tree_hash(paths[key]) for key in ("root", "t19", "iea22")]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    base = tmp_path_factory.mktemp("iea_report")
    paths = build_data_root(base)
    before = data_hash(paths)
    out = base / "out"
    result = run_tool(paths, out)
    again = run_tool(paths, base / "out_again")
    return {"base": base, "paths": paths, "out": out, "result": result, "again": again,
            "before": before, "after": data_hash(paths)}


def test_cli_runs_and_writes_every_artifact(built):
    result, out = built["result"], built["out"]
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    for name in ("fig01_blade_geometry.png", "fig02_polars.png", "fig03_mesh_convergence.png",
                 "fig04_timestep.png", "fig05_rev_history.png", "fig06_rotor_coefficients.png",
                 "fig07_spanwise_cn.png", "fig08_spanwise_ct.png", "fig09_spanwise_alpha.png",
                 "fig10_band_ratios.png", "fig11_torque_distribution.png", "fig12_iea22_spanwise.png"):
        data = (out / name).read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n", name
        assert len(data) > 2000, name
    for stem in ("operating_point", "blade_stations", "polar_summary", "rotor_references", "mesh_series",
                 "mesh_screening", "mesh_fit", "timestep_check", "long_runs", "rotor_main", "rotor_agreement",
                 "reference_interval", "label_map", "epsilon_ratio", "iea_configuration", "spanwise_main",
                 "spanwise_bands",
                 "spanwise_stats", "torque_distribution", "olaf_store_vs_15rev", "iea22_rotor",
                 "iea22_bands", "data_availability"):
        assert (out / f"{stem}.csv").is_file() and (out / f"{stem}.md").is_file(), stem
    assert "wrote" in result.stdout


def test_operating_point_is_derived_not_typed(built):
    rows = {r["quantity"] + r["unit"]: r["value"] for r in table(built["out"], "operating_point")}
    assert rows["tip-speed ratio-"] == f"{OMEGA * R / V:.5f}"
    assert rows["0.5 rho A V^3MW"] == f"{P_DYN / 1e6:.4f}"


def test_mean_of_last_revolutions_excludes_the_partial_stub(built):
    rows = {r["run"]: r for r in table(built["out"], "long_runs")}
    alm = rows["ALM, D&S tip, 20 rev"]
    assert alm["revs retained"] == "1-6"                 # the one-row stub (rev 7) is not a revolution
    assert alm["mean of revs"] == "5-6"
    assert float(alm["C_P"]) == pytest.approx(round((0.565 + 0.56) / 2, 4), abs=1e-4)
    assert float(alm["C_T"]) == pytest.approx((0.804 + 0.805) / 2, abs=1e-4)
    assert float(alm["P [MW]"]) == pytest.approx(0.5625 * P_DYN / 1e6, abs=0.01)
    assert float(alm["T [MN]"]) == pytest.approx((0.804 + 0.805) / 2 * Q_DYN / 1e6, abs=0.001)
    assert alm["tip/root treatment"] == "D&S tip + Glauert root"
    assert "9.99" not in "".join(alm.values())
    hist = [r for r in table(built["out"], "rev_history_selected")
            if r["run"] == "ALM, D&S tip, 20 rev"]
    assert [r["rev"] for r in hist] == ["1", "2", "4"]       # marks present in a 6-rev run
    assert float(hist[2]["C_P"]) == pytest.approx(0.57, abs=1e-4)
    assert float(hist[2]["C_P drift [%]"]) == pytest.approx(100 * (0.57 - 0.58) / 0.58, abs=0.01)
    # a different window is honoured
    out3 = built["base"] / "out_w3"
    result = run_tool(built["paths"], out3, "--revs", "3")
    assert result.returncode == 0, result.stderr
    alm3 = {r["run"]: r for r in table(out3, "long_runs")}["ALM, D&S tip, 20 rev"]
    assert alm3["mean of revs"] == "4-6"
    assert float(alm3["C_P"]) == pytest.approx((0.57 + 0.565 + 0.56) / 3, abs=1e-4)


def test_asymptote_is_the_geometric_limit(built):
    rows = {r["run"]: r for r in table(built["out"], "long_runs")}
    # M3 dt arm: cp = 0.5 + 0.02 * 0.5^(rev-4) -> asymptote 0.5 exactly
    m3 = rows["ALM, Glauert tip, 20 rev"]
    assert float(m3["C_P asymptote (Aitken)"]) == pytest.approx(0.5, abs=1e-6)
    assert m3["revs retained"] == "1-20"                 # max_rev cuts the dt/2 continuation
    ts = {r["arm"]: r for r in table(built["out"], "timestep_check")}
    assert float(ts["dt = 0.0187 s"]["C_P asymptote (Aitken)"]) == pytest.approx(0.5, abs=1e-5)
    assert float(ts["dt/2 = 0.00935 s"]["C_P asymptote (Aitken)"]) == pytest.approx(0.49, abs=1e-5)
    assert ts["dt/2 = 0.00935 s"]["revolutions"] == "24-25"
    cp_half = (0.49 + 0.02 * 0.5**4 + 0.49 + 0.02 * 0.5**5) / 2
    assert float(ts["dt/2 = 0.00935 s"]["C_P, mean of revs"]) == pytest.approx(cp_half, abs=1e-5)
    direct = {r["arm"]: r for r in table(built["out"], "timestep_check")}["difference dt/2 over dt [%]"]
    cp_dt = 0.5 + 0.02 * 0.5**16
    assert float(direct["C_P, mean of revs"]) == pytest.approx(100 * (cp_half - cp_dt) / cp_dt, abs=0.01)


def test_mesh_fit_recovers_the_order_and_the_asymptote(built):
    fit = {r["quantity"]: r["value"] for r in table(built["out"], "mesh_fit")}
    assert float(fit["p (coupled space-time)"]) == pytest.approx(2.0, abs=0.01)
    assert float(fit["C_P fit asymptote (rev 4)"]) == pytest.approx(0.5, abs=2e-4)
    series = table(built["out"], "mesh_series")
    assert [r["steps/rev"] for r in series] == ["20", "40", "80", "160"]
    assert [r["cells"] for r in series] == ["2,363,760", "350", "n/a", "n/a"]   # checkMesh, decomposePar sum, none
    assert float(series[0]["h [m]"]) == pytest.approx(2 * math.pi * R / 0.95 / 20, abs=0.01)
    assert float(series[0]["C_P rev 4"]) > float(series[-1]["C_P rev 4"])
    summary = json.loads((built["out"] / "summary.json").read_text())
    assert len(summary["mesh"]["step_pct"]) == 3
    assert all(step < 0 for step in summary["mesh"]["step_pct"])


def test_references_derived_coefficients_and_converged_olaf_profile(built):
    refs = {r["reference"]: r for r in table(built["out"], "rotor_references")}
    wisdem = refs["WISDEM (published)"]
    assert float(wisdem["C_P from shaft torque"]) == pytest.approx(0.4618, abs=1e-4)
    assert float(wisdem["C_T from shaft thrust"]) == pytest.approx(0.7718, abs=1e-4)
    olaf = refs["OLAF (free vortex wake)"]
    assert float(olaf["C_T from shaft thrust"]) == pytest.approx(0.9, abs=1e-4)   # != reported 0.8288
    assert float(olaf["C_P from shaft torque"]) == pytest.approx(0.5, abs=1e-4)
    ref_json = json.loads((built["out"] / "summary.json").read_text())["references"]["olaf"]
    assert ref_json["ct_derived_pct"] == pytest.approx(100 * (0.9 - 0.8288) / 0.8288, abs=1e-3)
    assert ref_json["cp_derived_pct"] == pytest.approx(100 * (0.5 - 0.5312) / 0.5312, abs=1e-3)
    assert refs["CCBlade BEM"]["C_P"] == "0.4910"
    assert refs["CCBlade BEM"]["C_T"] == "0.7934"
    forces = refs["OLAF, force-integrated"]
    radius = [rr * R for rr in STATIONS]
    fy = []
    for rr, fn, ft in zip(STATIONS, FN, FT):
        theta = math.radians(twist(rr))
        fy.append(fn * math.sin(theta) + (ft / 2) * math.cos(theta))
    torque = 3 * sum(0.5 * (fy[i] * radius[i] + fy[i + 1] * radius[i + 1]) * (radius[i + 1] - radius[i])
                     for i in range(len(radius) - 1))
    assert float(forces["C_P"]) == pytest.approx(torque * OMEGA / P_DYN, abs=1e-4)


def test_controlled_pairs_are_ratios_of_the_means(built):
    rows = {r["pair"]: r for r in table(built["out"], "model_pairs")}
    pair = rows["ASM over ALM, D&S tip + Glauert root"]
    cp_asm, cp_alm = (0.61 + 0.60) / 2, (0.565 + 0.56) / 2
    assert float(pair["C_P [%]"]) == pytest.approx(100 * (cp_asm - cp_alm) / cp_alm, abs=0.01)
    assert pair["mean of revs B / A"] == "5-6 / 5-6"
    glauert = rows["ASM over ALM, Glauert tip + root"]
    assert float(glauert["C_P B"]) == pytest.approx(0.58, abs=1e-4)
    # pairs whose arms are not on disk are listed missing, not filled
    assert "Du-Selig rotational augmentation on over off" not in rows
    availability = {r["dataset"]: r["status"] for r in table(built["out"], "data_availability")}
    assert availability["pair: Du-Selig rotational augmentation on over off"] == "missing"
    # the body table keeps the blade-model and tip-treatment pairs only, in the order and with the values of the full table
    main = table(built["out"], "model_pairs_main")
    assert [r["pair"] for r in main] == ["ASM over ALM, Glauert tip + root", "ASM over ALM, D&S tip + Glauert root"]
    assert main == [r for r in table(built["out"], "model_pairs") if r["pair"] in {m["pair"] for m in main}]


def test_asm_over_alm_bands_use_the_two_run_comparison(built):
    rows = [r for r in table(built["out"], "asm_vs_alm_bands") if r["pair"] == "D&S + Glauert root"]
    pooled = {r["band r/R"]: r for r in rows}["0.1-1"]       # the pooled span of the five bands
    assert pooled["stations"] == "5"
    assert float(pooled["c_n ASM/ALM"]) == pytest.approx(1.04, abs=1e-4)
    assert float(pooled["d alpha [deg]"]) == pytest.approx(0.04 * sum(ALPHA) / 5, abs=0.01)


def test_spanwise_band_means_and_ratios(built):
    rows = table(built["out"], "spanwise_bands")
    pooled = [r for r in rows if r["run"].startswith("ALM, D&S") and r["band r/R"] == "0.3-0.9"][0]
    assert pooled["stations"] == "3"                      # r/R 0.35, 0.5, 0.7
    assert float(pooled["alpha [deg]"]) == pytest.approx(sum(ALPHA[1:4]) / 3, abs=0.01)
    assert float(pooled["c_n"]) == pytest.approx(sum(CN[1:4]) / 3, abs=1e-4)
    ccb_cn = [CN[i] / 1.04 for i in (1, 2, 3)]
    assert float(pooled["c_n / CCBlade"]) == pytest.approx(sum(CN[1:4]) / 3 / (sum(ccb_cn) / 3), abs=1e-3)
    assert float(pooled["d alpha vs CCBlade [deg]"]) == pytest.approx(0.5, abs=0.01)
    # OLAF is rotated from the chord frame into the rotor plane before the ratio is formed
    cx = []
    for rr in (0.35, 0.5, 0.7):
        theta = math.radians(twist(rr))
        cx.append(1.2 * math.cos(theta) - 0.1 * math.sin(theta))
    assert float(pooled["c_n / OLAF"]) == pytest.approx(sum(CN[1:4]) / 3 / (sum(cx) / 3), abs=2e-3)
    asm = [r for r in rows if r["run"].startswith("ASM, D&S") and r["band r/R"] == "0.3-0.9"][0]
    assert float(asm["c_n"]) == pytest.approx(1.04 * sum(CN[1:4]) / 3, abs=1e-3)
    stats = [r for r in table(built["out"], "spanwise_stats")
             if r["run"].startswith("ALM, D&S") and r["reference"] == "CCBlade BEM" and r["quantity"] == "alpha [deg]"][0]
    assert float(stats["mean alpha diff [deg]"]) == pytest.approx(0.5, abs=0.01)


def test_reference_setup_is_read_from_the_input_files(built):
    rows = {r["input"]: r for r in table(built["out"], "reference_setup")}
    assert rows["AeroDyn15: Wake_Mod"]["OpenFAST BEM"] == "1" and rows["AeroDyn15: Wake_Mod"]["OLAF"] == "3"
    assert rows["ElastoDyn: ShftTilt"]["OLAF"] == "-6.0"
    assert rows["ElastoDyn: PreCone(1)"]["OLAF"] == "-4.0"
    summary = json.loads((built["out"] / "summary.json").read_text())["reference_setup"]
    assert summary["cos3_tilt"] == pytest.approx(math.cos(math.radians(6.0)) ** 3, abs=1e-12)
    assert summary["cos2_tilt"] == pytest.approx(math.cos(math.radians(6.0)) ** 2, abs=1e-12)


def test_tilt_adjustment_is_cos_cubed_of_the_reference_tilt(built):
    rows = {r["run"]: r for r in table(built["out"], "tilt_adjusted")}
    alm = rows["ALM, D&S tip, 20 rev"]
    cp = (0.565 + 0.56) / 2
    cos3 = math.cos(math.radians(6.0)) ** 3
    assert float(alm["C_P x cos^3(tilt)"]) == pytest.approx(cp * cos3, abs=1e-4)
    assert float(alm["vs OLAF [%]"]) == pytest.approx(100 * (cp * cos3 - 0.5312) / 0.5312, abs=0.05)


def test_olaf_store_provenance_table_shows_agreement(built):
    rows = table(built["out"], "olaf_store_vs_15rev")
    assert [r["band r/R"] for r in rows][-1] == "0.3-0.9"
    for row in rows:
        # the committed block is imported from olaf-15rev: every band mean agrees
        assert float(row["store alpha [deg]"]) == pytest.approx(float(row["15rev alpha [deg]"]), abs=1e-3)
        assert float(row["store cx"]) == pytest.approx(float(row["15rev cx"]), abs=1e-3)
        assert float(row["store cy"]) == pytest.approx(float(row["15rev cy"]), abs=1e-3)
        for key in ("alpha diff [%]", "cx diff [%]", "cy diff [%]"):
            assert abs(float(row[key])) < 0.1, (row["band r/R"], key)
    caption = (built["out"] / "olaf_store_vs_15rev.md").read_text(encoding="utf-8")
    assert "olaf-rated" not in caption
    assert "reference/olaf-15rev" in caption and "provenance" in caption.lower()


def test_store_option_replaces_the_data_root_store(built):
    stale = built["base"] / "alt-store" / "stale-references.csv"
    write(stale, store_text(olaf="stale", cp_rotor=0.4999))
    out = built["base"] / "out_store"
    result = run_tool(built["paths"], out, "--store", str(stale))
    assert result.returncode == 0, result.stderr
    pooled = [r for r in table(out, "olaf_store_vs_15rev") if r["band r/R"] == "0.3-0.9"][0]
    # the option's store (2x loads) is the one read, not <data-root>/analysis/spanwise-references.csv
    assert float(pooled["store cx"]) > float(pooled["15rev cx"]) * 1.5
    assert float(pooled["cx diff [%]"]) < -30.0
    availability = {r["dataset"]: r for r in table(out, "data_availability")}
    assert availability["spanwise reference store"]["path"] == str(stale)
    assert availability["spanwise reference store"]["status"] == "found"
    cp = [r for r in table(out, "rotor_references") if r["reference"].startswith("CCBlade")]
    assert cp and float(cp[0]["C_P"]) == pytest.approx(0.4999, abs=1e-6)


def test_default_store_is_the_data_root_analysis_copy(built):
    availability = {r["dataset"]: r for r in table(built["out"], "data_availability")}
    default = built["paths"]["root"] / "analysis" / "spanwise-references.csv"
    assert availability["spanwise reference store"]["path"] == str(default)
    cp = [r for r in table(built["out"], "rotor_references") if r["reference"].startswith("CCBlade")]
    assert float(cp[0]["C_P"]) == pytest.approx(0.4910, abs=1e-6)


def test_store_option_with_an_absent_file_is_an_input_error(built):
    out = built["base"] / "out_nostore"
    result = run_tool(built["paths"], out, "--store", str(built["base"] / "absent.csv"))
    assert result.returncode == 2
    assert "--store" in result.stderr and "absent.csv" in result.stderr and "is not a file" in result.stderr
    assert "Traceback" not in result.stderr
    assert not out.exists()


def test_integrated_power_of_the_alm_profile(built):
    rows = {r["run"]: r for r in table(built["out"], "torque_distribution")}
    alm = rows["ALM, D&S tip, 20 rev"]
    dr = SPAN / 5
    expected = sum(3 * RHO * FT[i] * (STATIONS[i] * R) * dr for i in range(5)) * OMEGA / P_DYN
    assert float(alm["integrated C_P"]) == pytest.approx(expected, abs=1e-4)
    bands = [float(alm[k]) for k in alm if k.startswith("band ")]
    assert sum(bands) == pytest.approx(expected, abs=2e-4)


def test_torque_excess_is_run_minus_olaf_by_band(built):
    rows = {r["run"]: r for r in table(built["out"], "torque_excess")}
    alm = rows["ALM, D&S tip, 20 rev"]
    dist = {r["run"]: r for r in table(built["out"], "torque_distribution")}
    for band in ("band 0.3-0.5", "band 0.7-0.9"):
        expected = float(dist["ALM, D&S tip, 20 rev"][band]) - float(dist["OLAF (force-integrated)"][band])
        assert float(alm[band]) == pytest.approx(expected, abs=2e-4)
    assert float(alm["total excess"]) == pytest.approx(
        float(dist["ALM, D&S tip, 20 rev"]["integrated C_P"])
        - float(dist["OLAF (force-integrated)"]["integrated C_P"]), abs=2e-4)


def test_literature_context_compares_the_alm_to_the_cited_values(built):
    rows = {r["source"]: r for r in table(built["out"], "literature_context")}
    miroux = [r for k, r in rows.items() if k.startswith("[Miroux2024] OpenFOAM")][0]
    assert miroux["C_P"] == "0.527" and miroux["C_T"] == "0.804" and miroux["thrust [MN]"] == "2.50"
    cp = (0.565 + 0.56) / 2
    assert float(miroux["ALM, D&S tip: C_P over it [%]"]) == pytest.approx(100 * (cp - 0.527) / 0.527, abs=0.05)
    assert "Table 4.5" in miroux["where"]


def test_iea22_state_is_reported(built):
    rows = {r["case"]: r for r in table(built["out"], "iea22_rotor")}
    assert rows["OpenFAST OLAF (double precision)"]["C_P"] == "0.4560"
    assert "C_P (reported)" in rows["OpenFAST OLAF (double precision)"]       # one vocabulary: reported / from loads
    assert not any("AeroDyn norm" in key for key in rows["OpenFAST OLAF (double precision)"])
    alm = rows["ALM, D&S tip"]
    assert alm["C_P"] == "0.4968" and alm["C_T"] == "0.6577"
    summary = json.loads((built["out"] / "summary.json").read_text())
    assert summary["iea22"]["alm_vs"]["olaf"]["cp_pct"] == pytest.approx(100 * (0.4968 - 0.4560) / 0.4560, abs=1e-6)
    bands = {(r["reference"], r["band r/R"]): r for r in table(built["out"], "iea22_bands")}
    assert bands[("BEM", "0.95-1")]["c_n ratio"] == "1.200"


def test_data_root_is_read_only_and_asm_mesh_is_never_read(built):
    assert built["after"] == built["before"]
    out = built["out"]
    blob = "".join(p.read_text(errors="ignore") for p in out.glob("*") if p.suffix in (".md", ".csv", ".json"))
    assert "asm-mesh" not in blob.lower() and "asm_mesh" not in blob.lower()
    assert "0.1100" not in blob and "0.1200" not in blob      # the poisoned cp values never appear
    assert "ASM+mesh" not in blob


def test_outputs_are_deterministic(built):
    assert built["again"].returncode == 0
    other = built["base"] / "out_again"
    names = sorted(p.name for p in built["out"].glob("*") if p.suffix in (".csv", ".md", ".json"))
    assert names
    for name in names:
        assert (built["out"] / name).read_bytes() == (other / name).read_bytes(), name


def test_missing_dataset_is_reported_never_invented(tmp_path):
    paths = build_data_root(tmp_path)
    for victim in ("20rev-alm", "20rev-asm"):
        for item in sorted((paths["t19"] / victim).rglob("*"), reverse=True):
            item.unlink() if item.is_file() else item.rmdir()
        (paths["t19"] / victim).rmdir()
    out = tmp_path / "out"
    result = run_tool(paths, out)
    assert result.returncode == 0, result.stderr
    assert "missing: ALM, D&S tip, 20 rev" in result.stdout
    availability = {r["dataset"]: r["status"] for r in table(out, "data_availability")}
    assert availability["ALM, D&S tip, 20 rev"] == "missing"
    assert availability["ASM, D&S tip, 20 rev"] == "missing"
    labels = [r["run"] for r in table(out, "long_runs")]
    assert "ALM, D&S tip, 20 rev" not in labels and "ALM, Glauert tip, 20 rev" in labels
    assert not (out / "spanwise_t19_alm.csv").exists()
    summary = json.loads((out / "summary.json").read_text())
    assert "t19_alm" not in summary["long_runs"]


def test_unusable_data_root_exits_2(tmp_path):
    result = subprocess.run([sys.executable, "-I", str(TOOL), "--data-root", str(tmp_path / "nope"),
                             "--out", str(tmp_path / "out")], capture_output=True, text=True, check=False)
    assert result.returncode == 2
    assert "is not a directory" in result.stderr
    assert not (tmp_path / "out").exists()


def test_iea22_absent_is_a_noted_gap(tmp_path):
    paths = build_data_root(tmp_path)
    out = tmp_path / "out"
    result = run_tool(paths, out, "--iea22-root", str(tmp_path / "no-iea22"), iea22=False)
    assert result.returncode == 0, result.stderr
    availability = {r["dataset"]: r for r in table(out, "data_availability")}
    assert availability["IEA-22 analysis"]["status"] == "missing"
    assert not (out / "iea22_rotor.csv").exists()


def test_documented_lost_runs_are_listed_as_lost_and_never_used(built):
    availability = {r["dataset"]: r for r in table(built["out"], "data_availability")}
    lost = availability["documented-lost runs iea15mw-alm-20rev"]
    assert lost["status"] == "lost"
    assert "2026-10-09" in lost["detail"]
    assert all("asm-mesh" not in name for name in availability)
    # a surviving summary FILE with the pattern's prefix is not a surviving run directory
    summary_file = built["paths"]["root"] / "runs" / "iea15mw-scale-summary.csv"
    summary_file.write_text("x\n")
    try:
        out0 = built["base"] / "out_file"
        assert run_tool(built["paths"], out0).returncode == 0
        file_case = {r["dataset"]: r for r in table(out0, "data_availability")}
        assert file_case["documented-lost runs iea15mw-scale-*"]["status"] == "lost"
    finally:
        summary_file.unlink()
    # a run that reappears on disk is reported present, not lost
    (built["paths"]["root"] / "runs" / "iea15mw-alm-20rev").mkdir()
    try:
        out = built["base"] / "out_present"
        assert run_tool(built["paths"], out).returncode == 0
        again = {r["dataset"]: r for r in table(out, "data_availability")}
        assert again["documented-lost runs iea15mw-alm-20rev"]["status"] == "present"
    finally:
        (built["paths"]["root"] / "runs" / "iea15mw-alm-20rev").rmdir()


# ---------------------------------------------------------------- --update-section
SECTION = (
    "# Section\r\nintro \u00e9 text  \n\n"
    "<!-- BEGIN table:operating_point -->\nSTALE TABLE\n<!-- END table:operating_point -->\n\n"
    "middle line with trailing spaces   \n"
    "cp is <!-- BEGIN value:long_runs/t19_alm/cp|.4f -->0.0000<!-- END value:long_runs/t19_alm/cp|.4f --> "
    "and the first mesh has <!-- BEGIN value:mesh/cells/m0|,d -->0<!-- END value:mesh/cells/m0|,d --> cells.\n\n"
    "<!-- BEGIN table:long_runs -->\n<!-- END table:long_runs -->\n"
    "tail without final newline"
)
MARKER_RE = r"<!-- (?:BEGIN|END) (?:table|value):.*? -->"


def run_update(paths, out, section: Path, *extra):
    return run_tool(paths, out, "--update-section", str(section), *extra)


def outside_markers(text: str):
    """The text with every marked block (markers included) cut out."""
    import re

    text = re.sub(r"<!-- BEGIN table:(\w+) -->.*?<!-- END table:\1 -->", "<T>", text, flags=re.S)
    return re.sub(r"<!-- BEGIN value:(.+?) -->.*?<!-- END value:\1 -->", "<V>", text)


def test_update_section_refreshes_blocks_and_leaves_the_rest_byte_identical(tmp_path):
    paths = build_data_root(tmp_path)
    section = tmp_path / "section.md"
    section.write_bytes(SECTION.encode("utf-8"))
    before = section.read_bytes()
    out = tmp_path / "out"
    result = run_update(paths, out, section)
    assert result.returncode == 0, result.stderr
    after = section.read_bytes()
    assert outside_markers(after.decode("utf-8")) == outside_markers(before.decode("utf-8"))
    text = after.decode("utf-8")
    assert "STALE TABLE" not in text
    # the block is the generated table verbatim, followed by its source line
    op = (out / "operating_point.md").read_text(encoding="utf-8")
    assert f"<!-- BEGIN table:operating_point -->\n{op}\n*Provenance: App. C.1.*\n" \
           "<!-- END table:operating_point -->" in text
    assert "*Source:" not in text
    lr = (out / "long_runs.md").read_text(encoding="utf-8")
    assert lr in text
    summary = json.loads((out / "summary.json").read_text())
    cp = f"{summary['long_runs']['t19_alm']['cp']:.4f}"
    assert f"<!-- BEGIN value:long_runs/t19_alm/cp|.4f -->{cp}<!-- END value:long_runs/t19_alm/cp|.4f -->" in text
    assert "<!-- BEGIN value:mesh/cells/m0|,d -->2,363,760<!-- END value:mesh/cells/m0|,d -->" in text
    assert "\r\n" in text and text.endswith("tail without final newline")


def test_update_section_is_idempotent(tmp_path):
    paths = build_data_root(tmp_path)
    section = tmp_path / "section.md"
    section.write_bytes(SECTION.encode("utf-8"))
    assert run_update(paths, tmp_path / "out", section).returncode == 0
    first = section.read_bytes()
    assert run_update(paths, tmp_path / "out2", section).returncode == 0
    assert section.read_bytes() == first


@pytest.mark.parametrize("bad, message", [
    ("<!-- BEGIN table:no_such_table -->\n<!-- END table:no_such_table -->\n", "no_such_table"),
    ("<!-- BEGIN value:long_runs/nope/cp|.4f -->x<!-- END value:long_runs/nope/cp|.4f -->\n", "long_runs/nope/cp"),
    ("<!-- BEGIN table:operating_point -->\nno end marker\n", "unbalanced"),
    ("stray <!-- END table:operating_point -->\n", "unbalanced"),
    ("<!-- BEGIN table:operating_point -->\n<!-- END table:long_runs -->\n", "unbalanced"),
    ("<!-- BEGIN table:operating_point -->\n<!-- BEGIN table:long_runs -->\n<!-- END table:long_runs -->\n"
     "<!-- END table:operating_point -->\n", "unbalanced"),
])
def test_update_section_errors_leave_the_file_untouched(tmp_path, bad, message):
    paths = build_data_root(tmp_path)
    section = tmp_path / "section.md"
    text = "keep me\n<!-- BEGIN table:long_runs -->\nold\n<!-- END table:long_runs -->\n" + bad
    section.write_text(text, encoding="utf-8")
    result = run_update(paths, tmp_path / "out", section)
    assert result.returncode == 2
    assert message in result.stderr
    assert "--update-section" in result.stderr or "section" in result.stderr
    assert section.read_text(encoding="utf-8") == text            # nothing half-written


def test_update_section_missing_file_exits_2(tmp_path):
    paths = build_data_root(tmp_path)
    result = run_update(paths, tmp_path / "out", tmp_path / "absent.md")
    assert result.returncode == 2
    assert "absent.md" in result.stderr and "does not exist" in result.stderr


def test_rotor_agreement_brief_table_is_generated(built):
    rows = table(built["out"], "rotor_agreement_brief")
    assert list(rows[0].keys())[0] == "run" and "C_P vs OLAF (free vortex wake) [%]" in rows[0]
    full = {r["run"]: r for r in table(built["out"], "rotor_agreement")}
    for row in rows:
        assert row["C_P vs CCBlade BEM [%]"] == full[row["run"]]["C_P vs CCBlade BEM [%]"]


# ------------------------------------------------- revision of the report section (T11)
FOUR = ("ALM, D&S tip, 20 rev", "ASM, D&S tip, 20 rev", "ALM, Glauert tip, 20 rev", "ASM, Glauert tip, 20 rev")
JARGON = ("M3 snappy", "dt arm", "t19", "asm_g", "asm_ds_pre", "ctrl", "ds_cont", "L2", "v1.3-class", "v1.4",
          "plateau")
#: tables that carry paths (data_availability) or the run-name map (label_map) may name run directories
PATH_TABLES = ("data_availability", "label_map")


def test_labels_are_descriptive_and_free_of_run_names(built):
    out = built["out"]
    for path in sorted(out.glob("*.csv")):
        if path.stem in PATH_TABLES or path.name.startswith("spanwise_t19") or path.name.startswith("spanwise_asm") \
                or path.name == "spanwise_m3.csv":
            continue
        text = path.read_text(encoding="utf-8")
        for word in JARGON:
            assert word not in text, (path.name, word)
    labels = {r["run"] for r in table(out, "long_runs")}
    assert set(FOUR) <= labels


def test_drift_is_the_change_at_the_last_complete_revolution(built):
    rows = {r["run"]: r for r in table(built["out"], "long_runs")}
    alm = rows["ALM, D&S tip, 20 rev"]
    expected = 100 * (0.56 - 0.565) / 0.565                  # revolution 6 over revolution 5
    assert float(alm["drift δ_n [%/rev]"]) == pytest.approx(expected, abs=0.002)
    summary = json.loads((built["out"] / "summary.json").read_text())["long_runs"]["t19_alm"]
    assert summary["drift_pct_per_rev"] == pytest.approx(expected, abs=1e-6)
    assert summary["drift_rev"] == 6
    ts = {r["arm"]: r for r in table(built["out"], "timestep_check")}
    dt_arm = ts["dt = 0.0187 s"]["drift δ_n [%/rev]"]
    assert float(dt_arm) == pytest.approx(100 * (0.5 + 0.02 * 0.5**16 - (0.5 + 0.02 * 0.5**15))
                                          / (0.5 + 0.02 * 0.5**15), abs=1e-4)
    text = (built["out"] / "long_runs.md").read_text(encoding="utf-8")
    assert "plateau" not in text and "mean of revolutions" in text


def test_asymptote_gap_and_the_model_definition_band_are_in_the_summary(built):
    summary = json.loads((built["out"] / "summary.json").read_text())
    m3 = summary["long_runs"]["m3"]
    assert m3["asymptote_gap_pct"] == pytest.approx(100 * (m3["asymptote"] - m3["cp"]) / m3["cp"], abs=1e-9)
    assert m3["asymptote_gap_pct"] < 0
    assert summary["long_runs"]["t19_alm"]["asymptote_gap_pct"] is None      # linear decay: no geometric limit
    assert summary["model_definition_band"] == {"lo": 0.476, "hi": 0.546}


def test_reference_interval_lists_every_value_with_its_provenance(built):
    rows = table(built["out"], "reference_interval")
    cp = {(r["reference"], r["provenance"]): r for r in rows if r["quantity"] == "C_P"}
    assert float(cp[("WISDEM (published)", "reported")]["value"]) == pytest.approx(0.4618, abs=1e-4)
    assert float(cp[("OLAF (free vortex wake)", "from shaft loads")]["value"]) == pytest.approx(0.5, abs=1e-4)
    assert ("OLAF, force-integrated", "force-integrated") in cp
    bem = [r for k, r in cp.items() if k[0].startswith("OpenFAST BEM")]
    assert bem and all(r["used in interval"] == "no" for r in bem)
    assert all("10.59" in r["operating point"] and "7.56" in r["operating point"] for r in bem)
    assert all(r["used in interval"] == "yes" for k, r in cp.items() if not k[0].startswith(("OpenFAST BEM", "interval")))
    interval = json.loads((built["out"] / "summary.json").read_text())["reference_interval"]
    olaf_cp = [float(cp[("OLAF (free vortex wake)", "reported")]["value"]),
               float(cp[("OLAF (free vortex wake)", "from shaft loads")]["value"]),
               float(cp[("OLAF, force-integrated", "force-integrated")]["value"])]
    assert interval["cp"]["olaf"]["lo"] == pytest.approx(min(olaf_cp), abs=1e-4)
    assert interval["cp"]["olaf"]["hi"] == pytest.approx(0.5312, abs=1e-4)
    assert interval["cp"]["olaf"]["lo_source"] in ("force-integrated", "from shaft loads")
    codes = olaf_cp + [0.4618, 0.4910]                      # + WISDEM and CCBlade at the CFD operating point
    assert interval["cp"]["spread"]["lo"] == pytest.approx(min(codes), abs=1e-4)
    assert interval["cp"]["spread"]["hi"] == pytest.approx(0.5312, abs=1e-4)
    assert interval["ct"]["olaf"]["hi"] == pytest.approx(0.9, abs=1e-4)            # shaft thrust of the fixture
    assert interval["ct"]["olaf"]["hi_source"] == "from shaft loads"
    assert interval["ct"]["spread"]["hi"] == pytest.approx(0.9, abs=1e-4)
    # the interval rows close the table
    last = [r for r in rows if r["quantity"] == "C_P" and r["reference"].startswith("interval")]
    assert [r["reference"] for r in last] == ["interval: OLAF", "interval: all codes at the CFD point"]


def test_references_table_flags_the_bem_operating_point(built):
    refs = {r["reference"]: r for r in table(built["out"], "rotor_references")}
    assert refs["OLAF (free vortex wake)"]["operating point"] == "same as CFD"
    bem = refs["OpenFAST BEM (10.59 m/s / 7.56 rpm)"]
    assert bem["operating point"] == "different (10.59 m/s, 7.56 rpm)"


def test_rotor_main_is_the_four_configurations_against_the_interval(built):
    rows = table(built["out"], "rotor_main")
    assert [r["configuration"] for r in rows] == list(FOUR)
    interval = json.loads((built["out"] / "summary.json").read_text())["reference_interval"]
    long = {r["run"]: r for r in table(built["out"], "long_runs")}
    for row in rows:
        full = long[row["configuration"]]
        assert row["C_P"] == full["C_P"] and row["C_T"] == full["C_T"]
        assert row["drift δ_n [%/rev]"] == full["drift δ_n [%/rev]"]
        cp = float(full["C_P"])
        lo, hi = interval["cp"]["olaf"]["lo"], interval["cp"]["olaf"]["hi"]
        word = "above" if cp > hi else "below" if cp < lo else "inside"
        expected = f"{100 * (cp - hi) / hi:+.1f} to {100 * (cp - lo) / lo:+.1f} ({word})"
        assert row["C_P over OLAF interval [%]"] == expected, row["configuration"]
        ct = float(full["C_T"])
        lo, hi = interval["ct"]["olaf"]["lo"], interval["ct"]["olaf"]["hi"]
        word = "above" if ct > hi else "below" if ct < lo else "inside"
        assert row["C_T over OLAF interval [%]"] == \
            f"{100 * (ct - hi) / hi:+.1f} to {100 * (ct - lo) / lo:+.1f} ({word})"
    tilt = {r["run"]: r for r in table(built["out"], "tilt_adjusted")}
    for row in rows:
        assert row["C_P x cos^3(tilt) over OLAF reported [%]"] == tilt[row["configuration"]]["vs OLAF [%]"]
    summary = json.loads((built["out"] / "summary.json").read_text())["rotor_interval"]
    assert summary["t19_alm"]["cp_vs_olaf_top_pct"] == pytest.approx(
        100 * (float(long["ALM, D&S tip, 20 rev"]["C_P"]) - interval["cp"]["olaf"]["hi"]) / interval["cp"]["olaf"]["hi"],
        abs=0.01)
    assert summary["t19_alm"]["cp_position"] in ("above", "inside", "below")


def test_mesh_evidence_is_labelled_screening_with_its_degrees_of_freedom(built):
    out = built["out"]
    screening = table(out, "mesh_screening")
    assert [r["mesh"] for r in screening] == ["mesh M0 (uniform D/32)", "mesh M1 (uniform D/48)",
                                              "mesh M2 (uniform D/64)", "mesh M3 (snappy refinement)"]
    assert list(screening[0]) == ["mesh", "cells", "h [m]", "dt [s]", "steps/rev", "C_P rev 4",
                                  "drift δ_4 [%/rev]"]
    series = table(out, "mesh_series")
    assert [r["mesh"] for r in series] == [r["mesh"] for r in screening]
    for name in ("mesh_screening", "mesh_series", "mesh_fit"):
        text = (out / f"{name}.md").read_text(encoding="utf-8").lower()
        assert "screening" in text, name
        assert "convergence study" not in text.replace("not a convergence study", ""), name
    fit = {r["quantity"]: r["value"] for r in table(out, "mesh_fit")}
    assert fit["degrees of freedom"] == "1"
    assert "remainder of the finest mesh over the fit asymptote [%]" in fit
    assert "rev-4" in (out / "mesh_fit.md").read_text(encoding="utf-8")
    assert json.loads((out / "summary.json").read_text())["mesh"]["fit"]["dof"] == 1


def test_epsilon_over_chord_follows_the_rendered_mesh_factor(built):
    out = built["out"]
    h = (PERIOD / 8) * OMEGA * R / 0.95                         # the t19 fixture: 8 rows per revolution
    rows = table(out, "epsilon_ratio")
    first = rows[0]
    assert float(first["chord [m]"]) == pytest.approx(5.0, abs=1e-3)
    assert float(first["epsilon [m]"]) == pytest.approx(2 * h, abs=0.01)
    assert float(first["epsilon/c"]) == pytest.approx(2 * h / 5.0, abs=0.01)
    assert float(first["chord/h"]) == pytest.approx(5.0 / h, abs=0.01)
    config = json.loads((out / "summary.json").read_text())["configuration"]["iea"]
    assert config["sampling_points"] == 16
    assert config["sampling_radius_over_epsilon"] == pytest.approx(3.3)
    assert config["mesh_factor"] == pytest.approx(1.0)
    assert config["epsilon_m"] == pytest.approx(2 * h, abs=0.01)
    assert config["sampling_radius_m"] == pytest.approx(3.3 * 2 * h, abs=0.05)
    assert config["chord_over_h_max"] == pytest.approx(5.0 / h, abs=0.01)
    assert config["quarter_chord_max_m"] == pytest.approx(5.0 / 4, abs=1e-3)
    assert config["steps_per_rev"] == 8
    assert "ring" in (out / "epsilon_ratio.md").read_text(encoding="utf-8")


def test_label_map_ties_each_label_to_its_run_directory(built):
    rows = {r["label"]: r for r in table(built["out"], "label_map")}
    alm = rows["ALM, D&S tip, 20 rev"]
    assert alm["run directory"] == "20rev-alm" and alm["model"] == "ALM" and alm["library"] == "current"
    assert alm["tip/root as rendered"] == "D&S tip + Glauert root"
    glauert = rows["ALM, Glauert tip, 20 rev"]
    assert glauert["run directory"] == "iea15mw-screen-m3-l2" and glauert["library"].startswith("earlier")
    assert glauert["tip/root as rendered"] == "Glauert tip + Glauert root"
    assert rows["ASM, Glauert tip, 20 rev"]["model"] == "ASM"
    mesh = [r for r in rows if r.startswith("mesh M")]
    assert len(mesh) == 4
    assert all("asm-mesh" not in r["run directory"] for r in rows.values())
    # a run that is not on disk is not in the map
    assert "ALM, Glauert tip + Du-Selig RA, 20 rev" not in rows


def test_spanwise_main_gives_two_ratios_to_olaf_per_band(built):
    rows = table(built["out"], "spanwise_main")
    assert [r["band r/R"] for r in rows] == ["0.1-0.3", "0.3-0.5", "0.5-0.7", "0.7-0.9", "0.9-1", "0.3-0.9"]
    full = {(r["run"], r["band r/R"]): r for r in table(built["out"], "spanwise_bands")}
    for row in rows:
        for tag, label in (("ALM D&S", "ALM, D&S tip, 20 rev"), ("ASM D&S", "ASM, D&S tip, 20 rev"),
                           ("ALM Glauert", "ALM, Glauert tip, 20 rev")):
            source = full.get((label, row["band r/R"]))
            if source is None:                 # an empty band (the fixture's r/R 0.7 station rounds into 0.5-0.7)
                assert row[f"{tag} c_n/OLAF"] == row[f"{tag} c_t/OLAF"] == "n/a"
                continue
            assert row[f"{tag} c_n/OLAF"] == source["c_n / OLAF"]
            assert row[f"{tag} c_t/OLAF"] == source["c_t / OLAF"]


def test_captions_say_what_the_averaging_is(built):
    text = (built["out"] / "long_runs.md").read_text(encoding="utf-8")
    assert "mean of revolutions" in text and "delta_n" in text
    main = (built["out"] / "rotor_main.md").read_text(encoding="utf-8")
    assert "OLAF interval" in main and "force-integrated" in main and "shaft" in main


# ------------------------------------------------- --update-section, several files
BODY = ("# Body\n<!-- BEGIN table:operating_point|Table 3.1 -->\nSTALE\n<!-- END table:operating_point|Table 3.1 -->\n"
        "cp <!-- BEGIN value:long_runs/t19_alm/cp|.4f -->0<!-- END value:long_runs/t19_alm/cp|.4f -->\n")
APPENDIX = ("# Appendix\n<!-- BEGIN table:long_runs|Table C.1 -->\n<!-- END table:long_runs|Table C.1 -->\n"
            "<!-- BEGIN table:mesh_fit -->\n<!-- END table:mesh_fit -->\n")


def run_update_many(paths, out, sections, *extra):
    args = []
    for section in sections:
        args += ["--update-section", str(section)]
    return run_tool(paths, out, *args, *extra)


def test_update_section_refreshes_several_files_with_their_own_source_style(tmp_path):
    paths = build_data_root(tmp_path)
    body, appendix = tmp_path / "03-body.md", tmp_path / "appendix-c-test.md"
    body.write_text(BODY, encoding="utf-8")
    appendix.write_text(APPENDIX, encoding="utf-8")
    result = run_update_many(paths, tmp_path / "out", (body, appendix))
    assert result.returncode == 0, result.stderr
    assert result.stdout.count("updated") == 2
    text_body, text_app = body.read_text(encoding="utf-8"), appendix.read_text(encoding="utf-8")
    # the author's label leads the caption; the body points to App. C.1, the appendix names the CSV
    assert "**Table 3.1. Rated operating point of the IEA 15-240-RWT case**" in text_body
    assert "<!-- BEGIN table:operating_point|Table 3.1 -->" in text_body and "STALE" not in text_body
    assert "*Provenance: App. C.1.*" in text_body and "*Source:" not in text_body
    assert text_body.count("<!-- BEGIN value:") == 1
    assert "**Table C.1. " in text_app
    assert "*Source: `figures/iea/long_runs.csv`.*" in text_app
    assert "*Source: `figures/iea/mesh_fit.csv`.*" in text_app and "Provenance" not in text_app
    first = (body.read_bytes(), appendix.read_bytes())
    assert run_update_many(paths, tmp_path / "out2", (body, appendix)).returncode == 0
    assert (body.read_bytes(), appendix.read_bytes()) == first


def test_update_section_error_in_one_file_writes_neither(tmp_path):
    paths = build_data_root(tmp_path)
    good, bad = tmp_path / "good.md", tmp_path / "bad.md"
    good.write_text(BODY, encoding="utf-8")
    bad.write_text("<!-- BEGIN table:no_such_table -->\n<!-- END table:no_such_table -->\n", encoding="utf-8")
    result = run_update_many(paths, tmp_path / "out", (good, bad))
    assert result.returncode == 2
    assert "no_such_table" in result.stderr and "bad.md" in result.stderr
    assert good.read_text(encoding="utf-8") == BODY and "STALE" in good.read_text(encoding="utf-8")


def test_update_section_missing_second_file_exits_2(tmp_path):
    paths = build_data_root(tmp_path)
    good = tmp_path / "good.md"
    good.write_text(BODY, encoding="utf-8")
    result = run_update_many(paths, tmp_path / "out", (good, tmp_path / "absent.md"))
    assert result.returncode == 2
    assert "absent.md" in result.stderr and "does not exist" in result.stderr
    assert good.read_text(encoding="utf-8") == BODY


def test_iea_configuration_is_read_from_the_rendered_cases(built):
    rows = {r["item"]: r for r in table(built["out"], "iea_configuration")}
    assert list(rows) == ["velocity sampling", "tip and root treatment", "near-tip correction F_Cl", "projection width",
                          "time step", "mesh", "solver and inflow", "averaging", "switched off"]
    iea = {k: v["IEA configuration (this section)"] for k, v in rows.items()}
    assert iea["velocity sampling"].startswith("ALM: ring: 16 points on a circle of radius 3.3 epsilon")
    assert iea["velocity sampling"].endswith("ASM: chord strips (the ring is not used)")
    assert "D&S arms: D&S tip + Glauert root" in iea["tip and root treatment"]
    assert "Glauert arms: Glauert tip + Glauert root" in iea["tip and root treatment"]
    assert iea["near-tip correction F_Cl"].startswith("none")           # no nearTipCorrection block rendered
    assert "m_f = 1" in iea["projection width"] and "epsilon = 2 m_f h" in iea["projection width"]
    assert "8 steps per revolution" in iea["time step"]
    assert iea["averaging"] == "mean of the last 2 revolutions (revs 5-6 of 6)"
    assert rows["velocity sampling"]["production definition (Phase VI)"] == "point at the element"
    caption = (built["out"] / "iea_configuration.md").read_text(encoding="utf-8")
    assert "Phase VI column: quoted from" in caption
    assert "§1.2 and §2.3 of the report" in caption       # section references, not "Sec. 1.6"


BODY_TABLES = ("operating_point", "iea_configuration", "reference_setup", "reference_interval", "mesh_screening",
               "timestep_check", "rotor_main", "model_pairs", "spanwise_main", "torque_excess", "iea22_rotor",
               "reference_interval_brief", "model_pairs_main")


def test_body_table_captions_carry_no_provenance(built):
    """Source paths, code column names and section numbers in the old style belong to the appendix."""
    for name in BODY_TABLES:
        caption = (built["out"] / f"{name}.md").read_text(encoding="utf-8").splitlines()[0]
        for forbidden in ("reference/", "olaf-15rev", "bem-15rev", "odd/tasks", ".csv", "'cd'", "'ct'", "Sec. "):
            assert forbidden not in caption, (name, forbidden)


def test_near_tip_block_in_the_rendered_case_is_reported(tmp_path):
    paths = build_data_root(tmp_path)
    fv = paths["t19"] / "20rev-alm" / "system" / "fvOptions"
    fv.write_text(fv.read_text() + "nearTipCorrection\n{\n    active on;\n}\n", encoding="utf-8")
    out = tmp_path / "out"
    assert run_tool(paths, out).returncode == 0
    rows = {r["item"]: r["IEA configuration (this section)"] for r in table(out, "iea_configuration")}
    assert rows["near-tip correction F_Cl"] == "F_Cl on"
    assert json.loads((out / "summary.json").read_text())["configuration"]["iea"]["near_tip"] is True


def configuration(out: Path) -> dict:
    return {r["item"]: r["IEA configuration (this section)"] for r in table(out, "iea_configuration")}


def test_solver_and_inflow_are_read_from_the_rendered_case(built):
    assert configuration(built["out"])["solver and inflow"] == (
        "pimpleFoam, URANS, kOmegaSST; uniform steady inflow, no shear, no tilt, no yaw; "
        "tower as an actuator line (excluded from the rotor thrust), no nacelle")


def test_yaw_tilt_and_nacelle_follow_the_rendered_case(tmp_path):
    paths = build_data_root(tmp_path)
    fv = paths["t19"] / "20rev-alm" / "system" / "fvOptions"
    yaw = math.radians(10.0)
    text = fv.read_text().replace("freeStreamVelocity (0 10.659 0);",
                                  f"freeStreamVelocity ({10.659 * math.sin(yaw)} {10.659 * math.cos(yaw)} 0);")
    text = text.replace("axis (0 1 0);", f"axis (0 {math.cos(math.radians(6.0))} {math.sin(math.radians(6.0))});")
    fv.write_text(text + "nacelle\n{\n    active on;\n}\n", encoding="utf-8")
    out = tmp_path / "out"
    assert run_tool(paths, out).returncode == 0
    assert configuration(out)["solver and inflow"] == (
        "pimpleFoam, URANS, kOmegaSST; uniform steady inflow, no shear, rotor tilt 6.0 deg, yaw 10.0 deg; "
        "tower as an actuator line (excluded from the rotor thrust), nacelle on")


def test_switched_off_lists_the_models_off_in_the_headline_run(built):
    assert configuration(built["out"])["switched off"] == "dynamic stall; rotational augmentation; added mass"


def test_switched_off_names_the_runs_that_switch_a_model_on(tmp_path):
    paths = build_data_root(tmp_path)
    fv = paths["t19"] / "20rev-asm" / "system" / "fvOptions"
    fv.write_text(fv.read_text().replace("        dynamicStall\n", "        rotationalAugmentation\n        {\n"
                                         "            active on;\n        }\n        dynamicStall\n"), encoding="utf-8")
    out = tmp_path / "out"
    assert run_tool(paths, out).returncode == 0
    assert configuration(out)["switched off"] == (
        'dynamic stall; rotational augmentation (on only in the run "ASM, D&S tip, 20 rev"); added mass')


def test_epsilon_over_chord_stations_follow_the_blade_file(built):
    eps = 2 * (PERIOD / 8) * OMEGA * R / 0.95             # m_f = 1, the t19 fixture's 8 rows per revolution
    width = configuration(built["out"])["projection width"]
    # synthetic blade: r/R 0.1..0.8, chord 5 - 0.4 i; the r/R 0.88 station coincides with the tip and is skipped
    assert width.endswith(f"; epsilon/c = {eps / 5.0:.2f} at the maximum chord (r/R 0.10), {eps / 3.4:.2f} at "
                          f"mid-span (r/R 0.50), {eps / 2.2:.1f} at the tip chord")
    config = json.loads((built["out"] / "summary.json").read_text())["configuration"]["iea"]
    assert config["epsilon_over_chord_at"] == pytest.approx(
        {"max_chord": eps / 5.0, "mid_span": eps / 3.4, "r088": eps / 2.2, "tip": eps / 2.2})
    assert config["chord_over_h_at"]["max_chord"] == pytest.approx(5.0 / (eps / 2))
    assert config["r_over_R_at"] == pytest.approx({"max_chord": 0.1, "mid_span": 0.5, "r088": 0.8, "tip": 0.8})


def test_timestep_caption_names_the_revolutions_of_each_arm(tmp_path):
    paths = build_data_root(tmp_path)
    m3 = paths["root"] / "runs" / "iea15mw-screen-m3-l2"
    n = 160
    history(m3 / "postProcessing" / "turbines" / "159.6232",
            [(r, 2 * n, 0.49 + 0.02 * 0.5 ** (r - 20), 0.78, 0.06) for r in range(21, 25)])
    out = tmp_path / "out"
    assert run_tool(paths, out).returncode == 0
    caption = (out / "timestep_check.md").read_text(encoding="utf-8").splitlines()[0]
    assert "the dt arm is the mean of its revolution 20 alone while the dt/2 arm is the mean of revolutions 23-24" in caption
    assert {r["arm"]: r["revolutions"] for r in table(out, "timestep_check")}["dt/2 = 0.00935 s"] == "23-24"
