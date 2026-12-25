/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     |
    \\  /    A nd           | www.openfoam.com
     \\/     M anipulation  |
-------------------------------------------------------------------------------
    Copyright (C) 2026 efirvida
-------------------------------------------------------------------------------
License
    This file is part of the rotorMotion library for
    OpenFOAM.

    OpenFOAM is free software: you can redistribute it and/or modify it
    under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.

    OpenFOAM is distributed in the hope that it will be useful, but WITHOUT
    ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
    FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License
    for more details.

    You should have received a copy of the GNU General Public License
    along with OpenFOAM.  If not, see <http://www.gnu.org/licenses/>.

Class
    Foam::rotorMotionFvMotionSolver

Group
    grpMeshMotionSolvers

Description
    Single motion solver that combines rigid solid-body rotation of a selected
    mesh zone (cellZone or cellSet) with FSI deformation propagation via
    Laplacian diffusion.

    This solver implements the FSI motion model, selected by the optional
    entry displacementFrame:

    \f[
        U_{total}(x) = R(t) \cdot (x + u_{fsi}(x)) - x
        \qquad \mbox{(body, default)}
    \f]

    \f[
        U_{total}(x) = R(t) \cdot x + u_{fsi}(x) - x
        \qquad \mbox{(inertial)}
    \f]

    where:
    - \f$x\f$ are the original point coordinates
    - \f$u_{fsi}\f$ is the structural deformation (applied on the patch specified
      in the diffusivity definition, propagated diffusively within the rotation zone)
    - \f$R(t)\f$ is the rigid rotation transformation from solidBodyMotionFunction

    With body, \f$u_{fsi}\f$ is in components of the frame that rotates with the
    zone. With inertial, it is in fixed (global) components and already rotated
    by the structural solver; it is added after the rotation. In both cases it
    is first propagated diffusively within the rotation zone.

    For overset meshes, the deformation stays confined to the rotation zone
    and does NOT propagate to acceptor cells.

    \heading Usage in constant/dynamicMeshDict

    \verbatim
    dynamicFvMesh   rotorOversetFvMesh;  // for overset
    // dynamicFvMesh   dynamicMotionSolverFvMesh;           // without overset

    motionSolverLibs
    (
        "librotorMotion.so"
        "libfvMotionSolvers.so"
    );

    motionSolver    rotorMotion;

    rotorMotionCoeffs
    {
        cellZone        rotorZone;      // Zone that rotates as a rigid body

        displacementFrame  body;        // body (default) or inertial

        solidBodyMotionFunction  rotatingMotion;
        rotatingMotionCoeffs
        {
            origin      (0 0 0);
            axis        (0 1 0);
            omega       158;            // rad/s, or Function1<scalar>
        }

        // Diffusivity: the patch name in parentheses is the reference patch
        // where FSI deformation (u_fsi) is applied as fixedValue BC
        diffusivity quadratic inverseDistance (bladeSurface);

        // Optional: fix specific points
        // frozenPointsZone frozenZone;
    }
    \endverbatim

    \heading FSI / preCICE usage

    The structural deformation \f$u_{fsi}\f$ is set on the cellDisplacement field
    as a fixedValue boundary condition on the diffusivity reference patch.
    The preCICE adapter (or any other mechanism) updates this field before
    each mesh update.

    Angular velocity coupling via preCICE (see rotorMotion/README.md for the
    angle integration, restart and preciceDict entry):

    \verbatim
        omega       coupledAngularVelocity;
        omegaCoeffs
        {
            fieldName   omega;   // must match solver_name in preciceDict
        }
    \endverbatim

See also
    Foam::solidBodyDisplacementLaplacianFvMotionSolver
    Foam::displacementLaplacianFvMotionSolver
    Foam::rotorOversetFvMesh

SourceFiles
    rotorMotionFvMotionSolver.C

\*---------------------------------------------------------------------------*/

#ifndef rotorMotionFvMotionSolver_H
#define rotorMotionFvMotionSolver_H

#include "displacementMotionSolver.H"
#include "fvMotionSolver.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

