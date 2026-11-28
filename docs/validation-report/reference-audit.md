# Reference audit (internal)

Internal metadata of [references.md](references.md): where each source is held, whether it has an entry in the root `REFERENCES.md`, and what was verified against the text. A working file, not part of the report body and not listed in the README.

## Conventions

- Keys are those of the repository registry `REFERENCES.md` where the work is there (code comments cite the same key); the other keys follow the same `AuthorYear` pattern.
- **Library** is the paper library `turbinesFoam/articles/` (untracked, outside the repository checkout). **Registry** says whether the work has an entry in the root `REFERENCES.md`.
- **Checked** records what the section authors verified against the PDF text; an empty field means the work was cited from its bibliographic data or from a secondary source and its content was not re-read. Items marked "not verified" could not be checked.
- Where a key is cited is not recorded here: `python3 turbinesFoam/validation/tools/report_refs.py docs/validation-report --index` prints, for every key of `references.md`, the files that cite it, and the same tool without `--index` fails on a key that is cited but not defined or defined but never cited.
- Paths under `refs/openfast/docs/` refer to the OpenFAST documentation of the reference checkout used for the OpenFAST/OLAF runs (untracked): `refs/openfast/docs/source/user/aerodyn/{theory,input,theory_ua,introduction,modeling}.rst` for [OpenFAST-AD] (OpenFAST v5.0.0, commit 2895884) and `refs/openfast/docs/source/user/aerodyn-olaf/{OLAFTheory,Introduction}.rst` for [OpenFAST-OLAF]. The dataset [UAE6data] is extracted as documented in `turbinesFoam/validation/phaseVI/data/experiment/PROVENANCE.md`.
- Key harmonisation applied to the sections (old key -> canonical key): `OpenFASTdocs`, `OpenFAST-AeroDyn-docs` -> `OpenFAST-AD`; `OpenFAST-OLAF-docs` -> `OpenFAST-OLAF`; `Ning2013` -> `Ning2014` (same paper, *Wind Energy* 17, DOI 10.1002/we.1636; the PDF is named `ning2013.pdf`). `Trigaux2024` (journal paper) and `Trigaux2024Thesis` (PhD thesis) are two different works and stay separate.

## Bibliographic flags (entries marked † in references.md)

Details removed from the reader entry because they were not verified: [MartinezTossas2023] volume; [Caprace2019] volume and pages (from `odd/tasks/tip-model-analysis.md` L7, not re-verified in the PDF); [YangSotiropoulos2018] volume and pages; [OuakkiArbaoui2023] authors' initials, volume and pages; [Ning2014] volume and pages (that CCBlade implements the method is the author's description in the repository recipe, not checked in the paper text); [Muscari2024] author list as printed on the title page, not re-verified in full; [Gaertner2020] the PDF file name matches the report number, content not re-checked; [Bachant2016] Zenodo DOI not verified. [Zormpa2024] carries the online year in the key (issue 28:e2965, 2025). [Zahle2024]: no matching file in the library listing at the time of writing; the IEA-22 set-up follows the registry entry and the repository case notes.

## Entries

### 1. Actuator line method: projection, smoothing and validation

