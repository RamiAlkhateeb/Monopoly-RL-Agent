# Phase 3: PSRO for 4-player tables

Payoff = win share; with 4 players a fair share is 25%. Standard rules. Settings and seeds in `config.json`.

## A. PSRO with 4 players

Start: the 4-player meta-game of phase 3 (9 strategies: the core presets, the 3-player Tuned, Robust and PSRO-4), with 1000 games per profile (the first 400 from phase 3). Each iteration searches 15 generations of 24 candidates, 400 games each. Intervals: 95% bootstrap over games.

| Iteration | Equilibrium before the step | Search started from | Response vs mixture (pts above fair) [95% CI] | Response − start strategy (pts) [95% CI] | Exploitability found (pts) |
|---|---|---|---|---|---|
| 1 | Tuned 100.0% | Tuned | +6.7 [+4.1, +9.7] | +6.7 [+4.1, +9.7] | 6.7 |
| 2 | Builder 100.0% | Builder | +1.2 [-0.6, +3.5] | +1.2 [-0.6, +3.5] | 1.2 |
| 3 | PSRO4P-2 100.0% | PSRO4P-2 | -0.6 [-3.0, +2.0] | -0.6 [-3.0, +2.0] | 0.0 |
| 4 | PSRO4P-2 100.0% | PSRO4P-2 | -2.5 [-5.2, -0.0] | -2.5 [-5.2, -0.0] | 0.0 |

Final meta-game (13 strategies): equilibrium PSRO4P-2 100.0% (regret 0.00 pts).

| Strategy | Win % vs uniform mix [95% CI] | alpha-Rank mass [95% CI] | Ranked first | Regret if all play it |
|---|---|---|---|---|
| Aggressive | 30.6 [30.0, 31.2] | 0.999 [0.001, 1.000] | 83.0% | 0.0 pts |
| PSRO4P-2 | 29.5 [29.1, 30.0] | 0.001 [0.000, 0.993] | 15.0% | 0.0 pts |
| Tuned | 34.0 [33.5, 34.6] | 0.000 [0.000, 0.049] | 0.0% | 6.7 pts |
| PSRO4P-1 | 31.4 [31.0, 31.9] | 0.000 [0.000, 0.031] | 0.0% | 13.5 pts |
| Builder | 32.9 [32.4, 33.3] | 0.000 [0.000, 0.038] | 1.0% | 2.8 pts |
| PSRO4P-3 | 28.7 [28.2, 29.4] | 0.000 [0.000, 0.038] | 1.0% | 2.4 pts |
| PSRO4P-4 | 29.8 [29.1, 30.7] | 0.000 [0.000, 0.009] | 0.0% | 45.9 pts |
| Collector | 27.8 [27.2, 28.3] | 0.000 [0.000, 0.007] | 0.0% | 13.4 pts |
| Blocker | 15.5 [15.1, 15.8] | 0.000 [0.000, 0.000] | 0.0% | 5.0 pts |
| Balanced | 26.8 [25.9, 27.4] | 0.000 [0.000, 0.000] | 0.0% | 47.1 pts |
| Robust | 18.4 [17.7, 19.1] | 0.000 [0.000, 0.000] | 0.0% | 21.9 pts |
| PSRO-4 | 14.2 [13.7, 14.7] | 0.000 [0.000, 0.000] | 0.0% | 9.6 pts |
| Cautious | 5.4 [5.2, 5.7] | 0.000 [0.000, 0.000] | 0.0% | 54.2 pts |

Parameters of the 4-player responses (Builder and the 3-player PSRO-4 for reference):

