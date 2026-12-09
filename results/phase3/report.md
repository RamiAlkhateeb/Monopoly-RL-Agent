# Phase 3 results

Payoff = win share. Standard rules unless stated. Settings and seeds in `config.json`.

## A. PSRO: best responses to the equilibrium

Start: the phase-2 meta-game (9 strategies, 900 games per profile). Each iteration solves the meta-game (replicator dynamics from the uniform mixture), tunes a response against opponents drawn from that mixture (15 generations of 24 candidates, 400 games each), starting from the strategy that does best against it, and adds the response. Intervals: 95% bootstrap over games.

| Iteration | Equilibrium before the step | Search started from | Response vs mixture (pts above fair) [95% CI] | Response − start strategy (pts) [95% CI] | Exploitability found (pts) |
|---|---|---|---|---|---|
| 1 | Builder 92.2%, Balanced 7.8% | Builder | +13.8 [+11.1, +16.9] | +13.8 [+11.1, +16.8] | 13.8 |
| 2 | PSRO-1 100.0% | PSRO-1 | +11.7 [+8.7, +14.8] | +11.7 [+8.7, +14.8] | 11.7 |
| 3 | PSRO-2 74.5%, PSRO-1 25.5% | PSRO-2 | +7.0 [+4.4, +9.1] | +7.0 [+4.4, +9.1] | 7.0 |
| 4 | PSRO-3 71.5%, PSRO-1 28.5% | PSRO-3 | +0.8 [-1.2, +2.7] | +0.8 [-1.4, +2.9] | 0.8 |

Final meta-game (13 strategies): equilibrium PSRO-3 57.4%, PSRO-1 28.2%, PSRO-4 14.5% (regret 0.00 pts).

| Strategy | Win % vs uniform mix [95% CI] | alpha-Rank mass [95% CI] | Ranked first | Regret if all play it |
|---|---|---|---|---|
| PSRO-4 | 51.4 [50.5, 52.6] | 1.000 [0.000, 1.000] | 92.0% | 3.1 pts |
| PSRO-3 | 48.2 [47.6, 48.9] | 0.000 [0.000, 1.000] | 6.0% | 7.7 pts |
| PSRO-2 | 48.2 [47.6, 48.9] | 0.000 [0.000, 0.261] | 2.0% | 7.3 pts |
| PSRO-1 | 53.9 [53.1, 54.8] | 0.000 [0.000, 0.000] | 0.0% | 17.1 pts |
| Blocker | 28.0 [27.5, 28.5] | 0.000 [0.000, 0.000] | 0.0% | 20.6 pts |
| Builder | 38.9 [38.4, 39.5] | 0.000 [0.000, 0.000] | 0.0% | 13.0 pts |
| Aggressive | 33.2 [32.6, 33.9] | 0.000 [0.000, 0.000] | 0.0% | 18.8 pts |
| Balanced | 36.7 [35.9, 37.6] | 0.000 [0.000, 0.000] | 0.0% | 16.4 pts |
| Collector | 33.6 [33.0, 34.2] | 0.000 [0.000, 0.000] | 0.0% | 20.7 pts |
| BuyAll | 21.8 [21.1, 22.4] | 0.000 [0.000, 0.000] | 0.0% | 52.7 pts |
| Cautious | 28.3 [27.7, 29.0] | 0.000 [0.000, 0.000] | 0.0% | 36.7 pts |
| Hoarder | 0.2 [0.2, 0.2] | 0.000 [0.000, 0.000] | 0.0% | 66.7 pts |
| Random | 10.8 [10.4, 11.1] | 0.000 [0.000, 0.000] | 0.0% | 56.1 pts |

Parameters of the responses (Builder for reference):

| Parameter | Builder | PSRO-1 | PSRO-2 | PSRO-3 | PSRO-4 |
|---|---|---|---|---|---|
| cash_reserve | 50 | 32.7 | 274 | 448 | 517 |
| base_value | 1 | 0.854 | 0.913 | 0.947 | 0.873 |
| set_bonus | 1.2 | 1.35 | 1.25 | 1.25 | 1.22 |
| block_bonus | 0.3 | 0.1 | 0.077 | 0.0826 | 0.0633 |
| build_reserve | 0 | 78.5 | 42.5 | 21.7 | 27.7 |
| trade_margin | 0.2 | 0.354 | 0.431 | 0.388 | 0.346 |
| jail_exit | 0.5 | 0.44 | 0.558 | 0.498 | 0.463 |

