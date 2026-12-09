# Multiplayer Monopoly simulator for decision-making research

A Monopoly-style simulator for studying decision making in a multiplayer, stochastic,
general-sum game. It is the code base for a paper in preparation, which builds on the
author's master's thesis work at HIAST.

Written from scratch in plain Python (standard library only).

**Status:** the rules engine, agent interface, a parametric strategy family and a seeded
tournament runner are done and tested. Next steps: tuning strategies, learning agents and
a game-theoretic analysis of the strategy space.

## Layout

| Path | Content |
|---|---|
| `monopoly_sim/board.py` | The standard 40-square board: prices, rents, house costs, groups. Generic square names. |
| `monopoly_sim/cards.py` | Chance and community decks (16 cards each). |
| `monopoly_sim/rules.py` | `Rules`: every game setting in one frozen dataclass. |
| `monopoly_sim/state.py` | `GameState`: the full game state plus rent, net-worth and legality queries. |
| `monopoly_sim/engine.py` | `Game`: plays one game, asks the agents for decisions and enforces the rules. |
| `monopoly_sim/agents.py` | The `Agent` interface, `ParametricAgent`, presets and `RandomAgent`. |
| `monopoly_sim/simulate.py` | Seeded tournaments with seat rotation and 95% Wilson intervals; command line. |
| `tests/` | Unit tests for every rule and agent decision, plus invariant checks over many games. |

## Quick start

Requires Python 3.9+. Only the tests need an extra package.

```bash
pip install -r requirements.txt
python -m pytest
```

Run a tournament:

```bash
python -m monopoly_sim --players Balanced,Collector,Blocker --games 2000 --seed 1
```

Print the log of one game:

```bash
python -m monopoly_sim --show-game --seed 2
```

Other options: `--max-rounds N`, `--no-trading`, `--no-cards`, `--end-on-first-bankruptcy`
(see `python -m monopoly_sim --help`).

From Python:

```python
from monopoly_sim import Rules, preset_agents, run_tournament

result = run_tournament(preset_agents(["Balanced", "Collector", "Blocker"]), 2000,
                        Rules(max_rounds=150), seed=1)
print(result.table())
print(result.win_rate("Balanced"), result.interval("Balanced"))
```

## Rules

Implemented:

- **Dice and movement:** two dice. A double gives another roll, and a third double in one
  turn sends the player to jail. Passing or landing on GO pays 200.
- **Buying:** a player who lands on an unowned property may buy it at list price. Otherwise
  it is auctioned to all players.
- **Auctions:** sealed proxy bids, which work like an ascending auction. The highest bidder
  pays the second-highest bid plus the increment (10), and at least the increment. Ties go
  to the first bidder in turn order after the player who landed. Nobody can bid more than
  their cash.
- **Rent:**
  - streets pay base rent, doubled when the owner has the full colour group and it has no
    buildings, then 1 to 4 houses or a hotel;
  - stations pay 25, 50, 100 or 200 by the number owned;
  - utilities pay 4 or 10 times the dice;
  - mortgaged properties pay nothing.
- **Buildings:** a full colour group with no mortgages is required, and building is even.
  Houses sell back at half price, also evenly.
- **Mortgages:** a property is mortgaged for half its price once its group has no buildings.
  Lifting a mortgage costs that amount plus 10%, rounded up.
- **Jail:** a player in jail pays 50, uses a card, or tries for a double. After the third
  failed try the fine is paid and the player moves. Leaving on a double gives no extra roll.
- **Cards:** both decks are shuffled at the start. Cards cover:
  - advancing to a square, or to the nearest station (double rent) or utility (10 times a
    new roll);
  - going back 3 squares or to jail;
  - collecting or paying the bank or each player;
  - building repairs;
  - get out of jail free.
- **Trading:** before rolling, a player may propose one trade per turn: properties in both
  directions plus cash. Only unmortgaged properties in groups without buildings can be
  traded.
