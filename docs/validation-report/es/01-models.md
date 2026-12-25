# 1 Modelos: las formulaciones de línea actuadora y superficie actuadora de turbinesFoam

**Pregunta y respuesta.** *¿Qué modelo físico del rotor incorpora el solver de flujo y cómo se configura para los casos de las
Secciones 2 y 3?* El rotor se sustituye por una fuerza de volumen en la ecuación de cantidad de movimiento: cada elemento de pala
devuelve una fuerza seccional a partir de una polar bidimensional evaluada con la velocidad de CFD en el elemento, y la fuerza se
reparte en la malla con una gaussiana de ancho $\epsilon$ (modelo de línea actuadora, ALM) o en cinco franjas a lo largo de la cuerda
(modelo de superficie actuadora, ASM). La **definición de producción** (Tabla 1.2) añade dos correcciones de punta derivadas,
Dag–Sørensen y Trigaux $F_{Cl}$, y la pérdida de cubo de Prandtl en la raíz; las ejecuciones IEA se diferencian de ella en los puntos
de la Tabla 1.3. Esta sección describe la física y la numérica tal como están implementadas y no contiene resultados: aquí solo
aparecen *entradas* del modelo (constantes, anchos, valores de tablas). El historial, las desviaciones respecto de las formulaciones
citadas, la tabla comparativa completa y la procedencia de cada afirmación están en App. A.

**Vocabulario usado en todo el informe.** La *definición de producción* es la configuración de la Tabla 1.2, con muestreo puntual de
la velocidad y las dos correcciones de punta. Se fijó *después* de comparar variantes con los mismos datos S y H de Phase VI
(App. A.2): los resultados de Phase VI de la Sección 2 son comprobaciones de consistencia de una elección a posteriori, no
predicciones a ciegas. Los casos IEA de §3.2–§3.6 usan la *configuración IEA* (muestreo en anillo, sin corrección de punta cercana);
§3.7 ejecuta la definición de producción en los rotores IEA de 3.4, 15 y 22 MW. Lo que no se ajustó se indica donde aparece (§1.5.3).
Los conjuntos reservados (hold-out), las secuencias de pitch de Phase VI y la guiñada, no se han ejecutado.

---

## 1.1 Notación y glosario breve

**Tabla 1.1 — símbolos utilizados en §1.**

| símbolo | significado |
| --- | --- |
| $e$, $b$, $B$ | elemento de pala (índice), pala (índice), número de palas |
| $\mathbf{x}_e$ | posición del elemento (el punto de anclaje de la cuerda del elemento) |
| $c$, $\Delta s$ | cuerda local, longitud del elemento en la envergadura |
| $\hat{\mathbf{c}}$, $\hat{\mathbf{s}}$, $\hat{\mathbf{n}}$ | vectores unitarios de cuerda, envergadura y normal a la planta; $\hat{\mathbf{n}}=-(\hat{\mathbf{c}}\times\hat{\mathbf{s}})/\lVert\cdot\rVert$ |
| $\mathbf{U}$, $\mathbf{V}_e=\boldsymbol{\Omega}\times\mathbf{r}_e$ | campo de velocidad de CFD resuelto; velocidad del elemento debida a la rotación |
| $\mathbf{U}_{rel}$, $\alpha$, $\phi$, $Re$ | velocidad relativa, ángulo de ataque, ángulo de flujo respecto del plano del rotor, número de Reynolds de la cuerda |
| $C_l$, $C_d$ | coeficientes de sustentación y de resistencia de la polar de la sección 2-D |
| $\epsilon$ | ancho de proyección gaussiana, $\eta_\epsilon\propto\exp[-(d/\epsilon)^2]$; $h$ el tamaño local de celda, $V$ el volumen de celda ($h\simeq\sqrt[3]{V}$) |
| $m_f$ | factor de malla que multiplica el término de malla de $\epsilon$ (`meshFactor`) |
| $r$, $R$, $r_{hub}$ | radio local, radio del rotor, radio de la superficie del cubo |
| $F_{Cl}$, $f_e$ | factor de sustentación de punta cercana (Trigaux) y factor de efecto de extremo (Glauert/Shen), ambos actúan solo sobre $C_l$ |
| $C_P$, $C_Q$, $C_T$ | coeficientes de potencia, torque y empuje, normalizados con $A=\pi R^2$ (§1.3.4) |
| $c_n$, $c_t$ | coeficientes de fuerza seccional normal y tangencial a la línea de cuerda (reportados en las Secciones 2–3) |

**Acrónimos.** ALM modelo de línea actuadora; ASM modelo de superficie actuadora; D&S Dag–Sørensen (corrección de punta por
velocidad inducida); RA aumento rotacional (modelos 3-D de retraso de pérdida, p. ej. Du–Selig); BEM teoría de cantidad de
movimiento del elemento de pala; FVW estela de vórtices libres; OLAF el módulo de estela de vórtices libres de OpenFAST; SOWFA
Simulator fOr Wind Farm Applications del NREL (un código de línea actuadora en OpenFOAM); URANS Navier–Stokes no estacionarias
promediadas de Reynolds; UAE NREL Unsteady Aerodynamics Experiment (rotor Phase VI); OSU Oregon State University (fuente de la
polar S809); TSR relación de velocidad de punta $\lambda=\Omega R/U_\infty$. La lista completa está en el App. D.

---

## 1.2 Modelos de un vistazo y configuración de producción

| nombre | clase de OpenFOAM | descripción en una línea |
| --- | --- | --- |
| **ALM** | `actuatorLineElement` dentro de `actuatorLineSource` | una fuerza de volumen suavizada con una gaussiana por elemento de pala, flujo muestreado en un punto (definición de producción) o en un anillo a su alrededor (opcional, Tabla 1.3) |
| **ASM** | `actuatorSurfaceElement` (derivada de `actuatorLineElement`) | la misma fuerza del elemento repartida en $N=5$ franjas a lo largo de la cuerda, flujo promediado en la cuerda |

Una tercera representación (una fuerza depositada en nodos de la superficie de la pala, «ASM+mesh») se investigó y se descartó para
este informe; no se describe ni se evalúa aquí.

**Tabla 1.2 — definición de producción.** Es la configuración de las ejecuciones de Phase VI de la Sección 2 y de los casos de
muestreo puntual de §3.7; la Tabla 1.3 indica en qué se diferencian las ejecuciones IEA.

| parámetro | definición de producción | valor por defecto del solver | justificación / referencia |
| --- | --- | --- | --- |
| referencia de pitch | cuerda de la punta | n/a (generador) | [Hand2001] p. 20 |
| polar | S809 OSU $Re=10^6$, resistencia total | ninguna | la potencia medida incluye la fricción superficial |
| reescalado de $Re$ de la sustentación (`liftReCorrExp`) | 0 (sustentación sin reescalar) | 0.23 | §1.4.4 |
| reescalado de $Re$ de la resistencia | activo ($Re=10^6$ declarado) | activo si se declara $Re$ | §1.4.4 |
| muestreo de velocidad | punto en el elemento | punto | §1.4.2; [Zormpa2024] |
| ancho del ALM | $\max(2m_f\sqrt[3]{V},c/4,C_dc/2)$, $m_f=1$ | $m_f=2$ | [Troldborg2008], [Jha2014] |
| ancho del ASM / franjas | $2m_f\sqrt[3]{V}$, $m_f=1$; $N=5$ | $m_f=2$; $N=5$ | [Massie2019] |
| $\epsilon/c$ | de <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f --> en el interior a <!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f --> en la punta (Tabla 1.5) | — | §1.4.6 |
| factor de punta de Glauert | desactivado | activado | §1.5.4 |
| pérdida de raíz (cubo) | activada, `hubRadius 0.5083` | desactivada | §1.5.5 |
| corrección de punta de Dag–Sørensen | activada: 2 vueltas, pasos de 2$^\circ$, $\epsilon=0$ (el propio del elemento) | desactivada | [DagSorensen2020] |
| $F_{Cl}$ de punta cercana (Trigaux, 3-D, $\sigma=c/4$) | activada (solo $F_{Cl}$) | desactivada | [Trigaux2024Thesis] |
| aumento rotacional, pérdida dinámica, masa añadida | desactivados | desactivados | §1.4.7 |
| disposición de la pala | equiespaciada, $\Delta s=\min(0.05\,\mathrm{m},h/2)$ | n/a | [Jha2014] Ec. 9 |
| torre, góndola | ninguna | n/a | §1.4.8 |

**Tabla 1.3 — en qué se diferencian las ejecuciones IEA de la definición de producción.** Todo lo no listado es como en la Tabla 1.2.
Los *casos en anillo* son el ALM con muestreo en anillo; los *casos puntuales* son la definición de producción en los rotores IEA (§3.7).

