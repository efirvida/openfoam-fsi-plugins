# Report-wide conventions for the T11 editorial revision (P1 of the referee review)

Binding for every writer of docs/validation-report/ (T11, and T12 translation). Source: odd/tasks/validation-report-referee.md
§2, §5 P1, M1, M10. When a convention cannot be applied, report it instead of inventing a local one.

## Structure and numbering
- Report sections: 1 Models (`01-models.md`), 2 Phase VI (`02-phasevi-validation.md`), 3 IEA (`03-iea-numerical.md`),
  4 Validity range and limitations and 5 Conclusions (`04-validity-and-conclusions.md`, written last by WR), front matter
  `README.md` (≤ 2 pages). Headings inside file 0N use N.x and N.x.y only (01 uses 1.x, not 0–8).
- Tables and figures numbered per section: Table 1.1, Fig. 2.3, Table 3.4; cross-references always "§2.4", "Table 2.1",
  "Fig. 3.2", "App. B.3" — never "section 02", "section 7 item 2", "by title".
- Each section opens with a short "Question and answer" paragraph (what this section asks, the one-sentence result) before any
  detail, and ends with a "Summary" of 3–6 bullets.
- Appendices, one file per owner: `appendix-a-models.md` (W01: model-version history v1.0–v1.4, implementation deviations,
  full formulation-comparison table), `appendix-b-phasevi.md` (W02: provenance and data, long tables, Phase VI version
  evolution and ablation, ASM opt-in deposition, extra Cp figures, ε study detail), `appendix-c-iea.md` (W03: provenance, data
  availability, full results and mesh tables, blade/polar tables, radius discussion), `appendix-d-glossary-reproduction.md` (WR:
  symbols, acronyms, run labels, generator commands, data roots). Appendix headings A.1, B.2, …

## What leaves the body (goes to the owner's appendix, "Provenance" subsection)
`odd/tasks/...` paths, log pointers `L<n>`, task IDs, commit hashes, library snapshot names, `file:line` code pointers, run
directory names, CHANGELOG line numbers, generator notes. In the body, a table or figure caption may end with "Provenance:
App. B.1" (one short mark). Source-file paths of generated tables move to the appendix (generator owners: emit the
`Source:` line in the appendix tables, or as "Provenance: App. X.y" in the body).

## Wording
- No "pre-registered". The ±10 % band is "the engineering acceptance criterion (±10 %)"; the 3 % ASM-vs-ALM bound is "the 3 %
  equivalence criterion set before the IEA ASM runs". State plainly that the production definition was chosen after comparing
  variants on the same Phase VI S and H data (M1) — consistency after an a-posteriori configuration choice, not a blind
  prediction; hold-outs: pitch sequences I/T/U/J, yaw, IEA.
- "validated" only in the form "agrees with the measurement within the acceptance criterion"; the solver claim is "assessed
  against", with its range.
- Independent load comparisons: power and thrust (torque = power/Ω, same relative error, reported once in a note).
- ASM: "implemented; equivalent to the ALM on Phase VI by construction; not yet distinguished from the ALM by any measurement"
  (M6).
- Chordwise Cp: "consistency of the element state with the measured pressure shape", never a validation of Cp (M7).

## Labels
- Phase VI flow regimes (by flow state, agreement stated separately): **attached** 5–7 m/s, **transitional** 8–10 m/s,
  **stalled** ≥ 13 m/s. Agreement words: "within criterion", "partly within criterion", "outside criterion".
- Model definition: **production definition** (v1.4: point sampling, Dag–Sørensen tip correction, near-tip F_Cl correction,
  Glauert root, …) — version labels v1.0–v1.4 only in Appendix A and in one short summary table in §1.
- IEA runs: **IEA configuration** = ring sampling (radius 3.3 ε ≈ 12.3 m, 16 points), Dag–Sørensen tip, no F_Cl, older library for the
  mesh series. Never "v1.3-class" and never "v1.4" for them (M9). The F_Cl IEA runs (T9, Slurm 11758817/11758818) are
  "IEA configuration + near-tip correction"; their results arrive later.
- Run names (`t19_alm`, `m3`, `asm_g`, `ra`, `asm_ds_pre`, `ctrl`, `ds_cont`, `M0..M3`, `L2`, `T19`) become descriptive labels
  in the body, e.g. "ALM, D&S tip, 20 rev", "ASM, Glauert tip", "mesh M2 (13.3 M cells)"; the label ↔ run-name map goes to
  App. C (IEA) / App. B (Phase VI) and the glossary.

## Quantities and symbols
- Power coefficient $C_P$, thrust $C_T$, torque $C_Q$ (not cp/cq in prose; code column names only inside appendix tables).
- Sectional coefficients $c_n$, $c_t$ (normal/tangential to chord) — never cn/Cn in prose; say once which frame.
- Per-revolution drift: $\delta_n = (C_{P,n} - C_{P,n-1})/C_{P,n-1}$ in %/rev at the last simulated revolution $n$; a level is
  "the mean of revolutions a–b" (never "plateau"); an extrapolated value is "asymptote (Aitken)" or "fit asymptote (rev 4)".
- Projection width $\varepsilon$: give one formula per element type, as implemented, with the production values of ε/c.
- Acronyms defined at first use in each section and in App. D: D&S (Dag–Sørensen), RA (rotational augmentation), URANS, TSR,
  BEM, FVW/OLAF, SOWFA, ALM, ASM, UAE, OSU.

## Generated content
Marker blocks `<!-- BEGIN table:NAME -->…<!-- END … -->` / `value:` are refreshed only by the generators
(`reportPhaseVI.py --update-section`, `report_iea.py --update-section`); never hand-edit inside them. A table moved to an
appendix keeps its markers there, and the generator must refresh the appendix file too (run `--update-section` once per file,
or extend the option to accept several files). Figures are changed in the generator, never as PNG edits. After the edits the
second generator run must be byte-identical.
