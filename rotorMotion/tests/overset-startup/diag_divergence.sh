#!/bin/bash
#SBATCH --job-name=overset-div
#SBATCH --partition=sequana_cpu_dev
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --time=00:18:00
# Deformed case with a converged motion solve (tolerance 1e-30): where does the
# flow solver diverge, and does it depend on the library version, the motion
# solver, the mesh class or the decomposition?
# usage: sbatch --chdir=WORK --output=WORK/job-%j.out diag_divergence.sh WORK [OLDSRC]
# WORK/src holds a copy of rotorMotion; OLDSRC is an older rotorMotion tree
# built into WORK/lib-old (optional).
WORK=$(realpath "${1:?usage: diag_divergence.sh WORK [OLDSRC]}")
OLDSRC=${2:-}

export SCRATCH=/scratch/leahk/$USER
module load openfoam/v2506_openmpi-4.1.4_gnu
export WM_ARCH=linux64 WM_COMPILER=Gcc WM_COMPILE_OPTION=Opt
export WM_PRECISION_OPTION=DP WM_LABEL_SIZE=64 WM_OPTIONS=linux64GccDPInt64Opt
export WM_NCOMPPROCS=4
OF=$WM_PROJECT_DIR/platforms/$WM_OPTIONS
export PATH=$OF/bin:$PATH
TP=$(dirname "$WM_PROJECT_DIR")/ThirdParty-v2506/platforms/linux64GccDPInt64/lib
BASE=$OF/lib:$OF/lib/sys-openmpi:$TP:$LD_LIBRARY_PATH:$OF/lib/dummy
TEST=$WORK/src/rotorMotion/tests/overset-startup
mkdir -p "$WORK/runs" "$WORK/results" "$WORK/lib-new"

export FOAM_USER_LIBBIN=$WORK/lib-new
"$WORK/src/rotorMotion/Allwmake" > "$WORK/results/build-new.log" 2>&1
[ -f "$WORK/lib-new/librotorMotion.so" ] || { echo "new build failed"; exit 1; }
if [ -n "$OLDSRC" ]
then
    mkdir -p "$WORK/lib-old" "$WORK/src-old"
    cp -r "$OLDSRC" "$WORK/src-old/rotorMotion"
    export FOAM_USER_LIBBIN=$WORK/lib-old
    (cd "$WORK/src-old/rotorMotion" && ./Allclean > /dev/null 2>&1; ./Allwmake) > "$WORK/results/build-old.log" 2>&1
    [ -f "$WORK/lib-old/librotorMotion.so" ] || { echo "old build failed"; exit 1; }
fi

STATUS=$WORK/results/status.tsv
: > "$STATUS"

# name lib(new|old) mesh(wrapper|stock) motion(rotorMotion|displacementLaplacian) np n disp
run()
{
    local name=$1 lib=$2 mesh=$3 motion=$4 np=$5 n=$6 d=$7 c cls ml rc
    [ -d "$WORK/lib-$lib" ] || return
    case $mesh in
        wrapper) cls=rotorOversetFvMesh; ml=;;
        stock)   cls=dynamicOversetFvMesh; ml=overset;;
    esac
    c=$WORK/runs/$name
    cp -r "$TEST/case" "$c"
    sed -i "s/@MESH@;/$cls;/" "$c/constant/dynamicMeshDict"
    sed -i "s/@MESHLIB@ /$ml /" "$c/system/controlDict"
    sed -i "s/@METHOD@;/cellVolumeWeight;/" "$c/system/fvSchemes"
    sed -i "s/@BODYDISP@;/$d;/" "$c/0.orig/pointDisplacement"
    sed -i "s/@NP@;/$np;/; s/@N@;/$n;/" "$c/system/decomposeParDict"
    sed -i '0,/preconditioner  DIC;/s//preconditioner  diagonal;/; 0,/tolerance       1e-08;/s//tolerance       1e-30;/' "$c/system/fvSolution"
    if [ "$motion" = displacementLaplacian ]
    then
        sed -i 's/^motionSolver .*/motionSolver    displacementLaplacian;/; s/^rotorMotionCoeffs/displacementLaplacianCoeffs/' "$c/constant/dynamicMeshDict"
    fi
    (
        cd "$c" || exit
        export LD_LIBRARY_PATH=$WORK/lib-$lib:$BASE
        blockMesh > log.blockMesh 2>&1 && topoSet > log.topoSet 2>&1 &&
        subsetMesh box -patch hole -overwrite > log.subsetMesh 2>&1 &&
        topoSet > log.topoSet2 2>&1 && cp -r 0.orig 0 && setFields > log.setFields 2>&1 ||
            { echo -e "$name\tprepare-failed" >> "$STATUS"; exit; }
        if [ "$np" = 1 ]
        then
            timeout 100 overPimpleDyMFoam > log.solver 2>&1; rc=$?
        else
            decomposePar > log.decomposePar 2>&1
            timeout 100 mpirun -np "$np" overPimpleDyMFoam -parallel > log.solver 2>&1; rc=$?
            reconstructPar -time 0.0002:0.001 > log.reconstructPar 2>&1
        fi
        echo -e "$name\t$rc" >> "$STATUS"
    )
}

D="(2e-05 1e-05 0)"
run new-wrapper-np1      new wrapper rotorMotion 1 "(1 1 1)" "$D"
run new-wrapper-np2      new wrapper rotorMotion 2 "(2 1 1)" "$D"
run new-wrapper-np4      new wrapper rotorMotion 4 "(2 2 1)" "$D"
run new-wrapper-np4x     new wrapper rotorMotion 4 "(4 1 1)" "$D"
run new-wrapper-np4y     new wrapper rotorMotion 4 "(1 4 1)" "$D"
run new-stock-np4        new stock   rotorMotion 4 "(2 2 1)" "$D"
run old-wrapper-np1      old wrapper rotorMotion 1 "(1 1 1)" "$D"
run old-wrapper-np4      old wrapper rotorMotion 4 "(2 2 1)" "$D"
run stockDL-stock-np1    new stock   displacementLaplacian 1 "(1 1 1)" "$D"
run stockDL-stock-np4    new stock   displacementLaplacian 4 "(2 2 1)" "$D"
run stockDL-wrapper-np4  new wrapper displacementLaplacian 4 "(2 2 1)" "$D"
run rigid-wrapper-np1    new wrapper rotorMotion 1 "(1 1 1)" "(0 0 0)"
run rigid-wrapper-np4    new wrapper rotorMotion 4 "(2 2 1)" "(0 0 0)"

python3 "$TEST/divergence.py" "$WORK" | tee "$WORK/results/divergence.txt"