| parámetro | definición de producción | ejecuciones IEA | usado en |
| --- | --- | --- | --- |
| referencia de pitch | cuerda de la punta | tabla de pala de AeroDyn ($\text{pitch}=-(\text{twist}+\text{collective})$) | todas las ejecuciones IEA |
| polar | S809 OSU $Re=10^6$, resistencia total | polares por estación de las tablas de AeroDyn, $Re$ nominal $3\times10^6$ (declarado para el reescalado de la resistencia) | todas las ejecuciones IEA |
| muestreo de velocidad | punto | anillo: radio $3.3\,\epsilon$, <!-- BEGIN value:iea/configuration/iea/sampling_points|d -->16<!-- END value:iea/configuration/iea/sampling_points|d --> puntos, solo ALM (el ASM usa siempre franjas de cuerda) | §3.2–§3.6 y los casos en anillo de §3.7 |
| $\epsilon/c$ | <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f --> a <!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f --> | $\epsilon=2h$; <!-- BEGIN value:overview/scaling/iea15/eps_over_c_min|.2f -->0.68<!-- END value:overview/scaling/iea15/eps_over_c_min|.2f --> a <!-- BEGIN value:overview/scaling/iea15/eps_over_c_max|.2f -->1.82<!-- END value:overview/scaling/iea15/eps_over_c_max|.2f --> en r/R 0.30–0.95 y <!-- BEGIN value:overview/scaling/iea15/eps_over_c_tip|.1f -->7.5<!-- END value:overview/scaling/iea15/eps_over_c_tip|.1f --> en la cuerda de la punta (15 MW; Tabla 1.5) | todas las ejecuciones IEA |
| factor de punta de Glauert | desactivado | **activado** en las ejecuciones de cribado de malla (biblioteca anterior) | §3.3 |
| pérdida de raíz (cubo) | `hubRadius 0.5083` | `hubRadius` del rotor (3.97 m en el rotor de 15 MW) | todas las ejecuciones IEA |
| $F_{Cl}$ de punta cercana | activada | **desactivada** | §3.2–§3.6 (activada en todos los casos de §3.7) |
| paso de tiempo | 1 ms, 835 pasos por revolución | <!-- BEGIN value:iea/configuration/iea/dt_rule|.2f -->0.95<!-- END value:iea/configuration/iea/dt_rule|.2f --> celdas por paso de punta (la regla IEA), <!-- BEGIN value:iea/configuration/iea/steps_per_rev|d -->427<!-- END value:iea/configuration/iea/steps_per_rev|d --> pasos por revolución a 15 MW | todas las ejecuciones IEA |
| disposición de la pala | equiespaciada, $\Delta s=\min(0.05\,\mathrm{m},h/2)$ | 147 elementos por pala, separación de unos 0.8 m (15 MW) | todas las ejecuciones IEA |
| torre, góndola | ninguna | torre como línea actuadora; góndola opcional | todas las ejecuciones IEA (góndola: §3.5) |

**Tabla 1.4 — etiquetas de versión.** Las etiquetas de versión de las definiciones anteriores aparecen solo en el Apéndice A; la
tabla siguiente es el único lugar del cuerpo donde se las relaciona con la definición de producción.

| etiqueta | qué la distingue de la siguiente | usada para |
| --- | --- | --- |
| v1.0 / v1.1 | D&S + muestreo en anillo declarados; las ejecuciones de Phase VI usaron en realidad punta de Glauert + muestreo puntual | no se usa para resultados |
| v1.2 | punta de Glauert activada, polar de resistencia de presión, 3° de pitch añadidos en la estación de torsión nula | evolución de versiones de la Sección 2 |
| v1.3 | D&S activada, punta de Glauert desactivada, polar de resistencia total, referencia de pitch en la cuerda de la punta | evolución de versiones de la Sección 2; el brazo D&S de IEA tiene este tratamiento de punta, con muestreo en anillo (Tabla 1.3) |
| **v1.4 = definición de producción** | v1.3 + $F_{Cl}$ de punta cercana | resultados principales de la Sección 2 |

---

## 1.3 Marco común

### 1.3.1 La pala como fuerza de cuerpo en la ecuación de cantidad de movimiento

Ambos modelos sustituyen las palas por un campo de fuerza $\mathbf{f}(\mathbf{x},t)$ añadido a la ecuación de cantidad de movimiento
del solver incompresible, de modo que la estela, los vórtices de punta y de raíz y el campo de velocidad inducido por la pala los
produce el propio solver de flujo y no un modelo analítico de estela. Las fuerzas de los elementos se calculan a partir de polares
bidimensionales tabuladas (el paso de elemento de pala) y se proyectan de vuelta a la malla:

$$
\frac{\partial \mathbf{U}}{\partial t}+\nabla\!\cdot(\mathbf{U}\mathbf{U})=-\frac{1}{\rho}\nabla p+\nabla\!\cdot(\nu_{eff}\nabla\mathbf{U})+\frac{1}{\rho}\mathbf{f},
\qquad
\mathbf{f}(\mathbf{x})=-\sum_{b}\sum_{e}\mathbf{F}_{e}\,\eta_{\epsilon_e}\!\left(\lVert\mathbf{x}-\mathbf{x}_e\rVert\right).
$$

El campo es la reacción de la fuerza de la pala sobre el fluido (de ahí el signo menos). Este es el concepto de línea actuadora de
Sørensen y Shen, usado aquí a través de su descripción en [Jha2014] (Sec. 2.1, Ecs. 2-3) y [Churchfield2017]; el artículo original
no está en la biblioteca (véase «Missing from library» en references.md). El linaje de implementación de las funciones de la
biblioteca (interpolación, proyección gaussiana, rotación de vectores) es el SOWFA del NREL, según lo declaran [Liu2022] y
[Yu2018]; la base de código partió de turbinesFoam [Bachant2016].

**Imagen física.** El solver de flujo nunca ve una pala: ni superficie, ni capa límite, ni lado de presión y de succión. Ve una
fuente de cantidad de movimiento de intensidad total igual a la fuerza de la pala, distribuida en una nube de ancho $\epsilon$
alrededor de cada elemento. De ello se siguen tres consecuencias que se repiten en las Secciones 2 y 3. (i) La *inducción* en la
pala la produce el solver de flujo: la fuerza ligada suavizada induce la velocidad que reduce el ángulo de ataque, y la vorticidad
desprendida por el gradiente de carga forma los vórtices de punta y de raíz, con núcleos de tamaño $\epsilon$ en lugar de un núcleo
viscoso. (ii) La *carga* de la pala no se calcula a partir del flujo alrededor de la sección sino de una polar bidimensional
evaluada con la velocidad muestreada; el modelo es por tanto tan bueno como esa velocidad muestreada y esa polar. (iii) Siempre que
$\epsilon$ sea tan grande como la cuerda o mayor —la situación normal en una malla con pocas celdas por cuerda (§1.4.6)— el flujo no
puede resolver la estructura de la carga a lo largo de la cuerda, y la velocidad inducida en el elemento es la de un sistema de
vórtices *suavizado*. Esto reduce la inducción cerca de la punta, y por eso se necesitan dos correcciones de punta (§1.5).

### 1.3.2 El núcleo de proyección gaussiano

$$
\eta_\epsilon(d)=\frac{1}{\epsilon^{3}\pi^{3/2}}\exp\!\left[-\left(\frac{d}{\epsilon}\right)^{2}\right]
$$

es la gaussiana tridimensional isótropa de [Jha2014] Ec. 3 y [Massie2019] Ec. 13. Se evalúa en todas las celdas a menos de
$c+\epsilon\sqrt{\ln 10^{3}}$ del elemento, donde el núcleo ha caído a $10^{-3}$ de su pico. El núcleo se normaliza analíticamente,
no se renormaliza sobre la malla discreta, por lo que la conservación de la fuerza total es aproximada (comprobada por las pruebas
de conservación enumeradas en App. A.1).

### 1.3.3 Algoritmo de un paso de tiempo

```mermaid
flowchart TD
    A[rotate rotor by Omega dt; update element positions and velocities V_e] --> B[end effects f_e from stored U_rel of previous pass]
    B --> C[tip correction w_corr from stored Gamma, eps of previous pass]
    C --> D[for each element: sample U, remove span component, add w_corr]
    D --> E[U_rel, alpha, Re -> polar C_l, C_d]
    E --> F[C_l times 1-F_Cl times f_e; force F_e]
    F --> G[project -F_e through Gaussian onto the grid]
    G --> H[add to momentum equation; torque, thrust, element CSV]
```

*Fig. 1.1 — un paso de tiempo del ALM/ASM. Los bloques B y C (correcciones a nivel de rotor) se calculan antes de actualizar los
elementos, es decir, a partir de la velocidad relativa, el coeficiente de sustentación y el ancho de proyección almacenados en la
pasada anterior: son explícitos y están retrasados una pasada.*

### 1.3.4 Cinemática del rotor e integrales de desempeño

El rotor se gira $\Omega\,\Delta t$ por paso alrededor de su eje; $\Omega$ es prescrita, o la suministra la Function1 `coupledAngularVelocity`
cuando la velocidad del rotor es una magnitud de preCICE (FSI). El torque es la proyección sobre el eje de la suma de los momentos
de las palas respecto del origen del rotor, y los coeficientes se normalizan con el área frontal $A=\pi R^2$:

$$
Q=\Big(\sum_{b}\sum_e \mathbf{r}_e\times\mathbf{F}_e\Big)\!\cdot\hat{\mathbf{a}},\qquad
C_Q=\frac{Q}{\tfrac12 A R\,U_\infty^2},\qquad C_P=C_Q\,\lambda .
$$

La salida por elemento también reporta coeficientes de fuerza normal y tangencial referidos a la cuerda, $c_n$, $c_t$, las
magnitudes que se comparan con las integrales de las tomas de presión del experimento en la Sección 2.

---

## 1.4 Modelo de línea actuadora (ALM)

