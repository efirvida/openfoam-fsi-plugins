# Apéndice B. Phase VI: procedencia, datos, tablas largas e historial de versiones del modelo

Apéndice de la Sección 2 (`02-phasevi-validation.md`). Aquí está todo lo que el cuerpo de la Sección 2 sacó para mantener breve el
argumento: procedencia y reproducción (B.1), datos leídos y perdidos (B.2), fuentes del montaje y condiciones de operación (B.3),
las tablas largas de cargas y la fuerza tangencial (B.4), el material a lo largo de la cuerda (B.5), el momento de flapeo en la
raíz y el ángulo de la sonda (B.6), y el historial de versiones del modelo con las ablaciones de v1.2 (B.7). Alcance: ALM y ASM sin
malla, definición de producción (v1.4), matriz de 20 revoluciones. La superficie actuadora con malla (ASM-mesh) se descartó el
2026-11-24 y no se ejecuta ni se reporta.

## B.1 Procedencia y reproducción

Toda tabla y figura generada de la Sección 2 y de este apéndice la escribe
`turbinesFoam/validation/phaseVI/scripts/reportPhaseVI.py` a partir de salidas de ejecución conservadas, nunca a partir de
directorios de caso brutos. Los bloques de tabla delimitados por los comentarios HTML `BEGIN table:NAME` y `END table:NAME` se
refrescan en el lugar con `--update-section`, que se da una vez por archivo (el cuerpo y este apéndice); `figures/phasevi/NAME.csv`
contiene los valores sin redondear y `figures/phasevi/manifest.md` enumera cada conjunto de datos leído, todo conjunto de datos
ausente, los archivos escritos por la ejecución y el título de cada figura. Pruebas (fixtures sintéticos):

```sh
python3 -m pytest turbinesFoam/tests/reportPhaseVI -q
```

Regeneración (desde la raíz del repositorio del worktree del informe; `<main checkout>` es el checkout que contiene las salidas
de ejecución no versionadas):

```sh
python3 turbinesFoam/validation/phaseVI/scripts/reportPhaseVI.py \
    --data-root <main checkout>/turbinesFoam/validation/phaseVI/runs \
    --out docs/validation-report/figures/phasevi \
    --update-section docs/validation-report/02-phasevi-validation.md \
    --update-section docs/validation-report/appendix-b-phasevi.md \
    --strict
```

Una segunda ejecución da los mismos bytes. Fuente de cada tabla y figura generada (rutas relativas a la raíz de datos `runs/`, al
directorio versionado `analysis/` o al archivo del experimento):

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
| table_stall | figures/phasevi/table_stall.csv | runs/analysis-extension-m20-r20/phasevi-*/{turbine,spanwise}_comparison.csv; runs/analysis-extension-m20-r20-asm (same files) |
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

*Tabla B.1. Tablas y figuras generadas con sus archivos y fuentes.*

Registros del proyecto detrás de las afirmaciones de la Sección 2 (rutas del repositorio):