## B. Robust best response

Same search as the phase-2 `Tuned` strategy (start at the centre of the parameter box, 30 generations), but opponents are drawn half from the core presets and half from 30 random strategies plus the random agent (a training pool, different from the held-out pool).

| Parameter | Tuned (phase 2) | Robust | Builder |
|---|---|---|---|
| cash_reserve | 228.788 | 463.474 | 50 |
| base_value | 1.1422 | 0.8026 | 1 |
| set_bonus | 2.0138 | 1.8671 | 1.2 |
| block_bonus | 1.2455 | 0.1593 | 0.3 |
| build_reserve | 25.8195 | 56.4422 | 0 |
| trade_margin | 0.5253 | 0.3974 | 0.2 |
| jail_exit | 0.5888 | 0.3638 | 0.5 |

## C. Evaluation on new games

Every candidate plays the same 4500 games per pool (same seeds, seats and opponents); differences against Builder, the best hand-designed strategy, use a paired test with Holm correction. A fair share is 33.3%.

### Core presets

Opponents drawn uniformly from Balanced, Cautious, Aggressive, Collector, Blocker, Builder.

| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO-1 | 54.5 [53.0, 55.9] | +9.7 [+7.8, +11.6] | 0 |
| PSRO-3 | 51.6 [50.2, 53.1] | +6.9 [+5.0, +8.8] | 6.1e-12 |
| Robust | 51.0 [49.6, 52.5] | +6.3 [+4.3, +8.2] | 8.4e-10 |
| PSRO-2 | 50.3 [48.8, 51.7] | +5.5 [+3.6, +7.4] | 4.4e-08 |
| PSRO-4 | 48.0 [46.6, 49.5] | +3.3 [+1.3, +5.2] | 0.0019 |
| Builder | 44.8 [43.3, 46.2] | – | – |
| Tuned | 42.5 [41.1, 44.0] | -2.2 [-4.0, -0.5] | 0.011 |
| Balanced | 40.0 [38.6, 41.4] | -4.8 [-6.3, -3.3] | 1.9e-09 |
| Aggressive | 38.7 [37.3, 40.1] | -6.1 [-7.7, -4.4] | 4.3e-12 |
| Collector | 35.4 [34.1, 36.9] | -9.3 [-10.9, -7.7] | 0 |
| Blocker | 20.9 [19.8, 22.1] | -23.8 [-25.5, -22.2] | 0 |
| Cautious | 20.7 [19.5, 21.9] | -24.1 [-25.8, -22.3] | 0 |

### Held-out pool

The held-out pool of phase 2: 30 random parameter vectors and the random agent, never used for tuning.

| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO-1 | 77.2 [75.9, 78.4] | +19.5 [+17.8, +21.2] | 0 |
| Robust | 70.9 [69.6, 72.2] | +13.3 [+11.5, +15.1] | 0 |
| PSRO-2 | 70.6 [69.2, 71.9] | +12.9 [+11.2, +14.6] | 0 |
| PSRO-4 | 68.7 [67.3, 70.0] | +11.0 [+9.3, +12.8] | 0 |
| PSRO-3 | 65.9 [64.5, 67.3] | +8.3 [+6.5, +10.1] | 0 |
| Aggressive | 59.3 [57.9, 60.7] | +1.7 [-0.0, +3.4] | 0.11 |
| Collector | 58.2 [56.8, 59.7] | +0.6 [-1.0, +2.2] | 0.47 |
| Builder | 57.6 [56.2, 59.1] | – | – |
| Balanced | 54.6 [53.1, 56.0] | -3.1 [-4.6, -1.6] | 0.00022 |
| Tuned | 54.0 [52.6, 55.5] | -3.6 [-5.3, -1.9] | 0.00013 |
| Blocker | 53.9 [52.5, 55.4] | -3.7 [-5.5, -2.0] | 0.0001 |
| Cautious | 50.3 [48.9, 51.8] | -7.3 [-9.1, -5.5] | 5.3e-15 |

### Final PSRO equilibrium

