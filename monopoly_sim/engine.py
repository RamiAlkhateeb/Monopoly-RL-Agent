"""The game engine: turn structure and rules. Decisions are delegated to agents
(see ``agents.Agent``) and every decision is checked against the rules here.

A turn: trade proposals -> lift mortgages -> build -> (jail) -> roll and move,
with doubles rolling again and a third double sending the player to jail.

Rules implemented: GO salary, buying or auctioning unowned properties, rent
(doubled for a full unimproved colour group, stations by count, utilities by
dice), houses and hotels with even building, mortgages, taxes, chance and
community cards, jail (pay, use a card, or roll for a double; forced fine after
the third failed roll), trading of unmortgaged properties without buildings,
raising cash by selling buildings at half price and mortgaging, and bankruptcy
(everything goes to the creditor, or back to the bank).

Simplifications: auctions use proxy bids (the highest bidder pays the second
highest bid plus one increment, as in an ascending auction); the bank's supply
of houses is unlimited; mortgaged properties cannot be traded; properties
returned to the bank after a bankruptcy are not auctioned immediately.
"""
from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence

from . import cards as C
from .agents import Agent, TradeOffer
from .board import CHANCE, COMMUNITY, GO_TO_JAIL, HOTEL, STATION, TAX, UTILITY, get_board
from .rules import Rules
from .state import GameState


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
    seat_stats: List[Dict[str, int]] = field(default_factory=list)   # see SEAT_STATS


SEAT_STATS = {
    "buys": "properties bought at list price", "buy_spend": "money paid for them",
    "declined": "affordable properties not bought (sent to auction)",
    "unaffordable": "properties landed on without the money to buy",
    "auction_wins": "auctions won", "auction_spend": "money paid at auctions",
    "auction_list": "list price of the properties won at auction",
    "trades": "accepted trades taken part in", "trades_in": "properties received in trades",
    "trades_out": "properties given in trades", "trade_cash": "net cash received in trades",
    "houses_built": "houses (and hotels) built", "rent_paid": "rent paid",
    "rent_received": "rent received", "mortgages": "mortgages taken to raise cash",
    "first_set_round": "round in which a full colour group was first owned (0: never)",
    "bankrupt_round": "round of bankruptcy (0: not bankrupt)",
    "bankruptcies_caused": "opponents bankrupted by a debt to this player",
    "sets_end": "full colour groups owned at the end", "properties_end": "properties owned at the end",
}


