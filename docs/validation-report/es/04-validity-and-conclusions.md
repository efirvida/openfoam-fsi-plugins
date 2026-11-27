# 4 Viabilidad para la producción científica

**Pregunta y respuesta.** *Pregunta:* ¿puede usarse la línea actuadora (ALM) y la superficie actuadora (ASM) de turbinesFoam para producir resultados de una publicación científica, para qué usos, y qué pediría todavía un revisor? *Respuesta:* para flujo estacionario, uniforme, alineado y adherido en un rotor de regulación por pérdida, sí, como resultado de consistencia: con la definición de producción (§1.2, Tabla 1.2) la potencia y el empuje a 5–7 m/s en el rotor NREL Phase VI quedan dentro de ±10 % de la medición en <!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> de <!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> comparaciones independientes, y también la fuerza normal de la parte exterior de la pala hasta 10 m/s. No para flujo en pérdida, la estación de raíz, la potencia de rotores grandes (de +<!-- BEGIN value:iea/multigeom/headline/alm_point/cp_top_min_pct|.1f -->15.0<!-- END value:iea/multigeom/headline/alm_point/cp_top_min_pct|.1f --> a +<!-- BEGIN value:iea/multigeom/headline/alm_point/cp_top_max_pct|.1f -->20.2<!-- END value:iea/multigeom/headline/alm_point/cp_top_max_pct|.1f --> % por encima del extremo superior del intervalo de OLAF en los rotores IEA de 3.4, 15 y 22 MW), ni nada que involucre la estela o una pala flexible, que este informe no prueba. La configuración se eligió con los mismos datos, con una malla y un paso de tiempo, de modo que lo que puede publicarse hoy es una evaluación de métodos publicados, no un método nuevo (§4.7).

Guía de lectura: §4.1 usos previstos y su estado (la Tabla 4.1 es el veredicto); §4.2 la evidencia detrás de cada afirmación; §4.3 qué tamaño tiene cada fuente de error frente al criterio de ±10 %; §4.4 qué cuesta una ejecución; §4.5 qué puede reproducirse; §4.6 limitaciones; §4.7 qué es publicable y las vías; §4.8 puntos abiertos; §5 conclusiones. Cada número se genera a partir de las salidas de las Secciones 2 y 3 (App. D.4) y lleva su fuente.

## 4.1 Usos previstos y rango de validez

«Listo» significa que la evidencia respalda el uso cuantitativo dentro del rango indicado; «condicional» significa utilizable con la salvedad indicada; «no respaldado» significa que la evidencia contradice el uso o que se sabe que el modelo carece de la física; «no probado» significa que este informe no contiene evidencia. «Dentro del criterio» es |simulación − experimento| / experimento ≤ <!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> % (§2.1), un criterio de ingeniería, no una incertidumbre experimental. Las filas de Phase VI son comparaciones con mediciones; las filas IEA son de código a código (§3.1).

**Tabla 4.1. Usos previstos de la definición de producción, el estado que respalda la evidencia y su base.**

