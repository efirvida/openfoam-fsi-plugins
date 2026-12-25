/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     |
    \\  /    A nd           | www.openfoam.com
     \\/     M anipulation  |
-------------------------------------------------------------------------------
    Copyright (C) 2026 Contributors to the rotorMotion library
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
    Foam::rotorAngleField

Description
    Registry object holding the angleHistory of one omega field, owned by the
    Time registry and shared by every coupledAngularVelocity (and clone) reading that
    field.

    Its value is the accumulated angle [rad]. It is written as
    <time>/uniform/preciceOmegaAngle.<fieldName> with full precision,
    independently of writePrecision, and read back at the start time on
    restart. The header class is uniformDimensionedScalarField.

    With an angle field name, the angle is read from that field of the Time
    registry instead of integrating omega (see angleHistory::updateAngle).

    Writing first extends the history to the current time with the current
    omega (or angle field), in case integrate() was not called there. A
    negative start time is not supported.

SourceFiles
    rotorAngleField.C

\*---------------------------------------------------------------------------*/

#ifndef Foam_rotorAngleField_H
#define Foam_rotorAngleField_H

#include "angleHistory.H"
#include "uniformDimensionedFields.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

class Time;

/*---------------------------------------------------------------------------*\
                       Class rotorAngleField Declaration
\*---------------------------------------------------------------------------*/

class rotorAngleField
:
    public uniformDimensionedScalarField
{
    // Private Data

        angleHistory history_;

        //- Name of the omega field
        const word omegaName_;

        //- Name of the angle field, empty to integrate omega
        const word angleName_;

        //- The missing or unused restart angle has been reported
        bool warned_;


    // Private Constructors

        rotorAngleField
        (
            const IOobject& io,
            const word& omegaName,
            const word& angleName,
            const scalar startTime,
            const bool stored
        );


public:

    // Selectors

        //- Return the angle of the named omega field, creating it (and
        //- reading the start-time file) on first use. Every caller for one
        //- omega field must give the same angleName
        static rotorAngleField& New
        (
            const Time& runTime,
            const word& omegaName,
            const word& angleName
        );


    // Member Functions

        //- Record the omega of the current time, or angleFieldValue if an
        //- angle field is used (ignored otherwise)
        void update
        (
            const Time& runTime,
            const scalar omega,
            const scalar angleFieldValue
        );

        //- Angle at time t
        scalar angle(const scalar t, const scalar omega) const
        {
            return history_.angle(t, omega);
        }

        //- Accumulated angle at the current time
        scalar currentAngle() const
        {
            return history_.currentAngle();
        }

        //- Write with full precision
        virtual bool writeData(Ostream& os) const;

        //- Extend the history to the current time, then write
        virtual bool writeObject
        (
            IOstreamOption streamOpt,
            const bool writeOnProc
        ) const;


private:

    // Private Member Functions

        //- Extend the history with the current omega or angle field, if it
        //- is registered
        void extend();
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
