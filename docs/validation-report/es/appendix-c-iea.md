# Apéndice C. IEA 15 MW, 22 MW y 3.4 MW: procedencia, datos, tablas completas y discusión del radio

Apéndice de la Sección 3 (`03-iea-numerical.md`). Aquí está todo lo que el cuerpo de la Sección 3 sacó para mantener breve el argumento: procedencia y reproducción (C.1), datos leídos y perdidos (C.2), las tablas completas a nivel de rotor y de malla (C.3), las tablas de pala, mapeo de elementos y polares (C.4), la discusión del radio (C.5), el detalle a lo largo de la envergadura (C.6), la comprobación del almacén de referencia de OLAF (C.7), la tabla por bandas de IEA-22 (C.8) y los casos multigeometría v1.4 de los rotores IEA 3.4, 15 y 22 MW: datos, referencias y convergencia (C.9). Las claves de referencia están definidas en [references.md](references.md).

## C.1 Procedencia y reproducción

Toda tabla y figura generada de la Sección 3 y de este apéndice la escribe `turbinesFoam/validation/iea15mw/scripts/report_iea.py` (pruebas: `turbinesFoam/tests/reportIEA/`, 78 pruebas con fixtures sintéticos, sin datos de ejecución). Lee, en solo lectura, la geometría versionada, las polares y el almacén de referencia, las salidas de OpenFAST no versionadas de `reference/olaf-15rev/` y las ejecuciones de CFD conservadas, y escribe `figures/iea/{*.png,*.md,*.csv,summary.json}`; `summary.json` contiene cada escalar citado en el texto. Las tablas y los números en línea se ubican entre marcadores de comentario HTML `BEGIN`/`END` pareados (`table:NAME` o `table:NAME|Table 3.4` con el número mostrado en el pie; `value:PATH|FMT` para los números) y se refrescan con `--update-section`, que es repetible y escribe todos los archivos o ninguno. En el cuerpo una tabla termina con «Procedencia: App. C.1»; en este apéndice termina con el CSV a partir del cual se construyó. Ejecútese, desde la raíz del repositorio del worktree del informe:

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

El lector a lo largo de la envergadura, la integración del rotor normalizada por módulo, la comparación por bandas de dos ejecuciones y la rotación de marco de cuerda a plano son los de `scripts/compare_spanwise.py`; el lector por revolución para ejecuciones reanudadas (historias divididas en `postProcessing/turbines/<timeName>/`) es `validation/tools/rev_history.py`. El almacén de referencia se lee de `<data-root>/analysis/spanwise-references.csv` salvo que `--store FILE` nombre otro archivo (un archivo ausente es un error de entrada); las figuras de la Sección 3 se generaron con `--store` fijado al almacén corregido de este worktree, cuyo bloque `olaf-fvw` es la ejecución de 15 revoluciones (C.7); `figures/iea/data_availability.csv` registra el archivo leído.

**Versiones de la biblioteca.** La biblioteca «actual» es la del worktree del informe en el momento de las ejecuciones D&S nuevas de 20 revoluciones. Las ejecuciones «anteriores» se hicieron antes del cambio del factor de raíz (pérdida en el cubo) del 2026-10-09; la ejecución ASM D&S de la biblioteca sustituida se hizo antes de la corrección de punta del elemento de superficie del commit 3ed889b, cuando la corrección D&S era inerte en elementos de superficie. La serie de mallas y los brazos de punta de Glauert son ejecuciones de la biblioteca anterior.

**Registros de decisiones** detrás de las afirmaciones de la Sección 3 (todos bajo `odd/tasks/`): `iea15mw-alm-convergence-series.md` (serie de mallas, las ejecuciones perdidas y la malla más fina que nunca se ejecutó), `iea15mw-blade-geometry-mapping.md` y el README de `turbinesFoam/validation/iea15mw/` (mapeo de la pala, decisión del radio, conversión de polares), `iea15mw-platform-freeze.md` (el criterio de 0.3 % del paso de tiempo), `validation-model-definition.md` (la banda provisional de $C_P$ [0.476, 0.546] y el criterio de 3 % de ASM sobre ALM, ambos escritos antes de las ejecuciones IEA), `v13-adoption-asm.md` e `iea15mw-asm-l2-validation.md` (historial del ASM), `validation-master-plan.md` (cambio del factor de raíz del 2026-10-09), `iea22-case-readiness.md` (definición del caso IEA-22 y el punto abierto del marco de $c_t$ de OLAF).

**Ejecuciones multigeometría (v1.4).** Los casos de la definición de producción de §3.7.2 los lee el mismo generador: `--v14-iea15` (por defecto `<data-root>/runs-v14`; los casos de 15 MW están en `turbinesFoam/validation/iea15mw/runs-v14` de este worktree, no en el checkout principal), `--v14-iea22` (por defecto `<iea22-root>/runs-v14`) y `--v14-iea34` (por defecto `<iea34-root>/runs-v14`); `--iea34-root` (por defecto `<data-root>/../iea34mw`) y `--iea34-runs` (por defecto `<iea34-root>/runs`, donde se lee el `metrics.json` de OLAF de 3.4 MW) completan las entradas de 3.4 MW. Sin ninguno de los tres directorios v1.4 en disco el paso no se ejecuta y todas las demás salidas no cambian; un `--v14-*` explícito que no sea un directorio es un error de entrada (salida 2). La opción `--near-tip-correction` de `turbinesFoam/validation/iea15mw/tools/generate_case.py` (commit 117c60f) renderiza el bloque de punta cercana de la definición de producción. Detalles en C.9.

