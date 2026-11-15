#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Development-queue smoke run of the ASM chordwise pressure shape with the sampling shift
# (odd/tasks/asm-chordwise-pressure.md, T7, S5): ASM v1.4 at 7 m/s, D/32 coarse mesh, 10
# chordwise strips, `--chordwise-pressure on --chordwise-sample-shift on`, a few time steps (--end-revs 0.01),
# 48 ranks. Prepared-only here: the parent decides when to submit.
# Run from phaseVI:
#   sbatch scripts/slurm/asm-chordwise-smoke-shift.slurm
# LIB_DIR (default runs/lib-asmshape-shift) is the run-local libturbinesFoam with the option.
# Checks afterwards, in runs/asm-U7-coarse-nc10-cpshape-shift-smokeshift:
#   grep -E "chordwise (pressure shape|sample shift)" log.pimpleFoam        # used / fallback counts per element
#   ls postProcessing/actuatorLineElementsChordwise/0      # one CSV per S809 element
#   python3 scripts/compareChordwiseCp.py --alm-dir <run> ...   # needs a >= 4 rev window,
#       so use it on a production-length run, not on this smoke run
#SBATCH --job-name=phaseVI-cpshape-shift-smoke
#SBATCH --partition=sequana_cpu_dev
#SBATCH --time=00:20:00
#SBATCH --ntasks=48
#SBATCH -e %j.err
#SBATCH -o %j.out
set -eu
cd "${SLURM_SUBMIT_DIR:-.}"
LIB_DIR=${LIB_DIR:-$PWD/runs/lib-asmshape-shift}
module purge
module load openfoam/v2506_openmpi-4.1.4_gnu gcc
export WM_ARCH=linux64 WM_COMPILER=Gcc WM_COMPILE_OPTION=Opt
export WM_PRECISION_OPTION=DP WM_LABEL_SIZE=64 WM_OPTIONS=linux64GccDPInt64Opt
set +eu
. "$WM_PROJECT_DIR/etc/bashrc"
set -eu
export FOAM_USER_LIBBIN=$WM_PROJECT_USER_DIR/platforms/$WM_OPTIONS/lib
export LD_LIBRARY_PATH=$FOAM_USER_LIBBIN:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib/sys-openmpi:$LD_LIBRARY_PATH
test -f "$LIB_DIR/libturbinesFoam.so" || { echo "missing $LIB_DIR/libturbinesFoam.so" >&2; exit 3; }
LIB_DIR=$(cd "$LIB_DIR" && pwd)
export LD_LIBRARY_PATH=$LIB_DIR:$LD_LIBRARY_PATH
echo "Using run-local library $LIB_DIR"
exec scripts/runPhaseVI.sh -m asm -u 7 -mesh coarse --sequence S --delta-t 0.001 \
    --end-revs 0.01 --nchordwise 10 --chordwise-pressure on --chordwise-sample-shift on --run-label smokeshift \
    --ranks "$SLURM_NTASKS" --run
