# 2. Phase VI: el modelo frente al experimento NREL UAE (secuencias S y H)

**Pregunta y respuesta.** *Pregunta:* ¿reproduce turbinesFoam (modelo de línea actuadora ALM y modelo de superficie actuadora ASM,
definición de producción de la Sección 1) las cargas medidas del rotor Phase VI del NREL Unsteady Aerodynamics Experiment (UAE)
[Hand2001], y dónde deja de hacerlo? *Respuesta:* dentro del criterio de ingeniería de ±10 % reproduce la potencia y el empuje en
flujo adherido (5–7 m/s), solo en parte en el rango transicional (8–10 m/s) y no en pérdida (13–25 m/s); los números están en
las Tablas 2.11 y 2.24 y en §2.9.3. El ASM es igual al ALM en este rotor por construcción. Cuatro salvedades acompañan a cada número:

- la definición de producción se eligió tras comparar variantes con estos mismos datos, de modo que el resultado es consistencia y no una
  predicción a ciegas (§2.1);
- la incertidumbre experimental se estima aquí solo a partir de la repetibilidad de los registros, la ventana de promediado y una cota de bloqueo (§2.2.3);
- la ejecución usa una sola malla y un solo paso de tiempo, y el ancho de proyección ε es la principal incertidumbre numérica (§2.3.2, §2.7.1);
- la comparación de la presión a lo largo de la cuerda es una comprobación de consistencia del estado del elemento, no una validación de la presión en la superficie (§2.8.1).

Procedencia de cada tabla y figura, datos usados y datos perdidos: App. B.

## 2.1 Pregunta y criterio de aceptación

La referencia es la campaña de túnel de viento de Phase VI [Hand2001], el banco de pruebas estándar para las cargas de pala de un
rotor bipala de regulación por pérdida. La comparación abarca la potencia medida en el eje, el torque en el eje, el empuje
aerodinámico, el momento flector de raíz en flapeo y, en cinco estaciones a lo largo de la envergadura, los coeficientes de fuerza
normal y tangencial integrados a partir de la presión, $c_n$, $c_t$, y el coeficiente de presión a lo largo de la cuerda. $c_n$ y
$c_t$ son los coeficientes de fuerza normal y tangencial a la línea de cuerda local, adimensionalizados con la presión dinámica
local de cada registro; $C_P$ y $C_T$ designan los coeficientes de potencia y de empuje del rotor.

**Criterio de aceptación.** Una carga *concuerda dentro del criterio* cuando su error relativo $(\text{simulation}-\text{experiment})/
\text{experiment}$ es, como máximo, del 10 % en valor absoluto; *parcialmente dentro* y *fuera* se usan para conjuntos de comparaciones. Es un
criterio de ingeniería, no una prueba estadística ni una incertidumbre experimental. Se fijó antes de las ejecuciones de las
definiciones de modelo comparadas en §2.7.2 y se aplica de manera uniforme a cada magnitud y velocidad; su justificación y las bandas más amplias del
protocolo del que procede están en App. B.1.

**La configuración se seleccionó con estos datos.** La definición de producción que aquí se compara es el punto final de una iteración
frente a las mismas mediciones: la referencia de pitch, la polar (una polar solo de resistencia de presión se sustituyó por una polar de resistencia total), la
corrección de punta de Dag–Sørensen (D&S) y la corrección de punta cercana $F_{C_l}$ se introdujeron cada una después de ver su efecto en las secuencias S y H
(§2.7.2, App. B.7). Los coeficientes de $F_{C_l}$ proceden de la tabla de la literatura [Trigaux2024] y no se ajustaron,
pero su adopción se motivó por la sobrecarga de $c_n$ en la punta observada en este conjunto de datos. Lo que sigue es, por tanto, **consistencia con las
mediciones tras una elección a posteriori de la configuración, no una predicción a ciegas**. Las secuencias S y H no son pruebas independientes (mismo
rotor, mismo túnel, una pala con y sin sondas). Los datos que no se usaron para ninguna selección y servirían de conjunto reservado (hold-out) son
las secuencias de pitch (I, T, U, J), las secuencias de guiñada y las turbinas IEA (Sección 3).

**Cuántas comparaciones independientes.** Las comparaciones de carga independientes son la potencia y el empuje en cada velocidad de viento y secuencia: a
5–7 m/s, 3 velocidades × 2 secuencias × 2 magnitudes = <!-- BEGIN value:counts/independent_attached|d -->12<!-- END value:counts/independent_attached|d -->. El torque se deriva de la potencia con la velocidad de rotor medida ($Q=P/\Omega$), de modo que su error difiere del error de potencia en <!-- BEGIN value:loads/max_abs_dq_minus_dp_pp|.1f -->0.0<!-- END value:loads/max_abs_dq_minus_dp_pp|.1f --> pp como máximo y no se cuenta; el ALM y el ASM son dos ejecuciones de una misma formulación (§2.4.4) y tampoco son independientes.

## 2.2 El experimento

### 2.2.1 Rotor y secuencias

El rotor Phase VI del NREL/NASA-Ames es un rotor bipala, a barlovento, de regulación por pérdida, de 10.058 m de diámetro (punta
estándar, $R=5.029$ m), con una pala S809 ahusada y con torsión, altura de buje 12.192 m, nominalmente 72 rpm (71.63 rpm síncrono),
conicidad e inclinación de 0°, pitch de punta de 3°, ensayado en la sección de ensayo de 24.4 m × 36.6 m del NASA-Ames [Hand2001].
La raíz de la pala se une a 0.508 m del centro de rotación y la extensión cilíndrica de la raíz termina a 0.883 m. El experimento se
ejecutó como secuencias de registros de 30 s con guiñada, pitch y velocidad fijos; las estadísticas de la media temporal de cada
registro son el conjunto de datos NWTC/WDH [UAE6data], del que aquí se usa una fila con guiñada de 0° por velocidad del viento.
Ambas secuencias usadas son a 72 rpm, guiñada 0° y pitch de punta 3°, con 21 velocidades del viento cada una:

| secuencia | configuración | uso aquí |
|---|---|---|
| **S** | sondas de cinco orificios retiradas, orificios tapados y sellados lisos | pala más limpia para la comparación de fuerzas; secuencia primaria, curva de pérdida completa |
| **H** | pala con las sondas de cinco orificios colocadas | añade los canales de ángulo de flujo de la sonda y de flapeo en la raíz (diagnósticos) |

*Tabla 2.1. Secuencias S y H.*

| magnitud | canal / dispositivo | estaciones | uso aquí |
|---|---|---|---|
| potencia en el eje | ROTPOW | rotor | potencia |
| torque en el eje | LSSTQCOR (torque corregido del eje de baja velocidad) | rotor | torque (= potencia/Ω) |
| empuje aerodinámico | EAEROTH | rotor | empuje |
| momento flector de raíz en flapeo | EAERORFB (pala 1, parte aerodinámica) | raíz de la pala | diagnóstico |
| presión superficial | 22 tomas por estación, integradas a $c_n$, $c_t$, $c_m$ | r/R = 0.30, 0.47, 0.63, 0.80, 0.95 | coeficientes a lo largo de la envergadura, $C_p$ en la cuerda |
| ángulo de flujo local | sondas de cinco orificios (secuencia H) | r/R = 0.34, 0.51, 0.67, 0.84, 0.91 | diagnóstico |

*Tabla 2.2. Magnitudes medidas. $c_m$ no se compara porque la salida por elemento del solver no incluye coeficiente de momento.*

### 2.2.2 Puntos de operación

Los puntos simulados son S a 5, 6, 7, 8, 9, 10, 13, 15, 20 y 25 m/s y H a 5–10 m/s, con la velocidad de rotor medida y la densidad
del aire de cada registro (App. B.3 lista velocidad, relación de velocidad de punta TSR, densidad y cargas medidas). Las dos secuencias difieren en el
experimento mismo hasta <!-- BEGIN value:uncertainty/sequence_difference/power_max_abs_pct|.1f -->5.0<!-- END value:uncertainty/sequence_difference/power_max_abs_pct|.1f --> % en potencia a la misma velocidad de viento (Tabla 2.4); es un indicador de la reproducibilidad del ensayo, no una incertidumbre
experimental, pero equivale a la mitad de la banda de aceptación.

### 2.2.3 Incertidumbre de la medición y qué limita la comparación

El informe del ensayo no da una incertidumbre combinada de las magnitudes comparadas en las partes consultadas; la Tabla 2.3 lista lo que sí indica
y lo que limita la comparación, con las magnitudes estimadas aquí a partir de los registros brutos de 30 s del archivo.

<!-- BEGIN table:table_experiment_limits -->
| item | known from the test report and the archive | magnitude estimated here | direction of the effect |
|---|---|---|---|
| instruments and conditions | pitch controlled within +-0.1 deg; sonic anemometers (used at first to set the tunnel speed) +-1 % or +-0.05 m/s; no uncertainty stated for power, torque, thrust or the integrated pressure coefficients | a 1 % error in wind speed is up to about 3 % in power if power scales as U^3 (an order of magnitude, not a computed uncertainty) | either sign |
| record repeatability | each point is the mean of one 30-s record (about 36 revolutions at 72 rpm); the raw archive holds 1-4 0-deg-yaw records per case; the tolerance levels with which the procedure compared the bracketing 0-deg records are not stated in the parts consulted | power at most 1.6 % (median 0.9 %), thrust at most 1.2 % (median 0.4 %) at 5-7 m/s (k = 1); the S - H difference of the measured power has an rms of 1.3 % at 5-7 m/s and at most 5.0 % at 5-10 m/s (a second, non-independent proxy) | either sign (random) |
| tunnel blockage | estimated below 2 % in velocity for all conditions and below 1 % for most (Glauert-type method for unyawed operation); the geometric area ratio of rotor and test section is 8.9 %, which is not the aerodynamic blockage | BEM-estimated blockage sensitivity: up to 7.7 % in power and 4.6 % in thrust for +1 % to +2 % inflow, at 5-7 m/s | measured loads are higher than a free-stream computation gives: the simulation is expected to read low (one-sided); not simulated |
| unsteadiness in stall | the flow is separated and unsteady in the transitional and stalled regimes (dynamic stall is what the experiment was designed to study); the retained load tables carry no standard deviation | not quantified; the simulation is a URANS time mean with a quasi-steady polar and no dynamic-stall model | unknown |
| tower and nacelle | the experiment has both, with the rotor upwind of them | not quantified; the simulation has neither | unknown |
<!-- END table:table_experiment_limits -->

*Tabla 2.3. Qué limita la comparación del lado experimental: hechos del informe del ensayo [Hand2001] y del archivo, la
magnitud estimada aquí y el sentido del efecto. Procedencia: App. B.1, B.8.*

**Términos cuantificados.** Para cada caso de la matriz, la repetibilidad de la potencia y del empuje medidos es la desviación
estándar entre archivos de los registros de guiñada 0° del archivo bruto (el error estándar dentro del archivo donde solo existe un registro); el término de bloqueo es
el cambio relativo de la potencia y del empuje del BEM de AeroDyn para +1 % y +2 % de flujo incidente a velocidad de rotor fija, unilateral porque el bloqueo
aumenta la carga medida; el término de ventana es el mayor cambio de la media simulada cuando la ventana de promediado comienza dos o cuatro
revoluciones más tarde (§2.3.3). El término combinado es su raíz de la suma de cuadrados (k = 1) y se compara con el error del ALM en §2.4.3. El
sentido del efecto del bloqueo coincide con la subpredicción media a 5–7 m/s (§2.4.2); no se le atribuye, porque el
túnel no se simuló.

