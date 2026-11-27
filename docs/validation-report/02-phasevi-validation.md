# 2. Phase VI: the model against the NREL UAE experiment (sequences S and H)

**Question and answer.** *Question:* does turbinesFoam (actuator line model ALM and actuator surface model ASM, production
definition of Section 1) reproduce the measured loads of the NREL Unsteady Aerodynamics Experiment (UAE) Phase VI rotor
[Hand2001], and where does it stop doing so? *Answer:* power and thrust agree with the measurement within the engineering
criterion (±10 %) at 5–7 m/s (12 of 12 independent comparisons, mean power error −3.7 %); they agree only partly at 8–10 m/s
(power 3 of 6, thrust 4 of 6) and not at all in stall (power errors of −31 to −86 %). The ASM equals the ALM on this rotor by
construction. Four qualifications travel with every number: the production definition was chosen after comparing variants on
these same data (§2.1); the experiment carries no quantified uncertainty here (§2.2.3); the run uses one mesh and one time step,
and the projection width ε is the main numerical uncertainty (§2.8); and the chordwise pressure comparison is a consistency check
of the element state, not a validation of surface pressure (§2.6). Provenance of every table and figure, data used and data lost:
App. B.

## 2.1 Question and acceptance criterion

The reference is the Phase VI wind-tunnel campaign [Hand2001], the standard benchmark for blade loads on a stall-regulated
two-bladed rotor. The comparison covers measured shaft power, shaft torque, aerodynamic thrust, root flap moment and, at five
spanwise stations, the pressure-integrated normal and tangential force coefficients $c_n$, $c_t$ and the chordwise pressure
coefficient. $c_n$ and $c_t$ are the force coefficients normal and tangential to the local chord line, made dimensionless with the
local dynamic pressure of each record; $C_P$ and $C_T$ denote rotor power and thrust coefficients.

**Acceptance criterion.** A load *agrees within the criterion* when its relative error $(\text{simulation}-\text{experiment})/
\text{experiment}$ is at most 10 % in absolute value; *partly within* and *outside* are used for sets of comparisons. This is an
engineering criterion, not a statistical test and not an experimental uncertainty. It was fixed in the project's validation
protocol on 12 October 2026, before the runs of the model definitions compared in App. B.7, although results of an earlier
platform on the same rotor had already been seen; the protocol justified it from published prediction spread and the accuracy
expected of an attached-flow model, not from the measurement (App. B.1). The same protocol allowed 15 % for thrust and for the root
station and set no criterion for the outermost station or for 13–25 m/s; this report applies ±10 % uniformly, which is the stricter
choice.

**The configuration was selected on these data.** The production definition compared here is the end point of an iteration
against the same measurements: the pitch reference, the polar (a pressure-drag-only polar was replaced by a total-drag polar
after comparing variants), the Dag–Sørensen (D&S) tip correction and the near-tip correction $F_{C_l}$ were each introduced after
their effect on sequences S and H had been seen (§2.8, App. B.7). The coefficients of $F_{C_l}$ come from the literature table
[Trigaux2024] and were not fitted, but its adoption was motivated by the tip $c_n$ over-load seen in this data set. What follows
is therefore **consistency with the measurements after an a-posteriori configuration choice, not a blind prediction**. Sequences S
and H are not independent tests (same rotor, same tunnel, one blade with and without probes), and the selection did not use S
alone. Data that were not used for any selection and would serve as a hold-out are the pitch sequences (I, T, U, J), the yaw
sequences and the IEA turbines (Section 3).

**How many independent comparisons.** The independent load comparisons are power and thrust at each wind speed and sequence: at
5–7 m/s, 3 speeds × 2 sequences × 2 quantities = 12. Torque is derived from power at the measured rotor speed ($Q=P/\Omega$) and
has the same relative error, so it is stated once here and not counted; the ALM and ASM are two runs of one formulation (§2.4.3)
and are not independent either. Earlier drafts counted 18 comparisons per model by including torque.

## 2.2 The experiment

### 2.2.1 Rotor and sequences

The NREL/NASA-Ames Phase VI rotor is a two-bladed, stall-regulated, upwind rotor of 10.058 m diameter (standard tip,
$R=5.029$ m) with a tapered, twisted S809 blade, hub height 12.192 m, nominally 72 rpm (71.63 rpm synchronous), 0° cone and tilt,
3° tip pitch, tested in the 24.4 m × 36.6 m NASA-Ames test section [Hand2001]. The blade root attaches 0.508 m from the rotation
centre and the cylindrical root extension ends at 0.883 m. The experiment ran as sequences of 30-s records at fixed yaw, pitch
and speed; the time-mean statistics of each record are the NWTC/WDH data set [UAE6data], from which one 0°-yaw row per wind
speed is used here. Both sequences used are at 72 rpm, 0° yaw and 3° tip pitch, with 21 wind speeds each:

| sequence | configuration | use here |
|---|---|---|
| **S** | five-hole probes removed, holes plugged and taped smooth | cleaner blade for the force comparison; primary sequence, full stall curve |
| **H** | blade with the five-hole probes in place | adds the probe flow-angle and root-flap channels (diagnostics) |

*Table 2.1. Sequences S and H.*

| quantity | channel / device | stations | use here |
|---|---|---|---|
| shaft power | ROTPOW | rotor | power |
| shaft torque | LSSTQCOR (corrected low-speed-shaft torque) | rotor | torque (= power/Ω) |
| aerodynamic thrust | EAEROTH | rotor | thrust |
| root flap bending moment | EAERORFB (blade 1, aerodynamic part) | blade root | diagnostic |
| surface pressure | 22 taps per station, integrated to $c_n$, $c_t$, $c_m$ | r/R = 0.30, 0.47, 0.63, 0.80, 0.95 | spanwise coefficients, chordwise $C_p$ |
| local flow angle | five-hole probes (sequence H) | r/R = 0.34, 0.51, 0.67, 0.84, 0.91 | diagnostic |

*Table 2.2. Measured quantities. $c_m$ is not compared because the element output of the solver carries no moment coefficient.*

### 2.2.2 Operating points

The simulated points are S at 5, 6, 7, 8, 9, 10, 13, 15, 20 and 25 m/s and H at 5–10 m/s, at the measured rotor speed of each
record and the air density of each record (App. B.3 lists speed, tip-speed ratio TSR, density and measured loads). The two
sequences differ in the experiment itself by up to 5.0 % in power at the same wind speed:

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

*Table 2.3. Difference S − H of the measured loads at the common wind speeds, in percent. Provenance: App. B.1.*

The difference between the two blade configurations is one indicator of test reproducibility; the repeatability of the raw records is quantified in §2.2.3. It is not an
experimental uncertainty, but at 5.0 % in power it is half the acceptance band.

### 2.2.3 Measurement uncertainty and what limits the comparison

- **The test report gives no combined uncertainty of the compared quantities; one is estimated here from the raw records (Table 2.3a).** The test report [Hand2001] documents the instruments but,
  in the parts consulted, gives no uncertainty for shaft power, torque, thrust or the integrated pressure coefficients. What it
  does state: the blade pitch is controlled within ±0.1°; the sonic anemometers upstream of the rotor, which were used at first
  to set the tunnel speed (later it was set from the measured dynamic pressure and air density), have ±1 % or ±0.05 m/s accuracy;
  and the tunnel blockage, estimated with a method adapted from Glauert's propeller-tunnel theory for unyawed operation, is below
  2 % for all conditions and below 1 % for most. As an order of magnitude, a 1 % error in wind speed corresponds to up to about
  3 % in power if power scales as $U^3$; this is an order of magnitude, not a computed uncertainty. The repeatability, averaging-window
  and blockage terms computed from the raw 30-s files are in Table 2.3a.