**Etiquetas de ejecución.** El cuerpo nombra las ejecuciones solo con etiquetas descriptivas; la Tabla C.1 da el directorio detrás de cada etiqueta (raíces de datos: `<data-root>` = `iea15mw` del checkout principal, `<t19-root>` = `runs-t19` del worktree tip-pitch). Las notas de campañas anteriores usan los nombres cortos de ejecución `m0`–`m3`, `ctrl`, `ds_cont`, `ra`, `asm_g`, `asm_ds_pre`, `t19_alm`, `t19_asm`, `nac_on`, `nac_off` (las claves de `summary.json`) y los niveles de malla «L2», «L3», «M4», «M5»; el glosario (App. D) los asocia con las etiquetas.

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

## C.2 Disponibilidad de datos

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
| IEA 22 MW OpenFAST BEM metrics | turbinesFoam/validation/iea22mw/analysis/bem-rated-metrics.json | found |  |
| IEA 3.4 MW OLAF node forces (force integration) | turbinesFoam/validation/iea34mw/runs/iea34mw-olaf-dp/spanwise.csv | found |  |
| IEA 3.4 MW blade table | turbinesFoam/validation/iea34mw/data/iea34mw_blade.csv | found |  |
| IEA 15 MW blade table | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/data/iea15mw_blade.csv | found |  |
| IEA 22 MW OLAF node forces (force integration) | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea22mw/runs/iea22mw-olaf-dp/spanwise.csv | found |  |
| IEA 22 MW blade table | turbinesFoam/validation/iea22mw/data/iea22mw_blade.csv | found |  |

*Source: `figures/iea/data_availability.csv`.*
<!-- END table:data_availability|Table C.2 -->

Conjuntos de datos usados (todos hallados en disco en el momento de la generación):

| función | conjunto de datos |
|---|---|
| cribado de mallas, 4 revoluciones | `iea15mw/runs/iea15mw-screen-m{0,1,2}-*` (solo historias CSV, diccionarios de caso y registros; `processor*` y `polyMesh` se eliminaron en la limpieza del 2026-10-09, de modo que estos tres casos no pueden reanudarse) |
| ejecución con punta de Glauert (malla M3), 20 revoluciones más la continuación a medio paso de tiempo hasta la revolución 25 | `iea15mw/runs/iea15mw-screen-m3-l2` |
| continuaciones desde la revolución 20 (solo se conservan las revoluciones 21–23) | `iea15mw/runs/iea15mw-l2-ctrl` (Glauert, biblioteca actual), `iea15mw-l2-ds` (D&S), `iea15mw-l2-ds-nac-{on,off}` (revoluciones 24–26) |
| punta de Glauert + aumento rotacional de Du–Selig, 20 revoluciones | `iea15mw/runs/iea15mw-l2-ra` |
| ASM, punta de Glauert, 20 revoluciones | `iea15mw/runs/iea15mw-asm-l2` |
| ASM, punta D&S, biblioteca anterior a la corrección de punta del elemento de superficie (sustituida) | `iea15mw/runs/iea15mw-asm-l2-ds` |
| ALM y ASM, punta D&S + raíz de Glauert, 20 revoluciones nuevas, biblioteca actual | `.worktrees/tip-pitch/turbinesFoam/validation/iea15mw/runs-t19/20rev-{alm,asm}` |
| referencias | `iea15mw/reference/olaf-15rev/` (salidas de OpenFAST de OLAF y BEM; 15 revoluciones de la ejecución de OLAF), `iea15mw/reference/{olaf-15rev,bem-15rev}/*.dat` (montaje), `iea15mw/analysis/spanwise-references.csv` (bloque de CCBlade; el bloque `olaf-fvw` en la comprobación de C.7) |
| IEA-22 | `.worktrees/tip-pitch/turbinesFoam/validation/iea22mw/runs/{iea22mw-l2-ds,iea22mw-olaf-dp}`, `iea22mw/analysis/{bem-rated-metrics.json,alm-vs-*-rev22-23.csv}` |
| casos multigeometría v1.4 (doce, 20 revoluciones) | `turbinesFoam/validation/{iea15mw,iea22mw,iea34mw}/runs-v14/` de este worktree (C.9) |
| referencias de 3.4 MW | `iea34mw/analysis/{bem-rated-metrics.json,ccblade-rated.json}` (versionados), `iea34mw/runs/iea34mw-olaf-dp/metrics.json` (no versionado) |

Conjuntos de datos **perdidos** (el generador comprueba que están ausentes y los lista como perdidos; ninguno de sus números se usa salvo donde el texto dice «citado en una nota»):

- `runs/iea15mw-alm-20rev`: el ALM grueso D/32 de 20 revoluciones que produjo los puntos anteriores «$C_P$ 0.5591» y el «0.5366» almenado (castellated); eliminado en la limpieza del 2026-10-09. En su lugar se reconstruyó la serie de mallas a partir del cribado de 4 revoluciones.
- `runs/iea15mw-mconv-*` (intentos de 20 revoluciones sustituidos), `runs/iea15mw-scale-*` y `runs/iea15mw-decomp-*` (estudios de HPC; solo sobreviven `iea15mw-scale-summary*.csv` e `iea15mw-decomp-summary.csv`).
- Para las mallas M0–M2 solo sobreviven las historias CSV. Los CSV por elemento existen solo para la pala 1 (147 archivos por ejecución); las palas 2 y 3 nunca se escribieron.
- La limpieza del 2026-11-17 no eliminó ninguna ejecución usada aquí.
- Nunca ejecutadas: la malla más fina (refinamiento snappy, 0.94 m, «M4») y la comprobación a medio paso de tiempo en ella («M5») se definieron pero no se lanzaron. No existe estudio de malla ni de paso de tiempo de IEA-22.

## C.3 Resultados completos a nivel de rotor, tablas de malla y de literatura