| uso | estado | evidencia | rango y salvedad | dónde |
| --- | --- | --- | --- | --- |
| Potencia y empuje, flujo adherido (Phase VI, 5–7 m/s, S y H) | listo, como consistencia | <!-- BEGIN value:phasevi/headline/attached/power/within|d -->6<!-- END value:phasevi/headline/attached/power/within|d --> de <!-- BEGIN value:phasevi/headline/attached/power/n|d -->6<!-- END value:phasevi/headline/attached/power/n|d --> comparaciones de potencia y <!-- BEGIN value:phasevi/headline/attached/thrust/within|d -->6<!-- END value:phasevi/headline/attached/thrust/within|d --> de <!-- BEGIN value:phasevi/headline/attached/thrust/n|d -->6<!-- END value:phasevi/headline/attached/thrust/n|d --> de empuje dentro del criterio; error medio <!-- BEGIN value:phasevi/headline/attached/power/mean_error_pct|+.1f -->-3.7<!-- END value:phasevi/headline/attached/power/mean_error_pct|+.1f --> % (potencia) y <!-- BEGIN value:phasevi/headline/attached/thrust/mean_error_pct|+.1f -->-2.2<!-- END value:phasevi/headline/attached/thrust/mean_error_pct|+.1f --> % (empuje); dentro de la incertidumbre experimental combinada con k = 1 en <!-- BEGIN value:phasevi/uncertainty/attached/power/within_combined|d -->6<!-- END value:phasevi/uncertainty/attached/power/within_combined|d --> de <!-- BEGIN value:phasevi/uncertainty/attached/power/n_combined|d -->6<!-- END value:phasevi/uncertainty/attached/power/n_combined|d --> (potencia) y <!-- BEGIN value:phasevi/uncertainty/attached/thrust/within_combined|d -->4<!-- END value:phasevi/uncertainty/attached/thrust/within_combined|d --> de <!-- BEGIN value:phasevi/uncertainty/attached/thrust/n_combined|d -->6<!-- END value:phasevi/uncertainty/attached/thrust/n_combined|d --> (empuje) | configuración elegida con estos datos; una malla, un paso de tiempo; bloqueo del túnel no simulado | §2.4, Tablas 2.11, 2.13 |
| Fuerza normal en la parte exterior de la pala (r/R 0.80, 0.95; 5–10 m/s) | listo, como consistencia | dentro del criterio en r/R 0.80 en <!-- BEGIN value:phasevi/cn_stats/attached/0.80/within|d -->6<!-- END value:phasevi/cn_stats/attached/0.80/within|d --> de <!-- BEGIN value:phasevi/cn_stats/attached/0.80/n|d -->6<!-- END value:phasevi/cn_stats/attached/0.80/n|d --> casos adheridos y <!-- BEGIN value:phasevi/cn_stats/transitional/0.80/within|d -->6<!-- END value:phasevi/cn_stats/transitional/0.80/within|d --> de <!-- BEGIN value:phasevi/cn_stats/transitional/0.80/n|d -->6<!-- END value:phasevi/cn_stats/transitional/0.80/n|d --> transicionales; en r/R 0.95 en <!-- BEGIN value:phasevi/cn_stats/attached/0.95/within|d -->6<!-- END value:phasevi/cn_stats/attached/0.95/within|d --> de <!-- BEGIN value:phasevi/cn_stats/attached/0.95/n|d -->6<!-- END value:phasevi/cn_stats/attached/0.95/n|d --> y <!-- BEGIN value:phasevi/cn_stats/transitional/0.95/within|d -->6<!-- END value:phasevi/cn_stats/transitional/0.95/within|d --> de <!-- BEGIN value:phasevi/cn_stats/transitional/0.95/n|d -->6<!-- END value:phasevi/cn_stats/transitional/0.95/n|d --> | $c_n$ integrado de la presión en cinco estaciones; en r/R 0.80 el primer punto fuera de la banda está en un ángulo de ataque de <!-- BEGIN value:phasevi/alpha/station_0.80/first_outside_deg|.1f -->20.6<!-- END value:phasevi/alpha/station_0.80/first_outside_deg|.1f -->° | §2.5, Tabla 2.15 |
| Fuerza normal en el interior (r/R 0.30–0.63) | condicional en r/R 0.47–0.63; no respaldado en r/R 0.30 | adherido: r/R 0.47 dentro del criterio en <!-- BEGIN value:phasevi/cn_stats/attached/0.47/within|d -->6<!-- END value:phasevi/cn_stats/attached/0.47/within|d --> de <!-- BEGIN value:phasevi/cn_stats/attached/0.47/n|d -->6<!-- END value:phasevi/cn_stats/attached/0.47/n|d -->, r/R 0.63 en <!-- BEGIN value:phasevi/cn_stats/attached/0.63/within|d -->4<!-- END value:phasevi/cn_stats/attached/0.63/within|d --> de <!-- BEGIN value:phasevi/cn_stats/attached/0.63/n|d -->6<!-- END value:phasevi/cn_stats/attached/0.63/n|d -->, r/R 0.30 en <!-- BEGIN value:phasevi/cn_stats/attached/0.30/within|d -->1<!-- END value:phasevi/cn_stats/attached/0.30/within|d --> de <!-- BEGIN value:phasevi/cn_stats/attached/0.30/n|d -->6<!-- END value:phasevi/cn_stats/attached/0.30/n|d --> | el aumento rotacional está desactivado en la definición de producción | §2.5.1, Tabla 2.11 |
| Potencia y empuje, flujo transicional (8–10 m/s) | condicional | potencia <!-- BEGIN value:phasevi/headline/transitional/power/within|d -->3<!-- END value:phasevi/headline/transitional/power/within|d --> de <!-- BEGIN value:phasevi/headline/transitional/power/n|d -->6<!-- END value:phasevi/headline/transitional/power/n|d --> y empuje <!-- BEGIN value:phasevi/headline/transitional/thrust/within|d -->4<!-- END value:phasevi/headline/transitional/thrust/within|d --> de <!-- BEGIN value:phasevi/headline/transitional/thrust/n|d -->6<!-- END value:phasevi/headline/transitional/thrust/n|d --> dentro del criterio; errores medios <!-- BEGIN value:phasevi/headline/transitional/power/mean_error_pct|+.1f -->-9.7<!-- END value:phasevi/headline/transitional/power/mean_error_pct|+.1f --> % y <!-- BEGIN value:phasevi/headline/transitional/thrust/mean_error_pct|+.1f -->-7.4<!-- END value:phasevi/headline/transitional/thrust/mean_error_pct|+.1f --> % | un error dentro del criterio puede ocultar una carga interior errónea | §2.4, §2.5.1 |
| Potencia y empuje en pérdida (≥ 13 m/s) | no respaldado | error de potencia de <!-- BEGIN value:phasevi/headline/stalled/power/min_error_pct|+.1f -->-85.8<!-- END value:phasevi/headline/stalled/power/min_error_pct|+.1f --> a <!-- BEGIN value:phasevi/headline/stalled/power/max_error_pct|+.1f -->-30.6<!-- END value:phasevi/headline/stalled/power/max_error_pct|+.1f --> %, de empuje de <!-- BEGIN value:phasevi/headline/stalled/thrust/min_error_pct|+.1f -->-27.4<!-- END value:phasevi/headline/stalled/thrust/min_error_pct|+.1f --> a <!-- BEGIN value:phasevi/headline/stalled/thrust/max_error_pct|+.1f -->-11.0<!-- END value:phasevi/headline/stalled/thrust/max_error_pct|+.1f --> %; solo la secuencia S | el BEM de AeroDyn con los mismos datos de perfil también queda bajo (media <!-- BEGIN value:phasevi/bem/stalled/power_bem_mean_pct|+.1f -->-42.9<!-- END value:phasevi/bem/stalled/power_bem_mean_pct|+.1f --> % frente a <!-- BEGIN value:phasevi/bem/stalled/power_production_mean_pct|+.1f -->-62.4<!-- END value:phasevi/bem/stalled/power_production_mean_pct|+.1f --> %); el resto no está aislado | §2.5.2, §2.6.1, Tabla 2.16 |
| Distribución de presión a lo largo de la cuerda | no respaldado (solo diagnóstico) | reconstruida a partir del estado del elemento y escalada a $c_n$; concuerda en forma por construcción | no es una validación de un campo de presión de CFD | §2.8.1, Tablas 2.21, 2.22 |
| Empuje y carga normal de rotores grandes (IEA 3.4, 15, 22 MW) | condicional | empuje dentro del intervalo de OLAF, o a pocos puntos porcentuales de él; en el rotor de 15 MW el ángulo de ataque y $c_n$ concuerdan con OLAF a lo largo de la pala | código a código, solo punto nominal, una malla y una regla de paso de tiempo por rotor | §3.4, §3.5, §3.7, Tablas 3.8, 3.12 |
| Potencia de rotores grandes (IEA 3.4, 15, 22 MW) | no respaldado | definición de producción (muestreo puntual) de +<!-- BEGIN value:iea/multigeom/headline/alm_point/cp_top_min_pct|.1f -->15.0<!-- END value:iea/multigeom/headline/alm_point/cp_top_min_pct|.1f --> a +<!-- BEGIN value:iea/multigeom/headline/alm_point/cp_top_max_pct|.1f -->20.2<!-- END value:iea/multigeom/headline/alm_point/cp_top_max_pct|.1f --> % por encima del extremo superior del intervalo de OLAF; muestreo en anillo de +<!-- BEGIN value:iea/multigeom/headline/alm_ring/cp_top_min_pct|.1f -->5.9<!-- END value:iea/multigeom/headline/alm_ring/cp_top_min_pct|.1f --> a +<!-- BEGIN value:iea/multigeom/headline/alm_ring/cp_top_max_pct|.1f -->7.5<!-- END value:iea/multigeom/headline/alm_ring/cp_top_max_pct|.1f --> % | por encima de toda referencia; la referencia de OLAF no cierra y su intervalo es ancho (§4.3) | §3.7, Tablas 3.12, 3.15 |
| ASM en lugar del ALM | condicional | Phase VI: como máximo <!-- BEGIN value:phasevi/asm_vs_alm/max_abs_power_pp|.2f -->0.42<!-- END value:phasevi/asm_vs_alm/max_abs_power_pp|.2f --> pp en el error de potencia; rotores IEA: de <!-- BEGIN value:iea/multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f -->-4.0<!-- END value:iea/multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f --> a <!-- BEGIN value:iea/multigeom/headline/asm_over_alm_point/cp_max_pct|+.1f -->-1.8<!-- END value:iea/multigeom/headline/asm_over_alm_point/cp_max_pct|+.1f --> % en $C_P$ frente al ALM con muestreo puntual, de <!-- BEGIN value:iea/multigeom/headline/asm_over_alm_ring/cp_min_pct|+.1f -->+5.5<!-- END value:iea/multigeom/headline/asm_over_alm_ring/cp_min_pct|+.1f --> a <!-- BEGIN value:iea/multigeom/headline/asm_over_alm_ring/cp_max_pct|+.1f -->+7.6<!-- END value:iea/multigeom/headline/asm_over_alm_ring/cp_max_pct|+.1f --> % frente al ALM con muestreo en anillo (criterio fijado de antemano: 3 %) | el ASM ignora el ajuste de muestreo; cuerda de <!-- BEGIN value:overview/scaling/iea22/chord_cells_min|.1f -->0.8<!-- END value:overview/scaling/iea22/chord_cells_min|.1f -->–<!-- BEGIN value:overview/scaling/iea34/chord_cells_max|.1f -->4.2<!-- END value:overview/scaling/iea34/chord_cells_max|.1f --> celdas en las mallas IEA (r/R 0.30–0.95); sin ejecución en malla más fina | §2.4.4, §3.6, §3.7, Tabla 3.13 |
| Estela y estructura de campo lejano | no probado | ninguna: no se compara ninguna medición ni referencia de estela | las cargas están validadas, la estela que producen no | §4.6 |
| Guiñada, inclinación, cizalladura, turbulencia, cargas no estacionarias, pérdida dinámica | no probado | ninguna: los casos son estacionarios, uniformes y alineados | la física fuera de diseño está desactivada en la definición de producción | §1.8 |
| Acoplamiento con un solver estructural (FSI) | no probado | ninguna: este informe es solo de fluido, con palas rígidas | fuera del alcance de este informe; el límite de acoplamiento es preCICE | §1.8 |