<!-- BEGIN table:table_uncertainty_proxy -->
| U [m/s] | S - H, ROTPOW [%] | S - H, EAEROTH [%] | S repeatability P [%] | H repeatability P [%] | S repeatability T [%] | H repeatability T [%] |
|---|---|---|---|---|---|---|
| 5 | -1.3 | +3.1 | 0.63 | 1.20 | 0.04 | 1.20 |
| 6 | -1.2 | +1.2 | 0.25 | 1.38 | 0.08 | 0.66 |
| 7 | +1.4 | +1.5 | 0.36 | 1.63 | 0.17 | 0.79 |
| 8 | +5.0 | +2.5 | 0.39 | 0.14 | 0.19 | 0.12 |
| 9 | +2.3 | +0.2 | 0.02 | 0.19 | 0.01 | 0.17 |
| 10 | +3.8 | +1.9 | 0.15 | 2.23 | 0.02 | 0.79 |
<!-- END table:table_uncertainty_proxy -->

*Tabla 2.4. Repetibilidad de la potencia (P) y del empuje (T) de cada secuencia junto a la diferencia S − H de las cargas medidas
(porcentaje). Las dos secuencias no son independientes entre sí, de modo que la diferencia es un segundo indicador, no una segunda estimación.
Procedencia: App. B.1.*

La diferencia S − H de la potencia medida tiene un valor rms de <!-- BEGIN value:uncertainty/sequence_difference/power_rms_attached_pct|.1f -->1.3<!-- END value:uncertainty/sequence_difference/power_rms_attached_pct|.1f --> % en 5–7 m/s (<!-- BEGIN value:uncertainty/sequence_difference/power_rms_pct|.1f -->2.9<!-- END value:uncertainty/sequence_difference/power_rms_pct|.1f --> % en 5–10 m/s) y la del empuje de <!-- BEGIN value:uncertainty/sequence_difference/thrust_rms_attached_pct|.1f -->2.1<!-- END value:uncertainty/sequence_difference/thrust_rms_attached_pct|.1f --> % (<!-- BEGIN value:uncertainty/sequence_difference/thrust_rms_pct|.1f -->2.0<!-- END value:uncertainty/sequence_difference/thrust_rms_pct|.1f --> %).

### 2.2.4 Cómo se hace la comparación

Las definiciones fijas del script de comparación son: presión dinámica $q=\tfrac12\rho A U^2$ con $A=\pi R^2$; torque
$Q=c_t\,q\,R$; potencia $P=C_P\,q\,U$ con $C_P=c_t\,\mathrm{TSR}$; empuje $T=$ suma sobre las palas del coeficiente de resistencia
de la pala por $q$ (solo la pala, sin el cubo); densidad a partir de la presión barométrica y la temperatura de cada registro
experimental (gas ideal); error $=(\text{simulation}-\text{experiment})/\text{experiment}$. TSR es $\Omega R/U$ con la velocidad
de rotor medida. El $c_n$ seccional de la simulación es el valor del elemento en la estación medida, interpolado a lo largo de la
envergadura.

## 2.3 Montaje numérico

### 2.3.1 Definición de producción

| elemento | definición de producción |
|---|---|
| elementos y polar | 84 elementos por pala; polar tabulada OSU S809 a $Re=10^6$ con resistencia total; secciones cilíndricas en la raíz; 3° de pitch aplicados en la cuerda de la punta [Hand2001] |
| reescalado de Reynolds | resistencia reescalada con el número de Reynolds del elemento a partir del $Re=10^6$ declarado; sustentación sin reescalar (`liftReCorrExp` = 0); derivación en §1.4.4 y App. A |
| raíz, punta, punta cercana | factor de pérdida de cubo de Glauert en la raíz (radio 0.5083 m); corrección de velocidad inducida de Dag–Sørensen en la punta [DagSorensen2020] (factor de punta de Glauert desactivado); corrección de curvatura virtual de punta cercana de Trigaux $F_{C_l}$ [Trigaux2024] (núcleo 3-D, tabla para $\sigma=c/4$, sin coeficiente ajustado) |
| desactivados | pérdida dinámica [LeishmanBeddoes1989]; aumento rotacional [DuSelig1998; ChaviaropoulosHansen2000] |
| muestreo de velocidad | ALM: en el punto del elemento; ASM: promedio sobre los puntos medios de cinco franjas a lo largo de la cuerda |
| proyección de la fuerza | gaussiana de ancho $\varepsilon$. ALM: $\varepsilon=\max\{2\,m_f\sqrt[3]{V},\;\max(0.25\,c,\;C_d\,c/2)\}$; ASM: $\varepsilon=2\,m_f\sqrt[3]{V}$. $V$ es el volumen de la celda que contiene el elemento, $m_f$ el factor de malla (1 en producción): $\varepsilon=2h$ en toda la pala |

*Tabla 2.5. Definición de producción en Phase VI (Sección 1, Tabla 1.2).*

El ASM [YangSotiropoulos2018; Massie2019] distribuye la carga de cada elemento uniformemente en cinco franjas a lo largo de la cuerda y no incorpora
presión resuelta propia a lo largo de la cuerda.

### 2.3.2 Malla, condiciones de contorno y bucle del solver

<!-- BEGIN table:table_setup -->
| item | value |
|---|---|
| background mesh cells (coarse, D/32) | 6,674,304 |
| domain extent [D] | x -5.0..15.0, y -4.0..4.0, z about the hub -2.5..2.5 |
| time step deltaT [s] | 0.001 |
| steps per revolution | 835 |
| blade-tip travel per step [m] | 0.0378 |
| end time [s] / revolutions | 16.697 / 20.00 |
| averaging window [revolutions] | 12..20 (8 revolutions) |
| turbulence model | kOmegaSST (RAS) |
| tunnel walls and ground | not represented: all lateral boundaries are symmetryPlane |
| inlet turbulence intensity [%] (derived) | 0.50 |
| inlet turbulence length scale [m] (derived) | 0.70 |
| elements per blade | 84 |
<!-- END table:table_setup -->

*Tabla 2.6. Configuración numérica del caso de producción (S, 7 m/s; los demás casos cambian solo la velocidad de viento, el TSR y la secuencia). Valores
leídos de los archivos del caso; esquemas, solvers, tipos de contorno y la fuente de cada valor: App. B.3, Tabla B.4. Procedencia: App. B.1.*

Tres consecuencias importan para la interpretación. (i) **Una malla y un paso de tiempo.** La malla gruesa ($D/32$, $h=0.3143$ m) es el
único nivel de la matriz de producción; la punta avanza 0.038 m por paso ($0.12\,h$) y una revolución dura 835 pasos; no existe un estudio de malla ni de
paso de tiempo para esta definición. (ii) **El dominio no es el túnel.** Todos los contornos laterales son planos de deslizamiento a
$\pm4D$ por $\pm2.5D$ en torno al cubo (la sección de ensayo mide 2.4 $D$ × 3.6 $D$), el flujo incidente es uniforme con un nivel bajo de turbulencia
(derivado de los $k$ y $\omega$ impuestos), y no se modelan ni la torre ni la góndola. (iii) **La proyección es ancha en comparación con
la pala.**

<!-- BEGIN table:table_stations -->
| r/R | r [m] | chord [m] | element twist [deg] | chord / cell size h (h = D/32 = 0.3143 m) | projection width eps [m] | eps / c | ASM strip width c/5 over h |
|---|---|---|---|---|---|---|---|
| 0.30 | 1.509 | 0.711 | -19.15 | 2.26 | 0.629 | 0.88 | 0.45 |
| 0.47 | 2.364 | 0.625 | -9.41 | 1.99 | 0.629 | 1.01 | 0.40 |
| 0.63 | 3.168 | 0.544 | -5.98 | 1.73 | 0.629 | 1.16 | 0.35 |
| 0.80 | 4.023 | 0.457 | -4.43 | 1.45 | 0.629 | 1.38 | 0.29 |
| 0.95 | 4.778 | 0.381 | -3.35 | 1.21 | 0.629 | 1.65 | 0.24 |
<!-- END table:table_stations -->

*Tabla 2.7. Geometría de la pala en las cinco estaciones, tamaño de celda $h$, ancho de proyección $\varepsilon$ y cuerda $c$ (interpolada de los 84
elementos del caso de producción). Procedencia: App. B.1.*

La cuerda abarca <!-- BEGIN value:stations/chord_cells_min|.1f -->1.2<!-- END value:stations/chord_cells_min|.1f -->–<!-- BEGIN value:stations/chord_cells_max|.1f -->2.3<!-- END value:stations/chord_cells_max|.1f --> celdas y la razón $\varepsilon/c$ está entre <!-- BEGIN value:stations/eps_over_c_min|.2f -->0.88<!-- END value:stations/eps_over_c_min|.2f --> (r/R 0.30) y <!-- BEGIN value:stations/eps_over_c_max|.2f -->1.65<!-- END value:stations/eps_over_c_max|.2f --> (r/R 0.95), de modo que $\varepsilon\gtrsim c$
en toda la pala. La pauta $\varepsilon/c\ge0.25$ [Jha2014] es una cota inferior y se cumple con un amplio margen. En el ASM
las cinco franjas tienen un ancho de <!-- BEGIN value:stations/strip_over_h_min|.2f -->0.24<!-- END value:stations/strip_over_h_min|.2f -->–<!-- BEGIN value:stations/strip_over_h_max|.2f -->0.45<!-- END value:stations/strip_over_h_max|.2f --> $h$: la distribución por franjas es subcelda, y el ASM prueba el muestreo promediado en la cuerda y el
desplazamiento de la carga, no una carga superficial resuelta a lo largo de la cuerda.

### 2.3.3 Matriz, ventana de promediado y su convergencia

La matriz de producción es de 16 casos × 2 modelos = 32 ejecuciones: secuencia S a 5, 6, 7, 8, 9, 10, 13, 15, 20, 25 m/s y secuencia H a
5–10 m/s, cada una de 20 revoluciones, promediadas en las **revoluciones 12–20** (8 revoluciones) tras descartar las 12 primeras. Una ejecución se considera
estabilizada cuando la dispersión de las medias por revolución de los coeficientes de potencia y de resistencia en la ventana, (máx − mín)/media, es inferior al
1 %; la marca se activa en <!-- BEGIN value:drift/alm_flagged|d -->0<!-- END value:drift/alm_flagged|d --> de las 16 ejecuciones ALM y en <!-- BEGIN value:drift/asm_flagged|d -->0<!-- END value:drift/asm_flagged|d --> de las 16 ASM, y la mayor dispersión por revolución de $C_P$ en las ejecuciones ALM es <!-- BEGIN value:drift/max_cp_spread_pct|.2f -->0.13<!-- END value:drift/max_cp_spread_pct|.2f --> % (Tabla 2.11). La ventana de promediado de una matriz anterior fue las revoluciones 4–12; activó la marca en S5, S6, H5 y H6.

Las dos matrices son conjuntos de ejecuciones distintos, de modo que la Tabla 2.8 las compara y no aísla la ventana:

