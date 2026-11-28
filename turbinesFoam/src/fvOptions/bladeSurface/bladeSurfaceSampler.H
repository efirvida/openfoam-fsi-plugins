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
    Foam::fv::bladeSurfaceSampler

Description
    Rotating-frame surface sampler for the blade actuator surface model
    (Yang & Sotiropoulos, arXiv:1702.02108v4, Sec. 2.1 extended to an imported
    surface; design D4-D7).

    The sampler reads the blade triangulation in the canonical generation
    frame of the geometry pipeline (+z = span outward, +y = reference chord
    trailing -> leading, +x = y x z; design section 4.4) and places it in the
    rotor frame through the construction frame injected by the owning turbine
    source:

        X_global = surfaceOrigin
                 + z_gen*surfaceSpanDirection
                 + y_gen*surfaceChordDirection
                 + x_gen*(surfaceChordDirection ^ surfaceSpanDirection)

    With \c surfaceFrame bladeRoot the file is instead read in the blade-root
    frame f of the fem-shell/WindIO v2 mesh (+z span from the root, +x chord
    trailing -> leading, +y suction) and mapped to the canonical frame by
    x_c = -y_f, y_c = x_f, z_c = z_f + surfaceRootOffset (Rz(+90 deg) and the
    hub-radius shift) before the placement above. The FSI vertex cloud goes
    through the same transform as the centroids.

    Every face centroid becomes a node carrying the S1 sampling assets
    (area weight, outward normal, stable surface order). Each node is then
    associated once with an actuator line element:

    - station:        s(X) = (X - surfaceOrigin) & surfaceSpanDirection
    - chord fraction: c(X) = chordMount_i
                             - ((X - position_i) & unit(chordDirection_i))
                               /chordLength_i
      (0 at the leading edge, 1 at the trailing edge; the element frame of the
      assigned patch, design section 4.4)

    The node-to-element partition is the 1-D Voronoi partition along the
    station (patch boundaries at the element-station midpoints, open at the
    root/tip ends). The constructor asserts, fatally, that every node is
    assigned, that every element owns a non-empty patch and that the patch
    areas sum to the total surface area.

    The distribution uses a per-rank uniform bin grid over the local cell
    centres (bin size max(min_i support_i, small)), built once: the mesh is
    static, so the grid is the reusable part of the query. The per-node query
    visits the bins overlapping the node's kernel support **at its current
    position** and applies the S1 axis-aligned prefilter, so a per-addSup
    update is O(sum_i |support_i|) instead of a full local-cell scan. The
    nodes rotate with the blade through an Eulerian mesh, so the receiving
    cells may not be cached per node: a list cached at the construction
    azimuth would make the deposit miss (and then silently lose) the receiving
    cells as the blade advances. The support is 2.5*h_i for the [YangSotiropoulos2018] cosine
    kernel (Eq. 8) or eps_i*sqrt(ln(1000)) with eps_i = 2*cbrt(V_i)*meshFactor
    for the Gaussian ablation (D7).

    Body frame contract: the frame is built from the optional bodyOrigin and
    bodyAxis entries (defaults surfaceOrigin and surfaceSpanDirection), i.e.
    fixed at construction, so positions()/normals() are azimuth-dependent
    while the node ordering is fixed. Every rigid transform the owning blade
    forwards (rotate/translate/pitch) moves the global nodes, refreshes the
    body-frame copies and refreshes the per-node local cell size h_i (the
    kernel width follows the cells the node is actually in). pitch() is the
    documented rigid approximation about the root element pitch axis through
    the root chord pitch-axis point (D5).

    MPI follows the S1 replicated-node/local-cell design: every rank holds the
    full node list and builds candidates over its own local cells only, so
    every local cell is written exactly once by its owner.

    Reference: [YangSotiropoulos2018] X. Yang, F. Sotiropoulos, "A new class of
    actuator surface models for wind turbines", Wind Energy (2018),
    doi:10.1002/we.2162, arXiv:1702.02108v4 (journal volume/pages not
    verified); Eq. 7 velocity interpolation, Eq. 8 smoothed four-point cosine
    kernel, Eq. 18 force distribution. Entry in the repository REFERENCES.md.


SourceFiles
    bladeSurfaceSampler.C

\*---------------------------------------------------------------------------*/

#ifndef bladeSurfaceSampler_H
#define bladeSurfaceSampler_H

