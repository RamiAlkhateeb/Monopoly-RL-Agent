import random

import pytest

from monopoly_sim import (
    THESIS_STRATEGIES, Game, GameState, Player, Rules, Strategy, get_board,
    run_tournament, thesis_players, wilson_interval,
)
from monopoly_sim.board import GO_TO_JAIL, STATION, STREET, UTILITY

IRRATIONAL = Strategy(0, 0, 0, 0, 0, 0, 0, 0)   # values money only
BUYER = Strategy(3, 0, 0, 0, 0, 0, 0, 0)        # values rent x3, no margins


class ScriptedDice:
    """Stands in for random.Random: returns the given rolls, fails if more are asked for."""

    def __init__(self, rolls):
        self.rolls = list(rolls)

    def randint(self, a, b):
        if not self.rolls:
            raise AssertionError("unexpected extra dice roll")
        return self.rolls.pop(0)


def game(strategies, rules=None, rolls=()):
    players = [Player(f"P{i}", s) for i, s in enumerate(strategies)]
    return Game(players, rules or Rules.small(), rng=ScriptedDice(rolls))


# ------------------------------------------------------------------ boards
def test_small_board_matches_thesis():
    b = get_board("small")
    assert b.size == 11 and len(b.properties) == 10
    assert sorted(len(m) for m in b.groups.values()) == [2, 2, 3, 3]
    hamadanya = next(s for s in b.spaces if s.name == "Hamadanya Street")
    assert (hamadanya.cost, hamadanya.rents) == (300, (20,))
    assert b.buildable_groups == () and b.jail_index is None


def test_classic_board_shape():
    b = get_board("classic")
    kinds = [s.kind for s in b.spaces]
    assert b.size == 40 and len(b.properties) == 28
    assert kinds.count(STREET) == 22 and kinds.count(STATION) == 4 and kinds.count(UTILITY) == 2
    assert len(b.groups) == 8 and len(b.buildable_groups) == 8
    assert b.jail_index == 10 and b.spaces[30].kind == GO_TO_JAIL


def test_rules_validation():
    with pytest.raises(ValueError):
        Rules.small(max_rounds=0)
    with pytest.raises(ValueError):
        Rules.small(doubles_rule=True)          # one die cannot roll doubles


# ------------------------------------------------------------------ rent
def test_rents_classic():
    s = GameState(get_board("classic"), Rules.classic(), 3)
    assert s.rent(1) == 0                        # unowned
    s.owner[1] = 0
    assert s.rent(1) == 2
    s.owner[3] = 0
    assert s.rent(1) == 4                        # full colour group doubles base rent
    s.houses[1] = 2
    assert s.rent(1) == 30
    s.owner[5] = 0
    assert s.rent(5) == 25
    s.owner[15] = s.owner[25] = s.owner[35] = 0
    assert s.rent(5) == 200                      # four stations
    s.owner[12] = 1
    assert s.rent(12, dice_total=8) == 32
    s.owner[28] = 1
    assert s.rent(12, dice_total=8) == 80
    assert s.property_rents() == [s.rent(i) for i in range(40)]
    assert s.total_rent(0) == 30 + 8 + 4 * 200   # Brown 2 unimproved in a full group: 2 x 4
    assert s.net_worth(0) == 1500 + 60 + 60 + 2 * 50 + 4 * 200


# ------------------------------------------------------------------ buying & auctions
def test_player_buys_at_list_price():
    g = game([BUYER, IRRATIONAL], rolls=[1])     # lands on Hamra Street (60)
    g.play_turn(0)
    assert g.state.owner[1] == 0 and g.state.money[0] == 440
    assert g.stats["buys"] == 1


def test_declined_square_is_auctioned_in_increments():
    g = game([IRRATIONAL, BUYER], rolls=[1])
    g.play_turn(0)
    assert g.state.owner[1] == 1                 # the buyer wins the auction ...
    assert g.state.money[1] == 490               # ... with the first increment
    assert g.state.money[0] == 500


def test_nobody_bids_square_stays_with_bank():
    g = game([IRRATIONAL, IRRATIONAL], rolls=[1])
    g.play_turn(0)
    assert g.state.owner[1] is None and g.state.money == [500, 500]
    assert g.stats["unsold_auctions"] == 1


