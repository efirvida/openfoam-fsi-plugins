# 3. IEA 15 MW and 22 MW: code-to-code comparison with OpenFAST, OLAF and CCBlade

**Question and answer.** Do the turbinesFoam actuator line (ALM) and actuator surface (ASM), run in the *IEA configuration* of Table 3.2, reproduce the rotor loads that numerical codes give for the IEA 15 MW and IEA 22 MW reference rotors at rated, steady, attached flow? On the IEA 15 MW rotor, for thrust and normal blade loads yes: the ALM thrust coefficient $C_T$ = <!-- BEGIN value:long_runs/t19_alm/ct|.4f -->0.8234<!-- END value:long_runs/t19_alm/ct|.4f --> lies inside the interval spanned by the OLAF values (<!-- BEGIN value:reference_interval/ct/olaf/lo|.4f -->0.8135<!-- END value:reference_interval/ct/olaf/lo|.4f --> to <!-- BEGIN value:reference_interval/ct/olaf/hi|.4f -->0.9008<!-- END value:reference_interval/ct/olaf/hi|.4f -->), and the normal-load coefficient $c_n$ agrees with OLAF to <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f -->+1.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f --> % on average over r/R 0.3–0.9. For power no: $C_P$ = <!-- BEGIN value:long_runs/t19_alm/cp|.4f -->0.5637<!-- END value:long_runs/t19_alm/cp|.4f --> is above the whole OLAF interval (<!-- BEGIN value:reference_interval/cp/olaf/lo|.4f -->0.5063<!-- END value:reference_interval/cp/olaf/lo|.4f --> to <!-- BEGIN value:reference_interval/cp/olaf/hi|.4f -->0.5312<!-- END value:reference_interval/cp/olaf/hi|.4f -->), by <!-- BEGIN value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f -->+6.1<!-- END value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f --> % over its top and <!-- BEGIN value:rotor_interval/t19_alm/cp_vs_olaf_bottom_pct|+.1f -->+11.3<!-- END value:rotor_interval/t19_alm/cp_vs_olaf_bottom_pct|+.1f --> % over its bottom, and the ASM adds <!-- BEGIN value:pairs/t19_asm_over_t19_alm/cp_pct|+.1f -->+7.6<!-- END value:pairs/t19_asm_over_t19_alm/cp_pct|+.1f --> % on top of the ALM. These rotors have no measurements: the section establishes consistency with other codes, not physical validity (that rests on Phase VI, §2). The near-tip correction $F_{Cl}$ of the production definition has not been run on the IEA rotors yet; those results are pending (§3.9).

## 3.1 Purpose, scope and findings

**What a code-to-code comparison can show.** The published performance of the IEA 15-240-RWT and IEA 22-280-RWT is the output of design codes [Gaertner2020; Zahle2024]. Here turbinesFoam (ALM and ASM, the CFD side of the project) is compared with OpenFAST/AeroDyn run as blade-element-momentum theory (BEM) and with the OLAF free-vortex wake (FVW), with the CCBlade BEM, and with the published WISDEM table. Agreement shows that the implementation chain (geometry mapping, polars, force projection, tip and root treatment, numerics) reproduces what other codes do from the same inputs. It cannot show physical truth, because BEM, OLAF and the ALM all use the same two-dimensional polar tables, and it cannot separate a modelling difference from a difference in set-up between the codes (§3.2.4). Only the ALM and ASM element types are reported; the blade-mesh variant of the ASM is not part of this report.

**Findings** (numbers from Tables 3.7–3.10; all are for the IEA configuration, 20 revolutions):

1. **Thrust agrees.** The ALM with the Dag–Sørensen (D&S) tip correction has $C_T$ = <!-- BEGIN value:long_runs/t19_alm/ct|.4f -->0.8234<!-- END value:long_runs/t19_alm/ct|.4f --> ($T$ = <!-- BEGIN value:long_runs/t19_alm/T_MN|.3f -->2.621<!-- END value:long_runs/t19_alm/T_MN|.3f --> MN), inside the OLAF interval: <!-- BEGIN value:rotor_agreement/t19_alm/olaf/ct_pct|+.1f -->-0.7<!-- END value:rotor_agreement/t19_alm/olaf/ct_pct|+.1f --> % against the reported OLAF value, <!-- BEGIN value:rotor_agreement/t19_alm/ccblade/ct_pct|+.1f -->+3.8<!-- END value:rotor_agreement/t19_alm/ccblade/ct_pct|+.1f --> % against CCBlade, <!-- BEGIN value:rotor_agreement/t19_alm/wisdem/ct_pct|+.1f -->+6.7<!-- END value:rotor_agreement/t19_alm/wisdem/ct_pct|+.1f --> % against WISDEM (Table 3.7).
2. **Power is above the reference range.** $C_P$ = <!-- BEGIN value:long_runs/t19_alm/cp|.4f -->0.5637<!-- END value:long_runs/t19_alm/cp|.4f --> ($P$ = <!-- BEGIN value:long_runs/t19_alm/P_MW|.2f -->19.13<!-- END value:long_runs/t19_alm/P_MW|.2f --> MW) is <!-- BEGIN value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f -->+6.1<!-- END value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f --> % over the reported OLAF value, <!-- BEGIN value:rotor_agreement/t19_alm/ccblade/cp_pct|+.1f -->+14.8<!-- END value:rotor_agreement/t19_alm/ccblade/cp_pct|+.1f --> % over CCBlade and <!-- BEGIN value:rotor_agreement/t19_alm/wisdem/cp_pct|+.1f -->+22.1<!-- END value:rotor_agreement/t19_alm/wisdem/cp_pct|+.1f --> % over WISDEM; a first-order allowance for the 6° shaft tilt of the references reduces the gap to the reported OLAF value to <!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f -->+4.4<!-- END value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f --> % (Fig. 3.3).
3. **Angle of attack and normal load agree; the outer tangential load is high.** Against OLAF on r/R 0.3–0.9 the angle of attack differs by <!-- BEGIN value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f -->+0.15<!-- END value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f -->° and $c_n$ by <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f -->+1.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f --> %, while $c_t$ is <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/mean_pct|+.1f -->+7.5<!-- END value:spanwise_stats/t19_alm/olaf/c_t/mean_pct|+.1f --> % higher and grows with radius (Table 3.9). <!-- BEGIN value:torque_excess/t19_alm/outboard_share_pct|.0f -->91<!-- END value:torque_excess/t19_alm/outboard_share_pct|.0f --> % of the $C_P$ excess over the force-integrated OLAF profile lies at r/R ≥ 0.7 (Table 3.10).
4. **The tip treatment moves $C_P$ by several percent.** On the same library the D&S tip gives <!-- BEGIN value:pairs/ds_cont_over_ctrl/cp_pct|+.2f -->+3.77<!-- END value:pairs/ds_cont_over_ctrl/cp_pct|+.2f --> % more $C_P$ and <!-- BEGIN value:pairs/ds_cont_over_ctrl/ct_pct|+.2f -->+5.01<!-- END value:pairs/ds_cont_over_ctrl/ct_pct|+.2f --> % more $C_T$ than the Glauert tip (Table 3.8).
5. **The ASM exceeds the ALM by about 7 % in power.** <!-- BEGIN value:pairs/t19_asm_over_t19_alm/cp_pct|+.2f -->+7.61<!-- END value:pairs/t19_asm_over_t19_alm/cp_pct|+.2f --> % with the D&S tip and <!-- BEGIN value:pairs/asm_g_over_m3/cp_pct|+.2f -->+7.05<!-- END value:pairs/asm_g_over_m3/cp_pct|+.2f --> % with the Glauert tip, against the 3 % equivalence criterion set before the IEA ASM runs: the criterion is not met (§3.6). No ASM run on a finer mesh exists.
6. **The numerical verification is a screening.** The mesh series is at revolution 4, on four meshes that are not one family; the time-step pair is on one mesh; the $C_P$ level is still decaying by <!-- BEGIN value:long_runs/t19_alm/drift_pct_per_rev|+.3f -->-0.071<!-- END value:long_runs/t19_alm/drift_pct_per_rev|+.3f --> %/rev at revolution 20 (§3.3).
7. **The reference is not a point.** The OLAF $C_P$ is <!-- BEGIN value:references/olaf/cp|.4f -->0.5312<!-- END value:references/olaf/cp|.4f --> as reported, <!-- BEGIN value:references/olaf/cp_from_torque|.4f -->0.5165<!-- END value:references/olaf/cp_from_torque|.4f --> from its shaft torque and <!-- BEGIN value:references/olaf_int/cp|.4f -->0.5063<!-- END value:references/olaf_int/cp|.4f --> from its integrated blade forces; every comparison above depends on which is taken (§3.2.4).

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

