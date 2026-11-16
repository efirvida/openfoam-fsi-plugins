#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# IEA ASM-MESH FSI smoke: the same short run with the area-uniform and the
# pressure-weighted export (odd/tasks/fsi-surface-pressure-forces.md, T7),
# one-way (the dummy solid applies a zero rigid motion), then the conservation
# check of each run and the export comparison.
#
#   sbatch -p sequana_cpu_dev --ntasks=96 \
#     --export=ALL,TEMPLATE=<iea run>,OUT=<dir>,LIB_DIR=<turbinesFoam lib dir>,ADAPTER_DIR=<adapter lib dir> \
#     scripts/slurm/iea-smoke.slurm
#
# Optional: STEPS (default 8 time steps), TABLES (default iea15mw/data/airfoil-cp),
# MODES (default "uniform pressure"). Submit from the fsi-smoke directory.
#SBATCH --job-name=iea-fsi-smoke
#SBATCH --time=00:20:00
#SBATCH --no-requeue
set -e -u
HARNESS="${SLURM_SUBMIT_DIR:-$(cd "${0%/*}/../.." && pwd)}"
TEMPLATE="${TEMPLATE:?TEMPLATE (rendered IEA asm-mesh run) required}"
OUT="${OUT:?OUT (output directory) required}"
LIB_DIR="${LIB_DIR:?LIB_DIR (libturbinesFoam.so directory) required}"
ADAPTER_DIR="${ADAPTER_DIR:?ADAPTER_DIR (libpreciceAdapterFunctionObject.so directory) required}"
STEPS="${STEPS:-8}"
MODES="${MODES:-uniform pressure}"
VENV="${VENV:-/scratch/leahk/eduardo.donestevez/venv}"

set +u
module purge
module load openfoam/v2506_openmpi-4.1.4_gnu
set -u
export WM_ARCH=linux64 WM_COMPILER=Gcc WM_COMPILE_OPTION=Opt WM_PRECISION_OPTION=DP WM_LABEL_SIZE=64 WM_OPTIONS=linux64GccDPInt64Opt
# the OpenFOAM bashrc reads unset variables: source it without -u
set +u
# shellcheck disable=SC1091
. "$WM_PROJECT_DIR/etc/bashrc" || true
set -u
export LD_LIBRARY_PATH="/scratch/app/gcc/14.2.0/lib64:$LIB_DIR:$ADAPTER_DIR:$VENV/lib64:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib/sys-openmpi:$LD_LIBRARY_PATH"

DT=$(sed -n 's/^deltaT \([0-9.eE+-]*\);.*/\1/p' "$TEMPLATE/system/controlDict")
MAXTIME=$(awk -v n="$STEPS" -v dt="$DT" 'BEGIN { printf "%.10g", n*dt }')
mkdir -p "$OUT"
for mode in $MODES; do
    run="$OUT/$mode"
    sh "$HARNESS/scripts/prepare_iea_case.sh" "$TEMPLATE" "$run" "$mode" ${TABLES:+"$TABLES"}
    RANKS="${SLURM_NTASKS:-1}" DUMMY_ARGS="--rigid 0,0,0,0,0,1,0,0,0,0" \
        sh "$HARNESS/scripts/run_case.sh" "$run" "$MAXTIME"
    python3 "$HARNESS/scripts/check_coupling.py" "$run" --rigid 0,0,0,0,0,1,0,0,0,0 \
        > "$run/log.check_coupling" 2>&1 || echo "check_coupling failed for $mode (see $run/log.check_coupling)"
    rm -rf "$run"/processor*
done
echo "iea-smoke: done in $OUT"
