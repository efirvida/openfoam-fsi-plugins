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

#include "dynamicOversetZoneDisplacementFvMesh.H"
#include "addToRunTimeSelectionTable.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *

namespace Foam
{
    defineTypeNameAndDebug(dynamicOversetZoneDisplacementFvMesh, 0);

    addToRunTimeSelectionTable
    (
        dynamicFvMesh,
        dynamicOversetZoneDisplacementFvMesh,
        IOobject
    );
}


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

Foam::dynamicOversetZoneDisplacementFvMesh::dynamicOversetZoneDisplacementFvMesh
(
    const IOobject& io,
    const bool doInit
)
:
    // Deferred, so that the warning comes before the initialisation
    rotorOversetFvMesh(io, false)
{
    static bool warned = false;

    if (!warned)
    {
        warned = true;

        WarningInFunction
            << "dynamicFvMesh " << typeName << " is deprecated: use"
            << " rotorOversetFvMesh" << endl;
    }

    if (doInit && !init(true))
    {
        FatalErrorInFunction
            << "Failed to initialise " << typeName
            << exit(FatalError);
    }
}


// ************************************************************************* //
