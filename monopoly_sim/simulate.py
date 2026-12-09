"""Run many seeded games and report win rates with 95% confidence intervals.

Example:
    python -m monopoly_sim --board classic --games 2000 \
        --players Optimal,Good,Greedy --seed 1
"""
from __future__ import annotations

import argparse
import math
import random
import statistics
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .engine import Game, GameResult
from .rules import Rules
from .strategy import THESIS_STRATEGIES, Player, thesis_players


def wilson_interval(successes: float, n: int, z: float = 1.96) -> Tuple[float, float]:
    """Wilson score interval for a binomial proportion (fractional successes allowed)."""
    if n <= 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


@dataclass
class TournamentResult:
    names: List[str]
    games: int
    wins: Dict[str, float]                 # ties split equally between winners
    games_played: Dict[str, int]
    tied_games: int
    end_reasons: Counter
    rounds: List[int]
    stats: Counter = field(default_factory=Counter)

    def win_rate(self, name: str) -> float:
        return self.wins[name] / self.games_played[name]

    def interval(self, name: str) -> Tuple[float, float]:
        return wilson_interval(self.wins[name], self.games_played[name])

    def table(self) -> str:
        lines = [f"{'player':<16}{'games':>7}{'wins':>9}{'win rate':>10}   95% CI"]
        for name in sorted(self.names, key=self.win_rate, reverse=True):
            lo, hi = self.interval(name)
            lines.append(f"{name:<16}{self.games_played[name]:>7}{self.wins[name]:>9.1f}"
                         f"{100 * self.win_rate(name):>9.1f}%   [{100 * lo:.1f}%, {100 * hi:.1f}%]")
        return "\n".join(lines)

    def summary(self) -> str:
        per_game = {k: v / self.games for k, v in sorted(self.stats.items())}
        lines = [
            f"games: {self.games}, tied games: {self.tied_games}",
            "end reasons: " + ", ".join(f"{k}={v}" for k, v in self.end_reasons.most_common()),
            f"rounds: mean {statistics.mean(self.rounds):.1f}, median {statistics.median(self.rounds)}",
            "per game: " + ", ".join(f"{k}={v:.2f}" for k, v in per_game.items()),
        ]
        return "\n".join(lines)


def run_tournament(players: Sequence[Player], n_games: int, rules: Optional[Rules] = None,
                   seed: int = 0) -> TournamentResult:
    """All ``players`` sit at every game. Seats rotate cyclically, so with ``n_games``
    a multiple of the number of players everyone sits in every seat equally often.
    Each game gets its own seed drawn from ``seed``, so runs are reproducible."""
    names = [p.name for p in players]
    if len(set(names)) != len(names):
        raise ValueError("player names must be unique")
    rng = random.Random(seed)
    wins: Dict[str, float] = {n: 0.0 for n in names}
    played: Dict[str, int] = {n: 0 for n in names}
    end_reasons: Counter = Counter()
    stats: Counter = Counter()
    rounds: List[int] = []
    tied = 0
    k = len(players)
    for g in range(n_games):
        shift = g % k
        seated = list(players[shift:]) + list(players[:shift])
        result: GameResult = Game(seated, rules, seed=rng.randrange(2 ** 32)).play()
        for p in seated:
            played[p.name] += 1
        share = 1.0 / len(result.winners)
        if len(result.winners) > 1:
            tied += 1
        for name in result.winner_names:
            wins[name] += share
        end_reasons[result.end_reason] += 1
        rounds.append(result.rounds)
        stats.update(result.stats)
    return TournamentResult(names, n_games, wins, played, tied, end_reasons, rounds, stats)


def main(argv: Optional[Sequence[str]] = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--board", choices=["small", "classic"], default="small")
    ap.add_argument("--players", default="Optimal,Good,Greedy",
                    help="comma-separated names from: " + ", ".join(THESIS_STRATEGIES))
    ap.add_argument("--games", type=int, default=1200)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-rounds", type=int, default=None)
    ap.add_argument("--end-on-first-bankruptcy", action="store_true")
    ap.add_argument("--no-trading", action="store_true")
    ap.add_argument("--show-game", action="store_true",
                    help="print the log of a single game (with --seed) instead of a tournament")
    args = ap.parse_args(argv)

    rules = Rules.classic() if args.board == "classic" else Rules.small()
    overrides = {}
    if args.max_rounds is not None:
        overrides["max_rounds"] = args.max_rounds
    if args.end_on_first_bankruptcy:
        overrides["end_on_first_bankruptcy"] = True
    if args.no_trading:
        overrides["trading"] = False
    rules = rules.replace(**overrides)
    players = thesis_players([n.strip() for n in args.players.split(",") if n.strip()])

    if args.show_game:
        Game(players, rules, seed=args.seed, log=print).play()
        return

    result = run_tournament(players, args.games, rules, seed=args.seed)
    print(f"rules: {rules}")
    print(result.table())
    print(result.summary())


if __name__ == "__main__":
    main()
