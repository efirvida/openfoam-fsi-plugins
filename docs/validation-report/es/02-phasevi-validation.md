# 2. Phase VI: el modelo frente al experimento NREL UAE (secuencias S y H)

**Pregunta y respuesta.** *Pregunta:* ¿reproduce turbinesFoam (modelo de línea actuadora ALM y modelo de superficie actuadora ASM,
definición de producción de la Sección 1) las cargas medidas del rotor Phase VI del NREL Unsteady Aerodynamics Experiment (UAE)
[Hand2001], y dónde deja de hacerlo? *Respuesta:* la potencia y el empuje concuerdan con la medición dentro del criterio de
ingeniería (±10 %) a 5–7 m/s (12 de 12 comparaciones independientes, error medio de potencia −3.7 %); concuerdan solo en parte a
8–10 m/s (potencia 3 de 6, empuje 4 de 6) y en absoluto en pérdida (errores de potencia de −31 a −86 %). El ASM es igual al ALM en
este rotor por construcción. Cuatro salvedades acompañan a cada número: la definición de producción se eligió tras comparar
variantes con estos mismos datos (§2.1); el experimento no tiene aquí una incertidumbre cuantificada (§2.2.3); la ejecución usa una
sola malla y un solo paso de tiempo, y el ancho de proyección ε es la principal incertidumbre numérica (§2.8); y la comparación de
la presión a lo largo de la cuerda es una comprobación de consistencia del estado del elemento, no una validación de la presión en
la superficie (§2.6). La procedencia de cada tabla y figura, los datos usados y los datos perdidos: App. B.

## 2.1 Pregunta y criterio de aceptación

La referencia es la campaña de túnel de viento de Phase VI [Hand2001], el banco de pruebas estándar para las cargas de pala de un
rotor bipala de regulación por pérdida. La comparación abarca la potencia medida en el eje, el torque en el eje, el empuje
aerodinámico, el momento flector de raíz en flapeo y, en cinco estaciones a lo largo de la envergadura, los coeficientes de fuerza
normal y tangencial integrados a partir de la presión, $c_n$, $c_t$, y el coeficiente de presión a lo largo de la cuerda. $c_n$ y
$c_t$ son los coeficientes de fuerza normal y tangencial a la línea de cuerda local, adimensionalizados con la presión dinámica
local de cada registro; $C_P$ y $C_T$ designan los coeficientes de potencia y de empuje del rotor.

**Criterio de aceptación.** Una carga *concuerda dentro del criterio* cuando su error relativo
$(\text{simulation}-\text{experiment})/\text{experiment}$ es, como máximo, del 10 % en valor absoluto; *parcialmente dentro* y
*fuera* se usan para conjuntos de comparaciones. Es un criterio de ingeniería, no una prueba estadística ni una incertidumbre
experimental. Se fijó en el protocolo de validación del proyecto el 12 de octubre de 2026, antes de las ejecuciones de las
definiciones de modelo comparadas en App. B.7, aunque ya se habían visto resultados de una plataforma anterior sobre el mismo rotor;
el protocolo lo justificó a partir de la dispersión de predicciones publicadas y de la exactitud esperable de un modelo de flujo
adherido, no a partir de la medición (App. B.1). El mismo protocolo admitía 15 % para el empuje y para la estación de raíz y no fijó
criterio para la estación más externa ni para 13–25 m/s; este informe aplica ±10 % de manera uniforme, que es la opción más estricta.

**La configuración se seleccionó con estos datos.** La definición de producción que aquí se compara es el punto final de una
iteración frente a las mismas mediciones: la referencia de pitch, la polar (una polar solo de resistencia de presión se sustituyó
por una polar de resistencia total tras comparar variantes), la corrección de punta de Dag–Sørensen (D&S) y la corrección de punta
cercana $F_{C_l}$ se introdujeron cada una después de ver su efecto en las secuencias S y H (§2.8, App. B.7). Los coeficientes de
$F_{C_l}$ proceden de la tabla de la literatura [Trigaux2024] y no se ajustaron, pero su adopción se motivó por la sobrecarga de
$c_n$ en la punta observada en este conjunto de datos. Lo que sigue es, por tanto, **consistencia con las mediciones tras una
elección a posteriori de la configuración, no una predicción a ciegas**. Las secuencias S y H no son pruebas independientes (mismo
rotor, mismo túnel, una pala con y sin sondas), y la selección no usó solo S. Los datos que no se usaron para ninguna selección y
servirían de conjunto reservado (hold-out) son las secuencias de pitch (I, T, U, J), las secuencias de guiñada y las turbinas IEA
(Sección 3).

**Cuántas comparaciones independientes.** Las comparaciones de carga independientes son la potencia y el empuje en cada velocidad
del viento y secuencia: a 5–7 m/s, 3 velocidades × 2 secuencias × 2 magnitudes = 12. El torque se deriva de la potencia con la
velocidad de rotor medida ($Q=P/\Omega$) y tiene el mismo error relativo, por lo que se declara una vez aquí y no se cuenta; el ALM
y el ASM son dos ejecuciones de una misma formulación (§2.4.3) y tampoco son independientes. Los borradores anteriores contaban 18
comparaciones por modelo al incluir el torque.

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

Los puntos simulados son S a 5, 6, 7, 8, 9, 10, 13, 15, 20 y 25 m/s y H a 5–10 m/s, con la velocidad de rotor medida de cada
registro y la densidad del aire de cada registro (App. B.3 enumera velocidad, relación de velocidad de punta TSR, densidad y cargas
medidas). Las dos secuencias difieren en el propio experimento hasta 5.0 % en potencia a la misma velocidad del viento:

<!-- BEGIN table:table_sequence_spread -->
| U [m/s] | S - H, ROTPOW [%] | S - H, LSSTQCOR [%] | S - H, EAEROTH [%] |
|---|---|---|---|
| 5 | -1.3 | -1.3 | +3.1 |
| 6 | -1.2 | -1.2 | +1.2 |
| 7 | +1.4 | +1.4 | +1.5 |
| 8 | +5.0 | +5.0 | +2.5 |
| 9 | +2.3 | +2.4 | +0.2 |
| 10 | +3.8 | +3.8 | +1.9 |
<!-- END table:table_sequence_spread -->

*Tabla 2.3. Diferencia S − H de las cargas medidas a las velocidades del viento comunes, en porcentaje. Procedencia: App. B.1.*

La diferencia entre las dos configuraciones de pala es el único indicador de reproducibilidad del ensayo que se conserva aquí. No
es una incertidumbre experimental (§2.2.3), pero con 5.0 % en potencia es la mitad de la banda de aceptación.

### 2.2.3 Incertidumbre de la medición y qué limita la comparación

