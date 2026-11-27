**Closure of the references: for each code at the CFD operating point, the coefficient it reports, the one re-derived from its own rotor (OpenFAST) or shaft (ElastoDyn) loads over 0.5 rho pi R^2 V^n, and the one integrated from the OLAF blade-node forces (twist and pitch from the blade table, no precone or tilt); gaps in percent. For the 3.4 and 22 MW rotors the force-integrated value is a check and does not enter the reference intervals of the rotor-level and references tables (for the 15 MW rotor it does, as before); n/a = the inputs are not available**

| turbine | code | quantity | reported | from loads | force-integrated | loads vs reported [%] | force-integrated vs reported [%] | force-integrated vs loads [%] |
|---|---|---|---|---|---|---|---|---|
| IEA 3.4 MW | OLAF (free vortex wake) | C_P | 0.5159 | 0.5071 | 0.5071 | -1.71 | -1.70 | +0.01 |
| IEA 3.4 MW | OLAF (free vortex wake) | C_T | 0.8481 | 0.8363 | 0.8345 | -1.39 | -1.61 | -0.22 |
| IEA 3.4 MW | OpenFAST BEM | C_P | 0.4908 | 0.4824 | n/a | -1.70 | n/a | n/a |
| IEA 3.4 MW | OpenFAST BEM | C_T | 0.8235 | 0.8121 | n/a | -1.38 | n/a | n/a |
| IEA 15 MW | WISDEM (published) | C_P | 0.4618 | 0.4619 | n/a | +0.02 | n/a | n/a |
| IEA 15 MW | WISDEM (published) | C_T | 0.7718 | 0.7718 | n/a | -0.01 | n/a | n/a |
| IEA 15 MW | OLAF (free vortex wake) | C_P | 0.5312 | 0.5165 | 0.5063 | -2.77 | -4.69 | -1.97 |
| IEA 15 MW | OLAF (free vortex wake) | C_T | 0.8288 | 0.9008 | 0.8135 | +8.69 | -1.85 | -9.69 |
| IEA 22 MW | OLAF (free vortex wake) | C_P | 0.4639 | 0.4560 | 0.4521 | -1.69 | -2.54 | -0.86 |
| IEA 22 MW | OLAF (free vortex wake) | C_T | 0.6629 | 0.6529 | 0.6499 | -1.52 | -1.97 | -0.45 |
| IEA 22 MW | OpenFAST BEM | C_P | 0.4602 | 0.4524 | n/a | -1.69 | n/a | n/a |
| IEA 22 MW | OpenFAST BEM | C_T | 0.6516 | 0.6417 | n/a | -1.52 | n/a | n/a |
