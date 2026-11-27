# Appendix C. IEA 3.4 MW, 15 MW and 22 MW: provenance, data, full tables and radius discussion

Appendix of Section 3 (`03-iea-numerical.md`). Everything that the body of Section 3 moved out to keep the argument short is here: provenance and reproduction (C.1), data read and lost (C.2), the full rotor-level, reference and mesh tables (C.3), the blade, element-mapping and polar tables (C.4), the radius discussion (C.5), the spanwise detail (C.6), the check of the OLAF reference store (C.7), the earlier IEA-22 run (C.8) and the three-rotor runs of §3.7: set-up, data, references and convergence (C.9). Reference keys are defined in [references.md](references.md).

**Index of tables and figures.**

| table | content | section |
|---|---|---|
| C.1 | run labels and the directories behind them | C.1 |
| C.2 | datasets looked for by the generator and their state | C.2 |
| C.3 | rotor-level results of every retained IEA-15 run | C.3 |
| C.4 | rotor-level numerical references of the IEA 15 MW rotor | C.3 |
| C.5 | every reference value with its provenance, and the intervals they span | C.3 |
| C.6 | difference of each run over each reference | C.3 |
| C.7 | first-order shaft-tilt allowance | C.3 |
| C.8 | per-revolution coefficients at selected revolutions | C.3 |
| C.9 | controlled pairs, full table | C.3 |
| C.10 | mesh screening at revolution 4 | C.3 |
| C.11 | fit of the mesh screening | C.3 |
| C.12 | literature values on the same rotor | C.3 |
| C.13 | blade geometry at selected stations | C.4 |
| C.14 | polars at selected stations | C.4 |
| C.15 | spanwise band means and ratios | C.6 |
| C.16 | station-wise agreement on 0.3 ≤ r/R ≤ 0.9 | C.6 |
| C.17 | ASM over ALM by band | C.6 |
| C.18 | power-coefficient contribution by band | C.6 |
| C.19 | projection width against the local chord | C.6 |
| C.20 | provenance check of the OLAF reference store | C.7 |
| C.21 | earlier IEA-22 run: rated point against OpenFAST | C.8 |
| C.22 | earlier IEA-22 run: by band | C.8 |
| C.23 | differences between the three-rotor runs and the Phase VI run | C.9 |
| C.24 | numerical references of the three rotors with their provenance | C.9 |
| C.25 | convergence and time step of the nine distinct runs | C.9 |
| C.26 | run directories and state of the nine distinct runs | C.9 |
| C.27 | spread of the references at the CFD operating point | C.9 |
| C.28 | closure of the references | C.9 |

Figures: C.1 time-step arms (C.3); C.2 chord, twist and chord mount (C.4); C.3 polars (C.4); C.4–C.6 spanwise $c_n$, $c_t$ and angle of attack (C.6); C.7 earlier IEA-22 run (C.8).

## C.1 Provenance and reproduction

Every generated table and figure of Section 3 and of this appendix is written by `turbinesFoam/validation/iea15mw/scripts/report_iea.py` (tests: `turbinesFoam/tests/reportIEA/`, tests on synthetic fixtures only, no run data; `pytest --collect-only -q turbinesFoam/tests/reportIEA` lists them). It reads, read-only, the committed geometry, polars and reference store, the untracked `reference/olaf-15rev/` OpenFAST outputs and the retained CFD runs, and writes `figures/iea/{*.png,*.md,*.csv,summary.json}`; `summary.json` holds every scalar quoted in the text. Tables and inline numbers sit between paired `BEGIN`/`END` HTML-comment markers (`table:NAME` or `table:NAME|Table 3.4` with the number shown in the caption; `value:PATH|FMT` for numbers) and are refreshed by `--update-section`, which is repeatable and writes either every file or none. In the body a table ends with "Provenance: App. C.1"; in this appendix it ends with the CSV it was built from. Run, from the repository root of the report worktree:

```sh
python3 turbinesFoam/validation/iea15mw/scripts/report_iea.py \
    --data-root <main checkout>/turbinesFoam/validation/iea15mw \
    --out docs/validation-report/figures/iea/ \
    --t19-root <tip-pitch worktree>/turbinesFoam/validation/iea15mw/runs-t19 \
    --iea22-root turbinesFoam/validation/iea22mw \
    --iea22-runs <tip-pitch worktree>/turbinesFoam/validation/iea22mw/runs \
    --iea34-root turbinesFoam/validation/iea34mw \
    --v14-iea15 turbinesFoam/validation/iea15mw/runs-v14 \
    --store turbinesFoam/validation/iea15mw/analysis/spanwise-references.csv \
    --update-section docs/validation-report/03-iea-numerical.md \
    --update-section docs/validation-report/appendix-c-iea.md
```

The spanwise reader, the module-normalised rotor integration, the two-run band comparison and the chord-to-plane frame rotation are those of `scripts/compare_spanwise.py`; the per-revolution reader for resumed runs (histories split over `postProcessing/turbines/<timeName>/`) is `validation/tools/rev_history.py`. The reference store is read from `<data-root>/analysis/spanwise-references.csv` unless `--store FILE` names another file (an absent file is an input error); the figures of Section 3 were generated with `--store` set to the corrected store of this worktree, whose `olaf-fvw` block is the 15-revolution run (C.7); `figures/iea/data_availability.csv` records the file read.

**Library versions.** The "current" library is the one of the report worktree at the time of the fresh 20-revolution D&S runs. "Earlier" runs were made before the root (hub-loss) factor change of 2026-10-09; the ASM D&S run of the superseded library was made before the surface-element tip fix of commit 3ed889b, when the D&S correction was inert on surface elements. The mesh series and the Glauert-tip arms are earlier-library runs.

**Decision records** behind statements of Section 3 (all under `odd/tasks/`): `iea15mw-alm-convergence-series.md` (mesh series, the lost runs and the finest mesh that never ran), `iea15mw-blade-geometry-mapping.md` and the README of `turbinesFoam/validation/iea15mw/` (blade mapping, radius decision, polar conversion), `iea15mw-platform-freeze.md` (the 0.3 % time-step criterion), `validation-model-definition.md` (the provisional $C_P$ band [0.476, 0.546] and the 3 % ASM-over-ALM criterion, both written before the IEA runs), `v13-adoption-asm.md` and `iea15mw-asm-l2-validation.md` (ASM history), `validation-master-plan.md` (root-factor change of 2026-10-09), `iea22-case-readiness.md` (IEA-22 case definition and the open OLAF $c_t$ frame item).

**Multi-geometry runs (v1.4).** The three-rotor cases of §3.7 are read by the same generator: `--v14-iea15` (default `<data-root>/runs-v14`; the 15 MW cases are in `turbinesFoam/validation/iea15mw/runs-v14` of this worktree, not in the main checkout), `--v14-iea22` (default `<iea22-root>/runs-v14`) and `--v14-iea34` (default `<iea34-root>/runs-v14`); `--iea34-root` (default `<data-root>/../iea34mw`) and `--iea34-runs` (default `<iea34-root>/runs`, where the 3.4 MW OLAF `metrics.json` is read) complete the 3.4 MW inputs. With none of the three v1.4 directories on disk the step does not run and every other output is unchanged; an explicit `--v14-*` that is not a directory is an input error (exit 2). The `--near-tip-correction` option of `turbinesFoam/validation/iea15mw/tools/generate_case.py` (commit 117c60f) renders the near-tip block of the production definition. Details in C.9.

**Run labels.** The body names runs by descriptive labels only; Table C.1 gives the directory behind each label (data roots: `<data-root>` = `iea15mw` of the main checkout, `<t19-root>` = `runs-t19` of the tip-pitch worktree). Earlier campaign notes use the short run names `m0`–`m3`, `ctrl`, `ds_cont`, `ra`, `asm_g`, `asm_ds_pre`, `t19_alm`, `t19_asm`, `nac_on`, `nac_off` (the keys of `summary.json`) and the mesh levels "L2", "L3", "M4", "M5"; the glossary (App. D) maps them to the labels.

<!-- BEGIN table:label_map|Table C.1 -->
**Table C.1. Run labels of the report and the run directories they stand for (only runs found on disk); library = version of the turbinesFoam library the run was made with**

| label | model | run directory | data root | tip/root as rendered | library | revs complete | note |
|---|---|---|---|---|---|---|---|
| mesh M0 (uniform D/32) | ALM | iea15mw-screen-m0-coarse | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-4 (screening horizon) | mesh of the screening |
| mesh M1 (uniform D/48) | ALM | iea15mw-screen-m1-medium | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-4 (screening horizon) | mesh of the screening |
| mesh M2 (uniform D/64) | ALM | iea15mw-screen-m2-fine | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-4 (screening horizon) | mesh of the screening |
| mesh M3 (snappy refinement) | ALM | iea15mw-screen-m3-l2 | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-4 (screening horizon) | mesh of the screening; same directory as the run 'ALM, Glauert tip, 20 rev' |
| ALM, Glauert tip, 20 rev | ALM | iea15mw-screen-m3-l2 | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-20 | revs 1-20 at dt; revs 21-25 are the dt/2 continuation; revs 1-4 are also mesh M3 of the screening |
| ALM, Glauert tip, continuation (revs 21-23) | ALM | iea15mw-l2-ctrl | <data-root>/runs | Glauert tip + Glauert root | current | 21-23 | continuation of the Glauert-tip run from rev 20 with the current library; only revs 21-23 retained |
| ALM, D&S tip, continuation (revs 21-23) | ALM | iea15mw-l2-ds | <data-root>/runs | D&S tip + Glauert root | current | 21-23 | continuation of the Glauert-tip run from rev 20; only revs 21-23 retained |
| ALM, Glauert tip + rotational augmentation, 20 rev | ALM | iea15mw-l2-ra | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-20 |  |
| ASM, Glauert tip, 20 rev | ASM | iea15mw-asm-l2 | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-20 | library inferred: its inboard band ratios equal those of the earlier-library Glauert-tip ALM |
| ASM, D&S tip, superseded library | ASM | iea15mw-asm-l2-ds | <data-root>/runs | D&S tip + Glauert root | earlier (before the surface-element tip fix) | 1-23 | superseded: D&S inert on surface elements before the fix |
| ALM, D&S tip, 20 rev | ALM | 20rev-alm | <t19-root> | D&S tip + Glauert root | current | 1-20 |  |
| ASM, D&S tip, 20 rev | ASM | 20rev-asm | <t19-root> | D&S tip + Glauert root | current | 1-20 |  |
| ALM, D&S tip, nacelle off (revs 24-26) | ALM | iea15mw-l2-ds-nac-off | <data-root>/runs | D&S tip + Glauert root | current | 24-26 | revs 24-26 of the continuation chain |
| ALM, D&S tip, nacelle on (revs 24-26) | ALM | iea15mw-l2-ds-nac-on | <data-root>/runs | D&S tip + Glauert root | current | 24-26 | revs 24-26 of the continuation chain |

*Source: `figures/iea/label_map.csv`.*
<!-- END table:label_map|Table C.1 -->

## C.2 Data availability

<!-- BEGIN table:data_availability|Table C.2 -->
**Table C.2. Datasets looked for by the generator and their state**

