#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Prepare (and optionally run or submit) one Phase VI run variant.
#
# Usage:
#   runPhaseVI.sh -m alm|asm|asm-mesh -u <wind-speed> [-mesh coarse|fine|ultra]
#                 [--domain long|squat|tunnel] [-s H|S] [--solver urans|iddes]
#                 [--div-phi-u "bounded Gauss linear"] [--polar FILE.dat]
#                 [--nchordwise N] [--n-elements N] [--ranks N]
#                 [--end-revs FLOAT] [--run-label WORD] [--stage0]
#                 [--restart] [--rotational-augmentation on|off]
#                 [--rotational-augmentation-model DuSelig|ChaviaropoulosHansen]
#                 [--root-effects on|off] [--refine-level N] [--mesh-factor F]
#                 [--nacelle on|off] [--pitch-reference twist-zero|tip]
#                 [--blade-dz DZ] [--end-effects-model Glauert|Shen|liftingLine]
#                 [--velocity-sample-radius R] [--n-velocity-samples N]
#                 [--chordwise-pressure on|off] [--chordwise-pressure-alpha-max DEG]
#                 [--chordwise-sample-shift on|off]
#                 [--run] [--submit]
#
# -m/-u select the model and the per-speed measured TSR from config/case.yaml.
# -mesh selects the mesh (default coarse = D/32); -s S selects the Sequence S
# 7 m/s repeat (s0700000); -s T|U|J|I selects the pitch sequences (same rotor and
# case as S at collective tip pitch 2/4/6/0 deg, ALM only, run id -seqT etc., pitch_deg
# recorded in run.json and audited by compareYawPitch.py --pitch). The case is rendered into runs/<id>/ (the committed
# case/ skeleton is never modified), the matching fvOptions twin is installed
# as system/fvOptions, the shared mesh is hardlinked in and run.json is written.
#
# -m asm-mesh installs the fvOptions.ASM-MESH twin and stages the committed
# blade STL into constant/triSurface/ through tools/stage_blade_stl.py, which
# checks it against the geometry metadata sha256 and aborts (exit 3) on a
# mismatch. Its --submit is refused (exit 2): the prepared array
# scripts/slurm/asm-mesh.slurm is prepared-only and no ASM-mesh job may be
# submitted by this change.
#
# --chordwise-pressure on (ASM only, -m asm; exit 2 for alm/asm-mesh) deposits the
# element normal force over the chordwise strips following the tabulated airfoil
# Cp_lower - Cp_upper shape (data/airfoil-cp/S809_Re1M_cp.foam, valid alpha -5..14
# deg; uniform split outside, counted) instead of the uniform split. It is applied
# to the rendered system/fvOptions by scripts/applyChordwisePressure.py, appends
# -cpshape to the run id and is recorded as `chordwise_pressure` in run.json;
# --chordwise-pressure-alpha-max DEG narrows the validity range. Default off
# renders the case exactly as before. Needs a libturbinesFoam with the option
# (e.g. runs/lib-asmshape-*); --submit cannot carry it. Per-element strip fractions
# land in postProcessing/actuatorLineElementsChordwise (compareChordwiseCp.py).
# --chordwise-sample-shift on (default off; needs --chordwise-pressure on, else exit
# 2) writes `sampleShift on;` in the chordwisePressure block: the ASM inflow
# velocity is then sampled at the strip points moved by (x_c - 0.5) c, x_c the force
# centroid of the previous step's strip fractions, instead of at mid-chord. Appends
# -shift to the run id (after -cpshape) and is recorded as `chordwise_sample_shift`
# in run.json. Needs a libturbinesFoam with the option (runs/lib-asmshape-shift).
#
# --solver iddes renders the Stage 3 LES kOmegaSSTIDDES variant (fixed 0.0025 s
# step) and appends -iddes to the run id. --nchordwise N overrides the ASM
# chordwise strip count (ASM family only; appends -ncN) and --ranks N overrides
# the configured decomposition (rendered into decomposeParDict and used for
# mpirun); inside a Slurm allocation --ranks must match SLURM_NTASKS.
# --n-elements N overrides the configured blade spanwise element count (every
# model; rendered as `nElements` in the blade subdicts). It is validated as a
# positive integer (exit 2 otherwise) and forwarded to the renderer when set.
# --nacelle on adds a nacelle surrogate (config/nacelle.yaml; the report gives no
# fairing geometry) downstream of the rotor as
# the `nacelle {}` subdict of the turbine source and stages
# geometry/phaseVI_nacelle.stl into constant/triSurface/; default off renders the
# case exactly as before. The mesh is shared with the off case. Recorded as
# `nacelle` in run.json.
# --mesh-factor F overrides turbine.gaussian_mesh_factor (positive number, exit 2
# otherwise): the ALM / no-mesh-ASM projection width eps = 2*cbrt(V)*meshFactor
# changes without touching the mesh. It is applied before the --refine-level
# scaling and the effective value is recorded as `mesh_factor` in run.json. The
# shared mesh directory keys on the refine level only: the mesh is the same for
# every mesh factor.
# --blade-dz DZ renders the blade at constant spanwise spacing DZ [m] outboard of the
# airfoil start (P1.5; positive number, exit 2 otherwise; not combinable with
# --n-elements). Elements, and for asm-mesh the lofted STL staged into the run
# directory, follow the resampled table; run.json records `blade_dz`. Rule:
# DZ = min(0.05, h/2). Absent, the committed layout is used unchanged.
# --pitch-reference twist-zero|tip (default tip) selects where the collective
# pitch is measured. tip is Model Definition v1.3 (NREL/TP-500-29955 p.20: pitch at
# the tip chord, tip mounting -pitch); twist-zero is v1.2 (pitch added to the report
# twist, zero at 75 % span). Any other value exits 2. run.json records
# `pitch_reference`. A plain render is the v1.4 record (v1.3 plus the near-tip
# correction, on unless --near-tip-correction off); v1.3 needs `--near-tip-correction
# off` and v1.2 every knob passed explicitly (scripts/slurm/v1-2-run.slurm).
# --run-label WORD appends -WORD to the run id (`runs/<id>-WORD`) and records it
# in run.json, so two render variants of the same (model, speed, mesh) live in
# separate, independently restartable directories (the two-arm campaign uses it
# to keep the augmentation/root arms apart).
#
# --stage0 caps the run at 0.25 revolutions (spec bound 0.3) for the authorized
# development queue. --restart refuses a run directory with written state (no true
# resume exists: see the restart block); on a fresh directory it starts from startTime (falls back
# to startTime when no time has been written yet). --rotational-augmentation
# on|off overrides config/case.yaml for this render; when the flag is absent the
# YAML `actuator.rotational_augmentation.active` value governs unchanged.
# --rotational-augmentation-model selects the model independently (default DuSelig);
# ChaviaropoulosHansen renders a=2.2, h=1, n=4 and excludes collective pitch from twist.
# --root-effects on|off likewise overrides `actuator.end_effects.root` for this
# render (the Glauert root-effect ablation); absent, the YAML value governs.
# --run executes decomposePar and mpirun (inside a Slurm allocation); --submit
# hands the run to Slurm.
#
# Exit codes:
#   2  unsupported input (model, speed, mesh, domain, sequence, flag
#      combination or a --ranks value that differs from SLURM_NTASKS)
#   3  environment, blockMesh/checkMesh, solver or STL staging failure
#   4  generated case stale
#   5  long-queue authorization gate (TURBINE_LONG_QUEUE_AUTHORIZED=1 required)
set -eu

