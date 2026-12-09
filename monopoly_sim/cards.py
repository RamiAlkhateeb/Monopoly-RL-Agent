"""Chance and community cards: 16 of each, with the standard set of effects."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

ADVANCE = "advance"                    # move forward to a square (salary if passing GO)
NEAREST_STATION = "nearest_station"    # move to next station; pay double rent if owned
NEAREST_UTILITY = "nearest_utility"    # move to next utility; pay 10x a new roll if owned
BACK = "back"                          # move back n squares
COLLECT = "collect"                    # from the bank
PAY = "pay"                            # to the bank
GO_TO_JAIL = "go_to_jail"
JAIL_FREE = "jail_free"                # kept until used
REPAIRS = "repairs"                    # pay per house and per hotel
PAY_EACH = "pay_each"                  # pay every other player
COLLECT_EACH = "collect_each"          # collect from every other player


@dataclass(frozen=True)
class Card:
    deck: str
    kind: str
    amount: int = 0       # money, squares to move back, or per-house repair cost
    target: int = 0       # square for ADVANCE, per-hotel cost for REPAIRS

    def describe(self) -> str:
        return f"{self.deck} card: {self.kind} {self.amount or ''} {self.target or ''}".strip()


def chance_deck() -> List[Card]:
    c = "chance"
    return [
        Card(c, ADVANCE, target=0),          # GO
        Card(c, ADVANCE, target=24),         # Red 3
        Card(c, ADVANCE, target=11),         # Pink 1
        Card(c, ADVANCE, target=5),          # Station 1
        Card(c, ADVANCE, target=39),         # Dark Blue 2
        Card(c, NEAREST_STATION),
        Card(c, NEAREST_STATION),
        Card(c, NEAREST_UTILITY),
        Card(c, BACK, amount=3),
        Card(c, GO_TO_JAIL),
        Card(c, JAIL_FREE),
        Card(c, COLLECT, amount=50),
        Card(c, COLLECT, amount=150),
        Card(c, PAY, amount=15),
        Card(c, REPAIRS, amount=25, target=100),
        Card(c, PAY_EACH, amount=50),
    ]


def community_deck() -> List[Card]:
    c = "community"
    return [
        Card(c, ADVANCE, target=0),          # GO
        Card(c, GO_TO_JAIL),
        Card(c, JAIL_FREE),
        Card(c, COLLECT, amount=200),
        Card(c, COLLECT, amount=100),
        Card(c, COLLECT, amount=100),
        Card(c, COLLECT, amount=100),
        Card(c, COLLECT, amount=50),
        Card(c, COLLECT, amount=25),
        Card(c, COLLECT, amount=20),
        Card(c, COLLECT, amount=10),
        Card(c, PAY, amount=100),
        Card(c, PAY, amount=50),
        Card(c, PAY, amount=50),
        Card(c, REPAIRS, amount=40, target=115),
        Card(c, COLLECT_EACH, amount=10),
    ]
