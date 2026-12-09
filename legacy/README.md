# Legacy code (archived, do not use for new experiments)

## `thesis_code/`

The code exactly as it was when the thesis results (Chapter 6) were produced,
including `gamePlay.ipynb` with its stored outputs. It is kept so those results
remain reproducible. New work uses the `monopoly_sim` package at the repository root.

Known problems in this code, all fixed in `monopoly_sim` (each fix has a test in `tests/`):

| Problem | Where |
|---|---|
| Buying at list price never happens (`if True or ...`), so every square goes to auction | `gamestate.py`, "opportunity to buy" |
| Accepted trades are printed (`DEAL: ...`) but never applied to the game state | `gamestate.py`, "opportunity to sell" |
| A sale is accepted when the seller's absolute heuristic value, not its gain, exceeds the sell margin | `gamestate.py`, "opportunity to sell" |
| When nobody bids, the last player in the auction gets the square for free; a player can bid more money than they have | `gamestate.py`, `auction()` |
| The winner is the player with the most cash, not the highest net worth (a player who never buys anything wins ~19% of games) | `game.py`, `play()` |
| The game stops at the first bankruptcy | `game.py`, `play()` |
| Jeopardy counts unowned squares | `player.py`, `jeopardy()` |
| Hamadanya rent is 2 instead of 20 (Table 6-2) | `board.py` |
| `RL_Agent` has no state, no value function and no learning across episodes; its reward does not depend on its action | `RL_Agent.py` |
| "Min regret" compares sums of the 8 strategy parameters and returns the best player's own strategy | `game.py`, `min_regret_player()` |
| Each evaluation uses 50 games and the reported RL result is the best of 20 noisy runs (and `get_final_result` does not track the maximum correctly) | `game.py`, notebook |

To run it, work from inside the folder (the logger writes to `./logs/`):

```bash
cd legacy/thesis_code && jupyter notebook gamePlay.ipynb
```

## `scratch/`

Early experiments that are not part of the thesis results (a PPO toy example,
an older copy of the game class, a flowchart script).
