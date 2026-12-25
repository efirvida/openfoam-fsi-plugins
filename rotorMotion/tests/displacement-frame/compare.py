#!/usr/bin/env python3
"""Compare the moved points with the closed-form positions.

usage: compare.py WORK    (reads WORK/runs; exit 1 if any check fails)

All errors are maxima of |difference| / |d| over points and written times.
Parallel runs are mapped to serial numbering with pointProcAddressing.
"""
import glob
import math
import os
import re
import sys

OMEGA = math.pi / 2
NSTEPS = 12
EXACT = 1e-10    # closed-form positions, relative to |d|
SOLVER = 1e-8    # quantities that depend on two linear solves


def body(path):
    """Text of a FoamFile list after its header."""
    with open(path) as f:
        text = f.read()
    text = text[text.index("}", text.index("FoamFile")) + 1:]
    return re.sub(r"//[^\n]*", "", text).strip()


def labels(path):
    text = body(path)
    n = re.match(r"(\d+)\s*([({])", text)
    if n.group(2) == "{":
        return [int(text[n.end():text.index("}")])] * int(n.group(1))
    return [int(x) for x in text[n.end():text.rindex(")")].split()]


def points(path):
    text = body(path)
    out = [tuple(map(float, m)) for m in re.findall(
        r"\(([-+\d.eE]+) ([-+\d.eE]+) ([-+\d.eE]+)\)", text)]
    assert len(out) == int(text.split(None, 1)[0]), path
    return out


def faces(path):
    return [[int(x) for x in m.split()]
            for m in re.findall(r"\d+\(([\d ]+)\)", body(path))]


def classify(case):
    """Point sets of the serial mesh."""
    mesh = case + "/constant/polyMesh/"
    x0 = points(mesh + "points")
    fcs = faces(mesh + "faces")
    own = labels(mesh + "owner")
    nei = labels(mesh + "neighbour")
    with open(mesh + "boundary") as f:
        patches = {m.group(1): range(int(m.group(3)), int(m.group(3)) + int(m.group(2)))
                   for m in re.finditer(
                       r"(\w+)\s*\{[^}]*?nFaces\s+(\d+);\s*startFace\s+(\d+);", f.read())}

    def of(name):
        return {p for i in patches.get(name, []) for p in fcs[i]}

    m = re.search(r"movingZone\s*\{.*?cellLabels\s+List<label>\s*(\d+)\s*\(([\d\s]*)\)",
                  body(mesh + "cellZones"), re.S)
    cells = {int(c) for c in m.group(2).split()}
    assert cells and len(cells) == int(m.group(1))
    zone, nonzone = set(), set()
    for i, face in enumerate(fcs):
        adjacent = [own[i]] + ([nei[i]] if i < len(nei) else [])
        for c in adjacent:
            (zone if c in cells else nonzone).update(face)
    iface = of("ifaceIn") | (zone & nonzone)
    assert iface and of("body")
    return {
        "x0": x0,
        "body": of("body"),
        "iface": iface,
        "outside": set(range(len(x0))) - zone,
        "interior": zone - of("body") - iface,
        "farfield": of("farfield"),
        "all": set(range(len(x0))),
    }


def moved(case, np_, step):
    """Points at a written time in serial numbering, and processor mismatch."""
    time = "{:g}".format(0.25 * step)
    if np_ == 1:
        return points("{}/{}/polyMesh/points".format(case, time)), 0.0
    out, gap = {}, 0.0
    procs = glob.glob(case + "/processor*")
    assert len(procs) == np_
    for proc in procs:
        addr = labels(proc + "/constant/polyMesh/pointProcAddressing")
        x = points("{}/{}/polyMesh/points".format(proc, time))
        assert len(addr) == len(x)
        for g, p in zip(addr, x):
            if g in out:
                gap = max(gap, dist(out[g], p))
            out[g] = p
    return [out[i] for i in range(len(out))], gap


def rot(a, p):
    c, s = math.cos(a), math.sin(a)
    return (c * p[0] - s * p[1], s * p[0] + c * p[1], p[2])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dist(a, b):
    return math.sqrt(sum(x * x for x in sub(a, b)))


def worst(x, ids, target, scale):
    return max([dist(x[i], target(i)) for i in ids] or [0.0]) / scale


failed = []


def check(name, value, limit=None):
    ok = "info" if limit is None else ("PASS" if value <= limit else "FAIL")
    if ok == "FAIL":
        failed.append(name)
    print("{:4}  {:60s} {:.3e}".format(ok, name, value))


