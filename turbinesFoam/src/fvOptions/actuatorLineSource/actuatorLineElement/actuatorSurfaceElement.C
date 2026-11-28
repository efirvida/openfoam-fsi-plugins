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

\*---------------------------------------------------------------------------*/

#include "actuatorSurfaceElement.H"
#include "addToRunTimeSelectionTable.H"
#include "boundBox.H"
#include "pointField.H"
#include "fvMatrices.H"
#include "OFstream.H"
#include "Pstream.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace fv
{
    defineTypeNameAndDebug(actuatorSurfaceElement, 0);
    addToRunTimeSelectionTable
    (
        actuatorLineElement,
        actuatorSurfaceElement,
        dictionary
    );
}
}


// * * * * * * * * * * * * * Protected Member Functions  * * * * * * * * * * //

Foam::vector Foam::fv::actuatorSurfaceElement::chordPoint(label k) const
{
    // Midpoint of chord strip k: f_k = (k + 0.5)/nChordwise_
    scalar fk = (k + 0.5)/nChordwise_;
    vector chordUnit = chordDirection_/mag(chordDirection_);

    return position_ + (chordMount_ - fk)*chordLength_*chordUnit;
}


void Foam::fv::actuatorSurfaceElement::readChordwisePressure()
{
    const dictionary cpDict =
        profileData_.dict().subOrEmptyDict("chordwisePressure");

    if (cpDict.empty() or not cpDict.lookupOrDefault<bool>("active", false))
    {
        return;
    }

    fileName path(cpDict.get<fileName>("table"));
    path.expand();
    if (not path.isAbsolute())
    {
        path = mesh_.time().globalPath()/path;
    }

    shapeTable_ = &chordwisePressureTable::New(path);
    shapeAlphaMin_ = cpDict.lookupOrDefault<scalar>("alphaMin", -VGREAT);
    shapeAlphaMax_ = cpDict.lookupOrDefault<scalar>("alphaMax", VGREAT);
    shapeMaxAlphaGap_ = cpDict.lookupOrDefault<scalar>("maxAlphaGap", 1.0);
    shapeMinTotalCn_ = cpDict.lookupOrDefault<scalar>("minTotalCn", 0.1);

    if (shapeMaxAlphaGap_ <= 0.0 or shapeMinTotalCn_ < 0.0)
    {
        FatalIOErrorInFunction(cpDict)
            << "chordwisePressure of " << name_ << ": maxAlphaGap must be "
            << "positive and minTotalCn non-negative"
            << exit(FatalIOError);
    }

    sampleShift_ = cpDict.lookupOrDefault<bool>("sampleShift", false);
    if (sampleShift_ and Pstream::master())
    {
        Info<< "actuatorSurfaceElement " << name_
            << ": chordwise sample shift on" << endl;
    }

    stripFractions_ = scalarField(nChordwise_, 1.0/nChordwise_);
    nFallback_ = List<label>(chordwisePressureTable::nStatus, 0);

    if (writePerf_ and Pstream::master())
    {
        createChordwiseFile();
    }
}


void Foam::fv::actuatorSurfaceElement::createChordwiseFile()
{
    // Same location rule as the element performance file: the directory is
    // named after the start time, so the analysis tools find it at "0"
    fileName dir;
    if (Pstream::parRun())
    {
        dir = mesh_.time().path()
            /"../postProcessing/actuatorLineElementsChordwise"
            /mesh_.time().timeName();
    }
    else
    {
        dir = mesh_.time().path()
            /"postProcessing/actuatorLineElementsChordwise"
            /mesh_.time().timeName();
    }
    if (not isDir(dir))
    {
        mkDir(dir);
    }

    chordwiseFile_.reset(new OFstream(dir/name_ + ".csv"));
    chordwiseFile_() << "time,root_dist,alpha_deg,Re,fn,shape_used,reason";
    for (label k = 0; k < nChordwise_; ++k)
    {
        chordwiseFile_() << ",w" << k;
    }
    chordwiseFile_() << endl;
}


