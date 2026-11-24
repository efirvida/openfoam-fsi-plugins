# 3. IEA-15-240-RWT and IEA-22-280-RWT: purely numerical validation of the turbinesFoam ALM and ASM

Section of the turbinesFoam validation report (model v1.4 line). Draft for the thesis advisor; written in English as a base for a later publication-gap analysis. Status of this draft: all numbers below are produced by `turbinesFoam/validation/iea15mw/scripts/report_iea.py` (or by the repository tools it calls) from the run outputs named in §3.2; nothing is typed in from memory. Tables and inline numbers sit between paired BEGIN/END HTML-comment markers (`table:NAME` for tables, `value:PATH|FMT` for numbers) and are refreshed from the generated outputs by `report_iea.py --update-section` (nothing inside a marker is edited by hand); figures are `figures/iea/*.png`.

## 3.1 Purpose, scope and what "validated" can mean here

The IEA 15 MW and IEA 22 MW reference turbines have no measurements. Their published performance is the output of design codes [Gaertner2020; Zahle2024]. Everything in this section is therefore **code-to-code**: turbinesFoam (OpenFOAM, actuator-line ALM and actuator-surface ASM, the CFD side of the project) against OpenFAST/AeroDyn run as BEM and as the OLAF free-vortex wake, against the CCBlade BEM, and against the published WISDEM table. Agreement with these references demonstrates that the implementation (geometry mapping, polars, force projection, tip/root treatment, numerics) reproduces what other codes do on the same inputs; it does **not** demonstrate physical truth, because BEM, OLAF and the ALM share the same two-dimensional polar tables (the physics claim of turbinesFoam rests on the NREL Phase VI comparison, section 2 of this report).

The section covers: the case setup (§3.3), the convergence evidence in mesh and time step (§3.4), rotor-level power, thrust and torque against the references (§3.5), spanwise loads (§3.6), the state of the IEA-22 case (§3.7), where and why the differences arise (§3.8) and the resulting validity statement (§3.9).

Scope note: only the ALM and ASM element types are reported; the ASM-with-blade-mesh variant was dropped from the project on 2026-11-24 and none of its results is part of this section.

## 3.2 Reproducibility, data used and data lost

The generator is `turbinesFoam/validation/iea15mw/scripts/report_iea.py` (tests: `turbinesFoam/tests/reportIEA/`, 32 tests on synthetic fixtures, no run data). It reads, read-only, the committed geometry, polars and reference store, the untracked `reference/olaf-15rev/` OpenFAST outputs, the retained CFD runs, and writes `figures/iea/{*.png,*.md,*.csv,summary.json}`. `summary.json` holds every scalar quoted in the text. Run:

```sh
python3 turbinesFoam/validation/iea15mw/scripts/report_iea.py \
    --data-root turbinesFoam/validation/iea15mw --out docs/validation-report/figures/iea/ \
    --t19-root <worktree>/turbinesFoam/validation/iea15mw/runs-t19 \
    --iea22-root turbinesFoam/validation/iea22mw --iea22-runs <worktree>/turbinesFoam/validation/iea22mw/runs \
    --update-section docs/validation-report/03-iea-numerical.md
```

The spanwise reader, the module-normalised rotor integration, the two-run band comparison and the chord-to-plane frame rotation are those of `scripts/compare_spanwise.py`; the per-revolution reader for resumed runs (histories split over `postProcessing/turbines/<timeName>/`) is `validation/tools/rev_history.py`.

Datasets used (all found on disk at generation time; the full list with paths is `figures/iea/data_availability.csv`):

| role | dataset |
|---|---|
| mesh screening, 4 revolutions | `iea15mw/runs/iea15mw-screen-m{0,1,2}-*` (CSV histories, case dictionaries and logs only; `processor*` and `polyMesh` were removed by the 2026-10-09 cleanup, so these three cases cannot be resumed) |
| L2 mesh, Glauert tip, 20 revolutions plus the dt/2 continuation to revolution 25 | `iea15mw/runs/iea15mw-screen-m3-l2` |
| L2 continuations from revolution 20 (only revolutions 21-23 retained) | `iea15mw/runs/iea15mw-l2-ctrl` (Glauert, current library), `iea15mw-l2-ds` (D&S), `iea15mw-l2-ds-nac-{on,off}` (revolutions 24-26) |
| L2 Glauert + Du-Selig rotational augmentation, 20 revolutions | `iea15mw/runs/iea15mw-l2-ra` |
| ASM, 20 revolutions, Glauert | `iea15mw/runs/iea15mw-asm-l2` |
| ASM, D&S, library **before** the surface-element tip fix (superseded) | `iea15mw/runs/iea15mw-asm-l2-ds` |
| ALM and ASM, D&S tip + Glauert root, fresh 20 revolutions, current library | `.worktrees/tip-pitch/turbinesFoam/validation/iea15mw/runs-t19/20rev-{alm,asm}` |
| references | `iea15mw/reference/olaf-15rev/` (OLAF and BEM OpenFAST outputs, 15 revolutions of the OLAF run), `iea15mw/reference/{olaf-15rev,bem-15rev}/*.dat` (setup), `iea15mw/analysis/spanwise-references.csv` (CCBlade block) |
| IEA-22 | `.worktrees/tip-pitch/turbinesFoam/validation/iea22mw/runs/{iea22mw-l2-ds,iea22mw-olaf-dp}`, `iea22mw/analysis/{bem-rated-metrics.json,alm-vs-*-rev22-23.csv}` |

Datasets **lost** (the generator checks that they are absent and lists them as lost; none of their numbers is used except where the text says "quoted in a note"):

- `runs/iea15mw-alm-20rev`: the coarse D/32 20-revolution ALM that produced the earlier "cp 0.5591" and the castellated "0.5366" points; deleted by the 2026-10-09 cleanup (`odd/tasks/iea15mw-alm-convergence-series.md`). The mesh series was rebuilt from the 4-revolution screening instead.
- `runs/iea15mw-mconv-*` (superseded 20-revolution attempts), `runs/iea15mw-scale-*` and `runs/iea15mw-decomp-*` (HPC studies; only `iea15mw-scale-summary*.csv` and `iea15mw-decomp-summary.csv` survive).
- For M0-M2 only the CSV histories survive (see above). Element CSVs exist for blade 1 only (147 files per run); blades 2 and 3 were never written.
- The 2026-11-17 cleanup did not remove any run used here; the IEA-15 runs listed above were all found.
- Never run: the finest mesh (snappy L3, 0.94 m, "M4") and the dt/2 check on it ("M5") were defined but not launched (`odd/tasks/iea15mw-alm-convergence-series.md`, stage 2). No IEA-22 mesh or time-step study exists.

## 3.3 Case setup

### 3.3.1 The turbine and the operating point

The IEA 15-240-RWT is a three-bladed upwind 15 MW rotor [Gaertner2020]. Three radii circulate for it (240 m diameter in the report, 241.35 m in the published ontology and tabular data, 242.24 m in a modified copy). The case uses **R = 120.67532 m**, the projected tip radius: OpenFAST `TipRad = 120.97 m` with `PreCone = -4 deg` gives 2 x 120.97 x cos 4 deg = 241.35 m, the published diameter, and the hub radius is 3.97 m (`turbinesFoam/validation/iea15mw/README.md`, P0 decision, which also records why 242.24 m has no primary support). The rated point of the case is that of [Gaertner2020] Table 3-1 as transcribed in `README.md`.

<!-- BEGIN table:operating_point -->
**Rated operating point of the IEA 15-240-RWT case**

| quantity | value | unit |
|---|---|---|
| inflow V | 10.659 | m/s |
| rotor speed | 7.518 | rpm |
| rotor speed | 0.787283 | rad/s |
| rotor radius R (projected) | 120.67532 | m |
| tip-speed ratio | 8.91319 | - |
| air density | 1.225 | kg/m3 |
| blades | 3 | - |
| swept area pi R^2 | 45749.5 | m2 |
| 0.5 rho A V^2 | 3.1837 | MN |
| 0.5 rho A V^3 | 33.9346 | MW |

*Source: `figures/iea/operating_point.csv`.*
<!-- END table:operating_point -->

### 3.3.2 Blade geometry and its mapping to the actuator line

The blade table (`data/iea15mw_blade.csv`) has <!-- BEGIN value:blade/stations|d -->50<!-- END value:blade/stations|d --> stations from the AeroDyn blade file, cross-checked against the WindIO outer shape (max chord difference 1.14e-4 m, max twist difference 7.6e-6 deg; README P0). Chord peaks at <!-- BEGIN value:blade/chord_max_m|.3f -->5.765<!-- END value:blade/chord_max_m|.3f --> m at r/R = <!-- BEGIN value:blade/r_over_R_chord_max|.3f -->0.230<!-- END value:blade/r_over_R_chord_max|.3f -->; twist runs from <!-- BEGIN value:blade/twist_root_deg|.2f -->15.59<!-- END value:blade/twist_root_deg|.2f --> deg at the root to <!-- BEGIN value:blade/twist_tip_deg|.2f -->-1.24<!-- END value:blade/twist_tip_deg|.2f --> deg at the tip.

![Chord, twist and chord mount of the 50-station blade table](figures/iea/fig01_blade_geometry.png)

<!-- BEGIN table:blade_stations -->
**Blade geometry at selected stations (AeroDyn blade table)**

| station | r/R | radius [m] | chord [m] | twist [deg] | chordMount | BlAFID | prebend BlCrvAC [m] |
|---|---|---|---|---|---|---|---|
| 0 | 0.033 | 3.97 | 5.200 | 15.59 | 0.500 | 1 | -0.006 |
| 6 | 0.151 | 18.30 | 5.540 | 12.42 | 0.355 | 7 | 0.116 |
| 12 | 0.270 | 32.62 | 5.703 | 7.19 | 0.250 | 13 | 0.197 |
| 25 | 0.526 | 63.66 | 4.102 | 1.56 | 0.250 | 26 | -0.093 |
| 37 | 0.763 | 92.32 | 2.973 | -1.32 | 0.250 | 38 | -1.569 |
| 43 | 0.882 | 106.64 | 2.384 | -2.16 | 0.250 | 44 | -2.666 |
| 49 | 1.000 | 120.97 | 0.500 | -1.24 | 0.250 | 50 | -3.999 |

*Source: `figures/iea/blade_stations.csv`.*
<!-- END table:blade_stations -->

The mapping to the actuator-line elements follows `README.md` and `odd/tasks/iea15mw-blade-geometry-mapping.md`:

- `radius = HubRad + BlSpn` with `coneAngle 4` (precone is carried by the cone angle, not by flattening the rotor);
- `pitch = -(BlTwist + collective)`. The sign was derived from the element frame (positive element pitch raises the angle of attack) and confirmed with the AeroDyn angle of attack at the rated point: the wrong sign would give alpha = 14.3 deg instead of 8.9 deg at r/R = 0.53 (README P0 verification);
- `chordMount` is the section aerodynamic centre (0.25 for the FFA-W3 sections, 0.316 for the SNL-FFA-W3-500 blend, 0.5 at the circular root; 37 of 50 stations exactly 0.25), **not** the structural pitch axis, because the polar pitching moment is referenced to the quarter chord;
- prebend (`BlCrvAC`, up to -4.0 m at the tip), sweep (`BlSwpAC`, up to 0.44 m) and the curve angle (`BlCrvAng`, to -5.77 deg) are carried per element: the rendered `elementData` rows of `runs-t19/20rev-alm/system/fvOptions` hold seven values per element (axial offset, radius, azimuth, chord, chordMount, pitch, curve angle);
- `nElements = 147` (3 per blade-table segment, about 0.80 m spacing, 0.136 chord per element at Phase VI density), because the solver requires a multiple of the 49 segments.