| afirmación | registro |
|---|---|
| criterio de ±10 %, su justificación, las bandas más anchas para el empuje y la estación de raíz (12 de octubre de 2026) | `odd/tasks/validation-model-definition.md`, sección "Pre-registered bands" |
| bloqueo del túnel inferior a 2 % en velocidad; herramienta de incertidumbre (repetibilidad, ventana, bloqueo) | `odd/tasks/validation-evidence-register.md`; `turbinesFoam/validation/phaseVI/scripts/quantifyUncertainty.py` |
| definición de registro de la configuración de producción (adoptada el 2026-11-11) | `odd/tasks/validation-model-definition-v1-4-record.md` |
| definición v1.3 (referencia de pitch, punta D&S, polar de resistencia total) | `odd/tasks/validation-model-definition-v1-3-record.md`; definiciones anteriores v1.0, v1.1: `odd/tasks/validation-model-definition.md` |
| matriz de 20 revoluciones, comprobación de física del ALM frente al ASM, fallos de arranque | `odd/tasks/phasevi-20rev-matrix.md` (entradas de registro L4, L6, L9, L11) |
| estudio del ancho de proyección | `odd/tasks/p1-4-asm-epsilon-sensitivity.md` |
| deposición del ASM a lo largo de la cuerda | `odd/tasks/asm-chordwise-pressure.md` (entradas de registro L10, L15, L17) |
| conjunto de entradas del BEM y versión de OpenFAST de registro | `turbinesFoam/validation/phaseVI/analysis/aerodyn-verification/README.md` (OpenFAST v5.0.0, instalación verificada con la suite r-test) |
| canales del experimento, extracción, archivo | `turbinesFoam/validation/phaseVI/data/experiment/PROVENANCE.md`, `.../uae6-archive/CATALOG.md`; verificación cruzada del informe `turbinesFoam/validation/phaseVI/campaign-results/NREL-TP-500-29955-crosscheck.md` |
| radio de galga del flapeo en la raíz (0.5083 m, supuesto: la unión de la raíz de la pala; no documentado en las tablas del experimento) | `runs/analysis-extension-m20-r20/root-H*/root_moment_comparison.csv` |

Las 32 ejecuciones de producción comparten una instantánea de biblioteca (`runs/lib-m20-c542af8`), una malla y las mismas
entradas salvo la velocidad del viento, la TSR y la secuencia; dos comprobaciones independientes (`compareMatrixPhysics.py` y un
verificador independiente) no hallaron diferencias de física entre los casos ALM y ASM de cada celda. El script de comparación del
cuerpo es `comparePhaseVI.py`; sus definiciones están en §2.2.4 y el `metrics.json` de cada caso las registra.

## B.2 Conjuntos de datos leídos, datos perdidos y etiquetas de ejecución

| conjunto de datos | función |
|---|---|
| `runs/analysis-extension-m20-r20/` (`phasevi-*`, `chordwise-*`, `root-H*`, `probe-H*.md`, `summary.txt`) | matriz ALM de producción (revoluciones 12–20) |
| `runs/analysis-extension-m20-r20-asm/` (misma estructura) | matriz ASM de producción |
| `runs/analysis-extension/` | ventana anterior (revoluciones 4–12) y brazos en pérdida de v1.3 |
| `runs/ab-results-20261022/` | ejecuciones y ablaciones de v1.2 |
| `runs/t16t17-20261111/`, `runs/v13-matrix-compare/` | ejecuciones pareadas de v1.3 y v1.4 (revoluciones 4–12) |
| `runs/alm-U7-coarse-seqS-…-m20-r20/` (`system/`, `0/`, `constant/`, `run.json`), `runs/mesh-coarse/` | valores del montaje (Tabla 2.4) |
| `analysis/aerodyn-verification/s_curve.csv` | curva S del BEM de AeroDyn |
| `analysis/asm-v14-cpshape/` | deposición del ASM a lo largo de la cuerda |
| `analysis/p14/` | estudio temprano del ancho de proyección |
| `data/experiment/uae6-archive/sequence_{S,H}_performance.csv` | condiciones de operación medidas |

*Tabla B.2. Conjuntos de datos leídos.*

**Perdidos o no usados.** La limpieza de disco del 2026-11-17 eliminó los directorios de procesadores y de tiempos de las
ejecuciones sustituidas, de modo que no pudo usarse ningún dato de campo (`postProcessing`, fuerzas, historias de elementos) más
allá de las salidas de comparación conservadas; las historias temporales de las revoluciones y las curvas de deriva por
revolución no se grafican, por tanto. Las secuencias de pitch (I/T/U/J), el factorial `runs/tip-pitch-2x2-20261023` (pitch × polar,
documentado en el registro de v1.3) y las ejecuciones de la definición v1.1 no se vuelven a tabular; las salidas de la escalera
numérica (D/32, D/48, paso de tiempo) y la incertidumbre experimental cuantificada no están entre los datos conservados usados aquí.
Las salidas de ASM-mesh existen en la raíz de datos y deliberadamente no se leen. Tres de las 32 ejecuciones de producción (ALM H7,
ASM S9, ASM S20) fallaron en el arranque el 2026-11-17 por una condición de carrera en el directorio de malla compartido y se
reenviaron sin cambios; todas terminaron.

