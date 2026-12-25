# fsiOmega: integrate the rotor angle instead of returning omega(t)*t

Approved by the user on 2026-12-25 after a read-only review of the plugins.

## Problem

- OpenFOAM v2506 `rotatingMotion::transformation()` computes
  `angle = omega_->integrate(0, t)` at every call.
- `preciceOmega::integrate(t1, t2)` returns `omega_now*(t2 - t1)`. This is exact
  only for constant omega. For a ramp from zero the angle is twice the real one;
  a change d(omega) at time t makes the mesh jump by d(omega)*t.
- The documentation names `preciceOmegaCoeffs`, but `Function1New.C` reads
  `<entryName>Coeffs`, that is `omegaCoeffs`. A `fieldName` other than `omega`
  is silently ignored.
- The documentation also names `nameOmegaField`, `rotationAxis` and the FSI
  reader `AngularVelocity`. None exists in the adapter any more; the working
  route is the `generic` module with `locations globalData`
  (`precice-openfoam-adapter/docs/config.md`, around line 166).

## Design

1. State: a history of samples (time, angle, omega), plus the start time and
   the angle at the start time.
2. The clock is `runTime.value()`, not the arguments. On each `integrate` call:
   drop the samples with time >= now (tolerance relative to deltaT), then
   append a sample for `now`. This covers repeated calls in one step, implicit
   coupling iterations (the adapter resets the time and repeats the step) and
   subcycled windows that roll back several steps.
3. Increment: trapezoidal between consecutive samples; the first step after the
   start uses the current omega (no earlier valid sample: the field may still
   be zero before the adapter initialises). Constant omega must stay exact.
4. No sample is added when now <= start time.
5. `integrate(t1, t2)` returns Theta(t2) - Theta(t1). Theta(t) is 0 for t <= 0,
   linear between 0 and the start angle before the start time, interpolated
   inside the history, extrapolated with the current omega after `now`.
6. The history is bounded (drop the oldest samples), keeping far more than one
   coupling window.
7. Restart: the angle is a `uniformDimensionedScalarField` in the `Time`
   registry, READ_IF_PRESENT / AUTO_WRITE, stored under `<time>/uniform/`.
   It must not be a top-level file of the time directory:
   `Adapter::removeGhostTimeDirectory` treats those as real results.
   Precedent for the registry pattern: `turbineALSource::createAngleRadField`.
   Check that the instance follows the current time when it is written.
8. Restart at t0 > 0 without a stored angle: warn once and use omega*t0 with
   the first valid omega (previous behaviour, exact for constant omega).
9. Clones must see the same state as the original. Two functions reading the
   same omega field must not collide in the registry.
10. The unconditional omega/rpm log of `value()` stays (restored on purpose in
    b12c00f). `integrate` logs the accumulated angle.

## Tasks

- [x] T1 Implement the design in `fsiOmega/`, add the test application, fix the
      documentation in the three plugin READMEs/headers and `CHANGELOG.md`.
- [x] T2 Build and run the test on SDumont (`sequana_cpu_dev`) in a separate
      checkout with its own `FOAM_USER_LIBBIN`. Never touch the library
      directory or the checkout used by the queued jobs 11794530, 11794533 and
      11794552.
- [x] T3 Independent verification of the diff (revision 1; see record).

## Acceptance (test application, exact values known)

- Constant omega: angle = omega*t to round-off.
- Linear ramp from zero: angle = a*t^2/2 within a*dt^2/2 plus round-off (first step only).
- Repeated calls in one step, and a rolled-back step repeated with a different
  omega: same result as a single pass with the final omega.
- Rollback of several steps: same result as a clean run.
- Restart with a stored angle equals the uninterrupted run, within the
  first-step integration error.
- `omegaCoeffs { fieldName other; }` is honoured.
- The test must fail against the old `integrate`.

## Record

- 2026-12-25: task opened. No OpenFOAM on the local machine.
- 2026-12-25: T1 written. T2 on SDumont, `/scratch/leahk/$USER/fsiomega-t2`, job
  11800070 (`sequana_cpu_dev`): new library 38 PASS / 0 FAIL; library from HEAD
  7ca736c with the same test, 19 FAIL (negative control). Job 11800069 failed
  only at the test link step (`platforms/$WM_OPTIONS/lib` missing from
  `LD_LIBRARY_PATH` in the job script).
- Not tested: parallel restart, collated files, a real implicit preCICE run.
- 2026-12-25: T3 on revision 1: no defect on the main path; edge cases found
  (start angle kept after a rollback with a longer step, stale stored angle when
  integrate() is skipped before a write, negative start time, weak tests).
  Revision 2 fixes the first two (samples carry the time index; writeObject
  extends the history), warns on a negative start time, documents the limits
  and adds tests. SDumont `/scratch/leahk/$USER/fsiomega-t2b`, job 11800089:
  new library 59 PASS / 0 FAIL; library from HEAD 20 FAIL.
- Revision 2 has not had a second independent review. Not committed.
