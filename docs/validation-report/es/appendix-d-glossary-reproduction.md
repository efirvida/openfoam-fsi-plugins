# Apéndice D. Glosario, etiquetas de ejecución, comandos de los generadores y raíces de datos

Apéndice común a todo el informe. Reúne lo que el lector necesita para decodificar el texto (símbolos D.1, acrónimos D.2, etiquetas de ejecución D.3) y lo necesario para regenerar las tablas y figuras (comandos de los generadores D.4, raíces de datos D.5). La procedencia de cada tabla y figura está en App. B.1 (Sección 2) y App. C.1 (Sección 3); el historial de las definiciones del modelo está en App. A.2.

## D.1 Símbolos

| símbolo | significado | dónde se define |
| --- | --- | --- |
| $C_P$, $C_T$, $C_Q$ | coeficientes de potencia, empuje y torque del rotor, normalizados con $A=\pi R^2$ y la presión dinámica de la corriente libre; en la prosa siempre $C_P$, $C_T$, $C_Q$ (las columnas de código `cp`, `ct`, `cq` aparecen solo dentro de las tablas de los apéndices) | §1.3.4 |
| $c_n$, $c_t$ | coeficientes de fuerza seccional, adimensionalizados con la presión dinámica local. **Sistema de referencia:** normal y tangencial a la **línea de cuerda** en §1 y §2; normal y tangencial al **plano del rotor** en §3.5 (el par que proporciona CCBlade; los valores de OLAF se rotan a él) | §2.1, §3.5 |
| $c_m$ | coeficiente de momento de cabeceo seccional (medido, no comparado) | Tabla 2.2 |
| $C_p$ (a lo largo de la cuerda) | coeficiente de presión superficial en una toma o en la reconstrucción (no es el coeficiente de potencia del rotor) | §2.8.1 |
| $C_l$, $C_d$ | coeficientes de sustentación y resistencia de la polar bidimensional | §1.4.5 |
| $\alpha$, $\phi$ | ángulo de ataque; ángulo de flujo respecto del plano del rotor | §1.4.3 |
| $\mathbf{U}$, $\mathbf{U}_{rel}$ | velocidad resuelta de la CFD; velocidad relativa al elemento | §1.4.3 |
| $Re$ | número de Reynolds de la cuerda; $Re_{ref}$ la referencia declarada de la polar | §1.4.4 |
| $\epsilon$ ($=\varepsilon$) | ancho de proyección gaussiano, $\eta_\epsilon\propto\exp[-(d/\epsilon)^2]$; §1 escribe $\epsilon$, §2 y §3 escriben $\varepsilon$ | §1.4.6 |
| $\epsilon/c$ | ancho de proyección en cuerdas; valores de producción <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f --> (interior) a <!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f --> (punta) en la malla de Phase VI | §1.4.6, Tabla 1.5 |
| $h$, $V$ | tamaño local de celda y volumen de celda, $h\simeq\sqrt[3]{V}$ | §1.4.6 |
| $m_f$ | factor de malla que multiplica el término de malla de $\epsilon$ (`meshFactor`); 1 en la definición de producción | Tabla 1.2 |
| $\sigma$ | ancho gaussiano de la tabla de punta cercana de Trigaux; $\sigma=c/4$ en la tabla usada | §1.5.3 |
| $N$ | número de franjas a lo largo de la cuerda del ASM ($N=5$) | §1.6.2 |
| $F_{Cl}$ | factor de sustentación de punta cercana (Trigaux), que actúa solo sobre $C_l$ | §1.5.3 |
| $f_e$ | factor de efecto de extremo (factor de punta de Glauert o de Shen, pérdida de cubo), que actúa solo sobre $C_l$ | §1.5 |
| $r$, $R$, $r_{hub}$, $D$ | radio local, radio del rotor, radio de la superficie del cubo, diámetro del rotor ($D=2R$) | §1.3.4 |
| $\Omega$, $\lambda$ | velocidad angular del rotor; relación de velocidad de punta $\Omega R/U_\infty$ (TSR) | §1.3.4, §2.2.4 |
| $U$, $U_\infty$ | velocidad de viento (corriente libre) | §2.2.2 |
| $P$, $Q$, $T$ | potencia en el eje, torque en el eje, empuje; $Q=P/\Omega$, de modo que la potencia y el torque llevan el mismo error relativo | §2.1 |
| error, $dP$, $dT$ | $(\text{simulation}-\text{experiment})/\text{experiment}$ en %; los prefijos `d` de las columnas de código (p. ej. `dP`) aparecen en las tablas generadas | §2.1 |
| pp | puntos porcentuales (diferencia de dos errores en %) | §2.4.4 |
| $\delta_n$ | deriva por revolución $(C_{P,n}-C_{P,n-1})/C_{P,n-1}$ en %/rev en la última revolución simulada $n$ | §3.3.3 |
| media de las revoluciones $a$–$b$ | el nivel usado para un resultado, sobre el número de revoluciones completas que se indica donde se usa. «Asíntota (Aitken)» es una extrapolación geométrica de las últimas tres medias por revolución | §3.3.3 |

