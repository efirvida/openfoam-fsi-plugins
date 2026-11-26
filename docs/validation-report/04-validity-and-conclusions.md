# 4 Validity range and limitations

**Question and answer.** *Question:* within which range, and for which quantities, can the turbinesFoam actuator line (ALM) and actuator surface (ASM) be used as a horizontal-axis wind-turbine flow solver on the evidence of Sections 2 and 3, and what limits that range? *Answer:* the production definition (§1.2, Table 1.2) agrees with the NREL Phase VI measurement within the engineering acceptance criterion (±10 %) for power and thrust at 5–7 m/s (12 of 12 independent comparisons) and for the outer-span normal force up to 10 m/s; it agrees only partly at 8–10 m/s and not in stall (power errors −30.6 to −85.8 %). On the IEA 15 MW rotor, compared with other codes and not with measurements, thrust and normal load agree with OLAF while power lies above the OLAF interval; the production definition run on the IEA 3.4, 15 and 22 MW rotors shows the same pattern, with power +6 to +8 % over the top of the OLAF interval for ring sampling and +15 to +23 % for the Phase VI point sampling (15 and 22 MW). The range is stated in Table 4.1, the limitations in four groups (formulation, numerics, evidence, data) in §4.2, what no measurement or reference covers in §4.3, and one merged list of open items in §4.4. Every number below is quoted from Section 2 or 3; the sources are given with each row.

## 4.1 Validity range

The regime of each Phase VI wind speed is the flow state (attached 5–7 m/s, transitional 8–10 m/s, stalled ≥ 13 m/s) and the agreement is stated separately (§2.10.1). "Agrees within criterion" means that the relative error (simulation − experiment)/experiment is at most 10 % in absolute value; it is an engineering criterion, not an experimental uncertainty (§2.1). The IEA rows are code-to-code comparisons in the IEA configuration (Table 3.2), which is not the production definition.

**Table 4.1 — validity range by regime and quantity.**

