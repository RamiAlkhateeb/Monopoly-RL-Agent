"""Phase-2 experiments: meta-game of the hand-designed strategies, a tuned best
response, and its evaluation against the training pool and a held-out pool.

    python experiments/phase2.py                 # full run (about 20 minutes on 4 cores)
    python experiments/phase2.py --quick         # small smoke run
    python experiments/phase2.py --reuse         # rebuild the report from saved games/tuning

Writes to --out (default results/phase2): report.md, analysis.json, tuning.json,
evaluation.json, metagame.json.gz (all game samples) and config.json.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from monopoly_sim import (  # noqa: E402
    PARAM_NAMES, PRESETS, MetaGame, Params, Rules, TuneResult, analyse, build_metagame, evaluate,
    holdout_pool, tune,
)
from monopoly_sim.runner import resolve_workers  # noqa: E402

CORE = ["Balanced", "Cautious", "Aggressive", "Collector", "Blocker", "Builder"]
BASELINES = ["BuyAll", "Hoarder", "Random"]

ALPHAS = [1, 5, 10, 25, 50, 100]

FULL = dict(meta_games=900, alpha=50.0, population=50, bootstrap=200, replicator_starts=10,
            generations=30, cem_population=24, cem_elite=6, cem_games=300,
            eval_games=4500, holdout_size=30)
QUICK = dict(meta_games=6, alpha=50.0, population=50, bootstrap=10, replicator_starts=2,
             generations=2, cem_population=6, cem_elite=2, cem_games=12,
             eval_games=30, holdout_size=5)


def pct(x: float) -> str:
    return f"{100 * x:.1f}"


def git_commit() -> str:
    """HEAD commit, with "+dirty" if the simulator or experiment code differs from it."""
    try:
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True,
                                       stderr=subprocess.DEVNULL).strip()
        changes = subprocess.check_output(["git", "status", "--porcelain", "--", "monopoly_sim",
                                           "experiments"], text=True, stderr=subprocess.DEVNULL)
        return head + ("+dirty" if changes.strip() else "")
    except Exception:
        return "unknown"


def params_dict(p: Params) -> dict:
    return {n: round(v, 4) for n, v in zip(PARAM_NAMES, p.as_vector())}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="results/phase2")
    ap.add_argument("--workers", type=int, default=0, help="processes (0 = one per CPU)")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--reuse", action="store_true",
                    help="load metagame.json.gz and tuning.json from --out instead of recomputing")
    args = ap.parse_args()
    cfg = dict(QUICK if args.quick else FULL)
    workers = resolve_workers(args.workers)
    os.makedirs(args.out, exist_ok=True)
    rules = Rules()
    num_players = 3
    timings = {}
    previous = {}
    config_path = os.path.join(args.out, "config.json")
    if args.reuse and os.path.exists(config_path):
        with open(config_path) as f:
            previous = json.load(f).get("timings_seconds", {})
    log = lambda msg: print(msg, flush=True)  # noqa: E731

    # ------------------------------------------------------------------ A: meta-game
    t0 = time.time()
    strategies = {n: n for n in CORE + BASELINES}
    meta_path = os.path.join(args.out, "metagame.json.gz")
    if args.reuse and os.path.exists(meta_path):
        log(f"[A] loading {meta_path}")
        meta = MetaGame.load(meta_path)
    else:
        log(f"[A] meta-game: {len(strategies)} strategies, {cfg['meta_games']} games per profile")
        meta = build_metagame(strategies, num_players, cfg["meta_games"], rules, seed=args.seed,
                              workers=workers)
        meta.save(meta_path, {n: PRESETS.get(n, n) for n in strategies})
    analysis = analyse(meta, cfg["alpha"], cfg["population"], cfg["bootstrap"],
                       cfg["replicator_starts"], seed=args.seed)
    with open(os.path.join(args.out, "analysis.json"), "w") as f:
        json.dump(analysis.to_dict(), f, indent=1)
    sweep = {a: meta.game().alpharank(a, cfg["population"]) for a in ALPHAS}
    reused = args.reuse and "metagame" in previous
    timings["metagame"] = previous["metagame"] if reused else time.time() - t0
    log(f"[A] done in {timings['metagame']:.0f}s")

    # ------------------------------------------------------------------ B: tuning
    t0 = time.time()
    training = {n: n for n in CORE}
    tuning_path = os.path.join(args.out, "tuning.json")
    if args.reuse and os.path.exists(tuning_path):
        log(f"[B] loading {tuning_path}")
        with open(tuning_path) as f:
            tuned = TuneResult.from_dict(json.load(f))
        timings["tuning"] = previous.get("tuning", 0.0)
    else:
        log(f"[B] tuning against the uniform mixture of {CORE}")
        tuned = tune(training, None, num_players, cfg["generations"], cfg["cem_population"],
                     cfg["cem_elite"], cfg["cem_games"], rules=rules, seed=args.seed + 1,
                     workers=workers, log=log)
        with open(tuning_path, "w") as f:
            json.dump(tuned.to_dict(), f, indent=1)
        timings["tuning"] = time.time() - t0
    log(f"[B] done in {timings['tuning']:.0f}s: {params_dict(tuned.params)}")

    # ------------------------------------------------------------------ C: evaluation
    t0 = time.time()
    candidates = {"Tuned": tuned.params, **{n: n for n in CORE}, "BuyAll": "BuyAll", "Random": "Random"}
    holdout = holdout_pool(cfg["holdout_size"], seed=args.seed + 2)
    log(f"[C] evaluation: {len(candidates)} candidates x {cfg['eval_games']} games, two pools")
    ev_train = evaluate(candidates, training, None, num_players, cfg["eval_games"], rules,
                        seed=args.seed + 3, workers=workers)
    ev_hold = evaluate(candidates, holdout, None, num_players, cfg["eval_games"], rules,
                       seed=args.seed + 4, workers=workers)
    timings["evaluation"] = time.time() - t0
    log(f"[C] done in {timings['evaluation']:.0f}s")

    def ev_dict(ev):
        out = {}
        cmp = ev.versus("Tuned")
        for n in ev.names:
            lo, hi = ev.interval(n)
            row = {"win_rate": ev.win_rate(n), "ci": [lo, hi]}
            if n in cmp:
                c, p = cmp[n]
                row.update({"diff_vs_tuned": c.diff, "diff_ci": [c.low, c.high], "p_holm": p})
            out[n] = row
        return {"games": ev.games, "candidates": out}

    with open(os.path.join(args.out, "evaluation.json"), "w") as f:
        json.dump({"training_pool": ev_dict(ev_train), "holdout_pool": ev_dict(ev_hold),
                   "holdout_params": {n: (params_dict(p) if isinstance(p, Params) else p)
                                      for n, p in holdout.items()}}, f, indent=1)

    config = {"settings": cfg, "seed": args.seed, "workers": workers, "rules": rules.__dict__,
              "num_players": num_players, "git_commit": git_commit(),
              "python": platform.python_version(), "timings_seconds": timings}
    with open(os.path.join(args.out, "config.json"), "w") as f:
        json.dump(config, f, indent=1)

    # ------------------------------------------------------------------ report
    names = meta.names
    game = meta.game()
    L = ["# Phase 2 results", "",
         f"Three-player games, standard rules (round limit {rules.max_rounds}). Payoff = win share. "
         f"Seed {args.seed}; settings in `config.json`.", "",
         "## A. Meta-game of the hand-designed strategies", "",
         f"{len(names)} strategies, {len(meta.samples)} profiles, {meta.games_per_profile} games "
         f"per profile (same seeds for every profile). Intervals: 95% bootstrap over games "
         f"({analysis.bootstrap} resamples). alpha-Rank: alpha = {analysis.alpha:g}, "
         f"population {analysis.population}.", "",
         "| Strategy | Win % vs uniform mix [95% CI] | alpha-Rank mass [95% CI] | Ranked first | Regret if all play it |",
         "|---|---|---|---|---|"]
    order = sorted(range(len(names)), key=lambda i: -analysis.alpharank[i])
    for i in order:
        lo, hi = analysis.vs_uniform_ci[i]
        rlo, rhi = analysis.alpharank_ci[i]
        L.append(f"| {names[i]} | {pct(analysis.vs_uniform[i])} [{pct(lo)}, {pct(hi)}] "
                 f"| {analysis.alpharank[i]:.3f} [{rlo:.3f}, {rhi:.3f}] "
                 f"| {pct(analysis.alpharank_top[i])}% | {pct(analysis.pure_regret[i])} pts |")
    L += ["", "Win share (%) of the row strategy against two copies of the column strategy "
          "(33.3 = even):", "",
          "| row \\ vs 2x | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|"]
    for i in range(len(names)):
        L.append(f"| {names[i]} | " + " | ".join(pct(game.payoff(i, (j, j))) for j in range(len(names))) + " |")
    L += ["", "Symmetric equilibria found by replicator dynamics (uniform start plus "
          f"{cfg['replicator_starts'] - 1} random starts; "
          "strategies with at least 1% weight):", ""]
    for mix, reg in analysis.equilibria:
        support = ", ".join(f"{names[i]} {pct(x)}%" for i, x in
                            sorted(enumerate(mix), key=lambda t: -t[1]) if x >= 0.01)
        L.append(f"- {support} (regret {100 * reg:.2f} pts)")
    L += ["", f"alpha-Rank mass for other values of alpha (population {cfg['population']}):", "",
          "| Strategy | " + " | ".join(f"alpha={a:g}" for a in ALPHAS) + " |",
          "|---" * (len(ALPHAS) + 1) + "|"]
    for i in order:
        L.append(f"| {names[i]} | " + " | ".join(f"{sweep[a][i]:.3f}" for a in ALPHAS) + " |")

    L += ["", "## B. Tuned best response", "",
          f"Cross-entropy search over the 7 parameters against opponents drawn uniformly from "
          f"{', '.join(CORE)}. {cfg['generations']} generations of {cfg['cem_population']} candidates "
          f"(elite {cfg['cem_elite']}), {cfg['cem_games']} new games per generation, shared by all "
          f"candidates. Start: the centre of the parameter box.", "",
          "| Generation | Win % of search mean | Best candidate | Population average |", "|---|---|---|---|"]
    hist = tuned.history
    shown = sorted(set(list(range(0, len(hist), max(1, len(hist) // 10))) + [len(hist) - 1]))
    for k in shown:
        g = hist[k]
        L.append(f"| {g.index} | {pct(g.mean_score)} | {pct(g.best_score)} | {pct(g.average_score)} |")
    L += ["", "| Parameter | Tuned | Balanced (hand-set) |", "|---|---|---|"]
    tp, bp = params_dict(tuned.params), params_dict(PRESETS["Balanced"])
    for n in PARAM_NAMES:
        L.append(f"| {n} | {tp[n]:g} | {bp[n]:g} |")

    def ev_table(ev, title, pool_text):
        rows = [f"### {title}", "", pool_text, "",
                "| Candidate | Win % [95% CI] | Candidate − Tuned (pts) [95% CI] | p (paired, Holm) |",
                "|---|---|---|---|"]
        cmp = ev.versus("Tuned")
        for n in sorted(ev.names, key=ev.win_rate, reverse=True):
            lo, hi = ev.interval(n)
            if n in cmp:
                c, p = cmp[n]
                extra = f"{100 * c.diff:+.1f} [{100 * c.low:+.1f}, {100 * c.high:+.1f}] | {p:.2g}"
            else:
                extra = "– | –"
            rows.append(f"| {n} | {pct(ev.win_rate(n))} [{pct(lo)}, {pct(hi)}] | {extra} |")
        return rows

    L += ["", "## C. Evaluation on new games", "",
          f"Every candidate plays the same {cfg['eval_games']} games (same seeds, seats and "
          f"opponents), so differences are tested with a paired test; p-values are "
          f"Holm-corrected. A fair share is 33.3%.", ""]
    L += ev_table(ev_train, "Against the training pool", f"Opponents drawn from {', '.join(CORE)}.")
    L += [""]
    L += ev_table(ev_hold, "Against the held-out pool",
                  f"Opponents never seen in tuning: {cfg['holdout_size']} parameter vectors drawn "
                  f"uniformly from the parameter box, plus the random agent.")
    L += ["", f"Run time: meta-game {timings['metagame']:.0f}s, tuning {timings['tuning']:.0f}s, "
          f"evaluation {timings['evaluation']:.0f}s on {workers} processes.", ""]
    with open(os.path.join(args.out, "report.md"), "w") as f:
        f.write("\n".join(L))
    log(f"report written to {os.path.join(args.out, 'report.md')}")


if __name__ == "__main__":
    main()