### 3.3.3 Polars

Each of the 50 stations has its own polar (`data/polars/polar_NN.dat`, converted from the AeroDyn AirfoilInfo tables by `scripts/buildPolars.py`, `Cm` passed through without a sign change, README P1). All files carry the nominal Reynolds number 3e6 in their header; the rated-point Reynolds number is of order 1e7, so `liftReCorrExp 0` is written in every polar file to disable the lift rescaling of `profileData::updateRe` (it would shift the zero-lift angle by 1.65 deg and inflate cl by about 12.5 % at the rated point). Only the drag half of the Reynolds correction stays active. The root stations (circular sections) have a polar with `cl = 0`. This is an open limit shared with the references (the same tables feed OpenFAST), see §3.8.

![Cl and Cd of selected station polars](figures/iea/fig02_polars.png)

<!-- BEGIN table:polar_summary -->
**profileData polars at selected stations**

| station | Re (nominal) | rows | Cl max | alpha at Cl max [deg] | Cd min |
|---|---|---|---|---|---|
| station 00 | 3.00e+06 | 200 | 0.000 | -180.0 | 0.3500 |
| station 12 | 3.00e+06 | 200 | 1.998 | 16.1 | 0.0147 |
| station 25 | 3.00e+06 | 200 | 1.928 | 14.2 | 0.0101 |
| station 37 | 3.00e+06 | 200 | 1.823 | 14.8 | 0.0067 |
| station 49 | 3.00e+06 | 200 | 1.804 | 14.2 | 0.0066 |

*Source: `figures/iea/polar_summary.csv`.*
<!-- END table:polar_summary -->

### 3.3.4 CFD configuration of the runs

All values below are read from the rendered case dictionaries of `runs-t19/20rev-alm` and `iea15mw-screen-m3-l2` (`system/fvOptions`, `controlDict`, `fvSchemes`, logs).

| item | value |
|---|---|
| solver | `pimpleFoam`, URANS, `kOmegaSST`, nu = 1.5e-5 m2/s, uniform steady inflow 10.659 m/s, no shear, no shaft tilt, no yaw |
| mesh | `blockMesh` background + `snappyHexMesh` refinement around the rotor (level L2: finest cell 1.87 m, <!-- BEGIN value:mesh/cells/m3|,d -->3,449,054<!-- END value:mesh/cells/m3|,d --> cells; the T19 runs use the same mesh, same cell count); domain 3 D upstream, 7 D downstream, +-3 D lateral (D = 2R) |
| time step | `deltaT 0.0187 s` fixed (`adjustTimeStep off`), the platform rule dt = 0.95 x finest cell / tip speed (the tip moves 0.95 of a cell per step); about 427 steps per revolution; end time 159.6232 s = 20 revolutions; Courant number max 0.20 at the last step of the T19 ALM log |
| parallel | 96 ranks, `method simple`, `n (4 6 4)` |
| turbine model | `axialFlowTurbineALSource`, 3 blades, 147 elements per blade, tower as an actuator line (excluded from the rotor thrust), `elementType actuatorLineElement` (ALM) or `actuatorSurfaceElement` with `nChordwise 5` (ASM) |
| velocity sampling | as rendered: `velocitySampleRadius 3.3`, `nVelocitySamples 16` (ring sampling around the element). Note: the written Model Definition text records point sampling for both pillars; the IEA runs on disk are rendered with the ring (open item, §3.10) |
| tip and root | v1.3-type arm (the `t19_*` runs): Dag-Sorensen tip correction on [DagSorensen2020] (`wakeTurns 2`, `wakeAzimuthalStep 2`), Glauert tip factor off, Glauert root (hub) factor on with `hubRadius` 3.97 m [GlauertPrandtl]. Previous arm (M3, `asm_g`, `ra`): Glauert tip and root on |
| off | dynamic stall, rotational augmentation (Du-Selig [DuSelig1998], on only in the A/B run), the near-tip virtual-camber correction of v1.4 [Trigaux2024]. **The v1.4 near-tip correction was never run on the IEA rotor**: all IEA results are v1.2/v1.3-type configurations |
| ASM kernel | chord-averaged sampling and chordwise force distribution after [YangSotiropoulos2018]; projection width after [Massie2019] (`4 V^(1/3)` branch, as implemented) |

Run configuration as parsed from each run's `fvOptions` is in the `tip/root treatment` column of the results table (§3.5).

### 3.3.5 The reference models

- **OpenFAST AeroDyn BEM** (`Wake_Mod 1`): blade-element momentum with Prandtl tip and hub loss, tangential induction, dynamic BEMT [OpenFAST-AeroDyn-docs].
- **OpenFAST AeroDyn with OLAF** (`Wake_Mod 3`): the free-vortex wake of OLAF; the blade is a lifting line coupled to vortex lattice and wake panels, so no tip-loss factor is applied to the loads [Shaler2020; OpenFAST-OLAF-docs]. 15 revolutions at dt = 0.005 s (`TMax` 120 s), `nNWPanel 524`, 131 free near-wake panels, wake propagation step `DTfvw` 0.27 s, age-based wake regularisation.
- **CCBlade**: the BEM code used for the committed spanwise BEM block (rated point, shear 0, precone 4 deg, self-check cp 0.49098 / C_T 0.79341 stored in `analysis/spanwise-references.csv`); the BEM solution method is that of [Ning2013].
- **WISDEM**: the published rotor-performance table of [Gaertner2020].

The OpenFAST references are **not identical** to the CFD cases. They carry a 6 deg shaft tilt, a potential-flow tower influence and tower shadow, and the Beddoes-Leishman unsteady-aerodynamics model `UA_Mod 3`; the CFD cases have no tilt and quasi-steady polars (and an actuator-line tower). Reading from the input files of `reference/bem-15rev` and `reference/olaf-15rev` (the BEM rotor row below comes from an earlier BEM run at 10.59 m/s and 7.56 rpm selected by `make_olaf_reference.py`; its own input files were not checked here):

<!-- BEGIN table:reference_setup -->
**Setup of the OpenFAST references, read from their input files (AeroDyn15 / ElastoDyn / InflowFile of reference/bem-15rev and reference/olaf-15rev)**

| input | OpenFAST BEM | OLAF |
|---|---|---|
| AeroDyn15: Wake_Mod | 1 | 3 |
| AeroDyn15: TipLoss | True | True |
| AeroDyn15: HubLoss | True | True |
| AeroDyn15: UA_Mod | 3 | 3 |
| AeroDyn15: TwrPotent | 1 | 1 |
| AeroDyn15: TwrShadow | 1 | 1 |
| ElastoDyn: ShftTilt | -6.0 | -6.0 |
| ElastoDyn: PreCone(1) | -4.0 | -4.0 |
| ElastoDyn: TipRad | 120.97 | 120.97 |
| ElastoDyn: HubRad | 3.97 | 3.97 |
| InflowFile: HWindSpeed | 10.659 | 10.659 |
| InflowFile: PLexp | 0.0 | 0.0 |

*Source: `figures/iea/reference_setup.csv`.*
<!-- END table:reference_setup -->

A rotor tilted by 6 deg to a uniform wind sees the axial component V cos 6 deg: to first order its power coefficient is reduced by cos^3 = <!-- BEGIN value:reference_setup/cos3_tilt|.4f -->0.9837<!-- END value:reference_setup/cos3_tilt|.4f --> and its thrust by cos^2 = <!-- BEGIN value:reference_setup/cos2_tilt|.4f -->0.9891<!-- END value:reference_setup/cos2_tilt|.4f -->. This is used below only as a labelled first-order allowance ("tilt-adjusted"); no tilted CFD case was run.

**Reference coefficients and a normalisation caveat.** Rotor-level references, with the coefficients as reported by each code and, for the OpenFAST rows, the coefficients re-derived from the shaft torque and thrust of the same output (`RotTorq`, `RotThrust`) with the CFD normalisation (0.5 rho A V^n, R = 120.67532 m):

<!-- BEGIN table:rotor_references -->
**Rotor-level numerical references (coefficients as reported; 'from shaft loads' = ElastoDyn RotTorq/RotThrust over 0.5 rho A V^n, R = 120.67532 m)**

| reference | V [m/s] | rpm | Cp | C_T | Cp from shaft torque | C_T from shaft thrust |
|---|---|---|---|---|---|---|
| WISDEM (published) | 10.659 | 7.518 | 0.4618 | 0.7718 | 0.4619 | 0.7718 |
| OpenFAST BEM (10.59 m/s / 7.56 rpm) | 10.590 | 7.560 | 0.4816 | 0.8026 | 0.4642 | 0.8745 |
| CCBlade BEM | 10.659 | 7.518 | 0.4910 | 0.7934 | n/a | n/a |
| OLAF (free vortex wake) | 10.659 | 7.518 | 0.5312 | 0.8288 | 0.5165 | 0.9008 |
| OLAF, force-integrated | 10.659 | 7.518 | 0.5063 | 0.8135 | n/a | n/a |

*Source: `figures/iea/rotor_references.csv`.*
<!-- END table:rotor_references -->

The WISDEM row is self-consistent (reported and re-derived values agree to 4 digits). The two OpenFAST rows are not: for the OLAF run the reported `RtFldCp` / `RtFldCt` are <!-- BEGIN value:references/olaf/cp|.4f -->0.5312<!-- END value:references/olaf/cp|.4f --> / <!-- BEGIN value:references/olaf/ct|.4f -->0.8288<!-- END value:references/olaf/ct|.4f -->, whereas the shaft loads give <!-- BEGIN value:references/olaf/cp_from_torque|.4f -->0.5165<!-- END value:references/olaf/cp_from_torque|.4f --> / <!-- BEGIN value:references/olaf/ct_from_thrust|.4f -->0.9008<!-- END value:references/olaf/ct_from_thrust|.4f --> when normalised in the CFD way. The thrust difference (<!-- BEGIN value:references/olaf/ct_derived_pct|+.1f -->+8.7<!-- END value:references/olaf/ct_derived_pct|+.1f --> %) is in the direction expected if the ElastoDyn shaft thrust includes the rotor weight component along the tilted shaft (hypothesis, not verified here); the cp difference (<!-- BEGIN value:references/olaf/cp_derived_pct|+.1f -->-2.8<!-- END value:references/olaf/cp_derived_pct|+.1f --> %) is unexplained. Integrating the OLAF node forces over the blade (rotated into the rotor plane, trapezoid rule, `compare_spanwise.plane_components`) gives a third value, cp <!-- BEGIN value:references/olaf_int/cp|.4f -->0.5063<!-- END value:references/olaf_int/cp|.4f --> and C_T <!-- BEGIN value:references/olaf_int/ct|.4f -->0.8135<!-- END value:references/olaf_int/ct|.4f -->. **The OLAF reference cp therefore carries a normalisation uncertainty of about 5 % (0.506 to 0.531) that this study did not resolve**; every cp comparison below is given against the reported value (the campaign convention) and, where it matters, against the force-integrated value.

A second finding concerns the committed reference store. The `olaf-fvw` block of `analysis/spanwise-references.csv` states "converged 15-revolution run" but was imported (`import_olaf_reference.py`, default source `reference/olaf-rated/`) from a 32 s (4-revolution) run (`reference/olaf-rated/*.fst`: `TMax 32.0`), whose rotor Cp is 0.5897 (`reference/olaf-rated/rotor_summary.csv`) against 0.5312 for the 120 s run (`reference/olaf-15rev/`, `TMax 120.0`). The converged 15-revolution table is in `reference/olaf-15rev/`. All OLAF spanwise comparisons in this section read `olaf-15rev`. The difference between the two tables:

