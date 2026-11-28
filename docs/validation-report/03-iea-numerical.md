# 3. IEA 3.4 MW, 15 MW and 22 MW: code-to-code comparison with OpenFAST, OLAF and CCBlade

**Question and answer.** Do the turbinesFoam actuator line (ALM) and actuator surface (ASM) reproduce the rotor loads that numerical codes (OpenFAST BEM and OLAF, CCBlade, WISDEM) give for the IEA 3.4, 15 and 22 MW reference rotors at rated, steady, attached flow? Thrust and the normal blade load reproduce: the thrust coefficient lies inside, or within a few percent of, the interval spanned by OLAF, and on the IEA 15 MW rotor the angle of attack and the normal load agree with OLAF along the blade. Power does not: it is above the whole interval of the references on all three rotors, more with the Phase VI production definition (point sampling) than with ring sampling, and the ASM exceeds the ALM by more than the 3 % criterion set before the runs under ring sampling (§3.11; the verdict numbers are in Table 4.1).

## 3.1 Purpose and scope

**What a code-to-code comparison can show.** The published performance of the IEA 3.4-130-RWT, IEA 15-240-RWT and IEA 22-280-RWT is the output of design codes [Bortolotti2019; Gaertner2020; Zahle2024]. Here turbinesFoam (ALM and ASM, the CFD side of the project) is compared with OpenFAST/AeroDyn run as blade-element-momentum theory (BEM) and with the OLAF free-vortex wake (FVW), with the CCBlade BEM, and with the published WISDEM table. Agreement shows that the implementation chain (geometry mapping, polars, force projection, tip and root treatment, numerics) reproduces what other codes do from the same inputs. It cannot show physical truth, because BEM, OLAF and the ALM all use the same two-dimensional polar tables, and it cannot separate a modelling difference from a difference in set-up between the codes (§3.2.4). Only the ALM and ASM element types are reported; the blade-mesh variant of the ASM is not part of this report.

**Terms used throughout** (defined here once; App. D.2 repeats them):

- **IEA configuration, ring sampling with the near-tip correction, production definition**: the sets of runs of Table 3.2. The *production definition* is the Phase VI configuration of Table 1.2: velocity sampled at the element (point sampling) and the near-tip correction on. The ASM ignores the sampling setting, so its run is both the production-definition ASM and the ring-sampling one.
- **BEM class**: the references that are blade-element-momentum codes (OpenFAST/AeroDyn BEM, CCBlade, WISDEM).
- **Reported, from loads, force-integrated**: the three ways of obtaining the OLAF $C_P$ and $C_T$. *Reported* is the coefficient the code itself gives (`RtFldCp`, `RtFldCt`; `RtAeroCp`, `RtAeroCt` on the 3.4 and 22 MW rotors). *From loads* (called shaft-derived on the 15 MW rotor) is the coefficient re-derived from its rotor or shaft torque and thrust over $\tfrac12\rho\pi R^2V^n$, the normalisation of the CFD. *Force-integrated* is the coefficient integrated from its blade-node forces.
- **Reference interval; over the top, over the bottom**: the interval spans the values of one class (OLAF, or all codes) at the CFD operating point. A deviation is 100 (case − end)/end at its highest value (*over the top*) or its lowest (*over the bottom*); a case inside the interval is negative over the top and positive over the bottom, and a range of deviations over the rotors always names the end.

**Organisation.** §3.2 sets up the cases and the references; §3.3 is the numerical verification (a screening); §3.4–§3.6 analyse the IEA 15 MW rotor in the IEA configuration (rotor level, spanwise loads, ASM against ALM); §3.7 compares the three rotors with ring sampling and with the production definition, with the uncertainty of the averaging window, the excess against the spread of the references and the scaling over the rotors; §3.8 ranks where the differences may arise, §3.9 states what is and is not supported, §3.10 lists the open items and §3.11 summarises. Appendix C holds the provenance, the full tables and the multi-geometry data.

## 3.2 Case and reference set-up

### 3.2.1 Rotor and operating point

The IEA 15-240-RWT is a three-bladed upwind 15 MW rotor [Gaertner2020]. The case uses the projected tip radius R = 120.67532 m (OpenFAST `TipRad` 120.97 m with a precone of −4°), the hub radius is 3.97 m; the three radii that circulate for this rotor and the reason for this choice are in App. C.5. The operating point is the rated point of [Gaertner2020] (Table 3.1): uniform steady inflow, no shear, no yaw, no shaft tilt in the CFD.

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

### 3.2.2 Blade, element mapping and polars

The blade table has <!-- BEGIN value:blade/stations|d -->50<!-- END value:blade/stations|d --> stations from the AeroDyn blade file. The chord peaks at <!-- BEGIN value:blade/chord_max_m|.3f -->5.765<!-- END value:blade/chord_max_m|.3f --> m at r/R = <!-- BEGIN value:blade/r_over_R_chord_max|.3f -->0.230<!-- END value:blade/r_over_R_chord_max|.3f -->; the twist runs from <!-- BEGIN value:blade/twist_root_deg|.2f -->15.59<!-- END value:blade/twist_root_deg|.2f -->° at the root to <!-- BEGIN value:blade/twist_tip_deg|.2f -->-1.24<!-- END value:blade/twist_tip_deg|.2f -->° at the tip. Each blade is discretised into 147 elements (three per blade-table segment, about 0.80 m); prebend, sweep, curve angle and precone are carried per element. Each station has its own polar converted from the AeroDyn airfoil tables; the lift Reynolds rescaling is switched off (the tables carry the nominal Reynolds number $3\times10^6$, the rated-point value is of order $10^7$) and the drag rescaling stays on (§1.4.4); the circular root stations have a polar with zero lift. The same tables feed OpenFAST, OLAF and CCBlade, which is why polar errors are shared and invisible in this comparison. Geometry, polar tables and the mapping rules are in App. C.4.

### 3.2.3 Run map and configurations

Section 3 uses three sets of runs, named in the first column of Table 3.2 and by those names in the rest of the section.

**Table 3.2. Run map: the sets of runs of Section 3, their configuration and where they are analysed**

| name | rotors | model and tip treatment | velocity sampling | near-tip $F_{Cl}$ | runs | tables |
|---|---|---|---|---|---|---|
| IEA configuration | IEA 15 MW | ALM and ASM with the D&S tip + Glauert root (current library); Glauert tip + root (earlier library) | ALM: ring; ASM: chord strips | off | 20 revolutions; mesh screening (4 revolutions); time-step pair; continuations | 3.6–3.11; App. C.3–C.20 |
| IEA configuration, earlier run | IEA 22 MW | ALM, D&S tip | ring | off | one run, 23 revolutions | App. C.21–C.22 |
| ring sampling with the near-tip correction | IEA 3.4, 15, 22 MW | ALM and ASM, D&S tip + Glauert root | ALM: ring; ASM: chord strips | on | 20 revolutions from a fresh start | 3.12–3.16; App. C.23–C.28 |
| production definition | IEA 3.4, 15, 22 MW | ALM and ASM, D&S tip + Glauert root | ALM: point; ASM: chord strips | on | 20 revolutions from a fresh start | 3.12–3.16; App. C.23–C.28 |

The last two sets are <!-- BEGIN value:multigeom/n_cases|d -->12<!-- END value:multigeom/n_cases|d --> cases, of which <!-- BEGIN value:multigeom/n_distinct_runs|d -->9<!-- END value:multigeom/n_distinct_runs|d --> are distinct runs: the ASM does not read the sampling setting (§3.7), so its ring and point cases are one run.

Table 3.3 sets the IEA configuration, read from the rendered case dictionaries of the runs, beside the production definition of Phase VI (§1.2, Table 1.2). The IEA configuration is not the production definition: it differs in the velocity sampling, in the near-tip correction and in the projection width against the chord. Symbols: ε is the projection width, $m_f$ the mesh factor and h the finest cell, so ε = 2 $m_f$ h; ε/c is the width in chords (§1.4.6).

Two tip treatments are compared in the IEA configuration: the **D&S arm** (D&S tip correction, Glauert root; current library, fresh 20-revolution runs) and the **Glauert arm** (Glauert tip factor and root; an earlier library version, App. C.1). The mesh series belongs to the Glauert arm. Run labels used in the tables and the directories they stand for are in App. C.1.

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

In the IEA configuration the projection width is comparable to or larger than the chord over most of the blade: the chord is <!-- BEGIN value:configuration/iea/chord_over_h_max|.1f -->3.1<!-- END value:configuration/iea/chord_over_h_max|.1f --> cells at its maximum and <!-- BEGIN value:configuration/iea/chord_over_h_at/r088|.1f -->1.3<!-- END value:configuration/iea/chord_over_h_at/r088|.1f --> cells at r/R 0.88 (App. C.6, Table C.19).

### 3.2.4 The reference models and what they share with the CFD