<!-- BEGIN table:table_windows -->
| case | old window | dP [%] | dT [%] | drift | production window | dP [%] | dT [%] | drift |
|---|---|---|---|---|---|---|---|---|
| S5 | 4..12 | -3.1 | -7.9 | yes | 12..20 | -4.8 | -8.4 | no |
| S6 | 4..12 | -0.5 | +0.8 | yes | 12..20 | -1.5 | +0.4 | no |
| S7 | 4..12 | -1.6 | +0.9 | no | 12..20 | -2.2 | +0.8 | no |
| S8 | 4..12 | -10.4 | -4.0 | no | 12..20 | -10.8 | -4.1 | no |
| S9 | 4..12 | -15.1 | -6.5 | no | 12..20 | -15.5 | -6.5 | no |
| S10 | 4..12 | -5.8 | -11.9 | no | 12..20 | -6.1 | -11.9 | no |
| H5 | 4..12 | -5.8 | -6.5 | yes | 12..20 | -7.4 | -7.0 | no |
| H6 | 4..12 | -3.1 | +0.5 | yes | 12..20 | -4.1 | +0.2 | no |
| H7 | 4..12 | -1.7 | +0.9 | no | 12..20 | -2.3 | +0.8 | no |
| H8 | 4..12 | -7.1 | -2.7 | no | 12..20 | -7.5 | -2.8 | no |
| H9 | 4..12 | -14.2 | -7.5 | no | 12..20 | -14.6 | -7.5 | no |
| H10 | 4..12 | -3.3 | -11.3 | no | 12..20 | -3.7 | -11.3 | no |
<!-- END table:table_windows -->

*Tabla 2.8. Error de potencia y de empuje de la matriz anterior (ventana 4..12) y de la matriz de producción (ventana 12..20).
Procedencia: App. B.1.*

El error de potencia difiere entre las matrices en <!-- BEGIN value:windows/matrix_shift_min_pp|.1f -->0.3<!-- END value:windows/matrix_shift_min_pp|.1f -->–<!-- BEGIN value:windows/matrix_shift_max_pp|.1f -->1.6<!-- END value:windows/matrix_shift_max_pp|.1f --> pp en los <!-- BEGIN value:windows/cases|d -->12<!-- END value:windows/cases|d --> casos comunes (<!-- BEGIN value:windows/flagged_shift_min_pp|.1f -->1.0<!-- END value:windows/flagged_shift_min_pp|.1f -->–<!-- BEGIN value:windows/flagged_shift_max_pp|.1f -->1.6<!-- END value:windows/flagged_shift_max_pp|.1f --> pp en los <!-- BEGIN value:windows/flagged_cases|d -->4<!-- END value:windows/flagged_cases|d --> marcados). **La ventana por sí sola no lo explica:** aplicar la ventana anterior a las propias ejecuciones de producción cambia la
potencia como máximo en <!-- BEGIN value:history/window_legacy_max_dp_pct|.1f -->0.8<!-- END value:history/window_legacy_max_dp_pct|.1f --> % y el empuje como máximo en <!-- BEGIN value:history/window_legacy_max_dt_pct|.1f -->0.5<!-- END value:history/window_legacy_max_dt_pct|.1f --> % (Tabla 2.9); el resto de la diferencia procede de otras
diferencias entre las dos matrices, que aquí no se aíslan.

El argumento de que basta con 12–20 es: el criterio (1 %) es una décima parte de la banda de aceptación; la dispersión de producción está por debajo de él en
un orden de magnitud; y las historias por revolución de las ejecuciones de producción (Fig. 2.1, Tabla 2.9) muestran que iniciar la ventana dos
o cuatro revoluciones antes o después desplaza la media como máximo <!-- BEGIN value:history/window_earlier_max_dp_pct|.2f -->0.09<!-- END value:history/window_earlier_max_dp_pct|.2f --> % en potencia. Esto acota la deriva **dentro** de la ventana y la distancia del
descarte al nivel de la ventana; no acota la distancia a la asíntota, puesto que no se conserva ninguna ejecución más larga. Solo se perdieron las
historias de los directorios de ejecución sustituidos (App. B.2).

![Coeficiente de potencia por revolución](../figures/phasevi/fig_rev_history.png)

*Figura 2.1. Coeficiente de potencia de cada revolución de las ejecuciones ALM de producción relativo a la media de la ventana de producción (gris), secuencias S y H; eje vertical logarítmico simétrico. Procedencia: App. B.1.*

<!-- BEGIN table:table_window_summary -->
| regime | model | runs | max C_P range [%] | max \|dP\|, discard 8 or 10 [%] | max \|dT\|, discard 8 or 10 [%] | max \|dP\|, discard 14 or 16 [%] | max \|dT\|, discard 14 or 16 [%] | max \|dP\|, window 4..12 [%] | max \|dT\|, window 4..12 [%] |
|---|---|---|---|---|---|---|---|---|---|
| attached | ALM | 6 | 0.13 | 0.09 | 0.06 | 0.04 | 0.02 | 0.81 | 0.49 |
| attached | ASM | 6 | 0.13 | 0.09 | 0.06 | 0.04 | 0.02 | 0.81 | 0.49 |
| transitional | ALM | 6 | 0.01 | 0.01 | 0.00 | 0.00 | 0.00 | 0.07 | 0.04 |
| transitional | ASM | 6 | 0.01 | 0.01 | 0.00 | 0.00 | 0.00 | 0.08 | 0.04 |
| stalled | ALM | 4 | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| stalled | ASM | 4 | 0.01 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
<!-- END table:table_window_summary -->

*Tabla 2.9. Mayor rango del $C_P$ por revolución en la ventana de producción y mayor cambio de los coeficientes medios de potencia (P) y empuje
(T) cuando el inicio de la ventana se desplaza antes (descarte de 8 o 10), después (14 o 16) o a la ventana 4..12 de la matriz
anterior (aplicada a las ejecuciones de producción), por régimen y modelo (porcentaje). Por ejecución: App. B.8.*

## 2.4 Cargas integradas: potencia y empuje

### 2.4.1 Cargas frente a la velocidad del viento

![Potencia y empuje frente a la velocidad del viento](../figures/phasevi/fig_performance_vs_speed.png)

*Figura 2.2. Potencia y empuje del ALM y del ASM frente al experimento (filas 1 y 3) y sus errores (filas 2 y 4; banda gris:
±10 %), secuencias S (izquierda) y H (derecha). Verde: adherido; ámbar: transicional; rojo: en pérdida. La línea de puntos es la curva S
medida completa, la línea gris el resultado del BEM de AeroDyn con otros datos de entrada de la pala (§2.6.1). Las barras de error se nombran en la leyenda (§2.2.3).
Procedencia: App. B.1.*

En la Fig. 2.2 la simulación sigue a la medición dentro de la banda hasta 7 m/s, sale de ella a 8–9 m/s en potencia y a 10 m/s en
empuje, y en pérdida la potencia simulada cae a <!-- BEGIN value:stall/p_alm_min_kw|.1f -->1.2<!-- END value:stall/p_alm_min_kw|.1f -->–<!-- BEGIN value:stall/p_alm_max_kw|.1f -->6.9<!-- END value:stall/p_alm_max_kw|.1f --> kW mientras la potencia medida se mantiene entre <!-- BEGIN value:stall/p_exp_min_kw|.1f -->8.4<!-- END value:stall/p_exp_min_kw|.1f --> y <!-- BEGIN value:stall/p_exp_max_kw|.1f -->11.3<!-- END value:stall/p_exp_max_kw|.1f --> kW.

<!-- BEGIN table:table_turbine_level -->
| seq | U [m/s] | regime | P exp | P ALM | dP ALM [%] | T exp | T ALM | dT ALM [%] |
|---|---|---|---|---|---|---|---|---|
| S | 5 | attached | 2.200 | 2.096 | -4.8 | 682 | 624 | -8.4 |
| S | 6 | attached | 3.985 | 3.923 | -1.5 | 909 | 913 | +0.4 |
| S | 7 | attached | 6.030 | 5.898 | -2.2 | 1150 | 1158 | +0.8 |
| S | 8 | transitional | 8.322 | 7.425 | -10.8* | 1352 | 1297 | -4.1 |
| S | 9 | transitional | 10.378 | 8.773 | -15.5* | 1507 | 1409 | -6.5 |
| S | 10 | transitional | 10.125 | 9.505 | -6.1 | 1663 | 1465 | -11.9* |
| S | 13 | stalled | 9.880 | 6.856 | -30.6* | 2016 | 1539 | -23.7* |
| S | 15 | stalled | 8.845 | 2.801 | -68.3* | 2278 | 1653 | -27.4* |
| S | 20 | stalled | 8.367 | 1.186 | -85.8* | 2989 | 2399 | -19.7* |
| S | 25 | stalled | 11.258 | 3.961 | -64.8* | 3883 | 3456 | -11.0* |
| H | 5 | attached | 2.229 | 2.065 | -7.4 | 661 | 615 | -7.0 |
| H | 6 | attached | 4.033 | 3.867 | -4.1 | 898 | 900 | +0.2 |
| H | 7 | attached | 5.946 | 5.810 | -2.3 | 1132 | 1141 | +0.8 |
| H | 8 | transitional | 7.929 | 7.337 | -7.5 | 1319 | 1282 | -2.8 |
| H | 9 | transitional | 10.142 | 8.664 | -14.6* | 1505 | 1391 | -7.5 |
| H | 10 | transitional | 9.753 | 9.394 | -3.7 | 1632 | 1447 | -11.3* |
<!-- END table:table_turbine_level -->

*Tabla 2.10. Potencia (kW) y empuje de pala (N), experimento y ALM, con el error en porcentaje (`*`: fuera de ±10 %). El error de torque
difiere del error de potencia en <!-- BEGIN value:loads/max_abs_dq_minus_dp_pp|.1f -->0.0<!-- END value:loads/max_abs_dq_minus_dp_pp|.1f --> pp como máximo y el del ASM del ALM en menos de 0.5 pp (Tabla 2.14); ambos están en App. B.4. Procedencia: App. B.1.*

<!-- BEGIN table:table_totals -->
| group | cases | power | thrust | c_n r/R 0.30 | c_n r/R 0.47 | c_n r/R 0.63 | c_n r/R 0.80 | c_n r/R 0.95 | drift flag raised | max C_P spread per revolution [%] |
|---|---|---|---|---|---|---|---|---|---|---|
| S+H 5-7 (attached) | 6 | 6/6 | 6/6 | 1/6 | 6/6 | 4/6 | 6/6 | 6/6 | 0/6 | 0.13 |
| S+H 8-10 (transitional) | 6 | 3/6 | 4/6 | 0/6 | 0/6 | 4/6 | 6/6 | 6/6 | 0/6 | 0.01 |
| S+H 5-10 | 12 | 9/12 | 10/12 | 1/12 | 6/12 | 8/12 | 12/12 | 12/12 | 0/12 | 0.13 |
| S 13-25 (stalled) | 4 | 0/4 | 0/4 | 0/4 | 1/4 | 1/4 | 3/4 | 3/4 | 0/4 | 0.01 |
<!-- END table:table_totals -->

*Tabla 2.11. Casos dentro de ±10 %, ALM, por régimen (S y H juntos; el torque no se cuenta por separado, §2.1). Las dos últimas columnas
dan el número de ejecuciones cuya dispersión por revolución supera el 1 % y la mayor dispersión por revolución de $C_P$ en el grupo. La
comprobación cruzada con la herramienta de resumen del proyecto está en App. B.4.*

