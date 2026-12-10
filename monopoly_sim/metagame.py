"""Empirical game-theoretic analysis (EGTA) of a finite set of strategies.

The meta-game: each of N players picks one strategy from a finite set, and gets its
win share (1 for a sole winner, 1/k for each of k tied winners, 0 otherwise).
Seats are rotated, so the game is symmetric and a payoff depends only on the
multiset of strategies at the table (a *profile*). Payoffs are estimated by
simulation; then the empirical game is analysed:

* ``SymmetricGame.fitness``: expected payoff of each strategy when the other N-1
  players draw their strategies independently from a mixture ``x``.
* ``SymmetricGame.regret``: how much the best strategy gains over ``x`` itself
  (0 means ``x`` is a symmetric Nash equilibrium).
* ``SymmetricGame.replicator``: replicator dynamics, used to find equilibria.
* ``SymmetricGame.alpharank``: alpha-Rank, a ranking from the stationary distribution of
  an evolutionary process (one population of ``m`` individuals, Fermi selection of
  strength ``alpha``). For N players, the N-1 opponents of an individual are drawn
  without replacement from the rest of the population.

Win shares sum to 1 at every table, so the average payoff at any symmetric profile
is exactly 1/N.
"""
from __future__ import annotations

import gzip
import itertools
import json
import math
import random
import statistics
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from .agents import PARAM_NAMES, Params, StrategySpec, agent_from_spec
from .rules import Rules
from .runner import GameSpec, play_games

Profile = Tuple[int, ...]                  # sorted strategy indices, one per seat
Table = Dict[Profile, Dict[int, float]]    # profile -> {strategy: mean payoff}


def profiles(num_strategies: int, num_players: int) -> List[Profile]:
    return list(itertools.combinations_with_replacement(range(num_strategies), num_players))


# =========================================================================== estimation
@dataclass
class MetaGame:
    names: List[str]
    num_players: int
    # profile -> one row per game: payoff of each distinct strategy of the profile
    # (sorted by strategy index), averaged over the seats holding it.
    samples: Dict[Profile, List[Tuple[float, ...]]]
    seed: Optional[int] = None          # seed of the game seeds (needed to extend the game)

    @property
    def num_strategies(self) -> int:
        return len(self.names)

    @property
    def games_per_profile(self) -> int:
        return len(next(iter(self.samples.values())))

    def _summarise(self, rows_of) -> Table:
        out: Table = {}
        for prof, rows in self.samples.items():
            rows = rows_of(rows)
            out[prof] = {s: statistics.fmean(r[k] for r in rows)
                         for k, s in enumerate(sorted(set(prof)))}
        return out

    def table(self) -> Table:
        return self._summarise(lambda rows: rows)

    def stderr(self) -> Table:
        out: Table = {}
        for prof, rows in self.samples.items():
            n = len(rows)
            out[prof] = {s: (statistics.stdev(r[k] for r in rows) / math.sqrt(n) if n > 1 else 0.0)
                         for k, s in enumerate(sorted(set(prof)))}
        return out

    def bootstrap_table(self, rng: random.Random) -> Table:
        """Payoff table from resampled games. The same game indices are used for every
        profile, which keeps the common-random-number pairing between profiles."""
        n = self.games_per_profile
        idx = [rng.randrange(n) for _ in range(n)]
        return self._summarise(lambda rows: [rows[i] for i in idx])

    def game(self, table: Optional[Table] = None) -> "SymmetricGame":
        return SymmetricGame(table or self.table(), self.num_strategies, self.num_players)

    # -------------------------------------------------------------- persistence
    def save(self, path: str, strategies: Optional[Mapping[str, StrategySpec]] = None,
             rules: Optional[Rules] = None) -> None:
        data = {
            "names": self.names,
            "num_players": self.num_players,
            "seed": self.seed,
            "rules": rules.__dict__ if rules is not None else None,
            "strategies": {n: (dict(zip(PARAM_NAMES, s.as_vector())) if isinstance(s, Params) else s)
                           for n, s in (strategies or {}).items()},
            "samples": [{"profile": list(p), "rows": [[round(v, 6) for v in r] for r in rows]}
                        for p, rows in self.samples.items()],
        }
        opener = gzip.open if path.endswith(".gz") else open
        with opener(path, "wt") as f:
            json.dump(data, f)

    @classmethod
    def load(cls, path: str) -> "MetaGame":
        opener = gzip.open if path.endswith(".gz") else open
        with opener(path, "rt") as f:
            data = json.load(f)
        samples = {tuple(e["profile"]): [tuple(r) for r in e["rows"]] for e in data["samples"]}
        return cls(data["names"], data["num_players"], samples, data.get("seed"))


