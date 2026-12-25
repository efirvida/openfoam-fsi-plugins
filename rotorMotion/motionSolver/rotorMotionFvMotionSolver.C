/*---------------------------------------------------------------------------*\
  =========                 |
  \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\    /   O peration     |
    \\  /    A nd           | www.openfoam.com
     \\/     M anipulation  |
-------------------------------------------------------------------------------
    Copyright (C) 2026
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

#include "rotorMotionFvMotionSolver.H"

#include "motionInterpolation.H"
#include "motionDiffusivity.H"
#include "IStringStream.H"
#include "fvmLaplacian.H"
#include "addToRunTimeSelectionTable.H"
#include "mapPolyMesh.H"
#include "solidBodyMotionFunction.H"
#include "transformField.H"
#include "fvOptions.H"
#include "cellSet.H"
#include "syncTools.H"
#include "DynamicList.H"
#include "bitSet.H"
#include "pointMesh.H"
#include "patchWave.H"
#include "HashSet.H"

namespace Foam
{
    defineTypeNameAndDebug(rotorMotionFvMotionSolver, 0);

    addToRunTimeSelectionTable
    (
        motionSolver,
        rotorMotionFvMotionSolver,
        dictionary
    );

    addToRunTimeSelectionTable
    (
        displacementMotionSolver,
        rotorMotionFvMotionSolver,
        displacement
    );
}


void Foam::rotorMotionFvMotionSolver::initZoneAndPointIDs()
{
    const word cellZoneName(coeffDict().getOrDefault<word>("cellZone", "none"));
    const word cellSetName(coeffDict().getOrDefault<word>("cellSet", "none"));

    if ((cellZoneName != "none") && (cellSetName != "none"))
    {
        FatalIOErrorInFunction(coeffDict())
            << "Either cellZone OR cellSet can be supplied, but not both. "
            << "If neither is supplied, all cells will be included"
            << exit(FatalIOError);
    }

    labelList cellIDs;

    if (cellZoneName != "none")
    {
        Info<< "Applying solid body motion to cellZone " << cellZoneName
            << endl;

        const label zoneID = fvMesh_.cellZones().findZoneID(cellZoneName);

        if (zoneID == -1)
        {
            FatalErrorInFunction
                << "Unable to find cellZone " << cellZoneName
                << ". Valid cellZones are: "
                << fvMesh_.cellZones().names()
                << exit(FatalError);
        }

        cellIDs = fvMesh_.cellZones()[zoneID];
    }

    if (cellSetName != "none")
    {
        Info<< "Applying solid body motion to cellSet " << cellSetName
            << endl;

        const cellSet set(fvMesh_, cellSetName);
        cellIDs = set.toc();
    }

    cellIDs_.transfer(cellIDs);

    const label nCells = returnReduce(cellIDs_.size(), sumOp<label>());
    moveAllCells_ = (nCells == 0);

    if (moveAllCells_)
    {
        Info<< "Applying rigid transform to entire mesh" << endl;
    }
    else
    {
        boolList movePts(fvMesh_.nPoints(), false);

        forAll(cellIDs_, i)
        {
            const label celli = cellIDs_[i];
            const cell& c = fvMesh_.cells()[celli];

            forAll(c, j)
            {
                const face& f = fvMesh_.faces()[c[j]];
                forAll(f, k)
                {
                    movePts[f[k]] = true;
                }
            }
        }

        syncTools::syncPointList(fvMesh_, movePts, orEqOp<bool>(), false);

        DynamicList<label> ptIDs;
        forAll(movePts, pointi)
        {
            if (movePts[pointi])
            {
                ptIDs.append(pointi);
            }
        }

        pointIDs_.transfer(ptIDs);

        Info<< "Applying rigid transform to "
            << returnReduce(pointIDs_.size(), sumOp<label>())
            << " points from selected region" << endl;
    }
}


void Foam::rotorMotionFvMotionSolver::initFixedZoneCells()
{
    fixedZoneCells_.clear();

    if (moveAllCells_)
    {
        return;
    }

    boolList inZone(fvMesh_.nCells(), false);
    UIndirectList<bool>(inZone, cellIDs_) = true;

    // Zone flag of the cell on the other side of each coupled boundary face.
    // Uncoupled faces get the flag of their own cell
    boolList nbrInZone;
    syncTools::swapBoundaryCellList(fvMesh_, inZone, nbrInZone);

    // The points outside the zone never move, so their cell displacement is
    // not used. Holding it also removes singular blocks: the motion solve
    // bypasses the overset interpolation, which leaves interpolated background
    // cells without any coupling to a fixed value (DIC then divides by zero)
    bitSet fixed(fvMesh_.nCells());

    forAll(inZone, celli)
    {
        if (!inZone[celli])
        {
            fixed.set(celli);
        }
    }

    const labelUList& own = fvMesh_.faceOwner();
    const labelUList& nei = fvMesh_.faceNeighbour();

    forAll(nei, facei)
    {
        if (inZone[own[facei]] != inZone[nei[facei]])
        {
            fixed.set(inZone[own[facei]] ? own[facei] : nei[facei]);
        }
    }

    forAll(nbrInZone, bFacei)
    {
        const label celli = own[bFacei + fvMesh_.nInternalFaces()];

        if (inZone[celli] && !nbrInZone[bFacei])
        {
            fixed.set(celli);
        }
    }

    fixedZoneCells_ = fixed.toc();
}


bool Foam::rotorMotionFvMotionSolver::
readDisplacementFrame
(
    const dictionary& dict,
    const word& solverType
)
{
    const word frame(dict.getOrDefault<word>("displacementFrame", "body"));

    if (frame != "body" && frame != "inertial")
    {
        FatalIOErrorInFunction(dict)
            << "Unknown displacementFrame " << frame
            << ". Valid entries are: (body inertial)"
            << exit(FatalIOError);
    }

    Info<< solverType << ": displacement frame " << frame << endl;

    return frame == "inertial";
}


Foam::rotorMotionFvMotionSolver::
rotorMotionFvMotionSolver
(
    const polyMesh& mesh,
    const IOdictionary& dict
)
:
    rotorMotionFvMotionSolver(mesh, dict, typeName)
{}


Foam::rotorMotionFvMotionSolver::
rotorMotionFvMotionSolver
(
    const polyMesh& mesh,
    const IOdictionary& dict,
    const pointVectorField& pointDisplacement,
    const pointIOField& points0
)
:
    rotorMotionFvMotionSolver(mesh, dict, pointDisplacement, points0, typeName)
{}


Foam::rotorMotionFvMotionSolver::
rotorMotionFvMotionSolver
(
    const polyMesh& mesh,
    const IOdictionary& dict,
    const word& solverType
)
:
    displacementMotionSolver(mesh, dict, solverType),
    fvMotionSolver(mesh),
    solidBodyMotionPtr_(solidBodyMotionFunction::New(coeffDict(), mesh.time())),
    cellDisplacement_
    (
        IOobject
        (
            "cellDisplacement",
            mesh.time().timeName(),
            mesh,
            IOobject::READ_IF_PRESENT,
            IOobject::AUTO_WRITE
        ),
        fvMesh_,
        dimensionedVector(dimLength, Zero),
        cellMotionBoundaryTypes<vector>(pointDisplacement().boundaryField())
    ),
    pointLocation_(nullptr),
    interpolationPtr_
    (
        coeffDict().found("interpolation")
      ? motionInterpolation::New(fvMesh_, IStringStream(coeffDict().get<word>("interpolation"))())
      : motionInterpolation::New(fvMesh_)
    ),
    diffusivityPtr_(nullptr),
    frozenPointsZone_
    (
        coeffDict().found("frozenPointsZone")
      ? fvMesh_.pointZones().findZoneID
        (
            coeffDict().get<word>("frozenPointsZone")
        )
      : -1
    ),
    cellIDs_(),
    cellCentres0_(fvMesh_.cellCentres()),
    pointIDs_(),
    fixedZoneCells_(),
    moveAllCells_(false),
    displacementDecayDistance_(0),
    displacementDecayPatches_(),
    inertialDisplacement_(readDisplacementFrame(coeffDict(), solverType))
{
    if (!solidBodyMotionPtr_)
    {
        FatalErrorInFunction
            << "Failed to create solidBodyMotionFunction. "
            << "Check solidBodyMotionFunction entry in dictionary."
            << exit(FatalError);
    }

    // Read optional displacement decay sub-dictionary
    const dictionary* decayDictPtr =
        coeffDict().findDict("displacementDecay");
    if (decayDictPtr)
    {
        displacementDecayDistance_ =
            decayDictPtr->get<scalar>("distance");
        displacementDecayPatches_ =
            decayDictPtr->get<wordRes>("patches");

        Info<< solverType << ": displacement decay enabled" << nl
            << "    distance : " << displacementDecayDistance_ << nl
            << "    patches  : " << displacementDecayPatches_ << endl;
    }

    initZoneAndPointIDs();
    initFixedZoneCells();

    // Built here, as the stock displacement solvers do: the wall distance of
    // inverseDistance makes the stock dynamicOversetFvMesh compute its overset
    // stencil before the flow fields are created
    diffusivity();

    IOobject io
    (
        "pointLocation",
        fvMesh_.time().timeName(),
        fvMesh_,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE
    );

    if (debug)
    {
        Info<< type() << ":" << nl
            << "    diffusivity       : "
            << coeffDict().lookup("diffusivity") << nl
            << "    frozenPoints zone : " << frozenPointsZone_ << endl;
    }

    if (io.typeHeaderOk<pointVectorField>(true))
    {
        pointLocation_.reset
        (
            new pointVectorField
            (
                io,
                pointMesh::New(fvMesh_)
            )
        );

        if (debug)
        {
            Info<< type() << " : Read pointVectorField " << io.name()
                << " for point boundary conditions. Boundary conditions: "
                << pointLocation_().boundaryField().types() << endl;
        }
    }
}


Foam::rotorMotionFvMotionSolver::
rotorMotionFvMotionSolver
(
    const polyMesh& mesh,
    const IOdictionary& dict,
    const pointVectorField& pointDisplacement,
    const pointIOField& points0,
    const word& solverType
)
:
    displacementMotionSolver
    (
        mesh,
        dict,
        pointDisplacement,
        points0,
        solverType
    ),
    fvMotionSolver(mesh),
    solidBodyMotionPtr_(solidBodyMotionFunction::New(coeffDict(), mesh.time())),
    cellDisplacement_
    (
        IOobject
        (
            "cellDisplacement",
            mesh.time().timeName(),
            mesh,
            IOobject::READ_IF_PRESENT,
            IOobject::AUTO_WRITE
        ),
        fvMesh_,
        dimensionedVector(dimLength, Zero),
        cellMotionBoundaryTypes<vector>(pointDisplacement.boundaryField())
    ),
    pointLocation_(nullptr),
    interpolationPtr_
    (
        coeffDict().found("interpolation")
      ? motionInterpolation::New(fvMesh_, IStringStream(coeffDict().get<word>("interpolation"))())
      : motionInterpolation::New(fvMesh_)
    ),
    diffusivityPtr_(nullptr),
    frozenPointsZone_
    (
        coeffDict().found("frozenPointsZone")
      ? fvMesh_.pointZones().findZoneID
        (
            coeffDict().get<word>("frozenPointsZone")
        )
      : -1
    ),
    cellIDs_(),
    cellCentres0_(fvMesh_.cellCentres()),
    pointIDs_(),
    fixedZoneCells_(),
    moveAllCells_(false),
    displacementDecayDistance_(0),
    displacementDecayPatches_(),
    inertialDisplacement_(readDisplacementFrame(coeffDict(), solverType))
{
    if (!solidBodyMotionPtr_)
    {
        FatalErrorInFunction
            << "Failed to create solidBodyMotionFunction. "
            << "Check solidBodyMotionFunction entry in dictionary."
            << exit(FatalError);
    }

    // Read optional displacement decay sub-dictionary
    const dictionary* decayDictPtr =
        coeffDict().findDict("displacementDecay");
    if (decayDictPtr)
    {
        displacementDecayDistance_ =
            decayDictPtr->get<scalar>("distance");
        displacementDecayPatches_ =
            decayDictPtr->get<wordRes>("patches");

        Info<< solverType << ": displacement decay enabled" << nl
            << "    distance : " << displacementDecayDistance_ << nl
            << "    patches  : " << displacementDecayPatches_ << endl;
    }

    initZoneAndPointIDs();
    initFixedZoneCells();

    // Built here, as the stock displacement solvers do: the wall distance of
    // inverseDistance makes the stock dynamicOversetFvMesh compute its overset
    // stencil before the flow fields are created
    diffusivity();

    IOobject io
    (
        "pointLocation",
        fvMesh_.time().timeName(),
        fvMesh_,
        IOobject::NO_READ,
        IOobject::AUTO_WRITE
    );

    if (io.typeHeaderOk<pointVectorField>(true))
    {
        pointLocation_.reset
        (
            new pointVectorField
            (
                io,
                pointMesh::New(fvMesh_)
            )
        );
    }
}


Foam::rotorMotionFvMotionSolver::
~rotorMotionFvMotionSolver()
{
    diffusivityPtr_.clear();
}


Foam::motionDiffusivity&
Foam::rotorMotionFvMotionSolver::diffusivity()
{
    if (!diffusivityPtr_)
    {
        diffusivityPtr_ = motionDiffusivity::New
        (
            fvMesh_,
            coeffDict().lookup("diffusivity")
        );
    }

    return *diffusivityPtr_;
}


Foam::tmp<Foam::pointField>
Foam::rotorMotionFvMotionSolver::curPoints() const
{
    interpolationPtr_->interpolate
    (
        cellDisplacement_,
        pointDisplacement_
    );

    pointDisplacement_.correctBoundaryConditions();

    // Apply displacement decay AFTER correctBoundaryConditions().
    // The cyclicAMI BC interpolates values from the coupled side, which
    // can reintroduce non-zero displacement at AMI points.  By applying
    // the decay last, we guarantee:
    //   1. Points INSIDE the zone within decayDistance: quintic smooth decay
    //   2. Points OUTSIDE the zone: hard zero (no displacement at all)
    //   3. AMI patch boundary fields: explicitly zeroed
    if (displacementDecayDistance_ > SMALL && !moveAllCells_)
    {
        const labelHashSet patchIDs
        (
            fvMesh_.boundaryMesh().patchSet(displacementDecayPatches_)
        );

        if (!patchIDs.empty())
        {
            // Build lookup set for zone points
            const labelHashSet zonePointSet(pointIDs_);

            // Compute cell distances via patchWave
            patchWave wave(fvMesh_, patchIDs, true);
            const scalarField& cellDist = wave.distance();

            const labelListList& pointFaces = fvMesh_.pointFaces();

            vectorField& pdRef = pointDisplacement_.primitiveFieldRef();

            forAll(pdRef, pointi)
            {
                if (!zonePointSet.found(pointi))
                {
                    // Outside the rotation zone: hard zero
                    pdRef[pointi] = Zero;
                    continue;
                }

                // Inside the zone: smooth decay near AMI
                scalar minDist = GREAT;
                const labelList& pFaces = pointFaces[pointi];
                forAll(pFaces, fi)
                {
                    const label facei = pFaces[fi];
                    const label own = fvMesh_.faceOwner()[facei];
                    if (cellDist[own] < minDist)
                    {
                        minDist = cellDist[own];
                    }
                    if (fvMesh_.isInternalFace(facei))
                    {
                        const label nei = fvMesh_.faceNeighbour()[facei];
                        if (cellDist[nei] < minDist)
                        {
                            minDist = cellDist[nei];
                        }
                    }
                }

                const scalar xi =
                    min(minDist / displacementDecayDistance_, scalar(1));

                // Quintic smooth-step (C2): 6x^5 - 15x^4 + 10x^3
                const scalar f =
                    xi * xi * xi * (xi * (xi * scalar(6) - scalar(15)) + scalar(10));

                pdRef[pointi] *= f;
            }

            // --- Explicitly zero out AMI patch boundary fields ---
            forAllConstIters(patchIDs, iter)
            {
                const label patchi = iter.key();
                pointDisplacement_.boundaryFieldRef()[patchi] == Zero;
            }
        }
    }

    tmp<pointField> tcurPoints(new pointField(points0()));
    pointField& curPoints = tcurPoints.ref();

    // body:     x = R (x0 + d)
    // inertial: x = R x0 + d
    if (moveAllCells_)
    {
        if (inertialDisplacement_)
        {
            curPoints = transformPoints
            (
                solidBodyMotionPtr_().transformation(),
                points0()
            );

            curPoints += pointDisplacement_.primitiveField();
        }
        else
        {
            const pointField allDeformed =
                points0() + pointDisplacement_.primitiveField();

            curPoints = transformPoints
            (
                solidBodyMotionPtr_().transformation(),
                allDeformed
            );
        }
    }
    else if (pointIDs_.size())
    {
        const pointField zonePoints0(points0(), pointIDs_);
        const pointField zoneDeformation
        (
            pointDisplacement_.primitiveField(),
            pointIDs_
        );

        pointField zoneMoved;

        if (inertialDisplacement_)
        {
            zoneMoved = transformPoints
            (
                solidBodyMotionPtr_().transformation(),
                zonePoints0
            );

            zoneMoved += zoneDeformation;
        }
        else
        {
            const pointField zoneDeformed = zonePoints0 + zoneDeformation;

            zoneMoved = transformPoints
            (
                solidBodyMotionPtr_().transformation(),
                zoneDeformed
            );
        }

        forAll(pointIDs_, i)
        {
            curPoints[pointIDs_[i]] = zoneMoved[i];
        }
    }

    if (pointLocation_)
    {
        pointLocation_().primitiveFieldRef() = curPoints;
        pointLocation_().correctBoundaryConditions();

        if (frozenPointsZone_ != -1)
        {
            const pointZone& pz = fvMesh_.pointZones()[frozenPointsZone_];

            forAll(pz, i)
            {
                pointLocation_()[pz[i]] = points0()[pz[i]];
            }
        }

        twoDCorrectPoints(pointLocation_().primitiveFieldRef());

        return tmp<pointField>(pointLocation_().primitiveField());
    }
    else
    {
        if (frozenPointsZone_ != -1)
        {
            const pointZone& pz = fvMesh_.pointZones()[frozenPointsZone_];

            forAll(pz, i)
            {
                curPoints[pz[i]] = points0()[pz[i]];
            }
        }

        twoDCorrectPoints(curPoints);

        // Sync processor-boundary point positions so both sides of each
        // processor patch compute identical face areas in calcGeometry().
        // volPointInterpolation sums across processors but the rotation
        // step may introduce tiny inconsistencies; averaging removes them.
        if (Pstream::parRun())
        {
            scalarField count(fvMesh_.nPoints(), scalar(1));
            syncTools::syncPointList
            (
                fvMesh_,
                count,
                plusEqOp<scalar>(),
                scalar(0)
            );
            syncTools::syncPointList
            (
                fvMesh_,
                curPoints,
                plusEqOp<vector>(),
                vector::zero
            );
            forAll(curPoints, i)
            {
                if (count[i] > 1.5)
                {
                    curPoints[i] /= count[i];
                }
            }
        }

        return tcurPoints;
    }
}


void Foam::rotorMotionFvMotionSolver::solve()
{
    movePoints(fvMesh_.points());

    diffusivity().correct();

    cellDisplacement_.primitiveFieldRef() = vector::zero;

    pointDisplacement_.boundaryFieldRef().updateCoeffs();

    fv::options& fvOptions(fv::options::New(fvMesh_));

    bool hasOversetPatch = false;
    DynamicList<label> coupledPatchIDs;
    forAll(cellDisplacement_.boundaryField(), patchi)
    {
        const fvPatchVectorField& pf = cellDisplacement_.boundaryField()[patchi];

        if (pf.type() == "overset")
        {
            hasOversetPatch = true;
        }
        else if (pf.coupled())
        {
            coupledPatchIDs.append(patchi);
        }
    }

    if (hasOversetPatch)
    {
        // The overset patch is not evaluated (no overset interpolation of the
        // motion), but the processor and cyclic patches must see the field
        // just zeroed: their stored neighbour values of the previous step
        // feed the explicit non-orthogonal correction and make the
        // displacement grow from step to step in parallel
        cellDisplacement_.boundaryFieldRef().evaluateSelected(coupledPatchIDs);
        cellDisplacement_.boundaryFieldRef().updateCoeffs();
    }
    else
    {
        cellDisplacement_.correctBoundaryConditions();
    }

    fvVectorMatrix TEqn
    (
        fvm::laplacian
        (
            dimensionedScalar("viscosity", dimViscosity, 1.0)
           *diffusivity().operator()(),
            cellDisplacement_,
            "laplacian(diffusivity,cellDisplacement)"
        )
     ==
        fvOptions(cellDisplacement_)
    );

    // Hold the fixed zone cells and overset hole cells at zero displacement.
    // setValues makes their rows diagonal and keeps the diagonal of the
    // Laplacian: a very large diagonal breaks the DIC preconditioner and GAMG
    bitSet fixedCells(fvMesh_.nCells());
    fixedCells.set(fixedZoneCells_);

    const volScalarField* cellMaskPtr =
        fvMesh_.findObject<volScalarField>("cellMask");
    if (cellMaskPtr)
    {
        const scalarField& mask = cellMaskPtr->primitiveField();
        forAll(mask, celli)
        {
            if (mask[celli] < holeCellThreshold_)
            {
                fixedCells.set(celli);
            }
        }
    }

    TEqn.setValues(fixedCells.toc(), vector::zero);

    fvOptions.constrain(TEqn);
    TEqn.solveSegregatedOrCoupled();

    fvOptions.correct(cellDisplacement_);

    // Post-solve displacement decay on cellDisplacement:
    //   - Inside the zone: quintic smooth-step decay near AMI
    //   - Outside the zone: hard zero
    if (displacementDecayDistance_ > SMALL && !moveAllCells_)
    {
        const labelHashSet patchIDs
        (
            fvMesh_.boundaryMesh().patchSet(displacementDecayPatches_)
        );

        if (!patchIDs.empty())
        {
            const labelHashSet zoneCellSet(cellIDs_);

            patchWave wave(fvMesh_, patchIDs, true);
            const scalarField& cellDist = wave.distance();

            vectorField& dispRef = cellDisplacement_.primitiveFieldRef();

            forAll(dispRef, celli)
            {
                if (!zoneCellSet.found(celli))
                {
                    // Outside the rotation zone: hard zero
                    dispRef[celli] = Zero;
                    continue;
                }

                // Inside the zone: smooth decay near AMI
                const scalar xi =
                    min(cellDist[celli] / displacementDecayDistance_, scalar(1));

                // Quintic smooth-step (C2): 6x^5 - 15x^4 + 10x^3
                const scalar f =
                    xi * xi * xi * (xi * (xi * scalar(6) - scalar(15)) + scalar(10));

                dispRef[celli] *= f;
            }
        }
    }

    if (cellMaskPtr)
    {
        const scalarField& mask = cellMaskPtr->primitiveField();
        vectorField& dispRef = cellDisplacement_.primitiveFieldRef();
        forAll(dispRef, celli)
        {
            if (mask[celli] < holeCellThreshold_)
                dispRef[celli] = Zero;
        }
    }
}


void Foam::rotorMotionFvMotionSolver::updateMesh
(
    const mapPolyMesh& mpm
)
{
    displacementMotionSolver::updateMesh(mpm);

    diffusivityPtr_.clear();

    // Rebuild point IDs after topology change (refinement, layer addition)
    // since pointIDs_ may reference stale indices
    if (mpm.hasMotionPoints())
    {
        cellCentres0_ = fvMesh_.cellCentres();
        initZoneAndPointIDs();
    }

    initFixedZoneCells();
}


// ************************************************************************* //
