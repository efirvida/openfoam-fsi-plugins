# rotorMotion

Mesh motion for FSI of rotating machinery, on sliding-interface (AMI), overset
and plain meshes, in one library.

Build: `./Allwmake` → `librotorMotion.so`, installed to `$FOAM_USER_LIBBIN`.
It links `liboverset`.

| Run-time type | Selected by | Sources |
| --- | --- | --- |
| motion solver `rotorMotion` (coefficients `rotorMotionCoeffs`) | `motionSolver` | `motionSolver/` |
| diffusivity `boundaryDecay` | `diffusivity` | `motionSolver/` |
| mesh class `rotorOversetFvMesh` | `dynamicFvMesh` | `oversetMesh/` |
| `Function1` `coupledAngularVelocity` | `omega` | `angularVelocity/` |

Tests are in `tests/`.

## Deprecated names

This library replaces three: `libsolidBodyDisplacementLaplacianZoneFvMotionSolver`,
`libdynamicOversetZoneDisplacementFvMesh` and `libfsiOmega`. **The old library
names are gone**: every `libs`, `motionSolverLibs` and `dynamicFvMeshLibs` entry
that names one has to name `rotorMotion`. The old type names still select the
same code and print one warning:

| Old | New |
| --- | --- |
| `motionSolver solidBodyDisplacementLaplacianZone` | `motionSolver rotorMotion` |
| `solidBodyDisplacementLaplacianZoneCoeffs` | `rotorMotionCoeffs` |
| `dynamicFvMesh dynamicOversetZoneDisplacementFvMesh` | `dynamicFvMesh rotorOversetFvMesh` |
| `omega preciceOmega` | `omega coupledAngularVelocity` |

Each solver name reads only its own coefficients dictionary. `omegaCoeffs` and
the restart file `<time>/uniform/preciceOmegaAngle.<fieldName>` are unchanged, so
existing runs restart.

## Why the motion solver exists

Stock OpenFOAM gives you either a prescribed rigid transform or a multi-solver list, and
neither expresses the motion of an FSI rotor in one place:

- `solidBodyMotionFvMesh` with a `solidBodyMotionFunction` (e.g. `rotatingMotion`) applies a
  **prescribed** rigid transform to the mesh. The transform is a function of time only; there
  is no input for a displacement field solved on the blade surface.
- `dynamicMotionSolverListFvMesh` (the "multibody" configuration) composes **several**
  motion solvers and accumulates their point displacement. Composing an FSI displacement
  field with a rigid rotation through that mechanism accumulates motion rather than
  superimposing it in the physical order, and it puts the case behind a `solvers { ... }`
  dictionary.

`rotorMotion` is one motion solver that does all four steps in the right order:

1. takes the structural displacement `u_fsi` from a patch,
2. diffuses it inside the rotation zone with a Laplacian,
3. applies the rigid rotation to the **deformed** zone (or, with `displacementFrame inertial;`, to the
   undeformed zone and adds the displacement afterwards),
4. keeps the deformation from leaking past the zone boundary and past an AMI interface.

> **Pending author rationale.** The paragraphs above state only what is verifiable in this
> repository: what the solver does and which stock component it stands in for. The author's
> own reasons for choosing this route, and any evaluation that supported it, are not written
> yet and belong here.

## The FSI motion model

The solver implements

```text
U_total(x) = R(t) · (x + u_fsi(x)) - x     displacementFrame body (default)
U_total(x) = R(t) · x + u_fsi(x) - x       displacementFrame inertial
```

where

- `x` are the original point coordinates,
- `u_fsi` is the structural deformation from the FSI solver, applied on the reference patch
  named in the `inverseDistance(...)` diffusivity and propagated diffusively inside the
  rotation zone,
- `R(t)` is the rigid rotation from the configured `solidBodyMotionFunction`.

**The order of operations is the point.** With `body`, the deformation is applied first and the
rotation second:

1. deform: `x' = x + u_fsi`
2. rotate: `x_final = R(t) · x'`

This is what a real blade does: it deflects under aerodynamic load, and the already-deformed
blade then rotates.

### Displacement frame

`displacementFrame` (in `rotorMotionCoeffs`) states in which components the
structural solver sends `u_fsi`. It is printed at start-up; any other word is a fatal error.

| Value | `u_fsi` is in | New position |
| --- | --- | --- |
| `body` (default) | the frame rotating with the zone | `R (x0 + d)` |
| `inertial` | fixed global axes, already rotated by the structural solver | `R x0 + d` |