- **Record scatter.** Each experimental point of the comparison is the mean of one 30-s record (about 36 rotor revolutions at 72 rpm); the retained
  load tables hold one 0°-yaw record per wind speed. The raw archive holds <!-- BEGIN value:uncertainty/records/min_per_case|d -->1<!-- END value:uncertainty/records/min_per_case|d -->–<!-- BEGIN value:uncertainty/records/max_per_case|d -->4<!-- END value:uncertainty/records/max_per_case|d --> 0°-yaw records per case, from which the record-to-record scatter is computed (Table 2.3a). The test procedure bracketed each
  set of off-yaw points with two 0°-yaw records whose statistics were compared against tolerance levels that the parts consulted
  do not state.
- **Unsteadiness in stall.** In the transitional and stalled regimes the measured flow is separated and unsteady (dynamic stall
  is the phenomenon the experiment was designed to study [Hand2001]); the measurement is a time mean of that flow, the simulation
  a URANS time mean with a quasi-steady polar and no dynamic-stall model. The retained load tables carry no standard deviation;
  the pressure-tap error bars in §2.6 are the only record-to-record spread shown.
- **Wind-tunnel blockage: direction of the effect.** Blockage raises the effective inflow at the rotor above the free-stream
  value, so measured loads are higher than a free-stream computation would give; a free-box simulation is therefore expected to
  read low. The sign matches the mean under-prediction at 5–7 m/s (−3.7 % in power, §2.4); the magnitude was not simulated. The
  geometric rotor-to-test-section area ratio is 8.9 %, which is not the aerodynamic blockage (below 2 % in velocity, above). A
  simulation of the tunnel is a publication-gap item.
- **Tower and nacelle.** The experiment has a tower and a nacelle, with the rotor upwind of both; the simulation has neither.

**Quantified terms.** For every case of the matrix the repeatability of the measured power and thrust is the file-to-file standard deviation of the 0°-yaw records of the raw archive (the in-file standard error where only one record exists); the blockage term is the relative change of the AeroDyn BEM power and thrust for +1 % and +2 % inflow at fixed rotor speed, one-sided because blockage raises the measured load; the window term is the largest change of the simulated mean when the averaging window starts two or four revolutions later (§2.3.3). The combined term is their root-sum-square (k = 1).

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

*Table 2.3a. ALM error in power and thrust, the combined uncertainty (k = 1, percent of the measured value) and whether the error lies within it. Terms by case and method: App. B.8. Provenance: App. B.1.*

The repeatability of the measured power is at most <!-- BEGIN value:uncertainty/attached/power/repeatability_max_pct|.1f -->1.6<!-- END value:uncertainty/attached/power/repeatability_max_pct|.1f --> % at 5–7 m/s (median <!-- BEGIN value:uncertainty/attached/power/repeatability_median_pct|.1f -->0.9<!-- END value:uncertainty/attached/power/repeatability_median_pct|.1f --> %) and that of the thrust at most <!-- BEGIN value:uncertainty/attached/thrust/repeatability_max_pct|.1f -->1.2<!-- END value:uncertainty/attached/thrust/repeatability_max_pct|.1f --> % (median <!-- BEGIN value:uncertainty/attached/thrust/repeatability_median_pct|.1f -->0.4<!-- END value:uncertainty/attached/thrust/repeatability_median_pct|.1f --> %); the blockage bound is up to <!-- BEGIN value:uncertainty/attached/power/blockage_pct|.1f -->7.7<!-- END value:uncertainty/attached/power/blockage_pct|.1f --> % in power and <!-- BEGIN value:uncertainty/attached/thrust/blockage_pct|.1f -->4.6<!-- END value:uncertainty/attached/thrust/blockage_pct|.1f --> % in thrust. At 5–7 m/s the ALM error lies within the combined term in <!-- BEGIN value:uncertainty/attached/power/within_combined|d -->6<!-- END value:uncertainty/attached/power/within_combined|d --> of <!-- BEGIN value:uncertainty/attached/power/n_combined|d -->6<!-- END value:uncertainty/attached/power/n_combined|d --> cases in power and <!-- BEGIN value:uncertainty/attached/thrust/within_combined|d -->4<!-- END value:uncertainty/attached/thrust/within_combined|d --> of <!-- BEGIN value:uncertainty/attached/thrust/n_combined|d -->6<!-- END value:uncertainty/attached/thrust/n_combined|d --> in thrust, and in <!-- BEGIN value:uncertainty/transitional/power/within_combined|d -->0<!-- END value:uncertainty/transitional/power/within_combined|d --> of <!-- BEGIN value:uncertainty/transitional/power/n_combined|d -->6<!-- END value:uncertainty/transitional/power/n_combined|d --> cases in power at 8–10 m/s.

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

*Table 2.3b. Repeatability of power (P) and thrust (T) of each sequence next to the S − H difference of the measured loads (percent). The two sequences are not independent of each other, so the difference is a second proxy, not a second estimate. Provenance: App. B.1.*

The S − H difference of the measured power has an rms of <!-- BEGIN value:uncertainty/sequence_difference/power_rms_attached_pct|.1f -->1.3<!-- END value:uncertainty/sequence_difference/power_rms_attached_pct|.1f --> % over 5–7 m/s (<!-- BEGIN value:uncertainty/sequence_difference/power_rms_pct|.1f -->2.9<!-- END value:uncertainty/sequence_difference/power_rms_pct|.1f --> % over 5–10 m/s) and that of the thrust <!-- BEGIN value:uncertainty/sequence_difference/thrust_rms_attached_pct|.1f -->2.1<!-- END value:uncertainty/sequence_difference/thrust_rms_attached_pct|.1f --> % (<!-- BEGIN value:uncertainty/sequence_difference/thrust_rms_pct|.1f -->2.0<!-- END value:uncertainty/sequence_difference/thrust_rms_pct|.1f --> %). Its largest value is <!-- BEGIN value:uncertainty/sequence_difference/power_max_abs_pct|.1f -->5.0<!-- END value:uncertainty/sequence_difference/power_max_abs_pct|.1f --> % in power.

### 2.2.4 How the comparison is made

The fixed definitions of the comparison script are: dynamic pressure $q=\tfrac12\rho A U^2$ with $A=\pi R^2$; torque
$Q=c_t\,q\,R$; power $P=C_P\,q\,U$ with $C_P=c_t\,\mathrm{TSR}$; thrust $T=$ sum over blades of the blade drag coefficient times
$q$ (blade only, hub excluded); density from the barometric pressure and temperature of each experimental record (ideal gas); error
$=(\text{simulation}-\text{experiment})/\text{experiment}$. TSR is $\Omega R/U$ with the measured rotor speed. The sectional
$c_n$ of the simulation is the element value at the measured station, interpolated along the span.

## 2.3 Numerical set-up

### 2.3.1 Production definition

The elements of the blade model are 84 per blade (nominal spacing 0.05 m). Lift and drag come from the tabulated OSU S809 polar at
$Re=10^6$ with total drag and from cylinder sections at the root. The **polar is rescaled with the element Reynolds number**: a
single-$Re$ table with a declared reference $Re$ is corrected at every step, the drag by the ratio of $(\ln Re-0.407)^{-2.64}$ at
the reference and at the element Reynolds number, the lift by $K=(Re/Re_\mathrm{ref})^n$ with $n$ = `liftReCorrExp`. The production
case sets $n=0$, which switches off only the lift correction; the drag rescaling stays active (Table 2.4). Dynamic stall
[LeishmanBeddoes1989] and rotational augmentation [DuSelig1998; ChaviaropoulosHansen2000] are available but **off**. The 3° pitch
is applied at the tip chord, as defined by the experiment [Hand2001]. The root is treated with a Glauert hub-loss factor
(blade-root radius 0.5083 m), the tip with the D&S induced-velocity correction [DagSorensen2020] (Glauert tip factor off) and the
Trigaux near-tip virtual-camber correction $F_{C_l}$ [Trigaux2024] (3-D kernel, table for $\sigma=c/4$, no fitted coefficient).
Velocity is sampled at the element point (ALM) or averaged over the midpoints of five chordwise strips (ASM). Forces are projected
with a Gaussian of width $\varepsilon$:

- ALM element: $\varepsilon=\max\{2\,m_f\sqrt[3]{V},\;\max(0.25\,c,\;C_d\,c/2)\}$ with $V$ the volume of the cell holding the
  element and $m_f$ the mesh factor (1 in production), so on this mesh $\varepsilon=2h=0.629$ m everywhere along the blade;
