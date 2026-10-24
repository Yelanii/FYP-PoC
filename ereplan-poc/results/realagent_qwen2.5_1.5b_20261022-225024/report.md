# Real-agent validation (qwen2.5:1.5b)

Tasks kept: 100; judge catch rate obvious 0.98, subtle 1.00, false alarms 0.14; strategies told q = 0.98. Judge used: recompute.

Total loss per task (Amendment 2: spend + leak loss x leaks + one task cost x failed tasks):

| Drop | Leak loss | never | always | cusum | v2 | v3 |
|---|---|---|---|---|---|---|
| 85% | 1 | 68.1 | 104.6 | 75.6 | 76.6 | 73.9 |
| 85% | 3 | 88.4 | 104.8 | 85.1 | 107.4 | 101.2 |
| 75% | 1 | 74.6 | 107.5 | 76.1 | 77.3 | 74.7 |
| 75% | 3 | 103.6 | 107.8 | 85.4 | 107.9 | 102.0 |

Same runs, pre-registered metric (failed tasks cost nothing extra):

| Drop | Leak loss | never | always | cusum | v2 | v3 |
|---|---|---|---|---|---|---|
| 85% | 1 | 68.1 | 85.6 | 73.6 | 74.0 | 71.6 |
| 85% | 3 | 88.4 | 85.9 | 83.1 | 89.3 | 88.1 |
| 75% | 1 | 74.5 | 88.0 | 73.9 | 74.7 | 72.3 |
| 75% | 3 | 103.5 | 88.2 | 83.2 | 89.6 | 88.8 |

Share of tasks: leaked (silent wrong answer) / failed (known failure), pooled:

- never: leaked 18.2%, failed 0.1%
- always: leaked 0.2%, failed 28.5%
- cusum: leaked 6.9%, failed 3.1%
- v2: leaked 3.6%, failed 15.4%
- v3: leaked 5.1%, failed 11.4%

## Pre-registered checks
- R1 judge catches subtle less than obvious: 1.00 vs 0.98 -> not met
- R2 v3 < v2: mean 88.0 vs 92.3, p = 1.34e-05 -> met
- R3 v3 below always and never: 88.0 vs 106.2 and 83.7 -> not met
- R4 always worse than never in >= 2 of 4 conditions: 4 of 4 -> met