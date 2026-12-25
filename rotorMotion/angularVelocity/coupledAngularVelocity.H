/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     |
    \\  /    A nd           | www.openfoam.com
     \\/     M anipulation  |
-------------------------------------------------------------------------------
    Copyright (C) 2024-2026 OpenFOAM Foundation
    Copyright (C) 2024-2026 Contributors to the rotorMotion library
-------------------------------------------------------------------------------
License
    This file is part of the rotorMotion library for OpenFOAM.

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
    Foam::Function1Types::coupledAngularVelocity

Group
    grpFsiFunction1

Description
    Angular velocity function that reads omega from a
    uniformDimensionedScalarField updated by the preCICE adapter, and integrates
    it to the rotor angle.

    \heading Data Flow

    \verbatim
    External Solver (e.g., MBDyn, structural FEM)
        |
        v
    preCICE (coupling library)
        |
        v
    OpenFOAM Adapter (generic module, locations globalData)
        |
        v
    uniformDimensionedScalarField "omega"  (Time registry)
        |
        v
    coupledAngularVelocity Function1
        |
        v
    solidBodyMotion (rotatingMotion)
    \endverbatim

    \heading Angle integration

    rotatingMotion takes the angle as integrate(0, t). This function returns
    Theta(t2) - Theta(t1), where Theta is the trapezoidal integral of the omega
    samples of the run (see Foam::angleHistory). The clock is the current
    runTime value: every integrate() call records the omega field at that time
    and discards samples at or after it, in time or time index (repeated calls,
    implicit coupling iterations, rolled-back windows).

    \heading Angle field

    With angleFieldName, Theta is not integrated: each integrate() call records
    that field (dimensionless, [rad], published by the coupling partner) as the
    angle at the current time, with the same discarding rules. value() still
    returns omega.

    \heading Restart

    The angle is written to <time>/uniform/preciceOmegaAngle.<fieldName> (the
    name predates the class and is kept so that existing runs restart) and
    read at the start time. Without that file and with startTime > 0, a warning
    is issued and the angle at the start time is omega*startTime, with the first
    non-zero omega. A negative start time is not supported.
    With angleFieldName the stored angle is used only until the first sample,
    and omega*startTime is never assumed.

    \heading Usage

    In constant/dynamicMeshDict:
    \verbatim
    rotatingMotionCoeffs
    {
        origin      (0 0 0);
        axis        (0 0 1);

        omega       coupledAngularVelocity;
        omegaCoeffs
        {
            // Name of the field updated by the preCICE adapter
            // (solver_name in preciceDict). Default: omega
            fieldName   omega;

            // Optional: take the rotor angle from this field
            // angleFieldName  Theta;
        }
    }
    \endverbatim

    See rotorMotion/README.md for the preciceDict entry.

See also
    Foam::Function1
    Foam::angleHistory
    Foam::rotorAngleField

SourceFiles
    coupledAngularVelocity.C

\*---------------------------------------------------------------------------*/

#ifndef Function1Types_coupledAngularVelocity_H
#define Function1Types_coupledAngularVelocity_H

#include "Function1.H"
#include "objectRegistry.H"
#include "uniformDimensionedFields.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace Function1Types
{

/*---------------------------------------------------------------------------*\
                         Class coupledAngularVelocity Declaration
\*---------------------------------------------------------------------------*/

class coupledAngularVelocity
:
    public Function1<scalar>
{
    // Private Data

        //- Reference to the object registry (mesh)
        const objectRegistry* obrPtr_;

        //- Name of the uniformDimensionedScalarField to read from
        word fieldName_;

        //- Name of the field holding the rotor angle, empty to integrate
        word angleFieldName_;

    // Private Member Functions

        //- Read parameters from dictionary
        void read(const dictionary& dict);

        //- The named field in the Time registry, created (zero) if absent
        const uniformDimensionedScalarField& registryField
        (
            const word& name,
            const dimensionSet& dims
        ) const;

        //- The omega field
        const uniformDimensionedScalarField& omegaField() const;

        //- No copy assignment
        void operator=(const coupledAngularVelocity&) = delete;


public:

    //- Runtime type information
    TypeName("coupledAngularVelocity");


    // Constructors

        //- Construct from entry name, dictionary and optional registry
        coupledAngularVelocity
        (
            const word& entryName,
            const dictionary& dict,
            const objectRegistry* obrPtr = nullptr
        );

        //- Copy constructor
        explicit coupledAngularVelocity(const coupledAngularVelocity& rhs);

        //- Construct and return a clone
        virtual tmp<Function1<scalar>> clone() const
        {
            return tmp<Function1<scalar>>(new coupledAngularVelocity(*this));
        }


    //- Destructor
    virtual ~coupledAngularVelocity() = default;


    // Member Functions

        //- Return the angular velocity value from the preCICE-updated field
        virtual scalar value(const scalar t) const;

        //- Rotor angle difference Theta(t2) - Theta(t1), from the omega
        //- history of the run
        virtual scalar integrate(const scalar t1, const scalar t2) const;

        //- Write in dictionary format
        virtual void writeData(Ostream& os) const;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Function1Types
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