<!-- BEGIN table:olaf_store_vs_15rev -->
**Committed 'olaf-fvw' store block (imported from reference/olaf-rated) against the converged 15-revolution OLAF table (reference/olaf-15rev); band means**

| band r/R | store alpha [deg] | store cx | store cy | 15rev alpha [deg] | 15rev cx | 15rev cy | alpha diff [%] | cx diff [%] | cy diff [%] |
|---|---|---|---|---|---|---|---|---|---|
| 0.1-0.3 | 15.662 | 1.586 | 0.598 | 14.560 | 1.554 | 0.565 | -7.0 | -2.0 | -5.4 |
| 0.3-0.5 | 8.242 | 1.454 | 0.297 | 7.643 | 1.387 | 0.267 | -7.3 | -4.6 | -9.8 |
| 0.5-0.7 | 7.344 | 1.271 | 0.169 | 6.892 | 1.220 | 0.152 | -6.2 | -4.0 | -9.8 |
| 0.7-0.9 | 7.409 | 1.245 | 0.115 | 7.038 | 1.206 | 0.104 | -5.0 | -3.2 | -9.6 |
| 0.9-1 | 6.522 | 1.148 | 0.085 | 6.215 | 1.114 | 0.077 | -4.7 | -2.9 | -9.5 |
| 0.3-0.9 | 7.665 | 1.324 | 0.194 | 7.191 | 1.271 | 0.175 | -6.2 | -4.0 | -9.8 |

*Source: `figures/iea/olaf_store_vs_15rev.csv`.*
<!-- END table:olaf_store_vs_15rev -->

Spanwise ratios quoted in earlier campaign notes against `olaf-fvw` (for example "c_n 0.96-1.06", "c_t not comparable") used the unconverged profile and should not be reused; the store block should be re-imported from `olaf-15rev` (outside the edit surface of this report).

## 3.4 Convergence

### 3.4.1 Mesh (spatial) series

Four meshes were run to a common 4-revolution horizon with the same configuration (Glauert tip and root, library before the hub-factor change of 2026-10-09). Because the platform derives the time step from the finest cell, the series refines space and time together: the fitted exponent is the effective order of the coupled refinement, not the spatial order of the scheme. The cell size is derived from each run's own step (h = dt Omega R / 0.95).

<!-- BEGIN table:mesh_series -->
**Mesh screening at a common 4-revolution horizon (h = dt Omega R / 0.95; dt = median step of the run)**

| mesh | cells | h [m] | dt [s] | steps/rev | cp rev1 | cp rev2 | cp rev3 | cp rev4 | C_Q rev4 | C_T rev4 | drift rev4 [%/rev] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| M0 coarse D/32 | 2,363,760 | 7.500 | 0.07500 | 106 | 0.7582 | 0.6554 | 0.6192 | 0.6005 | 0.06738 | 0.7965 | -3.02 |
| M1 medium D/48 | 6,508,528 | 4.980 | 0.04980 | 160 | 0.7391 | 0.6373 | 0.6031 | 0.5850 | 0.06563 | 0.7922 | -3.00 |
| M2 fine D/64 | 13,284,230 | 3.750 | 0.03750 | 213 | 0.7312 | 0.6310 | 0.5973 | 0.5795 | 0.06501 | 0.7909 | -2.99 |
| M3 snappy L2 (dt arm) | 3,449,054 | 1.870 | 0.01870 | 427 | 0.7216 | 0.6288 | 0.5955 | 0.5778 | 0.06482 | 0.7919 | -2.98 |

*Source: `figures/iea/mesh_series.csv`.*
<!-- END table:mesh_series -->

<!-- BEGIN table:mesh_fit -->
**Fit cp(h) = cp_inf + C h^p to the rev-4 values (coupled space-time refinement: dt follows h)**

| quantity | value |
|---|---|
| p | 2.814 |
| cp_inf | 0.5770 |
| C | 8.152e-05 |
| rms [cp] | 5.47e-04 |
| remainder of the finest mesh over cp_inf [%] | +0.14 |
| successive steps [%] | -2.59 / -0.95 / -0.29 |

*Source: `figures/iea/mesh_fit.csv`.*
<!-- END table:mesh_fit -->

![Mesh screening and coupled-refinement fit](figures/iea/fig03_mesh_convergence.png)

The successive steps are <!-- BEGIN value:mesh/step_pct/0|+.2f -->-2.59<!-- END value:mesh/step_pct/0|+.2f --> %, <!-- BEGIN value:mesh/step_pct/1|+.2f -->-0.95<!-- END value:mesh/step_pct/1|+.2f --> % and <!-- BEGIN value:mesh/step_pct/2|+.2f -->-0.29<!-- END value:mesh/step_pct/2|+.2f --> %, decreasing; a power-law fit gives p = <!-- BEGIN value:mesh/fit/p|.2f -->2.81<!-- END value:mesh/fit/p|.2f -->, cp_inf = <!-- BEGIN value:mesh/fit/cp_inf|.4f -->0.5770<!-- END value:mesh/fit/cp_inf|.4f --> (rms <!-- BEGIN value:mesh/fit/rms|.1e -->5.5e-04<!-- END value:mesh/fit/rms|.1e -->) and a remainder of <!-- BEGIN value:mesh/fit/remainder_pct|+.2f -->+0.14<!-- END value:mesh/fit/remainder_pct|+.2f --> % at L2. Caveats: (i) four points and three fitted parameters leave one degree of freedom; (ii) at 4 revolutions the drift is still about -3 % per revolution on every mesh, so the level (0.5778) is a transient value 8 % above the later plateau and only the *differences* between meshes are meaningful; (iii) there is no mesh finer than L2 (M4 never ran), so the asymptote is extrapolated. The conclusion that is supported: the mesh dependence of cp at L2 is of the order of 0.1-0.3 %, small against the 6 % level differences discussed in §3.5.

### 3.4.2 Time step

On the converged L2 state the run was continued for five more revolutions with dt halved:

<!-- BEGIN table:timestep_check -->
**Time-step check on the L2 mesh (M3): dt arm vs dt/2 continuation**

| arm | revolutions | cp plateau | drift [%/rev] | cp asymptote (Aitken) |
|---|---|---|---|---|
| dt = 0.0187 s | 20 | 0.53633 | -0.084 | 0.53443 |
| dt/2 = 0.00935 s | 24-25 | 0.53444 | -0.025 | 0.53342 |
| difference dt/2 over dt [%] |  | -0.35 |  | -0.19 |

*Source: `figures/iea/timestep_check.csv`.*
<!-- END table:timestep_check -->

![Time-step arms on the L2 mesh](figures/iea/fig04_timestep.png)

The direct difference is <!-- BEGIN value:timestep/direct_pct|+.2f -->-0.35<!-- END value:timestep/direct_pct|+.2f --> %, but the dt arm still drifts at <!-- BEGIN value:long_runs/m3/drift_pct_per_rev|+.3f -->-0.084<!-- END value:long_runs/m3/drift_pct_per_rev|+.3f --> % per revolution at revolution 20, so most of it is convergence the dt arm still owed. Extrapolating each arm geometrically (Aitken on the last three revolution means), the asymptotes differ by <!-- BEGIN value:timestep/asymptote_pct|+.2f -->-0.19<!-- END value:timestep/asymptote_pct|+.2f --> %, inside the 0.3 % criterion written for this platform (`odd/tasks/iea15mw-platform-freeze.md`). The time step does not carry the result at the 0.2-0.4 % level. The time-step check was made on the L2 mesh only.

### 3.4.3 Iterative (revolution) convergence

![cp history of the L2 runs against the references](figures/iea/fig05_rev_history.png)

<!-- BEGIN table:rev_history_selected -->
**Per-revolution rotor coefficients at selected revolutions (drift = change of the revolution-mean cp from the previous revolution)**

| run | rev | cp | C_T | C_Q | cp drift [%] |
|---|---|---|---|---|---|
| M3 snappy L2 (dt arm) | 1 | 0.7216 | 0.8586 | 0.08096 | n/a |
| M3 snappy L2 (dt arm) | 2 | 0.6288 | 0.8170 | 0.07054 | -12.868 |
| M3 snappy L2 (dt arm) | 4 | 0.5778 | 0.7919 | 0.06482 | -2.982 |
| M3 snappy L2 (dt arm) | 8 | 0.5493 | 0.7775 | 0.06163 | -0.706 |
| M3 snappy L2 (dt arm) | 12 | 0.5417 | 0.7735 | 0.06077 | -0.247 |
| M3 snappy L2 (dt arm) | 16 | 0.5381 | 0.7717 | 0.06038 | -0.124 |
| M3 snappy L2 (dt arm) | 20 | 0.5363 | 0.7707 | 0.06017 | -0.065 |
| L2 ASM, Glauert | 1 | 0.7655 | 0.8746 | 0.08588 | n/a |
| L2 ASM, Glauert | 2 | 0.6748 | 0.8359 | 0.07571 | -11.844 |
| L2 ASM, Glauert | 4 | 0.6201 | 0.8102 | 0.06957 | -2.995 |
| L2 ASM, Glauert | 8 | 0.5889 | 0.7950 | 0.06608 | -0.729 |
| L2 ASM, Glauert | 12 | 0.5803 | 0.7907 | 0.06510 | -0.263 |
| L2 ASM, Glauert | 16 | 0.5762 | 0.7887 | 0.06465 | -0.134 |
| L2 ASM, Glauert | 20 | 0.5741 | 0.7876 | 0.06441 | -0.070 |
| ALM, D&S + Glauert root (20 rev) | 1 | 0.7794 | 0.9343 | 0.08744 | n/a |
| ALM, D&S + Glauert root (20 rev) | 2 | 0.6714 | 0.8820 | 0.07532 | -13.862 |
| ALM, D&S + Glauert root (20 rev) | 4 | 0.6116 | 0.8501 | 0.06862 | -3.283 |
| ALM, D&S + Glauert root (20 rev) | 8 | 0.5785 | 0.8317 | 0.06490 | -0.774 |
| ALM, D&S + Glauert root (20 rev) | 12 | 0.5696 | 0.8267 | 0.06391 | -0.272 |
| ALM, D&S + Glauert root (20 rev) | 16 | 0.5656 | 0.8244 | 0.06345 | -0.136 |
| ALM, D&S + Glauert root (20 rev) | 20 | 0.5635 | 0.8232 | 0.06322 | -0.071 |
| ASM, D&S + Glauert root (20 rev) | 1 | 0.8316 | 0.9556 | 0.09330 | n/a |
| ASM, D&S + Glauert root (20 rev) | 2 | 0.7246 | 0.9059 | 0.08129 | -12.877 |
| ASM, D&S + Glauert root (20 rev) | 4 | 0.6600 | 0.8729 | 0.07405 | -3.299 |
| ASM, D&S + Glauert root (20 rev) | 8 | 0.6236 | 0.8535 | 0.06996 | -0.802 |
| ASM, D&S + Glauert root (20 rev) | 12 | 0.6135 | 0.8480 | 0.06883 | -0.289 |
| ASM, D&S + Glauert root (20 rev) | 16 | 0.6088 | 0.8455 | 0.06830 | -0.147 |
| ASM, D&S + Glauert root (20 rev) | 20 | 0.6064 | 0.8441 | 0.06803 | -0.077 |

*Source: `figures/iea/rev_history_selected.csv`.*
<!-- END table:rev_history_selected -->