def main(work):
    runs = work + "/runs/"
    interior = {}
    for variant, d in (("split", (0.03, 0.02, 0.01)),
                       ("split-small", (0.003, 0.002, 0.001)),
                       ("whole", (0.03, 0.02, 0.01)),
                       ("static", (0.03, 0.02, 0.01))):
        nd = math.sqrt(sum(c * c for c in d))
        omega = 0.0 if variant == "static" else OMEGA
        sets = classify(runs + variant + "-body-np1")
        x0 = sets["x0"]
        results = {}
        for frame in ("body", "inertial"):
            for np_ in (1, 4):
                case = "{}{}-{}-np{}".format(runs, variant, frame, np_)
                tag = "{} {} np{}".format(variant, frame, np_)
                x, gaps = [], []
                for step in range(1, NSTEPS + 1):
                    p, gap = moved(case, np_, step)
                    assert len(p) == len(x0)
                    x.append(p)
                    gaps.append(gap / nd)
                results[frame, np_] = x
                errs = {}
                for step, p in enumerate(x, 1):
                    a = omega * 0.25 * step

                    def exact(i):
                        if frame == "body":
                            return rot(a, add(x0[i], d))
                        return add(rot(a, x0[i]), d)

                    def reference(i):
                        return rot(a, x0[i])

                    values = {"body patch = exact": worst(p, sets["body"], exact, nd)}
                    if variant == "whole":
                        values["farfield = R x0"] = worst(p, sets["farfield"], reference, nd)
                    else:
                        values["zone boundary = R x0"] = worst(p, sets["iface"], reference, nd)
                        values["outside zone = x0"] = worst(
                            p, sets["outside"], lambda i: x0[i], nd)
                        values["interior |x - R x0| (diffused, must be > 0)"] = worst(
                            p, sets["interior"], reference, nd)
                    for key, value in values.items():
                        errs[key] = max(errs.get(key, 0.0), value)
                for key, value in errs.items():
                    if key.startswith("interior"):
                        check(tag + ": " + key, value)
                        if not value > 0.1:
                            failed.append(tag + ": no diffused displacement")
                    else:
                        check(tag + ": " + key, value, EXACT)
                if np_ > 1:
                    check(tag + ": processor copies of shared points", max(gaps), EXACT)

            serial, par = results[frame, 1], results[frame, 4]
            check("{} {}: np4 - np1, all points".format(variant, frame),
                  max(worst(p, sets["all"], lambda i: s[i], nd)
                      for s, p in zip(serial, par)), SOLVER)

        # Same d in both runs: x_body - R x0 = R (x_inertial - R x0), for the
        # points that rotate (outside the zone nothing moves).
        for np_ in (1, 4):
            per_step = []
            for step in range(1, NSTEPS + 1):
                a = omega * 0.25 * step
                xb = results["body", np_][step - 1]
                xi = results["inertial", np_][step - 1]
                per_step.append(worst(
                    xi, sets["all"] - (sets["outside"] if variant != "whole" else set()),
                    lambda i: add(rot(a, x0[i]),
                                  rot(-a, sub(xb[i], rot(a, x0[i])))), nd))
            tag = "{} np{}: relation body/inertial".format(variant, np_)
            check(tag + ", step 1", per_step[0], SOLVER)
            if variant == "static":
                check(tag + ", all steps", max(per_step), SOLVER)
            else:
                # The Laplacian is solved on the moved mesh, which differs
                # between the frames by O(d): not exact after step 1.
                check(tag + ", all steps", max(per_step))
                interior[variant, np_] = max(per_step)
    for np_ in (1, 4):
        ratio = interior["split-small", np_] / interior["split", np_]
        check("np{}: relation error ratio d/10 over d (0.1 if O(d))".format(np_),
              ratio, 0.2)

    # Zone interface on processor boundaries against the serial static run
    d = (0.03, 0.02, 0.01)
    nd = math.sqrt(sum(c * c for c in d))
    everything = classify(runs + "static-body-np1")["all"]
    for solver in ("dic", "gamg"):
        err = 0.0
        for step in range(1, NSTEPS + 1):
            serial = moved(runs + "static-body-np1", 1, step)[0]
            par = moved(runs + "cut-{}-np4".format(solver), 4, step)[0]
            err = max(err, worst(par, everything, lambda i: serial[i], nd))
        check("interface cut ({}): np4 - np1, all points".format(solver),
              err, SOLVER)

    print("\n{} failed".format(len(failed)))
    for name in failed:
        print("  " + name)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(os.path.abspath(sys.argv[1])))
