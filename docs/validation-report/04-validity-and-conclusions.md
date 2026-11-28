# 4 Viability for scientific production

**Question and answer.** *Question:* can the turbinesFoam actuator line (ALM) and actuator surface (ASM) be used to produce results for a scientific publication, for which uses, and what would a referee still ask for? *Answer:* for steady, uniform, aligned, attached flow on a stall-regulated rotor, yes, conditionally and as a consistency result (no mesh or time-step convergence study of the production definition exists): with the production definition (§1.2, Table 1.2) power and thrust at 5–7 m/s on the NREL Phase VI rotor are within ±10 % of the measurement in <!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> of <!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> independent comparisons, and the outer-span normal force up to 10 m/s. Not for stalled flow, the root station, large-rotor power (+<!-- BEGIN value:iea/multigeom/headline/alm_point/cp_top_min_pct|.1f -->15.0<!-- END value:iea/multigeom/headline/alm_point/cp_top_min_pct|.1f --> to +<!-- BEGIN value:iea/multigeom/headline/alm_point/cp_top_max_pct|.1f -->20.2<!-- END value:iea/multigeom/headline/alm_point/cp_top_max_pct|.1f --> % over the top of the OLAF interval on the IEA 3.4, 15 and 22 MW rotors), or anything involving the wake or a flexible blade, which this report does not test. The configuration was chosen on the same data, with one mesh and one time step, so what can be published today is an assessment of published methods, not a new method (§4.7).

Reading guide: §4.1 intended uses and their status (Table 4.1 is the verdict); §4.2 the evidence behind each claim; §4.3 how large each source of error is compared with the ±10 % criterion; §4.4 what a run costs; §4.5 what can be reproduced; §4.6 limitations; §4.7 what is publishable and the routes; §4.8 open items; §5 conclusions. Every number is generated from the Section 2 and 3 outputs (App. D.4) and carries its source.

## 4.1 Intended uses and validity range

"Ready" means the evidence supports quantitative use inside the stated range; "conditional" means usable with the qualification given; "not supported" means the evidence contradicts the use or the model is known to lack the physics; "not tested" means no evidence exists in this report. "Within criterion" is |simulation − experiment| / experiment ≤ <!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> % (§2.1), an engineering criterion, not an experimental uncertainty. The Phase VI rows are comparisons with measurements; the IEA rows are code-to-code (§3.1).

**Table 4.1. Intended uses of the production definition, the status the evidence supports and its basis.**

