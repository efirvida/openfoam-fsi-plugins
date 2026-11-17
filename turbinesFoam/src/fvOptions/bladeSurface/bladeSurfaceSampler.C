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

#include "bladeSurfaceSampler.H"
#include "actuatorLineElement.H"
#include "volFields.H"
#include "mathematicalConstants.H"
#include "PstreamReduceOps.H"
#include "SVD.H"

#include <chrono>

// * * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * //

namespace Foam
{
namespace fv
{

//- Base-sampler dictionary: the injected construction frame provides the
//  body-frame defaults; a user bodyOrigin/bodyAxis still wins (D5)
static dictionary bladeBaseDict(const dictionary& dict)
{
    dictionary baseDict(dict);

    if (!baseDict.found("bodyOrigin") && dict.found("surfaceOrigin"))
    {
        baseDict.add("bodyOrigin", dict.get<vector>("surfaceOrigin"));
    }

    if (!baseDict.found("bodyAxis") && dict.found("surfaceSpanDirection"))
    {
        baseDict.add("bodyAxis", dict.get<vector>("surfaceSpanDirection"));
    }

    return baseDict;
}

} // End namespace fv
} // End namespace Foam


Foam::point Foam::fv::bladeSurfaceSampler::rawToCanonical(const point& p) const
{
    if (!bladeRootFrame_)
    {
        return p;
    }

    // Frame f (+z span from the blade root, +x chord TE->LE, +y suction) to
    // the canonical frame (+z span from the rotor origin, +y chord TE->LE,
    // +x = y ^ z): Rz(+90 deg), x_c = -y_f, y_c = x_f, z_c = z_f + offset
    return point(-p.y(), p.x(), p.z() + rootOffset_);
}


Foam::vector Foam::fv::bladeSurfaceSampler::rawToCanonicalVector
(
    const vector& v
) const
{
    if (!bladeRootFrame_)
    {
        return v;
    }

    return vector(-v.y(), v.x(), v.z());
}


void Foam::fv::bladeSurfaceSampler::placeCanonicalNodes()
{
    // Raw STL centroids in the canonical generation frame (design 4.4); a
    // blade-root-frame file is first mapped to it
    canonicalNodes_ = positions_;

    if (bladeRootFrame_)
    {
        forAll(canonicalNodes_, i)
        {
            canonicalNodes_[i] = rawToCanonical(canonicalNodes_[i]);
        }

        forAll(normals_, i)
        {
            normals_[i] = rawToCanonicalVector(normals_[i]);
        }
    }

    // Columns are the construction axes expressed in the global frame:
    // X_global = surfaceOrigin + x_gen*normal + y_gen*chord + z_gen*span
    const tensor canonicalToGlobal
    (
        normalAxis_.x(), chordAxis_.x(), spanAxis_.x(),
        normalAxis_.y(), chordAxis_.y(), spanAxis_.y(),
        normalAxis_.z(), chordAxis_.z(), spanAxis_.z()
    );

    forAll(positions_, i)
    {
        positions_[i] = surfaceOrigin_ + (canonicalToGlobal & canonicalNodes_[i]);
    }

    forAll(normals_, i)
    {
        normals_[i] = canonicalToGlobal & normals_[i];
    }

    // The FSI vertex cloud goes through the very same transform as the
    // centroids (S9): raw -> canonical -> global, kept as one affine map
    // (R, t) so the structural participant can reproduce it
    tensor rawToCanonicalR = tensor::I;
    vector rawToCanonicalT = vector::zero;

    if (bladeRootFrame_)
    {
        rawToCanonicalR = tensor(0, -1, 0, 1, 0, 0, 0, 0, 1);
        rawToCanonicalT = vector(0, 0, rootOffset_);
    }

    setPlacement
    (
        canonicalToGlobal & rawToCanonicalR,
        surfaceOrigin_ + (canonicalToGlobal & rawToCanonicalT)
    );

    updateBodyFrame();
}


