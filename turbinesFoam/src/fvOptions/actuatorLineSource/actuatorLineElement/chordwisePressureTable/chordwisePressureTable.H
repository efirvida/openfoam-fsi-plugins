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

Class
    Foam::fv::chordwisePressureTable

Description
    Tabulated chordwise pressure-jump shape of an airfoil, used by the
    actuator surface element to deposit its normal force over the chord
    strips (odd/tasks/asm-chordwise-pressure.md, T5).

    The table holds Cp_upper(x/c) and Cp_lower(x/c) per angle of attack (and
    optionally per Reynolds number) from a 2D viscous-inviscid solver, written
    by validation/phaseVI/scripts/cpTableToFoam.py. Only the SHAPE is used:
    the strip weights w_k are the fractions of the integral of
    dCp = Cp_lower - Cp_upper over x/c in each of n equal strips, so
    sum_k w_k = 1 and the element load (its cn) is untouched.

    Interpolation is linear in alpha between the two bracketing tabulated
    alphas (the weights of each row are interpolated, which keeps their sum
    at one) and, for a multi-Re table, linear in log(Re) between the
    bracketing Reynolds numbers. A single-Re table is used at every Re.

    stripWeights() returns a status; anything but OK means the table must not
    be used for this state and the caller keeps its uniform split:
      ALPHA_RANGE  alpha outside the validity range (table validAlpha,
                   optionally narrowed by the caller)
      ALPHA_GAP    the bracketing alphas are further apart than maxAlphaGap
                   (a non-converged region of the table)
      RE_RANGE     multi-Re table and Re outside its first and last Re
      LOW_LOAD     |integral of dCp| of a bracketing row below minTotalCn
                   (the shape is ill defined near zero lift)
      NOT_FINITE   alpha or Re not finite

    The same interpolation and the same statuses serve the pressure
    coefficients themselves (FSI surface forces, odd/tasks/
    fsi-surface-pressure-forces.md, T3): sideProfileAt() evaluates the Cp_upper
    and Cp_lower rows at (alpha, Re) (rows interpolated linearly in alpha and
    in log Re, so the profile at a tabulated alpha and Re is the stored row
    exactly) into a sideProfile that a caller queries at many x/c, and
    cpSides() is the one-point shortcut. The LOW_LOAD guard applies to the
    bracketing rows exactly as in stripWeights (|cnInt| < minTotalCn).

SourceFiles
    chordwisePressureTable.C

\*---------------------------------------------------------------------------*/

#ifndef chordwisePressureTable_H
#define chordwisePressureTable_H