- **No se dispone de una incertidumbre combinada de las magnitudes comparadas.** El informe del ensayo [Hand2001] documenta los
  instrumentos pero, en las partes consultadas, no da incertidumbre para la potencia en el eje, el torque, el empuje ni los
  coeficientes de presión integrados. Lo que sí declara: el pitch de la pala se controla dentro de ±0.1°; los anemómetros sónicos
  aguas arriba del rotor, que se usaron al principio para fijar la velocidad del túnel (más tarde se fijó a partir de la presión
  dinámica medida y la densidad del aire), tienen una exactitud de ±1 % o ±0.05 m/s; y el bloqueo del túnel, estimado con un método
  adaptado de la teoría de túnel para hélices de Glauert para operación sin guiñada, es inferior al 2 % en todas las condiciones e
  inferior al 1 % en la mayoría. Como orden de magnitud, un error de 1 % en la velocidad del viento corresponde a hasta cerca de
  3 % en potencia si la potencia escala como $U^3$; no es una incertidumbre calculada. Cuantificar la repetibilidad y la
  sensibilidad a la ventana de promediado y al bloqueo requiere los archivos brutos de 30 s y no formó parte de los datos usados
  aquí (punto de la brecha de publicación).
- **Dispersión entre registros.** Cada punto experimental es la media de un registro de 30 s (unas 36 revoluciones del rotor a
  72 rpm). Las tablas conservadas contienen un registro con guiñada de 0° por velocidad del viento, de modo que no puede darse la
  dispersión entre registros. El procedimiento de ensayo enmarcó cada conjunto de puntos con guiñada entre dos registros con guiñada
  de 0° cuyas estadísticas se compararon con niveles de tolerancia que las partes consultadas no declaran; los segundos registros no
  se aprovecharon aquí.
- **No estacionariedad en pérdida.** En los regímenes transicional y en pérdida el flujo medido está separado y es no estacionario
  (la pérdida dinámica es el fenómeno que el experimento se diseñó para estudiar [Hand2001]); la medición es una media temporal de
  ese flujo, la simulación una media temporal URANS con una polar cuasi-estacionaria y sin modelo de pérdida dinámica. Las tablas de
  carga conservadas no incluyen desviación estándar; las barras de error de las tomas de presión de §2.6 son la única dispersión
  entre registros que se muestra.
- **Bloqueo del túnel: sentido del efecto.** El bloqueo eleva el flujo efectivo en el rotor por encima del valor de corriente libre,
  de modo que las cargas medidas son mayores que las que daría un cálculo en corriente libre; por tanto se espera que una
  simulación en caja libre quede baja. El signo coincide con la subpredicción media a 5–7 m/s (−3.7 % en potencia, §2.4); no se
  simuló la magnitud. La relación geométrica de áreas rotor–sección de ensayo es 8.9 %, que no es el bloqueo aerodinámico (inferior
  al 2 % en velocidad, arriba). Una simulación del túnel es un punto de la brecha de publicación.
- **Torre y góndola.** El experimento tiene torre y góndola, con el rotor a barlovento de ambas; la simulación no tiene ninguna.

### 2.2.4 Cómo se hace la comparación

Las definiciones fijas del script de comparación son: presión dinámica $q=\tfrac12\rho A U^2$ con $A=\pi R^2$; torque
$Q=c_t\,q\,R$; potencia $P=C_P\,q\,U$ con $C_P=c_t\,\mathrm{TSR}$; empuje $T=$ suma sobre las palas del coeficiente de resistencia
de la pala por $q$ (solo la pala, sin el cubo); densidad a partir de la presión barométrica y la temperatura de cada registro
experimental (gas ideal); error $=(\text{simulation}-\text{experiment})/\text{experiment}$. TSR es $\Omega R/U$ con la velocidad
de rotor medida. El $c_n$ seccional de la simulación es el valor del elemento en la estación medida, interpolado a lo largo de la
envergadura.

## 2.3 Montaje numérico

### 2.3.1 Definición de producción

Los elementos del modelo de pala son 84 por pala (espaciado nominal 0.05 m). La sustentación y la resistencia proceden de la polar
S809 de OSU tabulada a $Re=10^6$ con resistencia total y de secciones cilíndricas en la raíz. La **polar se reescala con el número
de Reynolds del elemento**: una tabla de un solo $Re$ con un $Re$ de referencia declarado se corrige en cada paso, la resistencia
con el cociente de $(\ln Re-0.407)^{-2.64}$ en el $Re$ de referencia y en el del elemento, la sustentación con
$K=(Re/Re_\mathrm{ref})^n$ con $n$ = `liftReCorrExp`. El caso de producción fija $n=0$, que desactiva solo la corrección de la
sustentación; el reescalado de la resistencia sigue activo (Tabla 2.4). La pérdida dinámica [LeishmanBeddoes1989] y el aumento
rotacional [DuSelig1998; ChaviaropoulosHansen2000] están disponibles pero **desactivados**. El pitch de 3° se aplica en la cuerda de
punta, según lo define el experimento [Hand2001]. La raíz se trata con un factor de pérdida en el cubo de Glauert (radio de raíz de
la pala 0.5083 m), la punta con la corrección de velocidad inducida D&S [DagSorensen2020] (factor de punta de Glauert desactivado) y
la corrección de curvatura virtual de punta cercana de Trigaux $F_{C_l}$ [Trigaux2024] (núcleo 3-D, tabla para $\sigma=c/4$, sin
coeficiente ajustado). La velocidad se muestrea en el punto del elemento (ALM) o se promedia sobre los puntos medios de cinco
franjas de cuerda (ASM). Las fuerzas se proyectan con una gaussiana de ancho $\varepsilon$:

- elemento ALM: $\varepsilon=\max\{2\,m_f\sqrt[3]{V},\;\max(0.25\,c,\;C_d\,c/2)\}$ con $V$ el volumen de la celda que contiene el
  elemento y $m_f$ el factor de malla (1 en producción), de modo que en esta malla $\varepsilon=2h=0.629$ m en toda la pala;
- elemento ASM: $\varepsilon=2\,m_f\sqrt[3]{V}$, el mismo valor; el ASM [YangSotiropoulos2018; Massie2019] distribuye la carga de
  cada elemento de manera uniforme en cinco franjas de cuerda y no lleva presión propia resuelta a lo largo de la cuerda.

### 2.3.2 Malla, condiciones de contorno, esquemas y bucle del solver

