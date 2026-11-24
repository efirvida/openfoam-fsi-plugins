# IEA 3.4-130-RWT case: geometry, polars, references and the four 20-revolution CFD cases

Counterpart of [`../iea22mw`](../iea22mw/README.md) and [`../iea15mw`](../iea15mw/README.md) for the 3.4 MW onshore reference
turbine (R = 64.9 m, 3 blades, hub 110 m): reproduced blade geometry, `profileData` polars, the OpenFAST AeroDyn BEM/OLAF
numerical references, and the rendered and meshed turbinesFoam cases (ALM and ASM, ring and point velocity sampling) with the
Phase VI production model definition v1.4. Sources, sha256 and every decision are in [`PROVENANCE.md`](PROVENANCE.md).
Task: `odd/tasks/validation-report.md` T15 (S10; user decisions L12, L13).

> The IEA 3.4 MW reference turbine has **no measurements** here. Every comparison is code-to-code (OpenFAST BEM/OLAF,
> CCBlade). The measurement claim for turbinesFoam rests on the NREL Phase VI case.

## Layout

```
data/source/                  copies of the read-only inputs (windIO yaml, AeroDyn/ElastoDyn files, 30 polars, CCBlade table)
tools/blade_geometry.py       decode + emit the geometry table; WindIO readers (30 stations)
tools/generate_case.py        the IEA-15 renderer bound to the IEA-3.4 geometry and constants (like iea22mw)
tools/mesh_proportions.py     R-unit table IEA-15 vs IEA-3.4 mesh quantities (exit 1 if not proportional)
scripts/buildPolars.py        AirfoilInfo -> profileData converter, with --check
scripts/build_openfast_templates.py, openfast_iea34.py, rated_table_check.py, import_olaf_reference.py, ccblade_rated_row.py
scripts/render_runs_v14.sh    render (and, with MESH=1, mesh) the four cases under runs-v14/
scripts/slurm/v14-20rev.slurm CFD run (96 ranks), scripts/slurm/olaf-dp.slurm OLAF reference (1 task)
scripts/submit_iea34.sh       prints (default) or submits the five jobs
data/iea34mw_blade.csv        committed geometry table (30 stations)
data/polars/polar_NN.dat      committed profileData polars (NN = 00..29, BlAFID = NN + 1)
data/openfast-v5-templates/   OpenFAST v5.0.0 inputs (generated, see its README)
analysis/                     bem-rated-metrics.json, spanwise-references.csv (openfast-bem block), ccblade-rated.json
openfast/README.md            OpenFAST reference workflow and results
runs-v14/                     (git-ignored) the rendered and meshed cases
```

Rebuild and verify (use `python -I`; `data/source` is untrusted data):

```sh
python -I turbinesFoam/validation/iea34mw/tools/blade_geometry.py [--check]
python -I turbinesFoam/validation/iea34mw/scripts/buildPolars.py [--check]
python -I turbinesFoam/validation/iea34mw/scripts/build_openfast_templates.py [--check]
python -I turbinesFoam/validation/iea34mw/tools/mesh_proportions.py
python -m pytest turbinesFoam/tests/iea34mw -q
```

## Rated point

V = 9.812675 m/s, 11.558109 rpm, collective pitch 0 deg, TSR 8.0063 (design TSR): the first row of the published CCBlade
table (`performance_ccblade.dat`) at the rated electrical power of 3.37 MW, taken as one consistent row (wind speed, rotor
speed, pitch). R = 64.90852 m = ElastoDyn `TipRad` (along the blade, not projected). **Shaft tilt 0** (rotor axis horizontal,
as the IEA-22 case and as the OpenFAST references: `ShftTilt 0`, `OverHang -5`, `Twr2Shft 2`, hub 110 m); **precone 3 deg kept**
(`coneAngle -3`); tower on (windIO tower, Cd 0.5, 70 ALM elements); nacelle and hub bodies off. Justification in PROVENANCE.

Published CCBlade performance at the point (`analysis/ccblade-rated.json`; the file's normalisation uses R = 64.7801 m, 0.2 % below
this package, so the package-area values are also given):

| | Cp | Ct | Cq | P_aero [MW] | T [kN] | Q [MN m] | M_flap root [MN m] |
|---|---|---|---|---|---|---|---|
| published | 0.47157 | 0.80676 | 0.05902 | 3.5979 | 627.28 | 2.9725 | 9.029 |
| on `pi R^2` (R = 64.9085) | 0.46970 | 0.80357 | 0.05867 | | | | |

OpenFAST AeroDyn BEM at the same point (`analysis/bem-rated-metrics.json`, 2 s): **Cp 0.48242, Ct 0.81207** (+2.7 % / +1.1 %
against CCBlade on the package area; see [`openfast/README.md`](openfast/README.md) for the table check and the sensitivities).

## Model of the four CFD cases (L13)

