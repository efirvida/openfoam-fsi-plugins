# IEA-3.4-130-RWT in OpenFAST AeroDyn (BEM and OLAF): code-to-code reference

Counterpart of `../../iea22mw/openfast/README.md` (same drivers, same file format). The IEA-3.4 turbine has no
measurements in this repository, so this is the reference the ALM/ASM is compared with (`odd/tasks/validation-report.md`
S10/T15).

Binary: the double-precision OpenFAST v5.0.0 (`/scratch/leahk/eduardo.donestevez/openfast-5.0.0-dp/bin/openfast`,
recipe `phaseVI/openfast/build_openfast_dp.sh`); override with `$OPENFAST_BIN` / `--openfast`. Run all Python with
`-I`; `data/source` is untrusted data (hash-checked, copied, never executed).

| Tool (`../scripts/`) | Role |
|---|---|
| `build_openfast_templates.py [--check]` | `data/openfast-v5-templates` from the IEA-15 layout and the IEA-3.4 values |
| `openfast_iea34.py setup OUT --wake bem\|olaf` | one case (default: rated 9.812675 m/s, 11.558109 rpm, pitch 0, **no shaft tilt**, tower on; `--tilt` opts into the real 5 deg); stages and hash-checks the source files, writes `case.json` |
| `openfast_iea34.py sweep OUT --wake ...` | one case per wind speed from the published CCBlade operating table; writes `run_all.sh` (not submitted) |
| `openfast_iea34.py run CASE` / `extract CASE` | run OpenFAST, then `metrics.json` (P, T, Q, Cp, Ct, Cq, TSR, convergence) and `spanwise.csv` (`node,r_over_R,radius_m,Alpha,Cn,Ct,...`) |
| `ccblade_rated_row.py [--json OUT]` | the published CCBlade row at the rated point, its implied area, and the coefficients on `pi R^2` |
| `rated_table_check.py CASE` | plausibility of `metrics.json` against `IEA-3.4-130-RWT_Cp_Ct_Cq.txt` (ROSCO) and the CCBlade row |
| `import_olaf_reference.py CASE --source olaf-fvw\|openfast-bem [--store FILE]` | appends/refreshes the `olaf-fvw` / `openfast-bem` block (`alpha_deg`, `cn`, `ct` per node) of `analysis/spanwise-references.csv`; refuses unconverged cases |
| `slurm/olaf-dp.slurm` | OLAF double precision, guideline setup, one task (not submitted by the tooling) |

`Cp`, `Ct`, `Cq` use the case wind speed, rho = 1.225 and `pi R^2`, R = 64.9085 m (the AeroDyn `RtFld*` coefficients,
`cp_ad`/`ct_ad`, use the AeroDyn `RtArea` and are kept for audit). Averages run over whole revolutions back from the end of
the run (BEM 1, OLAF 2 by default). `converged` needs: change of the per-revolution mean power < 1 %, the OLAF wake filled
before the averaged revolutions, **and** `nNWPanels` at the guideline value.

```sh
S=turbinesFoam/validation/iea34mw/scripts; W=$(mktemp -d)
python3 -I $S/openfast_iea34.py setup  $W --wake bem --name bem-rated
python3 -I $S/openfast_iea34.py run    $W/bem-rated              # 2 s
python3 -I $S/rated_table_check.py $W/bem-rated
python3 -I $S/import_olaf_reference.py $W/bem-rated --source openfast-bem
python3 -I $S/openfast_iea34.py setup  $W --wake olaf --olaf-panels 120 --olaf-free 60 --revs 2 --name olaf-smoke
python3 -I $S/openfast_iea34.py run    $W/olaf-smoke             # 47 s, one core: a smoke test, not a result
```

## Results at the rated point (`analysis/`)

| | Cp | Ct | P [MW] | T [kN] |
|---|---|---|---|---|
| OpenFAST AeroDyn BEM (`bem-rated-metrics.json`, Prandtl tip/hub loss, tower on, 1 rev) | 0.48242 | 0.81207 | 3.6953 | 633.9 |
| CCBlade as published (R_eff = 64.7801 m) | 0.47157 | 0.80676 | 3.5979 | 627.3 |
| CCBlade on the package area `pi R^2` (`ccblade-rated.json`) | 0.46970 | 0.80357 | 3.5979 | 627.3 |
| ROSCO `Cp_Ct_Cq.txt` at TSR 8.0063, pitch 0 (spline) | 0.47381 | 0.80712 | | |

BEM minus CCBlade (package area): Cp +2.7 %, Ct +1.1 %; minus ROSCO table: +1.8 %, +0.6 %. Sensitivities of the BEM
(not stored): `BEM_Mod = 1` (source value) Cp 0.47646 / Ct 0.80910; tower off Cp 0.48400 / Ct 0.81363. The BEM block of
`spanwise-references.csv` has 90 rows (30 nodes x `alpha_deg`, `cn`, `ct`; `r_over_R` of `data/iea34mw_blade.csv`).

## OLAF (not run here: Slurm script, to be submitted by the parent)

Guideline setup: 1223 near-wake panels (20.4 wake revolutions), 612 free, dt 0.08652 s (6 deg/step), 4 revolutions averaged,
1463 steps, tower on, no tilt. A smoke (120 panels, 242 steps) took 47 s; the first 400 steps of the production case took
255 s on the login node (one core, no OpenMP). With the growth shape measured for the IEA-22 (4.0-5.2 h for 917 s at step 411)
the full run is extrapolated at 1.1-1.4 h; `olaf-dp.slurm` requests 4 h. After the run:
`python3 -I scripts/import_olaf_reference.py runs/iea34mw-olaf-dp --source olaf-fvw` adds the `olaf-fvw` block.
