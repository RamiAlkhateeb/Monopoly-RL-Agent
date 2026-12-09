"""Agents: the decision interface and a parametric family of strategies.

The engine asks an agent to decide at a fixed set of decision points (``Agent``
methods). Agents read the game state but never modify it; the engine checks
every returned decision against the rules.

``ParametricAgent`` is a strategy family with 7 interpretable parameters, built
around one idea: the money a property is worth to a player is its list price
scaled by how much the property matters to that player's sets and to the
opponents' sets::

    value(q) = cost(q) * (base_value + set_bonus * mine(q) + block_bonus * theirs(q))

where ``mine(q)`` is the share of the other properties of q's set (colour
group, stations or utilities) the player owns (1 = q completes the set) and
``theirs(q)`` is the largest share owned by a single opponent (1 = q is the
last piece an opponent needs). All decisions follow from this value and three
cash thresholds.
"""
from __future__ import annotations

import random
from dataclasses import astuple, dataclass, fields
from typing import Dict, List, Optional, Sequence, Tuple, Union

from .board import HOTEL


@dataclass(frozen=True)
class TradeOffer:
    proposer: int
    responder: int
    give: Tuple[int, ...] = ()   # squares the proposer gives to the responder
    take: Tuple[int, ...] = ()   # squares the proposer receives from the responder
    cash: int = 0                # > 0: proposer pays responder; < 0: responder pays proposer


class Agent:
    """Decision interface. The defaults are a passive player that never acts."""

    def __init__(self, name: str):
        self.name = name

    def new_game(self, seat: int, seed: int) -> None:
        """Called once at the start of every game (e.g. to reseed a random agent)."""

    def buy(self, state, seat: int, index: int) -> bool:
        """Buy the unowned square ``index`` at list price? Otherwise it is auctioned."""
        return False

    def max_bid(self, state, seat: int, index: int) -> int:
        """Highest price this agent would pay for ``index`` at auction (0 = no bid)."""
        return 0

    def build(self, state, seat: int) -> List[int]:
        """Squares to add one house to, in order (repeats allowed). Illegal or
        unaffordable steps are skipped by the engine."""
        return []

    def unmortgage(self, state, seat: int) -> List[int]:
        return []

    def propose_trade(self, state, seat: int) -> Optional[TradeOffer]:
        return None

    def accept_trade(self, state, seat: int, offer: TradeOffer) -> bool:
        return False

    def trade_result(self, state, seat: int, offer: TradeOffer, accepted: bool) -> None:
        """Told to the proposer once the responder has answered (after the trade, if any)."""

    def leave_jail_early(self, state, seat: int) -> bool:
        """Pay the fine (or use a card) before rolling instead of trying for a double?"""
        return False

    def liquidation_order(self, state, seat: int) -> List[int]:
        """Own properties in the order they should be used to raise cash
        (buildings in a group are sold before a property in it is mortgaged)."""
        return sorted(state.owned_by(seat), key=lambda i: (state.board.spaces[i].cost, i))

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.name!r})"


# --------------------------------------------------------------------------- parametric
@dataclass(frozen=True)
class Params:
    cash_reserve: float     # cash kept when buying or bidding
    base_value: float       # value of a property relative to its list price, alone
    set_bonus: float        # extra value (x list price) for progress towards own sets
    block_bonus: float      # extra value (x list price) for denying opponents' sets
    build_reserve: float    # cash kept when building houses or lifting mortgages
    trade_margin: float     # relative surplus required to trade
    jail_exit: float        # leave jail early while at least this share of properties is unowned

    def as_vector(self) -> List[float]:
        return list(astuple(self))

    @classmethod
    def from_vector(cls, values: Sequence[float]) -> "Params":
        if len(values) != len(PARAM_NAMES):
            raise ValueError(f"expected {len(PARAM_NAMES)} values, got {len(values)}")
        return cls(*values)


PARAM_NAMES: Tuple[str, ...] = tuple(f.name for f in fields(Params))

# Ranges for search/optimisation.
PARAM_BOUNDS: Dict[str, Tuple[float, float]] = {
    "cash_reserve": (0.0, 1000.0),
    "base_value": (0.0, 2.0),
    "set_bonus": (0.0, 3.0),
    "block_bonus": (0.0, 3.0),
    "build_reserve": (0.0, 1000.0),
    "trade_margin": (0.0, 1.0),
    "jail_exit": (0.0, 1.0),
}


def params_from_unit(unit: Sequence[float]) -> Params:
    """Map a point of the unit cube [0, 1]^7 to parameters (clipped to PARAM_BOUNDS)."""
    if len(unit) != len(PARAM_NAMES):
        raise ValueError(f"expected {len(PARAM_NAMES)} values, got {len(unit)}")
    values = []
    for u, name in zip(unit, PARAM_NAMES):
        lo, hi = PARAM_BOUNDS[name]
        values.append(lo + min(1.0, max(0.0, u)) * (hi - lo))
    return Params(*values)


