#!/usr/bin/env python3
"""WindIO airfoils -> normalised coordinates, span map and XFOIL Cp tables.

odd/tasks/fsi-surface-pressure-forces.md T6 (S1). Per-airfoil Cp_upper/Cp_lower
tables for the IEA-15/22 blades, computed from the airfoil coordinates in the
WindIO yaml by XFOIL (airfoil_cp_table.py) and written in the `chordwiseCp`
format read by `chordwisePressureTable` (phaseVI/scripts/cpTableToFoam.py).
Nothing is fitted to any measurement or polar.

Subcommands (all exit 2 on a usage/input error):

  list     YAML                         name, relative thickness (yaml and from the
                                        coordinates), TE gap, table/fallback status
  export   YAML OUTDIR                  one normalised `surface,x_over_c,z_over_c`
                                        CSV per airfoil (LE at 0, chord 1; translated
                                        and scaled only, never rotated or smoothed)
  stations YAML --blade-csv CSV -o OUT  per blade station: airfoil_a/airfoil_b and
                                        weight_b (linear blend in span, as the polars:
                                        windIO interpolates between adjacent labels),
                                        table/fallback status of each, optional Re
  tables   YAML --out-dir DIR ...       XFOIL run per eligible airfoil and Re, then
                                        <name>_cp.csv/.foam, convergence.csv, fallback.csv
                                        (an isolated unconverged alpha row is interpolated,
                                        --fill-gap 1, listed in the .foam `interpolatedRows`)

Both WindIO schemas are read: 1.x (`components.blade.outer_shape_bem.airfoil_position`
{grid, labels}, airfoil `relative_thickness`) and 2.x (`components.blade.outer_shape.
airfoils[]` {name, spanwise_position}, airfoil `rthick`).

Fallback (no table) when XFOIL is not reliable: `circular` (name circular or
thickness >= 0.95), `thick` (relative thickness > --max-thickness, default 0.35),
`flatback` (trailing-edge gap > --max-te-gap of the chord, default 0.03). The
thresholds are engineering limits of this tool, not an XFOIL-documented bound; the
consumer falls back to the area split corrected to force/moment (reason noTable).
The trailing edge is never closed to force a table.
"""
import argparse
import csv
import importlib.util
import math
import re as _re
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CPTOOL = HERE / "airfoil_cp_table.py"
CP2FOAM = HERE.parent / "phaseVI" / "scripts" / "cpTableToFoam.py"


class ToolError(Exception):
    pass


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------- yaml
def load_windio(path):
    """Return {'airfoils': [dict], 'stations': [(span, label)]} from a WindIO yaml."""
    try:
        import yaml
    except ImportError:
        raise ToolError("PyYAML is required")
    p = Path(path)
    if not p.is_file():
        raise ToolError(f"{p}: file not found")
    d = yaml.safe_load(p.read_text())
    if not isinstance(d, dict) or not isinstance(d.get("airfoils"), list):
        raise ToolError(f"{p}: no top-level `airfoils` list (not a WindIO airfoil set)")
    afs = []
    for a in d["airfoils"]:
        try:
            x = np.asarray(a["coordinates"]["x"], float)
            y = np.asarray(a["coordinates"]["y"], float)
        except (KeyError, TypeError):
            raise ToolError(f"{p}: airfoil {a.get('name')!r} has no coordinates x/y")
        rt = a.get("relative_thickness", a.get("rthick"))
        up, lo = split_surfaces(x, y)
        afs.append({"name": str(a["name"]), "rthick": None if rt is None else float(rt),
                    "upper": up, "lower": lo})
    blade = ((d.get("components") or {}).get("blade")) or {}
    st = []
    ob = blade.get("outer_shape_bem")
    if isinstance(ob, dict) and "airfoil_position" in ob:
        ap = ob["airfoil_position"]
        st = list(zip((float(g) for g in ap["grid"]), (str(l) for l in ap["labels"])))
    elif isinstance(blade.get("outer_shape"), dict) and "airfoils" in blade["outer_shape"]:
        st = [(float(e["spanwise_position"]), str(e["name"])) for e in blade["outer_shape"]["airfoils"]]
    return {"airfoils": afs, "stations": st}


def split_surfaces(x, y):
    """Closed loop (TE ... LE ... TE) -> (upper, lower), each (n,2) LE->TE, chord 1, LE at 0."""
    ile = int(np.argmin(x))
    x0, c = x[ile], x.max() - x[ile]
    pts = np.column_stack([(x - x0) / c, y / c])
    a, b = pts[:ile + 1][::-1], pts[ile:]
    if a[:, 1].mean() < b[:, 1].mean():
        a, b = b, a
    return a[np.argsort(a[:, 0], kind="stable")], b[np.argsort(b[:, 0], kind="stable")]


def geom_thickness(up, lo):
    g = np.linspace(0, 1, 401)
    return float(np.max(np.interp(g, up[:, 0], up[:, 1]) - np.interp(g, lo[:, 0], lo[:, 1])))


def te_gap(up, lo):
    return float(abs(up[-1, 1] - lo[-1, 1]))


