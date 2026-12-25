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
    Foam::Function1Types::preciceOmega

Description
    Deprecated name of coupledAngularVelocity. Selected by
    \verbatim
    omega       preciceOmega;
    \endverbatim
    Warns once.

SourceFiles
    preciceOmega.C

\*---------------------------------------------------------------------------*/

#ifndef Function1Types_preciceOmega_H
#define Function1Types_preciceOmega_H

#include "coupledAngularVelocity.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace Function1Types
{

/*---------------------------------------------------------------------------*\
                         Class preciceOmega Declaration
\*---------------------------------------------------------------------------*/

class preciceOmega
:
    public coupledAngularVelocity
{
public:

    //- Runtime type information
    TypeName("preciceOmega");


    // Constructors

        //- Construct from entry name, dictionary and optional registry
        preciceOmega
        (
            const word& entryName,
            const dictionary& dict,
            const objectRegistry* obrPtr = nullptr
        );

        //- Copy constructor
        explicit preciceOmega(const preciceOmega& rhs);

        //- Construct and return a clone
        virtual tmp<Function1<scalar>> clone() const
        {
            return tmp<Function1<scalar>>(new preciceOmega(*this));
        }


    //- Destructor
    virtual ~preciceOmega() = default;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Function1Types
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif


// ************************************************************************* //