### 3.2.3 IEA configuration and production definition

Table 3.2 sets the IEA configuration, read from the rendered case dictionaries of the runs, beside the production definition of Phase VI (§1.2, Table 1.2). The IEA runs are not runs of the production definition. Three differences matter for reading the results:

- **Velocity sampling.** The ALM samples the velocity on a ring of 16 points whose radius is <!-- BEGIN value:configuration/iea/sampling_radius_over_epsilon|.1f -->3.3<!-- END value:configuration/iea/sampling_radius_over_epsilon|.1f --> times the projection width ε, i.e. <!-- BEGIN value:configuration/iea/sampling_radius_m|.1f -->12.3<!-- END value:configuration/iea/sampling_radius_m|.1f --> m (§1.4.2); the production definition samples at the element. The ASM samples on chord strips in both configurations.
- **Near-tip correction.** The IEA runs have no near-tip $F_{Cl}$ correction; the production definition has (§1.5.3).
- **Projection width against chord.** With ε = 2 $m_f$ h = <!-- BEGIN value:configuration/iea/epsilon_m|.2f -->3.74<!-- END value:configuration/iea/epsilon_m|.2f --> m on the finest cell (h = <!-- BEGIN value:configuration/iea/h_m|.2f -->1.87<!-- END value:configuration/iea/h_m|.2f --> m), ε/c is <!-- BEGIN value:configuration/iea/epsilon_over_chord_at/max_chord|.2f -->0.65<!-- END value:configuration/iea/epsilon_over_chord_at/max_chord|.2f --> at the maximum chord, <!-- BEGIN value:configuration/iea/epsilon_over_chord_at/mid_span|.2f -->0.89<!-- END value:configuration/iea/epsilon_over_chord_at/mid_span|.2f --> at mid-span, <!-- BEGIN value:configuration/iea/epsilon_over_chord_at/r088|.2f -->1.57<!-- END value:configuration/iea/epsilon_over_chord_at/r088|.2f --> at r/R 0.88 and <!-- BEGIN value:configuration/iea/epsilon_over_chord_at/tip|.1f -->7.5<!-- END value:configuration/iea/epsilon_over_chord_at/tip|.1f --> at the tip chord; the chord is <!-- BEGIN value:configuration/iea/chord_over_h_max|.1f -->3.1<!-- END value:configuration/iea/chord_over_h_max|.1f --> cells at its maximum and <!-- BEGIN value:configuration/iea/chord_over_h_at/r088|.1f -->1.3<!-- END value:configuration/iea/chord_over_h_at/r088|.1f --> cells at r/R 0.88 (App. C.6).

Two tip treatments are compared: the **D&S arm** (D&S tip correction, Glauert root; current library, fresh 20-revolution runs) and the **Glauert arm** (Glauert tip factor and root; an earlier library version, App. C.1). The mesh series belongs to the Glauert arm. Run labels used in the tables and the directories they stand for are in App. C.1.

<!-- BEGIN table:iea_configuration|Table 3.2 -->
**Table 3.2. The IEA configuration against the production definition. IEA column: read from the rendered case dictionaries and the time step of the runs; Phase VI column: quoted from §1.2 and §2.3 of the report**

| item | IEA configuration (this section) | production definition (Phase VI) |
|---|---|---|
| velocity sampling | ALM: ring: 16 points on a circle of radius 3.3 epsilon around the element (12.3 m with epsilon = 3.74 m); ASM: chord strips (the ring is not used) | point at the element |
| tip and root treatment | D&S arms: D&S tip + Glauert root; Glauert arms: Glauert tip + Glauert root | Dag-Sorensen tip correction on, Glauert tip factor off; Glauert root (hub-loss) factor on |
| near-tip correction F_Cl | none (runs with it pending) | Trigaux virtual camber, 3-D kernel, sigma = c/4, on |
| projection width | epsilon = 2 m_f h with m_f = 1 and h = 1.87 m the finest cell: 3.74 m for ALM and ASM; the chord branch c/4 (at most 1.44 m) is smaller everywhere; epsilon/c = 0.65 at the maximum chord (r/R 0.23), 0.89 at mid-span (r/R 0.51), 1.57 at r/R 0.88, 7.5 at the tip chord | epsilon = 2 m_f h with m_f = 1 (ALM: not below c/4), epsilon/c of order 1 or more along the blade |
| time step | fixed dt = 0.0187 s from the platform rule dt = 0.95 x finest cell / tip speed: 427 steps per revolution, the tip moves 0.95 of a cell per step | fixed dt = 1 ms, 835 steps per revolution; the tip moves 0.0378 m per step against h = 0.3143 m |
| mesh | blockMesh background with snappyHexMesh refinement around the rotor; finest cell 1.87 m, 3,449,054 cells; domain 3 D upstream, 7 D downstream, +-3 D lateral (D = 2R) | one mesh (D/32, h = 0.3143 m), 6.67 M cells |
| solver and inflow | pimpleFoam, URANS, kOmegaSST; uniform steady inflow, no shear, no tilt, no yaw; tower as an actuator line (excluded from the rotor thrust), no nacelle | URANS, kOmegaSST; uniform inflow; rotor only (no tower, no nacelle) |
| averaging | mean of the last 2 revolutions (revs 19-20 of 20) | revolutions 12-20 |
| switched off | dynamic stall; rotational augmentation (on only in the run "ALM, Glauert tip + rotational augmentation, 20 rev"); added mass | dynamic stall, rotational augmentation, added mass |

*Provenance: App. C.1.*
<!-- END table:iea_configuration|Table 3.2 -->

### 3.2.4 The reference models and what they share with the CFD

- **OpenFAST AeroDyn BEM** (`Wake_Mod` 1): blade-element momentum with Prandtl tip and hub loss, tangential induction, dynamic BEM [OpenFAST-AD].
- **OpenFAST AeroDyn with OLAF** (`Wake_Mod` 3): the free-vortex wake of OLAF, a lifting line coupled to vortex lattice and wake panels, so no tip-loss factor is applied [Shaler2020; OpenFAST-OLAF]. One run of 15 revolutions at dt = 0.005 s with 524 near-wake panels and age-based wake regularisation; no sensitivity study to the regularisation or the discretisation was made, so the OLAF values carry an unquantified discretisation uncertainty in addition to the normalisation spread below.
- **CCBlade**: the BEM code used for the spanwise BEM profile (rated point, no shear, precone 4°) [Ning2014].
- **WISDEM**: the published rotor-performance table of [Gaertner2020].

The OpenFAST references are **not identical** to the CFD cases (Table 3.3). They carry a 6° shaft tilt, a potential-flow tower influence with tower shadow, and the Beddoes–Leishman unsteady-aerodynamics model (`UA_Mod` 3); the CFD cases have no tilt, quasi-steady polars and a tower modelled as an actuator line. The OpenFAST BEM run in the tables is at 10.59 m/s and 7.56 rpm, not at the CFD operating point (10.659 m/s, 7.518 rpm); it is shown for context, labelled as such, and excluded from every interval and from every percentage quoted in the findings.

<!-- BEGIN table:reference_setup|Table 3.3 -->
**Table 3.3. Setup of the OpenFAST references, read from their input files (AeroDyn, ElastoDyn and inflow input files of the BEM and OLAF runs)**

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
<!-- END table:reference_setup|Table 3.3 -->

A rotor tilted by 6° to a uniform wind sees the axial component V cos 6°: to first order its power coefficient is reduced by cos³ = <!-- BEGIN value:reference_setup/cos3_tilt|.4f -->0.9837<!-- END value:reference_setup/cos3_tilt|.4f --> and its thrust coefficient by cos² = <!-- BEGIN value:reference_setup/cos2_tilt|.4f -->0.9891<!-- END value:reference_setup/cos2_tilt|.4f -->. This is used only as a labelled first-order allowance (the "tilt" column of Table 3.7); it also affects $C_T$, the angle of attack and the spanwise loads, which are quoted untilted; no tilted CFD case was run.

