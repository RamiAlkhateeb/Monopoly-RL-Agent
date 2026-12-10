# Why the 3-player strategies fail at 4-player tables

Opponent populations: **eq3** = final 3-player PSRO equilibrium (PSRO-7 47.2%, PSRO-3 36.0%, PSRO-8 16.8%); **eq4** = final 4-player PSRO equilibrium (PSRO4P-2 100.0%). Standard rules. Settings and seeds in `config.json`.

## A. Table size and opponents

Normalised win share = win share × number of players (1.00 = fair share), with 95% intervals; 3000 games per cell, the same games for every candidate.

### Opponents from eq3

| Strategy | 2 players | 3 players | 4 players | 5 players |
|---|---|---|---|---|
| PSRO-7 | 1.08 [1.04, 1.12] | 1.03 [0.98, 1.08] | 0.94 [0.88, 1.00] | 0.82 [0.75, 0.88] |
| PSRO-3 | 0.79 [0.76, 0.83] | 0.98 [0.93, 1.03] | 1.38 [1.31, 1.45] | 1.54 [1.46, 1.63] |
| PSRO-8 | 1.23 [1.19, 1.26] | 1.03 [0.98, 1.08] | 0.54 [0.50, 0.59] | 0.20 [0.16, 0.23] |
| PSRO4P-2 | 0.42 [0.39, 0.45] | 0.59 [0.55, 0.63] | 1.00 [0.94, 1.06] | 1.33 [1.25, 1.41] |
| Builder | 0.42 [0.39, 0.45] | 0.62 [0.57, 0.66] | 1.03 [0.97, 1.09] | 1.41 [1.34, 1.50] |

### Opponents from eq4

| Strategy | 2 players | 3 players | 4 players | 5 players |
|---|---|---|---|---|
| PSRO-7 | 1.62 [1.59, 1.64] | 1.06 [1.01, 1.11] | 0.14 [0.11, 0.17] | 0.00 [0.00, 0.01] |
| PSRO-3 | 1.60 [1.57, 1.63] | 1.13 [1.07, 1.18] | 0.16 [0.13, 0.19] | 0.01 [0.00, 0.02] |
| PSRO-8 | 1.58 [1.55, 1.61] | 0.98 [0.93, 1.03] | 0.12 [0.10, 0.15] | 0.00 [0.00, 0.01] |
| PSRO4P-2 | 1.00 [0.96, 1.03] | 1.02 [0.97, 1.07] | 1.02 [0.96, 1.08] | 0.98 [0.91, 1.05] |
| Builder | 0.95 [0.91, 0.98] | 0.99 [0.94, 1.04] | 0.97 [0.91, 1.03] | 0.93 [0.86, 1.00] |

### Without trading: 3 players, opponents from eq3

Same seeds, seats and opponents as the 3-player cell above, with trading switched off.

| Strategy | With trading | Without trading |
|---|---|---|
| PSRO-7 | 1.03 [0.98, 1.08] | 1.00 [0.95, 1.05] |
| PSRO-3 | 0.98 [0.93, 1.03] | 1.08 [1.03, 1.14] |
| PSRO-8 | 1.03 [0.98, 1.08] | 0.90 [0.85, 0.95] |
| PSRO4P-2 | 0.59 [0.55, 0.63] | 1.38 [1.33, 1.43] |
| Builder | 0.62 [0.57, 0.66] | 1.41 [1.36, 1.46] |

## T. Transfer between table sizes

Normalised win share (1.00 = fair share) against the equilibrium of each table size; 4500 games per cell, the same games for every candidate.

| Strategy | 3 players vs eq3 | 4 players vs eq4 |
|---|---|---|
| PSRO-1 | 0.80 [0.76, 0.84] | 0.49 [0.45, 0.53] |
| PSRO-2 | 0.94 [0.90, 0.98] | 0.14 [0.12, 0.16] |
| PSRO-3 | 1.01 [0.97, 1.05] | 0.15 [0.13, 0.17] |
| PSRO-4 | 1.00 [0.96, 1.04] | 0.13 [0.11, 0.16] |
| PSRO-5 | 0.98 [0.94, 1.02] | 0.12 [0.10, 0.14] |
| PSRO-6 | 0.95 [0.91, 0.99] | 0.10 [0.09, 0.12] |
| PSRO-7 | 1.01 [0.97, 1.06] | 0.11 [0.09, 0.13] |
| PSRO-8 | 1.01 [0.97, 1.06] | 0.10 [0.08, 0.12] |
| PSRO4P-1 | 0.52 [0.48, 0.55] | 0.71 [0.66, 0.75] |
| PSRO4P-2 | 0.65 [0.62, 0.69] | 1.00 [0.95, 1.05] |
| PSRO4P-3 | 0.69 [0.66, 0.73] | 0.95 [0.90, 1.00] |
| PSRO4P-4 | 0.76 [0.72, 0.80] | 0.88 [0.84, 0.93] |
| Builder | 0.65 [0.62, 0.69] | 0.95 [0.90, 1.00] |
| Aggressive | 0.57 [0.53, 0.60] | 0.59 [0.55, 0.64] |

## B. How the games are played