All four: Dag & Sorensen tip correction (Glauert tip off), Glauert root (`rootEffects on`), F_Cl near-tip correction
(`--near-tip-correction on`, Trigaux et al. 2024, Table C, 3D, sigma = c/4), force kernel width by the default eps rule
(`meshFactor 1`, with the ALM floor c/4), polars with the drag Re rescaling (`liftReCorrExp 0`, header Re 6e6), no dynamic
stall, no rotational augmentation, tower as in the 15/22 MW runs, 20 revolutions from a fresh start, pimpleFoam with kOmegaSST.

| case (`runs-v14/`) | element | velocity sampling |
|---|---|---|
| `20rev-alm-ring` | actuatorLineElement | 16 points on a ring of 3.3 eps |
| `20rev-asm-ring` | actuatorSurfaceElement (5 chordwise strips) | 16 points on a ring of 3.3 eps |
| `20rev-alm-point` | actuatorLineElement | point sampling (radius 0), the Phase VI production setting |
| `20rev-asm-point` | actuatorSurfaceElement (5 chordwise strips) | point sampling (radius 0) |

The pairs differ in the two sampling keys only (tested). Render (and mesh, ~3 min per case on one core) with
`MESH=1 bash scripts/render_runs_v14.sh` after loading OpenFOAM (AGENTS.md "Building on SDumont"); an existing case is never overwritten.

### Mesh and time step (same R-proportional rule as 15/22 MW)

Domain 3 / 7 / 3 D (upstream / downstream / lateral) = 6 / 14 / 6 R; base cell D/32 = R/16 (4.06 m); castellated disk cell R/64
(snappy level 2, 1.014 m); near-ground cell, snappy disk/wake/tower extents and the tower-box lateral half-width are the IEA-15
values in units of R (`tools/mesh_proportions.py`, max relative difference 2e-9). Two documented exceptions, both because the
real hub is higher in R units (110 m = 1.69 R against 1.24 R of the IEA-15): the hub height itself, and the tower refinement box,
whose floor sits 20 m x R34/R15 = 10.8 m below the real ground (scaling the IEA-15 floor with R would stop it 18 m above the ground
and leave the lower tower on the coarse base cells). Results:

| | |
|---|---|
| Background cells (blockMesh) / after snappyHexMesh | 2,822,400 / **3,853,584** (checkMesh: Mesh OK, max skewness 0.34), 40.1 k per rank |
| deltaT (0.95 of the finest cell per tip step, generator rule, `--dt-factor 1`) | **0.0122 s** (tip speed 78.57 m/s) |
| Revolution period / steps per revolution | 5.19116 s / **425.5** |
| 20 revolutions | endTime 103.823 s = **8510 steps**, one write per revolution (keep 2) |
| Decomposition | 96 ranks, `simple (4 6 4)` (the frozen L2 platform of the IEA-15 reference) |
| Sampling ring | 3.3 eps; the projection width eps = 2 h_cell (2.03 m in the disk) against a tip chord of 0.2 m |

Preflight (login node, serial, ALM ring case): 4 steps ran with the production library `lib-m20-c542af8` (the near-tip model
loaded on the three blades, Courant max 0.13). Not a result.

### Differences from the Phase VI production run (L13, both stated in the report)

1. **Time step**: the IEA rule (tip moves 0.95 of a cell per step, 0.0122 s) instead of the Phase VI 1 ms (ratio of the two
   would cost about 8x here).
2. Tower as in the 15/22 MW runs (ALM tower with the windIO profile), which the Phase VI cases do not have.
3. The mesh is the graded snappy platform of the IEA-15 reference (level 2), not the Phase VI structured mesh.
4. 5 chordwise strips for the ASM cases, as the IEA-15 ASM reference.
5. Polars: header Re 6e6 and the 30-polar per-node table of the source (Phase VI uses the measured S809 table).

## Slurm sizing and submission (do not submit from here; the parent submits)

```sh
cd turbinesFoam/validation/iea34mw
sh scripts/submit_iea34.sh            # dry run: prints the five sbatch lines
sh scripts/submit_iea34.sh --apply    # submits (refuses a decomposed case / an existing OLAF directory)
IEA34_PKG_DIR=<dir> sh scripts/submit_iea34.sh   # optional: use <dir> as the package root (tests use a scratch dir)
```

The CFD job is `scripts/slurm/v14-20rev.slurm` (96 ranks, `--ntasks` only, `--no-requeue`, production library
`lib-m20-c542af8` with a `TrigauxVirtualCamber` guard, the MPI options of the production runner). Wall time, from the
IEA-15 v14 ASM job running on the same platform (3.45 M cells, 35.9 k per rank, 4.9 s/step measured over its first 1400 steps)
scaled by cells per rank (+11.7 %): about 5.5 s/step x 8510 steps = **13 h expected, 24 h requested**. The OLAF job is one task, 1.1-1.4 h expected, 4 h requested
(see `openfast/README.md`). Partitions are balanced between `sequana_cpu` and `sequana_cpu_bigmem` (per-partition limit 4 jobs).

## Not included (compared with `../iea22mw`)

`geometry/` + `tools/make_blade_stl.py` (ASM+mesh surface; out of scope, report decision L5) and `data/airfoil-cp/`,
`scripts/compare_spanwise.py` and `platform_derive.py` (the multi-geometry comparison is done by `iea15mw/scripts/report_iea.py`, T17).
