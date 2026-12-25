# Changelog

## [Unreleased] — 2026-12-25

### Changes

#### rotorMotion: one library for the three mesh-motion plugins (breaking)

**Files:** `rotorMotion/` (new; replaces `solidBodyDisplacementLaplacianZone/`,
`dynamicOversetZoneDisplacementFvMesh/` and `fsiOmega/`), `Allwmake`, `Allclean`, `README.md`, `AGENTS.md`,
`precice-openfoam-adapter/README.md`, `turbinesFoam/src/fvOptions/turbineALSource/turbineALSource.C` (comment).

**Problem:** three libraries with long, unrelated names for one job, and a case had to load each of them.

**Fix:** one directory and one library, `librotorMotion.so`. **The old library names are gone**
(`libsolidBodyDisplacementLaplacianZoneFvMotionSolver`, `libdynamicOversetZoneDisplacementFvMesh`, `libfsiOmega`):
change `libs`, `motionSolverLibs` and `dynamicFvMeshLibs` to `rotorMotion`. The old type names still work and warn once:

| Old | New |
| --- | --- |
| `motionSolver solidBodyDisplacementLaplacianZone` (`solidBodyDisplacementLaplacianZoneCoeffs`) | `motionSolver rotorMotion` (`rotorMotionCoeffs`) |
| `dynamicFvMesh dynamicOversetZoneDisplacementFvMesh` | `dynamicFvMesh rotorOversetFvMesh` |
| `omega preciceOmega` | `omega coupledAngularVelocity` |

`boundaryDecay`, `omegaCoeffs` and the restart file `<time>/uniform/preciceOmegaAngle.<fieldName>` are unchanged.
The library links `liboverset`, also in non-overset cases. Not compiled or run; only the angle history was checked,
with a standalone g++ harness. Entries below use the paths of their date.

### Fixes

#### rotorMotion: zone boundary depended on the decomposition

**Files:** `rotorMotion/motionSolver/rotorMotionFvMotionSolver.{C,H}`, `rotorMotion/tests/displacement-frame/`.

**Problem:** zone-boundary cells were searched through internal faces only. A processor boundary along the zone
interface left them free (4 ranks against serial: 0.24 of the prescribed displacement in the points).

**Fix:** the neighbour across coupled faces is read with `syncTools::swapBoundaryCellList`; the set is built once
(and in `updateMesh`). Check `interface cut`: 0.24 before, 7e-15 after.

#### rotorMotion: DIC and GAMG failed with a prescribed deformation on overset meshes

**Files:** `rotorMotion/motionSolver/rotorMotionFvMotionSolver.{C,H}`, `rotorMotion/tests/overset-startup/`.

**Problem:** the first step stopped with a floating point exception in `DIC`. The motion solve bypasses the overset
interpolation, so strips of interpolated background cells had no coupling to any fixed value (singular blocks).
Separately, cells were pinned with `diag += VGREAT`.

**Fix:** with a zone selected, all cells outside it are also held at zero (their points never move), and the pinning
uses `fvMatrix::setValues`. Points and `cellDisplacement` of the runs that worked before are unchanged (at most
9e-304); `cellDisplacement` outside the zone is now zero by construction.

#### rotorMotion: displacement grew from step to step in parallel on overset meshes

**Files:** `rotorMotion/motionSolver/rotorMotionFvMotionSolver.C`,
`rotorMotion/tests/overset-startup/{diag_divergence.sh,divergence.py,field_growth.py,run_comparison.sh}`.

**Problem:** on an overset mesh `solve()` zeroes `cellDisplacement` but did not evaluate the processor patches, so they
kept the neighbour values of the previous step. Those feed the explicit non-orthogonal correction of the Laplacian:
with a converged motion solve the cell displacement grew every step (2.2e-5 to 1.4e-3 in five steps on 4 ranks, for a
prescribed 2.2e-5) and the flow solver diverged. Serial runs, rigid rotation and non-overset meshes were not
affected. The defect predates the fixes above; with the loose tolerance of the test it was hidden.

**Fix:** the coupled patches other than the overset patch are evaluated after the field is zeroed. On 2 and 4 ranks
(three decompositions) the displacement now equals the serial one to 2e-14 and the 50 steps complete; the stock
class with `rotorMotion` too. The test no longer excuses the 4-rank GAMG run.

#### rotorMotion: stock `dynamicOversetFvMesh` and `rotorOversetFvMesh` gave different U and p

**Files:** `rotorMotion/motionSolver/rotorMotionFvMotionSolver.C`, `rotorMotion/tests/overset-startup/`.

**Problem:** the diffusivity was built at the first solve. The stock class then created the flow fields without an
overset stencil, and its first step moved the mesh differently (deformed runs, and `kEpsilon` with rigid motion).

**Fix:** the diffusivity is built in the solver constructors, as in the stock displacement solvers. Both classes now
give identical fields (`same_classes.py`, 8 pairs differed before). Results with `rotorOversetFvMesh` are unchanged;
deformed or `kEpsilon` results with the stock class change.

#### FSI rotor: displacement frame and partner-published rotor angle

**Files:** `solidBodyDisplacementLaplacianZone/{solidBodyDisplacementLaplacianZoneFvMotionSolver.H,solidBodyDisplacementLaplacianZoneFvMotionSolver.C,README.md}`,
`fsiOmega/{preciceOmega.H,preciceOmega.C,angleHistory.H,rotorAngleField.H,rotorAngleField.C,README.md,tests/Test-preciceOmega/}`,
`dynamicOversetZoneDisplacementFvMesh/README.md`, `README.md`.

**Problem:** the motion solver places the zone at `R (x0 + d)`, so `d` must be in body components. The AeroElast
corotational rotor solver writes `R(theta) u`, in inertial components: the deformation was rotated twice. It also
publishes its rotor angle `Theta`, while the fluid integrated omega and lagged it.

**Fix:** new motion-solver key `displacementFrame`: `body` (default, unchanged) or `inertial` (`x = R x0 + d`); any
other word is a fatal IO error. **The AeroElast corotational solver needs `displacementFrame inertial;`.** New optional
`omegaCoeffs` key `angleFieldName`: the rotor angle is taken from that registry field (zero included, no fallback)
instead of integrating omega; without it nothing changes. The frame contract is in the root README. The plugins have
not been compiled or run with these changes; only the angle history was checked, with a standalone g++ harness.

#### fsiOmega: rotor angle integrated over the omega history

**Files:** `fsiOmega/{preciceOmega.H,preciceOmega.C,angleHistory.H,rotorAngleField.H,rotorAngleField.C,Make/files,README.md,runTest,tests/Test-preciceOmega/}`,
`solidBodyDisplacementLaplacianZone/{README.md,solidBodyDisplacementLaplacianZoneFvMotionSolver.H}`,
`dynamicOversetZoneDisplacementFvMesh/README.md`.

**Problem:** `preciceOmega::integrate(t1, t2)` returned `omega_now*(t2 - t1)`, and `rotatingMotion` takes the rotor angle as
`integrate(0, t)`: exact only for constant omega, twice the angle for a ramp from zero, and a mesh jump of `d(omega)*t` at
every change of omega. A clone held a non-owning pointer to the omega field. The documentation named `preciceOmegaCoeffs`
(never read; `fieldName` was silently ignored), `nameOmegaField`, `rotationAxis` and an `AngularVelocity` FSI reader that do
not exist.

**Fix:** the angle is the trapezoidal integral of the omega samples by run time, discarding samples at or after the current
time or time index (repeated calls, implicit iterations, rolled-back windows), and extended to the current time when written.
A negative start time is not supported (warning). It is shared through the `Time` registry and stored as
`<time>/uniform/preciceOmegaAngle.<fieldName>` for restart; without it at a start time above zero, a warning and
`omega*startTime`. The omega field is owned by the registry. A `preciceOmegaCoeffs` block now warns, and the documentation
gives `omegaCoeffs` and the `generic`-module `globalData` route. Behaviour change: results differ from before for any
non-constant omega.

#### Adapter: configuration errors left the solver running uncoupled

**Files:** `precice-openfoam-adapter/preciceAdapterFunctionObject.C`, `Adapter.C`, `Interface.C`, `Utilities.C`,
`modules/FSI/FSI.C`, `docs/config.md`, `tests/check-config.sh`, `tests/partner.py`.

**Problem:** OpenFOAM downgrades to a warning a `FatalError` raised while a function object loads, and `errors
ignore|warn` swallows any error there. A missing patch, an unknown data name or an invalid `locations` therefore let
the solver run on without coupling, or wait for the partner until the preCICE timeout. Three checks never fired at
all: the `connectivity` error was inside `DEBUG(...)`, an invalid `locations` used the unknown message level
`error-deferred`, and a misspelled `solverType` or an unknown name in `modules` was ignored.

**Fix:** the function object catches `Foam::error` around its constructor and `read()`, prints it and stops every rank
(`UPstream::exit`), whatever the `errors` setting. The four silent cases are now errors that list the valid values.
A failed re-read of `controlDict` during a run now stops the run. Checked on OpenFOAM v2506 with preCICE 3.4.1, on 1
and 2 ranks, with a valid case that must still couple; not checked on v2512 or with a compressible solver.

#### Adapter: optional reference pressure `pRef` for the incompressible force

**Files:** `precice-openfoam-adapter/modules/FSI/ForceBase.C`, `docs/config.md`.

**Problem:** the incompressible pressure force used the absolute kinematic pressure (a `FIXME` in the source). The
total over a closed surface is unaffected, the nodal loads sent to the structure are not.

**Fix:** optional `pRef` in the `FSI` sub-dictionary, subtracted in the incompressible pressure force only. Default
zero: results do not change unless it is set.

#### Adapter: `Allwmake` reported success on a failed build

**Files:** `precice-openfoam-adapter/Allwmake`.

**Problem:** the build step tested the exit status of `tee`, so a `wmake` failure without an `error:` line passed, and
undefined symbols printed an error but the script exited 0.

**Fix:** the `wmake` status is recorded and both cases exit 1.

#### Adapter: messages and documentation corrected to the code

**Files:** `precice-openfoam-adapter/preciceAdapterFunctionObject.C`, `Adapter.C`, `modules/FSI/FSI.C`, `README.md`,
`docs/*.md`.

**Problem:** the `initDelay` message named `preciceDict` (the key is read from the function object dictionary in
`controlDict`); the end-time message promised an option that does not exist; `restartFromDeformed` was commented as
opt-in and documented backwards (default `true`; the stored displacement is subtracted only when `false`); the
documentation still described the CHT and FF modules and omitted `pointCloud`, `coordinateField` and `initDelay`.

**Fix:** messages, comment and documentation now state what the code does.


## [Unreleased] — 2026-11-14

### Fixes

#### Validation-report overview: generated ASM breach rotors and cost-record robustness

**Files:** `turbinesFoam/validation/tools/{report_overview,report_refs}.py`, `turbinesFoam/tests/reportOverview/`,
`turbinesFoam/validation/tools/README.md`, `docs/validation-report/{README,04-validity-and-conclusions}.md` and their `es/` copies.

**Problem:** the rotors on which the ASM breaches the 3 % equivalence criterion were hand-written next to a generated range (and
the README named only 3.4 MW although ring sampling breaches on all three rotors); `run_cost.csv` written before a column was
added raised a `KeyError`; a rotor key given twice to `--iea-runs`/`--olaf-log` silently kept one run; the record mode ignored the
umask; `report_refs.py` no longer checked `Tables 2.1 and 3`.

**Fix:** `overview/asm_breach` derives the rotors per sampling from the per-rotor contrasts and the prose carries them as
markers (EN and es identical); older records read with empty cells, a record without an identity column or a repeated rotor key
exits 2; the record mode is `0666 & ~umask`; a bare integer after a dotted label is checked unless a count noun follows.

### Features

#### Viability view and overview generator of the validation report

**Files:** `turbinesFoam/validation/tools/{report_overview,run_cost,report_refs}.py`, `turbinesFoam/tests/reportOverview/`,
`turbinesFoam/validation/tools/README.md`, `docs/validation-report/{README,01-models,04-validity-and-conclusions,appendix-a-models,appendix-d-glossary-reproduction,references,reference-audit}.md`,
`docs/validation-report/figures/overview/`.

**Problem:** the verdict of the report was typed by hand in three places (README, Section 4 and the section summaries) and had drifted;
Section 4 listed limitations but not the intended uses, the size of each source of error against the +-10 % criterion, the cost of a run,
what can be reproduced or what a publication would need; the cross-references and the bibliography keys were checked once by hand and went
stale after the renumbering of Sections 2 and 3; Appendix D gave a Phase VI command without `--archive-root` and `--openfast-env` (the
quoted blockage bound then falls back to U^3 / U^2) and no command for the Spanish files; Appendix A cited code by `file:line`.

**Fix:** `report_overview.py` reads the outputs of the two section generators (and, for the cost only, the solver logs through the new reader
`run_cost.py`) and writes the cost per revolution (X0), the sensitivity and uncertainty budget (X1), the validity tables and map (X2) and the
projection width against chord and cell size (X3) to `figures/overview/`, with `summary.json` and `--update-section` blocks (`table:NAME`,
`value:PATH|FMT` over `phasevi/`, `iea/`, `overview/`) so that every number of README.md, Section 4, the Section 1 tables 1.2, 1.3 and 1.5 and
Appendix D is generator-owned. Section 4 becomes the viability view (intended-use matrix, evidence ladder, budget, cost, reproducibility,
limitations, publication routes, open items) and the README an abstract with a short regime table. `report_refs.py` fails on a `§`, Table, Fig. or
App. reference without its target, a label defined twice and a bibliography key cited but not defined or never cited (EN and `es/`); the audit
file no longer carries a hand-kept "cited in" list. Section 1 splits Table 1.2 into the production definition and the points where the IEA runs
differ (Table 1.3) and adds the width-against-chord figure; Appendix A points to symbols at one commit instead of line numbers; Appendix D.4 gives
the three generator commands with the Spanish files. Tests: `turbinesFoam/tests/reportOverview` (synthetic inputs).

#### Multi-geometry production-definition check in the validation report (IEA 3.4/15/22 MW)

**Files:** `turbinesFoam/validation/iea15mw/scripts/report_iea.py`, `turbinesFoam/tests/reportIEA/test_report_iea_multigeom.py`,
`docs/validation-report/{README,01-models,03-iea-numerical,04-validity-and-conclusions,appendix-a-models,appendix-c-iea,appendix-d-glossary-reproduction,references,reference-audit}.md`,
`docs/validation-report/figures/iea/`.

**Problem:** the report validated the Phase VI production configuration against experiment and the IEA-15 MW rotor against numerical
references only with the older IEA configuration; whether the purely numerical CFD result reproduces on other geometries with the
production definition (D&S tip, Glauert root, near-tip $F_{Cl}$) was not shown, and the generator could not read the `runs-v14` cases.

**Fix:** `report_iea.py` gains a multi-geometry step (`--iea34-root`, `--v14-iea15`, ...) that reads the 20-revolution ALM/ASM ×
ring/point cases of the 3.4, 15 and 22 MW rotors, compares each with its own OLAF and BEM-class references (Tables 3.12–3.13,
Figs. 13–14, `summary.json` key `multigeom`) and renders a still-running case as "pending" that a plain rerun fills in; pre-existing
outputs are byte-identical. Section 3.7.2 and App. C.9 report the result, including that the ASM ignores `velocitySampleRadius`
(its ring and point cases are one run).

#### Validation report of the ALM and ASM (v1.4) with two reproducible figure/table generators

**Files:** `docs/validation-report/{README,references,01-models,02-phasevi-validation,03-iea-numerical}.md`,
`docs/validation-report/figures/{phasevi,iea}/`, `turbinesFoam/validation/phaseVI/scripts/reportPhaseVI.py`,
`turbinesFoam/validation/iea15mw/scripts/report_iea.py`, `turbinesFoam/tests/reportPhaseVI/`, `turbinesFoam/tests/reportIEA/`,
`turbinesFoam/validation/tools/README.md`, `REFERENCES.md`.

**Problem:** the evidence that the ALM and the no-mesh ASM are a valid HAWT flow solver, and where they stop being one, was
spread over `odd/tasks/` notes and run directories, several of them since deleted (cleanups of 2026-10-09 and 2026-11-17), and
not referenced to the literature; there was no single document, and no tool that regenerated its numbers, for the thesis
advisor or for a publication-gap analysis.

**Fix:** `docs/validation-report/` holds the report: `01-models.md` (formulation, tip/root treatment, version history,
comparison with AeroDyn BEM, OLAF and SOWFA), `02-phasevi-validation.md` (NREL Phase VI sequences S and H) and
`03-iea-numerical.md` (IEA 15 MW and 22 MW against OpenFAST BEM/OLAF and CCBlade), a `README.md` with abstract, validity range,
limitations and conclusions, and `references.md` (one canonical key per work, *Missing from library*). `reportPhaseVI.py` and
`report_iea.py` write the figures (`figures/*/*.png`), tables (`*.md`, `*.csv`) and, for IEA, `summary.json`, and refresh in place
the `<!-- BEGIN table:NAME -->` / `value:PATH|FMT` marker blocks of sections 02 and 03, so no number of those sections is typed
by hand; both are read-only on the untracked data roots, list datasets that are missing instead of substituting numbers, and are
tested on synthetic fixtures. The report states the negative findings: Phase VI stall (power -30.6 to -85.8 % above 10 m/s),
IEA-15 ALM cp above the OLAF/BEM reference range (+6.1 % over the reported OLAF value), the ASM-over-ALM offset on IEA-15 (+7 %),
the committed `olaf-fvw` reference block imported from a 4-revolution run, and the datasets lost in the cleanups. The asm-mesh
variant is out of scope (discarded 2026-11-24). `REFERENCES.md` gains `[UAE6data]`, `[OpenFAST-AD]` and `[OpenFAST-OLAF]`; the
two generators are registered in `turbinesFoam/validation/tools/README.md`. No solver, library or case-generator code changes.

#### Stale ASM-mesh frame note removed from the alm/asm Phase VI report

**Files:** `turbinesFoam/validation/phaseVI/scripts/comparePhaseVI.py`, `turbinesFoam/tests/test_phasevi_compare.py`.

**Problem:** the base limitations still said the mesh-backed ASM-mesh path reports plane-referenced columns, so its spanwise rows are "NOT on the experiment's frame". That has been false since the chord pair is rebuilt from the element CSVs (`spanwise_frame: chord`); the sentence only reached alm/asm reports.

**Fix:** the sentence now points to `spanwise_frame` in `metrics.json`. No numbers change (asm and asm-mesh S7 outputs are byte-identical apart from this text).

#### Phase VI extension summary lists the stall cases apart

**Files:** `turbinesFoam/validation/phaseVI/scripts/summarizeExtension.py`,
`turbinesFoam/tests/test_summarize_extension.py`, `turbinesFoam/validation/tools/README.md`.

**Problem:** `summarizeExtension.py` dropped every case above 10 m/s, so in the 20-revolution matrix
(`RUN_SUFFIX` mode, where `runExtensionAnalysis.sh` skips the v1.3 `summarizeVariants.py` step) the G6 stall
cells S13/S15/S20/S25 appeared in no summary.

**Fix:** a separate `Stall limitations` table prints their P/Q/T error and drift flag; it never enters the
validation totals and is omitted when no stall directory exists. Existing tables and totals are unchanged
(differential check against the previous script on the 12- and 20-revolution analysis directories).

#### Exported nodal forces vs Phase VI taps and conservation residuals (T5)

**Files:** `turbinesFoam/validation/phaseVI/scripts/compareChordwiseCp.py`,
`turbinesFoam/validation/phaseVI/scripts/prepareT5ExportRestart.py`,
`turbinesFoam/validation/phaseVI/scripts/slurm/t5-export-restart.slurm`, `turbinesFoam/validation/phaseVI/README.md`,
`turbinesFoam/tests/test_compare_chordwise_export.py`, `turbinesFoam/tests/test_prepare_t5_export_restart.py`.

**Problem:** the blade-surface fsi export (area-uniform vs pressure-weighted nodal forces) had no check against the
Phase VI pressure taps, and no report of how well the nodal forces and moments conserve the element force and moment.

**Fix:** `compareChordwiseCp.py --export-run LABEL=RUN_DIR` (with `--moment-ref`, `--rho`, `--cp-bins`, `--times`,
`--blade`) converts the exported face forces to Cp at the five stations (RMS per surface, suction peak, x_cp, cn vs taps)
and writes per-element force/moment conservation residuals; `prepareT5ExportRestart.py` + `t5-export-restart.slurm`
restart the H7 asm-mesh state with either export (no preCICE). Default behaviour of the script is unchanged
(`--alm-dir` stays required unless `--export-run` is given). The restart rewrites relative `#include` paths of
`system/` as absolute paths against the source case (job 11745000 failed on the copied polar include); a missing
include target exits 2 before anything is written.
Export nodes join the station row with the nearest element station (first minimum on a tie, as
`bladeSurfaceSampler::buildPartition`): the node `station` column is the node's own span coordinate, so the exact
match the synthetic fixture allowed failed on the real H7 export.

#### Blade node CSV written whenever writeNodePerf is on; live deformation-copy check (T18)

**Files:** `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSource.{H,C}`, `turbinesFoam/README.md`,
`turbinesFoam/tests/test_fsi_femshell_fluid.py`, `turbinesFoam/validation/fsi-smoke/scripts/compare_femshell_exports.py`,
`turbinesFoam/validation/fsi-smoke/dummy-solid/solverdummy.cpp`, `turbinesFoam/validation/fsi-smoke/scripts/slurm/iea-smoke.slurm`.

**Problem:** the node CSV was written only when `writePerf` and `writeNodePerf` were both on; IEA blades 2/3 set
`writePerf false`, so the `deformationFrom` copy could not be checked in a live run.

**Fix:** the node CSV follows `writeNodePerf` alone (station CSV still follows `writePerf`; cases with `writeNodePerf
true; writePerf false;` now also get the node file). `compare_femshell_exports.py --copy-check` verifies blades 2/3;
dummy `--kspring`. Live IEA-15 run 11743489: blades 1-3 placed within 3.6e-6 m (STL float floor) vs 1.1e-2 m without u.

#### Pressure export: bounded kappa (T10)

**Files:** `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSource.{H,C}`, `turbinesFoam/README.md`,
`turbinesFoam/tests/test_fsi_pressure_export.py`.

**Problem:** the pressure-weighted export scales the table Cp by kappa = normalE/sumNormal, which has a pole where
sumNormal crosses zero (IEA-15 elements 135-136 implied 7.4 q and 95 q).

**Fix:** kappa/q (about cn_polar/cn_table) must lie in [1/maxKappaRatio, maxKappaRatio] (default 4, key must be >= 1);
outside, the element falls back to the area split with the counted reason `kappaRange`. Station CSV gains `kappa`,
`kappa_q`. In-range elements bitwise unchanged.

#### Conservative cosine kernel for the blade-surface deposit (T17)

**Files:** `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSampler{.H,.C,I.H}`, `turbinesFoam/README.md`,
`turbinesFoam/tests/test_conservative_kernel.py`, `turbinesFoam/validation/iea15mw/tools/generate_case.py`,
`turbinesFoam/validation/iea{15,22}mw/case/system/fvOptions.ASM-MESH`, `turbinesFoam/validation/fsi-smoke/scripts/prepare_iea_case.sh`,
`turbinesFoam/tests/test_iea{15mw,22mw}_case.py`.

**Problem:** the cosine deposit `F w_c / V_c` is neither volume-weighted nor renormalised: across a refinement interface
it deposits 0.8x to 4.6x the node force (IEA-15 blade total 1.43-1.63x, T16).

**Fix:** opt-in `kernel cosineConservative` (`f_c = F w_c / Sum(w V)`, denominator reduced across ranks; zero-support
nodes counted): conservation 1.8e-16 serial, 2.9e-16 on 2 ranks. Default `cosine` bitwise unchanged; IEA asm-mesh cases
use the conservative kernel.

#### Blade surface span placement for frame-f surfaces; IEA cases read the blade in frame f (T15)

**Files:** `turbinesFoam/src/fvOptions/axialFlowTurbineALSource/axialFlowTurbineALSource.C`, `turbinesFoam/README.md`,
`turbinesFoam/validation/iea{15,22}mw/tools/{generate_case.py,stage_blade_stl.py}`, `iea15mw/tools/stl_frame_compare.py`,
`turbinesFoam/validation/iea{15,22}mw/case/system/fvOptions.ASM-MESH`, `turbinesFoam/tests/test_surface_span_placement.py`,
`turbinesFoam/tests/test_iea{15mw,22mw}_case.py`, `turbinesFoam/tests/test_iea22_blade_stl.py`.

**Problem:** for `surfaceFrame bladeRoot` the injected span was `tipPoint - rootPoint` of the ALM elements, which already
carry prebend/sweep/cone, so a frame-f STL (prebend baked in) was placed up to 1.4 m chordwise / 4.4 m normal off the
element line at the IEA-15 tip; the legacy IEA STL (case frame, +x chord) was read as canonical (+y chord), i.e. turned
90 deg and mirrored; and the Glauert end-effect `exp(.../sin(phi))` raised SIGFPE when phi -> 0.

**Fix:** `bladeRoot` injects the coned radial span (canonical unchanged, bitwise); IEA staging converts the legacy STL to
frame f `(-x, y, z - hubRadius)` and the asm-mesh cases render `surfaceFrame bladeRoot`; guarded Glauert argument
(bitwise identical whenever the old expression was finite). All earlier IEA asm-mesh results are superseded.

#### fem-shell FSI exchange contract (T13)

**Files:** `turbinesFoam/src/fvOptions/nacelleSurface/{surfaceSamplerBase.{H,C},surfaceSamplerBaseI.H,nacelleSurfaceSampler.C}`,
`turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSampler.C`, `turbinesFoam/src/fvOptions/turbineALSource/turbineALSource.{H,C}`,
`turbinesFoam/src/fvOptions/{axialFlowTurbineALSource,crossFlowTurbineALSource}/*.C`, `turbinesFoam/README.md`,
`turbinesFoam/validation/fsi-smoke/` (dummy solid, `precice-config-femshell.xml`, `wire_case.py`, `check_coupling.py`),
`turbinesFoam/tests/test_fsi_femshell_{fluid,wiring}.py`.

**Problem:** the AeroElast structural solver (fem-shell) registers one blade in its frame *f* at theta=0, reads forces in
inertial axes and applies R^T(theta), writes the elastic displacement R(theta)u and publishes Theta/AngularVelocity; the
OpenFOAM side exchanged the placed global cloud and global forces and integrated its own azimuth.

**Fix:** opt-in `fsi { contract femShell; }` (default `legacy`, bitwise unchanged): frame-*f* vertex cloud, forces
`R_s(th)(Q(th)R_1)^T F`, displacement `u = R_s(th)^T d` placed with the rigid rotation; `deformationFrom blade1` for
blades 2/3; turbine `fsiRotor { thetaField; omegaField; }` drives the azimuth from the solid Theta. Dummy solid,
preCICE config and wiring gain the matching `--contract femshell` mode.

#### IEA rotors turn the physical way (T11)

**Files:** `turbinesFoam/validation/iea{15,22}mw/tools/{generate_case.py,blade_geometry.py}`,
`turbinesFoam/validation/iea{15,22}mw/case/system/fvOptions*`, `turbinesFoam/validation/iea{15,22}mw/README.md`,
`turbinesFoam/validation/iea15mw/PROVENANCE.md`, `turbinesFoam/tests/test_iea_rotation_sense.py`,
`turbinesFoam/tests/test_iea{15mw,22mw}_case.py`, `turbinesFoam/tests/test_iea15mw_nacelle.py`.

**Problem:** the rendered IEA rotors used an upwind rotor axis, so they turned counter-clockwise seen from upwind: the
mirror image of the real rotor (and of the fem-shell frame), which a rotation cannot map to the structural mesh.

**Fix:** the rotor axis is the downwind axis (clockwise seen from upwind); cone `-4`, prebend, sweep, curve angle and
tower overhang signs follow. Earlier IEA runs are aerodynamically equivalent mirror images.

