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

#include "actuatorLineElement.H"
#include "addToRunTimeSelectionTable.H"
#include "geometricOneField.H"
#include "fvMatrices.H"
#include "syncTools.H"
#include "unitConversion.H"
#include <limits>
#include <cmath>

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace fv
{
    defineTypeNameAndDebug(actuatorLineElement, 0);
    defineRunTimeSelectionTable(actuatorLineElement, dictionary);
}
}


// * * * * * * * * * * * * * * * * Selectors * * * * * * * * * * * * * * * * //

Foam::autoPtr<Foam::fv::actuatorLineElement>
Foam::fv::actuatorLineElement::New
(
    const word& name,
    const dictionary& dict,
    const fvMesh& mesh
)
{
    // Select the concrete element type from the dictionary, defaulting to
    // the base class so existing cases behave identically
    const word elementType =
        dict.lookupOrDefault<word>("elementType", actuatorLineElement::typeName);

    if (elementType == actuatorLineElement::typeName)
    {
        return autoPtr<actuatorLineElement>
        (
            new actuatorLineElement(name, dict, mesh)
        );
    }

    auto cstrIter = dictionaryConstructorTablePtr_->find(elementType);

    if (cstrIter == dictionaryConstructorTablePtr_->end())
    {
        FatalErrorIn("actuatorLineElement::New(const word&, const dictionary&, const fvMesh&)")
            << "Unknown actuator element type " << elementType
            << nl << nl
            << "Valid element types are :" << nl
            << dictionaryConstructorTablePtr_->sortedToc()
            << exit(FatalError);
    }

    return autoPtr<actuatorLineElement>(cstrIter()(name, dict, mesh));
}


// * * * * * * * * * * * * * Protected Member Functions  * * * * * * * * * * //

void Foam::fv::actuatorLineElement::read()
{
    // Parse dictionary
    dict_.lookup("position") >> position_;
    dict_.lookup("chordLength") >> chordLength_;
    dict_.lookup("chordDirection") >> chordDirection_;
    dict_.lookup("chordRefDirection") >> chordRefDirection_;
    dict_.lookup("chordMount") >> chordMount_;
    dict_.lookup("spanLength") >> spanLength_;
    dict_.lookup("spanDirection") >> spanDirection_;
    dict_.lookup("freeStreamVelocity") >> freeStreamVelocity_;
    freeStreamDirection_ = freeStreamVelocity_/mag(freeStreamVelocity_);
    dict_.lookup("rootDistance") >> rootDistance_;
    dict_.lookup("velocitySampleRadius") >> velocitySampleRadius_;
    dict_.lookup("nVelocitySamples") >> nVelocitySamples_;

    // Create dynamic stall model if found
    if (dict_.found("dynamicStall"))
    {
        dictionary dsDict = dict_.subDict("dynamicStall");
        word dsName;
        dsDict.lookup("dynamicStallModel") >> dsName;
        dynamicStall_ = dynamicStallModel::New
        (
            dsDict,
            dsName,
            mesh_.time(),
            profileData_
        );
        dsDict.lookup("active") >> dynamicStallActive_;
    }

    // Read the local radial geometry additively; absent keys keep the prior
    // behavior and leave the sentinels in place
    radius_ = dict_.lookupOrDefault("radius", -VGREAT);
    rotorRadius_ = dict_.lookupOrDefault("rotorRadius", -VGREAT);

    // Create the rotational augmentation switch if found (additive, default
    // off), mirroring the dynamicStall block read above
    if (dict_.found("rotationalAugmentation"))
    {
        const dictionary raDict = dict_.subDict("rotationalAugmentation");
        rotationalAugmentationActive_ = raDict.lookupOrDefault("active", false);
        word defaultModel = "DuSelig";
        rotationalAugmentationModel_ = raDict.lookupOrDefault<word>
        (
            "model",
            defaultModel
        );
        a_ = raDict.lookupOrDefault("a", 1.0);
        b_ = raDict.lookupOrDefault("b", 1.0);
        d_ = raDict.lookupOrDefault("d", 1.0);

        if
        (
            rotationalAugmentationModel_ != "DuSelig"
            and rotationalAugmentationModel_ != "Lindenburg"
            and rotationalAugmentationModel_ != "ChaviaropoulosHansen"
        )
        {
            FatalIOErrorInFunction(raDict)
                << "Unknown rotationalAugmentation model '"
                << rotationalAugmentationModel_
                << "'; registered models are DuSelig, Lindenburg and "
                << "ChaviaropoulosHansen"
                << exit(FatalIOError);
        }

        if (rotationalAugmentationModel_ == "ChaviaropoulosHansen")
        {
            chA_ = raDict.lookupOrDefault<scalar>("a", 2.2);
            chH_ = raDict.lookupOrDefault<scalar>("h", 1.0);
            chN_ = raDict.lookupOrDefault<scalar>("n", 4.0);
            localTwist_ = dict_.get<scalar>("localTwist");
            if
            (
                not std::isfinite(chA_) or chA_ < 0.0
                or not std::isfinite(chH_) or chH_ <= 0.0
                or not std::isfinite(chN_) or chN_ < 0.0
                or not std::isfinite(localTwist_) or mag(localTwist_) > 90.0
            )
            {
                FatalIOErrorInFunction(raDict)
                    << "ChaviaropoulosHansen requires finite a >= 0, h > 0, "
                    << "n >= 0 and localTwist in [-90, 90] degrees"
                    << exit(FatalIOError);
            }
        }

        if
        (
            rotationalAugmentationActive_
            and not (radius_ > 0.0 and rotorRadius_ > 0.0)
        )
        {
            WarningInFunction
                << "rotationalAugmentation active but radius/rotorRadius "
                << "absent; the correction is skipped" << endl;
            rotationalAugmentationActive_ = false;
        }
    }

    // Read flow curvature correction subdictionary
    if (dict_.found("flowCurvature"))
    {
        dictionary fcDict = dict_.subDict("flowCurvature");
        flowCurvatureActive_ = fcDict.lookupOrDefault("active", false);
        word defaultName = "none";
        flowCurvatureModelName_ = fcDict.lookupOrDefault
        (
            "flowCurvatureModel",
            defaultName
        );
    }

    // Read nu from object registry
    const dictionary& transportProperties = mesh_.lookupObject<IOdictionary>
    (
        "transportProperties"
    );
    dimensionedScalar nu;
    transportProperties.lookup("nu") >> nu;
    nu_ = nu.value();

    // Read writePerf switch
    dict_.lookup("writePerf") >> writePerf_;

    // Read projectElementForce switch: false suppresses only the strip
    // projection into the field (injected by the blade source when a blade
    // surface is configured); the force calculation and CSV stay active
    projectElementForce_ =
        dict_.lookupOrDefault("projectElementForce", true);

    if (debug)
    {
        Info<< "actuatorLineElement properties:" << endl;
        Info<< "Position: " << position_ << endl;
        Info<< "chordLength: " << chordLength_ << endl;
        Info<< "chordDirection: " << chordDirection_ << endl;
        Info<< "spanLength: " << spanLength_ << endl;
        Info<< "spanDirection: " << spanDirection_ << endl;
        Info<< "writePerf: " << writePerf_ << endl;
    }
}


