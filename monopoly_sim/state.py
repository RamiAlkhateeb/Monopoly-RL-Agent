"""Game state: plain lists indexed by seat or by board square, cheap to clone.

Hypothetical states (``with_purchase``, ``with_trade``) are what the heuristic
strategies evaluate before deciding, as in the thesis.
"""
from __future__ import annotations

from typing import List, Optional

from .board import HOTEL, STATION, STREET, UTILITY, Board
from .rules import Rules

EXPECTED_DICE_TOTAL = 7  # used for utility rent when no roll is known (heuristic evaluation)


class GameState:
    __slots__ = (
        "board", "rules", "num_players", "money", "positions", "owner", "houses",
        "bankrupt", "in_jail", "jail_attempts", "round",
    )

    def __init__(self, board: Board, rules: Rules, num_players: int):
        if num_players < 2:
            raise ValueError("need at least two players")
        self.board = board
        self.rules = rules
        self.num_players = num_players
        self.money: List[int] = [rules.start_money] * num_players
        self.positions: List[int] = [0] * num_players
        self.owner: List[Optional[int]] = [None] * board.size   # seat, or None for the bank
        self.houses: List[int] = [0] * board.size                # 0..4 houses, 5 = hotel
        self.bankrupt: List[bool] = [False] * num_players
        self.in_jail: List[bool] = [False] * num_players
        self.jail_attempts: List[int] = [0] * num_players
        self.round = 1

    def clone(self) -> "GameState":
        new = GameState.__new__(GameState)
        new.board = self.board
        new.rules = self.rules
        new.num_players = self.num_players
        new.money = self.money[:]
        new.positions = self.positions[:]
        new.owner = self.owner[:]
        new.houses = self.houses[:]
        new.bankrupt = self.bankrupt[:]
        new.in_jail = self.in_jail[:]
        new.jail_attempts = self.jail_attempts[:]
        new.round = self.round
        return new

    # ------------------------------------------------------------------ queries
    def active_seats(self) -> List[int]:
        return [p for p in range(self.num_players) if not self.bankrupt[p]]

    def opponents(self, seat: int) -> List[int]:
        return [p for p in range(self.num_players) if p != seat and not self.bankrupt[p]]

    def owned_by(self, seat: int) -> List[int]:
        return [i for i in self.board.properties if self.owner[i] == seat]

    def owns_group(self, seat: int, index: int) -> bool:
        members = self.board.group_members[index]
        return bool(members) and all(self.owner[j] == seat for j in members)

    def group_has_buildings(self, index: int) -> bool:
        return any(self.houses[j] for j in self.board.group_members[index])

    def tradable(self, index: int) -> bool:
        """A street cannot change hands while its colour group has buildings."""
        return not self.group_has_buildings(index)

    def rent(self, index: int, dice_total: Optional[int] = None) -> int:
        """Rent due on landing at ``index`` (0 if unowned or not a property)."""
        owner = self.owner[index]
        if owner is None:
            return 0
        space = self.board.spaces[index]
        if space.kind == STREET:
            h = self.houses[index]
            if h:
                return space.rents[h]
            base = space.rents[0]
            return base * 2 if self.owns_group(owner, index) else base
        if space.kind == STATION:
            n = sum(1 for j in self.board.stations if self.owner[j] == owner)
            return 25 * 2 ** (n - 1)
        if space.kind == UTILITY:
            n = sum(1 for j in self.board.utilities if self.owner[j] == owner)
            roll = EXPECTED_DICE_TOTAL if dice_total is None else dice_total
            return (10 if n >= 2 else 4) * roll
        return 0

    def property_rents(self) -> List[int]:
        """Rent of every square in one pass (expected roll for utilities); equals
        ``[self.rent(i) for i in range(board.size)]`` but much faster."""
        b, owner, houses = self.board, self.owner, self.houses
        rents = [0] * b.size
        for members in b.groups.values():
            o0 = owner[members[0]]
            full = o0 is not None and all(owner[j] == o0 for j in members)
            for j in members:
                if owner[j] is None:
                    continue
                table = b.spaces[j].rents
                h = houses[j]
                rents[j] = table[h] if h else (table[0] * 2 if full else table[0])
        for kind_indices, rent_of_count in (
                (b.stations, lambda n: 25 * 2 ** (n - 1)),
                (b.utilities, lambda n: (10 if n >= 2 else 4) * EXPECTED_DICE_TOTAL)):
            if not kind_indices:
                continue
            counts: dict = {}
            for j in kind_indices:
                if owner[j] is not None:
                    counts[owner[j]] = counts.get(owner[j], 0) + 1
            for j in kind_indices:
                if owner[j] is not None:
                    rents[j] = rent_of_count(counts[owner[j]])
        return rents

    def total_rents(self, rents: Optional[List[int]] = None) -> List[int]:
        """Total rent per seat (the thesis' 'total rent')."""
        rents = self.property_rents() if rents is None else rents
        totals = [0] * self.num_players
        owner = self.owner
        for i in self.board.properties:
            if owner[i] is not None:
                totals[owner[i]] += rents[i]
        return totals

    def total_rent(self, seat: int) -> int:
        return self.total_rents()[seat]

    def jeopardy(self, seat: int, rents: Optional[List[int]] = None) -> float:
        """Fraction of board squares, owned by another player, whose rent exceeds
        ``seat``'s money. (The thesis code also counted unowned squares.)"""
        rents = self.property_rents() if rents is None else rents
        money, owner = self.money[seat], self.owner
        deadly = 0
        for i in self.board.properties:
            o = owner[i]
            if o is not None and o != seat and rents[i] > money:
                deadly += 1
        return deadly / self.board.size

    def net_worth(self, seat: int) -> int:
        total = self.money[seat]
        for i in self.board.properties:
            if self.owner[i] == seat:
                sp = self.board.spaces[i]
                total += sp.cost + self.houses[i] * sp.house_cost
        return total

    def can_build_on(self, seat: int, index: int) -> bool:
        sp = self.board.spaces[index]
        return (sp.buildable and self.owner[index] == seat and self.owns_group(seat, index)
                and self.houses[index] < HOTEL)

    # ---------------------------------------------------------------- mutations
    def apply_purchase(self, seat: int, index: int, price: int) -> None:
        self.owner[index] = seat
        self.money[seat] -= price

    def apply_trade(self, seller: int, buyer: int, index: int, price: int) -> None:
        self.owner[index] = buyer
        self.money[buyer] -= price
        self.money[seller] += price

    # ------------------------------------------------------ hypothetical states
    def with_purchase(self, seat: int, index: int, price: int) -> "GameState":
        s = self.clone()
        s.apply_purchase(seat, index, price)
        return s

    def with_trade(self, seller: int, buyer: int, index: int, price: int) -> "GameState":
        s = self.clone()
        s.apply_trade(seller, buyer, index, price)
        return s