Los números que sustentan las primeras nueve filas están en las Tablas 4.2 y 4.3 y en la Fig. 4.1.

<!-- BEGIN table:validity_phasevi|Table 4.2 -->
**Table 4.2. Phase VI against the measurement by regime (production definition, ALM)**

| regime | speeds [m/s] | power within | thrust within | mean power error [%] | mean thrust error [%] | power error range [%] | thrust error range [%] | c_n within | power within k=1 uncertainty | thrust within k=1 uncertainty | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| attached | 5 to 7 | 6 of 6 | 6 of 6 | -3.7 | -2.2 | -7.4 to -1.5 | -8.4 to +0.8 | 23 of 30 | 6 of 6 | 4 of 6 | within |
| transitional | 8 to 10 | 3 of 6 | 4 of 6 | -9.7 | -7.4 | -15.5 to -3.7 | -11.9 to -2.8 | 16 of 30 | 0 of 6 | 0 of 6 | partly within |
| stalled | 13 to 25 | 0 of 4 | 0 of 4 | -62.4 | -20.5 | -85.8 to -30.6 | -27.4 to -11.0 | 8 of 20 | 0 of 4 | 0 of 4 | outside |

*Source: `figures/overview/validity_phasevi.csv`.*
<!-- END table:validity_phasevi|Table 4.2 -->

<!-- BEGIN table:validity_iea|Table 4.3 -->
**Table 4.3. IEA rotors against the OpenFAST/OLAF interval (20 revolutions, near-tip correction on; point sampling is the Phase VI production definition, ring sampling the IEA sampling)**

| turbine | model | C_P over OLAF top [%] | C_P over OLAF bottom [%] | C_P over the reference spread | C_T against the OLAF interval | C_T over OLAF top [%] |
|---|---|---|---|---|---|---|
| IEA 3.4 MW | ALM, ring sampling | +7.5 | +9.4 | 0.84 | above | +0.4 |
| IEA 3.4 MW | ALM, point sampling (production) | +20.2 | +22.2 | 2.25 | above | +3.9 |
| IEA 3.4 MW | ASM (any sampling) | +15.4 | +17.4 | 1.72 | above | +2.2 |
| IEA 15 MW | ALM, ring sampling | +5.9 | +11.1 | 0.45 | inside | -8.8 |
| IEA 15 MW | ALM, point sampling (production) | +16.9 | +22.6 | 1.29 | inside | -5.5 |
| IEA 15 MW | ASM (any sampling) | +14.0 | +19.6 | 1.07 | inside | -6.5 |
| IEA 22 MW | ALM, ring sampling | +7.0 | +9.8 | 2.78 | inside | -0.8 |
| IEA 22 MW | ALM, point sampling (production) | +15.0 | +17.9 | 5.89 | above | +2.2 |
| IEA 22 MW | ASM (any sampling) | +12.9 | +15.8 | 5.08 | above | +1.3 |

*Source: `figures/overview/validity_iea.csv`.*
<!-- END table:validity_iea|Table 4.3 -->

![Mapa de validez: error de Phase VI frente a la velocidad de viento con la incertidumbre experimental, y exceso de potencia IEA](../figures/overview/fig_validity_map.png)

*Fig. 4.1 — mapa de validez. Izquierda y centro: error de potencia y de empuje del ALM frente a la velocidad de viento, secuencias S y H, con la incertidumbre experimental con k = 1 de §2.2.3; las bandas sombreadas son los regímenes de flujo de §2.9.1 y las líneas discontinuas el criterio de ±<!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> %. Derecha: exceso de $C_P$ sobre el extremo superior del intervalo de OLAF de las nueve ejecuciones IEA distintas (la barra del ASM es la misma ejecución para cualquiera de los dos ajustes de muestreo).*

**Lectura.** Hay que distinguir dos regímenes del mismo modelo. En Phase VI la definición de producción funciona con $\epsilon/c$ = <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f -->–<!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f -->, con la cuerda de <!-- BEGIN value:overview/scaling/pv/chord_cells_min|.1f -->1.2<!-- END value:overview/scaling/pv/chord_cells_min|.1f -->–<!-- BEGIN value:overview/scaling/pv/chord_cells_max|.1f -->2.3<!-- END value:overview/scaling/pv/chord_cells_max|.1f --> celdas de ancho, y con el paso de tiempo de Phase VI; en las mallas IEA funciona con $\epsilon/c$ = <!-- BEGIN value:overview/scaling/iea34/eps_over_c_min|.2f -->0.48<!-- END value:overview/scaling/iea34/eps_over_c_min|.2f -->–<!-- BEGIN value:overview/scaling/iea22/eps_over_c_max|.2f -->2.58<!-- END value:overview/scaling/iea22/eps_over_c_max|.2f --> (Tabla 1.5), con la regla de paso de tiempo de IEA y con la torre activada (Tabla 3.3). Los resultados IEA prueban, por tanto, la misma formulación en otras geometrías y mallas; no son una repetición del montaje de Phase VI.

## 4.2 La evidencia detrás de cada afirmación

La evidencia es de cuatro tipos, en orden decreciente de lo que puede establecer. Solo el segundo y el tercero existen en este informe.

**Tabla 4.4. Escalera de evidencia: qué puede establecer cada tipo de evidencia y qué existe aquí.**