<!-- BEGIN table:table_setup -->
| item | value |
|---|---|
| background mesh cells (coarse, D/32) | 6,674,304 |
| mesh type and quality | hexahedral blockMesh; max aspect ratio 9.26; max non-orthogonality 0 |
| domain extent [D] | x -5.0..15.0, y -4.0..4.0, z about the hub -2.5..2.5 |
| time step deltaT [s] | 0.001 |
| adjustTimeStep | off |
| rotor speed [rpm] | 71.87 |
| steps per revolution | 835 |
| blade-tip travel per step [m] | 0.0378 |
| end time [s] / revolutions | 16.697 / 20.00 |
| averaging window [revolutions] | 12..20 (8 revolutions) |
| turbulence model | kOmegaSST (RAS) |
| boundary conditions U, k, omega, nut | inlet fixedValue; outlet inletOutlet; bottom, top, sideMinus, sidePlus symmetryPlane |
| boundary conditions p | inlet zeroGradient; outlet fixedValue; bottom, top, sideMinus, sidePlus symmetryPlane |
| tunnel walls and ground | not represented: all lateral boundaries are symmetryPlane |
| inlet k [m2/s2] / omega [1/s] | 0.0018375 / 0.11115868 |
| inlet turbulence intensity [%] (derived) | 0.50 |
| inlet turbulence length scale [m] (derived) | 0.70 |
| time scheme | backward |
| convection U | bounded Gauss linearUpwind grad(U) |
| convection k, omega | bounded Gauss upwind |
| pressure solver | GAMG, tolerance 1e-7, relTol 0.05 (final pass 1e-8, relTol 0) |
| U, k, omega solver | smoothSolver symGaussSeidel, tolerance 1e-7, relTol 0.05 |
| PIMPLE loop | nOuterCorrectors 1, nCorrectors 2, nNonOrthogonalCorrectors 0, momentumPredictor yes |
| equation relaxation | U 0.9, k 0.7, omega 0.7 |
| blade_dz [m] | 0.05 |
| pitch reference | tip |
| nacelle | off |
| OpenFOAM | v2506 |
| tower model | none |
| elements per blade | 84 |
| hub radius [m] | 0.5083 |
| tip-speed ratio (S 7 m/s) | 5.407 |
| dynamic stall | off |
| rotational augmentation | off |
| tip correction | DagSorensen (on) |
| near-tip correction | TrigauxVirtualCamber (on) |
| Glauert tip / root factor | tip off, root on |
| polar Reynolds-number rescaling | drag rescaled from the declared Re 1e6; lift Re exponent 0 (lift not rescaled) |
| projection width eps | 2 cbrt(V) meshFactor with meshFactor 1 (eps = 2 h) |
<!-- END table:table_setup -->

*Tabla 2.4. Montaje numérico del caso de producción (S, 7 m/s; los demás casos solo cambian la velocidad del viento, la TSR y la
secuencia). Valores leídos de los archivos del caso. Procedencia: App. B.1, B.3.*

Tres consecuencias importan para la interpretación. (i) **Una malla y un paso de tiempo.** La malla gruesa ($D/32$,
$h=0.3143$ m) es el único nivel de la matriz de producción; la punta avanza 0.038 m por paso ($0.12\,h$) y una revolución toma 835
pasos; no existe estudio de malla ni de paso de tiempo para esta definición. (ii) **El dominio no es el túnel.** Todos los
contornos laterales son planos de deslizamiento a $\pm4D$ por $\pm2.5D$ alrededor del buje (la sección de ensayo es de 2.4 $D$ ×
3.6 $D$), el flujo de entrada es uniforme con un bajo nivel de turbulencia (intensidad 0.50 %, escala de longitud 0.70 m, derivada
de los $k$ y $\omega$ impuestos), y no se modelan ni torre ni góndola. (iii) **La proyección es ancha en comparación con la pala.**

<!-- BEGIN table:table_stations -->
| r/R | r [m] | chord [m] | element twist [deg] | chord / cell size h (h = D/32 = 0.3143 m) | projection width eps [m] | eps / c | ASM strip width c/5 over h |
|---|---|---|---|---|---|---|---|
| 0.30 | 1.509 | 0.711 | -19.15 | 2.26 | 0.629 | 0.88 | 0.45 |
| 0.47 | 2.364 | 0.625 | -9.41 | 1.99 | 0.629 | 1.01 | 0.40 |
| 0.63 | 3.168 | 0.544 | -5.98 | 1.73 | 0.629 | 1.16 | 0.35 |
| 0.80 | 4.023 | 0.457 | -4.43 | 1.45 | 0.629 | 1.38 | 0.29 |
| 0.95 | 4.778 | 0.381 | -3.35 | 1.21 | 0.629 | 1.65 | 0.24 |
<!-- END table:table_stations -->

*Tabla 2.5. Geometría de la pala en las cinco estaciones, tamaño de celda $h$, ancho de proyección $\varepsilon$ y cuerda $c$
(interpolada a partir de los 84 elementos del caso de producción). Procedencia: App. B.1.*

La cuerda abarca 1.2–2.3 celdas y la razón $\varepsilon/c$ está entre 0.88 (r/R 0.30) y 1.65 (r/R 0.95), de modo que
$\varepsilon\gtrsim c$ en toda la pala. La pauta $\varepsilon/c\ge0.25$ [Jha2014] es una cota inferior y se cumple con gran margen.
Para el ASM las cinco franjas tienen 0.24–0.45 $h$ de ancho: la distribución por franjas es de sub-malla, y el ASM prueba el
muestreo promediado en la cuerda y el desplazamiento de la carga, no una carga superficial resuelta a lo largo de la cuerda.

### 2.3.3 Matriz, ventana de promediado y su convergencia

La matriz de producción es de 16 casos × 2 modelos = 32 ejecuciones: la secuencia S a 5, 6, 7, 8, 9, 10, 13, 15, 20, 25 m/s y la
secuencia H a 5–10 m/s, cada una de 20 revoluciones, promediadas sobre las **revoluciones 12–20** (8 revoluciones) tras descartar
las primeras 12. Una ejecución se considera asentada cuando la dispersión de las medias por revolución de los coeficientes de
potencia y de resistencia sobre la ventana, (máx − mín)/media, es inferior a 1 %; la bandera no se activa en ninguna de las 16
ejecuciones ALM ni de las 16 ASM, y la mayor dispersión del $C_P$ medio por revolución en las 16 ejecuciones ALM es 0.13 % (Tabla
2.8). La ventana anterior de las revoluciones 4–12 activó la bandera en S5, S6, H5 y H6, y el cambio a la ventana de producción
mueve el error de potencia de todos los casos en 0.3–1.7 pp, los casos marcados en −1.0 a −1.7 pp:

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

*Tabla 2.6. Error de potencia y de empuje con la ventana de promediado anterior y con la de producción. Procedencia: App. B.1.*

El argumento de que 12–20 basta es: el criterio (1 %) es una décima parte de la banda de aceptación; la dispersión de producción
(0.13 %) queda por debajo de él en un orden de magnitud y por debajo de los 0.3–1.7 pp que produjo el cambio de ventana; y los casos
cuya potencia más se movió con la ventana son exactamente los que se habían marcado antes. Esto acota la deriva **dentro** de la
ventana, no la distancia a la asíntota; si la aproximación es monótona y desacelerada, el desfase restante es del orden de la
dispersión o menor, pero no se conserva ninguna ejecución más larga que lo demuestre. Las historias temporales por revolución se
perdieron con los directorios de ejecución sustituidos (App. B.2), por lo que la elección de 12 como descarte no puede reexaminarse
a partir de las historias.

## 2.4 Cargas integradas: potencia y empuje

### 2.4.1 Cargas frente a la velocidad del viento

![Potencia y empuje frente a la velocidad del viento](../figures/phasevi/fig_performance_vs_speed.png)

*Figura 2.1. Potencia y empuje del ALM y del ASM frente al experimento (filas 1 y 3) y sus errores (filas 2 y 4; banda gris: ±10 %),
secuencias S (izquierda) y H (derecha). Verde: adherido, 5–7 m/s; ámbar: transicional, 8–10 m/s; rojo: en pérdida, ≥ 13 m/s. La
línea punteada es la curva S medida completa, la línea gris el resultado del BEM de AeroDyn con otras entradas de pala (§2.7).
Conclusión: la simulación sigue a la medición dentro de la banda hasta 7 m/s, sale de ella a 8–9 m/s (potencia) y a 10 m/s
(empuje), y en pérdida la potencia simulada cae a 1.2–6.9 kW mientras la potencia medida se mantiene entre 8 y 11 kW. Procedencia:
App. B.1.*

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

