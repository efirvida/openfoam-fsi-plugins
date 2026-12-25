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

\*---------------------------------------------------------------------------*/

#include "preciceOmega.H"
#include "addToRunTimeSelectionTable.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *

namespace Foam
{
namespace Function1Types
{
    defineTypeNameAndDebug(preciceOmega, 0);

    // As for coupledAngularVelocity
    Function1<scalar>::adddictionaryConstructorToTable
        <FieldFunction1<preciceOmega>>
        addpreciceOmegascalarConstructorToTable_;
}
}


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

Foam::Function1Types::preciceOmega::preciceOmega
(
    const word& entryName,
    const dictionary& dict,
    const objectRegistry* obrPtr
)
:
    coupledAngularVelocity(entryName, dict, obrPtr)
{
    static bool warned = false;

    if (!warned)
    {
        warned = true;

        WarningInFunction
            << "Function1 " << typeName << " is deprecated: use"
            << " coupledAngularVelocity" << endl;
    }
}


Foam::Function1Types::preciceOmega::preciceOmega
(
    const preciceOmega& rhs
)
:
    coupledAngularVelocity(rhs)
{}


// ************************************************************************* //
