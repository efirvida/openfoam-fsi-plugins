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
    Foam::fv::bladeSurfaceSource

Description
    Per-blade distributor of the BEM element forces over an imported blade
    triangulation (blade actuator surface model, S2; design D1/D8/D9).

    A plain helper owned by the blade \c actuatorLineSource when the blade
    subdictionary carries \c surfaceGeometry; it is not an \c fv::option and
    is not added to the option run-time selection table (D1). It owns a
    \c bladeSurfaceSampler and consumes the owning blade's
    \c PtrList<actuatorLineElement> after the element loop:

    - per node: \c F_node = patchAreaShare_i*elements_[patch_i].force()
      (per unit density, force on the blade)
    - per candidate cell: \c forceField_[c] -= F_node*(w/V_c), the [YangSotiropoulos2018]'s
      Eq. 18 with the S1 sign, over the node's bounded candidate list
    - the returned total is the distributed force (global, \c returnReduce);
      partition of unity makes it equal the summed element forces in the
      incompressible reference, and it replaces the element-loop total so the
      reported blade force matches the applied load (D8-consistent)

    Unit convention: the element force is per unit density. The SI contract
    (sampler \c forces(), per-station CSV) uses \c rho (default 1) as the
    reference density, the S1 convention. \c moment() returns the moment of
    the distributed load about a point, per unit density, global frame.

    Compressible overload: the element's public \c force() already carries the
    element-local density (\c multiplyForceRho). The distributor recovers the
    per-unit-density share and re-applies the density at the node, following
    the S1 node-local density convention; the incompressible reference
    (Phase VI) has a unit ratio.

    Output (master rank only, \c postProcessing/bladeSurface/):

    \verbatim
    <owner>.surface.csv              per-station (writePerf, default true)
    <owner>.surface_nodes.csv        per-node (writeNodePerf, default false; independent of writePerf)
    <owner>.surface_distribution.csv per-addSup instrumentation (logDistribution)
    \endverbatim

    The per-station schema is
    \c time,station,root_dist,area,force_x,force_y,force_z,c_ref_n,c_ref_t,f_ref_n,f_ref_t
    and the per-node schema is
    \c time,node,x,y,z,nx,ny,nz,fx,fy,fz,area,station,chord_fraction
    (design section 4.5). The per-node vector and point quantities are the
    GLOBAL (mesh) frame, the same frame as the element and turbine CSVs, so the
    node moment \c sum(X_i x F_i) can be reconstructed without a frame change;
    \c station and \c chord_fraction are the azimuth-invariant labels of the
    node (the canonical STL span coordinate and the LE-based chord fraction).

    Instrumentation (D6, spec "Bounded distribution and performance
    measurement"): each \c distribute() counts the surface nodes, the
    candidate entries visited and the wall seconds, reduces the candidate
    total/maximum across ranks and, when \c logDistribution (default true),
    emits one \c Info line on the master rank and appends one row to
    \c <owner>.surface_distribution.csv. The counters are observational only:
    the distribution result is unchanged. The schema is
    \c time,nodes,candidates,mean_candidates,max_candidates,seconds.

    FSI force export distribution (fsi-surface-pressure-forces T4, opt-in).
    The 'fsi' sub-dictionary key \c forceDistribution selects how the element
    force is split over the faces of its patch in the EXPORTED nodal force
    field only (the copy handed to writeForceField); the flow deposition
    (\c distributed above) and the reported torque are never touched:

    - \c areaUniform (default): the area share, bitwise the delivered export;
    - \c pressure: per face f_i = -kappa Cp_i A_i n_i (Cp of the face side at
      its chord fraction from the airfoil table at the element alpha and Re,
      key \c cpTable plus the ASM chordwise limits \c alphaMin, \c alphaMax,
      \c maxAlphaGap, \c minTotalCn), kappa fixing the normal component of the
      patch sum to the element force, the remainder of the element force
      spread by area (the tangential share), then the minimal-norm
      correction below. Any table status but OK, a missing table, a zero
      normal load, a wrong-signed kappa or a kappa outside the range below
      falls back to the area split corrected the same way; fallbacks are
      counted by reason.

      kappa = normalE/sumNormal has a pole where the table loads cancel in
      the normal direction (sumNormal -> 0). With q = rho |U_rel|^2/2 the
      ratio kappa/q = F_n,element/(q sum(-Cp A n.n_e)) is ~ cn_polar/cn_table
      (projected area ~ c span), 1 for a polar consistent with its table.
      Accepted range [1/maxKappaRatio, maxKappaRatio] (key \c maxKappaRatio,
      default 4, >= 1), else reason \c kappaRange; kappa and kappa/q are
      columns of the station CSV.

    Per-element tables (fsi-surface-pressure-forces T6b): instead of the single
    \c cpTable the 'fsi' dictionary may give
    \verbatim
        cpTables   { "FFA-W3-211" "data/FFA-W3-211_cp.foam"; ... };  // table per airfoil
        cpStations "data/stations_airfoils.foam";                    // station map
    \endverbatim
    (both keys together, not with \c cpTable). The station file
    (tools/airfoil_cp_stations_to_foam.py, from stations_airfoils.csv) lists
    \c spanFrac, \c airfoilA, \c airfoilB and \c weightB per blade station;
    every element takes the station nearest to its \c rootDistance (span
    fraction 0 root to 1 tip, as the polars). The Cp_upper/Cp_lower of both
    airfoils are evaluated at the element (alpha, Re) and blended
    Cp = (1 - weightB) Cp_A + weightB Cp_B. An airfoil absent from \c cpTables
    has no table: when no needed airfoil has one the element is counted as
    \c noTable, when one has and the other has not as \c mixedTable (owner
    decision L9: the whole station falls back to the area split corrected to
    the element force and moment, never the tabled airfoil alone). An airfoil
    with weight exactly zero (A at weightB 1, B at weightB 0) is not needed.
    The table statuses of either airfoil (alpha range or gap, Re range, low
    load) fall the element back and are counted likewise.

    Two-constraint correction. With r_i = X_i - p_q (p_q the element quarter
    chord point, position + (chordMount - 1/4)*chord along the chord line) and
    weights A_i, the correction d_i minimising sum |d_i|^2/A_i subject to
    sum d_i = F_e - sum f_i and sum r_i x d_i = M_e - sum r_i x f_i is
    d_i = A_i (lambda + mu x r_i): a uniform traction plus a force field
    linear in position (the rigid-rotation pattern, which in the section plane
    is the load linear in chord). lambda, mu solve the 6 x 6 symmetric system
    [ A I, -[S]x ; [S]x, J ] (lambda, mu) = (dF, dM), S = sum A_i r_i,
    J = sum A_i (|r_i|^2 I - r_i r_i). F_e is the element force in N and M_e
    the element moment about p_q (cm term: 0.5 c^2 L cm |U|^2 rho along the
    span axis, plus (position - p_q) x F_e), all with the reference density
    (compressible: the element-local density). The patch force and moment of
    the export equal F_e and M_e to roundoff.

    Reference: [YangSotiropoulos2018] X. Yang, F. Sotiropoulos, "A new class of
    actuator surface models for wind turbines", Wind Energy (2018),
    doi:10.1002/we.2162, arXiv:1702.02108v4 (journal volume/pages not
    verified); Eq. 7 velocity interpolation, Eq. 8 smoothed four-point cosine
    kernel, Eq. 18 force distribution. Entry in the repository REFERENCES.md.


SourceFiles
    bladeSurfaceSource.C

\*---------------------------------------------------------------------------*/

#ifndef bladeSurfaceSource_H
#define bladeSurfaceSource_H

#include "bladeSurfaceSampler.H"
#include "volFields.H"
#include "OFstream.H"
#include "chordwisePressureTable.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace fv
{

class actuatorLineElement;

/*---------------------------------------------------------------------------*\
                  Class bladeSurfaceSource Declaration
\*---------------------------------------------------------------------------*/

class bladeSurfaceSource
{
    // Private data

        //- Surface sampler (geometry, partition, candidates, node forces)
        bladeSurfaceSampler sampler_;

        //- Mesh the surface is sampled on
        const fvMesh& mesh_;

        //- Owning blade elements (the BEM force source)
        PtrList<actuatorLineElement>& elements_;

        //- Number of element patches
        label nElements_;

        //- Output file base name (<ownerName>.surface)
        word name_;

        //- Switch for the per-station CSV
        bool writePerf_;

        //- Switch for the opt-in per-node CSV
        bool writeNodePerf_;

        //- Switch for the per-addSup instrumentation line and CSV (D6)
        bool logDistribution_;

        //- Per-station output file stream
        OFstream* stationFile_;

        //- Per-node output file stream
        OFstream* nodeFile_;

        //- Per-addSup instrumentation file stream (logDistribution_)
        OFstream* distributionFile_;

        //- Candidate entries visited in the last distribute(), global sum
        label lastCandidateTotal_;

        //- Wall seconds of the last distribute()
        scalar lastSeconds_;

        //- Pressure-weighted FSI export (forceDistribution pressure)
        bool pressureExport_;

        //- Per element airfoil Cp tables of the pressure export: table of
        //  airfoil A and B (null: the airfoil has no table) and the blend
        //  weight of B. A single cpTable is A with weight 0
        List<const fv::chordwisePressureTable*> cpTableA_;
        List<const fv::chordwisePressureTable*> cpTableB_;
        List<scalar> cpWeightB_;

        //- Table validity limits (same keys as the ASM chordwise feature)
        scalar cpAlphaMin_;
        scalar cpAlphaMax_;
        scalar cpMaxAlphaGap_;
        scalar cpMinTotalCn_;

        //- kappa/q is accepted in [1/cpMaxKappaRatio_, cpMaxKappaRatio_]
        scalar cpMaxKappaRatio_;

        //- Kinematic viscosity for the element Reynolds number
        scalar nu_;

        //- Faces of every element patch
        List<List<label>> patchFaces_;

        //- Exported SI face forces of the last distribute() (pressure export)
        List<vector> exportedForces_;

        //- Per element: quarter chord pivot, element moment about it (N m),
        //  table used flag and fallback reason of the last distribute()
        List<point> elementPivot_;
        List<vector> elementMoment_;
        List<label> elementShapeUsed_;
        List<label> elementReason_;

        //- kappa (normalE/sumNormal, N/m^2 per unit Cp) and kappa/q of the
        //  last distribute() (0 when not computed)
        List<scalar> elementKappa_;
        List<scalar> elementKappaQ_;

        //- Fallback counters by reason per element, and shape used count
        List<List<label>> nFallback_;
        label nShape_;


    // Private Member Functions

        //- No copy construct
        bladeSurfaceSource(const bladeSurfaceSource&) = delete;

        //- No copy assignment
        void operator=(const bladeSurfaceSource&) = delete;

        //- Create the output file(s) under postProcessing/bladeSurface
        void createOutputFiles();

        //- Write the CSV(s) on the master rank
        void writeOutput();

        //- Write the per-station CSV
        void writeStationCsv();

        //- Write the per-node CSV
        void writeNodeCsv();

        //- Replace the exported face forces by the pressure-weighted
        //  distribution of every element patch (see the class description).
        //  \c elementRho is the density scaling the element moment.
        void pressureExport
        (
            List<vector>& exported,
            const List<scalar>& elementRho,
            const bool compressible
        );

        //- Name of a fallback reason index (table status or export reason)
        static word reasonName(const label i);


public:

    // Constructors

        //- Construct from the owning blade name, the blade subdictionary,
        //  the mesh and the owning blade elements
        bladeSurfaceSource
        (
            const word& ownerName,
            const dictionary& dict,
            const fvMesh& mesh,
            PtrList<actuatorLineElement>& elements
        );


    //- Destructor
    ~bladeSurfaceSource();


    // Member Functions

        // Distribution

            //- Distribute the element forces over the surface nodes (Eq. 18)
            //  into the owning blade's force field. \c rhoPtr selects the
            //  compressible overload (local-density scaling); \c bladeForce
            //  receives the distributed total on return.
            void distribute
            (
                volVectorField& bladeForceField,
                vector& bladeForce,
                const volScalarField* rhoPtr = nullptr
            );


        // Manipulation (rigid transform lockstep with the owning blade, D5)

            //- Rotate the surface about point/axis by radians
            void rotate
            (
                const point& rotationPoint,
                const vector& axis,
                const scalar radians
            );

            //- Translate the surface
            void translate(const vector& translation);

            //- Pitch the surface rigidly about the root element pitch axis
            //  through the root chord pitch-axis point (documented
            //  approximation, D5)
            void pitch(const scalar radians);


        // FSI coupling layer (no-op when the 'fsi' sub-dictionary is absent)

            //- Capture the FSI geometry reference at the post-setup
            //  configuration
            void initializeFsiGeometry();

            //- Capture the per-element FSI reference geometry
            void initializeFsiElements();

            //- Recompute the FSI geometry as R(total)*(reference + u_fsi)
            void fsiUpdateGeometry();

            //- Update the element geometry from the per-patch rigid fit
            void fsiUpdateElements();


        // Evaluation

            //- Moment of the distributed load about point, per unit density,
            //  global frame (D8; replaces the element moment when active)
            vector moment(const point& p) const;


        // Access

            //- Return the surface sampler
            inline const bladeSurfaceSampler& sampler() const;

            //- A constructed distributor is active: the owning blade source
            //  controls activation by construction (D1)
            inline bool active() const;
};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace fv
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#include "bladeSurfaceSourceI.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //
