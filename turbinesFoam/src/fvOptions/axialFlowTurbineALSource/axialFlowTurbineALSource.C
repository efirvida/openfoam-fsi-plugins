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

#include "axialFlowTurbineALSource.H"
#include "addToRunTimeSelectionTable.H"
#include "fvMatrices.H"
#include "geometricOneField.H"
#include "syncTools.H"
#include "unitConversion.H"

using namespace Foam::constant;

// * * * * * * * * * * * * * Static Member Functions * * * * * * * * * * * * //

namespace Foam
{
namespace fv
{
    defineTypeNameAndDebug(axialFlowTurbineALSource, 0);
    addToRunTimeSelectionTable
    (
        option,
        axialFlowTurbineALSource,
        dictionary
    );
}
}


// * * * * * * * * * * * * Protected Member Functions  * * * * * * * * * * * //

void Foam::fv::axialFlowTurbineALSource::createCoordinateSystem()
{
    // Make sure axis is a unit vector
    axis_ /= mag(axis_);

    // Free stream direction is a unit vector
    freeStreamDirection_ = freeStreamVelocity_ / mag(freeStreamVelocity_);

    // Radial direction is vertical direction
    verticalDirection_ /= mag(verticalDirection_);
    radialDirection_ = verticalDirection_;

    // Calculate initial azimuthal or tangential direction
    azimuthalDirection_ = axis_ ^ verticalDirection_;
    azimuthalDirection_ /= mag(azimuthalDirection_);

    // Axis of rotation for tilting the turbine
    tiltAxis_ = azimuthalDirection_;
}