Per-game means for the strategy's seat; the last row of each table is the average opponent seat in the same games (for the first strategy listed). Declined at list price: share of affordable unowned properties landed on and not bought. Auction price: total paid at auctions / total list price of those properties.

### 3 players against eq3 (home of the 3-player strategies)

| Strategy | Norm. share | Properties acquired | Declined at list price | Share via auction | Auction price / list | Trades | P(full set) | First set (round) | Houses built | Rent received | Rent paid | P(bankrupt) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PSRO-7 | 1.03 | 7.6 | 0.90 | 0.90 | 0.55 | 1.5 | 0.90 | 12 | 16.2 | 1523 | 1565 | 0.66 |
| PSRO-3 | 0.98 | 9.7 | 0.81 | 0.85 | 0.72 | 1.8 | 0.91 | 12 | 20.0 | 1714 | 1416 | 0.67 |
| PSRO-8 | 1.03 | 6.5 | 0.93 | 0.91 | 0.36 | 1.4 | 0.88 | 14 | 13.6 | 1344 | 1794 | 0.66 |
| PSRO4P-2 | 0.59 | 12.3 | 0.05 | 0.67 | 0.78 | 2.0 | 0.96 | 11 | 17.8 | 1586 | 1313 | 0.80 |
| Builder | 0.62 | 12.1 | 0.09 | 0.67 | 0.79 | 2.1 | 0.96 | 11 | 18.3 | 1500 | 1281 | 0.79 |
| *opponents* | – | 8.4 | 0.87 | 0.88 | 0.59 | 1.6 | 0.90 | 12 | 17.5 | 1555 | 1534 | 0.67 |

Game length: 44 rounds on average; 0% of games reach the round limit.

### 4 players against eq4 (home of the 4-player strategies)

| Strategy | Norm. share | Properties acquired | Declined at list price | Share via auction | Auction price / list | Trades | P(full set) | First set (round) | Houses built | Rent received | Rent paid | P(bankrupt) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PSRO-7 | 0.14 | 2.4 | 0.98 | 0.96 | 0.46 | 1.0 | 0.11 | 21 | 1.4 | 193 | 2499 | 0.97 |
| PSRO-3 | 0.16 | 4.0 | 0.77 | 0.60 | 0.56 | 2.0 | 0.15 | 21 | 1.8 | 262 | 2552 | 0.96 |
| PSRO-8 | 0.12 | 2.2 | 0.99 | 0.96 | 0.43 | 1.0 | 0.10 | 21 | 1.3 | 168 | 2479 | 0.97 |
| PSRO4P-2 | 1.02 | 6.9 | 0.01 | 0.17 | 0.89 | 3.0 | 0.85 | 12 | 14.5 | 1660 | 1654 | 0.74 |
| Builder | 0.97 | 6.7 | 0.01 | 0.15 | 0.88 | 2.9 | 0.84 | 12 | 14.7 | 1649 | 1647 | 0.76 |
| *opponents* | – | 8.4 | 0.03 | 0.42 | 1.00 | 3.1 | 0.90 | 10 | 19.1 | 2211 | 1443 | 0.68 |

Game length: 49 rounds on average; 0% of games reach the round limit.

### 4 players against eq3

| Strategy | Norm. share | Properties acquired | Declined at list price | Share via auction | Auction price / list | Trades | P(full set) | First set (round) | Houses built | Rent received | Rent paid | P(bankrupt) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PSRO-7 | 0.94 | 5.9 | 0.92 | 0.92 | 0.66 | 1.6 | 0.80 | 11 | 14.3 | 1512 | 1657 | 0.77 |
| PSRO-3 | 1.38 | 8.8 | 0.81 | 0.88 | 0.81 | 2.2 | 0.88 | 9 | 22.8 | 2248 | 1429 | 0.65 |
| PSRO-8 | 0.54 | 4.0 | 0.96 | 0.94 | 0.43 | 1.3 | 0.58 | 14 | 8.0 | 791 | 1923 | 0.86 |
| PSRO4P-2 | 1.00 | 11.4 | 0.05 | 0.75 | 0.89 | 2.1 | 0.96 | 8 | 22.1 | 2235 | 1232 | 0.75 |
| Builder | 1.03 | 11.4 | 0.09 | 0.75 | 0.89 | 2.5 | 0.96 | 8 | 23.6 | 2201 | 1225 | 0.74 |
| *opponents* | – | 6.8 | 0.89 | 0.90 | 0.69 | 1.7 | 0.81 | 10 | 16.9 | 1692 | 1643 | 0.74 |

Game length: 42 rounds on average; 0% of games reach the round limit.

### 3 players against eq4

