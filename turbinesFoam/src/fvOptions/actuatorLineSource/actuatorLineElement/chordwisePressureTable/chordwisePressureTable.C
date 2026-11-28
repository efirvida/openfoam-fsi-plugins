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

#include "chordwisePressureTable.H"
#include "IFstream.H"
#include "dictionary.H"
#include "error.H"

#include <cmath>
#include <map>
#include <memory>
#include <string>

// * * * * * * * * * * * * * * * * Local helpers * * * * * * * * * * * * * * //

namespace
{

// Integral of the piecewise-linear dcp(x) from x[0] to b (b in [x[0], x[n-1]])
Foam::scalar cumulativeIntegral
(
    const Foam::scalarField& x,
    const Foam::scalarField& dcp,
    const Foam::scalarField& cum,
    const Foam::scalar b
)
{
    using namespace Foam;

    const label n = x.size();

    // Last segment i with x[i] <= b, clamped to the grid
    label lo = 0;
    label hi = n - 1;
    while (hi - lo > 1)
    {
        const label mid = (lo + hi)/2;
        if (x[mid] <= b)
        {
            lo = mid;
        }
        else
        {
            hi = mid;
        }
    }

    const scalar h = b - x[lo];
    const scalar slope = (dcp[lo + 1] - dcp[lo])/(x[lo + 1] - x[lo]);

    return cum[lo] + dcp[lo]*h + 0.5*slope*h*h;
}

} // End anonymous namespace


namespace
{

// Piecewise-linear value of row on the grid x at xc, clamped to the grid
Foam::scalar linearOnGrid
(
    const Foam::scalarField& x,
    const Foam::scalarField& row,
    const Foam::scalar xc
)
{
    using namespace Foam;

    const label n = x.size();
    if (not (xc > x[0]))
    {
        return row[0];
    }
    if (xc >= x[n - 1])
    {
        return row[n - 1];
    }

    label lo = 0;
    label hi = n - 1;
    while (hi - lo > 1)
    {
        const label mid = (lo + hi)/2;
        if (x[mid] <= xc)
        {
            lo = mid;
        }
        else
        {
            hi = mid;
        }
    }

    const scalar s = (xc - x[lo])/(x[lo + 1] - x[lo]);

    return (1.0 - s)*row[lo] + s*row[lo + 1];
}

} // End anonymous namespace


Foam::scalar Foam::fv::chordwisePressureTable::sideProfile::cpUpper
(
    const scalar xOverC
) const
{
    return linearOnGrid(*x_, cpUpper_, xOverC);
}


Foam::scalar Foam::fv::chordwisePressureTable::sideProfile::cpLower
(
    const scalar xOverC
) const
{
    return linearOnGrid(*x_, cpLower_, xOverC);
}


// * * * * * * * * * * * * * * Static Member Functions * * * * * * * * * * * //

bool Foam::fv::chordwisePressureTable::stripFractions
(
    const scalarField& x,
    const scalarField& dcp,
    const label nStrips,
    const scalar minTotal,
    scalarField& w,
    scalar& total
)
{
    const label n = x.size();

    scalarField cum(n, 0.0);
    for (label i = 1; i < n; ++i)
    {
        cum[i] = cum[i - 1] + 0.5*(dcp[i] + dcp[i - 1])*(x[i] - x[i - 1]);
    }

    scalarField edge(nStrips + 1, 0.0);
    for (label j = 0; j <= nStrips; ++j)
    {
        edge[j] = cumulativeIntegral
        (
            x,
            dcp,
            cum,
            min(x[n - 1], x[0] + (x[n - 1] - x[0])*scalar(j)/nStrips)
        );
    }

    total = edge[nStrips] - edge[0];
    if (mag(total) < max(minTotal, VSMALL))
    {
        return false;
    }

    w.setSize(nStrips);
    scalar sum = 0.0;
    for (label k = 0; k < nStrips; ++k)
    {
        w[k] = (edge[k + 1] - edge[k])/total;
        sum += w[k];
    }

    // Remove the roundoff of the telescoping sum
    for (label k = 0; k < nStrips; ++k)
    {
        w[k] /= sum;
    }

    return true;
}


const Foam::fv::chordwisePressureTable&
Foam::fv::chordwisePressureTable::New(const fileName& path)
{
    static std::map<std::string, std::unique_ptr<chordwisePressureTable>> cache;

    const std::string key(path);
    auto iter = cache.find(key);
    if (iter == cache.end())
    {
        iter = cache.emplace
        (
            key,
            std::unique_ptr<chordwisePressureTable>
            (
                new chordwisePressureTable(path)
            )
        ).first;
    }

    return *(iter->second);
}