- **OpenFAST AeroDyn BEM** (`Wake_Mod` 1): blade-element momentum with Prandtl tip and hub loss, tangential induction, dynamic BEM [OpenFAST-AD].
- **OpenFAST AeroDyn with OLAF** (`Wake_Mod` 3): the free-vortex wake of OLAF, a lifting line coupled to vortex lattice and wake panels, so no tip-loss factor is applied [Shaler2020; OpenFAST-OLAF]. One run of 15 revolutions at dt = 0.005 s with 524 near-wake panels and age-based wake regularisation; no sensitivity study to the regularisation or the discretisation was made, so the OLAF values carry an unquantified discretisation uncertainty in addition to the normalisation spread below.
- **CCBlade**: the BEM code used for the spanwise BEM profile (rated point, no shear, precone 4°) [Ning2014].
- **WISDEM**: the published rotor-performance table of [Gaertner2020].

The OpenFAST references are **not identical** to the CFD cases (Table 3.4). They carry a 6° shaft tilt, a potential-flow tower influence with tower shadow, and the Beddoes–Leishman unsteady-aerodynamics model (`UA_Mod` 3); the CFD cases have no tilt, quasi-steady polars and a tower modelled as an actuator line. The OpenFAST BEM run in the tables is at 10.59 m/s and 7.56 rpm, not at the CFD operating point (10.659 m/s, 7.518 rpm); it is shown for context, labelled as such, and excluded from every interval and from every percentage quoted in the findings.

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

A rotor tilted by 6° to a uniform wind sees the axial component V cos 6°: to first order its power coefficient is reduced by cos³ = <!-- BEGIN value:reference_setup/cos3_tilt|.4f -->0.9837<!-- END value:reference_setup/cos3_tilt|.4f --> and its thrust coefficient by cos² = <!-- BEGIN value:reference_setup/cos2_tilt|.4f -->0.9891<!-- END value:reference_setup/cos2_tilt|.4f -->. This is used only as a labelled first-order allowance (the "tilt" column of Table 3.8); it also affects $C_T$, the angle of attack and the spanwise loads, which are quoted untilted; no tilted CFD case was run.

**The OLAF reference does not close.** The OLAF run reports $C_P$ = <!-- BEGIN value:references/olaf/cp|.4f -->0.5312<!-- END value:references/olaf/cp|.4f --> and $C_T$ = <!-- BEGIN value:references/olaf/ct|.4f -->0.8288<!-- END value:references/olaf/ct|.4f --> (the rotor-average coefficients, `RtFldCp` and `RtFldCt`). Normalising its shaft torque and thrust the CFD way gives <!-- BEGIN value:references/olaf/cp_from_torque|.4f -->0.5165<!-- END value:references/olaf/cp_from_torque|.4f --> (<!-- BEGIN value:references/olaf/cp_derived_pct|+.1f -->-2.8<!-- END value:references/olaf/cp_derived_pct|+.1f --> %) and <!-- BEGIN value:references/olaf/ct_from_thrust|.4f -->0.9008<!-- END value:references/olaf/ct_from_thrust|.4f --> (<!-- BEGIN value:references/olaf/ct_derived_pct|+.1f -->+8.7<!-- END value:references/olaf/ct_derived_pct|+.1f --> %), and integrating its blade-node forces over the blade gives <!-- BEGIN value:references/olaf_int/cp|.4f -->0.5063<!-- END value:references/olaf_int/cp|.4f --> and <!-- BEGIN value:references/olaf_int/ct|.4f -->0.8135<!-- END value:references/olaf_int/ct|.4f -->. The thrust difference has the sign expected if the shaft thrust includes the rotor-weight component along the tilted shaft (a hypothesis, not verified); the $C_P$ difference is unexplained. The reference is therefore taken as an interval, with the provenance of each end (Table 3.5): the OLAF interval spans its three values and carries a normalisation uncertainty of about 5 % in $C_P$ that this study did not resolve. Comparisons are given over the top and over the bottom of that interval (§3.1); the comparison with the reported value alone (<!-- BEGIN value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f -->+6.1<!-- END value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f --> %) is the most favourable one. The OLAF spanwise profile is that of the 15-revolution run (App. C.7). On the 3.4 and 22 MW rotors the same check closes better (the $C_P$ from the loads is <!-- BEGIN value:multigeom/iea34/closure/olaf/cp/loads_vs_reported_pct|+.1f -->-1.7<!-- END value:multigeom/iea34/closure/olaf/cp/loads_vs_reported_pct|+.1f --> and <!-- BEGIN value:multigeom/iea22/closure/olaf/cp/loads_vs_reported_pct|+.1f -->-1.7<!-- END value:multigeom/iea22/closure/olaf/cp/loads_vs_reported_pct|+.1f --> % from the reported one, against <!-- BEGIN value:multigeom/iea15/closure/olaf/cp/loads_vs_reported_pct|+.1f -->-2.8<!-- END value:multigeom/iea15/closure/olaf/cp/loads_vs_reported_pct|+.1f --> % on the 15 MW rotor; App. C.9, Table C.28), and the 15 MW $C_T$ mismatch has the opposite sign to theirs.

The intervals that the references span at the CFD operating point are in Table 3.5; every value with its provenance is Table C.5.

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

## 3.3 Numerical verification (screening)

The verification evidence is a screening, not a convergence study: it is thin, it was made on the Glauert arm with an earlier library, and it does not reach the level of a convergence study. What exists is a four-mesh series at revolution 4, one time-step pair on one mesh, and the revolution-by-revolution decay of the 20-revolution runs. The sensitivity of the three-rotor runs to the averaging window is in §3.7 (Table 3.14).

### 3.3.1 Mesh screening

Four meshes were run to a common horizon of 4 revolutions with the same configuration (Glauert tip and root). The platform derives the time step from the finest cell, so the series refines space and time together; the cell size is derived from each run's own step (h = dt Ω R / 0.95). Meshes M0–M2 are uniform, M3 is the snappy refinement used for the 20-revolution runs: they are not one mesh family (Table 3.6, Fig. 3.1).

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

**Fig. 3.1. Mesh screening at revolution 4.** Left: $C_P$ per revolution of the four meshes (all still decaying, δ₄ ≈ −3 %/rev); right: fit of the rev-4 values against the finest cell (one degree of freedom). What to see: the level falls with refinement, by <!-- BEGIN value:mesh/step_pct/0|+.2f -->-2.59<!-- END value:mesh/step_pct/0|+.2f --> %, <!-- BEGIN value:mesh/step_pct/1|+.2f -->-0.95<!-- END value:mesh/step_pct/1|+.2f --> % and <!-- BEGIN value:mesh/step_pct/2|+.2f -->-0.29<!-- END value:mesh/step_pct/2|+.2f --> % from one mesh to the next.

![Mesh screening at revolution 4 and coupled-refinement fit](figures/iea/fig03_mesh_convergence.png)

The steps shrink, but four points, a transient level (revolution 4, 8 % above the later level) and a time step tied to h limit what the series can say: a three-parameter fit has one degree of freedom, its exponent is that of the coupled space–time refinement, and its asymptote is an asymptote of the revolution-4 level, not of the converged one (App. C.3, Table C.11). The supported statement is that the dependence of $C_P$ on the mesh between M2 and M3 is of the order of 0.3 % at revolution 4, small against the differences between the runs and the references; no mesh finer than M3 was run, so a finer-mesh effect is not excluded.

### 3.3.2 Time step

On the Glauert-arm run (mesh M3, the only arm and mesh with a time-step pair) the 20-revolution run was continued for five more revolutions with the time step halved (Table 3.7). The direct difference is <!-- BEGIN value:timestep/direct_pct|+.2f -->-0.35<!-- END value:timestep/direct_pct|+.2f --> %, but the reference arm is still drifting at <!-- BEGIN value:long_runs/m3/drift_pct_per_rev|+.3f -->-0.065<!-- END value:long_runs/m3/drift_pct_per_rev|+.3f --> %/rev at revolution 20, so most of the difference is convergence that arm still owed. Extrapolating each arm geometrically (Aitken, on the last three revolution means) gives asymptotes that differ by <!-- BEGIN value:timestep/asymptote_pct|+.2f -->-0.19<!-- END value:timestep/asymptote_pct|+.2f --> %, inside the 0.3 % criterion set for the platform, the acceptance limit on the effect of the time step on the asymptotic $C_P$ (platform-freeze record, App. C.1). The time step therefore does not carry the result at the 0.2–0.4 % level on this mesh; the pair was not repeated on another mesh or on the D&S arm.

<!-- BEGIN table:timestep_check|Table 3.7 -->
**Table 3.7. Time-step check on mesh M3 (ALM, Glauert tip; screening: one mesh, one pair of time steps, the dt arm is the mean of its revolution 20 alone while the dt/2 arm is the mean of revolutions 24-25)**

