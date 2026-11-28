> **Nota de traducción.** Esta es una traducción al español del borrador en inglés (`docs/validation-report/`, estado del commit `26d59c4`); el texto en inglés es el autoritativo. Se conservan en inglés los acrónimos y nombres de modelos (ALM, ASM, BEM, OLAF, OpenFAST, D&S, $F_{Cl}$, CFD, URANS, k-omega SST), las claves de citas, los comandos, las rutas y los bloques generados. Las cifras decimales mantienen el punto como separador, porque las genera el código. Las figuras no se duplican: se enlazan desde `../figures/`. `reference-audit.md` es interno y no se traduce.

# turbinesFoam ALM y ASM como solver de flujo de aerogeneradores de eje horizontal: informe de validación (borrador)

**Estado.** Borrador de un informe de validación de los modelos de línea actuadora (ALM) y de superficie actuadora sin malla (ASM) de `turbinesFoam`, en la definición de producción de §1.2 (Tabla 1.2). El texto en inglés (en [README.md](../README.md)) es el autoritativo; esta es la versión en español. Cada número se genera a partir de las salidas de las ejecuciones con los generadores de App. D.4 y se indica con su sección o tabla de origen.

## Resumen

turbinesFoam representa un rotor en OpenFOAM mediante fuerzas de volumen de elemento de pala: una fuerza suavizada con una gaussiana por elemento (ALM) o la misma fuerza repartida en cinco franjas a lo largo de la cuerda (ASM). Evaluamos ambos modelos frente al rotor de túnel de viento NREL Phase VI y, de código a código, frente a OpenFAST, OLAF y CCBlade en los rotores IEA de 3.4, 15 y 22 MW. A 5–7 m/s la potencia y el empuje concuerdan con la medición dentro del criterio de ingeniería de ±<!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> % en <!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> de <!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> comparaciones independientes; a 8–10 m/s concuerdan solo en parte y en flujo en pérdida (≥ 13 m/s) no concuerdan. La configuración se eligió con los mismos datos, de modo que esto es consistencia tras una elección a posteriori, no una predicción a ciegas, y es condicional a un estudio de malla y de paso de tiempo de la definición de producción, que no existe (Tabla 4.1). En los tres rotores IEA el empuje queda dentro del intervalo de OLAF, o a pocos puntos porcentuales de él, mientras que la potencia queda de +<!-- BEGIN value:iea/multigeom/headline/alm_point/cp_top_min_pct|.1f -->15.0<!-- END value:iea/multigeom/headline/alm_point/cp_top_min_pct|.1f --> a +<!-- BEGIN value:iea/multigeom/headline/alm_point/cp_top_max_pct|.1f -->20.2<!-- END value:iea/multigeom/headline/alm_point/cp_top_max_pct|.1f --> % por encima de su extremo superior con la definición de producción (muestreo puntual) y de +<!-- BEGIN value:iea/multigeom/headline/alm_ring/cp_top_min_pct|.1f -->5.9<!-- END value:iea/multigeom/headline/alm_ring/cp_top_min_pct|.1f --> a +<!-- BEGIN value:iea/multigeom/headline/alm_ring/cp_top_max_pct|.1f -->7.5<!-- END value:iea/multigeom/headline/alm_ring/cp_top_max_pct|.1f --> % con muestreo en anillo. El ASM es igual al ALM en Phase VI por construcción e incumple el criterio de equivalencia de <!-- BEGIN value:overview/asm_breach/criterion_pct|.0f -->3<!-- END value:overview/asm_breach/criterion_pct|.0f --> % frente al ALM con muestreo puntual en <!-- BEGIN value:overview/asm_breach/point_rotors -->3.4 MW<!-- END value:overview/asm_breach/point_rotors --> y frente al ALM con muestreo en anillo en <!-- BEGIN value:overview/asm_breach/ring_rotors -->3.4 MW, 15 MW, 22 MW<!-- END value:overview/asm_breach/ring_rotors -->, de modo que no está respaldado como sustituto del ALM (Tabla 4.1). La Sección 4 convierte la evidencia en una evaluación de viabilidad: qué usos están respaldados, qué tamaño tienen los errores frente al criterio, cuánto cuesta una ejecución, qué puede reproducirse y qué le faltaría todavía a una publicación.

## Estructura y guía de lectura

