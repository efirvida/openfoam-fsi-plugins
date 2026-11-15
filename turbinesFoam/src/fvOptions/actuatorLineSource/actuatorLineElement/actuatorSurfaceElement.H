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
    Foam::fv::actuatorSurfaceElement

Description
    An actuator surface element: an actuator line element that averages the
    inflow velocity over \c nChordwise equal chord strips and distributes the
    aerodynamic force uniformly across those strips ([YangSotiropoulos2018] Yang & Sotiropoulos,
    Wind Energy 2018, doi:10.1002/we.2162, arXiv:1702.02108v4, Sec. 2.1), spread with a spherical Gaussian kernel
    whose width is mesh-based ([Massie2019] Massie, Ouro, Stoesser & Luo,
    Energies 12(24):4741, 2019, doi:10.3390/en12244741, Eq. 13;
    this element keeps their mesh branch 4*cbrt(V) at the default meshFactor
    and drops the c/4 branch). A hybrid of the two, not either paper's model.

    Optional chordwise pressure shape (opt-in, per profile): when the profile
    data dictionary of the element carries a \c chordwisePressure block with
    \c active on, the normal force (the component of the element force along
    the planform normal, i.e. the pressure force normal to the chord) is split
    over the strips with the fractions of the tabulated pressure jump
    Cp_lower - Cp_upper of the airfoil at the element effective angle of attack
    (and Re) instead of uniformly, see \c chordwisePressureTable. The strip
    forces always sum exactly to the element force: only the chordwise
    distribution (hence the centre of pressure and the pitching moment)
    changes. The tangential component (along the chord) and any remaining
    component keep the uniform split: the table gives the pressure jump only,
    so a shape-consistent tangential distribution (suction at the leading edge,
    friction) is not available. Outside the validity range of the table the
    element falls back to the uniform split and the fallbacks are counted.

    Optional sampling shift (opt-in, only with the shape): \c sampleShift on
    in the \c chordwisePressure block moves the strip sample points of the
    inflow velocity by (x_c - 0.5) c along the chord, x_c = sum_k w_k
    (k + 0.5)/nChordwise being the force centroid of the strip fractions of
    the previous step, so the sampling follows the force instead of staying
    at mid-chord. Default off: the sampling is unchanged.

    The blade element momentum force chain -- coefficient lookup, dynamic
    stall, added mass, end effects, and CSV output -- is inherited unchanged
    from \c actuatorLineElement; only inflow sampling, force projection, and
    projection width differ.

SourceFiles
    actuatorSurfaceElement.C

\*---------------------------------------------------------------------------*/

#ifndef actuatorSurfaceElement_H
#define actuatorSurfaceElement_H

#include "actuatorLineElement.H"
#include "chordwisePressureTable.H"

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

namespace Foam
{
namespace fv
{

/*---------------------------------------------------------------------------*\
                        Class actuatorSurfaceElement Declaration
\*---------------------------------------------------------------------------*/

class actuatorSurfaceElement
:
    public actuatorLineElement
{

protected:

    // Protected data

        //- Number of chordwise strips used for inflow averaging and force
        //  distribution
        label nChordwise_;

        //- Chordwise pressure table; null when the shape is off (default)
        const chordwisePressureTable* shapeTable_;

        //- Per-element validity narrowing and guards of the shape
        scalar shapeAlphaMin_;
        scalar shapeAlphaMax_;
        scalar shapeMaxAlphaGap_;
        scalar shapeMinTotalCn_;

        //- Strip fractions of the normal force deposited at the last call
        //  (1/nChordwise for a fallback)
        scalarField stripFractions_;

        //- Move the inflow sample points with the force centroid
        //  (chordwisePressure sampleShift, default off)
        bool sampleShift_;

        //- True once the sampling shift value of this element was logged
        bool sampleShiftLogged_;

        //- Calls that used the shape, and fallbacks per reason
        label nShape_;
        List<label> nFallback_;

        //- Per-element chordwise output file (shape on, writePerf true)
        autoPtr<OFstream> chordwiseFile_;


    // Protected Member Functions

        //- Return the midpoint of chord strip k, located at
        //  X_k = position_ + (chordMount_ - (k + 0.5)/nChordwise_) * c *
        //  unit(chordDirection_)
        vector chordPoint(label k) const;

        //- Calculate projection width from the mesh only
        scalar calcProjectionEpsilon() override;

        //- Read the optional chordwisePressure block of the profile data
        void readChordwisePressure();

        //- Open the chordwise output file and write its header
        void createChordwiseFile();

        //- Write one row of the chordwise output file
        void writeChordwiseRow
        (
            chordwisePressureTable::status s,
            scalar normalForce
        );

        //- Apply force field based on force vector, distributed uniformly
        //  over the chord strips, or its normal component following the
        //  tabulated chordwise pressure shape when that is on and valid
        void applyForceField(volVectorField& forceField) override;

        //- Get chord-averaged inflow velocity
        void calculateInflowVelocity(const volVectorField& Uin) override;


public:

    //- Runtime type information
    TypeName("actuatorSurfaceElement");


    // Static Member Functions

        //- Return the cell-loop prefilter box of a chord line: the bounding
        //  box of the segment a-b grown by projectionRadius metres in every
        //  direction. A cell outside it is farther than projectionRadius
        //  from every chord point, where the Gaussian kernel is already
        //  below exp(-ln(1000)) of its peak
        static boundBox chordPrefilterBox
        (
            const point& a,
            const point& b,
            const scalar projectionRadius
        );


        //- Sampling shift (x_c - 0.5) in chord fractions of strip fractions
        //  w (sum 1): x_c = sum_k w[k] (k + 0.5)/w.size(), 0 for the uniform
        //  split
        static scalar sampleShiftFraction(const scalarField& w);


        //- Strip forces when the normal component of force follows the
        //  fractions w (sum 1): normalForce*w[k] along the unit normal plus
        //  the rest of the force split uniformly; the last strip takes the
        //  remainder, so the strips sum to force to roundoff for any w
        static List<vector> shapedStripForces
        (
            const vector& force,
            const vector& normal,
            const scalarField& w
        );


    //- Constructor
    actuatorSurfaceElement
    (
        const word& name,
        const dictionary& dict,
        const fvMesh& mesh
    );


    //- Destructor
    virtual ~actuatorSurfaceElement();


    // Member Functions

        //- True when the chordwise pressure shape is configured
        bool chordwisePressureActive() const
        {
            return shapeTable_ != nullptr;
        }


};


// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

} // End namespace fv
} // End namespace Foam

// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

#endif

// ************************************************************************* //