| use | status | evidence | range and qualification | where |
| --- | --- | --- | --- | --- |
| Power and thrust, attached flow (Phase VI, 5–7 m/s, S and H) | conditional, as consistency | <!-- BEGIN value:phasevi/headline/attached/power/within|d -->6<!-- END value:phasevi/headline/attached/power/within|d --> of <!-- BEGIN value:phasevi/headline/attached/power/n|d -->6<!-- END value:phasevi/headline/attached/power/n|d --> power and <!-- BEGIN value:phasevi/headline/attached/thrust/within|d -->6<!-- END value:phasevi/headline/attached/thrust/within|d --> of <!-- BEGIN value:phasevi/headline/attached/thrust/n|d -->6<!-- END value:phasevi/headline/attached/thrust/n|d --> thrust comparisons within criterion; mean error <!-- BEGIN value:phasevi/headline/attached/power/mean_error_pct|+.1f -->-3.7<!-- END value:phasevi/headline/attached/power/mean_error_pct|+.1f --> % (power) and <!-- BEGIN value:phasevi/headline/attached/thrust/mean_error_pct|+.1f -->-2.2<!-- END value:phasevi/headline/attached/thrust/mean_error_pct|+.1f --> % (thrust); within the combined k = 1 experimental uncertainty in <!-- BEGIN value:phasevi/uncertainty/attached/power/within_combined|d -->6<!-- END value:phasevi/uncertainty/attached/power/within_combined|d --> of <!-- BEGIN value:phasevi/uncertainty/attached/power/n_combined|d -->6<!-- END value:phasevi/uncertainty/attached/power/n_combined|d --> (power) and <!-- BEGIN value:phasevi/uncertainty/attached/thrust/within_combined|d -->4<!-- END value:phasevi/uncertainty/attached/thrust/within_combined|d --> of <!-- BEGIN value:phasevi/uncertainty/attached/thrust/n_combined|d -->6<!-- END value:phasevi/uncertainty/attached/thrust/n_combined|d --> (thrust) | conditions: no mesh or time-step convergence of the production definition (one mesh, one time step), and $\epsilon/h$ = <!-- BEGIN value:overview/scaling/pv/eps_over_h|.1f -->2.0<!-- END value:overview/scaling/pv/eps_over_h|.1f --> against the guideline of $\gtrsim 4$ of [Jha2014] (§4.6); configuration chosen on these data; tunnel blockage not simulated | §2.4, §4.6, Tables 2.11, 2.13 |
| Normal force at the outer span (r/R 0.80, 0.95; 5–10 m/s) | conditional, as consistency | within criterion at r/R 0.80 in <!-- BEGIN value:phasevi/cn_stats/attached/0.80/within|d -->6<!-- END value:phasevi/cn_stats/attached/0.80/within|d --> of <!-- BEGIN value:phasevi/cn_stats/attached/0.80/n|d -->6<!-- END value:phasevi/cn_stats/attached/0.80/n|d --> attached and <!-- BEGIN value:phasevi/cn_stats/transitional/0.80/within|d -->6<!-- END value:phasevi/cn_stats/transitional/0.80/within|d --> of <!-- BEGIN value:phasevi/cn_stats/transitional/0.80/n|d -->6<!-- END value:phasevi/cn_stats/transitional/0.80/n|d --> transitional cases; at r/R 0.95 in <!-- BEGIN value:phasevi/cn_stats/attached/0.95/within|d -->6<!-- END value:phasevi/cn_stats/attached/0.95/within|d --> of <!-- BEGIN value:phasevi/cn_stats/attached/0.95/n|d -->6<!-- END value:phasevi/cn_stats/attached/0.95/n|d --> and <!-- BEGIN value:phasevi/cn_stats/transitional/0.95/within|d -->6<!-- END value:phasevi/cn_stats/transitional/0.95/within|d --> of <!-- BEGIN value:phasevi/cn_stats/transitional/0.95/n|d -->6<!-- END value:phasevi/cn_stats/transitional/0.95/n|d --> | conditions as in the row above (no mesh or time-step convergence; $\epsilon/h$ = <!-- BEGIN value:overview/scaling/pv/eps_over_h|.1f -->2.0<!-- END value:overview/scaling/pv/eps_over_h|.1f --> against $\gtrsim 4$ of [Jha2014]); pressure-integrated $c_n$ of five stations; at r/R 0.80 the first point outside the band is at an angle of attack of <!-- BEGIN value:phasevi/alpha/station_0.80/first_outside_deg|.1f -->20.6<!-- END value:phasevi/alpha/station_0.80/first_outside_deg|.1f -->° | §2.5, §4.6, Table 2.15 |
| Normal force inboard (r/R 0.30–0.63) | conditional at r/R 0.47–0.63; not supported at r/R 0.30 | attached: r/R 0.47 within criterion in <!-- BEGIN value:phasevi/cn_stats/attached/0.47/within|d -->6<!-- END value:phasevi/cn_stats/attached/0.47/within|d --> of <!-- BEGIN value:phasevi/cn_stats/attached/0.47/n|d -->6<!-- END value:phasevi/cn_stats/attached/0.47/n|d -->, r/R 0.63 in <!-- BEGIN value:phasevi/cn_stats/attached/0.63/within|d -->4<!-- END value:phasevi/cn_stats/attached/0.63/within|d --> of <!-- BEGIN value:phasevi/cn_stats/attached/0.63/n|d -->6<!-- END value:phasevi/cn_stats/attached/0.63/n|d -->, r/R 0.30 in <!-- BEGIN value:phasevi/cn_stats/attached/0.30/within|d -->1<!-- END value:phasevi/cn_stats/attached/0.30/within|d --> of <!-- BEGIN value:phasevi/cn_stats/attached/0.30/n|d -->6<!-- END value:phasevi/cn_stats/attached/0.30/n|d --> | rotational augmentation is off in the production definition | §2.5.1, Table 2.11 |
| Power and thrust, transitional flow (8–10 m/s) | conditional | power <!-- BEGIN value:phasevi/headline/transitional/power/within|d -->3<!-- END value:phasevi/headline/transitional/power/within|d --> of <!-- BEGIN value:phasevi/headline/transitional/power/n|d -->6<!-- END value:phasevi/headline/transitional/power/n|d --> and thrust <!-- BEGIN value:phasevi/headline/transitional/thrust/within|d -->4<!-- END value:phasevi/headline/transitional/thrust/within|d --> of <!-- BEGIN value:phasevi/headline/transitional/thrust/n|d -->6<!-- END value:phasevi/headline/transitional/thrust/n|d --> within criterion; mean errors <!-- BEGIN value:phasevi/headline/transitional/power/mean_error_pct|+.1f -->-9.7<!-- END value:phasevi/headline/transitional/power/mean_error_pct|+.1f --> % and <!-- BEGIN value:phasevi/headline/transitional/thrust/mean_error_pct|+.1f -->-7.4<!-- END value:phasevi/headline/transitional/thrust/mean_error_pct|+.1f --> % | an error inside the criterion can hide a wrong inboard loading | §2.4, §2.5.1 |
| Power and thrust in stall (≥ 13 m/s) | not supported | power error <!-- BEGIN value:phasevi/headline/stalled/power/min_error_pct|+.1f -->-85.8<!-- END value:phasevi/headline/stalled/power/min_error_pct|+.1f --> to <!-- BEGIN value:phasevi/headline/stalled/power/max_error_pct|+.1f -->-30.6<!-- END value:phasevi/headline/stalled/power/max_error_pct|+.1f --> %, thrust <!-- BEGIN value:phasevi/headline/stalled/thrust/min_error_pct|+.1f -->-27.4<!-- END value:phasevi/headline/stalled/thrust/min_error_pct|+.1f --> to <!-- BEGIN value:phasevi/headline/stalled/thrust/max_error_pct|+.1f -->-11.0<!-- END value:phasevi/headline/stalled/thrust/max_error_pct|+.1f --> %; sequence S only | the AeroDyn BEM with the same airfoil data is also low (mean <!-- BEGIN value:phasevi/bem/stalled/power_bem_mean_pct|+.1f -->-42.9<!-- END value:phasevi/bem/stalled/power_bem_mean_pct|+.1f --> % against <!-- BEGIN value:phasevi/bem/stalled/power_production_mean_pct|+.1f -->-62.4<!-- END value:phasevi/bem/stalled/power_production_mean_pct|+.1f --> %); the rest is not isolated | §2.5.2, §2.6.1, Table 2.16 |
| Chordwise pressure distribution | not supported (diagnostic only) | reconstructed from the element state and scaled to $c_n$; agrees in shape by construction | not a validation of a CFD pressure field | §2.8.1, Tables 2.21, 2.22 |
| Large-rotor thrust and normal load (IEA 3.4, 15, 22 MW) | conditional | thrust inside, or within a few percent of, the OLAF interval; on the 15 MW rotor the angle of attack and $c_n$ agree with OLAF along the blade | code-to-code, rated point only, one mesh and one time-step rule per rotor | §3.4, §3.5, §3.7, Tables 3.8, 3.12 |
| Large-rotor power (IEA 3.4, 15, 22 MW) | not supported | production definition (point sampling) +<!-- BEGIN value:iea/multigeom/headline/alm_point/cp_top_min_pct|.1f -->15.0<!-- END value:iea/multigeom/headline/alm_point/cp_top_min_pct|.1f --> to +<!-- BEGIN value:iea/multigeom/headline/alm_point/cp_top_max_pct|.1f -->20.2<!-- END value:iea/multigeom/headline/alm_point/cp_top_max_pct|.1f --> % over the top of the OLAF interval; ring sampling +<!-- BEGIN value:iea/multigeom/headline/alm_ring/cp_top_min_pct|.1f -->5.9<!-- END value:iea/multigeom/headline/alm_ring/cp_top_min_pct|.1f --> to +<!-- BEGIN value:iea/multigeom/headline/alm_ring/cp_top_max_pct|.1f -->7.5<!-- END value:iea/multigeom/headline/alm_ring/cp_top_max_pct|.1f --> % | above every reference; the OLAF reference does not close and its interval is wide (§4.3) | §3.7, Tables 3.12, 3.15 |
| ASM in place of the ALM | not supported | Phase VI: at most <!-- BEGIN value:phasevi/asm_vs_alm/max_abs_power_pp|.2f -->0.42<!-- END value:phasevi/asm_vs_alm/max_abs_power_pp|.2f --> pp in the power error; IEA rotors: <!-- BEGIN value:iea/multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f -->-4.0<!-- END value:iea/multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f --> to <!-- BEGIN value:iea/multigeom/headline/asm_over_alm_point/cp_max_pct|+.1f -->-1.8<!-- END value:iea/multigeom/headline/asm_over_alm_point/cp_max_pct|+.1f --> % in $C_P$ against the point-sampling ALM, <!-- BEGIN value:iea/multigeom/headline/asm_over_alm_ring/cp_min_pct|+.1f -->+5.5<!-- END value:iea/multigeom/headline/asm_over_alm_ring/cp_min_pct|+.1f --> to <!-- BEGIN value:iea/multigeom/headline/asm_over_alm_ring/cp_max_pct|+.1f -->+7.6<!-- END value:iea/multigeom/headline/asm_over_alm_ring/cp_max_pct|+.1f --> % against the ring-sampling ALM (criterion set beforehand: 3 %) | the ASM equals the ALM on Phase VI by construction (sub-cell strips, no chordwise pressure of its own: §4.6), so that data set cannot show a difference; it breaches the <!-- BEGIN value:overview/asm_breach/criterion_pct|.0f -->3<!-- END value:overview/asm_breach/criterion_pct|.0f --> % equivalence criterion set beforehand at <!-- BEGIN value:overview/asm_breach/point_rotors -->3.4 MW<!-- END value:overview/asm_breach/point_rotors --> (<!-- BEGIN value:iea/multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f -->-4.0<!-- END value:iea/multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f --> % against the point-sampling ALM) and under ring sampling at <!-- BEGIN value:overview/asm_breach/ring_rotors -->3.4 MW, 15 MW, 22 MW<!-- END value:overview/asm_breach/ring_rotors -->; the ASM ignores the sampling setting; chord of <!-- BEGIN value:overview/scaling/iea22/chord_cells_min|.1f -->0.8<!-- END value:overview/scaling/iea22/chord_cells_min|.1f -->–<!-- BEGIN value:overview/scaling/iea34/chord_cells_max|.1f -->4.2<!-- END value:overview/scaling/iea34/chord_cells_max|.1f --> cells on the IEA meshes (r/R 0.30–0.95); no finer-mesh run | §2.4.4, §3.6, §3.7, Table 3.13 |
| Wake and far-field structure | not tested | none: no wake measurement or wake reference is compared | the loads are validated, the wake they produce is not | §4.6 |
| Yaw, tilt, shear, turbulence, unsteady loads, dynamic stall | not tested | none: the cases are steady, uniform and aligned | off-design physics is off in the production definition | §1.8 |
| Coupling to a structural solver (FSI) | not tested | none: this report is fluid-only, rigid blades | outside the scope of this report; the coupling boundary is preCICE | §1.8 |