| tipo | qué establece | qué existe aquí | qué no puede establecer |
| --- | --- | --- | --- |
| Verificación (el código resuelve sus ecuaciones, convergido numéricamente) | la implementación es correcta y el error numérico está acotado | un cribado en el rotor IEA de 15 MW (malla, un par de pasos de tiempo, revoluciones; §3.3); la ventana de promediado y la dispersión por revolución de las <!-- BEGIN value:phasevi/history/runs|d -->32<!-- END value:phasevi/history/runs|d --> ejecuciones de producción de Phase VI (§2.3.3); un BEM de AeroDyn con las polares de Phase VI como comprobación cruzada (§2.6.1) | una convergencia de malla o de paso de tiempo de la definición de producción: no existe ninguna (Tabla 4.5) |
| Validación frente a mediciones | el modelo reproduce una magnitud física dentro de una incertidumbre | NREL Phase VI secuencias S y H, 5–25 m/s, potencia, empuje, cinco estaciones de $c_n$ a lo largo de la envergadura, presión a lo largo de la cuerda (§2) | predicción: la configuración se eligió con estos datos; no son independientes entre sí |
| Comparación de código a código | la cadena de implementación concuerda con otros códigos con entradas compartidas | IEA 3.4, 15, 22 MW frente a OpenFAST BEM y OLAF, CCBlade y WISDEM (§3) | corrección física: las referencias comparten las polares y son ellas mismas inciertas (§4.3) |
| Validación con conjunto reservado (configuración congelada, datos nuevos) | capacidad predictiva fuera de muestra | ninguna: las secuencias de pitch, las de guiñada y un segundo experimento no se ejecutan | — |

Cada afirmación de la Tabla 4.1 se apoya en un peldaño: las filas de flujo adherido y de parte exterior de la pala en la validación frente a mediciones tras una elección a posteriori, las filas IEA en la comparación de código a código y las filas marcadas «no probado» en ninguno. Una afirmación sube de peldaño solo con ejecuciones nuevas (§4.8).

## 4.3 Presupuesto de error e incertidumbre

La Tabla 4.5 lista toda fuente de variación que pudo medirse a partir de resultados existentes, en la unidad de la magnitud que afecta, frente al criterio de ±<!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> %. La unidad difiere entre los dos ámbitos: puntos porcentuales del error de potencia de Phase VI, por ciento de $C_P$ en los rotores IEA. La malla y el paso de tiempo figuran como «no evaluado» donde no existe ninguna ejecución. Los grupos son numéricos (ventana, iteración, malla, paso de tiempo), de modelado (elecciones dentro del modelo), experimentales (la medición) y de referencia (la referencia numérica con la que se comparan los rotores IEA).

<!-- BEGIN table:budget|Table 4.5 -->
**Table 4.5. Sensitivity and uncertainty budget against the +-10 % criterion (magnitudes in percentage points of the power error for Phase VI and in percent of C_P for the IEA rotors)**

| scope | group | source of variation | magnitude | unit | fraction of 10 % | basis |
|---|---|---|---|---|---|---|
| Phase VI | numerical | averaging window inside the production runs (earlier / later window) | 0.09 | pp | 0.01 | largest change of the power error between the production window and the two shifted windows |
| Phase VI | numerical | window of the earlier matrix (revolutions 4 to 12) against the production window | 1.61 | pp | 0.16 | largest shift of the power error over the 12 compared cases; includes the start-up transient |
| Phase VI | numerical | mesh refinement | n/a | pp | n/a | not assessed: the production definition has one mesh |
| Phase VI | numerical | time step | n/a | pp | n/a | not assessed: the production definition has one time step |
| Phase VI | modelling | projection width epsilon/h from 1 to 8 (earlier definition, 4 revolutions, unconverged) | 7.53 | pp | 0.75 | change of the ASM power error across the width study |
| Phase VI | modelling | near-tip correction F_Cl on / off, attached flow | 3.95 | pp | 0.40 | largest change of the power error (revolutions 4 to 12 and the production window at S5) |
| Phase VI | modelling | ASM instead of ALM | 0.42 | pp | 0.04 | largest power-error difference over the 16 pairs |
| Phase VI | experimental | repeatability of the 30-s records (attached, power) | 1.63 | % | 0.16 | largest file-to-file standard deviation |
| Phase VI | experimental | tunnel blockage bound (attached, power) | 7.74 | % | 0.77 | AeroDyn-BEM sensitivity of power to the inflow, or the U^3 bound without it; the largest speed |
| Phase VI | experimental | difference between sequences S and H (power) | 4.96 | % | 0.50 | largest |S - H| / mean; a second, non-independent proxy |
| IEA | numerical | window of the 2-revolution mean and Aitken asymptote (nine runs) | 0.46 | % | 0.05 | largest deviation of a window mean or of the asymptote from the reported mean |
| IEA | numerical | mesh screening, finest pair (revolution 4) | 0.29 | % | 0.03 | change of C_P from the second finest to the finest mesh; the four meshes are not one family |
| IEA | numerical | time step halved (one pair, one mesh) | 0.35 | % | 0.04 | direct change of C_P |
| IEA | modelling | Dag-Sorensen tip against Glauert tip (ALM, 20 revolutions) | 5.07 | % | 0.51 | change of C_P, same mesh and time step |
| IEA | modelling | near-tip correction F_Cl on / off (15 MW, ring sampling) | 0.20 | % | 0.02 | change of C_P |
| IEA | modelling | point sampling instead of ring sampling (ALM) | 11.73 | % | 1.17 | change of C_P; 7.4 to 11.7 % over the three rotors |
| IEA | modelling | ASM over ALM, ring sampling | 7.60 | % | 0.76 | largest change of C_P over the three rotors |
| IEA | modelling | ASM against ALM, point sampling | 3.98 | % | 0.40 | largest change of C_P over the three rotors |
| IEA | modelling | rotational augmentation on (15 MW, Glauert tip) | 0.74 | % | 0.07 | change of C_P |
| IEA | reference | code-to-code spread of the references (OLAF, CCBlade, WISDEM) | 15.03 | % | 1.50 | largest highest-to-lowest C_P spread over the three rotors |
| IEA | reference | width of the OLAF interval (reported, loads, force-integrated) | 4.92 | % | 0.49 | largest interval width over the three rotors |

*Source: `figures/overview/budget.csv`.*
<!-- END table:budget|Table 4.5 -->

![Presupuesto de sensibilidad e incertidumbre](../figures/overview/fig_budget.png)

*Fig. 4.2 — el presupuesto de la Tabla 4.5, ordenado por magnitud dentro de cada ámbito, en eje logarítmico; la línea discontinua es el criterio de ±<!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> %.*