| arm | revolutions | C_P, mean of revs | drift δ_n [%/rev] | C_P asymptote (Aitken) |
|---|---|---|---|---|
| dt = 0.0187 s | 20 | 0.53633 | -0.065 | 0.53443 |
| dt/2 = 0.00935 s | 24-25 | 0.53444 | -0.029 | 0.53342 |
| difference dt/2 over dt [%] |  | -0.35 |  | -0.19 |

*Provenance: App. C.1.*
<!-- END table:timestep_check|Table 3.7 -->

### 3.3.3 Iterative (revolution) convergence

The 20-revolution runs decay geometrically towards a level (Fig. 3.2). One definition of the drift is used throughout: δₙ = (C_{P,n} − C_{P,n−1})/C_{P,n−1} in %/rev at the last simulated revolution n; a level is "the mean of revolutions 19–20"; an extrapolated value is the "asymptote (Aitken)". At revolution 20 the drift is <!-- BEGIN value:long_runs/t19_alm/drift_pct_per_rev|+.3f -->-0.071<!-- END value:long_runs/t19_alm/drift_pct_per_rev|+.3f --> %/rev (ALM, D&S tip), <!-- BEGIN value:long_runs/t19_asm/drift_pct_per_rev|+.3f -->-0.077<!-- END value:long_runs/t19_asm/drift_pct_per_rev|+.3f --> (ASM, D&S tip), <!-- BEGIN value:long_runs/m3/drift_pct_per_rev|+.3f -->-0.065<!-- END value:long_runs/m3/drift_pct_per_rev|+.3f --> (ALM, Glauert tip) and <!-- BEGIN value:long_runs/asm_g/drift_pct_per_rev|+.3f -->-0.070<!-- END value:long_runs/asm_g/drift_pct_per_rev|+.3f --> (ASM, Glauert tip). The Aitken asymptote differs by <!-- BEGIN value:long_runs/t19_alm/asymptote_gap_pct|+.1f -->-0.4<!-- END value:long_runs/t19_alm/asymptote_gap_pct|+.1f --> % from the mean of revolutions 19–20 (ALM, D&S tip: <!-- BEGIN value:long_runs/t19_alm/cp|.4f -->0.5637<!-- END value:long_runs/t19_alm/cp|.4f --> and <!-- BEGIN value:long_runs/t19_alm/asymptote|.4f -->0.5613<!-- END value:long_runs/t19_alm/asymptote|.4f -->), so every $C_P$ level quoted here is about 0.4 % above its own asymptote; this is small against the findings, and is not corrected for. The continuation runs (revolutions 21–23 after a restart) are still relaxing (δ = <!-- BEGIN value:long_runs/ctrl/drift_pct_per_rev|+.2f -->-0.45<!-- END value:long_runs/ctrl/drift_pct_per_rev|+.2f --> and <!-- BEGIN value:long_runs/ds_cont/drift_pct_per_rev|+.2f -->-0.39<!-- END value:long_runs/ds_cont/drift_pct_per_rev|+.2f --> %/rev) and are used only for the same-library tip pair of Table 3.9. The full per-run table is Table C.3 and the selected revolutions are Table C.8 (App. C.3).

**Fig. 3.2. $C_P$ history of the runs against the references (all retained runs).** What to see: every run decays geometrically and none has reached its asymptote; the references are horizontal lines, the OLAF interval a band. The y-axis is truncated to 0.45–0.70.

![C_P history of the runs against the references](figures/iea/fig05_rev_history.png)

## 3.4 Rotor-level results

The four configurations are the D&S and Glauert tip arms of the ALM and the ASM (Table 3.8). $C_P$ and $C_T$ are the module outputs averaged over the last two complete revolutions; the torque coefficient $C_Q$ carries the same relative error as $C_P$ (Q = P/Ω) and is in Table C.3. Percentages are over the top and over the bottom of the OLAF interval of Table 3.5 (not against one point), with the first-order tilt allowance in its own column.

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

**Fig. 3.3. $C_P$ and $C_T$ of the four configurations against the references.** The axes start at zero. The light band is the range of all reference values at the CFD operating point, the dark band the OLAF interval; WISDEM and CCBlade are horizontal lines; the dashed line is the OpenFAST BEM run at 10.59 m/s and 7.56 rpm, a different operating point. What to see: $C_T$ of the D&S ALM lies inside the OLAF band, $C_P$ of every configuration lies above it.

![C_P and C_T of the four configurations and the reference bands](figures/iea/fig06_rotor_coefficients.png)

Reading Table 3.8 and Fig. 3.3:

- The D&S ALM is <!-- BEGIN value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f -->+6.1<!-- END value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f --> to <!-- BEGIN value:rotor_interval/t19_alm/cp_vs_olaf_bottom_pct|+.1f -->+11.3<!-- END value:rotor_interval/t19_alm/cp_vs_olaf_bottom_pct|+.1f --> % above the OLAF interval in $C_P$ and inside it in $C_T$ (<!-- BEGIN value:rotor_interval/t19_alm/ct_vs_olaf_top_pct|+.1f -->-8.6<!-- END value:rotor_interval/t19_alm/ct_vs_olaf_top_pct|+.1f --> to <!-- BEGIN value:rotor_interval/t19_alm/ct_vs_olaf_bottom_pct|+.1f -->+1.2<!-- END value:rotor_interval/t19_alm/ct_vs_olaf_bottom_pct|+.1f --> %). With the tilt allowance the gap to the reported OLAF $C_P$ is <!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f -->+4.4<!-- END value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f --> % (<!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_int_pct|+.1f -->+9.5<!-- END value:tilt_adjusted/t19_alm/vs_olaf_int_pct|+.1f --> % against the force-integrated value).
- The Glauert-tip ALM is closest to the reported OLAF $C_P$ (<!-- BEGIN value:rotor_agreement/m3/olaf/cp_pct|+.1f -->+1.0<!-- END value:rotor_agreement/m3/olaf/cp_pct|+.1f --> %), but its $C_T$ is below the OLAF interval, and its tip band is under-loaded (§3.5). It is closer in $C_P$ because the Glauert tip factor removes the tip-band excess over the force-integrated OLAF profile (<!-- BEGIN value:torque_excess/m3/bands/0.9-1|+.3f -->+0.003<!-- END value:torque_excess/m3/bands/0.9-1|+.3f --> in r/R 0.9–1.0, against <!-- BEGIN value:torque_excess/t19_alm/bands/0.9-1|+.3f -->+0.020<!-- END value:torque_excess/t19_alm/bands/0.9-1|+.3f --> for the D&S ALM), not because the 0.7–0.9 excess is smaller (<!-- BEGIN value:torque_excess/m3/bands/0.7-0.9|+.3f -->+0.029<!-- END value:torque_excess/m3/bands/0.7-0.9|+.3f --> against <!-- BEGIN value:torque_excess/t19_alm/bands/0.7-0.9|+.3f -->+0.030<!-- END value:torque_excess/t19_alm/bands/0.7-0.9|+.3f -->).
- Both ASM configurations are above the OLAF interval in $C_P$, from <!-- BEGIN value:rotor_interval/asm_g/cp_vs_olaf_top_pct|+.1f -->+8.1<!-- END value:rotor_interval/asm_g/cp_vs_olaf_top_pct|+.1f --> % over its top (Glauert tip) up to <!-- BEGIN value:rotor_interval/t19_asm/cp_vs_olaf_bottom_pct|+.1f -->+19.8<!-- END value:rotor_interval/t19_asm/cp_vs_olaf_bottom_pct|+.1f --> % over its bottom (D&S tip).
- The provisional acceptance band for $C_P$ of the Model Definition, [<!-- BEGIN value:model_definition_band/lo|.3f -->0.476<!-- END value:model_definition_band/lo|.3f -->, <!-- BEGIN value:model_definition_band/hi|.3f -->0.546<!-- END value:model_definition_band/hi|.3f -->], set before the IEA runs, is exceeded by the D&S ALM and contains the Glauert ALM (<!-- BEGIN value:long_runs/m3/cp|.4f -->0.5365<!-- END value:long_runs/m3/cp|.4f -->).

**Controlled pairs.** Table 3.9 isolates one change at a time: the blade model (ASM over ALM) and the tip treatment (D&S over Glauert tip on the same library, continuation revolutions 22–23, still relaxing). The rotational-augmentation and nacelle pairs and the difference between the two Glauert-tip libraries are in App. C.3 (Table C.9). Du–Selig rotational augmentation with unit coefficients adds <!-- BEGIN value:pairs/ra_over_m3/cp_pct|+.2f -->+0.74<!-- END value:pairs/ra_over_m3/cp_pct|+.2f --> % in $C_P$ (mostly at the stalled root) and the nacelle <!-- BEGIN value:pairs/nac_on_over_nac_off/cp_pct|+.2f -->+0.27<!-- END value:pairs/nac_on_over_nac_off/cp_pct|+.2f --> %. The ASM pairs are discussed in §3.6.

