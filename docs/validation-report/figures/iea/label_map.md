**Run labels of the report and the run directories they stand for (only runs found on disk); library = version of the turbinesFoam library the run was made with**

| label | model | run directory | data root | tip/root as rendered | library | revs complete | note |
|---|---|---|---|---|---|---|---|
| mesh M0 (uniform D/32) | ALM | iea15mw-screen-m0-coarse | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-4 (screening horizon) | mesh of the screening |
| mesh M1 (uniform D/48) | ALM | iea15mw-screen-m1-medium | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-4 (screening horizon) | mesh of the screening |
| mesh M2 (uniform D/64) | ALM | iea15mw-screen-m2-fine | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-4 (screening horizon) | mesh of the screening |
| mesh M3 (snappy refinement) | ALM | iea15mw-screen-m3-l2 | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-4 (screening horizon) | mesh of the screening; same directory as the run 'ALM, Glauert tip, 20 rev' |
| ALM, Glauert tip, 20 rev | ALM | iea15mw-screen-m3-l2 | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-20 | revs 1-20 at dt; revs 21-25 are the dt/2 continuation; revs 1-4 are also mesh M3 of the screening |
| ALM, Glauert tip, continuation (revs 21-23) | ALM | iea15mw-l2-ctrl | <data-root>/runs | Glauert tip + Glauert root | current | 21-23 | continuation of the Glauert-tip run from rev 20 with the current library; only revs 21-23 retained |
| ALM, D&S tip, continuation (revs 21-23) | ALM | iea15mw-l2-ds | <data-root>/runs | D&S tip + Glauert root | current | 21-23 | continuation of the Glauert-tip run from rev 20; only revs 21-23 retained |
| ALM, Glauert tip + rotational augmentation, 20 rev | ALM | iea15mw-l2-ra | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-20 |  |
| ASM, Glauert tip, 20 rev | ASM | iea15mw-asm-l2 | <data-root>/runs | Glauert tip + Glauert root | earlier (before the 2026-10-09 hub-loss change) | 1-20 | library inferred: its inboard band ratios equal those of the earlier-library Glauert-tip ALM |
| ASM, D&S tip, superseded library | ASM | iea15mw-asm-l2-ds | <data-root>/runs | D&S tip + Glauert root | earlier (before the surface-element tip fix) | 1-23 | superseded: D&S inert on surface elements before the fix |
| ALM, D&S tip, 20 rev | ALM | 20rev-alm | <t19-root> | D&S tip + Glauert root | current | 1-20 |  |
| ASM, D&S tip, 20 rev | ASM | 20rev-asm | <t19-root> | D&S tip + Glauert root | current | 1-20 |  |
| ALM, D&S tip, nacelle off (revs 24-26) | ALM | iea15mw-l2-ds-nac-off | <data-root>/runs | D&S tip + Glauert root | current | 24-26 | revs 24-26 of the continuation chain |
| ALM, D&S tip, nacelle on (revs 24-26) | ALM | iea15mw-l2-ds-nac-on | <data-root>/runs | D&S tip + Glauert root | current | 24-26 | revs 24-26 of the continuation chain |
