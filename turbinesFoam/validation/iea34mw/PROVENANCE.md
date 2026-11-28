# IEA 3.4-130-RWT package: provenance and decisions

Counterpart of [`../iea22mw/PROVENANCE.md`](../iea22mw/PROVENANCE.md). Task: `odd/tasks/validation-report.md` T15
(S10, L12/L13).

## Source

| | |
|---|---|
| Repository | <https://github.com/IEAWindSystems/IEA-3.4-130-RWT> (clone read at `/scratch/leahk/eduardo.donestevez/IEA-3.4-130-RWT`) |
| Commit | `aacff396f46b35f7104d83be095f859684013405` (2026-09-14, "Merge pull request #22 from IEAWindSystems/windio2p1p1") |
| Licence | Apache-2.0 (`LICENSE` of the repository); the inputs are copied unmodified |
| Reference | Bortolotti et al., *IEA Wind Task 37 on Systems Engineering in Wind Energy - WP2.1 Reference Wind Turbines*, NREL/TP-73492 (2019) |
| Copy | `data/source/` (68 files, copied, not linked): `yaml/IEA-3.4-130-RWT.yaml` (windIO 2.1.1), `performance/performance_ccblade.dat`, `openfast/` (AeroDyn15, AeroDyn15 blade, ElastoDyn, ElastoDyn blade, ElastoDyn tower, `Cp_Ct_Cq.txt`) and `openfast/Airfoils/` (30 polars `IEA-3.4-130-RWT_AeroDyn15_Polar_NN.dat` + 30 coordinate files) |

The files are untrusted data: every tool only reads them (the generators and the OpenFAST driver check the
sha256 below; the tests compare this table with the files). Every committed artefact is derived from them by a tool
with a `--check` mode: `tools/blade_geometry.py` (`data/iea34mw_blade.csv`), `scripts/buildPolars.py`
(`data/polars/`), `scripts/build_openfast_templates.py` (`data/openfast-v5-templates/`),
`scripts/ccblade_rated_row.py` (`analysis/ccblade-rated.json`).

sha256 of the copied files (`sha256sum`, paths relative to this directory):

