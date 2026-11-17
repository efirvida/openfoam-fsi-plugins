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

#include "bladeSurfaceSource.H"
#include "actuatorLineElement.H"
#include "volFields.H"
#include "OSspecific.H"
#include "PstreamReduceOps.H"
#include "IOdictionary.H"
#include "scalarMatrices.H"

#include <chrono>

// * * * * * * * * * * * * * * * Local helpers * * * * * * * * * * * * * * * //

namespace
{

// Fallback reasons beyond the table statuses (indices continue after
// chordwisePressureTable::nStatus)
const Foam::label reasonNoTable = Foam::fv::chordwisePressureTable::nStatus;
const Foam::label reasonNoNormalLoad = reasonNoTable + 1;
const Foam::label reasonNormalSign = reasonNoTable + 2;
const Foam::label reasonSingular = reasonNoTable + 3;
const Foam::label reasonMixedTable = reasonNoTable + 4;
const Foam::label reasonKappaRange = reasonNoTable + 5;
const Foam::label nReasons = reasonNoTable + 6;


// Minimal-norm force and moment correction of a patch (class description):
// add d_i = A_i (lambda + mu x r_i) to f_i so that sum f_i gains dF and
// sum r_i x f_i gains dM, r_i = X_i - pivot. The lengths are scaled by ell
// for the conditioning. Returns false (f untouched) when the patch cannot
// carry the 6 constraints (single face, collinear faces) or the solution is
// not finite.
bool correctForceMoment
(
    const Foam::List<Foam::label>& faces,
    const Foam::List<Foam::point>& X,
    const Foam::List<Foam::scalar>& A,
    const Foam::point& pivot,
    const Foam::scalar ell,
    const Foam::vector& dF,
    const Foam::vector& dM,
    Foam::List<Foam::vector>& f
)
{
    using namespace Foam;

    scalar sumA = 0.0;
    vector S = vector::zero;
    tensor J = tensor::zero;

    forAll(faces, k)
    {
        const label i = faces[k];
        const vector r = (X[i] - pivot)/ell;
        sumA += A[i];
        S += A[i]*r;
        J += A[i]*(magSqr(r)*tensor::I - (r*r));
    }

    if (!(sumA > VSMALL))
    {
        return false;
    }

    // Central inertia: singular when the faces do not span a plane
    const vector rc = S/sumA;
    const tensor Jc = J - sumA*(magSqr(rc)*tensor::I - (rc*rc));
    const scalar trJc = tr(Jc);

    if (!(trJc > VSMALL) || !(det(Jc) > 1e-12*pow3(trJc/3.0)))
    {
        return false;
    }

    // [S]x v = S x v
    tensor Sx = tensor::zero;
    Sx.xy() = -S.z();
    Sx.xz() = S.y();
    Sx.yx() = S.z();
    Sx.yz() = -S.x();
    Sx.zx() = -S.y();
    Sx.zy() = S.x();

    scalarSquareMatrix M(6, 0.0);

    for (label a = 0; a < 3; ++a)
    {
        M(a, a) = sumA;

        for (label b = 0; b < 3; ++b)
        {
            M(a, 3 + b) = -Sx(a, b);
            M(3 + a, b) = Sx(a, b);
            M(3 + a, 3 + b) = J(a, b);
        }
    }

    List<scalar> x(6);
    x[0] = dF.x();
    x[1] = dF.y();
    x[2] = dF.z();
    x[3] = dM.x()/ell;
    x[4] = dM.y()/ell;
    x[5] = dM.z()/ell;

    LUsolve(M, x);

    for (label a = 0; a < 6; ++a)
    {
        if (!std::isfinite(x[a]))
        {
            return false;
        }
    }

    const vector lambda(x[0], x[1], x[2]);
    const vector mu(x[3], x[4], x[5]);

    forAll(faces, k)
    {
        const label i = faces[k];
        f[i] += A[i]*(lambda + (mu ^ ((X[i] - pivot)/ell)));
    }

    return true;
}

} // End anonymous namespace


// * * * * * * * * * * * * * Private Member Functions  * * * * * * * * * * * //

Foam::word Foam::fv::bladeSurfaceSource::reasonName(const label i)
{
    if (i < chordwisePressureTable::nStatus)
    {
        return chordwisePressureTable::statusName
        (
            chordwisePressureTable::status(i)
        );
    }

    if (i == reasonNoTable)
    {
        return "noTable";
    }

    if (i == reasonMixedTable)
    {
        return "mixedTable";
    }

    if (i == reasonNoNormalLoad)
    {
        return "noNormalLoad";
    }

    if (i == reasonNormalSign)
    {
        return "normalSign";
    }

    if (i == reasonKappaRange)
    {
        return "kappaRange";
    }

    return "singular";
}


