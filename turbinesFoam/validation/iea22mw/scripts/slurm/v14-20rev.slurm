#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# IEA 22-280-RWT 20-rev plain pimpleFoam run with the production Model Definition v1.4
# physics (D&S tip, Glauert root, near-tip F_Cl, no dynamic stall, no rotational
# augmentation, tower as in the IEA-15 runs). Counterpart of
# iea15mw/runs-v14/slurm/v14-20rev.slurm: the case dirs are rendered beforehand by
# tools/generate_case.py (commands in runs-v14/README.md), this script only stages 0/,
# decomposes and runs. Model (alm|asm) is NOT a render switch here: it is checked against
# the rendered fvOptions, so a case dir cannot be run under the wrong label.
#
#   cd turbinesFoam/validation/iea22mw
#   sbatch --partition=sequana_cpu --time=24:00:00 --job-name=iea22mw-alm-ring \
#       --export=ALL,RUN_DIR=runs-v14/20rev-alm-ring,MODEL=alm scripts/slurm/v14-20rev.slurm
#
# Env: RUN_DIR (required, relative to the submit dir), MODEL (required, alm|asm),
# STEPS (default 8337 = 20 rev at dt 0.021 s, 6.853997 rpm),
# REV_PERIOD (default 8.754 s, one write per revolution),
# LIB_DIR (default: the Phase VI v1.4 matrix library, built from c542af8),
# KEEP_STATE (default 1: keep processor*/ with the last two per-revolution writes).
# Ranks: --ntasks only (96); no --nodes, no memory options.
#SBATCH --ntasks=96
#SBATCH --no-requeue
#SBATCH -e runs-v14/%x.%j.err
#SBATCH -o runs-v14/%x.%j.out
set -eu
PKG="${SLURM_SUBMIT_DIR:-$PWD}"
RUN_DIR="${RUN_DIR:?RUN_DIR required (e.g. runs-v14/20rev-alm-ring)}"
MODEL="${MODEL:?MODEL required (alm|asm)}"
STEPS="${STEPS:-8337}"
REV_PERIOD="${REV_PERIOD:-8.754}"
LIB_DIR="${LIB_DIR:-/scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/phaseVI/runs/lib-m20-c542af8}"
OUT="$PKG/$RUN_DIR"

case "$MODEL" in
    alm) element=actuatorLineElement ;;
    asm) element=actuatorSurfaceElement ;;
    *) echo "MODEL must be alm or asm, got '$MODEL'" >&2; exit 2 ;;
esac
test -f "$LIB_DIR/libturbinesFoam.so" || { echo "missing $LIB_DIR/libturbinesFoam.so" >&2; exit 3; }
# the library must contain the near-tip model, and the case must request it
grep -q TrigauxVirtualCamber "$LIB_DIR/libturbinesFoam.so" || { echo "$LIB_DIR lacks the near-tip model" >&2; exit 3; }
test -f "$OUT/system/fvOptions" || { echo "missing $OUT/system/fvOptions" >&2; exit 3; }
grep -q "model TrigauxVirtualCamber" "$OUT/system/fvOptions" || { echo "$OUT/system/fvOptions has no nearTipCorrection block" >&2; exit 3; }
test -f "$OUT/system/trigaux2024_tableC.csv" || { echo "missing near-tip table in $OUT/system" >&2; exit 3; }
# the blade elements of the case must be of the requested model (and of no other)
grep -q "elementType $element;" "$OUT/system/fvOptions" || { echo "$OUT/system/fvOptions does not render $element: MODEL=$MODEL mismatch" >&2; exit 3; }
test -e "$OUT/constant/polyMesh/points" || { echo "missing mesh $OUT/constant/polyMesh" >&2; exit 3; }
test -e "$OUT/constant/polyMesh/sets/turbine" || { echo "missing cellSet turbine in $OUT/constant/polyMesh/sets" >&2; exit 3; }
if [ "${SLURM_NTASKS:-96}" != 96 ]; then echo "ERROR: --ntasks ${SLURM_NTASKS} != 96 (decomposition simple 4 6 4)" >&2; exit 2; fi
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
# cap endTime at STEPS * deltaT, one write per revolution, keep two, rank count from Slurm
dt=$(sed -n 's/^deltaT \(.*\);/\1/p' system/controlDict)
end=$(python3 -c "print(f'{${STEPS} * ${dt}:.10g}')")
sed -i -E "s/^endTime .*/endTime ${end};/; s/^writeInterval .*/writeInterval ${REV_PERIOD};/; s/^purgeWrite .*/purgeWrite 2;/" system/controlDict
sed -i "s/^numberOfSubdomains .*/numberOfSubdomains ${SLURM_NTASKS:-96};/" system/decomposeParDict
echo "run $RUN_DIR ($MODEL): $STEPS steps of $dt s (endTime $end), library $LIB_DIR"
rm -rf 0
cp -r 0.org 0
decomposePar -force > log.decomposePar 2>&1
mpirun -np "${SLURM_NTASKS:-96}" pimpleFoam -parallel > log.pimpleFoam 2>&1 && rc=0 || rc=$?
echo "$RUN_DIR: pimpleFoam exit $rc, steps $(grep -c '^Time = ' log.pimpleFoam)"
if [ "$rc" = 0 ] && [ "${KEEP_STATE:-1}" != 1 ]; then rm -rf processor*; fi
exit $rc
