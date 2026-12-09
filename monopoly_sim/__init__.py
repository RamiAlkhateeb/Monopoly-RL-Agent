"""A multiplayer Monopoly simulator with pluggable agents."""
from .agents import (
    PARAM_BOUNDS, PARAM_NAMES, PRESETS, Agent, ParametricAgent, Params, RandomAgent,
    TradeOffer, preset_agents,
)
from .board import Board, Space, get_board, standard_board
from .engine import Game, GameResult
from .rules import Rules
from .simulate import TournamentResult, run_tournament, wilson_interval
from .state import GameState

__all__ = [
    "Agent", "ParametricAgent", "Params", "RandomAgent", "TradeOffer",
    "PARAM_BOUNDS", "PARAM_NAMES", "PRESETS", "preset_agents",
    "Board", "Space", "get_board", "standard_board",
    "Game", "GameResult", "Rules", "GameState",
    "TournamentResult", "run_tournament", "wilson_interval",
]
