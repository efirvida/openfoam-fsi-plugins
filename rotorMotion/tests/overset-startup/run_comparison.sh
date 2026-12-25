#!/bin/bash
#SBATCH --job-name=overset-t1
#SBATCH --partition=sequana_cpu_dev
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --time=00:15:00
# Stock dynamicOversetFvMesh against rotorOversetFvMesh, both with motionSolver
# rotorMotion, and one step with the deprecated type names.
# usage: sbatch --chdir=WORK --output=WORK/job-%j.out run_comparison.sh WORK
# WORK/src holds a copy of rotorMotion, this test directory included.
WORK=$(realpath "${1:?usage: run_comparison.sh WORK}")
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

SRC=$WORK/src
TEST=$SRC/rotorMotion/tests/overset-startup
mkdir -p "$FOAM_USER_LIBBIN" "$WORK/runs" "$WORK/results"
"$SRC/rotorMotion/Allwmake" > "$WORK/results/build.log" 2>&1
[ -f "$FOAM_USER_LIBBIN/librotorMotion.so" ] || { echo "build failed, see results/build.log"; exit 1; }
ls -l "$FOAM_USER_LIBBIN"
STATUS=$WORK/results/status.tsv
: > "$STATUS"

prepare()   # run inside the case directory
{
    blockMesh > log.blockMesh 2>&1 &&
    topoSet > log.topoSet 2>&1 &&
    subsetMesh box -patch hole -overwrite > log.subsetMesh 2>&1 &&
    topoSet > log.topoSet2 2>&1 &&
    cp -r 0.orig 0 &&
    setFields > log.setFields 2>&1 &&
    checkMesh > log.checkMesh0 2>&1
}

solve()     # name np
{
    local rc
    if [ "$2" = 1 ]
    then
        timeout 120 overPimpleDyMFoam > log.solver 2>&1; rc=$?
        checkMesh -latestTime > log.checkMesh 2>&1
    else
        decomposePar -cellDist > log.decomposePar 2>&1 || { echo -e "$1\tdecomposePar-failed" >> "$STATUS"; return; }
        timeout 120 mpirun -np "$2" overPimpleDyMFoam -parallel > log.solver 2>&1; rc=$?
        timeout 120 mpirun -np "$2" checkMesh -latestTime -parallel > log.checkMesh 2>&1
    fi
    echo -e "$1\t$rc" >> "$STATUS"
}

# Control: the unmodified stock tutorial
cp -r "$WM_PROJECT_DIR/tutorials/incompressible/overPimpleDyMFoam/rotatingSquare" "$WORK/runs/control-tutorial"
(cd "$WORK/runs/control-tutorial" && sed -i 's/^endTime .*/endTime 0.01;/' system/controlDict && prepare && solve control-tutorial 1)

# mesh(wrapper|stock) disp(rigid|deformed) np [method] [laminar|kEpsilon] [suffix]
run()
{
    local mesh=$1 disp=$2 np=$3 method=${4:-cellVolumeWeight} turb=${5:-laminar}
    local name=$1-$2-np$3${6:+-$6} c cls lib n d
    case $np in 1) n="(1 1 1)";; 2) n="(2 1 1)";; 4) n="(2 2 1)";; esac
    case $disp in rigid) d="(0 0 0)";; deformed) d="(2e-05 1e-05 0)";; esac
    case $mesh in
        wrapper) cls=rotorOversetFvMesh; lib=;;
        stock)   cls=dynamicOversetFvMesh; lib=overset;;
    esac
    c=$WORK/runs/$name
    cp -r "$TEST/case" "$c"
    sed -i "s/@MESH@;/$cls;/" "$c/constant/dynamicMeshDict"
    sed -i "s/@MESHLIB@ /$lib /" "$c/system/controlDict"
    sed -i "s/@METHOD@;/$method;/" "$c/system/fvSchemes"
    sed -i "s/@BODYDISP@;/$d;/" "$c/0.orig/pointDisplacement"
    sed -i "s/@NP@;/$np;/; s/@N@;/$n;/" "$c/system/decomposeParDict"
    if [ "$turb" = kEpsilon ]
    then
        sed -i 's/^simulationType .*/simulationType RAS;\n\nRAS\n{\n    RASModel kEpsilon;\n    turbulence on;\n}/' "$c/constant/turbulenceProperties"
    fi
    case ${6:-} in
        diagonalPrecond*) sed -i '0,/preconditioner  DIC;/s//preconditioner  diagonal;/' "$c/system/fvSolution";;
    esac
    case ${6:-} in
        displacementLaplacian*) sed -i 's/^motionSolver .*/motionSolver    displacementLaplacian;/; s/^rotorMotionCoeffs/displacementLaplacianCoeffs/' "$c/constant/dynamicMeshDict";;
    esac
    case ${6:-} in
        gamg) sed -i '0,/solver  *PCG;/s//solver          GAMG;/; 0,/preconditioner  DIC;/s//smoother        DICGaussSeidel;/' "$c/system/fvSolution";;
    esac
    case ${6:-} in valgrind) sed -i 's/^endTime .*/endTime 0.001;/' "$c/system/controlDict";; esac
    (
        cd "$c" || exit
        if ! prepare
        then
            echo -e "$name\tprepare-failed" >> "$STATUS"
        elif [ "${6:-}" = valgrind ]
        then
            timeout 300 valgrind --num-callers=25 --log-file=vg.log overPimpleDyMFoam > log.solver 2>&1
            echo -e "$name\t$?" >> "$STATUS"
        else
            solve "$name" "$np"
        fi
    )
}

