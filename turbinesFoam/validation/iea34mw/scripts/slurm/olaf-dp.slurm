#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# IEA 3.4-130-RWT -- OpenFAST + OLAF (double precision) production reference at the rated
# point: the guideline setup `openfast_iea34.py setup --wake olaf` builds (1223 near-wake
# panels, 612 free, 20.4 wake revolutions + 4 revolutions averaged, dt 0.08652 s = 1463 steps,
# no shaft tilt, tower on). Counterpart of iea22mw/scripts/slurm/olaf-dp.slurm.
#
# One task: the OpenFAST build is serial (no OpenMP, OLAF uses the particle tree) so extra
# cores would idle. Time: the first 400 steps took 255 s on the login node (sizing run,
# README "OpenFAST reference"); with the IEA-22 growth shape (4.0-5.2 h for 917 s at step 411)
# that extrapolates to 1.1-1.4 h; request 4 h. `--ntasks` only, no --nodes/--mem.
#
#   cd turbinesFoam/validation/iea34mw
#   OLAF_RUN_DIR=runs/iea34mw-olaf-dp sbatch scripts/slurm/olaf-dp.slurm
#
# Afterwards (login node): import the block into analysis/spanwise-references.csv
#   python3 -I scripts/import_olaf_reference.py runs/iea34mw-olaf-dp --source olaf-fvw
#
# Smoke/sizing: OLAF_TMAX_STEPS=N stops after N steps (not a result, never imported).
#SBATCH -p sequana_cpu
#SBATCH --ntasks=1
#SBATCH --time=04:00:00
#SBATCH --no-requeue
#SBATCH -J iea34mw-olaf-dp
#SBATCH -e %j.err
#SBATCH -o %j.out

set -eu
cd "${SLURM_SUBMIT_DIR:-$PWD}"

PYTHON=${PYTHON:-/scratch/leahk/eduardo.donestevez/venv/bin/python}
: "${OLAF_RUN_DIR:?run directory, e.g. runs/iea34mw-olaf-dp}"
if [ -e "$OLAF_RUN_DIR" ]; then
    echo "ERROR: $OLAF_RUN_DIR exists; the reference starts from scratch" >&2
    exit 2
fi
export OPENFAST_BIN="${OPENFAST_BIN:-/scratch/leahk/eduardo.donestevez/openfast-5.0.0-dp/bin/openfast}"
if [ ! -x "$OPENFAST_BIN" ]; then
    echo "ERROR: OpenFAST binary not found/executable: $OPENFAST_BIN" >&2
    exit 3
fi
# generic wall-clock sampler of the IEA-22 package (no turbine constants in it)
OLAF_TRACE="${OLAF_TRACE:-../iea22mw/scripts/olaf_trace.py}"
export OMP_NUM_THREADS=1
# gfortran buffers stdout when redirected; unbuffered, run.log carries the "Time: t of tmax" progress.
export GFORTRAN_UNBUFFERED_PRECONNECTED=y

parent="$(dirname "$OLAF_RUN_DIR")"
name="$(basename "$OLAF_RUN_DIR")"
"$PYTHON" -I scripts/openfast_iea34.py setup "$parent" --wake olaf --name "$name"
if [ -n "${OLAF_TMAX_STEPS:-}" ]; then
    "$PYTHON" -I "$OLAF_TRACE" truncate "$OLAF_RUN_DIR" "$OLAF_TMAX_STEPS"
fi

echo "=== IEA-3.4 OLAF-DP in ${OLAF_RUN_DIR} ($(date '+%H:%M:%S')) ==="
rc=0
if [ -n "${OLAF_TMAX_STEPS:-}" ]; then
    # Sizing run: OpenFAST only (a truncated run has nothing to extract).
    (cd "$OLAF_RUN_DIR" && exec "$OPENFAST_BIN" ./*.fst > run.log 2>&1) &
else
    # `run` executes OpenFAST, then extracts metrics.json / spanwise.csv.
    "$PYTHON" -I scripts/openfast_iea34.py run "$OLAF_RUN_DIR" --openfast "$OPENFAST_BIN" &
fi
pid=$!
"$PYTHON" -I "$OLAF_TRACE" sample "$OLAF_RUN_DIR/run.log" "$OLAF_RUN_DIR/wall-trace.csv" "$pid" &
sampler=$!
wait "$pid" || rc=$?
kill "$sampler" 2>/dev/null || true
echo "=== terminado con rc=${rc} ($(date '+%H:%M:%S')) ==="
exit "$rc"