```
6ce5b05b756f2647088f79ce1990cd2e1ad1540a524b2ee369d3786c8f0b8576  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF00_Coords.txt
3619c06092dd28fb5530f5acb44ef7144056ea21ac6fe3c548f745bfe3035244  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF01_Coords.txt
90c90d031ccd06222f175e0a4c4e53ba459ad56f5e862e8c243bc60e7cca4fc2  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF02_Coords.txt
16b9b64ce7d3f6d475041246746c9b7592efae7b4c069d0452daf5881a8c678c  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF03_Coords.txt
6aac474260974df06ef12ebfc31c810c21fc3a3c0c71372c2ac09689972337b9  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF04_Coords.txt
8e00cb77f2ce77528c95582136d1a4f4d2eb87eb158b6fa4ceaf07800251a116  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF05_Coords.txt
490ed77fd9e47665c09ea3c00d931a566aab1bd524a2eca46bacb314002973e3  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF06_Coords.txt
926c41e6844bd7b568e55ab1c133ac39a4c3880b529d0f5c402ceb38a14618bc  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF07_Coords.txt
3a8f4b0ea070505ede6da673fedbe149422cee336e805e16eb23d05c91b7a1a8  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF08_Coords.txt
a609dc968bc5f7462a1e5b356c9951f900026e8967f2f34a7abc2dae72898d19  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF09_Coords.txt
434950c73ce6fb97880ab8892c64c1c9959bd02a67c0e403da6f75d48b151b0f  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF10_Coords.txt
a1dd0d0af5174c81e372fdeef6e698cd2bba630d5954d14a37b8260fcbf963b3  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF11_Coords.txt
c2801194a75828a5a71c1aeb3072d095dbcd5a0883722cfc3a86d938b14b787a  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF12_Coords.txt
9942c2e67526c5e4cdb9bd9971afd1f207c7360cc06b885f6feba3d7e26f0695  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF13_Coords.txt
683d9f82edb908867392b304855a4a21220f468d666028052662d72d16e9986e  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF14_Coords.txt
32b8d31c9c2ee2808c3ac19398a7392c1764decede601e2345810000b69dea00  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF15_Coords.txt
fd1a76af03535e706c5b7a5b2bcdcd4cbf012d97738dd01af942c2d70acc0c1c  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF16_Coords.txt
bda7fde6fdc4e3c535547cd0f286eee918cea7e0f3957f229d95e28783034d40  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF17_Coords.txt
75eec4653c9ae8a0381720c9df104db030f5e5e025b84a517caaf850bc9c9a2e  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF18_Coords.txt
ddbb1ea7f1905aac59098bb39ca5bc984c7009480ccca03cc6cc53d66791f790  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF19_Coords.txt
132b6537494c5158981b3575728d534ebc6db44d7e9e24d6eb4c046870df4b50  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF20_Coords.txt
ccfec2893b460b9b1fa96c57f0e4eaec394e10b07694e7b201f11370ad1c3e6c  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF21_Coords.txt
95ad56328cbdfb917ffeeeb98af76053dff1179ec81ce8ee11117e9c9d4ce72a  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF22_Coords.txt
8dc6650a2e355f42b2a1acec99ff5ad01616462dbfec007d5dcda9816c147ccd  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF23_Coords.txt
5a61d9b64bf3f569942f6b801203842fba38a2d15696f3ad41d29d130b7a1e65  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF24_Coords.txt
17ede0e68c5c81bacd6580b3aea3e2acf11ed18ba63234b91381b7514646a5d0  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF25_Coords.txt
65321c0e9ae886b762cc45bcb1aa9ce7fd2eeb22ff78e53d36d8b642b740e8a8  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF26_Coords.txt
7049e214a255c80e1dde68371ace9d2f734ee894046a4d0a537622f4fd8dfb0a  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF27_Coords.txt
7049e214a255c80e1dde68371ace9d2f734ee894046a4d0a537622f4fd8dfb0a  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF28_Coords.txt
7049e214a255c80e1dde68371ace9d2f734ee894046a4d0a537622f4fd8dfb0a  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AF29_Coords.txt
c2678a1a107c65201ad8a8accff3552cc2cbecb1d58c15c42d92c3e278ba3426  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_00.dat
cf867f3fae24a879f34706de5e0c25d6461602ccc548acf1780dfdfece9e6c84  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_01.dat
f83e808ab9fdc0b6ff591efa3d5b937e2c7379ceda95de2ad6a5b9807af19147  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_02.dat
dfd9b210d20ab715986db8c6736dce2d1887a5e3e576d06b384afc75a4cd4a8f  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_03.dat
4058a4175d7e3d1de6f359c24b1910024dccba8302c3c8917eab6050c56a7043  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_04.dat
b23602d7d1fe47ca7653b02413ad1b2976bed9c6f5ace1ad166c32e63f85e4c3  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_05.dat
ebee3229525c6fb7145c601fa5c4cdb43c25b8c0b8e869cdf334436da3addded  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_06.dat
0ce4e0f54c4a375d25039f6e006fb1ede416316beb32bfeacbc04587ec0420d5  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_07.dat
3c665a8735c745857c4f57258d105f3a1ec7496c3b48fd93f921f5f83c575010  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_08.dat
4954fcdfe7591d94c5896518befd20197cdd2e2130db40205e546bd28a65c1df  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_09.dat
15aa27aa27fddce014f951634e289fde80d069c7c3fcad25a4d79e941f3bdbb2  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_10.dat
164a2806ee132ca5c8ea921e7e5c7925a7fe41cf5127c41eadb188170682015a  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_11.dat
4254a6206c09686584a3bf2d81504dcf5045bddb2de3605da9f7080459c1ac91  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_12.dat
48b11b0c93976c44bc7d69209bd72edc8199b6714ee95fbaddead859abb78467  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_13.dat
23828f472ce08154a7a57cc96ed8260003a25ea42ad8a09e4304d12ca327b3cc  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_14.dat
6bd96a0b7b20b408562fb50e275772310e33acf05bd44adb829bdf5b08ec1489  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_15.dat
733eb236859c6acdf0120c3de2046f2c455ea3e19e640981608d0c4279decff2  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_16.dat
2e96a81caca4416cf7075b996ac4fbdfa08b7bae39cc1fefc3251e3dbde9d8d4  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_17.dat
7b1fa6dc26226f37ae3c237d99ce7b6cb6738a16b8d52a38d5aaf2ff9ea1fe50  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_18.dat
7057ab8d3e547444bc92b256340e637e2567db13c668d141cee45c153b3a8d72  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_19.dat
5b84173a8a34e2e9adf23b2848751edbda29bf5a4ce90226ff5408ef8cdf220b  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_20.dat
8a20306b987d807035df6408aac482b8ff4d104e81253ac3f8ec75ded66c79aa  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_21.dat
fbce8f42b273a799ddd0f20cc628b75a1bc63a032b84e0ef5d9476086f0aa383  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_22.dat
b695ef2cc1fad9ee7dfde2186dc5ff681091642cbbfde65d4f99c50e2a64543b  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_23.dat
e17eccb2ef0fee09894988940587108642f75c312bfd6a09d26cd292e783f19b  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_24.dat
44b07c3e6cb4dd895a14e93c3b28a89404050e6d02b389729660825146c06ee8  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_25.dat
6e20bd5ba8aa061b03dd121cb6cca632e04341b29bb0f89fbbd560746ef33543  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_26.dat
eadfa644acec5b2cea54bf4f4dca17f5b09b3b16cc25e500c48375dbf05e188a  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_27.dat
47618dc513572df1959794043475662414c59df3adc2c34c826aab398e56a44a  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_28.dat
c3acfb542f9729ee871a246f8f14e7316cc302d492c64cbd06a283675fa588da  data/source/openfast/Airfoils/IEA-3.4-130-RWT_AeroDyn15_Polar_29.dat
bc13afd30047dabd575b0b21938c3177c1e1d7708ec44cca6a1ce88a5b9ab608  data/source/openfast/IEA-3.4-130-RWT_AeroDyn15.dat
f3761da4159b90e21f7274664dadb1ddf6021f970027b23d9e163df04a28ef50  data/source/openfast/IEA-3.4-130-RWT_AeroDyn15_blade.dat
62d44ef24ef5435e2b67984a7728085bbdaed4950bcb240f6fd384463161d257  data/source/openfast/IEA-3.4-130-RWT_Cp_Ct_Cq.txt
6b5a7d31ee19a237488b7f24514b4d877d73289f97bc6e4bdd201cb9bee7257e  data/source/openfast/IEA-3.4-130-RWT_ElastoDyn.dat
5abe9f9f5ed8d64475a536a185964a6950409f8b47635c4a3b589e996b25b5d8  data/source/openfast/IEA-3.4-130-RWT_ElastoDyn_blade.dat
b48d148888580e774a2fe2369cdde3c9b71dcbb3a87eda2d0a430f9fe8d77bb3  data/source/openfast/IEA-3.4-130-RWT_ElastoDyn_tower.dat
cc4df837e0cae5dc03f774dc4d42d019fb98064ae7ad8d1c133ef7701d47e329  data/source/performance/performance_ccblade.dat
2a25f800fadb2b78c518445fdd9afefa108502ccbcf8ea06872ab50f37247ac1  data/source/yaml/IEA-3.4-130-RWT.yaml
```