The numbers behind the first nine rows are in Tables 4.2 and 4.3 and Fig. 4.1.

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

![Validity map: Phase VI error against wind speed with the experimental uncertainty, and the IEA power excess](figures/overview/fig_validity_map.png)

*Fig. 4.1 — validity map. Left and centre: power and thrust error of the ALM against wind speed, sequences S and H, with the k = 1 experimental uncertainty of §2.2.3; the shaded bands are the flow regimes of §2.9.1 and the dashed lines the ±<!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> % criterion. Right: $C_P$ excess over the top of the OLAF interval of the nine distinct IEA runs (the ASM bar is the same run for either sampling setting).*

**Reading.** Two regimes of the same model have to be told apart. On Phase VI the production definition runs at $\epsilon/c$ = <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f -->–<!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f -->, with the chord <!-- BEGIN value:overview/scaling/pv/chord_cells_min|.1f -->1.2<!-- END value:overview/scaling/pv/chord_cells_min|.1f -->–<!-- BEGIN value:overview/scaling/pv/chord_cells_max|.1f -->2.3<!-- END value:overview/scaling/pv/chord_cells_max|.1f --> cells wide, and the Phase VI time step; on the IEA meshes it runs at $\epsilon/c$ = <!-- BEGIN value:overview/scaling/iea34/eps_over_c_min|.2f -->0.48<!-- END value:overview/scaling/iea34/eps_over_c_min|.2f -->–<!-- BEGIN value:overview/scaling/iea22/eps_over_c_max|.2f -->2.58<!-- END value:overview/scaling/iea22/eps_over_c_max|.2f --> (Table 1.5), the IEA time-step rule and with the tower on (Table 3.3). The IEA results therefore test the same formulation on other geometries and meshes; they are not a repetition of the Phase VI set-up.