- ASM element: $\varepsilon=2\,m_f\sqrt[3]{V}$, the same value; the ASM [YangSotiropoulos2018; Massie2019] distributes each element
  load uniformly over five chordwise strips and carries no resolved chordwise pressure of its own.

### 2.3.2 Mesh, boundary conditions, schemes and solver loop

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

*Table 2.4. Numerical set-up of the production case (S, 7 m/s; the other cases change only wind speed, TSR and sequence).
Values read from the case files. Provenance: App. B.1, B.3.*

Three consequences matter for the interpretation. (i) **One mesh and one time step.** The coarse mesh ($D/32$, $h=0.3143$ m) is the
only level of the production matrix; the tip advances 0.038 m per step ($0.12\,h$) and a revolution takes 835 steps; no mesh or
time-step study exists for this definition. (ii) **The domain is not the tunnel.** All lateral boundaries are slip planes at
$\pm4D$ by $\pm2.5D$ about the hub (the test section is 2.4 $D$ × 3.6 $D$), the inflow is uniform with a low turbulence level
(intensity 0.50 %, length scale 0.70 m, derived from the imposed $k$ and $\omega$), and neither tower nor nacelle is modelled.
(iii) **The projection is wide compared with the blade.**

<!-- BEGIN table:table_stations -->
| r/R | r [m] | chord [m] | element twist [deg] | chord / cell size h (h = D/32 = 0.3143 m) | projection width eps [m] | eps / c | ASM strip width c/5 over h |
|---|---|---|---|---|---|---|---|
| 0.30 | 1.509 | 0.711 | -19.15 | 2.26 | 0.629 | 0.88 | 0.45 |
| 0.47 | 2.364 | 0.625 | -9.41 | 1.99 | 0.629 | 1.01 | 0.40 |
| 0.63 | 3.168 | 0.544 | -5.98 | 1.73 | 0.629 | 1.16 | 0.35 |
| 0.80 | 4.023 | 0.457 | -4.43 | 1.45 | 0.629 | 1.38 | 0.29 |
| 0.95 | 4.778 | 0.381 | -3.35 | 1.21 | 0.629 | 1.65 | 0.24 |
<!-- END table:table_stations -->

*Table 2.5. Blade geometry at the five stations, cell size $h$, projection width $\varepsilon$ and chord $c$ (interpolated from the 84
elements of the production case). Provenance: App. B.1.*

The chord spans 1.2–2.3 cells and the ratio $\varepsilon/c$ lies between 0.88 (r/R 0.30) and 1.65 (r/R 0.95), so $\varepsilon\gtrsim c$
along the whole blade. The guideline $\varepsilon/c\ge0.25$ [Jha2014] is a lower bound and is met by a large margin. For the ASM
the five strips are 0.24–0.45 $h$ wide: the strip-wise distribution is sub-grid, and the ASM tests chord-averaged sampling and the
load shift, not a resolved chordwise surface load.

### 2.3.3 Matrix, averaging window and its convergence

The production matrix is 16 cases × 2 models = 32 runs: sequence S at 5, 6, 7, 8, 9, 10, 13, 15, 20, 25 m/s and sequence H at
5–10 m/s, each 20 revolutions, averaged over **revolutions 12–20** (8 revolutions) after discarding the first 12. A run counts as
settled when the spread of the per-revolution means of power and drag coefficients over the window, (max − min)/mean, is below
1 %; the flag is raised in none of the 16 ALM and none of the 16 ASM runs, and the largest spread of the per-revolution mean $C_P$
in the 16 ALM runs is 0.13 % (Table 2.8). The earlier window of revolutions 4–12 raised the flag in S5, S6, H5 and H6, and
changing to the production window moves the power error of every case by 0.3–1.7 pp, the flagged cases by −1.0 to −1.7 pp:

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

*Table 2.6. Power and thrust error with the earlier and the production averaging window. Provenance: App. B.1.*

The argument that 12–20 suffices is: the criterion (1 %) is a tenth of the acceptance band; the production spread (0.13 %) is
below it by an order of magnitude and below the 0.3–1.7 pp that the window change produced; and the cases whose power moved most
with the window are exactly those that were flagged before. This bounds the drift **inside** the window, not the distance to the
asymptote; if the approach is monotone and decelerating the remaining offset is of the order of the spread or smaller, but no
longer run is retained to show it. The per-revolution histories of the production runs are retained and give the distance of the discard from the level of the window (Fig. 2.0a, Table 2.6a); only the histories of the superseded run directories were lost (App. B.2).

![Per-revolution power coefficient](figures/phasevi/fig_rev_history.png)

*Figure 2.0a. Power coefficient of each revolution of the ALM production runs relative to the mean of the production window (grey), sequences S and H; vertical axis symmetric-logarithmic. Provenance: App. B.1.*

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

*Table 2.6a. Largest range of the per-revolution $C_P$ in the production window and largest change of the mean power (P) and thrust (T) coefficients when the window start is moved earlier (discard 8 or 10), later (14 or 16) or to the window 4..12 of the earlier matrix (applied to the production runs), by regime and model (percent). Per run: App. B.8.*

In the <!-- BEGIN value:history/runs|d -->32<!-- END value:history/runs|d --> production runs the per-revolution $C_P$ range in the window is at most <!-- BEGIN value:history/max_cp_range_pct|.2f -->0.13<!-- END value:history/max_cp_range_pct|.2f --> %, and moving the window start by two or four revolutions changes the mean power by at most <!-- BEGIN value:history/window_later_max_dp_pct|.2f -->0.04<!-- END value:history/window_later_max_dp_pct|.2f --> % and the thrust by at most <!-- BEGIN value:history/window_later_max_dt_pct|.2f -->0.02<!-- END value:history/window_later_max_dt_pct|.2f --> % (earlier starts: <!-- BEGIN value:history/window_earlier_max_dp_pct|.2f -->0.09<!-- END value:history/window_earlier_max_dp_pct|.2f --> and <!-- BEGIN value:history/window_earlier_max_dt_pct|.2f -->0.06<!-- END value:history/window_earlier_max_dt_pct|.2f --> %). Applied to the production runs themselves, the window of the earlier matrix (revolutions 4–12) differs from the production window by at most <!-- BEGIN value:history/window_legacy_max_dp_pct|.1f -->0.8<!-- END value:history/window_legacy_max_dp_pct|.1f --> % in power and <!-- BEGIN value:history/window_legacy_max_dt_pct|.1f -->0.5<!-- END value:history/window_legacy_max_dt_pct|.1f --> % in thrust; Table 2.6 compares two separate matrices.

## 2.4 Integrated loads: power and thrust

### 2.4.1 Loads against wind speed

![Power and thrust against wind speed](figures/phasevi/fig_performance_vs_speed.png)

*Figure 2.1. Power and thrust of the ALM and ASM against the experiment (rows 1 and 3) and their errors (rows 2 and 4; grey
band: ±10 %), sequences S (left) and H (right). Green: attached, 5–7 m/s; amber: transitional, 8–10 m/s; red: stalled,
≥ 13 m/s. The dotted line is the full measured S curve, the grey line the AeroDyn BEM result with different blade inputs (§2.7).
Takeaway: the simulation follows the measurement inside the band up to 7 m/s, leaves it at 8–9 m/s (power) and at 10 m/s
(thrust), and in stall the simulated power falls to 1.2–6.9 kW while the measured power stays between 8 and 11 kW. Provenance:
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

*Table 2.7. Power (kW) and blade thrust (N), experiment and ALM, with the error in percent (`*`: outside ±10 %). Torque has the
same relative error as power and the ASM differs from the ALM by less than 0.5 pp (Table 2.10); both are in App. B.4. Provenance:
App. B.1.*