- **[Troldborg2008]** Library: `niels_troldborg.pdf`, `Thesis.pdf`. Registry: no. Checked: $\epsilon=2\Delta r$ choice, Sec. 3.2.
- **[Jha2014]** Library: `sol_136_03_031003.pdf`. Registry: yes. Checked: Sec. 2.1 (Eqs. 2-3, point sampling at the element centre), Sec. 3.3 ($\epsilon/c=0.25$, $\epsilon/\Delta_{grid}\gtrsim4$), Eq. 9.
- **[Churchfield2017]** Library: `67611.pdf`. Registry: no. Checked: point sampling as the common practice, isotropic Gaussian of fixed width, Phase VI application.
- **[MartinezTossas2017]** Library: `Wind Energy - 2017 - Martínez-Tossas - Optimal smoothing length scale ….pdf`. Registry: no. Checked: optimum $0.14c$ for a symmetric airfoil; drag-force nonlinearity relation (Eqs. 19-21).
- **[MartinezTossas2019]** Library: `Sci-Hub. _ ,.pdf`. Registry: no.
- **[MartinezTossas2023]** Library: `Wind Energy - 2023 - Martínez-Tossas - Generalized ….pdf`. Registry: yes (not implemented).
- **[Caprace2019]** Library: `main_AIAA.pdf` (preprint). Registry: no. Volume and pages come from `odd/tasks/tip-model-analysis.md` L7 and were not re-verified in the PDF.
- **[MeyerForsting2019]** Library: `wes-4-369-2019.pdf`. Registry: yes (not implemented). Checked: abstract.
- **[Kleine2023]** Library: `non-iterative-vortex-based-smearing-correction-….pdf`, `2206.05448v3.pdf`. Registry: yes (not implemented). Checked: abstract.
- **[Mohammadi2024]** Library: `Mohammadi2024_actuator-sector-model-parametric.pdf`. Registry: yes (cited in `odd/` analysis notes only). Checked: Shen/Glauert corrections applied to lift and drag coefficients; SOWFA root loss; Eqs. 7-9. The SOWFA ALM description of the report rests on this paper (see *Missing from library*, item 2).
- **[Liu2022]** Library: `Wind Energy - 2022 - Liu ….pdf`. Registry: no. Checked: turbinesFoam functions adapted from SOWFA.
- **[Yu2018]** Library: `applsci-08-00434.pdf`. Registry: no. Checked: SOWFA description and turbinesFoam lineage.
- **[Santoni2024]** Library: `energies-17-00753.pdf`. Registry: no. Checked: abstract, mean power discrepancy 0.3 %.
- **[Bachant2016]** Library: no PDF recorded. Registry: yes.

### 2. Velocity sampling

- **[Xie2021]** Library: `Wind Energy - 2021 - Xie ….pdf`. Registry: no.
- **[Muscari2024]** Library: `Wind Energy - 2024 - Muscari ….pdf`. Registry: no. Author list as printed on the title page, not re-verified in full.
- **[Zormpa2024]** Library: `Wind Energy - 2024 - Zormpa ….pdf`. Registry: yes (volume not retrieved there). The key carries the online year.
- **[Jost2018]** Library: `Wind Energy - 2018 - Jost ….pdf`. Registry: no. Checked: abstract.

### 3. Tip and end-effect corrections

- **[Shen2005]** Library: `Wind Energy - 2005 - Shen - Tip loss corrections ….pdf`. Registry: yes. Checked: $c_1\approx0.125$, $c_2=21$, shift 0.1 (Eq. 26).
- **[DagSorensen2020]** Library: `Wind Energy - 2019 - Dağ - A new tip correction ….pdf`. Registry: yes. Checked: Eqs. 15, 17-19, 21-27, wake of two revolutions at 2$^\circ$.
- **[Trigaux2024]** Library: PDF absent (content as Ch. 3 of [Trigaux2024Thesis]). Registry: yes (thesis eqs. 3.17-3.31, App. C).
- **[Trigaux2024Thesis]** Library: `thesis_FTrigaux_2024.pdf`. Registry: mentioned as companion of [Trigaux2024] (title/handle not verified there). Checked: Eqs. 3.17-3.18, 3.22-3.23, 3.29-3.32, App. C Tables C.2-C.3, the "not sufficient" statement of the Ch. 3 introduction.
- **[GlauertPrandtl]**  Prandtl-type tip and hub loss factor used as `endEffectsModel Glauert`; the primary source is not identified (`REFERENCES.md`: not verified). Library: none. Registry: yes. In the report it is reached through [Shen2005] and [Moriarty2005].

### 4. Actuator surface

