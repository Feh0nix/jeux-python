"""
Configuration globale du jeu.
Constantes et paramètres modifiables.
"""
import os
from pathlib import Path

# Chemins
BASE_DIR = Path(__file__).parent.parent.parent
ASSETS_DIR = BASE_DIR / "assets"
DATA_DIR = BASE_DIR / "data"
SAVES_DIR = BASE_DIR / "saves"

# Affichage
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
NATIVE_WIDTH = 320
NATIVE_HEIGHT = 180
SCALE_FACTOR = 4

FPS_TARGET = 60
VSYNC = True

# Couleurs (RGB)
COLOR_BLACK = (0, 0, 0)
COLOR_WHITE = (255, 255, 255)
COLOR_RED = (255, 0, 0)
COLOR_GREEN = (0, 255, 0)
COLOR_BLUE = (0, 0, 255)
COLOR_GRAY = (128, 128, 128)

# États initiaux
INITIAL_STATE = "MENU"
