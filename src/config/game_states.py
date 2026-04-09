"""
Enumération des états de jeu.
"""
from enum import Enum, auto


class GameState(Enum):
    """Les 4 états principaux du jeu selon le CDC §4.3."""
    MENU = auto()
    EXPLORATION = auto()
    BASE = auto()
    RAID_ATTACK = auto()
    PAUSE = auto()
    GAME_OVER = auto()
    VICTORY = auto()
