# turbinesFoam ALM and ASM as a horizontal-axis wind-turbine flow solver: validation report (draft)

**Status.** Draft for the thesis advisor. Model definition v1.4 (actuator line, ALM, and no-mesh actuator surface, ASM) of
`turbinesFoam`, the CFD side of the AeroElast project. Written in English as the base of a later publication-gap analysis.
The mesh-backed actuator surface (ASM-mesh) was discarded by owner decision on 2026-11-24 and is neither run nor reported.

Every number in this front matter is copied from section 02 or 03 (or from the generated tables under `figures/`); each
carries a pointer `(section, table or figure)`. Nothing is computed here. Table and figure numbers of section 02 are its own
(`Table 2.x`); section 03 labels its tables by title, so its pointers name the section and the generated file
`figures/iea/<name>.csv`.

## Abstract

turbinesFoam represents a rotor in OpenFOAM by blade-element body forces, either one Gaussian-smeared force per element (ALM)
or the same element force spread over five chordwise strips with chord-averaged sampling (ASM). This report documents the
formulation (section 01), validates it against the NREL UAE Phase VI wind-tunnel experiment, sequences S and H (section 02), and
compares it with the OpenFAST AeroDyn BEM, OLAF and CCBlade numerical references on the IEA 15 MW and IEA 22 MW reference rotors
(section 03). For attached flow at 5-7 m/s the integrated loads of the Phase VI rotor are inside the pre-registered ±10 % band in
all 18 power, torque and thrust comparisons per model (02, 2.1, Table 2.1); between 8 and 10 m/s the agreement is partial, and above
10 m/s, in deep stall, the solver does not reproduce the experiment (power error -30.6 to -85.8 %, 02, Table 2.1). The ALM and the
ASM agree with each other to 0.46 percentage points in the Phase VI loads (02, Table 2.4), but not on the IEA 15 MW rotor, where
the ASM exceeds the ALM by +7 % in power. On the IEA 15 MW rotor at rated, attached flow, the ALM thrust coefficient lies inside
the spread of the numerical references and the spanwise angle of attack and normal force agree with the converged OLAF free wake,
while the power coefficient lies above the whole reference range (+6.1 % over the reported OLAF value). The solver is therefore
presented as valid for attached-flow loads and load distributions, with the limits listed below.

## Purpose

1. A detailed scientific-report draft for the thesis advisor, with no page, figure or table limit, presenting this version of
   turbinesFoam as a flow solver for horizontal-axis wind turbines **within the range of validity that has been measured**
   (spec S4).
2. A base for the later analysis of which of the models and results presented here are not yet published, and how a scientific
   publication could be built from these results or from new ones (spec S5). Section 03 (3.10) lists publication angles and
   `references.md` lists the works used and, under *Missing from library*, those that are needed but not at hand.

## Structure

| file | content |
|---|---|
| [01-models.md](01-models.md) | physics and implementation of the ALM and ASM, velocity sampling, force projection, tip and root treatment, polars, version history v1.0-v1.4, comparison with OpenFAST AeroDyn BEM, OLAF and SOWFA; contains no validation results |
| [02-phasevi-validation.md](02-phasevi-validation.md) | NREL Phase VI sequences S and H: power, torque, thrust, spanwise `c_n`/`c_t`, chordwise Cp, root flap moment, probe flow angle, model-version evolution, validity range |
| [03-iea-numerical.md](03-iea-numerical.md) | IEA 15 MW and 22 MW against OpenFAST BEM/OLAF, CCBlade and the WISDEM table: setup, mesh/time-step/revolution convergence, rotor and spanwise results, open items |
| [references.md](references.md) | consolidated bibliography with one canonical key per work, and *Missing from library* |
| `figures/phasevi/`, `figures/iea/` | generated figures (`*.png`), tables (`*.md`, `*.csv` holding the unrounded values), `manifest.md` (Phase VI datasets read) and `summary.json` (IEA scalars) |

Scope notes: the Phase VI comparison is the physical validation (measurements); the IEA comparison is code-to-code and shares
the polar tables with the references, so it verifies the implementation chain and not the polar physics (03, 3.1 and 3.8 item 6).
Model definition v1.4 is the configuration of the Phase VI results; the IEA runs are v1.3-class (Dag-Sorensen tip on, Glauert
tip off, root kept, **no** near-tip correction): the generator of the IEA cases renders no `nearTipCorrection` block (01, section
4; 03, 3.9 and 3.10 item 3).

