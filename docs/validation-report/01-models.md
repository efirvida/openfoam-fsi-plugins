# 1 Models: the actuator line and actuator surface formulations of turbinesFoam

**Question and answer.** *What physical model of the rotor does the flow solver carry, and how is it configured for the cases of
Sections 2 and 3?* The rotor is replaced by a body force in the momentum equation: each blade element returns a sectional force
from a two-dimensional polar evaluated at the CFD velocity at the element, and the force is spread over the grid with a Gaussian of
width $\epsilon$ (actuator line model, ALM) or over five chordwise strips (actuator surface model, ASM). The **production
definition** (Table 1.2) adds two derived tip corrections, Dag–Sørensen and Trigaux $F_{Cl}$, and the Prandtl hub loss at the root;
the IEA runs differ from it in the points of Table 1.3. This section describes the physics and the numerics as implemented and
contains no results: only *inputs* of the model (constants, widths, table entries) appear here. History, deviations from the cited
formulations, the full comparison table and the provenance of every statement are in App. A.

**Wording used throughout the report.** The *production definition* is the configuration of Table 1.2, with point velocity
sampling and both tip corrections. It was fixed *after* comparing variants on the same Phase VI S and H data (App. A.2): the
Phase VI results of Section 2 are consistency checks of an a-posteriori choice, not blind predictions. The IEA cases of
§3.2–§3.6 use the *IEA configuration* (ring sampling, no near-tip correction); §3.7 runs the production definition on the IEA 3.4,
15 and 22 MW rotors. What was not tuned is stated where it arises (§1.5.3). The hold-out sets, the Phase VI pitch sequences and
yaw, have not been run.

---

## 1.1 Notation and glossary-lite

**Table 1.1 — symbols used in §1.**

| symbol | meaning |
| --- | --- |
| $e$, $b$, $B$ | blade element (index), blade (index), number of blades |
| $\mathbf{x}_e$ | element position (the chord-mount point of the element) |
| $c$, $\Delta s$ | local chord, element span length |
| $\hat{\mathbf{c}}$, $\hat{\mathbf{s}}$, $\hat{\mathbf{n}}$ | unit chord, span and planform-normal vectors; $\hat{\mathbf{n}}=-(\hat{\mathbf{c}}\times\hat{\mathbf{s}})/\lVert\cdot\rVert$ |
| $\mathbf{U}$, $\mathbf{V}_e=\boldsymbol{\Omega}\times\mathbf{r}_e$ | resolved CFD velocity field; element velocity due to the rotation |
| $\mathbf{U}_{rel}$, $\alpha$, $\phi$, $Re$ | relative velocity, angle of attack, inflow angle to the rotor plane, chord Reynolds number |
| $C_l$, $C_d$ | polar lift and drag coefficients of the 2-D section |
| $\epsilon$ | Gaussian projection width, $\eta_\epsilon\propto\exp[-(d/\epsilon)^2]$; $h$ the local cell size, $V$ the cell volume ($h\simeq\sqrt[3]{V}$) |
| $m_f$ | mesh factor multiplying the mesh term of $\epsilon$ (`meshFactor`) |
| $r$, $R$, $r_{hub}$ | local radius, rotor radius, hub-surface radius |
| $F_{Cl}$, $f_e$ | near-tip lift factor (Trigaux) and end-effect factor (Glauert/Shen), both acting on $C_l$ only |
| $C_P$, $C_Q$, $C_T$ | power, torque and thrust coefficients, normalised with $A=\pi R^2$ (§1.3.4) |
| $c_n$, $c_t$ | sectional force coefficients normal and tangential to the chord line (reported in Sections 2–3) |

**Acronyms.** ALM actuator line model; ASM actuator surface model; D&S Dag–Sørensen (induced-velocity tip correction); RA
rotational augmentation (3-D stall-delay models, e.g. Du–Selig); BEM blade-element momentum theory; FVW free vortex wake;
OLAF the OpenFAST free-vortex-wake module; SOWFA NREL's Simulator fOr Wind Farm Applications (an OpenFOAM actuator line code);
URANS unsteady Reynolds-averaged Navier–Stokes; UAE NREL Unsteady Aerodynamics Experiment (Phase VI rotor); OSU Oregon State
University (source of the S809 polar); TSR tip-speed ratio $\lambda=\Omega R/U_\infty$. The full list is in App. D.

---

## 1.2 Models at a glance and production configuration

| name | OpenFOAM class | one-line description |
| --- | --- | --- |
| **ALM** | `actuatorLineElement` inside `actuatorLineSource` | one Gaussian-smeared body force per blade element, inflow sampled at one point (production definition) or on a ring around it (optional, Table 1.3) |
| **ASM** | `actuatorSurfaceElement` (derived from `actuatorLineElement`) | the same element force spread over $N=5$ chordwise strips, chord-averaged inflow |

A third representation (a force deposited on blade-surface nodes, "ASM+mesh") was investigated and discarded for this report; it is
neither described nor evaluated here.

**Table 1.2 — production definition.** The configuration of the Phase VI runs of Section 2 and of the point-sampling cases of §3.7;
Table 1.3 lists where the IEA runs differ.

