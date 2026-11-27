**Sensitivity and uncertainty budget against the +-10 % criterion (magnitudes in percentage points of the power error for Phase VI and in percent of C_P for the IEA rotors)**

| scope | group | source of variation | magnitude | unit | fraction of 10 % | basis |
|---|---|---|---|---|---|---|
| Phase VI | numerical | averaging window inside the production runs (earlier / later window) | 0.09 | pp | 0.01 | largest change of the power error between the production window and the two shifted windows |
| Phase VI | numerical | window of the earlier matrix (revolutions 4 to 12) against the production window | 1.61 | pp | 0.16 | largest shift of the power error over the 12 compared cases; includes the start-up transient |
| Phase VI | numerical | mesh refinement | n/a | pp | n/a | not assessed: the production definition has one mesh |
| Phase VI | numerical | time step | n/a | pp | n/a | not assessed: the production definition has one time step |
| Phase VI | numerical | projection width epsilon/h from 1 to 8 (earlier definition, 4 revolutions, unconverged) | 7.53 | pp | 0.75 | change of the ASM power error across the width study; the width is the mesh-imposed one, so this is a numerical term |
| Phase VI | modelling | near-tip correction F_Cl on / off, attached flow | 3.95 | pp | 0.40 | largest change of the power error (revolutions 4 to 12 and the production window at S5) |
| Phase VI | modelling | ASM instead of ALM | 0.42 | pp | 0.04 | largest power-error difference over the 16 pairs |
| Phase VI | experimental | repeatability of the 30-s records (attached, power) | 1.63 | % | 0.16 | largest file-to-file standard deviation |
| Phase VI | experimental | tunnel blockage bound (attached, power) | 7.74 | % | 0.77 | AeroDyn-BEM sensitivity of power to the inflow, or the U^3 bound without it; the largest speed |
| Phase VI | experimental | difference between sequences S and H (power) | 4.96 | % | 0.50 | largest |S - H| / mean; a second, non-independent proxy |
| IEA | numerical | window of the 2-revolution mean and Aitken asymptote (nine runs) | 0.46 | % | 0.05 | largest deviation of a window mean or of the asymptote from the reported mean |
| IEA | numerical | mesh screening, finest pair (revolution 4) | 0.29 | % | 0.03 | change of C_P from the second finest to the finest mesh; the four meshes are not one family |
| IEA | numerical | time step halved (one pair, one mesh) | 0.35 | % | 0.04 | direct change of C_P |
| IEA | modelling | Dag-Sorensen tip against Glauert tip (ALM, 20 revolutions) | 5.07 | % | 0.51 | change of C_P, same mesh and time step |
| IEA | modelling | near-tip correction F_Cl on / off (15 MW, ring sampling) | 0.20 | % | 0.02 | change of C_P |
| IEA | modelling | point sampling instead of ring sampling (ALM) | 11.73 | % | 1.17 | change of C_P; 7.4 to 11.7 % over the three rotors |
| IEA | modelling | ASM over ALM, ring sampling | 7.60 | % | 0.76 | largest change of C_P over the three rotors |
| IEA | modelling | ASM against ALM, point sampling | 3.98 | % | 0.40 | largest change of C_P over the three rotors |
| IEA | modelling | rotational augmentation on (15 MW, Glauert tip) | 0.74 | % | 0.07 | change of C_P |
| IEA | reference | code-to-code spread of the references (OLAF, CCBlade, WISDEM) | 15.03 | % | 1.50 | largest highest-to-lowest C_P spread over the three rotors |
| IEA | reference | width of the OLAF interval (reported, loads, force-integrated) | 4.92 | % | 0.49 | largest interval width over the three rotors |
