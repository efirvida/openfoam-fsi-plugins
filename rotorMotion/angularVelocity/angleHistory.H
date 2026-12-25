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
    Foam::angleHistory

Description
    Rotor angle obtained by integrating the angular velocity over its sample
    history. Uses nothing from OpenFOAM beyond scalar, so that the logic can be
    read and exercised on its own.

    Every update() first discards the samples at or after the current time or
    time index. This removes what repeated calls within one step, implicit
    coupling iterations and rolled-back (subcycled) windows recorded, also when
    the repeated step is longer. It relies on a rollback restoring the time
    index together with the time, as the preCICE adapter does.

    Increments are trapezoidal. The first step after the start time uses the
    current omega only, because the omega field may still be zero before the
    preCICE adapter initialises. Constant omega is integrated exactly.

    updateAngle() records a given angle instead (angle published by the
    coupling partner), with the same discarding rules. The angle is taken as
    it is: no integration, no omega*startTime assumption, zero included. A
    stored angle only holds until the first such sample. One history is fed by
    update() or by updateAngle(), never both.

    With update(), the samples hold the angle relative to the angle at the start time, which
    may only become known after the first steps (restart without a stored
    angle).

\*---------------------------------------------------------------------------*/

#ifndef Foam_angleHistory_H
#define Foam_angleHistory_H

#include "label.H"
#include "scalar.H"
#include <algorithm>
#include <deque>

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{

/*---------------------------------------------------------------------------*\
                        Class angleHistory Declaration
\*---------------------------------------------------------------------------*/

class angleHistory
{
    // Private Data

        struct sample
        {
            scalar time;
            label index;        // Time index of the step
            scalar increment;   // Angle since the start time [rad]
            scalar omega;       // [rad/s]
        };

        //- Samples in increasing time, all later than the start time
        std::deque<sample> samples_;

        //- Start time of the run
        scalar startTime_;

        //- Angle at the start time [rad]
        scalar startAngle_;

        //- The start angle was read from the restart file
        bool stored_;

        //- The start angle has been assumed as omega*startTime
        bool assumed_;

        //- Time and time index of the step at which it was assumed
        scalar assumedAt_;
        label assumedIndex_;

        //- Maximum number of samples kept (far more than a coupling window)
        std::size_t maxSamples_;

        //- The samples hold given angles, not increments since the start
        bool given_;


    // Private Member Functions

        //- Times closer than this are the same step
        static scalar tolerance(const scalar deltaT)
        {
            return 1e-6*deltaT;
        }

        //- Drop the samples of this step and of later ones
        void discard(const scalar now, const label index, const scalar tol)
        {
            while
            (
                !samples_.empty()
             && (
                    samples_.back().time >= now - tol
                 || samples_.back().index >= index
                )
            )
            {
                samples_.pop_back();
            }
        }

        //- Append a sample, keeping the history bounded
        void append(const sample& s)
        {
            samples_.push_back(s);

            while (samples_.size() > maxSamples_)
            {
                samples_.pop_front();
            }
        }

        //- Angle to which the sample increments are added
        scalar offset() const
        {
            return (given_ && !samples_.empty()) ? scalar(0) : startAngle_;
        }


public:

    // Constructors

        explicit angleHistory
        (
            const scalar startTime,
            const std::size_t maxSamples = 10000
        )
        :
            samples_(),
            startTime_(startTime),
            startAngle_(0),
            stored_(false),
            assumed_(false),
            assumedAt_(startTime),
            assumedIndex_(0),
            maxSamples_(maxSamples),
            given_(false)
        {}


    // Member Functions

        //- Set the start angle read from the restart file
        void setStartAngle(const scalar angle)
        {
            startAngle_ = angle;
            stored_ = true;
        }

        //- True if the start angle came from the restart file
        bool stored() const
        {
            return stored_;
        }

        //- Angle at the start time
        scalar startAngle() const
        {
            return startAngle_;
        }

        //- Number of samples kept
        std::size_t size() const
        {
            return samples_.size();
        }

        //- Angle at the latest sample, or at the start time without samples
        scalar currentAngle() const
        {
            return
                offset()
              + (samples_.empty() ? scalar(0) : samples_.back().increment);
        }

        //- Record the omega of the current time
        void update
        (
            const scalar now,
            const label index,
            const scalar deltaT,
            const scalar omega
        )
        {
            const scalar tol = tolerance(deltaT);

            discard(now, index, tol);

            // Drop the assumption with the step it came from. Kept apart from
            // the samples, which are bounded
            if (assumed_ && (assumedAt_ >= now - tol || assumedIndex_ >= index))
            {
                assumed_ = false;
                startAngle_ = 0;
            }

            // Restart without a stored angle: omega*startTime with the first
            // non-zero omega
            if (!stored_ && !assumed_ && startTime_ > 0 && mag(omega) > VSMALL)
            {
                startAngle_ = omega*startTime_;

                if (now > startTime_ + tol)
                {
                    assumed_ = true;
                    assumedAt_ = now;
                    assumedIndex_ = index;
                }
            }

            if (now <= startTime_ + tol)
            {
                return;
            }

            const scalar increment =
            (
                samples_.empty()
              ? omega*(now - startTime_)
              : samples_.back().increment
              + 0.5*(samples_.back().omega + omega)*(now - samples_.back().time)
            );

            append(sample{now, index, increment, omega});
        }

        //- Record the given angle of the current time
        void updateAngle
        (
            const scalar now,
            const label index,
            const scalar deltaT,
            const scalar angle
        )
        {
            const scalar tol = tolerance(deltaT);

            given_ = true;
            discard(now, index, tol);

            if (now <= startTime_ + tol)
            {
                return;
            }

            append(sample{now, index, angle, scalar(0)});
        }

        //- True if there is a sample, but none at now
        bool behind(const scalar now, const scalar deltaT) const
        {
            return
                !samples_.empty()
             && mag(samples_.back().time - now) > tolerance(deltaT);
        }

        //- Bring the history up to now, keeping an existing sample at now: the
        //- omega field may already hold the value of the next step. Does
        //- nothing before the first sample
        void extend
        (
            const scalar now,
            const label index,
            const scalar deltaT,
            const scalar omega
        )
        {
            if (behind(now, deltaT))
            {
                update(now, index, deltaT, omega);
            }
        }

        //- Angle at time t. omega extrapolates after the latest sample
        scalar angle(const scalar t, const scalar omega) const
        {
            if (t <= 0)
            {
                return 0;
            }

            if (t < startTime_)
            {
                return startAngle_*t/startTime_;
            }

            if (samples_.empty())
            {
                return startAngle_ + omega*(t - startTime_);
            }

            const sample& last = samples_.back();

            if (t >= last.time)
            {
                return offset() + last.increment + omega*(t - last.time);
            }

            const auto hi = std::lower_bound
            (
                samples_.begin(),
                samples_.end(),
                t,
                [](const sample& s, const scalar value)
                {
                    return s.time < value;
                }
            );

            scalar lowTime = startTime_;
            scalar lowIncrement = startAngle_ - offset();

            if (hi != samples_.begin())
            {
                lowTime = (hi - 1)->time;
                lowIncrement = (hi - 1)->increment;
            }

            return
                offset()
              + lowIncrement
              + (hi->increment - lowIncrement)
               *(t - lowTime)/(hi->time - lowTime);
        }
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
