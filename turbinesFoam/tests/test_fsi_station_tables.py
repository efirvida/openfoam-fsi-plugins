# SPDX-License-Identifier: GPL-3.0-or-later
"""Per-element airfoil tables of the pressure export (fsi-surface-pressure-forces T6b, S1/S5, L9).

Same fixture as test_fsi_pressure_export.py (one element, rootDistance 0.5). The `fsi` block gives
`cpTables { <airfoil> "<table>"; }` and `cpStations "<map>"` (tools/airfoil_cp_stations_to_foam.py
format) instead of one `cpTable`:
 - the element takes the station nearest to its rootDistance; its airfoil pair is evaluated at the
   element (alpha, Re) and the Cp of both sides is blended with the station weight: weight 0.5 of
   S809 and a scaled copy equals the single table made of that blend, weight 0 (or 1) equals the
   single table of that airfoil (the airfoil with weight zero is not needed);
 - an airfoil without a table makes the whole station fall back (L9): counted `mixedTable` when the
   other airfoil has one, `noTable` when neither has, in both cases the area split corrected to the
   element force and moment (the export of a run without any table);
 - cpTable and cpTables/cpStations together, one without the other, and an unreadable map are fatal;
 - the single `cpTable` behaviour is the one of test_fsi_pressure_export.py (unchanged, S5).
"""
import csv
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import test_fsi_pressure_export as base
from test_fsi_pressure_export import TIMES, frame, run_case, station

import cpTableToFoam as conv  # noqa: E402  (path set by test_fsi_pressure_export)

CM = -0.05
IEA_DIR = Path(__file__).resolve().parents[1] / "validation" / "iea15mw" / "data" / "airfoil-cp"
IEA_MAP = IEA_DIR / "stations_airfoils.foam"
IEA_ROW = min(csv.DictReader(open(IEA_DIR / "stations_airfoils.csv")),
              key=lambda r: abs(float(r["span_frac"]) - 0.5))
IEA_TABLES = ('cpTables { "%s" "system/S809.foam"; "%s" "system/S809.foam"; } '
              'cpStations "system/stations.foam";' % (IEA_ROW["airfoil_a"], IEA_ROW["airfoil_b"]))
STATIONS = """FoamFile { version 2.0; format ascii; class dictionary; object chordwiseCpStations; }
spanFrac (0.1 0.4 0.95);
airfoilA ("S809" "%s" "S809B");
airfoilB ("S809" "%s" "S809B");
weightB (0 %s 0);
"""
TABLES = 'cpTables { S809 "system/S809.foam"; S809B "system/S809B.foam"; } cpStations "system/stations.foam";'


def station_map(a, b, w):
    return STATIONS % (a, b, w)


def write_variants(root):
    """S809B (upper side Cp x 1.3) and the 50/50 blend of S809 and S809B, as chordwiseCp files."""
    rows = list(csv.DictReader(open(base.TABLE_CSV)))
    fields = list(rows[0].keys())
    paths = {}
    for name, f_up, f_lo in (("S809B", 1.3, 1.0), ("blend", 1.15, 1.0)):
        out = root / (name + ".csv")
        with open(out, "w", newline="") as handle:
            w = csv.DictWriter(handle, fieldnames=fields)
            w.writeheader()
            for r in rows:
                r = dict(r)
                if r["cp"] != "":
                    r["cp"] = repr(float(r["cp"]) * (f_up if r["surface"] == "upper" else f_lo))
                w.writerow(r)
        foam = root / (name + ".foam")
        assert conv.main([str(out), "--profile", name, "--valid-alpha", "-5", "14", "-o", str(foam)]) == 0
        paths[name] = foam.read_text()
    return paths


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    mk = tmp_path_factory.mktemp
    variants = write_variants(mk("variants"))
    s809 = base.TABLE.read_text()
    files = {"S809.foam": s809, "S809B.foam": variants["S809B"], "blend.foam": variants["blend"]}

    def go(name, fsi, stations=None):
        extra = dict(files)
        if stations is not None:
            extra["stations.foam"] = stations
        return run_case(mk(name), CM, "forceDistribution pressure; " + fsi, extra)

    out = {
        "single": go("single", 'cpTable "system/S809.foam";'),
        "single_b": go("single_b", 'cpTable "system/S809B.foam";'),
        "blendtab": go("blendtab", 'cpTable "system/blend.foam";'),
        "notable": go("notable", ""),
        "blend": go("blend", TABLES, station_map("S809", "S809B", 0.5)),
        "wzero": go("wzero", TABLES, station_map("S809", "S809B", 0.0)),
        "wone": go("wone", TABLES, station_map("MISSING", "S809", 1.0)),
        "mixed": go("mixed", TABLES, station_map("S809", "MISSING", 0.5)),
        "none": go("none", TABLES, station_map("X", "Y", 0.5)),
        "alpha": go("alpha", TABLES.replace("cpStations", "alphaMax 5; cpStations"),
                    station_map("S809", "S809B", 0.5)),
        "iea": go("iea", IEA_TABLES, IEA_MAP.read_text()),
        "both": go("both", 'cpTable "system/S809.foam"; ' + TABLES, station_map("S809", "S809B", 0.5)),
        "nostations": go("nostations", 'cpTables { S809 "system/S809.foam"; }'),
        "nomap": go("nomap", 'cpTables { S809 "system/S809.foam"; } cpStations "system/none.foam";'),
    }
    return out


