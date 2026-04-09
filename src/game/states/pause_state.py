"""
État : Pause (empilable sur autre état).
"""
import pygame
from typing import Optional

from game.state import State
from game.event_manager import EventManager, EventType
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT, COLOR_BLACK, COLOR_GRAY, COLOR_WHITE
from config.game_states import GameState


class PauseState(State):
    """Menu pause qui s'empile sur l'état courant."""
    
    def __init__(self, engine):
        super().__init__(engine)
        self.font: Optional[pygame.font.Font] = None
        self.font_small: Optional[pygame.font.Font] = None
    
    def enter(self) -> None:
        super().enter()
        self.font = pygame.font.SysFont("arial", 36, bold=True)
        self.font_small = pygame.font.SysFont("arial", 20)
        # Notifier l'état sous-jacent
        if self.engine.current_state:
            self.engine.current_state.pause()
    
    def exit(self) -> None:
        """Reprend l'état sous-jacent."""
        if self.engine.current_state:
            self.engine.current_state.resume()
    
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_p, pygame.K_ESCAPE, pygame.K_RETURN):
                self.engine.pop_state()
    
    def update(self, dt: float) -> None:
        pass
    
    def draw(self, screen: pygame.Surface) -> None:
        # L'état sous-jacent doit d'abord se dessiner (screen contient déjà le jeu)
        # Note: Dans la pratique, on capture une image ou on redessine
        
        # Overlay sombre semi-transparent
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.fill(COLOR_BLACK)
        overlay.set_alpha(180)
        screen.blit(overlay, (0, 0))
        
        # Texte PAUSE
        if self.font:
            text = self.font.render("PAUSE", True, COLOR_WHITE)
            rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30))
            screen.blit(text, rect)
        
        # Instructions
        if self.font_small:
            hint = self.font_small.render("P, ESC ou ENTRER pour reprendre", True, COLOR_GRAY)
            rect = hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20))
            screen.blit(hint, rect)
