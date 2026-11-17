#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# IEA ASM-MESH FSI smoke: the same short run with the area-uniform and the
# pressure-weighted export (odd/tasks/fsi-surface-pressure-forces.md, T7),
# one-way (the dummy solid applies a zero rigid motion, the rotor spins), then
# per run `check_coupling.py --conservation --co-rotate --elements` (force sum,
# moment and per-element patches in the rotor's frame at the matched CSV time;
# NOT --rigid: the displacement is zero by design) and
# `validation/tools/compare_fsi_exports.py` uniform vs pressure.
#
#   sbatch -p sequana_cpu_dev --ntasks=96 \
#     --export=ALL,TEMPLATE=<iea run>,OUT=<dir>,LIB_DIR=<turbinesFoam lib dir>,ADAPTER_DIR=<adapter lib dir> \
#     scripts/slurm/iea-smoke.slurm
#
# Optional: STEPS (default 8 time steps), TABLES (default iea15mw/data/airfoil-cp),
# MODES (default "uniform pressure"), RHO (blade rho, default 1: incompressible,
# `rho` not set), ROTOR_ORIGIN (default 0,0,0), ROTOR_AXIS (default 0,-1,0).
# CONTRACT=femshell (default legacy, unchanged): the fem-shell contract (S8/S10/S11,
# T7 live integration). prepare_iea_case.sh wires blade 1 (frame f, ROOT_OFFSET =
# hub radius, default 3.97), blades 2/3 copy its deformation, and the dummy runs
# `--contract femshell --omega OMEGA --theta0 THETA0` (rad/s, rad; default the rated
# 7.518 rpm and 0) so Theta drives the rotor. Checks per run: `check_coupling.py
# --contract femshell --force-lag 1 --relaxed-displacement` and check_theta_follow.py
# (turbine azimuth vs Theta; COUPLING=explicit selects the parallel-explicit variant); compare_fsi_exports.py is legacy-only (it reads the
# legacy solid trace) and is skipped.
# DUMMY_EXTRA (femshell): extra dummy arguments, e.g. "--kspring 1e-4".
# Submit from the fsi-smoke directory.
#SBATCH --job-name=iea-fsi-smoke
#SBATCH --time=00:20:00
#SBATCH --no-requeue
set -e -u
HARNESS="${SLURM_SUBMIT_DIR:-$(cd "${0%/*}/../.." && pwd)}"
TEMPLATE="${TEMPLATE:?TEMPLATE (rendered IEA asm-mesh run) required}"
OUT="${OUT:?OUT (output directory) required}"
LIB_DIR="${LIB_DIR:?LIB_DIR (libturbinesFoam.so directory) required}"
ADAPTER_DIR="${ADAPTER_DIR:?ADAPTER_DIR (libpreciceAdapterFunctionObject.so directory) required}"
STEPS="${STEPS:-8}"
CONTRACT="${CONTRACT:-legacy}"
ROOT_OFFSET="${ROOT_OFFSET:-3.97}"
THETA0="${THETA0:-0}"
OMEGA="${OMEGA:-$(awk 'BEGIN { printf "%.10g", 7.518 * 2 * 3.14159265358979 / 60 }')}"
COUPLING="${COUPLING:-implicit}"
export CONTRACT ROOT_OFFSET COUPLING
export KERNEL="${KERNEL:-}" MESHFACTOR="${MESHFACTOR:-}"
MODES="${MODES:-uniform pressure}"
VENV="${VENV:-/scratch/leahk/eduardo.donestevez/venv}"

set +u
module purge
module load openfoam/v2506_openmpi-4.1.4_gnu
set -u
export WM_ARCH=linux64 WM_COMPILER=Gcc WM_COMPILE_OPTION=Opt WM_PRECISION_OPTION=DP WM_LABEL_SIZE=64 WM_OPTIONS=linux64GccDPInt64Opt
# the OpenFOAM bashrc reads unset variables: source it without -u
set +u
# shellcheck disable=SC1091
. "$WM_PROJECT_DIR/etc/bashrc" || true
set -u
export LD_LIBRARY_PATH="/scratch/app/gcc/14.2.0/lib64:$LIB_DIR:$ADAPTER_DIR:$VENV/lib64:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib:$WM_PROJECT_DIR/platforms/$WM_OPTIONS/lib/sys-openmpi:$LD_LIBRARY_PATH"

DT=$(sed -n 's/^deltaT \([0-9.eE+-]*\);.*/\1/p' "$TEMPLATE/system/controlDict")
MAXTIME=$(awk -v n="$STEPS" -v dt="$DT" 'BEGIN { printf "%.10g", n*dt }')
mkdir -p "$OUT"
for mode in $MODES; do
    run="$OUT/$mode"
    sh "$HARNESS/scripts/prepare_iea_case.sh" "$TEMPLATE" "$run" "$mode" ${TABLES:+"$TABLES"}
    if [ "$CONTRACT" = femshell ]; then
        DUMMY_RUN_ARGS="--contract femshell --omega $OMEGA --theta0 $THETA0 ${DUMMY_EXTRA:-}"
    else
        DUMMY_RUN_ARGS="--rigid 0,0,0,0,0,1,0,0,0,0"
    fi
    RANKS="${SLURM_NTASKS:-1}" DUMMY_ARGS="$DUMMY_RUN_ARGS" \
        sh "$HARNESS/scripts/run_case.sh" "$run" "$MAXTIME"
    rm -rf "$run"/processor*
done

# Checks after the runs: the uniform station CSV carries no pivots/moments, so
# its element checks take the pivots from the pressure run (when present)
RHO="${RHO:-1}"
ROTOR_ORIGIN="${ROTOR_ORIGIN:-0,0,0}"
ROTOR_AXIS="${ROTOR_AXIS:-0,-1,0}"
TOOLS="$(cd "$HARNESS/../tools" && pwd)"
FAILED=0
if [ "$CONTRACT" = femshell ]; then
    for mode in $MODES; do
        run="$OUT/$mode"
        python3 "$HARNESS/scripts/check_coupling.py" "$run" --contract femshell --force-lag 1 --relaxed-displacement --tol-rel 1e-5 \
            > "$run/log.check_coupling" 2>&1 \
            || { echo "check_coupling failed for $mode (see $run/log.check_coupling)"; FAILED=1; }
        # explicit: the fluid applies the Theta of the previous window (lag 1); implicit:
        # the first window reads the initial Theta and Aitken leaves ~1e-3 deg unconverged
        if [ "$COUPLING" = explicit ]; then THETA_ARGS="--lag 1"; else THETA_ARGS="--skip 1 --tol-deg 1e-2"; fi
        # shellcheck disable=SC2086
        python3 "$HARNESS/scripts/check_theta_follow.py" "$run" $THETA_ARGS \
            > "$run/log.check_theta_follow" 2>&1 \
            || { echo "check_theta_follow failed for $mode (see $run/log.check_theta_follow)"; FAILED=1; }
    done
    echo "iea-smoke: done in $OUT ($CONTRACT contract, checks failed: $FAILED)"
    exit "$FAILED"
fi
for mode in $MODES; do
    run="$OUT/$mode"
    pivots=""
    if [ "$mode" != pressure ] && [ -d "$OUT/pressure/postProcessing/bladeSurface" ]; then
        pivots="--pivots-from $OUT/pressure/postProcessing/bladeSurface"
    fi
    # shellcheck disable=SC2086
    python3 "$HARNESS/scripts/check_coupling.py" "$run" --conservation --co-rotate \
        --elements "$run/postProcessing/bladeSurface" $pivots \
        --rho "$RHO" --origin "$ROTOR_ORIGIN" --axis "$ROTOR_AXIS" \
        > "$run/log.check_coupling" 2>&1 \
        || { echo "check_coupling failed for $mode (see $run/log.check_coupling)"; FAILED=1; }
done
case " $MODES " in
    *" uniform "*" pressure "*)
        python3 "$TOOLS/compare_fsi_exports.py" "$OUT/uniform" "$OUT/pressure" \
            --origin "$ROTOR_ORIGIN" --axis "$ROTOR_AXIS" --csv "$OUT/compare_fsi_exports.csv" \
            > "$OUT/log.compare_fsi_exports" 2>&1 \
            || { echo "compare_fsi_exports failed (see $OUT/log.compare_fsi_exports)"; FAILED=1; }
        ;;
esac
echo "iea-smoke: done in $OUT (checks failed: $FAILED)"
exit "$FAILED"
