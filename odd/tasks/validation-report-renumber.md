# Renumbering maps from T21a / T21b (input for T22 and T23)

Produced by the T21a (IEA lane) and T21b (Phase VI lane) writers on 2026-11-27.
T22 fixes the cross-references in 01, 04, README, App. A and App. D with these maps;
T23 aligns es/ with them. Old numbers are those of commit 83726d1.

## Carried notes

- "1.7 pp" (Table 2.6 window shift) is now **1.6 pp** (`windows/matrix_shift_max_pp`, unrounded
  1.615); 04:49 and README still say "0.3-1.7 pp" (T22).
- `table_stall` is no longer generated (`table_stall_full` stays); es/02 ~451 and
  es/appendix-b ~69 still reference it (T23). The stale files were `git rm`-ed with T21b.
- The 22 MW ALM ring excess/spread is 2.78 (was 2.86) after D5.
- Hand-written (not generator) content in 03/App. C: Table 3.2 run map and its ranges,
  Table 3.17, Table C.23, the App. C table index (only the index is test-guarded).
- B.1 paragraph "Acceptance criterion and selection history" contains "Earlier drafts..."
  wording; T22/T24 decide whether it stays.
- Review2 §3 item 7 was placed in C.3 as Table C.5 (C.4 is the blade section); item 8:
  §3.3 not moved after §3.6, forward references removed and the 0.3 % criterion defined at
  first use instead.

## Section 3 / App. C / App. D (T21a)

Sections of 03:
- 3.1 "Purpose, scope and findings" -> 3.1 "Purpose and scope" (findings to Q&A and 3.11)
- 3.2.3 "IEA configuration and production definition" -> 3.2.3 "Run map and configurations"
- 3.7 "Other rotors: ..." -> 3.7 "Three rotors: IEA 3.4, 15 and 22 MW"
- 3.7.1 (IEA-22) -> paragraph in 3.7 plus App. C.8; 3.7.2 -> 3.7
- 3.7.2 reading items 5-6, set-up table and run note -> App. C.9 (Table C.23, run history)
- 3.9 validity bullets -> 3.9 Table 3.17
- 3.2.1, 3.2.2, 3.2.4, 3.3.x, 3.4, 3.5, 3.6, 3.8, 3.10, 3.11 unchanged

Tables of 03: 3.1->3.1; new 3.2 run map; 3.2->3.3; 3.3->3.4; 3.4->3.5 (brief; full in C.5);
3.5->3.6; 3.6->3.7; 3.7->3.8; 3.8->3.9 (three rows; full is C.9); 3.9->3.10; 3.10->3.11;
3.11->C.21; 3.12..3.16 unchanged; new 3.17 validity.

Figures of 03: 3.1-3.5 unchanged; 3.6 (IEA-22) -> C.7; 3.7 -> 3.6; 3.8 -> 3.7.

Tables of App. C: C.1-C.4 unchanged; new C.5 (from 3.4); C.5->C.6; C.6->C.7; C.7->C.8;
new C.9 (from 3.8); C.8..C.18 -> C.10..C.20; (3.11) -> C.21; C.19->C.22; new C.23
(differences from Phase VI); C.20..C.24 -> C.24..C.28.

Figures of App. C: C.1-C.6 unchanged; old Fig. 3.6 -> C.7. Sections C.1-C.9 unchanged; the
"Index of tables and figures" is unnumbered. App. D keeps D.1-D.5 ("§3.7.2" -> "§3.7",
"Table 3.4" -> "Table 3.5").

## Section 2 / App. B (T21b)

Sections: 2.1, 2.2.x, 2.3.x, 2.4.1, 2.4.2 unchanged; new 2.4.3 "Against the experimental
uncertainty"; 2.4.3 (ALM and ASM) -> 2.4.4; 2.5 unchanged; new 2.5.1 "Attached and transitional
flow"; 2.5.1 (Stall) -> 2.5.2; 2.6 (chordwise) -> 2.8.1; 2.7 (BEM) -> 2.6 (2.7.1->2.6.1,
2.7.2->2.6.2); 2.8 (epsilon, history) -> 2.7 (2.8.1->2.7.1, 2.8.2->2.7.2); 2.9 (probe, root
flap) -> 2.8.2; 2.10 -> 2.9 (2.10.1..3 -> 2.9.1..3). App. B sections B.1-B.8 unchanged.

Body tables (old -> new): 2.1->2.1; 2.2->2.2; 2.3 (S-H spread) dropped, columns in 2.4;
2.3a->2.13; 2.3b->2.4; new 2.3 (table_experiment_limits); 2.4 (43 rows)->2.6 (12 rows; full
B.4); new 2.5 (6-row definition); 2.5->2.7; 2.6->2.8; 2.6a->2.9; 2.7->2.10; 2.8->2.11;
2.9->2.12; 2.10->2.14; 2.11->B.13; 2.11a->2.15; 2.12->B.12; 2.13->2.21; 2.14->2.22;
2.15->2.16; 2.15a->B.11; 2.16->2.17; 2.17->2.18; 2.18->2.19; 2.18a->2.20; 2.19->2.23;
2.20->2.24; 2.21 deleted; 2.22->2.25.

Body figures: 2.0a->2.1; 2.1->2.2; 2.2->2.3; 2.3->2.4; 2.3a->2.5; 2.4->2.6; 2.5->2.9;
2.6->2.10; 2.6a->2.7; 2.7->2.8.

App. B tables: B.1-B.10 unchanged; new B.11 (bem_decomposition); B.11->B.12; new B.13
(spanwise_cn); B.n (n = 12..29) -> B.(n+2). App. B figures B.1-B.13 unchanged.

## Section 1 / Section 4 (T22)

Section 1 tables: new 1.3 (IEA differences), version labels 1.3 -> 1.4, new 1.5 (width vs chord),
1.4 -> 1.6, 1.5 -> 1.7, 1.6 -> 1.8, 1.7 -> 1.9; new Fig. 1.2. Table 1.2 unchanged.
Section 4: entirely new text, sections 4.1-4.8, Tables 4.1-4.9 (4.1 stays the verdict/readiness
table, cited by 02/03/B/C), Figs 4.1-4.3; new Table 5.1 (claim/evidence/status). references.md:
§4.4 -> §4.8, §2.7.2 -> §2.6.2.

T23 notes from the T22 writer: run the three App. D.4 generator commands with the es files; marker
blocks must match the English byte for byte; `value:` paths in es/README, 01, 04, App. D must
resolve (the overview command refuses unknown paths). es/02 (~451) and es/appendix-b (~69) still
hold a `table_stall` block, which makes the Phase VI command fail on es-02. Conventions: "within
criterion" = +/-10 %; "over the top of the OLAF interval"; statuses "ready / conditional / not
supported / not tested" (translate consistently). references.md and reference-audit.md are
English-only; report_refs.py understands Tabla/Figura/Apéndice. Run report_refs.py on es/ at the end.
Open judgement points for T24: 04 Table 4.1 statuses; 01 Table 1.3 row "Glauert tip: on in §3.3
mesh-screening runs" (not re-verified); Fig. 4.1 right panel has no reference-spread band;
`pv_window_shift` includes start-up, `pv_blockage` is the BEM bound at 5 m/s.