| Strategy | Norm. share | Properties acquired | Declined at list price | Share via auction | Auction price / list | Trades | P(full set) | First set (round) | Houses built | Rent received | Rent paid | P(bankrupt) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PSRO-7 | 1.06 | 6.3 | 0.93 | 0.90 | 0.39 | 1.9 | 0.65 | 23 | 10.6 | 1161 | 2471 | 0.65 |
| PSRO-3 | 1.13 | 7.6 | 0.75 | 0.72 | 0.48 | 2.4 | 0.70 | 22 | 10.5 | 1170 | 2308 | 0.62 |
| PSRO-8 | 0.98 | 6.1 | 0.94 | 0.91 | 0.37 | 1.9 | 0.59 | 23 | 9.8 | 1071 | 2540 | 0.67 |
| PSRO4P-2 | 1.02 | 9.1 | 0.02 | 0.25 | 0.53 | 3.1 | 0.92 | 13 | 15.9 | 1573 | 1534 | 0.66 |
| Builder | 0.99 | 8.7 | 0.03 | 0.22 | 0.52 | 3.0 | 0.93 | 13 | 16.0 | 1541 | 1477 | 0.67 |
| *opponents* | – | 10.5 | 0.04 | 0.49 | 0.84 | 2.9 | 0.95 | 13 | 20.5 | 2094 | 1439 | 0.68 |

Game length: 57 rounds on average; 0% of games reach the round limit.

### 3 players against eq3, no trading

| Strategy | Norm. share | Properties acquired | Declined at list price | Share via auction | Auction price / list | Trades | P(full set) | First set (round) | Houses built | Rent received | Rent paid | P(bankrupt) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PSRO-7 | 1.00 | 8.4 | 0.88 | 0.88 | 0.59 | 0.0 | 0.63 | 14 | 12.8 | 2070 | 2271 | 0.63 |
| PSRO-3 | 1.08 | 10.4 | 0.77 | 0.82 | 0.76 | 0.0 | 0.70 | 13 | 17.3 | 2746 | 2066 | 0.59 |
| PSRO-8 | 0.90 | 7.1 | 0.91 | 0.89 | 0.41 | 0.0 | 0.52 | 17 | 9.4 | 1776 | 2641 | 0.64 |
| PSRO4P-2 | 1.38 | 13.1 | 0.06 | 0.65 | 0.84 | 0.0 | 0.83 | 12 | 22.6 | 3612 | 1660 | 0.50 |
| Builder | 1.41 | 12.8 | 0.09 | 0.65 | 0.85 | 0.0 | 0.82 | 12 | 22.8 | 3652 | 1635 | 0.49 |
| *opponents* | – | 9.1 | 0.84 | 0.86 | 0.63 | 0.0 | 0.67 | 13 | 14.8 | 2299 | 2198 | 0.63 |

Game length: 66 rounds on average; 6% of games reach the round limit.

## C. Parameter swaps

PSRO-7 (main strategy of eq3) and PSRO4P-2 (main strategy of eq4), each with one parameter (or the pair cash_reserve + base_value) replaced by the other's value. Difference to the unchanged strategy (pts, paired, Holm-corrected over the 8 swaps of each strategy); 4500 games per candidate.

| Parameter | PSRO-7 value | PSRO4P-2 value | PSRO-7 with the other's value, 3 players | PSRO-7 with the other's value, 4 players | PSRO4P-2 with the other's value, 3 players | PSRO4P-2 with the other's value, 4 players |
|---|---|---|---|---|---|---|
| cash_reserve | 544 | 32.7 | -2.6 [-3.9, -1.3]* | +0.0 [-0.1, +0.2] | +9.8 [+8.3, +11.4]* | -0.5 [-1.7, +0.7] |
| base_value | 0.759 | 1.1 | -1.4 [-3.2, +0.5] | +19.6 [+18.3, +20.9]* | +9.5 [+7.7, +11.2]* | -22.5 [-23.9, -21.2]* |
| set_bonus | 1.48 | 0.854 | -1.1 [-2.2, +0.0] | -0.3 [-0.5, -0.1] | -1.2 [-2.1, -0.3]* | -5.1 [-6.1, -4.1]* |
| block_bonus | 0.05 | 0.251 | -3.1 [-4.6, -1.7]* | +0.2 [-0.2, +0.7] | +1.5 [+0.4, +2.6]* | +1.1 [+0.4, +1.8]* |
| build_reserve | 30.1 | 28.6 | +0.0 [-0.2, +0.2] | -0.0 [-0.1, +0.0] | -0.1 [-0.4, +0.2] | -0.1 [-0.3, +0.1] |
| trade_margin | 0.525 | 0.196 | -1.6 [-2.4, -0.9]* | +6.0 [+5.2, +6.7]* | +3.1 [+2.1, +4.1]* | -19.7 [-21.0, -18.4]* |
| jail_exit | 0.595 | 0.337 | -0.8 [-1.5, -0.1] | +0.2 [-0.0, +0.5] | -0.5 [-1.1, +0.0] | -0.0 [-0.7, +0.6] |
| cash_reserve+base_value | – | – | -12.4 [-14.2, -10.6]* | +22.3 [+20.9, +23.6]* | +10.2 [+8.5, +12.0]* | -22.7 [-24.1, -21.4]* |

Unchanged strategies (win %): PSRO-7 33.6 at 3 players; PSRO-7 2.8 at 4 players; PSRO4P-2 21.2 at 3 players; PSRO4P-2 25.7 at 4 players. * = Holm-corrected p < 0.05.

Run time (s): factorial 247, transfer 270, swaps 313 on 4 processes.
