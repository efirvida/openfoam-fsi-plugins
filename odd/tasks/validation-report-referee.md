# Referee and editor review of the validation-report draft (T10 / S8)

Produced 2026-11-24 by a read-only reviewer (gentle-ai-verify) acting as journal referee/editor, on the draft at commit 6ebfa71
(before T8's §3.3.5 change). Line numbers refer to that draft. This file is the input of T11 (odd/tasks/validation-report.md).
Every number is quoted from the draft, not recomputed.

## 1. Editor's summary

**What the work claims.** turbinesFoam ALM and ASM, model v1.4, is a valid HAWT flow solver within a measured range. Phase VI is
the physical validation: 5–7 m/s inside ±10 % in all 18 load comparisons, 8–10 m/s partial, above 10 m/s the solver fails.
IEA-15 and IEA-22 are code-to-code: thrust, α and c_n agree with OLAF; cp lies 6 % above the reported OLAF value and above the
whole reference range. The report is the base for a later publication-gap analysis.

**Does the draft convey this?** Content honest and unusually complete (negative findings, lost data, provenance stated). The
reader cannot easily follow it:
- The story is buried under repository bookkeeping: task IDs and `L<n>` log entries (~91 in 03), `odd/tasks/*.md` paths (30 in
  01), version labels v1.0–v1.4 (73 in 02), `file:line` code pointers (35 in 01), run names (`t19_alm`, `m3`, `asm_g`, `ra`,
  `asm_ds_pre`, `ctrl`, `ds_cont`, "M3 snappy L2 (dt arm)") and a commit hash.
- Terminology and numbering shift between sections: "validated/partial/stall" vs "attached/transition", "plateau" vs
  "asymptote", three definitions of drift.
- The headline word "validated" is stronger than the evidence design allows (M1–M3).

**Recommendation: major revision.** Nothing needs re-running for the advisor draft. Reframe "validated" as "assessed against,
with a stated model-selection history"; add the missing context (M4–M8); move provenance out of the body; fix the
inconsistencies of §3 and §4.

## 2. Structure and readability

**Narrative not signposted.** The line models → Phase VI → IEA code-to-code → validity range appears only in the README
Structure table. 01 opens by saying it contains no results; 02 and 03 open with a generator note, not a question. The reader
needs a one-page "what was done, in what order, what is the result" before any detail.

**Where a reader gets lost**
- Task IDs and log pointers: 01:28 ("`evidence:` pointers are `odd/tasks/*.md` log entries (`L<n>`)"), 02:203, 02:229
  (`phasevi-20rev-matrix.md L4, L6, L9, L11`), ~91 `L<n>` in 03.
- Version archaeology in the body: v1.0–v1.4 history in 01 §5.1 (01:435–467), again in 02 §2.8 (02:829–837, duplicate table),
  again in README bullets. The v1.2-base ablation (02:927–975) is a different model from the one validated.
- Run names: 03 tables "Rotor-level results" and "Mesh screening" use `M0..M3`, `L2`, `T19`, `asm_g`, `ra`; Fig06 x-axis too.
  README never explains `L2`, `M4`, `T19`.
- Commit hash and paths in the body: 01:456 (`3ed889b`); 02:201 (`lib-m20-c542af8`); 01:447 CHANGELOG line numbers ("(line
  351)", "(line 654)"); run directories 02:638, 02:765; `actuatorLineElement.C:1163` in the 01:21 notation table.
- Undefined or late-defined symbols: 01 uses D&S, RA, OSU, URANS, m_f; "r3 criteria" (02:127); 02 uses TSR, ROTPOW, LSSTQCOR,
  EAEROTH; 03 uses cp, C_T, C_Q, `cd`/`ct` module column names, RtFldCp, UA_Mod 3, "ctrl". Notation partly in 01 only. 02 mixes
  `c_n`, `cn`, `Cn`.
- Section numbering collides: 01 numbers its own sections 0–8 while the report sections are 01/02/03 ("Section 2.7.2" is
  01-§2.7.2 but report section 2 is Phase VI). "Section 7 item 2", "section 5", "section 02" ambiguous. 01:285 says "(section 8)"
  but 01 §8 is the Summary; content is 01 §7 item 1. README cites "02, 2.1, Table 2.1"; 03 uses `§3.x` and "by title".
- Tables too dense: Table 2.3 (`table_error_stats`, ~65 rows, 02:325–400); Table 2.1 (18 columns); 01 §5.1 version table (8
  columns, long cells); 01 §6.2 comparison table; README "Summary of the evidence" rows with 4–6 numbers plus a multi-pointer
  source column.
- Figures without a takeaway: captions say what is plotted and the source file, not what to see (Figs 2.5, 2.6, 2.8, 2.9,
  2.18, 2.19). Fig 2.1 and 2.2 same content. Figs 2.11–2.15 five near-identical panels. Fig06 truncates y at 0.40/0.65,
  exaggerating 6–22 % differences.
- **Fig 2.1 contradicts the text**: title "green: validated range ≤ 10 m/s", but §2.9.1 and the abstract say 8–10 m/s partial,
  only 5–7 m/s validated.

**Proposed target outline**
- 0. Front matter (README, ≤2 pages): one-paragraph claim; one "validity at a glance" table (regime / quantity / result /
  confidence / limitation); evidence in five bullets; pointers to sections. Long Summary and Limitations move to 4 and 5.
- 1. Models (01): 1.1 notation and glossary (front); 1.2 common framework; 1.3 ALM (sampling, projection, ε); 1.4 tip and root
  treatment; 1.5 ASM; 1.6 production configuration (the §4 table, kept); 1.7 comparison with AeroDyn BEM, OLAF, SOWFA (Table 6.2
  reduced to 8–10 rows, rest in appendix); 1.8 limitations. Version history to Appendix A.
- 2. Phase VI (02): 2.1 question and acceptance criteria (±10 % rationale and origin); 2.2 experiment (rotor, sequences,
  channels, uncertainty); 2.3 numerical set-up (mesh, Δt, BCs, averaging, convergence); 2.4 integrated loads (Fig 2.1 and one
  error table); 2.5 spanwise loads; 2.6 chordwise Cp (a consistency check, M7); 2.7 code-to-code context (BEM); 2.8 sensitivity
  and model-selection history (short); 2.9 diagnostics (root flap, probe α); 2.10 validity range.
- 3. IEA code-to-code (03): 3.1 purpose and what "validated" can mean; 3.2 case and reference set-up (operating point,
  differences: tilt, tower, UA, normalisation); 3.3 numerical verification; 3.4 rotor-level results; 3.5 spanwise; 3.6 ASM vs
  ALM; 3.7 IEA-22; 3.8 interpretation; 3.9 validity; 3.10 publication gaps.
- 4. Validity range and limitations (new, short): one table by regime and quantity; absorbs README Validity/Limitations.
- 5. Conclusions.
- Appendices: A model-version history (v1.0–v1.4, v1.2 ablation 02:927–975, ASM history 01:454–467); B provenance and
  reproduction (generator commands, data roots, manifest, lost data, task/log pointers); C long tables (error stats, version
  tables, all Cp metrics); D symbols and acronyms; E implementation deviations (01 §7.1, "to be fixed or quantified");
  F bibliography audit metadata (`Library:`, `Registry:`, `Checked:`, `Cited in:` are internal).

**Move out of the body:** every `odd/tasks/...` pointer, `L<n>`, `code:` pointer, commit hash, run directory and `Source:` path;
replace by one "Provenance: Appendix B" mark per table. 03 run names become descriptive labels ("ALM, Dag-Sørensen tip, 20 rev").

## 3. Scientific major comments

**M1. "Validated" with a pre-registered band is not what the history shows.** The ±10 % band is called "pre-registered"
(README:18, :81, :140; 02:21, :127), never cited; the ASM-vs-ALM 3 % bound too. The definition was iterated v1.0 → v1.4 against
the same S and H data: v1.2 pressure-drag polar adopted "because it gave the best H 7 m/s power" (01 §5.1); the 3° pitch fix,
polar change, D&S tip and F_Cl were each introduced after reading their effect on S5–S10 and H7. F_Cl "not fitted" is true of
its coefficients, but its adoption was motivated by the tip c_n over-load in this data set (02:919–923). Say plainly: consistency
with measurements after an a-posteriori configuration choice; S and H not independent (same rotor, same tunnel); state what was
not tuned and what a hold-out would be (pitch sequences I/T/U/J, yaw, IEA).

**M2. "18 of 18" is inflated.** dP = dQ by construction (02:296, `Q = P/Ω`; Tables 2.1, 2.3 identical to the digit): 12
independent comparisons per model (P and T × 3 speeds × 2 sequences). ALM and ASM not independent (≤0.46 pp apart, M6). S and H
differ in the experiment by up to 5.0 % in power (02:60–70), half the band, used as if it were experimental uncertainty. Restate
as 12 independent load comparisons, ±10 % as an engineering criterion; give an actual experimental uncertainty (Hand et al.
give one; 02:128 says not retained).

**M3. Causal reading of the stall failure not supported by Table 2.6.** 02:496–504, README:131–135 and Conclusion 2 say the
deficit is "consistent with a limitation of the 2D-polar formulation … which the BEM shares". In the same table ALM is worse
than BEM at 13 m/s (−30.6 vs −19.8 %), 15 (−68.3 vs −46.6), 20 (−85.8 vs −67.3), 25 (−64.8 vs −37.9): an 11–20 pp deficit BEM
does not have, not isolated (tip F_Cl fixed factor 02:921, −3.5 to −14 pp in stall; root; sampling/ε; URANS stall; missing
rotational augmentation). 8–10 m/s power also worse than BEM (−10.8/−15.5/−6.1 vs −9.0/−11.3/−1.7 %): "comparable with the BEM"
holds only at 5–7 m/s. The BEM uses v1.3 inputs (tip-pitch geometry, Glauert tip on, no F_Cl); say so next to the table.

**M4. Numerical resolution thin for a "valid solver" claim.** Phase VI: one mesh (D/32, h = 0.314 m), one Δt (1 ms), chord
1.2–2.3 cells. ε = 2h = 0.63 m is 1.65 × tip chord (0.381 m) and 0.89 × root chord: ε/c ≳ 1 along the blade; the ε/c ≥ 0.25
guideline (01:214) is a lower bound only. F_Cl is the Trigaux table for σ = c/4 (01:268); the run's mollification is 4–6 times
larger — discuss applicability. The only ε study (Table 2.5) is on an early definition, 4 revolutions, not converged, and power
changes 7.6 pp between eps/h 1 and 8 — as large as the effects interpreted (2–3 pp version differences): flag as the main
uncertainty. Averaging window: revs 4–12 → 12–20 changes S5 power −1.7 pp and four cases −1.0 to −1.7 pp (02:196–229);
criterion "per-revolution spread < 1 %" vs 0.3 % in IEA (whose L2 run still drifts −0.07 %/rev at rev 20); argue why 1 %
suffices and say where the 12–20 choice is made that histories were lost (02:1073). 02 gives no inlet turbulence intensity or
length scale, BCs, schemes, nOuter/nCorr, ground/wall treatment, tower treatment; 03 has a solver row only (03:130). Add a
one-table numerical set-up in each section.

**M5. IEA numerical verification weaker than its summary (README:80, 03 §3.4, §3.9).** "Mesh remainder +0.14 %" and "p = 2.81"
come from a 3-parameter fit to 4 points (1 dof) at revolution 4 (drift −3 %/rev, cp 0.578–0.60); cp∞ = 0.5770 is the rev-4
asymptote, 2.8 % above the production value 0.5637 and the Aitken 0.5613 — different quantities, do not quote together. Meshes
2.4, 6.5, 13.3, 3.4 M cells; M0–M2 uniform, M3 snappy: not one family; Δt tied to h so p is a coupled space-time exponent
(03:215). Series ran with Glauert tip and an older library while the headline arm is D&S. "Plateau" for revs 19–20 (Table 3.5)
is a misnomer (0.3–0.4 % above the asymptote): use "mean of revs 19–20". L3 and dt/2 on it never run (03:47).

**M6. ASM claims.** ALM = ASM on Phase VI is expected from the formulation (02:437): five sub-grid strips (0.24–0.45 h)
deposited at the same sampled velocity. Not a validation of the ASM (Conclusion 3 "validated drop-in replacement"). On IEA-15
ASM is +7 % in power vs ALM. Abstract should read "implemented, equivalent on Phase VI by construction, not yet distinguished
from the ALM by any measurement".

**M7. Chordwise Cp is a re-expression of c_n.** 02:627–633: reconstructed from the S809 XFOIL table at ALM α scaled to ALM c_n;
agreement = (c_n error) × (2D table fidelity). Title it "Consistency of the element state with the measured pressure shape"; keep
"54 of 60 stations" out of the headline validity statement (README:67, 02:1031). ALM α is 1.4–8.9° below the probe angle
(02:822), dismissed as upwash: needs an upwash-corrected probe angle or the caveat in the abstract.

**M8. Experimental context thin (02 §2.2).** Blockage 8.9 % "not simulated" (02:1020): give the direction of the effect or make
a tunnel simulation a publication item. Nothing on measurement uncertainty, record-to-record scatter (30 s records), unsteadiness
and hysteresis in stall; the deep-stall comparison is a time-mean of unsteady separated flow vs URANS with no dynamic-stall
model. Positioning missing: no comparison with published Phase VI CFD/ALM results or the NREL blind comparison (Simms 2001 is
missing from the library); without it nobody can judge whether −3.7 % mean power error at 5–7 m/s is good.

**M9. Comparison fairness vs OpenFAST/OLAF (03).** References: 6° shaft tilt, tower influence, `UA_Mod 3`; CFD: no tilt,
quasi-steady polars, tower as actuator line. The cos³ allowance (+6.1 % → +4.4 %) is first-order (03:609) and also affects C_T,
α and spanwise loads, quoted untilted. **IEA runs use ring sampling (3.3 m, 16 points) while the Model Definition and 01 say
point sampling**; README calls them "v1.3-class" (README:48, :96) but v1.3 is point sampling: they are v1.2/v1.3 hybrids (ring,
D&S, no F_Cl). The 03 title ("model v1.4 line") and validity statement must say so — the largest labelling problem. BEM row
(03:182) is at 10.59 m/s / 7.56 rpm, not 10.659 / 7.518: different operating point mixed into "+14.8 %/+22 %"; say so in Fig06 and
the table or re-run. The reference does not close: RtFldCp 0.5312, shaft-based 0.5165, force-integrated 0.5063; C_T 0.8288
reported vs 0.9008 from shaft loads (README:149–152); "C_T inside the spread (0.7718–0.8288)" depends on the choice. Show the
reference as an interval with provenance; "+6.1 %" is the most favourable (+11.3 % vs force-integrated OLAF). State OLAF
discretisation sensitivity (regularisation, 524 panels, dt 0.005 s, one run).

**M10. Consistency of numbers and statistics.**
- Drift: README:80 and 03:310 give −0.065 to −0.077 %/rev "at revolution 20"; 03:325 gives −0.084 to −0.101 (mean of revs
  19–20); 03 §3.9 "−0.08 to −0.10 (mean of last four)". Define once.
- Reynolds rescaling: 02:140 "no Reynolds-number rescaling" vs 01:546 drag Re rescaling active whenever a reference Re is declared.
- Regime labels for 8–10 m/s: "transition" (Table 2.1), "partial" (Table 2.24, 02:981), "stall onset" (02:1014).
- README:131: the −73.6 % BEM maximum belongs to 18 m/s, not a matrix point.
- ε definitions: `eps = 2 cbrt(V) meshFactor` (02:147) vs 03 ASM "`4 V^(1/3)` branch" (03:139) vs 01 Table 4 "2 m_f V^(1/3)":
  one definition per element type.
- Averaging: Phase VI 8 revolutions, IEA last 2 — say why.

## 4. Minor comments

**README.md**
- :4 "the CFD side of the AeroElast project" and :7–10 process notes → reproducibility appendix.
- :16–28 abstract has 12 sentences, ~15 numbers → 120–150 words, no pointers.
- :18, :81, :140 "pre-registered" (M1). :48, :96 "v1.3-class" (M9). :80 drift (M10).
- :58–82 summary tables: source column as long as the finding; use "02, Table 2.1" only.
- :91–99 validity range quotes 03 sentences; cite once in the validity table.
- :112–175 17 limitations mixing findings, data loss and process; group into physics, numerics, reference quality,
  data/provenance.
- :178–184 open items repeat 03 §3.10; keep one list.
- :210–252 reproduction: data-location table, in the appendix.

**01-models.md**
- :1–8 blockquote citing specs and odd paths: remove. :9–30 define "production" in one sentence; date/record to appendix.
- :21 `code: actuatorLineElement.C:1163` in the notation table: drop. :28 "Evidence convention": internal.
- :46–113 add a one-paragraph physical picture of body-force forcing.
- :127–147 §2.2 point sampling: caveat that IEA runs use ring sampling.
- :202–222 §2.6: state ε/c ≈ 1–1.65 on production meshes (M4).
- :268–285 §2.7.3: σ = c/4 vs ε mismatch (M4); "(section 8)" at :285 wrong.
- :411–433 §4 table is the best table; move near the top, add an "IEA runs" column instead of :431–433.
- :435–467 version history → Appendix A. :456 remove commit hash and L27/L31/L33.
- :488–505 Table 6.2: drop "cost" and "coupling" rows; ≤8 rows or two tables.
- :546 vs 02:140 (M10). :554–565 references stub duplicates references.md.

**02-phasevi-validation.md**
- :1–9 generator blockquote → appendix. :11–25 claim paragraph: add the 12-comparison correction (M2).
- :90–120 add experimental uncertainty or say unavailable (M8). :121–130 explain "r3 criteria" and the origin of 10 %.
- :131–154 numerics table (M4); :140 Re rescaling (M10). :196–229 give the averaging-window convergence argument here.
- :233–262 Table 2.1 (18 columns): split P (note dQ = dP) and T, or P and T only. :296 Q = P/Ω once, in a note.
- Fig 2.1: re-title green band "5–7 m/s attached" (says ≤ 10 m/s). :268–273 Figs 2.2/2.3 repeat 2.1: keep one error plot.
- :325–400 Table 2.3: keep ALM S+H 5–7, 8–10, stall; ASM rows → appendix.
- :437–462 Table 2.5 / Fig 2.4 (ε sensitivity): promote to M4 with the version and 4-rev caveat.
- :496–504 BEM paragraph (M3).
- :538–598 Tables 2.7/2.8, Figs 2.5–2.9: one takeaway sentence per figure.
- :562–565 c_t shown for completeness; title "c_n and c_t" over-promises.
- :623–732 Cp section (M7); Figs 2.11–2.15 keep two (S7 attached, S10 failing), others → appendix.
- :732–778 ASM opt-in deposition → appendix; remove `odd/tasks/asm-chordwise-pressure.md L10/L15/L17`.
- :780–825 root flap and probe angle: two paragraphs and one table.
- :827–975 version evolution and ablation → Appendix A; body keeps one sentence and one table ("v1.2 → v1.3 removed the
  pitch-reference defect; v1.3 → v1.4 reduces the tip over-load at a cost of 2–3 pp power").
- :977–1032 validity: keep; "Limits with numbers" → one row per limit and evidence for/against.
- :1046–1078 provenance → appendix.

**03-iea-numerical.md**
- :3 generator note and :13–47 data used/lost → appendix. :5–11 add (from :613) what the comparison can/cannot show when
  references share polars.
- :51–72 radius discussion: one sentence and the value used. :74–121 one table of selected stations.
- :124–140 add an "IEA vs Phase VI configuration" table (sampling, tip, F_Cl, root, ε, Δt rule) (M9).
- :215–247 mesh series: rev-4 caveat, topology note; label "screening" not "convergence" (M5).
- :267, :310 plateau/drift definitions (M10).
- :317–333 results table (10 rows, 13 columns, run names): keep ALM D&S, ASM D&S, ALM Glauert, ASM Glauert; rest → appendix.
- :335 Fig06: truncated axes, jargon labels, BEM at a different point (M9); show cp relative to the reference range as a band.
- :397–402 observations 1–6 are the findings: lead the section with them.
- :419–500 spanwise: one figure and two numbers per band.
- :503–527 ASM over ALM: "no finer-mesh ASM run" in the first sentence.
- :563–602 IEA-22: single mesh, single run, no Δt study: "illustrative only" in the title.
- :604–614 interpretation: mark items 3 and 5 as hypotheses. :616–624 validity: add that the v1.4 near-tip correction was
  never run here (until T9). :626–633 open items: merge with README.

**references.md**
- :3–24 header/conventions and per-entry `Library/Registry/Checked/Cited in` fields are internal → separate reference-audit
  file; reader bibliography: author, year, venue, DOI.
- Missing: Sørensen-Shen 2002, Simms 2001 (ALM and Phase VI blind-comparison context is second-hand); add Phase VI CFD/ALM
  comparison literature and Phase VI tunnel blockage literature to the open list.
- "Checked: abstract" entries (Santoni, Jost, Kleine): do not quote beyond what was verified.

## 5. Prioritised action list for T11

- **P1 cross-cutting terminology and numbering (first):** section numbering and cross-references (01:285); glossary (D&S, RA,
  OSU, URANS, TSR, cp/C_T/C_Q, c_n, run labels) and descriptive run labels; one drift definition, "mean of revs 19–20" not
  "plateau", one set of regime labels (M10); remove "pre-registered" or cite the registration (M1).
- **P2 README rewrite (last, quotes the sections):** abstract ≤150 words; validity-at-a-glance table; grouped limitations;
  correct "v1.3-class" (M9); reproduction → appendix; reword "validated" per M1/M2/M6.
- **P3 01-models:** history → Appendix A; drop code pointers, task IDs, commit hash; σ = c/4 vs ε/c (M4); Re-rescaling
  contradiction (M10); shrink Table 6.2; §4 production table with an IEA column.
- **P4 02-phasevi (largest):** numerics table and averaging argument (M4); experimental uncertainty (M8); positioning vs
  published Phase VI work; reduce Tables 2.1/2.3; merge Figs 2.1–2.3; keep two Cp figures; re-title §2.6 (M7); BEM paragraph
  (M3); 18/18 wording (M2); Fig 2.1 title; §2.8 detail, ablation, ASM deposition, §2.11 → appendices. Generator edits, not PNG
  edits.
- **P5 03-iea:** IEA vs Phase VI configuration table, rename "v1.3-class" (M9); qualify mesh/dt evidence (M5); BEM operating
  point label in Fig06 and Table 3.5; Fig06 axes or band; references as intervals; lead with the observations; Table 3.5 to four
  rows; re-run the generator for marker blocks.
- **P6 references.md and appendices:** split audit metadata out; add Sørensen-Shen 2002 and Simms 2001 as "needed for
  positioning"; assemble appendices from moved blocks.
- **P7 checks after revision:** abstract vs section summaries; README numbers trace to `summary.json` / Phase VI tables;
  `python3 -m pytest turbinesFoam/tests/reportPhaseVI turbinesFoam/tests/reportIEA -q` after any generator change.

Verdicts: S1 met in content, over-heavy body; S2 met in content, Cp a reconstruction (M7), stall interpretation unsupported (M3);
S3 met with M5/M9 caveats; S4 content met, readability not yet; S5 partly met (positioning literature missing); S6 met.
