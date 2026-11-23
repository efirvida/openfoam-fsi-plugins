# ASM+mesh power deficit in attached flow (Phase VI, 20-rev matrix)

Explain and, if it is a defect, fix why asm-mesh sits 5-9 points of power below alm/asm (which agree within 0.2 points) in S5-S10/H5-H10.
Inputs: odd/tasks/phasevi-20rev-matrix.md L11; runs/analysis-extension-m20-r20[-asm|-asm-mesh]/summary.txt. Branch feat/v13-adoption-asm.

## Specs

- S1: Investigate the deficit, as recommended and accepted: "Investigar el déficit de ASM+mesh (era la opción 1). Es lo que bloquea darlo por validado." User: "metele".
- S2: The asm-mesh spanwise cn must be compared on the experiment frame (chord-referenced); today "su cn ya sale en otra referencia (plano de rotación)".
- S3: Candidate causes to discriminate (from the proposal): "un defecto en el muestreo de velocidad, en la proyección de fuerza o un marco de referencia". No fitted coefficients; every test >= 20 revolutions.

## Tasks

- T1 (S3) [done L2]: map the code path differences alm/asm vs asm-mesh (velocity sampling, force projection/integration, written outputs, reference frame). Route: gentle-ai-explore. Commit: -
- T2 (S3) [done L2]: localise the deficit from existing 20-rev outputs (spanwise: which r/R, alpha vs cl, sampled velocity) with an existing or new tested tool. Route: inline. Commit: -
- T3 (S2) [pending]: asm-mesh spanwise cn on the chord frame in comparePhaseVI.py, tested. Route: inline. Commit: -
- T4 (S3) [pending]: confirm the cause (targeted check or run) and fix if it is a defect; rerun affected cells >= 20 rev. Route: decided after T2. Commit: -

## Log

- L1 (user, 2026-11-23): "metele" (accepting: "Investigar el déficit de ASM+mesh (era la opción 1). Es lo que bloquea darlo por validado.").
- L2 (agent, 2026-11-23): T1 map (explore): asm-mesh keeps the element force calculation (same sampling/alpha code), replaces the strip projection by bladeSurfaceSource::distribute (area shares summing to 1, cosine kernel support 2.5 h, not the Gaussian epsilon), and takes the rotor moment from the surface nodes. T2, S7 window 12..20: H1 (node-moment torque readout) REFUTED: reconcileTorqueIntegral.py --allow-surface-elements (new, RED/GREEN) gives element/rotor torque ratio 1.0038 for asm-mesh and 1.0038 for asm; asm-mesh element torque 580.9 vs asm 627.6 N.m/rho (-7.4 %), concentrated at r/R 0.5-0.95 (0.7-0.9 -10 %). compareElementStates.py asm vs asm-mesh: alpha_geom identical (1.000), |Vrel| within 0.4 %, effective alpha -7 % (~0.5 deg) uniformly at r/R 0.18-0.90, cl -3 % inboard to -7 % at 0.90. Conclusion: the deficit is in the sampled inflow (more induction seen by the element), i.e. the projection/sampling pair, not the torque readout and not the polar. Next T4: a >=20-rev asm-mesh ablation that changes only the surface kernel (Gaussian epsilon as in asm).

