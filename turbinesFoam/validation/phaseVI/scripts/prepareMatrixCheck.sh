#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 AeroElast contributors
#
# Render (never run) every cell of the Phase VI 20-revolution matrix for ALM, ASM and
# asm-mesh exactly as scripts/slurm/variant-run.slurm would for the real job, under a
# distinct check label so the real submission is not blocked by an existing run.json.
#
# Usage: prepareMatrixCheck.sh PHASEVI_DIR LIB_DIR LOG_DIR [LABEL_SUFFIX]
#   PHASEVI_DIR   frozen worktree turbinesFoam/validation/phaseVI (runs/ symlink to shared runs/)
#   LIB_DIR       run-local library directory (e.g. runs/lib-m20-c542af8)
#   LOG_DIR       directory for per-cell render logs and prepare.summary
#   LABEL_SUFFIX  default -m20chk (the label gets -r20 appended, as with ALL_R20=1)
# The OpenFOAM environment must already be loaded (module load openfoam/v2506_openmpi-4.1.4_gnu gcc,
# WM_* exports, Int64), as in variant-run.slurm. The frozen worktree is never modified: a
# temporary copy of variant-run.slurm without the trailing --run is used.
# Cell list, naming and variant: scripts/slurm/submit-v14-matrix.sh with ALL_R20=1.
set -u

PHASEVI=${1:?usage: prepareMatrixCheck.sh PHASEVI_DIR LIB_DIR LOG_DIR [LABEL_SUFFIX]}
LIB_DIR=${2:?LIB_DIR required}
LOG_DIR=${3:?LOG_DIR required}
SUFFIX=${4:--m20chk}
VARIANT=tip-pitch-dag-sorensen-neartip
LABEL=var-tip-pitch-dag-sorensen-total-neartip$SUFFIX-r20

PHASEVI=$(cd "$PHASEVI" && pwd)
LIB_DIR=$(cd "$PHASEVI" && cd "$LIB_DIR" && pwd)
mkdir -p "$LOG_DIR"
LOG_DIR=$(cd "$LOG_DIR" && pwd)

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
sed 's/ --restart --run$/ --restart/' "$PHASEVI/scripts/slurm/variant-run.slurm" > "$tmp/variant-prepare.slurm"
if grep -q -- '--run$' "$tmp/variant-prepare.slurm"; then
    echo "ERROR: trailing --run still present" >&2
    exit 3
fi

CELLS="S5 S6 S7 S8 S9 S10 S13 S15 S20 S25 H5 H6 H7 H8 H9 H10"
PITCH=""
for seq in I T U J; do
    for u in 5 6 7 8 9 10; do PITCH="$PITCH $seq$u"; done
done

: > "$LOG_DIR/prepare.summary"
cd "$PHASEVI" || exit 3
for model in alm asm asm-mesh; do
    list=$CELLS
    [ "$model" = alm ] && list="$CELLS$PITCH"
    for cell in $list; do
        seq=$(printf '%s' "$cell" | cut -c1)
        speed=$(printf '%s' "$cell" | cut -c2-)
        seqtag="-seq$seq"
        [ "$seq" = H ] && seqtag=""
        dir=runs/$model-U$speed-coarse$seqtag-$LABEL
        log=$LOG_DIR/$model-$cell.log
        if env SLURM_SUBMIT_DIR="$PHASEVI" SLURM_NTASKS=84 VARIANT=$VARIANT MODEL=$model SPEED=$speed \
            SEQUENCE=$seq LABEL=$LABEL END_REVS=20 LIB_DIR=$LIB_DIR \
            sh "$tmp/variant-prepare.slurm" > "$log" 2>&1 && [ -f "$dir/run.json" ]; then
            echo "OK $model $cell $dir" >> "$LOG_DIR/prepare.summary"
        else
            echo "FAIL $model $cell $dir" >> "$LOG_DIR/prepare.summary"
        fi
    done
done
ok=$(grep -c '^OK' "$LOG_DIR/prepare.summary")
fail=$(grep -c '^FAIL' "$LOG_DIR/prepare.summary")
echo "prepared ok=$ok fail=$fail"
[ "$fail" -eq 0 ]