| knob | production definition | solver default | rationale / reference |
| --- | --- | --- | --- |
| pitch reference | tip chord | n/a (generator) | [Hand2001] p. 20 |
| polar | S809 OSU $Re=10^6$, total drag | none | measured power includes skin friction |
| lift $Re$ rescaling (`liftReCorrExp`) | 0 (lift not rescaled) | 0.23 | §1.4.4 |
| drag $Re$ rescaling | active (declared $Re=10^6$) | active if $Re$ declared | §1.4.4 |
| velocity sampling | point at the element | point | §1.4.2; [Zormpa2024] |
| ALM width | $\max(2m_f\sqrt[3]{V},c/4,C_dc/2)$, $m_f=1$ | $m_f=2$ | [Troldborg2008], [Jha2014] |
| ASM width / strips | $2m_f\sqrt[3]{V}$, $m_f=1$; $N=5$ | $m_f=2$; $N=5$ | [Massie2019] |
| $\epsilon/c$ | <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f --> inboard to <!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f --> at the tip (Table 1.5) | — | §1.4.6 |
| Glauert tip factor | off | on | §1.5.4 |
| root (hub) loss | on, `hubRadius 0.5083` | off | §1.5.5 |
| Dag–Sørensen tip correction | on: 2 turns, 2$^\circ$ steps, $\epsilon=0$ (element's own) | off | [DagSorensen2020] |
| near-tip $F_{Cl}$ (Trigaux, 3-D, $\sigma=c/4$) | on ($F_{Cl}$ only) | off | [Trigaux2024Thesis] |
| rotational augmentation, dynamic stall, added mass | off | off | §1.4.7 |
| blade layout | equispaced, $\Delta s=\min(0.05\,\mathrm{m},h/2)$ | n/a | [Jha2014] Eq. 9 |
| tower, nacelle | none | n/a | §1.4.8 |

**Table 1.3 — where the IEA runs differ from the production definition.** Everything not listed is as in Table 1.2. The *ring
cases* are the ALM with ring sampling; the *point cases* are the production definition on the IEA rotors (§3.7).

| knob | production definition | IEA runs | used in |
| --- | --- | --- | --- |
| pitch reference | tip chord | AeroDyn blade table ($\text{pitch}=-(\text{twist}+\text{collective})$) | all IEA runs |
| polar | S809 OSU $Re=10^6$, total drag | station polars of the AeroDyn tables, nominal $Re=3\times10^6$ (declared for the drag rescaling) | all IEA runs |
| velocity sampling | point | ring: radius $3.3\,\epsilon$, <!-- BEGIN value:iea/configuration/iea/sampling_points|d -->16<!-- END value:iea/configuration/iea/sampling_points|d --> points, ALM only (the ASM always uses chord strips) | §3.2–§3.6 and the ring cases of §3.7 |
| $\epsilon/c$ | <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f --> to <!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f --> | $\epsilon=2h$; <!-- BEGIN value:overview/scaling/iea15/eps_over_c_min|.2f -->0.68<!-- END value:overview/scaling/iea15/eps_over_c_min|.2f --> to <!-- BEGIN value:overview/scaling/iea15/eps_over_c_max|.2f -->1.82<!-- END value:overview/scaling/iea15/eps_over_c_max|.2f --> over r/R 0.30–0.95 and <!-- BEGIN value:overview/scaling/iea15/eps_over_c_tip|.1f -->7.5<!-- END value:overview/scaling/iea15/eps_over_c_tip|.1f --> at the tip chord (15 MW; Table 1.5) | all IEA runs |
| Glauert tip factor | off | **on** in the mesh-screening runs (earlier library) | §3.3 |
| root (hub) loss | `hubRadius 0.5083` | `hubRadius` of the rotor (3.97 m for the 15 MW rotor) | all IEA runs |
| near-tip $F_{Cl}$ | on | **off** | §3.2–§3.6 (on in every case of §3.7) |
| time step | 1 ms, 835 steps per revolution | <!-- BEGIN value:iea/configuration/iea/dt_rule|.2f -->0.95<!-- END value:iea/configuration/iea/dt_rule|.2f --> cell per tip step (the IEA rule), <!-- BEGIN value:iea/configuration/iea/steps_per_rev|d -->427<!-- END value:iea/configuration/iea/steps_per_rev|d --> steps per revolution at 15 MW | all IEA runs |
| blade layout | equispaced, $\Delta s=\min(0.05\,\mathrm{m},h/2)$ | 147 elements per blade, about 0.8 m spacing (15 MW) | all IEA runs |
| tower, nacelle | none | tower as actuator line; nacelle optional | all IEA runs (nacelle: §3.5) |

**Table 1.4 — version labels.** Version labels of the earlier definitions appear in Appendix A only; the table below is the one
place in the body where they are mapped to the production definition.

| label | what distinguishes it from the next | used for |
| --- | --- | --- |
| v1.0 / v1.1 | declared D&S + ring sampling; the Phase VI runs actually used Glauert tip + point sampling | not used for results |
| v1.2 | Glauert tip on, pressure-drag polar, 3° pitch added at the zero-twist station | Section 2 version evolution |
| v1.3 | D&S on, Glauert tip off, total-drag polar, pitch reference at the tip chord | Section 2 version evolution; the IEA D&S arm has this tip treatment, with ring sampling (Table 1.3) |
| **v1.4 = production definition** | v1.3 + near-tip $F_{Cl}$ | Section 2 headline results |

---

## 1.3 Common framework

### 1.3.1 The blade as a body force in the momentum equation

Both models replace the blades by a force field $\mathbf{f}(\mathbf{x},t)$ added to the momentum equation of the incompressible
solver, so that the wake, the tip and root vortices and the blade-induced velocity field are produced by the flow solver itself
rather than by an analytical wake model. The element forces are computed from tabulated two-dimensional polars (the blade-element
step) and projected back to the grid:

$$
\frac{\partial \mathbf{U}}{\partial t}+\nabla\!\cdot(\mathbf{U}\mathbf{U})=-\frac{1}{\rho}\nabla p+\nabla\!\cdot(\nu_{eff}\nabla\mathbf{U})+\frac{1}{\rho}\mathbf{f},
\qquad
\mathbf{f}(\mathbf{x})=-\sum_{b}\sum_{e}\mathbf{F}_{e}\,\eta_{\epsilon_e}\!\left(\lVert\mathbf{x}-\mathbf{x}_e\rVert\right).
$$

The field is the reaction of the blade force on the fluid (hence the minus sign). This is the actuator line concept of Sørensen and
Shen, used here through its description in [Jha2014] (Sec. 2.1, Eqs. 2-3) and [Churchfield2017]; the original paper is not in the
library (see "Missing from library" in references.md). The implementation lineage of the library functions (interpolation,
Gaussian projection, vector rotation) is NREL's SOWFA, as stated by [Liu2022] and [Yu2018]; the code base started as turbinesFoam
[Bachant2016].

**Physical picture.** The flow solver never sees a blade: no surface, no boundary layer, no pressure and suction side. It sees a
momentum source of total strength equal to the blade force, distributed over a cloud of width $\epsilon$ around each element. Three
consequences follow and recur in Sections 2 and 3. (i) The *induction* at the blade is produced by the flow solver: the smeared
bound force induces the velocity that reduces the angle of attack, and the trailed vorticity of the loading gradient forms the tip
and root vortices, with cores of size $\epsilon$ instead of a viscous core. (ii) The blade *loading* is not computed from the
flow around the section but from a two-dimensional polar evaluated at the sampled velocity; the model is therefore exactly as
good as that sampled velocity and that polar. (iii) Whenever $\epsilon$ is as large as the chord or larger — the normal situation
on a mesh with a few cells per chord (§1.4.6) — the chordwise structure of the loading cannot be resolved by the flow, and the
induced velocity at the element is the velocity of a *mollified* vortex system. This lowers the induction near the tip, which is
why two tip corrections are needed (§1.5).

### 1.3.2 The Gaussian projection kernel

$$
\eta_\epsilon(d)=\frac{1}{\epsilon^{3}\pi^{3/2}}\exp\!\left[-\left(\frac{d}{\epsilon}\right)^{2}\right]
$$

is the isotropic three-dimensional Gaussian of [Jha2014] Eq. 3 and [Massie2019] Eq. 13. It is evaluated on all cells within
$c+\epsilon\sqrt{\ln 10^{3}}$ of the element, where the kernel has dropped to $10^{-3}$ of its peak. The kernel is normalised
analytically, not renormalised on the discrete mesh, so preservation of the total force is approximate (checked by the
conservation tests listed in App. A.1).

### 1.3.3 Algorithm of one time step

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

*Fig. 1.1 — one time step of the ALM/ASM. Blocks B and C (rotor-level corrections) are computed before the elements are updated,
that is from the relative velocity, lift coefficient and projection width stored by the previous pass: they are explicit and lagged
by one pass.*

### 1.3.4 Rotor kinematics and performance integrals

The rotor is rotated by $\Omega\,\Delta t$ per step about its axis; $\Omega$ is prescribed, or supplied by the `coupledAngularVelocity` Function1
when the rotor speed is a preCICE quantity (FSI). Torque is the projection on the axis of the sum of the blade moments about the
rotor origin, and the coefficients are normalised with the frontal area $A=\pi R^2$:

$$
Q=\Big(\sum_{b}\sum_e \mathbf{r}_e\times\mathbf{F}_e\Big)\!\cdot\hat{\mathbf{a}},\qquad
C_Q=\frac{Q}{\tfrac12 A R\,U_\infty^2},\qquad C_P=C_Q\,\lambda .
$$

The element output also reports chord-referenced normal and tangential force coefficients $c_n$, $c_t$, the quantities compared with
the pressure-tap integrals of the experiment in Section 2.

---

## 1.4 Actuator Line Model (ALM)

### 1.4.1 Blade discretisation

Each blade is a chain of elements built from rows (axial offset, radius, azimuth, chord, chord-mount fraction, pitch). For Phase VI the
outboard stations carry a chord mount of 0.3 (0.5 on the root cylinders); the solver default is 0.25. The element position
$\mathbf{x}_e$ is the chord-mount point, and it is **the point at which the flow is sampled and the force is applied**. Production
blades use the equispaced layout $\Delta s=\min(0.05\ \mathrm{m},h/2)$ with the root stations verbatim, so that the actuator spacing is at
most half a cell, finer than the $\Delta b/\Delta_{grid}\approx1.5$ recommended in [Jha2014] (Eq. 9). The blade pitch follows
[Hand2001]: "blade pitch is defined as the angle between the blade tip chord line and the plane of the turbine disk" (p. 20).

### 1.4.2 Velocity sampling

**Production definition: point sampling.** The ALM samples the CFD velocity **at the element position** with the solver's cell-point
linear interpolation, the same convention as the NREL OpenFOAM ALM ("local velocity is sampled directly at the center of each
actuator line element", [Jha2014] Sec. 2.1). The justification offered in the literature is that, for an isotropic Gaussian, the centre
of the bound-vorticity cross-section is the point where blade-local induction vanishes ([Churchfield2017]). The spanwise component is
then removed,

$$
\mathbf{U}_s'=\mathbf{U}_s-(\mathbf{U}_s\!\cdot\hat{\mathbf{s}})\hat{\mathbf{s}},
$$

and the rotor-level induction correction of §1.5.2 is added ($\mathbf{U}_{\infty,e}=\mathbf{U}_s'+\mathbf{w}_{corr}$).

**Ring sampling (optional).** The code also offers a ring of `nVelocitySamples` points on a circle of radius
`velocitySampleRadius` $\times\,\epsilon$ in the chord-normal plane, the velocity being the mean over the ring. The IEA runs of
§3.2–§3.6 and the ring cases of §3.7 use it (radius $3.3\,\epsilon$, <!-- BEGIN value:iea/configuration/iea/sampling_points|d -->16<!-- END value:iea/configuration/iea/sampling_points|d --> points). The radius is
in units of the projection width, so it is <!-- BEGIN value:overview/scaling/iea34/ring_radius_m|.1f -->6.7<!-- END value:overview/scaling/iea34/ring_radius_m|.1f -->, <!-- BEGIN value:overview/scaling/iea15/ring_radius_m|.1f -->12.3<!-- END value:overview/scaling/iea15/ring_radius_m|.1f --> and
<!-- BEGIN value:overview/scaling/iea22/ring_radius_m|.1f -->14.9<!-- END value:overview/scaling/iea22/ring_radius_m|.1f --> m on the 3.4, 15 and 22 MW meshes: a sample well outside the force Gaussian, after
[Zormpa2024]. The production definition uses point sampling. The ring applies to the ALM only; the ASM samples on chord strips
(§1.6). The two sampling definitions are not interchangeable, which is why the IEA results of §3.2–§3.6 are called the *IEA
configuration* (Table 1.3) and why §3.7 reports both. Other integral or Lagrangian sampling approaches exist ([Churchfield2017],
[Xie2021], [Muscari2024], [Zormpa2024]) and are not implemented.

### 1.4.3 Relative velocity and angle of attack

$$
\mathbf{U}_{rel}=\mathbf{U}_{\infty,e}-\mathbf{V}_e,\qquad Re=\frac{\lVert\mathbf{U}_{rel}\rVert c}{\nu},\qquad
\alpha=\arcsin\!\left(\frac{\hat{\mathbf{n}}\cdot\mathbf{U}_{rel}}{\lVert\mathbf{U}_{rel}\rVert}\right)
$$

(the argument is clamped to $[-1,1]$). $\alpha$ is measured against the chord line of the element, so twist and pitch enter through
$\hat{\mathbf{c}}$ and no separate geometric-twist term exists. A second, "geometric" angle from the undisturbed free stream is stored for
diagnostics only. The flow-curvature corrections (Goude, Mandal–Burton, constant offset) belong to the vertical-axis use of the library
and are off for the HAWT definition.

The angle of attack is thus a *sampled-velocity* quantity of the CFD field, not an inverse-BEM or annulus-averaged quantity; angle-of-attack
extraction from resolved flow is known to depend on the extraction method [Jost2018], a documented caveat when comparing the sampled
$\alpha$ with 5-hole-probe angles (Section 2).

### 1.4.4 Polar lookup and Reynolds rescaling

$C_l(\alpha)$, $C_d(\alpha)$ are read from the tabulated polar by linear interpolation in $\alpha$. The Phase VI polar is the OSU S809 table at
$Re=10^{6}$ with **total** drag; a cylinder placeholder ($C_l=0$, $C_d=1.1$) is used at the root and for the hub. The polar originates from the
S809 wind-tunnel database named in [Hand2001] (the primary polar report, Ramsay et al. 1995, is not in the library; see "Missing from
library" in references.md). The IEA polars are the AeroDyn airfoil tables of the reference rotor.

A single-$Re$ table with a declared reference $Re_{ref}$ is rescaled for the local chord Reynolds number:

$$
C_l'(\alpha)=K_l\,C_l(\alpha/K_l),\quad K_l=(Re/Re_{ref})^{n},\qquad
C_d'=C_d\,\frac{f(Re)}{f(Re_{ref})},\quad f(Re)=\left(\ln Re-0.407\right)^{-2.64}.
$$

**What is and is not rescaled.** The production definition sets $n=$ `liftReCorrExp` $=0$, so $K_l=1$ and **the lift polar is not
rescaled**. The drag branch is **active** whenever a reference $Re$ is declared in the polar (Phase VI: $Re_{ref}=10^6$; IEA polars:
$3\times10^6$) and is not switched off by `liftReCorrExp`; the drag coefficient is thus scaled by $f(Re)/f(Re_{ref})$, for example
by 0.95 at $Re=1.3\times10^6$ and 0.875 at $2\times10^6$ for $Re_{ref}=10^6$ (the factor is 1 at $Re=Re_{ref}$). The source gives
no citation for the drag law, and the effect of the drag rescaling on the integrated loads has not been quantified (App. A.5). Any
statement of "no Reynolds-number rescaling" in this report refers to the lift only.

### 1.4.5 Sectional force

After the polar lookup the lift coefficient passes through three optional multiplicative stages (all off or unity in the HAWT
attached-flow definition, except the two of §1.5) and the force is

$$
C_l^{*}=C_l(\alpha,Re)\,\big(1-F_{Cl}\big)\,f_e,\qquad
\mathbf{F}_e=\tfrac12\,c\,\Delta s\,\lVert\mathbf{U}_{rel}\rVert^{2}\big(C_l^{*}\,\hat{\mathbf{e}}_L+C_d\,\hat{\mathbf{e}}_D\big),
$$

$$
\hat{\mathbf{e}}_L=\frac{\mathbf{U}_{rel}\times\hat{\mathbf{s}}}{\lVert\mathbf{U}_{rel}\times\hat{\mathbf{s}}\rVert},\qquad
\hat{\mathbf{e}}_D=\frac{\mathbf{U}_{rel}}{\lVert\mathbf{U}_{rel}\rVert}
$$

(per unit density; multiplied by the local density for compressible solvers). The order is: polar lookup, rotational augmentation
(if on), dynamic stall (if on), added mass (if on), near-tip factor $(1-F_{Cl})$, end-effect factor $f_e$, force. **Both $F_{Cl}$ and $f_e$
act on $C_l$ only; $C_d$ is untouched.**

### 1.4.6 Force projection and the choice of $\epsilon$

The ALM width is the largest of a mesh, a chord and a drag criterion — one formula, as implemented:

$$
\epsilon_e^{ALM}=\max\Big(\underbrace{2\,m_f\sqrt[3]{V_{cell}}}_{\text{mesh}},\ \underbrace{\kappa_c\,c}_{\text{lift}},\ \underbrace{\kappa_d\,C_d\,c/2}_{\text{drag}}\Big),
\qquad \kappa_c=\tfrac14,\ \kappa_d=1 .
$$

- The mesh term $2\sqrt[3]{V}$ is the choice $\epsilon=2\Delta$ of [Troldborg2008], who found $\epsilon=2\Delta r$ a good compromise
  between oscillations at small $\epsilon$ and loss of the tip and root vortex pattern at large $\epsilon$ (Sec. 3.2 there). The multiplier
  $m_f$ accounts for non-unit cell aspect ratio; the **solver default is 2**, the **production definition and the IEA runs use 1**, so
  $\epsilon=2\sqrt[3]{V}$.
- The chord term $\epsilon\ge c/4$ is the guideline of [Jha2014] (Sec. 3.3, after Shives and Crawford, $\epsilon/c=0.25$ with
  $\epsilon/\Delta_{grid}\gtrsim4$) and is of the order of the optimal width found for a Gaussian-force airfoil by [MartinezTossas2017] ($0.14c$
  for a symmetric airfoil there).
- The drag term follows from the fact that a drag body force lowers the streamwise velocity at its own centre by a fraction
  proportional to $C_d c/\epsilon$ ([MartinezTossas2017], Eq. 20); the code cites [Jha2014] for the thresholds.

**ASM width (for reference).** $\epsilon_e^{ASM}=2\,m_f\sqrt[3]{V_{cell}}$ with no chord or drag floor (§1.6); with the solver default
$m_f=2$ this is the $4\sqrt[3]{V}$ mesh branch of [Massie2019], with $m_f=1$ (production and IEA) it is $2\sqrt[3]{V}$, the same as the ALM mesh term.

**Magnitude: $\epsilon/c\approx1$ to $1.65$.** On the production meshes **the mesh term is the active one** over the whole blade. On the
Phase VI mesh (D/32, $h=<!-- BEGIN value:overview/scaling/pv/h_m|.3f -->0.314<!-- END value:overview/scaling/pv/h_m|.3f -->$ m, $\epsilon=2h=<!-- BEGIN value:overview/scaling/pv/epsilon_m|.3f -->0.629<!-- END value:overview/scaling/pv/epsilon_m|.3f -->$ m) the local chord runs
from about 0.71 m inboard to 0.381 m at the tip, so $\epsilon/c$ is **<!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f --> inboard and
<!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f --> at the tip**: the line is <!-- BEGIN value:overview/scaling/pv/chord_cells_min|.1f -->1.2<!-- END value:overview/scaling/pv/chord_cells_min|.1f -->–<!-- BEGIN value:overview/scaling/pv/chord_cells_max|.1f -->2.3<!-- END value:overview/scaling/pv/chord_cells_max|.1f -->
cells wide in chord. The IEA meshes use the same rule, $\epsilon=2h$ (Table 1.5, Fig. 1.2). Three consequences follow.

1. The guideline $\epsilon/c\ge0.25$ is a lower bound only, and the optimal widths of [MartinezTossas2017] ($0.14$–$0.25\,c$) are four to
   twelve times smaller than the width the mesh imposes; reaching them would need a cell size of the order of $c/8$ (about 0.05 m at
   the Phase VI tip), at which the chord and drag floors become active.
2. At such widths a Gaussian cannot represent the chordwise structure, the mollified bound and trailed vortices induce less velocity at
   the element, and the tip load is over-predicted: this is the origin of the corrections in §1.5. On the IEA meshes $\epsilon$ is larger
   still compared with the tip chord (<!-- BEGIN value:overview/scaling/iea15/eps_over_c_tip|.1f -->7.5<!-- END value:overview/scaling/iea15/eps_over_c_tip|.1f --> at the 15 MW tip chord).
3. $\epsilon/h=2$ is below the $\epsilon/\Delta_{grid}\gtrsim4$ that [Jha2014] give together with $\epsilon/c=0.25$ (item 1). Meeting it on
   these meshes would need $\epsilon\ge4h$, twice the widths of Table 1.5 and wider still against the chord. This report does not run it:
   the only $\epsilon$ study (Section 2, an early definition, a few revolutions) is the main numerical uncertainty of the model.

$\epsilon$ is stored and read by the Dag–Sørensen correction on the next pass.

![Projection width against chord and cell size](figures/overview/fig_epsilon_resolution.png)

*Figure 1.2. Left: $\epsilon/c$ along the blade; right: chord in cells, $c/h$, for the Phase VI rotor (markers: the five measurement stations) and the three IEA rotors, all with $\epsilon=2h$. Dashed: 1. Provenance: `figures/overview/`.*

<!-- BEGIN table:scaling_regimes|Table 1.5 -->
**Table 1.5. Projection width against the chord and the cell size (r/R 0.30 to 0.95; the last column is the tip chord of the blade table)**

| case | h [m] | epsilon [m] | epsilon / h | epsilon / c | chord in cells | epsilon / c at the tip chord |
|---|---|---|---|---|---|---|
| Phase VI (production definition) | 0.314 | 0.629 | 2.0 | 0.88 to 1.65 | 1.21 to 2.26 | n/a |
| IEA 3.4 MW | 1.009 | 2.018 | 2.0 | 0.48 to 1.45 | 1.38 to 4.19 | 10.1 |
| IEA 15 MW | 1.870 | 3.740 | 2.0 | 0.68 to 1.82 | 1.10 to 2.93 | 7.5 |
| IEA 22 MW | 2.253 | 4.506 | 2.0 | 0.67 to 2.58 | 0.78 to 3.00 | 11.3 |

*Source: `figures/overview/scaling_regimes.csv`.*
<!-- END table:scaling_regimes|Table 1.5 -->


### 1.4.7 Corrections implemented but not in the production definition

**Table 1.6.**

| correction | switch | status | reason |
| --- | --- | --- | --- |
| dynamic stall (Leishman–Beddoes variants) [LeishmanBeddoes1989] | `dynamicStall.active` | off | steady operating points; attached flow |
| added mass | per-blade `addedMass` | off | idem |
| rotational augmentation: Du–Selig [DuSelig1998], Lindenburg, Chaviaropoulos–Hansen [BurgosTafur2020] | `rotationalAugmentation.active/model` | off | the attached points do not need it and its coefficients would need per-profile fitting; trials of Du–Selig and Chaviaropoulos–Hansen improved power at some speeds but broke the root station (Du–Selig Eqs. 9-12 as reproduced in [OuakkiArbaoui2023]) |
| flow curvature (Goude, Mandal–Burton) | `flowCurvature.active` | off | vertical-axis use |
| ring velocity sampling | `velocitySampleRadius > 0` | off in Phase VI, **on in the IEA runs** | §1.4.2 |
| Shen / Glauert tip loss | `endEffects…tipEffects` | off (production) | §1.5.4 |

The switches are retained (default off) so that every earlier definition stays reproducible.

### 1.4.8 Hub, nacelle and tower

In the Phase VI definition the rotor is blades plus a four-element hub cylinder carried as an actuator line with the constant-drag
cylinder polar; there is **no tower and no nacelle**. The library has both: the tower is an actuator line along the tower axis whose
drag can be included in the thrust, and the nacelle is an actuator surface with normal pressure and Schultz-Grunow friction forces
(Eqs. 19, 21-23 of [YangSotiropoulos2018]). The IEA 15 MW case includes the tower (and optionally hub and nacelle). An empirical
on/off study on Phase VI found that the nacelle does not explain the root error; because the NREL report gives no nacelle fairing
geometry, any Phase VI nacelle body is a surrogate sized to the measured tare drag.

---

## 1.5 Tip and root treatment

### 1.5.1 The problem

Two distinct effects make an actuator line depart from a lifting line near the tip, and they are corrected by two different, additive
mechanisms in the production definition:

1. **Mollification (smearing) deficit.** Smearing the force with a Gaussian of width $\epsilon$ is equivalent to giving the bound and
   trailed vorticity a viscous core of size $\epsilon$, which removes part of the induced velocity at the blade and over-predicts the
   load near the tip ([DagSorensen2020] Eq. 15, Lamb–Oseen identity; [MeyerForsting2019]; [Kleine2023], whose abstract states that the
   uncorrected formulation "overestimates the forces near the tip"; [Caprace2019]; [MartinezTossas2019]). A constant $\epsilon$ in
   particular over-predicts tip loads, which is why a tip-loss function is conventionally added to the ALM ([Jha2014], introduction;
   [Mohammadi2024] Sec. 2).
2. **Virtual camber of the line model.** Even a lifting line without mollification departs from a resolved wing within about three
   chords of the tip, because a line model samples the induction at one chordwise point and misses the uneven chordwise induction
   ("virtual camber"). This is a lifting-line-class effect, absent from the ALM, from free-vortex lifting lines and from BEM alike
   ([Trigaux2024Thesis] Ch. 3: "a near tip correction that solely removes the influence of the mollification is not sufficient"; journal
   version [Trigaux2024]).

The production definition therefore combines a mollification correction (Dag–Sørensen, §1.5.2) with a virtual-camber correction
(Trigaux $F_{Cl}$, §1.5.3), and **switches the Glauert tip-loss factor off** (§1.5.4).

### 1.5.2 Dag–Sørensen induced-velocity correction (production definition)

Configuration: `tipCorrection { active on; model DagSorensen; wakeTurns 2; wakeAzimuthalStep 2; epsilon 0; }`.
The method of [DagSorensen2020] restores the induction that the Gaussian core removes, by adding the Biot–Savart contribution of a
prescribed wake weighted by the *removed* fraction $\exp[-(|\mathbf{d}|/\epsilon)^2]$ (Lamb–Oseen identity, Eq. 15). In the paper's
notation, with the Kutta–Joukowski circulation $\Gamma_i=\tfrac12 c_i C_{L,i}u_{rel,i}$ (Eq. 19/24) and the wake strengths
$\Gamma_w(p)=\Gamma(p-1)-\Gamma(p)$ (Eq. 18/25), the correction at actuator point $N,m$ is Eq. 23:

$$
\mathbf{w}_{corr}(\mathbf{x}_{N,m})=\sum_{h}\sum_{p}\sum_{q}\frac{\Gamma_w(h,p,q)}{4\pi}\,
\frac{\mathrm{d}\mathbf{l}_{h,p,q}\times\mathbf{d}_{N,m}^{h,p,q}}{\lvert\mathbf{d}_{N,m}^{h,p,q}\rvert^{3}}\,
\exp\!\left[-\left(\frac{\lvert\mathbf{d}_{N,m}^{h,p,q}\rvert}{\epsilon}\right)^{2}\right].
$$

The prescribed wake is, as in the paper, a set of helical trailed-vortex lines whose pitch is fixed by the relative-flow angle at the
shedding point, discretised in straight segments for two full revolutions at 2$^\circ$ steps ("quasi-steady" behaviour, since the pitch
follows the local flow angle); the corrected inflow is then used for the angle of attack. Implementation:

**Table 1.7 — Dag–Sørensen correction in turbinesFoam.**

| ingredient | implementation | difference from the paper |
| --- | --- | --- |
| circulation | $\Gamma_i=\tfrac12 c_i\,C_l^{*}\,\lVert\mathbf{U}_{rel}\rVert$ from the stored element state, i.e. with the **already corrected** $C_l^{*}$ (after $F_{Cl}$ and $f_e$) | none in form; the corrected lift feeds the circulation |
| width | `epsilon 0` $\Rightarrow$ each station uses the element's own $\epsilon_e$, the width of the kernel actually used | the paper uses the ALM $\epsilon$ |
| $\Gamma$ smoothing | $\Gamma(s)$ is Gaussian-filtered along the blade with width $\epsilon_e$ before differencing | **added in this code**; the paper does not smooth $\Gamma$ (so that a non-lifting hub placeholder and the tip do not create unphysical wake strengths) |
| wake geometry | helix pitch $r\tan\phi$ from the station flow angle; 360 segments (2 turns at 2$^\circ$); sweep sign from the rotation sense | as the paper; sweep sign fixed empirically against a test |
| iteration | one explicit pass per call, state from the previous pass (lagged) | the paper iterates per time step for wings and is quasi-steady for rotors |
| how it enters | $\mathbf{U}_{\infty,e}\mathrel{+}=\mathbf{w}_{corr}$, equivalent to the corrected flow angle of the paper's Eq. 21/26 | none |
| validity | axial flow only: the correction disables itself with a warning if the free stream is not (anti)parallel to the rotor axis | the prescribed-wake model is axisymmetric |

An offline replay of the solver correction with a switch for each deviation reproduces the solver's own diagnostic and shows that the
code's deviations do not explain the tip residual that remains (App. A.1, A.7). The published paper itself assesses the method on a
translating wing, the NREL 5 MW and the Phase VI rotor against BEM only ([DagSorensen2020], abstract).

### 1.5.3 Near-tip virtual-camber correction $F_{Cl}$ (production definition)

Configuration: `nearTipCorrection { active on; model TrigauxVirtualCamber; kernel "3D"; sigmaOverC 0.25; }`.
[Trigaux2024Thesis] (Ch. 3; paper [Trigaux2024]) defines correction functions on the lift coefficient from a steady rectangular wing
(aspect ratio 15, NACA 0015, $Re=6\times10^6$, $\alpha=3$–$7^\circ$) against wall-resolved RANS. The lift correction is
$F_l=(C_l^{ALM,nc}-C_l^{ref})/C_l^{ALM,nc}$ (Eq. 3.17), applied as $C_l^{corr}=(1-F_l)C_l$ (Eq. 3.18), and splits as
$(1-F_l)=(1-F_{Cl})(1-F_{\alpha_e})$ (Eqs. 3.22-3.23): $F_{Cl}$ is the virtual-camber part and $F_{\alpha_e}$ the part that removes the
mollification-induced error in the effective angle of attack. For tapered blades the distance to the tip is replaced by the effective
distance (Eqs. 3.29-3.31)

$$
\left(\frac{d_{tip}}{c}\right)_{\!eff}(s)=\int_{s}^{s_{tip}}\frac{\mathrm{d}s'}{c(s')},
$$

with the closed form $\ell\,\ln(c_2/c_1)/(c_2-c_1)$ per stretch of linearly varying chord. $F_{Cl}$ is read from the committed table
(table C.3 of the appendix of [Trigaux2024Thesis], 3-D mollification, $\sigma=c/4$) by linear interpolation in $d/c$ and is zero beyond the last tabulated row
(about $d/c=3.5$); it is evaluated **once at construction**, because the geometry of a rigid blade is static. At the Phase VI station
$r/R=0.95$ the effective distance is $d/c\approx0.68$ and $F_{Cl}\approx0.18$; at $r/R=0.80$, $d/c\approx2.5$ and $F_{Cl}\approx0.03$.

**Only $F_{Cl}$ is applied, not $F_{\alpha_e}$:** the Dag–Sørensen correction already restores the mollification loss, and applying the
full $F_l$ would double count it (an offline assessment found that the full mode over-corrects). The factor multiplies the polar lift
before the end-effect factor and before the Dag–Sørensen circulation is formed, so the correction chain is consistent: $F_{Cl}$ lowers
$C_l^{*}$, hence $\Gamma$, hence the wake strengths and $\mathbf{w}_{corr}$. **No coefficient is fitted to Phase VI** (the table is
published), but the adoption of the correction was motivated by the tip over-load seen in the Phase VI data (App. A.2). The
value is independent of $\alpha$ (a fixed fraction of $C_l$ at each station), which is the reason why it is an extrapolation in stall
(§1.8).

**Applicability: $\sigma=c/4$ against $\epsilon/c\approx1$–$1.65$.** The table was derived with a mollification width $\sigma=c/4$ and
is read at that width in production, whereas the width the mesh imposes is $\epsilon/c\approx1$–$1.65$ (§1.4.6): four to six times the
tabulated $\sigma$, or three to five times if $\sigma$ and $\epsilon$ differ by the usual $\sqrt2$ of the Gaussian normalisation (the
convention of $\sigma$ in the thesis was not re-verified here). Three points bear on how much this matters.

- *The part used does not depend on the width.* $F_{Cl}$ is the part of the correction that does not depend on the mollification: in
  the thesis it is the same, within a few thousandths, for $\sigma=c/4$, $c/2$ and $c$ and for the 2-D and 3-D kernels; in the six
  tabulated variants the spread at the two stations where it matters most ($d/c\approx0.68$ and $2.5$) is at most 0.004.
- *The width-dependent part is not used.* $F_{\alpha_e}$ is left out; the mollification is handled by the Dag–Sørensen correction,
  which is expressed in the $\epsilon$ actually used by the kernel (`epsilon 0`).
- *The joint effect is untested.* The thesis did not test a width above the largest tabulated one ($\sigma=c$) together with a
  Dag–Sørensen correction on a tapered, twisted rotor blade at $\epsilon/c$ up to 1.65. This is an extrapolation of the table and of the
  double-counting argument, so the tip load of the production definition is a consistency result, not a proof that the correction is
  right at this width. A study at finer tip $\epsilon$ (smaller cells at the tip) is the direct test and has not been run.

On the IEA-15 blade the correction acts only on the outer 3.6 % of the radius (6 of 147 elements, $F_{Cl}=0.02$–$0.18$); its measured
effect on rotor power and thrust is in §3.7.

### 1.5.4 Glauert/Prandtl and Shen tip loss (implemented, **off** in the production definition)

`endEffectsModel Glauert` multiplies $C_l$ by a Prandtl-type loss factor ([Moriarty2005] Eqs. 7-8, "a theory originally developed by
Prandtl"; primary source not in the library):

$$
f_{tip}=\frac{2}{\pi}\arccos\!\Big(e^{-\frac{B}{2}\frac{R-r}{r\sin\phi}}\Big)\quad\text{(AeroDyn form)},\qquad
f_{tip}^{code}=\frac{2}{\pi}\arccos\!\Big(\exp\!\big[-\tfrac{B}{2}\big(\tfrac{1}{r^*}-1\big)/\sin\phi\big]\Big),
$$

with $\phi=\operatorname{atan2}(\mathbf{U}_{rel}\!\cdot\hat{\mathbf{a}},\,-\hat{\mathbf{v}}\!\cdot\mathbf{U}_{rel})$ the inflow angle to the rotor
plane. `endEffectsModel Shen` multiplies the Prandtl exponent by $g=\exp[-c_1(B\lambda-c_2)]+0.1$ with $c_1=0.125$, $c_2=21$, from
[Shen2005] Eq. 26 ("a simple curve fit shows that $c_1\approx0.125$ and $c_2=21$"; fitted there to NREL and WG 500 data). These factors
multiply **lift only**, and their normalised coordinate $r^*$ in the code is the **blade-arc fraction from the root**, not $r/R$; the two
coincide only for vanishing hub radius (App. A.5). An earlier Phase VI definition used Glauert with the tip factor on (Table 1.4); the
production definition switches it off together with the introduction of the Dag–Sørensen correction, because the two address the
same missing induction and the tip factor under-loads where the correction over-loads (App. A.2). Using the Shen constants on the
Phase VI rotor was tested offline and rejected, and a refitted $c_2$ is not used, because one rotor and the two sequences S and H cannot separate a fitted coefficient from the other choices of the definition (§2.1).

### 1.5.5 Root treatment

The root has no mollification-induction problem of the tip kind (the blade is attached to a hub); the correction used is the **Prandtl
hub loss** in the form built by AeroDyn:

$$
f_{hub}=\frac{2}{\pi}\arccos\!\Big(\exp\!\Big[-\frac{B}{2}\,\frac{r-r_{hub}}{r_{hub}\,\sin\phi}\Big]\Big),\qquad r=r_{hub}+r^*(R-r_{hub}),
$$

with `rootEffects on` and `hubRadius` the hub-surface radius (0.5083 m for Phase VI, 3.97 m for the IEA 15 MW). The solver aborts if
the root factor is requested without `hubRadius`: no default is invented. The factor at $r/R=0.30$ is close to unity, so the residual
root error is not a hub-loss effect; it is attributed to 3-D rotational flow, which the production definition does not model (§1.8).

---

## 1.6 Actuator Surface Model (ASM)

### 1.6.1 Concept and lineage

An actuator surface represents each blade section not by a point but by its chord line, so that the loading acquires a chordwise
extent. The concept is that of [Shen2007] (force distributed along the chord, with an empirical chordwise distribution derived from
XFOIL pressure differences), of [YangSotiropoulos2018] (flow averaged over the chord, Eqs. 4-6; $L+D$ distributed *uniformly* in chord,
Eq. 17, "the lift and drag on the blade are uniformly distributed in the chordwise direction") and of [Massie2019] (a Gaussian-smeared
surface of actuator points, forces "distributed evenly across the actuator points describing the chord-line",
$\epsilon=\max(c/4,4\sqrt[3]{V})$). [Kim2015] proposes a lifting-line-based surface method that, unlike the one here, is reported to
remove the need for a tip-loss correction. In a comparative LES, [Santoni2024] found that actuator line and actuator surface agree in
power to a mean 0.3 %.

The turbinesFoam ASM is a hybrid: the **chord-averaged sampling** of Yang–Sotiropoulos with the **Gaussian projection and mesh-based
width** of Massie et al. The smoothed four-point cosine kernel of [YangSotiropoulos2018] (Eq. 8) is deliberately not used.

### 1.6.2 Implementation

The element inherits the whole blade-element chain of §1.4 — angle of attack, polar lookup, $F_{Cl}$, end effects, Dag–Sørensen
correction, force — and overrides **three** things:

1. **Chord-averaged inflow.** The velocity is interpolated at the midpoint of each of $N=5$ chordwise strips and averaged:

$$
\mathbf{x}_{e,k}=\mathbf{x}_e+(m-f_k)\,c\,\hat{\mathbf{c}},\quad f_k=\frac{k+\tfrac12}{N},\qquad
\mathbf{U}_{\infty,e}=\frac1N\sum_{k=0}^{N-1}\mathbf{U}(\mathbf{x}_{e,k})
$$

($m$ = chord mount, $\hat{\mathbf{c}}$ pointing to the leading edge, $f_k$ measured from the leading edge). The span-component removal
and the $\mathbf{w}_{corr}$ addition then follow in the shared force calculation.

2. **Uniform strip-wise deposition.** The element force is split evenly across the strips and every strip is projected with its own
   Gaussian,

$$
\mathbf{f}(\mathbf{x})=-\sum_e\sum_{k=0}^{N-1}\frac{\mathbf{F}_e}{N}\,\eta_{\epsilon_e}\!\left(\lVert\mathbf{x}-\mathbf{x}_{e,k}\rVert\right),
$$

with a chord bounding-box prefilter grown by $\epsilon\sqrt{\ln 10^3}$.

3. **Mesh-only width.** $\epsilon_e^{ASM}=2\,m_f\sqrt[3]{V_{cell}}$, with **no chord or drag floor**, because the surface couples to meshes
   finer than the chord. The width is stored so that the Dag–Sørensen correction (`epsilon 0`) also works on surface elements.

### 1.6.3 Tip handling and what differs from the ALM

Because the ASM inherits the force calculation, **its tip treatment is identical to the ALM's** — Dag–Sørensen, $F_{Cl}$, Glauert tip off —
with two consequences that are physical, not accidental:

- On the production meshes the ALM width is also mesh-dominated (§1.4.6), so ALM and ASM have the same $\epsilon$; the only remaining
  difference is that the force is placed on five strips with chord-averaged sampling instead of a point.
- The ASM adds nothing at the tip that the ALM does not have: the chordwise placement of the force is below the resolution at which
  a Gaussian of width $\epsilon>$ chord could resolve it. An equivalence guard test pins this, and the Section 2 comparison of ASM and
  ALM at the same operating points quantifies it. **The ASM is implemented and equivalent to the ALM on Phase VI by construction; it
  has not been distinguished from the ALM by any measurement.**

**Table 1.8 — ALM and ASM compared.**

| aspect | ALM | ASM |
| --- | --- | --- |
| inflow sampling | one point at the chord-mount position (Phase VI), ring of 16 points at $3.3\,\epsilon$ (IEA) | mean of $N=5$ chord-strip midpoints |
| force deposition | one Gaussian at $\mathbf{x}_e$ | $N$ Gaussians, $\mathbf{F}_e/N$ each, along the chord |
| projection width | $\max(2m_f\sqrt[3]{V},\,c/4,\,C_dc/2)$ | $2m_f\sqrt[3]{V}$ |
| polar, $\alpha$, $F_{Cl}$, $f_e$, Dag–Sørensen | shared | shared |
| chordwise pressure of its own | none | none (uniform split); experimental opt-in below |
| cost | baseline | $N$ interpolations and $N$ kernel evaluations per element instead of one; not compared here |

### 1.6.4 Chordwise pressure shape (experimental opt-in, **not** part of the production definition)

The uniform split gives no chordwise pressure distribution, which is what an FSI coupling to a shell model would need. An opt-in
`chordwisePressure` block deposits a tabulated, airfoil-general shape instead. Following the precedent of [Shen2007], the table holds
$C_p^{upper}(x/c)$ and $C_p^{lower}(x/c)$ per $\alpha$ (and per $Re$), computed by a 2-D viscous–inviscid solver from the airfoil
coordinates — never from the Phase VI taps, which stay an independent check. The strip weights $w_k$ are the exact fractions of the
integral of $\Delta C_p=C_p^{lower}-C_p^{upper}$ in each strip; only the component of the force normal to the planform is shaped,

$$
\mathbf{F}_{e,k}=w_k\,(\mathbf{F}_e\!\cdot\hat{\mathbf{n}})\,\hat{\mathbf{n}}+\frac{\mathbf{F}_e-(\mathbf{F}_e\!\cdot\hat{\mathbf{n}})\hat{\mathbf{n}}}{N},\qquad \textstyle\sum_k w_k=1 .
$$

Guards fall back to the uniform split; an optional sampling shift keeps the calibrated relation between the force and sampling
centroids (details in App. A.7). The default is bitwise unchanged. The status is *experimental*; its comparison with the pressure
taps belongs to Section 2, and it stays outside the production definition until that comparison exists.

---

## 1.7 Comparison with OpenFAST AeroDyn (BEM), OLAF and SOWFA

### 1.7.1 The four formulations in one paragraph each

**turbinesFoam ALM/ASM (this work).** Blade-element forces from 2-D polars at CFD-sampled velocity, projected into a URANS/LES flow
solver; the wake, the induction and the tip and root vortices are computed by the flow solver, with two explicit corrections for the
lifting-line deficits of the actuator representation (§1.5). Coupling to structures is through preCICE; OpenFAST couples modules in
one executable, whereas the turbinesFoam coupling boundary is preCICE, so any preCICE structural participant works, with the rotor
speed supplied through `coupledAngularVelocity`.

**AeroDyn BEM (OpenFAST).** Steady blade-element-momentum theory solved with the guaranteed-convergence formulation of [Ning2014]
(the AeroDyn theory page states that "the formulation follows the description from Ning", [OpenFAST-AD]), per-annulus induction factors
from momentum balance, Prandtl tip and hub loss flags, tangential induction and drag in the induction, Glauert skew correction and Oye
dynamic inflow (DBEMT) for unsteady wake ([OpenFAST-AD]; the Prandtl form $F=\tfrac2\pi\cos^{-1}e^{-f}$, $f=B(R-r)/(2r\sin\phi)$ in
[Moriarty2005]). Unsteady airfoil aerodynamics is selected by `UA_Mod` (Beddoes–Leishman variants, Oye, Boeing–Vertol); tower influence
by the Powles or Eames shadow models.

**OLAF (OpenFAST free vortex wake).** A lifting-line representation of the blade (bound circulation tied to lift by the Kutta–Joukowski
theorem, solved iteratively from the polar at control points) with a wake of Lagrangian vortex filaments convected by the local velocity
(RK4 or Euler), regularised by a core model (Rankine, Lamb–Oseen, Vatistas) with core spreading; "as opposed to the BEM methods, FVW
methods do not rely on ad-hoc engineering models to account for dynamic inflow, skewed wake, tip losses, or ground effects. These
effects are inherently part of the model" ([OpenFAST-OLAF]). Dynamic stall is the AeroDyn `UA_Mod`.

**SOWFA ALM (NREL).** The OpenFOAM actuator line of the Simulator fOr Wind Farm Applications, descending from the original
Sørensen–Shen model: element forces from polars at the **actuator point velocity** ([Jha2014] Sec. 2.1; [Muscari2024] implement their
effective-velocity model in SOWFA, and [Churchfield2017] tests its alternatives in an NREL OpenFOAM actuator line solver), isotropic
constant-width Gaussian projection with $\epsilon$ guidelines on $\epsilon/\Delta_{grid}$ and $\epsilon/c$ ([Jha2014]), and optional
Shen or Glauert tip/root loss factors that multiply **both the lift and the drag coefficients** ([Mohammadi2024] Sec. 2, which also
gives SOWFA's Glauert root loss as the tip form with $R-r_p$ replaced by $r_p-R_{hub}$). SOWFA is coupled to OpenFAST ("coupled the
OpenFOAM and FAST", [Yu2018]) and is built for ABL LES of wind farms. The original SOWFA description of Churchfield et al. (2012) is
not in the library.

### 1.7.2 Formulation comparison

**Table 1.9 — formulation comparison (eight rows; the full table with ALM and ASM separate and the rows on cost and coupling is
App. A.6).**

| aspect | turbinesFoam ALM / ASM (production definition) | AeroDyn BEM | OLAF | SOWFA ALM |
| --- | --- | --- | --- | --- |
| **flow representation and wake** | resolved CFD velocity, body force in the momentum equation; wake is the CFD solution (URANS/LES: expansion, rotation, turbulence) | annulus momentum balance (no flow field); momentum theory + Glauert/Buhl high-induction correction + skew; Oye DBEMT | potential flow of vortex filaments; free vortex wake, no turbulence or shear unless added | resolved CFD, body force (ABL LES) |
| **velocity sampling and angle of attack** | point at the element (ALM; ring in the IEA runs) or mean over $N=5$ chord strips (ASM), span component removed; $\alpha$ from sampled $\mathbf{U}_{rel}$ against the chord line, D&S correction added | local inflow plus induction $a,a'$ from momentum balance at each annulus; $\alpha$ from the converged inflow angle $\phi$ minus twist/pitch | velocity at lifting-line control points induced by all vorticity; $\alpha$ at the control point | point at the element ([Jha2014]); other methods in later work |
| **polar use** | linear in $\alpha$; drag $Re$-rescaled, lift not | table, `AFTabMod`, interpolation order `InterpOrd` | same table, $C_l$-based circulation iteration | table lookup |
| **force distribution** | 3-D isotropic Gaussian, $\epsilon=\max(2m_f\sqrt[3]{V},c/4,C_dc/2)$ (ALM); $N$ Gaussians along the chord, $\epsilon=2m_f\sqrt[3]{V}$ (ASM) | none: sectional loads at the node, annulus averaged | none: bound circulation on a line, regularisation $r_c$ ($\approx2\times$ spanwise spacing by default guideline) | 3-D Gaussian, $\epsilon$ constant or guideline |
| **tip loss** | no factor on the induction: Dag–Sørensen restores the mollified induction + $F_{Cl}$ (virtual camber); Glauert tip optional (off) | Prandtl $F$ (`TipLoss`) on the induced velocity | none: inherent in trailed vorticity; the regularisation core controls the tip load | optional Shen/Glauert factor on $C_l$ and $C_d$ ([Mohammadi2024]) |
| **root / hub** | Prandtl hub loss, AeroDyn form (`hubRadius`) | Prandtl hub loss (`HubLoss`) | inherent | Glauert root analogue ([Mohammadi2024]) |
| **dynamic stall / unsteady airfoil** | Leishman–Beddoes variants available, **off** | `UA_Mod` 0-7 | `UA_Mod` (AeroDyn) | not covered by the library sources |
| **rotational / 3-D blade, tower and nacelle** | RA models available, off; tower ALM and nacelle surface available (off in Phase VI, tower in IEA) | optional via the polar; tower shadow, tower and nacelle drag flags | via the polar; tower potential flow | via the polar; not covered by the library sources |

### 1.7.3 Discussion

**Where the physics is shared.** All four codes are lifting-line-class representations: the blade enters through a sectional
$C_l(\alpha)$ at a single chordwise point, so they share the virtual-camber limitation of §1.5.1. This is why the same near-tip error
is seen in the ALM, in AeroDyn BEM and in OLAF run with the same polar, and why the correction of [Trigaux2024Thesis] applied offline
reduces it in all three (numbers in Section 2). A reference code with the same polar therefore tests the *implementation of the
blade-element and induction coupling*, not the polar and not the lifting-line limit.

**Tip.** BEM models the finite number of blades by an analytical loss factor *on the induction*; OLAF needs no factor because the
trailed vorticity is explicit; an ALM needs a correction because smearing the force removes part of the explicit trailed-vorticity
induction. The Dag–Sørensen correction is, in effect, the OLAF mechanism (Biot–Savart of a prescribed helix) used only to *restore the
part the Gaussian removed*, with the same Lamb–Oseen core relation that links $\epsilon$ in the ALM to the regularisation radius in a
vortex method. A BEM-style factor multiplying the coefficients ([Shen2005], as used in SOWFA) is a different, empirical device: it
was derived for a BEM relation between velocity and force that the ALM does not have ([Mohammadi2024] Sec. 2), and under-loads the
Phase VI tip in our runs (App. A.2; numbers in Section 2). One structural difference in the implementation: SOWFA's factor multiplies
$C_l$ and $C_d$, ours multiplies $C_l$ only, in both the Glauert factor and $F_{Cl}$.

**Wake.** The ALM/ASM wake (expansion, rotation, ground and tunnel effects, shear, turbulence) is the CFD solution, which BEM
represents with momentum theory plus empirical corrections and OLAF with a free vortex wake without resolved turbulence (viscous
diffusion enters only through core spreading). This is the capability that matters for wake-interaction and FSI studies; it is paid
for in cost and in numerical sensitivity (width $\epsilon$, mesh, time step), which is why the numerical checks of Sections 2 and 3 are
part of the assessment.

**Projection and regularisation.** The default regularisation guideline of OLAF (core radius about twice the average spanwise spacing)
parallels the Gaussian width $\epsilon=2\Delta$ of [Troldborg2008]: in both, the cutoff is dictated by the discretisation and not by
the physical blade thickness, and in both it is the origin of the tip error that has to be corrected or tolerated.

**Dynamic stall and unsteady aerodynamics.** AeroDyn's `UA_Mod` family acts on the polar of each station; the turbinesFoam
dynamic-stall classes do the same on $C_l,C_d,C_m$ but are not in the production definition, because the assessed operating points
are attached and steady; the unsteady and stalled regimes are limitations (§1.8).

---

## 1.8 Limitations of the formulation as implemented

1. **Attached flow only.** The production definition is assessed for attached flow (the range in which it is validated is Table 4.1).
   Above the attached range the polar is the leading limit; $F_{Cl}$ is a fixed factor of $C_l$ derived for $\alpha=3$–$7^\circ$ and is an
   extrapolation in stall. Stall tables are reported with $F_{Cl}$ on and off side by side.
2. **Root.** No 3-D rotational (stall-delay) model is active, so the inboard station is over-predicted in attached flow and
   under-predicted once the root stalls; it is documented, not tuned, and out of scope for FSI loads.
3. **Tip.** The Dag–Sørensen correction assumes a prescribed, axisymmetric helical wake and disables itself in yawed or tilted flow;
   $F_{Cl}$ was derived on a steady translating wing with a mollification of $\sigma=c/4$ (against the $\epsilon/c\approx1$–1.65 of the
   production mesh, §1.5.3) and is evaluated once from the undeformed geometry. For a flexible blade under FSI the effective tip
   distance must be refreshed from the moving element chain; this is **not done**.
4. **Width.** On the Phase VI mesh $\epsilon$ (<!-- BEGIN value:overview/scaling/pv/epsilon_m|.2f -->0.63<!-- END value:overview/scaling/pv/epsilon_m|.2f --> m) exceeds the local chord over the whole blade
   ($\epsilon/c$ = <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f -->–<!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f -->), so the line cannot resolve chordwise structure; the ASM does
   not remove this.
5. **Lag.** The end-effect factor and the Dag–Sørensen correction are explicit and lagged by one pass.
6. **Sampling and configuration.** The IEA runs of §3.2–§3.6 use ring sampling and no near-tip correction (Table 1.3); the two sampling
   definitions give different rotor power (§3.7). The drag Reynolds rescaling is active in every run (§1.4.4) with an effect on the loads
   that has not been quantified.
7. **Not modelled in Phase VI:** tunnel walls (blockage), tower and nacelle (§1.4.8), yaw (the case renderer does not generate yawed inflow).

The list of deviations of the code from the cited formulations, with the status "to be fixed or quantified", is App. A.5.

---

## Summary

- Both models are blade-element body-force representations of the rotor: a 2-D polar evaluated at the CFD velocity at the element, the
  force projected with a Gaussian of width $\epsilon=2\sqrt[3]{V}$ (ALM: one point; ASM: five chordwise strips, same width). Table 1.2
  gives the production definition and Table 1.3 the points where the IEA runs differ.
- The width the mesh imposes is large compared with the chord ($\epsilon/c$ = <!-- BEGIN value:overview/scaling/pv/eps_over_c_min|.2f -->0.88<!-- END value:overview/scaling/pv/eps_over_c_min|.2f --> to <!-- BEGIN value:overview/scaling/pv/eps_over_c_max|.2f -->1.65<!-- END value:overview/scaling/pv/eps_over_c_max|.2f --> on the Phase VI mesh, $\epsilon/h=2$ on every mesh), so the
  mollified induction and the virtual camber of the line model overload the tip; two derived corrections (Dag–Sørensen, Trigaux
  $F_{Cl}$) address them, the Glauert tip factor is off, the Prandtl hub loss is on.
- $F_{Cl}$ is tabulated for $\sigma=c/4$ and applied at $\epsilon/c\approx1$–1.65: the correction is parameter-free but its transfer to
  this width is an extrapolation.
- The IEA runs of §3.2–§3.6 are not the production definition (ring sampling, no $F_{Cl}$); §3.7 runs it on three rotors. The lift
  polar is not Reynolds-rescaled in either case, the drag polar is.
- Against AeroDyn BEM, OLAF and SOWFA the model adds the resolved wake and the actuator-width physics; the formulations share the
  lifting-line limitation, so a reference with the same polar tests the implementation, not the polar. The ASM is implemented and
  equivalent to the ALM on Phase VI by construction.

*Bibliography: references.md. History, deviations, the full comparison table and provenance: App. A.*
