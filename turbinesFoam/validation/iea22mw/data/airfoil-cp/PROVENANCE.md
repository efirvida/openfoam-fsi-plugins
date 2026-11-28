# IEA-22-280-RWT per-airfoil chordwise Cp tables (XFOIL)

Task: `odd/tasks/fsi-surface-pressure-forces.md` T6 (S1). Cp_upper/Cp_lower versus
x/c, alpha and Re for the airfoils of the IEA-22-280-RWT blade, computed from the airfoil
coordinates of the WindIO yaml; nothing is fitted to any polar, load or measurement.
Format: the `chordwiseCp` dictionary of `chordwisePressureTable`
(`phaseVI/scripts/cpTableToFoam.py`), plus the full CSV of `airfoil_cp_table.py`.

| Item | Value |
|---|---|
| Source yaml | `<repo>/windIO/IEA-22-280-RWT.yaml, <repo> = /scratch/leahk/eduardo.donestevez/simulations/tmp/iea22-src/repo (commit 7c3cf5df656774bafc6909a92dae8d12f734b122)` (read-only, not committed) |
| sha256 | `6b844389cdf34df398a51d201efb849c4317b8e84b977af2a788b2c61f95231a` |
| Solver | XFOIL 6.99 double precision (`tools/install_xfoil.sh`), Mach 0, e^N ncrit 9, free transition |
| Settings | 160 panels, 200 viscous iterations, 101 cosine x/c stations, **`--smooth`** (XFOIL `MDES FILT` on the yaml coordinates, see below) |
| Alpha | -8 to 16 deg, step 1 (25 alphas), marched up and down from 0 |
| Re grid | 3e6, 6e6, 1e7, 1.5e7, 2e7 (see below) |
| Regenerate | `python3 turbinesFoam/validation/tools/windio_airfoils.py tables <yaml> --out-dir turbinesFoam/validation/iea22mw/data/airfoil-cp --re 3e6,6e6,1e7,1.5e7,2e7 --alpha-start -8 --alpha-stop 16 --alpha-step 1 --smooth` |

## Files

- `<airfoil>_cp.csv`, `<airfoil>_cp.foam`: one pair per airfoil with a table.
- `convergence.csv`: converged alphas per airfoil and Re (of 25). `fallback.csv`: airfoils with NO table and why.
- `stations_airfoils.csv`: per blade station (`data/iea22mw_blade.csv`) the two airfoils and the blend weight (`weight_b`, linear in span fraction between adjacent WindIO labels, as the polars), the status of each, and the Re at the rated point (`--rpm`/`--wind`, nu 1.5e-5). `tools/windio_airfoils.py stations`.

## Airfoils

| Airfoil | rel. thickness | TE gap (c) | status |
|---|---|---|---|
| circular | 1.000 | 0.004 | fallback: circular |
| FB90, FB80, FB70, FB60 | 0.9, 0.8, 0.7, 0.6 | 0.32, 0.39, 0.34, 0.24 | fallback: flatback;thick |
| SNL-FFA-W3-560FB, 480FB, 420FB | 0.563, 0.468, 0.42 | 0.20, 0.14, 0.09 | fallback: flatback;thick |
| FFA-W3-360 | 0.360 | 0.029 | fallback: thick (> 0.35) |
| FFA-W3-330blend | 0.330 | 0.024 | table |
| FFA-W3-301 | 0.301 | 0.018 | table |
| FFA-W3-270blend | 0.270 | 0.013 | table |
| FFA-W3-241 | 0.241 | 0.0075 | table |
| FFA-W3-211 | 0.211 | 0.0026 | table (validAlpha -8..16: alpha 8 at Re 15 M did not converge, repeated also at step 0.5 and a shifted grid; that single row is interpolated from alpha 7 and 9 by `cpTableToFoam.py --fill-gap 1` (default of `windio_airfoils.py tables`), listed under `interpolatedRows` in the .foam, owner decision L9) |

Convergence: 624/625. Station map (59 stations): 12 stations (span fraction <= 0.19: circular, FB, SNL-FB, FFA-W3-360 and their blends) are fallback-only, 3 (0.207-0.241) blend FFA-W3-360 (fallback) with FFA-W3-330blend, 44 (>= 0.259) are table-only.

## Re grid

Rated point (11.135 m/s, 6.854 rpm), same formula, 47 stations with a table in one of their airfoils: 2.7e6 (tip-side station) to 17.4e6 (span fraction ~0.48). The grid 3, 6, 10, 15, 20 M brackets it from above at the bottom (2.7e6 is slightly below 3e6; the consumer clamps outside the grid) and 2e7 bounds the top. Spacing as for the 15 MW.

## Smoothing

The raw yaml coordinates (CFD-derived) make XFOIL's viscous solution fail at Re >= 3e6
at scattered alphas (FFA-W3-211, 15 MW coordinates: 52/75 converged at Re 3, 10, 20 M with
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
