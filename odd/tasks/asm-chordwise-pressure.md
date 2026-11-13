# ASM chordwise pressure distribution (A: reconstruction, then B: deposition)

Give the actuator models a chordwise pressure distribution usable for FSI, general for any airfoil, validated against the NREL Phase VI pressure taps.
Branch `feat/v13-adoption-asm`, worktree `.worktrees/tip-pitch`. Context: `odd/tasks/phasevi-validation-extension.md` L10.

## Specs

- S1 (L1, L2): "aplicar esas correcciones de la version 1.4 al ASM y ver como se comporta". ASM v1.4 (variant `tip-pitch-dag-sorensen-neartip`) at S7 and H7, compared with ALM v1.4 and the experiment (comparePhaseVI r3, summarizeSpanwise).
- S2 (L2, L3): "el objetivo es que con ASM si obtendremos la presion distribuida sobre el perfil"; "cual es la solucion mas fisicamente correcta y general para cualquier perfil aerodinamicos? estamos validando contra estos datos experimentales pero los casos de analisis real no serian solo para esta turbina". Per-airfoil tables Cp_upper(x/c) and Cp_lower(x/c) versus alpha (and Re) from a 2D viscous-inviscid panel method (XFOIL class), generated from airfoil coordinates like the polars; never from the Phase VI taps (they stay an independent validation).
- S3 (L4, option A): reconstruction: per element, interpolate the table at the element effective alpha (and Re), scaled so the integrated normal coefficient equals the element cn; output Cp_upper/Cp_lower per chord station (post-processing first, no flow change). Validate against the 22 taps per station at r/R 0.30/0.47/0.63/0.80/0.95 (raw archive `turbinesFoam/articles/uae6/`, channels.csv, parquet, main checkout only). Deep stall flagged as outside validity.
- S4 (L4, option B, decided after S3 evidence): deposit the tabulated chordwise shape in the ASM strips instead of the uniform split (`actuatorSurfaceElement.C:136`).

## Tasks

- T1 (S1): ASM v1.4 S7 11734007, H7 11734008 (sequana_cpu_long, frozen .worktrees/g3-runs 38cbe0f, LIB_DIR runs/lib-neartip-6f27aad); then compare. Route: inline (Slurm). Commit: -
- T2 (S2): choose and install the 2D solver (XFOIL build or a Python equivalent such as mfoil), generate S809 Cp tables (Re 1M, alpha range of the polar), tool + tests. Route: writer. Done: XFOIL 6.99 DP headless (.tools/xfoil, install_xfoil.sh), airfoil_cp_table.py, S809 Re1M table 57/61 alphas converged; XFOIL cl 0.04-0.09 above OSU polar (used as shape); 8 tests GREEN, RED not observed (test-after). Commit: 110debf
- T3 (S3): experiment chordwise Cp extractor from the parquet archive (tap x/c from channels.csv descriptions, qnorm normalisation), per sequence/speed/station. Done: channels are already Cp (not Pa); 13750 rows, 125 points; tap cn integral matches committed cn to 5e-5; 11 tests RED->GREEN. Commit: 7be0311
- T4 (S3): reconstruction tool (element alpha/Re/cn -> Cp_upper/lower) + comparison vs T3 for the attached v1.4 runs. Done: compareChordwiseCp.py, 21 runs, 9 tests RED->GREEN; results L5. Commit: see L5
- T5 (S4): owner decision on deposition with T4 evidence. Commit: -

## Log

- L1 (owner, 2026-11-13): "bien mientras esperamos vamos a aplicar esas correcciones de la version 1.4 al ASM y ver como se comporta, el objetivo es que con ASM si obtendremos la presion distribuida sobre el perfil"
- L2 (agent): v1.4 corrections live in the shared actuatorLineElement base, so the ASM inherits them; ASM chordwise load is uniform over 5 strips, so no pressure distribution exists today. Experiment taps: 22 per primary station. No XFOIL installed.
- L3 (owner): "cual es la solucion mas fisicamente correcta y general para cualquier perfil aerodinamicos? estamos validando contra estos datos experimentales pero los casos de analisis real no serian solo para esta turbina"
- L4 (owner): chose "A primero, despues B" (tabulated viscous-inviscid Cp per airfoil; reconstruction and validation first, deposition decided afterwards).
- L5 (agent, 2026-11-13): T4 result over 21 attached ALM v1.4 runs (105 stations). Mean RMS dCp upper/lower, alpha-scaled reconstruction: 0.30 0.31/0.20, 0.47 0.27/0.20, 0.63 0.17/0.12, 0.80 0.10/0.10, 0.95 0.14/0.19; |x_cp/c error| 0.04/0.03/0.01/0.01/0.03; suction-peak error 0.46/0.45/0.22/0.16/0.15. Table scale cn_sim/cn_int 0.71-0.91 (XFOIL above OSU). Pure-table baseline (experimental cn) is not better than the ALM-driven reconstruction, worse inboard: the residual error is 2D-table shape vs rotating 3D flow (inboard suction overpredicted at x/c 0.05-0.4 at r/R 0.30), not the element load. H7 figure: 0.47-0.80 match taps closely. Out of validity: U10 r/R 0.30/0.47 (alpha 17-20 deg, RMS 1.1-2.5) and U8 inboard (experiment cn 1.1-1.15 from 3D stall delay). Outputs results/chordwise-U<u>-<seq> (gitignored).
