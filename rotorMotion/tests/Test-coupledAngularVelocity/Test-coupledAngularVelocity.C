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

Application
    Test-coupledAngularVelocity

Description
    Checks of the coupledAngularVelocity angle integration. No mesh and no preCICE: the
    test creates the Time and the omega field itself. Run it in a copy of
    ./case (see ../../runTest). Returns non-zero on any failure.

\*---------------------------------------------------------------------------*/

#include "Time.H"
#include "IFstream.H"
#include "OSspecific.H"
#include "Function1.H"
#include "uniformDimensionedFields.H"
#include "solidBodyMotionFunction.H"
#include "septernion.H"

#include <functional>

using namespace Foam;

typedef std::function<scalar(scalar)> omegaLaw;

static label nFail = 0;


static void check
(
    const word& name,
    const scalar value,
    const scalar expected,
    const scalar tol
)
{
    const bool ok = mag(value - expected) <= tol;

    if (!ok)
    {
        ++nFail;
    }

    Info<< (ok ? "PASS " : "FAIL ") << name << ": value=" << value
        << " expected=" << expected << " tol=" << tol << endl;
}


static autoPtr<Time> newTime(const word& caseName, const scalar startTime)
{
    IFstream is(cwd()/"system"/"controlDict");
    dictionary dict(is);
    dict.set("startTime", startTime);

    return autoPtr<Time>
    (
        new Time(dict, cwd()/"run", caseName, "system", "constant", false)
    );
}


//- The omega field, as the preCICE adapter would hold it
static autoPtr<uniformDimensionedScalarField> newOmega
(
    const Time& runTime,
    const word& name = "omega"
)
{
    return autoPtr<uniformDimensionedScalarField>
    (
        new uniformDimensionedScalarField
        (
            IOobject
            (
                name,
                runTime.constant(),
                runTime,
                IOobject::NO_READ,
                IOobject::NO_WRITE
            ),
            dimensionedScalar(name, dimensionSet(0, 0, -1, 0, 0, 0, 0), scalar(0))
        )
    );
}


static autoPtr<Function1<scalar>> newFunction
(
    const Time& runTime,
    const word& fieldName = word::null
)
{
    dictionary dict;
    dict.add("omega", word("coupledAngularVelocity"));

    if (!fieldName.empty())
    {
        dictionary coeffs;
        coeffs.add("fieldName", fieldName);
        dict.add("omegaCoeffs", coeffs);
    }

    return Function1<scalar>::New("omega", dict, word::null, &runTime);
}


//- coupledAngularVelocity with angleFieldName Theta
static autoPtr<Function1<scalar>> newAngleFunction(const Time& runTime)
{
    dictionary coeffs;
    coeffs.add("angleFieldName", word("Theta"));

    dictionary dict;
    dict.add("omega", word("coupledAngularVelocity"));
    dict.add("omegaCoeffs", coeffs);

    return Function1<scalar>::New("omega", dict, word::null, &runTime);
}


//- The angle field, as the preCICE adapter would hold it
static autoPtr<uniformDimensionedScalarField> newTheta(const Time& runTime)
{
    return autoPtr<uniformDimensionedScalarField>
    (
        new uniformDimensionedScalarField
        (
            IOobject
            (
                "Theta",
                runTime.constant(),
                runTime,
                IOobject::NO_READ,
                IOobject::NO_WRITE
            ),
            dimensionedScalar("Theta", dimless, scalar(0))
        )
    );
}


//- Advance one step, set omega(t) and return integrate(0, t)
static scalar step
(
    Time& runTime,
    uniformDimensionedScalarField& omega,
    const Function1<scalar>& f,
    const omegaLaw& law
)
{
    ++runTime;
    omega.value() = law(runTime.value());

    return f.integrate(0, runTime.value());
}


//- Angle after nSteps of a clean run
static scalar cleanRun
(
    const word& caseName,
    const omegaLaw& law,
    const label nSteps
)
{
    autoPtr<Time> runTime(newTime(caseName, 0));
    auto omega = newOmega(*runTime);
    auto f = newFunction(*runTime);

    scalar angle = 0;

    for (label i = 0; i < nSteps; ++i)
    {
        angle = step(*runTime, *omega, *f, law);
    }

    return angle;
}


//- One step of the given size
static scalar stepDt
(
    Time& runTime,
    uniformDimensionedScalarField& omega,
    const Function1<scalar>& f,
    const omegaLaw& law,
    const scalar deltaT
)
{
    runTime.setDeltaT(deltaT, false);

    return step(runTime, omega, f, law);
}


