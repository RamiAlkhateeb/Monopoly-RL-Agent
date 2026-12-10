"""Why do the 3-player PSRO strategies fail at 4-player tables?

The transfer test of phase 3 changes two things at once: the number of players and
the opponents (the 3- or the 4-player equilibrium). This experiment separates them
and looks at how the games are played.

A. Table size x opponents: the strategies of both equilibria (and Builder) against
   opponents drawn from the final 3-player and 4-player PSRO equilibria, at 2 to 5
   players. Payoff: win share times the number of players (1 = a fair share).
B. Game statistics (how properties are acquired, auction prices, sets, rent,
   bankruptcy) of the same games at 3 and 4 players, for the focal strategy and for
   its opponents; also 3 players against the 3-player equilibrium without trading
   (same seeds as with trading).
T. Transfer: every PSRO response of both runs (and Builder, Aggressive) at its own and
   at the other table size, against that size's equilibrium.
C. Parameter swaps: the main 3-player equilibrium strategy with one parameter at a
   time taken from the main 4-player one (and with the pair cash_reserve, base_value
   that decides every purchase and bid), and the reverse, each in both home settings
   (3 players against the 3-player equilibrium, 4 against the 4-player one).

    python experiments/mechanism.py            # full run (about 45 minutes on 4 cores)
    python experiments/mechanism.py --quick    # small smoke run
    python experiments/mechanism.py --reuse    # keep finished stages in --out

Needs a 3-player PSRO run (--phase3, default results/phase3_more: phase 3 continued to 8
iterations) and a 4-player one (--psro4p, default results/phase3_4p_1000).
Writes to --out (default results/mechanism).
"""
from __future__ import annotations

import argparse
import os
import platform
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from monopoly_sim import PARAM_NAMES, MetaGame, Params, Rules, evaluate, load_strategies  # noqa: E402
from monopoly_sim.engine import SEAT_STATS  # noqa: E402
from monopoly_sim.psro import mixture_summary, solve  # noqa: E402
from monopoly_sim.runner import resolve_workers  # noqa: E402
from monopoly_sim.stats import holm, paired_comparison  # noqa: E402
from phase2 import git_commit, params_dict  # noqa: E402
from phase3 import load_json, save_json  # noqa: E402

FULL = dict(sizes=[2, 3, 4, 5], games=3000, swap_games=4500, transfer_games=4500)
QUICK = dict(sizes=[2, 3, 4], games=12, swap_games=12, transfer_games=12)
POPS = ("eq3", "eq4")


def equilibrium(path: str):
    meta = MetaGame.load(path)
    x = solve(meta.game())
    return load_strategies(path), {n: w for n, w in zip(meta.names, x) if w > 0}, mixture_summary(meta.names, x)


