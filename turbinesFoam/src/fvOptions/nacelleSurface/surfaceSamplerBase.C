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

#include "surfaceSamplerBase.H"
#include "volFields.H"
#include "dimensionedScalar.H"
#include "mathematicalConstants.H"
#include "OSspecific.H"
#include "PstreamReduceOps.H"
#include "PrimitivePatch.H"
#include "OFstream.H"

#include <fstream>

// * * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * //

void Foam::fv::surfaceSamplerBase::createBodyFrame
(
    const dictionary& dict
)
{
    const vector axis = dict.lookupOrDefault("bodyAxis", vector(1, 0, 0));

    if (mag(axis) < SMALL)
    {
        FatalErrorInFunction
            << "The 'bodyAxis' entry must be non-zero" << nl
            << exit(FatalError);
    }

    // Body axis e1 is the surface body axis expressed in the global frame;
    // complete the orthonormal basis deterministically
    const vector e1 = axis/mag(axis);

    vector e2 = e1 ^ vector(0, 0, 1);
    if (mag(e2) < SMALL)
    {
        e2 = e1 ^ vector(0, 1, 0);
    }
    e2 /= mag(e2);

    const vector e3 = e1 ^ e2;

    // Columns of bodyToGlobal_ are the body axes expressed in the global frame
    bodyToGlobal_ = tensor
    (
        e1.x(), e2.x(), e3.x(),
        e1.y(), e2.y(), e3.y(),
        e1.z(), e2.z(), e3.z()
    );

    identityBodyFrame_ = (bodyOrigin_ == vector::zero)
                      && (e1 == vector(1, 0, 0));

    if (identityBodyFrame_)
    {
        positionsBody_ = positions_;
        normalsBody_ = normals_;
    }
    else
    {
        const tensor globalToBody = bodyToGlobal_.T();

        forAll(positions_, i)
        {
            positionsBody_[i] = globalToBody & (positions_[i] - bodyOrigin_);
            normalsBody_[i] = globalToBody & normals_[i];
        }
    }
}


void Foam::fv::surfaceSamplerBase::setPlacement
(
    const tensor& R,
    const vector& t
)
{
    placementRotation_ = R;
    placementTranslation_ = t;

    const pointField& raw = surface_->points();

    placedPoints_.setSize(raw.size());

    forAll(raw, i)
    {
        placedPoints_[i] = (R & raw[i]) + t;
    }
}


void Foam::fv::surfaceSamplerBase::rotatePlacement
(
    const point& rotationPoint,
    const tensor& RM
)
{
    placementRotation_ = RM & placementRotation_;
    placementTranslation_ =
        rotationPoint + (RM & (placementTranslation_ - rotationPoint));

    forAll(placedPoints_, i)
    {
        placedPoints_[i] = rotationPoint + (RM & (placedPoints_[i] - rotationPoint));
    }
}


