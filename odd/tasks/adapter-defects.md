# precice-openfoam-adapter: defects found on 2026-12-25

Requested by the user on 2026-12-25 ("resuelve los problemas encontrados").
Found by the plugin review and by the documentation pass (`docs-fidelity.md`).

## Defects

- A1 `Allwmake`: `if ! adapter_build_command 2>&1 | tee wmake.log` tests the
  exit status of `tee`, so a wmake failure without an `error:` line passes
  (reproduced with `missing separator` in a plain sh pipeline).
- A2 `Interface.C` (location type check): `adapterInfo(..., "error-deferred")`
  is not a level `adapterInfo` knows; an invalid `locations` prints
  "[unknown info level]" and execution continues with location `none`.
- A3 `Adapter.C:164-169`: the error for `connectivity` on a location other
  than faceNodes is wrapped in `DEBUG(...)`; a release build returns from the
  configuration silently.
- A4 `FSI.C:55`: a misspelled `solverType` is silently auto-detected.
- A5 `Adapter.C:115-127`: unknown names in `modules` are ignored.
- A6 `preciceAdapterFunctionObject.C`: the `initDelay` message points to
  `preciceDict`; the key is read from the function object dictionary.
- A7 `Adapter.C`: the `setEndTime` message says the behaviour can be disabled
  in the adapter configuration; no such key exists.
- A8 `FSI.C:58-61`: comment says `restartFromDeformed` is opt-in; default true.
- A9 `ForceBase.C:152`: FIXME, no reference pressure for incompressible flow.
  Not a fix: needs an optional key (`pRef`, default 0 = current behaviour).

## Rules

- Small, separate fixes; no behaviour change for a valid configuration.
- Formatting: `precice-openfoam-adapter/.clang-format` (clang-format 11).
- Changelog: `precice-openfoam-adapter/changelog-entries/` needs a PR number;
  there is none yet, so the entry goes to the root `CHANGELOG.md` at the end,
  by the parent.

## Tasks

- [x] T1 A1-A8 (and A9 as an optional key), build on SDumont with preCICE,
      checks for the configuration errors.
- [x] T2 Set-up errors that do not stop the run; Allwmake exit status on
      undefined symbols.

## Record

- 2026-12-25: task opened.
- 2026-12-25: T1 done, not committed. SDumont `/scratch/leahk/$USER/adapter-fix-1225b`:
  build against preCICE 3.4.1 / v2506 with 0 `error:` lines and 0 undefined
  symbols (job 11800165, also the A1 forced-failure check); config checks
  serial (11800166) and 2 ranks (11800173) pass: `tests/check-config.sh`.
  A2-A5 use FatalIOError because a FatalError raised while the function object
  loads is downgraded to a warning: on the old build a bad `locations` ran on
  uncoupled, the others waited for the partner until timeout. A9: face force
  50 without `pRef`, 30 with `pRef 40`. Not exercised: compressible, v2512,
  pRef with viscous forces, clang-format 11.
- Follow-up found (T2): every other `adapterInfo(..., "error")` raised at set-up
  (missing patch, unknown data name, ...) can still leave the solver running
  uncoupled; `Allwmake` prints ERROR on undefined symbols but exits 0.
- 2026-12-25: T2 done, not committed. Mechanism: the function object catches
  `Foam::error` around its constructor and `read()`, prints it on Perr and
  exits through `UPstream::exit(1)` (MPI_Abort), independent of the `errors`
  setting of functionObjectList; A2-A5 back to plain adapterInfo errors.
  SDumont job 11800179, `/scratch/leahk/$USER/adapter-fix-t2`: build clean;
  bad locations/connectivity/solverType/module, missing patch, unknown
  read/write data, missing participant, `errors ignore|warn`, unknown region
  all stop (1 and 2 ranks); valid case couples 2 windows (face force 50/50/30
  for pRef absent/0/40); Allwmake exits 1 on undefined symbols.
- Behaviour change to know: a failed re-read of controlDict during a run now
  stops the run. Errors inside the time loop under `errors warn|ignore` are
  still swallowed by OpenFOAM, as before.
- Not exercised: compressible, v2512, clang-format 11, preCICE's own errors.