| etiqueta en el cuerpo | nombre en los datos |
|---|---|
| matriz de producción, ALM / ASM | `analysis-extension-m20-r20`, `analysis-extension-m20-r20-asm`; directorios de ejecución `alm-U<speed>-coarse-seq<S\|H>-var-tip-pitch-dag-sorensen-total-neartip-m20-r20` (y `asm-…`) |
| ventana anterior, revoluciones 4–12 | `analysis-extension` |
| ejecuciones y ablaciones de v1.2 | `ab-results-20261022` (`S-U5-v12`, `S-U6-v12-w16-24`, …; etiquetas de ablación `ch-ra`, `du-selig-ra`, `dag-sorensen-tip`, `shen-tip`, `ring-sampling`) |
| ejecuciones pareadas v1.3, v1.4 | `t16t17-20261111` (`S-U5-v13`, `S-U5-neartip`, …), `v13-matrix-compare` |
| estudio del ancho de proyección | `analysis/p14` (`alm-hubfix`, `asm-mf0p5`, `asm-mf1`, `asm-mf2`, `asm-mf4`) |
| ejecuciones de deposición del ASM | `analysis/asm-v14-cpshape` (`H7-uniform`, `H7-cpshape`, `H7-cpshape-nc10`) |

*Tabla B.3. Correspondencia etiqueta ↔ nombre de ejecución (Phase VI).*

## B.3 Fuentes del montaje y condiciones de operación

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

*Tabla B.4. Montaje numérico del caso de producción con la fuente de cada valor (la Tabla 2.4 del cuerpo sin la columna de fuente).*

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

*Tabla B.5. Condiciones de operación y cargas medidas de la turbina en los puntos simulados (TSR = rpm·2πR/(60 U); densidad a partir de
la presión barométrica y la temperatura de cada registro, gas ideal). Potencia en kW, torque en el eje en N m, empuje en N.*

## B.4 Cargas integradas y cargas a lo largo de la envergadura: tablas largas

### B.4.1 Cargas integradas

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

*Tabla B.6. Potencia, torque y empuje de pala, experimento, ALM y ASM, con errores en porcentaje (`*`: fuera de ±10 %). La potencia y el
torque tienen errores relativos idénticos ($Q=P/\Omega$).*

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

*Tabla B.7. Casos dentro de ±10 %, ALM y ASM, por grupo y magnitud. La última fila es la comprobación cruzada con la herramienta de
resumen del proyecto (`summarizeExtension.py`, salida `runs/analysis-extension-m20-r20/summary.txt`).*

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

*Tabla B.8. Error medio con signo, error medio absoluto y error absoluto máximo por rango de velocidad, modelo y magnitud (S y H juntos;
solo S en pérdida).*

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

*Tabla B.9. Diferencia absoluta ASM − ALM por caso, en puntos porcentuales.*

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

*Tabla B.10. Error de potencia y de empuje del BEM de AeroDyn a las 21 velocidades de S, con el ALM y el ASM en los puntos de la matriz
(entradas del BEM: geometría de referencia de pitch en la punta, punta de Glauert activada, sin corrección de punta cercana; no son
las entradas de producción).*

