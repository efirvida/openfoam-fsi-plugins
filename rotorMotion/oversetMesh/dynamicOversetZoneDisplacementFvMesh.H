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
    Foam::dynamicOversetZoneDisplacementFvMesh

Description
    Deprecated name of rotorOversetFvMesh. Selected by
    \verbatim
    dynamicFvMesh   dynamicOversetZoneDisplacementFvMesh;
    \endverbatim
    Warns once.

SourceFiles
    dynamicOversetZoneDisplacementFvMesh.C

\*---------------------------------------------------------------------------*/

#ifndef dynamicOversetZoneDisplacementFvMesh_H
#define dynamicOversetZoneDisplacementFvMesh_H

#include "rotorOversetFvMesh.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

/*---------------------------------------------------------------------------*\
             Class dynamicOversetZoneDisplacementFvMesh Declaration
\*---------------------------------------------------------------------------*/

class dynamicOversetZoneDisplacementFvMesh
:
    public rotorOversetFvMesh
{
public:

    //- Runtime type information
    TypeName("dynamicOversetZoneDisplacementFvMesh");


    // Constructors

        //- Construct from IOobject
        dynamicOversetZoneDisplacementFvMesh
        (
            const IOobject& io,
            const bool doInit=true
        );


    //- Destructor
    virtual ~dynamicOversetZoneDisplacementFvMesh() = default;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif


// ************************************************************************* //