void Foam::fv::actuatorLineElement::rotateVector
(
    vector& vectorToRotate,
    vector rotationPoint,
    vector axis,
    scalar radians
)
{
    // Declare and define the rotation matrix (from SOWFA)
    tensor RM;
    scalar angle = radians;
    RM.xx() = Foam::sqr(axis.x())
            + (1.0 - Foam::sqr(axis.x())) * Foam::cos(angle);
    RM.xy() = axis.x() * axis.y()
            * (1.0 - Foam::cos(angle)) - axis.z() * Foam::sin(angle);
    RM.xz() = axis.x() * axis.z()
            * (1.0 - Foam::cos(angle)) + axis.y() * Foam::sin(angle);
    RM.yx() = axis.x() * axis.y()
            * (1.0 - Foam::cos(angle)) + axis.z() * Foam::sin(angle);
    RM.yy() = Foam::sqr(axis.y())
            + (1.0 - Foam::sqr(axis.y())) * Foam::cos(angle);
    RM.yz() = axis.y() * axis.z()
            * (1.0 - Foam::cos(angle)) - axis.x() * Foam::sin(angle);
    RM.zx() = axis.x() * axis.z()
            * (1.0 - Foam::cos(angle)) - axis.y() * Foam::sin(angle);
    RM.zy() = axis.y() * axis.z()
            * (1.0 - Foam::cos(angle)) + axis.x() * Foam::sin(angle);
    RM.zz() = Foam::sqr(axis.z())
            + (1.0 - Foam::sqr(axis.z())) * Foam::cos(angle);

    // Rotation matrices make a rotation about the origin, so need to subtract
    // rotation point off the point to be rotated.
    vectorToRotate -= rotationPoint;

    // Perform the rotation.
    vectorToRotate = RM & vectorToRotate;

    // Return the rotated point to its new location relative to the rotation
    // point
    vectorToRotate += rotationPoint;
}


Foam::label Foam::fv::actuatorLineElement::findCell
(
    const point& location
)
{
    if (Pstream::parRun())
    {
        if (meshBoundBox_.containsInside(location))
        {
            if (debug)
            {
                Pout<< "Looking for cell containing " << location
                    << " inside bounding box:" << endl
                    << meshBoundBox_ << endl;
            }
            return mesh_.findCell(location);
        }
        else
        {
            if (debug)
            {
                Pout<< "Cell not inside " << meshBoundBox_ << endl;
            }
            return -1;
        }
    }
    else
    {
        return mesh_.findCell(location);;
    }
}


void Foam::fv::actuatorLineElement::setFsiGeometry
(
    const vector& position,
    const vector& chordDirection,
    const vector& spanDirection
)
{
    position_ = position;
    chordDirection_ = chordDirection;
    spanDirection_ = spanDirection;
}


void Foam::fv::actuatorLineElement::lookupCoefficients()
{
    liftCoefficient_ = profileData_.liftCoefficient(angleOfAttack_);
    dragCoefficient_ = profileData_.dragCoefficient(angleOfAttack_);
    momentCoefficient_ = profileData_.momentCoefficient(angleOfAttack_);
}


void Foam::fv::actuatorLineElement::correctRotationalAugmentation()
{
    // Dispatch to the selected model. Du-Selig below is the default and its
    // arithmetic is untouched; Lindenburg is the bounded incremental model.
    if (rotationalAugmentationModel_ == "Lindenburg")
    {
        correctLindenburgRotationalAugmentation();
        return;
    }

    if (rotationalAugmentationModel_ == "ChaviaropoulosHansen")
    {
        correctChaviaropoulosHansenRotationalAugmentation();
        return;
    }

    // Rotationally augmented (3D stall-delayed) blade-load correction.
    //
    // Formulation -- Du & Selig (1998), AIAA-98-0021:
    //
    //     CL,3D = CL,2D + fL*(CL,p - CL,2D)                         (Eq. 9)
    //     CD,3D = CD,2D - fD*(CD,2D - CD,0)                         (Eq. 10)
    //     fL = (1/2pi)[ (1.6(c/r)/0.1267)*(a - X_L)/(b + X_L) - 1 ] (Eq. 11)
    //     fD = (1/2pi)[ (1.6(c/r)/0.1267)*(a - X_D)/(b + X_D) - 1 ] (Eq. 12)
    //
    // Symbols:
    //
    //     CL,2D, CD,2D  static two-dimensional coefficients at the element's
    //                   angle of attack (looked up in calculateForce)
    //     CL,p = 2pi(alpha - alpha0)   potential-flow lift
    //     alpha0        zero-lift angle of attack
    //     CD,0          two-dimensional drag at zero angle of attack (the
    //                   paper's definition; mapped here to the polar's
    //                   zero-lift drag, a documented semantic mismatch)
    //     c/r          chordLength_/radius_     local chord over local radius
    //     R/r          rotorRadius_/radius_     rotor radius over local radius
    //     Lambda       Omega*R/sqrt(|U|^2 + (Omega*R)^2)   tip-speed ratio,
    //                   with R = rotorRadius_, U = freeStreamVelocity_
    //     X_L          (c/r)^((d/Lambda)(R/r))
    //     X_D          (c/r)^((d/(2 Lambda))(R/r))
    //     a, b, d       published constants, all equal to 1 (no calibration)
    //
    // Note the prefactor form: 1.6(c/r)/0.1267 multiplies the fraction
    // (a - X)/(b + X); a and b are the numerator/denominator constants, not
    // an exponent or multiplier of (c/r).
    //
    // Primary source: [DuSelig1998] Du & Selig, "A 3-D stall-delay model for
    // horizontal axis wind turbine performance prediction", AIAA-98-0021
    // (1998), doi:10.2514/6.1998-21, Eqs. 9-12. The prefactor
    // form above is the original formulation, independently reproduced by:
    //
    //   - NREL AirfoilPrep.py (Hansen/Ning), the NREL reference implementation
    //   - BYU CCBlade.jl (du.a/du.b/du.d, expon = d/(Lambda*rR))
    //   - [Munduate2002] Munduate (2002), PhD thesis, Univ. of Glasgow,
    //     Eq. 3.6 (title not verified)
    //   - [Cespedes2024] Cespedes, Bak & Zahle, "Limitations of lift
    //     correction models for thick airfoils in wind turbine roots",
    //     J. Phys.: Conf. Ser. 2767:022029 (2024),
    //     doi:10.1088/1742-6596/2767/2/022029, Eq. (3)
    //   - Li, Liu & Yang (2022), Energies 15(18):6533, Eqs. (21)-(22)
    //
    // Fidelity note: arXiv:1702.02108v4 (Yang & Sotiropoulos) prints a
    // *different*, split form -- (1.6(c/r)a - X)/(0.1267b + X) - 1 -- which
    // treats 1.6(c/r) and 0.1267 as numerator/denominator terms instead of a
    // prefactor. That printed form is a transcription error: it flips the sign
    // of fD over most of the blade and is inconsistent with the same author's
    // later peer-reviewed treatment (Energies 15:6533). This implementation
    // follows the primary source, not the preprint. Full evidence:
    // openspec/changes/rotational-augmentation/research-formulation-fidelity.md
    //
    // Outboard behaviour: as c/r -> 0 (near the tip) the prefactor vanishes and
    // fL -> -1/(2pi) ~ -0.159; fD likewise turns negative in a thin tip band.
    // That sign change is inherent to Du & Selig, not an artefact: the -1 and
    // the tip limit appear in every reproduction listed above. It is NOT
    // clamped -- no invented fL >= 0 gate or radial restriction. The citable
    // safeguard used by NREL/CCBlade is an angle-of-attack taper (a separate
    // change); this change pairs Du & Selig with the existing end-effect model
    // instead.
    //
    // The correction is defined relative to the profile's zero-lift reference.
    // A degenerate placeholder table (the Phase VI root `cylinder` has only
    // +/-180 deg) has no such reference; skip the correction rather than
    // fabricate one.
    if (not profileData_.hasZeroLiftReference())
    {
        return;
    }

    const scalar pi = Foam::constant::mathematical::pi;
    const scalar cOverR = chordLength_/radius_;
    const scalar ROverR = rotorRadius_/radius_;
    const scalar omegaR = omega_*rotorRadius_;
    const scalar lambda = omegaR/Foam::sqrt
    (
        magSqr(freeStreamVelocity_) + sqr(omegaR)
    );

    // Exponents (d/Lambda)(R/r) for fL and (d/(2 Lambda))(R/r) for fD; a = b =
    // d = 1 by default. The text-dump reading d*Lambda*R/r is a layout
    // artefact and is not used.
    const scalar xL = (d_/lambda)*ROverR;
    const scalar xD = (d_/(2.0*lambda))*ROverR;
    const scalar qL = Foam::pow(cOverR, xL);
    const scalar qD = Foam::pow(cOverR, xD);

    // Du-Selig Eqs. 11-12 (original prefactor form)
    const scalar fL = (1.0/(2.0*pi))
        *((1.6*cOverR/0.1267)*((a_ - qL)/(b_ + qL)) - 1.0);
    const scalar fD = (1.0/(2.0*pi))
        *((1.6*cOverR/0.1267)*((a_ - qD)/(b_ + qD)) - 1.0);

    // Du-Selig Eqs. 9-10, in place on the static coefficients
    const scalar alpha = degToRad(angleOfAttack_);
    const scalar alpha0 = degToRad(profileData_.zeroLiftAngleOfAttack());
    const scalar CLp = 2.0*pi*(alpha - alpha0);
    const scalar CD0 = profileData_.zeroLiftDragCoeff();

    liftCoefficient_ += fL*(CLp - liftCoefficient_);
    dragCoefficient_ -= fD*(dragCoefficient_ - CD0);
}


