# 3. IEA 3.4 MW, 15 MW y 22 MW: comparación de código a código con OpenFAST, OLAF y CCBlade

**Pregunta y respuesta.** ¿Reproducen el modelo de línea actuadora (ALM) y el de superficie actuadora (ASM) de turbinesFoam las cargas del rotor que dan los códigos numéricos (OpenFAST BEM y OLAF, CCBlade, WISDEM) para los rotores de referencia IEA de 3.4, 15 y 22 MW en flujo nominal, estacionario y adherido? El empuje y la carga normal de la pala se reproducen: el coeficiente de empuje queda dentro del intervalo abarcado por OLAF, o a pocos puntos porcentuales de él, y en el rotor IEA de 15 MW el ángulo de ataque y la carga normal concuerdan con OLAF a lo largo de la pala. La potencia no: queda por encima de todo el intervalo de las referencias en los tres rotores, más con la definición de producción de Phase VI (muestreo puntual) que con muestreo en anillo, y el ASM supera al ALM en más del criterio de 3 % fijado antes de las ejecuciones con muestreo en anillo (§3.11; los números del veredicto están en la Tabla 4.1).

## 3.1 Propósito y alcance

**Qué puede mostrar una comparación de código a código.** El desempeño publicado de los rotores IEA 3.4-130-RWT, IEA 15-240-RWT e IEA 22-280-RWT es la salida de códigos de diseño [Bortolotti2019; Gaertner2020; Zahle2024]. Aquí se compara turbinesFoam (ALM y ASM, el lado CFD del proyecto) con OpenFAST/AeroDyn ejecutado como teoría de elemento de pala y cantidad de movimiento (BEM) y con la estela de vórtices libres (FVW) de OLAF, con el BEM de CCBlade y con la tabla publicada de WISDEM. La concordancia muestra que la cadena de implementación (mapeo de la geometría, polares, proyección de la fuerza, tratamiento de punta y raíz, numérica) reproduce lo que otros códigos hacen con las mismas entradas. No puede mostrar la verdad física, porque el BEM, OLAF y el ALM usan las mismas tablas polares bidimensionales, y no puede separar una diferencia de modelado de una diferencia de montaje entre los códigos (§3.2.4). Solo se presentan los tipos de elemento ALM y ASM; la variante de malla de pala del ASM no forma parte de este informe.

**Términos usados en todo el informe** (se definen aquí una vez; App. D.2 los repite):

- **Configuración IEA, muestreo en anillo con la corrección de punta cercana, definición de producción**: los conjuntos de ejecuciones de la Tabla 3.2. La *definición de producción* es la configuración de Phase VI de la Tabla 1.2: velocidad muestreada en el elemento (muestreo puntual) y corrección de punta cercana activada. El ASM ignora el ajuste de muestreo, de modo que su ejecución es a la vez el ASM de la definición de producción y el de muestreo en anillo.
- **Clase BEM**: las referencias que son códigos de elemento de pala y cantidad de movimiento (OpenFAST/AeroDyn BEM, CCBlade, WISDEM).
- **Reportado, a partir de cargas, integrado de fuerzas**: las tres formas de obtener el $C_P$ y el $C_T$ de OLAF. *Reportado* es el coeficiente que da el propio código (`RtFldCp`, `RtFldCt`; `RtAeroCp`, `RtAeroCt` en los rotores de 3.4 y 22 MW). *A partir de cargas* (llamado derivado del eje en el rotor de 15 MW) es el coeficiente recalculado a partir de su torque y empuje de rotor o de eje sobre $\tfrac12\rho\pi R^2V^n$, la normalización de la CFD. *Integrado de fuerzas* es el coeficiente integrado a partir de sus fuerzas en los nodos de la pala.
- **Intervalo de referencia; por encima del extremo superior, por debajo del inferior**: el intervalo abarca los valores de una clase (OLAF, o todos los códigos) en el punto de operación de la CFD. Una desviación es 100 (caso − extremo)/extremo con respecto a su valor más alto (*por encima del extremo superior*) o más bajo (*por debajo del extremo inferior*); un caso dentro del intervalo es negativo respecto del extremo superior y positivo respecto del inferior, y un rango de desviaciones sobre los rotores nombra siempre el extremo.

**Organización.** §3.2 establece los casos y las referencias; §3.3 es la verificación numérica (un cribado); §3.4–§3.6 analizan el rotor IEA de 15 MW en la configuración IEA (nivel de rotor, cargas a lo largo de la envergadura, ASM frente a ALM); §3.7 compara los tres rotores con muestreo en anillo y con la definición de producción, con la incertidumbre de la ventana de promediado, el exceso frente a la dispersión de las referencias y el escalado entre rotores; §3.8 ordena dónde pueden surgir las diferencias, §3.9 establece lo que está y lo que no está respaldado, §3.10 lista los puntos abiertos y §3.11 resume. El Apéndice C contiene la procedencia, las tablas completas y los datos multigeometría.

## 3.2 Montaje de los casos y de las referencias

### 3.2.1 Rotor y punto de operación

El IEA 15-240-RWT es un rotor de 15 MW, tripala, a barlovento [Gaertner2020]. El caso usa el radio de punta proyectado R = 120.67532 m (`TipRad` de OpenFAST 120.97 m con un precono de −4°), el radio del cubo es 3.97 m; los tres radios que circulan para este rotor y el motivo de esta elección están en App. C.5. El punto de operación es el punto nominal de [Gaertner2020] (Tabla 3.1): flujo de entrada uniforme y estacionario, sin cizalladura, sin guiñada, sin inclinación del eje en el CFD.

<!-- BEGIN table:operating_point|Table 3.1 -->
**Table 3.1. Rated operating point of the IEA 15-240-RWT case**

| quantity | value | unit |
|---|---|---|
| inflow V | 10.659 | m/s |
| rotor speed | 7.518 | rpm |
| rotor speed | 0.787283 | rad/s |
| rotor radius R (projected) | 120.67532 | m |
| tip-speed ratio | 8.91319 | - |
| air density | 1.225 | kg/m3 |
| blades | 3 | - |
| swept area pi R^2 | 45749.5 | m2 |
| 0.5 rho A V^2 | 3.1837 | MN |
| 0.5 rho A V^3 | 33.9346 | MW |

*Provenance: App. C.1.*
<!-- END table:operating_point|Table 3.1 -->

### 3.2.2 Pala, mapeo de elementos y polares

La tabla de pala tiene <!-- BEGIN value:blade/stations|d -->50<!-- END value:blade/stations|d --> estaciones del archivo de pala de AeroDyn. La cuerda alcanza su máximo de <!-- BEGIN value:blade/chord_max_m|.3f -->5.765<!-- END value:blade/chord_max_m|.3f --> m en r/R = <!-- BEGIN value:blade/r_over_R_chord_max|.3f -->0.230<!-- END value:blade/r_over_R_chord_max|.3f -->; la torsión va de <!-- BEGIN value:blade/twist_root_deg|.2f -->15.59<!-- END value:blade/twist_root_deg|.2f -->° en la raíz a <!-- BEGIN value:blade/twist_tip_deg|.2f -->-1.24<!-- END value:blade/twist_tip_deg|.2f -->° en la punta. Cada pala se discretiza en 147 elementos (tres por segmento de la tabla de pala, unos 0.80 m); la curvatura previa (prebend), el barrido (sweep), el ángulo de curva y el precono se llevan por elemento. Cada estación tiene su propia polar convertida de las tablas de perfil de AeroDyn; el reescalado de Reynolds de la sustentación está desactivado (las tablas llevan el número de Reynolds nominal $3\times10^6$, el valor del punto nominal es del orden de $10^7$) y el reescalado de la resistencia sigue activo (§1.4.4); las estaciones circulares de la raíz tienen una polar de sustentación nula. Las mismas tablas alimentan OpenFAST, OLAF y CCBlade, y por eso los errores de polar son compartidos e invisibles en esta comparación. La geometría, las tablas de polares y las reglas de mapeo están en App. C.4.

### 3.2.3 Mapa de ejecuciones y configuraciones

La Sección 3 usa tres conjuntos de ejecuciones, nombrados en la primera columna de la Tabla 3.2 y con esos nombres en el resto de la sección.

**Tabla 3.2. Mapa de ejecuciones: los conjuntos de ejecuciones de la Sección 3, su configuración y dónde se analizan**

| nombre | rotores | modelo y tratamiento de punta | muestreo de velocidad | $F_{Cl}$ de punta cercana | ejecuciones | tablas |
|---|---|---|---|---|---|---|
| configuración IEA | IEA 15 MW | ALM y ASM con punta D&S + raíz de Glauert (biblioteca actual); punta + raíz de Glauert (biblioteca anterior) | ALM: anillo; ASM: franjas de cuerda | desactivada | 20 revoluciones; cribado de malla (4 revoluciones); par de pasos de tiempo; continuaciones | 3.6–3.11; App. C.3–C.20 |
| configuración IEA, ejecución anterior | IEA 22 MW | ALM, punta D&S | anillo | desactivada | una ejecución, 23 revoluciones | App. C.21–C.22 |
| muestreo en anillo con la corrección de punta cercana | IEA 3.4, 15, 22 MW | ALM y ASM, punta D&S + raíz de Glauert | ALM: anillo; ASM: franjas de cuerda | activada | 20 revoluciones desde un arranque nuevo | 3.12–3.16; App. C.23–C.28 |
| definición de producción | IEA 3.4, 15, 22 MW | ALM y ASM, punta D&S + raíz de Glauert | ALM: punto; ASM: franjas de cuerda | activada | 20 revoluciones desde un arranque nuevo | 3.12–3.16; App. C.23–C.28 |

Los dos últimos conjuntos son <!-- BEGIN value:multigeom/n_cases|d -->12<!-- END value:multigeom/n_cases|d --> casos, de los cuales <!-- BEGIN value:multigeom/n_distinct_runs|d -->9<!-- END value:multigeom/n_distinct_runs|d --> son ejecuciones distintas: el ASM no lee el ajuste de muestreo (§3.7), de modo que sus casos de anillo y de punto son una sola ejecución.

La Tabla 3.3 presenta la configuración IEA, leída de los diccionarios de caso generados de las ejecuciones, junto a la definición de producción de Phase VI (§1.2, Tabla 1.2). La configuración IEA no es la definición de producción: difiere en el muestreo de velocidad, en la corrección de punta cercana y en el ancho de proyección frente a la cuerda. Símbolos: ε es el ancho de proyección, $m_f$ el factor de malla y h la celda más fina, de modo que ε = 2 $m_f$ h; ε/c es el ancho en cuerdas (§1.4.6).

En la configuración IEA se comparan dos tratamientos de punta: el **brazo D&S** (corrección de punta D&S, raíz de Glauert; biblioteca actual, ejecuciones nuevas de 20 revoluciones) y el **brazo de Glauert** (factor de punta y raíz de Glauert; una versión anterior de la biblioteca, App. C.1). La serie de mallas pertenece al brazo de Glauert. Las etiquetas de ejecución usadas en las tablas y los directorios a los que corresponden están en App. C.1.

<!-- BEGIN table:iea_configuration|Table 3.3 -->
**Table 3.3. The IEA configuration against the production definition. IEA column: read from the rendered case dictionaries and the time step of the runs; Phase VI column: quoted from §1.2 and §2.3 of the report**

| item | IEA configuration (this section) | production definition (Phase VI) |
|---|---|---|
| velocity sampling | ALM: ring: 16 points on a circle of radius 3.3 epsilon around the element (12.3 m with epsilon = 3.74 m); ASM: chord strips (the ring is not used) | point at the element |
| tip and root treatment | D&S arms: D&S tip + Glauert root; Glauert arms: Glauert tip + Glauert root | Dag-Sorensen tip correction on, Glauert tip factor off; Glauert root (hub-loss) factor on |
| near-tip correction F_Cl | none (the three-rotor runs of §3.7 have it) | Trigaux virtual camber, 3-D kernel, sigma = c/4, on |
| projection width | epsilon = 2 m_f h with m_f = 1 and h = 1.87 m the finest cell: 3.74 m for ALM and ASM; the chord branch c/4 (at most 1.44 m) is smaller everywhere; epsilon/c = 0.65 at the maximum chord (r/R 0.23), 0.89 at mid-span (r/R 0.51), 1.57 at r/R 0.88, 7.5 at the tip chord | epsilon = 2 m_f h with m_f = 1 (ALM: not below c/4), epsilon/c of order 1 or more along the blade |
| time step | fixed dt = 0.0187 s from the platform rule dt = 0.95 x finest cell / tip speed: 427 steps per revolution, the tip moves 0.95 of a cell per step | fixed dt = 1 ms, 835 steps per revolution; the tip moves 0.0378 m per step against h = 0.3143 m |
| mesh | blockMesh background with snappyHexMesh refinement around the rotor; finest cell 1.87 m, 3,449,054 cells; domain 3 D upstream, 7 D downstream, +-3 D lateral (D = 2R) | one mesh (D/32, h = 0.3143 m), 6.67 M cells |
| solver and inflow | pimpleFoam, URANS, kOmegaSST; uniform steady inflow, no shear, no tilt, no yaw; tower as an actuator line (excluded from the rotor thrust), no nacelle | URANS, kOmegaSST; uniform inflow; rotor only (no tower, no nacelle) |
| averaging | mean of the last 2 revolutions (revs 19-20 of 20) | revolutions 12-20 |
| switched off | dynamic stall; rotational augmentation (on only in the run "ALM, Glauert tip + rotational augmentation, 20 rev"); added mass | dynamic stall, rotational augmentation, added mass |

