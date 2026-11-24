| item | value | source |
|---|---|---|
| time step deltaT [s] | 0.001 | system/controlDict |
| adjustTimeStep | off | system/controlDict |
| rotor speed [rpm] | 71.87 | tipSpeedRatio * U / R |
| steps per revolution | 835 | period / deltaT |
| blade-tip travel per step [m] | 0.0378 | Omega R deltaT |
| end time [s] / revolutions | 16.697 / 20.00 | controlDict endTime / period |
| background mesh cells (coarse, D/32) | 6,674,304 | mesh-coarse/log.checkMesh |
| domain | long | run.json |
| mesh | coarse | run.json |
| solver | urans | run.json |
| MPI ranks | 84 | run.json |
| blade_dz [m] | 0.05 | run.json |
| pitch reference | tip | run.json |
| nacelle | off | run.json |
| OpenFOAM | v2506 | run.json |
| model | alm | run.json |
| elements per blade | 84 | system/fvOptions |
| hub radius [m] | 0.5083 | system/fvOptions |
| tip-speed ratio (S 7 m/s) | 5.407 | system/fvOptions |
| dynamic stall | off | system/fvOptions |
| rotational augmentation | off | system/fvOptions |
| tip correction | DagSorensen (on) | system/fvOptions |
| near-tip correction | TrigauxVirtualCamber (on) | system/fvOptions |
| Glauert tip / root factor | tip off, root on | system/fvOptions |
