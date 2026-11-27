# turbinesFoam ALM and ASM as a horizontal-axis wind-turbine flow solver: validation report (draft)

**Status.** Draft of a validation report on the actuator line (ALM) and no-mesh actuator surface (ASM) models of `turbinesFoam`, in the production definition of §1.2 (Table 1.2). English is authoritative; a Spanish version is in [es/](es/README.md). Every number is generated from the run outputs by the generators of App. D.4 and is stated with its source section or table.

## Abstract

turbinesFoam represents a rotor in OpenFOAM by blade-element body forces: one Gaussian-smeared force per element (ALM) or the same force spread over five chordwise strips (ASM). We assess both against the NREL Phase VI wind-tunnel rotor and, code-to-code, against OpenFAST, OLAF and CCBlade on the IEA 3.4, 15 and 22 MW rotors. At 5–7 m/s power and thrust agree with the measurement within the ±<!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> % engineering criterion in <!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> of <!-- BEGIN value:phasevi/counts/independent_attached|d -->12<!-- END value:phasevi/counts/independent_attached|d --> independent comparisons; 8–10 m/s agrees only partly and stalled flow (≥ 13 m/s) does not. The configuration was chosen on the same data, so this is consistency after an a-posteriori choice, not a blind prediction, and it is conditional on a mesh and time-step study of the production definition, which does not exist (Table 4.1). On the three IEA rotors thrust is inside, or within a few percent of, the OLAF interval, while power is +<!-- BEGIN value:iea/multigeom/headline/alm_point/cp_top_min_pct|.1f -->15.0<!-- END value:iea/multigeom/headline/alm_point/cp_top_min_pct|.1f --> to +<!-- BEGIN value:iea/multigeom/headline/alm_point/cp_top_max_pct|.1f -->20.2<!-- END value:iea/multigeom/headline/alm_point/cp_top_max_pct|.1f --> % over its top with the production definition (point sampling) and +<!-- BEGIN value:iea/multigeom/headline/alm_ring/cp_top_min_pct|.1f -->5.9<!-- END value:iea/multigeom/headline/alm_ring/cp_top_min_pct|.1f --> to +<!-- BEGIN value:iea/multigeom/headline/alm_ring/cp_top_max_pct|.1f -->7.5<!-- END value:iea/multigeom/headline/alm_ring/cp_top_max_pct|.1f --> % with ring sampling. The ASM equals the ALM on Phase VI by construction and breaches the <!-- BEGIN value:overview/asm_breach/criterion_pct|.0f -->3<!-- END value:overview/asm_breach/criterion_pct|.0f --> % equivalence criterion against the point-sampling ALM at <!-- BEGIN value:overview/asm_breach/point_rotors -->3.4 MW<!-- END value:overview/asm_breach/point_rotors --> and against the ring-sampling ALM at <!-- BEGIN value:overview/asm_breach/ring_rotors -->3.4 MW, 15 MW, 22 MW<!-- END value:overview/asm_breach/ring_rotors -->, so it is not supported as a replacement for the ALM (Table 4.1). Section 4 turns the evidence into a viability assessment: which uses are supported, how large the errors are against the criterion, what a run costs, what can be reproduced and what a publication would still need.

## Structure and reading guide

| part | content |
|---|---|
| [01-models.md](01-models.md) (§1) | physics of the ALM and ASM, tip and root treatment, production configuration, comparison with AeroDyn BEM, OLAF and SOWFA; no results |
| [02-phasevi-validation.md](02-phasevi-validation.md) (§2) | NREL Phase VI, sequences S and H: criterion, experimental uncertainty, set-up, loads, spanwise loads, BEM context, sensitivity, validity |
| [03-iea-numerical.md](03-iea-numerical.md) (§3) | IEA 3.4, 15 and 22 MW against OpenFAST BEM/OLAF, CCBlade and WISDEM: configuration, numerical screening, rotor and spanwise results, three-rotor runs (§3.7) |
| [04-validity-and-conclusions.md](04-validity-and-conclusions.md) (§4, §5) | viability for scientific production: intended uses, evidence, error budget, cost, reproducibility, limitations, publication routes, open items; conclusions |
| appendices [A](appendix-a-models.md) models, [B](appendix-b-phasevi.md) Phase VI, [C](appendix-c-iea.md) IEA, [D](appendix-d-glossary-reproduction.md) glossary and reproduction | provenance, data, long tables, version history, symbols and acronyms, generator commands |
| [references.md](references.md) | bibliography |

Read this page and §4.1 (Table 4.1) for the result, §1.2 for the configuration, then the section of interest. Each section opens with a question and answer and ends with a summary. Phase VI is the comparison with measurements. The IEA comparison is code-to-code, on polars shared with the references: it verifies the implementation chain, not the polar physics (§3.1).

## Validity at a glance

"Within criterion" means |simulation − experiment| / experiment ≤ <!-- BEGIN value:overview/criterion_pct|.0f -->10<!-- END value:overview/criterion_pct|.0f --> % (§2.1); it is an engineering criterion, not an experimental uncertainty. The full verdict by use is Table 4.1; the numbers behind it are Tables 4.2 and 4.3.

<!-- BEGIN table:regime_summary -->
**Validity at a glance (details in Table 4.1)**

| regime and quantity | result | reading | verdict |
|---|---|---|---|
| Phase VI, attached, 5 to 7 m/s | power 6 of 6, thrust 6 of 6 within the criterion | mean power error -3.7 %, mean thrust error -2.2 % | within |
| Phase VI, transitional, 8 to 10 m/s | power 3 of 6, thrust 4 of 6 within the criterion | mean power error -9.7 %, mean thrust error -7.4 % | partly within |
| Phase VI, stalled, 13 to 25 m/s | power 0 of 4, thrust 0 of 4 within the criterion | mean power error -62.4 %, mean thrust error -20.5 % | outside |
| IEA 3.4, 15, 22 MW, power, ALM point sampling (production) | 15.0 to 20.2 % over the top of the OLAF interval | code-to-code; one mesh per rotor | above |
| IEA 3.4, 15, 22 MW, power, ALM ring sampling | 5.9 to 7.5 % over the top of the OLAF interval | code-to-code; one mesh per rotor | above |
| IEA 3.4, 15, 22 MW, power, ASM (any sampling) | 12.9 to 15.4 % over the top of the OLAF interval | code-to-code; one mesh per rotor | above |

*Source: `figures/overview/regime_summary.csv`.*
<!-- END table:regime_summary -->

## What this report does not show

- **A blind prediction.** The configuration was chosen after comparing variants on Phase VI sequences S and H (§2.1).
- **Mesh or time-step convergence of the production definition**, on Phase VI or on the IEA rotors (§4.3, Table 4.5).
- **Evidence on the wake, off-design inflow or a flexible blade**: the cases are steady, uniform, aligned and fluid-only (Table 4.1).
- **A diagnosis of the stall and root deficits, or of the large-rotor power excess** (§4.6).
- **Run outputs**: the generators read data outside the repository, and some datasets were lost (§4.5).

The full list of open items, in the order of their effect, is §4.8.

## Reproduction

Generator commands (Phase VI, IEA, overview), the reference checker, tests, run labels and data roots: App. D.3–D.5. The generators are idempotent and read-only on the untracked run data.