void Foam::fv::actuatorSurfaceElement::writeChordwiseRow
(
    chordwisePressureTable::status s,
    scalar normalForce
)
{
    chordwiseFile_() << mesh_.time().value() << "," << rootDistance_ << ","
        << angleOfAttack_ << "," << Re_ << "," << normalForce << ","
        << (s == chordwisePressureTable::OK ? 1 : 0) << ","
        << chordwisePressureTable::statusName(s);
    for (label k = 0; k < nChordwise_; ++k)
    {
        chordwiseFile_() << "," << stripFractions_[k];
    }
    chordwiseFile_() << endl;
}


Foam::scalar Foam::fv::actuatorSurfaceElement::calcProjectionEpsilon()
{
    // Lookup Gaussian coeffs from profileData dict if present
    dictionary GaussianCoeffs = profileData_.dict().subOrEmptyDict
    (
        "GaussianCoeffs"
    );
    scalar meshFactor = GaussianCoeffs.lookupOrDefault("meshFactor", 2.0);

    // Projection width based on local cell size only (from Troldborg (2008)).
    // Mesh branch of [Massie2019] Eq. 13, eps = max(c/4, 4 cbrt(V)): only the
    // 4 cbrt(V) branch is kept (meshFactor 2). The Massie et al. attribution
    // 'after Mendoza et al.' is an inferred candidate, see [Mendoza2019]
    // (identity not verified) and REFERENCES.md. See also [Jha2014].
    // The actuator surface model couples to fine meshes, so no chord-length
    // term enters the epsilon calculation.
    scalar epsilon = VGREAT;
    const scalarField& V = mesh_.V();
    label posCellI = findCell(position_);
    if (posCellI >= 0)
    {
        epsilon = 2.0*Foam::cbrt(V[posCellI]);
        epsilon *= meshFactor; // Cell could have non-unity aspect ratio
    }

    // Reduce epsilon over all processors
    reduce(epsilon, minOp<scalar>());

    // If epsilon is not reduced, position is not in the mesh
    if (not (epsilon < VGREAT))
    {
        // Raise fatal error since mesh size cannot be detected
        FatalErrorIn("void actuatorSurfaceElement::calcProjectionEpsilon()")
            << "Position of " << name_ << " not found in mesh"
            << abort(FatalError);
    }

    if (debug)
    {
        Info<< "    epsilon (mesh-based): " << epsilon << endl;
    }

    projectionEpsilon_ = epsilon;

    return epsilon;
}


Foam::scalar Foam::fv::actuatorSurfaceElement::sampleShiftFraction
(
    const scalarField& w
)
{
    scalar xc = 0.0;
    forAll(w, k)
    {
        xc += w[k]*(k + 0.5)/w.size();
    }

    return xc - 0.5;
}


Foam::List<Foam::vector> Foam::fv::actuatorSurfaceElement::shapedStripForces
(
    const vector& force,
    const vector& normal,
    const scalarField& w
)
{
    const label n = w.size();
    const scalar normalForce = force & normal;
    const vector rest = force - normalForce*normal;

    List<vector> strips(n, vector::zero);
    vector assigned = vector::zero;
    for (label k = 0; k < n - 1; ++k)
    {
        strips[k] = rest/n + normalForce*w[k]*normal;
        assigned += strips[k];
    }

    // The last strip takes the remainder, so the strips sum to the force to
    // roundoff whatever the weights
    strips[n - 1] = force - assigned;

    return strips;
}


Foam::boundBox Foam::fv::actuatorSurfaceElement::chordPrefilterBox
(
    const point& a,
    const point& b,
    const scalar projectionRadius
)
{
    pointField chordEndpoints(2);
    chordEndpoints[0] = a;
    chordEndpoints[1] = b;
    boundBox chordBox(chordEndpoints, false);
    // grow() takes metres; inflate() takes a fraction of the box span
    chordBox.grow(projectionRadius);
    return chordBox;
}