**Lectura.** En Phase VI la ventana de promediado no es un término limitante (<!-- BEGIN value:overview/budget/pv_window/magnitude|.2f -->0.09<!-- END value:overview/budget/pv_window/magnitude|.2f --> pp dentro de las ejecuciones de producción; <!-- BEGIN value:overview/budget/pv_window_shift/magnitude|.1f -->1.6<!-- END value:overview/budget/pv_window_shift/magnitude|.1f --> pp frente a la matriz anterior, que incluía el arranque). Los términos identificados que se acercan al criterio son la cota de bloqueo del túnel (<!-- BEGIN value:overview/budget/pv_blockage/magnitude|.1f -->7.7<!-- END value:overview/budget/pv_blockage/magnitude|.1f --> %), el ancho de proyección (<!-- BEGIN value:overview/budget/pv_epsilon/magnitude|.1f -->7.5<!-- END value:overview/budget/pv_epsilon/magnitude|.1f --> pp, una definición temprana) y la diferencia entre las secuencias S y H (<!-- BEGIN value:overview/budget/pv_sequence/magnitude|.1f -->5.0<!-- END value:overview/budget/pv_sequence/magnitude|.1f --> %). El error medio de potencia en flujo adherido de <!-- BEGIN value:phasevi/headline/attached/power/mean_error_pct|+.1f -->-3.7<!-- END value:phasevi/headline/attached/power/mean_error_pct|+.1f --> % es menor que cada uno de ellos: la concordancia es consistente con la medición, y los datos no pueden ordenar variantes de modelo cuyo efecto es de unos pocos puntos porcentuales (la corrección de punta cercana cambia la potencia en flujo adherido hasta <!-- BEGIN value:overview/budget/pv_fcl/magnitude|.1f -->4.0<!-- END value:overview/budget/pv_fcl/magnitude|.1f --> pp; se adoptó con evidencia de carga en la punta de los mismos datos y su efecto queda dentro del presupuesto). En los rotores IEA los términos numéricos son como máximo <!-- BEGIN value:overview/budget/iea_window/magnitude|.1f -->0.5<!-- END value:overview/budget/iea_window/magnitude|.1f --> % en $C_P$, mientras que las elecciones de modelado mueven $C_P$ en <!-- BEGIN value:overview/budget/iea_tip/magnitude|.1f -->5.1<!-- END value:overview/budget/iea_tip/magnitude|.1f --> % (tratamiento de punta), <!-- BEGIN value:overview/budget/iea_asm_ring/magnitude|.1f -->7.6<!-- END value:overview/budget/iea_asm_ring/magnitude|.1f --> % (ASM sobre ALM) y <!-- BEGIN value:overview/budget/iea_sampling/magnitude|.1f -->11.7<!-- END value:overview/budget/iea_sampling/magnitude|.1f --> % (muestreo puntual frente a anillo), y las propias referencias se dispersan en <!-- BEGIN value:overview/budget/iea_reference_spread/magnitude|.1f -->15.0<!-- END value:overview/budget/iea_reference_spread/magnitude|.1f --> % entre códigos (<!-- BEGIN value:overview/budget/iea_olaf_width/magnitude|.1f -->4.9<!-- END value:overview/budget/iea_olaf_width/magnitude|.1f --> % dentro de OLAF). Un exceso de potencia del tamaño encontrado en los rotores IEA no puede, por tanto, atribuirse a una sola causa con los datos existentes (§3.8).

## 4.4 Costo

Una ejecución de producción es una ejecución de 20 revoluciones en <!-- BEGIN value:overview/cost/pv/alm/nprocs_median|.0f -->84<!-- END value:overview/cost/pv/alm/nprocs_median|.0f --> a <!-- BEGIN value:overview/cost/iea15/alm_point/nprocs|.0f -->96<!-- END value:overview/cost/iea15/alm_point/nprocs|.0f --> rangos. La Tabla 4.6 da el costo medido de cada ejecución de producción a partir de su registro del solver: horas de reloj, horas-núcleo por revolución y el tiempo de reloj por paso y por millón de celdas; OpenFAST OLAF se ejecuta en un núcleo y se lista como escala. Las ejecuciones de Phase VI usan un paso de 1 ms; las IEA usan la regla de paso de IEA (§3.2.3), de modo que el costo por paso y por celda no es comparable entre los dos conjuntos.

<!-- BEGIN table:cost|Table 4.6 -->
**Table 4.6. Solver cost per revolution of the production runs**

| run | cells | ranks | core-h per revolution | wall s per step per Mcell | wall h |
|---|---|---|---|---|---|
| Phase VI ALM, 16 runs | 6.67 M | 84 | 52.7 (45.2 to 67.5) | 0.41 | 12.5 |
| Phase VI ASM, 16 runs | 6.67 M | 84 | 56.4 (43.9 to 81.2) | 0.43 | 13.4 |
| IEA 3.4 MW, ALM, ring sampling | 3.85 M | 96 | 36.5 | 0.84 | 7.6 |
| IEA 3.4 MW, ALM, point sampling (production) | 3.85 M | 96 | 32.1 | 0.73 | 6.7 |
| IEA 3.4 MW, ASM, ring sampling | 3.85 M | 96 | 40.2 | 0.92 | 8.4 |
| IEA 3.4 MW, ASM, point sampling | 3.85 M | 96 | 43.9 | 1.00 | 9.1 |
| IEA 15 MW, ALM, ring sampling | 3.45 M | 96 | 60.6 | 1.54 | 12.6 |
| IEA 15 MW, ALM, point sampling (production) | 3.45 M | 96 | 54.7 | 1.39 | 11.4 |
| IEA 15 MW, ASM, ring sampling | 3.45 M | 96 | 56.2 | 1.43 | 11.7 |
| IEA 15 MW, ASM, point sampling | 3.45 M | 96 | 56.3 | 1.43 | 11.7 |
| IEA 22 MW, ALM, ring sampling | 3.36 M | 96 | 72.0 | 1.93 | 15.0 |
| IEA 22 MW, ALM, point sampling (production) | 3.36 M | 96 | 67.8 | 1.82 | 14.1 |
| IEA 22 MW, ASM, ring sampling | 3.36 M | 96 | 70.7 | 1.89 | 14.7 |
| IEA 22 MW, ASM, point sampling | 3.36 M | 96 | 71.3 | 1.91 | 14.9 |
| IEA 3.4 MW, OpenFAST OLAF (one core) | n/a | 1 | 0.03 | n/a | 0.8 |
| IEA 15 MW, OpenFAST OLAF (one core) | n/a | 1 | 0.36 | n/a | 5.4 |
| IEA 22 MW, OpenFAST OLAF (one core) | n/a | 1 | 0.13 | n/a | 3.6 |

*Source: `figures/overview/cost.csv`.*
<!-- END table:cost|Table 4.6 -->

![Costo del solver por revolución](../figures/overview/fig_cost.png)

*Fig. 4.3 — horas-núcleo por revolución, eje logarítmico: las medianas de Phase VI, los casos IEA y OpenFAST OLAF.*