*Tabla 2.7. Potencia (kW) y empuje de pala (N), experimento y ALM, con el error en porcentaje (`*`: fuera de ±10 %). El torque tiene
el mismo error relativo que la potencia y el ASM difiere del ALM en menos de 0.5 pp (Tabla 2.10); ambos están en App. B.4.
Procedencia: App. B.1.*

<!-- BEGIN table:table_totals -->
| group | cases | power | thrust | c_n r/R 0.30 | c_n r/R 0.47 | c_n r/R 0.63 | c_n r/R 0.80 | c_n r/R 0.95 | drift flag raised | max C_P spread per revolution [%] |
|---|---|---|---|---|---|---|---|---|---|---|
| S+H 5-7 (attached) | 6 | 6/6 | 6/6 | 1/6 | 6/6 | 4/6 | 6/6 | 6/6 | 0/6 | 0.13 |
| S+H 8-10 (transitional) | 6 | 3/6 | 4/6 | 0/6 | 0/6 | 4/6 | 6/6 | 6/6 | 0/6 | 0.01 |
| S+H 5-10 | 12 | 9/12 | 10/12 | 1/12 | 6/12 | 8/12 | 12/12 | 12/12 | 0/12 | 0.13 |
| S 13-25 (stalled) | 4 | 0/4 | 0/4 | 0/4 | 1/4 | 1/4 | 3/4 | 3/4 | 0/4 | 0.01 |
<!-- END table:table_totals -->

*Tabla 2.8. Casos dentro de ±10 %, ALM, por régimen (S y H juntos; el torque no se cuenta por separado, §2.1). Las dos últimas
columnas dan el número de ejecuciones cuya dispersión por revolución supera 1 % y la mayor dispersión por revolución de $C_P$ en el
grupo. La comprobación cruzada con la herramienta de resumen del proyecto está en App. B.4.*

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
| 13-25 m/s (stalled) | dP | 4 | -62.4 | 62.4 | 85.8 |
| 13-25 m/s (stalled) | dT | 4 | -20.5 | 20.5 | 27.4 |
| 13-25 m/s (stalled) | dc_n 0.30 | 4 | -46.4 | 46.4 | 57.0 |
| 13-25 m/s (stalled) | dc_n 0.47 | 4 | -15.4 | 15.4 | 28.6 |
| 13-25 m/s (stalled) | dc_n 0.63 | 4 | -12.9 | 18.3 | 30.0 |
| 13-25 m/s (stalled) | dc_n 0.80 | 4 | -8.3 | 11.2 | 20.3 |
| 13-25 m/s (stalled) | dc_n 0.95 | 4 | +17.1 | 17.1 | 58.7 |
<!-- END table:table_error_stats -->

*Tabla 2.9. Error medio con signo, error medio absoluto y error absoluto máximo por régimen, ALM, S y H juntos (solo S en pérdida).
Las filas del ASM y las del torque están en App. B.4.*

### 2.4.2 Lectura de los resultados

- **Adherido, 5–7 m/s.** Los seis casos (S5, S6, S7, H5, H6, H7) están dentro del criterio en potencia y empuje: 12 de 12
  comparaciones independientes. El error medio de potencia es −3.7 % (máximo 7.4 %, H5) y el error medio de empuje −2.2 % (máximo
  8.4 %, S5). H7 es el mejor caso (potencia −2.3 %, empuje +0.8 %, las cinco estaciones dentro de la banda). El modelo subpredice la
  potencia en todo el rango adherido, con el signo esperable del bloqueo no simulado (§2.2.3) pero sin atribuirse a él.
- **Transicional, 8–10 m/s.** El error medio de potencia crece a −9.7 % (máximo −15.5 %, S9) y el error medio de empuje a −7.4 %
  (máximo −11.9 %, S10). S8 (−10.8 %) queda 0.8 pp fuera de la banda, S9 y H9 (−15.5, −14.6 %) bien fuera; a 10 m/s la potencia
  vuelve a estar dentro (−6.1, −3.7 %) mientras que el empuje no (−11.9, −11.3 %). La concordancia de la potencia a 10 m/s no es
  evidencia de una carga correcta: las estaciones internas están muy subcargadas allí (§2.5). La potencia S medida alcanza su pico
  a 9 m/s (10.38 kW) y luego decrece ligeramente, mientras que la potencia simulada sigue creciendo hasta 10 m/s (8.77 → 9.51 kW).
- **En pérdida, 13–25 m/s.** Los errores de potencia son −30.6, −68.3, −85.8 y −64.8 % y los de empuje −23.7, −27.4, −19.7 y
  −11.0 %; ningún caso en pérdida está dentro del criterio. El experimento mantiene su potencia entre 7.97 y 11.26 kW de 9 a
  25 m/s con un mínimo a 17 m/s (App. B.4), mientras que el rotor simulado pierde la mayor parte de su torque.

### 2.4.3 ALM y ASM

<!-- BEGIN table:table_asm_equivalence -->
| quantity | largest ASM - ALM difference [pp] | case |
|---|---|---|
| power dP | 0.42 | S25 |
| thrust dT | 0.46 | S25 |
| c_n (any station) | 0.58 | S10 r/R 0.30 |
<!-- END table:table_asm_equivalence -->

*Tabla 2.10. Mayor diferencia absoluta ASM − ALM sobre las 16 celdas, en puntos porcentuales del error; valores por caso en
App. B.4.*

El ASM reproduce las cargas del ALM dentro de estas diferencias. Es el resultado esperable de la formulación y no una confirmación
independiente: el ASM usa la misma cadena de elemento (polar, correcciones, efectos de extremo) y el mismo muestreo promediado en
la cuerda, y el reparto uniforme de la carga en cinco franjas cuyo ancho es 0.24–0.45 $h$ es, tras el suavizado del núcleo con
$\varepsilon=2h$, equivalente a una carga lineal. El ASM está **implementado y es equivalente al ALM en Phase VI por construcción;
ninguna medición aquí distingue ambos.** Toda afirmación sobre el ALM en esta sección vale para el ASM dentro de estas
diferencias. El único lugar donde se separan es la deposición opcional a lo largo de la cuerda del App. B.5, que no forma parte de
la definición de producción.

## 2.5 Cargas a lo largo de la envergadura: $c_n$ en las cinco estaciones

![c_n a lo largo de la envergadura, secuencia S](../figures/phasevi/fig_spanwise_cn_S.png)

*Figura 2.2. $c_n$ a lo largo de la pala, secuencia S, 5–10 m/s, ALM y ASM frente a la medición (gris: ±10 % de la medición).
Conclusión: las estaciones externas se mantienen sobre la medición a todas las velocidades mientras que las estaciones internas se
separan de ella al aumentar la velocidad. La secuencia H está en App. B.4.*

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