//- Value currently held by the angle field
static scalar angleValue(const Time& runTime)
{
    return runTime.lookupObject<uniformDimensionedScalarField>
    (
        "preciceOmegaAngle.omega"
    ).value();
}


//- Angle obtained by restarting the case at time t
static scalar restartAngle(const word& caseName, const scalar t)
{
    autoPtr<Time> runTime(newTime(caseName, t));
    auto omega = newOmega(*runTime);
    auto f = newFunction(*runTime);

    return f->integrate(0, runTime->value());
}


//- Four steps, then optionally eight discarded ones, then sixteen smaller ones
static scalar deepRollbackRun
(
    const word& caseName,
    const omegaLaw& law,
    const omegaLaw& discarded
)
{
    autoPtr<Time> runTime(newTime(caseName, 0));
    auto omega = newOmega(*runTime);
    auto f = newFunction(*runTime);

    for (label i = 0; i < 4; ++i)
    {
        step(*runTime, *omega, *f, law);
    }

    const scalar t = runTime->value();
    const label index = runTime->timeIndex();

    if (discarded)
    {
        for (label i = 0; i < 8; ++i)
        {
            step(*runTime, *omega, *f, discarded);
        }

        runTime->setTime(t, index);
    }

    scalar angle = 0;

    for (label i = 0; i < 16; ++i)
    {
        angle = stepDt(*runTime, *omega, *f, law, 0.0625);
    }

    return angle;
}


