"""Game rules, as one immutable configuration object.

Two presets are provided:

* ``Rules.small()``   - the reduced 11-square board used in the thesis
  (one die, 500 starting money, 10 rounds, no GO salary), with the engine
  bugs of the thesis code fixed.
* ``Rules.classic()`` - a 40-square board with the standard price/rent
  schedule, two dice, doubles, jail, taxes, stations, utilities and houses.

Every field can be overridden, e.g. ``Rules.classic(max_rounds=200)``.
"""
from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Rules:
    board: str = "small"
    start_money: int = 500
    go_salary: int = 0
    num_dice: int = 1
    dice_sides: int = 6
    max_rounds: int = 10
    # Doubles give an extra roll; a third consecutive double sends the player to jail.
    doubles_rule: bool = False
    jail_fine: int = 50
    max_jail_turns: int = 3
    trading: bool = True
    building: bool = False
    auction_increment: int = 10
    # The thesis code stopped the game at the first bankruptcy. The rules described
    # in the thesis (and the real game) continue until one player is left.
    end_on_first_bankruptcy: bool = False

    def __post_init__(self) -> None:
        if self.max_rounds < 1:
            raise ValueError("max_rounds must be >= 1 so that every game terminates")
        if self.num_dice < 1 or self.dice_sides < 2:
            raise ValueError("need at least one die with at least two sides")
        if self.doubles_rule and self.num_dice < 2:
            raise ValueError("doubles_rule requires num_dice >= 2")
        if self.auction_increment < 1:
            raise ValueError("auction_increment must be >= 1")

    @classmethod
    def small(cls, **overrides) -> "Rules":
        return replace(cls(), **overrides)

    @classmethod
    def classic(cls, **overrides) -> "Rules":
        base = cls(
            board="classic",
            start_money=1500,
            go_salary=200,
            num_dice=2,
            max_rounds=100,
            doubles_rule=True,
            building=True,
        )
        return replace(base, **overrides)

    def replace(self, **overrides) -> "Rules":
        return replace(self, **overrides)
