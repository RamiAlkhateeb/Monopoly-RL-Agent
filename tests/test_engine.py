import random

import pytest

from monopoly_sim import (
    PRESETS, GameState, Rules, TradeOffer, get_board, preset_agents, run_tournament,
    wilson_interval, Game,
)
from monopoly_sim import cards as C
from monopoly_sim.board import CHANCE, COMMUNITY, GO_TO_JAIL, HOTEL, STATION, STREET, UTILITY
from helpers import Stub, make_game

BOARD = get_board()


# ======================================================================= board & cards
def test_board_shape():
    kinds = [s.kind for s in BOARD.spaces]
    assert BOARD.size == 40 and len(BOARD.properties) == 28
    assert kinds.count(STREET) == 22 and kinds.count(STATION) == 4 and kinds.count(UTILITY) == 2
    assert len(BOARD.groups) == 8
    assert BOARD.jail_index == 10 and BOARD.spaces[30].kind == GO_TO_JAIL
    assert [i for i, k in enumerate(kinds) if k == CHANCE] == [7, 22, 36]
    assert [i for i, k in enumerate(kinds) if k == COMMUNITY] == [2, 17, 33]
    assert BOARD.set_of[5] == BOARD.stations and BOARD.set_of[1] == (1, 3)
    assert BOARD.next_of_kind(36, STATION) == 5          # wraps around
    assert [BOARD.next_of_kind(i, UTILITY) for i in (7, 22, 36)] == [12, 28, 12]


def test_decks():
    for deck in (C.chance_deck(), C.community_deck()):
        kinds = [c.kind for c in deck]
        assert len(deck) == 16 and kinds.count(C.JAIL_FREE) == 1 and kinds.count(C.GO_TO_JAIL) == 1


def test_rules_validation():
    with pytest.raises(ValueError):
        Rules(max_rounds=0)
    with pytest.raises(ValueError):
        Rules(auction_increment=0)


# ======================================================================= state
def new_state(n=3):
    return GameState(BOARD, Rules(), n)


def test_rents():
    s = new_state()
    assert s.rent(1) == 0
    s.owner[1] = 0
    assert s.rent(1) == 2
    s.owner[3] = 0
    assert s.rent(1) == 4 and s.rent(3) == 8          # full group doubles base rent
    s.houses[1] = 2
    assert s.rent(1) == 30
    s.mortgaged[3] = True
    assert s.rent(3) == 0                             # mortgaged: no rent
    s.owner[5] = 0
    assert s.rent(5) == 25
    s.owner[15] = s.owner[25] = s.owner[35] = 0
    assert s.rent(5) == 200
    s.owner[12] = 1
    assert s.rent(12, dice_total=8) == 32
    s.owner[28] = 1
    assert s.rent(12, dice_total=8) == 80


def test_net_worth_and_unmortgage_cost():
    s = new_state()
    s.owner[1] = s.owner[3] = 0
    s.houses[1] = 1
    s.mortgaged[3] = True
    assert s.net_worth(0) == 1500 + 60 + 50 + 30
    assert s.unmortgage_cost(3) == 33                 # 30 + 10%
    assert s.unmortgage_cost(37) == 193               # 175 + 17.5 rounded up


def test_building_and_mortgage_legality():
    s = new_state()
    s.owner[1] = 0
    assert not s.can_build(0, 1)                      # group not complete
    s.owner[3] = 0
    assert s.can_build(0, 1) and s.can_build(0, 3)
    s.houses[1] = 1
    assert not s.can_build(0, 1) and s.can_build(0, 3)   # build evenly
    assert s.can_sell_house(0, 1) and not s.can_sell_house(0, 3)
    assert not s.can_mortgage(0, 3)                   # group has a building
    assert not s.tradable(3)
    s.houses[1] = 0
    s.mortgaged[3] = True
    assert not s.can_build(0, 1)                      # mortgage in group blocks building
    assert not s.tradable(3) and s.tradable(1)


# ======================================================================= buying & auctions
def test_buy_at_list_price():
    g = make_game([Stub(buy=True), Stub()], rolls=[1, 2])
    g.play_turn(0)
    assert g.state.owner[3] == 0 and g.state.money[0] == 1440


@pytest.mark.parametrize("bids,winner,price", [
    ((0, 50, 120), 2, 60),       # second highest + increment
    ((0, 100, 100), 1, 100),     # tie: first in turn order after the lander, pays its bid
    ((0, 100, 0), 1, 10),        # single bidder pays the minimum
    ((0, 5, 0), None, 0),        # bids below the increment are ignored
])
def test_auction(bids, winner, price):
    g = make_game([Stub(bid=b) for b in bids], rolls=[1, 2])
    g.play_turn(0)
    assert g.state.owner[3] == winner
    if winner is not None:
        assert g.state.money[winner] == 1500 - price
    else:
        assert g.stats["unsold_auctions"] == 1