#include "surfaceSamplerBase.H"
#include "PtrList.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace fv
{

class actuatorLineElement;
class bladeSurfaceSource;

/*---------------------------------------------------------------------------*\
                  Class bladeSurfaceSampler Declaration
\*---------------------------------------------------------------------------*/

class bladeSurfaceSampler
:
    public surfaceSamplerBase
{
    // Private data

        //- Allow the owning distributor to read the partition and to fill the
        //  per-node force lists (the S1 friend pattern)
        friend class bladeSurfaceSource;

        //- Node positions in the canonical generation frame (raw STL order)
        List<point> canonicalNodes_;

        //- Span station of every node, m
        List<scalar> station_;

        //- LE-based chord fraction of every node (0 at the LE, 1 at the TE)
        List<scalar> chordFraction_;

        //- Owning element index of every node
        List<label> patch_;

        //- Node share of its patch force, A_i/sum_patch(A)
        List<scalar> patchAreaShare_;

        //- Local cell size of every node, cbrt(V) of its containing cell
        List<scalar> nodeH_;

        //- Nodes of the last cosineConservative distribution whose support
        //  had no receiving cell (zero total weight; force not deposited)
        mutable label zeroSupportNodes_;

        //- Wall seconds of refreshNodeH() since the last distribution on
        //  this rank: the per-node findCell loop and the list reduction
        //  (instrumentation only, reset by bladeSurfaceSource)
        scalar refreshSearchSeconds_;
        scalar refreshReduceSeconds_;

        //- Bounding box of this rank's mesh points: a node outside it lies
        //  in no local cell, so refreshNodeH() skips its findCell (the node
        //  set is replicated on every rank)
        boundBox localBounds_;

        //- Local cell that held each node at the last refresh (-1 if none on
        //  this rank): the seed of the next search, since a node moves at
        //  most a few cells per step
        List<label> nodeCell_;

        //- Per-node force on the blade per unit density, global frame
        //  patchAreaShare_[i]*elements_[patch_[i]].force()
        List<vector> nodeForces_;

        //- Per-node force on the blade in SI newtons, body frame (contract)
        List<vector> forces_;

        //- Per-rank uniform bin grid over the local cell centres (static: the
        //  mesh does not move, the nodes do)
        List<List<label>> bins_;

        //- Bin-grid origin (lower corner of the local cell-centre bounding box)
        point binMin_;

        //- Bin size of the grid above
        scalar binSize_;

        //- Bin-grid dimensions
        label nBinsX_;
        label nBinsY_;
        label nBinsZ_;

        //- Span station of every element, m
        List<scalar> elementStation_;

        //- Total patch area of every element, m^2
        List<scalar> patchArea_;

        //- Rotor origin of the construction frame (global frame)
        vector surfaceOrigin_;

        //- Construction span direction, outward root -> tip (unit)
        vector spanAxis_;

        //- Construction chord direction, trailing -> leading (unit)
        vector chordAxis_;

        //- Construction section normal, chordAxis_ ^ spanAxis_ (unit)
        vector normalAxis_;

        //- Root element pitch axis (element spanDirection at construction)
        vector pitchAxis_;

        //- Root chord pitch-axis point (root quarter-chord at construction)
        point pitchPoint_;

        //- Kernel mode: cosine ([YangSotiropoulos2018] Eq. 8), cosineConservative
        //  (cosine weights, f_c = F w_c/Sum(w V): Sum f V = F exactly, MPI
        //  reduced denominator) or gaussian (D7 ablation)
        word kernelMode_;

        //- Gaussian width factor (meshFactor), D7 fallback chain
        scalar meshFactor_;

        //- Input frame of the surface file: false = canonical generation
        //  frame (legacy default), true = blade-root frame f of the
        //  structural/WindIO v2 mesh (surfaceFrame bladeRoot)
        bool bladeRootFrame_;

        //- Distance along the span from the rotor origin to the blade-root
        //  origin of frame f, m (surfaceRootOffset; the hub radius)
        scalar rootOffset_;

        //- FSI element state: reference geometry and the per-element vertex
        //  sets (built from the face patch partition at FSI init)
        List<point> fsiElementRefPos_;
        List<vector> fsiElementRefChord_;
        List<vector> fsiElementRefSpan_;
        List<List<label>> fsiElementVertices_;
        bool fsiElementsInitialized_;


    // Private Member Functions

        //- No copy construct
        bladeSurfaceSampler(const bladeSurfaceSampler&) = delete;

        //- No copy assignment
        void operator=(const bladeSurfaceSampler&) = delete;

        //- Map a raw-file point/vector into the canonical generation frame
        //  (identity for the canonical frame; f -> canonical = Rz(+90 deg)
        //  plus the root offset along the span for the blade-root frame)
        point rawToCanonical(const point& p) const;
        vector rawToCanonicalVector(const vector& v) const;

        //- Place the raw STL nodes and vertices through the (canonical)
        //  construction frame
        void placeCanonicalNodes();

        //- Station/chord association and the 1-D Voronoi patch partition
        void buildPartition(PtrList<actuatorLineElement>& elements);

        //- Registration report (dict key reportRegistration): per sampled
        //  element the chord_fraction range of its patch and the in-plane
        //  offset of the patch against the element chord line, as metres
        //  along the chord and as an angle about the rotor axis (T20)
        void reportRegistration
        (
            PtrList<actuatorLineElement>& elements
        ) const;

        //- Kernel support radius of a node
        scalar nodeSupport(const scalar h) const;

        //- Build the per-rank bin grid and the per-node local cell size
        void buildBins();

        //- Refresh the per-node local cell size h_i at the current geometry
        //  (one findCell per node plus a single list reduction)
        void refreshNodeH();

        //- Scan one node's support box at its current position. With
        //  \c ffPtr null it accumulates the local Sum w V into \c sumWV (the
        //  cosineConservative denominator); with \c denom < 0 it deposits
        //  F*w/V (cosine, gaussian); with \c denom >= 0 it deposits F*w/denom.
        //  Returns the number of receiving cells.
        label scanNode
        (
            volVectorField* ffPtr,
            const label i,
            const vector& F,
            const scalar denom,
            scalar& sumWV
        ) const;

        //- Distribute one node's force over the cells of its support box at
        //  the node's current position; returns the number of receiving cells
        label distributeNodeForce
        (
            volVectorField& ff,
            const label i,
            const vector& F
        ) const;

        //- Rotate the node geometry rigidly about point/axis and refresh the
        //  body frame
        void rotateGeometry
        (
            const point& rotationPoint,
            const vector& axis,
            const scalar radians
        );

        //- Rotation matrix about axis by radians; the same arithmetic as
        //  actuatorLineElement::rotate (from SOWFA), for lockstep
        static tensor rotationMatrix(const vector& axis, const scalar radians);

        //- Best-fit rigid transform (Kabsch) mapping reference points P onto
        //  current points Q via H = sum (P-cP)(Q-cQ)^T and its SVD; returns
        //  the rotation R and the translation t (Q ~ R*P + t)
        static void rigidFit
        (
            const UList<point>& P,
            const UList<point>& Q,
            tensor& R,
            vector& t
        );

        //- Distribute the node forces onto the cells of their support boxes at
        //  the current node positions (Eq. 18); the kernel is the [YangSotiropoulos2018] cosine
        //  or the Gaussian ablation. \c localCandidates receives the number of
        //  receiving cells visited and \c localMax the largest per-node count.
        void distributeNodeForces
        (
            volVectorField& ff,
            const List<vector>& nodeForces,
            label& localCandidates,
            label& localMax
        ) const;


public:

    // Constructors

        //- Construct from the blade subdictionary, the mesh and the owning
        //  blade elements (the element frame drives the station/chord
        //  association and the pitch axis)
        bladeSurfaceSampler
        (
            const dictionary& dict,
            const fvMesh& mesh,
            PtrList<actuatorLineElement>& elements
        );


    //- Destructor
    virtual ~bladeSurfaceSampler();


    // Member Functions

        // Access

            //- Node positions in the canonical generation frame (for the
            //  blade-root frame, after the f -> canonical mapping)
            inline const List<point>& canonicalNodes() const;

            //- Input surface frame is the blade-root frame f
            inline bool bladeRootFrame() const;

            //- Root offset of frame f along the span, m (0 for canonical)
            inline scalar rootOffset() const;

            //- Span station of every node, m
            inline const List<scalar>& station() const;

            //- LE-based chord fraction of every node
            inline const List<scalar>& chordFraction() const;

            //- Owning element index of every node
            inline const List<label>& patch() const;

            //- Node share of its patch force
            inline const List<scalar>& patchAreaShare() const;

            //- Local cell size of every node
            inline const List<scalar>& nodeH() const;

            //- Span station of every element, m
            inline const List<scalar>& elementStation() const;

            //- Total patch area of every element, m^2
            inline const List<scalar>& patchArea() const;

            //- Per-node force on the blade in SI newtons, body frame
            inline const List<vector>& forces() const;

            //- Kernel mode ('cosine', 'cosineConservative' or 'gaussian')
            inline const word& kernelMode() const;

            //- Nodes with zero total weight in the last cosineConservative
            //  distribution (rank-local count of replicated nodes)
            inline label zeroSupportNodes() const;

            //- Gaussian width factor
            inline scalar meshFactor() const;


        // FSI coupling layer (no-op when the 'fsi' sub-dictionary is absent)

            //- Capture the per-element reference geometry and the
            //  vertex->element association
            void initializeFsiElements(PtrList<actuatorLineElement>& elements);

            //- Update the element geometry from the per-patch rigid fit of the
            //  current surface vertices
            void fsiUpdateElements(PtrList<actuatorLineElement>& elements);


        // Manipulation (rigid, forwarded by the owning blade source)

            //- Rotate the nodes about point/axis by radians
            void rotate
            (
                const point& rotationPoint,
                const vector& axis,
                const scalar radians
            );

            //- Translate the nodes
            void translate(const vector& translation);

            //- Pitch the surface rigidly about the root element pitch axis
            //  through the root chord pitch-axis point (documented
            //  approximation, D5)
            void pitch(const scalar radians);
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace fv
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#include "bladeSurfaceSamplerI.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
