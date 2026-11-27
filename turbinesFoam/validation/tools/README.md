# Shared validation tools

Tools here serve more than one campaign. Tools used by a single campaign live in
that campaign's own `tools/` directory (`phaseVI/tools/`, `iea15mw/tools/`, ...),
and runner/analysis scripts live in `scripts/`.

Before writing a new analysis, check this list and run
`python3 tools/analysis_gap.py --min-count 3` from the repository root, which
reports which analyses keep being re-derived inline.

## The boundary that matters

Two kinds of code exist here, and they must not be mixed:

| Kind | Owns | Must not |
| --- | --- | --- |
| **Reader** | what a run wrote: rows, time span, raw column values | compute or reinterpret any calibrated quantity |
| **Metric producer** | a quantity defined against a reference | exist in two places |

`phaseVI/scripts/comparePhaseVI.py` owns every quantity calibrated against the
NREL report (`q_dyn`, `Q`, `P`, `cp`, `ct`, `T_blade`, the spanwise
`c_ref_n`/`c_ref_t` comparison) and documents its exit codes. `compare_spanwise.py`
and `compareNacelle.py` own theirs. **A reader never re-derives those.** A second
definition that drifts silently is worse than no tool.

## Tools

### `case_state.py` — how far did a run get?

```sh
python3 turbinesFoam/validation/tools/case_state.py runs/alm-U7-coarse-s0
python3 turbinesFoam/validation/tools/case_state.py --mean-last 400 --rpm 71.878 runs/*
python3 turbinesFoam/validation/tools/case_state.py --json runs/alm-U7-coarse-s0
```

Reports the `postProcessing` source used, its row count, the first and last
`time`, revolutions when `--rpm` is supplied, and the mean of the last
`--mean-last` rows of each numeric column present. `angle_deg` is excluded from
means because it is a wrapping azimuth.

Deliberately a pure reader: no `cp`, `P`, `Q` or `T`, no experimental reference
data, absent columns omitted rather than synthesised, and the run is never
modified (there is a test that verifies this byte for byte).

Exit codes: `1` run directory missing, `2` no `postProcessing` output yet.

### `run_diff.py` — does a candidate run reproduce a reference run?

```sh
python3 turbinesFoam/validation/tools/run_diff.py runs/reference runs/candidate
python3 turbinesFoam/validation/tools/run_diff.py --until 2.5 --tolerance 1e-6 REF CAND
python3 turbinesFoam/validation/tools/run_diff.py --json REF CAND
```

Joins the resume segments of every `postProcessing/<family>/<segment>/<name>.csv`
(as `case_state.py` does), aligns the two runs on `time` and reports `max_abs` and
`max_rel` (relative to `max|reference|`) per shared column, the worst column, and
the files/columns present in only one run. Text output lists only the `--top` worst
files. Pure reader: no calibrated quantities, neither run is modified.

Exit codes: `1` run directory missing, `2` no `postProcessing` output yet, `3`
`--tolerance` exceeded.

### `compare_fsi_exports.py` — area-uniform vs pressure-weighted FSI export

```sh
python3 turbinesFoam/validation/tools/compare_fsi_exports.py OUT/uniform OUT/pressure \
    --origin 0,0,0 --axis 1,0,0 [--span x,y,z] [--step N] [--csv table.csv]
```

Reads `solid-trace.dat` (dummy solid; force N, global frame, node x y z) of both
runs of `fsi-smoke/scripts/slurm/iea-smoke.slurm` at the last complete common step
(or `--step`) and the pressure run's `bladeSurface/*.surface.csv` (pivots,
constraint moment `mx..mz`; the uniform CSV has no such columns). Reports per
element the force sum and moment about the pivot in each run, the residual of
the pressure export against the CSV moment, the spanwise torsion about the pitch
axis (cumulative tip -> root, pressure - uniform), and the totals (force,
moment about the origin, root torsion). Span defaults to the node cloud's
root-to-tip principal direction. Reuses `check_coupling.py` readers; read-only.

Exit codes: `2` bad input (missing directory/trace, no common step, no pivots).