void Foam::fv::surfaceSamplerBase::translatePlacement(const vector& translation)
{
    placementTranslation_ += translation;

    forAll(placedPoints_, i)
    {
        placedPoints_[i] += translation;
    }
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

Foam::fv::surfaceSamplerBase::surfaceSamplerBase
(
    const dictionary& dict,
    const fvMesh& mesh,
    const word& geometryKey
)
:
    mesh_(mesh),
    surface_(),
    positions_(),
    normals_(),
    areas_(),
    positionsBody_(),
    normalsBody_(),
    bodyOrigin_(dict.lookupOrDefault("bodyOrigin", vector::zero)),
    bodyToGlobal_(tensor::I),
    identityBodyFrame_(true),
    rhoRef_(dict.lookupOrDefault<scalar>("rho", 1.0)),
    fsiActive_(false),
    fsiCoordFieldName_(word::null),
    fsiForceFieldName_(word::null),
    fsiDispFieldName_(word::null),
    fsiCoordFileName_(fileName::null),
    fsiDebugFile_(word::null),
    fsiDebugPrecision_(6),
    fsiCoordFieldPtr_(),
    fsiForceFieldPtr_(),
    fsiDispFieldPtr_(),
    fsiReferencePoints_(),
    fsiReferenceCentroids_(),
    fsiRotationPoint_(vector::zero),
    fsiRotationAxis_(vector(0, 0, 1)),
    fsiTotalAngle_(0.0),
    fsiGeometryInitialized_(false),
    fsiFemShell_(false),
    fsiSolidAxis_(vector(0, 1, 0)),
    fsiDeformationFrom_(word::null),
    fsiDeformationField_(word::null),
    fsiDeformationCoordField_(word::null),
    fsiDeformationChecked_(false),
    fsiPlacementRotation_(tensor::I),
    placedPoints_(),
    placementRotation_(tensor::I),
    placementTranslation_(vector::zero)
{
    if (!dict.found(geometryKey))
    {
        FatalErrorInFunction
            << "The surface sampler requires a '" << geometryKey << "' entry "
            << "giving the surface triangulation file" << nl
            << exit(FatalError);
    }

    fileName geometryPath = dict.get<fileName>(geometryKey);

    if (!isFile(geometryPath))
    {
        // Also accept a path relative to the case directory
        const fileName casePath = mesh_.time().path()/geometryPath;

        if (isFile(casePath))
        {
            geometryPath = casePath;
        }
    }

    if (!isFile(geometryPath))
    {
        FatalErrorInFunction
            << "Surface file " << geometryPath << " not found" << nl
            << exit(FatalError);
    }

    // MeshedSurface<face>::New auto-detects the format from the file
    // extension (STL, OBJ, VTK, ...) and keeps mixed tri/quad/poly faces
    surface_.reset(MeshedSurface<face>::New(geometryPath));

    if (surface_->size() == 0)
    {
        FatalErrorInFunction
            << "Surface file " << geometryPath
            << " contains no faces" << nl
            << exit(FatalError);
    }

    // One node per face: centroid position, outward unit normal, area
    positions_ = surface_->faceCentres();
    normals_ = surface_->faceNormals();
    areas_ = surface_->magFaceAreas();

    positionsBody_.setSize(positions_.size());
    normalsBody_.setSize(normals_.size());

    createBodyFrame(dict);

    // Optional FSI coupling layer: registry fields for the preCICE adapter
    createFsiFields(dict);

    Info<< "Surface sampler: read " << positions_.size()
        << " faces and " << surface_->points().size()
        << " vertices from " << geometryPath << endl;
}


void Foam::fv::surfaceSamplerBase::updateBodyFrame()
{
    if (identityBodyFrame_)
    {
        positionsBody_ = positions_;
        normalsBody_ = normals_;
        return;
    }

    const tensor globalToBody = bodyToGlobal_.T();

    forAll(positions_, i)
    {
        positionsBody_[i] = globalToBody & (positions_[i] - bodyOrigin_);
        normalsBody_[i] = globalToBody & normals_[i];
    }
}


void Foam::fv::surfaceSamplerBase::createFsiFields(const dictionary& dict)
{
    const dictionary& fsiDict = dict.subOrEmptyDict("fsi");

    if (fsiDict.empty())
    {
        return;
    }

    fsiActive_ = true;

    fsiCoordFieldName_ =
        fsiDict.getOrDefault<word>("coordinateField", "surfaceCoords");
    fsiForceFieldName_ =
        fsiDict.getOrDefault<word>("forceField", "surfaceForces");
    fsiDispFieldName_ =
        fsiDict.getOrDefault<word>("displacementField", "surfaceDisplacement");
    fsiCoordFileName_ =
        fsiDict.getOrDefault<fileName>("coordinateFile", fileName::null);
    fsiDebugFile_ =
        fsiDict.getOrDefault<word>("debugFile", word::null);
    fsiDebugPrecision_ =
        fsiDict.getOrDefault<label>("debugPrecision", 6);

    // Exchange contract: legacy (global-frame cloud/force/displacement, the
    // default) or the fem-shell contract (S12)
    {
        const word contract = fsiDict.getOrDefault<word>("contract", "legacy");

        if (contract == "femShell")
        {
            fsiFemShell_ = true;
        }
        else if (contract != "legacy")
        {
            FatalIOErrorInFunction(fsiDict)
                << "Unknown fsi contract '" << contract << "'" << nl
                << "Valid contracts: legacy, femShell (default legacy)" << nl
                << exit(FatalIOError);
        }
    }

    if (fsiFemShell_)
    {
        fsiSolidAxis_ =
            fsiDict.getOrDefault<vector>("solidRotationAxis", vector(0, 1, 0));

        if (mag(fsiSolidAxis_) < SMALL)
        {
            FatalIOErrorInFunction(fsiDict)
                << "fsi solidRotationAxis must be non-zero" << nl
                << exit(FatalIOError);
        }

        fsiSolidAxis_ /= mag(fsiSolidAxis_);
    }

    fsiDeformationFrom_ =
        fsiDict.getOrDefault<word>("deformationFrom", word::null);

    if (!fsiDeformationFrom_.empty())
    {
        if (!fsiFemShell_)
        {
            FatalIOErrorInFunction(fsiDict)
                << "fsi deformationFrom requires 'contract femShell'" << nl
                << exit(FatalIOError);
        }

        // The turbine injects the donor's displacement field name; a bare
        // sampler falls back to the default registry name
        fsiDeformationField_ =
            fsiDict.getOrDefault<word>
            (
                "deformationFromField",
                "surfaceDisplacement"
            );

        fsiDeformationCoordField_ =
            fsiDict.getOrDefault<word>
            (
                "deformationFromCoordField",
                "surfaceCoords"
            );

        // This surface owns no preCICE fields: it copies the donor's elastic
        // displacement (S10); geometry and element updates still run
        Info<< "Surface sampler: FSI deformation copied from "
            << fsiDeformationFrom_ << " (registry field "
            << fsiDeformationField_ << ")" << endl;

        return;
    }

    const Time& runTime = mesh_.time();

    const label nPts = surface_->points().size();

    // Surface vertices (global frame): the preCICE point cloud. In-memory
    // only (NO_READ/NO_WRITE); the adapter binds to it by name in the registry
    fsiCoordFieldPtr_.reset
    (
        new vectorIOField
        (
            IOobject
            (
                fsiCoordFieldName_,
                runTime.timeName(),
                runTime,
                IOobject::NO_READ,
                IOobject::NO_WRITE
            ),
            surfacePoints()
        )
    );

    // Per-vertex forces and displacements, zero-initialised; written/read by
    // the sampler and the adapter through the registry
    const Field<vector> zeroVecs(nPts, vector::zero);

    fsiForceFieldPtr_.reset
    (
        new vectorIOField
        (
            IOobject
            (
                fsiForceFieldName_,
                runTime.timeName(),
                runTime,
                IOobject::NO_READ,
                IOobject::NO_WRITE
            ),
            zeroVecs
        )
    );

    // femShell test hook: a start-time file "<fsiDispFieldName_>" (the
    // solid-frame displacement d_i, one vector per vertex) is read when
    // present, so the contract can be exercised without preCICE. The legacy
    // contract never reads it (bitwise unchanged)
    fsiDispFieldPtr_.reset
    (
        new vectorIOField
        (
            IOobject
            (
                fsiDispFieldName_,
                runTime.timeName(),
                runTime,
                fsiFemShell_
              ? IOobject::READ_IF_PRESENT
              : IOobject::NO_READ,
                IOobject::NO_WRITE
            ),
            zeroVecs
        )
    );

    if (fsiDispFieldPtr_->size() != nPts)
    {
        FatalErrorInFunction
            << "FSI displacement field \"" << fsiDispFieldName_
            << "\" read from the start time has " << fsiDispFieldPtr_->size()
            << " entries but the surface has " << nPts << " vertices" << nl
            << exit(FatalError);
    }

    Info<< "Surface sampler: FSI coupling active (" << nPts << " vertices)"
        << nl
        << "    coordinate field   : " << fsiCoordFieldName_ << nl
        << "    force field        : " << fsiForceFieldName_ << nl
        << "    displacement field : " << fsiDispFieldName_ << endl;
}


void Foam::fv::surfaceSamplerBase::writeCoordinateField()
{
    // A surface that copies another blade's deformation owns no cloud
    if (!fsiActive_ || !fsiCoordFieldPtr_.valid())
    {
        return;
    }

    // Assign the current surface vertices (global frame) to the registry
    // field; the fem-shell contract registers the raw frame-f file vertices
    // (the structural mesh coordinates at theta = 0)
    *fsiCoordFieldPtr_ = fsiFemShell_ ? rawSurfacePoints() : surfacePoints();
}


void Foam::fv::surfaceSamplerBase::writeForceField
(
    const List<vector>& faceForces
)
{
    // A surface that copies another blade's deformation exports no force
    if (!fsiActive_ || !fsiForceFieldPtr_.valid())
    {
        return;
    }

    if (faceForces.size() != surface_->size())
    {
        FatalErrorInFunction
            << "Surface sampler FSI: expected " << surface_->size()
            << " per-face forces but received " << faceForces.size()
            << nl << exit(FatalError);
    }

    const faceList& faces = surface_->surfFaces();

    List<vector> vertexForces(surfacePoints().size(), vector::zero);

    forAll(faces, f)
    {
        const face& fv = faces[f];
        const vector Ff = faceForces[f];

        // Equal split over the face vertices: the vertex sum preserves the
        // total force (each face contributes Ff exactly once)
        const scalar w = 1.0/scalar(fv.size());

        forAll(fv, k)
        {
            vertexForces[fv[k]] += w*Ff;
        }
    }

    if (fsiFemShell_)
    {
        // fem-shell contract: the solid receives the inertial force in its
        // frame-f axes at theta = 0 and applies R^T(theta) itself, so the
        // written force is R_s(th) (Q(th) R_b)^T F_G
        const scalar th = fsiTotalAngle_;
        const tensor Q = rotationTensor(fsiRotationAxis_, th);
        const tensor Rs = rotationTensor(fsiSolidAxis_, th);
        const tensor M = Rs & (Q & fsiPlacementRotation_).T();

        forAll(vertexForces, i)
        {
            vertexForces[i] = M & vertexForces[i];
        }
    }

    // Registry the per-vertex force for the preCICE adapter (global frame
    // for the legacy contract)
    *fsiForceFieldPtr_ = vertexForces;

    // Optional correctness trace
    writeFsiDebug();
}


void Foam::fv::surfaceSamplerBase::writeFsiDebug()
{
    if
    (
        fsiDebugFile_.empty()
     || !Pstream::master()
     || !fsiForceFieldPtr_.valid()
    )
    {
        return;
    }

    std::ofstream os(fsiDebugFile_.c_str(), std::ios::app);

    if (!os)
    {
        return;
    }

    os.precision(fsiDebugPrecision_);

    const vectorIOField& F = *fsiForceFieldPtr_;
    const vectorIOField& u = *fsiDispFieldPtr_;

    os << "# t " << mesh_.time().value()
       << " n " << fsiCurrentPoints_.size() << '\n';

    forAll(fsiCurrentPoints_, i)
    {
        const point& X = fsiCurrentPoints_[i];

        os << i << ' '
           << X.x() << ' ' << X.y() << ' ' << X.z() << ' '
           << F[i].x() << ' ' << F[i].y() << ' ' << F[i].z() << ' '
           << u[i].x() << ' ' << u[i].y() << ' ' << u[i].z() << '\n';
    }
}


Foam::tensor Foam::fv::surfaceSamplerBase::rotationTensor
(
    const vector& axis,
    const scalar radians
)
{
    // Same arithmetic as actuatorLineElement::rotate (from SOWFA), so the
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


void Foam::fv::surfaceSamplerBase::initializeFsiGeometry()
{
    if (!fsiActive_)
    {
        return;
    }

    // The reference is the post-setup configuration: the placed vertices
    // (surfacePoints(): the owner's placement and the static azimuth/tilt/
    // yaw/pitch transforms, the same ones the face centroids went through)
    // and the face centroids
    fsiReferencePoints_ = surfacePoints();
    fsiReferenceCentroids_ = positions_;

    // femShell: the static placement R_b (raw vertex -> global at zero rotor
    // azimuth); the vertices rotate rigidly about the rotor axis afterwards
    fsiPlacementRotation_ = placementRotation_;

    fsiRotationPoint_ = vector::zero;
    fsiRotationAxis_ = vector(0, 0, 1);
    fsiTotalAngle_ = 0.0;
    fsiGeometryInitialized_ = true;

    // Publish the reference vertices: the preCICE point cloud is fixed and the
    // mapping is built once from this configuration
    writeCoordinateField();

    // Optionally write the reference cloud to a plain file, so an external
    // structural participant can register the same vertices
    if (!fsiCoordFileName_.empty() && fsiCoordFieldPtr_.valid())
    {
        // The fem-shell contract shares the raw frame-f vertices
        const pointField& cloud =
            fsiFemShell_ ? rawSurfacePoints() : surfacePoints();

        OFstream os(fsiCoordFileName_);
        os << "# FSI reference vertices (" << cloud.size()
           << ")" << nl;

        forAll(cloud, i)
        {
            os << cloud[i].x() << ' '
               << cloud[i].y() << ' '
               << cloud[i].z() << nl;
        }

        Info<< "Surface sampler: wrote the FSI reference cloud to "
            << fsiCoordFileName_ << endl;
    }

    Info<< "Surface sampler: FSI geometry reference captured ("
        << fsiReferencePoints_.size() << " vertices)" << endl;
}


void Foam::fv::surfaceSamplerBase::accumulateFsiRotation
(
    const point& rotationPoint,
    const vector& axis,
    const scalar radians
)
{
    fsiRotationPoint_ = rotationPoint;
    fsiRotationAxis_ = axis;
    fsiTotalAngle_ += radians;
}


const Foam::List<Foam::vector>&
Foam::fv::surfaceSamplerBase::fsiDisplacementSource() const
{
    if (fsiDeformationFrom_.empty())
    {
        return *fsiDispFieldPtr_;
    }

    if (!mesh_.time().foundObject<vectorIOField>(fsiDeformationField_))
    {
        FatalErrorInFunction
            << "fsi deformationFrom " << fsiDeformationFrom_
            << ": the displacement field \"" << fsiDeformationField_
            << "\" of that blade is not registered" << nl
            << exit(FatalError);
    }

    return mesh_.time().lookupObject<vectorIOField>(fsiDeformationField_);
}


void Foam::fv::surfaceSamplerBase::fsiUpdateGeometry()
{
    if (!fsiActive_ || !fsiGeometryInitialized_)
    {
        return;
    }

    const List<vector>& u = fsiDisplacementSource();

    // A copied displacement only makes sense on the very same vertices: the
    // donor's registered cloud (raw frame-f vertices) must equal this one
    if (!fsiDeformationFrom_.empty() && !fsiDeformationChecked_)
    {
        if (!mesh_.time().foundObject<vectorIOField>(fsiDeformationCoordField_))
        {
            FatalErrorInFunction
                << "fsi deformationFrom " << fsiDeformationFrom_
                << ": the coordinate field \"" << fsiDeformationCoordField_
                << "\" of that blade is not registered" << nl
                << exit(FatalError);
        }

        const vectorIOField& donor =
            mesh_.time().lookupObject<vectorIOField>(fsiDeformationCoordField_);
        const pointField& own = rawSurfacePoints();

        scalar maxDiff = 0;

        if (donor.size() == own.size())
        {
            forAll(own, i)
            {
                maxDiff = max(maxDiff, mag(donor[i] - own[i]));
            }
        }

        if (donor.size() != own.size() || maxDiff > 1e-6)
        {
            FatalErrorInFunction
                << "fsi deformationFrom " << fsiDeformationFrom_
                << ": the surface vertex coordinates differ from those of "
                << "the target blade's surface (frame f): " << own.size()
                << " vs " << donor.size() << " vertices, max difference "
                << maxDiff << " m" << nl
                << "The displacement can only be copied between blades that "
                << "read the same surface file" << nl
                << exit(FatalError);
        }

        fsiDeformationChecked_ = true;
    }

    if (u.size() != fsiReferencePoints_.size())
    {
        FatalErrorInFunction
            << "FSI displacement field \""
            << (fsiDeformationFrom_.empty() ? fsiDispFieldName_ : fsiDeformationField_)
            << "\" has "
            << u.size() << " entries but the surface has "
            << fsiReferencePoints_.size() << " vertices" << nl
            << exit(FatalError);
    }

    const tensor R = rotationTensor(fsiRotationAxis_, fsiTotalAngle_);

    pointField curVerts(fsiReferencePoints_.size());

    if (fsiFemShell_)
    {
        // fem-shell contract: the solid publishes d = R_s(th)*u with u the
        // elastic displacement in the body frame f, so u = R_s(th)^T d, and
        // current = O + Q(th) (reference + R_b u - O), reference = R_b X + t_b
        const tensor RsT = rotationTensor(fsiSolidAxis_, fsiTotalAngle_).T();

        forAll(curVerts, i)
        {
            const vector uBody = RsT & u[i];

            curVerts[i] =
                fsiRotationPoint_
              + (
                    R
                  & (
                        fsiReferencePoints_[i]
                      + (fsiPlacementRotation_ & uBody)
                      - fsiRotationPoint_
                    )
                );
        }
    }
    else
    {
        // current = rotationPoint + R & (reference + u_fsi - rotationPoint)
        forAll(curVerts, i)
        {
            curVerts[i] =
                fsiRotationPoint_
              + (R & (fsiReferencePoints_[i] + u[i] - fsiRotationPoint_));
        }
    }

    // Publish the current vertices (the element FSI update consumes them)
    fsiCurrentPoints_ = curVerts;

    // Refresh the face geometry from the deformed vertices
    PrimitivePatch<faceList, pointField> curPatch
    (
        surface_->surfFaces(),
        curVerts
    );

    positions_ = curPatch.faceCentres();
    normals_ = curPatch.faceNormals();
    areas_ = curPatch.magFaceAreas();

    updateBodyFrame();
}


// * * * * * * * * * * * * * * * * Destructor  * * * * * * * * * * * * * * * //

Foam::fv::surfaceSamplerBase::~surfaceSamplerBase()
{}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

Foam::scalar Foam::fv::surfaceSamplerBase::cellSize(const point& X) const
{
    scalar h = VGREAT;

    const label cellI = mesh_.findCell(X);

    if (cellI >= 0)
    {
        h = Foam::cbrt(mesh_.V()[cellI]);
    }

    // Reduce the sentinel over all processors; the rank owning the containing
    // cell contributes its local cell size
    reduce(h, minOp<scalar>());

    if (!(h < VGREAT))
    {
        FatalErrorInFunction
            << "Surface sample at " << X << " not found in mesh" << nl
            << exit(FatalError);
    }

    return h;
}


Foam::scalar Foam::fv::surfaceSamplerBase::kernel(const scalar r)
{
    // Eq. 8: smoothed four-point cosine kernel, support |r| <= 2.5
    const scalar ar = mag(r);

    if (ar <= 1.5)
    {
        return
            0.25
          + Foam::sin
            (
                constant::mathematical::pi*(2.0*ar + 1.0)/4.0
            )/(2.0*constant::mathematical::pi)
          - Foam::sin
            (
                constant::mathematical::pi*(2.0*ar - 1.0)/4.0
            )/(2.0*constant::mathematical::pi);
    }
    else if (ar <= 2.5)
    {
        return
            0.625
          - 0.25*ar
          - Foam::sin
            (
                constant::mathematical::pi*(2.0*ar - 1.0)/4.0
            )/(2.0*constant::mathematical::pi);
    }

    return 0.0;
}


Foam::vector Foam::fv::surfaceSamplerBase::interpolateVelocity
(
    const point& X,
    const volVectorField& U,
    const scalar h
) const
{
    // Eq. 7: kernel sum over the local cells within the kernel support,
    // delta_h*V = phi_x*phi_y*phi_z for a uniform local cell size h
    vector sumU = vector::zero;
    scalar sumW = 0.0;
    const scalar radius = 2.5*h;

    forAll(mesh_.cells(), cellI)
    {
        const vector d = mesh_.C()[cellI] - X;

        // Bounding-box prefilter on the kernel support
        if
        (
            mag(d.x()) > radius
         || mag(d.y()) > radius
         || mag(d.z()) > radius
        )
        {
            continue;
        }

        const scalar w =
            kernel(d.x()/h)*kernel(d.y()/h)*kernel(d.z()/h);

        if (w > 0.0)
        {
            sumU += w*U[cellI];
            sumW += w;
        }
    }

    // Every rank holds the full node list but only its local cells, so the
    // kernel sums must be reduced globally. returnReduce() returns the
    // reduced copy and leaves its argument unchanged, so the result has to
    // be assigned back: a discarded return keeps the rank-local partial
    // sums, making each rank interpolate from its own subset (a rank with
    // no cell in the stencil would report a zero velocity) instead of the
    // [YangSotiropoulos2018]'s Eq. 7 global kernel average.
    sumW = returnReduce(sumW, sumOp<scalar>());
    sumU = returnReduce(sumU, sumOp<vector>());

    if (sumW < SMALL)
    {
        // No cells within the kernel support (e.g. an off-wall probe outside
        // the mesh); treated as a zero velocity
        return vector::zero;
    }

    return sumU/sumW;
}


void Foam::fv::surfaceSamplerBase::distributeForce
(
    volVectorField& ff,
    const List<vector>& nodeForcesGlobal,
    const List<scalar>& nodeH,
    const List<List<label>>* candidates
) const
{
    if (candidates)
    {
        // Bounded path: each node visits only its precomputed candidate cells
        forAll(nodeForcesGlobal, i)
        {
            const point& X = positions_[i];
            const vector F = nodeForcesGlobal[i];
            const scalar h = nodeH[i];
            const List<label>& cells = (*candidates)[i];

            forAll(cells, k)
            {
                const label cellI = cells[k];
                const vector d = mesh_.C()[cellI] - X;

                const scalar w
                (
                    kernel(d.x()/h)
                  * kernel(d.y()/h)
                  * kernel(d.z()/h)
                );

                if (w > 0.0)
                {
                    // Eq. 18 with the [YangSotiropoulos2018]'s negative sign: the distributed
                    // force acts on the flow, F_i acts on the body
                    ff[cellI] -= F*(w/mesh_.V()[cellI]);
                }
            }
        }

        return;
    }

    forAll(nodeForcesGlobal, i)
    {
        const point& X = positions_[i];
        const vector F = nodeForcesGlobal[i];
        const scalar h = nodeH[i];
        const scalar radius = 2.5*h;

        // Every rank holds the full (replicated) node list and loops over its
        // local cells only, so each receiving cell is written exactly once by
        // its owner and every node contributes to every cell in its stencil
        forAll(mesh_.cells(), cellI)
        {
            const vector d = mesh_.C()[cellI] - X;

            // Bounding-box prefilter on the kernel support
            if
            (
                mag(d.x()) > radius
             || mag(d.y()) > radius
             || mag(d.z()) > radius
            )
            {
                continue;
            }

            const scalar w
            (
                kernel(d.x()/h)
              * kernel(d.y()/h)
              * kernel(d.z()/h)
            );

            if (w > 0.0)
            {
                // Eq. 18 with the [YangSotiropoulos2018]'s negative sign: the distributed
                // force acts on the flow, F_i acts on the body
                ff[cellI] -= F*(w/mesh_.V()[cellI]);
            }
        }
    }
}


// ************************************************************************* //