- **Debt and bankruptcy:** a player who cannot pay sells buildings and mortgages
  properties, in the order the agent chooses. A player who still cannot pay is bankrupt.
  Everything goes to the creditor (mortgages stay), or back to the bank when the debt is
  owed to the bank.
- **End of game:** the game ends when one player is left or the round limit (200 by default)
  is reached, or optionally at the first bankruptcy. The winner is the remaining player with
  the highest net worth: cash, plus property prices (half for mortgaged ones), plus
  building costs. Ties are split.

Simplifications:

- the bank has unlimited houses and hotels;
- properties returned to the bank are not auctioned;
- receiving a mortgaged property costs no extra interest;
- money is not paid on Free Parking.

## Agents

An agent answers the engine's questions. The engine checks every answer, and an illegal
one is ignored.

| Method | Question |
|---|---|
| `buy(state, seat, index)` | Buy this property at list price? |
| `max_bid(state, seat, index)` | Highest bid in the auction. |
| `build(state, seat)` | Squares to build on, in order (one house each). |
| `unmortgage(state, seat)` | Properties to lift the mortgage from. |
| `propose_trade(state, seat)` / `accept_trade(state, seat, offer)` | Trading. |
| `leave_jail_early(state, seat)` | Pay or use a card instead of rolling? |
| `liquidation_order(state, seat)` | Order of properties for raising cash. |

`Agent` itself never buys, bids, builds or trades. Subclass it to write a new player.

### ParametricAgent

`ParametricAgent` values a property as

    value = price * (base_value + set_bonus * mine + block_bonus * theirs)

- `mine` is the share of the rest of the property's set (colour group, stations or
  utilities) that the agent owns.
- `theirs` is the largest share owned by a single opponent.

All decisions follow from this value and seven parameters:

| Parameter | Meaning |
|---|---|
| `cash_reserve` | Cash kept when buying, bidding or paying in a trade. |
| `base_value` | Value of a property alone, relative to its price. |
| `set_bonus` | Extra value for progress towards the agent's own sets. |
| `block_bonus` | Extra value for keeping a property from an opponent close to a set. |
| `build_reserve` | Cash kept when building or lifting mortgages. |
| `trade_margin` | Gain needed to trade: accept when value received is at least (1 + margin) × value given. |
| `jail_exit` | Leave jail early while at least this share of properties is still unowned. |

How each decision uses them:

- **Buying:** buy when the value is at least the price and the reserve is kept.
- **Auctions:** bid up to the value, within the reserve.
- **Building:** add houses greedily for the most extra rent per unit spent.
- **Trading:** ask for a property that completes a set, for cash or as a swap for a
  property that completes the other player's set.

The parameters form a vector (`Params.as_vector()`, `Params.from_vector()`, `PARAM_BOUNDS`)
for search and optimisation.

Presets (hand-set starting points, not tuned):

| Preset | Idea |
|---|---|
| `Balanced` | Middle values throughout. |
| `Cautious` | Large cash reserves; starts staying in jail early in the game. |
| `Aggressive` | No reserves, high valuations. |
| `Collector` | Strong preference for completing sets. |
| `Blocker` | Strong preference for denying opponents' sets. |
| `Builder` | Spends all spare cash on houses. |
| `BuyAll`, `Hoarder` | Sanity baselines: buy everything / never buy anything. |
| `Random` | `RandomAgent`: random legal decisions. |

## Reproducibility

- A game is fully determined by its seed: dice, deck order and the seeds passed to agents.
- `run_tournament` draws one seed per game from its own seed and rotates seats cyclically,
  so every player sits in every position equally often.
- Win rates are reported with 95% Wilson score intervals.

## History

The code used for the thesis experiments is not part of the current tree. It is kept in the
git history (commit `d55dd00` and earlier).

## Contact

For inquiries or feedback, please contact [Rami Alkhateeb](mailto:rami13alkhateeb@gmail.com).
