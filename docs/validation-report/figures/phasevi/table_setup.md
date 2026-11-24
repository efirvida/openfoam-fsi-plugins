| item | value |
|---|---|
| background mesh cells (coarse, D/32) | 6,674,304 |
| mesh type and quality | hexahedral blockMesh; max aspect ratio 9.26; max non-orthogonality 0 |
| domain extent [D] | x -5.0..15.0, y -4.0..4.0, z about the hub -2.5..2.5 |
| time step deltaT [s] | 0.001 |
| adjustTimeStep | off |
| rotor speed [rpm] | 71.87 |
| steps per revolution | 835 |
| blade-tip travel per step [m] | 0.0378 |
| end time [s] / revolutions | 16.697 / 20.00 |
| averaging window [revolutions] | 12..20 (8 revolutions) |
| turbulence model | kOmegaSST (RAS) |
| boundary conditions U, k, omega, nut | inlet fixedValue; outlet inletOutlet; bottom, top, sideMinus, sidePlus symmetryPlane |
| boundary conditions p | inlet zeroGradient; outlet fixedValue; bottom, top, sideMinus, sidePlus symmetryPlane |
| tunnel walls and ground | not represented: all lateral boundaries are symmetryPlane |
| inlet k [m2/s2] / omega [1/s] | 0.0018375 / 0.11115868 |
| inlet turbulence intensity [%] (derived) | 0.50 |
| inlet turbulence length scale [m] (derived) | 0.70 |
| time scheme | backward |
| convection U | bounded Gauss linearUpwind grad(U) |
| convection k, omega | bounded Gauss upwind |
| pressure solver | GAMG, tolerance 1e-7, relTol 0.05 (final pass 1e-8, relTol 0) |
| U, k, omega solver | smoothSolver symGaussSeidel, tolerance 1e-7, relTol 0.05 |
| PIMPLE loop | nOuterCorrectors 1, nCorrectors 2, nNonOrthogonalCorrectors 0, momentumPredictor yes |
| equation relaxation | U 0.9, k 0.7, omega 0.7 |
| blade_dz [m] | 0.05 |
| pitch reference | tip |
| nacelle | off |
| OpenFOAM | v2506 |
| tower model | none |
| elements per blade | 84 |
| hub radius [m] | 0.5083 |
| tip-speed ratio (S 7 m/s) | 5.407 |
| dynamic stall | off |
| rotational augmentation | off |
| tip correction | DagSorensen (on) |
| near-tip correction | TrigauxVirtualCamber (on) |
| Glauert tip / root factor | tip off, root on |
| polar Reynolds-number rescaling | drag rescaled from the declared Re 1e6; lift Re exponent 0 (lift not rescaled) |
| projection width eps | 2 cbrt(V) meshFactor with meshFactor 1 (eps = 2 h) |