<!-- BEGIN table:table_stall_full -->
| case | dP ALM [%] | dQ ALM [%] | dT ALM [%] | dP ASM [%] | dc_n 0.30 [%] | dc_n 0.47 [%] | dc_n 0.63 [%] | dc_n 0.80 [%] | dc_n 0.95 [%] | dP v1.3 (rev 4..12) [%] |
|---|---|---|---|---|---|---|---|---|---|---|
| S13 | -30.6 | -30.6 | -23.7 | -30.2 | -57.0 | -28.6 | -30.0 | -9.4 | +2.3 | -23.5 |
| S15 | -68.3 | -68.3 | -27.4 | -68.1 | -53.4 | -20.6 | -29.3 | -20.3 | +0.5 | -56.0 |
| S20 | -85.8 | -85.8 | -19.7 | -85.7 | -42.8 | -10.3 | -3.0 | -9.4 | +6.8 | -72.9 |
| S25 | -64.8 | -64.8 | -11.0 | -64.4 | -32.6 | -2.3 | +10.7 | +5.7 | +58.7 | -50.2 |
<!-- END table:table_stall_full -->

*Tabla B.11. Casos en pérdida: potencia, torque y empuje del ALM, potencia del ASM, errores de $c_n$ y error de potencia de v1.3
(revoluciones 4–12), porcentaje.*

### B.4.2 $c_n$ seccional (secuencia H) y $c_t$

![c_n a lo largo de la envergadura, secuencia H](../figures/phasevi/fig_spanwise_cn_H.png)

*Figura B.1. $c_n$ a lo largo de la pala, secuencia H, 5–10 m/s (gris: ±10 % de la medición). Conclusión: la secuencia H repite el patrón de
la secuencia S: estaciones externas sobre la medición, estaciones internas que se separan de ella con la velocidad del viento.*

El coeficiente tangencial $c_t$ es la diferencia de dos proyecciones grandes de sustentación y resistencia y es cercano a cero donde
el flujo se separa, de modo que un error porcentual carece de sentido allí (supera ±1000 % en algunas estaciones en pérdida). La
tabla da la diferencia absoluta simulación − experimento con el valor medido entre corchetes; los errores porcentuales están en el
archivo CSV.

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

*Tabla B.12. Diferencia de $c_t$ (simulación − experimento) y $c_t$ medido entre corchetes.*

![c_t a lo largo de la envergadura, secuencia S](../figures/phasevi/fig_spanwise_ct_S.png)

*Figura B.2. $c_t$ a lo largo de la pala, secuencia S. Conclusión: $c_t$ se reproduce a 5–7 m/s y diverge en la parte interna desde 10 m/s,
donde el $c_t$ medido casi se anula.*

![c_t a lo largo de la envergadura, secuencia H](../figures/phasevi/fig_spanwise_ct_H.png)

*Figura B.3. $c_t$ a lo largo de la pala, secuencia H.*

A 5–7 m/s $c_t$ se reproduce con una diferencia de 0.013 en términos absolutos en todas las estaciones (de 0.007 desde r/R 0.47 hacia
afuera); no es un criterio, pues la banda porcentual se aplica al torque integrado.

## B.5 Presión a lo largo de la cuerda: material adicional

### B.5.1 Estadísticas por caso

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

*Tabla B.13. RMS de $\Delta C_p$ en las tomas (extradós, intradós), error absoluto del centro de presión $x_{cp}/c$ y del pico de
succión, por caso, sobre todas las estaciones y sobre las estaciones dentro de validez.*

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

*Tabla B.14. Ángulo de ataque del elemento en las estaciones (grados); las estaciones con α por encima de 14° quedan fuera de la validez
de la tabla de XFOIL.*

![RMS del error de Cp a lo largo de la cuerda frente a la velocidad](../figures/phasevi/fig_chordwise_rms.png)

*Figura B.4. RMS $\Delta C_p$ frente a la velocidad del viento por estación; los marcadores huecos son estaciones con α > 14°. Conclusión:
el error crece con la velocidad del viento en las estaciones internas y se mantiene por debajo de cerca de 0.25 en las externas.*

### B.5.2 Otras reconstrucciones