## 4.2 The evidence behind each claim

The evidence comes in four kinds, in decreasing order of what it can establish. Only the second and third exist in this report.

**Table 4.4. Evidence ladder: what each kind of evidence can establish and what exists here.**

| kind | what it establishes | what exists here | what it cannot establish |
| --- | --- | --- | --- |
| Verification (the code solves its equations, numerically converged) | the implementation is correct and the numerical error is bounded | a screening on the IEA 15 MW rotor (mesh, one time-step pair, revolutions; §3.3); the averaging window and per-revolution scatter of the <!-- BEGIN value:phasevi/history/runs|d -->32<!-- END value:phasevi/history/runs|d --> Phase VI production runs (§2.3.3); an AeroDyn BEM on the Phase VI polars as a cross-check (§2.6.1) | a mesh or time-step convergence of the production definition: none exists (Table 4.5) |
| Validation against measurement | the model reproduces a physical quantity within an uncertainty | NREL Phase VI sequences S and H, 5–25 m/s, power, thrust, five spanwise $c_n$ stations, chordwise pressure (§2) | prediction: the configuration was chosen on these data; they are not independent of each other |
| Code-to-code comparison | the implementation chain agrees with other codes on shared inputs | IEA 3.4, 15, 22 MW against OpenFAST BEM and OLAF, CCBlade and WISDEM (§3) | physical correctness: the references share the polars and are themselves uncertain (§4.3) |
| Hold-out validation (frozen configuration, new data) | out-of-sample predictive skill | none: pitch sequences, yaw sequences and a second experiment are not run | — |

Each claim of Table 4.1 sits on one rung: the attached-flow and outer-span rows on validation against measurement after an a-posteriori choice, the IEA rows on code-to-code comparison, and the rows marked "not tested" on none. A claim moves up a rung only by new runs (§4.8).

## 4.3 Error and uncertainty budget

Table 4.5 lists every source of variation that could be measured from existing results, in the unit of the quantity it affects, against the ±<!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> % criterion. The unit differs between the two scopes: percentage points of the Phase VI power error, per cent of $C_P$ on the IEA rotors. Mesh and time step are listed as "not assessed" where no run exists. The groups are numerical (averaging window, mesh, time step and the projection width, which the mesh imposes), modelling (choices inside the model), experimental (the measurement) and reference (the numerical reference the IEA rotors are compared with).

<!-- BEGIN table:budget|Table 4.5 -->
**Table 4.5. Sensitivity and uncertainty budget against the +-10 % criterion (magnitudes in percentage points of the power error for Phase VI and in percent of C_P for the IEA rotors)**

| scope | group | source of variation | magnitude | unit | fraction of 10 % | basis |
|---|---|---|---|---|---|---|
| Phase VI | numerical | averaging window inside the production runs (earlier / later window) | 0.09 | pp | 0.01 | largest change of the power error between the production window and the two shifted windows |
| Phase VI | numerical | window of the earlier matrix (revolutions 4 to 12) against the production window | 1.61 | pp | 0.16 | largest shift of the power error over the 12 compared cases; includes the start-up transient |
| Phase VI | numerical | mesh refinement | n/a | pp | n/a | not assessed: the production definition has one mesh |
| Phase VI | numerical | time step | n/a | pp | n/a | not assessed: the production definition has one time step |
| Phase VI | numerical | projection width epsilon/h from 1 to 8 (earlier definition, 4 revolutions, unconverged) | 7.53 | pp | 0.75 | change of the ASM power error across the width study; the width is the mesh-imposed one, so this is a numerical term |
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

![Sensitivity and uncertainty budget](figures/overview/fig_budget.png)

*Fig. 4.2 — the budget of Table 4.5, sorted by magnitude within each scope, on a logarithmic axis; the dashed line is the ±<!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> % criterion.*