def classify(af, max_thickness=0.35, max_gap=0.03):
    """'table' or 'fallback:<reasons joined by ;>'."""
    t = af["rthick"] if af["rthick"] is not None else geom_thickness(af["upper"], af["lower"])
    why = []
    if af["name"].lower().startswith("circular") or t >= 0.95:
        why.append("circular")
    if te_gap(af["upper"], af["lower"]) > max_gap:
        why.append("flatback")
    if t > max_thickness and "circular" not in why:
        why.append("thick")
    return "fallback:" + ";".join(why) if why else "table"


def _safe(name):
    return _re.sub(r"[^A-Za-z0-9_.-]", "_", name)


# ---------------------------------------------------------------- commands
def cmd_list(a):
    w = load_windio(a.yaml)
    print(f"{'name':24s} {'rthick':>7s} {'geom_t':>7s} {'te_gap':>7s} {'npts':>5s} status")
    for af in w["airfoils"]:
        rt = "nan" if af["rthick"] is None else f"{af['rthick']:.3f}"
        print(f"{af['name']:24s} {rt:>7s} {geom_thickness(af['upper'], af['lower']):7.3f} "
              f"{te_gap(af['upper'], af['lower']):7.4f} {len(af['upper']) + len(af['lower']) - 1:5d} "
              f"{classify(af, a.max_thickness, a.max_te_gap)}")


def cmd_export(a):
    w = load_windio(a.yaml)
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    for af in w["airfoils"]:
        with open(out / f"{_safe(af['name'])}.csv", "w") as f:
            f.write(f"# {af['name']} from {Path(a.yaml).name}; chord 1, LE at (0,0); surfaces LE->TE\n")
            f.write("surface,x_over_c,z_over_c\n")
            for s, arr in (("upper", af["upper"]), ("lower", af["lower"])):
                for x, z in arr:
                    f.write(f"{s},{x:.8f},{z:.8f}\n")
    print(f"wrote {len(w['airfoils'])} airfoils to {out}", file=sys.stderr)


def blend(stations, s):
    """(label_a, label_b, weight_b) at span fraction s (linear between adjacent labels)."""
    g = [p[0] for p in stations]
    if len(g) < 2:
        raise ToolError("fewer than two airfoil positions in the yaml")
    i = max(0, min(len(g) - 2, int(np.searchsorted(g, s, side="right")) - 1))
    s0, s1 = g[i], g[i + 1]
    w = 0.0 if s1 == s0 else min(1.0, max(0.0, (s - s0) / (s1 - s0)))
    la, lb = stations[i][1], stations[i + 1][1]
    return la, lb, (0.0 if la == lb else w)


