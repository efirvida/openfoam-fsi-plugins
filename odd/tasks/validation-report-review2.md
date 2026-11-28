# Validation report — integral review 2 (T18) and decisions (T19)

Spec: `odd/tasks/validation-report.md`, S11 (L22). Three read-only referees on 2026-11-27 at
`bd10d81`: A (README, 01, App. A, 04, references), B (02, App. B), C (03, App. C, App. D).
This file is the specification for T20–T24. Line numbers refer to `bd10d81`.

## Decisions (T19)

- **D1 — "production definition" means point sampling, everywhere.** It is the Phase VI
  configuration of Table 1.2 (`01-models.md:70`: velocity sampling = point). The IEA cases with
  ring sampling and the near-tip correction are "ring sampling with the near-tip correction",
  never "the production definition". Headline on the IEA rotors: the production definition
  (point sampling) is +15.0 to +20.2 % over the top of the OLAF interval in $C_P$
  (`multigeom/*/cases/alm_point/cp_vs_olaf_top_pct`); ring sampling with the near-tip correction
  gives +5.9 to +7.5 %. "+15 to +23 %" mixes interval top and bottom: always say which end.
  Affected at least: `03:3,18,317-320,371,416,420,440`, `04:3,24,99,115,120,127`, `README:7,39`.
- **D2 — one numeric owner for the verdict.** Table 4.1 is the only place where the verdict
  numbers live in full; README keeps an abstract and a short regime table; the Q&As of 02/03 are
  three sentences without numbers; §2/§3 summaries become pointer bullets. Every number in README
  and 04 becomes a generator-owned value/table block (see D4), so they cannot drift again.
- **D3 — analyses, existing data only (no new simulations).**
  - IEA, `report_iea.py` (lane IEA, T20a):
    - I2 window sensitivity of the 2-revolution mean (revs 15-16, 17-18, 19-20) and the Aitken
      asymptote gap as an uncertainty for each of the nine distinct runs; error bars on Fig. 3.7.
    - I3 CFD excess against the code-to-code spread of the references (is it larger?), the
      ratio $C_P/C_T$ (= P/(T V), free of R and rho normalisation), and reference closure on all
      three rotors (OLAF reported vs AeroDyn-normalised vs force-integrated; data
      `iea34mw/runs/iea34mw-olaf-dp/metrics.json`, tip-pitch `iea22mw/runs/iea22mw-olaf-dp/`,
      15 MW `reference/olaf-15rev`).
    - I4 Tables 3.12/3.13 list nine distinct runs: the ASM row is "any sampling"
      (byte-identical ring/point `turbine.csv`); drop the "ASM point over ring +0.00" rows.
    - I5 descriptive scaling table: per rotor TSR, solidity, $\epsilon/c$ and chord in cells at
      r/R 0.75 and 0.9, next to the ring and point excesses; caption states n = 3, descriptive.
  - Phase VI, `reportPhaseVI.py` (lane PVI, T20b):
    - P1 experimental uncertainty from the raw 30-s records
      (`<main>/turbinesFoam/articles/uae6/parquet`, 839 files, `manifest.csv` with
      `repetition`; adapt `phaseVI/scripts/quantifyUncertainty.py`): repeatability,
      averaging-window and blockage bounds; error bars on Fig. 2.1; S−H paired differences next
      to them as a second, non-independent proxy.
    - P2 per-revolution history of the 32 production 20-rev runs (`runs/alm-U*-…-m20-r20`,
      `asm-U*`; tools `rev_history.py`, `window_response.py`): per-revolution scatter and window
      sensitivity. Corrects "histories lost" (`02:257`, `B:139-141`).
    - P3 c_n error against element α (`actuatorLineElements/…element*.csv`, `alpha_deg`):
      the α at which a station leaves the ±10 % band. Corrects "α not recorded" (`02:675`).
    - P4 like-for-like BEM decomposition of the stall gap (v1.3 ALM vs BEM, v1.3-type inputs;
      `analysis/aerodyn-verification/s_curve.csv`, B.11/B.19).
    - P6 version evolution split by sequence (S only / H only) from
      `figures/phasevi/table_versions_long.csv`.
    - Emit `figures/phasevi/summary.json` (scalars) if it does not exist, for the overview.
  - Overview, new generator `turbinesFoam/validation/tools/report_overview.py` (T22), reading
    both generators' outputs (never the run directories except for cost):
    - X0 cost per revolution of every production run, Phase VI and IEA (`log.pimpleFoam` last
      ExecutionTime/ClockTime, steps, ranks, cells): core-h/rev and s/step/Mcell, ALM vs ASM,
      with the OpenFAST BEM/OLAF cost where the logs give it. Shared reader
      `turbinesFoam/validation/tools/run_cost.py`, registered in `tools/README.md`.
    - X1 sensitivity and uncertainty budget (tornado): numerical (window, iterative, mesh
      screening, time step), modelling (tip D&S vs Glauert, sampling ring vs point, F_Cl, ASM vs
      ALM, ε) and experimental (P1) against the ±10 % criterion.
    - X2 validity map figure: Phase VI dP, dT vs U with the ±10 % band and P1 error bars, and
      the IEA $C_P$ excess over the OLAF top per rotor and sampling.
    - X3 ε/c and chord-in-cells against r/R for Phase VI and the three IEA rotors.
    - Owns every value/table block in README.md and 04 (namespaced keys `phasevi/…`, `iea/…`,
      `overview/…`); `--update-section` like the other two generators; tests in
      `turbinesFoam/tests/reportOverview`.
  - Rejected: GCI/Richardson (the IEA mesh screening is not one family, the production
    definition has one mesh); spanwise power decomposition by band (five stations, no induction);
    element-level IEA tip analysis for 3.4/22 MW (no element output); ALM-vs-ASM paired analysis
    on Phase VI (≤ 0.58 pp by construction). Everything needing new runs stays an open item.
- **D4 — viability view (T22).** Section 4 is restructured:
  4.1 intended-use matrix (use × evidence level × status: ready / conditional / not supported);
  4.2 evidence ladder (verification, experiment, code-to-code, hold-out) and where each claim
  sits; 4.3 error and uncertainty budget (X1); 4.4 cost (X0); 4.5 reproducibility and data
  availability (generators, lost datasets, raw records); 4.6 limitations (existing table,
  trimmed); 4.7 what is publishable today, what a referee would reject and why, publication
  routes with the work each still needs; 4.8 open items (one list, numbered by effect).
  Must state plainly: the configuration was chosen on S and H (a-posteriori); one mesh and one
  time step; ε/h of the production mesh against the ε/Δ guideline the report cites (`01:273`);
  the wake is not validated; FSI is out of scope of this report (fluid only, S10) and has no
  evidence here; the methods (D&S, F_Cl, ASM) are published, the contribution is the assessment.

## Readability findings to apply (T21a, T21b, T22)

Common: no Slurm IDs, workflow history or internal vocabulary in the body ("owner decision",
"project rule", "referee comment M1", "thesis advisor"); rotors always in order 3.4, 15, 22 MW;
define a term at first use; at most ~4 numbers per sentence, the rest in tables; "plateau" is
banned by the conventions (`odd/tasks/validation-report-conventions.md`).

### Section 2 and App. B (lane PVI, T21b)
1. `02:3-12` Q&A → 2-sentence answer + 4 bullets of what travels with every number.
2. `02:153-195` Table 2.4 (43 rows, duplicated by Table B.4) → ~10 rows in the body; rest B.3.
3. Regime results stated 5–6 times (`02:342-353, 653, 671, 701, 711`): keep Table 2.20 + §2.10.3;
   delete Table 2.21 and duplicate rows of 2.22; Summary 3 bullets.
4. c_n error shown three times (Tables 2.9, 2.11, Fig. 2.3): keep Table 2.8 + Fig. 2.3 in the
   body, Table 2.11 and the stall rows of 2.9 to App. B.