def test_cannot_bid_more_than_own_money():
    g = game([IRRATIONAL, BUYER], rolls=[1])
    g.state.money[1] = 5
    g.play_turn(0)
    assert g.state.owner[1] is None and g.state.money[1] == 5


# ------------------------------------------------------------------ trading
def _homs_trade_setup(seller_strategy):
    g = game([seller_strategy, BUYER])
    s = g.state
    s.owner[1] = s.owner[2] = 1                  # buyer owns two of the three Homs streets
    s.owner[3] = 0                               # seller owns the third
    return g


def test_trade_is_applied():
    g = _homs_trade_setup(IRRATIONAL)
    g._offer_sales(0)
    # Buyer's gain from completing the group: 3 * (80 - 32) = 144, so it offers 144.
    assert g.state.owner[3] == 1
    assert g.state.money == [644, 356]
    assert g.stats["trades"] == 1


def test_sale_accepted_on_gain_not_absolute_value():
    # Seller's value after the sale is 644 (>= 600) but its gain is only 144 (< 600).
    g = _homs_trade_setup(Strategy(0, 0, 0, 0, 600, 0, 0, 0))
    g._offer_sales(0)
    assert g.state.owner[3] == 0 and g.state.money == [500, 500]


def test_streets_with_buildings_cannot_be_traded():
    g = game([IRRATIONAL, BUYER], Rules.classic())
    s = g.state
    s.owner[1] = s.owner[3] = 0
    s.houses[1] = 1
    assert not s.tradable(3)
    g._offer_sales(0)
    assert s.owner[1] == 0 and s.owner[3] == 0


# ------------------------------------------------------------------ bankruptcy
def _bankruptcy_setup(rules):
    g = game([IRRATIONAL, IRRATIONAL, IRRATIONAL], rules, rolls=[4])
    s = g.state
    s.owner[4] = 1                               # Zeraa/University, rent 150
    s.owner[1] = 0
    s.money[0] = 100
    return g


def test_bankrupt_assets_go_to_creditor_and_game_continues():
    g = _bankruptcy_setup(Rules.small())
    g.play_turn(0)
    s = g.state
    assert s.bankrupt[0] and s.money[0] == 0
    assert s.money[1] == 600 and s.owner[1] == 1
    assert g._end_reason() is None               # two players are still in the game


def test_end_on_first_bankruptcy_option():
    g = _bankruptcy_setup(Rules.small(end_on_first_bankruptcy=True))
    g.play_turn(0)
    assert g._end_reason() == "first_bankruptcy"


def test_buildings_sold_at_half_price_to_pay():
    g = game([IRRATIONAL, IRRATIONAL], Rules.classic(), rolls=[1, 3])   # -> Income Tax (200)
    s = g.state
    s.owner[1] = s.owner[3] = 0
    s.houses[1] = s.houses[3] = 2
    s.money[0] = 160
    g.play_turn(0)
    assert not s.bankrupt[0]
    assert s.money[0] == 10                      # 160 + 2 * 25 - 200
    assert (s.houses[1], s.houses[3]) == (1, 1)  # sold evenly


def test_bankrupt_to_bank_returns_properties():
    g = game([IRRATIONAL, IRRATIONAL], Rules.classic(), rolls=[1, 3])
    s = g.state
    s.owner[1] = s.owner[3] = 0
    s.houses[1] = s.houses[3] = 2
    s.money[0] = 60                              # 60 + 4 * 25 = 160 < 200
    g.play_turn(0)
    assert s.bankrupt[0]
    assert s.owner[1] is None and s.owner[3] is None and s.houses[1] == s.houses[3] == 0


# ------------------------------------------------------------------ movement & jail
def test_go_salary_when_passing_go():
    g = game([IRRATIONAL, IRRATIONAL], Rules.classic(), rolls=[1, 3])
    g.state.positions[0] = 38
    g.play_turn(0)
    assert g.state.positions[0] == 2 and g.state.money[0] == 1700