### `run_cost.py` — what did a run cost?

```sh
python3 turbinesFoam/validation/tools/run_cost.py runs/alm-U7-... runs/asm-U7-... --revs 20 [--json]
```

Reads `log.pimpleFoam` (steps, first and last `Time`, `nProcs`, the last `ExecutionTime` / `ClockTime`; a decrease of the
counters is a restart and the segments are summed) and the cell count from `log.decomposePar` (sum of the per-processor
`Number of cells` lines), and divides by the number of revolutions the caller supplies: wall hours, core-hours per
revolution and wall seconds per step per million cells. `read_openfast_log` returns the real, CPU and simulated time of an
OpenFAST `run.log`. Pure reader: it computes no calibrated quantity and never modifies a run (a test checks the files byte for
byte). It is the cost reader of `report_overview.py`.

Exit codes: `1` a case directory without a readable `log.pimpleFoam`.

### `report_overview.py` — the overview of the validation report

```sh
python3 turbinesFoam/validation/tools/report_overview.py \
    --phasevi-dir docs/validation-report/figures/phasevi --iea-dir docs/validation-report/figures/iea \
    --out docs/validation-report/figures/overview [--phasevi-runs RUNS --iea-runs iea15=DIR --olaf-log iea15=run.log] \
    [--update-section docs/validation-report/04-validity-and-conclusions.md ...] [--tables-only]
```

Four analyses on existing results only: X0 cost per revolution (`cost`, `run_cost.csv`, `fig_cost`), X1 sensitivity and
uncertainty budget (`budget`, `fig_budget`: numerical, modelling, experimental and reference-side terms in the unit of the
quantity they affect, against the +-10 % criterion, with what was not assessed listed as such), X2 validity (`validity_phasevi`,
`validity_iea`, `regime_summary`, `fig_validity_map`) and X3 projection width against chord and cell size (`scaling_regimes`,
`fig_epsilon_resolution`). `summary.json` carries the scalars (key `overview`); `--update-section` refreshes the `table:NAME` /
`value:PATH|FMT` blocks of README.md, Sections 1 and 4 and App. D (and their `es/` translations) from the merged summary of the
two section generators and this one; an unknown table or value, an unbalanced marker or a missing file is an error (exit 2) and no
file is written. `run_cost.csv` is the durable per-run cost record: rows read from the given logs are merged into it by run
key (new rows win), it never shrinks, a log option that finds no log keeps the earlier record with a `missing:` note, and it is
written atomically with the mode the umask gives; a column an older record lacks reads as empty, a record without one of the identity columns (`kind`, `key`, `model`, `run`) is an error (exit 2, the record is kept), and a rotor key given twice to `--iea-runs` or `--olaf-log` is an error; without log options the committed record is reused. `overview/asm_breach` names the rotors on which the ASM differs from the ALM by more than the 3 % equivalence criterion, per sampling, for the README and Section 4 prose. The `regime_summary` verdict (above / inside / below /
mixed) is derived from the headline ranges, `n/a` with a `missing:` note when one is absent. Run it after `reportPhaseVI.py` and `report_iea.py` (App. D.4 of the report has the commands). Tests
`turbinesFoam/tests/reportOverview`.

Exit codes: `2` an input directory or section file missing, an unknown rotor key or a section error.

### `report_refs.py` — do the cross-references of the report resolve?

```sh
python3 turbinesFoam/validation/tools/report_refs.py docs/validation-report
python3 turbinesFoam/validation/tools/report_refs.py docs/validation-report/es
python3 turbinesFoam/validation/tools/report_refs.py docs/validation-report --index
```

Prints `file:line: message` for a section, table, figure or appendix reference without its heading or caption, for a label
defined twice and for a bibliography key cited but not defined (or defined but never cited) in `references.md`; a reference after
a `.pdf` file name points into that document and is not checked. In a list (`Tables 2.1 and 3`) a bare integer after a dotted or lettered label is checked unless a lowercase word follows it (`Table 2.1 and 3 runs` counts runs). `--index` prints, for every key, the files that cite it.

Exit codes: `1` at least one problem, `2` the directory is missing.