All fresh 20-revolution runs decay geometrically from cp 0.72-0.83 at revolution 1 to a drift of -0.065 to -0.077 % per revolution at revolution 20; the Aitken asymptote lies 0.4 % below the revolution-20 mean (ALM T19: <!-- BEGIN value:long_runs/t19_alm/cp|.4f -->0.5637<!-- END value:long_runs/t19_alm/cp|.4f --> at the plateau, asymptote <!-- BEGIN value:long_runs/t19_alm/asymptote|.4f -->0.5613<!-- END value:long_runs/t19_alm/asymptote|.4f -->). The plateau values below are means of revolutions 19-20 and therefore sit about 0.3-0.4 % above the asymptote; this is stated wherever it matters. The continuation runs (`ctrl`, `ds_cont`) hold only revolutions 21-23 after a restart from the Glauert state and are still relaxing (drifts +0.69 and -0.60 % per revolution); they are used only for the same-library tip-treatment pair.

## 3.5 Rotor-level results

Coefficients are the module outputs of `turbine.csv` (`cp`; `cd` = thrust coefficient C_T; `ct` = torque coefficient C_Q), averaged over the last two complete revolutions; P, T and Q follow from them with rho = 1.225 kg/m3 and V = 10.659 m/s.

<!-- BEGIN table:long_runs -->
**Rotor-level results of the retained L2 runs (plateau = last 2 complete revolutions; C_Q from the module 'ct' column, C_T from 'cd'; P, T, Q from the coefficients with rho = 1.225, V = 10.659)**

| run | model | tip/root treatment | revs retained | plateau revs | cp | C_T | C_Q | P [MW] | T [MN] | Q [MN m] | drift [%/rev] | cp asymptote (Aitken) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M3 snappy L2 (dt arm) | ALM | Glauert tip + Glauert root | 1-20 | 19-20 | 0.5365 | 0.7708 | 0.06019 | 18.21 | 2.454 | 23.13 | -0.084 | 0.5344 |
| L2 Glauert, current library | ALM | Glauert tip + Glauert root | 21-23 | 22-23 | 0.5461 | 0.7853 | 0.06127 | 18.53 | 2.500 | 23.54 | +0.686 | n/a |
| L2 D&S continuation | ALM | D&S tip + Glauert root | 21-23 | 22-23 | 0.5666 | 0.8246 | 0.06357 | 19.23 | 2.625 | 24.42 | -0.595 | 0.5635 |
| L2 Glauert + Du-Selig RA | ALM | Glauert tip + Glauert root | 1-20 | 19-20 | 0.5405 | 0.7773 | 0.06064 | 18.34 | 2.475 | 23.30 | -0.086 | 0.5383 |
| L2 ASM, Glauert | ASM | Glauert tip + Glauert root | 1-20 | 19-20 | 0.5743 | 0.7877 | 0.06443 | 19.49 | 2.508 | 24.75 | -0.092 | 0.5722 |
| L2 ASM, D&S (pre-fix library) | ASM | D&S tip + Glauert root | 1-23 | 22-23 | 0.6187 | 0.8491 | 0.06941 | 20.99 | 2.703 | 26.67 | -0.064 | 0.6164 |
| ALM, D&S + Glauert root (20 rev) | ALM | D&S tip + Glauert root | 1-20 | 19-20 | 0.5637 | 0.8234 | 0.06324 | 19.13 | 2.621 | 24.30 | -0.092 | 0.5613 |
| ASM, D&S + Glauert root (20 rev) | ASM | D&S tip + Glauert root | 1-20 | 19-20 | 0.6066 | 0.8443 | 0.06806 | 20.58 | 2.688 | 26.15 | -0.101 | 0.6041 |
| L2 D&S nacelle off | ALM | D&S tip + Glauert root | 24-26 | 25-26 | 0.5629 | 0.8225 | 0.06316 | 19.10 | 2.619 | 24.26 | -0.143 | 0.5611 |
| L2 D&S nacelle on | ALM | D&S tip + Glauert root | 24-26 | 25-26 | 0.5644 | 0.8234 | 0.06333 | 19.15 | 2.622 | 24.33 | -0.180 | n/a |

*Source: `figures/iea/long_runs.csv`.*
<!-- END table:long_runs -->

![Rotor power and thrust coefficients of the arms and references (axes truncated)](figures/iea/fig06_rotor_coefficients.png)

Difference of each arm over each reference (100 x (run - reference) / reference):

<!-- BEGIN table:rotor_agreement_brief -->
**Rotor-level difference of each run over each reference (100 (run - ref)/ref)**

| run | cp vs OLAF (free vortex wake) [%] | C_T vs OLAF (free vortex wake) [%] | cp vs OLAF, force-integrated [%] | cp vs CCBlade BEM [%] | C_T vs CCBlade BEM [%] | cp vs OpenFAST BEM (10.59 m/s / 7.56 rpm) [%] | cp vs WISDEM (published) [%] | C_T vs WISDEM (published) [%] |
|---|---|---|---|---|---|---|---|---|
| M3 snappy L2 (dt arm) | +1.0 | -7.0 | +6.0 | +9.3 | -2.8 | +11.4 | +16.2 | -0.1 |
| L2 Glauert, current library | +2.8 | -5.3 | +7.9 | +11.2 | -1.0 | +13.4 | +18.2 | +1.7 |
| L2 D&S continuation | +6.7 | -0.5 | +11.9 | +15.4 | +3.9 | +17.7 | +22.7 | +6.8 |
| L2 Glauert + Du-Selig RA | +1.7 | -6.2 | +6.7 | +10.1 | -2.0 | +12.2 | +17.0 | +0.7 |
| L2 ASM, Glauert | +8.1 | -5.0 | +13.4 | +17.0 | -0.7 | +19.3 | +24.4 | +2.1 |
| L2 ASM, D&S (pre-fix library) | +16.5 | +2.4 | +22.2 | +26.0 | +7.0 | +28.5 | +34.0 | +10.0 |
| ALM, D&S + Glauert root (20 rev) | +6.1 | -0.7 | +11.3 | +14.8 | +3.8 | +17.1 | +22.1 | +6.7 |
| ASM, D&S + Glauert root (20 rev) | +14.2 | +1.9 | +19.8 | +23.5 | +6.4 | +26.0 | +31.4 | +9.4 |
| L2 D&S nacelle off | +6.0 | -0.8 | +11.2 | +14.7 | +3.7 | +16.9 | +21.9 | +6.6 |
| L2 D&S nacelle on | +6.3 | -0.7 | +11.5 | +15.0 | +3.8 | +17.2 | +22.2 | +6.7 |

*Source: `figures/iea/rotor_agreement_brief.csv`.*
<!-- END table:rotor_agreement_brief -->

Controlled pairs, which isolate one change:

<!-- BEGIN table:model_pairs -->
**Controlled pairs at the rotor level (B over A; plateau revolutions of B / A)**

| pair | plateau revs B / A | cp B | cp A | cp [%] | C_T [%] | C_Q [%] |
|---|---|---|---|---|---|---|
| ASM over ALM, Glauert tip + root | 19-20 / 19-20 | 0.5743 | 0.5365 | +7.05 | +2.19 | +7.05 |
| ASM over ALM, D&S tip + Glauert root | 19-20 / 19-20 | 0.6066 | 0.5637 | +7.61 | +2.54 | +7.61 |
| D&S tip over Glauert tip (same library, continuation revs) | 22-23 / 22-23 | 0.5666 | 0.5461 | +3.77 | +5.01 | +3.77 |
| Du-Selig rotational augmentation on over off | 19-20 / 19-20 | 0.5405 | 0.5365 | +0.74 | +0.84 | +0.74 |
| nacelle on over off | 25-26 / 25-26 | 0.5644 | 0.5629 | +0.27 | +0.11 | +0.27 |

*Source: `figures/iea/model_pairs.csv`.*
<!-- END table:model_pairs -->

With the first-order tilt allowance of §3.3.5:

<!-- BEGIN table:tilt_adjusted -->
**First-order shaft-tilt allowance: the references carry a 6 deg shaft tilt, the CFD cases none; cp x cos^3(tilt) is the untilted-rotor estimate of the tilted-rotor cp (not simulated)**

| run | cp | cp x cos^3(tilt) | vs OLAF [%] | vs OLAF force-integrated [%] |
|---|---|---|---|---|
| M3 snappy L2 (dt arm) | 0.5365 | 0.5277 | -0.7 | +4.2 |
| L2 Glauert, current library | 0.5461 | 0.5371 | +1.1 | +6.1 |
| L2 D&S continuation | 0.5666 | 0.5574 | +4.9 | +10.1 |
| L2 Glauert + Du-Selig RA | 0.5405 | 0.5316 | +0.1 | +5.0 |
| L2 ASM, Glauert | 0.5743 | 0.5649 | +6.3 | +11.6 |
| L2 ASM, D&S (pre-fix library) | 0.6187 | 0.6086 | +14.6 | +20.2 |
| ALM, D&S + Glauert root (20 rev) | 0.5637 | 0.5545 | +4.4 | +9.5 |
| ASM, D&S + Glauert root (20 rev) | 0.6066 | 0.5967 | +12.3 | +17.8 |
| L2 D&S nacelle off | 0.5629 | 0.5537 | +4.2 | +9.4 |
| L2 D&S nacelle on | 0.5644 | 0.5552 | +4.5 | +9.7 |

*Source: `figures/iea/tilt_adjusted.csv`.*
<!-- END table:tilt_adjusted -->

Observations (all from the tables above):

