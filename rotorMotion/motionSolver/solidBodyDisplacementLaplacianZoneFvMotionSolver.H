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
    Foam::solidBodyDisplacementLaplacianZoneFvMotionSolver

Description
    Deprecated name of rotorMotionFvMotionSolver. Selected by
    \verbatim
    motionSolver    solidBodyDisplacementLaplacianZone;
    \endverbatim
    and reads solidBodyDisplacementLaplacianZoneCoeffs. Warns once.

SourceFiles
    solidBodyDisplacementLaplacianZoneFvMotionSolver.C

\*---------------------------------------------------------------------------*/

#ifndef solidBodyDisplacementLaplacianZoneFvMotionSolver_H
#define solidBodyDisplacementLaplacianZoneFvMotionSolver_H

#include "rotorMotionFvMotionSolver.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

/*---------------------------------------------------------------------------*\
     Class solidBodyDisplacementLaplacianZoneFvMotionSolver Declaration
\*---------------------------------------------------------------------------*/

class solidBodyDisplacementLaplacianZoneFvMotionSolver
:
    public rotorMotionFvMotionSolver
{
    // Private Member Functions

        //- Print the deprecation warning, once
        static void warnDeprecated();


public:

    //- Runtime type information
    TypeName("solidBodyDisplacementLaplacianZone");


    // Constructors

        //- Construct from polyMesh and IOdictionary
        solidBodyDisplacementLaplacianZoneFvMotionSolver
        (
            const polyMesh& mesh,
            const IOdictionary& dict
        );

        //- Construct from components
        solidBodyDisplacementLaplacianZoneFvMotionSolver
        (
            const polyMesh& mesh,
            const IOdictionary& dict,
            const pointVectorField& pointDisplacement,
            const pointIOField& points0
        );


    //- Destructor
    virtual ~solidBodyDisplacementLaplacianZoneFvMotionSolver() = default;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif


// ************************************************************************* //