### 1.4.1 Discretización de la pala

Cada pala es una cadena de elementos construida a partir de filas (desplazamiento axial, radio, azimut, cuerda, fracción de anclaje
de la cuerda, pitch). En Phase VI las estaciones externas llevan un anclaje de cuerda de 0.3 (0.5 en los cilindros de raíz); el valor
por defecto del solver es 0.25. La posición del elemento $\mathbf{x}_e$ es el punto de anclaje de la cuerda, y **es el punto en el
que se muestrea el flujo y se aplica la fuerza**. Las palas de producción usan la disposición equiespaciada
$\Delta s=\min(0.05\ \mathrm{m},h/2)$ con las estaciones de raíz tal cual, de modo que el espaciado de los actuadores es, como máximo,
media celda, más fino que el $\Delta b/\Delta_{grid}\approx1.5$ recomendado en [Jha2014] (Ec. 9). El pitch de la pala sigue a [Hand2001]: «blade
pitch is defined as the angle between the blade tip chord line and the plane of the turbine disk» (p. 20).

### 1.4.2 Muestreo de velocidad

**Definición de producción: muestreo puntual.** El ALM muestrea la velocidad de CFD **en la posición del elemento** con la
interpolación lineal punto-celda del solver, la misma convención que el ALM de OpenFOAM del NREL («local velocity is sampled
directly at the center of each actuator line element», [Jha2014] Sec. 2.1). La justificación que ofrece la literatura es que, para
una gaussiana isótropa, el centro de la sección de vorticidad ligada es el punto donde la inducción local de la pala se anula
([Churchfield2017]). A continuación se elimina la componente en la envergadura,

$$
\mathbf{U}_s'=\mathbf{U}_s-(\mathbf{U}_s\!\cdot\hat{\mathbf{s}})\hat{\mathbf{s}},
$$

