"""
TilesetLoader - Génère des tuiles procédurales thème forêt.
Utilise les backgrounds de Free Pixel Art Forest pour le parallax.
"""

import pygame
import os
from pathlib import Path
from functools import lru_cache
import random

from world.levels import LEVELS, Level
from typing import Dict, List, Tuple, Optional


def create_pixel_rect(
    surface: pygame.Surface, x: int, y: int, w: int, h: int, color: Tuple[int, int, int]
) -> None:
    """Dessine un rectangle rempli sur une surface."""
    pygame.draw.rect(surface, color, (x, y, w, h))


def add_noise(surface: pygame.Surface, amount: int = 15) -> None:
    """Ajoute du bruit subtil pour effet pixel art."""
    w, h = surface.get_size()
    for y in range(h):
        for x in range(w):
            n = random.randint(-amount, amount)
            r, g, b, a = surface.get_at((x, y))
            r = max(0, min(255, r + n))
            g = max(0, min(255, g + n))
            b = max(0, min(255, b + n))
            surface.set_at((x, y), (r, g, b, a))


def create_grass_top_tile(size: int = 32) -> pygame.Surface:
    """Tuile herbe avec dessus vert et dessous terre."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    # Herbe verte en haut (4px)
    create_pixel_rect(surf, 0, 0, size, 4, (43, 76, 57))
    # Variation herbe
    for x in range(0, size, 2):
        h = random.randint(2, 6)
        create_pixel_rect(surf, x, 0, 2, h, (66, 104, 69))
    # Terre en dessous
    create_pixel_rect(surf, 0, 4, size, size - 4, (54, 45, 53))
    # Texture terre
    for _ in range(20):
        px = random.randint(0, size - 1)
        py = random.randint(6, size - 1)
        shade = random.randint(-20, 20)
        r = max(0, min(255, 54 + shade))
        g = max(0, min(255, 45 + shade))
        b = max(0, min(255, 53 + shade))
        surf.set_at((px, py), (r, g, b))
    add_noise(surf, 8)
    return surf


def create_dirt_tile(size: int = 32) -> pygame.Surface:
    """Tuile terre profonde."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    create_pixel_rect(surf, 0, 0, size, size, (47, 40, 49))
    for _ in range(30):
        px = random.randint(0, size - 1)
        py = random.randint(0, size - 1)
        shade = random.randint(-15, 15)
        r = max(0, min(255, 120 + shade))
        g = max(0, min(255, 75 + shade))
        b = max(0, min(255, 35 + shade))
        surf.set_at((px, py), (r, g, b))
    # Petites pierres
    for _ in range(5):
        px = random.randint(0, size - 3)
        py = random.randint(0, size - 3)
        create_pixel_rect(surf, px, py, 2, 2, (100, 100, 100))
    add_noise(surf, 10)
    return surf


def create_stone_tile(size: int = 32) -> pygame.Surface:
    """Tuile pierre/gris pour murs."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    create_pixel_rect(surf, 0, 0, size, size, (100, 100, 105))
    for _ in range(40):
        px = random.randint(0, size - 1)
        py = random.randint(0, size - 1)
        shade = random.randint(-20, 20)
        v = max(0, min(255, 100 + shade))
        surf.set_at((px, py), (v, v, v + 5))
    # Fissures
    for _ in range(3):
        px = random.randint(0, size - 4)
        py = random.randint(0, size - 4)
        create_pixel_rect(surf, px, py, random.randint(2, 5), 1, (70, 70, 75))
    add_noise(surf, 10)
    return surf


def create_stone_brick_tile(size: int = 32) -> pygame.Surface:
    """Tuile pierre avec motif brique."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    create_pixel_rect(surf, 0, 0, size, size, (95, 95, 100))
    # Lignes de mortier
    for y in [0, 7, 15, 23, 31]:
        create_pixel_rect(surf, 0, y, size, 1, (70, 70, 75))
    # Décalage briques
    for row, y_start in enumerate([(1, 7), (8, 15), (16, 23), (24, 31)]):
        offset = 8 if row % 2 == 0 else 0
        for x_off in range(-8, size + 8, 16):
            create_pixel_rect(surf, x_off + offset, y_start[0], 1, 7, (70, 70, 75))
    add_noise(surf, 8)
    return surf


