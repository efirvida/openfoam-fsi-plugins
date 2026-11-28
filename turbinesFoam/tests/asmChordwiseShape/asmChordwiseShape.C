/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     |
    \\  /    A nd           | Copyright held by original author(s)
     \\/     M anipulation  |
-------------------------------------------------------------------------------
License
    This file is part of turbinesFoam, which is based on OpenFOAM.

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

Application
    asmChordwiseShape

Description
    Query driver for the chordwise pressure shape of the actuator surface
    element (odd/tasks/asm-chordwise-pressure.md, T5), checked by
    tests/test_asm_chordwise_shape.py against the Python reference.

    asmChordwiseShape [-alphaMax deg] [-sampleShift] <table> <nStrips> <alpha> <Re>

    Reads a chordwiseCp table (cpTableToFoam.py), asks for the strip weights
    at alpha (deg) and Re with the default guards (maxAlphaGap 1 deg,
    minTotalCn 0.1) and prints one line
        status=<name> w=<w_0> ... <w_n-1> conservation=<residual>
    where conservation is max|sum_k strip_k - F| / |F| of
    actuatorSurfaceElement::shapedStripForces for a skew force and normal
    (0 for a fallback, where the strips are the uniform split). With
    -sampleShift the line also carries shift=<x_c - 0.5>, the chordwise
    sampling shift of actuatorSurfaceElement::sampleShiftFraction (0 for a
    fallback; T7, S5).

\*---------------------------------------------------------------------------*/

#include "argList.H"
#include "actuatorSurfaceElement.H"
#include "chordwisePressureTable.H"

#include <iomanip>
#include <iostream>

using namespace Foam;

int main(int argc, char* argv[])
{
    argList::noParallel();
    argList::addArgument("table");
    argList::addArgument("nStrips");
    argList::addArgument("alpha");
    argList::addArgument("Re");
    argList::addOption("alphaMax", "deg", "narrow the validity range");
    argList::addBoolOption("sampleShift", "print the sampling shift of the weights");
    argList args(argc, argv);

    fileName path(args[1]);
    const label nStrips = args.get<label>(2);
    const scalar alpha = args.get<scalar>(3);
    const scalar Re = args.get<scalar>(4);
    const scalar alphaMax = args.getOrDefault<scalar>("alphaMax", VGREAT);

    const fv::chordwisePressureTable& table =
        fv::chordwisePressureTable::New(path);

    scalarField w;
    const fv::chordwisePressureTable::status s = table.stripWeights
    (
        alpha, Re, nStrips, -VGREAT, alphaMax, 1.0, 0.1, w
    );

    scalar residual = 0.0;
    if (s == fv::chordwisePressureTable::OK)
    {
        const vector force(3.7, -1.3, 0.9);
        const vector normal = vector(0.3, 1.0, -0.2)/mag(vector(0.3, 1.0, -0.2));
        const List<vector> strips =
            fv::actuatorSurfaceElement::shapedStripForces(force, normal, w);
        vector sumF = vector::zero;
        forAll(strips, k)
        {
            sumF += strips[k];
        }
        residual = mag(sumF - force)/mag(force);
    }

    std::cout << std::setprecision(15) << "status="
        << fv::chordwisePressureTable::statusName(s) << " w=";
    if (s == fv::chordwisePressureTable::OK)
    {
        forAll(w, k)
        {
            std::cout << (k ? " " : "") << w[k];
        }
    }
    std::cout << " conservation=" << residual;
    if (args.found("sampleShift"))
    {
        scalar shift = 0.0;
        if (s == fv::chordwisePressureTable::OK)
        {
            shift = fv::actuatorSurfaceElement::sampleShiftFraction(w);
        }
        std::cout << " shift=" << shift;
    }
    std::cout << std::endl;

    return 0;
}

// ************************************************************************* //
