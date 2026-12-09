"""Phase-3 experiments.

A. PSRO: iterated best responses to the equilibrium of the meta-game, starting from
   the phase-2 meta-game (3 players, standard rules).
B. Robust best response: the phase-2 tuning setup, but against the core presets
   mixed with a training pool of random strategies.
C. Evaluation of all tuned strategies and presets on new games against three pools:
   the core presets, the held-out pool of phase 2, and the final PSRO equilibrium.
D. Robustness of the conclusions: meta-games of the main strategies with 4 players,
   without trading, and ending at the first bankruptcy (3-player standard as reference).

    python experiments/phase3.py            # full run (about 75 minutes on 4 cores)
    python experiments/phase3.py --quick    # small smoke run
    python experiments/phase3.py --reuse    # keep finished stages in --out; resumes PSRO

Needs results/phase2 (meta-game, tuned parameters, config). Writes to --out
(default results/phase3).
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from monopoly_sim import (  # noqa: E402
    PARAM_NAMES, PRESETS, MetaGame, Rules, TuneResult, analyse, build_metagame,
    evaluate, holdout_pool, load_strategies, psro, tune,
)
from monopoly_sim.psro import mixture_summary, solve  # noqa: E402
from monopoly_sim.runner import resolve_workers  # noqa: E402
from phase2 import BASELINES, CORE, git_commit, params_dict, pct  # noqa: E402

ROBUSTNESS = [  # key, players, rule changes, games per profile (full run)
    ("3p", 3, {}, 600),
    ("3p-no-trading", 3, {"trading": False}, 600),
    ("3p-first-bankruptcy", 3, {"end_on_first_bankruptcy": True}, 600),
    ("4p", 4, {}, 400),
]
LABELS = {"3p": "3 players", "3p-no-trading": "3 players, no trading",
          "3p-first-bankruptcy": "3 players, ends at first bankruptcy", "4p": "4 players"}

FULL = dict(base_games=900, psro_iterations=4,
            psro_tune=dict(generations=15, population=24, elite=6, games=400, init_std=0.15),
            bootstrap=100, robust_tune=dict(generations=30, population=24, elite=6, games=300),
            robust_pool=30, eval_games=4500, holdout_size=30,
            robustness_games={k: g for k, _, _, g in ROBUSTNESS},
            alpha=50.0, population=50, replicator_starts=5)
QUICK = dict(base_games=6, psro_iterations=2,
             psro_tune=dict(generations=1, population=4, elite=2, games=6, init_std=0.15),
             bootstrap=5, robust_tune=dict(generations=1, population=4, elite=2, games=6),
             robust_pool=4, eval_games=12, holdout_size=4,
             robustness_games={k: (4 if n == 4 else 6) for k, n, _, _ in ROBUSTNESS},
             alpha=50.0, population=50, replicator_starts=2)


def save_json(path: str, data) -> None:
    with open(path, "w") as f:
        json.dump(data, f, indent=1)


def load_json(path: str):
    with open(path) as f:
        return json.load(f)


def ev_summary(ev, baseline: str) -> dict:
    cmp = ev.versus(baseline)
    out = {}
    for n in ev.names:
        lo, hi = ev.interval(n)
        row = {"win_rate": ev.win_rate(n), "ci": [lo, hi]}
        if n in cmp:
            c, p = cmp[n]
            row.update({"diff": c.diff, "diff_ci": [c.low, c.high], "p_holm": p})
        out[n] = row
    return {"games": ev.games, "baseline": baseline, "candidates": out}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="results/phase3")
    ap.add_argument("--phase2", default="results/phase2")
    ap.add_argument("--workers", type=int, default=0, help="processes (0 = one per CPU)")
    ap.add_argument("--seed", type=int, default=3030)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--reuse", action="store_true")
    args = ap.parse_args()
    cfg = QUICK if args.quick else FULL
    workers = resolve_workers(args.workers)
    out = lambda name: os.path.join(args.out, name)  # noqa: E731
    have = lambda name: args.reuse and os.path.exists(out(name))  # noqa: E731
    log = lambda msg: print(msg, flush=True)  # noqa: E731
    os.makedirs(args.out, exist_ok=True)
    rules = Rules()
    previous = load_json(out("config.json")).get("timings_seconds", {}) if have("config.json") else {}
    timings = dict(previous)

    p2_config = load_json(os.path.join(args.phase2, "config.json"))
    p2_seed = p2_config["seed"]
    tuned = TuneResult.from_dict(load_json(os.path.join(args.phase2, "tuning.json"))).params

    # ------------------------------------------------------------------ A: PSRO
    t0 = time.time()
    if have("psro.json"):
        steps = load_json(out("psro.json"))
        meta = MetaGame.load(out("psro_metagame.json.gz"))
        strategies = load_strategies(out("psro_metagame.json.gz"))
    else:
        steps = []
        if args.quick:
            strategies = {n: PRESETS.get(n, n) for n in CORE + BASELINES}
            meta = build_metagame(strategies, 3, cfg["base_games"], rules, seed=p2_seed, workers=workers)
        else:
            path = os.path.join(args.phase2, "metagame.json.gz")
            meta = MetaGame.load(path)
            strategies = load_strategies(path)
            if meta.seed is None:
                meta.seed = p2_seed
    remaining = cfg["psro_iterations"] - len(steps)
    if remaining > 0:
        log(f"[A] PSRO: {remaining} iteration(s) from {len(meta.names)} strategies")

        def on_step(strats, m, step):
            steps.append(step.to_dict())
            m.save(out("psro_metagame.json.gz"), strats, rules)
            save_json(out("psro.json"), steps)

        strategies, meta, _ = psro(strategies, meta, remaining, cfg["psro_tune"], rules,
                                   seed=args.seed + 10, workers=workers, bootstrap=cfg["bootstrap"],
                                   first_index=len(steps) + 1, log=log, on_step=on_step)
        timings["psro"] = previous.get("psro", 0.0) + time.time() - t0
    names = meta.names
    final_game = meta.game()
    x_final = solve(final_game)
    if have("psro_analysis.json") and remaining <= 0:
        final_analysis = load_json(out("psro_analysis.json"))
    else:
        final_analysis = analyse(meta, cfg["alpha"], cfg["population"], cfg["bootstrap"],
                                 cfg["replicator_starts"], seed=args.seed).to_dict()
        save_json(out("psro_analysis.json"), final_analysis)
    psro_names = [s["response_name"] for s in steps]
    last_psro = psro_names[-1]
    log(f"[A] done; final equilibrium: {mixture_summary(names, x_final)}")

    # ------------------------------------------------------------------ B: robust response
    t0 = time.time()
    if have("robust.json"):
        robust = TuneResult.from_dict(load_json(out("robust.json")))
    else:
        train_random = holdout_pool(cfg["robust_pool"], seed=args.seed + 12, prefix="T")
        pool = {**{n: n for n in CORE}, **train_random}
        weights = [0.5 / len(CORE)] * len(CORE) + [0.5 / len(train_random)] * len(train_random)
        log(f"[B] robust tuning: core presets (50%) and {len(train_random)} random strategies (50%)")
        robust = tune(pool, weights, 3, rules=rules, seed=args.seed + 11, workers=workers, log=log,
                      **cfg["robust_tune"])
        save_json(out("robust.json"), robust.to_dict())
        timings["robust"] = time.time() - t0

    # ------------------------------------------------------------------ C: evaluation
    t0 = time.time()
    candidates = {**{n: n for n in CORE}, "Tuned": tuned, "Robust": robust.params,
                  **{n: strategies[n] for n in psro_names}}
    eq_pool = {n: strategies[n] for n, w in zip(names, x_final) if w > 0}
    eq_weights = [w for w in x_final if w > 0]
    pools = [
        ("core", "Core presets", "Opponents drawn uniformly from " + ", ".join(CORE) + ".",
         {n: n for n in CORE}, None),
        ("holdout", "Held-out pool", f"The held-out pool of phase 2: {cfg['holdout_size']} random "
         "parameter vectors and the random agent, never used for tuning.",
         holdout_pool(cfg["holdout_size"], seed=p2_seed + 2), None),
        ("equilibrium", "Final PSRO equilibrium",
         "Opponents drawn from the final equilibrium mixture: " + mixture_summary(names, x_final) + ".",
         eq_pool, eq_weights),
    ]
    if have("evaluation.json"):
        evaluation = load_json(out("evaluation.json"))
    else:
        evaluation = {}
        for k, (key, _, _, pool, weights) in enumerate(pools):
            log(f"[C] evaluation against the {key} pool: {len(candidates)} candidates x {cfg['eval_games']} games")
            ev = evaluate(candidates, pool, weights, 3, cfg["eval_games"], rules,
                          seed=args.seed + 13 + k, workers=workers)
            evaluation[key] = ev_summary(ev, "Builder")
        save_json(out("evaluation.json"), evaluation)
        timings["evaluation"] = time.time() - t0

    # ------------------------------------------------------------------ D: robustness
    main_set = {**{n: n for n in CORE}, "Tuned": tuned, "Robust": robust.params,
                last_psro: strategies[last_psro]}
    robustness = {}
    for k, (key, n_players, changes, _) in enumerate(ROBUSTNESS):
        fname = f"robustness_{key}.json"
        if have(fname):
            robustness[key] = load_json(out(fname))
            continue
        t0 = time.time()
        games = cfg["robustness_games"][key]
        r = rules.replace(**changes)
        log(f"[D] {LABELS[key]}: {len(main_set)} strategies, {games} games per profile")
        m = build_metagame(main_set, n_players, games, r, seed=args.seed + 20 + k, workers=workers)
        m.save(out(f"metagame_{key}.json.gz"), main_set, r)
        a = analyse(m, cfg["alpha"], cfg["population"], cfg["bootstrap"], cfg["replicator_starts"],
                    seed=args.seed + 20 + k)
        x = solve(m.game())
        robustness[key] = {"players": n_players, "rules": changes, "games": games, "names": m.names,
                           "equilibrium": dict(zip(m.names, x)), "equilibrium_regret": m.game().regret(x),
                           "analysis": a.to_dict()}
        save_json(out(fname), robustness[key])
        timings[f"robustness_{key}"] = time.time() - t0

    save_json(out("config.json"), {
        "settings": cfg, "seed": args.seed, "phase2_seed": p2_seed, "workers": workers,
        "rules": rules.__dict__, "robustness": ROBUSTNESS, "git_commit": git_commit(),
        "python": platform.python_version(), "timings_seconds": timings})

    # ------------------------------------------------------------------ report
    L = ["# Phase 3 results", "",
         "Payoff = win share. Standard rules unless stated. Settings and seeds in `config.json`.", "",
         "## A. PSRO: best responses to the equilibrium", "",
         f"Start: the phase-2 meta-game ({len(names) - len(steps)} "
         f"strategies, {meta.games_per_profile} games per profile). Each iteration solves the meta-game "
         f"(replicator dynamics from the uniform mixture), tunes a response against opponents drawn from "
         f"that mixture ({cfg['psro_tune']['generations']} generations of {cfg['psro_tune']['population']} "
         f"candidates, {cfg['psro_tune']['games']} games each), starting from the strategy that does best "
         f"against it, and adds the response. Intervals: 95% bootstrap over games.", "",
         "| Iteration | Equilibrium before the step | Search started from | Response vs mixture (pts above fair) [95% CI] | Response − start strategy (pts) [95% CI] | Exploitability found (pts) |",
         "|---|---|---|---|---|---|"]
    for s in steps:
        mix = ", ".join(f"{n} {100 * w:.1f}%" for n, w in sorted(s["mixture"].items(), key=lambda t: -t[1])
                        if w >= 0.01)
        g, gci = s["response_gain"], s["response_gain_ci"]
        d, dci = s["improvement"], s["improvement_ci"]
        L.append(f"| {s['iteration']} | {mix} | {s['start']} | {100 * g:+.1f} [{100 * gci[0]:+.1f}, "
                 f"{100 * gci[1]:+.1f}] | {100 * d:+.1f} [{100 * dci[0]:+.1f}, {100 * dci[1]:+.1f}] "
                 f"| {100 * s['exploitability']:.1f} |")
    L += ["", f"Final meta-game ({len(names)} strategies): equilibrium {mixture_summary(names, x_final)} "
          f"(regret {100 * final_game.regret(x_final):.2f} pts).", "",
          "| Strategy | Win % vs uniform mix [95% CI] | alpha-Rank mass [95% CI] | Ranked first | Regret if all play it |",
          "|---|---|---|---|---|"]
    for row in sorted(final_analysis["strategies"], key=lambda r: -r["alpharank"]):
        lo, hi = row["vs_uniform_ci"]
        rlo, rhi = row["alpharank_ci"]
        L.append(f"| {row['name']} | {pct(row['vs_uniform'])} [{pct(lo)}, {pct(hi)}] | {row['alpharank']:.3f} "
                 f"[{rlo:.3f}, {rhi:.3f}] | {pct(row['alpharank_top'])}% | {pct(row['pure_regret'])} pts |")
    L += ["", "Parameters of the responses (Builder for reference):", "",
          "| Parameter | Builder | " + " | ".join(psro_names) + " |", "|---" * (len(psro_names) + 2) + "|"]
    bp = params_dict(PRESETS["Builder"])
    for p in PARAM_NAMES:
        L.append(f"| {p} | {bp[p]:g} | " + " | ".join(f"{s['response'][p]:.3g}" for s in steps) + " |")

    L += ["", "## B. Robust best response", "",
          "Same search as the phase-2 `Tuned` strategy (start at the centre of the parameter box, "
          f"{cfg['robust_tune']['generations']} generations), but opponents are drawn half from the core "
          f"presets and half from {cfg['robust_pool']} random strategies plus the random agent (a training "
          "pool, different from the held-out pool).", "",
          "| Parameter | Tuned (phase 2) | Robust | Builder |", "|---|---|---|---|"]
    tp, rp = params_dict(tuned), params_dict(robust.params)
    for p in PARAM_NAMES:
        L.append(f"| {p} | {tp[p]:g} | {rp[p]:g} | {bp[p]:g} |")

    L += ["", "## C. Evaluation on new games", "",
          f"Every candidate plays the same {cfg['eval_games']} games per pool (same seeds, seats and "
          "opponents); differences against Builder, the best hand-designed strategy, use a paired test "
          "with Holm correction. A fair share is 33.3%.", ""]
    for key, title, text, _, _ in pools:
        e = evaluation[key]
        L += [f"### {title}", "", text, "",
              "| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |",
              "|---|---|---|---|"]
        for n, row in sorted(e["candidates"].items(), key=lambda t: -t[1]["win_rate"]):
            lo, hi = row["ci"]
            if "diff" in row:
                extra = (f"{100 * row['diff']:+.1f} [{100 * row['diff_ci'][0]:+.1f}, "
                         f"{100 * row['diff_ci'][1]:+.1f}] | {row['p_holm']:.2g}")
            else:
                extra = "– | –"
            L.append(f"| {n} | {pct(row['win_rate'])} [{pct(lo)}, {pct(hi)}] | {extra} |")
        L.append("")

    keys = [k for k, _, _, _ in ROBUSTNESS]
    set_names = robustness[keys[0]]["names"]
    L += ["## D. Robustness of the conclusions", "",
          f"Meta-games of the same {len(set_names)} strategies (tuned for 3 players and standard rules, "
          "not re-tuned) under other settings. Games per profile: "
          + ", ".join(f"{LABELS[k]} {robustness[k]['games']}" for k in keys)
          + f". alpha-Rank with alpha = {cfg['alpha']:g}, population {cfg['population']}.", "",
          "alpha-Rank mass:", "",
          "| Strategy | " + " | ".join(LABELS[k] for k in keys) + " |", "|---" * (len(keys) + 1) + "|"]
    by_name = {k: {r["name"]: r for r in robustness[k]["analysis"]["strategies"]} for k in keys}
    order = sorted(set_names, key=lambda n: -by_name[keys[0]][n]["alpharank"])
    for n in order:
        L.append(f"| {n} | " + " | ".join(f"{by_name[k][n]['alpharank']:.3f}" for k in keys) + " |")
    L += ["", "Win % against the uniform mixture of the set (fair share: 33.3% with 3 players, 25% with 4):", "",
          "| Strategy | " + " | ".join(LABELS[k] for k in keys) + " |", "|---" * (len(keys) + 1) + "|"]
    for n in order:
        L.append(f"| {n} | " + " | ".join(pct(by_name[k][n]["vs_uniform"]) for k in keys) + " |")
    L += ["", "Equilibrium (replicator dynamics from the uniform mixture):", ""]
    for k in keys:
        eq = robustness[k]["equilibrium"]
        L.append(f"- {LABELS[k]}: " + ", ".join(f"{n} {100 * w:.1f}%" for n, w in
                                                sorted(eq.items(), key=lambda t: -t[1]) if w >= 0.01)
                 + f" (regret {100 * robustness[k]['equilibrium_regret']:.2f} pts)")
    L += ["", "Run time (s): " + ", ".join(f"{k} {v:.0f}" for k, v in timings.items())
          + f" on {workers} processes.", ""]
    with open(out("report.md"), "w") as f:
        f.write("\n".join(L))
    log(f"report written to {out('report.md')}")


if __name__ == "__main__":
    main()
