# 01 — Models: the Actuator Line and Actuator Surface formulations of turbinesFoam (Model Definition v1.4)

> Part of the turbinesFoam validation report (`odd/tasks/validation-report.md`, spec S1 and S5).
> This section describes the physics and the numerics **as implemented in this repository**, read from the source under
> `turbinesFoam/src/fvOptions/` and cross-checked against the decision records in `odd/tasks/`. It contains no validation
> results: every number that depends on a run is delegated to section 02 (NREL UAE Phase VI) and section 03
> (IEA 15 MW). Only quantities that are *inputs* of the model (constants, widths, table entries) appear here.

## 0. Reading guide, scope and conventions

**What "production" means here.** The configuration called *production* is **Model Definition v1.4**
(`turbinesFoam/validation/phaseVI/config/model-definition.yaml`, record in
`odd/tasks/validation-model-definition-v1-4-record.md`), adopted as the definition of record on 2026-11-11, and valid for
**attached flow** (the stall regime is documented as a limitation, section 7). Earlier definitions (v1.0 to v1.3) are
described in section 5 as a comparison, not as alternatives.

**What is covered.** The two flow-solver representations of the rotor that carry the validation:

| name | OpenFOAM class | one-line description |
| --- | --- | --- |
| **ALM** (actuator line model) | `actuatorLineElement` inside `actuatorLineSource` | one Gaussian-smeared body force per blade element, point-sampled inflow |
| **ASM** (actuator surface model) | `actuatorSurfaceElement` (derived from `actuatorLineElement`) | the same element force spread over $N$ chordwise strips, chord-averaged inflow |

A third representation (a force deposited on blade-surface nodes, "asm-mesh") was investigated and **discarded by owner
decision on 2026-11-24** (`odd/tasks/validation-report.md` L1, S6; `odd/tasks/asm-mesh-power-deficit.md`). It is neither described
nor evaluated in this report.

**Evidence convention.** `code:` pointers are `file:line` in this worktree; `evidence:` pointers are `odd/tasks/*.md` log entries
(`L<n>`) or `CHANGELOG.md` sections. References are bracketed keys, defined in "References used" at the end.

**Notation.**

| symbol | meaning |
| --- | --- |
| $e$ | blade element (index), $b$ blade, $B$ number of blades |
| $\mathbf{x}_e$ | element position (the chord-mount point of the element) |
| $c$, $\Delta s$ | local chord, element span length |
| $\hat{\mathbf{c}}$, $\hat{\mathbf{s}}$, $\hat{\mathbf{n}}$ | unit chord, span and planform-normal vectors; $\hat{\mathbf{n}}=-(\hat{\mathbf{c}}\times\hat{\mathbf{s}})/\lVert\cdot\rVert$ (`code: actuatorLineElement.C:1163`) |
| $\mathbf{U}$ | resolved CFD velocity field; $\mathbf{V}_e=\boldsymbol{\Omega}\times\mathbf{r}_e$ element velocity |
| $\mathbf{U}_{rel}$, $\alpha$, $\phi$, $Re$ | relative velocity, angle of attack, inflow angle to the rotor plane, chord Reynolds number |
| $C_l,C_d$ | polar coefficients; $\epsilon$ the Gaussian projection width |
| $r$, $R$, $r_{hub}$ | local radius, rotor radius, hub-surface radius |

---

## 1. Common framework

### 1.1 The blade as a body force in the momentum equation

Both models replace the blades by a force field $\mathbf{f}(\mathbf{x},t)$ added to the momentum equation of the incompressible
solver, so that the wake, the tip and root vortices and the blade-induced velocity field are produced by the flow solver
itself rather than by an analytical wake model. The element forces are computed from tabulated two-dimensional polars
(the blade-element step) and then projected back to the grid:

$$
\frac{\partial \mathbf{U}}{\partial t}+\nabla\!\cdot(\mathbf{U}\mathbf{U})=-\frac{1}{\rho}\nabla p+\nabla\!\cdot(\nu_{eff}\nabla\mathbf{U})+\frac{1}{\rho}\mathbf{f},
\qquad
\mathbf{f}(\mathbf{x})=-\sum_{b}\sum_{e}\mathbf{F}_{e}\,\eta_{\epsilon_e}\!\left(\lVert\mathbf{x}-\mathbf{x}_e\rVert\right).
$$

The sign follows the code comment "forceField is opposite forceVector" (`code: actuatorLineElement::applyForceField`, `actuatorLineElement.C:736-760`): the field is the
reaction of the blade force on the fluid, and the source enters the equation as `eqn += forceField_`
(`code: actuatorLineSource.C:1108`). This is the actuator line concept of Sørensen and Shen, used here through its
description in [Jha2014] (Sec. 2.1, Eqs. 2-3) and [Churchfield2017]; the original paper is not in the library
(see "Missing from library"). The implementation lineage of the library functions (interpolation, Gaussian projection, vector
rotation) is NREL's SOWFA, as stated by [Liu2022] and [Yu2018]; the code base started as turbinesFoam [Bachant2016].

### 1.2 The Gaussian projection kernel

$$
\eta_\epsilon(d)=\frac{1}{\epsilon^{3}\pi^{3/2}}\exp\!\left[-\left(\frac{d}{\epsilon}\right)^{2}\right]
$$

is the isotropic three-dimensional Gaussian of [Jha2014] Eq. 3 and [Massie2019] Eq. 13 (`code: actuatorLineElement.C:736-760`).
It is evaluated on all cells within $c+\epsilon\sqrt{\ln 10^{3}}$ of the element (`projectionRadius`, where the kernel has dropped
to $10^{-3}$ of its peak). The kernel is normalised analytically, not renormalised on the discrete mesh; total-force preservation is
therefore approximate and is checked by the conservation tests of `odd/tasks/p1-1-conservation-tests.md`.

### 1.3 Algorithm of one time step

```mermaid
flowchart TD
    A[rotate rotor by Omega dt; update element positions and velocities V_e] --> B[end effects f_e from stored U_rel of previous pass]
    B --> C[tip correction w_corr from stored Gamma, eps of previous pass]
    C --> D[for each element: sample U, remove span component, add w_corr]
    D --> E[U_rel, alpha, Re -> polar C_l, C_d]
    E --> F[C_l times 1-F_Cl times f_e; force F_e]
    F --> G[project -F_e through Gaussian onto the grid]
    G --> H[add to momentum equation; torque, thrust, element CSV]
```

`code: axialFlowTurbineALSource.C:1440-1535` (blocks A-C and the sums), `actuatorLineElement.C:1155-1300` (D-F),
`actuatorLineElement.C:736-760` (G). Note the ordering: the rotor-level corrections B and C are computed **before** the
elements are updated, i.e. from the relative velocity, lift coefficient and projection width stored by the previous pass.
They are explicit and lagged by one pass (its effect is tracked as register item I16, `odd/tasks/model-improvements-register.md`).

### 1.4 Rotor kinematics and performance integrals

The rotor is rotated by $\Omega\,\Delta t$ per step about its axis (`code: axialFlowTurbineALSource.C:1364-1440`); $\Omega$ is
prescribed, or supplied by the `fsiOmega` Function1 when the rotor speed is a preCICE quantity (FSI). Torque is the projection on the
axis of the sum of the blade moments about the rotor origin, and the coefficients are normalised with the frontal area $A=\pi R^2$:

$$
Q=\Big(\sum_{b}\sum_e \mathbf{r}_e\times\mathbf{F}_e\Big)\!\cdot\hat{\mathbf{a}},\qquad
C_Q=\frac{Q}{\tfrac12 A R\,U_\infty^2},\qquad C_P=C_Q\,\lambda,
$$

`code: axialFlowTurbineALSource.C:1517-1528`. The element CSV additionally reports chord-referenced normal and tangential force
coefficients $c_{ref,n}, c_{ref,t}$ (`actuatorLineElement.C:1089-1135`), the quantities compared with the pressure-tap integrals of the experiment
in section 02.

---

## 2. Actuator Line Model (ALM) — production description

### 2.1 Blade discretisation

Each blade is a chain of elements (`actuatorLineSource::createElements`, `code: actuatorLineSource.C:394-590`) built from rows
`(axialDistance radius azimuth chord chordMount pitch)` (rendered by `turbinesFoam/validation/phaseVI/tools/element_data.py`). For
Phase VI the outboard stations carry `chordMount` 0.3 (0.5 on the root cylinders) (`turbinesFoam/validation/phaseVI/case/system/fvOptions.ALM`);
the solver default is 0.25. The element position $\mathbf{x}_e$ is the chord-mount point, and it is **the point at which the
flow is sampled and the force is applied**. Production blades use the equispaced layout $\Delta s=\min(0.05\ \mathrm{m},h/2)$ ($h$ the
local cell size) with the root stations verbatim (Model Definition v1.1, `odd/tasks/p1-5-equispaced-blade.md`), so that the
actuator spacing is at most half a cell, finer than the $\Delta b/\Delta_{grid}\approx1.5$ recommended in [Jha2014] (Eq. 9). The blade pitch follows [Hand2001]: "blade pitch is defined as the angle between the blade tip chord line and the plane of the turbine disk"
(p. 20); v1.3 corrected the geometry to this definition (section 5).

### 2.2 Velocity sampling