La Tabla C.3 enumera cada ejecución conservada con su modelo y su tratamiento de punta y raíz tal como se leen del `fvOptions` de la ejecución, las revoluciones conservadas y promediadas, los coeficientes, la potencia, el empuje y el torque dimensionales, la deriva en la última revolución y la asíntota de Aitken; $C_Q$ es la columna `ct` del módulo y $C_T$ la columna `cd` del módulo, y $P$, $T$, $Q$ se siguen de los coeficientes con ρ = 1.225 kg/m³ y V = 10.659 m/s. La Tabla C.5 da la diferencia de cada ejecución sobre cada referencia como 100 (ejecución − referencia)/referencia; la columna BEM de OpenFAST es a 10.59 m/s y 7.56 rpm, no en el punto de operación del CFD.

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

<!-- BEGIN table:rotor_agreement|Table C.5 -->
**Table C.5. Rotor-level difference of each run over each reference (100 (run - ref)/ref; the OpenFAST BEM reference is at 10.59 m/s / 7.56 rpm, not the CFD operating point)**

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
<!-- END table:rotor_agreement|Table C.5 -->

<!-- BEGIN table:tilt_adjusted|Table C.6 -->
**Table C.6. First-order shaft-tilt allowance: the references carry a 6 deg shaft tilt, the CFD cases none; C_P x cos^3(tilt) is the untilted-rotor estimate of the tilted-rotor C_P (not simulated; first order, and the allowance also applies to C_T, alpha and the spanwise loads)**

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
<!-- END table:tilt_adjusted|Table C.6 -->

<!-- BEGIN table:rev_history_selected|Table C.7 -->
**Table C.7. Per-revolution rotor coefficients at selected revolutions (drift = change of the revolution-mean C_P from the previous revolution, delta_n = (C_P,n - C_P,n-1)/C_P,n-1)**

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
<!-- END table:rev_history_selected|Table C.7 -->

La ejecución ASM D&S de la biblioteca sustituida (cp 0.6187) se lista solo por completitud: antes de la corrección la corrección D&S era inerte en elementos de superficie.

Cribado de mallas: la tabla completa con los valores por revolución, y el ajuste de tres parámetros de $C_P$(h) = $C_{P,\infty}$ + C h^p a los cuatro valores de la revolución 4 (un grado de libertad; el exponente es el del refinamiento acoplado espacio–tiempo, la asíntota es una asíntota de ajuste del nivel transitorio de la revolución 4 y no es comparable con el $C_P$ de producción ni con la asíntota de Aitken de las ejecuciones de 20 revoluciones):

<!-- BEGIN table:mesh_series|Table C.8 -->
**Table C.8. Mesh screening at a common 4-revolution horizon (screening, not a convergence study: transient revolutions, mixed mesh topology, an earlier library; h = dt Omega R / 0.95, dt = median step of the run)**

| mesh | cells | h [m] | dt [s] | steps/rev | C_P rev 1 | C_P rev 2 | C_P rev 3 | C_P rev 4 | C_Q rev 4 | C_T rev 4 | drift δ_4 [%/rev] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mesh M0 (uniform D/32) | 2,363,760 | 7.500 | 0.07500 | 106 | 0.7582 | 0.6554 | 0.6192 | 0.6005 | 0.06738 | 0.7965 | -3.02 |
| mesh M1 (uniform D/48) | 6,508,528 | 4.980 | 0.04980 | 160 | 0.7391 | 0.6373 | 0.6031 | 0.5850 | 0.06563 | 0.7922 | -3.00 |
| mesh M2 (uniform D/64) | 13,284,230 | 3.750 | 0.03750 | 213 | 0.7312 | 0.6310 | 0.5973 | 0.5795 | 0.06501 | 0.7909 | -2.99 |
| mesh M3 (snappy refinement) | 3,449,054 | 1.870 | 0.01870 | 427 | 0.7216 | 0.6288 | 0.5955 | 0.5778 | 0.06482 | 0.7919 | -2.98 |

*Source: `figures/iea/mesh_series.csv`.*
<!-- END table:mesh_series|Table C.8 -->

<!-- BEGIN table:mesh_fit|Table C.9 -->
**Table C.9. Three-parameter fit C_P(h) = C_P,inf + C h^p to the four rev-4 values (1 degree of freedom; screening, not a convergence study; dt follows h, so p is the exponent of the coupled space-time refinement and C_P,inf a fit asymptote of the transient rev-4 level)**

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
<!-- END table:mesh_fit|Table C.9 -->

**Fig. C.1. Brazos de paso de tiempo en la malla M3.** El brazo de referencia y el brazo de medio paso de tiempo; el brazo de referencia es la media de su revolución 20, el otro brazo la media de las revoluciones 24–25.

![Brazos de paso de tiempo en la malla M3](../figures/iea/fig04_timestep.png)

Resultado independiente con turbinesFoam en el mismo rotor, tomado de la literatura, en un punto ligeramente distinto (10.59 m/s, TSR 9, con torre y plataforma flotante): [Miroux2024] reportan $C_P$ <!-- BEGIN value:literature/miroux_of/cp|.3f -->0.527<!-- END value:literature/miroux_of/cp|.3f -->, $C_T$ <!-- BEGIN value:literature/miroux_of/ct|.3f -->0.804<!-- END value:literature/miroux_of/ct|.3f --> y un empuje de <!-- BEGIN value:literature/miroux_of/thrust_MN|.2f -->2.50<!-- END value:literature/miroux_of/thrust_MN|.2f --> MN (OpenFAST en la misma tabla: <!-- BEGIN value:literature/miroux_fast/cp|.3f -->0.491<!-- END value:literature/miroux_fast/cp|.3f -->, <!-- BEGIN value:literature/miroux_fast/ct|.3f -->0.806<!-- END value:literature/miroux_fast/ct|.3f -->, <!-- BEGIN value:literature/miroux_fast/thrust_MN|.2f -->2.55<!-- END value:literature/miroux_fast/thrust_MN|.2f --> MN).