def load_strategies(path: str) -> Dict[str, StrategySpec]:
    """The strategies stored with a saved meta-game (presets and 'Random' by name)."""
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt") as f:
        data = json.load(f)
    return {n: (Params(*(v[k] for k in PARAM_NAMES)) if isinstance(v, dict) else v)
            for n, v in data["strategies"].items()}


def build_metagame(strategies: Mapping[str, StrategySpec], num_players: int = 3,
                   games_per_profile: int = 300, rules: Optional[Rules] = None, seed: int = 0,
                   workers: Optional[int] = 1, base: Optional[MetaGame] = None) -> MetaGame:
    """Simulate ``games_per_profile`` games for every profile. All profiles use the
    same list of game seeds (common random numbers), and seats rotate cyclically.

    With ``base`` (a meta-game of the first strategies of ``strategies``, built with the
    same seed and rules and at most ``games_per_profile`` games), only the missing games
    are simulated: every game of a profile with a new strategy, and the extra games of
    the old profiles. The result is the same as building everything again, because game
    ``g`` of a profile always uses the same seed and seating."""
    names = list(strategies)
    done = 0
    if base is not None:
        if (names[:len(base.names)] != base.names or base.num_players != num_players
                or base.games_per_profile > games_per_profile):
            raise ValueError("base must hold the first strategies, with the same players "
                             "and at most as many games")
        if base.seed is not None and base.seed != seed:
            raise ValueError(f"base was built with seed {base.seed}, not {seed}")
        done = base.games_per_profile
    rng = random.Random(seed)
    seeds = [rng.randrange(2 ** 32) for _ in range(games_per_profile)]
    specs: List[GameSpec] = []
    index: List[Tuple[Profile, Profile]] = []
    for prof in profiles(len(names), num_players):
        first = done if base is not None and prof in base.samples else 0
        for g in range(first, games_per_profile):
            game_seed = seeds[g]
            shift = g % num_players
            seating = prof[shift:] + prof[:shift]
            players = tuple(agent_from_spec(strategies[names[s]], names[s]) for s in seating)
            specs.append(GameSpec(players, game_seed))
            index.append((prof, seating))
    samples: Dict[Profile, List[Tuple[float, ...]]] = {
        p: (list(base.samples[p]) if base is not None and p in base.samples else [])
        for p in profiles(len(names), num_players)}
    for (prof, seating), out in zip(index, play_games(specs, rules, workers)):
        row = tuple(statistics.fmean(out.shares[k] for k, s in enumerate(seating) if s == d)
                    for d in sorted(set(prof)))
        samples[prof].append(row)
    return MetaGame(names, num_players, samples, seed)


# =========================================================================== analysis
def _multinomial(counts: Sequence[int]) -> int:
    out = math.factorial(sum(counts))
    for c in counts:
        out //= math.factorial(c)
    return out


