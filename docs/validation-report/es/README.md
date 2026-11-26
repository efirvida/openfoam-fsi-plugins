> **Nota de traducción.** Esta es una traducción al español del borrador en inglés (`docs/validation-report/`, commit `53058b2`); el texto en inglés es el autoritativo. Se conservan en inglés los acrónimos y nombres de modelos (ALM, ASM, BEM, OLAF, OpenFAST, D&S, $F_{Cl}$, CFD, URANS, k-omega SST), las claves de citas, los comandos, las rutas y los bloques generados. Las cifras decimales mantienen el punto como separador, porque las genera el código. Las figuras no se duplican: se enlazan desde `../figures/`. `reference-audit.md` es interno y no se traduce.

# turbinesFoam ALM y ASM como solver de flujo de aerogeneradores de eje horizontal: informe de validación (borrador)

**Estado.** Borrador para el tutor de tesis, base de un análisis posterior de brechas de publicación. Modelos: línea actuadora (ALM) y superficie actuadora sin malla (ASM) de `turbinesFoam`, definición de producción (§1.2, Tabla 1.2). Escrito en inglés (esta es su traducción); cada número siguiente se cita de una sección (§ o Tabla entre paréntesis) y se rastrea a las tablas generadas o a `figures/iea/summary.json`.

## Resumen

turbinesFoam representa un rotor en OpenFOAM mediante fuerzas de cuerpo por elemento de pala: una fuerza suavizada gaussianamente por elemento (ALM) o la misma fuerza repartida en cinco franjas a lo largo de la cuerda (ASM). Se evalúan ambos frente al rotor de túnel de viento NREL Phase VI y, de código a código, frente a OpenFAST, OLAF y CCBlade en el rotor IEA 15 MW. A 5–7 m/s la potencia y el empuje concuerdan con la medición dentro del criterio de ingeniería de ±10 % (12 de 12 comparaciones independientes); a 8–10 m/s concuerdan solo en parte, y el flujo en pérdida (≥ 13 m/s) no concuerda. La configuración se eligió con los mismos datos, por lo que se trata de consistencia tras una elección a posteriori, no de una predicción a ciegas. En el rotor IEA 15 MW el empuje y la carga normal concuerdan con OLAF, la potencia queda 6 % por encima del intervalo de OLAF y el ASM está 7 % por encima del ALM. La definición de producción ejecutada en los rotores IEA 3.4, 15 y 22 MW (ALM y ASM, muestreo de velocidad en anillo y puntual) reproduce el mismo patrón entre geometrías: empuje dentro del intervalo de OLAF o a pocos por ciento de él, potencia entre 6 y 8 % por encima de su extremo superior con muestreo en anillo y entre 15 y 23 % por encima con el muestreo puntual de Phase VI (15 y 22 MW). Uno de los doce casos está pendiente.

## Estructura y guía de lectura

| parte | contenido |
|---|---|
| [01-models.md](01-models.md) (§1) | física del ALM y del ASM, tratamiento de punta y raíz de la pala, configuración de producción, comparación con el BEM de AeroDyn, OLAF y SOWFA; sin resultados |
| [02-phasevi-validation.md](02-phasevi-validation.md) (§2) | NREL Phase VI, secuencias S y H: criterio, montaje, cargas, cargas a lo largo de la envergadura y de la cuerda, contexto BEM, sensibilidad, validez |
| [03-iea-numerical.md](03-iea-numerical.md) (§3) | IEA 15 MW, 22 MW y 3.4 MW frente a OpenFAST BEM/OLAF, CCBlade y WISDEM: configuración, cribado numérico, resultados del rotor y a lo largo de la envergadura, y la comprobación multigeometría con la definición de producción (§3.7.2) |
| [04-validity-and-conclusions.md](04-validity-and-conclusions.md) (§4, §5) | rango de validez, limitaciones, puntos abiertos, conclusiones |
| apéndices [A](appendix-a-models.md) modelos, [B](appendix-b-phasevi.md) Phase VI, [C](appendix-c-iea.md) IEA, [D](appendix-d-glossary-reproduction.md) glosario y reproducción | procedencia, datos, tablas largas, historial de versiones, símbolos y acrónimos, comandos de los generadores |
| [references.md](references.md), [reference-audit.md](../reference-audit.md) | bibliografía para el lector; auditoría interna de las fuentes (solo en inglés, no traducida) |

Se recomienda leer primero §4.1 (Tabla 4.1) para el resultado, §1.2 para la configuración, y luego la sección de interés. Cada sección abre con una pregunta y una respuesta y termina con un resumen. Phase VI es la comparación con mediciones; la comparación IEA es de código a código, sobre polares compartidas con las referencias, y verifica la cadena de implementación, no la física de las polares (§3.1). Las ejecuciones IEA de §3.2–§3.6 están en la *configuración IEA* (muestreo en anillo, sin corrección de punta cercana); §3.7.2 ejecuta la definición de producción en tres rotores IEA (§3.2.3, Tabla 3.2).

## Validez de un vistazo

«Dentro del criterio» significa |simulación − experimento|/experimento ≤ 10 % (§2.1); es un criterio de ingeniería, no una incertidumbre experimental.