**Lectura.** Un caso de Phase VI cuesta <!-- BEGIN value:overview/cost/pv/alm/core_h_per_rev_median|.0f -->53<!-- END value:overview/cost/pv/alm/core_h_per_rev_median|.0f --> horas-núcleo por revolución para el ALM (<!-- BEGIN value:overview/cost/pv/alm/wall_h_median|.1f -->12.5<!-- END value:overview/cost/pv/alm/wall_h_median|.1f --> h de reloj en <!-- BEGIN value:overview/cost/pv/alm/nprocs_median|.0f -->84<!-- END value:overview/cost/pv/alm/nprocs_median|.0f --> rangos) y <!-- BEGIN value:overview/cost/pv/asm/core_h_per_rev_median|.0f -->56<!-- END value:overview/cost/pv/asm/core_h_per_rev_median|.0f --> para el ASM, <!-- BEGIN value:overview/cost/pv/asm_over_alm_median|.2f -->1.07<!-- END value:overview/cost/pv/asm_over_alm_median|.2f --> veces el ALM; la matriz de producción de 32 ejecuciones es de unas <!-- BEGIN value:overview/cost/pv/alm/core_h_total|,.0f -->17,329<!-- END value:overview/cost/pv/alm/core_h_total|,.0f --> (ALM) + <!-- BEGIN value:overview/cost/pv/asm/core_h_total|,.0f -->18,901<!-- END value:overview/cost/pv/asm/core_h_total|,.0f --> (ASM) horas-núcleo. Una ejecución ALM en los rotores IEA cuesta de <!-- BEGIN value:overview/cost/iea34/alm_point/core_h_per_rev|.0f -->32<!-- END value:overview/cost/iea34/alm_point/core_h_per_rev|.0f --> a <!-- BEGIN value:overview/cost/iea22/alm_ring/core_h_per_rev|.0f -->72<!-- END value:overview/cost/iea22/alm_ring/core_h_per_rev|.0f --> horas-núcleo por revolución, de <!-- BEGIN value:overview/cost/iea34/alm_point/wall_h|.0f -->7<!-- END value:overview/cost/iea34/alm_point/wall_h|.0f --> a <!-- BEGIN value:overview/cost/iea22/alm_ring/wall_h|.0f -->15<!-- END value:overview/cost/iea22/alm_ring/wall_h|.0f --> horas de reloj en <!-- BEGIN value:overview/cost/iea15/alm_point/nprocs|.0f -->96<!-- END value:overview/cost/iea15/alm_point/nprocs|.0f --> rangos. OpenFAST con OLAF cuesta de <!-- BEGIN value:overview/cost/olaf/iea34/core_h_per_rev|.2f -->0.03<!-- END value:overview/cost/olaf/iea34/core_h_per_rev|.2f --> a <!-- BEGIN value:overview/cost/olaf/iea15/core_h_per_rev|.2f -->0.36<!-- END value:overview/cost/olaf/iea15/core_h_per_rev|.2f --> horas-núcleo por revolución, de <!-- BEGIN value:overview/cost/alm_point_over_olaf/min|.0f -->153<!-- END value:overview/cost/alm_point_over_olaf/min|.0f --> a <!-- BEGIN value:overview/cost/alm_point_over_olaf/max|.0f -->999<!-- END value:overview/cost/alm_point_over_olaf/max|.0f --> veces menos que el ALM con muestreo puntual en el mismo rotor. El modelo CFD se usa, por tanto, donde importa el flujo alrededor del rotor (estela, interacción, acoplamiento), no como sustituto de BEM o de OLAF para las cargas del rotor. El ASM no es más barato que el ALM; su razón de uso es la distribución de la fuerza a lo largo de la cuerda, que Phase VI no puede confirmar (Tabla 4.1).

## 4.5 Reproducibilidad y disponibilidad de datos

**Tabla 4.7. Qué puede regenerarse desde el repositorio y qué depende de datos externos a él.**

| elemento | estado | dónde |
| --- | --- | --- |
| Tablas, figuras y valores de resultado citados de las Secciones 2–4 y del README | regenerados por tres generadores (Phase VI, IEA, resumen general) a partir de las salidas de ejecución y de los datos de referencia; una segunda ejecución da los mismos bytes; los archivos de sección se actualizan en su lugar mediante bloques con marcadores | App. D.4 |
| Verificador de referencias | se comprueba cada referencia a § / Tabla / Fig. / App. y cada clave bibliográfica en ambas versiones de idioma | App. D.4 |
| Datos experimentales de Phase VI | las tablas de NREL están en el repositorio con su procedencia ([UAE6data]); los registros brutos de 30 s que sustentan la estimación de incertidumbre (<!-- BEGIN value:phasevi/uncertainty/records/files_total|d -->37<!-- END value:phasevi/uncertainty/records/files_total|d --> archivos en <!-- BEGIN value:phasevi/uncertainty/records/cases_with_records|d -->16<!-- END value:phasevi/uncertainty/records/cases_with_records|d --> casos) están en la biblioteca de artículos, fuera de él | §2.2.3, App. D.5 |
| Salidas de ejecución de Phase VI e IEA | **no están en el repositorio**; viven en las raíces de datos de la autora o el autor, y los generadores informan de un conjunto de datos ausente en lugar de sustituirlo | App. D.5 |
| Historias temporales de las definiciones anteriores de Phase VI, las escaleras de malla y de paso de tiempo, las ejecuciones de convergencia IEA sustituidas | perdidas en limpiezas de disco; se indica dónde se habrían usado, nunca se sustituyen | App. B.2, App. C.2 |
| Solver, generadores de casos y casos de los tres rotores | en el repositorio (`turbinesFoam`, `turbinesFoam/validation`); los casos se generan, no se editan a mano | App. D.3 |

Un tercero puede reconstruir todas las tablas del informe a partir de las salidas de ejecución, pero no las salidas de ejecución solo a partir del repositorio sin el costo de cómputo de §4.4; las raíces de datos deben publicarse (por ejemplo como un archivo con los registros del solver) para que el informe sea reproducible por otros (§4.8 punto 9).

## 4.6 Limitaciones

Cada fila es un límite de la evidencia o de la formulación; el efecto sobre el estado de la Tabla 4.1 está en la última columna.

**Tabla 4.8. Limitaciones por tipo.**

