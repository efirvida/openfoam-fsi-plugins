# Appendix B. Phase VI: provenance, data, long tables and model-version history

Appendix of Section 2 (`02-phasevi-validation.md`). Everything that the body of Section 2 moved out to keep the argument short is
here: provenance and reproduction (B.1), data read and lost (B.2), set-up sources and operating conditions (B.3), the long load
tables and the tangential force (B.4), the chordwise material (B.5), root flap and probe angle (B.6), the model-version
history with the v1.2 ablations (B.7), and the experimental uncertainty, the per-revolution histories and $c_n$ against the angle of attack (B.8). Scope: ALM and no-mesh ASM, production definition (v1.4), 20-revolution matrix. The
mesh-backed actuator surface (ASM-mesh) was discarded on 2026-11-24 and is neither run nor reported.

## B.1 Provenance and reproduction

Every generated table and figure of Section 2 and of this appendix is written by
`turbinesFoam/validation/phaseVI/scripts/reportPhaseVI.py` from retained run outputs, the `postProcessing` histories of the production runs and the raw 30-s records of the experiment archive, never from the field data (processor directories) of a run. Table blocks
delimited by `BEGIN table:NAME` and `END table:NAME` HTML comments, and value blocks `BEGIN value:PATH|FMT` (one scalar of `figures/phasevi/summary.json`), are refreshed in place by `--update-section`, which is given once
per file (the body and this appendix, and their Spanish versions); `figures/phasevi/NAME.csv` holds the unrounded values and `figures/phasevi/manifest.md` lists every
dataset read, any dataset that was missing, the files written by the run and the title of every figure. Tests (synthetic fixtures):

```sh
python3 -m pytest turbinesFoam/tests/reportPhaseVI -q
```

Regeneration (from the repository root of the report worktree; `<main checkout>` is the checkout that holds the untracked run
outputs):

```sh
python3 turbinesFoam/validation/phaseVI/scripts/reportPhaseVI.py \
    --data-root <main checkout>/turbinesFoam/validation/phaseVI/runs \
    --out docs/validation-report/figures/phasevi \
    --update-section docs/validation-report/02-phasevi-validation.md \
    --update-section docs/validation-report/appendix-b-phasevi.md \
    --archive-root <main checkout>/turbinesFoam/articles/uae6 \
    --openfast-env <OpenFAST prefix with bin/aerodyn_driver> \
    --strict
```

`--archive-root` is the UAE6 archive (`parquet/` and `manifest.csv`; default `<main checkout>/turbinesFoam/articles/uae6`, derived from `--data-root`); without it the experimental-uncertainty tables are not written and the archive is reported missing. `--openfast-env` gives the BEM blockage estimate; without it the $U^3$ / $U^2$ bound is used and the table says so. `--tools-dir` (default `turbinesFoam/validation/tools`) holds `rev_history.py` and `window_response.py`, read only.

A second run gives the same bytes. Source of every generated table and figure (paths relative to the data root `runs/`, the
tracked `analysis/` directory or the experiment archive):

<!-- BEGIN table:table_provenance -->
| table or figure | file | source |
|---|---|---|
| table_ablation_v12 | figures/phasevi/table_ablation_v12.csv | runs/ab-results-20261022/summary.txt |
| table_alpha | figures/phasevi/table_alpha.csv | runs/analysis-extension-m20-r20/chordwise-*/{station_metrics,chordwise_comparison}.csv |
| table_alpha_bins | figures/phasevi/table_alpha_bins.csv | runs/<production run, from run_dir of runs/analysis-extension-m20-r20/phasevi-*/metrics.json>/postProcessing/actuatorLineElements/*/turbine.blade1.element*.csv (alpha_deg) of the ALM production runs; c_n errors: runs/analysis-extension-m20-r20/phasevi-*/spanwise_comparison.csv |
| table_alpha_cn_long | figures/phasevi/table_alpha_cn_long.csv | runs/<production run, from run_dir of runs/analysis-extension-m20-r20/phasevi-*/metrics.json>/postProcessing/actuatorLineElements/*/turbine.blade1.element*.csv (alpha_deg) of the ALM production runs; c_n errors: runs/analysis-extension-m20-r20/phasevi-*/spanwise_comparison.csv |
| table_alpha_threshold | figures/phasevi/table_alpha_threshold.csv | runs/<production run, from run_dir of runs/analysis-extension-m20-r20/phasevi-*/metrics.json>/postProcessing/actuatorLineElements/*/turbine.blade1.element*.csv (alpha_deg) of the ALM production runs; c_n errors: runs/analysis-extension-m20-r20/phasevi-*/spanwise_comparison.csv |
| table_asm_deposition | figures/phasevi/table_asm_deposition.csv | analysis/asm-v14-cpshape/ |
| table_asm_equivalence | figures/phasevi/table_asm_equivalence.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_asm_vs_alm | figures/phasevi/table_asm_vs_alm.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_bem_context | figures/phasevi/table_bem_context.csv | analysis/aerodyn-verification/s_curve.csv; runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_bem_context_full | figures/phasevi/table_bem_context_full.csv | analysis/aerodyn-verification/s_curve.csv; runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_bem_decomposition | figures/phasevi/table_bem_decomposition.csv | analysis/aerodyn-verification/s_curve.csv; version sources (table_versions_long); runs/analysis-extension-m20-r20 |
| table_chordwise_asm_vs_alm | figures/phasevi/table_chordwise_asm_vs_alm.csv | runs/analysis-extension-m20-r20-asm/chordwise-*/station_metrics.csv |
| table_chordwise_cases | figures/phasevi/table_chordwise_cases.csv | runs/analysis-extension-m20-r20/chordwise-*/{station_metrics,chordwise_comparison}.csv |
| table_chordwise_pooled | figures/phasevi/table_chordwise_pooled.csv | runs/analysis-extension-m20-r20/chordwise-*/{station_metrics,chordwise_comparison}.csv |
| table_chordwise_stations | figures/phasevi/table_chordwise_stations.csv | runs/analysis-extension-m20-r20/chordwise-*/{station_metrics,chordwise_comparison}.csv |
| table_error_stats | figures/phasevi/table_error_stats.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_error_stats_full | figures/phasevi/table_error_stats_full.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_experiment_conditions | figures/phasevi/table_experiment_conditions.csv | experiment archive sequence_{S,H}_performance.csv |
| table_experiment_limits | figures/phasevi/table_experiment_limits.csv | test report [Hand2001] statements (fixed text); magnitudes: the table_uncertainty sources (summary.json uncertainty/...) |
| table_probe | figures/phasevi/table_probe.csv | runs/analysis-extension-m20-r20/probe-H*.md |
| table_projection_width | figures/phasevi/table_projection_width.csv | analysis/p14/*/turbine_comparison.csv |
| table_rev_history | figures/phasevi/table_rev_history.csv | runs/<production run, from run_dir of runs/analysis-extension-m20-r20/phasevi-*/metrics.json>/postProcessing/turbines/*/turbine.csv of the ALM and ASM production runs (validation/tools rev_history.py, window_response.py) |
| table_root_flap | figures/phasevi/table_root_flap.csv | runs/analysis-extension-m20-r20/root-H*/root_moment_comparison.csv |
| table_sequence_spread | figures/phasevi/table_sequence_spread.csv | experiment archive sequence_{S,H}_performance.csv |
| table_setup | figures/phasevi/table_setup.csv | production case (S, 7 m/s) system/ and 0/ files, run.json, mesh-coarse/log.checkMesh |
| table_setup_sources | figures/phasevi/table_setup_sources.csv | production case (S, 7 m/s) system/ and 0/ files, run.json, mesh-coarse/log.checkMesh |
| table_spanwise_cn | figures/phasevi/table_spanwise_cn.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_spanwise_ct | figures/phasevi/table_spanwise_ct.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_spanwise_long | figures/phasevi/table_spanwise_long.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_stall_full | figures/phasevi/table_stall_full.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_stations | figures/phasevi/table_stations.csv | production case (S, 7 m/s) system/ and 0/ files, run.json, mesh-coarse/log.checkMesh |
| table_totals | figures/phasevi/table_totals.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_totals_full | figures/phasevi/table_totals_full.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_turbine_level | figures/phasevi/table_turbine_level.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_turbine_level_full | figures/phasevi/table_turbine_level_full.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_uncertainty | figures/phasevi/table_uncertainty.csv | UAE6 raw 30-s records: archive-root parquet/*.parquet listed by archive-root manifest.csv (quantifyUncertainty.py terms); window term from runs/<production run, from run_dir of runs/analysis-extension-m20-r20/phasevi-*/metrics.json>/postProcessing/turbines; blockage: AeroDyn BEM (--openfast-env) or the U^3 / U^2 bound; S - H: experiment archive tables |
| table_uncertainty_cn | figures/phasevi/table_uncertainty_cn.csv | UAE6 raw 30-s records: archive-root parquet/*.parquet listed by archive-root manifest.csv (quantifyUncertainty.py terms); window term from runs/<production run, from run_dir of runs/analysis-extension-m20-r20/phasevi-*/metrics.json>/postProcessing/turbines; blockage: AeroDyn BEM (--openfast-env) or the U^3 / U^2 bound; S - H: experiment archive tables |
| table_uncertainty_full | figures/phasevi/table_uncertainty_full.csv | UAE6 raw 30-s records: archive-root parquet/*.parquet listed by archive-root manifest.csv (quantifyUncertainty.py terms); window term from runs/<production run, from run_dir of runs/analysis-extension-m20-r20/phasevi-*/metrics.json>/postProcessing/turbines; blockage: AeroDyn BEM (--openfast-env) or the U^3 / U^2 bound; S - H: experiment archive tables |
| table_uncertainty_proxy | figures/phasevi/table_uncertainty_proxy.csv | UAE6 raw 30-s records: archive-root parquet/*.parquet listed by archive-root manifest.csv (quantifyUncertainty.py terms); window term from runs/<production run, from run_dir of runs/analysis-extension-m20-r20/phasevi-*/metrics.json>/postProcessing/turbines; blockage: AeroDyn BEM (--openfast-env) or the U^3 / U^2 bound; S - H: experiment archive tables |
| table_validity | figures/phasevi/table_validity.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| table_versions_P | figures/phasevi/table_versions_P.csv | version sources: runs/ab-results-20261022, runs/t16t17-20261111, runs/v13-matrix-compare, runs/analysis-extension, runs/analysis-extension-m20-r20 |
| table_versions_T | figures/phasevi/table_versions_T.csv | version sources: runs/ab-results-20261022, runs/t16t17-20261111, runs/v13-matrix-compare, runs/analysis-extension, runs/analysis-extension-m20-r20 |
| table_versions_cn0.30 | figures/phasevi/table_versions_cn0.30.csv | version sources: runs/ab-results-20261022, runs/t16t17-20261111, runs/v13-matrix-compare, runs/analysis-extension, runs/analysis-extension-m20-r20 |
| table_versions_cn0.95 | figures/phasevi/table_versions_cn0.95.csv | version sources: runs/ab-results-20261022, runs/t16t17-20261111, runs/v13-matrix-compare, runs/analysis-extension, runs/analysis-extension-m20-r20 |
| table_versions_long | figures/phasevi/table_versions_long.csv | version sources: runs/ab-results-20261022, runs/t16t17-20261111, runs/v13-matrix-compare, runs/analysis-extension, runs/analysis-extension-m20-r20 |
| table_versions_split | figures/phasevi/table_versions_split.csv | table_versions_long (version sources: runs/ab-results-20261022, runs/t16t17-20261111, runs/v13-matrix-compare, runs/analysis-extension, runs/analysis-extension-m20-r20) |
| table_versions_summary | figures/phasevi/table_versions_summary.csv | version sources: runs/ab-results-20261022, runs/t16t17-20261111, runs/v13-matrix-compare, runs/analysis-extension, runs/analysis-extension-m20-r20 |
| table_versions_windows | figures/phasevi/table_versions_windows.csv | version sources: runs/ab-results-20261022, runs/t16t17-20261111, runs/v13-matrix-compare, runs/analysis-extension, runs/analysis-extension-m20-r20 |
| table_window_sensitivity | figures/phasevi/table_window_sensitivity.csv | runs/<production run, from run_dir of runs/analysis-extension-m20-r20/phasevi-*/metrics.json>/postProcessing/turbines/*/turbine.csv of the ALM and ASM production runs (validation/tools rev_history.py, window_response.py) |
| table_window_summary | figures/phasevi/table_window_summary.csv | runs/<production run, from run_dir of runs/analysis-extension-m20-r20/phasevi-*/metrics.json>/postProcessing/turbines/*/turbine.csv of the ALM and ASM production runs (validation/tools rev_history.py, window_response.py) |
| table_windows | figures/phasevi/table_windows.csv | runs/analysis-extension (rev 4..12) and runs/analysis-extension-m20-r20 (rev 12..20) |
| fig_ablation_v12 | figures/phasevi/fig_ablation_v12.png | runs/ab-results-20261022/summary.txt |
| fig_alpha_cn_error | figures/phasevi/fig_alpha_cn_error.png | runs/<production run, from run_dir of runs/analysis-extension-m20-r20/phasevi-*/metrics.json>/postProcessing/actuatorLineElements/*/turbine.blade1.element*.csv (alpha_deg) of the ALM production runs; c_n errors: runs/analysis-extension-m20-r20/phasevi-*/spanwise_comparison.csv |
| fig_asm_deposition_H7 | figures/phasevi/fig_asm_deposition_H7.png | analysis/asm-v14-cpshape/H7-cpshape-cp/chordwise_comparison.csv |
| fig_bem_decomposition | figures/phasevi/fig_bem_decomposition.png | analysis/aerodyn-verification/s_curve.csv; version sources (table_versions_long); runs/analysis-extension-m20-r20 |
| fig_chordwise_H7 | figures/phasevi/fig_chordwise_H7.png | runs/analysis-extension-m20-r20/chordwise-*/{station_metrics,chordwise_comparison}.csv |
| fig_chordwise_S10 | figures/phasevi/fig_chordwise_S10.png | runs/analysis-extension-m20-r20/chordwise-*/{station_metrics,chordwise_comparison}.csv |
| fig_chordwise_S5 | figures/phasevi/fig_chordwise_S5.png | runs/analysis-extension-m20-r20/chordwise-*/{station_metrics,chordwise_comparison}.csv |
| fig_chordwise_S7 | figures/phasevi/fig_chordwise_S7.png | runs/analysis-extension-m20-r20/chordwise-*/{station_metrics,chordwise_comparison}.csv |
| fig_chordwise_S9 | figures/phasevi/fig_chordwise_S9.png | runs/analysis-extension-m20-r20/chordwise-*/{station_metrics,chordwise_comparison}.csv |
| fig_chordwise_rms | figures/phasevi/fig_chordwise_rms.png | runs/analysis-extension-m20-r20/chordwise-*/{station_metrics,chordwise_comparison}.csv |
| fig_performance_vs_speed | figures/phasevi/fig_performance_vs_speed.png | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| fig_probe_angle | figures/phasevi/fig_probe_angle.png | runs/analysis-extension-m20-r20/probe-H*.md |
| fig_projection_width | figures/phasevi/fig_projection_width.png | analysis/p14/*/turbine_comparison.csv |
| fig_rev_history | figures/phasevi/fig_rev_history.png | runs/<production run, from run_dir of runs/analysis-extension-m20-r20/phasevi-*/metrics.json>/postProcessing/turbines/*/turbine.csv of the ALM and ASM production runs (validation/tools rev_history.py, window_response.py) |
| fig_root_flap | figures/phasevi/fig_root_flap.png | runs/analysis-extension-m20-r20/root-H*/root_moment_comparison.csv |
| fig_spanwise_cn_H | figures/phasevi/fig_spanwise_cn_H.png | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| fig_spanwise_cn_S | figures/phasevi/fig_spanwise_cn_S.png | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| fig_spanwise_cn_S_stall | figures/phasevi/fig_spanwise_cn_S_stall.png | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| fig_spanwise_cn_error_heatmap | figures/phasevi/fig_spanwise_cn_error_heatmap.png | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| fig_spanwise_ct_H | figures/phasevi/fig_spanwise_ct_H.png | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| fig_spanwise_ct_S | figures/phasevi/fig_spanwise_ct_S.png | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
| fig_version_evolution | figures/phasevi/fig_version_evolution.png | version sources: runs/ab-results-20261022, runs/t16t17-20261111, runs/v13-matrix-compare, runs/analysis-extension, runs/analysis-extension-m20-r20 |
| fig_version_stall | figures/phasevi/fig_version_stall.png | version sources: runs/ab-results-20261022, runs/t16t17-20261111, runs/v13-matrix-compare, runs/analysis-extension, runs/analysis-extension-m20-r20 |
<!-- END table:table_provenance -->

