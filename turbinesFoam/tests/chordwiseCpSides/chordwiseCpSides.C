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
    chordwiseCpSides

Description
    Query driver for chordwisePressureTable::sideProfileAt / cpSides
    (odd/tasks/fsi-surface-pressure-forces.md, T3), checked by
    tests/test_chordwise_cp_sides.py against the Python reference.

    chordwiseCpSides [-alphaMax deg] [-gap deg] [-alpha deg] -x '(x/c ...)' <table> <alpha> <Re>

    Prints one line
        status=<name> cn=<cnInt> [u=<Cp_upper at each x/c>] [l=<Cp_lower ...>]
    with the default guards (maxAlphaGap 1 deg, minTotalCn 0.1); u and l are
    omitted unless the status is ok. The first x/c is also evaluated through
    cpSides and the line carries one=<Cp_upper> <Cp_lower> of that call.
    -alpha overrides the positional alpha (a negative angle cannot be a
    positional argument).

\*---------------------------------------------------------------------------*/

#include "argList.H"
#include "chordwisePressureTable.H"

#include <iomanip>
#include <iostream>

using namespace Foam;

int main(int argc, char* argv[])
{
    argList::noParallel();
    argList::addArgument("table");
    argList::addArgument("alpha");
    argList::addArgument("Re");
    argList::addOption("alpha", "deg", "angle of attack, overrides the positional alpha");
    argList::addOption("alphaMax", "deg", "narrow the validity range");
    argList::addOption("gap", "deg", "maxAlphaGap (default 1)");
    argList::addOption("x", "list", "chord fractions, e.g. '(0 0.25 1)'");
    argList args(argc, argv);

    const fileName path(args[1]);
    const scalar alpha = args.found("alpha") ? args.get<scalar>("alpha") : args.get<scalar>(2);
    const scalar Re = args.get<scalar>(3);
    const scalar alphaMax = args.getOrDefault<scalar>("alphaMax", VGREAT);
    const scalar gap = args.getOrDefault<scalar>("gap", 1.0);

    const List<scalar> xs(args.getOrDefault<List<scalar>>("x", List<scalar>(1, 0.5)));

    const fv::chordwisePressureTable& table =
        fv::chordwisePressureTable::New(path);

    fv::chordwisePressureTable::sideProfile p;
    const fv::chordwisePressureTable::status s =
        table.sideProfileAt(alpha, Re, -VGREAT, alphaMax, gap, 0.1, p);

    std::cout << std::setprecision(15) << "status="
        << fv::chordwisePressureTable::statusName(s);
    if (s == fv::chordwisePressureTable::OK)
    {
        std::cout << " cn=" << p.cnInt() << " u=";
        forAll(xs, k)
        {
            std::cout << (k ? " " : "") << p.cpUpper(xs[k]);
        }
        std::cout << " l=";
        forAll(xs, k)
        {
            std::cout << (k ? " " : "") << p.cpLower(xs[k]);
        }

        scalar cu = 0.0;
        scalar cl = 0.0;
        const fv::chordwisePressureTable::status s1 = table.cpSides
        (
            alpha, Re, xs.empty() ? 0.0 : xs[0], -VGREAT, alphaMax, gap, 0.1,
            cu, cl
        );
        std::cout << " one=" << fv::chordwisePressureTable::statusName(s1)
            << " " << cu << " " << cl;
    }
    std::cout << std::endl;

    return 0;
}

// ************************************************************************* //