| Parameter | Builder | PSRO-4 (3 players) | PSRO4P-1 | PSRO4P-2 | PSRO4P-3 | PSRO4P-4 |
|---|---|---|---|---|---|---|
| cash_reserve | 50 | 517 | 9.97 | 32.7 | 33.1 | 160 |
| base_value | 1 | 0.873 | 1.28 | 1.1 | 1.09 | 1.17 |
| set_bonus | 1.2 | 1.22 | 1.85 | 0.854 | 0.801 | 0.92 |
| block_bonus | 0.3 | 0.0633 | 0.567 | 0.251 | 0.113 | 0.311 |
| build_reserve | 0 | 27.7 | 134 | 28.6 | 60.7 | 21.2 |
| trade_margin | 0.2 | 0.346 | 0.635 | 0.196 | 0.0976 | 0.232 |
| jail_exit | 0.5 | 0.463 | 0.34 | 0.337 | 0.346 | 0.344 |

## B. Evaluation in 4-player games

Every candidate plays the same 4500 games per pool; differences against Builder use a paired test with Holm correction.

### Core presets

Opponents drawn uniformly from Balanced, Cautious, Aggressive, Collector, Blocker, Builder.

| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| Tuned | 39.5 [38.1, 40.9] | +4.5 [+2.9, +6.1] | 1.4e-07 |
| Aggressive | 36.5 [35.1, 37.9] | +1.5 [-0.1, +3.1] | 0.13 |
| PSRO4P-1 | 35.6 [34.2, 37.0] | +0.6 [-0.9, +2.1] | 0.4 |
| Builder | 35.0 [33.6, 36.4] | – | – |
| PSRO4P-4 | 32.9 [31.5, 34.3] | -2.1 [-3.5, -0.7] | 0.0094 |
| PSRO4P-2 | 32.5 [31.1, 33.8] | -2.5 [-3.8, -1.2] | 0.00039 |
| Collector | 30.0 [28.7, 31.4] | -4.9 [-6.4, -3.5] | 3.4e-10 |
| PSRO4P-3 | 29.9 [28.5, 31.2] | -5.1 [-6.4, -3.8] | 2.5e-13 |
| Balanced | 28.8 [27.5, 30.2] | -6.1 [-7.4, -4.9] | 0 |
| Robust | 17.0 [15.9, 18.1] | -18.0 [-19.7, -16.3] | 0 |
| Blocker | 11.6 [10.7, 12.5] | -23.4 [-24.9, -22.0] | 0 |
| PSRO-4 | 9.4 [8.5, 10.2] | -25.6 [-27.2, -24.0] | 0 |
| Cautious | 3.6 [3.1, 4.2] | -31.4 [-32.8, -29.9] | 0 |
(games per candidate: 4500; a fair share is 25.0%)

### Held-out pool

The held-out pool of phase 2 (30 random parameter vectors and the random agent), never used for tuning.

| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| Robust | 60.0 [58.6, 61.4] | +14.3 [+12.5, +16.2] | 0 |
| PSRO-4 | 53.5 [52.1, 55.0] | +7.8 [+6.0, +9.7] | 4e-15 |
| PSRO4P-1 | 53.3 [51.9, 54.8] | +7.6 [+5.9, +9.4] | 0 |
| Collector | 52.1 [50.7, 53.6] | +6.4 [+4.8, +8.1] | 4.1e-13 |
| Aggressive | 51.3 [49.9, 52.8] | +5.6 [+3.9, +7.3] | 7.1e-10 |
| Tuned | 46.6 [45.1, 48.0] | +0.9 [-0.8, +2.6] | 0.63 |
| PSRO4P-3 | 46.0 [44.5, 47.4] | +0.3 [-1.1, +1.6] | 0.7 |
| Builder | 45.7 [44.2, 47.1] | – | – |
| PSRO4P-2 | 44.7 [43.2, 46.1] | -1.0 [-2.4, +0.4] | 0.62 |
| PSRO4P-4 | 44.6 [43.2, 46.1] | -1.1 [-2.7, +0.5] | 0.62 |
| Blocker | 43.2 [41.7, 44.6] | -2.5 [-4.2, -0.8] | 0.025 |
| Balanced | 42.9 [41.5, 44.4] | -2.8 [-4.2, -1.3] | 0.001 |
| Cautious | 32.4 [31.0, 33.8] | -13.3 [-15.0, -11.6] | 0 |
(games per candidate: 4500; a fair share is 25.0%)