#### Blade surface in the fem-shell frame; FSI cloud keeps the placement (T12)

**Files:** `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSampler{.H,.C,I.H}`,
`turbinesFoam/src/fvOptions/nacelleSurface/surfaceSamplerBase{.H,.C,I.H}`, `turbinesFoam/README.md`,
`turbinesFoam/tests/test_blade_surface_frame.py`.

**Problem:** the blade STL had to be in the canonical generation frame (+y chord), while the fem-shell/WindIO v2 mesher
writes the blade frame *f* (+x chord, +z span from the root); and in FSI runs `fsiUpdateGeometry` rebuilt the centroids
from the raw file points, undoing the placement (cone, azimuth, hub offset).

**Fix:** `surfaceFrame canonical|bladeRoot` (default `canonical`, bitwise unchanged) with `surfaceRootOffset` (hub
radius, required with `bladeRoot`); the raw -> global placement is one affine map used for the flow centroids and the
FSI vertex cloud at every step. Unknown frame or missing offset is fatal.

#### FSI smoke on IEA rotors: three-blade wiring, pressure tables and export comparison (T7)

**Files:** `turbinesFoam/validation/fsi-smoke/scripts/{wire_case.py,prepare_iea_case.sh,slurm/iea-smoke.slurm}`,
`turbinesFoam/validation/fsi-smoke/README.md`, `turbinesFoam/validation/tools/compare_fsi_exports.py`,
`turbinesFoam/tests/test_fsi_smoke_conservation.py`, `turbinesFoam/tests/test_compare_fsi_exports.py`, `tools/analysis_gap.py`.

**Problem:** the FSI smoke bench was Phase VI shaped. On a three-bladed IEA case `wire_case.py --blades 1` removed blade2 and
left blade3 inheriting blade1's `fsi` block (a second sampler with the same field names); the pressure export had to be
wired by hand; there was no driver for an IEA run and no tool to compare the per-element moment and blade torsion of the
area-uniform and pressure-weighted exports.

**Fix:** every uncoupled blade gets `#remove fsi;` after its inheritance; `--keep-unwired` keeps blade2 with `--blades 1`;
`--pressure-tables DIR` adds `forceDistribution pressure` with `cpTables`/`cpStations` from the directory. Default wiring
is unchanged. `prepare_iea_case.sh` builds a run from a rendered IEA asm-mesh run, `iea-smoke.slurm` runs the uniform
and pressure exports one-way (dummy zero rigid motion) and `compare_fsi_exports.py` compares them from the dummy trace.

#### FSI pressure export: per-element airfoil tables and isolated-gap interpolation (T6b)

**Files:** `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSource.{H,C}`,
`turbinesFoam/validation/tools/airfoil_cp_stations_to_foam.py`, `turbinesFoam/validation/phaseVI/scripts/cpTableToFoam.py`,
`turbinesFoam/validation/iea{15,22}mw/data/airfoil-cp/` (`stations_airfoils.foam`, IEA-22 `FFA-W3-211_cp.foam`),
`turbinesFoam/tests/test_fsi_station_tables.py`, `turbinesFoam/tests/test_chordwise_cp_sides.py`,
`turbinesFoam/tests/chordwiseCpSides/`, `turbinesFoam/validation/tools/tests/test_cp_stations_and_gap_fill.py`.

**Problem:** the pressure export took one `cpTable` per blade, so a blade with several airfoils (IEA-15/22) could not use per-airfoil tables;
and a single unconverged XFOIL alpha row ended the table's `validAlpha` (IEA-22 FFA-W3-211: 8 deg at Re 15 M, valid range -8..7).

**Fix:** `fsi { cpTables {...}; cpStations "..."; }` selects, per element, the station nearest to its `rootDistance`, evaluates both airfoils
and blends Cp_upper/Cp_lower with the station weight; if either needed airfoil has no table the whole station falls back to the corrected
area split, counted `mixedTable` (one table-less airfoil) or `noTable` (both). `cpTable` alone is unchanged. `cpTableToFoam.py` interpolates a
single unconverged row bracketed by converged rows at most 1 deg away (`--fill-gap DEG`, off by default, 1 in `windio_airfoils.py tables`; listed in `interpolatedRows`); IEA-22 FFA-W3-211 is now
valid -8..16 (S809 and all other tables byte-identical). `airfoil_cp_stations_to_foam.py` converts `stations_airfoils.csv`.
The `chordwiseCpSides` test driver gained `-alpha` (negative angles).

### Bug fixes

#### OLAF reference block of the spanwise store re-imported from the converged 15-revolution run

**Files:** `turbinesFoam/validation/iea15mw/analysis/spanwise-references.csv`,
`turbinesFoam/validation/iea15mw/scripts/import_olaf_reference.py`, `turbinesFoam/validation/iea15mw/scripts/report_iea.py`,
`turbinesFoam/tests/test_import_olaf_reference.py`, `turbinesFoam/tests/importOlafReference/`,
`turbinesFoam/tests/reportIEA/test_report_iea.py`, `turbinesFoam/validation/iea15mw/README.md`,
`docs/validation-report/{README,03-iea-numerical}.md`, `docs/validation-report/figures/iea/`.

**Problem:** the `olaf-fvw` block of `analysis/spanwise-references.csv` carried the note "converged 15-revolution run" but had
been imported from `reference/olaf-rated/` (TMax 32 s, 4 revolutions, rotor Cp 0.5897), not from `reference/olaf-15rev/` (TMax
120 s, 15 revolutions, Cp 0.5312). The importer's note was a fixed string and its default source was the wrong directory, so
nothing tied the label to the file read. Band means on r/R 0.3-0.9 of the stored block were +6.6 % (alpha), +4.2 % (c_x) and
+10.9 % (c_y) above the converged run; any ratio against `olaf-fvw` taken from the store inherited that offset.

**Fix:** the block was re-imported from `reference/olaf-15rev/spanwise_olaf.csv` (150 rows; every other source is byte-identical,
CRLF kept). `import_olaf_reference.py` now defaults to `olaf-15rev` and derives the note from the source directory (name, `TMax`
of its `*.fst` and revolutions at the rated rpm, wind speed, rpm and averaging window of the `OLAF` row of `rotor_summary.csv`);
a run directory without those files exits 5 (`EXIT_PROVENANCE_MISSING`) instead of being labelled by guesswork.
`report_iea.py` gains `--store FILE` (default `<data-root>/analysis/spanwise-references.csv`; an absent file exits 2) and the
`olaf_store_vs_15rev` table is now a provenance check that must show zero difference; section 03 of the validation report was
regenerated and its prose, and the limitation in the report README, now state that the store was corrected (2026-11-24). Run
`import_olaf_reference.py` again from `olaf-15rev` to refresh. Consumers whose output changes against the corrected block:
`compare_spanwise.py --references` and `band_ratio_vs_reference.py --source olaf-fvw` (the `olaf-fvw` columns only); the plots
and the CCBlade block are unaffected. The main checkout's copy of the store, on `feat/phasevi-paper-yaw-pilot`, still holds the
old block until that branch picks up this commit.

#### Blade-surface `chord_fraction` registered against the element quarter-chord axis (T20)

**Files:** `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSampler.C`,
`turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSampler.H`,
`turbinesFoam/validation/phaseVI/scripts/slurm/t20-registration.slurm`.

**Problem:** in the canonical frame the sampler took its span axis from the injected tip - root
element points. Those points sit `(chordMount - 0.25)` chords off the quarter-chord axis, so a
chordMount or chord change along the blade tilts the axis in the rotor plane (Phase VI 0.0081 rad).
The STL sections then landed up to 0.10 chord off the element line, growing with r. `chord_fraction`
went negative at the leading edge (-0.113 at the Phase VI tip), and the pressure export clamped those
lower-surface faces to the x/c = 0 table row (suction instead of stagnation).

**Fix:** the span axis is rebuilt from the first and last element quarter-chord points, which pitch
leaves fixed. A `bladeRoot` surface or an explicit `bodyAxis` keeps its own axis. A new optional
dictionary key `reportRegistration` (default `false`) prints the per-element `chord_fraction` range
and the in-plane offset. On the H7 restart the angle went from 0.0078-0.0081 rad to below 7e-5 rad,
and every patch now spans [0.0000, 1.0005].

#### `actuatorLineElement::pitch()`: pivot offset now scaled by the chord length

**Files:** `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorLineElement.C`,
`turbinesFoam/tests/test_element_pitch.py`, `turbinesFoam/tests/elementPitch/`.

**Problem:** the pitch pivot was `position + chordDirection*(chordMount - chordFraction)`, a fraction of the chord used
as metres (`chordDirection` is a unit vector), so for `chordMount != 0.25` and a chord length other than 1 m the element
rotated about the wrong point and its position was off by `2 sin(theta/2)|chordMount - 0.25||1 - c|` (at most 17 mm on
Phase VI, 0.25-0.34 m at the IEA-15/22 circular root with the setup twist pitch). Chord direction, span direction and
elements with `chordMount == 0.25` were unaffected. `bladeSurfaceSource` and `actuatorSurfaceElement` already used the
chord-scaled pivot.

**Fix:** the offset is `(chordMount - chordFraction)*chordLength` along the unit chord direction. Test: one element
pitched about the analytic pivot for several mounts, chords and directions (10 cases, 4 failed before the fix).

#### Asm-mesh FSI export: per-vertex force in newtons in the incompressible path

**Files:** `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSource.C`,
`turbinesFoam/tests/test_fsi_force_units.py`, `turbinesFoam/validation/fsi-smoke/README.md`.

**Problem:** with the `fsi` block, `surfaceForces` (the preCICE point-cloud force) carried the per-unit-density node
share (m^4/s^2) in the incompressible solvers: `rhoRef` was applied only to the node CSV / station forces, not to the
field handed to `writeForceField`. The structure received `F/rho` (global frame, correct frame, wrong units).
The compressible overload was already in newtons.

**Fix:** the exported copy is scaled by the sampler's `rho` (incompressible overload only); the flow deposition is
untouched and the `fsi` block absent exports nothing, flow unchanged. Test: AFTAL fixture with `rho 2.5`, vertex sum =
rho x element force in the global frame.

### Features

#### Asm-mesh FSI export: pressure-weighted nodal forces conserving element force and pitching moment (opt-in)

**Files:** `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSource.{C,H}`,
`turbinesFoam/src/fvOptions/nacelleSurface/surfaceSamplerBase.{C,H}`,
`turbinesFoam/validation/fsi-smoke/scripts/check_coupling.py`,
`turbinesFoam/tests/{test_fsi_pressure_export.py,test_fsi_smoke_conservation.py}`, `turbinesFoam/README.md`,
`turbinesFoam/validation/fsi-smoke/README.md`.

**Problem:** the exported `surfaceForces` split each element force by face area: the force was conserved per element but
the pitching moment was not (cm was never imposed) and the chordwise/upper-lower load had no relation to the airfoil
pressure, which a shell structure reacts to (`odd/tasks/fsi-surface-pressure-forces.md`, T4).

**Fix:** `fsi { forceDistribution areaUniform|pressure; cpTable ...; }` (default `areaUniform`, bitwise the previous
export, flow and every default output unchanged). `pressure` weights the face forces by `-Cp A n` from the airfoil table
(`chordwisePressureTable::sideProfileAt` at the element alpha and Re, per face chord fraction and side), spreads the
tangential remainder by area and applies the minimal-norm correction `d_i = A_i (lambda + mu x r_i)` so the patch sum
equals the element force and its moment about the quarter chord equals the element pitching moment (cm), to roundoff.
Fallbacks (table status, no table, zero normal load, wrong-signed scale, singular patch) give the area split corrected
to the same constraints and are counted by reason. Only the exported copy changes, never the deposition. The station CSV
gains `pivot_x..z,mx..mz,cp_used,cp_reason` and the node CSV `exp_fx..fz` in this mode; `fsi.debugPrecision` sets the
significant digits of the debug trace (default 6, unchanged). `check_coupling.py --elements` reads the station CSV
(SI, quarter-chord pivot) when there is no element CSV. Tests: `test_fsi_pressure_export.py` (16, per-patch force and
moment, table shape, fallbacks, default bitwise), two station-CSV cases in `test_fsi_smoke_conservation.py`.

#### chordwisePressureTable: Cp_upper / Cp_lower accessor at (x/c, alpha, Re)

**Files:** `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/chordwisePressureTable/chordwisePressureTable.{C,H}`,
`turbinesFoam/validation/phaseVI/scripts/cpTableToFoam.py`, `turbinesFoam/tests/{chordwiseCpSides,test_chordwise_cp_sides.py}`,
`turbinesFoam/validation/phaseVI/README.md`.

**Problem:** the table exposed only strip fractions of dCp = Cp_lower - Cp_upper, so the FSI surface-force export
(`odd/tasks/fsi-surface-pressure-forces.md`, T4) could not ask for the pressure of either side at an arbitrary chord
fraction.

**Fix:** the table already stores both rows per alpha (format unchanged, the committed S809 table regenerates byte for byte
from its CSV); the class now keeps them and adds `sideProfileAt(...)` (a `sideProfile` with `cpUpper(x/c)`, `cpLower(x/c)`,
`cnInt()`) and `cpSides(...)`, with the same interpolation (alpha linear, log Re linear) and statuses as `stripWeights`.
`stripWeights` is unchanged (bracketing factored into a shared helper; outputs identical to the previous library on the S809
table). Python references `cn_int` / `cp_at` in `cpTableToFoam.py`. Additive, no solver path calls it yet.


#### ASM chordwise pressure deposition from a tabulated airfoil shape (opt-in)

**Files:** `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/chordwisePressureTable/` (new),
`.../actuatorSurfaceElement.{C,H}`, `turbinesFoam/src/Make/files`,
`turbinesFoam/validation/phaseVI/scripts/{cpTableToFoam,applyChordwisePressure,compareChordwiseCp}.py`,
`.../scripts/runPhaseVI.sh`, `.../scripts/slurm/asm-chordwise-smoke.slurm`,
`.../data/airfoil-cp/S809_Re1M_cp.foam`, `turbinesFoam/tests/{asmChordwiseShape,asmChordwisePressure}/`.

**Problem:** the actuator surface element split the element force uniformly over its chordwise strips, so the ASM
carried no chordwise pressure distribution (centre of pressure fixed at mid-chord).

**Fix:** the profile-data block `chordwisePressure { active on; table ...; }` makes the element deposit the normal
force with the strip fractions of the tabulated Cp_lower - Cp_upper at the effective alpha (and Re), summing to the
element force to roundoff; outside the validity range (alpha, non-converged gap, Re, low load) it falls back to the
uniform split and counts the fallbacks. The tangential force stays uniform. Absent block: byte-identical results
(checked on the asmChordwisePressure case against the previous library). Per-element strip fractions go to
`postProcessing/actuatorLineElementsChordwise`; `compareChordwiseCp.py` reads them. `runPhaseVI.sh --chordwise-pressure on`
enables it in a rendered ASM run.

### Documentation

#### Phase VI v1.4 load validation: closure, H5/H6 window and registered tools

**Files:** `turbinesFoam/validation/phaseVI/README.md` ("Validation status (v1.4)"),
`.../scripts/{runExtensionAnalysis.sh,summarizeExtension.py}`, `.../tests/test_summarize_extension.py`,
`turbinesFoam/validation/tools/README.md`, `tools/analysis_gap.py`, `tools/tests/test_analysis_gap.py`.

**Problem:** the v1.4 validation matrix (36 runs, S/H/I/T/U/J x 5-10 m/s) had no statement of the frozen configuration
or its limits, the H5/H6 cells carried a cp drift flag (rev 4..12 spread 2.1 %/1.4 % > 1 %, not cleared by the 4..20
reruns), and `summarizeSpanwise.py`, `summarizeExtension.py` and `compareChordwiseCp.py` were not registered.

**Fix:** README section with the frozen configuration (ALM v1.4 = `tip-pitch-dag-sorensen-neartip`; ASM v1.4 uniform split,
equivalent to the ALM at H7/S7; deposited chordwise shape experimental opt-in), the matrix verdicts as recorded (power within
+-10 % in 26/36, blade thrust 29/36, cn 113/180; failures at the 8-9 m/s stall onset and J 5/6 m/s), the reproduction commands
and a limits table (root, stall above ~10 m/s, tip, blockage, gauge radius, probe upwash, yaw). The H5/H6 reruns are
reprocessed over rev 12..20 (8 revolutions discarded at the window start instead of relaxing the threshold; flag clears,
cp spread 0.13 %/0.08 %; totals unchanged). `summarizeExtension.py` lets a `-r20` rerun supersede its 4..12 base in the
matrix and the totals (1 test, RED then GREEN). The three tools are in the validation tools README and in
`KNOWN_TOOLS`/`TOOL_COVERAGE` (1 test).

## [Unreleased] — 2026-10-01

### Documentation

#### Central bibliography and in-code citations for the implemented models

**Files:** `REFERENCES.md` (new), `README.md`, `turbinesFoam/README.md`,
`turbinesFoam/src/fvOptions/{axialFlowTurbineALSource,actuatorLineSource,bladeSurface,nacelleSurface}/**`,
`turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/{actuatorLineElement,actuatorSurfaceElement}.{C,H}`,
`.../actuatorLineElement/dynamicStallModels/LeishmanBeddoes*/*.H`, `.../addedMassModel/addedMassModel.{C,H}`.

**Problem:** no central bibliography; Dag & Sorensen, Glauert/Prandtl, Shen, the Leishman-Beddoes classes, added mass,
Du-Selig, Chaviaropoulos-Hansen, Lindenburg, the projection epsilon (Massie/Mendoza) and the actuator-surface
"paper Eq. 8/18" had no complete citation (authors, journal, year, DOI, equation numbers) or an unidentified one.

**Fix:** `REFERENCES.md` lists every model with a `[Key]`, full citation, DOI/report number, implementing path and
equations used, plus a "Not yet verified" list; code comments carry `[Key]` + citation + equation numbers; the Shen
sign convention (`g = exp(-c1 (B lambda - c2)) + 0.1`, `c1 = 0.125`, `c2 = 21`) is documented. Comments and
documentation only: the C++ diff is identical to HEAD once comments are stripped; no behaviour change.

### Bug Fixes

#### Phase VI yaw/pitch extractor: no duplicated plane-of-rotation columns

**Files:** `turbinesFoam/validation/phaseVI/scripts/extractYawPitchReference.py`, `turbinesFoam/tests/test_element_residuals.py`.

**Problem:** the spanwise schema of `extractUAE6Reference` already carries `cth, ctq, qnorm_pa`, and the yaw/pitch
extractor appended them again, so a regeneration would write them twice and its schema no longer matched the
committed `data/experiment/yaw-pitch/*_spanwise.csv` (tests `test_schema_prefix_matches_committed_sequence_tables`
failed). Separately, the static element-CSV header test predated the optional near-tip columns.

**Fix:** enriched columns are appended only when missing (committed tables unchanged); the header test checks the
always-written columns and the near-tip columns as a conditional append.

### Features

#### Phase VI: Model Definition v1.4 (v1.3 + near-tip correction F_Cl) adopted as the definition of record

**Files:** `turbinesFoam/validation/phaseVI/config/{model-definition.yaml,model-definition-v1.3.yaml,model-variants.yaml}`,
`turbinesFoam/validation/phaseVI/scripts/{checkModelDefinition,summarizeVariants}.py`,
`turbinesFoam/validation/phaseVI/README.md`, `README.md`,
`turbinesFoam/tests/{test_model_definition_check,test_model_variants}.py`,
`odd/tasks/validation-model-definition-v1-4-record.md`.

**Problem:** the owner adopted the Trigaux et al. (2024) near-tip virtual-camber correction on the v1.3 ALM
(2026-11-11, `odd/tasks/tip-model-analysis.md` L20) after T14/T16: tip c_n error at S U7 +26.2 -> +7.9 %, and +0.5..+5.9 %
at r/R 0.95 for S6, S8, H7 (S5 -6.6 %), at a known cost of 2.2-2.8 % power (S8 P -7.8 -> -10.4 % leaves the R3 band). The
definition of record, the checker and the registry were still v1.3.

**Fix:** `config/model-definition.yaml` is v1.4 (`nearTipCorrection.active` on plus its model, table, kernel and sigma
constants, all certified); v1.3 is frozen as `config/model-definition-v1.3.yaml` and stays reproducible with
`--variant v1.3`. Registry variant `v1.4` has the flags of `tip-pitch-dag-sorensen-neartip` (the arm run in T14/T16, code
`6f27aad`) and `variant_definition(base, 'v1.4')` equals the record (test). The checker defaults to the record
(`CONFORMS v1.4`); `summarizeVariants.py` uses v1.4 as baseline and resolves an unlabelled run conforming to both
`v1.4` and its identical registry twin to the record. Stall (extrapolation of F_Cl beyond alpha 3-7 deg) is documented as a
limitation, not validation. Tests: new v1.4/v1.3 composition, frozen-v1.3, constant-certification and identification
tests; existing tests that relied on the record being v1.3 now pin v1.4.

#### Phase VI: renderer default is the v1.4 record (near-tip correction on)

**Files:** `turbinesFoam/validation/phaseVI/tools/generate_case.py`, `turbinesFoam/validation/phaseVI/scripts/runPhaseVI.sh`,
`turbinesFoam/validation/phaseVI/scripts/slurm/{v1-2-evaluation,v1-2-lag,v1-2-run,v1-2-small-eps,variant-run}.slurm`,
`turbinesFoam/validation/phaseVI/case/system/{fvOptions.ALM,fvOptions.ASM,fvOptions.ASM-MESH,trigaux2024_tableC.csv}`,
`turbinesFoam/validation/phaseVI/README.md`, `turbinesFoam/README.md`,
`turbinesFoam/tests/{test_phasevi_near_tip_default,test_phasevi_pitch_reference}.py`.

**Problem:** the v1.4 adoption left the renderer default at `--near-tip-correction off`, so a plain `runPhaseVI.sh` /
`generate_case.py` render was v1.3 and `test_runner_default_is_the_record_and_forwards_the_reference` failed (the
checker reported `CONFORMS v1.3`/`NON-CONFORMING` against the record).

**Fix:** as for v1.3 (`988fee6`), the default render is the record: `--near-tip-correction` defaults to on (the generator
constants are the record's `TrigauxVirtualCamber`, `system/trigaux2024_tableC.csv`, `kernel "3D"`, `sigmaOverC 0.25`;
`off` renders nothing). The committed `case/system/fvOptions.*` twins are re-rendered (`generate_case.py --check` passes)
and the table is staged in `case/system/`. The v1.2 launchers and `variant-run.slurm` pin `--near-tip-correction off`
before the registry flags, so variant renders are byte-identical: sha256 of the full render tree before/after for `v1.3`,
`tip-pitch-dag-sorensen-neartip`, `v1.4`, `shen-tip` and `v1.2` are unchanged. A plain render now reports `CONFORMS v1.4`.
`paper-yaw-2021` calls the renderer function directly (default off) and is unaffected.

#### Phase VI: pitch sequences T/U/J/I with a `run.json` pitch audit

**Files:** `turbinesFoam/validation/phaseVI/tools/generate_case.py`, `turbinesFoam/validation/phaseVI/scripts/{runPhaseVI.sh,compareYawPitch.py}`,
`turbinesFoam/tests/test_phasevi_pitch_sequence.py`, `turbinesFoam/validation/phaseVI/README.md` (commit `976f9e6`).

**Problem:** the ALM could only be run at the Sequence S collective pitch (the Sequence S pitch), so the measured pitch
sequences T (2 deg), U (4 deg), J (6 deg) and I (0 deg) of the yaw/pitch archive had no ALM counterpart, and nothing
stopped a comparison against the wrong pitch.

**Fix:** `generate_case.py --pitch-deg` and `runPhaseVI.sh -s T|U|J|I` (ALM only, run id `-seq<T>`) render the S case at the
sequence pitch; `run.json` records `pitch_deg`; `compareYawPitch.py --pitch P` exits 5 when it differs from the run.
15 new tests; the Sequence S render is byte-identical.

#### Phase VI: Sequence H kinematics at 6 and 8 m/s

**Files:** `turbinesFoam/validation/phaseVI/config/case.yaml`, `turbinesFoam/validation/phaseVI/tools/case_config.py`,
`turbinesFoam/tests/{test_phasevi_h_speeds,test_phasevi_case}.py` (commit `5a25acd`).

**Problem:** the H kinematics table held 5, 7 and 10 m/s only, so `-s H -u 6` and `-u 8` failed at render time (the first
H6/H8 jobs 11725947/8 died there).

**Fix:** archive-derived rows `h0600000` (TSR 6.299, 71.765 rpm) and `h0800000` (TSR 4.739, 71.995 rpm) were added and
accepted by the config validator; 66 focused tests pass.

#### IEA-15/IEA-22 spanwise comparison: tangential force in the rotor-plane frame

**Files:** `turbinesFoam/validation/{iea15mw,iea22mw}/{scripts/compare_spanwise.py,README.md}`,
`turbinesFoam/tests/{test_compare_spanwise.py,test_iea22_compare_spanwise.py}`.

**Problem:** the AeroDyn/OLAF reference store holds chord-frame `BNCn`/`BNCt`, while the ALM element
`c_ref_n`/`c_ref_t` are the rotor-plane pair `Cx`/`Cy`; the reported c_t ratio divided `Cy` by `Ct` and was
only "informational", so the ALM-OLAF power gap could not be located along the span.

**Fix:** AeroDyn sources are rotated to the plane, `Cx = Cn cos(theta) - Ct sin(theta)`, `Cy = Cn sin(theta) + Ct cos(theta)`,
`theta = twist + pitch` (`--pitch`); IEA-22 adds an integral check (torque/thrust from the spanwise forces against
the run metrics, closes within 1.3 %) and a per-band torque-gap table. c_n output is unchanged.

#### Phase VI near-tip functions: stall cells and BEM stall references

**Files:** `turbinesFoam/validation/phaseVI/{scripts/applyNearTipFunctions.py,analysis/near-tip-functions/REPORT.md}`,
`turbinesFoam/tests/test_near_tip_functions.py`.

**Problem:** the offline Trigaux tool knew only S5-S8 and H7 and exited when a model had no run, so the stall
regime could not be assessed.

**Fix:** `--cells` also accepts S10, S13, S15, S20, S25 (default unchanged, outputs byte-identical); a model with no
run for a cell is skipped with a message instead of exiting 2 (also for the default cells). AeroDyn BEM references
at S 10-25 m/s were run with the existing `aerodyn.slurm`.

#### Actuator line: opt-in near-tip virtual-camber correction (Trigaux et al. 2024, F_Cl)

**Files:** `turbinesFoam/src/fvOptions/{actuatorLineSource/actuatorLineSource.C,actuatorLineSource/actuatorLineElement/actuatorLineElement.{C,H},axialFlowTurbineALSource/axialFlowTurbineALSource.C}`,
`turbinesFoam/validation/phaseVI/{tools/generate_case.py,scripts/{runPhaseVI.sh,checkModelDefinition.py},config/{model-variants,model-definition,model-definition-v1.2}.yaml,README.md}`,
`turbinesFoam/tests/{test_near_tip_correction.py,test_model_variants.py,nearTipCorrectionCase/}`, `turbinesFoam/README.md`.

**Problem:** every lifting-line-class model (ALM + Dag & Sorensen, OLAF, BEM) over-predicts the Phase VI c_n at r/R 0.95
(+20 to +26 % at S U7) with the same polar; the shared part is the "virtual camber" of the real wing near the tip, absent from
line models (Trigaux et al. 2024, JFM 989:A1; thesis App. C: `F_Cl` is kernel-independent). Applied offline it brings 4 of 5 cells
inside 10 % (`odd/tasks/tip-model-analysis.md` L9-L11).