1. **Thrust is the better-agreeing quantity.** The v1.3-type ALM (D&S tip, Glauert root, `t19_alm`) has C_T = <!-- BEGIN value:long_runs/t19_alm/ct|.4f -->0.8234<!-- END value:long_runs/t19_alm/ct|.4f -->, inside the reference spread (0.7718-0.8288): <!-- BEGIN value:rotor_agreement/t19_alm/olaf/ct_pct|+.1f -->-0.7<!-- END value:rotor_agreement/t19_alm/olaf/ct_pct|+.1f --> % against OLAF, <!-- BEGIN value:rotor_agreement/t19_alm/ccblade/ct_pct|+.1f -->+3.8<!-- END value:rotor_agreement/t19_alm/ccblade/ct_pct|+.1f --> % against CCBlade, <!-- BEGIN value:rotor_agreement/t19_alm/wisdem/ct_pct|+.1f -->+6.7<!-- END value:rotor_agreement/t19_alm/wisdem/ct_pct|+.1f --> % against WISDEM. T = <!-- BEGIN value:long_runs/t19_alm/T_MN|.3f -->2.621<!-- END value:long_runs/t19_alm/T_MN|.3f --> MN.
2. **Power is above the whole reference range.** cp = <!-- BEGIN value:long_runs/t19_alm/cp|.4f -->0.5637<!-- END value:long_runs/t19_alm/cp|.4f --> (<!-- BEGIN value:long_runs/t19_alm/P_MW|.2f -->19.13<!-- END value:long_runs/t19_alm/P_MW|.2f --> MW) is <!-- BEGIN value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f -->+6.1<!-- END value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f --> % over the reported OLAF value, <!-- BEGIN value:rotor_agreement/t19_alm/ccblade/cp_pct|+.1f -->+14.8<!-- END value:rotor_agreement/t19_alm/ccblade/cp_pct|+.1f --> % over CCBlade, <!-- BEGIN value:rotor_agreement/t19_alm/wisdem/cp_pct|+.1f -->+22.1<!-- END value:rotor_agreement/t19_alm/wisdem/cp_pct|+.1f --> % over WISDEM. With the tilt allowance the gap to OLAF is <!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f -->+4.4<!-- END value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f --> % (reported cp) or <!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_int_pct|+.1f -->+9.5<!-- END value:tilt_adjusted/t19_alm/vs_olaf_int_pct|+.1f --> % (force-integrated cp).
3. **The tip treatment moves cp by several percent.** On the same library, D&S over Glauert tip is <!-- BEGIN value:pairs/ds_cont_over_ctrl/cp_pct|+.2f -->+3.77<!-- END value:pairs/ds_cont_over_ctrl/cp_pct|+.2f --> % in cp and <!-- BEGIN value:pairs/ds_cont_over_ctrl/ct_pct|+.2f -->+5.01<!-- END value:pairs/ds_cont_over_ctrl/ct_pct|+.2f --> % in C_T (continuation revolutions 22-23, still relaxing). The Glauert-tip arm of the previous library (`m3`, cp <!-- BEGIN value:long_runs/m3/cp|.4f -->0.5365<!-- END value:long_runs/m3/cp|.4f -->) is the closest to OLAF (<!-- BEGIN value:rotor_agreement/m3/olaf/cp_pct|+.1f -->+1.0<!-- END value:rotor_agreement/m3/olaf/cp_pct|+.1f --> %), the current-library Glauert control (`ctrl`) is <!-- BEGIN value:rotor_agreement/ctrl/olaf/cp_pct|+.1f -->+2.8<!-- END value:rotor_agreement/ctrl/olaf/cp_pct|+.1f --> %; the P0.4 gate note attributes the difference to the root (hub-loss) factor change of 2026-10-09, confined to r/R < 0.3 (`odd/tasks/validation-master-plan.md`, log of 2026-10-12); the spanwise table shows the same inboard offset (c_n / CCBlade in 0.1-0.3: <!-- BEGIN value:spanwise_bands/m3/0.1-0.3/ccblade/cn_ratio|.3f -->0.776<!-- END value:spanwise_bands/m3/0.1-0.3/ccblade/cn_ratio|.3f --> for `m3`, <!-- BEGIN value:spanwise_bands/t19_alm/0.1-0.3/ccblade/cn_ratio|.3f -->1.034<!-- END value:spanwise_bands/t19_alm/0.1-0.3/ccblade/cn_ratio|.3f --> for `t19_alm`).
4. **ASM over ALM is +7 % in power, not 0.** Glauert pair <!-- BEGIN value:pairs/asm_g_over_m3/cp_pct|+.2f -->+7.05<!-- END value:pairs/asm_g_over_m3/cp_pct|+.2f --> %, D&S pair <!-- BEGIN value:pairs/t19_asm_over_t19_alm/cp_pct|+.2f -->+7.61<!-- END value:pairs/t19_asm_over_t19_alm/cp_pct|+.2f --> %; the thrust changes by only <!-- BEGIN value:pairs/t19_asm_over_t19_alm/ct_pct|+.2f -->+2.54<!-- END value:pairs/t19_asm_over_t19_alm/ct_pct|+.2f --> %. On Phase VI the same comparison is within 0.1 % in power and 0.2 percentage points in c_n (`odd/tasks/v13-adoption-asm.md`, L30). The pre-registered IEA bound was 3 % (`odd/tasks/validation-model-definition.md`): **not met**.
5. **Du-Selig rotational augmentation** with unit coefficients adds <!-- BEGIN value:pairs/ra_over_m3/cp_pct|+.2f -->+0.74<!-- END value:pairs/ra_over_m3/cp_pct|+.2f --> % (mostly at the stalled root, r/R < 0.1, plus +0.2 to +1.2 % in c_n beyond r/R 0.5; `odd/tasks/iea15mw-alm-convergence-series.md`); the **nacelle** adds <!-- BEGIN value:pairs/nac_on_over_nac_off/cp_pct|+.2f -->+0.27<!-- END value:pairs/nac_on_over_nac_off/cp_pct|+.2f --> %.
6. The ASM D&S run of the earlier library (`asm_ds_pre`, cp <!-- BEGIN value:long_runs/asm_ds_pre/cp|.4f -->0.6187<!-- END value:long_runs/asm_ds_pre/cp|.4f -->) is superseded: before the fix the D&S correction was inert on surface elements (`odd/tasks/v13-adoption-asm.md`). It is listed for completeness and not used.

Independent turbinesFoam result on the same rotor from the literature, at a slightly different point (10.59 m/s, TSR 9, with tower and floating platform):

<!-- BEGIN table:literature_context -->
**Independent literature values on the same rotor (different wind speed, tower and floating platform; the ALM of this section is at 10.659 m/s, TSR 8.913)**

| source | V [m/s] | TSR | cp | C_T | thrust [MN] | ALM D&S 20-rev cp over it [%] | C_T over it [%] | where |
|---|---|---|---|---|---|---|---|---|
| [Miroux2024] OpenFOAM ALM (turbinesFoam), uniform wind, tower, VolturnUS-S | 10.59 | 9 | 0.527 | 0.804 | 2.50 | +7.0 | +2.4 | turbinesFoam/articles/Msc_thesis_Mathis_Miroux_final_draft.pdf, Table 4.5 |
| [Miroux2024] OpenFAST, same table | 10.59 | 9.04 | 0.491 | 0.806 | 2.55 | +14.8 | +2.2 | same table |

*Source: `figures/iea/literature_context.csv`.*
<!-- END table:literature_context -->

The independent ALM of [Miroux2024] reports cp 0.527, C_T 0.804, thrust 2.50 MN (OpenFAST in the same table: 0.491, 0.806, 2.55 MN). Our D&S ALM is <!-- BEGIN value:literature/miroux_of/cp_over_pct|+.1f -->+7.0<!-- END value:literature/miroux_of/cp_over_pct|+.1f --> % above it in cp and <!-- BEGIN value:literature/miroux_of/ct_over_pct|+.1f -->+2.4<!-- END value:literature/miroux_of/ct_over_pct|+.1f --> % in C_T; the configuration of that run (tip correction, projection width, sampling) is not documented in the table, so the difference cannot be attributed. Blade-resolved URANS studies exist for this rotor at other wind speeds ([Yi2026] at 8 and 9 m/s on three meshes; [deOliveira2023] at 10 m/s uniform inflow, mean power 10.28 MW and thrust 1.91 MN at CFL 1, 10.22 MW and 1.92 MN at CFL 2); they are not at the rated point and are not used as arbiters here.

## 3.6 Spanwise loads

Blade 1 of each run is averaged over the last two revolutions. The run quantities are the rotor-plane normal and tangential coefficients `c_n`, `c_t` and the angle of attack used for the polar lookup. CCBlade provides the same plane pair; OLAF's chord-frame `Cn`, `Ct` are rotated into the plane with the local twist (`compare_spanwise.plane_components`). Ratios are run / reference.

![Normal coefficient c_n along the blade](figures/iea/fig07_spanwise_cn.png)

![Tangential coefficient c_t along the blade](figures/iea/fig08_spanwise_ct.png)

![Angle of attack along the blade](figures/iea/fig09_spanwise_alpha.png)

<!-- BEGIN table:spanwise_bands -->
**Spanwise band means of blade 1 over the plateau window; ratios are run / reference (run c_n, c_t = rotor-plane pair; CCBlade = plane pair; OLAF 15-rev rotated from the chord frame by compare_spanwise.plane_components)**

| run | band r/R | stations | alpha [deg] | c_n | c_t | d alpha vs CCBlade [deg] | c_n / CCBlade | c_t / CCBlade | d alpha vs OLAF [deg] | c_n / OLAF | c_t / OLAF |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ALM, D&S + Glauert root (20 rev) | 0.1-0.3 | 31 | 14.87 | 1.4752 | 0.5286 | +0.70 | 1.034 | 1.102 | +0.31 | 0.949 | 0.935 |
| ALM, D&S + Glauert root (20 rev) | 0.3-0.5 | 30 | 7.59 | 1.3821 | 0.2669 | +0.42 | 1.036 | 1.083 | -0.06 | 0.997 | 0.998 |
| ALM, D&S + Glauert root (20 rev) | 0.5-0.7 | 30 | 6.96 | 1.2278 | 0.1576 | +0.35 | 1.034 | 1.105 | +0.07 | 1.006 | 1.036 |
| ALM, D&S + Glauert root (20 rev) | 0.7-0.9 | 31 | 7.43 | 1.2461 | 0.1193 | +0.39 | 1.038 | 1.130 | +0.39 | 1.033 | 1.144 |
| ALM, D&S + Glauert root (20 rev) | 0.9-1 | 15 | 6.86 | 1.1838 | 0.0981 | +1.13 | 1.133 | 1.467 | +0.64 | 1.063 | 1.273 |
| ALM, D&S + Glauert root (20 rev) | 0.3-0.9 | 91 | 7.33 | 1.2849 | 0.1806 | +0.39 | 1.036 | 1.095 | +0.14 | 1.011 | 1.035 |
| ASM, D&S + Glauert root (20 rev) | 0.1-0.3 | 31 | 15.63 | 1.4608 | 0.5233 | +1.47 | 1.024 | 1.091 | +1.07 | 0.940 | 0.926 |
| ASM, D&S + Glauert root (20 rev) | 0.3-0.5 | 30 | 7.75 | 1.4015 | 0.2747 | +0.59 | 1.050 | 1.115 | +0.11 | 1.011 | 1.028 |
| ASM, D&S + Glauert root (20 rev) | 0.5-0.7 | 30 | 7.32 | 1.2680 | 0.1709 | +0.71 | 1.068 | 1.198 | +0.43 | 1.039 | 1.124 |
| ASM, D&S + Glauert root (20 rev) | 0.7-0.9 | 31 | 7.84 | 1.2893 | 0.1328 | +0.81 | 1.074 | 1.258 | +0.80 | 1.069 | 1.274 |
| ASM, D&S + Glauert root (20 rev) | 0.9-1 | 15 | 7.04 | 1.2029 | 0.1034 | +1.31 | 1.151 | 1.547 | +0.82 | 1.080 | 1.343 |
| ASM, D&S + Glauert root (20 rev) | 0.3-0.9 | 91 | 7.64 | 1.3193 | 0.1921 | +0.71 | 1.063 | 1.166 | +0.45 | 1.038 | 1.101 |
| M3 snappy L2 (dt arm) | 0.1-0.3 | 31 | 15.41 | 1.1071 | 0.3515 | +1.25 | 0.776 | 0.733 | +0.85 | 0.712 | 0.622 |
| M3 snappy L2 (dt arm) | 0.3-0.5 | 30 | 7.64 | 1.3675 | 0.2649 | +0.47 | 1.025 | 1.075 | -0.00 | 0.986 | 0.991 |
| M3 snappy L2 (dt arm) | 0.5-0.7 | 30 | 6.95 | 1.2262 | 0.1572 | +0.35 | 1.033 | 1.102 | +0.06 | 1.005 | 1.034 |
| M3 snappy L2 (dt arm) | 0.7-0.9 | 31 | 7.50 | 1.2225 | 0.1184 | +0.46 | 1.018 | 1.122 | +0.46 | 1.014 | 1.136 |
| M3 snappy L2 (dt arm) | 0.9-1 | 15 | 7.64 | 0.8315 | 0.0761 | +1.92 | 0.795 | 1.139 | +1.43 | 0.747 | 0.988 |
| M3 snappy L2 (dt arm) | 0.3-0.9 | 91 | 7.36 | 1.2715 | 0.1795 | +0.43 | 1.025 | 1.089 | +0.17 | 1.000 | 1.028 |
| L2 ASM, Glauert | 0.1-0.3 | 31 | 16.36 | 1.1005 | 0.3514 | +2.20 | 0.771 | 0.733 | +1.80 | 0.708 | 0.622 |
| L2 ASM, Glauert | 0.3-0.5 | 30 | 7.79 | 1.3849 | 0.2719 | +0.63 | 1.038 | 1.104 | +0.15 | 0.999 | 1.017 |
| L2 ASM, Glauert | 0.5-0.7 | 30 | 7.31 | 1.2656 | 0.1702 | +0.70 | 1.066 | 1.193 | +0.41 | 1.037 | 1.119 |
| L2 ASM, Glauert | 0.7-0.9 | 31 | 7.89 | 1.2568 | 0.1305 | +0.86 | 1.047 | 1.236 | +0.86 | 1.042 | 1.252 |
| L2 ASM, Glauert | 0.9-1 | 15 | 7.82 | 0.8351 | 0.0790 | +2.09 | 0.799 | 1.181 | +1.61 | 0.750 | 1.025 |
| L2 ASM, Glauert | 0.3-0.9 | 91 | 7.67 | 1.3019 | 0.1902 | +0.73 | 1.049 | 1.154 | +0.48 | 1.024 | 1.090 |