5. Reading order: loads → spanwise → BEM and literature → sensitivity and selection →
   diagnostics (chordwise, probe, root flap); ε and the single mesh before the results.
6. `02:25-27, 41-44` process history → one sentence; rest to B.1.
7. `02:134-149` §2.3.1 → 6-row table; Re-rescaling derivation to App. A.
8. `02:537-545` BEM paragraph → P4 figure + 2 sentences.
9. Unused `fig_performance_error*.png`: use or stop generating. Fig. 2.1 caption split.
10. `02:97-120` §2.2.3 → 5-row table (item / known / magnitude / direction), with P1 values.
11. `02:549-555` Table 2.16 → set-up and result columns only.
12. `02:431` §2.5 sub-sections 2.5.1 attached and transitional, 2.5.2 stall.
13. `02:42, 295` dQ "same relative error" → "differs by ≤ 0.1 pp" (or drop dQ per conventions).
14. `02:607`, Table 2.18: state the averaging window once; the F_Cl cost is 2–3 pp at rev 4–12
    and 4.0 pp at S5 with the production window.
15. Inconsistencies: raw records "not part of the data" (`02:105-110`) vs parquet; ring "< 4 pp"
    (`B:793`) holds for power only (S5 root c_n +17.4 → −3.5).

### Section 3 and App. C, App. D (lane IEA, T21a)
1. Verdict written 3× (`03:3, 9-18, 433-440`): Q&A 3 sentences, §3.1 eight pointer items,
   §3.11 four bullets.
2. §3.7 restructure: §3.7 becomes "Three rotors" (former 3.7.2); IEA-22 in the IEA
   configuration (former 3.7.1) → one paragraph + App. C.8; to App. C.9: the rotor-parameter
   dump (`03:319`), the differences from Phase VI as a table (`03:323-331`), reading items 5–6
   (`03:368-369`), the run note with its Slurm IDs (`03:394`).
3. I4 in the text (nine runs).
4. Stale pending at `03:317` and `appendix-c:543`.
5. D1 labelling.
6. Run-map table at the top of §3.2.3: rotor × configuration × tip × sampling × F_Cl × table.
7. OLAF non-closure derived in four places (`03:17, 109, 400, 401`): once, with I3; Table 3.4
   keeps the interval rows, full table to App. C.4; define reported / shaft / force-integrated.
8. `03:142, 169` forward references; define the 0.3 % criterion at first use (or move §3.3 after
   §3.6 as "Numerical uncertainty", with I2).
9. `03:53-67` ε/c, $m_f$, h, ring radius: Table 3.2 only, plus a symbol line.
10. `03:214-219`, Table 3.8 → three main rows; hub-loss / library / ctrl paragraph to App. C.3.
11. `03:362-371` one sentence per reading item plus a table pointer.
12. `03:408-420` §3.9 → supported / not supported / not tested table, no numbers.
13. Title and headings in ascending rotor order; two-line §3.7 heading shortened.
14. Define "AeroDyn norm.", "BEM class", "over the top / bottom of the interval" once.
15. `03:412(d)` time-step result on "mesh M3" vs Glauert-arm only (`03:169, 414`): fix.
    App. C: table index first; `appendix-c:7` test count must come from pytest collection.

### Section 1, App. A, README, 04, references (T22)
1. README/04 redundancy (`README:7,26-39`, `04:3,11-25,96-127`): D2; cut the §4 Summary; §5.1
   → claim / evidence / status table pointing at Table 4.1.
2. `README:38-39`, `04:23-25` cells with 6–9 numbers → rotor × {ALM ring, ALM point, ASM} table;
   define the interval convention once.
3. Name the two regimes: the production definition on Phase VI (ε/c 0.9–1.65, chord 1.2–2.3
   cells) vs on the IEA meshes (ε/c 0.65–7.5, chord 1.3–3 cells, IEA time step, tower on).
4. `04:7` says the IEA rows are not the production definition, `04:23-25` are: reword (D1).
5. `01:3-17` Q&A → 5 lines; `01:10` "Section 3 (IEA 15 MW)" → three rotors; results at
   `01:414-415` → §3.7.