- **[Massie2019]** Library: `Oura Barba P - An actuator surface ....pdf`. Registry: yes. Checked: Eq. 13 and the $\epsilon$ sentence; force "distributed evenly across the actuator points describing the chord-line".
- **[YangSotiropoulos2018]** Library: `1702.02108v4.pdf`. Registry: yes. Checked: Eqs. 4-8, 17-18.
- **[Shen2007]** Library: `proceeding_shen.pdf`. Registry: no. Checked: Sec. 3.2 empirical chordwise force distribution from XFOIL pressure differences.
- **[Kim2015]** Library: `1-s2.0-S0960148114007162-main.pdf`. Registry: no. Checked: abstract.

### 5. Rotational augmentation, dynamic stall and airfoil data

- **[DuSelig1998]** Library: none. Registry: yes. Equations used as transcribed in [OuakkiArbaoui2023].
- **[ChaviaropoulosHansen2000]** Library: none (see *Missing from library*, item 5). Registry: yes (constants a = 2.2, h = 1, n = 4).
- **[BurgosTafur2020]** Library: `Sci-Hub. _ 2,.pdf`. Registry: yes. Checked: abstract (Chaviaropoulos–Hansen baseline).
- **[OuakkiArbaoui2023]** Library: `JRSE22-AR-00883-1d.pdf`. Registry: cited there as the secondary source of the Lindenburg equations.
- **[LeishmanBeddoes1989]** Library: none. Registry: yes (equation numbers not itemised in the code).

### 6. BEM, AeroDyn, OLAF and OpenFAST

- **[Moriarty2005]** Library: `36881.pdf`. Registry: no. Checked: Prandtl tip-loss Eqs. 7-8.
- **[Ning2014]** Library: `ning2013.pdf`. Registry: no. That CCBlade implements this method is the author's description in the repository recipe, not checked in the paper text.
- **[OpenFAST-AD]** Library: none (documentation of the reference checkout). Registry: added (see `REFERENCES.md`, "Reference codes"). Checked: BEM formulation after [Ning2014], `TipLoss`/`HubLoss`, `Skew_Mod`, DBEMT, `UA_Mod`, "Steady BEM" and `Wake_Mod`.
- **[OpenFAST-OLAF]** Library: none. Registry: added (see `REFERENCES.md`, "Reference codes"). Checked: lifting-line circulation, $C_l$-based iteration, Lagrangian filaments, regularisation, vortex lattice and wake panels.
- **[Shaler2020]** Library: none (the OpenFAST documentation is used instead, see *Missing from library*, item 7). Registry: yes.

### 7. Experiment and reference turbines

- **[Hand2001]** Library: `29955.pdf`. Registry: yes. Checked: pitch definition (p. 20), S809 airfoil.
- **[UAE6data]** Library: none. Registry: added.
- **[Bortolotti2019]** Library: no matching file in the library listing at the time of writing. Registry: no; authors, title, report number and OSTI ID 1529216 checked against the OSTI record (osti.gov/biblio/1529216) on 2026-11-26.
- **[Gaertner2020]** Library: `75698.pdf` (file name matches the report number; content not re-checked here). Registry: yes.
- **[Zahle2024]** Library: no matching file in the library listing at the time of writing. Registry: yes.

### 8. Numerical studies on the IEA 15 MW rotor

- **[Miroux2024]** Library: `Msc_thesis_Mathis_Miroux_final_draft.pdf`. Registry: no. Thesis table 4.5 used; aerodynamics with the turbinesFoam package (p. 4).
- **[Yi2026]** Library: `Aerodynamic modeling and wake characterization of a 15-MW offshore wind turbine_ Insights from blade….pdf`. Registry: no.
- **[deOliveira2023]** Library: `OMAE2023_105084_DRAFT_CFD_INVESTIGATION_OF_THE_IEA_OFFSHORE_15_MW__Corrected_Version_.pdf`. Registry: no. Section 4.1 used.

## Needed for positioning, not yet cited