**The OLAF reference does not close.** The OLAF run reports $C_P$ = <!-- BEGIN value:references/olaf/cp|.4f -->0.5312<!-- END value:references/olaf/cp|.4f --> and $C_T$ = <!-- BEGIN value:references/olaf/ct|.4f -->0.8288<!-- END value:references/olaf/ct|.4f --> (the rotor-average coefficients, `RtFldCp` and `RtFldCt`). Normalising its shaft torque and thrust the CFD way gives <!-- BEGIN value:references/olaf/cp_from_torque|.4f -->0.5165<!-- END value:references/olaf/cp_from_torque|.4f --> (<!-- BEGIN value:references/olaf/cp_derived_pct|+.1f -->-2.8<!-- END value:references/olaf/cp_derived_pct|+.1f --> %) and <!-- BEGIN value:references/olaf/ct_from_thrust|.4f -->0.9008<!-- END value:references/olaf/ct_from_thrust|.4f --> (<!-- BEGIN value:references/olaf/ct_derived_pct|+.1f -->+8.7<!-- END value:references/olaf/ct_derived_pct|+.1f --> %), and integrating its blade-node forces over the blade gives <!-- BEGIN value:references/olaf_int/cp|.4f -->0.5063<!-- END value:references/olaf_int/cp|.4f --> and <!-- BEGIN value:references/olaf_int/ct|.4f -->0.8135<!-- END value:references/olaf_int/ct|.4f -->. The thrust difference has the sign expected if the shaft thrust includes the rotor-weight component along the tilted shaft (a hypothesis, not verified); the $C_P$ difference is unexplained. The reference is therefore taken as an interval, with the provenance of each end (Table 3.4): the OLAF interval spans its three values and carries a normalisation uncertainty of about 5 % in $C_P$ that this study did not resolve. Headline comparisons are given against the top and the bottom of that interval; the comparison with the reported value alone (<!-- BEGIN value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f -->+6.1<!-- END value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f --> %) is the most favourable one. The OLAF spanwise profile is that of the 15-revolution run (App. C.7).

<!-- BEGIN table:reference_interval|Table 3.4 -->
**Table 3.4. Reference values with their provenance and the intervals they span (coefficients as reported by the code, re-derived from the OpenFAST shaft torque and thrust, or integrated from the OLAF blade forces); the OpenFAST BEM run is at another operating point and is not used in an interval**

| quantity | reference | provenance | value | operating point | used in interval |
|---|---|---|---|---|---|
| C_P | WISDEM (published) | reported | 0.4618 | same as CFD | yes |
| C_P | WISDEM (published) | from shaft loads | 0.4619 | same as CFD | yes |
| C_P | CCBlade BEM | reported | 0.4910 | same as CFD | yes |
| C_P | OpenFAST BEM (10.59 m/s / 7.56 rpm) | reported | 0.4816 | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| C_P | OpenFAST BEM (10.59 m/s / 7.56 rpm) | from shaft loads | 0.4642 | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| C_P | OLAF, force-integrated | force-integrated | 0.5063 | same as CFD | yes |
| C_P | OLAF (free vortex wake) | reported | 0.5312 | same as CFD | yes |
| C_P | OLAF (free vortex wake) | from shaft loads | 0.5165 | same as CFD | yes |
| C_P | interval: OLAF | min: OLAF, force-integrated, force-integrated; max: OLAF (free vortex wake), reported | 0.5063 to 0.5312 | same as CFD |  |
| C_P | interval: all codes at the CFD point | min: WISDEM (published), reported; max: OLAF (free vortex wake), reported | 0.4618 to 0.5312 | same as CFD |  |
| C_T | WISDEM (published) | reported | 0.7718 | same as CFD | yes |
| C_T | WISDEM (published) | from shaft loads | 0.7718 | same as CFD | yes |
| C_T | CCBlade BEM | reported | 0.7934 | same as CFD | yes |
| C_T | OpenFAST BEM (10.59 m/s / 7.56 rpm) | reported | 0.8026 | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| C_T | OpenFAST BEM (10.59 m/s / 7.56 rpm) | from shaft loads | 0.8745 | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| C_T | OLAF, force-integrated | force-integrated | 0.8135 | same as CFD | yes |
| C_T | OLAF (free vortex wake) | reported | 0.8288 | same as CFD | yes |
| C_T | OLAF (free vortex wake) | from shaft loads | 0.9008 | same as CFD | yes |
| C_T | interval: OLAF | min: OLAF, force-integrated, force-integrated; max: OLAF (free vortex wake), from shaft loads | 0.8135 to 0.9008 | same as CFD |  |
| C_T | interval: all codes at the CFD point | min: WISDEM (published), from shaft loads; max: OLAF (free vortex wake), from shaft loads | 0.7718 to 0.9008 | same as CFD |  |

*Provenance: App. C.1.*
<!-- END table:reference_interval|Table 3.4 -->

## 3.3 Numerical verification (screening)

The verification evidence is a screening, not a convergence study: it is thin, it was made on the Glauert arm with an earlier library, and the mesh and time-step evidence do not reach the level at which the 6–11 % differences of §3.4 are discussed. What exists is a four-mesh series at revolution 4, one time-step pair on one mesh, and the revolution-by-revolution decay of the 20-revolution runs.

### 3.3.1 Mesh screening

Four meshes were run to a common horizon of 4 revolutions with the same configuration (Glauert tip and root). The platform derives the time step from the finest cell, so the series refines space and time together; the cell size is derived from each run's own step (h = dt Ω R / 0.95). Meshes M0–M2 are uniform, M3 is the snappy refinement used for the 20-revolution runs: they are not one mesh family (Table 3.5, Fig. 3.1).

<!-- BEGIN table:mesh_screening|Table 3.5 -->
**Table 3.5. Mesh screening at revolution 4 (screening, not a convergence study: the run is still relaxing, the meshes are not one family, dt follows h)**

| mesh | cells | h [m] | dt [s] | steps/rev | C_P rev 4 | drift δ_4 [%/rev] |
|---|---|---|---|---|---|---|
| mesh M0 (uniform D/32) | 2,363,760 | 7.500 | 0.07500 | 106 | 0.6005 | -3.02 |
| mesh M1 (uniform D/48) | 6,508,528 | 4.980 | 0.04980 | 160 | 0.5850 | -3.00 |
| mesh M2 (uniform D/64) | 13,284,230 | 3.750 | 0.03750 | 213 | 0.5795 | -2.99 |
| mesh M3 (snappy refinement) | 3,449,054 | 1.870 | 0.01870 | 427 | 0.5778 | -2.98 |

*Provenance: App. C.1.*
<!-- END table:mesh_screening|Table 3.5 -->

**Fig. 3.1. Mesh screening at revolution 4.** Left: $C_P$ per revolution of the four meshes (all still decaying, δ₄ ≈ −3 %/rev); right: fit of the rev-4 values against the finest cell (one degree of freedom). What to see: the level falls with refinement, by <!-- BEGIN value:mesh/step_pct/0|+.2f -->-2.59<!-- END value:mesh/step_pct/0|+.2f --> %, <!-- BEGIN value:mesh/step_pct/1|+.2f -->-0.95<!-- END value:mesh/step_pct/1|+.2f --> % and <!-- BEGIN value:mesh/step_pct/2|+.2f -->-0.29<!-- END value:mesh/step_pct/2|+.2f --> % from one mesh to the next.

![Mesh screening at revolution 4 and coupled-refinement fit](figures/iea/fig03_mesh_convergence.png)

The steps shrink, but four points, a transient level (revolution 4, 8 % above the later level) and a time step tied to h limit what the series can say: a three-parameter fit has one degree of freedom, its exponent is that of the coupled space–time refinement, and its asymptote is an asymptote of the revolution-4 level, not of the converged one (App. C.3, Table C.9). The supported statement is that the dependence of $C_P$ on the mesh between M2 and M3 is of the order of 0.3 % at revolution 4, small against the differences of §3.4; no mesh finer than M3 was run, so a finer-mesh effect is not excluded.

### 3.3.2 Time step

On the Glauert-arm run (mesh M3) the 20-revolution run was continued for five more revolutions with the time step halved (Table 3.6). The direct difference is <!-- BEGIN value:timestep/direct_pct|+.2f -->-0.35<!-- END value:timestep/direct_pct|+.2f --> %, but the reference arm is still drifting at <!-- BEGIN value:long_runs/m3/drift_pct_per_rev|+.3f -->-0.065<!-- END value:long_runs/m3/drift_pct_per_rev|+.3f --> %/rev at revolution 20, so most of the difference is convergence that arm still owed. Extrapolating each arm geometrically (Aitken, on the last three revolution means) gives asymptotes that differ by <!-- BEGIN value:timestep/asymptote_pct|+.2f -->-0.19<!-- END value:timestep/asymptote_pct|+.2f --> %, inside the 0.3 % criterion set for this platform. The time step therefore does not carry the result at the 0.2–0.4 % level on this mesh; the pair was not repeated on another mesh or on the D&S arm.

