#!/bin/sh
# Phase VI validation extension (odd/tasks/phasevi-validation-extension.md, T8):
# run every comparison of the G1 pitch, G2 H-sequence and G6 stall runs and
# write one log per comparison under $OUT. Re-runnable; never edits a run.
#
# Usage (from turbinesFoam/validation/phaseVI):
#     sh scripts/runExtensionAnalysis.sh [OUT]   # default runs/analysis-extension
#     MODEL=asm sh scripts/runExtensionAnalysis.sh  # ASM matrix (asm-validation-matrix.md, M4)
# MODEL (alm, asm, asm-mesh; default alm) selects the run directories
# runs/<MODEL>-U... and the comparePhaseVI model flag; a non-ALM OUT defaults to
# runs/analysis-extension-<MODEL>. Summarize with summarizeExtension.py --model <MODEL>.
#
# 20-revolution matrix (odd/tasks/phasevi-20rev-matrix.md, T5):
#     RUN_SUFFIX=-m20-r20 WINDOW="12 20" MODEL=asm sh scripts/runExtensionAnalysis.sh
# RUN_SUFFIX is appended to every run directory name (not to the output names,
# so summarizeExtension.py reads the same layout); WINDOW is the averaging
# window in revolutions (default "4 12") for every comparison. With a suffix the
# default OUT gains it, the v1.3 G6 arm and the -r20 G2b reruns are skipped
# (they belong to the 12-revolution matrix). Root moments use WINDOW whenever
# WINDOW or RUN_SUFFIX is set.
cd "${0%/*}/.." || exit
MODEL=${MODEL:-alm}
RUN_SUFFIX=${RUN_SUFFIX:-}
# Root moments get WINDOW only when the caller sets it (or a suffix); the
# 12-revolution matrix keeps the compareRootMoment.py default window.
if [ -n "${WINDOW:-}" ] || [ -n "$RUN_SUFFIX" ]; then ROOTWIN_ON=1; else ROOTWIN_ON=; fi
WINDOW=${WINDOW:-4 12}
WSTART=${WINDOW% *}
WEND=${WINDOW#* }
case $MODEL in
    alm) OUT=${1:-runs/analysis-extension$RUN_SUFFIX} ;;
    asm|asm-mesh) OUT=${1:-runs/analysis-extension$RUN_SUFFIX-$MODEL} ;;
    *) echo "ERROR: unsupported MODEL: $MODEL (alm, asm, asm-mesh)" >&2; exit 2 ;;
esac
E=data/experiment/uae6-archive
NT=var-tip-pitch-dag-sorensen-total-neartip
RUN=$NT$RUN_SUFFIX
if [ -n "$ROOTWIN_ON" ]; then ROOTWIN="--revolutions $WSTART $WEND"; else ROOTWIN=; fi
mkdir -p "$OUT"

run() {  # run <log-name> <command...>
    name=$1
    shift
    "$@" > "$OUT/$name.log" 2>&1
    echo "$name exit=$?" >> "$OUT/status.txt"
}
: > "$OUT/status.txt"

# G0: Sequence S attached-flow record runs (v1.4) at 5-9 m/s, for the spanwise matrix
# (S10 is in G6 below).
for u in 5 6 7 8 9; do
    d=runs/$MODEL-U$u-coarse-seqS-$RUN
    run "g0-phasevi-S$u" python3 scripts/comparePhaseVI.py --"$MODEL"-dir "$d" --experiment "$E" --speed "$u" --sequence S --revolutions $WSTART $WEND --criteria r3 --out "$OUT/phasevi-S$u"
done

