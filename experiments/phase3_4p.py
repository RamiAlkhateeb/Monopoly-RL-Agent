"""Phase 3, 4-player tables: PSRO run for 4 players, and transfer between table sizes.

A. PSRO from the 4-player meta-game of phase 3 (the core presets, Tuned, Robust and
   the 3-player PSRO-4), with the same search settings as the 3-player run.
B. Evaluation in 4-player games against the core presets, the held-out pool and the
   final 4-player equilibrium.
C. Transfer: 3-player and 4-player PSRO strategies, each at the other table size,
   against that size's final PSRO equilibrium.

    python experiments/phase3_4p.py            # full run (about 90 minutes on 4 cores)
    python experiments/phase3_4p.py --quick    # small smoke run
    python experiments/phase3_4p.py --reuse    # keep finished stages in --out; resumes PSRO

Needs results/phase2 and results/phase3. Writes to --out (default results/phase3_4p).
"""
from __future__ import annotations

import argparse
import os
import platform
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from monopoly_sim import (  # noqa: E402
    PARAM_NAMES, PRESETS, MetaGame, Rules, analyse, build_metagame, evaluate, holdout_pool,
    load_strategies, psro,
)
from monopoly_sim.psro import mixture_summary, solve  # noqa: E402
from monopoly_sim.runner import resolve_workers  # noqa: E402
from phase2 import CORE, git_commit, params_dict, pct  # noqa: E402
from phase3 import ev_summary, load_json, save_json  # noqa: E402

FULL = dict(base_games=400, psro_iterations=4,
            psro_tune=dict(generations=15, population=24, elite=6, games=400, init_std=0.15),
            bootstrap=100, eval_games=4500, holdout_size=30,
            alpha=50.0, population=50, replicator_starts=3)
QUICK = dict(base_games=4, psro_iterations=2,
             psro_tune=dict(generations=1, population=4, elite=2, games=8, init_std=0.15),
             bootstrap=5, eval_games=16, holdout_size=4,
             alpha=50.0, population=50, replicator_starts=2)
PREFIX = "PSRO4P-"