| regime and quantity | result | what supports it | qualification | where |
| --- | --- | --- | --- | --- |
| Phase VI, **attached** 5–7 m/s: power and thrust, sequences S and H | within criterion in 12 of 12 independent comparisons; mean power error −3.7 %, largest 7.4 % (H5); mean thrust error −2.2 %, largest 8.4 % (S5) | measurement, 6 cases × 2 quantities | production definition chosen on the same data; no quantified experimental uncertainty | §2.4.2, Tables 2.8, 2.9 |
| Phase VI, attached: $c_n$ along the span | r/R 0.47, 0.80, 0.95 within criterion in 6 of 6 cases; r/R 0.63 in 4 of 6; r/R 0.30 in 1 of 6 | pressure-integrated $c_n$ at five stations | inboard station not modelled (no rotational augmentation) | Table 2.8, §2.5 |
| Phase VI, **transitional** 8–10 m/s: power and thrust | partly within criterion: power 3 of 6, thrust 4 of 6; mean power error −9.7 %, mean thrust error −7.4 %; $c_n$ at r/R 0.80 and 0.95 within criterion in 6 of 6 each, at r/R 0.30 and 0.47 in 0 of 6 | measurement | power at 10 m/s (−6.1, −3.7 %) is inside the criterion with strongly wrong inboard loading | §2.4.2, §2.5, Tables 2.8, 2.9 |
| Phase VI, **stalled** 13–25 m/s: power and thrust | outside criterion: power −30.6 to −85.8 %, thrust −11.0 to −27.4 %, 0 of 4 within | measurement, sequence S only | cause not isolated (§4.2.1) | §2.4.2, Tables 2.8, 2.12 |
| Phase VI, chordwise $C_p$ | consistency of the element state with the measured pressure shape: RMS $\Delta C_p$ 0.21 (upper) and 0.14 (lower surface) where the pressure table is valid ($\alpha\le14^\circ$) | 22 taps per station, 12 runs | a reconstruction scaled to the element $c_n$, **not** a validation of a CFD pressure | §2.6, Table 2.13 |
| Phase VI, ASM against ALM | ≤ 0.46 pp in power and thrust errors, ≤ 0.58 pp in $c_n$ | 16 case pairs | implemented, equivalent to the ALM by construction; no measurement distinguishes the two | §2.4.3, Table 2.10 |
| IEA 15 MW, rated attached flow: thrust and normal load | $C_T$ 0.8234 inside the OLAF interval (0.8135–0.9008); on r/R 0.3–0.9 the angle of attack differs from OLAF by +0.15° and $c_n$ by +1.4 % (mean) | OLAF, CCBlade, WISDEM | no measurement; code-to-code only; the reference is an interval, not a point | §3.4, §3.5, Table 3.7 |
| IEA 15 MW: power | $C_P$ 0.5637, above the whole OLAF interval (0.5063–0.5312): +6.1 % over its top, +11.3 % over its bottom; +4.4 % over the reported OLAF value with a first-order tilt allowance; 91 % of the excess over the force-integrated OLAF profile lies at r/R ≥ 0.7, in the tangential force | OLAF, CCBlade, WISDEM | not supported to better than that on the numerical references alone | §3.4, §3.5, Tables 3.7, 3.10 |
| IEA 15 MW, ASM against ALM | $C_P$ +7.61 % (D&S tip) and +7.05 % (Glauert tip) against the 3 % equivalence criterion set before the IEA ASM runs: not met | paired runs | no finer-mesh ASM run | §3.6, Table 3.8 |
| IEA 22 MW (illustrative only) | ALM $C_P$ +8.9 % over OLAF and +9.8 % over BEM; $C_T$ +0.7 % and +2.5 % | OpenFAST OLAF and BEM | one mesh, one run, no time-step study | §3.7.1, Table 3.11 |
| IEA 3.4, 15, 22 MW, production definition: thrust | ALM, ring sampling: $C_T$ +0.4 to +1.8 % (3.4 MW, just above the OLAF interval), −8.8 to +1.0 % (15 MW) and −0.8 to +0.8 % (22 MW, both inside it); the ASM and the point-sampling ALM have 1–4 % more thrust | OpenFAST BEM and OLAF, CCBlade, WISDEM | code-to-code; one mesh and one time-step rule per rotor; 11 of 12 cases complete (3.4 MW ALM with point sampling pending) | §3.7.2, Tables 3.12, 3.13 |
| IEA 3.4, 15, 22 MW, production definition: power | ALM, ring sampling: $C_P$ +7.5, +5.9 and +7.0 % over the top of the OLAF interval (3.4, 15, 22 MW); point sampling +16.9 % (15 MW) and +15.0 % (22 MW); ASM +15.4, +14.0 and +12.9 % | same | above the references on every rotor and setting, not within 10 % for the Phase VI sampling; no element output, so the location on the blade is not measured | §3.7.2, Table 3.12 |
| IEA 3.4, 15, 22 MW, production definition: ASM against ALM | $C_P$ +7.3, +7.6 and +5.5 % over the ring-sampling ALM (3 % criterion not met); −2.5 % (15 MW) and −1.8 % (22 MW) against the point-sampling ALM; the ASM ignores the sampling setting, so ring and point ASM are the same run | paired runs | no finer-mesh ASM run | §3.7.2, Table 3.13 |

**Statement of validity.** The ALM and ASM of turbinesFoam, with the production definition, are *assessed against* the Phase VI measurement, and they **agree with it within the ±10 % criterion** for power and thrust at 5–7 m/s in sequences S and H (12 of 12 independent comparisons), for $c_n$ at r/R 0.80 and 0.95 over 5–10 m/s (12 of 12 each) and over most of the attached range at r/R 0.47–0.63 (§2.10.3). This is consistency with the measurement after an a-posteriori configuration choice on the same data, with one mesh and without a quantified experimental uncertainty (§2.1). The model must not be used quantitatively at the root station, at 8–10 m/s (partly within criterion) or at ≥ 13 m/s (outside it). On the IEA rotors it reproduces the thrust of the numerical references (the 15 MW rotor, in the IEA configuration, also the normal load) and over-predicts power; the production definition run on the IEA 3.4, 15 and 22 MW rotors reproduces the same pattern across geometries and is not within 10 % of the numerical references in power with the Phase VI sampling (§3.7.2, §3.9).

## 4.2 Limitations

### 4.2.1 Formulation and physics