<!-- BEGIN table:model_pairs_main|Table 3.9 -->
**Table 3.9. Controlled pairs at the rotor level: the blade model and the tip treatment (B over A; mean of the revolutions of B / A); the rotational-augmentation and nacelle pairs: App. C.3**

| pair | mean of revs B / A | C_P B | C_P A | C_P [%] | C_T [%] | C_Q [%] |
|---|---|---|---|---|---|---|
| ASM over ALM, Glauert tip + root | 19-20 / 19-20 | 0.5743 | 0.5365 | +7.05 | +2.19 | +7.05 |
| ASM over ALM, D&S tip + Glauert root | 19-20 / 19-20 | 0.6066 | 0.5637 | +7.61 | +2.54 | +7.61 |
| D&S tip over Glauert tip (same library, continuation revs) | 22-23 / 22-23 | 0.5666 | 0.5461 | +3.77 | +5.01 | +3.77 |

*Provenance: App. C.1.*
<!-- END table:model_pairs_main|Table 3.9 -->

**Independent turbinesFoam result on the same rotor.** [Miroux2024] report $C_P$ <!-- BEGIN value:literature/miroux_of/cp|.3f -->0.527<!-- END value:literature/miroux_of/cp|.3f --> and $C_T$ <!-- BEGIN value:literature/miroux_of/ct|.3f -->0.804<!-- END value:literature/miroux_of/ct|.3f --> for a turbinesFoam ALM at a slightly different point (10.59 m/s, TSR 9, with tower and floating platform). The D&S ALM here is <!-- BEGIN value:literature/miroux_of/cp_over_pct|+.1f -->+7.0<!-- END value:literature/miroux_of/cp_over_pct|+.1f --> % above it in $C_P$ and <!-- BEGIN value:literature/miroux_of/ct_over_pct|+.1f -->+2.4<!-- END value:literature/miroux_of/ct_over_pct|+.1f --> % in $C_T$; the configuration of that run (tip correction, projection width, sampling) is not documented in the source, so the difference cannot be attributed (App. C.3). Blade-resolved URANS studies exist for this rotor at other wind speeds ([Yi2026]; [deOliveira2023]); they are not at the rated point and are not used as arbiters.

## 3.5 Spanwise loads

In this section $c_n$ and $c_t$ are the force coefficients normal and tangential to the **rotor plane** (the pair CCBlade provides), not to the chord as in §2; OLAF's chord-frame values are rotated into the rotor plane with the local twist. Blade 1 of each run is averaged over the last two revolutions; ratios are run / reference (Table 3.10, Fig. 3.4).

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

**Fig. 3.4. Band ratios of the D&S ALM and ASM to CCBlade and OLAF.** What to see: $c_n$ and the angle of attack stay within a few percent and a few tenths of a degree of the references over r/R 0.3–0.9, while $c_t$ grows with radius; the ASM is above the ALM in the outer bands.

![Band ratios of the D&S ALM and ASM to CCBlade and OLAF](figures/iea/fig10_band_ratios.png)

Station-wise on 0.3 ≤ r/R ≤ 0.9 the D&S ALM against the converged OLAF gives: angle of attack <!-- BEGIN value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f -->+0.15<!-- END value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f -->° (mean difference), $c_n$ <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f -->+1.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f --> % (RMS <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/rms_pct|.1f -->2.2<!-- END value:spanwise_stats/t19_alm/olaf/c_n/rms_pct|.1f --> %, maximum <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/max_abs_pct|.1f -->5.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/max_abs_pct|.1f --> % at r/R <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/r_at_max|.3f -->0.899<!-- END value:spanwise_stats/t19_alm/olaf/c_n/r_at_max|.3f -->), $c_t$ <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/mean_pct|+.1f -->+7.5<!-- END value:spanwise_stats/t19_alm/olaf/c_t/mean_pct|+.1f --> % (RMS <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/rms_pct|.1f -->10.5<!-- END value:spanwise_stats/t19_alm/olaf/c_t/rms_pct|.1f --> %, maximum <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/max_abs_pct|.1f -->24.9<!-- END value:spanwise_stats/t19_alm/olaf/c_t/max_abs_pct|.1f --> % at r/R <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/r_at_max|.3f -->0.899<!-- END value:spanwise_stats/t19_alm/olaf/c_t/r_at_max|.3f -->). Against CCBlade the same quantities are <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/alpha [deg]/mean_diff|+.2f -->+0.39<!-- END value:spanwise_stats/t19_alm/ccblade/alpha [deg]/mean_diff|+.2f -->°, <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/c_n/mean_pct|+.1f -->+3.7<!-- END value:spanwise_stats/t19_alm/ccblade/c_n/mean_pct|+.1f --> % and <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/c_t/mean_pct|+.1f -->+11.4<!-- END value:spanwise_stats/t19_alm/ccblade/c_t/mean_pct|+.1f --> %. The criterion that $c_n$ lies within ±10 % of OLAF in each of the bands 0.3–0.5, 0.5–0.7 and 0.7–0.9 is met by the D&S arms; the tip band 0.9–1.0 is reported, not a criterion. Per-band values, the ASM/ALM comparison and the figures of $c_n$, $c_t$ and the angle of attack along the blade are in App. C.6.

The tangential force grows relative to both references with radius ($c_t$ / OLAF for the D&S ALM: <!-- BEGIN value:spanwise_bands/t19_alm/0.3-0.5/olaf/ct_ratio|.3f -->0.998<!-- END value:spanwise_bands/t19_alm/0.3-0.5/olaf/ct_ratio|.3f -->, <!-- BEGIN value:spanwise_bands/t19_alm/0.5-0.7/olaf/ct_ratio|.3f -->1.036<!-- END value:spanwise_bands/t19_alm/0.5-0.7/olaf/ct_ratio|.3f -->, <!-- BEGIN value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f -->1.144<!-- END value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f -->, <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f -->1.273<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f --> in the four outer bands) while $c_n$ and the angle of attack stay close: the excess is in the force component that makes torque, not in the load level.

**Where the power excess lies.** Integrating 3 $F_t$ r dr Ω along the blade and splitting by band (OLAF from its own node forces; Table 3.11, Fig. 3.5): for the D&S ALM <!-- BEGIN value:torque_excess/t19_alm/outboard_share_pct|.0f -->91<!-- END value:torque_excess/t19_alm/outboard_share_pct|.0f --> % of the excess over the force-integrated OLAF profile (total <!-- BEGIN value:torque_excess/t19_alm/total|+.4f -->+0.0551<!-- END value:torque_excess/t19_alm/total|+.4f --> in $C_P$) lies at r/R ≥ 0.7, and inboard of r/R = 0.5 the two agree to within 0.001. The Glauert arm shows the same outboard excess in 0.7–0.9 (<!-- BEGIN value:torque_excess/m3/bands/0.7-0.9|+.3f -->+0.029<!-- END value:torque_excess/m3/bands/0.7-0.9|+.3f -->) with a small tip-band excess (<!-- BEGIN value:torque_excess/m3/bands/0.9-1|+.3f -->+0.003<!-- END value:torque_excess/m3/bands/0.9-1|+.3f -->): the tip treatment accounts for the 0.9–1.0 band, not for the 0.7–0.9 band. The integrated $C_P$ of the ALM (<!-- BEGIN value:torque_distribution/t19_alm/cp_integrated|.4f -->0.5614<!-- END value:torque_distribution/t19_alm/cp_integrated|.4f -->) reproduces the module value (<!-- BEGIN value:long_runs/t19_alm/cp|.4f -->0.5637<!-- END value:long_runs/t19_alm/cp|.4f -->) to within 0.5 %. The distribution per band is Table C.18.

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

**Fig. 3.5. Torque per unit span and cumulative $C_P$.** What to see: the cumulative $C_P$ curves separate from the OLAF curve only beyond r/R ≈ 0.7.

![Torque per unit span and cumulative power coefficient](figures/iea/fig11_torque_distribution.png)

## 3.6 ASM against ALM

No ASM run on a mesh finer than M3 exists, so the offset between ASM and ALM on the IEA rotor cannot be separated from the resolution of this mesh. The ASM exceeds the ALM by <!-- BEGIN value:pairs/asm_g_over_m3/cp_pct|+.2f -->+7.05<!-- END value:pairs/asm_g_over_m3/cp_pct|+.2f --> % in $C_P$ with the Glauert tip and <!-- BEGIN value:pairs/t19_asm_over_t19_alm/cp_pct|+.2f -->+7.61<!-- END value:pairs/t19_asm_over_t19_alm/cp_pct|+.2f --> % with the D&S tip; the thrust changes by only <!-- BEGIN value:pairs/asm_g_over_m3/ct_pct|+.2f -->+2.19<!-- END value:pairs/asm_g_over_m3/ct_pct|+.2f --> % and <!-- BEGIN value:pairs/t19_asm_over_t19_alm/ct_pct|+.2f -->+2.54<!-- END value:pairs/t19_asm_over_t19_alm/ct_pct|+.2f --> % (Table 3.9). On Phase VI the ASM reproduces the ALM within 0.46 percentage points in the power and thrust errors (§2.4.3, Table 2.10), as expected from a formulation that deposits strips at the same sampled velocity. The 3 % equivalence criterion set before the IEA ASM runs is therefore **not met**.

By band (App. C.6, Table C.17) the surface sees a higher local angle of attack than the line (+0.16 to +0.95° by band, <!-- BEGIN value:asm_vs_alm_bands/D&S + Glauert root/0.1-1/d_alpha|+.2f -->+0.40<!-- END value:asm_vs_alm_bands/D&S + Glauert root/0.1-1/d_alpha|+.2f -->° pooled with the D&S tip) and the load follows through the polar; $c_t$ of the ASM over the ALM is <!-- BEGIN value:asm_vs_alm_bands/D&S + Glauert root/0.1-1/ct_ratio|.3f -->1.028<!-- END value:asm_vs_alm_bands/D&S + Glauert root/0.1-1/ct_ratio|.3f --> pooled and <!-- BEGIN value:asm_vs_alm_bands/D&S + Glauert root/0.7-0.9/ct_ratio|.3f -->1.113<!-- END value:asm_vs_alm_bands/D&S + Glauert root/0.7-0.9/ct_ratio|.3f --> at r/R 0.7–0.9. With the same polars but not the same velocity sampling (ring for the ALM, chord-strip midpoints for the ASM, Table 3.3) the ASM therefore does not reproduce the ALM on this mesh, and it does not improve the agreement with the references. The runs of §3.7 add a controlled comparison: the ASM samples on chord strips whatever the sampling setting, and with the ALM set to point sampling (the production definition) the two differ by <!-- BEGIN value:multigeom/iea34/contrasts/asm_over_alm_point/cp_pct|+.1f -->-4.0<!-- END value:multigeom/iea34/contrasts/asm_over_alm_point/cp_pct|+.1f --> % (3.4 MW), <!-- BEGIN value:multigeom/iea15/contrasts/asm_over_alm_point/cp_pct|+.1f -->-2.5<!-- END value:multigeom/iea15/contrasts/asm_over_alm_point/cp_pct|+.1f --> % (15 MW) and <!-- BEGIN value:multigeom/iea22/contrasts/asm_over_alm_point/cp_pct|+.1f -->-1.8<!-- END value:multigeom/iea22/contrasts/asm_over_alm_point/cp_pct|+.1f --> % (22 MW) in $C_P$, against <!-- BEGIN value:multigeom/iea34/contrasts/asm_over_alm_ring/cp_pct|+.1f -->+7.3<!-- END value:multigeom/iea34/contrasts/asm_over_alm_ring/cp_pct|+.1f -->, <!-- BEGIN value:multigeom/iea15/contrasts/asm_over_alm_ring/cp_pct|+.1f -->+7.6<!-- END value:multigeom/iea15/contrasts/asm_over_alm_ring/cp_pct|+.1f --> and <!-- BEGIN value:multigeom/iea22/contrasts/asm_over_alm_ring/cp_pct|+.1f -->+5.5<!-- END value:multigeom/iea22/contrasts/asm_over_alm_ring/cp_pct|+.1f --> % with the ALM on the ring. On the evidence of these three rotors most of the offset is the difference between the two sampling definitions and not a chord-resolution effect; the 3.4 MW difference exceeds the 3 % bound (§3.7, item 4).

## 3.7 Three rotors: IEA 3.4, 15 and 22 MW

**Question.** Do the purely numerical CFD results reproduce on other rotor geometries, against numerical references, when the model is the one validated against the Phase VI measurements in attached flow? Twelve 20-revolution cases answer it (Table 3.2): three rotors, two blade models (ALM, ASM) and two velocity-sampling settings. All <!-- BEGIN value:multigeom/n_complete|d -->12<!-- END value:multigeom/n_complete|d --> of <!-- BEGIN value:multigeom/n_cases|d -->12<!-- END value:multigeom/n_cases|d --> have finished.

**Set-up.** The model is that of the Phase VI production definition (§1.2, Table 1.2) in all twelve cases, except that the ring cases sample the velocity on the ring: D&S tip correction, Glauert root factor, near-tip correction $F_{Cl}$, ε = 2 $m_f$ h with the ALM floor c/4, polars with the drag Reynolds rescaling, no dynamic stall, no rotational augmentation. Only the blade model (ALM, or ASM with five chordwise strips) and the velocity sampling vary: *ring* is the 16-point ring of radius 3.3 ε of the IEA configuration (Table 3.3), *point* is sampling at the element, as in Phase VI (the production definition); the ASM samples on chord strips whatever the setting. The rotors are the IEA 3.4-130-RWT (onshore; [Bortolotti2019]), the IEA 15-240-RWT and the IEA 22-280-RWT, each at the rated point of its reference files, tilt-free, with the tower and the platform time step. The rotor parameters and the differences from the Phase VI run (time step, tower, mesh, polars, averaging window) are in App. C.9, Table C.23.

**References.** Each rotor is compared with its own numerical references at its own operating point: OpenFAST AeroDyn BEM and OLAF for the 3.4 and 22 MW rotors (the published CCBlade table is added for 3.4 MW), and OLAF, CCBlade and WISDEM for the 15 MW rotor (§3.2.4; its OpenFAST BEM run is at another operating point and is listed, not used). The OLAF interval has the same provenance set on every rotor (reported, from loads, force-integrated; Table 3.12 caption); the BEM class has no force-integrated value. Every value is in Table C.24; the 15 MW references carry a 6° shaft tilt that the CFD cases do not, the 3.4 and 22 MW ones are tilt-free.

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

**Fig. 3.6. $C_P$ and $C_T$ of the nine distinct runs against the reference intervals.** What to see: the ALM with ring sampling (solid blue) is the closest to the OLAF interval (grey) on every rotor in power, and the point-sampling ALM (hatched) the farthest; the ASM (red) is one bar, because its ring and point cases are the same run; thrust sits in or at the OLAF interval. Error bars: the span of the three <!-- BEGIN value:multigeom/window_summary/windows_revs|d -->2<!-- END value:multigeom/window_summary/windows_revs|d -->-revolution window means and the Aitken asymptote (Table 3.14).

![C_P and C_T of the multi-geometry cases against the reference intervals](figures/iea/fig14_multigeom_rotor.png)

**Fig. 3.7. $C_P$ per revolution of the multi-geometry cases.** What to see: all cases decay and are within 0.1 %/rev of their level at revolution 20 (Table C.25); the offsets between cases and from the reference intervals are far larger than the remaining drift. Axes truncated.

![C_P per revolution of the multi-geometry cases](figures/iea/fig13_multigeom_rev_history.png)

**Reading.** One sentence per finding; the values are in the tables named.