here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH= cd -- "$here/.." && pwd)

usage() {
    sed -n '2,82p' "$0" | sed 's/^# \{0,1\}//'
}

model=""
speed=""
mesh=coarse
domain=long
sequence=H
solver=urans
nchordwise=""
n_elements=""
ranks_override=""
# A/B renderer flags: --end-effects-model Glauert|Shen|liftingLine,
# --velocity-sample-radius R (epsilon units), --n-velocity-samples N.
end_effects_model=""
velocity_sample_radius=""
n_velocity_samples=""
rotational_augmentation=""
rotational_augmentation_model=""
root_effects=""
tip_effects=""
tip_correction=""
near_tip_correction=""
chordwise_pressure=""
chordwise_alpha_max=""
chordwise_sample_shift=""
div_phi_u=""
polar=""
refine_level=0
mesh_factor=""
blade_dz=""
pitch_reference=tip
nacelle=off
delta_t=""
end_revs=""
run_label=""
stage0=0
restart=0
run=0
submit=0
while [ $# -gt 0 ]; do
    case "$1" in
        -m) model="$2"; shift ;;
        -u) speed="$2"; shift ;;
        -mesh|--mesh) mesh="$2"; shift ;;
        --domain) domain="$2"; shift ;;
        -s|--sequence) sequence="$2"; shift ;;
        --solver) solver="$2"; shift ;;
        --nchordwise) nchordwise="$2"; shift ;;
        --n-elements) n_elements="$2"; shift ;;
        --ranks) ranks_override="$2"; shift ;;
        --end-effects-model) end_effects_model="$2"; shift ;;
        --velocity-sample-radius) velocity_sample_radius="$2"; shift ;;
        --n-velocity-samples) n_velocity_samples="$2"; shift ;;
        --rotational-augmentation) rotational_augmentation="$2"; shift ;;
        --rotational-augmentation-model) rotational_augmentation_model="$2"; shift ;;
        --root-effects) root_effects="$2"; shift ;;
        --tip-effects) tip_effects="$2"; shift ;;
        --tip-correction) tip_correction="$2"; shift ;;
        --near-tip-correction) near_tip_correction="$2"; shift ;;
        --chordwise-pressure) chordwise_pressure="$2"; shift ;;
        --chordwise-pressure-alpha-max) chordwise_alpha_max="$2"; shift ;;
        --chordwise-sample-shift) chordwise_sample_shift="$2"; shift ;;
        --div-phi-u) div_phi_u="$2"; shift ;;
        --polar) polar="$2"; shift ;;
        --refine-level) refine_level="$2"; shift ;;
        --mesh-factor) mesh_factor="$2"; shift ;;
        --blade-dz) blade_dz="$2"; shift ;;
        --pitch-reference) pitch_reference="$2"; shift ;;
        --nacelle) nacelle="$2"; shift ;;
        --delta-t) delta_t="$2"; shift ;;
        --end-revs) end_revs="$2"; shift ;;
        --run-label) run_label="$2"; shift ;;
        --stage0) stage0=1 ;;
        --restart) restart=1 ;;
        --run) run=1 ;;
        --submit) submit=1 ;;
        -h|--help) usage; exit 0 ;;
        *) echo "ERROR: unsupported argument: $1" >&2; usage >&2; exit 2 ;;
    esac
    shift
done

