**Numerical reference values of the three rotors with their provenance: 'reported' = the code's own coefficient (AeroDyn RtAeroCp / RtAeroCt, or the published CCBlade and WISDEM values), 'from rotor loads' = OpenFAST rotor power and thrust over 0.5 rho pi R^2 V^n (3.4 and 22 MW), 'from shaft loads' = ElastoDyn torque and thrust over the same normalisation (15 MW), 'force-integrated' = the OLAF blade forces integrated; only values at the CFD operating point enter the intervals**

| turbine | reference | provenance | V [m/s] | rpm | C_P | C_T | class | operating point | used in interval |
|---|---|---|---|---|---|---|---|---|---|
| IEA 3.4 MW | OLAF (free vortex wake) | reported | 9.813 | 11.558 | 0.5159 | 0.8481 | OLAF | same as CFD | yes |
| IEA 3.4 MW | OLAF (free vortex wake) | from rotor loads | 9.813 | 11.558 | 0.5071 | 0.8363 | OLAF | same as CFD | yes |
| IEA 3.4 MW | OLAF, force-integrated | force-integrated | 9.813 | 11.558 | 0.5071 | 0.8345 | OLAF | same as CFD | yes |
| IEA 3.4 MW | OpenFAST BEM | reported | 9.813 | 11.558 | 0.4908 | 0.8235 | BEM-class | same as CFD | yes |
| IEA 3.4 MW | OpenFAST BEM | from rotor loads | 9.813 | 11.558 | 0.4824 | 0.8121 | BEM-class | same as CFD | yes |
| IEA 3.4 MW | CCBlade BEM | published (its own area) | 9.813 | 11.558 | 0.4716 | 0.8068 | BEM-class | same as CFD | yes |
| IEA 3.4 MW | CCBlade BEM | on pi R^2 | 9.813 | 11.558 | 0.4697 | 0.8036 | BEM-class | same as CFD | yes |
| IEA 15 MW | WISDEM (published) | reported | 10.659 | 7.518 | 0.4618 | 0.7718 | BEM-class | same as CFD | yes |
| IEA 15 MW | WISDEM (published) | from shaft loads | 10.659 | 7.518 | 0.4619 | 0.7718 | BEM-class | same as CFD | yes |
| IEA 15 MW | CCBlade BEM | reported | 10.659 | 7.518 | 0.4910 | 0.7934 | BEM-class | same as CFD | yes |
| IEA 15 MW | OpenFAST BEM (10.59 m/s / 7.56 rpm) | reported | 10.590 | 7.560 | 0.4816 | 0.8026 | BEM-class | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| IEA 15 MW | OpenFAST BEM (10.59 m/s / 7.56 rpm) | from shaft loads | 10.590 | 7.560 | 0.4642 | 0.8745 | BEM-class | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| IEA 15 MW | OLAF, force-integrated | force-integrated | 10.659 | 7.518 | 0.5063 | 0.8135 | OLAF | same as CFD | yes |
| IEA 15 MW | OLAF (free vortex wake) | reported | 10.659 | 7.518 | 0.5312 | 0.8288 | OLAF | same as CFD | yes |
| IEA 15 MW | OLAF (free vortex wake) | from shaft loads | 10.659 | 7.518 | 0.5165 | 0.9008 | OLAF | same as CFD | yes |
| IEA 22 MW | OLAF (free vortex wake) | reported | 11.135 | 6.854 | 0.4639 | 0.6629 | OLAF | same as CFD | yes |
| IEA 22 MW | OLAF (free vortex wake) | from rotor loads | 11.135 | 6.854 | 0.4560 | 0.6529 | OLAF | same as CFD | yes |
| IEA 22 MW | OLAF, force-integrated | force-integrated | 11.135 | 6.854 | 0.4521 | 0.6499 | OLAF | same as CFD | yes |
| IEA 22 MW | OpenFAST BEM | reported | 11.135 | 6.854 | 0.4602 | 0.6516 | BEM-class | same as CFD | yes |
| IEA 22 MW | OpenFAST BEM | from rotor loads | 11.135 | 6.854 | 0.4524 | 0.6417 | BEM-class | same as CFD | yes |
