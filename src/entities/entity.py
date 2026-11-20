"""
Classe de base pour toutes les entités du jeu.
"""
import pygame
from typing import Optional, Tuple
from abc import ABC, abstractmethod


class Entity(ABC):
    """
    Entité de base avec position, vélocité, hitbox.
    Tous les objets interactifs héritent de cette classe.
    """
    
    def __init__(self, x: float, y: float, width: int = 32, height: int = 32):
        # Position (centre de l'entité)
        self.x = float(x)
        self.y = float(y)
        
        # Vélocité (pixels/seconde)
        self.vx = 0.0
        self.vy = 0.0
        
        # Hitbox
        self.width = width
        self.height = height
        self.rect = pygame.Rect(0, 0, width, height)
        self._update_rect()
        
        # États
        self.active = True
        self.visible = True
        self.on_ground = False
        
        # Physique
        self.gravity = 1500.0  # px/s²
        self.friction = 0.8
        
        # Références
        self.tilemap = None
        self.solid_platforms = False
    
    def _update_rect(self) -> None:
        """Met à jour le rect selon la position actuelle."""
        self.rect.centerx = int(self.x)
        self.rect.centery = int(self.y)
    
    def update(self, dt: float) -> None:
        """
        Mise à jour physique de l'entité.
        dt: delta time en secondes
        """
        if not self.active:
            return
        
        # Appliquer gravité
        if not self.on_ground:
            self.vy += self.gravity * dt
            # Limiter la vélocité pour éviter le tunneling
            max_fall_speed = 800.0  # px/s
            self.vy = min(self.vy, max_fall_speed)
        
        # Appliquer friction horizontale
        self.vx *= self.friction
        
        # Déplacer
        self.move(dt)
        
        # Mettre à jour rect
        self._update_rect()
    
    def move(self, dt: float) -> None:
        """
        Déplace l'entité selon sa vélocité.
        Gère les collisions avec la tilemap si présente.
        """
        # Sauvegarder position avant mouvement (pour one-way)
        old_y = self.y
        
        # Mouvement horizontal
        self.x += self.vx * dt
        self._update_rect()
        if self.tilemap:
            self._handle_collision_x()
        
        # Mouvement vertical
        self.y += self.vy * dt
        self._update_rect()
        self.on_ground = False
        if self.tilemap:
            self._handle_collision_y(old_y)
            if not self.on_ground and self.vy >= 0:
                below = self.rect.move(0, 1)
                self.on_ground = any(
                    tile.solid and tile.rect.top == self.rect.bottom
                    and below.colliderect(tile.rect)
                    for tile in self.tilemap.get_tiles_near(below)
                )
                if self.on_ground:
                    self.y = float(self.rect.centery)
                    self.vy = 0
    
    def _handle_collision_x(self) -> None:
        """Gère les collisions horizontales avec la tilemap."""
        if not self.tilemap:
            return
        
        for tile in self.tilemap.get_tiles_near(self.rect):
            if tile.solid and (self.solid_platforms or not tile.one_way) and self.rect.colliderect(tile.rect):
                if self.vx > 0:  # Allait à droite
                    self.rect.right = tile.rect.left
                    self.vx = 0
                elif self.vx < 0:  # Allait à gauche
                    self.rect.left = tile.rect.right
                    self.vx = 0
                self.x = float(self.rect.centerx)
    
    def _handle_collision_y(self, old_y: float) -> None:
        """
        Gère les collisions verticales avec la tilemap.
        Supporte les plateformes one-way.
        """
        if not self.tilemap:
            return
        
        # Position du bas du joueur
        previous_bottom = int(old_y) + self.rect.height - self.rect.height // 2
        
        tiles_checked = self.tilemap.get_tiles_near(self.rect)
        # DEBUG: afficher le nombre de tuiles proches
        # print(f"Tuiles proches: {len(tiles_checked)}")
        
        for tile in tiles_checked:
            if not tile.solid:
                continue
            
            if self.rect.colliderect(tile.rect):
                # Plateforme one-way: collision seulement si on tombe dessus
                if tile.one_way and not self.solid_platforms:
                    # Collision one-way: si on tombe (vy > 0) et qu'on n'est pas déjà en train de monter depuis le dessous
                    # On vérifie si le bas du joueur est dans la tuile et qu'on tombe
                    if self.vy > 0 and previous_bottom <= tile.rect.top:
                        # Placer le joueur sur le dessus de la plateforme
                        self.rect.bottom = tile.rect.top
                        self.vy = 0
                        self.on_ground = True
                        self.y = float(self.rect.centery)
                    # Sinon: pas de collision, on traverse
                else:
                    # Collision solide normale
                    if self.vy > 0:  # Tombait
                        self.rect.bottom = tile.rect.top
                        self.vy = 0
                        self.on_ground = True
                    elif self.vy < 0:  # Montait
                        self.rect.top = tile.rect.bottom
                        self.vy = 0
                    self.y = float(self.rect.centery)
    
    @abstractmethod
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)) -> None:
        """
        Dessine l'entité sur la surface.
        camera_offset: décalage de la caméra (x, y)
        """
        pass
    
    def get_position(self) -> Tuple[float, float]:
        """Retourne la position (x, y)."""
        return (self.x, self.y)
    
    def set_position(self, x: float, y: float) -> None:
        """Définit la position."""
        self.x = float(x)
        self.y = float(y)
        self._update_rect()
    
    def destroy(self) -> None:
        """Marque l'entité pour destruction."""
        self.active = False
