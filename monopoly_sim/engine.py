"""The game engine: turn structure, rules and the heuristic players' decisions.

Decision logic follows the thesis (Chapter 5.5) and the code it was built on:

* buy at list price if owning the square is at least as good (by the player's
  heuristic) as the worst case of an opponent owning it; otherwise auction it;
* English auction in steps of ``auction_increment``: a player raises while owning
  the square at the new price beats every opponent owning it at that price;
* at the start of each turn the player offers each of its properties for sale;
  every opponent bids the highest price that still gives it ``buy_margin`` heuristic
  gain; the seller accepts the best offer that gives it ``sell_margin`` gain.

Fixed relative to the thesis code:

* buying at list price never happened (``if True or ...``);
* accepted trades were printed but never applied to the state;
* a sale was accepted when the seller's absolute heuristic value, rather than its
  gain, exceeded the sell margin;
* when nobody bid in an auction the last player got the square for free, and a
  player could bid more money than they had;
* the winner was the player with the most cash, not the highest net worth;
* the game stopped at the first bankruptcy (now optional, see ``Rules``).

Added: GO salary, two dice with doubles, jail, taxes, stations, utilities and
houses/hotels (``Rules.classic()``). Before going bankrupt a player sells
buildings back to the bank at half price. Not modelled: chance/community cards,
mortgages, the bank's limited supply of houses, and paying to leave jail early.
"""
from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence

from .board import GO_TO_JAIL, HOTEL, TAX, get_board
from .rules import Rules
from .state import GameState
from .strategy import Player, Strategy


# ---------------------------------------------------------------- decisions
def wants_to_buy(state: GameState, seat: int, index: int, price: int, strategy: Strategy) -> bool:
    """Thesis rule: buy unless some opponent owning the square would be better for us."""
    buy_value = strategy.heuristic(state.with_purchase(seat, index, price), seat)
    opps = state.opponents(seat)
    if not opps:
        return buy_value >= strategy.heuristic(state, seat)
    worst_if_opponent_buys = min(
        strategy.heuristic(state.with_purchase(o, index, price), seat) for o in opps
    )
    return buy_value >= worst_if_opponent_buys


def wants_to_bid(state: GameState, seat: int, index: int, price: int, strategy: Strategy) -> bool:
    """Raise to ``price`` only if owning at that price beats every opponent owning it."""
    value = strategy.heuristic(state.with_purchase(seat, index, price), seat)
    opps = state.opponents(seat)
    if not opps:
        return value > strategy.heuristic(state, seat)
    worst = min(strategy.heuristic(state.with_purchase(o, index, price), seat) for o in opps)
    return value > worst


def highest_offer(state: GameState, buyer: int, seller: int, index: int,
                  strategy: Strategy) -> Optional[int]:
    """Highest price (<= the buyer's money) at which buying ``index`` from ``seller``
    still gives the buyer at least ``buy_margin`` heuristic gain; None if no price does.
    The heuristic is non-increasing in the price paid, so bisection is valid."""
    target = strategy.heuristic(state, buyer) + strategy.buy_margin

    def value(price: int) -> float:
        return strategy.heuristic(state.with_trade(seller, buyer, index, price), buyer)

    if value(0) < target:
        return None
    all_money = state.money[buyer]
    if all_money <= 0:
        return None
    if value(all_money) >= target:
        return all_money
    lo, hi = 0, all_money            # invariant: value(lo) >= target > value(hi)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if value(mid) >= target:
            lo = mid
        else:
            hi = mid
    return lo or None


