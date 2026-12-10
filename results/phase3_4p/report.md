# Phase 3: PSRO for 4-player tables

Payoff = win share; with 4 players a fair share is 25%. Standard rules. Settings and seeds in `config.json`.

## A. PSRO with 4 players

Start: the 4-player meta-game of phase 3 (9 strategies: the core presets, the 3-player Tuned, Robust and PSRO-4; 400 games per profile). Same procedure as the 3-player run: 15 generations of 24 candidates, 400 games each, per iteration. Intervals: 95% bootstrap over games.

| Iteration | Equilibrium before the step | Search started from | Response vs mixture (pts above fair) [95% CI] | Response − start strategy (pts) [95% CI] | Exploitability found (pts) |
|---|---|---|---|---|---|
| 1 | Aggressive 100.0% | Aggressive | +6.2 [+2.1, +12.1] | +6.2 [+2.1, +12.1] | 6.2 |
| 2 | Builder 100.0% | Builder | -0.5 [-4.4, +3.9] | -0.5 [-4.4, +3.9] | 0.0 |
| 3 | Builder 100.0% | Builder | +1.8 [-3.4, +5.8] | +1.8 [-3.4, +5.8] | 1.8 |
| 4 | PSRO4P-3 100.0% | PSRO4P-3 | -0.8 [-5.3, +3.4] | -0.8 [-5.3, +3.4] | 0.0 |

Final meta-game (13 strategies): equilibrium PSRO4P-3 100.0% (regret 0.00 pts).

| Strategy | Win % vs uniform mix [95% CI] | alpha-Rank mass [95% CI] | Ranked first | Regret if all play it |
|---|---|---|---|---|
| PSRO4P-4 | 24.9 [23.6, 26.1] | 0.955 [0.000, 1.000] | 54.0% | 0.0 pts |
| PSRO4P-2 | 30.7 [29.9, 31.3] | 0.044 [0.000, 1.000] | 18.0% | 0.0 pts |
| PSRO4P-3 | 30.8 [29.8, 31.8] | 0.001 [0.000, 1.000] | 8.0% | 0.0 pts |
| Builder | 34.2 [33.5, 34.9] | 0.000 [0.000, 1.000] | 15.0% | 1.8 pts |
| PSRO4P-1 | 33.9 [33.1, 34.5] | 0.000 [0.000, 0.003] | 0.0% | 2.3 pts |
| Tuned | 34.8 [34.0, 35.6] | 0.000 [0.000, 0.916] | 5.0% | 1.8 pts |
| Aggressive | 29.5 [28.5, 30.3] | 0.000 [0.000, 0.002] | 0.0% | 6.2 pts |
| Balanced | 28.3 [26.9, 29.7] | 0.000 [0.000, 0.000] | 0.0% | 42.8 pts |
| Blocker | 12.2 [11.6, 12.9] | 0.000 [0.000, 0.001] | 0.0% | 7.5 pts |
| Collector | 26.9 [26.1, 27.6] | 0.000 [0.000, 0.000] | 0.0% | 12.0 pts |
| Robust | 17.8 [16.7, 18.8] | 0.000 [0.000, 0.000] | 0.0% | 24.5 pts |
| PSRO-4 | 15.2 [14.3, 15.9] | 0.000 [0.000, 0.000] | 0.0% | 9.5 pts |
| Cautious | 5.8 [5.5, 6.3] | 0.000 [0.000, 0.000] | 0.0% | 56.0 pts |

Parameters of the 4-player responses (Builder and the 3-player PSRO-4 for reference):

| Parameter | Builder | PSRO-4 (3 players) | PSRO4P-1 | PSRO4P-2 | PSRO4P-3 | PSRO4P-4 |
|---|---|---|---|---|---|---|
| cash_reserve | 50 | 517 | 84.7 | 32.7 | 82.8 | 183 |
| base_value | 1 | 0.873 | 1.25 | 1.1 | 1.07 | 1.06 |
| set_bonus | 1.2 | 1.22 | 1.19 | 0.854 | 0.996 | 0.829 |
| block_bonus | 0.3 | 0.0633 | 0.152 | 0.251 | 0.0739 | 0.0858 |
| build_reserve | 0 | 27.7 | 18.6 | 28.6 | 47.2 | 40.9 |
| trade_margin | 0.2 | 0.346 | 0.197 | 0.196 | 0.24 | 0.241 |
| jail_exit | 0.5 | 0.463 | 0.0951 | 0.337 | 0.392 | 0.464 |