*Provenance: App. C.1.*
<!-- END table:iea_configuration|Table 3.3 -->

En la configuración IEA el ancho de proyección es comparable a la cuerda o mayor que ella en la mayor parte de la pala: la cuerda tiene <!-- BEGIN value:configuration/iea/chord_over_h_max|.1f -->3.1<!-- END value:configuration/iea/chord_over_h_max|.1f --> celdas en su máximo y <!-- BEGIN value:configuration/iea/chord_over_h_at/r088|.1f -->1.3<!-- END value:configuration/iea/chord_over_h_at/r088|.1f --> celdas en r/R 0.88 (App. C.6, Tabla C.19).

### 3.2.4 Los modelos de referencia y qué comparten con el CFD

- **BEM de OpenFAST AeroDyn** (`Wake_Mod` 1): teoría de cantidad de movimiento del elemento de pala con pérdida de Prandtl en punta y cubo, inducción tangencial y BEM dinámico [OpenFAST-AD].
- **OpenFAST AeroDyn con OLAF** (`Wake_Mod` 3): la estela de vórtices libres de OLAF, una línea sustentadora acoplada a una red de vórtices y paneles de estela, de modo que no se aplica factor de pérdida de punta [Shaler2020; OpenFAST-OLAF]. Una ejecución de 15 revoluciones con dt = 0.005 s, con 524 paneles de estela cercana y regularización de la estela por edad; no se hizo estudio de sensibilidad a la regularización ni a la discretización, de modo que los valores de OLAF llevan una incertidumbre de discretización no cuantificada además de la dispersión de normalización indicada más abajo.
- **CCBlade**: el código BEM usado para el perfil BEM a lo largo de la envergadura (punto nominal, sin cizalladura, precono 4°) [Ning2014].
- **WISDEM**: la tabla publicada de desempeño del rotor de [Gaertner2020].

Las referencias de OpenFAST **no son idénticas** a los casos CFD (Tabla 3.4). Llevan una inclinación del eje de 6°, una influencia de torre de flujo potencial con sombra de torre y el modelo aerodinámico no estacionario de Beddoes–Leishman (`UA_Mod` 3); los casos CFD no tienen inclinación, tienen polares cuasi estacionarias y una torre modelada como línea actuadora. La ejecución BEM de OpenFAST de las tablas es a 10.59 m/s y 7.56 rpm, no en el punto de operación de la CFD (10.659 m/s, 7.518 rpm); se muestra como contexto, rotulada como tal, y se excluye de todo intervalo y de todo porcentaje citado en los hallazgos.

<!-- BEGIN table:reference_setup|Table 3.4 -->
**Table 3.4. Setup of the OpenFAST references, read from their input files (AeroDyn, ElastoDyn and inflow input files of the BEM and OLAF runs)**

| input | OpenFAST BEM | OLAF |
|---|---|---|
| AeroDyn15: Wake_Mod | 1 | 3 |
| AeroDyn15: TipLoss | True | True |
| AeroDyn15: HubLoss | True | True |
| AeroDyn15: UA_Mod | 3 | 3 |
| AeroDyn15: TwrPotent | 1 | 1 |
| AeroDyn15: TwrShadow | 1 | 1 |
| ElastoDyn: ShftTilt | -6.0 | -6.0 |
| ElastoDyn: PreCone(1) | -4.0 | -4.0 |
| ElastoDyn: TipRad | 120.97 | 120.97 |
| ElastoDyn: HubRad | 3.97 | 3.97 |
| InflowFile: HWindSpeed | 10.659 | 10.659 |
| InflowFile: PLexp | 0.0 | 0.0 |

*Provenance: App. C.1.*
<!-- END table:reference_setup|Table 3.4 -->

Un rotor inclinado 6° respecto de un viento uniforme ve la componente axial V cos 6°: en primer orden su coeficiente de potencia se reduce en cos³ = <!-- BEGIN value:reference_setup/cos3_tilt|.4f -->0.9837<!-- END value:reference_setup/cos3_tilt|.4f --> y su coeficiente de empuje en cos² = <!-- BEGIN value:reference_setup/cos2_tilt|.4f -->0.9891<!-- END value:reference_setup/cos2_tilt|.4f -->. Esto se usa solo como una tolerancia de primer orden rotulada (la columna «tilt» de la Tabla 3.8); afecta también a $C_T$, al ángulo de ataque y a las cargas a lo largo de la envergadura, que se citan sin inclinación; no se ejecutó ningún caso CFD con inclinación.

**La referencia de OLAF no cierra.** La ejecución de OLAF reporta $C_P$ = <!-- BEGIN value:references/olaf/cp|.4f -->0.5312<!-- END value:references/olaf/cp|.4f --> y $C_T$ = <!-- BEGIN value:references/olaf/ct|.4f -->0.8288<!-- END value:references/olaf/ct|.4f --> (los coeficientes promedio del rotor, `RtFldCp` y `RtFldCt`). Normalizando su torque y empuje de eje al modo CFD se obtiene <!-- BEGIN value:references/olaf/cp_from_torque|.4f -->0.5165<!-- END value:references/olaf/cp_from_torque|.4f --> (<!-- BEGIN value:references/olaf/cp_derived_pct|+.1f -->-2.8<!-- END value:references/olaf/cp_derived_pct|+.1f --> %) y <!-- BEGIN value:references/olaf/ct_from_thrust|.4f -->0.9008<!-- END value:references/olaf/ct_from_thrust|.4f --> (<!-- BEGIN value:references/olaf/ct_derived_pct|+.1f -->+8.7<!-- END value:references/olaf/ct_derived_pct|+.1f --> %), e integrando sus fuerzas en los nodos de la pala a lo largo de ella se obtiene <!-- BEGIN value:references/olaf_int/cp|.4f -->0.5063<!-- END value:references/olaf_int/cp|.4f --> y <!-- BEGIN value:references/olaf_int/ct|.4f -->0.8135<!-- END value:references/olaf_int/ct|.4f -->. La diferencia de empuje tiene el signo esperado si el empuje del eje incluye la componente del peso del rotor a lo largo del eje inclinado (una hipótesis, no verificada); la diferencia de $C_P$ no tiene explicación. La referencia se toma, por tanto, como un intervalo, con la procedencia de cada extremo (Tabla 3.5): el intervalo de OLAF abarca sus tres valores y lleva una incertidumbre de normalización de aproximadamente 5 % en $C_P$ que este estudio no resolvió. Las comparaciones se dan respecto del extremo superior y del inferior de ese intervalo (§3.1); la comparación con el valor reportado solo (<!-- BEGIN value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f -->+6.1<!-- END value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f --> %) es la más favorable. El perfil a lo largo de la envergadura de OLAF es el de la ejecución de 15 revoluciones (App. C.7). En los rotores de 3.4 y 22 MW la misma comprobación cierra mejor (el $C_P$ a partir de las cargas queda a <!-- BEGIN value:multigeom/iea34/closure/olaf/cp/loads_vs_reported_pct|+.1f -->-1.7<!-- END value:multigeom/iea34/closure/olaf/cp/loads_vs_reported_pct|+.1f --> y <!-- BEGIN value:multigeom/iea22/closure/olaf/cp/loads_vs_reported_pct|+.1f -->-1.7<!-- END value:multigeom/iea22/closure/olaf/cp/loads_vs_reported_pct|+.1f --> % del reportado, frente a <!-- BEGIN value:multigeom/iea15/closure/olaf/cp/loads_vs_reported_pct|+.1f -->-2.8<!-- END value:multigeom/iea15/closure/olaf/cp/loads_vs_reported_pct|+.1f --> % en el rotor de 15 MW; App. C.9, Tabla C.28), y la discrepancia de $C_T$ de 15 MW tiene signo opuesto a la de ellos.

Los intervalos que abarcan las referencias en el punto de operación de la CFD están en la Tabla 3.5; cada valor con su procedencia es la Tabla C.5.

<!-- BEGIN table:reference_interval_brief|Table 3.5 -->
**Table 3.5. Reference intervals of the IEA 15-240-RWT at the CFD operating point: the OLAF interval spans the value the code reports, the one from its shaft loads and the one from its integrated blade forces; the other interval spans all codes at that point (the OpenFAST BEM run is at another operating point and is not used). Every value with its provenance: App. C.3**

| quantity | interval | lowest | highest | lowest is | highest is |
|---|---|---|---|---|---|
| C_P | OLAF | 0.5063 | 0.5312 | OLAF, force-integrated | OLAF (free vortex wake), reported |
| C_P | all codes at the CFD point | 0.4618 | 0.5312 | WISDEM (published), reported | OLAF (free vortex wake), reported |
| C_T | OLAF | 0.8135 | 0.9008 | OLAF, force-integrated | OLAF (free vortex wake), from shaft loads |
| C_T | all codes at the CFD point | 0.7718 | 0.9008 | WISDEM (published), from shaft loads | OLAF (free vortex wake), from shaft loads |

*Provenance: App. C.1.*
<!-- END table:reference_interval_brief|Table 3.5 -->

## 3.3 Verificación numérica (cribado)

La evidencia de verificación es un cribado, no un estudio de convergencia: es escasa, se hizo en el brazo de Glauert con una biblioteca anterior y no alcanza el nivel de un estudio de convergencia. Lo que existe es una serie de cuatro mallas en la revolución 4, un par de pasos de tiempo en una malla y el decaimiento revolución a revolución de las ejecuciones de 20 revoluciones. La sensibilidad de las ejecuciones de los tres rotores a la ventana de promediado está en §3.7 (Tabla 3.14).

### 3.3.1 Cribado de mallas

Se ejecutaron cuatro mallas hasta un horizonte común de 4 revoluciones con la misma configuración (punta y raíz de Glauert). La plataforma deriva el paso de tiempo de la celda más fina, de modo que la serie refina espacio y tiempo a la vez; el tamaño de celda se deriva del paso propio de cada ejecución (h = dt Ω R / 0.95). Las mallas M0–M2 son uniformes, M3 es el refinamiento snappy usado para las ejecuciones de 20 revoluciones: no son una misma familia de mallas (Tabla 3.6, Fig. 3.1).

<!-- BEGIN table:mesh_screening|Table 3.6 -->
**Table 3.6. Mesh screening at revolution 4 (screening, not a convergence study: the run is still relaxing, the meshes are not one family, dt follows h)**

| mesh | cells | h [m] | dt [s] | steps/rev | C_P rev 4 | drift δ_4 [%/rev] |
|---|---|---|---|---|---|---|
| mesh M0 (uniform D/32) | 2,363,760 | 7.500 | 0.07500 | 106 | 0.6005 | -3.02 |
| mesh M1 (uniform D/48) | 6,508,528 | 4.980 | 0.04980 | 160 | 0.5850 | -3.00 |
| mesh M2 (uniform D/64) | 13,284,230 | 3.750 | 0.03750 | 213 | 0.5795 | -2.99 |
| mesh M3 (snappy refinement) | 3,449,054 | 1.870 | 0.01870 | 427 | 0.5778 | -2.98 |

*Provenance: App. C.1.*
<!-- END table:mesh_screening|Table 3.6 -->

**Fig. 3.1. Cribado de mallas en la revolución 4.** Izquierda: $C_P$ por revolución de las cuatro mallas (todas aún en decaimiento, δ₄ ≈ −3 %/rev); derecha: ajuste de los valores de la revolución 4 frente a la celda más fina (un grado de libertad). Qué observar: el nivel baja con el refinamiento, en <!-- BEGIN value:mesh/step_pct/0|+.2f -->-2.59<!-- END value:mesh/step_pct/0|+.2f --> %, <!-- BEGIN value:mesh/step_pct/1|+.2f -->-0.95<!-- END value:mesh/step_pct/1|+.2f --> % y <!-- BEGIN value:mesh/step_pct/2|+.2f -->-0.29<!-- END value:mesh/step_pct/2|+.2f --> % de una malla a la siguiente.