Foam::word Foam::fv::chordwisePressureTable::statusName(const status s)
{
    switch (s)
    {
        case OK:          return "ok";
        case ALPHA_RANGE: return "alphaRange";
        case ALPHA_GAP:   return "alphaGap";
        case RE_RANGE:    return "reRange";
        case LOW_LOAD:    return "lowLoad";
        case NOT_FINITE:  return "notFinite";
    }

    return "unknown";
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

Foam::fv::chordwisePressureTable::chordwisePressureTable(const fileName& path)
:
    profile_(),
    path_(path),
    x_(),
    validAlphaMin_(0.0),
    validAlphaMax_(0.0),
    re_(),
    alpha_(),
    dcp_(),
    cpUpper_(),
    cpLower_(),
    cnInt_()
{
    IFstream is(path);
    if (!is.good())
    {
        FatalErrorInFunction
            << "Cannot open chordwise pressure table " << path
            << exit(FatalError);
    }

    const dictionary dict(is);

    profile_ = dict.get<word>("profile");
    x_ = dict.get<scalarField>("x");

    const List<scalar> valid(dict.get<List<scalar>>("validAlpha"));
    if (valid.size() != 2 or not (valid[0] < valid[1]))
    {
        FatalIOErrorInFunction(dict)
            << "validAlpha must be (min max) with min < max, got " << valid
            << " in " << path << exit(FatalIOError);
    }
    validAlphaMin_ = valid[0];
    validAlphaMax_ = valid[1];

    if
    (
        x_.size() < 2
     or mag(x_[0]) > 1e-9
     or mag(x_[x_.size() - 1] - 1.0) > 1e-9
    )
    {
        FatalIOErrorInFunction(dict)
            << "x must have at least two points and span 0 (leading edge) "
            << "to 1 (trailing edge) in " << path << exit(FatalIOError);
    }
    for (label i = 1; i < x_.size(); ++i)
    {
        if (not (x_[i] > x_[i - 1]))
        {
            FatalIOErrorInFunction(dict)
                << "x must be strictly increasing, fails at index " << i
                << " in " << path << exit(FatalIOError);
        }
    }

    const dictionary& tables = dict.subDict("tables");
    const wordList names(tables.toc());
    if (names.empty())
    {
        FatalIOErrorInFunction(tables)
            << "no Reynolds table in " << path << exit(FatalIOError);
    }

    re_.setSize(names.size());
    alpha_.setSize(names.size());
    dcp_.setSize(names.size());
    cpUpper_.setSize(names.size());
    cpLower_.setSize(names.size());
    cnInt_.setSize(names.size());

    forAll(names, iRe)
    {
        const dictionary& t = tables.subDict(names[iRe]);
        re_[iRe] = t.get<scalar>("Re");
        alpha_[iRe] = t.get<scalarField>("alpha");
        const List<scalarField> upper(t.get<List<scalarField>>("cpUpper"));
        const List<scalarField> lower(t.get<List<scalarField>>("cpLower"));

        const scalarField& a = alpha_[iRe];
        if (a.size() < 2 or upper.size() != a.size() or lower.size() != a.size())
        {
            FatalIOErrorInFunction(t)
                << "table " << names[iRe] << " needs at least two alphas and "
                << "one cpUpper and cpLower row per alpha in " << path
                << exit(FatalIOError);
        }
        for (label i = 1; i < a.size(); ++i)
        {
            if (not (a[i] > a[i - 1]))
            {
                FatalIOErrorInFunction(t)
                    << "alpha must be strictly increasing in table "
                    << names[iRe] << " of " << path << exit(FatalIOError);
            }
        }
        if (valid[0] < a[0] or valid[1] > a[a.size() - 1])
        {
            FatalIOErrorInFunction(t)
                << "validAlpha " << valid << " lies outside the alpha range "
                << a[0] << " .. " << a[a.size() - 1] << " of table "
                << names[iRe] << " in " << path << exit(FatalIOError);
        }

        dcp_[iRe].setSize(a.size());
        cpUpper_[iRe] = upper;
        cpLower_[iRe] = lower;
        cnInt_[iRe].setSize(a.size());
        forAll(a, i)
        {
            if (upper[i].size() != x_.size() or lower[i].size() != x_.size())
            {
                FatalIOErrorInFunction(t)
                    << "cp row " << i << " of table " << names[iRe]
                    << " has " << upper[i].size() << "/" << lower[i].size()
                    << " values, x has " << x_.size() << " in " << path
                    << exit(FatalIOError);
            }
            dcp_[iRe][i] = lower[i] - upper[i];

            scalar integral = 0.0;
            for (label k = 1; k < x_.size(); ++k)
            {
                integral +=
                    0.5*(dcp_[iRe][i][k] + dcp_[iRe][i][k - 1])
                   *(x_[k] - x_[k - 1]);
            }
            cnInt_[iRe][i] = integral;
        }
    }

    // Ascending Reynolds numbers
    for (label j = 0; j < re_.size(); ++j)
    {
        for (label i = j + 1; i < re_.size(); ++i)
        {
            if (re_[i] == re_[j])
            {
                FatalIOErrorInFunction(tables)
                    << "two tables share Re " << re_[j] << " in " << path
                    << exit(FatalIOError);
            }
            if (re_[i] < re_[j])
            {
                Foam::Swap(re_[i], re_[j]);
                Foam::Swap(alpha_[i], alpha_[j]);
                Foam::Swap(dcp_[i], dcp_[j]);
                Foam::Swap(cpUpper_[i], cpUpper_[j]);
                Foam::Swap(cpLower_[i], cpLower_[j]);
                Foam::Swap(cnInt_[i], cnInt_[j]);
            }
        }
    }
}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

Foam::fv::chordwisePressureTable::status
Foam::fv::chordwisePressureTable::bracket
(
    label iRe,
    scalar alphaDeg,
    scalar maxAlphaGap,
    label& i,
    scalar& t
) const
{
    const scalarField& a = alpha_[iRe];

    i = 0;
    label hi = a.size() - 1;
    while (hi - i > 1)
    {
        const label mid = (i + hi)/2;
        if (a[mid] <= alphaDeg)
        {
            i = mid;
        }
        else
        {
            hi = mid;
        }
    }

    t = (alphaDeg - a[i])/(a[i + 1] - a[i]);

    // At a tabulated alpha the row is used as is: the gap to its neighbour
    // does not matter. Between rows the gap must be small (a larger one is a
    // non-converged region)
    const bool interior = t > 0.0 and t < 1.0;
    if (interior and a[i + 1] - a[i] > maxAlphaGap + SMALL)
    {
        return ALPHA_GAP;
    }

    return OK;
}


Foam::fv::chordwisePressureTable::status
Foam::fv::chordwisePressureTable::weightsAtRe
(
    label iRe,
    scalar alphaDeg,
    label nStrips,
    scalar maxAlphaGap,
    scalar minTotalCn,
    scalarField& w
) const
{
    label i = 0;
    scalar t = 0.0;
    const status sb = bracket(iRe, alphaDeg, maxAlphaGap, i, t);
    if (sb != OK)
    {
        return sb;
    }

    scalarField w0;
    scalarField w1;
    scalar total = 0.0;
    if (t < 1.0)
    {
        if (not stripFractions(x_, dcp_[iRe][i], nStrips, minTotalCn, w0, total))
        {
            return LOW_LOAD;
        }
    }
    if (t > 0.0)
    {
        if
        (
            not stripFractions
            (
                x_, dcp_[iRe][i + 1], nStrips, minTotalCn, w1, total
            )
        )
        {
            return LOW_LOAD;
        }
    }

    if (t <= 0.0)
    {
        w = w0;
    }
    else if (t >= 1.0)
    {
        w = w1;
    }
    else
    {
        w = (1.0 - t)*w0 + t*w1;
    }

    return OK;
}


Foam::fv::chordwisePressureTable::status
Foam::fv::chordwisePressureTable::rowsAtRe
(
    label iRe,
    scalar alphaDeg,
    scalar maxAlphaGap,
    scalar minTotalCn,
    scalarField& upper,
    scalarField& lower
) const
{
    label i = 0;
    scalar t = 0.0;
    const status sb = bracket(iRe, alphaDeg, maxAlphaGap, i, t);
    if (sb != OK)
    {
        return sb;
    }

    // Same guard as the strip weights: every row that is used
    if
    (
        (t < 1.0 and mag(cnInt_[iRe][i]) < max(minTotalCn, VSMALL))
     or (t > 0.0 and mag(cnInt_[iRe][i + 1]) < max(minTotalCn, VSMALL))
    )
    {
        return LOW_LOAD;
    }

    if (t <= 0.0)
    {
        upper = cpUpper_[iRe][i];
        lower = cpLower_[iRe][i];
    }
    else if (t >= 1.0)
    {
        upper = cpUpper_[iRe][i + 1];
        lower = cpLower_[iRe][i + 1];
    }
    else
    {
        upper = (1.0 - t)*cpUpper_[iRe][i] + t*cpUpper_[iRe][i + 1];
        lower = (1.0 - t)*cpLower_[iRe][i] + t*cpLower_[iRe][i + 1];
    }

    return OK;
}


Foam::fv::chordwisePressureTable::status
Foam::fv::chordwisePressureTable::sideProfileAt
(
    scalar alphaDeg,
    scalar Re,
    scalar alphaMin,
    scalar alphaMax,
    scalar maxAlphaGap,
    scalar minTotalCn,
    sideProfile& p
) const
{
    if (not std::isfinite(alphaDeg) or not std::isfinite(Re))
    {
        return NOT_FINITE;
    }

    if
    (
        alphaDeg < max(alphaMin, validAlphaMin_)
     or alphaDeg > min(alphaMax, validAlphaMax_)
    )
    {
        return ALPHA_RANGE;
    }

    scalarField upper;
    scalarField lower;
    status s = OK;

    if (re_.size() == 1)
    {
        s = rowsAtRe(0, alphaDeg, maxAlphaGap, minTotalCn, upper, lower);
    }
    else
    {
        if (Re < re_[0] or Re > re_[re_.size() - 1])
        {
            return RE_RANGE;
        }

        label j = 0;
        while (j < re_.size() - 2 and re_[j + 1] <= Re)
        {
            ++j;
        }

        scalarField upperA;
        scalarField lowerA;
        scalarField upperB;
        scalarField lowerB;
        s = rowsAtRe(j, alphaDeg, maxAlphaGap, minTotalCn, upperA, lowerA);
        if (s == OK)
        {
            s = rowsAtRe
            (
                j + 1, alphaDeg, maxAlphaGap, minTotalCn, upperB, lowerB
            );
        }
        if (s == OK)
        {
            const scalar t = Foam::log(Re/re_[j])/Foam::log(re_[j + 1]/re_[j]);
            upper = (1.0 - t)*upperA + t*upperB;
            lower = (1.0 - t)*lowerA + t*lowerB;
        }
    }

    if (s != OK)
    {
        return s;
    }

    // Integral of the interpolated pair (linear in the rows)
    scalar cn = 0.0;
    for (label k = 1; k < x_.size(); ++k)
    {
        cn +=
            0.5*((lower[k] - upper[k]) + (lower[k - 1] - upper[k - 1]))
           *(x_[k] - x_[k - 1]);
    }

    p = sideProfile(x_, upper, lower, cn);

    return OK;
}


Foam::fv::chordwisePressureTable::status
Foam::fv::chordwisePressureTable::cpSides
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
) const
{
    sideProfile p;
    const status s = sideProfileAt
    (
        alphaDeg, Re, alphaMin, alphaMax, maxAlphaGap, minTotalCn, p
    );

    if (s == OK)
    {
        cpUpper = p.cpUpper(xOverC);
        cpLower = p.cpLower(xOverC);
    }

    return s;
}