// Forward declarations
class motionInterpolation;
class motionDiffusivity;
class solidBodyMotionFunction;

/*---------------------------------------------------------------------------*\
     Class rotorMotionFvMotionSolver Declaration
\*---------------------------------------------------------------------------*/

class rotorMotionFvMotionSolver
:
    public displacementMotionSolver,
    public fvMotionSolver
{
    // Private data

        //- Motion function for rigid transformation
        autoPtr<solidBodyMotionFunction> solidBodyMotionPtr_;

        //- Cell-centre motion field (receives u_fsi from FSI solver via BC)
        mutable volVectorField cellDisplacement_;

        //- Optional point-position field (position boundary conditions)
        mutable autoPtr<pointVectorField> pointLocation_;

        //- Interpolation from cell displacement to points
        autoPtr<motionInterpolation> interpolationPtr_;

        //- Diffusivity controlling motion propagation
        autoPtr<motionDiffusivity> diffusivityPtr_;

        //- Index of the frozen-points zone (-1 = none)
        label frozenPointsZone_;

        //- Indices of cells belonging to the selected zone
        labelList cellIDs_;

        //- Reference cell centres for absolute rigid displacement evaluation
        vectorField cellCentres0_;

        //- Indices of points belonging to the selected zone
        labelList pointIDs_;

        //- Cells held at zero displacement when a zone is selected: all cells
        //- outside it and the zone cells with a neighbour outside it, across
        //- internal or coupled (processor, cyclic) faces
        labelList fixedZoneCells_;

        //- True when rigid transform is applied to the whole mesh
        bool moveAllCells_;

        //- Threshold for identifying overset hole cells (cellMask < this)
        static constexpr scalar holeCellThreshold_ = 0.5;

        //- Distance over which displacement decays smoothly to zero
        //  near the specified patches (0 = feature disabled)
        scalar displacementDecayDistance_;

        //- Patch names near which displacement is decayed (supports regex)
        wordRes displacementDecayPatches_;

        //- Displacement given in inertial (not body) components
        const bool inertialDisplacement_;


    // Private Member Functions

        //- No copy construct
        rotorMotionFvMotionSolver
        (
            const rotorMotionFvMotionSolver&
        ) = delete;

        //- No copy assignment
        void operator=
        (
            const rotorMotionFvMotionSolver&
        ) = delete;

        //- Common initialization: resolve zone/set, collect point IDs
        void initZoneAndPointIDs();

        //- Collect fixedZoneCells_ (parallel communication)
        void initFixedZoneCells();

        //- Read displacementFrame: true for inertial, false for body
        static bool readDisplacementFrame
        (
            const dictionary& dict,
            const word& solverType
        );


protected:

    // Protected Constructors

        //- Construct with the type name that selects the coefficients
        //- dictionary (\<solverType\>Coeffs)
        rotorMotionFvMotionSolver
        (
            const polyMesh& mesh,
            const IOdictionary& dict,
            const word& solverType
        );

        //- Construct from components with the type name
        rotorMotionFvMotionSolver
        (
            const polyMesh& mesh,
            const IOdictionary& dict,
            const pointVectorField& pointDisplacement,
            const pointIOField& points0,
            const word& solverType
        );


public:

    //- Runtime type information
    TypeName("rotorMotion");


    // Constructors

        //- Construct from polyMesh and IOdictionary
        rotorMotionFvMotionSolver
        (
            const polyMesh&,
            const IOdictionary&
        );

        //- Construct from components
        rotorMotionFvMotionSolver
        (
            const polyMesh& mesh,
            const IOdictionary& dict,
            const pointVectorField& pointDisplacement,
            const pointIOField& points0
        );


    //- Destructor
    ~rotorMotionFvMotionSolver();


    // Member Functions

        //- Return reference to the diffusivity field
        motionDiffusivity& diffusivity();

        //- Return point location from current motion field
        virtual tmp<pointField> curPoints() const;

        //- Solve for motion
        virtual void solve();

        //- Update topology
        virtual void updateMesh(const mapPolyMesh&);
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