void Foam::fv::actuatorSurfaceElement::applyForceField
(
    volVectorField& forceField
)
{
    // Calculate projection width
    scalar epsilon = calcProjectionEpsilon();
    scalar projectionRadius = (epsilon*Foam::sqrt(Foam::log(1.0/0.001)));

    // Each chord strip carries an equal share of the element's total force,
    // unless the chordwise pressure shape is on and valid for this state
    // (opt-in, see below); then the normal component follows the table.
    // The uniform value is formed exactly as before so that an element
    // without the shape (or in fallback) is bitwise unchanged.
    List<vector> stripForces(nChordwise_, forceVector_/nChordwise_);

    if (shapeTable_)
    {
        scalarField w;
        const chordwisePressureTable::status s = shapeTable_->stripWeights
        (
            angleOfAttack_,
            Re_,
            nChordwise_,
            shapeAlphaMin_,
            shapeAlphaMax_,
            shapeMaxAlphaGap_,
            shapeMinTotalCn_,
            w
        );

        // Pressure force: component along the planform normal (unit, set in
        // calculateForce). The rest (tangential, spanwise) stays uniform.
        const vector normal = planformNormal_/mag(planformNormal_);
        const scalar normalForce = forceVector_ & normal;

        if (s == chordwisePressureTable::OK)
        {
            stripForces = shapedStripForces(forceVector_, normal, w);

            stripFractions_ = w;
            ++nShape_;
        }
        else
        {
            stripFractions_ = scalarField(nChordwise_, 1.0/nChordwise_);
            if (nFallback_[s] == 0)
            {
                Info<< "actuatorSurfaceElement " << name_
                    << ": chordwise pressure shape not used ("
                    << chordwisePressureTable::statusName(s)
                    << ", alpha " << angleOfAttack_ << " deg, Re " << Re_
                    << "), uniform split" << endl;
            }
            ++nFallback_[s];
        }

        if (writePerf_ and Pstream::master())
        {
            writeChordwiseRow(s, normalForce);
        }
    }

    // Bounding box around the chord line, inflated by the projection radius,
    // used as a prefilter for the cell loop
    vector chordUnit = chordDirection_/mag(chordDirection_);
    const boundBox chordBox
    (
        chordPrefilterBox
        (
            position_ + chordMount_*chordLength_*chordUnit,
            position_ - (1.0 - chordMount_)*chordLength_*chordUnit,
            projectionRadius
        )
    );

    if (debug)
    {
        Info<< "    nChordwise: " << nChordwise_ << endl;
        Info<< "    stripForce (strip 0): " << stripForces[0] << endl;
        Info<< "    sphereRadius: " << chordLength_ + projectionRadius << endl;
    }

    // Apply force to the cells within the chord line's sphere of influence
    forAll(mesh_.cells(), cellI)
    {
        const point& C = mesh_.C()[cellI];
        if (chordBox.contains(C))
        {
            for (label k = 0; k < nChordwise_; k++)
            {
                scalar dis = mag(C - chordPoint(k));
                if (dis <= chordLength_ + projectionRadius)
                {
                    scalar factor = Foam::exp(-Foam::sqr(dis/epsilon))
                                  / (Foam::pow(epsilon, 3)
                                  * Foam::pow(Foam::constant::mathematical::pi, 1.5));
                    // forceField is opposite forceVector
                    forceField[cellI] += -stripForces[k]*factor;
                }
            }
        }
    }
}