void Foam::fv::bladeSurfaceSource::createOutputFiles()
{
    fileName dir;

    if (Pstream::parRun())
    {
        dir = mesh_.time().path()/"../postProcessing/bladeSurface";
    }
    else
    {
        dir = mesh_.time().path()/"postProcessing/bladeSurface";
    }

    if (not isDir(dir))
    {
        mkDir(dir);
    }

    if (writePerf_)
    {
        stationFile_ = new OFstream(dir/name_ + ".csv");

        // The per-node CSV is the source of the design's surface-moment
        // reconstruction oracle (rtol 1e-6, design section 8.1); the default
        // six significant digits cannot represent it. Per-stream precision, so
        // the element and turbine CSVs keep the delivered precision (and the
        // ALM / no-mesh ASM outputs stay byte-identical).
        stationFile_->precision(12);

        *stationFile_
            << "time,station,root_dist,area,force_x,force_y,force_z,"
            << "c_ref_n,c_ref_t,f_ref_n,f_ref_t";

        if (pressureExport_)
        {
            // Pressure export only: the quarter chord pivot, the element
            // moment about it (N m, the constraint of the exported patch)
            // and the table-used flag with the fallback reason
            *stationFile_
                << ",pivot_x,pivot_y,pivot_z,mx,my,mz,cp_used,cp_reason"
                << ",kappa,kappa_q";
        }

        *stationFile_ << endl;
    }

    // Independent of writePerf: blades that copy another blade's deformation
    // (fsi deformationFrom) silence the station CSV but still ask for nodes
    if (writeNodePerf_)
    {
        nodeFile_ = new OFstream(dir/name_ + "_nodes.csv");
        nodeFile_->precision(12);

        *nodeFile_
            << "time,node,x,y,z,nx,ny,nz,fx,fy,fz,area,station,"
            << "chord_fraction";

        if (pressureExport_)
        {
            // Exported SI face force (global frame), the carrier of the
            // pressure-weighted export
            *nodeFile_ << ",exp_fx,exp_fy,exp_fz";
        }

        *nodeFile_ << endl;
    }

    if (logDistribution_)
    {
        // Per-addSup instrumentation (D6): one row per distribute() on the
        // master rank. Counters only, so the distribution is unaffected.
        distributionFile_ = new OFstream(dir/name_ + "_distribution.csv");
        distributionFile_->precision(12);

        *distributionFile_
            << "time,nodes,candidates,mean_candidates,max_candidates,seconds"
            << endl;
    }
}


void Foam::fv::bladeSurfaceSource::writeOutput()
{
    if (Pstream::master())
    {
        if (writePerf_)
        {
            writeStationCsv();
        }

        if (writeNodePerf_)
        {
            writeNodeCsv();
        }
    }
}


void Foam::fv::bladeSurfaceSource::writeStationCsv()
{
    // Patch force on the blade, per unit density: partition of unity makes
    // the patch sum equal the element force
    List<vector> patchForce(nElements_, vector::zero);

    forAll(sampler_.nodeForces_, i)
    {
        patchForce[sampler_.patch_[i]] += sampler_.nodeForces_[i];
    }

    const scalar rhoRef = sampler_.rhoRef();
    const scalar time = mesh_.time().value();

    forAll(elements_, e)
    {
        const vector fSI = rhoRef*patchForce[e];

        // One element per station, so the element's public reference
        // quantities are the station values (the same definitions the element
        // CSV writes, D9); root_dist uses the element convention that
        // comparePhaseVI.py maps to r/R
        *stationFile_ << time
            << "," << sampler_.elementStation()[e]
            << "," << elements_[e].rootDistance()
            << "," << sampler_.patchArea()[e]
            << "," << fSI.x() << "," << fSI.y() << "," << fSI.z()
            << "," << elements_[e].normalRefCoefficient()
            << "," << elements_[e].tangentialRefCoefficient()
            << "," << elements_[e].normalRefForce()
            << "," << elements_[e].tangentialRefForce();

        if (pressureExport_)
        {
            const vector& M = elementMoment_[e];
            const point& P = elementPivot_[e];

            *stationFile_
                << "," << P.x() << "," << P.y() << "," << P.z()
                << "," << M.x() << "," << M.y() << "," << M.z()
                << "," << elementShapeUsed_[e]
                << "," << reasonName(elementReason_[e])
                << "," << elementKappa_[e]
                << "," << elementKappaQ_[e];
        }

        *stationFile_ << endl;
    }
}


