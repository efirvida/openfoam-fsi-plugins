**Reference values with their provenance and the intervals they span (coefficients as reported by the code, re-derived from the OpenFAST shaft torque and thrust, or integrated from the OLAF blade forces); the OpenFAST BEM run is at another operating point and is not used in an interval**

| quantity | reference | provenance | value | operating point | used in interval |
|---|---|---|---|---|---|
| C_P | WISDEM (published) | reported | 0.4618 | same as CFD | yes |
| C_P | WISDEM (published) | from shaft loads | 0.4619 | same as CFD | yes |
| C_P | CCBlade BEM | reported | 0.4910 | same as CFD | yes |
| C_P | OpenFAST BEM (10.59 m/s / 7.56 rpm) | reported | 0.4816 | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| C_P | OpenFAST BEM (10.59 m/s / 7.56 rpm) | from shaft loads | 0.4642 | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| C_P | OLAF, force-integrated | force-integrated | 0.5063 | same as CFD | yes |
| C_P | OLAF (free vortex wake) | reported | 0.5312 | same as CFD | yes |
| C_P | OLAF (free vortex wake) | from shaft loads | 0.5165 | same as CFD | yes |
| C_P | interval: OLAF | min: OLAF, force-integrated, force-integrated; max: OLAF (free vortex wake), reported | 0.5063 to 0.5312 | same as CFD |  |
| C_P | interval: all codes at the CFD point | min: WISDEM (published), reported; max: OLAF (free vortex wake), reported | 0.4618 to 0.5312 | same as CFD |  |
| C_T | WISDEM (published) | reported | 0.7718 | same as CFD | yes |
| C_T | WISDEM (published) | from shaft loads | 0.7718 | same as CFD | yes |
| C_T | CCBlade BEM | reported | 0.7934 | same as CFD | yes |
| C_T | OpenFAST BEM (10.59 m/s / 7.56 rpm) | reported | 0.8026 | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| C_T | OpenFAST BEM (10.59 m/s / 7.56 rpm) | from shaft loads | 0.8745 | 10.59 m/s / 7.56 rpm (not the CFD point) | no |
| C_T | OLAF, force-integrated | force-integrated | 0.8135 | same as CFD | yes |
| C_T | OLAF (free vortex wake) | reported | 0.8288 | same as CFD | yes |
| C_T | OLAF (free vortex wake) | from shaft loads | 0.9008 | same as CFD | yes |
| C_T | interval: OLAF | min: OLAF, force-integrated, force-integrated; max: OLAF (free vortex wake), from shaft loads | 0.8135 to 0.9008 | same as CFD |  |
| C_T | interval: all codes at the CFD point | min: WISDEM (published), from shaft loads; max: OLAF (free vortex wake), from shaft loads | 0.7718 to 0.9008 | same as CFD |  |
