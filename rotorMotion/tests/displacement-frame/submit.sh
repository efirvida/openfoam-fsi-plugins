#!/bin/sh
# Copy rotorMotion, this test included, to a NEW directory on SDumont and submit.
# usage: submit.sh [remote-work-dir]   (default /scratch/leahk/$USER/frame-t3)
set -e -u
cd "${0%/*}/../../.." || exit
HOST=${HOST:-login.sdumont.lncc.br}
# shellcheck disable=SC2016
WORK=${1:-'/scratch/leahk/$USER/frame-t3'}
T=rotorMotion/tests/displacement-frame
# shellcheck disable=SC2029
tar cf - --exclude=lnInclude --exclude='linux64*' --exclude=__pycache__ \
    --exclude=overset-startup rotorMotion |
    ssh "$HOST" "W=$WORK; test ! -e \$W || { echo \$W exists >&2; exit 1; }; mkdir -p \$W/src && tar xf - -C \$W/src && sbatch --chdir=\$W --output=\$W/job-%j.out \$W/src/$T/run_check.sh \$W"