![Cp a lo largo de la cuerda en S5](../figures/phasevi/fig_chordwise_S5.png)

*Figura B.5. S 5 m/s (ángulo de ataque bajo, 2.3–3.7°).*

![Cp a lo largo de la cuerda en H7](../figures/phasevi/fig_chordwise_H7.png)

*Figura B.6. H 7 m/s.*

![Cp a lo largo de la cuerda en S9](../figures/phasevi/fig_chordwise_S9.png)

*Figura B.7. S 9 m/s: la estación r/R 0.30 (α = 15.7°) ya está fuera de la validez de la tabla.*

### B.5.3 Presión del ASM a lo largo de la cuerda (opcional, experimental)

El ASM de producción deposita una carga uniforme sobre sus franjas, de modo que da el mismo $C_p$ reconstruido que el ALM y ninguna
presión propia a lo largo de la cuerda; las estadísticas de las 12 comparaciones del ASM a lo largo de la cuerda difieren de las del
ALM en 0.011 como máximo:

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

*Tabla B.15. Mayor diferencia ASM − ALM de las estadísticas de reconstrucción a lo largo de la cuerda sobre los 12 casos adheridos y
transicionales.*

Una extensión opcional (`chordwisePressure`) deposita en las franjas la forma de presión tabulada de la S809. El experimento H7
conservado (revoluciones 4–12) da:

<!-- BEGIN table:table_asm_deposition -->
| ASM H7 run (rev 4..12) | dP [%] | RMS dCp r/R 0.30 | RMS dCp r/R 0.47 | RMS dCp r/R 0.63 | RMS dCp r/R 0.80 | RMS dCp r/R 0.95 | mean RMS dCp | mean \|xcp err\| |
|---|---|---|---|---|---|---|---|---|
| uniform split, nChordwise 5 | -1.76 | 1.12 | 1.27 | 1.14 | 1.01 | 0.79 | 1.07 | 0.218 |
| deposited shape, nChordwise 5 | -5.49 | 0.63 | 0.71 | 0.65 | 0.58 | 0.47 | 0.61 | 0.025 |
| deposited shape, nChordwise 10 | -5.65 | 0.65 | 0.70 | 0.63 | 0.56 | 0.44 | 0.60 | 0.016 |
<!-- END table:table_asm_deposition -->

*Tabla B.16. Cargas por franja del ASM en H7: error de potencia y RMS de la diferencia de carga por franja
$\Delta C_p=C_{p,\mathrm{lower}}-C_{p,\mathrm{upper}}$ frente a las tomas (análisis `asm-v14-cpshape`; registros en B.1).*

![Carga del ASM depositada a lo largo de la cuerda](../figures/phasevi/fig_asm_deposition_H7.png)

*Figura B.8. Cargas por franja del ASM en H7: reparto uniforme (gris), forma tabulada depositada (rojo) y tomas (marcadores). Conclusión:
la forma depositada sigue a las tomas mucho mejor que el reparto uniforme, al precio del error de potencia de la Tabla B.16.*

La forma depositada reduce aproximadamente a la mitad el RMS de la carga por franja (1.07 → 0.61) y baja el error medio del centro
de presión de 0.218 a 0.025 cuerdas, pero reduce el ángulo de ataque muestreado (el centroide de la fuerza se adelanta mientras el
muestreo permanece a media cuerda) y el error de potencia pasa de −1.76 % a −5.49 %; duplicar las franjas a diez no reduce el RMS
(0.60), lo que muestra que el residuo es la forma de la tabla 2-D y no el número de franjas. Un desplazamiento de muestreo
compensador restituye la potencia (otra ejecución del mismo estudio, −1.88 %) pero no forma parte de la tabla conservada. La
extensión **no forma parte de la definición de producción** y se reporta solo para documentar el límite del ASM actual.

## B.6 Momento de flapeo en la raíz y ángulo de flujo de la sonda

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

