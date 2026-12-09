"""Game state (plain lists indexed by seat or by square) and rule queries.

Agents receive the state read-only and use these queries to decide.
"""
from __future__ import annotations

from typing import List, Optional

from .board import HOTEL, STATION, STREET, UTILITY, Board
from .rules import Rules

EXPECTED_DICE_TOTAL = 7   # utility rent when no roll is known (e.g. for valuation)


class GameState:
    def __init__(self, board: Board, rules: Rules, num_players: int):
        if num_players < 2:
            raise ValueError("need at least two players")
        self.board = board
        self.rules = rules
        self.num_players = num_players
        self.money: List[int] = [rules.start_money] * num_players
        self.positions: List[int] = [0] * num_players
        self.owner: List[Optional[int]] = [None] * board.size   # seat, or None for the bank
        self.houses: List[int] = [0] * board.size                # 0-4 houses, 5 = hotel
        self.mortgaged: List[bool] = [False] * board.size
        self.bankrupt: List[bool] = [False] * num_players
        self.in_jail: List[bool] = [False] * num_players
        self.jail_attempts: List[int] = [0] * num_players
        self.jail_cards: List[int] = [0] * num_players
        self.round = 1

    # ------------------------------------------------------------------ players
    def active_seats(self) -> List[int]:
        return [p for p in range(self.num_players) if not self.bankrupt[p]]

    def opponents(self, seat: int) -> List[int]:
        return [p for p in range(self.num_players) if p != seat and not self.bankrupt[p]]

    def owned_by(self, seat: int) -> List[int]:
        return [i for i in self.board.properties if self.owner[i] == seat]

    # ------------------------------------------------------------------ sets
    def count_in_set(self, seat: int, index: int) -> int:
        """How many properties of ``index``'s set (colour group / stations / utilities)
        ``seat`` owns, including ``index`` itself if owned."""
        return sum(1 for j in self.board.set_of[index] if self.owner[j] == seat)

    def owns_group(self, seat: int, index: int) -> bool:
        group = self.board.street_group(index)
        return bool(group) and all(self.owner[j] == seat for j in group)

    def group_has_buildings(self, index: int) -> bool:
        return any(self.houses[j] for j in self.board.street_group(index))

    def group_has_mortgage(self, index: int) -> bool:
        return any(self.mortgaged[j] for j in self.board.street_group(index))

    def unowned_fraction(self) -> float:
        props = self.board.properties
        return sum(1 for i in props if self.owner[i] is None) / len(props)

    # ------------------------------------------------------------------ money
    def rent(self, index: int, dice_total: Optional[int] = None) -> int:
        """Rent due on landing at ``index``: 0 if unowned, mortgaged or not a property."""
        owner = self.owner[index]
        if owner is None or self.mortgaged[index]:
            return 0
        space = self.board.spaces[index]
        if space.kind == STREET:
            h = self.houses[index]
            if h:
                return space.rents[h]
            return space.rents[0] * (2 if self.owns_group(owner, index) else 1)
        if space.kind == STATION:
            return 25 * 2 ** (self.count_in_set(owner, index) - 1)
        if space.kind == UTILITY:
            roll = EXPECTED_DICE_TOTAL if dice_total is None else dice_total
            return (10 if self.count_in_set(owner, index) >= 2 else 4) * roll
        return 0

    def total_rent(self, seat: int) -> int:
        return sum(self.rent(i) for i in self.owned_by(seat))

    def unmortgage_cost(self, index: int) -> int:
        """Mortgage value plus interest, rounded up (integer arithmetic: 30 -> 33)."""
        value = self.board.spaces[index].mortgage_value
        pct = round(self.rules.unmortgage_interest * 100)
        return value + (value * pct + 99) // 100

    def net_worth(self, seat: int) -> int:
        """Cash + properties at cost (half if mortgaged) + buildings at cost."""
        total = self.money[seat]
        for i in self.owned_by(seat):
            sp = self.board.spaces[i]
            total += sp.mortgage_value if self.mortgaged[i] else sp.cost
            total += self.houses[i] * sp.house_cost
        return total

    # ------------------------------------------------------------------ legality
    def can_build(self, seat: int, index: int) -> bool:
        """Full colour group, nothing in it mortgaged, below a hotel, and building evenly."""
        group = self.board.street_group(index)
        if not group or self.owner[index] != seat or self.houses[index] >= HOTEL:
            return False
        if not all(self.owner[j] == seat and not self.mortgaged[j] for j in group):
            return False
        return self.houses[index] == min(self.houses[j] for j in group)

    def can_sell_house(self, seat: int, index: int) -> bool:
        group = self.board.street_group(index)
        return (self.owner[index] == seat and self.houses[index] > 0
                and self.houses[index] == max(self.houses[j] for j in group))

    def can_mortgage(self, seat: int, index: int) -> bool:
        return (self.owner[index] == seat and not self.mortgaged[index]
                and not self.group_has_buildings(index))

    def can_unmortgage(self, seat: int, index: int) -> bool:
        return (self.owner[index] == seat and self.mortgaged[index]
                and self.money[seat] >= self.unmortgage_cost(index))

    def tradable(self, index: int) -> bool:
        """Only unmortgaged properties whose colour group has no buildings change hands."""
        return (self.owner[index] is not None and not self.mortgaged[index]
                and not self.group_has_buildings(index))
