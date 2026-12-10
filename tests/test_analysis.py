import random

import pytest

from monopoly_sim import (
    PRESETS, GameSpec, ParametricAgent, Params, Rules, build_metagame, analyse, evaluate,
    holdout_pool, play_games, preset_agents, run_tournament, tune, PARAM_BOUNDS, PARAM_NAMES,
)
from monopoly_sim.metagame import MetaGame, SymmetricGame, profiles, stationary_distribution
from monopoly_sim.stats import holm, paired_comparison, percentile, two_proportion_test
from monopoly_sim.tuning import CrossEntropySearch

FAST = Rules(max_rounds=60)


# ======================================================================= statistics
def test_holm():
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert holm([0.5, 0.9]) == [1.0, 1.0]


def test_paired_comparison():
    c = paired_comparison([1, 1, 0, 1], [0, 1, 0, 0])
    assert c.diff == 0.5 and c.n == 4
    assert c.p_value == pytest.approx(0.0833, abs=1e-3)
    same = paired_comparison([1, 0, 1], [1, 0, 1])
    assert same.diff == 0 and same.p_value == 1.0


def test_two_proportion_and_percentile():
    assert two_proportion_test(50, 100, 50, 100) == 1.0
    assert two_proportion_test(60, 100, 40, 100) == pytest.approx(0.00468, abs=1e-4)
    assert percentile([4, 1, 3, 2], 50) == 2.5


# ======================================================================= runner
def test_parallel_results_equal_serial():
    specs = lambda: [GameSpec(tuple(preset_agents(["Balanced", "Collector", "Random"])), s)
                     for s in range(6)]
    assert play_games(specs(), FAST, workers=1) == play_games(specs(), FAST, workers=2)


def test_one_agent_object_cannot_take_two_seats():
    a = ParametricAgent("A", PRESETS["Balanced"])
    with pytest.raises(ValueError):
        play_games([GameSpec((a, a), 1)])


def test_tournament_independent_of_workers():
    players = preset_agents(["Balanced", "Builder", "Random"])
    a = run_tournament(players, 9, FAST, seed=3, workers=1)
    b = run_tournament(players, 9, FAST, seed=3, workers=2)
    assert a.wins == b.wins and a.rounds == b.rounds


# ======================================================================= evaluation
def test_identical_candidates_play_identical_games():
    ev = evaluate({"A": PRESETS["Balanced"], "B": "Balanced", "C": "Hoarder"},
                  {"Collector": "Collector", "Random": "Random"}, games=12, rules=FAST, seed=1)
    assert ev.games == 12
    assert ev.shares["A"] == ev.shares["B"]
    c = ev.compare("A", "B")
    assert c.diff == 0 and c.p_value == 1.0
    assert ev.win_rate("A") > ev.win_rate("C")
    assert "Holm" in ev.table("A")


def test_holdout_pool():
    pool = holdout_pool(5, seed=1)
    assert pool == holdout_pool(5, seed=1) and len(pool) == 6 and pool["Random"] == "Random"
    for name, params in pool.items():
        if name != "Random":
            for v, n in zip(params.as_vector(), PARAM_NAMES):
                lo, hi = PARAM_BOUNDS[n]
                assert lo <= v <= hi


# ======================================================================= meta-game maths
def rock_paper_scissors():
    beats = {(0, 2), (1, 0), (2, 1)}
    table = {}
    for a, b in profiles(3, 2):
        if a == b:
            table[(a, b)] = {a: 0.5}
        else:
            table[(a, b)] = {a: float((a, b) in beats), b: float((b, a) in beats)}
    return SymmetricGame(table, 3, 2)


def dominance_3p():
    """Strategy 1 always beats strategy 0; ties between 1s are split."""
    table = {}
    for p in profiles(2, 3):
        k = p.count(1)
        table[p] = {0: 1 / 3} if k == 0 else ({1: 1 / 3} if k == 3 else {0: 0.0, 1: 1 / k})
    return SymmetricGame(table, 2, 3)