| limitation | evidence | where |
| --- | --- | --- |
| **Stall** | power −30.6 to −85.8 % and thrust −11.0 to −27.4 % at 13–25 m/s. The AeroDyn BEM with the same airfoil data is also low (power −19.8 to −67.3 % at the matrix speeds) but the ALM is 10.8 to 26.9 pp lower in power; the BEM inputs differ (earlier blade input set). Part of the deficit is shared with the 2-D polar, an additional 11–27 pp is specific to the CFD-coupled model and not isolated (candidates: near-tip correction, root, width and sampling, URANS separation, missing rotational augmentation) | §2.7.1, Table 2.15 |
| **Root station** | $c_n$ at r/R 0.30 within criterion in 1 of 12 cases at 5–10 m/s; +9.8 to +15.7 % at 6–7 m/s, −10.6 to −42.5 % from 8 m/s; rotational augmentation is off in the production definition and its trial improves stalled S8 but over-loads the root in attached flow | §2.5, §2.10.2 |
| **Near-tip correction** | $F_{Cl}$ is a fixed factor tabulated for $\sigma=c/4$ and derived for attached flow, applied at $\epsilon/c\approx0.9$–1.65: an extrapolation. It removes the tip over-load of the definition before it (tip $c_n$ at r/R 0.95 of S8 and H7: +25.4 % and +23.5 % before, +5.9 % and +5.6 % with it) at a cost of 2–3 pp of power in attached flow (S8 from −7.8 % to −10.4 %) and about 7–14 pp in stalled power | §2.8.1, §2.8.2, §2.7.1, Table 2.18 |
| **Low-angle lift** | at 5 m/s ($\alpha\le3.7^\circ$) power −4.8 / −7.4 % and thrust −8.4 / −7.0 % (S / H): a uniform lift deficit of the S809 polar at low $\alpha$ | §2.10.2 |
| **ASM chordwise physics** | strips 0.24–0.45 cells wide (sub-grid): the ASM carries no chordwise pressure of its own and equals the ALM in all loads on Phase VI | §2.4.3 |
| **Unsteady and off-design physics** | dynamic stall, rotational augmentation and added mass are off; yaw, tilt, shear, turbulence and parked conditions are not simulated; the stalled experimental flow is unsteady and the simulation is a URANS time mean with a quasi-steady polar | §1.8, §2.2.3 |
| **Chordwise $C_p$ and probe angle** | the reconstructed $C_p$ is a re-expression of $c_n$ (valid for $\alpha\le14^\circ$); the ALM element angle is 1.4–8.9° below the five-hole-probe angle, not upwash-corrected; root flap moment −4.9 to −13.1 % with an assumed gauge radius (diagnostics, not criteria) | §2.6, §2.9 |

### 4.2.2 Numerics

| limitation | evidence | where |
| --- | --- | --- |
| **Phase VI: one mesh, one time step** | $D/32$ (6.67 M cells), 1 ms; the chord spans 1.2–2.3 cells and $\epsilon/c$ is 0.88 (r/R 0.30) to 1.65 (r/R 0.95), so $\epsilon\gtrsim c$ along the blade | §2.3.2, Table 2.5 |
| **Projection width** | the only study (early definition, 4 revolutions, not converged) moves the power error by 7.6 pp between $\epsilon/h$ = 1 and 8, as much as the model differences interpreted in §2.8.2; it is the main numerical uncertainty | §2.8.1, Table 2.17 |
| **Averaging window** | changing the window from revolutions 4–12 to 12–20 moves the power error by 0.3–1.7 pp; the largest per-revolution spread of $C_P$ in the production window is 0.13 % (criterion 1 %); no time histories remain to re-examine the discard of 12 revolutions | §2.3.3, Tables 2.6, 2.8 |
| **IEA: screening, not convergence** | four meshes at revolution 4 that are not one family, $C_P$ steps −2.59, −0.95, −0.29 % mesh to mesh; one time-step pair on one mesh (−0.35 % direct, −0.19 % in the Aitken asymptote, against a 0.3 % criterion); drift −0.071 %/rev at revolution 20, level 0.4 % above its asymptote (0.5637 against 0.5613); no mesh finer than M3 | §3.3, Tables 3.5, 3.6 |
| **IEA configuration differs from the production definition** | ring sampling (16 points, radius 12.3 m = 3.3 $\epsilon$), no near-tip correction, $\epsilon/c$ = 0.65 at the maximum chord and 7.5 at the tip chord, chord of 3.1 cells at most and 1.3 cells at r/R 0.88 | §3.2.3, Table 3.2 |
| **IEA-22** | one mesh, one run, no tip variants, no time-step study | §3.7.1 |
| **Multi-geometry runs (production definition)** | one mesh and one time-step rule per rotor, no mesh or time-step study; rotor-level output only (no spanwise loads); time step by the IEA rule (not 1 ms), tower on, polars of the reference files; the ASM ring and point cases are the same run, so twelve cases are nine distinct runs; the 15 MW references carry a 6° tilt and an unresolved thrust normalisation; the 3.4 MW ALM with point sampling is pending | §3.7.2, App. C.9 |

