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

#include "solidBodyDisplacementLaplacianZoneFvMotionSolver.H"
#include "addToRunTimeSelectionTable.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *

namespace Foam
{
    defineTypeNameAndDebug(solidBodyDisplacementLaplacianZoneFvMotionSolver, 0);

    addToRunTimeSelectionTable
    (
        motionSolver,
        solidBodyDisplacementLaplacianZoneFvMotionSolver,
        dictionary
    );

    addToRunTimeSelectionTable
    (
        displacementMotionSolver,
        solidBodyDisplacementLaplacianZoneFvMotionSolver,
        displacement
    );
}


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

void Foam::solidBodyDisplacementLaplacianZoneFvMotionSolver::warnDeprecated()
{
    static bool warned = false;

    if (!warned)
    {
        warned = true;

        WarningInFunction
            << "motionSolver " << typeName << " is deprecated: use"
            << " rotorMotion and rotorMotionCoeffs" << endl;
    }
}


Foam::solidBodyDisplacementLaplacianZoneFvMotionSolver::
solidBodyDisplacementLaplacianZoneFvMotionSolver
(
    const polyMesh& mesh,
    const IOdictionary& dict
)
:
    rotorMotionFvMotionSolver(mesh, dict, typeName)
{
    warnDeprecated();
}


Foam::solidBodyDisplacementLaplacianZoneFvMotionSolver::
solidBodyDisplacementLaplacianZoneFvMotionSolver
(
    const polyMesh& mesh,
    const IOdictionary& dict,
    const pointVectorField& pointDisplacement,
    const pointIOField& points0
)
:
    rotorMotionFvMotionSolver
    (
        mesh,
        dict,
        pointDisplacement,
        points0,
        typeName
    )
{
    warnDeprecated();
}


// ************************************************************************* //
