# Phase 3, continued: PSRO iterations 5 and later at three players

Same PSRO run as phase 3 (same settings and seeds), continued. Payoff = win share; a fair share is 33.3%. Intervals: 95% bootstrap over games.

## A. PSRO

| Iteration | Equilibrium before the step | Search started from | Response vs mixture (pts above fair) [95% CI] |
|---|---|---|---|
| 1 | Builder 92.2%, Balanced 7.8% | Builder | +13.8 [+11.1, +16.9] |
| 2 | PSRO-1 100.0% | PSRO-1 | +11.7 [+8.7, +14.8] |
| 3 | PSRO-2 74.5%, PSRO-1 25.5% | PSRO-2 | +7.0 [+4.4, +9.1] |
| 4 | PSRO-3 71.5%, PSRO-1 28.5% | PSRO-3 | +0.8 [-1.2, +2.7] |
| 5 | PSRO-3 57.4%, PSRO-1 28.2%, PSRO-4 14.5% | PSRO-3 | +5.7 [+3.6, +7.9] |
| 6 | PSRO-5 66.4%, PSRO-3 33.6% | PSRO-5 | +2.6 [+0.0, +5.2] |
| 7 | PSRO-6 55.2%, PSRO-3 44.8% | PSRO-6 | +0.2 [-1.7, +2.7] |
| 8 | PSRO-6 48.6%, PSRO-3 44.9%, PSRO-7 6.5% | PSRO-7 | +2.8 [+1.0, +5.3] |

Final meta-game (17 strategies): equilibrium PSRO-7 47.2%, PSRO-3 36.0%, PSRO-8 16.8% (regret 0.00 pts).

| Strategy | Win % vs uniform mix [95% CI] | alpha-Rank mass [95% CI] | Ranked first | Regret if all play it |
|---|---|---|---|---|
| PSRO-4 | 45.0 [44.5, 45.5] | 0.437 [0.000, 1.000] | 66.0% | 5.9 pts |
| PSRO-5 | 45.4 [44.7, 45.9] | 0.273 [0.000, 1.000] | 27.0% | 7.7 pts |
| PSRO-8 | 43.4 [42.3, 44.5] | 0.143 [0.000, 0.241] | 1.0% | 6.8 pts |
| PSRO-7 | 45.3 [44.4, 46.1] | 0.097 [0.000, 0.387] | 6.0% | 8.0 pts |
| PSRO-6 | 44.7 [44.0, 45.4] | 0.037 [0.000, 0.058] | 0.0% | 9.2 pts |
| PSRO-2 | 43.0 [42.5, 43.5] | 0.012 [0.000, 0.075] | 0.0% | 7.3 pts |
| PSRO-3 | 43.9 [43.5, 44.5] | 0.001 [0.000, 0.053] | 0.0% | 10.6 pts |
| PSRO-1 | 45.0 [44.5, 45.5] | 0.000 [0.000, 0.000] | 0.0% | 17.1 pts |
| Blocker | 27.8 [27.2, 28.3] | 0.000 [0.000, 0.000] | 0.0% | 20.6 pts |
| Builder | 35.0 [34.3, 35.6] | 0.000 [0.000, 0.000] | 0.0% | 13.0 pts |
| Aggressive | 30.2 [29.5, 30.9] | 0.000 [0.000, 0.000] | 0.0% | 18.8 pts |
| Collector | 30.2 [29.7, 30.9] | 0.000 [0.000, 0.000] | 0.0% | 20.7 pts |
| Balanced | 33.0 [31.8, 33.9] | 0.000 [0.000, 0.000] | 0.0% | 16.4 pts |
| BuyAll | 20.5 [19.9, 21.2] | 0.000 [0.000, 0.000] | 0.0% | 52.7 pts |
| Cautious | 25.1 [24.5, 25.8] | 0.000 [0.000, 0.000] | 0.0% | 36.7 pts |
| Hoarder | 0.1 [0.1, 0.1] | 0.000 [0.000, 0.000] | 0.0% | 66.7 pts |
| Random | 9.1 [8.8, 9.5] | 0.000 [0.000, 0.000] | 0.0% | 56.3 pts |