def params_to_unit(params: Params) -> List[float]:
    """Inverse of ``params_from_unit`` (values outside PARAM_BOUNDS are clipped)."""
    out = []
    for v, name in zip(params.as_vector(), PARAM_NAMES):
        lo, hi = PARAM_BOUNDS[name]
        out.append(min(1.0, max(0.0, (v - lo) / (hi - lo))))
    return out


def random_params(rng: random.Random) -> Params:
    """Parameters drawn uniformly from PARAM_BOUNDS."""
    return params_from_unit([rng.random() for _ in PARAM_NAMES])


class ParametricAgent(Agent):
    def __init__(self, name: str, params: Params):
        super().__init__(name)
        self.p = params
        # Rejected offers: (responder, give, take) -> (ownership when rejected, cash offered).
        self._rejected: Dict[Tuple[int, Tuple[int, ...], Tuple[int, ...]], Tuple[tuple, int]] = {}

    def new_game(self, seat, seed):
        self._rejected.clear()

    def trade_result(self, state, seat, offer, accepted):
        if not accepted:
            self._rejected[(offer.responder, offer.give, offer.take)] = (tuple(state.owner), offer.cash)

    # ---------------------------------------------------------------- valuation
    def set_shares(self, state, seat: int, index: int) -> Tuple[float, float]:
        """(mine, theirs): shares of the *other* members of ``index``'s set owned by
        ``seat`` and by the single most-invested opponent."""
        others = [j for j in state.board.set_of[index] if j != index]
        if not others:
            return 0.0, 0.0
        owner = state.owner
        mine = sum(1 for j in others if owner[j] == seat) / len(others)
        theirs = 0.0
        for o in state.opponents(seat):
            theirs = max(theirs, sum(1 for j in others if owner[j] == o) / len(others))
        return mine, theirs

    def value(self, state, seat: int, index: int) -> float:
        """Money ``index`` is worth to ``seat``, whoever owns it now."""
        mine, theirs = self.set_shares(state, seat, index)
        p = self.p
        return state.board.spaces[index].cost * (
            p.base_value + p.set_bonus * mine + p.block_bonus * theirs)

    # ---------------------------------------------------------------- decisions
    def buy(self, state, seat, index):
        cost = state.board.spaces[index].cost
        return (state.money[seat] - cost >= self.p.cash_reserve
                and self.value(state, seat, index) >= cost)

    def max_bid(self, state, seat, index):
        limit = min(self.value(state, seat, index), state.money[seat] - self.p.cash_reserve)
        return max(0, int(limit))

    def build(self, state, seat):
        """Greedy: repeatedly add the legal house with the largest rent increase per
        unit cost while cash stays above ``build_reserve``."""
        board = state.board
        houses = state.houses[:]
        money = state.money[seat]
        groups = [g for g in board.groups.values()
                  if all(state.owner[j] == seat and not state.mortgaged[j] for j in g)]
        plan: List[int] = []
        while groups:
            best, best_score = None, 0.0
            for g in groups:
                low = min(houses[j] for j in g)
                for j in g:
                    sp = board.spaces[j]
                    if houses[j] != low or houses[j] >= HOTEL:
                        continue
                    if money - sp.house_cost < self.p.build_reserve:
                        continue
                    now = sp.rents[houses[j]] if houses[j] else 2 * sp.rents[0]
                    score = (sp.rents[houses[j] + 1] - now) / sp.house_cost
                    if best is None or score > best_score:
                        best, best_score = j, score
            if best is None:
                break
            plan.append(best)
            houses[best] += 1
            money -= board.spaces[best].house_cost
        return plan

    def unmortgage(self, state, seat):
        money = state.money[seat]
        chosen = []
        for i in sorted((i for i in state.owned_by(seat) if state.mortgaged[i]),
                        key=lambda i: -self.value(state, seat, i)):
            cost = state.unmortgage_cost(i)
            if money - cost >= self.p.build_reserve:
                chosen.append(i)
                money -= cost
        return chosen

    def leave_jail_early(self, state, seat):
        if state.unowned_fraction() < self.p.jail_exit:
            return False
        return (state.jail_cards[seat] > 0
                or state.money[seat] - state.rules.jail_fine >= self.p.cash_reserve)

    def liquidation_order(self, state, seat):
        return sorted(state.owned_by(seat), key=lambda i: (self.value(state, seat, i), i))

    # ---------------------------------------------------------------- trading
    def _completes_my_set(self, state, seat, index) -> bool:
        return all(state.owner[j] == seat for j in state.board.set_of[index] if j != index)

    def propose_trade(self, state, seat):
        """Ask for a property that completes one of my sets: for cash, or as a swap
        for a property that completes one of the owner's sets. Picks the offer with
        the largest surplus for me."""
        margin = 1.0 + self.p.trade_margin
        budget = state.money[seat] - self.p.cash_reserve
        best: Optional[TradeOffer] = None
        best_surplus = 0.0
        owners = tuple(state.owner) if self._rejected else None

        def refused_before(responder, give, take, cash):
            # The same offer (or a cheaper one) was refused and no property has changed hands since.
            seen = self._rejected.get((responder, give, take)) if owners else None
            return seen is not None and seen[0] == owners and cash <= seen[1]

        mine_tradable = [i for i in state.owned_by(seat) if state.tradable(i)]
        for o in state.opponents(seat):
            wanted = [q for q in state.owned_by(o)
                      if state.tradable(q) and self._completes_my_set(state, seat, q)]
            for q in wanted:
                v = self.value(state, seat, q)
                price = int(min(v / margin, budget))
                if price > 0 and v - price > best_surplus and not refused_before(o, (), (q,), price):
                    best, best_surplus = TradeOffer(seat, o, take=(q,), cash=price), v - price
                for g in mine_tradable:
                    # Giving away part of the same set would defeat the purpose.
                    if g in state.board.set_of[q] or not self._completes_my_set(state, o, g):
                        continue
                    keep = self.value(state, seat, g)
                    if (v >= margin * keep and v - keep > best_surplus
                            and not refused_before(o, (g,), (q,), 0)):
                        best, best_surplus = TradeOffer(seat, o, give=(g,), take=(q,)), v - keep
        return best

    def accept_trade(self, state, seat, offer):
        received = sum(self.value(state, seat, i) for i in offer.give) + max(offer.cash, 0)
        given = sum(self.value(state, seat, i) for i in offer.take) + max(-offer.cash, 0)
        if offer.cash < 0 and state.money[seat] + offer.cash < self.p.cash_reserve:
            return False
        return received >= (1.0 + self.p.trade_margin) * given