void Foam::fv::actuatorLineElement::correctChaviaropoulosHansenRotationalAugmentation()
{
    // [ChaviaropoulosHansen2000] P. K. Chaviaropoulos, M. O. L. Hansen,
    // J. Fluids Eng. 122(2):330-336 (2000), doi:10.1115/1.483261 (a = 2.2,
    // h = 1, n = 4).
    // [BurgosTafur2020] Original CH baseline, not the calibrated tables:
    // Burgos Tafur et al.,
    // Acta Mech. Sin. 36:306-319 (2020), DOI 10.1007/s10409-020-00949-0,
    // pp.307-308 Eqs.(1)-(4): fL = fD = a*(c/r)^h*cos(theta)^n,
    // a=2.2, h=1, n=4. The source names theta local twist; its passage does
    // not explicitly resolve pitch. Here theta EXCLUDES collective pitch.
    // Cl_inv uses the same 2*pi slope and polar alpha0 as Du-Selig, by
    // explicit model choice. Cd0 is instead polar Cd(alpha=0), NOT the
    // zero-lift drag used by Du-Selig; the drag increment has a PLUS sign.
    if (not profileData_.hasZeroLiftReference())
    {
        return;
    }

    const scalar factor = chA_*Foam::pow(chordLength_/radius_, chH_)
        *Foam::pow(Foam::cos(degToRad(localTwist_)), chN_);
    const scalar alpha = degToRad(angleOfAttack_);
    const scalar alpha0 = degToRad(profileData_.zeroLiftAngleOfAttack());
    const scalar inviscidLift = 2.0*Foam::constant::mathematical::pi*(alpha - alpha0);
    const scalar zeroAngleDrag = profileData_.dragCoefficient(0.0);

    liftCoefficient_ += factor*(inviscidLift - liftCoefficient_);
    dragCoefficient_ += factor*(dragCoefficient_ - zeroAngleDrag);
}


void Foam::fv::actuatorLineElement::correctLindenburgRotationalAugmentation()
{
    // Rotationally augmented (3D stall-delayed) blade-load correction,
    // Lindenburg form, applied as bounded increments to the static 2-D
    // coefficients in place.
    //
    // [Lindenburg2004] C. Lindenburg, "Modelling of rotational augmentation
    // based on engineering considerations and measurements", ECN-RX--04-131,
    // EWEC London 2004 (original not consulted; equations as transcribed in
    // [OuakkiArbaoui2023], doi:10.1063/5.0104437).
    //
    // Formulation -- Lindenburg, as transcribed by Ouakki & Arbaoui (2023),
    // "Verification, calibration, and validation of stall delay models using
    // NREL phase VI and MEXICO data", J. Renewable Sustainable Energy,
    // Eqs. (5)-(9):
    //
    //     dCL = 1.6(c/r)(cos phi)^2 [ f^2 cos(alpha_rot)
    //                                  + 0.25 cos(alpha_rot - alpha0) ]
    //     dCD = 1.6(c/r)(cos phi)^2 f^2 sin(alpha_rot)
    //     alpha_rot = alpha + (0.25/2pi) 1.6 (c/r) (cos phi)^2
    //
    // with CL,3D = CL,2D + dCL and CD,3D = CD,2D + dCD.
    //
    // Unlike Du-Selig, which blends toward the unbounded potential lift
    // CL,p = 2pi(alpha - alpha0) and so keeps inflating in deep stall, this
    // model adds increments whose magnitude is governed by (c/r)(cos phi)^2
    // and the separation factor f^2. Because f(alpha) falls as the section
    // separates, the increment self-limits (it is bounded by roughly
    // 1.6(c/r) above) instead of growing with alpha.
    //
    // Geometry: phi is the inflow angle from the rotor plane, so with the
    // already-computed planformNormal_ (set in calculateForce before this
    // hook) take V_N = relativeVelocity_ & planformNormal_ and
    // V_T = |relativeVelocity_ - V_N*planformNormal_|, giving
    // cos(phi) = V_T/|relativeVelocity_|. The rOmega/V_eff factor of Eq. (5)
    // is replaced by this cos(phi) form throughout, per the task contract.
    //
    // f(alpha) is the Beddoes-Leishman / Kirchhoff trailing-edge separation
    // factor, derived from the static polar itself (no invented constants).
    // Invert the Kirchhoff relation
    //
    //     CL,2D = CL,inv ((1 + sqrt(f))/2)^2,
    //     CL,inv = (dCL/dalpha)(alpha - alpha0):
    //
    //     ratio = clamp(CL,2D/max(CL,inv, VSMALL), 0, 1)
    //     r     = sqrt(ratio)
    //     f     = clamp((2 r - 1)^2, 0, 1)
    //
    // The inviscid slope dCL/dalpha is taken from the polar's linear region
    // via profileData_.liftCoeffSlope() (a least-squares CL fit over
    // [0, staticStallAngle/2], the same window as normalCoeffSlope).
    // normalCoeffSlope() returns dCN/dalpha, not dCL/dalpha, so it is NOT the
    // right quantity for the CL-form inversion above; the rationale is
    // recorded in odd/tasks/phasevi-lindenburg-design.md.
    //
    // Boundary guards:
    //   - alpha <= alpha0 (or a non-positive inviscid lift) means the section
    //     is on/inside the zero-lift line and cannot be separated; set f = 1
    //     (fully attached) rather than dividing by a non-positive CL,inv.
    //   - f is clamped to [0, 1] and the ratio to [0, 1], so a CL,2D above
    //     the inviscid line (measurement scatter) still yields f <= 1.
    //   - The degenerate-placeholder guard (no zero-lift reference in the
    //     polar) is shared with Du-Selig and skips the correction.
    if (not profileData_.hasZeroLiftReference())
    {
        return;
    }

    const scalar pi = Foam::constant::mathematical::pi;
    const scalar cOverR = chordLength_/radius_;

    // cos(phi) from the normal/tangential split of the relative velocity
    const scalar normalComponent = relativeVelocity_ & planformNormal_;
    const scalar tangentialComponent = mag
    (
        relativeVelocity_ - normalComponent*planformNormal_
    );
    const scalar relativeSpeed = mag(relativeVelocity_);
    const scalar cosPhi = tangentialComponent/Foam::max(relativeSpeed, VSMALL);
    const scalar cosPhi2 = Foam::sqr(cosPhi);

    const scalar alpha = degToRad(angleOfAttack_);
    const scalar alpha0 = degToRad(profileData_.zeroLiftAngleOfAttack());

    // Trailing-edge separation factor from the static polar (Kirchhoff)
    const scalar CLinv = profileData_.liftCoeffSlope()*(alpha - alpha0);

    scalar f = 1.0;
    if (CLinv > VSMALL)
    {
        const scalar ratio = Foam::min
        (
            Foam::max(liftCoefficient_/Foam::max(CLinv, VSMALL), 0.0),
            1.0
        );
        const scalar r = Foam::sqrt(ratio);
        f = Foam::min(Foam::max(Foam::sqr(2.0*r - 1.0), 0.0), 1.0);
    }

    const scalar alphaRot = alpha
        + (0.25/(2.0*pi))*1.6*cOverR*cosPhi2;

    const scalar dCL = 1.6*cOverR*cosPhi2
        *(Foam::sqr(f)*Foam::cos(alphaRot)
          + 0.25*Foam::cos(alphaRot - alpha0));
    const scalar dCD = 1.6*cOverR*cosPhi2*Foam::sqr(f)*Foam::sin(alphaRot);

    liftCoefficient_ += dCL;
    dragCoefficient_ += dCD;
}


