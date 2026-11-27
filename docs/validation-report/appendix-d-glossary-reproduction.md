# Appendix D. Glossary, run labels, generator commands and data roots

Appendix common to the whole report. It collects what a reader needs to decode the text (symbols D.1, acronyms D.2, run labels D.3) and what is needed to regenerate the tables and figures (generator commands D.4, data roots D.5). Provenance of individual tables and figures is in App. B.1 (Section 2) and App. C.1 (Section 3); the history of the model definitions is in App. A.2.

## D.1 Symbols

| symbol | meaning | where defined |
| --- | --- | --- |
| $C_P$, $C_T$, $C_Q$ | rotor power, thrust and torque coefficients, normalised with $A=\pi R^2$ and the dynamic pressure of the free stream; in prose always $C_P$, $C_T$, $C_Q$ (the code columns `cp`, `ct`, `cq` appear only inside appendix tables) | §1.3.4 |
| $c_n$, $c_t$ | sectional force coefficients, made dimensionless with the local dynamic pressure. **Frame:** normal and tangential to the **chord line** in §1 and §2; normal and tangential to the **rotor plane** in §3.5 (the pair CCBlade provides; OLAF values are rotated into it) | §2.1, §3.5 |
| $c_m$ | sectional pitching-moment coefficient (measured, not compared) | Table 2.2 |
| $C_p$ (chordwise) | surface pressure coefficient at a tap or in the reconstruction (not the rotor power coefficient) | §2.8.1 |
| $C_l$, $C_d$ | lift and drag coefficients of the two-dimensional polar | §1.4.5 |
| $\alpha$, $\phi$ | angle of attack; inflow angle to the rotor plane | §1.4.3 |
| $\mathbf{U}$, $\mathbf{U}_{rel}$ | resolved CFD velocity; velocity relative to the element | §1.4.3 |
| $Re$ | chord Reynolds number; $Re_{ref}$ the declared reference of the polar | §1.4.4 |
| $\epsilon$ ($=\varepsilon$) | Gaussian projection width, $\eta_\epsilon\propto\exp[-(d/\epsilon)^2]$; §1 writes $\epsilon$, §2 and §3 write $\varepsilon$ | §1.4.6 |
| $\epsilon/c$ | projection width in chords; production values <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f --> (inboard) to <!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f --> (tip) on the Phase VI mesh | §1.4.6, Table 1.5 |
| $h$, $V$ | local cell size and cell volume, $h\simeq\sqrt[3]{V}$ | §1.4.6 |
| $m_f$ | mesh factor multiplying the mesh term of $\epsilon$ (`meshFactor`); 1 in the production definition | Table 1.2 |
| $\sigma$ | Gaussian width of the Trigaux near-tip table; $\sigma=c/4$ in the table used | §1.5.3 |
| $N$ | number of chordwise strips of the ASM ($N=5$) | §1.6.2 |
| $F_{Cl}$ | near-tip lift factor (Trigaux), acting on $C_l$ only | §1.5.3 |
| $f_e$ | end-effect factor (Glauert or Shen tip factor, hub loss), acting on $C_l$ only | §1.5 |
| $r$, $R$, $r_{hub}$, $D$ | local radius, rotor radius, hub-surface radius, rotor diameter ($D=2R$) | §1.3.4 |
| $\Omega$, $\lambda$ | rotor angular velocity; tip-speed ratio $\Omega R/U_\infty$ (TSR) | §1.3.4, §2.2.4 |
| $U$, $U_\infty$ | wind speed (free stream) | §2.2.2 |
| $P$, $Q$, $T$ | shaft power, shaft torque, thrust; $Q=P/\Omega$ so power and torque carry the same relative error | §2.1 |
| error, $dP$, $dT$ | $(\text{simulation}-\text{experiment})/\text{experiment}$ in %; the code column prefixes `d` (e.g. `dP`) appear in generated tables | §2.1 |
| pp | percentage points (difference of two errors in %) | §2.4.4 |
| $\delta_n$ | per-revolution drift $(C_{P,n}-C_{P,n-1})/C_{P,n-1}$ in %/rev at the last simulated revolution $n$ | §3.3.3 |
| mean of revolutions $a$–$b$ | the level used for a result, over the number of complete revolutions stated where it is used. "Asymptote (Aitken)" is a geometric extrapolation of the last three revolution means | §3.3.3 |