*Tabla 2.11. Error del $c_n$ del ALM en porcentaje, $c_n$ medido entre corchetes (`*`: fuera de ±10 %); los valores del ASM difieren
en 0.58 pp como máximo (Tabla 2.10). Procedencia: App. B.1.*

![Mapa de calor del error de c_n](../figures/phasevi/fig_spanwise_cn_error_heatmap.png)

*Figura 2.3. Error de $c_n$ del ALM (izquierda) y diferencia ASM − ALM (derecha), 5–10 m/s. Conclusión: los errores fuera de la banda
se concentran en r/R 0.30–0.63 y crecen con la velocidad del viento, y la diferencia ASM − ALM es inferior a 0.6 pp en todas partes.*

Entre 5 y 10 m/s (Tablas 2.8, B.8):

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

El coeficiente tangencial $c_t$ es la diferencia de dos proyecciones grandes y es cercano a cero donde el flujo se separa, de modo
que un error porcentual carece de sentido allí; se muestra por completitud en términos absolutos en App. B.4 y no es un criterio.
A 5–7 m/s se reproduce con una diferencia de 0.013 en valor absoluto en todas las estaciones.

### 2.5.1 Pérdida (stall)

![c_n a lo largo de la envergadura en pérdida](../figures/phasevi/fig_spanwise_cn_S_stall.png)

*Figura 2.4. $c_n$ a lo largo de la pala en el régimen en pérdida, secuencia S. Conclusión: solo las estaciones más externas
mantienen una carga cercana a la medida; r/R 0.30 queda subcargada en 33–57 % a toda velocidad en pérdida.*

<!-- BEGIN table:table_stall -->
| case | dP ALM [%] | dT ALM [%] | dc_n 0.30 [%] | dc_n 0.47 [%] | dc_n 0.63 [%] | dc_n 0.80 [%] | dc_n 0.95 [%] |
|---|---|---|---|---|---|---|---|
| S13 | -30.6 | -23.7 | -57.0 | -28.6 | -30.0 | -9.4 | +2.3 |
| S15 | -68.3 | -27.4 | -53.4 | -20.6 | -29.3 | -20.3 | +0.5 |
| S20 | -85.8 | -19.7 | -42.8 | -10.3 | -3.0 | -9.4 | +6.8 |
| S25 | -64.8 | -11.0 | -32.6 | -2.3 | +10.7 | +5.7 | +58.7 |
<!-- END table:table_stall -->

*Tabla 2.12. Casos en pérdida: errores de potencia y empuje del ALM y errores de $c_n$ en las cinco estaciones (porcentaje).
Procedencia: App. B.1.*

La estación de punta se mantiene cerca de la medición a 13–20 m/s (+0.5 a +6.8 %) y r/R 0.80 está en −9.4, −20.3 y −9.4 % (S13,
S15, S20), mientras que las estaciones internas están subcargadas en 53–57 % (r/R 0.30), 21–29 % (r/R 0.47) y 29–30 % (r/R 0.63) a
13–15 m/s, lo que explica el déficit de potencia; a 25 m/s la punta se excede (+58.7 %).

## 2.6 Presión a lo largo de la cuerda: una comprobación de consistencia del estado del elemento

Ni el ALM ni el ASM resuelven la presión en la superficie de la pala: ambos aplican una fuerza al flujo y devuelven la carga del
elemento. El $C_p$ a lo largo de la cuerda se **reconstruye** por tanto en el posprocesado: la tabla de presión viscosa–no viscosa de
la S809 (XFOIL, $Re=10^6$) se interpola en el ángulo de ataque del elemento del ALM y se escala al $c_n$ del elemento, y se compara
con las 22 tomas de cada estación. La concordancia es el producto del error de $c_n$ (§2.5) y de la fidelidad de la forma de la
tabla 2-D, por lo que mide cuán bien el estado del elemento (ángulo de ataque, $c_n$) representa la carga medida; **no es una
validación de una presión de CFD** y se mantiene fuera del enunciado principal de validez. La tabla es válida para ángulos de
ataque de hasta 14°; las estaciones por encima de ese valor se marcan y se excluyen de las estadísticas dentro de validez.

![Cp a lo largo de la cuerda en S7](../figures/phasevi/fig_chordwise_S7.png)

*Figura 2.5. $C_p$ a lo largo de la cuerda, S 7 m/s, cinco estaciones: tomas (marcadores con la desviación estándar del registro) y
la reconstrucción escalada con α (líneas). Conclusión: a 7 m/s la reconstrucción sigue la forma medida en todas las estaciones, con
un RMS del caso de 0.20 (extradós) y 0.13 (intradós) y un error del centro de presión de 0.01 cuerdas. Otros casos en App. B.5.*

![Cp a lo largo de la cuerda en S10](../figures/phasevi/fig_chordwise_S10.png)

*Figura 2.6. S 10 m/s. Conclusión: las tres estaciones externas aún se reproducen, las dos estaciones internas (α = 19.7° y 16.9°)
están separadas y la reconstrucción falla allí (RMS del caso 0.96 extradós, 0.73 intradós sobre todas las estaciones; 0.34 y 0.20
sobre las tres estaciones dentro de validez).*

<!-- BEGIN table:table_chordwise_pooled -->
| selection | runs | stations | RMS up | RMS lo | \|xcp err\| | \|cpmin err\| |
|---|---|---|---|---|---|---|
| all stations | 12 | 60 | 0.32 | 0.24 | 0.03 | 0.55 |
| stations inside the attached validity | 12 | 54 | 0.21 | 0.14 | 0.02 | 0.24 |
<!-- END table:table_chordwise_pooled -->

*Tabla 2.13. Agrupado sobre las 12 ejecuciones: RMS de $\Delta C_p$ en las tomas (extradós, intradós), error absoluto del centro de
presión $x_{cp}/c$ y del pico de succión. Las estadísticas por caso y la tabla de ángulos de ataque están en App. B.5.*

<!-- BEGIN table:table_chordwise_stations -->
| r/R | valid | of | RMS up | RMS lo | x_cp/c exp | \|xcp err\| | \|cpmin err\| | RMS up (all) | RMS lo (all) |
|---|---|---|---|---|---|---|---|---|---|
| 0.30 | 8 | 12 | 0.26 | 0.15 | 0.281 | 0.033 | 0.30 | 0.47 | 0.35 |
| 0.47 | 10 | 12 | 0.22 | 0.11 | 0.289 | 0.028 | 0.14 | 0.58 | 0.41 |
| 0.63 | 12 | 12 | 0.26 | 0.13 | 0.294 | 0.020 | 0.28 | 0.26 | 0.13 |
| 0.80 | 12 | 12 | 0.13 | 0.11 | 0.289 | 0.014 | 0.20 | 0.13 | 0.11 |
| 0.95 | 12 | 12 | 0.15 | 0.18 | 0.281 | 0.026 | 0.20 | 0.15 | 0.18 |
<!-- END table:table_chordwise_stations -->

*Tabla 2.14. Por estación, estaciones dentro de validez (RMS también sobre todas las estaciones). Procedencia: App. B.1.*