## Summary of the evidence

### Phase VI (NREL UAE, 72 rpm, 0 deg yaw, 3 deg tip pitch, free box without tunnel walls)

| finding | value | source |
|---|---|---|
| Attached flow, 5-7 m/s: power, torque, thrust within ±10 % | 18 of 18 comparisons per model; mean power error -3.7 %, largest 7.4 % (H5); mean thrust error -2.2 %, largest 8.4 % (S5) | 02, 2.1, 2.4.2, Tables 2.1, 2.3 |
| 5-10 m/s, S and H together | power 9/12, torque 9/12, thrust 10/12 within ±10 % (ALM and ASM) | 02, 2.10, Table 2.2 |
| Transition, 8-10 m/s | power -10.8, -15.5, -6.1 % at S8, S9, S10; thrust up to -11.9 % (S10) | 02, 2.4.2, 2.9.1, Tables 2.1, 2.24 |
| Deep stall, 13-25 m/s | power -30.6 to -85.8 %, thrust -11.0 to -27.4 %; 0 of 4 cases inside the band | 02, 2.4.2, 2.9.2, Tables 2.2, 2.9 |
| Spanwise `c_n`, 5-10 m/s | 39/60 (ALM), 38/60 (ASM) station-cases inside ±10 %; r/R 0.80 and 0.95 within the band in 12/12 (ALM) | 02, 2.10, Tables 2.2, 2.7 |
| Tip station r/R 0.95 | mean absolute error 4.1 % at 5-7 m/s and 4.4 % at 8-10 m/s (ALM) | 02, 2.9.2, Table 2.3 |
| Root station r/R 0.30 | inside the band in 1/12 cases; +9.8 to +15.7 % at 6-7 m/s, -10.6 to -42.5 % from 8 m/s | 02, 2.5, Table 2.7 |
| Chordwise Cp, in-validity stations (alpha up to 14 deg) | RMS dCp 0.21 (upper) / 0.14 (lower), centre of pressure 0.02 chord, 54 of 60 stations | 02, 2.6.2, Table 2.11 |
| ALM versus ASM | equal within 0.46 pp in loads and 0.58 pp in `c_n` | 02, 2.10, Table 2.4 |
| Code-to-code context (AeroDyn BEM, steady) | attached power -7.4, -3.5, -2.8 % (BEM) against -4.8, -1.5, -2.2 % (ALM) at 5-7 m/s; in stall BEM -19.8 % at 13 m/s against ALM -30.6 % | 02, 2.4.4, Table 2.6 |
| Model-version trend | v1.2 to v1.3: S5 power +26.5 % to -0.8 %, S6 +13.5 % to +1.7 % (pitch-reference defect removed); v1.3 to v1.4: tip `c_n` +23..+26 % to +3..+8 %, power -2..-3 pp | 02, 2.8, 2.10, Tables 2.18-2.20 |
| Root flap moment; local flow angle | always under-predicted, -4.9 to -13.1 %; ALM alpha 1.4-8.9 deg below the probe angle (diagnostics, not criteria) | 02, 2.7, Tables 2.16, 2.17 |
| Reproducibility of the experiment itself | S and H differ by up to 5.0 % in power and torque and 3.1 % in thrust | 02, 2.2.1, `figures/phasevi/table_sequence_spread.csv` |

### IEA 15 MW (rated point 10.659 m/s, 7.518 rpm, pitch 0; ALM D&S tip + Glauert root, L2 mesh, 20 revolutions) and IEA 22 MW