## Radius decision (evidence)

`R = 64.90852112228899 m` = ElastoDyn `TipRad` = `HubRad` (2.0 m) + the AeroDyn `BlSpn` of the last node
(62.90852112228899 m): the **along-blade tip radius**, not the rotor-plane projection (`64.9085 cos 3 deg = 64.82 m`),
as in the IEA-22 package and unlike the IEA-15 one. The windIO `assembly.rotor_diameter` is 129.82183952 m (nominal
130 m), i.e. 2 R to 4.8 mm (2.4 mm in R); the ElastoDyn/AeroDyn value is used because both the OpenFAST references and the
chord/twist table are built on it. `r_over_R = radius_m / R` (tip exactly 1.0). Hub radius 2.0 m (hub diameter 4.0 m),
precone 3 deg (ElastoDyn `PreCone = -3`), prebend -2.5 m at the tip (`BlCrvAC`), hub height 110 m, tower 0-108 m
(11 windIO stations, `Cd` 0.5), overhang 5.0 m (horizontal).

The chord and twist of the AeroDyn table coincide with the windIO `outer_shape` to 1e-15 (`blade_geometry.py`
cross-check), so the two files describe the same blade.

## Rated operating point

| | |
|---|---|
| Wind speed | 9.812675420388173 m/s |
| Rotor speed | 11.558109469927391 rpm (1.2104 rad/s) |
| Collective pitch | 0.0 deg (fine pitch) |
| TSR `Omega R / V` | 8.00626 (control `optimal_tsr` 8.01754) |
| Source | `performance_ccblade.dat`, the first row at which the electrical power reaches the rated 3.37 MW |

