# Multiplayer Monopoly simulator for decision-making research

A Monopoly-style simulator for studying decision making in a multiplayer, stochastic,
general-sum game, and the code and data of the paper *Equilibrium Strategies for Monopoly
Depend on the Number of Players: An Empirical Game-Theoretic Study* (in [`paper/`](paper/)).
The work builds on the author's master's thesis at HIAST.

Written from scratch in plain Python (standard library only).

**Status:**
- Done and tested:
  - the rules engine, the agent interface and a parametric strategy family;
  - a reproducible evaluation protocol;
  - an empirical game-theoretic analysis of the strategy space;
  - tuned best responses, PSRO (iterated best responses to the equilibrium) and an
    independent exploitability check.
- Results (each folder holds a `report.md`, the settings, the seeds and the raw data):
  - [`results/phase2/`](results/phase2/report.md): meta-game of the hand-designed
    strategies, one tuned best response, held-out evaluation;
  - [`results/phase3/`](results/phase3/report.md): PSRO at 3 players (4 iterations), a
    robust best response, and rule variants (4 players, no trading, first-bankruptcy endings);
  - [`results/phase3_4p/`](results/phase3_4p/report.md): PSRO at 4 players with 400 games
    per profile (superseded: too few games);
  - [`results/phase3_4p_1000/`](results/phase3_4p_1000/report.md): PSRO at 4 players with
    1000 games per profile, transfer between table sizes, independent exploitability checks;
  - [`results/phase3_more/`](results/phase3_more/report.md): the 3-player PSRO run continued to
    8 iterations after the check found the 4-iteration equilibrium exploitable;
  - [`results/mechanism/`](results/mechanism/report.md): why the 3-player equilibrium fails at
    4-player tables (table size × opponents, game statistics, parameter swaps).
- Next: learning agents (neural policies) against the equilibria found here.

## Layout

| Path | Content |
|---|---|
| `monopoly_sim/board.py` | The standard 40-square board: prices, rents, house costs, groups. Generic square names. |
| `monopoly_sim/cards.py` | Chance and community decks (16 cards each). |
| `monopoly_sim/rules.py` | `Rules`: every game setting in one frozen dataclass. |
| `monopoly_sim/state.py` | `GameState`: the full game state plus rent, net-worth and legality queries. |
| `monopoly_sim/engine.py` | `Game`: plays one game, asks the agents for decisions and enforces the rules. |
| `monopoly_sim/agents.py` | The `Agent` interface, `ParametricAgent`, presets and `RandomAgent`. |
| `monopoly_sim/runner.py` | Plays many games on several processes; results do not depend on the number of processes. |
| `monopoly_sim/simulate.py` | Seeded tournaments with seat rotation and 95% Wilson intervals; command line. |
| `monopoly_sim/stats.py` | Intervals, paired tests and Holm correction. |
| `monopoly_sim/evaluate.py` | Evaluation of candidates on shared games against an opponent pool; held-out pool. |
| `monopoly_sim/metagame.py` | Empirical game-theoretic analysis: payoff table, regret, replicator dynamics, alpha-Rank. |
| `monopoly_sim/tuning.py` | Cross-entropy search for a best response over the 7 strategy parameters. |
| `monopoly_sim/psro.py` | PSRO: iterated best responses to the equilibrium of a growing meta-game. |
| `experiments/phase2.py` | The phase-2 experiment; writes `results/phase2/`. |
| `experiments/phase3.py` | The phase-3 experiment (needs `results/phase2/`); writes `results/phase3/`. |
| `experiments/phase3_4p.py` | PSRO for 4-player tables (needs `results/phase3/`); writes `results/phase3_4p/` (or `--out`). |
| `experiments/phase3_more.py` | Continues the 3-player PSRO run of phase 3; writes `results/phase3_more/`. |
| `experiments/mechanism.py` | The mechanism experiment (needs the two runs above); writes `results/mechanism/`. |
| `paper/` | The paper (LaTeX, TMLR style); `paper/build_assets.py` makes its tables and figures from `results/`. |
| `tests/` | Unit tests for every rule, agent decision and analysis tool, plus invariant checks over many games. |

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

Other options: `--max-rounds N`, `--no-trading`, `--no-cards`, `--end-on-first-bankruptcy`,
`--workers N` (see `python -m monopoly_sim --help`).

Reproduce the results (`--quick` for a smoke run, `--reuse` to keep finished stages):

```bash
python experiments/phase2.py
```

```bash
python experiments/phase3.py
```

```bash
python experiments/phase3_4p.py --games 1000 --out results/phase3_4p_1000
```

```bash
python experiments/phase3_more.py
```

```bash
python experiments/mechanism.py
```

```bash
python paper/build_assets.py
```

On 4 cores: phase 2 takes about 20 minutes, phase 3 about 75, the 4-player run about 3 hours,
the continued 3-player run about 50 minutes and the mechanism experiment about 45. See
[`paper/README.md`](paper/README.md) to build the paper.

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
| `trade_result(state, seat, offer, accepted)` | Tells the proposer the answer. |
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
  property that completes the other player's set. A refused offer is not repeated until
  some property changes hands.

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

## Analysis tools

**Evaluation protocol** (`evaluate`):
- Every candidate plays the same games: same seeds, seats and opponents (common random
  numbers).
- Opponents are drawn from a pool. `holdout_pool` builds a pool that was never used for
  tuning: random parameter vectors plus the random agent.
- Differences between candidates use a paired test, with Holm correction across
  comparisons.

**Meta-game** (`build_metagame`, `analyse`):
- Each player picks one strategy from a set, and its payoff is its win share.
- Seats rotate, so the game is symmetric and a payoff depends only on the multiset of
  strategies at the table. The payoff of every such profile is estimated by simulation,
  with the same seeds for every profile.
- On this empirical game:
  - fitness against a mixture of strategies;
  - regret (0 at a symmetric Nash equilibrium);
  - equilibria found by replicator dynamics;
  - alpha-Rank, a ranking from an evolutionary process: one population, with the
    opponents of an N-player table drawn from it.
- Intervals come from a bootstrap over games.

**Meta-games can grow:** `build_metagame(..., base=old)` simulates only the profiles that
contain a new strategy. It uses the same seeds, so the result equals a full rebuild.

**PSRO** (`psro`). Each iteration:
1. solves the meta-game (replicator dynamics);
2. tunes a best response against opponents drawn from the equilibrium mixture, starting
   from the strategy that does best against it;
3. adds the response to the meta-game.

How much the previous equilibrium can be exploited by the enlarged strategy set measures
progress. An interrupted run resumes with the same result.

**Tuning** (`tune`):
- The cross-entropy method on the unit cube of the 7 parameters.
- In each generation every candidate plays the same new games, and the current search
  mean is always one of the candidates, so its score is the learning curve.

## Reproducibility

- A game is fully determined by its seed: dice, deck order and the seeds passed to agents.
- `run_tournament` draws one seed per game from its own seed and rotates seats cyclically,
  so every player sits in every position equally often.
- Win rates are reported with 95% Wilson score intervals.
- Games can run on several processes (`workers`). Every game is fixed by its seed and
  agents reset at the start of each game, so results are identical for any number of
  processes.
- `experiments/phase2.py` stores its settings, the git commit and all meta-game samples
  next to its report.

## History

The code used for the thesis experiments is not part of the current tree. It is kept in the
git history (commit `d55dd00` and earlier).

## License

MIT, see [LICENSE](LICENSE).

## Contact

For inquiries or feedback, please contact [Rami Alkhateeb](mailto:rami13alkhateeb@gmail.com).
