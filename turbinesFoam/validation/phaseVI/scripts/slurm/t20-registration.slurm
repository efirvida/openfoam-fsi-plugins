#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# fsi-surface-pressure-forces T20: pressure-export restart of the decomposed H7
# asm-mesh state with the blade-surface registration report on
# (`reportRegistration true` in blade1), into runs-t20/$TAG with the private
# library runs-t20/$LIBTAG. Same restart as t5-export-restart.slurm, pressure mode only.
#
#   cd turbinesFoam/validation/phaseVI
#   TAG=before LIBTAG=lib-diag sbatch scripts/slurm/t20-registration.slurm
#
# Env: SRC (default as t5-export-restart.slurm), STEPS (6), TAG, LIBTAG.
#SBATCH -p sequana_cpu_dev
#SBATCH --ntasks=84
#SBATCH --time=00:20:00
#SBATCH --no-requeue
#SBATCH -J t20-reg
#SBATCH -e runs-t20/%x.%j.err
#SBATCH -o runs-t20/%x.%j.out
set -eu
PKG="${SLURM_SUBMIT_DIR:-$PWD}"
SRC="${SRC:-$PKG/../../../../g3-runs/turbinesFoam/validation/phaseVI/runs/asm-mesh-U7-coarse-var-tip-pitch-dag-sorensen-total-neartip}"
STEPS="${STEPS:-6}"
TAG="${TAG:?set TAG}"
LIB_DIR="$PKG/runs-t20/${LIBTAG:?set LIBTAG}"
TABLE="$PKG/data/airfoil-cp/S809_Re1M_cp.foam"
test -f "$LIB_DIR/libturbinesFoam.so" || { echo "missing $LIB_DIR/libturbinesFoam.so" >&2; exit 3; }
SRC=$(cd "$SRC" && pwd)
run="$PKG/runs-t20/$TAG"

set +u
module purge
module load openfoam/v2506_openmpi-4.1.4_gnu
export WM_ARCH=linux64 WM_COMPILER=Gcc WM_COMPILE_OPTION=Opt WM_PRECISION_OPTION=DP WM_LABEL_SIZE=64 WM_OPTIONS=linux64GccDPInt64Opt
# shellcheck disable=SC1091
. "$WM_PROJECT_DIR/etc/bashrc" || true
export LD_LIBRARY_PATH="/scratch/app/gcc/14.2.0/lib64:$LIB_DIR:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib/sys-openmpi:$LD_LIBRARY_PATH"
set -u

if [ ! -d "$run" ]; then
    python3 "$PKG/scripts/prepareT5ExportRestart.py" "$SRC" "$run" --mode pressure \
        --steps "$STEPS" --cp-table "$TABLE"
    sed -i '0,/writeNodePerf true;/s//writeNodePerf true;\n                reportRegistration true;/' "$run/system/fvOptions"
fi
cd "$run"
rc=0
mpirun -np "${SLURM_NTASKS:-84}" pimpleFoam -parallel > log.pimpleFoam 2>&1 || rc=$?
echo "$TAG: pimpleFoam exit $rc, steps $(grep -c '^Time = ' log.pimpleFoam || true)"
exit "$rc"