<!-- BEGIN table:table_totals -->
| group | cases | power | thrust | c_n r/R 0.30 | c_n r/R 0.47 | c_n r/R 0.63 | c_n r/R 0.80 | c_n r/R 0.95 | drift flag raised | max C_P spread per revolution [%] |
|---|---|---|---|---|---|---|---|---|---|---|
| S+H 5-7 (attached) | 6 | 6/6 | 6/6 | 1/6 | 6/6 | 4/6 | 6/6 | 6/6 | 0/6 | 0.13 |
| S+H 8-10 (transitional) | 6 | 3/6 | 4/6 | 0/6 | 0/6 | 4/6 | 6/6 | 6/6 | 0/6 | 0.01 |
| S+H 5-10 | 12 | 9/12 | 10/12 | 1/12 | 6/12 | 8/12 | 12/12 | 12/12 | 0/12 | 0.13 |
| S 13-25 (stalled) | 4 | 0/4 | 0/4 | 0/4 | 1/4 | 1/4 | 3/4 | 3/4 | 0/4 | 0.01 |
<!-- END table:table_totals -->

*Table 2.8. Cases within ±10 %, ALM, by regime (S and H together; torque is not counted separately, §2.1). The last two columns
give the number of runs whose per-revolution spread exceeds 1 % and the largest per-revolution spread of $C_P$ in the group. The
cross-check against the project's summary tool is in App. B.4.*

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

*Table 2.9. Signed mean, mean absolute and maximum absolute error by regime, ALM, S and H together (S only in stall). The ASM
rows and the torque rows are in App. B.4.*

### 2.4.2 Reading the results

- **Attached, 5–7 m/s.** All six cases (S5, S6, S7, H5, H6, H7) are within the criterion in power and thrust: 12 of 12 independent
  comparisons. The mean power error is −3.7 % (largest 7.4 %, H5) and the mean thrust error −2.2 % (largest 8.4 %, S5). H7 is the
  best case (power −2.3 %, thrust +0.8 %, all five stations within the band). The model under-predicts power over the whole
  attached range, of the sign expected from the unsimulated blockage (§2.2.3) but not attributed to it.
- **Transitional, 8–10 m/s.** The mean power error grows to −9.7 % (maximum −15.5 %, S9) and the mean thrust error to −7.4 %
  (maximum −11.9 %, S10). S8 (−10.8 %) is 0.8 pp outside the band, S9 and H9 (−15.5, −14.6 %) are well outside; at 10 m/s the power
  is back inside (−6.1, −3.7 %) while the thrust is not (−11.9, −11.3 %). The agreement of power at 10 m/s is not evidence of
  correct loading: the inboard stations are strongly under-loaded there (§2.5). The measured S power peaks at 9 m/s (10.38 kW)
  and then decreases slightly, whereas the simulated power keeps increasing up to 10 m/s (8.77 → 9.51 kW).
- **Stalled, 13–25 m/s.** Power errors are −30.6, −68.3, −85.8 and −64.8 % and thrust errors −23.7, −27.4, −19.7 and −11.0 %; no
  stalled case is within the criterion. The experiment keeps its power between 7.97 and 11.26 kW from 9 to 25 m/s with a minimum
  at 17 m/s (App. B.4), whereas the simulated rotor loses most of its torque.

### 2.4.3 ALM and ASM

<!-- BEGIN table:table_asm_equivalence -->
| quantity | largest ASM - ALM difference [pp] | case |
|---|---|---|
| power dP | 0.42 | S25 |
| thrust dT | 0.46 | S25 |
| c_n (any station) | 0.58 | S10 r/R 0.30 |
<!-- END table:table_asm_equivalence -->

*Table 2.10. Largest absolute difference ASM − ALM over the 16 cells, in percentage points of the error; per-case values in
App. B.4.*

The ASM reproduces the ALM loads to within these differences. This is the expected result of the formulation and not an
independent confirmation: the ASM uses the same element chain (polar, corrections, end effects) and the same chord-averaged
sampling, and the uniform split of the load over five strips whose width is 0.24–0.45 $h$ is, after the kernel smoothing at
$\varepsilon=2h$, equivalent to a line load. The ASM is **implemented and equivalent to the ALM on Phase VI by construction; no
measurement here distinguishes the two.** Every statement about the ALM in this section holds for the ASM within these
differences. The only place where they separate is the opt-in chordwise deposition of App. B.5, which is not part of the production
definition.

## 2.5 Spanwise loads: $c_n$ at the five stations

![Spanwise cn, sequence S](figures/phasevi/fig_spanwise_cn_S.png)

*Figure 2.2. $c_n$ along the blade, sequence S, 5–10 m/s, ALM and ASM against the measurement (grey: ±10 % of the measurement).
Takeaway: the outboard stations stay on the measurement at all speeds while the inboard stations separate from it as the speed
rises. Sequence H is in App. B.4.*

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

*Table 2.11. Error of the ALM $c_n$ in percent, measured $c_n$ in brackets (`*`: outside ±10 %); the ASM values differ by at most
0.58 pp (Table 2.10). Provenance: App. B.1.*

![Heat map of the c_n error](figures/phasevi/fig_spanwise_cn_error_heatmap.png)

*Figure 2.3. ALM $c_n$ error (left) and ASM − ALM difference (right), 5–10 m/s. Takeaway: errors beyond the band are confined to
r/R 0.30–0.63 and grow with wind speed, and the ASM − ALM difference is below 0.6 pp everywhere.*

Over 5–10 m/s (Tables 2.8, B.8):

- **Outboard stations (r/R 0.80, 0.95)** are the best predicted: both are within the band in 12 of 12 cases; the mean absolute
  error is 3.1 % at r/R 0.80 (maximum 9.8 %) and 4.3 % at r/R 0.95 (maximum 9.0 %). The tip residual is positive at 6–9 m/s (+5.4 to
  +9.0 % at S7, S8, H7, H8) and −6.9 % at S5, 0.0 % at H5.
- **Mid-span (r/R 0.47, 0.63)** are within the band in 6 of 12 and 8 of 12 cases. At r/R 0.47 all failures are 8–10 m/s cases
  (−20.2 to −31.8 %); at r/R 0.63 they are the 5 m/s cases (−10.8, −10.6 %) and S9, H9 (−12.6, −14.5 %).
- **Root station (r/R 0.30)** is within the band in 1 of 12 cases (H7). The error changes sign with the regime: over-prediction
  of +9.8 to +15.7 % at 6–7 m/s, under-prediction at 5 m/s (−10.7, −12.8 %) and from 8 m/s on (−10.6 to −42.5 %). This is the
  signature of the inboard rotational stall delay, which the production definition does not model (rotational augmentation off):
  the measured inboard $c_n$ keeps growing to 1.29–1.40 at 10 m/s while the 2-D polar stalls [DuSelig1998;
  ChaviaropoulosHansen2000]. The good power at 10 m/s is therefore obtained with strongly wrong inboard loading (r/R 0.30 and 0.47:
  −40 and −29 % in S, −43 and −32 % in H).

The tangential coefficient $c_t$ is the difference of two large projections and is close to zero where the flow separates, so a
percentage error is meaningless there; it is shown for completeness in absolute terms in App. B.4 and is not a criterion. At
5–7 m/s it is reproduced to within 0.013 in absolute value at every station.

**Error against the angle of attack.** The element angle of attack of each station (mean over the production window, from the element histories of the run) is paired with the $c_n$ error of the same station in the 16 ALM cases.

![c_n error against angle of attack](figures/phasevi/fig_alpha_cn_error.png)

*Figure 2.3a. ALM $c_n$ error against the window-mean element angle of attack, five stations, 5–25 m/s (grey: ±10 %; dotted: 14°, the limit of the chordwise table, §2.6). Provenance: App. B.1.*

<!-- BEGIN table:table_alpha_threshold -->
| r/R | points | alpha range [deg] | within band up to alpha [deg] | first outside at alpha [deg] | error at first outside [%] | crossing alpha (interpolated) [deg] | points inside above first exit | highest alpha inside band [deg] |
|---|---|---|---|---|---|---|---|---|
| 0.30 | 16 | 2.3-44.3 | - | 2.3 | -10.7 | - | 1 | 8.6 |
| 0.47 | 16 | 3.7-43.0 | 8.4 | 11.3 | -21.0 | 9.7 | 1 | 43.0 |
| 0.63 | 16 | 3.6-38.5 | - | 3.6 | -10.8 | - | 9 | 32.2 |
| 0.80 | 16 | 3.3-33.6 | 16.8 | 20.6 | -20.3 | 17.1 | 2 | 33.6 |
| 0.95 | 16 | 2.8-29.9 | 24.1 | 29.9 | +58.7 | 24.4 | 0 | 24.1 |
<!-- END table:table_alpha_threshold -->