void Foam::fv::axialFlowTurbineALSource::createBlades()
{
    int nBlades = nBlades_;
    blades_.setSize(nBlades);
    int nElements;
    List<List<scalar> > elementData;
    word modelType = "actuatorLineSource";
    List<scalar> frontalAreas(nBlades); // frontal area from each blade
    scalar coneAngleDegrees = coeffs_.lookupOrDefault("coneAngle", 0.0);
    scalar coneAngleRadians = degToRad(coneAngleDegrees);

    for (int i = 0; i < nBlades_; i++)
    {
        word bladeName = bladeNames_[i];
        // Create dictionary items for this blade
        dictionary bladeSubDict = bladesDict_.subDict(bladeName);
        bladeSubDict.lookup("nElements") >> nElements;
        bladeSubDict.lookup("elementData") >> elementData;
        scalar azimuthalOffset = bladeSubDict.lookupOrDefault
        (
            "azimuthalOffset",
            0.0
        );

        bladeSubDict.add("freeStreamVelocity", freeStreamVelocity_);
        bladeSubDict.add("fieldNames", coeffs_.lookup("fieldNames"));
        bladeSubDict.add("profileData", profileData_);

        // fem-shell contract, S10: a blade may copy another blade's elastic
        // displacement (fsi { contract femShell; deformationFrom <blade>; })
        // instead of owning a preCICE mesh. The donor must be another blade
        // with its own femShell fsi block; its registry displacement field
        // name is injected for the sampler
        if (bladeSubDict.found("fsi"))
        {
            const dictionary& fsiDict = bladeSubDict.subDict("fsi");

            if (fsiDict.found("deformationFrom"))
            {
                const word donor = fsiDict.get<word>("deformationFrom");

                if (!bladesDict_.isDict(donor) || donor == bladeName)
                {
                    FatalIOErrorInFunction(fsiDict)
                        << "Unknown deformationFrom target '" << donor
                        << "' for " << bladeName << nl
                        << "Valid targets (another blade): "
                        << bladeNames_ << nl << exit(FatalIOError);
                }

                const dictionary& donorFsi =
                    bladesDict_.subDict(donor).subOrEmptyDict("fsi");

                if
                (
                    donorFsi.getOrDefault<word>("contract", "legacy")
                 != "femShell"
                 || donorFsi.found("deformationFrom")
                )
                {
                    FatalIOErrorInFunction(fsiDict)
                        << "deformationFrom " << donor << " of " << bladeName
                        << ": the target must have its own fsi block with "
                        << "'contract femShell' (and no deformationFrom)" << nl
                        << exit(FatalIOError);
                }

                bladeSubDict.findDict("fsi", keyType::LITERAL)->add
                (
                    "deformationFromField",
                    donorFsi.getOrDefault<word>
                    (
                        "displacementField",
                        "surfaceDisplacement"
                    ),
                    true
                );
                bladeSubDict.findDict("fsi", keyType::LITERAL)->add
                (
                    "deformationFromCoordField",
                    donorFsi.getOrDefault<word>
                    (
                        "coordinateField",
                        "surfaceCoords"
                    ),
                    true
                );
            }
        }

        // Disable individual lifting line end effects model if rotor-level
        // end effects model is active
        if
        (
            bladeSubDict.found("endEffects")
            and endEffectsActive_
            and endEffectsModel_ != "liftingLine"
        )
        {
            bladeSubDict.set("endEffects", false);
        }
        else if (endEffectsModel_ == "liftingLine" and endEffectsActive_)
        {
            bladeSubDict.add("endEffects", true);
        }

        // Opt-in near-tip virtual-camber correction (default absent: the blade
        // dictionary is left untouched)
        if (coeffs_.found("nearTipCorrection"))
        {
            bladeSubDict.add
            (
                "nearTipCorrection",
                coeffs_.subDict("nearTipCorrection")
            );
        }

        if (debug)
        {
            Info<< "Creating actuator line blade " << bladeName << endl;
            Info<< "Blade has " << nElements << " elements" << endl;
            Info<< "Element data:" << endl;
            Info<< elementData << endl << endl;
        }

        // Convert element data into actuator line element geometry
        label nGeomPoints = elementData.size();
        List<List<List<scalar> > > elementGeometry(nGeomPoints);
        List<vector> initialVelocities(nGeomPoints, vector::zero);
        // Frontal area for this blade
        scalar frontalArea = 0.0;
        scalar maxRadius = 0.0;
        forAll(elementData, j)
        {
            // Read AFTAL dict element data
            scalar axialDistance = elementData[j][0];
            scalar radius = elementData[j][1];
            scalar azimuthDegrees = elementData[j][2] + azimuthalOffset;
            scalar azimuthRadians = degToRad(azimuthDegrees);
            scalar chordLength = elementData[j][3];
            scalar chordMount = elementData[j][4];
            scalar pitch = elementData[j][5];
            // AeroDyn BlCrvAng section-frame tilt (7th column, additive).
            // A 6-column elementData keeps the legacy zero curve angle.
            scalar curveAngleDegrees = 0.0;
            if (elementData[j].size() > 6)
            {
                curveAngleDegrees = elementData[j][6];
            }

            // Find max radius for calculating frontal area
            if (radius > maxRadius)
            {
                maxRadius = radius;
            }

            // Set sizes for actuatorLineSource elementGeometry lists
            elementGeometry[j].setSize(6);
            elementGeometry[j][0].setSize(3);
            elementGeometry[j][1].setSize(3);
            elementGeometry[j][2].setSize(1);
            elementGeometry[j][3].setSize(3);
            elementGeometry[j][4].setSize(1);
            elementGeometry[j][5].setSize(1);

            // Create geometry point for AL source at origin
            vector point = origin_;
            // Move point along axial direction
            point += axialDistance*axis_;
            // Move along radial direction
            point += radius*radialDirection_;
            // Move along chord according to chordMount
            scalar chordDisplacement = (chordMount - 0.25)*chordLength;
            point -= chordDisplacement*azimuthalDirection_;
            // Set initial velocity of quarter chord
            scalar radiusCorr = sqrt(magSqr((chordMount - 0.25)*chordLength)
                                     + magSqr(radius));
            // Under fsiRotor the sign of omega is applied by setSpeed(), so the
            // seed only carries the direction (right-handed about the axis)
            const scalar omegaSeed = hasFsiRotor_ ? mag(omega_) : omega_;
            vector initialVelocity = azimuthalDirection_*omegaSeed*radiusCorr;
            scalar velAngle = atan2(((chordMount - 0.25)*chordLength), radius);
            rotateVector(initialVelocity, vector::zero, axis_, velAngle);
            initialVelocities[j] = initialVelocity;
            
            // Cone point towards positive axis direction according to the
            // cone angle
            rotateVector
            (
                point,
                origin_,
                azimuthalDirection_,
                -coneAngleRadians
            );
            // Rotate point and initial velocity according to azimuth value
            rotateVector(point, origin_, axis_, azimuthRadians);
            rotateVector
            (
                initialVelocities[j],
                vector::zero,
                axis_,
                azimuthRadians
            );

            // Set point coordinates for AL source
            elementGeometry[j][0][0] = point.x(); // x location of geom point
            elementGeometry[j][0][1] = point.y(); // y location of geom point
            elementGeometry[j][0][2] = point.z(); // z location of geom point

            // Set chord reference direction
            vector chordDirection = azimuthalDirection_;

            // Set span directions for AL source
            // Blades start oriented vertically
            // Use planform normal to figure out span direction
            vector planformNormal = freeStreamDirection_;
            vector spanDirection = chordDirection ^ planformNormal;
            spanDirection /= mag(spanDirection);

            // Cone span towards positive axis direction according to the
            // cone angle
            rotateVector
            (
                spanDirection,
                vector::zero,
                azimuthalDirection_,
                -coneAngleRadians
            );

            // AeroDyn BlCrvAng: tilt the local span about the tangential
            // (sweep) axis so the section frame follows the prebend slope.
            // Applied before the azimuth rotation, like the cone. Zero when
            // the 7th elementData column is absent, so existing cases are
            // byte-identical.
            if (curveAngleDegrees != 0.0)
            {
                rotateVector
                (
                    spanDirection,
                    vector::zero,
                    azimuthalDirection_,
                    degToRad(curveAngleDegrees)
                );
            }

            // Rotate span and chord directions according to azimuth
            rotateVector(spanDirection, vector::zero, axis_, azimuthRadians);
            elementGeometry[j][1][0] = spanDirection.x();
            elementGeometry[j][1][1] = spanDirection.y();
            elementGeometry[j][1][2] = spanDirection.z();
            rotateVector(chordDirection, vector::zero, axis_, azimuthRadians);
            elementGeometry[j][3][0] = chordDirection.x();
            elementGeometry[j][3][1] = chordDirection.y();
            elementGeometry[j][3][2] = chordDirection.z();

            // Set chord length
            elementGeometry[j][2][0] = chordLength;

            // Set chord mount
            elementGeometry[j][4][0] = chordMount;

            // Set element pitch or twist
            elementGeometry[j][5][0] = pitch;
        }

        // Surface construction frame (D5): when this blade carries a surface,
        // inject the post-cone/post-azimuth origin and axes so the surface
        // sampler places the canonical STL nodes on the element chord lines.
        // The element pitch axis (elementGeometry[0][1]) is deliberately not
        // used: in this orientation it points radially inward and would mirror
        // the surface across the rotor plane.
        if (bladeSubDict.found("surfaceGeometry"))
        {
            vector rootPoint
            (
                elementGeometry[0][0][0],
                elementGeometry[0][0][1],
                elementGeometry[0][0][2]
            );
            vector tipPoint
            (
                elementGeometry[nGeomPoints - 1][0][0],
                elementGeometry[nGeomPoints - 1][0][1],
                elementGeometry[nGeomPoints - 1][0][2]
            );

            // Outward root -> tip construction span
            vector surfaceSpanDirection = tipPoint - rootPoint;

            // A blade-root-frame surface (fem-shell/WindIO v2, frame f)
            // carries the prebend and the sweep itself, while the element
            // points above already include them: tip - root would count them
            // twice. Its construction span is the coned span only (the unit
            // radial direction rotated by the cone, then the azimuth of the
            // first element like the chord); the canonical frame keeps the
            // legacy tip - root span (Phase VI bitwise unchanged).
            if
            (
                bladeSubDict.getOrDefault<word>("surfaceFrame", "canonical")
             == "bladeRoot"
            )
            {
                surfaceSpanDirection = radialDirection_;
                rotateVector
                (
                    surfaceSpanDirection,
                    vector::zero,
                    azimuthalDirection_,
                    -coneAngleRadians
                );
                rotateVector
                (
                    surfaceSpanDirection,
                    vector::zero,
                    axis_,
                    degToRad(elementData[0][2] + azimuthalOffset)
                );
            }

            if (mag(surfaceSpanDirection) < SMALL)
            {
                FatalErrorInFunction
                    << "The blade surface construction span of " << bladeName
                    << " is degenerate: the root and tip element points "
                    << "coincide" << nl << exit(FatalError);
            }
            surfaceSpanDirection /= mag(surfaceSpanDirection);

            // Reference chord direction (trailing -> leading, before pitch)
            vector surfaceChordDirection
            (
                elementGeometry[0][3][0],
                elementGeometry[0][3][1],
                elementGeometry[0][3][2]
            );

            if (mag(surfaceChordDirection) < SMALL)
            {
                FatalErrorInFunction
                    << "The blade surface construction chord of " << bladeName
                    << " must be non-zero" << nl << exit(FatalError);
            }
            surfaceChordDirection /= mag(surfaceChordDirection);

            bladeSubDict.add("surfaceOrigin", origin_);
            bladeSubDict.add("surfaceSpanDirection", surfaceSpanDirection);
            bladeSubDict.add("surfaceChordDirection", surfaceChordDirection);

            if (debug)
            {
                Info<< "Surface construction frame for " << bladeName
                    << ": origin " << origin_
                    << ", span " << surfaceSpanDirection
                    << ", chord " << surfaceChordDirection << endl;
            }
        }

        // Add frontal area to list
        frontalArea = mathematical::pi*magSqr(maxRadius);
        frontalAreas[i] = frontalArea;

        if (debug)
        {
            Info<< "Converted element geometry:" << endl << elementGeometry
                << endl;
            Info<< "Frontal area from " << bladeName << ": " << frontalArea
                << endl;
        }

        bladeSubDict.add("elementGeometry", elementGeometry);
        bladeSubDict.add("initialVelocities", initialVelocities);
        bladeSubDict.add("dynamicStall", dynamicStallDict_);

        // Forward the additive rotational augmentation block (like
        // dynamicStall) and the radial geometry it needs into every blade
        // subdict, identically for both blades. Nothing is added when the
        // block is absent, so existing rotor dictionaries are unchanged.
        if (coeffs_.found("rotationalAugmentation"))
        {
            bladeSubDict.add
            (
                "rotationalAugmentation",
                coeffs_.subDict("rotationalAugmentation")
            );
            bladeSubDict.add("rotorRadius", rotorRadius_);
            bladeSubDict.add("rootRadius", elementData[0][1]);
        }
        bladeSubDict.add
        (
            "velocitySampleRadius",
            coeffs_.lookupOrDefault("velocitySampleRadius", 0.0)
        );
        bladeSubDict.add
        (
            "nVelocitySamples",
            coeffs_.lookupOrDefault("nVelocitySamples", 20)
        );
        bladeSubDict.add("selectionMode", coeffs_.lookup("selectionMode"));
        bladeSubDict.add("cellSet", coeffs_.lookup("cellSet"));

        // Do not write force from individual actuator line unless specified
        bladeSubDict.lookupOrAddDefault("writeForceField", false);

        dictionary dict;
        dict.add("actuatorLineSourceCoeffs", bladeSubDict);
        dict.add("type", "actuatorLineSource");
        dict.add("active", dict_.lookup("active"));

        actuatorLineSource* blade = new actuatorLineSource
        (
            name_ + "." + bladeName,
            modelType,
            dict,
            mesh_
        );

        blades_.set(i, blade);
    }

    // Frontal area is calculated using defined rotorRadius rather than
    // detected from elementData
    frontalArea_ = mathematical::pi*magSqr(rotorRadius_);
    Info<< "Frontal area of " << name_ << ": " << frontalArea_ << endl;
}