Foam::scalar Foam::fv::actuatorLineElement::calcProjectionEpsilon()
{
    // Lookup Gaussian coeffs from profileData dict if present
    dictionary GaussianCoeffs = profileData_.dict().subOrEmptyDict
    (
        "GaussianCoeffs"
    );
    scalar chordFactor = GaussianCoeffs.lookupOrDefault("chordFactor", 0.25);
    scalar dragFactor = GaussianCoeffs.lookupOrDefault("dragFactor", 1.0);
    scalar meshFactor = GaussianCoeffs.lookupOrDefault("meshFactor", 2.0);

    // Provide ideal epsilon target for lift based on chord length
    scalar epsilonLift = chordFactor*chordLength_;

    // Epsilon based on drag/momentum thickness
    scalar epsilonDrag = dragFactor*dragCoefficient_*chordLength_/2.0;

    // Threshold is based on lift or drag, whichever is larger
    scalar epsilonThreshold = Foam::max(epsilonLift, epsilonDrag);

    scalar epsilon = VGREAT;
    scalar epsilonMesh = VGREAT;
    const scalarField& V = mesh_.V();
    label posCellI = findCell(position_);
    if (posCellI >= 0)
    {
        // Projection width based on local cell size (from Troldborg (2008));
        // chord and drag thresholds above: see [Jha2014] (Jha et al., J. Sol.
        // Energy Eng. 136(3):031003, 2014, doi:10.1115/1.4026252) for volume
        // force distribution guidelines
        epsilonMesh = 2.0*Foam::cbrt(V[posCellI]);
        epsilonMesh *= meshFactor; // Cell could have non-unity aspect ratio

        if (epsilonMesh > epsilonThreshold)
        {
            epsilon = epsilonMesh;
        }
        else
        {
            epsilon = epsilonThreshold;
        }
    }

    // Reduce epsilon over all processors
    reduce(epsilon, minOp<scalar>());

    // If epsilon is not reduced, position is not in the mesh
    if (not (epsilon < VGREAT))
    {
        // Raise fatal error since mesh size cannot be detected
        FatalErrorIn("void actuatorLineElement::applyForceField()")
            << "Position of " << name_  << " not found in mesh"
            << abort(FatalError);
    }

    if (debug)
    {
        reduce(epsilonMesh, minOp<scalar>());
        word epsilonMethod;
        if (epsilon == epsilonLift)
        {
            epsilonMethod = "lift-based";
        }
        else if (epsilon == epsilonDrag)
        {
            epsilonMethod = "drag-based";
        }
        else if (epsilon == epsilonMesh)
        {
            epsilonMethod = "mesh-based";
        }
        Info<< "    epsilon (" << epsilonMethod << "): " << epsilon << endl;
    }

    projectionEpsilon_ = epsilon;

    return epsilon;
}


void Foam::fv::actuatorLineElement::correctFlowCurvature
(
    scalar& angleOfAttackRad
)
{
    if (debug)
    {
        Info<< "    Correcting for flow curvature with "
            << flowCurvatureModelName_ << " model" << endl;
    }

    if (flowCurvatureModelName_ == "Goude")
    {
        angleOfAttackRad += omega_*chordLength_/(2*mag(relativeVelocity_));
    }
    else if (flowCurvatureModelName_ == "MandalBurton")
    {
        // Calculate relative velocity at leading and trailing edge
        vector relativeVelocityLE = inflowVelocity_ - velocityLE_;
        vector relativeVelocityTE = inflowVelocity_ - velocityTE_;

        // Calculate angle of attack at leading and trailing edge
        scalar alphaLE = asin((planformNormal_ & relativeVelocityLE)
                       / (mag(planformNormal_)*mag(relativeVelocityLE)));
        scalar alphaTE = asin((planformNormal_ & relativeVelocityTE)
                       / (mag(planformNormal_)*mag(relativeVelocityTE)));

        scalar beta = alphaTE - alphaLE;

        angleOfAttackRad += atan2((1.0 - cos(beta/2.0)), sin(beta/2.0));
    }
    else if (flowCurvatureModelName_ == "constantOffset")
    {
        dictionary fcDict = dict_.subDict("flowCurvature");
        dictionary coeffs = fcDict.subDict(flowCurvatureModelName_ + "Coeffs");
        scalar offsetDeg = 0.0;
        coeffs.lookup("offsetDeg") >> offsetDeg;
        angleOfAttackRad += degToRad(offsetDeg);
    }
}


void Foam::fv::actuatorLineElement::multiplyForceRho
(
    const volScalarField& rho
)
{
    // Lookup local density
    label cellI = findCell(position_);
    scalar localRho = VGREAT;
    if (cellI >= 0)
    {
        localRho = rho[cellI];
    }

    reduce(localRho, minOp<scalar>());
    forceVector_ *= localRho;
}


