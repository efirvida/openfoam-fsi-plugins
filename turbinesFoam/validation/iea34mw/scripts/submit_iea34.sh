#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# IEA 3.4-130-RWT production submission (odd/tasks/validation-report.md T15).
# Usage: submit_iea34.sh [--apply] [cfd|olaf|all]      (default: dry run, all)
#   cfd   four 20-revolution pimpleFoam cases runs-v14/20rev-{alm,asm}-{ring,point}
#         (scripts/slurm/v14-20rev.slurm, 96 ranks, produced by scripts/render_runs_v14.sh)
#   olaf  OpenFAST OLAF double-precision reference, one task (scripts/slurm/olaf-dp.slurm)
# Dry run prints the sbatch commands; --apply submits them. `--ntasks` only (the slurm
# files carry it; no --nodes, no --mem), failed nodes excluded. A run directory that is
# already decomposed (CFD) or exists (OLAF) is refused. Partitions are balanced between
# sequana_cpu and sequana_cpu_bigmem (per-partition job limit 4); move a pending job with
# `scontrol update JobId=<id> Partition=<partition>`.
# IEA34_PKG_DIR overrides the package root the refusal checks and relative paths use
# (default: the directory above this script); the tests point it at a scratch copy.
set -eu
cd "${IEA34_PKG_DIR:-$(dirname "$0")/..}" || exit
apply=no
what=all
for arg in "$@"; do
    case "$arg" in
        --apply) apply=yes ;;
        cfd | olaf | all) what=$arg ;;
        *) echo "usage: $0 [--apply] [cfd|olaf|all]" >&2; exit 2 ;;
    esac
done
EXCLUDE=sdumont6006,sdumont6009,sdumont6029
# CFD: ~12-14 h expected (README "Slurm sizing"), 24 h requested. OLAF: ~1.1-1.4 h expected, 4 h.
TIME_CFD=${TIME_CFD:-24:00:00}
TIME_OLAF=${TIME_OLAF:-04:00:00}
runs=${IEA34_RUNS_DIR:-runs-v14}

status=0
submit() { # label partition wall script env
    label=$1 part=$2 wall=$3 script=$4 env=$5 check=$6
    if [ -e "$check" ]; then
        echo "REFUSED $check exists" >&2
        status=1
        return
    fi
    cmd="sbatch --partition=$part --time=$wall --exclude=$EXCLUDE --job-name=$label --export=ALL,$env $script"
    if [ "$apply" = yes ]; then
        echo "$(eval "$cmd") $label $part"
    else
        echo "$cmd"
    fi
}

cfd() { # case partition
    submit "iea34mw-$1" "$2" "$TIME_CFD" scripts/slurm/v14-20rev.slurm "RUN_DIR=$runs/20rev-$1" "$runs/20rev-$1/processor0"
}
case "$what" in
    cfd | all)
        cfd alm-ring sequana_cpu
        cfd asm-ring sequana_cpu_bigmem
        cfd alm-point sequana_cpu
        cfd asm-point sequana_cpu_bigmem
        ;;
esac
case "$what" in
    olaf | all) submit iea34mw-olaf-dp sequana_cpu_bigmem "$TIME_OLAF" scripts/slurm/olaf-dp.slurm "OLAF_RUN_DIR=runs/iea34mw-olaf-dp" "runs/iea34mw-olaf-dp" ;;
esac
exit "$status"