void Foam::fv::axialFlowTurbineALSource::createHub()
{
    int nElements;
    List<List<scalar> > elementData;
    dictionary hubSubDict = hubDict_;

    hubDict_.lookup("nElements") >> nElements;
    hubDict_.lookup("elementData") >> elementData;

    // Convert element data into actuator line element geometry
    label nGeomPoints = elementData.size();
    List<List<List<scalar> > > elementGeometry(nGeomPoints);
    List<vector> initialVelocities(nGeomPoints, vector::zero);

    forAll(elementData, j)
    {
        // Read hub element data
        scalar axialDistance = elementData[j][0];
        scalar height = elementData[j][1];
        scalar diameter = elementData[j][2];

        // Set sizes for actuatorLineSource elementGeometry lists
        elementGeometry[j].setSize(6);
        elementGeometry[j][0].setSize(3);
        elementGeometry[j][1].setSize(3);
        elementGeometry[j][2].setSize(1);
        elementGeometry[j][3].setSize(3);
        elementGeometry[j][4].setSize(1);
        elementGeometry[j][5].setSize(1);

        // Create geometry point for AL source at origin
        vector point = origin_;
        // Move along axis
        point += axialDistance*axis_;
        // Move along vertical direction
        point += height*verticalDirection_;

        elementGeometry[j][0][0] = point.x(); // x location of geom point
        elementGeometry[j][0][1] = point.y(); // y location of geom point
        elementGeometry[j][0][2] = point.z(); // z location of geom point

        // Set span directions
        elementGeometry[j][1][0] = verticalDirection_.x();
        elementGeometry[j][1][1] = verticalDirection_.y();
        elementGeometry[j][1][2] = verticalDirection_.z();

        // Set chord length
        elementGeometry[j][2][0] = diameter;

        // Set chord reference direction
        elementGeometry[j][3][0] = freeStreamDirection_.x();
        elementGeometry[j][3][1] = freeStreamDirection_.y();
        elementGeometry[j][3][2] = freeStreamDirection_.z();

        // Set chord mount
        elementGeometry[j][4][0] = 0.25;

        // Set pitch
        elementGeometry[j][5][0] = 0.0;
    }

    hubSubDict.add("elementGeometry", elementGeometry);
    hubSubDict.add("initialVelocities", initialVelocities);
    hubSubDict.add("fieldNames", coeffs_.lookup("fieldNames"));
    hubSubDict.add("profileData", profileData_);
    hubSubDict.add("freeStreamVelocity", freeStreamVelocity_);
    hubSubDict.add("selectionMode", coeffs_.lookup("selectionMode"));
    hubSubDict.add("cellSet", coeffs_.lookup("cellSet"));

    // Do not write force from individual actuator line unless specified
    hubSubDict.lookupOrAddDefault("writeForceField", false);

    dictionary dict;
    dict.add("actuatorLineSourceCoeffs", hubSubDict);
    dict.add("type", "actuatorLineSource");
    dict.add("active", dict_.lookup("active"));

    actuatorLineSource* hub = new actuatorLineSource
    (
        name_ + ".hub",
        "actuatorLineSource",
        dict,
        mesh_
    );

    hub_.set(hub);
}


void Foam::fv::axialFlowTurbineALSource::createTower()
{
    vector towerAxis = verticalDirection_;
    List<List<scalar> > elementData;
    dictionary towerSubDict = towerDict_;

    towerDict_.lookup("elementData") >> elementData;

    // Convert element data into actuator line element geometry
    label nGeomPoints = elementData.size();
    List<List<List<scalar> > > elementGeometry(nGeomPoints);
    List<vector> initialVelocities(nGeomPoints, vector::zero);

    forAll(elementData, j)
    {
        // Read tower element data
        scalar axialDistance = elementData[j][0];
        scalar height = elementData[j][1];
        scalar diameter = elementData[j][2];

        // Set sizes for actuatorLineSource elementGeometry lists
        elementGeometry[j].setSize(6);
        elementGeometry[j][0].setSize(3);
        elementGeometry[j][1].setSize(3);
        elementGeometry[j][2].setSize(1);
        elementGeometry[j][3].setSize(3);
        elementGeometry[j][4].setSize(1);
        elementGeometry[j][5].setSize(1);

        // Create geometry point for AL source at origin
        vector point = origin_;
        // Move along turbine axis
        point += axialDistance*axis_;
        // Move along tower axis according to height
        point += height*towerAxis;

        elementGeometry[j][0][0] = point.x(); // x location of geom point
        elementGeometry[j][0][1] = point.y(); // y location of geom point
        elementGeometry[j][0][2] = point.z(); // z location of geom point

        // Set span directions
        elementGeometry[j][1][0] = towerAxis.x(); // x component of span
        elementGeometry[j][1][1] = towerAxis.y(); // y component of span
        elementGeometry[j][1][2] = towerAxis.z(); // z component of span

        // Set chord length
        elementGeometry[j][2][0] = diameter;

        // Set chord reference direction
        elementGeometry[j][3][0] = freeStreamDirection_.x();
        elementGeometry[j][3][1] = freeStreamDirection_.y();
        elementGeometry[j][3][2] = freeStreamDirection_.z();

        // Set chord mount
        elementGeometry[j][4][0] = 0.25;

        // Set pitch
        elementGeometry[j][5][0] = 0.0;
    }

    towerSubDict.add("elementGeometry", elementGeometry);
    towerSubDict.add("initialVelocities", initialVelocities);
    towerSubDict.add("fieldNames", coeffs_.lookup("fieldNames"));
    towerSubDict.add("profileData", profileData_);
    towerSubDict.add("freeStreamVelocity", freeStreamVelocity_);
    towerSubDict.add("selectionMode", coeffs_.lookup("selectionMode"));
    towerSubDict.add("cellSet", coeffs_.lookup("cellSet"));

    // Do not write force from individual actuator line unless specified
    towerSubDict.lookupOrAddDefault("writeForceField", false);

    dictionary dict;
    dict.add("actuatorLineSourceCoeffs", towerSubDict);
    dict.add("type", "actuatorLineSource");
    dict.add("active", dict_.lookup("active"));

    actuatorLineSource* tower = new actuatorLineSource
    (
        name_ + ".tower",
        "actuatorLineSource",
        dict,
        mesh_
    );

    tower_.set(tower);
}