1. **Thrust reproduces on all three rotors** (Table 3.12). The ALM with ring sampling is inside the OLAF interval on the 15 and 22 MW rotors and <!-- BEGIN value:multigeom/iea34/cases/alm_ring/ct_vs_olaf_top_pct|+.1f -->+0.4<!-- END value:multigeom/iea34/cases/alm_ring/ct_vs_olaf_top_pct|+.1f --> to <!-- BEGIN value:multigeom/iea34/cases/alm_ring/ct_vs_olaf_bottom_pct|+.1f -->+2.0<!-- END value:multigeom/iea34/cases/alm_ring/ct_vs_olaf_bottom_pct|+.1f --> % above it on the 3.4 MW rotor; the ASM and the point-sampling ALM have 1–4 % more thrust (Table 3.13) and stay inside the interval or within a few percent above its top.
2. **Power does not reproduce within 10 %, and the excess has the same size on the three rotors** (Table 3.12). The ALM with ring sampling is <!-- BEGIN value:multigeom/headline/alm_ring/cp_top_min_pct|+.1f -->+5.9<!-- END value:multigeom/headline/alm_ring/cp_top_min_pct|+.1f --> to <!-- BEGIN value:multigeom/headline/alm_ring/cp_top_max_pct|+.1f -->+7.5<!-- END value:multigeom/headline/alm_ring/cp_top_max_pct|+.1f --> % over the top of the OLAF interval; the excess is not particular to the IEA 15 MW rotor or to its reference files, because it appears on an onshore and two offshore rotors with references from OpenFAST BEM, OLAF, CCBlade and WISDEM.
3. **Point sampling, the Phase VI setting, makes the power excess larger** (Tables 3.12, 3.13). The production-definition ALM has <!-- BEGIN value:multigeom/headline/alm_point_over_ring/cp_min_pct|+.1f -->+7.4<!-- END value:multigeom/headline/alm_point_over_ring/cp_min_pct|+.1f --> to <!-- BEGIN value:multigeom/headline/alm_point_over_ring/cp_max_pct|+.1f -->+11.7<!-- END value:multigeom/headline/alm_point_over_ring/cp_max_pct|+.1f --> % more $C_P$ than the ring ALM and is <!-- BEGIN value:multigeom/headline/alm_point/cp_top_min_pct|+.1f -->+15.0<!-- END value:multigeom/headline/alm_point/cp_top_min_pct|+.1f --> to <!-- BEGIN value:multigeom/headline/alm_point/cp_top_max_pct|+.1f -->+20.2<!-- END value:multigeom/headline/alm_point/cp_top_max_pct|+.1f --> % over the top of the OLAF interval (<!-- BEGIN value:multigeom/headline/alm_point/cp_bottom_min_pct|+.1f -->+17.9<!-- END value:multigeom/headline/alm_point/cp_bottom_min_pct|+.1f --> to <!-- BEGIN value:multigeom/headline/alm_point/cp_bottom_max_pct|+.1f -->+22.6<!-- END value:multigeom/headline/alm_point/cp_bottom_max_pct|+.1f --> % over its bottom): the sampling in which the Phase VI power was validated against measurements is the one farthest from the numerical references on the IEA rotors. The two comparisons do not transfer one to the other (a stall-regulated rotor against measurements, pitch-regulated rotors against codes that share the polars, with reference intervals 2 to 6 % wide: Table C.27), the direction agrees with hypothesis 3 of §3.8, and where on the blade the difference arises is not measured because these cases write rotor-level output only.
4. **The ASM ignores the sampling setting; its offset to the ALM is mostly the sampling** (Table 3.13). The ring and point ASM cases have byte-identical output (App. C.9), so the twelve cases are nine distinct runs. The ASM is <!-- BEGIN value:multigeom/headline/asm_over_alm_ring/cp_min_pct|+.1f -->+5.5<!-- END value:multigeom/headline/asm_over_alm_ring/cp_min_pct|+.1f --> to <!-- BEGIN value:multigeom/headline/asm_over_alm_ring/cp_max_pct|+.1f -->+7.6<!-- END value:multigeom/headline/asm_over_alm_ring/cp_max_pct|+.1f --> % above the ring ALM and <!-- BEGIN value:multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f -->-4.0<!-- END value:multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f --> to <!-- BEGIN value:multigeom/headline/asm_over_alm_point/cp_max_pct|+.1f -->-1.8<!-- END value:multigeom/headline/asm_over_alm_point/cp_max_pct|+.1f --> % relative to the point ALM: the offset changes sign, the 3 % criterion is not met under ring sampling on any rotor, and under point sampling it is exceeded on the 3.4 MW rotor only; what remains is what a finer-mesh ASM run (hypothesis 5 of §3.8) would have to test.
5. **The near-tip correction moves the rotor power by about 0.2 %** on the IEA 15 MW ring pair (<!-- BEGIN value:multigeom/iea15/cases/alm_ring/cp_vs_t19_pct|+.2f -->-0.20<!-- END value:multigeom/iea15/cases/alm_ring/cp_vs_t19_pct|+.2f --> % ALM, <!-- BEGIN value:multigeom/iea15/cases/asm_ring/cp_vs_t19_pct|+.2f -->-0.21<!-- END value:multigeom/iea15/cases/asm_ring/cp_vs_t19_pct|+.2f --> % ASM; App. C.9); its effect on the tip band is not measured because the cases wrote no element output.
6. **Iterative convergence and the averaging window do not explain any of these differences.** The drift at revolution 20 is below 0.1 %/rev in every run (Table C.25) and the window moves the mean by at most <!-- BEGIN value:multigeom/window_summary/cp_range_pct_max|.2f -->0.46<!-- END value:multigeom/window_summary/cp_range_pct_max|.2f --> % (Table 3.14), against offsets of 5 % and more; mesh and time-step dependence of these cases was not studied (§3.3).

**What this shows.** The CFD results reproduce across the three geometries in pattern and size: thrust within a few percent of the OLAF interval and power above it, the ordering ring < point in power, and an ASM offset of the same sign. They do not agree with the numerical references in power within the ±10 % used for Phase VI with the Phase VI sampling. The numerical references share the polars with the CFD, so the comparison verifies the implementation chain on other geometries, not the physics; the production definition validated on Phase VI should not be quoted as validated for power on the IEA rotors.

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

**Uncertainty of the averaging window.**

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

*Reading.* On the nine runs the three window means of $C_P$ differ by at most <!-- BEGIN value:multigeom/window_summary/cp_range_pct_max|.2f -->0.46<!-- END value:multigeom/window_summary/cp_range_pct_max|.2f --> %, and the interval spanned by the means and the Aitken asymptote lies between <!-- BEGIN value:multigeom/window_summary/cp_interval_pct_min|+.2f -->-0.43<!-- END value:multigeom/window_summary/cp_interval_pct_min|+.2f --> and <!-- BEGIN value:multigeom/window_summary/cp_interval_pct_max|+.2f -->+0.46<!-- END value:multigeom/window_summary/cp_interval_pct_max|+.2f --> % of the mean of the last two revolutions (window 3). The smallest excess over the top of the OLAF interval in Table 3.12 is <!-- BEGIN value:multigeom/iea15/cases/alm_ring/cp_vs_olaf_top_pct|+.1f -->+5.9<!-- END value:multigeom/iea15/cases/alm_ring/cp_vs_olaf_top_pct|+.1f --> % ($C_P$, 15 MW, ALM, ring sampling).

**Excess against the spread of the references.**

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

*Reading.* The $C_P$ excess of the ALM with ring sampling is smaller than the spread of the references on the 3.4 and 15 MW rotors (ratios <!-- BEGIN value:multigeom/iea34/cases/alm_ring/excess/cp_excess_over_spread|.2f -->0.84<!-- END value:multigeom/iea34/cases/alm_ring/excess/cp_excess_over_spread|.2f --> and <!-- BEGIN value:multigeom/iea15/cases/alm_ring/excess/cp_excess_over_spread|.2f -->0.45<!-- END value:multigeom/iea15/cases/alm_ring/excess/cp_excess_over_spread|.2f -->) and larger on the 22 MW rotor (<!-- BEGIN value:multigeom/iea22/cases/alm_ring/excess/cp_excess_over_spread|.2f -->2.78<!-- END value:multigeom/iea22/cases/alm_ring/excess/cp_excess_over_spread|.2f -->); with point sampling it is larger than the spread on all three (the spreads are in Table C.27). The ratio $C_P/C_T$ ($= P/(T V)$, free of the normalisation by $R$ and $\rho$) of the ALM with ring sampling is <!-- BEGIN value:multigeom/iea34/cases/alm_ring/excess/cp_over_ct_over_top_pct|+.1f -->+7.1<!-- END value:multigeom/iea34/cases/alm_ring/excess/cp_over_ct_over_top_pct|+.1f -->, <!-- BEGIN value:multigeom/iea15/cases/alm_ring/excess/cp_over_ct_over_top_pct|+.1f -->+6.8<!-- END value:multigeom/iea15/cases/alm_ring/excess/cp_over_ct_over_top_pct|+.1f --> and <!-- BEGIN value:multigeom/iea22/cases/alm_ring/excess/cp_over_ct_over_top_pct|+.1f -->+6.9<!-- END value:multigeom/iea22/cases/alm_ring/excess/cp_over_ct_over_top_pct|+.1f --> % over the top of the references on the three rotors (the closure of the references is in Table C.28).

**Scaling over the three rotors.**

<!-- BEGIN table:multigeom_scaling|Table 3.16 -->
**Table 3.16. Scaling of the excess over the three rotors (descriptive, n = 3: three rotors do not support a fitted trend): tip-speed ratio, geometric solidity N integral(c dr)/(pi R^2), chord in cells (h = dt Omega R/0.95 of the ALM ring case) and epsilon/c at r/R 0.75 and 0.9 with epsilon = max(2 m_f h, c/4), next to the C_P of the ALM with ring sampling, the ALM with point sampling and the ASM over the top of the OLAF interval (rotor-level results of §3.7)**

| turbine | TSR | solidity | h [m] | chord at r/R 0.75 [cells] | chord at r/R 0.9 [cells] | epsilon/c at r/R 0.75 | epsilon/c at r/R 0.9 | ALM ring: C_P over OLAF top [%] | ALM point: C_P over OLAF top [%] | ASM: C_P over OLAF top [%] |
|---|---|---|---|---|---|---|---|---|---|---|
| IEA 3.4 MW | 8.01 | 0.0405 | 1.009 | 1.98 | 1.65 | 1.01 | 1.21 | +7.5 | +20.2 | +15.4 |
| IEA 15 MW | 8.91 | 0.0312 | 1.870 | 1.62 | 1.22 | 1.23 | 1.64 | +5.9 | +16.9 | +14.0 |
| IEA 22 MW | 9.15 | 0.0305 | 2.253 | 1.29 | 0.92 | 1.55 | 2.16 | +7.0 | +15.0 | +12.9 |