### Final 4-player PSRO equilibrium

Opponents drawn from PSRO4P-2 100.0%.

| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO4P-2 | 26.4 [25.1, 27.7] | +0.7 [-0.4, +1.7] | 0.43 |
| Builder | 25.7 [24.5, 27.0] | – | – |
| PSRO4P-3 | 25.2 [24.0, 26.5] | -0.5 [-1.5, +0.6] | 0.43 |
| PSRO4P-4 | 22.3 [21.1, 23.5] | -3.4 [-4.8, -2.1] | 7.8e-07 |
| Tuned | 19.2 [18.1, 20.4] | -6.5 [-7.8, -5.2] | 0 |
| Balanced | 19.2 [18.0, 20.3] | -6.6 [-7.9, -5.2] | 0 |
| PSRO4P-1 | 17.2 [16.1, 18.3] | -8.5 [-9.9, -7.2] | 0 |
| Collector | 15.2 [14.2, 16.3] | -10.5 [-11.7, -9.3] | 0 |
| Aggressive | 14.6 [13.6, 15.7] | -11.1 [-12.4, -9.7] | 0 |
| Robust | 9.9 [9.0, 10.8] | -15.8 [-17.3, -14.4] | 0 |
| PSRO-4 | 3.8 [3.2, 4.4] | -22.0 [-23.3, -20.6] | 0 |
| Blocker | 2.8 [2.4, 3.3] | -22.9 [-24.2, -21.6] | 0 |
| Cautious | 0.8 [0.6, 1.1] | -24.9 [-26.2, -23.6] | 0 |
(games per candidate: 4500; a fair share is 25.0%)

## C. Transfer between table sizes

Each candidate plays against opponents drawn from the final PSRO equilibrium of each table size (3 players: PSRO-3 57.4%, PSRO-1 28.2%, PSRO-4 14.5%; 4 players: PSRO4P-2 100.0%).

| Strategy | 3 players (fair 33.3%) | 4 players (fair 25.0%) |
|---|---|---|
| Builder | 23.0 | 23.2 |
| Aggressive | 16.0 | 15.6 |
| PSRO-1 | 34.1 | 13.2 |
| PSRO-2 | 31.0 | 4.3 |
| PSRO-3 | 32.6 | 4.1 |
| PSRO-4 | 35.5 | 4.1 |
| PSRO4P-1 | 14.6 | 18.2 |
| PSRO4P-2 | 21.8 | 24.6 |
| PSRO4P-3 | 24.9 | 23.8 |
| PSRO4P-4 | 24.2 | 22.2 |

### 3 players, against the 3-player equilibrium



| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO-4 | 35.5 [34.1, 36.9] | +12.5 [+10.7, +14.3] | 0 |
| PSRO-1 | 34.1 [32.7, 35.5] | +11.0 [+9.2, +12.9] | 0 |
| PSRO-3 | 32.6 [31.2, 33.9] | +9.5 [+7.8, +11.2] | 0 |
| PSRO-2 | 31.0 [29.7, 32.4] | +8.0 [+6.3, +9.7] | 0 |
| PSRO4P-3 | 24.9 [23.7, 26.2] | +1.9 [+0.6, +3.2] | 0.011 |
| PSRO4P-4 | 24.2 [22.9, 25.4] | +1.1 [-0.3, +2.5] | 0.13 |
| Builder | 23.0 [21.8, 24.3] | – | – |
| PSRO4P-2 | 21.8 [20.7, 23.1] | -1.2 [-2.5, +0.1] | 0.13 |
| Aggressive | 16.0 [14.9, 17.1] | -7.1 [-8.4, -5.7] | 0 |
| PSRO4P-1 | 14.6 [13.6, 15.7] | -8.4 [-9.8, -7.1] | 0 |
(games per candidate: 4500; a fair share is 33.3%)