<!-- BEGIN table:timestep_check|Table 3.6 -->
**Table 3.6. Time-step check on mesh M3 (ALM, Glauert tip; screening: one mesh, one pair of time steps, the dt arm is the mean of its revolution 20 alone while the dt/2 arm is the mean of revolutions 24-25)**

| arm | revolutions | C_P, mean of revs | drift δ_n [%/rev] | C_P asymptote (Aitken) |
|---|---|---|---|---|
| dt = 0.0187 s | 20 | 0.53633 | -0.065 | 0.53443 |
| dt/2 = 0.00935 s | 24-25 | 0.53444 | -0.029 | 0.53342 |
| difference dt/2 over dt [%] |  | -0.35 |  | -0.19 |

*Provenance: App. C.1.*
<!-- END table:timestep_check|Table 3.6 -->

### 3.3.3 Iterative (revolution) convergence

The 20-revolution runs decay geometrically towards a level (Fig. 3.2). One definition of the drift is used throughout: δₙ = (C_{P,n} − C_{P,n−1})/C_{P,n−1} in %/rev at the last simulated revolution n; a level is "the mean of revolutions 19–20"; an extrapolated value is the "asymptote (Aitken)". At revolution 20 the drift is <!-- BEGIN value:long_runs/t19_alm/drift_pct_per_rev|+.3f -->-0.071<!-- END value:long_runs/t19_alm/drift_pct_per_rev|+.3f --> %/rev (ALM, D&S tip), <!-- BEGIN value:long_runs/t19_asm/drift_pct_per_rev|+.3f -->-0.077<!-- END value:long_runs/t19_asm/drift_pct_per_rev|+.3f --> (ASM, D&S tip), <!-- BEGIN value:long_runs/m3/drift_pct_per_rev|+.3f -->-0.065<!-- END value:long_runs/m3/drift_pct_per_rev|+.3f --> (ALM, Glauert tip) and <!-- BEGIN value:long_runs/asm_g/drift_pct_per_rev|+.3f -->-0.070<!-- END value:long_runs/asm_g/drift_pct_per_rev|+.3f --> (ASM, Glauert tip). The Aitken asymptote differs by <!-- BEGIN value:long_runs/t19_alm/asymptote_gap_pct|+.1f -->-0.4<!-- END value:long_runs/t19_alm/asymptote_gap_pct|+.1f --> % from the mean of revolutions 19–20 (ALM, D&S tip: <!-- BEGIN value:long_runs/t19_alm/cp|.4f -->0.5637<!-- END value:long_runs/t19_alm/cp|.4f --> and <!-- BEGIN value:long_runs/t19_alm/asymptote|.4f -->0.5613<!-- END value:long_runs/t19_alm/asymptote|.4f -->), so every $C_P$ level quoted here is about 0.4 % above its own asymptote; this is small against the findings, and is not corrected for. The continuation runs (revolutions 21–23 after a restart) are still relaxing (δ = <!-- BEGIN value:long_runs/ctrl/drift_pct_per_rev|+.2f -->-0.45<!-- END value:long_runs/ctrl/drift_pct_per_rev|+.2f --> and <!-- BEGIN value:long_runs/ds_cont/drift_pct_per_rev|+.2f -->-0.39<!-- END value:long_runs/ds_cont/drift_pct_per_rev|+.2f --> %/rev) and are used only for the same-library tip pair of Table 3.8. The full per-run table is Table C.3 and the selected revolutions are Table C.7 (App. C.3).

**Fig. 3.2. $C_P$ history of the runs against the references (all retained runs).** What to see: every run decays geometrically and none has reached its asymptote; the references are horizontal lines, the OLAF interval a band. The y-axis is truncated to 0.45–0.70.

![C_P history of the runs against the references](figures/iea/fig05_rev_history.png)

## 3.4 Rotor-level results

The four configurations are the D&S and Glauert tip arms of the ALM and the ASM (Table 3.7). $C_P$ and $C_T$ are the module outputs averaged over the last two complete revolutions; the torque coefficient $C_Q$ carries the same relative error as $C_P$ (Q = P/Ω) and is in Table C.3. Percentages are against the top and the bottom of the OLAF interval of Table 3.4 (not against one point), with the first-order tilt allowance in its own column.

<!-- BEGIN table:rotor_main|Table 3.7 -->
**Table 3.7. Rotor-level results of the four configurations: mean of the last 2 complete revolutions; delta_n = (C_P,n - C_P,n-1)/C_P,n-1 in %/rev at the last simulated revolution n; 'over OLAF interval' = percent over the top and over the bottom of the interval spanned by the reported, shaft-derived and force-integrated OLAF values (C_P 0.5063 to 0.5312, C_T 0.8135 to 0.9008), with the position of the run against it; the tilt column is the first-order allowance C_P x cos^3(tilt) over the reported OLAF C_P**

| configuration | C_P | C_T | P [MW] | T [MN] | drift δ_n [%/rev] | C_P over OLAF interval [%] | C_P x cos^3(tilt) over OLAF reported [%] | C_T over OLAF interval [%] |
|---|---|---|---|---|---|---|---|---|
| ALM, D&S tip, 20 rev | 0.5637 | 0.8234 | 19.13 | 2.621 | -0.071 | +6.1 to +11.3 (above) | +4.4 | -8.6 to +1.2 (inside) |
| ASM, D&S tip, 20 rev | 0.6066 | 0.8443 | 20.58 | 2.688 | -0.077 | +14.2 to +19.8 (above) | +12.3 | -6.3 to +3.8 (inside) |
| ALM, Glauert tip, 20 rev | 0.5365 | 0.7708 | 18.21 | 2.454 | -0.065 | +1.0 to +6.0 (above) | -0.7 | -14.4 to -5.2 (below) |
| ASM, Glauert tip, 20 rev | 0.5743 | 0.7877 | 19.49 | 2.508 | -0.070 | +8.1 to +13.4 (above) | +6.3 | -12.6 to -3.2 (below) |

*Provenance: App. C.1.*
<!-- END table:rotor_main|Table 3.7 -->

**Fig. 3.3. $C_P$ and $C_T$ of the four configurations against the references.** The axes start at zero. The light band is the range of all reference values at the CFD operating point, the dark band the OLAF interval; WISDEM and CCBlade are horizontal lines; the dashed line is the OpenFAST BEM run at 10.59 m/s and 7.56 rpm, a different operating point. What to see: $C_T$ of the D&S ALM lies inside the OLAF band, $C_P$ of every configuration lies above it.

![C_P and C_T of the four configurations and the reference bands](figures/iea/fig06_rotor_coefficients.png)

Reading Table 3.7 and Fig. 3.3:

- The D&S ALM is <!-- BEGIN value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f -->+6.1<!-- END value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f --> to <!-- BEGIN value:rotor_interval/t19_alm/cp_vs_olaf_bottom_pct|+.1f -->+11.3<!-- END value:rotor_interval/t19_alm/cp_vs_olaf_bottom_pct|+.1f --> % above the OLAF interval in $C_P$ and inside it in $C_T$ (<!-- BEGIN value:rotor_interval/t19_alm/ct_vs_olaf_top_pct|+.1f -->-8.6<!-- END value:rotor_interval/t19_alm/ct_vs_olaf_top_pct|+.1f --> to <!-- BEGIN value:rotor_interval/t19_alm/ct_vs_olaf_bottom_pct|+.1f -->+1.2<!-- END value:rotor_interval/t19_alm/ct_vs_olaf_bottom_pct|+.1f --> %). With the tilt allowance the gap to the reported OLAF $C_P$ is <!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f -->+4.4<!-- END value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f --> % (<!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_int_pct|+.1f -->+9.5<!-- END value:tilt_adjusted/t19_alm/vs_olaf_int_pct|+.1f --> % against the force-integrated value).
- The Glauert-tip ALM is closest to the reported OLAF $C_P$ (<!-- BEGIN value:rotor_agreement/m3/olaf/cp_pct|+.1f -->+1.0<!-- END value:rotor_agreement/m3/olaf/cp_pct|+.1f --> %), but its $C_T$ is below the OLAF interval, and its tip band is under-loaded (§3.5). It is closer in $C_P$ because the Glauert tip factor removes the tip-band excess over the force-integrated OLAF profile (<!-- BEGIN value:torque_excess/m3/bands/0.9-1|+.3f -->+0.003<!-- END value:torque_excess/m3/bands/0.9-1|+.3f --> in r/R 0.9–1.0, against <!-- BEGIN value:torque_excess/t19_alm/bands/0.9-1|+.3f -->+0.020<!-- END value:torque_excess/t19_alm/bands/0.9-1|+.3f --> for the D&S ALM), not because the 0.7–0.9 excess is smaller (<!-- BEGIN value:torque_excess/m3/bands/0.7-0.9|+.3f -->+0.029<!-- END value:torque_excess/m3/bands/0.7-0.9|+.3f --> against <!-- BEGIN value:torque_excess/t19_alm/bands/0.7-0.9|+.3f -->+0.030<!-- END value:torque_excess/t19_alm/bands/0.7-0.9|+.3f -->).
- Both ASM configurations are above the OLAF interval in $C_P$, from <!-- BEGIN value:rotor_interval/asm_g/cp_vs_olaf_top_pct|+.1f -->+8.1<!-- END value:rotor_interval/asm_g/cp_vs_olaf_top_pct|+.1f --> % over its top (Glauert tip) up to <!-- BEGIN value:rotor_interval/t19_asm/cp_vs_olaf_bottom_pct|+.1f -->+19.8<!-- END value:rotor_interval/t19_asm/cp_vs_olaf_bottom_pct|+.1f --> % over its bottom (D&S tip).
- The provisional acceptance band for $C_P$ of the Model Definition, [<!-- BEGIN value:model_definition_band/lo|.3f -->0.476<!-- END value:model_definition_band/lo|.3f -->, <!-- BEGIN value:model_definition_band/hi|.3f -->0.546<!-- END value:model_definition_band/hi|.3f -->], set before the IEA runs, is exceeded by the D&S ALM and contains the Glauert ALM (<!-- BEGIN value:long_runs/m3/cp|.4f -->0.5365<!-- END value:long_runs/m3/cp|.4f -->).

