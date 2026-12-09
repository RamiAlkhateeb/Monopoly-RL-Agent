"""Game rules as one immutable configuration object.

``Rules()`` is the standard game. Fields can be changed for rule variants, e.g.
``Rules(max_rounds=100, trading=False)``.
"""
from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Rules:
    start_money: int = 1500
    go_salary: int = 200
    max_rounds: int = 200          # after this, the highest net worth wins
    jail_fine: int = 50
    max_jail_turns: int = 3        # failed double attempts before the fine is forced
    cards: bool = True             # chance / community squares draw cards
    trading: bool = True
    trade_proposals_per_turn: int = 1
    auction_increment: int = 10    # also the minimum opening bid
    unmortgage_interest: float = 0.10
    end_on_first_bankruptcy: bool = False

    def __post_init__(self) -> None:
        if self.max_rounds < 1:
            raise ValueError("max_rounds must be >= 1 so that every game terminates")
        if self.auction_increment < 1:
            raise ValueError("auction_increment must be >= 1")
        if self.trade_proposals_per_turn < 0:
            raise ValueError("trade_proposals_per_turn must be >= 0")

    def replace(self, **overrides) -> "Rules":
        return replace(self, **overrides)