![Cribado de mallas en la revolución 4 y ajuste de refinamiento acoplado](../figures/iea/fig03_mesh_convergence.png)

Los escalones se reducen, pero cuatro puntos, un nivel transitorio (revolución 4, 8 % por encima del nivel posterior) y un paso de tiempo ligado a h limitan lo que la serie puede decir: un ajuste de tres parámetros tiene un grado de libertad, su exponente es el del refinamiento acoplado espacio–tiempo y su asíntota es una asíntota del nivel de la revolución 4, no del convergido (App. C.3, Tabla C.11). La afirmación respaldada es que la dependencia de $C_P$ con la malla entre M2 y M3 es del orden de 0.3 % en la revolución 4, pequeña frente a las diferencias entre las ejecuciones y las referencias; no se ejecutó ninguna malla más fina que M3, de modo que no se excluye un efecto de una malla más fina.

### 3.3.2 Paso de tiempo

En la ejecución del brazo de Glauert (malla M3, el único brazo y malla con un par de pasos de tiempo) la ejecución de 20 revoluciones se continuó cinco revoluciones más con el paso de tiempo a la mitad (Tabla 3.7). La diferencia directa es <!-- BEGIN value:timestep/direct_pct|+.2f -->-0.35<!-- END value:timestep/direct_pct|+.2f --> %, pero el brazo de referencia sigue derivando a <!-- BEGIN value:long_runs/m3/drift_pct_per_rev|+.3f -->-0.065<!-- END value:long_runs/m3/drift_pct_per_rev|+.3f --> %/rev en la revolución 20, de modo que la mayor parte de la diferencia es convergencia que ese brazo aún debía. Extrapolando cada brazo geométricamente (Aitken, con las últimas tres medias por revolución) se obtienen asíntotas que difieren en <!-- BEGIN value:timestep/asymptote_pct|+.2f -->-0.19<!-- END value:timestep/asymptote_pct|+.2f --> %, dentro del criterio de 0.3 % fijado para la plataforma, el límite de aceptación del efecto del paso de tiempo sobre el $C_P$ asintótico (registro de congelación de la plataforma, App. C.1). El paso de tiempo, por tanto, no condiciona el resultado en el nivel de 0.2–0.4 % en esta malla; el par no se repitió en otra malla ni en el brazo D&S.

<!-- BEGIN table:timestep_check|Table 3.7 -->
**Table 3.7. Time-step check on mesh M3 (ALM, Glauert tip; screening: one mesh, one pair of time steps, the dt arm is the mean of its revolution 20 alone while the dt/2 arm is the mean of revolutions 24-25)**

| arm | revolutions | C_P, mean of revs | drift δ_n [%/rev] | C_P asymptote (Aitken) |
|---|---|---|---|---|
| dt = 0.0187 s | 20 | 0.53633 | -0.065 | 0.53443 |
| dt/2 = 0.00935 s | 24-25 | 0.53444 | -0.029 | 0.53342 |
| difference dt/2 over dt [%] |  | -0.35 |  | -0.19 |

*Provenance: App. C.1.*
<!-- END table:timestep_check|Table 3.7 -->

### 3.3.3 Convergencia iterativa (por revolución)

Las ejecuciones de 20 revoluciones decaen geométricamente hacia un nivel (Fig. 3.2). Se usa una única definición de la deriva en todo el informe: δₙ = (C_{P,n} − C_{P,n−1})/C_{P,n−1} en %/rev en la última revolución simulada n; un nivel es «la media de las revoluciones 19–20»; un valor extrapolado es la «asíntota (Aitken)». En la revolución 20 la deriva es <!-- BEGIN value:long_runs/t19_alm/drift_pct_per_rev|+.3f -->-0.071<!-- END value:long_runs/t19_alm/drift_pct_per_rev|+.3f --> %/rev (ALM, punta D&S), <!-- BEGIN value:long_runs/t19_asm/drift_pct_per_rev|+.3f -->-0.077<!-- END value:long_runs/t19_asm/drift_pct_per_rev|+.3f --> (ASM, punta D&S), <!-- BEGIN value:long_runs/m3/drift_pct_per_rev|+.3f -->-0.065<!-- END value:long_runs/m3/drift_pct_per_rev|+.3f --> (ALM, punta de Glauert) y <!-- BEGIN value:long_runs/asm_g/drift_pct_per_rev|+.3f -->-0.070<!-- END value:long_runs/asm_g/drift_pct_per_rev|+.3f --> (ASM, punta de Glauert). La asíntota de Aitken difiere en <!-- BEGIN value:long_runs/t19_alm/asymptote_gap_pct|+.1f -->-0.4<!-- END value:long_runs/t19_alm/asymptote_gap_pct|+.1f --> % de la media de las revoluciones 19–20 (ALM, punta D&S: <!-- BEGIN value:long_runs/t19_alm/cp|.4f -->0.5637<!-- END value:long_runs/t19_alm/cp|.4f --> y <!-- BEGIN value:long_runs/t19_alm/asymptote|.4f -->0.5613<!-- END value:long_runs/t19_alm/asymptote|.4f -->), de modo que cada nivel de $C_P$ citado aquí está aproximadamente 0.4 % por encima de su propia asíntota; es pequeño frente a los hallazgos y no se corrige. Las ejecuciones de continuación (revoluciones 21–23 tras un reinicio) siguen relajándose (δ = <!-- BEGIN value:long_runs/ctrl/drift_pct_per_rev|+.2f -->-0.45<!-- END value:long_runs/ctrl/drift_pct_per_rev|+.2f --> y <!-- BEGIN value:long_runs/ds_cont/drift_pct_per_rev|+.2f -->-0.39<!-- END value:long_runs/ds_cont/drift_pct_per_rev|+.2f --> %/rev) y se usan solo para el par de puntas con la misma biblioteca de la Tabla 3.9. La tabla completa por ejecución es la Tabla C.3 y las revoluciones seleccionadas son la Tabla C.8 (App. C.3).

**Fig. 3.2. Historia de $C_P$ de las ejecuciones frente a las referencias (todas las ejecuciones conservadas).** Qué observar: toda ejecución decae geométricamente y ninguna ha alcanzado su asíntota; las referencias son líneas horizontales, el intervalo de OLAF una banda. El eje y está truncado a 0.45–0.70.

![Historia de C_P de las ejecuciones frente a las referencias](../figures/iea/fig05_rev_history.png)

## 3.4 Resultados a nivel de rotor

Las cuatro configuraciones son los brazos de punta D&S y de Glauert del ALM y del ASM (Tabla 3.8). $C_P$ y $C_T$ son las salidas del módulo promediadas en las dos últimas revoluciones completas; el coeficiente de torque $C_Q$ lleva el mismo error relativo que $C_P$ (Q = P/Ω) y está en la Tabla C.3. Los porcentajes son respecto del extremo superior y del inferior del intervalo de OLAF de la Tabla 3.5 (no frente a un solo punto), con la tolerancia de inclinación de primer orden en su propia columna.

<!-- BEGIN table:rotor_main|Table 3.8 -->
**Table 3.8. Rotor-level results of the four configurations: mean of the last 2 complete revolutions; delta_n = (C_P,n - C_P,n-1)/C_P,n-1 in %/rev at the last simulated revolution n; 'over OLAF interval' = percent over the top and over the bottom of the interval spanned by the reported, shaft-derived and force-integrated OLAF values (C_P 0.5063 to 0.5312, C_T 0.8135 to 0.9008), with the position of the run against it; the tilt column is the first-order allowance C_P x cos^3(tilt) over the reported OLAF C_P**

| configuration | C_P | C_T | P [MW] | T [MN] | drift δ_n [%/rev] | C_P over OLAF interval [%] | C_P x cos^3(tilt) over OLAF reported [%] | C_T over OLAF interval [%] |
|---|---|---|---|---|---|---|---|---|
| ALM, D&S tip, 20 rev | 0.5637 | 0.8234 | 19.13 | 2.621 | -0.071 | +6.1 to +11.3 (above) | +4.4 | -8.6 to +1.2 (inside) |
| ASM, D&S tip, 20 rev | 0.6066 | 0.8443 | 20.58 | 2.688 | -0.077 | +14.2 to +19.8 (above) | +12.3 | -6.3 to +3.8 (inside) |
| ALM, Glauert tip, 20 rev | 0.5365 | 0.7708 | 18.21 | 2.454 | -0.065 | +1.0 to +6.0 (above) | -0.7 | -14.4 to -5.2 (below) |
| ASM, Glauert tip, 20 rev | 0.5743 | 0.7877 | 19.49 | 2.508 | -0.070 | +8.1 to +13.4 (above) | +6.3 | -12.6 to -3.2 (below) |

*Provenance: App. C.1.*
<!-- END table:rotor_main|Table 3.8 -->

**Fig. 3.3. $C_P$ y $C_T$ de las cuatro configuraciones frente a las referencias.** Los ejes comienzan en cero. La banda clara es el rango de todos los valores de referencia en el punto de operación del CFD, la banda oscura el intervalo de OLAF; WISDEM y CCBlade son líneas horizontales; la línea discontinua es la ejecución BEM de OpenFAST a 10.59 m/s y 7.56 rpm, un punto de operación distinto. Qué observar: $C_T$ del ALM D&S queda dentro de la banda de OLAF, $C_P$ de toda configuración queda por encima de ella.

![C_P y C_T de las cuatro configuraciones y las bandas de referencia](../figures/iea/fig06_rotor_coefficients.png)

Lectura de la Tabla 3.8 y la Fig. 3.3:

- El ALM D&S está <!-- BEGIN value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f -->+6.1<!-- END value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f --> a <!-- BEGIN value:rotor_interval/t19_alm/cp_vs_olaf_bottom_pct|+.1f -->+11.3<!-- END value:rotor_interval/t19_alm/cp_vs_olaf_bottom_pct|+.1f --> % por encima del intervalo de OLAF en $C_P$ y dentro de él en $C_T$ (<!-- BEGIN value:rotor_interval/t19_alm/ct_vs_olaf_top_pct|+.1f -->-8.6<!-- END value:rotor_interval/t19_alm/ct_vs_olaf_top_pct|+.1f --> a <!-- BEGIN value:rotor_interval/t19_alm/ct_vs_olaf_bottom_pct|+.1f -->+1.2<!-- END value:rotor_interval/t19_alm/ct_vs_olaf_bottom_pct|+.1f --> %). Con la corrección por inclinación la brecha respecto del $C_P$ de OLAF reportado es <!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f -->+4.4<!-- END value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f --> % (<!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_int_pct|+.1f -->+9.5<!-- END value:tilt_adjusted/t19_alm/vs_olaf_int_pct|+.1f --> % frente al valor integrado por fuerzas).
- El ALM con punta de Glauert es el más cercano al $C_P$ de OLAF reportado (<!-- BEGIN value:rotor_agreement/m3/olaf/cp_pct|+.1f -->+1.0<!-- END value:rotor_agreement/m3/olaf/cp_pct|+.1f --> %), pero su $C_T$ queda por debajo del intervalo de OLAF, y su banda de punta está subcargada (§3.5). Está más cerca en $C_P$ porque el factor de punta de Glauert elimina el exceso de la banda de punta sobre el perfil de OLAF integrado por fuerzas (<!-- BEGIN value:torque_excess/m3/bands/0.9-1|+.3f -->+0.003<!-- END value:torque_excess/m3/bands/0.9-1|+.3f --> en r/R 0.9–1.0, frente a <!-- BEGIN value:torque_excess/t19_alm/bands/0.9-1|+.3f -->+0.020<!-- END value:torque_excess/t19_alm/bands/0.9-1|+.3f --> para el ALM D&S), no porque el exceso en 0.7–0.9 sea menor (<!-- BEGIN value:torque_excess/m3/bands/0.7-0.9|+.3f -->+0.029<!-- END value:torque_excess/m3/bands/0.7-0.9|+.3f --> frente a <!-- BEGIN value:torque_excess/t19_alm/bands/0.7-0.9|+.3f -->+0.030<!-- END value:torque_excess/t19_alm/bands/0.7-0.9|+.3f -->).
- Ambas configuraciones del ASM están por encima del intervalo de OLAF en $C_P$, desde <!-- BEGIN value:rotor_interval/asm_g/cp_vs_olaf_top_pct|+.1f -->+8.1<!-- END value:rotor_interval/asm_g/cp_vs_olaf_top_pct|+.1f --> % sobre su extremo superior (punta de Glauert) hasta <!-- BEGIN value:rotor_interval/t19_asm/cp_vs_olaf_bottom_pct|+.1f -->+19.8<!-- END value:rotor_interval/t19_asm/cp_vs_olaf_bottom_pct|+.1f --> % sobre su extremo inferior (punta D&S).
- La banda de aceptación provisional para $C_P$ de la Definición de Modelo, [<!-- BEGIN value:model_definition_band/lo|.3f -->0.476<!-- END value:model_definition_band/lo|.3f -->, <!-- BEGIN value:model_definition_band/hi|.3f -->0.546<!-- END value:model_definition_band/hi|.3f -->], fijada antes de las ejecuciones IEA, es superada por el ALM D&S y contiene al ALM de Glauert (<!-- BEGIN value:long_runs/m3/cp|.4f -->0.5365<!-- END value:long_runs/m3/cp|.4f -->).