Parameters of the new responses:

| Parameter | PSRO-5 | PSRO-6 | PSRO-7 | PSRO-8 |
|---|---|---|---|---|
| cash_reserve | 506 | 575 | 544 | 663 |
| base_value | 0.81 | 0.747 | 0.759 | 0.709 |
| set_bonus | 1.32 | 1.57 | 1.48 | 1.26 |
| block_bonus | 0.126 | 0.107 | 0.05 | 0.0363 |
| build_reserve | 21.9 | 24.2 | 30.1 | 41.9 |
| trade_margin | 0.48 | 0.537 | 0.525 | 0.451 |
| jail_exit | 0.548 | 0.744 | 0.595 | 0.472 |

## B. Exploitability check

A fresh best response to the final equilibrium plays 10000 games against it, as do the equilibrium strategies (same games).

Response: 34.1% [33.2, 35.0], +0.8 pts above the fair share; +1.8 [+0.6, +3.0] pts against PSRO-7 (p = 0.0049).

### Check



| Candidate | Win % [95% CI] | Candidate − PSRO-7 (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO-8 | 34.2 [33.3, 35.2] | +2.0 [+0.8, +3.1] | 0.0025 |
| Response | 34.1 [33.2, 35.0] | +1.8 [+0.6, +3.0] | 0.0049 |
| PSRO-3 | 32.3 [31.4, 33.3] | +0.0 [-1.2, +1.3] | 0.95 |
| PSRO-7 | 32.3 [31.4, 33.2] | – | – |
(games per candidate: 10000; a fair share is 33.3%)

## C. Evaluation

Every candidate plays the same 4500 games per pool; differences against Builder use a paired test with Holm correction.

### Core presets

Opponents drawn uniformly from Balanced, Cautious, Aggressive, Collector, Blocker, Builder.

| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO-1 | 54.5 [53.0, 55.9] | +9.7 [+7.8, +11.6] | 0 |
| PSRO-3 | 51.6 [50.2, 53.1] | +6.9 [+5.0, +8.8] | 9.1e-12 |
| Robust | 51.0 [49.6, 52.5] | +6.3 [+4.3, +8.2] | 1.3e-09 |
| PSRO-2 | 50.3 [48.8, 51.7] | +5.5 [+3.6, +7.4] | 7.3e-08 |
| PSRO-4 | 48.0 [46.6, 49.5] | +3.3 [+1.3, +5.2] | 0.0038 |
| Builder | 44.8 [43.3, 46.2] | – | – |
| PSRO-6 | 43.6 [42.1, 45.0] | -1.2 [-3.2, +0.8] | 0.36 |
| PSRO-5 | 43.4 [42.0, 44.9] | -1.4 [-3.3, +0.6] | 0.36 |
| PSRO-7 | 42.0 [40.6, 43.5] | -2.7 [-4.7, -0.7] | 0.021 |
| Balanced | 40.0 [38.6, 41.4] | -4.8 [-6.3, -3.3] | 3.3e-09 |
| PSRO-8 | 38.8 [37.4, 40.3] | -5.9 [-7.9, -4.0] | 1.9e-08 |
| Aggressive | 38.7 [37.3, 40.1] | -6.1 [-7.7, -4.4] | 6.2e-12 |
| Collector | 35.4 [34.1, 36.9] | -9.3 [-10.9, -7.7] | 0 |
| Blocker | 20.9 [19.8, 22.1] | -23.8 [-25.5, -22.2] | 0 |
| Cautious | 20.7 [19.5, 21.9] | -24.1 [-25.8, -22.3] | 0 |
(games per candidate: 4500; a fair share is 33.3%)

### Held-out pool

The held-out pool of phase 2 (30 random parameter vectors and the random agent), never used for tuning.

| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO-1 | 77.2 [75.9, 78.4] | +19.5 [+17.8, +21.2] | 0 |
| Robust | 70.9 [69.6, 72.2] | +13.3 [+11.5, +15.1] | 0 |
| PSRO-2 | 70.6 [69.2, 71.9] | +12.9 [+11.2, +14.6] | 0 |
| PSRO-7 | 69.9 [68.5, 71.2] | +12.2 [+10.4, +14.0] | 0 |
| PSRO-5 | 69.6 [68.2, 70.9] | +11.9 [+10.1, +13.7] | 0 |
| PSRO-6 | 69.3 [67.9, 70.6] | +11.6 [+9.8, +13.4] | 0 |
| PSRO-4 | 68.7 [67.3, 70.0] | +11.0 [+9.3, +12.8] | 0 |
| PSRO-8 | 67.5 [66.1, 68.8] | +9.8 [+8.0, +11.6] | 0 |
| PSRO-3 | 65.9 [64.5, 67.3] | +8.3 [+6.5, +10.1] | 0 |
| Aggressive | 59.3 [57.9, 60.7] | +1.7 [-0.0, +3.4] | 0.11 |
| Collector | 58.2 [56.8, 59.7] | +0.6 [-1.0, +2.2] | 0.47 |
| Builder | 57.6 [56.2, 59.1] | – | – |
| Balanced | 54.6 [53.1, 56.0] | -3.1 [-4.6, -1.6] | 0.00022 |
| Blocker | 53.9 [52.5, 55.4] | -3.7 [-5.5, -2.0] | 8.2e-05 |
| Cautious | 50.3 [48.9, 51.8] | -7.3 [-9.1, -5.5] | 4.4e-15 |
(games per candidate: 4500; a fair share is 33.3%)

### Final 3-player equilibrium

Opponents drawn from PSRO-7 47.2%, PSRO-3 36.0%, PSRO-8 16.8%.

| Candidate | Win % [95% CI] | Candidate − Builder (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| PSRO-8 | 34.1 [32.7, 35.5] | +12.3 [+10.5, +14.1] | 0 |
| PSRO-3 | 33.7 [32.3, 35.1] | +11.9 [+10.3, +13.6] | 0 |
| PSRO-7 | 33.7 [32.3, 35.1] | +11.9 [+10.1, +13.7] | 0 |
| PSRO-5 | 33.4 [32.1, 34.8] | +11.6 [+9.9, +13.4] | 0 |
| PSRO-4 | 33.3 [32.0, 34.7] | +11.5 [+9.8, +13.3] | 0 |
| Robust | 32.2 [30.9, 33.6] | +10.4 [+8.7, +12.1] | 0 |
| PSRO-6 | 32.0 [30.6, 33.3] | +10.2 [+8.3, +12.0] | 0 |
| PSRO-2 | 31.3 [29.9, 32.6] | +9.5 [+7.8, +11.1] | 0 |
| PSRO-1 | 25.3 [24.0, 26.6] | +3.5 [+1.9, +5.1] | 6.6e-05 |
| Builder | 21.8 [20.6, 23.0] | – | – |
| Blocker | 20.1 [18.9, 21.3] | -1.7 [-3.2, -0.3] | 0.019 |
| Balanced | 19.3 [18.2, 20.5] | -2.5 [-3.9, -1.1] | 0.0011 |
| Collector | 17.4 [16.3, 18.5] | -4.4 [-5.8, -3.1] | 2.7e-10 |
| Aggressive | 17.0 [16.0, 18.2] | -4.8 [-6.1, -3.4] | 5.2e-12 |
| Cautious | 14.5 [13.5, 15.6] | -7.3 [-8.7, -5.8] | 0 |
(games per candidate: 4500; a fair share is 33.3%)

Run time (s): psro 2009, analysis 38, check 294, evaluation 700 on 4 processes.
