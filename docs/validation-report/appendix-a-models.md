# Appendix A — Models: history, implementation deviations, full comparison and provenance

> Companion of [Section 1](01-models.md). The body of Section 1 describes the production definition; this appendix holds what
> was moved out of it: the model-version history (v1.0 to v1.4), the history of the actuator surface element, the levers
> examined and not adopted, the list of implementation deviations (status "to be fixed or quantified"), the full
> formulation-comparison table and the provenance pointers (decision records under `odd/tasks/`, log entries `L<n>`, commit
> hashes, class and function names of the code). Reference keys are defined in [references.md](references.md).

## A.1 Provenance of the statements of Section 1

`code:` pointers are class and function names under `turbinesFoam/src/fvOptions/` (`actuatorLineElement`, `actuatorLineSource`,
`axialFlowTurbineALSource` and `actuatorSurfaceElement` in `actuatorLineSource/`, `axialFlowTurbineALSource/`; `profileData` in
`actuatorLineSource/actuatorLineElement/profileData/`), checked at commit `c542af8`, the last commit that changed `turbinesFoam/src`; they
do not carry line numbers because those move with every edit. `evidence:` pointers are `odd/tasks/*.md` records or `CHANGELOG.md`
sections. Records are cited as `<file>.md` (all under `odd/tasks/`).

