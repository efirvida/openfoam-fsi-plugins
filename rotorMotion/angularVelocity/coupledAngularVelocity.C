/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     |
    \\  /    A nd           | www.openfoam.com
     \\/     M anipulation  |
-------------------------------------------------------------------------------
    Copyright (C) 2024-2026 OpenFOAM Foundation
    Copyright (C) 2024-2026 Contributors to the rotorMotion library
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

#include "coupledAngularVelocity.H"
#include "rotorAngleField.H"
#include "addToRunTimeSelectionTable.H"
#include "Time.H"
#include "mathematicalConstants.H"

// * * * * * * * * * * * * * * Static Data Members * * * * * * * * * * * * * //

namespace Foam
{
namespace Function1Types
{
    defineTypeNameAndDebug(coupledAngularVelocity, 0);

    // Register coupledAngularVelocity as a scalar Function1 via the FieldFunction1 wrapper
    // so that OpenFOAM's run-time selection table can instantiate it from a
    // dictionary entry.  There is no single macro for this combination, so the
    // table entry is added manually using the same pattern that
    // makeScalarFunction1 / makeFunction1 would expand to internally.
    Function1<scalar>::adddictionaryConstructorToTable
        <FieldFunction1<coupledAngularVelocity>>
        addcoupledAngularVelocityscalarConstructorToTable_;
}
}


// * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * * //

void Foam::Function1Types::coupledAngularVelocity::read(const dictionary& dict)
{
    fieldName_ = dict.getOrDefault<word>("fieldName", "omega");

    if (fieldName_.empty())
    {
        FatalErrorInFunction
            << "fieldName cannot be empty"
            << exit(FatalError);
    }

    angleFieldName_.clear();

    if (dict.readIfPresent("angleFieldName", angleFieldName_))
    {
        if
        (
            angleFieldName_.empty()
         || angleFieldName_ == fieldName_
         || angleFieldName_ == "preciceOmegaAngle." + fieldName_
        )
        {
            FatalIOErrorInFunction(dict)
                << "angleFieldName '" << angleFieldName_ << "' must be a"
                << " non-empty name other than the omega field and the stored"
                << " angle"
                << exit(FatalIOError);
        }
    }

    // dict is the parent dictionary when there is no omegaCoeffs
    for (const char* key : {"coupledAngularVelocityCoeffs", "preciceOmegaCoeffs"})
    {
        if (dict.found(key))
        {
            WarningInFunction
                << key << " is not read: the sub-dictionary is named"
                << " after the entry, e.g. omegaCoeffs" << endl;
        }
    }

    if (debug)
    {
        Info<< "coupledAngularVelocity:" << nl
            << "    fieldName = " << fieldName_ << nl
            << "    Reading omega from uniformDimensionedScalarField" << nl
            << "    (updated by preCICE adapter)" << endl;
    }
}


const Foam::uniformDimensionedScalarField&
Foam::Function1Types::coupledAngularVelocity::registryField
(
    const word& name,
    const dimensionSet& dims
) const
{
    if (!obrPtr_)
    {
        FatalErrorInFunction
            << "coupledAngularVelocity requires access to the object registry" << nl
            << "    to read the field '" << name << "'" << nl
            << "    Make sure the Function1 is constructed with a valid" << nl
            << "    objectRegistry pointer (e.g., from mesh or Time)."
            << abort(FatalError);
    }

    // The preCICE adapter registers its fields in Time's objectRegistry.
    // We always search in Time to ensure we find the same field.
    const Time& runTime = obrPtr_->time();

    const auto* fieldPtr =
        runTime.findObject<uniformDimensionedScalarField>(name);

    if (fieldPtr)
    {
        return *fieldPtr;
    }

    // Field not found - create it, owned by the Time registry, so the preCICE
    // adapter can find and update it
    auto* newPtr = new uniformDimensionedScalarField
    (
        IOobject
        (
            name,
            runTime.constant(),
            runTime,
            IOobject::NO_READ,
            IOobject::NO_WRITE
        ),
        dimensionedScalar(name, dims, scalar(0))
    );
    newPtr->store();

    if (debug)
    {
        Info<< "coupledAngularVelocity: Created field '" << name
            << "' in Time registry (adapter will use same field)" << endl;
    }

    return *newPtr;
}


const Foam::uniformDimensionedScalarField&
Foam::Function1Types::coupledAngularVelocity::omegaField() const
{
    return registryField(fieldName_, dimensionSet(0, 0, -1, 0, 0, 0, 0));
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

Foam::Function1Types::coupledAngularVelocity::coupledAngularVelocity
(
    const word& entryName,
    const dictionary& dict,
    const objectRegistry* obrPtr
)
:
    Function1<scalar>(entryName, dict, obrPtr),
    obrPtr_(obrPtr),
    fieldName_("omega"),
    angleFieldName_()
{
    read(dict);

    // Read the restart angle now, while runTime is still at the start time
    if (obrPtr_)
    {
        rotorAngleField::New(obrPtr_->time(), fieldName_, angleFieldName_);
    }
}


Foam::Function1Types::coupledAngularVelocity::coupledAngularVelocity
(
    const coupledAngularVelocity& rhs
)
:
    Function1<scalar>(rhs),
    obrPtr_(rhs.obrPtr_),
    fieldName_(rhs.fieldName_),
    angleFieldName_(rhs.angleFieldName_)
{}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

Foam::scalar Foam::Function1Types::coupledAngularVelocity::value(const scalar t) const
{
    const scalar omega = omegaField().value();
    const scalar rpm = omega * 60.0 / (2.0 * constant::mathematical::pi);

    Info<< "coupledAngularVelocity::value(t=" << t << ")"
        << " omega=" << omega << " [rad/s]"
        << " (" << rpm << " [rpm])" << endl;

    return omega;
}


Foam::scalar Foam::Function1Types::coupledAngularVelocity::integrate
(
    const scalar t1,
    const scalar t2
) const
{
    const scalar omega = omegaField().value();
    const scalar rpm = omega * 60.0 / (2.0 * constant::mathematical::pi);

    // omegaField() has verified obrPtr_
    const Time& runTime = obrPtr_->time();

    rotorAngleField& rotor =
        rotorAngleField::New(runTime, fieldName_, angleFieldName_);

    const scalar angleFieldValue =
    (
        angleFieldName_.empty()
      ? scalar(0)
      : registryField(angleFieldName_, dimless).value()
    );

    rotor.update(runTime, omega, angleFieldValue);

    const scalar integral = rotor.angle(t2, omega) - rotor.angle(t1, omega);

    Info<< "coupledAngularVelocity::integrate(t1=" << t1 << ", t2=" << t2 << ")" << nl
        << "    omega=" << omega << " [rad/s] (" << rpm << " [rpm])" << nl
        << "    accumulated angle=" << rotor.currentAngle() << " [rad]" << nl
        << "    integral=" << integral << " [rad]" << endl;

    return integral;
}


void Foam::Function1Types::coupledAngularVelocity::writeData(Ostream& os) const
{
    Function1<scalar>::writeData(os);
    os.endEntry();

    os.beginBlock(word(this->name() + "Coeffs"));
    os.writeEntry("fieldName", fieldName_);

    if (!angleFieldName_.empty())
    {
        os.writeEntry("angleFieldName", angleFieldName_);
    }
    os.endBlock();
}


// ************************************************************************* //