**Fix:** `nearTipCorrection { active on; model TrigauxVirtualCamber; table "..."; }` beside `tipCorrection`: per element
`(d_tip/c)_eff = integral ds/c` along the geometry chain (thesis eq. 3.29-3.31), `F_Cl` by linear interpolation in the published
table (0 beyond its last row), computed once at construction, and `cl *= (1 - F_Cl)` after the polar/dynamic-stall/added-mass step
and before the end-effect factor and the force, so the Dag & Sorensen circulation uses the corrected `cl`. Drag is unchanged;
`F_alpha_e` is not applied (it would double count the mollification with Dag & Sorensen). No fitted coefficient. Default off: the
element CSV, fields and log of an existing case are byte-identical (proved on `tests/asmTipEpsilon`); with the option on, two
columns `near_tip_f_cl,near_tip_d_over_c` are appended to the element CSV. Phase VI: `--near-tip-correction on|off` (default off,
renders nothing), variant `tip-pitch-dag-sorensen-neartip` (v1.3 + flag), knob `nearTipCorrection.active` certified by
`checkModelDefinition.py` (off in v1.2 and v1.3). RED/GREEN solver test `tests/test_near_tip_correction.py`.

#### Phase VI: wind-tunnel blockage domain (`--domain tunnel`)

**Files:** `turbinesFoam/validation/phaseVI/{tools/case_config.py,tools/generate_case.py,config/case.yaml,scripts/{mesh,runPhaseVI,stage0}.sh,README.md}`,
`turbinesFoam/tests/test_phasevi_tunnel.py`.

**Problem:** blockage was documented as "not simulated": the free box ignores the 24.4 x 36.6 m NASA-Ames test section
(rotor/section 8.9 %).

**Fix:** new `domain_tunnel` (y +-18.3 m, z 0..24.4 m, x as `long`), `axis_extents_D(..., "tunnel")`, `domain_resolution`
(outer y blocks and both z blocks refit to the shorter lengths, keeping the cell beside the core/hub exact and the stretching
ratio as close as possible to the reference) and `blockage_ratio`; `cell_count` and `render_block_mesh` use it; the scripts
accept `tunnel` with a `-tunnel` directory suffix. Coarse/fine/ultra: 2.61 M / 8.96 M / 21.07 M cells; coarse meshes with
`blockMesh` + `checkMesh` OK. `long`/`squat` blockMeshDict byte-identical. Slip walls: the blockage is an upper bound (no tunnel
wall boundary layer). `cell_sizes` now handles a unit ratio (uniform block) instead of dividing by zero
(`odd/tasks/phasevi-tunnel-domain.md` T1).

#### IEA 22-280-RWT: SDumont run platform, OLAF-DP sizing, BEM reference (`validation/iea22mw`)

**Files:** `turbinesFoam/validation/iea22mw/{scripts/{run_iea22mw_case.sh,submit_iea22.sh,platform_derive.py,olaf_trace.py,slurm/{l2-ds,olaf-dp}.slurm},analysis/,runs/.gitignore,README.md}`,
`turbinesFoam/tests/test_iea22_platform.py`.

**Problem:** the IEA-22 case had no way to run on SDumont like the IEA-15 ALM L2 D&S reference, and every IEA-15 platform number
(ranks, decomposition, domain, sampling radius, snappy level, rpm) was a literal in the IEA-15 Slurm files.

**Fix:** a wrapper of the IEA-15 runner (no copy) and `platform_derive.py`, which reads the IEA-15 files and carries each value by
a geometry-only rule (D multiples, R-proportional extents, dimensionless numbers as is, ranks from the lattice checked against the
cells-per-rank rule); `l2-ds.slurm` (ALM, D&S, 120 deg output, 23 revolutions, no requeue), `olaf-dp.slurm` (guideline OLAF, one
task), `submit_iea22.sh` (dry run default, bigmem for ALM, `sequana_cpu` for OLAF, `--ntasks` only, refuses existing run dirs).
Sizing from dev-partition runs: ALM 6.0 s/step (9,588 steps, 16 h); OLAF 4-5 h extrapolated. BEM rated reference stored in
`analysis/`. Found by the smoke run: the IEA-22 case aborts at start because `TOWER_N_ELEMENTS = 40` (IEA-15) is not a multiple
of the 30 IEA-22 tower segments (not fixed here, see the odd task).

#### IEA 22-280-RWT: nominal point, no shaft tilt, IEA-15 mesh proportions (`validation/iea22mw`)

**Files:** `turbinesFoam/validation/iea22mw/{tools/{generate_case,mesh_proportions}.py,scripts/{build_openfast_templates,openfast_iea22}.py,case/system/{blockMeshDict,controlDict,snappyHexMeshDict},data/openfast-v5-templates/,PROVENANCE.md,README.md,openfast/README.md}`,
`turbinesFoam/validation/iea15mw/tools/generate_case.py`, `turbinesFoam/tests/{test_iea22_mesh_proportions,test_iea22_openfast}.py`.

**Problem:** owner decision 2026-11-02: IEA-22 at nominal speed, no inclinations, mesh with the IEA-15 proportions. The case still
carried a 6 deg shaft tilt (nacelle capsule; OpenFAST `ShftTilt -6`) and castellated extents guessed by rounding (disk radius
175 m, wake 200 m, tower box floor -190 m = H + 20 m) that are not the IEA-15 values in units of R (175/R = 1.232 vs 1.243).

**Fix:** the castellated extents, tower box and near-ground cell are now the IEA-15 constants times `R22/R15` (identical in R:
disk 1.243 R, wake 1.409 R, downwind 3.895 R, floor -1.409 R, ground cell 0.0166 R; domain, `D/32` base cell 8.875 m and level 3
already scaled). IEA-15 generator: new `--shaft-tilt on|off` (default `on`, byte-identical IEA-15 output); IEA-22 default `off`,
`on` opts in (rotor axis horizontal in both). OpenFAST templates: `ShftTilt 0`, `OverHang -14.0`, `Twr2Shft 5.614` (hub stays at
170 m), tower on; `openfast_iea22.py setup --tilt` replaces `--no-tilt`. Precone 4 deg is blade geometry and is kept. Rated point
(11.134927 m/s, 6.853997 rpm, 4.127462 deg) is the only documented point. Remaining differences from IEA-15, both from the real hub
height: 4,171,440 vs 4,299,792 base cells (34 vs 36 vertical cells below the hub) and `deltaT` +2 % in tip travel. BEM preflight at
rated, tilt 0, tower on: Cp 0.45243, Ct 0.64171 vs Cp_Ct_Cq.txt 0.44410 / 0.63839 (+1.87 % / +0.52 %); tilted 0.44605 / 0.63757; no
tower 0.45328. No coefficient tuned, nothing meshed or run on Slurm (`odd/tasks/iea22-case-readiness.md`).

#### IEA 22-280-RWT: OpenFAST AeroDyn BEM/OLAF reference setup (`validation/iea22mw`)

**Files:** `turbinesFoam/validation/iea22mw/{data/openfast-v5-templates/,openfast/README.md,README.md,scripts/{build_openfast_templates,openfast_iea22,rated_table_check,import_olaf_reference}.py}`,
`turbinesFoam/tests/test_iea22_openfast.py`.

**Problem:** the IEA-22 case had no code-to-code reference; the IEA-15 OpenFAST templates point at absolute paths of the
IEA-15 repository and the OLAF spanwise CSV behind the reference store was produced by hand.

**Fix:** v5.0.0 templates generated from the IEA-15 layout and the IEA-22 monopile values (rigid rotor, `UA_Mod 0`,
`BEM_Mod 2`, 59 staged polars, R = 142 m), a case writer/runner/extractor (`metrics.json`, `spanwise.csv`), a Cp/Ct plausibility
check against the published tables, and an importer for the `olaf-fvw` / `openfast-bem` blocks that reuses the IEA-15 store code
and refuses unconverged cases. Preflight only: BEM at the rated point ran (Cp 0.4460, Ct 0.6376; WISDEM rated row 0.4340 / 0.6316),
an OLAF smoke ran 4 revolutions with a 120-panel wake and is not a result. No coefficient was tuned
(`odd/tasks/iea22-case-readiness.md` T2).

#### IEA 22-280-RWT: geometry, polars and case skeleton (`validation/iea22mw`)

**Files:** `turbinesFoam/validation/iea22mw/{README.md,PROVENANCE.md,tools/,scripts/buildPolars.py,data/,case/}`,
`turbinesFoam/validation/iea15mw/tools/{blade_geometry.py,generate_case.py}`, `turbinesFoam/tests/test_iea22mw_case.py`.

**Problem:** the 22 MW reference turbine had no turbinesFoam case; its published diameter (284 m) could not be
assumed to follow the IEA-15 convention (projected radius `TipRad*cos(precone)`).

**Fix:** new package mirroring `iea15mw` (59-station geometry table, 59 `profileData` polars from the OpenFAST
AirfoilInfo files, generated case, `--check` modes, tests). The radius is decided from evidence: workbook tip
speed, windIO and ElastoDyn give R = 142.0 m = `TipRad` (not projected), hub radius 4.2 m, precone 4 deg
(`PROVENANCE.md`). The IEA-15 generator is reused, not copied; its `read_blade_table`/`read_geometry` take an
`n_stations` argument (default 50) and `blade_profile_names` counts the stations of the geometry CSV, so the
IEA-15 outputs are unchanged. No model coefficient was changed (`odd/tasks/iea22-case-readiness.md` T1).

#### Phase VI: double-precision OpenFAST as the binary of record

**Files:** `turbinesFoam/validation/phaseVI/openfast/{build_openfast_dp.sh,README.md}`,
`turbinesFoam/validation/phaseVI/scripts/{quantifyUncertainty.py,verifyAeroDyn.py}`,
`turbinesFoam/validation/phaseVI/scripts/slurm/aerodyn.slurm`,
`turbinesFoam/validation/phaseVI/analysis/aerodyn-verification/`, `turbinesFoam/validation/phaseVI/README.md`.

**Problem:** the conda-forge OpenFAST v5.0.0 is built single precision and fails the r-test AeroDyn-driver
cases (BEM 2/9, OLAF 2/7) whose baselines are double precision; the site OpenBLAS cannot be linked with GCC
(Intel runtime symbols) and the system libgfortran is older than GCC 14's.

**Fix:** `build_openfast_dp.sh` builds tag v5.0.0 with `DOUBLE_PRECISION=ON`, GCC 14.2, static reference
BLAS/LAPACK and an RPATH, checks the binaries run with an empty environment and writes `BUILD-INFO.txt`;
it is the default `OPENFAST_ENV`. r-test: BEM 9/9, OLAF 7/7. The verification tables were regenerated with
it (L12 verdicts unchanged but one deep-stall thrust-slope step); the single-precision tables moved to
`analysis/aerodyn-verification/single-precision-conda/` (`odd/tasks/v13-adoption-asm.md` T13).

#### Phase VI: AeroDyn BEM verified against the r-test and every Phase VI table on disk (v1.4 T12)

**Files:** `turbinesFoam/validation/phaseVI/scripts/{verifyAeroDyn.py,buildAeroDynCase.py,compareAeroDyn.py}`,
`turbinesFoam/validation/phaseVI/openfast/{rtestAeroDyn.py,comparePrecision.py,README.md}`,
`turbinesFoam/validation/phaseVI/analysis/aerodyn-verification/`, `turbinesFoam/validation/phaseVI/README.md`,
`turbinesFoam/tests/{test_aerodyn_verification.py,test_cli_help.py}`.

**Problem:** the owner made the AeroDyn BEM the only BEM and asked that it be shown correct against other
experiments; it had been run only at the five gate points, and the installed binary had not been checked
against the OpenFAST regression suite.

**Fix:** `buildAeroDynCase.build_point_case` builds a case for any table point (own measured rpm, density,
wind speed, nominal tip pitch and yaw; skew model on for yawed points; sign conventions of pitch and yaw pinned
against the report and the driver docs); `verifyAeroDyn.py` runs the 253 selected points (S curve 5-25 m/s,
the 125-row pitch table, fixed yaw at 5-10 m/s of sequences S and H) and writes the L12 tables;
`rtestAeroDyn.py` reproduces the r-test v5.0.0 tolerance rule. The conda-forge binary is single precision
and fails 7 of 9 r-test BEM cases; a double-precision build of the same source passes all nine, and the two
builds agree to 2e-4 on the Phase VI points at 5-8 m/s (`comparePrecision.py`).

#### Phase VI: in-house BEM removed, blockage/VTUN sensitivity moved to the AeroDyn BEM (v1.4 T11)

**Files:** removed the in-house BEM script (`phaseVI/scripts`) and `turbinesFoam/tests/test_phasevi_bem.py`;
`turbinesFoam/validation/phaseVI/scripts/{quantifyUncertainty.py,buildAeroDynCase.py}`,
`turbinesFoam/validation/phaseVI/{README.md,openfast/README.md}`,
`turbinesFoam/tests/{test_uncertainty.py,test_aerodyn_case.py}`,
`odd/tasks/{validation-model-definition-v1-3-record.md,phasevi-physics-diagnosis.md}` (dated notes).

**Problem:** the in-house BEM applied the S809 polar on the cylindrical root (r < 1.0675 m), where the
ALM and AeroDyn use the cylinder profile (Cl 0, Cd 1.1): its power carried a root-polar defect
(`odd/tasks/v13-adoption-asm.md` L11) and the owner asked for OpenFAST's BEM to be the only BEM.

**Fix:** the script and its tests are deleted. `quantifyUncertainty.py` estimates the R6 blockage and
VTUN sensitivities with `buildAeroDynCase.py --wake bem --inflow-scale` (new option, default 1, changes
only the driver wind speed at fixed rpm and density) and `aerodyn_driver`, read with `compareAeroDyn.py`;
the env is `--openfast-env` / `$OPENFAST_ENV` / the default conda env, and the U^3/U^2 bound (labelled as
such) is the fallback when OpenFAST is unavailable. H 7 m/s `alm-U7-coarse-d1-pdrag` (v1.2 evidence, not
of record), blockage +1 %/+2 %: power 1.83/3.67 -> 2.12/4.19 %, thrust 0.73/1.39 -> 1.23/2.43 %,
c_n 0.95 1.32/2.64 -> 1.52/3.03 %. Historical records are not rewritten; they carry a dated note.

#### Phase VI: OpenFAST AeroDyn (BEM and OLAF) code-to-code arbiter of the v1.3 ALM (v1.4 T9)

**Files:** `turbinesFoam/validation/phaseVI/scripts/{buildAeroDynCase.py,compareAeroDyn.py,slurm/aerodyn.slurm}`,
`turbinesFoam/validation/phaseVI/openfast/{README.md,submit_matrix.sh}`, `turbinesFoam/validation/phaseVI/README.md`,
`turbinesFoam/tests/{test_aerodyn_case.py,test_cli_help.py}`.

**Problem:** the ALM/ASM results had no independent implementation to arbitrate them, and the repository
BEM is our own code; a reviewer finds the OpenFAST AeroDyn BEMT and its free vortex wake (OLAF) more defensible.

**Fix:** `buildAeroDynCase.py` writes a self-contained OpenFAST v5.0.0 AeroDyn-driver case (templates:
r-test v5.0.0 `ad_BAR_OLAF`/`BAR_Baseline`) from repository data with `case.json` recording every input and
its source: rigid tower-less two-blade rotor, cone/tilt/yaw 0, hub radius 0.5083 m, blade stations of the
v1.3 `tip` pitch reference (`BlTwist + BldPitch = -mounting` of `element_data`, pinned by test), OSU total
polar as one table, ALM `cylinder` root profile, rotor speed `tsr U / R` and experiment density per point.
`compareAeroDyn.py` reads the output with the `comparePhaseVI` definitions (power, blade thrust, chord-line
Cn/Ct at r/R 0.30-0.95, error % with the same experiment tables and bands) over whole revolutions with a
last-two-revolutions convergence figure (OLAF also needs a full wake). Options and reasons:
`openfast/README.md`. Smoke only; the 10-case matrix (S 5-8, H 7; BEM, OLAF) is run separately.

#### Phase VI: ASM+mesh blade surface follows the pitch reference (v1.4 T4, B1)

**Files:** `turbinesFoam/geometry/src/blade_phasevi.py`,
`turbinesFoam/validation/phaseVI/tools/make_equispaced_blade.py`,
`turbinesFoam/validation/phaseVI/scripts/{runPhaseVI.sh,slurm/asm-mesh.slurm}`,
`turbinesFoam/validation/phaseVI/README.md`, `turbinesFoam/tests/test_blade_pitch_reference.py`.

**Problem:** the committed blade STL is lofted at `-(twist + 3 deg)`, the v1.2 twist-zero orientation, and
the surface sampler places it on the reference chord before pitch with no element pitch. Under
`--pitch-reference tip` the elements carry `-(twist - twist_tip + 3 deg)`, so the ASM+mesh surface sat
1.815 deg off its elements (committed STL vs tip elements: 1.97 deg worst airfoil section), on the committed
table and on the `--blade-dz` re-loft alike.

**Fix:** `blade_phasevi.build(twist_reference_deg=...)` lofts at `twist - twist_reference + pitch`;
`make_equispaced_blade.py` takes `--pitch-reference` (default `tip`) and an optional `--dz`, and
`runPhaseVI.sh` lofts per run whenever the reference is not `twist-zero` or `--blade-dz` is set. The
committed STL and metadata are unchanged and a `twist-zero` committed-table loft is byte-identical to
them. `test_blade_pitch_reference.py` measures the section chord angle of the lofted STL against the
`elementData` pitch column under both references, on both paths (0.25 deg tolerance; the thick
root-most section carries a 0.158 deg measurement bias, identical under both references).

#### Phase VI: ASM+mesh spanwise frame stated and recorded (v1.4 T4, B3)

**Files:** `turbinesFoam/validation/phaseVI/scripts/comparePhaseVI.py`, `turbinesFoam/validation/phaseVI/README.md`,
`turbinesFoam/tests/test_phasevi_compare.py`.

**Problem:** the comparison's Limitations (and the README) still said the ASM+mesh spanwise rows are
plane-of-rotation referenced. The cause is that the surface station CSV carries only the plane pair
(`c_ref_n`/`c_ref_t` from `inflowRefAngle()`), but since e5d2710 `analyse_model` already rebuilds the chord
pair from the `cl,cd,alpha_deg` of the element CSVs the run also writes; only the text was stale, and a
run without element CSVs repeated the plane pair in the chord slots silently.

**Fix:** the ASM-mesh report states the true frame, `metrics.json` records `spanwise_frame` (`chord`, or
`plane-fallback` with its own limitation). Numbers are unchanged; ALM/ASM-only reports are byte-identical.

#### Phase VI: Model Definition v1.3 adopted as the definition of record

**Files:** `turbinesFoam/validation/phaseVI/config/{model-definition.yaml,model-definition-v1.2.yaml,model-variants.yaml,case.yaml}`,
`turbinesFoam/validation/phaseVI/scripts/{checkModelDefinition.py,summarizeVariants.py,runPhaseVI.sh}`,
`turbinesFoam/validation/phaseVI/scripts/slurm/{variant-run,v1-2-run,v1-2-evaluation,v1-2-lag,v1-2-small-eps,asm-mesh}.slurm`,
`turbinesFoam/validation/phaseVI/tools/{element_data,generate_case}.py`,
`turbinesFoam/validation/phaseVI/case/system/fvOptions.{ALM,ASM,ASM-MESH}`,
`turbinesFoam/validation/phaseVI/paper-yaw-2021/prepare.py`, `turbinesFoam/validation/phaseVI/{README.md,campaign-results/RESULTS.md}`,
`turbinesFoam/tests/{test_model_definition_check,test_model_variants,test_phasevi_pitch_reference,test_phasevi_case,test_phasevi_nacelle}.py`,
`odd/tasks/validation-model-definition{,-v1-3-record}.md`.

**Problem:** the owner adopted v1.3 (2026-10-27: tip pitch reference, Dag-Sorensen tip correction on
with the Glauert tip factor off, OSU total polar) but the checker, the renderer defaults and the
committed twins were still v1.2, and every registry variant and the v1.2 launchers silently relied
on those v1.2 defaults.

**Fix:** `config/model-definition.yaml` is v1.3 and `config/model-definition-v1.2.yaml` is the frozen
v1.2 base named by `base:` in the registry, which gains a `v1.3` entry (and a `--polar` flag rule with
the `runPhaseVI.sh` validation). The checker defaults to the record (`CONFORMS v1.3`); `--variant NAME`
composes on the v1.2 base, so `--variant v1.2` reproduces the old verdicts. The renderer defaults
(`--pitch-reference tip`, `case.yaml` Glauert tip off and `tipCorrection` on, total polar) are v1.3 and
the committed twins are re-rendered. `variant-run.slurm` and the `v1-2-*.slurm` launchers pass every
v1.2 knob explicitly (including `--pitch-reference twist-zero`) and `paper-yaw-2021` pins its v1.2 render,
so every pre-adoption variant, launcher and the paper-yaw case render byte-identically (differential
check on all registry variants for alm/asm/asm-mesh); a plain render equals the base-commit
`tip-pitch-dag-sorensen` + total-polar render. `summarizeVariants.py` takes the record as baseline
(`--baseline` picks another).

#### Validation tools: `run_diff.py`, a two-run regression differ

**Files:** `turbinesFoam/validation/tools/run_diff.py`, `turbinesFoam/validation/tools/README.md`,
`turbinesFoam/tests/test_run_diff.py`, `tools/analysis_gap.py`.

**Problem:** checking that a rebuilt library or a changed renderer reproduces a reference run
(the IEA 15 MW control replayed with the current library) had no reader; it would have been an
inline snippet over ~150 element CSVs.

**Fix:** a pure reader that joins resumed segments like `case_state.py`, aligns both runs' own CSV
rows on `time` and reports per shared column the largest absolute and relative difference;
columns and files present in one run only are listed, never compared; `--until` bounds the
window; `--tolerance` sets exit 3. Self-diff of `iea15mw-l2-ctrl`: 149 files, worst 0, 23 s.

#### Phase VI: DUT polar table for the P4 diagnostic arm

**Files:** `turbinesFoam/validation/phaseVI/scripts/buildPolars.py`,
`turbinesFoam/validation/phaseVI/data/polars/{S809_DUT_Re1M_total.dat,PROVENANCE.md}`,
`turbinesFoam/validation/phaseVI/README.md`, `turbinesFoam/tests/test_build_polars.py`.

**Problem:** arm P4 compares the polar source at Re 1e6 (OSU Table A-7 vs DUT Table A-8), but
only the OSU table was emitted as a `profileData` polar.

**Fix:** `buildPolars.py` also writes `S809_DUT_Re1M_total.dat` (`Cd = Cdw`) through the same
`extension_rows()` path as the OSU total table (CSU A-3 extension, flat-plate closure); no new
constants. Diagnostic only (`POLAR=S809_DUT_Re1M_total.dat`), never of record. All existing polar
files regenerate byte-identical.

### Fixes

- **Phase VI tunnel mesh refused by its own cell-count gate.**
  Files: `turbinesFoam/validation/phaseVI/tools/case_config.py`, `turbinesFoam/validation/phaseVI/scripts/mesh.sh`, `turbinesFoam/tests/test_phasevi_tunnel.py`.
  Problem: `mesh.sh` checked every domain against the long-domain band (6.6-6.8 M cells), so the 2.61 M-cell `--domain tunnel` mesh always failed (job 11641895).
  Fix: `target_cells(..., domain)` and `case_config.py --target-cells MESH --domain DOMAIN` return the tunnel's exact block count within `cell_tolerance`; long and squat keep the configured band; `mesh.sh` passes its domain.

#### ASM+mesh: Dag & Sorensen tip correction was still inert (`surfaceGeometry`)

**Files:** `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorLineElement.C`,
`turbinesFoam/tests/{test_asm_tip_epsilon.py,asmMeshTipEpsilon/}`, `turbinesFoam/README.md`.

**Problem:** the 3ed889b fix stored the epsilon only on the strip-projection path. With `surfaceGeometry`,
`actuatorLineSource` forces `projectElementForce false`, `applyForceField` (the only active caller of
`calcProjectionEpsilon()`) is skipped, `projectionEpsilon_` stayed `-VGREAT` and the correction was identically zero for
ASM+mesh (README claimed otherwise). RED on a pre-fix build: `assert -1e+300 > 0.0` and `assert 0.0 > 0.0` (maxCorr).

**Fix:** both `addSup` overloads call `calcProjectionEpsilon()` when the projection is skipped. It only reads the mesh and
element state; with the tip correction off the mesh-backed case is byte-identical to the pre-fix build (`U`, `p`,
`force.turbine`, element CSVs; only the wall-clock column of `surface_distribution.csv` differs). ALM and plain ASM paths
unchanged.

#### Phase VI acceptance criteria R3: uniform 10 % including the tip station

**Files:** `turbinesFoam/validation/phaseVI/scripts/{summarizeBands.py,comparePhaseVI.py}`,
`turbinesFoam/tests/{test_summarize_bands.py,test_phasevi_compare.py}`, `odd/tasks/validation-model-definition.md`,
`turbinesFoam/validation/phaseVI/README.md`.

**Problem:** R2 accepted thrust and c_n at r/R 0.30 within 15 % and left r/R 0.95 unbanded, although the tip
station carries the largest structural moment arm for the FSI loads; `comparePhaseVI.py` printed a stale
`+-15 %; spanwise max(0.15, 20 %)` band line.

**Fix:** R3 (owner, 2026-10-30) is the default: P, T and c_n at r/R 0.30, 0.47, 0.63, 0.80 and 0.95 within 10 %.
A 0.30 failure is documented and justified from results, not exempted in code. `--criteria r2` reproduces
the R2 verdicts byte-identically; `comparePhaseVI.py` prints the selected criteria.

#### Actuator surface element: Dag & Sorensen tip correction was inert (`epsilon 0`)

**Files:** `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorSurfaceElement.C`,
`turbinesFoam/tests/{test_asm_tip_epsilon.py,asmTipEpsilon/}`, `turbinesFoam/README.md`.

**Problem:** `actuatorSurfaceElement::calcProjectionEpsilon()` returned its mesh-based epsilon without
storing it in `projectionEpsilon_` (only the line element did), so the member stayed at `-VGREAT`. The
tip correction with `epsilon 0` reads `e.projectionEpsilon()`: the circulation smoothing flattened and every
wake station was rejected (`epsV >= 0`), so the correction was exactly zero for ASM and ASM+mesh.

**Fix:** the surface element stores `projectionEpsilon_` as the line element does. The ALM element CSVs
and tip-correction dump are byte-identical to the pre-fix build. `test_asm_tip_epsilon.py` (RED before the fix: epsilon
`-1e+300`, `maxCorr=0`) asserts a positive epsilon and a non-zero correction through the solver log
(`odd/tasks/v13-adoption-asm.md` T16). ASM results produced before this fix carry no tip correction.

#### Blade surface (ASM+mesh): cell search per node no longer dominates the step

**Files:** `turbinesFoam/src/fvOptions/bladeSurface/{bladeSurfaceSampler.C,bladeSurfaceSampler.H,bladeSurfaceSource.C}`,
`turbinesFoam/tests/test_blade_surface.py`, `turbinesFoam/README.md`, `turbinesFoam/validation/phaseVI/README.md`,
`turbinesFoam/validation/iea15mw/scripts/run_iea15mw_case.sh`.

**Problem:** `refreshNodeH()` runs on every rotation (once per blade per step) and called `findCell()` for
every surface node on every rank, because the node set is replicated. On the IEA 15 MW ASM+mesh case
(100 236 nodes per blade, 96 ranks) this was 15-17 s per blade on the slowest rank, 92 % of a 53.6 s step,
so 23 revolutions needed ~144 h and could not fit an allocation.

**Fix:** a node outside the rank's local point bounds is skipped (`findCell()` cannot place it there), and a
node keeps the cell it was in: the next refresh tests that cell and its face neighbours with the same
`CELL_TETS` inside test before falling back to the octree. `tetBasePtIs()` is now built on every rank before
the loop, because its construction is collective and a rank that skips every node would otherwise deadlock
the others. A background mesh that moves or changes topology rebuilds the bounds and drops the seeds
(a stale cell label would index out of range). The distribution log line also reports the refresh search and reduce seconds (slowest rank).
IEA ASM+mesh: 6.3 s/step (x8.5); 8 IEA steps and 20 Phase VI steps byte-identical in cp, ct, blade forces
and residuals (`odd/tasks/v13-adoption-asm.md` T14-T15). `run_iea15mw_case.sh` takes an optional
`TURBINE_LIBBIN` (library dir, default the shared `$FOAM_USER_LIBBIN`) so a run can load a library built
from a frozen worktree while other jobs keep the shared one.