The production ALM samples the CFD velocity **at the element position** with the solver's cell-point linear interpolation
(`interpolationCellPoint`, `code: actuatorLineElement.C:767-860`, branch `velocitySampleRadius <= 0`), the same convention as the NREL OpenFOAM ALM
("local velocity is sampled directly at the center of each actuator line element", [Jha2014] Sec. 2.1). The justification offered in the literature
is that, for an isotropic Gaussian, the centre of the bound-vorticity cross-section is the point where blade-local induction vanishes
([Churchfield2017]). The spanwise component is then removed,

$$
\mathbf{U}_s'=\mathbf{U}_s-(\mathbf{U}_s\!\cdot\hat{\mathbf{s}})\hat{\mathbf{s}},
$$

(`code: actuatorLineElement.C:1181-1185`) and the rotor-level induction correction of section 2.7.2 is added
($\mathbf{U}_{\infty,e}=\mathbf{U}_s'+\mathbf{w}_{corr}$, `code: :1188`).

Alternative samplings exist in the code and the literature but are **not** in the definition of record: a ring of `nVelocitySamples` points of radius
`velocitySampleRadius` $\times\epsilon$ in the chord-normal plane (`code: actuatorLineElement.C:809-855`; registry variant `ring-sampling`), and the
published integral or Lagrangian approaches [Churchfield2017] [Xie2021] [Muscari2024] [Zormpa2024] (not implemented; register items I4, I17). The ring variant was frozen in v1.1
but was never run (every run on disk used point sampling) and was removed from the definition in v1.2; an A/B test at the tip found no
dependence of the tip loading on $\epsilon$ that would trigger it (`odd/tasks/model-improvements-register.md` I4, I17).

### 2.3 Relative velocity and angle of attack

$$
\mathbf{U}_{rel}=\mathbf{U}_{\infty,e}-\mathbf{V}_e,\qquad Re=\frac{\lVert\mathbf{U}_{rel}\rVert c}{\nu},\qquad
\alpha=\arcsin\!\left(\frac{\hat{\mathbf{n}}\cdot\mathbf{U}_{rel}}{\lVert\mathbf{U}_{rel}\rVert}\right)
$$

(`code: actuatorLineElement.C:1191-1198`; the argument is clamped to $[-1,1]$). $\alpha$ is therefore measured against the chord line of the
element, so that twist and pitch enter through $\hat{\mathbf{c}}$ and no separate geometric-twist term exists. A second, "geometric" angle
from the undisturbed free stream is stored for diagnostics only (`:1199-1207`). The flow-curvature corrections (`Goude`, `MandalBurton`,
`constantOffset`, `code: :676-715`) belong to the vertical-axis use of the library and are off for the HAWT definition.

The angle of attack is thus a *sampled-velocity* quantity of the CFD field, not an inverse-BEM or annulus-averaged quantity; angle-of-attack
extraction from resolved flow is known to depend on the extraction method [Jost2018], and that dependence is a documented caveat when
comparing the sampled $\alpha$ with 5-hole-probe angles (section 02, probe comparison).

### 2.4 Polar lookup and Reynolds rescaling

$C_l(\alpha)$, $C_d(\alpha)$ are read from the tabulated polar by linear interpolation in $\alpha$ (`profileData::liftCoefficient`,
`code: profileData.C:630-650`). The Phase VI polar is the OSU S809 table at $Re=10^{6}$ with **total** drag
(`data/polars/S809_OSU_Re1M_total.dat`); the cylinder placeholder `((-180 0 1.1 0) (180 0 1.1 0))` is used at the root and for the hub
(`turbinesFoam/validation/phaseVI/tools/generate_case.py:926-933`). The polar originates from the S809 wind-tunnel database named in [Hand2001]
(the primary polar report, Ramsay et al. 1995, is not in the library; see "Missing from library").

A single-Re table with a declared reference $Re$ is rescaled by `profileData::updateRe` (`code: profileData.C:690-745`):

$$
C_l'(\alpha)=K_l\,C_l(\alpha/K_l),\quad K_l=(Re/Re_{ref})^{n},\qquad
C_d'=C_d\,\frac{f(Re)}{f(Re_{ref})},\quad f(Re)=\left(\ln Re-0.407\right)^{-2.64}.
$$

The production definition sets $n=$ `liftReCorrExp` $=0$, so $K_l=1$ and **the lift polar is not rescaled**; the drag branch, however,
is active whenever a reference $Re$ is declared (it is in the Phase VI render), and is not switched off by `liftReCorrExp`. The source gives no citation for the
drag law. The quantified lift-side effect is in `quantifyPolarReScaling.py`; the drag-side effect has not been quantified in the records (section 7.1).

### 2.5 Sectional force

After the polar lookup the lift coefficient passes through three optional multiplicative stages (all off or unity in the HAWT attached-flow definition,
except the two of section 2.7) and the force is

$$
C_l^{*}=C_l(\alpha,Re)\,\big(1-F_{Cl}\big)\,f_e,\qquad
\mathbf{F}_e=\tfrac12\,c\,\Delta s\,\lVert\mathbf{U}_{rel}\rVert^{2}\big(C_l^{*}\,\hat{\mathbf{e}}_L+C_d\,\hat{\mathbf{e}}_D\big),
$$

$$
\hat{\mathbf{e}}_L=\frac{\mathbf{U}_{rel}\times\hat{\mathbf{s}}}{\lVert\mathbf{U}_{rel}\times\hat{\mathbf{s}}\rVert},\qquad
\hat{\mathbf{e}}_D=\frac{\mathbf{U}_{rel}}{\lVert\mathbf{U}_{rel}\rVert}
$$

(per unit density; multiplied by the local density for compressible solvers), `code: actuatorLineElement.C:1155-1300`. The order inside
`calculateForce` is: polar lookup, rotational augmentation (if on), dynamic stall (if on), added mass (if on), near-tip factor $(1-F_{Cl})$, end-effect factor
$f_e$, force. **Both $F_{Cl}$ and $f_e$ act on $C_l$ only; $C_d$ is untouched.**

### 2.6 Force projection and the choice of $\epsilon$

The ALM width is the largest of a mesh, a chord and a drag criterion (`calcProjectionEpsilon`, `code: actuatorLineElement.C:596-674`):

$$
\epsilon_e=\max\Big(\underbrace{2\,m_f\sqrt[3]{V_{cell}}}_{\text{mesh}},\ \underbrace{\kappa_c\,c}_{\text{lift}},\ \underbrace{\kappa_d\,C_d\,c/2}_{\text{drag}}\Big),
\qquad \kappa_c=\tfrac14,\ \kappa_d=1 .
$$

- The mesh term $2\sqrt[3]{V}$ is the choice $\epsilon=2\Delta$ of [Troldborg2008], who found $\epsilon=2\Delta r$ a good compromise between
  oscillations at small $\epsilon$ and loss of the tip and root vortex pattern at large $\epsilon$ (Sec. 3.2 there). The multiplier $m_f$
  (`GaussianCoeffs.meshFactor`) accounts for non-unit cell aspect ratio; the **solver default is 2**, the **production definition sets 1** (so $\epsilon=2\sqrt[3]{V}$).
- The chord term $\epsilon\ge c/4$ is the guideline of [Jha2014] (Sec. 3.3, after Shives and Crawford, $\epsilon/c=0.25$ with $\epsilon/\Delta_{grid}\gtrsim4$) and is of the order of the optimal width found for a Gaussian-force airfoil by [MartinezTossas2017] ($0.14c$ for a symmetric airfoil there).
- The drag term follows from the fact that a drag body force lowers the streamwise velocity at its own centre by a fraction proportional to $C_d c/\epsilon$ ([MartinezTossas2017], Eq. 20); the
  code comments it as a "drag/momentum thickness" criterion and cites [Jha2014] for the thresholds.
- On the production meshes the **mesh term is the active one** over the whole blade (coarse D/32 mesh: $\epsilon=0.63$ m,
  `odd/tasks/validation-model-definition.md`, against $\kappa_c c\approx0.1$ m at the tip); the chord and drag floors only matter when the cell size drops below about $c/8$.

$\epsilon_e$ is stored (`projectionEpsilon_`, `code: :670`) and read by the Dag–Sørensen correction on the next pass (section 2.7.2).

### 2.7 Tip treatment

#### 2.7.1 The problem

Two distinct effects make an actuator line depart from a lifting line near the tip, and they are corrected by two different, additive mechanisms in the production definition:

1. **Mollification (smearing) deficit.** Smearing the force with a Gaussian of width $\epsilon$ is equivalent to giving the bound and trailed vorticity a viscous core of size $\epsilon$,
   which removes part of the induced velocity at the blade and over-predicts the load near the tip ([DagSorensen2020] Eq. 15, Lamb–Oseen identity; [MeyerForsting2019]; [Kleine2023], whose abstract states that the uncorrected
   formulation "overestimates the forces near the tip"; [Caprace2019]; [MartinezTossas2019]). A constant $\epsilon$ in particular over-predicts tip loads, which is why a tip-loss function is conventionally added to the ALM
   ([Jha2014], introduction; [Mohammadi2024] Sec. 2).
2. **Virtual camber of the line model.** Even a lifting line without mollification departs from a resolved wing within about three chords of the tip, because a line model samples the induction at one chordwise point and misses the
   uneven chordwise induction ("virtual camber"). This is a lifting-line-class effect, absent from the ALM, from free-vortex lifting lines and from BEM alike ([Trigaux2024Thesis] Ch. 3:
   "a near tip correction that solely removes the influence of the mollification is not sufficient"; journal version [Trigaux2024]).

The production definition therefore combines a mollification correction (Dag–Sørensen, section 2.7.2) with a virtual-camber correction (Trigaux $F_{Cl}$, section 2.7.3), and **switches the Glauert tip-loss factor off**
(section 2.7.4). Evidence for each choice is in section 5 and in `odd/tasks/tip-model-analysis.md`; the effect on the tip loads is in section 02.

#### 2.7.2 Dag–Sørensen induced-velocity correction (production, `tipCorrection { active on; model DagSorensen; wakeTurns 2; wakeAzimuthalStep 2; epsilon 0; }`)

The method of [DagSorensen2020] restores the induction that the Gaussian core removes, by adding the Biot–Savart contribution of a prescribed wake weighted by the *removed* fraction
$\exp[-(|\mathbf{d}|/\epsilon)^2]$ (Lamb–Oseen identity, Eq. 15). In the paper's notation, with the Kutta–Joukowski circulation $\Gamma_i=\tfrac12 c_i C_{L,i}u_{rel,i}$ (Eq. 19/24) and the wake strengths
$\Gamma_w(p)=\Gamma(p-1)-\Gamma(p)$ (Eq. 18/25), the correction at actuator point $N,m$ is Eq. 23:

$$
\mathbf{w}_{corr}(\mathbf{x}_{N,m})=\sum_{h}\sum_{p}\sum_{q}\frac{\Gamma_w(h,p,q)}{4\pi}\,
\frac{\mathrm{d}\mathbf{l}_{h,p,q}\times\mathbf{d}_{N,m}^{h,p,q}}{\lvert\mathbf{d}_{N,m}^{h,p,q}\rvert^{3}}\,
\exp\!\left[-\left(\frac{\lvert\mathbf{d}_{N,m}^{h,p,q}\rvert}{\epsilon}\right)^{2}\right].
$$

The prescribed wake is, as in the paper, a set of helical trailed-vortex lines whose pitch is fixed by the relative-flow angle at the shedding point, discretised in straight segments
for two full revolutions at 2$^\circ$ steps ("quasi-steady" behaviour, since the pitch follows the local flow angle); the corrected inflow is then used for the angle of attack. In turbinesFoam
(`code: axialFlowTurbineALSource.C:900-1285`, `calcTipCorrection`):

| ingredient | implementation | difference from the paper |
| --- | --- | --- |
| circulation | $\Gamma_i=\tfrac12 c_i\,C_l^{*}\,\lVert\mathbf{U}_{rel}\rVert$ from the stored element state (`:958-975`), i.e. with the **already corrected** $C_l^{*}$ (after $F_{Cl}$ and $f_e$) | none in form; the corrected lift feeds the circulation |
| width | `epsilon 0` $\Rightarrow$ each station uses the element's own $\epsilon_e$ (`:971-973`), the width of the kernel actually used | the paper uses the ALM $\epsilon$ |
| $\Gamma$ smoothing | $\Gamma(s)$ is Gaussian-filtered along the blade with width $\epsilon_e$ before differencing (`:983-1020`) | **added in this code**; the paper does not smooth $\Gamma$ (so that a non-lifting hub placeholder and the tip do not create unphysical wake strengths) |
| wake geometry | helix pitch $r\tan\phi$ from the station flow angle; $n_{seg}=\text{wakeTurns}\cdot360/\text{step}=360$ segments; sweep sign from the rotation sense (`:931-940`, `:1133`) | as the paper; sweep sign fixed empirically against a test |
| iteration | one explicit pass per call, state from the previous pass (lagged) | the paper iterates per time step for wings and is quasi-steady for rotors |
| how it enters | $\mathbf{U}_{\infty,e}\mathrel{+}=\mathbf{w}_{corr}$ (`actuatorLineElement.C:1188`), equivalent to the corrected flow angle of the paper's Eq. 21/26 | none |
| validity | axial flow only: the correction disables itself with a warning if the free stream is not (anti)parallel to the rotor axis (`:918-925`) | the prescribed-wake model is axisymmetric |

An offline replay of the solver correction with a switch for each deviation reproduces the solver's own diagnostic and shows that the code's deviations do not explain the tip residual that remains
(`odd/tasks/tip-model-analysis.md` T7/L6, commit `fd3150d`); the published paper itself validates the method on a translating wing, the NREL 5 MW and the Phase VI rotor against BEM only ([DagSorensen2020], abstract).

#### 2.7.3 Near-tip virtual-camber correction $F_{Cl}$ (production, `nearTipCorrection { active on; model TrigauxVirtualCamber; kernel "3D"; sigmaOverC 0.25; }`)

[Trigaux2024Thesis] (Ch. 3; paper [Trigaux2024]) defines correction functions on the lift coefficient from a steady rectangular wing (aspect ratio 15, NACA 0015) against wall-resolved RANS. The lift correction is
$F_l=(C_l^{ALM,nc}-C_l^{ref})/C_l^{ALM,nc}$ (Eq. 3.17), applied as $C_l^{corr}=(1-F_l)C_l$ (Eq. 3.18), and splits as $(1-F_l)=(1-F_{Cl})(1-F_{\alpha_e})$ (Eqs. 3.22-3.23): $F_{Cl}$ is the
virtual-camber part and $F_{\alpha_e}$ the part that removes the mollification-induced error in the effective angle of attack. For tapered blades the distance to the tip is replaced by the effective distance (Eqs. 3.29-3.31)

$$
\left(\frac{d_{tip}}{c}\right)_{\!eff}(s)=\int_{s}^{s_{tip}}\frac{\mathrm{d}s'}{c(s')},
$$