void Foam::fv::actuatorLineElement::applyForceField
(
    volVectorField& forceField
)
{
    // Calculate projection width
    scalar epsilon = calcProjectionEpsilon();
    scalar projectionRadius = (epsilon*Foam::sqrt(Foam::log(1.0/0.001)));

    // Apply force to the cells within the element's sphere of influence
    scalar sphereRadius = chordLength_ + projectionRadius;
    forAll(mesh_.cells(), cellI)
    {
        scalar dis = mag(mesh_.C()[cellI] - position_);
        if (dis <= sphereRadius)
        {
            scalar factor = Foam::exp(-Foam::sqr(dis/epsilon))
                          / (Foam::pow(epsilon, 3)
                          * Foam::pow(Foam::constant::mathematical::pi, 1.5));
            // forceField is opposite forceVector
            forceField[cellI] += -forceVector_*factor;
        }
    }

    if (debug)
    {
        Info<< "    sphereRadius: " << sphereRadius << endl;
    }
}


void Foam::fv::actuatorLineElement::calculateInflowVelocity
(
    const volVectorField& Uin
)
{
    // Find local flow velocity by interpolating to element location
    inflowVelocity_ = vector(VGREAT, VGREAT, VGREAT);
    vector inflowVelocityPoint = position_;
    interpolationCellPoint<vector> UInterp(Uin);
    
    // If the flow only is sampled in the center
    if (velocitySampleRadius_ <= 0.0)
    {
        label inflowCellI = findCell(inflowVelocityPoint);
        if (inflowCellI >= 0)
        {
            inflowVelocity_ = UInterp.interpolate
            (
                inflowVelocityPoint,
                inflowCellI
            );
        }

        // Reduce inflow velocity over all processors
        reduce(inflowVelocity_, minOp<vector>());
    }
    // If the flow is sampled by using a circle around position_
    else
    {
        // Circle radius should be normalized with epsilon
        scalar sampleRadius = calcProjectionEpsilon()*velocitySampleRadius_;

        // Unit vector in chordwise direction
        vector chordNormal = chordDirection_ / mag(chordDirection_);
        
        // Calculate mean value over all circle points
        vector velocitySum = vector(0.0, 0.0, 0.0);
        for (label point = 0; point < nVelocitySamples_; point++)
        {
            vector sampleVelocity = vector(VGREAT, VGREAT, VGREAT);

            // distribute the points evenly in terms of angular distance
            scalar pointAngle = Foam::constant::mathematical::pi * 2.0 * point/
                                nVelocitySamples_;
            scalar chordDist = sampleRadius * Foam::cos(pointAngle);
            scalar normalDist = sampleRadius * Foam::sin(pointAngle);
            vector samplePoint = inflowVelocityPoint +
                                 chordDist * chordNormal +
                                 normalDist * planformNormal_;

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
                FatalErrorIn("void actuatorLineElement::calculateForce()")
                    << "Inflow velocity point for " << name_
                    << " not found in mesh"
                    << abort(FatalError);
            }

            velocitySum = velocitySum + sampleVelocity;
        }

        // Set inflow Velocity as the mean value
        inflowVelocity_ = 1.0 / nVelocitySamples_ * velocitySum;
    }

    // If inflow velocity is not detected, position is not in the mesh
    if (not (inflowVelocity_[0] < VGREAT))
    {
        // Raise fatal error since inflow velocity cannot be detected
        FatalErrorIn("void actuatorLineElement::calculateForce()")
            << "Inflow velocity point for " << name_
            << " not found in mesh"
            << abort(FatalError);
    }
}


void Foam::fv::actuatorLineElement::createOutputFile()
{
    fileName dir;

    if (Pstream::parRun())
    {
        dir = mesh_.time().path()/"../postProcessing/actuatorLineElements"
            / mesh_.time().timeName();
    }
    else
    {
        dir = mesh_.time().path()/"postProcessing/actuatorLineElements"
            / mesh_.time().timeName();
    }

    if (not isDir(dir))
    {
        mkDir(dir);
    }

    outputFile_ = new OFstream(dir/name_ + ".csv");

    *outputFile_<< "time,root_dist,x,y,z,rel_vel_mag,Re,alpha_deg,"
                << "alpha_geom_deg,cl,cd,fx,fy,fz,end_effect_factor,"
                << "c_ref_t,c_ref_n,f_ref_t,f_ref_n,"
                << "end_effect_phi_deg,inflow_ref_angle_deg";
    if (nearTipActive_)
    {
        // Appended after the existing columns; absent when the option is off
        *outputFile_<< ",near_tip_f_cl,near_tip_d_over_c";
    }
    *outputFile_<< endl;
}


