"""
Caméra qui suit le joueur avec smoothing.
"""
import pygame
from typing import Tuple, Optional

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT, NATIVE_WIDTH, NATIVE_HEIGHT


class Camera:
    """
    Caméra 2D avec smooth follow et bounds.
    Supporte le rendu pixel-perfect pour le pixel art.
    """
    
    def __init__(self, map_width: int, map_height: int):
        # Position de la caméra (centre de l'écran dans le monde)
        self.x = 0.0
        self.y = 0.0
        
        # Target (ce que la caméra suit)
        self.target_x = 0.0
        self.target_y = 0.0
        
        # Smoothing (0.0 = instant, 1.0 = très lent)
        self.smoothing = 0.15
        
        # Limites du monde
        self.map_width = map_width
        self.map_height = map_height
        
        # Viewport
        self.view_width = SCREEN_WIDTH
        self.view_height = SCREEN_HEIGHT
        
        # Surface de rendu native (pour pixel art)
        self._native_surface: Optional[pygame.Surface] = None
    
    def set_target(self, x: float, y: float) -> None:
        """Définit la position cible à suivre."""
        self.target_x = x
        self.target_y = y
    
    def update(self, dt: float) -> None:
        """Met à jour la position avec smoothing."""
        # Interpolation linéaire vers la cible
        self.x += (self.target_x - self.x) * self.smoothing
        self.y += (self.target_y - self.y) * self.smoothing
        
        # Clamp aux limites de la map
        half_view_w = self.view_width // 2
        half_view_h = self.view_height // 2
        
        self.x = max(half_view_w, min(self.x, self.map_width - half_view_w))
        self.y = max(half_view_h, min(self.y, self.map_height - half_view_h))
    
    def get_offset(self) -> Tuple[int, int]:
        """
        Retourne le décalage pour dessiner les entités.
        C'est le coin supérieur gauche de la vue dans le monde.
        """
        offset_x = int(self.x - self.view_width // 2)
        offset_y = int(self.y - self.view_height // 2)
        return (offset_x, offset_y)
    
    def world_to_screen(self, world_x: float, world_y: float) -> Tuple[int, int]:
        """Convertit coordonnées monde en coordonnées écran."""
        offset_x, offset_y = self.get_offset()
        return (int(world_x - offset_x), int(world_y - offset_y))
    
    def screen_to_world(self, screen_x: int, screen_y: int) -> Tuple[float, float]:
        """Convertit coordonnées écran en coordonnées monde."""
        offset_x, offset_y = self.get_offset()
        return (screen_x + offset_x, screen_y + offset_y)
    
    def apply(self, rect: pygame.Rect) -> pygame.Rect:
        """Applique l'offset de caméra à un rectangle."""
        offset_x, offset_y = self.get_offset()
        return rect.move(-offset_x, -offset_y)
    
    def get_view_rect(self) -> pygame.Rect:
        """Retourne le rectangle de la vue dans le monde."""
        offset_x, offset_y = self.get_offset()
        return pygame.Rect(offset_x, offset_y, self.view_width, self.view_height)