y se añade la corrección de inducción a nivel de rotor de §1.5.2 ($\mathbf{U}_{\infty,e}=\mathbf{U}_s'+\mathbf{w}_{corr}$).

**Muestreo en anillo (opcional).** El código ofrece también un anillo de `nVelocitySamples` puntos sobre una circunferencia de radio
`velocitySampleRadius` $\times\,\epsilon$ en el plano normal a la cuerda, siendo la velocidad la media sobre el anillo. Las ejecuciones IEA de
§3.2–§3.6 y los casos en anillo de §3.7 lo usan (radio $3.3\,\epsilon$, <!-- BEGIN value:iea/configuration/iea/sampling_points|d -->16<!-- END value:iea/configuration/iea/sampling_points|d --> puntos). El radio está
en unidades del ancho de proyección, de modo que vale <!-- BEGIN value:overview/scaling/iea34/ring_radius_m|.1f -->6.7<!-- END value:overview/scaling/iea34/ring_radius_m|.1f -->, <!-- BEGIN value:overview/scaling/iea15/ring_radius_m|.1f -->12.3<!-- END value:overview/scaling/iea15/ring_radius_m|.1f --> y
<!-- BEGIN value:overview/scaling/iea22/ring_radius_m|.1f -->14.9<!-- END value:overview/scaling/iea22/ring_radius_m|.1f --> m en las mallas de 3.4, 15 y 22 MW: una muestra bien fuera de la gaussiana de fuerza, según
[Zormpa2024]. La definición de producción usa muestreo puntual. El anillo se aplica solo al ALM; el ASM muestrea en franjas de cuerda
(§1.6). Las dos definiciones de muestreo no son intercambiables, por lo que los resultados IEA de §3.2–§3.6 se llaman la *configuración
IEA* (Tabla 1.3) y por lo que §3.7 presenta ambas. Existen otros enfoques de muestreo integral o lagrangiano ([Churchfield2017],
[Xie2021], [Muscari2024], [Zormpa2024]) que no están implementados.

### 1.4.3 Velocidad relativa y ángulo de ataque

$$
\mathbf{U}_{rel}=\mathbf{U}_{\infty,e}-\mathbf{V}_e,\qquad Re=\frac{\lVert\mathbf{U}_{rel}\rVert c}{\nu},\qquad
\alpha=\arcsin\!\left(\frac{\hat{\mathbf{n}}\cdot\mathbf{U}_{rel}}{\lVert\mathbf{U}_{rel}\rVert}\right)
$$

(el argumento se acota a $[-1,1]$). $\alpha$ se mide respecto de la línea de cuerda del elemento, de modo que la torsión y el pitch
entran a través de $\hat{\mathbf{c}}$ y no existe un término separado de torsión geométrica. Un segundo ángulo «geométrico», a
partir de la corriente libre no perturbada, se almacena solo con fines de diagnóstico. Las correcciones de curvatura del flujo
(Goude, Mandal–Burton, desfase constante) pertenecen al uso de eje vertical de la biblioteca y están desactivadas en la definición
HAWT.

El ángulo de ataque es, pues, una magnitud de *velocidad muestreada* del campo de CFD, no una magnitud de BEM inverso ni promediada
en el anillo; se sabe que la extracción del ángulo de ataque a partir de un flujo resuelto depende del método de extracción
[Jost2018], una advertencia documentada al comparar el $\alpha$ muestreado con los ángulos de la sonda de 5 orificios (Sección 2).

### 1.4.4 Búsqueda en la polar y reescalado del Reynolds

$C_l(\alpha)$, $C_d(\alpha)$ se leen de la polar tabulada por interpolación lineal en $\alpha$. La polar de Phase VI es la tabla S809
de OSU a $Re=10^{6}$ con resistencia **total**; en la raíz y en el cubo se usa un cilindro como marcador de posición ($C_l=0$,
$C_d=1.1$). La polar procede de la base de datos de túnel de viento de la S809 citada en [Hand2001] (el informe primario de la
polar, Ramsay et al. 1995, no está en la biblioteca; véase «Missing from library» en references.md). Las polares IEA son las tablas
de perfil de AeroDyn del rotor de referencia.

Una tabla de un solo $Re$ con un $Re_{ref}$ de referencia declarado se reescala para el Reynolds local de la cuerda:

$$
C_l'(\alpha)=K_l\,C_l(\alpha/K_l),\quad K_l=(Re/Re_{ref})^{n},\qquad
C_d'=C_d\,\frac{f(Re)}{f(Re_{ref})},\quad f(Re)=\left(\ln Re-0.407\right)^{-2.64}.
$$

**Qué se reescala y qué no.** La definición de producción fija $n=$ `liftReCorrExp` $=0$, de modo que $K_l=1$ y **la polar de
sustentación no se reescala**. La rama de resistencia está **activa** siempre que se declare un $Re$ de referencia en la polar
(Phase VI: $Re_{ref}=10^6$; polares IEA: $3\times10^6$) y `liftReCorrExp` no la desactiva; el coeficiente de resistencia se escala
así por $f(Re)/f(Re_{ref})$, por ejemplo por 0.95 a $Re=1.3\times10^6$ y 0.875 a $2\times10^6$ para $Re_{ref}=10^6$ (el factor es
1 en $Re=Re_{ref}$). La fuente no da ninguna cita para la ley de resistencia, y el efecto del reescalado de la resistencia sobre
las cargas integradas no se ha cuantificado (App. A.5). Toda afirmación de «sin reescalado del número de Reynolds» en este informe
se refiere solo a la sustentación.

### 1.4.5 Fuerza seccional

Tras la búsqueda en la polar, el coeficiente de sustentación pasa por tres etapas multiplicativas opcionales (todas desactivadas o
iguales a la unidad en la definición HAWT de flujo adherido, salvo las dos de §1.5) y la fuerza es

$$
C_l^{*}=C_l(\alpha,Re)\,\big(1-F_{Cl}\big)\,f_e,\qquad
\mathbf{F}_e=\tfrac12\,c\,\Delta s\,\lVert\mathbf{U}_{rel}\rVert^{2}\big(C_l^{*}\,\hat{\mathbf{e}}_L+C_d\,\hat{\mathbf{e}}_D\big),
$$

$$
\hat{\mathbf{e}}_L=\frac{\mathbf{U}_{rel}\times\hat{\mathbf{s}}}{\lVert\mathbf{U}_{rel}\times\hat{\mathbf{s}}\rVert},\qquad
\hat{\mathbf{e}}_D=\frac{\mathbf{U}_{rel}}{\lVert\mathbf{U}_{rel}\rVert}
$$

(por unidad de densidad; multiplicada por la densidad local en los solvers compresibles). El orden es: búsqueda en la polar,
aumento rotacional (si está activo), pérdida dinámica (si está activa), masa añadida (si está activa), factor de punta cercana
$(1-F_{Cl})$, factor de efecto de extremo $f_e$, fuerza. **Tanto $F_{Cl}$ como $f_e$ actúan solo sobre $C_l$; $C_d$ no se toca.**

### 1.4.6 Proyección de la fuerza y elección de $\epsilon$

El ancho del ALM es el mayor de un criterio de malla, uno de cuerda y uno de resistencia —una sola fórmula, tal como está
implementada—:

$$
\epsilon_e^{ALM}=\max\Big(\underbrace{2\,m_f\sqrt[3]{V_{cell}}}_{\text{mesh}},\ \underbrace{\kappa_c\,c}_{\text{lift}},\ \underbrace{\kappa_d\,C_d\,c/2}_{\text{drag}}\Big),
\qquad \kappa_c=\tfrac14,\ \kappa_d=1 .
$$

- El término de malla $2\sqrt[3]{V}$ es la elección $\epsilon=2\Delta$ de [Troldborg2008], quien encontró que $\epsilon=2\Delta r$ es un
  buen compromiso entre las oscilaciones con $\epsilon$ pequeño y la pérdida del patrón de vórtices de punta y de raíz con $\epsilon$
  grande (Sec. 3.2 allí). El multiplicador $m_f$ tiene en cuenta la relación de aspecto de celda distinta de la unidad; el **valor
  por defecto del solver es 2**, la **definición de producción y las ejecuciones IEA usan 1**, de modo que $\epsilon=2\sqrt[3]{V}$.
- El término de cuerda $\epsilon\ge c/4$ es la pauta de [Jha2014] (Sec. 3.3, según Shives y Crawford, $\epsilon/c=0.25$ con
  $\epsilon/\Delta_{grid}\gtrsim4$) y es del orden del ancho óptimo hallado para un perfil con fuerza gaussiana por
  [MartinezTossas2017] ($0.14c$ para un perfil simétrico allí).
- El término de resistencia se deriva de que una fuerza de cuerpo de resistencia reduce la velocidad en el sentido de la corriente
  en su propio centro en una fracción proporcional a $C_d c/\epsilon$ ([MartinezTossas2017], Ec. 20); el código cita [Jha2014] para
  los umbrales.

**Ancho del ASM (como referencia).** $\epsilon_e^{ASM}=2\,m_f\sqrt[3]{V_{cell}}$ sin piso de cuerda ni de resistencia (§1.6); con el
valor por defecto del solver $m_f=2$ es la rama de malla $4\sqrt[3]{V}$ de [Massie2019], con $m_f=1$ (producción e IEA) es
$2\sqrt[3]{V}$, igual que el término de malla del ALM.

**Magnitud: $\epsilon/c\approx1$ a $1.65$.** En las mallas de producción **el término de malla es el activo** en toda la pala. En la
malla de Phase VI (D/32, $h=<!-- BEGIN value:overview/scaling/pv/h_m|.3f -->0.314<!-- END value:overview/scaling/pv/h_m|.3f -->$ m, $\epsilon=2h=<!-- BEGIN value:overview/scaling/pv/epsilon_m|.3f -->0.629<!-- END value:overview/scaling/pv/epsilon_m|.3f -->$ m) la cuerda local va
de unos 0.71 m en el interior a 0.381 m en la punta, de modo que $\epsilon/c$ es **<!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f --> en el interior y
<!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f --> en la punta**: la línea tiene <!-- BEGIN value:overview/scaling/pv/chord_cells_min|.1f -->1.2<!-- END value:overview/scaling/pv/chord_cells_min|.1f -->–<!-- BEGIN value:overview/scaling/pv/chord_cells_max|.1f -->2.3<!-- END value:overview/scaling/pv/chord_cells_max|.1f -->
celdas de ancho en la cuerda. Las mallas IEA usan la misma regla, $\epsilon=2h$ (Tabla 1.5, Fig. 1.2). De ello se siguen tres consecuencias.

1. La pauta $\epsilon/c\ge0.25$ es solo una cota inferior, y los anchos óptimos de [MartinezTossas2017] ($0.14$–$0.25\,c$) son entre cuatro y
   doce veces menores que el ancho que impone la malla; alcanzarlos exigiría un tamaño de celda del orden de $c/8$ (unos 0.05 m en
   la punta de Phase VI), con el cual se activarían los pisos de cuerda y de resistencia.
2. Con tales anchos una gaussiana no puede representar la estructura de la cuerda, los vórtices ligados y desprendidos suavizados inducen menos velocidad en
   el elemento y la carga de punta se sobrepredice: este es el origen de las correcciones de §1.5. En las mallas IEA $\epsilon$ es todavía mayor
   en comparación con la cuerda de la punta (<!-- BEGIN value:overview/scaling/iea15/eps_over_c_tip|.1f -->7.5<!-- END value:overview/scaling/iea15/eps_over_c_tip|.1f --> en la cuerda de la punta de 15 MW).
3. $\epsilon/h=2$ queda por debajo de $\epsilon/\Delta_{grid}\gtrsim4$ que [Jha2014] dan junto con $\epsilon/c=0.25$ (punto 1). Cumplirlo en
   estas mallas exigiría $\epsilon\ge4h$, el doble de los anchos de la Tabla 1.5 y todavía más ancho frente a la cuerda. Este informe no lo ejecuta:
   el único estudio de $\epsilon$ (Sección 2, una definición temprana, pocas revoluciones) es la principal incertidumbre numérica del modelo.

$\epsilon$ se almacena y la corrección de Dag–Sørensen lo lee en la pasada siguiente.

![Ancho de proyección frente a cuerda y tamaño de celda](../figures/overview/fig_epsilon_resolution.png)

*Figura 1.2. Izquierda: $\epsilon/c$ a lo largo de la pala; derecha: cuerda en celdas, $c/h$, para el rotor de Phase VI (marcadores: las cinco estaciones de medición) y los tres rotores IEA, todos con $\epsilon=2h$. Línea discontinua: 1. Procedencia: `figures/overview/`.*

<!-- BEGIN table:scaling_regimes|Table 1.5 -->
**Table 1.5. Projection width against the chord and the cell size (r/R 0.30 to 0.95; the last column is the tip chord of the blade table)**

| case | h [m] | epsilon [m] | epsilon / h | epsilon / c | chord in cells | epsilon / c at the tip chord |
|---|---|---|---|---|---|---|
| Phase VI (production definition) | 0.314 | 0.629 | 2.0 | 0.88 to 1.65 | 1.21 to 2.26 | n/a |
| IEA 3.4 MW | 1.009 | 2.018 | 2.0 | 0.48 to 1.45 | 1.38 to 4.19 | 10.1 |
| IEA 15 MW | 1.870 | 3.740 | 2.0 | 0.68 to 1.82 | 1.10 to 2.93 | 7.5 |
| IEA 22 MW | 2.253 | 4.506 | 2.0 | 0.67 to 2.58 | 0.78 to 3.00 | 11.3 |

*Source: `figures/overview/scaling_regimes.csv`.*
<!-- END table:scaling_regimes|Table 1.5 -->

### 1.4.7 Correcciones implementadas pero fuera de la definición de producción

**Tabla 1.6.**

| corrección | interruptor | estado | motivo |
| --- | --- | --- | --- |
| pérdida dinámica (variantes de Leishman–Beddoes) [LeishmanBeddoes1989] | `dynamicStall.active` | desactivada | puntos de operación estacionarios; flujo adherido |
| masa añadida | `addedMass` por pala | desactivada | ídem |
| aumento rotacional: Du–Selig [DuSelig1998], Lindenburg, Chaviaropoulos–Hansen [BurgosTafur2020] | `rotationalAugmentation.active/model` | desactivado | los puntos adheridos no lo necesitan y sus coeficientes requerirían un ajuste por perfil; las pruebas de Du–Selig y Chaviaropoulos–Hansen mejoraron la potencia a algunas velocidades pero rompieron la estación de raíz (Ecs. 9-12 de Du–Selig tal como se reproducen en [OuakkiArbaoui2023]) |
| curvatura del flujo (Goude, Mandal–Burton) | `flowCurvature.active` | desactivada | uso de eje vertical |
| muestreo de velocidad en anillo | `velocitySampleRadius > 0` | desactivado en Phase VI, **activado en las ejecuciones IEA** | §1.4.2 |
| pérdida de punta de Shen / Glauert | `endEffects…tipEffects` | desactivada (producción) | §1.5.4 |

Los interruptores se conservan (por defecto desactivados) para que toda definición anterior siga siendo reproducible.

### 1.4.8 Cubo, góndola y torre

En la definición de Phase VI el rotor consta de palas más un cilindro de cubo de cuatro elementos llevado como línea actuadora con
la polar de cilindro de resistencia constante; **no hay torre ni góndola**. La biblioteca tiene ambas: la torre es una línea
actuadora a lo largo del eje de la torre cuya resistencia puede incluirse en el empuje, y la góndola es una superficie actuadora
con fuerzas de presión normal y de fricción de Schultz-Grunow (Ecs. 19, 21-23 de [YangSotiropoulos2018]). El caso IEA 15 MW
incluye la torre (y, opcionalmente, cubo y góndola). Un estudio empírico de activación/desactivación en Phase VI halló que la
góndola no explica el error de raíz; como el informe del NREL no da la geometría del carenado de la góndola, cualquier cuerpo de
góndola de Phase VI es un sustituto dimensionado según la resistencia aerodinámica medida en vacío (tare).

---

## 1.5 Tratamiento de punta y de raíz

### 1.5.1 El problema

Dos efectos distintos hacen que una línea actuadora se aparte de una línea sustentadora cerca de la punta, y en la definición de
producción se corrigen con dos mecanismos diferentes y aditivos:

1. **Déficit por suavizado (mollification).** Suavizar la fuerza con una gaussiana de ancho $\epsilon$ equivale a dar a la
   vorticidad ligada y desprendida un núcleo viscoso de tamaño $\epsilon$, que elimina parte de la velocidad inducida en la pala y
   sobrestima la carga cerca de la punta ([DagSorensen2020] Ec. 15, identidad de Lamb–Oseen; [MeyerForsting2019]; [Kleine2023],
   cuyo resumen afirma que la formulación sin corregir «overestimates the forces near the tip»; [Caprace2019];
   [MartinezTossas2019]). En particular, un $\epsilon$ constante sobrestima las cargas de punta, y por eso se añade
   convencionalmente una función de pérdida de punta al ALM ([Jha2014], introducción; [Mohammadi2024] Sec. 2).
2. **Curvatura virtual (virtual camber) del modelo de línea.** Incluso una línea sustentadora sin suavizado se aparta de un ala
   resuelta a menos de unas tres cuerdas de la punta, porque un modelo de línea muestrea la inducción en un solo punto de la cuerda
   y no capta la inducción desigual a lo largo de ella («virtual camber»). Es un efecto propio de la clase de línea sustentadora,
   ausente por igual del ALM, de las líneas sustentadoras de vórtices libres y del BEM ([Trigaux2024Thesis] Cap. 3: «a near tip
   correction that solely removes the influence of the mollification is not sufficient»; versión de revista [Trigaux2024]).

La definición de producción combina por tanto una corrección de suavizado (Dag–Sørensen, §1.5.2) con una corrección de curvatura
virtual (Trigaux $F_{Cl}$, §1.5.3), y **desactiva el factor de pérdida de punta de Glauert** (§1.5.4).

### 1.5.2 Corrección de velocidad inducida de Dag–Sørensen (definición de producción)

Configuración: `tipCorrection { active on; model DagSorensen; wakeTurns 2; wakeAzimuthalStep 2; epsilon 0; }`.
El método de [DagSorensen2020] restituye la inducción que elimina el núcleo gaussiano, sumando la contribución de Biot–Savart de una
estela prescrita ponderada por la fracción *eliminada* $\exp[-(|\mathbf{d}|/\epsilon)^2]$ (identidad de Lamb–Oseen, Ec. 15). Con la
notación del artículo, con la circulación de Kutta–Joukowski $\Gamma_i=\tfrac12 c_i C_{L,i}u_{rel,i}$ (Ec. 19/24) y las intensidades
de estela $\Gamma_w(p)=\Gamma(p-1)-\Gamma(p)$ (Ec. 18/25), la corrección en el punto actuador $N,m$ es la Ec. 23:

$$
\mathbf{w}_{corr}(\mathbf{x}_{N,m})=\sum_{h}\sum_{p}\sum_{q}\frac{\Gamma_w(h,p,q)}{4\pi}\,
\frac{\mathrm{d}\mathbf{l}_{h,p,q}\times\mathbf{d}_{N,m}^{h,p,q}}{\lvert\mathbf{d}_{N,m}^{h,p,q}\rvert^{3}}\,
\exp\!\left[-\left(\frac{\lvert\mathbf{d}_{N,m}^{h,p,q}\rvert}{\epsilon}\right)^{2}\right].
$$

La estela prescrita es, como en el artículo, un conjunto de líneas de vórtices desprendidos helicoidales cuyo paso queda fijado por
el ángulo de flujo relativo en el punto de desprendimiento, discretizadas en segmentos rectos durante dos revoluciones completas con
pasos de 2$^\circ$ (comportamiento «cuasi-estacionario», pues el paso sigue el ángulo de flujo local); el flujo corregido se usa
entonces para el ángulo de ataque. Implementación:

**Tabla 1.7 — corrección de Dag–Sørensen en turbinesFoam.**

| ingrediente | implementación | diferencia con el artículo |
| --- | --- | --- |
| circulación | $\Gamma_i=\tfrac12 c_i\,C_l^{*}\,\lVert\mathbf{U}_{rel}\rVert$ a partir del estado almacenado del elemento, es decir, con el $C_l^{*}$ **ya corregido** (tras $F_{Cl}$ y $f_e$) | ninguna en la forma; la sustentación corregida alimenta la circulación |
| ancho | `epsilon 0` $\Rightarrow$ cada estación usa el $\epsilon_e$ propio del elemento, el ancho del núcleo realmente utilizado | el artículo usa el $\epsilon$ del ALM |
| suavizado de $\Gamma$ | $\Gamma(s)$ se filtra gaussianamente a lo largo de la pala con ancho $\epsilon_e$ antes de diferenciar | **añadido en este código**; el artículo no suaviza $\Gamma$ (para que un marcador de cubo sin sustentación y la punta no creen intensidades de estela no físicas) |
| geometría de la estela | paso de la hélice $r\tan\phi$ a partir del ángulo de flujo de la estación; 360 segmentos (2 vueltas a 2$^\circ$); signo del barrido según el sentido de giro | como el artículo; signo del barrido fijado empíricamente frente a una prueba |
| iteración | una pasada explícita por llamada, estado de la pasada anterior (retrasado) | el artículo itera por paso de tiempo en alas y es cuasi-estacionario en rotores |
| cómo entra | $\mathbf{U}_{\infty,e}\mathrel{+}=\mathbf{w}_{corr}$, equivalente al ángulo de flujo corregido de la Ec. 21/26 del artículo | ninguna |
| validez | solo flujo axial: la corrección se desactiva con un aviso si la corriente libre no es (anti)paralela al eje del rotor | el modelo de estela prescrita es axisimétrico |

Una repetición fuera de línea de la corrección del solver, con un interruptor para cada desviación, reproduce el diagnóstico propio
del solver y muestra que las desviaciones del código no explican el residuo de punta que permanece (App. A.1, A.7). El propio
artículo publicado evalúa el método en un ala traslacional, en el NREL 5 MW y en el rotor Phase VI solo frente a BEM
([DagSorensen2020], resumen).

### 1.5.3 Corrección de curvatura virtual de punta cercana $F_{Cl}$ (definición de producción)

Configuración: `nearTipCorrection { active on; model TrigauxVirtualCamber; kernel "3D"; sigmaOverC 0.25; }`.
[Trigaux2024Thesis] (Cap. 3; artículo [Trigaux2024]) define funciones de corrección sobre el coeficiente de sustentación a partir de
un ala rectangular estacionaria (relación de aspecto 15, NACA 0015, $Re=6\times10^6$, $\alpha=3$–$7^\circ$) frente a RANS con
resolución de pared. La corrección de sustentación es $F_l=(C_l^{ALM,nc}-C_l^{ref})/C_l^{ALM,nc}$ (Ec. 3.17), aplicada como
$C_l^{corr}=(1-F_l)C_l$ (Ec. 3.18), y se descompone en $(1-F_l)=(1-F_{Cl})(1-F_{\alpha_e})$ (Ecs. 3.22-3.23): $F_{Cl}$ es la parte
de curvatura virtual y $F_{\alpha_e}$ la parte que elimina el error inducido por el suavizado en el ángulo de ataque efectivo. Para
palas con cuerda variable la distancia a la punta se sustituye por la distancia efectiva (Ecs. 3.29-3.31)

$$
\left(\frac{d_{tip}}{c}\right)_{\!eff}(s)=\int_{s}^{s_{tip}}\frac{\mathrm{d}s'}{c(s')},
$$

