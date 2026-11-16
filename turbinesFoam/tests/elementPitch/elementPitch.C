/*---------------------------------------------------------------------------*\
  Copyright (C) 2026 Eduardo Fírvida Donestévez
-------------------------------------------------------------------------------
License
    This file is part of the openfoam-fsi-plugins collection.

    GPL-3.0-or-later; see <http://www.gnu.org/licenses/>.

Application
    elementPitch

Description
    Pitches one actuatorLineElement and prints where it ends up
    (fsi-surface-pressure-forces T8).

    The element is built from an inline dictionary: position (1 2 3), unit
    chord direction -chordDir in the xy plane, span direction (0 0 1),
    chord length c and chordMount m. fv::actuatorLineElement::pitch(radians,
    fraction) is then called once. The pitch pivot is documented by the
    surface elements and by bladeSurfaceSource as the chord point
    position + (chordMount - fraction)*c*chordDirection (metres); the test
    compares the printed position with the analytic rotation about it.

    Usage: elementPitch -case <dir> -mount m -chord c -angleDeg a
                        [-chordDir "(x y 0)"] [-fraction f]

    Output, one line: pos=(x y z) chord=(x y z) span=(x y z)

\*---------------------------------------------------------------------------*/

#include "fvCFD.H"
#include "actuatorLineElement.H"
#include "unitConversion.H"

#include <iomanip>
#include <iostream>

using namespace Foam;


int main(int argc, char* argv[])
{
    argList::addOption("mount", "scalar", "chordMount");
    argList::addOption("chord", "scalar", "chord length [m]");
    argList::addOption("angleDeg", "scalar", "pitch angle [deg]");
    argList::addOption("chordDir", "vector", "unit chord direction (exact short decimals)");
    argList::addOption("fraction", "scalar", "pitch chord fraction argument");

    #include "setRootCase.H"
    #include "createTime.H"
    #include "createMesh.H"

    const scalar mount = args.get<scalar>("mount");
    const scalar chord = args.get<scalar>("chord");
    const scalar angle = degToRad(args.get<scalar>("angleDeg"));
    // Short decimals only: the dictionary stream keeps six significant digits
    const vector cDir = args.getOrDefault<vector>("chordDir", vector(1, 0, 0));

    dictionary pd
    (
        IStringStream
        (
            "data ((-180 0 0 0) (0 0 0.01 0) (180 0 0 0));"
        )()
    );

    dictionary dict;
    dict.add("position", vector(1, 2, 3));
    dict.add("profileName", word("S809"));
    dict.add("profileData", pd);
    dict.add("chordLength", chord);
    dict.add("chordDirection", cDir);
    dict.add("chordRefDirection", cDir);
    dict.add("spanLength", 0.1);
    dict.add("spanDirection", vector(0, 0, 1));
    dict.add("freeStreamVelocity", vector(1, 0, 0));
    dict.add("chordMount", mount);
    dict.add("rootDistance", 0.5);
    dict.add("velocitySampleRadius", 0.0);
    dict.add("nVelocitySamples", 20);
    dict.add("writePerf", false);

    // The element reads nu from the registry like a solver-owned case
    IOdictionary transportProperties
    (
        IOobject
        (
            "transportProperties",
            runTime.constant(),
            mesh,
            IOobject::MUST_READ_IF_MODIFIED,
            IOobject::NO_WRITE
        )
    );

    autoPtr<fv::actuatorLineElement> el
    (
        fv::actuatorLineElement::New("e0", dict, mesh)
    );

    if (args.found("fraction"))
    {
        el->pitch(angle, args.get<scalar>("fraction"));
    }
    else
    {
        el->pitch(angle);
    }

    const vector p = el->position();
    const vector c = el->chordDirection();
    const vector s = el->spanDirection();

    std::cout << std::setprecision(12)
        << "pos=(" << p.x() << " " << p.y() << " " << p.z() << ")"
        << " chord=(" << c.x() << " " << c.y() << " " << c.z() << ")"
        << " span=(" << s.x() << " " << s.y() << " " << s.z() << ")"
        << std::endl;

    return 0;
}

// ************************************************************************* //