<!-- BEGIN table:table_error_stats -->
| range (S and H) | quantity | n | mean error [%] | mean abs error [%] | max abs error [%] |
|---|---|---|---|---|---|
| 5-7 m/s (attached) | dP | 6 | -3.7 | 3.7 | 7.4 |
| 5-7 m/s (attached) | dT | 6 | -2.2 | 2.9 | 8.4 |
| 5-7 m/s (attached) | dc_n 0.30 | 6 | +4.4 | 12.3 | 15.7 |
| 5-7 m/s (attached) | dc_n 0.47 | 6 | -3.5 | 3.5 | 7.6 |
| 5-7 m/s (attached) | dc_n 0.63 | 6 | -4.9 | 4.9 | 10.8 |
| 5-7 m/s (attached) | dc_n 0.80 | 6 | -3.4 | 3.5 | 9.8 |
| 5-7 m/s (attached) | dc_n 0.95 | 6 | +1.8 | 4.1 | 7.8 |
| 8-10 m/s (transitional) | dP | 6 | -9.7 | 9.7 | 15.5 |
| 8-10 m/s (transitional) | dT | 6 | -7.4 | 7.4 | 11.9 |
| 8-10 m/s (transitional) | dc_n 0.30 | 6 | -23.9 | 23.9 | 42.5 |
| 8-10 m/s (transitional) | dc_n 0.47 | 6 | -23.9 | 23.9 | 31.8 |
| 8-10 m/s (transitional) | dc_n 0.63 | 6 | -7.2 | 7.2 | 14.5 |
| 8-10 m/s (transitional) | dc_n 0.80 | 6 | -1.6 | 2.7 | 8.4 |
| 8-10 m/s (transitional) | dc_n 0.95 | 6 | +4.4 | 4.4 | 9.0 |
<!-- END table:table_error_stats -->

*Tabla 2.12. Error medio con signo, error absoluto medio y error absoluto máximo en los rangos adherido y transicional, ALM, S y H
juntos. Las filas en pérdida, las del ASM y las de torque están en App. B.4, Tabla B.8.*

### 2.4.2 Lectura de los resultados

- **Adherido, 5–7 m/s.** Los seis casos (S5, S6, S7, H5, H6, H7) están dentro del criterio en potencia y empuje. El error medio de potencia
  es −3.7 % (máximo 7.4 %, H5) y el error medio de empuje −2.2 % (máximo 8.4 %, S5). H7 es el mejor caso (potencia −2.3 %, empuje
  +0.8 %, las cinco estaciones dentro de la banda). El modelo subpredice la potencia en todo el rango adherido, con el signo esperable
  del bloqueo no simulado (§2.2.3) pero sin atribuírselo.
- **Transicional, 8–10 m/s.** El error medio de potencia crece a −9.7 % (máximo −15.5 %, S9) y el error medio de empuje a −7.4 %
  (máximo −11.9 %, S10). S8 (−10.8 %) queda 0.8 pp fuera de la banda, S9 y H9 (−15.5, −14.6 %) quedan muy fuera; a 10 m/s la potencia
  vuelve a estar dentro (−6.1, −3.7 %) mientras que el empuje no (−11.9, −11.3 %). La concordancia de la potencia a 10 m/s no es evidencia de
  una carga correcta: las estaciones interiores están fuertemente subcargadas allí (§2.5.1). La potencia S medida alcanza su máximo a 9 m/s (10.38 kW)
  y luego disminuye ligeramente, mientras que la potencia simulada sigue aumentando hasta 10 m/s (8.77 → 9.51 kW).
- **En pérdida, 13–25 m/s.** Los errores de potencia son −30.6, −68.3, −85.8 y −64.8 % y los de empuje −23.7, −27.4, −19.7 y −11.0 %; ningún
  caso en pérdida está dentro del criterio (Tabla B.12). El experimento mantiene su potencia entre <!-- BEGIN value:experiment/s_power_9_25_min_kw|.2f -->7.97<!-- END value:experiment/s_power_9_25_min_kw|.2f --> y <!-- BEGIN value:experiment/s_power_9_25_max_kw|.2f -->11.26<!-- END value:experiment/s_power_9_25_max_kw|.2f --> kW de 9 a 25 m/s con un mínimo
  en <!-- BEGIN value:experiment/s_power_9_25_min_at_ms|.0f -->17<!-- END value:experiment/s_power_9_25_min_at_ms|.0f --> m/s (App. B.4), mientras que el rotor simulado pierde la mayor parte de su torque.

### 2.4.3 Frente a la incertidumbre experimental

<!-- BEGIN table:table_uncertainty -->
| seq | U [m/s] | regime | records | dP ALM [%] | P uncertainty (k=1) [%] | \|dP\| within | dT ALM [%] | T uncertainty (k=1) [%] | \|dT\| within |
|---|---|---|---|---|---|---|---|---|---|
| S | 5 | attached | 2 | -4.8 | 7.77 | yes | -8.4 | 4.63 | no |
| S | 6 | attached | 2 | -1.5 | 6.54 | yes | +0.4 | 3.96 | yes |
| S | 7 | attached | 2 | -2.2 | 4.21 | yes | +0.8 | 2.43 | yes |
| S | 8 | transitional | 2 | -10.8 | 3.59 | no | -4.1 | 1.69 | no |
| S | 9 | transitional | 2 | -15.5 | 2.73 | no | -6.5 | 1.26 | no |
| S | 10 | transitional | 2 | -6.1 | 1.20 | no | -11.9 | 0.03 | no |
| S | 13 | stalled | 2 | -30.6 | 4.59 | no | -23.7 | 0.89 | no |
| S | 15 | stalled | 2 | -68.3 | 11.37 | no | -27.4 | 3.51 | no |
| S | 20 | stalled | 2 | -85.8 | 9.23 | no | -19.7 | 4.03 | no |
| S | 25 | stalled | 1 | -64.8 | 8.11 | no | -11.0 | 4.82 | no |
| H | 5 | attached | 4 | -7.4 | 7.83 | yes | -7.0 | 4.78 | no |
| H | 6 | attached | 2 | -4.1 | 6.67 | yes | +0.2 | 4.01 | yes |
| H | 7 | attached | 4 | -2.3 | 4.50 | yes | +0.8 | 2.56 | yes |
| H | 8 | transitional | 2 | -7.5 | 3.57 | no | -2.8 | 1.68 | no |
| H | 9 | transitional | 2 | -14.6 | 2.74 | no | -7.5 | 1.27 | no |
| H | 10 | transitional | 4 | -3.7 | 2.53 | no | -11.3 | 0.79 | no |
<!-- END table:table_uncertainty -->

*Tabla 2.13. Error del ALM en potencia y empuje, la incertidumbre combinada (k = 1, porcentaje del valor medido) y si el error
queda dentro de ella. Términos por caso y método: App. B.8. Procedencia: App. B.1.*

La repetibilidad de la potencia medida es como máximo <!-- BEGIN value:uncertainty/attached/power/repeatability_max_pct|.1f -->1.6<!-- END value:uncertainty/attached/power/repeatability_max_pct|.1f --> % a 5–7 m/s (mediana <!-- BEGIN value:uncertainty/attached/power/repeatability_median_pct|.1f -->0.9<!-- END value:uncertainty/attached/power/repeatability_median_pct|.1f --> %) y la del empuje como máximo <!-- BEGIN value:uncertainty/attached/thrust/repeatability_max_pct|.1f -->1.2<!-- END value:uncertainty/attached/thrust/repeatability_max_pct|.1f --> % (mediana <!-- BEGIN value:uncertainty/attached/thrust/repeatability_median_pct|.1f -->0.4<!-- END value:uncertainty/attached/thrust/repeatability_median_pct|.1f --> %); la cota de bloqueo llega a <!-- BEGIN value:uncertainty/attached/power/blockage_pct|.1f -->7.7<!-- END value:uncertainty/attached/power/blockage_pct|.1f --> % en potencia y <!-- BEGIN value:uncertainty/attached/thrust/blockage_pct|.1f -->4.6<!-- END value:uncertainty/attached/thrust/blockage_pct|.1f --> % en empuje, de modo que domina el término combinado en el rango adherido. A 5–7 m/s el error del ALM
queda dentro del término combinado en <!-- BEGIN value:uncertainty/attached/power/within_combined|d -->6<!-- END value:uncertainty/attached/power/within_combined|d --> de <!-- BEGIN value:uncertainty/attached/power/n_combined|d -->6<!-- END value:uncertainty/attached/power/n_combined|d --> casos en potencia y en <!-- BEGIN value:uncertainty/attached/thrust/within_combined|d -->4<!-- END value:uncertainty/attached/thrust/within_combined|d --> de <!-- BEGIN value:uncertainty/attached/thrust/n_combined|d -->6<!-- END value:uncertainty/attached/thrust/n_combined|d --> en empuje, y en <!-- BEGIN value:uncertainty/transitional/power/within_combined|d -->0<!-- END value:uncertainty/transitional/power/within_combined|d --> de <!-- BEGIN value:uncertainty/transitional/power/n_combined|d -->6<!-- END value:uncertainty/transitional/power/n_combined|d --> casos en potencia a 8–10 m/s.

### 2.4.4 ALM y ASM

<!-- BEGIN table:table_asm_equivalence -->
| quantity | largest ASM - ALM difference [pp] | case |
|---|---|---|
| power dP | 0.42 | S25 |
| thrust dT | 0.46 | S25 |
| c_n (any station) | 0.58 | S10 r/R 0.30 |
<!-- END table:table_asm_equivalence -->

*Tabla 2.14. Mayor diferencia absoluta ASM − ALM en las 16 celdas, en puntos porcentuales del error; valores por caso en
App. B.4.*

El ASM reproduce las cargas del ALM dentro de estas diferencias. Es el resultado esperable de la formulación y no una confirmación
independiente: el ASM usa la misma cadena de elemento (polar, correcciones, efectos de extremo) y el mismo muestreo promediado en
la cuerda, y el reparto uniforme de la carga en cinco franjas cuyo ancho es 0.24–0.45 $h$ es, tras el suavizado del núcleo con
$\varepsilon=2h$, equivalente a una carga lineal. El ASM está **implementado y es equivalente al ALM en Phase VI por construcción;
ninguna medición aquí distingue ambos.** Toda afirmación sobre el ALM en esta sección vale para el ASM dentro de estas
diferencias. El único lugar donde se separan es la deposición opcional a lo largo de la cuerda del App. B.5, que no forma parte de
la definición de producción.

## 2.5 Cargas a lo largo de la envergadura: $c_n$ en las cinco estaciones

### 2.5.1 Flujo adherido y transicional, 5–10 m/s

![c_n a lo largo de la envergadura, secuencia S](../figures/phasevi/fig_spanwise_cn_S.png)

*Figura 2.3. $c_n$ a lo largo de la pala, secuencia S, 5–10 m/s, ALM y ASM frente a la medición (gris: ±10 % de la medición).
Conclusión: las estaciones exteriores se mantienen sobre la medición en todas las velocidades mientras que las estaciones interiores se separan de ella a medida que la velocidad
aumenta. La secuencia H está en App. B.4.*

![Mapa de calor del error de c_n](../figures/phasevi/fig_spanwise_cn_error_heatmap.png)

*Figura 2.4. Error de $c_n$ del ALM (izquierda) y diferencia ASM − ALM (derecha), 5–10 m/s. Conclusión: los errores fuera de la banda se limitan a
r/R 0.30–0.63 y crecen con la velocidad de viento, y la diferencia ASM − ALM es inferior a 0.6 pp en todas partes. Los valores del panel izquierdo están en
App. B.4, Tabla B.13.*

En 5–10 m/s (Tablas 2.11, B.13):

- **Las estaciones externas (r/R 0.80, 0.95)** son las mejor predichas: ambas están dentro de la banda en 12 de 12 casos; el error
  absoluto medio es 3.1 % en r/R 0.80 (máximo 9.8 %) y 4.3 % en r/R 0.95 (máximo 9.0 %). El residuo en la punta es positivo a 6–9
  m/s (+5.4 a +9.0 % en S7, S8, H7, H8) y −6.9 % en S5, 0.0 % en H5.