con la forma cerrada $\ell\,\ln(c_2/c_1)/(c_2-c_1)$ por tramo de cuerda con variación lineal. $F_{Cl}$ se lee de la tabla versionada
(tabla C.3 del apéndice de [Trigaux2024Thesis], suavizado 3-D, $\sigma=c/4$) por interpolación lineal en $d/c$ y es cero más allá de la última fila tabulada
(unos $d/c=3.5$); se evalúa **una sola vez en la construcción**, porque la geometría de una pala rígida es estática. En la estación
de Phase VI $r/R=0.95$ la distancia efectiva es $d/c\approx0.68$ y $F_{Cl}\approx0.18$; en $r/R=0.80$, $d/c\approx2.5$ y $F_{Cl}\approx0.03$.

**Solo se aplica $F_{Cl}$, no $F_{\alpha_e}$:** la corrección de Dag–Sørensen ya restituye la pérdida por suavizado, y aplicar el
$F_l$ completo la contaría dos veces (una evaluación fuera de línea encontró que el modo completo sobrecorrige). El factor multiplica la sustentación
de la polar antes del factor de efecto de extremo y antes de formar la circulación de Dag–Sørensen, de modo que la cadena de correcciones es coherente: $F_{Cl}$ reduce
$C_l^{*}$, por tanto $\Gamma$, por tanto las intensidades de la estela y $\mathbf{w}_{corr}$. **No se ajusta ningún coeficiente a Phase VI** (la tabla está
publicada), pero la adopción de la corrección se motivó por la sobrecarga de punta observada en los datos de Phase VI (App. A.2). El
valor es independiente de $\alpha$ (una fracción fija de $C_l$ en cada estación), y por eso es una extrapolación en pérdida
(§1.8).

**Aplicabilidad: $\sigma=c/4$ frente a $\epsilon/c\approx1$–$1.65$.** La tabla se derivó con un ancho de suavizado $\sigma=c/4$ y
se lee con ese ancho en producción, mientras que el ancho que impone la malla es $\epsilon/c\approx1$–$1.65$ (§1.4.6): de cuatro a seis veces
el $\sigma$ tabulado, o de tres a cinco veces si $\sigma$ y $\epsilon$ difieren en el habitual $\sqrt2$ de la normalización de la gaussiana (la
convención de $\sigma$ en la tesis no se volvió a verificar aquí). Tres puntos condicionan cuánto importa esto.

