**Power coefficient contribution per r/R band (integral of 3 Ft r dr x Omega / (0.5 rho A V^3)); OLAF uses its AeroDyn node forces rotated into the rotor plane, trapezoid rule**

| run | integrated cp | band 0-0.3 | band 0.3-0.5 | band 0.5-0.7 | band 0.7-0.9 | band 0.9-1 |
|---|---|---|---|---|---|---|
| ALM, D&S + Glauert root (20 rev) | 0.5614 | 0.0404 | 0.0956 | 0.1426 | 0.1954 | 0.0875 |
| ASM, D&S + Glauert root (20 rev) | 0.6043 | 0.0398 | 0.0985 | 0.1550 | 0.2183 | 0.0927 |
| M3 snappy L2 (dt arm) | 0.5345 | 0.0325 | 0.0950 | 0.1423 | 0.1940 | 0.0707 |
| L2 ASM, Glauert | 0.5723 | 0.0323 | 0.0977 | 0.1545 | 0.2142 | 0.0735 |
| OLAF (force-integrated) | 0.5063 | 0.0401 | 0.0954 | 0.1383 | 0.1652 | 0.0673 |