Related tools outside this directory:

| tool | answers |
| --- | --- |
| `phaseVI/scripts/comparePhaseVI.py` | simulation vs measured WDH data, with metric definitions fixed against the NREL report |
| `phaseVI/scripts/compareElementStates.py` | resumed element-column means in an explicit inclusive window; sequence/speed TSR, optional `--tsr` and `--end-revolutions`; start-only default retained |
| `phaseVI/scripts/compareSectionLoads.py` / `compareInflowAngle.py` | resumed sectional loads / explicitly labelled force-direction proxy (not independent induction evidence); rotor window/drift gates, sequence/speed kinematics |
| `phaseVI/scripts/compareProbeInflow.py` | H five-hole-probe local flow angle (`sequence_H_probes.csv`, 34/51/67/84/91 %) vs the ALM element `alpha_deg` at the same radii (exp, ALM, delta; CSV + report); resumed segments joined, rotor window/drift gates; probe angle definition inferred and upwash NOT corrected, printed as caveats |
| `phaseVI/scripts/compareRootMoment.py` | blade-1 root flap bending: ALM `rho * sum(fx_i (r_i - r_gauge))` from the element CSVs vs `eaerorfb_nm` (aerodynamic estimate, the fair comparison) and `b1rfb_nm` (gauge, context) in `yaw-pitch/pitch_performance.csv`; gauge radius 0.5083 m assumed (`--gauge-radius`); window/drift gates |
| `phaseVI/scripts/compareChordwiseCp.py` | ALM chordwise Cp reconstruction from the XFOIL airfoil table (window-mean element alpha and chord `cn`; scaled-at-alpha and cn-matched) vs the 22 pressure taps at the five stations: RMS dCp, suction peak, centre of pressure, flags beyond attached flow (alpha > 14 deg); exit 2 on missing data |
| `phaseVI/scripts/diagnoseExportSides.py` | leading-edge faces of a blade-surface export run (`--export-run` input) split by normal class (n.nE > 0.1, < -0.1, near zero) and centroid-fallback side: count, area, area-mean face Cp, x/c range, for the elements nearest the given r/R; pure reader (fsi-surface-pressure-forces T5) |
| `phaseVI/scripts/summarizeSpanwise.py` | spanwise load-distribution matrix over `comparePhaseVI.py --out` directories (`spanwise_comparison.csv`): dcn, flapwise dcth and edgewise dctq per station r/R 0.30/0.47/0.63/0.80/0.95, per-station mean abs error and within-band counts; read-only, written by `runExtensionAnalysis.sh` to `runs/analysis-extension/spanwise-attached.log` |
| `phaseVI/scripts/summarizeExtension.py` | validation matrix of the v1.4 extension over `runs/analysis-extension` (output of `runExtensionAnalysis.sh`): per case P/Q/T error with the r3 +-10 % verdict, cn bands, root flap vs EAERORFB, drift flag, totals; `--grid` prints the sequence x speed matrix; chordwise Cp and probe tables; a `-r20` rerun (window start moved by 8 revolutions) supersedes its 4..12 base; stall cases above 10 m/s go to a separate `Stall limitations` table outside the totals; exit 2 when the directory is missing |
| `phaseVI/scripts/reconcileTorqueIntegral.py` | rowwise written ALM force moments vs rotor ct on identical samples; radial torque sum, explicit kinematic density/blade conventions and observed ratio, not a claim of agreement; see [limitations and options](../phaseVI/README.md#resumed-diagnostic-windows-and-torque-closure) |
| `phaseVI/scripts/reportPhaseVI.py` | figures and tables of `docs/validation-report/02-phasevi-validation.md` from the untracked `phaseVI/runs` (`--data-root`), the tracked analysis directory and the experiment archive: turbine-level loads, spanwise `c_n`/`c_t`, chordwise Cp, root flap/probe, v1.2-v1.4 evolution, validity table; writes `--out` PNG/MD/CSV and `manifest.md` (datasets read or missing); `--update-section FILE` refreshes the `<!-- BEGIN table:NAME -->` blocks in place, `--tables-only`, `--strict` (exit 1 on a missing dataset); analyses P1 experimental uncertainty from the raw 30-s records (`--archive-root`, `--openfast-env` for the BEM blockage estimate; both are needed to reproduce the committed numbers), P2 per-revolution histories of the 32 production runs, P3 `c_n` error against the element angle of attack, P4 like-for-like BEM decomposition of the stall gap, P6 version evolution by sequence, and `summary.json` of every scalar quoted; read-only on the data; tests `turbinesFoam/tests/reportPhaseVI` |
| `iea15mw/scripts/compare_spanwise.py` | spanwise diagnosis of an IEA 15 MW ALM run, and a two-run per-band comparison (`--compare-with`); `--references` adds each reference model's band stations/means and its `cn`/`ct` ratios **to run A** (`--reference-source`, `analysis/spanwise-references.csv`) |
| `iea15mw/scripts/station_ratio.py` | ratio of two `compare_spanwise.py --out` profiles pooled in r/R bands, including the root and tip bands that `--compare-with` leaves out |
| `iea15mw/scripts/import_olaf_reference.py` | the `olaf-fvw` OLAF free-vortex-wake spanwise block in `analysis/spanwise-references.csv` (`alpha_deg`/`cn`/`ct` per node), regenerated from the gitignored OpenFAST CSV |
| `iea15mw/scripts/report_iea.py` | figures and tables of `docs/validation-report/03-iea-numerical.md` from the committed geometry, polars and reference store, the untracked `reference/olaf-15rev/` and the retained IEA-15/IEA-22 runs (`--data-root`, `--t19-root`, `--iea22-root`, `--iea22-runs`): mesh/time-step/revolution convergence, rotor and spanwise agreement, `summary.json` of every quoted scalar, `data_availability.md` (datasets found or lost); `--update-section FILE` refreshes `table:NAME` blocks and `value:PATH\|FMT` inline numbers in place (exit 2 on an unknown or unbalanced marker); reuses `compare_spanwise.py` and `rev_history.py`; analyses I2 window sensitivity and Aitken interval of the nine distinct runs, I3 C_P excess against the code-to-code spread of the references, C_P/C_T and the closure of the references on the three rotors, I4 nine-run tables (the ASM row is 'any sampling'), I5 scaling table (TSR, solidity, `epsilon/c`, chord in cells); tests `turbinesFoam/tests/reportIEA` |
| `report_overview.py` | the overview of `docs/validation-report`: X0 cost per revolution, X1 sensitivity and uncertainty budget against the +-10 % criterion, X2 validity tables and map, X3 projection width against chord and cell size; reads the *outputs* of `reportPhaseVI.py` and `report_iea.py` (`--phasevi-dir`, `--iea-dir`), the tracked blade tables and, for the cost table only, the solver logs; owns every number of README.md, Section 1 tables 1.2/1.3/1.5, Section 4 and App. D through `--update-section` (`table:NAME` and `value:PATH\|FMT` blocks, paths `phasevi/...`, `iea/...`, `overview/...`); `--tables-only`; a quantity whose input is missing is `n/a` and printed, never replaced; tests `turbinesFoam/tests/reportOverview` |
| `report_refs.py` | cross-reference and citation checker of `docs/validation-report` (and `es/`): fails on a `§`, Table, Fig. or App. reference without its heading or caption, a label defined twice and a bibliography key cited but not defined or defined but never cited; `--index` lists the files that cite each key; tests `turbinesFoam/tests/reportOverview` |
| `nacelle-asn/scripts/compareNacelle.py` | nacelle actuator-surface comparison |
| `phaseVI/tools/generate_case.py` | renders the committed case; `--check` is non-destructive |
| `phaseVI/tools/case_config.py` | loads and validates `config/case.yaml` |
| [`phaseVI/paper-yaw-2021/prepare.py`](../phaseVI/paper-yaw-2021/README.md) | preparation-only `--prepare` / read-only `--check` / `--report`, all with required `--output DIR`; four matched 7/13 m/s control/paper-like ALM dictionaries, input/dictionary hashes and nominal mesh/timestep arithmetic; never execution approval or a P/Q/Cp producer |

### `deposit_weight_sum.py` — how much force does the cosine kernel actually deposit?

```sh
postProcess -func writeCellCentres -func writeCellVolumes -time 0     # in a copy of the case
python3 turbinesFoam/validation/tools/deposit_weight_sum.py CASE \
    CASE/postProcessing/bladeSurface/turbine.blade1.surface_nodes.csv [--time T] [--out per_node.csv] [--json] \
    [--azimuths 0,90,180,270 --axis X Y Z --origin X Y Z]   # the same blade at other rotor azimuths
```

`bladeSurfaceSampler` deposits `F_i * Sum_c w_c` (`w_c = phi(dx/h) phi(dy/h) phi(dz/h)`,
`ff_c -= F w_c / V_c`), which is 1 only on a uniform lattice. Per blade-surface node
(node CSV from `writeNodePerf true`, one time) it reports `ratio = Sum w` (deposited /
node force), `ratio_vol = Sum w V/h^3` (an integral-consistent kernel), `h`, the
candidate count, whether the kernel support crosses a cell-size jump and the distance to
it, per-station statistics, the |F|-weighted total deposited/target and the worst nodes.
The containing cell (hence `h = cbrt(V)`) comes from the cell boxes of `CASE/constant/polyMesh` (ascii or binary; exact for graded hex cells). Reader of `C`/`V` (ascii or binary) and the node CSV; read-only, no calibrated quantity.
Exit codes: `1` case/CSV missing, `2` no `<time>/C` and `<time>/V`, `3` time/rows not found.

### `window_response.py` — what did a model switched on at a restart do, window by window?

```sh
python3 turbinesFoam/validation/tools/window_response.py --from-deg 7200 --to-deg 7330 \
    --window-deg 60 runs/iea15mw-screen-m3-l2 runs/iea15mw-l2-ds
```

Mean `cp`/`cd`/`ct` of each run in windows of the cumulative `angle_deg`, so
runs that share a restart state line up window by window (`--window-deg 120` is
one blade-passing period of a three-bladed rotor). Use it where
`rev_history.py` is too coarse: a tip or end-effect model judged over a fraction
of a revolution. Reader only: the columns are the module's own.

### `run_parallel_steps.sh` — several single-node steps inside one job

```sh
run_parallel_steps.sh -n 48 -- "cmd for step 0" -- "cmd for step 1"
```

Runs each command concurrently on its own node of the Slurm allocation and
returns the number of failed steps. A step sees `STEP_NODE`, `STEP_RANKS` and a
`TURBINE_MPI_MCA` that confines its `mpirun` to that node (multi-node
`MPI_Init` was intermittent on this cluster). `parallel_steps_smoke.slurm` is
the development-partition check of the pattern.

### `element_history.py` — did one blade element settle, and how did it start?

```sh
python3 turbinesFoam/validation/tools/element_history.py --element 125 --rpm 7.518 runs-t19/asm-mesh runs-t19/alm runs-t19/asm
python3 turbinesFoam/validation/tools/element_history.py --element 125 --column alpha_deg --first 12 --csv h.csv RUN...
```

Joins the `actuatorLineElements` segments of each run in numeric `timeName`
order (like `rev_history.py`), prints the first `--first` rows of the column (the
start-up transient) and one row per revolution (mean, min, max, last) with the
change of the revolution mean; `--tol` (default 0.1) decides `settled` from the
last two complete revolutions. Pure reader, written for the IEA-15 asm-mesh vs
ALM vs ASM element-alpha question (fsi-surface-pressure-forces T19).

### `rev_history.py` — what did the run converge to, revolution by revolution?

```sh
python3 turbinesFoam/validation/tools/rev_history.py runs/iea15mw-screen-m3-l2
python3 turbinesFoam/validation/tools/rev_history.py --window 2 --csv /tmp/dt2.csv runs/iea15mw-screen-m3-l2
python3 turbinesFoam/validation/tools/rev_history.py runs/iea15mw-screen-m3-l2 runs/iea15mw-l2-ra
```

Reads **every** split history of each run and reports the mean `cp`/`ct` per
revolution, the change from the previous revolution, and the plateau and mean
drift of the tail; `--csv` writes the series and several runs are compared at the
end, which is what a model or mesh A/B needs.

Why the union: a resumed run writes a *new* `postProcessing/turbines/<timeName>/`
named after its start time, so one continuous run lands in several folders whose
names sort wrongly as text (`"31.9209"` after `"159.6232"`) and whose rows per
revolution differ when the time step changes. The revolution is rebuilt from the
cumulative `angle_deg`, which keeps growing across a restart; reading one folder
alone reports a fraction of the run, and that is the mistake this removes.

A revolution whose row count falls below half the median is a **stub** -- the
single row a finished run leaves at `endTime`: it is marked `parcial` and kept out
of the plateau and the drift, because averaging it in invents a level and a
change the run never held.

Exit codes: `1` no `postProcessing/turbines` under the run dir, or a `turbine.csv`
missing a column.

### `induction_closure.py` — how far is the applied thrust from `2 rho U² a (1-a)`?

```sh
python3 turbinesFoam/validation/tools/induction_closure.py write-dict \
    --origin 0 0 12.192 --axis 1 0 0 --wind 1 0 0 --radius 5.029 --out system/inductionClosureSample
postProcess -func inductionClosureSample -latestTime
python3 turbinesFoam/validation/tools/induction_closure.py analyse \
    runs/X/postProcessing/inductionClosureSample runs/X \
    --rho 1 --u-inf 7 --radius 5.029 --wind 1 0 0 --origin 0 0 12.192 --axis -1 0 0 --t-from 2.9 --t-to 3.339 --json --csv /tmp/closure.csv
```

Momentum closure of an actuator rotor (Madsen 1988). `write-dict` writes a
`sample` dictionary of `circle` sets (uniform `dTheta`, raw format) at N radii
between 0.05 R and 1.3 R on planes at signed offsets along the wind (default 0,
-0.25, -1 R; negative = upstream). `analyse` takes the azimuthal mean of the
axial velocity per ring (`a = 1 - u/U_inf`) and compares, per element radius, the
thrust the blades applied per unit radius (sum over blades of the time-mean
`fx` / `dr`, element histories united in numeric folder order; the element
radius is its distance from the rotor axis, from the `x y z` columns, since
`root_dist` is a 0..1 span fraction and never read) with
`2 rho U_inf² a (1-a) 2 pi r`. It reports a ratio per radius and per plane plus
the integrated ratio, **never a pass/fail**: the relation degrades with loading,
and rows with `a >= 0.4` are flagged as outside its validity. Without
`--t-from`/`--t-to` the last half of the available span is used and the output
says so.

The elements are not uniformly spaced (the blade is a list of geometry nodes,
some 13 mm apart, each segment holding `nElementsPerSegment` equal elements), so
pass `--elements-per-segment n` (Phase VI: 2): the width of each element comes
from its own segment, and a tiling self-check (outer edge of segment k = inner
edge of segment k+1, in R) warns if `n` is wrong. The default `n = 1` falls back
to neighbour midpoints and warns that this is unreliable. The output also prints
the sum of element forces over blades without `dr`.

Not every blade writes element CSVs (Phase VI: only blade1), so pass
`--n-blades N` (Phase VI: 2): the force is the mean over the blade files found
times N (valid for an axisymmetric time-average over whole revolutions), and the
number found is printed next to N. If it is omitted and only one blade file is
found, a WARNING says the result covers one blade only.

`--rho` is required. The incompressible solver writes kinematic forces
(N/rho), so the Phase VI case uses `--rho 1`; a physical density applies only
to compressible runs whose CSV forces are in newtons.

Exit codes: `1` a sample directory, run directory, ring file or element CSV is
missing; `2` usage error (e.g. `--rho` omitted); `3` unusable data (empty time
window, malformed file); `4` element count not a multiple of `--elements-per-segment`; `5` more blade files than `--n-blades`.

## Adding a tool

Follow the `validation-analysis-tools` skill. The short form: check what exists,
decide reader vs metric producer, write the test first in `turbinesFoam/tests/`,
implement it read-only with typed errors, then register it here, in
`TOOL_COVERAGE` inside `tools/analysis_gap.py`, and in the root `CHANGELOG.md`
with the numbers observed on a real run.

### `pdf_find.py` — what does the reference say?

```sh
python3 turbinesFoam/validation/tools/pdf_find.py turbinesFoam/articles/29955.pdf "Sequence [A-Z]\b" --context 1
python3 turbinesFoam/validation/tools/pdf_find.py turbinesFoam/articles/29955.pdf --page 27
```

Searches the text layer of a reference PDF (case-insensitive regular expression) and prints
each match with its 1-based page and line, or prints one whole page. It reads text only: a
scanned PDF (for example the Madsen 1988 chapter) has no text layer and exits 1 instead of
guessing. Exit codes: 0 match or page printed, 1 unreadable / no text layer / page out of
range, 2 no match.

### `airfoil_cp_table.py` — chordwise Cp tables from airfoil coordinates

```sh
turbinesFoam/validation/tools/install_xfoil.sh        # once; builds .tools/xfoil (git-ignored)
python3 turbinesFoam/validation/tools/airfoil_cp_table.py AIRFOIL.dat \
    --re 1e6 --alpha-start -5 --alpha-stop 25 --alpha-step 0.5 -o table.csv
python3 turbinesFoam/validation/tools/airfoil_cp_table.py --naca 0012 --re 3e5,1e6 -o naca0012.csv
```

Airfoil-agnostic (Selig/Lednicer `.dat`, a `surface,x_over_c,z_over_c` CSV, or
`--naca`). Drives XFOIL 6.99 headless and interpolates `Cp_upper/lower` onto a
fixed cosine x/c grid (`--stations`). One CSV: `alpha_deg,re,surface,x_over_c,cp,cl,cd,cm,cn_int,converged`.
A non-converged alpha has `converged=0` and empty values (never filled) and is
listed on stderr. Options: `--mach`, `--ncrit`, `--xtr-upper/--xtr-lower` (forced
transition), `--panels`, `--iter`, `--xfoil`/`$XFOIL_BIN`. Missing solver: exit 2
with install hint. Used by `phaseVI/data/airfoil-cp/` (S809, see its
`PROVENANCE.md`). Tests: `turbinesFoam/tests/test_airfoil_cp_table.py`.

Option `--smooth` runs XFOIL's `MDES FILT` on the loaded coordinates before paneling
(default off, tables unchanged); needed for CFD-derived shapes at Re >= 3e6.

### `windio_airfoils.py` — WindIO airfoils to per-airfoil Cp tables and the span map

```sh
python3 turbinesFoam/validation/tools/windio_airfoils.py list IEA-15-240-RWT.yaml
python3 turbinesFoam/validation/tools/windio_airfoils.py export  W.yaml OUTDIR
python3 turbinesFoam/validation/tools/windio_airfoils.py stations W.yaml --blade-csv iea15mw/data/iea15mw_blade.csv -o st.csv --rpm 7.518 --wind 10.659
python3 turbinesFoam/validation/tools/windio_airfoils.py tables  W.yaml --out-dir DIR --re 3e6,6e6,1e7,1.5e7,2e7 --alpha-start -8 --alpha-stop 16 --smooth
```

Reads WindIO 1.x (`outer_shape_bem.airfoil_position`) and 2.x (`outer_shape.airfoils[]`).
`list` gives relative thickness, trailing-edge gap and table/fallback status
(`circular`, `thick` > 0.35, `flatback` gap > 0.03 c; no table, never closed);
`export` writes normalised coordinates; `stations` writes per blade station the
airfoil pair and linear blend weight; `tables` runs `airfoil_cp_table.py` per eligible
airfoil and Re and writes `<name>_cp.csv/.foam`, `convergence.csv`, `fallback.csv`.
Used by `iea15mw/data/airfoil-cp/` and `iea22mw/data/airfoil-cp/` (see their
`PROVENANCE.md`). Tests: `turbinesFoam/validation/tools/tests/`.
