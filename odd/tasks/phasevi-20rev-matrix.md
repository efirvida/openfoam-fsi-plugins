# Phase VI 20-revolution validation matrix (ALM, ASM, asm-mesh)

Relaunch the whole Phase VI v1.4 matrix at 20 revolutions for the three models, with identical
physics, and compare each model against the experiment and against each other only once each run
is settled. Branch feat/v13-adoption-asm (worktree .worktrees/tip-pitch).

## Specs

- S1: "como minimo debes hacer 20 revoluciones en cada tests" (every run >= 20 rev; plateau window rev 12..20).
- S2: "seguramente no se puede comparar vs alm si comparas cosas diferentes. no es lo mismo las ultimas 8 de ALM vs las ultimas 8 de ASM" (same horizon, same window, same library and inputs; a model-to-model difference is only reported when both runs are settled).
- S3: "Toda la matriz con los 3 modelos" (ALM: all v1.4 cells; ASM and asm-mesh: every cell the runner accepts, S5-10/13/15/20/25 and H5-10; pitch sequences I/T/U/J are ALM-only, runPhaseVI.sh refuses them for surface models).
- S4: "antes de lanzarlos es posible que tengamos que limpiar los resultados antiguos para liberar espacio" (free disk before launching; group quota 1.847T / 2T on 2026-11-17).
- S5: "revisa vien hasta dos veces cada configuracion para asegurarte de que todas corran las mismas fisicas" (two independent checks that every prepared case runs the same physics, before submission).

## Tasks

- T1 (S4): disk inventory and cleanup plan of old results (processor*/ and time dirs of superseded runs; keep postProcessing, logs, run.json, analysis). Route: inline. Commit: -
- T2 (S1, S3): one library snapshot for all three models (tip-pitch HEAD incl. T20 c542af8) and 20-rev support for every cell in submit-v14-matrix.sh (label suffix -r20, END_REVS=20, wall times) and in runExtensionAnalysis.sh (window 12..20 for every -r20 cell). Route: inline. Commit: -
- T3 (S5): prepare every case without running, then physics-equality check #1 and check #2 (independent verifier). Route: worker (check #1) + gentle-ai-verify (check #2). Commit: -
  - Prepare: from FROZEN .worktrees/g3-runs/turbinesFoam/validation/phaseVI (runs/ is a symlink to the shared main-checkout runs/), render each of the 72 cells exactly as scripts/slurm/variant-run.slurm would for the real job (same VARIANT=tip-pitch-dag-sorensen-neartip registry flags from scripts/checkModelDefinition.py, END_REVS=20, --ranks 84, LIB_DIR runs/lib-m20-c542af8), but WITHOUT `--run` and with a distinct check label (e.g. LABEL=var-tip-pitch-dag-sorensen-total-neartip-m20chk-r20) so the real submission (label ...-m20-r20, skipped when run.json exists) is not blocked. Never modify the frozen worktree; use a temporary copy of variant-run.slurm with only the trailing `--run` removed. Cell list and seqtag/dir naming: tip-pitch scripts/slurm/submit-v14-matrix.sh with ALL_R20=1 (ALM 40 cells incl. I/T/U/J; ASM and asm-mesh 16 cells S5-10/13/15/20/25, H5-10).
  - Check #1: a committed script (tip-pitch turbinesFoam/validation/phaseVI/scripts/compareMatrixPhysics.py, with a pytest in turbinesFoam/tests) that, per cell, compares the three models' prepared cases and reports every difference in: system/controlDict (endTime, deltaT, writeControl, functions), fvSchemes, fvSolution, decomposeParDict, constant/ physical properties and turbulence model, 0/ initial and boundary conditions (inflow speed), mesh identity (same shared mesh / points checksum), run.json (tsr, rpm, pitch, polar, end_revs, blade_dz, flags), and the turbine fvOptions dictionary (rotor speed, elements, polars, tip/root/rotational corrections, end effects, eps/mesh factor, pitch) excluding keys that only exist for one model family (surface/STL/chordwise keys), which it lists separately. Across cells it checks that only speed/TSR/rpm/pitch/sequence-specific values differ. Output a per-cell verdict SAME/DIFF table plus details; non-zero exit on any unexpected DIFF.
- T3b (S5): after check #1 and #2 pass, delete the -m20chk-r20 check directories.
- T4 (S1, S3): submit the matrix balanced over the four long partitions; processor*/ purge after each analysed run. Route: inline (Slurm). Commit: -
- T5 (S2): analysis: per-run settling (drift over last revs), then experiment comparison and model-to-model comparison only for settled pairs. Route: inline. Commit: -

## Log

- L1 (user, 2026-11-17): "entonces hay que lanzar T19 de nuevo" / "6 revoluciones estoy seguro que es muy poco fijate cuantas hicimos para validar el ALM" / "no entendi nada, pero basicamente como minimo debes hacer 20 revoluciones en cada tests espero que estes validando asm y asm-mesh en el phaseVi experimental" / "comentame los resultados primero, porque nunca lo hiciste, pero seguramente no se puede comparar vs alm si comparas cosas diferentes. no es lo mismo las ultimas 8 de ALM vs las ultimas 8 de ASM" / "Toda la matriz con los 3 modelos" / "antes de lanzarlos es posible que tengamos que limpiar los resultados antiguos para liberar espacio" / "revisa vien hasta dos veces cada configuracion para asegurarte de que todas corran las mismas fisicas"
- L2 (agent, 2026-11-17): current v1.4 record (runs/analysis-extension-asm/summary.md): ASM = ALM within 0.2 pp in every cell; ASM P 9/12, T 10/12, cn 39/60 (ALM 40/60); asm-mesh only S7/H7, P -11.4/-11.5 %. Runs are 12 rev, window rev 4..12, except H5r20/H6r20 (rev 12..20); ASM S5/S6 still drifting. Launcher: scripts/slurm/submit-v14-matrix.sh (frozen worktree g3-runs, lib-neartip-6f27aad, 84 ranks); the asm-mesh pilot predates the T20 chord_fraction fix (canonical frame).
- L3 (agent, 2026-11-17): T2 launcher: submit-v14-matrix.sh gains ALL_R20=1 (every cell 20 rev, suffix -r20) and skips I/T/U/J for asm/asm-mesh; dry-run with LABEL_SUFFIX=-m20 gives ALM 40, ASM 16, asm-mesh 16 jobs. Common library runs/lib-m20-c542af8 (md5 422ea6ee..., PROVENANCE.txt lists the 15 src commits since lib-neartip-6f27aad) for all three models.