# Hand-designed starting points (not tuned). Order of values follows PARAM_NAMES.
PRESETS: Dict[str, Params] = {
    "Balanced":   Params(150, 1.0, 1.0, 0.5, 200, 0.20, 0.3),
    "Cautious":   Params(400, 0.9, 0.5, 0.3, 500, 0.30, 0.6),
    "Aggressive": Params(0, 1.3, 1.5, 0.5, 0, 0.10, 0.0),
    "Collector":  Params(100, 1.1, 2.5, 0.2, 150, 0.15, 0.2),
    "Blocker":    Params(150, 1.0, 0.8, 2.0, 200, 0.30, 0.3),
    "Builder":    Params(50, 1.0, 1.2, 0.3, 0, 0.20, 0.5),
    # Sanity baselines.
    "BuyAll":     Params(0, 10.0, 0.0, 0.0, 0, 0.0, 0.0),
    "Hoarder":    Params(0, 0.0, 0.0, 0.0, 10 ** 9, 10.0, 1.0),
}


StrategySpec = Union[str, Params]


def agent_from_spec(spec: StrategySpec, name: Optional[str] = None) -> Agent:
    """A fresh agent from ``"Random"``, a preset name, or a ``Params``."""
    if isinstance(spec, Params):
        return ParametricAgent(name or "Parametric", spec)
    if spec == "Random":
        return RandomAgent(name or "Random")
    if spec in PRESETS:
        return ParametricAgent(name or spec, PRESETS[spec])
    raise ValueError(f"unknown strategy {spec!r}; use a Params, 'Random' or one of {list(PRESETS)}")


def preset_agents(names: Sequence[str] = ()) -> List[Agent]:
    names = list(names) or list(PRESETS)
    out: List[Agent] = []
    for n in names:
        if n == "Random":
            out.append(RandomAgent("Random"))
        elif n in PRESETS:
            out.append(ParametricAgent(n, PRESETS[n]))
        else:
            raise ValueError(f"unknown agent {n!r}; choose from {list(PRESETS) + ['Random']}")
    return out


# --------------------------------------------------------------------------- random
class RandomAgent(Agent):
    """Baseline: coin-flip decisions, random bids, random legal building."""

    def __init__(self, name: str = "Random", seed: Optional[int] = None):
        super().__init__(name)
        self.rng = random.Random(seed)

    def new_game(self, seat, seed):
        self.rng.seed(seed)

    def buy(self, state, seat, index):
        return self.rng.random() < 0.5

    def max_bid(self, state, seat, index):
        return self.rng.randint(0, state.board.spaces[index].cost)

    def build(self, state, seat):
        legal = [i for i in state.owned_by(seat) if state.can_build(seat, i)]
        return [self.rng.choice(legal)] if legal and self.rng.random() < 0.5 else []

    def accept_trade(self, state, seat, offer):
        return self.rng.random() < 0.5

    def leave_jail_early(self, state, seat):
        return self.rng.random() < 0.5
