# Documentation faithful to the code

Requested by the user on 2026-12-25: all repository documentation must match
the code, including configuration keys and usage examples.

## Rule

The code is the source of truth. Every documented key, default, type name,
library name, file name and example must be checked against the source that
reads it. What cannot be verified is marked as such, not rewritten by guess.
Documentation changes only: a defect found in the code is reported, not fixed.

## Known discrepancies (review of 2026-12-25)

- Adapter: `coordinateField` and `initDelay` are read but undocumented; `rho`
  and `nu` of the FSI sub-dictionary appear only in examples; the comment on
  `restartFromDeformed` says opt-in while the default is true; the FSI-only
  fork still documents removed modules and data in places.
- Motion solver: `frozenPointsZone` and `interpolation` undocumented;
  `boundaryDecay` is documented as keys but read as positional tokens.
- Old plugin, library and type names (`solidBodyDisplacementLaplacianZone`,
  `dynamicOversetZoneDisplacementFvMesh`, `fsiOmega`, `preciceOmega`) remain in
  `.github/ISSUE_TEMPLATE/refactor.yml`, `openspec/config.yaml`,
  `docs/validation-report/{,es/}01-models.md` and `appendix-a-models.md`.
- Frame contract with the structure: see `aeroelast-frame-compatibility.md`.

## Scope

- In: root `README.md`, `rotorMotion/README.md` and its test READMEs,
  `precice-openfoam-adapter/README.md` and `docs/`, `turbinesFoam/README.md`
  and the READMEs under `turbinesFoam/` that describe usage, example and
  tutorial dictionaries, `.github/` templates, `openspec/config.yaml`,
  `AGENTS.md` (facts about layout, build and names only), plugin names in the
  validation report chapters.
- Out: sealed material (`docs/validation-report/soporte-unificado/`,
  preregistrations, thresholds, verdicts), `openspec/changes/archive/`, past
  `CHANGELOG.md` entries, `odd/tasks/` records, upstream adapter
  `CHANGELOG.md` and contribution files.

## Tasks

- [x] T1 Everything in scope except `rotorMotion/README.md` and `CHANGELOG.md`
      (owned by `rotormotion-defects.md` until it finishes).
- [x] T2 `rotorMotion/README.md` and a `CHANGELOG.md` entry, after the defect
      fixes land.
- [x] T3 Check (by the parent, partial: see record) of a sample of documented keys and examples
      against the code.

## Record

- 2026-12-25: task opened.
- 2026-12-25: T1 done (not compiled, markdownlint not available locally).
  Notable: `restartFromDeformed` was documented backwards; CHT/FF modules
  removed from the adapter docs; `pointCloud`/`coordinateField`/`initDelay`
  documented (`initDelay` is read from controlDict); turbinesFoam README: three
  augmentation models, nacelle `referenceVelocity` required. Tutorials got a
  light check only. Left unverified: second word of the `nu`/`rho` dimensioned
  entries, version badges, numeric claims that need a run.
- Code oddities found by T1 moved to `adapter-defects.md`.
- Still naming the old plugins: `openspec/specs/*`.
- 2026-12-25: T2/T3 done by the parent (the verification subagents stalled at
  start twice). Keys read by rotorMotion and by the adapter extracted with grep
  and compared with the READMEs and `docs/config.md`: all documented except
  `frozenPointsZone` and `interpolation`, now added to `rotorMotion/README.md`;
  the zone table still said the rest of the mesh deforms (it is held at zero
  since the D2 fix), corrected. Old names remain only in the migration notes.
  CHANGELOG: today's two FSI entries moved from the 2026-11-14 section to
  2026-12-25; four adapter entries added.
- Not done: key-by-key check of the turbinesFoam README and tutorials; example
  blocks were not parsed by OpenFOAM.