def test_bid_capped_at_cash():
    g = make_game([Stub(), Stub(bid=500), Stub(bid=300)], rolls=[1, 2])
    g.state.money[1] = 100
    g.play_turn(0)
    assert g.state.owner[3] == 2 and g.state.money[2] == 1500 - 110


# ======================================================================= rent, building, mortgages
def test_rent_paid_but_not_on_mortgaged():
    g = make_game([Stub(), Stub()], rolls=[1, 2, 1, 2])
    g.state.owner[3] = 1
    g.play_turn(0)
    assert g.state.money == [1496, 1504]
    g.state.positions[0] = 0
    g.state.mortgaged[3] = True
    g.play_turn(0)
    assert g.state.money == [1496, 1504]


def test_engine_skips_illegal_build_steps():
    g = make_game([Stub(build=[1, 1, 3, 1, 6]), Stub()], rolls=[1, 2])
    s = g.state
    s.owner[1] = s.owner[3] = 0
    g.play_turn(0)
    assert (s.houses[1], s.houses[3], s.houses[6]) == (2, 1, 0)
    assert s.money[0] == 1500 - 3 * 50


def test_unmortgage_with_interest():
    g = make_game([Stub(unmortgage=[1]), Stub()], rolls=[1, 2])
    g.state.owner[1] = 0
    g.state.mortgaged[1] = True
    g.play_turn(0)
    assert not g.state.mortgaged[1] and g.state.money[0] == 1500 - 33


def test_raise_cash_sells_buildings_then_mortgages_in_agent_order():
    g = make_game([Stub(liquidation=[1, 5]), Stub()], rolls=[1, 3])   # -> Income Tax 200
    s = g.state
    s.owner[1] = s.owner[3] = s.owner[5] = 0
    s.houses[1] = s.houses[3] = 2
    s.money[0] = 10
    g.play_turn(0)
    # 10 + 4 houses * 25 + Brown 1 (30) + Station 1 (100) = 240; pays 200
    assert s.houses[1] == s.houses[3] == 0
    assert s.mortgaged[1] and s.mortgaged[5] and not s.mortgaged[3]
    assert s.money[0] == 40 and not s.bankrupt[0]


def test_bankruptcy_to_player():
    g = make_game([Stub(), Stub(), Stub()], rolls=[1, 2])
    s = g.state
    s.owner[39] = 1                                   # rent 50
    s.positions[0] = 36
    s.owner[1], s.mortgaged[1] = 0, True
    s.money[0] = 10
    card = next(c for c in g.decks["chance"] if c.kind == C.JAIL_FREE)
    g.decks["chance"].remove(card)
    g.held_cards[0].append(card)
    s.jail_cards[0] = 1
    g.play_turn(0)
    assert s.bankrupt[0] and s.money[0] == 0
    assert s.money[1] == 1510
    assert s.owner[1] == 1 and s.mortgaged[1]         # mortgage is kept
    assert s.jail_cards == [0, 1, 0] and g.held_cards[1] == [card]
    assert g._end_reason() is None


def test_bankruptcy_to_bank():
    g = make_game([Stub(), Stub(), Stub()], rolls=[1, 3])   # -> Income Tax 200
    s = g.state
    s.owner[1] = s.owner[3] = s.owner[5] = 0
    s.houses[1] = s.houses[3] = 1
    s.mortgaged[5] = True
    s.money[0] = 10                                   # 10 + 50 + 30 + 30 = 120 < 200
    card = next(c for c in g.decks["community"] if c.kind == C.JAIL_FREE)
    g.decks["community"].remove(card)
    g.held_cards[0].append(card)
    s.jail_cards[0] = 1
    g.play_turn(0)
    assert s.bankrupt[0]
    for i in (1, 3, 5):
        assert s.owner[i] is None and not s.mortgaged[i] and s.houses[i] == 0
    assert g.decks["community"][-1] is card and len(g.decks["community"]) == 16


def test_end_on_first_bankruptcy_option():
    g = make_game([Stub(), Stub(), Stub()], rolls=[1, 3], end_on_first_bankruptcy=True)
    g.state.money[0] = 10
    g.play_turn(0)
    assert g._end_reason() == "first_bankruptcy"


# ======================================================================= movement & jail
def test_go_salary():
    g = make_game([Stub(), Stub()], rolls=[1, 3])
    g.state.positions[0] = 38
    g.play_turn(0)
    assert g.state.positions[0] == 2 and g.state.money[0] == 1700


def test_go_to_jail_square():
    g = make_game([Stub(), Stub()], rolls=[1, 3])
    g.state.positions[0] = 26
    g.play_turn(0)
    s = g.state
    assert s.in_jail[0] and s.positions[0] == 10 and s.money[0] == 1500