<!-- BEGIN table:literature_context|Table C.10 -->
**Table C.10. Independent literature values on the same rotor (different wind speed, tower and floating platform; the ALM of this section is at 10.659 m/s, TSR 8.913)**

| source | V [m/s] | TSR | C_P | C_T | thrust [MN] | ALM, D&S tip: C_P over it [%] | C_T over it [%] | where |
|---|---|---|---|---|---|---|---|---|
| [Miroux2024] OpenFOAM ALM (turbinesFoam), uniform wind, tower, VolturnUS-S | 10.59 | 9 | 0.527 | 0.804 | 2.50 | +7.0 | +2.4 | turbinesFoam/articles/Msc_thesis_Mathis_Miroux_final_draft.pdf, Table 4.5 |
| [Miroux2024] OpenFAST, same table | 10.59 | 9.04 | 0.491 | 0.806 | 2.55 | +14.8 | +2.2 | same table |

*Source: `figures/iea/literature_context.csv`.*
<!-- END table:literature_context|Table C.10 -->

## C.4 Pala, mapeo de elementos y polares

La tabla de pala (`data/iea15mw_blade.csv`) tiene <!-- BEGIN value:blade/stations|d -->50<!-- END value:blade/stations|d --> estaciones del archivo de pala de AeroDyn, verificadas frente a la forma exterior de WindIO (diferencia máxima de cuerda 1.14e-4 m, diferencia máxima de torsión 7.6e-6°; README P0 del directorio del caso). La cuerda alcanza su máximo de <!-- BEGIN value:blade/chord_max_m|.3f -->5.765<!-- END value:blade/chord_max_m|.3f --> m en r/R = <!-- BEGIN value:blade/r_over_R_chord_max|.3f -->0.230<!-- END value:blade/r_over_R_chord_max|.3f -->; la torsión va de <!-- BEGIN value:blade/twist_root_deg|.2f -->15.59<!-- END value:blade/twist_root_deg|.2f -->° en la raíz a <!-- BEGIN value:blade/twist_tip_deg|.2f -->-1.24<!-- END value:blade/twist_tip_deg|.2f -->° en la punta.

**Fig. C.2. Cuerda, torsión y anclaje de la cuerda de la tabla de pala de 50 estaciones.**

![Cuerda, torsión y anclaje de la cuerda de la tabla de pala de 50 estaciones](../figures/iea/fig01_blade_geometry.png)

<!-- BEGIN table:blade_stations|Table C.11 -->
**Table C.11. Blade geometry at selected stations (AeroDyn blade table)**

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
<!-- END table:blade_stations|Table C.11 -->

El mapeo a los elementos de la línea actuadora sigue el README del directorio del caso y `odd/tasks/iea15mw-blade-geometry-mapping.md`:

- `radius = HubRad + BlSpn` con `coneAngle 4` (el precono se lleva en el ángulo de cono, no aplanando el rotor);
- `pitch = −(BlTwist + collective)`. El signo se derivó del marco del elemento (un pitch de elemento positivo eleva el ángulo de ataque) y se confirmó con el ángulo de ataque de AeroDyn en el punto nominal: el signo erróneo daría un ángulo de ataque de 14.3° en lugar de 8.9° en r/R = 0.53;
- `chordMount` es el centro aerodinámico de la sección (0.25 para las secciones FFA-W3, 0.316 para la mezcla SNL-FFA-W3-500, 0.5 en la raíz circular; 37 de 50 estaciones exactamente 0.25), **no** el eje estructural de pitch, porque el momento de cabeceo de la polar está referido al cuarto de cuerda;
- la curvatura previa (`BlCrvAC`, hasta −4.0 m en la punta), el barrido (`BlSwpAC`, hasta 0.44 m) y el ángulo de curva (`BlCrvAng`, hasta −5.77°) se llevan por elemento: las filas `elementData` renderizadas de `runs-t19/20rev-alm/system/fvOptions` contienen siete valores por elemento (desplazamiento axial, radio, azimut, cuerda, chordMount, pitch, ángulo de curva);
- `nElements = 147` (3 por segmento de la tabla de pala, unos 0.80 m de separación), porque el solver exige un múltiplo de los 49 segmentos.

Cada una de las 50 estaciones tiene su propia polar (`data/polars/polar_NN.dat`, convertida de las tablas AirfoilInfo de AeroDyn con `scripts/buildPolars.py`, `Cm` transferido sin cambio de signo). Todos los archivos llevan en su encabezado el número de Reynolds nominal $3\times10^6$; el número de Reynolds del punto nominal es del orden de $10^7$, por lo que se escribe `liftReCorrExp 0` en cada archivo de polar para desactivar el reescalado de la sustentación de `profileData::updateRe` (desplazaría el ángulo de sustentación nula en 1.65° e inflaría $C_l$ en cerca de 12.5 % en el punto nominal). Solo la mitad de resistencia de la corrección de Reynolds permanece activa. Las estaciones de raíz (secciones circulares) tienen una polar con $C_l$ = 0. Este es un límite abierto compartido con las referencias (las mismas tablas alimentan OpenFAST).

**Fig. C.3. $C_l$ y $C_d$ de polares de estaciones seleccionadas.**

![Cl y Cd de polares de estaciones seleccionadas](../figures/iea/fig02_polars.png)

<!-- BEGIN table:polar_summary|Table C.12 -->
**Table C.12. profileData polars at selected stations**

| station | Re (nominal) | rows | Cl max | alpha at Cl max [deg] | Cd min |
|---|---|---|---|---|---|
| station 00 | 3.00e+06 | 200 | 0.000 | -180.0 | 0.3500 |
| station 12 | 3.00e+06 | 200 | 1.998 | 16.1 | 0.0147 |
| station 25 | 3.00e+06 | 200 | 1.928 | 14.2 | 0.0101 |
| station 37 | 3.00e+06 | 200 | 1.823 | 14.8 | 0.0067 |
| station 49 | 3.00e+06 | 200 | 1.804 | 14.2 | 0.0066 |