#### Validation tools: `case_state.py` reads resumed runs

**Files:** `turbinesFoam/validation/tools/case_state.py`, `turbinesFoam/tests/test_case_state.py`.

**Problem:** the reader took the first `turbines/*/turbine.csv` in lexicographic order, so a run
continued with `resume-run.slurm` was reported at the end of segment 0 (S U5 v12: 21.85 rev
instead of 24.1).

**Fix:** segments are joined in numeric order and a later segment replaces the rows it overlaps
(the `comparePhaseVI` rule); JSON gains `segments`, the text report prints `+ resume <time>`.
Single-segment output is unchanged.

#### Validation tools: `--help` of every CLI is pinned

**Files:** `turbinesFoam/validation/phaseVI/scripts/{compareSectionLoads,compareInflowAngle}.py`,
`turbinesFoam/tests/test_cli_help.py`.

**Problem:** a literal `1%` in an argparse help string made `--help` crash with
`ValueError: incomplete format` in two scripts (the tools themselves ran).

**Fix:** escaped as `1%%`; `test_cli_help.py` runs `--help` on every argparse CLI under
`validation/` (54) and requires exit 0, a `usage:` line and empty stderr.

#### Phase VI: `compareSectionLoads.py` twist (`tw_sim`, `dTw`) no longer depends on the polar

**Files:** `turbinesFoam/validation/phaseVI/scripts/compareSectionLoads.py`,
`turbinesFoam/tests/test_section_twist.py`.

**Problem:** `angle_from_pair` chose between two branches `psi ± acos(cl/R)` and was applied to
WINDOW-AVERAGED `cl, cd, c_ref_n, c_ref_t`, where the identity no longer holds, so it silently took
the fallback branch (the branches differ by `2*atan(cd/cl)`, large in stall). At the same geometry
S U8 gave dTw −1.75 (pressure polar) vs +7.33 (total polar) at r/R 0.95.

**Fix:** exact branch-free inverse `phi = atan2(cl*ct + cd*cn, cl*cn - cd*ct)` (nan for `cl²+cd²≈0`),
applied per row; `phi` and `phi - alpha_deg` are averaged over the window. R, dR, the force/torque
table and exit codes are unchanged (byte-identical on five real runs); v12 and v11polar `tw_sim`
now agree at every station.

#### Phase VI: four diagnostic `tip-pitch-*` arms and the `--tip-effects` registry flag

**Files:** `turbinesFoam/validation/phaseVI/config/model-variants.yaml`,
`turbinesFoam/validation/phaseVI/scripts/checkModelDefinition.py`,
`turbinesFoam/validation/phaseVI/README.md`, `turbinesFoam/tests/test_model_variants.py`,
`turbinesFoam/tests/test_check_model_definition.py`.

**Problem:** the diagnosis (`odd/tasks/phasevi-physics-diagnosis.md`, E3/P2/P3) needs the tip
treatment and rotational augmentation tested on the corrected tip-pitch geometry, but
`dag-sorensen-tip` stacks the velocity-side correction on the Glauert factor, and the registry could
not express `--tip-effects off`.

**Fix:** registry arms `tip-pitch-dag-sorensen` (tip pitch, D&S on, Glauert tip off, root kept),
`tip-pitch-no-tip` (tip pitch, tip off, root kept), `tip-pitch-du-selig-ra`, `tip-pitch-ch-ra`; all
diagnostic, never of record, existing renderer flags only, no fitted constant. `checkModelDefinition.py`
accepts `--tip-effects on|off` and certifies each arm from the rendered case. Existing variants'
`--renderer-flags` output is byte-identical.

#### Phase VI: `--pitch-reference twist-zero|tip` renderer switch and `tip-pitch` variant

**Files:** `turbinesFoam/validation/phaseVI/tools/element_data.py`,
`turbinesFoam/validation/phaseVI/tools/generate_case.py`,
`turbinesFoam/validation/phaseVI/scripts/runPhaseVI.sh`,
`turbinesFoam/validation/phaseVI/scripts/checkModelDefinition.py`,
`turbinesFoam/validation/phaseVI/config/model-variants.yaml`,
`turbinesFoam/validation/phaseVI/README.md`,
`turbinesFoam/tests/test_phasevi_pitch_reference.py`, `turbinesFoam/tests/test_model_variants.py`.

**Problem:** the blade is mounted at `twist + 3°` with the table twist zero at 75 % span, but
NREL/TP-500-29955 p.20 defines the pitch at the tip chord (twist −1.815° at the tip), so the tip
mounts at −1.185° instead of −3.0°. There was no way to render the tip reference to measure it.

**Fix:** `--pitch-reference` (default `twist-zero`, byte-identical v1.2 render) with `tip`
mounting `-(twist - twist_tip + pitch_deg)`; one helper feeds the element data (also the
`--blade-dz` path) and the Chaviaropoulos–Hansen `pitchOffset`. `run.json` records
`pitch_reference`; registry variant `tip-pitch` (diagnostic, never of record) is certified by
`checkModelDefinition.py` from the rendered tip mounting. v1.2 stays v1.2.

#### Phase VI: resumed diagnostic windows and force-moment torque reconciliation

**Files:** `turbinesFoam/validation/phaseVI/scripts/{compareElementStates,compareSectionLoads,compareInflowAngle,reconcileTorqueIntegral}.py`,
`turbinesFoam/tests/test_{compare_element_states,section_window,section_moments,inflow_angle_reference,reconcile_torque_integral}.py`,
`turbinesFoam/validation/phaseVI/README.md`, `turbinesFoam/validation/tools/README.md`.

**Problem:** diagnostic readers stopped at segment 0; element-state means had
no end bound, and angle/torque diagnostics used U7 kinematics at other speeds.
The reconciler treated per-span `f_ref_t` as integrated, guessed widths, omitted
the blade factor and claimed agreement without establishing a physical closure.
Force direction was incorrectly described as independent induction evidence.

**Fix:** reuse the resumed reader (numeric order, later overlap replaces),
select sequence/speed TSR and expose inclusive end bounds. Preserve the
start-only element API and the existing sectional drift/error gates. Reconcile
rowwise `((position-origin) cross (fx,fy,fz)) dot axis` against rotor mean ct
on identical samples; rendered element counts prevent incomplete sums. Print
radial torque contributions, kinematic density convention and explicit blade
scaling/axisymmetry assumption. Retain `--alm-dir` / `--discard-revs`, adding
speed/sequence/end/revolution overrides; torque defaults now follow the rotor
window rather than discarding only one revolution. Label atan2(force pair) as
a proxy, without inferring measured experimental alpha or velocity components.

Observed **analytical fixture**, not real-run evidence: rotating element
force moments give rotor-scaled Q/rho = 28, radial contributions 4 + 24 = 28,
and ratio 1.000000 to the fixture rotor ct. `f_ref_t=999` deliberately does not
represent that integral. Observed real-run evidence: S U5/U6 at revolutions 16..24 and U7/U8 at
4..12 give element/rotor torque ratios 0.999986, 0.999969, 0.999937 and
0.999898 respectively. All twelve torque/section/proxy commands exit 0 with
empty stderr; outputs: `turbinesFoam/validation/phaseVI/runs/section-diagnosis-20261022/corrected/`.
No simulations or aerodynamic changes were made. Focused tests: 53 passed;
parent torque spot check: 17 passed. Full Python suite: 672 passed, 3 skipped,
2 known yaw/pitch reference-header failures (exit 1), not a green suite.
Independent verification was unavailable due to a provider error.
The closure is limited to straight radial incompressible ALM; missing blade
histories require axisymmetric averaging and rotor hub moments may leave a
residual. No scientific cause of a performance deficit is claimed.

#### Phase VI: comparison reads resumed runs

**Files:** `turbinesFoam/validation/phaseVI/scripts/comparePhaseVI.py`,
`turbinesFoam/tests/test_phasevi_compare.py`.

**Problem:** only `postProcessing/<object>/0/` was read, so a run continued with
`resume-run.slurm` was truncated or rejected as a short window.

**Fix:** `read_rows_resumed` joins the resume segments; the later one replaces the overlap.

#### Phase VI: figures, proxy and resume launcher honour resumed A/B runs

**Files:** `turbinesFoam/validation/phaseVI/scripts/plotComparisonFigures.py`,
`turbinesFoam/validation/phaseVI/scripts/proxyRotationalAugmentation.py`,
`turbinesFoam/validation/phaseVI/scripts/slurm/resume-run.slurm`,
`turbinesFoam/tests/test_plot_comparison_figures.py`, `turbinesFoam/tests/test_phasevi_proxy.py`.

**Problem:** the cp-history figure and the rotational-augmentation proxy still read segment 0
only; `resume-run.slurm` always loaded the installed `libturbinesFoam`, so an A/B arm started
with a run-local library (`runs/lib-flags`) would have been continued with a different binary.

**Fix:** both readers use `comparePhaseVI.read_rows_resumed`; `resume-run.slurm` accepts the
optional `LIB_DIR` of `variant-run.slurm` and prepends it to `LD_LIBRARY_PATH`.

#### Phase VI: remaining diagnostics honour resumed runs

**Files:** `turbinesFoam/validation/phaseVI/scripts/inspectInboardAngle.py`,
`compareHubLossFormula.py`, `quantifyPolarReScaling.py`, `plotPhaseVIDiagnosis.py`;
`turbinesFoam/tests/test_phasevi_resumed_readers.py`. (`compareSectionLoads.py`,
`compareElementStates.py`, `compareInflowAngle.py` and `reconcileTorqueIntegral.py` are
covered by the resumed-diagnostic-windows entry above.)

**Problem:** these readers still used segment 0 alone, omitting resumed samples from
the R1 mesh-ladder diagnostics and the sectional-load turbine convergence check.

**Fix:** read simulation CSVs through `comparePhaseVI.read_rows_resumed`, with later
segments replacing overlapping rows and existing averaging windows unchanged;
experiment and polar readers remain unchanged. Tests cover resumed loads and states, unchanged single-segment
results, and guard all Phase VI segment-0 readers against missing resume support.
### Features

#### Phase VI: isolated paper-like ALM preparation (S1–S3)

**Files:** `turbinesFoam/validation/phaseVI/paper-yaw-2021/{config.json,prepare.py,README.md}`,
`turbinesFoam/tests/test_phasevi_paper_yaw_2021.py`,
`turbinesFoam/validation/tools/README.md`; generated dictionaries/report under
`phaseVI/runs/paper-yaw-2021-v2/` (ignored run artifacts, not a mesh).
The unexecuted original `runs/paper-yaw-2021/` is preserved but superseded.

**Problem:** comparing aerodynamic formulations with the article's dt on the
old mesh would confound mesh/numerics and imply unearned execution readiness.

**Fix:** prepare 7/13 m/s numerically matched control versus Shen tip-only + SGC
+ 16-point displaced-sampling ALM, with realizableKE, 71.63 rpm through effective
TSR, dt=0.001 s, CrankNicolson 0.9 and symmetry far boundaries. Apply published
PBiCG/DILU and nu=1.46e-5 m2/s; retain rho=1.23 kg/m3 as reference metadata
and fvOptions rhoRef (not consumed by the incompressible per-unit-density force
path). Enable SGC equivalent incidence for eq5 with `calcAlphaEquiv=true`;
the 3G Sheng-family counterpart is not equation-for-equation proof. Preserve all
baseline inputs/root polars and audit exact dictionaries with hashes of actual
rendering inputs only, excluding incidental baseline logs/caches.
Prominently disclose conformal castellation/transition cells as a reconstruction
of reported resolution criteria, NOT identical paper topology; nested zone
bounds, epsilon/polars and SGC coefficients are explicit assumptions.