Donde la tabla es válida, la reconstrucción tiene un RMS de $\Delta C_p$ de 0.21 (extradós) y 0.14 (intradós), ubica el centro de
presión con 0.02 cuerdas y el pico de succión con 0.24 en $C_p$; las estaciones externas son las mejores (RMS 0.13–0.15 en r/R 0.80
y 0.95), las internas las peores (0.22–0.26 en el extradós en r/R 0.30–0.63). Incluyendo las estaciones en pérdida el RMS sube a
0.32 y 0.24 y el error del pico de succión a 0.55. El error crece con la velocidad del viento porque lo hace el ángulo de ataque
del elemento (de 2.3–3.7° a 5 m/s a 9.2–19.7° a 10 m/s, App. B.5).

**Advertencia: ángulo del elemento frente al ángulo de la sonda.** El ángulo de ataque del elemento del ALM está 1.4–8.9° por debajo
del ángulo leído por las sondas de cinco orificios (§2.9). La reconstrucción usa el ángulo del elemento, de modo que una diferencia
sistemática de ángulo del tamaño mostrado en la Tabla 2.19 desplazaría la forma de presión reconstruida; la diferencia se atribuye
al upwash inducido por la pala en la sonda, pero no existe un ángulo de sonda corregido por upwash que lo resuelva.

## 2.7 Contexto: BEM de AeroDyn y cálculos publicados de Phase VI

### 2.7.1 El BEM de AeroDyn de OpenFAST

Como referencia de código contra código, los mismos puntos de operación se ejecutaron con el modelo de cantidad de movimiento del
elemento de pala (BEM) de AeroDyn de OpenFAST (BEM estacionario, `Wake_Mod = 1` [OpenFAST-AD]) y los datos de perfil de la S809.
**El BEM no usa las entradas de la definición de producción:** se ejecutó con un conjunto de entradas de pala anterior (geometría de
referencia de pitch en la punta, factor de punta de Glauert activado, sin corrección de punta cercana), de modo que la comparación
indica lo que logra un modelo de ingeniería estacionario con los mismos datos de perfil, no lo que daría la definición de
producción como BEM.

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

*Tabla 2.15. Error de potencia y de empuje del BEM y del ALM frente a la secuencia S a las velocidades de la matriz, y la diferencia
ALM − BEM en puntos porcentuales (positiva: el ALM está más cerca de la medición desde arriba; negativa: el ALM está más lejos por
debajo). El BEM a las 21 velocidades de S está en App. B.4. Procedencia: App. B.1.*

El ALM es comparable al BEM en el rango adherido (potencia −4.8, −1.5, −2.2 % frente a −7.4, −3.5, −2.8 % a 5, 6, 7 m/s). Es
**peor** que el BEM en el rango transicional (potencia 1.7–4.4 pp, empuje 2.5–4.0 pp por debajo de él a 8–10 m/s) y **peor en
pérdida en 10.8 a 26.9 pp en potencia** (−30.6 frente a −19.8 % a 13 m/s, −68.3 frente a −46.6 % a 15 m/s, −85.8 frente a −67.3 %
a 20 m/s, −64.8 frente a −37.9 % a 25 m/s) y en 5.6–21.4 pp en empuje. El déficit en pérdida **no** es, por tanto, simplemente una
limitación de la polar 2-D que comparte el BEM: parte es común a ambos modelos (el BEM también subpredice la potencia en pérdida en
20–67 %), pero 11–27 pp adicionales son propios del modelo acoplado a CFD y no se aíslan aquí. Candidatos, ninguno probado en
pérdida: la corrección de punta cercana, que es un factor fijo derivado para flujo adherido y reduce la potencia en pérdida en unos
7–14 pp (App. B.7); el tratamiento de la raíz; el ancho de proyección y el muestreo de velocidad; la predicción de la separación
por URANS; y el aumento rotacional ausente. Las entradas del BEM difieren de las del ALM, lo que limita lo que la comparación puede
mostrar.

### 2.7.2 Cálculos publicados de Phase VI

| trabajo | método y caso | resultado reportado | relación con este informe |
|---|---|---|---|
| [Trigaux2024Thesis] | ALM, Phase VI S, 6 m/s, pitch 3°, $\sigma/c$ = 1/4, 1/2, 1; dominio con la relación de áreas del túnel (≈10 %); ≈170 puntos por $D$; 600 pasos por revolución | experimento $C_P$ = 0.379, $C_T$ = 0.519. BEM: $C_P$ −8.6 %. ALM sin corregir: $C_P$ +2.4, +5.2, +9.3 %, $C_T$ +5.8, +7.7, +10.2 %; con la corrección de punta cercana: $C_P$ −3.0, −2.2, −0.9 %, $C_T$ +0.6, +1.4, +2.2 % | S6 aquí: potencia −1.5 %, empuje +0.4 % (Tabla 2.7); mismo tamaño de error con una malla más fina, otra definición de empuje y un dominio ajustado a la relación de áreas del túnel |
| [Churchfield2017] | ALM y una línea actuadora avanzada con proyección anisótropa, Phase VI H, 7 m/s, 71.9 rpm, pitch 3°, modelo de torre actuadora; celdas 0.05–0.1 m; $\Delta t$ = 2.5 ms | $c_n$, $c_t$ no bien predichos en la parte interna de r/R ≈ 0.4–0.5, ligeramente sobrepredichos en la parte externa; potencia sobrepredicha y dependiente de $\varepsilon$, malla y muestreo (ancho ajustado para igualar los 6 kW medidos) | H7 aquí: la parte interna también mal predicha (r/R 0.30 en +9.8 %, Tabla 2.11), la parte externa dentro de 6 %, potencia −2.3 % (subpredicha); distinta proyección, malla y torre |
| [Jha2014] | ALM, Phase VI, 7 m/s, $\varepsilon/\Delta_\mathrm{grid}$ constante, $\varepsilon/c$ constante y $\varepsilon/c^*$ elíptico; 480 pasos por revolución | un $\varepsilon$ basado en la malla sobrestima las cargas de punta; ajustar $\varepsilon$ puede igualar la potencia y el empuje con una forma errónea a lo largo de la envergadura | coherente con la sobrecarga de $c_n$ en la punta de la definición previa a la corrección de punta cercana (App. B.7) |
| [DagSorensen2020] | ALM con la corrección D&S, cargas de Phase VI frente a BEM | cargas corregidas cercanas al BEM; el experimento deliberadamente no se usa | la corrección usada aquí; sin comparación experimental en ese artículo |
| [BurgosTafur2020] | RANS de pala resuelta ($k$–$\omega$ SST, OpenFOAM), Phase VI S 7 m/s y un caso de rotor detenido, para calibrar el aumento rotacional | buena concordancia del $C_p$ interno; se señala que RANS no es el enfoque más adecuado para separación extensa | el comportamiento interno es donde la definición de producción es más débil; una calibración del aumento rotacional es el remedio habitual [OuakkiArbaoui2023] |

*Tabla 2.16. Cálculos publicados de Phase VI disponibles en la biblioteca de artículos del proyecto y lo que reportan. Los valores son
los citados por los autores con sus propios montajes; ninguno es una comparación en igualdad de condiciones. Solo se enumeran
trabajos de la biblioteca.*