## D.2 Acrónimos y abreviaturas

| término | significado |
| --- | --- |
| ABL | capa límite atmosférica |
| ALM | modelo de línea actuadora: una fuerza de volumen suavizada con una gaussiana por elemento de pala |
| ASM | modelo de superficie actuadora: la fuerza del elemento repartida en $N=5$ franjas a lo largo de la cuerda con muestreo promediado en la cuerda. «ASM-mesh» (una fuerza depositada en nodos de la superficie de la pala) se descartó y no forma parte del informe |
| BEM | teoría de elemento de pala y cantidad de movimiento (balance de cantidad de movimiento en anillos); en la Sección 3, OpenFAST/AeroDyn ejecutado como BEM estacionario y CCBlade |
| clase BEM | las referencias de la Sección 3 que son códigos de elemento de pala y cantidad de movimiento: OpenFAST/AeroDyn BEM, CCBlade y la tabla de WISDEM (§3.1) |
| CCBlade | código BEM de [Ning2014], usado como referencia numérica en los rotores IEA de 3.4 y 15 MW |
| CFD | dinámica de fluidos computacional |
| D&S | corrección de punta de velocidad inducida de Dag–Sørensen [DagSorensen2020] |
| DBEMT | teoría BEM dinámica (el modelo de retardo temporal de la inducción de AeroDyn) |
| FSI | interacción fluido–estructura |
| FVW | estela de vórtices libres |
| IEA 3.4 MW, IEA 15 MW, IEA 22 MW | rotores de referencia IEA Wind 3.4-130-RWT [Bortolotti2019], 15-240-RWT [Gaertner2020] y 22-280-RWT [Zahle2024]; RWT = aerogenerador de referencia |
| LES | simulación de grandes remolinos |
| LSSTQCOR, ROTPOW, EAEROTH, EAERORFB | nombres de canales de UAE: torque corregido del eje de baja velocidad, potencia del rotor, empuje aerodinámico, momento de flapeo aerodinámico en la raíz de la pala 1 (Tabla 2.2) |
| OLAF | el módulo de estela de vórtices libres de OpenFAST [OpenFAST-OLAF]; «reportado», «a partir de cargas» (derivado del eje en el rotor de 15 MW) e «integrado de fuerzas» son los tres valores de $C_P$/$C_T$ de OLAF de la Tabla 3.5, definidos en §3.1 (`RtFldCp`/`RtFldCt` son los canales de salida de campo del rotor de OpenFAST) |
| OpenFAST, AeroDyn | código aero-servo-elástico de NREL y su módulo de aerodinámica de elemento de pala [OpenFAST-AD]; `UA_Mod` selecciona el modelo de perfil no estacionario, `Wake_Mod` el modelo de estela |
| OSU | Oregon State University, fuente de la polar de S809 medida a $Re=10^6$ |
| definición de producción | la configuración de Phase VI de la Tabla 1.2: velocidad muestreada en el elemento (muestreo puntual) y corrección de punta cercana activada. Los conjuntos de ejecuciones IEA se nombran en la Tabla 3.2: «configuración IEA» (muestreo en anillo, sin corrección de punta cercana), «muestreo en anillo con la corrección de punta cercana» y la definición de producción |
| RA | aumento rotacional (modelos 3-D de retraso de la pérdida: Du–Selig [DuSelig1998], Chaviaropoulos–Hansen [ChaviaropoulosHansen2000]) |
| RANS, URANS | ecuaciones de Navier–Stokes promediadas de Reynolds (no estacionarias); el solver de las Secciones 2 y 3 es URANS con $k$–$\omega$ SST |
| intervalo de referencia; por encima del extremo superior, por debajo del inferior | el intervalo abarcado por los valores de una clase de referencias en el punto de operación de la CFD; una desviación es 100 (caso − extremo)/extremo con respecto al valor más alto (por encima del extremo superior) o más bajo (por debajo del extremo inferior), véase §3.1 |
| rev | revolución del rotor; «20 rev» una ejecución de 20 revoluciones |
| S809 | perfil de NREL de la pala de Phase VI |
| SOWFA | NREL Simulator fOr Wind Farm Applications, un código de línea actuadora de OpenFOAM (Churchfield et al.) |
| S, H (secuencias) | secuencia S de Phase VI (sondas de cinco orificios retiradas, orificios tapados) y H (sondas colocadas); los nombres de caso como S7 significan «secuencia S a 7 m/s»; I, T, U, J son las secuencias de pitch (no usadas aquí) |
| TSR | relación de velocidad de punta $\lambda=\Omega R/U_\infty$ |
| UAE | NREL Unsteady Aerodynamics Experiment; «Phase VI» su campaña con el rotor bipala en la sección de ensayo de NASA Ames [Hand2001] |
| WISDEM | herramienta de ingeniería de sistemas de NREL; su tabla de desempeño publicada es una referencia numérica de la Sección 3 |
| XFOIL | código de paneles viscoso–no viscoso que generó la tabla de presión de S809 de §2.8.1 |

