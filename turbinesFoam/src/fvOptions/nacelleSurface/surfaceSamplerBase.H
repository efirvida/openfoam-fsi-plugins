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
    Foam::fv::surfaceSamplerBase

Description
    Frame- and force-model-agnostic base for surface-sampling objects.

    It provides only the generic sampling assets shared by the surface
    implementations:

    - the \c MeshedSurface<face> load (format auto-detected from the file
      extension: STL, OBJ, VTK, ...) with case-relative path resolution (key
      configurable, default \c geometry); mixed tri/quad/poly faces are kept
    - the surface vertices (the FSI point cloud) and the centroid node set:
      one node per face in surface face order, with the outward unit normal
      and the area weight
    - the body-frame transform (optional \c bodyOrigin and \c bodyAxis entries,
      completed deterministically) and the body-frame node geometry
    - the local cell size (findCell + reduce(minOp) sentinel)
    - the [YangSotiropoulos2018]'s smoothed four-point cosine kernel (Eq. 8, support |r| <= 2.5)
      and the kernel-smoothed velocity interpolation (Eq. 7)
    - the Eq. 18 distribution helper: candidate list optional, \c nullptr means
      "all local cells" (the original nacelle behavior, byte-for-byte)
    - the reference density \c rhoRef_ for the SI-newton contract conversion

    Concrete samplers add their own force model, body frame and per-node force
    lists (\c nacelleSurfaceSampler is the static-frame, direct-forcing/friction
    consumer; the blade surface sampler is the rotating-frame, BEM-distribution
    consumer). This class never calls a force model.

    Reference: [YangSotiropoulos2018] X. Yang, F. Sotiropoulos, "A new class of
    actuator surface models for wind turbines", Wind Energy (2018),
    doi:10.1002/we.2162, arXiv:1702.02108v4 (journal volume/pages not
    verified); Eq. 7 velocity interpolation, Eq. 8 smoothed four-point cosine
    kernel, Eq. 18 force distribution. Entry in the repository REFERENCES.md.


SourceFiles
    surfaceSamplerBase.C
    surfaceSamplerBaseI.H

\*---------------------------------------------------------------------------*/

#ifndef surfaceSamplerBase_H
#define surfaceSamplerBase_H