- **Las estaciones intermedias (r/R 0.47, 0.63)** están dentro de la banda en 6 de 12 y 8 de 12 casos. En r/R 0.47 todos los
  incumplimientos son casos de 8–10 m/s (−20.2 a −31.8 %); en r/R 0.63 son los casos de 5 m/s (−10.8, −10.6 %) y S9, H9 (−12.6,
  −14.5 %).
- **La estación de raíz (r/R 0.30)** está dentro de la banda en 1 de 12 casos (H7). El error cambia de signo con el régimen:
  sobrepredicción de +9.8 a +15.7 % a 6–7 m/s, subpredicción a 5 m/s (−10.7, −12.8 %) y desde 8 m/s en adelante (−10.6 a −42.5 %).
  Es la firma del retraso rotacional de la pérdida en la parte interna, que la definición de producción no modela (aumento
  rotacional desactivado): el $c_n$ interno medido sigue creciendo hasta 1.29–1.40 a 10 m/s mientras la polar 2-D entra en pérdida
  [DuSelig1998; ChaviaropoulosHansen2000]. La buena potencia a 10 m/s se obtiene, por tanto, con una carga interna muy errónea
  (r/R 0.30 y 0.47: −40 y −29 % en S, −43 y −32 % en H).

El coeficiente tangencial $c_t$ es la diferencia de dos proyecciones grandes y es casi cero donde el flujo se desprende, de modo que un
error porcentual carece de sentido allí; se muestra en términos absolutos en App. B.4 y no es un criterio. A 5–7 m/s se
reproduce con una diferencia de <!-- BEGIN value:ct/attached_max_abs_diff|.3f -->0.013<!-- END value:ct/attached_max_abs_diff|.3f --> en valor absoluto como máximo en todas las estaciones.

**Error frente al ángulo de ataque.** El ángulo de ataque de elemento de cada estación (media sobre la ventana de producción, a partir de las
historias de elemento de la ejecución) se empareja con el error de $c_n$ de la misma estación en los 16 casos ALM.

![Error de c_n frente al ángulo de ataque](../figures/phasevi/fig_alpha_cn_error.png)

*Figura 2.5. Error de $c_n$ del ALM frente al ángulo de ataque de elemento medio en la ventana, cinco estaciones, 5–25 m/s (gris: ±10 %; punteado: 14°,
el límite de la tabla de la cuerda, §2.8.1). Procedencia: App. B.1.*

<!-- BEGIN table:table_alpha_threshold -->
| r/R | points | alpha range [deg] | within band up to alpha [deg] | first outside at alpha [deg] | error at first outside [%] | crossing alpha (interpolated) [deg] | points inside above first exit | highest alpha inside band [deg] |
|---|---|---|---|---|---|---|---|---|
| 0.30 | 16 | 2.3-44.3 | - | 2.3 | -10.7 | - | 1 | 8.6 |
| 0.47 | 16 | 3.7-43.0 | 8.4 | 11.3 | -21.0 | 9.7 | 1 | 43.0 |
| 0.63 | 16 | 3.6-38.5 | - | 3.6 | -10.8 | - | 9 | 32.2 |
| 0.80 | 16 | 3.3-33.6 | 16.8 | 20.6 | -20.3 | 17.1 | 2 | 33.6 |
| 0.95 | 16 | 2.8-29.9 | 24.1 | 29.9 | +58.7 | 24.4 | 0 | 24.1 |
<!-- END table:table_alpha_threshold -->

*Tabla 2.15. Ángulo de ataque con el que cada estación sale de la banda de ±10 %: puntos ordenados por ángulo; último ángulo dentro de la banda
antes del primer punto fuera, primer punto fuera y su error, ángulo con el que la recta entre ambos alcanza el borde de la banda,
y número de puntos dentro de la banda por encima de la primera salida. Intervalos: App. B.8. Procedencia: App. B.1.*

Las estaciones r/R 0.47, 0.80 y 0.95 salen por primera vez de la banda de ±10 % con <!-- BEGIN value:alpha/station_0.47/first_outside_deg|.1f -->11.3<!-- END value:alpha/station_0.47/first_outside_deg|.1f -->°, <!-- BEGIN value:alpha/station_0.80/first_outside_deg|.1f -->20.6<!-- END value:alpha/station_0.80/first_outside_deg|.1f -->° y <!-- BEGIN value:alpha/station_0.95/first_outside_deg|.1f -->29.9<!-- END value:alpha/station_0.95/first_outside_deg|.1f -->°. En r/R 0.30 y 0.63 los primeros puntos fuera de la banda están en <!-- BEGIN value:alpha/station_0.30/first_outside_deg|.1f -->2.3<!-- END value:alpha/station_0.30/first_outside_deg|.1f -->° y <!-- BEGIN value:alpha/station_0.63/first_outside_deg|.1f -->3.6<!-- END value:alpha/station_0.63/first_outside_deg|.1f -->° y puntos posteriores vuelven a entrar en ella, de modo que el error allí no se ordena solo por el ángulo de ataque; agrupando todas las estaciones, el <!-- BEGIN value:alpha/share_within_below_14_pct|.0f -->73<!-- END value:alpha/share_within_below_14_pct|.0f --> % de los puntos por debajo de 14° y el <!-- BEGIN value:alpha/share_within_above_14_pct|.0f -->28<!-- END value:alpha/share_within_above_14_pct|.0f --> % de los situados en 14° o por encima están dentro de la banda (App. B.8).

### 2.5.2 Pérdida

![c_n a lo largo de la envergadura en pérdida](../figures/phasevi/fig_spanwise_cn_S_stall.png)

*Figura 2.6. $c_n$ a lo largo de la pala en el régimen en pérdida, secuencia S. Conclusión: solo las estaciones más exteriores mantienen una carga próxima a la
medida; r/R 0.30 está subcargada en un 33–57 % en cada velocidad en pérdida. Los errores están en App. B.4, Tabla B.12.*

La estación de punta se mantiene cerca de la medición a 13–20 m/s (+0.5 a +6.8 %) y r/R 0.80 está en −9.4, −20.3 y −9.4 % (S13,
S15, S20), mientras que las estaciones internas están subcargadas en 53–57 % (r/R 0.30), 21–29 % (r/R 0.47) y 29–30 % (r/R 0.63) a
13–15 m/s, lo que explica el déficit de potencia; a 25 m/s la punta se excede (+58.7 %).

## 2.6 Contexto: el BEM de AeroDyn y los cálculos publicados de Phase VI

### 2.6.1 El BEM de OpenFAST AeroDyn

Como referencia de código a código se ejecutaron los mismos puntos de operación con el modelo de elemento de pala y cantidad de movimiento de OpenFAST AeroDyn (BEM
estacionario, `Wake_Mod = 1` [OpenFAST-AD]) y los datos de perfil S809. **El BEM no usa los datos de entrada de la definición de producción:** se
ejecutó con un conjunto anterior de datos de pala (geometría de referencia de pitch en la punta, factor de punta de Glauert activado, sin corrección de punta cercana), de modo que la
comparación indica qué logra un modelo estacionario de ingeniería con los mismos datos de perfil, no lo que daría la definición de producción
como BEM.

<!-- BEGIN table:table_bem_context -->
| U [m/s] | P exp [kW] | P BEM [kW] | dP BEM [%] | dP ALM [%] | dP ALM - BEM [pp] | T exp [N] | dT BEM [%] | dT ALM [%] | dT ALM - BEM [pp] |
|---|---|---|---|---|---|---|---|---|---|
| 5 | 2.200 | 2.038 | -7.4 | -4.8 | +2.6 | 682 | -9.5 | -8.4 | +1.1 |
| 6 | 3.985 | 3.843 | -3.5 | -1.5 | +2.0 | 909 | +0.1 | +0.4 | +0.3 |
| 7 | 6.030 | 5.862 | -2.8 | -2.2 | +0.6 | 1150 | +1.6 | +0.8 | -0.8 |
| 8 | 8.322 | 7.569 | -9.0 | -10.8 | -1.7 | 1352 | -1.6 | -4.1 | -2.5 |
| 9 | 10.378 | 9.209 | -11.3 | -15.5 | -4.2 | 1507 | -2.9 | -6.5 | -3.6 |
| 10 | 10.125 | 9.953 | -1.7 | -6.1 | -4.4 | 1663 | -7.9 | -11.9 | -4.0 |
| 13 | 9.880 | 7.922 | -19.8 | -30.6 | -10.8 | 2016 | -18.1 | -23.7 | -5.6 |
| 15 | 8.845 | 4.719 | -46.6 | -68.3 | -21.7 | 2278 | -20.2 | -27.4 | -7.2 |
| 20 | 8.367 | 2.738 | -67.3 | -85.8 | -18.6 | 2989 | -9.8 | -19.7 | -9.9 |
| 25 | 11.258 | 6.995 | -37.9 | -64.8 | -26.9 | 3883 | +10.4 | -11.0 | -21.4 |
<!-- END table:table_bem_context -->

*Tabla 2.16. Error de potencia y de empuje del BEM y del ALM frente a la secuencia S en las velocidades de la matriz, y la diferencia
ALM − BEM en puntos porcentuales (positiva: el ALM está más cerca de la medición por arriba; negativa: el ALM está más lejos por debajo).
El BEM en las 21 velocidades S está en App. B.4. Procedencia: App. B.1.*

![Descomposición del error de S](../figures/phasevi/fig_bem_decomposition.png)

*Figura 2.7. Error de la definición de producción frente a la secuencia S descompuesto en pasos, potencia (izquierda) y empuje (derecha) (gris:
±10 %): el BEM; el ALM con los datos de entrada del BEM (v1.3) menos el BEM; la corrección de punta cercana (v1.4 menos v1.3, revoluciones 4–12); la
ventana de promediado (producción menos v1.4 en las revoluciones 4–12). Valores: App. B.4, Tabla B.11. Procedencia: App. B.1.*

El ALM es comparable con el BEM en el rango adherido, queda por debajo de él en 1.7–4.4 pp en potencia a 8–10 m/s y por debajo de él en 10.8 a
26.9 pp en potencia en pérdida (Tabla 2.16). En pérdida (S13–S25) el BEM tiene un error medio de potencia de <!-- BEGIN value:bem/stalled/power_bem_mean_pct|+.1f -->-42.9<!-- END value:bem/stalled/power_bem_mean_pct|+.1f --> % frente a <!-- BEGIN value:bem/stalled/power_production_mean_pct|+.1f -->-62.4<!-- END value:bem/stalled/power_production_mean_pct|+.1f --> % de la definición de producción, de modo que el <!-- BEGIN value:bem/stalled/power_bem_share_pct|.0f -->69<!-- END value:bem/stalled/power_bem_share_pct|.0f --> % de la brecha media es compartido con el BEM; del resto, el ALM con los datos de entrada del BEM añade <!-- BEGIN value:bem/stalled/power_alm_minus_bem_mean_pp|+.1f -->-7.7<!-- END value:bem/stalled/power_alm_minus_bem_mean_pp|+.1f --> pp, la corrección de punta cercana <!-- BEGIN value:bem/stalled/power_neartip_mean_pp|+.1f -->-11.2<!-- END value:bem/stalled/power_neartip_mean_pp|+.1f --> pp y la ventana de promediado <!-- BEGIN value:bem/stalled/power_window_mean_pp|+.1f -->-0.6<!-- END value:bem/stalled/power_window_mean_pp|+.1f --> pp (Fig. 2.7). El déficit en pérdida no es, por tanto, solo una limitación de la polar 2-D que el BEM comparte; los candidatos para la parte específica, ninguno probado en pérdida, son el tratamiento de la raíz, el ancho de proyección y el muestreo de velocidad, la predicción del desprendimiento con URANS y la ausencia de aumento rotacional.