# G1: pitch sequences I (0 deg), T (2 deg), U (4 deg), J (6 deg) at 5-10 m/s. The pitch
# runs are rendered from the Sequence S kinematics table (8 m/s TSR 4.740), so
# the TSR check uses --config-sequence S, not the default H table (4.739).
for pair in I:0 T:2 U:4 J:6; do
    seq=${pair%:*}
    pitch=${pair#*:}
    for u in 5 6 7 8 9 10; do
        d=runs/$MODEL-U$u-coarse-seq$seq-$RUN
        test -d "$d" || continue
        run "g1-yawpitch-$seq$u" python3 scripts/compareYawPitch.py --pitch "$pitch" --sequence "$seq" --config-sequence S --speed "$u" --run-dir "$d" --out "$OUT/pitch-$seq$u"
        run "g1-rootmoment-$seq$u" python3 scripts/compareRootMoment.py --run-dir "$d" --speed "$u" --sequence "$seq" --config-sequence S --pitch "$pitch" $ROOTWIN --out "$OUT/root-$seq$u"
    done
done

# G2: sequence H at 5-10 m/s (7 m/s is the existing H7 record run).
for u in 5 6 7 8 9 10; do
    d=runs/$MODEL-U$u-coarse-$RUN
    test -d "$d" || continue
    run "g2-phasevi-H$u" python3 scripts/comparePhaseVI.py --"$MODEL"-dir "$d" --experiment "$E" --speed "$u" --sequence H --revolutions $WSTART $WEND --criteria r3 --out "$OUT/phasevi-H$u"
    # H5/H6 carry a drift flag (cp 2.1 %/1.4 % per-revolution spread > 1 %):
    # the probe table is diagnostic, so it is produced and the flag reported.
    run "g2-probe-H$u" python3 scripts/compareProbeInflow.py --alm-dir "$d" --experiment-dir "$E" --speed "$u" --revolutions $WSTART $WEND --allow-drift --report "$OUT/probe-H$u.md"
    run "g2-rootmoment-H$u" python3 scripts/compareRootMoment.py --run-dir "$d" --speed "$u" --sequence H $ROOTWIN --out "$OUT/root-H$u"
done

# G2b: H5/H6 20-revolution reruns (-r20). The 4..12 window of H5/H6 carries the
# cp drift flag (per-revolution spread 2.1 %/1.4 % > 1 %, slow decay from the
# early revolutions). Owner decision (phasevi-validation-extension L14): discard
# 8 revolutions at the window start instead of relaxing the threshold, so the
# window is 12..20 (8 revolutions). summarizeExtension.py uses these runs in
# place of the 4..12 base cells.
R20_START=12
R20_END=20
for u in 5 6; do
    [ -z "$RUN_SUFFIX" ] || break
    d=runs/$MODEL-U$u-coarse-$NT-r20
    test -d "$d" || continue
    run "g2b-phasevi-H${u}r20" python3 scripts/comparePhaseVI.py --"$MODEL"-dir "$d" --experiment "$E" --speed "$u" --sequence H --revolutions $R20_START $R20_END --criteria r3 --out "$OUT/phasevi-H${u}r20"
    run "g2b-probe-H${u}r20" python3 scripts/compareProbeInflow.py --alm-dir "$d" --experiment-dir "$E" --speed "$u" --revolutions $R20_START $R20_END --allow-drift --report "$OUT/probe-H${u}r20.md"
    run "g2b-rootmoment-H${u}r20" python3 scripts/compareRootMoment.py --run-dir "$d" --speed "$u" --sequence H --revolutions $R20_START $R20_END --out "$OUT/root-H${u}r20"
done

# G6: stall limitations, S 10-25 m/s, v1.4 (near-tip on) vs v1.3. Each arm
# writes its own --out (the default results/U<u>-S is shared by both arms).
g6dirs=
for u in 10 13 15 20 25; do
    for arm in "$NT" var-v1.3; do
        d=runs/$MODEL-U$u-coarse-seqS-$arm
        if [ "$arm" = "$NT" ]; then d=$d$RUN_SUFFIX; elif [ -n "$RUN_SUFFIX" ]; then continue; fi
        test -d "$d" || continue
        o="$OUT/phasevi-S$u-$arm"
        run "g6-phasevi-S$u-$arm" python3 scripts/comparePhaseVI.py --"$MODEL"-dir "$d" --experiment "$E" --speed "$u" --sequence S --revolutions $WSTART $WEND --criteria r3 --out "$o"
        test -f "$o/metrics.json" && g6dirs="$g6dirs $o"
    done
done
# The v1.4-vs-v1.3 summary needs the registered 12-revolution labels and the
# v1.3 arm, neither of which exists with RUN_SUFFIX.
if [ -z "$RUN_SUFFIX" ]; then
    # shellcheck disable=SC2086
    run g6-summarize python3 scripts/summarizeVariants.py --baseline v1.3 $g6dirs
fi

# Spanwise load distribution (the FSI-relevant view), attached flow <= 10 m/s, v1.4.
attached=
for o in "$OUT"/phasevi-S5 "$OUT"/phasevi-S6 "$OUT"/phasevi-S7 "$OUT"/phasevi-S8 "$OUT"/phasevi-S9 "$OUT/phasevi-S10-$NT" \
         "$OUT"/phasevi-H5 "$OUT"/phasevi-H6 "$OUT"/phasevi-H7 "$OUT"/phasevi-H8 "$OUT"/phasevi-H9 "$OUT"/phasevi-H10 \
         "$OUT"/phasevi-H5r20 "$OUT"/phasevi-H6r20 "$OUT"/pitch-*; do
    test -f "$o/spanwise_comparison.csv" && attached="$attached $o"
done
# shellcheck disable=SC2086
run spanwise-attached python3 scripts/summarizeSpanwise.py $attached

# Chordwise Cp reconstruction (odd/tasks/asm-chordwise-pressure.md, T4): S809 XFOIL
# table scaled to the element cn vs the 22 pressure taps per station, v1.4 runs,
# attached flow. S (5-8, 10), H (5-8) and the pitch sequences T/U/J (5-8). The
# 5/6 m/s runs carry the cp/cd drift flag, so --allow-drift is passed (the
# WARNING is in the log; the reconstruction uses the window mean).
for spec in S5 S6 S7 S8 S9 S10 H5 H6 H7 H8 H9 H10 T5 T6 T7 T8 T9 T10 U5 U6 U7 U8 U9 U10 J5 J6 J7 J8 J9 J10 I5 I6 I7 I8 I9 I10; do
    seq=${spec%%[0-9]*}
    u=${spec#"$seq"}
    case $seq in
        S) d=runs/$MODEL-U$u-coarse-seqS-$RUN ;;
        H) d=runs/$MODEL-U$u-coarse-$RUN ;;
        *) d=runs/$MODEL-U$u-coarse-seq$seq-$RUN ;;
    esac
    test -d "$d" || continue
    run "chordwise-$seq$u" python3 scripts/compareChordwiseCp.py --alm-dir "$d" --experiment-dir "$E" --speed "$u" --sequence "$seq" --revolutions $WSTART $WEND --allow-drift --out "$OUT/chordwise-$seq$u"
done

# ASM v1.4 (odd/tasks/asm-chordwise-pressure.md, T1): H7 (S7 timed out at 0.213 s
# on a degraded node, 11734434: no usable window). ASM vs ALM vs experiment.
ASM=runs/asm-U7-coarse-$RUN
if [ "$MODEL" = alm ] && test -d "$ASM"; then
    run asm-phasevi-H7 python3 scripts/comparePhaseVI.py --alm-dir "runs/alm-U7-coarse-$RUN" --asm-dir "$ASM" --experiment "$E" --speed 7 --sequence H --revolutions $WSTART $WEND --criteria r3 --out "$OUT/phasevi-H7-asm"
    run asm-chordwise-H7 python3 scripts/compareChordwiseCp.py --alm-dir "$ASM" --experiment-dir "$E" --speed 7 --sequence H --revolutions $WSTART $WEND --allow-drift --out "$OUT/chordwise-H7-asm"
    test -f "$OUT/phasevi-H7-asm/spanwise_comparison.csv" && run asm-spanwise-H7 python3 scripts/summarizeSpanwise.py "$OUT/phasevi-H7-asm"
fi