def stationary_distribution(P: Sequence[Sequence[float]]) -> List[float]:
    """Stationary distribution of a Markov chain (rows of ``P`` are transition
    probabilities), by the Grassmann-Taksar-Heyman elimination, which only adds
    non-negative numbers and is numerically stable. The diagonal is not used. A state
    that cannot reach the states eliminated before it (an underflowed probability)
    is treated as leaving them with a negligible probability."""
    n = len(P)
    A = [list(map(float, row)) for row in P]
    for k in range(n - 1, 0, -1):
        s = sum(A[k][j] for j in range(k))
        if s <= 0.0:
            s = 1e-300
        for i in range(k):
            A[i][k] /= s
        for i in range(k):
            a = A[i][k]
            if a:
                row_i, row_k = A[i], A[k]
                for j in range(k):
                    row_i[j] += a * row_k[j]
    pi = [0.0] * n
    pi[0] = 1.0
    for k in range(1, n):
        pi[k] = sum(pi[i] * A[i][k] for i in range(k))
    total = sum(pi)
    return [p / total for p in pi]


class SymmetricGame:
    def __init__(self, table: Table, num_strategies: int, num_players: int):
        self.S, self.N, self.u = num_strategies, num_players, table
        missing = [p for p in profiles(num_strategies, num_players) if p not in table]
        if missing:
            raise ValueError(f"payoff table is missing {len(missing)} profiles, e.g. {missing[0]}")
        # Opponent multisets with their multinomial coefficients, and for each focal
        # strategy the profile key of the full table.
        self._opp = []
        for opp in itertools.combinations_with_replacement(range(num_strategies), num_players - 1):
            coef = _multinomial(list(Counter(opp).values()))
            keys = [tuple(sorted(opp + (i,))) for i in range(num_strategies)]
            self._opp.append((opp, coef, keys))

    def payoff(self, strategy: int, opponents: Sequence[int]) -> float:
        return self.u[tuple(sorted(tuple(opponents) + (strategy,)))][strategy]

    def fitness(self, x: Sequence[float]) -> List[float]:
        """Expected payoff of each pure strategy against N-1 opponents drawn from ``x``."""
        f = [0.0] * self.S
        for opp, coef, keys in self._opp:
            w = float(coef)
            for j in opp:
                w *= x[j]
            if w == 0.0:
                continue
            for i in range(self.S):
                f[i] += w * self.u[keys[i]][i]
        return f

    def regret(self, x: Sequence[float]) -> float:
        """max_i fitness_i(x) - average fitness of x (>= 0; 0 at a symmetric Nash equilibrium)."""
        f = self.fitness(x)
        return max(f) - sum(a * b for a, b in zip(x, f))

    def pure_regret(self, s: int) -> float:
        """Gain from the best deviation when everyone else plays ``s``."""
        x = [0.0] * self.S
        x[s] = 1.0
        return self.regret(x)

    def replicator(self, x0: Optional[Sequence[float]] = None, steps: int = 20000,
                   dt: float = 1.0, tol: float = 1e-10) -> List[float]:
        """Discrete-time replicator dynamics x_i <- x_i (1 + dt (f_i - f_avg)) from ``x0``
        (uniform by default) until the largest change is below ``tol``."""
        x = list(x0) if x0 is not None else [1.0] * self.S
        total = sum(x)
        x = [v / total for v in x]
        for _ in range(steps):
            f = self.fitness(x)
            avg = sum(a * b for a, b in zip(x, f))
            new = [xi * (1.0 + dt * (fi - avg)) for xi, fi in zip(x, f)]
            total = sum(new)
            new = [v / total for v in new]
            done = max(abs(a - b) for a, b in zip(new, x)) < tol
            x = new
            if done:
                break
        return x

    def alpharank(self, alpha: float = 50.0, population: int = 50) -> List[float]:
        """alpha-Rank mass of each strategy (single population of size ``population``)."""
        S, N, m = self.S, self.N, population
        if S < 2:
            return [1.0] * S
        if m < N:
            raise ValueError("population must be at least the number of players")
        others, draws = m - 1, N - 1
        hyper: Dict[int, List[float]] = {}

        def opp_probs(nb: int) -> List[float]:
            # P(t of the N-1 opponents are "b") drawing from m-1 others of which nb are b.
            if nb not in hyper:
                total = math.comb(others, draws)
                hyper[nb] = [math.comb(nb, t) * math.comb(others - nb, draws - t) / total
                             for t in range(draws + 1)]
            return hyper[nb]

        def focal(a: int, b: int, nb: int) -> float:
            return sum(p * self.u[tuple(sorted((a,) * (N - t) + (b,) * t))][a]
                       for t, p in enumerate(opp_probs(nb)) if p)

        eta = 1.0 / (S - 1)
        P = [[0.0] * S for _ in range(S)]
        for r in range(S):
            for v in range(S):
                if v == r:
                    continue
                # Fixation probability of one mutant v in a population of r (Moran process):
                # 1 / (1 + sum_l prod_{k<=l} exp(-alpha (f_v(k) - f_r(k)))), k = number of mutants.
                acc, logs = 0.0, [0.0]
                for k in range(1, m):
                    acc -= alpha * (focal(v, r, m - k) - focal(r, v, k))
                    logs.append(acc)
                top = max(logs)
                log_denominator = top + math.log(sum(math.exp(t - top) for t in logs))
                P[r][v] = eta * math.exp(-log_denominator)
            P[r][r] = max(0.0, 1.0 - sum(P[r]))
        return stationary_distribution(P)