## D.3 Etiquetas de ejecución

El cuerpo nombra las ejecuciones con etiquetas descriptivas. Esta tabla relaciona cada etiqueta con el nombre en los datos y en las notas de campaña anteriores. Las etiquetas de definición de modelo se explican en la Tabla 1.4 y en App. A.2.

**Phase VI** (las etiquetas siguen a App. B.2, Tabla B.3):

| etiqueta en el cuerpo | nombre en los datos |
| --- | --- |
| matriz de producción, ALM | `analysis-extension-m20-r20`; directorios de ejecución `alm-U<speed>-coarse-seq<S\|H>-var-tip-pitch-dag-sorensen-total-neartip-m20-r20` |
| matriz de producción, ASM | `analysis-extension-m20-r20-asm` (directorios `asm-…`) |
| ventana de promediado revoluciones 4–12 | `analysis-extension` |
| las definiciones anteriores conservadas (Tabla 2.19) | `ab-results-20261022` (v1.2); `t16t17-20261111` y `v13-matrix-compare` (v1.3 y v1.4 en las revoluciones 4–12) |
| estudio del ancho de proyección (Tabla 2.18) | `analysis/p14` (`alm-hubfix`, `asm-mf0p5`, `asm-mf1`, `asm-mf2`, `asm-mf4`) |
| ejecuciones de deposición del ASM a lo largo de la cuerda | `analysis/asm-v14-cpshape` (`H7-uniform`, `H7-cpshape`, `H7-cpshape-nc10`) |

**IEA 3.4, 15 y 22 MW** (tabla completa con directorios y bibliotecas: App. C.1, Tabla C.1):

| etiqueta en el cuerpo | nombre corto de ejecución (claves de `summary.json`, notas de campaña) |
| --- | --- |
| malla M0 (uniforme D/32), M1 (D/48), M2 (D/64) | `m0`, `m1`, `m2` |
| malla M3 (refinamiento snappy, 3.45 M celdas); la malla «L2» de las notas anteriores | `m3` |
| ALM, punta de Glauert, 20 rev | `m3` (mismo directorio que la malla M3, revoluciones 1–20) |
| ALM, punta de Glauert, continuación (revs 21–23) | `ctrl` |
| ALM, punta D&S, continuación (revs 21–23) | `ds_cont` |
| ALM, punta de Glauert + aumento rotacional, 20 rev | `ra` |
| ASM, punta de Glauert, 20 rev | `asm_g` |
| ASM, punta D&S, biblioteca sustituida | `asm_ds_pre` |
| ALM, punta D&S, 20 rev | `t19_alm` |
| ASM, punta D&S, 20 rev | `t19_asm` |
| ALM, punta D&S, góndola activada / desactivada (revs 24–26) | `nac_on`, `nac_off` |
| malla más fina (snappy, 0.94 m) y su comprobación de medio paso de tiempo | «L3» / «M4» y «M5» en notas anteriores; definidas, nunca lanzadas |
| ALM del IEA-22, punta D&S, configuración IEA (ejecución anterior, App. C.8) | `iea22mw-l2-ds` |
| **Ejecuciones de los tres rotores (v1.4)**: IEA 3.4/15/22 MW, ALM y ASM, muestreo en anillo con la corrección de punta cercana y la definición de producción (muestreo puntual), 20 rev (§3.7) | `turbinesFoam/validation/iea{34,15,22}mw/runs-v14/` en el worktree del informe (par en anillo de 15 MW: `20rev-{alm,asm}-v14`); generadas y lanzadas con el `scripts/slurm/v14-20rev.slurm` de cada paquete, de 8 a 15 h cada una en 96 rangos; los trabajos de Slurm están listados en `odd/tasks/validation-report.md` L14, L16 |