- *La parte usada no depende del ancho.* $F_{Cl}$ es la parte de la corrección que no depende del suavizado: en
  la tesis es la misma, con diferencias de unas milésimas, para $\sigma=c/4$, $c/2$ y $c$ y para los núcleos 2-D y 3-D; en las seis
  variantes tabuladas la dispersión en las dos estaciones donde más importa ($d/c\approx0.68$ y $2.5$) es como máximo 0.004.
- *La parte que depende del ancho no se usa.* Se omite $F_{\alpha_e}$; el suavizado lo maneja la corrección de Dag–Sørensen,
  que se expresa en el $\epsilon$ que realmente usa el núcleo (`epsilon 0`).
- *El efecto conjunto no está probado.* La tesis no probó un ancho superior al mayor tabulado ($\sigma=c$) junto con una
  corrección de Dag–Sørensen en una pala de rotor ahusada y alabeada con $\epsilon/c$ de hasta 1.65. Es una extrapolación de la tabla y del
  argumento del doble conteo, de modo que la carga de punta de la definición de producción es un resultado de consistencia, no una prueba de que la corrección sea
  correcta con este ancho. Un estudio con $\epsilon$ más fino en la punta (celdas menores en la punta) es la prueba directa y no se ha ejecutado.

En la pala IEA-15 la corrección actúa solo en el 3.6 % exterior del radio (6 de 147 elementos, $F_{Cl}=0.02$–$0.18$); su efecto medido
sobre la potencia y el empuje del rotor está en §3.7.

### 1.5.4 Pérdida de punta de Glauert/Prandtl y de Shen (implementada, **desactivada** en la definición de producción)

`endEffectsModel Glauert` multiplica $C_l$ por un factor de pérdida de tipo Prandtl ([Moriarty2005] Ecs. 7-8, «a theory originally
developed by Prandtl»; fuente primaria no incluida en la biblioteca):

$$
f_{tip}=\frac{2}{\pi}\arccos\!\Big(e^{-\frac{B}{2}\frac{R-r}{r\sin\phi}}\Big)\quad\text{(AeroDyn form)},\qquad
f_{tip}^{code}=\frac{2}{\pi}\arccos\!\Big(\exp\!\big[-\tfrac{B}{2}\big(\tfrac{1}{r^*}-1\big)/\sin\phi\big]\Big),
$$

con $\phi=\operatorname{atan2}(\mathbf{U}_{rel}\!\cdot\hat{\mathbf{a}},\,-\hat{\mathbf{v}}\!\cdot\mathbf{U}_{rel})$ el ángulo de flujo respecto del plano
del rotor. `endEffectsModel Shen` multiplica el exponente de Prandtl por $g=\exp[-c_1(B\lambda-c_2)]+0.1$ con $c_1=0.125$, $c_2=21$, de
[Shen2005] Ec. 26 («un ajuste de curva sencillo muestra que $c_1\approx0.125$ y $c_2=21$»; ajustado allí a datos de NREL y WG 500). Estos factores
multiplican **solo la sustentación**, y su coordenada normalizada $r^*$ en el código es la **fracción de arco de pala desde la raíz**, no $r/R$; las dos
coinciden solo para radio de cubo nulo (App. A.5). Una definición anterior de Phase VI usaba Glauert con el factor de punta activado (Tabla 1.4); la
definición de producción lo desactiva junto con la introducción de la corrección de Dag–Sørensen, porque ambos abordan la misma
inducción ausente y el factor de punta subcarga donde la corrección sobrecarga (App. A.2). El uso de las constantes de Shen en el
rotor de Phase VI se probó fuera de línea y se rechazó, y un $c_2$ reajustado no se usa, porque un rotor y las dos secuencias S y H no permiten separar un coeficiente ajustado de las demás elecciones de la definición (§2.1).

### 1.5.5 Tratamiento de la raíz

La raíz no tiene un problema de inducción por suavizado del tipo de la punta (la pala está unida a un cubo); la corrección usada es
la **pérdida de Prandtl en el cubo** en la forma construida por AeroDyn:

$$
f_{hub}=\frac{2}{\pi}\arccos\!\Big(\exp\!\Big[-\frac{B}{2}\,\frac{r-r_{hub}}{r_{hub}\,\sin\phi}\Big]\Big),\qquad r=r_{hub}+r^*(R-r_{hub}),
$$

con `rootEffects on` y `hubRadius` el radio de la superficie del cubo (0.5083 m en Phase VI, 3.97 m en IEA 15 MW). El solver aborta
si se solicita el factor de raíz sin `hubRadius`: no se inventa ningún valor por defecto. El factor en $r/R=0.30$ es cercano a la
unidad, de modo que el error residual de raíz no es un efecto de pérdida en el cubo; se atribuye al flujo rotacional 3-D, que la
definición de producción no modela (§1.8).

---

## 1.6 Modelo de superficie actuadora (ASM)

### 1.6.1 Concepto y linaje

Una superficie actuadora representa cada sección de la pala no por un punto sino por su línea de cuerda, de modo que la carga
adquiere una extensión a lo largo de la cuerda. El concepto es el de [Shen2007] (fuerza distribuida a lo largo de la cuerda, con una
distribución empírica derivada de diferencias de presión de XFOIL), de [YangSotiropoulos2018] (flujo promediado en la cuerda, Ecs.
4-6; $L+D$ distribuidas *uniformemente* en la cuerda, Ec. 17, «the lift and drag on the blade are uniformly distributed in the
chordwise direction») y de [Massie2019] (una superficie de puntos actuadores suavizada gaussianamente, fuerzas «distributed evenly
across the actuator points describing the chord-line», $\epsilon=\max(c/4,4\sqrt[3]{V})$). [Kim2015] propone un método de
superficie basado en línea sustentadora que, a diferencia del de aquí, según se reporta elimina la necesidad de una corrección de
pérdida de punta. En un LES comparativo, [Santoni2024] halló que la línea actuadora y la superficie actuadora concuerdan en potencia
con una media de 0.3 %.

El ASM de turbinesFoam es un híbrido: el **muestreo promediado en la cuerda** de Yang–Sotiropoulos con la **proyección gaussiana y
el ancho basado en la malla** de Massie et al. El núcleo coseno suavizado de cuatro puntos de [YangSotiropoulos2018] (Ec. 8) no se
usa deliberadamente.

### 1.6.2 Implementación

El elemento hereda toda la cadena de elemento de pala de §1.4 —ángulo de ataque, búsqueda en la polar, $F_{Cl}$, efectos de
extremo, corrección de Dag–Sørensen, fuerza— y reemplaza **tres** cosas:

1. **Flujo promediado en la cuerda.** La velocidad se interpola en el punto medio de cada una de las $N=5$ franjas de cuerda y se
   promedia:

$$
\mathbf{x}_{e,k}=\mathbf{x}_e+(m-f_k)\,c\,\hat{\mathbf{c}},\quad f_k=\frac{k+\tfrac12}{N},\qquad
\mathbf{U}_{\infty,e}=\frac1N\sum_{k=0}^{N-1}\mathbf{U}(\mathbf{x}_{e,k})
$$

($m$ = anclaje de la cuerda, $\hat{\mathbf{c}}$ apuntando al borde de ataque, $f_k$ medido desde el borde de ataque). La eliminación
de la componente en la envergadura y la adición de $\mathbf{w}_{corr}$ siguen luego en el cálculo de fuerza compartido.

2. **Deposición uniforme por franjas.** La fuerza del elemento se reparte por igual entre las franjas y cada franja se proyecta con
   su propia gaussiana,

$$
\mathbf{f}(\mathbf{x})=-\sum_e\sum_{k=0}^{N-1}\frac{\mathbf{F}_e}{N}\,\eta_{\epsilon_e}\!\left(\lVert\mathbf{x}-\mathbf{x}_{e,k}\rVert\right),
$$

con un prefiltro de caja envolvente de la cuerda ampliada en $\epsilon\sqrt{\ln 10^3}$.

3. **Ancho solo de malla.** $\epsilon_e^{ASM}=2\,m_f\sqrt[3]{V_{cell}}$, **sin piso de cuerda ni de resistencia**, porque la
   superficie se acopla a mallas más finas que la cuerda. El ancho se almacena para que la corrección de Dag–Sørensen (`epsilon 0`)
   funcione también en elementos de superficie.

### 1.6.3 Tratamiento de la punta y qué difiere del ALM

Como el ASM hereda el cálculo de la fuerza, **su tratamiento de punta es idéntico al del ALM** —Dag–Sørensen, $F_{Cl}$, punta de
Glauert desactivada— con dos consecuencias que son físicas, no accidentales:

- En las mallas de producción el ancho del ALM también está dominado por la malla (§1.4.6), de modo que ALM y ASM tienen el mismo
  $\epsilon$; la única diferencia que queda es que la fuerza se coloca en cinco franjas con muestreo promediado en la cuerda en lugar
  de en un punto.
- El ASM no añade en la punta nada que el ALM no tenga: la colocación de la fuerza a lo largo de la cuerda está por debajo de la
  resolución con la que podría resolverla una gaussiana de ancho $\epsilon>$ cuerda. Una prueba de guarda de equivalencia lo fija, y
  la comparación de la Sección 2 entre ASM y ALM en los mismos puntos de operación lo cuantifica. **El ASM está implementado y es
  equivalente al ALM en Phase VI por construcción; ninguna medición lo ha distinguido del ALM.**