void Foam::fv::axialFlowTurbineALSource::createNacelle()
{
    dictionary nacelleSubDict = nacelleDict_;

    // Inherit the turbine's selection and field configuration
    nacelleSubDict.add("fieldNames", coeffs_.lookup("fieldNames"));
    nacelleSubDict.add("selectionMode", coeffs_.lookup("selectionMode"));
    nacelleSubDict.add("cellSet", coeffs_.lookup("cellSet"));

    // The nacelle is stationary: the reference incoming velocity is the
    // free-stream magnitude
    nacelleSubDict.add("referenceVelocity", mag(freeStreamVelocity_));

    // Do not write the nacelle force field unless specified
    nacelleSubDict.lookupOrAddDefault("writeForceField", false);

    dictionary dict;
    dict.add("nacelleSurfaceSourceCoeffs", nacelleSubDict);
    dict.add("type", "nacelleSurfaceSource");
    dict.add("active", dict_.lookup("active"));

    nacelle_.reset
    (
        new nacelleSurfaceSource
        (
            name_ + ".nacelle",
            "nacelleSurfaceSource",
            dict,
            mesh_
        )
    );
}


// Prandtl-type loss argument min(1, exp(numerator/sinPhi)) without the
// floating-point overflow of exp(+large) (or of a division by a vanishing
// sin(phi), as for a relative velocity lying in the rotor plane), which raises
// SIGFPE under FOAM_SIGFPE. The numerator is -(B/2)*(...) and is negative
// for a physical station. Whenever the legacy expression is finite the result
// is bit-identical: a positive exponent only ever yielded 1 after the min().
namespace
{
Foam::scalar glauertAcosArg
(
    const Foam::scalar numerator,
    const Foam::scalar sinPhi
)
{
    using namespace Foam;

    scalar expo = 0;
    if (mag(sinPhi) > VSMALL)
    {
        expo = numerator/sinPhi;
    }
    else if (numerator != 0)
    {
        // sin(phi) -> 0: the exponent diverges with the sign of the quotient
        // (a vanishing sin(phi) counts as positive)
        const bool negative = (numerator < 0) == (sinPhi >= 0);
        expo = negative ? -GREAT : GREAT;
    }

    return Foam::exp(min(expo, scalar(0)));
}
}


void Foam::fv::axialFlowTurbineALSource::calcEndEffects()
{
    if (debug)
    {
        Info<< "Calculating end effects for " << name_ << endl;
    }
    // Calculate rotor-level end effects correction
    scalar pi = Foam::constant::mathematical::pi;
    forAll(blades_, i)
    {
        forAll(blades_[i].elements(), j)
        {
            scalar rootDist = blades_[i].elements()[j].rootDistance();
            vector relVel = blades_[i].elements()[j].relativeVelocity();
            vector elementVel = blades_[i].elements()[j].velocity();
            if (debug)
            {
                Info<< "    rootDist: " << rootDist << endl;
                Info<< "    relVel: " << relVel << endl;
            }
            // Calculate angle between rotor plane and relative velocity
            scalar phi = pi/2.0;
            if (mag(relVel) > VSMALL)
            {
                vector elementVelDir = elementVel / mag(elementVel);
                scalar relVelOpElementVel = -elementVelDir & relVel;
                vector rotorPlaneDir = axis_;
                if ((freeStreamDirection_ & axis_) < 0)
                {
                    // Rotor plane normal should point in same direction
                    // as free stream velocity
                    rotorPlaneDir = -rotorPlaneDir;
                }
                scalar relVelRotorPlane = rotorPlaneDir & relVel;
                phi = atan2(relVelRotorPlane, relVelOpElementVel);
            }
            if (debug)
            {
                scalar phiDeg = Foam::radToDeg(phi);
                Info<< "    phi (degrees): " << phiDeg << endl;
            }
            // Calculate end effect factor for this element
            scalar f = 1.0;
            dictionary endEffectsCoeffs = endEffectsDict_.subOrEmptyDict
            (
                endEffectsModel_ + "Coeffs"
            );
            // [GlauertPrandtl] Prandtl-type tip and hub loss factor
            //     f = (2/pi) acos(exp(-(B/2)(1/r* - 1)/sin(phi)))   (tip)
            //     f = (2/pi) acos(exp(-(B/2)(r - rHub)/(rHub sin(phi))))
            //                                                       (hub)
            // Primary source NOT YET VERIFIED (no primary citation in this
            // repository). The formula is cited only as the form used by
            // NREL AeroDyn BEMT (BEMT.f90), not as a verified attribution to
            // Prandtl or Glauert. See REFERENCES.md, "Not yet verified".
            if (endEffectsModel_ == "Glauert")
            {
                if (endEffectsCoeffs.lookupOrDefault("tipEffects", true))
                {
                    scalar acosArg = glauertAcosArg
                    (
                        -nBlades_/2.0*(1.0/rootDist - 1),
                        sin(phi)
                    );
                    f = 2.0/pi*acos(min(1.0, acosArg));
                }
                if (endEffectsCoeffs.lookupOrDefault("rootEffects", false))
                {
                    // Prandtl hub loss. For this rotor the blade root station
                    // is the hub surface, so the blade-arc fraction `rootDist`
                    // recovers the local radius from the hub and rotor radii.
                    // AeroDyn builds the hub-loss constant as
                    // (B/2)*(r - rHub)/rHub (BEMT.f90 lines 244-246); the fork
                    // previously used the tip constant reflected about the
                    // mid radius, which no source supports.
                    if (hubRadius_ <= 0.0)
                    {
                        FatalErrorInFunction
                            << "The rotor-level end effects model `"
                            << endEffectsModel_ << "` on `" << name_
                            << "` is active with its root effect on, but "
                            << "`hubRadius` was not supplied (or is not "
                            << "positive) in the coefficients of `" << name_
                            << "`. The Prandtl hub loss is "
                            << "(B/2)*(r - rHub)/rHub and cannot be built "
                            << "without the hub surface radius rHub; set "
                            << "`hubRadius` in the "
                            << "axialFlowTurbineALSourceCoeffs dictionary "
                            << "of `" << name_
                            << "`. Refusing to invent a default."
                            << exit(FatalError);
                    }
                    const scalar rLocal =
                        hubRadius_ + rootDist*(rotorRadius_ - hubRadius_);
                    scalar acosArg = glauertAcosArg
                    (
                        -nBlades_/2.0*(rLocal - hubRadius_)/hubRadius_,
                        sin(phi)
                    );
                    f *= 2.0/pi*acos(min(1.0, acosArg));
                }
            }
            else if (endEffectsModel_ == "Shen")
            {
                // [Shen2005] W. Z. Shen, R. Mikkelsen, J. N. Sorensen, C. Bak,
                // "Tip loss corrections for wind turbine computations",
                // Wind Energy 8(4):457-475 (2005), doi:10.1002/we.153.
                // Tip-loss exponent factor g multiplying the Prandtl
                // exponent. Sign convention: the code computes
                //     g = exp(-c1 (B lambda - c2)) + 0.1
                // so c1 = +0.125 and c2 = 21 reproduce Shen 2005
                //     g = exp[-0.125 (B lambda - 21)] + 0.1.
                // The root factor below reflects the tip constant; it is not
                // a Shen formula (no source defines a Shen hub loss).
                scalar c1;
                endEffectsCoeffs.lookup("c1") >> c1;
                scalar c2;
                endEffectsCoeffs.lookup("c2") >> c2;
                scalar g = Foam::exp(-c1*(nBlades_*tipSpeedRatio_ - c2)) + 0.1;
                if (endEffectsCoeffs.lookupOrDefault("tipEffects", true))
                {
                    scalar acosArg = Foam::exp
                    (
                        -g*nBlades_/2.0*(1.0/rootDist - 1)/sin(phi)
                    );
                    f = 2.0/pi*acos(min(1.0, acosArg));
                }
                if (endEffectsCoeffs.lookupOrDefault("rootEffects", false))
                {
                    scalar tipDist = 1.0 - rootDist;
                    scalar acosArg = Foam::exp
                    (
                        -g*nBlades_/2.0*(1.0/tipDist - 1)/sin(phi)
                    );
                    f *= 2.0/pi*acos(min(1.0, acosArg));
                }
            }
            if (debug)
            {
                Info<< "    f: " << f << endl;
            }
            // Preserve the exact angle used above before calculateForce()
            // samples the next relative velocity. Both Glauert and Shen use it.
            blades_[i].elements()[j].setEndEffectFactor(f, Foam::radToDeg(phi));
        }
    }
}


