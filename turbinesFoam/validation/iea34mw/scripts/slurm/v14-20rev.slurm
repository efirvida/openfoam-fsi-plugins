#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# IEA 3.4-130-RWT 20-revolution plain pimpleFoam run with the production Model
# Definition v1.4 physics (D&S tip, Glauert root, F_Cl near-tip, eps rule default, no
# dynamic stall / rotational augmentation, tower on). Same procedure as
# iea15mw/runs-v14/slurm/v14-20rev.slurm: stage 0/, decompose, run; only the package
# differs. The case directories are rendered and meshed by
# scripts/render_runs_v14.sh (MESH=1); if constant/polyMesh is missing this script
# meshes serially first (blockMesh + snappyHexMesh + topoSet, ~3 min).
#
#   cd turbinesFoam/validation/iea34mw
#   sbatch --partition=sequana_cpu --time=24:00:00 --job-name=iea34mw-alm-ring \
#       --exclude=sdumont6006,sdumont6009,sdumont6029 \
#       --export=ALL,RUN_DIR=runs-v14/20rev-alm-ring scripts/slurm/v14-20rev.slurm
#
# Env: RUN_DIR (required, relative to the submit dir), STEPS (default 8510 = 20 rev of
# 425.5 steps of 0.0122 s), LIB_DIR (default: the Phase VI v1.4 matrix library built
# from c542af8, which contains TrigauxVirtualCamber), KEEP_STATE (default 1: keep
# processor*/ with the last two per-revolution writes).
#SBATCH --ntasks=96
#SBATCH --no-requeue
#SBATCH -e runs-v14/%x.%j.err
#SBATCH -o runs-v14/%x.%j.out
set -eu
PKG="${SLURM_SUBMIT_DIR:-$PWD}"
RUN_DIR="${RUN_DIR:?RUN_DIR required (e.g. runs-v14/20rev-alm-ring)}"
STEPS="${STEPS:-8510}"
LIB_DIR="${LIB_DIR:-/scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/phaseVI/runs/lib-m20-c542af8}"
OUT="$PKG/$RUN_DIR"

test -f "$LIB_DIR/libturbinesFoam.so" || { echo "missing $LIB_DIR/libturbinesFoam.so" >&2; exit 3; }
# the library must contain the near-tip model, and the case must request it
grep -q TrigauxVirtualCamber "$LIB_DIR/libturbinesFoam.so" || { echo "$LIB_DIR lacks the near-tip model" >&2; exit 3; }
grep -q "model TrigauxVirtualCamber" "$OUT/system/fvOptions" || { echo "$OUT/system/fvOptions has no nearTipCorrection block" >&2; exit 3; }
test -f "$OUT/system/trigaux2024_tableC.csv" || { echo "missing near-tip table in $OUT/system" >&2; exit 3; }
if [ -d "$OUT/processor0" ]; then echo "ERROR: $OUT already decomposed; a run starts from scratch" >&2; exit 2; fi

set +u
module purge
module load openfoam/v2506_openmpi-4.1.4_gnu
export WM_ARCH=linux64 WM_COMPILER=Gcc WM_COMPILE_OPTION=Opt WM_PRECISION_OPTION=DP WM_LABEL_SIZE=64 WM_OPTIONS=linux64GccDPInt64Opt
# shellcheck disable=SC1091
. "$WM_PROJECT_DIR/etc/bashrc" || true
export LD_LIBRARY_PATH="/scratch/app/gcc/14.2.0/lib64:$LIB_DIR:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib/sys-openmpi:$LD_LIBRARY_PATH"
set -u

cd "$OUT"
if [ ! -e constant/polyMesh/points ]; then
    echo "meshing $RUN_DIR (serial)"
    blockMesh > log.blockMesh 2>&1
    snappyHexMesh -overwrite > log.snappyHexMesh 2>&1
    topoSet > log.topoSet 2>&1
    checkMesh > log.checkMesh 2>&1 || echo "WARNING: checkMesh reported problems"
fi
# the reference procedure (iea15mw runs-v14): cap endTime at STEPS * deltaT, one write per
# revolution, keep two, rank count from Slurm
dt=$(sed -n 's/^deltaT \(.*\);/\1/p' system/controlDict)
rev=$(python3 -c "import re,sys; t=open('system/controlDict').read(); print(re.search(r'^writeInterval (\S+);', t, re.M).group(1))")
end=$(python3 -c "print(f'{${STEPS} * ${dt}:.10g}')")
sed -i -E "s/^endTime .*/endTime ${end};/; s/^writeInterval .*/writeInterval ${rev};/; s/^purgeWrite .*/purgeWrite 2;/" system/controlDict
sed -i "s/^numberOfSubdomains .*/numberOfSubdomains ${SLURM_NTASKS:-96};/" system/decomposeParDict
echo "run $RUN_DIR: $STEPS steps of $dt s (endTime $end, one write per revolution = $rev s), library $LIB_DIR"
rm -rf 0
cp -r 0.org 0
decomposePar -force > log.decomposePar 2>&1
# the MPI options of the production runner (iea15mw/scripts/run_iea15mw_case.sh, TURBINE_MPI_MCA)
mpi_mca="${TURBINE_MPI_MCA--mca pml ucx --mca btl ^openib}"
# shellcheck disable=SC2086
mpirun $mpi_mca -np "${SLURM_NTASKS:-96}" pimpleFoam -parallel > log.pimpleFoam 2>&1 && rc=0 || rc=$?
echo "$RUN_DIR: pimpleFoam exit $rc, steps $(grep -c '^Time = ' log.pimpleFoam)"
if [ "$rc" = 0 ] && [ "${KEEP_STATE:-1}" != 1 ]; then rm -rf processor*; fi
exit $rc
