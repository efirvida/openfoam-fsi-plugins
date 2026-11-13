#!/bin/sh
# Phase VI validation extension (odd/tasks/phasevi-validation-extension.md, T8):
# run every comparison of the G1 pitch, G2 H-sequence and G6 stall runs and
# write one log per comparison under $OUT. Re-runnable; never edits a run.
#
# Usage (from turbinesFoam/validation/phaseVI):
#     sh scripts/runExtensionAnalysis.sh [OUT]   # default runs/analysis-extension
cd "${0%/*}/.." || exit
OUT=${1:-runs/analysis-extension}
E=data/experiment/uae6-archive
NT=var-tip-pitch-dag-sorensen-total-neartip
mkdir -p "$OUT"

run() {  # run <log-name> <command...>
    name=$1
    shift
    "$@" > "$OUT/$name.log" 2>&1
    echo "$name exit=$?" >> "$OUT/status.txt"
}
: > "$OUT/status.txt"

# G0: Sequence S attached-flow record runs (v1.4) at 5-8 m/s, for the spanwise matrix.
for u in 5 6 7 8; do
    d=runs/alm-U$u-coarse-seqS-$NT
    run "g0-phasevi-S$u" python3 scripts/comparePhaseVI.py --alm-dir "$d" --experiment "$E" --speed "$u" --sequence S --revolutions 4 12 --criteria r3 --out "$OUT/phasevi-S$u"
done

# G1: pitch sequences T (2 deg), U (4 deg), J (6 deg) at 5-8 m/s. The pitch
# runs are rendered from the Sequence S kinematics table (8 m/s TSR 4.740), so
# the TSR check uses --config-sequence S, not the default H table (4.739).
for pair in T:2 U:4 J:6; do
    seq=${pair%:*}
    pitch=${pair#*:}
    for u in 5 6 7 8; do
        d=runs/alm-U$u-coarse-seq$seq-$NT
        run "g1-yawpitch-$seq$u" python3 scripts/compareYawPitch.py --pitch "$pitch" --sequence "$seq" --config-sequence S --speed "$u" --run-dir "$d" --out "$OUT/pitch-$seq$u"
        run "g1-rootmoment-$seq$u" python3 scripts/compareRootMoment.py --run-dir "$d" --speed "$u" --sequence "$seq" --config-sequence S --pitch "$pitch" --out "$OUT/root-$seq$u"
    done
done

# G2: sequence H at 5, 6, 8 m/s (7 m/s is the existing H7 record run).
for u in 5 6 7 8; do
    d=runs/alm-U$u-coarse-$NT
    run "g2-phasevi-H$u" python3 scripts/comparePhaseVI.py --alm-dir "$d" --experiment "$E" --speed "$u" --sequence H --revolutions 4 12 --criteria r3 --out "$OUT/phasevi-H$u"
    # H5/H6 carry a drift flag (cp 2.1 %/1.4 % per-revolution spread > 1 %):
    # the probe table is diagnostic, so it is produced and the flag reported.
    run "g2-probe-H$u" python3 scripts/compareProbeInflow.py --alm-dir "$d" --experiment-dir "$E" --speed "$u" --revolutions 4 12 --allow-drift --report "$OUT/probe-H$u.md"
    run "g2-rootmoment-H$u" python3 scripts/compareRootMoment.py --run-dir "$d" --speed "$u" --sequence H --out "$OUT/root-H$u"
done

# G6: stall limitations, S 10-25 m/s, v1.4 (near-tip on) vs v1.3. Each arm
# writes its own --out (the default results/U<u>-S is shared by both arms).
g6dirs=
for u in 10 13 15 20 25; do
    for arm in "$NT" var-v1.3; do
        d=runs/alm-U$u-coarse-seqS-$arm
        test -d "$d" || continue
        o="$OUT/phasevi-S$u-$arm"
        run "g6-phasevi-S$u-$arm" python3 scripts/comparePhaseVI.py --alm-dir "$d" --experiment "$E" --speed "$u" --sequence S --revolutions 4 12 --criteria r3 --out "$o"
        test -f "$o/metrics.json" && g6dirs="$g6dirs $o"
    done
done
# shellcheck disable=SC2086
run g6-summarize python3 scripts/summarizeVariants.py --baseline v1.3 $g6dirs

# Spanwise load distribution (the FSI-relevant view), attached flow <= 10 m/s, v1.4.
attached=
for o in "$OUT"/phasevi-S5 "$OUT"/phasevi-S6 "$OUT"/phasevi-S7 "$OUT"/phasevi-S8 "$OUT/phasevi-S10-$NT" \
         "$OUT"/phasevi-H5 "$OUT"/phasevi-H6 "$OUT"/phasevi-H7 "$OUT"/phasevi-H8 "$OUT"/pitch-*; do
    test -f "$o/spanwise_comparison.csv" && attached="$attached $o"
done
# shellcheck disable=SC2086
run spanwise-attached python3 scripts/summarizeSpanwise.py $attached

# Chordwise Cp reconstruction (odd/tasks/asm-chordwise-pressure.md, T4): S809 XFOIL
# table scaled to the element cn vs the 22 pressure taps per station, v1.4 runs,
# attached flow. S (5-8, 10), H (5-8) and the pitch sequences T/U/J (5-8). The
# 5/6 m/s runs carry the cp/cd drift flag, so --allow-drift is passed (the
# WARNING is in the log; the reconstruction uses the window mean).
for spec in S5 S6 S7 S8 S10 H5 H6 H7 H8 T5 T6 T7 T8 U5 U6 U7 U8 J5 J6 J7 J8; do
    seq=${spec%%[0-9]*}
    u=${spec#"$seq"}
    case $seq in
        S) d=runs/alm-U$u-coarse-seqS-$NT ;;
        H) d=runs/alm-U$u-coarse-$NT ;;
        *) d=runs/alm-U$u-coarse-seq$seq-$NT ;;
    esac
    test -d "$d" || continue
    run "chordwise-$seq$u" python3 scripts/compareChordwiseCp.py --alm-dir "$d" --experiment-dir "$E" --speed "$u" --sequence "$seq" --revolutions 4 12 --allow-drift --out "$OUT/chordwise-$seq$u"
done