// [DagSorensen2020] K. O. Dag, J. N. Sorensen, "A new tip correction for
// actuator line computations", Wind Energy 23(2):148-160 (2020),
// doi:10.1002/we.2419. Eqs. 15-19 (bound circulation and trailed-vortex
// geometry) and Eqs. 21-23 (Gaussian-regularised Biot-Savart induced
// velocity, Eq. 23) as implemented in this function.
void Foam::fv::axialFlowTurbineALSource::calcTipCorrection()
{
    if (!tipCorrectionActive_)
    {
        return;
    }

    if (debug)
    {
        Info<< "Calculating tip correction for " << name_ << endl;
    }

    const scalar pi = Foam::constant::mathematical::pi;

    // Rotor axis and the downstream direction (both unit vectors)
    const vector axisHat = axis_/mag(axis_);
    const vector downstream = freeStreamDirection_;

    // The prescribed-wake model is axial-flow only
    if (mag(mag(axisHat & downstream) - 1.0) > 1.0e-3)
    {
        WarningInFunction
            << "tipCorrection requires the free stream to be (anti)parallel "
            << "to the rotor axis. Disabling the correction for " << name_
            << endl;
        tipCorrectionActive_ = false;
        return;
    }

    // Wake azimuthal discretization
    const scalar dTheta = 2.0*pi*(wakeAzimuthStepDeg_/360.0);
    const label nSeg = label
    (
        Foam::max
        (
            scalar(1),
            std::round(wakeTurns_*360.0/wakeAzimuthStepDeg_)
        )
    );

    const label nB = nBlades_;

    // Sample the bound circulation and the local element geometry
    List<List<vector> > pointA(nB);
    List<List<scalar> > gammaA(nB);
    List<List<scalar> > epsA(nB);
    List<List<scalar> > uXA(nB);
    List<List<scalar> > uThetaA(nB);

    forAll(blades_, i)
    {
        const label nEl = blades_[i].elements().size();

        pointA[i].setSize(nEl);
        gammaA[i].setSize(nEl);
        epsA[i].setSize(nEl);
        uXA[i].setSize(nEl);
        uThetaA[i].setSize(nEl);

        forAll(blades_[i].elements(), j)
        {
            actuatorLineElement& e = blades_[i].elements()[j];

            const vector P = e.position();
            const vector rel = e.relativeVelocity();
            const vector bladeVel = e.velocity();
            const vector bladeDir = bladeVel/max(mag(bladeVel), VSMALL);

            pointA[i][j] = P;
            gammaA[i][j] =
                0.5*e.chordLength()*e.liftCoefficient()*mag(rel);
            epsA[i][j] = (tipCorrectionEpsilon_ > 0.0)
                ? tipCorrectionEpsilon_
                : e.projectionEpsilon();
            // Flow angle components (paper Eq. 3), in the blade-motion
            // convention of calcEndEffects; independent of the sign of axis_
            uXA[i][j] = rel & downstream;
            uThetaA[i][j] = -(bladeDir & rel);
        }
    }

    // The ALM cannot resolve loading structure finer than its own projection
    // width epsilon, so the trailing-vorticity derivative must be taken on the
    // kernel-filtered bound circulation: smooth Gamma(s) with a Gaussian of
    // width epsilon (the model's own resolution, not a case-specific choice).
    // Without this the discrete wake strengths jump wherever the sampled
    // circulation is discontinuous (e.g. a non-lifting hub placeholder or the
    // tip), and the mid-point sum of point vortices yields an unphysical
    // O(U-inf) near-field induction there.
    forAll(blades_, i)
    {
        const label nEl = gammaA[i].size();

        if (nEl < 2)
        {
            continue;
        }

        List<scalar> gammaSmooth(nEl, 0.0);

        for (label j = 0; j < nEl; j++)
        {
            const scalar eps = mag(epsA[i][j]);

            if (eps < VSMALL)
            {
                gammaSmooth[j] = gammaA[i][j];
                continue;
            }

            scalar wSum = 0.0;
            scalar gSum = 0.0;

            for (label k = 0; k < nEl; k++)
            {
                const scalar ds = mag(pointA[i][k] - pointA[i][j]);
                const scalar w = Foam::exp(-0.5*Foam::sqr(ds/eps));
                wSum += w;
                gSum += w*gammaA[i][k];
            }

            gammaSmooth[j] = gSum/max(wSum, VSMALL);
        }

        gammaA[i] = gammaSmooth;
    }

    // Build the vortex stations: p = 0..N, with the geometry interpolated
    // from the adjacent element centres and extrapolated at the two ends
    List<List<vector> > stationPoint(nB);
    List<List<scalar> > stationGammaW(nB);
    List<List<scalar> > stationEps(nB);
    List<List<scalar> > stationTanPhi(nB);
    List<List<label> > stationValid(nB);

    forAll(blades_, i)
    {
        const label nEl = pointA[i].size();
        const label nSt = nEl + 1;

        stationPoint[i].setSize(nSt);
        stationGammaW[i].setSize(nSt);
        stationEps[i].setSize(nSt);
        stationTanPhi[i].setSize(nSt);
        stationValid[i].setSize(nSt);

        for (label p = 0; p < nSt; p++)
        {
            // Element j sits at station coordinate j + 0.5; interpolate, or
            // extrapolate half a spacing at the two end stations
            scalar w0 = 0.5;
            scalar w1 = 0.5;
            label j0 = 0;
            label j1 = 0;
            if (nEl == 1)
            {
                w0 = 1.0;
                w1 = 0.0;
                j0 = 0;
                j1 = 0;
            }
            else if (p == 0)
            {
                w0 = 1.5;
                w1 = -0.5;
                j0 = 0;
                j1 = 1;
            }
            else if (p == nEl)
            {
                w0 = 1.5;
                w1 = -0.5;
                j0 = nEl - 1;
                j1 = nEl - 2;
            }
            else
            {
                w0 = 0.5;
                w1 = 0.5;
                j0 = p - 1;
                j1 = p;
            }

            const vector Pv = w0*pointA[i][j0] + w1*pointA[i][j1];
            const scalar epsV = w0*epsA[i][j0] + w1*epsA[i][j1];
            const scalar uXv = w0*uXA[i][j0] + w1*uXA[i][j1];
            const scalar uThv = w0*uThetaA[i][j0] + w1*uThetaA[i][j1];

            const vector rvec =
                (Pv - origin_) - ((Pv - origin_) & axisHat)*axisHat;
            const scalar rv = mag(rvec);

            const scalar phiV = Foam::atan2(uXv, uThv);

            stationPoint[i][p] = Pv;
            stationEps[i][p] = epsV;
            stationTanPhi[i][p] = rv*Foam::tan(phiV);

            // Gamma_w(p) = Gamma(p-1) - Gamma(p), closing at both ends
            const scalar gamPrev = (p == 0) ? 0.0 : gammaA[i][p-1];
            const scalar gamNext = (p == nEl) ? 0.0 : gammaA[i][p];
            stationGammaW[i][p] = gamPrev - gamNext;

            stationValid[i][p] = (epsV >= 0.0) and (mag(uThv) >= VSMALL);
        }
    }

    // Pre-build the straight wake segments. The sweep sign is derived from
    // the spin about the flow axis, NOT from the local blade motion. Empirical
    // finding (test_tip_correction): with the blade-motion flow angle of
    // Fix 1, the signed formula below gives the correct lag for BOTH the
    // upstream (axis -x) and axis-aligned (axis +x) conventions, because the
    // two rotors spin oppositely about the flow axis; the two mirrors are NOT
    // required to match (opposite wake handedness).
    const vector bladeVel0 = blades_[0].elements()[0].velocity();
    if (mag(bladeVel0) < VSMALL)
    {
        WarningInFunction
            << "tipCorrection: zero blade velocity; disabling for " << name_
            << endl;
        forAll(blades_, ib)
        {
            forAll(blades_[ib].elements(), jb)
            {
                blades_[ib].elements()[jb].setInducedVelocityCorrection
                (
                    vector::zero
                );
            }
        }
        tipCorrectionActive_ = false;
        return;
    }
    const scalar sweepSign = -Foam::sign(omega_*(axisHat & downstream));

    List<List<List<vector> > > segC(nB);
    List<List<List<vector> > > segDl(nB);

    forAll(blades_, i)
    {
        const label nSt = stationPoint[i].size();
        segC[i].setSize(nSt);
        segDl[i].setSize(nSt);

        for (label p = 0; p < nSt; p++)
        {
            segC[i][p].setSize(nSeg);
            segDl[i][p].setSize(nSeg);

            for (label k = 0; k < nSeg; k++)
            {
                segC[i][p][k] = vector::zero;
                segDl[i][p][k] = vector::zero;
            }

            if (!stationValid[i][p])
            {
                continue;
            }

            const vector Pv = stationPoint[i][p];
            const scalar advance = stationTanPhi[i][p];

            vector prev = Pv;
            for (label k = 1; k <= nSeg; k++)
            {
                vector stepPoint = Pv + scalar(k)*advance*dTheta*downstream;
                rotateVector
                (
                    stepPoint,
                    origin_,
                    axisHat,
                    sweepSign*scalar(k)*dTheta
                );

                segC[i][p][k-1] = 0.5*(prev + stepPoint);
                segDl[i][p][k-1] = stepPoint - prev;

                prev = stepPoint;
            }
        }
    }

    // Accumulate Eq. (23) of [DagSorensen2020] (Dag & Sorensen, Wind Energy
    // 23(2):148-160, 2020, doi:10.1002/we.2419) for every actuator point and
    // store the correction
    const scalar invFourPi = 1.0/(4.0*pi);

    forAll(blades_, i2)
    {
        forAll(blades_[i2].elements(), j2)
        {
            const vector Pact = pointA[i2][j2];

            vector acc = vector::zero;
            forAll(blades_, i)
            {
                const label nSt = stationPoint[i].size();
                for (label p = 0; p < nSt; p++)
                {
                    if (!stationValid[i][p])
                    {
                        continue;
                    }

                    const scalar gamW = stationGammaW[i][p];
                    const scalar epsV = stationEps[i][p];

                    for (label k = 0; k < nSeg; k++)
                    {
                        const vector d = Pact - segC[i][p][k];
                        const scalar dMag = mag(d);

                        acc += gamW*(segDl[i][p][k] ^ d)
                             / max(dMag*dMag*dMag, VSMALL)
                             * Foam::exp(-Foam::sqr(dMag/epsV));
                    }
                }
            }

            blades_[i2].elements()[j2].setInducedVelocityCorrection
            (
                invFourPi*acc
            );
        }
    }

    // Diagnostic dump (default off): one Info line per call on the master rank.
    // The correction is built from replicated geometry and circulation (design
    // D8), so the per-rank argmax is the global argmax. Reports the largest
    // |w_corr| over the whole rotor and the full state of the tip element (the
    // last element of the first blade).
    if (tipCorrectionDebug_ and Pstream::master())
    {
        scalar maxCorr = 0.0;
        label maxBladeI = -1;
        label maxElemJ = -1;
        vector maxCorrVec = vector::zero;

        forAll(blades_, i)
        {
            forAll(blades_[i].elements(), j)
            {
                const vector wc =
                    blades_[i].elements()[j].inducedVelocityCorrection();
                const scalar wcMag = mag(wc);

                if (wcMag > maxCorr)
                {
                    maxCorr = wcMag;
                    maxBladeI = i;
                    maxElemJ = j;
                    maxCorrVec = wc;
                }
            }
        }

        const label tipI = 0;
        const label tipJ = blades_[tipI].elements().size() - 1;
        actuatorLineElement& tip = blades_[tipI].elements()[tipJ];

        // phi = atan2(uX, uTheta) (paper Eq. 3), in degrees
        const scalar phiDeg =
            180.0/pi*Foam::atan2(uXA[tipI][tipJ], uThetaA[tipI][tipJ]);

        Info<< "tipCorrectionDebug t=" << mesh_.time().value()
            << " maxCorr=" << maxCorr
            << " maxBlade=" << maxBladeI
            << " maxElement=" << maxElemJ
            << " maxVector=" << maxCorrVec
            << " tipBlade=" << tipI
            << " tipElement=" << tipJ
            << " relVel=" << tip.relativeVelocity()
            << " vel=" << tip.velocity()
            << " uX=" << uXA[tipI][tipJ]
            << " uTheta=" << uThetaA[tipI][tipJ]
            << " phiDeg=" << phiDeg
            << " CL=" << tip.liftCoefficient()
            << " chord=" << tip.chordLength()
            << " eps=" << tip.projectionEpsilon()
            << " corr=" << tip.inducedVelocityCorrection()
            << endl;
    }
}


// * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * * //

Foam::fv::axialFlowTurbineALSource::axialFlowTurbineALSource
(
    const word& name,
    const word& modelType,
    const dictionary& dict,
    const fvMesh& mesh
)
:
    turbineALSource(name, modelType, dict, mesh),
    hasHub_(false),
    hasTower_(false),
    hasNacelle_(false),
    hubRadius_(-VGREAT),
    tipCorrectionActive_(false),
    tipCorrectionModel_("DagSorensen"),
    wakeTurns_(2),
    wakeAzimuthStepDeg_(2.0),
    tipCorrectionEpsilon_(0.0),
    verticalDirection_
    (
        coeffs_.lookupOrDefault("verticalDirection", vector(0, 0, 1))
    ),
    tipCorrectionDebug_(false)
{
    read(dict);
    createCoordinateSystem();
    createBlades();
    if (hasHub_)
    {
        createHub();
    }
    if (hasTower_)
    {
        createTower();
    }
    if (hasNacelle_)
    {
        createNacelle();
    }
    createOutputFile();

    // Rotate turbine to azimuthalOffset if necessary
    scalar azimuthalOffset = coeffs_.lookupOrDefault("azimuthalOffset", 0.0);
    rotate(degToRad(azimuthalOffset));

    // Tilt turbine to a static value if specified
    scalar tiltAngle = coeffs_.lookupOrDefault("tiltAngle", 0.0);
    tilt(degToRad(tiltAngle));
    
    // Yaw turbine to a static value if specified
    scalar yawAngle = coeffs_.lookupOrDefault("yawAngle", 0.0);
    yaw(degToRad(yawAngle));

    // Capture the FSI geometry reference now that all static transforms have
    // been applied (no-op when the FSI layer is off)
    forAll(blades_, i)
    {
        blades_[i].initializeFsiGeometry();
    }

    if (debug)
    {
        Info<< "axialFlowTurbineALSource created at time = " << time_.value()
            << endl;
    }
}


