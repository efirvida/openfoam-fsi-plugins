---
title: Configure the OpenFOAM adapter
permalink: adapter-openfoam-config.html
keywords: adapter, openfoam, configuration, preciceDict, controlDict
summary: "Write a system/preciceDict, set compatible boundary conditions, and activate the adapter in your system/controlDict."
---

In order to run a coupled simulation, you need to:

1. prepare a preCICE configuration file (described in the [preCICE configuration](https://precice.org/configuration-overview.html)),
2. prepare an adapter's configuration file,
3. set the coupling boundaries in the OpenFOAM case,
4. load the adapter, and
5. start all the solvers normally, from the same directory, e.g., in two different terminals.

This page describes the FSI-only fork of the adapter vendored in this repository: its modules are `FSI` and `generic`.

You may skip the section _"Advanced configuration"_ in the beginning, as it only concerns special cases.

## The adapter's configuration file

The adapter is configured via the file `system/preciceDict`. This file is an OpenFOAM dictionary with the following form:

```c++
FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    location    "system";
    object      preciceDict;
}

preciceConfig "precice-config.xml";

participant Fluid;

modules (FSI);

interfaces
{
  Interface1
  {
    mesh              Fluid-Mesh-Centers;
    patches           (interface);
    locations         faceCenters;

    writeData
    (
      Force
    );
  };

  Interface2
  {
    mesh              Fluid-Mesh-Nodes;
    patches           (interface);
    locations         faceNodes;

    readData
    (
      Displacement
    );
  };
};
```

The `participant` needs to be the same as the one specified in the `preciceConfig`,
which is the main preCICE configuration file. The `preciceConfig` can be a path and needs to be wrapped with quotation marks.
`preciceConfig`, `participant`, `modules` and `interfaces` are mandatory.

The list `modules` can contain `FSI`, `generic`, or both (separated by space); at least one is required.
Any other name stops the run with an error.

In the `interfaces`, we specify the coupling interfaces.
The `mesh` (mandatory) needs to be the same as the one specified in the `preciceConfig`.
The `patches` specifies a list of the names of the OpenFOAM boundary patches that are
participating in the coupled simulation. These need to be defined in the files
included in the `0/` directory. It must be non-empty, except for the `globalData` and `pointCloud` locations. The names of the interfaces (e.g., `Interface1`) are arbitrary and are not used.

The `locations` field is optional and its default value is `faceCenters`. Its values are:

| Value | Coupling mesh |
| --- | --- |
| `faceCenters` (or `faceCentres`) | boundary face centers |
| `faceNodes` | boundary face nodes |
| `volumeCenters` (or `volumeCentres`) | cell centers plus the face centers of `patches`; `generic` module only |
| `globalData` (or `global`) | one pseudo-vertex at `(0 0 0)`, for global scalars or vectors |
| `pointCloud` | points stored in a `vectorIOField` of the `Time` registry, named by `coordinateField`; `generic` module only |

The `coordinateField` entry is mandatory for `pointCloud` and has no default. It names a `vectorIOField` that must already exist, for example the vertex field published by the `fsi` layer of a turbinesFoam blade surface (`surfaceCoords` by default).

The `cellSets` field can be used to specify one or multiple coupling regions (defined by OpenFOAM `cellSets`) for volume coupling. The field can only be used with the `volumeCenters` location and it is optional. If no `cellSets` are specified, the full domain will be coupled.

For `globalData` and `pointCloud`, do not specify `patches`, `cellSets`, or `connectivity`.

The data names of the `FSI` module are `Force` and `Displacement`:

- `Force` supports `faceCenters` only. It is normally written by the fluid participant and read by the solid participant.
- `Displacement` supports `faceCenters` and `faceNodes`. It is normally read by the fluid participant and written by the solid participant.

Any other data is handled by the `generic` module.

{% warning %}
You will run into problems when you use `Displacement` as write data set and execute RBF mappings in parallel. This would affect users who use OpenFOAM and the adapter as the Solid participant in order to compute solid mechanics with OpenFOAM (currently not officially supported at all). Have a look [at this issue on GitHub](https://github.com/precice/openfoam-adapter/issues/153) for details.
{% endwarning %}

{% tip %}
The `FSI` data names are case-insensitive and only the beginning of the name needs to match: `Displacement0` or `force-blade1` are matched to the displacement or force reader/writer.
{% endtip %}

## Global data with a pseudo-mesh

preCICE currently documents global data exchange through a one-vertex pseudo-mesh instead of a dedicated global-data API. This fork adds an adapter-side shortcut for that pattern via `locations globalData;`.

Use the `generic` module with the new dictionary schema so the adapter knows the OpenFOAM registry name of the global field:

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

    writeData
    (
      LinearAcceleration
      {
        name        LinearAcceleration;
        solver_name g;
        dimensions  [0 1 -2 0 0 0 0];
      }
    );
  };
};
```

Notes:

- Global scalar data is stored in a `uniformDimensionedScalarField` in the `Time` registry.
- Global vector data is stored in a `uniformDimensionedVectorField` in the `Time` registry.
- If the field does not exist yet, the adapter creates it. Supplying `dimensions` avoids falling back to a dimensionless placeholder.
- In parallel, only the master rank owns the pseudo-mesh vertex in preCICE. The adapter broadcasts reads to all ranks and verifies that writes are consistent across ranks before sending.

## Configuration of the OpenFOAM case

A few changes are required in the configuration of an OpenFOAM case, in order to specify the interfaces and load the adapter. For some solvers, additional parameters may be needed (see "advanced configuration").

### Boundary conditions

The type of the `readData` needs to be compatible with the respective boundary
conditions set for each field in the `0/` directory of the case.

Read the [OpenFOAM User Guide](https://www.openfoam.com/documentation/user-guide/boundaries.php) for more on boundary conditions.

#### FSI

- For `readData(Displacement)`, you need the following:
  - `type movingWallVelocity` for the interface (e.g., `flap`) in `0/U`,
  - `type fixedValue` for the interface (e.g., `flap`) in the `0/pointDisplacement`, and
  - `solver displacementLaplacian` in the `constant/dynamicMeshDict`. The solver [`RBFMeshMotionSolver` from solids4foam is also known to work](https://github.com/precice/openfoam-adapter/pull/241), since the OpenFOAM adapter v1.2.0 and the solids4foam v2.0.

```c++
// File 0/U
interface
{
    type            movingWallVelocity;
    value           uniform (0 0 0);
}

// File 0/pointDisplacement
interface
{
    type            fixedValue;
    value           $internalField;
}

// File constant/dynamicMeshDict
dynamicFvMesh       dynamicMotionSolverFvMesh;
motionSolverLibs    ("libfvMotionSolvers.so");
solver              displacementLaplacian;
```

The `cellDisplacement` field must exist when `Displacement` is coupled (`displacementLaplacian` creates it). With `locations faceCenters`, the received values are written to `cellDisplacement` and interpolated to `pointDisplacement`.

For rotating cases use the motion solver of this repository instead; see [rotorMotion](../../rotorMotion/README.md).

#### Generic module

The Generic module is an experimental addition that allows coupling any field by its name. It supports volume and surface coupling of scalar and vector fields (e.g., `Velocity`, `Pressure`, `Temperature`). If both modules are enabled, the `generic` module handles only the data that the `FSI` module does not: names starting with `Force` or `Displacement` go to `FSI`.

The `generic` module requires the dictionary format; it does not accept a plain data name. `name` is mandatory, `solver_name` defaults to `name`, `operation` to `value`, `flip-normal` to `false` (`true` multiplies the values by -1), and `dimensions` is optional (used when the module creates a global field). Volume and face fields must already exist in OpenFOAM.

The module supports the dictionary-based configuration format, which allows setting additional options for each field:

```cpp
// File system/preciceDict

modules ( generic );

interfaces
{
  Interface1
  {
    mesh              Fluid-Mesh;
    patches           (interface);
    // For volume coupling specify volumeCenters
    locations         faceCenters;

    writeData
    (
      Velocity1
      {
        name        Velocity;   // Data name as defined in preCICE config
        solver_name U;          // Optional: Field name in OpenFOAM (defaults to same as 'name')
        operation   value;      // Optional: Operation to perform on data (defaults to 'value')
        flip-normal false;      // Optional: Flip the normal direction (defaults to 'false')
      }

      TemperatureGradient
      {
        name        T_Grad;
        solver_name T;
        operation   surface-normal-gradient;   // Use surface normal gradient
      }
    );
  };
};
```

Explicitly setting `locations volumeCenters;` in preciceDict is required for volume coupling. If omitted, it defaults to surface coupling on `faceCenters`. Volume coupling data is always assumed as values for now, i.e., cannot set volume gradient.

When reading on the OpenFOAM side, the Generic module automatically detects the boundary condition type of the coupled patch to apply the received data. The boundary condition must be respected, therefore the data received is applied either as a `fixedValue` or `fixedGradient` boundary condition, determined by the type set in the `0/` files.

The `operation surface-normal-gradient;` is supported only for writing scalar fields on `faceCenters`. The operation `gradient` is not supported.

### Volume coupling

Besides surface coupling on the domain boundaries, the OpenFOAM adapter also supports coupling overlapping domains, which can be the complete domain, or regions of it. In contrast to surface coupling, though, reading volume data (source terms) requires a few additional configuration steps compared to writing data.

In order to write volume data, specify `volumeCenters` for the `locations` field. This couples the whole internal field of the domain (or the `cellSets`), and also the faces of `patches`, which must not be empty.

In order to read volume data (enforce source terms), it is necessary to use the [finite volume options](https://www.openfoam.com/documentation/guides/latest/doc/guide-fvoptions.html) (`fvOptions`) feature of OpenFOAM. Without this additional configuration, the values read in OpenFOAM in each time step would later be overwritten by OpenFOAM.
The `fvOptions` construct provides many different options for sources, but the [coded sources](https://www.openfoam.com/documentation/guides/latest/doc/guide-fvoptions-sources-coded.html) is a convenient way to describe source terms in configuration.

A common pattern is to read into a separate field (`solver_name U_vol;` in the data entry) and let a source term copy it into the solved field. The `generic` module does not create `U_vol`: the case must provide it (for example as a `volVectorField` in `0/`). Example of the source term, after the upstream [volume-coupled flow](https://precice.org/tutorials-volume-coupled-flow.html) tutorial:

```c++
// File constant/fvOptions

codedSource
{
    type            vectorCodedSource;
    selectionMode   cellSet;
    cellSet         box1;

    fields          (U);
    name            sourceTime;

    codeConstrain //constrain
    #{
        return;
    #};

    codeCorrect //correct
    #{
        const labelList& cells = this->cells();
        const volVectorField& U_vol = mesh_.lookupObject<volVectorField>("U_vol");
        for(auto cell : cells)
        {
            fld[cell].x() = U_vol[cell].x();
        }
    #};

    codeAddSup // source term
    #{
        return;
    #};

    codeAddSupRho
    #{
        return;
    #};
}
```

{% experimental %}
Reading volume-coupled variables in OpenFOAM is still experimental. This section simply contains suggestions about issues we have encountered and what has been found to work.
{% endexperimental %}

#### Volume coupling over a domain region

For reading values only over a region of the domain, we use the OpenFOAM [`cellSet` class](https://www.openfoam.com/documentation/guides/latest/api/classFoam_1_1cellSet.html) to define one or multiple volume coupling regions. You can define one or multiple `cellSets` in the `system/topoSetDict`:

```C++
actions
(
    {
        name    box1;
        type    cellSet;
        action  new;
        source  boxToCell;
        box     (3.0 1.0 0.0) (3.5 1.5 1.0);
    }
);
```

Additionally, list the `cellSets` you want to couple in the `preciceDict`:

```C++
Interface1
{
  ...
  cellSets          (box1);
  locations         volumeCenters;
}
```

Before running the solver, and after preparing the mesh, execute [topoSet](https://www.openfoam.com/documentation/guides/latest/man/topoSet.html) to construct the overlapping region.

### Load the adapter

To load this adapter, you must include the following in
the `system/controlDict` configuration file of the case:

```c++
libs ("libpreciceAdapterFunctionObject.so");
functions
{
    preCICE_Adapter
    {
        type preciceAdapterFunctionObject;
        errors strict; // optional
    }
}
```

This directs the solver to use the `preciceAdapterFunctionObject` function object,
which is part of the `libpreciceAdapterFunctionObject.so` shared library.
The name `preCICE_Adapter` can be arbitrary. 
The optional `initDelay` entry of the same function object dictionary (seconds, default `0`) makes all ranks sleep before preCICE is initialized, for partners with a long setup phase:

```c++
preCICE_Adapter
{
    type      preciceAdapterFunctionObject;
    initDelay 30;
}
```

`initDelay` is read from `controlDict`, not from `preciceDict`.

Any error while the adapter is set up stops the run on all ranks, also with `errors ignore` or `errors warn` in the `functions` entry.

The `errors strict` option is optional and [available since OpenFOAM v2012](https://www.openfoam.com/news/main-news/openfoam-v20-12/post-processing#post-processing-function-object-error-handling). Since the adapter is necessary to do a coupled simulation, this option instructs OpenFOAM to stop in case it faces issues with loading the adapter. For OpenFOAM versions that don't support this, remove the option.

If you are using other function objects in your simulation, add the preCICE adapter to the end of the list. The adapter will then be executed last, which is important, as the adapter also controls the end of the simulation. When the end of the simulation is detected, the adapter also triggers the `end()` method of all function objects.

***

## Advanced configuration

These additional parameters may only concern some users in special cases. Keep reading if you want to use the nearest-projection mapping, an incompressible or basic (e.g., laplacianFoam) solver, if you are using a solver with different variable names (e.g., a multiphase solver) or if you are trying to debug a simulation.

### Nearest-projection mapping

An example for for nearest-projection mapping is provided in the [nearest-projection tutorial case](https://precice.org/tutorials-flow-over-heated-plate-nearest-projection.html). The [preCICE documentation](https://precice.org/couple-your-code-defining-mesh-connectivity.html) contains a detailed description of nearest-projection mappings in preCICE. In summary, we need to explicitly enable the `connectivity` option to create edges between the interface mesh points and give them to preCICE:

```c++
interfaces
{
  Interface1
  {
    mesh              Fluid-Mesh-Centers;
    locations         faceCenters;
    connectivity      false;
    patches           (interface);

    // ... writeData, readData ...
  };

  Interface2
  {
    mesh              Fluid-Mesh-Nodes;
    locations         faceNodes;
    connectivity      true;
    patches           (interface);

    // ... writeData, readData ...
  };
};
```

This `connectivity` boolean is optional and defaults to `false`. `connectivity true` can only be used with `locations faceNodes`; with `faceCenters` or `volumeCenters` the run stops with an error.

Even if the coupling data is associated to `faceCenters` in the solver, we can select `faceNodes` as locations type: the respective data will be interpolated from faces to nodes. Also, connectivity is only needed and supported for `writeData`. Therefore, we need to split the interface in a "read" and a "write" part, as shown above.

More details about the rationale are given in the following section.

#### Adapter Implementation

Since OpenFOAM is a finite-volume based solver, data is located in the middle of the cell, or on the cell face centers for a coupling interface. Mesh connectivity can be given to preCICE using the methods `setMeshTriangle` and `setMeshEdge`. Using the face centers as arguments for these methods is cumbersome. The main reason is that, although OpenFOAM decomposes the mesh for parallel simulations and distributes the subdomains to different processes, mesh connectivity needs to be defined over the partitioned mesh boundaries. This problem vanishes if we define mesh connectivity based on the face nodes, since boundary nodes can be shared among processors. Therefore, mesh connectivity can only be provided on the face nodes (not on the face centers).

As described already, the data is not stored on the face nodes, but on the face centers. Therefore, we use OpenFOAM functions to interpolate from face centers to face nodes. The following image illustrates the workflow:

![nearest-projection](https://user-images.githubusercontent.com/33414590/55965109-3402b600-5c76-11e9-87eb-0cdb10b55f7b.png)

Data is obtained at the face centers, then interpolated to face nodes. Here, we have provided mesh connectivity and finally, preCICE performs the nearest-projection mapping.
It is important to notice that the target data location is again the face center mesh of the coupling partner. In the standard conjugate heat transfer case, where both data sets are exchanged by a nearest-projection mapping, this leads to two interface meshes (centers and nodes) per participant. Having both the centers and nodes defined, we can skip one interpolation step and read data directly to the centers (cf. picture solver B).

{% note %}
Connectivity is supported for writing `Displacement` and for `generic` scalar fields on `faceNodes`. It is not supported for `Force`, `generic` vector fields, `globalData` or `pointCloud`.
{% endnote %}

### Notes on subcycling

If it is necessary to subcycle, i.e., do multiple solver time steps per coupling time window, on either the OpenFOAM side or another solver, please consider additional nuances. A good way to start is reading up on subcycling and [waveform time interpolation](https://precice.org/couple-your-code-waveform). Subcycling is *allowed* by preCICE and the OpenFOAM-adapter, but you may obtain different results with subcycling enabled or not depending on your problem and coupling configuration. This has to do with how the subcycling data is modelled in the time-integration of your problem, where the two independent solvers (coupling participants) with non-matching timesteps march forward in time. This depends on the time stepping scheme and the type of physical quantity that you are coupling.

Currently, when doing subcycling in OpenFOAM on an FSI problem, the OpenFOAM-adapter will give the following warning:

`The adapter does not fully support subcycling for FSI and instabilities may occur.`

There is an active discussion on a [GitHub issue](https://github.com/precice/openfoam-adapter/issues/368) about why you will get different results with subcycling on the perpendicular-flap case. Until this is resolved, it is recommended to not subcycle the fluid participant in FSI simulations.

In short, preCICE will sample only the instantaneous state of the coupled data at end of the coupling time window. If your coupled quantity is an instantaneous state of the system, such as Temperature, Velocity or Displacement, then your time-dependent problem evolution with subcycling will be modelled correctly. However, if your coupled data is a rate-quantity or something which should be conserved over time, such as Heat-Flux, Momentum-Flux or Force, then you would have to consider the modelling more carefully. For example, to exchange the time-average of Heat-Flux samples over the coupling time window.

### Additional properties for some solvers

Some solvers may not read all the material properties that are required for a coupled simulation. These parameters need to be added in the `preciceDict`.

#### Fluid-structure interaction

The adapter's FSI functionality supports both compressible and incompressible solvers, as well as solid (e.g., solids4Foam) solvers.

To compute `Force` with an incompressible solver, the adapter needs a uniform density `rho` from the `FSI` subdictionary of `preciceDict` (unless a `rho` field is registered) and a uniform kinematic viscosity `nu` (unless an `immiscibleIncompressibleTwoPhaseMixture` is registered). Compressible solvers use the `rho` and `thermo:mu` fields.

```c++
FSI
{
    nu              nu [ 0 2 -1 0 0 0 0 ] 1e-03;
    rho             rho [1 -3 0 0 0 0 0] 1;
}
```

The example gives both the keyword (first `nu`) and the name of the dimensioned value (second `nu`).

For incompressible solvers, the optional entry `pRef` (default `0`) is subtracted from `p` in the pressure force. It has the dimensions of `p` (kinematic pressure, m²/s²):

```c++
FSI
{
    pRef            100;
}
```

The adapter passes one force per face to the structural solver. Over a closed surface a uniform pressure offset cancels in the total force, but it does not cancel in these nodal loads, so the structure is loaded by the offset. It has no effect with compressible solvers.

### Additional parameters in the adapter's configuration file

Some optional parameters can allow the adapter to work with more solvers, whose type is not determined automatically, their fields have different names, or they do not work well with some features of the adapter.

#### User-defined solver type

The adapter determines the FSI solver type from the dimensions of the pressure field `p`. You may set it instead:

```c++
FSI
{
    solverType solid;
}
```

The values are `incompressible`, `compressible` and `solid` (e.g., for solids4Foam). `none`, or no entry, detects the type; any other value stops the run with an error.

Note that the adapter [does not currently adapt the name of the pressure used in the computations for compressible solvers](https://github.com/precice/openfoam-adapter/issues/253).

#### Parameters and fields with different names

The names of the fields that the `FSI` module looks for can be changed. The values below are the defaults:

```c++
FSI
{
    // Displacement fields
    namePointDisplacement pointDisplacement;
    nameCellDisplacement cellDisplacement;
    // Force field
    nameForce Force; // For solids4Foam: solidForce
}
```

Use the option `namePointDisplacement unused;` for solvers that do not create a pointDisplacement field, such as the RBFMeshMotionSolver (`Displacement` then works with `faceCenters` only). The `generic` module uses `solver_name` instead. Pressure is always read from `p`.

#### Restarting FSI simulations

Restarting a coupled simulation using the OpenFOAM adapter works in principle in the same way as restarting a standalone OpenFOAM solver. However, the adapter and preCICE define the coupling interface and the interface node locations based on the mesh at the particular time. In case of FSI simulations, the interface deforms over time, which leads to the definition of a deformed interface during the restart. The boolean entry `restartFromDeformed` (`true` by default) sets how the interface mesh is registered at a restart:

- `true`: at the current (deformed) positions of the patches;
- `false`: the adapter subtracts the accumulated `cellDisplacement` (`faceCenters`) or `pointDisplacement` (`faceNodes`), which recovers the initial interface (`t = 0`).

The setting needs to agree with the behavior of the selected solid solver. `false` is rejected with `solverType solid`.

```c++
FSI
{
    // Register the interface at its initial position during a restart
    restartFromDeformed false;
}
```

{% important %}
The option here defines the way the interface mesh is initialized when restarting an FSI simulation in OpenFOAM. In order to restart a coupled simulation, your solid solver needs to be capable of restarting as well. Furthermore, the two participants need to follow the same assumption for the initialization, which for OpenFOAM you can configure with this option. You can find more information about restarting coupled simulations on [Discourse](https://precice.discourse.group/t/how-can-i-restart-a-coupled-simulation/675).
{% endimportant %}

#### Debugging

The user can toggle debug messages at [build time](https://precice.org/adapter-openfoam-get.html).

## Coupling OpenFOAM with 2D solvers

The adapter asks preCICE for the dimensions of the coupling data defined in the `precice-config.xml` (2D or 3D). It then automatically operates in either 3D (normal) or 2D (reduced) mode, with z-axis being the out-of-plane dimension. [Read more](https://github.com/precice/openfoam-adapter/pull/96). In 2D mode, the adapter also supports axisymmetric cases.

## Porting your older cases to the current configuration format

In earlier versions of the adapter, we were using a yaml-based configuration format,
with the adapter configuration file usually named as `precice-adapter-config.yml`.
We moved to a OpenFOAM dictionary format in [#105](https://github.com/precice/openfoam-adapter/pull/105),
to reduce the dependencies. You may also find the [tutorials #69](https://github.com/precice/tutorials/pull/69)
to be a useful reference (file changes).

## Upcoming changes to the configuration format

`readData` and `writeData` accept both a plain data name and a dictionary ([adapter configuration schema](https://github.com/precice/preeco-orga/tree/main/adapter-config-schema)). The `FSI` module uses only `name` (and `flip-normal`); `solver_name`, `operation` and `dimensions` are used by the `generic` module. Both formats can be mixed:

```cpp
readData
(
    // New dictionary entry (generic module)
    Velocity1
    {
        name        Velocity;   // Data name as defined in preCICE config
        solver_name U;          // Optional: Field name in OpenFOAM (defaults to same as 'name')
        operation   value;      // Optional: Operation to perform on data (defaults to 'value')
        flip-normal false;      // Optional: Flip the normal direction (defaults to 'false')
    }

    // Legacy word entry
    Displacement
);
```