if [ -z "$model" ] || [ -z "$speed" ]; then
    echo "ERROR: -m alm|asm|asm-mesh and -u <wind-speed> are required" >&2
    usage >&2
    exit 2
fi
case "$model" in
    alm|asm|asm-mesh) ;;
    *) echo "ERROR: unsupported model: $model" >&2; exit 2 ;;
esac
case "$mesh" in
    coarse|fine|ultra) ;;
    *) echo "ERROR: unsupported mesh: $mesh" >&2; exit 2 ;;
esac
case "$domain" in
    long|squat|tunnel) ;;
    *) echo "ERROR: unsupported domain: $domain" >&2; exit 2 ;;
esac
# Pitch sequences share the Sequence S rotor and case; only the collective tip pitch
# differs (T 2, U 4, J 6, I 0 deg; H and S are 3 deg). pitch_seq keeps the UAE letter for
# the run id and run.json, sequence becomes S for the case selection and the renderer.
pitch_seq=""
pitch_deg=3
case "$sequence" in
    h|H) sequence=H ;;
    s|S) sequence=S ;;
    i|I) pitch_seq=I; pitch_deg=0 ;;
    t|T) pitch_seq=T; pitch_deg=2 ;;
    u|U) pitch_seq=U; pitch_deg=4 ;;
    j|J) pitch_seq=J; pitch_deg=6 ;;
    *) echo "ERROR: unsupported sequence: $sequence" >&2; exit 2 ;;
esac
if [ -n "$pitch_seq" ]; then
    sequence=S
    if [ "$model" != "alm" ]; then
        echo "ERROR: pitch sequence $pitch_seq is ALM-only (-m alm): the ASM twins and the lofted blade surface carry no pitch override" >&2
        exit 2
    fi
fi
case "$solver" in
    urans|iddes) ;;
    *) echo "ERROR: unsupported solver: $solver (choose urans or iddes)" >&2; exit 2 ;;
esac
if [ -n "$nchordwise" ]; then
    if [ "$model" = "alm" ]; then
        echo "ERROR: --nchordwise is ASM-family-only (-m asm or -m asm-mesh)" >&2
        exit 2
    fi
    case "$nchordwise" in
        *[!0-9]*) echo "ERROR: --nchordwise must be a positive integer" >&2; exit 2 ;;
    esac
    if [ "$nchordwise" -le 0 ]; then
        echo "ERROR: --nchordwise must be a positive integer" >&2
        exit 2
    fi
fi
if [ -n "$n_elements" ]; then
    case "$n_elements" in
        *[!0-9]*) echo "ERROR: --n-elements must be a positive integer" >&2; exit 2 ;;
    esac
    if [ "$n_elements" -le 0 ]; then
        echo "ERROR: --n-elements must be a positive integer" >&2
        exit 2
    fi
fi
if [ -n "$ranks_override" ]; then
    case "$ranks_override" in
        *[!0-9]*) echo "ERROR: --ranks must be a positive integer" >&2; exit 2 ;;
    esac
    if [ "$ranks_override" -le 0 ]; then
        echo "ERROR: --ranks must be a positive integer" >&2
        exit 2
    fi
fi
case "$end_effects_model" in
    ''|Glauert|Shen|liftingLine) ;;
    *) echo "ERROR: --end-effects-model must be Glauert, Shen or liftingLine" >&2; exit 2 ;;
esac
if [ -n "$velocity_sample_radius" ]; then
    if ! python3 -c 'import math, sys; v = float(sys.argv[1]); sys.exit(0 if v >= 0 and math.isfinite(v) else 1)' "$velocity_sample_radius" 2>/dev/null; then
        echo "ERROR: --velocity-sample-radius must be a non-negative finite number" >&2; exit 2
    fi
fi
if [ -n "$n_velocity_samples" ]; then
    case "$n_velocity_samples" in
        *[!0-9]*) echo "ERROR: --n-velocity-samples must be a positive integer" >&2; exit 2 ;;
    esac
    if [ "$n_velocity_samples" -le 0 ]; then
        echo "ERROR: --n-velocity-samples must be a positive integer" >&2; exit 2
    fi
fi
case "$rotational_augmentation_model" in
    ''|DuSelig|ChaviaropoulosHansen) ;;
    *) echo "ERROR: --rotational-augmentation-model must be DuSelig or ChaviaropoulosHansen" >&2; exit 2 ;;
esac
if [ "$submit" -eq 1 ] && [ -n "$rotational_augmentation_model" ]; then
    echo "ERROR: use scripts/slurm/variant-run.slurm for --rotational-augmentation-model" >&2; exit 2
fi
# Legacy --submit does not carry these overrides; refuse rather than silently drop them.
if [ "$submit" -eq 1 ] && { [ -n "$end_effects_model" ] || [ -n "$velocity_sample_radius" ] || [ -n "$n_velocity_samples" ]; }; then
    echo "ERROR: use scripts/slurm/variant-run.slurm for A/B sampling/end-effects flags" >&2; exit 2
fi
if [ -n "$rotational_augmentation" ]; then
    case "$rotational_augmentation" in
        on|off) ;;
        *) echo "ERROR: --rotational-augmentation must be on or off" >&2; exit 2 ;;
    esac
fi
if [ -n "$root_effects" ]; then
    case "$root_effects" in
        on|off) ;;
        *) echo "ERROR: --root-effects must be on or off" >&2; exit 2 ;;
    esac
