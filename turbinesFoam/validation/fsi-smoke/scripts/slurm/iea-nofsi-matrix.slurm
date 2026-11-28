#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Plain pimpleFoam (no preCICE, no FSI) runs of the IEA asm-mesh template with a
# chosen blade surface, one case after the other in one allocation
# (fsi-surface-pressure-forces T7 collapse diagnosis; prepare_iea_nofsi.py).
#
#   sbatch -p sequana_cpu_dev --ntasks=96 \
#     --export=ALL,TEMPLATE=<run>,OUT=<dir>,LIB_DIR=<turbinesFoam lib dir>,\
#       CASES="label|stl|frame|rootOffset|endEffects ..." scripts/slurm/iea-nofsi-matrix.slurm
#
# Alternatively CASES_FILE=<file>: one case per line, `label <prepare_iea_nofsi.py
# options...>` (shell-quoted; --steps is added), for the options CASES cannot carry.
# Each CASES word is label|stl-file|canonical-or-bladeRoot|root-offset|on-or-off
# (the last two may be empty). STEPS (default 10) time steps per case. A case
# that fails does not stop the next ones. Submit from the fsi-smoke directory.
#SBATCH --job-name=iea-nofsi
#SBATCH --time=00:20:00
#SBATCH --no-requeue
set -u
HARNESS="${SLURM_SUBMIT_DIR:-$(cd "${0%/*}/../.." && pwd)}"
TEMPLATE="${TEMPLATE:?TEMPLATE required}"
OUT="${OUT:?OUT required}"
LIB_DIR="${LIB_DIR:?LIB_DIR required}"
CASES="${CASES:-}"
CASES_FILE="${CASES_FILE:-}"
[ -n "$CASES" ] || [ -n "$CASES_FILE" ] || { echo "CASES or CASES_FILE required" >&2; exit 2; }
STEPS="${STEPS:-10}"

set +u
module purge
module load openfoam/v2506_openmpi-4.1.4_gnu
export WM_ARCH=linux64 WM_COMPILER=Gcc WM_COMPILE_OPTION=Opt WM_PRECISION_OPTION=DP WM_LABEL_SIZE=64 WM_OPTIONS=linux64GccDPInt64Opt
# shellcheck disable=SC1091
. "$WM_PROJECT_DIR/etc/bashrc" || true
export LD_LIBRARY_PATH="/scratch/app/gcc/14.2.0/lib64:$LIB_DIR:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib/sys-openmpi:$LD_LIBRARY_PATH"
set -u

mkdir -p "$OUT"
LIST="$OUT/.cases"
: > "$LIST"
for spec in $CASES; do
    label=$(echo "$spec" | cut -d'|' -f1)
    stl=$(echo "$spec" | cut -d'|' -f2)
    frame=$(echo "$spec" | cut -d'|' -f3)
    offset=$(echo "$spec" | cut -d'|' -f4)
    eff=$(echo "$spec" | cut -d'|' -f5)
    args="--stl $stl --frame ${frame:-canonical}"
    [ -n "$offset" ] && args="$args --root-offset $offset"
    [ -n "$eff" ] && args="$args --end-effects $eff"
    echo "$label $args" >> "$LIST"
done
[ -n "$CASES_FILE" ] && cat "$CASES_FILE" >> "$LIST"
while read -r label args; do
    [ -n "$label" ] || continue
    run="$OUT/$label"
    echo "=== $label ($(date '+%H:%M:%S')) ==="
    eval "python3 \"$HARNESS/scripts/prepare_iea_nofsi.py\" \"$TEMPLATE\" \"$run\" $args --steps $STEPS" || continue
    (
        cd "$run" || exit 1
        sed -i "s/^numberOfSubdomains .*/numberOfSubdomains ${SLURM_NTASKS:-96};/" system/decomposeParDict
        cp -r 0.org 0
        decomposePar -force > log.decomposePar 2>&1 || exit 1
        mpirun -np "${SLURM_NTASKS:-96}" pimpleFoam -parallel > log.pimpleFoam 2>&1
        echo "$label: pimpleFoam exit $?"
        grep -c '^Time = ' log.pimpleFoam | sed "s/^/$label steps reached: /"
    ) < /dev/null
    rm -rf "$run"/processor*
done < "$LIST"
echo "iea-nofsi-matrix: done ($(date '+%H:%M:%S'))"
