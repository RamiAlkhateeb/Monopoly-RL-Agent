"""Tune ParametricAgent parameters as a best response to a pool of opponents.

Search method: the cross-entropy method with a diagonal Gaussian on the unit cube
(see ``params_from_unit``). Each generation samples candidates, scores them by win
share, and moves the Gaussian towards the best ones. The current mean is always one
of the candidates, so its score traces the progress of the search.

Noise control: all candidates of a generation play the same games (same seeds,
seats and opponents), so they are ranked on equal luck; every generation uses new
games, so the search cannot overfit a fixed set of seeds.
"""
from __future__ import annotations

import random
import statistics
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Mapping, Optional, Sequence

from .agents import PARAM_NAMES, Params, StrategySpec, params_from_unit, params_to_unit
from .evaluate import make_setups, specs_for
from .rules import Rules
from .runner import play_games


class CrossEntropySearch:
    """Maximise a noisy function on [0, 1]^d. Call ``ask`` for candidates, then
    ``tell`` their scores."""

    def __init__(self, dim: int, rng: random.Random, population: int = 20, elite: int = 5,
                 mean: Optional[Sequence[float]] = None, std: float = 0.25,
                 min_std: float = 0.03, smoothing: float = 0.7):
        if not 1 <= elite <= population:
            raise ValueError("need 1 <= elite <= population")
        self.dim, self.rng = dim, rng
        self.population, self.elite = population, elite
        self.mean = list(mean) if mean is not None else [0.5] * dim
        self.std = [std] * dim
        self.min_std, self.smoothing = min_std, smoothing
        self._asked: List[List[float]] = []

    def ask(self) -> List[List[float]]:
        """``population`` points; the first is the current mean."""
        pts = [self.mean[:]]
        while len(pts) < self.population:
            pts.append([min(1.0, max(0.0, self.rng.gauss(m, s)))
                        for m, s in zip(self.mean, self.std)])
        self._asked = pts
        return [p[:] for p in pts]

    def tell(self, scores: Sequence[float]) -> None:
        if len(scores) != len(self._asked):
            raise ValueError("one score per asked point")
        order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        best = [self._asked[i] for i in order[:self.elite]]
        a = self.smoothing
        for d in range(self.dim):
            col = [p[d] for p in best]
            m = statistics.fmean(col)
            s = statistics.pstdev(col)
            self.mean[d] = a * m + (1 - a) * self.mean[d]
            self.std[d] = max(self.min_std, a * s + (1 - a) * self.std[d])


@dataclass
class Generation:
    index: int
    mean: Params                 # search mean at the start of the generation
    std: List[float]             # unit-cube standard deviations
    mean_score: float            # win share of the mean (candidate 0)
    best_score: float
    average_score: float


@dataclass
class TuneResult:
    params: Params
    history: List[Generation] = field(default_factory=list)

    def to_dict(self) -> dict:
        def p2d(p: Params) -> Dict[str, float]:
            return dict(zip(PARAM_NAMES, p.as_vector()))
        return {"params": p2d(self.params),
                "history": [{"generation": g.index, "mean": p2d(g.mean), "std": g.std,
                             "mean_score": g.mean_score, "best_score": g.best_score,
                             "average_score": g.average_score} for g in self.history]}

    @classmethod
    def from_dict(cls, data: dict) -> "TuneResult":
        def d2p(d: Mapping[str, float]) -> Params:
            return Params(*(d[n] for n in PARAM_NAMES))
        return cls(d2p(data["params"]),
                   [Generation(h["generation"], d2p(h["mean"]), list(h["std"]), h["mean_score"],
                               h["best_score"], h["average_score"]) for h in data["history"]])


def tune(opponents: Mapping[str, StrategySpec], weights: Optional[Sequence[float]] = None,
         num_players: int = 3, generations: int = 20, population: int = 20, elite: int = 5,
         games: int = 200, init: Optional[Params] = None, init_std: float = 0.25,
         min_std: float = 0.03, smoothing: float = 0.7, rules: Optional[Rules] = None,
         seed: int = 0, workers: Optional[int] = 1,
         log: Optional[Callable[[str], None]] = None) -> TuneResult:
    """Best response to opponents drawn from ``opponents`` (with ``weights``)."""
    rng = random.Random(seed)
    search = CrossEntropySearch(len(PARAM_NAMES), random.Random(rng.randrange(2 ** 32)),
                                population, elite,
                                params_to_unit(init) if init is not None else None,
                                init_std, min_std, smoothing)
    names = list(opponents)
    history: List[Generation] = []
    for gen in range(generations):
        mean_params = params_from_unit(search.mean)
        std = search.std[:]
        points = search.ask()
        setups = make_setups(names, weights, num_players, games, rng)
        specs = []
        for pt in points:
            specs.extend(specs_for(params_from_unit(pt), "Candidate", setups, opponents))
        outcomes = play_games(specs, rules, workers)
        scores = []
        for k in range(len(points)):
            chunk = outcomes[k * games:(k + 1) * games]
            scores.append(statistics.fmean(out.shares[st.seat] for st, out in zip(setups, chunk)))
        search.tell(scores)
        g = Generation(gen, mean_params, std, scores[0], max(scores), statistics.fmean(scores))
        history.append(g)
        if log:
            log(f"generation {gen:3d}: mean {100 * g.mean_score:5.1f}%  best {100 * g.best_score:5.1f}%"
                f"  average {100 * g.average_score:5.1f}%  std {statistics.fmean(std):.3f}")
    return TuneResult(params_from_unit(search.mean), history)