*Table B.1. Generated tables and figures with their files and sources.*

Project records behind statements of Section 2 (repository paths):

| statement | record |
|---|---|
| ±10 % criterion, its justification, the wider bands for thrust and the root station (12 October 2026) | `odd/tasks/validation-model-definition.md`, section "Pre-registered bands" |
| tunnel blockage below 2 % in velocity; uncertainty tool (repeatability, window, blockage) | `odd/tasks/validation-evidence-register.md`; `turbinesFoam/validation/phaseVI/scripts/quantifyUncertainty.py` |
| definition of record of the production configuration (adopted 2026-11-11) | `odd/tasks/validation-model-definition-v1-4-record.md` |
| v1.3 definition (pitch reference, D&S tip, total-drag polar) | `odd/tasks/validation-model-definition-v1-3-record.md`; earlier definitions v1.0, v1.1: `odd/tasks/validation-model-definition.md` |
| 20-revolution matrix, physics check of ALM against ASM, start-up failures | `odd/tasks/phasevi-20rev-matrix.md` (log entries L4, L6, L9, L11) |
| projection-width study | `odd/tasks/p1-4-asm-epsilon-sensitivity.md` |
| ASM chordwise deposition | `odd/tasks/asm-chordwise-pressure.md` (log entries L10, L15, L17) |
| BEM input set and OpenFAST version of record | `turbinesFoam/validation/phaseVI/analysis/aerodyn-verification/README.md` (OpenFAST v5.0.0, installation verified against the r-test suite) |
| experiment channels, extraction, archive | `turbinesFoam/validation/phaseVI/data/experiment/PROVENANCE.md`, `.../uae6-archive/CATALOG.md`; report cross-check `turbinesFoam/validation/phaseVI/campaign-results/NREL-TP-500-29955-crosscheck.md` |
| root-flap gauge radius (0.5083 m, assumed: the blade-root attachment; not documented in the experiment tables) | `runs/analysis-extension-m20-r20/root-H*/root_moment_comparison.csv` |

**Acceptance criterion and selection history** (§2.1 states the criterion itself). The ±10 % criterion was fixed in the project's validation protocol on 12 October 2026, before the runs of the model definitions compared in B.7, although results of an earlier platform on the same rotor had already been seen; the protocol justified it from published prediction spread and the accuracy expected of an attached-flow model, not from the measurement. The same protocol allowed 15 % for thrust and for the root station and set no criterion for the outermost station or for 13–25 m/s; the report applies ±10 % uniformly, which is the stricter choice. The attached-flow set has <!-- BEGIN value:counts/independent_attached|d -->12<!-- END value:counts/independent_attached|d --> independent comparisons, not 18 (power, thrust and torque): torque is derived from power and is not counted (§2.1).

All 32 production runs share one library snapshot (`runs/lib-m20-c542af8`), one mesh and the same inputs apart from wind speed,
TSR and sequence; two independent checks (`compareMatrixPhysics.py` and an independent verifier) found zero physics differences
between the ALM and ASM cases of each cell. The comparison script of the body is `comparePhaseVI.py`; its definitions are in §2.2.4
and each case's `metrics.json` records them.

## B.2 Datasets read, data lost and run labels

| dataset | role |
|---|---|
| `runs/analysis-extension-m20-r20/` (`phasevi-*`, `chordwise-*`, `root-H*`, `probe-H*.md`, `summary.txt`) | production ALM matrix (revolutions 12–20) |
| `runs/analysis-extension-m20-r20-asm/` (same structure) | production ASM matrix |
| `runs/analysis-extension/` | earlier window (revolutions 4–12) and v1.3 stalled arms |
| `runs/ab-results-20261022/` | v1.2 runs and ablations |
| `runs/t16t17-20261111/`, `runs/v13-matrix-compare/` | v1.3 and v1.4 (revolutions 4–12) paired runs |
| `runs/alm-U7-coarse-seqS-…-m20-r20/` (`system/`, `0/`, `constant/`, `run.json`), `runs/mesh-coarse/` | set-up values (Table 2.6, Table B.4) |
| `analysis/aerodyn-verification/s_curve.csv` | AeroDyn BEM S curve |
| `analysis/asm-v14-cpshape/` | ASM chordwise deposition |
| `analysis/p14/` | early projection-width study |
| `data/experiment/uae6-archive/sequence_{S,H}_performance.csv` | measured operating conditions |
| `articles/uae6/parquet/*.parquet` with `articles/uae6/manifest.csv` (untracked archive of the main checkout) | raw 30-s records: repeatability (B.8.1) |
| `runs/<production run>/postProcessing/{turbines,actuatorLineElements}` (run named by `run_dir` in each `metrics.json`) | per-revolution histories and element angle of attack (B.8.2, B.8.3) |

*Table B.2. Datasets read.*

**Lost or not used.** The disk cleanup of 2026-11-17 removed the processor and time directories of superseded runs; the production runs kept their `postProcessing` histories, which are read here, while the histories of the superseded runs
(earlier windows and model versions) are not available, so their per-revolution curves are not plotted. The pitch sequences (I/T/U/J), the factorial `runs/tip-pitch-2x2-20261023`
(pitch × polar, documented in the v1.3 record) and the v1.1 definition runs are not re-tabulated; the numerical ladder (D/32,
D/48, time-step) outputs are not among the retained data used here. ASM-mesh outputs
exist in the data root and are deliberately not read. Three of the 32 production runs (ALM H7, ASM S9, ASM S20) failed at start-up
on 2026-11-17 because of a race on the shared mesh directory and were resubmitted unchanged; all completed.

| label in the body | name in the data |
|---|---|
| production matrix, ALM / ASM | `analysis-extension-m20-r20`, `analysis-extension-m20-r20-asm`; run directories `alm-U<speed>-coarse-seq<S\|H>-var-tip-pitch-dag-sorensen-total-neartip-m20-r20` (and `asm-…`) |
| earlier window, revolutions 4–12 | `analysis-extension` |
| v1.2 runs and ablations | `ab-results-20261022` (`S-U5-v12`, `S-U6-v12-w16-24`, …; ablation labels `ch-ra`, `du-selig-ra`, `dag-sorensen-tip`, `shen-tip`, `ring-sampling`) |
| v1.3, v1.4 paired runs | `t16t17-20261111` (`S-U5-v13`, `S-U5-neartip`, …), `v13-matrix-compare` |
| projection-width study | `analysis/p14` (`alm-hubfix`, `asm-mf0p5`, `asm-mf1`, `asm-mf2`, `asm-mf4`) |
| ASM deposition runs | `analysis/asm-v14-cpshape` (`H7-uniform`, `H7-cpshape`, `H7-cpshape-nc10`) |

*Table B.3. Label ↔ run-name map (Phase VI).*

## B.3 Set-up sources and operating conditions

<!-- BEGIN table:table_setup_sources -->
| item | value | source |
|---|---|---|
| background mesh cells (coarse, D/32) | 6,674,304 | mesh-coarse/log.checkMesh |
| mesh type and quality | hexahedral blockMesh; max aspect ratio 9.26; max non-orthogonality 0 | mesh-coarse/log.checkMesh |
| domain extent [D] | x -5.0..15.0, y -4.0..4.0, z about the hub -2.5..2.5 | system/blockMeshDict, system/fvOptions (origin) |
| time step deltaT [s] | 0.001 | system/controlDict |
| adjustTimeStep | off | system/controlDict |
| rotor speed [rpm] | 71.87 | tipSpeedRatio * U / R |
| steps per revolution | 835 | period / deltaT |
| blade-tip travel per step [m] | 0.0378 | Omega R deltaT |
| end time [s] / revolutions | 16.697 / 20.00 | controlDict endTime / period |
| averaging window [revolutions] | 12..20 (8 revolutions) | metrics.json of the comparison outputs |
| turbulence model | kOmegaSST (RAS) | constant/turbulenceProperties |
| boundary conditions U, k, omega, nut | inlet fixedValue; outlet inletOutlet; bottom, top, sideMinus, sidePlus symmetryPlane | 0/U, 0/k, 0/omega, 0/nut |
| boundary conditions p | inlet zeroGradient; outlet fixedValue; bottom, top, sideMinus, sidePlus symmetryPlane | 0/p |
| tunnel walls and ground | not represented: all lateral boundaries are symmetryPlane | 0/U |
| inlet k [m2/s2] / omega [1/s] | 0.0018375 / 0.11115868 | 0/k, 0/omega |
| inlet turbulence intensity [%] (derived) | 0.50 | I = sqrt(2k/3) / U |
| inlet turbulence length scale [m] (derived) | 0.70 | L = sqrt(k) / (C_mu^(1/4) omega), C_mu = 0.09 |
| time scheme | backward | system/fvSchemes |
| convection U | bounded Gauss linearUpwind grad(U) | system/fvSchemes |
| convection k, omega | bounded Gauss upwind | system/fvSchemes |
| pressure solver | GAMG, tolerance 1e-7, relTol 0.05 (final pass 1e-8, relTol 0) | system/fvSolution |
| U, k, omega solver | smoothSolver symGaussSeidel, tolerance 1e-7, relTol 0.05 | system/fvSolution |
| PIMPLE loop | nOuterCorrectors 1, nCorrectors 2, nNonOrthogonalCorrectors 0, momentumPredictor yes | system/fvSolution |
| equation relaxation | U 0.9, k 0.7, omega 0.7 | system/fvSolution |
| domain | long | run.json |
| mesh | coarse | run.json |
| solver | urans | run.json |
| MPI ranks | 84 | run.json |
| blade_dz [m] | 0.05 | run.json |
| pitch reference | tip | run.json |
| nacelle | off | run.json |
| OpenFOAM | v2506 | run.json |
| model | alm | run.json |
| tower model | none | system/fvOptions |
| elements per blade | 84 | system/fvOptions |
| hub radius [m] | 0.5083 | system/fvOptions |
| tip-speed ratio (S 7 m/s) | 5.407 | system/fvOptions |
| dynamic stall | off | system/fvOptions |
| rotational augmentation | off | system/fvOptions |
| tip correction | DagSorensen (on) | system/fvOptions |
| near-tip correction | TrigauxVirtualCamber (on) | system/fvOptions |
| Glauert tip / root factor | tip off, root on | system/fvOptions |
| polar Reynolds-number rescaling | drag rescaled from the declared Re 1e6; lift Re exponent 0 (lift not rescaled) | system/fvOptions (profileData::updateRe) |
| projection width eps | 2 cbrt(V) meshFactor with meshFactor 1 (eps = 2 h) | system/fvOptions (GaussianCoeffs), calcProjectionEpsilon |
<!-- END table:table_setup_sources -->

