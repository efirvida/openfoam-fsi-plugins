#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Prepare one IEA ASM-MESH FSI smoke run from a rendered IEA run directory.
#
# Usage:
#   prepare_iea_case.sh <template-run> <run-dir> uniform|pressure [tables-dir]
#
# <template-run> is a rendered IEA-15/22 asm-mesh run (system/ with
# fvOptions, controlDict, decomposeParDict; constant/ or a link to it, whose
# parent holds 0.org), e.g. iea15mw/runs/t16-profile-asm-mesh. The new run
# links the template's constant/ (the mesh is not copied), copies system/ and
# 0.org (relative #include paths anchored to the template), starts from time 0 and wires blade1 to the dummy solid with
# wire_case.py --blades 1 --keep-unwired (all three blades stay in the flow).
# 'pressure' adds forceDistribution pressure with the per-station tables of
# tables-dir (default iea15mw/data/airfoil-cp). The preCICE time window is set
# to the case deltaT. Run it afterwards with run_case.sh (RANKS, DUMMY_ARGS).
#
# Environment: CONTRACT=legacy (default, unchanged) | femshell. femshell wires
# the fem-shell contract (wire_case.py --contract femshell: blade 1 coupled in
# the blade frame f, blades 2/3 copy its deformation, fsiRotor, preCICE config
# precice-config-femshell.xml) and needs ROOT_OFFSET, the hub radius in m
# (surfaceRootOffset, e.g. 3.97 for the IEA-15 blade STL of the fem-shell mesher).
# COUPLING=implicit (default: the contract's parallel-implicit + Aitken) | explicit
# (femshell only: parallel-explicit, no iterations; a smoke variant for turbine
# sources that cannot be re-iterated within a window).
# KERNEL=cosine|cosineConservative|gaussian [MESHFACTOR=x] (femshell only): the
# blade surface kernel entries added to blade1, replacing the kernel line of the
# template (default: none, the template's kernel, cosineConservative for the
# generated IEA asm-mesh twins). BLADE_ENTRIES="writeNodePerf true;" adds extra
# blade-level entries (any mode). The plain cosine kernel over-deposits 1.4-1.6x on
# the IEA mesh (T7 diagnosis, T16 measurement, see the odd task log).
set -e -u
TEMPLATE="${1:?usage: prepare_iea_case.sh <template-run> <run-dir> uniform|pressure [tables-dir]}"
RUN="${2:?missing run-dir}"
MODE="${3:?missing mode (uniform|pressure)}"
HARNESS="$(cd "${0%/*}/.." && pwd)"
TABLES="${4:-$HARNESS/../iea15mw/data/airfoil-cp}"

CONTRACT="${CONTRACT:-legacy}"
ROOT_OFFSET="${ROOT_OFFSET:-}"
case "$CONTRACT" in
    legacy|femshell) ;;
    *) echo "prepare_iea_case.sh: unknown CONTRACT '$CONTRACT' (legacy|femshell)" >&2; exit 2 ;;
esac
KERNEL="${KERNEL:-}"
MESHFACTOR="${MESHFACTOR:-}"
if [ -n "$KERNEL" ] || [ -n "$MESHFACTOR" ]; then
    if [ "$CONTRACT" != femshell ]; then
        echo "prepare_iea_case.sh: KERNEL is a CONTRACT=femshell option" >&2
        exit 2
    fi
    case "${KERNEL:-gaussian}" in
        cosine|cosineConservative|gaussian) ;;
        *) echo "prepare_iea_case.sh: unknown KERNEL '$KERNEL' (cosine|cosineConservative|gaussian)" >&2; exit 2 ;;
    esac
fi
COUPLING="${COUPLING:-implicit}"
case "$COUPLING" in
    implicit|explicit) ;;
    *) echo "prepare_iea_case.sh: unknown COUPLING '$COUPLING' (implicit|explicit)" >&2; exit 2 ;;
esac
if [ "$COUPLING" = explicit ] && [ "$CONTRACT" != femshell ]; then
    echo "prepare_iea_case.sh: COUPLING=explicit is a CONTRACT=femshell variant" >&2
    exit 2
fi
if [ "$CONTRACT" = femshell ] && [ -z "$ROOT_OFFSET" ]; then
    echo "prepare_iea_case.sh: CONTRACT=femshell needs ROOT_OFFSET (hub radius in m)" >&2
    exit 2
fi

case "$MODE" in
    uniform|pressure) ;;
    *) echo "prepare_iea_case.sh: unknown mode '$MODE' (uniform|pressure)" >&2; exit 2 ;;
esac
if [ -e "$RUN" ]; then
    echo "prepare_iea_case.sh: $RUN exists; refusing to overwrite" >&2
    exit 2
fi

CONSTANT="$(readlink -f "$TEMPLATE/constant")"
BASE="$(dirname "$CONSTANT")"
for f in "$TEMPLATE/system/fvOptions" "$TEMPLATE/system/controlDict" \
         "$TEMPLATE/system/decomposeParDict" "$CONSTANT/polyMesh/faces" "$BASE/0.org"; do
    if [ ! -e "$f" ]; then
        echo "prepare_iea_case.sh: missing $f" >&2
        exit 2
    fi
done

mkdir -p "$RUN"
cp -r "$TEMPLATE/system" "$RUN/system"
# the rendered fvOptions includes the polars relative to the template's system/
# ("../../../data/polars/..."): anchor them so the run may live anywhere
TSYS="$(cd "$TEMPLATE/system" && pwd)"
sed -i "s|#include \"\.\./|#include \"$TSYS/../|g" "$RUN/system/fvOptions"
ln -s "$CONSTANT" "$RUN/constant"
cp -r "$BASE/0.org" "$RUN/0.org"
sed -i 's/^startFrom .*/startFrom startTime;/; s/^startTime .*/startTime 0;/' "$RUN/system/controlDict"

WIRE_ARGS="--blades 1 --keep-unwired"
if [ "$CONTRACT" = femshell ]; then
    WIRE_ARGS="$WIRE_ARGS --contract femshell --root-offset $ROOT_OFFSET"
fi
if [ "$MODE" = pressure ]; then
    # shellcheck disable=SC2086  # WIRE_ARGS is a word list on purpose
    python3 "$HARNESS/scripts/wire_case.py" --run-dir "$RUN" $WIRE_ARGS \
        --pressure-tables "$TABLES"
else
    # shellcheck disable=SC2086
    python3 "$HARNESS/scripts/wire_case.py" --run-dir "$RUN" $WIRE_ARGS
fi

DT=$(sed -n 's/^deltaT \([0-9.eE+-]*\);.*/\1/p' "$RUN/system/controlDict")
sed -i "s/<time-window-size value=\"[0-9.eE+-]*\" \/>/<time-window-size value=\"${DT}\" \/>/" \
    "$RUN/precice-config.xml"
if [ -n "$KERNEL" ] || [ -n "$MESHFACTOR" ]; then
    entries="            kernel            ${KERNEL:-gaussian};"
    [ -n "$MESHFACTOR" ] && entries="$entries\n            meshFactor        $MESHFACTOR;"
    sed -i '/^ *kernel  */d' "$RUN/system/fvOptions"
    sed -i "/surfaceRootOffset/a\\$entries" "$RUN/system/fvOptions"
fi
if [ -n "${BLADE_ENTRIES:-}" ]; then
    # extra blade-level entries (e.g. "writeNodePerf true;"), after surfaceRootOffset
    # (inherited by blades 2/3); the line is written once per surfaceRootOffset match
    sed -i "/surfaceRootOffset/a\\            ${BLADE_ENTRIES}" "$RUN/system/fvOptions"
fi
if [ "$COUPLING" = explicit ]; then
    sed -i -e 's/parallel-implicit/parallel-explicit/g' \
        -e '/<max-iterations/d' -e '/<relative-convergence-measure/d' \
        -e '/<acceleration:aitken>/,/<\/acceleration:aitken>/d' "$RUN/precice-config.xml"
fi
echo "prepare_iea_case.sh: $MODE run ($CONTRACT contract) in $RUN (deltaT $DT, constant -> $CONSTANT)"