*Tabla B.17. Momento flector de flapeo en la raíz de la pala 1 de la secuencia H frente a EAERORFB; radio de galga de 0.5083 m supuesto
(unión de la raíz de la pala; no documentado en las tablas del experimento).*

![Momento de flapeo en la raíz](../figures/phasevi/fig_root_flap.png)

*Figura B.9. Momento de flapeo en la raíz y su error. Conclusión: el momento simulado está por debajo del medido a toda velocidad, con los
mayores déficits a 5 m/s y a 9–10 m/s.*

![Ángulo de flujo de la sonda](../figures/phasevi/fig_probe_angle.png)

*Figura B.10. Ángulo de flujo de la sonda y ángulo de ataque del elemento del ALM, secuencia H. Conclusión: la sonda lee un ángulo mayor
que el del elemento en todas las estaciones, y r/R 0.51 lee anómalamente alto (Tabla 2.19).*

## B.7 Historial de versiones del modelo y las ablaciones de v1.2

Los datos conservados comienzan con v1.2; las definiciones v1.0 y v1.1 y sus resultados están sustituidos (registros en B.1). Las
definiciones conservadas difieren así:

| versión | referencia de pitch | tratamiento de punta | polar | otros |
|---|---|---|---|---|
| v1.2 (2026-10-17) | pitch añadido en la estación de torsión cero (pala 1.8° demasiado cerca de la pérdida) | pérdida de punta de Glauert, D&S desactivada | OSU Re = 10^6, solo resistencia de presión | muestreo puntual en el elemento |
| v1.3 (2026-10-27) | cuerda de punta [Hand2001] | D&S activada, punta de Glauert desactivada [DagSorensen2020] | OSU Re = 10^6, resistencia total | – |
| v1.4 (2026-11-11) = producción | cuerda de punta | v1.3 más $F_{C_l}$ de curvatura virtual de punta cercana [Trigaux2024] | resistencia total | – |

*Tabla B.18. Definiciones del modelo conservadas en los datos.*

La comparación usa las ejecuciones que aún se conservan; las ventanas difieren entre columnas (v1.2 S5 y S6 revoluciones 16–24, las
demás 4–12, v1.4 de producción 12–20; Tabla B.23). S5 y S6 de v1.3 y de v1.4 (revoluciones 4–12) llevan la bandera de deriva.

![Evolución por versión del modelo](../figures/phasevi/fig_version_evolution.png)

*Figura B.11. Error de potencia, de empuje y de $c_n$ en la punta de v1.2, v1.3, v1.4 (revoluciones 4–12) y v1.4 (revoluciones 12–20).
Conclusión: el mayor cambio individual es v1.2 → v1.3 a 5–6 m/s (referencia de pitch); v1.3 → v1.4 elimina la sobrecarga de punta.*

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

*Tabla B.19. Error de potencia por versión.*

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

*Tabla B.20. Error de empuje por versión.*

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

*Tabla B.21. Error de $c_n$ en la punta (r/R 0.95) por versión.*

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

*Tabla B.22. Error de $c_n$ en la raíz (r/R 0.30) por versión.*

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

*Tabla B.23. Ventana de promediado (revoluciones) de cada celda de versión.*

![Error de potencia en pérdida v1.3 frente a v1.4](../figures/phasevi/fig_version_stall.png)

*Figura B.12. Error de potencia en pérdida de v1.3 y v1.4 (revoluciones 4–12). Conclusión: la corrección de punta cercana reduce la
potencia en pérdida en cerca de 7–14 pp.*

Observaciones (Tablas B.19–B.23):