### 4.2.3 Evidence and references

| limitation | evidence | where |
| --- | --- | --- |
| **A-posteriori configuration choice** | the pitch reference, the polar, the Dag–Sørensen (D&S) tip correction and $F_{Cl}$ were introduced after their effect on S and H was seen; S and H are not independent tests; the results are consistency, not blind prediction. Hold-outs: pitch sequences I, T, U, J, yaw sequences, IEA turbines | §2.1 |
| **Twelve independent comparisons, not eighteen** | power and thrust × 3 speeds × 2 sequences; torque is derived from power ($Q=P/\Omega$) and the ALM and ASM are one formulation | §2.1 |
| **No quantified experimental uncertainty** | the test report gives none for the compared quantities in the parts consulted; S and H differ by up to 5.0 % in power, half the acceptance band; a 1 % wind-speed error is of the order of 3 % in power; one 30-s record per speed | §2.2.1, §2.2.3, Table 2.3 |
| **Tunnel blockage not simulated** | free box; the aerodynamic blockage of the experiment is below 2 % in velocity and the expected direction is a low simulated load, the sign of the −3.7 % mean power error at 5–7 m/s (not attributed) | §2.2.3 |
| **No positioning against published Phase VI computations** | one library work reports a comparable error at one speed (6 m/s); the NREL blind comparison and published ALM or blade-resolved power curves are not available | §2.7.2 |
| **The IEA references do not close** | OLAF $C_P$ 0.5312 as reported, 0.5165 from shaft loads, 0.5063 force-integrated; the spread across codes at the CFD operating point is 0.4618–0.5312; the references carry a 6° shaft tilt (first-order allowance cos³ = 1.6 %), tower influence and `UA_Mod` 3, the CFD cases do not; IEA-22, tilt-free in both codes, still shows +8.9 % | §3.2.4, §3.8 items 1–2 |
| **Shared inputs** | BEM, OLAF, CCBlade and the CFD use the same polars: agreement tests the implementation chain, not the polar physics | §3.1, §3.8 item 6 |
| **Independent turbinesFoam result** | [Miroux2024] report $C_P$ 0.527 and $C_T$ 0.804 on the same rotor at a slightly different point, with tower and floating platform; this report's ALM is +7.0 % and +2.4 % above; their configuration is not documented | §3.4 |

### 4.2.4 Data and provenance

| limitation | evidence | where |
| --- | --- | --- |
| **Datasets lost** | no Phase VI time histories or per-revolution drift curves; pitch sequences, the first definition runs, the mesh and time-step ladder outputs of Phase VI are not among the retained data; for IEA-15 the coarse 20-revolution ALM of the earlier mesh series and the superseded convergence runs were deleted (only summary files survive); nothing lost is substituted | App. B.2, App. C.2 |
| **OLAF reference store corrected** | the committed block had come from a 4-revolution run; it was re-imported from the 15-revolution run; spanwise ratios quoted in earlier campaign notes against the old block should not be reused | App. C.7 |
| **Implementation deviations from the cited formulations** | Glauert/Shen tip coordinate, drag Reynolds rescaling active whenever a reference $Re$ is declared (effect on loads not quantified), renderer default of the near-tip correction | App. A.5 |
| **Run data outside the repository** | run outputs are untracked and live outside the worktree; the generators report missing datasets and never substitute | App. D.5 |

## 4.3 What no measurement or reference here covers

Phase VI: yaw, pitch sequences I/T/U/J, unsteady and parked conditions, dynamic stall, tower and nacelle (§2.1, §2.3). IEA 15 MW: off-rated speeds, shear, turbulence, yaw and tilt, stalled operation, tower-induced torque ripple against a reference, any mesh finer than M3, the time step on the D&S arm or on another mesh, an IEA-22 mesh or time-step study, the mesh and time step of the production-definition cases on the three rotors, and their spanwise loads (§3.9, §3.7.2). Not covered by either: a blade-resolved CFD reference at the rated IEA point (the published blade-resolved studies are at other wind speeds, §3.4) and any flexible-blade (FSI) case (§1.8).

## 4.4 Open items and publication gaps

One list, merged from §2 (§2.2.3, §2.7.2, §2.8.1), §3.10 and the open items of the front matter; the order is that of the effect each item can have on the validity range in Table 4.1.