def test_three_doubles():
    g = make_game([Stub(), Stub()], rolls=[1, 1, 2, 2, 3, 3])
    g.play_turn(0)
    assert g.state.in_jail[0] and g.state.positions[0] == 10


def _jailed(agent, rolls, attempts=0):
    g = make_game([agent, Stub()], rolls=rolls)
    s = g.state
    s.positions[0], s.in_jail[0], s.jail_attempts[0] = 10, True, attempts
    return g, s


def test_jail_double_releases_without_extra_roll():
    g, s = _jailed(Stub(), [2, 2])
    g.play_turn(0)                                    # ScriptedDice fails on an extra roll
    assert not s.in_jail[0] and s.positions[0] == 14


def test_jail_failed_roll_stays():
    g, s = _jailed(Stub(), [1, 2])
    g.play_turn(0)
    assert s.in_jail[0] and s.jail_attempts[0] == 1 and s.positions[0] == 10


def test_jail_fine_forced_after_last_attempt():
    g, s = _jailed(Stub(), [1, 2], attempts=2)
    g.play_turn(0)
    assert not s.in_jail[0] and s.positions[0] == 13 and s.money[0] == 1450


def test_jail_pay_early_then_roll():
    g, s = _jailed(Stub(jail_early=True), [1, 2])
    g.play_turn(0)
    assert not s.in_jail[0] and s.positions[0] == 13 and s.money[0] == 1450


def test_jail_card_used_and_returned_to_deck():
    g, s = _jailed(Stub(jail_early=True), [1, 2])
    card = next(c for c in g.decks["community"] if c.kind == C.JAIL_FREE)
    g.decks["community"].remove(card)
    g.held_cards[0].append(card)
    s.jail_cards[0] = 1
    g.play_turn(0)
    assert not s.in_jail[0] and s.money[0] == 1500 and s.jail_cards[0] == 0
    assert g.decks["community"][-1] is card


# ======================================================================= cards
def card_game(card, start, rolls, agents=None, n=2):
    agents = agents or [Stub() for _ in range(n)]
    g = make_game(agents, rolls=rolls, cards=True)
    g.decks[card.deck].insert(0, card)
    g.state.positions[0] = start
    return g, g.state


def test_card_advance_to_go():
    g, s = card_game(C.Card("chance", C.ADVANCE, target=0), 4, [1, 2])
    g.play_turn(0)
    assert s.positions[0] == 0 and s.money[0] == 1700


def test_card_advance_past_go_then_buy():
    g, s = card_game(C.Card("chance", C.ADVANCE, target=5), 33, [1, 2], [Stub(buy=True), Stub()])
    g.play_turn(0)
    assert s.owner[5] == 0 and s.money[0] == 1500 + 200 - 200


def test_card_nearest_station_double_rent():
    g, s = card_game(C.Card("chance", C.NEAREST_STATION), 4, [1, 2])
    s.owner[15] = 1
    g.play_turn(0)
    assert s.positions[0] == 15 and s.money == [1450, 1550]


def test_card_nearest_utility_ten_times_new_roll():
    g, s = card_game(C.Card("chance", C.NEAREST_UTILITY), 19, [1, 2, 3, 4])
    s.owner[28] = 1
    g.play_turn(0)
    assert s.positions[0] == 28 and s.money == [1430, 1570]


def test_card_back_three_to_tax():
    g, s = card_game(C.Card("chance", C.BACK, amount=3), 4, [1, 2])
    g.play_turn(0)
    assert s.positions[0] == 4 and s.money[0] == 1300


def test_card_repairs():
    g, s = card_game(C.Card("chance", C.REPAIRS, amount=25, target=100), 4, [1, 2])
    s.owner[1] = s.owner[3] = 0
    s.houses[1], s.houses[3] = 2, HOTEL
    g.play_turn(0)
    assert s.money[0] == 1500 - (2 * 25 + 100)


def test_card_pay_each_and_collect_each():
    g, s = card_game(C.Card("chance", C.PAY_EACH, amount=50), 4, [1, 2], n=3)
    g.play_turn(0)
    assert s.money == [1400, 1550, 1550]
    g, s = card_game(C.Card("community", C.COLLECT_EACH, amount=10), 14, [1, 2], n=3)
    g.play_turn(0)
    assert s.money == [1520, 1490, 1490]


def test_card_jail_free_is_kept():
    g, s = card_game(C.Card("chance", C.JAIL_FREE), 4, [1, 2])
    g.play_turn(0)
    assert s.jail_cards[0] == 1 and len(g.decks["chance"]) == 16


# ======================================================================= trading
def test_trade_accepted():
    offer = TradeOffer(0, 1, take=(3,), cash=100)
    g = make_game([Stub(offers=[offer]), Stub(accept=True)], rolls=[1, 1, 2, 3])
    g.state.owner[3] = 1
    g._pre_roll(0)
    assert g.state.owner[3] == 0 and g.state.money == [1400, 1600]
    assert g.stats["trades"] == 1