| régimen / magnitud | resultado | confianza y limitación | fuente |
|---|---|---|---|
| Phase VI adherido, 5–7 m/s: potencia, empuje | dentro del criterio en 12 de 12 comparaciones independientes; error medio de potencia −3.7 %, error medio de empuje −2.2 % | moderada: configuración elegida con S y H, sin incertidumbre experimental, una sola malla | §2.4.2, Tablas 2.8, 2.9 |
| Phase VI transicional, 8–10 m/s | potencia 3 de 6, empuje 4 de 6 dentro del criterio | parcial; $c_n$ interno subcargado | §2.4.2, Tabla 2.8 |
| Phase VI en pérdida, 13–25 m/s | potencia −30.6 a −85.8 %, empuje −11.0 a −27.4 %; 0 de 4 dentro del criterio | fuera; causa no aislada | §2.4.2, Tabla 2.12 |
| Phase VI $c_n$ a lo largo de la envergadura, 5–10 m/s | r/R 0.80 y 0.95 dentro del criterio en 12 de 12 casos cada uno; r/R 0.30 en 1 de 12 | parte externa utilizable, raíz no | Tabla 2.8 |
| Phase VI $C_p$ en la cuerda | RMS $\Delta C_p$ 0.21 / 0.14 (extradós / intradós) para $\alpha\le14^\circ$ | comprobación de consistencia del estado del elemento, no una validación de la presión | §2.6, Tabla 2.13 |
| ASM frente a ALM, Phase VI | ≤ 0.46 pp en cargas | equivalentes por construcción; ninguna medición los distingue | §2.4.3, Tabla 2.10 |
| IEA 15 MW empuje y carga normal | $C_T$ 0.8234 dentro del intervalo de OLAF (0.8135–0.9008); $c_n$ +1.4 %, ángulo de ataque +0.15° (r/R 0.3–0.9) | código contra código; configuración IEA | §3.4, §3.5, Tabla 3.7 |
| IEA 15 MW potencia | $C_P$ 0.5637: +6.1 % sobre el extremo superior y +11.3 % sobre el inferior del intervalo de OLAF (0.5063–0.5312); +4.4 % con una corrección por inclinación (tilt) | por encima del rango de referencia; 91 % del exceso en r/R ≥ 0.7, tangencial | §3.4, §3.5, Tablas 3.7, 3.10 |
| IEA 15 MW, ASM frente a ALM | $C_P$ +7.61 % (punta D&S), +7.05 % (punta Glauert); no se cumple el criterio de equivalencia de 3 % | sin ejecución ASM en malla más fina | §3.6, Tabla 3.8 |
| IEA 22 MW, configuración IEA | $C_P$ del ALM +8.9 % sobre OLAF | solo ilustrativo: una malla, una ejecución | §3.7.1, Tabla 3.11 |
| IEA 3.4, 15, 22 MW, definición de producción: empuje | ALM en anillo: $C_T$ +0.4 a +1.8 % (3.4 MW), −8.8 a +1.0 % (15 MW), −0.8 a +0.8 % (22 MW) respecto del intervalo de OLAF | código contra código; una malla y una regla de paso de tiempo por rotor; 11 de 12 casos completos | §3.7.2, Tabla 3.12 |
| IEA 3.4, 15, 22 MW, definición de producción: potencia | $C_P$ del ALM en anillo +7.5, +5.9, +7.0 % sobre el extremo superior del intervalo de OLAF; muestreo puntual +16.9 % (15 MW), +15.0 % (22 MW); ASM +7.3, +7.6, +5.5 % sobre el ALM en anillo, −2.5 y −1.8 % frente al ALM puntual (el ASM ignora la opción de muestreo) | por encima de las referencias en todo rotor y configuración; sin salida por elemento | §3.7.2, Tablas 3.12, 3.13 |

Tabla completa con el enunciado de validez: §4.1, Tabla 4.1.

## Limitaciones (agrupadas; detalle en §4.2)

- **Formulación.** La pérdida y la estación de raíz no se reproducen (aumento rotacional desactivado); la corrección de punta cercana es una extrapolación en $\epsilon/c\approx0.9$–1.65 y cuesta 2–3 pp de potencia; el ASM no aporta presión propia en la cuerda (§4.2.1).
- **Numérica.** Una sola malla y un solo paso de tiempo en Phase VI; el estudio del ancho de proyección (el error de potencia se mueve 7.6 pp) es temprano y no convergido; la evidencia de malla y paso de tiempo de IEA es un cribado en la revolución 4, con una deriva de −0.071 %/rev en la revolución 20, y las ejecuciones de los tres rotores tienen una malla y una regla de paso de tiempo por rotor (§4.2.2, §3.3, §3.7.2).
- **Evidencia y referencias.** Consistencia tras una elección a posteriori sobre S y H no independientes; sin incertidumbre experimental cuantificada (S y H difieren hasta 5.0 % en potencia); bloqueo del túnel no simulado; sin posicionamiento frente a cálculos publicados de Phase VI; la referencia OLAF no cierra ($C_P$ 0.5312, 0.5165, 0.5063 según la definición) (§4.2.3).
- **Datos y procedencia.** Las historias temporales y varios conjuntos de ejecuciones se perdieron en limpiezas de disco y no se sustituyen; el almacén de referencia de OLAF fue corregido (§4.2.4, App. B.2, C.2, C.7).

## Puntos abiertos

Once puntos se reúnen en §4.4. Primero: el caso 3.4 MW ALM con muestreo puntual, el único de los doce casos de la definición de producción en los rotores IEA 3.4, 15 y 22 MW que no ha terminado (§3.7.2); su fila se completa al regenerar. Luego un estudio de malla y de paso de tiempo de la definición de producción en Phase VI (§2.8.1), la incertidumbre experimental y el efecto del túnel (§2.2.3), y referencias IEA comparables en igualdad de condiciones (§3.10).

## Reproducción

Comandos de los generadores (Phase VI e IEA con sus dos archivos `--update-section`), pruebas, etiquetas de ejecuciones y raíces de datos: App. D.3–D.5. Ambos generadores son idempotentes y de solo lectura sobre los datos de ejecución no versionados.
