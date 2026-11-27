**Datasets looked for by the generator and their state**

| dataset | path | status | detail |
|---|---|---|---|
| OLAF/BEM/WISDEM rotor summary | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/reference/olaf-15rev/rotor_summary.csv | found |  |
| spanwise reference store | turbinesFoam/validation/iea15mw/analysis/spanwise-references.csv | found |  |
| blade geometry table | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/data/iea15mw_blade.csv | found |  |
| polars | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/data/polars | found | 50 files |
| OpenFAST reference input files | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/reference | found |  |
| mesh M0 (uniform D/32) [mesh screening] | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-screen-m0-coarse | found | 4 revs read (screen horizon 4) |
| mesh M1 (uniform D/48) [mesh screening] | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-screen-m1-medium | found | 4 revs read (screen horizon 4) |
| mesh M2 (uniform D/64) [mesh screening] | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-screen-m2-fine | found | 4 revs read (screen horizon 4) |
| mesh M3 (snappy refinement) [mesh screening] | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-screen-m3-l2 | found | 4 revs read (screen horizon 4) |
| ALM, Glauert tip, 20 rev | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-screen-m3-l2 | found | revs 1-20 complete; revs 1-20 at dt; revs 21-25 are the dt/2 continuation; revs 1-4 are also mesh M3 of the screening |
| ALM, Glauert tip, continuation (revs 21-23) | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-l2-ctrl | found | revs 21-23 complete; continuation of the Glauert-tip run from rev 20 with the current library; only revs 21-23 retained |
| ALM, D&S tip, continuation (revs 21-23) | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-l2-ds | found | revs 21-23 complete; continuation of the Glauert-tip run from rev 20; only revs 21-23 retained |
| ALM, Glauert tip + rotational augmentation, 20 rev | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-l2-ra | found | revs 1-20 complete |
| ASM, Glauert tip, 20 rev | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-asm-l2 | found | revs 1-20 complete; library inferred: its inboard band ratios equal those of the earlier-library Glauert-tip ALM |
| ASM, D&S tip, superseded library | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-asm-l2-ds | found | revs 1-23 complete; superseded: D&S inert on surface elements before the fix |
| ALM, D&S tip, 20 rev | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea15mw/runs-t19/20rev-alm | found | revs 1-20 complete |
| ASM, D&S tip, 20 rev | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea15mw/runs-t19/20rev-asm | found | revs 1-20 complete |
| ALM, D&S tip, nacelle off (revs 24-26) | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-l2-ds-nac-off | found | revs 24-26 complete; revs 24-26 of the continuation chain |
| ALM, D&S tip, nacelle on (revs 24-26) | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-l2-ds-nac-on | found | revs 24-26 complete; revs 24-26 of the continuation chain |
| OLAF 15-rev spanwise table | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/reference/olaf-15rev/spanwise_olaf.csv | found |  |
| OpenFAST BEM spanwise table | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/reference/olaf-15rev/spanwise_bem.csv | found | 10.59 m/s, 7.56 rpm |
| ALM, D&S tip, 20 rev element CSVs | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea15mw/runs-t19/20rev-alm/postProcessing/actuatorLineElements/0 | found | 147 elements, blade 1 |
| ASM, D&S tip, 20 rev element CSVs | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea15mw/runs-t19/20rev-asm/postProcessing/actuatorLineElements/0 | found | 147 elements, blade 1 |
| ALM, Glauert tip, 20 rev element CSVs | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-screen-m3-l2/postProcessing/actuatorLineElements/31.9209 | found | 147 elements, blade 1 |
| ASM, Glauert tip, 20 rev element CSVs | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-asm-l2/postProcessing/actuatorLineElements/0 | found | 147 elements, blade 1 |
| IEA-22 ALM L2 D&S run | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea22mw/runs/iea22mw-l2-ds | found | revs 1-23 complete |
| IEA-22 olaf metrics | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea22mw/runs/iea22mw-olaf-dp/metrics.json | found |  |
| IEA-22 bem metrics | turbinesFoam/validation/iea22mw/analysis/bem-rated-metrics.json | found |  |
| IEA-22 spanwise vs olaf-fvw | turbinesFoam/validation/iea22mw/analysis/alm-vs-olaf-fvw-rev22-23.csv | found |  |
| IEA-22 spanwise vs openfast-bem | turbinesFoam/validation/iea22mw/analysis/alm-vs-openfast-bem-rev22-23.csv | found |  |
| documented-lost runs iea15mw-alm-20rev | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-alm-20rev | lost | coarse D/32 20-revolution ALM (origin of the quoted C_P 0.5591 and of the castellated 0.5366); deleted by the 2026-10-09 cleanup (odd/tasks/iea15mw-alm-convergence-series.md) |
| documented-lost runs iea15mw-mconv-* | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-mconv-* | lost | M1-M3 20-revolution convergence attempts, superseded by the 4-rev screening; deleted 2026-10-09 (same note) |
| documented-lost runs iea15mw-scale-* | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-scale-* | lost | HPC scaling study run directories; only the scale-summary CSVs survive (same note) |
| documented-lost runs iea15mw-decomp-* | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/runs/iea15mw-decomp-* | lost | decomposition-method study run directories; only decomp-summary.csv survives (same note) |
| IEA 3.4 MW, ALM, ring sampling | turbinesFoam/validation/iea34mw/runs-v14/20rev-alm-ring | found | revs 1-20 complete |
| IEA 3.4 MW, ALM, point sampling | turbinesFoam/validation/iea34mw/runs-v14/20rev-alm-point | found | revs 1-20 complete |
| IEA 3.4 MW, ASM, ring sampling | turbinesFoam/validation/iea34mw/runs-v14/20rev-asm-ring | found | revs 1-20 complete |
| IEA 3.4 MW, ASM, point sampling | turbinesFoam/validation/iea34mw/runs-v14/20rev-asm-point | found | revs 1-20 complete |
| IEA 3.4 MW OLAF (free vortex wake) metrics | turbinesFoam/validation/iea34mw/runs/iea34mw-olaf-dp/metrics.json | found |  |
| IEA 3.4 MW OpenFAST BEM metrics | turbinesFoam/validation/iea34mw/analysis/bem-rated-metrics.json | found |  |
| IEA 3.4 MW CCBlade table | turbinesFoam/validation/iea34mw/analysis/ccblade-rated.json | found |  |
| IEA 15 MW, ALM, ring sampling | turbinesFoam/validation/iea15mw/runs-v14/20rev-alm-v14 | found | revs 1-20 complete |
| IEA 15 MW, ALM, point sampling | turbinesFoam/validation/iea15mw/runs-v14/20rev-alm-point-v14 | found | revs 1-20 complete |
| IEA 15 MW, ASM, ring sampling | turbinesFoam/validation/iea15mw/runs-v14/20rev-asm-v14 | found | revs 1-20 complete |
| IEA 15 MW, ASM, point sampling | turbinesFoam/validation/iea15mw/runs-v14/20rev-asm-point-v14 | found | revs 1-20 complete |
| IEA 22 MW, ALM, ring sampling | turbinesFoam/validation/iea22mw/runs-v14/20rev-alm-ring | found | revs 1-20 complete |
| IEA 22 MW, ALM, point sampling | turbinesFoam/validation/iea22mw/runs-v14/20rev-alm-point | found | revs 1-20 complete |
| IEA 22 MW, ASM, ring sampling | turbinesFoam/validation/iea22mw/runs-v14/20rev-asm-ring | found | revs 1-20 complete |
| IEA 22 MW, ASM, point sampling | turbinesFoam/validation/iea22mw/runs-v14/20rev-asm-point | found | revs 1-20 complete |
| IEA 22 MW OLAF (free vortex wake) metrics | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea22mw/runs/iea22mw-olaf-dp/metrics.json | found |  |
| IEA 22 MW OpenFAST BEM metrics | turbinesFoam/validation/iea22mw/analysis/bem-rated-metrics.json | found |  |
| IEA 3.4 MW OLAF node forces (force integration) | turbinesFoam/validation/iea34mw/runs/iea34mw-olaf-dp/spanwise.csv | found |  |
| IEA 3.4 MW blade table | turbinesFoam/validation/iea34mw/data/iea34mw_blade.csv | found |  |
| IEA 15 MW blade table | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/iea15mw/data/iea15mw_blade.csv | found |  |
| IEA 22 MW OLAF node forces (force integration) | /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/iea22mw/runs/iea22mw-olaf-dp/spanwise.csv | found |  |
| IEA 22 MW blade table | turbinesFoam/validation/iea22mw/data/iea22mw_blade.csv | found |  |