*Table 2.11a. Angle of attack at which each station leaves the ±10 % band: points sorted by angle; last angle inside the band before the first point outside, first point outside and its error, angle at which the line between the two reaches the band edge, and the number of points inside the band above the first exit. Bins: App. B.8. Provenance: App. B.1.*

The stations r/R 0.47, 0.80 and 0.95 first leave the ±10 % band at <!-- BEGIN value:alpha/station_0.47/first_outside_deg|.1f -->11.3<!-- END value:alpha/station_0.47/first_outside_deg|.1f -->°, <!-- BEGIN value:alpha/station_0.80/first_outside_deg|.1f -->20.6<!-- END value:alpha/station_0.80/first_outside_deg|.1f -->° and <!-- BEGIN value:alpha/station_0.95/first_outside_deg|.1f -->29.9<!-- END value:alpha/station_0.95/first_outside_deg|.1f -->°. At r/R 0.30 and 0.63 the first points outside the band lie at <!-- BEGIN value:alpha/station_0.30/first_outside_deg|.1f -->2.3<!-- END value:alpha/station_0.30/first_outside_deg|.1f -->° and <!-- BEGIN value:alpha/station_0.63/first_outside_deg|.1f -->3.6<!-- END value:alpha/station_0.63/first_outside_deg|.1f -->° and later points return inside it, so the error there is not ordered by the angle of attack alone; pooled over the stations, <!-- BEGIN value:alpha/share_within_below_14_pct|.0f -->73<!-- END value:alpha/share_within_below_14_pct|.0f --> % of the points below 14° and <!-- BEGIN value:alpha/share_within_above_14_pct|.0f -->28<!-- END value:alpha/share_within_above_14_pct|.0f --> % of those at or above 14° are within the band (App. B.8).

### 2.5.1 Stall

![Spanwise cn in stall](figures/phasevi/fig_spanwise_cn_S_stall.png)

*Figure 2.4. $c_n$ along the blade in the stalled regime, sequence S. Takeaway: only the outermost stations keep a load near the
measured one; r/R 0.30 is under-loaded by 33–57 % at every stalled speed.*

<!-- BEGIN table:table_stall -->
| case | dP ALM [%] | dT ALM [%] | dc_n 0.30 [%] | dc_n 0.47 [%] | dc_n 0.63 [%] | dc_n 0.80 [%] | dc_n 0.95 [%] |
|---|---|---|---|---|---|---|---|
| S13 | -30.6 | -23.7 | -57.0 | -28.6 | -30.0 | -9.4 | +2.3 |
| S15 | -68.3 | -27.4 | -53.4 | -20.6 | -29.3 | -20.3 | +0.5 |
| S20 | -85.8 | -19.7 | -42.8 | -10.3 | -3.0 | -9.4 | +6.8 |
| S25 | -64.8 | -11.0 | -32.6 | -2.3 | +10.7 | +5.7 | +58.7 |
<!-- END table:table_stall -->

*Table 2.12. Stalled cases: ALM power and thrust errors and the $c_n$ errors at the five stations (percent). Provenance: App. B.1.*

The tip station stays close to the measurement at 13–20 m/s (+0.5 to +6.8 %) and r/R 0.80 is at −9.4, −20.3 and −9.4 % (S13, S15,
S20), while the inboard stations are under-loaded by 53–57 % (r/R 0.30), 21–29 % (r/R 0.47) and 29–30 % (r/R 0.63) at 13–15 m/s,
which accounts for the power deficit; at 25 m/s the tip overshoots (+58.7 %).

## 2.6 Chordwise pressure: a consistency check of the element state

Neither the ALM nor the ASM resolves the pressure on the blade surface: both apply a force to the flow and return the element load.
The chordwise $C_p$ is therefore **reconstructed** in post-processing: the S809 viscous–inviscid pressure table (XFOIL, $Re=10^6$)
is interpolated at the element angle of attack of the ALM and scaled to the element $c_n$, and compared with the 22 taps of each
station. The agreement is the product of the $c_n$ error (§2.5) and the fidelity of the 2-D table shape, so it measures how well the
element state (angle of attack, $c_n$) represents the measured loading; it is **not a validation of a CFD pressure** and is kept out
of the headline validity statement. The table is valid for angles of attack up to 14°; stations beyond that are flagged and
excluded from the in-validity statistics.

![Chordwise Cp at S7](figures/phasevi/fig_chordwise_S7.png)

*Figure 2.5. Chordwise $C_p$, S 7 m/s, five stations: taps (markers with the standard deviation of the record) and the
α-scaled reconstruction (lines). Takeaway: at 7 m/s the reconstruction follows the measured shape at every station, with a case
RMS of 0.20 (upper) and 0.13 (lower surface) and a centre-of-pressure error of 0.01 chord. Other cases in App. B.5.*

![Chordwise Cp at S10](figures/phasevi/fig_chordwise_S10.png)

*Figure 2.6. S 10 m/s. Takeaway: the three outer stations are still reproduced, the two inboard stations (α = 19.7° and 16.9°) are
separated and the reconstruction fails there (case RMS 0.96 upper, 0.73 lower over all stations; 0.34 and 0.20 over the three
in-validity stations).*

<!-- BEGIN table:table_chordwise_pooled -->
| selection | runs | stations | RMS up | RMS lo | \|xcp err\| | \|cpmin err\| |
|---|---|---|---|---|---|---|
| all stations | 12 | 60 | 0.32 | 0.24 | 0.03 | 0.55 |
| stations inside the attached validity | 12 | 54 | 0.21 | 0.14 | 0.02 | 0.24 |
<!-- END table:table_chordwise_pooled -->

*Table 2.13. Pooled over the 12 runs: RMS of $\Delta C_p$ at the taps (upper, lower), absolute error of the centre of pressure
$x_{cp}/c$ and of the suction peak. Per-case statistics and the angle-of-attack table are in App. B.5.*

<!-- BEGIN table:table_chordwise_stations -->
| r/R | valid | of | RMS up | RMS lo | x_cp/c exp | \|xcp err\| | \|cpmin err\| | RMS up (all) | RMS lo (all) |
|---|---|---|---|---|---|---|---|---|---|
| 0.30 | 8 | 12 | 0.26 | 0.15 | 0.281 | 0.033 | 0.30 | 0.47 | 0.35 |
| 0.47 | 10 | 12 | 0.22 | 0.11 | 0.289 | 0.028 | 0.14 | 0.58 | 0.41 |
| 0.63 | 12 | 12 | 0.26 | 0.13 | 0.294 | 0.020 | 0.28 | 0.26 | 0.13 |
| 0.80 | 12 | 12 | 0.13 | 0.11 | 0.289 | 0.014 | 0.20 | 0.13 | 0.11 |
| 0.95 | 12 | 12 | 0.15 | 0.18 | 0.281 | 0.026 | 0.20 | 0.15 | 0.18 |
<!-- END table:table_chordwise_stations -->

*Table 2.14. Per station, in-validity stations (RMS also over all stations). Provenance: App. B.1.*

Where the table is valid the reconstruction has an RMS $\Delta C_p$ of 0.21 (upper) and 0.14 (lower), locates the centre of
pressure to 0.02 chord and the suction peak to 0.24 in $C_p$; the outer stations are the best (RMS 0.13–0.15 at r/R 0.80 and 0.95),
the inboard ones the worst (0.22–0.26 upper at r/R 0.30–0.63). Including the stalled stations the RMS rises to 0.32 and 0.24 and
the suction-peak error to 0.55. The error grows with wind speed because the element angle of attack does (from 2.3–3.7° at 5 m/s to
9.2–19.7° at 10 m/s, App. B.5).