Observed **preparation report**, not simulation: planned finest widths
(0.099781746, 0.098387097, 0.099456522) m, nominal 3,811,364 cells (not measured,
not tuned to the article's approximately 400k); angular step 0.42978 degrees,
tip displacement 0.037722912 m, displacement/min(h)=0.383413199; nominal
advective Co at 7/13 m/s is 0.071147541 / 0.132131148 (**NOT measured Co**).
Public prepare/check/report exited 0. `execution_ready=false`: no meshing,
checkMesh, measured-Co/time proof or root-SGC compatibility evidence obtained;
source inspection risk is not a reproduced runtime failure. No jobs or solver
runs authorized or performed. Focused public CLI tests cover published settings,
actual effective dictionary values, provenance exclusions and nonmutation.

#### Phase VI: selectable Chaviaropoulos–Hansen rotational augmentation (I7)

**Files:** `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineSource.C`,
`actuatorLineElement/actuatorLineElement.{C,H}`;
`turbinesFoam/validation/phaseVI/tools/generate_case.py`, `scripts/runPhaseVI.sh`,
`scripts/checkModelDefinition.py`, `scripts/slurm/variant-run.slurm`,
`config/model-variants.yaml`, `README.md`;
`turbinesFoam/tests/test_model_variants.py`, `test_rotational_augmentation_ch.py`;
`odd/tasks/model-improvements-register.md`.

**Problem:** I7 could not be selected independently for a reproducible A/B arm.

**Fix:** add inactive-by-default `ChaviaropoulosHansen`, explicit literature
`a=2.2, h=1, n=4` (Burgos Tafur 2020 pp.307–308 Eqs.1–4), and `ch-ra` with its
own conformance gate. Reuse Du–Selig's fixed 2π inviscid lift and polar zero-lift
angle; use the positive drag increment relative to polar drag at zero angle.
Use twist without pitch, recovering it from interpolated geometry via an explicit
signed pitch offset. Default rendering and Du–Selig arithmetic are unchanged.
Forward the selector atomically through the runner, refuse legacy `--submit`
which would drop it, and allow run-local library loading via optional `LIB_DIR`.
Not yet A/B tested; no jobs submitted and no fitted coefficient introduced.

#### Phase VI: registered correction A/B bench

**Files:** `turbinesFoam/validation/phaseVI/config/model-variants.yaml`,
`scripts/checkModelDefinition.py`, `scripts/summarizeVariants.py`,
`scripts/slurm/variant-run.slurm`, `scripts/runPhaseVI.sh`, `tools/generate_case.py`,
`README.md`; `turbinesFoam/tests/test_model_variants.py`.

**Problem:** existing correction switches lacked a reproducible named A/B registry,
own-arm conformance checking, and a comparison table against v1.2.

**Fix:** register baseline, standard Shen (c1=0.125, c2=21), Dağ–Sørensen,
ring sampling and Du–Selig arms; forward validated renderer flags through the
runner and provide a preflightable 84-task launcher. Summarize percentage errors
and baseline changes with drift/nonconformance markers. Default renders and the
v1.2 of-record gate stay unchanged; Shen's hub-formula change is explicit.

#### UAE6 archive extraction: enriched S 5-8 m/s and H tables (incl. 5 m/s probes)

**Files:**
- `turbinesFoam/validation/phaseVI/scripts/extractUAE6Reference.py`, `diagnoseElementResiduals.py`, `compareInflowAngle.py`
- `turbinesFoam/validation/phaseVI/data/experiment/uae6-archive/` (S spanwise enriched; new H performance/spanwise/probes; inventory, provenance, catalog)
- `turbinesFoam/tests/test_phasevi_uae6_reference.py`, `test_element_residuals.py`, `test_inflow_angle_reference.py`
- `turbinesFoam/validation/phaseVI/README.md`

**Problem:** the dimensional tools (`compareSectionLoads.py`, `diagnoseElementResiduals.py`) need `cth`, `ctq`
and `qnorm_pa`, which existed only for S 7 m/s, so S 5/6/8 m/s could not be judged in force units; H had no
5 m/s reference and no probe flow-angle table.

**Fix:** the extractor recomputes `cth/ctq/qnorm_pa` from raw frames for S 5-8 m/s and writes archive-derived
H tables (5-25 m/s) plus the five-hole-probe local/spanwise flow angles; `--cross-check` reproduces the
committed 7 m/s enriched rows exactly; `diagnoseElementResiduals.py` and `compareInflowAngle.py` accept
`--experiment-dir` (default unchanged).

#### Validation tools: drift gate in summarizeBands, VTUN correction, launcher END_REVS/POLAR

**Files:**
- `turbinesFoam/validation/phaseVI/scripts/summarizeBands.py`, `quantifyUncertainty.py`
- `turbinesFoam/validation/phaseVI/scripts/slurm/v1-2-run.slurm`
- `turbinesFoam/tests/test_model_definition_check.py`, `test_uncertainty.py`
- `turbinesFoam/validation/phaseVI/README.md`

**Problem:** `summarizeBands.py` printed PASS/FAIL for windows that `comparePhaseVI.py` had flagged as
drifting (S 5/6 m/s v1.2), against the rule that only quasi-steady windows are judged; the comparison
ignored that the measured tunnel speed (VTUN) differs from the simulated nominal speed (+0.2..+0.8 %);
the v1.2 launcher could not extend a run past 12 revolutions or run a diagnostic polar.

**Fix:** a recorded drift marks the comparison `[not of record]` (exit 1 unless
`--allow-nonconforming`); `quantifyUncertainty.py` reports a deterministic BEM-based VTUN correction
beside the raw difference; the launcher accepts optional `END_REVS` and `POLAR` (defaults unchanged).

#### Validation tools: numerical-ladder comparison and short/drifting element diagnostics

**Files:**
- `turbinesFoam/validation/phaseVI/scripts/compareLadder.py` (new)
- `turbinesFoam/validation/phaseVI/scripts/diagnoseElementResiduals.py`
- `turbinesFoam/validation/phaseVI/scripts/compareSectionLoads.py`
- `turbinesFoam/tests/test_compare_ladder.py`, `test_element_residuals.py`, `test_section_window.py`
- `turbinesFoam/validation/phaseVI/README.md`

**Problem:** the R1 criterion (P, T and F'n at r/R 0.47-0.95 change < 2 % between ladder levels and
time steps) had no side-by-side tool, and `diagnoseElementResiduals.py` could not read the
4-revolution T4 lag run: its window was fixed to revolutions 4-12 and the short-window gate had no
override; its header also printed `drift=False` regardless of the measured drift.

**Fix:** `compareLadder.py` reads `comparePhaseVI` outputs and prints the % change per quantity with
a PASS/FAIL against `--tolerance`; `diagnoseElementResiduals.py` gains `--revolutions`,
`--allow-drift` and `--allow-short-window` (pass-through to `converged_window`, which gains
`allow_short_window`), and prints the measured drift flag. Defaults are unchanged (output on
`alm-U7-coarse-d1-pdrag` byte-identical to the previous code).

#### Element output: angle of the end-effect factor

**Files:**
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorLineElement.{C,H}`
- `turbinesFoam/src/fvOptions/axialFlowTurbineALSource/axialFlowTurbineALSource.C`
- `turbinesFoam/validation/phaseVI/scripts/diagnoseElementResiduals.py`

**Problem:** `calcEndEffects` evaluates the Glauert/Shen factor from the relative velocity sampled in
the previous step, and the element CSV wrote only `|W|`, so the one-step lag of the factor could not be
measured (Phase VI tip normal-force residual, P2.3).

**Fix:** each element stores the rotor-plane inflow angle its end-effect factor was evaluated with;
the element CSV appends two columns, `end_effect_phi_deg` (NaN when no angle-based factor ran) and
`inflow_ref_angle_deg` (the existing `inflowRefAngle()`, 3-D, a different definition). Existing
columns are unchanged and every reader is name-based. `diagnoseElementResiduals.py` block (b) reports
the lag from consecutive `end_effect_phi_deg` rows. Model Definition v1.2 is also the renderer default
(pressure-drag polar) and `--polar` now reaches the ASM-MESH twin.

#### Equispaced Phase VI blade (`--blade-dz`)

**Files:**
- `turbinesFoam/validation/phaseVI/tools/{blade_resample,make_equispaced_blade,element_data,generate_case}.py`
- `turbinesFoam/validation/phaseVI/scripts/{runPhaseVI.sh,scanEquispacedDz.py,slurm/equispaced-blade.slurm}`
- `turbinesFoam/geometry/src/blade_phasevi.py`

**Problem:** the committed blade follows the 26-station NREL table (segments 0.013 to 0.305 m), so the
ASM+mesh deposit becomes a spanwise comb once the cell size falls below the node spacing.

**Fix:** opt-in `--blade-dz DZ` resamples the table at constant spacing outboard of 1.0085 m (rule
`DZ = min(0.05, h/2)`); elements (one per segment) and the ASM-mesh STL follow it. Default renders are
byte-identical. `blade_phasevi.load_stations` / `build` accept a station count other than 26.

### Bug Fixes

#### Phase VI runner: `--restart` silently restarted from 0 and truncated the first segment

**Files:**
- `turbinesFoam/validation/phaseVI/scripts/runPhaseVI.sh`
- `turbinesFoam/validation/phaseVI/scripts/slurm/v1-2-{evaluation,lag,run,small-eps}.slurm` (headers)
- `turbinesFoam/tests/test_phasevi_case.py`

**Problem:** `--restart` rendered `startFrom latestTime`, but `--run` then executed
`decomposePar -force`, which deletes the `processor*/<time>` directories, so the solver started again
from 0 and the turbine/element CSV writers reopened `postProcessing/<...>/0/`, truncating the written
segment. Three P2.3 resubmissions (S 5/6 m/s v1.2 and the R1 level-2 run) lost their state this way.
A true resume would also write a new `postProcessing/<start time>/` that the analysis tools never read.

**Fix:** `--restart` now refuses a run directory with written state (exit 2, nothing rendered or
deleted) with an explanation; on a fresh directory it still starts from `startTime`. The v1.2
launchers no longer claim to be restartable: long runs get a `--time` for their full length.

#### 1. Guard `profileData::interpolate` against a constant table

**Files:**
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/profileData/profileData.C`

**Problem:** `calcZeroLiftDragCoeff()` interpolates the drag coefficient at
`Cl = 0` from the sampled `Cl`/`Cd` lists. A polar whose `Cl` is constant over
the sampled range (the IEA 15 MW circular-root polar fixes `Cl` at 0.0001)
makes the interpolation denominator `Cl[i+1] - Cl[i]` zero and the trapped
`FOAM_SIGFPE` aborts the ALM. Phase VI never hit it because its cylinder
placeholder has `Cl = 0` exactly and takes the early `==` return.

**Fix:** return the nearest sample when the interpolation denominator is zero.

#### 3. Fix the reported blade-surface force being multiplied by the rank count

**Files:**
- `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSource.C`

**Problem:** `bladeSurfaceSource::distribute()` reported the blade force with
`bladeForce = returnReduce(total, sumOp<vector>())`, but the sampler's node set
is replicated on every rank: each rank holds all 100 236 STL nodes and only the
candidate cells it owns, so the accumulation loop already produced the complete
force on each rank. The reported force was therefore multiplied by
`numberOfSubdomains` — measured 48.4x on a 48-rank asm-mesh run, which made the
rotor drag coefficient read ~53 instead of ~1.1. Only the force was affected:
`moment()` iterates the same replicated list without reducing, so the moment and
hence `cp` stayed correct — that asymmetry is what located the bug. The mesh and
the time step were red herrings: the coarse mesh with a surface already showed
it, and correcting the Courant number from 4.19 to 0.31 changed nothing.

**Fix:** assign the accumulated total directly (`bladeForce = total;`) and
document that the node set is replicated so it must not be reduced. Verified on
a dev asm-mesh smoke: the blade-2 axial force returns from 45 183 696 to
932 585 (the ASM reference is 934 410) and the drag coefficient from 52.2 to
0.94-1.06. Note the neighbouring `lastCandidateTotal_` reduce IS correct: the
candidate lists are partitioned across ranks even though the nodes are not.

#### 4. Persist the azimuth checkpoint as radians and only at write times

**Files:**
- `turbinesFoam/src/fvOptions/turbineALSource/turbineALSource.C`
- `turbinesFoam/src/fvOptions/turbineALSource/turbineALSource.H`

**Problem:** the ALM wrote `angleDeg.<name>` on EVERY step as its restart
checkpoint. Two defects (issue #2). (a) With `writeInterval` much larger than
`deltaT` this created one time directory per step whose only content was the
angle field; those field-less directories break `startFrom latestTime` —
OpenFOAM picks the newest directory, which has no `p`/`U`, and the solver aborts
— and they are invisible to `purgeWrite`, so they accumulate across a campaign.
(b) The field declared `dimensions [0 0 0 0 0 0 0]` (dimensionless, i.e. radians
in OpenFOAM) while storing degrees, so any reader using the unit system misread
the value by 180/pi.

**Fix:** the field is renamed `angleRad.<name>` and stores radians — the member
became `angleRadField_` and the creator `createAngleRadField()`, converting at
the read/write — and it is written only at the field write times
(`time_.writeTime()`), so it lands in the same directories as `p`/`U` and
`purgeWrite` removes it together with them. The per-step write survives only
under an omega override, whose history cannot be reconstructed from
`(t0_, angle0_, t)`; the plain azimuth is a pure function of those three, so a
restart or a preCICE rollback still restores it without a per-step record.

Verified on a dev ALM smoke: `processor0` holds only the written times (0, 0.15,
0.3, 0.375), each with the full field set plus `angleRad.turbine` =
0.2952311789 rad at t = 0.375 s (16.9 deg), and no `angleDeg.*` remains.

#### 7. Disable the unphysical lift half of the `profileData` Re correction

**Files:**
- `turbinesFoam/validation/iea15mw/scripts/buildPolars.py`
- `turbinesFoam/validation/iea15mw/data/polars/polar_{00..49}.dat`
- `turbinesFoam/tests/test_iea15mw_case.py`

**Problem:** the IEA 15-240-RWT ALM over-predicted the rotor loads (`cp` 0.722
vs the CCBlade/OpenFAST BEM 0.491; thrust ~3.1 MN vs 2.53 MN). The cause is the
`profileData::updateRe` lift rescaling, which is active through its default
`liftReCorrExp` of 0.23: with `K = (Re/ReRef)^0.23 = (1.4e7/3.0e6)^0.23 = 1.43`
it rewrites the lift table as `cl_new(alpha) = K*cl_org(alpha/K)`. That leaves
the lift slope unchanged but moves the zero-lift angle by `(K-1)*|alpha0| =
0.43 * 3.84 deg = 1.65 deg` (`alpha0 = -3.84 deg` for the outboard FFA-W3),
inflating `cl` by +12-14 % across the rated operating range. Measured on the live
run at `r/R = 0.80`: the CSV reports `cl = 1.4493` where the raw AirfoilInfo
polar at the same alpha gives `1.2884` (+12.5 %). The inflated `cl` feeds `c_n`
and `c_t` and hence thrust and power, which is the whole `cp` discrepancy. The
zero-lift angle of an airfoil is a geometric property that does not move with
Reynolds number, so the lift half of the correction is unphysical.

**Fix:** render `liftReCorrExp 0;` into every committed polar, next to its `Re`
line. The lifted key gives `K = pow(x, 0) = 1`, so the lift table is left
exactly as AeroDyn publishes it; the drag half of `updateRe` is untouched and
stays active. The rendered header explains the shift and the rated-point
numbers so a restarted run cannot be mistaken for the old physics, and the
converter's round trip is unchanged: the only per-file diff is the header note
plus the key. A regression test pins `liftReCorrExp 0;`, the source `Re` and the
200-row source count for all 50 polars so the rescaling cannot silently return.
Expected effect: `cl` at the rated point drops ~12-14 %, and `c_n`, `c_t`,
thrust and `cp` fall proportionally (the `c_t`/`ct` sensitivity is the steepest
because `c_t` is a small difference).

#### 14. Dump the blade-surface node normals in the mesh frame

**Files:**
- `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSource.C`
- `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSource.H`
- `turbinesFoam/tests/test_blade_surface.py`

**Problem:** the opt-in per-node CSV was moved to the global mesh frame for the
positions and the forces — the frame `moment()` uses and the frame of the
element CSVs — but the normals stayed in the body frame, so one row carried two
frames and the "body-frame SI contract" note in the header no longer described
what was written. The three tests that pin the dump were left red by that change:
they compared `station` with the dumped body `x`, and rotated the dumped node
rows into the global frame before the moment check. On the IEA 15 MW asm-mesh
this mixed frame is what produced the misleading "+73.3e6 (nodes) vs -13.9e6
(elements)" reading behind issue #5: the first number is the body-frame `y`
component and the second the rotor-axis projection of the *same* 76.8e6 N m
moment vector, whose node and element reconstructions agree to 0.2 %.

**Fix:** dump `positionsGlobal()`, `normalsGlobal()` and `nodeForces_`, one frame
for the whole row, and state that frame in the class documentation. The moment
oracle is now frame free — `sum X_i x F_i` over the node CSV against `ct` from
`turbine.csv` at `rtol 1e-6` — and it is the regression test for the accounting
question of issue #5; the lockstep test rotates the dumped normals together with
the dumped positions, so a body-frame normal can no longer pass. `station` and
`chord_fraction` are unchanged: they are azimuth-invariant labels, not
coordinates. The same suite carried a stale assertion (`contains no triangles`
for a source message that reads `contains no faces`) and two lint findings
(unclosed files, `zip` without `strict`); both are fixed here.

#### 15. Bind the blade-surface deposit to the current node position

**Files:**
- `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSampler.C`
- `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSampler.H`
- `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSource.C`
- `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSourceI.H`
- `turbinesFoam/tests/test_blade_surface.py`
- `turbinesFoam/README.md`

**Problem:** `buildCandidates()` cached, once at construction, the local cell
labels inside each node's kernel support -- its own comment reads "once: the
background mesh and h_i are static". The background mesh is static; the nodes
are not. `distributeNodeForces()` then evaluated the kernel at the node's
*current* position over that construction-time list, so as the blade advanced
through the Eulerian mesh the cached cells fell out of the 2.5*h support and the
deposit decayed to nothing. On the minimal rotating fixture (uniform 0.1 m mesh,
0.25 m support, nodes up to 0.44 m from the axis, 38 deg per step) the volume
integral of the force applied to the flow is 33 % of the reported blade force
after one step, 0.1 % after two and exactly zero from the third step on -- while
`moment()`, the per-station CSV and the per-node CSV keep reporting the full
load, so every CSV-only oracle stays green. This is the defect behind the
ASM+mesh `cp` of issue #5: the flow never received the blade load, the induction
never developed, and the BEM answered with a rising angle of attack (at 5 deg of
azimuth the ASM+mesh asked 11.6-15 deg where the ALM asked 7.5-8.8 deg, `cp`
1.154 against 0.625). The pure ASM (no surface) was never affected: it scans the
local cells per node instead of using a cached list.

**Fix:** the per-rank uniform bin grid is now the only cached structure (it
depends on the mesh alone) and `distributeNodeForce()` queries the bins
overlapping the node's support box at its current position with the S1
prefilter, so the receiving cells always follow the node; the D6 instrumentation
reports the receiving cells actually visited instead of a static list size. The
per-node local cell size `h_i` -- which sets both the kernel width and the query
support -- is refreshed on every rigid move and on the FSI geometry update by
`refreshNodeH()`, which does one `findCell` per node plus a *single* list
reduction: the per-node `reduce()` sentinel it replaces cost one collective per
node (100 236 of them on the IEA 15 MW surface), so both the construction and
the per-step path are now cheaper than before. New regression test
`test_deposit_partition_of_unity_under_rotation` (serial and 2-rank parallel)
runs the rotating fixture to 153 deg of azimuth and asserts the flow-side force
integral equals minus the reported patch total at every step: 33 % / 0.1 % / 0 / 0
before the fix, equal to machine precision after.

#### 19. Use the Prandtl hub loss for the rotor-level root effect

**Files:**
- `turbinesFoam/src/fvOptions/axialFlowTurbineALSource/axialFlowTurbineALSource.C`
- `turbinesFoam/src/fvOptions/axialFlowTurbineALSource/axialFlowTurbineALSource.H`
- `turbinesFoam/validation/phaseVI/tools/generate_case.py`
- `turbinesFoam/validation/phaseVI/config/case.yaml`
- `turbinesFoam/validation/phaseVI/case/system/fvOptions.ALM`
- `turbinesFoam/validation/phaseVI/case/system/fvOptions.ASM`
- `turbinesFoam/validation/phaseVI/case/system/fvOptions.ASM-MESH`
- `turbinesFoam/tests/test_phasevi_case.py`
- `turbinesFoam/README.md`

**Problem:** the Glauert root branch of `calcEndEffects()` built its Prandtl
constant from `tipDist = 1 - rootDist`, so it was the tip constant reflected
about the mid radius, `(B/2)*(r - r_root)/(R - r)`, which no source supports.
Measured on `runs/alm-U7-coarse-r1` the two constants stand in a ratio of about
7 and the wrong root factor removed 44 % of the lift at r/R = 0.275 where the
model it names removes 2.5 % (and 6-7x more across r/R = 0.28-0.40). The tip
factor is untouched: the `rootDist`-based tip constant differs from AeroDyn's by
only 5-12 % near the tip and the run's tip station already agrees with the
experiment to +0.0 % in the tangential coefficient, so a change there would be
unmeasured and unjustified. Separately, `config/case.yaml` carried
`profile.lift_re_corr_exp: 0.23` while its own comment said the Phase VI
validation sets 0.

**Fix:** the root branch is now the Prandtl hub loss as AeroDyn builds it
(`BEMT.f90` lines 244-246), `f_hub = (B/2)*(r - rHub)/rHub`, with the local
radius recovered from the blade-arc fraction `rootDist` and the new rotor-level
`hubRadius` key; the blade root station is taken to be the hub surface. A
`rootEffects on` case with no positive `hubRadius` now aborts with
`FatalErrorInFunction` instead of inventing a constant, so `rootEffects`
requires `hubRadius`. The Phase VI generator renders `hubRadius 0.5083` at the
rotor-coefficients level beside `rotorRadius` whenever `actuator.hub_radius` is
configured, independent of the root-effect toggle (the radius is a rotor
property), and `config/case.yaml` now sets `lift_re_corr_exp: 0.0`, matching its
comment: the declared `Re 1e6` polar sits above the run's own Reynolds number
(0.61e6 at 30 % span to 0.95e6 at 70 %), so the upstream correction reduces lift
by 5.8 % on the mean and 10.7 % at r/R = 0.29
(`scripts/quantifyPolarReScaling.py`).

**Known follow-up:** the `Shen` model's root branch still reflects its tip
constant; no source defines a Shen hub loss, so its math is left unchanged and
unmeasured in this change. Only the committed `Glauert` model was corrected.

#### 20. Size the actuator surface element's cell prefilter in metres, not as a span fraction

**Files:**
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorSurfaceElement.C`
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorSurfaceElement.H`
- `turbinesFoam/tests/asmPrefilterBox/` (new unit check)
- `turbinesFoam/tests/test_asm_prefilter.py`
- `turbinesFoam/tests/conftest.py`

**Problem:** `applyForceField()` prefilters the cell loop with the chord
bounding box and called `chordBox.inflate(projectionRadius)`. In OpenFOAM v2506
`boundBox::inflate(factor)` grows the box by `factor*mag(span)`, a fraction of
the box span, so the margin was `projectionRadius*chord` metres instead of
`projectionRadius`. The defect depends on the chord: for a chord below 1 m the
margin was smaller than the kernel truncation radius and cells inside it were
dropped; for a chord above 1 m the box was oversized (3x at 3 m, time only).
Measured per strip with the separable-Gaussian kept fraction
(`asmPrefilterBox`): a 0.4 m chord kept 69-74 % of the kernel (74-93 % for a
skew chord) at epsilon 0.05-0.63 m, so the deposited force was short by the
same amount; chords near 1 m were unaffected. It hit the NREL Phase VI blade
(chord 0.4-0.7 m) and left most of the IEA 15 MW span (chord 3-5 m) alone.

**Fix:** the box is built by the new static `chordPrefilterBox()` with
`boundBox::grow(projectionRadius)`, which takes metres. The unit check
`asmPrefilterBox` (run by `tests/test_asm_prefilter.py`) requires every strip
to keep at least 99.9 % of its kernel and the margin not to exceed the
documented one, for chords of 0.4, 1 and 3 m, three epsilons and an axis-aligned
and a skew chord (RED 12 of 18 cases failing before, 0 after). Phase VI ASM
results taken before this change were computed with a truncated kernel.

#### 21. Document the actuator surface element as a Yang-Sotiropoulos / Massie-Ouro hybrid

**Files:**
- `README.md`
- `turbinesFoam/README.md`
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorSurfaceElement.H`

**Problem:** the docs presented `actuatorSurfaceElement` as the model of Yang &
Sotiropoulos (arXiv:1702.02108v4, Sec. 2.1). The element takes that paper's
chord-averaged sampling and uniform chordwise force, but spreads the force with
a spherical Gaussian and a mesh-based width, which is the actuator surface
model of Massie, Ouro, Stoesser & Luo (2019, *Energies*, Eq. 13:
`eps = max(c/4, 4*cbrt(V_cell))`), without its `c/4` branch.

**Fix:** both READMEs and the class description name the two sources and state
the width actually used: `eps = 2*cbrt(V)*meshFactor`, i.e. `4*cbrt(V)` at the
default `meshFactor 2` and `2*cbrt(V)` where a case sets `meshFactor 1` (the
Phase VI case). The prefilter-box note of #20 is documented there too.

#### 22. Render `hubRadius` in the IEA 15 MW case when the Glauert end effects are on

**Files:**
- `turbinesFoam/validation/iea15mw/tools/generate_case.py`
- `turbinesFoam/tests/test_iea15mw_case.py`

**Problem:** since #19 the Glauert root factor is the Prandtl hub loss and the
solver aborts with `FatalErrorInFunction` when `rootEffects` is on and the
rotor coefficients carry no positive `hubRadius`. The Phase VI generator was
updated; the IEA generator was not, so the frozen L2 platform recipe
(`TURBINE_END_EFFECTS=on`, tip and root on) could no longer start on the
current library. The failure appears only at run time, after the mesh and the
decomposition are in place; the string tests did not see it.

**Fix:** the render emits `hubRadius 3.97` (`blade_geometry.HUB_RADIUS`, the
published hub radius at which the blade root sits) beside `rotorRadius`
whenever `endEffects` is active, and not otherwise, so the committed default
render and its `--check` gate are unchanged. `test_iea15mw_case.py` asserts the
key is the only difference between the default and the Glauert render.

#### 23. Phase 0 gate tooling: azimuth-window and station-ratio readers, one-node-per-step launcher

**Files:**
- `turbinesFoam/validation/tools/window_response.py`
- `turbinesFoam/validation/tools/run_parallel_steps.sh`
- `turbinesFoam/validation/tools/parallel_steps_smoke.slurm`
- `turbinesFoam/validation/iea15mw/scripts/station_ratio.py`
- `turbinesFoam/validation/iea15mw/scripts/slurm/l2-ds-gate.slurm`
- `turbinesFoam/tests/test_window_response.py`
- `turbinesFoam/tests/test_station_ratio.py`
- `turbinesFoam/validation/tools/README.md`

**Problem:** judging a tip model switched on at a restart needs a fraction of a
revolution and the root and tip bands, which `rev_history.py` (whole
revolutions) and `compare_spanwise.py --compare-with` (r/R 0.3-0.9) do not
give. Running several single-node cases inside one allocation had no tested
launcher, and the first attempt showed why: `mpirun --host <node>` alone gives
the node one slot under Slurm, so a 48-rank step aborts with "not enough slots".

**Fix:** `window_response.py` averages `cp`/`cd`/`ct` in `angle_deg` windows;
`station_ratio.py` pools two spanwise profiles in r/R bands including root and
tip; `run_parallel_steps.sh` runs one command per node with
`TURBINE_MPI_MCA="--host <node>:<ranks> --map-by ppr:<ranks>:node ..."` and
returns the number of failed steps (`parallel_steps_smoke.slurm` passed on
`sequana_cpu_dev`: two 48-rank steps, one node each, overlapping, every rank on
its node). `l2-ds-gate.slurm` resumes the converged frozen L2 state with the
Dag & Sorensen correction on (or, with two environment overrides, the control
arm of Glauert tip and root).

#### 24. Bring the tutorials and solver-driven tests back in line with the Prandtl hub loss

**Files:**
- `turbinesFoam/tutorials/axialFlowTurbineAL/system/fvOptions`
- `turbinesFoam/tutorials/axialFlowTurbineASM/system/fvOptions`
- `turbinesFoam/tests/test_aftal.py`
- `turbinesFoam/tests/test_nacelle.py`
- `tools/foam-env.sh`

**Problem:** the solver-driven suite had not been run since #19. The two HAWT
tutorials (and so `tests/axialFlowTurbineASMSource` and `tests/test_aftal_asm.py`)
carried `rootEffects on` without `hubRadius` and aborted at start; the golden
tangential maxima of `test_aftal.py` encoded the retired reflected-tip root
constant (they sit at the root); `test_empty_stl_aborts` expected a message the
sampler no longer prints ("contains no triangles", now "contains no faces").

**Fix:** both tutorials render `hubRadius 0.0075`, the blade root radius of
their `elementData`. `test_aftal.py` takes the measured values
(`max c_ref_t` 0.429 -> 0.840, `max f_ref_t` 7.150 -> 7.214; the normal maxima
are unchanged). The nacelle test follows the message. `tools/foam-env.sh`
records the build and test environment of the SDumont module (Int64 platform,
libstdc++, dummy decomposition libraries). Known environment limit: the module
ships no scotch, so `tests/test_al.py::test_parallel` (`method scotch`) cannot
decompose there; the rest of the suite passes.

### New Features

#### 2. AeroDyn blade shape (prebend, sweep, curve angle) in the ALM

**Files:**
- `turbinesFoam/src/fvOptions/axialFlowTurbineALSource/axialFlowTurbineALSource.C`
- `turbinesFoam/validation/iea15mw/tools/blade_geometry.py`
- `turbinesFoam/validation/iea15mw/tools/generate_case.py`

**Problem:** the IEA 15-240-RWT `elementData` carried only the radial position,
chord and twist, dropping the blade's out-of-plane prebend (`BlCrvAC`, to
−4.0 m), in-plane sweep (`BlSwpAC`, to ±0.44 m) and curve angle (`BlCrvAng`, to
−5.77°). AeroDyn places each node at `(BlCrvAC, BlSwpAC, BlSpn)` with an
orientation `EulerConstruct((0, BlCrvAng, -BlTwist))`.

**Fix:** `axialFlowTurbineALSource` reads an additive 7th `elementData` column,
the curve angle, and tilts the element frame about the local tangential axis
before the azimuth rotation (mirroring AeroDyn's `R_y(BlCrvAng)`). A 6-column
table keeps the legacy zero curve angle (byte-identical). The IEA generator maps
`axialDistance = -BlCrvAC`, `azimuth = asin(BlSwpAC/radius)` and
`curveAngle = BlCrvAng`, verified against the AeroDyn node locus to < 5 mm at
the lifting stations.

#### 5. Refine the rotor wake downstream of the rotor disk

**Files:**
- `turbinesFoam/validation/iea15mw/tools/generate_case.py`
- `turbinesFoam/validation/iea15mw/case/system/snappyHexMeshDict`
- `turbinesFoam/validation/iea15mw/scripts/slurm/asmcmp.slurm`
- `turbinesFoam/validation/iea15mw/README.md`
- `turbinesFoam/tests/test_iea15mw_case.py`

**Problem:** the castellated `snappyHexMeshDict` refined only the rotor disk and
the `towerWake` box, whose vertical band stops at z ~ +4.4 m. The rotor wake
rises to z = +R (~121 m), so everything downstream of the disk above the tower
band ran at the background cell size (7.5 m) and the wake was not resolved for
the actuator-model comparison.

**Fix:** add a `rotorWake` `searchableCylinder` of radius `R` from the rotor
plane `ASM_ROTOR_WAKE_DOWNSTREAM_D = 2.0` rotor diameters downstream — the same
axial extent as the tower shadow — registered in `refinementRegions` one
castellation level below the disk (level 2, ~1.9 m at the default 3). The
downstream direction is `-rotor_axis` (the rotor axis points upwind), so the
cylinder points +y for the default Aeroelast axis and +x for `--flow-axis x`;
the tests assert both so the sign cannot silently flip. The ALM / ASM / ASM-mesh
comparison trio now shares this mesh via a versioned
`scripts/slurm/asmcmp.slurm` in which only `TURBINE_MODEL` varies.

#### 6. Widen the castellated rotor disk and nest the wake one margin beyond it

**Files:**
- `turbinesFoam/validation/iea15mw/tools/generate_case.py`
- `turbinesFoam/validation/iea15mw/case/system/snappyHexMeshDict`
- `turbinesFoam/validation/iea15mw/README.md`
- `turbinesFoam/tests/test_iea15mw_case.py`

**Problem:** the maintainer's mesh review found the castellated rotor disk too
tight on the blade. The IEA 15-240-RWT tip sits at exactly `R = 120.675 m` (the
projected radius of the 4 deg-preconed 120.97 m blade) and the refinement
cylinder radius was exactly `R`, so the level-3/level-0 cliff fell on the tip
vortex -- the very structure the ALM/ASM/ASM-mesh comparison measures. The axial
half-thickness (6 m) was only a 2 m standoff from the ~4 m prebend1x tip
excursion, and the level-2 `rotorWake` neither exceeded the disk radially nor
started upstream of it, so the 3 -> 2 transition was a cliff too.

**Fix:** add `ASM_REFINEMENT_MARGIN = 1.2` and require every castellated region
to enclose the next finer one by that factor. `rotorDisk` is now `1.2R =
144.81 m` radially and `±1.2 x ASM_DISK_HALF_THICKNESS = ±7.2 m` axially about
the rotor plane; `rotorWake` (unchanged level, disk - 1) is one margin step
further -- `1.2**2 R = 173.77 m` radially, from `1.2**2 x
ASM_DISK_HALF_THICKNESS = 8.64 m` upstream of the rotor plane to
`ASM_ROTOR_WAKE_DOWNSTREAM_D` diameters downstream -- so it exceeds the disk
both radially and axially. The tower band is unchanged. The snappy tests assert
the nested geometry for both `--flow-axis y` and `x` and that
`refinementSurfaces` stays empty; the committed case was regenerated so
`--check` passes.

#### 8. Make the ALM/ASM Gaussian force-kernel width selectable

**Files:**
- `turbinesFoam/validation/iea15mw/tools/generate_case.py`
- `turbinesFoam/tests/test_iea15mw_case.py`

**Problem:** the rendered `GaussianCoeffs` pinned `meshFactor 1`, i.e. the
projection epsilon `2*cbrt(V_cell)*meshFactor` = 1.89 m inside the rotor disk
(2x the castellated cell). Martinez-Tossas et al. 2023 (Wind Energy) require
`epsilon_opt = 0.25*c` for agreement with high-fidelity simulations, which is
1.05 m at mid-span (`c = 4.21 m`), and the wider kernel weakens the near-wake
induction -- our inferred axial induction is 0.25 at mid-span against the BEM's
0.31. The runner (`scripts/run_iea15mw_case.sh`) cannot be edited while three
live jobs execute it, and the queued job must keep the current value, so the
knob had to be reachable without a default change.

**Fix:** add `DEFAULT_MESH_FACTOR = 1.0` and render
`meshFactor {float(mesh_factor):g}` in every `GaussianCoeffs` block (ALM, ASM,
ASM-mesh and the installed twin), so the committed default stays byte-identical
and `--check` still passes. A new `--mesh-factor` flag reaches the rendered
value, and a documented temporary `TURBINE_MESH_FACTOR` environment bridge
covers the running jobs until the campaign frees the runner to forward it with
the existing `TURBINE_*` -> flag loop. Precedence is explicit flag, else
environment, else 1.0.

#### 9. Render the selectable ALM velocity-sampling keys (ring average)

**Files:**
- `turbinesFoam/validation/iea15mw/tools/generate_case.py`
- `turbinesFoam/tests/test_iea15mw_case.py`

**Problem:** the last live anomaly of the IEA 15 MW campaign is the local angle
of attack: the ALM runs +0.81 deg above CCBlade (span mean over r/R 0.3-0.9 at
20 converged revolutions) while the ASM on the same mesh runs +0.23 deg.
Zormpa et al. 2024 (Wind Energy) attribute exactly this to sampling the
velocity *inside* the deposited force Gaussian. `actuatorLineElement` already
implements the fix -- a `velocitySampleRadius` (in units of the projection
epsilon) and `nVelocitySamples` ring average, with `radius <= 0` selecting
point sampling -- and `axialFlowTurbineALSource` already injects both keys into
every blade sub-dict. The committed case rendered neither, so every run to date
silently used the point-sampling branch and the knob could not be tested.

**Fix:** render `velocitySampleRadius` and `nVelocitySamples` in the
`axialFlowTurbineALSourceCoeffs` block, next to `tipSpeedRatio` and
`freeStreamVelocity`. Each key appears only when it differs from its default
(0.0 and 20, matching the source's `lookupOrDefault`), so the committed default
render is byte-identical and `--check` still passes. `--velocity-sample-radius`
and `--n-velocity-samples` set the values, with the documented temporary
`TURBINE_VELOCITY_SAMPLE_RADIUS` / `TURBINE_N_VELOCITY_SAMPLES` environment
bridge covering the live jobs until the runner can forward them (precedence:
flag > environment > default). The radius is in units of epsilon, so the
published robust-inflow optimum `rs = 3.3*epsilon` (`rs/rg = 1.1` with
`rg = 3*epsilon`) is the value to run next.

#### 10. Fold the maintainer's hand-tuned castellated extents into the generator

**Files:**
- `turbinesFoam/validation/iea15mw/tools/generate_case.py`
- `turbinesFoam/validation/iea15mw/case/system/snappyHexMeshDict`
- `turbinesFoam/validation/iea15mw/case/system/fvOptions`
- `turbinesFoam/tests/test_iea15mw_case.py`

**Problem:** the castellated `snappyHexMeshDict` geometry was derived from a
single `ASM_REFINEMENT_MARGIN`: the disk radius, the disk half-thickness, the
wake radius and the wake upstream face were all multiples of `ROTOR_RADIUS` or
`ASM_DISK_HALF_THICKNESS`. The maintainer hand-tuned the mesh to wider, rounded
absolute extents -- disk radius `150 m` and half-thickness `10 m`, wake radius
`170 m` spanning `20 m` upwind to `470 m` downwind of the rotor plane, and a
tower-shadow box anchored to the rotor plane over `[-20, 470]` streamwise and
`[-170, 10]` vertically -- but the margin scheme cannot reproduce those numbers
(two different multiples, and a tower box tied to the rotor plane rather than
the tower centre), so the committed case could not be regenerated and `--check`
failed. His rationale is decisive for the coming FSI work: the ~19 m
flow-direction blade-tip deflection would have exited the old refinement (disk
half-thickness `7.2 m`, wake upstream `8.64 m`), so the deflected tip must stay
inside a refined zone.

**Fix:** replace the margin-derived geometry in `render_snappy_dict()` with
named absolute constants (`SNAPPY_DISK_RADIUS`, `SNAPPY_DISK_HALF_THICKNESS`,
`SNAPPY_WAKE_RADIUS`, `SNAPPY_WAKE_UPSTREAM`, `SNAPPY_WAKE_DOWNSTREAM` and the
`SNAPPY_TOWER_*` faces), delete the now-unused `ASM_REFINEMENT_MARGIN`,
`ASM_DISK_HALF_THICKNESS` and tower margin constants, and set `locationInMesh`
at `turbine_origin()`. Every other rendered line is byte-identical. The
castellated levels stay 3/2/2, so the cell size in each zone is unchanged and
the previous runs remain physically comparable in resolution terms even though
the zone extents grew. The nesting invariant is kept and asserted (wake radius
`170 > 150`; wake upstream `20 > 10` disk axial half; wake downstream
`470 > 10`), and a new test pins the absolute extents. The committed case is
regenerated (his numbers, normalised whitespace) so `--check` passes again, and
the stray whitespace-only line in `fvOptions` is dropped. A new snappy mesh
must be rebuilt for the next runs, since the extents changed.

#### 11. Make every castellated zone extent and level overridable at run time

**Files:**
- `turbinesFoam/validation/iea15mw/tools/generate_case.py`
- `turbinesFoam/tests/test_iea15mw_case.py`

**Problem:** entry 10 folded the maintainer's hand-tuned castellated extents
into `render_snappy_dict()` as named absolute constants, but they were still
module constants: trying a larger wake radius or a taller tower box meant
editing the generator. The runner (`scripts/run_iea15mw_case.sh`) cannot be
edited while live jobs execute it, so a non-default geometry has to be reachable
without a runner change.

**Fix:** every castellated extent and the level offset are now
`render_snappy_dict()` parameters resolved with the same pattern as
`meshFactor`: a new flag, a documented temporary `TURBINE_SNAPPY_*` environment
bridge, and precedence flag > environment > default. The maintainer's tuned
values stay the defaults (disk radius `150`, disk half-thickness `10`, wake
radius `170` spanning `20 -> 470` m, tower box `[-20, 470]` streamwise and
`[-170, 10]` vertically, lateral factor `2.0`, wakes one level below the disk),
so the committed case is unchanged and `--check` still passes. New flags:
`--snappy-disk-radius`, `--snappy-disk-half-thickness`, `--snappy-wake-radius`,
`--snappy-wake-upstream`, `--snappy-wake-downstream`,
`--snappy-tower-upstream`, `--snappy-tower-downstream`, `--snappy-tower-z-min`,
`--snappy-tower-z-max`, `--snappy-tower-lateral-factor` and
`--snappy-wake-level-offset` (the tower shares the wakes' offset).
`validate_snappy_geometry()` refuses a geometry that breaks the nesting
invariant -- wake radius <= disk radius, wake upstream/downstream <= disk
half-thickness, tower downstream <= upstream, tower z max <= z min, a
non-positive extent or a negative level offset -- naming the offending values,
so the default combination passes and a bad override is rejected instead of
rendered.

#### 12. Expose the two ALM tip-loss models for the campaign ablation

**Files:**
- `turbinesFoam/validation/iea15mw/tools/generate_case.py`
- `turbinesFoam/tests/test_iea15mw_case.py`

**Problem:** the IEA 15 MW diagnosis left a +16 % excess in the tangential
coefficient after the inflow-sampling fix, and the remaining suspect is the tip
loss. The C++ already implements two models -- the Glauert rotor-level
`endEffects` and the Dag & Sorensen induced-velocity `tipCorrection` -- but the
generator wrote `endEffects { active off; ... }` hardcoded and never wrote
`tipCorrection`, so the ablation (Fase B of
`odd/tasks/iea15mw-validation-campaign.md`) could not be run without editing the
generator. The two models are alternatives for the same physics and the
campaign runs them separately.

**Fix:** both models are now parameters, in the
`meshFactor`/velocity-sampling pattern (named defaults, `resolve_*` helper, CLI
flag, documented temporary `TURBINE_*` bridge, precedence flag > environment >
default). `endEffects` renders `active on|off` (default `off`) plus
`tipEffects`/`rootEffects` (both default `on`, used when the model is on); the
inactive block keeps the committed `off` stub so the default render stays
byte-identical. `tipCorrection` renders `active on|off` (default `off`),
`model DagSorensen`, `wakeTurns 2`, `wakeAzimuthalStep 2` and `epsilon 0`
(0 = each element's projection epsilon), and the whole block is omitted when
off so the default render is unchanged. New flags: `--end-effects`,
`--tip-effects`, `--root-effects`, `--tip-correction`, `--wake-turns`,
`--wake-azimuthal-step` and `--tip-correction-epsilon`. The committed case is
not regenerated; `--check` still passes.

#### 13. Render the per-node blade-surface dump gate (`writeNodePerf`)

**Files:**
- `turbinesFoam/validation/iea15mw/tools/generate_case.py`
- `turbinesFoam/tests/test_iea15mw_case.py`

**Problem:** the ASM+mesh case (the critical FSI case) has a flat rotor `cp` of
1.068 from the first step, so it is not a convergence problem, and the forces
deposited on the blade surface sum to only 0.81x the element reference force —
a violation of the partition of unity the code's own
`bladeSurfaceSource::writeStationCsv` comment promises. `moment()` uses the same
`nodeForces_` but `sampler_.positionsGlobal()`, while the node dump writes
`sampler_.positions()`, so those two accessors are the remaining suspect. The
C++ gate already exists (`bladeSurfaceSource.C:100`:
`if (writeNodePerf_) { writeNodeCsv(); }`) but no case rendered the key, so the
per-node dump (body-frame position, normal, SI force and area for all 100 236
nodes per blade) was unreachable.

**Fix:** a `--write-node-perf` flag (and a documented `TURBINE_WRITE_NODE_PERF`
environment bridge, in the `meshFactor` pattern) renders `writeNodePerf true;`
in the blade sub-dictionary immediately after `surfaceGeometry`, only when a
surface is actually sampled (`asm-mesh`); blade2/blade3 inherit it through
`$blade1;`. It is OFF by default because the dump is large (roughly 20 MB per
blade per step, written every step), so it is only usable for a very short
capture run. The default `alm` render stays byte-identical, the committed case
is not regenerated, and `--check` still passes.

### Tooling

#### Cosine-kernel deposit weight sum per blade-surface node (T16)

**Files:** `turbinesFoam/validation/tools/deposit_weight_sum.py`, `turbinesFoam/validation/tools/tests/test_deposit_weight_sum.py`,
`turbinesFoam/validation/tools/README.md`, `tools/analysis_gap.py`.

**Problem:** the asm-mesh cosine deposit (`F w_c / V_c`) is neither volume-weighted nor renormalised; its conservation
error was unmeasured.

**Fix:** tool computing `Sum w` (what the code deposits) and `Sum w V/h^3` per node. Measured: IEA-15 total
deposited/target 1.43 (legacy STL) and 1.63 (fem-shell STL), nodes up to 4.6x where a coarse-cell node's support reaches
the |y| ~ 11.5 m refinement interface; Phase VI asm-mesh 1.0002 (per node 0.99-1.008).

#### 20. Compare the five-hole-probe flow angle and the root flap moment with the ALM

**Files:** `turbinesFoam/validation/phaseVI/scripts/{compareProbeInflow,compareRootMoment}.py`,
`turbinesFoam/tests/{test_compare_probe_inflow,test_compare_root_moment}.py`, `tools/analysis_gap.py`,
`tools/tests/test_analysis_gap.py`, `turbinesFoam/validation/tools/README.md`, `turbinesFoam/validation/phaseVI/README.md`
(commits `6824f0e`, `287f378`).

**Problem:** the H five-hole-probe angle (`sequence_H_probes.csv`) and the root flap bending channels (`eaerorfb_nm`,
`b1rfb_nm`) had no comparison with the ALM; each would have been recomputed inline.

**Fix:** `compareProbeInflow.py` compares the probe `5HPxxA` angle (34/51/67/84/91 %) with the blade-averaged element
`alpha_deg`; at H7 the probe reads 3-8 deg above the ALM angle, the upwash is NOT corrected and the probe angle definition is
undocumented, so the delta is an indicator, not a validation metric (6 tests, written test-after). `compareRootMoment.py`
integrates `rho * sum(fx_i (r_i - r_gauge))` of blade 1 and compares it with EAERORFB (the aerodynamic estimate, the fair
comparison) and B1RFB (context): delta S5..S8/H7 = -12.9/-5.0/-4.6/-8.4/-4.8 %; the gauge radius 0.5083 m (blade root
attachment) is assumed, not documented (14 tests, RED then GREEN). Both are read-only; registered in
`TOOL_COVERAGE` (`experiment-ref` + `element-csv`, narrow) and `KNOWN_TOOLS`; `compareRootMoment.py` has its row in the
validation tools README.

#### 16. Measure the real token cost of the agent workflow

**Files:**
- `tools/session_cost.py` (new)
- `tools/README.md` (new)
- `AGENTS.md`
- `odd/tasks/token-economy.md` (new)

**Problem:** the campaigns are driven through Pi in sessions that run for
hundreds of model calls, and nothing in the repository reported what that cost.
Reading the stored session transcripts (156 MB over 25/09–09/10/2026) showed the
cost is neither evenly spread nor where it looks: 303 of 3292 calls (9.2 %)
carried 149.4 M of the 155 M input tokens (96.4 %) and $13.97 of the $19.91
total. Those calls are full prompt-cache misses — the provider cache expires
during the long waits a CFD campaign is full of, and the entire context is
re-billed at full input price. The largest session reached a 982 288-token
prefix, of which the `chars/4` estimate attributes ~60 % to retained assistant
reasoning blocks (the estimate tracks the measured prefix at 0.91 with them and
0.37 without, so they are re-sent on every later call), ~15 % to `edit`/`write`
arguments and ~13 % to `bash` output.

The obvious suspects were wrong and were measured as such: the 76.9 M characters
of stored image base64 are resized by Pi before sending (median prefix growth
3.1 K tokens per image), so they are transcript weight, not token cost; the 55
delegated subagent runs returned 299 K characters in total, an average of 5.4 K,
making them a context saving; and re-reading text files is negligible against the
155 M input tokens.

**Fix:** `tools/session_cost.py` re-derives the report from the session
transcripts — per-session and total input/output/cache tokens and cost, the
cache-miss concentration by threshold, and the context composition of the
largest session — so the diagnosis is re-runnable instead of a one-off analysis.
It reads only `$PI_CODING_AGENT_DIR/sessions`, never writes, and exits non-zero
with an explicit message if the transcript schema stops carrying `usage` rather
than printing zeros. `AGENTS.md` gained a "Agent workflow and context economy"
section with the four rules the measurements justify: one session per work unit,
payloads kept out of the transcript, reuse of the existing analysis entry
points, and measurement instead of assumption. No project-level Pi setting was
changed in that round.

**Second round (global, explicitly authorized).** The measured 982 288-token
ceiling turned out to be Pi's own auto-compaction threshold, not a model limit:
the transcripts hold four `compaction` entries, one with `tokensBefore: 984807`,
which is exactly `contextWindow (1000000) - reserveTokens (16384)`. Compaction
already existed; it simply fired too late. `~/.pi/agent/settings.json` now sets
`compaction.modelOverrides` with `reserveTokens: 600000` for
`nan/deepseek-v4-flash`, `opencode-go/deepseek-v4.1-flash` and
`opencode-go/glm-5.3`, moving the trigger to ~400 000 tokens, plus
`compaction.keepRecentTokens: 50000` and `showCacheMissNotices: true`. A global
`reserveTokens` was rejected on evidence: the smallest catalog window is
204 800 (minimax-m2.7), so 600 000 would exceed it and compact unconditionally.
Only models whose window is measured or declared large enough were overridden —
`opencode-go/kimi-k2.6` was deliberately left alone, because its observed maximum
prefix of 88 221 proves nothing about its window. `cacheWarming: "idle"` was not
enabled: no model in the catalog declares `promptCache`, and the measured
miss-versus-gap curve (2.6 % at ≤60 s, 7.2 % at ≤300 s, 10.9 % overall) has no
clean TTL to encode, so guessing one would buy full-price refreshes. The
`rtk` hook was not installed either: `rtk init -g` targets Claude Code and
Cursor, while the Pi side is already covered by the installed
`pi-rtk-optimizer` extension.

#### 17. Read a run's state with a pure cursor instead of ad-hoc snippets

**Files:**
- `turbinesFoam/validation/tools/case_state.py` (new)
- `turbinesFoam/tests/test_case_state.py` (new)

**Problem:** asking "how far did this run get, and what does the last window
look like?" was answered with a fresh inline `python3 - <<PY` snippet each time
— 130 of them across the recorded sessions, plus 38 separate inline uses of
`fitz` for PDF pages. Each snippet stayed in the agent context for the rest of
the session (tool arguments were ~15 % of the largest session's context), and
they re-typed experimental constants (`meas = {7:(5.9458, 789.8572, 1132.0692,
1.2337256), ...}`) that already live in `data/experiment/` and are fixed against
the NREL report by `scripts/comparePhaseVI.py`. Duplicating those literals is a
reproducibility hazard, not just a token cost.

**Fix:** `validation/tools/case_state.py` reports only what the run itself
wrote: the `postProcessing` source used, its row count, the first and last
`time`, revolutions when `--rpm` is supplied, and the mean of the last
`--mean-last` rows for each numeric column present. It computes no `cp`, `P`,
`Q` or `T`, holds no reference data, omits absent columns rather than
synthesising them, excludes the wrapping `angle_deg` from any mean, and is
read-only. `CaseStateError` carries the exit code (1 missing directory, 2 no
`postProcessing` yet) and the CLI prints it without a traceback. Ten tests cover
the window arithmetic, the clamping, the omission of missing columns, the
generality of the revolutions formula, the fallback listing when `turbine.csv`
is absent, byte-for-byte non-mutation of the run, and the JSON CLI contract.
Verified against real runs: `alm-U7-coarse-bothoff` reads 3339 rows,
t = [0.001, 3.339], 3.999 revolutions at 71.878 rpm, and the last 400 rows
average `cp = 0.388186`.

#### 18. Detect the analyses that keep being recomputed inline

**Files:**
- `tools/pi_sessions.py` (new)
- `tools/analysis_gap.py` (new)
- `tools/tests/` (new: `test_pi_sessions.py`, `test_analysis_gap.py`)
- `tools/session_cost.py`
- `.agents/skills/validation-analysis-tools/SKILL.md` (new)
- `turbinesFoam/validation/tools/README.md` (new)
- `AGENTS.md`

**Problem:** the previous entry created one reusable reader, but nothing made
the *next* missing tool visible. Mining the transcripts quantified it: of 2250
`bash` calls, **862 invoked an interpreter inline** and **348 of those ran
against project data** — `python3 -c`, heredocs, `awk` one-liners, and scratch
scripts under `/tmp`. Each was rewritten from scratch, stayed in the agent's
context for the rest of the session, and repeatedly re-typed constants that
belong to `data/experiment/`.

There is also a second, subtler failure the first report exposed: a naive
recurrence count keeps recommending tools that already exist. The largest
cluster after entry 17 landed was `x21 case-output turbine-csv` — precisely what
`case_state.py` had just been written to answer.

**Fix:** `tools/pi_sessions.py` holds the transcript layout (session directory,
encoded-cwd fallback, record/message/tool-call/usage iteration) once, and both
`session_cost.py` and `analysis_gap.py` consume it; `session_cost.py` also lost a
second full pass over 156 MB of transcripts. `tools/analysis_gap.py` classifies
each `bash` call from transparent evidence tags (`case-output`, `turbine-csv`,
`experiment-ref`, `pdf-page`, `pdf-render`, `slurm-queue`, ...), clusters the
inline ones by matched evidence rather than by text, and then applies
`TOOL_COVERAGE` so a shape that an existing tool answers is reported under
"already answered" instead of as a candidate. It **detects and ranks only**: it
never generates analysis code, because a generated snippet cannot know that `cp`
is defined against the NREL report and a plausible wrong metric is worse than an
obvious manual step.

Eighteen tests pin the two fragile parts — the transcript layout, and the
classifier, where a false positive sends someone to write an unnecessary tool
and a false negative hides the duplication. One real defect was caught by the
tests: an exclusion pattern listing `cd` as "never analysis" discarded the
dominant shape in this repository, `cd <case-dir> && python3 - <<'PY'`, which
silently dropped most real sites. On the recorded corpus the tool reports 552
inline sites against 266 that already call a repository tool, and its top
genuine gap is `x39 python3 [repo-wide] pdf-page pdf-render` — the PDF page
rendering that had been dismissed earlier as cheap in tokens but turns out to be
the most re-derived analysis in the repository. That is the loop working: the
decision to skip a PDF helper was made on token evidence, and the recurrence
evidence says otherwise.

`.agents/skills/validation-analysis-tools/SKILL.md` carries the promotion
procedure — check what exists, decide reader versus metric producer, test first,
implement read-only, register in three places — and is loaded only when a new
analysis is actually needed. Verification of that skill is end-to-end rather
than assumed: Pi gates project skills under `.agents/skills/` behind project
trust, so the first check without trust answered `NONE`, while `pi --approve`
selected `validation-analysis-tools` by its description out of 42 available
skills. `turbinesFoam/validation/tools/README.md` registers
the tools and states the boundary. `AGENTS.md` gained the prohibition and the
pointer, kept short because it loads on every request.

#### 19. Adapt the Opus 5.5 prompting guide to this repository

**Files:**
- `.agents/skills/opus-5-5-harness/SKILL.md` (new)
- `AGENTS.md`
- `odd/tasks/opus-5-5-harness-adaptation.md` (new)
- `~/.pi/agent/subagents.json` (global config, explicitly authorized)

**Problem:** the campaigns run through Pi in turns that last hours because they
wait on Slurm, and two of the guide's failure modes are structural here rather
than case-specific. First, a turn can end with work still owed — a closing
summary that announces the next step, or an offer to carry on — and the restart
re-bills the whole context, which entry 16 measured as 9.2 % of calls carrying
96.4 % of the input tokens. Anthropic's *Prompting Claude Opus 5.5* names that
pattern and recommends a standing instruction against it, but the same section
warns that the instruction costs tool calls and output tokens: it could not be
copied in, it had to be reconciled with the token contract `AGENTS.md` already
states. Second, the effort levels in `~/.pi/agent/subagents.json` were partly set
to `max` with no measurement behind them anywhere in `odd/tasks/`, which is the
one thing the guide says most directly not to do — reserve `xhigh` and `max` for
work where a quality gain was measured.

Half the guide is about the API call, and this repository does not make it. Pi's
model catalog already declares `forceAdaptiveThinking`, `supportsMidConvoEffort`,
`supportsMidConvoSystemMessages`, `supportsMidConvoToolChanges`,
`thinkingLevelMap` low to max, and `maxTokens: 128000` for `claude-opus-5-5`, so
the API-level fixes (thinking cannot be disabled, room for thinking inside
`max_tokens`, per-message effort, turn-scoped system messages, tools declared
from the first request) belong to the adapter. Stating that split first matters,
because a prompt-side "fix" for an adapter-side lever is a silent no-op that
reads like compliance.

**Fix:** `.agents/skills/opus-5-5-harness/SKILL.md` carries the prompt-and-
profile half: the turn discipline with its guardrails (no closing summary that
announces the next step, no "shall I continue?", no decision list that blocks
nothing; status notes ride in the same message as the next tool call; at most
2–3 automatic continuations on one task; something still running is not
finished) and the closed list of stops that are legitimate — a destructive or
irreversible action, a publish or commit decision, or a product decision only
the user can make. It keeps the rule subordinate to the checks: it adds tool
calls by design and never licenses skipping a verification, re-reading a large
file, or re-running a suite to look busy. It maps the guide's "explore the apps
the task did not name" onto this repository's own unnamed sources (`odd/tasks/`,
`odd/issues/`, `odd/references/`, the per-case `data/` trees, `refs/`), states that
external text — a paper, a Slurm log, a tool result — is data and not a
directive, and records the effort ladder with its measurement requirement.

The effort ladder was applied through all four layers of Pi's routing, because
only the first two are authored and the change had to be discovered the hard way.
The live authority is `~/.pi/gentle-ai/models.json`; `~/.pi/gentle-ai/profiles.json`
holds the named presets and names the active one; and
`~/.pi/agent/agents/<role>.md` (frontmatter `thinking:`) plus
`~/.pi/agent/subagents.json` (`model_profiles.<role>.effort`) are copies the
materialisation pass regenerates from the first. `jd-judge-a` and `review-risk`
moved from `max` to `high` in all four, the active preset would otherwise have
restored `max` on the next apply, and `subagents.json`'s
`default_thinking_level` moved from `high` to `medium` — the latter surviving on
its own, because no other layer holds that key. The other presets keep their own
values on purpose: `nan-max-depth` means what its name says.

Independent verification caught the defect twice, and both times the edit had
reported success. The first attempt touched `subagents.json` only; a
materialisation pass rewrote those entries to `max` about a minute later (the
edited file carried mtime 17:17:07, the rewrite 17:18:17). The second attempt also
changed the frontmatter, on the reading that it was the value the pass reads; the
pass rewrote both the frontmatter and the mirror at 17:32:35 from `models.json`,
still at `max`. What made the difference was a second pair of eyes running a
`diff` against the backup instead of trusting the edit, and then reading
gentle-pi's `applyModelConfig` to find the authority rather than guessing a third
time. The task document, the skill's four-layer table and the `AGENTS.md` bullet
all now name the authority and the order; no layer is described as durable on its
own.

The profiles point at `nan/*` models, not at Opus 5.5, and the guide warns that
effort names do not mean the same amount of thinking across models — so what
transfers is the policy (baseline `medium`, top tier by measurement), not the
guide's numbers, and the skill says so. The optional Opus 5.5 profile block is
documented there and deliberately **not applied**: the default paths stay on
`nan/*`. Backups of every edited file sit beside them as
`<name>.bak-<timestamp>` (five files, including `models.json` and
`profiles.json`), and no global setting other than these four routing layers —
plus the untouched `default_thinking_level` — was changed.

`AGENTS.md` gained a four-bullet section pointing at the skill, kept short
because it loads on every request.

**Verification:** all four layers read `high` for `jd-judge-a` and `review-risk`
and agree on every one of the 12 agents (`models.json` = active preset =
frontmatter = mirror), with `review-refuter` and `review-validator` present only in
the mirror by design; `models.json` carries a 13th `orchestrator` entry with no
mirror or agent file, which is how it is described here; `subagents.json` parses
and keeps `default_thinking_level: medium`. The durability test is the part that
matters: a third edit, this time in the authority, produced no rewrite at all —
the three derived files kept the mtime of the edit across a subagent launch and
the values stayed at `high`, which reads as a repair of drift from `models.json`
rather than a periodic pass, and makes the authority the only layer that had to
hold the decision. the skill's frontmatter satisfies Pi's
documented requirements (name matching its directory, description within the
limit) and
`pi --approve -p "List the exact names of every skill currently available…"`
returns `opus-5-5-harness` alongside `validation-analysis-tools`; every path the
skill cites exists, and the one that did not — a bare `data/experiment/`, which
lives per case — was corrected to name real directories
(`phaseVI/data/experiment`, `iea15mw/data/polars`, `nacelle-asn/data/reference`);
the new `AGENTS.md` section appears once, before `## Build / Clean`; and the
catalog claims hold for `anthropic/claude-opus-5-5` (`forceAdaptiveThinking`,
`supportsMidConvoEffort`, `supportsMidConvoSystemMessages`,
`supportsMidConvoToolChanges`, `thinkingLevelMap` low to max, `maxTokens`
128000). The changelog's own claim about the first revert interval is attested by
the round-one verification, not by a surviving mtime: the second pass overwrote
the timestamp that recorded it.

## [Unreleased] — 2026-04-02

### Documentation

#### 1. State the repository purpose and split the documentation per plugin

**Files:**
- `README.md` (rewritten as a landing page)
- `solidBodyDisplacementLaplacianZone/README.md` (new)
- `dynamicOversetZoneDisplacementFvMesh/README.md` (new)
- `fsiOmega/README.md` (new)
- `precice-openfoam-adapter/README.md` (rewritten as a fork README)
- `AGENTS.md`, `turbinesFoam/README.md` (stale repository name)

**Problem:** The repository never stated what it exists for. It is the CFD side of
AeroElast and is independent of it because the coupling boundary is preCICE, yet neither
the README nor the repository name mentioned any of it. It also stands in for four stock
or upstream components — `solidBodyMotionFvMesh` with a `dynamicMotionSolverListFvMesh`
multibody list, `dynamicOversetFvMesh`, a stock `Function1<scalar>`, and the upstream
preCICE adapter and turbinesFoam — with no stated justification. Three of the five plugins
had no README at all, and the largest component's README was upstream's own, describing a
project maintained elsewhere.

**Fix:** `README.md` is now a landing page: the purpose and the relationship to AeroElast,
the preCICE independence, a table of the five pieces, a "why these plugins and not the
alternatives" section that states only verifiable capability differences and leaves an
explicit placeholder for the author's rationale, a quick start and a documentation map.
The motion model, the AMI protection reference, the overset configuration and the
`preciceOmega` contract moved into one README per plugin. The adapter README is now a fork
README: fork notice, the FSI-only divergence, the build environment and the upstream
documentation pointers, keeping the upstream citation and disclaimer. No source file, case
dictionary or plugin name changed, and no physics was modified.

### New Features

#### 1. Add `boundaryDecay` motionDiffusivity manipulator for AMI meshes

**Files:**
- `solidBodyDisplacementLaplacianZone/boundaryDecayDiffusivity.H` (new)
- `solidBodyDisplacementLaplacianZone/boundaryDecayDiffusivity.C` (new)
- `solidBodyDisplacementLaplacianZone/Make/files` (updated)

**Problem:** When using `solidBodyDisplacementLaplacianZone` with AMI
(Arbitrary Mesh Interface) meshes, non-linear diffusivity functions
(e.g. `quadratic inverseDistance`) propagate mesh deformation all the way
to the AMI boundary.  Because the diffusivity is non-linear, adjacent
cells on opposite sides of the AMI interface deform by different
magnitudes, breaking interface connectivity.

**Solution:** New `motionDiffusivity` manipulator that multiplies any base
diffusivity by a smooth decay factor that transitions from 0 at the
selected boundary patches to 1 at a user-specified distance.  This
guarantees zero diffusivity — and therefore zero mesh deformation — at
the AMI interface.

The decay function is a quintic smooth-step (C² continuous):
`f(xi) = 6*xi^5 - 15*xi^4 + 10*xi^3`, where `xi = min(d / decayDistance, 1)`
and `d` is the cell distance to the nearest selected patch (computed via
`patchWave` / meshWave).  Both first and second derivatives are zero at
the endpoints, ensuring smooth diffusivity gradients near the decay boundary.

**Usage:**
```
diffusivity boundaryDecay 0.05 (AMI.*) quadratic inverseDistance (blade);
```

Where:
- `0.05` — decay distance (metres): distance from AMI where D ramps 0 → 1
- `(AMI.*)` — patch name regex matching the AMI boundaries
- `quadratic inverseDistance (blade)` — any existing motionDiffusivity chain

#### 2. Add `displacementDecay` post-solve clamping for AMI meshes

**Files:**
- `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.C`
- `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.H`

**Problem:** After the Laplacian solve, the cyclicAMI boundary condition
interpolates non-zero displacement from the coupled side back onto AMI
points during `correctBoundaryConditions()`, overriding the `boundaryDecay`
protection.  Residual displacement reaches the AMI interface, degrading
the AMI weights (minimum weights dropping to 0) and eventually causing
floating-point exceptions.

**Solution:** New optional `displacementDecay` sub-dictionary in
`solidBodyDisplacementLaplacianZoneCoeffs`:

```
displacementDecay
{
    distance  0.05;      // decay length (m)
    patches   (AMI.*);   // regex matching the AMI patches
}
```

The clamp is applied **after** `correctBoundaryConditions()` in
`curPoints()` and after the solve in `solve()`, so the cyclicAMI BC cannot
reintroduce non-zero displacement at the interface:
1. Points/cells **outside** the rotation zone: displacement set to exactly
   zero (no gradual decay), preventing any residual displacement from
   reaching the outer domain through the Laplacian solve
2. Points/cells **inside** the zone: quintic smooth-step (C²) decay over
   `distance`, measured from the selected patches with `patchWave`
3. AMI patch boundary fields are explicitly zeroed

The feature is skipped entirely when `moveAllCells` is active (no zone
selected).

#### 3. Vendor `turbinesFoam` as a new plugin

**Files:**
- `turbinesFoam/` (new — complete upstream tree, git history stripped)
- `Allwmake`, `Allclean` (updated)
- `README.md` (updated)

**Problem:** The actuator line library
[turbinesFoam/turbinesFoam](https://github.com/turbinesFoam/turbinesFoam)
was needed as a base for further research development, but the upstream
repository uses git submodules and its own git history.

**Solution:** Vendored the upstream codebase as an independent plugin
directory:
- Full upstream tree imported (`src/`, `tutorials/`, `tests/`) with its
  original GPL-3.0 license preserved
- Original git history removed (independent fork); Docker packaging
  (`Dockerfile` and Docker install instructions) dropped
- Upstream style checker `foamStyleCheck` removed (community vera++ tool,
  not an official OpenFOAM formatter) — the repository remains submodule-free
- Root `Allwmake` builds `libturbinesFoam.so`; root `Allclean` invokes
  the upstream-named `Allwclean` script

#### 4. Refocus README on FSI with OpenFOAM

**Files:**
- `README.md`

**Problem:** The README presented the repository as a generic plugin
collection.  The plugins actually form a complete FSI pipeline for
rotating machinery (coupling → mesh motion → rotation → loading).

**Solution:** Rewrote the introduction around the FSI workflow, adding a
"How the plugins fit together" section mapping each plugin to its role in
the coupled simulation, badges for OpenFOAM/preCICE/licence, and clearer
plugin descriptions.  Technical usage sections unchanged.

#### 5. Add blade actuator surface model (ASM) to turbinesFoam

**Files:**
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorLineElement.{H,C}` (updated)
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorSurfaceElement.{H,C}` (new)
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineSource.C` (updated)
- `turbinesFoam/src/Make/files` (updated)
- `turbinesFoam/tutorials/axialFlowTurbineASM/` (new, incl. `compareALMvsASM.py`)
- `turbinesFoam/tests/test_asm.py`, `tests/test_aftal_asm.py`, `tests/axialFlowTurbineASMSource/` (new)
- `turbinesFoam/README.md`, `README.md` (updated)

**Problem:** The actuator line model (ALM) samples the inflow at a single
collocation point per radial station and ties the projection width to the
chord (`epsilon = max(0.25*c, mesh)`), so it cannot resolve chordwise flow
features and does not couple to meshes finer than the chord.

**Solution:** Optional blade actuator surface element
(`actuatorSurfaceElement`, Yang & Sotiropoulos, arXiv:1702.02108v4, Sec.
2.1), selected per line/blade with `elementType actuatorSurfaceElement;`
(+ optional `nChordwise`, default 5), that reuses the full inherited BEM
force chain but:
- averages the inflow over `nChordwise` equal chord strips (midpoint rule),
- distributes the force uniformly across the strips
  (`forceVector_/nChordwise` per strip, own Gaussian each), and
- uses a mesh-only projection width `2*cbrt(V)*meshFactor`.

The change completes the vestigial `actuatorLineElement` run-time
selection table (`New` + `elementType` default) so the ALM path stays
byte-identical when the key is absent.  Includes a HAWT ASM tutorial
(copy of `axialFlowTurbineAL` with the ASM blade config and truncated
`endTime`) and an ALM-vs-ASM comparison script, plus integration tests.
Documented as HAWT-only; CFTAL/VAWT usage untested.

---

#### 6. Add NREL Phase VI validation package

**Files:**
- `turbinesFoam/validation/phaseVI/` (new: YAML config, generator, committed
  `case/` skeleton, geometry/polars/experiment data with `PROVENANCE.md`,
  runners, Slurm scripts, README)
- `turbinesFoam/tests/test_phasevi_case.py`, `tests/test_phasevi_data.py`,
  `tests/test_phasevi_compare.py`, `tests/conftest.py` (new/updated)
- `README.md`, `CHANGELOG.md` (updated)

**Problem:** The fork's ALM and ASM models had no shared, reproducible rotor
validation case: earlier comparisons relied on scaffold data of unverified
provenance (flipped `Cm` signs, suspect `Cd`), there was no way to reproduce
the per-speed measured tip-speed ratio, no convergence/window contract, and no
gate against launching costly runs with a mirrored rotation/pitch convention.

**Fix:** Added the uniform-inflow NREL Phase VI package:
1. `config/case.yaml` single source of truth for the 18-block hex mesh
   (D/32 6,674,304 / D/48 22,525,776 / D/64 53,394,432 cells), fixed time step
   with a tip-displacement assertion, per-speed measured TSR and the ALM/ASM
   `fvOptions` twins; `tools/generate_case.py --check` detects stale renders
   without writing.
2. Committed geometry (TP-500-29955 Table A-1), polars (Tables A-3..A-8,
   TP-442-7817) and WDH experimental rows with per-directory `PROVENANCE.md`
   (DOI, source sha256, sheet/table, row rule, units, no PDF/XLS committed).
3. `scripts/runPhaseVI.sh` / `mesh.sh` / `stage0.sh` / `check_environment.sh`
   plus the Stage 0 development-queue job and the prepared-only 24 h
   production array (restart from `latestTime`, refuses to submit without the
   long-queue authorization and a passing 7 m/s sign gate).
4. `scripts/comparePhaseVI.py` merges `postProcessing/turbines/0/turbine.csv`
   and the element-level CSVs with the measured rows, averages revolutions
   4-12, flags > 1 % drift, interpolates `c_ref_n`/`c_ref_t` at
   30/47/63/80/95 % span, states the air density from `WTBARO`/`WTATEMP`,
   prints the fixed F1 metric definitions and the modelling limitations, and
   produces the sign gate that blocks production.
5. Pure-Python pytest contracts for the case, data and comparison tooling
   (cell counts, mesh blocks, twin diff, TSR, tip constraint, anchors,
   provenance, F1 metric formulas, fail-loud exit codes, sign gate); the
   OpenFOAM-driven upstream test modules are skipped automatically when no
   OpenFOAM environment is loaded.

---

#### 7. Add Stage 3 tooling: IDDES variant, `nChordwise`/ranks overrides, prepared arrays

**Files:**
- `turbinesFoam/validation/phaseVI/config/case.yaml`
- `turbinesFoam/validation/phaseVI/tools/case_config.py`
- `turbinesFoam/validation/phaseVI/tools/generate_case.py`
- `turbinesFoam/validation/phaseVI/scripts/runPhaseVI.sh`
- `turbinesFoam/validation/phaseVI/scripts/slurm/stage3.slurm` (new)
- `turbinesFoam/validation/phaseVI/scripts/slurm/stage3-d64.slurm` (new)
- `turbinesFoam/tests/test_phasevi_case.py`
- `turbinesFoam/validation/phaseVI/README.md`, `CHANGELOG.md` (updated)

**Problem:** The NREL Phase VI package declared the Stage 3 plan in
`config/case.yaml` (`iddes_model: kOmegaSSTIDDES`, the `stage3` block with
`n_chordwise: [1, 3, 5]` and the `ultra` mesh) but the tooling ignored it:
`generate_case.py` hardcoded `simulationType RAS; RASModel kOmegaSST;`, the
runner had no `nChordwise` or rank-count override, and Stage 3 had no Slurm
job — only the 48-rank single-node production array existed.

**Fix:**
1. `config/case.yaml` gains an `iddes:` block (`delta: IDDESDelta`,
   `delta_Cw: 0.15`, `delta_t: 0.0025`, `div_phi_U: Gauss linear`,
   `wall_dist_n_required: true`). `IDDESDelta` is mandatory: OpenFOAM.com
   v2506 `kOmegaSSTIDDES::setDelta()` aborts for `cubeRootVol` and any other
   `LESdelta` model (verified against the installed v2506 sources; the SAL
   scaffold's `delta IDDESDelta` confirms the syntax).
2. `generate_case.py` gains `--solver urans|iddes` (renders
   `simulationType LES; LESModel kOmegaSSTIDDES; delta IDDESDelta` plus the
   DES `deltaT 0.0025`, keeping the tip-displacement assertion),
   `--n-chordwise N` (ASM twin only) and `--ranks N`
   (`decomposeParDict numberOfSubdomains`). `case_config.py` validates the
   `iddes:` block, exposes `solver_delta_t()`/`check_solver()` and threads the
   solver through `kinematics()` and the `--select` CLI.
3. `runPhaseVI.sh` gains `--solver`, `--nchordwise` (rejected for ALM) and
   `--ranks`; run ids gain `-iddes`/`-nc<N>` suffixes, `run.json` records
   `solver`, `n_chordwise` and `ranks`, and inside Slurm a `--ranks` that
   differs from `SLURM_NTASKS` fails with exit 2. `--submit` refuses the new
   Stage 3 flags (Stage 3 has its own arrays).
4. Two prepared-only arrays, guarded by `TURBINE_LONG_QUEUE_AUTHORIZED=1` and
   resolved from `$SLURM_SUBMIT_DIR` (never `BASH_SOURCE`):
   `slurm/stage3.slurm` (4 nodes / 192 ranks, 96 h, 6 tasks: IDDES ALM/ASM on
   coarse+fine and ASM `nChordwise` 1/3 on fine, all at 7 m/s) and
   `slurm/stage3-d64.slurm` (8 nodes / 384 ranks, 96 h, ALM/ASM ultra URANS at
   7 m/s, `--restart` to allow chaining). At 48 ranks one D/64 run would need
   ~194 h; at 384 ranks it fits in a single 96 h task.
5. Tests cover the IDDES render (`LESModel kOmegaSSTIDDES`, `deltaT 0.0025`,
   scheme/wallDist overrides, tip constraint per mesh), the `--n-chordwise 1`
   override, the `--ranks 192` render, the CLI end-to-end render into a temp
   directory, and the invalid-`delta` rejection. `--check` on the committed
   default case is unchanged and still passes.

#### 8. Add Du–Selig rotational augmentation (3D stall delay) to the shared blade-load chain

**Files:**
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorLineElement.{H,C}`
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineSource.C`
- `turbinesFoam/src/fvOptions/axialFlowTurbineALSource/axialFlowTurbineALSource.C`
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/profileData/profileData.{H,C}`
- `turbinesFoam/tests/test_rotational_augmentation.py`, `turbinesFoam/tests/conftest.py`
- `turbinesFoam/tests/rotationalAugmentation/**` (new)
- `turbinesFoam/README.md`

**Problem:** The 3D stall-delay correction of Yang & Sotiropoulos
(arXiv:1702.02108v4, Du–Selig Eqs. 9–12) was absent: the shared actuator
element chain used only the 2D polar, so inboard sections under-predicted lift
in the diagnosed Phase VI runs.

**Fix:**
1. `actuatorLineElement` reads an additive, default-off `rotationalAugmentation`
   block (`active`/`model`/`a`/`b`/`d`; only `DuSelig` registered, unknown model
   fails loudly) and applies Eqs. 9–12 in place after the static lookup and
   before dynamic stall, so the element, the no-mesh surface and the mesh-backed
   surface inherit the correction with no per-model code.
2. `actuatorLineSource::createElements` injects the local radial station and the
   rotor radius additively (`radius = rootRadius + rootDistance*(rotorRadius −
   rootRadius)`); AFTAL forwards the block and both radii into every blade
   subdict. Absent inputs leave the old dictionaries and output byte-identical.
3. A degenerate placeholder profile (the Phase VI root `cylinder` has only
   ±180°) has no zero-lift reference in the `[−10, 10]°` window; the correction
   is skipped rather than fabricating one, avoiding an empty-list interpolation
   crash in `profileData`. The lifting S809 sections are corrected as usual.
4. Pure-Python expected-value tests pin Eqs. 9–12 and the C++ constants, and
   solver-driven tests cover the applied correction, the default-off byte gate,
   the radial geometry, pre-stall invariance, absent geometry, unknown model,
   ALM/ASM inheritance, parallel/restart and the degenerate profile.

#### 9. Guard the Leishman–Beddoes K1/K2 fit against a singular matrix

**Files:**
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/dynamicStallModels/LeishmanBeddoes/LeishmanBeddoes.C`
- `turbinesFoam/tests/test_leishman_beddoes_guard.py`, `turbinesFoam/tests/leishmanBeddoes/**` (new)
- `turbinesFoam/tests/conftest.py`

**Problem:** `calcK1K2` solved the normal-equation matrix with the unguarded
`simpleMatrix::solve()`; for an all-zero (singular) fit matrix OpenFOAM aborted
with `FOAM FATAL ERROR: Singular Matrix` — the Phase VI case hit this at
`t = 0.008 s`.

**Fix:** replaced the unguarded solve with an analytic 2×2 Cramer solve behind a
scaled determinant guard (`mag(det) > 1e-12*scale`): the well-conditioned branch
is numerically unchanged, the singular branch warns and falls back to
`K1 = K2 = 0`. Confined to `calcK1K2`; the fit inputs are not retuned.

#### 10. Render the Phase VI `rotationalAugmentation` switch and root-effects ablation

**Files:**
- `turbinesFoam/validation/phaseVI/config/case.yaml`
- `turbinesFoam/validation/phaseVI/tools/case_config.py`, `tools/generate_case.py`
- `turbinesFoam/validation/phaseVI/case/system/fvOptions.{ALM,ASM,ASM-MESH}`
- `turbinesFoam/tests/test_phasevi_case.py`
- `turbinesFoam/validation/phaseVI/README.md`

**Problem:** The Phase VI case had no way to enable the augmentation or to
ablate the Glauert root effect from the YAML single source of truth.

**Fix:** `actuator.rotational_augmentation` (`active: false`, `model: DuSelig`,
`a/b/d: 1`) renders an identical `rotationalAugmentation` block at the
**rotor-coeffs level** (mirroring `dynamicStall`, so AFTAL forwards it with the
radial geometry) in all three twins; `--rotational-augmentation {on,off}` and
`--root-effects {on,off}` expose render-time toggles, the committed default
stays augmentation-off/root-on, and the case/render tests pin the twins, the
switch, the ablation and the committed render.

#### 11. Add the committed 0.25-rev D/32 proxy verification harness

**Files:**
- `turbinesFoam/validation/phaseVI/scripts/proxyRotationalAugmentation.py`, `scripts/proxyRotationalAugmentation.sh` (new)
- `turbinesFoam/tests/test_phasevi_proxy.py` (new)
- `turbinesFoam/validation/phaseVI/README.md`

**Problem:** Verifying the augmentation fix on the full production mesh is
unaffordable; there was no committed, reproducible cheap proxy with a control
gate and fail-loud criteria.

**Fix:** a committed harness renders the three-variant matrix (`control`,
`augmentation-on`, `augmentation-on + root-off`) at 0.25 rev on the D/32 mesh at
7 and 13 m/s, copies each variant into a self-contained package, and chains the
runs **serially** on the authorized development queue (never a Slurm array).
`--check`/`--dry-run` submits nothing; `--submit` refuses any production queue.
The evaluation enforces the mandatory U13 control gate (integrated `cp` within
15 % of `−0.0411`, i.e. `[−0.0473, −0.0349]`), reports the integrated
`cp`/`ct`/torque as the primary signal and the spanwise `c_ref_t` sign as
secondary, documents the ≈2× `c_ref_t`-vs-measured-CT definitional caveat
without fixing it, and exits non-zero naming the offending variant/metric on a
miss. The production campaign stays prepared-only.

#### 12. Restore the Du–Selig prefactor form (arXiv Eqs. 11–12 transcription error)

**Files:**
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorLineElement.{H,C}`
- `turbinesFoam/tests/test_rotational_augmentation.py`
- `turbinesFoam/README.md`
- `openspec/changes/rotational-augmentation/{design.md,research-formulation-fidelity.md}`

**Problem:** The implemented `fL`/`fD` matched Eqs. 11–12 as *printed* by
Yang & Sotiropoulos (arXiv:1702.02108v4), but that printed form —
`(1.6(c/r)a − X)/(0.1267b + X) − 1` — is a transcription error. It treats
`1.6(c/r)` and `0.1267` as numerator/denominator terms instead of a prefactor,
which inverts the drag-correction sign over most of the blade and enlarges the
outboard `fL < 0` region roughly fourfold by span.

**Fix:** restored the original Du & Selig (1998) prefactor form for both `fL`
and `fD` (`(1.6(c/r)/0.1267)·(a − X)/(b + X) − 1`, `a`/`b` the fraction
constants, not an exponent), and expanded the in-code documentation
(formulation, symbols, primary source, independent cross-checks, the
transcription-error note, the constants `a=b=d=1`, the unclamped outboard
`fL<0`/`fD<0` behaviour and the `c/r`/`R/r`/`Λ` inputs). The reference test and
the design/README formulation text were updated to the primary-source form. The
switch semantics, exponent `(d/Λ)(R/r)`, `Λ`, and the no-clamp decision are
unchanged. Evidence and cross-checks (NREL `AirfoilPrep.py`, BYU `CCBlade.jl`,
Munduate 2002, IOP 2024, Li/Liu/Yang 2022 *Energies* 15:6533):
`openspec/changes/rotational-augmentation/research-formulation-fidelity.md`.

**Measured outcome.** Re-running the committed 0.25-rev D/32 proxy with the
corrected form (build/test job `11600617`; proxy jobs `11600623`, `11600630`,
`11600635`) moves the U13 augmentation-on integrated `cp` from `−0.051234`
(split form) to `−0.000080`, and the U7 `cp` from `+0.309268` to `+0.344433`
(root-off `+0.336636` → `+0.373306`). Analytically, `fL` now crosses zero at
`r/R ≈ 0.90` (was `≈ 0.69`) and `fD` stays positive out to `r/R ≈ 0.75` (was
negative beyond `≈ 0.36`). The U13 primary criterion (`cp`/`ct` > 0) still fails
— the corrected value is ≈0, within the short-window spread — so the harness
continues to fail loudly and the criterion is left unweakened.

#### 13. Add an ALM/ASM-mesh model selector to the proxy harness

**Files:**
- `turbinesFoam/validation/phaseVI/scripts/proxyRotationalAugmentation.py`, `scripts/proxyRotationalAugmentation.sh` (updated)
- `turbinesFoam/tests/test_phasevi_proxy.py`

**Problem:** The committed proxy harness hard-coded the ALM element
(`MODEL = "alm"`), so the mesh-backed surface variant (`asm-mesh`) could not be
exercised at run time — the W-3 finding: ASM-mesh structural inheritance was
guaranteed (both models consume `element.force()` in the shared chain) but never
confirmed by a real run.

**Fix:** `--model alm|asm-mesh` (and `PROXY_MODEL` in the sbatch wrapper) selects
the render identity. `asm-mesh` renders `actuatorSurfaceElement` with
`nChordwise` and the staged `surfaceGeometry` through the same
`generate_case.render_fv_options` call, prepares its base via
`runPhaseVI.sh -m asm-mesh` (which stages the sha256-checked blade STL) and
writes into distinct `proxy-asm-mesh-U*` directories, leaving the committed ALM
matrix and its behavior byte-identical. The submit command exports `PROXY_MODEL`
so the chunked wrapper runs the selected model.

#### 14. Prepare the rotational-augmentation power-curve campaign array

**Files:**
- `turbinesFoam/validation/phaseVI/scripts/slurm/campaign-rotational-augmentation.slurm` (new)
- `turbinesFoam/validation/phaseVI/scripts/runPhaseVI.sh`
- `turbinesFoam/validation/phaseVI/CAMPAIGN.md` (new)
- `turbinesFoam/validation/phaseVI/README.md`
- `turbinesFoam/tests/test_phasevi_case.py`

**Problem:** The converged phase gate for the rotational-augmentation change
(archive-report finding C-1, which the 0.25-rev proxy cannot resolve) had no
prepared, launchable matrix: the candidate arm (augmentation on + root effects
off) across ALM, ASM and ASM-MESH was described but not staged. `runPhaseVI.sh`
also had no way to request the render-time root-effect ablation
(`--root-effects`), so the candidate could not be run through the runner.

**Fix:** a prepared-only 21-task array (`sequana_cpu`, 48 ranks, ≤ 96 h) maps
each index to a `(model, speed, mesh)` tuple — the full staged curve at D/32
(7/10/13/15/25 m/s for all three models) plus a D/48 spot-check at 7 and 13 m/s
— and invokes `runPhaseVI.sh --rotational-augmentation on --root-effects off
--run` behind the `TURBINE_LONG_QUEUE_AUTHORIZED=1` gate (exit 5 otherwise,
never submitted). The runner gains `--root-effects on|off`, validated and
forwarded to `generate_case.py` in the same way as `--rotational-augmentation`,
and a runner contract test covers it. `CAMPAIGN.md` records the matrix, launch
command, the ±15 % power/torque/thrust acceptance bands, the baseline (the
ALM/ASM `aug off` 2026-09-21 results), the D/48-with-new-physics rationale and
the association submit-limit caveat (the 21 array tasks count against
`MaxSubmitJobs=24`). No job is submitted by this change.

#### 15. Redesign the rotational-augmentation campaign as a two-arm, 7-task array

**Files:**
- `turbinesFoam/validation/phaseVI/scripts/slurm/campaign-rotational-augmentation.slurm`
- `turbinesFoam/validation/phaseVI/scripts/runPhaseVI.sh`
- `turbinesFoam/validation/phaseVI/CAMPAIGN.md`
- `turbinesFoam/validation/phaseVI/README.md`
- `turbinesFoam/tests/test_phasevi_case.py`

**Problem:** The 21-task campaign could not be submitted: each array task counts
against the association `MaxSubmitJobs=24`, and only ~9 slots were free. It also
covered a single arm (augmentation on + root effects off), so no model could be
evaluated at both root-effect settings with data; and both arms of the same
`(model, speed, mesh)` would have rendered into the same `runs/<id>` directory,
so `--restart` would continue from the other arm's physics.

**Fix:** the array is regrouped into **7 tasks** (`--array=0-6`), one task per
`(model, arm)`, each running its speeds sequentially: two physics arms
(`--rotational-augmentation on --root-effects off` and `on/on`) over the D/32
full curve (3×5×2 = 30 runs) and the D/48 spot-check (3×2×2 = 12 runs), plus the
5 ASM-mesh coarse control (`aug off`, `root on`) runs that complete the
three-way at the committed physics (the ALM/ASM control baselines already
exist). `runPhaseVI.sh` gains `--run-label WORD`, validated and appended to the
run id and recorded in `run.json`, so the arms live in separate, independently
restartable directories; a runner contract test covers it. The task keeps
`--ntasks=48`, `sequana_cpu` and `≤ 96 h`, and CAMPAIGN.md now records the arm
matrix, the task→runs table, the continue-on-error failure policy, the resource
arithmetic (coarse 6,674,304 cells / fine 22,525,776 cells against the 30k
cells/core heuristic), the launch command, the ±15 % acceptance bands and the
association submit-limit caveat with the fresh `--test-only` result (7 tasks
fit the 9 free slots; the previous 21 did not). No job is submitted by this
change.

---

### Bug Fixes (FSI Physics)

#### 1. Remove ghost time directories from implicit coupling sub-iterations

**Files:**
- `precice-openfoam-adapter/Adapter.C`
- `precice-openfoam-adapter/Adapter.H`

**Problem:** During implicit coupling, function objects (forces, propellerInfo,
etc.) write `functionObjectProperties` to the checkpoint time directory during
sub-iterations.  When the coupling window completes and time advances, these
directories remain as ghosts containing only
`uniform/functionObjects/functionObjectProperties` but no field data (U, p, …).
This breaks post-processing tools like `reconstructPar`, which expect all
time directories to contain field files.

**Fix:** After a coupling window completes, check whether the previous
checkpoint time directory is a ghost (no top-level field files) and remove
it with `rmDir()`.  Real write directories are left untouched.

#### 2. Fix FSI motion: apply deformation BEFORE rotation

**Files:**
- `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.C`
- `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.H`

**Problem:** The previous implementation computed:
```
P_final = T(P_0) - (T(P_0) - P_0) + U_lap = P_0 + U_lap
```
This cancelled the rigid rotation, effectively ignoring it for the deformation component.

**Physical Model:** For rotor FSI, the correct motion is:
```
U_total(x) = R(t)·(x + u_fsi(x)) - x
```
where the rotation must be applied AFTER the structural deformation.

**Fix:**
1. **curPoints():** Now computes `T(P_0 + U_deform)` — first deform, then rotate.
2. **solve():** Removed rigid displacement pinning. Added zone boundary constraint
   to prevent deformation diffusion outside the rotation zone.
3. **Documentation:** Updated class docs with the correct FSI motion equation.

#### 3. Upgrade `boundaryDecay` smooth-step to quintic (C²)

**File:** `solidBodyDisplacementLaplacianZone/boundaryDecayDiffusivity.H`

**Problem:** The cubic Hermite smooth-step (`3x²-2x³`) is only C¹ continuous —
the second derivative is discontinuous at ξ=0 and ξ=1 (jumps of ±6).  This
produces abrupt diffusivity gradients at the decay boundary, visible as a
sharp ring in the deformation field.  Can cause numerical stiffness in the
Laplacian mesh motion solver.

**Fix:** Replace with the quintic smooth-step (`6x⁵-15x⁴+10x³`), which has
`f'=0` and `f''=0` at both endpoints (C² continuous).  The transition is
significantly smoother, reducing the risk of mesh quality degradation.

#### 4. Fix zone boundary detection using face topology

**File:** `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.C`

**Problem:** The zone boundary detection loop used `cellCells` indexing, which
does not account for boundary faces.  When a zone-boundary cell touches a
physical boundary (e.g. `propellerTip`), the `cellCells` array can be shorter
than the cell's face count, causing out-of-bounds access.

**Fix:** Replace `cellCells` lookup with explicit face owner/neighbour traversal.
Skip boundary faces (`!isInternalFace`), and use owner/neighbour to find the
correct adjacent cell.  Also removed a spurious `cellDisplacement_ = zero`
reset in `curPoints()` that was clearing the solved displacement field.

#### 5. Sync processor-boundary point positions in `curPoints()`

**File:** `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.C`

**Problem:** After computing zone-rotated + elastically-deformed point
positions, processor-shared points can have tiny inconsistencies between
neighbouring ranks (~0.01–0.03% face-area mismatch), causing
`FOAM FATAL ERROR: face area does not match neighbour by ...%` on
processor patches during `calcGeometry()`.

**Fix:** When running in parallel, average the computed `curPoints` across
processor boundaries with `syncTools::syncPointList()` (sum plus count
normalisation) before returning them.

---

### Code Quality & Maintainability

#### 2. Refactor solidBodyDisplacementLaplacianZone

**Files:**
- `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.C`
- `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.H`

**Changes:**
- Extract duplicated constructor logic (~150 lines each) into `initZoneAndPointIDs()`
- Replace deprecated `lookup()` with `get<word>()` (3 occurrences)
- Fix debug block crash: `diffusivityPtr_()` when `nullptr` → read config string instead
- Add `holeCellThreshold_` named constant instead of magic number `0.5`
- Rebuild `pointIDs_` after topology change in `updateMesh()`
- Add explicit `pointMesh.H` include (was relying on transitive include)
- Rename `SBMFPtr_` → `solidBodyMotionPtr_` (follows naming convention)
- Add null check for `solidBodyMotionPtr_` after construction
- Fix `IOobject::MUST_READ` → `NO_READ` (contradicted `typeHeaderOk()` check)
- Use `dimLength` instead of `pointDisplacement_.dimensions()` (avoids UB in member-init)
- Add destructor cleanup for `diffusivityPtr_`

---

#### 3. Fix dynamicOversetZoneDisplacementFvMesh robustness

**Files:**
- `dynamicOversetZoneDisplacementFvMesh/dynamicOversetZoneDisplacementFvMesh.C`
- `dynamicOversetZoneDisplacementFvMesh/dynamicOversetZoneDisplacementFvMesh.H`

**Changes:**
- Fix stale header guard: `dynamicOversetMotionSolverFvMesh_H` → `dynamicOversetZoneDisplacementFvMesh_H`
- Add `IOstreams.H` include for `IOstreamOption` type
- Check `init()` return value and throw `FatalError` on failure
- Document `const_cast` safety for stencil `movePoints()` call
- Clarify critical ordering in `update()` (motion before overset update)
- Simplify `writeObject()` boolean logic (explicit `ok1 && ok2`)
- Document why destructor is empty (RAII handles cleanup)

---

#### 4. Fix fsiOmega field registration and logging

**File:** `fsiOmega/preciceOmega.C`

**Changes:**
- Register created field with Time registry via `checkIn()` (preCICE adapter can now find it)
- Guard field discovery/creation `Info<<` messages with `debug` flag
- Keep omega/rpm logging in `value()`/`integrate()` unconditional
  (deliberate, for FSI debugging)
- Validate `fieldName_` not empty in `read()`
- Fix copy constructor: share field pointer (shallow copy) instead of creating disconnected instance

---

#### 5. Improve fsiDiagLog formatting and scalar data handling

**File:** `precice-openfoam-adapter/Interface.C`

**Changes:**
- Log scalar data (e.g. omega) as single value instead of meaningless norm/sum statistics
- Remove redundant `[FSI-DIAG]` prefix (already tagged by `adapterInfo`)
- Add braces to single-line control flow blocks (style consistency)
- Use `const` qualifiers for local variables

---

#### 6. Modernize precice-openfoam-adapter memory management

**Files:**
- `precice-openfoam-adapter/Adapter.C`, `Adapter.H`
- `precice-openfoam-adapter/Interface.C`, `Interface.H`
- `precice-openfoam-adapter/CouplingDataUser.C`, `CouplingDataUser.H`
- `precice-openfoam-adapter/FSI/Displacement.C`, `Displacement.H`
- `precice-openfoam-adapter/FSI/FSI.C`, `FSI.H`
- `precice-openfoam-adapter/FSI/ModuleFSI.C`
- `precice-openfoam-adapter/FSI/ForceBase.C`

**Changes:**
- Replace raw `new`/`delete` with `std::unique_ptr` for:
  - `meshPoints_`, `meshOldPoints_` in Adapter
  - `interpolationObjects_` in Displacement
  - `couplingDataReaders_`, `couplingDataWriters_` in Interface
- Simplify Interface destructor to `= default` (RAII handles cleanup)
- Pass strings by `const reference` to avoid copies in Interface and CouplingDataUser
- Use `vector::insert` instead of manual push_back loops for MPI gather buffers
- Remove stale TODO referencing deleted Stress class in ForceBase.C

---

#### 7. Remove unused FSI modules (Stress, DisplacementDelta)

**Deleted files:**
- `precice-openfoam-adapter/FSI/Stress.C`, `Stress.H`
- `precice-openfoam-adapter/FSI/DisplacementDelta.C`, `DisplacementDelta.H`

**Changes:**
- Remove `new Stress` / `new DisplacementDelta` from FSI.C writer/reader registration
- Remove includes from FSI.H
- Remove `#include` directives from ModuleFSI.C
- Update `docs/config.md` and `docs/README.md` to remove references to deleted data types

---

#### 8. Add AGENTS.md for coding agents

**File:** `AGENTS.md` (new)

**Content:**
- Build/clean commands for all plugins
- Testing approach (manual, no automated suite)
- OpenFOAM code style guidelines
- Naming conventions, types, error handling patterns
- MPI/parallel considerations
- Overset mesh specifics
- Known issues

---

### Bug Fixes (OpenFOAM v2506 compatibility)

#### 2. Replace deprecated `Pstream::scatterList`/`gatherList` with `OPstream`/`IPstream`

**File:** `precice-openfoam-adapter/Interface.C`

**Problem:** In OpenFOAM v2506, `Pstream::scatterList` and
`Pstream::gatherList` are deprecated and silently broken:

- `scatterList` returns empty buffers on non-master ranks, leaving
  `dataBuffer_` with stale values from the previous coupling iteration.
  These stale Force values get interpreted as Displacement, causing a
  ~34 million× amplification that results in **SIGFPE** (floating-point
  exception) when the mesh deforms.
- `gatherList` deadlocks after the second coupling read, because the
  deprecated implementation no longer matches the expected MPI
  communication pattern.

**Fix:** Replace all 3 `scatterList` and 4 `gatherList` calls with
explicit point-to-point communication using `OPstream`/`IPstream` with
`Pstream::commsTypes::scheduled`:

- **gather:** ranks → master via `OPstream`, master ← ranks via `IPstream`
- **scatter:** master → ranks via `OPstream`, ranks ← master via `IPstream`

**Affected functions:**
- `gatherRegisterScatterIDs()` — counts gather+scatter, vertex gather, vertex ID scatter
- `configureMesh()` — triangle ID gather
- `readCouplingData()` — data buffer scatter
- `writeCouplingData()` — data buffer gather

---

#### 3. Prevent MPI deadlock in `fvm::laplacian` with distributed cyclicAMI patches

**File:** `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.C`

**Problem:** After mesh motion, cyclicAMI boundary values become stale.
When the Laplacian motion solver builds its matrix via `fvm::laplacian()`
with a `"limited corrected"` snGrad scheme, the non-orthogonal correction
internally calls `fvc::grad()`, which triggers AMI interpolation. If the
cyclicAMI boundary data is stale at that point, the AMI weight calculation
triggers inconsistent MPI communication patterns across ranks, causing an
**MPI deadlock** (all 20 ranks freeze inside `fvm::laplacian`).

This bug only manifests starting at the second preCICE time window, after
the first mesh motion has occurred.

**Fix:** Call `cellDisplacement_.correctBoundaryConditions()` immediately
before `fvm::laplacian()` in `solve()`. This ensures all boundary
conditions (including cyclicAMI) are evaluated synchronously across all
ranks before the matrix assembly begins.

---

#### 4. Prevent SIGSEGV on overset meshes during motion solver init

**Files:**
- `dynamicOversetZoneDisplacementFvMesh/dynamicOversetZoneDisplacementFvMesh.C`
- `dynamicOversetZoneDisplacementFvMesh/dynamicOversetZoneDisplacementFvMesh.H`
- `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.C`

**Problem:** When `solidBodyDisplacementLaplacianZone` is used with the
overset mesh wrapper `dynamicOversetZoneDisplacementFvMesh`, the motion
solver's `inverseDistanceDiffusivity` constructor eagerly computes
`wallDist`. The wall-distance boundary evaluation triggers
`oversetFvPatchField::initEvaluate()`, which constructs the
`cellCellStencil` (via `cellCellStencilObject::New()`). This happens
during the `dynamicMotionSolverFvMesh` base-class constructor — before
`oversetFvMeshBase` is constructed and before the derived-class vtable
is in place — causing a **SIGSEGV** inside `inverseDistance::update()`
(`ListPolicy::deallocate<Map<long>>`). The crash is consistent and
always occurs on the same MPI rank for a given mesh decomposition.

**Fix (two parts):**
1. **Deferred init in `dynamicOversetZoneDisplacementFvMesh`:** Pass
   `doInit=false` to `dynamicMotionSolverFvMesh` and call `init()`
   after `oversetFvMeshBase` is constructed, ensuring the full vtable
   (`lduAddr`, `interfaces`, overset `solve`/`interpolate` overrides)
   is available when the motion solver triggers overset operations.
2. **Lazy diffusivity in `solidBodyDisplacementLaplacianZone`:** Defer
   `motionDiffusivity` creation from the member-initializer list to the
   first call to `diffusivity()` (lazy init already supported by the
   accessor). This avoids triggering `wallDist` → overset stencil
   construction during the motion solver constructor.

---

#### 5. Prevent heap corruption on overset meshes during motion solve

**Files:**
- `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.C`
- `dynamicOversetZoneDisplacementFvMesh/dynamicOversetZoneDisplacementFvMesh.C`

**Problem:** After the SIGSEGV init fix (Bug 3), the overset simulation
started successfully but crashed on the 3rd time step with **"corrupted
double-linked list"** (glibc abort) inside `inverseDistance::update()`
during `fvMesh::movePoints()`.

Root cause: the motion solver's `solve()` method called
`cellDisplacement_.correctBoundaryConditions()`, which triggers
`oversetFvPatchField::initEvaluate()`. When `active_` is false (normal
operation), the overset patch performs field interpolation via the
stencil's `mapDistribute::distribute()`. This introduces MPI
communication through UCX that corrupts glibc heap metadata. The
corruption is detected later when `inverseDistance::update()` allocates
or frees memory.

The standard `displacementLaplacianFvMotionSolver` uses
`cellDisplacement_.boundaryFieldRef().updateCoeffs()` instead, which
does not trigger overset field interpolation.

**Fix:**
1. **Runtime overset detection in `solve()`:** Check at runtime whether
   the `cellDisplacement` field has `overset` patches. If so, use
   `updateCoeffs()` (matching the standard solver). Otherwise, use
   `correctBoundaryConditions()` (preserving the cyclicAMI deadlock
   fix from Bug 2).
2. **Remove redundant destructor call:** Removed the
   `oversetFvMeshBase::clearOut()` call from
   `dynamicOversetZoneDisplacementFvMesh`'s destructor (upstream
   `dynamicOversetFvMesh` uses an empty destructor; `lduPtr_` is
   automatically cleaned up by autoPtr).

---

#### 6. Prevent Laplacian singularity on overset hole cells at time-window transitions

**File:** `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.C`

**Problem:** Starting from time-window 2, the `smoothSolver` for the
`cellDisplacement_` Laplacian produced overflow values (~1.7e+16) in a

single iteration, despite starting from a zeroed internal field.

Root cause (two interacting issues):

1. **Stale initial guess from preCICE checkpoint.** The preCICE checkpoint
   is written immediately after `curPoints()` returns. At that point,
   `cellDisplacement_.primitiveField()` holds the Laplacian solution from
   the previous window (~8.6e-10 m). When the checkpoint is restored at
   the start of the next window, the field is restored to this non-zero
   state. The subsequent call to `cellDisplacement_.boundaryFieldRef().updateCoeffs()`
   used this non-zero internal field as donor values for the overset BC,
   producing a non-trivial initial guess for the Laplacian.

2. **Near-zero diagonal on hole cells.** Interior overset hole cells are
   not constrained by any patch BC. On a moved mesh, some hole cells are
   entirely surrounded by other hole cells, giving them a near-zero
   Laplacian diagonal. With a non-zero initial guess `x`, the Gauss-Seidel
   smoother computes the correction as `x / diag ≈ x / 0 = ∞`, producing
   overflow that propagates through the mesh motion to all mesh points.

**Fix (two parts):**

1. **Zero before `updateCoeffs`:** Reset `cellDisplacement_.primitiveFieldRef()`
   to zero *before* calling `updateCoeffs()`, so the overset patch always
   sees a zero donor field, matching the behavior of window 1.

2. **Pin hole cells in matrix:** After assembling `TEqn`, add `VGREAT` to
   the diagonal of all hole cells (`cellMask < 0.5`). This pins their
   solution to zero without affecting the physical cells. The `smoothSolver`
   then has a well-conditioned system regardless of mesh position.

3. **Zero `cellDisplacement_` after `curPoints()` consumes it:** Reset the
   field to zero at the end of `curPoints()` so the preCICE checkpoint
   always stores a clean zero field. This is a belt-and-suspenders measure
   on top of the zeroing in `solve()`.

---

#### 7. Zero `cellDisplacement_` after mesh motion in `curPoints()`

**File:** `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.C`

**Problem:** `cellDisplacement_` is a scratch field whose only purpose is
to carry BC data from the preCICE adapter into the Laplacian solver and
then propagate it to `pointDisplacement_` via `interpolate()`. After
`curPoints()` returns, the field has no physical meaning. However, it was
left with the Laplacian solution from the current window in its internal
field (`primitiveField()`).

The preCICE adapter writes its checkpoint immediately after
`fvMesh::movePoints()` returns (which calls `curPoints()`). If
`cellDisplacement_` is non-zero at that moment, the checkpoint stores the
Laplacian solution. On checkpoint restore, this non-zero field is reloaded
into OpenFOAM, creating a spurious initial condition for the next
time-window's Laplacian solve.

**Fix:** Add `cellDisplacement_.primitiveFieldRef() = vector::zero` and
`cellDisplacement_.correctBoundaryConditions()` at the end of the
`else` branch in `curPoints()`, after the mesh points have been computed.
This ensures every checkpoint stores `cellDisplacement_ = 0`.

---

#### 8. Refactor preCICE adapter MPI logic into template helpers

**Files:**
- `precice-openfoam-adapter/Utilities.H`
- `precice-openfoam-adapter/Interface.C`

**Problem:** The manual point-to-point MPI communication logic introduced for v2506 compatibility was repetitive across multiple methods in `Interface.C`, making the code harder to maintain and read.

**Fix:** Abstracted the gather, scatter, and broadcast logic into template helper functions in `preciceAdapter` namespace within `Utilities.H`. This reduces code duplication and ensures a consistent implementation of the v2506-compatible MPI patterns.

---

#### 9. Standardize overset wrapper naming

**Files:**
- `dynamicOversetZoneDisplacementFvMesh/` (renamed from `dynamicOversetMotionSolverFvMesh/`)
- `README.md`

**Problem:** The overset wrapper directory and file names did not match the class name `dynamicOversetZoneDisplacementFvMesh`, leading to confusion.

**Fix:** Renamed the directory and source files to match the class name. Updated `Make/files` and `README.md` to reflect these changes.

---

#### 10. Modernize mathematical constants in `fsiOmega`

**File:** `fsiOmega/preciceOmega.C`

**Problem:** Usage of `M_PI` is not fully OpenFOAM-compliant and might rely on non-standard system headers.

**Fix:** Replaced `M_PI` with `Foam::constant::mathematical::pi` and included `mathematicalConstants.H`.

---

#### 11. Fix zonal motion propagation to neighbouring cells

**Files:**
- `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.H`
- `solidBodyDisplacementLaplacianZone/solidBodyDisplacementLaplacianZoneFvMotionSolver.C`

**Problem:** In the zonal overset workflow, the rigid-body transform for the selected
`cellZone`/`cellSet` was applied directly to zone points, but the Laplacian system did
not explicitly constrain the corresponding zone cells to the same rigid displacement.
This could leave an inconsistent transition at the zone boundary and produce abrupt
deformation of neighbouring cells.

**Fix:**
1. Store selected zone `cellIDs_` and reference cell centres `cellCentres0_`.
2. In `solve()`, compute the rigid displacement of selected cell centres and pin those
   rows in `TEqn` using `VGREAT` diagonal/source contributions.
3. In `curPoints()`, subtract the rigid component on zone points when composing
   `newPoints + pointDisplacement_` to avoid double counting rigid motion.
4. Refresh `cellCentres0_` after topology changes in `updateMesh()`.

---

#### 12. Fix preCICE adapter build compatibility with OpenFOAM v2506

**Files:**
- `precice-openfoam-adapter/Interface.C`
- `precice-openfoam-adapter/Utilities.C`

**Problem:** The adapter failed to compile on OpenFOAM v2506 due to two API
compatibility issues introduced by MPI/data-container changes:

1. `Foam::List` construction from STL iterators used unsupported/private
   constructors.
2. `Pstream::broadcast` was called with `std::vector<double>`, which has no
   OpenFOAM stream operators.

Additionally, `wmkdepend` reported a parse warning in `Utilities.C` because
the file ended without a trailing newline.

**Fix:**
1. Replaced iterator-based `Foam::List` construction with explicit
   `setSize()` + element copy loops for rank-local gather/scatter buffers.
2. Reworked global-data broadcast paths to use temporary `Foam::List<double>`
   containers for MPI serialization and copied data back to `std::vector`.
3. Added trailing newline in `Utilities.C` to silence `wmkdepend` parse
   warnings.

---

#### 13. Add nacelle/hub actuator surface model, geometry pipeline and validation package

**Files:**
- `turbinesFoam/src/fvOptions/nacelleSurface/nacelleSurfaceSampler.{H,C,I.H}` (new)
- `turbinesFoam/src/fvOptions/nacelleSurface/nacelleSurfaceSource.{H,C,I.H}` (new)
- `turbinesFoam/src/fvOptions/axialFlowTurbineALSource/axialFlowTurbineALSource.{H,C}` (updated)
- `turbinesFoam/src/fvOptions/turbineALSource/turbineALSource.{H,C}` (updated)
- `turbinesFoam/src/Make/files`, `turbinesFoam/src/Make/options` (updated)
- `turbinesFoam/geometry/` (new: `src/nacelle.geo`, `src/makeGeometry.py`,
  `stl/nacelle.stl`, `metadata/nacelle.json`, `README.md`, `PROVENANCE.md`)
- `turbinesFoam/validation/nacelle-asn/` (new: `config/case.yaml`,
  `tools/generate_case.py`, `case/`, `data/reference/`,
  `scripts/compareNacelle.py`, `scripts/runNacelle.sh`,
  `scripts/slurm/{stage0,production}.slurm`, `README.md`)
- `turbinesFoam/tests/{test_nacelle.py,test_nacelle_data.py,test_nacelle_case.py,test_nacelle_compare.py}` (new)
- `turbinesFoam/README.md`, `README.md` (updated)

**Problem:** `axialFlowTurbineALSource` declared a `nacelle {}` subdict and a
`nacelle_` `autoPtr` but `createNacelle()` was an empty stub, so any case with a
`nacelle {}` block dereferenced null in every `addSup` overload. There was no
nacelle force model, no deterministic geometry pipeline, and the rotor azimuth
was an incremental accumulator that silently reset on `startFrom latestTime`
restarts — an idempotency gap that blocks FSI.

**Fix:**
1. New `nacelleSurfaceSource` (a `cellSetOption` `fv::option`) owning the
   reusable `nacelleSurfaceSampler`: `triSurface` read, per-triangle centroid
   positions/normals/areas, the direct-forcing normal traction (Eq. 19), the
   Schultz–Grunow friction model with a constant `cf` override (Eqs. 21–23),
   the smoothed 4-point cosine kernel (Eqs. 7/8/18) for both interpolation and
   force distribution, MPI replicated-node/local-cell handling and CSV output.
   The path is additive: with no `nacelle {}` the ALM default is byte-identical.
   The source is usable standalone (the rotor-less validation case) or composed
   through the implemented `createNacelle()`, which closes the null-dereference.
2. Deterministic geometry pipeline: gmsh `.geo` + `makeGeometry.py` produce the
   committed binary nacelle STL (2616 triangles, paper target ~2652) plus
   metadata and provenance, with a non-destructive `--check` that verifies
   byte-identical regeneration in both the plain and OpenFOAM environments.
3. Time-derived, restart-safe kinematics: `angleDeg_` is an integral of the
   omega law (closed form for the `tsrAmplitude` oscillation) persisted as the
   `angleDeg.<name>` registry field, with an optional `omega.<name>` override
   for the future preCICE seam; the constant-TSR `angle_deg` CSV column is
   byte-identical to the accumulator.
4. Validation package `turbinesFoam/validation/nacelle-asn/`: the paper's
   periodic-nacelle benchmark (Re = 1000, 30R x 20R x 20R, cyclic/free-slip,
   WALE headline with a URANS k-omega SST fallback), coarse/medium grids
   rendered from a YAML single source of truth, metric-station profile probes,
   digitized wall-resolved-LES reference profiles with provenance, a compare
   tool (`⟨u⟩(z)`, resolved `k(z)`, `CD = |F_drag|/(0.5 ρ U∞² πR²)`; per-station
   and per-grid acceptance with the permeable-disk `CD = 0.48` kept as a datum)
   and staged Slurm jobs (stage0 dev-partition execution; production prepared
   only, never launched before authorization).

Reference: Yang, X. and Sotiropoulos, F., *A new class of actuator surface
models for wind turbines*, arXiv:1702.02108v4 (2018), Sec. 2.2 and 4.1.

---

### New Features (S2 — blade actuator surface)

#### 14. Add blade actuator surface over an imported blade mesh

**Files:**
- `turbinesFoam/src/fvOptions/nacelleSurface/surfaceSamplerBase.{H,C,I.H}` (new)
- `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSampler.{H,C,I.H}` (new)
- `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSource.{H,C,I.H}` (new)
- `turbinesFoam/src/fvOptions/nacelleSurface/nacelleSurfaceSampler.{H,C,I.H}`,
  `nacelleSurface/nacelleSurfaceSource.{H,C}` (updated)
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineSource.{H,C}`,
  `actuatorLineElement/actuatorLineElement.{H,C}` (updated)
- `turbinesFoam/src/fvOptions/axialFlowTurbineALSource/axialFlowTurbineALSource.C` (updated)
- `turbinesFoam/src/Make/files` (updated)
- `turbinesFoam/tests/test_blade_surface.py`, `tests/bladeSurface/**`,
  `tests/bladeSurfaceAFTAL/**`, `tests/conftest.py` (new/updated)
- `turbinesFoam/README.md` (updated)

**Problem:** The ALM and no-mesh ASM sample the inflow at one collocation point
per radial station, so the blade load cannot be mapped onto an imported wetted
surface, and there was no way to suppress the element's strip projection when a
surface owns the load. The S1 nacelle sampler's generic assets were duplicated
in the blade path, and its distribution loop scanned all local cells per node.

**Fix:**
1. Extracted the frame- and force-model-agnostic `surfaceSamplerBase` (triSurface
   load + case-relative resolution, body frame, `cellSize`, Eq. 7/8 kernels,
   candidate-aware `distributeForce`) and re-based `nacelleSurfaceSampler` /
   `nacelleSurfaceSource` on it; nacelle CSVs and `forceIntegral` remain
   byte-identical to S1.
2. New `bladeSurfaceSampler` / `bladeSurfaceSource`: canonical
   triangle-centroid nodes, LE-based station/chord association, a 1-D Voronoi
   element partition with fatal invariants, a per-rank uniform bin-grid bounded
   candidate query, the paper cosine kernel (default) and a Gaussian width
   ablation (`meshFactor` fallback chain), Eq. 18 distribution with the S1 sign,
   a surface `moment(point)` and per-station/per-node CSVs.
3. `actuatorLineSource` reads `surfaceGeometry`, injects `projectElementForce
   false` (guarding only the element's `applyForceField`), owns the distributor,
   forwards `rotate`/`translate`/`pitch`, and returns the surface moment; AFTAL
   injects the construction frame (`surfaceOrigin`/`span`/`chord` directions).
4. Integration tests cover partition of unity / no double count, rotation
   lockstep, the surface moment in the turbine torque, the MPI total, Gaussian
   conservation and the STL failure paths.

---

#### 15. Add the S809 / `phaseVI_blade` geometry component

**Files:**
- `turbinesFoam/validation/phaseVI/data/s809/s809_somers_nlr.csv` (new)
- `turbinesFoam/validation/phaseVI/data/s809/PROVENANCE.md` (new)
- `turbinesFoam/geometry/src/blade_phasevi.py` (new)
- `turbinesFoam/geometry/src/makeGeometry.py` (updated: builder registry)
- `turbinesFoam/geometry/stl/phaseVI_blade.stl`, `geometry/metadata/phaseVI_blade.json` (new)
- `turbinesFoam/geometry/README.md`, `geometry/PROVENANCE.md` (updated)
- `turbinesFoam/tests/test_blade_data.py` (new),
  `tests/test_nacelle_data.py`, `tests/test_phasevi_data.py` (updated)

**Problem:** The geometry pipeline had only the gmsh nacelle component and the
`blade0/1/2` reservation deferred to an un-sourced MEXICO assumption, so there
was no committed S809 profile and no deterministic Phase VI blade surface for
the mesh-backed ASM.

**Fix:**
1. Committed the S809 coordinates (Somers, NREL/SR-440-6918, Table 2) with a
   `PROVENANCE.md` and two independent cross-checks (TP-500-29955 Table A-2 and
   Ramsay Table A1); re-extraction reproduces the committed CSV byte-identically.
2. Added the pure-Python structured loft `blade_phasevi.py`: 26 stations, the
   circle→S809 section rule, 25×60 = 3000 outward-wound wetted triangles (no
   caps), a canonical binary STL and per-node `radial_station`/`chord_fraction`
   metadata — no gmsh, no subprocess.
3. Generalized `makeGeometry.py` into a builder registry (`nacelle` → gmsh,
   `phaseVI_blade` → Python) with route-aware `generate`/`--check`; the retired
   `blade0/1/2` names now return an explicit "retired in S2" error.
4. Committed the blade STL/metadata (byte-identical regeneration), updated the
   geometry README/PROVENANCE and added pure-Python data tests.

---

#### 16. Add the Phase VI ASM-mesh third variant

**Files:**
- `turbinesFoam/validation/phaseVI/config/case.yaml` (updated)
- `turbinesFoam/validation/phaseVI/tools/generate_case.py` (updated)
- `turbinesFoam/validation/phaseVI/tools/case_config.py` (updated)
- `turbinesFoam/validation/phaseVI/tools/stage_blade_stl.py` (new)
- `turbinesFoam/validation/phaseVI/case/system/fvOptions.ASM-MESH` (new)
- `turbinesFoam/validation/phaseVI/scripts/runPhaseVI.sh` (updated)
- `turbinesFoam/validation/phaseVI/scripts/comparePhaseVI.py` (updated)
- `turbinesFoam/validation/phaseVI/scripts/slurm/asm-mesh.slurm` (new)
- `turbinesFoam/tests/test_phasevi_case.py`, `tests/test_phasevi_compare.py` (updated),
  `tests/test_blade_stage.py` (new)
- `turbinesFoam/validation/phaseVI/README.md`, `README.md` (updated)

**Problem:** The Phase VI package rendered only the ALM/ASM twins, the runner
accepted only `alm|asm`, and the comparison merged two models. There was no way
to prepare a mesh-backed ASM run, to stage the imported STL into a
self-contained run directory, or to compare three models; the new array also
risked being submitted.

**Fix:**
1. `generate_case.py` renders `fvOptions.ASM-MESH` (surface element keys plus
   `surfaceGeometry`, and `kernel gaussian;` only for the ablation);
   `case.yaml` gains the prepared `asm-mesh` stage and `--check` covers the
   third twin.
2. `case_config.py` accepts `asm-mesh`; `runPhaseVI.sh -m asm-mesh` prepares
   `asm-mesh-U<speed>-<mesh>`, stages the committed STL through the sha256-gated
   `stage_blade_stl.py` (exit 3 on mismatch/missing source) and refuses
   `--submit` (exit 2) pointing at the prepared-only array.
3. `comparePhaseVI.py --asm-mesh-dir` produces three-way turbine/spanwise
   tables, converts the `bladeSurface` station output with the existing r/R
   definition (no coefficient redefined), fails loudly on a missing third input,
   and extends `LIMITATIONS` with the sub-grid caveat and the kernel/width
   ablation.
4. `scripts/slurm/asm-mesh.slurm` is a prepared-only 2-task array (D/32
   measurement gate then D/48 headline, 48 ranks, ≤ 24 h, restartable), guarded
   by `TURBINE_LONG_QUEUE_AUTHORIZED=1`; no job is submitted by this change.
5. Tests pin the three-twin diff, model selection, the stage matrix, the
   committed twin, the staging helper and the three-way merge including the
   real `bladeSurface` CSV schema.

Reference: Yang, X. and Sotiropoulos, F., *A new class of actuator surface
models for wind turbines*, arXiv:1702.02108v4 (2018), Sec. 2.1–2.2.

---

#### 17. Instrument the blade surface distribution and prepare the D/32 measurement gate

**Files:**
- `turbinesFoam/src/fvOptions/bladeSurface/bladeSurfaceSource.{H,C}` (updated)
- `turbinesFoam/tests/test_blade_surface.py` (updated)
- `turbinesFoam/README.md` (updated)
- `turbinesFoam/validation/phaseVI/scripts/slurm/asm-mesh.slurm` (updated)
- `turbinesFoam/validation/phaseVI/README.md` (updated)

**Problem:** The bounded candidate query shipped in W1, but nothing reported
its cost: there was no per-`addSup` node/candidate/second measurement, so the
prepared D/32 ASM-mesh run could not be used as a performance gate before the
D/48 campaign, and the spec's "Measurement output present" scenario had no
executable oracle.

**Fix:**
1. `bladeSurfaceSource` gains per-`addSup` instrumentation (D6): it counts the
   surface nodes, the candidate entries visited (per-rank sum and maximum,
   reduced across ranks) and the wall seconds, emits one `Info` line on the
   master rank and appends one row to
   `postProcessing/bladeSurface/<owner>.surface_distribution.csv`
   (`time,nodes,candidates,mean_candidates,max_candidates,seconds`) when
   `logDistribution` (default `true`). The counters are observational: the
   distribution result is unchanged and the candidate count is far below the
   naive `nodes * N_local cells` scan.
2. `tests/test_blade_surface.py::test_instrumentation_line` pins the line
   format and CSV schema, asserts the candidate count is far below the full
   local-cell scan, and re-checks that the instrumented run still satisfies the
   partition-of-unity total. The existing W1 partition-of-unity and MPI tests
   now run instrumented unchanged.
3. The prepared-only `asm-mesh.slurm` header and the Phase VI README document
   the D/32 performance measurement gate and its decision procedure
   (proceed / harden the query / restrict the campaign), with the measurement
   executed only under explicit authorization. The array is never submitted by
   this change; the sub-grid caveat and the kernel/width confound framing are
   unchanged.
4. The conditional candidate-query hardening (W4.4) is not triggered: there is
   no measurement evidence yet, so it stays open and conditional.

Reference: Yang, X. and Sotiropoulos, F., *A new class of actuator surface
models for wind turbines*, arXiv:1702.02108v4 (2018), Sec. 2.1–2.2.

### New Features (Phase VI tip correction)

#### 1. Add the Dağ & Sørensen 2020 induced-velocity tip correction to the ALM

**Files:**
- `turbinesFoam/src/fvOptions/axialFlowTurbineALSource/axialFlowTurbineALSource.{H,C}` (updated)
- `turbinesFoam/src/fvOptions/actuatorLineSource/actuatorLineElement/actuatorLineElement.{H,C}` (updated)
- `turbinesFoam/tests/test_tip_correction.py` (new)
- `turbinesFoam/tests/tipCorrection/` (new)
- `turbinesFoam/validation/phaseVI/config/case.yaml` (updated)
- `turbinesFoam/validation/phaseVI/tools/generate_case.py` (updated)
- `turbinesFoam/validation/phaseVI/scripts/runPhaseVI.sh` (updated)
- `turbinesFoam/validation/phaseVI/scripts/slurm/tip-correction-arm.slurm` (new)

**Problem:** The Phase VI campaign showed the axial-flow ALM over-predicts the
blade tip loading, and that the BEM Glauert tip loss is too strong a remedy:
with it on the 7 m/s torque is 7.6 % low (tip `cn`/`ct` 16-17 % low at
r/R = 0.95), with it off the power is +19.5 %. The cause is the Gaussian
projection kernel, which is numerically a Lamb-Oseen viscous core, so the wake
induction at the blade is under-estimated near the tip. Dağ & Sørensen 2020
reproduce the same case and symptom and give an implementable correction.

**Solution:**
1. A new rotor-level `tipCorrection` block (default **off**) on
   `axialFlowTurbineALSource`, read like `endEffects`; unknown models fail
   loudly. `calcTipCorrection()` mirrors `calcEndEffects()`'s per-element loop
   and runs at the same three `addSup` sites.
2. The correction builds a prescribed straight-segment helical wake per the
   paper (two full revolutions, 2° azimuthal steps; wake pitch = the local flow
   angle; strengths `Γ_w(p) = Γ(p−1) − Γ(p)` from `Γ = ½ c C_L u_rel`),
   accumulates the vector form of Eq. (23) at every actuator point, and stores
   the result per element.
3. `actuatorLineElement` gains a global-frame `inducedVelocityCorrection_`
   (default zero) added to `inflowVelocity_` before the relative velocity and
   the angle of attack are formed, reproducing the paper's Eq. (26).
4. The flow angle uses the `calcEndEffects` blade-motion convention
   (`u_θ = −(bladeDir · rel)`), which is independent of the rotor-axis sign; the
   helical sweep sign is derived from the spin about the flow axis. Both are
   pinned by tests, including a mirrored-axis fixture.
5. Additive and byte-identical when off: the element correction defaults to
   zero, and the committed default renders `active off` in all three Phase VI
   `fvOptions` twins. The Phase VI case gains a render-time on-switch and a
   prepared, cores-only arm-A submission script.

Reference: Dağ, K.O. and Sørensen, J.N., *A new tip correction for actuator
line computations*, Wind Energy 23(2):148-160, 2020.