void Foam::fv::bladeSurfaceSource::writeNodeCsv()
{
    // Global-frame node data: the moment() path uses the GLOBAL node data, so
    // the dump must carry the same quantities or the node CSV cannot be
    // compared against the element CSVs (which are global). The static labels
    // (station, chord_fraction) are azimuth invariant and stay as they are.
    const List<point>& X = sampler_.positionsGlobal();
    const List<vector>& n = sampler_.normalsGlobal();
    const List<vector>& F = sampler_.nodeForces_;
    const List<scalar>& A = sampler_.areas();
    const List<scalar>& s = sampler_.station();
    const List<scalar>& c = sampler_.chordFraction();
    const scalar time = mesh_.time().value();

    forAll(F, i)
    {
        *nodeFile_ << time << "," << i
            << "," << X[i].x() << "," << X[i].y() << "," << X[i].z()
            << "," << n[i].x() << "," << n[i].y() << "," << n[i].z()
            << "," << F[i].x() << "," << F[i].y() << "," << F[i].z()
            << "," << A[i]
            << "," << s[i]
            << "," << c[i];

        if (pressureExport_)
        {
            const vector& Fe = exportedForces_[i];
            *nodeFile_
                << "," << Fe.x() << "," << Fe.y() << "," << Fe.z();
        }

        *nodeFile_ << endl;
    }
}


// * * * * * * * * * * * * * * * * Constructors  * * * * * * * * * * * * * * //