def test_trade_rejected():
    g = make_game([Stub(offers=[TradeOffer(0, 1, take=(3,), cash=100)]), Stub()])
    g.state.owner[3] = 1
    g._pre_roll(0)
    assert g.state.owner[3] == 1 and g.state.money == [1500, 1500]
    assert g.stats["trade_offers"] == 1 and g.stats["trades"] == 0


@pytest.mark.parametrize("offer,setup", [
    (TradeOffer(0, 1, take=(3,)), lambda s: None),                          # not owned
    (TradeOffer(0, 1, take=(3,)), lambda s: (s.owner.__setitem__(1, 1), s.owner.__setitem__(3, 1),
                                             s.houses.__setitem__(1, 1))),  # buildings in group
    (TradeOffer(0, 1, take=(3,)), lambda s: (s.owner.__setitem__(3, 1),
                                             s.mortgaged.__setitem__(3, True))),
    (TradeOffer(0, 1, take=(3,), cash=2000), lambda s: s.owner.__setitem__(3, 1)),
    (TradeOffer(0, 0, take=(3,)), lambda s: s.owner.__setitem__(3, 0)),     # with oneself
    (TradeOffer(0, 1), lambda s: None),                                     # no property
])
def test_invalid_offers_are_refused(offer, setup):
    g = make_game([Stub(offers=[offer]), Stub(accept=True)])
    setup(g.state)
    before = (g.state.owner[:], g.state.money[:])
    g._pre_roll(0)
    assert (g.state.owner, g.state.money) == before
    assert g.stats["invalid_offers"] == 1


# ======================================================================= whole games
def test_seeded_games_are_reproducible():
    agents = preset_agents(["Balanced", "Collector", "Random"])
    a = run_tournament(agents, 30, Rules(), seed=7)
    b = run_tournament(agents, 30, Rules(), seed=7)
    assert a.wins == b.wins and a.rounds == b.rounds and a.stats == b.stats


def test_tournament_rotates_seats():
    res = run_tournament(preset_agents(["Balanced", "Collector", "Blocker"]), 12, Rules(), seed=0)
    assert all(n == 12 for n in res.games_played.values())
    assert abs(sum(res.wins.values()) - 12) < 1e-9


def test_invariants_over_random_games():
    rng = random.Random(1)
    names = list(PRESETS) + ["Random"]
    for _ in range(120):
        agents = preset_agents(rng.sample(names, rng.choice([2, 3, 4])))
        g = Game(agents, Rules(max_rounds=150), seed=rng.randrange(10 ** 9))
        res = g.play()
        s = g.state
        assert 1 <= res.rounds <= 150
        assert all(m >= 0 for m in s.money)
        assert res.winners and all(not s.bankrupt[w] for w in res.winners)
        for i in BOARD.properties:
            o = s.owner[i]
            assert o is None or not s.bankrupt[o]
            if o is None:
                assert not s.mortgaged[i] and s.houses[i] == 0
        for group in BOARD.groups.values():
            hs = [s.houses[j] for j in group]
            if any(hs):
                o = s.owner[group[0]]
                assert all(s.owner[j] == o and not s.mortgaged[j] for j in group)
                assert max(hs) - min(hs) <= 1
        for p in range(len(agents)):
            assert s.jail_cards[p] == len(g.held_cards[p])
            if s.bankrupt[p]:
                assert s.jail_cards[p] == 0
        for deck in ("chance", "community"):
            held = sum(1 for cards in g.held_cards for c in cards if c.deck == deck)
            assert len(g.decks[deck]) + held == 16
        seat = res.seat_stats
        total = lambda k: sum(st[k] for st in seat)  # noqa: E731
        assert total("buys") == res.stats.get("buys", 0)
        assert total("auction_wins") == res.stats.get("auctions", 0)
        assert total("trades") == 2 * res.stats.get("trades", 0)
        assert total("trades_in") == total("trades_out") and total("trade_cash") == 0
        assert total("rent_paid") == total("rent_received")
        assert total("houses_built") == res.stats.get("houses_built", 0)
        assert total("bankruptcies_caused") <= res.stats.get("bankruptcies", 0)
        for p, st in enumerate(seat):
            assert (st["bankrupt_round"] > 0) == s.bankrupt[p]
            assert st["properties_end"] == len(s.owned_by(p))
            assert st["auction_spend"] <= st["auction_list"] * 10
            if st["sets_end"]:
                assert 0 < st["first_set_round"] <= res.rounds


def test_wilson_interval():
    lo, hi = wilson_interval(50, 100)
    assert lo == pytest.approx(0.4038, abs=1e-3) and hi == pytest.approx(0.5962, abs=1e-3)