Foam::fv::chordwisePressureTable::status
Foam::fv::chordwisePressureTable::stripWeights
(
    scalar alphaDeg,
    scalar Re,
    label nStrips,
    scalar alphaMin,
    scalar alphaMax,
    scalar maxAlphaGap,
    scalar minTotalCn,
    scalarField& w
) const
{
    if (not std::isfinite(alphaDeg) or not std::isfinite(Re) or nStrips < 1)
    {
        return NOT_FINITE;
    }

    if
    (
        alphaDeg < max(alphaMin, validAlphaMin_)
     or alphaDeg > min(alphaMax, validAlphaMax_)
    )
    {
        return ALPHA_RANGE;
    }

    scalarField result;
    status s = OK;

    if (re_.size() == 1)
    {
        s = weightsAtRe(0, alphaDeg, nStrips, maxAlphaGap, minTotalCn, result);
    }
    else
    {
        if (Re < re_[0] or Re > re_[re_.size() - 1])
        {
            return RE_RANGE;
        }

        label j = 0;
        while (j < re_.size() - 2 and re_[j + 1] <= Re)
        {
            ++j;
        }

        scalarField wA;
        scalarField wB;
        s = weightsAtRe(j, alphaDeg, nStrips, maxAlphaGap, minTotalCn, wA);
        if (s == OK)
        {
            s = weightsAtRe
            (
                j + 1, alphaDeg, nStrips, maxAlphaGap, minTotalCn, wB
            );
        }
        if (s == OK)
        {
            const scalar t = Foam::log(Re/re_[j])/Foam::log(re_[j + 1]/re_[j]);
            result = (1.0 - t)*wA + t*wB;
        }
    }

    if (s != OK)
    {
        return s;
    }

    // Interpolated rows each sum to one; remove the remaining roundoff
    result /= sum(result);
    w = result;

    return OK;
}


// ************************************************************************* //