# =========================================================================== reports
@dataclass
class Analysis:
    names: List[str]
    vs_uniform: List[float]                    # fitness against the uniform mixture
    vs_uniform_ci: List[Tuple[float, float]]
    alpharank: List[float]
    alpharank_ci: List[Tuple[float, float]]
    alpharank_top: List[float]                 # share of bootstrap samples where ranked first
    pure_regret: List[float]
    equilibria: List[Tuple[List[float], float]]  # (mixture, regret), distinct replicator end points
    alpha: float
    population: int
    bootstrap: int

    def to_dict(self) -> dict:
        return {
            "alpha": self.alpha, "population": self.population, "bootstrap": self.bootstrap,
            "strategies": [
                {"name": n, "vs_uniform": self.vs_uniform[i], "vs_uniform_ci": self.vs_uniform_ci[i],
                 "alpharank": self.alpharank[i], "alpharank_ci": self.alpharank_ci[i],
                 "alpharank_top": self.alpharank_top[i], "pure_regret": self.pure_regret[i]}
                for i, n in enumerate(self.names)],
            "equilibria": [{"mixture": {self.names[i]: x for i, x in enumerate(mix) if x > 1e-4},
                            "regret": reg} for mix, reg in self.equilibria],
        }


def analyse(meta: MetaGame, alpha: float = 50.0, population: int = 50, bootstrap: int = 200,
            replicator_starts: int = 10, seed: int = 0) -> Analysis:
    from .stats import percentile

    rng = random.Random(seed)
    S = meta.num_strategies
    game = meta.game()
    uniform = [1.0 / S] * S
    vs_uniform = game.fitness(uniform)
    ranks = game.alpharank(alpha, population)

    boot_fit: List[List[float]] = []
    boot_rank: List[List[float]] = []
    for _ in range(bootstrap):
        g = meta.game(meta.bootstrap_table(rng))
        boot_fit.append(g.fitness(uniform))
        boot_rank.append(g.alpharank(alpha, population))

    def ci(samples, i):
        if not samples:
            return (float("nan"), float("nan"))
        col = [s[i] for s in samples]
        return (percentile(col, 2.5), percentile(col, 97.5))

    top = [0.0] * S
    for r in boot_rank:
        top[max(range(S), key=lambda i: r[i])] += 1.0 / len(boot_rank)

    starts = [uniform] + [[rng.random() for _ in range(S)] for _ in range(replicator_starts - 1)]
    equilibria: List[Tuple[List[float], float]] = []
    for x0 in starts:
        x = game.replicator(x0)
        if all(max(abs(a - b) for a, b in zip(x, e)) > 1e-3 for e, _ in equilibria):
            equilibria.append((x, game.regret(x)))

    return Analysis(meta.names, vs_uniform, [ci(boot_fit, i) for i in range(S)],
                    ranks, [ci(boot_rank, i) for i in range(S)], top,
                    [game.pure_regret(s) for s in range(S)], equilibria,
                    alpha, population, bootstrap)