// * * * * * * * * * * * * * * * * Destructor  * * * * * * * * * * * * * * * //

Foam::fv::axialFlowTurbineALSource::~axialFlowTurbineALSource()
{}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

void Foam::fv::axialFlowTurbineALSource::rotate(scalar radians)
{
    if (debug)
    {
        Info<< "Rotating " << name_ << " " << radians << " radians"
            << endl << endl;
    }

    forAll(blades_, i)
    {
        blades_[i].rotate(origin_, axis_, radians);
        blades_[i].setSpeed(origin_, axis_, omega_);
    }

    if (hasHub_)
    {
        hub_->rotate(origin_, axis_, radians);
        hub_->setSpeed(origin_, axis_, omega_);
    }
}

void Foam::fv::axialFlowTurbineALSource::rotateBladesAndHub
(
    scalar radians,
    vector axis
)
{
    if (debug)
    {
        Info << "Rotating " << name_ << " " << radians << " radians"
             << endl;
        Info << "Rotation axis vector: (" << axis.x() << ", " << axis.y()
             << ", " << axis.z() << ")" << endl << endl;

    }

    // First, rotate axis
    rotateVector(axis_, vector::zero, axis, radians);

    // Second, rotate tilt axis
    rotateVector(tiltAxis_, vector::zero, axis, radians);

    // Third, rotate the blades
    forAll(blades_, i)
    {
        blades_[i].rotate(origin_, axis, radians);
    }

    // Fourth, rotate the hub
    if (hasHub_)
    {
        hub_->rotate(origin_, axis, radians);
    }
}

void Foam::fv::axialFlowTurbineALSource::tilt(scalar radians)
{
    if (debug)
    {
        Info<< "Tilting " << name_ << endl;
    }

    rotateBladesAndHub(radians, tiltAxis_);
}

void Foam::fv::axialFlowTurbineALSource::yaw(scalar radians)
{
    if (debug)
    {
        Info<< "Yawing " << name_ << endl;
    }

    rotateBladesAndHub(radians, verticalDirection_);
}


void Foam::fv::axialFlowTurbineALSource::addSup
(
    fvMatrix<vector>& eqn,
    const label fieldI
)
{
    // Rotate the turbine if time value has changed
    if (time_.value() != lastRotationTime_ || hasFsiRotor_)
    {
        rotate();
    }

    // Zero out force vector and field
    forceField_ *= dimensionedScalar("zero", forceField_.dimensions(), 0.0);
    force_ *= 0;

    // Check dimensions of force field and correct if necessary
    if (forceField_.dimensions() != eqn.dimensions()/dimVolume)
    {
        forceField_.dimensions().reset(eqn.dimensions()/dimVolume);
    }

    // Create local moment vector
    vector moment(vector::zero);

    if (endEffectsActive_ and endEffectsModel_ != "liftingLine")
    {
        // Calculate end effects based on current velocity field
        calcEndEffects();
    }

    if (tipCorrectionActive_)
    {
        // Calculate the induced-velocity tip correction
        calcTipCorrection();
    }

    // Add source for blade actuator lines
    forAll(blades_, i)
    {
        blades_[i].addSup(eqn, fieldI);
        forceField_ += blades_[i].forceField();
        force_ += blades_[i].force();
        bladeMoments_[i] = blades_[i].moment(origin_);
        moment += bladeMoments_[i];
    }

    if (hasHub_)
    {
        // Add source for hub actuator line
        hub_->addSup(eqn, fieldI);
        forceField_ += hub_->forceField();
        force_ += hub_->force();
        moment += hub_->moment(origin_);
    }

    if (hasTower_)
    {
        // Add source for tower actuator line
        tower_->addSup(eqn, fieldI);
        forceField_ += tower_->forceField();
        if (includeTowerDrag_)
        {
            force_ += tower_->force();
        }
    }

    if (hasNacelle_)
    {
        // Add source for tower actuator line
        nacelle_->addSup(eqn, fieldI);
        forceField_ += nacelle_->forceField();
        if (includeNacelleDrag_)
        {
            force_ += nacelle_->force();
        }
    }

    // Torque is the projection of the moment from all blades on the axis
    torque_ = moment & axis_;

    torqueCoefficient_ = torque_/(0.5*frontalArea_*rotorRadius_
                       * magSqr(freeStreamVelocity_));
    powerCoefficient_ = torqueCoefficient_*tipSpeedRatio_;
    dragCoefficient_ = force_ & freeStreamDirection_
                     / (0.5*frontalArea_*magSqr(freeStreamVelocity_));

    // Print performance to terminal
    printPerf();

    // Write performance data -- note this will write multiples if there are
    // multiple PIMPLE loops
    if (Pstream::master())
    {
        writePerf();
    }
}


