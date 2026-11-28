#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# One allocation, three steps (fsi-surface-pressure-forces T7 collapse diagnosis):
#   1. iea-nofsi-matrix.slurm for CASES_FILE (kernel width scan, no FSI);
#   2. iea-smoke.slurm femshell, parallel-explicit, 10 steps, KERNEL gaussian;
#   3. iea-smoke.slurm femshell, parallel-implicit, 4 steps, KERNEL gaussian.
# Env: TEMPLATE, OUT (parent dir), LIB_DIR, ADAPTER_DIR, CASES_FILE; optional
# MESHFACTOR (default 2). Submit from the fsi-smoke directory with
# --partition=sequana_cpu_dev --ntasks=96. Each step is independent: a failure
# does not stop the next ones.
#SBATCH --job-name=iea-diag-chain
#SBATCH --time=00:20:00
#SBATCH --no-requeue
set -u
HARNESS="${SLURM_SUBMIT_DIR:-$(cd "${0%/*}/../.." && pwd)}"
OUT="${OUT:?OUT required}"
mkdir -p "$OUT"
STEPS=8 OUT="$OUT/nofsi" sh "$HARNESS/scripts/slurm/iea-nofsi-matrix.slurm" || echo "chain: nofsi matrix failed"
CONTRACT=femshell KERNEL=gaussian MESHFACTOR="${MESHFACTOR:-2}" MODES=uniform \
    COUPLING=explicit STEPS=10 OUT="$OUT/fsi-explicit" sh "$HARNESS/scripts/slurm/iea-smoke.slurm" \
    || echo "chain: explicit FSI failed"
CONTRACT=femshell KERNEL=gaussian MESHFACTOR="${MESHFACTOR:-2}" MODES=uniform \
    COUPLING=implicit STEPS=4 OUT="$OUT/fsi-implicit" sh "$HARNESS/scripts/slurm/iea-smoke.slurm" \
    || echo "chain: implicit FSI failed"
echo "iea-diag-chain: done ($(date '+%H:%M:%S'))"