## D.4 Comandos de los generadores

Todas las tablas, figuras y valores generados en línea del informe los escriben tres generadores que leen salidas de ejecución y datos de referencia **no versionados y externos al checkout del repositorio** (D.5): el generador de Phase VI (Sección 2, Apéndice B), el generador IEA (Sección 3, Apéndice C) y el generador de resumen general (README, Secciones 1 y 4, este apéndice), que lee las *salidas* de los dos primeros (`figures/phasevi`, `figures/iea`) y, solo para la tabla de costo, los registros del solver. Los tres son de solo lectura sobre las raíces de datos, escriben solo bajo `--out`, informan de un conjunto de datos que no está en disco en lugar de sustituir un número, y actualizan los bloques de marcadores (comentarios HTML de la forma `BEGIN table:NAME` ... `END table:NAME` y `BEGIN value:PATH|FMT` ... `END value:PATH|FMT`) de los archivos Markdown nombrados por `--update-section`; el generador de resumen general resuelve rutas `phasevi/...`, `iea/...` y `overview/...`. Una segunda ejecución da los mismos bytes. **Ejecútense primero los generadores de Phase VI e IEA y después el de resumen general.** Ejecútese cada comando desde la raíz del repositorio del worktree del informe; sustitúyanse `<main checkout>`, `<tip-pitch worktree>` y `<openfast env>` por las raíces de D.5. Todo comando de Python en el nodo de acceso necesita `LD_PRELOAD=/usr/lib64/libz.so.1`, porque la `libz` del módulo arrastra una biblioteca de la que carece el nodo de acceso.

**Los archivos en español se actualizan con los mismos comandos**: cada `--update-section` se da una vez para el archivo en inglés y otra para su traducción en `es/` (los bloques de marcadores son idénticos byte a byte en los dos idiomas), de modo que las cifras de las dos versiones no pueden divergir. Un archivo cuyo marcador nombra una tabla que el generador ya no escribe hace fallar el comando.

Pruebas (fixtures sintéticos, sin datos de ejecución):

```sh
python3 -m pytest turbinesFoam/tests/reportPhaseVI turbinesFoam/tests/reportIEA turbinesFoam/tests/reportOverview -q
```

Phase VI (Sección 2 y App. B). `--strict` termina con código 1 cuando falta un conjunto de datos; `--chordwise-cases` es por defecto `S5,S7,S9,S10,H7`; `--tables-only` omite las figuras; `--analysis-root` y `--experiment-root` son por defecto el directorio de análisis versionado y el archivo del experimento del worktree que contiene el script. **`--archive-root` y `--openfast-env` son necesarios para reproducir los números versionados**: el primero es el archivo UAE6 con los registros brutos de 30 s (`parquet/`, `manifest.csv`) que sustentan la incertidumbre experimental de §2.2.3 (su valor por defecto, `<data root>/../../../articles/uae6`, es el mismo directorio cuando `--data-root` está en el checkout principal); el segundo es el prefijo de OpenFAST cuyo `bin/aerodyn_driver` calcula la sensibilidad al bloqueo, y sin él la cota de bloqueo recurre a la estimación U³ / U² y los números citados cambian:

```sh
python3 turbinesFoam/validation/phaseVI/scripts/reportPhaseVI.py \
    --data-root <main checkout>/turbinesFoam/validation/phaseVI/runs \
    --archive-root <main checkout>/turbinesFoam/articles/uae6 \
    --openfast-env <openfast env> \
    --out docs/validation-report/figures/phasevi \
    --update-section docs/validation-report/02-phasevi-validation.md \
    --update-section docs/validation-report/appendix-b-phasevi.md \
    --update-section docs/validation-report/es/02-phasevi-validation.md \
    --update-section docs/validation-report/es/appendix-b-phasevi.md \
    --strict
```

