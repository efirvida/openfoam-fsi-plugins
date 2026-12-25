# turbinesFoam

[![DOI](https://zenodo.org/badge/4234/turbinesFoam/turbinesFoam.svg)](https://zenodo.org/badge/latestdoi/4234/turbinesFoam/turbinesFoam)
![OpenFOAM v2412](https://img.shields.io/badge/OpenFOAM-v2412-brightgreen.svg)
![OpenFOAM v2406](https://img.shields.io/badge/OpenFOAM-v2406-brightgreen.svg)
![OpenFOAM v2312](https://img.shields.io/badge/OpenFOAM-v2312-brightgreen.svg)
![OpenFOAM v2306](https://img.shields.io/badge/OpenFOAM-v2306-brightgreen.svg)
![OpenFOAM v2212](https://img.shields.io/badge/OpenFOAM-v2212-brightgreen.svg)

> **Vendored fork** — this directory is an independent copy of
> [turbinesFoam/turbinesFoam](https://github.com/turbinesFoam/turbinesFoam),
> included as a plugin base for research development.  The original git
> history was stripped and upstream changes are not tracked automatically.
> Licence: GPL-3.0 (see `LICENSE`).
>
> **Fork divergence:** this copy extends the upstream library in four areas,
> and corrects one upstream claim that no longer holds. Every addition is
> opt-in: a case that sets none of the new keys reproduces upstream behaviour,
> and the packages under `validation/` document how each one was verified.
>
> 1. **Actuator-line load chain.** Three rotational-augmentation models for the
>    3D stall delay, after Du–Selig [DuSelig1998], after Lindenburg [Lindenburg2004]
>    and after Chaviaropoulos–Hansen, and an optional
>    induced-velocity tip correction after Dağ & Sørensen [DagSorensen2020]
>    (*Wind Energy* 23(2):148-160, doi:10.1002/we.2419), as an alternative to
>    the original Glauert end effects. That root effect is the Prandtl hub loss
>    as AeroDyn builds it (`f_hub = (B/2)*(r − rHub)/rHub`, with the new
>    rotor-level `hubRadius` key supplying `rHub`); the tip factor is unchanged.
>    The previous root constant was the tip constant reflected about the mid
>    radius, which no source supports, and a `rootEffects on` case must now set
>    `hubRadius`. The `Shen` model's tip factor is Shen et al. 2005 [Shen2005]
>    (*Wind Energy* 8(4):457-475, doi:10.1002/we.153; `c1 0.125; c2 21`
>    reproduce its `g = exp[-0.125(B λ − 21)] + 0.1`); its root factor is still the reflected tip
>    constant; no source defines a Shen hub loss, so it is left unchanged and
>    unmeasured, a known follow-up. Both act on the polar lookup and are read
>    from the element dictionary (`rotationalAugmentation { active on; … }`,
>    `tipCorrection { active on; model DagSorensen; … }`); see "Rotational
>    augmentation" below. The tip correction needs the bound circulation
>    smoothed over the projection width, otherwise the near-field sum diverges.
>    A third change concerns the polar tables themselves: `profileData` still
>    applies the upstream Reynolds correction to the drag, but the lift half of
>    that correction — which rescales `cl(α)` as `K·cl(α/K)`, displacing the
>    zero-lift angle by `(K−1)|α₀|` — is switched off in the IEA 15 MW case, a
>    zero-lift angle being a geometric and Reynolds-independent property. Set
>    `liftReCorrExp` explicitly if you want the upstream behaviour.
> 2. **Blade geometry.** The element definition accepts the AeroDyn blade shape
>    in full: the out-of-plane prebend through `axialDistance`, the in-plane
>    sweep through `azimuth`, and the curve (prebend-slope) angle through a
>    fourth `elementData` column, which tilts the element frame about the span.
>    Upstream reproduced radius, chord and twist only. The rotor can also be run
>    in either orientation through the turbine frame, and the flow axis is a
>    case parameter.
> 3. **Rotation sense and rotor state.** `rotationDirection ±1` sets the sense
>    explicitly rather than implicitly (default counter-clockwise looking along
>    the rotor axis, the AeroDyn and CCBlade convention), and the rotor azimuth
>    is derived from time and written as a restart checkpoint in **radians** at
>    write times only. Upstream wrote a field-less `angleDeg` directory at every
>    step, which both blocked `startFrom latestTime` and declared degrees in
>    dimensionless units.
> 4. **Numerical robustness.** Guards for a constant polar table
>    (`profileData::interpolate`, previously a division by zero for a circular
>    root section), for a singular Leishman–Beddoes `K1`/`K2` fit, and for
>    rotational augmentation on a degenerate profile.
>
> **The actuator line model itself is therefore not unchanged**, although its
> force chain, projection and chordwise treatment are: the differences above
> are additive models, geometry capability and robustness, all inert unless
> enabled. Separately, this fork adds the optional **blade actuator surface
> model (ASM)**, the **blade surface distributor** that samples an imported
> triangulated blade, the **nacelle surface model**, and a two-way **FSI
> coupling** that deforms the surface and projects the aerodynamic force onto
> the structural vertices. None of those four exist upstream; see their own
> sections below and `validation/` for the evidence behind each.

turbinesFoam is a library for simulating wind and marine hydrokinetic turbines
in OpenFOAM using the actuator line method.

[![](https://cloud.githubusercontent.com/assets/4604869/10141523/f2e3ad9a-65da-11e5-971c-b736abd30c3b.png)](https://www.youtube.com/watch?v=THZvV4R1vow)

Be sure to check out the
[development snapshot videos on YouTube](https://www.youtube.com/playlist?list=PLOlLyh5gytG8n8D3V1lDeZ3e9fJf9ux-e).

## Installation

### Compile from source

```sh
cd $WM_PROJECT_USER_DIR
git clone https://github.com/efirvida/openfoam-fsi-plugins.git
cd openfoam-fsi-plugins/turbinesFoam
./Allwmake
```

or, from the repository root, `./Allwmake` builds this plugin together with
the other plugins of [openfoam-fsi-plugins](https://github.com/efirvida/openfoam-fsi-plugins).

## Usage

See the tutorials located in the `tutorials` directory.

## Contributing

Pull requests are very welcome!
See the [issue tracker](https://github.com/petebachant/turbinesFoam/issues)
for more details.

## Features

`fvOptions` classes for adding actuator lines and turbines constructed from
actuator lines to any compatible solver or turbulence model, e.g.,
`simpleFoam`, `pimpleFoam`, `interFoam`, etc.

## Actuator surface model (ASM)

An optional blade **actuator surface model** element
(`actuatorSurfaceElement`) can be selected per line/blade instead of the
default actuator line element. It is a **hybrid** of two published models, not
the model of one paper:

- the **chord-averaged sampling and the uniform chordwise force distribution**
  follow Yang & Sotiropoulos [YangSotiropoulos2018] (arXiv:1702.02108v4, Sec. 2.1);
- the **force spreading** is a spherical Gaussian kernel,
  `eta = exp(-(r/eps)^2)/(eps^3 pi^1.5)`, as in the actuator surface model of
  Massie, Ouro, Stoesser & Luo [Massie2019] (2019, *Energies* 12(24):4741,
  doi:10.3390/en12244741, Eq. 13), whose width is
  `eps = max(c/4, 4*cbrt(V_cell))` ("after Mendoza et al."; the Mendoza
  reference is an inferred candidate [Mendoza2019], not verified). The paper's own
  smoothed four-point cosine delta kernel is not used here (see the
  *Kernel adaptation* note).

The element computes the same blade element momentum loads as the line model
(same coefficient lookup, dynamic stall, added mass, end effects, and CSV
output) but differs in three ways:

1. **Chord-averaged inflow** — the inflow velocity is the arithmetic mean of
   the cell-interpolated velocity at the midpoint of each of `nChordwise`
   equal chord strips, instead of a single sample at the quarter chord.
2. **Uniform strip-wise force projection** — the element force is split
   evenly across the `nChordwise` strips (`forceVector_ / nChordwise` per
   strip), each projected with its own Gaussian kernel (unless the opt-in
   `chordwisePressure` block of `profileData` is active, which shapes the
   chordwise split from a pressure table).
3. **Mesh-based projection width** — epsilon is `2 * cbrt(V) * meshFactor`
   (cell volume and `GaussianCoeffs.meshFactor` only), with no chord-length
   term, so the model couples to meshes finer than the chord. The default
   `meshFactor 2` gives `eps = 4*cbrt(V)`, the mesh branch of Massie et al.'s
   `max(c/4, 4*cbrt(V))` **without** its `c/4` branch; a case that sets
   `meshFactor 1` (the NREL Phase VI case does) uses `eps = 2*cbrt(V)`, half
   of that. State the value used whenever a result is quoted. `meshFactor`
   scales the ALM and the no-mesh ASM projection epsilon and the ASM+mesh
   `kernel gaussian` ablation; it has no effect on the ASM+mesh cosine kernels
   (`cosine`, `cosineConservative`; support `2.5*h` of the cell).

The cell loop that deposits the force is prefiltered with the chord bounding
box grown by the kernel's truncation radius `eps*sqrt(ln 1000)` in metres; the
Gaussian is dropped beyond it, where it is below 0.1 % of its peak.

### Configuration

In the line (`actuatorLineSourceCoeffs`) or blade subdictionary:

```
elementType actuatorSurfaceElement;
nChordwise 5;      // optional, default 5
```

Both keys are optional and reach every element of the line/blade. With
`elementType` absent (or set to `actuatorLineElement`) the case runs the
default, unchanged actuator line model. An unknown `elementType` fails with a
run-time selection error listing the registered types. See the
`tutorials/axialFlowTurbineASM` tutorial for a full HAWT example and
`tutorials/axialFlowTurbineASM/compareALMvsASM.py` for an ALM-vs-ASM
side-by-side comparison of two run directories. The comparison reads whatever
each run directory contains, so run both cases to the same `endTime` for a
meaningful comparison: the ASM tutorial ships with `endTime 0.1` to bound its
runtime, while the ALM tutorial defaults to `0.5`.

### Notes

- **Kernel adaptation:** Yang & Sotiropoulos's 3D smoothed-cosine delta
  kernel (5-cell) is not implemented in this element; the Gaussian kernel of
  Massie et al. is used instead and documented as the adaptation (the blade
  surface distributor `bladeSurface` does implement the cosine kernel).
- **Force preservation:** the Gaussian kernel is evaluated at cell centres
  and not discretely renormalized; total-force preservation is approximate
  and inherited from the line model.
- **Turbulence injection:** only the momentum/force path uses the
  strip-wise spreading; turbulence injection (`addTurbulence`) keeps the
  inherited single-point kernel.
- **Tip correction:** the surface element stores its mesh-based projection
  epsilon, so `tipCorrection { epsilon 0; }` (Dag & Sorensen) works on
  surface elements. Two defects kept the stored width at `-VGREAT` (the
  correction silently zero): the surface element never stored it (ASM, fixed
  in 3ed889b), and with a mesh-backed `surfaceGeometry` (ASM+mesh) the strip
  projection (`applyForceField`) is skipped, so it was never computed at all.
  The element now computes its epsilon in `addSup` whenever the projection is
  skipped. Only the ASM fix of 3ed889b covered the strip path; the
  mesh-backed path is covered by the later fix (test
  `tests/asmMeshTipEpsilon`). The deposited force is unchanged.
- **HAWT-only:** the surface element is turbine-agnostic in principle, but
  only the axial-flow HAWT path is tested here. CFTAL/VAWT usage is
  untested.
- **Epsilon semantics:** on the existing coarse tutorial mesh the ALM already
  selects the mesh-based projection width (`epsilon (mesh-based): 0.183` in
  both ALM and ASM debug output), so both models use the same epsilon there.
  The load shift in the tutorial comparison (mean Cp 0.67 for the ASM vs 0.55
  for the ALM over the same 0.1 s window) therefore comes from the
  chord-averaged inflow and the strip-wise spreading, not from epsilon. The
  surface model's mesh-only epsilon is intended to be re-validated on a finer
  mesh where it gives 1–2 cells of overlap.

## Near-tip virtual-camber correction (opt-in)

Line models (BEM, lifting line, actuator line) over-predict the lift within about three chords of the
blade tip because they sample the induction at a single chordwise point and miss the uneven chordwise
induction of the real wing (the "virtual camber"). [Trigaux2024] Trigaux, Villeneuve, Dumas & Winckelmans (2024,
*J. Fluid Mech.* 989:A1, doi:10.1017/jfm.2024.461; F. Trigaux PhD thesis, UCLouvain 2024, eq. 3.17-3.31
and App. C) give a correction function `F_Cl` of the effective tip distance. The option scales the
polar lift of every element:

```
cl <- cl * (1 - F_Cl((d_tip/c)_eff)),     (d_tip/c)_eff = integral from the element to the tip of ds / c(s)
```

The integral runs along the blade geometry chain with the chord linear between geometry points
(thesis eq. 3.29-3.31); `F_Cl` is read by linear interpolation in `d/c` from the published table and is
0 beyond the last tabulated `d/c` (3.46: outside the affected zone). There is no fitted coefficient.

### Configuration

Beside `tipCorrection` in `axialFlowTurbineALSourceCoeffs`:

```
nearTipCorrection
{
    active      on;                              // default off; absent block = off
    model       TrigauxVirtualCamber;            // the only registered model
    table       "system/trigaux2024_tableC.csv"; // case-relative or absolute path
    kernel      "3D";                            // CSV block (default 3D)
    sigmaOverC  0.25;                            // CSV block (default 0.25)
}
```

`table` is either the committed
`validation/phaseVI/data/near-tip-functions/trigaux2024_tableC.csv` (columns
`kernel,sigma_over_c,d_over_c,F_l,F_Cl,F_alpha_e`; one `kernel`/`sigmaOverC` block is used) or a plain
two-column `d/c F_Cl` file (blank or comma separated, `#` comments). `F_Cl` is independent of the kernel
type and size in the thesis tables (spread <= 0.004 at the Phase VI stations), so any block may be used.

### Behaviour and scope

* Applied after the polar lookup (and dynamic stall / added mass) and before the end-effect factor and
  the force, so the Dag & Sorensen circulation `0.5 c cl |Vrel|` uses the corrected `cl`, as in the
  thesis (the correction acts during the force step). Drag and the angle of attack are unchanged.
* `F_alpha_e` (the angle-of-attack correction that removes the mollification loss) is **not** applied:
  with `tipCorrection` (Dag & Sorensen) on, the mollification is already compensated and `F_alpha_e` would
  count it twice. Only the kernel-independent virtual-camber part `F_Cl` is used.
* `(d_tip/c)_eff` and `F_Cl` are computed once at construction and printed per element. The geometry of a
  rigid blade is static; for a deforming blade (FSI) the chain moves with the structure and the factor
  would have to be refreshed each step (not done).
* With `active on` the element CSV gets two extra trailing columns, `near_tip_f_cl,near_tip_d_over_c`;
  with the option off the output is byte-identical to a build without it.
* The Phase VI renderer exposes it as `--near-tip-correction on|off` (default on in the Phase VI renderer since Model
  Definition v1.4, `off` = v1.3; variant `tip-pitch-dag-sorensen-neartip` = v1.4); see `validation/phaseVI/README.md`.
* Caveat: the functions were derived on steady translating wings (NACA 0015, AR 15) against wall-resolved
  RANS; they remove the lifting-line-class error, not the ALM-specific mollification excess.

## Rotational augmentation (3D stall delay)

An optional **rotational augmentation** (3D stall delay) correction can
be applied to every element of a line/blade/turbine. It lives in the one shared
element force chain (`actuatorLineElement::calculateForce`), so the actuator
line, the no-mesh actuator surface element and the mesh-backed blade surface all
inherit it with no per-model code. It is additive and **default-off**: with the
block absent or inactive the produced element, line and turbine output is
byte-identical to the pre-change chain.

### Configuration

In the line (`actuatorLineSourceCoeffs`), blade or turbine subdictionary:

```
rotationalAugmentation
{
    active  off;       // optional, default off
    model   DuSelig;   // optional: DuSelig (default), Lindenburg, ChaviaropoulosHansen
    a       1;         // optional, DuSelig paper constants (a = b = d = 1)
    b       1;
    d       1;
}
```

`active`, `model`, `a`, `b` and `d` are all optional. An unregistered `model`
fails loudly (`FatalIOError`). `ChaviaropoulosHansen` reads `a` (default
`2.2`), `h` (`1`), `n` (`4`) and `pitchOffset` (`0`, deg); it takes the local
twist from the element pitch minus `pitchOffset`. The formulation below is the
`DuSelig` one. When the correction is active the element needs a
local radius and the rotor radius; the blade/turbine source injects these
additively as `radius` and `rotorRadius` (neither key is user-facing). The
injected station follows the comparison tool's identity

    radius = rootRadius + rootDistance * (rotorRadius - rootRadius)

with `rootRadius` the blade root cutout and `rootDistance` the normalized
spanwise position (0 at the root cutout, 1 at the tip). If an active block has no
radial geometry the element warns and skips the correction (no abort).

### Formulation

With `CL,2D`/`CD,2D` the static polar values, `CL,p = 2*pi*(alpha - alpha0)` the
potential-flow lift, `CD,0` the profile's zero-lift drag, `c/r` the local
chord-to-radius ratio, `R/r` the rotor-to-local radius ratio and
`Lambda = Omega*R / sqrt(U^2 + (Omega*R)^2)`, the correction is the original
Du & Selig (1998) formulation (AIAA-98-0021, the primary source for the
equations Yang & Sotiropoulos reproduce as Eqs. 9–12):

    CL,3D = CL,2D + fL * (CL,p - CL,2D)
    CD,3D = CD,2D - fD * (CD,2D - CD,0)
    fL = (1/2*pi) * [ (1.6*(c/r)/0.1267) *
                      ((a - (c/r)^((d/Lambda)*(R/r))) /
                       (b + (c/r)^((d/Lambda)*(R/r)))) - 1 ]
    fD = (1/2*pi) * [ (1.6*(c/r)/0.1267) *
                      ((a - (c/r)^((d/(2*Lambda))*(R/r))) /
                       (b + (c/r)^((d/(2*Lambda))*(R/r)))) - 1 ]

`1.6*(c/r)/0.1267` is a **prefactor** on the fraction `(a - X)/(b + X)`; `a` and
`b` are the numerator/denominator constants. The exponent is
`(d/Lambda)*(R/r)` for `fL` and `(d/(2*Lambda))*(R/r)` for `fD`; the paper
constants default to `a = b = d = 1`. This prefactor form is the primary-source
form, reproduced by NREL `AirfoilPrep.py`, BYU `CCBlade.jl`, Munduate (2002)
Eq. 3.6, IOP 2024 Eq. (3) and Li/Liu/Yang (2022) *Energies* 15:6533. The split
form printed by arXiv:1702.02108v4 is a transcription error and is not
implemented; see
`openspec/changes/archive/2026-09-24-rotational-augmentation/research-formulation-fidelity.md`.

The correction is applied in place on the coefficients **after** the static
lookup and **before** dynamic stall, added mass and the end-effect factor, so
every downstream stage and the per-element CSV consume the corrected values and
no stage re-applies it.

### Sensitivity note and claim boundary

- **No free-parameter calibration:** only the paper constants `a = b = d = 1`
  are used; there is no fit or tuning of the correction.
- **Near-tip behaviour:** for small `c/r` the prefactor vanishes and the lift
  factor `fL` tends to `-1/(2*pi)`, so the outboard stalled lift is *reduced*;
  `fD` is positive inboard and turns negative only in a thin tip band (zero
  near `r/R ~ 0.75` at the Phase VI `Lambda`). The equations are implemented
  literally with **no invented clamp**, and the behaviour is recorded rather
  than suppressed.
- **End-effect ordering:** the end-effect factor is applied after the hook, so
  the paper's Du–Selig → tip-loss order is preserved by construction; the tip
  lift is additionally reduced by the tip-loss model.
- **Claim boundary:** the correction is expected to change the trend and the
  stall onset of the deep-stall region; no agreement better than the documented
  Phase VI band is promised a priori. The combined Du–Selig + dynamic-stall
  model is **not** claimed validated.

## Nacelle surface model

An optional nacelle/hub **actuator surface model** (`nacelleSurfaceSource`,
Yang & Sotiropoulos, arXiv:1702.02108v4, Sec. 2.2) reads a triangulated surface
from an STL file and applies the paper's direct-forcing normal force (Eq. 19)
plus a friction-based tangential force (Eq. 21, Schultz–Grunow `cf` by default,
Eq. 22), spread onto the background grid with the smoothed four-point cosine
kernel (Eqs. 7, 8, 18). It carries no blade-element data and is usable
standalone (a rotor-less `fvOptions` entry — the paper's periodic-nacelle case)
or as an owned child of an axial-flow turbine via a `nacelle {}` subdictionary.

### Configuration

Standalone entry:

```
nacelle
{
    type            nacelleSurfaceSource;
    active          true;

    nacelleSurfaceSourceCoeffs
    {
        fieldNames          (U);
        selectionMode       cellSet;
        cellSet             nacelleCells;

        geometry            "geometry/nacelle.stl";  // required, ASCII/binary STL
        referenceVelocity   1.0;                     // required; U for Eqs. 21, 22 [m/s]
        rho                 1.0;                     // reference density for SI forces/CSV
        nu                  -1.0;                    // >= 0 uses it; else transportProperties.nu
        cfModel             schultzGrunow;           // or constant
        cf                  -1.0;                    // constant override / calibration
        bodyOrigin          (0 0 0);                 // sampling-contract body frame
        bodyAxis            (1 0 0);
        referenceArea       1.0;                     // cd = |F|/(0.5*rho*U^2*referenceArea)
        writeForceField     true;                    // write force.<name>
        writePerf           true;                    // postProcessing/nacelle/<name>.csv
        writeNodePerf       false;                   // postProcessing/nacelle/<name>_nodes.csv
    }
}
```

Composed through `axialFlowTurbineALSource`, which builds the source in
`createNacelle()` from the `nacelle {}` subdictionary (inheriting
`fieldNames`/`selectionMode`/`cellSet` and using `mag(freeStreamVelocity)` as
`referenceVelocity`):

```
nacelle
{
    geometry            "geometry/nacelle.stl";
    cfModel             schultzGrunow;
    // ... any nacelleSurfaceSourceCoeffs key except the inherited ones
}
```

Output: `postProcessing/nacelle/<name>.csv` with
`time,fx,fy,fz,f_n_mag,f_tau_mag,cd` (total force on the body in newtons,
`cd` from `referenceArea`) and, with `writeNodePerf true`,
`postProcessing/nacelle/<name>_nodes.csv` with the per-node body-frame
positions/normals/forces (`time,node,x,y,z,nx,ny,nz,fx,fy,fz,area`). The
distributed field is registered as `force.<name>` and is force per unit volume
per unit density, matching the incompressible `fvOptions` convention; the
compressible overload weights it by the local density.

### Notes

- **Friction-model limits:** Schultz–Grunow assumes a zero-pressure-gradient
  turbulent boundary layer and is keyed by the streamwise distance behind the
  nose (`Rex = U·x/ν`). In the hemisphere nose region `Rex → 0`, the relation
  is invalid, so `cf` is set to zero there and the nose friction is
  under-predicted by construction. Use a constant `cf` override for
  calibration studies.
- **MPI:** every rank holds the full node list and applies each node force to
  its own cells within the kernel support (a 5³-cell stencil). A node whose
  containing cell sits on another rank is resolved with a `findCell` and
  reduce/minimum sentinel; a sample that is unreachable on every rank is a
  fatal error.
- **`h` and `ũ`:** `h = cbrt(V_cell)` of the containing cell, and `ũ` is the
  current `eqn.psi()` iterand (PIMPLE does not expose the paper's predicted
  velocity) — both are documented adaptations.
- **Tests:** `tests/test_nacelle.py` runs the standalone case in serial and on
  two ranks (`tests/nacelleSurface`, a two-triangle plate with an analytic
  force), checks the CSV and total-force preservation, and asserts the fatal
  error paths for missing, empty and unparseable STL files.
- **Fork divergence:** `nacelleSurfaceSource`/`nacelleSurfaceSampler` and the
  `createNacelle()` wiring are new in this fork and are not part of upstream
  turbinesFoam. The nacelle is static — `rotate`, `tilt` and `yaw` move the
  blades and hub only.

### Validation

The fork adds a paper-faithful validation package for the nacelle model at
`validation/nacelle-asn/` (Yang & Sotiropoulos, arXiv:1702.02108v4, Sec. 4.1):
a rotor-less hemisphere + cylinder nacelle at Re = 1000 in a streamwise-periodic
30R x 20R x 20R cell, represented only by `nacelleSurfaceSource`.

- `config/case.yaml` is the single source of truth; `tools/generate_case.py`
  renders the committed `case/` skeleton (non-destructive `--check`) for the
  paper's coarse (153x80x80) and medium (115x151x151) grids, and the case
  probes the metric-station lines every time step for the profile series.
- Digitized wall-resolved-LES reference profiles (Fig. 5/Fig. 6, panels
  1R..19R) live in `data/reference/` with `PROVENANCE.md`;
  `scripts/compareNacelle.py` forms `⟨u⟩(z)`, the resolved `k(z)` and
  `CD = |F_drag| / (0.5 ρ U∞² πR²)` and enforces the per-station/per-grid
  acceptance. The paper's permeable-disk `CD = 0.48` is a datum, not a target.
- **Geometry:** `geometry/` is the shared deterministic gmsh + Python pipeline
  (`makeGeometry.py --check`) that produces the nacelle STL consumed by the
  case; blade STLs are reserved for a later change (the layout and metadata
  schema accommodate them).
- Staged Slurm: `scripts/slurm/stage0.slurm` (development partition: mesh +
  short stability run) is the only authorized execution; `production.slurm`
  (long queue: full wash-out + averaging) is **prepared only** and refuses to
  run without an explicit authorization.
- Closure adaptation: the paper's dynamic SGS model is not in standard
  OpenFOAM, so the headline is LES **WALE** with a documented URANS k-ω SST
  fallback; the nacelle has no body-fitted mesh, so near-wall quantities are
  not claimed.

## Blade surface model (imported-surface distributor)

An optional per-blade **blade actuator surface** (`bladeSurfaceSource`) imports
a triangulated blade surface (STL) and distributes the blade element momentum
loads over its triangles instead of the element strip projection (Yang &
Sotiropoulos, arXiv:1702.02108v4, Sec. 2.1). The owning `actuatorLineSource`
constructs it when the blade subdictionary carries `surfaceGeometry`; it is a
**distribution-only** model: the BEM chain (coefficient lookup, dynamic stall,
added mass, end effects, chord-averaged inflow) is unchanged and the surface
never samples per-node inflow or recomputes BEM loads.

### Configuration

In a blade subdictionary (`blades { blade1 { ... } }`) or a standalone
`actuatorLineSource`:

```
surfaceGeometry       "constant/triSurface/phaseVI_blade.stl"; // required; presence activates
surfaceOrigin         (0 0 0);        // construction frame; injected by AFTAL
surfaceSpanDirection  (0 0 1);        // outward root -> tip; injected by AFTAL (standalone default: bodyAxis, else (0 0 1))
surfaceChordDirection (0 -1 0);       // trailing -> leading; injected by AFTAL (standalone default (0 1 0))
surfaceFrame          canonical;      // canonical (default) | bladeRoot: input frame of the file
surfaceRootOffset     0.0;            // bladeRoot only (required there): hub radius, m
kernel                cosine;         // cosine (default) | cosineConservative | gaussian (ablation)
meshFactor            1.0;            // gaussian kernel only (inert for the cosine kernels); fallback below
rho                   1.0;            // reference density for the SI contract/CSV
referenceVelocity     1.0;            // accepted for shared-template parity; unused
nu                    -1.0;           // accepted for shared-template parity; unused
bodyOrigin            (0 0 0);        // optional body-frame override
bodyAxis              (0 0 1);        // optional body-frame override
writePerf             true;           // per-station CSV
writeNodePerf         false;          // opt-in per-node CSV
logDistribution       true;           // per-addSup instrumentation line/CSV
```

`surfaceGeometry` accepts an ASCII or binary STL; it is read as given, or
resolved against the case directory when that is not an existing file (the S1
resolution). `axialFlowTurbineALSource` injects `surfaceOrigin`,
`surfaceSpanDirection` (outward root -> tip) and `surfaceChordDirection`
(trailing -> leading, before element pitch) from the blade construction frame
after cone/azimuth; a standalone source supplies them itself, and a user
`bodyOrigin`/`bodyAxis` overrides the body-frame defaults.

**Conservative cosine kernel (`kernel cosineConservative`).** The default
`cosine` kernel deposits `f_c = -F w_c/V_c` with the dimensionless weight
`w_c` (Eq. 8), which is neither multiplied by the cell volume nor
renormalised: the deposited integral is `Sum_c f_c V_c = -F Sum_c w_c`, equal to
`-F` only on a uniform cubic stencil. On a graded mesh it is off: 1.43-1.63x
on the IEA-15 asm-mesh template (nodes up to 4.6x at the refinement interface,
under-deposit 0.53-0.9 on the fine side), 1.0002 on the Phase VI mesh
(`validation/tools/deposit_weight_sum.py` measures it). `cosineConservative`
keeps the same weights and deposits `f_c = -F w_c/Sum_c'(w_c' V_c')`, so that
`Sum_c f_c V_c = -F` to round-off for every node (the sign is the reaction on
the flow). The denominator is accumulated per node over the local cells and
reduced across ranks in one list reduction per distribution, so a support
crossing a processor boundary is normalised by its full cell set (tested on 2
ranks, `tests/test_conservative_kernel.py`; the cost is a second pass over each
node's support). A node whose support has no receiving cell on any rank
(zero total weight) deposits nothing, as the plain cosine path does, and is
counted (`bladeSurfaceSampler::zeroSupportNodes()`, with a warning). The
default `cosine` path is bitwise unchanged; the IEA-15/22 asm-mesh case
generators render `kernel cosineConservative`, and the fsi-smoke
`KERNEL=` pass-through accepts it.

**Input frame of the surface file (`surfaceFrame`).** The default,
`surfaceFrame canonical`, is the legacy convention: the file is in the
canonical generation frame (+z span from the rotor origin, +y chord trailing ->
leading, +x = y ^ z) and every existing case is unchanged (bitwise).
`surfaceFrame bladeRoot` reads a file in the blade frame *f* of the
fem-shell/WindIO v2 mesh: +z span with the origin at the blade **root**, +x
chord trailing -> leading, +y suction/downwind, twist and prebend baked in, no
cone, tilt or pitch. `surfaceRootOffset` (required with `bladeRoot`) is the
distance along the span from the rotor origin to that root, i.e. the hub
radius (the hub centre is at `(0 0 -hubRadius)` in *f*). *f* -> canonical is
`Rz(+90 deg)` plus the shift,

```
x_c = -y_f,   y_c = x_f,   z_c = z_f + surfaceRootOffset
```

and the canonical frame is then placed by the injected construction frame as
before, so the cone, the prebend tilt, the azimuth and the static
azimuth/tilt/yaw/pitch act on it. A frame-*f* file therefore gives the same
centroids and normals as the equivalent canonical file read with the default.
A missing `surfaceRootOffset` or an unknown `surfaceFrame` is fatal.

**Construction span of a `bladeRoot` surface.** `axialFlowTurbineALSource`
injects, for the canonical frame, `surfaceSpanDirection = tipPoint - rootPoint`
of the element points (legacy, unchanged). A frame-*f* file already carries the
prebend and the sweep, which the element points include as well, so that span
would count them twice (measured on IEA-15: the placed quarter chord up to
1.38 m chordwise and 4.42 m normal off the element line at the tip). With
`surfaceFrame bladeRoot` the injected span is the **coned span** only: the unit
radial direction rotated by `coneAngle` about the azimuthal direction, then by
the azimuth of the first element (like the chord); tilt, yaw and pitch act on
the placed surface afterwards as for the elements. The prebend and the sweep
then come from the file alone and the placed section quarter-chord points lie
on the element line (`tests/test_surface_span_placement.py`). The IEA-15/22
asm-mesh twins render `surfaceFrame bladeRoot; surfaceRootOffset <hub radius>`
and `tools/stage_blade_stl.py` converts the committed case-frame STL to frame
*f* when staging it.

**`projectElementForce` (suppression semantics):** when the surface is active,
the blade source injects `projectElementForce false` into every element dict
of that blade, so the element strip projection is suppressed and the node
distribution reaches the momentum equation exactly once. The element still
computes its force and writes its element CSV and public `force()`; only the
strip projection into the field is skipped. Without `surfaceGeometry` the key
is not injected (element default `true`) and the delivered ALM/no-mesh ASM
behaviour is byte-identical. A user-set `projectElementForce` in the blade
subdictionary is passed through when no surface is configured.

**Kernel modes:** `kernel cosine` (default) is the paper's smoothed four-point
cosine kernel with support `2.5*h` (Eq. 8, `h = cbrt(V)` of the node's
containing cell). `kernel gaussian` selects the ablation that matches the
no-mesh ASM width: `eps = 2*cbrt(V)*meshFactor` with the truncated support
`eps*sqrt(ln 1000)` (D7). `meshFactor` is read from the surface subdictionary,
then from `profileData GaussianCoeffs.meshFactor` in that dictionary or,
failing that, in the owning elements (where AFTAL copies the blade
`profileData`), then the element default `2.0`. The Gaussian mode is an
**ablation** that isolates the
distribution geometry from the kernel/width confound, not a separate model.

### Output

Written on the master rank under `postProcessing/bladeSurface/`:

- `<owner>.surface.csv` (`writePerf`, default `true`), one row per element
  (its radial patch):
  `time,station,root_dist,area,force_x,force_y,force_z,c_ref_n,c_ref_t,f_ref_n,f_ref_t`.
  `force_*` is the patch force on the blade in newtons (`rho`-scaled);
  `root_dist` uses the element convention and `c_ref_*`/`f_ref_*` the element
  definitions, so `comparePhaseVI.py` consumes the file without a new
  conversion.
- `<owner>.surface_nodes.csv` (`writeNodePerf`, default `false`, written even with `writePerf false`, e.g. on `deformationFrom` blades):
  `time,node,x,y,z,nx,ny,nz,fx,fy,fz,area,station,chord_fraction`, per node in
  the **global mesh frame** (position, outward normal and force on the blade in
  SI units, `rho`-scaled) — the same frame as the element and turbine CSVs, so
  `sum X_i x F_i` reconstructs the reported torque without a frame change.
  `station` (the canonical STL span coordinate) and `chord_fraction` are
  azimuth-invariant labels, not coordinates.
- `<owner>.surface_distribution.csv` (`logDistribution`, default `true`):
  `time,nodes,candidates,mean_candidates,max_candidates,seconds`, one row per
  `distribute()` call. `candidates` is the number of candidate cell entries
  visited in that call (the bounded-query evidence: it is far below the naive
  `nodes * N_local cells` scan), `mean_candidates`/`max_candidates` are the
  per-node mean and maximum, and `seconds` is the wall time of the call. The
  same counts are emitted as one `Info` line on the master rank
  (`Blade surface distribution '<owner>.surface': ...`), which also reports
  `refresh search`/`refresh reduce`: the wall seconds of the per-node cell
  search run on each rotation (slowest rank) and of its list reduction, since
  the previous line (printed only, not in the CSV). The counters are
  observational only and never change the distributed result.

Both files are written with 12 significant digits: the per-node file is the
audit source of the moment convention below and its reconstruction oracle
(`rtol 1e-6`) cannot be represented with the default six digits. The element
and turbine CSVs keep the delivered precision.

**Moment/torque convention (D8):** while the surface is active,
`actuatorLineSource::moment()` returns the distributed node moment
`sum_nodes X_i x F_i` (global frame, per unit density) **instead of** the
element moment, and the axial-flow turbine projects it on the rotor axis for
the torque, `ct` and `cp`. The reported torque therefore reflects the
application points of the load actually applied; adding the element moment
would double count the same force. The per-node CSV is the audit source for
the reported torque.

### FSI vertex cloud and placement (S9)

The preCICE point cloud (`surfaceCoords`, the optional `coordinateFile`, the
reference of the per-step geometry rebuild and of the per-element rigid fit) is
the **placed** vertex cloud: the file vertices mapped by the very transform the
face centroids go through (`surfaceFrame` mapping, construction frame, static
azimuth/tilt/yaw/pitch), in the global frame. At zero displacement the
per-step centroids and normals of an FSI run therefore equal those of the same
case without `fsi`, at every step (`tests/test_blade_surface_frame.py`); the
nacelle sampler, which never places its surface, keeps the raw file vertices.
With the default `contract legacy` the exported coordinates and forces stay in
the global frame; the fem-shell exchange is the opt-in contract below.

For a structural participant that works in the file frame (T13 of
`odd/tasks/fsi-surface-pressure-forces.md`) the sampler exposes
`rawSurfacePoints()` (the vertices exactly as read, same index order as the
placed cloud), `placementRotation()` / `placementTranslation()` (the affine
raw -> global map at the FSI reference, `placed = R & raw + t`, with every static
transform composed in) and, for the blade, `bladeRootFrame()` / `rootOffset()`.
The rotor rotation accumulated after the reference (`fsiTotalAngle_` about
`fsiRotationAxis_` through `fsiRotationPoint_`, applied in `fsiUpdateGeometry`)
is protected state; T13 adds an accessor if it needs it.

### fem-shell exchange contract (`fsi { contract femShell; }`)

Notation: *G* global frame, *O* rotor origin, *a* rotor axis, `Q(th)` the
right-handed rotation about *a* by `th`, `R_s(th)` the right-handed rotation
about the solid axis `solidRotationAxis` (default `(0 1 0)`, +y of the frame
*f*; no translation), blade placement `x = R_b X + t_b` (the T12 affine map at
zero rotor azimuth, with blade offset, cone, tilt and hub offset), `th` the
solid-published `Theta`. The blade file is in the structural frame *f*, hence
`surfaceFrame bladeRoot` is **required** (fatal otherwise; the nacelle sampler
rejects the contract).

```
fsi
{
    contract         femShell;       // legacy (default, bitwise unchanged) | femShell
    solidRotationAxis (0 1 0);       // optional, femShell only
    coordinateFile   "coords.dat";   // optional, as in the legacy contract
    deformationFrom  blade1;         // optional, see below
}
```

* **Vertices.** The preCICE cloud (`surfaceCoords`, `coordinateFile`) is the
  raw frame-*f* file vertices `X_i`, registered once and never moved (the solid
  mesh coordinates at `theta = 0`; the legacy contract registers the placed
  global cloud). The vertex order is the surface reader's (it merges duplicate
  vertices), the same order as the legacy cloud.
* **Force.** The vertex force written to `surfaceForces` is
  `F_w = R_s(th) (Q(th) R_b)^T F_G` in newtons (the `rho` scaling is kept),
  `F_G` the legacy global-frame vertex force: the inertial force in the *f*
  axes at `theta = 0`; the solid applies `R^T(theta)` itself.
* **Displacement.** The value read into `surfaceDisplacement` is the solid's
  `d = R_s(th) u` (elastic part only, the rigid rotation is added here).
  The surface and the face centroids are rebuilt every step as
  `x = O + Q(th) (R_b (X + u) + t_b - O)`, `u = R_s(th)^T d`; at `u = 0` they
  are the legacy non-FSI placement at the same azimuth.
* **Blades 2 and 3.** `fsi { contract femShell; deformationFrom blade1; }`
  makes a blade apply blade 1's `u` (same surface file: the vertex coordinates
  in frame *f* are compared with the target's at the first update, fatal if they
  differ) with its own `R_b`, `t_b`; it registers no preCICE fields and writes no
  force. The target must be another blade with its own `contract femShell`
  block and no `deformationFrom` of its own (`Unknown deformationFrom target
  '<name>'`, fatal). One coupled mesh per blade stays possible: give each blade
  its own `fsi` block with `displacementField`/`forceField` names.
* **Test hook (without preCICE).** A start-time file `<time>/surfaceDisplacement`
  (a `vectorField`, one `d` per vertex in the surface vertex order, `femShell`
  only, `READ_IF_PRESENT`; the field name is `displacementField`) presets the
  displacement; the legacy contract never reads it.

**Rotor drive (turbine level).** `fsiRotor { thetaField Theta; omegaField
AngularVelocity; }` in the turbine coeffs (both keys optional, shown are the
defaults; `fsiRotor {}` is valid) makes the solid drive the rotor: the azimuth
is the value (rad, right-handed about the turbine axis, relative to the
construction placement; the blade offsets are already in `R_b`) of the
Time-registry `uniformDimensionedScalarField` `thetaField`, and the blade
angular velocity (rad/s) that of `omegaField`. The fields are created when
absent (0, or the start-time file `<time>/Theta`, `<time>/AngularVelocity`), so
the preCICE adapter's `globalData` interface binds to them by name. The rotor
is updated on every call, also repeatedly at one time (implicit iterations). A rotor that
starts at rest, or whose `AngularVelocity` arrives after construction, rotates
its elements correctly: when an element's velocity is zero and a non-zero speed
is requested, `actuatorLineElement::setSpeed(point, axis, omega)` recovers the
direction from the geometry (`axis ^ r`); non-zero velocities and zero-speed
requests are unchanged.
`tipSpeedRatio` only normalises the coefficients; `rotationDirection` and
`tsrAmplitude` do not apply (Theta is already right-handed about the axis). Absent
`fsiRotor`, the legacy azimuth integration is untouched. `fsiRotor` together
with `omegaOverrideField` is fatal. Tested without preCICE by
`tests/test_fsi_femshell_fluid.py`.

### FSI force export distribution (opt-in)

With an `fsi { ... }` sub-dictionary in the blade dictionary the sampler
publishes the per-vertex force (`surfaceForces`, newtons, global frame) to the
preCICE adapter. `forceDistribution` selects how the force of an element is
split over the faces of its patch **in that exported field only**; the flow
deposition (Eq. 18), the reported torque and every other output are unchanged
whatever the value.

```cpp
fsi
{
    forceDistribution areaUniform;   // default: area share, bitwise the delivered export
    // forceDistribution pressure;   // pressure-weighted export, needs the keys below
    cpTable     "system/S809_Re1M_cp.foam";  // chordwisePressureTable (cpTableToFoam.py)
    alphaMin    -5;     // optional table limits, as in chordwisePressure of the ASM
    alphaMax    14;
    maxAlphaGap 1.0;    // default 1.0
    minTotalCn  0.1;    // default 0.1
    maxKappaRatio 4;    // kappa/q accepted in [1/4, 4], default 4 (>= 1)
    debugFile   "fsiForce.dat";  // optional per-vertex trace
    debugPrecision 6;            // significant digits of the trace (default 6)
}
```

`pressure`, per element patch (faces partitioned by the radial patch):

1. every face has its LE-based chord fraction `x/c` (the sampler `chord_fraction`
   label, a material coordinate that survives the FSI deformation), its side —
   upper when its normal points to the element planform normal (the side the
   positive-alpha lift points to; faces in the section plane, i.e. at the edges,
   use the side of their position about the chord line) — its outward normal `n`
   and area `A`;
2. the table is read once (`chordwisePressureTable`) and queried at the
   element's current angle of attack and chord Reynolds number
   (`|U_rel| c / nu`, `nu` from `transportProperties`);
3. raw face force `f_i = -kappa Cp_i A_i n_i`; `kappa` (the dynamic pressure, a
   common factor that cancels) makes the normal component of the patch sum
   equal the element normal force; the remainder of the element force (the
   tangential, chordwise share) is spread by area;
4. **two-constraint correction.** With `r_i = X_i - p_q`, `p_q` the element
   quarter-chord point and weights `A_i`, the minimal-norm correction
   (minimising `sum |d_i|^2 / A_i`) that makes `sum f_i = F_e` and
   `sum r_i x f_i = M_e` is `d_i = A_i (lambda + mu x r_i)`: a uniform traction
   plus a force field linear in position (in the section plane, the load
   linear in chord). `lambda, mu` solve one 6 x 6 symmetric system per element
   and step. `F_e` is the element force in newtons and `M_e` the element moment
   about `p_q`, `0.5 c^2 L cm |U_rel|^2 rho` along the span axis plus
   `(position - p_q) x F_e`, with `rho` the blade `rho` (compressible: the
   element-local density). The patch force and moment equal `F_e`, `M_e` to
   roundoff; the centre of pressure of the export is therefore set by the
   polar `cm`, and the table sets the chordwise and upper/lower shape;
5. **fallback**: a table status other than OK (`alphaRange`, `alphaGap`,
   `reRange`, `lowLoad`, `notFinite`), no `cpTable` (`noTable`), an element
   whose station has a tabled and a table-less airfoil (`mixedTable`, below), a zero normal
   load (`noNormalLoad`), a wrong-signed `kappa` (`normalSign`), a `kappa` outside the accepted range
   (`kappaRange`, below) or a patch that
   cannot carry the six constraints, e.g. a single face (`singular`, plain area
   split, no correction) give the area split corrected to the same force and
   moment. The first occurrence per element and reason is printed and the
   counts per reason are reported at the end of the run (`pressure export used
   N times, uniform fallback M (reason k, ...)`), like the ASM chordwise shape.

**Per-element tables (IEA blades).** Instead of one `cpTable` the `fsi` block
may give one table per airfoil and a station map (both keys, not together with
`cpTable`):

```
cpTables   { "FFA-W3-211" "data/airfoil-cp/FFA-W3-211_cp.foam"; "FFA-W3-241" "..."; }
cpStations "data/airfoil-cp/stations_airfoils.foam";
```

`tools/airfoil_cp_stations_to_foam.py stations_airfoils.csv -o stations_airfoils.foam`
writes the map (`spanFrac`, `airfoilA`, `airfoilB`, `weightB` lists) from the
`windio_airfoils.py stations` CSV. Every element takes the station nearest to
its `rootDistance` (span fraction, 0 root to 1 tip, the span fraction the polars
use), evaluates the tables of both airfoils at its own alpha and Re and blends
`Cp = (1 - weightB) Cp_A + weightB Cp_B` per side. An airfoil missing from
`cpTables` has no table (thick, flatback and circular sections of the IEA tables,
`fallback.csv`). Owner decision: if either airfoil of the station has none the
whole station falls back to the corrected area split, counted `mixedTable` when
the other airfoil has a table and `noTable` when neither has (the tabled airfoil
is never used alone); an airfoil with weight exactly 0 is not needed. Table
statuses of either airfoil fall back with their own reason. The chosen station
and airfoils are printed per element at start-up (`[no table]` marks a missing
one). With a single `cpTable` the behaviour is unchanged.

Isolated unconverged rows of a table: `cpTableToFoam.py` interpolates a single
unconverged alpha row whose neighbours converged at most 1 deg away on each side
(`--fill-gap DEG`, off by default so existing tables are unchanged;
`windio_airfoils.py tables` passes 1) and lists it in the table under `interpolatedRows`
and in a header comment, instead of ending `validAlpha` there. The solver
reads the filled row like any other (it is the linear interpolation the solver
would return); S809 and every other table without such a row are written
unchanged. IEA-22 FFA-W3-211 (alpha 8 at Re 15 M) now has `validAlpha`
-8..16 instead of -8..7.

Compressible overload: the pressure export uses the element force, which
already carries the element-local density, instead of the node-local density
of the area split.

`kappa` range: `kappa = normalE/sumNormal` (element normal force over the normal
component of the table loads `-Cp A n` at unit dynamic pressure) has a pole where
`sumNormal` crosses zero, as on the IEA-15 blade near elements 135-136 (implied
surface pressure 1.2, 1.6, 2.8, 7.4, 95 q over the last accepted elements).
With `q = rho |U_rel|^2 / 2`, `kappa/q = F_n / (q sum(-Cp A n.n_e))` is
about `cn_polar/cn_table` (projected area about `c span`), 1 for a polar
consistent with its table; polar and table differ by at most a factor 2 on a
healthy station (3D and rotational corrections, Re, thickness blend), so the
accepted range is `[1/maxKappaRatio, maxKappaRatio]`, default 4 (admits the
2.8 of the IEA-15 approach, rejects 7.4 and 95); outside it the element falls
back (`kappaRange`, counted). Elements inside the range are bitwise unchanged.

Additional output with `forceDistribution pressure` only (the default modes
write the schemas above byte for byte): the station CSV gains
`pivot_x,pivot_y,pivot_z,mx,my,mz,cp_used,cp_reason,kappa,kappa_q` (the quarter-chord pivot,
the element moment about it in N m — the constraint of the exported patch —,
whether the table was used with the fallback reason, and `kappa` with
`kappa_q = kappa/q`, 0 when not computed), and the per-node CSV
(`writeNodePerf`) gains `exp_fx,exp_fy,exp_fz`, the exported face force in
newtons, global frame. `fsi-smoke/scripts/check_coupling.py --elements` reads
the station CSV when no element CSV exists, so patch force and moment
conservation (fluid vs solid vs element) can be verified end to end.

### Notes

- **Rotating frame:** `rotate`, `translate` and both `pitch` overloads are
  forwarded by the blade source, so the nodes stay in lockstep with the
  elements; the per-node CSV is global (it reflects the azimuth) and the node
  ordering is fixed at construction. `setSpeed`, `scaleVelocity` and
  `setOmega` do not move the geometry.
- **MPI:** every rank holds the full canonical node list and queries the bins
  over its own cells; each local cell is written exactly once and the totals
  are `returnReduce`d. A node whose containing cell is on another rank is
  resolved with the S1 `findCell` + reduce/minimum sentinel; an unreachable
  sample is a fatal error.
- **Bounded query:** the per-rank uniform bin grid over the local cell centres
  is built once (the mesh is static). Each `addSup` visits only the bins
  overlapping each node's support box **at the node's current position** —
  never every local cell — so the blade can rotate through the mesh without
  losing the receiving cells of a node. The per-node local cell size `h_i` (the
  kernel width) is refreshed on every rigid move with one `findCell` per node
  and a single list reduction.
- **Fork divergence:** `bladeSurfaceSource`, `bladeSurfaceSampler` and the
  shared `surfaceSamplerBase` are new in this fork and are not part of
  upstream turbinesFoam. The nacelle sampler is re-based on
  `surfaceSamplerBase` with unchanged (byte-identical) output.
- **Tests:** `tests/test_blade_surface.py` runs the standalone
  `tests/bladeSurface` fixture (partition of unity, default path, suppression,
  CSV schemas, two-rank totals, Gaussian conservation, STL failure paths) and
  the minimal rotating `tests/bladeSurfaceAFTAL` fixture (rotation lockstep
  and the D8 surface moment against `turbine.csv`);
  `tests/test_fsi_force_units.py` and `tests/test_fsi_pressure_export.py` cover
  the FSI export (units/frame, pressure-weighted export: patch force and
  quarter-chord moment to roundoff, table shape, fallbacks, flow and default
  bitwise unchanged).

## References

Every implemented model is cited, with DOI and equation numbers, in the repository-level
[`REFERENCES.md`](../REFERENCES.md); code comments refer to its entries as `[Key]`.

## Publications

Bachant, P., Goude, A., and Wosnik, M. (2016) [_Actuator line modeling of vertical-axis turbines_](https://arxiv.org/abs/1605.01449). arXiv preprint 1605.01449.

## How to cite

The latest release of turbinesFoam can be cited via DOI thanks to Zenodo: [![DOI](https://zenodo.org/badge/4234/turbinesFoam/turbinesFoam.svg)](https://zenodo.org/badge/latestdoi/4234/turbinesFoam/turbinesFoam)

## Acknowledgements

This work was funded through a National Science Foundation CAREER award,
principal investigator Martin Wosnik ([NSF CBET
1150797](http://www.nsf.gov/awardsearch/showAward?AWD_ID=1150797), Energy for
Sustainability, original program manager Geoffrey A. Prentice, current program
manager Gregory L. Rorrer).

OpenFOAM is free, open source software for computational fluid dynamics (CFD),
developed primarily by [CFD Direct](http://cfd.direct), on behalf of the
[OpenFOAM](http://openfoam.org) Foundation.

Interpolation, Gaussian projection, and vector rotation functions adapted from
NREL's [SOWFA](https://github.com/NREL/SOWFA).