| finding | value | source |
|---|---|---|
| Thrust coefficient | `C_T` 0.8234, inside the reference spread 0.7718-0.8288: -0.7 % vs OLAF, +3.8 % vs CCBlade, +6.7 % vs WISDEM | 03, 3.5 obs. 1, `figures/iea/rotor_agreement_brief.csv` |
| Power coefficient | cp 0.5637: +6.1 % over the reported OLAF value (0.5312), +14.8 % over CCBlade, +22.1 % over WISDEM, +11.3 % over the force-integrated OLAF; +4.4 % over OLAF with the first-order shaft-tilt allowance | 03, 3.5 obs. 2, `figures/iea/rotor_agreement_brief.csv`, `tilt_adjusted.csv` |
| Spanwise agreement, r/R 0.3-0.9 | vs OLAF: alpha +0.15 deg, `c_n` mean +1.4 % (RMS 2.2 %, max 5.4 % at r/R 0.899), `c_t` mean +7.5 %; `c_t`/OLAF 0.998, 1.036, 1.144, 1.273 over the four outer bands | 03, 3.6, `figures/iea/spanwise_stats.csv`, `spanwise_bands.csv` |
| Where the power excess lies | 91 % of the cp excess over the force-integrated OLAF profile (total +0.0551) lies at r/R ≥ 0.7 | 03, 3.6, `figures/iea/torque_excess.csv` |
| Numerical convergence | mesh remainder at L2 +0.14 % (fit exponent p = 2.81, cp_inf 0.5770); time step -0.19 % in the asymptote (criterion 0.3 %); iterative drift -0.065 to -0.077 % per revolution at revolution 20 | 03, 3.4.1-3.4.3, `figures/iea/mesh_fit.csv`, `timestep_check.csv` |
| ASM over ALM | cp +7.05 % (Glauert tip) and +7.61 % (D&S tip), thrust +2.54 %; the pre-registered bound of 3 % is not met | 03, 3.5 obs. 4, `figures/iea/model_pairs.csv` |
| IEA-22 ALM (single mesh) | cp 0.4968, +8.9 % over OLAF and +9.8 % over BEM; `C_T` +0.7 % and +2.5 %; alpha within +0.44 deg and `c_n` within 3 % of OLAF over 0.3-0.95 | 03, 3.7, `figures/iea/iea22_rotor.csv` |
| Independent turbinesFoam ALM on the same rotor (other point, with tower and floating platform) | cp 0.527, `C_T` 0.804 [Miroux2024]; the ALM of this report is +7.0 % above it in cp and +2.4 % in `C_T` (configuration of that run not documented) | 03, 3.5, `figures/iea/literature_context.csv` |

## Validity range

Consolidated from 02 (2.9.3) and 03 (3.9). The solver is presented as valid for the following, and for nothing outside it.

**Rotor and flow regime.** Steady, uniform, aligned inflow; attached flow. Specifically:

- *Stall-regulated two-bladed rotor, NREL Phase VI geometry and S809 polar* (Phase VI, 72 rpm, 0 deg yaw, 3 deg tip pitch,
  uniform inflow): integrated loads within ±10 % for **5-7 m/s** (18 of 18 comparisons per model); spanwise `c_n` (ALM) within ±10 % at
  r/R 0.80 and 0.95 over the whole 5-10 m/s range and at r/R 0.47-0.63 over most of the attached range; chordwise Cp shape of the
  outer stations (RMS dCp 0.13-0.15) while the element angle of attack is below 14 deg (02, 2.9.1-2.9.3, Tables 2.1-2.3, 2.11,
  2.24). 8-10 m/s is **partial** (02, 2.9.1); above 10 m/s the solver **must not be used quantitatively** (02, 2.9.3).
- *Large three-bladed rotor, IEA 15 MW at rated attached flow* (L2 mesh, 20 revolutions, v1.3-class configuration): a valid
  thrust and normal-load solver, and a power solver within +4 to +6 % of OLAF, "with a known and localised (outboard tangential)
  over-prediction and an unresolved 5 % uncertainty in the OLAF reference itself" (03, 3.9). It is "not a validated power solver
  to better than that on the numerical references alone" (03, 3.9).

**Model forms.** ALM and ASM, model definition v1.4, no-mesh ASM only. On Phase VI the two are equivalent in this configuration
(02, 2.4.3); on the IEA 15 MW rotor, where the chord is only a few cells (about 2.7 at the outer stations), they are not (03,
3.6, 3.8 item 5).

**Not covered by any measurement or reference here** (02, 2.9.2 and 3.9 "Not tested"): yaw, pitch sequences, unsteady and parked
conditions, dynamic stall, tower and nacelle on Phase VI; off-rated speeds, shear, turbulence, yaw and tilt, stalled operation,
tower-induced torque ripple, any mesh finer than L2 on IEA-15, and a time-step study on IEA-22.

## Limitations and open items

### Negative findings stated by the sections

1. **Phase VI deep stall.** Power error -30.6 to -85.8 % and thrust error -11.0 to -27.4 % at 13-25 m/s, none of the four cases
   inside the band; inboard `c_n` under-loaded by 53-57 % (r/R 0.30) at 13-15 m/s (02, 2.4.2, 2.5, Tables 2.2, 2.9). The AeroDyn
   BEM with the same airfoil data is also low (power -19.8 to -73.6 %, 02, 2.9.2, Table 2.6), so the deficit is consistent with a
   limitation of the 2D-polar-based formulation and polar data, which the BEM shares; the report does not isolate the cause (02,
   2.4.4).