**Controlled pairs.** Table 3.8 isolates one change at a time. D&S over Glauert tip on the same library is <!-- BEGIN value:pairs/ds_cont_over_ctrl/cp_pct|+.2f -->+3.77<!-- END value:pairs/ds_cont_over_ctrl/cp_pct|+.2f --> % in $C_P$ and <!-- BEGIN value:pairs/ds_cont_over_ctrl/ct_pct|+.2f -->+5.01<!-- END value:pairs/ds_cont_over_ctrl/ct_pct|+.2f --> % in $C_T$ (continuation revolutions 22–23, still relaxing). The Glauert ALM of the earlier library (<!-- BEGIN value:long_runs/m3/cp|.4f -->0.5365<!-- END value:long_runs/m3/cp|.4f -->) and the current-library Glauert control (<!-- BEGIN value:long_runs/ctrl/cp|.4f -->0.5461<!-- END value:long_runs/ctrl/cp|.4f -->) differ by a root (hub-loss) factor change between the two library versions, confined to r/R < 0.3; the inboard $c_n$ ratio to CCBlade shows the same offset (<!-- BEGIN value:spanwise_bands/m3/0.1-0.3/ccblade/cn_ratio|.3f -->0.776<!-- END value:spanwise_bands/m3/0.1-0.3/ccblade/cn_ratio|.3f --> against <!-- BEGIN value:spanwise_bands/t19_alm/0.1-0.3/ccblade/cn_ratio|.3f -->1.034<!-- END value:spanwise_bands/t19_alm/0.1-0.3/ccblade/cn_ratio|.3f -->). Du–Selig rotational augmentation with unit coefficients adds <!-- BEGIN value:pairs/ra_over_m3/cp_pct|+.2f -->+0.74<!-- END value:pairs/ra_over_m3/cp_pct|+.2f --> % (mostly at the stalled root) and the nacelle <!-- BEGIN value:pairs/nac_on_over_nac_off/cp_pct|+.2f -->+0.27<!-- END value:pairs/nac_on_over_nac_off/cp_pct|+.2f --> %. The ASM pairs are discussed in §3.6.

<!-- BEGIN table:model_pairs|Table 3.8 -->
**Table 3.8. Controlled pairs at the rotor level (B over A; mean of the revolutions of B / A)**

| pair | mean of revs B / A | C_P B | C_P A | C_P [%] | C_T [%] | C_Q [%] |
|---|---|---|---|---|---|---|
| ASM over ALM, Glauert tip + root | 19-20 / 19-20 | 0.5743 | 0.5365 | +7.05 | +2.19 | +7.05 |
| ASM over ALM, D&S tip + Glauert root | 19-20 / 19-20 | 0.6066 | 0.5637 | +7.61 | +2.54 | +7.61 |
| D&S tip over Glauert tip (same library, continuation revs) | 22-23 / 22-23 | 0.5666 | 0.5461 | +3.77 | +5.01 | +3.77 |
| Du-Selig rotational augmentation on over off | 19-20 / 19-20 | 0.5405 | 0.5365 | +0.74 | +0.84 | +0.74 |
| nacelle on over off | 25-26 / 25-26 | 0.5644 | 0.5629 | +0.27 | +0.11 | +0.27 |

*Provenance: App. C.1.*
<!-- END table:model_pairs|Table 3.8 -->

**Independent turbinesFoam result on the same rotor.** [Miroux2024] report $C_P$ <!-- BEGIN value:literature/miroux_of/cp|.3f -->0.527<!-- END value:literature/miroux_of/cp|.3f --> and $C_T$ <!-- BEGIN value:literature/miroux_of/ct|.3f -->0.804<!-- END value:literature/miroux_of/ct|.3f --> for a turbinesFoam ALM at a slightly different point (10.59 m/s, TSR 9, with tower and floating platform). The D&S ALM here is <!-- BEGIN value:literature/miroux_of/cp_over_pct|+.1f -->+7.0<!-- END value:literature/miroux_of/cp_over_pct|+.1f --> % above it in $C_P$ and <!-- BEGIN value:literature/miroux_of/ct_over_pct|+.1f -->+2.4<!-- END value:literature/miroux_of/ct_over_pct|+.1f --> % in $C_T$; the configuration of that run (tip correction, projection width, sampling) is not documented in the source, so the difference cannot be attributed (App. C.3). Blade-resolved URANS studies exist for this rotor at other wind speeds ([Yi2026]; [deOliveira2023]); they are not at the rated point and are not used as arbiters.

## 3.5 Spanwise loads

In this section $c_n$ and $c_t$ are the force coefficients normal and tangential to the **rotor plane** (the pair CCBlade provides), not to the chord as in §2; OLAF's chord-frame values are rotated into the rotor plane with the local twist. Blade 1 of each run is averaged over the last two revolutions; ratios are run / reference (Table 3.9, Fig. 3.4).

<!-- BEGIN table:spanwise_main|Table 3.9 -->
**Table 3.9. Rotor-plane c_n and c_t of blade 1 over the 15-revolution OLAF profile by r/R band (ratio run / OLAF; D&S = Dag-Sorensen tip correction; mean of the last revolutions)**

| band r/R | ALM D&S c_n/OLAF | ALM D&S c_t/OLAF | ASM D&S c_n/OLAF | ASM D&S c_t/OLAF | ALM Glauert c_n/OLAF | ALM Glauert c_t/OLAF |
|---|---|---|---|---|---|---|
| 0.1-0.3 | 0.949 | 0.935 | 0.940 | 0.926 | 0.712 | 0.622 |
| 0.3-0.5 | 0.997 | 0.998 | 1.011 | 1.028 | 0.986 | 0.991 |
| 0.5-0.7 | 1.006 | 1.036 | 1.039 | 1.124 | 1.005 | 1.034 |
| 0.7-0.9 | 1.033 | 1.144 | 1.069 | 1.274 | 1.014 | 1.136 |
| 0.9-1 | 1.063 | 1.273 | 1.080 | 1.343 | 0.747 | 0.988 |
| 0.3-0.9 | 1.011 | 1.035 | 1.038 | 1.101 | 1.000 | 1.028 |

*Provenance: App. C.1.*
<!-- END table:spanwise_main|Table 3.9 -->

**Fig. 3.4. Band ratios of the D&S ALM and ASM to CCBlade and OLAF.** What to see: $c_n$ and the angle of attack stay within a few percent and a few tenths of a degree of the references over r/R 0.3–0.9, while $c_t$ grows with radius; the ASM is above the ALM in the outer bands.

![Band ratios of the D&S ALM and ASM to CCBlade and OLAF](figures/iea/fig10_band_ratios.png)