*Source: `figures/iea/polar_summary.csv`.*
<!-- END table:polar_summary|Table C.12 -->

## C.5 Discusión del radio

Para el IEA 15-240-RWT circulan tres radios: un diámetro de rotor de 240 m en el informe, 241.35 m en la ontología publicada y los datos tabulares, y 242.24 m en una copia modificada. El caso usa **R = 120.67532 m**, el radio de punta proyectado: `TipRad` de OpenFAST = 120.97 m con `PreCone` = −4° da 2 × 120.97 × cos 4° = 241.35 m, el diámetro publicado, y el radio del cubo es 3.97 m. Esta es la decisión P0 del README del caso, que también registra por qué 242.24 m no tiene respaldo primario. Todos los coeficientes de la Sección 3 se normalizan con $A = \pi R^2$ para este R.

## C.6 Detalle a lo largo de la envergadura

La Tabla C.13 da, para la pala 1 de cada ejecución, las medias por banda del ángulo de ataque, $c_n$ y $c_t$ (par en el plano del rotor) y las razones respecto de CCBlade y de OLAF; la Tabla C.14 las estadísticas por estación en 0.3 ≤ r/R ≤ 0.9 con la referencia interpolada a las estaciones de la ejecución; la Tabla C.15 el ASM sobre el ALM por banda.

<!-- BEGIN table:spanwise_bands|Table C.13 -->
**Table C.13. Spanwise band means of blade 1 over the averaging window (mean of the last revolutions); ratios are run / reference (run c_n, c_t = rotor-plane pair; CCBlade = plane pair; OLAF 15-rev rotated from the chord frame by compare_spanwise.plane_components)**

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
<!-- END table:spanwise_bands|Table C.13 -->

<!-- BEGIN table:spanwise_stats|Table C.14 -->
**Table C.14. Station-wise agreement on 0.3 <= r/R <= 0.9 (reference interpolated onto the run stations; relative difference 100 (run - ref)/ref)**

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
<!-- END table:spanwise_stats|Table C.14 -->

<!-- BEGIN table:asm_vs_alm_bands|Table C.15 -->
**Table C.15. ASM over ALM by r/R band (compare_spanwise.compare_profiles; alpha difference B - A, c_n and c_t ratios B / A)**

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
<!-- END table:asm_vs_alm_bands|Table C.15 -->

<!-- BEGIN table:torque_distribution|Table C.16 -->
**Table C.16. Power coefficient contribution per r/R band (integral of 3 Ft r dr x Omega / (0.5 rho A V^3)); OLAF uses its AeroDyn node forces rotated into the rotor plane, trapezoid rule**

| run | integrated C_P | band 0-0.3 | band 0.3-0.5 | band 0.5-0.7 | band 0.7-0.9 | band 0.9-1 |
|---|---|---|---|---|---|---|
| ALM, D&S tip, 20 rev | 0.5614 | 0.0404 | 0.0956 | 0.1426 | 0.1954 | 0.0875 |
| ASM, D&S tip, 20 rev | 0.6043 | 0.0398 | 0.0985 | 0.1550 | 0.2183 | 0.0927 |
| ALM, Glauert tip, 20 rev | 0.5345 | 0.0325 | 0.0950 | 0.1423 | 0.1940 | 0.0707 |
| ASM, Glauert tip, 20 rev | 0.5723 | 0.0323 | 0.0977 | 0.1545 | 0.2142 | 0.0735 |
| OLAF (force-integrated) | 0.5063 | 0.0401 | 0.0954 | 0.1383 | 0.1652 | 0.0673 |

*Source: `figures/iea/torque_distribution.csv`.*
<!-- END table:torque_distribution|Table C.16 -->

El ancho de proyección frente a la cuerda local (la magnitud detrás de los números de ε/c de §3.2.3):

<!-- BEGIN table:epsilon_ratio|Table C.17 -->
**Table C.17. Projection width of the IEA runs against the local chord: epsilon = 2 m_f h (m_f = meshFactor as rendered, h = finest cell = dt Omega R / 0.95, assuming every element lies in the finest refinement region); the ALM velocity-sampling ring is concentric with the element and has the radius velocitySampleRadius x epsilon**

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
<!-- END table:epsilon_ratio|Table C.17 -->

**Fig. C.4. Coeficiente normal en el plano del rotor $c_n$ a lo largo de la pala.**

![Coeficiente normal c_n a lo largo de la pala](../figures/iea/fig07_spanwise_cn.png)

**Fig. C.5. Coeficiente tangencial en el plano del rotor $c_t$ a lo largo de la pala.**

![Coeficiente tangencial c_t a lo largo de la pala](../figures/iea/fig08_spanwise_ct.png)

**Fig. C.6. Ángulo de ataque a lo largo de la pala.**

![Ángulo de ataque a lo largo de la pala](../figures/iea/fig09_spanwise_alpha.png)

## C.7 Comprobación del almacén de referencia de OLAF

El bloque `olaf-fvw` de `analysis/spanwise-references.csv` decía «converged 15-revolution run» pero se había importado (`import_olaf_reference.py`, fuente por defecto `reference/olaf-rated/`) de una ejecución de 32 s (4 revoluciones) (`reference/olaf-rated/*.fst`: `TMax 32.0`), cuyo $C_P$ de rotor es 0.5897 (`reference/olaf-rated/rotor_summary.csv`) frente a 0.5312 de la ejecución de 120 s (`reference/olaf-15rev/`, `TMax 120.0`). El 2026-11-24 el bloque se reimportó de `reference/olaf-15rev/spanwise_olaf.csv` (150 filas, 50 estaciones × `alpha_deg`/`cn`/`ct`; ningún otro bloque del almacén cambió). La nota de cada fila indica ahora la fuente verdadera, derivada por el importador del directorio de la ejecución y no escrita a mano: ejecución `TMax 120 s` (15.04 revoluciones a 7.518 rpm), medias a lo largo de la envergadura sobre los últimos 23.943 s (3.00 revoluciones). El bloque defectuoso sobrestimaba la carga: frente al perfil convergido sus medias por banda en r/R 0.3–0.9 diferían en −6.2 % en ángulo de ataque, −4.0 % en el coeficiente normal a la cuerda y −10.6 % en el coeficiente tangencial a la cuerda (registro T8). La Tabla C.18 se conserva como comprobación de procedencia: compara el almacén con la tabla `olaf-15rev` que lee toda comparación de OLAF a lo largo de la envergadura de la Sección 3, y debe mostrar diferencia cero.