void Foam::fv::bladeSurfaceSampler::buildPartition
(
    PtrList<actuatorLineElement>& elements
)
{
    const label nElements = elements.size();

    // Element stations: the same monotone span coordinate as the nodes (D4)
    elementStation_.setSize(nElements);

    forAll(elements, e)
    {
        elementStation_[e] =
            (elements[e].position() - surfaceOrigin_) & spanAxis_;
    }

    station_.setSize(nNodes());

    forAll(positions_, i)
    {
        station_[i] = (positions_[i] - surfaceOrigin_) & spanAxis_;
    }

    // 1-D Voronoi partition: every node belongs to the element with the
    // nearest station, i.e. patch boundaries at the element-station midpoints
    // and open first/last patches at the root/tip ends
    patch_.setSize(nNodes());
    patchArea_.setSize(nElements, 0.0);

    forAll(station_, i)
    {
        scalar bestDist = VGREAT;
        label best = 0;

        forAll(elementStation_, e)
        {
            const scalar dist = mag(station_[i] - elementStation_[e]);

            if (dist < bestDist)
            {
                bestDist = dist;
                best = e;
            }
        }

        patch_[i] = best;
        patchArea_[best] += areas_[i];
    }

    // Fatal invariant: every element owns a non-empty patch (checked before
    // the area shares divide by the patch area)
    forAll(patchArea_, e)
    {
        if (patchArea_[e] <= 0.0)
        {
            FatalErrorInFunction
                << "Blade surface element patch " << e << " is empty: the "
                << "element station " << elementStation_[e]
                << " owns no face centroid" << nl
                << exit(FatalError);
        }
    }

    // Chord fraction from the assigned element's frame (LE-based, D4.4) and
    // the area share of each node in its patch (D4.3)
    chordFraction_.setSize(nNodes());
    patchAreaShare_.setSize(nNodes());

    forAll(positions_, i)
    {
        const label e = patch_[i];

        const vector chordUnit =
            elements[e].chordDirection()/mag(elements[e].chordDirection());

        chordFraction_[i] =
            elements[e].chordMount()
          - ((positions_[i] - elements[e].position()) & chordUnit)
            /elements[e].chordLength();

        patchAreaShare_[i] = areas_[i]/patchArea_[e];
    }

    // Fatal invariant: the patch areas sum to the total surface area
    scalar totalArea = 0.0;
    scalar patchAreaSum = 0.0;

    forAll(areas_, i)
    {
        totalArea += areas_[i];
    }

    forAll(patchArea_, e)
    {
        patchAreaSum += patchArea_[e];
    }

    if (mag(patchAreaSum - totalArea) > 1e-10*max(totalArea, VSMALL))
    {
        FatalErrorInFunction
            << "Blade surface patch areas (" << patchAreaSum
            << ") do not sum to the total surface area (" << totalArea << ")"
            << nl << exit(FatalError);
    }
}


void Foam::fv::bladeSurfaceSampler::reportRegistration
(
    PtrList<actuatorLineElement>& elements
) const
{
    const label nElements = elements.size();
    const labelList sampled
    (
        {0, nElements/4, nElements/2, (3*nElements)/4, nElements - 1}
    );

    Info<< "Blade surface registration (chord_fraction of the element "
        << "patch vs the element chord line):" << nl;

    forAll(sampled, k)
    {
        const label e = sampled[k];

        scalar cfMin = VGREAT;
        scalar cfMax = -VGREAT;

        forAll(patch_, i)
        {
            if (patch_[i] == e)
            {
                cfMin = min(cfMin, chordFraction_[i]);
                cfMax = max(cfMax, chordFraction_[i]);
            }
        }

        const scalar c = elements[e].chordLength();
        const scalar radius =
            (elements[e].position() - surfaceOrigin_) & spanAxis_;

        // A patch centred on the element has (cfMin + cfMax)/2 = 1/2; the
        // chord_fraction decreases along the chord unit, so the patch lies
        // (0.5 - mid)*c along +chord of where it should
        const scalar shift = (0.5 - 0.5*(cfMin + cfMax))*c;

        Info<< "  element " << e << ": r " << radius << ", chord " << c
            << ", chord_fraction [" << cfMin << ", " << cfMax << "]"
            << ", shift along chord " << shift << " m, in-plane angle "
            << shift/max(radius, SMALL) << " rad" << nl;
    }

    Info<< endl;
}


Foam::scalar Foam::fv::bladeSurfaceSampler::nodeSupport(const scalar h) const
{
    if (kernelMode_ == "gaussian")
    {
        // Truncated Gaussian: eps = 2*cbrt(V)*meshFactor, support
        // eps*sqrt(ln(1000)) (actuatorSurfaceElement::applyForceField)
        return 2.0*h*meshFactor_*Foam::sqrt(Foam::log(1.0/0.001));
    }

    // [YangSotiropoulos2018] cosine kernel, support |r| <= 2.5 (Eq. 8)
    return 2.5*h;
}


