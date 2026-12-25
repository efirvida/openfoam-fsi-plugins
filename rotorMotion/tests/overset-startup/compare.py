#!/usr/bin/env python3
"""Compare the wrapper and stock overset runs produced by run_comparison.sh."""
import pathlib
import re
import sys

NUM = r"[-+]?(?:\d+\.?\d*(?:[eE][-+]?\d+)?|nan|inf)"
TRIPLE = re.compile(rf"\(({NUM}) ({NUM}) ({NUM})\)")


def points(path):
    return [tuple(map(float, m)) for m in TRIPLE.findall(path.read_text())]


def values(path):
    """Internal field of an ascii vol field, flattened."""
    text = path.read_text().split("internalField", 1)[1].split("boundaryField", 1)[0]
    if "nonuniform" in text:
        text = text[text.index("\n(") + 2: text.rindex(")")]
    else:
        text = text.split("uniform", 1)[1]
    return [float(x) for x in re.findall(NUM, text)]


def max_diff(a, b):
    if len(a) != len(b):
        return f"size mismatch {len(a)}/{len(b)}"
    if a and isinstance(a[0], tuple):
        a = [x for p in a for x in p]
        b = [x for p in b for x in p]
    return max((abs(x - y) for x, y in zip(a, b)), default=0.0)


def domains(case):
    return sorted(case.glob("processor*")) or [case]


def last_time(domain):
    times = [d for d in domain.iterdir() if re.fullmatch(r"\d+(\.\d+)?(e-?\d+)?", d.name)]
    return max(times, key=lambda d: float(d.name))


def first_error(log):
    lines = log.read_text(errors="replace").splitlines()
    for i, line in enumerate(lines):
        if re.search(r"FOAM FATAL|FOAM exiting|sigSegv|sigFpe|Segmentation|corrupted|free\(\)|Aborted", line):
            return lines[i: i + 30]
    return []


def solver_lines(log):
    keys = ("Solving for", "continuity errors", "Courant Number", "Overset analysis",
            "calculated", "interpolated", "hole ", "Time = ")
    return [l.strip() for l in log.read_text(errors="replace").splitlines()
            if any(k in l for k in keys) and "ExecutionTime" not in l]


def stencil_counts(lines):
    out = []
    for l in lines:
        m = re.match(r"(calculated|interpolated|hole)\s*:\s*(\d+)", l)
        if m:
            if m[1] == "calculated" or not out:
                out.append({})
            out[-1][m[1]] = int(m[2])
    return out


def describe(work, name, status):
    case = work / "runs" / name
    log = case / "log.solver"
    if not log.exists():
        print(f"{name}: status={status}, no solver log")
        return
    lines = solver_lines(log)
    text = log.read_text(errors="replace")
    steps = len(re.findall(r"(?m)^Time = ", text))
    ended = bool(re.search(r"(?m)^End\b", text))
    counts = stencil_counts(lines)
    uniq = []
    for c in counts:
        if not uniq or uniq[-1] != c:
            uniq.append(c)
    cont = [l for l in lines if "continuity errors" in l]
    check = case / "log.checkMesh"
    verdict = [l.strip() for l in check.read_text(errors="replace").splitlines()
               if re.search(r"Mesh OK|Failed \d+ mesh|FATAL", l)] if check.exists() else []
    print(f"{name}: exit={status} steps={steps} End={ended} checkMesh={verdict}")
    print(f"    stencil updates={len(counts)} first={uniq[:1]} last={uniq[-1:]} distinct={len(uniq)}")
    if cont:
        print(f"    last continuity: {cont[-1]}")
    vg = case / "vg.log"
    if vg.exists():
        v = vg.read_text(errors="replace")
        print("    valgrind: " + (re.findall(r"ERROR SUMMARY.*", v) or ["no summary"])[-1])
        for m in re.findall(r"Invalid (?:read|write)[^\n]*\n[^\n]*\n", v)[:2]:
            print("      " + m.strip()[:200])
    err = first_error(log)
    if err:
        print("    FIRST ERROR:\n      " + "\n      ".join(err))


def moved(case):
    out = 0.0
    for d in domains(case):
        out = max(out, max_diff(points(d / "constant/polyMesh/points"),
                                points(last_time(d) / "polyMesh/points")))
    return out


