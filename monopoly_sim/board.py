"""The standard 40-square board, with generic square names.

Spaces are immutable; ownership, buildings and mortgages live in ``GameState``.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Sequence, Tuple

GO = "go"
STREET = "street"
STATION = "station"
UTILITY = "utility"
TAX = "tax"
JAIL = "jail"              # just visiting; also where jailed players sit
GO_TO_JAIL = "go_to_jail"
CHANCE = "chance"
COMMUNITY = "community"
FREE = "free"              # free parking: no effect

PROPERTY_KINDS = (STREET, STATION, UTILITY)
HOTEL = 5                  # houses == 5 means a hotel


@dataclass(frozen=True)
class Space:
    index: int
    name: str
    kind: str
    cost: int = 0
    group: Optional[str] = None
    rents: Tuple[int, ...] = ()   # streets: (base, 1 house, 2, 3, 4, hotel)
    house_cost: int = 0
    tax: int = 0

    @property
    def is_property(self) -> bool:
        return self.kind in PROPERTY_KINDS

    @property
    def mortgage_value(self) -> int:
        return self.cost // 2


class Board:
    def __init__(self, spaces: Sequence[Space]):
        for i, sp in enumerate(spaces):
            if sp.index != i:
                raise ValueError(f"space {sp.name!r} has index {sp.index}, expected {i}")
        self.spaces: Tuple[Space, ...] = tuple(spaces)
        self.size = len(self.spaces)
        self.properties: Tuple[int, ...] = tuple(s.index for s in spaces if s.is_property)
        self.stations: Tuple[int, ...] = tuple(s.index for s in spaces if s.kind == STATION)
        self.utilities: Tuple[int, ...] = tuple(s.index for s in spaces if s.kind == UTILITY)

        groups: Dict[str, list] = {}
        for s in spaces:
            if s.kind == STREET:
                groups.setdefault(s.group, []).append(s.index)
        self.groups: Dict[str, Tuple[int, ...]] = {g: tuple(m) for g, m in groups.items()}

        # "Set" of every property: its colour group, or all stations, or all utilities.
        sets = []
        for s in spaces:
            if s.kind == STREET:
                sets.append(self.groups[s.group])
            elif s.kind == STATION:
                sets.append(self.stations)
            elif s.kind == UTILITY:
                sets.append(self.utilities)
            else:
                sets.append(())
        self.set_of: Tuple[Tuple[int, ...], ...] = tuple(sets)

        self.jail_index = next(s.index for s in spaces if s.kind == JAIL)
        self.go_to_jail_index = next(s.index for s in spaces if s.kind == GO_TO_JAIL)

    def street_group(self, index: int) -> Tuple[int, ...]:
        """Colour group of a street (empty tuple for anything else)."""
        sp = self.spaces[index]
        return self.groups[sp.group] if sp.kind == STREET else ()

    def next_of_kind(self, start: int, kind: str) -> int:
        """First square of ``kind`` strictly after ``start``, going forward around the board."""
        for step in range(1, self.size + 1):
            i = (start + step) % self.size
            if self.spaces[i].kind == kind:
                return i
        raise ValueError(f"no square of kind {kind!r}")


def standard_board() -> Board:
    def street(name, cost, group, rents, house):
        return (name, STREET, cost, group, rents, house)

    rows = [
        ("GO", GO),
        street("Brown 1", 60, "brown", (2, 10, 30, 90, 160, 250), 50),
        ("Community 1", COMMUNITY),
        street("Brown 2", 60, "brown", (4, 20, 60, 180, 320, 450), 50),
        ("Income Tax", TAX, 0, None, (), 0, 200),
        ("Station 1", STATION, 200),
        street("Light Blue 1", 100, "light_blue", (6, 30, 90, 270, 400, 550), 50),
        ("Chance 1", CHANCE),
        street("Light Blue 2", 100, "light_blue", (6, 30, 90, 270, 400, 550), 50),
        street("Light Blue 3", 120, "light_blue", (8, 40, 100, 300, 450, 600), 50),
        ("Jail", JAIL),
        street("Pink 1", 140, "pink", (10, 50, 150, 450, 625, 750), 100),
        ("Utility 1", UTILITY, 150),
        street("Pink 2", 140, "pink", (10, 50, 150, 450, 625, 750), 100),
        street("Pink 3", 160, "pink", (12, 60, 180, 500, 700, 900), 100),
        ("Station 2", STATION, 200),
        street("Orange 1", 180, "orange", (14, 70, 200, 550, 750, 950), 100),
        ("Community 2", COMMUNITY),
        street("Orange 2", 180, "orange", (14, 70, 200, 550, 750, 950), 100),
        street("Orange 3", 200, "orange", (16, 80, 220, 600, 800, 1000), 100),
        ("Free Parking", FREE),
        street("Red 1", 220, "red", (18, 90, 250, 700, 875, 1050), 150),
        ("Chance 2", CHANCE),
        street("Red 2", 220, "red", (18, 90, 250, 700, 875, 1050), 150),
        street("Red 3", 240, "red", (20, 100, 300, 750, 925, 1100), 150),
        ("Station 3", STATION, 200),
        street("Yellow 1", 260, "yellow", (22, 110, 330, 800, 975, 1150), 150),
        street("Yellow 2", 260, "yellow", (22, 110, 330, 800, 975, 1150), 150),
        ("Utility 2", UTILITY, 150),
        street("Yellow 3", 280, "yellow", (24, 120, 360, 850, 1025, 1200), 150),
        ("Go To Jail", GO_TO_JAIL),
        street("Green 1", 300, "green", (26, 130, 390, 900, 1100, 1275), 200),
        street("Green 2", 300, "green", (26, 130, 390, 900, 1100, 1275), 200),
        ("Community 3", COMMUNITY),
        street("Green 3", 320, "green", (28, 150, 450, 1000, 1200, 1400), 200),
        ("Station 4", STATION, 200),
        ("Chance 3", CHANCE),
        street("Dark Blue 1", 350, "dark_blue", (35, 175, 500, 1100, 1300, 1500), 200),
        ("Luxury Tax", TAX, 0, None, (), 0, 100),
        street("Dark Blue 2", 400, "dark_blue", (50, 200, 600, 1400, 1700, 2000), 200),
    ]
    defaults = [None, None, 0, None, (), 0, 0]   # name, kind, cost, group, rents, house, tax
    spaces = []
    for i, row in enumerate(rows):
        name, kind, cost, group, rents, house, tax = list(row) + defaults[len(row):]
        spaces.append(Space(i, name, kind, cost, group, tuple(rents), house, tax))
    return Board(spaces)


_STANDARD: Optional[Board] = None


def get_board() -> Board:
    global _STANDARD
    if _STANDARD is None:
        _STANDARD = standard_board()
    return _STANDARD