def exported(run, time=TIMES[0]):
    return frame(run[0], time)[2]


def test_runs_succeed(runs):
    for key in ("single", "single_b", "blendtab", "notable", "blend", "wzero", "wone", "mixed", "none", "alpha"):
        assert runs[key][1] == 0, key + "\n" + runs[key][2][-1500:]


@pytest.mark.parametrize("time", TIMES)
def test_blend_equals_the_blended_single_table(runs, time):
    a, b = exported(runs["blend"], time), exported(runs["blendtab"], time)
    assert np.abs(a - b).max() < 1e-6 * np.abs(b).max()
    # not vacuous: the blend is neither airfoil alone
    for key in ("single", "single_b"):
        assert np.abs(a - exported(runs[key], time)).max() > 1e-3 * np.abs(a).max()
    st = station(runs["blend"][0], time)
    assert int(st["cp_used"]) == 1 and st["cp_reason"] == "ok"


@pytest.mark.parametrize("key,ref", [("wzero", "single"), ("wone", "single")])
def test_zero_weight_airfoil_is_not_needed(runs, key, ref):
    """Station weight 0 uses airfoil A alone, weight 1 airfoil B alone, even if the other has no table."""
    for time in TIMES:
        assert np.array_equal(exported(runs[key], time), exported(runs[ref], time))
    assert re.search(r"pressure export used 2 times, uniform fallback 0", runs[key][2])


def test_nearest_station_is_chosen_by_root_distance(runs):
    """rootDistance 0.5 -> station 0.4 (weight 0.5), not 0.1 (S809 alone) nor 0.95."""
    log = runs["blend"][2]
    assert re.search(r"element 0 \(span 0\.5\): station 1 \(span 0\.4\) S809 / S809B, weight 0\.5", log), log[-1500:]


def test_committed_iea15_station_map_is_read_by_the_solver(runs):
    """The real 50-station file (hyphenated quoted names) parses and the nearest station is the CSV's."""
    run = runs["iea"]
    assert run[1] == 0, run[2][-1500:]
    k = int(IEA_ROW["station"])
    pat = r"element 0 \(span 0\.5\): station %d \(span %s\) %s / %s, weight %s" % (
        k, re.escape("%.8g" % float(IEA_ROW["span_frac"])), re.escape(IEA_ROW["airfoil_a"]),
        re.escape(IEA_ROW["airfoil_b"]), re.escape("%.8g" % float(IEA_ROW["weight_b"])))
    assert re.search(pat, run[2]), run[2][-1500:]
    assert "[no table]" not in run[2]


def test_mixed_station_falls_back_entirely_and_is_counted(runs):
    run = runs["mixed"]
    for time in TIMES:
        st = station(run[0], time)
        assert int(st["cp_used"]) == 0 and st["cp_reason"] == "mixedTable"
        assert np.array_equal(exported(run, time), exported(runs["notable"], time))
    assert re.search(r"pressure export used 0 times, uniform fallback 2 \(mixedTable 2\)", run[2])
    assert "[no table]" in run[2]


def test_station_without_any_table_is_counted_no_table(runs):
    run = runs["none"]
    st = station(run[0], TIMES[0])
    assert int(st["cp_used"]) == 0 and st["cp_reason"] == "noTable"
    assert re.search(r"uniform fallback 2 \(noTable 2\)", run[2])
    assert np.array_equal(exported(run), exported(runs["notable"]))


def test_table_status_of_the_blend_falls_back_by_reason(runs):
    st = station(runs["alpha"][0], TIMES[0])
    assert int(st["cp_used"]) == 0 and st["cp_reason"] == "alphaRange"
    assert re.search(r"uniform fallback 2 \(alphaRange 2\)", runs["alpha"][2])


@pytest.mark.parametrize("time", TIMES)
def test_blend_conserves_force_and_moment(runs, time):
    ref, run = runs["blendtab"][0], runs["blend"][0]
    for key in ("force_x", "force_y", "force_z", "mx", "my", "mz"):
        assert station(run, time)[key] == pytest.approx(station(ref, time)[key], rel=1e-9, abs=1e-12)


@pytest.mark.parametrize("key,text", [
    ("both", "either cpTable or cpTables"),
    ("nostations", "cpTables and cpStations must be given together"),
    ("nomap", "cannot read the station map"),
])
def test_misconfiguration_is_fatal(runs, key, text):
    assert runs[key][1] != 0
    assert text in runs[key][2], runs[key][2][-1500:]