## B. Evaluation in 4-player games

Every candidate plays the same 4500 games per pool; differences against Builder use a paired test with Holm correction.

### Core presets

Opponents drawn uniformly from Balanced, Cautious, Aggressive, Collector, Blocker, Builder.

| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO4P-1 | 39.5 [38.1, 41.0] | +4.6 [+3.0, +6.1] | 1.9e-08 |
| Tuned | 39.5 [38.1, 40.9] | +4.5 [+2.9, +6.1] | 1.1e-07 |
| Aggressive | 36.5 [35.1, 37.9] | +1.5 [-0.1, +3.1] | 0.063 |
| Builder | 35.0 [33.6, 36.4] | – | – |
| PSRO4P-2 | 32.5 [31.1, 33.8] | -2.5 [-3.8, -1.2] | 0.00019 |
| PSRO4P-3 | 32.3 [31.0, 33.7] | -2.6 [-3.9, -1.4] | 6.4e-05 |
| Collector | 30.0 [28.7, 31.4] | -4.9 [-6.4, -3.5] | 3.4e-10 |
| Balanced | 28.8 [27.5, 30.2] | -6.1 [-7.4, -4.9] | 0 |
| PSRO4P-4 | 21.5 [20.3, 22.7] | -13.5 [-14.9, -12.0] | 0 |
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
| Collector | 52.1 [50.7, 53.6] | +6.4 [+4.8, +8.1] | 4.1e-13 |
| Aggressive | 51.3 [49.9, 52.8] | +5.6 [+3.9, +7.3] | 7.1e-10 |
| Tuned | 46.6 [45.1, 48.0] | +0.9 [-0.8, +2.6] | 0.63 |
| Builder | 45.7 [44.2, 47.1] | – | – |
| PSRO4P-3 | 45.1 [43.6, 46.5] | -0.6 [-2.0, +0.7] | 0.63 |
| PSRO4P-2 | 44.7 [43.2, 46.1] | -1.0 [-2.4, +0.4] | 0.51 |
| PSRO4P-1 | 44.4 [43.0, 45.9] | -1.2 [-2.8, +0.4] | 0.51 |
| Blocker | 43.2 [41.7, 44.6] | -2.5 [-4.2, -0.8] | 0.025 |
| Balanced | 42.9 [41.5, 44.4] | -2.8 [-4.2, -1.3] | 0.001 |
| PSRO4P-4 | 39.0 [37.5, 40.4] | -6.7 [-8.2, -5.2] | 0 |
| Cautious | 32.4 [31.0, 33.8] | -13.3 [-15.0, -11.6] | 0 |
(games per candidate: 4500; a fair share is 25.0%)

### Final 4-player PSRO equilibrium

Opponents drawn from PSRO4P-3 100.0%.

| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO4P-4 | 27.4 [26.1, 28.7] | +3.0 [+1.9, +4.2] | 7.4e-07 |
| PSRO4P-3 | 26.0 [24.8, 27.3] | +1.7 [+0.7, +2.7] | 0.002 |
| PSRO4P-2 | 24.9 [23.7, 26.2] | +0.6 [-0.4, +1.5] | 0.26 |
| Builder | 24.4 [23.1, 25.6] | – | – |
| Tuned | 20.0 [18.8, 21.1] | -4.4 [-5.7, -3.1] | 3.5e-10 |
| PSRO4P-1 | 19.7 [18.6, 20.9] | -4.7 [-6.0, -3.4] | 7.9e-12 |
| Balanced | 19.6 [18.4, 20.8] | -4.8 [-6.1, -3.5] | 7.9e-12 |
| Aggressive | 15.1 [14.1, 16.2] | -9.2 [-10.5, -7.9] | 0 |
| Collector | 13.9 [12.9, 15.0] | -10.4 [-11.7, -9.2] | 0 |
| PSRO-4 | 11.8 [10.9, 12.8] | -12.5 [-14.0, -11.0] | 0 |
| Robust | 9.8 [9.0, 10.7] | -14.5 [-16.0, -13.0] | 0 |
| Blocker | 3.2 [2.8, 3.8] | -21.1 [-22.4, -19.8] | 0 |
| Cautious | 1.8 [1.4, 2.2] | -22.6 [-23.9, -21.3] | 0 |
(games per candidate: 4500; a fair share is 25.0%)

