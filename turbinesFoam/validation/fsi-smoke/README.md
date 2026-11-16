# ASM FSI smoke test

Minimal two-participant harness to exercise the turbinesFoam actuator-surface
FSI provider end to end, before the real structural solver is wired in.

```
Fluid  = OpenFOAM (Phase VI ASM-MESH base case) + precice-openfoam-adapter
Solid  = dummy-solid (mock structural participant, spring law)
```

The interface is the imported blade point cloud. The fluid publishes the
aerodynamic `Force` (newtons, global frame; incompressible solvers scale the per-unit-density
element force by the blade dictionary `rho`, default 1.0) and reads `Displacement`; the dummy applies
`u = k * F` (clamped) and returns it on the same vertices.

This is a **behaviour** test: it verifies that the point cloud registers, the
forces are written, the displacements are read and applied, and the coupling is
stable. It is not a validation of the structural response.

## Layout

```
precice-config.xml          two participants, nearest-neighbor mapping
dummy-solid/
    solverdummy.cpp         mock structural participant (preCICE)
    build.sh                build with GCC 14 (matching libstdc++)
tools/
    stl_vertices.py         unique binary-STL vertices -> coordinates file
    shell_nodes.py          coarser / shifted structural node set (+ triangles)
scripts/
    wire_case.py            case wiring, solid node set and mapping selection
    run_case.sh             fluid + dummy launcher
    check_coupling.py       coupling correctness checks
```

## Build the dummy

```sh
cd dummy-solid && ./build.sh
```

preCICE lives in the project venv and is built with GCC 14; the system `g++`
(8.5) cannot link it. `build.sh` defaults to `/scratch/app/gcc/14.2.0/bin/g++`
and `~/venv`; override `GXX`, `VENV`, `GCC_LIB` if needed.

## Interface coordinates

The dummy must share the fluid point cloud. Extract it from the same STL the
actuator surface reads:

```sh
python3 tools/stl_vertices.py \
    ../../geometry/stl/phaseVI_blade.stl \
    runs/<id>/solid-coords.dat
```

The preCICE nearest-neighbor mapping only needs the coordinates (order is
irrelevant), so the fluid and the solid may differ in vertex count; using the
same STL gives an exact 1:1 cloud. For a different node set see the
non-matching section below.

## Non-matching solid mesh (shell-like nodes)

The real structural solver owns its nodes (shell MITC3/4), not the fluid
cloud. To test that path generate a different node set from the same STL:

```sh
# voxel-cluster the STL vertices (cell h in metres): coarser, shifted nodes,
# with a triangle connectivity remapped from the STL
python3 tools/shell_nodes.py ../../geometry/stl/phaseVI_blade.stl \
    runs/<id>/shell-nodes.dat --mode cluster --cell 0.05 \
    --triangles runs/<id>/shell-tri.dat
# or one node per STL triangle (centroids; no connectivity)
python3 tools/shell_nodes.py <stl> runs/<id>/shell-nodes.dat --mode centroids
```

Wire it with `wire_case.py` (`{i}` is the blade index; the files are copied into
the run directory as `solid-coords-blade<i>.dat` / `solid-triangles-blade<i>.dat`):

```sh
python3 scripts/wire_case.py --run-dir <run> --blades 1 --static \
    --solid-coords 'runs/<id>/shell-nodes.dat' \
    --solid-triangles 'runs/<id>/shell-tri.dat' \
    --mapping nearest-projection --write-mapping nearest-projection
```

| Option | Meaning |
|---|---|
| `--solid-coords P` | per-blade structural node file (default: the fluid `coords-blade<i>.dat`) |
| `--solid-triangles P` | per-blade triangle connectivity (needs `--solid-coords`); the dummy calls `setMeshTriangles` when preCICE asks for connectivity |
| `--mapping M` | method of the read (force, `conservative`) mapping Fluid -> Solid; default `nearest-neighbor` (unchanged) |
| `--write-mapping M` | method of the write (displacement, `consistent`) mapping Solid -> Fluid; default = `--mapping` |

`solid-meshes.dat` is `<meshName> <coordinatesFile> [<trianglesFile>]`.

