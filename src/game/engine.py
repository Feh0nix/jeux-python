"""
Moteur principal du jeu.
Boucle principale, gestion FPS, machine à états.
"""
import pygame
from typing import Optional
from math import ceil
from enum import Enum

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS_TARGET, 
    COLOR_BLACK, COLOR_WHITE, INITIAL_STATE
)
from config.game_states import GameState
from game.event_manager import EventManager, EventType
from game.states import MenuState, ExplorationState, PauseState, BaseState


class GameEngine:
    """
    Moteur principal du jeu.
    
    Responsabilités:
    - Initialisation Pygame
    - Boucle principale avec delta time
    - Gestion FPS cible (60)
    - Machine à états (MENU, EXPLORATION, etc.)
    - Gestion des transitions
    - Debug overlay (FPS)
    """
    
    def __init__(self):
        self.screen: Optional[pygame.Surface] = None
        self.clock: Optional[pygame.time.Clock] = None
        self.running: bool = False
        self.debug_mode: bool = False
        
        # State machine
        self.states: dict[GameState, 'State'] = {}
        self.current_state: Optional['State'] = None
        self.current_state_enum: Optional[GameState] = None
        self.previous_state: Optional[GameState] = None
        self.state_stack: list[GameState] = []
        
        # Métriques
        self.fps: float = 0.0
        self.delta_time: float = 0.0
        self._fps_history: list[float] = []
        
        # Events
        self.event_manager = EventManager()
        
        # Debug font
        self._debug_font: Optional[pygame.font.Font] = None
    
    def init(self) -> bool:
        """Initialise Pygame et les ressources."""
        try:
            pygame.init()
            pygame.display.set_caption("Metroid Clans")
            
            self.screen = pygame.display.set_mode(
                (SCREEN_WIDTH, SCREEN_HEIGHT),
                pygame.DOUBLEBUF
            )
            self.clock = pygame.time.Clock()
            self._debug_font = pygame.font.SysFont("consolas", 14)
            
            self._register_states()
            self.change_state(GameState[INITIAL_STATE])
            
            return True
            
        except Exception as e:
            print(f"Erreur initialisation: {e}")
            return False
    
    def _register_states(self) -> None:
        """Enregistre tous les états disponibles."""
        self.states[GameState.MENU] = MenuState(self)
        self.states[GameState.EXPLORATION] = ExplorationState(self)
        self.states[GameState.BASE] = BaseState(self)
        self.states[GameState.PAUSE] = PauseState(self)
    
    def change_state(self, new_state: GameState, *, keep_suspended: bool = False) -> None:
        """Change l'état courant."""
        if self.current_state:
            self.current_state.exit()
            self.previous_state = self.current_state_enum
        
        if not keep_suspended:
            for state in reversed(self.state_stack):
                self.states[state].exit()
            self.state_stack.clear()
        self._activate_state(new_state)

    def _activate_state(self, new_state: GameState, *, resume: bool = False) -> None:
        self.current_state_enum = new_state
        self.current_state = self.states.get(new_state)
        
        if self.current_state:
            if resume:
                self.current_state.resume()
            else:
                self.current_state.enter()
            self.event_manager.emit(EventType.STATE_CHANGED, {"state": new_state.name})
            print(f"État changé: {new_state.name}")
        else:
            print(f"ATTENTION: État {new_state.name} non implémenté")
    
    def push_state(self, new_state: GameState) -> None:
        """Empile un nouvel état (pour PAUSE)."""
        if self.current_state_enum and self.current_state_enum != new_state:
            self.current_state.pause()
            self.state_stack.append(self.current_state_enum)
            self.previous_state = self.current_state_enum
            self._activate_state(new_state)

    def pop_state(self) -> None:
        """Ferme la pause et reprend l'état suspendu."""
        if self.state_stack:
            self.current_state.exit()
            self.previous_state = self.current_state_enum
            self._activate_state(self.state_stack.pop(), resume=True)

    def run(self) -> None:
        """Boucle principale du jeu."""
        if not self.init():
            return
        
        self.running = True
        
        while self.running:
            # Delta time
            self.delta_time = self.clock.tick(FPS_TARGET) / 1000.0
            self.fps = self.clock.get_fps()
            self._update_fps_history()
            
            # Events
            self._process_events()
            
            # Update
            self._update_frame(self.delta_time)
            
            # Render
            self._render()
        
        self.shutdown()
    
    def _update_frame(self, elapsed: float) -> None:
        """Rattrape une image lente sans faire traverser les tuiles aux entités."""
        state = self.current_state
        if state is None or elapsed <= 0:
            return

        # Limite le rattrapage après un chargement ou un déplacement de la fenêtre.
        elapsed = min(elapsed, 4 / FPS_TARGET)
        steps = ceil(elapsed * FPS_TARGET)
        for _ in range(steps):
            state.update(elapsed / steps)
            if self.current_state is not state:
                break

    def _process_events(self) -> None:
        """Gère les événements pygame."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                continue
            
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F1:
                self.debug_mode = not self.debug_mode
            
            if self.current_state:
                self.current_state.handle_event(event)
    
    def _render(self) -> None:
        """Rendu de l'écran."""
        if not self.screen:
            return
        
        self.screen.fill(COLOR_BLACK)
        
        if self.current_state_enum == GameState.PAUSE:
            for state in self.state_stack:
                self.states[state].draw(self.screen)
        if self.current_state:
            self.current_state.draw(self.screen)
        
        if self.debug_mode:
            self._draw_debug_overlay()
        
        pygame.display.flip()
    
    def _update_fps_history(self) -> None:
        """Met à jour l'historique FPS."""
        self._fps_history.append(self.fps)
        if len(self._fps_history) > 60:
            self._fps_history.pop(0)
    
    def _draw_debug_overlay(self) -> None:
        """Affiche les informations de debug."""
        if not self._debug_font:
            return
        
        avg_fps = sum(self._fps_history) / len(self._fps_history) if self._fps_history else 0
        
        lines = [
            f"FPS: {self.fps:.1f} (avg: {avg_fps:.1f})",
            f"DT: {self.delta_time*1000:.2f}ms",
            f"État: {self.current_state_enum.name if self.current_state_enum else 'None'}",
            f"Pile: {[s.name for s in self.state_stack]}",
        ]
        
        y = 5
        for line in lines:
            text = self._debug_font.render(line, True, COLOR_WHITE)
            bg = pygame.Surface((text.get_width() + 10, text.get_height() + 4))
            bg.fill((0, 0, 0))
            bg.set_alpha(150)
            self.screen.blit(bg, (5, y))
            self.screen.blit(text, (10, y + 2))
            y += 18
    
    def shutdown(self) -> None:
        """Nettoyage à la fermeture."""
        if self.current_state:
            self.current_state.exit()
        for state in reversed(self.state_stack):
            self.states[state].exit()
        self.state_stack.clear()
        pygame.quit()
        print("Jeu fermé proprement.")
    
    def get_fps(self) -> float:
        return self.fps
    
    def get_delta_time(self) -> float:
        return self.delta_time
