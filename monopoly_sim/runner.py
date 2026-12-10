"""Play many games, optionally on several processes.

Every game is fully described by a ``GameSpec`` (agents in seat order and a seed),
and agents reset their per-game state in ``new_game``, so the results do not depend
on the number of worker processes or on the order in which games finish.
"""
from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import partial
from typing import Dict, List, Optional, Sequence, Tuple

from .agents import Agent
from .engine import Game
from .rules import Rules


@dataclass(frozen=True)
class GameSpec:
    players: Tuple[Agent, ...]      # seat order
    seed: int


@dataclass(frozen=True)
class GameOutcome:
    shares: Tuple[float, ...]       # win share per seat: 1/k for each of k tied winners, else 0
    rounds: int
    end_reason: str
    stats: Dict[str, int]
    seat_stats: Tuple[Dict[str, int], ...] = ()     # per seat, see engine.SEAT_STATS


def play_game(spec: GameSpec, rules: Optional[Rules] = None) -> GameOutcome:
    result = Game(list(spec.players), rules, seed=spec.seed).play()
    share = 1.0 / len(result.winners)
    shares = tuple(share if seat in result.winners else 0.0 for seat in range(len(spec.players)))
    return GameOutcome(shares, result.rounds, result.end_reason, result.stats,
                       tuple(result.seat_stats))


def resolve_workers(workers: Optional[int]) -> int:
    """``None`` or 0 means one worker per CPU."""
    if not workers:
        return os.cpu_count() or 1
    return max(1, workers)


def play_games(specs: Sequence[GameSpec], rules: Optional[Rules] = None,
               workers: Optional[int] = 1) -> List[GameOutcome]:
    """Outcomes in the order of ``specs``."""
    specs = list(specs)
    for spec in specs:
        if len({id(p) for p in spec.players}) != len(spec.players):
            raise ValueError("each seat needs its own agent object")
    workers = resolve_workers(workers)
    if workers == 1 or len(specs) < 2:
        return [play_game(spec, rules) for spec in specs]
    chunksize = max(1, len(specs) // (workers * 16))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(partial(play_game, rules=rules), specs, chunksize=chunksize))