**Reading.** On Phase VI the averaging window is not a limiting term (<!-- BEGIN value:overview/budget/pv_window/magnitude|.2f -->0.09<!-- END value:overview/budget/pv_window/magnitude|.2f --> pp inside the production runs; <!-- BEGIN value:overview/budget/pv_window_shift/magnitude|.1f -->1.6<!-- END value:overview/budget/pv_window_shift/magnitude|.1f --> pp against the earlier matrix, which included the start-up). The identified terms that approach the criterion are the tunnel-blockage bound (<!-- BEGIN value:overview/budget/pv_blockage/magnitude|.1f -->7.7<!-- END value:overview/budget/pv_blockage/magnitude|.1f --> %), the projection width (a numerical term, since the mesh imposes it; <!-- BEGIN value:overview/budget/pv_epsilon/magnitude|.1f -->7.5<!-- END value:overview/budget/pv_epsilon/magnitude|.1f --> pp, an early definition, unconverged) and the difference between sequences S and H (<!-- BEGIN value:overview/budget/pv_sequence/magnitude|.1f -->5.0<!-- END value:overview/budget/pv_sequence/magnitude|.1f --> %). The mean attached-flow error of <!-- BEGIN value:phasevi/headline/attached/power/mean_error_pct|+.1f -->-3.7<!-- END value:phasevi/headline/attached/power/mean_error_pct|+.1f --> % in power is smaller than each of them: the agreement is consistent with the measurement, and the data cannot rank model variants whose effect is a few percentage points (the near-tip correction changes the attached power by up to <!-- BEGIN value:overview/budget/pv_fcl/magnitude|.1f -->4.0<!-- END value:overview/budget/pv_fcl/magnitude|.1f --> pp; it was adopted on tip-load evidence of the same data and its effect is inside the budget). On the IEA rotors the numerical terms that were measured are at most <!-- BEGIN value:overview/budget/iea_window/magnitude|.1f -->0.5<!-- END value:overview/budget/iea_window/magnitude|.1f --> % in $C_P$, but they come from a screening on the IEA 15 MW rotor alone (mesh series at revolution 4, one time-step pair, §3.3) in the IEA configuration (Glauert arm, earlier library version), not in the production definition and not on the other two rotors, so they do not bound the numerical error of the three-rotor runs; the modelling choices move $C_P$ much more: by <!-- BEGIN value:overview/budget/iea_tip/magnitude|.1f -->5.1<!-- END value:overview/budget/iea_tip/magnitude|.1f --> % (tip treatment), <!-- BEGIN value:overview/budget/iea_asm_ring/magnitude|.1f -->7.6<!-- END value:overview/budget/iea_asm_ring/magnitude|.1f --> % (ASM over ALM) and <!-- BEGIN value:overview/budget/iea_sampling/magnitude|.1f -->11.7<!-- END value:overview/budget/iea_sampling/magnitude|.1f --> % (point against ring sampling), and the references themselves spread by <!-- BEGIN value:overview/budget/iea_reference_spread/magnitude|.1f -->15.0<!-- END value:overview/budget/iea_reference_spread/magnitude|.1f --> % across codes (<!-- BEGIN value:overview/budget/iea_olaf_width/magnitude|.1f -->4.9<!-- END value:overview/budget/iea_olaf_width/magnitude|.1f --> % within OLAF). A power excess of the size found on the IEA rotors can therefore not be attributed to one cause from existing data (§3.8).

## 4.4 Cost

A production run is a 20-revolution run on <!-- BEGIN value:overview/cost/pv/alm/nprocs_median|.0f -->84<!-- END value:overview/cost/pv/alm/nprocs_median|.0f --> to <!-- BEGIN value:overview/cost/iea15/alm_point/nprocs|.0f -->96<!-- END value:overview/cost/iea15/alm_point/nprocs|.0f --> ranks. Table 4.6 gives the measured cost of every production run from its solver log: wall hours, core-hours per revolution and the wall time per step per million cells; OpenFAST OLAF runs on one core and is listed for scale. The Phase VI runs use a 1 ms step; the IEA runs the IEA step rule (§3.2.3), so the cost per step per cell is not comparable between the two sets.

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

![Solver cost per revolution](figures/overview/fig_cost.png)

*Fig. 4.3 — core-hours per revolution, logarithmic axis: the Phase VI medians, the IEA cases and OpenFAST OLAF.*

**Reading.** A Phase VI case costs <!-- BEGIN value:overview/cost/pv/alm/core_h_per_rev_median|.0f -->53<!-- END value:overview/cost/pv/alm/core_h_per_rev_median|.0f --> core-hours per revolution for the ALM (<!-- BEGIN value:overview/cost/pv/alm/wall_h_median|.1f -->12.5<!-- END value:overview/cost/pv/alm/wall_h_median|.1f --> h of wall time on <!-- BEGIN value:overview/cost/pv/alm/nprocs_median|.0f -->84<!-- END value:overview/cost/pv/alm/nprocs_median|.0f --> ranks) and <!-- BEGIN value:overview/cost/pv/asm/core_h_per_rev_median|.0f -->56<!-- END value:overview/cost/pv/asm/core_h_per_rev_median|.0f --> for the ASM, <!-- BEGIN value:overview/cost/pv/asm_over_alm_median|.2f -->1.07<!-- END value:overview/cost/pv/asm_over_alm_median|.2f --> times the ALM; the 32-run production matrix is about <!-- BEGIN value:overview/cost/pv/alm/core_h_total|,.0f -->17,329<!-- END value:overview/cost/pv/alm/core_h_total|,.0f --> (ALM) + <!-- BEGIN value:overview/cost/pv/asm/core_h_total|,.0f -->18,901<!-- END value:overview/cost/pv/asm/core_h_total|,.0f --> (ASM) core-hours. An ALM run on the IEA rotors costs <!-- BEGIN value:overview/cost/iea34/alm_point/core_h_per_rev|.0f -->32<!-- END value:overview/cost/iea34/alm_point/core_h_per_rev|.0f --> to <!-- BEGIN value:overview/cost/iea22/alm_ring/core_h_per_rev|.0f -->72<!-- END value:overview/cost/iea22/alm_ring/core_h_per_rev|.0f --> core-hours per revolution, <!-- BEGIN value:overview/cost/iea34/alm_point/wall_h|.0f -->7<!-- END value:overview/cost/iea34/alm_point/wall_h|.0f --> to <!-- BEGIN value:overview/cost/iea22/alm_ring/wall_h|.0f -->15<!-- END value:overview/cost/iea22/alm_ring/wall_h|.0f --> hours of wall time on <!-- BEGIN value:overview/cost/iea15/alm_point/nprocs|.0f -->96<!-- END value:overview/cost/iea15/alm_point/nprocs|.0f --> ranks. OpenFAST with OLAF costs <!-- BEGIN value:overview/cost/olaf/iea34/core_h_per_rev|.2f -->0.03<!-- END value:overview/cost/olaf/iea34/core_h_per_rev|.2f --> to <!-- BEGIN value:overview/cost/olaf/iea15/core_h_per_rev|.2f -->0.36<!-- END value:overview/cost/olaf/iea15/core_h_per_rev|.2f --> core-hours per revolution, <!-- BEGIN value:overview/cost/alm_point_over_olaf/min|.0f -->153<!-- END value:overview/cost/alm_point_over_olaf/min|.0f --> to <!-- BEGIN value:overview/cost/alm_point_over_olaf/max|.0f -->999<!-- END value:overview/cost/alm_point_over_olaf/max|.0f --> times less than the point-sampling ALM on the same rotor. The CFD model is therefore used where the flow around the rotor matters (wake, interaction, coupling), not as a substitute for BEM or OLAF for rotor loads. The ASM is not cheaper than the ALM; its case for use is the chordwise distribution of the force, which Phase VI cannot confirm (Table 4.1).