**Tabla 1.8 — comparación entre ALM y ASM.**

| aspecto | ALM | ASM |
| --- | --- | --- |
| muestreo del flujo | un punto en la posición de anclaje de la cuerda (Phase VI), anillo de 16 puntos a $3.3\,\epsilon$ (IEA) | media de los puntos medios de $N=5$ franjas de cuerda |
| deposición de la fuerza | una gaussiana en $\mathbf{x}_e$ | $N$ gaussianas, $\mathbf{F}_e/N$ cada una, a lo largo de la cuerda |
| ancho de proyección | $\max(2m_f\sqrt[3]{V},\,c/4,\,C_dc/2)$ | $2m_f\sqrt[3]{V}$ |
| polar, $\alpha$, $F_{Cl}$, $f_e$, Dag–Sørensen | compartidos | compartidos |
| presión propia a lo largo de la cuerda | ninguna | ninguna (reparto uniforme); opción experimental más abajo |
| costo | línea base | $N$ interpolaciones y $N$ evaluaciones del núcleo por elemento en lugar de una; no se compara aquí |

### 1.6.4 Forma de la presión a lo largo de la cuerda (opción experimental, **no** parte de la definición de producción)

El reparto uniforme no da una distribución de presión a lo largo de la cuerda, que es lo que necesitaría un acoplamiento FSI con un
modelo de cáscara. Un bloque opcional `chordwisePressure` deposita en su lugar una forma tabulada, general para cualquier perfil.
Siguiendo el precedente de [Shen2007], la tabla contiene $C_p^{upper}(x/c)$ y $C_p^{lower}(x/c)$ para cada $\alpha$ (y cada $Re$),
calculados con un solver viscoso–no viscoso 2-D a partir de las coordenadas del perfil —nunca a partir de las tomas de Phase VI,
que siguen siendo una comprobación independiente—. Los pesos de las franjas $w_k$ son las fracciones exactas de la integral de
$\Delta C_p=C_p^{lower}-C_p^{upper}$ en cada franja; solo se da forma a la componente de la fuerza normal a la planta,

$$
\mathbf{F}_{e,k}=w_k\,(\mathbf{F}_e\!\cdot\hat{\mathbf{n}})\,\hat{\mathbf{n}}+\frac{\mathbf{F}_e-(\mathbf{F}_e\!\cdot\hat{\mathbf{n}})\hat{\mathbf{n}}}{N},\qquad \textstyle\sum_k w_k=1 .
$$

Unas guardas recurren al reparto uniforme; un desplazamiento de muestreo opcional conserva la relación calibrada entre los
centroides de fuerza y de muestreo (detalles en App. A.7). El valor por defecto no cambia ni un bit. El estado es *experimental*; su
comparación con las tomas de presión corresponde a la Sección 2 y queda fuera de la definición de producción mientras no exista esa
comparación.

---

## 1.7 Comparación con OpenFAST AeroDyn (BEM), OLAF y SOWFA

### 1.7.1 Las cuatro formulaciones, un párrafo por cada una

**turbinesFoam ALM/ASM (este trabajo).** Fuerzas de elemento de pala a partir de polares 2-D con la velocidad muestreada en CFD,
proyectadas en un solver de flujo URANS/LES; la estela, la inducción y los vórtices de punta y de raíz los calcula el solver de
flujo, con dos correcciones explícitas para los déficits de línea sustentadora de la representación actuadora (§1.5). El
acoplamiento con estructuras es mediante preCICE; OpenFAST acopla módulos en un único ejecutable, mientras que la frontera de
acoplamiento de turbinesFoam es preCICE, de modo que sirve cualquier participante estructural de preCICE, con la velocidad del
rotor suministrada mediante `coupledAngularVelocity`.

**BEM de AeroDyn (OpenFAST).** Teoría de cantidad de movimiento del elemento de pala estacionaria resuelta con la formulación de
convergencia garantizada de [Ning2014] (la página de teoría de AeroDyn indica que «the formulation follows the description from
Ning», [OpenFAST-AD]), factores de inducción por anillo a partir del balance de cantidad de movimiento, opciones de pérdida de
Prandtl en punta y cubo, inducción tangencial y resistencia en la inducción, corrección de sesgo de Glauert y entrada dinámica de
Oye (DBEMT) para la estela no estacionaria ([OpenFAST-AD]; la forma de Prandtl $F=\tfrac2\pi\cos^{-1}e^{-f}$,
$f=B(R-r)/(2r\sin\phi)$ en [Moriarty2005]). La aerodinámica de perfil no estacionaria se selecciona con `UA_Mod` (variantes de
Beddoes–Leishman, Oye, Boeing–Vertol); la influencia de la torre, mediante los modelos de sombra de Powles o de Eames.

**OLAF (estela de vórtices libres de OpenFAST).** Una representación de línea sustentadora de la pala (circulación ligada vinculada
a la sustentación por el teorema de Kutta–Joukowski, resuelta iterativamente a partir de la polar en puntos de control) con una
estela de filamentos de vórtice lagrangianos convectados por la velocidad local (RK4 o Euler), regularizada por un modelo de núcleo
(Rankine, Lamb–Oseen, Vatistas) con ensanchamiento del núcleo; «as opposed to the BEM methods, FVW methods do not rely on ad-hoc
engineering models to account for dynamic inflow, skewed wake, tip losses, or ground effects. These effects are inherently part of
the model» ([OpenFAST-OLAF]). La pérdida dinámica es el `UA_Mod` de AeroDyn.

**SOWFA ALM (NREL).** La línea actuadora de OpenFOAM del Simulator fOr Wind Farm Applications, descendiente del modelo original de
Sørensen–Shen: fuerzas de elemento a partir de polares con la **velocidad en el punto actuador** ([Jha2014] Sec. 2.1; [Muscari2024]
implementan su modelo de velocidad efectiva en SOWFA, y [Churchfield2017] prueba sus alternativas en un solver de línea actuadora de
OpenFOAM del NREL), proyección gaussiana isótropa de ancho constante con pautas de $\epsilon$ sobre $\epsilon/\Delta_{grid}$ y
$\epsilon/c$ ([Jha2014]), y factores opcionales de pérdida de punta/raíz de Shen o Glauert que multiplican **tanto el coeficiente de
sustentación como el de resistencia** ([Mohammadi2024] Sec. 2, que también da la pérdida de raíz de Glauert de SOWFA como la forma de
punta con $R-r_p$ sustituido por $r_p-R_{hub}$). SOWFA está acoplado a OpenFAST («coupled the OpenFOAM and FAST», [Yu2018]) y está
construido para LES de capa límite atmosférica (ABL) de parques eólicos. La descripción original de SOWFA de Churchfield et al.
(2012) no está en la biblioteca.

### 1.7.2 Comparación de formulaciones

**Tabla 1.9 — comparación de formulaciones (ocho filas; la tabla completa con ALM y ASM por separado y las filas de costo y
acoplamiento está en App. A.6).**

| aspecto | turbinesFoam ALM / ASM (definición de producción) | BEM de AeroDyn | OLAF | SOWFA ALM |
| --- | --- | --- | --- | --- |
| **representación del flujo y estela** | velocidad de CFD resuelta, fuerza de cuerpo en la ecuación de cantidad de movimiento; la estela es la solución de CFD (URANS/LES: expansión, rotación, turbulencia) | balance de cantidad de movimiento por anillo (sin campo de flujo); teoría de cantidad de movimiento + corrección de alta inducción de Glauert/Buhl + sesgo; DBEMT de Oye | flujo potencial de filamentos de vórtice; estela de vórtices libres, sin turbulencia ni cizalladura salvo que se añadan | CFD resuelta, fuerza de cuerpo (LES de ABL) |
| **muestreo de velocidad y ángulo de ataque** | punto en el elemento (ALM; anillo en las ejecuciones IEA) o media sobre $N=5$ franjas de cuerda (ASM), componente en la envergadura eliminada; $\alpha$ a partir de $\mathbf{U}_{rel}$ muestreada frente a la línea de cuerda, corrección D&S añadida | flujo local más inducción $a,a'$ del balance de cantidad de movimiento en cada anillo; $\alpha$ a partir del ángulo de flujo convergido $\phi$ menos torsión/pitch | velocidad en los puntos de control de la línea sustentadora inducida por toda la vorticidad; $\alpha$ en el punto de control | punto en el elemento ([Jha2014]); otros métodos en trabajos posteriores |
| **uso de la polar** | lineal en $\alpha$; resistencia reescalada en $Re$, sustentación no | tabla, `AFTabMod`, orden de interpolación `InterpOrd` | misma tabla, iteración de circulación basada en $C_l$ | búsqueda en tabla |
| **distribución de la fuerza** | gaussiana isótropa 3-D, $\epsilon=\max(2m_f\sqrt[3]{V},c/4,C_dc/2)$ (ALM); $N$ gaussianas a lo largo de la cuerda, $\epsilon=2m_f\sqrt[3]{V}$ (ASM) | ninguna: cargas seccionales en el nodo, promediadas por anillo | ninguna: circulación ligada en una línea, regularización $r_c$ ($\approx2\times$ el espaciado en la envergadura según la pauta por defecto) | gaussiana 3-D, $\epsilon$ constante o según pauta |
| **pérdida de punta** | sin factor sobre la inducción: Dag–Sørensen restituye la inducción suavizada + $F_{Cl}$ (curvatura virtual); punta de Glauert opcional (desactivada) | $F$ de Prandtl (`TipLoss`) sobre la velocidad inducida | ninguna: inherente a la vorticidad desprendida; el núcleo de regularización controla la carga de punta | factor opcional de Shen/Glauert sobre $C_l$ y $C_d$ ([Mohammadi2024]) |
| **raíz / cubo** | pérdida de Prandtl en el cubo, forma de AeroDyn (`hubRadius`) | pérdida de Prandtl en el cubo (`HubLoss`) | inherente | análogo de raíz de Glauert ([Mohammadi2024]) |
| **pérdida dinámica / aerodinámica de perfil no estacionaria** | variantes de Leishman–Beddoes disponibles, **desactivadas** | `UA_Mod` 0-7 | `UA_Mod` (AeroDyn) | no cubierto por las fuentes de la biblioteca |
| **rotacional / pala 3-D, torre y góndola** | modelos RA disponibles, desactivados; línea actuadora de torre y superficie de góndola disponibles (desactivadas en Phase VI, torre en IEA) | opcional mediante la polar; sombra de torre, opciones de resistencia de torre y góndola | mediante la polar; flujo potencial de la torre | mediante la polar; no cubierto por las fuentes de la biblioteca |

