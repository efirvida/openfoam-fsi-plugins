#!/bin/bash
#SBATCH --job-name=overset-t1-diag
#SBATCH --partition=sequana_cpu_dev
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --time=00:18:00
# The unmodified stock tutorial only: does it run, with which stencil method,
# and where is the first invalid memory access?  usage: diagnose.sh WORK
WORK=$(realpath "${1:?usage: diagnose.sh WORK}")
export SCRATCH=/scratch/leahk/$USER
module load openfoam/v2506_openmpi-4.1.4_gnu
OF=$WM_PROJECT_DIR/platforms/linux64GccDPInt64Opt
export PATH=$OF/bin:$PATH
export LD_LIBRARY_PATH=$OF/lib:$OF/lib/sys-openmpi:$LD_LIBRARY_PATH:$OF/lib/dummy
mkdir -p "$WORK/diag"
cd "$WORK/diag" || exit

for m in inverseDistance trackingInverseDistance cellVolumeWeight valgrind
do
    c=$PWD/$m
    cp -r "$WM_PROJECT_DIR/tutorials/incompressible/overPimpleDyMFoam/rotatingSquare" "$c"
    (
        cd "$c" || exit
        sed -i 's/^endTime .*/endTime 0.003;/' system/controlDict
        [ $m = valgrind ] || sed -i "s/\(method  *\)inverseDistance;/\1$m;/" system/fvSchemes
        blockMesh > log.blockMesh && topoSet > log.topoSet &&
        subsetMesh box -patch hole -overwrite > log.subsetMesh &&
        topoSet > log.topoSet2 && cp -r 0.orig 0 && setFields > log.setFields || exit
        if [ $m = valgrind ]
        then
            timeout 800 valgrind --num-callers=25 --log-file=vg.log overPimpleDyMFoam > log.solver 2>&1
        else
            timeout 120 overPimpleDyMFoam > log.solver 2>&1
        fi
        echo "$m rc=$? steps=$(grep -c '^Time = ' log.solver) last=$(grep '^Time = ' log.solver | tail -n 1)"
    )
done
grep -m1 -A40 -E "Invalid (read|write|free)|Mismatched" valgrind/vg.log
grep "ERROR SUMMARY" valgrind/vg.log