def test_rock_paper_scissors():
    g = rock_paper_scissors()
    assert g.fitness([1 / 3] * 3) == pytest.approx([0.5] * 3)
    assert g.regret([1 / 3] * 3) == pytest.approx(0)
    assert g.pure_regret(0) == pytest.approx(0.5)
    assert g.alpharank(alpha=5, population=20) == pytest.approx([1 / 3] * 3)


def test_dominant_strategy():
    g = dominance_3p()
    assert g.replicator([0.9, 0.1])[1] > 0.999
    assert g.pure_regret(1) == pytest.approx(0)
    assert g.pure_regret(0) == pytest.approx(1 - 1 / 3)
    assert g.alpharank(alpha=10, population=20)[1] > 0.99


def test_fitness_matches_brute_force():
    rng = random.Random(0)
    table = {p: {s: rng.random() for s in set(p)} for p in profiles(3, 3)}
    g = SymmetricGame(table, 3, 3)
    x = [0.2, 0.5, 0.3]
    f = g.fitness(x)
    for i in range(3):
        brute = sum(x[j] * x[k] * table[tuple(sorted((i, j, k)))][i]
                    for j in range(3) for k in range(3))
        assert f[i] == pytest.approx(brute)


def test_alpharank_neutral_game_is_uniform():
    g = SymmetricGame({p: {s: 1 / 3 for s in set(p)} for p in profiles(4, 3)}, 4, 3)
    assert g.alpharank(alpha=50, population=30) == pytest.approx([0.25] * 4)


def test_stationary_distribution():
    assert stationary_distribution([[0.5, 0.5], [0.25, 0.75]]) == pytest.approx([1 / 3, 2 / 3])
    assert stationary_distribution([[0.9, 0.1], [0.0, 1.0]]) == pytest.approx([0.0, 1.0])


def test_missing_profile_is_an_error():
    with pytest.raises(ValueError):
        SymmetricGame({(0, 0): {0: 0.5}}, 2, 2)


# ======================================================================= meta-game from games
def test_build_metagame_and_analysis(tmp_path):
    strategies = {"Balanced": "Balanced", "Hoarder": "Hoarder"}
    meta = build_metagame(strategies, num_players=2, games_per_profile=4, rules=FAST, seed=0)
    assert set(meta.samples) == {(0, 0), (0, 1), (1, 1)}
    assert all(len(rows) == 4 for rows in meta.samples.values())
    assert all(sum(r) == pytest.approx(1.0) for r in meta.samples[(0, 1)])
    assert all(r == (0.5,) for r in meta.samples[(0, 0)])
    assert meta.table()[(0, 1)][0] > meta.table()[(0, 1)][1]
    parallel = build_metagame(strategies, num_players=2, games_per_profile=4, rules=FAST, seed=0,
                              workers=2)
    assert parallel.samples == meta.samples

    path = str(tmp_path / "meta.json.gz")
    meta.save(path, strategies)
    assert MetaGame.load(path).samples == meta.samples

    result = analyse(meta, alpha=10, population=10, bootstrap=5, replicator_starts=2)
    assert sum(result.alpharank) == pytest.approx(1.0)
    assert result.alpharank[0] > result.alpharank[1]
    assert set(result.to_dict()) == {"alpha", "population", "bootstrap", "strategies", "equilibria"}


# ======================================================================= tuning
def test_cross_entropy_search_finds_maximum():
    target = [0.2, 0.8, 0.5]
    search = CrossEntropySearch(3, random.Random(0), population=20, elite=5)
    for _ in range(40):
        pts = search.ask()
        search.tell([-sum((a - b) ** 2 for a, b in zip(p, target)) for p in pts])
    assert search.mean == pytest.approx(target, abs=0.05)


def test_tune_is_reproducible():
    kwargs = dict(num_players=2, generations=2, population=4, elite=2, games=4, rules=FAST, seed=0)
    a = tune({"Balanced": "Balanced"}, **kwargs)
    b = tune({"Balanced": "Balanced"}, **kwargs)
    assert a.params == b.params and len(a.history) == 2
    assert a.history[0].mean_score == b.history[0].mean_score