*Source: `figures/iea/spanwise_bands.csv`.*
<!-- END table:spanwise_bands -->

![Band ratios of the D&S ALM and ASM arms to CCBlade and OLAF](figures/iea/fig10_band_ratios.png)

Station-wise agreement on 0.3 <= r/R <= 0.9 (reference interpolated onto the run stations):

<!-- BEGIN table:spanwise_stats -->
**Station-wise agreement on 0.3 <= r/R <= 0.9 (reference interpolated onto the run stations; relative difference 100 (run - ref)/ref)**

| run | reference | quantity | stations | mean [%] | RMS [%] | max |dev| [%] | r/R at max | mean alpha diff [deg] |
|---|---|---|---|---|---|---|---|---|
| ALM, D&S + Glauert root (20 rev) | CCBlade BEM | alpha [deg] | 91 | +5.7 | 5.7 | 7.1 | 0.385 | +0.393 |
| ALM, D&S + Glauert root (20 rev) | CCBlade BEM | c_n | 91 | +3.7 | 3.8 | 5.0 | 0.326 |  |
| ALM, D&S + Glauert root (20 rev) | CCBlade BEM | c_t | 91 | +11.4 | 11.6 | 14.9 | 0.826 |  |
| ALM, D&S + Glauert root (20 rev) | OLAF (15 rev) | alpha [deg] | 91 | +2.1 | 3.6 | 8.9 | 0.899 | +0.149 |
| ALM, D&S + Glauert root (20 rev) | OLAF (15 rev) | c_n | 91 | +1.4 | 2.2 | 5.4 | 0.899 |  |
| ALM, D&S + Glauert root (20 rev) | OLAF (15 rev) | c_t | 91 | +7.5 | 10.5 | 24.9 | 0.899 |  |
| ASM, D&S + Glauert root (20 rev) | CCBlade BEM | alpha [deg] | 91 | +10.3 | 10.4 | 13.1 | 0.701 | +0.709 |
| ASM, D&S + Glauert root (20 rev) | CCBlade BEM | c_n | 91 | +6.5 | 6.6 | 8.4 | 0.728 |  |
| ASM, D&S + Glauert root (20 rev) | CCBlade BEM | c_t | 91 | +20.1 | 20.9 | 28.9 | 0.826 |  |
| ASM, D&S + Glauert root (20 rev) | OLAF (15 rev) | alpha [deg] | 91 | +6.6 | 7.9 | 14.0 | 0.879 | +0.465 |
| ASM, D&S + Glauert root (20 rev) | OLAF (15 rev) | c_n | 91 | +4.2 | 4.9 | 8.5 | 0.879 |  |
| ASM, D&S + Glauert root (20 rev) | OLAF (15 rev) | c_t | 91 | +16.0 | 19.6 | 37.6 | 0.879 |  |
| M3 snappy L2 (dt arm) | CCBlade BEM | alpha [deg] | 91 | +6.2 | 6.3 | 10.5 | 0.306 | +0.431 |
| M3 snappy L2 (dt arm) | CCBlade BEM | c_n | 91 | +2.7 | 3.1 | 4.8 | 0.517 |  |
| M3 snappy L2 (dt arm) | CCBlade BEM | c_t | 91 | +10.8 | 11.0 | 14.7 | 0.820 |  |
| M3 snappy L2 (dt arm) | OLAF (15 rev) | alpha [deg] | 91 | +2.7 | 4.4 | 12.8 | 0.899 | +0.187 |
| M3 snappy L2 (dt arm) | OLAF (15 rev) | c_n | 91 | +0.4 | 1.5 | 3.8 | 0.313 |  |
| M3 snappy L2 (dt arm) | OLAF (15 rev) | c_t | 91 | +7.0 | 9.9 | 20.9 | 0.873 |  |
| L2 ASM, Glauert | CCBlade BEM | alpha [deg] | 91 | +10.6 | 10.7 | 13.1 | 0.899 | +0.734 |
| L2 ASM, Glauert | CCBlade BEM | c_n | 91 | +5.2 | 5.6 | 7.8 | 0.728 |  |
| L2 ASM, Glauert | CCBlade BEM | c_t | 91 | +18.8 | 19.7 | 27.2 | 0.814 |  |
| L2 ASM, Glauert | OLAF (15 rev) | alpha [deg] | 91 | +7.0 | 8.3 | 17.0 | 0.899 | +0.491 |
| L2 ASM, Glauert | OLAF (15 rev) | c_n | 91 | +2.8 | 3.7 | 5.7 | 0.787 |  |
| L2 ASM, Glauert | OLAF (15 rev) | c_t | 91 | +14.8 | 18.1 | 32.1 | 0.840 |  |

*Source: `figures/iea/spanwise_stats.csv`.*
<!-- END table:spanwise_stats -->

For the D&S ALM against the converged OLAF the pooled band 0.3-0.9 gives: alpha <!-- BEGIN value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f -->+0.15<!-- END value:spanwise_stats/t19_alm/olaf/alpha [deg]/mean_diff|+.2f --> deg (mean difference), c_n mean <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f -->+1.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/mean_pct|+.1f --> % (RMS <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/rms_pct|.1f -->2.2<!-- END value:spanwise_stats/t19_alm/olaf/c_n/rms_pct|.1f --> %, max <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/max_abs_pct|.1f -->5.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/max_abs_pct|.1f --> % at r/R <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/r_at_max|.3f -->0.899<!-- END value:spanwise_stats/t19_alm/olaf/c_n/r_at_max|.3f -->), c_t mean <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/mean_pct|+.1f -->+7.5<!-- END value:spanwise_stats/t19_alm/olaf/c_t/mean_pct|+.1f --> % (RMS <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/rms_pct|.1f -->10.5<!-- END value:spanwise_stats/t19_alm/olaf/c_t/rms_pct|.1f --> %, max <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/max_abs_pct|.1f -->24.9<!-- END value:spanwise_stats/t19_alm/olaf/c_t/max_abs_pct|.1f --> % at r/R <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_t/r_at_max|.3f -->0.899<!-- END value:spanwise_stats/t19_alm/olaf/c_t/r_at_max|.3f -->). Against CCBlade the same quantities are alpha <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/alpha [deg]/mean_diff|+.2f -->+0.39<!-- END value:spanwise_stats/t19_alm/ccblade/alpha [deg]/mean_diff|+.2f --> deg, c_n <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/c_n/mean_pct|+.1f -->+3.7<!-- END value:spanwise_stats/t19_alm/ccblade/c_n/mean_pct|+.1f --> % and c_t <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/c_t/mean_pct|+.1f -->+11.4<!-- END value:spanwise_stats/t19_alm/ccblade/c_t/mean_pct|+.1f --> %. The pre-registered spanwise bound (c_n within +-10 % of OLAF per band r/R 0.3-0.5, 0.5-0.7, 0.7-0.9) is met by both arms; the tip band 0.9-1.0 is reported, not an acceptance criterion.

The tangential force grows relative to both references with radius (c_t / OLAF: <!-- BEGIN value:spanwise_bands/t19_alm/0.3-0.5/olaf/ct_ratio|.3f -->0.998<!-- END value:spanwise_bands/t19_alm/0.3-0.5/olaf/ct_ratio|.3f -->, <!-- BEGIN value:spanwise_bands/t19_alm/0.5-0.7/olaf/ct_ratio|.3f -->1.036<!-- END value:spanwise_bands/t19_alm/0.5-0.7/olaf/ct_ratio|.3f -->, <!-- BEGIN value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f -->1.144<!-- END value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f -->, <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f -->1.273<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f --> for the four outer bands) while c_n and alpha stay within a few percent and a few tenths of a degree: the excess is in the force component that makes torque, not in the load level.

### ASM over ALM

<!-- BEGIN table:asm_vs_alm_bands -->
**ASM over ALM by r/R band (compare_spanwise.compare_profiles; alpha difference B - A, c_n and c_t ratios B / A)**

| pair | band r/R | stations | alpha ALM [deg] | alpha ASM [deg] | d alpha [deg] | c_n ASM/ALM | c_t ASM/ALM |
|---|---|---|---|---|---|---|---|
| D&S + Glauert root | 0.1-0.3 | 31 | 14.87 | 15.63 | +0.76 | 0.990 | 0.990 |
| D&S + Glauert root | 0.3-0.5 | 30 | 7.59 | 7.75 | +0.17 | 1.014 | 1.029 |
| D&S + Glauert root | 0.5-0.7 | 30 | 6.96 | 7.32 | +0.36 | 1.033 | 1.084 |
| D&S + Glauert root | 0.7-0.9 | 31 | 7.43 | 7.84 | +0.42 | 1.035 | 1.113 |
| D&S + Glauert root | 0.9-1 | 15 | 6.86 | 7.04 | +0.18 | 1.016 | 1.055 |
| D&S + Glauert root | 0.1-1 | 137 | 8.98 | 9.38 | +0.40 | 1.016 | 1.028 |
| Glauert tip + root | 0.1-0.3 | 31 | 15.41 | 16.36 | +0.95 | 0.994 | 1.000 |
| Glauert tip + root | 0.3-0.5 | 30 | 7.64 | 7.79 | +0.16 | 1.013 | 1.027 |
| Glauert tip + root | 0.5-0.7 | 30 | 6.95 | 7.31 | +0.35 | 1.032 | 1.083 |
| Glauert tip + root | 0.7-0.9 | 31 | 7.50 | 7.89 | +0.40 | 1.028 | 1.102 |
| Glauert tip + root | 0.9-1 | 15 | 7.64 | 7.82 | +0.18 | 1.004 | 1.037 |
| Glauert tip + root | 0.1-1 | 137 | 9.22 | 9.65 | +0.44 | 1.016 | 1.036 |

*Source: `figures/iea/asm_vs_alm_bands.csv`.*
<!-- END table:asm_vs_alm_bands -->

The surface sees a higher local angle of attack than the line (+0.16 to +0.95 deg by band, +0.40 to +0.44 deg pooled) and the load follows through the polar, which is the mechanism recorded in `odd/tasks/iea15mw-asm-l2-validation.md` (finite-chord effect; the chord at the outer stations is only about 2.7 cells, `odd/tasks/validation-model-definition.md`). With the same polars and the same sampling kernel, the ASM therefore does not converge to the ALM at this resolution, and the ASM does not improve the agreement with the references.

### Where the power excess lies

Integrating `3 Ft r dr Omega` along the blade and splitting by band (OLAF from its own node forces):