class Game:
    """One game; seats follow the order of ``agents``.

    ``seed`` makes the game reproducible. ``rng`` (anything with ``randint``) can
    replace the dice, which the tests use to script rolls. ``log`` receives one
    line per event.
    """

    def __init__(self, agents: Sequence[Agent], rules: Optional[Rules] = None,
                 seed: Optional[int] = None, rng=None,
                 log: Optional[Callable[[str], None]] = None):
        self.agents = list(agents)
        self.rules = rules or Rules()
        self.board = get_board()
        if rng is not None:
            self.rng = rng
            setup_seed = f"setup-{0 if seed is None else seed}"
        else:
            self.rng = random.Random(seed)
            setup_seed = None if seed is None else f"setup-{seed}"
        setup_rng = random.Random(setup_seed)
        self.log = log
        self.state = GameState(self.board, self.rules, len(self.agents))
        self.decks: Dict[str, List[C.Card]] = {
            "chance": C.chance_deck(), "community": C.community_deck()}
        for deck in self.decks.values():
            setup_rng.shuffle(deck)
        self.held_cards: List[List[C.Card]] = [[] for _ in self.agents]
        self.stats: Counter = Counter()
        self.seat_stats: List[Counter] = [Counter(dict.fromkeys(SEAT_STATS, 0)) for _ in self.agents]
        for seat, agent in enumerate(self.agents):
            agent.new_game(seat, setup_rng.randrange(2 ** 32))

    @property
    def n(self) -> int:
        return len(self.agents)

    def _say(self, msg: str) -> None:
        if self.log:
            self.log(msg)

    def _name(self, seat: Optional[int]) -> str:
        return "the bank" if seat is None else self.agents[seat].name

    def _sq(self, i: int) -> str:
        return self.board.spaces[i].name

    # ================================================================ main loop
    def play(self) -> GameResult:
        s, r = self.state, self.rules
        end_reason, finished = "round_limit", False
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
        return self._result(end_reason, min(s.round, r.max_rounds))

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
        self._say(f"Game over ({end_reason}, round {rounds}). "
                  f"Winner(s): {', '.join(self._name(p) for p in winners)}")
        for p, st in enumerate(self.seat_stats):
            st["properties_end"] = len(s.owned_by(p))
            st["sets_end"] = sum(1 for g in self.board.groups.values()
                                 if all(s.owner[j] == p for j in g))
        return GameResult(
            winners=winners, winner_names=[self.agents[p].name for p in winners],
            names=[a.name for a in self.agents], net_worth=worth, money=s.money[:],
            bankrupt=s.bankrupt[:], rounds=rounds, end_reason=end_reason,
            stats=dict(self.stats), seat_stats=[dict(st) for st in self.seat_stats])

    def _note_ownership(self, seat: Optional[int]) -> None:
        """Record the first round in which ``seat`` owns a full colour group."""
        if seat is None or self.seat_stats[seat]["first_set_round"]:
            return
        s = self.state
        if any(all(s.owner[j] == seat for j in g) for g in self.board.groups.values()):
            self.seat_stats[seat]["first_set_round"] = s.round

    # ================================================================ a turn
    def play_turn(self, seat: int) -> None:
        s = self.state
        self.stats["turns"] += 1
        self._pre_roll(seat)
        if s.in_jail[seat] and not self._leave_jail_early(seat):
            self._jail_roll(seat)
            return
        doubles = 0
        while True:
            d1, d2 = self._roll()
            self._say(f"{self._name(seat)} rolls {d1}+{d2}.")
            if d1 == d2:
                doubles += 1
                if doubles == 3:
                    self._say(f"{self._name(seat)} rolls a third double: go to jail.")
                    self._send_to_jail(seat)
                    return
            self._advance(seat, d1 + d2)
            self._land(seat, d1 + d2)
            if s.bankrupt[seat] or s.in_jail[seat] or d1 != d2:
                return

    def _roll(self):
        return self.rng.randint(1, 6), self.rng.randint(1, 6)

    def _pre_roll(self, seat: int) -> None:
        s, agent = self.state, self.agents[seat]
        if self.rules.trading:
            for _ in range(self.rules.trade_proposals_per_turn):
                offer = agent.propose_trade(s, seat)
                if offer is None:
                    break
                self._handle_offer(seat, offer)
        for i in agent.unmortgage(s, seat):
            if s.can_unmortgage(seat, i):
                s.money[seat] -= s.unmortgage_cost(i)
                s.mortgaged[i] = False
                self.stats["unmortgages"] += 1
        built = 0
        for i in agent.build(s, seat):
            cost = self.board.spaces[i].house_cost
            if s.can_build(seat, i) and s.money[seat] >= cost:
                s.houses[i] += 1
                s.money[seat] -= cost
                built += 1
        if built:
            self.stats["houses_built"] += built
            self.seat_stats[seat]["houses_built"] += built
            self._say(f"{self._name(seat)} builds {built} house(s).")

    # ================================================================ movement
    def _advance(self, seat: int, steps: int) -> None:
        s = self.state
        new = s.positions[seat] + steps
        if new >= self.board.size:
            s.money[seat] += self.rules.go_salary
        s.positions[seat] = new % self.board.size
        self._say(f"{self._name(seat)} moves to {self._sq(s.positions[seat])}.")

    def _move_forward_to(self, seat: int, target: int) -> None:
        """Move forward to ``target``, collecting the salary when passing or reaching GO."""
        s = self.state
        if target <= s.positions[seat]:
            s.money[seat] += self.rules.go_salary
        s.positions[seat] = target
        self._say(f"{self._name(seat)} moves to {self._sq(target)}.")

    def _send_to_jail(self, seat: int) -> None:
        s = self.state
        s.positions[seat] = self.board.jail_index
        s.in_jail[seat] = True
        s.jail_attempts[seat] = 0
        self.stats["jailed"] += 1

    def _release(self, seat: int) -> None:
        self.state.in_jail[seat] = False
        self.state.jail_attempts[seat] = 0

    def _leave_jail_early(self, seat: int) -> bool:
        """Use a card or pay the fine before rolling, if the agent wants to."""
        s = self.state
        if not self.agents[seat].leave_jail_early(s, seat):
            return False
        if self.held_cards[seat]:
            card = self.held_cards[seat].pop()
            s.jail_cards[seat] -= 1
            self.decks[card.deck].append(card)
            self._say(f"{self._name(seat)} uses a get-out-of-jail card.")
        elif s.money[seat] >= self.rules.jail_fine:
            s.money[seat] -= self.rules.jail_fine
            self._say(f"{self._name(seat)} pays the jail fine.")
        else:
            return False
        self._release(seat)
        return True

    def _jail_roll(self, seat: int) -> None:
        """Try for a double; after the last failed attempt the fine is forced."""
        s = self.state
        d1, d2 = self._roll()
        if d1 != d2:
            s.jail_attempts[seat] += 1
            if s.jail_attempts[seat] < self.rules.max_jail_turns:
                return
            if not self._charge(seat, None, self.rules.jail_fine):
                return
        self._release(seat)
        self._advance(seat, d1 + d2)
        self._land(seat, d1 + d2)

    # ================================================================ landing
    def _land(self, seat: int, dice_total: int) -> None:
        s = self.state
        i = s.positions[seat]
        space = self.board.spaces[i]
        if space.kind == GO_TO_JAIL:
            self._say(f"{self._name(seat)} goes to jail.")
            self._send_to_jail(seat)
        elif space.kind == TAX:
            self._charge(seat, None, space.tax)
        elif space.kind in (CHANCE, COMMUNITY):
            if self.rules.cards:
                self._draw(seat, space.kind, dice_total)
        elif space.is_property:
            self._land_on_property(seat, i, s.rent(i, dice_total))

    def _land_on_property(self, seat: int, i: int, rent: int) -> None:
        owner = self.state.owner[i]
        if owner is None:
            self._offer_purchase(seat, i)
        elif owner != seat and rent > 0:
            self._say(f"{self._name(seat)} owes {rent} rent to {self._name(owner)}.")
            if self._charge(seat, owner, rent):
                self.seat_stats[seat]["rent_paid"] += rent
                self.seat_stats[owner]["rent_received"] += rent
            self.stats["rent_payments"] += 1

    def _draw(self, seat: int, deck_name: str, dice_total: int) -> None:
        s = self.state
        card = self.decks[deck_name].pop(0)
        self.stats["cards"] += 1
        self._say(f"{self._name(seat)} draws {card.describe()}.")
        if card.kind == C.JAIL_FREE:
            self.held_cards[seat].append(card)
            s.jail_cards[seat] += 1
            return
        self.decks[deck_name].append(card)
        k = card.kind
        if k == C.ADVANCE:
            self._move_forward_to(seat, card.target)
            self._land(seat, dice_total)
        elif k == C.NEAREST_STATION:
            target = self.board.next_of_kind(s.positions[seat], STATION)
            self._move_forward_to(seat, target)
            self._land_on_property(seat, target, 2 * s.rent(target))
        elif k == C.NEAREST_UTILITY:
            target = self.board.next_of_kind(s.positions[seat], UTILITY)
            self._move_forward_to(seat, target)
            owner = s.owner[target]
            if owner is not None and owner != seat and not s.mortgaged[target]:
                d1, d2 = self._roll()
                self._land_on_property(seat, target, 10 * (d1 + d2))
            else:
                self._land_on_property(seat, target, 0)
        elif k == C.BACK:
            s.positions[seat] = (s.positions[seat] - card.amount) % self.board.size
            self._land(seat, dice_total)
        elif k == C.COLLECT:
            s.money[seat] += card.amount
        elif k == C.PAY:
            self._charge(seat, None, card.amount)
        elif k == C.GO_TO_JAIL:
            self._send_to_jail(seat)
        elif k == C.REPAIRS:
            total = 0
            for i in s.owned_by(seat):
                h = s.houses[i]
                total += card.target if h == HOTEL else card.amount * h
            self._charge(seat, None, total)
        elif k == C.PAY_EACH:
            for o in s.opponents(seat):
                if not self._charge(seat, o, card.amount):
                    break
        elif k == C.COLLECT_EACH:
            for o in s.opponents(seat):
                self._charge(o, seat, card.amount)

    # ================================================================ buying
    def _offer_purchase(self, seat: int, i: int) -> None:
        s = self.state
        cost = self.board.spaces[i].cost
        affordable = s.money[seat] >= cost
        if affordable and self.agents[seat].buy(s, seat, i):
            s.owner[i] = seat
            s.money[seat] -= cost
            self.stats["buys"] += 1
            st = self.seat_stats[seat]
            st["buys"] += 1
            st["buy_spend"] += cost
            self._note_ownership(seat)
            self._say(f"{self._name(seat)} buys {self._sq(i)} for {cost}.")
        else:
            self.seat_stats[seat]["declined" if affordable else "unaffordable"] += 1
            self._auction(i, after_seat=seat)

    def _auction(self, i: int, after_seat: int) -> None:
        """Proxy-bid ascending auction: the highest bidder (ties: earliest in turn
        order after ``after_seat``) pays the second highest bid plus one increment."""
        s, inc = self.state, self.rules.auction_increment
        order = [(after_seat + k) % self.n for k in range(1, self.n + 1)]
        bids = []
        for rank, p in enumerate(order):
            if s.bankrupt[p]:
                continue
            bid = min(int(self.agents[p].max_bid(s, p, i)), s.money[p])
            if bid >= inc:
                bids.append((-bid, rank, p))
        if not bids:
            self.stats["unsold_auctions"] += 1
            self._say(f"Nobody bids for {self._sq(i)}.")
            return
        bids.sort()
        top, winner = -bids[0][0], bids[0][2]
        second = -bids[1][0] if len(bids) > 1 else 0
        price = max(inc, min(top, second + inc))
        s.owner[i] = winner
        s.money[winner] -= price
        self.stats["auctions"] += 1
        st = self.seat_stats[winner]
        st["auction_wins"] += 1
        st["auction_spend"] += price
        st["auction_list"] += self.board.spaces[i].cost
        self._note_ownership(winner)
        self._say(f"{self._name(winner)} wins {self._sq(i)} at auction for {price}.")

    # ================================================================ trading
    def _valid_offer(self, seat: int, offer: TradeOffer) -> bool:
        s = self.state
        p, r = offer.proposer, offer.responder
        if p != seat or not (0 <= r < self.n) or r == p or s.bankrupt[r]:
            return False
        squares = list(offer.give) + list(offer.take)
        if not squares or len(set(squares)) != len(squares):
            return False
        if not all(s.owner[i] == p and s.tradable(i) for i in offer.give):
            return False
        if not all(s.owner[i] == r and s.tradable(i) for i in offer.take):
            return False
        if offer.cash > 0 and s.money[p] < offer.cash:
            return False
        if offer.cash < 0 and s.money[r] < -offer.cash:
            return False
        return True

    def _handle_offer(self, seat: int, offer: TradeOffer) -> None:
        s = self.state
        if not self._valid_offer(seat, offer):
            self.stats["invalid_offers"] += 1
            return
        self.stats["trade_offers"] += 1
        accepted = bool(self.agents[offer.responder].accept_trade(s, offer.responder, offer))
        if accepted:
            self._apply_trade(offer)
        self.agents[offer.proposer].trade_result(s, offer.proposer, offer, accepted)

    def _apply_trade(self, offer: TradeOffer) -> None:
        s = self.state
        for i in offer.give:
            s.owner[i] = offer.responder
        for i in offer.take:
            s.owner[i] = offer.proposer
        s.money[offer.proposer] -= offer.cash
        s.money[offer.responder] += offer.cash
        self.stats["trades"] += 1
        for seat, got, gave, cash in ((offer.proposer, offer.take, offer.give, -offer.cash),
                                      (offer.responder, offer.give, offer.take, offer.cash)):
            st = self.seat_stats[seat]
            st["trades"] += 1
            st["trades_in"] += len(got)
            st["trades_out"] += len(gave)
            st["trade_cash"] += cash
            self._note_ownership(seat)
        self._say(f"DEAL: {self._name(offer.proposer)} gives "
                  f"{[self._sq(i) for i in offer.give]} + {offer.cash} cash to "
                  f"{self._name(offer.responder)} for {[self._sq(i) for i in offer.take]}.")

    # ================================================================ payments
    def _charge(self, debtor: int, creditor: Optional[int], amount: int) -> bool:
        """Pay ``amount``; raise cash first if needed. Returns False on bankruptcy."""
        s = self.state
        if amount <= 0:
            return True
        if s.money[debtor] < amount:
            self._raise_cash(debtor, amount)
        if s.money[debtor] >= amount:
            s.money[debtor] -= amount
            if creditor is not None:
                s.money[creditor] += amount
            return True
        self._go_bankrupt(debtor, creditor)
        return False

    def _raise_cash(self, seat: int, needed: int) -> None:
        """Following the agent's order: sell the buildings of a property's group
        (evenly, at half price), then mortgage the property; until ``needed`` is met."""
        s, board = self.state, self.board
        preferred = [i for i in self.agents[seat].liquidation_order(s, seat) if s.owner[i] == seat]
        rest = [i for i in s.owned_by(seat) if i not in preferred]
        for i in preferred + rest:
            group = board.street_group(i)
            while s.money[seat] < needed and any(s.houses[j] for j in group):
                j = max(group, key=lambda k: (s.houses[k], k))
                s.houses[j] -= 1
                s.money[seat] += board.spaces[j].house_cost // 2
                self.stats["houses_sold"] += 1
            if s.money[seat] >= needed:
                return
            if s.can_mortgage(seat, i):
                s.mortgaged[i] = True
                s.money[seat] += board.spaces[i].mortgage_value
                self.stats["mortgages"] += 1
                self.seat_stats[seat]["mortgages"] += 1
                if s.money[seat] >= needed:
                    return

    def _go_bankrupt(self, debtor: int, creditor: Optional[int]) -> None:
        """Cash, properties (mortgages kept) and jail cards go to the creditor;
        to the bank, properties return unowned and unmortgaged."""
        s = self.state
        cash, s.money[debtor] = s.money[debtor], 0
        for i in s.owned_by(debtor):
            s.owner[i] = creditor
            if creditor is None:
                s.houses[i] = 0
                s.mortgaged[i] = False
        cards = self.held_cards[debtor]
        self.held_cards[debtor] = []
        s.jail_cards[debtor] = 0
        if creditor is not None:
            s.money[creditor] += cash
            self.held_cards[creditor].extend(cards)
            s.jail_cards[creditor] += len(cards)
        else:
            for card in cards:
                self.decks[card.deck].append(card)
        s.bankrupt[debtor] = True
        self._release(debtor)
        self.stats["bankruptcies"] += 1
        self.seat_stats[debtor]["bankrupt_round"] = s.round
        if creditor is not None:
            self.seat_stats[creditor]["bankruptcies_caused"] += 1
            self._note_ownership(creditor)
        self._say(f"{self._name(debtor)} is BANKRUPT; assets go to {self._name(creditor)}.")