Foam::fv::bladeSurfaceSource::bladeSurfaceSource
(
    const word& ownerName,
    const dictionary& dict,
    const fvMesh& mesh,
    PtrList<actuatorLineElement>& elements
)
:
    sampler_(dict, mesh, elements),
    mesh_(mesh),
    elements_(elements),
    nElements_(elements.size()),
    name_(ownerName + ".surface"),
    writePerf_(dict.lookupOrDefault("writePerf", true)),
    writeNodePerf_(dict.lookupOrDefault("writeNodePerf", false)),
    logDistribution_(dict.lookupOrDefault("logDistribution", true)),
    stationFile_(nullptr),
    nodeFile_(nullptr),
    distributionFile_(nullptr),
    lastCandidateTotal_(0),
    lastSeconds_(0.0),
    pressureExport_(false),
    cpTableA_(),
    cpTableB_(),
    cpWeightB_(),
    cpAlphaMin_(-VGREAT),
    cpAlphaMax_(VGREAT),
    cpMaxAlphaGap_(1.0),
    cpMinTotalCn_(0.1),
    cpMaxKappaRatio_(4.0),
    nu_(1.0),
    patchFaces_(),
    exportedForces_(),
    elementPivot_(),
    elementMoment_(),
    elementShapeUsed_(),
    elementReason_(),
    elementKappa_(),
    elementKappaQ_(),
    nFallback_(),
    nShape_(0)
{
    // FSI export distribution: areaUniform (default, the delivered export)
    // or pressure; only meaningful when the 'fsi' sub-dictionary exists
    const dictionary& fsiDict = dict.subOrEmptyDict("fsi");

    if (!fsiDict.empty())
    {
        const word mode =
            fsiDict.getOrDefault<word>("forceDistribution", "areaUniform");

        if (mode == "pressure")
        {
            pressureExport_ = true;
        }
        else if (mode != "areaUniform")
        {
            FatalIOErrorInFunction(fsiDict)
                << "forceDistribution '" << mode << "' of the blade surface "
                << "fsi dictionary is not one of (areaUniform pressure)"
                << exit(FatalIOError);
        }
    }

    if (pressureExport_)
    {
        auto tablePath = [&](const fileName& given)
        {
            fileName path(given);
            path.expand();

            if (not path.isAbsolute())
            {
                path = mesh_.time().globalPath()/path;
            }

            return path;
        };

        cpTableA_.setSize(nElements_, nullptr);
        cpTableB_.setSize(nElements_, nullptr);
        cpWeightB_.setSize(nElements_, 0.0);

        const bool haveSingle = fsiDict.found("cpTable");
        const bool haveTables = fsiDict.found("cpTables");
        const bool haveStations = fsiDict.found("cpStations");

        if (haveSingle and (haveTables or haveStations))
        {
            FatalIOErrorInFunction(fsiDict)
                << "forceDistribution pressure: give either cpTable or "
                << "cpTables with cpStations, not both"
                << exit(FatalIOError);
        }

        if (haveTables != haveStations)
        {
            FatalIOErrorInFunction(fsiDict)
                << "forceDistribution pressure: cpTables and cpStations "
                << "must be given together"
                << exit(FatalIOError);
        }

        if (haveSingle)
        {
            const chordwisePressureTable* table =
                &chordwisePressureTable::New
                (
                    tablePath(fsiDict.get<fileName>("cpTable"))
                );

            forAll(cpTableA_, e)
            {
                cpTableA_[e] = table;
            }
        }
        else if (haveTables)
        {
            const dictionary& tables = fsiDict.subDict("cpTables");

            const fileName stationsPath
            (
                tablePath(fsiDict.get<fileName>("cpStations"))
            );
            IFstream is(stationsPath);

            if (!is.good())
            {
                FatalIOErrorInFunction(fsiDict)
                    << "cannot read the station map " << stationsPath
                    << exit(FatalIOError);
            }

            const dictionary stations(is);
            const List<scalar> spanFrac(stations.get<List<scalar>>("spanFrac"));
            const List<word> airfoilA(stations.get<List<word>>("airfoilA"));
            const List<word> airfoilB(stations.get<List<word>>("airfoilB"));
            const List<scalar> weightB(stations.get<List<scalar>>("weightB"));

            if
            (
                spanFrac.empty()
             or airfoilA.size() != spanFrac.size()
             or airfoilB.size() != spanFrac.size()
             or weightB.size() != spanFrac.size()
            )
            {
                FatalIOErrorInFunction(fsiDict)
                    << "station map " << stationsPath << ": spanFrac, "
                    << "airfoilA, airfoilB and weightB must be lists of the "
                    << "same non-zero size"
                    << exit(FatalIOError);
            }

            // Table of an airfoil name (null: no table), read once
            HashTable<const chordwisePressureTable*> byName;
            auto tableOf = [&](const word& name) -> const chordwisePressureTable*
            {
                if (!tables.found(name, keyType::LITERAL))
                {
                    return nullptr;
                }

                if (!byName.found(name))
                {
                    byName.insert
                    (
                        name,
                        &chordwisePressureTable::New
                        (
                            tablePath(tables.get<fileName>(name, keyType::LITERAL))
                        )
                    );
                }

                return byName[name];
            };

            forAll(elements_, e)
            {
                const scalar s = elements_[e].rootDistance();

                label k = 0;
                forAll(spanFrac, i)
                {
                    if (mag(spanFrac[i] - s) < mag(spanFrac[k] - s))
                    {
                        k = i;
                    }
                }

                cpTableA_[e] = tableOf(airfoilA[k]);
                cpTableB_[e] = tableOf(airfoilB[k]);
                cpWeightB_[e] = min(max(weightB[k], 0.0), 1.0);

                Info<< "Blade surface source '" << name_ << "' element " << e
                    << " (span " << s << "): station " << k << " (span "
                    << spanFrac[k] << ") " << airfoilA[k]
                    << (cpTableA_[e] ? "" : " [no table]") << " / "
                    << airfoilB[k] << (cpTableB_[e] ? "" : " [no table]")
                    << ", weight " << cpWeightB_[e] << endl;
            }
        }

        cpAlphaMin_ = fsiDict.getOrDefault<scalar>("alphaMin", -VGREAT);
        cpAlphaMax_ = fsiDict.getOrDefault<scalar>("alphaMax", VGREAT);
        cpMaxAlphaGap_ = fsiDict.getOrDefault<scalar>("maxAlphaGap", 1.0);
        cpMinTotalCn_ = fsiDict.getOrDefault<scalar>("minTotalCn", 0.1);
        cpMaxKappaRatio_ = fsiDict.getOrDefault<scalar>("maxKappaRatio", 4.0);

        if (cpMaxAlphaGap_ <= 0.0 or cpMinTotalCn_ < 0.0)
        {
            FatalIOErrorInFunction(fsiDict)
                << "forceDistribution pressure: maxAlphaGap must be positive "
                << "and minTotalCn non-negative"
                << exit(FatalIOError);
        }

        if (!(cpMaxKappaRatio_ >= 1.0))
        {
            FatalIOErrorInFunction(fsiDict)
                << "forceDistribution pressure: maxKappaRatio must be >= 1 "
                << "(kappa/q is accepted in [1/maxKappaRatio, maxKappaRatio])"
                << exit(FatalIOError);
        }

        // Same source of nu as the element Reynolds number
        const dictionary& transportProperties =
            mesh_.lookupObject<IOdictionary>("transportProperties");
        dimensionedScalar nu;
        transportProperties.lookup("nu") >> nu;
        nu_ = nu.value();

        patchFaces_.setSize(nElements_);
        {
            List<label> count(nElements_, 0);
            forAll(sampler_.patch_, i)
            {
                ++count[sampler_.patch_[i]];
            }
            forAll(patchFaces_, e)
            {
                patchFaces_[e].setSize(count[e]);
                count[e] = 0;
            }
            forAll(sampler_.patch_, i)
            {
                const label e = sampler_.patch_[i];
                patchFaces_[e][count[e]++] = i;
            }
        }

        exportedForces_.setSize(sampler_.nNodes(), vector::zero);
        elementPivot_.setSize(nElements_, point::zero);
        elementMoment_.setSize(nElements_, vector::zero);
        elementShapeUsed_.setSize(nElements_, 0);
        elementReason_.setSize(nElements_, 0);
        elementKappa_.setSize(nElements_, 0.0);
        elementKappaQ_.setSize(nElements_, 0.0);
        nFallback_.setSize(nElements_);
        forAll(nFallback_, e)
        {
            nFallback_[e] = List<label>(nReasons, 0);
        }
    }

    if (writePerf_ or writeNodePerf_ or logDistribution_)
    {
        createOutputFiles();
    }

    Info<< "Blade surface source '" << name_ << "': "
        << sampler_.nNodes() << " nodes, " << nElements_
        << " element patches" << endl;
}