6. `01:402-415` split into three bullets; Table 1.2 split into the production definition and an
   "IEA runs differ only in" table.
7. Section 1 figure: X3 (and, if cheap, an ALM point / ring / ASM strip sketch from the overview
   generator).
8. Stale cross-references: `01:398` §1.1 → §1.2; `appendix-a:86` Table 1.3 → 1.7;
   `appendix-a:38-39` Table 1.1 → 1.2; `appendix-a:17` §1.1 → §1.2. Add a reference checker
   (`turbinesFoam/validation/tools/report_refs.py`, tests in `turbinesFoam/tests`) that fails on
   a §/Table/Fig./App. reference to a heading or caption that does not exist; run it on EN and es/.
9. `appendix-a:15-40` 26 `file:line` pointers → symbol names plus one commit hash.
10. `README:3, 50-52` status paragraph and "Open items" stub → "What this report does not show"
    (5 lines) pointing at §4.8.
11. `04:35-41` stall row → observed / unknown and candidates.
12. `reference-audit.md` duplicates `references.md:109-118` and `04:94`: keep it as a working
    file outside the reader path (README does not list it), "cited in" generated or removed.
13. `README:7` abstract names only the IEA 15 MW rotor: three rotors.
14. `01:198` "about ten metres" vs 12.3 m ring radius (`01:73`, `04:51`).

## Follow-ups found during T20 (assigned)

- **D5 (T21a)** — OLAF interval provenance must be the same on all rotors: the 15 MW interval
  includes the force-integrated value, the 3.4/22 MW intervals do not (T20a risk note). Include
  the force-integrated value in the 3.4/22 MW intervals as well (it reproduces the loads-based
  C_P to 0.01 % and 0.9 %), regenerate, and state the provenance set once in the Table 3.12
  caption. BEM/WISDEM/CCBlade rows without a force-integrated value stay n/a.
- **T21a** — Tables C.21/C.22 still list 12 directories: merge to nine runs like 3.12/3.13.
- **T21b** — new tables carry letter suffixes (2.3a, 2.6a, 2.11a, 2.15a, 2.18a; Fig. 2.0a,
  2.3a, 2.6a): renumber in reading order. `02:253` attributes Table 2.6's 1.7 pp to the window
  alone; P2 shows the window moves power ≤ 0.8 % on the production runs: correct the attribution.
- **T22** — App. D: the Phase VI command needs `--archive-root`, `--openfast-env <prefix>` and the
  es/ `--update-section` files (without `--openfast-env` the blockage bound falls back to U³/U²
  and the committed numbers differ); the IEA command needs the es/ files. Register the new
  analyses and tools in `turbinesFoam/validation/tools/README.md`; root `CHANGELOG.md` entry.
- **T21a** — native review of the T20a code (lineage review-4de521273572966e) approved with two
  non-blocking findings to fix: (R3-errorbar-yerr) `report_iea.py:2565-2566` clamp the error-bar
  half-lengths at 0 or centre them on the window mean (matplotlib raises on negative yerr);
  (R3-unguarded-analyses) `report_iea.py:2116` a present but malformed optional input (OLAF
  spanwise.csv / metrics.json without pitch, U or rpm / blade tables) must be skipped with a
  'missing' note, not abort the report; add tests for an unreadable and an incomplete file.
- **T21b** — native review of the T20b code (lineage review-3dc2b0ae6efb7281) approved with two
  non-blocking findings to fix: (R3-manifest-fallback-untested) `quantifyUncertainty.py:255-256`
  add a test for the no-`manifest.csv` fallback (stem decoding via `archive_files`) and for a
  manifest row whose parquet file is missing; (R3-manifest-speed-truncation)
  `quantifyUncertainty.py:261-262` compare the manifest speed as a float (a 7.5 m/s row must not
  count as 7 m/s), with a test.
- **T21a/T21b** — return an old → new map of every renumbered section, table and figure, so T22
  can fix the cross-references of 01, 04, README and App. D and T23 can align es/.