fi
if [ -n "$tip_effects" ]; then
    case "$tip_effects" in
        on|off) ;;
        *) echo "ERROR: --tip-effects must be on or off" >&2; exit 2 ;;
    esac
fi
if [ -n "$tip_correction" ]; then
    case "$tip_correction" in
        on|off) ;;
        *) echo "ERROR: --tip-correction must be on or off" >&2; exit 2 ;;
    esac
fi
if [ -n "$near_tip_correction" ]; then
    case "$near_tip_correction" in
        on|off) ;;
        *) echo "ERROR: --near-tip-correction must be on or off" >&2; exit 2 ;;
    esac
fi
if [ -n "$chordwise_pressure" ]; then
    case "$chordwise_pressure" in
        on|off) ;;
        *) echo "ERROR: --chordwise-pressure must be on or off" >&2; exit 2 ;;
    esac
    if [ "$chordwise_pressure" = on ] && [ "$model" != asm ]; then
        echo "ERROR: --chordwise-pressure on is ASM-only (-m asm): the ALM has no strips and the asm-mesh blade surface carries the force" >&2
        exit 2
    fi
fi
if [ -n "$chordwise_alpha_max" ]; then
    if [ "$chordwise_pressure" != on ]; then
        echo "ERROR: --chordwise-pressure-alpha-max needs --chordwise-pressure on" >&2; exit 2
    fi
    if ! python3 -c 'import sys; v = float(sys.argv[1]); sys.exit(0 if -90 < v < 90 else 1)' "$chordwise_alpha_max" 2>/dev/null; then
        echo "ERROR: --chordwise-pressure-alpha-max must be a number of degrees" >&2; exit 2
    fi
fi
if [ -n "$chordwise_sample_shift" ]; then
    case "$chordwise_sample_shift" in
        on|off) ;;
        *) echo "ERROR: --chordwise-sample-shift must be on or off" >&2; exit 2 ;;
    esac
    if [ "$chordwise_sample_shift" = on ] && [ "$chordwise_pressure" != on ]; then
        echo "ERROR: --chordwise-sample-shift needs --chordwise-pressure on" >&2; exit 2
    fi
fi
if [ -n "$div_phi_u" ]; then
    # Scheme-sensitivity ablation: must be a div(phi,U) scheme token, never an
    # arbitrary string (it is rendered into fvSchemes).
    case "$div_phi_u" in
        *Gauss*linear*) ;;
        *) echo "ERROR: --div-phi-u must be a Gauss-linear scheme (e.g. 'bounded Gauss linear')" >&2; exit 2 ;;
    esac
fi
case "$refine_level" in
    ''|*[!0-9]*) echo "ERROR: --refine-level takes a non-negative integer" >&2; exit 2 ;;
esac
if [ -n "$mesh_factor" ]; then
    # Positive finite number; the generator re-validates it, this fails early.
    if ! python3 -c 'import math, sys; v = float(sys.argv[1]); sys.exit(0 if v > 0 and math.isfinite(v) else 1)' "$mesh_factor" 2>/dev/null; then
        echo "ERROR: --mesh-factor must be a positive number" >&2; exit 2
    fi
fi
case "$nacelle" in
    on|off) ;;
    *) echo "ERROR: --nacelle takes on or off" >&2; exit 2 ;;
esac
case "$pitch_reference" in
    twist-zero|tip) ;;
    *) echo "ERROR: --pitch-reference takes twist-zero or tip (got: $pitch_reference)" >&2; exit 2 ;;
esac
if [ -n "$blade_dz" ]; then
    if ! python3 -c 'import math, sys; v = float(sys.argv[1]); sys.exit(0 if v > 0 and math.isfinite(v) else 1)' "$blade_dz" 2>/dev/null; then
        echo "ERROR: --blade-dz must be a positive number" >&2; exit 2
    fi
    if [ -n "$n_elements" ]; then
        echo "ERROR: --blade-dz and --n-elements are mutually exclusive" >&2; exit 2
    fi
fi
if [ -n "$delta_t" ]; then
    # The convergence ladder fixes the step at the finest level's requirement, so
    # it must stay positive and finite.
    case "$delta_t" in
        *[!0-9.eE+-]*) echo "ERROR: --delta-t must be a positive number" >&2; exit 2 ;;
    esac
    if ! awk -v value="$delta_t" 'BEGIN { exit !(value > 0) }'; then
        echo "ERROR: --delta-t must be a positive number" >&2
        exit 2
    fi
fi
if [ -n "$end_revs" ]; then
    # The convergence ladder runs a few complete revolutions instead of the
    # production twelve: the question is where the per-revolution behaviour stops
    # changing, and the comparison reads that from the drift table.
    case "$end_revs" in
        *[!0-9.eE+-]*) echo "ERROR: --end-revs must be a positive number" >&2; exit 2 ;;
    esac
    if ! awk -v value="$end_revs" 'BEGIN { exit !(value > 0) }'; then
        echo "ERROR: --end-revs must be a positive number" >&2
        exit 2
    fi
    if [ "$stage0" -eq 1 ]; then
        echo "ERROR: --end-revs and --stage0 both set the end time; pick one" >&2
        exit 2
    fi