### 2.6.2 Cálculos publicados de Phase VI

| trabajo | montaje | resultado reportado |
|---|---|---|
| [Trigaux2024Thesis] | ALM, Phase VI S, 6 m/s, 3° de pitch, $\sigma/c$ = 1/4, 1/2, 1; dominio con la razón de áreas del túnel (≈10 %); ≈170 puntos por $D$; 600 pasos por revolución | experimento $C_P$ = 0.379, $C_T$ = 0.519. BEM: $C_P$ −8.6 %. ALM sin corregir: $C_P$ +2.4, +5.2, +9.3 %, $C_T$ +5.8, +7.7, +10.2 %; con la corrección de punta cercana: $C_P$ −3.0, −2.2, −0.9 %, $C_T$ +0.6, +1.4, +2.2 % |
| [Churchfield2017] | ALM y línea actuadora avanzada con proyección anisótropa, Phase VI H, 7 m/s, 71.9 rpm, 3° de pitch, modelo de torre actuadora; celdas de 0.05–0.1 m; $\Delta t$ = 2.5 ms | $c_n$, $c_t$ mal predichos en el interior de r/R ≈ 0.4–0.5, ligeramente sobrepredichos en el exterior; potencia sobrepredicha y dependiente de $\varepsilon$, de la malla y del muestreo (ancho ajustado para igualar los 6 kW medidos) |
| [Jha2014] | ALM, Phase VI, 7 m/s, $\varepsilon/\Delta_\mathrm{grid}$ constante, $\varepsilon/c$ constante y elíptico $\varepsilon/c^*$; 480 pasos por revolución | un $\varepsilon$ basado en la malla sobrepredice las cargas de punta; ajustar $\varepsilon$ puede igualar la potencia y el empuje con una forma incorrecta a lo largo de la envergadura |
| [DagSorensen2020] | ALM con la corrección D&S, cargas de Phase VI frente al BEM | cargas corregidas próximas al BEM; el experimento no se usa deliberadamente |
| [BurgosTafur2020] | RANS resuelto en la pala ($k$–$\omega$ SST, OpenFOAM), Phase VI S 7 m/s y un caso de rotor detenido, para calibrar el aumento rotacional | buena concordancia del $C_p$ interior; se señala que RANS no es el enfoque más adecuado para separación extensa |

*Tabla 2.17. Cálculos publicados de Phase VI disponibles en la biblioteca de artículos del proyecto y lo que reportan. Los valores son los citados por
los autores con sus propios montajes; ninguno es una comparación en igualdad de condiciones. Solo se listan los trabajos de la biblioteca.*

Relación con este informe: en S6 el error de potencia es <!-- BEGIN value:cases/S6/dp_pct|+.1f -->-1.5<!-- END value:cases/S6/dp_pct|+.1f --> % y el error de empuje <!-- BEGIN value:cases/S6/dt_pct|+.1f -->+0.4<!-- END value:cases/S6/dt_pct|+.1f --> % (Tabla 2.10), del mismo tamaño que el ALM corregido de
[Trigaux2024Thesis] con una malla más fina, otra definición de empuje y un dominio ajustado al área del túnel. En H7 la estación interior
también se predice mal aquí (r/R 0.30 a +9.8 %, Tabla B.13), como en [Churchfield2017], con las estaciones exteriores dentro de 6 % y la potencia subpredicha (−2.3 %), con una
proyección, una malla y una torre distintas. La sobrecarga de punta de [Jha2014] es coherente con la definición anterior a la corrección de punta cercana
(App. B.7); [DagSorensen2020] es la corrección usada aquí, sin comparación experimental en ese artículo; el comportamiento
interior, donde [BurgosTafur2020] calibran el aumento rotacional, es donde la definición de producción es más débil
[OuakkiArbaoui2023].

Solo [Trigaux2024Thesis] da errores de carga integrada frente a la medición a una velocidad que también se ejecuta aquí. **Falta el posicionamiento frente a los
cálculos publicados de Phase VI en todo el rango de 5–25 m/s:** la comparación ciega de NREL de predicciones de Phase VI, que
cita el informe del ensayo [Hand2001], y las curvas de potencia publicadas de ALM o resueltas en la pala para la secuencia S no están en la biblioteca, de modo que no se
hace ninguna afirmación sobre el lugar que ocupan entre ellas el error medio de potencia de −3.7 % a 5–7 m/s ni los errores en pérdida. Es un
punto de brecha de publicación (Sección 4).

## 2.7 Sensibilidad e historia de selección del modelo

### 2.7.1 Ancho de proyección ε: la principal incertidumbre numérica

El ancho de proyección es el parámetro del que más depende un resultado ALM; [Churchfield2017] reportan la misma dependencia de la potencia de Phase VI
con el ancho, la malla y el muestreo. El único estudio disponible para este rotor usa una definición temprana (secuencia H, 7 m/s, cuatro
revoluciones, promedio de las revoluciones 4–12, ASM con factor de malla 0.5–4; las ejecuciones no están convergidas y solo su comportamiento relativo
es significativo):

<!-- BEGIN table:table_projection_width -->
| run (H 7 m/s, rev 4..12) | eps/h | dP [%] | dT [%] |
|---|---|---|---|
| ALM, meshFactor 1 | 2.0 | -10.8 | -0.5 |
| ASM, meshFactor 0.5 | 1.0 | -13.8 | -2.4 |
| ASM, meshFactor 1 | 2.0 | -10.7 | -0.4 |
| ASM, meshFactor 2 | 4.0 | -9.1 | -0.0 |
| ASM, meshFactor 4 | 8.0 | -6.2 | -0.4 |
<!-- END table:table_projection_width -->

*Tabla 2.18. Sensibilidad al ancho de proyección de una definición temprana (H, 7 m/s, revoluciones 4–12). Procedencia: App. B.1.*

![Sensibilidad al ancho de proyección](../figures/phasevi/fig_projection_width.png)

*Figura 2.8. Error de potencia y de empuje del ASM frente a $\varepsilon/h$. Conclusión: el error de potencia crece monótonamente <!-- BEGIN value:projection/asm_dp_rise_pp|.1f -->7.5<!-- END value:projection/asm_dp_rise_pp|.1f --> pp cuando $\varepsilon/h$ pasa de <!-- BEGIN value:projection/eps_h_min|.0f -->1<!-- END value:projection/eps_h_min|.0f --> a <!-- BEGIN value:projection/eps_h_max|.0f -->8<!-- END value:projection/eps_h_max|.0f -->, un efecto tan grande como las diferencias entre modelos interpretadas en §2.7.2, mientras que el error de
empuje varía como máximo <!-- BEGIN value:projection/asm_dt_range_pp|.1f -->2.3<!-- END value:projection/asm_dt_range_pp|.1f --> pp.*

La definición congelada ($\varepsilon/h=2$) no se ajustó a los datos, pero la sensibilidad es grande y su estudio está
incompleto, por cuatro razones. El estudio es de una definición temprana, de modo que el <!-- BEGIN value:projection/asm_dp_at_eps_h_2_pct|.1f -->-10.7<!-- END value:projection/asm_dp_at_eps_h_2_pct|.1f --> % con $\varepsilon/h=2$ no es el valor
de producción; son cuatro revoluciones y no está convergido; no hay un estudio de refinamiento de malla a $\varepsilon/c$ fijo; y $\varepsilon/c\gtrsim1$
en la malla de producción (Tabla 2.7) queda fuera del rango en el que se derivaron las tablas de corrección y las pautas publicadas
($F_{C_l}$ está tabulado para $\sigma/c=1/4$, mientras que $\varepsilon$ es <!-- BEGIN value:stations/eps_over_sigma_min|.1f -->3.5<!-- END value:stations/eps_over_sigma_min|.1f -->–<!-- BEGIN value:stations/eps_over_sigma_max|.1f -->6.6<!-- END value:stations/eps_over_sigma_max|.1f --> veces ese ancho, o <!-- BEGIN value:stations/eps_over_sigma_sqrt2_min|.1f -->2.5<!-- END value:stations/eps_over_sigma_sqrt2_min|.1f -->–<!-- BEGIN value:stations/eps_over_sigma_sqrt2_max|.1f -->4.7<!-- END value:stations/eps_over_sigma_sqrt2_max|.1f --> veces si $\sigma$ y
$\varepsilon$ difieren en el $\sqrt2$ de la normalización de la gaussiana, convención que no se volvió a verificar). En la tesis de donde procede la tabla,
el $C_P$ corregido de Phase VI S6 cambia de −3.0 a −0.9 % cuando $\sigma/c$ pasa de 1/4 a 1 [Trigaux2024Thesis], lo cual
sugiere, pero no demuestra, una sensibilidad moderada de la propia corrección. Un estudio de malla y de paso de tiempo con la definición de producción,
a $\varepsilon/c$ fijo y a $\varepsilon/h$ fijo, es el primer punto numérico para una publicación.

### 2.7.2 Cómo se llegó a la definición de producción

La comparación de App. B.7 usa las ejecuciones que todavía se conservan. En resumen: el paso de la primera definición conservada (v1.2) a
la segunda (v1.3) eliminó el defecto de la referencia de pitch (pala montada 1.8° demasiado cerca de la pérdida), y el paso a la definición de
producción (v1.4) reduce la sobrecarga de punta a costa de potencia:

<!-- BEGIN table:table_versions_summary -->
| version | dP S5 [%] | dP S7 [%] | dP S8 [%] | dP H7 [%] | dc_n 0.95 S8 [%] | dc_n 0.95 H7 [%] |
|---|---|---|---|---|---|---|
| v1.2 | +26.5* | -2.1 | -19.9* | -2.2 | -30.8* | -14.3* |
| v1.3 | -0.8 | +0.7 | -7.8 | +0.6 | +25.4* | +23.5* |
| v1.4 (rev 4..12) | -3.1 | -1.6 | -10.4* | -1.7 | +5.9 | +5.6 |
| v1.4 (rev 12..20) | -4.8 | -2.2 | -10.8* | -2.3 | +5.9 | +5.4 |
<!-- END table:table_versions_summary -->

*Tabla 2.19. Error de potencia (S5, S7, S8, H7) y error de $c_n$ en la punta (S8, H7) de las definiciones de modelo conservadas (v1.2, v1.3, v1.4 con la
ventana de las ejecuciones anteriores, revoluciones 4–12, y v1.4 con la ventana de producción, revoluciones 12–20); `*`: fuera de ±10 %.
Definiciones, ventanas y ablaciones de v1.2: App. B.7.*

La corrección de punta cercana cambia la potencia en <!-- BEGIN value:neartip/rev4_12_min_pp|+.1f -->-3.5<!-- END value:neartip/rev4_12_min_pp|+.1f --> a <!-- BEGIN value:neartip/rev4_12_max_pp|+.1f -->-2.2<!-- END value:neartip/rev4_12_max_pp|+.1f --> pp a 5–10 m/s con la ventana de las ejecuciones anteriores, y en <!-- BEGIN value:neartip/stall_rev4_12_min_pp|+.1f -->-13.9<!-- END value:neartip/stall_rev4_12_min_pp|+.1f --> a <!-- BEGIN value:neartip/stall_rev4_12_max_pp|+.1f -->-6.7<!-- END value:neartip/stall_rev4_12_max_pp|+.1f --> pp en pérdida; con la ventana de producción la potencia de S5 queda <!-- BEGIN value:neartip/s5_production_minus_v13_pp|+.1f -->-4.0<!-- END value:neartip/s5_production_minus_v13_pp|+.1f --> pp respecto del valor de v1.3 (la ventana y la corrección de punta cercana conjuntamente).

