"""A Monopoly-style multiplayer simulator with heuristic strategies."""
from .board import Board, Space, classic_board, get_board, small_board
from .engine import Game, GameResult
from .rules import Rules
from .simulate import TournamentResult, run_tournament, wilson_interval
from .state import GameState
from .strategy import FACTOR_NAMES, THESIS_STRATEGIES, Player, Strategy, thesis_players

__all__ = [
    "Board", "Space", "classic_board", "get_board", "small_board",
    "Game", "GameResult", "Rules", "GameState",
    "TournamentResult", "run_tournament", "wilson_interval",
    "FACTOR_NAMES", "THESIS_STRATEGIES", "Player", "Strategy", "thesis_players",
]
