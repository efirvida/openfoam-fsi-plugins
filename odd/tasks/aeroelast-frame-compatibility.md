# Frame compatibility with the AeroElast corotational rotor solver

Approved by the user on 2026-12-25 ("si aplicalo"). The structural solver must
not change.

## Facts (code, both sides, read 2026-12-25; AeroElast HEAD 95e9904b)

- Structure, `crates/aeroelast-solvers/src/petsc/fsi/rotor_fsi.rs`:
  reads Force in inertial components and applies R^T(theta) (819-823); writes
  Displacement as R(theta) u, inertial components, elastic part only (963-978);
  writes `AngularVelocity` = window-average omega and, when the preCICE
  configuration declares it, `Theta` = end-of-window angle (980-988); both with
  `initialize="true"` in `cases/l5_twoway_rated/precice-config.xml`. Its angle
  advances by omega_step*dt (+ alpha*dt^2/2 in the computed mode).
- Fluid: `solidBodyDisplacementLaplacianZoneFvMotionSolver::curPoints()` places
  the zone at R (x0 + d), d = diffused displacement read from preCICE with no
  rotation (`precice-openfoam-adapter/modules/FSI/Displacement.C`). With the
  structure above this gives R (x0 + R u): the deformation is rotated twice.
- Force is written in inertial components on the moved mesh: compatible.
- fsiOmega integrates omega by trapezoids: lags the structure angle by
  (omega_N - omega_0) dt / 2 (bounded; derived, not measured).

## Design

1. Motion solver, new key `displacementFrame` in the solver coeffs:
   `body` (default, current behaviour, x = R (x0 + d)) or `inertial`
   (x = R x0 + d). Valid because the Laplacian is linear, the diffusivity is a
   scalar and R is uniform in space, with zero displacement on the zone
   boundary. Any other word is a fatal IO error listing the valid ones. Print
   the frame in use at construction. Applies to the zone branch and to the
   whole-mesh branch. Everything else (decay, frozen points, 2D correction,
   processor averaging, overset masks) keeps its order.
2. fsiOmega, new optional key `angleFieldName` in `omegaCoeffs`: when set, the
   rotor angle is taken from that `uniformDimensionedScalarField` of the Time
   registry (the structure's `Theta`, read by the adapter's generic module with
   `locations globalData`) instead of integrating omega. The samples still go
   through the angle history (rollback rules unchanged) and the restart file is
   still written. The field is looked up by name on each call and created
   (dimensionless, zero) if missing, like omega. `value()` still returns omega.
   Without the key nothing changes.
3. Restart in angle-field mode: the field value at the start is whatever the
   partner publishes; a stored angle is used only until the first sample.
4. Documentation: the frame contract (what is exchanged, in which frame, which
   side rotates what, who adds the inertial loads, axis/origin must match) in
   the root README and the plugin READMEs; AeroElast corotational settings:
   `displacementFrame inertial;` and `angleFieldName Theta;` with the
   `preciceDict` entry for `Theta`.

## Tasks

- [x] T1 Implement 1-4, extend `fsiOmega/tests/Test-preciceOmega`, CHANGELOG.
- [x] T2 Build both plugins and run the fsiOmega test on SDumont (isolated
      directory, `sequana_cpu_dev`).
- [x] T3 Motion solver check on a real mesh: body and inertial modes against
      the closed-form point positions for a known uniform displacement.

## Open

- Axis and origin are configured separately on each side; nothing checks them.
- First Force read by the structure before the fluid has written: not checked.
- Default of `displacementFrame` stays `body` so existing cases do not change;
  the AeroElast corotational solver needs `inertial`.

## Record

- 2026-12-25: task opened.
- 2026-12-25: T1 written. T2 on SDumont, `/scratch/leahk/$USER/frame-t2`, job
  11800123: both libraries build (exit 0, no undefined symbols in `ldd -r`),
  fsiOmega test 73 PASS / 0 FAIL. Slurm reports the job FAILED only because
  the last line of the job script is a `grep -c` that counted zero.
- 2026-12-25: T3 on SDumont, `/scratch/leahk/$USER/frame-t3/run3`, job
  11800131: 72/72 checks, serial and 4 ranks, `diffusivity uniform`, angles
  22.5 to 270 degrees. Body-patch points match the exact formula of each frame
  to 6e-15 |d|; points outside the zone do not move; `displacementFrame bogus`
  stops with the fatal IO error. Test kept in
  `solidBodyDisplacementLaplacianZone/tests/displacement-frame/`.
- Open, found by T3 and not caused by the new key (job 11800132):
  (1) with `inverseDistance` the 4-rank result differs from serial by 0.11-0.16
  |d| (stock `displacementLaplacian` differs by 0.16-0.40), cause unknown;
  (2) plugin defect: `solve()` detects zone-boundary cells through internal
  faces only, so a processor cut along the zone interface changes the solution
  (0.27 in every cell in the forced test).
- Not tested: preCICE coupling with AeroElast, non-uniform d, displacementDecay,
  AMI/overset with a deformation, restart, off-origin or non-z axes.
