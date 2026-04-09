"""
Cristaux d'abilités à collecter pour débloquer des capacités.
"""
import pygame
import math
from typing import Tuple

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.event_manager import EventManager, EventType


class AbilityCrystal:
    """
    Cristal collectable qui débloque une capacité.
    Flotte et pulse visuellement.
    """
    
    def __init__(self, x: float, y: float, ability_type: str):
        self.x = x
        self.y = y
        self.ability_type = ability_type  # "double_jump", "dash", "wall_jump"
        
        # Apparence
        self.radius = 12
        self.rect = pygame.Rect(x - self.radius, y - self.radius, self.radius * 2, self.radius * 2)
        
        # Animation
        self.float_offset = 0.0
        self.float_speed = 2.0
        self.pulse_phase = 0.0
        
        # Couleurs selon capacité
        self.colors = {
            "double_jump": (0, 255, 255),    # Cyan
            "dash": (255, 215, 0),           # Or
            "wall_jump": (255, 0, 255),      # Magenta
        }
        self.color = self.colors.get(ability_type, (255, 255, 255))
        
        # État
        self.active = True
        self.collected = False
        
        # Events
        self.event_manager = EventManager()
    
    def update(self, dt: float) -> None:
        """Met à jour l'animation du cristal."""
        if not self.active or self.collected:
            return
        
        # Animation de flottement
        self.float_offset += dt * self.float_speed
        self.pulse_phase += dt * 3.0
        
        # Mise à jour position visuelle (sans changer y de base)
        self.rect.centerx = int(self.x)
        self.rect.centery = int(self.y + math.sin(self.float_offset) * 5)
    
    def check_collision(self, player_rect: pygame.Rect) -> bool:
        """Vérifie collision avec le joueur."""
        if not self.active or self.collected:
            return False
        return self.rect.colliderect(player_rect)
    
    def collect(self, player) -> bool:
        """
        Collecte le cristal et débloque la capacité.
        Retourne True si la collecte a réussi.
        """
        if self.collected or not self.active:
            return False
        
        # Débloquer la capacité
        player.unlock_ability(self.ability_type)
        
        self.collected = True
        self.active = False
        
        # Émettre événement
        self.event_manager.emit(
            EventType.PLAYER_ABILITY_UNLOCKED,
            {"ability": self.ability_type}
        )
        
        print(f"Capacité débloquée: {self.ability_type}!")
        return True
    
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)) -> None:
        """Dessine le cristal."""
        if not self.active or self.collected:
            return
        
        # Position à l'écran
        draw_x = self.rect.centerx - camera_offset[0]
        draw_y = self.rect.centery - camera_offset[1]
        
        # Pulsation de taille
        pulse = 1.0 + math.sin(self.pulse_phase) * 0.2
        radius = int(self.radius * pulse)
        
        # Cercle extérieur (lumière)
        glow_surface = pygame.Surface((radius * 4, radius * 4), pygame.SRCALPHA)
        pygame.draw.circle(glow_surface, (*self.color, 100), (radius * 2, radius * 2), radius * 2)
        surface.blit(glow_surface, (draw_x - radius * 2, draw_y - radius * 2), special_flags=pygame.BLEND_ADD)
        
        # Cercle principal
        pygame.draw.circle(surface, self.color, (draw_x, draw_y), radius)
        # Bordure
        pygame.draw.circle(surface, (255, 255, 255), (draw_x, draw_y), radius, 2)
        
        # Symbole au centre
        font = pygame.font.SysFont("arial", 16, bold=True)
        symbols = {
            "double_jump": "2x",
            "dash": "»",
            "wall_jump": "W",
        }
        symbol = symbols.get(self.ability_type, "?")
        text = font.render(symbol, True, (0, 0, 0))
        text_rect = text.get_rect(center=(draw_x, draw_y))
        surface.blit(text, text_rect)