def create_wood_platform_tile(size: int = 32) -> pygame.Surface:
    """Tuile plateforme en bois."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    create_pixel_rect(surf, 0, 0, size, size, (160, 110, 50))
    # Grain du bois
    for y in range(0, size, 3):
        shade = random.randint(-10, 10)
        r = max(0, min(255, 160 + shade))
        g = max(0, min(255, 110 + shade))
        b = max(0, min(255, 50 + shade))
        create_pixel_rect(surf, 0, y, size, 1, (r, g, b))
    # Clous
    create_pixel_rect(surf, 4, 4, 3, 3, (80, 80, 80))
    create_pixel_rect(surf, size - 7, 4, 3, 3, (80, 80, 80))
    add_noise(surf, 8)
    return surf


def create_wood_support_tile(size: int = 32) -> pygame.Surface:
    """Tuile pilier en bois vertical."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    create_pixel_rect(surf, 0, 0, size, size, (140, 90, 40))
    # Lignes verticales (grain)
    for x in range(0, size, 4):
        shade = random.randint(-10, 10)
        r = max(0, min(255, 140 + shade))
        g = max(0, min(255, 45 + shade))
        b = max(0, min(255, 40 + shade))
        create_pixel_rect(surf, x, 0, 2, size, (r, g, b))
    add_noise(surf, 10)
    return surf