These works are needed to place the results in the literature (spec S5; §2.6.2, §4.8 item 3). They are **not cited** in the report and **not listed with a DOI**, because neither a PDF in `turbinesFoam/articles/` nor a verified entry in `REFERENCES.md` exists for them (the registry records Simms2001, Somers1997, Ramsay1995 and the Bachant2016 Zenodo DOI as "not verified").

1. **Sørensen and Shen (2002)**, "Numerical modeling of wind turbine wakes", *J. Fluids Eng.* (bibliographic details to be confirmed): the original actuator line paper; the report reaches it second-hand through [Jha2014] and [Churchfield2017].
2. **Simms et al. (2001)**, the NREL blind comparison of Phase VI predictions: not in `articles/`; the registry marks it "not verified". Needed to judge where the −3.7 % mean power error at 5–7 m/s and the stalled errors rank among published predictions.
3. **Published Phase VI CFD and actuator-line computations** over 5–25 m/s (power curves for sequence S) and the **Phase VI tunnel-blockage literature**: open searches.

## Missing from library

Works that the report relies on, or that a reader will expect, whose PDF is not in `turbinesFoam/articles/`. This list, together with §3.10 and §4.8, is the input to the publication-gap analysis (spec S5).

1. **Churchfield et al. (2012)**, "A Large-Eddy Simulation of Wind-Plant Aerodynamics", AIAA 2012-537 (DOI 10.2514/6.2012-537): the SOWFA actuator line description; taken from the reference list of [Mohammadi2024]; no claim of §1.7 rests on it directly. A SOWFA user manual or the NREL SOWFA documentation would also be useful for the dynamic-stall and tower/nacelle models of SOWFA, which the library sources do not cover.
2. **Trigaux et al. (2024), JFM 989, A1** = [Trigaux2024]: PDF absent; its Ch. 3 content is in [Trigaux2024Thesis].
3. **Prandtl and Glauert (1935)** = registry key `GlauertPrandtl` (`endEffectsModel Glauert`): primary source not identified (`REFERENCES.md`: not verified); reached through [Shen2005] and [Moriarty2005]. The key is not cited in the report text, hence not in references.md.
4. **Chaviaropoulos and Hansen (2000)**, **Du and Selig (1998)**, **Lindenburg (2004)** (registry key `Lindenburg2004`, ECN-RX--04-131) and **Leishman and Beddoes (1989)**: registry entries only, no PDFs; the rotational-augmentation and dynamic-stall equations were not re-verified against the originals (Du–Selig through [OuakkiArbaoui2023]).
5. **Ramsay et al. (1995)** (NREL/TP-442-7817) and **Somers (1997)** (NREL/SR-440-6918), the S809 airfoil and OSU polar sources: listed as not verified in `REFERENCES.md`.
6. **Shaler, Branlard, Platt (2020)** = [Shaler2020] (NREL/TP-5000-75959): the OpenFAST documentation ([OpenFAST-OLAF]) is used instead.
7. **Zahle et al. (2024)** = [Zahle2024]; **Bachant, Goude, Wosnik (2016)** = [Bachant2016] (the turbinesFoam software paper; no PDF recorded); **UAE Phase VI data** = [UAE6data] (a dataset, archived under `turbinesFoam/validation/phaseVI/data/experiment/`).

## Entries checked at abstract level only

[MeyerForsting2019], [Kleine2023], [Santoni2024], [Jost2018], [Kim2015] and [BurgosTafur2020] were checked against the abstract only. The report may quote from them only: [Kleine2023] that the uncorrected formulation "overestimates the forces near the tip" (abstract); [Santoni2024] the mean actuator line versus actuator surface power discrepancy of 0.3 % (abstract); [Kim2015] that the improved surface method is reported to remove the need for a tip-loss correction (abstract); [BurgosTafur2020] the Chaviaropoulos–Hansen baseline and the Phase VI inboard $C_p$ comparison as stated in §2.6.2; [Jost2018] only that the angle of attack extracted from resolved flow depends on the extraction method (§1.4.3); [MeyerForsting2019] only as a vortex-based tip/smearing correction. Nothing beyond these statements has been verified.
