**Mesh screening at a common 4-revolution horizon (screening, not a convergence study: transient revolutions, mixed mesh topology, an earlier library; h = dt Omega R / 0.95, dt = median step of the run)**

| mesh | cells | h [m] | dt [s] | steps/rev | C_P rev 1 | C_P rev 2 | C_P rev 3 | C_P rev 4 | C_Q rev 4 | C_T rev 4 | drift δ_4 [%/rev] |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mesh M0 (uniform D/32) | 2,363,760 | 7.500 | 0.07500 | 106 | 0.7582 | 0.6554 | 0.6192 | 0.6005 | 0.06738 | 0.7965 | -3.02 |
| mesh M1 (uniform D/48) | 6,508,528 | 4.980 | 0.04980 | 160 | 0.7391 | 0.6373 | 0.6031 | 0.5850 | 0.06563 | 0.7922 | -3.00 |
| mesh M2 (uniform D/64) | 13,284,230 | 3.750 | 0.03750 | 213 | 0.7312 | 0.6310 | 0.5973 | 0.5795 | 0.06501 | 0.7909 | -2.99 |
| mesh M3 (snappy refinement) | 3,449,054 | 1.870 | 0.01870 | 427 | 0.7216 | 0.6288 | 0.5955 | 0.5778 | 0.06482 | 0.7919 | -2.98 |