`figures/phasevi/manifest.md` lista cada conjunto de datos leído, cualquier conjunto de datos ausente y los títulos de las figuras; `figures/phasevi/summary.json` contiene los escalares que lee el generador de resumen general.

IEA (Sección 3 y App. C). `--update-section` es repetible y escribe todos los archivos o ninguno. **El generador IEA toma cuatro archivos `--update-section`, la Sección 3 y el Apéndice C en cada idioma.** `--store` es el almacén de referencias corregido y versionado del worktree del informe (su bloque `olaf-fvw` es la ejecución de OLAF de 15 revoluciones, App. C.7); sin él el almacén se lee de `<data-root>/analysis/spanwise-references.csv`. `--iea22-root` es el `turbinesFoam/validation/iea22mw` versionado del worktree del informe:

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
    --update-section docs/validation-report/appendix-c-iea.md \
    --update-section docs/validation-report/es/03-iea-numerical.md \
    --update-section docs/validation-report/es/appendix-c-iea.md
```

`figures/iea/summary.json` contiene cada escalar citado en la Sección 3; `figures/iea/data_availability.csv` lista los conjuntos de datos encontrados y los documentados como perdidos. Las ejecuciones de los tres rotores (D.3) se leen con `--iea34-root` y `--v14-iea15` (§3.7); un caso que sigue en ejecución se muestra como «pending» y se completa con una nueva ejecución simple.

Resumen general (README, Secciones 1 y 4, este apéndice). Escribe las tablas y figuras de costo, presupuesto, validez y ancho de proyección de `figures/overview/` y los escalares `figures/overview/summary.json`. `--blade-table` es por defecto las tablas de pala versionadas de los tres rotores; `--tables-only` omite las figuras. La tabla de costo lee los registros del solver (`--phasevi-runs`, `--iea-runs`, `--olaf-log`); sin ellos reutiliza el registro por ejecución `figures/overview/run_cost.csv` de la última ejecución que los tuvo, y sin ese registro no escribe ninguna tabla de costo:

```sh
python3 turbinesFoam/validation/tools/report_overview.py \
    --phasevi-dir docs/validation-report/figures/phasevi \
    --iea-dir docs/validation-report/figures/iea \
    --out docs/validation-report/figures/overview \
    --phasevi-runs <main checkout>/turbinesFoam/validation/phaseVI/runs \
    --iea-runs iea34=turbinesFoam/validation/iea34mw/runs-v14 \
    --iea-runs iea15=turbinesFoam/validation/iea15mw/runs-v14 \
    --iea-runs iea22=turbinesFoam/validation/iea22mw/runs-v14 \
    --olaf-log iea34=turbinesFoam/validation/iea34mw/runs/iea34mw-olaf-dp/run.log \
    --olaf-log iea15=<main checkout>/turbinesFoam/validation/iea15mw/reference/olaf-15rev/run_olaf.log \
    --olaf-log iea22=<tip-pitch worktree>/turbinesFoam/validation/iea22mw/runs/iea22mw-olaf-dp/run.log \
    --update-section docs/validation-report/README.md \
    --update-section docs/validation-report/01-models.md \
    --update-section docs/validation-report/04-validity-and-conclusions.md \
    --update-section docs/validation-report/appendix-d-glossary-reproduction.md \
    --update-section docs/validation-report/es/README.md \
    --update-section docs/validation-report/es/01-models.md \
    --update-section docs/validation-report/es/04-validity-and-conclusions.md \
    --update-section docs/validation-report/es/appendix-d-glossary-reproduction.md