| Section 1 statement | code | evidence / data |
| --- | --- | --- |
| §1.2 production definition: Model Definition v1.4, adopted 2026-11-11 | `config/model-definition.yaml` (`turbinesFoam/validation/phaseVI/config/`) | `validation-model-definition-v1-4-record.md` |
| scope: asm-mesh discarded as a scope decision, 2026-11-24 | — | `validation-report.md` L1 (spec S6); `asm-mesh-power-deficit.md` |
| §1.3.1 force sign ("forceField is opposite forceVector"); source term `eqn += forceField_` | `actuatorLineElement::applyForceField`; `actuatorLineSource::addSup` | — |
| §1.3.2 kernel, projection radius `projectionRadius`; conservation of the integral | `actuatorLineElement::applyForceField` (member `projectionRadius`) | `p1-1-conservation-tests.md` |
| §1.3.3 algorithm of a time step | `axialFlowTurbineALSource::addSup` (steps A–C and the sums); `actuatorLineElement::calculateForce` (D–F); `actuatorLineElement::applyForceField` (G) | explicit lag of rotor-level corrections: register item I16, `model-improvements-register.md` |
| §1.3.4 rotor kinematics, torque, coefficients | `axialFlowTurbineALSource::rotate`, `rotateBladesAndHub`, `addSup` (torque and thrust sums); `actuatorLineElement::writePerf` and the `*RefCoefficient` functions (element CSV) | — |
| §1.4.1 blade discretisation, chord mount | `actuatorLineSource::createElements`; renderer `turbinesFoam/validation/phaseVI/tools/element_data.py`; `case/system/fvOptions.ALM` | equispaced layout: Model Definition v1.1, `p1-5-equispaced-blade.md`; pitch reference: v1.3 record |
| §1.4.2 point sampling (`velocitySampleRadius <= 0`) and ring branch; span-component removal; `w_corr` addition | `actuatorLineElement::calculateInflowVelocity` (point branch and ring branch); `actuatorLineElement::calculateForce` (span-component removal, `w_corr` addition) | ring variant `ring-sampling`, register items I4, I17 (`model-improvements-register.md`) |
| §1.4.3 α, Re, geometric angle, flow-curvature corrections | `actuatorLineElement::calculateForce`; `actuatorLineElement::correctFlowCurvature` | — |
| §1.4.4 polar lookup; Reynolds rescaling | `profileData::dragCoefficient`, `profileData::updateRe`; `turbinesFoam/validation/phaseVI/tools/generate_case.py` (cylinder placeholder) | lift-side effect: `quantifyPolarReScaling.py`; polar file `data/polars/S809_OSU_Re1M_total.dat` |
| §1.4.5 sectional force; order inside `calculateForce` | `actuatorLineElement::calculateForce` | — |
| §1.4.6 width ε (ALM) | `actuatorLineElement::calcProjectionEpsilon` (stored member `projectionEpsilon_`) | coarse mesh ε = 0.63 m: `validation-model-definition.md` |
| §1.5.2 Dag–Sørensen correction | `axialFlowTurbineALSource::calcTipCorrection` (circulation from the stored element state, element width for `epsilon 0`, smoothing of Γ, wake geometry, axial-flow guard); applied in `actuatorLineElement::calculateForce` through `inducedVelocityCorrection` | offline replay `tip-model-analysis.md` T7/L6, commit `fd3150d` |
| §1.5.3 near-tip correction $F_{Cl}$ | closed form and table reader at the top of `actuatorLineSource.C` (comment "closed form of Trigaux thesis eq. 3.31"); per-element value set in `actuatorLineSource::createElements`; applied in `actuatorLineElement::calculateForce` | table `validation/phaseVI/data/near-tip-functions/trigaux2024_tableC.csv`, `PROVENANCE.md`; "Full mode double counts": `tip-model-analysis.md` L10; record `validation-model-definition-v1-4-record.md` |
| §1.5.4 Glauert/Prandtl, Shen tip loss; coordinate $r^*$ | `axialFlowTurbineALSource::calcEndEffects`; `rootDistance` set in `actuatorLineSource::createElements` | Shen constants rejected: register I10; refit forbidden: I9 |
| §1.5.5 root treatment | `axialFlowTurbineALSource::calcEndEffects` (hub loss; aborts without `hubRadius`) | correction made before the Phase VI freeze, commit `4c49dc3`, `validation-model-definition.md`; "Not levers": `model-improvements-register.md` |
| §1.4.7 corrections not in the definition | `actuatorLineElement::correctRotationalAugmentation`, `correctChaviaropoulosHansenRotationalAugmentation`, `correctLindenburgRotationalAugmentation` | `alm-correction-flags.md` L7; register I7, I8; variants `checkModelDefinition.py --variant`, `config/model-variants.yaml` |
| §1.4.8 hub, nacelle, tower | `axialFlowTurbineALSource::createTower`, `createNacelle`; `nacelleSurface/` | `turbinesFoam/validation/phaseVI/README.md` (validation limits); `turbinesFoam/validation/iea15mw/README.md`; `nacelle-onoff-study.md` |
| §1.6 actuator surface element | `actuatorSurfaceElement`: `chordPoint`, `calculateInflowVelocity` (chord-strip sampling), `applyForceField` (deposition), `calcProjectionEpsilon` (stored width) | equivalence guard `turbinesFoam/tests/test_asm_alm_equivalence.py`, `v13-adoption-asm.md` L33 |
| §1.6.4 chordwise pressure shape (opt-in) | `actuatorSurfaceElement::readChordwisePressure`, `createChordwiseFile`, `sampleShiftFraction`, `shapedStripForces`; class `chordwisePressureTable` | `asm-chordwise-pressure.md` L12, L15–L17; status in `turbinesFoam/validation/phaseVI/README.md`, "Validation status (v1.4)" |
| §1.8 limits 3 (no refresh of the effective tip distance; axial-flow guard) | `actuatorLineSource::createElements` (tip distance evaluated once); `axialFlowTurbineALSource::calcTipCorrection` (axial-flow guard) | root: `tip-model-analysis.md` S4 |
| Table 1.2 values | `config/model-definition.yaml`, checked for every quoted run by `checkModelDefinition.py` | `validation-model-definition.md` R5; `validation-model-definition-v1-3-record.md`; IEA generator `turbinesFoam/validation/iea15mw/tools/generate_case.py` (`DEFAULT_MESH_FACTOR`, `DEFAULT_VELOCITY_SAMPLE_RADIUS`, `--near-tip-correction`) |
| Table 1.3 ring sampling (IEA runs) `velocitySampleRadius 3.3`, `nVelocitySamples 16` | `actuatorLineElement::calculateInflowVelocity` ring branch (radius = `velocitySampleRadius` × `calcProjectionEpsilon()`); rendered in `iea15mw-l2-ds/system/fvOptions` and `iea15mw-screen-m3-l2/system/fvOptions` | generator comment: ring radius $3.3\,\epsilon$ after [Zormpa2024] ($r_s/r_g=1.1$, $r_g=3\epsilon$); report Section 3, §3.2 and App. C |
| §1.5.3 IEA-15: $F_{Cl}$ acts on the outer 3.6 % of $R$ only (6 of 147 elements, $F_{Cl}=0.02$–$0.18$); option `--near-tip-correction` of the IEA generator | — | `validation-report.md` L9; generator commit `117c60f`; results §3.7 |