| parte | contenido |
|---|---|
| [01-models.md](01-models.md) (§1) | física del ALM y del ASM, tratamiento de punta y raíz, configuración de producción, comparación con el BEM de AeroDyn, OLAF y SOWFA; sin resultados |
| [02-phasevi-validation.md](02-phasevi-validation.md) (§2) | NREL Phase VI, secuencias S y H: criterio, incertidumbre experimental, montaje, cargas, cargas a lo largo de la envergadura, contexto BEM, sensibilidad, validez |
| [03-iea-numerical.md](03-iea-numerical.md) (§3) | IEA 3.4, 15 y 22 MW frente a OpenFAST BEM/OLAF, CCBlade y WISDEM: configuración, cribado numérico, resultados de rotor y a lo largo de la envergadura, ejecuciones de los tres rotores (§3.7) |
| [04-validity-and-conclusions.md](04-validity-and-conclusions.md) (§4, §5) | viabilidad para la producción científica: usos previstos, evidencia, presupuesto de error, coste, reproducibilidad, limitaciones, vías de publicación, puntos abiertos; conclusiones |
| apéndices [A](appendix-a-models.md) modelos, [B](appendix-b-phasevi.md) Phase VI, [C](appendix-c-iea.md) IEA, [D](appendix-d-glossary-reproduction.md) glosario y reproducción | procedencia, datos, tablas largas, historial de versiones, símbolos y acrónimos, comandos de los generadores |
| [references.md](references.md) | bibliografía |

Lea esta página y §4.1 (Tabla 4.1) para el resultado, §1.2 para la configuración y después la sección que interese. Cada sección se abre con una pregunta y su respuesta y termina con un resumen. Phase VI es la comparación con mediciones. La comparación IEA es de código a código, con polares compartidas con las referencias: verifica la cadena de implementación, no la física de las polares (§3.1).

## Validez de un vistazo

«Dentro del criterio» significa |simulación − experimento| / experimento ≤ <!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> % (§2.1); es un criterio de ingeniería, no una incertidumbre experimental. El veredicto completo por uso es la Tabla 4.1; los números que lo sustentan están en las Tablas 4.2 y 4.3.

<!-- BEGIN table:regime_summary -->
**Validity at a glance (details in Table 4.1)**

| regime and quantity | result | reading | verdict |
|---|---|---|---|
| Phase VI, attached, 5 to 7 m/s | power 6 of 6, thrust 6 of 6 within the criterion | mean power error -3.7 %, mean thrust error -2.2 % | within |
| Phase VI, transitional, 8 to 10 m/s | power 3 of 6, thrust 4 of 6 within the criterion | mean power error -9.7 %, mean thrust error -7.4 % | partly within |
| Phase VI, stalled, 13 to 25 m/s | power 0 of 4, thrust 0 of 4 within the criterion | mean power error -62.4 %, mean thrust error -20.5 % | outside |
| IEA 3.4, 15, 22 MW, power, ALM point sampling (production) | 15.0 to 20.2 % over the top of the OLAF interval | code-to-code; one mesh per rotor | above |
| IEA 3.4, 15, 22 MW, power, ALM ring sampling | 5.9 to 7.5 % over the top of the OLAF interval | code-to-code; one mesh per rotor | above |
| IEA 3.4, 15, 22 MW, power, ASM (any sampling) | 12.9 to 15.4 % over the top of the OLAF interval | code-to-code; one mesh per rotor | above |

*Source: `figures/overview/regime_summary.csv`.*
<!-- END table:regime_summary -->

## Lo que este informe no muestra

- **Una predicción a ciegas.** La configuración se eligió tras comparar variantes con las secuencias S y H de Phase VI (§2.1).
- **Convergencia de malla o de paso de tiempo de la definición de producción**, ni en Phase VI ni en los rotores IEA (§4.3, Tabla 4.5).
- **Evidencia sobre la estela, el flujo fuera de diseño o una pala flexible**: los casos son estacionarios, uniformes, alineados y solo de fluido (Tabla 4.1).
- **Un diagnóstico de los déficits en pérdida y en la raíz, ni del exceso de potencia de los rotores grandes** (§4.6).
- **Las salidas de las ejecuciones**: los generadores leen datos externos al repositorio y algunos conjuntos de datos se perdieron (§4.5).

La lista completa de puntos abiertos, en orden de su efecto, está en §4.8.

## Reproducción

Comandos de los generadores (Phase VI, IEA, resumen general), verificador de referencias, pruebas, etiquetas de ejecución y raíces de datos: App. D.3–D.5. Los generadores son idempotentes y de solo lectura sobre los datos de ejecución no versionados.