void Foam::fv::actuatorSurfaceElement::calculateInflowVelocity
(
    const volVectorField& Uin
)
{
    // Find local flow velocity by interpolating to the midpoint of each
    // chord strip, then average over all strips
    inflowVelocity_ = vector(VGREAT, VGREAT, VGREAT);
    vector velocitySum = vector(0.0, 0.0, 0.0);
    interpolationCellPoint<vector> UInterp(Uin);

    // Opt-in: sample at the strip fractions moved by the force centroid of the
    // previous step, f_k + (x_c - 0.5); chordPoint(k) is at
    // position_ + (chordMount_ - f_k) c chordUnit, so the point moves by
    // -(x_c - 0.5) c along chordUnit
    vector sampleOffset = vector::zero;
    if (sampleShift_)
    {
        const scalar shift = sampleShiftFraction(stripFractions_);
        sampleOffset =
            -shift*chordLength_*chordDirection_/mag(chordDirection_);

        if (not sampleShiftLogged_ and Pstream::master() and mag(shift) > SMALL)
        {
            Info<< "actuatorSurfaceElement " << name_
                << ": chordwise sample shift (x_c - 0.5) = " << shift
                << " (first non-zero value)" << endl;
            sampleShiftLogged_ = true;
        }
    }

    for (label k = 0; k < nChordwise_; k++)
    {
        vector sampleVelocity = vector(VGREAT, VGREAT, VGREAT);
        vector samplePoint = chordPoint(k);
        if (sampleShift_)
        {
            samplePoint += sampleOffset;
        }

        // Sample the velocity
        label sampleCellI = findCell(samplePoint);
        if (sampleCellI >= 0)
        {
            sampleVelocity = UInterp.interpolate
            (
                samplePoint,
                sampleCellI
            );
        }

        // Reduce inflow velocity over all processors
        reduce(sampleVelocity, minOp<vector>());

        // If inflow velocity is not detected, position is not in the mesh
        if (not (sampleVelocity[0] < VGREAT))
        {
            // Raise fatal error since inflow velocity cannot be detected
            FatalErrorIn("void actuatorSurfaceElement::calculateInflowVelocity()")
                << "Inflow velocity point for " << name_
                << " not found in mesh"
                << abort(FatalError);
        }

        velocitySum = velocitySum + sampleVelocity;
    }

    // Set inflow velocity as the mean over the chord strips
    inflowVelocity_ = 1.0/nChordwise_*velocitySum;

    if (debug)
    {
        Info<< "    chord-averaged inflow velocity: " << inflowVelocity_
            << " (" << nChordwise_ << " chordwise strips)" << endl;
    }
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

Foam::fv::actuatorSurfaceElement::actuatorSurfaceElement
(
    const word& name,
    const dictionary& dict,
    const fvMesh& mesh
)
:
    actuatorLineElement(name, dict, mesh),
    nChordwise_(dict.lookupOrDefault<label>("nChordwise", 5)),
    shapeTable_(nullptr),
    shapeAlphaMin_(-VGREAT),
    shapeAlphaMax_(VGREAT),
    shapeMaxAlphaGap_(1.0),
    shapeMinTotalCn_(0.1),
    stripFractions_(),
    sampleShift_(false),
    sampleShiftLogged_(false),
    nShape_(0),
    nFallback_(),
    chordwiseFile_()
{
    readChordwisePressure();
}


// * * * * * * * * * * * * * * * * * Destructor  * * * * * * * * * * * * * * //

Foam::fv::actuatorSurfaceElement::~actuatorSurfaceElement()
{
    if (shapeTable_ and Pstream::master())
    {
        label nFallback = 0;
        forAll(nFallback_, i)
        {
            nFallback += nFallback_[i];
        }

        Info<< "actuatorSurfaceElement " << name_
            << ": chordwise pressure shape used " << nShape_
            << " times, uniform fallback " << nFallback;
        if (nFallback > 0)
        {
            Info<< " (";
            bool first = true;
            forAll(nFallback_, i)
            {
                if (nFallback_[i] > 0)
                {
                    Info<< (first ? "" : ", ")
                        << chordwisePressureTable::statusName
                           (
                               chordwisePressureTable::status(i)
                           )
                        << " " << nFallback_[i];
                    first = false;
                }
            }
            Info<< ")";
        }
        Info<< endl;
    }
}


// ************************************************************************* //