## A.2 Model-version history (v1.0 to v1.4)

The version labels exist because every Phase VI result of the project was produced by one of these frozen definitions; the report
body speaks only of the **production definition** (v1.4). Earlier definitions stay reproducible as a frozen file or a registry
variant (`config/model-definition-v1.2.yaml`, `config/model-definition-v1.3.yaml`, `config/model-variants.yaml`).

| version | date | tip / end effects | polar | sampling | other | what changed and why | evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **v1.0 / v1.1** (frozen) | 2026-10-11/13 | **Dag–Sørensen on**, Glauert tip off, hub loss on | OSU $Re=10^6$ total drag | declared ring (3.3 $\epsilon$, 16 pts) | RA, DS, added mass off; equispaced layout added in v1.1; $m_f=1$ | first frozen definition. *Declared* D&S and ring sampling, but the Phase VI runs actually used Glauert tip loss and point sampling (found by the conformance check) | `validation-model-definition.md` (struck-through v1.1 rows), `validation-evidence-register.md` banner |
| **v1.2** | 2026-10-17 | **Glauert tip on**, D&S off | OSU $Re=10^6$ **pressure drag** | point | | made the definition match the evidence; pressure-drag polar adopted "for now" because it gave the best H 7 m/s power while the blade was mis-pitched | `validation-model-definition.md` banner; `p2-2-next-cycle-plan.md` |
| v1.2 A/B bench | 2026-10-18/21 | variants: Shen ($c_2=21$), D&S, ring sampling, Du–Selig RA, Chaviaropoulos–Hansen RA | | | | no isolated switch removed the speed-dependent error without breaking the root or the tip; Shen $c_2=21$ and D&S (as run then) over-loaded the tip | `alm-correction-flags.md` L7, L10 |
| **v1.3** | 2026-10-27 | **D&S on**, Glauert tip off, hub loss kept | OSU $Re=10^6$ **total** drag | point | **pitch reference at the tip chord** | the 3$^\circ$ pitch had been added at the zero-twist station (a geometry defect against [Hand2001]); the pressure-drag polar had compensated for it; total drag is consistent with measured shaft power | `validation-model-definition-v1-3-record.md`; `phasevi-tip-pitch-reference.md` |
| **v1.4** (production definition) | 2026-11-11 | v1.3 + **near-tip $F_{Cl}$** | as v1.3 | point | | the tip over-load common to ALM, AeroDyn BEM and OLAF with the same polar is the lifting-line virtual-camber effect; $F_{Cl}$ was adopted without fitting, for attached flow | `validation-model-definition-v1-4-record.md`; `tip-model-analysis.md` L9–L20 |

Repository-level records of the same changes: `CHANGELOG.md` sections "Phase VI: Model Definition v1.4 (v1.3 + near-tip correction F_Cl) adopted as the definition of record" (line 351), "Phase VI: Model Definition v1.3 adopted as the definition of record" (line 654) and "Phase VI v1.4 load validation: closure, H5/H6 window and registered tools" (line 296).