**Pares controlados.** La Tabla 3.9 aísla un cambio cada vez: el modelo de pala (ASM sobre ALM) y el tratamiento de punta (D&S sobre punta de Glauert con la misma biblioteca, revoluciones de continuación 22–23, todavía relajándose). Los pares de aumento rotacional y de góndola y la diferencia entre las dos bibliotecas con punta de Glauert están en App. C.3 (Tabla C.9). El aumento rotacional de Du–Selig con coeficientes unitarios añade <!-- BEGIN value:pairs/ra_over_m3/cp_pct|+.2f -->+0.74<!-- END value:pairs/ra_over_m3/cp_pct|+.2f --> % en $C_P$ (sobre todo en la raíz en pérdida) y la góndola <!-- BEGIN value:pairs/nac_on_over_nac_off/cp_pct|+.2f -->+0.27<!-- END value:pairs/nac_on_over_nac_off/cp_pct|+.2f --> %. Los pares del ASM se discuten en §3.6.

<!-- BEGIN table:model_pairs_main|Table 3.9 -->
**Table 3.9. Controlled pairs at the rotor level: the blade model and the tip treatment (B over A; mean of the revolutions of B / A); the rotational-augmentation and nacelle pairs: App. C.3**

| pair | mean of revs B / A | C_P B | C_P A | C_P [%] | C_T [%] | C_Q [%] |
|---|---|---|---|---|---|---|
| ASM over ALM, Glauert tip + root | 19-20 / 19-20 | 0.5743 | 0.5365 | +7.05 | +2.19 | +7.05 |
| ASM over ALM, D&S tip + Glauert root | 19-20 / 19-20 | 0.6066 | 0.5637 | +7.61 | +2.54 | +7.61 |
| D&S tip over Glauert tip (same library, continuation revs) | 22-23 / 22-23 | 0.5666 | 0.5461 | +3.77 | +5.01 | +3.77 |

*Provenance: App. C.1.*
<!-- END table:model_pairs_main|Table 3.9 -->

**Resultado independiente con turbinesFoam en el mismo rotor.** [Miroux2024] reportan $C_P$ <!-- BEGIN value:literature/miroux_of/cp|.3f -->0.527<!-- END value:literature/miroux_of/cp|.3f --> y $C_T$ <!-- BEGIN value:literature/miroux_of/ct|.3f -->0.804<!-- END value:literature/miroux_of/ct|.3f --> para un ALM de turbinesFoam en un punto ligeramente distinto (10.59 m/s, TSR 9, con torre y plataforma flotante). El ALM D&S de aquí está <!-- BEGIN value:literature/miroux_of/cp_over_pct|+.1f -->+7.0<!-- END value:literature/miroux_of/cp_over_pct|+.1f --> % por encima en $C_P$ y <!-- BEGIN value:literature/miroux_of/ct_over_pct|+.1f -->+2.4<!-- END value:literature/miroux_of/ct_over_pct|+.1f --> % en $C_T$; la configuración de esa ejecución (corrección de punta, ancho de proyección, muestreo) no está documentada en la fuente, de modo que la diferencia no puede atribuirse (App. C.3). Existen estudios URANS de pala resuelta para este rotor a otras velocidades del viento ([Yi2026]; [deOliveira2023]); no están en el punto nominal y no se usan como árbitros.

## 3.5 Cargas a lo largo de la envergadura

En esta sección $c_n$ y $c_t$ son los coeficientes de fuerza normal y tangencial al **plano del rotor** (el par que proporciona CCBlade), no a la cuerda como en §2; los valores de OLAF en el sistema de la cuerda se rotan al plano del rotor con la torsión local. La pala 1 de cada ejecución se promedia en las dos últimas revoluciones; las razones son ejecución / referencia (Tabla 3.10, Fig. 3.4).

<!-- BEGIN table:spanwise_main|Table 3.10 -->
**Table 3.10. Rotor-plane c_n and c_t of blade 1 over the 15-revolution OLAF profile by r/R band (ratio run / OLAF; D&S = Dag-Sorensen tip correction; mean of the last revolutions)**

| band r/R | ALM D&S c_n/OLAF | ALM D&S c_t/OLAF | ASM D&S c_n/OLAF | ASM D&S c_t/OLAF | ALM Glauert c_n/OLAF | ALM Glauert c_t/OLAF |
|---|---|---|---|---|---|---|
| 0.1-0.3 | 0.949 | 0.935 | 0.940 | 0.926 | 0.712 | 0.622 |
| 0.3-0.5 | 0.997 | 0.998 | 1.011 | 1.028 | 0.986 | 0.991 |
| 0.5-0.7 | 1.006 | 1.036 | 1.039 | 1.124 | 1.005 | 1.034 |
| 0.7-0.9 | 1.033 | 1.144 | 1.069 | 1.274 | 1.014 | 1.136 |
| 0.9-1 | 1.063 | 1.273 | 1.080 | 1.343 | 0.747 | 0.988 |
| 0.3-0.9 | 1.011 | 1.035 | 1.038 | 1.101 | 1.000 | 1.028 |

*Provenance: App. C.1.*
<!-- END table:spanwise_main|Table 3.10 -->

**Fig. 3.4. Razones por banda del ALM D&S y del ASM respecto de CCBlade y OLAF.** Qué observar: $c_n$ y el ángulo de ataque se mantienen dentro de pocos por ciento y pocas décimas de grado de las referencias en r/R 0.3–0.9, mientras $c_t$ crece con el radio; el ASM está por encima del ALM en las bandas externas.

![Razones por banda del ALM D&S y del ASM respecto de CCBlade y OLAF](../figures/iea/fig10_band_ratios.png)

Estación por estación, en 0.3 ≤ r/R ≤ 0.9, el ALM D&S frente al OLAF convergido da: ángulo de ataque <!-- BEGIN value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f -->+0.15<!-- END value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f -->° (diferencia media), $c_n$ <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f -->+1.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f --> % (RMS <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/rms_pct|.1f -->2.2<!-- END value:spanwise_stats/t19_alm/olaf/c_n/rms_pct|.1f --> %, máximo <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/max_abs_pct|.1f -->5.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/max_abs_pct|.1f --> % en r/R <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/r_at_max|.3f -->0.899<!-- END value:spanwise_stats/t19_alm/olaf/c_n/r_at_max|.3f -->), $c_t$ <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/mean_pct|+.1f -->+7.5<!-- END value:spanwise_stats/t19_alm/olaf/c_t/mean_pct|+.1f --> % (RMS <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/rms_pct|.1f -->10.5<!-- END value:spanwise_stats/t19_alm/olaf/c_t/rms_pct|.1f --> %, máximo <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/max_abs_pct|.1f -->24.9<!-- END value:spanwise_stats/t19_alm/olaf/c_t/max_abs_pct|.1f --> % en r/R <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/r_at_max|.3f -->0.899<!-- END value:spanwise_stats/t19_alm/olaf/c_t/r_at_max|.3f -->). Frente a CCBlade las mismas magnitudes son <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/alpha [deg]/mean_diff|+.2f -->+0.39<!-- END value:spanwise_stats/t19_alm/ccblade/alpha [deg]/mean_diff|+.2f -->°, <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/c_n/mean_pct|+.1f -->+3.7<!-- END value:spanwise_stats/t19_alm/ccblade/c_n/mean_pct|+.1f --> % y <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/c_t/mean_pct|+.1f -->+11.4<!-- END value:spanwise_stats/t19_alm/ccblade/c_t/mean_pct|+.1f --> %. El criterio de que $c_n$ esté dentro de ±10 % de OLAF en cada una de las bandas 0.3–0.5, 0.5–0.7 y 0.7–0.9 lo cumplen los brazos D&S; la banda de punta 0.9–1.0 se reporta, no es un criterio. Los valores por banda, la comparación ASM/ALM y las figuras de $c_n$, $c_t$ y del ángulo de ataque a lo largo de la pala están en App. C.6.

La fuerza tangencial crece con el radio respecto de ambas referencias ($c_t$ / OLAF para el ALM D&S: <!-- BEGIN value:spanwise_bands/t19_alm/0.3-0.5/olaf/ct_ratio|.3f -->0.998<!-- END value:spanwise_bands/t19_alm/0.3-0.5/olaf/ct_ratio|.3f -->, <!-- BEGIN value:spanwise_bands/t19_alm/0.5-0.7/olaf/ct_ratio|.3f -->1.036<!-- END value:spanwise_bands/t19_alm/0.5-0.7/olaf/ct_ratio|.3f -->, <!-- BEGIN value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f -->1.144<!-- END value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f -->, <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f -->1.273<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f --> en las cuatro bandas externas) mientras $c_n$ y el ángulo de ataque se mantienen cercanos: el exceso está en la componente de fuerza que produce torque, no en el nivel de carga.

**Dónde está el exceso de potencia.** Integrando 3 $F_t$ r dr Ω a lo largo de la pala y separando por bandas (OLAF a partir de sus propias fuerzas en los nodos; Tabla 3.11, Fig. 3.5): para el ALM D&S el <!-- BEGIN value:torque_excess/t19_alm/outboard_share_pct|.0f -->91<!-- END value:torque_excess/t19_alm/outboard_share_pct|.0f --> % del exceso sobre el perfil de OLAF integrado de fuerzas (total <!-- BEGIN value:torque_excess/t19_alm/total|+.4f -->+0.0551<!-- END value:torque_excess/t19_alm/total|+.4f --> en $C_P$) está en r/R ≥ 0.7, y en el interior de r/R = 0.5 los dos concuerdan con una diferencia inferior a 0.001. El brazo de Glauert muestra el mismo exceso exterior en 0.7–0.9 (<!-- BEGIN value:torque_excess/m3/bands/0.7-0.9|+.3f -->+0.029<!-- END value:torque_excess/m3/bands/0.7-0.9|+.3f -->) con un pequeño exceso en la banda de punta (<!-- BEGIN value:torque_excess/m3/bands/0.9-1|+.3f -->+0.003<!-- END value:torque_excess/m3/bands/0.9-1|+.3f -->): el tratamiento de punta explica la banda 0.9–1.0, no la banda 0.7–0.9. El $C_P$ integrado del ALM (<!-- BEGIN value:torque_distribution/t19_alm/cp_integrated|.4f -->0.5614<!-- END value:torque_distribution/t19_alm/cp_integrated|.4f -->) reproduce el valor del módulo (<!-- BEGIN value:long_runs/t19_alm/cp|.4f -->0.5637<!-- END value:long_runs/t19_alm/cp|.4f -->) con una diferencia inferior a 0.5 %. La distribución por banda es la Tabla C.18.

<!-- BEGIN table:torque_excess|Table 3.11 -->
**Table 3.11. Power-coefficient (C_P) excess over the force-integrated OLAF profile by band (run minus OLAF); last column = share of the total excess lying at r/R >= 0.7**

| run | total excess | band 0-0.3 | band 0.3-0.5 | band 0.5-0.7 | band 0.7-0.9 | band 0.9-1 | share at r/R >= 0.7 [%] |
|---|---|---|---|---|---|---|---|
| ALM, D&S tip, 20 rev | +0.0551 | +0.0003 | +0.0002 | +0.0043 | +0.0302 | +0.0202 | 91 |
| ASM, D&S tip, 20 rev | +0.0980 | -0.0003 | +0.0032 | +0.0167 | +0.0530 | +0.0254 | 80 |
| ALM, Glauert tip, 20 rev | +0.0282 | -0.0076 | -0.0003 | +0.0040 | +0.0288 | +0.0034 | 114 |
| ASM, Glauert tip, 20 rev | +0.0660 | -0.0078 | +0.0023 | +0.0162 | +0.0490 | +0.0063 | 84 |

*Provenance: App. C.1.*
<!-- END table:torque_excess|Table 3.11 -->

**Fig. 3.5. Torque por unidad de envergadura y $C_P$ acumulado.** Qué observar: las curvas de $C_P$ acumulado se separan de la curva de OLAF solo más allá de r/R ≈ 0.7.

![Torque por unidad de envergadura y coeficiente de potencia acumulado](../figures/iea/fig11_torque_distribution.png)

