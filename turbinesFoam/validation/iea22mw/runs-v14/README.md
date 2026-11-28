# IEA 22-280-RWT: sampling ablation with the Model Definition v1.4 (validation report T16, S10, L13)

Four 20-revolution cases of the report's sampling ablation on the IEA-22 rotor. Model (L13): D&S tip
(Glauert tip off, Glauert root on, `--tip-correction on`), near-tip F_Cl (`--near-tip-correction on`),
default epsilon rule (2 m_f h with the ALM floor c/4, set by the generator), polars with the drag Re
rescaling (generator default), no dynamic stall, no rotational augmentation, tower on as in the existing
IEA runs. Only the blade model (ALM or ASM, 5 chordwise strips) and the velocity sampling vary:

- `ring`: 16 points on a ring of radius 3.3 epsilon, as the existing IEA runs and the references;
- `point`: point sampling (`--velocity-sample-radius 0`; the `velocitySampleRadius` line is not rendered).

Rendered with the generator at `5834d16` and later (rotor turning the physical way, T11) plus `117c60f`
(near-tip option). The existing run `runs/iea22mw-l2-ds` (2 Nov) was rendered *before* T11, so its
rendered `fvOptions` differ from these four in the rotor axis sign (`axis (0 -1 0)` -> `(0 1 0)`), the cone
sign (`coneAngle 4` -> `-4`), the tower/blade element coordinate signs, and the new `nearTipCorrection`
block; `blockMeshDict`, `snappyHexMeshDict`, `topoSetDict`, `decomposeParDict`, `fvSchemes`, `fvSolution`
are byte-identical, which is why its mesh is reused.

## Case table

| case dir | model | sampling | cells | dt [s] | steps (20 rev) | endTime [s] |
|---|---|---|---|---|---|---|
| `20rev-alm-ring`  | ALM | ring, 16 pts, 3.3 eps | 3,357,872 | 0.021 | 8337 | 175.077 |
| `20rev-asm-ring`  | ASM | ring, 16 pts, 3.3 eps | 3,357,872 | 0.021 | 8337 | 175.077 |
| `20rev-alm-point` | ALM | point (radius 0)      | 3,357,872 | 0.021 | 8337 | 175.077 |
| `20rev-asm-point` | ASM | point (radius 0)      | 3,357,872 | 0.021 | 8337 | 175.077 |

Rotor: 6.853997 rpm (revolution 8.754 s), 174 elements, R = 142 m, U = 11.134927 m/s, TSR 9.1532115, 96
ranks (`simple 4 6 4`). 20 rev = 8337.16 steps; the Slurm script caps `endTime` at 8337 x dt = 175.077 s
and writes once per revolution (8.754 s), keeping two. The rendered `controlDict` carries the generator values
(`endTime 175.08032`, `writeInterval 2.9180054`, `purgeWrite 3`) until the script stamps them at run time.
The only differences between the four rendered dirs: ring vs point = the `velocitySampleRadius 3.3` line
(`fvOptions`, `.ALM`, `.ASM`, `.ASM-MESH`); ALM vs ASM = `elementType` and `nChordwise 5` in `fvOptions`.

## Render commands

From `turbinesFoam/validation/iea22mw`, with `PY=/scratch/leahk/eduardo.donestevez/venv/bin/python`. The
platform is the one `scripts/platform_derive.py` derives (no `--rpm`: the generator default is the IEA-22
rated speed); `common` repeats the IEA-15 L2 D&S platform, as `iea15mw/scripts/slurm/l2-ds-surface.slurm`
exports it, plus `--near-tip-correction on` and 20 revolutions:

```sh
common='--mesh coarse --ranks 96 --snappy on --snappy-level 2 --n-chordwise 5 --write-interval-deg 120 \
  --domain-upstream 3 --domain-downstream 7 --domain-lateral 3 --dt-factor 1.0 \
  --decomp-method simple --decomp-n "4 6 4" \
  --end-effects on --root-effects on --tip-effects off --tip-correction on --near-tip-correction on \
  --end-revs 20'
for m in alm asm; do for s in ring point; do
  r="--velocity-sample-radius 3.3"; [ $s = point ] && r="--velocity-sample-radius 0"
  eval $PY tools/generate_case.py --case-dir runs-v14/20rev-$m-$s --model $m $common $r --n-velocity-samples 16
done; done
```

The mesh is the one of the existing run (3,357,872 cells, snappyHexMesh level 2), linked, not rebuilt
(identical blockMesh/snappy/topoSet dicts, see above):

```sh
W=/scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea22mw/runs/iea22mw-l2-ds
for c in runs-v14/*/; do ln -s $W/constant/polyMesh $c/constant/polyMesh; done
```

(`constant/polyMesh/sets/turbine` is the cellSet the `fvOptions` select; it is part of that link.)

## Slurm

Script: `scripts/slurm/v14-20rev.slurm` (96 ranks, `--ntasks` only; `RUN_DIR`, `MODEL`; checks that the
library holds `TrigauxVirtualCamber`, the case has the near-tip block and `system/trigaux2024_tableC.csv`,
the mesh and cellSet exist, and that `MODEL` matches the rendered `elementType`). Library: the production
v1.4 library `.../phaseVI/runs/lib-m20-c542af8` (main checkout). Measured reference: the old ALM run took
6.4 s/step (17 h 46 min for 9588 steps, bigmem, 96 ranks) -> ALM about 15 h for 8337 steps; the ASM step
cost on this mesh is not measured (IEA-15 on its 3.45 M-cell mesh: ALM 5.0 s/step, ASM 2.1 s/step in the
older runs, ASM 4.8 s/step in the pending T9 job), so the request is 24 h for all four. Exclusion list as in `scripts/submit_iea22.sh`.

```sh
cd turbinesFoam/validation/iea22mw
X=--exclude=sdumont6006,sdumont6009,sdumont6029
sbatch --partition=sequana_cpu_bigmem --time=24:00:00 $X --job-name=iea22mw-alm-ring  --export=ALL,RUN_DIR=runs-v14/20rev-alm-ring,MODEL=alm  scripts/slurm/v14-20rev.slurm
sbatch --partition=sequana_cpu_bigmem --time=24:00:00 $X --job-name=iea22mw-asm-ring  --export=ALL,RUN_DIR=runs-v14/20rev-asm-ring,MODEL=asm  scripts/slurm/v14-20rev.slurm
sbatch --partition=sequana_cpu_bigmem_long --time=24:00:00 $X --job-name=iea22mw-alm-point --export=ALL,RUN_DIR=runs-v14/20rev-alm-point,MODEL=alm scripts/slurm/v14-20rev.slurm
sbatch --partition=sequana_cpu_bigmem_long --time=24:00:00 $X --job-name=iea22mw-asm-point --export=ALL,RUN_DIR=runs-v14/20rev-asm-point,MODEL=asm scripts/slurm/v14-20rev.slurm
```

Partitions are a suggestion (per-partition limit 4/4/3/3, T9 holds two `sequana_cpu` slots); move a
pending job with `scontrol update JobId=<id> Partition=<p>`. A case dir must not be decomposed before the
run; a rerun needs a fresh render.