def compare(work, a, b):
    ca, cb = work / "runs" / a, work / "runs" / b
    # Time loop only, without the stencil statistics: the wrapper prints one
    # extra stencil update before the loop
    def loop(case):
        lines = solver_lines(case / "log.solver")
        start = next((i for i, l in enumerate(lines) if l.startswith("Time = ")), len(lines))
        keys = ("Solving for", "continuity errors", "Courant Number", "Time = ")
        return [l for l in lines[start:] if any(k in l for k in keys)]

    la, lb = loop(ca), loop(cb)
    differing = sum(x != y for x, y in zip(la, lb)) + abs(len(la) - len(lb))
    print(f"{a} vs {b}: time-loop lines {len(la)}/{len(lb)}, differing {differing}")
    for x, y in [(x, y) for x, y in zip(la, lb) if x != y][:3]:
        print(f"    a: {x}\n    b: {y}")
    result, scale = {}, {}
    for da, db in zip(domains(ca), domains(cb)):
        ta, tb = last_time(da), last_time(db)
        if ta.name != tb.name:
            print(f"    last time differs: {ta.name} / {tb.name}")
            return
        for key in ("polyMesh/points", "U", "p", "cellTypes", "cellDisplacement"):
            fa, fb = ta / key, tb / key
            if not fa.exists() or not fb.exists():
                continue
            read = points if key.endswith("points") else values
            va, vb = read(fa), read(fb)
            if key in ("U", "p") and (ta / "cellTypes").exists():
                # hole cells carry no solution: leave them out
                types = values(ta / "cellTypes")
                width = len(va) // len(types)
                keep = [i for i in range(len(va)) if types[i // width] != 2]
                va, vb = [va[i] for i in keep], [vb[i] for i in keep]
                scale[key] = max(scale.get(key, 0.0), max(map(abs, va), default=0.0))
            d = max_diff(va, vb)
            old = result.get(key, 0.0)
            result[key] = d if isinstance(d, str) else max(old, d)
    print(f"    max abs difference at last step (t={ta.name}): {result}")
    print(f"    field magnitude (non-hole): {scale}")


def history(work, a, b):
    """Max |U_a - U_b| over non-hole cells at each written serial step."""
    ca, cb = work / "runs" / a, work / "runs" / b
    if domains(ca) != [ca]:
        return
    out = []
    times = sorted((d.name for d in ca.iterdir() if (d / "cellTypes").exists()
                    and float(d.name) > 0), key=float)
    for t in times:
        types = values(ca / t / "cellTypes")
        ua, ub = values(ca / t / "U"), values(cb / t / "U")
        width = len(ua) // len(types)
        out.append((t, max(abs(x - y) for i, (x, y) in enumerate(zip(ua, ub))
                           if types[i // width] != 2)))
    print("    max dU per step: " + " ".join(f"{t}:{d:.1e}" for t, d in out[:4] + out[9::10]))


def stencil_at_start(work, name):
    """Was an overset stencil computed before the first time step?"""
    log = work / "runs" / name / "log.solver"
    head = re.split(r"(?m)^Time = ", log.read_text(errors="replace"))[0]
    return "Overset analysis" in head


def main():
    work = pathlib.Path(sys.argv[1])
    status = dict(l.split("\t") for l in (work / "results/status.tsv").read_text().splitlines())
    for name, rc in status.items():
        describe(work, name, rc)
    print()
    for name in ("wrapper-rigid-np1", "stock-rigid-np1",
                 "wrapper-deformed-np1-displacementLaplacian",
                 "stock-deformed-np1-displacementLaplacian"):
        if name in status:
            print(f"{name}: stencil before first step = {stencil_at_start(work, name)}")
    for a in [n for n in status if n.startswith("wrapper-")]:
        b = a.replace("wrapper-", "stock-", 1)
        if status[a] == "0" and status.get(b) == "0":
            compare(work, a, b)
            print(f"    max point motion from t=0: {moved(work / 'runs' / b):.3e}")
            history(work, a, b)
    for mesh in ("wrapper", "stock"):
        a = f"{mesh}-deformed-np1-diagonalPrecond"
        if status.get(a) == "0" and status.get(a + "Repeat") == "0":
            print("repeatability:")
            compare(work, a, a + "Repeat")
    for mesh in ("wrapper", "stock"):
        a, b = f"{mesh}-rigid-np1", f"{mesh}-deformed-np1"
        if status.get(a) == "0" and status.get(b) == "0":
            compare(work, a, b)


if __name__ == "__main__":
    main()
