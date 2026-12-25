# rotorMotion: defects found on 2026-12-25

Requested by the user on 2026-12-25 ("resuelve los problemas encontrados").
Evidence and test cases: `plugin-consolidation.md`,
`aeroelast-frame-compatibility.md`, `rotorMotion/tests/`.

## Defects

- D1 Parallel zone boundary. `rotorMotionFvMotionSolver::solve()` finds the
  zone-boundary cells through internal faces only. A processor cut along the
  zone interface leaves those cells unpinned (forced test: solution changes by
  0.27 in every cell; SDumont job 11800132, `rotorMotion/tests/displacement-frame/diag_parallel.sh`).
- D2 Pinning with `diag += VGREAT`. With a prescribed deformation the `DIC`
  preconditioner dies with a floating point exception in `solve()`
  (overset-startup, both mesh classes). Same pinning is used for overset hole
  cells.
- D3 Overset with deformation. `rotorOversetFvMesh` and the stock
  `dynamicOversetFvMesh` give the same points and cellDisplacement but
  different U and p (0.78 serial, 0.33 on 4 ranks); with stock
  `displacementLaplacian` both classes agree; rigid rotation agrees. Which one
  is right is unknown. Inferred only: the stock class has no stencil before the
  first step with our solver.
- D4 `inverseDistance` diffusivity in parallel: 4 ranks differ from serial by
  0.11-0.16 |d| (stock `displacementLaplacian`: 0.16-0.40). Cause unknown; may
  be OpenFOAM behaviour, not ours.
- Not ours: the overset `inverseDistance` STENCIL segfaults in the SDumont
  v2506 build even in the untouched tutorial (out of bounds in
  `cellCellStencil::count`). Document only.

## Rules

- Fix first, structure untouched: no refactor beyond what a fix needs.
- Every fix comes with a check that fails before and passes after, kept under
  `rotorMotion/tests/`, and must not change serial results of the existing
  checks (function test 74, displacement-frame, overset-startup rigid).
- D3 and D4 are diagnoses first. A code change needs evidence of which result
  is right (for D3 for example the limit d -> 0 must tend to the rigid result,
  and the first-step fields); if the evidence is not conclusive, report and
  change nothing.

## Tasks

- [x] T1 D1 and D2: fix, checks, build and run on SDumont.
- [x] T2 D3: diagnose; fix only with conclusive evidence.
- [x] T3 D4: diagnose; decide whether it is ours.

## Record

- 2026-12-25: task opened. Nothing of today's work is committed.
- 2026-12-25: T1-T3 done, not committed. Final jobs on SDumont
  (`/scratch/leahk/$USER/rotormotion-fix-*`): overset 11800208,
  displacement-frame 11800205, function test 11800215.
  - D1 fixed: coupled faces read with `syncTools::swapBoundaryCellList`
    (`initFixedZoneCells()`); forced interface cut 0.239 |d| -> 7e-15.
  - D2: the premise was wrong. Not `diag += VGREAT`: strips of interpolated
    background cells are singular blocks because the motion solve skips overset
    interpolation (matrix dump, job 11800178). Fix: with a zone selected, cells
    outside it are held at zero; VGREAT replaced by `setValues`. Behaviour
    change: cellDisplacement outside the zone is always zero.
  - D3 fixed in our solver, not in a mesh class: the diffusivity was built at
    the first solve, so the stock class created the flow fields without a
    stencil. Now built in the constructors. `rotorOversetFvMesh` results are
    bit-identical; the stock class now matches it (13 pairs, 0 differ).
  - D4 not ours: `inverseDistance` puts ~1/SMALL coefficients on the patch
    faces (`patchWave.C:134`), swamping the residual normalisation, so
    cellDisplacement is reported converged when it is not (np4 vs np1 0.11-0.40
    at tolerance 1e-15, ~1e-15 at 1e-300; stock solver alike). Documented.
  - OPEN: deformed overset case on 4 ranks, flow solver diverges at step 12
    (GAMG) and also with DIC/diagonal when the motion solve is truly converged
    (job 11800192). Not investigated; regression or pre-existing unknown.
  - Untested: overset without a cellZone, updateMesh, cyclic faces, cellSet.
- 2026-12-25 (later): the OPEN item is settled, by the parent (subagents
  stalled). Bisection job 11800221 (`/scratch/leahk/$USER/rotormotion-div-1`,
  `tests/overset-startup/diag_divergence.sh`): with a converged motion solve
  the library from before today's fixes diverges at the same step, stock
  `displacementLaplacian` does not, rigid does not: pre-existing defect of
  ours, parallel only. Cause: `solve()` zeroes cellDisplacement but on overset
  meshes did not evaluate the processor patches; stale neighbour values feed
  the explicit non-orthogonal correction. Fix: evaluate coupled non-overset
  patches after zeroing. Job 11800223 (`rotormotion-div-2`): np2 and three np4
  decompositions complete 50 steps, cellDisplacement equals serial to 2e-14.
  Pass criterion of the np4 GAMG run restored to strict.
- 2026-12-25 (final): all suites rerun with the final tree, SDumont
  `/scratch/leahk/$USER/rotormotion-final3-{unit,overset-startup,displacement-frame}`:
  see the job ids in the session log; function test, overset (every run exits
  0 except the documented stock inverseDistance-stencil crashes; both mesh
  classes identical, np4 GAMG included) and displacement-frame, 0 failed.
  Nothing committed.