Station-wise on 0.3 ≤ r/R ≤ 0.9 the D&S ALM against the converged OLAF gives: angle of attack <!-- BEGIN value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f -->+0.15<!-- END value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f -->° (mean difference), $c_n$ <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f -->+1.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f --> % (RMS <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/rms_pct|.1f -->2.2<!-- END value:spanwise_stats/t19_alm/olaf/c_n/rms_pct|.1f --> %, maximum <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/max_abs_pct|.1f -->5.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/max_abs_pct|.1f --> % at r/R <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/r_at_max|.3f -->0.899<!-- END value:spanwise_stats/t19_alm/olaf/c_n/r_at_max|.3f -->), $c_t$ <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/mean_pct|+.1f -->+7.5<!-- END value:spanwise_stats/t19_alm/olaf/c_t/mean_pct|+.1f --> % (RMS <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/rms_pct|.1f -->10.5<!-- END value:spanwise_stats/t19_alm/olaf/c_t/rms_pct|.1f --> %, maximum <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/max_abs_pct|.1f -->24.9<!-- END value:spanwise_stats/t19_alm/olaf/c_t/max_abs_pct|.1f --> % at r/R <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/r_at_max|.3f -->0.899<!-- END value:spanwise_stats/t19_alm/olaf/c_t/r_at_max|.3f -->). Against CCBlade the same quantities are <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/alpha [deg]/mean_diff|+.2f -->+0.39<!-- END value:spanwise_stats/t19_alm/ccblade/alpha [deg]/mean_diff|+.2f -->°, <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/c_n/mean_pct|+.1f -->+3.7<!-- END value:spanwise_stats/t19_alm/ccblade/c_n/mean_pct|+.1f --> % and <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/c_t/mean_pct|+.1f -->+11.4<!-- END value:spanwise_stats/t19_alm/ccblade/c_t/mean_pct|+.1f --> %. The criterion that $c_n$ lies within ±10 % of OLAF in each of the bands 0.3–0.5, 0.5–0.7 and 0.7–0.9 is met by the D&S arms; the tip band 0.9–1.0 is reported, not a criterion. Per-band values, the ASM/ALM comparison and the figures of $c_n$, $c_t$ and the angle of attack along the blade are in App. C.6.

The tangential force grows relative to both references with radius ($c_t$ / OLAF for the D&S ALM: <!-- BEGIN value:spanwise_bands/t19_alm/0.3-0.5/olaf/ct_ratio|.3f -->0.998<!-- END value:spanwise_bands/t19_alm/0.3-0.5/olaf/ct_ratio|.3f -->, <!-- BEGIN value:spanwise_bands/t19_alm/0.5-0.7/olaf/ct_ratio|.3f -->1.036<!-- END value:spanwise_bands/t19_alm/0.5-0.7/olaf/ct_ratio|.3f -->, <!-- BEGIN value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f -->1.144<!-- END value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f -->, <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f -->1.273<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f --> in the four outer bands) while $c_n$ and the angle of attack stay close: the excess is in the force component that makes torque, not in the load level.

**Where the power excess lies.** Integrating 3 $F_t$ r dr Ω along the blade and splitting by band (OLAF from its own node forces; Table 3.10, Fig. 3.5): for the D&S ALM <!-- BEGIN value:torque_excess/t19_alm/outboard_share_pct|.0f -->91<!-- END value:torque_excess/t19_alm/outboard_share_pct|.0f --> % of the excess over the force-integrated OLAF profile (total <!-- BEGIN value:torque_excess/t19_alm/total|+.4f -->+0.0551<!-- END value:torque_excess/t19_alm/total|+.4f --> in $C_P$) lies at r/R ≥ 0.7, and inboard of r/R = 0.5 the two agree to within 0.001. The Glauert arm shows the same outboard excess in 0.7–0.9 (<!-- BEGIN value:torque_excess/m3/bands/0.7-0.9|+.3f -->+0.029<!-- END value:torque_excess/m3/bands/0.7-0.9|+.3f -->) with a small tip-band excess (<!-- BEGIN value:torque_excess/m3/bands/0.9-1|+.3f -->+0.003<!-- END value:torque_excess/m3/bands/0.9-1|+.3f -->): the tip treatment accounts for the 0.9–1.0 band, not for the 0.7–0.9 band. The integrated $C_P$ of the ALM (<!-- BEGIN value:torque_distribution/t19_alm/cp_integrated|.4f -->0.5614<!-- END value:torque_distribution/t19_alm/cp_integrated|.4f -->) reproduces the module value (<!-- BEGIN value:long_runs/t19_alm/cp|.4f -->0.5637<!-- END value:long_runs/t19_alm/cp|.4f -->) to within 0.5 %. The distribution per band is Table C.16.

<!-- BEGIN table:torque_excess|Table 3.10 -->
**Table 3.10. Power-coefficient (C_P) excess over the force-integrated OLAF profile by band (run minus OLAF); last column = share of the total excess lying at r/R >= 0.7**

| run | total excess | band 0-0.3 | band 0.3-0.5 | band 0.5-0.7 | band 0.7-0.9 | band 0.9-1 | share at r/R >= 0.7 [%] |
|---|---|---|---|---|---|---|---|
| ALM, D&S tip, 20 rev | +0.0551 | +0.0003 | +0.0002 | +0.0043 | +0.0302 | +0.0202 | 91 |
| ASM, D&S tip, 20 rev | +0.0980 | -0.0003 | +0.0032 | +0.0167 | +0.0530 | +0.0254 | 80 |
| ALM, Glauert tip, 20 rev | +0.0282 | -0.0076 | -0.0003 | +0.0040 | +0.0288 | +0.0034 | 114 |
| ASM, Glauert tip, 20 rev | +0.0660 | -0.0078 | +0.0023 | +0.0162 | +0.0490 | +0.0063 | 84 |

*Provenance: App. C.1.*
<!-- END table:torque_excess|Table 3.10 -->

**Fig. 3.5. Torque per unit span and cumulative $C_P$.** What to see: the cumulative $C_P$ curves separate from the OLAF curve only beyond r/R ≈ 0.7.

![Torque per unit span and cumulative power coefficient](figures/iea/fig11_torque_distribution.png)

## 3.6 ASM against ALM

No ASM run on a mesh finer than M3 exists, so the offset between ASM and ALM on the IEA rotor cannot be separated from the resolution of this mesh. The ASM exceeds the ALM by <!-- BEGIN value:pairs/asm_g_over_m3/cp_pct|+.2f -->+7.05<!-- END value:pairs/asm_g_over_m3/cp_pct|+.2f --> % in $C_P$ with the Glauert tip and <!-- BEGIN value:pairs/t19_asm_over_t19_alm/cp_pct|+.2f -->+7.61<!-- END value:pairs/t19_asm_over_t19_alm/cp_pct|+.2f --> % with the D&S tip; the thrust changes by only <!-- BEGIN value:pairs/asm_g_over_m3/ct_pct|+.2f -->+2.19<!-- END value:pairs/asm_g_over_m3/ct_pct|+.2f --> % and <!-- BEGIN value:pairs/t19_asm_over_t19_alm/ct_pct|+.2f -->+2.54<!-- END value:pairs/t19_asm_over_t19_alm/ct_pct|+.2f --> % (Table 3.8). On Phase VI the ASM reproduces the ALM within 0.46 percentage points in the power and thrust errors (§2.4.3, Table 2.10), as expected from a formulation that deposits strips at the same sampled velocity. The 3 % equivalence criterion set before the IEA ASM runs is therefore **not met**.

By band (App. C.6, Table C.15) the surface sees a higher local angle of attack than the line (+0.16 to +0.95° by band, <!-- BEGIN value:asm_vs_alm_bands/D&S + Glauert root/0.1-1/d_alpha|+.2f -->+0.40<!-- END value:asm_vs_alm_bands/D&S + Glauert root/0.1-1/d_alpha|+.2f -->° pooled with the D&S tip) and the load follows through the polar; $c_t$ of the ASM over the ALM is <!-- BEGIN value:asm_vs_alm_bands/D&S + Glauert root/0.1-1/ct_ratio|.3f -->1.028<!-- END value:asm_vs_alm_bands/D&S + Glauert root/0.1-1/ct_ratio|.3f --> pooled and <!-- BEGIN value:asm_vs_alm_bands/D&S + Glauert root/0.7-0.9/ct_ratio|.3f -->1.113<!-- END value:asm_vs_alm_bands/D&S + Glauert root/0.7-0.9/ct_ratio|.3f --> at r/R 0.7–0.9. With the same polars and the same sampling kernel the ASM therefore does not reproduce the ALM on this mesh, and it does not improve the agreement with the references.

## 3.7 IEA-22-280-RWT (illustrative only)