1. **Pending run.** The 3.4 MW ALM with point sampling (Slurm 11760212, resubmitted from scratch after a network fault; 24 h requested) is the one case of the twelve production-definition cases (IEA 3.4, 15, 22 MW) that has not finished; its row in Table 3.12 fills on regeneration (App. C.1) and no result is anticipated here. The near-tip correction $F_{Cl}$ changes the IEA-15 rotor $C_P$ by about 0.2 % (§3.7.2 item 5); its effect on the tip band needs element output, which these cases did not write (§3.10 item 1).
2. **Numerical study of the production definition on Phase VI**: mesh and time-step at fixed $\epsilon/c$ and at fixed $\epsilon/h$, with converged revolutions (§2.8.1). The first numerical item for a publication.
3. **Experimental uncertainty and tunnel effect**: repeatability, averaging-window and blockage sensitivity from the raw 30-s files; a simulation with the tunnel walls (§2.2.3).
4. **Positioning**: the published Phase VI computations over 5–25 m/s, including the NREL blind comparison, and the Phase VI blockage literature (§2.7.2; reference-audit.md).
5. **Isolate the stall deficit**: $F_{Cl}$ on and off at stalled speeds, the root treatment, width and sampling, URANS separation and a rotational-augmentation calibration (§2.7.1, §2.5).
6. **A true hold-out**: the pitch sequences I/T/U/J and yaw, run with the frozen production definition (§2.1).
7. **Like-for-like IEA references**: resolve the OpenFAST normalisation (reported against shaft-derived `RtFldCp`/`RtFldCt`), re-run OLAF without tilt and tower with a discretisation sensitivity, and an OpenFAST BEM case at the rated point (§3.10 item 2).
8. **IEA numerics**: a finer mesh with its half-time-step check, the time-step pair on the D&S arm, mesh families that differ in one parameter, an IEA-22 mesh and time-step study (§3.10 item 3).
9. **IEA hypotheses**: ring against point sampling at element level (the rotor-level ablation is in §3.7.2: +7 to +10 % in ALM power) and a smaller $\epsilon$ for the outboard tangential excess; a finer-mesh ASM run for the 2 % that remains between the ASM and the point-sampling ALM; and which sampling definition the IEA rotors should use (§3.10 items 4–5).
10. **Implementation deviations** to fix or quantify, among them the Glauert/Shen tip coordinate, the drag Reynolds rescaling and the renderer default of the near-tip correction (App. A.5).
11. **Publication angle** (§3.10 item 6): independent ALM and ASM on two IEA rotors with a documented normalisation of the OpenFAST references, an explicit ASM resolution limit (chord in cells) and the outboard tangential excess; none of these is in the literature cited here. Works needed for the positioning and not yet cited are listed in `reference-audit.md`.

## Summary

- The production definition agrees with the Phase VI measurement within ±10 % for power and thrust at 5–7 m/s (12 of 12 independent comparisons) and for outer-span $c_n$ at 5–10 m/s; it agrees only partly at 8–10 m/s and not at ≥ 13 m/s (Table 4.1).
- On the IEA 15 MW rotor thrust and normal load agree with OLAF; power lies +6.1 to +11.3 % above the OLAF interval; the ASM is +7 % above the ALM against a 3 % criterion (Table 4.1). The production definition on the IEA 3.4, 15 and 22 MW rotors reproduces this pattern, with power +15 to +23 % over the OLAF interval for the Phase VI point sampling (Table 4.1).
- The limitations fall in four groups: formulation (stall, root, near-tip extrapolation), numerics (one Phase VI mesh, IEA screening only), evidence (a-posteriori choice, no experimental uncertainty, references that do not close) and data (lost datasets, corrected store) (§4.2).
- The IEA results of §3.2–§3.6 are for the IEA configuration; the production definition run on three IEA rotors (§3.7.2) shows the same pattern; one case (3.4 MW ALM with point sampling) is pending (§4.4 item 1).
- Eleven open items are listed in one place; items 1–3 would change the validity range most (§4.4).

---

# 5 Conclusions

**Question and answer.** *Question:* does the evidence of Sections 1–4 support presenting turbinesFoam ALM and ASM as a valid flow solver for horizontal-axis wind turbines, and within what range? *Answer:* yes for steady, uniform, aligned, attached flow on a stall-regulated rotor, where power, thrust and outer-span normal load agree with the Phase VI measurement within the ±10 % criterion up to 7 m/s for loads and 10 m/s for the outer span; no for stalled flow and for the root station; and for large rotors the evidence is code-to-code only, with a power excess that is not resolved. The ASM is implemented and equivalent to the ALM on Phase VI by construction.

## 5.1 Conclusions