<!-- BEGIN table:table_versions_split -->
| version | sequence | cases | n | mean dP [%] | mean \|dP\| [%] | mean dT [%] | mean \|dT\| [%] | mean dc_n r/R 0.30 [%] | mean dc_n r/R 0.95 [%] | c_n within +-10 % |
|---|---|---|---|---|---|---|---|---|---|---|
| v1.2 | S, 5-10 m/s | S5 S6 S7 S8 | 4 | +4.5 | 15.5 | +3.9 | 10.6 | +13.6 | -6.0 | 6/20 |
| v1.3 | S, 5-10 m/s | S5 S6 S7 S8 | 4 | -1.6 | 2.7 | +0.2 | 3.4 | +1.3 | +19.9 | 12/20 |
| v1.4 (rev 4..12) | S, 5-10 m/s | S5 S6 S7 S8 | 4 | -3.9 | 3.9 | -2.6 | 3.4 | +1.3 | +2.4 | 15/20 |
| v1.4 (rev 12..20) | S, 5-10 m/s | S5 S6 S7 S8 | 4 | -4.8 | 4.8 | -2.8 | 3.4 | +0.8 | +2.1 | 14/20 |
| v1.3 | S, 13-25 m/s | S13 S15 S20 S25 | 4 | -50.6 | 50.6 | -18.2 | 18.2 | -46.5 | +37.3 | 5/20 |
| v1.4 (rev 4..12) | S, 13-25 m/s | S13 S15 S20 S25 | 4 | -61.8 | 61.8 | -20.4 | 20.4 | -46.5 | +17.1 | 8/20 |
| v1.4 (rev 12..20) | S, 13-25 m/s | S13 S15 S20 S25 | 4 | -62.4 | 62.4 | -20.4 | 20.4 | -46.4 | +17.1 | 8/20 |
| v1.2 | H, 5-10 m/s | H7 | 1 | -2.2 | 2.2 | -0.8 | 0.8 | +13.1 | -14.3 | 3/5 |
| v1.3 | H, 5-10 m/s | H7 | 1 | +0.6 | 0.6 | +3.8 | 3.8 | +9.9 | +23.5 | 4/5 |
| v1.4 (rev 4..12) | H, 5-10 m/s | H7 | 1 | -1.7 | 1.7 | +0.9 | 0.9 | +9.9 | +5.6 | 5/5 |
| v1.4 (rev 12..20) | H, 5-10 m/s | H7 | 1 | -2.3 | 2.3 | +0.8 | 0.8 | +9.8 | +5.4 | 5/5 |
<!-- END table:table_versions_split -->

*Tabla 2.20. Las mismas versiones separadas por secuencia y régimen, sobre los casos comunes a todas las versiones del grupo: error medio y error medio
absoluto de potencia y empuje, error medio de $c_n$ en las estaciones de raíz y de punta y número de valores de $c_n$ dentro de ±10 % (porcentaje).
La secuencia H tiene un caso conservado. Procedencia: App. B.1.*

En los casos comunes S5–S8 el error absoluto medio de potencia es <!-- BEGIN value:versions/S_5-10/v1.2/mean_abs_dp_pct|.1f -->15.5<!-- END value:versions/S_5-10/v1.2/mean_abs_dp_pct|.1f --> % (v1.2), <!-- BEGIN value:versions/S_5-10/v1.3/mean_abs_dp_pct|.1f -->2.7<!-- END value:versions/S_5-10/v1.3/mean_abs_dp_pct|.1f --> % (v1.3) y <!-- BEGIN value:versions/S_5-10/v1.4_rev12..20/mean_abs_dp_pct|.1f -->4.8<!-- END value:versions/S_5-10/v1.4_rev12..20/mean_abs_dp_pct|.1f --> % (producción); H7, el único caso H conservado en todas las versiones, tiene <!-- BEGIN value:versions/H_5-10/v1.2/mean_abs_dp_pct|.1f -->2.2<!-- END value:versions/H_5-10/v1.2/mean_abs_dp_pct|.1f -->, <!-- BEGIN value:versions/H_5-10/v1.3/mean_abs_dp_pct|.1f -->0.6<!-- END value:versions/H_5-10/v1.3/mean_abs_dp_pct|.1f --> y <!-- BEGIN value:versions/H_5-10/v1.4_rev12..20/mean_abs_dp_pct|.1f -->2.3<!-- END value:versions/H_5-10/v1.4_rev12..20/mean_abs_dp_pct|.1f --> %. En pérdida (S13–S25) el error absoluto medio de potencia es <!-- BEGIN value:versions/S_13-25/v1.3/mean_abs_dp_pct|.1f -->50.6<!-- END value:versions/S_13-25/v1.3/mean_abs_dp_pct|.1f --> % para v1.3 y <!-- BEGIN value:versions/S_13-25/v1.4_rev12..20/mean_abs_dp_pct|.1f -->62.4<!-- END value:versions/S_13-25/v1.4_rev12..20/mean_abs_dp_pct|.1f --> % para la definición de producción.

Cada definición se adoptó tras su comparación con S y H, y esa es la razón de la salvedad de §2.1.

## 2.8 Diagnósticos: presión a lo largo de la cuerda, ángulo de flujo de la sonda y momento de flapeo en la raíz

### 2.8.1 Presión a lo largo de la cuerda: una comprobación de consistencia del estado del elemento

Ni el ALM ni el ASM resuelven la presión en la superficie de la pala: ambos aplican una fuerza al flujo y devuelven la carga del
elemento. El $C_p$ a lo largo de la cuerda se **reconstruye** por tanto en el posprocesado: la tabla de presión viscosa–no viscosa de
la S809 (XFOIL, $Re=10^6$) se interpola en el ángulo de ataque del elemento del ALM y se escala al $c_n$ del elemento, y se compara
con las 22 tomas de cada estación. La concordancia es el producto del error de $c_n$ (§2.5) y de la fidelidad de la forma de la
tabla 2-D, por lo que mide cuán bien el estado del elemento (ángulo de ataque, $c_n$) representa la carga medida; **no es una
validación de una presión de CFD** y se mantiene fuera del enunciado principal de validez. La tabla es válida para ángulos de
ataque de hasta 14°; las estaciones por encima de ese valor se marcan y se excluyen de las estadísticas dentro de validez.

![Cp a lo largo de la cuerda en S7](../figures/phasevi/fig_chordwise_S7.png)

*Figura 2.9. $C_p$ a lo largo de la cuerda, S 7 m/s, cinco estaciones: tomas de presión (marcadores con la desviación estándar del registro) y la
reconstrucción escalada con α (líneas). Conclusión: a 7 m/s la reconstrucción sigue la forma medida en todas las estaciones, con un RMS
por caso de 0.20 (superficie superior) y 0.13 (inferior) y un error del centro de presión de 0.01 de cuerda. Otros casos en App. B.5.*

![Cp a lo largo de la cuerda en S10](../figures/phasevi/fig_chordwise_S10.png)

*Figura 2.10. S 10 m/s. Conclusión: las tres estaciones exteriores se siguen reproduciendo, las dos estaciones interiores (α = 19.7° y 16.9°) están
desprendidas y la reconstrucción falla allí (RMS por caso 0.96 superior, 0.73 inferior sobre todas las estaciones; 0.34 y 0.20 sobre las tres
estaciones dentro de validez).*

<!-- BEGIN table:table_chordwise_pooled -->
| selection | runs | stations | RMS up | RMS lo | \|xcp err\| | \|cpmin err\| |
|---|---|---|---|---|---|---|
| all stations | 12 | 60 | 0.32 | 0.24 | 0.03 | 0.55 |
| stations inside the attached validity | 12 | 54 | 0.21 | 0.14 | 0.02 | 0.24 |
<!-- END table:table_chordwise_pooled -->

*Tabla 2.21. Agrupado sobre las 12 ejecuciones: RMS de $\Delta C_p$ en las tomas (superior, inferior), error absoluto del centro de presión
$x_{cp}/c$ y del pico de succión. Las estadísticas por caso y la tabla de ángulos de ataque están en App. B.5.*

<!-- BEGIN table:table_chordwise_stations -->
| r/R | valid | of | RMS up | RMS lo | x_cp/c exp | \|xcp err\| | \|cpmin err\| | RMS up (all) | RMS lo (all) |
|---|---|---|---|---|---|---|---|---|---|
| 0.30 | 8 | 12 | 0.26 | 0.15 | 0.281 | 0.033 | 0.30 | 0.47 | 0.35 |
| 0.47 | 10 | 12 | 0.22 | 0.11 | 0.289 | 0.028 | 0.14 | 0.58 | 0.41 |
| 0.63 | 12 | 12 | 0.26 | 0.13 | 0.294 | 0.020 | 0.28 | 0.26 | 0.13 |
| 0.80 | 12 | 12 | 0.13 | 0.11 | 0.289 | 0.014 | 0.20 | 0.13 | 0.11 |
| 0.95 | 12 | 12 | 0.15 | 0.18 | 0.281 | 0.026 | 0.20 | 0.15 | 0.18 |
<!-- END table:table_chordwise_stations -->

*Tabla 2.22. Por estación, estaciones dentro de validez (RMS también sobre todas las estaciones). Procedencia: App. B.1.*

Donde la tabla es válida, la reconstrucción tiene un RMS de $\Delta C_p$ de <!-- BEGIN value:chordwise/valid/rms_up|.2f -->0.21<!-- END value:chordwise/valid/rms_up|.2f --> (superior) y <!-- BEGIN value:chordwise/valid/rms_lo|.2f -->0.14<!-- END value:chordwise/valid/rms_lo|.2f --> (inferior), localiza el centro de
presión con <!-- BEGIN value:chordwise/valid/xcp|.2f -->0.02<!-- END value:chordwise/valid/xcp|.2f --> de cuerda y el pico de succión con <!-- BEGIN value:chordwise/valid/cpmin|.2f -->0.24<!-- END value:chordwise/valid/cpmin|.2f --> en $C_p$; las estaciones exteriores son las mejores (RMS 0.13–0.15 en r/R 0.80 y 0.95),
las interiores las peores (0.22–0.26 superior en r/R 0.30–0.63). Incluyendo las estaciones en pérdida el RMS sube a <!-- BEGIN value:chordwise/all/rms_up|.2f -->0.32<!-- END value:chordwise/all/rms_up|.2f --> y <!-- BEGIN value:chordwise/all/rms_lo|.2f -->0.24<!-- END value:chordwise/all/rms_lo|.2f --> y
el error del pico de succión a <!-- BEGIN value:chordwise/all/cpmin|.2f -->0.55<!-- END value:chordwise/all/cpmin|.2f -->. El error crece con la velocidad de viento porque el ángulo de ataque del elemento también lo hace (de 2.3–3.7° a 5 m/s a
9.2–19.7° a 10 m/s, App. B.5).

