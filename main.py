"""
Point d'entrée du jeu.
"""
import sys
import os

# Ajouter src au path pour les imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from game.engine import GameEngine


def main():
    """Lance le jeu."""
    engine = GameEngine()
    engine.run()


if __name__ == "__main__":
    main()