#include "autoPtr.H"
#include "List.H"
#include "dictionary.H"
#include "point.H"
#include "vector.H"
#include "tensor.H"
#include "MeshedSurface.H"
#include "face.H"
#include "vectorIOField.H"
#include "Time.H"
#include "fvMesh.H"
#include "volFieldsFwd.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace fv
{

/*---------------------------------------------------------------------------*\
                   Class surfaceSamplerBase Declaration
\*---------------------------------------------------------------------------*/

class surfaceSamplerBase
{

protected:

    // Protected data

        //- Mesh the surface is sampled on
        const fvMesh& mesh_;

        //- Surface mesh (tri/quad/poly), format auto-detected from extension
        autoPtr<MeshedSurface<face>> surface_;

        //- Node positions (global frame, face centroids, face order)
        List<point> positions_;

        //- Node outward unit normals (global frame)
        List<vector> normals_;

        //- Node area weights
        List<scalar> areas_;

        //- Node positions in the body frame (the sampling contract)
        List<point> positionsBody_;

        //- Node normals in the body frame (the sampling contract)
        List<vector> normalsBody_;

        //- Body origin in the global frame
        vector bodyOrigin_;

        //- Body-to-global rotation tensor (columns: body axes in global frame)
        tensor bodyToGlobal_;

        //- Body-to-global transform is identity
        bool identityBodyFrame_;

        //- Reference density for the SI-newton conversion of forces()
        scalar rhoRef_;

        //- Optional FSI coupling layer, enabled by the 'fsi' sub-dictionary
        bool fsiActive_;

        //- FSI registry field names (surface vertices, forces, displacements)
        word fsiCoordFieldName_;
        word fsiForceFieldName_;
        word fsiDispFieldName_;

        //- Optional file the reference vertices are written to at FSI init,
        //  so an external structural participant can share the point cloud
        fileName fsiCoordFileName_;

        //- Optional per-vertex coupling trace (coordinates, force and
        //  displacement) appended every step, for the correctness checker
        word fsiDebugFile_;

        //- Significant digits of the debug file (default 6, the stream default)
        label fsiDebugPrecision_;

        //- Owning FSI registry fields; created only when the layer is active
        autoPtr<vectorIOField> fsiCoordFieldPtr_;
        autoPtr<vectorIOField> fsiForceFieldPtr_;
        autoPtr<vectorIOField> fsiDispFieldPtr_;

        //- FSI geometry reference (post-setup vertices and face centroids)
        List<point> fsiReferencePoints_;
        List<point> fsiReferenceCentroids_;

        //- Current FSI surface vertices (valid after fsiUpdateGeometry())
        List<point> fsiCurrentPoints_;

        //- Accumulated rigid rotation of the FSI reference
        point fsiRotationPoint_;
        vector fsiRotationAxis_;
        scalar fsiTotalAngle_;

        //- True once the FSI geometry reference has been captured
        bool fsiGeometryInitialized_;

        //- fem-shell exchange contract (fsi { contract femShell; }): the
        //  preCICE vertices are the raw frame-f file vertices, the force is
        //  written in the solid frame and the displacement is the solid's
        //  R_s(theta)*u (see createFsiFields()). Default: the legacy
        //  global-frame contract
        bool fsiFemShell_;

        //- femShell: unit rotation axis of the solid (fsi solidRotationAxis,
        //  default +y of the blade frame f)
        vector fsiSolidAxis_;

        //- femShell: name of the blade whose elastic displacement this
        //  surface copies (fsi deformationFrom); empty = own preCICE fields
        word fsiDeformationFrom_;

        //- femShell: registry displacement field of that blade (injected by
        //  the turbine as fsi deformationFromField)
        word fsiDeformationField_;

        //- femShell: registry coordinate field of that blade (injected as
        //  fsi deformationFromCoordField); its vertices must equal this
        //  surface's raw vertices, checked at the first geometry update
        word fsiDeformationCoordField_;
        bool fsiDeformationChecked_;

        //- femShell: static placement rotation R_b (raw vertex -> global at
        //  zero rotor azimuth), captured with the FSI reference
        tensor fsiPlacementRotation_;

        //- Surface vertices after the owner's placement transform (global
        //  frame, same order as the raw file). Empty for a sampler that
        //  never places its surface (nacelle): surfacePoints() then falls
        //  back to the raw file vertices
        pointField placedPoints_;

        //- Placement transform, raw file vertex -> global (static rotor
        //  placement: construction frame, azimuth, tilt, yaw, pitch):
        //      placed = placementRotation_ & raw + placementTranslation_
        tensor placementRotation_;
        vector placementTranslation_;


    // Protected Member Functions

        //- No copy construct
        surfaceSamplerBase(const surfaceSamplerBase&) = delete;

        //- No copy assignment
        void operator=(const surfaceSamplerBase&) = delete;

        //- Build the body frame transform and the body-frame node geometry
        void createBodyFrame(const dictionary& dict);

        //- Local cell size h = cbrt(V[cell]) of the cell containing X,
        //  resolved with a findCell + reduce(minOp) sentinel. Fatal if the
        //  point is not found on any processor (unreachable sample).
        scalar cellSize(const point& X) const;

        //- Smoothed four-point cosine kernel (Eq. 8), support |r| <= 2.5
        static scalar kernel(const scalar r);

        //- Kernel-smoothed velocity interpolation at X (Eq. 7); h is the
        //  node's local cell size
        vector interpolateVelocity
        (
            const point& X,
            const volVectorField& U,
            const scalar h
        ) const;

        //- Refresh the body-frame positions/normals from the global lists
        void updateBodyFrame();

        //- Set the placement transform raw vertex -> global and recompute
        //  the placed vertex cloud (the FSI reference and the preCICE
        //  coordinates are taken from it, S9)
        void setPlacement(const tensor& R, const vector& t);

        //- Compose a rigid rotation about a point into the placement
        void rotatePlacement(const point& rotationPoint, const tensor& RM);

        //- Compose a translation into the placement
        void translatePlacement(const vector& translation);

        //- Displacement field the geometry update reads: the own registry
        //  field or, with deformationFrom, the donor blade's field
        const List<vector>& fsiDisplacementSource() const;

        //- Create the optional FSI registry fields from the 'fsi' sub-dict;
        //  no-op when the sub-dict is absent (the coupling layer stays off)
        void createFsiFields(const dictionary& dict);

        //- Rotation tensor about a unit axis by radians (same arithmetic as
        //  the element rotation, for lockstep)
        static tensor rotationTensor(const vector& axis, const scalar radians);

        //- Distribute the per-node forces onto the local cells (Eq. 18).
        //  When \c candidates is \c nullptr every local cell is visited (the
        //  original nacelle loop); otherwise only the precomputed candidate
        //  cell labels of each node are visited.
        void distributeForce
        (
            volVectorField& ff,
            const List<vector>& nodeForcesGlobal,
            const List<scalar>& nodeH,
            const List<List<label>>* candidates
        ) const;


public:

    // Constructors

        //- Construct from a dictionary and the mesh; \c geometryKey names the
        //  entry giving the surface triangulation file
        surfaceSamplerBase
        (
            const dictionary& dict,
            const fvMesh& mesh,
            const word& geometryKey = "geometry"
        );


    //- Destructor
    virtual ~surfaceSamplerBase();


    // Member Functions

        // Access

            //- Number of nodes (face centroids)
            inline label nNodes() const;

            //- Surface mesh vertices in the global frame (the FSI point
            //  cloud): the placed vertices when the owner placed the
            //  surface, otherwise the raw file vertices
            inline const pointField& surfacePoints() const;

            //- Surface vertices exactly as read from the file (the owner's
            //  input frame, e.g. the structural mesh frame)
            inline const pointField& rawSurfacePoints() const;

            //- Placement rotation, raw vertex -> global (identity if the
            //  surface was never placed). Together with
            //  placementTranslation() this is the transform the FSI
            //  reference cloud was built with
            inline const tensor& placementRotation() const;

            //- Placement translation, raw vertex -> global
            inline const vector& placementTranslation() const;

            //- Node positions in the body frame
            inline const List<point>& positions() const;

            //- Node outward unit normals in the body frame
            inline const List<vector>& normals() const;

            //- Node area weights
            inline const List<scalar>& areas() const;

            //- Node positions in the global (mesh) frame
            inline const List<point>& positionsGlobal() const;

            //- Node outward unit normals in the global (mesh) frame
            inline const List<vector>& normalsGlobal() const;

            //- Body-to-global rotation tensor (columns: body axes in the
            //  global frame); its transpose maps global vectors into the
            //  body frame
            inline const tensor& bodyToGlobal() const;

            //- Reference density used for the SI conversion
            inline scalar rhoRef() const;

            //- True when the optional FSI coupling fields are active
            inline bool fsiActive() const;

            //- True once the FSI geometry reference has been captured
            inline bool fsiGeometryInitialized() const;

            //- True for the fem-shell exchange contract
            inline bool fsiFemShell() const;

            //- Current FSI surface vertices (valid after fsiUpdateGeometry())
            inline const List<point>& fsiCurrentPoints() const;

            //- FSI reference surface vertices (captured post-setup)
            inline const List<point>& fsiReferencePoints() const;

            //- FSI registry field names
            inline const word& fsiCoordinateFieldName() const;
            inline const word& fsiForceFieldName() const;
            inline const word& fsiDisplacementFieldName() const;


    // FSI coupling layer

        //- Write the current surface vertices to the coordinate field
        void writeCoordinateField();

        //- Project per-face forces onto the surface vertices (equal split,
        //  force-conserving) and write the FSI force field (global frame).
        //  No-op when the FSI layer is off.
        void writeForceField(const List<vector>& faceForces);

        //- Append the per-vertex coupling trace (coordinates, force and
        //  displacement) to fsiDebugFile_ when configured. No-op otherwise.
        void writeFsiDebug();

        //- Capture the FSI geometry reference at the post-setup configuration
        //  and reset the accumulated rotation. No-op when the layer is off.
        void initializeFsiGeometry();

        //- Accumulate a rigid rotation of the FSI reference; called from the
        //  sampler's rotate path once the reference is captured
        void accumulateFsiRotation
        (
            const point& rotationPoint,
            const vector& axis,
            const scalar radians
        );

        //- Recompute the current geometry as R(total)*(reference + u_fsi) and
        //  refresh the face centroids, normals and areas. No-op when the layer
        //  is off or the reference is not captured yet.
        void fsiUpdateGeometry();
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace fv
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#include "surfaceSamplerBaseI.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