# ======================================================================= extension and PSRO
def test_extending_a_metagame_equals_building_it_whole(tmp_path):
    from monopoly_sim import load_strategies
    small = {"Balanced": "Balanced", "Builder": "Builder"}
    full = dict(small, Tuned=PRESETS["Collector"])
    base = build_metagame(small, 3, 3, FAST, seed=5)
    extended = build_metagame(full, 3, 3, FAST, seed=5, base=base)
    whole = build_metagame(full, 3, 3, FAST, seed=5)
    assert extended.samples == whole.samples and extended.seed == 5
    with pytest.raises(ValueError):
        build_metagame(full, 3, 3, FAST, seed=6, base=base)
    path = str(tmp_path / "m.json.gz")
    extended.save(path, full, FAST)
    assert MetaGame.load(path).seed == 5
    assert load_strategies(path) == full


def test_topping_up_a_metagame_equals_building_it_whole():
    small = {"Balanced": "Balanced", "Builder": "Builder"}
    full = dict(small, Tuned=PRESETS["Collector"])
    base = build_metagame(small, 3, 2, FAST, seed=5)
    more = build_metagame(small, 3, 5, FAST, seed=5, base=base)
    assert more.samples == build_metagame(small, 3, 5, FAST, seed=5).samples
    both = build_metagame(full, 3, 5, FAST, seed=5, base=base)
    assert both.samples == build_metagame(full, 3, 5, FAST, seed=5).samples
    with pytest.raises(ValueError):
        build_metagame(small, 3, 1, FAST, seed=5, base=base)


def test_psro_adds_responses():
    from monopoly_sim import psro
    strategies = {"Balanced": "Balanced", "Hoarder": "Hoarder"}
    meta = build_metagame(strategies, 2, 4, FAST, seed=1)
    seen = []
    out, meta2, steps = psro(strategies, meta, 2, dict(generations=1, population=3, elite=1, games=4),
                             FAST, seed=0, bootstrap=3, on_step=lambda s, m, st: seen.append(st.iteration))
    assert list(out) == ["Balanced", "Hoarder", "PSRO-1", "PSRO-2"] and seen == [1, 2]
    assert meta2.names == list(out) and len(meta2.samples) == len(profiles(4, 2))
    first = steps[0]
    assert first.start == "Balanced" and first.mixture == pytest.approx([1.0, 0.0])
    assert first.exploitability >= first.response_gain - 1e-12
    assert set(first.to_dict()) >= {"mixture", "response", "exploitability", "tuning"}


def test_psro_resumed_equals_uninterrupted():
    from monopoly_sim import psro
    strategies = {"Balanced": "Balanced", "Builder": "Builder"}
    meta = build_metagame(strategies, 2, 4, FAST, seed=1)
    opts = dict(generations=1, population=3, elite=1, games=4)
    whole, meta_whole, _ = psro(strategies, meta, 2, opts, FAST, seed=3, bootstrap=2)
    half, meta_half, _ = psro(strategies, meta, 1, opts, FAST, seed=3, bootstrap=2)
    rest, meta_rest, steps = psro(half, meta_half, 1, opts, FAST, seed=3, bootstrap=2, first_index=2)
    assert rest == whole and meta_rest.samples == meta_whole.samples
    assert steps[0].iteration == 2 and steps[0].response_name == "PSRO-2"


def test_exploitability_check():
    from monopoly_sim import exploitability_check
    strategies = {"Balanced": "Balanced", "Builder": "Builder", "Hoarder": "Hoarder"}
    opts = dict(generations=1, population=3, elite=1, games=4)
    result, ev = exploitability_check(strategies, {"Builder": 0.75, "Balanced": 0.25, "Hoarder": 0.0},
                                      2, opts, games=6, rules=FAST, seed=2)
    assert ev.names == ["Response", "Builder", "Balanced"]
    assert ev.games == 6 and isinstance(result.params, Params)
    again, ev2 = exploitability_check(strategies, {"Builder": 0.75, "Balanced": 0.25}, 2, opts,
                                      games=6, rules=FAST, seed=2)
    assert again.params == result.params and ev2.win_rate("Response") == ev.win_rate("Response")