```

Verificación de referencias. `report_refs.py` falla ante una referencia a una sección, tabla, figura o apéndice cuyo encabezado o pie no existe, ante una etiqueta definida dos veces y ante una clave bibliográfica citada pero no definida o definida pero nunca citada; lee los archivos en español de la misma manera. `--index` imprime, para cada clave de `references.md`, los archivos que la citan:

```sh
python3 turbinesFoam/validation/tools/report_refs.py docs/validation-report
python3 turbinesFoam/validation/tools/report_refs.py docs/validation-report/es
```

No se edite nunca dentro de un bloque de marcadores a mano; cámbiese el generador y regenérese. Las figuras se cambian en el generador, nunca como ediciones de imagen. Las herramientas están registradas en `turbinesFoam/validation/tools/README.md`.

## D.5 Raíces de datos

Las salidas de ejecución no están versionadas y residen fuera del worktree del informe. `<main checkout>` es `/scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins`; `<tip-pitch worktree>` es `<main checkout>/.worktrees/tip-pitch`.

| datos | ubicación |
| --- | --- |
| Matriz de producción de Phase VI y salidas de análisis | `<main checkout>/turbinesFoam/validation/phaseVI/runs/` (`analysis-extension-m20-r20`, `analysis-extension-m20-r20-asm`, `analysis-extension`, `ab-results-20261022`, `t16t17-20261111`, `v13-matrix-compare`) |
| Análisis versionado de Phase VI (curva S del BEM, estudio del ancho de proyección, deposición del ASM) | `turbinesFoam/validation/phaseVI/analysis/` del worktree del informe |
| Tablas del experimento de Phase VI | `turbinesFoam/validation/phaseVI/data/experiment/uae6-archive/` del worktree del informe (extracción documentada en su `PROVENANCE.md`; conjunto de datos [UAE6data]) |
| Ejecuciones de Phase VI fuera del checkout principal (definiciones anteriores conservadas) | `<tip-pitch worktree>/turbinesFoam/validation/phaseVI/{runs-t5,runs-t5-fix,runs-t20,analysis/*}` y los worktrees de ejecución `.worktrees/{g1,g2,g3,v13,v14,v14b,v15,v15b}-runs` |
| Serie de mallas del IEA-15 y ejecuciones con punta de Glauert | `<main checkout>/turbinesFoam/validation/iea15mw/runs/` |
| Ejecuciones D&S de 20 revoluciones del IEA-15 | `<tip-pitch worktree>/turbinesFoam/validation/iea15mw/runs-t19/` |
| Referencias OpenFAST/OLAF/BEM del IEA-15 | `<main checkout>/turbinesFoam/validation/iea15mw/reference/` (`olaf-15rev`, `bem-15rev`) |
| Almacén de referencias, tabla de pala y polares del IEA-15 | `turbinesFoam/validation/iea15mw/analysis/spanwise-references.csv`, `data/iea15mw_blade.csv`, `data/polars/` (versionados) |
| Registros brutos de 30 s de UAE6 y manifiesto (incertidumbre experimental, `--archive-root`) | `<main checkout>/turbinesFoam/articles/uae6/` (`parquet/`, 839 archivos, `manifest.csv`; no versionado) |
| Prefijo de OpenFAST para la estimación de bloqueo (`--openfast-env`) | `<openfast env>` = `/scratch/leahk/eduardo.donestevez/openfast-5.0.0-dp` (`bin/aerodyn_driver`, OpenFAST v5.0.0, doble precisión) |
| registros del solver de las ejecuciones de producción (tabla de costo) | Phase VI: `<main checkout>/turbinesFoam/validation/phaseVI/runs/{alm,asm}-U*-m20-r20/log.pimpleFoam`; IEA: `turbinesFoam/validation/iea{34,15,22}mw/runs-v14/*/log.pimpleFoam` del worktree del informe; el registro por ejecución `figures/overview/run_cost.csv` está versionado |
| Registros de las ejecuciones de OpenFAST OLAF (tabla de costo) | 3.4 MW: `turbinesFoam/validation/iea34mw/runs/iea34mw-olaf-dp/run.log` del worktree del informe; 15 MW: `<main checkout>/turbinesFoam/validation/iea15mw/reference/olaf-15rev/run_olaf.log`; 22 MW: `<tip-pitch worktree>/turbinesFoam/validation/iea22mw/runs/iea22mw-olaf-dp/run.log` |
| Ejecuciones y referencias del IEA-22 | `<tip-pitch worktree>/turbinesFoam/validation/iea22mw/runs/`; `turbinesFoam/validation/iea22mw/analysis/` versionado |
| ejecuciones de los tres rotores (v1.4), 3.4/15/22 MW | `turbinesFoam/validation/iea{34,15,22}mw/runs-v14/` del worktree del informe |
| biblioteca de artículos, registro de referencias, checkout de OpenFAST | `<main checkout>/turbinesFoam/articles/`, `REFERENCES.md`, `refs/openfast/` (no versionados; OpenFAST v5.0.0) |

Los conjuntos de datos que no están en disco los enumeran los generadores (`figures/phasevi/manifest.md`, `figures/iea/data_availability.csv`) y nunca se sustituyen; App. B.2 y C.2 indican cuáles se perdieron.
