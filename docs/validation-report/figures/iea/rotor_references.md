**Rotor-level numerical references (coefficients as reported; 'from shaft loads' = ElastoDyn RotTorq/RotThrust over 0.5 rho A V^n, R = 120.67532 m; the CFD operating point is 10.659 m/s, 7.518 rpm)**

| reference | V [m/s] | rpm | C_P | C_T | C_P from shaft torque | C_T from shaft thrust | operating point |
|---|---|---|---|---|---|---|---|
| WISDEM (published) | 10.659 | 7.518 | 0.4618 | 0.7718 | 0.4619 | 0.7718 | same as CFD |
| OpenFAST BEM (10.59 m/s / 7.56 rpm) | 10.590 | 7.560 | 0.4816 | 0.8026 | 0.4642 | 0.8745 | different (10.59 m/s, 7.56 rpm) |
| CCBlade BEM | 10.659 | 7.518 | 0.4910 | 0.7934 | n/a | n/a | same as CFD |
| OLAF (free vortex wake) | 10.659 | 7.518 | 0.5312 | 0.8288 | 0.5165 | 0.9008 | same as CFD |
| OLAF, force-integrated | 10.659 | 7.518 | 0.5063 | 0.8135 | n/a | n/a | same as CFD |