Opponents drawn from the final equilibrium mixture: PSRO-3 57.4%, PSRO-1 28.2%, PSRO-4 14.5%.

| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO-3 | 34.0 [32.6, 35.4] | +11.3 [+9.6, +13.0] | 0 |
| PSRO-4 | 33.3 [31.9, 34.7] | +10.6 [+8.8, +12.3] | 0 |
| Robust | 32.9 [31.6, 34.3] | +10.2 [+8.4, +12.1] | 0 |
| PSRO-1 | 32.5 [31.2, 33.9] | +9.8 [+8.0, +11.6] | 0 |
| PSRO-2 | 31.4 [30.1, 32.8] | +8.7 [+7.0, +10.4] | 0 |
| Tuned | 24.5 [23.3, 25.8] | +1.8 [+0.4, +3.3] | 0.014 |
| Builder | 22.7 [21.5, 24.0] | – | – |
| Collector | 19.7 [18.5, 20.9] | -3.0 [-4.4, -1.6] | 4e-05 |
| Blocker | 17.2 [16.2, 18.4] | -5.5 [-6.9, -4.0] | 7.3e-13 |
| Balanced | 17.0 [15.9, 18.1] | -5.8 [-7.2, -4.4] | 3.6e-15 |
| Aggressive | 16.0 [15.0, 17.1] | -6.7 [-8.1, -5.4] | 0 |
| Cautious | 14.1 [13.1, 15.1] | -8.6 [-10.1, -7.1] | 0 |

## D. Robustness of the conclusions

Meta-games of the same 9 strategies (tuned for 3 players and standard rules, not re-tuned) under other settings. Games per profile: 3 players 600, 3 players, no trading 600, 3 players, ends at first bankruptcy 600, 4 players 400. alpha-Rank with alpha = 50, population 50.

alpha-Rank mass:

| Strategy | 3 players | 3 players, no trading | 3 players, ends at first bankruptcy | 4 players |
|---|---|---|---|---|
| PSRO-4 | 1.000 | 0.000 | 1.000 | 0.000 |
| Robust | 0.000 | 0.000 | 0.000 | 0.000 |
| Blocker | 0.000 | 0.000 | 0.000 | 0.000 |
| Builder | 0.000 | 0.000 | 0.000 | 1.000 |
| Aggressive | 0.000 | 1.000 | 0.000 | 0.000 |
| Collector | 0.000 | 0.000 | 0.000 | 0.000 |
| Tuned | 0.000 | 0.000 | 0.000 | 0.000 |
| Balanced | 0.000 | 0.000 | 0.000 | 0.000 |
| Cautious | 0.000 | 0.000 | 0.000 | 0.000 |

Win % against the uniform mixture of the set (fair share: 33.3% with 3 players, 25% with 4):

| Strategy | 3 players | 3 players, no trading | 3 players, ends at first bankruptcy | 4 players |
|---|---|---|---|---|
| PSRO-4 | 44.0 | 33.0 | 42.2 | 16.7 |
| Robust | 47.0 | 32.4 | 47.3 | 19.1 |
| Blocker | 22.2 | 33.0 | 22.6 | 16.6 |
| Builder | 37.9 | 37.7 | 37.4 | 35.1 |
| Aggressive | 30.2 | 40.7 | 32.3 | 33.0 |
| Collector | 30.6 | 37.2 | 30.8 | 29.9 |
| Tuned | 36.1 | 32.7 | 34.5 | 37.0 |
| Balanced | 32.5 | 34.7 | 33.8 | 29.4 |
| Cautious | 19.5 | 18.6 | 19.1 | 8.2 |

Equilibrium (replicator dynamics from the uniform mixture):

- 3 players: PSRO-4 100.0% (regret 0.00 pts)
- 3 players, no trading: Aggressive 100.0% (regret 0.00 pts)
- 3 players, ends at first bankruptcy: PSRO-4 64.0%, Robust 36.0% (regret 0.00 pts)
- 4 players: Aggressive 100.0% (regret 0.00 pts)

Run time (s): psro 1433, robust 736, evaluation 517, robustness_3p 270, robustness_3p-no-trading 124, robustness_3p-first-bankruptcy 220, robustness_4p 655 on 4 processes.