## D.2 Acronyms and abbreviations

| term | meaning |
| --- | --- |
| ABL | atmospheric boundary layer |
| ALM | actuator line model: one Gaussian-smeared body force per blade element |
| ASM | actuator surface model: the element force spread over $N=5$ chordwise strips with chord-averaged sampling. "ASM-mesh" (a force deposited on blade-surface nodes) was discarded and is not part of the report |
| BEM | blade-element momentum theory (annulus momentum balance); in Section 3 OpenFAST/AeroDyn run as steady BEM and CCBlade |
| BEM class | the references of Section 3 that are blade-element-momentum codes: OpenFAST/AeroDyn BEM, CCBlade and the WISDEM table (§3.1) |
| CCBlade | BEM code of [Ning2014], used as a numerical reference on the IEA 3.4 and 15 MW rotors |
| CFD | computational fluid dynamics |
| D&S | Dag–Sørensen induced-velocity tip correction [DagSorensen2020] |
| DBEMT | dynamic BEM theory (AeroDyn's time-lag model of the induction) |
| FSI | fluid–structure interaction |
| FVW | free vortex wake |
| IEA 3.4 MW, IEA 15 MW, IEA 22 MW | IEA Wind 3.4-130-RWT [Bortolotti2019], 15-240-RWT [Gaertner2020] and 22-280-RWT [Zahle2024] reference rotors; RWT = reference wind turbine |
| LES | large-eddy simulation |
| LSSTQCOR, ROTPOW, EAEROTH, EAERORFB | UAE channel names: corrected low-speed-shaft torque, rotor power, aerodynamic thrust, blade-1 aerodynamic root flap moment (Table 2.2) |
| OLAF | the OpenFAST free-vortex-wake module [OpenFAST-OLAF]; "reported", "from loads" (shaft-derived on the 15 MW rotor) and "force-integrated" are the three OLAF $C_P$/$C_T$ values of Table 3.5, defined in §3.1 (`RtFldCp`/`RtFldCt` are the OpenFAST rotor-field output channels) |
| OpenFAST, AeroDyn | NREL aero-servo-elastic code and its blade-element aerodynamics module [OpenFAST-AD]; `UA_Mod` selects the unsteady-airfoil model, `Wake_Mod` the wake model |
| OSU | Oregon State University, source of the S809 polar measured at $Re=10^6$ |
| production definition | the Phase VI configuration of Table 1.2: velocity sampled at the element (point sampling) and the near-tip correction on. The IEA sets of runs are named in Table 3.2: "IEA configuration" (ring sampling, no near-tip correction), "ring sampling with the near-tip correction" and the production definition |
| RA | rotational augmentation (3-D stall-delay models: Du–Selig [DuSelig1998], Chaviaropoulos–Hansen [ChaviaropoulosHansen2000]) |
| RANS, URANS | (unsteady) Reynolds-averaged Navier–Stokes; the solver of Sections 2 and 3 is URANS with $k$–$\omega$ SST |
| reference interval; over the top, over the bottom | the interval spanned by the values of one class of references at the CFD operating point; a deviation is 100 (case − end)/end at the highest value (over the top) or the lowest (over the bottom), see §3.1 |
| rev | rotor revolution; "20 rev" a run of 20 revolutions |
| S809 | NREL airfoil of the Phase VI blade |
| SOWFA | NREL Simulator fOr Wind Farm Applications, an OpenFOAM actuator line code (Churchfield et al.) |
| S, H (sequences) | Phase VI sequence S (five-hole probes removed, holes plugged) and H (probes in place); case names such as S7 mean "sequence S at 7 m/s"; I, T, U, J are the pitch sequences (not used here) |
| TSR | tip-speed ratio $\lambda=\Omega R/U_\infty$ |
| UAE | NREL Unsteady Aerodynamics Experiment; "Phase VI" its two-bladed-rotor campaign in the NASA Ames test section [Hand2001] |
| WISDEM | NREL systems-engineering tool; its published performance table is one numerical reference of Section 3 |
| XFOIL | viscous–inviscid panel code that generated the S809 pressure table of §2.8.1 |

## D.3 Run labels

The body names runs by descriptive labels. This table maps each label to the name in the data and in earlier campaign notes. Model-definition labels are explained in Table 1.4 and App. A.2.

**Phase VI** (labels follow App. B.2, Table B.3):

| label in the body | name in the data |
| --- | --- |
| production matrix, ALM | `analysis-extension-m20-r20`; run directories `alm-U<speed>-coarse-seq<S\|H>-var-tip-pitch-dag-sorensen-total-neartip-m20-r20` |
| production matrix, ASM | `analysis-extension-m20-r20-asm` (directories `asm-…`) |
| averaging window revolutions 4–12 | `analysis-extension` |
| the retained earlier definitions (Table 2.19) | `ab-results-20261022` (v1.2); `t16t17-20261111` and `v13-matrix-compare` (v1.3 and v1.4 at revolutions 4–12) |
| projection-width study (Table 2.18) | `analysis/p14` (`alm-hubfix`, `asm-mf0p5`, `asm-mf1`, `asm-mf2`, `asm-mf4`) |
| ASM chordwise deposition runs | `analysis/asm-v14-cpshape` (`H7-uniform`, `H7-cpshape`, `H7-cpshape-nc10`) |

**IEA 3.4, 15 and 22 MW** (full table with directories and libraries: App. C.1, Table C.1):

| label in the body | short run name (keys of `summary.json`, campaign notes) |
| --- | --- |
| mesh M0 (uniform D/32), M1 (D/48), M2 (D/64) | `m0`, `m1`, `m2` |
| mesh M3 (snappy refinement, 3.45 M cells); the "L2" mesh of earlier notes | `m3` |
| ALM, Glauert tip, 20 rev | `m3` (same directory as mesh M3, revolutions 1–20) |
| ALM, Glauert tip, continuation (revs 21–23) | `ctrl` |
| ALM, D&S tip, continuation (revs 21–23) | `ds_cont` |
| ALM, Glauert tip + rotational augmentation, 20 rev | `ra` |
| ASM, Glauert tip, 20 rev | `asm_g` |
| ASM, D&S tip, superseded library | `asm_ds_pre` |
| ALM, D&S tip, 20 rev | `t19_alm` |
| ASM, D&S tip, 20 rev | `t19_asm` |
| ALM, D&S tip, nacelle on / off (revs 24–26) | `nac_on`, `nac_off` |
| finest mesh (snappy, 0.94 m) and its half-time-step check | "L3" / "M4" and "M5" in earlier notes; defined, never launched |
| IEA-22 ALM, D&S tip, IEA configuration (earlier run, App. C.8) | `iea22mw-l2-ds` |
| **Three-rotor runs (v1.4)**: IEA 3.4/15/22 MW, ALM and ASM, ring sampling with the near-tip correction and the production definition (point sampling), 20 rev (§3.7) | `turbinesFoam/validation/iea{34,15,22}mw/runs-v14/` in the report worktree (15 MW ring pair: `20rev-{alm,asm}-v14`); rendered and submitted with each package's `scripts/slurm/v14-20rev.slurm`, 8–15 h each on 96 ranks; Slurm jobs listed in `odd/tasks/validation-report.md` L14, L16 |

## D.4 Generator commands

All tables, figures and inline generated values of the report are written by three generators that read run outputs and reference data **untracked and outside the repository checkout** (D.5): the Phase VI generator (Section 2, Appendix B), the IEA generator (Section 3, Appendix C) and the overview generator (README, Sections 1 and 4, this appendix), which reads the *outputs* of the first two (`figures/phasevi`, `figures/iea`) and, for the cost table only, the solver logs. All three are read-only on the data roots, write only under `--out`, report a dataset that is not on disk instead of substituting a number, and refresh the marker blocks (HTML comments of the form `BEGIN table:NAME` ... `END table:NAME` and `BEGIN value:PATH|FMT` ... `END value:PATH|FMT`) of the Markdown files named by `--update-section`; the overview generator resolves `phasevi/...`, `iea/...` and `overview/...` paths. A second run gives the same bytes. **Run the Phase VI and IEA generators first, then the overview generator.** Run every command from the repository root of the report worktree; replace `<main checkout>`, `<tip-pitch worktree>` and `<openfast env>` by the roots of D.5. Every Python command on the login node needs `LD_PRELOAD=/usr/lib64/libz.so.1`, because the module's `libz` pulls in a library the login node lacks.

**The Spanish files are refreshed by the same commands**: every `--update-section` is given once for the English file and once for its translation in `es/` (the marker blocks are byte-identical in the two languages), so the numbers of the two versions cannot drift. A file whose marker names a table the generator no longer writes makes the command fail.

Tests (synthetic fixtures, no run data):

```sh
python3 -m pytest turbinesFoam/tests/reportPhaseVI turbinesFoam/tests/reportIEA turbinesFoam/tests/reportOverview -q
```

Phase VI (Section 2 and App. B). `--strict` exits 1 when a dataset is missing; `--chordwise-cases` defaults to `S5,S7,S9,S10,H7`; `--tables-only` skips the figures; `--analysis-root` and `--experiment-root` default to the tracked analysis directory and the experiment archive of the worktree that holds the script. **`--archive-root` and `--openfast-env` are needed to reproduce the committed numbers**: the first is the UAE6 archive with the raw 30-s records (`parquet/`, `manifest.csv`) behind the experimental uncertainty of §2.2.3 (its default, `<data root>/../../../articles/uae6`, is the same directory when `--data-root` is in the main checkout); the second is the OpenFAST prefix whose `bin/aerodyn_driver` computes the blockage sensitivity, and without it the blockage bound falls back to the U³ / U² estimate and the quoted numbers change:

```sh
python3 turbinesFoam/validation/phaseVI/scripts/reportPhaseVI.py \
    --data-root <main checkout>/turbinesFoam/validation/phaseVI/runs \
    --archive-root <main checkout>/turbinesFoam/articles/uae6 \
    --openfast-env <openfast env> \
    --out docs/validation-report/figures/phasevi \
    --update-section docs/validation-report/02-phasevi-validation.md \
    --update-section docs/validation-report/appendix-b-phasevi.md \
    --update-section docs/validation-report/es/02-phasevi-validation.md \
    --update-section docs/validation-report/es/appendix-b-phasevi.md \
    --strict
```

`figures/phasevi/manifest.md` lists every dataset read, any missing dataset and the figure titles; `figures/phasevi/summary.json` holds the scalars the overview generator reads.

IEA (Section 3 and App. C). `--update-section` is repeatable and writes every file or none. **The IEA generator takes four `--update-section` files, Section 3 and Appendix C in each language.** `--store` is the tracked, corrected reference store of the report worktree (its `olaf-fvw` block is the 15-revolution OLAF run, App. C.7); without it the store is read from `<data-root>/analysis/spanwise-references.csv`. `--iea22-root` is the tracked `turbinesFoam/validation/iea22mw` of the report worktree:

```sh
python3 turbinesFoam/validation/iea15mw/scripts/report_iea.py \
    --data-root <main checkout>/turbinesFoam/validation/iea15mw \
    --out docs/validation-report/figures/iea/ \
    --t19-root <tip-pitch worktree>/turbinesFoam/validation/iea15mw/runs-t19 \
    --iea22-root turbinesFoam/validation/iea22mw \
    --iea22-runs <tip-pitch worktree>/turbinesFoam/validation/iea22mw/runs \
    --iea34-root turbinesFoam/validation/iea34mw \
    --v14-iea15 turbinesFoam/validation/iea15mw/runs-v14 \
    --store turbinesFoam/validation/iea15mw/analysis/spanwise-references.csv \
    --update-section docs/validation-report/03-iea-numerical.md \
    --update-section docs/validation-report/appendix-c-iea.md \
    --update-section docs/validation-report/es/03-iea-numerical.md \
    --update-section docs/validation-report/es/appendix-c-iea.md
```

`figures/iea/summary.json` holds every scalar quoted in Section 3; `figures/iea/data_availability.csv` lists the datasets found and those documented as lost. The three-rotor runs (D.3) are read with `--iea34-root` and `--v14-iea15` (§3.7); a case still running is rendered "pending" and is filled in by a plain rerun.

Overview (README, Sections 1 and 4, this appendix). It writes the cost, budget, validity and projection-width tables and figures of `figures/overview/` and the scalars `figures/overview/summary.json`. `--blade-table` defaults to the tracked blade tables of the three rotors; `--tables-only` skips the figures. The cost table reads the solver logs (`--phasevi-runs`, `--iea-runs`, `--olaf-log`); without them it reuses the per-run record `figures/overview/run_cost.csv` of the last run that had them, and without that record it writes no cost table:

```sh
python3 turbinesFoam/validation/tools/report_overview.py \
    --phasevi-dir docs/validation-report/figures/phasevi \
    --iea-dir docs/validation-report/figures/iea \
    --out docs/validation-report/figures/overview \
    --phasevi-runs <main checkout>/turbinesFoam/validation/phaseVI/runs \
    --iea-runs iea34=turbinesFoam/validation/iea34mw/runs-v14 \
    --iea-runs iea15=turbinesFoam/validation/iea15mw/runs-v14 \
    --iea-runs iea22=turbinesFoam/validation/iea22mw/runs-v14 \
    --olaf-log iea34=turbinesFoam/validation/iea34mw/runs/iea34mw-olaf-dp/run.log \
    --olaf-log iea15=<main checkout>/turbinesFoam/validation/iea15mw/reference/olaf-15rev/run_olaf.log \
    --olaf-log iea22=<tip-pitch worktree>/turbinesFoam/validation/iea22mw/runs/iea22mw-olaf-dp/run.log \
    --update-section docs/validation-report/README.md \
    --update-section docs/validation-report/01-models.md \
    --update-section docs/validation-report/04-validity-and-conclusions.md \
    --update-section docs/validation-report/appendix-d-glossary-reproduction.md \
    --update-section docs/validation-report/es/README.md \
    --update-section docs/validation-report/es/01-models.md \
    --update-section docs/validation-report/es/04-validity-and-conclusions.md \
    --update-section docs/validation-report/es/appendix-d-glossary-reproduction.md
```

Reference check. `report_refs.py` fails on a section, table, figure or appendix reference whose heading or caption does not exist, on a label defined twice, and on a bibliography key that is cited but not defined or defined but never cited; it reads the Spanish files the same way. `--index` prints, for every key of `references.md`, the files that cite it:

```sh
python3 turbinesFoam/validation/tools/report_refs.py docs/validation-report
python3 turbinesFoam/validation/tools/report_refs.py docs/validation-report/es
```

Never edit inside a marker block by hand; change the generator and regenerate. Figures are changed in the generator, never as image edits. The tools are registered in `turbinesFoam/validation/tools/README.md`.

## D.5 Data roots

Run outputs are untracked and live outside the report worktree. `<main checkout>` is `/scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins`; `<tip-pitch worktree>` is `<main checkout>/.worktrees/tip-pitch`.

| data | location |
| --- | --- |
| Phase VI production matrix and analysis outputs | `<main checkout>/turbinesFoam/validation/phaseVI/runs/` (`analysis-extension-m20-r20`, `analysis-extension-m20-r20-asm`, `analysis-extension`, `ab-results-20261022`, `t16t17-20261111`, `v13-matrix-compare`) |
| Phase VI tracked analysis (BEM S curve, projection-width study, ASM deposition) | `turbinesFoam/validation/phaseVI/analysis/` of the report worktree |
| Phase VI experiment tables | `turbinesFoam/validation/phaseVI/data/experiment/uae6-archive/` of the report worktree (extraction documented in its `PROVENANCE.md`; dataset [UAE6data]) |
| Phase VI runs outside the main checkout (retained earlier definitions) | `<tip-pitch worktree>/turbinesFoam/validation/phaseVI/{runs-t5,runs-t5-fix,runs-t20,analysis/*}` and the run worktrees `.worktrees/{g1,g2,g3,v13,v14,v14b,v15,v15b}-runs` |
| IEA-15 mesh series and Glauert-tip runs | `<main checkout>/turbinesFoam/validation/iea15mw/runs/` |
| IEA-15 D&S 20-revolution runs | `<tip-pitch worktree>/turbinesFoam/validation/iea15mw/runs-t19/` |
| IEA-15 OpenFAST/OLAF/BEM references | `<main checkout>/turbinesFoam/validation/iea15mw/reference/` (`olaf-15rev`, `bem-15rev`) |
| IEA-15 reference store, blade table, polars | `turbinesFoam/validation/iea15mw/analysis/spanwise-references.csv`, `data/iea15mw_blade.csv`, `data/polars/` (tracked) |
| UAE6 raw 30-s records and manifest (experimental uncertainty, `--archive-root`) | `<main checkout>/turbinesFoam/articles/uae6/` (`parquet/`, 839 files, `manifest.csv`; untracked) |
| OpenFAST prefix for the blockage estimate (`--openfast-env`) | `<openfast env>` = `/scratch/leahk/eduardo.donestevez/openfast-5.0.0-dp` (`bin/aerodyn_driver`, OpenFAST v5.0.0, double precision) |
| solver logs of the production runs (cost table) | Phase VI: `<main checkout>/turbinesFoam/validation/phaseVI/runs/{alm,asm}-U*-m20-r20/log.pimpleFoam`; IEA: `turbinesFoam/validation/iea{34,15,22}mw/runs-v14/*/log.pimpleFoam` of the report worktree; the per-run record `figures/overview/run_cost.csv` is committed |
| OpenFAST OLAF run logs (cost table) | 3.4 MW: `turbinesFoam/validation/iea34mw/runs/iea34mw-olaf-dp/run.log` of the report worktree; 15 MW: `<main checkout>/turbinesFoam/validation/iea15mw/reference/olaf-15rev/run_olaf.log`; 22 MW: `<tip-pitch worktree>/turbinesFoam/validation/iea22mw/runs/iea22mw-olaf-dp/run.log` |
| IEA-22 runs and references | `<tip-pitch worktree>/turbinesFoam/validation/iea22mw/runs/`; tracked `turbinesFoam/validation/iea22mw/analysis/` |
| three-rotor (v1.4) runs, 3.4/15/22 MW | `turbinesFoam/validation/iea{34,15,22}mw/runs-v14/` of the report worktree |
| paper library, reference registry, OpenFAST checkout | `<main checkout>/turbinesFoam/articles/`, `REFERENCES.md`, `refs/openfast/` (untracked; OpenFAST v5.0.0) |

Datasets not on disk are listed by the generators (`figures/phasevi/manifest.md`, `figures/iea/data_availability.csv`) and are never substituted; App. B.2 and C.2 state which were lost.