## 4.5 Reproducibility and data availability

**Table 4.7. What can be regenerated from the repository and what depends on data outside it.**

| item | state | where |
| --- | --- | --- |
| Tables, figures and the quoted result values of Sections 2–4 and the README | regenerated by three generators (Phase VI, IEA, overview) from the run outputs and reference data; a second run gives the same bytes; the section files are refreshed in place through marker blocks | App. D.4 |
| Reference checker | every § / Table / Fig. / App. reference and every bibliography key is checked on both language versions | App. D.4 |
| Phase VI experimental data | the NREL tables are in the repository with their provenance ([UAE6data]); the raw 30-s records behind the uncertainty estimate (<!-- BEGIN value:phasevi/uncertainty/records/files_total|d -->37<!-- END value:phasevi/uncertainty/records/files_total|d --> files over <!-- BEGIN value:phasevi/uncertainty/records/cases_with_records|d -->16<!-- END value:phasevi/uncertainty/records/cases_with_records|d --> cases) are in the paper library, outside it | §2.2.3, App. D.5 |
| Phase VI and IEA run outputs | **not in the repository**; they live in the author's data roots, and the generators report a missing dataset instead of replacing it | App. D.5 |
| Time histories of the earlier Phase VI definitions, the mesh and time-step ladders, the superseded IEA convergence runs | lost to disk cleanups; stated where they would have been used, never substituted | App. B.2, App. C.2 |
| Solver, case generators and the three-rotor cases | in the repository (`turbinesFoam`, `turbinesFoam/validation`); the cases are rendered, not hand-edited | App. D.3 |

A third party can rebuild every table of the report from the run outputs, but not the run outputs from the repository alone without the compute cost of §4.4; the data roots must be published (for example as an archive with the solver logs) for the report to be reproducible by others (§4.8 item 9).

## 4.6 Limitations

Each row is a limit of the evidence or of the formulation; the effect on the status of Table 4.1 is in the last column.

**Table 4.8. Limitations by kind.**

| kind | limitation | evidence | affects |
| --- | --- | --- | --- |
| formulation | **Stall.** The ALM is far below the experiment above 10 m/s, and further below than the BEM with the same airfoil data; the part specific to the CFD-coupled model is not isolated (candidates: near-tip correction, root, width, sampling, separation, missing rotational augmentation) | §2.5.2, §2.6.1, Table 2.16 | stall rows |
| formulation | **Root station.** Rotational augmentation is off: $c_n$ at r/R 0.30 is over-loaded in attached flow and under-loaded once the root stalls | §2.5, §2.9.2 | inboard row |
| formulation | **Near-tip correction.** $F_{Cl}$ is tabulated for $\sigma = c/4$ and derived for attached flow; the production meshes have $\epsilon/c$ of <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f -->–<!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f -->. It removes the tip over-load of the definition before it and costs <!-- BEGIN value:overview/budget/pv_fcl/magnitude|.1f -->4.0<!-- END value:overview/budget/pv_fcl/magnitude|.1f --> pp of attached power at most | §1.5.3, §2.7.2, Table 2.19 | all rows |
| formulation | **ASM chordwise physics.** The strips are sub-cell (<!-- BEGIN value:phasevi/stations/strip_over_h_min|.2f -->0.24<!-- END value:phasevi/stations/strip_over_h_min|.2f -->–<!-- BEGIN value:phasevi/stations/strip_over_h_max|.2f -->0.45<!-- END value:phasevi/stations/strip_over_h_max|.2f --> of a cell): the ASM has no chordwise pressure of its own and equals the ALM on Phase VI | §2.4.4, §1.6 | ASM row |
| formulation | **Unsteady and off-design physics** (dynamic stall, added mass, yaw, shear, turbulence) is off or not simulated | §1.8 | off-design rows |
| numerics | **One mesh and one time step per case.** Phase VI: D/32 and 1 ms; the three IEA rotors: one mesh and one time-step rule each. The IEA mesh and time-step evidence is a screening on one rotor | §2.3.2, §3.3, §3.7 | every row |
| numerics | **Projection width against the cited guideline.** The production meshes have $\epsilon/h$ = <!-- BEGIN value:overview/scaling/pv/eps_over_h|.1f -->2.0<!-- END value:overview/scaling/pv/eps_over_h|.1f -->; the guideline of [Jha2014] quoted in §1.4.6 asks for $\epsilon/h \gtrsim 4$. The width is the mesh-imposed one ($\epsilon = 2h$, [Troldborg2008]); the only study of it moves the power error by <!-- BEGIN value:overview/budget/pv_epsilon/magnitude|.1f -->7.5<!-- END value:overview/budget/pv_epsilon/magnitude|.1f --> pp, on an early definition and unconverged | §1.4.6, §2.7.1, Table 2.18 | every row |
| numerics | **IEA configuration differs from Phase VI**: IEA time-step rule, tower on, polars of the reference files, ring sampling in the earlier runs | §3.2.3, Tables 3.2, 3.3 | IEA rows |
| evidence | **A-posteriori configuration.** The pitch reference, the polar, the Dag–Sørensen tip correction and $F_{Cl}$ were adopted after their effect on S and H was seen; S and H are not independent; the result is consistency, not blind prediction | §2.1 | Phase VI rows |
| evidence | **<!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> independent comparisons, not 18.** Torque is derived from power and the ALM and ASM are one formulation | §2.1 | Phase VI rows |
| evidence | **Experimental uncertainty is estimated, not reported.** Repeatability, averaging window and a blockage bound from the raw records and the AeroDyn BEM; the test report gives none for the compared quantities; the tunnel is not simulated | §2.2.3, Tables 2.3, 2.4 | Phase VI rows |
| evidence | **No positioning against published Phase VI computations**; no wake validation | §2.6.2 | publication |
| evidence | **The IEA references do not close.** OLAF $C_P$ reported, from shaft loads and force-integrated differ (<!-- BEGIN value:iea/multigeom/iea34/closure/olaf/cp/loads_vs_reported_pct|+.1f -->-1.7<!-- END value:iea/multigeom/iea34/closure/olaf/cp/loads_vs_reported_pct|+.1f --> / <!-- BEGIN value:iea/multigeom/iea15/closure/olaf/cp/loads_vs_reported_pct|+.1f -->-2.8<!-- END value:iea/multigeom/iea15/closure/olaf/cp/loads_vs_reported_pct|+.1f --> / <!-- BEGIN value:iea/multigeom/iea22/closure/olaf/cp/loads_vs_reported_pct|+.1f -->-1.7<!-- END value:iea/multigeom/iea22/closure/olaf/cp/loads_vs_reported_pct|+.1f --> % loads against reported on the 3.4, 15, 22 MW rotors); the 15 MW references carry a 6° tilt; BEM, OLAF and the CFD share the polars | §3.2.4, §3.8, Table C.28 | IEA rows |
| data | **Datasets lost to disk cleanups; run outputs outside the repository.** Nothing lost is substituted | App. B.2, App. C.2, App. D.5 | reproducibility |
| data | **Implementation deviations** from the cited formulations (Glauert/Shen tip coordinate, drag Reynolds rescaling, renderer default of the near-tip correction) | App. A.5 | all rows |

