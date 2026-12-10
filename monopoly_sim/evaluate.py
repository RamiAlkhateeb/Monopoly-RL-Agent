"""Evaluate candidate strategies against a pool of opponents, with paired comparisons.

Every candidate plays the *same* games: the same seeds, the same seat and the same
opponents (common random numbers). Differences between candidates are then tested
with a paired test, and p-values for several comparisons are Holm-corrected.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from .agents import StrategySpec, agent_from_spec, random_params
from .rules import Rules
from .runner import GameOutcome, GameSpec, play_games
from .stats import Comparison, holm, paired_comparison, wilson_interval


@dataclass(frozen=True)
class Setup:
    """One evaluation game: where the candidate sits, who the opponents are, the seed."""
    seat: int
    opponents: Tuple[str, ...]      # opponent strategy names for the other seats, in seat order
    seed: int


def make_setups(opponent_names: Sequence[str], weights: Optional[Sequence[float]],
                num_players: int, games: int, rng: random.Random) -> List[Setup]:
    """Opponents drawn independently from the pool for every game; the candidate's
    seat cycles through all seats."""
    return [Setup(g % num_players,
                  tuple(rng.choices(opponent_names, weights=weights, k=num_players - 1)),
                  rng.randrange(2 ** 32))
            for g in range(games)]


def specs_for(candidate: StrategySpec, candidate_name: str, setups: Sequence[Setup],
              opponents: Mapping[str, StrategySpec]) -> List[GameSpec]:
    specs = []
    for st in setups:
        players = [agent_from_spec(opponents[n], n) for n in st.opponents]
        players.insert(st.seat, agent_from_spec(candidate, candidate_name))
        specs.append(GameSpec(tuple(players), st.seed))
    return specs


@dataclass
class Evaluation:
    names: List[str]
    shares: Dict[str, List[float]]          # per game, same games for every candidate
    num_players: int
    setups: List[Setup] = field(default_factory=list)
    outcomes: Dict[str, List[GameOutcome]] = field(default_factory=dict)  # with keep_outcomes

    @property
    def games(self) -> int:
        return len(next(iter(self.shares.values())))

    def win_rate(self, name: str) -> float:
        return sum(self.shares[name]) / self.games

    def interval(self, name: str) -> Tuple[float, float]:
        return wilson_interval(sum(self.shares[name]), self.games)

    def compare(self, a: str, b: str) -> Comparison:
        return paired_comparison(self.shares[a], self.shares[b])

    def versus(self, baseline: str) -> Dict[str, Tuple[Comparison, float]]:
        """Each other candidate against ``baseline``: (comparison, Holm-adjusted p)."""
        others = [n for n in self.names if n != baseline]
        comps = [self.compare(n, baseline) for n in others]
        adjusted = holm([c.p_value for c in comps])
        return {n: (c, p) for n, c, p in zip(others, comps, adjusted)}

    def table(self, baseline: Optional[str] = None) -> str:
        fair = 1.0 / self.num_players
        head = f"{'candidate':<14}{'win rate':>9}   95% CI          "
        if baseline:
            head += f"diff vs {baseline:<10} 95% CI            p (Holm)"
        lines = [head]
        cmp = self.versus(baseline) if baseline else {}
        for n in sorted(self.names, key=self.win_rate, reverse=True):
            lo, hi = self.interval(n)
            row = f"{n:<14}{100 * self.win_rate(n):>8.1f}%   [{100 * lo:4.1f}, {100 * hi:4.1f}]    "
            if n in cmp:
                c, p = cmp[n]
                row += (f"{100 * c.diff:+8.1f} pts        [{100 * c.low:+5.1f}, {100 * c.high:+5.1f}]"
                        f"     {p:.2g}")
            lines.append(row)
        lines.append(f"(games per candidate: {self.games}; a fair share is {100 * fair:.1f}%)")
        return "\n".join(lines)


def evaluate(candidates: Mapping[str, StrategySpec], opponents: Mapping[str, StrategySpec],
             weights: Optional[Sequence[float]] = None, num_players: int = 3, games: int = 2000,
             rules: Optional[Rules] = None, seed: int = 0,
             workers: Optional[int] = 1, keep_outcomes: bool = False) -> Evaluation:
    """Every candidate plays ``games`` games, the same ones, against opponents drawn
    from ``opponents`` (with ``weights``, uniform by default). With ``keep_outcomes``
    the full outcome of every game (including per-seat statistics) is kept."""
    rng = random.Random(seed)
    setups = make_setups(list(opponents), weights, num_players, games, rng)
    names = list(candidates)
    specs: List[GameSpec] = []
    for n in names:
        specs.extend(specs_for(candidates[n], n, setups, opponents))
    outcomes = play_games(specs, rules, workers)
    shares: Dict[str, List[float]] = {}
    kept: Dict[str, List[GameOutcome]] = {}
    for k, n in enumerate(names):
        chunk = outcomes[k * games:(k + 1) * games]
        shares[n] = [out.shares[st.seat] for st, out in zip(setups, chunk)]
        if keep_outcomes:
            kept[n] = chunk
    return Evaluation(names, shares, num_players, setups, kept)


def holdout_pool(size: int = 30, seed: int = 12345, include_random: bool = True,
                 prefix: str = "H") -> Dict[str, StrategySpec]:
    """A pool of random strategies: parameter vectors drawn uniformly from PARAM_BOUNDS
    (named H00, H01, ... with the default prefix) plus, optionally, the random agent.
    Used with a seed never used for tuning, it is a held-out pool."""
    rng = random.Random(seed)
    pool: Dict[str, StrategySpec] = {f"{prefix}{i:02d}": random_params(rng) for i in range(size)}
    if include_random:
        pool["Random"] = "Random"
    return pool
