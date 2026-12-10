"""Phase 3, continued: more PSRO iterations at three players.

The exploitability check of results/phase3_4p_1000 found that a fresh best response
exploits the final 3-player equilibrium of phase 3 by about 5 points, although the last
PSRO step had measured less than 1. This script continues the same PSRO run, with the
same settings and seeds, exactly as if phase 3 had asked for more iterations:

A. PSRO iterations 5 to --iterations (default 8), starting from results/phase3.
B. Analysis of the final meta-game, and an exploitability check of its equilibrium.
C. Evaluation at 3 players against the core presets, the held-out pool and the final
   equilibrium.

    python experiments/phase3_more.py            # full run (about an hour on 4 cores)
    python experiments/phase3_more.py --quick    # small smoke run
    python experiments/phase3_more.py --reuse    # keep finished stages in --out; resumes PSRO

Writes to --out (default results/phase3_more).
"""
from __future__ import annotations

import argparse
import copy
import os
import platform
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from monopoly_sim import (  # noqa: E402
    PARAM_NAMES, MetaGame, Params, Rules, analyse, build_metagame, evaluate,
    exploitability_check, holdout_pool, load_strategies, psro,
)
from monopoly_sim.psro import mixture_summary, solve  # noqa: E402
from monopoly_sim.runner import resolve_workers  # noqa: E402
from phase2 import CORE, git_commit, params_dict, pct  # noqa: E402
from phase3 import FULL as PHASE3, ev_summary, load_json, save_json  # noqa: E402
from phase3_4p import ev_table  # noqa: E402

FULL = dict(psro_iterations=8, psro_tune=PHASE3["psro_tune"], bootstrap=100, check_games=10000,
            eval_games=4500, holdout_size=30, alpha=50.0, population=50, replicator_starts=5)