void Foam::fv::bladeSurfaceSampler::refreshNodeH()
{
    // One findCell per node plus ONE list reduction. The node set is replicated
    // on every rank and each node's containing cell lives on its owner, so the
    // per-node sentinel has to be reduced globally: a per-node reduce() would be
    // one collective per node (100 236 of them on the IEA 15 MW surface).
    const std::chrono::steady_clock::time_point searchStart =
        std::chrono::steady_clock::now();

    // findCell() builds the face-diagonal decomposition on its first call, and
    // that construction is collective. With the bounds prefilter below a rank
    // may never call findCell(), so build it on every rank first (cached
    // after the first call), or the ranks that do call it deadlock
    (void)mesh_.tetBasePtIs();

    // First refresh (from any caller), or a background mesh that moved or
    // changed topology: rebuild the local bounds and drop the seeds, whose
    // cell labels may no longer exist. moving()/topoChanging() are global
    // flags, so every rank takes the same branch. Local (not globally
    // reduced) point bounds, inflated so that round-off on the box faces can
    // never drop a node findCell() would place
    if
    (
        nodeCell_.size() != nNodes()
     || mesh_.moving()
     || mesh_.topoChanging()
    )
    {
        localBounds_ = boundBox(mesh_.points(), false);
        localBounds_.inflate(1e-6);

        nodeCell_.setSize(nNodes());
        nodeCell_ = -1;
    }

    List<scalar> h(nNodes(), VGREAT);

    forAll(positions_, i)
    {
        // Exact prefilter: findCell() cannot succeed outside the local
        // points, and it is far from free there (an octree descent plus
        // tet tests of a boundary leaf)
        const point& p = positions_[i];

        if (!localBounds_.contains(p))
        {
            nodeCell_[i] = -1;
            continue;
        }

        // Seeded search: the previous cell and its face neighbours, with the
        // same CELL_TETS inside test findCell() applies to its octree leaf,
        // then the octree search when the node left that neighbourhood
        label cellI = -1;
        const label seed = nodeCell_[i];

        if (seed >= 0)
        {
            if (mesh_.pointInCell(p, seed, polyMesh::CELL_TETS))
            {
                cellI = seed;
            }
            else
            {
                const labelList& nbrs = mesh_.cellCells()[seed];

                forAll(nbrs, k)
                {
                    if (mesh_.pointInCell(p, nbrs[k], polyMesh::CELL_TETS))
                    {
                        cellI = nbrs[k];
                        break;
                    }
                }
            }
        }

        if (cellI < 0)
        {
            cellI = mesh_.findCell(p);
        }

        nodeCell_[i] = cellI;

        if (cellI >= 0)
        {
            h[i] = Foam::cbrt(mesh_.V()[cellI]);
        }
    }

    // One MPI_Allreduce on the whole list (UList::begin() is not a raw pointer
    // in v2506 and this overload's tag has no default, so the contiguous array
    // is taken as &h[0] with an explicit message tag)
    const std::chrono::steady_clock::time_point reduceStart =
        std::chrono::steady_clock::now();

    reduce(&h[0], int(h.size()), minOp<scalar>(), UPstream::msgType());

    const std::chrono::steady_clock::time_point reduceEnd =
        std::chrono::steady_clock::now();

    refreshSearchSeconds_ +=
        std::chrono::duration<scalar>(reduceStart - searchStart).count();
    refreshReduceSeconds_ +=
        std::chrono::duration<scalar>(reduceEnd - reduceStart).count();

    forAll(h, i)
    {
        if (!(h[i] < VGREAT))
        {
            FatalErrorInFunction
                << "Blade surface sample " << i << " at " << positions_[i]
                << " not found in mesh" << nl
                << exit(FatalError);
        }
    }

    nodeH_ = h;
}


void Foam::fv::bladeSurfaceSampler::buildBins()
{
    // Per-node local cell size at the construction geometry: the kernel width
    // and the query support follow the cells the node is actually in, and
    // refreshNodeH() keeps them following the nodes as the blade rotates
    nodeH_.setSize(nNodes());
    refreshNodeH();

    scalar minSupport = VGREAT;

    forAll(nodeH_, i)
    {
        minSupport = min(minSupport, nodeSupport(nodeH_[i]));
    }

    // A rank with no local cells owns no receiving cell: empty bins
    if (mesh_.nCells() == 0)
    {
        nBinsX_ = 0;
        nBinsY_ = 0;
        nBinsZ_ = 0;
        bins_.clear();
        return;
    }

    // Per-rank bounding box of the local cell centres
    point minC(VGREAT, VGREAT, VGREAT);
    point maxC(-VGREAT, -VGREAT, -VGREAT);

    forAll(mesh_.C(), cellI)
    {
        const point& C = mesh_.C()[cellI];

        minC.x() = min(minC.x(), C.x());
        minC.y() = min(minC.y(), C.y());
        minC.z() = min(minC.z(), C.z());
        maxC.x() = max(maxC.x(), C.x());
        maxC.y() = max(maxC.y(), C.y());
        maxC.z() = max(maxC.z(), C.z());
    }

    // Uniform bin grid, bin size max(min_i support_i, small) (D6)
    scalar binSize = max(minSupport, SMALL);

    label nBinsX = 0;
    label nBinsY = 0;
    label nBinsZ = 0;

    // Memory guard: a pathological support-to-box ratio must not allocate an
    // unbounded number of (mostly empty) bins. Enlarging the bins keeps the
    // query correct because the support prefilter below still removes every
    // cell outside the node's support box; it only adds a few candidate
    // entries per node.
    const scalar maxBins = 1e6;

    do
    {
        nBinsX = max(label((maxC.x() - minC.x())/binSize) + 1, label(1));
        nBinsY = max(label((maxC.y() - minC.y())/binSize) + 1, label(1));
        nBinsZ = max(label((maxC.z() - minC.z())/binSize) + 1, label(1));

        if (scalar(nBinsX)*scalar(nBinsY)*scalar(nBinsZ) <= maxBins)
        {
            break;
        }

        binSize *= 2.0;
    }
    while (true);

    // The grid is the reusable part of the query: it depends on the mesh only.
    // The per-node query is done at distribution time, from the node's current
    // position (the nodes rotate through the mesh; a per-node list cached here
    // would be bound to the construction azimuth).
    binMin_ = minC;
    binSize_ = binSize;
    nBinsX_ = nBinsX;
    nBinsY_ = nBinsY;
    nBinsZ_ = nBinsZ;

    bins_.setSize(nBinsX_*nBinsY_*nBinsZ_);

    forAll(mesh_.C(), cellI)
    {
        const point& C = mesh_.C()[cellI];

        const label ix =
            min(max(label((C.x() - minC.x())/binSize), label(0)), nBinsX - 1);
        const label iy =
            min(max(label((C.y() - minC.y())/binSize), label(0)), nBinsY - 1);
        const label iz =
            min(max(label((C.z() - minC.z())/binSize), label(0)), nBinsZ - 1);

        bins_[(iz*nBinsY_ + iy)*nBinsX_ + ix].append(cellI);
    }
}