## C. Transfer between table sizes

Each candidate plays against opponents drawn from the final PSRO equilibrium of each table size (3 players: PSRO-3 57.4%, PSRO-1 28.2%, PSRO-4 14.5%; 4 players: PSRO4P-3 100.0%).

| Strategy | 3 players (fair 33.3%) | 4 players (fair 25.0%) |
|---|---|---|
| Builder | 23.0 | 22.2 |
| Aggressive | 16.0 | 15.3 |
| PSRO-1 | 34.1 | 12.7 |
| PSRO-2 | 31.0 | 13.7 |
| PSRO-3 | 32.6 | 14.5 |
| PSRO-4 | 35.5 | 13.0 |
| PSRO4P-1 | 20.2 | 19.6 |
| PSRO4P-2 | 21.8 | 23.6 |
| PSRO4P-3 | 25.3 | 25.2 |
| PSRO4P-4 | 28.8 | 26.5 |

### 3 players, against the 3-player equilibrium



| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO-4 | 35.5 [34.1, 36.9] | +12.5 [+10.7, +14.3] | 0 |
| PSRO-1 | 34.1 [32.7, 35.5] | +11.0 [+9.2, +12.9] | 0 |
| PSRO-3 | 32.6 [31.2, 33.9] | +9.5 [+7.8, +11.2] | 0 |
| PSRO-2 | 31.0 [29.7, 32.4] | +8.0 [+6.3, +9.7] | 0 |
| PSRO4P-4 | 28.8 [27.5, 30.2] | +5.8 [+4.3, +7.2] | 1.6e-14 |
| PSRO4P-3 | 25.3 [24.0, 26.6] | +2.2 [+1.0, +3.5] | 0.001 |
| Builder | 23.0 [21.8, 24.3] | – | – |
| PSRO4P-2 | 21.8 [20.7, 23.1] | -1.2 [-2.5, +0.1] | 0.064 |
| PSRO4P-1 | 20.2 [19.1, 21.4] | -2.8 [-4.2, -1.5] | 0.00016 |
| Aggressive | 16.0 [14.9, 17.1] | -7.1 [-8.4, -5.7] | 0 |
(games per candidate: 4500; a fair share is 33.3%)

### 4 players, against the 4-player equilibrium



| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO4P-4 | 26.5 [25.2, 27.8] | +4.2 [+3.1, +5.4] | 1.6e-12 |
| PSRO4P-3 | 25.2 [23.9, 26.5] | +2.9 [+1.9, +3.9] | 4.1e-08 |
| PSRO4P-2 | 23.6 [22.4, 24.9] | +1.4 [+0.4, +2.4] | 0.006 |
| Builder | 22.2 [21.1, 23.5] | – | – |
| PSRO4P-1 | 19.6 [18.4, 20.8] | -2.7 [-3.9, -1.4] | 8.3e-05 |
| Aggressive | 15.3 [14.3, 16.4] | -6.9 [-8.2, -5.6] | 0 |
| PSRO-3 | 14.5 [13.5, 15.6] | -7.7 [-9.3, -6.2] | 0 |
| PSRO-2 | 13.7 [12.7, 14.7] | -8.6 [-10.1, -7.0] | 0 |
| PSRO-4 | 13.0 [12.0, 14.0] | -9.3 [-10.8, -7.7] | 0 |
| PSRO-1 | 12.7 [11.7, 13.7] | -9.6 [-11.1, -8.0] | 0 |
(games per candidate: 4500; a fair share is 25.0%)

Run time (s): psro 2884, analysis 31, evaluation 662, transfer 168 on 4 processes.