QUICK = dict(psro_iterations=6, psro_tune=dict(generations=1, population=4, elite=2, games=6, init_std=0.15),
             bootstrap=5, check_games=16, eval_games=16, holdout_size=4, alpha=50.0, population=50,
             replicator_starts=2)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="results/phase3_more")
    ap.add_argument("--phase2", default="results/phase2")
    ap.add_argument("--phase3", default="results/phase3")
    ap.add_argument("--workers", type=int, default=0, help="processes (0 = one per CPU)")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--reuse", action="store_true")
    ap.add_argument("--iterations", type=int, help="PSRO iterations in all, phase 3 included (default 8)")
    args = ap.parse_args()
    cfg = copy.deepcopy(QUICK if args.quick else FULL)
    if args.iterations:
        cfg["psro_iterations"] = args.iterations
    workers = resolve_workers(args.workers)
    out = lambda name: os.path.join(args.out, name)  # noqa: E731
    have = lambda name: args.reuse and os.path.exists(out(name))  # noqa: E731
    log = lambda msg: print(msg, flush=True)  # noqa: E731
    os.makedirs(args.out, exist_ok=True)
    rules = Rules()
    p3 = load_json(os.path.join(args.phase3, "config.json"))
    seed = p3["seed"]
    p2_seed = p3["phase2_seed"]
    previous = load_json(out("config.json")).get("timings_seconds", {}) if have("config.json") else {}
    timings = dict(previous)

    # ------------------------------------------------------------------ A: more PSRO
    t0 = time.time()
    first_steps = load_json(os.path.join(args.phase3, "psro.json"))
    if have("psro.json"):
        steps = load_json(out("psro.json"))
        meta = MetaGame.load(out("psro_metagame.json.gz"))
        strategies = load_strategies(out("psro_metagame.json.gz"))
    else:
        steps = list(first_steps)
        meta = MetaGame.load(os.path.join(args.phase3, "psro_metagame.json.gz"))
        strategies = load_strategies(os.path.join(args.phase3, "psro_metagame.json.gz"))
        if args.quick:   # a small stand-in for the phase-3 meta-game
            meta = build_metagame(strategies, 3, 4, rules, seed=meta.seed, workers=workers)
    remaining = cfg["psro_iterations"] - len(steps)
    if remaining > 0:
        log(f"[A] PSRO iterations {len(steps) + 1}-{cfg['psro_iterations']} from {len(meta.names)} strategies")

        def on_step(strats, m, step):
            steps.append(step.to_dict())
            m.save(out("psro_metagame.json.gz"), strats, rules)
            save_json(out("psro.json"), steps)

        # Same seed as phase 3: iteration k always uses random.Random(f"psro-{seed + 10}-{k}").
        strategies, meta, _ = psro(strategies, meta, remaining, cfg["psro_tune"], rules,
                                   seed=seed + 10, workers=workers, bootstrap=cfg["bootstrap"],
                                   prefix="PSRO-", first_index=len(steps) + 1, log=log, on_step=on_step)
        timings["psro"] = previous.get("psro", 0.0) + time.time() - t0
    names = meta.names
    game = meta.game()
    x = solve(game)
    mix = {n: w for n, w in zip(names, x) if w > 0}
    psro_names = [s["response_name"] for s in steps]
    log(f"[A] final 3-player equilibrium: {mixture_summary(names, x)}")

    # ------------------------------------------------------------------ B: analysis and check
    if have("psro_analysis.json") and remaining <= 0:
        analysis = load_json(out("psro_analysis.json"))
    else:
        t0 = time.time()
        analysis = analyse(meta, cfg["alpha"], cfg["population"], cfg["bootstrap"],
                           cfg["replicator_starts"], seed=seed + 50).to_dict()
        save_json(out("psro_analysis.json"), analysis)
        timings["analysis"] = time.time() - t0
    if have("check.json"):
        check = load_json(out("check.json"))
    else:
        t0 = time.time()
        log(f"[B] exploitability check: response to {mixture_summary(names, x)}")
        result, ev = exploitability_check(strategies, mix, 3, cfg["psro_tune"], cfg["check_games"],
                                          rules, seed=seed + 51, workers=workers, log=log)
        check = {"mixture": mix, "response": params_dict(result.params), "tuning": result.to_dict(),
                 "evaluation": ev_summary(ev, max(mix, key=mix.get))}
        save_json(out("check.json"), check)
        timings["check"] = time.time() - t0

    # ------------------------------------------------------------------ C: evaluation
    candidates = {n: strategies[n] for n in names if n in CORE + ["Tuned"] + psro_names}
    candidates["Robust"] = Params(**load_json(os.path.join(args.phase3, "robust.json"))["params"])
    pools = [
        ("core", "Core presets", "Opponents drawn uniformly from " + ", ".join(CORE) + ".",
         {n: n for n in CORE}, None),
        ("holdout", "Held-out pool", f"The held-out pool of phase 2 ({cfg['holdout_size']} random "
         "parameter vectors and the random agent), never used for tuning.",
         holdout_pool(cfg["holdout_size"], seed=p2_seed + 2), None),
        ("equilibrium", "Final 3-player equilibrium", "Opponents drawn from " + mixture_summary(names, x) + ".",
         {n: strategies[n] for n in mix}, list(mix.values())),
    ]
    if have("evaluation.json"):
        evaluation = load_json(out("evaluation.json"))
    else:
        t0 = time.time()
        evaluation = {}
        for k, (key, _, _, pool, weights) in enumerate(pools):
            log(f"[C] evaluation against the {key} pool: {len(candidates)} candidates")
            ev = evaluate(candidates, pool, weights, 3, cfg["eval_games"], rules,
                          seed=seed + 13 + k, workers=workers)   # the games of phase 3
            evaluation[key] = ev_summary(ev, "Builder")
        save_json(out("evaluation.json"), evaluation)
        timings["evaluation"] = time.time() - t0

    save_json(out("config.json"), {
        "settings": cfg, "seed": seed, "psro_seed": seed + 10, "phase2_seed": p2_seed, "workers": workers,
        "rules": rules.__dict__, "git_commit": git_commit(), "python": platform.python_version(),
        "timings_seconds": timings})

    # ------------------------------------------------------------------ report
    L = ["# Phase 3, continued: PSRO iterations 5 and later at three players", "",
         "Same PSRO run as phase 3 (same settings and seeds), continued. Payoff = win share; a fair "
         "share is 33.3%. Intervals: 95% bootstrap over games.", "",
         "## A. PSRO", "",
         "| Iteration | Equilibrium before the step | Search started from | Response vs mixture (pts above fair) [95% CI] |",
         "|---|---|---|---|"]
    for s in steps:
        m = ", ".join(f"{n} {100 * w:.1f}%" for n, w in sorted(s["mixture"].items(), key=lambda t: -t[1]) if w >= 0.01)
        g, gci = s["response_gain"], s["response_gain_ci"]
        L.append(f"| {s['iteration']} | {m} | {s['start']} | {100 * g:+.1f} [{100 * gci[0]:+.1f}, {100 * gci[1]:+.1f}] |")
    L += ["", f"Final meta-game ({len(names)} strategies): equilibrium {mixture_summary(names, x)} "
          f"(regret {100 * game.regret(x):.2f} pts).", "",
          "| Strategy | Win % vs uniform mix [95% CI] | alpha-Rank mass [95% CI] | Ranked first | Regret if all play it |",
          "|---|---|---|---|---|"]
    for row in sorted(analysis["strategies"], key=lambda r: -r["alpharank"]):
        lo, hi = row["vs_uniform_ci"]
        rlo, rhi = row["alpharank_ci"]
        L.append(f"| {row['name']} | {pct(row['vs_uniform'])} [{pct(lo)}, {pct(hi)}] | {row['alpharank']:.3f} "
                 f"[{rlo:.3f}, {rhi:.3f}] | {pct(row['alpharank_top'])}% | {pct(row['pure_regret'])} pts |")
    new = [s for s in steps if s["iteration"] > len(first_steps)]
    L += ["", "Parameters of the new responses:", "",
          "| Parameter | " + " | ".join(s["response_name"] for s in new) + " |",
          "|---" * (len(new) + 1) + "|"]
    for p in PARAM_NAMES:
        L.append(f"| {p} | " + " | ".join(f"{s['response'][p]:.3g}" for s in new) + " |")

    r = check["evaluation"]["candidates"]["Response"]
    L += ["", "## B. Exploitability check", "",
          f"A fresh best response to the final equilibrium plays {cfg['check_games']} games against it, as do "
          "the equilibrium strategies (same games).", "",
          f"Response: {pct(r['win_rate'])}% [{pct(r['ci'][0])}, {pct(r['ci'][1])}], "
          f"{100 * (r['win_rate'] - 1 / 3):+.1f} pts above the fair share; "
          f"{100 * r['diff']:+.1f} [{100 * r['diff_ci'][0]:+.1f}, {100 * r['diff_ci'][1]:+.1f}] pts against "
          f"{check['evaluation']['baseline']} (p = {r['p_holm']:.2g}).", ""]
    L += ev_table(check["evaluation"], "Check", "", 1 / 3)
    L += ["## C. Evaluation", "",
          f"Every candidate plays the same {cfg['eval_games']} games per pool; differences against Builder use "
          "a paired test with Holm correction.", ""]
    for key, title, text, _, _ in pools:
        L += ev_table(evaluation[key], title, text, 1 / 3)
    L += ["Run time (s): " + ", ".join(f"{k} {v:.0f}" for k, v in timings.items()) + f" on {workers} processes.", ""]
    with open(out("report.md"), "w") as f:
        f.write("\n".join(L))
    log(f"report written to {out('report.md')}")


if __name__ == "__main__":
    main()