Solo uno de estos trabajos ([Trigaux2024Thesis]) da errores de carga integrada frente a la medición a una velocidad que también se
ejecutó aquí, y sus errores a 6 m/s son del mismo tamaño que los de la Tabla 2.7. **Falta el posicionamiento frente a los cálculos
publicados de Phase VI en todo el rango 5–25 m/s:** la comparación ciega del NREL de predicciones de Phase VI, que el informe del
ensayo cita [Hand2001], y las curvas de potencia publicadas de ALM o de pala resuelta para la secuencia S no están en la biblioteca,
de modo que no se hace ninguna afirmación sobre el lugar que ocupan entre ellos el error medio de potencia de −3.7 % a 5–7 m/s ni
los errores en pérdida. Este es un punto de la brecha de publicación (Sección 4).

## 2.8 Sensibilidad e historial de selección del modelo

### 2.8.1 Ancho de proyección ε: la principal incertidumbre numérica

El ancho de proyección es el parámetro del que más depende un resultado de ALM; [Churchfield2017] reportan la misma dependencia de la
potencia de Phase VI respecto del ancho, la malla y el muestreo. El único estudio disponible para este rotor usa una definición
temprana (secuencia H, 7 m/s, cuatro revoluciones, promedio de las revoluciones 4–12, ASM con factor de malla 0.5–4; las
ejecuciones no están convergidas y solo su comportamiento relativo es significativo):

<!-- BEGIN table:table_projection_width -->
| run (H 7 m/s, rev 4..12) | eps/h | dP [%] | dT [%] |
|---|---|---|---|
| ALM, meshFactor 1 | 2.0 | -10.8 | -0.5 |
| ASM, meshFactor 0.5 | 1.0 | -13.8 | -2.4 |
| ASM, meshFactor 1 | 2.0 | -10.7 | -0.4 |
| ASM, meshFactor 2 | 4.0 | -9.1 | -0.0 |
| ASM, meshFactor 4 | 8.0 | -6.2 | -0.4 |
<!-- END table:table_projection_width -->

*Tabla 2.17. Sensibilidad al ancho de proyección de una definición temprana (H, 7 m/s, revoluciones 4–12). Procedencia: App. B.1.*

![Sensibilidad al ancho de proyección](../figures/phasevi/fig_projection_width.png)

*Figura 2.7. Error de potencia y de empuje del ASM frente a $\varepsilon/h$. Conclusión: el error de potencia sube
monótonamente 7.6 pp (−13.8 a −6.2 %) cuando $\varepsilon/h$ va de 1 a 8, un efecto tan grande como las diferencias entre modelos
interpretadas en §2.8.2, mientras que el error de empuje se mueve como máximo 2.4 pp.*

La definición congelada ($\varepsilon/h=2$) no se ajustó hacia los datos, pero la sensibilidad es grande y su estudio es
incompleto, por cuatro razones. El estudio es de una definición temprana, de modo que el −10.7 % en $\varepsilon/h=2$ no es el
valor de producción; son cuatro revoluciones y no está convergido; no hay estudio de refinamiento de malla con $\varepsilon/c$ fijo;
y $\varepsilon/c\gtrsim1$ en la malla de producción (Tabla 2.5) queda fuera del rango en que se derivaron las tablas de corrección y
las pautas publicadas ($F_{C_l}$ está tabulado para $\sigma/c=1/4$, mientras que $\varepsilon$ es 3.5–6.6 veces ese ancho, o
2.5–4.7 veces si $\sigma$ y $\varepsilon$ difieren por el $\sqrt2$ de la normalización de la gaussiana, convención no reverificada).
En la tesis de donde procede la tabla, el $C_P$ corregido de Phase VI S6 cambia de −3.0 a −0.9 % para $\sigma/c$ de 1/4 a 1
[Trigaux2024Thesis], lo que sugiere, pero no demuestra, una sensibilidad moderada de la propia corrección. Un estudio de malla y
de paso de tiempo con la definición de producción, con $\varepsilon/c$ fijo y con $\varepsilon/h$ fijo, es el primer punto numérico
para una publicación.

### 2.8.2 Cómo se llegó a la definición de producción

La comparación de App. B.7 usa las ejecuciones que aún se conservan. En una frase: el paso de la primera definición conservada a la
segunda eliminó el defecto de la referencia de pitch (pala montada 1.8° demasiado cerca de la pérdida), y el paso a la definición
de producción reduce la sobrecarga de punta a un costo de 2–3 pp de potencia:

<!-- BEGIN table:table_versions_summary -->
| version | dP S5 [%] | dP S7 [%] | dP S8 [%] | dP H7 [%] | dc_n 0.95 S8 [%] | dc_n 0.95 H7 [%] |
|---|---|---|---|---|---|---|
| v1.2 | +26.5* | -2.1 | -19.9* | -2.2 | -30.8* | -14.3* |
| v1.3 | -0.8 | +0.7 | -7.8 | +0.6 | +25.4* | +23.5* |
| v1.4 (rev 4..12) | -3.1 | -1.6 | -10.4* | -1.7 | +5.9 | +5.6 |
<!-- END table:table_versions_summary -->

*Tabla 2.18. Error de potencia (S5, S7, S8, H7) y error de $c_n$ en la punta (S8, H7) de las tres definiciones de modelo
conservadas (v1.2, v1.3, v1.4 = producción; esta última en las revoluciones 4–12, como las demás); `*`: fuera de ±10 %.
Definiciones, ventanas y ablaciones de v1.2: App. B.7.*

El historial es la razón de la salvedad de §2.1: cada definición se adoptó tras su comparación con S y H.

## 2.9 Diagnósticos: ángulo de flujo de la sonda y momento de flapeo en la raíz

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

*Tabla 2.19. Ángulo de ataque del elemento del ALM menos el ángulo de la sonda de cinco orificios en las cinco estaciones de sonda
(grados; negativo: la sonda lee más alto), secuencia H. Procedencia: App. B.1.*

El ángulo del elemento del ALM está 1.4–8.9° por debajo del ángulo de la sonda, con una diferencia media que crece de 2.4° a
5 m/s a 5.9° a 10 m/s, y la estación r/R 0.51 lee anómalamente alto en la medición a toda velocidad. Las sondas están delante del
borde de ataque y leen el upwash de la pala, y el repositorio no contiene corrección de upwash, de modo que el ángulo de la sonda es
un diagnóstico y **no una métrica de validación**; la diferencia se declara como una salvedad de §2.6 y de las afirmaciones del
resumen del README. El momento de flapeo en la raíz de la pala 1 (App. B.6) está siempre subpredicho (−4.9 a −13.1 %, 3 de 6 casos
dentro del criterio) y es informativo: el radio de la galga es supuesto y el momento simulado contiene solo cargas aerodinámicas.

## 2.10 Rango de validez y límites

### 2.10.1 Regímenes

El régimen de cada velocidad del viento es el estado del flujo (adherido, transicional, en pérdida) y la concordancia se establece
por separado. El ángulo de ataque máximo del elemento de la secuencia S es el diagnóstico del régimen.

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

*Tabla 2.20. Tabla de regímenes: concordancia en potencia, torque y empuje de ambas secuencias (ALM) y número de estaciones cuyo
$c_n$ está dentro de la banda. Procedencia: App. B.1.*

