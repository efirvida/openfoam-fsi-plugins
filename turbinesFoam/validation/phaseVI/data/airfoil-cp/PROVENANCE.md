# S809 chordwise Cp table (Re = 1e6)

`S809_Re1M_cp.csv`: `Cp_upper(x/c)`, `Cp_lower(x/c)` vs alpha, generated from
airfoil coordinates only (never from the Phase VI taps, which stay an independent
validation). 101 cosine-spaced x/c stations, alpha -5..25 step 0.5, 61 alphas.
Columns: `alpha_deg,re,surface,x_over_c,cp,cl,cd,cm,cn_int,converged`
(`cn_int` = integral of Cp_lower - Cp_upper over x/c; `cl` = XFOIL value).

- Solver: XFOIL 6.99 (M. Drela, GPL), built double precision with gfortran 8.5
  by `turbinesFoam/validation/tools/install_xfoil.sh` from
  `https://web.mit.edu/drela/Public/web/xfoil/xfoil6.99.tgz`
  (sha256 `5c0250643f52ce0e75d7338ae2504ce7907f2d49a30f921826717b8ac12ebe40`).
- Coordinates: `../s809/s809_somers_nlr.csv` (Somers, NREL/SR-440-6918 Table 2);
  its first nodes (x/c ~ 0.0004 / 0.0014) are closed at the LE (0, 0) by the tool.
- Settings: Re 1e6, Mach 0, Ncrit 9 (free transition), 160 panels, 200 iterations,
  march from 0 deg outward (positive and negative branches in separate sessions).
- Command (repo root):
  `python3 turbinesFoam/validation/tools/airfoil_cp_table.py turbinesFoam/validation/phaseVI/data/s809/s809_somers_nlr.csv --re 1e6 --alpha-start -5 --alpha-stop 25 --alpha-step 0.5 --stations 101 -o turbinesFoam/validation/phaseVI/data/airfoil-cp/S809_Re1M_cp.csv`
- Non-converged alphas (23, 23.5, 24, 24.5 deg) have `converged=0` and empty
  values; alpha 25 and others beyond stall are unreliable.
- Validity: attached flow and light stall only. XFOIL does not model deep stall;
  the table is flagged outside validity above ~ the polar's stall (see below).
- Sanity: `python3 check_vs_polar.py S809_Re1M_cp.csv ../polars/S809_OSU_Re1M_total.dat`
  compares XFOIL cl, the integrated table cl and the OSU polar cl.
  Table integral reproduces XFOIL cl within 0.018 for alpha <= 8; XFOIL cl is
  0.04-0.09 above the OSU polar for alpha <= 16 (rms 0.07 for alpha <= 8) and
  diverges in deep stall (alpha >= 18, up to 0.46 at 20 deg).

## `S809_Re1M_cp.foam` (ASM chordwise deposition table)

OpenFOAM `chordwiseCp` dictionary read by `actuatorSurfaceElement` (`chordwisePressure` block).
Converted from `S809_Re1M_cp.csv` (converged alphas only, 57 of 61) with
`python3 turbinesFoam/validation/phaseVI/scripts/cpTableToFoam.py turbinesFoam/validation/phaseVI/data/airfoil-cp/S809_Re1M_cp.csv --profile S809 --valid-alpha -5 14 -o turbinesFoam/validation/phaseVI/data/airfoil-cp/S809_Re1M_cp.foam`.
`validAlpha (-5 14)` is the attached range of the T4 chordwise evidence (compareChordwiseCp.ATTACHED_ALPHA_MAX), not a
solver property; the non-converged alphas 23-24.5 are absent, so they are never interpolated.