This case rests on one mesh, one run and no time-step study; it is shown as an illustration of the IEA-15 pattern, not as evidence. It mirrors the IEA-15 case with the IEA-22 definition [Zahle2024]: R = 142 m (OpenFAST `TipRad`, no precone projection), rated point 11.134927 m/s, 6.853997 rpm, collective pitch 4.127462°, no shaft tilt, tower on, mesh proportions in rotor-radius units equal to the IEA-15 mesh M3 (3,357,872 cells, dt 0.021 s, 60 tower elements). The ALM run is the D&S tip with Glauert root, <!-- BEGIN value:iea22/alm/drift_rev|d -->23<!-- END value:iea22/alm/drift_rev|d --> complete revolutions (drift δ = <!-- BEGIN value:iea22/alm/drift_pct_per_rev|+.3f -->-0.016<!-- END value:iea22/alm/drift_pct_per_rev|+.3f --> %/rev at the last one). The references are OpenFAST in double precision: BEM (1 revolution averaged) and OLAF (converged, 2 revolutions averaged), both with the same tilt-free, tower-on set-up as the CFD, so no tilt allowance applies (Table 3.11, Fig. 3.6).

<!-- BEGIN table:iea22_rotor|Table 3.11 -->
**Table 3.11. IEA-22-280-RWT rated point (11.134927 m/s, 6.853997 rpm, pitch 4.127462 deg, tilt off), illustrative only (one mesh, one run, no time-step study): ALM against the OpenFAST references (C_T and C_Q of the ALM are the module outputs; the AeroDyn columns are the OpenFAST AeroDyn normalisation)**

| case | C_P | C_T | C_Q | C_P (AeroDyn norm.) | C_T (AeroDyn norm.) |
|---|---|---|---|---|---|
| OpenFAST OLAF (double precision) | 0.4560 | 0.6529 | 0.04982 | 0.4639 | 0.6629 |
| OpenFAST BEM | 0.4524 | 0.6417 | 0.04943 | 0.4602 | 0.6516 |
| ALM, D&S tip | 0.4968 | 0.6577 | 0.05427 |  |  |

*Provenance: App. C.1.*
<!-- END table:iea22_rotor|Table 3.11 -->

The ALM $C_P$ is <!-- BEGIN value:iea22/alm_vs/olaf/cp_pct|+.1f -->+8.9<!-- END value:iea22/alm_vs/olaf/cp_pct|+.1f --> % over OLAF and <!-- BEGIN value:iea22/alm_vs/bem/cp_pct|+.1f -->+9.8<!-- END value:iea22/alm_vs/bem/cp_pct|+.1f --> % over BEM; $C_T$ is <!-- BEGIN value:iea22/alm_vs/olaf/ct_pct|+.1f -->+0.7<!-- END value:iea22/alm_vs/olaf/ct_pct|+.1f --> % and <!-- BEGIN value:iea22/alm_vs/bem/ct_pct|+.1f -->+2.5<!-- END value:iea22/alm_vs/bem/ct_pct|+.1f --> % respectively. The angle of attack agrees with OLAF within <!-- BEGIN value:iea22/bands/OLAF/0.1-0.3/d_alpha|+.2f -->+0.44<!-- END value:iea22/bands/OLAF/0.1-0.3/d_alpha|+.2f -->° in every band and $c_n$ to <!-- BEGIN value:iea22/bands/OLAF/0.3-0.5/cn_ratio|.3f -->1.006<!-- END value:iea22/bands/OLAF/0.3-0.5/cn_ratio|.3f -->–<!-- BEGIN value:iea22/bands/OLAF/0.8-0.95/cn_ratio|.3f -->1.029<!-- END value:iea22/bands/OLAF/0.8-0.95/cn_ratio|.3f --> over r/R 0.3–0.95 (ratio of the ALM rotor-plane $c_n$ to the AeroDyn chord-frame $c_n$, hence cos θ away from a frame-consistent ratio; band table in App. C.8); the inboard band 0.1–0.3 is the exception (<!-- BEGIN value:iea22/bands/OLAF/0.1-0.3/cn_ratio|.3f -->0.942<!-- END value:iea22/bands/OLAF/0.1-0.3/cn_ratio|.3f -->). The same signature as IEA-15 (thrust and normal load close, power high) appears; since angle of attack and $c_n$ agree, the excess is inferred to be tangential, but the committed $c_t$ ratios were not used because the OLAF $c_t$ frame of this case is an open item. IEA-22 has no ASM run, no mesh or time-step study and no tip variants.

**Fig. 3.6. IEA-22 ALM against OpenFAST (illustrative only).** Left: ratio of the ALM $c_n$ to the AeroDyn $c_n$; right: angle-of-attack difference.

![IEA-22 ALM against OpenFAST: c_n ratio and alpha difference](figures/iea/fig12_iea22_spanwise.png)

## 3.8 Where the differences may arise

Ranked by the strength of the evidence in this section; items 3 and 5 are hypotheses.

1. **The reference itself is uncertain at the 5 % level in $C_P$.** Reported OLAF <!-- BEGIN value:references/olaf/cp|.4f -->0.5312<!-- END value:references/olaf/cp|.4f -->, shaft torque <!-- BEGIN value:references/olaf/cp_from_torque|.4f -->0.5165<!-- END value:references/olaf/cp_from_torque|.4f -->, force-integrated <!-- BEGIN value:references/olaf_int/cp|.4f -->0.5063<!-- END value:references/olaf_int/cp|.4f -->; the spread across codes at the CFD operating point is <!-- BEGIN value:reference_interval/cp/spread/lo|.4f -->0.4618<!-- END value:reference_interval/cp/spread/lo|.4f -->–<!-- BEGIN value:reference_interval/cp/spread/hi|.4f -->0.5312<!-- END value:reference_interval/cp/spread/hi|.4f -->. Against so wide a band, a $C_P$ inside it would be a weak confirmation and a $C_P$ above its top is not by itself a defect. The cause of the OpenFAST normalisation mismatch is not resolved.
2. **Configuration differences between the references and the CFD.** The 6° tilt of the references accounts for about 1.6 % in $C_P$ at first order (cos³), reducing the gap of the D&S ALM to the reported OLAF value from <!-- BEGIN value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f -->+6.1<!-- END value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f --> % to <!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f -->+4.4<!-- END value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f --> %. The tower model, `UA_Mod` 3 and the tower shadow are not quantified. In IEA-22, where tilt is off in both, the excess is <!-- BEGIN value:iea22/alm_vs/olaf/cp_pct|+.1f -->+8.9<!-- END value:iea22/alm_vs/olaf/cp_pct|+.1f --> %, larger than the tilt-adjusted gap of IEA-15: the two rotors do not give the same excess and the reason is not identified.
3. **Hypothesis: the excess is tangential and outboard, and arises from velocity sampling or induction at the smeared line.** Angle of attack and $c_n$ agree with OLAF to a few tenths of a degree and a few percent, yet $c_t$ is <!-- BEGIN value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f -->1.144<!-- END value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f --> times OLAF in 0.7–0.9 and <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f -->1.273<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f --> times in 0.9–1.0. A small excess in the force inclination (inflow angle) at equal angle of attack and $c_n$ shifts load into the tangential direction. The polars are the same files in all codes, so a velocity-sampling or induction effect is the natural suspect; no run tested it. The ring sampling of the IEA configuration (Table 3.2) and the large ε/c at the tip are candidates.
4. **The tip treatment accounts for the outermost band.** The Glauert tip loss lowers $c_n$ in 0.9–1.0 to <!-- BEGIN value:spanwise_bands/m3/0.9-1/olaf/cn_ratio|.2f -->0.75<!-- END value:spanwise_bands/m3/0.9-1/olaf/cn_ratio|.2f --> of OLAF (an over-correction); D&S restores it to <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/cn_ratio|.2f -->1.06<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/cn_ratio|.2f --> and puts the tip $c_t$ at <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.2f -->1.27<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.2f --> of OLAF. The near-tip correction $F_{Cl}$ [Trigaux2024], designed to lower exactly this tip over-load, has not been run on the IEA rotor (§3.9); OLAF has no near-tip correction, so a pure implementation check would keep it off.
5. **Hypothesis: the ASM excess is a finite-chord resolution effect of the surface kernel.** With the chord only <!-- BEGIN value:configuration/iea/chord_over_h_max|.1f -->3.1<!-- END value:configuration/iea/chord_over_h_max|.1f --> cells at most and <!-- BEGIN value:configuration/iea/chord_over_h_at/r088|.1f -->1.3<!-- END value:configuration/iea/chord_over_h_at/r088|.1f --> cells at r/R 0.88, the five chordwise strips are sub-cell; on Phase VI the pair agrees within 0.46 percentage points (§2.4.3). A finer-mesh ASM run was not made, so this reading is untested.
6. **Shared inputs.** OpenFAST BEM, OLAF, CCBlade and the CFD all use the same polars. Agreement therefore verifies the implementation chain (geometry, force projection, induction), not the polar physics; the zero-lift root polar and the nominal Reynolds number of the tables are open and shared.
7. **Small effects measured.** Rotational augmentation <!-- BEGIN value:pairs/ra_over_m3/cp_pct|+.2f -->+0.74<!-- END value:pairs/ra_over_m3/cp_pct|+.2f --> % in $C_P$; nacelle <!-- BEGIN value:pairs/nac_on_over_nac_off/cp_pct|+.2f -->+0.27<!-- END value:pairs/nac_on_over_nac_off/cp_pct|+.2f --> %; time step <!-- BEGIN value:timestep/asymptote_pct|+.2f -->-0.19<!-- END value:timestep/asymptote_pct|+.2f --> % in the asymptote. All are an order of magnitude below the 6 % level difference.

