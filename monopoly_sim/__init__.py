"""A multiplayer Monopoly simulator with pluggable agents."""
from .agents import (
    PARAM_BOUNDS, PARAM_NAMES, PRESETS, Agent, ParametricAgent, Params, RandomAgent,
    StrategySpec, TradeOffer, agent_from_spec, params_from_unit, params_to_unit,
    preset_agents, random_params,
)
from .board import Board, Space, get_board, standard_board
from .engine import Game, GameResult
from .evaluate import Evaluation, evaluate, holdout_pool
from .metagame import MetaGame, SymmetricGame, analyse, build_metagame, load_strategies
from .psro import PSROStep, exploitability_check, psro
from .rules import Rules
from .runner import GameOutcome, GameSpec, play_games
from .simulate import TournamentResult, run_tournament
from .state import GameState
from .stats import holm, paired_comparison, wilson_interval
from .tuning import CrossEntropySearch, TuneResult, tune

__all__ = [
    "Agent", "ParametricAgent", "Params", "RandomAgent", "TradeOffer", "StrategySpec",
    "PARAM_BOUNDS", "PARAM_NAMES", "PRESETS", "preset_agents", "agent_from_spec",
    "params_from_unit", "params_to_unit", "random_params",
    "Board", "Space", "get_board", "standard_board",
    "Game", "GameResult", "Rules", "GameState",
    "GameSpec", "GameOutcome", "play_games",
    "TournamentResult", "run_tournament",
    "wilson_interval", "paired_comparison", "holm",
    "Evaluation", "evaluate", "holdout_pool",
    "MetaGame", "SymmetricGame", "build_metagame", "analyse", "load_strategies",
    "PSROStep", "psro", "exploitability_check",
    "CrossEntropySearch", "TuneResult", "tune",
]