<!-- BEGIN table:olaf_store_vs_15rev|Table C.18 -->
**Table C.18. Provenance check: 'olaf-fvw' block of the reference store against the 15-revolution OLAF table (reference/olaf-15rev) it is imported from; band means**

| band r/R | store alpha [deg] | store cx | store cy | 15rev alpha [deg] | 15rev cx | 15rev cy | alpha diff [%] | cx diff [%] | cy diff [%] |
|---|---|---|---|---|---|---|---|---|---|
| 0.1-0.3 | 14.560 | 1.554 | 0.565 | 14.560 | 1.554 | 0.565 | +0.0 | +0.0 | +0.0 |
| 0.3-0.5 | 7.643 | 1.387 | 0.267 | 7.643 | 1.387 | 0.267 | +0.0 | +0.0 | +0.0 |
| 0.5-0.7 | 6.892 | 1.220 | 0.152 | 6.892 | 1.220 | 0.152 | +0.0 | +0.0 | +0.0 |
| 0.7-0.9 | 7.038 | 1.206 | 0.104 | 7.038 | 1.206 | 0.104 | +0.0 | +0.0 | +0.0 |
| 0.9-1 | 6.215 | 1.114 | 0.077 | 6.215 | 1.114 | 0.077 | +0.0 | +0.0 | +0.0 |
| 0.3-0.9 | 7.191 | 1.271 | 0.175 | 7.191 | 1.271 | 0.175 | +0.0 | +0.0 | +0.0 |

*Source: `figures/iea/olaf_store_vs_15rev.csv`.*
<!-- END table:olaf_store_vs_15rev|Table C.18 -->

Las razones a lo largo de la envergadura citadas en notas de campañas anteriores frente a `olaf-fvw` (por ejemplo «$c_n$ 0.96–1.06», «$c_t$ no comparable») se calcularon frente al bloque defectuoso y no deben reutilizarse; las razones de la Sección 3 y toda ejecución posterior de `compare_spanwise.py --references` o `band_ratio_vs_reference.py --source olaf-fvw` en un checkout que contenga el almacén corregido usan el perfil convergido. El almacén corregido es un commit de la rama del informe (`docs/validation-report`); el checkout principal, en `feat/phasevi-paper-yaw-pilot`, conserva el bloque anterior hasta que esa rama incorpore el commit, de modo que el generador se ejecuta con `--store` apuntando al archivo corregido (C.1).

## C.8 Tabla por bandas de IEA-22

<!-- BEGIN table:iea22_bands|Table C.19 -->
**Table C.19. IEA-22 ALM against OpenFAST by r/R band (mean of revs 22-23; c_n ratio keeps the historical chord-frame definition of the committed CSV)**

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
<!-- END table:iea22_bands|Table C.19 -->

La razón de $c_n$ es el coeficiente normal en el plano del rotor del ALM sobre el coeficiente normal a la cuerda de AeroDyn y conserva la definición histórica en el marco de la cuerda del CSV versionado, por lo que dista cerca de cos θ de la razón consistente en el marco. Las razones de $c_t$ versionadas no se usaron por el punto abierto del marco de $c_t$ de OLAF del registro del caso IEA-22.

## C.9 Casos multigeometría (v1.4): datos, referencias y convergencia

**Casos.** Doce casos de 20 revoluciones cada uno: los rotores IEA 3.4-130-RWT, 15-240-RWT y 22-280-RWT, ALM y ASM, muestreo de velocidad en anillo y puntual (§3.7.2). Están en `turbinesFoam/validation/iea15mw/runs-v14/` (`20rev-{alm,asm}-v14` para el par en anillo, `20rev-{alm,asm}-point-v14` para el par puntual), `turbinesFoam/validation/iea22mw/runs-v14/` y `turbinesFoam/validation/iea34mw/runs-v14/` (`20rev-{alm,asm}-{ring,point}` en ambos) del worktree del informe; los datos no están versionados (ignorados por git) y cada directorio tiene un README con los comandos de renderizado. Los doce se ejecutaron en 96 rangos con la biblioteca de producción `lib-m20-c542af8` (los scripts de Slurm de los tres paquetes); las mallas son las mallas de nivel 2 de snappyHexMesh de la plataforma IEA-15 en unidades del radio del rotor (3,853,584 celdas para el rotor de 3.4 MW, 3,449,054 para el de 15 MW, 3,357,872 para el de 22 MW; los README de los tres directorios `runs-v14`). Los casos escriben solo salida a nivel de rotor (`postProcessing/turbines/0/turbine.csv`): no hay archivos por elemento, por tanto no hay resultado a lo largo de la envergadura para estos casos.

