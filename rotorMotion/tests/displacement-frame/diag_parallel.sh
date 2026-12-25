#!/bin/bash
#SBATCH --job-name=frame-t3-diag
#SBATCH --partition=sequana_cpu_dev
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --time=00:10:00
# Is the np1/np4 difference of cellDisplacement specific to the plugin?
# One step, omega = 0, plugin against stock displacementLaplacian.
# usage: sbatch --chdir=WORK --output=WORK/job-%j.out diag_parallel.sh WORK RUNS
# WORK/src and WORK/lib as left by run_check.sh; RUNS is its runs directory.
WORK=$(realpath "${1:?usage: diag_parallel.sh WORK RUNS}")
RUNS=$(realpath "${2:?usage: diag_parallel.sh WORK RUNS}")
export SCRATCH=/scratch/leahk/$USER
module load openfoam/v2506_openmpi-4.1.4_gnu
export WM_ARCH=linux64 WM_COMPILER=Gcc WM_COMPILE_OPTION=Opt
export WM_PRECISION_OPTION=DP WM_LABEL_SIZE=64 WM_OPTIONS=linux64GccDPInt64Opt
export FOAM_USER_LIBBIN=$WORK/lib
OF=$WM_PROJECT_DIR/platforms/$WM_OPTIONS
export PATH=$OF/bin:$PATH
TP=$(dirname "$WM_PROJECT_DIR")/ThirdParty-v2506/platforms/linux64GccDPInt64/lib
export LD_LIBRARY_PATH=$FOAM_USER_LIBBIN:$OF/lib:$OF/lib/sys-openmpi:$TP:$LD_LIBRARY_PATH:$OF/lib/dummy
TEST=$WORK/src/rotorMotion/tests/displacement-frame
DIAG=$WORK/diag-$SLURM_JOB_ID
mkdir "$DIAG" || exit 1
die() { echo "failed: $*"; exit 1; }
export PYTHONDONTWRITEBYTECODE=1

for variant in static split
do
    for solver in plugin stock
    do
        for diff in inverseDistance uniform
        do
            for corr in corrected uncorrected
            do
                name=$variant-$solver-$diff-$corr
                for np in 1 4
                do
                    c=$DIAG/$name-np$np
                    src=$RUNS/$variant-body-np1
                    mkdir "$c" || die "$c"
                    for d in 0 constant system
                    do
                        cp -r "$src/$d" "$c/$d" || die "$c"
                    done
                    sed -i 's/^endTime .*/endTime 0.25;/' "$c/system/controlDict"
                    sed -i 's/omega .*/omega 0;/' "$c/constant/dynamicMeshDict"
                    sed -i "s/ corrected;/ $corr;/" "$c/system/fvSchemes"
                    d=uniform
                    [ $diff = uniform ] || d="inverseDistance (body)"
                    sed -i "s/^ *diffusivity .*/    diffusivity $d;/" "$c/constant/dynamicMeshDict"
                    [ $solver = plugin ] ||
                        sed -i 's/(rotorMotion)/(fvMotionSolvers)/; s/^motionSolver .*/motionSolver displacementLaplacian;/; s/^rotorMotionCoeffs/displacementLaplacianCoeffs/' "$c/constant/dynamicMeshDict"
                    if [ $np = 1 ]
                    then
                        moveDynamicMesh -case "$c" > "$c/log.move" 2>&1 || die "$c"
                    else
                        decomposePar -case "$c" > "$c/log.decomposePar" 2>&1 || die "$c"
                        mpirun -np 4 moveDynamicMesh -case "$c" -parallel > "$c/log.move" 2>&1 || die "$c"
                    fi
                done
                echo "$name $(python3 "$TEST/cells.py" "$DIAG/$name-np1" "$DIAG/$name-np4")" || die cells.py
            done
        done
    done
done

# Zone interface forced onto processor boundaries: zone cells on ranks 0 and 1,
# the others on ranks 2 and 3 (static case, uniform diffusivity).
name=static-plugin-uniform-corrected
c=$DIAG/interface-cut-np4
mkdir "$c" || die "$c"
for d in 0 constant system
do
    cp -r "$DIAG/$name-np1/$d" "$c/$d" || die "$c"
done
python3 - "$c" <<'PY' || die "manual decomposition"
import re
import sys
sys.path.insert(0, sys.argv[1])
case = sys.argv[1]
with open(case + "/constant/polyMesh/cellZones") as f:
    m = re.search(r"movingZone\s*\{.*?List<label>\s*\d+\s*\(([\d\s]*)\)", f.read(), re.S)
zone = {int(x) for x in m.group(1).split()}
with open(case + "/constant/polyMesh/owner") as f:
    n = int(re.search(r"nCells:\s*(\d+)", f.read()).group(1))
ranks = [(0 if i in zone else 2) + i % 2 for i in range(n)]
with open(case + "/constant/cellDecomposition", "w") as f:
    f.write("FoamFile { version 2.0; format ascii; class labelList; object cellDecomposition; }\n")
    f.write("{}\n(\n{}\n)\n".format(n, "\n".join(map(str, ranks))))
PY
sed -i 's/^method .*/method manual;\nmanualCoeffs { dataFile "cellDecomposition"; }/' "$c/system/decomposeParDict"
decomposePar -case "$c" > "$c/log.decomposePar" 2>&1 || die "$c"
mpirun -np 4 moveDynamicMesh -case "$c" -parallel > "$c/log.move" 2>&1 || die "$c"
echo "interface-cut $(python3 "$TEST/cells.py" "$DIAG/$name-np1" "$c")" || die cells.py
exit 0