def test_go_to_jail_then_pay_fine_after_three_failed_rolls():
    g = game([IRRATIONAL, IRRATIONAL], Rules.classic(),
             rolls=[1, 3, 1, 2, 2, 3, 3, 4])
    s = g.state
    s.positions[0] = 26
    g.play_turn(0)                               # 26 + 4 = 30: go to jail, no GO salary
    assert s.in_jail[0] and s.positions[0] == 10 and s.money[0] == 1500
    g.play_turn(0)
    g.play_turn(0)
    assert s.in_jail[0] and s.jail_attempts[0] == 2
    g.play_turn(0)                               # third failure: pay 50 and move 7
    assert not s.in_jail[0] and s.positions[0] == 17 and s.money[0] == 1450


def test_double_releases_from_jail_without_extra_roll():
    g = game([IRRATIONAL, IRRATIONAL], Rules.classic(), rolls=[2, 2])
    s = g.state
    s.positions[0], s.in_jail[0] = 10, True
    g.play_turn(0)                               # ScriptedDice fails if rolled again
    assert not s.in_jail[0] and s.positions[0] == 14


def test_three_doubles_send_to_jail():
    g = game([IRRATIONAL, IRRATIONAL], Rules.classic(), rolls=[1, 1, 2, 2, 3, 3])
    g.play_turn(0)
    assert g.state.in_jail[0] and g.state.positions[0] == 10


# ------------------------------------------------------------------ building
def test_builds_best_even_plan_on_full_group():
    g = game([BUYER, IRRATIONAL], Rules.classic(), rolls=[1, 2])   # lands on own Brown 2
    s = g.state
    s.owner[1] = s.owner[3] = 0
    g.play_turn(0)
    # With rent valued x3 and no margins, hotels on both browns maximise the heuristic.
    assert (s.houses[1], s.houses[3]) == (5, 5) and s.money[0] == 1000
    assert not s.tradable(1)


def test_no_building_without_full_group():
    g = game([BUYER, IRRATIONAL], Rules.classic(), rolls=[2, 3])   # lands on Station 1
    g.state.owner[1] = 0
    g.state.money[1] = 0                          # opponent cannot bid for the station
    g.play_turn(0)
    assert g.state.houses[1] == 0


# ------------------------------------------------------------------ results
def test_winner_is_highest_net_worth_not_most_cash():
    g = game([IRRATIONAL, IRRATIONAL])
    s = g.state
    s.money = [100, 50]
    s.owner[4] = 1                               # worth 700
    result = g._result("round_limit", 10)
    assert result.winners == [1] and result.net_worth == [100, 750]


def test_seeded_games_are_reproducible():
    players = thesis_players(["Optimal", "Good", "Greedy"])
    a = run_tournament(players, 30, Rules.small(), seed=7)
    b = run_tournament(players, 30, Rules.small(), seed=7)
    assert a.wins == b.wins and a.rounds == b.rounds
    r1 = Game(players, Rules.classic(), seed=3).play()
    r2 = Game(players, Rules.classic(), seed=3).play()
    assert (r1.net_worth, r1.rounds, r1.stats) == (r2.net_worth, r2.rounds, r2.stats)


def test_tournament_rotates_seats_evenly():
    players = thesis_players(["Optimal", "Good", "Greedy"])
    res = run_tournament(players, 12, Rules.small(), seed=0)
    assert all(n == 12 for n in res.games_played.values())
    assert abs(sum(res.wins.values()) - 12) < 1e-9


@pytest.mark.parametrize("rules,n_games", [(Rules.small(), 300), (Rules.classic(), 25)])
def test_invariants_over_random_games(rules, n_games):
    rng = random.Random(1)
    names = list(THESIS_STRATEGIES)
    for _ in range(n_games):
        players = thesis_players(rng.sample(names, 3))
        g = Game(players, rules, seed=rng.randrange(10 ** 9))
        res = g.play()
        s = g.state
        assert 1 <= res.rounds <= rules.max_rounds
        assert all(m >= 0 for m in s.money)
        assert res.winners and all(not s.bankrupt[w] for w in res.winners)
        for i in s.board.properties:
            o = s.owner[i]
            assert o is None or not s.bankrupt[o]
            if s.houses[i]:
                assert o is not None and s.owns_group(o, i)


def test_wilson_interval():
    lo, hi = wilson_interval(50, 100)
    assert lo == pytest.approx(0.4038, abs=1e-3) and hi == pytest.approx(0.5962, abs=1e-3)