2. **Phase VI 8-10 m/s.** Power outside the band at S8 (-10.8 %), S9 (-15.5 %) and H9 (-14.6 %); thrust at S10 and H10 (-11.9 %,
   -11.3 %) (02, 2.9.2, Tables 2.1, 2.24). The good power at 10 m/s is obtained with strongly wrong inboard loading (`c_n` at r/R
   0.30 and 0.47: -40 / -29 % in S, -43 / -32 % in H, 02, 2.5).
3. **Root station and rotational augmentation.** Inboard `c_n` is inside the band in 1/12 cases; the error changes sign with the
   regime; rotational augmentation is off in v1.4 (02, 2.5; 01, section 7 item 2). Switching Du-Selig or Chaviaropoulos-Hansen on
   improves the stalled S8 case but over-loads the root in attached flow (02, 2.8, Table 2.23).
4. **Low-angle lift deficit.** At 5 m/s (alpha up to 3.7 deg) power -4.8 / -7.4 % and thrust -8.4 / -7.0 % (S / H); `c_n` at r/R
   0.30 and 0.63 below -10 % (02, 2.9.2, Tables 2.1, 2.7).
5. **Cost of the near-tip correction.** v1.4 removes the tip over-load but costs 2-3 pp of power (S8 moves from -7.8 % to -10.4 %,
   outside the band) and 3.5-14 pp in stall, because `F_Cl` is a fixed factor derived for attached flow (02, 2.8 obs. 2).
6. **ASM chordwise physics.** The ASM yields no chordwise pressure of its own: its strips are 0.24-0.45 cell wide (sub-grid) and it
   equals the ALM in all loads. The opt-in deposition of a tabulated pressure shape lowers the power error from -1.76 % to
   -5.49 % and is not part of the validated configuration (02, 2.3.2, 2.6.3, Table 2.15).
7. **Chordwise Cp is a reconstruction**, not a CFD-resolved surface pressure; valid only up to 14 deg (54 of 60 stations); the
   inboard stations at 10 m/s reach RMS 1.3-2.5 (02, 2.6.1, 2.9.2).
8. **IEA-15 power above the reference range.** cp 0.5637 is above every numerical reference (reference spread 0.4618-0.5312,
   03, 3.8 item 1): +6.1 % over OLAF, +14.8 % over CCBlade, +22.1 % over WISDEM (03, 3.5). The provisional IEA band
   [0.476, 0.546] of the Model Definition is exceeded by the v1.3-type arm; only the previous-library Glauert-tip arms (cp 0.5365
   and 0.5405) are inside it (03, 3.9). The excess is tangential and outboard (`c_t`/OLAF 1.144 at r/R 0.7-0.9, 1.273 at
   0.9-1.0) while alpha and `c_n` agree; a velocity-sampling or induction effect is the suspect, not tested by a run (03, 3.8
   item 3). IEA-22 shows +8.9 % with tilt off in both codes, larger than the tilt-adjusted IEA-15 gap, for a reason that is not
   identified (03, 3.8 item 2).
9. **ASM versus ALM offset on IEA-15.** ASM exceeds ALM by +7.05 % / +7.61 % in cp, against the pre-registered 3 % bound; on
   Phase VI the pair agrees within 0.1 % in power. Attributed (not proven) to a finite-chord resolution effect of the surface
   kernel on a mesh where the chord is a few cells; no finer-mesh ASM run was made (03, 3.5 obs. 4, 3.8 item 5).
10. **The numerical references are themselves uncertain.** The OpenFAST OLAF outputs do not close: reported `RtFldCp`/`RtFldCt`
    0.5312/0.8288 against 0.5165/0.9008 from the shaft loads in the CFD normalisation (thrust +8.7 %); the references carry a
    6 deg shaft tilt, tower influence and `UA_Mod 3`, the CFD cases do not (03, 3.3.5, 3.8 items 1-2). The tilt allowance is a
    first-order estimate (cos³ = 0.9837), no tilted CFD case was run.
11. **OLAF reference-store provenance (corrected 2026-11-24).** The committed `olaf-fvw` block of `analysis/spanwise-references.csv`
    stated a "converged 15-revolution run" but had been imported from a 32 s (4-revolution) run (cp 0.5897 against 0.5312 for the
    120 s run). The block was re-imported from `reference/olaf-15rev` with a provenance note derived from the source run, and the
    importer now derives that note instead of typing it. Spanwise ratios quoted in earlier campaign notes against the old block
    should not be reused; the main checkout (branch `feat/phasevi-paper-yaw-pilot`) keeps the old block until it picks up the
    correcting commit (03, 3.3.5, 3.10 item 1).
