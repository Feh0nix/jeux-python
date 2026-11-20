"""
État : Menu principal.
"""
import pygame
from typing import Optional

from game.state import State
from game.event_manager import EventManager, EventType
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT, COLOR_BLACK, COLOR_GRAY, COLOR_WHITE
from config.game_states import GameState


class MenuState(State):
    """Écran titre et menu principal."""
    
    def __init__(self, engine):
        super().__init__(engine)
        self.font_title: Optional[pygame.font.Font] = None
        self.font_menu: Optional[pygame.font.Font] = None
        self.font_small: Optional[pygame.font.Font] = None
        self.selected = 0
        self.options = []
        self.event_manager = EventManager()
    
    def enter(self) -> None:
        super().enter()
        self.font_title = pygame.font.SysFont("arial", 48, bold=True)
        self.font_menu = pygame.font.SysFont("arial", 28)
        self.font_small = pygame.font.SysFont("arial", 18)
        self.options = ["Nouvelle partie", "Charger", "Options", "Quitter"]
        if self.engine.state_stack:
            self.options.insert(0, "Continuer")
        self.selected = 0
    
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.selected = (self.selected - 1) % len(self.options)
            elif event.key == pygame.K_DOWN:
                self.selected = (self.selected + 1) % len(self.options)
            elif event.key == pygame.K_RETURN:
                self._select_option()
            elif event.key == pygame.K_ESCAPE:
                self.engine.running = False
    
    def _select_option(self) -> None:
        """Gère la sélection de menu."""
        option = self.options[self.selected]
        if option == "Nouvelle partie":
            self.event_manager.emit(EventType.STATE_CHANGED, {"state": "EXPLORATION"})
            self.engine.change_state(GameState.EXPLORATION)
        elif option == "Continuer":
            self.engine.pop_state()
        elif option == "Charger":
            pass  # TODO: Écran de chargement
        elif option == "Options":
            pass  # TODO: Menu options
        elif option == "Quitter":
            self.engine.running = False
    
    def update(self, dt: float) -> None:
        pass
    
    def draw(self, screen: pygame.Surface) -> None:
        screen.fill(COLOR_BLACK)
        
        # Titre
        if self.font_title:
            title = self.font_title.render("METROID CLANS", True, COLOR_WHITE)
            rect = title.get_rect(center=(SCREEN_WIDTH // 2, 150))
            screen.blit(title, rect)
        
        # Options de menu
        if self.font_menu:
            for i, option in enumerate(self.options):
                color = COLOR_WHITE if i == self.selected else COLOR_GRAY
                text = self.font_menu.render(option, True, color)
                y = 300 + i * 50
                rect = text.get_rect(center=(SCREEN_WIDTH // 2, y))
                screen.blit(text, rect)
        
        # Instructions
        if self.font_small:
            hint = self.font_small.render("↑↓ pour naviguer, ENTRER pour sélectionner, ESC pour quitter", True, COLOR_GRAY)
            rect = hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50))
            screen.blit(hint, rect)
