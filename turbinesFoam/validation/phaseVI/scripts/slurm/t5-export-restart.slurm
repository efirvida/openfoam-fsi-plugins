#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# fsi-surface-pressure-forces T5: two short restarts (area-uniform, then pressure
# export) of the decomposed H7 asm-mesh state, no preCICE. Writes
# runs-t5/{uniform,pressure}/postProcessing/bladeSurface/*_nodes.csv for
# compareChordwiseCp.py --export-run.
#
#   cd turbinesFoam/validation/phaseVI
#   sbatch scripts/slurm/t5-export-restart.slurm
#
# Env: SRC (decomposed source case, read-only; default the H7 asm-mesh pilot in
# g3-runs), STEPS (default 6), OUT (default runs-t5), LIB_DIR (private library
# snapshot with the pressure export, default ../iea15mw/runs-t19/lib = T10),
# TABLE (S809 .foam, default data/airfoil-cp/S809_Re1M_cp.foam).
# 84 ranks = the source decomposition. sequana_cpu_dev (20 min): the restart is
# a few steps; move to sequana_cpu_bigmem with a longer --time for more steps.
#SBATCH -p sequana_cpu_dev
#SBATCH --ntasks=84
#SBATCH --time=00:20:00
#SBATCH --no-requeue
#SBATCH -J t5-export
#SBATCH -e runs-t5/%x.%j.err
#SBATCH -o runs-t5/%x.%j.out
set -eu
PKG="${SLURM_SUBMIT_DIR:-$PWD}"
SRC="${SRC:-$PKG/../../../../g3-runs/turbinesFoam/validation/phaseVI/runs/asm-mesh-U7-coarse-var-tip-pitch-dag-sorensen-total-neartip}"
STEPS="${STEPS:-6}"
OUT="${OUT:-$PKG/runs-t5}"
LIB_DIR="${LIB_DIR:-$PKG/../iea15mw/runs-t19/lib}"
TABLE="${TABLE:-$PKG/data/airfoil-cp/S809_Re1M_cp.foam}"
test -f "$LIB_DIR/libturbinesFoam.so" || { echo "missing $LIB_DIR/libturbinesFoam.so" >&2; exit 3; }
LIB_DIR=$(cd "$LIB_DIR" && pwd)
SRC=$(cd "$SRC" && pwd)

set +u
module purge
module load openfoam/v2506_openmpi-4.1.4_gnu
export WM_ARCH=linux64 WM_COMPILER=Gcc WM_COMPILE_OPTION=Opt WM_PRECISION_OPTION=DP WM_LABEL_SIZE=64 WM_OPTIONS=linux64GccDPInt64Opt
# shellcheck disable=SC1091
. "$WM_PROJECT_DIR/etc/bashrc" || true
# the private library first: $FOAM_USER_LIBBIN is never touched
export LD_LIBRARY_PATH="/scratch/app/gcc/14.2.0/lib64:$LIB_DIR:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib/sys-openmpi:$LD_LIBRARY_PATH"
set -u

rc_all=0
for mode in uniform pressure; do
    run="$OUT/$mode"
    if [ ! -d "$run" ]; then
        python3 "$PKG/scripts/prepareT5ExportRestart.py" "$SRC" "$run" --mode "$mode" \
            --steps "$STEPS" --cp-table "$TABLE"
    fi
    (
        cd "$run"
        mpirun -np "${SLURM_NTASKS:-84}" pimpleFoam -parallel > log.pimpleFoam 2>&1
    ) && rc=0 || rc=$?
    echo "$mode: pimpleFoam exit $rc, steps $(grep -c '^Time = ' "$run/log.pimpleFoam" || true)"
    [ "$rc" -eq 0 ] || rc_all=$rc
done
exit "$rc_all"
