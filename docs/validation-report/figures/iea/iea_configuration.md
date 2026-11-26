**The IEA configuration against the production definition. IEA column: read from the rendered case dictionaries and the time step of the runs; Phase VI column: quoted from §1.2 and §2.3 of the report**

| item | IEA configuration (this section) | production definition (Phase VI) |
|---|---|---|
| velocity sampling | ALM: ring: 16 points on a circle of radius 3.3 epsilon around the element (12.3 m with epsilon = 3.74 m); ASM: chord strips (the ring is not used) | point at the element |
| tip and root treatment | D&S arms: D&S tip + Glauert root; Glauert arms: Glauert tip + Glauert root | Dag-Sorensen tip correction on, Glauert tip factor off; Glauert root (hub-loss) factor on |
| near-tip correction F_Cl | none (the production-definition cases of Section 3.7.2 have it) | Trigaux virtual camber, 3-D kernel, sigma = c/4, on |
| projection width | epsilon = 2 m_f h with m_f = 1 and h = 1.87 m the finest cell: 3.74 m for ALM and ASM; the chord branch c/4 (at most 1.44 m) is smaller everywhere; epsilon/c = 0.65 at the maximum chord (r/R 0.23), 0.89 at mid-span (r/R 0.51), 1.57 at r/R 0.88, 7.5 at the tip chord | epsilon = 2 m_f h with m_f = 1 (ALM: not below c/4), epsilon/c of order 1 or more along the blade |
| time step | fixed dt = 0.0187 s from the platform rule dt = 0.95 x finest cell / tip speed: 427 steps per revolution, the tip moves 0.95 of a cell per step | fixed dt = 1 ms, 835 steps per revolution; the tip moves 0.0378 m per step against h = 0.3143 m |
| mesh | blockMesh background with snappyHexMesh refinement around the rotor; finest cell 1.87 m, 3,449,054 cells; domain 3 D upstream, 7 D downstream, +-3 D lateral (D = 2R) | one mesh (D/32, h = 0.3143 m), 6.67 M cells |
| solver and inflow | pimpleFoam, URANS, kOmegaSST; uniform steady inflow, no shear, no tilt, no yaw; tower as an actuator line (excluded from the rotor thrust), no nacelle | URANS, kOmegaSST; uniform inflow; rotor only (no tower, no nacelle) |
| averaging | mean of the last 2 revolutions (revs 19-20 of 20) | revolutions 12-20 |
| switched off | dynamic stall; rotational augmentation (on only in the run "ALM, Glauert tip + rotational augmentation, 20 rev"); added mass | dynamic stall, rotational augmentation, added mass |