Justification: as for the IEA-22 (WISDEM "rated row"), the point is a row of the turbine's own published operating table, so
wind speed, rotor speed and pitch come from one consistent row and no value is typed. At this row the rotor has just
reached the rated power at the maximum (fine-pitch) condition: pitch is exactly 0 deg and the TSR equals the design TSR, so the
blades are at their design incidence (attached flow, the regime where the Phase VI production configuration is
validated). The windIO control section also lists `rated_rotor_speed` 11.634 rpm (the ROSCO set point); it is not the
CCBlade table row (0.65 % higher) and is not used, because the table row is the one the CCBlade, ROSCO `Cp_Ct_Cq`
and OpenFAST references are consistent with.

Published CCBlade performance at this point (`analysis/ccblade-rated.json`): aerodynamic power 3.59785 MW, thrust
627.28 kN, torque 2.97254 MN m, root flapwise moment 9.0291 MN m, `Cp` 0.47157, `Ct` 0.80676, `Cq` 0.05902 (published
normalisation). The coefficients of the file are normalised with an area of 13 183.56 m^2 (R = 64.7801 m, recovered from the
row itself with rho = 1.225), 0.2 % below `pi R^2` of this package; on the package area they read `Cp` 0.46970, `Ct` 0.80357,
`Cq` 0.05867. Cp and Ct of every CFD and OpenFAST result in this package use `pi R^2`.

## Tilt, cone, tower

- **No shaft tilt** (as the IEA-22 package, owner decision 2026-11-02): the rotor axis is horizontal in the CFD case and the
  OpenFAST references use `ShftTilt = 0`, `OverHang = -5.0` (windIO horizontal overhang; the source value -5.0191 m is the
  along-shaft length of the 4.9996 deg tilted shaft) and `Twr2Shft = 2.0` (hub 110 m = `TowerHt` 108 + 2). `openfast_iea34.py
  setup --tilt` restores the real 4.9996 deg / -5.019096 m / 1.562589 m.
- **Precone 3 deg is kept** (blade geometry): `coneAngle -3` in the ALM/ASM, `PreCone = -3` in ElastoDyn; the element radius is
  the along-blade radius.
- **Tower on** in the CFD (windIO tower, `Cd` 0.5, 70 ALM elements) and in the OpenFAST references (`TwrPotent 1`,
  `TwrShadow 1`, `TwrAero True`, the 10-node AeroDyn tower table of the source). Nacelle and hub bodies off.

## Polars

One `profileData` file per AeroDyn node (`BlAFID = NN + 1`, 30 files), each a pass-through of the 200-point
`IEA-3.4-130-RWT_AeroDyn15_Polar_NN.dat` table (alpha, Cl, Cd, Cm; no coefficient changed). Drag Re rescaling
treatment, identical to the IEA-15/22 polars: the header Reynolds number of the source (6.0 million, the same for
all 30 files) is written as `Re 6e+06;` and `liftReCorrExp 0;` disables only the lift rescaling of
`profileData::updateRe` (it would shift the zero-lift angle), so the drag half of the Re correction stays active at
the local Reynolds number of each element. Unlike the IEA-15/22 files (3.0e6) the IEA-3.4 reference Re is 6.0e6.

## OpenFAST references

Layout of the v5.0.0-validated IEA-15 templates, values from the files above (rigid rotor, no controller, uniform rated
inflow `PLexp 0`, quasi-static airfoils `UA_Mod 0`, `AFTabMod 1`, `DBEMT_Mod 0`). One **deliberate deviation** from the
published AeroDyn file: `BEM_Mod = 2` (polar BEM, which projects precone and prebend as the ALM/ASM blades do) instead of
the source `BEM_Mod = 1` (legacy `NoSweepPitchTwist`); it is the value of the IEA-22 source file and costs +1.2 % in Cp
here (BEM_Mod 1: Cp 0.47646, Ct 0.80910; BEM_Mod 2: 0.48242, 0.81207), see the README. Everything else equals the source
(air density 1.225, `KinVisc` 1.4775510204e-5, `SpdSound` 340, tower table).

## Limitations

- A code-to-code comparison: the IEA-3.4 turbine has no measurements. The measurement claim for turbinesFoam rests on the
  NREL Phase VI case.
- All polars carry one nominal Re (6.0e6); the local chord Reynolds number at the rated point is 1.8e6 at the root, 8.9e6 at its peak (r = 30 m) and 1.1e6 at
  the tip (rho/nu of the AeroDyn file), so the drag rescaling is a mild correction over most of the blade.
- The OLAF reference is set up and sized but not run here (Slurm script `scripts/slurm/olaf-dp.slurm`).