| tipo | limitación | evidencia | afecta a |
| --- | --- | --- | --- |
| formulación | **Pérdida.** El ALM queda muy por debajo del experimento por encima de 10 m/s, y más por debajo que el BEM con los mismos datos de perfil; la parte específica del modelo acoplado a CFD no está aislada (candidatos: corrección de punta cercana, raíz, ancho, muestreo, desprendimiento, ausencia de aumento rotacional) | §2.5.2, §2.6.1, Tabla 2.16 | filas de pérdida |
| formulación | **Estación de raíz.** El aumento rotacional está desactivado: $c_n$ en r/R 0.30 está sobrecargado en flujo adherido y subcargado cuando la raíz entra en pérdida | §2.5, §2.9.2 | fila del interior |
| formulación | **Corrección de punta cercana.** $F_{Cl}$ está tabulado para $\sigma = c/4$ y derivado para flujo adherido; las mallas de producción tienen $\epsilon/c$ de <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f -->–<!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f -->. Elimina la sobrecarga de punta de la definición anterior y cuesta como máximo <!-- BEGIN value:overview/budget/pv_fcl/magnitude|.1f -->4.0<!-- END value:overview/budget/pv_fcl/magnitude|.1f --> pp de potencia en flujo adherido | §1.5.3, §2.7.2, Tabla 2.19 | todas las filas |
| formulación | **Física de cuerda del ASM.** Las franjas son subcelda (<!-- BEGIN value:phasevi/stations/strip_over_h_min|.2f -->0.24<!-- END value:phasevi/stations/strip_over_h_min|.2f -->–<!-- BEGIN value:phasevi/stations/strip_over_h_max|.2f -->0.45<!-- END value:phasevi/stations/strip_over_h_max|.2f --> de una celda): el ASM no tiene presión propia a lo largo de la cuerda y es igual al ALM en Phase VI | §2.4.4, §1.6 | fila del ASM |
| formulación | **La física no estacionaria y fuera de diseño** (pérdida dinámica, masa añadida, guiñada, cizalladura, turbulencia) está desactivada o no se simula | §1.8 | filas fuera de diseño |
| numérica | **Una malla y un paso de tiempo por caso.** Phase VI: D/32 y 1 ms; los tres rotores IEA: una malla y una regla de paso de tiempo cada uno. La evidencia de malla y de paso de tiempo de IEA es un cribado en un rotor | §2.3.2, §3.3, §3.7 | todas las filas |
| numérica | **Ancho de proyección frente a la pauta citada.** Las mallas de producción tienen $\epsilon/h$ = <!-- BEGIN value:overview/scaling/pv/eps_over_h|.1f -->2.0<!-- END value:overview/scaling/pv/eps_over_h|.1f -->; la pauta de [Jha2014] citada en §1.4.6 pide $\epsilon/h \gtrsim 4$. El ancho es el impuesto por la malla ($\epsilon = 2h$, [Troldborg2008]); el único estudio suyo mueve el error de potencia en <!-- BEGIN value:overview/budget/pv_epsilon/magnitude|.1f -->7.5<!-- END value:overview/budget/pv_epsilon/magnitude|.1f --> pp, en una definición temprana y sin convergir | §1.4.6, §2.7.1, Tabla 2.18 | todas las filas |
| numérica | **La configuración IEA difiere de la de Phase VI**: regla de paso de tiempo de IEA, torre activada, polares de los archivos de referencia, muestreo en anillo en las ejecuciones anteriores | §3.2.3, Tablas 3.2, 3.3 | filas IEA |
| evidencia | **Configuración a posteriori.** La referencia de pitch, la polar, la corrección de punta de Dag–Sørensen y $F_{Cl}$ se adoptaron tras ver su efecto en S y H; S y H no son independientes; el resultado es consistencia, no predicción a ciegas | §2.1 | filas de Phase VI |
| evidencia | **<!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> comparaciones independientes, no 18.** El torque se deriva de la potencia y el ALM y el ASM son una sola formulación | §2.1 | filas de Phase VI |
| evidencia | **La incertidumbre experimental se estima, no se reporta.** Repetibilidad, ventana de promediado y una cota de bloqueo a partir de los registros brutos y del BEM de AeroDyn; el informe del ensayo no da ninguna para las magnitudes comparadas; el túnel no se simula | §2.2.3, Tablas 2.3, 2.4 | filas de Phase VI |
| evidencia | **Sin posicionamiento frente a cálculos publicados de Phase VI**; sin validación de la estela | §2.6.2 | publicación |
| evidencia | **Las referencias IEA no cierran.** El $C_P$ de OLAF reportado, a partir de cargas del eje y el integrado de fuerzas difieren (<!-- BEGIN value:iea/multigeom/iea34/closure/olaf/cp/loads_vs_reported_pct|+.1f -->-1.7<!-- END value:iea/multigeom/iea34/closure/olaf/cp/loads_vs_reported_pct|+.1f --> / <!-- BEGIN value:iea/multigeom/iea15/closure/olaf/cp/loads_vs_reported_pct|+.1f -->-2.8<!-- END value:iea/multigeom/iea15/closure/olaf/cp/loads_vs_reported_pct|+.1f --> / <!-- BEGIN value:iea/multigeom/iea22/closure/olaf/cp/loads_vs_reported_pct|+.1f -->-1.7<!-- END value:iea/multigeom/iea22/closure/olaf/cp/loads_vs_reported_pct|+.1f --> % cargas frente a reportado en los rotores de 3.4, 15, 22 MW); las referencias de 15 MW llevan una inclinación de 6°; BEM, OLAF y la CFD comparten las polares | §3.2.4, §3.8, Tabla C.28 | filas IEA |
| datos | **Conjuntos de datos perdidos en limpiezas de disco; salidas de ejecución fuera del repositorio.** Nada de lo perdido se sustituye | App. B.2, App. C.2, App. D.5 | reproducibilidad |
| datos | **Desviaciones de implementación** respecto de las formulaciones citadas (coordenada de punta de Glauert/Shen, reescalado del Reynolds de la resistencia, valor por defecto del generador de casos de la corrección de punta cercana) | App. A.5 | todas las filas |

## 4.7 Qué es publicable, qué rechazaría un revisor y las vías

**Los métodos están publicados; la contribución es la evaluación.** El núcleo de proyección ([Troldborg2008]), la corrección de punta de Dag–Sørensen ([DagSorensen2020]), la corrección de curvatura virtual de punta cercana ([Trigaux2024]) y la idea de superficie actuadora ([Shen2007], [Massie2019]) están publicados, y la implementación es la biblioteca turbinesFoam ([Bachant2016]). Este informe no propone un modelo nuevo. Lo nuevo es la combinación evaluada en un rotor de eje horizontal con sus hallazgos negativos.

**Tabla 4.9. Qué aceptaría, pediría o rechazaría un revisor, por afirmación.**

| afirmación | reacción probable del revisor | por qué | trabajo que la cambiaría |
| --- | --- | --- | --- |
| cargas en flujo adherido dentro de ±10 % en Phase VI | aceptar como consistencia, pedir convergencia de malla y de paso de tiempo | una malla, un paso de tiempo; $\epsilon/h$ por debajo de la pauta; elección a posteriori | puntos 1, 2, 5 de §4.8 |
| fuerza normal de la parte exterior de la pala dentro de ±10 % | aceptar con la misma petición | $c_n$ integrado de la presión, cinco estaciones | puntos 1, 5 |
| pérdida y raíz | rechazar cualquier afirmación de validez | fuera del criterio | no se afirma; punto 4 para un diagnóstico |
| concordancia de código a código en tres rotores IEA | aceptar el empuje, cuestionar la potencia | potencia por encima del intervalo, referencias que no cierran, polares compartidas | puntos 6, 7, 8 |
| el ASM como mejor modelo que el ALM | rechazar | igual en Phase VI por construcción; en las mallas IEA la cuerda es de pocas celdas | punto 8 |
| el modelo está validado para estelas de aerogeneradores | rechazar | no se compara ningún dato de estela | punto 10 |

**Vías de publicación.** (A) *Validación de una combinación ALM/ASM en Phase VI en flujo adherido*: necesita el estudio de convergencia de la definición de producción (punto 1), el posicionamiento en Phase VI (punto 3) y un conjunto reservado (punto 5); los hallazgos negativos de pérdida y raíz se incluyen como límites. (B) *Comparación de código a código en tres rotores IEA con una normalización documentada de las referencias de OpenFAST*: necesita referencias en igualdad de condiciones (punto 6) y salida a nivel de elemento (punto 8); el hallazgo de que la sola elección del muestreo mueve $C_P$ en <!-- BEGIN value:iea/multigeom/headline/alm_point_over_ring/cp_min_pct|.0f -->7<!-- END value:iea/multigeom/headline/alm_point_over_ring/cp_min_pct|.0f -->–<!-- BEGIN value:iea/multigeom/headline/alm_point_over_ring/cp_max_pct|.0f -->12<!-- END value:iea/multigeom/headline/alm_point_over_ring/cp_max_pct|.0f --> % es la contribución. (C) *El límite de resolución del ASM* (cuerda en celdas): necesita una ejecución ASM en una malla más fina (punto 8). Ninguna de las tres está en la literatura citada aquí (§3.10 punto 6, [reference-audit.md](../reference-audit.md)).