*Provenance: App. C.1.*
<!-- END table:multigeom_scaling|Table 3.16 -->

*Reading.* From the 3.4 to the 22 MW rotor the tip-speed ratio and $\epsilon/c$ rise and the solidity and the chord in cells fall, while the $C_P$ excess of the ALM with ring sampling is <!-- BEGIN value:multigeom/iea34/cases/alm_ring/cp_vs_olaf_top_pct|+.1f -->+7.5<!-- END value:multigeom/iea34/cases/alm_ring/cp_vs_olaf_top_pct|+.1f -->, <!-- BEGIN value:multigeom/iea15/cases/alm_ring/cp_vs_olaf_top_pct|+.1f -->+5.9<!-- END value:multigeom/iea15/cases/alm_ring/cp_vs_olaf_top_pct|+.1f --> and <!-- BEGIN value:multigeom/iea22/cases/alm_ring/cp_vs_olaf_top_pct|+.1f -->+7.0<!-- END value:multigeom/iea22/cases/alm_ring/cp_vs_olaf_top_pct|+.1f --> % over the OLAF top. Three rotors ($n = 3$) cannot separate these parameters from one another or from the excess, so the table is descriptive.

**Earlier IEA-22 run in the IEA configuration (illustrative only).** One run, one mesh, no time-step study: the ALM with the D&S tip and Glauert root in the IEA configuration (ring sampling, no near-tip correction), <!-- BEGIN value:iea22/alm/drift_rev|d -->23<!-- END value:iea22/alm/drift_rev|d --> complete revolutions, against OpenFAST BEM and OLAF with the same tilt-free, tower-on set-up (Table C.21, Fig. C.7, App. C.8). Its $C_P$ is <!-- BEGIN value:iea22/alm_vs/olaf/cp_pct|+.1f -->+8.9<!-- END value:iea22/alm_vs/olaf/cp_pct|+.1f --> % over OLAF and <!-- BEGIN value:iea22/alm_vs/bem/cp_pct|+.1f -->+9.8<!-- END value:iea22/alm_vs/bem/cp_pct|+.1f --> % over BEM and its $C_T$ <!-- BEGIN value:iea22/alm_vs/olaf/ct_pct|+.1f -->+0.7<!-- END value:iea22/alm_vs/olaf/ct_pct|+.1f --> % and <!-- BEGIN value:iea22/alm_vs/bem/ct_pct|+.1f -->+2.5<!-- END value:iea22/alm_vs/bem/ct_pct|+.1f --> %: the same signature as IEA-15 (thrust and normal load close, power high). It has $C_P$ <!-- BEGIN value:iea22/alm/cp|.4f -->0.4968<!-- END value:iea22/alm/cp|.4f --> against <!-- BEGIN value:multigeom/iea22/cases/alm_ring/cp|.4f -->0.4966<!-- END value:multigeom/iea22/cases/alm_ring/cp|.4f --> for the ring ALM here, but it was rendered before the rotor-sense fix of the generator (App. C.9), so it is not an isolated comparison.

## 3.8 Where the differences may arise

Ranked by the strength of the evidence in this section; items 3 and 5 are hypotheses.

1. **The reference itself is uncertain at the 5 % level in $C_P$.** The OLAF values differ by their provenance (§3.2.4; the three-rotor closure is Table C.28), the interval of OLAF alone is <!-- BEGIN value:multigeom/iea15/spread/cp/olaf_width_pct|.1f -->4.9<!-- END value:multigeom/iea15/spread/cp/olaf_width_pct|.1f --> % wide on the 15 MW rotor, and the spread across codes at the CFD operating point is <!-- BEGIN value:reference_interval/cp/spread/lo|.4f -->0.4618<!-- END value:reference_interval/cp/spread/lo|.4f -->–<!-- BEGIN value:reference_interval/cp/spread/hi|.4f -->0.5312<!-- END value:reference_interval/cp/spread/hi|.4f -->. Against so wide a band, a $C_P$ inside it would be a weak confirmation and a $C_P$ above its top is not by itself a defect. The cause of the OpenFAST normalisation mismatch is not resolved.
2. **Configuration differences between the references and the CFD.** The 6° tilt of the references accounts for about 1.6 % in $C_P$ at first order (cos³), reducing the gap of the D&S ALM to the reported OLAF value from <!-- BEGIN value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f -->+6.1<!-- END value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f --> % to <!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f -->+4.4<!-- END value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f --> %. The tower model, `UA_Mod` 3 and the tower shadow are not quantified. In the earlier IEA-22 run (§3.7), where tilt is off in both, the excess is <!-- BEGIN value:iea22/alm_vs/olaf/cp_pct|+.1f -->+8.9<!-- END value:iea22/alm_vs/olaf/cp_pct|+.1f --> %, larger than the tilt-adjusted gap of IEA-15: the two rotors do not give the same excess and the reason is not identified.
3. **Hypothesis: the excess is tangential and outboard, and arises from velocity sampling or induction at the smeared line.** Angle of attack and $c_n$ agree with OLAF to a few tenths of a degree and a few percent, yet $c_t$ is <!-- BEGIN value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f -->1.144<!-- END value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f --> times OLAF in 0.7–0.9 and <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f -->1.273<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f --> times in 0.9–1.0. A small excess in the force inclination (inflow angle) at equal angle of attack and $c_n$ shifts load into the tangential direction. The polars are the same files in all codes, so a velocity-sampling or induction effect is the natural suspect; the rotor-level ablation of §3.7 supports the direction (point sampling gives more $C_P$ than ring sampling on all three rotors) but no spanwise data exist for those runs, so the mechanism is untested. The large ε/c at the tip remains a candidate.
4. **The tip treatment accounts for the outermost band.** The Glauert tip loss lowers $c_n$ in 0.9–1.0 to <!-- BEGIN value:spanwise_bands/m3/0.9-1/olaf/cn_ratio|.2f -->0.75<!-- END value:spanwise_bands/m3/0.9-1/olaf/cn_ratio|.2f --> of OLAF (an over-correction); D&S restores it to <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/cn_ratio|.2f -->1.06<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/cn_ratio|.2f --> and puts the tip $c_t$ at <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.2f -->1.27<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.2f --> of OLAF. The near-tip correction $F_{Cl}$ [Trigaux2024], designed to lower exactly this tip over-load, changes the rotor $C_P$ of the IEA-15 ring pair by only <!-- BEGIN value:multigeom/iea15/cases/alm_ring/cp_vs_t19_pct|+.2f -->-0.20<!-- END value:multigeom/iea15/cases/alm_ring/cp_vs_t19_pct|+.2f --> % (ALM) and <!-- BEGIN value:multigeom/iea15/cases/asm_ring/cp_vs_t19_pct|+.2f -->-0.21<!-- END value:multigeom/iea15/cases/asm_ring/cp_vs_t19_pct|+.2f --> % (ASM) (§3.7); no element output exists for those runs, so its effect on the tip band is not measured. OLAF has no near-tip correction, so a pure implementation check would keep it off.
5. **Hypothesis: the ASM excess is a finite-chord resolution effect of the surface kernel.** With the chord only <!-- BEGIN value:configuration/iea/chord_over_h_max|.1f -->3.1<!-- END value:configuration/iea/chord_over_h_max|.1f --> cells at most and <!-- BEGIN value:configuration/iea/chord_over_h_at/r088|.1f -->1.3<!-- END value:configuration/iea/chord_over_h_at/r088|.1f --> cells at r/R 0.88, the five chordwise strips are sub-cell; on Phase VI the pair agrees within 0.46 percentage points (§2.4.3). A finer-mesh ASM run was not made, so this reading is untested; the paired runs of §3.7 item 4 reduce what it has to explain to the <!-- BEGIN value:multigeom/iea15/contrasts/asm_over_alm_point/cp_pct|+.1f -->-2.5<!-- END value:multigeom/iea15/contrasts/asm_over_alm_point/cp_pct|+.1f --> % and <!-- BEGIN value:multigeom/iea22/contrasts/asm_over_alm_point/cp_pct|+.1f -->-1.8<!-- END value:multigeom/iea22/contrasts/asm_over_alm_point/cp_pct|+.1f --> % that remain between the ASM and the point-sampling ALM.
6. **Shared inputs.** OpenFAST BEM, OLAF, CCBlade and the CFD all use the same polars. Agreement therefore verifies the implementation chain (geometry, force projection, induction), not the polar physics; the zero-lift root polar and the nominal Reynolds number of the tables are open and shared.
7. **Small effects measured.** Rotational augmentation <!-- BEGIN value:pairs/ra_over_m3/cp_pct|+.2f -->+0.74<!-- END value:pairs/ra_over_m3/cp_pct|+.2f --> % in $C_P$; nacelle <!-- BEGIN value:pairs/nac_on_over_nac_off/cp_pct|+.2f -->+0.27<!-- END value:pairs/nac_on_over_nac_off/cp_pct|+.2f --> %; time step <!-- BEGIN value:timestep/asymptote_pct|+.2f -->-0.19<!-- END value:timestep/asymptote_pct|+.2f --> % in the asymptote. All are an order of magnitude below the 6 % level difference.