with the closed form $\ell\,\ln(c_2/c_1)/(c_2-c_1)$ per stretch of linearly varying chord (`code: actuatorLineSource.C:55-85`, `:442-454`). The function $F_{Cl}$ is read from the committed
table (`validation/phaseVI/data/near-tip-functions/trigaux2024_tableC.csv`, thesis App. C Table C.3, 3D mollification, $\sigma=c/4$, provenance in `PROVENANCE.md`) by linear interpolation in $d/c$ and is zero beyond the last tabulated row
(`code: actuatorLineSource.C:190-215`); it is evaluated **once at construction**, because the geometry of a rigid blade is static.

**Only $F_{Cl}$ is applied, not $F_{\alpha_e}$:** the Dag–Sørensen correction already restores the mollification loss, and applying the full $F_l$ would double count it (offline assessment in
`odd/tasks/tip-model-analysis.md` L10: "Full mode … double counts with D&S and over-corrects"). The factor multiplies the polar lift before the end-effect factor and before the Dag–Sørensen circulation is formed
(`code: actuatorLineElement.C:1271-1278`), so the correction chain is consistent: $F_{Cl}$ lowers $C_l^{*}$, hence $\Gamma$, hence the wake strengths and $\mathbf{w}_{corr}$. No coefficient is fitted to Phase VI (the table is published,
`odd/tasks/validation-model-definition-v1-4-record.md`). Its value is independent of $\alpha$ (a fixed fraction of $C_l$ at each station), which is the reason why it is an extrapolation in stall (section 8).

#### 2.7.4 Glauert/Prandtl and Shen tip loss (implemented, **off** in v1.4)

`endEffectsModel Glauert` multiplies $C_l$ by a Prandtl-type loss factor ([Moriarty2005] Eqs. 7-8, "a theory originally developed by Prandtl"; primary source not in the library):

$$
f_{tip}=\frac{2}{\pi}\arccos\!\Big(e^{-\frac{B}{2}\frac{R-r}{r\sin\phi}}\Big)\quad\text{(AeroDyn form)},\qquad
\text{code: }f_{tip}=\frac{2}{\pi}\arccos\!\Big(\exp\!\big[-\tfrac{B}{2}\big(\tfrac{1}{r^*}-1\big)/\sin\phi\big]\Big),
$$

with $\phi=\operatorname{atan2}(\mathbf{U}_{rel}\!\cdot\hat{\mathbf{a}},\,-\hat{\mathbf{v}}\!\cdot\mathbf{U}_{rel})$ the inflow angle to the rotor plane (`code: axialFlowTurbineALSource.C:746-870`). `endEffectsModel Shen`
multiplies the Prandtl exponent by $g=\exp[-c_1(B\lambda-c_2)]+0.1$ with $c_1=0.125$, $c_2=21$, from [Shen2005] Eq. 26 ("a simple curve fit shows that $c_1\approx0.125$ and $c_2=21$"; fitted there to NREL and WG 500 data).
These factors multiply **lift only**, and their normalised coordinate $r^*$ in the code is the **blade-arc fraction from the root** (`rootDistance`, `code: actuatorLineSource.C:565`), not $r/R$;
the two coincide only for vanishing hub radius (section 7.1). The v1.2 definition used `Glauert` with the tip factor on; v1.3 switched it off together with the introduction of the Dag–Sørensen correction, because the
two address the same missing induction and the tip factor under-loads where the correction over-loads (history in section 5). Using the Shen constants on the Phase VI rotor was tested offline and rejected
(`odd/tasks/model-improvements-register.md` I10), and a refitted $c_2$ is forbidden by the project rule against fitted coefficients (I9).

### 2.8 Root treatment

The root has no mollification-induction problem of the tip kind (the blade is attached to a hub); the correction used is the **Prandtl hub loss** in the form built by AeroDyn
(`code: axialFlowTurbineALSource.C:801-846`, comment citing `BEMT.f90`):

$$
f_{hub}=\frac{2}{\pi}\arccos\!\Big(\exp\!\Big[-\frac{B}{2}\,\frac{r-r_{hub}}{r_{hub}\,\sin\phi}\Big]\Big),\qquad r=r_{hub}+r^*(R-r_{hub}),
$$