**Qué cuenta como resultado.** Un caso está *completo* cuando la última fila de su historia está dentro de 0.1 % de <!-- BEGIN value:multigeom/required_revs|d -->20<!-- END value:multigeom/required_revs|d --> revoluciones de azimut acumulado; un caso con menos está *pendiente* (pending) y uno que no está en disco está *ausente* (missing). Ninguno lleva número en ninguna tabla ni figura, y `summary.json` no tiene `cp` para él. La meseta es la media de las últimas <!-- BEGIN value:multigeom/window_revs|d -->2<!-- END value:multigeom/window_revs|d --> revoluciones completas, y la deriva y la asíntota de Aitken son las definiciones de §3.3.3 (`plateau`, `rev_history.per_revolution`). **Estado en el momento de la redacción:** <!-- BEGIN value:multigeom/n_complete|d -->12<!-- END value:multigeom/n_complete|d --> completos, <!-- BEGIN value:multigeom/n_pending|d -->0<!-- END value:multigeom/n_pending|d --> pendiente (el caso 3.4 MW ALM con muestreo puntual, §3.7.2), <!-- BEGIN value:multigeom/n_missing|d -->0<!-- END value:multigeom/n_missing|d --> ausentes. Una nueva ejecución simple del generador, una vez que termine el caso pendiente, completa sus filas y las figuras.

<!-- BEGIN table:multigeom_references|Table C.20 -->
**Table C.20. Numerical reference values of the three rotors with their provenance: 'reported' = the code's own coefficient (AeroDyn RtAeroCp / RtAeroCt, or the published CCBlade and WISDEM values), 'from rotor loads' = OpenFAST rotor power and thrust over 0.5 rho pi R^2 V^n (3.4 and 22 MW), 'from shaft loads' = ElastoDyn torque and thrust over the same normalisation (15 MW), 'force-integrated' = the OLAF blade forces integrated; only values at the CFD operating point enter the intervals**

| turbine | reference | provenance | V [m/s] | rpm | C_P | C_T | class | operating point | used in interval |
|---|---|---|---|---|---|---|---|---|---|
| IEA 3.4 MW | OLAF (free vortex wake) | reported | 9.813 | 11.558 | 0.5159 | 0.8481 | OLAF | same as CFD | yes |
| IEA 3.4 MW | OLAF (free vortex wake) | from rotor loads | 9.813 | 11.558 | 0.5071 | 0.8363 | OLAF | same as CFD | yes |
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
| IEA 22 MW | OpenFAST BEM | reported | 11.135 | 6.854 | 0.4602 | 0.6516 | BEM-class | same as CFD | yes |
| IEA 22 MW | OpenFAST BEM | from rotor loads | 11.135 | 6.854 | 0.4524 | 0.6417 | BEM-class | same as CFD | yes |

*Source: `figures/iea/multigeom_references.csv`.*
<!-- END table:multigeom_references|Table C.20 -->

**Fuentes de referencia.** 3.4 MW: `iea34mw/analysis/bem-rated-metrics.json` (BEM de AeroDyn de OpenFAST v5.0.0, 1 revolución promediada), `iea34mw/runs/iea34mw-olaf-dp/metrics.json` (OLAF, doble precisión, 2 revoluciones promediadas, convergido; no versionado) e `iea34mw/analysis/ccblade-rated.json` (la tabla publicada de CCBlade en el mismo punto; su normalización usa R = 64.7801 m, 0.2 % por debajo del paquete, de modo que también se listan los valores con el área del paquete). 22 MW: `iea22mw/analysis/bem-rated-metrics.json` y el `iea22mw/runs/iea22mw-olaf-dp/metrics.json` del worktree tip-pitch (no versionado). 15 MW: las fuentes de C.1 y C.2. «Reportado» es el coeficiente de AeroDyn (`RtAeroCp`, `RtAeroCt` para 3.4 y 22 MW) y «a partir de las cargas del rotor» es `RtAeroPwr`, `RtAeroFxh` sobre $\tfrac12\rho\pi R^2V^n$ con R el radio del paquete; los de 15 MW «a partir de las cargas del eje» son el torque y el empuje de ElastoDyn sobre la misma normalización (§3.2.4). Los coeficientes basados en cargas están entre 1.4 y 1.7 % por debajo de los reportados en $C_P$ y $C_T$ para las ejecuciones de OLAF de 3.4 y 22 MW; para la ejecución de OLAF de 15 MW son −2.8 % en $C_P$ y **+8.7 % en $C_T$** (reportado 0.8288, a partir del empuje del eje 0.9008): el signo de la discrepancia de empuje es opuesto al de los otros dos rotores y su causa no está resuelta (§3.2.4, §3.10 punto 2). La ejecución BEM de OpenFAST de 15 MW es a 10.59 m/s y 7.56 rpm y se lista, no se usa. Las referencias de OpenFAST de 3.4 y 22 MW no tienen inclinación del eje, como el CFD; las de 15 MW tienen 6°.

<!-- BEGIN table:multigeom_convergence|Table C.21 -->
**Table C.21. Iterative convergence and time step of the production-definition cases: drift = (C_P,n - C_P,n-1)/C_P,n-1 in %/rev at the last complete revolution n; asymptote = Aitken extrapolation of the last three revolution means; dt and steps per revolution from the first four revolutions**