def best_building_plan(state: GameState, seat: int, members: Sequence[int],
                       strategy: Strategy) -> int:
    """Number of houses to add (evenly) to a fully owned colour group: the count that
    maximises the heuristic gain, if that gain reaches ``buy_margin``; else 0."""
    house_cost = state.board.spaces[members[0]].house_cost
    now = strategy.heuristic(state, seat)
    trial = state.clone()
    best_gain, best_n, added = None, 0, 0
    while True:
        j = min(members, key=lambda k: (trial.houses[k], k))
        if trial.houses[j] >= HOTEL or trial.money[seat] < house_cost:
            break
        trial.houses[j] += 1
        trial.money[seat] -= house_cost
        added += 1
        gain = strategy.heuristic(trial, seat) - now
        if best_gain is None or gain > best_gain:
            best_gain, best_n = gain, added
    if best_gain is not None and best_gain >= strategy.buy_margin:
        return best_n
    return 0


# ---------------------------------------------------------------- results
@dataclass
class GameResult:
    winners: List[int]            # seats
    winner_names: List[str]
    names: List[str]
    net_worth: List[int]
    money: List[int]
    bankrupt: List[bool]
    rounds: int
    end_reason: str               # "last_player_standing" | "round_limit" | "first_bankruptcy"
    stats: Dict[str, int] = field(default_factory=dict)


