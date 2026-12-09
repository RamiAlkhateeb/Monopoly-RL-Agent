from monopoly_sim import Agent, Game, Rules


class ScriptedDice:
    """Stands in for random.Random: returns the given values, fails if more are asked for."""

    def __init__(self, rolls):
        self.rolls = list(rolls)

    def randint(self, a, b):
        if not self.rolls:
            raise AssertionError("unexpected extra dice roll")
        return self.rolls.pop(0)


class Stub(Agent):
    """Agent with fixed answers, for testing the engine."""

    def __init__(self, name="S", buy=False, bid=0, build=(), unmortgage=(), accept=False,
                 jail_early=False, offers=(), liquidation=None):
        super().__init__(name)
        self._buy, self._bid, self._build = buy, bid, list(build)
        self._unmortgage, self._accept, self._jail = list(unmortgage), accept, jail_early
        self._offers, self._liq = list(offers), liquidation

    def buy(self, state, seat, index):
        return self._buy

    def max_bid(self, state, seat, index):
        return self._bid

    def build(self, state, seat):
        return list(self._build)

    def unmortgage(self, state, seat):
        return list(self._unmortgage)

    def accept_trade(self, state, seat, offer):
        return self._accept

    def leave_jail_early(self, state, seat):
        return self._jail

    def propose_trade(self, state, seat):
        return self._offers.pop(0) if self._offers else None

    def liquidation_order(self, state, seat):
        return list(self._liq) if self._liq is not None else super().liquidation_order(state, seat)


def make_game(agents, rolls=(), **rule_overrides):
    """Game with scripted dice; cards are off unless asked for."""
    rule_overrides.setdefault("cards", False)
    agents = [a if isinstance(a, Agent) else Stub(f"S{i}") for i, a in enumerate(agents)]
    for i, a in enumerate(agents):
        if a.name == "S":
            a.name = f"S{i}"
    return Game(agents, Rules(**rule_overrides), rng=ScriptedDice(rolls))
