"""Heuristic strategies: the 8-parameter evaluation function of the thesis.

The heuristic and its parameters come from the Leodopoly framework the thesis
code was built on (see the README). The value of a state for a player is

    money
    + rent_mult           * (total rent of own properties)
    - opponent_money_mult * (sum of opponents' money)
    - opponent_rent_mult  * (sum of opponents' total rent)
    - jeopardy_aversion   * jeopardy
    - reserve_penalty       if money < reserve

``buy_margin`` / ``sell_margin`` are the heuristic gains a player requires
before paying for / selling a property in a trade (``buy_margin`` is also used
for building houses).
"""
from __future__ import annotations

from dataclasses import astuple, dataclass
from typing import Dict, List, Sequence

FACTOR_NAMES = (
    "rent_mult", "opponent_money_mult", "opponent_rent_mult", "buy_margin",
    "sell_margin", "reserve", "reserve_penalty", "jeopardy_aversion",
)


@dataclass(frozen=True)
class Strategy:
    rent_mult: float
    opponent_money_mult: float
    opponent_rent_mult: float
    buy_margin: float
    sell_margin: float
    reserve: float
    reserve_penalty: float
    jeopardy_aversion: float

    @classmethod
    def from_factors(cls, factors: Sequence[float]) -> "Strategy":
        if len(factors) != len(FACTOR_NAMES):
            raise ValueError(f"expected {len(FACTOR_NAMES)} factors, got {len(factors)}")
        return cls(*factors)

    def factors(self) -> List[float]:
        return list(astuple(self))

    def heuristic(self, state, seat: int) -> float:
        money = state.money[seat]
        value = money
        rents = totals = None
        if self.rent_mult or self.opponent_rent_mult or self.jeopardy_aversion:
            rents = state.property_rents()
            totals = state.total_rents(rents)
        if self.rent_mult:
            value += totals[seat] * self.rent_mult
        if self.opponent_money_mult or self.opponent_rent_mult:
            opps = state.opponents(seat)
            if self.opponent_money_mult:
                value -= sum(state.money[o] for o in opps) * self.opponent_money_mult
            if self.opponent_rent_mult:
                value -= sum(totals[o] for o in opps) * self.opponent_rent_mult
        if self.jeopardy_aversion:
            value -= state.jeopardy(seat, rents) * self.jeopardy_aversion
        if money < self.reserve:
            value -= self.reserve_penalty
        return value


@dataclass(frozen=True)
class Player:
    name: str
    strategy: Strategy


# The eight strategies of Table 6-3 of the thesis, with the values the thesis code
# actually ran. Table 6-3 prints bm = sm = 10 for Newbie2 and Newbie3, the code has
# 15 and 20.
THESIS_STRATEGIES: Dict[str, Strategy] = {
    "Tight": Strategy(0, 1, 2, 10, 5, 500, 1000, 10000),
    "Greedy": Strategy(3, 0, 2, 50, 50, 0, 1200, 20000),
    "Irrational": Strategy(0, 0, 0, 0, 0, 0, 0, 0),
    "Newbie1": Strategy(3, 0, 3, 10, 10, 100, 500, 10000),
    "Newbie2": Strategy(2, 2, 3, 15, 15, 300, 500, 10000),
    "Newbie3": Strategy(9, 0, 1, 20, 20, 0, 900, 20000),
    "Good": Strategy(3, 0, 0, 25, 25, 0, 1000, 20000),
    "Optimal": Strategy(3, 0, 1, 10, 10, 0, 900, 20000),
}


def thesis_players(names: Sequence[str] = ()) -> List[Player]:
    names = list(names) or list(THESIS_STRATEGIES)
    unknown = [n for n in names if n not in THESIS_STRATEGIES]
    if unknown:
        raise ValueError(f"unknown strategies {unknown}; choose from {list(THESIS_STRATEGIES)}")
    return [Player(n, THESIS_STRATEGIES[n]) for n in names]