| dataset | path | status | detail |
|---|---|---|---|
| OLAF/BEM/WISDEM rotor summary | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/reference/olaf-15rev/rotor_summary.csv | found |  |
| spanwise reference store | turbinesFoam/validation/iea15mw/analysis/spanwise-references.csv | found |  |
| blade geometry table | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/data/iea15mw_blade.csv | found |  |
| polars | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/data/polars | found | 50 files |
| OpenFAST reference input files | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/reference | found |  |
| mesh M0 (uniform D/32) [mesh screening] | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-screen-m0-coarse | found | 4 revs read (screen horizon 4) |
| mesh M1 (uniform D/48) [mesh screening] | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-screen-m1-medium | found | 4 revs read (screen horizon 4) |
| mesh M2 (uniform D/64) [mesh screening] | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-screen-m2-fine | found | 4 revs read (screen horizon 4) |
| mesh M3 (snappy refinement) [mesh screening] | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-screen-m3-l2 | found | 4 revs read (screen horizon 4) |
| ALM, Glauert tip, 20 rev | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-screen-m3-l2 | found | revs 1-20 complete; revs 1-20 at dt; revs 21-25 are the dt/2 continuation; revs 1-4 are also mesh M3 of the screening |
| ALM, Glauert tip, continuation (revs 21-23) | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-l2-ctrl | found | revs 21-23 complete; continuation of the Glauert-tip run from rev 20 with the current library; only revs 21-23 retained |
| ALM, D&S tip, continuation (revs 21-23) | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-l2-ds | found | revs 21-23 complete; continuation of the Glauert-tip run from rev 20; only revs 21-23 retained |
| ALM, Glauert tip + rotational augmentation, 20 rev | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-l2-ra | found | revs 1-20 complete |
| ASM, Glauert tip, 20 rev | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-asm-l2 | found | revs 1-20 complete; library inferred: its inboard band ratios equal those of the earlier-library Glauert-tip ALM |
| ASM, D&S tip, superseded library | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-asm-l2-ds | found | revs 1-23 complete; superseded: D&S inert on surface elements before the fix |
| ALM, D&S tip, 20 rev | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea15mw/runs-t19/20rev-alm | found | revs 1-20 complete |
| ASM, D&S tip, 20 rev | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea15mw/runs-t19/20rev-asm | found | revs 1-20 complete |
| ALM, D&S tip, nacelle off (revs 24-26) | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-l2-ds-nac-off | found | revs 24-26 complete; revs 24-26 of the continuation chain |
| ALM, D&S tip, nacelle on (revs 24-26) | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-l2-ds-nac-on | found | revs 24-26 complete; revs 24-26 of the continuation chain |
| OLAF 15-rev spanwise table | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/reference/olaf-15rev/spanwise_olaf.csv | found |  |
| OpenFAST BEM spanwise table | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/reference/olaf-15rev/spanwise_bem.csv | found | 10.59 m/s, 7.56 rpm |
| ALM, D&S tip, 20 rev element CSVs | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea15mw/runs-t19/20rev-alm/postProcessing/actuatorLineElements/0 | found | 147 elements, blade 1 |
| ASM, D&S tip, 20 rev element CSVs | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea15mw/runs-t19/20rev-asm/postProcessing/actuatorLineElements/0 | found | 147 elements, blade 1 |
| ALM, Glauert tip, 20 rev element CSVs | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-screen-m3-l2/postProcessing/actuatorLineElements/31.9209 | found | 147 elements, blade 1 |
| ASM, Glauert tip, 20 rev element CSVs | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-asm-l2/postProcessing/actuatorLineElements/0 | found | 147 elements, blade 1 |
| IEA-22 ALM L2 D&S run | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea22mw/runs/iea22mw-l2-ds | found | revs 1-23 complete |
| IEA-22 olaf metrics | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea22mw/runs/iea22mw-olaf-dp/metrics.json | found |  |
| IEA-22 bem metrics | turbinesFoam/validation/iea22mw/analysis/bem-rated-metrics.json | found |  |
| IEA-22 spanwise vs olaf-fvw | turbinesFoam/validation/iea22mw/analysis/alm-vs-olaf-fvw-rev22-23.csv | found |  |
| IEA-22 spanwise vs openfast-bem | turbinesFoam/validation/iea22mw/analysis/alm-vs-openfast-bem-rev22-23.csv | found |  |
| documented-lost runs iea15mw-alm-20rev | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-alm-20rev | lost | coarse D/32 20-revolution ALM (origin of the quoted C_P 0.5591 and of the castellated 0.5366); deleted by the 2026-10-09 cleanup (odd/tasks/iea15mw-alm-convergence-series.md) |
| documented-lost runs iea15mw-mconv-* | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-mconv-* | lost | M1-M3 20-revolution convergence attempts, superseded by the 4-rev screening; deleted 2026-10-09 (same note) |
| documented-lost runs iea15mw-scale-* | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-scale-* | lost | HPC scaling study run directories; only the scale-summary CSVs survive (same note) |
| documented-lost runs iea15mw-decomp-* | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-decomp-* | lost | decomposition-method study run directories; only decomp-summary.csv survives (same note) |
| IEA 3.4 MW, ALM, ring sampling | turbinesFoam/validation/iea34mw/runs-v14/20rev-alm-ring | found | revs 1-20 complete |
| IEA 3.4 MW, ALM, point sampling | turbinesFoam/validation/iea34mw/runs-v14/20rev-alm-point | found | revs 1-20 complete |
| IEA 3.4 MW, ASM, ring sampling | turbinesFoam/validation/iea34mw/runs-v14/20rev-asm-ring | found | revs 1-20 complete |
| IEA 3.4 MW, ASM, point sampling | turbinesFoam/validation/iea34mw/runs-v14/20rev-asm-point | found | revs 1-20 complete |
| IEA 3.4 MW OLAF (free vortex wake) metrics | turbinesFoam/validation/iea34mw/runs/iea34mw-olaf-dp/metrics.json | found |  |
| IEA 3.4 MW OLAF node forces (force integration) | turbinesFoam/validation/iea34mw/runs/iea34mw-olaf-dp/spanwise.csv | found |  |
| IEA 3.4 MW OpenFAST BEM metrics | turbinesFoam/validation/iea34mw/analysis/bem-rated-metrics.json | found |  |
| IEA 3.4 MW CCBlade table | turbinesFoam/validation/iea34mw/analysis/ccblade-rated.json | found |  |
| IEA 15 MW, ALM, ring sampling | turbinesFoam/validation/iea15mw/runs-v14/20rev-alm-v14 | found | revs 1-20 complete |
| IEA 15 MW, ALM, point sampling | turbinesFoam/validation/iea15mw/runs-v14/20rev-alm-point-v14 | found | revs 1-20 complete |
| IEA 15 MW, ASM, ring sampling | turbinesFoam/validation/iea15mw/runs-v14/20rev-asm-v14 | found | revs 1-20 complete |
| IEA 15 MW, ASM, point sampling | turbinesFoam/validation/iea15mw/runs-v14/20rev-asm-point-v14 | found | revs 1-20 complete |
| IEA 22 MW, ALM, ring sampling | turbinesFoam/validation/iea22mw/runs-v14/20rev-alm-ring | found | revs 1-20 complete |
| IEA 22 MW, ALM, point sampling | turbinesFoam/validation/iea22mw/runs-v14/20rev-alm-point | found | revs 1-20 complete |
| IEA 22 MW, ASM, ring sampling | turbinesFoam/validation/iea22mw/runs-v14/20rev-asm-ring | found | revs 1-20 complete |
| IEA 22 MW, ASM, point sampling | turbinesFoam/validation/iea22mw/runs-v14/20rev-asm-point | found | revs 1-20 complete |
| IEA 22 MW OLAF (free vortex wake) metrics | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea22mw/runs/iea22mw-olaf-dp/metrics.json | found |  |
| IEA 22 MW OLAF node forces (force integration) | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea22mw/runs/iea22mw-olaf-dp/spanwise.csv | found |  |
| IEA 22 MW OpenFAST BEM metrics | turbinesFoam/validation/iea22mw/analysis/bem-rated-metrics.json | found |  |
| IEA 3.4 MW blade table | turbinesFoam/validation/iea34mw/data/iea34mw_blade.csv | found |  |
| IEA 15 MW blade table | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/data/iea15mw_blade.csv | found |  |
| IEA 22 MW blade table | turbinesFoam/validation/iea22mw/data/iea22mw_blade.csv | found |  |

*Source: `figures/iea/data_availability.csv`.*
<!-- END table:data_availability|Table C.2 -->

Datasets used (all found on disk at generation time):

| role | dataset |
|---|---|
| mesh screening, 4 revolutions | `iea15mw/runs/iea15mw-screen-m{0,1,2}-*` (CSV histories, case dictionaries and logs only; `processor*` and `polyMesh` were removed by the 2026-10-09 cleanup, so these three cases cannot be resumed) |
| Glauert-tip run (mesh M3), 20 revolutions plus the half-time-step continuation to revolution 25 | `iea15mw/runs/iea15mw-screen-m3-l2` |
| continuations from revolution 20 (only revolutions 21–23 retained) | `iea15mw/runs/iea15mw-l2-ctrl` (Glauert, current library), `iea15mw-l2-ds` (D&S), `iea15mw-l2-ds-nac-{on,off}` (revolutions 24–26) |
| Glauert tip + Du–Selig rotational augmentation, 20 revolutions | `iea15mw/runs/iea15mw-l2-ra` |
| ASM, Glauert tip, 20 revolutions | `iea15mw/runs/iea15mw-asm-l2` |
| ASM, D&S tip, library before the surface-element tip fix (superseded) | `iea15mw/runs/iea15mw-asm-l2-ds` |
| ALM and ASM, D&S tip + Glauert root, fresh 20 revolutions, current library | `.worktrees/tip-pitch/turbinesFoam/validation/iea15mw/runs-t19/20rev-{alm,asm}` |
| references | `iea15mw/reference/olaf-15rev/` (OLAF and BEM OpenFAST outputs; 15 revolutions of the OLAF run), `iea15mw/reference/{olaf-15rev,bem-15rev}/*.dat` (set-up), `iea15mw/analysis/spanwise-references.csv` (CCBlade block; the `olaf-fvw` block in the check of C.7) |
| IEA-22 | `.worktrees/tip-pitch/turbinesFoam/validation/iea22mw/runs/{iea22mw-l2-ds,iea22mw-olaf-dp}`, `iea22mw/analysis/{bem-rated-metrics.json,alm-vs-*-rev22-23.csv}` |
| v1.4 multi-geometry cases (twelve, 20 revolutions) | `turbinesFoam/validation/{iea15mw,iea22mw,iea34mw}/runs-v14/` of this worktree (C.9) |
| 3.4 MW references | `iea34mw/analysis/{bem-rated-metrics.json,ccblade-rated.json}` (tracked), `iea34mw/runs/iea34mw-olaf-dp/metrics.json` (untracked) |

Datasets **lost** (the generator checks that they are absent and lists them as lost; none of their numbers is used except where the text says "quoted in a note"):

- `runs/iea15mw-alm-20rev`: the coarse D/32 20-revolution ALM that produced the earlier "$C_P$ 0.5591" and the castellated "0.5366" points; deleted by the 2026-10-09 cleanup. The mesh series was rebuilt from the 4-revolution screening instead.
- `runs/iea15mw-mconv-*` (superseded 20-revolution attempts), `runs/iea15mw-scale-*` and `runs/iea15mw-decomp-*` (HPC studies; only `iea15mw-scale-summary*.csv` and `iea15mw-decomp-summary.csv` survive).
- For the meshes M0–M2 only the CSV histories survive. Element CSVs exist for blade 1 only (147 files per run); blades 2 and 3 were never written.
- The 2026-11-17 cleanup did not remove any run used here.
- Never run: the finest mesh (snappy refinement, 0.94 m, "M4") and the half-time-step check on it ("M5") were defined but not launched. No IEA-22 mesh or time-step study exists.

## C.3 Full rotor-level results, mesh and literature tables

Table C.3 lists every retained run with its model, tip and root treatment as parsed from the run's `fvOptions`, the revolutions retained and averaged, the coefficients, the dimensional power, thrust and torque, the drift at the last revolution and the Aitken asymptote; $C_Q$ is the module `ct` column and $C_T$ the module `cd` column, and $P$, $T$, $Q$ follow from the coefficients with ρ = 1.225 kg/m³ and V = 10.659 m/s. Table C.6 gives the difference of each run over each reference as 100 (run − reference)/reference; the OpenFAST BEM column is at 10.59 m/s and 7.56 rpm, not at the CFD operating point.

<!-- BEGIN table:long_runs|Table C.3 -->
**Table C.3. Rotor-level results of the retained runs (mean of revolutions = mean of the last 2 complete revolutions; delta_n = (C_P,n - C_P,n-1)/C_P,n-1 in %/rev at the last simulated revolution n; asymptote (Aitken) = geometric extrapolation of the last three revolution means; C_Q from the module 'ct' column, C_T from 'cd'; P, T, Q from the coefficients with rho = 1.225, V = 10.659)**

| run | model | tip/root treatment | revs retained | mean of revs | C_P | C_T | C_Q | P [MW] | T [MN] | Q [MN m] | drift δ_n [%/rev] | C_P asymptote (Aitken) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALM, Glauert tip, 20 rev | ALM | Glauert tip + Glauert root | 1-20 | 19-20 | 0.5365 | 0.7708 | 0.06019 | 18.21 | 2.454 | 23.13 | -0.065 | 0.5344 |
| ALM, Glauert tip, continuation (revs 21-23) | ALM | Glauert tip + Glauert root | 21-23 | 22-23 | 0.5461 | 0.7853 | 0.06127 | 18.53 | 2.500 | 23.54 | -0.449 | n/a |
| ALM, D&S tip, continuation (revs 21-23) | ALM | D&S tip + Glauert root | 21-23 | 22-23 | 0.5666 | 0.8246 | 0.06357 | 19.23 | 2.625 | 24.42 | -0.389 | 0.5635 |
| ALM, Glauert tip + rotational augmentation, 20 rev | ALM | Glauert tip + Glauert root | 1-20 | 19-20 | 0.5405 | 0.7773 | 0.06064 | 18.34 | 2.475 | 23.30 | -0.066 | 0.5383 |
| ASM, Glauert tip, 20 rev | ASM | Glauert tip + Glauert root | 1-20 | 19-20 | 0.5743 | 0.7877 | 0.06443 | 19.49 | 2.508 | 24.75 | -0.070 | 0.5722 |
| ASM, D&S tip, superseded library | ASM | D&S tip + Glauert root | 1-23 | 22-23 | 0.6187 | 0.8491 | 0.06941 | 20.99 | 2.703 | 26.67 | -0.051 | 0.6164 |
| ALM, D&S tip, 20 rev | ALM | D&S tip + Glauert root | 1-20 | 19-20 | 0.5637 | 0.8234 | 0.06324 | 19.13 | 2.621 | 24.30 | -0.071 | 0.5613 |
| ASM, D&S tip, 20 rev | ASM | D&S tip + Glauert root | 1-20 | 19-20 | 0.6066 | 0.8443 | 0.06806 | 20.58 | 2.688 | 26.15 | -0.077 | 0.6041 |
| ALM, D&S tip, nacelle off (revs 24-26) | ALM | D&S tip + Glauert root | 24-26 | 25-26 | 0.5629 | 0.8225 | 0.06316 | 19.10 | 2.619 | 24.26 | -0.117 | 0.5611 |
| ALM, D&S tip, nacelle on (revs 24-26) | ALM | D&S tip + Glauert root | 24-26 | 25-26 | 0.5644 | 0.8234 | 0.06333 | 19.15 | 2.622 | 24.33 | -0.281 | n/a |

*Source: `figures/iea/long_runs.csv`.*
<!-- END table:long_runs|Table C.3 -->

<!-- BEGIN table:rotor_references|Table C.4 -->
**Table C.4. Rotor-level numerical references (coefficients as reported; 'from shaft loads' = ElastoDyn RotTorq/RotThrust over 0.5 rho A V^n, R = 120.67532 m; the CFD operating point is 10.659 m/s, 7.518 rpm)**

