# P2.8 (script part) — experiment repeatability (done 2026-10-13)

Branch `prep/p2-8-repeatability` from `feat/phasevi-equispaced-blade`. Plan: `validation-evidence-register.md` section 4.

- [x] `turbinesFoam/validation/phaseVI/scripts/experimentRepeatability.py` (new; reuses `extractUAE6Reference.parse_stem`, no existing script edited)
- [x] `turbinesFoam/tests/test_phasevi_experiment_repeatability.py` (synthetic frames: masking, sine amplitude, n=2 std, pooling, grouping, `m`-marker group, schema)
- [x] CSVs `data/experiment/experimentRepeatability_{groups,summary,unreplicated}.csv`, regenerate with `python3 -I scripts/experimentRepeatability.py` (12 s, needs `articles/uae6/parquet`)
- [x] paragraph + table in the evidence register section 4 (status "computed")

Decisions: group key is (sequence, speed, signed yaw). NREL/TP-500-29955 p.16 ("for negative yaw error, M was used") and Table C-7 (p.193: "0, 1, M0, M1" under the 0 deg column; "an M in the 0 deg column indicates the yaw angle is represented by M000") make `h07m0000/01` the same flow condition as `h0700000/01`, so they are pooled (an earlier version kept them apart; superseded). Pooling raises H scatter (power 7 m/s 0.86 -> 1.66 %): the M files come from other sessions, which is real repeatability. S is same-session only (lower bound). Azimuth bins by `B3AZI`, 36 sectors, from the parquet (the verified decode of the `.eng`). Torque `LSSTQCOR` and power `ROTPOW` scatter identically (power derives from it). `CATALOG.md` line 82 calls `m` a neutral "campaign marker", which contradicts the report and PROVENANCE; not edited here, flag for the owner.
Open for P2.9: use `std_frac_pooled` at 7 and 10 m/s (table in the register); CT fractions are not usable near zero mean. Blockage sensitivity run is not part of this task and stays open.
