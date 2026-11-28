| item | value | source |
|---|---|---|
| background mesh cells (coarse, D/32) | 6,674,304 | mesh-coarse/log.checkMesh |
| mesh type and quality | hexahedral blockMesh; max aspect ratio 9.26; max non-orthogonality 0 | mesh-coarse/log.checkMesh |
| domain extent [D] | x -5.0..15.0, y -4.0..4.0, z about the hub -2.5..2.5 | system/blockMeshDict, system/fvOptions (origin) |
| time step deltaT [s] | 0.001 | system/controlDict |
| adjustTimeStep | off | system/controlDict |
| rotor speed [rpm] | 71.87 | tipSpeedRatio * U / R |
| steps per revolution | 835 | period / deltaT |
| blade-tip travel per step [m] | 0.0378 | Omega R deltaT |
| end time [s] / revolutions | 16.697 / 20.00 | controlDict endTime / period |
| averaging window [revolutions] | 12..20 (8 revolutions) | metrics.json of the comparison outputs |
| turbulence model | kOmegaSST (RAS) | constant/turbulenceProperties |
| boundary conditions U, k, omega, nut | inlet fixedValue; outlet inletOutlet; bottom, top, sideMinus, sidePlus symmetryPlane | 0/U, 0/k, 0/omega, 0/nut |
| boundary conditions p | inlet zeroGradient; outlet fixedValue; bottom, top, sideMinus, sidePlus symmetryPlane | 0/p |
| tunnel walls and ground | not represented: all lateral boundaries are symmetryPlane | 0/U |
| inlet k [m2/s2] / omega [1/s] | 0.0018375 / 0.11115868 | 0/k, 0/omega |
| inlet turbulence intensity [%] (derived) | 0.50 | I = sqrt(2k/3) / U |
| inlet turbulence length scale [m] (derived) | 0.70 | L = sqrt(k) / (C_mu^(1/4) omega), C_mu = 0.09 |
| time scheme | backward | system/fvSchemes |
| convection U | bounded Gauss linearUpwind grad(U) | system/fvSchemes |
| convection k, omega | bounded Gauss upwind | system/fvSchemes |
| pressure solver | GAMG, tolerance 1e-7, relTol 0.05 (final pass 1e-8, relTol 0) | system/fvSolution |
| U, k, omega solver | smoothSolver symGaussSeidel, tolerance 1e-7, relTol 0.05 | system/fvSolution |
| PIMPLE loop | nOuterCorrectors 1, nCorrectors 2, nNonOrthogonalCorrectors 0, momentumPredictor yes | system/fvSolution |
| equation relaxation | U 0.9, k 0.7, omega 0.7 | system/fvSolution |
| domain | long | run.json |
| mesh | coarse | run.json |
| solver | urans | run.json |
| MPI ranks | 84 | run.json |
| blade_dz [m] | 0.05 | run.json |
| pitch reference | tip | run.json |
| nacelle | off | run.json |
| OpenFOAM | v2506 | run.json |
| model | alm | run.json |
| tower model | none | system/fvOptions |
| elements per blade | 84 | system/fvOptions |
| hub radius [m] | 0.5083 | system/fvOptions |
| tip-speed ratio (S 7 m/s) | 5.407 | system/fvOptions |
| dynamic stall | off | system/fvOptions |
| rotational augmentation | off | system/fvOptions |
| tip correction | DagSorensen (on) | system/fvOptions |
| near-tip correction | TrigauxVirtualCamber (on) | system/fvOptions |
| Glauert tip / root factor | tip off, root on | system/fvOptions |
| polar Reynolds-number rescaling | drag rescaled from the declared Re 1e6; lift Re exponent 0 (lift not rescaled) | system/fvOptions (profileData::updateRe) |
| projection width eps | 2 cbrt(V) meshFactor with meshFactor 1 (eps = 2 h) | system/fvOptions (GaussianCoeffs), calcProjectionEpsilon |