# ---------------------------------------------------------------- the game
class Game:
    """One game. Seats are the order of ``players``.

    ``rng`` may be given instead of ``seed`` (anything with ``randint``), which
    the tests use to script dice rolls. ``log`` receives a line per event.
    """

    def __init__(self, players: Sequence[Player], rules: Optional[Rules] = None,
                 seed: Optional[int] = None, rng=None,
                 log: Optional[Callable[[str], None]] = None):
        self.players = list(players)
        self.rules = rules or Rules.small()
        self.board = get_board(self.rules.board)
        self.rng = rng if rng is not None else random.Random(seed)
        self.log = log
        self.state = GameState(self.board, self.rules, len(self.players))
        self.stats: Counter = Counter()

    @property
    def n(self) -> int:
        return len(self.players)

    def _say(self, msg: str) -> None:
        if self.log:
            self.log(msg)

    def _name(self, seat: Optional[int]) -> str:
        return "the bank" if seat is None else self.players[seat].name

    # -------------------------------------------------------------- main loop
    def play(self) -> GameResult:
        s, r = self.state, self.rules
        end_reason = "round_limit"
        finished = False
        while not finished and s.round <= r.max_rounds:
            for seat in range(self.n):
                if s.bankrupt[seat]:
                    continue
                self.play_turn(seat)
                reason = self._end_reason()
                if reason:
                    end_reason, finished = reason, True
                    break
            if not finished:
                s.round += 1
        rounds = min(s.round, r.max_rounds)
        return self._result(end_reason, rounds)

    def _end_reason(self) -> Optional[str]:
        s = self.state
        if self.rules.end_on_first_bankruptcy and any(s.bankrupt):
            return "first_bankruptcy"
        if len(s.active_seats()) <= 1:
            return "last_player_standing"
        return None

    def _result(self, end_reason: str, rounds: int) -> GameResult:
        s = self.state
        worth = [s.net_worth(p) for p in range(self.n)]
        active = s.active_seats()
        best = max(worth[p] for p in active)
        winners = [p for p in active if worth[p] == best]
        self._say("Game over ({}, round {}). Winner(s): {}".format(
            end_reason, rounds, ", ".join(self._name(p) for p in winners)))
        return GameResult(
            winners=winners,
            winner_names=[self.players[p].name for p in winners],
            names=[p.name for p in self.players],
            net_worth=worth,
            money=s.money[:],
            bankrupt=s.bankrupt[:],
            rounds=rounds,
            end_reason=end_reason,
            stats=dict(self.stats),
        )

    # ---------------------------------------------------------------- a turn
    def play_turn(self, seat: int) -> None:
        s, r = self.state, self.rules
        self.stats["turns"] += 1
        if r.trading:
            self._offer_sales(seat)
        if r.building and self.board.buildable_groups:
            self._consider_building(seat)
        if s.in_jail[seat]:
            self._jail_turn(seat)
            return
        doubles = 0
        while True:
            dice = self._roll()
            self._say(f"{self._name(seat)} rolls {'+'.join(map(str, dice))}.")
            is_double = len(dice) >= 2 and len(set(dice)) == 1
            if r.doubles_rule and is_double:
                doubles += 1
                if doubles == 3:
                    self._say(f"{self._name(seat)} rolls a third double and goes to jail.")
                    self._send_to_jail(seat)
                    return
            self._move(seat, sum(dice))
            self._resolve_landing(seat, sum(dice))
            if s.bankrupt[seat] or s.in_jail[seat]:
                return
            if not (r.doubles_rule and is_double):
                return

    def _roll(self) -> List[int]:
        return [self.rng.randint(1, self.rules.dice_sides) for _ in range(self.rules.num_dice)]

    def _move(self, seat: int, steps: int) -> None:
        s = self.state
        new = s.positions[seat] + steps
        if new >= self.board.size and self.rules.go_salary:
            s.money[seat] += self.rules.go_salary
            self._say(f"{self._name(seat)} passes GO and collects {self.rules.go_salary}.")
        s.positions[seat] = new % self.board.size
        self._say(f"{self._name(seat)} moves to {self.board.spaces[s.positions[seat]].name}.")

    def _send_to_jail(self, seat: int) -> None:
        s = self.state
        s.positions[seat] = self.board.jail_index
        s.in_jail[seat] = True
        s.jail_attempts[seat] = 0
        self.stats["jailed"] += 1

    def _jail_turn(self, seat: int) -> None:
        """Roll for a double; after ``max_jail_turns`` failures pay the fine and move."""
        s, r = self.state, self.rules
        dice = self._roll()
        if len(set(dice)) == 1 and len(dice) >= 2:
            self._say(f"{self._name(seat)} rolls a double and leaves jail.")
        else:
            s.jail_attempts[seat] += 1
            if s.jail_attempts[seat] < r.max_jail_turns:
                return
            self._say(f"{self._name(seat)} pays the jail fine.")
            self._pay(seat, None, r.jail_fine)
            if s.bankrupt[seat]:
                return
        s.in_jail[seat] = False
        s.jail_attempts[seat] = 0
        self._move(seat, sum(dice))
        self._resolve_landing(seat, sum(dice))

    # -------------------------------------------------------------- landing
    def _resolve_landing(self, seat: int, dice_total: int) -> None:
        s = self.state
        i = s.positions[seat]
        space = self.board.spaces[i]
        if space.kind == GO_TO_JAIL:
            self._say(f"{self._name(seat)} goes to jail.")
            self._send_to_jail(seat)
            return
        if space.kind == TAX:
            self._pay(seat, None, space.tax)
            return
        if not space.is_property:
            return
        owner = s.owner[i]
        if owner is None:
            self._offer_purchase(seat, i)
        elif owner != seat:
            rent = s.rent(i, dice_total)
            self._say(f"{self._name(seat)} owes {rent} rent to {self._name(owner)}.")
            self._pay(seat, owner, rent)
            self.stats["rent_payments"] += 1

    def _offer_purchase(self, seat: int, i: int) -> None:
        s = self.state
        cost = self.board.spaces[i].cost
        strategy = self.players[seat].strategy
        if s.money[seat] >= cost and wants_to_buy(s, seat, i, cost, strategy):
            s.apply_purchase(seat, i, cost)
            self.stats["buys"] += 1
            self._say(f"{self._name(seat)} buys {self.board.spaces[i].name} for {cost}.")
            return
        self._auction(i, after_seat=seat)

    def _auction(self, i: int, after_seat: int) -> None:
        s = self.state
        inc = self.rules.auction_increment
        order = [(after_seat + k) % self.n for k in range(1, self.n + 1)]
        contenders = [p for p in order if not s.bankrupt[p]]
        bid, leader = 0, None
        while True:
            raised = False
            for p in list(contenders):
                if p == leader:
                    continue
                price = bid + inc
                if s.money[p] < price or not wants_to_bid(
                        s, p, i, price, self.players[p].strategy):
                    contenders.remove(p)
                    continue
                bid, leader, raised = price, p, True
            if not raised:
                break
        if leader is None:
            self.stats["unsold_auctions"] += 1
            self._say(f"Nobody bids for {self.board.spaces[i].name}.")
            return
        s.apply_purchase(leader, i, bid)
        self.stats["auctions"] += 1
        self._say(f"{self._name(leader)} wins {self.board.spaces[i].name} at auction for {bid}.")

    # -------------------------------------------------------------- trading
    def _offer_sales(self, seller: int) -> None:
        s = self.state
        strategy = self.players[seller].strategy
        for i in s.owned_by(seller):
            if s.owner[i] != seller or not s.tradable(i):
                continue
            now = strategy.heuristic(s, seller)
            best = None   # (gain, buyer, price)
            for buyer in s.opponents(seller):
                price = highest_offer(s, buyer, seller, i, self.players[buyer].strategy)
                if not price:
                    continue
                gain = strategy.heuristic(s.with_trade(seller, buyer, i, price), seller) - now
                if gain >= strategy.sell_margin and (best is None or gain > best[0]):
                    best = (gain, buyer, price)
            if best:
                _, buyer, price = best
                s.apply_trade(seller, buyer, i, price)
                self.stats["trades"] += 1
                self._say(f"DEAL: {self._name(seller)} sells {self.board.spaces[i].name} "
                          f"to {self._name(buyer)} for {price}.")

    # -------------------------------------------------------------- building
    def _consider_building(self, seat: int) -> None:
        s = self.state
        strategy = self.players[seat].strategy
        for members in self.board.buildable_groups:
            if not all(s.owner[j] == seat for j in members):
                continue
            n = best_building_plan(s, seat, members, strategy)
            for _ in range(n):
                j = min(members, key=lambda k: (s.houses[k], k))
                s.houses[j] += 1
                s.money[seat] -= self.board.spaces[j].house_cost
            if n:
                self.stats["houses_built"] += n
                self._say(f"{self._name(seat)} builds {n} house(s) on the "
                          f"{self.board.spaces[members[0]].group} group.")

    # -------------------------------------------------------------- payments
    def _pay(self, debtor: int, creditor: Optional[int], amount: int) -> None:
        s = self.state
        if s.money[debtor] < amount:
            self._sell_buildings(debtor, amount)
        if s.money[debtor] >= amount:
            s.money[debtor] -= amount
            if creditor is not None:
                s.money[creditor] += amount
            return
        self._go_bankrupt(debtor, creditor)

    def _sell_buildings(self, seat: int, needed: int) -> None:
        """Sell houses back to the bank at half price, evenly, until ``needed`` is covered."""
        s = self.state
        while s.money[seat] < needed:
            built = [i for i in s.owned_by(seat) if s.houses[i]]
            if not built:
                return
            j = max(built, key=lambda k: (s.houses[k], k))
            s.houses[j] -= 1
            s.money[seat] += self.board.spaces[j].house_cost // 2
            self.stats["houses_sold"] += 1

    def _go_bankrupt(self, debtor: int, creditor: Optional[int]) -> None:
        """All cash and properties go to the creditor (or back to the bank)."""
        s = self.state
        cash = s.money[debtor]
        s.money[debtor] = 0
        if creditor is not None:
            s.money[creditor] += cash
        for i in s.owned_by(debtor):
            s.owner[i] = creditor
            if creditor is None:
                s.houses[i] = 0
        s.bankrupt[debtor] = True
        s.in_jail[debtor] = False
        self.stats["bankruptcies"] += 1
        self._say(f"{self._name(debtor)} is BANKRUPT; assets go to {self._name(creditor)}.")