| régimen | velocidad del viento | α del elemento (S, máximo sobre las estaciones) | qué respaldan los datos |
|---|---|---|---|
| **adherido**, dentro del criterio | 5–7 m/s | 3.7–8.7° | potencia y empuje dentro de 10 % en S y H (error absoluto medio 3.7 % en potencia, 2.9 % en empuje); $c_n$ dentro de la banda en r/R 0.47–0.95 salvo la parte intermedia a 5 m/s (−10.6, −10.8 %); RMS del caso en la cuerda 0.09–0.20 (extradós), 0.11–0.13 (intradós) |
| **transicional**, parcialmente dentro del criterio | 8–10 m/s | 12.3–19.7° | potencia −10.8 / −15.5 / −6.1 % (S8, S9, S10), empuje hasta −11.9 %; $c_n$ interno subpredicho en 10.6–42.5 %; r/R 0.30 (9–10 m/s) y 0.47 (10 m/s) salen de la validez de la tabla de $C_p$ |
| **en pérdida**, fuera del criterio | 13–25 m/s | no registrado | potencia −30.6 a −85.8 %, empuje −11.0 a −27.4 %, $c_n$ interno −20 a −57 % |

*Tabla 2.21. Resumen por régimen.*

### 2.10.2 Límites con números

| límite | evidencia a favor / en contra | dónde |
|---|---|---|
| Ángulo de ataque bajo (5 m/s, α ≤ 3.7°) | potencia −4.8 / −7.4 %, empuje −8.4 / −7.0 %, $c_n$ en r/R 0.30 y 0.63 por debajo de −10 % en S5 y H5: un déficit uniforme de sustentación de la polar S809 a α bajo | Tablas 2.7, 2.11 |
| Región interna (r/R 0.30) | $c_n$ dentro de la banda en 1 de 12 casos; +9.8 a +15.7 % a 6–7 m/s, −10.6 a −42.5 % desde 8 m/s: efectos rotacionales no modelados; la ablación con aumento rotacional (App. B.7) mejora el S8 en pérdida y sobrecarga la raíz en flujo adherido | Tabla 2.11, App. B.7 |
| Transicional 8–10 m/s | potencia fuera en S8, S9, H9, empuje en S10, H10; ALM por debajo del BEM en 1.7–4.4 pp en potencia | Tablas 2.7, 2.15 |
| Pérdida profunda ≥ 13 m/s | potencia −30.6 a −85.8 %, empuje −11.0 a −27.4 %; el BEM (otras entradas) también bajo (−19.8 a −67.3 % a las velocidades de la matriz) pero 11–27 pp más cercano en potencia | Tablas 2.7, 2.12, 2.15 |
| Punta de la pala | $c_n$ en r/R 0.95 dentro de la banda en 12 de 12 casos adheridos y transicionales con $F_{C_l}$ (error absoluto medio 4.1 % a 5–7 m/s, 4.4 % a 8–10 m/s); +58.7 % a 25 m/s; $F_{C_l}$ es un factor fijo derivado para flujo adherido y para $\sigma=c/4$ | Tablas 2.9, 2.12, 2.18 |
| $C_p$ en la cuerda | una comprobación de consistencia del estado del elemento, no una validación de presión; utilizable para α ≤ 14° (54 de 60 estaciones en S y H, 5–10 m/s) | §2.6 |
| ASM | igual al ALM en cargas (≤ 0.58 pp), sin presión propia; ninguna medición lo distingue del ALM | Tabla 2.10 |
| Ángulo de la sonda, flapeo en la raíz | α del elemento 1.4–8.9° por debajo de la sonda, sin corrección de upwash; flapeo en la raíz −4.9 a −13.1 %, radio de galga supuesto | §2.9 |
| Bloqueo del túnel | no simulado (caja libre con contornos de deslizamiento); bloqueo aerodinámico del experimento < 2 % en velocidad; la dirección esperada es una carga simulada baja | §2.2.3 |
| Resolución numérica | una malla ($D/32$), un paso de tiempo (1 ms), $\varepsilon/c\approx0.9$–1.7; estudio de ε incompleto | §2.3.2, §2.8.1 |
| Incertidumbre experimental | no cuantificada aquí; diferencia S–H de hasta 5.0 % en potencia; un solo registro por velocidad | §2.2.3 |
| Realización única | una ejecución URANS determinista por celda | §2.3.3 |
| No simulado | guiñada, secuencias de pitch I/T/U/J, condiciones no estacionarias y de parada, pérdida dinámica, torre y góndola | §2.1, §2.3 |

*Tabla 2.22. Límites del rango de validez.*

### 2.10.3 Declaración de validez

El ALM y el ASM de turbinesFoam, con la definición de producción, **concuerdan con las mediciones de Phase VI dentro del criterio de
±10 %** para la potencia y el empuje a 5–7 m/s en ambas secuencias (12 de 12 comparaciones independientes), para $c_n$ en r/R 0.80
y 0.95 entre 5 y 10 m/s (12 de 12 cada uno) y en r/R 0.47–0.63 en la mayor parte del rango adherido, y la forma de la presión
reconstruida a lo largo de la cuerda en las estaciones externas es coherente con las tomas (RMS 0.13–0.15) mientras el ángulo de
ataque del elemento sea inferior a 14°. Esto es consistencia tras una elección a posteriori de la configuración con los mismos
datos, sin una incertidumbre experimental cuantificada y con una sola malla. El modelo **no debe usarse cuantitativamente** en la
estación de raíz, a 8–10 m/s (parcialmente dentro del criterio) ni por encima de 10 m/s (fuera de él).

## Resumen

- La potencia y el empuje concuerdan dentro de ±10 % a 5–7 m/s (12 de 12 comparaciones independientes, error medio de potencia
  −3.7 %, error medio de empuje −2.2 %); 8–10 m/s está parcialmente dentro del criterio (potencia 3 de 6, empuje 4 de 6); las
  velocidades en pérdida están fuera de él (potencia −31 a −86 %).
- Las estaciones externas (r/R 0.80, 0.95) están dentro del criterio en $c_n$ a 5–10 m/s; las estaciones internas están subcargadas
  desde 8 m/s porque el aumento rotacional está desactivado, y el ALM queda 11–27 pp por debajo del BEM en potencia en pérdida.
- El ASM es equivalente al ALM en este rotor por construcción (≤ 0.46 pp en cargas, ≤ 0.58 pp en $c_n$).
- El resultado es de consistencia tras una elección a posteriori de la configuración con S y H; el experimento no tiene aquí una
  incertidumbre cuantificada, el bloqueo no se simula, y el ancho de proyección ε ($\varepsilon/c\approx0.9$–1.7, una malla, un paso
  de tiempo) es la principal incertidumbre numérica.
- Falta el posicionamiento frente a cálculos publicados de Phase VI entre 5 y 25 m/s (solo un trabajo de la biblioteca reporta un
  error comparable a una velocidad).
- El $C_p$ en la cuerda es una comprobación de consistencia, y la diferencia del ángulo de la sonda (1.4–8.9°) es una salvedad
  abierta.

Referencias utilizadas: cada clave entre corchetes está definida en [references.md](references.md).
