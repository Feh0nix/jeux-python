"""
État : Pause (empilable sur autre état).
"""
import pygame
from typing import Optional

from game.state import State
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
        self.selected = 0

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_p, pygame.K_ESCAPE):
                self.engine.pop_state()
            elif event.key in (pygame.K_UP, pygame.K_DOWN):
                self.selected = 1 - self.selected
            elif event.key == pygame.K_RETURN:
                if self.selected == 0:
                    self.engine.pop_state()
                else:
                    self.engine.change_state(GameState.MENU, keep_suspended=True)
    
    def update(self, dt: float) -> None:
        pass
    
    def draw(self, screen: pygame.Surface) -> None:
        # Overlay sombre semi-transparent
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.fill(COLOR_BLACK)
        overlay.set_alpha(180)
        screen.blit(overlay, (0, 0))
        
        # Texte PAUSE
        if self.font:
            text = self.font.render("PAUSE", True, COLOR_WHITE)
            rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 75))
            screen.blit(text, rect)
        
        if self.font_small:
            for index, option in enumerate(("Continuer", "Menu principal")):
                selected = index == self.selected
                label = f"› {option}" if selected else option
                text = self.font_small.render(label, True, COLOR_WHITE if selected else COLOR_GRAY)
                rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + index * 36))
                screen.blit(text, rect)