## 3.6 ASM frente a ALM

No existe ninguna ejecución ASM en una malla más fina que M3, de modo que el desfase entre ASM y ALM en el rotor IEA no puede separarse de la resolución de esta malla. El ASM supera al ALM en <!-- BEGIN value:pairs/asm_g_over_m3/cp_pct|+.2f -->+7.05<!-- END value:pairs/asm_g_over_m3/cp_pct|+.2f --> % en $C_P$ con la punta de Glauert y <!-- BEGIN value:pairs/t19_asm_over_t19_alm/cp_pct|+.2f -->+7.61<!-- END value:pairs/t19_asm_over_t19_alm/cp_pct|+.2f --> % con la punta D&S; el empuje cambia solo <!-- BEGIN value:pairs/asm_g_over_m3/ct_pct|+.2f -->+2.19<!-- END value:pairs/asm_g_over_m3/ct_pct|+.2f --> % y <!-- BEGIN value:pairs/t19_asm_over_t19_alm/ct_pct|+.2f -->+2.54<!-- END value:pairs/t19_asm_over_t19_alm/ct_pct|+.2f --> % (Tabla 3.9). En Phase VI el ASM reproduce el ALM con una diferencia inferior a 0.46 puntos porcentuales en los errores de potencia y empuje (§2.4.3, Tabla 2.10), como cabe esperar de una formulación que deposita franjas con la misma velocidad muestreada. El criterio de equivalencia de 3 % fijado antes de las ejecuciones ASM de IEA **no se cumple**, por tanto.

Por bandas (App. C.6, Tabla C.17) la superficie ve un ángulo de ataque local mayor que la línea (+0.16 a +0.95° por banda, <!-- BEGIN value:asm_vs_alm_bands/D&S + Glauert root/0.1-1/d_alpha|+.2f -->+0.40<!-- END value:asm_vs_alm_bands/D&S + Glauert root/0.1-1/d_alpha|+.2f -->° agrupado con la punta D&S) y la carga lo sigue a través de la polar; $c_t$ del ASM sobre el ALM es <!-- BEGIN value:asm_vs_alm_bands/D&S + Glauert root/0.1-1/ct_ratio|.3f -->1.028<!-- END value:asm_vs_alm_bands/D&S + Glauert root/0.1-1/ct_ratio|.3f --> agrupado y <!-- BEGIN value:asm_vs_alm_bands/D&S + Glauert root/0.7-0.9/ct_ratio|.3f -->1.113<!-- END value:asm_vs_alm_bands/D&S + Glauert root/0.7-0.9/ct_ratio|.3f --> en r/R 0.7–0.9. Con las mismas polares pero no el mismo muestreo de velocidad (anillo para el ALM, puntos medios de las franjas de cuerda para el ASM, Tabla 3.3) el ASM no reproduce, por tanto, al ALM en esta malla y no mejora la concordancia con las referencias. Las ejecuciones de §3.7 añaden una comparación controlada: el ASM muestrea en franjas de cuerda cualquiera que sea el ajuste de muestreo, y con el ALM en muestreo puntual (la definición de producción) los dos difieren en <!-- BEGIN value:multigeom/iea34/contrasts/asm_over_alm_point/cp_pct|+.1f -->-4.0<!-- END value:multigeom/iea34/contrasts/asm_over_alm_point/cp_pct|+.1f --> % (3.4 MW), <!-- BEGIN value:multigeom/iea15/contrasts/asm_over_alm_point/cp_pct|+.1f -->-2.5<!-- END value:multigeom/iea15/contrasts/asm_over_alm_point/cp_pct|+.1f --> % (15 MW) y <!-- BEGIN value:multigeom/iea22/contrasts/asm_over_alm_point/cp_pct|+.1f -->-1.8<!-- END value:multigeom/iea22/contrasts/asm_over_alm_point/cp_pct|+.1f --> % (22 MW) en $C_P$, frente a <!-- BEGIN value:multigeom/iea34/contrasts/asm_over_alm_ring/cp_pct|+.1f -->+7.3<!-- END value:multigeom/iea34/contrasts/asm_over_alm_ring/cp_pct|+.1f -->, <!-- BEGIN value:multigeom/iea15/contrasts/asm_over_alm_ring/cp_pct|+.1f -->+7.6<!-- END value:multigeom/iea15/contrasts/asm_over_alm_ring/cp_pct|+.1f --> y <!-- BEGIN value:multigeom/iea22/contrasts/asm_over_alm_ring/cp_pct|+.1f -->+5.5<!-- END value:multigeom/iea22/contrasts/asm_over_alm_ring/cp_pct|+.1f --> % con el ALM en anillo. Con la evidencia de estos tres rotores, la mayor parte del desfase es la diferencia entre las dos definiciones de muestreo y no un efecto de resolución de la cuerda; la diferencia de 3.4 MW supera la cota de 3 % (§3.7, punto 4).

## 3.7 Tres rotores: IEA 3.4, 15 y 22 MW

**Pregunta.** ¿Se reproducen los resultados de CFD puramente numéricos en otras geometrías de rotor, frente a referencias numéricas, cuando el modelo es el validado frente a las mediciones de Phase VI en flujo adherido? Responden doce casos de 20 revoluciones (Tabla 3.2): tres rotores, dos modelos de pala (ALM, ASM) y dos ajustes de muestreo de velocidad. Han terminado <!-- BEGIN value:multigeom/n_complete|d -->12<!-- END value:multigeom/n_complete|d --> de <!-- BEGIN value:multigeom/n_cases|d -->12<!-- END value:multigeom/n_cases|d -->.

**Montaje.** El modelo es el de la definición de producción de Phase VI (§1.2, Tabla 1.2) en los doce casos, salvo que los casos en anillo muestrean la velocidad en el anillo: corrección de punta D&S, factor de raíz de Glauert, corrección de punta cercana $F_{Cl}$, ε = 2 $m_f$ h con el piso de cuerda c/4 del ALM, polares con el reescalado del Reynolds de la resistencia, sin pérdida dinámica ni aumento rotacional. Solo varían el modelo de pala (ALM, o ASM con cinco franjas a lo largo de la cuerda) y el muestreo de velocidad: *anillo* es el anillo de 16 puntos de radio 3.3 ε de la configuración IEA (Tabla 3.3), *punto* es el muestreo en el elemento, como en Phase VI (la definición de producción); el ASM muestrea en franjas de cuerda sea cual sea el ajuste. Los rotores son el IEA 3.4-130-RWT (terrestre; [Bortolotti2019]), el IEA 15-240-RWT y el IEA 22-280-RWT, cada uno en el punto nominal de sus archivos de referencia, sin inclinación, con la torre y el paso de tiempo de la plataforma. Los parámetros de los rotores y las diferencias respecto de la ejecución de Phase VI (paso de tiempo, torre, malla, polares, ventana de promediado) están en App. C.9, Tabla C.23.

**Referencias.** Cada rotor se compara con sus propias referencias numéricas en su propio punto de operación: OpenFAST AeroDyn BEM y OLAF para los rotores de 3.4 y 22 MW (se añade la tabla publicada de CCBlade para 3.4 MW), y OLAF, CCBlade y WISDEM para el rotor de 15 MW (§3.2.4; su ejecución BEM de OpenFAST está en otro punto de operación y se lista, no se usa). El intervalo de OLAF tiene el mismo conjunto de procedencias en todos los rotores (reportado, a partir de cargas, integrado de fuerzas; pie de la Tabla 3.12); la clase BEM no tiene valor integrado de fuerzas. Todos los valores están en la Tabla C.24; las referencias de 15 MW llevan una inclinación del eje de 6° que los casos CFD no tienen; las de 3.4 y 22 MW no tienen inclinación.

<!-- BEGIN table:multigeom_rotor|Table 3.12 -->
**Table 3.12. Rotor-level results of the nine distinct runs on the three IEA rotors (ALM and ASM, ring or point sampling, near-tip correction on): mean of the last 2 complete revolutions of 20; P and T from the coefficients with rho = 1.225 and each rotor's own R and V; the ASM rows are 'any sampling' (its ring and point cases have identical output and are one run); 'vs OLAF' and 'vs BEM' = percent over the top and over the bottom of the interval of the numerical references at the CFD operating point, with the position of the run against it. The OLAF interval has the same provenance set on every rotor: the coefficient 'reported' by the code, the one 'from rotor loads' (3.4 and 22 MW; 'from shaft loads' for the 15 MW) and the force-integrated one; the BEM class is OpenFAST BEM (3.4 and 22 MW) or CCBlade and WISDEM (15 MW, whose OpenFAST BEM run is at another operating point) and has no such value; the 15 MW references carry a shaft tilt that the CFD cases do not (App. C.9)**

| turbine | model | sampling | C_P | P [MW] | C_T | T [MN] | C_P vs OLAF [%] | C_T vs OLAF [%] | C_P vs BEM [%] | C_T vs BEM [%] |
|---|---|---|---|---|---|---|---|---|---|---|
| IEA 3.4 MW | ALM | ring | 0.5548 | 4.25 | 0.8511 | 0.664 | +7.5 to +9.4 (above) | +0.4 to +2.0 (above) | +13.0 to +18.1 (above) | +3.4 to +5.9 (above) |
| IEA 3.4 MW | ALM | point | 0.6198 | 4.75 | 0.8809 | 0.688 | +20.2 to +22.2 (above) | +3.9 to +5.6 (above) | +26.3 to +32.0 (above) | +7.0 to +9.6 (above) |
| IEA 3.4 MW | ASM | any | 0.5952 | 4.56 | 0.8670 | 0.677 | +15.4 to +17.4 (above) | +2.2 to +3.9 (above) | +21.3 to +26.7 (above) | +5.3 to +7.9 (above) |
| IEA 15 MW | ALM | ring | 0.5626 | 19.09 | 0.8216 | 2.616 | +5.9 to +11.1 (above) | -8.8 to +1.0 (inside) | +14.6 to +21.8 (above) | +3.6 to +6.5 (above) |
| IEA 15 MW | ALM | point | 0.6208 | 21.07 | 0.8512 | 2.710 | +16.9 to +22.6 (above) | -5.5 to +4.6 (inside) | +26.4 to +34.4 (above) | +7.3 to +10.3 (above) |
| IEA 15 MW | ASM | any | 0.6053 | 20.54 | 0.8424 | 2.682 | +14.0 to +19.6 (above) | -6.5 to +3.6 (inside) | +23.3 to +31.1 (above) | +6.2 to +9.2 (above) |
| IEA 22 MW | ALM | ring | 0.4966 | 26.60 | 0.6579 | 3.165 | +7.0 to +9.8 (above) | -0.8 to +1.2 (inside) | +7.9 to +9.8 (above) | +1.0 to +2.5 (above) |
| IEA 22 MW | ALM | point | 0.5332 | 28.56 | 0.6777 | 3.260 | +15.0 to +17.9 (above) | +2.2 to +4.3 (above) | +15.9 to +17.9 (above) | +4.0 to +5.6 (above) |
| IEA 22 MW | ASM | any | 0.5237 | 28.05 | 0.6718 | 3.232 | +12.9 to +15.8 (above) | +1.3 to +3.4 (above) | +13.8 to +15.8 (above) | +3.1 to +4.7 (above) |

*Provenance: App. C.1.*
<!-- END table:multigeom_rotor|Table 3.12 -->

**Fig. 3.6. $C_P$ y $C_T$ de las nueve ejecuciones distintas frente a los intervalos de referencia.** Qué ver: el ALM con muestreo en anillo (azul continuo) es el más próximo al intervalo de OLAF (gris) en potencia en todos los rotores, y el ALM con muestreo puntual (rayado) el más alejado; el ASM (rojo) es una sola barra, porque sus casos de anillo y de punto son la misma ejecución; el empuje queda dentro del intervalo de OLAF o en su borde. Barras de error: el recorrido de las tres medias de ventana de <!-- BEGIN value:multigeom/window_summary/windows_revs|d -->2<!-- END value:multigeom/window_summary/windows_revs|d --> revoluciones y la asíntota de Aitken (Tabla 3.14).

![C_P y C_T de los casos multigeometría frente a los intervalos de referencia](../figures/iea/fig14_multigeom_rotor.png)

**Fig. 3.7. $C_P$ por revolución de los casos multigeometría.** Qué ver: todos los casos decaen y están a menos de 0.1 %/rev de su nivel en la revolución 20 (Tabla C.25); los desfases entre casos y respecto de los intervalos de referencia son mucho mayores que la deriva restante. Ejes truncados.

![C_P por revolución de los casos multigeometría](../figures/iea/fig13_multigeom_rev_history.png)

**Lectura.** Una frase por hallazgo; los valores están en las tablas indicadas.