void Foam::fv::axialFlowTurbineALSource::addSup
(
    const volScalarField& rho,
    fvMatrix<vector>& eqn,
    const label fieldI
)
{
    // Rotate the turbine if time value has changed
    if (time_.value() != lastRotationTime_ || hasFsiRotor_)
    {
        rotate();
    }

    // Zero out force vector and field
    forceField_ *= dimensionedScalar("zero", forceField_.dimensions(), 0.0);
    force_ *= 0;

    // Check dimensions of force field and correct if necessary
    if (forceField_.dimensions() != eqn.dimensions()/dimVolume)
    {
        forceField_.dimensions().reset(eqn.dimensions()/dimVolume);
    }

    // Create local moment vector
    vector moment(vector::zero);

    if (endEffectsActive_ and endEffectsModel_ != "liftingLine")
    {
        // Calculate end effects based on current velocity field
        calcEndEffects();
    }

    if (tipCorrectionActive_)
    {
        // Calculate the induced-velocity tip correction
        calcTipCorrection();
    }

    // Add source for blade actuator lines
    forAll(blades_, i)
    {
        blades_[i].addSup(rho, eqn, fieldI);
        forceField_ += blades_[i].forceField();
        force_ += blades_[i].force();
        bladeMoments_[i] = blades_[i].moment(origin_);
        moment += bladeMoments_[i];
    }

    if (hasHub_)
    {
        // Add source for hub actuator line
        hub_->addSup(rho, eqn, fieldI);
        forceField_ += hub_->forceField();
        force_ += hub_->force();
        moment += hub_->moment(origin_);
    }

    if (hasTower_)
    {
        // Add source for tower actuator line
        tower_->addSup(rho, eqn, fieldI);
        forceField_ += tower_->forceField();
        if (includeTowerDrag_)
        {
            force_ += tower_->force();
        }
    }

    if (hasNacelle_)
    {
        // Add source for tower actuator line
        nacelle_->addSup(rho, eqn, fieldI);
        forceField_ += nacelle_->forceField();
        if (includeNacelleDrag_)
        {
            force_ += nacelle_->force();
        }
    }

    // Torque is the projection of the moment from all blades on the axis
    torque_ = moment & axis_;

    scalar rhoRef;
    coeffs_.lookup("rhoRef") >> rhoRef;
    torqueCoefficient_ = torque_/(0.5*rhoRef*frontalArea_*rotorRadius_
                       * magSqr(freeStreamVelocity_));
    powerCoefficient_ = torqueCoefficient_*tipSpeedRatio_;
    dragCoefficient_ = force_ & freeStreamDirection_
                     / (0.5*rhoRef*frontalArea_*magSqr(freeStreamVelocity_));

    // Print performance to terminal
    printPerf();

    // Write performance data -- note this will write multiples if there are
    // multiple PIMPLE loops
    if (Pstream::master())
    {
        writePerf();
    }
}


void Foam::fv::axialFlowTurbineALSource::addSup
(
    fvMatrix<scalar>& eqn,
    const label fieldI
)
{
    // Rotate the turbine if time value has changed
    if (time_.value() != lastRotationTime_ || hasFsiRotor_)
    {
        rotate();
    }

    if (endEffectsActive_ and endEffectsModel_ != "liftingLine")
    {
        // Calculate end effects based on current velocity field
        calcEndEffects();
    }

    if (tipCorrectionActive_)
    {
        // Calculate the induced-velocity tip correction
        calcTipCorrection();
    }

    // Add scalar source term from blades
    forAll(blades_, i)
    {
        blades_[i].addSup(eqn, fieldI);
    }

    if (hasHub_)
    {
        // Add source for hub actuator line
        hub_->addSup(eqn, fieldI);
    }

    if (hasTower_)
    {
        // Add source for tower actuator line
        tower_->addSup(eqn, fieldI);
    }

    if (hasNacelle_)
    {
        // Add source for nacelle actuator line
        nacelle_->addSup(eqn, fieldI);
    }
}


void Foam::fv::axialFlowTurbineALSource::printCoeffs() const
{
    Info<< "Number of blades: " << nBlades_ << endl;
}


bool Foam::fv::axialFlowTurbineALSource::read(const dictionary& dict)
{
    if (cellSetOption::read(dict))
    {
        turbineALSource::read(dict);

        // Get hub information
        hubDict_ = coeffs_.subOrEmptyDict("hub");
        if (hubDict_.keys().size() > 0)
        {
            hasHub_ = true;
        }

        // Get tower information
        towerDict_ = coeffs_.subOrEmptyDict("tower");
        if (towerDict_.keys().size() > 0)
        {
            hasTower_ = true;
        }
        includeTowerDrag_ = towerDict_.lookupOrDefault
        (
            "includeInTotalDrag",
            false
        );

        // Get nacelle information
        nacelleDict_ = coeffs_.subOrEmptyDict("nacelle");
        if (nacelleDict_.keys().size() > 0)
        {
            hasNacelle_ = true;
        }
        includeNacelleDrag_ = nacelleDict_.lookupOrDefault
        (
            "includeInTotalDrag",
            false
        );

        // Read end effects subdictionary
        endEffectsDict_ = coeffs_.subOrEmptyDict("endEffects");
        endEffectsDict_.lookup("active") >> endEffectsActive_;
        endEffectsDict_.lookup("endEffectsModel") >> endEffectsModel_;

        // Rotor-level hub surface radius for the Prandtl hub loss. Negative
        // when `hubRadius` was not supplied; `calcEndEffects` then refuses to
        // invent a value when the root effect is on.
        hubRadius_ = coeffs_.lookupOrDefault("hubRadius", -VGREAT);

        // Read the tip correction subdictionary (additive, default off)
        dictionary tipCorrectionDict = coeffs_.subOrEmptyDict
        (
            "tipCorrection"
        );
        tipCorrectionActive_ = tipCorrectionDict.lookupOrDefault
        (
            "active",
            false
        );
        tipCorrectionModel_ = tipCorrectionDict.lookupOrDefault<word>
        (
            "model",
            "DagSorensen"
        );
        wakeTurns_ = tipCorrectionDict.lookupOrDefault<label>("wakeTurns", 2);
        wakeAzimuthStepDeg_ = tipCorrectionDict.lookupOrDefault
        (
            "wakeAzimuthalStep",
            2.0
        );
        tipCorrectionEpsilon_ = tipCorrectionDict.lookupOrDefault
        (
            "epsilon",
            0.0
        );
        tipCorrectionDebug_ = tipCorrectionDict.lookupOrDefault
        (
            "debug",
            false
        );
        if (tipCorrectionModel_ != "DagSorensen")
        {
            FatalIOErrorInFunction(tipCorrectionDict)
                << "Unknown tipCorrection model '"
                << tipCorrectionModel_
                << "'; only DagSorensen is registered"
                << exit(FatalIOError);
        }

        if (debug)
        {
            Info<< "Debugging on" << endl;
            Info<< "Axial-flow turbine properties:" << endl;
            printCoeffs();
        }

        return true;
    }
    else
    {
        return false;
    }
}


// ************************************************************************* //