| reference | V [m/s] | rpm | C_P | C_T | C_P from shaft torque | C_T from shaft thrust | operating point |
|---|---|---|---|---|---|---|---|
| WISDEM (published) | 10.659 | 7.518 | 0.4618 | 0.7718 | 0.4619 | 0.7718 | same as CFD |
| OpenFAST BEM (10.59 m/s / 7.56 rpm) | 10.590 | 7.560 | 0.4816 | 0.8026 | 0.4642 | 0.8745 | different (10.59 m/s, 7.56 rpm) |
| CCBlade BEM | 10.659 | 7.518 | 0.4910 | 0.7934 | n/a | n/a | same as CFD |
| OLAF (free vortex wake) | 10.659 | 7.518 | 0.5312 | 0.8288 | 0.5165 | 0.9008 | same as CFD |
| OLAF, force-integrated | 10.659 | 7.518 | 0.5063 | 0.8135 | n/a | n/a | same as CFD |

*Source: `figures/iea/rotor_references.csv`.*
<!-- END table:rotor_references|Table C.4 -->

Table C.5 lists every reference value of the IEA 15 MW rotor with its provenance and the intervals they span, of which Table 3.5 shows the intervals only; the OpenFAST BEM run is at another operating point and is not used in an interval.

<!-- BEGIN table:reference_interval|Table C.5 -->
**Table C.5. Reference values with their provenance and the intervals they span (coefficients as reported by the code, re-derived from the OpenFAST shaft torque and thrust, or integrated from the OLAF blade forces); the OpenFAST BEM run is at another operating point and is not used in an interval**

| quantity | reference | provenance | value | operating point | used in interval |
|---|---|---|---|---|---|
| C_P | WISDEM (published) | reported | 0.4618 | same as CFD | yes |
| C_P | WISDEM (published) | from shaft loads | 0.4619 | same as CFD | yes |
| C_P | CCBlade BEM | reported | 0.4910 | same as CFD | yes |
| C_P | OpenFAST BEM (10.59 m/s / 7.56 rpm) | reported | 0.4816 | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| C_P | OpenFAST BEM (10.59 m/s / 7.56 rpm) | from shaft loads | 0.4642 | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| C_P | OLAF, force-integrated | force-integrated | 0.5063 | same as CFD | yes |
| C_P | OLAF (free vortex wake) | reported | 0.5312 | same as CFD | yes |
| C_P | OLAF (free vortex wake) | from shaft loads | 0.5165 | same as CFD | yes |
| C_P | interval: OLAF | min: OLAF, force-integrated, force-integrated; max: OLAF (free vortex wake), reported | 0.5063 to 0.5312 | same as CFD |  |
| C_P | interval: all codes at the CFD point | min: WISDEM (published), reported; max: OLAF (free vortex wake), reported | 0.4618 to 0.5312 | same as CFD |  |
| C_T | WISDEM (published) | reported | 0.7718 | same as CFD | yes |
| C_T | WISDEM (published) | from shaft loads | 0.7718 | same as CFD | yes |
| C_T | CCBlade BEM | reported | 0.7934 | same as CFD | yes |
| C_T | OpenFAST BEM (10.59 m/s / 7.56 rpm) | reported | 0.8026 | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| C_T | OpenFAST BEM (10.59 m/s / 7.56 rpm) | from shaft loads | 0.8745 | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| C_T | OLAF, force-integrated | force-integrated | 0.8135 | same as CFD | yes |
| C_T | OLAF (free vortex wake) | reported | 0.8288 | same as CFD | yes |
| C_T | OLAF (free vortex wake) | from shaft loads | 0.9008 | same as CFD | yes |
| C_T | interval: OLAF | min: OLAF, force-integrated, force-integrated; max: OLAF (free vortex wake), from shaft loads | 0.8135 to 0.9008 | same as CFD |  |
| C_T | interval: all codes at the CFD point | min: WISDEM (published), from shaft loads; max: OLAF (free vortex wake), from shaft loads | 0.7718 to 0.9008 | same as CFD |  |

*Source: `figures/iea/reference_interval.csv`.*
<!-- END table:reference_interval|Table C.5 -->

<!-- BEGIN table:rotor_agreement|Table C.6 -->
**Table C.6. Rotor-level difference of each run over each reference (100 (run - ref)/ref; the OpenFAST BEM reference is at 10.59 m/s / 7.56 rpm, not the CFD operating point)**

| run | C_P vs OLAF (free vortex wake) [%] | C_T vs OLAF (free vortex wake) [%] | C_P vs OLAF, force-integrated [%] | C_T vs OLAF, force-integrated [%] | C_P vs CCBlade BEM [%] | C_T vs CCBlade BEM [%] | C_P vs OpenFAST BEM (10.59 m/s / 7.56 rpm) [%] | C_T vs OpenFAST BEM (10.59 m/s / 7.56 rpm) [%] | C_P vs WISDEM (published) [%] | C_T vs WISDEM (published) [%] |
|---|---|---|---|---|---|---|---|---|---|---|
| ALM, Glauert tip, 20 rev | +1.0 | -7.0 | +6.0 | -5.2 | +9.3 | -2.8 | +11.4 | -4.0 | +16.2 | -0.1 |
| ALM, Glauert tip, continuation (revs 21-23) | +2.8 | -5.3 | +7.9 | -3.5 | +11.2 | -1.0 | +13.4 | -2.2 | +18.2 | +1.7 |
| ALM, D&S tip, continuation (revs 21-23) | +6.7 | -0.5 | +11.9 | +1.4 | +15.4 | +3.9 | +17.7 | +2.7 | +22.7 | +6.8 |
| ALM, Glauert tip + rotational augmentation, 20 rev | +1.7 | -6.2 | +6.7 | -4.5 | +10.1 | -2.0 | +12.2 | -3.2 | +17.0 | +0.7 |
| ASM, Glauert tip, 20 rev | +8.1 | -5.0 | +13.4 | -3.2 | +17.0 | -0.7 | +19.3 | -1.9 | +24.4 | +2.1 |
| ASM, D&S tip, superseded library | +16.5 | +2.4 | +22.2 | +4.4 | +26.0 | +7.0 | +28.5 | +5.8 | +34.0 | +10.0 |
| ALM, D&S tip, 20 rev | +6.1 | -0.7 | +11.3 | +1.2 | +14.8 | +3.8 | +17.1 | +2.6 | +22.1 | +6.7 |
| ASM, D&S tip, 20 rev | +14.2 | +1.9 | +19.8 | +3.8 | +23.5 | +6.4 | +26.0 | +5.2 | +31.4 | +9.4 |
| ALM, D&S tip, nacelle off (revs 24-26) | +6.0 | -0.8 | +11.2 | +1.1 | +14.7 | +3.7 | +16.9 | +2.5 | +21.9 | +6.6 |
| ALM, D&S tip, nacelle on (revs 24-26) | +6.3 | -0.7 | +11.5 | +1.2 | +15.0 | +3.8 | +17.2 | +2.6 | +22.2 | +6.7 |

*Source: `figures/iea/rotor_agreement.csv`.*
<!-- END table:rotor_agreement|Table C.6 -->

<!-- BEGIN table:tilt_adjusted|Table C.7 -->
**Table C.7. First-order shaft-tilt allowance: the references carry a 6 deg shaft tilt, the CFD cases none; C_P x cos^3(tilt) is the untilted-rotor estimate of the tilted-rotor C_P (not simulated; first order, and the allowance also applies to C_T, alpha and the spanwise loads)**

| run | C_P | C_P x cos^3(tilt) | vs OLAF [%] | vs OLAF force-integrated [%] |
|---|---|---|---|---|
| ALM, Glauert tip, 20 rev | 0.5365 | 0.5277 | -0.7 | +4.2 |
| ALM, Glauert tip, continuation (revs 21-23) | 0.5461 | 0.5371 | +1.1 | +6.1 |
| ALM, D&S tip, continuation (revs 21-23) | 0.5666 | 0.5574 | +4.9 | +10.1 |
| ALM, Glauert tip + rotational augmentation, 20 rev | 0.5405 | 0.5316 | +0.1 | +5.0 |
| ASM, Glauert tip, 20 rev | 0.5743 | 0.5649 | +6.3 | +11.6 |
| ASM, D&S tip, superseded library | 0.6187 | 0.6086 | +14.6 | +20.2 |
| ALM, D&S tip, 20 rev | 0.5637 | 0.5545 | +4.4 | +9.5 |
| ASM, D&S tip, 20 rev | 0.6066 | 0.5967 | +12.3 | +17.8 |
| ALM, D&S tip, nacelle off (revs 24-26) | 0.5629 | 0.5537 | +4.2 | +9.4 |
| ALM, D&S tip, nacelle on (revs 24-26) | 0.5644 | 0.5552 | +4.5 | +9.7 |

*Source: `figures/iea/tilt_adjusted.csv`.*
<!-- END table:tilt_adjusted|Table C.7 -->

<!-- BEGIN table:rev_history_selected|Table C.8 -->
**Table C.8. Per-revolution rotor coefficients at selected revolutions (drift = change of the revolution-mean C_P from the previous revolution, delta_n = (C_P,n - C_P,n-1)/C_P,n-1)**

| run | rev | C_P | C_T | C_Q | C_P drift [%] |
|---|---|---|---|---|---|
| ALM, Glauert tip, 20 rev | 1 | 0.7216 | 0.8586 | 0.08096 | n/a |
| ALM, Glauert tip, 20 rev | 2 | 0.6288 | 0.8170 | 0.07054 | -12.868 |
| ALM, Glauert tip, 20 rev | 4 | 0.5778 | 0.7919 | 0.06482 | -2.982 |
| ALM, Glauert tip, 20 rev | 8 | 0.5493 | 0.7775 | 0.06163 | -0.706 |
| ALM, Glauert tip, 20 rev | 12 | 0.5417 | 0.7735 | 0.06077 | -0.247 |
| ALM, Glauert tip, 20 rev | 16 | 0.5381 | 0.7717 | 0.06038 | -0.124 |
| ALM, Glauert tip, 20 rev | 20 | 0.5363 | 0.7707 | 0.06017 | -0.065 |
| ASM, Glauert tip, 20 rev | 1 | 0.7655 | 0.8746 | 0.08588 | n/a |
| ASM, Glauert tip, 20 rev | 2 | 0.6748 | 0.8359 | 0.07571 | -11.844 |
| ASM, Glauert tip, 20 rev | 4 | 0.6201 | 0.8102 | 0.06957 | -2.995 |
| ASM, Glauert tip, 20 rev | 8 | 0.5889 | 0.7950 | 0.06608 | -0.729 |
| ASM, Glauert tip, 20 rev | 12 | 0.5803 | 0.7907 | 0.06510 | -0.263 |
| ASM, Glauert tip, 20 rev | 16 | 0.5762 | 0.7887 | 0.06465 | -0.134 |
| ASM, Glauert tip, 20 rev | 20 | 0.5741 | 0.7876 | 0.06441 | -0.070 |
| ALM, D&S tip, 20 rev | 1 | 0.7794 | 0.9343 | 0.08744 | n/a |
| ALM, D&S tip, 20 rev | 2 | 0.6714 | 0.8820 | 0.07532 | -13.862 |
| ALM, D&S tip, 20 rev | 4 | 0.6116 | 0.8501 | 0.06862 | -3.283 |
| ALM, D&S tip, 20 rev | 8 | 0.5785 | 0.8317 | 0.06490 | -0.774 |
| ALM, D&S tip, 20 rev | 12 | 0.5696 | 0.8267 | 0.06391 | -0.272 |
| ALM, D&S tip, 20 rev | 16 | 0.5656 | 0.8244 | 0.06345 | -0.136 |
| ALM, D&S tip, 20 rev | 20 | 0.5635 | 0.8232 | 0.06322 | -0.071 |
| ASM, D&S tip, 20 rev | 1 | 0.8316 | 0.9556 | 0.09330 | n/a |
| ASM, D&S tip, 20 rev | 2 | 0.7246 | 0.9059 | 0.08129 | -12.877 |
| ASM, D&S tip, 20 rev | 4 | 0.6600 | 0.8729 | 0.07405 | -3.299 |
| ASM, D&S tip, 20 rev | 8 | 0.6236 | 0.8535 | 0.06996 | -0.802 |
| ASM, D&S tip, 20 rev | 12 | 0.6135 | 0.8480 | 0.06883 | -0.289 |
| ASM, D&S tip, 20 rev | 16 | 0.6088 | 0.8455 | 0.06830 | -0.147 |
| ASM, D&S tip, 20 rev | 20 | 0.6064 | 0.8441 | 0.06803 | -0.077 |

*Source: `figures/iea/rev_history_selected.csv`.*
<!-- END table:rev_history_selected|Table C.8 -->

The ASM D&S run of the superseded library (cp 0.6187) is listed for completeness only: before the fix the D&S correction was inert on surface elements.

**Controlled pairs, full table.** Table C.9 lists every pair; the body shows the blade-model and tip-treatment pairs (Table 3.9). The Glauert ALM of the earlier library (<!-- BEGIN value:long_runs/m3/cp|.4f -->0.5365<!-- END value:long_runs/m3/cp|.4f -->) and the current-library Glauert control (<!-- BEGIN value:long_runs/ctrl/cp|.4f -->0.5461<!-- END value:long_runs/ctrl/cp|.4f -->) differ by a root (hub-loss) factor change between the two library versions, confined to r/R < 0.3; the inboard $c_n$ ratio to CCBlade shows the same offset (<!-- BEGIN value:spanwise_bands/m3/0.1-0.3/ccblade/cn_ratio|.3f -->0.776<!-- END value:spanwise_bands/m3/0.1-0.3/ccblade/cn_ratio|.3f --> against <!-- BEGIN value:spanwise_bands/t19_alm/0.1-0.3/ccblade/cn_ratio|.3f -->1.034<!-- END value:spanwise_bands/t19_alm/0.1-0.3/ccblade/cn_ratio|.3f -->). The rotational augmentation and the nacelle pairs are the small effects of §3.8 item 7.