| turbine | model | sampling | revs complete | window | drift [%/rev] | C_P asymptote (Aitken) | asymptote vs mean [%] | dt [s] | steps/rev |
|---|---|---|---|---|---|---|---|---|---|
| IEA 3.4 MW | ALM | ring | 1-20 | 19-20 | -0.070 | 0.5524 | -0.43 | 0.01220 | 426 |
| IEA 3.4 MW | ALM | point | 1-20 | 19-20 | -0.081 | 0.6175 | -0.38 | 0.01220 | 426 |
| IEA 3.4 MW | ASM | ring | 1-20 | 19-20 | -0.075 | 0.5927 | -0.41 | 0.01220 | 426 |
| IEA 3.4 MW | ASM | point | 1-20 | 19-20 | -0.075 | 0.5927 | -0.41 | 0.01220 | 426 |
| IEA 15 MW | ALM | ring | 1-20 | 19-20 | -0.071 | 0.5602 | -0.43 | 0.01870 | 427 |
| IEA 15 MW | ALM | point | 1-20 | 19-20 | -0.081 | 0.6182 | -0.42 | 0.01870 | 427 |
| IEA 15 MW | ASM | ring | 1-20 | 19-20 | -0.077 | 0.6029 | -0.40 | 0.01870 | 427 |
| IEA 15 MW | ASM | point | 1-20 | 19-20 | -0.077 | 0.6029 | -0.40 | 0.01870 | 427 |
| IEA 22 MW | ALM | ring | 1-20 | 19-20 | -0.028 | 0.4958 | -0.15 | 0.02100 | 417 |
| IEA 22 MW | ALM | point | 1-20 | 19-20 | -0.030 | 0.5326 | -0.12 | 0.02100 | 417 |
| IEA 22 MW | ASM | ring | 1-20 | 19-20 | -0.031 | 0.5229 | -0.16 | 0.02100 | 417 |
| IEA 22 MW | ASM | point | 1-20 | 19-20 | -0.031 | 0.5229 | -0.16 | 0.02100 | 417 |

*Source: `figures/iea/multigeom_convergence.csv`.*
<!-- END table:multigeom_convergence|Table C.21 -->

<!-- BEGIN table:multigeom_cases|Table C.22 -->
**Table C.22. Run directory and state of each production-definition case (App. C.9)**

| turbine | model | sampling | run directory | status | revolutions complete |
|---|---|---|---|---|---|
| IEA 3.4 MW | ALM | ring | 20rev-alm-ring | complete | 1-20 |
| IEA 3.4 MW | ALM | point | 20rev-alm-point | complete | 1-20 |
| IEA 3.4 MW | ASM | ring | 20rev-asm-ring | complete | 1-20 |
| IEA 3.4 MW | ASM | point | 20rev-asm-point | complete | 1-20 |
| IEA 15 MW | ALM | ring | 20rev-alm-v14 | complete | 1-20 |
| IEA 15 MW | ALM | point | 20rev-alm-point-v14 | complete | 1-20 |
| IEA 15 MW | ASM | ring | 20rev-asm-v14 | complete | 1-20 |
| IEA 15 MW | ASM | point | 20rev-asm-point-v14 | complete | 1-20 |
| IEA 22 MW | ALM | ring | 20rev-alm-ring | complete | 1-20 |
| IEA 22 MW | ALM | point | 20rev-alm-point | complete | 1-20 |
| IEA 22 MW | ASM | ring | 20rev-asm-ring | complete | 1-20 |
| IEA 22 MW | ASM | point | 20rev-asm-point | complete | 1-20 |

*Source: `figures/iea/multigeom_cases.csv`.*
<!-- END table:multigeom_cases|Table C.22 -->

**El ASM ignora la opción de muestreo.** Los `turbine.csv` de los casos ASM en anillo y puntual son idénticos byte a byte en cada uno de los tres rotores (`cmp` de `20rev-asm-v14` y `20rev-asm-point-v14` de 15 MW, y de `20rev-asm-{ring,point}` de los rotores de 22 y 3.4 MW). En el código fuente, `velocitySampleRadius` lo lee solo `actuatorLineElement.C`; `actuatorSurfaceElement::calculateInflowVelocity` (`turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorSurfaceElement.C`) interpola la velocidad en el punto medio de cada una de las franjas de cuerda y promedia, y ningún código bajo `bladeSurface/` hace referencia a la opción. Los casos ASM en anillo renderizados aún llevan las líneas `velocitySampleRadius 3.3` y `nVelocitySamples 16`, que el ASM no usa. Los casos ASM en anillo y puntual son por tanto una sola ejecución en cuanto a la física, ejecutada dos veces; por eso la Tabla 3.13 da `+0.00` para «ASM: puntual sobre anillo».

**Ejecución anterior de IEA-22.** La ejecución de §3.7.1 (`iea22mw/runs/iea22mw-l2-ds` del worktree tip-pitch, 2 de noviembre) se renderizó antes del cambio del generador que hace girar el rotor en el sentido físico: su `fvOptions` tiene `axis (0 -1 0)` y `coneAngle 4` donde los casos de la definición de producción tienen `axis (0 1 0)` y `coneAngle -4`, signos distintos en las coordenadas de torre y de elemento de pala, y no tiene bloque de punta cercana; `blockMeshDict`, `snappyHexMeshDict`, `topoSetDict`, `decomposeParDict`, `fvSchemes` y `fvSolution` son idénticos byte a byte, y por eso se reutilizó su malla (README de `iea22mw/runs-v14`). La comparación de su $C_P$ con el del ALM en anillo en §3.7.2 punto 5 no es por tanto un efecto aislado de punta cercana.

**Historial de ejecuciones** (Slurm, a partir de los registros de trabajos; nada de ello cambia un resultado). La referencia de OLAF del rotor de 3.4 MW se ejecutó como trabajo 11758956. El ALM de 15 MW con muestreo en anillo (11758817) se canceló por nodos lentos y se reejecutó como 11758945; el ALM de 15 MW con muestreo puntual (11758946) y el ALM de 22 MW con muestreo en anillo (11758948) fallaron al inicio y se reenviaron (11759260, 11759259); el ASM de 22 MW con muestreo en anillo (11758950) falló en `MPI_Init` y se reenvió (11758966); el ASM de 22 MW con muestreo puntual (11758951) y el ALM de 3.4 MW con muestreo en anillo (11758952) se cancelaron por nodos lentos y se reenviaron (11758968, 11758967), con los registros de las ejecuciones canceladas conservados en los directorios de los casos; el ALM de 3.4 MW con muestreo puntual (11758953) se abortó en cerca de 11 revoluciones por una falla de red y se reenvió desde cero (11760212, completo a 20 revoluciones). Solo las historias completas de 20 revoluciones desde un arranque limpio entran en las tablas.
