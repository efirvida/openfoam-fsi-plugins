# `displacementFrame` against closed-form point positions

Mesh motion only (`moveDynamicMesh`, `dynamicMotionSolverFvMesh`), OpenFOAM
v2506. Annuli r = 0.5–2 (cellZone `movingZone`) and r = 2–3, uniform
displacement d on the `body` patch, ω = π/2 rad/s, 12 steps of 0.25 s (22.5° to
270°). Both frames, serial and 4 ranks.

| Variant | Mesh and motion |
| --- | --- |
| `split` | the annuli share no points (sliding interface); d = (0.03 0.02 0.01) |
| `split-small` | the same with d/10 |
| `whole` | connected mesh, no `cellZone` entry: every cell moves |
| `static` | connected mesh with the zone, ω = 0: exercises the zone-boundary pinning |

Run (SDumont, one `sequana_cpu_dev` job of about 1 min). The work directory must
not exist yet; results go to `<dir>/results/summary.txt`:

```sh
./submit.sh '/scratch/leahk/$USER/<new-dir>'
```

The library is built into `<dir>/lib`; nothing else is written outside `<dir>`.
The job exits 0 only if every step and every check succeeds.

## What is checked

Errors are maxima over points and times, divided by |d|.

- `body` patch points: R(x0 + d) for `body`, R x0 + d for `inertial`.
- Zone-boundary points: R x0 (no deformation; they rotate with the zone, and
  equal x0 in `static`). Points outside the zone: x0.
- Between the two runs, for the points that rotate:
  x_body − R x0 = R (x_inertial − R x0). This assumes both runs diffuse the same
  field. That is exact at step 1, solved on the undeformed mesh. Later the
  Laplacian is solved on meshes that differ by O(d), so the residual is only
  required to scale with d (`split-small` against `split`).
- np4 against np1, mapped with `pointProcAddressing`.
- Zone interface forced onto processor boundaries (`cut.py`, static case): the points of the
  serial run, with `PCG`/`DIC` and with `GAMG`. 2.4e-1 before the fix (job 11800150), 7.3e-15
  after (job 11800205).
- `displacementFrame bogus;` stops with a fatal IO error.
- The deprecated solver name `solidBodyDisplacementLaplacianZone`, with its
  `...Coeffs` dictionary, warns and gives the same points after one step. This
  check is not part of the 2026-12-25 results below.

## Results, 2026-12-25 (job 11800131, all 72 checks pass)

| Quantity | `body` | `inertial` |
| --- | --- | --- |
| body patch, d | 6.1e-15 | 4.2e-15 |
| body patch, d/10 | 6.1e-14 | 4.2e-14 |
| zone boundary / farfield, d | 2.7e-14 | 2.7e-14 |
| outside the zone | 0 | 0 |
| np4 − np1, d | 1.7e-14 | 1.3e-14 |

Relation between the frames: 2.7e-14 at step 1 (1.3e-13 with d/10). Over all
steps 1.41e-2 (`split`), 1.39e-3 (`split-small`, ratio 0.099), 1.06e-2
(`whole`), 0 (`static`).

## Seen on the way, independent of `displacementFrame`

`diag_parallel.sh` (job 11800132; `cells.py` compares `cellDisplacement` after
one step, np4 against np1, divided by max |cellDisplacement|):

```sh
sbatch --chdir=<dir> --output=<dir>/job-%j.out \
    <dir>/src/rotorMotion/tests/displacement-frame/diag_parallel.sh \
    <dir> <dir>/runs
```

| Case | plugin | stock `displacementLaplacian` |
| --- | --- | --- |
| `uniform` | ≤ 1.5e-15 | ≤ 1.5e-15 |
| `inverseDistance (body)`, static | 0.11 | 0.40 |
| `inverseDistance (body)`, split | 0.16 | 0.16 |

The table is from before the fixes of 2026-12-25.

- With `inverseDistance` the solve stops too early (see *Known limits* in
  `../../README.md`): at `tolerance 1e-300` np4 equals np1 to 1.3e-15, plugin and stock
  (job 11800192). This is why the case uses `uniform`.
- The interface cut (0.27 above) was a defect of `solve()`, fixed and now checked by
  `run_check.sh`.

## Not covered

Non-uniform or time-varying d, preCICE coupling, `displacementDecay`,
`frozenPointsZone`, `pointLocation`, 2D correction, AMI and overset interfaces,
restart, and `rotatingMotion` with an off-origin or non-z axis.