<!-- BEGIN table:torque_distribution -->
**Power coefficient contribution per r/R band (integral of 3 Ft r dr x Omega / (0.5 rho A V^3)); OLAF uses its AeroDyn node forces rotated into the rotor plane, trapezoid rule**

| run | integrated cp | band 0-0.3 | band 0.3-0.5 | band 0.5-0.7 | band 0.7-0.9 | band 0.9-1 |
|---|---|---|---|---|---|---|
| ALM, D&S + Glauert root (20 rev) | 0.5614 | 0.0404 | 0.0956 | 0.1426 | 0.1954 | 0.0875 |
| ASM, D&S + Glauert root (20 rev) | 0.6043 | 0.0398 | 0.0985 | 0.1550 | 0.2183 | 0.0927 |
| M3 snappy L2 (dt arm) | 0.5345 | 0.0325 | 0.0950 | 0.1423 | 0.1940 | 0.0707 |
| L2 ASM, Glauert | 0.5723 | 0.0323 | 0.0977 | 0.1545 | 0.2142 | 0.0735 |
| OLAF (force-integrated) | 0.5063 | 0.0401 | 0.0954 | 0.1383 | 0.1652 | 0.0673 |

*Source: `figures/iea/torque_distribution.csv`.*
<!-- END table:torque_distribution -->

<!-- BEGIN table:torque_excess -->
**Power-coefficient excess over the force-integrated OLAF profile by band (run minus OLAF); last column = share of the total excess lying at r/R >= 0.7**

| run | total excess | band 0-0.3 | band 0.3-0.5 | band 0.5-0.7 | band 0.7-0.9 | band 0.9-1 | share at r/R >= 0.7 [%] |
|---|---|---|---|---|---|---|---|
| ALM, D&S + Glauert root (20 rev) | +0.0551 | +0.0003 | +0.0002 | +0.0043 | +0.0302 | +0.0202 | 91 |
| ASM, D&S + Glauert root (20 rev) | +0.0980 | -0.0003 | +0.0032 | +0.0167 | +0.0530 | +0.0254 | 80 |
| M3 snappy L2 (dt arm) | +0.0282 | -0.0076 | -0.0003 | +0.0040 | +0.0288 | +0.0034 | 114 |
| L2 ASM, Glauert | +0.0660 | -0.0078 | +0.0023 | +0.0162 | +0.0490 | +0.0063 | 84 |

*Source: `figures/iea/torque_excess.csv`.*
<!-- END table:torque_excess -->

![Torque per unit span and cumulative power coefficient](figures/iea/fig11_torque_distribution.png)

For the D&S ALM <!-- BEGIN value:torque_excess/t19_alm/outboard_share_pct|.0f -->91<!-- END value:torque_excess/t19_alm/outboard_share_pct|.0f --> % of the excess over the force-integrated OLAF profile lies at r/R >= 0.7 (total excess <!-- BEGIN value:torque_excess/t19_alm/total|+.4f -->+0.0551<!-- END value:torque_excess/t19_alm/total|+.4f --> in cp); inboard of r/R = 0.5 the two agree to within 0.001 in cp. The Glauert-tip arm shows the same outboard excess in 0.7-0.9 (<!-- BEGIN value:torque_excess/m3/bands/0.7-0.9|+.3f -->+0.029<!-- END value:torque_excess/m3/bands/0.7-0.9|+.3f -->) with a small tip-band excess (<!-- BEGIN value:torque_excess/m3/bands/0.9-1|+.3f -->+0.003<!-- END value:torque_excess/m3/bands/0.9-1|+.3f -->), i.e. the tip treatment accounts for the 0.9-1.0 band, not for the 0.7-0.9 band. For IEA-15 the integrated cp of the ALM (<!-- BEGIN value:torque_distribution/t19_alm/cp_integrated|.4f -->0.5614<!-- END value:torque_distribution/t19_alm/cp_integrated|.4f -->) reproduces the module value (<!-- BEGIN value:long_runs/t19_alm/cp|.4f -->0.5637<!-- END value:long_runs/t19_alm/cp|.4f -->) to within 0.5 %.

## 3.7 IEA-22-280-RWT: state of the numerical validation

The IEA-22 case mirrors the IEA-15 case from the IEA-22 definition [Zahle2024]: R = 142 m (ElastoDyn `TipRad`, no precone projection), rated point 11.134927 m/s, 6.853997 rpm, collective pitch 4.127462 deg, no shaft tilt, tower on, mesh proportions in rotor-radius units equal to the IEA-15 L2 platform (3,357,872 cells, dt 0.021 s, 60 tower elements; `odd/tasks/iea22-case-readiness.md`). The ALM run is the L2 D&S platform (D&S tip + Glauert root), 23 complete revolutions. The references are OpenFAST double precision: BEM (1 revolution averaged) and OLAF (converged, 2 revolutions averaged). Both references use the same tilt-free, tower-on setup as the CFD case, so no tilt allowance applies.

<!-- BEGIN table:iea22_rotor -->
**IEA-22-280-RWT rated point (11.134927 m/s, 6.853997 rpm, pitch 4.127462 deg, tilt off): ALM against the OpenFAST references (C_T and C_Q of the ALM are the module 'cd' and 'ct' columns; cp_ad / ct_ad are the OpenFAST AeroDyn normalisation)**

| case | cp | C_T | C_Q | cp_ad | C_T_ad |
|---|---|---|---|---|---|
| OpenFAST OLAF (double precision) | 0.4560 | 0.6529 | 0.04982 | 0.4639 | 0.6629 |
| OpenFAST BEM | 0.4524 | 0.6417 | 0.04943 | 0.4602 | 0.6516 |
| turbinesFoam ALM, D&S, L2 | 0.4968 | 0.6577 | 0.05427 |  |  |

*Source: `figures/iea/iea22_rotor.csv`.*
<!-- END table:iea22_rotor -->

ALM cp <!-- BEGIN value:iea22/alm/cp|.4f -->0.4968<!-- END value:iea22/alm/cp|.4f --> (drift <!-- BEGIN value:iea22/alm/drift_pct_per_rev|+.3f -->-0.022<!-- END value:iea22/alm/drift_pct_per_rev|+.3f --> % per revolution) is <!-- BEGIN value:iea22/alm_vs/olaf/cp_pct|+.1f -->+8.9<!-- END value:iea22/alm_vs/olaf/cp_pct|+.1f --> % over OLAF and <!-- BEGIN value:iea22/alm_vs/bem/cp_pct|+.1f -->+9.8<!-- END value:iea22/alm_vs/bem/cp_pct|+.1f --> % over BEM; C_T is <!-- BEGIN value:iea22/alm_vs/olaf/ct_pct|+.1f -->+0.7<!-- END value:iea22/alm_vs/olaf/ct_pct|+.1f --> % and <!-- BEGIN value:iea22/alm_vs/bem/ct_pct|+.1f -->+2.5<!-- END value:iea22/alm_vs/bem/ct_pct|+.1f --> % respectively. The spanwise comparison (committed CSVs from the IEA-22 `compare_spanwise.py`, `c_n` ratio ALM plane-normal over AeroDyn chord-normal, so about cos(theta) away from the frame-consistent ratio):

![IEA-22 ALM against OpenFAST: c_n ratio and alpha difference](figures/iea/fig12_iea22_spanwise.png)

<!-- BEGIN table:iea22_bands -->
**IEA-22 ALM against OpenFAST by r/R band (plateau revs 22-23; c_n ratio keeps the historical chord-frame definition of the committed CSV)**

| reference | band r/R | stations | d alpha [deg] | c_n ratio |
|---|---|---|---|---|
| OLAF | 0.1-0.3 | 36 | +0.44 | 0.942 |
| OLAF | 0.3-0.5 | 36 | +0.19 | 1.006 |
| OLAF | 0.5-0.8 | 54 | +0.18 | 1.016 |
| OLAF | 0.8-0.95 | 26 | +0.31 | 1.029 |
| OLAF | 0.95-1 | 9 | +0.05 | 1.006 |
| BEM | 0.1-0.3 | 36 | +0.29 | 0.925 |
| BEM | 0.3-0.5 | 36 | +0.16 | 1.003 |
| BEM | 0.5-0.8 | 54 | +0.22 | 1.025 |
| BEM | 0.8-0.95 | 26 | +0.53 | 1.063 |
| BEM | 0.95-1 | 9 | +1.35 | 1.202 |

*Source: `figures/iea/iea22_bands.csv`.*
<!-- END table:iea22_bands -->

Alpha agrees with OLAF within +0.44 deg in every band and c_n within +3 % over 0.3-0.95, with the same signature as IEA-15: since alpha and c_n agree, the cp excess is inferred to be tangential (the committed c_t ratios were not used because of the open OLAF c_t frame item in `odd/tasks/iea22-case-readiness.md`); the inboard band 0.1-0.3 is the exception (<!-- BEGIN value:iea22/bands/OLAF/0.1-0.3/cn_ratio|.3f -->0.942<!-- END value:iea22/bands/OLAF/0.1-0.3/cn_ratio|.3f -->). What IEA-22 does **not** have: an ASM run, any mesh or time-step study, and a repeat with the tip variants. The IEA-22 ALM result is a single-mesh, single-configuration state.

## 3.8 Where the differences arise, and why

Ranked by the strength of the evidence in this section.

1. **The reference itself is uncertain at the 5 % level in cp.** Reported OLAF 0.5312, shaft-torque 0.5165, force-integrated 0.5063; the reference spread across codes is 0.4618-0.5312 (15 %). Against a reference band this wide, a CFD cp inside the band is a weak validation and a cp 4-6 % above its top is not by itself a defect. The cause of the OpenFAST normalisation mismatch is not resolved (§3.3.5).
2. **Configuration differences between the references and the CFD cases** contribute a first-order effect of the references' 6 deg shaft tilt of about 1.6 % in cp (cos^3, computed by the generator), lowering the gap of the D&S ALM to OLAF from <!-- BEGIN value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f -->+6.1<!-- END value:rotor_agreement/t19_alm/olaf/cp_pct|+.1f --> % to <!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f -->+4.4<!-- END value:tilt_adjusted/t19_alm/vs_olaf_pct|+.1f --> %. The tower model, `UA_Mod 3` and tower-shadow differences are not quantified. In IEA-22, where tilt is off in both, the excess is <!-- BEGIN value:iea22/alm_vs/olaf/cp_pct|+.1f -->+8.9<!-- END value:iea22/alm_vs/olaf/cp_pct|+.1f --> %, larger than IEA-15's tilt-adjusted gap: the two rotors do not give the same excess and the reason is not identified.
3. **The excess is tangential and outboard.** Alpha and c_n agree with OLAF to a few tenths of a degree and a few percent, yet c_t is <!-- BEGIN value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f -->1.144<!-- END value:spanwise_bands/t19_alm/0.7-0.9/olaf/ct_ratio|.3f --> times OLAF in 0.7-0.9 and <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f -->1.273<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.3f --> times in 0.9-1.0. A small excess in the force inclination (inflow angle phi) at equal alpha and c_n shifts load into the tangential direction. A velocity-sampling or induction effect at the smeared line, not a polar error, is the natural suspect (the polars are the same files in all codes); this was not tested by a run here.
4. **The tip treatment accounts for the outermost band.** Glauert tip loss lowers c_n in 0.9-1.0 to <!-- BEGIN value:spanwise_bands/m3/0.9-1/olaf/cn_ratio|.2f -->0.75<!-- END value:spanwise_bands/m3/0.9-1/olaf/cn_ratio|.2f --> of OLAF (`m3` row of the band table, an over-correction); D&S restores it to <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/cn_ratio|.2f -->1.06<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/cn_ratio|.2f --> and puts the tip c_t at <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.2f -->1.27<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.2f --> of OLAF. The repository note of the P0.4 gate records the D&S effect as localised at r/R > 0.95 (Fn x1.68, Ft x1.50 against the Glauert control; `odd/tasks/validation-master-plan.md`). The v1.4 near-tip virtual-camber correction [Trigaux2024], designed to lower exactly this tip over-load (it takes the Phase VI tip c_n error from +26.2 % to +7.9 %, `odd/tasks/validation-model-definition-v1-4-record.md`), was not run on the IEA rotor. Such a run is the most direct test of whether the tip band closes; note that OLAF has no near-tip correction, so for a pure implementation check the IEA-22 note requires the correction to stay off (`odd/tasks/iea22-case-readiness.md`, L8).
5. **ASM over ALM.** +7 % in power is a finite-chord resolution effect of the surface kernel on a mesh where the chord is only a few cells (on Phase VI the pair agrees within 0.1 % in power). The evidence here points to a resolution limit of this mesh rather than an error of the formulation (a finer-mesh ASM run was not made), and it means the ASM adds no agreement with the references at this resolution.
6. **Shared inputs.** OpenFAST BEM, OLAF, CCBlade and the CFD all take the same polars. Agreement therefore verifies the implementation chain (geometry, force projection, induction), not the polar physics; the root polar (`cl = 0` over the circular sections) and the nominal Reynolds number of the tables are open and shared.
7. **Small effects measured.** Rotational augmentation with unit coefficients: <!-- BEGIN value:pairs/ra_over_m3/cp_pct|+.2f -->+0.74<!-- END value:pairs/ra_over_m3/cp_pct|+.2f --> % cp (mostly root). Nacelle: <!-- BEGIN value:pairs/nac_on_over_nac_off/cp_pct|+.2f -->+0.27<!-- END value:pairs/nac_on_over_nac_off/cp_pct|+.2f --> %. Time step: <!-- BEGIN value:timestep/asymptote_pct|+.2f -->-0.19<!-- END value:timestep/asymptote_pct|+.2f --> % in the asymptote. Mesh at L2: <!-- BEGIN value:mesh/fit/remainder_pct|+.2f -->+0.14<!-- END value:mesh/fit/remainder_pct|+.2f --> % remainder. All are an order of magnitude below the 6 % level difference.