with `rootEffects on` and `hubRadius` the hub-surface radius (0.5083 m for Phase VI, 3.97 m for the IEA 15 MW). The solver aborts if the root factor is requested without `hubRadius`
(`:821-835`): no default is invented. The previous implementation reflected the tip constant about mid-span, "which no source supports" (code comment); the correction was made before the Phase VI definition was frozen
(commit `4c49dc3`, `odd/tasks/validation-model-definition.md`). The factor at $r/R=0.30$ is close to unity (`model-improvements-register.md`, "Not levers"), so the residual root error is not a hub-loss effect; it is
attributed to 3-D rotational flow, which the production definition does not model (section 7).

### 2.9 Corrections implemented but not in the definition of record

| correction | switch | status | reason / evidence |
| --- | --- | --- | --- |
| dynamic stall (Leishman–Beddoes variants `LeishmanBeddoes`, `…SGC`, `…SD`, `…3G`) [LeishmanBeddoes1989] | `dynamicStall.active` | off | steady operating points; attached flow |
| added mass | per-blade `addedMass` | off | idem |
| rotational augmentation: Du–Selig [DuSelig1998], Lindenburg, Chaviaropoulos–Hansen [BurgosTafur2020] | `rotationalAugmentation.active/model` | off | decision 1 of v1.0: the attached points do not need it and coefficients would need per-profile fitting; A/B of Du–Selig and Chaviaropoulos–Hansen improved power at some speeds but broke the root station (`odd/tasks/alm-correction-flags.md` L7, `model-improvements-register.md` I7, I8); equations used in `actuatorLineElement.C:331-595` (Du–Selig Eqs. 9-12 as reproduced in [OuakkiArbaoui2023]) |
| flow curvature (`Goude`, `MandalBurton`) | `flowCurvature.active` | off | vertical-axis use |
| ring velocity sampling | `velocitySampleRadius > 0` | off (point sampling) | section 2.2 |
| Shen / Glauert tip loss | `endEffects…tipEffects` | off | section 2.7.4 |

These are retained as switches (default off) so that every earlier definition stays reproducible (`checkModelDefinition.py --variant`).

### 2.10 Hub, nacelle and tower

In the Phase VI definition the rotor is blades plus a four-element hub cylinder carried as an actuator line with the constant-drag cylinder polar ($C_l=0$, $C_d=1.1$); there is **no tower and no nacelle**
(`turbinesFoam/validation/phaseVI/README.md`, validation limits). The library has both: the tower is an actuator line along the tower axis (`axialFlowTurbineALSource::createTower`, `code: :590-676`) whose drag can be
included in the thrust (`includeTowerDrag`), and the nacelle is a `nacelleSurfaceSource`, an actuator surface with normal pressure and Schultz-Grunow friction forces (Eqs. 19, 21-23 of [YangSotiropoulos2018]; `code: nacelleSurface/`). The IEA 15 MW case includes
the tower (and optionally hub and nacelle), as configured in `turbinesFoam/validation/iea15mw/README.md` and discussed in section 03. An empirical on/off study on Phase VI found that the nacelle does not explain the root error
(`odd/tasks/model-improvements-register.md`, "Not levers"; study `odd/tasks/nacelle-onoff-study.md`); because the NREL report gives no nacelle fairing geometry (it shows only the drivetrain), any Phase VI nacelle body is a surrogate sized to the measured tare drag.

---

## 3. Actuator Surface Model (ASM) — production description

### 3.1 Concept and lineage