Mapping methods, checked against `precice-tools xml` of preCICE 3.4.1 (the
`~/venv` build). All of them accept the constraints `conservative`,
`consistent`, `scaled-consistent-surface` and `scaled-consistent-volume`
(the `scaled-*` ones need connectivity):

| Method (`wire_case.py` name) | conservative (force) | consistent (displacement) | connectivity |
|---|---|---|---|
| `nearest-neighbor` | yes: exact force sum, moment error ~ \|F\| x node offset | yes | none |
| `nearest-projection` | yes: projects on the triangles of the *target* mesh (the Solid mesh) | yes: projects on the triangles of the *source* mesh (the Solid mesh) | Solid triangles required; without them preCICE warns and falls back to nearest-neighbor, so `wire_case.py` refuses it |
| `rbf-global-direct` | yes | yes | none (dense solve, fine for the test sizes) |
| `rbf-pum-direct` | yes | yes | none (use for large clouds; `project-to-input` is on by default, suited to shells) |

Not offered: `linear-cell-interpolation` (2D meshes only), the multiscale and
coarse-graining mappings. Which pair conserves the **moment** is a property of
the mapping, not of preCICE's constraint: a conservative map always conserves
the force sum; the per-element moment is only conserved up to the mapping
error, which is what `check_coupling.py --conservation` measures. The
projection/RBF behaviour above is the documented preCICE v3 semantics; it was
not exercised in a live coupling here.

## Correctness checks

```sh
python3 scripts/check_coupling.py <run-dir> [--static] [options]
```

Default (unchanged): point-wise force equality, displacement fluid == solid,
non-zero displacement, rotation. Extensions, all opt-in:

| Option | Default | Meaning |
|---|---|---|
| `--non-matching` | off | solid mesh is not the fluid cloud: skip the point-wise force/displacement comparison |
| `--conservation` | off | per blade, fluid vs solid total force sum and total moment about `--origin` (axis component reported); solid positions from the solid trace columns `x y z`, else `solid-meshes.dat` |
| `--tol-force-sum R` | `1e-6` | relative to `sum\|F\|` |
| `--tol-moment R` | `1e-6` | relative to `sum\|r x F\|`; loosen for non-matching nearest-neighbor |
| `--elements DIR` | off | per element patch (with `--conservation`): vertices grouped by the nearest element along the span (1-D Voronoi of the CSV element positions at the first matched time) on both sides; patch force vs `fx,fy,fz` of `DIR/*blade<i>.element<k>.csv`, patch moment about the element position vs `mx,my,mz` when the CSV has them (otherwise reported and skipped) |
| `--rho R` | `1.0` | CSV force scale (the fluid trace is in N, the incompressible CSV per unit density) |
| `--tol-elem-force R` | `1e-4` | patch vs CSV (CSV has 6 significant digits) |
| `--time-tol T` | `1e-9` | window time vs CSV time (also relative 1e-5) |
| `--rigid SPEC` | off | fluid-read displacement must equal the rigid motion at the reference vertex positions (see below) |
| `--tol-rigid M` | `1e-9` | absolute error [m]; with a non-matching nearest-neighbor map the rotation part is off by about `angle x node offset` |

Moments use the reference positions (first fluid window): the preCICE meshes are
fixed at their initial coordinates even when the rotor turns. The element CSV
written by `actuatorLineElement` has `fx,fy,fz` but no cm / moment columns, so
with it the moment-vs-CSV comparison is skipped. The moment columns come with the
pressure export (`fsi { forceDistribution pressure; }`, see the turbinesFoam
README): the bladeSurface station CSV `postProcessing/bladeSurface/<owner>.surface.csv`
then carries `pivot_x..z`, `mx..mz` and the SI `force_x..z`, and `--elements` reads
it (`--elements postProcessing/bladeSurface --rho <blade rho>`) when the directory has
no `*blade<i>.element<k>.csv`. The values are SI (the checker divides by `--rho` so the
common comparison applies) and the moment is about the **quarter-chord pivot**
(`pivot_x..z`, used as the element position for the patch assignment and the moment
about it); for `chordMount 0.25` that is the element CSV position, otherwise it differs
from it by `(chordMount - 0.25) c` along the chord, which is why the pivot columns are
the pivot of record.