**Reading of the chain.** (i) The mollification deficit and the virtual-camber deficit are two different effects; the Glauert factor, a BEM construct, under-loads the Phase VI tip where the Dag–Sørensen correction over-loads it, and each is replaced by a physically derived correction rather than by a calibrated one. (ii) The geometry fix of v1.3 (pitch reference), not a polar or tip-model change, removed most of the speed dependence of the error. (iii) With the Dag–Sørensen correction on, the remaining tip over-load is shared by every lifting-line-class model run with the same polar, which is what motivated $F_{Cl}$. The numerical evolution of the errors across these versions, from the retained data, is in App. B. Raw run directories of the older versions were largely removed in the 2026-11-17 disk clean-up; any dataset that is no longer available is stated as such in App. B.

**Model-selection history.** The definition was iterated v1.0 → v1.4 against the same Phase VI S and H data: the v1.2 pressure-drag polar was adopted because it gave the best H 7 m/s power; the pitch-reference fix, the polar change, the Dag–Sørensen tip and $F_{Cl}$ were each introduced after their effect on the S5–S10 and H7 cases had been read. $F_{Cl}$ is "not fitted" in the sense that its coefficients are the published table; its adoption was nevertheless motivated by the tip over-load seen in this data set. Section 1 and Section 2 therefore speak of consistency with the measurements after an a-posteriori configuration choice, not of a blind prediction; hold-out sets are the Phase VI pitch sequences I/T/U/J, yaw, and the IEA cases.

## A.3 Actuator surface element history

- **ASM tip defect (found and fixed).** Until commit `3ed889b` the surface element never stored its projection width, so with `tipCorrection { epsilon 0; }` the Dag–Sørensen correction was silently zero for the ASM (the tip loading and power then differed strongly from the ALM; numbers in App. B). The defect was found by code reading (`v13-adoption-asm.md` L27), confirmed by a discriminating run (L31) and pinned by an equivalence test that fails on the pre-fix library and passes after (L33). In the library of record the statement "D&S is inert on surface elements" is therefore **no longer true**; every ASM result in Section 2 is from the fixed library, and any older ASM number must be treated as obsolete.
- **Chordwise shape.** Added 2026-11-14/17 as an opt-in (§1.6.4); the production ASM remains the uniform split.

## A.4 Levers examined and not adopted

`model-improvements-register.md` lists every candidate with its status. Relevant to Section 1: the Shen tip constants (rejected); refitting them (not done: one rotor cannot separate a fitted coefficient from the other choices of the definition); tip-width refinement and effective-velocity or ring sampling (not triggered: halving $\epsilon$ did not move the tip loading); the filtered lifting line of [MartinezTossas2019] (no-go; offline estimate of the effect below the threshold; the generalisation to arbitrary chord is in [MartinezTossas2023]); the vortex-based smearing corrections [MeyerForsting2019] [Kleine2023] (their authors report no accuracy gain from the non-iterative form; not a lever); and the polar Reynolds consistency issue at the root (open candidate, not adopted). The ring-sampling variant was frozen in v1.1 but, for Phase VI, never run (every Phase VI run on disk used point sampling) and was removed from the definition in v1.2; an A/B test at the tip found no dependence of the tip loading on $\epsilon$ that would trigger it (register I4, I17). The integral and Lagrangian sampling approaches [Churchfield2017] [Xie2021] [Muscari2024] [Zormpa2024] are not implemented (register I4, I17).

## A.5 Implementation deviations from the cited formulations (to be fixed or quantified)