`d` is the diffused displacement. It may be diffused either way because the Laplacian is linear, the
diffusivity is a scalar, `R` is uniform in space and the displacement is zero on the zone boundary.
The key also applies when the whole mesh moves; all later steps (decay, frozen points, 2D
correction, processor averaging, overset masks) are the same for both.

The AeroElast corotational rotor solver writes R(θ) u, the elastic displacement in inertial
components, so it needs:

```c++
rotorMotionCoeffs
{
    displacementFrame  inertial;
    // ...
}
```

`axis` and `origin` must match those of the structural solver. See the
[frame contract](../README.md#frame-contract-of-the-fsi-rotor-coupling).

The Laplacian diffusion (`div(gamma nabla U) = 0`) propagates `u_fsi` from the reference patch
through the rotation zone. With a zone selected, the cells outside it and the zone cells that
neighbour them (also across processor and cyclic faces) are held at zero displacement, so the
deformation cannot diffuse outside the zone and `cellDisplacement` is zero there. Overset hole
cells are held at zero as well. The constraint is applied with `fvMatrix::setValues`.

## Zone selection

| Input | Effect |
| --- | --- |
| `cellZone <name>` | the named cell zone rotates rigidly and carries the deformation; the rest of the mesh does not move (`cellDisplacement` is held at zero there) |
| `cellSet <name>` | same, selected by cell set |
| neither | the rigid transform is applied to the full mesh |

Use one or the other, never both. A zone name that does not exist is a fatal error, but a
misspelled *key* (for example `cellzone`) is not detected: the solver then reports
`Applying rigid transform to entire mesh` and rotates everything, so check that line in the log.

### Other optional entries

| Entry | Default | Effect |
| --- | --- | --- |
| `frozenPointsZone <pointZone>` | none | points of that zone are put back at their reference position after the motion. A name that matches no point zone is ignored without a message |
| `interpolation <word>` | `motionInterpolation` default | cell-to-point interpolation of the displacement, as in the stock `displacementLaplacian` solver. Read as a single word |

## AMI protection

### `boundaryDecay` diffusivity

With AMI meshes, a non-linear diffusivity function can propagate deformation all the way to
the AMI boundary and break the interface connectivity. `boundaryDecay` wraps any existing
diffusivity chain and ramps it to zero near the selected patches:

```text
patch AMI        decayDistance          interior
   |                 |
   |  D=0  --smooth--  D=D_base
   |                 |
```

```c++
diffusivity  boundaryDecay 0.05 (AMI.*) quadratic inverseDistance (blade);
```

| Parameter | Example | Description |
| --- | --- | --- |
| `decayDistance` | `0.05` | distance (m) from the AMI where the diffusivity ramps from 0 to 1 |
| `patchNames` | `(AMI.*)` | regex matching the AMI boundary patches |
| `baseDiffusivity` | `quadratic inverseDistance (blade)` | any existing `motionDiffusivity` chain |

The decay factor is a quintic smooth-step (`6x^5 - 15x^4 + 10x^3`), so it is C2 continuous
(zero first and second derivatives) at both ends of the transition.

### `displacementDecay` clamping

`boundaryDecay` keeps the deformation from *reaching* the AMI, but the `cyclicAMI` boundary
condition can still interpolate non-zero displacement back onto AMI points during
`correctBoundaryConditions()`. `displacementDecay` clamps the solved displacement afterwards,
guaranteeing zero motion at the interface:

```c++
displacementDecay
{
    distance  0.05;      // decay length (m)
    patches   (AMI.*);   // regex matching the boundary patches
}
```

| Parameter | Example | Description |
| --- | --- | --- |
| `distance` | `0.05` | distance (m) from the patches over which the displacement ramps 0 → 1 |
| `patches` | `(AMI.*)` | regex matching the patches near which to clamp |

Behaviour:

- points/cells **outside** the rotation zone: displacement set to exactly zero;
- points/cells **inside** the zone: quintic smooth-step decay over `distance`, measured from
  the patches with `patchWave`;
- applied after `correctBoundaryConditions()` in `curPoints()` and after the solve in
  `solve()`, so `cyclicAMI` interpolation cannot reintroduce non-zero displacement at the
  interface;
- skipped in `moveAllCells` mode (no zone selected).

## Full example (non-overset)

`constant/dynamicMeshDict`:

```c++
dynamicFvMesh   dynamicMotionSolverFvMesh;

motionSolverLibs
(
    "librotorMotion.so"
    "libfvMotionSolvers.so"
);

motionSolver    rotorMotion;

rotorMotionCoeffs
{
    // use cellZone OR cellSet, not both
    cellZone    rotorZone;
    // cellSet  rotorCells;

    solidBodyMotionFunction rotatingMotion;

    rotatingMotionCoeffs
    {
        origin  (0 0 0);
        axis    (0 1 0);
        omega   158;   // rad/s, or any Function1<scalar>
    }

    diffusivity quadratic inverseDistance (rotorTip);

    // for AMI meshes, wrap the chain to protect the interface:
    // diffusivity boundaryDecay 0.05 (AMI.*) quadratic inverseDistance (rotorTip);

    // optionally clamp the displacement near the AMI after the solve:
    // displacementDecay
    // {
    //     distance 0.05;
    //     patches (AMI.*);
    // }
}
```

`system/controlDict` must load the standard motion libraries:

```c++
libs (fvMotionSolvers);
```

## Driving the rotation from an FSI solver

Set `omega` to the `coupledAngularVelocity` Function1 (below) so the angular
velocity comes from the coupled structural solver instead of a constant.

## Overset meshes

`rotorOversetFvMesh` is an overset (chimera) `dynamicFvMesh` that drives **one**
motion solver, so an FSI rotor case keeps the plain `dynamicMotionSolverFvMesh`
configuration while running on an overset mesh.

### Why the class exists

OpenFOAM's overset support is reached through `dynamicOversetFvMesh`, whose
`dynamicMotionSolverListFvMesh` base composes a **list** of motion solvers and accumulates
their point displacement. For an FSI rotor that means:

- the case has to be written as a `solvers { ... }` dictionary of multiple motion solvers,
- and the accumulation semantics of that list are what produce the wrong motion when the
  rotation and the solved FSI displacement have to be superimposed, not summed.

This class follows the overset integration pattern of the native `dynamicOversetFvMesh` —
the same overset lifecycle, update and write behaviour — but it derives from
`dynamicMotionSolverFvMesh`, the **single**-motion-solver configuration. The result is that

```c++
dynamicFvMesh   rotorOversetFvMesh;
motionSolver    rotorMotion;
```

keeps working exactly like the non-overset case, with no `solvers { ... }` block.

> **Pending author rationale.** The paragraphs above state only what is verifiable in this
> repository: what the class does and which stock component it stands in for. The author's
> own reasons for choosing this route, and any evaluation that supported it, are not written
> yet and belong here.

### Usage

The only differences from the non-overset configuration are the `dynamicFvMesh` type and the
`libs (...)` line in `controlDict`. The motion solver syntax is identical.

`constant/dynamicMeshDict`:

```c++
dynamicFvMesh   rotorOversetFvMesh;

motionSolverLibs
(
    "librotorMotion.so"
    "libfvMotionSolvers.so"
);

motionSolver    rotorMotion;

rotorMotionCoeffs
{
    cellZone    bladeZone;

    solidBodyMotionFunction rotatingMotion;

    rotatingMotionCoeffs
    {
        origin  (0 0 0);
        axis    (0 1 0);
        omega   158;

        // or driven by the coupled structural solver:
        // omega   coupledAngularVelocity;
        // omegaCoeffs
        // {
        //     fieldName omega;
        //     angleFieldName Theta;   // optional: angle from the partner
        // }
    }

    // body (default): x = R (x0 + d); inertial: x = R x0 + d
    // AeroElast corotational solver: inertial
    // displacementFrame inertial;

    diffusivity inverseDistance (propellerTip);

    // displacementDecay may be used here too:
    // displacementDecay
    // {
    //     distance 0.05;
    //     patches (AMI.*);
    // }
}
```

`system/controlDict` **must** load the overset libraries and this one:

```c++
libs (overset fvMotionSolvers rotorMotion);
```

### Overset notes

- The class exists to remove the `solvers { ... }` multi-motion accumulation
  approach from FSI cases.
- On overset meshes the FSI deformation stays confined to the rotation zone and
  does not propagate to acceptor cells.
- The stock `dynamicOversetFvMesh` also starts with the single solver and gives
  the same rigid rotation, but with a prescribed deformation `U` and `p` differ
  from this class (`tests/overset-startup`, 2026-12-25). Which result is right is
  not known.

### Mesh class

Use `rotorOversetFvMesh`. With this motion solver the stock `dynamicOversetFvMesh` gives the
same fields: the solver builds its diffusivity in the constructor, so an `inverseDistance`
diffusivity makes the overset stencil exist before the flow fields are created. With another
diffusivity (e.g. `uniform`) nothing does that for the stock class; this is not tested.

### Known limits of the OpenFOAM build (v2506, SDumont)

- The overset stencil method `inverseDistance` segfaults, also in the unmodified
  `overPimpleDyMFoam/rotatingSquare` tutorial: `inverseDistanceCellCellStencil.C:2493` calls
  `count(3, cellTypes_)` while the cell types go up to 4. Use `cellVolumeWeight`. Evidence:
  `/scratch/leahk/$USER/rotormotion-fix-final2-ov/runs/control-tutorial/log.solver` and
  `/scratch/leahk/$USER/overset-t1/diag-11800104.out`.
- The motion diffusivity `inverseDistance` puts a coefficient of order `1/SMALL` on the faces of
  its patches (`patchWave.C:134` adds `SMALL` to the patch distance). It dominates the residual
  normalisation, so `cellDisplacement` can be reported converged while the interior is not: the
  solution then depends on the preconditioner and on the decomposition (0.11-0.16 of the maximum
  between 1 and 4 ranks at `tolerance 1e-15`; 1e-15 at `tolerance 1e-300`). Stock
  `displacementLaplacian` behaves the same. Set a very tight `tolerance` with `relTol 0`, or use
  another diffusivity, and check the result.
- Without a `cellZone` or `cellSet` on an overset mesh with disconnected components, nothing
  holds the interpolated background cells (the motion solve bypasses the overset
  interpolation), and `DIC` can divide by zero. Select the moving zone.

## Coupled angular velocity

`coupledAngularVelocity` is a `Function1<scalar>` that reads the rotor angular
velocity from a `uniformDimensionedScalarField`, so any OpenFOAM dict that
accepts a `Function1` can be driven by an external FSI solver through preCICE.
`integrate()` returns the rotor angle integrated over the omega history of the
run, which is what `rotatingMotion` uses; with `angleFieldName` it returns the
angle published by the coupling partner instead.

### Why the function exists

OpenFOAM ships many `Function1` types (`constant`, `table`, `polynomial`, `coded`, ...) but
none that reads a field from the object registry at run time. The preCICE adapter publishes
coupled scalars as `uniformDimensionedScalarField` objects in the `Time` registry, so a
`Function1` is needed that resolves that field by name and returns its current value. That is
the whole job of this function: it is the bridge between *"the adapter wrote an angular
velocity"* and *"`rotatingMotion` consumes an `omega`"*.

> **Pending author rationale.** The paragraphs above state only what is verifiable in this
> repository: what the function does and which stock component it stands in for. The author's
> own reasons for choosing this route, and any evaluation that supported it, are not written
> yet and belong here.

### Data flow

```text
External solver (MBDyn, structural FEM, AeroElast, ...)
        |
        v
preCICE (coupling library)
        |
        v
OpenFOAM adapter (generic module, locations globalData)
        |
        v
uniformDimensionedScalarField "omega"  (Time registry)
        |
        v
coupledAngularVelocity Function1
        |
        v
solidBodyMotionFunction rotatingMotion  ->  mesh motion
```

### The field name contract

`fieldName` must match the registry field the adapter writes:

| Side | Key |
| --- | --- |
| `preciceDict` (adapter) | `solver_name` |
| `dynamicMeshDict` (the function) | `omegaCoeffs { fieldName ...; }` |

The default on the function side is `omega`. The coefficients dictionary is named after the
entry (`omega` → `omegaCoeffs`), not after the type: a `coupledAngularVelocityCoeffs` block is not read
(a warning says so).

### Usage

Add the library to `motionSolverLibs` and replace the `omega` value:

```c++
motionSolverLibs
(
    "librotorMotion.so"
    "libfvMotionSolvers.so"
);

rotorMotionCoeffs
{
    cellZone    bladeZone;

    solidBodyMotionFunction rotatingMotion;

    rotatingMotionCoeffs
    {
        origin  (0 0 0);
        axis    (0 1 0);

        omega   coupledAngularVelocity;

        omegaCoeffs
        {
            // Name of the field updated by the preCICE adapter.
            // Must match solver_name in preciceDict.
            fieldName   omega;
        }
    }
}
```

In `system/preciceDict`, the adapter's `generic` module reads the scalar through a
`globalData` interface (see
[../precice-openfoam-adapter/docs/config.md](../precice-openfoam-adapter/docs/config.md)):

```c++
modules (FSI generic);

interfaces
{
  InterfaceGlobal
  {
    mesh        Global-Mesh;
    locations   globalData;

    readData
    (
      AngularVelocity
      {
        name        AngularVelocity;
        solver_name omega;
        dimensions  [0 0 -1 0 0 0 0];
      }
    );
  };
};
```

This works with **both** non-overset (`dynamicMotionSolverFvMesh`) and overset
(`rotorOversetFvMesh`) configurations.

### Angle integration

`rotatingMotion` asks for `integrate(0, t)`. The angle is not `omega(t)*t`:

- Each `integrate()` call records the omega field at the current run time and first discards the
  samples at or after that time or time index. This covers repeated calls, implicit coupling
  iterations and rolled-back (subcycled) windows, provided the rollback restores the time index
  with the time (the preCICE adapter does).
- Steps are integrated with the trapezoidal rule. The first step after the start time uses the
  current omega only, since the field may still be zero before the adapter initialises. Constant
  omega is exact; for a linear ramp from zero the error is `a*dt^2/2`, all from the first step.
- The last 10000 steps are kept: a coupling window must be shorter than that.
- Every function and clone reading the same field shares one angle.

### Taking the angle from the partner

A structural solver that integrates the rotor angle itself can publish it, so that both sides use
the same angle. Trapezoidal integration of its omega lags it by about `(omega_N - omega_0) dt/2`
(derived, not measured). Set the optional key:

```c++
omegaCoeffs
{
    fieldName       omega;
    angleFieldName  Theta;   // uniformDimensionedScalarField, [rad]
}
```

and add `Theta` to the `generic` module in `system/preciceDict`:

```c++
readData
(
    AngularVelocity
    {
        name        AngularVelocity;
        solver_name omega;
        dimensions  [0 0 -1 0 0 0 0];
    }
    Theta
    {
        name        Theta;
        solver_name Theta;          // = angleFieldName
        dimensions  [0 0 0 0 0 0 0];
    }
);
```

`Theta` also has to be declared and exchanged on the global mesh in the preCICE configuration,
with `initialize="true"`, as for `AngularVelocity`.

- The angle is the field value at the time of each `integrate()` call: no integration, no offset.
  It is the angle from the initial mesh position, cumulative (not wrapped to 2π).
- The field is created (dimensionless, zero) if missing. A zero is taken as the angle zero, also
  at the first step: it cannot be told apart from "not published yet". Without initial data the
  first step (or first coupling iteration) does not rotate, and a wrong `solver_name` leaves the
  rotor still. A warning is printed if the field is zero at the first step of a restart that has a
  non-zero stored angle.
- A rolled-back step takes the value of the repeated one.
- `value()` still returns omega, and omega is still read.
- All functions reading the same `fieldName` must give the same `angleFieldName`.
- On restart the stored angle is used only until the first step; after that the partner's value,
  whatever it is. `omega*startTime` is never assumed.

The integration rules of *Angle integration* above, and the start angle `omega*startTime` of
*Restart* below, apply only without `angleFieldName`.

### Restart

The angle [rad] is written with each time directory, at full precision (independent of
`writePrecision`), as `<time>/uniform/preciceOmegaAngle.<fieldName>`, and read back at the
start time. If `integrate()` was not called at the time being written, the history is first
extended to it with the current omega. Limits:

- Only the angle is stored, not the omega history: the first step of any restart (or run from
  zero) uses the omega present at that moment for the whole step. If the coupled omega is still
  zero then (no initial data exchange in preCICE), the rotation of that step is lost. Use
  initialised coupling data (`initialize="true"` on the omega exchange, with the structural
  participant writing the initial value).
- Without the file (run written by an older version, `uniform/` not copied, `fieldName`
  changed) and with a start time above zero, a warning is printed and the start angle is taken
  as `omega*startTime` with the first non-zero omega, however small (a ramp or noise value
  included). That is exact only if omega had been constant; otherwise the mesh angle is wrong.
- A negative start time is not supported (a warning is printed).

### Notes on ownership

The omega field is created by whoever registers it first: the adapter or this `Function1`
(`constant()`, `NO_READ`, `NO_WRITE`, zero). Both bind to the existing object afterwards, and
the `Time` registry owns the one this function creates — see
[../precice-openfoam-adapter/README.md](../precice-openfoam-adapter/README.md).

## Tests

| Test | Run | Needs |
| --- | --- | --- |
| `tests/Test-coupledAngularVelocity` | `./Allwmake && ./runTest` | OpenFOAM only, no mesh and no preCICE; returns non-zero on failure. `Allwmake` does not build it |
| [tests/displacement-frame](tests/displacement-frame/README.md) | `./submit.sh` | SDumont |
| [tests/overset-startup](tests/overset-startup/README.md) | `./submit.sh` | SDumont |
