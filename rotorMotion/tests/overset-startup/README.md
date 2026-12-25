# Overset start-up: stock `dynamicOversetFvMesh` against `rotorOversetFvMesh`

Both runs use `motionSolver rotorMotion` on the stock
tutorial `incompressible/overPimpleDyMFoam/rotatingSquare` (OpenFOAM v2506),
with the moving component mesh as cellZone `movingZone`. In the run names,
`wrapper` is `rotorOversetFvMesh`. One extra step (`results/old-names.txt`) uses
the deprecated mesh and solver names and requires both warnings.

Run (SDumont, one `sequana_cpu_dev` job of about 5 min). The work directory
must not exist yet; results go to `<dir>/results/summary.txt`:

```sh
./submit.sh '/scratch/leahk/$USER/<new-dir>'
```

The library is built into `<dir>/lib`; nothing else is written outside `<dir>`.

| File | Role |
| --- | --- |
| `case/` | the adapted tutorial; `@...@` entries are filled per variant |
| `run_comparison.sh` | job: build, run all variants, compare |
| `compare.py` | status, first error, stencil counts, differences between a and b |
| `diagnose.sh` | unmodified tutorial only, per stencil method and under valgrind |

`same_classes.py` requires identical points, `cellDisplacement`, U and p from the two mesh
classes (`results/same-classes.txt`). The job exits non-zero if it fails, if the old names
fail, or if a run not listed below exits non-zero.

Expected non-zero exits in `results/status.tsv` (job 11800208, 2026-12-25):

- `control-tutorial` and `*-inverseDistance`: segfault or abort. The installed
  `inverseDistanceCellCellStencil.C:2493` calls `count(3, cellTypes_)` while the
  cell types go up to 4, which overruns the heap. This is why the case uses
  `cellVolumeWeight`.
- `*-deformed-np4-gamg`: the flow solver (`PBiCGStab` on a scalar) diverges at
  step 12. The job requires only that it gets past step 5. With the motion solve
  converged (`tolerance 1e-30`) `PCG` with `DIC` or `diagonal` diverges on 4
  ranks too (job 11800192).

Before the fixes of 2026-12-25, every `*-deformed-*` run with `DIC` or `GAMG` stopped at
step 1 with a floating point exception (job 11800153).