12. **Tip treatment on IEA-15.** The Glauert tip loss lowers `c_n` in the outermost band to 0.75 of OLAF, the D&S correction
    restores it to 1.06 and puts the tip `c_t` at 1.27 of OLAF; the v1.4 near-tip correction was not run on the IEA rotor (03,
    3.8 item 4).

### Resolution, statistics and data

13. **One mesh, one time step for Phase VI.** D/32 (6.67 M cells), 1 ms; the blade chord spans 1.2-2.3 cells. No mesh or
    time-step convergence study of v1.4 is among the retained Phase VI data (02, 2.3.2, 2.9.2). On IEA-15 the mesh series
    (four meshes, 4-revolution screening, coupled space-time refinement) and the time-step check were made on L2 only; the finest
    mesh (L3, "M4") and its dt/2 check were never launched, and IEA-22 has no mesh or time-step study (03, 3.2, 3.4).
14. **Single realisation and no experimental uncertainty.** One deterministic URANS run per cell; the ±10 % band is a
    pre-registered engineering criterion, not an experimental uncertainty, and a quantified uncertainty is not among the retained
    data (02, 2.2.3, 2.9.2).
15. **Wind-tunnel blockage not simulated** (free box; rotor/section area ratio 8.9 % of the experiment) (02, 2.9.2).
16. **Datasets lost.** The 2026-11-17 disk cleanup removed the processor and time directories of superseded Phase VI runs, so
    no time histories or per-revolution drift curves are plotted. The pitch sequences, the v1.1 definition runs, the D/32-D/48
    and time-step ladder outputs and the quantified experimental uncertainty are likewise not among the retained data used
    (02, 2.11); the v1.2-v1.4 comparisons use only the retained runs and their averaging windows differ (02, 2.8). For IEA-15 the coarse D/32 20-revolution ALM that
    produced the earlier "cp 0.5591" and the castellated "0.5366" points was deleted by the 2026-10-09 cleanup, as were the
    superseded `iea15mw-mconv-*` runs and the `scale`/`decomp` run directories (only summary CSVs survive); the IEA-15 runs used
    in section 03 were all found (03, 3.2). Datasets not on disk are listed by the generators (`figures/phasevi/manifest.md`,
    `figures/iea/data_availability.csv`) and never substituted.
17. **No probe or root-moment criterion.** The five-hole-probe flow angle (not upwash-corrected) and the root flap moment (gauge
    radius assumed) are diagnostics only (02, 2.7).

### Open items listed by the sections

- Re-run the campaign comparisons that quoted the earlier `olaf-fvw` block (the store was corrected on 2026-11-24); resolve the
  OpenFAST normalisation and re-run OLAF without tilt and tower for a like-for-like reference (03, 3.10 items 1-2).
- Run the v1.4 near-tip correction on the IEA rotor (ALM, then ASM); a finer mesh (L3) with its own dt/2 check; an IEA-22 mesh
  and time-step study; reconcile the sampling definition rendered in the IEA runs (ring of 3.3 m radius, 16 points) with the
  point sampling of the Model Definition (03, 3.10 items 3-5).
- Implementation deviations from the cited formulations to be fixed or quantified (01, 7.1), among them the Glauert/Shen tip
  coordinate, drag Reynolds rescaling and the renderer default of the near-tip correction (a plain Phase VI render without
  `--near-tip-correction on` or `VARIANT=v1.4` is v1.3).
- Works needed but not in the paper library: `references.md`, *Missing from library*.

## Conclusions

1. **As a solver of attached-flow loads and load distributions, turbinesFoam ALM and ASM (v1.4) are validated against
   measurements within the measured range:** on the NREL Phase VI rotor at 5-7 m/s all 18 power, torque and thrust comparisons
   per model are inside ±10 % (mean power error -3.7 %), the outer span is reproduced at all attached and transition speeds
   (ALM: r/R 0.80 and 0.95 within ±10 % in 12/12 cases), and the chordwise pressure shape of the outer stations is reproduced below
   14 deg of angle of attack (02, 2.9.3).