## 4.8 Puntos abiertos

Una sola lista, en el orden del efecto que cada punto puede tener sobre la Tabla 4.1. Los puntos 1–3 cambiarían el veredicto de las filas de Phase VI; 6–8 el de las filas IEA; 9–10 son condiciones de reproducibilidad y de alcance.

1. **Estudio de malla y de paso de tiempo de la definición de producción en Phase VI**, a $\epsilon/c$ fijo y a $\epsilon/h$ fijo (incluido $\epsilon/h$ = 4, la pauta citada), con revoluciones convergidas (§2.7.1). El primer punto numérico para cualquier publicación.
2. **Efecto del túnel**: una simulación con las paredes del túnel para sustituir la cota de bloqueo (§2.2.3). Las cotas de repetibilidad, de ventana de promediado y de bloqueo ya proceden de los registros brutos (Tabla 2.4).
3. **Posicionamiento**: los cálculos publicados de Phase VI en 5–25 m/s, incluida la comparación ciega de NREL, y la literatura sobre bloqueo en Phase VI (§2.6.2).
4. **Aislar el déficit en pérdida**: $F_{Cl}$ activado y desactivado en velocidades en pérdida, el tratamiento de la raíz, el ancho y el muestreo, el desprendimiento con URANS y una calibración del aumento rotacional (§2.6.1, §2.5.2).
5. **Un verdadero conjunto reservado**: las secuencias de pitch I, T, U, J y la guiñada, ejecutadas con la definición de producción congelada (§2.1).
6. **Referencias IEA en igualdad de condiciones**: resolver la normalización de OpenFAST, volver a ejecutar OLAF sin inclinación ni torre con una sensibilidad a la discretización y un caso BEM de OpenFAST en el punto nominal (§3.10 punto 2).
7. **Numérica de IEA**: una malla más fina con su comprobación de medio paso de tiempo, familias de mallas que difieran en un solo parámetro, un estudio de malla y de paso de tiempo de los casos de los tres rotores (§3.10 punto 3).
8. **Hipótesis IEA**: salida a nivel de elemento en los tres rotores para localizar el exceso de potencia; anillo frente a muestreo puntual a nivel de elemento; una ejecución ASM en una malla más fina para el límite de resolución del ASM (§3.10 puntos 1, 4, 5).
9. **Datos e implementación**: publicar las salidas de ejecución y los registros del solver que están detrás de los generadores; corregir o cuantificar las desviaciones de implementación (App. A.5, App. D.5).
10. **Ampliaciones de alcance** que convertirían «no probado» en evidencia: una comparación de estela (por ejemplo con los datos de estela de MEXICO o de Phase VI), flujo incidente fuera de diseño y un caso FSI acoplado con un solver estructural (§1.8).

---

# 5 Conclusiones

**Pregunta y respuesta.** *Pregunta:* ¿respalda la evidencia de las Secciones 1–4 el uso del ALM y del ASM de turbinesFoam para la producción científica, y dentro de qué rango? *Respuesta:* sí para flujo estacionario, uniforme, alineado y adherido en un rotor de regulación por pérdida, como consistencia con mediciones y con otros códigos; no para la pérdida, la estación de raíz y la potencia de rotores grandes; y todavía no para estelas o palas flexibles, porque no existe evidencia. Las condiciones de uso están en la Tabla 4.1, el tamaño de las incertidumbres en la Tabla 4.5, el costo en la Tabla 4.6.

## 5.1 Conclusiones

**Tabla 5.1. Afirmación, evidencia y estado (números en la Tabla 4.1 y en las secciones indicadas).**

| # | afirmación | evidencia | estado |
| --- | --- | --- | --- |
| 1 | Las cargas en flujo adherido de Phase VI se reproducen dentro de ±<!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> % | <!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> de <!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> comparaciones independientes; $c_n$ de la parte exterior de la pala hasta 10 m/s (§2.4, §2.5) | consistencia tras una elección a posteriori |
| 2 | El rango es estrecho en velocidad de viento | 8–10 m/s en parte, ≥ 13 m/s no (§2.9) | límite |
| 3 | La presión a lo largo de la cuerda y el ASM no aportan validación independiente | la presión se construye a partir del estado del elemento; el ASM es igual al ALM en Phase VI (§2.4.4, §2.8.1) | sin evidencia en ningún sentido |
| 4 | En tres rotores IEA el empuje concuerda con las referencias numéricas y la potencia no | empuje dentro del intervalo de OLAF o cerca de él; potencia por encima, más con muestreo puntual que con anillo (§3.7) | código a código, sin resolver |
| 5 | El presupuesto de incertidumbre está dominado por términos de modelado y experimentales | Tabla 4.5 | malla y paso de tiempo no evaluados |
| 6 | Los hallazgos negativos forman parte del resultado | pérdida, raíz, exceso de potencia, desfase del ASM, referencias que no cierran | definen el trabajo para una publicación (§4.7) |

## 5.2 Enunciado de la afirmación sobre el solver

El ALM y el ASM de turbinesFoam, con la definición de producción, están *evaluados frente a* la medición de NREL Phase VI y concuerdan con ella dentro de ±<!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> % para la potencia y el empuje del rotor a 5–7 m/s y para la fuerza normal de la parte exterior de la pala hasta 10 m/s. Pueden usarse cuantitativamente como solver de flujo para un rotor de regulación por pérdida en flujo estacionario, uniforme, alineado y adherido dentro de ese rango, como resultado de consistencia con una malla, un paso de tiempo y una incertidumbre experimental estimada. No deben usarse cuantitativamente para la estación de raíz, para la potencia y el empuje a 8–10 m/s ni en pérdida, y, en los rotores IEA, la potencia no está respaldada con una exactitud mejor que el exceso sobre OLAF de la Tabla 4.3 mientras no se cierren los puntos abiertos de §4.8. La estela y el acoplamiento con una estructura flexible quedan fuera de la evidencia de este informe.

## Resumen

- Utilizable, como consistencia, para cargas en flujo adherido de Phase VI (5–7 m/s) y $c_n$ de la parte exterior de la pala (5–10 m/s); no para la raíz, las cargas a 8–10 m/s, la pérdida ni la potencia de rotores grandes (Tabla 4.1).
- El presupuesto está dominado por términos de modelado y experimentales; la malla y el paso de tiempo de la definición de producción no están evaluados (Tabla 4.5).
- Una ejecución CFD cuesta de <!-- BEGIN value:overview/cost/alm_point_over_olaf/min|.0f -->153<!-- END value:overview/cost/alm_point_over_olaf/min|.0f --> a <!-- BEGIN value:overview/cost/alm_point_over_olaf/max|.0f -->999<!-- END value:overview/cost/alm_point_over_olaf/max|.0f --> veces más horas-núcleo que OLAF en el mismo rotor (Tabla 4.6).
- Lo publicable es una evaluación de métodos publicados con sus hallazgos negativos; tres vías y diez puntos abiertos están en §4.7 y §4.8.