void Foam::fv::actuatorLineElement::writePerf()
{
    scalar time = mesh_.time().value();

    // write time,root_dist,x,y,z,rel_vel_mag,Re,alpha_deg,alpha_geom_deg,cl,cd,
    // fx,fy,fz,end_effect_factor,c_ref_t,c_ref_n,f_ref_t,f_ref_n,
    // end_effect_phi_deg,inflow_ref_angle_deg (NaN phi if not evaluated)
    *outputFile_<< time << "," << rootDistance_ << "," << position_.x() << ","
                << position_.y() << "," << position_.z() << ","
                << mag(relativeVelocity_) << "," << Re_ << "," << angleOfAttack_
                << "," << angleOfAttackGeom_ << "," << liftCoefficient_ << ","
                << dragCoefficient_ << "," << forceVector_.x() << ","
                << forceVector_.y() << "," << forceVector_.z() << ","
                << endEffectFactor_ << "," << tangentialRefCoefficient() << ","
                << normalRefCoefficient() << "," << tangentialRefForce() << ","
                << normalRefForce() << "," << endEffectPhiDeg_ << ","
                << inflowRefAngle();
    if (nearTipActive_)
    {
        *outputFile_<< "," << nearTipFCl_ << "," << nearTipDistance_;
    }
    *outputFile_<< endl;
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

Foam::fv::actuatorLineElement::actuatorLineElement
(
    const word& name,
    const dictionary& dict,
    const fvMesh& mesh
)
:
    dict_(dict),
    name_(name),
    mesh_(mesh),
    meshBoundBox_(mesh_.points(), false),
    planformNormal_(vector::zero),
    velocity_(vector::zero),
    forceVector_(vector::zero),
    relativeVelocity_(vector::zero),
    relativeVelocityGeom_(vector::zero),
    angleOfAttack_(0.0),
    angleOfAttackGeom_(0.0),
    liftCoefficient_(0.0),
    dragCoefficient_(0.0),
    momentCoefficient_(0.0),
    rotationalAugmentationActive_(false),
    rotationalAugmentationModel_("DuSelig"),
    a_(1.0),
    b_(1.0),
    d_(1.0),
    chA_(2.2),
    chH_(1.0),
    chN_(4.0),
    localTwist_(0.0),
    radius_(-VGREAT),
    rotorRadius_(-VGREAT),
    profileName_(dict.lookup("profileName")),
    debugLevel_(debug),
    profileData_(profileName_, dict.subDict("profileData"), debugLevel_),
    dynamicStallActive_(false),
    omega_(0.0),
    chordMount_(0.25),
    flowCurvatureActive_(false),
    flowCurvatureModelName_("none"),
    velocityLE_(vector::zero),
    velocityTE_(vector::zero),
    writePerf_(false),
    projectElementForce_(true),
    rootDistance_(0.0),
    endEffectFactor_(1.0),
    nearTipFCl_(dict.lookupOrDefault<scalar>("nearTipFCl", 0.0)),
    nearTipDistance_(dict.lookupOrDefault<scalar>("nearTipDistance", 0.0)),
    nearTipActive_(dict.found("nearTipFCl")),
    endEffectPhiDeg_(std::numeric_limits<scalar>::quiet_NaN()),
    inducedVelocityCorrection_(vector::zero),
    projectionEpsilon_(-VGREAT),
    addedMassActive_(dict.lookupOrDefault("addedMass", false)),
    addedMass_(mesh.time(), dict.lookupOrDefault("chordLength", 1.0), debugLevel_)
{
    meshBoundBox_.inflate(1e-6);
    read();
    if (writePerf_)
    {
        createOutputFile();
    }
}

// * * * * * * * * * * * * * * * * * Destructor  * * * * * * * * * * * * * * //

Foam::fv::actuatorLineElement::~actuatorLineElement()
{}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

const Foam::word& Foam::fv::actuatorLineElement::name() const
{
    return name_;
}


const Foam::scalar& Foam::fv::actuatorLineElement::chordLength() const
{
    return chordLength_;
}


const Foam::vector& Foam::fv::actuatorLineElement::chordDirection() const
{
    return chordDirection_;
}


const Foam::scalar& Foam::fv::actuatorLineElement::chordMount() const
{
    return chordMount_;
}


const Foam::dictionary& Foam::fv::actuatorLineElement::profileDict()
{
    return profileData_.dict();
}


const Foam::vector& Foam::fv::actuatorLineElement::spanDirection() const
{
    return spanDirection_;
}


const Foam::scalar& Foam::fv::actuatorLineElement::spanLength()
{
    return spanLength_;
}


const Foam::vector& Foam::fv::actuatorLineElement::position()
{
    return position_;
}


const Foam::vector& Foam::fv::actuatorLineElement::velocity()
{
    return velocity_;
}


const Foam::vector& Foam::fv::actuatorLineElement::relativeVelocity()
{
    return relativeVelocity_;
}


const Foam::vector& Foam::fv::actuatorLineElement::relativeVelocityGeom()
{
    return relativeVelocityGeom_;
}


const Foam::scalar& Foam::fv::actuatorLineElement::angleOfAttack()
{
    return angleOfAttack_;
}


const Foam::scalar& Foam::fv::actuatorLineElement::angleOfAttackGeom()
{
    return angleOfAttackGeom_;
}


const Foam::scalar& Foam::fv::actuatorLineElement::liftCoefficient()
{
    return liftCoefficient_;
}


const Foam::scalar& Foam::fv::actuatorLineElement::dragCoefficient()
{
    return dragCoefficient_;
}


const Foam::scalar& Foam::fv::actuatorLineElement::momentCoefficient()
{
    return momentCoefficient_;
}


Foam::scalar Foam::fv::actuatorLineElement::tangentialRefCoefficient()
{
    return profileData_.convertToCRT
    (
        liftCoefficient_,
        dragCoefficient_,
        inflowRefAngle()
    );
}


Foam::scalar Foam::fv::actuatorLineElement::tangentialRefForce()
{
    return 0.5 * chordLength_ * tangentialRefCoefficient()
        * magSqr(relativeVelocity_);
}


Foam::scalar Foam::fv::actuatorLineElement::normalRefCoefficient()
{
    return profileData_.convertToCRN
    (
        liftCoefficient_,
        dragCoefficient_,
        inflowRefAngle()
    );
}


Foam::scalar Foam::fv::actuatorLineElement::normalRefForce()
{
    return 0.5 * chordLength_ * normalRefCoefficient()
        * magSqr(relativeVelocity_);
}


Foam::scalar Foam::fv::actuatorLineElement::inflowRefAngle()
{
    // Calculate inflow velocity angle in degrees (AFTAL Phi)
    scalar arg =
        (-relativeVelocity_ & chordRefDirection_)
        / (mag(relativeVelocity_) * mag(chordRefDirection_));
    scalar inflowVelAngleRad =
        acos(sign(arg)*min(Foam::scalar(1.0), mag(arg)));
    return radToDeg(inflowVelAngleRad);
}


const Foam::scalar& Foam::fv::actuatorLineElement::rootDistance()
{
    return rootDistance_;
}


const Foam::vector& Foam::fv::actuatorLineElement::inducedVelocityCorrection() const
{
    return inducedVelocityCorrection_;
}


Foam::scalar Foam::fv::actuatorLineElement::projectionEpsilon() const
{
    return projectionEpsilon_;
}


void Foam::fv::actuatorLineElement::calculateForce
(
    const volVectorField& Uin
)
{
    scalar pi = Foam::constant::mathematical::pi;

    // Calculate vector normal to chord--span plane
    planformNormal_ = -chordDirection_ ^ spanDirection_;
    planformNormal_ /= mag(planformNormal_);

    if (debug)
    {
        Info<< "Calculating force contribution from actuatorLineElement "
            << name_ << endl;
        Info<< "    position: " << position_ << endl;
        Info<< "    chordDirection: " << chordDirection_ << endl;
        Info<< "    spanDirection: " << spanDirection_ << endl;
        Info<< "    elementVelocity: " << velocity_ << endl;
        Info<< "    planformNormal: " << planformNormal_ << endl;
    }

    // Find local flow velocity by interpolating to element location
    calculateInflowVelocity(Uin);

    // Subtract spanwise component of inflow velocity
    vector spanwiseVelocity = spanDirection_
                            * (inflowVelocity_ & spanDirection_)
                            / magSqr(spanDirection_);
    inflowVelocity_ -= spanwiseVelocity;

    // Add the rotor-level induced-velocity correction ([DagSorensen2020],
    // Wind Energy 23(2):148-160, doi:10.1002/we.2419, Eq. 23)
    inflowVelocity_ += inducedVelocityCorrection_;

    // Calculate relative velocity and Reynolds number
    relativeVelocity_ = inflowVelocity_ - velocity_;
    Re_ = mag(relativeVelocity_)*chordLength_/nu_;

    // Calculate angle of attack (radians)
    scalar arg =
        (planformNormal_ & relativeVelocity_)
        / (mag(planformNormal_) * mag(relativeVelocity_));
    scalar angleOfAttackRad = asin(sign(arg)*min(Foam::scalar(1.0), mag(arg)));
    scalar angleOfAttackUncorrected = radToDeg(angleOfAttackRad);
    relativeVelocityGeom_ = freeStreamVelocity_ - velocity_;
    scalar argGeom =
        (planformNormal_ & relativeVelocityGeom_)
        / (mag(planformNormal_) * mag(relativeVelocityGeom_));
    angleOfAttackGeom_ =
        asin(sign(argGeom)*min(Foam::scalar(1.0), mag(argGeom)));
    angleOfAttackGeom_ *= 180.0/pi;

    // Apply flow curvature correction to angle of attack
    if (flowCurvatureActive_)
    {
        correctFlowCurvature(angleOfAttackRad);
    }

    // Calculate angle of attack in degrees
    angleOfAttack_ = radToDeg(angleOfAttackRad);

    // Update Reynolds number of profile data
    profileData_.updateRe(Re_);

    // Lookup lift and drag coefficients
    lookupCoefficients();

    // Apply the Du-Selig rotational augmentation in place, after the static
    // lookup and before dynamic stall, added mass and the end-effect factor,
    // so every downstream stage consumes the corrected coefficients
    if (rotationalAugmentationActive_)
    {
        correctRotationalAugmentation();
    }

    if (debug)
    {
        Info<< "    inflowVelocity: " << inflowVelocity_ << endl;
        Info<< "    relativeVelocity: " << relativeVelocity_ << endl;
        Info<< "    Reynolds number: " << Re_ << endl;
        Info<< "    Geometric angle of attack (degrees): "
            << angleOfAttackGeom_ << endl;
        Info<< "    Angle of attack (uncorrected, degrees): "
            << angleOfAttackUncorrected << endl;
        Info<< "    Angle of attack (corrected, degrees): "
            << angleOfAttack_ << endl;
    }

    // Correct coefficients with dynamic stall model
    if (dynamicStallActive_)
    {
        dynamicStall_->correct
        (
            mag(relativeVelocity_),
            angleOfAttack_,
            liftCoefficient_,
            dragCoefficient_,
            momentCoefficient_
        );
    }

    // Correct for added mass effects
    if (addedMassActive_)
    {
        addedMass_.correct
        (
            liftCoefficient_,
            dragCoefficient_,
            momentCoefficient_,
            degToRad(angleOfAttack_),
            mag(chordDirection_ & relativeVelocity_),
            mag(planformNormal_ & relativeVelocity_)
        );
    }

    // Near-tip virtual-camber correction ([Trigaux2024], F_Cl only):
    // applied to the polar lift before the end-effect factor and the force,
    // so the Dag & Sorensen circulation 0.5 c cl |Urel| uses the corrected cl.
    // Drag is untouched. Absent => nearTipActive_ false => unchanged.
    if (nearTipActive_)
    {
        liftCoefficient_ *= (1.0 - nearTipFCl_);
    }

    // Apply end effect correction factor to lift coefficient
    liftCoefficient_ *= endEffectFactor_;

    // Calculate force per unit density
    scalar area = chordLength_ * spanLength_;
    scalar magSqrU = magSqr(relativeVelocity_);
    scalar lift = 0.5*area*liftCoefficient_*magSqrU;
    scalar drag = 0.5*area*dragCoefficient_*magSqrU;
    vector liftDirection = relativeVelocity_ ^ spanDirection_;
    liftDirection /= mag(liftDirection);
    vector dragDirection = relativeVelocity_/mag(relativeVelocity_);
    forceVector_ = lift*liftDirection + drag*dragDirection;

    if (debug)
    {
        Info<< "    liftDirection: " << liftDirection << endl;
        Info<< "    dragDirection: " << dragDirection << endl;
        Info<< "    force (per unit density): " << forceVector_ << endl;
    }
}


void Foam::fv::actuatorLineElement::rotate
(
    vector rotationPoint,
    vector axis,
    scalar radians,
    bool rotateVelocity=true
)
{
    // Declare and define the rotation matrix (from SOWFA)
    tensor RM;
    scalar angle = radians;
    RM.xx() = Foam::sqr(axis.x())
            + (1.0 - Foam::sqr(axis.x())) * Foam::cos(angle);
    RM.xy() = axis.x() * axis.y()
            * (1.0 - Foam::cos(angle)) - axis.z() * Foam::sin(angle);
    RM.xz() = axis.x() * axis.z()
            * (1.0 - Foam::cos(angle)) + axis.y() * Foam::sin(angle);
    RM.yx() = axis.x() * axis.y()
            * (1.0 - Foam::cos(angle)) + axis.z() * Foam::sin(angle);
    RM.yy() = Foam::sqr(axis.y())
            + (1.0 - Foam::sqr(axis.y())) * Foam::cos(angle);
    RM.yz() = axis.y() * axis.z()
            * (1.0 - Foam::cos(angle)) - axis.x() * Foam::sin(angle);
    RM.zx() = axis.x() * axis.z()
            * (1.0 - Foam::cos(angle)) - axis.y() * Foam::sin(angle);
    RM.zy() = axis.y() * axis.z()
            * (1.0 - Foam::cos(angle)) + axis.x() * Foam::sin(angle);
    RM.zz() = Foam::sqr(axis.z())
            + (1.0 - Foam::sqr(axis.z())) * Foam::cos(angle);

    if (debug)
    {
        Info<< "Rotating actuatorLineElement: " << name_ << endl;
        Info<< "Rotation point: " << rotationPoint << endl;
        Info<< "Rotation axis: " << axis << endl;
        Info<< "Rotation angle (radians): " << radians << endl;
        Info<< "Rotation matrix:" << endl << RM << endl;
        Info<< "Initial position: " << position_ << endl;
        Info<< "Initial chordDirection: " << chordDirection_ << endl;
        Info<< "Initial spanDirection: " << spanDirection_ << endl;
        Info<< "Initial velocity: " << velocity_ << endl;
    }

    // Rotation matrices make a rotation about the origin, so need to subtract
    // rotation point off the point to be rotated.
    vector point = position_;
    point -= rotationPoint;

    // Perform the rotation.
    point = RM & point;

    // Return the rotated point to its new location relative to the rotation
    // point
    point += rotationPoint;

    // Set the position of the element
    position_ = point;

    // Rotate the span and chord vectors of the element
    chordDirection_ = RM & chordDirection_;
    spanDirection_ = RM & spanDirection_;

    // Rotate the element's velocity vector if specified
    if (rotateVelocity)
    {
        velocity_ = RM & velocity_;
        chordRefDirection_ = RM & chordRefDirection_;
    }

    if (debug)
    {
        Info<< "Final position: " << position_ << endl;
        Info<< "Final chordDirection: " << chordDirection_ << endl;
        Info<< "Final chordRefDirection: " << chordRefDirection_ << endl;
        Info<< "Final spanDirection: " << spanDirection_ << endl;
        Info<< "Final velocity: " << velocity_ << endl << endl;
    }
}


void Foam::fv::actuatorLineElement::pitch
(
    scalar radians,
    scalar chordFraction
)
{
    // The pivot lies (chordMount - chordFraction) chords from position_ along
    // the chord line: the offset is a fraction of the chord, so it is scaled
    // by the chord length (metres) and the unit chord direction, the same
    // point actuatorSurfaceElement and bladeSurfaceSource use
    vector rotationPoint = position_;
    rotationPoint +=
        (chordDirection_/mag(chordDirection_))
       *((chordMount_ - chordFraction)*chordLength_);
    rotate(rotationPoint, spanDirection_, radians, false);
}


void Foam::fv::actuatorLineElement::translate(vector translationVector)
{
    position_ += translationVector;
}


void Foam::fv::actuatorLineElement::setVelocity(vector velocity)
{
    if (debug)
    {
        Info<< "Changing velocity of " << name_ << " from "
            << velocity_ << " to " << velocity << endl << endl;
    }
    velocity_ = velocity;
}


void Foam::fv::actuatorLineElement::setSpeed(scalar speed)
{
    if (mag(velocity_) > 0)
    {
        velocity_ /= mag(velocity_);
        velocity_ *= speed;
    }
}


void Foam::fv::actuatorLineElement::setSpeed
(
    vector point,
    vector axis,
    scalar omega
)
{
    if (debug)
    {
        Info<< "Setting speed of " << name_ << " from rotation" << endl;
        Info<< "    Initial velocity: " << velocity_ << endl;
    }

    // First find radius from axis to element position -- formula from
    // http://mathworld.wolfram.com/Point-LineDistance3-Dimensional.html
    vector point2 = point + axis;
    scalar radius = mag((position_ - point) ^ (position_ - point2))
                  / mag(point2 - point);
    scalar speed = omega*radius;

    // setSpeed(scalar) rescales the current direction, so a zero velocity
    // (rotor started at rest, or an omega that is published after
    // construction) would stay zero for ever. Only in that case, and only
    // when a non-zero speed is requested, recover the direction from the
    // geometry: right-handed rotation about the axis, v ~ axis ^ r. A
    // non-zero velocity, and every zero-speed request, are untouched
    if (mag(velocity_) == 0 && speed != 0)
    {
        const vector tangent = axis ^ (position_ - point);

        if (mag(tangent) > SMALL)
        {
            velocity_ = tangent/mag(tangent);
        }
    }

    setSpeed(speed);

    scalar angleLE = 0.0;
    scalar angleTE = 0.0;
    if (radius > 0.0)
    {
        // Set velocity at leading edge
        scalar radiusLE = sqrt(magSqr(0.25*chordLength_) + magSqr(radius));
        angleLE = atan2(0.25*chordLength_, radius);
        velocityLE_ = velocity_*radiusLE/radius;
        rotateVector(velocityLE_, vector::zero, spanDirection_, angleLE);

        // Set velocity at trailing edge
        scalar radiusTE = sqrt(magSqr(0.75*chordLength_) + magSqr(radius));
        angleTE = atan2(-0.75*chordLength_, radius);
        velocityTE_ = velocity_*radiusTE/radius;
        rotateVector(velocityTE_, vector::zero, spanDirection_, angleTE);
    }

    // Also set omega for flow curvature correction
    setOmega(omega);

    if (debug)
    {
        Info<< "    Radius: " << radius << endl;
        Info<< "    Final velocity: " << velocity_ << endl;
        Info<< "    Leading edge velocity: " << velocityLE_ << endl;
        Info<< "    Trailing edge velocity: " << velocityTE_ << endl;
        Info<< "    Leading edge velocity angle (radians): "
            << angleLE << endl;
        Info<< "    Trailing edge velocity angle (radians): "
            << angleTE << endl;
    }
}


void Foam::fv::actuatorLineElement::scaleVelocity(scalar scale)
{
    velocity_ *= scale;
}


const Foam::vector& Foam::fv::actuatorLineElement::force()
{
    return forceVector_;
}


Foam::vector Foam::fv::actuatorLineElement::moment(vector point)
{
    // Calculate radius vector
    vector radius = position_ - point;
    vector moment = radius ^ forceVector_;
    vector pitchingMoment = 0.5*chordLength_*chordLength_*spanLength_
                          * momentCoefficient_*magSqr(relativeVelocity_)
                          * spanDirection_;
    return moment + pitchingMoment;
}


void Foam::fv::actuatorLineElement::addSup
(
    fvMatrix<vector>& eqn,
    volVectorField& forceField
)
{
    volVectorField forceFieldI
    (
        IOobject
        (
            "force." + name_,
            mesh_.time().timeName(),
            mesh_
        ),
        mesh_,
        dimensionedVector
        (
            "zero",
            forceField.dimensions(),
            vector::zero
        )
    );

    const volVectorField& Uin(eqn.psi());
    calculateForce(Uin);

    // Strip projection is suppressed when a blade surface distributes the
    // force instead (adds zero to forceField, keeping force()/CSV active)
    if (projectElementForce_)
    {
        applyForceField(forceFieldI);
    }
    else
    {
        // The projection width is still needed by the Dag & Sorensen tip
        // correction (epsilon 0 reads projectionEpsilon()); it was only ever
        // computed inside applyForceField, so with a blade surface it stayed
        // -VGREAT. Pure read of the mesh and the element state: it changes
        // neither the force nor the field.
        calcProjectionEpsilon();
    }

    // Add force to total actuator line force
    forceField += forceFieldI;

    // Write performance to file
    if (writePerf_ and Pstream::master())
    {
        writePerf();
    }
}


void Foam::fv::actuatorLineElement::addSup
(
    const volScalarField& rho,
    fvMatrix<vector>& eqn,
    volVectorField& forceField
)
{
    volVectorField forceFieldI
    (
        IOobject
        (
            "force." + name_,
            mesh_.time().timeName(),
            mesh_
        ),
        mesh_,
        dimensionedVector
        (
            "zero",
            forceField.dimensions()/rho.dimensions(),
            vector::zero
        )
    );

    const volVectorField& Uin(eqn.psi());
    calculateForce(Uin);

    // Strip projection is suppressed when a blade surface distributes the
    // force instead (adds zero to forceField, keeping force()/CSV active)
    if (projectElementForce_)
    {
        applyForceField(forceFieldI);
    }
    else
    {
        // The projection width is still needed by the Dag & Sorensen tip
        // correction (epsilon 0 reads projectionEpsilon()); it was only ever
        // computed inside applyForceField, so with a blade surface it stayed
        // -VGREAT. Pure read of the mesh and the element state: it changes
        // neither the force nor the field.
        calcProjectionEpsilon();
    }

    // Multiply force vector by local density
    multiplyForceRho(rho);

    // Multiply this element's force field by density field
    forceFieldI *= rho;

    // Add force to total actuator line force
    forceField += forceFieldI;

    // Write performance to file
    if (writePerf_ and Pstream::master())
    {
        writePerf();
    }
}


void Foam::fv::actuatorLineElement::addTurbulence
(
    fvMatrix<scalar>& eqn,
    word fieldName
)
{
    volScalarField turbulence
    (
        IOobject
        (
            "turbulence." + name_,
            mesh_.time().timeName(),
            mesh_,
            IOobject::NO_READ,
            IOobject::NO_WRITE
        ),
        mesh_,
        dimensionedScalar
        (
            "zero",
            eqn.dimensions()/dimVolume,
            0.0
        )
    );

    // Calculate projection radius
    scalar epsilon = calcProjectionEpsilon();
    scalar projectionRadius = (epsilon*Foam::sqrt(Foam::log(1.0/0.001)));

    // Calculate TKE injection rate
    scalar k = 0.1*mag(dragCoefficient_);

    // Add turbulence to the cells within the element's sphere of influence
    scalar sphereRadius = chordLength_ + projectionRadius;
    forAll(mesh_.cells(), cellI)
    {
        scalar dis = mag(mesh_.C()[cellI] - position_);
        if (dis <= sphereRadius)
        {
            scalar factor = Foam::exp(-Foam::sqr(dis/epsilon))
                          / (Foam::pow(epsilon, 3)
                          * Foam::pow(Foam::constant::mathematical::pi, 1.5));
            if (fieldName == "k")
            {
                turbulence[cellI] = factor*k;
            }
            else if (fieldName == "epsilon")
            {
                turbulence[cellI] = factor*Foam::pow(k, 1.5)
                                  * 0.09/(chordLength_/10.0);
            }
        }
    }

    eqn += turbulence;
}


void Foam::fv::actuatorLineElement::setDynamicStallActive(bool active)
{
    dynamicStallActive_ = active;
}


void Foam::fv::actuatorLineElement::setOmega(scalar omega)
{
    omega_ = omega;
}


void Foam::fv::actuatorLineElement::setEndEffectFactor(scalar factor)
{
    setEndEffectFactor(factor, std::numeric_limits<scalar>::quiet_NaN());
}


void Foam::fv::actuatorLineElement::setEndEffectFactor
(
    scalar factor,
    scalar phiDeg
)
{
    endEffectFactor_ = factor;
    endEffectPhiDeg_ = phiDeg;
}


void Foam::fv::actuatorLineElement::setInducedVelocityCorrection
(
    const vector& correction
)
{
    inducedVelocityCorrection_ = correction;
}


void Foam::fv::actuatorLineElement::setVelocitySampleRadius(scalar radius)
{
    velocitySampleRadius_ = radius;
}


void Foam::fv::actuatorLineElement::setNVelocitySamples(label nSamples)
{
    nVelocitySamples_ = nSamples;
}


// ************************************************************************* //