for np in 1 2 4
do
    for disp in rigid deformed
    do
        for mesh in wrapper stock
        do
            run $mesh $disp $np
        done
    done
done
for mesh in wrapper stock
do
    run $mesh rigid 1 cellVolumeWeight kEpsilon kEpsilon
    run $mesh rigid 4 cellVolumeWeight kEpsilon kEpsilon
    run $mesh rigid 1 inverseDistance laminar inverseDistance
    run $mesh deformed 1 cellVolumeWeight laminar valgrind
    run $mesh deformed 1 cellVolumeWeight laminar diagonalPrecond
    run $mesh deformed 4 cellVolumeWeight laminar diagonalPrecond
    run $mesh deformed 1 cellVolumeWeight laminar gamg
    run $mesh deformed 4 cellVolumeWeight laminar gamg
    run $mesh deformed 1 cellVolumeWeight laminar displacementLaplacian
    # same input again: does a run repeat itself?
    run $mesh deformed 1 cellVolumeWeight laminar diagonalPrecondRepeat
done

# Deprecated names: one step, each must start and warn. Kept out of status.tsv,
# which compare.py pairs as wrapper against stock.
c=$WORK/runs/old-names
cp -r "$TEST/case" "$c"
sed -i 's/@MESH@;/dynamicOversetZoneDisplacementFvMesh;/; s/^motionSolver .*/motionSolver    solidBodyDisplacementLaplacianZone;/; s/^rotorMotionCoeffs/solidBodyDisplacementLaplacianZoneCoeffs/' "$c/constant/dynamicMeshDict"
sed -i 's/@MESHLIB@ /overset /; s/^endTime .*/endTime         0.0002;/' "$c/system/controlDict"
sed -i 's/@METHOD@;/cellVolumeWeight;/' "$c/system/fvSchemes"
sed -i 's/@BODYDISP@;/(0 0 0);/' "$c/0.orig/pointDisplacement"
sed -i 's/@NP@;/1;/; s/@N@;/(1 1 1);/' "$c/system/decomposeParDict"
if (cd "$c" && prepare && timeout 120 overPimpleDyMFoam > log.solver 2>&1) &&
    grep -q "dynamicFvMesh dynamicOversetZoneDisplacementFvMesh is deprecated" "$c/log.solver" &&
    grep -q "motionSolver solidBodyDisplacementLaplacianZone is deprecated" "$c/log.solver"
then
    echo "old names: PASS"
else
    echo "old names: FAIL, see $c/log.solver"
fi | tee "$WORK/results/old-names.txt"

python3 "$TEST/compare.py" "$WORK" | tee "$WORK/results/summary.txt"
rc=0
grep -q "old names: PASS" "$WORK/results/old-names.txt" || rc=1
# Every run must end normally, except the known failures of the OpenFOAM build
# (inverseDistance stencil) and the valgrind runs
while IFS=$'\t' read -r name status
do
    case $name in control-tutorial|*-inverseDistance|*-valgrind) continue;; esac
    [ "$status" = 0 ] || { echo "FAIL $name: exit $status"; rc=1; }
done < "$STATUS"
# Both mesh classes must give the same fields
python3 "$TEST/same_classes.py" "$WORK" > "$WORK/results/same-classes.txt" 2>&1 || rc=1
cat "$WORK/results/same-classes.txt"
exit $rc
