# Validation report draft: turbinesFoam ALM/ASM as a HAWT flow solver

Detailed scientific-report draft for the thesis advisor presenting turbinesFoam (ALM and ASM, model v1.4) as a valid HAWT flow solver within the measured range; base for a later publication-gap analysis.
Branch docs/validation-report (from feat/v13-adoption-asm 7ce644d), worktree .worktrees/report. Output: docs/validation-report/. asm-mesh is out of scope (L1).

## Specs

- S1 (models): "1- La explicacion fisica de cada modelo, incluyendo el tratamiento de la punta de la pala cada cosa con sus referencias. Solo las configuraciones que nos han dado buenos resultados, pero si aun conservamos los datos de las versiones anteriores tambien seria bueno presentarlos como comparacion. Incluso tamien presenta la comparacion de nuesttra implementacion con la formulaciones de OpenFast, OLAF y de SWAF (no recuerdo bien el nombre)"
- S2 (Phase VI): "2- descripcion de los experimentos validados contra Nrel Phase VI S y H. Potencia, torque y distribucion de Cp en las estaciones de medicion de los experimentos reales vs los simulados por nuestro metodo, todo lo que permita presentar el modelo como un modelo valido y sus limites comparados con resultados experimentales. Auxiliate de figuras y tablas para que la informacion sea mas facil de digerir"
- S3 (IEA): "4- los modelos IEA puramente numericos y sus resultados contra los modelos numericos de IEA de openfast,olaf."
- S4 (form): "piensa lo que vas a escribir como un borrador de datos para presentar un informe cientifico sin limite de paginas, ni figuras ni tablas. La idea es presentar un informa detallado de lo que se ha hecho y presentar esta version de turbineFoam como un solver valido de fluido para turbinas eolicas de eje horizontal dentro del rango de validez que hemos medido."
- S5 (references): "Por supuesto todo tiene que estar bien referenciado con los articulos utilizados, de momento solo pones esos articulos, porque luego esto serviria de base para ver que de estos modelos presentados aqui no han sido publicado y como podriamos generar una publicacion cientifica a partir de estos resultados o de nuevos resultados generados."
- S6 (scope): "de momento descartamos el uso del modelo asm+mesh y nos concentramos en los modelos ALM y ASM."

## Tasks

- T1 (S6) [done]: cancel Slurm job 11757235; record the asm-mesh discard in odd/tasks/asm-mesh-power-deficit.md (T4 dropped, L5). Route: inline. Commit: see git log
- T2 (S2, S4, S5) [pending]: Phase VI section docs/validation-report/02-phasevi-validation.md plus a tested, reproducible figure/table generator (power, torque, thrust vs wind speed for S and H; chordwise Cp and spanwise cn/ct at r/R 0.30/0.47/0.63/0.80/0.95; ALM vs ASM vs experiment; model-version evolution from retained data; validity range and limits). Route: writer A. Commit: -
- T3 (S3, S4, S5) [pending]: IEA section docs/validation-report/03-iea-numerical.md plus a tested generator (IEA-15MW ALM/ASM vs OpenFAST BEM/CCBlade and OLAF; mesh/time-step convergence; IEA-22MW state). Route: writer B. Commit: -
- T4 (S1, S5) [pending]: models section docs/validation-report/01-models.md (ALM, ASM physics, velocity sampling, force projection, tip/root treatment, polars, version history; formulation comparison vs OpenFAST AeroDyn BEM, OLAF, SOWFA). Route: writer C. Commit: -
- T5 (S4, S5) [pending]: assemble docs/validation-report/README.md (abstract, structure, validity range, limitations, conclusions) and the consolidated references.md; register the new tools. Route: inline. Commit: -
- T6 (S1-S6) [pending]: check that every number in the report traces to a script output or a summary file, figures render, tests pass. Route: inline. Commit: -

## Log

- L1 (user, 2026-11-24): "vamos a detener ese job, y de momento vamos a descartar el metodo alm=mesh ya que ademas de se muy ineficiente numericamente tambien da peores resultados. su objetivo era simplificar el acoplamiento FSI, pero creo que el coste es demasiado grande, y que esto ya lo podemos lograr con ALM y el ASM que ya tenemos implementado con resultados validados vs datos experimentales. en regimen adherido. entonces de momento descartamos el uso del modelo asm+mesh y nos concentramos en los modelos ALM y ASM. Para el informe que quiero presentar a mi orientador debe estar presentada: 1- [S1] 2- [S2] 4- [S3] piensa lo que vas a escribir [S4] Por supuesto [S5]"
- L2 (agent, 2026-11-24): interpretations, reversible: "SWAF" is read as SOWFA (NREL Simulator fOr Wind Farm Applications, the OpenFOAM ALM of Churchfield et al.). The report is written in English (repository artifact default, publication base); translation on request. Only references actually used by this work are cited (S5): the paper library is turbinesFoam/articles/, the reference registry REFERENCES.md, the OpenFAST docs refs/openfast/docs/.
- L3 (agent, 2026-11-24): data roots. Run outputs are untracked and live outside this worktree: /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/turbinesFoam/validation/{phaseVI,iea15mw}/runs*, /scratch/leahk/eduardo.donestevez/simulations/tmp/of-plugins/.worktrees/tip-pitch/turbinesFoam/validation/phaseVI/{runs-t5,runs-t5-fix,runs-t20,analysis/*}, and the run worktrees .worktrees/{g1,g2,g3,v13,v14,v14b,v15,v15b}-runs. Production Phase VI = v1.4, 20-rev matrix, window rev 12..20 (odd/tasks/phasevi-20rev-matrix.md L11, L12; runs/analysis-extension-m20-r20{,-asm}/summary.txt).