<!-- BEGIN table:model_pairs|Table C.9 -->
**Table C.9. Controlled pairs at the rotor level (B over A; mean of the revolutions of B / A)**

| pair | mean of revs B / A | C_P B | C_P A | C_P [%] | C_T [%] | C_Q [%] |
|---|---|---|---|---|---|---|
| ASM over ALM, Glauert tip + root | 19-20 / 19-20 | 0.5743 | 0.5365 | +7.05 | +2.19 | +7.05 |
| ASM over ALM, D&S tip + Glauert root | 19-20 / 19-20 | 0.6066 | 0.5637 | +7.61 | +2.54 | +7.61 |
| D&S tip over Glauert tip (same library, continuation revs) | 22-23 / 22-23 | 0.5666 | 0.5461 | +3.77 | +5.01 | +3.77 |
| Du-Selig rotational augmentation on over off | 19-20 / 19-20 | 0.5405 | 0.5365 | +0.74 | +0.84 | +0.74 |
| nacelle on over off | 25-26 / 25-26 | 0.5644 | 0.5629 | +0.27 | +0.11 | +0.27 |

*Source: `figures/iea/model_pairs.csv`.*
<!-- END table:model_pairs|Table C.9 -->

Mesh screening: the full table with the per-revolution values, and the three-parameter fit of $C_P$(h) = $C_{P,\infty}$ + C h^p to the four revolution-4 values (one degree of freedom; the exponent is that of the coupled space–time refinement, the asymptote is a fit asymptote of the transient revolution-4 level and is not comparable with the production $C_P$ or with the Aitken asymptote of the 20-revolution runs):

<!-- BEGIN table:mesh_series|Table C.10 -->
**Table C.10. Mesh screening at a common 4-revolution horizon (screening, not a convergence study: transient revolutions, mixed mesh topology, an earlier library; h = dt Omega R / 0.95, dt = median step of the run)**

| mesh | cells | h [m] | dt [s] | steps/rev | C_P rev 1 | C_P rev 2 | C_P rev 3 | C_P rev 4 | C_Q rev 4 | C_T rev 4 | drift δ_4 [%/rev] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mesh M0 (uniform D/32) | 2,363,760 | 7.500 | 0.07500 | 106 | 0.7582 | 0.6554 | 0.6192 | 0.6005 | 0.06738 | 0.7965 | -3.02 |
| mesh M1 (uniform D/48) | 6,508,528 | 4.980 | 0.04980 | 160 | 0.7391 | 0.6373 | 0.6031 | 0.5850 | 0.06563 | 0.7922 | -3.00 |
| mesh M2 (uniform D/64) | 13,284,230 | 3.750 | 0.03750 | 213 | 0.7312 | 0.6310 | 0.5973 | 0.5795 | 0.06501 | 0.7909 | -2.99 |
| mesh M3 (snappy refinement) | 3,449,054 | 1.870 | 0.01870 | 427 | 0.7216 | 0.6288 | 0.5955 | 0.5778 | 0.06482 | 0.7919 | -2.98 |

*Source: `figures/iea/mesh_series.csv`.*
<!-- END table:mesh_series|Table C.10 -->

<!-- BEGIN table:mesh_fit|Table C.11 -->
**Table C.11. Three-parameter fit C_P(h) = C_P,inf + C h^p to the four rev-4 values (1 degree of freedom; screening, not a convergence study; dt follows h, so p is the exponent of the coupled space-time refinement and C_P,inf a fit asymptote of the transient rev-4 level)**

| quantity | value |
|---|---|
| p (coupled space-time) | 2.814 |
| C_P fit asymptote (rev 4) | 0.5770 |
| C | 8.152e-05 |
| rms [C_P] | 5.47e-04 |
| degrees of freedom | 1 |
| remainder of the finest mesh over the fit asymptote [%] | +0.14 |
| successive steps [%] | -2.59 / -0.95 / -0.29 |

*Source: `figures/iea/mesh_fit.csv`.*
<!-- END table:mesh_fit|Table C.11 -->

**Fig. C.1. Time-step arms on mesh M3.** The reference arm and the half-time-step arm; the reference arm is the mean of its revolution 20, the other arm the mean of revolutions 24–25.

![Time-step arms on mesh M3](figures/iea/fig04_timestep.png)

Independent turbinesFoam result on the same rotor from the literature, at a slightly different point (10.59 m/s, TSR 9, with tower and floating platform): [Miroux2024] report $C_P$ <!-- BEGIN value:literature/miroux_of/cp|.3f -->0.527<!-- END value:literature/miroux_of/cp|.3f -->, $C_T$ <!-- BEGIN value:literature/miroux_of/ct|.3f -->0.804<!-- END value:literature/miroux_of/ct|.3f --> and a thrust of <!-- BEGIN value:literature/miroux_of/thrust_MN|.2f -->2.50<!-- END value:literature/miroux_of/thrust_MN|.2f --> MN (OpenFAST in the same table: <!-- BEGIN value:literature/miroux_fast/cp|.3f -->0.491<!-- END value:literature/miroux_fast/cp|.3f -->, <!-- BEGIN value:literature/miroux_fast/ct|.3f -->0.806<!-- END value:literature/miroux_fast/ct|.3f -->, <!-- BEGIN value:literature/miroux_fast/thrust_MN|.2f -->2.55<!-- END value:literature/miroux_fast/thrust_MN|.2f --> MN).

<!-- BEGIN table:literature_context|Table C.12 -->
**Table C.12. Independent literature values on the same rotor (different wind speed, tower and floating platform; the ALM of this section is at 10.659 m/s, TSR 8.913)**

| source | V [m/s] | TSR | C_P | C_T | thrust [MN] | ALM, D&S tip: C_P over it [%] | C_T over it [%] | where |
|---|---|---|---|---|---|---|---|---|
| [Miroux2024] OpenFOAM ALM (turbinesFoam), uniform wind, tower, VolturnUS-S | 10.59 | 9 | 0.527 | 0.804 | 2.50 | +7.0 | +2.4 | turbinesFoam/articles/Msc_thesis_Mathis_Miroux_final_draft.pdf, Table 4.5 |
| [Miroux2024] OpenFAST, same table | 10.59 | 9.04 | 0.491 | 0.806 | 2.55 | +14.8 | +2.2 | same table |

*Source: `figures/iea/literature_context.csv`.*
<!-- END table:literature_context|Table C.12 -->

## C.4 Blade, element mapping and polars

The blade table (`data/iea15mw_blade.csv`) has <!-- BEGIN value:blade/stations|d -->50<!-- END value:blade/stations|d --> stations from the AeroDyn blade file, cross-checked against the WindIO outer shape (maximum chord difference 1.14e-4 m, maximum twist difference 7.6e-6°; README P0 of the case directory). The chord peaks at <!-- BEGIN value:blade/chord_max_m|.3f -->5.765<!-- END value:blade/chord_max_m|.3f --> m at r/R = <!-- BEGIN value:blade/r_over_R_chord_max|.3f -->0.230<!-- END value:blade/r_over_R_chord_max|.3f -->; the twist runs from <!-- BEGIN value:blade/twist_root_deg|.2f -->15.59<!-- END value:blade/twist_root_deg|.2f -->° at the root to <!-- BEGIN value:blade/twist_tip_deg|.2f -->-1.24<!-- END value:blade/twist_tip_deg|.2f -->° at the tip.

**Fig. C.2. Chord, twist and chord mount of the 50-station blade table.**

![Chord, twist and chord mount of the 50-station blade table](figures/iea/fig01_blade_geometry.png)

<!-- BEGIN table:blade_stations|Table C.13 -->
**Table C.13. Blade geometry at selected stations (AeroDyn blade table)**

| station | r/R | radius [m] | chord [m] | twist [deg] | chordMount | BlAFID | prebend BlCrvAC [m] |
|---|---|---|---|---|---|---|---|
| 0 | 0.033 | 3.97 | 5.200 | 15.59 | 0.500 | 1 | -0.006 |
| 6 | 0.151 | 18.30 | 5.540 | 12.42 | 0.355 | 7 | 0.116 |
| 12 | 0.270 | 32.62 | 5.703 | 7.19 | 0.250 | 13 | 0.197 |
| 25 | 0.526 | 63.66 | 4.102 | 1.56 | 0.250 | 26 | -0.093 |
| 37 | 0.763 | 92.32 | 2.973 | -1.32 | 0.250 | 38 | -1.569 |
| 43 | 0.882 | 106.64 | 2.384 | -2.16 | 0.250 | 44 | -2.666 |
| 49 | 1.000 | 120.97 | 0.500 | -1.24 | 0.250 | 50 | -3.999 |

*Source: `figures/iea/blade_stations.csv`.*
<!-- END table:blade_stations|Table C.13 -->

The mapping to the actuator-line elements follows the README of the case directory and `odd/tasks/iea15mw-blade-geometry-mapping.md`:

- `radius = HubRad + BlSpn` with `coneAngle 4` (precone is carried by the cone angle, not by flattening the rotor);
- `pitch = −(BlTwist + collective)`. The sign was derived from the element frame (positive element pitch raises the angle of attack) and confirmed with the AeroDyn angle of attack at the rated point: the wrong sign would give an angle of attack of 14.3° instead of 8.9° at r/R = 0.53;
- `chordMount` is the section aerodynamic centre (0.25 for the FFA-W3 sections, 0.316 for the SNL-FFA-W3-500 blend, 0.5 at the circular root; 37 of 50 stations exactly 0.25), **not** the structural pitch axis, because the polar pitching moment is referenced to the quarter chord;
- prebend (`BlCrvAC`, up to −4.0 m at the tip), sweep (`BlSwpAC`, up to 0.44 m) and the curve angle (`BlCrvAng`, to −5.77°) are carried per element: the rendered `elementData` rows of `runs-t19/20rev-alm/system/fvOptions` hold seven values per element (axial offset, radius, azimuth, chord, chordMount, pitch, curve angle);
- `nElements = 147` (3 per blade-table segment, about 0.80 m spacing), because the solver requires a multiple of the 49 segments.

Each of the 50 stations has its own polar (`data/polars/polar_NN.dat`, converted from the AeroDyn AirfoilInfo tables by `scripts/buildPolars.py`, `Cm` passed through without a sign change). All files carry the nominal Reynolds number $3\times10^6$ in their header; the rated-point Reynolds number is of order $10^7$, so `liftReCorrExp 0` is written in every polar file to disable the lift rescaling of `profileData::updateRe` (it would shift the zero-lift angle by 1.65° and inflate $C_l$ by about 12.5 % at the rated point). Only the drag half of the Reynolds correction stays active. The root stations (circular sections) have a polar with $C_l$ = 0. This is an open limit shared with the references (the same tables feed OpenFAST).

**Fig. C.3. $C_l$ and $C_d$ of selected station polars.**

![Cl and Cd of selected station polars](figures/iea/fig02_polars.png)

<!-- BEGIN table:polar_summary|Table C.14 -->
**Table C.14. profileData polars at selected stations**

| station | Re (nominal) | rows | Cl max | alpha at Cl max [deg] | Cd min |
|---|---|---|---|---|---|
| station 00 | 3.00e+06 | 200 | 0.000 | -180.0 | 0.3500 |
| station 12 | 3.00e+06 | 200 | 1.998 | 16.1 | 0.0147 |
| station 25 | 3.00e+06 | 200 | 1.928 | 14.2 | 0.0101 |
| station 37 | 3.00e+06 | 200 | 1.823 | 14.8 | 0.0067 |
| station 49 | 3.00e+06 | 200 | 1.804 | 14.2 | 0.0066 |

*Source: `figures/iea/polar_summary.csv`.*
<!-- END table:polar_summary|Table C.14 -->

## C.5 Radius discussion

Three radii circulate for the IEA 15-240-RWT: a rotor diameter of 240 m in the report, 241.35 m in the published ontology and tabular data, and 242.24 m in a modified copy. The case uses **R = 120.67532 m**, the projected tip radius: OpenFAST `TipRad` = 120.97 m with `PreCone` = −4° gives 2 × 120.97 × cos 4° = 241.35 m, the published diameter, and the hub radius is 3.97 m. This is the P0 decision of the case README, which also records why 242.24 m has no primary support. All coefficients of Section 3 are normalised with $A = \pi R^2$ for this R.

## C.6 Spanwise detail

Table C.15 gives, for blade 1 of each run, the band means of the angle of attack, $c_n$ and $c_t$ (rotor-plane pair) and the ratios to CCBlade and to OLAF; Table C.16 the station-wise statistics on 0.3 ≤ r/R ≤ 0.9 with the reference interpolated onto the run stations; Table C.17 the ASM over the ALM by band.

<!-- BEGIN table:spanwise_bands|Table C.15 -->
**Table C.15. Spanwise band means of blade 1 over the averaging window (mean of the last revolutions); ratios are run / reference (run c_n, c_t = rotor-plane pair; CCBlade = plane pair; OLAF 15-rev rotated from the chord frame by compare_spanwise.plane_components)**