1. **v1.2 → v1.3 elimina los defectos estructurales.** El exceso de potencia a 5–6 m/s (S5 +26.5 %, S6 +13.5 %) desaparece (−0.8,
   +1.7 %) y el exceso de empuje (+15.7, +13.2 %) también; el déficit de potencia en S8 baja de −19.9 % a −7.8 %. El registro de
   v1.3 atribuye el exceso a baja velocidad a la referencia de pitch y no a la polar de resistencia, porque la pala estaba montada
   1.8° hacia la pérdida en v1.2. El $c_n$ de punta pasa de subpredicción (−12 a −31 % a 7–8 m/s) a sobrepredicción (+23 a +26 %):
   con el pitch correcto, la corrección de punta D&S, que restituye la pérdida de velocidad inducida de la proyección gaussiana
   [DagSorensen2020], sobrecarga la punta.
2. **v1.3 → v1.4** ($F_{C_l}$) elimina esa sobrecarga de punta: $c_n$ de punta +23.5 → +5.6 % en H7, +25.4 → +5.9 % en S8, +24.2 →
   +2.9 % en S10, con las estaciones internas sin cambios dentro de 0.2 pp. El costo es una reducción de potencia de 2–3 pp (H7 +0.6
   → −1.7 %, S8 −7.8 → −10.4 %, lo que saca a S8 de la banda) y, en pérdida, de cerca de 7–14 pp (S15 −56.0 → −67.8 %), porque la
   corrección es un factor fijo de la sustentación derivado para flujo adherido [Trigaux2024]. v1.4 es la mejor representación de la
   **distribución de carga** y algo peor en potencia integrada; la adopción está documentada en el registro de v1.4 (B.1).
3. **Efecto de la ventana.** v1.4 en las revoluciones 4–12 y 12–20 difiere en 0.3–1.7 pp en potencia (Tabla B.19 y Tabla 2.6); las
   conclusiones no dependen de la ventana y se usa la ventana asentada.

### Ablaciones de la base v1.2 (punta, aumento rotacional, muestreo)

El banco A/B del 2026-10-22 (S5, S7, S8, H7, base v1.2, revoluciones 4–12 salvo S5 en 16–24) varió un elemento del modelo a la vez:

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

*Tabla B.24. Variantes A/B sobre la base v1.2: `ch-ra` aumento rotacional de Chaviaropoulos–Hansen [ChaviaropoulosHansen2000] y
`du-selig-ra` de Du–Selig [DuSelig1998], `dag-sorensen-tip` [DagSorensen2020], `shen-tip` [Shen2005], `ring-sampling` (muestreo de
velocidad en un anillo de 16 puntos).*

![Ablaciones sobre la base v1.2](../figures/phasevi/fig_ablation_v12.png)

*Figura B.13. Error de potencia y de $c_n$ en la punta de las variantes. Conclusión: el factor de punta de Shen sobrecarga la punta
entre +22 y +52 %, y el aumento rotacional ayuda a S8 en pérdida pero sobrecarga la raíz en flujo adherido.*

- El **factor de punta de Shen** [Shen2005] eleva el $c_n$ de punta en r/R 0.95 a +22.5 % (S8), +41.1 % (H7), +44.2 % (S7) y
  +51.5 % (S5) y la potencia a +11.6 % en H7; no se adoptó.
- El **aumento rotacional** (Du–Selig, Chaviaropoulos–Hansen) mejora el caso S8 en pérdida (potencia −19.9 % → −12.1 / −11.0 %,
  empuje −12.7 % → −6.2 / +0.6 %, $c_n$ en r/R 0.47 −16.9 % → −6.0 / +2.4 %) pero sobrecarga la raíz en flujo adherido ($c_n$ en
  r/R 0.30, H7: +13.0 % → +26.0 / +29.8 %; potencia +1.8 / +1.1 %). La definición de producción lo mantiene desactivado porque
  sus constantes requerirían un ajuste por perfil (decisión 1 del registro de la definición del modelo, B.1).
- El **muestreo en anillo** cambia la potencia de H7 en +1.8 pp y los otros casos en menos de 4 pp; se mantiene el muestreo puntual
  (las ejecuciones IEA de la Sección 3 usan muestreo en anillo).
