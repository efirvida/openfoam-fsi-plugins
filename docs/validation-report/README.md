# turbinesFoam ALM and ASM as a horizontal-axis wind-turbine flow solver: validation report (draft)

**Status.** Draft for the thesis advisor, base of a later publication-gap analysis. Models: actuator line (ALM) and no-mesh actuator surface (ASM) of `turbinesFoam`, production definition (§1.2, Table 1.2). Written in English; every number below is quoted from a section (§ or Table in brackets) and traces to the generated tables or `figures/iea/summary.json`.

## Abstract

turbinesFoam represents a rotor in OpenFOAM by blade-element body forces: one Gaussian-smeared force per element (ALM) or the same force spread over five chordwise strips (ASM). We assess both against the NREL Phase VI wind-tunnel rotor and, code-to-code, against OpenFAST, OLAF and CCBlade on the IEA 15 MW rotor. At 5–7 m/s power and thrust agree with the measurement within the ±10 % engineering criterion (12 of 12 independent comparisons); 8–10 m/s agrees only partly, and stalled flow (≥ 13 m/s) does not. The configuration was chosen on the same data, so this is consistency after an a-posteriori choice, not a blind prediction. On the IEA 15 MW rotor thrust and normal load agree with OLAF, power lies 6 % above the OLAF interval, and the ASM is 7 % above the ALM. The production definition run on the IEA 3.4, 15 and 22 MW rotors (ALM and ASM, ring and point velocity sampling) reproduces the same pattern across geometries: thrust inside or within a few percent of the OLAF interval, power 6 to 8 % above its top with ring sampling and 15 to 23 % above with the Phase VI point sampling (15 and 22 MW). One of the twelve cases is pending.

## Structure and reading guide

| part | content |
|---|---|
| [01-models.md](01-models.md) (§1) | physics of the ALM and ASM, tip and root treatment, production configuration, comparison with AeroDyn BEM, OLAF and SOWFA; no results |
| [02-phasevi-validation.md](02-phasevi-validation.md) (§2) | NREL Phase VI, sequences S and H: criterion, set-up, loads, spanwise and chordwise loads, BEM context, sensitivity, validity |
| [03-iea-numerical.md](03-iea-numerical.md) (§3) | IEA 15 MW, 22 MW and 3.4 MW against OpenFAST BEM/OLAF, CCBlade and WISDEM: configuration, numerical screening, rotor and spanwise results, and the multi-geometry check with the production definition (§3.7.2) |
| [04-validity-and-conclusions.md](04-validity-and-conclusions.md) (§4, §5) | validity range, limitations, open items, conclusions |
| appendices [A](appendix-a-models.md) models, [B](appendix-b-phasevi.md) Phase VI, [C](appendix-c-iea.md) IEA, [D](appendix-d-glossary-reproduction.md) glossary and reproduction | provenance, data, long tables, version history, symbols and acronyms, generator commands |
| [references.md](references.md), [reference-audit.md](reference-audit.md) | reader bibliography; internal audit of the sources |

Read §4.1 (Table 4.1) first for the result, §1.2 for the configuration, then the section of interest. Each section opens with a question and answer and ends with a summary. Phase VI is the comparison with measurements; the IEA comparison is code-to-code, on polars shared with the references, and verifies the implementation chain, not the polar physics (§3.1). The IEA runs of §3.2–§3.6 are in the *IEA configuration* (ring sampling, no near-tip correction); §3.7.2 runs the production definition on three IEA rotors (§3.2.3, Table 3.2).

## Validity at a glance

"Within criterion" means |simulation − experiment|/experiment ≤ 10 % (§2.1); it is an engineering criterion, not an experimental uncertainty.