Foam::tensor Foam::fv::bladeSurfaceSampler::rotationMatrix
(
    const vector& axis,
    const scalar radians
)
{
    // Same arithmetic as actuatorLineElement::rotate (from SOWFA) so the
    // surface stays in lockstep with the blade elements
    tensor RM;
    const scalar angle = radians;

    RM.xx() = sqr(axis.x()) + (1.0 - sqr(axis.x()))*cos(angle);
    RM.xy() = axis.x()*axis.y()*(1.0 - cos(angle)) - axis.z()*sin(angle);
    RM.xz() = axis.x()*axis.z()*(1.0 - cos(angle)) + axis.y()*sin(angle);
    RM.yx() = axis.x()*axis.y()*(1.0 - cos(angle)) + axis.z()*sin(angle);
    RM.yy() = sqr(axis.y()) + (1.0 - sqr(axis.y()))*cos(angle);
    RM.yz() = axis.y()*axis.z()*(1.0 - cos(angle)) - axis.x()*sin(angle);
    RM.zx() = axis.x()*axis.z()*(1.0 - cos(angle)) - axis.y()*sin(angle);
    RM.zy() = axis.y()*axis.z()*(1.0 - cos(angle)) + axis.x()*sin(angle);
    RM.zz() = sqr(axis.z()) + (1.0 - sqr(axis.z()))*cos(angle);

    return RM;
}


void Foam::fv::bladeSurfaceSampler::rotateGeometry
(
    const point& rotationPoint,
    const vector& axis,
    const scalar radians
)
{
    const tensor RM = rotationMatrix(axis, radians);

    forAll(positions_, i)
    {
        positions_[i] = rotationPoint + (RM & (positions_[i] - rotationPoint));
    }

    forAll(normals_, i)
    {
        normals_[i] = RM & normals_[i];
    }

    // The FSI vertex cloud follows the same rigid motion as the centroids
    rotatePlacement(rotationPoint, RM);

    // The pitch frame is rigidly attached to the surface
    pitchPoint_ = rotationPoint + (RM & (pitchPoint_ - rotationPoint));
    pitchAxis_ = RM & pitchAxis_;

    updateBodyFrame();

    // The nodes changed cells: h_i (the kernel width) must follow the mesh the
    // node is actually in
    refreshNodeH();
}