### 1.7.3 Discusión

**Donde la física es compartida.** Los cuatro códigos son representaciones de la clase de línea sustentadora: la pala entra a través
de un $C_l(\alpha)$ seccional en un único punto de la cuerda, de modo que comparten la limitación de curvatura virtual de §1.5.1. Por
eso el mismo error cerca de la punta se observa en el ALM, en el BEM de AeroDyn y en OLAF ejecutado con la misma polar, y por eso la
corrección de [Trigaux2024Thesis] aplicada fuera de línea lo reduce en los tres (números en la Sección 2). Un código de referencia
con la misma polar prueba por tanto la *implementación del acoplamiento entre elemento de pala e inducción*, no la polar ni el
límite de la línea sustentadora.

**Punta.** El BEM modela el número finito de palas mediante un factor analítico de pérdida *sobre la inducción*; OLAF no necesita
factor porque la vorticidad desprendida es explícita; un ALM necesita una corrección porque suavizar la fuerza elimina parte de la
inducción explícita de la vorticidad desprendida. La corrección de Dag–Sørensen es, en efecto, el mecanismo de OLAF (Biot–Savart de
una hélice prescrita) usado solo para *restituir la parte que la gaussiana eliminó*, con la misma relación de núcleo de Lamb–Oseen
que vincula $\epsilon$ en el ALM con el radio de regularización en un método de vórtices. Un factor al estilo BEM que multiplica los
coeficientes ([Shen2005], como se usa en SOWFA) es un recurso distinto, empírico: se derivó para una relación BEM entre velocidad y
fuerza que el ALM no tiene ([Mohammadi2024] Sec. 2), y subcarga la punta de Phase VI en nuestras ejecuciones (App. A.2; números en
la Sección 2). Una diferencia estructural en la implementación: el factor de SOWFA multiplica $C_l$ y $C_d$, el nuestro multiplica
solo $C_l$, tanto en el factor de Glauert como en $F_{Cl}$.

**Estela.** La estela del ALM/ASM (expansión, rotación, efectos del suelo y del túnel, cizalladura, turbulencia) es la solución de
CFD, que el BEM representa con la teoría de cantidad de movimiento más correcciones empíricas y OLAF con una estela de vórtices
libres sin turbulencia resuelta (la difusión viscosa entra solo a través del ensanchamiento del núcleo). Esta es la capacidad que
importa para los estudios de interacción de estelas y de FSI; se paga en costo y en sensibilidad numérica (ancho $\epsilon$, malla,
paso de tiempo), y por eso las comprobaciones numéricas de las Secciones 2 y 3 forman parte de la evaluación.

**Proyección y regularización.** La pauta de regularización por defecto de OLAF (radio de núcleo de unas dos veces el espaciado medio
en la envergadura) es paralela al ancho gaussiano $\epsilon=2\Delta$ de [Troldborg2008]: en ambos el corte lo dicta la
discretización y no el espesor físico de la pala, y en ambos es el origen del error de punta que hay que corregir o tolerar.

**Pérdida dinámica y aerodinámica no estacionaria.** La familia `UA_Mod` de AeroDyn actúa sobre la polar de cada estación; las
clases de pérdida dinámica de turbinesFoam hacen lo mismo sobre $C_l,C_d,C_m$ pero no están en la definición de producción, porque
los puntos de operación evaluados son adheridos y estacionarios; los regímenes no estacionario y en pérdida son limitaciones (§1.8).

---

## 1.8 Limitaciones de la formulación tal como está implementada

1. **Solo flujo adherido.** La definición de producción se evalúa en flujo adherido (el rango en que está validada es la Tabla 4.1).
   Por encima del rango adherido la polar es el límite principal; $F_{Cl}$ es un factor fijo de $C_l$ derivado para $\alpha=3$–$7^\circ$ y es una
   extrapolación en pérdida. Las tablas de pérdida se presentan con $F_{Cl}$ activado y desactivado lado a lado.
2. **Raíz.** No hay ningún modelo rotacional 3-D (de retraso de la pérdida) activo, de modo que la estación interior se sobrepredice en flujo adherido y
   se subpredice cuando la raíz entra en pérdida; está documentado, no ajustado, y queda fuera del alcance de las cargas FSI.
3. **Punta.** La corrección de Dag–Sørensen supone una estela helicoidal prescrita y axisimétrica y se desactiva en flujo con guiñada o inclinación;
   $F_{Cl}$ se derivó en un ala trasladante estacionaria con un suavizado de $\sigma=c/4$ (frente al $\epsilon/c\approx1$–1.65 de la
   malla de producción, §1.5.3) y se evalúa una vez con la geometría sin deformar. Para una pala flexible bajo FSI la distancia
   efectiva a la punta debe actualizarse a partir de la cadena de elementos en movimiento; esto **no se hace**.
4. **Ancho.** En la malla de Phase VI $\epsilon$ (<!-- BEGIN value:overview/scaling/pv/epsilon_m|.2f -->0.63<!-- END value:overview/scaling/pv/epsilon_m|.2f --> m) supera la cuerda local en toda la pala
   ($\epsilon/c$ = <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f -->–<!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f -->), de modo que la línea no puede resolver la estructura de la cuerda; el ASM no
   lo elimina.
5. **Retraso.** El factor de efecto de extremo y la corrección de Dag–Sørensen son explícitos y están retrasados una pasada.
6. **Muestreo y configuración.** Las ejecuciones IEA de §3.2–§3.6 usan muestreo en anillo y ninguna corrección de punta cercana (Tabla 1.3); las dos definiciones
   de muestreo dan una potencia del rotor distinta (§3.7). El reescalado del Reynolds de la resistencia está activo en todas las ejecuciones (§1.4.4) con un efecto sobre las cargas
   que no se ha cuantificado.
7. **No modelado en Phase VI:** paredes del túnel (bloqueo), torre y góndola (§1.4.8), guiñada (el generador de casos no produce flujo con guiñada).

La lista de desviaciones del código respecto de las formulaciones citadas, con el estado «por corregir o cuantificar», es el App. A.5.

---

## Resumen

- Ambos modelos son representaciones de fuerza de volumen por elemento de pala: una polar 2-D evaluada con la velocidad de CFD en el elemento, la
  fuerza proyectada con una gaussiana de ancho $\epsilon=2\sqrt[3]{V}$ (ALM: un punto; ASM: cinco franjas a lo largo de la cuerda, mismo ancho). La Tabla 1.2
  da la definición de producción y la Tabla 1.3 los puntos en que se diferencian las ejecuciones IEA.
- El ancho que impone la malla es grande frente a la cuerda ($\epsilon/c$ = <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f --> a <!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f --> en la malla de Phase VI, $\epsilon/h=2$ en todas las mallas), de modo que la
  inducción suavizada y la curvatura virtual del modelo de línea sobrecargan la punta; dos correcciones derivadas (Dag–Sørensen, $F_{Cl}$ de
  Trigaux) las abordan, el factor de punta de Glauert está desactivado y la pérdida de cubo de Prandtl activada.
- $F_{Cl}$ está tabulado para $\sigma=c/4$ y se aplica con $\epsilon/c\approx1$–1.65: la corrección no tiene parámetros libres, pero su transferencia a
  este ancho es una extrapolación.
- Las ejecuciones IEA de §3.2–§3.6 no son la definición de producción (muestreo en anillo, sin $F_{Cl}$); §3.7 la ejecuta en tres rotores. La polar de
  sustentación no se reescala por Reynolds en ningún caso; la de resistencia sí.
- Frente al BEM de AeroDyn, OLAF y SOWFA, el modelo añade la estela resuelta y la física del ancho de la actuadora; las formulaciones comparten la
  limitación de la línea sustentadora, de modo que una referencia con la misma polar prueba la implementación, no la polar. El ASM está implementado y es
  equivalente al ALM en Phase VI por construcción.

*Bibliografía: references.md. Historial, desviaciones, la tabla comparativa completa y procedencia: App. A.*