## Rigid-body displacement mode

```sh
solverdummy precice-config.xml Solid solid-meshes.dat solid-trace.dat \
    --rigid tx,ty,tz,ax,ay,az,angle,cx,cy,cz
DUMMY_ARGS="--rigid ..." scripts/run_case.sh <run-dir>
python3 scripts/check_coupling.py <run-dir> --rigid tx,ty,tz,ax,ay,az,angle,cx,cy,cz
```

The dummy writes `u(X) = t + R(a, angle)(X - c) - (X - c)` at every structural
node (Rodrigues rotation of `angle` radians about axis `a` through `c`, no clamp,
force ignored) instead of `u = kF`. The same formula runs in `check_coupling.py`,
which verifies that the displacement the fluid reads (consistent map) matches
the rigid motion at each fluid vertex. The solid trace now also carries the node
position (`x y z` columns appended; the previous columns are unchanged).

## Case wiring (fluid side)

On top of the rendered ASM-MESH base case:

1. `system/fvOptions`: add the `fsi` block to the blade subdictionary
   (`blade1`; `blade2` inherits with `$blade1`, so give the second blade
   distinct field names or disable it for a single-cloud test):

   ```
   fsi
   {
       coordinateField     surfaceCoords;
       forceField          surfaceForces;
       displacementField   surfaceDisplacement;
   }
   ```

2. `system/preciceDict`:

   ```
   preciceConfig "precice-config.xml";
   participant   Fluid;
   modules       (generic);

   interfaces
   {
       ActuatorSurface
       {
           mesh            Fluid-Mesh;
           locations       pointCloud;
           coordinateField surfaceCoords;

           writeData
           (
               Force
               {
                   name        Force;
                   solver_name surfaceForces;
               }
           );
           readData
           (
               Displacement
               {
                   name        Displacement;
                   solver_name surfaceDisplacement;
               }
           );
       };
   };
   ```

   `locations pointCloud` + the `generic` module are enough: the FSI module is
   not required for a point-cloud interface.

3. `system/controlDict`: load the adapter and add the function object:

   ```
   libs
   (
       "libturbinesFoam.so"
       "libpreciceAdapterFunctionObject.so"
   );

   functions
   {
       preCICE_Adapter
       {
           type preciceAdapterFunctionObject;
       }
   }
   ```

## Run

Launch the two participants concurrently (the adapter waits for the solid). On
the development queue, run both in a single allocation: the OpenFOAM solver in
the background and the dummy in the foreground, both writing to the same
`precice-config.xml`.

See `scripts/` for the SLURM driver.

## IEA rotors (uniform vs pressure export)

`wire_case.py` on a three-bladed case: the coupled blades get the `fsi` block,
every other blade that inherits `$blade1;` gets `#remove fsi;` right after the
inclusion. `--keep-unwired` keeps blade2 with `--blades 1` (otherwise removed,
the Phase VI single-blade case). `--pressure-tables DIR` adds
`forceDistribution pressure`, one `cpTables` entry per `DIR/<airfoil>_cp.foam`
and `cpStations DIR/stations_airfoils.foam` (absolute paths; airfoils without a
table fall back to the area share).

```sh
# one run directory from a rendered IEA asm-mesh run (mesh linked, not copied)
sh scripts/prepare_iea_case.sh <iea-run> <run-dir> uniform|pressure [tables-dir]

# both exports, one-way (zero rigid motion), on the dev queue, from fsi-smoke/
sbatch -p sequana_cpu_dev --ntasks=96 \
  --export=ALL,TEMPLATE=<iea-run>,OUT=<out>,LIB_DIR=<libturbinesFoam dir>,ADAPTER_DIR=<adapter dir> \
  scripts/slurm/iea-smoke.slurm          # STEPS (8), MODES, TABLES optional

# per-element moment about the pivot and blade torsion, uniform vs pressure
python3 ../tools/compare_fsi_exports.py <out>/uniform <out>/pressure --origin 0,0,0 --axis <rotor axis>
```

`prepare_iea_case.sh` anchors the template's relative polar `#include` paths,
starts from time 0 and sets the preCICE time window to `deltaT`.