def cmd_stations(a):
    w = load_windio(a.yaml)
    if not w["stations"]:
        raise ToolError(f"{a.yaml}: no airfoil position grid (airfoil_position / outer_shape.airfoils)")
    status = {af["name"]: classify(af, a.max_thickness, a.max_te_gap) for af in w["airfoils"]}
    lines = [l for l in Path(a.blade_csv).read_text().splitlines() if l.strip() and not l.startswith("#")]
    rows = list(csv.DictReader(lines))
    if not rows or "span_m" not in rows[0]:
        raise ToolError(f"{a.blade_csv}: needs a span_m column")
    span = [float(r["span_m"]) for r in rows]
    smax = max(span)
    hdr = ["station", "r_over_R", "span_frac", "chord_m", "airfoil_a", "airfoil_b", "weight_b",
           "status_a", "status_b", "table_a", "table_b"]
    if a.rpm is not None:
        hdr.append("re")
    with open(a.output, "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(hdr)
        for k, (r, sp) in enumerate(zip(rows, span)):
            frac = sp / smax
            la, lb, wb = blend(w["stations"], frac)
            for l in (la, lb):
                if l not in status:
                    raise ToolError(f"label {l!r} is not in the airfoils list")
            sa, sb = status[la], status[lb]
            row = [k, r["r_over_R"], f"{frac:.4f}", r["chord_m"], la, lb, f"{wb:.4f}", sa, sb,
                   la if sa == "table" else "", lb if sb == "table" else ""]
            if a.rpm is not None:
                rad = float(r.get("radius_m", sp))
                v = math.hypot(a.rpm * 2 * math.pi / 60 * rad, a.wind)
                row.append(f"{float(r['chord_m']) * v / a.nu:.4g}")
            wr.writerow(row)
    print(f"wrote {len(rows)} stations -> {a.output}", file=sys.stderr)


def cmd_tables(a):
    w = load_windio(a.yaml)
    cp = _load(CPTOOL, "airfoil_cp_table")
    foam = _load(CP2FOAM, "cpTableToFoam")
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    conv, fb = [], []
    res = [t for t in a.re.split(",") if t.strip()]
    for af in w["airfoils"]:
        if a.only and af["name"] not in a.only.split(","):
            continue
        st = classify(af, a.max_thickness, a.max_te_gap)
        t = af["rthick"] if af["rthick"] is not None else geom_thickness(af["upper"], af["lower"])
        if st != "table":
            fb.append((af["name"], f"{t:.3f}", f"{te_gap(af['upper'], af['lower']):.4f}", st.split(":")[1]))
            continue
        name = _safe(af["name"])
        with tempfile.TemporaryDirectory(prefix="windio_af_") as tmp:
            geo = Path(tmp) / f"{name}.csv"
            cmd_export_one(af, geo, a.yaml)
            table = out / f"{name}_cp.csv"
            argv = [str(geo), "--re", a.re, "--alpha-start", str(a.alpha_start), "--alpha-stop",
                    str(a.alpha_stop), "--alpha-step", str(a.alpha_step), "--stations", str(a.stations),
                    "--ncrit", str(a.ncrit), "--iter", str(a.iter), "--panels", str(a.panels), "--timeout", str(a.timeout), "-o", str(table)]
            if a.smooth:
                argv += ["--smooth"]
            if a.xfoil:
                argv += ["--xfoil", a.xfoil]
            code = cp.main(argv)
            if code:
                raise ToolError(f"airfoil_cp_table failed for {af['name']} (exit {code})")
            per_re = _split_by_re(table, Path(tmp))
            text = foam.build(per_re, name, None, fill_gap=a.fill_gap)
        (out / f"{name}_cp.foam").write_text(text)
        for r_, (n_ok, n_all) in _counts(table).items():
            conv.append((af["name"], r_, n_ok, n_all))
    with open(out / "convergence.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["airfoil", "re", "converged", "total"])
        wr.writerows(conv)
    with open(out / "fallback.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["airfoil", "relative_thickness", "te_gap", "reason"])
        wr.writerows(fb)
    print(f"{len({c[0] for c in conv})} airfoils with tables, {len(fb)} fallback -> {out}", file=sys.stderr)


def cmd_export_one(af, path, yaml_name):
    with open(path, "w") as f:
        f.write("surface,x_over_c,z_over_c\n")
        for s, arr in (("upper", af["upper"]), ("lower", af["lower"])):
            for x, z in arr:
                f.write(f"{s},{x:.8f},{z:.8f}\n")


def _read_rows(path):
    return list(csv.DictReader(open(path)))


def _split_by_re(table, tmp):
    rows = _read_rows(table)
    outs = []
    for r in sorted({r["re"] for r in rows}, key=float):
        p = Path(tmp) / f"re_{r}.csv"
        with open(p, "w") as f:
            f.write(",".join(rows[0].keys()) + "\n")
            for x in rows:
                if x["re"] == r:
                    f.write(",".join(x.values()) + "\n")
        outs.append(p)
    return outs


def _counts(table):
    c = {}
    for r in _read_rows(table):
        if r["surface"] != "upper" or r["x_over_c"] != _read_rows_first_x(table):
            continue
        ok, n = c.get(r["re"], (0, 0))
        c[r["re"]] = (ok + int(r["converged"]), n + 1)
    return c


def _read_rows_first_x(table):
    with open(table) as f:
        next(f)
        return next(f).split(",")[3]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(s):
        s.add_argument("yaml")
        s.add_argument("--max-thickness", type=float, default=0.35)
        s.add_argument("--max-te-gap", type=float, default=0.03)
    s = sub.add_parser("list"); common(s); s.set_defaults(f=cmd_list)
    s = sub.add_parser("export"); common(s); s.add_argument("outdir"); s.set_defaults(f=cmd_export)
    s = sub.add_parser("stations"); common(s)
    s.add_argument("--blade-csv", required=True)
    s.add_argument("-o", "--output", required=True)
    s.add_argument("--rpm", type=float, help="add a Re column: chord*hypot(omega*radius, wind)/nu")
    s.add_argument("--wind", type=float, default=0.0)
    s.add_argument("--nu", type=float, default=1.5e-5)
    s.set_defaults(f=cmd_stations)
    s = sub.add_parser("tables"); common(s)
    s.add_argument("--out-dir", required=True)
    s.add_argument("--re", default="3e6,6e6,1e7,1.5e7")
    s.add_argument("--alpha-start", type=float, default=-8.0)
    s.add_argument("--alpha-stop", type=float, default=16.0)
    s.add_argument("--alpha-step", type=float, default=1.0)
    s.add_argument("--stations", type=int, default=101)
    s.add_argument("--ncrit", type=float, default=9.0)
    s.add_argument("--iter", type=int, default=200, help="viscous iterations per alpha")
    s.add_argument("--panels", type=int, default=160)
    s.add_argument("--timeout", type=float, default=900)
    s.add_argument("--xfoil")
    s.add_argument("--fill-gap", type=float, default=1.0, metavar="DEG",
                   help="interpolate a single unconverged alpha row bracketed within DEG on each side "
                        "(owner decision L9, default 1; 0 disables), see cpTableToFoam.py")
    s.add_argument("--smooth", action="store_true", help="pass --smooth (XFOIL MDES FILT) to airfoil_cp_table")
    s.add_argument("--only", help="comma separated airfoil names")
    s.set_defaults(f=cmd_tables)
    a = p.parse_args(argv)
    try:
        a.f(a)
    except ToolError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # solver/IO errors from airfoil_cp_table
        if hasattr(e, "code"):
            print(f"error: {e}", file=sys.stderr)
            return e.code
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
