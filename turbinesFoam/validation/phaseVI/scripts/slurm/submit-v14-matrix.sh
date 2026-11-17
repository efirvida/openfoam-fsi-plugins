#!/bin/sh
# Submit the Phase VI v1.4 validation matrix for one actuator model.
#
# Usage (from any directory):
#   scripts/slurm/submit-v14-matrix.sh MODEL [--dry-run] [--only CELL[,CELL...]]
#
#   MODEL     asm | asm-mesh | alm
#   --dry-run print the sbatch commands without submitting
#   --only    restrict to cells such as S7,H7,H5r20 (default: the whole matrix)
#
# Matrix (odd/tasks/asm-validation-matrix.md, same cells as the ALM v1.4
# record, scripts/runExtensionAnalysis.sh): sequence S at 5-10, 13, 15, 20,
# 25 m/s; H at 7-10 m/s (12 revolutions) and 5, 6 m/s (20 revolutions,
# label suffix -r20); pitch sequences I, T, U, J at 5-10 m/s.
#
# Jobs run from the frozen worktree FROZEN (default .worktrees/g3-runs, whose
# runs/ links to the shared main-checkout runs/) with LIB_DIR (default
# runs/lib-neartip-6f27aad, which contains the ASM and ASM-mesh epsilon,
# loft and findCell fixes). A cell whose run directory already holds a
# run.json is skipped. Partitions rotate over PARTITIONS (default the four
# long-job partitions) so no partition is filled while another is free.
# LABEL_SUFFIX (default empty) is appended to the run label and job name,
# e.g. LABEL_SUFFIX=-pitchfix LIB_DIR=.../lib-v15-pitchfix-6f27aad for the
# v1.5 pitch-fix cells (matrix M6). ALL_R20=1 runs every cell for 20
# revolutions (label suffix -r20, plateau rev 12..20; owner rule: no test
# below 20 revolutions, odd/tasks/phasevi-20rev-matrix.md). Pitch sequences
# I, T, U, J are skipped for asm and asm-mesh (runPhaseVI.sh refuses them).
set -eu

MODEL=${1:?usage: submit-v14-matrix.sh MODEL [--dry-run] [--only CELLS]}
shift
DRY=0
ONLY=""
while [ $# -gt 0 ]; do
    case "$1" in
        --dry-run) DRY=1 ;;
        --only) shift; ONLY=",${1:?--only needs a value},";;
        *) echo "unknown option: $1" >&2; exit 2 ;;
    esac
    shift
done

ROOT=/scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins
FROZEN=${FROZEN:-$ROOT/.worktrees/g3-runs}
PHASEVI=$FROZEN/turbinesFoam/validation/phaseVI
LIB_DIR=${LIB_DIR:-$ROOT/turbinesFoam/validation/phaseVI/runs/lib-neartip-6f27aad}
VARIANT=tip-pitch-dag-sorensen-neartip
LABEL_SUFFIX=${LABEL_SUFFIX:-}
LABEL=var-tip-pitch-dag-sorensen-total-neartip$LABEL_SUFFIX
ALL_R20=${ALL_R20:-0}
PARTITIONS=${PARTITIONS:-"sequana_cpu sequana_cpu_bigmem sequana_cpu_long sequana_cpu_bigmem_long"}
EXCLUDE=${EXCLUDE:-"sdumont[6029-6030]"}

case "$MODEL" in
    alm) WALL=12:00:00; WALL_R20=20:00:00 ;;
    asm) WALL=12:00:00; WALL_R20=24:00:00 ;;
    asm-mesh) WALL=24:00:00; WALL_R20=40:00:00 ;;
    *) echo "unknown model: $MODEL" >&2; exit 2 ;;
esac

test -f "$LIB_DIR/libturbinesFoam.so" || { echo "missing $LIB_DIR/libturbinesFoam.so" >&2; exit 3; }
test -L "$PHASEVI/runs" || { echo "$PHASEVI/runs must be a symlink to the shared runs/" >&2; exit 3; }

CELLS="S5 S6 S7 S8 S9 S10 S13 S15 S20 S25 H5r20 H6r20 H7 H8 H9 H10"
for seq in I T U J; do
    for u in 5 6 7 8 9 10; do CELLS="$CELLS $seq$u"; done
done

# rotate over the partitions
set -- $PARTITIONS
NPART=$#
i=0
cd "$PHASEVI"
for cell in $CELLS; do
    if [ -n "$ONLY" ]; then
        case "$ONLY" in *",$cell,"*) ;; *) continue ;; esac
    fi
    seq=$(printf '%s' "$cell" | cut -c1)
    case "$MODEL:$seq" in asm:[ITUJ]|asm-mesh:[ITUJ]) continue ;; esac
    rest=$(printf '%s' "$cell" | cut -c2-)
    speed=${rest%r20}
    [ "$ALL_R20" = 1 ] && rest=${speed}r20
    label=$LABEL
    revs=12
    wall=$WALL
    if [ "$speed" != "$rest" ]; then
        label=$LABEL-r20
        revs=20
        wall=$WALL_R20
    fi
    seqtag="-seq$seq"
    [ "$seq" = H ] && seqtag=""
    dir=runs/$MODEL-U$speed-coarse$seqtag-$label
    if [ -f "$dir/run.json" ]; then
        echo "skip $cell: $dir exists"
        continue
    fi
    idx=$((i % NPART + 1))
    eval "part=\${$idx}"
    i=$((i + 1))
    name=m14-$MODEL-$cell$LABEL_SUFFIX
    cmd="sbatch --parsable -p $part -J $name --time=$wall --exclude=$EXCLUDE \
--export=ALL,MODEL=$MODEL,SPEED=$speed,SEQUENCE=$seq,VARIANT=$VARIANT,LABEL=$label,END_REVS=$revs,LIB_DIR=$LIB_DIR \
--output=runs/$name.out --error=runs/$name.err scripts/slurm/variant-run.slurm"
    if [ "$DRY" -eq 1 ]; then
        echo "$cmd"
    else
        id=$(eval "$cmd")
        echo "$cell $id $part $dir"
    fi
done