int main()
{
    rmDir(cwd()/"run", true);

    const scalar dt = 0.125;
    const scalar a = 3;
    const scalar firstStepError = 0.5*a*sqr(dt) + 1e-12;

    const omegaLaw ramp = [=](scalar t) { return a*t; };
    const omegaLaw wrong = [=](scalar t) { return 7 + 5*t; };

    // Constant omega
    {
        autoPtr<Time> runTime(newTime("constant", 0));
        auto omega = newOmega(*runTime);
        auto f = newFunction(*runTime);

        for (label i = 0; i < 8; ++i)
        {
            const scalar angle =
                step(*runTime, *omega, *f, [](scalar) { return 2.0; });

            check("constant omega", angle, 2*runTime->value(), 1e-12);
        }
    }

    // Linear ramp from zero
    {
        autoPtr<Time> runTime(newTime("ramp", 0));
        auto omega = newOmega(*runTime);
        auto f = newFunction(*runTime);

        for (label i = 0; i < 16; ++i)
        {
            const scalar angle = step(*runTime, *omega, *f, ramp);

            check
            (
                "linear ramp",
                angle,
                0.5*a*sqr(runTime->value()),
                firstStepError
            );
        }
    }

    const scalar reference = cleanRun("reference", ramp, 8);

    // Repeated calls within a step, the last one with the final omega
    {
        autoPtr<Time> runTime(newTime("repeated", 0));
        auto omega = newOmega(*runTime);
        auto f = newFunction(*runTime);

        scalar angle = 0;

        for (label i = 0; i < 8; ++i)
        {
            step(*runTime, *omega, *f, wrong);

            omega->value() = ramp(runTime->value());
            f->integrate(0, runTime->value());
            angle = f->integrate(0, runTime->value());
        }

        check("repeated calls", angle, reference, 1e-12);
    }

    // Every step rolled back once and repeated (implicit coupling)
    {
        autoPtr<Time> runTime(newTime("iterations", 0));
        auto omega = newOmega(*runTime);
        auto f = newFunction(*runTime);

        scalar angle = 0;

        for (label i = 0; i < 8; ++i)
        {
            const scalar t = runTime->value();
            const label index = runTime->timeIndex();

            step(*runTime, *omega, *f, wrong);
            runTime->setTime(t, index);
            angle = step(*runTime, *omega, *f, ramp);
        }

        check("rolled-back step", angle, reference, 1e-12);
    }

    // Windows of four steps rolled back (subcycling), also to the start time
    {
        autoPtr<Time> runTime(newTime("window", 0));
        auto omega = newOmega(*runTime);
        auto f = newFunction(*runTime);

        scalar angle = 0;

        for (label window = 0; window < 2; ++window)
        {
            const scalar t = runTime->value();
            const label index = runTime->timeIndex();

            for (label i = 0; i < 4; ++i)
            {
                step(*runTime, *omega, *f, wrong);
            }

            runTime->setTime(t, index);

            for (label i = 0; i < 4; ++i)
            {
                angle = step(*runTime, *omega, *f, ramp);
            }
        }

        check("multi-step rollback", angle, reference, 1e-12);
    }

    // Clones and a second function on the same field
    {
        autoPtr<Time> runTime(newTime("shared", 0));
        auto omega = newOmega(*runTime);
        auto f = newFunction(*runTime);
        auto second = newFunction(*runTime);
        tmp<Function1<scalar>> tclone = f->clone();

        for (label i = 0; i < 4; ++i)
        {
            step(*runTime, *omega, *f, ramp);
        }

        const scalar t = runTime->value();

        check
        (
            "clone state",
            tclone().integrate(0, t),
            f->integrate(0, t),
            1e-12
        );
        check
        (
            "second function",
            second->integrate(0, t),
            f->integrate(0, t),
            1e-12
        );

        f.reset(nullptr);

        scalar angle = 0;

        for (label i = 0; i < 4; ++i)
        {
            angle = step(*runTime, *omega, tclone(), ramp);
        }

        check("clone outlives original", angle, reference, 1e-12);
    }

    // omegaCoeffs { fieldName other; }
    {
        autoPtr<Time> runTime(newTime("fieldName", 0));
        auto omega = newOmega(*runTime);
        auto other = newOmega(*runTime, "other");
        auto f = newFunction(*runTime, "other");

        omega->value() = 100;
        const scalar angle =
            step(*runTime, *other, *f, [](scalar) { return 5.0; });

        check("fieldName honoured", angle, 5*dt, 1e-12);
    }

    // Restart with the stored angle, against the uninterrupted run
    {
        scalar storedAngle = 0;
        scalar uninterrupted = 0;
        const scalar big = 1000.0/3.0;
        const omegaLaw law = [=](scalar t) { return big + a*t; };

        {
            autoPtr<Time> runTime(newTime("restart", 0));
            auto omega = newOmega(*runTime);
            auto f = newFunction(*runTime);

            for (label i = 0; i < 4; ++i)
            {
                storedAngle = step(*runTime, *omega, *f, law);
            }

            runTime->writeNow();

            check
            (
                "angle file in uniform/",
                isFile
                (
                    runTime->timePath()/"uniform"/"preciceOmegaAngle.omega"
                ),
                1,
                0
            );
            check
            (
                "no top-level angle file",
                isFile(runTime->timePath()/"preciceOmegaAngle.omega"),
                0,
                0
            );

            for (label i = 0; i < 4; ++i)
            {
                uninterrupted = step(*runTime, *omega, *f, law);
            }
        }

        autoPtr<Time> runTime(newTime("restart", 4*dt));
        auto omega = newOmega(*runTime);
        auto f = newFunction(*runTime);

        check
        (
            "stored angle read at full precision",
            f->integrate(0, runTime->value()),
            storedAngle,
            1e-12*storedAngle
        );

        scalar angle = 0;

        for (label i = 0; i < 4; ++i)
        {
            angle = step(*runTime, *omega, *f, law);
        }

        check("restart", angle, uninterrupted, firstStepError);
        check
        (
            "before start time",
            f->integrate(0, 2*dt),
            0.5*storedAngle,
            1e-12*storedAngle
        );
    }

    // Restart without a stored angle: omega*t0 with the first non-zero omega
    {
        autoPtr<Time> runTime(newTime("noStored", 1));
        auto omega = newOmega(*runTime);
        auto f = newFunction(*runTime);

        // Adapter not yet initialised
        f->integrate(0, runTime->value());

        scalar angle = 0;

        for (label i = 0; i < 4; ++i)
        {
            angle =
                step(*runTime, *omega, *f, [](scalar) { return 2.0; });
        }

        check("no stored angle", angle, 2*runTime->value(), 1e-12);
    }

    // Through rotatingMotion
    {
        autoPtr<Time> runTime(newTime("rotatingMotion", 0));
        auto omega = newOmega(*runTime);

        dictionary coeffs;
        coeffs.add("origin", vector::zero);
        coeffs.add("axis", vector(0, 0, 1));
        coeffs.add("omega", word("coupledAngularVelocity"));

        dictionary dict;
        dict.add("solidBodyMotionFunction", word("rotatingMotion"));
        dict.add("rotatingMotionCoeffs", coeffs);

        autoPtr<solidBodyMotionFunction> motion
        (
            solidBodyMotionFunction::New(dict, *runTime)
        );

        const vector p(1, 0, 0);
        vector moved(p);

        for (label i = 0; i < 16; ++i)
        {
            ++(*runTime);
            omega->value() = ramp(runTime->value());
            moved = motion->transformation().transformPoint(p);
        }

        const septernion exact
        (
            quaternion(vector(0, 0, 1), 0.5*a*sqr(runTime->value()))
        );

        check
        (
            "rotatingMotion ramp",
            mag(moved - exact.transformPoint(p)),
            0,
            firstStepError
        );
    }

    const omegaLaw zero = [](scalar) { return 0.0; };
    const omegaLaw one = [](scalar) { return 1.0; };
    const omegaLaw two = [](scalar) { return 2.0; };
    const omegaLaw quadratic = [](scalar t) { return t*t; };

    // No stored angle: a longer repeated step drops the assumed start angle
    {
        autoPtr<Time> runTime(newTime("assumedLonger", 10));
        auto omega = newOmega(*runTime);
        auto f = newFunction(*runTime);

        const scalar t = runTime->value();
        const label index = runTime->timeIndex();

        step(*runTime, *omega, *f, one);
        runTime->setTime(t, index);

        const scalar angle = stepDt(*runTime, *omega, *f, two, 2*dt);

        check("assumed angle, longer repeat", angle, 20 + 4*dt, 1e-12);
    }

    // The same when omega was zero before the assumption
    {
        autoPtr<Time> runTime(newTime("assumedAfterZero", 10));
        auto omega = newOmega(*runTime);
        auto f = newFunction(*runTime);

        step(*runTime, *omega, *f, zero);

        const scalar t = runTime->value();
        const label index = runTime->timeIndex();

        step(*runTime, *omega, *f, one);
        runTime->setTime(t, index);

        const scalar angle = stepDt(*runTime, *omega, *f, two, 2*dt);

        // Trapezoid from omega 0 to 2 over 2*dt
        check("assumed angle after zero omega", angle, 20 + 2*dt, 1e-12);
    }

    // Write without integrate() calls in the last steps, then restart
    {
        scalar written = 0;
        scalar t = 0;

        {
            autoPtr<Time> runTime(newTime("skipped", 0));
            auto omega = newOmega(*runTime);
            auto f = newFunction(*runTime);

            for (label i = 0; i < 8; ++i)
            {
                step(*runTime, *omega, *f, ramp);
            }

            for (label i = 0; i < 4; ++i)
            {
                ++(*runTime);
                omega->value() = ramp(runTime->value());
            }

            runTime->writeNow();
            t = runTime->value();
            written = angleValue(*runTime);
        }

        check("write extends history", written, 0.5*a*sqr(t), firstStepError);
        check("restart after skipped calls", restartAngle("skipped", t), written, 1e-12);
    }

    // Writing must not replace the sample of the current time, and keeps the
    // last angle when the omega field is gone
    {
        const scalar reference12 = cleanRun("reference12", ramp, 12);

        autoPtr<Time> runTime(newTime("keepSample", 0));
        auto omega = newOmega(*runTime);
        auto f = newFunction(*runTime);

        scalar angle = 0;

        for (label i = 0; i < 8; ++i)
        {
            angle = step(*runTime, *omega, *f, ramp);
        }

        // Next step's data and time step, as set by the adapter before writing
        omega->value() = 1000;
        runTime->setDeltaT(16*dt, false);
        runTime->writeNow();

        check("sample kept at write", angleValue(*runTime), angle, 1e-12);

        runTime->setDeltaT(dt, false);

        for (label i = 0; i < 4; ++i)
        {
            angle = step(*runTime, *omega, *f, ramp);
        }

        check("history unchanged by write", angle, reference12, 1e-12);

        omega.reset(nullptr);
        ++(*runTime);
        runTime->writeNow();

        check("write without omega field", angleValue(*runTime), angle, 1e-12);
    }

    // Varying time step
    {
        const scalar steps[] = {dt, 2*dt, 0.5*dt, 4*dt, dt};

        autoPtr<Time> runTime(newTime("varyingConstant", 0));
        auto omega = newOmega(*runTime);
        auto f = newFunction(*runTime);

        for (const scalar deltaT : steps)
        {
            const scalar angle =
                stepDt(*runTime, *omega, *f, two, deltaT);

            check("varying deltaT, constant", angle, 2*runTime->value(), 1e-12);
        }

        autoPtr<Time> rampTime(newTime("varyingRamp", 0));
        auto rampOmega = newOmega(*rampTime);
        auto g = newFunction(*rampTime);

        for (const scalar deltaT : steps)
        {
            const scalar angle =
                stepDt(*rampTime, *rampOmega, *g, ramp, deltaT);

            check
            (
                "varying deltaT, ramp",
                angle,
                0.5*a*sqr(rampTime->value()),
                firstStepError
            );
        }
    }

    // A call after deltaT was changed for the next step
    {
        autoPtr<Time> runTime(newTime("nextDeltaT", 0));
        auto omega = newOmega(*runTime);
        auto f = newFunction(*runTime);

        scalar angle = 0;

        for (label i = 0; i < 8; ++i)
        {
            angle = step(*runTime, *omega, *f, quadratic);
        }

        runTime->setDeltaT(16*dt, false);

        check
        (
            "call with next deltaT",
            f->integrate(0, runTime->value()),
            angle,
            1e-12
        );
    }

    // Rollback deeper than a few samples, repeated with smaller steps
    {
        const scalar clean =
            deepRollbackRun("deepClean", quadratic, omegaLaw());

        check
        (
            "deep rollback",
            deepRollbackRun("deep", quadratic, wrong),
            clean,
            1e-12
        );
    }

    // Written after an unconverged iteration, repeated and written again
    {
        scalar converged = 0;
        scalar t = 0;

        {
            autoPtr<Time> runTime(newTime("rewrite", 0));
            auto omega = newOmega(*runTime);
            auto f = newFunction(*runTime);

            for (label i = 0; i < 4; ++i)
            {
                step(*runTime, *omega, *f, ramp);
            }

            const scalar t0 = runTime->value();
            const label index = runTime->timeIndex();

            step(*runTime, *omega, *f, wrong);
            runTime->writeNow();
            runTime->setTime(t0, index);

            converged = step(*runTime, *omega, *f, ramp);
            runTime->writeNow();
            t = runTime->value();
        }

        check("converged value", converged, 0.5*a*sqr(t), firstStepError);
        check("rewritten file", restartAngle("rewrite", t), converged, 1e-12);
    }

    // Angle field: followed exactly, whatever omega does
    const omegaLaw angleLaw = [](scalar t) { return 1.0/3.0 + 7*t*t - t; };

    {
        autoPtr<Time> runTime(newTime("angleField", 0));
        auto omega = newOmega(*runTime);
        auto theta = newTheta(*runTime);
        auto f = newAngleFunction(*runTime);

        for (label i = 0; i < 8; ++i)
        {
            const scalar t = runTime->value();
            const label index = runTime->timeIndex();

            theta->value() = -100;
            step(*runTime, *omega, *f, wrong);
            runTime->setTime(t, index);

            ++(*runTime);
            omega->value() = ramp(runTime->value());
            theta->value() = angleLaw(runTime->value());

            check
            (
                "angle field, rolled back and repeated",
                f->integrate(0, runTime->value()),
                theta->value(),
                0
            );
        }

        check
        (
            "value() is omega",
            f->value(runTime->value()),
            omega->value(),
            0
        );

        const scalar last = theta->value();
        theta->value() = 1000;
        runTime->writeNow();

        check("angle sample kept at write", angleValue(*runTime), last, 0);
    }

    // Angle field: restart
    {
        const scalar t = 8*dt;
        autoPtr<Time> runTime(newTime("angleField", t));
        auto omega = newOmega(*runTime);
        auto theta = newTheta(*runTime);
        auto f = newAngleFunction(*runTime);

        check
        (
            "angle field, stored angle before first sample",
            f->integrate(0, t),
            angleLaw(t),
            1e-12
        );

        ++(*runTime);
        theta->value() = 0.25;

        check
        (
            "angle field replaces stored angle",
            f->integrate(0, runTime->value()),
            0.25,
            0
        );
    }

    // Angle field created when missing
    {
        autoPtr<Time> runTime(newTime("angleMissing", 0));
        auto omega = newOmega(*runTime);
        auto f = newAngleFunction(*runTime);

        check
        (
            "missing angle field is zero",
            step(*runTime, *omega, *f, two),
            0,
            0
        );
        check
        (
            "angle field created",
            runTime->foundObject<uniformDimensionedScalarField>("Theta"),
            1,
            0
        );
    }

    // The deprecated name still selects the function
    {
        autoPtr<Time> runTime(newTime("oldName", 0));
        auto omega = newOmega(*runTime);

        dictionary dict;
        dict.add("omega", word("preciceOmega"));

        auto f = Function1<scalar>::New("omega", dict, word::null, &(*runTime));

        scalar angle = 0;

        for (label i = 0; i < 4; ++i)
        {
            angle = step(*runTime, *omega, *f, [](scalar) { return 2.0; });
        }

        check("old name preciceOmega", angle, 2*runTime->value(), 1e-12);
    }

    Info<< nl << (nFail ? "FAILED " : "ALL PASSED ") << nFail
        << " failure(s)" << endl;

    return nFail ? 1 : 0;
}


// ************************************************************************* //