Foam::label Foam::fv::bladeSurfaceSampler::scanNode
(
    volVectorField* ffPtr,
    const label i,
    const vector& F,
    const scalar denom,
    scalar& sumWV
) const
{
    // A rank with no local cell owns no receiving cell
    if (nBinsX_ == 0)
    {
        return 0;
    }

    const point& X = positions_[i];
    const scalar h = nodeH_[i];
    const scalar s = nodeSupport(h);
    const scalar eps = 2.0*h*meshFactor_;

    const scalarField& V = mesh_.V();
    const vectorField& C = mesh_.C();

    const label i0x =
        min(max(label((X.x() - s - binMin_.x())/binSize_), label(0)), nBinsX_ - 1);
    const label i1x =
        min(max(label((X.x() + s - binMin_.x())/binSize_), label(0)), nBinsX_ - 1);
    const label i0y =
        min(max(label((X.y() - s - binMin_.y())/binSize_), label(0)), nBinsY_ - 1);
    const label i1y =
        min(max(label((X.y() + s - binMin_.y())/binSize_), label(0)), nBinsY_ - 1);
    const label i0z =
        min(max(label((X.z() - s - binMin_.z())/binSize_), label(0)), nBinsZ_ - 1);
    const label i1z =
        min(max(label((X.z() + s - binMin_.z())/binSize_), label(0)), nBinsZ_ - 1);

    label visited = 0;

    for (label iz = i0z; iz <= i1z; ++iz)
    {
        for (label iy = i0y; iy <= i1y; ++iy)
        {
            for (label ix = i0x; ix <= i1x; ++ix)
            {
                const List<label>& bin =
                    bins_[(iz*nBinsY_ + iy)*nBinsX_ + ix];

                forAll(bin, k)
                {
                    const label cellI = bin[k];
                    const vector d = C[cellI] - X;

                    // S1 axis-aligned prefilter on the kernel support
                    if
                    (
                        mag(d.x()) > s
                     || mag(d.y()) > s
                     || mag(d.z()) > s
                    )
                    {
                        continue;
                    }

                    scalar w = 0.0;

                    if (kernelMode_ == "gaussian")
                    {
                        // No-mesh ASM Gaussian ablation: the dimensionless cell
                        // weight is V_c*phi so that F*(w/V_c) below is the
                        // element's exp(-d^2/eps^2)/(eps^3*pi^1.5) factor
                        w =
                            V[cellI]*Foam::exp(-magSqr(d)/sqr(eps))
                           /(Foam::pow(eps, 3)
                             *Foam::pow(constant::mathematical::pi, 1.5));
                    }
                    else
                    {
                        w = kernel(d.x()/h)*kernel(d.y()/h)*kernel(d.z()/h);
                    }

                    if (w > 0.0)
                    {
                        if (!ffPtr)
                        {
                            // cosineConservative denominator pass: local
                            // part of Sum_c' w_c' V_c'
                            sumWV += w*V[cellI];
                        }
                        else if (denom >= 0.0)
                        {
                            // cosineConservative: f_c = F w_c/Sum(w V), so
                            // that Sum f_c V_c = F exactly
                            (*ffPtr)[cellI] -= F*(w/denom);
                        }
                        else
                        {
                            // Eq. 18 with the [YangSotiropoulos2018]'s negative sign: the distributed
                            // force acts on the flow, F acts on the blade
                            (*ffPtr)[cellI] -= F*(w/V[cellI]);
                        }

                        ++visited;
                    }
                }
            }
        }
    }

    return visited;
}


Foam::label Foam::fv::bladeSurfaceSampler::distributeNodeForce
(
    volVectorField& ff,
    const label i,
    const vector& F
) const
{
    scalar unused = 0.0;

    return scanNode(&ff, i, F, -1.0, unused);
}