| run | band r/R | stations | alpha [deg] | c_n | c_t | d alpha vs CCBlade [deg] | c_n / CCBlade | c_t / CCBlade | d alpha vs OLAF [deg] | c_n / OLAF | c_t / OLAF |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALM, D&S tip, 20 rev | 0.1-0.3 | 31 | 14.87 | 1.4752 | 0.5286 | +0.70 | 1.034 | 1.102 | +0.31 | 0.949 | 0.935 |
| ALM, D&S tip, 20 rev | 0.3-0.5 | 30 | 7.59 | 1.3821 | 0.2669 | +0.42 | 1.036 | 1.083 | -0.06 | 0.997 | 0.998 |
| ALM, D&S tip, 20 rev | 0.5-0.7 | 30 | 6.96 | 1.2278 | 0.1576 | +0.35 | 1.034 | 1.105 | +0.07 | 1.006 | 1.036 |
| ALM, D&S tip, 20 rev | 0.7-0.9 | 31 | 7.43 | 1.2461 | 0.1193 | +0.39 | 1.038 | 1.130 | +0.39 | 1.033 | 1.144 |
| ALM, D&S tip, 20 rev | 0.9-1 | 15 | 6.86 | 1.1838 | 0.0981 | +1.13 | 1.133 | 1.467 | +0.64 | 1.063 | 1.273 |
| ALM, D&S tip, 20 rev | 0.3-0.9 | 91 | 7.33 | 1.2849 | 0.1806 | +0.39 | 1.036 | 1.095 | +0.14 | 1.011 | 1.035 |
| ASM, D&S tip, 20 rev | 0.1-0.3 | 31 | 15.63 | 1.4608 | 0.5233 | +1.47 | 1.024 | 1.091 | +1.07 | 0.940 | 0.926 |
| ASM, D&S tip, 20 rev | 0.3-0.5 | 30 | 7.75 | 1.4015 | 0.2747 | +0.59 | 1.050 | 1.115 | +0.11 | 1.011 | 1.028 |
| ASM, D&S tip, 20 rev | 0.5-0.7 | 30 | 7.32 | 1.2680 | 0.1709 | +0.71 | 1.068 | 1.198 | +0.43 | 1.039 | 1.124 |
| ASM, D&S tip, 20 rev | 0.7-0.9 | 31 | 7.84 | 1.2893 | 0.1328 | +0.81 | 1.074 | 1.258 | +0.80 | 1.069 | 1.274 |
| ASM, D&S tip, 20 rev | 0.9-1 | 15 | 7.04 | 1.2029 | 0.1034 | +1.31 | 1.151 | 1.547 | +0.82 | 1.080 | 1.343 |
| ASM, D&S tip, 20 rev | 0.3-0.9 | 91 | 7.64 | 1.3193 | 0.1921 | +0.71 | 1.063 | 1.166 | +0.45 | 1.038 | 1.101 |
| ALM, Glauert tip, 20 rev | 0.1-0.3 | 31 | 15.41 | 1.1071 | 0.3515 | +1.25 | 0.776 | 0.733 | +0.85 | 0.712 | 0.622 |
| ALM, Glauert tip, 20 rev | 0.3-0.5 | 30 | 7.64 | 1.3675 | 0.2649 | +0.47 | 1.025 | 1.075 | -0.00 | 0.986 | 0.991 |
| ALM, Glauert tip, 20 rev | 0.5-0.7 | 30 | 6.95 | 1.2262 | 0.1572 | +0.35 | 1.033 | 1.102 | +0.06 | 1.005 | 1.034 |
| ALM, Glauert tip, 20 rev | 0.7-0.9 | 31 | 7.50 | 1.2225 | 0.1184 | +0.46 | 1.018 | 1.122 | +0.46 | 1.014 | 1.136 |
| ALM, Glauert tip, 20 rev | 0.9-1 | 15 | 7.64 | 0.8315 | 0.0761 | +1.92 | 0.795 | 1.139 | +1.43 | 0.747 | 0.988 |
| ALM, Glauert tip, 20 rev | 0.3-0.9 | 91 | 7.36 | 1.2715 | 0.1795 | +0.43 | 1.025 | 1.089 | +0.17 | 1.000 | 1.028 |
| ASM, Glauert tip, 20 rev | 0.1-0.3 | 31 | 16.36 | 1.1005 | 0.3514 | +2.20 | 0.771 | 0.733 | +1.80 | 0.708 | 0.622 |
| ASM, Glauert tip, 20 rev | 0.3-0.5 | 30 | 7.79 | 1.3849 | 0.2719 | +0.63 | 1.038 | 1.104 | +0.15 | 0.999 | 1.017 |
| ASM, Glauert tip, 20 rev | 0.5-0.7 | 30 | 7.31 | 1.2656 | 0.1702 | +0.70 | 1.066 | 1.193 | +0.41 | 1.037 | 1.119 |
| ASM, Glauert tip, 20 rev | 0.7-0.9 | 31 | 7.89 | 1.2568 | 0.1305 | +0.86 | 1.047 | 1.236 | +0.86 | 1.042 | 1.252 |
| ASM, Glauert tip, 20 rev | 0.9-1 | 15 | 7.82 | 0.8351 | 0.0790 | +2.09 | 0.799 | 1.181 | +1.61 | 0.750 | 1.025 |
| ASM, Glauert tip, 20 rev | 0.3-0.9 | 91 | 7.67 | 1.3019 | 0.1902 | +0.73 | 1.049 | 1.154 | +0.48 | 1.024 | 1.090 |

*Source: `figures/iea/spanwise_bands.csv`.*
<!-- END table:spanwise_bands|Table C.15 -->

<!-- BEGIN table:spanwise_stats|Table C.16 -->
**Table C.16. Station-wise agreement on 0.3 <= r/R <= 0.9 (reference interpolated onto the run stations; relative difference 100 (run - ref)/ref)**

| run | reference | quantity | stations | mean [%] | RMS [%] | max |dev| [%] | r/R at max | mean alpha diff [deg] |
|---|---|---|---|---|---|---|---|---|
| ALM, D&S tip, 20 rev | CCBlade BEM | alpha [deg] | 91 | +5.7 | 5.7 | 7.1 | 0.385 | +0.393 |
| ALM, D&S tip, 20 rev | CCBlade BEM | c_n | 91 | +3.7 | 3.8 | 5.0 | 0.326 |  |
| ALM, D&S tip, 20 rev | CCBlade BEM | c_t | 91 | +11.4 | 11.6 | 14.9 | 0.826 |  |
| ALM, D&S tip, 20 rev | OLAF (15 rev) | alpha [deg] | 91 | +2.1 | 3.6 | 8.9 | 0.899 | +0.149 |
| ALM, D&S tip, 20 rev | OLAF (15 rev) | c_n | 91 | +1.4 | 2.2 | 5.4 | 0.899 |  |
| ALM, D&S tip, 20 rev | OLAF (15 rev) | c_t | 91 | +7.5 | 10.5 | 24.9 | 0.899 |  |
| ASM, D&S tip, 20 rev | CCBlade BEM | alpha [deg] | 91 | +10.3 | 10.4 | 13.1 | 0.701 | +0.709 |
| ASM, D&S tip, 20 rev | CCBlade BEM | c_n | 91 | +6.5 | 6.6 | 8.4 | 0.728 |  |
| ASM, D&S tip, 20 rev | CCBlade BEM | c_t | 91 | +20.1 | 20.9 | 28.9 | 0.826 |  |
| ASM, D&S tip, 20 rev | OLAF (15 rev) | alpha [deg] | 91 | +6.6 | 7.9 | 14.0 | 0.879 | +0.465 |
| ASM, D&S tip, 20 rev | OLAF (15 rev) | c_n | 91 | +4.2 | 4.9 | 8.5 | 0.879 |  |
| ASM, D&S tip, 20 rev | OLAF (15 rev) | c_t | 91 | +16.0 | 19.6 | 37.6 | 0.879 |  |
| ALM, Glauert tip, 20 rev | CCBlade BEM | alpha [deg] | 91 | +6.2 | 6.3 | 10.5 | 0.306 | +0.431 |
| ALM, Glauert tip, 20 rev | CCBlade BEM | c_n | 91 | +2.7 | 3.1 | 4.8 | 0.517 |  |
| ALM, Glauert tip, 20 rev | CCBlade BEM | c_t | 91 | +10.8 | 11.0 | 14.7 | 0.820 |  |
| ALM, Glauert tip, 20 rev | OLAF (15 rev) | alpha [deg] | 91 | +2.7 | 4.4 | 12.8 | 0.899 | +0.187 |
| ALM, Glauert tip, 20 rev | OLAF (15 rev) | c_n | 91 | +0.4 | 1.5 | 3.8 | 0.313 |  |
| ALM, Glauert tip, 20 rev | OLAF (15 rev) | c_t | 91 | +7.0 | 9.9 | 20.9 | 0.873 |  |
| ASM, Glauert tip, 20 rev | CCBlade BEM | alpha [deg] | 91 | +10.6 | 10.7 | 13.1 | 0.899 | +0.734 |
| ASM, Glauert tip, 20 rev | CCBlade BEM | c_n | 91 | +5.2 | 5.6 | 7.8 | 0.728 |  |
| ASM, Glauert tip, 20 rev | CCBlade BEM | c_t | 91 | +18.8 | 19.7 | 27.2 | 0.814 |  |
| ASM, Glauert tip, 20 rev | OLAF (15 rev) | alpha [deg] | 91 | +7.0 | 8.3 | 17.0 | 0.899 | +0.491 |
| ASM, Glauert tip, 20 rev | OLAF (15 rev) | c_n | 91 | +2.8 | 3.7 | 5.7 | 0.787 |  |
| ASM, Glauert tip, 20 rev | OLAF (15 rev) | c_t | 91 | +14.8 | 18.1 | 32.1 | 0.840 |  |

*Source: `figures/iea/spanwise_stats.csv`.*
<!-- END table:spanwise_stats|Table C.16 -->

<!-- BEGIN table:asm_vs_alm_bands|Table C.17 -->
**Table C.17. ASM over ALM by r/R band (compare_spanwise.compare_profiles; alpha difference B - A, c_n and c_t ratios B / A)**

| pair | band r/R | stations | alpha ALM [deg] | alpha ASM [deg] | d alpha [deg] | c_n ASM/ALM | c_t ASM/ALM |
|---|---|---|---|---|---|---|---|
| D&S + Glauert root | 0.1-0.3 | 31 | 14.87 | 15.63 | +0.76 | 0.990 | 0.990 |
| D&S + Glauert root | 0.3-0.5 | 30 | 7.59 | 7.75 | +0.17 | 1.014 | 1.029 |
| D&S + Glauert root | 0.5-0.7 | 30 | 6.96 | 7.32 | +0.36 | 1.033 | 1.084 |
| D&S + Glauert root | 0.7-0.9 | 31 | 7.43 | 7.84 | +0.42 | 1.035 | 1.113 |
| D&S + Glauert root | 0.9-1 | 15 | 6.86 | 7.04 | +0.18 | 1.016 | 1.055 |
| D&S + Glauert root | 0.1-1 | 137 | 8.98 | 9.38 | +0.40 | 1.016 | 1.028 |
| Glauert tip + root | 0.1-0.3 | 31 | 15.41 | 16.36 | +0.95 | 0.994 | 1.000 |
| Glauert tip + root | 0.3-0.5 | 30 | 7.64 | 7.79 | +0.16 | 1.013 | 1.027 |
| Glauert tip + root | 0.5-0.7 | 30 | 6.95 | 7.31 | +0.35 | 1.032 | 1.083 |
| Glauert tip + root | 0.7-0.9 | 31 | 7.50 | 7.89 | +0.40 | 1.028 | 1.102 |
| Glauert tip + root | 0.9-1 | 15 | 7.64 | 7.82 | +0.18 | 1.004 | 1.037 |
| Glauert tip + root | 0.1-1 | 137 | 9.22 | 9.65 | +0.44 | 1.016 | 1.036 |

*Source: `figures/iea/asm_vs_alm_bands.csv`.*
<!-- END table:asm_vs_alm_bands|Table C.17 -->

<!-- BEGIN table:torque_distribution|Table C.18 -->
**Table C.18. Power coefficient contribution per r/R band (integral of 3 Ft r dr x Omega / (0.5 rho A V^3)); OLAF uses its AeroDyn node forces rotated into the rotor plane, trapezoid rule**

| run | integrated C_P | band 0-0.3 | band 0.3-0.5 | band 0.5-0.7 | band 0.7-0.9 | band 0.9-1 |
|---|---|---|---|---|---|---|
| ALM, D&S tip, 20 rev | 0.5614 | 0.0404 | 0.0956 | 0.1426 | 0.1954 | 0.0875 |
| ASM, D&S tip, 20 rev | 0.6043 | 0.0398 | 0.0985 | 0.1550 | 0.2183 | 0.0927 |
| ALM, Glauert tip, 20 rev | 0.5345 | 0.0325 | 0.0950 | 0.1423 | 0.1940 | 0.0707 |
| ASM, Glauert tip, 20 rev | 0.5723 | 0.0323 | 0.0977 | 0.1545 | 0.2142 | 0.0735 |
| OLAF (force-integrated) | 0.5063 | 0.0401 | 0.0954 | 0.1383 | 0.1652 | 0.0673 |

*Source: `figures/iea/torque_distribution.csv`.*
<!-- END table:torque_distribution|Table C.18 -->

The projection width against the local chord (the quantity behind the ε/c numbers of §3.2.3):