def create_grass_edge_left_tile(size: int = 32) -> pygame.Surface:
    """Bord gauche d'herbe."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    # Transparent à gauche
    create_pixel_rect(surf, 0, 0, size, size, (0, 0, 0, 0))
    # Herbe à droite
    create_pixel_rect(surf, size // 2, 0, size // 2, 4, (43, 76, 57))
    create_pixel_rect(surf, size // 2, 4, size // 2, size - 4, (54, 45, 53))
    add_noise(surf, 8)
    return surf


def create_grass_edge_right_tile(size: int = 32) -> pygame.Surface:
    """Bord droit d'herbe."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    create_pixel_rect(surf, 0, 0, size, size, (0, 0, 0, 0))
    create_pixel_rect(surf, 0, 0, size // 2, 4, (43, 76, 57))
    create_pixel_rect(surf, 0, 4, size // 2, size - 4, (54, 45, 53))
    add_noise(surf, 8)
    return surf


def create_deep_earth_tile(size: int = 32) -> pygame.Surface:
    """Terre profonde (plus sombre)."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    create_pixel_rect(surf, 0, 0, size, size, (80, 50, 20))
    for _ in range(25):
        px = random.randint(0, size - 1)
        py = random.randint(0, size - 1)
        shade = random.randint(-10, 10)
        surf.set_at(
            (px, py), (max(0, 80 + shade), max(0, 50 + shade), max(0, 20 + shade))
        )
    add_noise(surf, 10)
    return surf


def create_mossy_stone_tile(size: int = 32) -> pygame.Surface:
    """Pierre avec mousse (style forêt)."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    create_pixel_rect(surf, 0, 0, size, size, (90, 95, 90))
    # Mousse verte en haut
    for x in range(0, size, 2):
        h = random.randint(2, 6)
        create_pixel_rect(surf, x, 0, 2, h, (60, 120, 30))
    for _ in range(30):
        px = random.randint(0, size - 1)
        py = random.randint(0, size - 1)
        shade = random.randint(-15, 15)
        v = max(0, min(255, 45 + shade))
        surf.set_at((px, py), (v, v + 5, v))
    add_noise(surf, 8)
    return surf


class ProceduralTileset:
    """Génère des tuiles procédurales thème forêt."""

    TILE_SIZE = 32

    def __init__(self):
        self.tiles: Dict[str, pygame.Surface] = {}
        self.tile_mapping: Dict[str, List[str]] = {
            "ground": [],
            "wall": [],
            "platform": [],
            "hazard": [],
            "decoration": [],
        }
        self.loaded = False

    def load(self, scale: float = 1.0) -> bool:
        """Génère toutes les tuiles."""
        if self.loaded:
            return True

        size = int(self.TILE_SIZE * scale)

        # Sol
        self.tiles["grass_top"] = pygame.transform.scale(
            create_grass_top_tile(), (size, size)
        )
        self.tiles["dirt"] = pygame.transform.scale(create_dirt_tile(), (size, size))
        self.tiles["deep_earth"] = pygame.transform.scale(
            create_deep_earth_tile(), (size, size)
        )
        self.tiles["mossy_stone"] = pygame.transform.scale(
            create_mossy_stone_tile(), (size, size)
        )

        # Murs
        self.tiles["stone"] = pygame.transform.scale(create_stone_tile(), (size, size))
        self.tiles["stone_brick"] = pygame.transform.scale(
            create_stone_brick_tile(), (size, size)
        )
        self.tiles["wood_support"] = pygame.transform.scale(
            create_wood_support_tile(), (size, size)
        )

        # Plateformes
        self.tiles["wood_platform"] = pygame.transform.scale(
            create_wood_platform_tile(), (size, size)
        )

        # Bords
        self.tiles["grass_edge_left"] = pygame.transform.scale(
            create_grass_edge_left_tile(), (size, size)
        )
        self.tiles["grass_edge_right"] = pygame.transform.scale(
            create_grass_edge_right_tile(), (size, size)
        )

        # Petits éléments de premier plan, peints dans la palette de la forêt.
        fern = pygame.Surface((32, 32), pygame.SRCALPHA)
        pygame.draw.line(fern, (52, 92, 63), (16, 31), (16, 10), 2)
        for y, spread in ((15, 4), (20, 7), (26, 10)):
            pygame.draw.polygon(fern, (71, 115, 75),
                                [(16, y + 3), (16 - spread, y - 3), (16 - spread, y)])
            pygame.draw.polygon(fern, (98, 135, 83),
                                [(16, y + 3), (16 + spread, y - 4), (16 + spread, y)])
        mushrooms = pygame.Surface((32, 32), pygame.SRCALPHA)
        for x, y, radius in ((9, 24, 4), (20, 19, 6), (26, 26, 3)):
            pygame.draw.rect(mushrooms, (164, 135, 103), (x - 1, y, 3, 32 - y))
            pygame.draw.polygon(mushrooms, (161, 89, 70),
                                [(x - radius, y), (x - radius + 2, y - 3),
                                 (x + radius - 2, y - 3), (x + radius, y)])
            mushrooms.set_at((x, y - 2), (223, 163, 111))
        for name, image in (("fern", fern), ("mushrooms", mushrooms)):
            self.tiles[name] = pygame.transform.scale(image, (size, size))

        # Mappings
        self.tile_mapping["ground"] = ["grass_top", "mossy_stone"]
        self.tile_mapping["wall"] = ["stone", "stone_brick", "wood_support"]
        self.tile_mapping["platform"] = ["wood_platform"]
        self.tile_mapping["decoration"] = ["dirt", "deep_earth"]

        self.loaded = True
        print(
            f"ProceduralTileset: {len(self.tiles)} tuiles générées (taille: {size}px)"
        )
        return True

    def get_tile(self, name: str) -> Optional[pygame.Surface]:
        """Retourne une tuile par son nom."""
        return self.tiles.get(name)

    def get_random_tile(self, tile_type: str) -> Optional[pygame.Surface]:
        """Retourne une tuile aléatoire d'un type."""
        indices = self.tile_mapping.get(tile_type, [])
        if indices:
            return self.tiles.get(random.choice(indices))
        return None


class ForestBackgroundLayers:
    """Gère les couches de fond parallax de la forêt."""

    def __init__(self):
        self.layers: List[Tuple[pygame.Surface, float]] = []
        self.loaded = False

    def load(self, scale: float = 1.0) -> bool:
        """Charge les couches de fond de la forêt."""
        base_path = Path(__file__).resolve().parents[2] / "Free Pixel Art Forest" / "PNG" / "Background layers"

        files = [
            ("Layer_0011_0.png", 0.05),
            ("Layer_0010_1.png", 0.1),
            ("Layer_0009_2.png", 0.15),
            ("Layer_0008_3.png", 0.2),
            ("Layer_0007_Lights.png", 0.25),
            ("Layer_0006_4.png", 0.3),
            ("Layer_0005_5.png", 0.4),
            ("Layer_0004_Lights.png", 0.45),
            ("Layer_0003_6.png", 0.5),
            ("Layer_0002_7.png", 0.6),
            ("Layer_0001_8.png", 0.8),
            ("Layer_0000_9.png", 1.0),
        ]

        for filename, parallax in files:
            filepath = os.path.join(base_path, filename)
            if os.path.exists(filepath):
                try:
                    image = pygame.image.load(filepath).convert_alpha()
                    if scale != 1.0:
                        w = int(image.get_width() * scale)
                        h = int(image.get_height() * scale)
                        image = pygame.transform.scale(image, (w, h))
                    self.layers.append((image, parallax))
                except Exception as e:
                    print(f"Erreur chargement fond {filename}: {e}")

        self.loaded = len(self.layers) > 0
        print(f"ForestBackgroundLayers: {len(self.layers)} couches chargées")
        return self.loaded

    def draw(self, surface: pygame.Surface, camera_x: float, camera_y: float) -> None:
        """Dessine les couches de fond avec effet parallax."""
        screen_w = surface.get_width()
        screen_h = surface.get_height()

        for image, parallax in self.layers:
            offset_x = -camera_x * parallax
            offset_y = -camera_y * parallax * 0.1

            img_w = image.get_width()
            start_x = offset_x % img_w - img_w

            img_h = image.get_height()
            draw_y = max(screen_h - img_h, min(0, int(offset_y)))

            x = start_x
            while x < screen_w:
                surface.blit(image, (int(x), draw_y))
                x += img_w


class MapGenerator:
    """Générateur de niveau avec tuiles procédurales forêt."""

    def __init__(self, tile_size: int = 32, theme: str = 'forest'):
        self.theme = theme
        self.tile_size = tile_size
        self.tileset = ProceduralTileset()
        self.backgrounds = ForestBackgroundLayers()
        self.loaded = False

    def load(self) -> bool:
        """Charge/génère tout."""
        if self.loaded:
            return True

        scale = self.tile_size / 32  # 32 = taille de base des tuiles procédurales
        self.tileset.load(scale)
        self.backgrounds.load(1.0)
        palette = {
            "ruins": ((194, 195, 220), (172, 184, 210)),
            "marsh": ((155, 221, 188), (126, 208, 178)),
            "frost": ((155, 207, 255), (137, 186, 255)),
            "ember": ((255, 163, 112), (255, 121, 98)),
        }.get(self.theme)
        if palette:
            terrain, scenery = palette
            for tile in self.tileset.tiles.values():
                tile.fill((*terrain, 255), special_flags=pygame.BLEND_RGBA_MULT)
            for layer, _ in self.backgrounds.layers:
                layer.fill((*scenery, 255), special_flags=pygame.BLEND_RGBA_MULT)


        self.loaded = True
        print(f"MapGenerator: Tuiles générées (tile_size={self.tile_size}px)")
        return True

    GROUND_ROW = 35

    def generate_level(self, tilemap, width: int = 100, height: int = 50,
                       level: Level = LEVELS[-1]) -> None:
        """Génère un niveau cohérent thème forêt."""
        if not self.loaded:
            self.load()

        ground_y = self.GROUND_ROW

        # 1. Sol principal avec herbe dessus
        for x in range(width):
            # Bord gauche au début
            if x == 0:
                tilemap.set_tile(x, ground_y, "grass_edge_left", solid=True)
            # Bord droit à la fin
            elif x == width - 1:
                tilemap.set_tile(x, ground_y, "grass_edge_right", solid=True)
            else:
                tilemap.set_tile(x, ground_y, "grass_top", solid=True)

            # Terre sous le sol
            for y in range(ground_y + 1, height):
                if y < ground_y + 4:
                    tilemap.set_tile(x, y, "dirt", solid=True)
                else:
                    tilemap.set_tile(x, y, "deep_earth", solid=True)

        # Marches basses à l'entrée, puis ruines à deux étages.
        for start, end, rise in level.terraces:
            y = ground_y - rise
            for x in range(start, min(end, width)):
                tilemap.set_tile(x, y, "stone_brick", solid=True)

        # Passerelles facultatives au-dessus du chemin principal.
        for start, end, rise in level.platforms:
            for x in range(start, min(end, width)):
                tilemap.set_tile(x, ground_y - rise, "wood_platform", solid=True, one_way=True)

        # Ravins peu profonds : le fond permet de refaire le saut.
        for start, end in level.gaps:
            for x in range(start, min(end, width)):
                tilemap.tiles.pop((x, ground_y), None)
                tilemap.set_tile(x, ground_y + 1, "stone", solid=True)

        # Décors posés sur le sol ou les ruines, sans collision.
        for start, end, spacing in ((2, 23, 3), (24, 54, 4), (55, 81, 3), (82, 99, 5)):
            for x in range(start, min(end, width), spacing):
                for y in range(ground_y - 2, ground_y + 1):
                    support = tilemap.tiles.get((x, y))
                    if support and support.solid and (x, y - 1) not in tilemap.tiles:
                        kind = "mushrooms" if x % 3 == 0 else "fern"
                        tilemap.set_tile(x, y - 1, kind, solid=False)
                        break

        # Piliers en arrière-plan à l'entrée de l'arène.
        for x in level.pillars:
            if x < width:
                for y in range(ground_y - 4, ground_y):
                    tilemap.set_tile(x, y, "wood_support", solid=False)

        for y in range(ground_y - 4, ground_y):
            tilemap.set_tile(width - 1, y, "stone_brick", solid=True)

        print(f"Niveau généré: {width}x{height}, sol à y={ground_y}")

    def draw_background(
        self, surface: pygame.Surface, camera_x: float, camera_y: float
    ) -> None:
        """Dessine les couches de fond."""
        if self.backgrounds.loaded:
            self.backgrounds.draw(surface, camera_x, camera_y)

    def get_tile_image(self, tile_type: str) -> Optional[pygame.Surface]:
        """Retourne l'image d'une tuile par son nom."""
        if not tile_type:
            return None
        return self.tileset.get_tile(tile_type)


@lru_cache(maxsize=5)
def get_map_generator(theme: str = "forest") -> MapGenerator:
    """Réutilise les surfaces déjà préparées pour chaque environnement."""
    return MapGenerator(theme=theme)
