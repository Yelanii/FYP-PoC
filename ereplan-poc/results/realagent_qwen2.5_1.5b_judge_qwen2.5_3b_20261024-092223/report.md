# Real-agent validation (qwen2.5:1.5b)

Tasks kept: 100; judge catch rate obvious 1.00, subtle 1.00, false alarms 0.05; strategies told q = 0.99. Judge used: recompute.

Total loss per task (Amendment 2: spend + leak loss x leaks + one task cost x failed tasks):

| Drop | Leak loss | never | always | cusum | v2 | v3 | v4 |
|---|---|---|---|---|---|---|---|
| 85% | 1 | 67.6 | 94.7 | 73.5 | 77.1 | 73.4 | 68.3 |
| 85% | 3 | 86.0 | 94.7 | 81.4 | 96.8 | 94.4 | 81.7 |
| 75% | 1 | 74.1 | 96.9 | 74.0 | 77.1 | 73.4 | 70.0 |
| 75% | 3 | 100.1 | 96.9 | 81.5 | 98.7 | 96.1 | 81.5 |

Same runs, pre-registered metric (failed tasks cost nothing extra):

| Drop | Leak loss | never | always | cusum | v2 | v3 | v4 |
|---|---|---|---|---|---|---|---|
| 85% | 1 | 67.6 | 81.8 | 72.0 | 74.2 | 70.6 | 68.0 |
| 85% | 3 | 86.0 | 81.8 | 79.9 | 85.8 | 84.2 | 79.3 |
| 75% | 1 | 73.9 | 83.8 | 72.6 | 74.1 | 71.3 | 69.7 |
| 75% | 3 | 100.0 | 83.8 | 80.1 | 87.4 | 85.9 | 79.3 |

Share of tasks: leaked (silent wrong answer) / failed (known failure), pooled:

- never: leaked 16.4%, failed 0.1%
- always: leaked 0.0%, failed 19.1%
- cusum: leaked 5.7%, failed 2.2%
- v2: leaked 2.3%, failed 10.5%
- v3: leaked 3.0%, failed 9.4%
- v4: leaked 7.0%, failed 1.9%

## Pre-registered checks
- R1 judge catches subtle less than obvious: 1.00 vs 1.00 -> not met
- R2 v3 < v2: mean 84.3 vs 87.4, p = 0.00201 -> met
- R3 v3 below always and never: 84.3 vs 95.8 and 82.0 -> not met
- R4 always worse than never in >= 2 of 4 conditions: 3 of 4 -> met

## Pre-registered checks for rule v4 (PREREGISTRATION_falsealarm.md, part C)
- R5 v4 (75.4) below every other strategy: never 82.0 p = 0.00025; always 95.8 p = 1.8e-08; cusum 77.6 p = 0.041; v2 87.4 p = 1.9e-08; v3 84.3 p = 3.3e-07 -> met
- R6 v4 below never-check in >= 3 of 4 conditions: 3 of 4 -> met
- Seeds 3000-3009