// * * * * * * * * * * * * * * * * Destructor  * * * * * * * * * * * * * * * //

Foam::fv::bladeSurfaceSource::~bladeSurfaceSource()
{
    if (pressureExport_ and Pstream::master())
    {
        List<label> byReason(nReasons, 0);
        label nFallback = 0;

        forAll(nFallback_, e)
        {
            forAll(nFallback_[e], r)
            {
                byReason[r] += nFallback_[e][r];
                nFallback += nFallback_[e][r];
            }
        }

        Info<< "Blade surface source '" << name_ << "': pressure export used "
            << nShape_ << " times, uniform fallback " << nFallback;

        if (nFallback > 0)
        {
            Info<< " (";
            bool first = true;
            forAll(byReason, r)
            {
                if (byReason[r] > 0)
                {
                    Info<< (first ? "" : ", ") << reasonName(r) << " "
                        << byReason[r];
                    first = false;
                }
            }
            Info<< ")";
        }

        Info<< endl;
    }

    delete stationFile_;
    delete nodeFile_;
    delete distributionFile_;
}


// * * * * * * * * * * * * * * * Member Functions  * * * * * * * * * * * * * //

void Foam::fv::bladeSurfaceSource::distribute
(
    volVectorField& bladeForceField,
    vector& bladeForce,
    const volScalarField* rhoPtr
)
{
    // Per-addSup wall clock (D6). Instrumentation only: the distribution
    // below is byte-identical with or without it.
    const std::chrono::steady_clock::time_point startTime =
        std::chrono::steady_clock::now();

    // Compressible overload: the element's public force() carries the density
    // at the element position (multiplyForceRho), so the element-local density
    // is needed to recover the per-unit-density share
    List<scalar> rhoElement(nElements_, 1.0);

    if (rhoPtr)
    {
        forAll(elements_, e)
        {
            scalar rhoE = VGREAT;

            const label cellI = mesh_.findCell(elements_[e].position());

            if (cellI >= 0)
            {
                rhoE = (*rhoPtr)[cellI];
            }

            reduce(rhoE, minOp<scalar>());

            if (!(rhoE < VGREAT))
            {
                FatalErrorInFunction
                    << "Blade surface element " << e << " at "
                    << elements_[e].position() << " not found in mesh" << nl
                    << exit(FatalError);
            }

            rhoElement[e] = rhoE;
        }
    }

    // Per-node share of the element force, per unit density (D4.3), and the
    // force actually distributed (node-local density in the compressible
    // overload)
    List<vector> distributed(sampler_.nNodes(), vector::zero);

    forAll(sampler_.nodeForces_, i)
    {
        const label e = sampler_.patch_[i];

        vector F = sampler_.patchAreaShare_[i]*elements_[e].force();

        if (rhoPtr)
        {
            F /= max(rhoElement[e], VSMALL);
        }

        sampler_.nodeForces_[i] = F;
        sampler_.forces_[i] = sampler_.rhoRef()*(sampler_.bodyToGlobal().T() & F);

        if (rhoPtr)
        {
            scalar rhoNode = VGREAT;

            const label cellI =
                mesh_.findCell(sampler_.positionsGlobal()[i]);

            if (cellI >= 0)
            {
                rhoNode = (*rhoPtr)[cellI];
            }

            reduce(rhoNode, minOp<scalar>());

            if (!(rhoNode < VGREAT))
            {
                FatalErrorInFunction
                    << "Blade surface sample at " << sampler_.positionsGlobal()[i]
                    << " not found in mesh" << nl << exit(FatalError);
            }

            distributed[i] = F*rhoNode;
        }
        else
        {
            distributed[i] = F;
        }
    }

    // Eq. 18 over the bins overlapping each node's support box at the node's
    // CURRENT position; the counters are the D6 instrumentation
    label localCandidates = 0;
    label localMax = 0;

    sampler_.distributeNodeForces
    (
        bladeForceField,
        distributed,
        localCandidates,
        localMax
    );

    // FSI layer: publish the per-vertex force to the registry (no-op when the
    // 'fsi' sub-dictionary is absent). The preCICE contract is newtons in the
    // global frame: 'distributed' is per unit density (m^4/s^2) in the
    // incompressible overload, so it is scaled by rhoRef; in the compressible
    // overload it already carries the node-local density (N). The flow
    // deposition above keeps using 'distributed' untouched.
    if (sampler_.fsiActive())
    {
        List<vector> exported(distributed);

        if (!rhoPtr)
        {
            forAll(exported, i)
            {
                exported[i] *= sampler_.rhoRef();
            }
        }

        if (pressureExport_)
        {
            pressureExport(exported, rhoElement, rhoPtr != nullptr);
            exportedForces_ = exported;
        }

        sampler_.writeForceField(exported);
    }

    // Distributed total. It replaces the element-loop total so the reported
    // blade force matches the applied load; in the incompressible reference
    // partition of unity makes it equal the summed element forces.
    //
    // Do NOT reduce this: the sampler's node set is replicated on every rank (a
    // rank owns only the candidate cells for those nodes), so the loop below
    // already accumulates the FULL blade force on each rank. returnReduce()
    // multiplied the reported force by the rank count -- measured 48.4x at 48
    // ranks. Only the force was affected because moment() is not reduced, which
    // is why cp stayed correct while drag came out ~50x too high.
    vector total = vector::zero;

    forAll(distributed, i)
    {
        total += distributed[i];
    }

    bladeForce = total;

    // Per-addSup instrumentation (D6, spec "Bounded distribution and
    // performance measurement"): receiving cells and wall seconds. The query
    // follows the current node positions, so the counts are per call and are
    // no longer the static construction-time list size. The reductions are
    // collective; only the master rank prints/writes.
    lastCandidateTotal_ = returnReduce(localCandidates, sumOp<label>());
    const label maxCandidates = returnReduce(localMax, maxOp<label>());
    lastSeconds_ = std::chrono::duration<scalar>
    (
        std::chrono::steady_clock::now() - startTime
    ).count();

    // refreshNodeH() cost since the previous distribution (the rotations of
    // this step), slowest rank
    const scalar refreshSearch =
        returnReduce(sampler_.refreshSearchSeconds_, maxOp<scalar>());
    const scalar refreshReduce =
        returnReduce(sampler_.refreshReduceSeconds_, maxOp<scalar>());
    sampler_.refreshSearchSeconds_ = 0.0;
    sampler_.refreshReduceSeconds_ = 0.0;

    if (logDistribution_ and Pstream::master())
    {
        const label nNodes = sampler_.nNodes();
        const scalar meanCandidates =
            nNodes ? scalar(lastCandidateTotal_)/scalar(nNodes) : 0.0;

        Info<< "Blade surface distribution '" << name_ << "': "
            << "nodes " << nNodes
            << ", candidates " << lastCandidateTotal_
            << ", mean " << meanCandidates
            << ", max " << maxCandidates
            << ", seconds " << lastSeconds_
            << ", refresh search " << refreshSearch
            << ", refresh reduce " << refreshReduce << endl;

        if (distributionFile_)
        {
            *distributionFile_ << mesh_.time().value()
                << "," << nNodes
                << "," << lastCandidateTotal_
                << "," << meanCandidates
                << "," << maxCandidates
                << "," << lastSeconds_ << endl;
        }
    }

    writeOutput();
}


