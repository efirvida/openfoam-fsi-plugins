# IEA-15-240-RWT per-airfoil chordwise Cp tables (XFOIL)

Task: `odd/tasks/fsi-surface-pressure-forces.md` T6 (S1). Cp_upper/Cp_lower versus
x/c, alpha and Re for the airfoils of the IEA-15-240-RWT blade, computed from the airfoil
coordinates of the WindIO yaml; nothing is fitted to any polar, load or measurement.
Format: the `chordwiseCp` dictionary of `chordwisePressureTable`
(`phaseVI/scripts/cpTableToFoam.py`), plus the full CSV of `airfoil_cp_table.py`.

| Item | Value |
|---|---|
| Source yaml | `/scratch/leahk/eduardo.donestevez/IEA-15-240-RWT.yaml` (read-only, not committed) |
| sha256 | `4b9d1afbe6449d57335a253b31e7124909c6c405c2519d86ae183c33e5f7786b` |
| Solver | XFOIL 6.99 double precision (`tools/install_xfoil.sh`), Mach 0, e^N ncrit 9, free transition |
| Settings | 160 panels, 200 viscous iterations, 101 cosine x/c stations, **`--smooth`** (XFOIL `MDES FILT` on the yaml coordinates, see below) |
| Alpha | -8 to 16 deg, step 1 (25 alphas), marched up and down from 0 |
| Re grid | 3e6, 6e6, 1e7, 1.5e7, 2e7 (see below) |
| Regenerate | `python3 turbinesFoam/validation/tools/windio_airfoils.py tables <yaml> --out-dir turbinesFoam/validation/iea15mw/data/airfoil-cp --re 3e6,6e6,1e7,1.5e7,2e7 --alpha-start -8 --alpha-stop 16 --alpha-step 1 --smooth` |

## Files

- `<airfoil>_cp.csv`, `<airfoil>_cp.foam`: one pair per airfoil with a table.
- `convergence.csv`: converged alphas per airfoil and Re (of 25). `fallback.csv`: airfoils with NO table and why.
- `stations_airfoils.csv`: per blade station (`data/iea15mw_blade.csv`) the two airfoils and the blend weight (`weight_b`, linear in span fraction between adjacent WindIO labels, as the polars), the status of each, and the Re at the rated point (`--rpm`/`--wind`, nu 1.5e-5). `tools/windio_airfoils.py stations`.

## Airfoils

| Airfoil | rel. thickness | TE gap (c) | status |
|---|---|---|---|
| circular | 1.000 | 0.000 | fallback: circular |
| SNL-FFA-W3-500 | 0.500 | 0.000 | fallback: thick |
| FFA-W3-360 | 0.360 | 0.014 | fallback: thick (> 0.35) |
| FFA-W3-330blend | 0.330 | 0.024 | table |
| FFA-W3-301 | 0.301 | 0.018 | table |
| FFA-W3-270blend | 0.270 | 0.013 | table |
| FFA-W3-241 | 0.241 | 0.0075 | table (validAlpha -7..16: alpha -8 at Re 15 M did not converge) |
| FFA-W3-211 | 0.211 | 0.0013 | table (validAlpha -7..16: alpha -8 at Re 6 M did not converge) |

Convergence: 623/625 (5 airfoils x 5 Re x 25 alphas). Station map (`stations_airfoils.csv`, 50 stations): 13 stations (span fraction <= 0.245: circular, SNL-FFA-W3-500, their blend with FFA-W3-360) are fallback-only, 4 (0.265-0.327) blend a fallback airfoil (FFA-W3-360) with a table airfoil (FFA-W3-330blend), 33 (>= 0.347) are table-only.

## Re grid

Rated point (10.659 m/s, 7.518 rpm), Re = chord * hypot(omega r, U) / 1.5e-5 at the 37 stations whose airfoil (or one of the two blended airfoils) has a table: 3.2e6 (tip-side station, small chord) to 14.7e6 (span fraction ~0.65). Lower rotor speeds lower Re roughly with the relative speed. The grid 3, 6, 10, 15, 20 M brackets this (3e6 at the bottom, 2e7 above the maximum) with a factor 1.5-2 spacing, because Cp(x/c) depends weakly on Re and the consumer interpolates in log Re; the Re of each station is in `stations_airfoils.csv`.

## Smoothing

The raw yaml coordinates (CFD-derived) make XFOIL's viscous solution fail at Re >= 3e6
at scattered alphas (FFA-W3-211, 15 MW coordinates: 28-53 of 75 converged at Re 3, 10, 20 M (alpha -8..16) with
200-300 iterations, 160-300 panels, forced transition or lower ncrit; the same grid with
`MDES FILT` converged 75/75, and NACA 0018 converged 75/75 unsmoothed). `--smooth` is
XFOIL's own documented smoothing of noisy coordinates, not a fit. It moves the contour:
measured on the 15 MW FFA-W3-211 coordinates, max 1.7e-3 c and mean 1.0e-3 c (not measured
for the other airfoils). Tables are therefore for the smoothed shape.

## Limitations

- XFOIL is 2-D attached-flow viscous-inviscid; non-converged alphas are flagged and absent from
  the table (a gap ends the default `validAlpha` range, so the consumer does not interpolate across it). Stall and 3-D rotation effects are not represented.
- Blunt trailing edges (gap up to 2.9 % c) are modelled by XFOIL's own TE-gap treatment; the TE was never closed. The fallback thresholds (relative thickness > 0.35, TE gap > 0.03 c, circular) are engineering limits of the tool, not an XFOIL-documented bound.
- Spanwise blending of two tables and the airfoil choice per element are done by the C++ export from `stations_airfoils.foam` (`airfoil_cp_stations_to_foam.py`) and `cpTables`; a station with one table-less airfoil falls back entirely (`mixedTable`).