2. **The validated range is narrow in wind speed.** The inboard stations are not predicted once the root stalls and the
   agreement is partial at 8-10 m/s (power 9/12 within the band over 5-10 m/s); above 10 m/s the solver fails (power -30.6 to
   -85.8 %). This is a limit of the formulation as configured (no rotational augmentation, 2D polars, fixed-factor tip
   correction), shared in part by the AeroDyn BEM (02, 2.4.4, 2.9).
3. **ALM and ASM are equivalent on Phase VI and not on IEA-15.** The ASM is a validated drop-in replacement of the ALM on Phase VI
   (0.46 pp), but gives no chordwise pressure of its own and shows +7 % in power over the ALM on a mesh where the chord is a few
   cells; the ASM adds no agreement with the references at that resolution (02, 2.4.3; 03, 3.8 item 5).
4. **On the IEA 15 MW rotor the solver is verified for thrust and normal loads, not for power to better than +4 to +6 %.** The
   code-to-code comparison establishes that the implementation chain reproduces what BEM and OLAF do on the same inputs, except
   for an outboard tangential excess and a cp above the reference range; the references carry an uncertainty of about 5 % in cp
   themselves, and the comparison is not a physical validation (03, 3.1, 3.8, 3.9).
5. **The negative findings above are part of the result**, not exceptions to it: the stall failure, the root station, the cost of
   `F_Cl` in stall, the IEA cp offset, the ASM offset and the OLAF reference-store provenance defect (found and corrected) define where a publication would
   have to bring new evidence (finer meshes, a v1.4 IEA run, a rotational-augmentation study, a like-for-like OLAF reference).

## Reproducing the figures and tables

The generators read run outputs and reference data that are **untracked and outside the repository checkout** (Phase VI `runs/`,
IEA `runs/`, `runs-t19/`, `reference/olaf-15rev/`, the paper library `turbinesFoam/articles/` and the OpenFAST checkout `refs/`).
Their locations are the main checkout and the `tip-pitch` worktree on the machine where the runs were made; adapt the
placeholders below. Both generators are read-only on the data roots, write only under `--out`, report a dataset that is not on
disk instead of substituting a number, and refresh the generated marker blocks of the section Markdown in place
(`--update-section`; running twice gives the same bytes). Both are tested on synthetic fixtures:

```sh
python3 -m pytest turbinesFoam/tests/reportPhaseVI turbinesFoam/tests/reportIEA -q
```

Phase VI (section 02; arguments as in 02, 2.11):

```sh
python3 turbinesFoam/validation/phaseVI/scripts/reportPhaseVI.py \
    --data-root <main checkout>/turbinesFoam/validation/phaseVI/runs \
    --out docs/validation-report/figures/phasevi \
    --update-section docs/validation-report/02-phasevi-validation.md
```

`--analysis-root` and `--experiment-root` default to the tracked analysis directory and the experiment archive of the worktree
that contains the script; `--chordwise-cases` defaults to `S5,S7,S9,S10,H7`; `--tables-only` skips the figures; `--strict`
exits 1 when a dataset is missing. `figures/phasevi/manifest.md` lists every dataset read.

IEA (section 03; arguments as in 03, 3.2, with the data roots written out; the `--data-root`, `--t19-root` and `--iea22-runs`
locations are those recorded in `figures/iea/data_availability.csv`):

```sh
python3 turbinesFoam/validation/iea15mw/scripts/report_iea.py \
    --data-root <main checkout>/turbinesFoam/validation/iea15mw \
    --out docs/validation-report/figures/iea/ \
    --t19-root <tip-pitch worktree>/turbinesFoam/validation/iea15mw/runs-t19 \
    --iea22-root turbinesFoam/validation/iea22mw \
    --iea22-runs <tip-pitch worktree>/turbinesFoam/validation/iea22mw/runs \
    --store turbinesFoam/validation/iea15mw/analysis/spanwise-references.csv \
    --update-section docs/validation-report/03-iea-numerical.md
```

`--store` is the tracked, corrected reference store of the report worktree; without it the store is read from the data root,
whose copy on the main checkout (branch `feat/phasevi-paper-yaw-pilot`) still holds the earlier `olaf-fvw` block until that branch
picks up the correcting commit.

`--iea22-root` is the tracked `turbinesFoam/validation/iea22mw` of the report worktree (it holds `analysis/`). `summary.json`
holds every scalar quoted in section 03; `figures/iea/data_availability.csv` lists the datasets found and those documented as
lost. Both commands are run from the repository root of the report worktree. The tools are registered in
`turbinesFoam/validation/tools/README.md`.