1. **El empuje se reproduce en los tres rotores** (Tabla 3.12). El ALM con muestreo en anillo está dentro del intervalo de OLAF en los rotores de 15 y 22 MW y de <!-- BEGIN value:multigeom/iea34/cases/alm_ring/ct_vs_olaf_top_pct|+.1f -->+0.4<!-- END value:multigeom/iea34/cases/alm_ring/ct_vs_olaf_top_pct|+.1f --> a <!-- BEGIN value:multigeom/iea34/cases/alm_ring/ct_vs_olaf_bottom_pct|+.1f -->+2.0<!-- END value:multigeom/iea34/cases/alm_ring/ct_vs_olaf_bottom_pct|+.1f --> % por encima de él en el rotor de 3.4 MW; el ASM y el ALM con muestreo puntual tienen entre 1 y 4 % más de empuje (Tabla 3.13) y quedan dentro del intervalo o a pocos puntos porcentuales por encima de su extremo superior.
2. **La potencia no se reproduce dentro del 10 %, y el exceso tiene el mismo tamaño en los tres rotores** (Tabla 3.12). El ALM con muestreo en anillo queda de <!-- BEGIN value:multigeom/headline/alm_ring/cp_top_min_pct|+.1f -->+5.9<!-- END value:multigeom/headline/alm_ring/cp_top_min_pct|+.1f --> a <!-- BEGIN value:multigeom/headline/alm_ring/cp_top_max_pct|+.1f -->+7.5<!-- END value:multigeom/headline/alm_ring/cp_top_max_pct|+.1f --> % por encima del extremo superior del intervalo de OLAF; el exceso no es propio del rotor IEA de 15 MW ni de sus archivos de referencia, porque aparece en un rotor terrestre y en dos marinos con referencias de OpenFAST BEM, OLAF, CCBlade y WISDEM.
3. **El muestreo puntual, el ajuste de Phase VI, agranda el exceso de potencia** (Tablas 3.12, 3.13). El ALM de la definición de producción tiene de <!-- BEGIN value:multigeom/headline/alm_point_over_ring/cp_min_pct|+.1f -->+7.4<!-- END value:multigeom/headline/alm_point_over_ring/cp_min_pct|+.1f --> a <!-- BEGIN value:multigeom/headline/alm_point_over_ring/cp_max_pct|+.1f -->+11.7<!-- END value:multigeom/headline/alm_point_over_ring/cp_max_pct|+.1f --> % más de $C_P$ que el ALM en anillo y queda de <!-- BEGIN value:multigeom/headline/alm_point/cp_top_min_pct|+.1f -->+15.0<!-- END value:multigeom/headline/alm_point/cp_top_min_pct|+.1f --> a <!-- BEGIN value:multigeom/headline/alm_point/cp_top_max_pct|+.1f -->+20.2<!-- END value:multigeom/headline/alm_point/cp_top_max_pct|+.1f --> % por encima del extremo superior del intervalo de OLAF (de <!-- BEGIN value:multigeom/headline/alm_point/cp_bottom_min_pct|+.1f -->+17.9<!-- END value:multigeom/headline/alm_point/cp_bottom_min_pct|+.1f --> a <!-- BEGIN value:multigeom/headline/alm_point/cp_bottom_max_pct|+.1f -->+22.6<!-- END value:multigeom/headline/alm_point/cp_bottom_max_pct|+.1f --> % por encima de su extremo inferior): el muestreo con el que se validó la potencia de Phase VI frente a mediciones es el más alejado de las referencias numéricas en los rotores IEA. Las dos comparaciones no son transferibles de una a otra (un rotor de regulación por pérdida frente a mediciones, rotores de regulación por pitch frente a códigos que comparten las polares, con intervalos de referencia de 2 a 6 % de ancho: Tabla C.27), la dirección concuerda con la hipótesis 3 de §3.8, y no se mide en qué parte de la pala surge la diferencia porque estos casos escriben solo salida a nivel de rotor.
4. **El ASM ignora el ajuste de muestreo; su desfase respecto del ALM es sobre todo el muestreo** (Tabla 3.13). Los casos ASM en anillo y en punto tienen salidas idénticas byte a byte (App. C.9), de modo que los doce casos son nueve ejecuciones distintas. El ASM queda de <!-- BEGIN value:multigeom/headline/asm_over_alm_ring/cp_min_pct|+.1f -->+5.5<!-- END value:multigeom/headline/asm_over_alm_ring/cp_min_pct|+.1f --> a <!-- BEGIN value:multigeom/headline/asm_over_alm_ring/cp_max_pct|+.1f -->+7.6<!-- END value:multigeom/headline/asm_over_alm_ring/cp_max_pct|+.1f --> % por encima del ALM en anillo y de <!-- BEGIN value:multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f -->-4.0<!-- END value:multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f --> a <!-- BEGIN value:multigeom/headline/asm_over_alm_point/cp_max_pct|+.1f -->-1.8<!-- END value:multigeom/headline/asm_over_alm_point/cp_max_pct|+.1f --> % respecto del ALM puntual: el desfase cambia de signo, el criterio de 3 % no se cumple con muestreo en anillo en ningún rotor, y con muestreo puntual se supera solo en el rotor de 3.4 MW; lo que queda es lo que tendría que comprobar una ejecución ASM en una malla más fina (hipótesis 5 de §3.8).
5. **La corrección de punta cercana mueve la potencia del rotor en aproximadamente 0.2 %** en el par en anillo del IEA 15 MW (<!-- BEGIN value:multigeom/iea15/cases/alm_ring/cp_vs_t19_pct|+.2f -->-0.20<!-- END value:multigeom/iea15/cases/alm_ring/cp_vs_t19_pct|+.2f --> % ALM, <!-- BEGIN value:multigeom/iea15/cases/asm_ring/cp_vs_t19_pct|+.2f -->-0.21<!-- END value:multigeom/iea15/cases/asm_ring/cp_vs_t19_pct|+.2f --> % ASM; App. C.9); su efecto en la banda de punta no se mide porque los casos no escribieron salida por elemento.
6. **La convergencia iterativa y la ventana de promediado no explican ninguna de estas diferencias.** La deriva en la revolución 20 es inferior a 0.1 %/rev en todas las ejecuciones (Tabla C.25) y la ventana desplaza la media como máximo <!-- BEGIN value:multigeom/window_summary/cp_range_pct_max|.2f -->0.46<!-- END value:multigeom/window_summary/cp_range_pct_max|.2f --> % (Tabla 3.14), frente a desfases de 5 % y más; la dependencia de estos casos con la malla y el paso de tiempo no se estudió (§3.3).

**Qué muestra esto.** Los resultados de CFD se reproducen en las tres geometrías en patrón y tamaño: empuje a pocos puntos porcentuales del intervalo de OLAF y potencia por encima de él, el orden anillo < punto en potencia y un desfase del ASM del mismo signo. No concuerdan con las referencias numéricas en potencia dentro del ±10 % usado para Phase VI con el muestreo de Phase VI. Las referencias numéricas comparten las polares con la CFD, de modo que la comparación verifica la cadena de implementación en otras geometrías, no la física; la definición de producción validada en Phase VI no debe citarse como validada en potencia en los rotores IEA.

<!-- BEGIN table:multigeom_contrasts|Table 3.13 -->
**Table 3.13. Contrasts between the cases of each rotor (100 (first - second)/second of the 20-revolution coefficients); the ASM does not read the velocity-sampling setting, so its ring and point cases are the same run and no ASM point-over-ring contrast is listed**

| turbine | contrast | C_P [%] | C_T [%] |
|---|---|---|---|
| IEA 3.4 MW | ALM: point over ring | +11.73 | +3.50 |
| IEA 3.4 MW | ASM over ALM, ring sampling | +7.28 | +1.86 |
| IEA 3.4 MW | ASM over ALM, point sampling | -3.98 | -1.58 |
| IEA 15 MW | ALM: point over ring | +10.35 | +3.60 |
| IEA 15 MW | ASM over ALM, ring sampling | +7.60 | +2.54 |
| IEA 15 MW | ASM over ALM, point sampling | -2.49 | -1.02 |
| IEA 22 MW | ALM: point over ring | +7.38 | +3.01 |
| IEA 22 MW | ASM over ALM, ring sampling | +5.47 | +2.13 |
| IEA 22 MW | ASM over ALM, point sampling | -1.78 | -0.86 |

*Provenance: App. C.1.*
<!-- END table:multigeom_contrasts|Table 3.13 -->

**Incertidumbre de la ventana de promediado.**

<!-- BEGIN table:multigeom_window|Table 3.14 -->
**Table 3.14. Window sensitivity of the 2-revolution mean of the nine distinct runs: C_P of three consecutive windows of 2 revolutions (revolutions 15-16, 17-18, 19-20; window 3 is the mean of the rotor-level results of §3.7); range = 100 (largest - smallest window mean)/window 3; Aitken gap = 100 (asymptote - window 3)/window 3 of the last three revolutions (n/a: the revolutions do not decay geometrically); uncertainty interval = the span of the three window means and the asymptote, in percent of window 3; the same for C_T on the right**

