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
set -e -u
TEMPLATE="${1:?usage: prepare_iea_case.sh <template-run> <run-dir> uniform|pressure [tables-dir]}"
RUN="${2:?missing run-dir}"
MODE="${3:?missing mode (uniform|pressure)}"
HARNESS="$(cd "${0%/*}/.." && pwd)"
TABLES="${4:-$HARNESS/../iea15mw/data/airfoil-cp}"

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

if [ "$MODE" = pressure ]; then
    python3 "$HARNESS/scripts/wire_case.py" --run-dir "$RUN" --blades 1 --keep-unwired \
        --pressure-tables "$TABLES"
else
    python3 "$HARNESS/scripts/wire_case.py" --run-dir "$RUN" --blades 1 --keep-unwired
fi

DT=$(sed -n 's/^deltaT \([0-9.eE+-]*\);.*/\1/p' "$RUN/system/controlDict")
sed -i "s/<time-window-size value=\"[0-9.eE+-]*\" \/>/<time-window-size value=\"${DT}\" \/>/" \
    "$RUN/precice-config.xml"
echo "prepare_iea_case.sh: $MODE run in $RUN (deltaT $DT, constant -> $CONSTANT)"
