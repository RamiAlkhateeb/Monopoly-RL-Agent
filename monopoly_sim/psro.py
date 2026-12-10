"""Policy-space response oracles (PSRO) over ParametricAgent strategies.

Start from a meta-game of a set of strategies, then repeat:

1. solve the meta-game: a symmetric equilibrium mixture ``x`` (replicator dynamics
   from the uniform mixture);
2. find a best response to ``x``: tune the 7 parameters against opponents drawn
   from ``x``, starting from the strategy that does best against ``x``;
3. add the response to the set and simulate only the new profiles.

Progress measure: after adding the response, ``max_i fitness_i(x) - 1/N`` is how much
the old mixture can be exploited by a strategy of the larger set. It is a lower bound
on the true exploitability (only strategies in the set are tried) and should shrink
over the iterations.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Mapping, Optional, Tuple

from .agents import PARAM_NAMES, PRESETS, Params, StrategySpec
from .evaluate import Evaluation, evaluate
from .metagame import MetaGame, SymmetricGame, build_metagame
from .rules import Rules
from .stats import percentile
from .tuning import TuneResult, tune


def solve(game: SymmetricGame, floor: float = 1e-3) -> List[float]:
    """Equilibrium mixture by replicator dynamics from the uniform mixture; weights
    below ``floor`` are set to 0."""
    x = game.replicator()
    x = [v if v >= floor else 0.0 for v in x]
    total = sum(x)
    return [v / total for v in x]


def as_params(spec: StrategySpec) -> Optional[Params]:
    if isinstance(spec, Params):
        return spec
    return PRESETS.get(spec) if isinstance(spec, str) else None


@dataclass
class PSROStep:
    iteration: int
    names: List[str]                         # strategies before the step
    mixture: List[float]                     # equilibrium mixture over ``names``
    regret: float                            # regret of the mixture before the step (~0)
    start: str                               # strategy the search started from
    response_name: str
    response: Params
    response_gain: float                     # fitness of the response vs mixture - 1/N
    response_gain_ci: Tuple[float, float]
    improvement: float                       # response minus the best old strategy, vs mixture
    improvement_ci: Tuple[float, float]
    exploitability: float                    # max_i fitness_i(mixture) - 1/N with the response
    tuning: TuneResult = field(repr=False, default=None)

    def to_dict(self) -> dict:
        return {
            "iteration": self.iteration,
            "mixture": {n: w for n, w in zip(self.names, self.mixture) if w > 0},
            "regret": self.regret, "start": self.start,
            "response_name": self.response_name,
            "response": dict(zip(PARAM_NAMES, self.response.as_vector())),
            "response_gain": self.response_gain, "response_gain_ci": list(self.response_gain_ci),
            "improvement": self.improvement, "improvement_ci": list(self.improvement_ci),
            "exploitability": self.exploitability,
            "tuning": self.tuning.to_dict() if self.tuning else None,
        }

    @classmethod
    def from_dict(cls, d: dict, names: List[str]) -> "PSROStep":
        mix = [d["mixture"].get(n, 0.0) for n in names]
        return cls(d["iteration"], names, mix, d["regret"], d["start"], d["response_name"],
                   Params(*(d["response"][k] for k in PARAM_NAMES)), d["response_gain"],
                   tuple(d["response_gain_ci"]), d["improvement"], tuple(d["improvement_ci"]),
                   d["exploitability"], TuneResult.from_dict(d["tuning"]) if d.get("tuning") else None)


def psro(strategies: Mapping[str, StrategySpec], meta: MetaGame, iterations: int,
         tune_options: Optional[dict] = None, rules: Optional[Rules] = None, seed: int = 0,
         workers: Optional[int] = 1, bootstrap: int = 100, prefix: str = "PSRO-",
         first_index: int = 1, log: Optional[Callable[[str], None]] = None,
         on_step: Optional[Callable[[Dict[str, StrategySpec], MetaGame, "PSROStep"], None]] = None,
         ) -> Tuple[Dict[str, StrategySpec], MetaGame, List[PSROStep]]:
    """Run ``iterations`` PSRO steps from ``meta`` (a meta-game of ``strategies``, with
    its seed set). ``tune_options`` go to ``tune`` (generations, population, ...).
    ``on_step`` is called after every step, e.g. to save progress. Each iteration's
    randomness depends only on ``seed`` and its number, so a run resumed from saved
    steps (``first_index`` > 1) gives the same result as an uninterrupted one."""
    if meta.seed is None:
        raise ValueError("the meta-game needs its seed to be extended")
    strategies = dict(strategies)
    if list(strategies) != meta.names:
        raise ValueError("strategies must match the meta-game, in order")
    options = dict(tune_options or {})
    n_players = meta.num_players
    fair = 1.0 / n_players
    steps: List[PSROStep] = []
    for it in range(first_index, first_index + iterations):
        rng = random.Random(f"psro-{seed}-{it}")
        names = list(strategies)
        game = meta.game()
        x = solve(game)
        regret = game.regret(x)
        fit = game.fitness(x)
        best = max(range(len(names)), key=lambda i: fit[i])
        opponents = {n: strategies[n] for n, w in zip(names, x) if w > 0}
        weights = [w for w in x if w > 0]
        if log:
            log(f"[PSRO {it}] mixture: " + ", ".join(
                f"{n} {100 * w:.1f}%" for n, w in zip(names, x) if w > 0)
                + f"; best response search starts from {names[best]}")
        result = tune(opponents, weights, n_players, init=as_params(strategies[names[best]]),
                      rules=rules, seed=rng.randrange(2 ** 32), workers=workers, log=log, **options)
        name = f"{prefix}{it}"
        strategies[name] = result.params
        meta = build_metagame(strategies, n_players, meta.games_per_profile, rules, meta.seed,
                              workers, base=meta)
        xe = x + [0.0]
        new = meta.game()
        fe = new.fitness(xe)
        gains, improvements = [], []
        boot_rng = random.Random(rng.randrange(2 ** 32))
        for _ in range(bootstrap):
            fb = SymmetricGame(meta.bootstrap_table(boot_rng), len(strategies), n_players).fitness(xe)
            gains.append(fb[-1] - fair)
            improvements.append(fb[-1] - fb[best])

        def ci(values):
            if not values:
                return (float("nan"), float("nan"))
            return (percentile(values, 2.5), percentile(values, 97.5))

        step = PSROStep(it, names, x, regret, names[best], name, result.params,
                        fe[-1] - fair, ci(gains), fe[-1] - fe[best], ci(improvements),
                        max(fe) - fair, result)
        steps.append(step)
        if log:
            log(f"[PSRO {it}] {name}: gain vs mixture {100 * step.response_gain:+.1f} pts, "
                f"over {names[best]} {100 * step.improvement:+.1f} pts "
                f"[{100 * step.improvement_ci[0]:+.1f}, {100 * step.improvement_ci[1]:+.1f}]")
        if on_step:
            on_step(dict(strategies), meta, step)
    return strategies, meta, steps


def exploitability_check(strategies: Mapping[str, StrategySpec], mixture: Mapping[str, float],
                         num_players: int, tune_options: Optional[dict] = None, games: int = 10000,
                         rules: Optional[Rules] = None, seed: int = 0, workers: Optional[int] = 1,
                         log: Optional[Callable[[str], None]] = None) -> Tuple[TuneResult, Evaluation]:
    """A fresh best response to ``mixture`` (weights by strategy name), tuned as in a PSRO
    step from the strategy with the largest weight, then evaluated against the mixture in
    ``games`` games, together with the mixture's own strategies (candidate "Response").

    The response's win share minus 1/N estimates how much the mixture can be exploited,
    with much less noise than the meta-game estimate of a PSRO step. It is still a lower
    bound on the exploitability: the search may miss better responses."""
    support = {n: w for n, w in mixture.items() if w > 0}
    opponents = {n: strategies[n] for n in support}
    weights = list(support.values())
    start = max(support, key=support.get)
    rng = random.Random(f"check-{seed}")
    result = tune(opponents, weights, num_players, init=as_params(strategies[start]), rules=rules,
                  seed=rng.randrange(2 ** 32), workers=workers, log=log, **dict(tune_options or {}))
    candidates = {"Response": result.params, **opponents}
    ev = evaluate(candidates, opponents, weights, num_players, games, rules,
                  seed=rng.randrange(2 ** 32), workers=workers)
    return result, ev


def mixture_summary(names: List[str], x: List[float], threshold: float = 0.01) -> str:
    return ", ".join(f"{names[i]} {100 * w:.1f}%" for i, w in
                     sorted(enumerate(x), key=lambda t: -t[1]) if w >= threshold)
