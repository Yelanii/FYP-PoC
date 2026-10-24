"""Runs one strategy through one simulated run and computes the Table 3.14 metrics."""
import math
import numpy as np

from .config import Setting
from .env import Environment, _rng
from .strategies import REGISTRY, switch_line
from . import selfcal, fa_rule, litbaselines  # noqa: F401  (registers v3, v4, v4_pi and the B9-B11 baselines)


def true_line(s: Setting, env: Environment, cur: int, u: int, t: int, switch_cost: float) -> float:
    p = {j: float(env.p[j, t]) for j in range(len(s.tools))}
    return switch_line(s, cur, u, p, switch_cost)[0]


def run(strategy_name: str, params: dict, s: Setting, scenario: str, seed: int,
        record: bool = False) -> dict:
    env = Environment(s, scenario, seed)
    params = dict(params)
    horizon_mode = params.pop("horizon_mode", "task")
    session_cap = params.pop("session_cap", 50)
    cls = REGISTRY[strategy_name]
    # variants of one rule can share its random stream (rng_name), so their comparison is fully paired
    strat = cls(s, _rng("strategy", getattr(cls, "rng_name", strategy_name), seed), **params)
    strat.horizon_mode, strat.session_cap = horizon_mode, session_cap
    S, T = s.steps_per_task, env.T

    spend = 0.0
    successes = leaks = unrecovered = checks = switches = false_switches = crossing_checks = false_alarms = 0
    fa_failed = rechecks = paid_switches = 0               # added 24 Oct 2026 (part E)
    reverify_k = int(getattr(strat, "reverify_k", 0))
    tool_at = np.full(T, -1)
    trace = [] if record else None
    t = 0
    for task in range(s.n_tasks):
        ctx = {"env": env, "t": t, "u": S, "cur": None, "left_in_run": T - t}
        prev = int(tool_at[t - 1]) if t > 0 else None
        cur = strat.start_task(ctx)
        if prev is not None and cur != prev:          # planner moved away between tasks
            switches += 1
            if env.p[prev, t] >= true_line(s, env, prev, S, t, 0.0):
                false_switches += 1
        leaked = failed = False
        for step in range(S):
            t = task * S + step
            u = S - step
            ctx = {"env": env, "t": t, "u": u, "cur": cur, "left_in_run": T - t}
            action = strat.decide(ctx, allow_switch=True)
            if action == "switch":
                if env.p[cur, t] >= true_line(s, env, cur, u, t, s.switch_cost):
                    false_switches += 1
                if record:
                    trace.append(dict(t=t, tool=cur, action="switch", true_p=float(env.p[cur, t]), **ctx["trace"]))
                new = strat.switch_to(ctx)
                spend += s.switch_cost
                switches += 1
                paid_switches += 1
                cur = new
                ctx = {"env": env, "t": t, "u": u, "cur": cur, "left_in_run": T - t}
                action = strat.decide(ctx, allow_switch=False)
            checked = action == "call_and_check"
            tr = ctx.get("trace", {})
            if checked:
                if tr.get("low", 0) <= tr.get("line", -1) <= tr.get("high", 0):
                    crossing_checks += 1
            if record:
                trace.append(dict(t=t, tool=cur, action=action, true_p=float(env.p[cur, t]), **tr))
            tool_at[t] = cur
            step_ok = False
            step_fa = False
            for attempt in range(s.r_max + 1):
                spend += s.eff_price(cur) + (s.check_price if checked else 0.0)
                checks += int(checked)
                outcome = env.call(cur, t, attempt, checked)
                truly_correct = outcome == "false_alarm"
                if outcome == "false_alarm":
                    false_alarms += 1
                    step_fa = True
                    outcome = "caught"                  # the agent sees the same thing as a real catch
                if outcome == "caught" and reverify_k > 0:
                    # re-verification of the same output (strategies modelled on VRR-Stop): re-ask the checker,
                    # then accept or reject the output from the votes
                    votes, prev = [True], True
                    for j in range(1, reverify_k + 1):
                        if not strat.wants_recheck(cur, votes):
                            break
                        spend += s.check_price
                        checks += 1
                        rechecks += 1
                        prev = env.recheck(cur, t, attempt, j, prev, truly_correct)
                        votes.append(prev)
                    if strat.accept(cur, votes):
                        outcome = "ok" if truly_correct else "leak"
                        strat.observe(cur, checked, False, kind="none")
                        if outcome == "ok":
                            step_ok = True
                            break
                        leaked = True                   # a wrong output accepted after re-verification
                        step_ok = True
                        break
                strat.observe(cur, checked, outcome in ("loud", "caught"), kind=outcome)
                if outcome == "ok":
                    step_ok = True
                    break
                if outcome == "leak":                   # silent failure passed unchecked
                    leaked = True
                    step_ok = True                      # the agent believes the step succeeded
                    break
            if not step_ok:                             # retries exhausted on detected failures
                failed = True
                fa_failed += int(step_fa)               # a false alarm took part in this failure
                tool_at[t + 1:(task + 1) * S] = cur
                break
        t = (task + 1) * S
        if leaked:
            leaks += 1
        elif failed:
            unrecovered += 1
        else:
            successes += 1

    # switch delay (S1, S2): calls from the true rate crossing the line to leaving the primary tool
    delay = math.nan
    a = 0
    lines = np.array([true_line(s, env, a, S, tt, s.switch_cost) for tt in range(T)])
    below = np.where(env.p[a] < lines)[0]
    if len(below) and below[0] > 0 and tool_at[below[0] - 1] == a:
        t_cross = below[0]
        left = np.where((np.arange(T) >= t_cross) & (tool_at != a))[0]
        delay = float((left[0] if len(left) else T) - t_cross)

    n = s.n_tasks
    out = dict(
        strategy=strategy_name, scenario=scenario, seed=seed,
        q=s.q_true, check_frac=s.check_frac,
        spend=spend, successes=successes, leaks=leaks, unrecovered=unrecovered,
        cost_per_success=spend / successes if successes else math.inf,
        total_loss_per_task=(spend + s.leak_loss * leaks) / n,
        # also charges one task cost for a task that ends in a KNOWN failure (it has to be redone)
        total_loss_fail=(spend + s.leak_loss * leaks + s.task_cost * unrecovered) / n,
        fail_rate=unrecovered / n, false_alarms_per_task=false_alarms / n,
        checks_per_task=checks / n, switches=switches,
        false_switches_per_1000=1000.0 * false_switches / n,
        leak_rate=leaks / n, switch_delay=delay,
        crossing_share=(crossing_checks / checks) if checks else math.nan,
        # part E (24 Oct 2026): cost split and false-alarm effects
        fa_failed_rate=fa_failed / n, rechecks_per_task=rechecks / n,
        switch_spend_per_task=s.switch_cost * paid_switches / n,
        tool_check_spend_per_task=(spend - s.switch_cost * paid_switches) / n,
        leak_cost_per_task=s.leak_loss * leaks / n, fail_cost_per_task=s.task_cost * unrecovered / n,
    )
    if record:
        out["trace"] = trace
    return out
