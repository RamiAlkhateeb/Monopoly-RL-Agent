# Phase 2 results

Three-player games, standard rules (round limit 200). Payoff = win share. Seed 2026; settings in `config.json`.

## A. Meta-game of the hand-designed strategies

9 strategies, 165 profiles, 900 games per profile (same seeds for every profile). Intervals: 95% bootstrap over games (200 resamples). alpha-Rank: alpha = 50, population 50.

| Strategy | Win % vs uniform mix [95% CI] | alpha-Rank mass [95% CI] | Ranked first | Regret if all play it |
|---|---|---|---|---|
| Builder | 50.1 [49.3, 50.8] | 1.000 [1.000, 1.000] | 100.0% | 1.1 pts |
| Aggressive | 43.5 [42.9, 44.0] | 0.000 [0.000, 0.000] | 0.0% | 4.2 pts |
| Balanced | 47.7 [46.6, 48.9] | 0.000 [0.000, 0.000] | 0.0% | 16.4 pts |
| Collector | 42.7 [42.3, 43.2] | 0.000 [0.000, 0.000] | 0.0% | 13.1 pts |
| Blocker | 34.1 [33.5, 34.6] | 0.000 [0.000, 0.000] | 0.0% | 20.6 pts |
| BuyAll | 28.5 [27.8, 29.2] | 0.000 [0.000, 0.000] | 0.0% | 24.9 pts |
| Cautious | 38.2 [37.4, 39.0] | 0.000 [0.000, 0.000] | 0.0% | 29.7 pts |
| Hoarder | 0.4 [0.4, 0.4] | 0.000 [0.000, 0.000] | 0.0% | 66.7 pts |
| Random | 14.9 [14.1, 15.7] | 0.000 [0.000, 0.000] | 0.0% | 47.9 pts |

Win share (%) of the row strategy against two copies of the column strategy (33.3 = even):

| row \ vs 2x | Balanced | Cautious | Aggressive | Collector | Blocker | Builder | BuyAll | Hoarder | Random |
|---|---|---|---|---|---|---|---|---|---|
| Balanced | 33.3 | 63.0 | 35.8 | 46.4 | 35.9 | 34.4 | 44.0 | 100.0 | 79.9 |
| Cautious | 12.7 | 33.3 | 25.7 | 33.7 | 18.0 | 18.4 | 51.6 | 100.0 | 81.1 |
| Aggressive | 49.8 | 56.4 | 33.3 | 32.3 | 40.8 | 19.7 | 52.6 | 100.0 | 79.2 |
| Collector | 34.8 | 46.8 | 32.6 | 33.3 | 37.2 | 26.9 | 58.2 | 100.0 | 79.9 |
| Blocker | 33.0 | 46.8 | 7.6 | 11.4 | 33.3 | 9.4 | 34.8 | 100.0 | 81.2 |
| Builder | 46.4 | 60.8 | 37.6 | 40.3 | 41.2 | 33.3 | 53.2 | 100.0 | 80.0 |
| BuyAll | 38.9 | 58.3 | 7.3 | 8.0 | 53.9 | 8.2 | 33.3 | 100.0 | 76.7 |
| Hoarder | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 33.3 | 0.0 |
| Random | 8.9 | 13.4 | 8.0 | 8.1 | 9.4 | 7.8 | 20.7 | 100.0 | 33.3 |

Symmetric equilibria found by replicator dynamics (uniform start plus 9 random starts; strategies with at least 1% weight):

- Builder 92.2%, Balanced 7.8% (regret 0.00 pts)

alpha-Rank mass for other values of alpha (population 50):

| Strategy | alpha=1 | alpha=5 | alpha=10 | alpha=25 | alpha=50 | alpha=100 |
|---|---|---|---|---|---|---|
| Builder | 0.903 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| Aggressive | 0.051 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Balanced | 0.025 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Collector | 0.019 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Blocker | 0.001 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| BuyAll | 0.001 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Cautious | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Hoarder | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Random | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

## B. Tuned best response