void Foam::fv::bladeSurfaceSampler::distributeNodeForces
(
    volVectorField& ff,
    const List<vector>& nodeForces,
    label& localCandidates,
    label& localMax
) const
{
    localCandidates = 0;
    localMax = 0;

    if (kernelMode_ == "cosineConservative")
    {
        // Per-node denominator Sum_c' w_c' V_c' over ALL ranks: the node set
        // is replicated and a support crossing a processor boundary has its
        // cells on several ranks, so the local sums are combined with ONE
        // list reduction (collective, every rank calls it, also those that
        // own no receiving cell)
        List<scalar> denom(nodeForces.size(), 0.0);

        forAll(nodeForces, i)
        {
            scalar sumWV = 0.0;
            scanNode(nullptr, i, vector::zero, -1.0, sumWV);
            denom[i] = sumWV;
        }

        if (denom.size())
        {
            reduce
            (
                &denom[0],
                int(denom.size()),
                sumOp<scalar>(),
                UPstream::msgType()
            );
        }

        label nZero = 0;

        forAll(nodeForces, i)
        {
            if (denom[i] <= VSMALL)
            {
                // No receiving cell anywhere: nothing can be deposited, as
                // the cosine path does for an empty support. Counted
                ++nZero;
                continue;
            }

            scalar unused = 0.0;
            const label visited =
                scanNode(&ff, i, nodeForces[i], denom[i], unused);

            localCandidates += visited;
            localMax = max(localMax, visited);
        }

        zeroSupportNodes_ = nZero;

        if (nZero)
        {
            WarningInFunction
                << nZero << " blade surface nodes have a support with no "
                << "receiving cell (zero total weight): their force is not "
                << "deposited" << endl;
        }

        return;
    }

    forAll(nodeForces, i)
    {
        const label visited = distributeNodeForce(ff, i, nodeForces[i]);

        localCandidates += visited;
        localMax = max(localMax, visited);
    }
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

Foam::fv::bladeSurfaceSampler::bladeSurfaceSampler
(
    const dictionary& dict,
    const fvMesh& mesh,
    PtrList<actuatorLineElement>& elements
)
:
    surfaceSamplerBase(bladeBaseDict(dict), mesh, "surfaceGeometry"),
    canonicalNodes_(),
    station_(),
    chordFraction_(),
    patch_(),
    patchAreaShare_(),
    nodeH_(),
    zeroSupportNodes_(0),
    refreshSearchSeconds_(0.0),
    refreshReduceSeconds_(0.0),
    localBounds_(),
    nodeCell_(),
    nodeForces_(),
    forces_(),
    bins_(),
    binMin_(point::zero),
    binSize_(0.0),
    nBinsX_(0),
    nBinsY_(0),
    nBinsZ_(0),
    elementStation_(),
    patchArea_(),
    surfaceOrigin_(dict.lookupOrDefault("surfaceOrigin", bodyOrigin_)),
    spanAxis_(vector(0, 0, 1)),
    chordAxis_(vector(0, 1, 0)),
    normalAxis_(vector(1, 0, 0)),
    pitchAxis_(vector(0, 0, 1)),
    pitchPoint_(vector::zero),
    kernelMode_(dict.lookupOrDefault<word>("kernel", "cosine")),
    meshFactor_(1.0),
    bladeRootFrame_(false),
    rootOffset_(0.0)
{
    // Input frame of the surface file (default: the legacy canonical frame)
    {
        const word frame = dict.getOrDefault<word>("surfaceFrame", "canonical");

        if (frame == "bladeRoot")
        {
            bladeRootFrame_ = true;

            if (!dict.found("surfaceRootOffset"))
            {
                FatalIOErrorInFunction(dict)
                    << "surfaceFrame bladeRoot requires 'surfaceRootOffset', "
                    << "the distance in metres along the span from the rotor "
                    << "origin to the blade-root origin of the surface file "
                    << "(the hub radius)" << nl
                    << exit(FatalIOError);
            }

            rootOffset_ = dict.get<scalar>("surfaceRootOffset");
        }
        else if (frame != "canonical")
        {
            FatalIOErrorInFunction(dict)
                << "Unknown surfaceFrame '" << frame << "'" << nl
                << "Valid frames: canonical (default), bladeRoot" << nl
                << exit(FatalIOError);
        }
    }

    // The fem-shell contract registers the raw file vertices as the structural
    // mesh coordinates, so the file must be in the structural frame f
    if (fsiFemShell() && !bladeRootFrame_)
    {
        FatalIOErrorInFunction(dict)
            << "fsi contract femShell requires surfaceFrame bladeRoot: the "
            << "surface file is the structural mesh frame f (+z span from "
            << "the blade root)" << nl
            << exit(FatalIOError);
    }

    if (elements.size() == 0)
    {
        FatalErrorInFunction
            << "The blade surface sampler requires at least one actuator line "
            << "element to associate the surface nodes with" << nl
            << exit(FatalError);
    }

    if
    (
        kernelMode_ != "cosine"
     && kernelMode_ != "cosineConservative"
     && kernelMode_ != "gaussian"
    )
    {
        FatalErrorInFunction
            << "Unknown blade surface kernel '" << kernelMode_ << "'" << nl
            << "Valid kernels: cosine (paper Eq. 8), cosineConservative "
            << "(cosine weights normalised to Sum f V = F), gaussian (ablation)"
            << nl << exit(FatalError);
    }

    // Construction frame (D5): the injected surface* entries are the defaults,
    // a user bodyOrigin/bodyAxis override wins
    spanAxis_ = dict.lookupOrDefault
    (
        "surfaceSpanDirection",
        dict.lookupOrDefault("bodyAxis", vector(0, 0, 1))
    );

    if (mag(spanAxis_) < SMALL)
    {
        FatalErrorInFunction
            << "The construction span direction must be non-zero" << nl
            << exit(FatalError);
    }
    spanAxis_ /= mag(spanAxis_);

    chordAxis_ = dict.lookupOrDefault
    (
        "surfaceChordDirection",
        vector(0, 1, 0)
    );

    if (mag(chordAxis_) < SMALL)
    {
        FatalErrorInFunction
            << "The construction chord direction must be non-zero" << nl
            << exit(FatalError);
    }
    chordAxis_ /= mag(chordAxis_);

    // Canonical frame: the injected span is tipPoint - rootPoint of the
    // element points, which sit (chordMount - 0.25) chords behind the
    // quarter-chord axis, so a chordMount or chord change between the root
    // and the tip tilts it in the rotor plane (Phase VI: 0.0081 rad, the
    // STL sections end up 0.016-0.10 chords off the element line growing
    // with r). The sampler rebuilds the span from the element quarter-chord
    // points, which pitch leaves fixed, i.e. the same coned/prebent axis the
    // elements are laid on. A bladeRoot surface keeps its injected coned span
    {
        const label last = elements.size() - 1;

        if (!bladeRootFrame_ && !dict.found("bodyAxis") && last > 0)
        {
            FixedList<vector, 2> quarterChord;

            forAll(quarterChord, k)
            {
                actuatorLineElement& el = elements[k == 0 ? 0 : last];
                const vector chordUnit =
                    el.chordDirection()/mag(el.chordDirection());

                quarterChord[k] =
                    el.position()
                  + (el.chordMount() - 0.25)*el.chordLength()*chordUnit;
            }

            const vector axis = quarterChord[1] - quarterChord[0];

            if (mag(axis) > SMALL && (axis & spanAxis_) > 0.0)
            {
                spanAxis_ = axis/mag(axis);
            }
        }
    }

    normalAxis_ = chordAxis_ ^ spanAxis_;

    if (mag(normalAxis_) < SMALL)
    {
        FatalErrorInFunction
            << "The construction span and chord directions must not be "
            << "parallel" << nl << exit(FatalError);
    }
    normalAxis_ /= mag(normalAxis_);

    // Pitch frame: the root element's own pitch axis and quarter-chord point
    // (D5; the element pitch axis is anti-parallel to the outward span in the
    // Phase VI orientation, so the raw radians are forwarded about the element
    // axis, not the construction span)
    pitchAxis_ = elements[0].spanDirection();

    if (mag(pitchAxis_) < SMALL)
    {
        FatalErrorInFunction
            << "The root element span direction must be non-zero" << nl
            << exit(FatalError);
    }
    pitchAxis_ /= mag(pitchAxis_);

    {
        const vector chordUnit =
            elements[0].chordDirection()/mag(elements[0].chordDirection());

        pitchPoint_ =
            elements[0].position()
          + (elements[0].chordMount() - 0.25)
           *elements[0].chordLength()*chordUnit;
    }

    // Gaussian width: the surface subdict, then the blade's profileData
    // GaussianCoeffs (the owning element dicts carry it), else the element
    // default 2.0 (D7)
    if (kernelMode_ == "gaussian")
    {
        meshFactor_ = dict.lookupOrDefault<scalar>("meshFactor", -1.0);

        if (meshFactor_ < 0.0)
        {
            const dictionary gauss =
                dict.subOrEmptyDict("profileData").subOrEmptyDict
                (
                    "GaussianCoeffs"
                );

            meshFactor_ = gauss.lookupOrDefault<scalar>("meshFactor", -1.0);
        }

        if (meshFactor_ < 0.0)
        {
            const dictionary gauss =
                elements[0].profileDict().subOrEmptyDict("GaussianCoeffs");

            meshFactor_ = gauss.lookupOrDefault<scalar>("meshFactor", 2.0);
        }

        if (meshFactor_ <= 0.0)
        {
            FatalErrorInFunction
                << "The Gaussian 'meshFactor' must be positive" << nl
                << exit(FatalError);
        }
    }

    // Canonical STL nodes -> rotor frame, station/chord association and the
    // patch partition
    placeCanonicalNodes();
    buildPartition(elements);

    if (dict.getOrDefault<bool>("reportRegistration", false))
    {
        reportRegistration(elements);
    }

    nodeForces_.setSize(nNodes(), vector::zero);
    forces_.setSize(nNodes(), vector::zero);

    // Per-node cell size, kernel support and the per-rank bin grid (once: the
    // background mesh is static; the nodes are not, so the query and h_i are
    // refreshed when the geometry moves)
    buildBins();

    Info<< "Blade surface sampler: " << nNodes() << " nodes over "
        << elements.size() << " element patches, kernel " << kernelMode_;

    if (kernelMode_ == "gaussian")
    {
        Info<< " (meshFactor " << meshFactor_ << ")";
    }

    Info<< endl;
}


// * * * * * * * * * * * * * * * * Destructor  * * * * * * * * * * * * * * * //

Foam::fv::bladeSurfaceSampler::~bladeSurfaceSampler()
{}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

void Foam::fv::bladeSurfaceSampler::rotate
(
    const point& rotationPoint,
    const vector& axis,
    const scalar radians
)
{
    if (mag(axis) < SMALL)
    {
        FatalErrorInFunction
            << "The rotation axis must be non-zero" << nl
            << exit(FatalError);
    }

    if (fsiActive() && fsiGeometryInitialized())
    {
        // FSI: accumulate the rigid rotation and defer; the geometry is
        // recomputed from the reference in fsiUpdateGeometry()
        accumulateFsiRotation(rotationPoint, axis/mag(axis), radians);
        return;
    }

    rotateGeometry(rotationPoint, axis/mag(axis), radians);
}


void Foam::fv::bladeSurfaceSampler::translate(const vector& translation)
{
    if (fsiActive() && fsiGeometryInitialized())
    {
        FatalErrorInFunction
            << "Translate after the FSI geometry reference is captured is not "
            << "supported; translate before initializing the FSI layer"
            << nl << exit(FatalError);
    }

    forAll(positions_, i)
    {
        positions_[i] += translation;
    }

    translatePlacement(translation);

    pitchPoint_ += translation;

    updateBodyFrame();
    refreshNodeH();
}


void Foam::fv::bladeSurfaceSampler::pitch(const scalar radians)
{
    if (fsiActive() && fsiGeometryInitialized())
    {
        FatalErrorInFunction
            << "Pitch after the FSI geometry reference is captured is not "
            << "supported; set the pitch before initializing the FSI layer"
            << nl << exit(FatalError);
    }

    // Documented rigid approximation (D5): the surface pitches about the root
    // element pitch axis through the root chord pitch-axis point
    rotateGeometry(pitchPoint_, pitchAxis_, radians);
}


void Foam::fv::bladeSurfaceSampler::initializeFsiElements
(
    PtrList<actuatorLineElement>& elements
)
{
    if (!fsiActive())
    {
        return;
    }

    const label nElements = elements.size();

    fsiElementRefPos_.setSize(nElements);
    fsiElementRefChord_.setSize(nElements);
    fsiElementRefSpan_.setSize(nElements);
    fsiElementVertices_.setSize(nElements);

    forAll(elements, e)
    {
        fsiElementRefPos_[e] = elements[e].position();
        fsiElementRefChord_[e] = elements[e].chordDirection();
        fsiElementRefSpan_[e] = elements[e].spanDirection();
        fsiElementVertices_[e].clear();
    }

    // Vertex->element association from the face-centroid patch partition:
    // every face belongs to one element, so its vertices belong to that
    // element. Each vertex is assigned once, to the first element that owns an
    // incident face
    const faceList& faces = surface_->surfFaces();

    labelList vertElement(fsiReferencePoints_.size(), -1);

    forAll(faces, f)
    {
        const label e = patch_[f];
        const face& fv = faces[f];

        forAll(fv, k)
        {
            const label v = fv[k];

            if (vertElement[v] == -1)
            {
                vertElement[v] = e;
                fsiElementVertices_[e].append(v);
            }
        }
    }

    fsiElementsInitialized_ = true;

    Info<< "Blade surface sampler: FSI element reference captured ("
        << nElements << " elements)" << endl;
}


void Foam::fv::bladeSurfaceSampler::fsiUpdateElements
(
    PtrList<actuatorLineElement>& elements
)
{
    if (!fsiActive() || !fsiElementsInitialized_)
    {
        return;
    }

    const List<point>& P = fsiReferencePoints();
    const List<point>& Q = fsiCurrentPoints();

    forAll(elements, e)
    {
        const List<label>& verts = fsiElementVertices_[e];

        // A rigid fit needs at least three non-collinear points; a degenerate
        // patch keeps the reference orientation and only follows the
        // accumulated rotation of the surface
        if (verts.size() < 3)
        {
            elements[e].setFsiGeometry
            (
                elements[e].position(),
                elements[e].chordDirection(),
                elements[e].spanDirection()
            );
            continue;
        }

        List<point> Pe(verts.size());
        List<point> Qe(verts.size());

        forAll(verts, k)
        {
            Pe[k] = P[verts[k]];
            Qe[k] = Q[verts[k]];
        }

        tensor R;
        vector t;
        rigidFit(Pe, Qe, R, t);

        elements[e].setFsiGeometry
        (
            (R & fsiElementRefPos_[e]) + t,
            R & fsiElementRefChord_[e],
            R & fsiElementRefSpan_[e]
        );
    }
}


void Foam::fv::bladeSurfaceSampler::rigidFit
(
    const UList<point>& P,
    const UList<point>& Q,
    tensor& R,
    vector& t
)
{
    const label n = P.size();

    // Centroids of the reference and current point sets
    point cP = vector::zero;
    point cQ = vector::zero;

    forAll(P, i)
    {
        cP += P[i];
        cQ += Q[i];
    }

    cP /= scalar(n);
    cQ /= scalar(n);

    // Cross-covariance H = sum (P - cP)(Q - cQ)^T
    tensor H = tensor::zero;

    forAll(P, i)
    {
        H += (P[i] - cP)*(Q[i] - cQ);
    }

    // 3x3 SVD: H = U S V^T
    scalarRectangularMatrix A(3, 3);
    A(0,0) = H.xx(); A(0,1) = H.xy(); A(0,2) = H.xz();
    A(1,0) = H.yx(); A(1,1) = H.yy(); A(1,2) = H.yz();
    A(2,0) = H.zx(); A(2,1) = H.zy(); A(2,2) = H.zz();

    const SVD svd(A);

    const scalarRectangularMatrix& Um = svd.U();
    const scalarRectangularMatrix& Vm = svd.V();

    tensor U, V;
    U.xx() = Um(0,0); U.xy() = Um(0,1); U.xz() = Um(0,2);
    U.yx() = Um(1,0); U.yy() = Um(1,1); U.yz() = Um(1,2);
    U.zx() = Um(2,0); U.zy() = Um(2,1); U.zz() = Um(2,2);

    V.xx() = Vm(0,0); V.xy() = Vm(0,1); V.xz() = Vm(0,2);
    V.yx() = Vm(1,0); V.yy() = Vm(1,1); V.yz() = Vm(1,2);
    V.zx() = Vm(2,0); V.zy() = Vm(2,1); V.zz() = Vm(2,2);

    // Kabsch: R = V diag(1, 1, det(V U^T)) U^T maps P onto Q
    const scalar d = sign(det(V & U.T()));

    tensor D = tensor::zero;
    D.xx() = 1.0;
    D.yy() = 1.0;
    D.zz() = d;

    R = V & D & U.T();

    // Guard against the transposed convention: keep the rotation with the
    // lower centred residual (both candidates are proper rotations)
    scalar errR = 0.0;
    scalar errRT = 0.0;

    forAll(P, i)
    {
        const vector p = P[i] - cP;
        const vector q = Q[i] - cQ;
        errR += magSqr(q - (R & p));
        errRT += magSqr(q - (R.T() & p));
    }

    if (errRT < errR)
    {
        R = R.T();
    }

    t = cQ - (R & cP);
}


// ************************************************************************* //
