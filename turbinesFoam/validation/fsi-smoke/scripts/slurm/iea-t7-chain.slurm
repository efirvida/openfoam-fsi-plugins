#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# T7 rerun after the T15/T17 fixes (fsi-surface-pressure-forces): one allocation,
# the stages named in STAGES (space separated, default all), each independent:
#   control   plain pimpleFoam of the template (no FSI), CONTROL_STEPS steps
#   uniform   femshell, parallel-explicit, STEPS windows, forceDistribution areaUniform
#   pressure  same with forceDistribution pressure (iea15mw/data/airfoil-cp)
#   implicit  femshell, parallel-implicit + Aitken, IMPLICIT_STEPS windows, uniform
# Env: TEMPLATE (rendered asm-mesh run: surfaceFrame bladeRoot, kernel
# cosineConservative, its constant/triSurface STL = the solid mesh), OUT, LIB_DIR,
# ADAPTER_DIR; optional STAGES, STEPS (10), CONTROL_STEPS (10), IMPLICIT_STEPS (4).
# Submit from the fsi-smoke directory with --partition=sequana_cpu_dev --ntasks=96.
#SBATCH --job-name=iea-t7-chain
#SBATCH --time=00:20:00
#SBATCH --no-requeue
set -u
HARNESS="${SLURM_SUBMIT_DIR:-$(cd "${0%/*}/../.." && pwd)}"
OUT="${OUT:?OUT required}"
TEMPLATE="${TEMPLATE:?TEMPLATE required}"
STAGES="${STAGES:-control uniform pressure implicit}"
STEPS="${STEPS:-10}"
mkdir -p "$OUT"
for stage in $STAGES; do
    echo "=== stage $stage ($(date '+%H:%M:%S')) ==="
    case "$stage" in
        control)
            printf '%s\n' "control --stl $TEMPLATE/constant/triSurface/iea15mw_blade.stl --frame canonical" > "$OUT/control.cases"
            CASES_FILE="$OUT/control.cases" STEPS="${CONTROL_STEPS:-10}" OUT="$OUT/control" \
                sh "$HARNESS/scripts/slurm/iea-nofsi-matrix.slurm" || echo "chain: control failed" ;;
        uniform|pressure)
            CONTRACT=femshell COUPLING=explicit MODES="$stage" STEPS="$STEPS" OUT="$OUT/$stage-explicit" \
                sh "$HARNESS/scripts/slurm/iea-smoke.slurm" || echo "chain: $stage explicit failed" ;;
        implicit)
            CONTRACT=femshell COUPLING=implicit MODES=uniform STEPS="${IMPLICIT_STEPS:-4}" OUT="$OUT/uniform-implicit" \
                sh "$HARNESS/scripts/slurm/iea-smoke.slurm" || echo "chain: implicit failed" ;;
        *) echo "chain: unknown stage $stage" ;;
    esac
done
echo "iea-t7-chain: done ($(date '+%H:%M:%S'))"