<!-- BEGIN table:epsilon_ratio|Table C.19 -->
**Table C.19. Projection width of the IEA runs against the local chord: epsilon = 2 m_f h (m_f = meshFactor as rendered, h = finest cell = dt Omega R / 0.95, assuming every element lies in the finest refinement region); the ALM velocity-sampling ring is concentric with the element and has the radius velocitySampleRadius x epsilon**

| station | r/R | chord [m] | epsilon [m] | epsilon/c | chord/h |
|---|---|---|---|---|---|
| 0 | 0.033 | 5.200 | 3.74 | 0.72 | 2.78 |
| 6 | 0.151 | 5.540 | 3.74 | 0.68 | 2.96 |
| 12 | 0.270 | 5.703 | 3.74 | 0.66 | 3.05 |
| 25 | 0.526 | 4.102 | 3.74 | 0.91 | 2.19 |
| 37 | 0.763 | 2.973 | 3.74 | 1.26 | 1.59 |
| 43 | 0.882 | 2.384 | 3.74 | 1.57 | 1.27 |
| 49 | 1.000 | 0.500 | 3.74 | 7.48 | 0.27 |

*Source: `figures/iea/epsilon_ratio.csv`.*
<!-- END table:epsilon_ratio|Table C.19 -->

**Fig. C.4. Rotor-plane normal coefficient $c_n$ along the blade.**

![Normal coefficient c_n along the blade](figures/iea/fig07_spanwise_cn.png)

**Fig. C.5. Rotor-plane tangential coefficient $c_t$ along the blade.**

![Tangential coefficient c_t along the blade](figures/iea/fig08_spanwise_ct.png)

**Fig. C.6. Angle of attack along the blade.**

![Angle of attack along the blade](figures/iea/fig09_spanwise_alpha.png)

## C.7 Check of the OLAF reference store

The `olaf-fvw` block of `analysis/spanwise-references.csv` stated "converged 15-revolution run" but had been imported (`import_olaf_reference.py`, default source `reference/olaf-rated/`) from a 32 s (4-revolution) run (`reference/olaf-rated/*.fst`: `TMax 32.0`), whose rotor $C_P$ is 0.5897 (`reference/olaf-rated/rotor_summary.csv`) against 0.5312 for the 120 s run (`reference/olaf-15rev/`, `TMax 120.0`). On 2026-11-24 the block was re-imported from `reference/olaf-15rev/spanwise_olaf.csv` (150 rows, 50 stations × `alpha_deg`/`cn`/`ct`; no other block of the store changed). The note on every row now states the true source, derived by the importer from the run directory and not typed: run `TMax 120 s` (15.04 revolutions at 7.518 rpm), spanwise means over the last 23.943 s (3.00 revolutions). The defective block overstated the loading: against the converged profile its band means on r/R 0.3–0.9 differed by −6.2 % in angle of attack, −4.0 % in the chord-normal and −10.6 % in the chord-tangential coefficient (T8 record). Table C.20 is kept as a provenance check: it compares the store with the `olaf-15rev` table that every OLAF spanwise comparison of Section 3 reads, and must show zero difference.

<!-- BEGIN table:olaf_store_vs_15rev|Table C.20 -->
**Table C.20. Provenance check: 'olaf-fvw' block of the reference store against the 15-revolution OLAF table (reference/olaf-15rev) it is imported from; band means**

| band r/R | store alpha [deg] | store cx | store cy | 15rev alpha [deg] | 15rev cx | 15rev cy | alpha diff [%] | cx diff [%] | cy diff [%] |
|---|---|---|---|---|---|---|---|---|---|
| 0.1-0.3 | 14.560 | 1.554 | 0.565 | 14.560 | 1.554 | 0.565 | +0.0 | +0.0 | +0.0 |
| 0.3-0.5 | 7.643 | 1.387 | 0.267 | 7.643 | 1.387 | 0.267 | +0.0 | +0.0 | +0.0 |
| 0.5-0.7 | 6.892 | 1.220 | 0.152 | 6.892 | 1.220 | 0.152 | +0.0 | +0.0 | +0.0 |
| 0.7-0.9 | 7.038 | 1.206 | 0.104 | 7.038 | 1.206 | 0.104 | +0.0 | +0.0 | +0.0 |
| 0.9-1 | 6.215 | 1.114 | 0.077 | 6.215 | 1.114 | 0.077 | +0.0 | +0.0 | +0.0 |
| 0.3-0.9 | 7.191 | 1.271 | 0.175 | 7.191 | 1.271 | 0.175 | +0.0 | +0.0 | +0.0 |

*Source: `figures/iea/olaf_store_vs_15rev.csv`.*
<!-- END table:olaf_store_vs_15rev|Table C.20 -->

Spanwise ratios quoted in earlier campaign notes against `olaf-fvw` (for example "$c_n$ 0.96–1.06", "$c_t$ not comparable") were computed against the defective block and should not be reused; the ratios of Section 3 and every later run of `compare_spanwise.py --references` or `band_ratio_vs_reference.py --source olaf-fvw` on a checkout holding the corrected store use the converged profile. The corrected store is a commit of the report branch (`docs/validation-report`); the main checkout, on `feat/phasevi-paper-yaw-pilot`, holds the earlier block until that branch picks the commit up, so the generator is run with `--store` pointing at the corrected file (C.1).

## C.8 Earlier IEA-22 run in the IEA configuration

This case rests on one mesh, one run and no time-step study; it illustrates the IEA-15 pattern and is not evidence. It mirrors the IEA-15 case with the IEA-22 definition [Zahle2024]: R = 142 m (OpenFAST `TipRad`, no precone projection), rated point 11.134927 m/s, 6.853997 rpm, collective pitch 4.127462°, no shaft tilt, tower on, mesh proportions in rotor-radius units equal to the IEA-15 mesh M3 (3,357,872 cells, dt 0.021 s, 60 tower elements). The ALM run is the D&S tip with Glauert root, <!-- BEGIN value:iea22/alm/drift_rev|d -->23<!-- END value:iea22/alm/drift_rev|d --> complete revolutions (drift δ = <!-- BEGIN value:iea22/alm/drift_pct_per_rev|+.3f -->-0.016<!-- END value:iea22/alm/drift_pct_per_rev|+.3f --> %/rev at the last one). The references are OpenFAST in double precision: BEM (1 revolution averaged) and OLAF (converged, 2 revolutions averaged), both with the same tilt-free, tower-on set-up as the CFD, so no tilt allowance applies (Table C.21, Fig. C.7). In Table C.21 the columns marked 'reported' are the coefficients the AeroDyn module itself reports; the other $C_P$ and $C_T$ of OpenFAST are re-derived from its rotor loads with the CFD normalisation (§3.1).

<!-- BEGIN table:iea22_rotor|Table C.21 -->
**Table C.21. IEA-22-280-RWT rated point (11.134927 m/s, 6.853997 rpm, pitch 4.127462 deg, tilt off), illustrative only (one mesh, one run, no time-step study): ALM against the OpenFAST references (C_P, C_T and C_Q of the ALM are the module outputs, those of OpenFAST are re-derived from its rotor loads with the CFD normalisation; 'reported' = the coefficients the AeroDyn module itself reports)**

| case | C_P | C_T | C_Q | C_P (reported) | C_T (reported) |
|---|---|---|---|---|---|
| OpenFAST OLAF (double precision) | 0.4560 | 0.6529 | 0.04982 | 0.4639 | 0.6629 |
| OpenFAST BEM | 0.4524 | 0.6417 | 0.04943 | 0.4602 | 0.6516 |
| ALM, D&S tip | 0.4968 | 0.6577 | 0.05427 |  |  |

*Source: `figures/iea/iea22_rotor.csv`.*
<!-- END table:iea22_rotor|Table C.21 -->

The ALM $C_P$ is <!-- BEGIN value:iea22/alm_vs/olaf/cp_pct|+.1f -->+8.9<!-- END value:iea22/alm_vs/olaf/cp_pct|+.1f --> % over OLAF and <!-- BEGIN value:iea22/alm_vs/bem/cp_pct|+.1f -->+9.8<!-- END value:iea22/alm_vs/bem/cp_pct|+.1f --> % over BEM; $C_T$ is <!-- BEGIN value:iea22/alm_vs/olaf/ct_pct|+.1f -->+0.7<!-- END value:iea22/alm_vs/olaf/ct_pct|+.1f --> % and <!-- BEGIN value:iea22/alm_vs/bem/ct_pct|+.1f -->+2.5<!-- END value:iea22/alm_vs/bem/ct_pct|+.1f --> % respectively. The angle of attack agrees with OLAF within <!-- BEGIN value:iea22/bands/OLAF/0.1-0.3/d_alpha|+.2f -->+0.44<!-- END value:iea22/bands/OLAF/0.1-0.3/d_alpha|+.2f -->° in every band and $c_n$ to <!-- BEGIN value:iea22/bands/OLAF/0.3-0.5/cn_ratio|.3f -->1.006<!-- END value:iea22/bands/OLAF/0.3-0.5/cn_ratio|.3f -->–<!-- BEGIN value:iea22/bands/OLAF/0.8-0.95/cn_ratio|.3f -->1.029<!-- END value:iea22/bands/OLAF/0.8-0.95/cn_ratio|.3f --> over r/R 0.3–0.95 (ratio of the ALM rotor-plane $c_n$ to the AeroDyn chord-frame $c_n$, hence cos θ away from a frame-consistent ratio; band table: Table C.22); the inboard band 0.1–0.3 is the exception (<!-- BEGIN value:iea22/bands/OLAF/0.1-0.3/cn_ratio|.3f -->0.942<!-- END value:iea22/bands/OLAF/0.1-0.3/cn_ratio|.3f -->). The same signature as IEA-15 (thrust and normal load close, power high) appears; since angle of attack and $c_n$ agree, the excess is inferred to be tangential, but the committed $c_t$ ratios were not used because the OLAF $c_t$ frame of this case is an open item. IEA-22 has no ASM run, no mesh or time-step study and no tip variants.

**Fig. C.7. IEA-22 ALM against OpenFAST (illustrative only).** Left: ratio of the ALM $c_n$ to the AeroDyn $c_n$; right: angle-of-attack difference.

![IEA-22 ALM against OpenFAST: c_n ratio and alpha difference](figures/iea/fig12_iea22_spanwise.png)

<!-- BEGIN table:iea22_bands|Table C.22 -->
**Table C.22. IEA-22 ALM against OpenFAST by r/R band (mean of revs 22-23; c_n ratio keeps the historical chord-frame definition of the committed CSV)**

| reference | band r/R | stations | d alpha [deg] | c_n ratio |
|---|---|---|---|---|
| OLAF | 0.1-0.3 | 36 | +0.44 | 0.942 |
| OLAF | 0.3-0.5 | 36 | +0.19 | 1.006 |
| OLAF | 0.5-0.8 | 54 | +0.18 | 1.016 |
| OLAF | 0.8-0.95 | 26 | +0.31 | 1.029 |
| OLAF | 0.95-1 | 9 | +0.05 | 1.006 |
| BEM | 0.1-0.3 | 36 | +0.29 | 0.925 |
| BEM | 0.3-0.5 | 36 | +0.16 | 1.003 |
| BEM | 0.5-0.8 | 54 | +0.22 | 1.025 |
| BEM | 0.8-0.95 | 26 | +0.53 | 1.063 |
| BEM | 0.95-1 | 9 | +1.35 | 1.202 |

*Source: `figures/iea/iea22_bands.csv`.*
<!-- END table:iea22_bands|Table C.22 -->

The $c_n$ ratio is the ALM rotor-plane normal coefficient over the AeroDyn chord-normal coefficient and keeps the historical chord-frame definition of the committed CSV, hence it is about cos θ away from the frame-consistent ratio. The committed $c_t$ ratios were not used because of the open OLAF $c_t$ frame item of the IEA-22 case record.

## C.9 Three-rotor runs (v1.4): set-up, data, references and convergence

**Cases.** Twelve cases of 20 revolutions each: the IEA 3.4-130-RWT, 15-240-RWT and 22-280-RWT rotors, ALM and ASM, ring and point velocity sampling (§3.7). They are in `turbinesFoam/validation/iea15mw/runs-v14/` (`20rev-{alm,asm}-v14` for the ring pair, `20rev-{alm,asm}-point-v14` for the point pair), `turbinesFoam/validation/iea22mw/runs-v14/` and `turbinesFoam/validation/iea34mw/runs-v14/` (`20rev-{alm,asm}-{ring,point}` in both) of the report worktree; the data are untracked (git-ignored) and each directory has a README with the render commands. All twelve ran on 96 ranks with the production library `lib-m20-c542af8` (the Slurm scripts of the three packages); the meshes are the snappyHexMesh level-2 meshes of the IEA-15 platform in units of the rotor radius (3,853,584 cells for the 3.4 MW rotor, 3,449,054 for the 15 MW, 3,357,872 for the 22 MW; the READMEs of the three `runs-v14` directories). The cases write rotor-level output (`postProcessing/turbines/0/turbine.csv`) only: there are no element files, hence no spanwise result for these cases.