An actuator surface represents each blade section not by a point but by its chord line, so that the loading acquires a chordwise extent. The concept is that of [Shen2007] (force distributed along the chord, with an empirical
chordwise distribution derived from XFOIL pressure differences), of [YangSotiropoulos2018] (flow averaged over the chord, Eqs. 4-6; $L+D$ distributed *uniformly* in chord, Eq. 17, "the lift and drag on the blade are uniformly distributed in the
chordwise direction") and of [Massie2019] (a Gaussian-smeared surface of actuator points, forces "distributed evenly across the actuator points describing the chord-line", $\epsilon=\max(c/4,4\sqrt[3]{V})$). [Kim2015] proposes a lifting-line-based
surface method that, unlike the one here, is reported to remove the need for a tip-loss correction. In a comparative LES, [Santoni2024] found that actuator line and actuator surface agree in power to a mean 0.3 %.

The turbinesFoam ASM is a hybrid: the **chord-averaged sampling** of Yang–Sotiropoulos with the **Gaussian projection and mesh-based width** of Massie et al. (README, `odd/tasks/validation-model-definition.md`). The smoothed four-point cosine kernel of
[YangSotiropoulos2018] (Eq. 8) is deliberately not used by the production ASM.

### 3.2 Implementation (`actuatorSurfaceElement`, derived from `actuatorLineElement`)

The element inherits the whole blade-element chain of section 2 — angle of attack, polar lookup, $F_{Cl}$, end effects, Dag–Sørensen correction, force — and overrides **three** things (`code: actuatorSurfaceElement.C`):

1. **Chord-averaged inflow.** The velocity is interpolated at the midpoint of each of $N=$ `nChordwise` ($=5$) strips and averaged ($N=5$ default and in production):

$$
\mathbf{x}_{e,k}=\mathbf{x}_e+(m-f_k)\,c\,\hat{\mathbf{c}},\quad f_k=\frac{k+\tfrac12}{N},\qquad
\mathbf{U}_{\infty,e}=\frac1N\sum_{k=0}^{N-1}\mathbf{U}(\mathbf{x}_{e,k})
$$

($m$ = chord mount, $\hat{\mathbf{c}}$ pointing to the leading edge, $f_k$ measured from the leading edge; `code: :53-60`, `:374-452`). The span-component removal and the $\mathbf{w}_{corr}$ addition then follow in the shared `calculateForce`.

2. **Uniform strip-wise deposition.** The element force is split evenly across the strips and every strip is projected with its own Gaussian,

$$
\mathbf{f}(\mathbf{x})=-\sum_e\sum_{k=0}^{N-1}\frac{\mathbf{F}_e}{N}\,\eta_{\epsilon_e}\!\left(\lVert\mathbf{x}-\mathbf{x}_{e,k}\rVert\right),
$$

with a chord bounding-box prefilter grown by $\epsilon\sqrt{\ln 10^3}$ (`code: :268-372`).

3. **Mesh-only width.** $\epsilon_e=2\,m_f\sqrt[3]{V_{cell}}$, with **no chord or drag floor**, because the surface couples to meshes finer than the chord (`code: :161-207`). With the default $m_f=2$ this is the mesh branch $4\sqrt[3]{V}$ of
[Massie2019] without its $c/4$ branch; **production uses $m_f=1$** ($2\sqrt[3]{V}$, as the ALM). The width is stored in `projectionEpsilon_` (`:203`) so that the Dag–Sørensen correction (`epsilon 0`) works on surface elements.

### 3.3 Tip handling and what differs from the ALM

Because the ASM inherits `calculateForce`, **its tip treatment is identical to the ALM's** — Dag–Sørensen, $F_{Cl}$, Glauert off — with two consequences that are physical, not accidental:

- On the production meshes the ALM width is also mesh-dominated (section 2.6), so ALM and ASM have the same $\epsilon$; the only remaining difference is that the force is placed on five strips with chord-averaged sampling instead of a point.
- The ASM adds nothing at the tip that the ALM does not have: the chordwise placement of the force is below the resolution at which a Gaussian of width $\epsilon>$ chord could resolve it. An equivalence guard
  test pins this (`turbinesFoam/tests/test_asm_alm_equivalence.py`, `odd/tasks/v13-adoption-asm.md` L33), and the section 02 comparison of ASM and ALM at the same operating points quantifies it.

| aspect | ALM | ASM |
| --- | --- | --- |
| inflow sampling | one point at the chord-mount position (`velocitySampleRadius 0`) | mean of $N=5$ chord-strip midpoints |
| force deposition | one Gaussian at $\mathbf{x}_e$ | $N$ Gaussians, $\mathbf{F}_e/N$ each, along the chord |
| projection width | $\max(2m_f\sqrt[3]{V},\,c/4,\,C_dc/2)$ | $2m_f\sqrt[3]{V}$ |
| polar, $\alpha$, $F_{Cl}$, $f_e$, Dag–Sørensen | shared | shared |
| chordwise pressure of its own | none | none (uniform split); experimental opt-in below |
| cost | baseline | $N$ interpolations and $N$ kernel evaluations per element instead of one; not compared here |

### 3.4 Chordwise pressure shape (experimental opt-in, **not** part of the validated configuration)

The uniform split gives no chordwise pressure distribution, which is what an FSI coupling to a shell model would need. An opt-in `chordwisePressure` block deposits a tabulated, airfoil-general shape instead
(`code: actuatorSurfaceElement.C:63-150, 209-250`; class `chordwisePressureTable`; design and evidence in `odd/tasks/asm-chordwise-pressure.md`). Following the precedent of [Shen2007] (chordwise force distribution
from XFOIL pressure differences) the table holds $C_p^{upper}(x/c)$ and $C_p^{lower}(x/c)$ per $\alpha$ (and per $Re$), computed by a 2-D viscous–inviscid solver from the airfoil coordinates — never from the Phase VI taps, which stay an independent
check. The strip weights are the exact fractions of the integral of $\Delta C_p=C_p^{lower}-C_p^{upper}$ in each strip, interpolated linearly in $\alpha$ and in $\ln Re$; only the component of the force normal to the planform is shaped,

$$
\mathbf{F}_{e,k}=w_k\,(\mathbf{F}_e\!\cdot\hat{\mathbf{n}})\,\hat{\mathbf{n}}+\frac{\mathbf{F}_e-(\mathbf{F}_e\!\cdot\hat{\mathbf{n}})\hat{\mathbf{n}}}{N},\qquad \textstyle\sum_k w_k=1,
$$

with the last strip carrying the remainder so that the strips sum to the element force to round-off. Guards (angle of attack outside the table range or a gap larger than 1$^\circ$ between table rows, total $|\int\Delta C_p|<0.1$, non-finite values) fall back to the uniform split, counted by reason. An optional `sampleShift`
moves the sampling points by $(x_c-\tfrac12)c$, with $x_c=\sum_k w_k(k+\tfrac12)/N$, to keep the calibrated relation between the force and sampling centroids: a deposited shape without the shift lowers the sampled
angle of attack because the force centroid moves from $0.5c$ towards $0.3c$ while the sampling centroid stays at $0.5c$ (`odd/tasks/asm-chordwise-pressure.md` L12, L15-L17). The default is bitwise unchanged. The status is *experimental*; its comparison with the pressure taps
belongs to section 02 and adoption awaits an owner decision (`turbinesFoam/validation/phaseVI/README.md`, "Validation status (v1.4)").

---

## 4. Production configuration (Model Definition v1.4)

Effective values of the Phase VI definition of record (`config/model-definition.yaml`, checked automatically for every quoted run by `checkModelDefinition.py`, `odd/tasks/validation-model-definition.md` R5):

| knob | v1.4 value | solver default | rationale / reference |
| --- | --- | --- | --- |
| pitch reference | tip chord | n/a (generator) | [Hand2001] p. 20 |
| polar | S809 OSU $Re=10^6$, total drag | none | measured power includes skin friction (`validation-model-definition-v1-3-record.md`) |
| `liftReCorrExp` | 0 | 0.23 | declared polar $Re$ above the run $Re$ |
| velocity sampling | point at the element (`velocitySampleRadius 0`) | 0 | section 2.2 |
| ALM width | $\max(2m_f\sqrt[3]{V},c/4,C_dc/2)$, $m_f=1$ | $m_f=2$ | [Troldborg2008], [Jha2014] |
| ASM width / strips | $2m_f\sqrt[3]{V}$, $m_f=1$; $N=5$ | $m_f=2$; $N=5$ | [Massie2019] |
| `endEffects` | Glauert, **tip off, root (hub loss) on**, `hubRadius 0.5083` | tip on, root off | section 2.7.4, 2.8 |
| `tipCorrection` | DagSorensen, 2 turns, 2$^\circ$, $\epsilon=0$ | off | [DagSorensen2020] |
| `nearTipCorrection` | TrigauxVirtualCamber, 3D, $\sigma=c/4$ ($F_{Cl}$ only) | off | [Trigaux2024Thesis] |
| rotational augmentation, dynamic stall, added mass | off | off | section 2.9 |
| blade layout | equispaced $\Delta s=\min(0.05\,\mathrm{m},h/2)$ | n/a | `p1-5-equispaced-blade.md` |
| tower, nacelle | none | n/a | section 2.10 |

The IEA 15 MW pillar uses the same solver and the same shared chain, but a different case generator (`turbinesFoam/validation/iea15mw/tools/generate_case.py`): its neutral baseline has `endEffects off` and no `tipCorrection`; the Dag–Sørensen arm is an
explicit option, and **that generator renders no `nearTipCorrection` block at all**. The IEA runs are therefore v1.3-class (Glauert tip off, root kept, Dag–Sørensen on) rather than v1.4; their configuration and results are in section 03.

---

## 5. Previous versions (v1.0 to v1.4) and comparison

### 5.1 The versions

| version | date | tip / end effects | polar | sampling | other | what changed and why | evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **v1.0 / v1.1** (frozen) | 2026-10-11/13 | **Dag–Sørensen on**, Glauert tip off, hub loss on | OSU $Re=10^6$ total drag | declared ring (3.3 $\epsilon$, 16 pts) | RA, DS, added mass off; equispaced layout added in v1.1; $m_f=1$ | first frozen definition. *Declared* D&S and ring sampling, but the Phase VI runs actually used Glauert tip loss and point sampling (found by the conformance check) | `validation-model-definition.md` (struck-through v1.1 rows), `validation-evidence-register.md` banner |
| **v1.2** | 2026-10-17 | **Glauert tip on**, D&S off | OSU $Re=10^6$ **pressure drag** | point | | made the definition match the evidence; pressure-drag polar adopted "for now" because it gave the best H 7 m/s power while the blade was mis-pitched | `validation-model-definition.md` banner; `p2-2-next-cycle-plan.md` |
| v1.2 A/B bench | 2026-10-18/21 | variants: Shen ($c_2=21$), D&S, ring sampling, Du–Selig RA, Chaviaropoulos–Hansen RA | | | | no isolated switch removed the speed-dependent error without breaking the root or the tip; Shen $c_2=21$ and D&S (as run then) over-loaded the tip | `alm-correction-flags.md` L7, L10 |
| **v1.3** | 2026-10-27 | **D&S on**, Glauert tip off, hub loss kept | OSU $Re=10^6$ **total** drag | point | **pitch reference at the tip chord** | the 3$^\circ$ pitch had been added at the zero-twist station (a geometry defect against [Hand2001]); the pressure-drag polar had compensated for it; total drag is consistent with measured shaft power | `validation-model-definition-v1-3-record.md`; `phasevi-tip-pitch-reference.md` |
| **v1.4** (production) | 2026-11-11 | v1.3 + **near-tip $F_{Cl}$** | as v1.3 | point | | the tip over-load common to ALM, AeroDyn BEM and OLAF with the same polar is the lifting-line virtual-camber effect; $F_{Cl}$ was adopted without fitting, for attached flow | `validation-model-definition-v1-4-record.md`; `tip-model-analysis.md` L9-L20 |

Repository-level records of the same changes: `CHANGELOG.md` sections "Phase VI: Model Definition v1.4 (v1.3 + near-tip correction F_Cl) adopted as the definition of record" (line 351), "Phase VI: Model Definition v1.3 adopted as the definition of record" (line 654) and "Phase VI v1.4 load validation: closure, H5/H6 window and registered tools" (line 296); every earlier definition stays reproducible as a frozen file or a registry variant (`config/model-definition-v1.2.yaml`, `config/model-definition-v1.3.yaml`, `config/model-variants.yaml`).

The qualitative reading of the chain is the following. (i) The mollification deficit and the virtual-camber deficit are two different effects; the Glauert factor, a BEM construct, under-loads the Phase VI tip where the Dag–Sørensen
correction over-loads it, and each is replaced by a physically derived correction rather than by a calibrated one. (ii) The geometry fix of v1.3 (pitch reference) and not a polar or tip-model change removed most of the speed dependence of the error.
(iii) With the Dag–Sørensen correction on, the remaining tip over-load is shared by every lifting-line-class model run with the same polar, which is what motivated $F_{Cl}$. The numerical evolution of the errors across these versions, from the retained data, is shown in section 02;
raw run directories of the older versions were largely removed in the 2026-11-17 disk clean-up, and any dataset that is no longer available is stated as such there.

### 5.2 ASM-specific history

- **ASM tip defect (found and fixed).** Until commit `3ed889b` the surface element never stored its projection width, so with `tipCorrection { epsilon 0; }` the Dag–Sørensen correction was silently zero for the ASM (the tip loading
  and power then differed strongly from the ALM; numbers in section 02). The defect was found by code reading (`odd/tasks/v13-adoption-asm.md` L27), confirmed by a discriminating run (L31) and pinned by an equivalence test that fails on the pre-fix library and passes after (L33). In the library of record
  the statement "D&S is inert on surface elements" is therefore **no longer true**; every ASM result in section 02 is from the fixed library, and any older ASM number must be treated as obsolete.
- **Chordwise shape.** Added 2026-11-14/17 as an opt-in (section 3.4); the production ASM remains the uniform split.

### 5.3 Levers examined and not adopted

`odd/tasks/model-improvements-register.md` lists every candidate with its status. Relevant here: the Shen tip constants (rejected), refitting them (forbidden), tip-width refinement and effective-velocity or ring sampling (not triggered:
halving $\epsilon$ did not move the tip loading), the filtered lifting line of [MartinezTossas2019] (no-go; offline estimate of the effect below the threshold; the generalisation to arbitrary chord is in [MartinezTossas2023]), the
vortex-based smearing corrections [MeyerForsting2019] [Kleine2023] (their authors report no accuracy gain from the non-iterative form; not a lever), and the polar Reynolds consistency issue at the root (candidate, owner decision).

---

## 6. Comparison with OpenFAST AeroDyn (BEM), OLAF and SOWFA

### 6.1 The four formulations in one paragraph each

**turbinesFoam ALM/ASM (this work).** Blade-element forces from 2-D polars at CFD-sampled velocity, projected into a URANS/LES flow solver; the wake, the induction and the tip and root vortices are computed by the flow solver, with two
explicit corrections for the lifting-line deficits of the actuator representation (section 2.7). Coupling to structures is through preCICE.

**AeroDyn BEM (OpenFAST).** Steady blade-element-momentum theory solved with the guaranteed-convergence formulation of [Ning2014] (the AeroDyn theory page states that "the formulation follows the description from Ning", [OpenFAST-AD] `theory.rst`), per-annulus induction
factors from momentum balance, Prandtl tip and hub loss flags (`TipLoss`, `HubLoss`), tangential induction and drag in the induction (`TanInd`, `AIDrag`, `TIDrag`), Glauert skew correction (`Skew_Mod=1`) and Oye dynamic inflow (DBEMT, $\tau_1,\tau_2$) for unsteady wake
([OpenFAST-AD] `input.rst`, `theory.rst`; the Prandtl form $F=\tfrac2\pi\cos^{-1}e^{-f}$, $f=B(R-r)/(2r\sin\phi)$ in [Moriarty2005]). Unsteady airfoil aerodynamics is selected by `UA_Mod` (Beddoes–Leishman variants, Oye, Boeing–Vertol); tower influence by the Powles or Eames shadow models.

**OLAF (OpenFAST free vortex wake).** A lifting-line representation of the blade (bound circulation tied to lift by the Kutta–Joukowski theorem, solved iteratively from the polar at control points) with a wake of Lagrangian vortex filaments convected by the local velocity
(RK4 or Euler), regularised by a core model (Rankine, Lamb–Oseen, Vatistas) with core spreading; "as opposed to the BEM methods, FVW methods do not rely on ad-hoc engineering models to account for dynamic inflow, skewed wake, tip losses, or ground
effects. These effects are inherently part of the model" ([OpenFAST-OLAF] `Introduction.rst`, `OLAFTheory.rst`). Dynamic stall is the AeroDyn `UA_Mod`.

**SOWFA ALM (NREL).** The OpenFOAM actuator line of the Simulator fOr Wind Farm Applications, descending from the original Sørensen–Shen model: element forces from polars at the **actuator point velocity** ([Jha2014] Sec. 2.1; [Muscari2024] implement their effective-velocity model in SOWFA, and [Churchfield2017] tests its alternatives in an NREL OpenFOAM actuator line solver), isotropic constant-width Gaussian projection with $\epsilon$ guidelines on $\epsilon/\Delta_{grid}$ and $\epsilon/c$ ([Jha2014]), and optional Shen or Glauert tip/root loss factors that multiply **both the lift and the drag
coefficients** ([Mohammadi2024] Sec. 2, which also gives SOWFA's Glauert root loss as the tip form with $R-r_p$ replaced by $r_p-R_{hub}$). SOWFA is coupled to OpenFAST ("coupled the OpenFOAM and FAST", [Yu2018]) and is
built for ABL LES of wind farms. The original SOWFA description of Churchfield et al. (2012) is not in the library.

### 6.2 Formulation comparison

| aspect | turbinesFoam ALM (v1.4) | turbinesFoam ASM | AeroDyn BEM | OLAF | SOWFA ALM |
| --- | --- | --- | --- | --- | --- |
| **flow representation** | resolved CFD velocity, body force in momentum eq. | same | annulus momentum balance (no flow field) | potential flow of vortex filaments | resolved CFD, body force |
| **velocity sampling** | point at the element (cell-point interpolation), span component removed | mean over $N=5$ chord strips | local inflow plus induction $a,a'$ from momentum balance at each annulus | velocity at lifting-line control points induced by all vorticity | point at the element ([Jha2014]); other methods in later work ([Churchfield2017], [Muscari2024]) |
| **angle of attack** | from sampled $\mathbf{U}_{rel}$ against the chord line; D&S correction added to $\mathbf{U}$ | same, on chord-averaged velocity | from the converged inflow angle $\phi$ minus twist/pitch ([Ning2014] solves for $\phi$) | $\alpha=\arctan(\mathbf{v}\cdot\mathbf{N}/\mathbf{v}\cdot\mathbf{T})$ at the control point | from sampled velocity |
| **polar use** | linear in $\alpha$; drag $Re$-rescaled, lift not (production) | same | table, `AFTabMod`, interpolation order `InterpOrd` | same table, $C_l$-based circulation iteration | table lookup |
| **force distribution** | 3-D isotropic Gaussian, $\epsilon=\max(2\sqrt[3]{V},c/4,C_dc/2)$ | $N$ Gaussians along the chord, $\epsilon=2\sqrt[3]{V}$ | none: sectional loads at the node, annulus averaged | none: bound circulation on a line, regularisation $r_c$ ($\approx2\times$ spanwise spacing by default guideline) | 3-D Gaussian, $\epsilon$ constant or guideline |
| **tip loss** | none by factor: Dag–Sørensen restores mollified induction + $F_{Cl}$ (virtual camber); Glauert tip optional (off) | same | Prandtl $F$ (`TipLoss`) on the induced velocity | none: inherent in trailed vorticity; the regularisation core controls the tip load | optional Shen/Glauert factor on $C_l$ and $C_d$ ([Mohammadi2024]) |
| **root / hub** | Prandtl hub loss, AeroDyn form ($\mathrm{hubRadius}$) | same | Prandtl hub loss (`HubLoss`) | inherent | Glauert root analogue ([Mohammadi2024]) |
| **dynamic stall / unsteady airfoil** | Leishman–Beddoes variants available, **off** | same | `UA_Mod` 0-7 | `UA_Mod` (AeroDyn) | not covered by the library sources |
| **wake model** | none: wake is the CFD solution (URANS/LES, includes expansion, rotation, turbulence) | same | momentum theory + Glauert/Buhl high-induction correction ([Moriarty2005], [Ning2014]) + skew; Oye DBEMT | free vortex wake, no turbulence or shear unless added | the CFD solution (ABL LES) |
| **rotational / 3-D blade effects** | RA models available, off | same | (optional in AeroDyn via the polar) | via the polar | via the polar |
| **tower / nacelle** | tower ALM and nacelle surface available; off in Phase VI, tower in IEA | same | tower shadow (`TwrShadow`), tower and nacelle drag flags | tower potential flow | not covered by the library sources |
| **coupling** | preCICE (`precice-openfoam-adapter`, `fsiOmega`) to an external structural solver | same, chordwise load for shell models | OpenFAST modules (ElastoDyn/BeamDyn…) | AeroDyn module inside OpenFAST | coupled to FAST ([Yu2018]) |
| **cost** | full CFD | full CFD | minutes | hours | full CFD |

### 6.3 Discussion

**Where the physics is shared.** All four codes are lifting-line-class representations: the blade enters through a sectional $C_l(\alpha)$ at a single chordwise point, so they share the virtual-camber limitation of section 2.7.1. This is why the same near-tip error is seen in the ALM, in AeroDyn BEM and in OLAF
run with the same polar, and why the correction of [Trigaux2024Thesis] applied offline reduces it in all three (`odd/tasks/tip-model-analysis.md` L10; numbers in section 02). A reference code with the same polar therefore validates the *implementation of the blade-element and induction coupling*, not the polar and not
the lifting-line limit; the polar input is common (OpenFAST option table in `turbinesFoam/validation/phaseVI/openfast/README.md`: `UA_Mod 0`, `AFTabMod 1`, `BEM_Mod 2`, `TipLoss`/`HubLoss` True, `Wake_Mod` 1 or 3).

**Tip.** BEM models the finite number of blades by an analytical loss factor *on the induction*; OLAF needs no factor because the trailed vorticity is explicit; an ALM needs a correction because smearing the force removes part of the explicit trailed-vorticity induction. The Dag–Sørensen
correction is, in effect, the OLAF mechanism (Biot–Savart of a prescribed helix) used only to *restore the part the Gaussian removed*, with the same Lamb–Oseen core relation that links $\epsilon$ in the ALM to the regularisation radius in a vortex method. A BEM-style factor multiplying the coefficients ([Shen2005],
as used in SOWFA) is a different, empirical device: it was derived for a BEM relation between velocity and force that the ALM does not have ([Mohammadi2024] Sec. 2), and under-loads the Phase VI tip in our runs (section 5.1; numbers in section 02).
One structural difference in the implementation: SOWFA's factor multiplies $C_l$ and $C_d$, ours multiplies $C_l$ only, in both the Glauert factor and $F_{Cl}$.

**Wake.** The ALM/ASM wake (expansion, rotation, ground and tunnel effects, shear, turbulence) is the CFD solution, which BEM represents with momentum theory plus empirical corrections (Glauert/Buhl, skew, DBEMT) and OLAF with a free vortex wake without resolved turbulence (viscous diffusion enters only through core spreading). This is the capability that matters for wake-interaction and FSI studies; it is paid for in
cost and in numerical sensitivity (width $\epsilon$, mesh, time step), which is why numerical independence is part of the validation (section 02/03, ladder tests).

**Projection and regularisation.** The default regularisation guideline of OLAF (core radius about twice the average spanwise spacing, `RegDeterMethod=1`) parallels the Gaussian width $\epsilon=2\Delta$ of [Troldborg2008]: in both, the cutoff is dictated by the discretisation and not by the physical blade thickness, and
in both it is the origin of the tip error that has to be corrected or tolerated.

**Dynamic stall and unsteady aerodynamics.** AeroDyn's `UA_Mod` family acts on the polar of each station; the turbinesFoam dynamic-stall classes do the same on $C_l,C_d,C_m$ but are not in the definition of record, because the validated operating points are attached and steady; the unsteady and stalled regimes are limitations (section 7).

**Coupling.** OpenFAST couples modules in one executable; the turbinesFoam coupling boundary is preCICE, so any preCICE structural participant works, with the rotor speed supplied through `fsiOmega` and the element or blade-surface forces exchanged through the adapter.

---

## 7. Limits of the formulation as implemented

1. **Attached flow only.** The production definition is validated for attached flow (Phase VI up to about 8 m/s; 9-10 m/s depends on the inboard stall). Above that the polar is the leading limit; $F_{Cl}$ is a fixed factor of $C_l$ derived for $\alpha=3$-$7^\circ$ and is an extrapolation in stall. Stall tables are reported with $F_{Cl}$ on and off side by side
   (`odd/tasks/validation-model-definition-v1-4-record.md`; numbers in section 02).
2. **Root.** No 3-D rotational (stall-delay) model is active, so the inboard station is over-predicted in attached flow and under-predicted once the root stalls; it is documented, not tuned, and out of scope for FSI loads (`odd/tasks/tip-model-analysis.md` S4).
3. **Tip.** The Dag–Sørensen correction assumes a prescribed, axisymmetric helical wake and disables itself in yawed or tilted flow (`axialFlowTurbineALSource.C:918-925`); $F_{Cl}$ was derived on a steady translating wing with a 2-D or 3-D mollification of $\sigma=c/4$ and is evaluated once from the undeformed
   geometry. For a flexible blade under FSI the effective tip distance must be refreshed from the moving element chain; this is **not done** (`actuatorLineSource.C:394-402`).
4. **Width.** on the coarse production mesh $\epsilon$ (0.63 m) exceeds the local chord over the outer half of the blade (less so on the finer meshes), so the line cannot resolve chordwise structure; the ASM does not remove this.
5. **Lag.** The end-effect factor and the Dag–Sørensen correction are explicit and lagged by one pass.
6. **Not modelled in Phase VI:** tunnel walls (blockage), tower and nacelle (section 2.10), yaw (the renderer does not generate yawed inflow).

### 7.1 Implementation notes: deviations from the cited formulations (to be fixed or quantified)

| item | what the code does | reference form | status |
| --- | --- | --- | --- |
| Glauert/Shen tip coordinate | $r^*=$ blade-arc fraction from the root (`rootDistance`) | $r/R$ ([Moriarty2005] Eq. 8) | equal only for $r_{hub}\to0$; affects only the discontinued Glauert-tip arm; effect not quantified |
| tip-loss factor target | multiplies $C_l$ only | SOWFA: $C_l$ and $C_d$ ([Mohammadi2024]); BEM: on induction | by design; not studied separately |
| drag Reynolds rescaling | active whenever a reference $Re$ is declared, even with `liftReCorrExp 0` | records speak of "no Reynolds correction" for the lift only | effect not quantified |
| D&S circulation smoothing | extra Gaussian filter of $\Gamma$ | none in [DagSorensen2020] | offline replay: does not explain the tip residual |
| D&S iteration | one lagged explicit pass | iterative per step for wings | offline replay: not a significant effect |
| $F_{Cl}$ vs $F_l$ | $F_{Cl}$ only | thesis: $F_l=1-(1-F_{Cl})(1-F_{\alpha_e})$ | by design, to avoid double counting with D&S |
| renderer default | `near_tip_correction` default off; committed case twins have it on | v1.4 record | a plain Phase VI render without `--near-tip-correction on` or `VARIANT=v1.4` is v1.3 (record follow-up) |

---

## 8. Summary

The production flow-solver representation of the rotor is a blade-element actuator line (and its chord-strip variant, the actuator surface) with point- or chord-averaged velocity sampling, a mesh-based Gaussian projection of width $2\sqrt[3]{V}$,
the OSU S809 total-drag polar, and a tip treatment made of two derived, un-fitted corrections: the Dag–Sørensen induced-velocity correction for the mollification deficit and the Trigaux $F_{Cl}$ virtual-camber factor, with the BEM-type Glauert tip factor off and the Prandtl hub loss on.
Relative to AeroDyn BEM it adds the resolved wake and the actuator-width physics; relative to OLAF it replaces the filament wake with the CFD wake and restores through a Biot–Savart correction the part of the tip induction that the smearing removes; relative to SOWFA's ALM
it differs in the tip model (induction restoration and a near-tip lift factor instead of a coefficient factor), in the root factor (AeroDyn form) and in the availability of a chord-averaged surface element. Where the model is valid and where it is not is the subject of sections 02 and 03.

---

### References used

Keys follow the paper library `turbinesFoam/articles/` (file in parentheses), the registry `REFERENCES.md` (marked *registry*), or the OpenFAST documentation under `refs/openfast/docs/`. Details were checked against the library text where noted.

- **[Troldborg2008]** N. Troldborg, *Actuator Line Modeling of Wind Turbine Wakes*, PhD thesis, Technical University of Denmark, June 2008 (`niels_troldborg.pdf`, `Thesis.pdf`). Checked: $\epsilon=2\Delta r$ choice, Sec. 3.2.
- **[Jha2014]** P. K. Jha, M. J. Churchfield, P. J. Moriarty, S. Schmitz, "Guidelines for Volume Force Distributions Within Actuator Line Modeling of Wind Turbines on Large-Eddy Simulation-Type Grids", *J. Sol. Energy Eng.* 136(3):031003 (2014), DOI 10.1115/1.4026252 (`sol_136_03_031003.pdf`). Checked: Sec. 2.1 (Eqs. 2-3, point sampling at the element centre), Sec. 3.3 ($\epsilon/c=0.25$, $\epsilon/\Delta_{grid}\gtrsim4$), Eq. 9.
- **[Churchfield2017]** M. Churchfield, S. Schreck, L. A. Martínez-Tossas, C. Meneveau, P. R. Spalart, "An Advanced Actuator Line Method for Wind Energy Applications and Beyond", NREL preprint, AIAA SciTech 2017 (`67611.pdf`). Checked: point sampling as the common practice, isotropic Gaussian of fixed width, Phase VI application.
- **[Mohammadi2024]** M. M. Mohammadi, H. Olivares-Espinosa, G. P. Navarro Diaz, S. Ivanell, "An actuator sector model for wind power applications: a parametric study", *Wind Energy Sci.* 9:1305-1321 (2024), DOI 10.5194/wes-9-1305-2024 (`Mohammadi2024_actuator-sector-model-parametric.pdf`). Checked: Shen/Glauert corrections applied to lift and drag coefficients; SOWFA root loss; Eqs. 7-9.
- **[Shen2005]** W. Z. Shen, R. Mikkelsen, J. N. Sørensen, C. Bak, "Tip loss corrections for wind turbine computations", *Wind Energy* 8(4):457-475 (2005), DOI 10.1002/we.153 (`Wind Energy - 2005 - Shen - Tip loss corrections ….pdf`). Checked: $c_1\approx0.125$, $c_2=21$, shift 0.1 (Eq. 26).
- **[DagSorensen2020]** K. O. Dağ, J. N. Sørensen, "A new tip correction for actuator line computations", *Wind Energy* 23(2):148-160 (2020), DOI 10.1002/we.2419 (`Wind Energy - 2019 - Dağ - A new tip correction ….pdf`). Checked: Eqs. 15, 17-19, 21-27, wake of two revolutions at 2$^\circ$.
- **[Trigaux2024Thesis]** F. Trigaux, *Scale-resolved aero-servo-elastic simulation of large wind turbines using the actuator line method*, PhD thesis, UCLouvain, 2024 (`thesis_FTrigaux_2024.pdf`). Checked: Eqs. 3.17-3.18, 3.22-3.23, 3.29-3.32, App. C Tables C.2-C.3, the "not sufficient" statement of the Ch. 3 introduction.
- **[Trigaux2024]** F. Trigaux, T. Villeneuve, G. Dumas, G. Winckelmans, "Near-tip correction functions for the actuator line method to improve the predicted lift and drag distributions", *J. Fluid Mech.* 989, A1 (2024), DOI 10.1017/jfm.2024.461 (*registry*; PDF not in the library, content as Ch. 3 of the thesis).
- **[MartinezTossas2017]** L. A. Martínez-Tossas, M. J. Churchfield, C. Meneveau, "Optimal smoothing length scale for actuator line models of wind turbine blades based on Gaussian body force distribution", *Wind Energy* 20:1083-1096 (2017), DOI 10.1002/we.2081 (`Wind Energy - 2017 - Martínez-Tossas - Optimal smoothing length scale ….pdf`). Checked: optimum $0.14c$ symmetric airfoil; drag-force nonlinearity relation (Eqs. 19-21).
- **[MartinezTossas2019]** L. A. Martínez-Tossas, C. Meneveau, "Filtered lifting line theory and application to the actuator line model", *J. Fluid Mech.* 863:269-292 (2019), DOI 10.1017/jfm.2018.994 (`Sci-Hub. _ ,.pdf`).
- **[MartinezTossas2023]** L. A. Martínez-Tossas, P. Sakievich, M. J. Churchfield et al., "Generalized filtered lifting line theory for arbitrary chord lengths and application to wind turbine blades", *Wind Energy* (2023), DOI 10.1002/we.2872 (`Wind Energy - 2023 - Martínez-Tossas - Generalized ….pdf`; volume not verified).
- **[Caprace2019]** D.-G. Caprace, P. Chatelain, G. Winckelmans, "Lifting line with various mollifications: theory and application to an elliptical wing", *AIAA J.* (2019) (`main_AIAA.pdf`, preprint; volume and pages from `odd/tasks/tip-model-analysis.md` L7, not re-verified in the PDF).
- **[MeyerForsting2019]** A. R. Meyer Forsting, G. R. Pirrung, N. Ramos-García, "A vortex-based tip/smearing correction for the actuator line", *Wind Energy Sci.* 4:369-383 (2019), DOI 10.5194/wes-4-369-2019 (`wes-4-369-2019.pdf`). Checked: abstract.
- **[Kleine2023]** V. G. Kleine, A. Hanifi, D. S. Henningson, "Non-iterative vortex-based smearing correction for the actuator line method", *J. Fluid Mech.* 961, A29 (2023), DOI 10.1017/jfm.2023.237 (`non-iterative-vortex-based-smearing-correction-….pdf`, `2206.05448v3.pdf`). Checked: abstract.
- **[Xie2021]** S. Xie, "An actuator-line model with Lagrangian-averaged velocity sampling and piecewise projection for wind turbine simulations", *Wind Energy* (2021), DOI 10.1002/we.2619 (`Wind Energy - 2021 - Xie ….pdf`).
- **[Muscari2024]** C. Muscari, P. Schito, A. Viré, A. Zasso, J. W. van Wingerden, "The effective velocity model: an improved approach to velocity sampling in actuator line models", *Wind Energy* 27:447-462 (2024), DOI 10.1002/we.2894 (`Wind Energy - 2024 - Muscari ….pdf`; author list as printed on the title page, not re-verified in full).
- **[Zormpa2024]** M. Zormpa, F. Zilic de Arcos, X. Chen, C. R. Vogel, R. H. J. Willden, "The effect of flow sampling on the robustness of the actuator line method", *Wind Energy* 28:e2965 (2025), DOI 10.1002/we.2965 (`Wind Energy - 2024 - Zormpa ….pdf`).
- **[Jost2018]** E. Jost, L. Klein, H. Leipprand, T. Lutz, E. Krämer, "Extracting the angle of attack on rotor blades from CFD simulations", *Wind Energy* 21:807-822 (2018) (`Wind Energy - 2018 - Jost ….pdf`). Checked: abstract.
- **[Massie2019]** L. Massie, P. Ouro, T. Stoesser, Q. Luo, "An Actuator Surface Model to Simulate Vertical Axis Turbines", *Energies* 12(24):4741 (2019), DOI 10.3390/en12244741 (`Oura Barba P - An actuator surface ....pdf`). Checked: Eq. 13 and the $\epsilon$ sentence; force "distributed evenly across the actuator points describing the chord-line".
- **[YangSotiropoulos2018]** X. Yang, F. Sotiropoulos, "A new class of actuator surface models for wind turbines", *Wind Energy* (2018), DOI 10.1002/we.2162, arXiv:1702.02108v4 (`1702.02108v4.pdf`). Checked: Eqs. 4-8, 17-18 (volume and pages not verified; *registry*).
- **[Shen2007]** W. Z. Shen, J. N. Sørensen, J. H. Zhang, "Actuator surface model for wind turbine flow computations", *Proc. European Wind Energy Conference 2007* (`proceeding_shen.pdf`). Checked: Sec. 3.2 empirical chordwise force distribution from XFOIL pressure differences.
- **[Kim2015]** T. Kim, S. Oh, K. Yee, "Improved actuator surface method for wind turbine application", *Renewable Energy* 76:16-26 (2015), DOI 10.1016/j.renene.2014.11.002 (`1-s2.0-S0960148114007162-main.pdf`). Checked: abstract.
- **[Santoni2024]** C. Santoni, F. Sotiropoulos, A. Khosronejad, "A comparative analysis of actuator-based turbine structure parametrizations for high-fidelity modeling of utility-scale wind turbines under neutral atmospheric conditions", *Energies* 17(3):753 (2024), DOI 10.3390/en17030753 (`energies-17-00753.pdf`). Checked: abstract, mean power discrepancy 0.3 %.
- **[Liu2022]** L. Liu, L. Franceschini, D. F. Oliveira et al., "Evaluating the accuracy of the actuator line model against blade element momentum theory in uniform inflow", *Wind Energy* 25:1046-1059 (2022) (`Wind Energy - 2022 - Liu ….pdf`). Checked: turbinesFoam functions adapted from SOWFA.
- **[Yu2018]** Z. Yu, X. Zheng, Q. Ma, "Study on actuator line modeling of two NREL 5-MW wind turbine wakes", *Appl. Sci.* 8:434 (2018) (`applsci-08-00434.pdf`). Checked: SOWFA description and turbinesFoam lineage.
- **[Hand2001]** M. M. Hand et al., "Unsteady Aerodynamics Experiment Phase VI: Wind Tunnel Test Configurations and Available Data Campaigns", NREL/TP-500-29955 (2001), DOI 10.2172/15000240 (`29955.pdf`). Checked: pitch definition (p. 20), S809 airfoil.
- **[Moriarty2005]** P. J. Moriarty, A. C. Hansen, "AeroDyn Theory Manual", NREL/TP-500-36881 (2005) (`36881.pdf`). Checked: Prandtl tip-loss Eqs. 7-8.
- **[Ning2014]** S. A. Ning, "A simple solution method for the blade element momentum equations with guaranteed convergence", *Wind Energy* (2014), DOI 10.1002/we.1636 (`ning2013.pdf`; volume and pages not re-verified).
- **[OpenFAST-AD]** OpenFAST documentation, AeroDyn: `refs/openfast/docs/source/user/aerodyn/theory.rst`, `input.rst`, `theory_ua.rst` (v5-era). Checked: BEM formulation after [Ning2014], `TipLoss`/`HubLoss`, `Skew_Mod`, DBEMT, `UA_Mod`.
- **[OpenFAST-OLAF]** OpenFAST documentation, OLAF: `refs/openfast/docs/source/user/aerodyn-olaf/OLAFTheory.rst`, `Introduction.rst` (the OLAF user's guide and theory manual, [Shaler2020] in *registry*). Checked: lifting-line circulation, $C_l$-based iteration, Lagrangian filaments, regularisation.
- **[OuakkiArbaoui2023]** Y. Ouakki, A. Arbaoui, "Verification, calibration, and validation of stall delay models using NREL phase VI and MEXICO data", *J. Renew. Sustain. Energy*, DOI 10.1063/5.0104437 (`JRSE22-AR-00883-1d.pdf`).
- **[BurgosTafur2020]** B. S. Burgos Tafur et al., "On the calibration of rotational augmentation models for wind turbine load estimation by means of CFD simulations", *Acta Mech. Sin.* 36(2):306-319 (2020), DOI 10.1007/s10409-020-00949-0 (`Sci-Hub. _ 2,.pdf`). Checked: abstract (Chaviaropoulos–Hansen baseline).
- **[DuSelig1998]** Z. Du, M. S. Selig, "A 3-D stall-delay model for horizontal axis wind turbine performance prediction", AIAA-98-0021 (1998), DOI 10.2514/6.1998-21 (*registry*; equations used as transcribed in [OuakkiArbaoui2023]).
- **[LeishmanBeddoes1989]** J. G. Leishman, T. S. Beddoes, "A Semi-Empirical Model for Dynamic Stall", *J. Am. Helicopter Soc.* 34(3):3-17 (1989), DOI 10.4050/jahs.34.3 (*registry*).
- **[Bachant2016]** P. Bachant, A. Goude, M. Wosnik, "Actuator line modeling of vertical-axis turbines", arXiv:1605.01449 (2016) (*registry*; Zenodo DOI not verified).

### Missing from library

References that the text relies on, or that a reader will expect, but whose PDF is **not** in `turbinesFoam/articles/`. None of the claims above depends on their content except where marked "second-hand".

1. **Sørensen and Shen (2002)**, the original actuator line paper ("Numerical modeling of wind turbine wakes", *J. Fluids Eng.* — bibliographic details to be confirmed). Used only second-hand, through [Jha2014] and [Churchfield2017].
2. **Churchfield et al. (2012)**, "A Large-Eddy Simulation of Wind-Plant Aerodynamics", 50th AIAA Aerospace Sciences Meeting, DOI 10.2514/6.2012-537: the SOWFA ALM description. The citation is taken from the reference list of [Mohammadi2024]; no claim in the SOWFA column rests on this paper directly. A SOWFA user manual or the NREL SOWFA documentation would also be useful for dynamic stall and tower/nacelle models of SOWFA, which the library sources do not cover.
3. **Trigaux et al. (2024), JFM 989, A1** (near-tip correction functions): PDF absent; its Ch. 3 content is in [Trigaux2024Thesis].
4. **Prandtl (tip loss) and Glauert (1935)** primary sources: only through [Shen2005] and [Moriarty2005]; `REFERENCES.md` records "[GlauertPrandtl]: primary source not identified".
5. **Chaviaropoulos and Hansen (2000)**, **Du and Selig (1998)**, **Lindenburg (2004)**, **Leishman and Beddoes (1989)**: registry entries only, no PDFs; the rotational-augmentation and dynamic-stall equations were not re-verified against the originals here (Du–Selig through [OuakkiArbaoui2023]).
6. **Ramsay et al. (1995)** (NREL/TP-442-7817) and **Somers (1997)** (NREL/SR-440-6918), the S809 airfoil and OSU polar sources: listed as not verified in `REFERENCES.md`.
7. **Shaler, Branlard, Platt (2020)**, the OLAF user's guide and theory manual (NREL/TP-5000-75959): the OpenFAST documentation under `refs/openfast/docs/` is used instead.
8. **Simms et al. (2001)**, the NREL blind comparison of Phase VI predictions: needed to position this ALM/ASM among published Phase VI computations (the evidence register records it as "NOT in `articles/`").
