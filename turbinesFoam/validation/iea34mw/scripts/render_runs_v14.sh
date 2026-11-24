#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Render (and optionally mesh) the four IEA 3.4-130-RWT 20-revolution cases of the
# multi-geometry validation (odd/tasks/validation-report.md T15, L13): {ALM, ASM} x
# {ring, point} velocity sampling, all with the Phase VI production model definition
# v1.4 (Dag & Sorensen tip, Glauert root, F_Cl near-tip correction, eps rule default,
# no dynamic stall, no rotational augmentation, tower on, nacelle/hub off).
#
#   cd turbinesFoam/validation/iea34mw
#   bash scripts/render_runs_v14.sh            # render the four case skeletons
#   MESH=1 bash scripts/render_runs_v14.sh     # + blockMesh, snappyHexMesh, topoSet, checkMesh
#
# Case directories: ${RUNS_DIR:-runs-v14}/20rev-{alm,asm}-{ring,point}; an existing
# directory is skipped, never overwritten. The platform is the frozen "L2" platform of
# the IEA-15 reference (scripts/slurm of iea15mw): 96 ranks (simple 4 6 4), domain
# 3 / 7 / 3 D, base cell D/32, snappy level 2 (R/64 in the rotor disk), dt = 0.95 cell
# per tip step (generator rule, ``--dt-factor 1``), output once per revolution.
# ``ring``: 16 samples on a ring of 3.3 eps; ``point``: radius 0 (Phase VI production).
#
# MESH=1 needs the OpenFOAM environment of AGENTS.md ("Building on SDumont"); the mesh
# takes ~3 min per case on one core (blockMesh 36 s, snappyHexMesh ~140 s).
set -eu
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
pkg="$(dirname "$here")"
cd "$pkg"
PYTHON="${PYTHON:-python3}"
runs="${RUNS_DIR:-runs-v14}"
revs="${END_REVS:-20}"

common=(--mesh coarse --snappy on --snappy-level 2 --ranks 96
    --decomp-method simple --decomp-n "4 6 4"
    --domain-upstream 3 --domain-downstream 7 --domain-lateral 3
    --dt-factor 1.0
    --end-effects on --root-effects on --tip-effects off --tip-correction on
    --near-tip-correction on
    --end-revs "$revs" --write-interval-deg 360)

mesh_case() {
    local dir="$1"
    (
        cd "$dir"
        blockMesh > log.blockMesh 2>&1
        snappyHexMesh -overwrite > log.snappyHexMesh 2>&1
        topoSet > log.topoSet 2>&1
        checkMesh > log.checkMesh 2>&1 || echo "WARNING: checkMesh reported problems in $dir" >&2
        grep -E "^ *cells:" log.checkMesh
    )
}

for model in alm asm; do
    for sampling in ring point; do
        dir="$runs/20rev-$model-$sampling"
        if [ -e "$dir" ]; then
            echo "EXISTS $dir: skipped" >&2
            continue
        fi
        sample_args=()
        if [ "$model" = asm ]; then
            sample_args+=(--n-chordwise 5)
        fi
        if [ "$sampling" = ring ]; then
            sample_args+=(--velocity-sample-radius 3.3 --n-velocity-samples 16)
        else
            sample_args+=(--velocity-sample-radius 0)
        fi
        mkdir -p "$runs"
        log="$runs/render-$model-$sampling.log"
        "$PYTHON" -I tools/generate_case.py --case-dir "$dir" --model "$model" \
            "${common[@]}" "${sample_args[@]}" > "$log" 2>&1 || {
            tail -20 "$log" >&2
            echo "ERROR: rendering $dir failed" >&2
            exit 3
        }
        echo "rendered $dir"
        if [ "${MESH:-0}" = 1 ]; then
            mesh_case "$dir"
        fi
    done
done
