"""
Classe abstraite de base pour les états de jeu.
"""
import pygame
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .engine import GameEngine


class State:
    """Classe abstraite de base pour les états de jeu."""
    
    def __init__(self, engine: 'GameEngine'):
        self.engine = engine
        self.initialized = False
    
    def enter(self) -> None:
        """Appelé lors de l'entrée dans l'état."""
        self.initialized = True
    
    def exit(self) -> None:
        """Appelé lors de la sortie de l'état."""
        pass
    
    def pause(self) -> None:
        """Appelé quand un état est empilé par-dessus (pause)."""
        pass
    
    def resume(self) -> None:
        """Appelé quand on revient à cet état (dépilement)."""
        pass
    
    def handle_event(self, event: pygame.event.Event) -> None:
        """Gestion des événements pygame."""
        pass
    
    def update(self, dt: float) -> None:
        """Mise à jour logique. dt = delta time en secondes."""
        pass
    
    def draw(self, screen: pygame.Surface) -> None:
        """Rendu sur l'écran."""
        pass
