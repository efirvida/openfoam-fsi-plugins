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

#include "rotorAngleField.H"
#include "Time.H"
#include <limits>

// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

Foam::rotorAngleField::rotorAngleField
(
    const IOobject& io,
    const word& omegaName,
    const word& angleName,
    const scalar startTime,
    const bool stored
)
:
    uniformDimensionedScalarField
    (
        io,
        dimensionedScalar(io.name(), dimless, scalar(0))
    ),
    history_(startTime),
    omegaName_(omegaName),
    angleName_(angleName),
    warned_(false)
{
    if (startTime < 0)
    {
        WarningInFunction
            << "Start time " << startTime << " is negative: the rotor angle"
            << " is not supported there" << endl;
    }

    if (stored)
    {
        history_.setStartAngle(this->value());

        Info<< "coupledAngularVelocity: restart angle " << this->value()
            << " [rad] read from " << io.objectRelPath() << endl;
    }
    else
    {
        // Nothing to write until the first update
        writeOpt(IOobjectOption::NO_WRITE);
    }
}


// * * * * * * * * * * * * * * * * Selectors * * * * * * * * * * * * * * * * //

Foam::rotorAngleField& Foam::rotorAngleField::New
(
    const Time& runTime,
    const word& omegaName,
    const word& angleName
)
{
    const word objectName("preciceOmegaAngle." + omegaName);

    rotorAngleField* ptr = runTime.getObjectPtr<rotorAngleField>(objectName);

    if (ptr)
    {
        if (ptr->angleName_ != angleName)
        {
            FatalErrorInFunction
                << "Two coupledAngularVelocity functions read the omega field "
                << omegaName << " with different angleFieldName: '"
                << ptr->angleName_ << "' and '" << angleName << "'"
                << exit(FatalError);
        }

        return *ptr;
    }

    if (runTime.found(objectName))
    {
        FatalErrorInFunction
            << "Registry name " << objectName << " is already used by an "
            << "object that is not a rotorAngleField"
            << exit(FatalError);
    }

    // In uniform/, not at the top level of the time directory: the preCICE
    // adapter takes top-level files as real results
    IOobject io
    (
        objectName,
        runTime.timeName(),
        "uniform",
        runTime,
        IOobject::READ_IF_PRESENT,
        IOobject::AUTO_WRITE
    );

    const bool stored =
        io.typeHeaderOk<uniformDimensionedScalarField>(true);

    ptr = new rotorAngleField
    (
        io,
        omegaName,
        angleName,
        runTime.startTime().value(),
        stored
    );
    ptr->store();

    return *ptr;
}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

void Foam::rotorAngleField::update
(
    const Time& runTime,
    const scalar omega,
    const scalar angleFieldValue
)
{
    const scalar now = runTime.value();
    const scalar startTime = runTime.startTime().value();

    if (!angleName_.empty())
    {
        // A zero cannot be told apart from "not published yet": it is used
        // as it is, but reported when it replaces a non-zero restart angle
        if
        (
            !warned_
         && !history_.size()
         && now > startTime
         && history_.stored()
         && mag(history_.startAngle()) > SMALL
         && angleFieldValue == 0
        )
        {
            warned_ = true;

            WarningInFunction
                << "Angle field " << angleName_ << " is zero, but the stored"
                << " rotor angle is " << history_.startAngle() << " [rad]."
                << " The field is used: check that the coupling partner"
                << " initialises it" << endl;
        }

        history_.updateAngle
        (
            now,
            runTime.timeIndex(),
            runTime.deltaTValue(),
            angleFieldValue
        );
    }
    else
    {
        history_.update(now, runTime.timeIndex(), runTime.deltaTValue(), omega);
    }

    if
    (
        angleName_.empty()
     && !history_.stored()
     && !warned_
     && startTime > 0
     && now > startTime
    )
    {
        warned_ = true;

        WarningInFunction
            << "No stored rotor angle at start time " << startTime
            << ": assuming omega*startTime with the first non-zero omega"
            << " (exact only if omega was constant before the restart)"
            << endl;
    }

    if (now > startTime)
    {
        this->value() = history_.currentAngle();
        writeOpt(IOobjectOption::AUTO_WRITE);
    }
}


void Foam::rotorAngleField::extend()
{
    const auto* sourcePtr = time().findObject<uniformDimensionedScalarField>
    (
        angleName_.empty() ? omegaName_ : angleName_
    );

    // Without samples there is nothing to extend: keep the value. Without the
    // source field, write the last known angle
    if (!history_.size() || !sourcePtr)
    {
        return;
    }

    if (angleName_.empty())
    {
        history_.extend
        (
            time().value(),
            time().timeIndex(),
            time().deltaTValue(),
            sourcePtr->value()
        );
    }
    else if (history_.behind(time().value(), time().deltaTValue()))
    {
        history_.updateAngle
        (
            time().value(),
            time().timeIndex(),
            time().deltaTValue(),
            sourcePtr->value()
        );
    }

    this->value() = history_.currentAngle();
}


bool Foam::rotorAngleField::writeObject
(
    IOstreamOption streamOpt,
    const bool writeOnProc
) const
{
    const_cast<rotorAngleField&>(*this).extend();

    return regIOobject::writeObject(streamOpt, writeOnProc);
}


bool Foam::rotorAngleField::writeData(Ostream& os) const
{
    const int oldPrecision =
        os.precision(std::numeric_limits<scalar>::max_digits10);

    const bool ok = uniformDimensionedScalarField::writeData(os);

    os.precision(oldPrecision);

    return ok;
}


// ************************************************************************* //