## 4.7 What is publishable, what a referee would reject, and the routes

**Methods are published; the contribution is the assessment.** The projection kernel ([Troldborg2008]), the Dag–Sørensen tip correction ([DagSorensen2020]), the near-tip virtual-camber correction ([Trigaux2024]) and the actuator-surface idea ([Shen2007], [Massie2019]) are published, and the implementation is the turbinesFoam library ([Bachant2016]). This report does not propose a new model. What is new is the combination assessed on a horizontal-axis rotor with its negative findings.

**Table 4.9. What a referee would accept, ask for or reject, by claim.**

| claim | likely referee reaction | why | work that would change it |
| --- | --- | --- | --- |
| attached-flow loads within ±10 % on Phase VI | accept as consistency, ask for mesh and time-step convergence | one mesh, one time step; $\epsilon/h$ below the guideline; a-posteriori choice | items 1, 2, 5 of §4.8 |
| outer-span normal force within ±10 % | accept with the same request | pressure-integrated $c_n$, five stations | items 1, 5 |
| stall and root | reject any claim of validity | outside the criterion | not claimed; item 4 for a diagnosis |
| code-to-code agreement on three IEA rotors | accept the thrust, query the power | power above the interval, references that do not close, shared polars | items 6, 7, 8 |
| ASM as a better model than the ALM | reject | equal on Phase VI by construction; on the IEA meshes the chord is a few cells | item 8 |
| the model is validated for wind-turbine wakes | reject | no wake data are compared | item 10 |

**Publication routes.** (A) *Validation of an ALM/ASM combination on Phase VI in attached flow*: needs the convergence study of the production definition (item 1), the Phase VI positioning (item 3) and a hold-out (item 5); the negative stall and root findings go in as limits. (B) *Code-to-code comparison on three IEA rotors with a documented normalisation of the OpenFAST references*: needs like-for-like references (item 6) and element-level output (item 8); the finding that the sampling choice alone moves $C_P$ by <!-- BEGIN value:iea/multigeom/headline/alm_point_over_ring/cp_min_pct|.0f -->7<!-- END value:iea/multigeom/headline/alm_point_over_ring/cp_min_pct|.0f -->–<!-- BEGIN value:iea/multigeom/headline/alm_point_over_ring/cp_max_pct|.0f -->12<!-- END value:iea/multigeom/headline/alm_point_over_ring/cp_max_pct|.0f --> % is the contribution. (C) *The resolution limit of the ASM* (chord in cells): needs a finer-mesh ASM run (item 8). None of the three is in the literature cited here (§3.10 item 6).

## 4.8 Open items

One list, in the order of the effect each item can have on Table 4.1. Items 1–3 would change the verdict on the Phase VI rows; 6–8 on the IEA rows; 9–10 are conditions of reproducibility and scope.