#include "fileName.H"
#include "scalarField.H"
#include "List.H"
#include "word.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace fv
{

/*---------------------------------------------------------------------------*\
                      Class chordwisePressureTable Declaration
\*---------------------------------------------------------------------------*/

class chordwisePressureTable
{

public:

    //- Outcome of a strip weight request
    enum status
    {
        OK,
        ALPHA_RANGE,
        ALPHA_GAP,
        RE_RANGE,
        LOW_LOAD,
        NOT_FINITE
    };

    //- Number of status values
    static const label nStatus = 6;

    //- Cp_upper(x/c) and Cp_lower(x/c) at one (alpha, Re), evaluated by
    //  sideProfileAt(); piecewise linear on the table grid. References the
    //  grid of the table that built it (the table must outlive it)
    class sideProfile
    {
        const scalarField* x_;
        scalarField cpUpper_;
        scalarField cpLower_;
        scalar cnInt_;

    public:

        sideProfile()
        :
            x_(nullptr),
            cpUpper_(),
            cpLower_(),
            cnInt_(0.0)
        {}

        sideProfile
        (
            const scalarField& x,
            const scalarField& cpUpper,
            const scalarField& cpLower,
            const scalar cnInt
        )
        :
            x_(&x),
            cpUpper_(cpUpper),
            cpLower_(cpLower),
            cnInt_(cnInt)
        {}

        //- True once built by sideProfileAt()
        bool valid() const
        {
            return x_ != nullptr;
        }

        //- Integral of Cp_lower - Cp_upper over x/c in [0, 1] (the normal
        //  force coefficient of the row pair, used for scaling)
        scalar cnInt() const
        {
            return cnInt_;
        }

        //- Cp on the table grid
        const scalarField& cpUpperRow() const
        {
            return cpUpper_;
        }

        const scalarField& cpLowerRow() const
        {
            return cpLower_;
        }

        //- Grid
        const scalarField& x() const
        {
            return *x_;
        }

        //- Cp at chord fraction xOverC (clamped to [0, 1])
        scalar cpUpper(const scalar xOverC) const;
        scalar cpLower(const scalar xOverC) const;
    };


private:

    // Private data

        //- Profile name written in the table
        word profile_;

        //- File the table was read from
        fileName path_;

        //- Shared x/c grid, 0 (LE) to 1 (TE)
        scalarField x_;

        //- Validity range of the shape (deg)
        scalar validAlphaMin_;
        scalar validAlphaMax_;

        //- One table per Reynolds number, ascending
        List<scalar> re_;
        List<scalarField> alpha_;

        //- dCp = Cp_lower - Cp_upper per Reynolds number and alpha
        List<List<scalarField>> dcp_;

        //- Cp_upper and Cp_lower rows per Reynolds number and alpha
        List<List<scalarField>> cpUpper_;
        List<List<scalarField>> cpLower_;

        //- Integral of dcp over x/c per Reynolds number and alpha
        List<scalarField> cnInt_;


    // Private Member Functions

        //- Weights of one Reynolds table at alpha (linear in alpha)
        status weightsAtRe
        (
            label iRe,
            scalar alphaDeg,
            label nStrips,
            scalar maxAlphaGap,
            scalar minTotalCn,
            scalarField& w
        ) const;

        //- Bracketing alpha row i and fraction t of one Reynolds table;
        //  ALPHA_GAP between rows further apart than maxAlphaGap
        status bracket
        (
            label iRe,
            scalar alphaDeg,
            scalar maxAlphaGap,
            label& i,
            scalar& t
        ) const;

        //- Cp rows of one Reynolds table at alpha (linear in alpha)
        status rowsAtRe
        (
            label iRe,
            scalar alphaDeg,
            scalar maxAlphaGap,
            scalar minTotalCn,
            scalarField& upper,
            scalarField& lower
        ) const;

        //- Disallow default bitwise copy construction
        chordwisePressureTable(const chordwisePressureTable&) = delete;

        //- Disallow default bitwise assignment
        void operator=(const chordwisePressureTable&) = delete;


public:

    // Constructors

        //- Read from a chordwiseCp dictionary file
        explicit chordwisePressureTable(const fileName& path);


    // Static Member Functions

        //- Shared table for a file (read once per path and process)
        static const chordwisePressureTable& New(const fileName& path);

        //- Fractions of the integral of the piecewise-linear dcp(x) over
        //  [0, 1] that fall in each of nStrips equal strips; they sum to one.
        //  Returns false (w untouched) when the integral is below
        //  minTotal in magnitude; total is the integral
        static bool stripFractions
        (
            const scalarField& x,
            const scalarField& dcp,
            const label nStrips,
            const scalar minTotal,
            scalarField& w,
            scalar& total
        );

        //- Name of a status, for reports
        static word statusName(const status s);


    // Member Functions

        //- Profile name
        const word& profile() const
        {
            return profile_;
        }

        //- File the table was read from
        const fileName& path() const
        {
            return path_;
        }

        //- Validity range lower / upper bound (deg)
        scalar validAlphaMin() const
        {
            return validAlphaMin_;
        }

        scalar validAlphaMax() const
        {
            return validAlphaMax_;
        }

        //- Strip weights w (size nStrips, sum 1) at alpha and Re, inside the
        //  validity range [max(alphaMin, validAlphaMin),
        //  min(alphaMax, validAlphaMax)]. w is only set when OK
        status stripWeights
        (
            scalar alphaDeg,
            scalar Re,
            label nStrips,
            scalar alphaMin,
            scalar alphaMax,
            scalar maxAlphaGap,
            scalar minTotalCn,
            scalarField& w
        ) const;

        //- Cp_upper/Cp_lower profile at alpha and Re under the same validity
        //  rules and statuses as stripWeights. p is only set when OK
        status sideProfileAt
        (
            scalar alphaDeg,
            scalar Re,
            scalar alphaMin,
            scalar alphaMax,
            scalar maxAlphaGap,
            scalar minTotalCn,
            sideProfile& p
        ) const;

        //- Cp_upper and Cp_lower at chord fraction xOverC for one query
        //  (builds a sideProfile; use sideProfileAt for many x/c). Outputs
        //  are only set when OK
        status cpSides
        (
            scalar alphaDeg,
            scalar Re,
            scalar xOverC,
            scalar alphaMin,
            scalar alphaMax,
            scalar maxAlphaGap,
            scalar minTotalCn,
            scalar& cpUpper,
            scalar& cpLower
        ) const;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace fv
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
