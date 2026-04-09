"""
Système de tilemap pour les niveaux avec support graphique.
"""
import pygame
from typing import List, Optional, Tuple, Dict
from dataclasses import dataclass, field


@dataclass
class Tile:
    """Une tuile du monde avec type et image."""
    x: int  # Position grille
    y: int
    tile_type: str  # Format: "tileset_name_index" (ex: "main_12")
    solid: bool = True
    one_way: bool = False  # Plateforme traversable par le bas
    rect: pygame.Rect = None
    image: Optional[pygame.Surface] = field(default=None)  # Image de la tuile
    
    def __post_init__(self):
        if self.rect is None:
            # Taille par défaut 32x32 (échelle 2x des tuiles 16x16 originales)
            self.rect = pygame.Rect(self.x * 32, self.y * 32, 32, 32)


class Tilemap:
    """
    Gestionnaire de niveau tuilé avec rendu graphique.
    Supporte: sol, plateformes (one-way), props.
    """
    
    # Tile size 32x32 (tuiles 16x16 redimensionnées à 2x)
    TILE_SIZE = 32
    
    def __init__(self, width: int, height: int):
        self.width = width  # En tuiles
        self.height = height
        self.tiles: Dict[Tuple[int, int], Tile] = {}
        
        # Couleurs par type (debug)
        self.colors = {
            "air": None,
            "ground": (139, 69, 19),      # Marron
            "platform": (160, 82, 45),      # Marron clair
            "wall": (105, 105, 105),        # Gris
            "hazard": (220, 20, 60),        # Rouge (pièges)
        }
        
        # Surface de rendu (cache)
        self._render_surface: Optional[pygame.Surface] = None
        self._needs_redraw = True
    
    def set_tile(self, x: int, y: int, tile_type: str, 
                 solid: bool = True, one_way: bool = False,
                 image: Optional[pygame.Surface] = None) -> None:
        """Définit une tuile à la position donnée avec image optionnelle."""
        if 0 <= x < self.width and 0 <= y < self.height:
            if tile_type == "air":
                self.tiles.pop((x, y), None)
            else:
                # Déterminer solid/one_way automatiquement selon le type
                if "_" in tile_type:
                    tileset_name = tile_type.split("_")[0]
                    # Les plateformes sont one-way
                    if "platform" in tile_type.lower():
                        one_way = True
                    # Toutes les tuiles sont solides par défaut (plus de props non solides)
                
                self.tiles[(x, y)] = Tile(x, y, tile_type, solid, one_way, image=image)
            self._needs_redraw = True
    
    def get_tile(self, x: int, y: int) -> Optional[Tile]:
        """Récupère la tuile à la position grille."""
        return self.tiles.get((x, y))
    
    def get_tiles_near(self, rect: pygame.Rect) -> List[Tile]:
        """
        Retourne les tuiles proches d'un rectangle (optimisation collision).
        """
        tiles = []
        # Convertir rect en coordonnées tuiles
        left = max(0, rect.left // self.TILE_SIZE)
        right = min(self.width - 1, rect.right // self.TILE_SIZE)
        top = max(0, rect.top // self.TILE_SIZE)
        bottom = min(self.height - 1, rect.bottom // self.TILE_SIZE)
        
        for y in range(top, bottom + 1):
            for x in range(left, right + 1):
                tile = self.tiles.get((x, y))
                if tile:
                    tiles.append(tile)
        return tiles
    
    def is_solid(self, x: int, y: int) -> bool:
        """Vérifie si une position est solide."""
        tile = self.tiles.get((x, y))
        return tile.solid if tile else False
    
    def generate_test_level(self) -> None:
        """Génère un niveau de test avec différentes collisions."""
        self.tiles.clear()
        
        # Sol principal (collision complète)
        for x in range(self.width):
            self.set_tile(x, self.height - 2, "ground")
            self.set_tile(x, self.height - 1, "ground")
        
        # Murs latéraux
        for y in range(self.height):
            self.set_tile(0, y, "wall")
            self.set_tile(self.width - 1, y, "wall")
        
        # Plateformes one-way (traversables par le bas)
        # Plateforme 1 - niveau intermédiaire
        for x in range(10, 18):
            self.set_tile(x, 35, "platform")
        
        # Plateforme 2 - plus haute
        for x in range(25, 35):
            self.set_tile(x, 28, "platform")
        
        # Plateforme 3 - avec trou au milieu
        for x in range(40, 45):
            self.set_tile(x, 22, "platform")
        for x in range(48, 53):
            self.set_tile(x, 22, "platform")
        
        # Structure en escalier
        for i in range(5):
            for x in range(60 + i*2, 64 + i*2):
                self.set_tile(x, 40 - i*3, "platform")
        
        # Mur obstacle (test collision horizontale)
        for y in range(self.height - 10, self.height - 2):
            self.set_tile(20, y, "wall")
        
        # Tunnel (test passages étroits)
        for y in range(15, 20):
            self.set_tile(75, y, "ground")
            self.set_tile(82, y, "ground")
        # Toit du tunnel
        for x in range(75, 83):
            self.set_tile(x, 15, "ground")
        
        self._needs_redraw = True
    
    def _redraw(self, tileset_loader=None) -> None:
        """Redessine le cache de la tilemap avec les images des tuiles."""
        if self._render_surface is None:
            self._render_surface = pygame.Surface(
                (self.width * self.TILE_SIZE, self.height * self.TILE_SIZE)
            )
        
        self._render_surface.fill((20, 20, 40))  # Fond sombre
        
        # Charger le tileset loader si nécessaire
        if tileset_loader is None:
            try:
                from world.tileset_loader import get_map_generator
                tileset_loader = get_map_generator()
                if not tileset_loader.loaded:
                    tileset_loader.load()
            except Exception:
                tileset_loader = None
        
        for (x, y), tile in self.tiles.items():
            draw_x = x * self.TILE_SIZE
            draw_y = y * self.TILE_SIZE
            
            # Essayer d'obtenir l'image de la tuile
            tile_image = tile.image
            if tile_image is None and tileset_loader:
                tile_image = tileset_loader.get_tile_image(tile.tile_type)
            
            if tile_image:
                # Dessiner l'image
                self._render_surface.blit(tile_image, (draw_x, draw_y))
            else:
                # Fallback: couleur selon le type
                color = self.colors.get(tile.tile_type, (100, 100, 100))
                if color:
                    rect = pygame.Rect(draw_x, draw_y, self.TILE_SIZE, self.TILE_SIZE)
                    pygame.draw.rect(self._render_surface, color, rect)
                    pygame.draw.rect(self._render_surface, (0, 0, 0), rect, 1)
        
        self._needs_redraw = False
    
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0),
             tileset_loader=None) -> None:
        """
        Dessine la tilemap visible.
        """
        if self._needs_redraw:
            self._redraw(tileset_loader)
        
        if self._render_surface:
            # Calculer zone visible
            view_x = max(0, camera_offset[0])
            view_y = max(0, camera_offset[1])
            view_w = min(surface.get_width(), self._render_surface.get_width() - view_x)
            view_h = min(surface.get_height(), self._render_surface.get_height() - view_y)
            
            # Dessiner la portion visible
            if view_w > 0 and view_h > 0:
                visible = self._render_surface.subsurface((view_x, view_y, view_w, view_h))
                surface.blit(visible, (0, 0))
    
    def get_pixel_width(self) -> int:
        """Largeur totale en pixels."""
        return self.width * self.TILE_SIZE
    
    def get_pixel_height(self) -> int:
        """Hauteur totale en pixels."""
        return self.height * self.TILE_SIZE