*Table B.4. Numerical set-up of the production case with the source of every value (the body's Table 2.6 is its 12-row selection without the source column).*

<!-- BEGIN table:table_experiment_conditions -->
| seq | U [m/s] | rotor speed [rpm] | TSR | rho [kg/m3] | ROTPOW [kW] | LSSTQCOR [N m] | EAEROTH [N] |
|---|---|---|---|---|---|---|---|
| S | 5 | 71.69 | 7.55 | 1.25 | 2.2 | 293.1 | 681.8 |
| S | 6 | 71.77 | 6.299 | 1.2514 | 3.985 | 530.2 | 909.4 |
| S | 7 | 71.87 | 5.407 | 1.2525 | 6.03 | 801.3 | 1149.5 |
| S | 8 | 72.0 | 4.74 | 1.2504 | 8.322 | 1103.7 | 1352.4 |
| S | 9 | 72.1 | 4.219 | 1.2526 | 10.378 | 1374.6 | 1507.2 |
| S | 10 | 72.1 | 3.797 | 1.2529 | 10.125 | 1341.1 | 1662.9 |
| S | 13 | 72.09 | 2.921 | 1.2355 | 9.88 | 1308.6 | 2015.7 |
| S | 15 | 72.06 | 2.53 | 1.2333 | 8.845 | 1172.0 | 2277.6 |
| S | 20 | 72.01 | 1.896 | 1.2318 | 8.367 | 1109.6 | 2989.3 |
| S | 25 | 72.16 | 1.52 | 1.2318 | 11.258 | 1489.7 | 3882.7 |
| H | 5 | 71.67 | 7.549 | 1.2315 | 2.229 | 296.9 | 661.3 |
| H | 6 | 71.77 | 6.299 | 1.2336 | 4.033 | 536.6 | 898.5 |
| H | 7 | 71.88 | 5.408 | 1.2337 | 5.946 | 789.9 | 1132.1 |
| H | 8 | 72.0 | 4.739 | 1.2361 | 7.929 | 1051.6 | 1318.9 |
| H | 9 | 72.12 | 4.22 | 1.2365 | 10.142 | 1343.0 | 1504.6 |
| H | 10 | 72.11 | 3.797 | 1.2372 | 9.753 | 1291.6 | 1631.8 |
<!-- END table:table_experiment_conditions -->

*Table B.5. Operating conditions and measured turbine loads of the simulated points (TSR = rpm·2πR/(60 U); density from the barometric
pressure and temperature of each record, ideal gas). Power in kW, shaft torque in N m, thrust in N.*

## B.4 Integrated loads and spanwise loads: long tables

### B.4.1 Integrated loads

<!-- BEGIN table:table_turbine_level_full -->
| seq | U [m/s] | regime | P exp | P ALM | P ASM | dP ALM [%] | dP ASM [%] | Q exp | Q ALM | Q ASM | dQ ALM [%] | dQ ASM [%] | T exp | T ALM | T ASM | dT ALM [%] | dT ASM [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S | 5 | attached | 2.200 | 2.096 | 2.092 | -4.8 | -4.9 | 293 | 279 | 279 | -4.7 | -4.9 | 682 | 624 | 624 | -8.4 | -8.4 |
| S | 6 | attached | 3.985 | 3.923 | 3.919 | -1.5 | -1.7 | 530 | 522 | 521 | -1.5 | -1.6 | 909 | 913 | 913 | +0.4 | +0.4 |
| S | 7 | attached | 6.030 | 5.898 | 5.893 | -2.2 | -2.3 | 801 | 784 | 783 | -2.2 | -2.3 | 1150 | 1158 | 1159 | +0.8 | +0.8 |
| S | 8 | transitional | 8.322 | 7.425 | 7.424 | -10.8* | -10.8* | 1104 | 985 | 985 | -10.8* | -10.8* | 1352 | 1297 | 1298 | -4.1 | -4.0 |
| S | 9 | transitional | 10.378 | 8.773 | 8.772 | -15.5* | -15.5* | 1375 | 1162 | 1162 | -15.5* | -15.5* | 1507 | 1409 | 1410 | -6.5 | -6.5 |
| S | 10 | transitional | 10.125 | 9.505 | 9.514 | -6.1 | -6.0 | 1341 | 1259 | 1260 | -6.1 | -6.0 | 1663 | 1465 | 1467 | -11.9* | -11.8* |
| S | 13 | stalled | 9.880 | 6.856 | 6.897 | -30.6* | -30.2* | 1309 | 908 | 913 | -30.6* | -30.2* | 2016 | 1539 | 1542 | -23.7* | -23.5* |
| S | 15 | stalled | 8.845 | 2.801 | 2.825 | -68.3* | -68.1* | 1172 | 371 | 374 | -68.3* | -68.1* | 2278 | 1653 | 1657 | -27.4* | -27.2* |
| S | 20 | stalled | 8.367 | 1.186 | 1.201 | -85.8* | -85.7* | 1110 | 157 | 159 | -85.8* | -85.7* | 2989 | 2399 | 2407 | -19.7* | -19.5* |
| S | 25 | stalled | 11.258 | 3.961 | 4.009 | -64.8* | -64.4* | 1490 | 524 | 531 | -64.8* | -64.4* | 3883 | 3456 | 3474 | -11.0* | -10.5* |
| H | 5 | attached | 2.229 | 2.065 | 2.062 | -7.4 | -7.5 | 297 | 275 | 275 | -7.3 | -7.5 | 661 | 615 | 615 | -7.0 | -7.0 |
| H | 6 | attached | 4.033 | 3.867 | 3.863 | -4.1 | -4.2 | 537 | 515 | 514 | -4.1 | -4.2 | 898 | 900 | 900 | +0.2 | +0.2 |
| H | 7 | attached | 5.946 | 5.810 | 5.806 | -2.3 | -2.3 | 790 | 772 | 771 | -2.3 | -2.3 | 1132 | 1141 | 1142 | +0.8 | +0.8 |
| H | 8 | transitional | 7.929 | 7.337 | 7.337 | -7.5 | -7.5 | 1052 | 973 | 973 | -7.5 | -7.5 | 1319 | 1282 | 1283 | -2.8 | -2.7 |
| H | 9 | transitional | 10.142 | 8.664 | 8.663 | -14.6* | -14.6* | 1343 | 1147 | 1147 | -14.6* | -14.6* | 1505 | 1391 | 1392 | -7.5 | -7.5 |
| H | 10 | transitional | 9.753 | 9.394 | 9.403 | -3.7 | -3.6 | 1292 | 1244 | 1245 | -3.7 | -3.6 | 1632 | 1447 | 1449 | -11.3* | -11.2* |
<!-- END table:table_turbine_level_full -->

*Table B.6. Power, torque and blade thrust, experiment, ALM and ASM, with errors in percent (`*`: outside ±10 %). Power and torque have
identical relative errors ($Q=P/\Omega$).*

<!-- BEGIN table:table_totals_full -->
| group | quantity | ALM within +-10 % | ASM within +-10 % |
|---|---|---|---|
| S 5-10 | power | 4/6 | 4/6 |
| S 5-10 | torque | 4/6 | 4/6 |
| S 5-10 | thrust | 5/6 | 5/6 |
| S 5-10 | c_n r/R 0.30 | 0/6 | 0/6 |
| S 5-10 | c_n r/R 0.47 | 3/6 | 3/6 |
| S 5-10 | c_n r/R 0.63 | 4/6 | 4/6 |
| S 5-10 | c_n r/R 0.80 | 6/6 | 6/6 |
| S 5-10 | c_n r/R 0.95 | 6/6 | 6/6 |
| H 5-10 | power | 5/6 | 5/6 |
| H 5-10 | torque | 5/6 | 5/6 |
| H 5-10 | thrust | 5/6 | 5/6 |
| H 5-10 | c_n r/R 0.30 | 1/6 | 1/6 |
| H 5-10 | c_n r/R 0.47 | 3/6 | 3/6 |
| H 5-10 | c_n r/R 0.63 | 4/6 | 4/6 |
| H 5-10 | c_n r/R 0.80 | 6/6 | 5/6 |
| H 5-10 | c_n r/R 0.95 | 6/6 | 6/6 |
| S+H 5-10 | power | 9/12 | 9/12 |
| S+H 5-10 | torque | 9/12 | 9/12 |
| S+H 5-10 | thrust | 10/12 | 10/12 |
| S+H 5-10 | c_n r/R 0.30 | 1/12 | 1/12 |
| S+H 5-10 | c_n r/R 0.47 | 6/12 | 6/12 |
| S+H 5-10 | c_n r/R 0.63 | 8/12 | 8/12 |
| S+H 5-10 | c_n r/R 0.80 | 12/12 | 11/12 |
| S+H 5-10 | c_n r/R 0.95 | 12/12 | 12/12 |
| S 13-25 (stalled) | power | 0/4 | 0/4 |
| S 13-25 (stalled) | torque | 0/4 | 0/4 |
| S 13-25 (stalled) | thrust | 0/4 | 0/4 |
| S 13-25 (stalled) | c_n r/R 0.30 | 0/4 | 0/4 |
| S 13-25 (stalled) | c_n r/R 0.47 | 1/4 | 1/4 |
| S 13-25 (stalled) | c_n r/R 0.63 | 1/4 | 1/4 |
| S 13-25 (stalled) | c_n r/R 0.80 | 3/4 | 3/4 |
| S 13-25 (stalled) | c_n r/R 0.95 | 3/4 | 3/4 |
| all runs | drift flag raised (per-revolution spread > 1 %) | 0/16 | 0/16 |
| crosscheck | summarizeExtension.py ALM (power/torque/thrust/cn) | power 9/12 ; torque 9/12 ; thrust 10/12 ; cn 39/60 | match |
<!-- END table:table_totals_full -->

*Table B.7. Cases within ±10 %, ALM and ASM, by group and quantity. The last row is the cross-check against the project's summary tool
(`summarizeExtension.py`, output `runs/analysis-extension-m20-r20/summary.txt`).*

<!-- BEGIN table:table_error_stats_full -->
| range (S and H) | model | quantity | n | mean error [%] | mean abs error [%] | max abs error [%] |
|---|---|---|---|---|---|---|
| 5-7 m/s (attached) | ALM | dP | 6 | -3.7 | 3.7 | 7.4 |
| 5-7 m/s (attached) | ALM | dQ | 6 | -3.7 | 3.7 | 7.3 |
| 5-7 m/s (attached) | ALM | dT | 6 | -2.2 | 2.9 | 8.4 |
| 5-7 m/s (attached) | ALM | dc_n 0.30 | 6 | +4.4 | 12.3 | 15.7 |
| 5-7 m/s (attached) | ALM | dc_n 0.47 | 6 | -3.5 | 3.5 | 7.6 |
| 5-7 m/s (attached) | ALM | dc_n 0.63 | 6 | -4.9 | 4.9 | 10.8 |
| 5-7 m/s (attached) | ALM | dc_n 0.80 | 6 | -3.4 | 3.5 | 9.8 |
| 5-7 m/s (attached) | ALM | dc_n 0.95 | 6 | +1.8 | 4.1 | 7.8 |
| 5-7 m/s (attached) | ASM | dP | 6 | -3.8 | 3.8 | 7.5 |
| 5-7 m/s (attached) | ASM | dQ | 6 | -3.8 | 3.8 | 7.5 |
| 5-7 m/s (attached) | ASM | dT | 6 | -2.2 | 3.0 | 8.4 |
| 5-7 m/s (attached) | ASM | dc_n 0.30 | 6 | +4.5 | 12.1 | 15.6 |
| 5-7 m/s (attached) | ASM | dc_n 0.47 | 6 | -3.5 | 3.5 | 7.6 |
| 5-7 m/s (attached) | ASM | dc_n 0.63 | 6 | -5.0 | 5.0 | 10.9 |
| 5-7 m/s (attached) | ASM | dc_n 0.80 | 6 | -3.6 | 3.6 | 10.0 |
| 5-7 m/s (attached) | ASM | dc_n 0.95 | 6 | +1.8 | 4.1 | 7.8 |
| 8-10 m/s (transitional) | ALM | dP | 6 | -9.7 | 9.7 | 15.5 |
| 8-10 m/s (transitional) | ALM | dQ | 6 | -9.7 | 9.7 | 15.5 |
| 8-10 m/s (transitional) | ALM | dT | 6 | -7.4 | 7.4 | 11.9 |
| 8-10 m/s (transitional) | ALM | dc_n 0.30 | 6 | -23.9 | 23.9 | 42.5 |
| 8-10 m/s (transitional) | ALM | dc_n 0.47 | 6 | -23.9 | 23.9 | 31.8 |
| 8-10 m/s (transitional) | ALM | dc_n 0.63 | 6 | -7.2 | 7.2 | 14.5 |
| 8-10 m/s (transitional) | ALM | dc_n 0.80 | 6 | -1.6 | 2.7 | 8.4 |
| 8-10 m/s (transitional) | ALM | dc_n 0.95 | 6 | +4.4 | 4.4 | 9.0 |
| 8-10 m/s (transitional) | ASM | dP | 6 | -9.7 | 9.7 | 15.5 |
| 8-10 m/s (transitional) | ASM | dQ | 6 | -9.7 | 9.7 | 15.5 |
| 8-10 m/s (transitional) | ASM | dT | 6 | -7.3 | 7.3 | 11.8 |
| 8-10 m/s (transitional) | ASM | dc_n 0.30 | 6 | -23.7 | 23.7 | 41.9 |
| 8-10 m/s (transitional) | ASM | dc_n 0.47 | 6 | -23.9 | 23.9 | 31.8 |
| 8-10 m/s (transitional) | ASM | dc_n 0.63 | 6 | -7.2 | 7.2 | 14.5 |
| 8-10 m/s (transitional) | ASM | dc_n 0.80 | 6 | -1.7 | 2.7 | 8.4 |
| 8-10 m/s (transitional) | ASM | dc_n 0.95 | 6 | +4.4 | 4.4 | 9.0 |
| 5-10 m/s | ALM | dP | 12 | -6.7 | 6.7 | 15.5 |
| 5-10 m/s | ALM | dQ | 12 | -6.7 | 6.7 | 15.5 |
| 5-10 m/s | ALM | dT | 12 | -4.8 | 5.2 | 11.9 |
| 5-10 m/s | ALM | dc_n 0.30 | 12 | -9.7 | 18.1 | 42.5 |
| 5-10 m/s | ALM | dc_n 0.47 | 12 | -13.7 | 13.7 | 31.8 |
| 5-10 m/s | ALM | dc_n 0.63 | 12 | -6.0 | 6.0 | 14.5 |
| 5-10 m/s | ALM | dc_n 0.80 | 12 | -2.5 | 3.1 | 9.8 |
| 5-10 m/s | ALM | dc_n 0.95 | 12 | +3.1 | 4.3 | 9.0 |
| 5-10 m/s | ASM | dP | 12 | -6.7 | 6.7 | 15.5 |
| 5-10 m/s | ASM | dQ | 12 | -6.7 | 6.7 | 15.5 |
| 5-10 m/s | ASM | dT | 12 | -4.7 | 5.1 | 11.8 |
| 5-10 m/s | ASM | dc_n 0.30 | 12 | -9.6 | 17.9 | 41.9 |
| 5-10 m/s | ASM | dc_n 0.47 | 12 | -13.7 | 13.7 | 31.8 |
| 5-10 m/s | ASM | dc_n 0.63 | 12 | -6.1 | 6.1 | 14.5 |
| 5-10 m/s | ASM | dc_n 0.80 | 12 | -2.6 | 3.2 | 10.0 |
| 5-10 m/s | ASM | dc_n 0.95 | 12 | +3.1 | 4.3 | 9.0 |
| 13-25 m/s (stalled) | ALM | dP | 4 | -62.4 | 62.4 | 85.8 |
| 13-25 m/s (stalled) | ALM | dQ | 4 | -62.4 | 62.4 | 85.8 |
| 13-25 m/s (stalled) | ALM | dT | 4 | -20.5 | 20.5 | 27.4 |
| 13-25 m/s (stalled) | ALM | dc_n 0.30 | 4 | -46.4 | 46.4 | 57.0 |
| 13-25 m/s (stalled) | ALM | dc_n 0.47 | 4 | -15.4 | 15.4 | 28.6 |
| 13-25 m/s (stalled) | ALM | dc_n 0.63 | 4 | -12.9 | 18.3 | 30.0 |
| 13-25 m/s (stalled) | ALM | dc_n 0.80 | 4 | -8.3 | 11.2 | 20.3 |
| 13-25 m/s (stalled) | ALM | dc_n 0.95 | 4 | +17.1 | 17.1 | 58.7 |
| 13-25 m/s (stalled) | ASM | dP | 4 | -62.1 | 62.1 | 85.7 |
| 13-25 m/s (stalled) | ASM | dQ | 4 | -62.1 | 62.1 | 85.7 |
| 13-25 m/s (stalled) | ASM | dT | 4 | -20.2 | 20.2 | 27.2 |
| 13-25 m/s (stalled) | ASM | dc_n 0.30 | 4 | -46.6 | 46.6 | 57.2 |
| 13-25 m/s (stalled) | ASM | dc_n 0.47 | 4 | -15.5 | 15.5 | 28.6 |
| 13-25 m/s (stalled) | ASM | dc_n 0.63 | 4 | -13.0 | 18.3 | 30.0 |
| 13-25 m/s (stalled) | ASM | dc_n 0.80 | 4 | -8.4 | 11.2 | 20.3 |
| 13-25 m/s (stalled) | ASM | dc_n 0.95 | 4 | +17.1 | 17.1 | 58.7 |
<!-- END table:table_error_stats_full -->

*Table B.8. Signed mean, mean absolute and maximum absolute error by speed range, model and quantity (S and H together; S only in stall).*

<!-- BEGIN table:table_asm_vs_alm -->
| case | max \|dP ASM-ALM\| [pp] | \|dT ASM-ALM\| [pp] | max \|dc_n ASM-ALM\| [pp] |
|---|---|---|---|
| S5 | 0.14 | 0.03 | 0.44 |
| S6 | 0.11 | 0.02 | 0.26 |
| S7 | 0.08 | 0.03 | 0.18 |
| S8 | 0.00 | 0.06 | 0.12 |
| S9 | 0.01 | 0.07 | 0.06 |
| S10 | 0.08 | 0.12 | 0.58 |
| S13 | 0.42 | 0.14 | 0.22 |
| S15 | 0.28 | 0.17 | 0.11 |
| S20 | 0.18 | 0.27 | 0.15 |
| S25 | 0.42 | 0.46 | 0.23 |
| H5 | 0.14 | 0.03 | 0.43 |
| H6 | 0.11 | 0.02 | 0.26 |
| H7 | 0.07 | 0.03 | 0.12 |
| H8 | 0.00 | 0.06 | 0.12 |
| H9 | 0.01 | 0.07 | 0.06 |
| H10 | 0.09 | 0.12 | 0.55 |
<!-- END table:table_asm_vs_alm -->

*Table B.9. Absolute ASM − ALM difference per case, in percentage points.*

<!-- BEGIN table:table_bem_context_full -->
| U [m/s] | P exp [kW] | P BEM [kW] | dP BEM [%] | dP ALM [%] | dP ASM [%] | T exp [N] | dT BEM [%] | dT ALM [%] | dT ASM [%] |
|---|---|---|---|---|---|---|---|---|---|
| 5 | 2.200 | 2.038 | -7.4 | -4.8 | -4.9 | 682 | -9.5 | -8.4 | -8.4 |
| 6 | 3.985 | 3.843 | -3.5 | -1.5 | -1.6 | 909 | +0.1 | +0.4 | +0.4 |
| 7 | 6.030 | 5.862 | -2.8 | -2.2 | -2.3 | 1150 | +1.6 | +0.8 | +0.8 |
| 8 | 8.322 | 7.569 | -9.0 | -10.8 | -10.8 | 1352 | -1.6 | -4.1 | -4.0 |
| 9 | 10.378 | 9.209 | -11.3 | -15.5 | -15.5 | 1507 | -2.9 | -6.5 | -6.5 |
| 10 | 10.125 | 9.953 | -1.7 | -6.1 | -6.0 | 1663 | -7.9 | -11.9 | -11.8 |
| 11 | 9.990 | 9.535 | -4.6 | - | - | 1736 | -11.0 | - | - |
| 12 | 9.929 | 8.975 | -9.6 | - | - | 1864 | -13.9 | - | - |
| 13 | 9.880 | 7.922 | -19.8 | -30.6 | -30.2 | 2016 | -18.1 | -23.7 | -23.5 |
| 14 | 9.644 | 6.414 | -33.5 | - | - | 2211 | -22.2 | - | - |
| 15 | 8.845 | 4.719 | -46.6 | -68.3 | -68.1 | 2278 | -20.2 | -27.4 | -27.2 |
| 16 | 8.085 | 3.105 | -61.6 | - | - | 2459 | -21.5 | - | - |
| 17 | 7.975 | 2.266 | -71.6 | - | - | 2622 | -20.7 | - | - |
| 18 | 8.029 | 2.120 | -73.6 | - | - | 2760 | -18.0 | - | - |
| 19 | 8.142 | 2.188 | -73.1 | - | - | 2903 | -15.2 | - | - |
| 20 | 8.367 | 2.738 | -67.3 | -85.8 | -85.7 | 2989 | -9.8 | -19.7 | -19.5 |
| 21 | 8.822 | 3.400 | -61.5 | - | - | 3219 | -8.3 | - | - |
| 22 | 9.249 | 4.147 | -55.2 | - | - | 3368 | -4.0 | - | - |
| 23 | 10.186 | 4.976 | -51.1 | - | - | 3531 | +0.3 | - | - |
| 24 | 10.688 | 5.865 | -45.1 | - | - | 3712 | +4.6 | - | - |
| 25 | 11.258 | 6.995 | -37.9 | -64.8 | -64.4 | 3883 | +10.4 | -11.0 | -10.5 |
<!-- END table:table_bem_context_full -->

*Table B.10. Power and thrust error of the AeroDyn BEM at all 21 S speeds, with the ALM and ASM at the matrix points (BEM inputs: tip-pitch
reference geometry, Glauert tip on, no near-tip correction; not the production inputs).*

<!-- BEGIN table:table_bem_decomposition -->
| case | dP BEM [%] | P: ALM v1.3 - BEM [pp] | P: near-tip, v1.4 - v1.3 [pp] | P: window 12..20 - 4..12 [pp] | dP production [%] | dT BEM [%] | T: ALM v1.3 - BEM [pp] | T: near-tip, v1.4 - v1.3 [pp] | T: window 12..20 - 4..12 [pp] | dT production [%] |
|---|---|---|---|---|---|---|---|---|---|---|
| S5 | -7.4 | +6.6 | -2.3 | -1.6 | -4.8 | -9.5 | +4.0 | -2.5 | -0.5 | -8.4 |
| S6 | -3.5 | +5.2 | -2.2 | -1.0 | -1.5 | +0.1 | +3.3 | -2.6 | -0.3 | +0.4 |
| S7 | -2.8 | +3.5 | -2.3 | -0.6 | -2.2 | +1.6 | +2.1 | -2.8 | -0.1 | +0.8 |
| S8 | -9.0 | +1.2 | -2.6 | -0.4 | -10.8 | -1.6 | +0.6 | -3.0 | -0.1 | -4.1 |
| S10 | -1.7 | -0.6 | -3.5 | -0.3 | -6.1 | -7.9 | -0.7 | -3.3 | -0.0 | -11.9 |
| S13 | -19.8 | -3.7 | -6.7 | -0.4 | -30.6 | -18.1 | -2.4 | -3.2 | -0.0 | -23.7 |
| S15 | -46.6 | -9.3 | -11.8 | -0.5 | -68.3 | -20.2 | -4.3 | -2.8 | -0.0 | -27.4 |
| S20 | -67.3 | -5.6 | -12.2 | -0.7 | -85.8 | -9.8 | -8.3 | -1.6 | +0.0 | -19.7 |
| S25 | -37.9 | -12.3 | -13.9 | -0.7 | -64.8 | +10.4 | -19.9 | -1.5 | +0.0 | -11.0 |
<!-- END table:table_bem_decomposition -->

*Table B.11. Error of the production definition against sequence S split into steps (percent of the measurement for the BEM and for the production error, percentage points for the steps): the AeroDyn BEM; the ALM of definition v1.3 minus the BEM (same pitch reference and total-drag polar; Glauert tip factor in the BEM, Dag–Sørensen correction in the ALM); the near-tip correction (v1.4 minus v1.3, revolutions 4–12 in both); the averaging window (production, revolutions 12–20, minus v1.4 at 4–12). Cases with a BEM point and the three ALM versions; plotted in Fig. 2.7.*

<!-- BEGIN table:table_stall_full -->
| case | dP ALM [%] | dQ ALM [%] | dT ALM [%] | dP ASM [%] | dc_n 0.30 [%] | dc_n 0.47 [%] | dc_n 0.63 [%] | dc_n 0.80 [%] | dc_n 0.95 [%] | dP v1.3 (rev 4..12) [%] |
|---|---|---|---|---|---|---|---|---|---|---|
| S13 | -30.6 | -30.6 | -23.7 | -30.2 | -57.0 | -28.6 | -30.0 | -9.4 | +2.3 | -23.5 |
| S15 | -68.3 | -68.3 | -27.4 | -68.1 | -53.4 | -20.6 | -29.3 | -20.3 | +0.5 | -56.0 |
| S20 | -85.8 | -85.8 | -19.7 | -85.7 | -42.8 | -10.3 | -3.0 | -9.4 | +6.8 | -72.9 |
| S25 | -64.8 | -64.8 | -11.0 | -64.4 | -32.6 | -2.3 | +10.7 | +5.7 | +58.7 | -50.2 |
<!-- END table:table_stall_full -->

*Table B.12. Stalled cases: ALM power, torque and thrust, ASM power, $c_n$ errors and the v1.3 power error (revolutions 4–12), percent.*

### B.4.2 Sectional $c_n$ and $c_t$

<!-- BEGIN table:table_spanwise_cn -->
| case | r/R 0.30 | r/R 0.47 | r/R 0.63 | r/R 0.80 | r/R 0.95 | in band |
|---|---|---|---|---|---|---|
| S5 | -10.7* (0.364) | -7.0 (0.538) | -10.8* (0.548) | -9.4 (0.479) | -6.9 (0.347) | 3/5 |
| S6 | +15.7* (0.597) | -0.2 (0.751) | -1.8 (0.709) | -0.7 (0.611) | +1.9 (0.427) | 4/5 |
| S7 | +11.4* (0.803) | -1.6 (0.911) | -1.8 (0.865) | -0.1 (0.771) | +7.8 (0.506) | 4/5 |
| S8 | -13.3* (1.091) | -21.0* (1.167) | -3.5 (0.957) | +0.3 (0.853) | +5.9 (0.620) | 3/5 |
| S9 | -17.7* (1.197) | -20.9* (1.265) | -12.6* (1.080) | +2.2 (0.879) | +4.0 (0.687) | 2/5 |
| S10 | -40.4* (1.293) | -29.1* (1.345) | -9.8 (1.107) | -4.6 (0.947) | +2.9 (0.731) | 3/5 |
| S13 | -57.0* (2.044) | -28.6* (1.329) | -30.0* (1.092) | -9.4 (1.023) | +2.3 (0.797) | 2/5 |
| S15 | -53.4* (2.448) | -20.6* (1.257) | -29.3* (1.317) | -20.3* (0.918) | +0.5 (0.785) | 1/5 |
| S20 | -42.8* (2.389) | -10.3* (1.491) | -3.0 (1.230) | -9.4 (0.983) | +6.8 (0.715) | 3/5 |
| S25 | -32.6* (2.292) | -2.3 (1.580) | +10.7* (1.252) | +5.7 (1.139) | +58.7* (0.606) | 2/5 |
| H5 | -12.8* (0.373) | -7.6 (0.541) | -10.6* (0.547) | -9.8 (0.481) | +0.0 (0.323) | 3/5 |
| H6 | +13.3* (0.610) | -1.8 (0.763) | -2.4 (0.714) | -0.6 (0.610) | +2.5 (0.424) | 4/5 |
| H7 | +9.8 (0.814) | -2.5 (0.920) | -2.0 (0.867) | +0.3 (0.767) | +5.4 (0.517) | 5/5 |
| H8 | -10.6* (1.058) | -20.2* (1.156) | -2.6 (0.949) | +0.9 (0.848) | +9.0 (0.602) | 3/5 |
| H9 | -18.9* (1.214) | -20.4* (1.257) | -14.5* (1.104) | -0.1 (0.899) | +4.2 (0.686) | 2/5 |
| H10 | -42.5* (1.341) | -31.8* (1.401) | -0.1 (1.000) | -8.4 (0.986) | +0.5 (0.748) | 3/5 |
<!-- END table:table_spanwise_cn -->

*Table B.13. Error of the ALM $c_n$ in percent, measured $c_n$ in brackets (`*`: outside ±10 %), all 16 cases and five stations; the ASM values differ by at most 0.58 pp (Table 2.14). The body shows the same data as Fig. 2.3 and Fig. 2.4. Provenance: B.1.*

![Spanwise cn, sequence H](figures/phasevi/fig_spanwise_cn_H.png)

*Figure B.1. $c_n$ along the blade, sequence H, 5–10 m/s (grey: ±10 % of the measurement). Takeaway: sequence H repeats the pattern of
sequence S: outboard stations on the measurement, inboard stations separating from it with wind speed.*

The tangential coefficient $c_t$ is the difference of two large projections of lift and drag and is close to zero where the flow
separates, so a percentage error is meaningless there (it exceeds ±1000 % at some stalled stations). The table gives the absolute
difference simulation − experiment with the measured value in brackets; the percentage errors are in the CSV file.

<!-- BEGIN table:table_spanwise_ct -->
| case | r/R 0.30 | r/R 0.47 | r/R 0.63 | r/R 0.80 | r/R 0.95 |
|---|---|---|---|---|---|
| S5 | +0.000 (0.003) | -0.005 (0.028) | -0.003 (0.024) | -0.001 (0.017) | +0.001 (0.006) |
| S6 | +0.012 (0.042) | -0.003 (0.069) | -0.001 (0.057) | -0.002 (0.043) | -0.001 (0.022) |
| S7 | +0.013 (0.096) | -0.006 (0.117) | +0.001 (0.095) | +0.002 (0.073) | -0.002 (0.041) |
| S8 | -0.018 (0.181) | -0.027 (0.185) | -0.024 (0.139) | +0.003 (0.101) | +0.001 (0.062) |
| S9 | -0.027 (0.215) | -0.040 (0.224) | -0.011 (0.175) | -0.013 (0.123) | +0.001 (0.081) |
| S10 | -0.280 (0.177) | +0.175 (0.007) | +0.006 (0.179) | +0.008 (0.148) | -0.012 (0.099) |
| S13 | -0.287 (0.170) | -0.055 (-0.041) | -0.092 (0.012) | +0.026 (0.152) | -0.009 (0.146) |
| S15 | -0.173 (0.052) | -0.038 (-0.051) | -0.090 (0.004) | -0.081 (-0.002) | -0.004 (0.139) |
| S20 | -0.104 (-0.001) | -0.024 (-0.042) | -0.031 (-0.036) | -0.029 (-0.057) | -0.084 (-0.057) |
| S25 | -0.091 (-0.000) | -0.013 (-0.030) | -0.011 (-0.030) | -0.027 (-0.047) | -0.089 (-0.062) |
| H5 | -0.000 (0.004) | -0.006 (0.029) | -0.003 (0.025) | -0.001 (0.017) | -0.003 (0.010) |
| H6 | +0.011 (0.044) | -0.005 (0.072) | -0.002 (0.058) | -0.003 (0.044) | -0.003 (0.024) |
| H7 | +0.012 (0.097) | -0.007 (0.118) | -0.000 (0.096) | +0.002 (0.073) | -0.001 (0.041) |
| H8 | -0.007 (0.170) | -0.018 (0.176) | -0.018 (0.133) | +0.006 (0.098) | +0.004 (0.059) |
| H9 | -0.029 (0.217) | -0.034 (0.218) | -0.012 (0.176) | -0.016 (0.126) | +0.001 (0.081) |
| H10 | -0.293 (0.191) | +0.134 (0.049) | +0.024 (0.161) | +0.005 (0.151) | -0.013 (0.101) |
<!-- END table:table_spanwise_ct -->

*Table B.14. $c_t$ difference (simulation − experiment) and measured $c_t$ in brackets.*

![Spanwise ct, sequence S](figures/phasevi/fig_spanwise_ct_S.png)

*Figure B.2. $c_t$ along the blade, sequence S. Takeaway: $c_t$ is reproduced at 5–7 m/s and diverges inboard from 10 m/s, where the measured
$c_t$ nearly vanishes.*

![Spanwise ct, sequence H](figures/phasevi/fig_spanwise_ct_H.png)

*Figure B.3. $c_t$ along the blade, sequence H.*

At 5–7 m/s $c_t$ is reproduced to within 0.013 in absolute terms at every station (within 0.007 from r/R 0.47 outwards); it is not a
criterion, the percentage band being applied to the integrated torque instead.

## B.5 Chordwise pressure: additional material

### B.5.1 Per-case statistics

<!-- BEGIN table:table_chordwise_cases -->
| case | stations | RMS up | RMS lo | \|xcp err\| | \|cpmin err\| | valid stations | RMS up (valid) | RMS lo (valid) | \|xcp err\| (valid) | \|cpmin err\| (valid) |
|---|---|---|---|---|---|---|---|---|---|---|
| S5 | 5 | 0.09 | 0.12 | 0.03 | 0.10 | 5 | 0.09 | 0.12 | 0.03 | 0.10 |
| S6 | 5 | 0.14 | 0.11 | 0.02 | 0.14 | 5 | 0.14 | 0.11 | 0.02 | 0.14 |
| S7 | 5 | 0.20 | 0.13 | 0.01 | 0.26 | 5 | 0.20 | 0.13 | 0.01 | 0.26 |
| S8 | 5 | 0.22 | 0.14 | 0.02 | 0.26 | 5 | 0.22 | 0.14 | 0.02 | 0.26 |
| S9 | 5 | 0.29 | 0.19 | 0.03 | 0.37 | 4 | 0.28 | 0.15 | 0.03 | 0.20 |
| S10 | 5 | 0.96 | 0.73 | 0.05 | 2.23 | 3 | 0.34 | 0.20 | 0.03 | 0.49 |
| H5 | 5 | 0.09 | 0.12 | 0.03 | 0.11 | 5 | 0.09 | 0.12 | 0.03 | 0.11 |
| H6 | 5 | 0.13 | 0.11 | 0.02 | 0.12 | 5 | 0.13 | 0.11 | 0.02 | 0.12 |
| H7 | 5 | 0.18 | 0.12 | 0.01 | 0.23 | 5 | 0.18 | 0.12 | 0.01 | 0.23 |
| H8 | 5 | 0.24 | 0.14 | 0.02 | 0.23 | 5 | 0.24 | 0.14 | 0.02 | 0.23 |
| H9 | 5 | 0.33 | 0.21 | 0.03 | 0.44 | 4 | 0.27 | 0.14 | 0.03 | 0.22 |
| H10 | 5 | 0.93 | 0.71 | 0.04 | 2.12 | 3 | 0.35 | 0.21 | 0.02 | 0.51 |
<!-- END table:table_chordwise_cases -->

*Table B.15. RMS of $\Delta C_p$ at the taps (upper, lower surface), absolute error of the centre of pressure $x_{cp}/c$ and of the suction
peak, per case, over all stations and over the in-validity stations.*

<!-- BEGIN table:table_alpha -->
| case | alpha r/R 0.30 [deg] | alpha r/R 0.47 [deg] | alpha r/R 0.63 [deg] | alpha r/R 0.80 [deg] | alpha r/R 0.95 [deg] | stations beyond attached (alpha > 14 deg) |
|---|---|---|---|---|---|---|
| S5 | 2.3 | 3.7 | 3.6 | 3.3 | 2.8 | 0 |
| S6 | 5.3 | 5.8 | 5.3 | 4.8 | 3.9 | 0 |
| S7 | 8.7 | 8.4 | 7.3 | 6.3 | 5.1 | 0 |
| S8 | 12.3 | 11.3 | 9.6 | 8.0 | 6.4 | 0 |
| S9 | 15.7 | 14.0 | 11.9 | 9.9 | 7.7 | 1 |
| S10 | 19.7 | 16.9 | 13.9 | 11.7 | 9.2 | 2 |
| H5 | 2.3 | 3.7 | 3.6 | 3.3 | 2.8 | 0 |
| H6 | 5.3 | 5.8 | 5.3 | 4.8 | 3.9 | 0 |
| H7 | 8.6 | 8.4 | 7.3 | 6.3 | 5.1 | 0 |
| H8 | 12.3 | 11.3 | 9.6 | 8.1 | 6.4 | 0 |
| H9 | 15.7 | 14.0 | 11.9 | 9.9 | 7.7 | 1 |
| H10 | 19.7 | 16.9 | 13.9 | 11.7 | 9.2 | 2 |
<!-- END table:table_alpha -->

*Table B.16. Element angle of attack at the stations (degrees); stations with α above 14° lie beyond the validity of the XFOIL table.*

![RMS of the chordwise Cp error against speed](figures/phasevi/fig_chordwise_rms.png)

*Figure B.4. RMS $\Delta C_p$ against wind speed per station; hollow markers are stations with α > 14°. Takeaway: the error grows with wind
speed at the inboard stations and stays below about 0.25 at the outer ones.*

### B.5.2 Further reconstructions

![Chordwise Cp at S5](figures/phasevi/fig_chordwise_S5.png)

*Figure B.5. S 5 m/s (low angle of attack, 2.3–3.7°).*

![Chordwise Cp at H7](figures/phasevi/fig_chordwise_H7.png)

*Figure B.6. H 7 m/s.*

![Chordwise Cp at S9](figures/phasevi/fig_chordwise_S9.png)

*Figure B.7. S 9 m/s: the r/R 0.30 station (α = 15.7°) is already outside the validity of the table.*

### B.5.3 ASM chordwise pressure (opt-in, experimental)

The production ASM deposits a uniform load over its strips, so it yields the same reconstructed $C_p$ as the ALM and no chordwise
pressure of its own; the statistics of the 12 ASM chordwise comparisons differ from the ALM ones by at most 0.011:

<!-- BEGIN table:table_chordwise_asm_vs_alm -->
| selection | statistic | cases | max abs ASM - ALM difference |
|---|---|---|---|
| all stations | RMS up | 12 | 0.004 |
| all stations | RMS lo | 12 | 0.003 |
| all stations | \|xcp err\| | 12 | 0.000 |
| all stations | \|cpmin err\| | 12 | 0.011 |
| in-validity stations | RMS up | 12 | 0.004 |
| in-validity stations | RMS lo | 12 | 0.003 |
| in-validity stations | \|xcp err\| | 12 | 0.000 |
| in-validity stations | \|cpmin err\| | 12 | 0.011 |
<!-- END table:table_chordwise_asm_vs_alm -->

*Table B.17. Largest ASM − ALM difference of the chordwise reconstruction statistics over the 12 attached and transitional cases.*

An opt-in extension (`chordwisePressure`) deposits the tabulated S809 pressure shape in the strips. The retained H7 experiment
(revolutions 4–12) gives:

<!-- BEGIN table:table_asm_deposition -->
| ASM H7 run (rev 4..12) | dP [%] | RMS dCp r/R 0.30 | RMS dCp r/R 0.47 | RMS dCp r/R 0.63 | RMS dCp r/R 0.80 | RMS dCp r/R 0.95 | mean RMS dCp | mean \|xcp err\| |
|---|---|---|---|---|---|---|---|---|
| uniform split, nChordwise 5 | -1.76 | 1.12 | 1.27 | 1.14 | 1.01 | 0.79 | 1.07 | 0.218 |
| deposited shape, nChordwise 5 | -5.49 | 0.63 | 0.71 | 0.65 | 0.58 | 0.47 | 0.61 | 0.025 |
| deposited shape, nChordwise 10 | -5.65 | 0.65 | 0.70 | 0.63 | 0.56 | 0.44 | 0.60 | 0.016 |
<!-- END table:table_asm_deposition -->

*Table B.18. ASM H7 strip loads: power error and RMS of the strip load difference $\Delta C_p=C_{p,\mathrm{lower}}-C_{p,\mathrm{upper}}$ against the
taps (analysis `asm-v14-cpshape`; records in B.1).*

![ASM deposited chordwise load](figures/phasevi/fig_asm_deposition_H7.png)

*Figure B.8. ASM H7 strip loads: uniform split (grey), deposited tabulated shape (red) and taps (markers). Takeaway: the deposited shape follows the
taps far better than the uniform split, at the price of the power error in Table B.18.*

The deposited shape roughly halves the RMS of the strip load (1.07 → 0.61) and lowers the mean centre-of-pressure error from 0.218
to 0.025 chord, but it lowers the sampled angle of attack (the force centroid moves forward while the sampling stays at mid-chord)
and the power error moves from −1.76 % to −5.49 %; doubling the strips to ten does not lower the RMS (0.60), which shows that the
residual is the 2-D table shape and not the strip count. A compensating sampling shift restores the power (a further run of the same
study, −1.88 %) but is not part of the retained table. The extension is **not part of the production definition** and is reported
only to document the limit of the current ASM.

## B.6 Root flap moment and probe flow angle

<!-- BEGIN table:table_root_flap -->
| case | EAERORFB exp [N m] | ALM [N m] | ALM [%] | ASM [N m] | ASM [%] |
|---|---|---|---|---|---|
| H5 | 1029.0 | 911.6 | -11.4* | 911.0 | -11.5* |
| H6 | 1377.8 | 1303.5 | -5.4 | 1302.7 | -5.5 |
| H7 | 1735.9 | 1651.6 | -4.9 | 1651.5 | -4.9 |
| H8 | 2011.9 | 1868.2 | -7.1 | 1868.7 | -7.1 |
| H9 | 2274.0 | 2023.3 | -11.0* | 2024.1 | -11.0* |
| H10 | 2434.0 | 2116.4 | -13.1* | 2117.8 | -13.0* |
<!-- END table:table_root_flap -->

*Table B.19. Blade-1 root flap bending moment of sequence H against EAERORFB; gauge radius 0.5083 m assumed (blade-root attachment; not
documented in the experiment tables).*

![Root flap moment](figures/phasevi/fig_root_flap.png)

*Figure B.9. Root flap moment and its error. Takeaway: the simulated moment is below the measured one at every speed, with the largest
deficits at 5 m/s and at 9–10 m/s.*

![Probe flow angle](figures/phasevi/fig_probe_angle.png)

*Figure B.10. Probe flow angle and ALM element angle of attack, sequence H. Takeaway: the probe reads a higher angle than the element
angle at every station, and r/R 0.51 reads anomalously high (Table 2.23).*

## B.7 Model-version history and the v1.2 ablations

The retained data start with v1.2; the definitions v1.0 and v1.1 and their results are superseded (records in B.1). The retained
definitions differ as follows:

| version | pitch reference | tip treatment | polar | other |
|---|---|---|---|---|
| v1.2 (2026-10-17) | pitch added at the zero-twist station (blade 1.8° too close to stall) | Glauert tip loss, D&S off | OSU Re = 10^6, pressure drag only | point sampling at the element |
| v1.3 (2026-10-27) | tip chord [Hand2001] | D&S on, Glauert tip off [DagSorensen2020] | OSU Re = 10^6, total drag | – |
| v1.4 (2026-11-11) = production | tip chord | v1.3 plus near-tip virtual-camber $F_{C_l}$ [Trigaux2024] | total drag | – |

*Table B.20. Model definitions retained in the data.*

The comparison uses the runs that are still retained; the windows differ between columns (v1.2 S5 and S6 revolutions 16–24, others
4–12, v1.4 production 12–20; Table B.25). S5 and S6 of v1.3 and of v1.4 (revolutions 4–12) carry the drift flag.

![Model-version evolution](figures/phasevi/fig_version_evolution.png)

*Figure B.11. Power, thrust and tip $c_n$ error of v1.2, v1.3, v1.4 (revolutions 4–12) and v1.4 (revolutions 12–20). Takeaway: the largest
single change is v1.2 → v1.3 at 5–6 m/s (pitch reference); v1.3 → v1.4 removes the tip over-load.*

<!-- BEGIN table:table_versions_P -->
| case | dP, v1.2 [%] | dP, v1.3 [%] | dP, v1.4 (rev 4..12) [%] | dP, v1.4 (rev 12..20) [%] |
|---|---|---|---|---|
| S5 | +26.5* | -0.8 | -3.1 | -4.8 |
| S6 | +13.5* | +1.7 | -0.5 | -1.5 |
| S7 | -2.1 | +0.7 | -1.6 | -2.2 |
| S8 | -19.9* | -7.8 | -10.4* | -10.8* |
| S10 | - | -2.3 | -5.8 | -6.1 |
| S13 | - | -23.5* | -30.2* | -30.6* |
| S15 | - | -56.0* | -67.8* | -68.3* |
| S20 | - | -72.9* | -85.1* | -85.8* |
| S25 | - | -50.2* | -64.1* | -64.8* |
| H7 | -2.2 | +0.6 | -1.7 | -2.3 |
<!-- END table:table_versions_P -->

*Table B.21. Power error by version.*

<!-- BEGIN table:table_versions_T -->
| case | dT, v1.2 [%] | dT, v1.3 [%] | dT, v1.4 (rev 4..12) [%] | dT, v1.4 (rev 12..20) [%] |
|---|---|---|---|---|
| S5 | +15.7* | -5.4 | -7.9 | -8.4 |
| S6 | +13.2* | +3.4 | +0.8 | +0.4 |
| S7 | -0.8 | +3.7 | +0.9 | +0.8 |
| S8 | -12.7* | -1.0 | -4.0 | -4.1 |
| S10 | - | -8.6 | -11.9* | -11.9* |
| S13 | - | -20.4* | -23.7* | -23.7* |
| S15 | - | -24.6* | -27.4* | -27.4* |
| S20 | - | -18.2* | -19.7* | -19.7* |
| S25 | - | -9.5 | -11.0* | -11.0* |
| H7 | -0.8 | +3.8 | +0.9 | +0.8 |
<!-- END table:table_versions_T -->

*Table B.22. Thrust error by version.*

<!-- BEGIN table:table_versions_cn0.95 -->
| case | dc_n r/R 0.95, v1.2 [%] | dc_n r/R 0.95, v1.3 [%] | dc_n r/R 0.95, v1.4 (rev 4..12) [%] | dc_n r/R 0.95, v1.4 (rev 12..20) [%] |
|---|---|---|---|---|
| S5 | +16.1* | +8.9 | -6.6 | -6.9 |
| S6 | +3.2 | +19.2* | +2.1 | +1.9 |
| S7 | -12.4* | +26.2* | +7.9 | +7.8 |
| S8 | -30.8* | +25.4* | +5.9 | +5.9 |
| S10 | - | +24.2* | +2.9 | +2.9 |
| S13 | - | +23.1* | +2.3 | +2.3 |
| S15 | - | +24.4* | +0.5 | +0.5 |
| S20 | - | +22.5* | +6.8 | +6.8 |
| S25 | - | +79.2* | +58.7* | +58.7* |
| H7 | -14.3* | +23.5* | +5.6 | +5.4 |
<!-- END table:table_versions_cn0.95 -->

*Table B.23. Tip (r/R 0.95) $c_n$ error by version.*

<!-- BEGIN table:table_versions_cn0.30 -->
| case | dc_n r/R 0.30, v1.2 [%] | dc_n r/R 0.30, v1.3 [%] | dc_n r/R 0.30, v1.4 (rev 4..12) [%] | dc_n r/R 0.30, v1.4 (rev 12..20) [%] |
|---|---|---|---|---|
| S5 | +17.4* | -9.2 | -9.3 | -10.7* |
| S6 | +32.5* | +16.4* | +16.3* | +15.7* |
| S7 | +14.5* | +11.3* | +11.3* | +11.4* |
| S8 | -9.9 | -13.3* | -13.3* | -13.3* |
| S10 | - | -40.5* | -40.3* | -40.4* |
| S13 | - | -57.0* | -57.0* | -57.0* |
| S15 | - | -53.4* | -53.4* | -53.4* |
| S20 | - | -42.8* | -42.8* | -42.8* |
| S25 | - | -32.7* | -32.7* | -32.6* |
| H7 | +13.0* | +9.9 | +9.9 | +9.8 |
<!-- END table:table_versions_cn0.30 -->

*Table B.24. Root (r/R 0.30) $c_n$ error by version.*

<!-- BEGIN table:table_versions_windows -->
| case | window v1.2 | window v1.3 | window v1.4 (rev 4..12) | window v1.4 (rev 12..20) |
|---|---|---|---|---|
| S5 | 16..24 | 4..12 | 4..12 | 12..20 |
| S6 | 16..24 | 4..12 | 4..12 | 12..20 |
| S7 | 4..12 | 4..12 | 4..12 | 12..20 |
| S8 | 4..12 | 4..12 | 4..12 | 12..20 |
| S10 | - | 4..12 | 4..12 | 12..20 |
| S13 | - | 4..12 | 4..12 | 12..20 |
| S15 | - | 4..12 | 4..12 | 12..20 |
| S20 | - | 4..12 | 4..12 | 12..20 |
| S25 | - | 4..12 | 4..12 | 12..20 |
| H7 | 4..12 | 4..12 | 4..12 | 12..20 |
<!-- END table:table_versions_windows -->

*Table B.25. Averaging window (revolutions) of each version cell.*

![Stall power error v1.3 against v1.4](figures/phasevi/fig_version_stall.png)

*Figure B.12. Stalled power error of v1.3 and v1.4 (revolutions 4–12). Takeaway: the near-tip correction lowers the stalled power by
about 7–14 pp.*

Observations (Tables B.21–B.25):

1. **v1.2 → v1.3 removes the structural defects.** The power surplus at 5–6 m/s (S5 +26.5 %, S6 +13.5 %) vanishes (−0.8, +1.7 %)
   and the thrust surplus (+15.7, +13.2 %) too; the S8 power deficit falls from −19.9 % to −7.8 %. The v1.3 record attributes the
   low-speed surplus to the pitch reference and not to the drag polar, because the blade was mounted 1.8° towards stall in v1.2. The
   tip $c_n$ changes from under-prediction (−12 to −31 % at 7–8 m/s) to over-prediction (+23 to +26 %): with the correct pitch the
   D&S tip correction, which restores the induced-velocity loss of the Gaussian projection [DagSorensen2020], over-loads the tip.
2. **v1.3 → v1.4** ($F_{C_l}$) removes that tip over-load: tip $c_n$ +23.5 → +5.6 % at H7, +25.4 → +5.9 % at S8, +24.2 → +2.9 % at S10,
   with the inboard stations unchanged within 0.2 pp. The cost is a power reduction of 2–3 pp (H7 +0.6 → −1.7 %, S8 −7.8 → −10.4 %,
   which moves S8 outside the band) and, in stall, of about 7–14 pp (S15 −56.0 → −67.8 %), because the correction is a fixed factor
   of the lift derived for attached flow [Trigaux2024]. v1.4 is the better representation of the **load distribution** and
   slightly worse in integrated power; the adoption is documented in the v1.4 record (B.1).
3. **Window effect.** v1.4 at revolutions 4–12 and 12–20 differ by <!-- BEGIN value:windows/matrix_shift_min_pp|.1f -->0.3<!-- END value:windows/matrix_shift_min_pp|.1f -->–<!-- BEGIN value:windows/matrix_shift_max_pp|.1f -->1.6<!-- END value:windows/matrix_shift_max_pp|.1f --> pp in power (Table B.21 and Table 2.8); these are two separate matrices, and the window alone moves the production runs by at most <!-- BEGIN value:history/window_legacy_max_dp_pct|.1f -->0.8<!-- END value:history/window_legacy_max_dp_pct|.1f --> % (Table 2.9, Table B.30). The conclusions do not depend on the window and the settled window is used.

### Ablations of the v1.2 base (tip, rotational augmentation, sampling)

The A/B bench of 2026-10-22 (S5, S7, S8, H7, v1.2 base, revolutions 4–12 except S5 at 16–24) varied one model element at a time:

<!-- BEGIN table:table_ablation_v12 -->
| case | variant (v1.2 base) | dP [%] | dT [%] | dc_n 0.30 [%] | dc_n 0.47 [%] | dc_n 0.63 [%] | dc_n 0.80 [%] | dc_n 0.95 [%] |
|---|---|---|---|---|---|---|---|---|
| H7 | v1.2 | -2.2 | -0.8 | +13.0 | +0.4 | +1.9 | +0.0 | -14.3 |
| H7 | ch-ra | +1.1 | +5.8 | +29.8 | +12.2 | +7.4 | +2.0 | -12.5 |
| H7 | dag-sorensen-tip | -4.0 | -1.4 | +12.8 | +0.3 | +1.6 | -0.1 | -14.5 |
| H7 | du-selig-ra | +1.8 | +2.7 | +26.0 | +7.3 | +4.2 | +0.4 | -14.4 |
| H7 | ring-sampling | -0.4 | -0.8 | +12.9 | -0.0 | +2.5 | +0.0 | -14.7 |
| H7 | shen-tip | +11.6 | +12.4 | +6.2 | +0.9 | +4.9 | +14.0 | +41.1 |
| S5 | v1.2 | +26.5 | +15.7 | +17.4 | +16.5 | +13.8 | +18.4 | +16.1 |
| S5 | ch-ra | +23.8 | +14.6 | +13.9 | +14.2 | +12.3 | +17.3 | +15.1 |
| S5 | dag-sorensen-tip | +20.1 | +12.7 | +27.4 | +15.7 | +12.0 | +17.3 | +2.8 |
| S5 | du-selig-ra | +26.5 | +15.4 | +14.6 | +15.2 | +13.2 | +18.3 | +16.3 |
| S5 | ring-sampling | +30.3 | +16.9 | -3.5 | +15.2 | +15.9 | +23.3 | +18.7 |
| S5 | shen-tip | +33.2 | +22.4 | +9.5 | +16.6 | +14.1 | +22.4 | +51.5 |
| S7 | v1.2 | -2.1 | -0.8 | +14.5 | +1.3 | +2.1 | -0.4 | -12.4 |
| S7 | ch-ra | +1.2 | +5.7 | +31.6 | +13.4 | +7.6 | +1.6 | -10.6 |
| S7 | dag-sorensen-tip | -4.0 | -1.4 | +14.3 | +1.3 | +1.8 | -0.5 | -12.6 |
| S7 | du-selig-ra | +1.8 | +2.7 | +27.7 | +8.3 | +4.3 | -0.1 | -12.6 |
| S7 | ring-sampling | -0.4 | -0.8 | +14.3 | +1.0 | +2.7 | -0.4 | -12.9 |
| S7 | shen-tip | +11.7 | +12.4 | +7.6 | +1.9 | +5.1 | +13.5 | +44.2 |
| S8 | v1.2 | -19.9 | -12.7 | -9.9 | -16.9 | -7.2 | -10.7 | -30.8 |
| S8 | ch-ra | -11.0 | +0.6 | +22.7 | +2.4 | +5.3 | -4.4 | -27.3 |
| S8 | dag-sorensen-tip | -20.2 | -12.8 | -9.6 | -17.2 | -7.7 | -10.3 | -28.9 |
| S8 | du-selig-ra | -12.1 | -6.2 | +14.3 | -6.0 | -2.2 | -9.5 | -31.1 |
| S8 | ring-sampling | -17.7 | -12.6 | -10.0 | -16.1 | -5.6 | -12.5 | -31.7 |
| S8 | shen-tip | -3.9 | +2.3 | -13.7 | -16.0 | -3.1 | +8.0 | +22.5 |
<!-- END table:table_ablation_v12 -->

*Table B.26. A/B variants on the v1.2 base: `ch-ra` Chaviaropoulos–Hansen [ChaviaropoulosHansen2000] and `du-selig-ra` Du–Selig
[DuSelig1998] rotational augmentation, `dag-sorensen-tip` [DagSorensen2020], `shen-tip` [Shen2005], `ring-sampling` (16-point ring
velocity sampling).*

![Ablations on the v1.2 base](figures/phasevi/fig_ablation_v12.png)

*Figure B.13. Power and tip $c_n$ error of the variants. Takeaway: the Shen tip factor over-loads the tip by +22 to +52 %, and rotational
augmentation helps stalled S8 but over-loads the root in attached flow.*

- The **Shen tip factor** [Shen2005] raises the tip $c_n$ at r/R 0.95 to +22.5 % (S8), +41.1 % (H7), +44.2 % (S7) and +51.5 % (S5) and
  the power to +11.6 % at H7; it was not adopted.
- **Rotational augmentation** (Du–Selig, Chaviaropoulos–Hansen) improves the stalled S8 case (power −19.9 % → −12.1 / −11.0 %, thrust
  −12.7 % → −6.2 / +0.6 %, $c_n$ at r/R 0.47 −16.9 % → −6.0 / +2.4 %) but over-loads the root in attached flow ($c_n$ at r/R 0.30,
  H7: +13.0 % → +26.0 / +29.8 %; power +1.8 / +1.1 %). The production definition keeps it off because its constants would need
  per-profile fitting (decision 1 of the model-definition record, B.1).
- **Ring sampling** changes the power by +1.8 pp at H7 and by +3.8 pp at S5 and by less than 3 pp at S7 and S8, so the power effect is below 4 pp; the $c_n$ effect is larger at one station: the S5 root $c_n$ goes from +17.4 to −3.5 % (−20.9 pp), the other stations of S5 move by at most 4.9 pp. Point sampling is kept (the IEA runs of
  Section 3 use ring sampling).

## B.8 Experimental uncertainty, per-revolution histories and $c_n$ against the angle of attack

Long tables behind Tables 2.13, 2.4, 2.9 and 2.15 of Section 2 and the summary file `figures/phasevi/summary.json`, whose scalars the value blocks of the text read.

### B.8.1 Experimental uncertainty

**Records.** For each case the records are the files of the archive manifest (`manifest.csv`: `sequence`, `speed_mps`, `yaw_deg`, `repetition`) with the sequence, the wind speed and a yaw of 0°; a record whose measured yaw differs from zero by more than 0.5° is excluded. A case with four records lists the repetition numbers of two pairs: the second pair is the files whose names carry the negative-yaw marker with a yaw of 0°. The matrix cases use between <!-- BEGIN value:uncertainty/records/min_per_case|d -->1<!-- END value:uncertainty/records/min_per_case|d --> and <!-- BEGIN value:uncertainty/records/max_per_case|d -->4<!-- END value:uncertainty/records/max_per_case|d --> records (<!-- BEGIN value:uncertainty/records/files_total|d -->37<!-- END value:uncertainty/records/files_total|d --> files for <!-- BEGIN value:uncertainty/records/cases_with_records|d -->16<!-- END value:uncertainty/records/cases_with_records|d --> cases). Each record gives the mean of ROTPOW, EAEROTH and CN30–CN95 over the frames without the error flag; the repeatability is the sample standard deviation of the record means (file-to-file) when a case has two or more records, and the standard error of the mean of the per-revolution means, with an effective sample size from the autocorrelation, when it has one. It is expressed in percent of the experimental value retained for the comparison. The blockage term is the largest relative change of the AeroDyn BEM power and thrust for +1 % and +2 % inflow at fixed rotor speed (the *blockage method* column states whether the BEM or the $U^3$ / $U^2$ bound was used) and the window term is described in B.8.2; the combined term is the root-sum-square of the three.

<!-- BEGIN table:table_uncertainty_full -->
| seq | U [m/s] | records | repetitions | repeatability method | P repeatability [%] | T repeatability [%] | P blockage bound [%] | T blockage bound [%] | blockage method | P window [%] | T window [%] | P combined [%] | T combined [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S | 5 | 2 | 0,1 | file-to-file (n=2 files, sample standard deviation) | 0.63 | 0.04 | 7.74 | 4.63 | BEM-estimated blockage sensitivity | 0.04 | 0.02 | 7.77 | 4.63 |
| S | 6 | 2 | 0,1 | file-to-file (n=2 files, sample standard deviation) | 0.25 | 0.08 | 6.53 | 3.96 | BEM-estimated blockage sensitivity | 0.02 | 0.01 | 6.54 | 3.96 |
| S | 7 | 2 | 0,1 | file-to-file (n=2 files, sample standard deviation) | 0.36 | 0.17 | 4.19 | 2.43 | BEM-estimated blockage sensitivity | 0.01 | 0.00 | 4.21 | 2.44 |
| S | 8 | 2 | 0,1 | file-to-file (n=2 files, sample standard deviation) | 0.39 | 0.19 | 3.57 | 1.68 | BEM-estimated blockage sensitivity | 0.00 | 0.00 | 3.59 | 1.69 |
| S | 9 | 2 | 0,1 | file-to-file (n=2 files, sample standard deviation) | 0.02 | 0.01 | 2.73 | 1.26 | BEM-estimated blockage sensitivity | 0.00 | 0.00 | 2.73 | 1.26 |
| S | 10 | 2 | 0,1 | file-to-file (n=2 files, sample standard deviation) | 0.15 | 0.03 | 1.19 | 0.02 | BEM-estimated blockage sensitivity | 0.00 | 0.00 | 1.20 | 0.03 |
| S | 13 | 2 | 0,1 | file-to-file (n=2 files, sample standard deviation) | 0.72 | 0.32 | 4.53 | 0.83 | BEM-estimated blockage sensitivity | 0.00 | 0.00 | 4.59 | 0.89 |
| S | 15 | 2 | 0,1 | file-to-file (n=2 files, sample standard deviation) | 3.21 | 3.00 | 10.91 | 1.82 | BEM-estimated blockage sensitivity | 0.00 | 0.00 | 11.37 | 3.51 |
| S | 20 | 2 | 0,1 | file-to-file (n=2 files, sample standard deviation) | 0.39 | 1.51 | 9.22 | 3.73 | BEM-estimated blockage sensitivity | 0.00 | 0.00 | 9.23 | 4.03 |
| S | 25 | 1 | 1 | in-file SEM (per-revolution means, autocorrelation effective sample size) | 0.30 | 0.32 | 8.11 | 4.81 | BEM-estimated blockage sensitivity | 0.00 | 0.00 | 8.11 | 4.82 |
| H | 5 | 4 | 0,1,0,1 | file-to-file (n=4 files, sample standard deviation) | 1.20 | 1.20 | 7.74 | 4.63 | BEM-estimated blockage sensitivity | 0.04 | 0.02 | 7.83 | 4.78 |
| H | 6 | 2 | 0,1 | file-to-file (n=2 files, sample standard deviation) | 1.38 | 0.66 | 6.53 | 3.96 | BEM-estimated blockage sensitivity | 0.02 | 0.01 | 6.67 | 4.01 |
| H | 7 | 4 | 0,1,0,1 | file-to-file (n=4 files, sample standard deviation) | 1.63 | 0.79 | 4.19 | 2.43 | BEM-estimated blockage sensitivity | 0.01 | 0.00 | 4.50 | 2.56 |
| H | 8 | 2 | 0,1 | file-to-file (n=2 files, sample standard deviation) | 0.14 | 0.12 | 3.56 | 1.68 | BEM-estimated blockage sensitivity | 0.00 | 0.00 | 3.57 | 1.68 |
| H | 9 | 2 | 0,1 | file-to-file (n=2 files, sample standard deviation) | 0.19 | 0.17 | 2.74 | 1.26 | BEM-estimated blockage sensitivity | 0.00 | 0.00 | 2.75 | 1.27 |
| H | 10 | 4 | 0,1,0,1 | file-to-file (n=4 files, sample standard deviation) | 2.23 | 0.79 | 1.20 | 0.02 | BEM-estimated blockage sensitivity | 0.00 | 0.00 | 2.53 | 0.79 |
<!-- END table:table_uncertainty_full -->

*Table B.27. Terms of the experimental and window uncertainty by case (percent of the experimental value), records used and their repetition numbers in the archive. Source: `figures/phasevi/table_uncertainty_full.csv`.*

<!-- BEGIN table:table_uncertainty_cn -->
| seq | U [m/s] | records | c_n r/R 0.30 repeatability [%] | c_n r/R 0.47 repeatability [%] | c_n r/R 0.63 repeatability [%] | c_n r/R 0.80 repeatability [%] | c_n r/R 0.95 repeatability [%] |
|---|---|---|---|---|---|---|---|
| S | 5 | 2 | 0.07 | 0.19 | 0.02 | 0.00 | 0.03 |
| S | 6 | 2 | 0.71 | 0.18 | 0.20 | 0.10 | 0.09 |
| S | 7 | 2 | 0.09 | 0.13 | 0.16 | 0.08 | 0.16 |
| S | 8 | 2 | 0.52 | 0.28 | 0.36 | 0.17 | 0.27 |
| S | 9 | 2 | 0.05 | 0.12 | 0.01 | 0.04 | 0.00 |
| S | 10 | 2 | 0.33 | 0.03 | 0.21 | 0.01 | 0.14 |
| S | 13 | 2 | 1.46 | 0.37 | 0.81 | 0.92 | 0.07 |
| S | 15 | 2 | 0.13 | 0.33 | 1.97 | 15.95 | 1.72 |
| S | 20 | 2 | 0.26 | 0.37 | 0.30 | 11.53 | 3.48 |
| S | 25 | 1 | 0.42 | 0.31 | 0.30 | 1.75 | 0.79 |
| H | 5 | 4 | 1.80 | 1.16 | 0.76 | 0.94 | 4.31 |
| H | 6 | 2 | 0.61 | 0.86 | 0.13 | 0.29 | 0.21 |
| H | 7 | 4 | 1.71 | 1.64 | 1.13 | 1.89 | 2.66 |
| H | 8 | 2 | 0.30 | 0.25 | 0.15 | 0.10 | 0.16 |
| H | 9 | 2 | 0.18 | 0.11 | 0.04 | 0.07 | 0.02 |
| H | 10 | 4 | 0.31 | 0.44 | 0.41 | 0.30 | 0.10 |
<!-- END table:table_uncertainty_cn -->

*Table B.28. Repeatability of the measured $c_n$ at the five stations (percent of the retained $c_n$ value), same records. Source: `figures/phasevi/table_uncertainty_cn.csv`.*

### B.8.2 Per-revolution histories and window sensitivity

The per-revolution values are the means of the power coefficient and of the thrust coefficient (`cp` and `cd` of `turbine.csv`) over each revolution of the run histories, read in numerical time order from the cumulative azimuth; a revolution with fewer than half the median number of rows (a run that stopped inside it) is not counted. The production window (revolutions 12–20) is the mean of revolutions 13–20; the other windows keep the end at revolution 20 and move the start. $C_T$ in the first table is the thrust coefficient of `turbine.csv` (hub included), whereas the thrust of the comparison is the blade thrust; the relative changes are those of the coefficient.

<!-- BEGIN table:table_rev_history -->
| model | case | regime | revolutions | window | C_P range [%] | C_P scatter (sd) [%] | C_T range [%] | C_P drift, last revolution [%/rev] | range < 1 % |
|---|---|---|---|---|---|---|---|---|---|
| ALM | S5 | attached | 20 | 12..20 | 0.13 | 0.05 | 0.08 | -0.01 | yes |
| ALM | S6 | attached | 20 | 12..20 | 0.08 | 0.03 | 0.05 | -0.00 | yes |
| ALM | S7 | attached | 20 | 12..20 | 0.02 | 0.01 | 0.01 | -0.00 | yes |
| ALM | S8 | transitional | 20 | 12..20 | 0.01 | 0.00 | 0.00 | -0.00 | yes |
| ALM | S9 | transitional | 20 | 12..20 | 0.00 | 0.00 | 0.00 | -0.00 | yes |
| ALM | S10 | transitional | 20 | 12..20 | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ALM | S13 | stalled | 20 | 12..20 | 0.00 | 0.00 | 0.00 | -0.00 | yes |
| ALM | S15 | stalled | 20 | 12..20 | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ALM | S20 | stalled | 20 | 12..20 | 0.01 | 0.00 | 0.00 | -0.01 | yes |
| ALM | S25 | stalled | 20 | 12..20 | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ALM | H5 | attached | 20 | 12..20 | 0.13 | 0.05 | 0.08 | -0.01 | yes |
| ALM | H6 | attached | 20 | 12..20 | 0.08 | 0.03 | 0.05 | -0.00 | yes |
| ALM | H7 | attached | 20 | 12..20 | 0.02 | 0.01 | 0.01 | -0.00 | yes |
| ALM | H8 | transitional | 20 | 12..20 | 0.01 | 0.00 | 0.01 | -0.00 | yes |
| ALM | H9 | transitional | 20 | 12..20 | 0.00 | 0.00 | 0.00 | -0.00 | yes |
| ALM | H10 | transitional | 20 | 12..20 | 0.00 | 0.00 | 0.00 | -0.00 | yes |
| ASM | S5 | attached | 20 | 12..20 | 0.13 | 0.05 | 0.08 | -0.01 | yes |
| ASM | S6 | attached | 20 | 12..20 | 0.07 | 0.03 | 0.05 | -0.00 | yes |
| ASM | S7 | attached | 20 | 12..20 | 0.02 | 0.01 | 0.01 | -0.00 | yes |
| ASM | S8 | transitional | 20 | 12..20 | 0.01 | 0.00 | 0.00 | 0.00 | yes |
| ASM | S9 | transitional | 20 | 12..20 | 0.00 | 0.00 | 0.00 | -0.00 | yes |
| ASM | S10 | transitional | 20 | 12..20 | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ASM | S13 | stalled | 20 | 12..20 | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ASM | S15 | stalled | 20 | 12..20 | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ASM | S20 | stalled | 20 | 12..20 | 0.01 | 0.00 | 0.00 | -0.01 | yes |
| ASM | S25 | stalled | 20 | 12..20 | 0.00 | 0.00 | 0.00 | 0.00 | yes |
| ASM | H5 | attached | 20 | 12..20 | 0.13 | 0.05 | 0.08 | -0.01 | yes |
| ASM | H6 | attached | 20 | 12..20 | 0.07 | 0.03 | 0.05 | -0.00 | yes |
| ASM | H7 | attached | 20 | 12..20 | 0.02 | 0.01 | 0.01 | -0.00 | yes |
| ASM | H8 | transitional | 20 | 12..20 | 0.01 | 0.00 | 0.00 | 0.00 | yes |
| ASM | H9 | transitional | 20 | 12..20 | 0.00 | 0.00 | 0.00 | -0.00 | yes |
| ASM | H10 | transitional | 20 | 12..20 | 0.00 | 0.00 | 0.00 | -0.00 | yes |
<!-- END table:table_rev_history -->

*Table B.29. Per-revolution history of every production run: complete revolutions, window, range ((max − min)/mean) and standard deviation of the per-revolution $C_P$ in the window, range of $C_T$, and the change of $C_P$ at the last revolution; the last column marks runs whose power and thrust ranges are below the 1 % settling criterion. Source: `figures/phasevi/table_rev_history.csv`.*

<!-- BEGIN table:table_window_sensitivity -->
| model | case | regime | dP, 8..20 [%] | dP, 10..20 [%] | dP, 14..20 [%] | dP, 16..20 [%] | dP, 4..12 [%] | dT, 8..20 [%] | dT, 10..20 [%] | dT, 14..20 [%] | dT, 16..20 [%] | dT, 4..12 [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALM | S5 | attached | +0.09 | +0.03 | -0.02 | -0.04 | +0.81 | +0.06 | +0.02 | -0.01 | -0.02 | +0.49 |
| ALM | S6 | attached | +0.05 | +0.02 | -0.01 | -0.02 | +0.51 | +0.03 | +0.01 | -0.01 | -0.01 | +0.31 |
| ALM | S7 | attached | +0.02 | +0.01 | -0.00 | -0.01 | +0.19 | +0.01 | +0.00 | -0.00 | -0.00 | +0.11 |
| ALM | S8 | transitional | +0.01 | +0.00 | -0.00 | -0.00 | +0.07 | +0.00 | +0.00 | -0.00 | -0.00 | +0.04 |
| ALM | S9 | transitional | +0.00 | +0.00 | -0.00 | -0.00 | +0.03 | +0.00 | +0.00 | -0.00 | -0.00 | +0.01 |
| ALM | S10 | transitional | -0.00 | -0.00 | -0.00 | -0.00 | -0.01 | +0.00 | -0.00 | -0.00 | -0.00 | +0.00 |
| ALM | S13 | stalled | -0.00 | -0.00 | -0.00 | -0.00 | -0.00 | -0.00 | -0.00 | +0.00 | +0.00 | +0.00 |
| ALM | S15 | stalled | +0.00 | -0.00 | -0.00 | +0.00 | -0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| ALM | S20 | stalled | -0.00 | -0.00 | +0.00 | -0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| ALM | S25 | stalled | -0.00 | +0.00 | +0.00 | -0.00 | +0.00 | -0.00 | -0.00 | -0.00 | -0.00 | +0.00 |
| ALM | H5 | attached | +0.09 | +0.03 | -0.02 | -0.04 | +0.81 | +0.06 | +0.02 | -0.01 | -0.02 | +0.49 |
| ALM | H6 | attached | +0.05 | +0.02 | -0.01 | -0.02 | +0.51 | +0.03 | +0.01 | -0.01 | -0.01 | +0.31 |
| ALM | H7 | attached | +0.02 | +0.01 | -0.00 | -0.01 | +0.19 | +0.01 | +0.00 | -0.00 | -0.00 | +0.11 |
| ALM | H8 | transitional | +0.01 | +0.00 | -0.00 | -0.00 | +0.07 | +0.00 | +0.00 | -0.00 | -0.00 | +0.04 |
| ALM | H9 | transitional | +0.00 | +0.00 | -0.00 | -0.00 | +0.03 | +0.00 | +0.00 | -0.00 | -0.00 | +0.01 |
| ALM | H10 | transitional | -0.00 | -0.00 | +0.00 | -0.00 | -0.01 | +0.00 | +0.00 | -0.00 | -0.00 | +0.00 |
| ASM | S5 | attached | +0.09 | +0.03 | -0.02 | -0.04 | +0.81 | +0.06 | +0.02 | -0.01 | -0.02 | +0.49 |
| ASM | S6 | attached | +0.05 | +0.02 | -0.01 | -0.02 | +0.51 | +0.03 | +0.01 | -0.01 | -0.01 | +0.31 |
| ASM | S7 | attached | +0.02 | +0.01 | -0.00 | -0.01 | +0.19 | +0.01 | +0.00 | -0.00 | -0.00 | +0.11 |
| ASM | S8 | transitional | +0.01 | +0.00 | -0.00 | -0.00 | +0.08 | +0.00 | +0.00 | -0.00 | -0.00 | +0.04 |
| ASM | S9 | transitional | +0.00 | +0.00 | -0.00 | -0.00 | +0.03 | +0.00 | +0.00 | -0.00 | -0.00 | +0.01 |
| ASM | S10 | transitional | -0.00 | -0.00 | +0.00 | +0.00 | -0.01 | +0.00 | -0.00 | +0.00 | +0.00 | +0.00 |
| ASM | S13 | stalled | -0.00 | +0.00 | -0.00 | -0.00 | -0.00 | -0.00 | -0.00 | -0.00 | -0.00 | +0.00 |
| ASM | S15 | stalled | +0.00 | -0.00 | -0.00 | +0.00 | -0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| ASM | S20 | stalled | -0.00 | -0.00 | +0.00 | -0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| ASM | S25 | stalled | -0.00 | +0.00 | +0.00 | -0.00 | +0.00 | -0.00 | -0.00 | -0.00 | -0.00 | +0.00 |
| ASM | H5 | attached | +0.09 | +0.03 | -0.02 | -0.04 | +0.81 | +0.06 | +0.02 | -0.01 | -0.02 | +0.49 |
| ASM | H6 | attached | +0.05 | +0.02 | -0.01 | -0.02 | +0.51 | +0.03 | +0.01 | -0.01 | -0.01 | +0.31 |
| ASM | H7 | attached | +0.02 | +0.01 | -0.00 | -0.01 | +0.19 | +0.01 | +0.00 | -0.00 | -0.00 | +0.11 |
| ASM | H8 | transitional | +0.01 | +0.00 | -0.00 | -0.00 | +0.08 | +0.00 | +0.00 | -0.00 | -0.00 | +0.04 |
| ASM | H9 | transitional | +0.00 | +0.00 | -0.00 | -0.00 | +0.03 | +0.00 | +0.00 | -0.00 | -0.00 | +0.01 |
| ASM | H10 | transitional | -0.00 | -0.00 | +0.00 | +0.00 | -0.01 | +0.00 | +0.00 | -0.00 | -0.00 | +0.00 |
<!-- END table:table_window_sensitivity -->

*Table B.30. Change of the mean power (dP) and thrust (dT) coefficient for each alternative window relative to the production window 12..20 (percent). Source: `figures/phasevi/table_window_sensitivity.csv`.*

### B.8.3 $c_n$ error against the element angle of attack

The long table `figures/phasevi/table_alpha_cn_long.csv` holds, for every ALM case and station, the window-mean element angle of attack, the $c_n$ error and whether it is within the band; the angle is interpolated to the station from the two elements that bracket it, as the comparison does for $c_n$.

<!-- BEGIN table:table_alpha_bins -->
| alpha bin [deg] | points | within band | share within band [%] | median \|dc_n\| [%] | max \|dc_n\| [%] |
|---|---|---|---|---|---|
| 0-6 | 22 | 16 | 72.7 | 7.0 | 15.7 |
| 6-8 | 8 | 8 | 100.0 | 3.0 | 9.0 |
| 8-10 | 12 | 11 | 91.7 | 2.4 | 11.4 |
| 10-14 | 13 | 5 | 38.5 | 12.6 | 21.0 |
| 14-20 | 8 | 2 | 25.0 | 24.0 | 42.5 |
| >= 20 | 17 | 5 | 29.4 | 20.6 | 58.7 |
<!-- END table:table_alpha_bins -->

*Table B.31. $c_n$ errors of the five stations pooled by element angle of attack (lower bound included): points, points within ±10 %, their share and the median and maximum absolute error. Source: `figures/phasevi/table_alpha_bins.csv`.*
