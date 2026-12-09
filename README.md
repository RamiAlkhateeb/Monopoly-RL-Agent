# Multiplayer Monopoly simulator with heuristic strategies

Research code for a paper in preparation on decision making in a multiplayer,
stochastic, general-sum game (Monopoly), based on the author's master thesis
work at HIAST.

**Status:** phase 1 done. The game engine has been rewritten, fixed and tested.
The thesis experiments (Chapter 6) are archived in [`legacy/`](legacy/README.md)
and will be redone on this engine with a proper evaluation protocol.

## Layout

| Path | Content |
|---|---|
| `monopoly_sim/` | The simulator: rules, boards, game engine, heuristic strategies, seeded tournaments with confidence intervals. Standard library only. |
| `tests/` | Unit tests for every rule and every bug fixed relative to the thesis code. |
| `legacy/thesis_code/` | The thesis code and notebook exactly as used for the thesis results. |
| `legacy/scratch/` | Early experiments, not part of the results. |

## Quick start

Requires Python 3.9+.

```bash
pip install -r requirements.txt
python -m pytest
```

Run a seeded tournament (seats rotate every game; win rates come with 95% Wilson intervals):

```bash
python -m monopoly_sim --board small --games 3000 --players Optimal,Good,Greedy --seed 1
```

```bash
python -m monopoly_sim --board classic --games 600 --players Optimal,Good,Greedy --seed 1
```

Print the log of one game:

```bash
python -m monopoly_sim --board classic --show-game --seed 2
```

From Python:

```python
from monopoly_sim import Rules, run_tournament, thesis_players

result = run_tournament(thesis_players(["Optimal", "Good", "Greedy"]), 3000, Rules.classic(), seed=1)
print(result.table())
```

## Rules

Two presets, both fully configurable (`Rules.small(max_rounds=50)`, `Rules.classic(trading=False)`, ...):

| | `Rules.small()` | `Rules.classic()` |
|---|---|---|
| Board | 11 squares, 10 streets in 4 groups (thesis Table 6-2) | 40 squares: 22 streets in 8 groups, 4 stations, 2 utilities, 2 taxes, jail |
| Dice | 1 die | 2 dice, doubles roll again, third double goes to jail |
| Start money / GO salary | 500 / 0 | 1500 / 200 |
| Houses and hotels | no | yes (even building) |
| Round limit | 10 | 100 |

Common to both: buying at list price or auction, trading between players, bankruptcy
(assets go to the creditor, or back to the bank), and the game continues until one player
is left or the round limit is reached. The winner is the player with the highest net worth
(cash + purchase price of properties + cost of buildings).

Not modelled yet: chance and community cards (those squares have no effect), mortgages,
the bank's limited supply of houses, and paying to leave jail early.

## Strategies

Each player is defined by 8 parameters of a heuristic state-evaluation function
(`monopoly_sim/strategy.py`): rent multiplier, opponents' money and rent multipliers,
buy and sell margins, cash reserve and its penalty, and jeopardy aversion. Players buy,
bid, trade and build by comparing the heuristic value of hypothetical next states.
The eight strategies of the thesis (Tight, Greedy, Irrational, Newbie1-3, Good, Optimal)
are in `THESIS_STRATEGIES`.

## Changes relative to the thesis code

Fixed: buying at list price never happened; accepted trades were never applied; sales were
accepted on absolute value instead of gain; auctions gave unwanted squares away for free and
allowed bids above a player's cash; the winner was the player with the most cash; the game
stopped at the first bankruptcy; jeopardy counted unowned squares. Details in
[`legacy/README.md`](legacy/README.md).

Effect on the thesis strategies (small board, 3-player games against random opponents,
about 2,250 games per strategy, 95% intervals):

| Strategy | Thesis engine | Fixed engine |
|---|---|---|
| Good | 46.8% [44.8, 48.9] | 64.5% [62.5, 66.5] |
| Optimal | 41.7% [39.7, 43.7] | 49.1% [47.1, 51.2] |
| Greedy | 36.1% [34.2, 38.2] | 44.1% [42.1, 46.2] |
| Newbie1 | 29.6% [27.8, 31.5] | 41.7% [39.7, 43.8] |
| Newbie2 | 46.9% [44.8, 48.9] | 30.0% [28.2, 31.9] |
| Newbie3 | 26.3% [24.5, 28.2] | 29.2% [27.3, 31.1] |
| Tight | 19.5% [17.9, 21.2] | 8.1% [7.0, 9.3] |
| Irrational (never buys) | 18.9% [17.3, 20.6] | 0.0% [0.0, 0.2] |

## Origin and attribution

The game engine and the heuristic strategy function were adapted from the *Leodopoly*
("Leeds landlords game") code associated with University of Leeds teaching material on
AI for board games (cited in the thesis as M. Khanm, 2019, *AI for Board Games*,
University of Leeds, School of Computing). The 40-square board uses the standard
price/rent schedule with generic square names.

## License

No license has been chosen yet. Because part of this code derives from the Leodopoly
framework, its original license must be confirmed first.

## Contact

For inquiries or feedback, please contact [Rami Alkhateeb](mailto:rami13alkhateeb@gmail.com).