## 3.9 Validity statement

For the IEA 15-240-RWT at the rated, steady, uniform, aligned, attached-flow operating point (V = 10.659 m/s, 7.518 rpm, pitch 0), in the IEA configuration, on mesh M3 with 20 revolutions:

- **Supported.** (a) The ALM thrust coefficient is inside the range spanned by the numerical references (<!-- BEGIN value:reference_interval/ct/spread/lo|.4f -->0.7718<!-- END value:reference_interval/ct/spread/lo|.4f --> to <!-- BEGIN value:reference_interval/ct/spread/hi|.4f -->0.9008<!-- END value:reference_interval/ct/spread/hi|.4f -->). (b) The angle of attack and the normal load agree with the converged OLAF to <!-- BEGIN value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f -->+0.15<!-- END value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f -->° and <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f -->+1.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f --> % as means on r/R 0.3–0.9 (station RMS <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/rms_pct|.1f -->2.2<!-- END value:spanwise_stats/t19_alm/olaf/c_n/rms_pct|.1f --> %, maximum <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/max_abs_pct|.1f -->5.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/max_abs_pct|.1f --> %) and with CCBlade to <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/alpha [deg]/mean_diff|+.2f -->+0.39<!-- END value:spanwise_stats/t19_alm/ccblade/alpha [deg]/mean_diff|+.2f -->° and <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/c_n/mean_pct|+.1f -->+3.7<!-- END value:spanwise_stats/t19_alm/ccblade/c_n/mean_pct|+.1f --> %. (c) The same signature appears on IEA-22, as an illustration. (d) The numerical dependence of the 20-revolution result on the time step is about 0.2–0.4 % on mesh M3 and the drift at revolution 20 is <!-- BEGIN value:long_runs/t19_alm/drift_pct_per_rev|+.3f -->-0.071<!-- END value:long_runs/t19_alm/drift_pct_per_rev|+.3f --> %/rev; both are small against the findings, with the screening limits of §3.3.
- **Not supported.** (a) $C_P$ is not inside the reference range: <!-- BEGIN value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f -->+6.1<!-- END value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f --> % over the top of the OLAF interval, <!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f -->+4.4<!-- END value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f --> % tilt-adjusted against the reported OLAF value, <!-- BEGIN value:rotor_agreement/t19_alm/olaf_int/cp_pct|+.1f -->+11.3<!-- END value:rotor_agreement/t19_alm/olaf_int/cp_pct|+.1f --> % over the force-integrated one. (b) The 3 % ASM-over-ALM criterion is exceeded (+7 %). (c) The tip-band $c_t$ is <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.2f -->1.27<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.2f --> of OLAF.
- **Not tested.** Off-rated speeds, shear, turbulence, yaw and tilt, stalled operation, tower-induced torque ripple against a reference, any mesh finer than M3, the time step on the D&S arm or on another mesh, and an IEA-22 mesh or time-step study.
- **Pending: the near-tip correction.** The near-tip correction $F_{Cl}$ of the production definition has not been run on the IEA rotors; all IEA results above are for the IEA configuration without it. Two runs (ALM and ASM, "IEA configuration + near-tip correction", 20 revolutions each) have been set up; **their results are pending** and are not anticipated here. The correction acts on the outer 3.6 % of the radius only (6 of 147 elements) and its table was derived for a Gaussian width of c/4, while ε/c is <!-- BEGIN value:configuration/iea/epsilon_over_chord_at/tip|.1f -->7.5<!-- END value:configuration/iea/epsilon_over_chord_at/tip|.1f --> at the IEA tip chord, so whether it closes the tip band is part of what those runs will show. When they finish their $C_P$, $C_T$ and tip-band ratios will be added to Table 3.7 and Table 3.9.

Reading: assessed against OLAF, CCBlade and WISDEM, the turbinesFoam ALM in the IEA configuration agrees on thrust and on the normal blade load at the rated point of the IEA 15 MW rotor and over-predicts power by <!-- BEGIN value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f -->+6.1<!-- END value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f --> to <!-- BEGIN value:rotor_interval/t19_alm/cp_vs_olaf_bottom_pct|+.1f -->+11.3<!-- END value:rotor_interval/t19_alm/cp_vs_olaf_bottom_pct|+.1f --> % relative to the OLAF interval, with a localised outboard tangential over-prediction and an unresolved 5 % uncertainty in the OLAF reference itself. On the numerical references alone it is not a power solver to better than that, and the production definition has not been assessed on these rotors.

## 3.10 Open items and publication gaps

1. Run the near-tip correction on the IEA rotor (ALM, then ASM) and compare the tip band with OLAF: submitted, results pending.
2. Resolve the OpenFAST normalisation (`RtFldCp`/`RtFldCt` against shaft loads) and re-run OLAF without tilt and tower, with a discretisation sensitivity, to give a like-for-like reference; this would turn §3.8 item 2 from an estimate into a measurement. Run an OpenFAST BEM case at the rated point in place of the 10.59 m/s run.
3. A finer mesh with its own half-time-step check, the time-step pair on the D&S arm, and an IEA-22 mesh and time-step study; mesh families that differ in one parameter only.
4. Test hypothesis 3 of §3.8 (ring against point sampling, a smaller ε) and the ASM resolution limit (hypothesis 5, a finer-mesh ASM run).
5. Reconcile the sampling definition of the IEA runs (ring) with the production definition (point) so that the IEA results are results of one defined configuration.
6. Publication angle: independent ALM and ASM on two IEA rotors with a documented normalisation of the OpenFAST references, an explicit ASM resolution limit (chord in cells) and the outboard tangential excess; none of these is in the literature cited here.

Reference keys in brackets are defined in [references.md](references.md).

## 3.11 Summary

- Code-to-code comparison on the IEA 15 MW rotor at rated, attached flow, in the IEA configuration (ring sampling, D&S or Glauert tip, no near-tip correction); no measurements exist, so this is consistency with other codes, not physical validation.
- Thrust agrees: $C_T$ = <!-- BEGIN value:long_runs/t19_alm/ct|.4f -->0.8234<!-- END value:long_runs/t19_alm/ct|.4f --> is inside the OLAF interval; $c_n$ and the angle of attack agree with OLAF to <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f -->+1.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f --> % and <!-- BEGIN value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f -->+0.15<!-- END value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f -->° over r/R 0.3–0.9.
- Power is above the reference range: <!-- BEGIN value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f -->+6.1<!-- END value:rotor_interval/t19_alm/cp_vs_olaf_top_pct|+.1f --> to <!-- BEGIN value:rotor_interval/t19_alm/cp_vs_olaf_bottom_pct|+.1f -->+11.3<!-- END value:rotor_interval/t19_alm/cp_vs_olaf_bottom_pct|+.1f --> % relative to the OLAF interval, <!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f -->+4.4<!-- END value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f --> % with the tilt allowance; <!-- BEGIN value:torque_excess/t19_alm/outboard_share_pct|.0f -->91<!-- END value:torque_excess/t19_alm/outboard_share_pct|.0f --> % of the excess lies at r/R ≥ 0.7, in the tangential force.
- The ASM exceeds the ALM by about 7 % in power, against a 3 % criterion; no finer-mesh ASM run exists.
- The numerical verification is a screening (revolution-4 mesh series, one time-step pair, drift <!-- BEGIN value:long_runs/t19_alm/drift_pct_per_rev|+.3f -->-0.071<!-- END value:long_runs/t19_alm/drift_pct_per_rev|+.3f --> %/rev at revolution 20); the OLAF reference carries about 5 % uncertainty in $C_P$; IEA-22 is illustrative only.
- The near-tip correction has not been run on the IEA rotors; its results are pending.
