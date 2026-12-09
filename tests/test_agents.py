import pytest

from monopoly_sim import (
    PARAM_BOUNDS, PARAM_NAMES, PRESETS, GameState, ParametricAgent, Params, Rules,
    TradeOffer, get_board,
)

BOARD = get_board()
P = Params(cash_reserve=100, base_value=1.0, set_bonus=1.0, block_bonus=0.5,
           build_reserve=200, trade_margin=0.25, jail_exit=0.5)


def agent(**changes):
    values = dict(zip(PARAM_NAMES, P.as_vector()))
    values.update(changes)
    return ParametricAgent("A", Params(**values))


def state(n=3):
    return GameState(BOARD, Rules(), n)


def test_params_round_trip_and_bounds():
    assert Params.from_vector(P.as_vector()) == P
    assert set(PARAM_BOUNDS) == set(PARAM_NAMES)
    for params in PRESETS.values():
        assert len(params.as_vector()) == len(PARAM_NAMES)


def test_value_uses_own_and_opponent_set_shares():
    s, a = state(), agent()
    s.owner[1] = 0
    assert a.value(s, 0, 3) == pytest.approx(60 * (1 + 1.0))          # completes my set
    assert a.value(s, 1, 3) == pytest.approx(60 * (1 + 0.5))          # blocks an opponent
    s.owner[6], s.owner[9] = 0, 2
    assert a.value(s, 0, 8) == pytest.approx(100 * (1 + 0.5 + 0.25))  # half mine, half theirs
    s.owner[5] = s.owner[15] = 0
    assert a.value(s, 0, 25) == pytest.approx(200 * (1 + 2 / 3))      # stations form a set


def test_buy_respects_value_and_reserve():
    s = state()
    assert agent().buy(s, 0, 3)
    s.money[0] = 150                                                    # 150 - 60 < 100
    assert not agent().buy(s, 0, 3)
    s.money[0] = 1500
    assert not agent(base_value=0.5).buy(s, 0, 3)                       # worth 30 < 60


def test_max_bid():
    s, a = state(), agent()
    s.owner[1] = 0
    assert a.max_bid(s, 0, 3) == 120
    s.money[0] = 150
    assert a.max_bid(s, 0, 3) == 50
    s.money[0] = 50
    assert a.max_bid(s, 0, 3) == 0


def test_build_plan_is_even_greedy_and_keeps_reserve():
    s, a = state(), agent()
    s.owner[1] = s.owner[3] = 0
    s.money[0] = 300                                                    # 2 houses keep >= 200
    assert a.build(s, 0) == [3, 1]                                      # Brown 2 gains more rent
    s.mortgaged[1] = True
    assert a.build(s, 0) == []


def test_unmortgage_keeps_build_reserve():
    s, a = state(), agent()
    s.owner[1] = s.owner[39] = 0
    s.mortgaged[1] = s.mortgaged[39] = True
    s.money[0] = 450                                                    # 450 - 220 = 230 >= 200
    assert a.unmortgage(s, 0) == [39]


def test_proposes_cash_for_missing_piece_and_responder_decides():
    s = state()
    s.owner[1], s.owner[3] = 0, 1
    offer = agent().propose_trade(s, 0)
    assert offer == TradeOffer(0, 1, take=(3,), cash=96)               # 120 / 1.25
    # Responder values Brown 2 at 60 * 1.5 = 90 and wants 25% more than that.
    assert not agent().accept_trade(s, 1, offer)
    assert agent(trade_margin=0.0, block_bonus=0.0).accept_trade(s, 1, offer)


def test_prefers_swap_when_both_complete_a_set():
    s = state()
    s.owner[13] = s.owner[14] = 0                                       # seat 0 needs Pink 1
    s.owner[1] = 0                                                      # seat 1 needs Brown 1
    s.owner[11] = s.owner[3] = 1
    offer = agent().propose_trade(s, 0)
    assert offer == TradeOffer(0, 1, give=(1,), take=(11,))


def test_no_offer_without_a_completing_piece():
    s = state()
    s.owner[1], s.owner[6] = 0, 1
    assert agent().propose_trade(s, 0) is None


def test_leave_jail_early():
    s, a = state(), agent()
    assert a.leave_jail_early(s, 0)                                     # all unowned
    for i in BOARD.properties[:20]:
        s.owner[i] = 1
    assert not a.leave_jail_early(s, 0)                                 # 8/28 unowned < 0.5
    s2 = state()
    s2.money[0] = 120                                                   # 120 - 50 < 100
    assert not a.leave_jail_early(s2, 0)
    s2.jail_cards[0] = 1
    assert a.leave_jail_early(s2, 0)


def test_liquidation_order_least_valuable_first():
    s, a = state(), agent()
    s.owner[1] = s.owner[3] = s.owner[39] = 0
    order = a.liquidation_order(s, 0)
    assert order[0] in (1, 3) and order[-1] == 39


def test_refused_offer_is_not_repeated_until_ownership_changes():
    s, a = state(), agent()
    s.owner[1], s.owner[3] = 0, 1
    a.new_game(0, 0)
    offer = a.propose_trade(s, 0)
    a.trade_result(s, 0, offer, accepted=False)
    assert a.propose_trade(s, 0) is None
    s.owner[6] = 2                                                      # something changed hands
    assert a.propose_trade(s, 0) == offer
    a.trade_result(s, 0, offer, accepted=False)
    a.new_game(0, 0)                                                    # memory is per game
    assert a.propose_trade(s, 0) == offer


def test_unit_cube_mapping():
    from monopoly_sim import params_from_unit, params_to_unit
    p = PRESETS["Balanced"]
    assert params_from_unit(params_to_unit(p)).as_vector() == pytest.approx(p.as_vector())
    assert params_from_unit([0.0] * 7).as_vector() == [PARAM_BOUNDS[n][0] for n in PARAM_NAMES]
    assert params_to_unit(PRESETS["BuyAll"])[1] == 1.0                  # clipped to the bounds