void Foam::fv::bladeSurfaceSource::pressureExport
(
    List<vector>& exported,
    const List<scalar>& elementRho,
    const bool compressible
)
{
    const List<point>& X = sampler_.positionsGlobal();
    const List<vector>& n = sampler_.normalsGlobal();
    const List<scalar>& A = sampler_.areas();
    const List<scalar>& chordFraction = sampler_.chordFraction();

    forAll(elements_, e)
    {
        actuatorLineElement& el = elements_[e];
        const List<label>& faces = patchFaces_[e];

        // Element frame (current): chord line, span axis, upper-side normal.
        // The upper side is the one the positive-alpha lift points to, i.e.
        // the element planform normal (defines the sign of alpha and lift).
        // The chord fraction of a face is its frozen LE-based label of the
        // sampler (a material coordinate, unchanged by the FSI deformation);
        // the pointing of the chord line (toward the leading edge) is taken
        // from that label, not from the sign of the element chord vector.
        const scalar ell = el.chordLength();
        const vector cDir = el.chordDirection()/mag(el.chordDirection());
        const vector sDir = el.spanDirection();
        vector nE = -(cDir ^ sDir);
        nE /= mag(nE);

        const point pos = el.position();

        vector cLE = cDir;
        {
            scalar cMean = 0.0;
            scalar aSum = 0.0;
            forAll(faces, k)
            {
                cMean += A[faces[k]]*chordFraction[faces[k]];
                aSum += A[faces[k]];
            }
            cMean /= max(aSum, VSMALL);

            scalar cov = 0.0;
            forAll(faces, k)
            {
                const label i = faces[k];
                cov += A[i]*(chordFraction[i] - cMean)*((X[i] - pos) & cDir);
            }

            // The label falls toward the leading edge: cLE points there
            if (cov > 0.0)
            {
                cLE = -cDir;
            }
        }

        // Element force (N) and moment about the quarter chord pivot (N m)
        const scalar rhoScale =
            compressible ? elementRho[e] : sampler_.rhoRef();
        const vector Fe =
            compressible ? el.force() : sampler_.rhoRef()*el.force();
        const point pivot = pos + cLE*((el.chordMount() - 0.25)*ell);
        const vector Me =
            ((pos - pivot) ^ Fe)
          + 0.5*sqr(ell)*el.spanLength()*el.momentCoefficient()
           *magSqr(el.relativeVelocity())*rhoScale*sDir;

        elementPivot_[e] = pivot;
        elementMoment_[e] = Me;

        // Pressure raw force, or the reason it cannot be used
        label reason = chordwisePressureTable::OK;
        List<vector> fp(faces.size(), vector::zero);
        scalar kappa = 0.0;
        scalar kappaQ = 0.0;

        chordwisePressureTable::sideProfile profile;

        const scalar wB = cpWeightB_[e];
        const chordwisePressureTable* tableA = (wB < 1.0) ? cpTableA_[e] : nullptr;
        const chordwisePressureTable* tableB = (wB > 0.0) ? cpTableB_[e] : nullptr;
        const label nNeeded = (wB < 1.0 ? 1 : 0) + (wB > 0.0 ? 1 : 0);
        const label nPresent = (tableA ? 1 : 0) + (tableB ? 1 : 0);

        chordwisePressureTable::sideProfile profileB;

        if (nPresent == 0)
        {
            reason = reasonNoTable;
        }
        else if (nPresent < nNeeded)
        {
            reason = reasonMixedTable;
        }
        else
        {
            const scalar Re =
                mag(el.relativeVelocity())*ell/max(nu_, VSMALL);

            if (tableA)
            {
                reason = tableA->sideProfileAt
                (
                    el.angleOfAttack(),
                    Re,
                    cpAlphaMin_,
                    cpAlphaMax_,
                    cpMaxAlphaGap_,
                    cpMinTotalCn_,
                    profile
                );
            }

            if (tableB and reason == chordwisePressureTable::OK)
            {
                reason = tableB->sideProfileAt
                (
                    el.angleOfAttack(),
                    Re,
                    cpAlphaMin_,
                    cpAlphaMax_,
                    cpMaxAlphaGap_,
                    cpMinTotalCn_,
                    profileB
                );
            }
        }

        if (reason == chordwisePressureTable::OK)
        {
            scalar sumNormal = 0.0;
            scalar sumMag = 0.0;

            forAll(faces, k)
            {
                const label i = faces[k];
                const scalar xc = chordFraction[i];

                // Side: by the face normal against the upper-side normal,
                // by the position about the chord line when the normal lies
                // in the section (leading/trailing edge, caps)
                const scalar ns = n[i] & nE;
                const bool upper =
                    (mag(ns) > 0.1) ? (ns > 0) : (((X[i] - pos) & nE) >= 0);

                scalar cp = 0.0;

                if (tableA)
                {
                    cp += (1.0 - wB)
                       *(upper ? profile.cpUpper(xc) : profile.cpLower(xc));
                }

                if (tableB)
                {
                    cp += wB
                       *(upper ? profileB.cpUpper(xc) : profileB.cpLower(xc));
                }

                // Dynamic pressure and kappa are common factors
                fp[k] = -cp*A[i]*n[i];
                sumNormal += fp[k] & nE;
                sumMag += mag(fp[k]);
            }

            const scalar normalE = Fe & nE;

            if (mag(sumNormal) < 1e-8*max(sumMag, VSMALL))
            {
                reason = reasonNoNormalLoad;
            }
            else
            {
                kappa = normalE/sumNormal;

                // kappa/q = element normal force over the normal force the
                // table implies at unit dynamic pressure, ~ cn_polar/cn_table
                const scalar q =
                    0.5*rhoScale*magSqr(el.relativeVelocity());
                kappaQ = (q > VSMALL) ? kappa/q : 0.0;

                if (!(kappa > 0.0))
                {
                    reason = reasonNormalSign;
                }
                else if
                (
                    q > VSMALL
                 and (
                        kappaQ > cpMaxKappaRatio_
                     or kappaQ < 1.0/cpMaxKappaRatio_
                    )
                )
                {
                    // Pole of kappa = normalE/sumNormal: sumNormal crosses
                    // zero, the table loads cancel in the normal direction
                    reason = reasonKappaRange;
                }
            }
        }

        // Raw split: kappa-scaled pressure plus the remainder of the element
        // force by area (the tangential share), or the area split
        scalar sumArea = 0.0;
        forAll(faces, k)
        {
            sumArea += A[faces[k]];
        }

        vector sumRaw = vector::zero;

        if (reason == chordwisePressureTable::OK)
        {
            forAll(faces, k)
            {
                sumRaw += kappa*fp[k];
            }
        }

        const vector tangential = (reason == chordwisePressureTable::OK) ? (Fe - sumRaw) : Fe;

        forAll(faces, k)
        {
            const label i = faces[k];
            exported[i] = tangential*(A[i]/sumArea);

            if (reason == chordwisePressureTable::OK)
            {
                exported[i] += kappa*fp[k];
            }
        }

        // Correction to the element force and moment about the pivot
        vector F = vector::zero;
        vector M = vector::zero;
        forAll(faces, k)
        {
            const label i = faces[k];
            F += exported[i];
            M += (X[i] - pivot) ^ exported[i];
        }

        if
        (
            !correctForceMoment
            (
                faces, X, A, pivot, ell, Fe - F, Me - M, exported
            )
        )
        {
            // Patch cannot carry the constraints: the plain area split of
            // the element force (the delivered export of this patch)
            reason = reasonSingular;

            forAll(faces, k)
            {
                const label i = faces[k];
                exported[i] = Fe*(A[i]/sumArea);
            }
        }

        elementReason_[e] = reason;
        elementKappa_[e] = kappa;
        elementKappaQ_[e] = kappaQ;
        elementShapeUsed_[e] = (reason == chordwisePressureTable::OK) ? 1 : 0;

        if (reason == chordwisePressureTable::OK)
        {
            ++nShape_;
        }
        else
        {
            if (nFallback_[e][reason] == 0)
            {
                Info<< "Blade surface source '" << name_ << "' element " << e
                    << ": pressure export not used (" << reasonName(reason)
                    << ", alpha " << el.angleOfAttack()
                    << " deg), area split corrected to the element force and "
                    << "moment" << endl;
            }

            ++nFallback_[e][reason];
        }
    }
}


Foam::vector Foam::fv::bladeSurfaceSource::moment(const point& p) const
{
    vector m = vector::zero;
    const List<point>& X = sampler_.positionsGlobal();

    forAll(X, i)
    {
        m += (X[i] - p) ^ sampler_.nodeForces_[i];
    }

    return m;
}


// ************************************************************************* //