**Caveat: element angle against probe angle.** The ALM element angle of attack is 1.4–8.9° below the angle read by the five-hole
probes (§2.9). The reconstruction uses the element angle, so a systematic angle difference of the size shown in Table 2.19 would
shift the reconstructed pressure shape; the difference is attributed to the blade-induced upwash at the probe, but no
upwash-corrected probe angle exists to settle it.

## 2.7 Context: AeroDyn BEM and published Phase VI computations

### 2.7.1 The OpenFAST AeroDyn BEM

As a code-to-code reference the same operating points were run with the OpenFAST AeroDyn blade-element-momentum model (steady
BEM, `Wake_Mod = 1` [OpenFAST-AD]) and the S809 airfoil data. **The BEM does not use the inputs of the production definition:** it
was run with an earlier blade input set (tip-pitch reference geometry, Glauert tip factor on, no near-tip correction), so the
comparison indicates what a steady engineering model achieves with the same airfoil data, not what the production definition would
give as a BEM.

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

*Table 2.15. Power and thrust error of the BEM and of the ALM against sequence S at the matrix speeds, and the difference
ALM − BEM in percentage points (positive: the ALM is closer to the measurement from above; negative: the ALM is farther below).
The BEM at all 21 S speeds is in App. B.4. Provenance: App. B.1.*

The ALM is comparable with the BEM in the attached range (power −4.8, −1.5, −2.2 % against −7.4, −3.5, −2.8 % at 5, 6, 7 m/s). It
is **worse** than the BEM in the transitional range (power 1.7–4.4 pp, thrust 2.5–4.0 pp below it at 8–10 m/s) and **worse in stall
by 10.8 to 26.9 pp in power** (−30.6 against −19.8 % at 13 m/s, −68.3 against −46.6 % at 15 m/s, −85.8 against −67.3 % at 20 m/s,
−64.8 against −37.9 % at 25 m/s) and by 5.6–21.4 pp in thrust. The stall deficit is therefore **not** simply a limitation of the 2-D
polar that the BEM shares: part of it is common to both models (the BEM also under-predicts the stalled power by 20–67 %), but an
additional 11–27 pp is specific to the CFD-coupled model; Table 2.15a splits it, at the inputs of the BEM, into the ALM, the near-tip correction and the averaging window. Candidates for
the part that remains, none tested in stall: the root treatment; the
projection width and velocity sampling; URANS separation prediction; and the missing rotational augmentation. The BEM inputs
differ from the production inputs, which limits what Table 2.15 can show; Table 2.15a uses the v1.3 ALM, which shares the pitch reference and the total-drag polar of the BEM.

<!-- BEGIN table:table_bem_decomposition -->
| case | dP BEM [%] | P: ALM v1.3 - BEM [pp] | P: near-tip, v1.4 - v1.3 [pp] | P: window 12..20 - 4..12 [pp] | dP production [%] | dT BEM [%] | T: ALM v1.3 - BEM [pp] | T: near-tip, v1.4 - v1.3 [pp] | T: window 12..20 - 4..12 [pp] | dT production [%] |
|---|---|---|---|---|---|---|---|---|---|---|
| S5 | -7.4 | +6.6 | -2.3 | -1.6 | -4.8 | -9.5 | +4.0 | -2.5 | -0.5 | -8.4 |
| S6 | -3.5 | +5.2 | -2.2 | -1.0 | -1.5 | +0.1 | +3.3 | -2.6 | -0.3 | +0.4 |
| S7 | -2.8 | +3.5 | -2.3 | -0.6 | -2.2 | +1.6 | +2.1 | -2.8 | -0.1 | +0.8 |
| S8 | -9.0 | +1.2 | -2.6 | -0.4 | -10.8 | -1.6 | +0.6 | -3.0 | -0.1 | -4.1 |
| S10 | -1.7 | -0.6 | -3.5 | -0.3 | -6.1 | -7.9 | -0.7 | -3.3 | -0.0 | -11.9 |
| S13 | -19.8 | -3.7 | -6.7 | -0.4 | -30.6 | -18.1 | -2.4 | -3.2 | -0.0 | -23.7 |
| S15 | -46.6 | -9.3 | -11.8 | -0.5 | -68.3 | -20.2 | -4.3 | -2.8 | -0.0 | -27.4 |
| S20 | -67.3 | -5.6 | -12.2 | -0.7 | -85.8 | -9.8 | -8.3 | -1.6 | +0.0 | -19.7 |
| S25 | -37.9 | -12.3 | -13.9 | -0.7 | -64.8 | +10.4 | -19.9 | -1.5 | +0.0 | -11.0 |
<!-- END table:table_bem_decomposition -->

*Table 2.15a. Error of the production definition against sequence S split into steps (percent of the measurement for the BEM and for the production error, percentage points for the steps): the AeroDyn BEM; the ALM of definition v1.3 minus the BEM (same pitch reference and total-drag polar; Glauert tip factor in the BEM, Dag–Sørensen correction in the ALM); the near-tip correction (v1.4 minus v1.3, revolutions 4–12 in both); the averaging window (production, revolutions 12–20, minus v1.4 at 4–12). Cases with a BEM point and the three ALM versions. Provenance: App. B.1.*

![Decomposition of the S error](figures/phasevi/fig_bem_decomposition.png)

*Figure 2.6a. The steps of Table 2.15a for each S case, power (left) and thrust (right) (grey: ±10 %). Provenance: App. B.1.*

In stall (S13–S25) the BEM has a mean power error of <!-- BEGIN value:bem/stalled/power_bem_mean_pct|+.1f -->-42.9<!-- END value:bem/stalled/power_bem_mean_pct|+.1f --> % against <!-- BEGIN value:bem/stalled/power_production_mean_pct|+.1f -->-62.4<!-- END value:bem/stalled/power_production_mean_pct|+.1f --> % for the production definition, so <!-- BEGIN value:bem/stalled/power_bem_share_pct|.0f -->69<!-- END value:bem/stalled/power_bem_share_pct|.0f --> % of the mean gap is shared with the BEM. The ALM at the inputs of the BEM adds <!-- BEGIN value:bem/stalled/power_alm_minus_bem_mean_pp|+.1f -->-7.7<!-- END value:bem/stalled/power_alm_minus_bem_mean_pp|+.1f --> pp, the near-tip correction <!-- BEGIN value:bem/stalled/power_neartip_mean_pp|+.1f -->-11.2<!-- END value:bem/stalled/power_neartip_mean_pp|+.1f --> pp and the averaging window <!-- BEGIN value:bem/stalled/power_window_mean_pp|+.1f -->-0.6<!-- END value:bem/stalled/power_window_mean_pp|+.1f --> pp.

### 2.7.2 Published Phase VI computations