### 4 players, against the 4-player equilibrium



| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO4P-2 | 24.6 [23.4, 25.9] | +1.4 [+0.4, +2.5] | 0.017 |
| PSRO4P-3 | 23.8 [22.6, 25.1] | +0.6 [-0.4, +1.7] | 0.28 |
| Builder | 23.2 [22.0, 24.4] | – | – |
| PSRO4P-4 | 22.2 [21.0, 23.4] | -1.0 [-2.3, +0.3] | 0.28 |
| PSRO4P-1 | 18.2 [17.1, 19.3] | -5.0 [-6.3, -3.7] | 3.5e-13 |
| Aggressive | 15.6 [14.5, 16.6] | -7.6 [-8.9, -6.3] | 0 |
| PSRO-1 | 13.2 [12.3, 14.2] | -10.0 [-11.5, -8.4] | 0 |
| PSRO-2 | 4.3 [3.8, 4.9] | -18.9 [-20.2, -17.5] | 0 |
| PSRO-4 | 4.1 [3.6, 4.7] | -19.1 [-20.4, -17.7] | 0 |
| PSRO-3 | 4.1 [3.5, 4.7] | -19.1 [-20.5, -17.8] | 0 |
(games per candidate: 4500; a fair share is 25.0%)

## D. Exploitability check

A fresh best response to each final equilibrium, found with the PSRO search settings (starting from the equilibrium strategy with the largest weight), plays 10000 games against the equilibrium, as do the equilibrium strategies themselves (same games). Its win share above the fair share estimates how much the equilibrium can be exploited; this is a lower bound, since the search may miss better responses.

| Table | Equilibrium | Response win % [95% CI] | Response − fair (pts) [95% CI] | Response − main equilibrium strategy (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|---|---|
| 3 players | PSRO-3 57.4%, PSRO-1 28.2%, PSRO-4 14.5% | 38.0 [37.1, 39.0] | +4.7 [+3.7, +5.6] | +3.7 [+2.4, +5.0] | 4.2e-08 |
| 4 players | PSRO4P-2 100.0% | 24.8 [23.9, 25.6] | -0.3 [-1.1, +0.6] | +0.0 [-0.7, +0.7] | 0.98 |

| Parameter | Response, 3 players | Response, 4 players |
|---|---|---|
| cash_reserve | 409 | 165 |
| base_value | 0.787 | 1.08 |
| set_bonus | 1.07 | 0.915 |
| block_bonus | 0.103 | 0.0952 |
| build_reserve | 39.2 | 18.6 |
| trade_margin | 0.34 | 0.125 |
| jail_exit | 0.662 | 0.353 |

### 3 players



| Candidate | Win % [95% CI] | Candidate − PSRO-3 (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| Response | 38.0 [37.1, 39.0] | +3.7 [+2.4, +5.0] | 4.2e-08 |
| PSRO-3 | 34.3 [33.4, 35.2] | – | – |
| PSRO-1 | 34.1 [33.2, 35.0] | -0.2 [-1.4, +1.0] | 0.75 |
| PSRO-4 | 33.6 [32.6, 34.5] | -0.7 [-1.9, +0.5] | 0.46 |
(games per candidate: 10000; a fair share is 33.3%)

### 4 players



| Candidate | Win % [95% CI] | Candidate − PSRO4P-2 (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| Response | 24.8 [23.9, 25.6] | +0.0 [-0.7, +0.7] | 0.98 |
| PSRO4P-2 | 24.7 [23.9, 25.6] | – | – |
(games per candidate: 10000; a fair share is 25.0%)

Run time (s): psro 7631, analysis 77, evaluation 664, transfer 172, check 675 on 4 processes.
