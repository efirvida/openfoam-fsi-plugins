# Plugin consolidation: one mesh-motion plugin for AMI and overset

Requested by the user on 2026-12-25: if the overset wrapper adds nothing, remove
it and keep a single plugin that works with AMI and overset meshes alike.

## Facts (OpenFOAM v2506 sources on SDumont, read 2026-12-25)

- `dynamicMotionSolverListFvMesh::update()` adds the displacements of its
  solvers (`disp += newPoints_i - points`). Rigid rotation plus Laplacian as two
  solvers gives R x0 + u, not R (x0 + u). The composition is done inside
  `solidBodyDisplacementLaplacianZone` (`curPoints()`), which already has the
  overset branches (`hasOversetPatch`, `cellMask`).
- `dynamicMotionSolverListFvMesh::init` builds one `motionSolver` from
  `dynamicMeshDict` when there is no `solvers` entry. With one solver the
  motion equals that of `dynamicMotionSolverFvMesh`.
- `dynamicOversetZoneDisplacementFvMesh` only joins `dynamicMotionSolverFvMesh`
  and `oversetFvMeshBase`. Its source says the stock class crashes at start
  because the motion solver (inverseDistance diffusivity, wallDist, overset
  patch evaluation) is built before the stencil exists. Not verified.

## Decision rule

- T1 passes with the stock class: remove the wrapper plugin; documentation
  points to `dynamicOversetFvMesh`.
- T1 fails with the stock class: keep the class but move it into the motion
  solver library, so there is still one plugin and one library to load.

## Tasks

- [x] T1 Start-up and short-run comparison on an overset case: stock
      `dynamicOversetFvMesh` against the wrapper, both with
      `motionSolver solidBodyDisplacementLaplacianZone`. Keep the case as a
      smoke test under `solidBodyDisplacementLaplacianZone/tests/`.
- [x] T2 Apply the decision rule (code, Allwmake/Allclean, READMEs, AGENTS.md,
      CHANGELOG). Needs the user's go-ahead after T1.

## Out of scope (user decision, 2026-12-25)

- Sending forces rotated into the blade frame: rejected, it would force a
  change in the structural solver.

## Record

- 2026-12-25: task opened.
- 2026-12-25: T1 run on SDumont, `/scratch/leahk/$USER/overset-t1` (jobs
  11800110 = r3, 11800115 = r4; r4 already contains the `displacementFrame`
  edit with default `body`). Case: tutorial `overPimpleDyMFoam/rotatingSquare`
  (2D, 881 cells), kept in `solidBodyDisplacementLaplacianZone/tests/overset-startup/`.
  - Stock `dynamicOversetFvMesh` starts and runs with the single solver, serial
    and 2/4 ranks: the start-up crash claimed in the wrapper source did not
    appear.
  - Rigid rotation: wrapper and stock identical (points, U, p, cell types).
  - With a prescribed deformation: points and cellDisplacement identical, but
    U and p differ (max dU 0.78 serial, 0.33 on 4 ranks); each class repeats
    itself exactly. With stock `displacementLaplacian` both classes agree.
    Inferred, not proven: the stock class has no stencil before the first step
    with our solver, the wrapper has.
  - Decision: the class is not redundant; which result is right is not known.
    Keep it and move it into the motion solver library (second branch of the
    rule), pending the user's go-ahead.
  - Side findings: `DIC` preconditioner for cellDisplacement dies with FPE in
    the deformed case under both classes (backtrace into the motion solver
    `solve()`; the `diag += VGREAT` pinning is the suspect); the
    `inverseDistance` overset stencil segfaults in this installation even in
    the untouched tutorial (out-of-bounds in `cellCellStencil::count`).

## T2 design (approved by the user on 2026-12-25, names included)

This reverses the earlier "names unchanged" decision of `plugin-rename.md`.

- One directory `rotorMotion/`, one library `librotorMotion.so`, replacing
  `solidBodyDisplacementLaplacianZone/`, `dynamicOversetZoneDisplacementFvMesh/`
  and `fsiOmega/` (moved with `git mv`, untracked new files moved too).
- Run-time types: motionSolver `rotorMotion` (coeffs `rotorMotionCoeffs`),
  dynamicFvMesh `rotorOversetFvMesh`, Function1 `coupledAngularVelocity` (user, 2026-12-25: not `coupledOmega`).
- The old type names (`solidBodyDisplacementLaplacianZone`,
  `dynamicOversetZoneDisplacementFvMesh`, `preciceOmega`) stay selectable as
  deprecated aliases that warn once; the old coeffs dictionary name must keep
  working with the old solver name. Old library names are not kept: cases
  change their `libs` / `motionSolverLibs` entries.
- `boundaryDecay` diffusivity keeps its type name.
- Tests move with the code and must still pass: fsiOmega test (73 checks),
  overset-startup, displacement-frame.
- The adapter and turbinesFoam are not renamed; only their references to the
  old names in documentation or comments are updated.
- Update root Allwmake/Allclean, README.md, AGENTS.md (layout, library list,
  build commands), CHANGELOG.md, tutorials/cases in this repository that load
  the old libraries, and mark `plugin-rename.md` as superseded.
- AeroElast cases are a separate repository: list what must change there, do
  not edit it.
- 2026-12-25: T2 written (rotorMotion/, librotorMotion.so; old type names as
  derived alias classes). SDumont: build job 11800139 in
  `/scratch/leahk/$USER/rotormotion-b1` (build 0, no undefined symbols,
  function test 74 PASS / 0 FAIL, old Function1 name resolves with its
  warning); overset-startup job 11800141 reproduces the earlier figures with
  the new names (rigid identical; deformed dU 0.7788 serial, 0.3270 on 4
  ranks); displacement-frame job 11800144, 0 failed.
- Not committed. Old directories still hold ignored build products only.
- Open: parallel zone-boundary defect in `solve()`; stencil-before-first-step
  difference between `rotorOversetFvMesh` and the stock class; references to
  the old names in openspec/, docs/validation-report and other odd/tasks.