| item | what the code does | reference form | status |
| --- | --- | --- | --- |
| Glauert/Shen tip coordinate | $r^*=$ blade-arc fraction from the root (`rootDistance`) | $r/R$ ([Moriarty2005] Eq. 8) | equal only for $r_{hub}\to0$; affects only the discontinued Glauert-tip arm; effect not quantified |
| tip-loss factor target | multiplies $C_l$ only | SOWFA: $C_l$ and $C_d$ ([Mohammadi2024]); BEM: on induction | by design; not studied separately |
| drag Reynolds rescaling | active whenever a reference $Re$ is declared, even with `liftReCorrExp 0` (Phase VI declares $10^6$, IEA polars $3\times10^6$) | records speak of "no Reynolds correction" for the lift only | effect on the loads not quantified (factors in A.7) |
| D&S circulation smoothing | extra Gaussian filter of $\Gamma$ | none in [DagSorensen2020] | offline replay: does not explain the tip residual |
| D&S iteration | one lagged explicit pass | iterative per step for wings | offline replay: not a significant effect |
| $F_{Cl}$ vs $F_l$ | $F_{Cl}$ only | thesis: $F_l=1-(1-F_{Cl})(1-F_{\alpha_e})$ | by design, to avoid double counting with D&S |
| renderer default | `near_tip_correction` default off; committed case twins have it on | v1.4 record | a plain Phase VI render without `--near-tip-correction on` or `VARIANT=v1.4` is v1.3 (record follow-up) |
| $F_{Cl}$ table width | tabulated for $\sigma=c/4$ (a rectangular wing, 3-D kernel); production $\epsilon/c\approx1$–1.65 | thesis tables for $\sigma/c=0.25,0.5,1$ | see §1.5.3; at the two stations where $F_{Cl}$ matters most the six tables agree within 0.004; the application at $\epsilon/c>1$ is an extrapolation |

## A.6 Full formulation comparison (ALM, ASM, AeroDyn BEM, OLAF, SOWFA)

The body (Table 1.9) reduces this table to eight rows and merges ALM and ASM; the rows "cost" and "coupling" are given here only.

| aspect | turbinesFoam ALM (production definition) | turbinesFoam ASM | AeroDyn BEM | OLAF | SOWFA ALM |
| --- | --- | --- | --- | --- | --- |
| **flow representation** | resolved CFD velocity, body force in momentum eq. | same | annulus momentum balance (no flow field) | potential flow of vortex filaments | resolved CFD, body force |
| **velocity sampling** | point at the element (cell-point interpolation), span component removed | mean over $N=5$ chord strips | local inflow plus induction $a,a'$ from momentum balance at each annulus | velocity at lifting-line control points induced by all vorticity | point at the element ([Jha2014]); other methods in later work ([Churchfield2017], [Muscari2024]) |
| **angle of attack** | from sampled $\mathbf{U}_{rel}$ against the chord line; D&S correction added to $\mathbf{U}$ | same, on chord-averaged velocity | from the converged inflow angle $\phi$ minus twist/pitch ([Ning2014] solves for $\phi$) | $\alpha=\arctan(\mathbf{v}\cdot\mathbf{N}/\mathbf{v}\cdot\mathbf{T})$ at the control point | from sampled velocity |
| **polar use** | linear in $\alpha$; drag $Re$-rescaled, lift not (production) | same | table, `AFTabMod`, interpolation order `InterpOrd` | same table, $C_l$-based circulation iteration | table lookup |
| **force distribution** | 3-D isotropic Gaussian, $\epsilon=\max(2m_f\sqrt[3]{V},c/4,C_dc/2)$ | $N$ Gaussians along the chord, $\epsilon=2m_f\sqrt[3]{V}$ | none: sectional loads at the node, annulus averaged | none: bound circulation on a line, regularisation $r_c$ ($\approx2\times$ spanwise spacing by default guideline) | 3-D Gaussian, $\epsilon$ constant or guideline |
| **tip loss** | none by factor: Dag–Sørensen restores mollified induction + $F_{Cl}$ (virtual camber); Glauert tip optional (off) | same | Prandtl $F$ (`TipLoss`) on the induced velocity | none: inherent in trailed vorticity; the regularisation core controls the tip load | optional Shen/Glauert factor on $C_l$ and $C_d$ ([Mohammadi2024]) |
| **root / hub** | Prandtl hub loss, AeroDyn form ($\mathrm{hubRadius}$) | same | Prandtl hub loss (`HubLoss`) | inherent | Glauert root analogue ([Mohammadi2024]) |
| **dynamic stall / unsteady airfoil** | Leishman–Beddoes variants available, **off** | same | `UA_Mod` 0-7 | `UA_Mod` (AeroDyn) | not covered by the library sources |
| **wake model** | none: wake is the CFD solution (URANS/LES, includes expansion, rotation, turbulence) | same | momentum theory + Glauert/Buhl high-induction correction ([Moriarty2005], [Ning2014]) + skew; Oye DBEMT | free vortex wake, no turbulence or shear unless added | the CFD solution (ABL LES) |
| **rotational / 3-D blade effects** | RA models available, off | same | (optional in AeroDyn via the polar) | via the polar | via the polar |
| **tower / nacelle** | tower ALM and nacelle surface available; off in Phase VI, tower in IEA | same | tower shadow (`TwrShadow`), tower and nacelle drag flags | tower potential flow | not covered by the library sources |
| **coupling** | preCICE (`precice-openfoam-adapter`, `rotorMotion`) to an external structural solver | same, chordwise load for shell models | OpenFAST modules (ElastoDyn/BeamDyn…) | AeroDyn module inside OpenFAST | coupled to FAST ([Yu2018]) |
| **cost** | full CFD | full CFD | minutes | hours | full CFD |