fi
if [ -n "$polar" ]; then
    # Reynolds-sensitivity ablation: a bare committed filename in data/polars/,
    # never a path (it is rendered into the fvOptions #include).
    case "$polar" in
        */*|.*|*" ") echo "ERROR: --polar must be a bare filename in data/polars/ (e.g. S809_CSU_Re0.65M_total.dat)" >&2; exit 2 ;;
        *.dat) ;;
        *) echo "ERROR: --polar must end in .dat" >&2; exit 2 ;;
    esac
    if [ ! -f "$root/data/polars/$polar" ]; then
        echo "ERROR: --polar file not found: data/polars/$polar" >&2; exit 2
    fi
fi
if [ -n "$run_label" ]; then
    # A path-safe token: letters, digits, dot, underscore, hyphen; no leading    # dot/hyphen, so the appended `-<label>` cannot escape the runs/ directory.
    case "$run_label" in
        *[!A-Za-z0-9._-]*|.*|-*)
            echo "ERROR: --run-label must match [A-Za-z0-9._-]+ and not start with '.' or '-'" >&2
            exit 2
            ;;
    esac
fi
if [ "$submit" -eq 1 ] && { [ "$solver" = "iddes" ] || [ -n "$nchordwise" ] \
        || [ -n "$n_elements" ] || [ -n "$ranks_override" ] \
        || [ -n "$end_revs" ] || [ -n "$run_label" ] \
        || [ "$chordwise_pressure" = on ]; }; then
    echo "ERROR: --submit cannot carry --solver iddes, --nchordwise, --n-elements," >&2
    echo "  --ranks, --end-revs, --run-label or --chordwise-pressure;" >&2
    echo "  Stage 3 is submitted through its prepared arrays:" >&2
    echo "  scripts/slurm/stage3.slurm and scripts/slurm/stage3-d64.slurm." >&2
    exit 2
fi
if [ "$submit" -eq 1 ] && [ "$model" = "asm-mesh" ]; then
    echo "ERROR: --submit is not available for -m asm-mesh;" >&2
    echo "  the ASM-mesh runs are prepared through scripts/slurm/asm-mesh.slurm," >&2
    echo "  which is prepared-only and must not be submitted by this change." >&2
    exit 2
fi

# Validates the (speed, mesh, model, sequence, solver) combination and the
# tip-displacement constraint of the selected time step; rejects unsupported
# values with exit 2.
if ! python3 "$root/tools/case_config.py" --select "$speed" "$mesh" "$model" \
        "$sequence" --solver "$solver" >/dev/null; then
    echo "ERROR: unsupported (model, speed, mesh, sequence, solver) combination" >&2
    exit 2
fi

config_ranks=$(python3 -c "import sys; sys.path.insert(0, '$root/tools'); import case_config; print(case_config.load_config()['decomposition']['number_of_subdomains'])")
ranks="$config_ranks"
if [ -n "$ranks_override" ]; then
    ranks="$ranks_override"
fi
# Inside a Slurm allocation the rendered decomposeParDict and `mpirun -np` must
# not ask for more ranks than sbatch allocated.
if [ -n "${SLURM_NTASKS:-}" ]; then
    case "$SLURM_NTASKS" in
        *[!0-9]*)
            echo "ERROR: SLURM_NTASKS is not a positive integer: $SLURM_NTASKS" >&2
            exit 2
            ;;
    esac
    if [ "$ranks" -ne "$SLURM_NTASKS" ]; then
        echo "ERROR: --ranks $ranks does not match SLURM_NTASKS=$SLURM_NTASKS." >&2
        echo "  Re-run with --ranks $SLURM_NTASKS or fix the allocation." >&2
        exit 2
    fi
fi

# Propagate the environment (3) / stale-case (4) exit code.
"$here/check_environment.sh" || exit $?

speed_token=$(printf '%g' "$speed")
run_id="$model-U${speed_token}-$mesh"
if [ -n "$pitch_seq" ]; then
    run_id="$run_id-seq$pitch_seq"
elif [ "$sequence" = "S" ]; then
    run_id="$run_id-seqS"
fi
if [ "$solver" = "iddes" ]; then
    run_id="$run_id-iddes"
fi
if [ -n "$nchordwise" ]; then
    run_id="$run_id-nc$nchordwise"
fi
if [ "$chordwise_pressure" = on ]; then
    run_id="$run_id-cpshape"
    if [ "$chordwise_sample_shift" = on ]; then
        run_id="$run_id-shift"
    fi
fi
if [ "$stage0" -eq 1 ]; then
    run_id="$run_id-s0"
fi
if [ "$refine_level" -gt 0 ]; then
    # Two levels must not share a run directory; level 0 keeps the historical id.
    run_id="$run_id-r$refine_level"
fi
if [ -n "$run_label" ]; then
    run_id="$run_id-$run_label"
fi
run_dir="$root/runs/$run_id"

echo "Preparing $run_id in $run_dir"
render_args=(--mesh "$mesh" --speed "$speed" --domain "$domain" --sequence "$sequence" --case-dir "$run_dir" --solver "$solver" --ranks "$ranks" --refine-level "$refine_level")
if [ -n "$mesh_factor" ]; then
    render_args+=(--mesh-factor "$mesh_factor")
fi
if [ -n "$blade_dz" ]; then
    render_args+=(--blade-dz "$blade_dz")
fi
render_args+=(--pitch-reference "$pitch_reference")
if [ -n "$pitch_seq" ]; then
    render_args+=(--pitch-deg "$pitch_deg")
fi
if [ -n "$end_effects_model" ]; then
    render_args+=(--end-effects-model "$end_effects_model")
fi
if [ -n "$velocity_sample_radius" ]; then
    render_args+=(--velocity-sample-radius "$velocity_sample_radius")
fi
if [ -n "$n_velocity_samples" ]; then
    render_args+=(--n-velocity-samples "$n_velocity_samples")
fi
render_args+=(--nacelle "$nacelle")
if [ -n "$delta_t" ]; then
    render_args+=(--delta-t "$delta_t")
fi
if [ -n "$end_revs" ]; then
    render_args+=(--end-revs "$end_revs")
fi
if [ -n "$nchordwise" ]; then
    render_args+=(--n-chordwise "$nchordwise")
fi
if [ -n "$n_elements" ]; then
    render_args+=(--n-elements "$n_elements")
fi
if [ -n "$rotational_augmentation_model" ]; then
    render_args+=(--rotational-augmentation-model "$rotational_augmentation_model")
fi
if [ -n "$rotational_augmentation" ]; then
    render_args+=(--rotational-augmentation "$rotational_augmentation")
fi
if [ -n "$root_effects" ]; then
    render_args+=(--root-effects "$root_effects")
fi
if [ -n "$tip_effects" ]; then
    render_args+=(--tip-effects "$tip_effects")
fi
if [ -n "$tip_correction" ]; then
    render_args+=(--tip-correction "$tip_correction")
fi
if [ -n "$near_tip_correction" ]; then
    render_args+=(--near-tip-correction "$near_tip_correction")
fi
if [ -n "$div_phi_u" ]; then
    render_args+=(--div-phi-u "$div_phi_u")
fi
if [ -n "$polar" ]; then
    render_args+=(--polar "$polar")
fi
if [ "$stage0" -eq 1 ]; then
    render_args+=(--end-revs 0.25)
fi
if [ "$restart" -eq 1 ]; then
    written_time=""
    if [ -d "$run_dir" ]; then
        # Any positive numeric time directory, including fractional times below
        # 1 s (e.g. 0.417) that a `[1-9]*` glob would miss; `processor*/<time>`
        # directories are covered by the depth-2 search.
        written_time=$(find "$run_dir" -maxdepth 2 -type d -name '[0-9]*' \
            2>/dev/null | awk -F/ '$NF + 0 > 0 {print; exit}')
    fi
    if [ -n "$written_time" ]; then
        # A true resume does not exist yet: --run re-decomposes with
        # `decomposePar -force` (deleting processor*/<time>) and the CSV
        # writers reopen postProcessing/<...>/<start time>/, truncating the
        # first segment; a resumed segment would also land in a new
        # postProcessing/<time>/ the analysis tools do not read. Refuse
        # untouched rather than silently restarting from 0.
        echo "ERROR: --restart cannot resume $run_dir: it holds written state" \
            "(${written_time#"$run_dir"/}); rerunning would restart from 0 and" \
            "truncate its postProcessing CSVs. Run to the full length in one" \
            "allocation (raise --time), or remove processor*/ and postProcessing/" \
            "explicitly to rerun from 0." >&2
        exit 2
    else
        echo "WARNING: --restart requested but no written time exists; using startTime" >&2
    fi
fi
# shellcheck disable=SC2086
python3 "$root/tools/generate_case.py" "${render_args[@]}"

# Initial condition: the committed skeleton keeps 0.org so that `--check`
# stays clean; the run directory gets a real 0/ time directory.
rm -rf "$run_dir/0"
cp -r "$run_dir/0.org" "$run_dir/0"

case "$model" in
    alm) twin="fvOptions.ALM" ;;
    asm) twin="fvOptions.ASM" ;;
    asm-mesh) twin="fvOptions.ASM-MESH" ;;
esac
cp "$run_dir/system/$twin" "$run_dir/system/fvOptions"
echo "Installed $twin as system/fvOptions"

if [ "$chordwise_pressure" = on ]; then
    cp_args=(--run-dir "$run_dir" --table "$root/data/airfoil-cp/S809_Re1M_cp.foam")
    if [ -n "$chordwise_alpha_max" ]; then
        cp_args+=(--alpha-max "$chordwise_alpha_max")
    fi
    if [ "$chordwise_sample_shift" = on ]; then
        cp_args+=(--sample-shift)
    fi
    if ! python3 "$here/applyChordwisePressure.py" "${cp_args[@]}"; then
        echo "ERROR: failed to enable the chordwise pressure shape in $run_dir" >&2
        exit 3
    fi
fi

# The ASM-mesh twin references the imported surface case-relatively; stage the
# committed STL (sha256-checked against the geometry metadata) so the run
# directory is self-contained for restarts and relocation.
staged_stl_sha256=""
if [ "$model" = "asm-mesh" ]; then
    stl_src="$root/../../geometry/stl/phaseVI_blade.stl"
    meta="$root/../../geometry/metadata/phaseVI_blade.json"
    # The sampler applies no element pitch, so the STL bakes the element chord angle of the
    # pitch reference: the committed STL is the twist-zero (v1.2) orientation; any other
    # case is lofted per run with the same pipeline (--dz also resamples the stations).
    if [ -n "$blade_dz" ] || [ "$pitch_reference" != twist-zero ]; then
        eq_dir="$run_dir/.blade-equispaced"
        loft_args=(--pitch-reference "$pitch_reference" --out-dir "$eq_dir")
        if [ -n "$blade_dz" ]; then
            loft_args+=(--dz "$blade_dz")
        fi
        if ! python3 "$root/tools/make_equispaced_blade.py" "${loft_args[@]}" >/dev/null; then
            echo "ERROR: failed to loft the blade surface (pitch reference $pitch_reference, dz ${blade_dz:-committed})" >&2
            exit 3
        fi
        stl_src="$eq_dir/phaseVI_blade.stl"
        meta="$eq_dir/phaseVI_blade.json"
    fi
    if ! staged_stl_sha256=$(python3 "$root/tools/stage_blade_stl.py" \
            --run-dir "$run_dir" --stl "$stl_src" --metadata "$meta"); then
        echo "ERROR: failed to stage the blade STL into $run_dir" >&2
        exit 3
    fi
    echo "Staged blade STL sha256 $staged_stl_sha256"
fi

if [ "$nacelle" = "on" ]; then
    mkdir -p "$run_dir/constant/triSurface"
    cp "$root/geometry/phaseVI_nacelle.stl" "$run_dir/constant/triSurface/phaseVI_nacelle.stl"
    echo "Staged nacelle STL phaseVI_nacelle.stl"
fi

mesh_dir="$root/runs/mesh-$mesh"
if [ "$refine_level" -gt 0 ]; then
    # Level 0 keeps the historical name; above it the level is appended so two
    # levels can never share a directory and borrow each other's mesh.
    mesh_dir="$mesh_dir-r$refine_level"
fi
if [ "$domain" = "squat" ] || [ "$domain" = "tunnel" ]; then
    mesh_dir="$mesh_dir-$domain"
fi
if [ ! -d "$mesh_dir/constant/polyMesh" ]; then
    echo "Shared $mesh mesh at refinement level $refine_level not found; generating it"
    "$here/mesh.sh" "$mesh" --domain "$domain" --refine-level "$refine_level"
fi
rm -rf "$run_dir/constant/polyMesh"
cp -al "$mesh_dir/constant/polyMesh" "$run_dir/constant/polyMesh"
echo "Linked shared $mesh mesh (refinement level $refine_level) from $mesh_dir"

python3 - "$run_dir" "$root" "$model" "$speed_token" "$mesh" "$domain" "$sequence" \
    "$stage0" "$solver" "$nchordwise" "$ranks" "$staged_stl_sha256" "$run_label" \
    "$mesh_factor" "$refine_level" "$blade_dz" "$nacelle" "$pitch_reference" \
    "${pitch_seq:-$sequence}" "$pitch_deg" "$chordwise_pressure" "$chordwise_alpha_max" \
    "$chordwise_sample_shift" <<'PY'
import datetime
import hashlib
import json
import subprocess
import sys
from pathlib import Path

(
    run_dir,
    root,
    model,
    speed,
    mesh,
    domain,
    sequence,
    stage0,
    solver,
    nchordwise,
    ranks,
    staged_stl_sha256,
    run_label,
    mesh_factor,
    refine_level,
    blade_dz,
    nacelle,
    pitch_reference,
    sequence_label,
    pitch_deg,
    chordwise_pressure,
    chordwise_alpha_max,
    chordwise_sample_shift,
) = sys.argv[1:24]
run_dir = Path(run_dir)
root = Path(root)


def git_commit():
    try:
        return subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL,
        ).decode().strip()
    except Exception:
        return "unknown"


config = root / "config" / "case.yaml"
# Effective meshFactor as rendered: --mesh-factor (or the configured value),
# then scaled by 2**refine_level exactly like the generator does.
effective_mesh_factor = (
    float(mesh_factor)
    if mesh_factor
    else float(
        __import__("yaml").safe_load(config.read_text())["turbine"]["gaussian_mesh_factor"]
    )
) * 2.0 ** int(refine_level)
payload = {
    "git_commit": git_commit(),
    "openfoam_version": __import__("os").environ.get("WM_PROJECT_VERSION", "unknown"),
    "config_sha256": hashlib.sha256(config.read_bytes()).hexdigest(),
    "model": model,
    "wind_speed_m_s": float(speed),
    "mesh": mesh,
    "domain": domain,
    "sequence": sequence_label,
    "pitch_deg": float(pitch_deg),
    "solver": solver,
    "n_chordwise": int(nchordwise) if nchordwise else None,
    "mesh_factor": effective_mesh_factor,
    "blade_dz": float(blade_dz) if blade_dz else None,
    "nacelle": nacelle,
    "pitch_reference": pitch_reference,
    "chordwise_pressure": chordwise_pressure or None,
    "chordwise_pressure_alpha_max": float(chordwise_alpha_max) if chordwise_alpha_max else None,
    "chordwise_sample_shift": chordwise_sample_shift or None,
    "ranks": int(ranks),
    "run_label": run_label or None,
    "stage0": stage0 == "1",
    "run_dir": str(run_dir),
    "start_time_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
}
if model == "asm-mesh":
    # Fair-comparison input hash of the staged surface (W3.2); the comparison
    # records it in metrics.json (W3.3).
    payload["staged_stl_sha256"] = staged_stl_sha256
(run_dir / "run.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
print(f"Wrote {run_dir / 'run.json'}")
PY

if [ "$run" -eq 1 ]; then
    cd "$run_dir"
    echo "Decomposing into $ranks subdomains"
    if ! decomposePar -force > log.decomposePar 2>&1; then
        tail -30 log.decomposePar >&2
        echo "ERROR: decomposePar failed" >&2
        exit 3
    fi
    echo "Running pimpleFoam on $ranks ranks"
    # OpenMPI 4.1.4 on SDumont can segfault inside MPI_Init_thread when the ranks
    # span many nodes: the trace is
    #   MPI_Init_thread -> ompi_mpi_init -> mca_bml_base_init
    #     -> btl_openib_component_init -> btl_openib_connect_udcm
    #     -> ibv_create_comp_channel -> ibv_cmd_reg_dm_mr  (signal 11)
    # i.e. the LEGACY openib BTL, selected by the ob1 PML, races in its device-
    # memory registration. The fabric transport on this cluster is UCX, so force
    # the UCX PML and exclude the openib BTL. A 7-node, 48-rank probe (job
    # 11603591) ran all three of {baseline, pml ucx, btl ^openib} successfully,
    # which is why the failure is intermittent rather than node-count
    # deterministic -- but excluding the crashing BTL removes the possibility.
    # Override with TURBINE_MPI_MCA (space-separated --mca flags); set it empty
    # to fall back to the site default.
    mpi_mca="${TURBINE_MPI_MCA---mca pml ucx --mca btl ^openib}"
    # shellcheck disable=SC2086
    if ! mpirun $mpi_mca -np "$ranks" pimpleFoam -parallel > log.pimpleFoam 2>&1; then
        tail -40 log.pimpleFoam >&2
        echo "ERROR: pimpleFoam failed; inspect $run_dir/log.pimpleFoam" >&2
        exit 3
    fi
    echo "Solver finished; log: $run_dir/log.pimpleFoam"
elif [ "$submit" -eq 1 ]; then
    if [ "$stage0" -eq 1 ]; then
        echo "Submitting the Stage 0 job (development queue)"
        sbatch "$here/slurm/stage0.slurm"
    else
        if [ "${TURBINE_LONG_QUEUE_AUTHORIZED:-0}" != "1" ]; then
            echo "ERROR: production submission is gated; export" >&2
            echo "  TURBINE_LONG_QUEUE_AUTHORIZED=1 to submit to the long queue." >&2
            exit 5
        fi
        # Production is blocked until the 7 m/s sign gate has passed (design
        # section 6). The gate file is produced by `comparePhaseVI.py
        # --sign-gate` on the Stage 0 D/32 7 m/s runs.
        gate_file="$root/results/U7-H/sign_gate.json"
        if ! python3 - "$gate_file" <<'PY'
