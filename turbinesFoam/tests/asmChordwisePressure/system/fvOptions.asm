/*--------------------------------*- C++ -*----------------------------------*\
| =========                 |                                                 |
| \\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox           |
|  \\    /   O peration     | Version:  v2506                                 |
|   \\  /    A nd           | Website:  www.openfoam.com                      |
|    \\/     M anipulation  |                                                 |
\*---------------------------------------------------------------------------*/
FoamFile
{
    version     2.0;
    format      ascii;
    class       dictionary;
    object      fvOptions;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

// Minimal one-blade axial-flow rotor with actuator surface elements for the
// chordwise pressure shape test (tests/test_asm_chordwise_pressure.py). Six
// elements span r = 0.05 m to r = 0.45 m of a 0.45 m rotor, chord 0.04 m, zero
// twist, TSR 5; the flow angle falls from the root to the tip, so some
// elements are inside the table validity range (shape used) and the others
// fall back to the uniform split. `fvOptions.asm` carries the chordwisePressure
// block (table system/S809_Re1M_cp.foam, copied from data/airfoil-cp by the test); `fvOptions.off` is the
// same without it (default, byte-identical to the uniform split).

turbine
{
    type            axialFlowTurbineALSource;
    active          on;

    axialFlowTurbineALSourceCoeffs
    {
        fieldNames          (U);
        selectionMode       cellSet;
        cellSet             turbine;
        origin              (0 0 0);
        axis                (-1 0 0);
        verticalDirection   (0 0 1);
        freeStreamVelocity  (10 0 0);
        tipSpeedRatio       5.0;
        rotorRadius         0.45;

        dynamicStall
        {
            active          off;
            dynamicStallModel LeishmanBeddoes;
        }

        endEffects
        {
            active          off;
            endEffectsModel Glauert;
        }

        blades
        {
            blade1
            {
                writePerf           true;
                writeElementPerf    true;
                elementType         actuatorSurfaceElement;
                nChordwise          5;
                nElements           6;
                elementProfiles     (S809 S809 S809 S809 S809 S809);
                elementData
                (
                    (0.0  0.05  0.0  0.04  0.25  0.0)
                    (0.0  0.45  0.0  0.04  0.25  0.0)
                );
            }
        }

        profileData
        {
            S809
            {
                data (#include "S809.dat");
                chordwisePressure
                {
                    active on;
                    table "system/S809_Re1M_cp.foam";
                }
            }
        }
    }
}

// ************************************************************************* //