## 3.9 Validity statement

Scope: the rated, steady, uniform, aligned, attached-flow operating point of each rotor (IEA 15 MW: V = 10.659 m/s, 7.518 rpm, pitch 0), 20 revolutions. Table 3.17 lists, by set of runs (Table 3.2), what the evidence supports, what it contradicts and what was not tested; the numbers are in the sections named.

**Table 3.17. Validity of the comparison with numerical references, by set of runs**

| set of runs | supported | not supported | not tested |
|---|---|---|---|
| IEA configuration, IEA 15 MW (§3.4–§3.6) | Thrust inside the range spanned by the references. Angle of attack and normal load agree with the converged OLAF and with CCBlade over r/R 0.3–0.9 (means, station RMS and maxima: Table C.16). A time step that does not carry the result at the screening level. A small drift at revolution 20. | Power inside the reference range. The 3 % ASM-over-ALM criterion. Tip-band tangential load equal to OLAF. | Off-rated speeds, shear, turbulence, yaw and tilt, stalled operation, tower-induced torque ripple against a reference, any mesh finer than M3, the time step on the D&S arm or on another mesh (§3.3.2). |
| ring sampling with the near-tip correction, 3.4, 15 and 22 MW (§3.7) | Thrust inside, or within a few percent of, the OLAF interval. The same sign and similar size of the power excess, of the ordering of the sampling settings and of the ASM offset on the three rotors. | Power inside the reference intervals. The 3 % ASM-over-ALM criterion on any rotor. | Mesh and time step of these cases; element-level loads (no element output); a finer-mesh ASM run; any operating point other than rated. |
| production definition (point sampling), 3.4, 15 and 22 MW (§3.7) | Thrust inside, or within a few percent of, the OLAF interval. | Power within ±10 % of the numerical references (the Phase VI criterion). The 3 % ASM-over-ALM criterion on the 3.4 MW rotor. | As the previous row; which of ring or point sampling the IEA rotors should use (§3.10 item 5). |
| IEA 22 MW, IEA configuration (earlier run) | The IEA-15 signature (thrust and normal load close, power high), as an illustration only. | — | Mesh and time step, the ASM, tip variants, the OLAF $c_t$ frame. |

**Reading.** Assessed against OLAF, CCBlade and WISDEM, the turbinesFoam ALM agrees on thrust and on the normal blade load at the rated point and over-predicts power on all three rotors, with a localised outboard tangential over-prediction on the IEA 15 MW rotor and an unresolved reference uncertainty (§3.8 item 1). On the numerical references alone it is not a power solver to better than that; the production definition has been reproduced across geometries, not validated for power on the IEA rotors.

## 3.10 Open items and publication gaps

1. Write element output in the three-rotor cases (they wrote rotor-level output only) so that the tip band, the outboard tangential load and the effect of the near-tip correction can be compared with OLAF on all three rotors; the rotor-level near-tip effect on IEA-15 is measured (§3.7 item 5).
2. Resolve the OpenFAST normalisation (`RtFldCp`/`RtFldCt` against shaft loads) and re-run OLAF without tilt and tower, with a discretisation sensitivity, to give a like-for-like reference; this would turn §3.8 item 2 from an estimate into a measurement. Run an OpenFAST BEM case at the rated point in place of the 10.59 m/s run.
3. A finer mesh with its own half-time-step check, the time-step pair on the D&S arm, and an IEA-22 mesh and time-step study; mesh families that differ in one parameter only.
4. Test hypothesis 3 of §3.8 at element level (ring against point sampling is measured at rotor level, §3.7; a smaller ε is not) and the ASM resolution limit (hypothesis 5, a finer-mesh ASM run for the offset left between the ASM and the point-sampling ALM, <!-- BEGIN value:multigeom/iea22/contrasts/asm_over_alm_point/cp_pct|+.1f -->-1.8<!-- END value:multigeom/iea22/contrasts/asm_over_alm_point/cp_pct|+.1f --> to <!-- BEGIN value:multigeom/iea34/contrasts/asm_over_alm_point/cp_pct|+.1f -->-4.0<!-- END value:multigeom/iea34/contrasts/asm_over_alm_point/cp_pct|+.1f --> %).
5. Reconcile the sampling definition of the IEA runs (ring) with the production definition (point): both were run on three rotors (§3.7) and differ by <!-- BEGIN value:multigeom/iea22/contrasts/alm_point_over_ring/cp_pct|+.0f -->+7<!-- END value:multigeom/iea22/contrasts/alm_point_over_ring/cp_pct|+.0f --> to <!-- BEGIN value:multigeom/iea34/contrasts/alm_point_over_ring/cp_pct|+.0f -->+12<!-- END value:multigeom/iea34/contrasts/alm_point_over_ring/cp_pct|+.0f --> % in power; which one the IEA rotors should use, and why the ring agrees better with the numerical references, is open.
6. Publication angle: independent ALM and ASM on three IEA rotors with a documented normalisation of the OpenFAST references, an explicit ASM resolution limit (chord in cells) and the outboard tangential excess; none of these is in the literature cited here.

Reference keys in brackets are defined in [references.md](references.md).

## 3.11 Summary

- **Scope.** Code-to-code comparison on the IEA 3.4, 15 and 22 MW rotors at rated, attached flow; no measurements exist, so this is consistency with other codes, not physical validation. The detailed analysis is the IEA 15 MW rotor in the IEA configuration (§3.4–§3.6) and nine distinct runs on three rotors (§3.7).
- **Thrust and normal load reproduce**: the thrust coefficient is inside, or within a few percent of, the OLAF interval on all three rotors, and on the IEA 15 MW rotor $c_n$ and the angle of attack agree with OLAF over r/R 0.3–0.9 (Tables 3.8, 3.10, 3.12).
- **Power is above the references**: the ALM is <!-- BEGIN value:multigeom/headline/alm_ring/cp_top_min_pct|+.1f -->+5.9<!-- END value:multigeom/headline/alm_ring/cp_top_min_pct|+.1f --> to <!-- BEGIN value:multigeom/headline/alm_ring/cp_top_max_pct|+.1f -->+7.5<!-- END value:multigeom/headline/alm_ring/cp_top_max_pct|+.1f --> % over the top of the OLAF interval with ring sampling and <!-- BEGIN value:multigeom/headline/alm_point/cp_top_min_pct|+.1f -->+15.0<!-- END value:multigeom/headline/alm_point/cp_top_min_pct|+.1f --> to <!-- BEGIN value:multigeom/headline/alm_point/cp_top_max_pct|+.1f -->+20.2<!-- END value:multigeom/headline/alm_point/cp_top_max_pct|+.1f --> % with the production definition (point sampling) (Table 3.12).
- **The ASM against the ALM**: <!-- BEGIN value:multigeom/headline/asm_over_alm_ring/cp_min_pct|+.1f -->+5.5<!-- END value:multigeom/headline/asm_over_alm_ring/cp_min_pct|+.1f --> to <!-- BEGIN value:multigeom/headline/asm_over_alm_ring/cp_max_pct|+.1f -->+7.6<!-- END value:multigeom/headline/asm_over_alm_ring/cp_max_pct|+.1f --> % above the ring ALM and <!-- BEGIN value:multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f -->-4.0<!-- END value:multigeom/headline/asm_over_alm_point/cp_min_pct|+.1f --> to <!-- BEGIN value:multigeom/headline/asm_over_alm_point/cp_max_pct|+.1f -->-1.8<!-- END value:multigeom/headline/asm_over_alm_point/cp_max_pct|+.1f --> % relative to the point ALM, against a 3 % criterion (Table 3.13).
- **The near-tip correction** changes the IEA-15 $C_P$ by about 0.2 % (§3.7).
- **Limits.** The numerical verification is a screening (revolution-4 mesh series, one time-step pair, drift <!-- BEGIN value:long_runs/t19_alm/drift_pct_per_rev|+.3f -->-0.071<!-- END value:long_runs/t19_alm/drift_pct_per_rev|+.3f --> %/rev at revolution 20); the OLAF reference carries about 5 % uncertainty in $C_P$ (§3.2.4). The range of validity of the whole report is Table 4.1.
