# ASM and ASM-mesh v1.4 validation matrix (Phase VI)

Run the full v1.4 Phase VI matrix with the actuator surface (`asm`) and the mesh-backed surface (`asm-mesh`), judged like the ALM v1.4 record.
Branch `feat/v13-adoption-asm`, worktree `.worktrees/tip-pitch`; jobs run from the frozen `.worktrees/g3-runs` (38cbe0f) into the shared main-checkout `runs/`. Related: `odd/tasks/fsi-surface-pressure-forces.md` (asm-mesh is the FSI force carrier).

## Specs

- S1 (L1): "creo que para terminar de valiar el ASM necesitariamos correr la matriz de validacion completa en el ASM". Same cells, window and bands as the ALM v1.4 record (`validation-model-definition-v1-4-record.md`, `scripts/runExtensionAnalysis.sh`): S 5-10, 13, 15, 20, 25; H 7-10 (rev 4..12) and H5/H6 20 revolutions (rev 12..20, `-r20`); I/T/U/J 5-10; comparePhaseVI r3 (P, T, c_n +-10 %), plus root moment, probe and chordwise reconstruction as for the ALM. Uniform chordwise split (default), library `runs/lib-neartip-6f27aad`.
- S2 (L1): "recuerda que implementamos el ASM con malla que tambien deberia ser validado, y que su objetivo era precisamente mejorar esta interpolacion ya proporcionando los nodos exactos donde medir las fuerzas". asm-mesh v1.4 over the same matrix, after a two-cell pilot (S7, H7) that measures cost and checks the last known defects (v1.3 epsfix2: P -9.8 %, c_n 0.95 +19.1 %).
- S3: verdict per model vs ALM v1.4 (counts in band and per-cell differences) recorded as an extension of the v1.4 record; no coefficient tuning.

## Tasks

- M1 (S1): submit the ASM matrix with `scripts/slurm/submit-v14-matrix.sh asm` (38 cells; S7 and H7 reuse 11738311 / 11734435). Route: inline (Slurm). Done: jobs in `asm-validation-matrix.jobs.txt` (10 per long-job partition). Commit: this file.
- M2 (S2): asm-mesh pilot S7 11741504 (sequana_cpu_long), H7 11741505 (sequana_cpu_bigmem_long), 24 h wall. Judge cost (s/step, wall) and loads vs ALM/ASM v1.4; go/no-go for M3. Route: inline (Slurm). Commit: -
- M3 (S2): submit the remaining 38 asm-mesh cells (`submit-v14-matrix.sh asm-mesh`) if M2 passes. Route: inline (Slurm). Commit: -
- M4 (S1, S3): analysis: extend `runExtensionAnalysis.sh` / `summarizeExtension.py` with a model argument (asm, asm-mesh), run over all cells, compare with ALM v1.4; purge `processor*` of each analysed run (group quota 1.675/2 TB on 2026-11-16; an ASM run is 4.6 GB, 3.1 GB of it processor dirs). Route: writer (tool change + tests). Commit: -
- M6 (L3): v1.5 pitch-fix effect: ALM S7, H7, S10 with lib-v15-pitchfix (6f27aad + 779655c), label suffix -pitchfix, vs the v1.4 record cells; decide from the deltas whether the record needs a re-run. Route: inline (Slurm). Commit: - (submitted 11741931 S7, 11741933 S10, 11741934 H7; pending)
- M5 (S3): record verdict in the v1.4 record and README status. Route: inline. Commit: -

## Log

- L1 (user, 2026-11-16): "1- SI armalo asi. 2- creo que para terminar de valiar el ASM necesitariamos correr la matriz de validacion completa en el ASM 3- recuerda que implementamos el ASM con malla que tambien deberia ser validado, y que su objetivo era precisamente mejorar esta interpolacion ya proporcionando los nodos exactos donde medir las fuerzas"
- L2 (agent, 2026-11-16): evidence before submission. lib-neartip-6f27aad contains the asm/asm-mesh fixes 3ed889b, 7137a9c, 80feede, 3ca11dd, 0d0d372 (`git merge-base --is-ancestor`); g3-runs contains the pitch sequences (976f9e6) and H kinematics (5a25acd), its `runs` is a symlink to the shared runs. Limits: MaxJobs 4/4/3/3, MaxSubmit 24/24/18/18 (cpu, bigmem, long, bigmem_long). ASM costs 7-7.5 h per 12 revolutions on 84 ranks (H r20 wall 24 h); asm-mesh about 9 h at v1.3 (wall 24 h, r20 40 h). 40 jobs submitted (38 asm + 2 asm-mesh pilot), list in `asm-validation-matrix.jobs.txt`.
- L3 (user, 2026-11-16): "ok seguimos tus recomendaciones" -- to option B (fsi-surface-pressure-forces L10/L11): keep v1.4 as is, the ASM matrix keeps running (same pitch() defect as the ALM record, comparable); the pitch fix 779655c enters as v1.5 and its effect is measured on a few cells (S7, H7, S10) before deciding a full re-run; IEA FSI uses the fixed library from now on.
- L4 (agent, 2026-11-16): M6 submitted. Library runs/lib-v15-pitchfix-6f27aad built in .worktrees/v15-pitchfix from 6f27aad + cherry-pick 779655c (detached commit 643824c, CHANGELOG conflict resolved to 6f27aad; src identical), PROVENANCE.txt with md5 5049878f. submit-v14-matrix.sh gained LABEL_SUFFIX (default empty, dry-run confirms the default label is unchanged). Jobs: S7 11741931 (sequana_cpu), S10 11741933 (sequana_cpu_bigmem), H7 11741934 (sequana_cpu_long), dirs runs/alm-U{7,10}-coarse[-seqS]-var-tip-pitch-dag-sorensen-total-neartip-pitchfix. `scontrol top` is denied for users, so the 33 pending m14-asm cells got Nice=100: M6 and the asm-mesh pilot (M2) start first.
