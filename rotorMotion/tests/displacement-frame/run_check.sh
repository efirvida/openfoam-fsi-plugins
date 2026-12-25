#!/bin/bash
#SBATCH --job-name=frame-t3
#SBATCH --partition=sequana_cpu_dev
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --time=00:15:00
# Check displacementFrame body|inertial of the motion solver with
# moveDynamicMesh. Exit 0 only if every step and every check succeeds.
# usage: sbatch --chdir=WORK --output=WORK/job-%j.out run_check.sh WORK
# WORK/src holds a copy of rotorMotion, this test directory included.
WORK=$(realpath "${1:?usage: run_check.sh WORK}")
export SCRATCH=/scratch/leahk/$USER
module load openfoam/v2506_openmpi-4.1.4_gnu
export WM_ARCH=linux64 WM_COMPILER=Gcc WM_COMPILE_OPTION=Opt
export WM_PRECISION_OPTION=DP WM_LABEL_SIZE=64 WM_OPTIONS=linux64GccDPInt64Opt
export FOAM_USER_LIBBIN=$WORK/lib
export WM_NCOMPPROCS=4
OF=$WM_PROJECT_DIR/platforms/$WM_OPTIONS
export PATH=$OF/bin:$PATH
TP=$(dirname "$WM_PROJECT_DIR")/ThirdParty-v2506/platforms/linux64GccDPInt64/lib
export LD_LIBRARY_PATH=$FOAM_USER_LIBBIN:$OF/lib:$OF/lib/sys-openmpi:$TP:$LD_LIBRARY_PATH:$OF/lib/dummy

PLUGIN=$WORK/src/rotorMotion
TEST=$PLUGIN/tests/displacement-frame
mkdir -p "$FOAM_USER_LIBBIN" "$WORK/runs" "$WORK/results"
"$PLUGIN/Allwmake" > "$WORK/results/build.log" 2>&1
lib=$FOAM_USER_LIBBIN/librotorMotion.so
[ -f "$lib" ] || { echo "build failed, see results/build.log"; exit 1; }
ls -l "$lib"

die() { echo "failed: $*"; exit 1; }

# variant frame np
run()
{
    local variant=$1 frame=$2 np=$3 mode=split d="(0.03 0.02 0.01)"
    local omega=1.5707963267948966 c=$WORK/runs/$1-$2-np$3
    case $variant in
        split-small) d="(0.003 0.002 0.001)";;
        whole)  mode=shared;;
        static) mode=shared; omega=0;;
    esac
    cp -r "$TEST/case" "$c" || die "$c"
    sed -i "s/@D@/$d/" "$c/0.orig/pointDisplacement"
    sed -i "s/@FRAME@/$frame/; s/@OMEGA@/$omega/" "$c/constant/dynamicMeshDict"
    python3 "$TEST/mesh.py" "$c" $mode || die "$c mesh.py"
    cp -r "$c/0.orig" "$c/0"
    blockMesh -case "$c" > "$c/log.blockMesh" 2>&1 || die "$c blockMesh"
    if [ "$variant" = whole ]
    then
        # no cellZone entry: every cell moves
        sed -i '/^ *cellZone /d' "$c/constant/dynamicMeshDict"
    fi
    if [ "$np" = 1 ]
    then
        checkMesh -case "$c" > "$c/log.checkMesh" 2>&1 || die "$c checkMesh"
        moveDynamicMesh -case "$c" > "$c/log.move" 2>&1 || die "$c moveDynamicMesh"
    else
        decomposePar -case "$c" > "$c/log.decomposePar" 2>&1 || die "$c decomposePar"
        mpirun -np "$np" moveDynamicMesh -case "$c" -parallel > "$c/log.move" 2>&1 ||
            die "$c moveDynamicMesh"
    fi
    grep -q "displacement frame $frame" "$c/log.move" || die "$c frame not announced"
    echo "ran $variant $frame np$np"
}

for variant in split split-small whole static
do
    for frame in body inertial
    do
        for np in 1 4
        do
            run $variant $frame $np
        done
    done
done

# Zone interface forced onto processor boundaries (static case), with PCG/DIC
# and with GAMG; compare.py requires the points of the serial run
for solver in dic gamg
do
    c=$WORK/runs/cut-$solver-np4
    mkdir "$c" || die "$c"
    for d in 0 constant system
    do
        cp -r "$WORK/runs/static-body-np1/$d" "$c/$d" || die "$c"
    done
    if [ $solver = gamg ]
    then
        sed -i 's/solver  *PCG;/solver GAMG;/; s/preconditioner  *DIC;/smoother DICGaussSeidel;/' "$c/system/fvSolution"
    fi
    PYTHONDONTWRITEBYTECODE=1 python3 "$TEST/cut.py" "$c" || die "$c cut.py"
    decomposePar -case "$c" > "$c/log.decomposePar" 2>&1 || die "$c decomposePar"
    mpirun -np 4 moveDynamicMesh -case "$c" -parallel > "$c/log.move" 2>&1 ||
        die "$c moveDynamicMesh"
    echo "ran cut $solver"
done

# The deprecated solver name, with its own coefficients dictionary, one step:
# same points as with the new name
c=$WORK/runs/old-name
mkdir "$c" || die "$c"
for d in 0 constant system
do
    cp -r "$WORK/runs/split-body-np1/$d" "$c/$d" || die "$c"
done
sed -i 's/^motionSolver .*/motionSolver        solidBodyDisplacementLaplacianZone;/; s/^rotorMotionCoeffs/solidBodyDisplacementLaplacianZoneCoeffs/' "$c/constant/dynamicMeshDict"
sed -i 's/^endTime .*/endTime         0.25;/' "$c/system/controlDict"
moveDynamicMesh -case "$c" > "$c/log.move" 2>&1 || die "$c moveDynamicMesh"
grep -q "motionSolver solidBodyDisplacementLaplacianZone is deprecated" "$c/log.move" || die "old name: no warning"
cmp "$c/0.25/polyMesh/points" "$WORK/runs/split-body-np1/0.25/polyMesh/points" || die "old name: points differ"
echo "ran old name"

# An unknown word must stop the run with a fatal IO error
c=$WORK/runs/bogus
mkdir "$c" || die "$c"
for d in 0 constant system
do
    cp -r "$WORK/runs/split-body-np1/$d" "$c/$d" || die "$c"
done
sed -i 's/displacementFrame .*/displacementFrame   bogus;/' "$c/constant/dynamicMeshDict"
moveDynamicMesh -case "$c" > "$c/log.move" 2>&1
rc=$?
sed -n '/FOAM FATAL/,/FOAM exiting/p' "$c/log.move" | tee "$WORK/results/bogus.txt"
echo "bogus exit code: $rc"
[ "$rc" != 0 ] || die "bogus accepted"
grep -q "FOAM FATAL IO ERROR" "$c/log.move" || die "bogus: not a fatal IO error"
grep -q "Unknown displacementFrame bogus" "$c/log.move" || die "bogus: other error"

python3 "$TEST/compare.py" "$WORK" > "$WORK/results/summary.txt" 2>&1
rc=$?
cat "$WORK/results/summary.txt"
[ "$rc" = 0 ] || die "compare.py (exit $rc)"
echo "ALL STEPS PASSED"
exit 0