def seat_summary(rows) -> dict:
    """Per-game means of the per-seat statistics, and a few derived measures."""
    n = len(rows)
    total = lambda k: sum(r[k] for r in rows)  # noqa: E731
    out = {k: total(k) / n for k in SEAT_STATS}
    bought, won = total("buys"), total("auction_wins")
    out["acquired"] = (bought + won) / n
    out["auction_share"] = won / (bought + won) if bought + won else None
    out["auction_price_ratio"] = total("auction_spend") / total("auction_list") if total("auction_list") else None
    landed = bought + total("declined")
    out["decline_rate"] = total("declined") / landed if landed else None
    firsts = sorted(r["first_set_round"] for r in rows if r["first_set_round"] > 0)
    out["p_set"] = len(firsts) / n
    out["median_first_set_round"] = firsts[len(firsts) // 2] if firsts else None
    out["p_bankrupt"] = sum(1 for r in rows if r["bankrupt_round"] > 0) / n
    return out


def cell_summary(ev, n_players: int) -> dict:
    cands = {}
    for name in ev.names:
        outs = ev.outcomes[name]
        wins = ev.win_rate(name)
        lo, hi = ev.interval(name)
        cands[name] = {
            "win_rate": wins, "ci": [lo, hi], "norm": wins * n_players,
            "norm_ci": [lo * n_players, hi * n_players],
            "seat": seat_summary([o.seat_stats[st.seat] for st, o in zip(ev.setups, outs)]),
            "opponents": seat_summary([o.seat_stats[k] for st, o in zip(ev.setups, outs)
                                       for k in range(n_players) if k != st.seat]),
            "rounds": statistics.fmean(o.rounds for o in outs),
            "round_limit": sum(1 for o in outs if o.end_reason == "round_limit") / len(outs),
        }
    return {"games": ev.games, "num_players": n_players, "candidates": cands}


PAIR = "cash_reserve+base_value"     # the two parameters of every buying and bidding decision
SWAPS = list(PARAM_NAMES) + [PAIR]


def swapped(base: Params, donor: Params, params: str) -> Params:
    v = base.as_vector()
    for param in params.split("+"):
        k = PARAM_NAMES.index(param)
        v[k] = donor.as_vector()[k]
    return Params(*v)


def fmt(v, digits=2) -> str:
    return "–" if v is None else f"{v:.{digits}f}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="results/mechanism")
    ap.add_argument("--phase3", default="results/phase3_more")
    ap.add_argument("--psro4p", default="results/phase3_4p_1000")
    ap.add_argument("--workers", type=int, default=0, help="processes (0 = one per CPU)")
    ap.add_argument("--seed", type=int, default=5050)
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
    timings = load_json(out("config.json")).get("timings_seconds", {}) if have("config.json") else {}

    strategies3, mix3, text3 = equilibrium(os.path.join(args.phase3, "psro_metagame.json.gz"))
    strategies4, mix4, text4 = equilibrium(os.path.join(args.psro4p, "psro_metagame.json.gz"))
    pops = {"eq3": (strategies3, mix3, text3), "eq4": (strategies4, mix4, text4)}
    main3 = max(mix3, key=mix3.get)
    main4 = max(mix4, key=mix4.get)
    focal = {n: strategies3[n] for n in sorted(mix3, key=lambda n: -mix3[n])}
    focal.update({n: strategies4[n] for n in sorted(mix4, key=lambda n: -mix4[n])})
    focal["Builder"] = "Builder"
    log(f"3-player equilibrium: {text3}; 4-player equilibrium: {text4}")

    # ------------------------------------------------------------------ A + B
    if have("factorial.json"):
        factorial = load_json(out("factorial.json"))
    else:
        t0 = time.time()
        factorial = {}
        for pi, pop in enumerate(POPS):
            strats, mix, _ = pops[pop]
            pool = {n: strats[n] for n in mix}
            for n_players in cfg["sizes"]:
                log(f"[A] {n_players} players against {pop}: {len(focal)} candidates")
                ev = evaluate(focal, pool, list(mix.values()), n_players, cfg["games"], rules,
                              seed=args.seed + 10 * pi + n_players, workers=workers, keep_outcomes=True)
                factorial[f"{pop}-{n_players}"] = cell_summary(ev, n_players)
        # The home setting of the 3-player strategies again, without trading.
        log("[A] 3 players against eq3, no trading")
        ev = evaluate(focal, {n: strategies3[n] for n in mix3}, list(mix3.values()), 3, cfg["games"],
                      Rules(trading=False), seed=args.seed + 3, workers=workers, keep_outcomes=True)
        factorial["eq3-3-notrade"] = cell_summary(ev, 3)
        save_json(out("factorial.json"), factorial)
        timings["factorial"] = time.time() - t0

    # ------------------------------------------------------------------ T
    responses3 = [s["response_name"] for s in load_json(os.path.join(args.phase3, "psro.json"))]
    responses4 = [s["response_name"] for s in load_json(os.path.join(args.psro4p, "psro.json"))]
    movers = {n: strategies3[n] for n in responses3}
    movers.update({n: strategies4[n] for n in responses4})
    movers["Builder"], movers["Aggressive"] = "Builder", "Aggressive"
    if have("transfer.json"):
        transfer = load_json(out("transfer.json"))
    else:
        t0 = time.time()
        transfer = {}
        for k, (pop, n_players) in enumerate((("eq3", 3), ("eq4", 4))):
            strats, mix, _ = pops[pop]
            log(f"[T] transfer, {n_players} players against {pop}: {len(movers)} candidates")
            ev = evaluate(movers, {n: strats[n] for n in mix}, list(mix.values()), n_players,
                          cfg["transfer_games"], rules, seed=args.seed + 200 + k, workers=workers)
            transfer[f"{pop}-{n_players}"] = {
                "games": ev.games, "num_players": n_players,
                "candidates": {n: {"win_rate": ev.win_rate(n), "ci": list(ev.interval(n)),
                                   "norm": n_players * ev.win_rate(n)} for n in movers}}
        save_json(out("transfer.json"), transfer)
        timings["transfer"] = time.time() - t0

    # ------------------------------------------------------------------ C
    A, B = strategies3[main3], strategies4[main4]
    swaps = {main3: A, main4: B}
    for p in SWAPS:
        swaps[f"{main3}|{p}"] = swapped(A, B, p)
    for p in SWAPS:
        swaps[f"{main4}|{p}"] = swapped(B, A, p)
    if have("swaps.json"):
        swap_results = load_json(out("swaps.json"))
    else:
        t0 = time.time()
        swap_results = {}
        for k, (pop, n_players) in enumerate((("eq3", 3), ("eq4", 4))):
            strats, mix, _ = pops[pop]
            pool = {n: strats[n] for n in mix}
            log(f"[C] parameter swaps, {n_players} players against {pop}: {len(swaps)} candidates")
            ev = evaluate(swaps, pool, list(mix.values()), n_players, cfg["swap_games"], rules,
                          seed=args.seed + 100 + k, workers=workers)
            rows = {}
            for base in (main3, main4):
                variants = [f"{base}|{p}" for p in SWAPS]
                comps = [paired_comparison(ev.shares[v], ev.shares[base]) for v in variants]
                for v, c, padj in zip(variants, comps, holm([c.p_value for c in comps])):
                    rows[v] = {"win_rate": ev.win_rate(v), "diff": c.diff, "diff_ci": [c.low, c.high],
                               "p_holm": padj}
                rows[base] = {"win_rate": ev.win_rate(base), "ci": list(ev.interval(base))}
            swap_results[f"{pop}-{n_players}"] = {"games": ev.games, "num_players": n_players, "rows": rows}
        save_json(out("swaps.json"), swap_results)
        timings["swaps"] = time.time() - t0

    save_json(out("config.json"), {
        "settings": cfg, "seed": args.seed, "workers": workers, "rules": rules.__dict__,
        "phase3": args.phase3, "psro4p": args.psro4p, "equilibria": {"eq3": mix3, "eq4": mix4},
        "main": {"eq3": [main3, params_dict(A)], "eq4": [main4, params_dict(B)]},
        "git_commit": git_commit(), "python": platform.python_version(), "timings_seconds": timings})

    # ------------------------------------------------------------------ report
    L = ["# Why the 3-player strategies fail at 4-player tables", "",
         f"Opponent populations: **eq3** = final 3-player PSRO equilibrium ({text3}); "
         f"**eq4** = final 4-player PSRO equilibrium ({text4}). Standard rules. Settings and seeds "
         "in `config.json`.", "",
         "## A. Table size and opponents", "",
         f"Normalised win share = win share × number of players (1.00 = fair share), with 95% "
         f"intervals; {cfg['games']} games per cell, the same games for every candidate.", ""]
    for pop in POPS:
        L += [f"### Opponents from {pop}", "",
              "| Strategy | " + " | ".join(f"{n} players" for n in cfg["sizes"]) + " |",
              "|---" * (len(cfg["sizes"]) + 1) + "|"]
        for name in focal:
            cells = []
            for n in cfg["sizes"]:
                c = factorial[f"{pop}-{n}"]["candidates"][name]
                cells.append(f"{c['norm']:.2f} [{c['norm_ci'][0]:.2f}, {c['norm_ci'][1]:.2f}]")
            L.append(f"| {name} | " + " | ".join(cells) + " |")
        L.append("")
    if "eq3-3-notrade" in factorial:
        L += ["### Without trading: 3 players, opponents from eq3", "",
              "Same seeds, seats and opponents as the 3-player cell above, with trading switched off.", "",
              "| Strategy | With trading | Without trading |", "|---|---|---|"]
        for name in focal:
            cells = []
            for key in ("eq3-3", "eq3-3-notrade"):
                c = factorial[key]["candidates"][name]
                cells.append(f"{c['norm']:.2f} [{c['norm_ci'][0]:.2f}, {c['norm_ci'][1]:.2f}]")
            L.append(f"| {name} | " + " | ".join(cells) + " |")
        L.append("")

    L += ["## T. Transfer between table sizes", "",
          f"Normalised win share (1.00 = fair share) against the equilibrium of each table size; "
          f"{cfg['transfer_games']} games per cell, the same games for every candidate.", "",
          "| Strategy | 3 players vs eq3 | 4 players vs eq4 |", "|---|---|---|"]
    for name in movers:
        cells = []
        for key in ("eq3-3", "eq4-4"):
            c, m = transfer[key]["candidates"][name], transfer[key]["num_players"]
            cells.append(f"{c['norm']:.2f} [{m * c['ci'][0]:.2f}, {m * c['ci'][1]:.2f}]")
        L.append(f"| {name} | " + " | ".join(cells) + " |")
    L.append("")

    stat_cols = [("norm", "Norm. share", 2), ("acquired", "Properties acquired", 1),
                 ("decline_rate", "Declined at list price", 2), ("auction_share", "Share via auction", 2),
                 ("auction_price_ratio", "Auction price / list", 2), ("trades", "Trades", 1),
                 ("p_set", "P(full set)", 2), ("median_first_set_round", "First set (round)", 0),
                 ("houses_built", "Houses built", 1), ("rent_received", "Rent received", 0),
                 ("rent_paid", "Rent paid", 0), ("p_bankrupt", "P(bankrupt)", 2)]
    L += ["## B. How the games are played", "",
          "Per-game means for the strategy's seat; the last row of each table is the average "
          "opponent seat in the same games (for the first strategy listed). Declined at list "
          "price: share of affordable unowned properties landed on and not bought. Auction price: "
          "total paid at auctions / total list price of those properties.", ""]
    for key, title in (("eq3-3", "3 players against eq3 (home of the 3-player strategies)"),
                       ("eq4-4", "4 players against eq4 (home of the 4-player strategies)"),
                       ("eq3-4", "4 players against eq3"), ("eq4-3", "3 players against eq4"),
                       ("eq3-3-notrade", "3 players against eq3, no trading")):
        if key not in factorial:
            continue
        cell = factorial[key]["candidates"]
        L += [f"### {title}", "", "| Strategy | " + " | ".join(c[1] for c in stat_cols) + " |",
              "|---" * (len(stat_cols) + 1) + "|"]
        for name in focal:
            row = cell[name]
            vals = [fmt(row["norm"], 2)] + [fmt(row["seat"][k], d) for k, _, d in stat_cols[1:]]
            L.append(f"| {name} | " + " | ".join(vals) + " |")
        first = cell[next(iter(focal))]
        vals = ["–"] + [fmt(first["opponents"][k], d) for k, _, d in stat_cols[1:]]
        L.append("| *opponents* | " + " | ".join(vals) + " |")
        L += ["", f"Game length: {first['rounds']:.0f} rounds on average; "
              f"{100 * first['round_limit']:.0f}% of games reach the round limit.", ""]

    L += ["## C. Parameter swaps", "",
          f"{main3} (main strategy of eq3) and {main4} (main strategy of eq4), each with one "
          "parameter (or the pair cash_reserve + base_value) replaced by the other's value. "
          "Difference to the unchanged strategy (pts, paired, Holm-corrected over the "
          f"{len(SWAPS)} swaps of each strategy); {cfg['swap_games']} games per candidate.", "",
          f"| Parameter | {main3} value | {main4} value | " + " | ".join(
              f"{b} with the other's value, {k[-1]} players" for b in (main3, main4) for k in swap_results) + " |",
          "|---" * (3 + 2 * len(swap_results)) + "|"]
    pa, pb = params_dict(A), params_dict(B)
    pa[PAIR] = pb[PAIR] = None
    for p in SWAPS:
        cells = []
        for base in (main3, main4):
            for key in swap_results:
                r = swap_results[key]["rows"][f"{base}|{p}"]
                star = "*" if r["p_holm"] < 0.05 else ""
                cells.append(f"{100 * r['diff']:+.1f} [{100 * r['diff_ci'][0]:+.1f}, {100 * r['diff_ci'][1]:+.1f}]{star}")
        sig = lambda v: "–" if v is None else f"{v:.3g}"  # noqa: E731
        L.append(f"| {p} | {sig(pa[p])} | {sig(pb[p])} | " + " | ".join(cells) + " |")
    L += ["", "Unchanged strategies (win %): " + "; ".join(
        f"{b} {100 * swap_results[k]['rows'][b]['win_rate']:.1f} at {k[-1]} players"
        for b in (main3, main4) for k in swap_results) + ". * = Holm-corrected p < 0.05.", ""]
    L += ["Run time (s): " + ", ".join(f"{k} {v:.0f}" for k, v in timings.items())
          + f" on {workers} processes.", ""]
    with open(out("report.md"), "w") as f:
        f.write("\n".join(L))
    log(f"report written to {out('report.md')}")


if __name__ == "__main__":
    main()
