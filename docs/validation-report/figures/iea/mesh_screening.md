**Mesh screening at revolution 4 (screening, not a convergence study: the run is still relaxing, the meshes are not one family, dt follows h)**

| mesh | cells | h [m] | dt [s] | steps/rev | C_P rev 4 | drift δ_4 [%/rev] |
|---|---|---|---|---|---|---|
| mesh M0 (uniform D/32) | 2,363,760 | 7.500 | 0.07500 | 106 | 0.6005 | -3.02 |
| mesh M1 (uniform D/48) | 6,508,528 | 4.980 | 0.04980 | 160 | 0.5850 | -3.00 |
| mesh M2 (uniform D/64) | 13,284,230 | 3.750 | 0.03750 | 213 | 0.5795 | -2.99 |
| mesh M3 (snappy refinement) | 3,449,054 | 1.870 | 0.01870 | 427 | 0.5778 | -2.98 |
