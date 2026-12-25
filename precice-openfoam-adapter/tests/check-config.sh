#!/bin/sh
# Checks the handling of preciceDict entries on a 2x2x2 icoFoam box.
# Needs an OpenFOAM environment with libpreciceAdapterFunctionObject loadable;
# the valid cases also need the preCICE Python bindings (skipped otherwise).
# CHECK_TIMEOUT (seconds, default 120) bounds each run expected to fail.
#
# Usage: check-config.sh <new work directory> [number of ranks]
set -e -u

[ $# -ge 1 ] || { echo "Usage: $0 <new work directory> [ranks]" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
NP=${2:-1}
mkdir "$1"
cd "$1"
ROOT=$(pwd)
FAILED=0
LIMIT=${CHECK_TIMEOUT:-120}

# Entries of the next case which most cases leave as they are
defaults() {
    PATCH=interface
    WRITE=Force
    READ=
    PARTICIPANT='participant Fluid;'
    FOENTRIES=
}
defaults

header() {
    printf 'FoamFile { version 2.0; format ascii; class %s; object %s; }\n' "$1" "$2"
}

# writeCase <name> <modules> <locations> <connectivity> <FSI entries>
writeCase() {
    mkdir -p "$ROOT/$1/0" "$ROOT/$1/constant" "$ROOT/$1/system"
    cd "$ROOT/$1"
    {
        header dictionary blockMeshDict
        echo 'vertices ((0 0 0) (1 0 0) (1 1 0) (0 1 0) (0 0 1) (1 0 1) (1 1 1) (0 1 1));'
        echo 'blocks (hex (0 1 2 3 4 5 6 7) (2 2 2) simpleGrading (1 1 1));'
        echo 'boundary ('
        echo '    interface { type wall; faces ((4 5 6 7)); }'
        echo '    walls { type wall; faces ((0 3 2 1) (0 1 5 4) (1 2 6 5) (2 3 7 6) (3 0 4 7)); }'
        echo ');'
    } > system/blockMeshDict
    {
        header dictionary controlDict
        echo 'application icoFoam; startFrom startTime; startTime 0; stopAt endTime;'
        echo 'endTime 0.002; deltaT 0.001; writeControl timeStep; writeInterval 1;'
        echo 'functions { adapter { type preciceAdapterFunctionObject;'
        echo "    libs (preciceAdapterFunctionObject); $FOENTRIES } }"
    } > system/controlDict
    {
        header dictionary fvSchemes
        echo 'ddtSchemes { default Euler; } gradSchemes { default Gauss linear; }'
        echo 'divSchemes { default none; div(phi,U) Gauss linear; div((nu*dev2(T(grad(U))))) Gauss linear; }'
        echo 'laplacianSchemes { default Gauss linear orthogonal; }'
        echo 'interpolationSchemes { default linear; } snGradSchemes { default orthogonal; }'
    } > system/fvSchemes
    # shellcheck disable=SC2016 # $p is an OpenFOAM dictionary reference
    {
        header dictionary fvSolution
        echo 'solvers { p { solver PCG; preconditioner DIC; tolerance 1e-10; relTol 0; }'
        echo '    pFinal { $p; } U { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-10; relTol 0; } }'
        echo 'PISO { nCorrectors 2; nNonOrthogonalCorrectors 0; pRefCell 0; pRefValue 100; }'
    } > system/fvSolution
    {
        header dictionary decomposeParDict
        echo "numberOfSubdomains $NP; method simple; coeffs { n ($NP 1 1); }"
    } > system/decomposeParDict
    {
        header dictionary preciceDict
        echo "preciceConfig \"../precice-config.xml\"; $PARTICIPANT"
        echo "modules ($2);"
        echo "interfaces { i1 { mesh Fluid-Mesh; patches ($PATCH); locations $3;"
        echo "    connectivity $4; writeData ($WRITE); readData ($READ); } }"
        echo "FSI { rho rho [1 -3 0 0 0 0 0] 2; nu nu [0 2 -1 0 0 0 0] 0.01; $5 }"
    } > system/preciceDict
    {
        header dictionary transportProperties
        echo 'nu 0.01;'
    } > constant/transportProperties
    {
        header volScalarField p
        echo 'dimensions [0 2 -2 0 0 0 0]; internalField uniform 100;'
        echo 'boundaryField { ".*" { type zeroGradient; } }'
    } > 0/p
    {
        header volVectorField U
        echo 'dimensions [0 1 -1 0 0 0 0]; internalField uniform (0 0 0);'
        echo 'boundaryField { ".*" { type noSlip; } }'
    } > 0/U
    blockMesh > log.blockMesh 2>&1
    if [ "$NP" -gt 1 ]; then
        decomposePar > log.decomposePar 2>&1
    fi
    cd "$ROOT"
}

cat > precice-config.xml <<'XML'
<?xml version="1.0"?>
<precice-configuration>
  <data:vector name="Force" />
  <mesh name="Fluid-Mesh" dimensions="3"><use-data name="Force" /></mesh>
  <mesh name="Solid-Mesh" dimensions="3"><use-data name="Force" /></mesh>
  <participant name="Fluid">
    <provide-mesh name="Fluid-Mesh" />
    <write-data name="Force" mesh="Fluid-Mesh" />
  </participant>
  <participant name="Solid">
    <receive-mesh name="Fluid-Mesh" from="Fluid" />
    <provide-mesh name="Solid-Mesh" />
    <read-data name="Force" mesh="Solid-Mesh" />
    <mapping:nearest-neighbor direction="read" from="Fluid-Mesh" to="Solid-Mesh" constraint="consistent" />
  </participant>
  <m2n:sockets acceptor="Fluid" connector="Solid" exchange-directory=".." />
  <coupling-scheme:serial-explicit>
    <participants first="Fluid" second="Solid" />
    <max-time value="0.002" />
    <time-window-size value="0.001" />
    <exchange data="Force" mesh="Fluid-Mesh" from="Fluid" to="Solid" />
  </coupling-scheme:serial-explicit>
</precice-configuration>
XML

runSolver() {
    if [ "$NP" -gt 1 ]; then
        timeout "$LIMIT" mpirun -np "$NP" icoFoam -parallel
    else
        timeout "$LIMIT" icoFoam
    fi
}

# expectFatal <name> <message> <writeCase arguments>
expectFatal() {
    name=$1
    message=$2
    shift 2
    writeCase "$name" "$@"
    status=0
    (cd "$ROOT/$name" && runSolver > log.icoFoam 2>&1) || status=$?
    if [ "$status" -ne 0 ] && [ "$status" -ne 124 ] && grep -q -F "$message" "$name/log.icoFoam"; then
        echo "PASS $name (exit $status): $(grep -m1 -F "$message" "$name/log.icoFoam")"
    else
        echo "FAIL $name (exit $status), see $ROOT/$name/log.icoFoam"
        FAILED=1
    fi
    defaults
}

expectFatal badLocations '"locations = faceCenter" for mesh "Fluid-Mesh" is invalid' FSI faceCenter false ''
expectFatal connectivity '"connectivity true" is not supported' FSI faceCenters true ''
expectFatal badSolverType 'Invalid entry "solverType incompresible"' FSI faceCenters false 'solverType incompresible;'
expectFatal badModule 'Unknown name "fsi" in the entry "modules"' 'FSI fsi' faceCenters false ''

PATCH=nowhere
expectFatal missingPatch 'Patch "nowhere" does not exist' FSI faceCenters false ''
READ=Foo
expectFatal unknownReadData 'how to read "Foo"' FSI faceCenters false ''
WRITE=Foo
expectFatal unknownWriteData 'how to write "Foo"' FSI faceCenters false ''
PARTICIPANT=
expectFatal missingParticipant "Entry 'participant' not found" FSI faceCenters false ''
# The "errors" setting of the function object must not keep the run going
PATCH=nowhere
FOENTRIES='errors ignore;'
expectFatal errorsIgnore 'Patch "nowhere" does not exist' FSI faceCenters false ''
PARTICIPANT=
FOENTRIES='errors warn;'
expectFatal errorsWarn "Entry 'participant' not found" FSI faceCenters false ''
FOENTRIES='region nowhere;'
expectFatal badRegion 'nowhere' FSI faceCenters false ''

if ! python3 -c 'import precice' 2> /dev/null; then
    echo "SKIP valid cases: the preCICE Python bindings are not available"
    exit "$FAILED"
fi

# The partner runs one directory below ROOT, like the solver, so that both
# resolve the exchange directory ".." to ROOT.
mkdir partnerDir

# runValid <name> <FSI entries>: couples with partner.py and prints the last Force
runValid() {
    writeCase "$1" FSI faceCenters false "$2"
    (cd "$ROOT/partnerDir" && timeout 150 python3 "$HERE/partner.py" "$ROOT/precice-config.xml" > "$ROOT/$1/log.partner" 2>&1) &
    partner=$!
    status=0
    (cd "$ROOT/$1" && runSolver > log.icoFoam 2>&1) || status=$?
    wait "$partner" || status=$?
    echo "RUN $1 (exit $status): $(grep '^FORCE' "$1/log.partner" | tail -n 1)"
    windows=$(grep -c '^FORCE' "$1/log.partner") || true
    if [ "$status" -ne 0 ] || [ "$windows" -ne 2 ]; then
        echo "FAIL $1: exit $status, $windows coupling windows (2 expected)"
        FAILED=1
    else
        echo "PASS $1: $windows coupling windows"
    fi
}

runValid noPRef ''
runValid pRefZero 'pRef 0;'
runValid pRef40 'pRef 40;'

exit "$FAILED"