| regime / quantity | result | confidence and limitation | source |
|---|---|---|---|
| Phase VI attached, 5–7 m/s: power, thrust | within criterion in 12 of 12 independent comparisons; mean power error −3.7 %, mean thrust error −2.2 % | moderate: configuration chosen on S and H, no experimental uncertainty, one mesh | §2.4.2, Tables 2.8, 2.9 |
| Phase VI transitional, 8–10 m/s | power 3 of 6, thrust 4 of 6 within criterion | partial; inboard $c_n$ under-loaded | §2.4.2, Table 2.8 |
| Phase VI stalled, 13–25 m/s | power −30.6 to −85.8 %, thrust −11.0 to −27.4 %; 0 of 4 within criterion | outside; cause not isolated | §2.4.2, Table 2.12 |
| Phase VI $c_n$ along the span, 5–10 m/s | r/R 0.80 and 0.95 within criterion in 12 of 12 cases each; r/R 0.30 in 1 of 12 | outer span usable, root not | Table 2.8 |
| Phase VI chordwise $C_p$ | RMS $\Delta C_p$ 0.21 / 0.14 (upper / lower) for $\alpha\le14^\circ$ | consistency check of the element state, not a validation of pressure | §2.6, Table 2.13 |
| ASM against ALM, Phase VI | ≤ 0.46 pp in loads | equivalent by construction; no measurement distinguishes them | §2.4.3, Table 2.10 |
| IEA 15 MW thrust and normal load | $C_T$ 0.8234 inside the OLAF interval (0.8135–0.9008); $c_n$ +1.4 %, angle of attack +0.15° (r/R 0.3–0.9) | code-to-code; IEA configuration | §3.4, §3.5, Table 3.7 |
| IEA 15 MW power | $C_P$ 0.5637: +6.1 % over the top and +11.3 % over the bottom of the OLAF interval (0.5063–0.5312); +4.4 % with a tilt allowance | above the reference range; 91 % of the excess at r/R ≥ 0.7, tangential | §3.4, §3.5, Tables 3.7, 3.10 |
| IEA 15 MW, ASM against ALM | $C_P$ +7.61 % (D&S tip), +7.05 % (Glauert tip); the 3 % equivalence criterion is not met | no finer-mesh ASM run | §3.6, Table 3.8 |
| IEA 22 MW, IEA configuration | ALM $C_P$ +8.9 % over OLAF | illustrative only: one mesh, one run | §3.7.1, Table 3.11 |
| IEA 3.4, 15, 22 MW, production definition: thrust | ALM ring: $C_T$ +0.4 to +1.8 % (3.4 MW), −8.8 to +1.0 % (15 MW), −0.8 to +0.8 % (22 MW) against the OLAF interval | code-to-code; one mesh and one time-step rule per rotor; 11 of 12 cases complete | §3.7.2, Table 3.12 |
| IEA 3.4, 15, 22 MW, production definition: power | ALM ring $C_P$ +7.5, +5.9, +7.0 % over the top of the OLAF interval; point sampling +16.9 % (15 MW), +15.0 % (22 MW); ASM +7.3, +7.6, +5.5 % over the ring ALM, −2.5 and −1.8 % against the point ALM (the ASM ignores the sampling setting) | above the references on every rotor and setting; no element output | §3.7.2, Tables 3.12, 3.13 |

Full table with the validity statement: §4.1, Table 4.1.

## Limitations (grouped; detail in §4.2)

- **Formulation.** Stall and the root station are not reproduced (rotational augmentation off); the near-tip correction is an extrapolation at $\epsilon/c\approx0.9$–1.65 and costs 2–3 pp of power; the ASM carries no chordwise pressure of its own (§4.2.1).
- **Numerics.** One Phase VI mesh and time step; the projection-width study (power error moves 7.6 pp) is early and unconverged; the IEA mesh and time-step evidence is a revolution-4 screening, with a drift of −0.071 %/rev at revolution 20, and the three-rotor runs have one mesh and one time-step rule per rotor (§4.2.2, §3.3, §3.7.2).
- **Evidence and references.** Consistency after an a-posteriori choice on non-independent S and H; no quantified experimental uncertainty (S and H differ by up to 5.0 % in power); tunnel blockage not simulated; no positioning against published Phase VI computations; the OLAF reference does not close ($C_P$ 0.5312, 0.5165, 0.5063 depending on the definition) (§4.2.3).
- **Data and provenance.** Time histories and several run sets were lost to disk cleanups and are not substituted; the OLAF reference store was corrected (§4.2.4, App. B.2, C.2, C.7).

## Open items

Eleven items are merged in §4.4. First: the 3.4 MW ALM case with point sampling, the one of the twelve production-definition cases on the IEA 3.4, 15 and 22 MW rotors that has not finished (§3.7.2); its row fills on regeneration. Then a mesh and time-step study of the production definition on Phase VI (§2.8.1), the experimental uncertainty and tunnel effect (§2.2.3), and like-for-like IEA references (§3.10).

## Reproduction

Generator commands (Phase VI, and IEA with its two `--update-section` files), tests, run labels and data roots: App. D.3–D.5. Both generators are idempotent and read-only on the untracked run data.
