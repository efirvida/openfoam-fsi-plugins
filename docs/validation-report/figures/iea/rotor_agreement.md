**Rotor-level difference of each run over each reference (100 (run - ref)/ref)**

| run | cp vs OLAF (free vortex wake) [%] | C_T vs OLAF (free vortex wake) [%] | cp vs OLAF, force-integrated [%] | C_T vs OLAF, force-integrated [%] | cp vs CCBlade BEM [%] | C_T vs CCBlade BEM [%] | cp vs OpenFAST BEM (10.59 m/s / 7.56 rpm) [%] | C_T vs OpenFAST BEM (10.59 m/s / 7.56 rpm) [%] | cp vs WISDEM (published) [%] | C_T vs WISDEM (published) [%] |
|---|---|---|---|---|---|---|---|---|---|---|
| M3 snappy L2 (dt arm) | +1.0 | -7.0 | +6.0 | -5.2 | +9.3 | -2.8 | +11.4 | -4.0 | +16.2 | -0.1 |
| L2 Glauert, current library | +2.8 | -5.3 | +7.9 | -3.5 | +11.2 | -1.0 | +13.4 | -2.2 | +18.2 | +1.7 |
| L2 D&S continuation | +6.7 | -0.5 | +11.9 | +1.4 | +15.4 | +3.9 | +17.7 | +2.7 | +22.7 | +6.8 |
| L2 Glauert + Du-Selig RA | +1.7 | -6.2 | +6.7 | -4.5 | +10.1 | -2.0 | +12.2 | -3.2 | +17.0 | +0.7 |
| L2 ASM, Glauert | +8.1 | -5.0 | +13.4 | -3.2 | +17.0 | -0.7 | +19.3 | -1.9 | +24.4 | +2.1 |
| L2 ASM, D&S (pre-fix library) | +16.5 | +2.4 | +22.2 | +4.4 | +26.0 | +7.0 | +28.5 | +5.8 | +34.0 | +10.0 |
| ALM, D&S + Glauert root (20 rev) | +6.1 | -0.7 | +11.3 | +1.2 | +14.8 | +3.8 | +17.1 | +2.6 | +22.1 | +6.7 |
| ASM, D&S + Glauert root (20 rev) | +14.2 | +1.9 | +19.8 | +3.8 | +23.5 | +6.4 | +26.0 | +5.2 | +31.4 | +9.4 |
| L2 D&S nacelle off | +6.0 | -0.8 | +11.2 | +1.1 | +14.7 | +3.7 | +16.9 | +2.5 | +21.9 | +6.6 |
| L2 D&S nacelle on | +6.3 | -0.7 | +11.5 | +1.2 | +15.0 | +3.8 | +17.2 | +2.6 | +22.2 | +6.7 |