**Salvedad: ángulo del elemento frente a ángulo de la sonda.** El ángulo de ataque del elemento del ALM está <!-- BEGIN value:probe/min_abs_deg|.1f -->1.4<!-- END value:probe/min_abs_deg|.1f -->–<!-- BEGIN value:probe/max_abs_deg|.1f -->8.9<!-- END value:probe/max_abs_deg|.1f -->° por debajo del ángulo leído por las sondas
de cinco orificios (§2.8.2). La reconstrucción usa el ángulo del elemento, de modo que una diferencia sistemática de ángulo de ese tamaño
desplazaría la forma de presión reconstruida; la diferencia se atribuye al flujo ascendente (upwash) inducido por la pala en la sonda, pero no existe
ningún ángulo de sonda corregido por upwash que lo dirima.

### 2.8.2 Ángulo de flujo de la sonda y momento de flapeo en la raíz

<!-- BEGIN table:table_probe -->
| case | r/R 0.34 | r/R 0.51 | r/R 0.67 | r/R 0.84 | r/R 0.91 | mean |
|---|---|---|---|---|---|---|
| H5 | -1.6 | -5.3 | -1.4 | -1.9 | -2.0 | -2.4 |
| H6 | -3.7 | -6.9 | -2.4 | -2.7 | -2.6 | -3.6 |
| H7 | -5.3 | -7.7 | -3.0 | -3.3 | -3.2 | -4.5 |
| H8 | -6.2 | -7.9 | -3.5 | -3.8 | -3.8 | -5.0 |
| H9 | -7.3 | -8.6 | -4.0 | -4.3 | -4.4 | -5.7 |
| H10 | -7.2 | -8.9 | -4.3 | -4.6 | -4.7 | -5.9 |
<!-- END table:table_probe -->

*Tabla 2.23. Ángulo de ataque del elemento ALM menos el ángulo de la sonda de cinco orificios en las cinco estaciones de sonda (grados; negativo: la sonda
lee más alto), secuencia H. Procedencia: App. B.1.*

El ángulo del elemento ALM está <!-- BEGIN value:probe/min_abs_deg|.1f -->1.4<!-- END value:probe/min_abs_deg|.1f -->–<!-- BEGIN value:probe/max_abs_deg|.1f -->8.9<!-- END value:probe/max_abs_deg|.1f -->° por debajo del ángulo de la sonda, con una diferencia media que crece de <!-- BEGIN value:probe/mean_abs_lo_deg|.1f -->2.5<!-- END value:probe/mean_abs_lo_deg|.1f -->° a 5 m/s a <!-- BEGIN value:probe/mean_abs_hi_deg|.1f -->5.9<!-- END value:probe/mean_abs_hi_deg|.1f -->° a 10 m/s, y
la estación r/R 0.51 lee de forma anómalamente alta en la medición a todas las velocidades. Las sondas están delante del borde de ataque y leen
el upwash de la pala, y el repositorio no contiene ninguna corrección de upwash, de modo que el ángulo de la sonda es un diagnóstico y **no una métrica de
validación**; la diferencia es una salvedad de §2.8.1 y de las afirmaciones del resumen del README. El momento de flapeo en la raíz de la pala 1 (App. B.6) está
siempre subpredicho (<!-- BEGIN value:rootflap/min_pct|.1f -->-13.1<!-- END value:rootflap/min_pct|.1f --> a <!-- BEGIN value:rootflap/max_pct|.1f -->-4.9<!-- END value:rootflap/max_pct|.1f --> %, <!-- BEGIN value:rootflap/within|d -->3<!-- END value:rootflap/within|d --> de <!-- BEGIN value:rootflap/n|d -->6<!-- END value:rootflap/n|d --> casos dentro del criterio) y es informativo: el radio del extensómetro es supuesto y el
momento simulado contiene solo cargas aerodinámicas.

## 2.9 Rango de validez y límites

### 2.9.1 Regímenes

El régimen de cada velocidad de viento es el estado del flujo (adherido, transicional, en pérdida) y la concordancia se establece por separado. El
ángulo de ataque máximo del elemento de la secuencia S es el diagnóstico del régimen: <!-- BEGIN value:alpha/regimes/stalled/s_max_lo_deg|.1f -->27.5<!-- END value:alpha/regimes/stalled/s_max_lo_deg|.1f -->–<!-- BEGIN value:alpha/regimes/stalled/s_max_hi_deg|.1f -->44.3<!-- END value:alpha/regimes/stalled/s_max_hi_deg|.1f -->° en el régimen en pérdida.

<!-- BEGIN table:table_validity -->
| U [m/s] | regime | max alpha S [deg] | S: dP / dQ / dT [%] | H: dP / dQ / dT [%] | S c_n in band | H c_n in band |
|---|---|---|---|---|---|---|
| 5 | attached; within criterion | 3.7 | -4.8 / -4.7 / -8.4 | -7.4 / -7.3 / -7.0 | 3/5 | 3/5 |
| 6 | attached; within criterion | 5.8 | -1.5 / -1.5 / +0.4 | -4.1 / -4.1 / +0.2 | 4/5 | 4/5 |
| 7 | attached; within criterion | 8.7 | -2.2 / -2.2 / +0.8 | -2.3 / -2.3 / +0.8 | 4/5 | 5/5 |
| 8 | transitional; partly within criterion: S P, S Q outside | 12.3 | -10.8 / -10.8 / -4.1 | -7.5 / -7.5 / -2.8 | 3/5 | 3/5 |
| 9 | transitional; partly within criterion: S P, S Q, H P, H Q outside | 15.7 | -15.5 / -15.5 / -6.5 | -14.6 / -14.6 / -7.5 | 2/5 | 2/5 |
| 10 | transitional; partly within criterion: S T, H T outside | 19.7 | -6.1 / -6.1 / -11.9 | -3.7 / -3.7 / -11.3 | 3/5 | 3/5 |
| 13 | stalled; outside criterion | 27.5 | -30.6 / -30.6 / -23.7 | - | 2/5 | - |
| 15 | stalled; outside criterion | 31.2 | -68.3 / -68.3 / -27.4 | - | 1/5 | - |
| 20 | stalled; outside criterion | 39.0 | -85.8 / -85.8 / -19.7 | - | 3/5 | - |
| 25 | stalled; outside criterion | 44.3 | -64.8 / -64.8 / -11.0 | - | 2/5 | - |
<!-- END table:table_validity -->

*Tabla 2.24. Tabla de regímenes: concordancia en potencia, torque y empuje de ambas secuencias (ALM) y número de estaciones cuyo $c_n$ está
dentro de la banda. Procedencia: App. B.1.*

### 2.9.2 Límites con números

| límite | evidencia a favor / en contra | dónde |
|---|---|---|
| Ángulo de ataque bajo (5 m/s, α ≤ 3.7°) | potencia −4.8 / −7.4 %, empuje −8.4 / −7.0 %, $c_n$ en r/R 0.30 y 0.63 por debajo de −10 % en S5 y H5: un déficit de sustentación uniforme de la polar S809 con α bajo | Tablas 2.10, B.13 |
| Región interior (r/R 0.30) | $c_n$ dentro de la banda en 1 de 12 casos; +9.8 a +15.7 % a 6–7 m/s, −10.6 a −42.5 % desde 8 m/s: efectos rotacionales no modelados; la ablación con aumento rotacional (App. B.7) mejora S8 en pérdida y sobrecarga la raíz en flujo adherido | Tabla B.13, App. B.7 |
| Punta de pala | $c_n$ en r/R 0.95 dentro de la banda en 12 de 12 casos adheridos y transicionales con $F_{C_l}$ (error absoluto medio 4.1 % a 5–7 m/s, 4.4 % a 8–10 m/s); +58.7 % a 25 m/s; $F_{C_l}$ es un factor fijo derivado para flujo adherido y para $\sigma=c/4$ | Tablas 2.12, 2.19, B.12 |
| Déficit en pérdida | el BEM (otros datos de entrada) también queda bajo, pero 11–27 pp más cerca en potencia: parte del déficit es específica del modelo acoplado a CFD y su causa no está aislada | Tabla 2.16, Fig. 2.7 |
| $C_p$ a lo largo de la cuerda | una comprobación de consistencia del estado del elemento, no una validación de la presión; utilizable para α ≤ 14° (54 de 60 estaciones en S y H 5–10 m/s) | §2.8.1 |
| ASM | igual al ALM en cargas (≤ 0.58 pp), sin presión propia; ninguna medición lo distingue del ALM | Tabla 2.14 |
| Ángulo de sonda, flapeo en la raíz | α del elemento 1.4–8.9° por debajo de la sonda, sin corregir por upwash; flapeo en la raíz −4.9 a −13.1 %, radio del extensómetro supuesto | §2.8.2 |
| Bloqueo del túnel de viento | no simulado (caja libre con contornos de deslizamiento); bloqueo aerodinámico del experimento < 2 % en velocidad; el sentido esperado es una carga simulada baja | Tabla 2.3 |
| Resolución numérica | una malla ($D/32$), un paso de tiempo (1 ms), $\varepsilon/c\approx0.9$–1.7; estudio de ε incompleto | §2.3.2, §2.7.1 |
| Incertidumbre experimental | estimada a partir de la repetibilidad, la ventana y una cota de bloqueo (Tabla 2.13); el error del ALM queda dentro de ella en 6 de 6 casos adheridos de potencia y en ninguno de los transicionales | §2.2.3, §2.4.3 |
| Realización única | una ejecución URANS determinista por celda | §2.3.3 |
| No simulado | guiñada, secuencias de pitch I/T/U/J, condiciones no estacionarias y de rotor estacionado, pérdida dinámica, torre y góndola | §2.1, §2.3 |

*Tabla 2.25. Límites del rango de validez que no se leen ya en la Tabla 2.24.*

### 2.9.3 Declaración de validez

El ALM y el ASM de turbinesFoam, con la definición de producción, **concuerdan con las mediciones de Phase VI dentro del criterio de ±10 %**
para la potencia y el empuje a 5–7 m/s en ambas secuencias (12 de 12 comparaciones independientes), para $c_n$ en r/R 0.80 y 0.95
en 5–10 m/s (12 de 12 cada una) y en r/R 0.47–0.63 en la mayor parte del rango adherido, y la forma de la presión reconstruida a lo largo de la cuerda
de las estaciones exteriores es coherente con las tomas (RMS 0.13–0.15) mientras el ángulo de ataque del elemento sea inferior a 14°. Esto es
consistencia tras una elección a posteriori de la configuración con los mismos datos, con una incertidumbre experimental solo parcialmente
cuantificada y con una sola malla. El modelo **no debe usarse cuantitativamente** en la estación de raíz, a 8–10 m/s (parcialmente dentro del
criterio) ni por encima de 10 m/s (fuera de él).

## Resumen

- Dentro de ±10 %: potencia y empuje en flujo adherido (5–7 m/s) y $c_n$ en las estaciones exteriores en 5–10 m/s; parcialmente dentro a 8–10
  m/s; fuera en pérdida y en la estación de raíz (Tablas 2.11, 2.24; §2.9.3).
- El resultado es consistencia tras una elección a posteriori de la configuración, con una malla, un paso de tiempo, una incertidumbre experimental
  solo parcialmente cuantificada (cota de bloqueo, repetibilidad) y el ancho de proyección ε como principal incertidumbre numérica; el ASM
  es equivalente al ALM en este rotor por construcción.
- Abierto: la causa del déficit en pérdida (§2.6.1), el posicionamiento frente a los cálculos publicados de Phase VI (§2.6.2) y las
  salvedades de $C_p$ a lo largo de la cuerda y del ángulo de sonda (§2.8).

Referencias utilizadas: cada clave entre corchetes está definida en [references.md](references.md).
