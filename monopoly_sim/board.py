"""Board definitions.

Spaces are immutable; who owns what lives in ``GameState``.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

GO = "go"
STREET = "street"
STATION = "station"
UTILITY = "utility"
TAX = "tax"
JAIL = "jail"            # "just visiting" square; also where jailed players sit
GO_TO_JAIL = "go_to_jail"
CARD = "card"            # chance / community cards: no effect in this version
FREE = "free"            # free parking

PROPERTY_KINDS = (STREET, STATION, UTILITY)
HOTEL = 5                # houses == 5 means a hotel


@dataclass(frozen=True)
class Space:
    index: int
    name: str
    kind: str
    cost: int = 0
    group: Optional[str] = None
    # Streets: (base,) on boards without houses, or (base, 1h, 2h, 3h, 4h, hotel).
    rents: Tuple[int, ...] = ()
    house_cost: int = 0
    tax: int = 0

    @property
    def is_property(self) -> bool:
        return self.kind in PROPERTY_KINDS

    @property
    def buildable(self) -> bool:
        return self.kind == STREET and len(self.rents) == 6 and self.house_cost > 0


class Board:
    def __init__(self, name: str, spaces: Sequence[Space]):
        for i, sp in enumerate(spaces):
            if sp.index != i:
                raise ValueError(f"space {sp.name!r} has index {sp.index}, expected {i}")
        if not spaces or spaces[0].kind != GO:
            raise ValueError("space 0 must be GO")
        self.name = name
        self.spaces: Tuple[Space, ...] = tuple(spaces)
        self.size = len(self.spaces)
        self.properties: Tuple[int, ...] = tuple(s.index for s in spaces if s.is_property)

        groups: Dict[str, List[int]] = {}
        for s in spaces:
            if s.kind == STREET:
                if s.group is None:
                    raise ValueError(f"street {s.name!r} has no group")
                groups.setdefault(s.group, []).append(s.index)
        self.groups: Dict[str, Tuple[int, ...]] = {g: tuple(m) for g, m in groups.items()}
        # For every space: the indices of its colour group (empty for non-streets).
        self.group_members: Tuple[Tuple[int, ...], ...] = tuple(
            self.groups[s.group] if s.kind == STREET else () for s in spaces
        )
        self.buildable_groups: Tuple[Tuple[int, ...], ...] = tuple(
            members for members in self.groups.values()
            if all(self.spaces[i].buildable for i in members)
        )
        self.stations: Tuple[int, ...] = tuple(s.index for s in spaces if s.kind == STATION)
        self.utilities: Tuple[int, ...] = tuple(s.index for s in spaces if s.kind == UTILITY)
        jails = [s.index for s in spaces if s.kind == JAIL]
        self.jail_index: Optional[int] = jails[0] if jails else None
        if any(s.kind == GO_TO_JAIL for s in spaces) and self.jail_index is None:
            raise ValueError("board has a go-to-jail square but no jail")


def _build(name: str, rows: Sequence[tuple]) -> Board:
    """rows: (name, kind, cost, group, rents, house_cost, tax) with trailing fields optional."""
    spaces = []
    for i, row in enumerate(rows):
        fields = list(row) + [None] * (7 - len(row))
        nm, kind, cost, group, rents, house_cost, tax = fields
        spaces.append(Space(
            index=i, name=nm, kind=kind, cost=cost or 0, group=group,
            rents=tuple(rents or ()), house_cost=house_cost or 0, tax=tax or 0,
        ))
    return Board(name, spaces)


def small_board() -> Board:
    """The 11-square board of the thesis (Table 6-2), in the order used by the thesis code.

    Rent of Hamadanya is 20 as in Table 6-2 of the thesis; the thesis code had 2.
    """
    return _build("small", [
        ("GO", GO),
        ("Hamra Street", STREET, 60, "Homs", (20,)),
        ("Hadara Street", STREET, 50, "Homs", (12,)),
        ("Hamidya Street", STREET, 30, "Homs", (8,)),
        ("Zeraa/University", STREET, 700, "Latakia", (150,)),
        ("Maza Road", STREET, 200, "Damascus", (60,)),
        ("Barza Road", STREET, 120, "Damascus", (40,)),
        ("Bab Toma Road", STREET, 250, "Damascus", (80,)),
        ("8 of March", STREET, 200, "Latakia", (60,)),
        ("Hamadanya Street", STREET, 300, "Aleppo", (20,)),
        ("Shahba", STREET, 100, "Aleppo", (50,)),
    ])


def classic_board() -> Board:
    """40-square board with the standard price, rent and house-cost schedule.

    Generic names are used. Card squares have no effect in this version.
    """
    def st(name, cost, group, rents, house):
        return (name, STREET, cost, group, rents, house)

    return _build("classic", [
        ("GO", GO),
        st("Brown 1", 60, "brown", (2, 10, 30, 90, 160, 250), 50),
        ("Community 1", CARD),
        st("Brown 2", 60, "brown", (4, 20, 60, 180, 320, 450), 50),
        ("Income Tax", TAX, 0, None, None, None, 200),
        ("Station 1", STATION, 200),
        st("Light Blue 1", 100, "light_blue", (6, 30, 90, 270, 400, 550), 50),
        ("Chance 1", CARD),
        st("Light Blue 2", 100, "light_blue", (6, 30, 90, 270, 400, 550), 50),
        st("Light Blue 3", 120, "light_blue", (8, 40, 100, 300, 450, 600), 50),
        ("Jail", JAIL),
        st("Pink 1", 140, "pink", (10, 50, 150, 450, 625, 750), 100),
        ("Utility 1", UTILITY, 150),
        st("Pink 2", 140, "pink", (10, 50, 150, 450, 625, 750), 100),
        st("Pink 3", 160, "pink", (12, 60, 180, 500, 700, 900), 100),
        ("Station 2", STATION, 200),
        st("Orange 1", 180, "orange", (14, 70, 200, 550, 750, 950), 100),
        ("Community 2", CARD),
        st("Orange 2", 180, "orange", (14, 70, 200, 550, 750, 950), 100),
        st("Orange 3", 200, "orange", (16, 80, 220, 600, 800, 1000), 100),
        ("Free Parking", FREE),
        st("Red 1", 220, "red", (18, 90, 250, 700, 875, 1050), 150),
        ("Chance 2", CARD),
        st("Red 2", 220, "red", (18, 90, 250, 700, 875, 1050), 150),
        st("Red 3", 240, "red", (20, 100, 300, 750, 925, 1100), 150),
        ("Station 3", STATION, 200),
        st("Yellow 1", 260, "yellow", (22, 110, 330, 800, 975, 1150), 150),
        st("Yellow 2", 260, "yellow", (22, 110, 330, 800, 975, 1150), 150),
        ("Utility 2", UTILITY, 150),
        st("Yellow 3", 280, "yellow", (24, 120, 360, 850, 1025, 1200), 150),
        ("Go To Jail", GO_TO_JAIL),
        st("Green 1", 300, "green", (26, 130, 390, 900, 1100, 1275), 200),
        st("Green 2", 300, "green", (26, 130, 390, 900, 1100, 1275), 200),
        ("Community 3", CARD),
        st("Green 3", 320, "green", (28, 150, 450, 1000, 1200, 1400), 200),
        ("Station 4", STATION, 200),
        ("Chance 3", CARD),
        st("Dark Blue 1", 350, "dark_blue", (35, 175, 500, 1100, 1300, 1500), 200),
        ("Luxury Tax", TAX, 0, None, None, None, 100),
        st("Dark Blue 2", 400, "dark_blue", (50, 200, 600, 1400, 1700, 2000), 200),
    ])


_BOARDS = {"small": small_board, "classic": classic_board}
_CACHE: Dict[str, Board] = {}


def get_board(name: str) -> Board:
    if name not in _BOARDS:
        raise ValueError(f"unknown board {name!r}; choose from {sorted(_BOARDS)}")
    if name not in _CACHE:
        _CACHE[name] = _BOARDS[name]()
    return _CACHE[name]