| turbine | model | sampling | C_P window 1 | C_P window 2 | C_P window 3 | C_P window range [%] | C_P Aitken gap [%] | C_P uncertainty interval [%] | C_T window range [%] | C_T Aitken gap [%] | C_T uncertainty interval [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| IEA 3.4 MW | ALM | ring | 0.5570 | 0.5557 | 0.5548 | 0.40 | -0.43 | -0.43 to +0.40 | 0.15 | -0.16 | -0.16 to +0.15 |
| IEA 3.4 MW | ALM | point | 0.6227 | 0.6211 | 0.6198 | 0.46 | -0.38 | -0.38 to +0.46 | 0.17 | -0.16 | -0.16 to +0.17 |
| IEA 3.4 MW | ASM | any | 0.5977 | 0.5962 | 0.5952 | 0.42 | -0.41 | -0.41 to +0.42 | 0.15 | -0.15 | -0.15 to +0.15 |
| IEA 15 MW | ALM | ring | 0.5648 | 0.5635 | 0.5626 | 0.40 | -0.43 | -0.43 to +0.40 | 0.16 | -0.17 | -0.17 to +0.16 |
| IEA 15 MW | ALM | point | 0.6236 | 0.6220 | 0.6208 | 0.46 | -0.42 | -0.42 to +0.46 | 0.18 | -0.17 | -0.17 to +0.18 |
| IEA 15 MW | ASM | any | 0.6080 | 0.6065 | 0.6053 | 0.44 | -0.40 | -0.40 to +0.44 | 0.17 | -0.16 | -0.16 to +0.17 |
| IEA 22 MW | ALM | ring | 0.4974 | 0.4969 | 0.4966 | 0.17 | -0.15 | -0.15 to +0.17 | 0.08 | -0.07 | -0.07 to +0.08 |
| IEA 22 MW | ALM | point | 0.5342 | 0.5336 | 0.5332 | 0.19 | -0.12 | -0.12 to +0.19 | 0.09 | -0.06 | -0.06 to +0.09 |
| IEA 22 MW | ASM | any | 0.5247 | 0.5241 | 0.5237 | 0.19 | -0.16 | -0.16 to +0.19 | 0.09 | -0.07 | -0.07 to +0.09 |

*Provenance: App. C.1.*
<!-- END table:multigeom_window|Table 3.14 -->

*Lectura.* En las nueve ejecuciones las tres medias de ventana de $C_P$ difieren como máximo en <!-- BEGIN value:multigeom/window_summary/cp_range_pct_max|.2f -->0.46<!-- END value:multigeom/window_summary/cp_range_pct_max|.2f --> %, y el intervalo abarcado por las medias y la asíntota de Aitken queda entre <!-- BEGIN value:multigeom/window_summary/cp_interval_pct_min|+.2f -->-0.43<!-- END value:multigeom/window_summary/cp_interval_pct_min|+.2f --> y <!-- BEGIN value:multigeom/window_summary/cp_interval_pct_max|+.2f -->+0.46<!-- END value:multigeom/window_summary/cp_interval_pct_max|+.2f --> % de la media de las dos últimas revoluciones (ventana 3). El menor exceso sobre el extremo superior del intervalo de OLAF en la Tabla 3.12 es <!-- BEGIN value:multigeom/iea15/cases/alm_ring/cp_vs_olaf_top_pct|+.1f -->+5.9<!-- END value:multigeom/iea15/cases/alm_ring/cp_vs_olaf_top_pct|+.1f --> % ($C_P$, 15 MW, ALM, muestreo en anillo).

**Exceso frente a la dispersión de las referencias.**

<!-- BEGIN table:multigeom_excess|Table 3.15 -->
**Table 3.15. CFD excess over the references of the nine distinct runs: 'over top of references' = 100 (case - highest reference)/highest reference over all codes and provenances at the CFD operating point (the spread table of App. C.9); 'excess / spread' = (case - highest reference)/(highest - lowest reference), the excess in units of the code-to-code spread (above 1: the case lies beyond the references by more than the references differ among themselves); C_P/C_T = P/(T V), free of the R and rho normalisation of the coefficients**

| turbine | model | sampling | C_P over top of references [%] | C_P excess / spread | C_T over top of references [%] | C_T excess / spread | C_P/C_T | C_P/C_T over top of references [%] |
|---|---|---|---|---|---|---|---|---|
| IEA 3.4 MW | ALM | ring | +7.5 | 0.84 | +0.4 | 0.07 | 0.6518 | +7.1 |
| IEA 3.4 MW | ALM | point | +20.2 | 2.25 | +3.9 | 0.74 | 0.7036 | +15.7 |
| IEA 3.4 MW | ASM | any | +15.4 | 1.72 | +2.2 | 0.42 | 0.6865 | +12.9 |
| IEA 15 MW | ALM | ring | +5.9 | 0.45 | -8.8 | -0.61 | 0.6847 | +6.8 |
| IEA 15 MW | ALM | point | +16.9 | 1.29 | -5.5 | -0.38 | 0.7293 | +13.8 |
| IEA 15 MW | ASM | any | +14.0 | 1.07 | -6.5 | -0.45 | 0.7186 | +12.1 |
| IEA 22 MW | ALM | ring | +7.0 | 2.78 | -0.8 | -0.24 | 0.7548 | +6.9 |
| IEA 22 MW | ALM | point | +15.0 | 5.89 | +2.2 | 0.69 | 0.7869 | +11.4 |
| IEA 22 MW | ASM | any | +12.9 | 5.08 | +1.3 | 0.42 | 0.7795 | +10.4 |

*Provenance: App. C.1.*
<!-- END table:multigeom_excess|Table 3.15 -->

*Lectura.* El exceso de $C_P$ del ALM con muestreo en anillo es menor que la dispersión de las referencias en los rotores de 3.4 y 15 MW (razones <!-- BEGIN value:multigeom/iea34/cases/alm_ring/excess/cp_excess_over_spread|.2f -->0.84<!-- END value:multigeom/iea34/cases/alm_ring/excess/cp_excess_over_spread|.2f --> y <!-- BEGIN value:multigeom/iea15/cases/alm_ring/excess/cp_excess_over_spread|.2f -->0.45<!-- END value:multigeom/iea15/cases/alm_ring/excess/cp_excess_over_spread|.2f -->) y mayor en el de 22 MW (<!-- BEGIN value:multigeom/iea22/cases/alm_ring/excess/cp_excess_over_spread|.2f -->2.78<!-- END value:multigeom/iea22/cases/alm_ring/excess/cp_excess_over_spread|.2f -->); con muestreo puntual es mayor que la dispersión en los tres (las dispersiones están en la Tabla C.27). La razón $C_P/C_T$ ($= P/(T V)$, libre de la normalización por $R$ y $\rho$) del ALM con muestreo en anillo queda <!-- BEGIN value:multigeom/iea34/cases/alm_ring/excess/cp_over_ct_over_top_pct|+.1f -->+7.1<!-- END value:multigeom/iea34/cases/alm_ring/excess/cp_over_ct_over_top_pct|+.1f -->, <!-- BEGIN value:multigeom/iea15/cases/alm_ring/excess/cp_over_ct_over_top_pct|+.1f -->+6.8<!-- END value:multigeom/iea15/cases/alm_ring/excess/cp_over_ct_over_top_pct|+.1f --> y <!-- BEGIN value:multigeom/iea22/cases/alm_ring/excess/cp_over_ct_over_top_pct|+.1f -->+6.9<!-- END value:multigeom/iea22/cases/alm_ring/excess/cp_over_ct_over_top_pct|+.1f --> % por encima del extremo superior de las referencias en los tres rotores (el cierre de las referencias está en la Tabla C.28).

**Escalado entre los tres rotores.**

<!-- BEGIN table:multigeom_scaling|Table 3.16 -->
**Table 3.16. Scaling of the excess over the three rotors (descriptive, n = 3: three rotors do not support a fitted trend): tip-speed ratio, geometric solidity N integral(c dr)/(pi R^2), chord in cells (h = dt Omega R/0.95 of the ALM ring case) and epsilon/c at r/R 0.75 and 0.9 with epsilon = max(2 m_f h, c/4), next to the C_P of the ALM with ring sampling, the ALM with point sampling and the ASM over the top of the OLAF interval (rotor-level results of §3.7)**

| turbine | TSR | solidity | h [m] | chord at r/R 0.75 [cells] | chord at r/R 0.9 [cells] | epsilon/c at r/R 0.75 | epsilon/c at r/R 0.9 | ALM ring: C_P over OLAF top [%] | ALM point: C_P over OLAF top [%] | ASM: C_P over OLAF top [%] |
|---|---|---|---|---|---|---|---|---|---|---|
| IEA 3.4 MW | 8.01 | 0.0405 | 1.009 | 1.98 | 1.65 | 1.01 | 1.21 | +7.5 | +20.2 | +15.4 |
| IEA 15 MW | 8.91 | 0.0312 | 1.870 | 1.62 | 1.22 | 1.23 | 1.64 | +5.9 | +16.9 | +14.0 |
| IEA 22 MW | 9.15 | 0.0305 | 2.253 | 1.29 | 0.92 | 1.55 | 2.16 | +7.0 | +15.0 | +12.9 |

*Provenance: App. C.1.*
<!-- END table:multigeom_scaling|Table 3.16 -->

*Lectura.* Del rotor de 3.4 al de 22 MW la relación de velocidad de punta y $\epsilon/c$ aumentan y la solidez y la cuerda en celdas disminuyen, mientras que el exceso de $C_P$ del ALM con muestreo en anillo es <!-- BEGIN value:multigeom/iea34/cases/alm_ring/cp_vs_olaf_top_pct|+.1f -->+7.5<!-- END value:multigeom/iea34/cases/alm_ring/cp_vs_olaf_top_pct|+.1f -->, <!-- BEGIN value:multigeom/iea15/cases/alm_ring/cp_vs_olaf_top_pct|+.1f -->+5.9<!-- END value:multigeom/iea15/cases/alm_ring/cp_vs_olaf_top_pct|+.1f --> y <!-- BEGIN value:multigeom/iea22/cases/alm_ring/cp_vs_olaf_top_pct|+.1f -->+7.0<!-- END value:multigeom/iea22/cases/alm_ring/cp_vs_olaf_top_pct|+.1f --> % por encima del extremo superior de OLAF. Tres rotores ($n = 3$) no permiten separar estos parámetros entre sí ni del exceso, de modo que la tabla es descriptiva.

**Ejecución anterior del IEA-22 en la configuración IEA (solo ilustrativa).** Una ejecución, una malla, sin estudio de paso de tiempo: el ALM con punta D&S y raíz de Glauert en la configuración IEA (muestreo en anillo, sin corrección de punta cercana), <!-- BEGIN value:iea22/alm/drift_rev|d -->23<!-- END value:iea22/alm/drift_rev|d --> revoluciones completas, frente a OpenFAST BEM y OLAF con el mismo montaje sin inclinación y con torre (Tabla C.21, Fig. C.7, App. C.8). Su $C_P$ queda <!-- BEGIN value:iea22/alm_vs/olaf/cp_pct|+.1f -->+8.9<!-- END value:iea22/alm_vs/olaf/cp_pct|+.1f --> % por encima de OLAF y <!-- BEGIN value:iea22/alm_vs/bem/cp_pct|+.1f -->+9.8<!-- END value:iea22/alm_vs/bem/cp_pct|+.1f --> % por encima de BEM y su $C_T$ <!-- BEGIN value:iea22/alm_vs/olaf/ct_pct|+.1f -->+0.7<!-- END value:iea22/alm_vs/olaf/ct_pct|+.1f --> % y <!-- BEGIN value:iea22/alm_vs/bem/ct_pct|+.1f -->+2.5<!-- END value:iea22/alm_vs/bem/ct_pct|+.1f --> %: la misma firma que el IEA-15 (empuje y carga normal próximos, potencia alta). Tiene un $C_P$ de <!-- BEGIN value:iea22/alm/cp|.4f -->0.4968<!-- END value:iea22/alm/cp|.4f --> frente a <!-- BEGIN value:multigeom/iea22/cases/alm_ring/cp|.4f -->0.4966<!-- END value:multigeom/iea22/cases/alm_ring/cp|.4f --> para el ALM en anillo de aquí, pero se generó antes de la corrección del sentido de giro del rotor en el generador (App. C.9), de modo que no es una comparación aislada.

## 3.8 Dónde pueden surgir las diferencias

Ordenadas por la solidez de la evidencia de esta sección; los puntos 3 y 5 son hipótesis.

1. **La propia referencia es incierta al nivel del 5 % en $C_P$.** Los valores de OLAF difieren según su procedencia (§3.2.4; el cierre de los tres rotores es la Tabla C.28), el intervalo de OLAF solo tiene <!-- BEGIN value:multigeom/iea15/spread/cp/olaf_width_pct|.1f -->4.9<!-- END value:multigeom/iea15/spread/cp/olaf_width_pct|.1f --> % de ancho en el rotor de 15 MW, y la dispersión entre códigos en el punto de operación de la CFD es <!-- BEGIN value:reference_interval/cp/spread/lo|.4f -->0.4618<!-- END value:reference_interval/cp/spread/lo|.4f -->–<!-- BEGIN value:reference_interval/cp/spread/hi|.4f -->0.5312<!-- END value:reference_interval/cp/spread/hi|.4f -->. Frente a una banda tan ancha, un $C_P$ dentro de ella sería una confirmación débil y un $C_P$ por encima de su extremo superior no es por sí solo un defecto. No se ha resuelto la causa de la discrepancia de normalización de OpenFAST.
2. **Diferencias de configuración entre las referencias y la CFD.** La inclinación de 6° de las referencias explica aproximadamente 1.6 % en $C_P$ en primer orden (cos³), reduciendo la brecha del ALM D&S respecto del valor reportado de OLAF de <!-- BEGIN value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f -->+6.1<!-- END value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f --> % a <!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f -->+4.4<!-- END value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f --> %. El modelo de torre, `UA_Mod` 3 y la sombra de torre no están cuantificados. En la ejecución anterior del IEA-22 (§3.7), donde la inclinación está desactivada en ambos, el exceso es <!-- BEGIN value:iea22/alm_vs/olaf/cp_pct|+.1f -->+8.9<!-- END value:iea22/alm_vs/olaf/cp_pct|+.1f --> %, mayor que la brecha ajustada por inclinación del IEA-15: los dos rotores no dan el mismo exceso y no se identifica la razón.
3. **Hipótesis: el exceso es tangencial y exterior, y surge del muestreo de velocidad o de la inducción en la línea suavizada.** El ángulo de ataque y $c_n$ concuerdan con OLAF con una diferencia de unas décimas de grado y unos pocos por ciento, y sin embargo $c_t$ es <!-- BEGIN value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f -->1.144<!-- END value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f --> veces el de OLAF en 0.7–0.9 y <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f -->1.273<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f --> veces en 0.9–1.0. Un pequeño exceso en la inclinación de la fuerza (ángulo de flujo) con el mismo ángulo de ataque y $c_n$ traslada carga a la dirección tangencial. Las polares son los mismos archivos en todos los códigos, de modo que un efecto de muestreo de velocidad o de inducción es el sospechoso natural; la ablación a nivel de rotor de §3.7 respalda la dirección (el muestreo puntual da más $C_P$ que el muestreo en anillo en los tres rotores), pero no existen datos a lo largo de la envergadura para esas ejecuciones, de modo que el mecanismo no está probado. El gran ε/c en la punta sigue siendo un candidato.
4. **El tratamiento de punta explica la banda más exterior.** La pérdida de punta de Glauert reduce $c_n$ en 0.9–1.0 a <!-- BEGIN value:spanwise_bands/m3/0.9-1/olaf/cn_ratio|.2f -->0.75<!-- END value:spanwise_bands/m3/0.9-1/olaf/cn_ratio|.2f --> del de OLAF (una sobrecorrección); D&S lo restituye a <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/cn_ratio|.2f -->1.06<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/cn_ratio|.2f --> y deja el $c_t$ de la punta en <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.2f -->1.27<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.2f --> del de OLAF. La corrección de punta cercana $F_{Cl}$ [Trigaux2024], diseñada para reducir justamente esta sobrecarga de punta, cambia el $C_P$ del rotor del par en anillo del IEA-15 solo en <!-- BEGIN value:multigeom/iea15/cases/alm_ring/cp_vs_t19_pct|+.2f -->-0.20<!-- END value:multigeom/iea15/cases/alm_ring/cp_vs_t19_pct|+.2f --> % (ALM) y <!-- BEGIN value:multigeom/iea15/cases/asm_ring/cp_vs_t19_pct|+.2f -->-0.21<!-- END value:multigeom/iea15/cases/asm_ring/cp_vs_t19_pct|+.2f --> % (ASM) (§3.7); no existe salida por elemento para esas ejecuciones, de modo que su efecto en la banda de punta no se mide. OLAF no tiene corrección de punta cercana, de modo que una verificación de implementación pura la mantendría desactivada.
5. **Hipótesis: el exceso del ASM es un efecto de resolución de cuerda finita del núcleo de superficie.** Con la cuerda de solo <!-- BEGIN value:configuration/iea/chord_over_h_max|.1f -->3.1<!-- END value:configuration/iea/chord_over_h_max|.1f --> celdas como máximo y <!-- BEGIN value:configuration/iea/chord_over_h_at/r088|.1f -->1.3<!-- END value:configuration/iea/chord_over_h_at/r088|.1f --> celdas en r/R 0.88, las cinco franjas a lo largo de la cuerda son subcelda; en Phase VI el par concuerda con una diferencia inferior a 0.46 puntos porcentuales (§2.4.3). No se hizo una ejecución ASM en una malla más fina, de modo que esta lectura no está probada; las ejecuciones emparejadas de §3.7 punto 4 reducen lo que tiene que explicar a los <!-- BEGIN value:multigeom/iea15/contrasts/asm_over_alm_point/cp_pct|+.1f -->-2.5<!-- END value:multigeom/iea15/contrasts/asm_over_alm_point/cp_pct|+.1f --> % y <!-- BEGIN value:multigeom/iea22/contrasts/asm_over_alm_point/cp_pct|+.1f -->-1.8<!-- END value:multigeom/iea22/contrasts/asm_over_alm_point/cp_pct|+.1f --> % que quedan entre el ASM y el ALM con muestreo puntual.
6. **Entradas compartidas.** OpenFAST BEM, OLAF, CCBlade y la CFD usan todos las mismas polares. La concordancia verifica, por tanto, la cadena de implementación (geometría, proyección de la fuerza, inducción), no la física de las polares; la polar de raíz de sustentación nula y el número de Reynolds nominal de las tablas están abiertos y son compartidos.
7. **Efectos pequeños medidos.** Aumento rotacional <!-- BEGIN value:pairs/ra_over_m3/cp_pct|+.2f -->+0.74<!-- END value:pairs/ra_over_m3/cp_pct|+.2f --> % en $C_P$; góndola <!-- BEGIN value:pairs/nac_on_over_nac_off/cp_pct|+.2f -->+0.27<!-- END value:pairs/nac_on_over_nac_off/cp_pct|+.2f --> %; paso de tiempo <!-- BEGIN value:timestep/asymptote_pct|+.2f -->-0.19<!-- END value:timestep/asymptote_pct|+.2f --> % en la asíntota. Todos son un orden de magnitud inferiores a la diferencia de nivel de 6 %.

## 3.9 Declaración de validez

Alcance: el punto de operación nominal, estacionario, uniforme, alineado y de flujo adherido de cada rotor (IEA 15 MW: V = 10.659 m/s, 7.518 rpm, pitch 0), 20 revoluciones. La Tabla 3.17 lista, por conjunto de ejecuciones (Tabla 3.2), lo que la evidencia respalda, lo que contradice y lo que no se probó; los números están en las secciones indicadas.

**Tabla 3.17. Validez de la comparación con referencias numéricas, por conjunto de ejecuciones**

| conjunto de ejecuciones | respaldado | no respaldado | no probado |
|---|---|---|---|
| configuración IEA, IEA 15 MW (§3.4–§3.6) | Empuje dentro del rango abarcado por las referencias. Ángulo de ataque y carga normal concuerdan con OLAF convergido y con CCBlade en r/R 0.3–0.9 (medias, RMS por estación y máximos: Tabla C.16). Un paso de tiempo que no condiciona el resultado al nivel del cribado. Una deriva pequeña en la revolución 20. | Potencia dentro del rango de referencia. El criterio de 3 % de ASM sobre ALM. Carga tangencial de la banda de punta igual a OLAF. | Velocidades fuera del punto nominal, cizalladura, turbulencia, guiñada e inclinación, operación en pérdida, rizado de torque inducido por la torre frente a una referencia, cualquier malla más fina que M3, el paso de tiempo en el brazo D&S o en otra malla (§3.3.2). |
| muestreo en anillo con la corrección de punta cercana, 3.4, 15 y 22 MW (§3.7) | Empuje dentro del intervalo de OLAF, o a pocos puntos porcentuales de él. El mismo signo y un tamaño similar del exceso de potencia, del orden de los ajustes de muestreo y del desfase del ASM en los tres rotores. | Potencia dentro de los intervalos de referencia. El criterio de 3 % de ASM sobre ALM en cualquier rotor. | Malla y paso de tiempo de estos casos; cargas a nivel de elemento (sin salida por elemento); una ejecución ASM en una malla más fina; cualquier punto de operación distinto del nominal. |
| definición de producción (muestreo puntual), 3.4, 15 y 22 MW (§3.7) | Empuje dentro del intervalo de OLAF, o a pocos puntos porcentuales de él. | Potencia dentro de ±10 % de las referencias numéricas (el criterio de Phase VI). El criterio de 3 % de ASM sobre ALM en el rotor de 3.4 MW. | Como en la fila anterior; cuál de los muestreos, anillo o punto, deberían usar los rotores IEA (§3.10 punto 5). |
| IEA 22 MW, configuración IEA (ejecución anterior) | La firma del IEA-15 (empuje y carga normal próximos, potencia alta), solo como ilustración. | — | Malla y paso de tiempo, el ASM, variantes de punta, el sistema de referencia del $c_t$ de OLAF. |

**Lectura.** Evaluado frente a OLAF, CCBlade y WISDEM, el ALM de turbinesFoam concuerda en el empuje y en la carga normal de la pala en el punto nominal y sobrepredice la potencia en los tres rotores, con una sobrepredicción tangencial exterior localizada en el rotor IEA de 15 MW y una incertidumbre de la referencia sin resolver (§3.8 punto 1). Solo con las referencias numéricas, no es un solver de potencia mejor que eso; la definición de producción se ha reproducido en distintas geometrías, no validado en potencia en los rotores IEA.

## 3.10 Puntos abiertos y brechas de publicación

1. Escribir salida por elemento en los casos de los tres rotores (escribieron solo salida a nivel de rotor) para poder comparar con OLAF en los tres rotores la banda de punta, la carga tangencial exterior y el efecto de la corrección de punta cercana; el efecto de la corrección de punta cercana a nivel de rotor en el IEA-15 está medido (§3.7 punto 5).
2. Resolver la normalización de OpenFAST (`RtFldCp`/`RtFldCt` frente a cargas del eje) y volver a ejecutar OLAF sin inclinación ni torre, con una sensibilidad a la discretización, para dar una referencia en igualdad de condiciones; esto convertiría §3.8 punto 2 de una estimación en una medición. Ejecutar un caso BEM de OpenFAST en el punto nominal en lugar de la ejecución a 10.59 m/s.
3. Una malla más fina con su propia comprobación de medio paso de tiempo, el par de pasos de tiempo en el brazo D&S y un estudio de malla y de paso de tiempo del IEA-22; familias de mallas que difieran en un solo parámetro.
4. Probar la hipótesis 3 de §3.8 a nivel de elemento (anillo frente a punto se mide a nivel de rotor, §3.7; un ε menor no) y el límite de resolución del ASM (hipótesis 5, una ejecución ASM en una malla más fina para el desfase que queda entre el ASM y el ALM con muestreo puntual, de <!-- BEGIN value:multigeom/iea22/contrasts/asm_over_alm_point/cp_pct|+.1f -->-1.8<!-- END value:multigeom/iea22/contrasts/asm_over_alm_point/cp_pct|+.1f --> a <!-- BEGIN value:multigeom/iea34/contrasts/asm_over_alm_point/cp_pct|+.1f -->-4.0<!-- END value:multigeom/iea34/contrasts/asm_over_alm_point/cp_pct|+.1f --> %).
5. Conciliar la definición de muestreo de las ejecuciones IEA (anillo) con la definición de producción (punto): ambas se ejecutaron en tres rotores (§3.7) y difieren de <!-- BEGIN value:multigeom/iea22/contrasts/alm_point_over_ring/cp_pct|+.0f -->+7<!-- END value:multigeom/iea22/contrasts/alm_point_over_ring/cp_pct|+.0f --> a <!-- BEGIN value:multigeom/iea34/contrasts/alm_point_over_ring/cp_pct|+.0f -->+12<!-- END value:multigeom/iea34/contrasts/alm_point_over_ring/cp_pct|+.0f --> % en potencia; cuál deberían usar los rotores IEA, y por qué el anillo concuerda mejor con las referencias numéricas, está abierto.
6. Ángulo de publicación: ALM y ASM independientes en tres rotores IEA con una normalización documentada de las referencias de OpenFAST, un límite de resolución explícito del ASM (cuerda en celdas) y el exceso tangencial exterior; nada de esto está en la literatura citada aquí.

Las claves de referencia entre corchetes están definidas en [references.md](references.md).

## 3.11 Resumen

- **Alcance.** Comparación de código a código en los rotores IEA de 3.4, 15 y 22 MW en flujo nominal y adherido; no existen mediciones, de modo que esto es consistencia con otros códigos, no validación física. El análisis detallado es el del rotor IEA de 15 MW en la configuración IEA (§3.4–§3.6) y nueve ejecuciones distintas en tres rotores (§3.7).
- **El empuje y la carga normal se reproducen**: el coeficiente de empuje está dentro del intervalo de OLAF, o a pocos puntos porcentuales de él, en los tres rotores, y en el rotor IEA de 15 MW $c_n$ y el ángulo de ataque concuerdan con OLAF en r/R 0.3–0.9 (Tablas 3.8, 3.10, 3.12).
- **La potencia está por encima de las referencias**: el ALM queda de <!-- BEGIN value:multigeom/headline/alm_ring/cp_top_min_pct|+.1f -->+5.9<!-- END value:multigeom/headline/alm_ring/cp_top_min_pct|+.1f --> a <!-- BEGIN value:multigeom/headline/alm_ring/cp_top_max_pct|+.1f -->+7.5<!-- END value:multigeom/headline/alm_ring/cp_top_max_pct|+.1f --> % por encima del extremo superior del intervalo de OLAF con muestreo en anillo y de <!-- BEGIN value:multigeom/headline/alm_point/cp_top_min_pct|+.1f -->+15.0<!-- END value:multigeom/headline/alm_point/cp_top_min_pct|+.1f --> a <!-- BEGIN value:multigeom/headline/alm_point/cp_top_max_pct|+.1f -->+20.2<!-- END value:multigeom/headline/alm_point/cp_top_max_pct|+.1f --> % con la definición de producción (muestreo puntual) (Tabla 3.12).
- **El ASM frente al ALM**: <!-- BEGIN value:multigeom/headline/asm_over_alm_ring/cp_min_pct|+.1f -->+5.5<!-- END value:multigeom/headline/asm_over_alm_ring/cp_min_pct|+.1f --> a <!-- BEGIN value:multigeom/headline/asm_over_alm_ring/cp_max_pct|+.1f -->+7.6<!-- END value:multigeom/headline/asm_over_alm_ring/cp_max_pct|+.1f --> % por encima del ALM en anillo y de <!-- BEGIN value:multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f -->-4.0<!-- END value:multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f --> a <!-- BEGIN value:multigeom/headline/asm_over_alm_point/cp_max_pct|+.1f -->-1.8<!-- END value:multigeom/headline/asm_over_alm_point/cp_max_pct|+.1f --> % respecto del ALM puntual, frente a un criterio de 3 % (Tabla 3.13).
- **La corrección de punta cercana** cambia el $C_P$ del IEA-15 en aproximadamente 0.2 % (§3.7).
- **Límites.** La verificación numérica es un cribado (serie de mallas en la revolución 4, un par de pasos de tiempo, deriva de <!-- BEGIN value:long_runs/t19_alm/drift_pct_per_rev|+.3f -->-0.071<!-- END value:long_runs/t19_alm/drift_pct_per_rev|+.3f --> %/rev en la revolución 20); la referencia de OLAF lleva aproximadamente 5 % de incertidumbre en $C_P$ (§3.2.4). El rango de validez de todo el informe es la Tabla 4.1.
