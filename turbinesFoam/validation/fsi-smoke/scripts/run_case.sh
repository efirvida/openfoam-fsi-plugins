#!/bin/sh
# Run one ASM FSI smoke case: the fluid (OpenFOAM + adapter) and the mock
# structural participant concurrently.
#
# Usage:
#   run_case.sh <run-dir> [max-time]
#
# Environment:
#   RANKS   number of fluid ranks (default 1). >1 runs decomposePar and
#           mpirun -np RANKS pimpleFoam -parallel; the dummy stays serial.
#   DUMMY_ARGS  extra dummy arguments, e.g. "--rigid 0.01,0,0,0,0,1,0.02,0,0,0"
#           (rigid-body displacement mode, see the README).
#
# <run-dir> is a rendered + wired run directory (see wire_case.py). The mesh is
# generated here if it is missing. The fluid is launched first; the script waits
# for the sampler to write the reference cloud (coords-blade<i>.dat) before
# starting the dummy, so both register the same point cloud.
set -e -u

CASE="${1:?usage: run_case.sh <run-dir> [max-time]}"
MAXTIME="${2:-}"

HARNESS="${HARNESS:-$(cd "${0%/*}/.." && pwd)}"
DUMMY="$HARNESS/dummy-solid/solverdummy"

if [ ! -x "$DUMMY" ]; then
    echo "run_case.sh: dummy not built: $DUMMY (run dummy-solid/build.sh)" >&2
    exit 2
fi

cd "$CASE"

# ---- Mesh and initial fields ----------------------------------------------
if [ ! -d constant/polyMesh ] || [ ! -f constant/polyMesh/faces ]; then
    echo "run_case.sh: generating the mesh"
    blockMesh > log.blockMesh 2>&1
    topoSet > log.topoSet 2>&1
fi

rm -rf 0
cp -r 0.org 0

# Optional short run: cap endTime and keep the preCICE window count in sync
if [ -n "$MAXTIME" ]; then
    DT=$(sed -n 's/^deltaT \([0-9.eE+-]*\);.*/\1/p' system/controlDict)
    WINDOWS=$(awk -v t="$MAXTIME" -v dt="$DT" 'BEGIN { print int(t/dt + 0.5) }')

    sed -i "s/^endTime .*/endTime ${MAXTIME};/" system/controlDict
    sed -i "s/<max-time-windows value=\"[0-9]*\" \/>/<max-time-windows value=\"${WINDOWS}\" \/>/" precice-config.xml

    echo "run_case.sh: endTime ${MAXTIME} s = ${WINDOWS} windows (dt ${DT})"
fi

# Remove stale reference clouds so the wait below is meaningful
rm -f coords-blade*.dat

# ---- Launch the fluid -----------------------------------------------------
RANKS="${RANKS:-1}"
FLUID_CMD="pimpleFoam"

if [ "$RANKS" -gt 1 ]; then
    echo "run_case.sh: decomposing into $RANKS subdomains"
    sed -i "s/^numberOfSubdomains .*/numberOfSubdomains ${RANKS};/" system/decomposeParDict
    decomposePar -force > log.decomposePar 2>&1
    FLUID_CMD="mpirun -np ${RANKS} pimpleFoam -parallel"
fi

echo "run_case.sh: starting the fluid ($FLUID_CMD)"
$FLUID_CMD > log.pimpleFoam 2>&1 &
FLUID=$!

# ---- Wait for the reference cloud -----------------------------------------
echo "run_case.sh: waiting for the reference cloud"
i=0
while [ "$i" -lt 120 ] && [ ! -f coords-blade1.dat ]; do
    if ! kill -0 "$FLUID" 2>/dev/null; then
        echo "run_case.sh: the fluid exited before writing the reference cloud" >&2
        tail -30 log.pimpleFoam >&2
        exit 3
    fi
    sleep 5
    i=$((i + 1))
done

if [ ! -f coords-blade1.dat ]; then
    echo "run_case.sh: timed out waiting for coords-blade1.dat" >&2
    kill "$FLUID" 2>/dev/null || true
    exit 4
fi

# the file appears before it is complete (T7 rerun: the dummy read 223 of 2891
# vertices): wait until the vertex count of its header is reached
j=0
while [ "$j" -lt 60 ]; do
    want=$(sed -n '1s/^[^(]*(\([0-9][0-9]*\)).*/\1/p' coords-blade1.dat)
    have=$(grep -vc '^#' coords-blade1.dat || true)
    if [ -n "$want" ] && [ "$have" -ge "$want" ]; then break; fi
    # no vertex count in the header (not a sampler file): do not wait for it
    if [ -z "$want" ] && [ "$j" -ge 2 ]; then break; fi
    sleep 1
    j=$((j + 1))
done

# ---- Launch the solid -----------------------------------------------------
echo "run_case.sh: starting the dummy solid"
# shellcheck disable=SC2086  # DUMMY_ARGS is a word list on purpose
"$DUMMY" precice-config.xml Solid solid-meshes.dat solid-trace.dat ${DUMMY_ARGS:-} > log.solid 2>&1 &
SOLID=$!

# ---- Wait for both, with a watchdog ----------------------------------------
# A rank that dies of a floating point exception leaves mpirun and the solid
# waiting for each other until the walltime: stop both when the fluid log shows
# the trap (exit 5), and stop the solid when the fluid has exited (or the fluid
# when the solid has, abnormally, for longer than WATCHDOG_GRACE seconds).
POLL="${WATCHDOG_POLL:-10}"
GRACE="${WATCHDOG_GRACE:-60}"
FLUID_STATUS=0
CRASHED=0
SOLID_GONE=0
while kill -0 "$FLUID" 2>/dev/null; do
    if grep -q -E 'sigFpe::sigHandler|FOAM FATAL' log.pimpleFoam 2>/dev/null; then
        sleep "$POLL"   # let the other ranks flush their traces
        echo "run_case.sh: the fluid crashed (floating point exception or FOAM FATAL ERROR in log.pimpleFoam); stopping the job" >&2
        kill "$FLUID" 2>/dev/null || true
        CRASHED=1
        break
    fi
    if ! kill -0 "$SOLID" 2>/dev/null; then
        SOLID_GONE=$((SOLID_GONE + POLL))
        if [ "$SOLID_GONE" -gt "$GRACE" ]; then
            echo "run_case.sh: the solid exited and the fluid did not follow within ${GRACE} s; stopping the fluid" >&2
            kill "$FLUID" 2>/dev/null || true
            CRASHED=6
            break
        fi
    fi
    sleep "$POLL"
done
wait "$FLUID" || FLUID_STATUS=$?
if [ "$CRASHED" -ne 0 ]; then
    FLUID_STATUS=$((CRASHED == 1 ? 5 : CRASHED))
fi
# the fluid is gone: the solid gets WATCHDOG_GRACE seconds to finish, then it is stopped
waited=0
while kill -0 "$SOLID" 2>/dev/null && [ "$waited" -lt "$GRACE" ]; do
    sleep "$POLL"
    waited=$((waited + POLL))
done
kill "$SOLID" 2>/dev/null || true
wait "$SOLID" || true

echo "run_case.sh: fluid exit=$FLUID_STATUS"
echo "run_case.sh: last fluid lines:"
tail -12 log.pimpleFoam || true
echo "run_case.sh: last solid lines:"
tail -12 log.solid || true

exit "$FLUID_STATUS"