1. **Mesh and time-step study of the production definition on Phase VI**, at fixed $\epsilon/c$ and at fixed $\epsilon/h$ (including $\epsilon/h$ = 4, the cited guideline), with converged revolutions (§2.7.1). The first numerical item for any publication.
2. **Tunnel effect**: a simulation with the tunnel walls to replace the blockage bound (§2.2.3). The repeatability, averaging-window and blockage bounds already come from the raw records (Table 2.4).
3. **Positioning**: the published Phase VI computations over 5–25 m/s, including the NREL blind comparison, and the Phase VI blockage literature (§2.6.2).
4. **Isolate the stall deficit**: $F_{Cl}$ on and off at stalled speeds, the root treatment, width and sampling, URANS separation and a rotational-augmentation calibration (§2.6.1, §2.5.2).
5. **A true hold-out**: the pitch sequences I, T, U, J and yaw, run with the frozen production definition (§2.1).
6. **Like-for-like IEA references**: resolve the OpenFAST normalisation, re-run OLAF without tilt and tower with a discretisation sensitivity and an OpenFAST BEM case at the rated point (§3.10 item 2).
7. **IEA numerics**: a finer mesh with its half-time-step check, mesh families that differ in one parameter, a mesh and time-step study of the three-rotor cases (§3.10 item 3).
8. **IEA hypotheses**: element-level output on the three rotors to locate the power excess; ring against point sampling at element level; a finer-mesh ASM run for the ASM resolution limit (§3.10 items 1, 4, 5).
9. **Data and implementation**: publish the run outputs and solver logs behind the generators; fix or quantify the implementation deviations (App. A.5, App. D.5).
10. **Scope extensions** that would turn "not tested" into evidence: a wake comparison (for example the MEXICO or Phase VI wake data), off-design inflow, and a coupled FSI case with a structural solver (§1.8).

---

# 5 Conclusions

**Question and answer.** *Question:* does the evidence of Sections 1–4 support using the turbinesFoam ALM and ASM for scientific production, and within what range? *Answer:* yes, conditionally, for steady, uniform, aligned, attached flow on a stall-regulated rotor, as consistency with measurements and with other codes, until a mesh and time-step study of the production definition exists; no for stall, the root station and large-rotor power; and not yet for wakes or flexible blades, because no evidence exists. The conditions of use are in Table 4.1, the size of the uncertainties in Table 4.5, the cost in Table 4.6.

## 5.1 Conclusions

**Table 5.1. Claim, evidence and status (numbers in Table 4.1 and the sections named).**

| # | claim | evidence | status |
| --- | --- | --- | --- |
| 1 | Attached-flow loads on Phase VI are reproduced within ±<!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> % | <!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> of <!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> independent comparisons; outer-span $c_n$ up to 10 m/s (§2.4, §2.5) | conditional: consistency after an a-posteriori choice |
| 2 | The range is narrow in wind speed | 8–10 m/s partly, ≥ 13 m/s not (§2.9) | limit |
| 3 | The chordwise pressure and the ASM add no independent validation | the pressure is built from the element state; ASM equals ALM on Phase VI (§2.4.4, §2.8.1) | no evidence either way |
| 4 | On three IEA rotors thrust agrees with the numerical references and power does not | thrust inside or near the OLAF interval; power above it, more with point than with ring sampling (§3.7) | code-to-code, unresolved |
| 5 | The numerical error of the production definition is not bounded | the largest numerical term identified is the projection width (<!-- BEGIN value:overview/budget/pv_epsilon/magnitude|.1f -->7.5<!-- END value:overview/budget/pv_epsilon/magnitude|.1f --> pp on an early definition); mesh and time step are not assessed; the IEA numerical terms of at most <!-- BEGIN value:overview/budget/iea_window/magnitude|.1f -->0.5<!-- END value:overview/budget/iea_window/magnitude|.1f --> % come from a screening on one rotor in another configuration (Table 4.5, §4.3) | not assessed |
| 6 | The negative findings are part of the result | stall, root, power excess, ASM offset, non-closing references | define the work for a publication (§4.7) |

## 5.2 Statement of the solver claim

turbinesFoam ALM and ASM, with the production definition, are *assessed against* the NREL Phase VI measurement and agree with it within ±<!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> % for rotor power and thrust at 5–7 m/s and for the outer-span normal force up to 10 m/s. They can be used quantitatively as a flow solver for a stall-regulated rotor in steady, uniform, aligned, attached flow within that range, as a conditional consistency result with one mesh, one time step and an estimated experimental uncertainty. They must not be used quantitatively for the root station, for power and thrust at 8–10 m/s or in stall, and, for the IEA rotors, the power is not supported to better than the excess over OLAF of Table 4.3 until the open items of §4.8 are closed. The wake and the coupling with a flexible structure are outside the evidence of this report.

## Summary

- Conditionally usable, as consistency, for attached-flow loads on Phase VI (5–7 m/s) and outer-span $c_n$ (5–10 m/s), the condition being a mesh and time-step study of the production definition and $\epsilon/h$ = 2 against the guideline of $\gtrsim 4$; not for the root, 8–10 m/s loads, stall or large-rotor power; the ASM is not supported as a replacement for the ALM (Table 4.1).
- The budget does not yet bound the numerical error: mesh and time step of the production definition are not assessed, the projection width is a numerical term of <!-- BEGIN value:overview/budget/pv_epsilon/magnitude|.1f -->7.5<!-- END value:overview/budget/pv_epsilon/magnitude|.1f --> pp on an early definition, and the IEA numerical terms of at most <!-- BEGIN value:overview/budget/iea_window/magnitude|.1f -->0.5<!-- END value:overview/budget/iea_window/magnitude|.1f --> % come from a screening on one rotor in another configuration (Table 4.5).
- A CFD run costs <!-- BEGIN value:overview/cost/alm_point_over_olaf/min|.0f -->153<!-- END value:overview/cost/alm_point_over_olaf/min|.0f -->–<!-- BEGIN value:overview/cost/alm_point_over_olaf/max|.0f -->999<!-- END value:overview/cost/alm_point_over_olaf/max|.0f --> times more core-hours than OLAF on the same rotor (Table 4.6).
- What is publishable is an assessment of published methods with its negative findings; three routes and ten open items are in §4.7 and §4.8.