**Rotors.** Read from the rendered cases, the rotors are the IEA 3.4-130-RWT (an onshore rotor; [Bortolotti2019]; $R$ = <!-- BEGIN value:multigeom/iea34/rotor/R|.2f -->64.91<!-- END value:multigeom/iea34/rotor/R|.2f --> m, $V$ = <!-- BEGIN value:multigeom/iea34/rotor/V|.3f -->9.813<!-- END value:multigeom/iea34/rotor/V|.3f --> m/s, <!-- BEGIN value:multigeom/iea34/rotor/rpm|.3f -->11.558<!-- END value:multigeom/iea34/rotor/rpm|.3f --> rpm), the IEA 15-240-RWT ($R$ = <!-- BEGIN value:multigeom/iea15/rotor/R|.2f -->120.68<!-- END value:multigeom/iea15/rotor/R|.2f --> m, $V$ = <!-- BEGIN value:multigeom/iea15/rotor/V|.3f -->10.659<!-- END value:multigeom/iea15/rotor/V|.3f --> m/s, <!-- BEGIN value:multigeom/iea15/rotor/rpm|.3f -->7.518<!-- END value:multigeom/iea15/rotor/rpm|.3f --> rpm) and the IEA 22-280-RWT ($R$ = <!-- BEGIN value:multigeom/iea22/rotor/R|.2f -->142.00<!-- END value:multigeom/iea22/rotor/R|.2f --> m, $V$ = <!-- BEGIN value:multigeom/iea22/rotor/V|.3f -->11.135<!-- END value:multigeom/iea22/rotor/V|.3f --> m/s, <!-- BEGIN value:multigeom/iea22/rotor/rpm|.3f -->6.854<!-- END value:multigeom/iea22/rotor/rpm|.3f --> rpm), each at the rated point of its reference files, tilt-free, with the tower. Each case runs 20 revolutions from a fresh start on one mesh per rotor (the mesh proportions of the IEA-15 platform in units of the rotor radius) with the platform time step: <!-- BEGIN value:multigeom/iea34/cases/asm_ring/steps_per_rev|d -->426<!-- END value:multigeom/iea34/cases/asm_ring/steps_per_rev|d -->, <!-- BEGIN value:multigeom/iea15/cases/asm_ring/steps_per_rev|d -->427<!-- END value:multigeom/iea15/cases/asm_ring/steps_per_rev|d --> and <!-- BEGIN value:multigeom/iea22/cases/asm_ring/steps_per_rev|d -->417<!-- END value:multigeom/iea22/cases/asm_ring/steps_per_rev|d --> steps per revolution (3.4, 15, 22 MW).

**Differences from the Phase VI run** (stated, not hidden; Table C.23):

**Table C.23. Differences between the three-rotor runs and the Phase VI run**

| item | Phase VI | three-rotor runs |
|---|---|---|
| time step | 1 ms | the IEA platform rule: the tip moves 0.95 of a cell per step (the Phase VI 1 ms would cost about eight times more here) |
| tower | none | present, as in the references |
| mesh | structured | the graded snappyHexMesh platform of the IEA-15 reference, one mesh per rotor, no mesh or time-step study of these cases |
| ASM | five chordwise strips | five chordwise strips, as the IEA-15 ASM |
| polars | the measured S809 table | the per-station polars of each rotor's reference files (the files OpenFAST uses) |
| averaging | revolutions 12–20 | the last <!-- BEGIN value:multigeom/window_revs|d -->2<!-- END value:multigeom/window_revs|d --> of 20 revolutions; the drift at revolution 20 is in Table C.25 |
| comparison | measurements | numerical references only |

**What counts as a result.** A case is *complete* when the last row of its history lies within 0.1 % of <!-- BEGIN value:multigeom/required_revs|d -->20<!-- END value:multigeom/required_revs|d --> revolutions of accumulated azimuth; a case with fewer is *pending* and one that is not on disk is *missing*. Neither carries a number in any table or figure, and `summary.json` has no `cp` for it. The level of a result is the mean of the last <!-- BEGIN value:multigeom/window_revs|d -->2<!-- END value:multigeom/window_revs|d --> complete revolutions, and the drift and the Aitken asymptote are the definitions of §3.3.3 (`plateau`, `rev_history.per_revolution`). **State at the time of writing:** <!-- BEGIN value:multigeom/n_complete|d -->12<!-- END value:multigeom/n_complete|d --> complete, <!-- BEGIN value:multigeom/n_pending|d -->0<!-- END value:multigeom/n_pending|d --> pending, <!-- BEGIN value:multigeom/n_missing|d -->0<!-- END value:multigeom/n_missing|d --> missing. A case that is still running is rendered *pending*; a plain rerun of the generator after it finishes fills its rows and the figures.

<!-- BEGIN table:multigeom_references|Table C.24 -->
**Table C.24. Numerical reference values of the three rotors with their provenance: 'reported' = the code's own coefficient (AeroDyn RtAeroCp / RtAeroCt, or the published CCBlade and WISDEM values), 'from rotor loads' = OpenFAST rotor power and thrust over 0.5 rho pi R^2 V^n (3.4 and 22 MW), 'from shaft loads' = ElastoDyn torque and thrust over the same normalisation (15 MW), 'force-integrated' = the OLAF blade forces integrated; only values at the CFD operating point enter the intervals**

| turbine | reference | provenance | V [m/s] | rpm | C_P | C_T | class | operating point | used in interval |
|---|---|---|---|---|---|---|---|---|---|
| IEA 3.4 MW | OLAF (free vortex wake) | reported | 9.813 | 11.558 | 0.5159 | 0.8481 | OLAF | same as CFD | yes |
| IEA 3.4 MW | OLAF (free vortex wake) | from rotor loads | 9.813 | 11.558 | 0.5071 | 0.8363 | OLAF | same as CFD | yes |
| IEA 3.4 MW | OLAF, force-integrated | force-integrated | 9.813 | 11.558 | 0.5071 | 0.8345 | OLAF | same as CFD | yes |
| IEA 3.4 MW | OpenFAST BEM | reported | 9.813 | 11.558 | 0.4908 | 0.8235 | BEM-class | same as CFD | yes |
| IEA 3.4 MW | OpenFAST BEM | from rotor loads | 9.813 | 11.558 | 0.4824 | 0.8121 | BEM-class | same as CFD | yes |
| IEA 3.4 MW | CCBlade BEM | published (its own area) | 9.813 | 11.558 | 0.4716 | 0.8068 | BEM-class | same as CFD | yes |
| IEA 3.4 MW | CCBlade BEM | on pi R^2 | 9.813 | 11.558 | 0.4697 | 0.8036 | BEM-class | same as CFD | yes |
| IEA 15 MW | WISDEM (published) | reported | 10.659 | 7.518 | 0.4618 | 0.7718 | BEM-class | same as CFD | yes |
| IEA 15 MW | WISDEM (published) | from shaft loads | 10.659 | 7.518 | 0.4619 | 0.7718 | BEM-class | same as CFD | yes |
| IEA 15 MW | CCBlade BEM | reported | 10.659 | 7.518 | 0.4910 | 0.7934 | BEM-class | same as CFD | yes |
| IEA 15 MW | OpenFAST BEM (10.59 m/s / 7.56 rpm) | reported | 10.590 | 7.560 | 0.4816 | 0.8026 | BEM-class | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| IEA 15 MW | OpenFAST BEM (10.59 m/s / 7.56 rpm) | from shaft loads | 10.590 | 7.560 | 0.4642 | 0.8745 | BEM-class | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| IEA 15 MW | OLAF, force-integrated | force-integrated | 10.659 | 7.518 | 0.5063 | 0.8135 | OLAF | same as CFD | yes |
| IEA 15 MW | OLAF (free vortex wake) | reported | 10.659 | 7.518 | 0.5312 | 0.8288 | OLAF | same as CFD | yes |
| IEA 15 MW | OLAF (free vortex wake) | from shaft loads | 10.659 | 7.518 | 0.5165 | 0.9008 | OLAF | same as CFD | yes |
| IEA 22 MW | OLAF (free vortex wake) | reported | 11.135 | 6.854 | 0.4639 | 0.6629 | OLAF | same as CFD | yes |
| IEA 22 MW | OLAF (free vortex wake) | from rotor loads | 11.135 | 6.854 | 0.4560 | 0.6529 | OLAF | same as CFD | yes |
| IEA 22 MW | OLAF, force-integrated | force-integrated | 11.135 | 6.854 | 0.4521 | 0.6499 | OLAF | same as CFD | yes |
| IEA 22 MW | OpenFAST BEM | reported | 11.135 | 6.854 | 0.4602 | 0.6516 | BEM-class | same as CFD | yes |
| IEA 22 MW | OpenFAST BEM | from rotor loads | 11.135 | 6.854 | 0.4524 | 0.6417 | BEM-class | same as CFD | yes |

*Source: `figures/iea/multigeom_references.csv`.*
<!-- END table:multigeom_references|Table C.24 -->

**Reference sources.** 3.4 MW: `iea34mw/analysis/bem-rated-metrics.json` (OpenFAST v5.0.0 AeroDyn BEM, 1 revolution averaged), `iea34mw/runs/iea34mw-olaf-dp/metrics.json` (OLAF, double precision, 2 revolutions averaged, converged; untracked) and `iea34mw/analysis/ccblade-rated.json` (the published CCBlade table at the same point; its normalisation uses R = 64.7801 m, 0.2 % below the package, so the package-area values are listed too). 22 MW: `iea22mw/analysis/bem-rated-metrics.json` and the tip-pitch worktree's `iea22mw/runs/iea22mw-olaf-dp/metrics.json` (untracked). 15 MW: the sources of C.1 and C.2. "Reported" is the AeroDyn coefficient (`RtAeroCp`, `RtAeroCt` for 3.4 and 22 MW) and "from rotor loads" is `RtAeroPwr`, `RtAeroFxh` over $\tfrac12\rho\pi R^2V^n$ with R the package radius; the 15 MW "from shaft loads" are the ElastoDyn torque and thrust over the same normalisation (§3.2.4). How closely each code closes is Table C.28; the 15 MW OLAF thrust mismatch (whose sign is the opposite of that of the 3.4 and 22 MW runs) is discussed in §3.2.4. The 15 MW OpenFAST BEM run is at 10.59 m/s and 7.56 rpm and is listed, not used. The 3.4 and 22 MW OpenFAST references have no shaft tilt, as the CFD; the 15 MW ones have 6°.

<!-- BEGIN table:multigeom_convergence|Table C.25 -->
**Table C.25. Iterative convergence and time step of the nine distinct three-rotor runs (the ASM row is 'any sampling'): drift = (C_P,n - C_P,n-1)/C_P,n-1 in %/rev at the last complete revolution n; asymptote = Aitken extrapolation of the last three revolution means; dt and steps per revolution from the first four revolutions**

| turbine | model | sampling | revs complete | window | drift [%/rev] | C_P asymptote (Aitken) | asymptote vs mean [%] | dt [s] | steps/rev |
|---|---|---|---|---|---|---|---|---|---|
| IEA 3.4 MW | ALM | ring | 1-20 | 19-20 | -0.070 | 0.5524 | -0.43 | 0.01220 | 426 |
| IEA 3.4 MW | ALM | point | 1-20 | 19-20 | -0.081 | 0.6175 | -0.38 | 0.01220 | 426 |
| IEA 3.4 MW | ASM | any | 1-20 | 19-20 | -0.075 | 0.5927 | -0.41 | 0.01220 | 426 |
| IEA 15 MW | ALM | ring | 1-20 | 19-20 | -0.071 | 0.5602 | -0.43 | 0.01870 | 427 |
| IEA 15 MW | ALM | point | 1-20 | 19-20 | -0.081 | 0.6182 | -0.42 | 0.01870 | 427 |
| IEA 15 MW | ASM | any | 1-20 | 19-20 | -0.077 | 0.6029 | -0.40 | 0.01870 | 427 |
| IEA 22 MW | ALM | ring | 1-20 | 19-20 | -0.028 | 0.4958 | -0.15 | 0.02100 | 417 |
| IEA 22 MW | ALM | point | 1-20 | 19-20 | -0.030 | 0.5326 | -0.12 | 0.02100 | 417 |
| IEA 22 MW | ASM | any | 1-20 | 19-20 | -0.031 | 0.5229 | -0.16 | 0.02100 | 417 |

*Source: `figures/iea/multigeom_convergence.csv`.*
<!-- END table:multigeom_convergence|Table C.25 -->

<!-- BEGIN table:multigeom_cases|Table C.26 -->
**Table C.26. Run directory and state of the nine distinct three-rotor runs (the ASM row lists the ring and the point directory, whose output is identical)**

| turbine | model | sampling | run directory | status | revolutions complete |
|---|---|---|---|---|---|
| IEA 3.4 MW | ALM | ring | 20rev-alm-ring | complete | 1-20 |
| IEA 3.4 MW | ALM | point | 20rev-alm-point | complete | 1-20 |
| IEA 3.4 MW | ASM | any | 20rev-asm-ring, 20rev-asm-point | complete | 1-20 |
| IEA 15 MW | ALM | ring | 20rev-alm-v14 | complete | 1-20 |
| IEA 15 MW | ALM | point | 20rev-alm-point-v14 | complete | 1-20 |
| IEA 15 MW | ASM | any | 20rev-asm-v14, 20rev-asm-point-v14 | complete | 1-20 |
| IEA 22 MW | ALM | ring | 20rev-alm-ring | complete | 1-20 |
| IEA 22 MW | ALM | point | 20rev-alm-point | complete | 1-20 |
| IEA 22 MW | ASM | any | 20rev-asm-ring, 20rev-asm-point | complete | 1-20 |

*Source: `figures/iea/multigeom_cases.csv`.*
<!-- END table:multigeom_cases|Table C.26 -->

**Spread of the references.**

<!-- BEGIN table:multigeom_spread|Table C.27 -->
**Table C.27. Spread of the numerical references of each rotor at the CFD operating point: lowest and highest value over all codes and provenances (the references table of App. C.9, 'used'), their spread 100 (highest - lowest)/lowest, and the width of the OLAF interval and of the BEM-class interval on their own; C_P/C_T is the ratio of the two coefficients of each reference**

