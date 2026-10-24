# e-Replan pilot (proof of concept)

The pilot from Section 3.3.5.10 of the proposal *Check What Matters*. It is a CPU-only Python
simulation: no LLM, no API keys, and every price is a simulated number.

## Run it (about 10 minutes in total)

```bash
pip install numpy scipy matplotlib pytest      # Python 3.11+ (tested on 3.13)
python -m pytest -q                            # 20 tests (worked examples, optimum formula, false alarms, persistence)
python -m ereplan.pilot --quick                # 1-minute smoke run
python -m ereplan.pilot                        # the real pilot: tune on seeds 50-59, judge on 0-19
python -m ereplan.demo --params results/<pilot folder>/manifest.json
```

More experiments (added 21 October):
```bash
python -m ereplan.checkmap                      # check-worth map, 126 conditions (about 3 min)
python -m ereplan.confirm leak                  # confirmatory test: rule v2 vs CUSUM, seeds 300-319
python -m ereplan.confirm always                # confirmatory test: rule v2 vs always-check, seeds 400-419
python -m ereplan.gap                           # distance to the perfect-knowledge optimum (about 10 min)
python -I tools/costbench_routes.py <CostBench clone>   # build data/processed/costbench_routes.json
python -m ereplan.costbench_exp                 # evaluation on real CostBench tasks (about 1 min)
python -m ereplan.confirm_selfcal               # false reassurance + self-calibrating rule v3, seeds 900-919
python -m ereplan.realagent ...                 # REAL AI agent test on your laptop: see RUN_REAL_AGENT.md
python -m ereplan.falsealarm_exp map            # check-worth map WITH checker false alarms (added 22 Oct)
python -m ereplan.falsealarm_exp confirm        # confirmatory test of rule v4 (false-alarm aware), seeds 1200-1219
python -m ereplan.showcase                      # FIVE-MINUTE DEMO for the supervisor (see DEMO_SCRIPT.md)
python -m ereplan.persistence_exp dev           # part E: tune the 3 literature baselines on dev seeds 1500-1505 (under 1 min)
python -m ereplan.persistence_exp confirm       # part E: persistence + literature baselines, seeds 1400-1419 (about 1 hour)
python -m ereplan.realagent persist --seeds 10 --seed-start 4000   # part E3: v4 vs v4_ind with the REAL checkers (Ollama; see RUN_PART_E3.md)
EREPLAN_REPLAY=1 python -m ereplan.realagent run --model qwen2.5:1.5b   # replay a real-agent run from the saved LLM answers, no Ollama needed
```
Each test's plan was written before it ran: see the `PREREGISTRATION_*.md` files.

Each pilot run writes a folder in `results/` containing:
- `pilot_report.md`: the go/no-go decision and every table;
- `runs.csv`: one row per strategy, setting, scenario and seed;
- `manifest.json`: seeds, settings hash, tuned parameters, Python version and CPU time;
- `cost_per_success.png`: a box plot comparing the strategies.

The demo prints the rule's decision messages and saves the plot of the range against the switch line.

## What each file does (read them in this order)

| File | What it is | Proposal section |
|---|---|---|
| `ereplan/config.py` | The three tools, their simulated prices, and the pilot grid (q in {0.5, 0.8}, check price 15% or 30%) | Table 3.16 |
| `ereplan/env.py` | The hidden success rates for S1–S3, and every random outcome drawn in advance so that all strategies face the same luck ("common random numbers") | 3.3.5.9, Table 3.12 |
| `ereplan/estimator.py` | The check-corrected success-rate range: a grid posterior over the last W calls, where a failure is seen with probability (1 − p)·d | 3.3.5.5 "Range", 2.4.5 |
| `ereplan/strategies.py` | The switch line, the protection value, the decision value, the three-zone rule, and baselines B1–B4, B6 and B8 | 3.3.5.4–3.3.5.5 |
| `ereplan/runner.py` | Runs one strategy for 120 tasks of 5 calls and computes the Table 3.14 metrics | 3.3.5.9 |
| `ereplan/pilot.py` | Tuning (at most 8 configurations per strategy), judging, paired Wilcoxon tests and the three GO criteria | Table 3.16 |
| `ereplan/demo.py` | The working demonstration | 3.3.5.10 |
| `tests/test_core.py` | The 60/77 switch-line example, the 18%-vs-82% bias example, decision value = 0 far from the line, and reproducibility | 2.4.5, 3.3.5.5 |

## How one call works (follow `runner.py`)

1. The rule computes the **switch line**. This is the success rate below which moving to the
   cheapest alternative tool is cheaper for the rest of the plan:
   `u·c / (R_alt + c_switch)`. For example, with 5 calls left, price 20 and an alternative
   costing 24 at 95% success, the line is 100 / (126.3 + 5), about 76%.
2. It reads the tool's **95% range** from the estimator.
   - If the whole range is below the line, it switches.
   - If the range crosses the line, it checks when the **protection value** plus the
     **decision value** is at least the check price.
   - If the range is above the line, it checks only when the protection value alone pays for
     the check.
   - In every zone it also checks at random, with probability ε.
3. The environment decides the outcome:
   - success;
   - a loud failure, which is seen for free and retried;
   - a silent failure caught by a check, which is retried;
   - a **leak**, a silent failure that went unchecked, so the task fails.
4. The estimator is updated with whether a failure was *seen*, corrected for the checks that miss
   failures.

## Design choices made while building (not stated in the proposal)

These need your sign-off and a line in the decision log.

- **Planner keeps its tool across tasks.** It picks the cheapest tool once and moves only when the
  switch rule says so. Re-planning at every task made the agent ping-pong between tools.
- **Prior for tools with no data.** Each tool starts from its advertised rate (95%), worth 20 calls.
  This weight fades to zero as the window fills, so a full window uses the uniform prior the
  proposal specifies. Without it, an unused alternative looks 50% reliable and the agent never
  switches.
  - The first pilot run used a prior that did *not* fade. This kept pulling estimates up after a
    real drop. That run is kept in `results/superseded/` for transparency.
- **One capability per task.** All 5 calls in a task use interchangeable tools, so R_rest = 0.
  CostBench tasks are not loaded yet; this is the proposal's "own CostBench-style tasks" fallback.
- **Latency weight λ = 0** in the pilot, so cost is price only.
- **Exploratory variants.** `Rule_session` and `Rule_leakaware` were added *after* seeing the first
  results. They appear in the report but are not part of the go/no-go decision.