def ev_table(e: dict, title: str, text: str, fair: float) -> list:
    rows = [f"### {title}", "", text, "",
            f"| Candidate | Win % [95% CI] | Candidate − {e['baseline']} (pts) [95% CI] | p (paired, Holm) |",
            "|---|---|---|---|"]
    for n, row in sorted(e["candidates"].items(), key=lambda t: -t[1]["win_rate"]):
        lo, hi = row["ci"]
        if "diff" in row:
            extra = (f"{100 * row['diff']:+.1f} [{100 * row['diff_ci'][0]:+.1f}, "
                     f"{100 * row['diff_ci'][1]:+.1f}] | {row['p_holm']:.2g}")
        else:
            extra = "– | –"
        rows.append(f"| {n} | {pct(row['win_rate'])} [{pct(lo)}, {pct(hi)}] | {extra} |")
    rows += [f"(games per candidate: {e['games']}; a fair share is {100 * fair:.1f}%)", ""]
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="results/phase3_4p")
    ap.add_argument("--phase2", default="results/phase2")
    ap.add_argument("--phase3", default="results/phase3")
    ap.add_argument("--workers", type=int, default=0, help="processes (0 = one per CPU)")
    ap.add_argument("--seed", type=int, default=4040)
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
    p2_seed = load_json(os.path.join(args.phase2, "config.json"))["seed"]

    # ------------------------------------------------------------------ A: PSRO, 4 players
    t0 = time.time()
    base_path = os.path.join(args.phase3, "metagame_4p.json.gz")
    if have("psro.json"):
        steps = load_json(out("psro.json"))
        meta = MetaGame.load(out("psro_metagame.json.gz"))
        strategies = load_strategies(out("psro_metagame.json.gz"))
    else:
        steps = []
        strategies = load_strategies(base_path)
        if args.quick:
            meta = build_metagame(strategies, 4, cfg["base_games"], rules, seed=args.seed, workers=workers)
        else:
            meta = MetaGame.load(base_path)
    remaining = cfg["psro_iterations"] - len(steps)
    if remaining > 0:
        log(f"[A] 4-player PSRO: {remaining} iteration(s) from {len(meta.names)} strategies")

        def on_step(strats, m, step):
            steps.append(step.to_dict())
            m.save(out("psro_metagame.json.gz"), strats, rules)
            save_json(out("psro.json"), steps)

        strategies, meta, _ = psro(strategies, meta, remaining, cfg["psro_tune"], rules,
                                   seed=args.seed + 10, workers=workers, bootstrap=cfg["bootstrap"],
                                   prefix=PREFIX, first_index=len(steps) + 1, log=log, on_step=on_step)
        timings["psro"] = previous.get("psro", 0.0) + time.time() - t0
    names = meta.names
    game4 = meta.game()
    x4 = solve(game4)
    if have("psro_analysis.json") and remaining <= 0:
        final_analysis = load_json(out("psro_analysis.json"))
    else:
        t0 = time.time()
        final_analysis = analyse(meta, cfg["alpha"], cfg["population"], cfg["bootstrap"],
                                 cfg["replicator_starts"], seed=args.seed).to_dict()
        save_json(out("psro_analysis.json"), final_analysis)
        timings["analysis"] = time.time() - t0
    psro4_names = [s["response_name"] for s in steps]
    log(f"[A] done; final 4-player equilibrium: {mixture_summary(names, x4)}")

    # The 3-player PSRO run of phase 3, for the transfer test.
    p3_path = os.path.join(args.phase3, "psro_metagame.json.gz")
    meta3 = MetaGame.load(p3_path)
    strategies3 = load_strategies(p3_path)
    x3 = solve(meta3.game())
    psro3_names = [s["response_name"] for s in load_json(os.path.join(args.phase3, "psro.json"))]

    # ------------------------------------------------------------------ B: 4-player evaluation
    candidates = {n: strategies[n] for n in names if n in CORE + ["Tuned", "Robust", "PSRO-4"] + psro4_names}
    eq4_pool = {n: strategies[n] for n, w in zip(names, x4) if w > 0}
    eq4_weights = [w for w in x4 if w > 0]
    pools4 = [
        ("core", "Core presets", "Opponents drawn uniformly from " + ", ".join(CORE) + ".",
         {n: n for n in CORE}, None),
        ("holdout", "Held-out pool", f"The held-out pool of phase 2 ({cfg['holdout_size']} random "
         "parameter vectors and the random agent), never used for tuning.",
         holdout_pool(cfg["holdout_size"], seed=p2_seed + 2), None),
        ("equilibrium", "Final 4-player PSRO equilibrium",
         "Opponents drawn from " + mixture_summary(names, x4) + ".", eq4_pool, eq4_weights),
    ]
    if have("evaluation.json"):
        evaluation = load_json(out("evaluation.json"))
    else:
        t0 = time.time()
        evaluation = {}
        for k, (key, _, _, pool, weights) in enumerate(pools4):
            log(f"[B] 4-player evaluation against the {key} pool: {len(candidates)} candidates")
            ev = evaluate(candidates, pool, weights, 4, cfg["eval_games"], rules,
                          seed=args.seed + 20 + k, workers=workers)
            evaluation[key] = ev_summary(ev, "Builder")
        save_json(out("evaluation.json"), evaluation)
        timings["evaluation"] = time.time() - t0

    # ------------------------------------------------------------------ C: transfer
    transfer_candidates = {"Builder": "Builder", "Aggressive": "Aggressive",
                           **{n: strategies3[n] for n in psro3_names},
                           **{n: strategies[n] for n in psro4_names}}
    eq3_pool = {n: strategies3[n] for n, w in zip(meta3.names, x3) if w > 0}
    eq3_weights = [w for w in x3 if w > 0]
    if have("transfer.json"):
        transfer = load_json(out("transfer.json"))
    else:
        t0 = time.time()
        log(f"[C] transfer: {len(transfer_candidates)} candidates at both table sizes")
        ev3 = evaluate(transfer_candidates, eq3_pool, eq3_weights, 3, cfg["eval_games"], rules,
                       seed=args.seed + 30, workers=workers)
        ev4 = evaluate(transfer_candidates, eq4_pool, eq4_weights, 4, cfg["eval_games"], rules,
                       seed=args.seed + 31, workers=workers)
        transfer = {"3p": ev_summary(ev3, "Builder"), "4p": ev_summary(ev4, "Builder")}
        save_json(out("transfer.json"), transfer)
        timings["transfer"] = time.time() - t0

    save_json(out("config.json"), {
        "settings": cfg, "seed": args.seed, "phase2_seed": p2_seed, "workers": workers,
        "rules": rules.__dict__, "base_metagame": base_path, "base_seed": MetaGame.load(base_path).seed,
        "git_commit": git_commit(), "python": platform.python_version(), "timings_seconds": timings})

    # ------------------------------------------------------------------ report
    n_base = len(names) - len(steps)
    L = ["# Phase 3: PSRO for 4-player tables", "",
         "Payoff = win share; with 4 players a fair share is 25%. Standard rules. Settings and seeds "
         "in `config.json`.", "",
         "## A. PSRO with 4 players", "",
         f"Start: the 4-player meta-game of phase 3 ({n_base} strategies: the core presets, the "
         f"3-player Tuned, Robust and PSRO-4; {meta.games_per_profile} games per profile). Same "
         f"procedure as the 3-player run: {cfg['psro_tune']['generations']} generations of "
         f"{cfg['psro_tune']['population']} candidates, {cfg['psro_tune']['games']} games each, per "
         "iteration. Intervals: 95% bootstrap over games.", "",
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
    L += ["", f"Final meta-game ({len(names)} strategies): equilibrium {mixture_summary(names, x4)} "
          f"(regret {100 * game4.regret(x4):.2f} pts).", "",
          "| Strategy | Win % vs uniform mix [95% CI] | alpha-Rank mass [95% CI] | Ranked first | Regret if all play it |",
          "|---|---|---|---|---|"]
    for row in sorted(final_analysis["strategies"], key=lambda r: -r["alpharank"]):
        lo, hi = row["vs_uniform_ci"]
        rlo, rhi = row["alpharank_ci"]
        L.append(f"| {row['name']} | {pct(row['vs_uniform'])} [{pct(lo)}, {pct(hi)}] | {row['alpharank']:.3f} "
                 f"[{rlo:.3f}, {rhi:.3f}] | {pct(row['alpharank_top'])}% | {pct(row['pure_regret'])} pts |")
    p3_last = psro3_names[-1]
    L += ["", f"Parameters of the 4-player responses (Builder and the 3-player {p3_last} for reference):", "",
          f"| Parameter | Builder | {p3_last} (3 players) | " + " | ".join(psro4_names) + " |",
          "|---" * (len(psro4_names) + 3) + "|"]
    bp = params_dict(PRESETS["Builder"])
    p3 = params_dict(strategies3[p3_last])
    for p in PARAM_NAMES:
        L.append(f"| {p} | {bp[p]:g} | {p3[p]:.3g} | " + " | ".join(f"{s['response'][p]:.3g}" for s in steps) + " |")

    L += ["", "## B. Evaluation in 4-player games", "",
          f"Every candidate plays the same {cfg['eval_games']} games per pool; differences against Builder "
          "use a paired test with Holm correction.", ""]
    for key, title, text, _, _ in pools4:
        L += ev_table(evaluation[key], title, text, 0.25)

    def rate(e, n):
        return e["candidates"][n]["win_rate"]

    L += ["## C. Transfer between table sizes", "",
          "Each candidate plays against opponents drawn from the final PSRO equilibrium of each table size "
          f"(3 players: {mixture_summary(meta3.names, x3)}; 4 players: {mixture_summary(names, x4)}).", "",
          "| Strategy | 3 players (fair 33.3%) | 4 players (fair 25.0%) |", "|---|---|---|"]
    for n in transfer_candidates:
        L.append(f"| {n} | {pct(rate(transfer['3p'], n))} | {pct(rate(transfer['4p'], n))} |")
    L += [""]
    L += ev_table(transfer["3p"], "3 players, against the 3-player equilibrium", "", 1 / 3)
    L += ev_table(transfer["4p"], "4 players, against the 4-player equilibrium", "", 0.25)
    L += ["Run time (s): " + ", ".join(f"{k} {v:.0f}" for k, v in timings.items())
          + f" on {workers} processes.", ""]
    with open(out("report.md"), "w") as f:
        f.write("\n".join(L))
    log(f"report written to {out('report.md')}")


if __name__ == "__main__":
    main()