import json
import sys
from pathlib import Path

path = Path(sys.argv[1])
if not path.is_file():
    raise SystemExit(1)
try:
    passed = json.loads(path.read_text(encoding="utf-8")).get("pass") is True
except ValueError:
    passed = False
raise SystemExit(0 if passed else 1)
PY
        then
            echo "ERROR: production submission is blocked without a passing" >&2
            echo "  7 m/s sign gate ($gate_file)." >&2
            echo "  Run comparePhaseVI.py --sign-gate on the Stage 0 ALM/ASM" >&2
            echo "  D/32 7 m/s runs first." >&2
            exit 5
        fi
        echo "Long-queue authorization and sign gate present; submitting the production array"
        sbatch "$here/slurm/production.slurm"
    fi
else
    suggestion="$0 -m $model -u $speed_token -mesh $mesh --sequence ${pitch_seq:-$sequence} --solver $solver --ranks $ranks"
    if [ "$refine_level" -gt 0 ]; then
        suggestion="$suggestion --refine-level $refine_level"
    fi
    if [ -n "$delta_t" ]; then
        suggestion="$suggestion --delta-t $delta_t"
    fi
    if [ -n "$nchordwise" ]; then
        suggestion="$suggestion --nchordwise $nchordwise"
    fi
    if [ -n "$n_elements" ]; then
        suggestion="$suggestion --n-elements $n_elements"
    fi
    if [ -n "$run_label" ]; then
        suggestion="$suggestion --run-label $run_label"
    fi
    if [ -n "$rotational_augmentation_model" ]; then
        suggestion="$suggestion --rotational-augmentation-model $rotational_augmentation_model"
    fi
    if [ -n "$rotational_augmentation" ]; then
        suggestion="$suggestion --rotational-augmentation $rotational_augmentation"
    fi
    if [ -n "$root_effects" ]; then
        suggestion="$suggestion --root-effects $root_effects"
    fi
    if [ -n "$tip_effects" ]; then
        suggestion="$suggestion --tip-effects $tip_effects"
    fi
    if [ -n "$tip_correction" ]; then
        suggestion="$suggestion --tip-correction $tip_correction"
    fi
    if [ -n "$near_tip_correction" ]; then
        suggestion="$suggestion --near-tip-correction $near_tip_correction"
    fi
    if [ -n "$chordwise_pressure" ]; then
        suggestion="$suggestion --chordwise-pressure $chordwise_pressure"
    fi
    if [ -n "$chordwise_alpha_max" ]; then
        suggestion="$suggestion --chordwise-pressure-alpha-max $chordwise_alpha_max"
    fi
    if [ -n "$chordwise_sample_shift" ]; then
        suggestion="$suggestion --chordwise-sample-shift $chordwise_sample_shift"
    fi
    if [ -n "$div_phi_u" ]; then
        suggestion="$suggestion --div-phi-u \"$div_phi_u\""
    fi
    if [ "$pitch_reference" != tip ]; then
        suggestion="$suggestion --pitch-reference $pitch_reference"
    fi
    if [ -n "$polar" ]; then
        suggestion="$suggestion --polar $polar"
    fi
    echo "Prepared $run_id. Run the solver with:"
    echo "  $suggestion --run"
fi