OpenFAST option table used for the Phase VI reference runs (`turbinesFoam/validation/phaseVI/openfast/README.md`): `UA_Mod 0`, `AFTabMod 1`, `BEM_Mod 2`, `TipLoss`/`HubLoss` True, `Wake_Mod` 1 or 3. The tip-model analysis cited in §1.7 is `tip-model-analysis.md` L10 (numbers in Section 2).

## A.7 Details moved out of the body

**Reynolds rescaling of the drag polar: worked factors.** With $f(Re)=(\ln Re-0.407)^{-2.64}$ the drag factor $f(Re)/f(Re_{ref})$ evaluates to 1.017 at $Re=0.92\times10^6$, 0.950 at $1.3\times10^6$ and 0.875 at $2\times10^6$ for the Phase VI declared $Re_{ref}=10^6$, and to 0.810 at $Re=10^7$ for the IEA polars declared at $3\times10^6$ (formula evaluation, not a run result). Whether the rescaling improves or worsens the loads has not been quantified; the lift-side effect is in `quantifyPolarReScaling.py`.

**Dag–Sørensen ingredients with code locations.** All inside `axialFlowTurbineALSource::calcTipCorrection`: circulation from the stored element state; width `epsilon 0` → element's own $\epsilon_e$; Gaussian smoothing of $\Gamma$ along the blade before differencing; helix pitch $r\tan\phi$, $n_{seg}=\text{wakeTurns}\cdot360/\text{step}=360$ segments and the sweep sign (fixed empirically against a test); axial-flow guard. The correction enters the inflow in `actuatorLineElement::calculateForce` through `inducedVelocityCorrection`. The offline replay of the solver correction with a switch for each deviation reproduces the solver's own diagnostic and shows that the code's deviations do not explain the tip residual (`tip-model-analysis.md` T7/L6, commit `fd3150d`).

**Chordwise-pressure opt-in: guards and sample shift.** The table holds $C_p^{upper}(x/c)$, $C_p^{lower}(x/c)$ per $\alpha$ (and per $Re$) from a 2-D viscous–inviscid solver and the airfoil coordinates, never from the Phase VI taps. Strip weights are the exact fractions of $\int\Delta C_p$ in each strip, interpolated linearly in $\alpha$ and $\ln Re$; the last strip carries the remainder so that the strips sum to the element force to round-off. Guards (angle of attack outside the table range or a gap larger than 1$^\circ$ between table rows, total $|\int\Delta C_p|<0.1$, non-finite values) fall back to the uniform split, counted by reason. An optional `sampleShift` moves the sampling points by $(x_c-\tfrac12)c$, with $x_c=\sum_k w_k(k+\tfrac12)/N$, because a deposited shape without the shift lowers the sampled angle of attack (the force centroid moves from $0.5c$ towards $0.3c$ while the sampling centroid stays at $0.5c$; `asm-chordwise-pressure.md` L12, L15–L17). The default is bitwise unchanged.

**Dag–Sørensen deviations from the paper.** See the table of §1.5.2 and A.5.