Cross-entropy search over the 7 parameters against opponents drawn uniformly from Balanced, Cautious, Aggressive, Collector, Blocker, Builder. 30 generations of 24 candidates (elite 6), 300 new games per generation, shared by all candidates. Start: the centre of the parameter box.

| Generation | Win % of search mean | Best candidate | Population average |
|---|---|---|---|
| 0 | 28.0 | 41.0 | 22.1 |
| 3 | 40.7 | 43.7 | 36.8 |
| 6 | 36.3 | 40.0 | 36.8 |
| 9 | 44.7 | 45.3 | 43.2 |
| 12 | 41.7 | 42.0 | 39.2 |
| 15 | 38.0 | 45.3 | 41.0 |
| 18 | 42.7 | 42.7 | 39.1 |
| 21 | 43.0 | 45.0 | 41.6 |
| 24 | 47.3 | 48.0 | 45.5 |
| 27 | 45.7 | 50.7 | 46.1 |
| 29 | 39.0 | 44.0 | 40.0 |

| Parameter | Tuned | Balanced (hand-set) |
|---|---|---|
| cash_reserve | 228.788 | 150 |
| base_value | 1.1422 | 1 |
| set_bonus | 2.0138 | 1 |
| block_bonus | 1.2455 | 0.5 |
| build_reserve | 25.8195 | 200 |
| trade_margin | 0.5253 | 0.2 |
| jail_exit | 0.5888 | 0.3 |

## C. Evaluation on new games

Every candidate plays the same 4500 games (same seeds, seats and opponents), so differences are tested with a paired test; p-values are Holm-corrected. A fair share is 33.3%.

### Against the training pool

Opponents drawn from Balanced, Cautious, Aggressive, Collector, Blocker, Builder.

| Candidate | Win % [95% CI] | Candidate − Tuned (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| Builder | 44.4 [43.0, 45.9] | +0.6 [-1.1, +2.3] | 0.47 |
| Tuned | 43.8 [42.3, 45.2] | – | – |
| Balanced | 41.3 [39.9, 42.7] | -2.5 [-4.2, -0.8] | 0.0071 |
| Aggressive | 37.9 [36.5, 39.3] | -5.9 [-7.5, -4.2] | 7.2e-12 |
| Collector | 35.2 [33.8, 36.6] | -8.6 [-10.2, -6.9] | 0 |
| BuyAll | 26.9 [25.6, 28.2] | -16.9 [-18.5, -15.2] | 0 |
| Blocker | 20.9 [19.7, 22.1] | -22.9 [-24.5, -21.3] | 0 |
| Cautious | 20.6 [19.5, 21.9] | -23.1 [-24.9, -21.3] | 0 |
| Random | 9.1 [8.3, 10.0] | -34.6 [-36.3, -33.0] | 0 |

### Against the held-out pool

Opponents never seen in tuning: 30 parameter vectors drawn uniformly from the parameter box, plus the random agent.

| Candidate | Win % [95% CI] | Candidate − Tuned (pts) [95% CI] | p (paired, Holm) |
|---|---|---|---|
| Aggressive | 61.2 [59.8, 62.7] | +8.2 [+6.5, +9.9] | 0 |
| Builder | 59.6 [58.1, 61.0] | +6.5 [+4.8, +8.2] | 1.1e-12 |
| BuyAll | 59.1 [57.7, 60.6] | +6.1 [+4.3, +7.9] | 2.5e-10 |
| Collector | 57.8 [56.4, 59.3] | +4.8 [+3.0, +6.6] | 5.2e-07 |
| Balanced | 55.2 [53.8, 56.7] | +2.2 [+0.5, +3.9] | 0.035 |
| Blocker | 53.6 [52.2, 55.1] | +0.6 [-1.0, +2.2] | 0.47 |
| Tuned | 53.0 [51.6, 54.5] | – | – |
| Cautious | 50.7 [49.3, 52.2] | -2.3 [-4.1, -0.5] | 0.035 |
| Random | 19.2 [18.1, 20.4] | -33.8 [-35.6, -32.0] | 0 |

Run time: meta-game 360s, tuning 580s, evaluation 310s on 4 processes.