| work | method and case | reported result | relation to this report |
|---|---|---|---|
| [Trigaux2024Thesis] | ALM, Phase VI S, 6 m/s, 3° pitch, $\sigma/c$ = 1/4, 1/2, 1; domain with the tunnel area ratio (≈10 %); ≈170 points per $D$; 600 steps per revolution | experiment $C_P$ = 0.379, $C_T$ = 0.519. BEM: $C_P$ −8.6 %. ALM uncorrected: $C_P$ +2.4, +5.2, +9.3 %, $C_T$ +5.8, +7.7, +10.2 %; with the near-tip correction: $C_P$ −3.0, −2.2, −0.9 %, $C_T$ +0.6, +1.4, +2.2 % | S6 here: power −1.5 %, thrust +0.4 % (Table 2.7); same size of error with a finer mesh, a different thrust definition and a tunnel-area-matched domain |
| [Churchfield2017] | ALM and an advanced actuator line with anisotropic projection, Phase VI H, 7 m/s, 71.9 rpm, 3° pitch, actuator tower model; cells 0.05–0.1 m; $\Delta t$ = 2.5 ms | $c_n$, $c_t$ not well predicted inboard of r/R ≈ 0.4–0.5, slightly over-predicted outboard; power over-predicted and dependent on $\varepsilon$, mesh and sampling (width tuned to match the measured 6 kW) | H7 here: inboard also poorly predicted (r/R 0.30 at +9.8 %, Table 2.11), outboard within 6 %, power −2.3 % (under-predicted); different projection, mesh and tower |
| [Jha2014] | ALM, Phase VI, 7 m/s, $\varepsilon/\Delta_\mathrm{grid}$ constant, $\varepsilon/c$ constant and elliptic $\varepsilon/c^*$; 480 steps per revolution | grid-based $\varepsilon$ over-predicts tip loads; tuning $\varepsilon$ can match power and thrust with a wrong spanwise shape | consistent with the tip $c_n$ over-load of the definition before the near-tip correction (App. B.7) |
| [DagSorensen2020] | ALM with the D&S correction, Phase VI loads against BEM | corrected loads close to BEM; experiment deliberately not used | the correction used here; no experimental comparison in that paper |
| [BurgosTafur2020] | blade-resolved RANS ($k$–$\omega$ SST, OpenFOAM), Phase VI S 7 m/s and a standstill case, to calibrate rotational augmentation | good agreement of the inboard $C_p$; RANS noted as not the most suitable approach for extensive separation | inboard behaviour is where the production definition is weakest; a rotational-augmentation calibration is the usual remedy [OuakkiArbaoui2023] |

*Table 2.16. Published Phase VI computations available in the project's paper library and what they report. Values are as quoted by the
authors under their own set-ups; none is a like-for-like comparison. Only works in the library are listed.*

Only one of these works ([Trigaux2024Thesis]) gives integrated-load errors against the measurement at a speed also run here, and
its errors at 6 m/s are of the same size as those of Table 2.7. **Positioning against the published Phase VI computations over the
full 5–25 m/s range is missing:** the NREL blind comparison of Phase VI predictions, which the test report cites [Hand2001], and
published ALM or blade-resolved power curves for sequence S are not in the library, so no statement is made about where the −3.7 %
mean power error at 5–7 m/s or the stalled errors rank among them. This is a publication-gap item (Section 4).

## 2.8 Sensitivity and model-selection history

### 2.8.1 Projection width ε: the main numerical uncertainty

The projection width is the parameter on which an ALM result depends most; [Churchfield2017] report the same dependence of Phase VI
power on width, mesh and sampling. The only study of it available for this rotor uses an early definition (sequence H, 7 m/s, four
revolutions, average of revolutions 4–12, ASM with mesh factor 0.5–4; the runs are not converged and only their relative behaviour
is meaningful):

<!-- BEGIN table:table_projection_width -->
| run (H 7 m/s, rev 4..12) | eps/h | dP [%] | dT [%] |
|---|---|---|---|
| ALM, meshFactor 1 | 2.0 | -10.8 | -0.5 |
| ASM, meshFactor 0.5 | 1.0 | -13.8 | -2.4 |
| ASM, meshFactor 1 | 2.0 | -10.7 | -0.4 |
| ASM, meshFactor 2 | 4.0 | -9.1 | -0.0 |
| ASM, meshFactor 4 | 8.0 | -6.2 | -0.4 |
<!-- END table:table_projection_width -->

*Table 2.17. Projection-width sensitivity of an early definition (H, 7 m/s, revolutions 4–12). Provenance: App. B.1.*

![Projection-width sensitivity](figures/phasevi/fig_projection_width.png)

*Figure 2.7. ASM power and thrust error against $\varepsilon/h$. Takeaway: the power error rises monotonically by 7.6 pp (−13.8 to
−6.2 %) as $\varepsilon/h$ goes from 1 to 8, an effect as large as the model differences interpreted in §2.8.2, while the thrust
error moves by at most 2.4 pp.*

The frozen definition ($\varepsilon/h=2$) was not tuned towards the data, but the sensitivity is large and its study is
incomplete, for four reasons. The study is on an early definition, so the −10.7 % at $\varepsilon/h=2$ is not the production
value; it is four revolutions and not converged; there is no mesh-refinement study at fixed $\varepsilon/c$; and $\varepsilon/c\gtrsim1$
on the production mesh (Table 2.5) lies outside the range where the correction tables and the published guidelines were
derived ($F_{C_l}$ is tabulated for $\sigma/c=1/4$, whereas $\varepsilon$ is 3.5–6.6 times that width, or 2.5–4.7 times if $\sigma$ and
$\varepsilon$ differ by the $\sqrt2$ of the Gaussian normalisation, a convention not re-verified). In the thesis where the table
originates, the corrected $C_P$ of Phase VI S6 changes from −3.0 to −0.9 % for $\sigma/c$ from 1/4 to 1 [Trigaux2024Thesis], which
suggests, but does not show, a mild sensitivity of the correction itself. A mesh and time-step study with the production
definition, at fixed $\varepsilon/c$ and at fixed $\varepsilon/h$, is the first numerical item for a publication.

### 2.8.2 How the production definition was reached

The comparison in App. B.7 uses the runs that are still retained. In one sentence: the step from the first retained definition
to the second removed the pitch-reference defect (blade mounted 1.8° too close to stall), and the step to the production
definition reduces the tip over-load at a cost of 2–3 pp of power:

<!-- BEGIN table:table_versions_summary -->
| version | dP S5 [%] | dP S7 [%] | dP S8 [%] | dP H7 [%] | dc_n 0.95 S8 [%] | dc_n 0.95 H7 [%] |
|---|---|---|---|---|---|---|
| v1.2 | +26.5* | -2.1 | -19.9* | -2.2 | -30.8* | -14.3* |
| v1.3 | -0.8 | +0.7 | -7.8 | +0.6 | +25.4* | +23.5* |
| v1.4 (rev 4..12) | -3.1 | -1.6 | -10.4* | -1.7 | +5.9 | +5.6 |
<!-- END table:table_versions_summary -->

*Table 2.18. Power error (S5, S7, S8, H7) and tip $c_n$ error (S8, H7) of the three retained model definitions (v1.2, v1.3, v1.4 =
production; the last at revolutions 4–12, as the others); `*`: outside ±10 %. Definitions, windows and the v1.2 ablations:
App. B.7.*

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

*Table 2.18a. The same versions split by sequence and regime, over the cases common to every version of the group: mean and mean absolute power and thrust error, mean $c_n$ error at the root and tip stations and the number of $c_n$ values within ±10 % (percent). Sequence H has one retained case. Provenance: App. B.1.*

Over the common cases S5–S8 the mean absolute power error is <!-- BEGIN value:versions/S_5-10/v1.2/mean_abs_dp_pct|.1f -->15.5<!-- END value:versions/S_5-10/v1.2/mean_abs_dp_pct|.1f --> % (v1.2), <!-- BEGIN value:versions/S_5-10/v1.3/mean_abs_dp_pct|.1f -->2.7<!-- END value:versions/S_5-10/v1.3/mean_abs_dp_pct|.1f --> % (v1.3) and <!-- BEGIN value:versions/S_5-10/v1.4_rev12..20/mean_abs_dp_pct|.1f -->4.8<!-- END value:versions/S_5-10/v1.4_rev12..20/mean_abs_dp_pct|.1f --> % (production); H7, the only H case retained in every version, has <!-- BEGIN value:versions/H_5-10/v1.2/mean_abs_dp_pct|.1f -->2.2<!-- END value:versions/H_5-10/v1.2/mean_abs_dp_pct|.1f -->, <!-- BEGIN value:versions/H_5-10/v1.3/mean_abs_dp_pct|.1f -->0.6<!-- END value:versions/H_5-10/v1.3/mean_abs_dp_pct|.1f --> and <!-- BEGIN value:versions/H_5-10/v1.4_rev12..20/mean_abs_dp_pct|.1f -->2.3<!-- END value:versions/H_5-10/v1.4_rev12..20/mean_abs_dp_pct|.1f --> %. In stall (S13–S25) the mean absolute power error is <!-- BEGIN value:versions/S_13-25/v1.3/mean_abs_dp_pct|.1f -->50.6<!-- END value:versions/S_13-25/v1.3/mean_abs_dp_pct|.1f --> % for v1.3 and <!-- BEGIN value:versions/S_13-25/v1.4_rev12..20/mean_abs_dp_pct|.1f -->62.4<!-- END value:versions/S_13-25/v1.4_rev12..20/mean_abs_dp_pct|.1f --> % for the production definition.