1. **Attached-flow loads are reproduced within the criterion.** On the NREL Phase VI rotor at 5–7 m/s all 12 independent power and thrust comparisons of sequences S and H are within ±10 % (mean power error −3.7 %, mean thrust error −2.2 %), and $c_n$ at r/R 0.80 and 0.95 is within ±10 % in 12 of 12 cases over 5–10 m/s (§2.4.2, §2.10.3). This is consistency with the measurement after an a-posteriori configuration choice, with one mesh and no quantified experimental uncertainty (§2.1).
2. **The range is narrow in wind speed.** At 8–10 m/s the agreement is partial (power 3 of 6, thrust 4 of 6 within criterion) and the inboard stations are under-loaded by 10.6–42.5 %; above 10 m/s the solver fails (power −30.6 to −85.8 %). The deficit in stall is not only the limitation of the two-dimensional polar that the BEM shares: the ALM is 10.8 to 26.9 pp below the BEM in stalled power, and the cause of that excess is not isolated (§2.7.1, §2.10).
3. **The chordwise pressure and the ASM add no independent validation.** The chordwise $C_p$ agrees with the taps in shape (RMS 0.21 upper, 0.14 lower surface for $\alpha\le14^\circ$) because it is built from the element state; the ASM equals the ALM within 0.46 pp on Phase VI by construction and is +7 % above it in power on the IEA 15 MW rotor, where the chord is a few cells; no measurement distinguishes the two models (§2.4.3, §2.6, §3.6).
4. **On the IEA 15 MW rotor the evidence is code-to-code.** Thrust ($C_T$ 0.8234) and the normal load (+1.4 % mean, +0.15° in angle of attack over r/R 0.3–0.9) agree with OLAF; $C_P$ 0.5637 is +6.1 to +11.3 % above the OLAF interval, with the excess in the outboard tangential force (91 % at r/R ≥ 0.7); the references carry about 5 % uncertainty in $C_P$ themselves, the numerical verification is a screening, and the IEA configuration is not the production definition. The production definition run on the IEA 3.4, 15 and 22 MW rotors shows the same pattern (thrust inside or within a few percent of the OLAF interval, power +6 to +8 % over its top with ring sampling and +15 to +23 % with the Phase VI point sampling), so the result reproduces across geometries but is not within 10 % in power (§3.1, §3.4, §3.5, §3.7.2, §3.9).
5. **The negative findings are part of the result.** The stall failure, the root station, the cost of $F_{Cl}$, the IEA power excess, the ASM offset and the corrected OLAF reference store define where a publication would have to bring new evidence (§4.2, §4.4).

## 5.2 Statement of the solver claim

turbinesFoam ALM and ASM, with the production definition, are *assessed against* the NREL Phase VI measurement and agree with it within the ±10 % criterion for rotor power and thrust at 5–7 m/s and for the outer-span normal force up to 10 m/s. They may be used quantitatively as a flow solver for a stall-regulated rotor in steady, uniform, aligned, attached flow within that range. They must not be used quantitatively for the root station, for power and thrust at 8–10 m/s, or in stall, and for the IEA rotors the power is not supported to better than the excess over OLAF of Table 4.1 (+4.4 to +11.3 % at 15 MW in the IEA configuration; +5.9 to +7.5 % over the top of the OLAF interval with ring sampling and +15 to +23 % with the Phase VI point sampling for the production definition on the IEA 3.4, 15 and 22 MW rotors) until the open items of §4.4 are closed. One of the twelve production-definition cases is pending (§4.4 item 1) and does not enter this statement.

## Summary

- Valid, within the criterion, for attached-flow loads on the Phase VI rotor (5–7 m/s) and for outer-span $c_n$ (5–10 m/s); not for the root, 8–10 m/s loads or stall.
- The claim is consistency after an a-posteriori configuration choice, with 12 independent load comparisons, one mesh and no quantified experimental uncertainty.
- The ASM is implemented and equivalent to the ALM on Phase VI by construction; on the IEA 3.4, 15 and 22 MW rotors it is +5.5 to +7.6 % above the ring-sampling ALM and −1.8 to −2.5 % against the point-sampling ALM (15 and 22 MW).
- IEA 15 MW: thrust and normal load agree with OLAF; power is above the OLAF interval; code-to-code only. IEA 3.4, 15, 22 MW with the production definition: the same pattern; power is +6 to +8 % over the top of the OLAF interval (ring) and +15 to +23 % (point, 15 and 22 MW).
- Pending: one case, the 3.4 MW ALM with point sampling.
