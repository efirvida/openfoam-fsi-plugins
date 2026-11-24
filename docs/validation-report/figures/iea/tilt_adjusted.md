**First-order shaft-tilt allowance: the references carry a 6 deg shaft tilt, the CFD cases none; C_P x cos^3(tilt) is the untilted-rotor estimate of the tilted-rotor C_P (not simulated; first order, and the allowance also applies to C_T, alpha and the spanwise loads)**

| run | C_P | C_P x cos^3(tilt) | vs OLAF [%] | vs OLAF force-integrated [%] |
|---|---|---|---|---|
| ALM, Glauert tip, 20 rev | 0.5365 | 0.5277 | -0.7 | +4.2 |
| ALM, Glauert tip, continuation (revs 21-23) | 0.5461 | 0.5371 | +1.1 | +6.1 |
| ALM, D&S tip, continuation (revs 21-23) | 0.5666 | 0.5574 | +4.9 | +10.1 |
| ALM, Glauert tip + rotational augmentation, 20 rev | 0.5405 | 0.5316 | +0.1 | +5.0 |
| ASM, Glauert tip, 20 rev | 0.5743 | 0.5649 | +6.3 | +11.6 |
| ASM, D&S tip, superseded library | 0.6187 | 0.6086 | +14.6 | +20.2 |
| ALM, D&S tip, 20 rev | 0.5637 | 0.5545 | +4.4 | +9.5 |
| ASM, D&S tip, 20 rev | 0.6066 | 0.5967 | +12.3 | +17.8 |
| ALM, D&S tip, nacelle off (revs 24-26) | 0.5629 | 0.5537 | +4.2 | +9.4 |
| ALM, D&S tip, nacelle on (revs 24-26) | 0.5644 | 0.5552 | +4.5 | +9.7 |
