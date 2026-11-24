**First-order shaft-tilt allowance: the references carry a 6 deg shaft tilt, the CFD cases none; cp x cos^3(tilt) is the untilted-rotor estimate of the tilted-rotor cp (not simulated)**

| run | cp | cp x cos^3(tilt) | vs OLAF [%] | vs OLAF force-integrated [%] |
|---|---|---|---|---|
| M3 snappy L2 (dt arm) | 0.5365 | 0.5277 | -0.7 | +4.2 |
| L2 Glauert, current library | 0.5461 | 0.5371 | +1.1 | +6.1 |
| L2 D&S continuation | 0.5666 | 0.5574 | +4.9 | +10.1 |
| L2 Glauert + Du-Selig RA | 0.5405 | 0.5316 | +0.1 | +5.0 |
| L2 ASM, Glauert | 0.5743 | 0.5649 | +6.3 | +11.6 |
| L2 ASM, D&S (pre-fix library) | 0.6187 | 0.6086 | +14.6 | +20.2 |
| ALM, D&S + Glauert root (20 rev) | 0.5637 | 0.5545 | +4.4 | +9.5 |
| ASM, D&S + Glauert root (20 rev) | 0.6066 | 0.5967 | +12.3 | +17.8 |
| L2 D&S nacelle off | 0.5629 | 0.5537 | +4.2 | +9.4 |
| L2 D&S nacelle on | 0.5644 | 0.5552 | +4.5 | +9.7 |