The history is the reason for the qualification of §2.1: each definition was adopted after its comparison with S and H.

## 2.9 Diagnostics: probe flow angle and root flap moment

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

*Table 2.19. ALM element angle of attack minus the five-hole-probe angle at the five probe stations (degrees; negative: the probe
reads higher), sequence H. Provenance: App. B.1.*

The ALM element angle is 1.4–8.9° below the probe angle, with a mean difference that grows from 2.4° at 5 m/s to 5.9° at 10 m/s, and
the station r/R 0.51 reads anomalously high in the measurement at every speed. The probes sit ahead of the leading edge and read
the upwash of the blade, and the repository holds no upwash correction, so the probe angle is a diagnostic and **not a validation
metric**; the difference is stated as a caveat of §2.6 and of the claims in the README abstract. The blade-1 root flap moment (App. B.6) is
always under-predicted (−4.9 to −13.1 %, 3 of 6 cases within the criterion) and is informational: the gauge radius is assumed and the
simulated moment contains aerodynamic loads only.

## 2.10 Validity range and limits

### 2.10.1 Regimes

The regime of each wind speed is the flow state (attached, transitional, stalled) and the agreement is stated separately. The
maximum element angle of attack of sequence S is the diagnostic of the regime.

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

*Table 2.20. Regime table: agreement in power, torque and thrust of both sequences (ALM) and the number of stations whose $c_n$ is
within the band. Provenance: App. B.1.*

| regime | wind speed | element α (S, maximum over stations) | what the data support |
|---|---|---|---|
| **attached**, within criterion | 5–7 m/s | 3.7–8.7° | power and thrust within 10 % in S and H (mean absolute error 3.7 % power, 2.9 % thrust); $c_n$ within the band at r/R 0.47–0.95 except the 5 m/s mid-span (−10.6, −10.8 %); chordwise case RMS 0.09–0.20 (upper), 0.11–0.13 (lower) |
| **transitional**, partly within criterion | 8–10 m/s | 12.3–19.7° | power −10.8 / −15.5 / −6.1 % (S8, S9, S10), thrust to −11.9 %; inboard $c_n$ under-predicted by 10.6–42.5 %; r/R 0.30 (9–10 m/s) and 0.47 (10 m/s) leave the validity of the $C_p$ table |
| **stalled**, outside criterion | 13–25 m/s | <!-- BEGIN value:alpha/regimes/stalled/s_max_lo_deg|.1f -->27.5<!-- END value:alpha/regimes/stalled/s_max_lo_deg|.1f -->–<!-- BEGIN value:alpha/regimes/stalled/s_max_hi_deg|.1f -->44.3<!-- END value:alpha/regimes/stalled/s_max_hi_deg|.1f -->° | power −30.6 to −85.8 %, thrust −11.0 to −27.4 %, inboard $c_n$ −20 to −57 % |

*Table 2.21. Regime summary.*

### 2.10.2 Limits with numbers

| limit | evidence for / against | where |
|---|---|---|
| Low angle of attack (5 m/s, α ≤ 3.7°) | power −4.8 / −7.4 %, thrust −8.4 / −7.0 %, $c_n$ at r/R 0.30 and 0.63 below −10 % in S5 and H5: a uniform lift deficit of the S809 polar at low α | Tables 2.7, 2.11 |
| Inboard region (r/R 0.30) | $c_n$ within the band in 1 of 12 cases; +9.8 to +15.7 % at 6–7 m/s, −10.6 to −42.5 % from 8 m/s: rotational effects not modelled; the ablation with rotational augmentation (App. B.7) improves stalled S8 and over-loads the root in attached flow | Table 2.11, App. B.7 |
| Transitional 8–10 m/s | power outside at S8, S9, H9, thrust at S10, H10; ALM below the BEM by 1.7–4.4 pp in power | Tables 2.7, 2.15 |
| Deep stall ≥ 13 m/s | power −30.6 to −85.8 %, thrust −11.0 to −27.4 %; BEM (different inputs) also low (−19.8 to −67.3 % at the matrix speeds) but 11–27 pp closer in power | Tables 2.7, 2.12, 2.15 |
| Blade tip | $c_n$ at r/R 0.95 within the band in 12 of 12 attached and transitional cases with $F_{C_l}$ (mean absolute error 4.1 % at 5–7 m/s, 4.4 % at 8–10 m/s); +58.7 % at 25 m/s; $F_{C_l}$ is a fixed factor derived for attached flow and for $\sigma=c/4$ | Tables 2.9, 2.12, 2.18 |
| Chordwise $C_p$ | a consistency check of the element state, not a pressure validation; usable for α ≤ 14° (54 of 60 stations in S and H 5–10 m/s) | §2.6 |
| ASM | equal to the ALM in loads (≤ 0.58 pp), no pressure of its own; no measurement distinguishes it from the ALM | Table 2.10 |
| Probe angle, root flap | element α 1.4–8.9° below the probe, not upwash-corrected; root flap −4.9 to −13.1 %, gauge radius assumed | §2.9 |
| Wind-tunnel blockage | not simulated (free box with slip boundaries); aerodynamic blockage of the experiment < 2 % in velocity; the expected direction is a low simulated load | §2.2.3 |
| Numerical resolution | one mesh ($D/32$), one time step (1 ms), $\varepsilon/c\approx0.9$–1.7; ε study incomplete | §2.3.2, §2.8.1 |
| Experimental uncertainty | not quantified here; S–H difference up to 5.0 % in power; single record per speed | §2.2.3 |
| Single realisation | one deterministic URANS run per cell | §2.3.3 |
| Not simulated | yaw, pitch sequences I/T/U/J, unsteady and parked conditions, dynamic stall, tower and nacelle | §2.1, §2.3 |

*Table 2.22. Limits of the validity range.*

### 2.10.3 Statement of validity

The ALM and ASM of turbinesFoam, with the production definition, **agree with the Phase VI measurements within the ±10 %
criterion** for power and thrust at 5–7 m/s in both sequences (12 of 12 independent comparisons), for $c_n$ at r/R 0.80 and 0.95
over 5–10 m/s (12 of 12 each) and at r/R 0.47–0.63 over most of the attached range, and the reconstructed chordwise pressure shape
of the outer stations is consistent with the taps (RMS 0.13–0.15) while the element angle of attack is below 14°. This is
consistency after an a-posteriori configuration choice on the same data, without a quantified experimental uncertainty and with one
mesh. The model **must not be used quantitatively** at the root station, at 8–10 m/s (partly within the criterion) or above
10 m/s (outside it).

## Summary

- Power and thrust agree within ±10 % at 5–7 m/s (12 of 12 independent comparisons, mean power error −3.7 %, mean thrust error
  −2.2 %); 8–10 m/s is partly within the criterion (power 3 of 6, thrust 4 of 6); stalled speeds are outside it (power −31 to −86 %).
- The outboard stations (r/R 0.80, 0.95) are within the criterion in $c_n$ at 5–10 m/s; the inboard stations are under-loaded from
  8 m/s on because rotational augmentation is off, and the ALM is 11–27 pp below the BEM in stalled power.
- The ASM is equivalent to the ALM on this rotor by construction (≤ 0.46 pp in loads, ≤ 0.58 pp in $c_n$).
- The result is consistency after an a-posteriori configuration choice on S and H; the experiment has no quantified uncertainty
  here, blockage is not simulated, and the projection width ε ($\varepsilon/c\approx0.9$–1.7, one mesh, one time step) is the main
  numerical uncertainty.
- Positioning against published Phase VI computations over 5–25 m/s is missing (only one library work reports a comparable
  error at one speed).
- Chordwise $C_p$ is a consistency check, and the probe-angle difference (1.4–8.9°) is an open caveat.

References used: every bracketed key is defined in [references.md](references.md).
