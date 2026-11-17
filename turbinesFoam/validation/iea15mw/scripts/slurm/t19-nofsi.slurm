#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# fsi-surface-pressure-forces T19: one plain pimpleFoam (no FSI) IEA-15 run of
# the T17 template for ~2 rotor revolutions, model chosen by VARIANT.
#
#   cd turbinesFoam/validation/iea15mw
#   VARIANT=ASM-MESH sbatch -p sequana_cpu -J t19-asm-mesh scripts/slurm/t19-nofsi.slurm
#   VARIANT=ALM      sbatch -p sequana_cpu_bigmem -J t19-alm scripts/slurm/t19-nofsi.slurm
#   VARIANT=ASM      sbatch -p sequana_cpu_bigmem -J t19-asm scripts/slurm/t19-nofsi.slurm
#
# Env: VARIANT (ASM-MESH|ASM|ALM), STEPS (default 880 = 2.06 rev at dt 0.0187,
# 7.518 rpm), OUT (default runs-t19/<variant>), LIB_DIR (default runs-t19/lib,
# a private copy of the T10 library snapshot), TEMPLATE (default T17 template),
# STL (default runs/t7-femshell/stl/blade.stl, the fem-shell CLI STL; it is the
# template's own STL), KEEP_STATE (1 keeps processor*/ with the last two
# per-revolution writes so the run can be extended; default 0 removes them).
# Submit from turbinesFoam/validation/iea15mw. 20 rev (the ALM validation
# horizon): STEPS=8536 --time=24:00:00 (~13 h on 2
# whole bigmem nodes; asm-mesh must not be scattered, L33).
#SBATCH --ntasks=96
#SBATCH --time=10:00:00
#SBATCH --no-requeue
#SBATCH -e runs-t19/%x.%j.err
#SBATCH -o runs-t19/%x.%j.out
set -eu
PKG="${SLURM_SUBMIT_DIR:-$PWD}"
VARIANT="${VARIANT:?VARIANT required}"
STEPS="${STEPS:-880}"
LIB_DIR="${LIB_DIR:-$PKG/runs-t19/lib}"
TEMPLATE="${TEMPLATE:-$PKG/runs/t7-femshell/template-t17}"
STL="${STL:-$PKG/runs/t7-femshell/stl/blade.stl}"
label=$(echo "$VARIANT" | tr 'A-Z' 'a-z')
OUT="${OUT:-$PKG/runs-t19/$label}"

set +u
module purge
module load openfoam/v2506_openmpi-4.1.4_gnu
export WM_ARCH=linux64 WM_COMPILER=Gcc WM_COMPILE_OPTION=Opt WM_PRECISION_OPTION=DP WM_LABEL_SIZE=64 WM_OPTIONS=linux64GccDPInt64Opt
# shellcheck disable=SC1091
. "$WM_PROJECT_DIR/etc/bashrc" || true
export LD_LIBRARY_PATH="/scratch/app/gcc/14.2.0/lib64:$LIB_DIR:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib/sys-openmpi:$LD_LIBRARY_PATH"
set -u

# only the asm-mesh variant carries a surface: bladeRoot frame as the template;
# ALM/ASM have no surfaceGeometry, so they get no surface entries
frame="--frame canonical"
[ "$VARIANT" = ASM-MESH ] && frame="--frame bladeRoot --root-offset 3.97"
# shellcheck disable=SC2086
python3 "$PKG/../fsi-smoke/scripts/prepare_iea_nofsi.py" "$TEMPLATE" "$OUT" \
    --stl "$STL" $frame --variant "$VARIANT" --steps "$STEPS"
cd "$OUT"
# one write per revolution (7.98 s), keep two: the history is in postProcessing
sed -i -E 's/^writeInterval .*/writeInterval 7.98;/; s/^purgeWrite .*/purgeWrite 2;/' system/controlDict
sed -i "s/^numberOfSubdomains .*/numberOfSubdomains ${SLURM_NTASKS:-96};/" system/decomposeParDict
cp -r 0.org 0
decomposePar -force > log.decomposePar 2>&1
mpirun -np "${SLURM_NTASKS:-96}" pimpleFoam -parallel > log.pimpleFoam 2>&1 && rc=0 || rc=$?
echo "$VARIANT: pimpleFoam exit $rc, steps $(grep -c '^Time = ' log.pimpleFoam)"
[ "${KEEP_STATE:-0}" = 1 ] || rm -rf processor*
exit $rc
