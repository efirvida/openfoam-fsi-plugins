**Rotor-level results of the retained L2 runs (plateau = last 2 complete revolutions; C_Q from the module 'ct' column, C_T from 'cd'; P, T, Q from the coefficients with rho = 1.225, V = 10.659)**

| run | model | tip/root treatment | revs retained | plateau revs | cp | C_T | C_Q | P [MW] | T [MN] | Q [MN m] | drift [%/rev] | cp asymptote (Aitken) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M3 snappy L2 (dt arm) | ALM | Glauert tip + Glauert root | 1-20 | 19-20 | 0.5365 | 0.7708 | 0.06019 | 18.21 | 2.454 | 23.13 | -0.084 | 0.5344 |
| L2 Glauert, current library | ALM | Glauert tip + Glauert root | 21-23 | 22-23 | 0.5461 | 0.7853 | 0.06127 | 18.53 | 2.500 | 23.54 | +0.686 | n/a |
| L2 D&S continuation | ALM | D&S tip + Glauert root | 21-23 | 22-23 | 0.5666 | 0.8246 | 0.06357 | 19.23 | 2.625 | 24.42 | -0.595 | 0.5635 |
| L2 Glauert + Du-Selig RA | ALM | Glauert tip + Glauert root | 1-20 | 19-20 | 0.5405 | 0.7773 | 0.06064 | 18.34 | 2.475 | 23.30 | -0.086 | 0.5383 |
| L2 ASM, Glauert | ASM | Glauert tip + Glauert root | 1-20 | 19-20 | 0.5743 | 0.7877 | 0.06443 | 19.49 | 2.508 | 24.75 | -0.092 | 0.5722 |
| L2 ASM, D&S (pre-fix library) | ASM | D&S tip + Glauert root | 1-23 | 22-23 | 0.6187 | 0.8491 | 0.06941 | 20.99 | 2.703 | 26.67 | -0.064 | 0.6164 |
| ALM, D&S + Glauert root (20 rev) | ALM | D&S tip + Glauert root | 1-20 | 19-20 | 0.5637 | 0.8234 | 0.06324 | 19.13 | 2.621 | 24.30 | -0.092 | 0.5613 |
| ASM, D&S + Glauert root (20 rev) | ASM | D&S tip + Glauert root | 1-20 | 19-20 | 0.6066 | 0.8443 | 0.06806 | 20.58 | 2.688 | 26.15 | -0.101 | 0.6041 |
| L2 D&S nacelle off | ALM | D&S tip + Glauert root | 24-26 | 25-26 | 0.5629 | 0.8225 | 0.06316 | 19.10 | 2.619 | 24.26 | -0.143 | 0.5611 |
| L2 D&S nacelle on | ALM | D&S tip + Glauert root | 24-26 | 25-26 | 0.5644 | 0.8234 | 0.06333 | 19.15 | 2.622 | 24.33 | -0.180 | n/a |