## 3.9 Validity statement

For the IEA 15-240-RWT at the rated, steady, uniform, aligned, attached-flow operating point (V = 10.659 m/s, 7.518 rpm, pitch 0), on the L2 mesh with 20 revolutions:

- **Supported.** (a) The numerics are converged to the level of the findings: time step to about 0.2-0.4 %, mesh remainder at L2 about 0.1 %, iterative drift -0.07 % per revolution at revolution 20 (-0.08 to -0.10 % as the mean of the last four). (b) The rotor thrust coefficient is inside the numerical-reference spread. (c) The spanwise angle of attack and the normal load of the ALM agree with the converged OLAF free-wake to within 0.4 deg and 3.5 % as band means on r/R 0.3-0.9 (station-wise RMS <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/rms_pct|.1f -->2.2<!-- END value:spanwise_stats/t19_alm/olaf/c_n/rms_pct|.1f --> % in c_n, maximum <!-- BEGIN value:spanwise_stats/t19_alm/olaf/c_n/max_abs_pct|.1f -->5.4<!-- END value:spanwise_stats/t19_alm/olaf/c_n/max_abs_pct|.1f --> %), and with CCBlade to <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/alpha [deg]/mean_diff|+.2f -->+0.39<!-- END value:spanwise_stats/t19_alm/ccblade/alpha [deg]/mean_diff|+.2f --> deg and <!-- BEGIN value:spanwise_stats/t19_alm/ccblade/c_n/mean_pct|+.1f -->+3.7<!-- END value:spanwise_stats/t19_alm/ccblade/c_n/mean_pct|+.1f --> %. (d) The same signature appears on the IEA-22 rotor (alpha within +0.44 deg, c_n within 3 % of OLAF over 0.3-0.95).
- **Not supported.** (a) The power coefficient is **not** inside the reference band: +<!-- BEGIN value:rotor_agreement/t19_alm/olaf/cp_pct|.1f -->6.1<!-- END value:rotor_agreement/t19_alm/olaf/cp_pct|.1f --> % over reported OLAF (+<!-- BEGIN value:tilt_adjusted/t19_alm/vs_olaf_pct|.1f -->4.4<!-- END value:tilt_adjusted/t19_alm/vs_olaf_pct|.1f --> % tilt-adjusted, +<!-- BEGIN value:rotor_agreement/t19_alm/olaf_int/cp_pct|.1f -->11.3<!-- END value:rotor_agreement/t19_alm/olaf_int/cp_pct|.1f --> % over the force-integrated OLAF), and the provisional IEA band [0.476, 0.546] of the Model Definition (`odd/tasks/validation-model-definition.md`) is exceeded by the v1.3-type arm; only the previous-library Glauert-tip arms (`m3` <!-- BEGIN value:long_runs/m3/cp|.4f -->0.5365<!-- END value:long_runs/m3/cp|.4f -->, `ra` <!-- BEGIN value:long_runs/ra/cp|.4f -->0.5405<!-- END value:long_runs/ra/cp|.4f -->) are inside it, the current-library Glauert control (<!-- BEGIN value:long_runs/ctrl/cp|.4f -->0.5461<!-- END value:long_runs/ctrl/cp|.4f -->) is on its edge. (b) The ASM-over-ALM bound of 3 % is exceeded (+7 %). (c) The tip band c_t is <!-- BEGIN value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.2f -->1.27<!-- END value:spanwise_bands/t19_alm/0.9-1/olaf/ct_ratio|.2f --> of OLAF.
- **Not tested.** Off-rated speeds, shear, turbulence, yaw and tilt, stalled operation, tower-induced torque ripple against a reference, the v1.4 near-tip correction on the IEA rotor, any mesh finer than L2, and a time-step study on IEA-22.

Reading: turbinesFoam ALM is a valid *thrust and normal-load* solver for an IEA-class rotor at rated attached flow, and a power solver within +4 to +6 % of OLAF, with a known and localised (outboard tangential) over-prediction and an unresolved 5 % uncertainty in the OLAF reference itself. It is not a validated power solver to better than that on the numerical references alone.

## 3.10 Open items and publication gaps

1. Re-import the `olaf-fvw` block from `reference/olaf-15rev/` and re-run every campaign comparison that used it.
2. Resolve the OpenFAST normalisation (RtFldCp/RtFldCt against shaft loads) and re-run OLAF without tilt and tower to give a like-for-like reference; this would turn §3.8 item 2 from an estimate into a measurement.
3. Run the v1.4 near-tip correction on the IEA rotor (ALM, then ASM) and compare the tip band with OLAF.
4. A finer mesh (L3) with its own dt/2 check, and an IEA-22 mesh and time-step study.
5. Reconcile the sampling definition (ring of 3.3 m radius, 16 points, as rendered in the IEA runs) with the point sampling recorded in the Model Definition text.
6. Publication angle: independent ALM/ASM on two IEA rotors with a documented normalisation of the OpenFAST references, an explicit ASM resolution limit (chord in cells) and the outboard tangential excess; none of these is in the literature cited here.

### References used

- **[Gaertner2020]** E. Gaertner et al., "Definition of the IEA 15-Megawatt Offshore Reference Wind Turbine", NREL/TP-5000-75698 (2020). DOI 10.2172/1603478. (`REFERENCES.md`)
- **[Zahle2024]** F. Zahle, A. Barlas, K. Lonbaek, P. Bortolotti, D. Zalkind, L. Wang, C. Labuschagne, L. Sethuraman, G. Barter, "Definition of the IEA Wind 22-Megawatt Offshore Reference Wind Turbine", DTU Wind Energy Report (2024). DOI 10.11581/dtu.00000317. (`REFERENCES.md`)
- **[Shaler2020]** K. Shaler, E. Branlard, A. Platt, "OLAF User's Guide and Theory Manual", NREL/TP-5000-75959 (2020). (`REFERENCES.md`)
- **[OpenFAST-AeroDyn-docs]** OpenFAST documentation, AeroDyn user guide (`refs/openfast/docs/source/user/aerodyn/{input,introduction,modeling}.rst`: Prandtl tip and hub loss switches, BEM options).
- **[OpenFAST-OLAF-docs]** OpenFAST documentation, OLAF theory (`refs/openfast/docs/source/user/aerodyn-olaf/OLAFTheory.rst`: lifting-line blade, vortex lattice and wake panels, regularisation).
- **[Ning2013]** S. A. Ning, "A simple solution method for the blade element momentum equations with guaranteed convergence", *Wind Energy* (2013), DOI 10.1002/we.1636 (`turbinesFoam/articles/ning2013.pdf`; that CCBlade implements this method is the author's description in the repository recipe, not checked in the paper text).
- **[DagSorensen2020]** K. O. Dag, J. N. Sorensen, "A new tip correction for actuator line computations", *Wind Energy* 23(2):148-160 (2020). DOI 10.1002/we.2419. (`REFERENCES.md`)
- **[GlauertPrandtl]** Prandtl-type tip and hub loss factor used as `endEffectsModel Glauert`; primary source not identified (`REFERENCES.md`).
- **[DuSelig1998]** Z. Du, M. S. Selig, "A 3-D stall-delay model for horizontal axis wind turbine performance prediction", AIAA-98-0021 (1998). DOI 10.2514/6.1998-21. (`REFERENCES.md`)
- **[Trigaux2024]** F. Trigaux, T. Villeneuve, G. Dumas, G. Winckelmans, "Near-tip correction functions for the actuator line method to improve the predicted lift and drag distributions", *J. Fluid Mech.* 989, A1 (2024). DOI 10.1017/jfm.2024.461. (`REFERENCES.md`)
- **[YangSotiropoulos2018]** X. Yang, F. Sotiropoulos, "A new class of actuator surface models for wind turbines", *Wind Energy* (2018). DOI 10.1002/we.2162. (`REFERENCES.md`)
- **[Massie2019]** L. Massie, P. Ouro, T. Stoesser, Q. Luo, "An Actuator Surface Model to Simulate Vertical Axis Turbines", *Energies* 12(24):4741 (2019). DOI 10.3390/en12244741. (`REFERENCES.md`)
- **[Miroux2024]** M. Miroux, "CFD Simulation of a Large Floating Offshore Wind Turbine (FOWT): Hydrodynamic and Aerodynamic Analysis of the IEA 15MW Wind Turbine Mounted on the VolturnUS-S Floating Platform using OpenFOAM", MSc thesis, Delft University of Technology, 2024; Table 4.5 (`turbinesFoam/articles/Msc_thesis_Mathis_Miroux_final_draft.pdf`; aerodynamics with the turbinesFoam package, p. 4).
- **[Yi2026]** C. Yi, S. Fu, S. Jia, S. Yan, H. Yang, H. Zhu, "Aerodynamic modeling and wake characterization of a 15-MW offshore wind turbine: Insights from blade-resolved URANS simulations", *Applied Ocean Research* 167 (2026) 104935. DOI 10.1016/j.apor.2026.104935.
- **[deOliveira2023]** M. de Oliveira, L. S. P. da Silva, R. Puraca, B. Carmo, "CFD investigation of the IEA offshore 15 MW reference wind turbine performance in full scale: a temporal discretization analysis", OMAE2023-105084, ASME 2023 International Conference on Ocean, Offshore and Arctic Engineering, Melbourne, 11-16 June 2023 (draft version, `turbinesFoam/articles/OMAE2023_105084_*.pdf`; §4.1).