| turbine | quantity | lowest reference | highest reference | spread [%] | OLAF interval width [%] | BEM-class interval width [%] | lowest is | highest is |
|---|---|---|---|---|---|---|---|---|
| IEA 3.4 MW | C_P | 0.4697 | 0.5159 | 9.83 | 1.74 | 4.48 | CCBlade BEM, on pi R^2 | OLAF (free vortex wake), reported |
| IEA 3.4 MW | C_T | 0.8036 | 0.8481 | 5.54 | 1.63 | 2.48 | CCBlade BEM, on pi R^2 | OLAF (free vortex wake), reported |
| IEA 3.4 MW | C_P/C_T | 0.5845 | 0.6083 | 4.07 | 0.33 | 1.96 | CCBlade BEM, published (its own area) | OLAF (free vortex wake), reported |
| IEA 15 MW | C_P | 0.4618 | 0.5312 | 15.03 | 4.92 | 6.32 | WISDEM (published), reported | OLAF (free vortex wake), reported |
| IEA 15 MW | C_T | 0.7718 | 0.9008 | 16.72 | 10.73 | 2.81 | WISDEM (published), from shaft loads | OLAF (free vortex wake), from shaft loads |
| IEA 15 MW | C_P/C_T | 0.5734 | 0.6409 | 11.78 | 11.78 | 3.42 | OLAF (free vortex wake), from shaft loads | OLAF (free vortex wake), reported |
| IEA 22 MW | C_P | 0.4521 | 0.4639 | 2.60 | 2.60 | 1.72 | OLAF, force-integrated, force-integrated | OLAF (free vortex wake), reported |
| IEA 22 MW | C_T | 0.6417 | 0.6629 | 3.31 | 2.01 | 1.54 | OpenFAST BEM, from rotor loads | OLAF (free vortex wake), reported |
| IEA 22 MW | C_P/C_T | 0.6956 | 0.7063 | 1.53 | 0.59 | 0.17 | OLAF, force-integrated, force-integrated | OpenFAST BEM, reported |

*Source: `figures/iea/multigeom_spread.csv`.*
<!-- END table:multigeom_spread|Table C.27 -->

*Reading.* The spread of the references in $C_P$ is <!-- BEGIN value:multigeom/iea34/spread/cp/spread_pct|.1f -->9.8<!-- END value:multigeom/iea34/spread/cp/spread_pct|.1f -->, <!-- BEGIN value:multigeom/iea15/spread/cp/spread_pct|.1f -->15.0<!-- END value:multigeom/iea15/spread/cp/spread_pct|.1f --> and <!-- BEGIN value:multigeom/iea22/spread/cp/spread_pct|.1f -->2.6<!-- END value:multigeom/iea22/spread/cp/spread_pct|.1f --> % on the 3.4, 15 and 22 MW rotors. The OLAF interval alone is <!-- BEGIN value:multigeom/iea34/spread/cp/olaf_width_pct|.1f -->1.7<!-- END value:multigeom/iea34/spread/cp/olaf_width_pct|.1f -->, <!-- BEGIN value:multigeom/iea15/spread/cp/olaf_width_pct|.1f -->4.9<!-- END value:multigeom/iea15/spread/cp/olaf_width_pct|.1f --> and <!-- BEGIN value:multigeom/iea22/spread/cp/olaf_width_pct|.1f -->2.6<!-- END value:multigeom/iea22/spread/cp/olaf_width_pct|.1f --> % wide.

**Closure of the references.**

<!-- BEGIN table:multigeom_closure|Table C.28 -->
**Table C.28. Closure of the references: for each code at the CFD operating point, the coefficient it reports, the one re-derived from its own rotor (OpenFAST) or shaft (ElastoDyn) loads over 0.5 rho pi R^2 V^n, and the one integrated from the OLAF blade-node forces (twist and pitch from the blade table, no precone or tilt); gaps in percent; the three values are the provenance set of the OLAF interval on every rotor; n/a = the inputs are not available**

| turbine | code | quantity | reported | from loads | force-integrated | loads vs reported [%] | force-integrated vs reported [%] | force-integrated vs loads [%] |
|---|---|---|---|---|---|---|---|---|
| IEA 3.4 MW | OLAF (free vortex wake) | C_P | 0.5159 | 0.5071 | 0.5071 | -1.71 | -1.70 | +0.01 |
| IEA 3.4 MW | OLAF (free vortex wake) | C_T | 0.8481 | 0.8363 | 0.8345 | -1.39 | -1.61 | -0.22 |
| IEA 3.4 MW | OpenFAST BEM | C_P | 0.4908 | 0.4824 | n/a | -1.70 | n/a | n/a |
| IEA 3.4 MW | OpenFAST BEM | C_T | 0.8235 | 0.8121 | n/a | -1.38 | n/a | n/a |
| IEA 15 MW | WISDEM (published) | C_P | 0.4618 | 0.4619 | n/a | +0.02 | n/a | n/a |
| IEA 15 MW | WISDEM (published) | C_T | 0.7718 | 0.7718 | n/a | -0.01 | n/a | n/a |
| IEA 15 MW | OLAF (free vortex wake) | C_P | 0.5312 | 0.5165 | 0.5063 | -2.77 | -4.69 | -1.97 |
| IEA 15 MW | OLAF (free vortex wake) | C_T | 0.8288 | 0.9008 | 0.8135 | +8.69 | -1.85 | -9.69 |
| IEA 22 MW | OLAF (free vortex wake) | C_P | 0.4639 | 0.4560 | 0.4521 | -1.69 | -2.54 | -0.86 |
| IEA 22 MW | OLAF (free vortex wake) | C_T | 0.6629 | 0.6529 | 0.6499 | -1.52 | -1.97 | -0.45 |
| IEA 22 MW | OpenFAST BEM | C_P | 0.4602 | 0.4524 | n/a | -1.69 | n/a | n/a |
| IEA 22 MW | OpenFAST BEM | C_T | 0.6516 | 0.6417 | n/a | -1.52 | n/a | n/a |

*Source: `figures/iea/multigeom_closure.csv`.*
<!-- END table:multigeom_closure|Table C.28 -->

*Reading.* The OLAF $C_P$ re-derived from the code's loads is <!-- BEGIN value:multigeom/iea34/closure/olaf/cp/loads_vs_reported_pct|+.2f -->-1.71<!-- END value:multigeom/iea34/closure/olaf/cp/loads_vs_reported_pct|+.2f -->, <!-- BEGIN value:multigeom/iea15/closure/olaf/cp/loads_vs_reported_pct|+.2f -->-2.77<!-- END value:multigeom/iea15/closure/olaf/cp/loads_vs_reported_pct|+.2f --> and <!-- BEGIN value:multigeom/iea22/closure/olaf/cp/loads_vs_reported_pct|+.2f -->-1.69<!-- END value:multigeom/iea22/closure/olaf/cp/loads_vs_reported_pct|+.2f --> % from the reported value on the 3.4, 15 and 22 MW rotors. The $C_P$ integrated from the OLAF blade-node forces is <!-- BEGIN value:multigeom/iea34/closure/olaf/cp/force_integrated_vs_reported_pct|+.2f -->-1.70<!-- END value:multigeom/iea34/closure/olaf/cp/force_integrated_vs_reported_pct|+.2f -->, <!-- BEGIN value:multigeom/iea15/closure/olaf/cp/force_integrated_vs_reported_pct|+.2f -->-4.69<!-- END value:multigeom/iea15/closure/olaf/cp/force_integrated_vs_reported_pct|+.2f --> and <!-- BEGIN value:multigeom/iea22/closure/olaf/cp/force_integrated_vs_reported_pct|+.2f -->-2.54<!-- END value:multigeom/iea22/closure/olaf/cp/force_integrated_vs_reported_pct|+.2f --> % from the reported value.

**The ASM ignores the sampling setting.** The `turbine.csv` of the ring and of the point ASM case are byte-identical for each of the three rotors (`cmp` of the 15 MW `20rev-asm-v14` and `20rev-asm-point-v14`, and of `20rev-asm-{ring,point}` of the 22 and 3.4 MW rotors). In the source, `velocitySampleRadius` is read only by `actuatorLineElement.C`; `actuatorSurfaceElement::calculateInflowVelocity` (`turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorSurfaceElement.C`) interpolates the velocity at the midpoint of each of the chord strips and averages, and no code under `bladeSurface/` refers to the setting. The rendered ASM ring cases still carry the `velocitySampleRadius 3.3` and `nVelocitySamples 16` lines, which the ASM does not use. The ring and point ASM cases are therefore one run each in the physics, run twice; this is why Table 3.13 lists no ASM point-over-ring contrast and Tables C.25 and C.26 give one row for the ASM of each rotor.

**Near-tip correction (reading item 5 of §3.7).** The IEA-15 ring pair of §3.4 (without $F_{Cl}$) and the ring pair here differ in the nearTipCorrection block, the polar include paths and the library build: $C_P$ changes by <!-- BEGIN value:multigeom/iea15/cases/alm_ring/cp_vs_t19_pct|+.2f -->-0.20<!-- END value:multigeom/iea15/cases/alm_ring/cp_vs_t19_pct|+.2f --> % (ALM) and <!-- BEGIN value:multigeom/iea15/cases/asm_ring/cp_vs_t19_pct|+.2f -->-0.21<!-- END value:multigeom/iea15/cases/asm_ring/cp_vs_t19_pct|+.2f --> % (ASM), $C_T$ by <!-- BEGIN value:multigeom/iea15/cases/alm_ring/ct_vs_t19_pct|+.2f -->-0.21<!-- END value:multigeom/iea15/cases/alm_ring/ct_vs_t19_pct|+.2f --> % and <!-- BEGIN value:multigeom/iea15/cases/asm_ring/ct_vs_t19_pct|+.2f -->-0.22<!-- END value:multigeom/iea15/cases/asm_ring/ct_vs_t19_pct|+.2f --> %. This is consistent with a correction that acts on the outer 3.6 % of the radius (6 of 147 elements). Its effect on the tip band of $c_t$, where §3.5 found the ALM at 1.27 of OLAF, is not measured because the production-definition cases wrote no element output.

**Iterative convergence (reading item 6 of §3.7).** The drift of $C_P$ at revolution 20 is <!-- BEGIN value:multigeom/iea34/cases/alm_ring/drift_pct_per_rev|+.3f -->-0.070<!-- END value:multigeom/iea34/cases/alm_ring/drift_pct_per_rev|+.3f --> (3.4 MW ALM ring), <!-- BEGIN value:multigeom/iea15/cases/alm_ring/drift_pct_per_rev|+.3f -->-0.071<!-- END value:multigeom/iea15/cases/alm_ring/drift_pct_per_rev|+.3f --> (15 MW) and <!-- BEGIN value:multigeom/iea22/cases/alm_ring/drift_pct_per_rev|+.3f -->-0.028<!-- END value:multigeom/iea22/cases/alm_ring/drift_pct_per_rev|+.3f --> %/rev (22 MW), and the Aitken asymptote lies <!-- BEGIN value:multigeom/iea34/cases/alm_ring/asymptote_gap_pct|+.2f -->-0.43<!-- END value:multigeom/iea34/cases/alm_ring/asymptote_gap_pct|+.2f -->, <!-- BEGIN value:multigeom/iea15/cases/alm_ring/asymptote_gap_pct|+.2f -->-0.43<!-- END value:multigeom/iea15/cases/alm_ring/asymptote_gap_pct|+.2f --> and <!-- BEGIN value:multigeom/iea22/cases/alm_ring/asymptote_gap_pct|+.2f -->-0.15<!-- END value:multigeom/iea22/cases/alm_ring/asymptote_gap_pct|+.2f --> % from the window mean (Table C.25), against offsets of 5 % or more. Mesh and time-step dependence of these cases was not studied; the only evidence is the IEA-15 screening of §3.3 (a few tenths of a percent for the time step, steps of 0.3–2.6 % for the mesh).

**Earlier IEA-22 run.** The run of C.8 (`iea22mw/runs/iea22mw-l2-ds` of the tip-pitch worktree, 2 November) was rendered before the generator change that makes the rotor turn the physical way: its `fvOptions` have `axis (0 -1 0)` and `coneAngle 4` where the three-rotor cases have `axis (0 1 0)` and `coneAngle -4`, different tower and blade-element coordinate signs, and no near-tip block; `blockMeshDict`, `snappyHexMeshDict`, `topoSetDict`, `decomposeParDict`, `fvSchemes` and `fvSolution` are byte-identical, which is why its mesh was reused (README of `iea22mw/runs-v14`). The comparison of its $C_P$ with that of the ring ALM (§3.7) is therefore not an isolated near-tip effect.

**Run history** (Slurm, from the job records; none of it changes a result). The OLAF reference of the 3.4 MW rotor ran as job 11758956. 15 MW ALM with ring sampling (11758817) was cancelled on slow nodes and rerun as 11758945; the 15 MW ALM with point sampling (11758946) and the 22 MW ALM with ring sampling (11758948) failed at start and were resubmitted (11759260, 11759259); the 22 MW ASM with ring sampling (11758950) failed in `MPI_Init` and was resubmitted (11758966); the 22 MW ASM with point sampling (11758951) and the 3.4 MW ALM with ring sampling (11758952) were cancelled on slow nodes and resubmitted (11758968, 11758967), with the logs of the cancelled runs kept in the case directories; the 3.4 MW ALM with point sampling (11758953) aborted at step 4909 of 8510 (about 11 revolutions) on a network fault of one node (a UCX completion error in `MPI_Waitall`, not the solver) and, because the job script has no restart, was resubmitted from scratch (11760212, complete at 20 revolutions; the log of the first attempt is kept in the case directory). Only complete 20-revolution histories from a fresh start enter the tables.
