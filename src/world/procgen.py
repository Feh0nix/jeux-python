"""
Procgen - Génération procédurale avancée de niveaux Metroidvania.
Crée des environnements structurés avec rooms, corridors, et thèmes.
"""
import pygame
import random
from typing import List, Tuple, Dict, Optional, Set
from dataclasses import dataclass, field
from enum import Enum, auto

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class RoomType(Enum):
    """Types de salles/zones."""
    SPAWN = auto()       # Zone de départ
    CAVERN = auto()      # Grande caverne ouverte
    MINE = auto()        # Mine avec structures bois
    CORRIDOR = auto()    # Couloir de liaison
    PIT = auto()         # Trou/puits vertical
    PLATFORM = auto()    # Salle avec plateformes
    BOSS = auto()        # Salle de boss


@dataclass
class Room:
    """Une salle/zone dans le niveau."""
    x: int  # Position grille (tuiles)
    y: int
    width: int
    height: int
    room_type: RoomType
    
    # Connexions
    connections: List['Room'] = field(default_factory=list)
    
    def get_center(self) -> Tuple[int, int]:
        """Retourne le centre de la salle."""
        return (self.x + self.width // 2, self.y + self.height // 2)
    
    def intersects(self, other: 'Room', padding: int = 2) -> bool:
        """Vérifie si deux salles se chevauchent."""
        return (
            self.x - padding < other.x + other.width + padding and
            self.x + self.width + padding > other.x - padding and
            self.y - padding < other.y + other.height + padding and
            self.y + self.height + padding > other.y - padding
        )
    
    def get_random_point(self) -> Tuple[int, int]:
        """Retourne un point aléatoire dans la salle."""
        return (
            random.randint(self.x + 2, self.x + self.width - 3),
            random.randint(self.y + 2, self.y + self.height - 3)
        )


@dataclass
class Corridor:
    """Un corridor connectant deux salles."""
    start: Tuple[int, int]
    end: Tuple[int, int]
    width: int = 2  # Largeur du corridor
    has_scaffolding: bool = False  # Structures en bois


class EnvironmentTheme(Enum):
    """Thèmes d'environnement."""
    CAVERN_ICE = auto()      # Caverne glacée (comme l'image)
    CAVERN_DARK = auto()     # Caverne sombre
    MINE_WOOD = auto()       # Mine avec boiseries
    MINE_DEEP = auto()       # Mine profonde
    RUINS = auto()           # Ruines anciennes


class DungeonGenerator:
    """
    Générateur de donjon procédural avec BSP et thèmes.
    """
    
    def __init__(self, width: int = 120, height: int = 60, min_room_size: int = 8):
        self.width = width
        self.height = height
        self.min_room_size = min_room_size
        
        self.rooms: List[Room] = []
        self.corridors: List[Corridor] = []
        self.theme = EnvironmentTheme.CAVERN_ICE
        
        # Grille de génération
        self.grid: List[List[str]] = [["air" for _ in range(height)] for _ in range(width)]
        
        # Tileset indices pour chaque thème
        self.theme_tiles = {
            EnvironmentTheme.CAVERN_ICE: {
                "wall_top": list(range(0, 64)),      # Bordures haut
                "wall_side": list(range(64, 128)),   # Murs côtés
                "ground": list(range(128, 192)),     # Sol
                "platform": list(range(192, 256)),   # Plateformes
                "decoration": list(range(256, 320)), # Décors glace
            },
            EnvironmentTheme.MINE_WOOD: {
                "wall_top": list(range(320, 384)),
                "wall_side": list(range(384, 448)),
                "ground": list(range(448, 512)),
                "platform": list(range(512, 576)),
                "scaffold": list(range(576, 640)),   # Structures bois
            },
        }
    
    def generate(self, theme: EnvironmentTheme = EnvironmentTheme.CAVERN_ICE) -> None:
        """Génère un niveau complet."""
        self.theme = theme
        self.rooms.clear()
        self.corridors.clear()
        self.grid = [["air" for _ in range(self.height)] for _ in range(self.width)]
        
        # 1. Générer les salles avec BSP
        self._generate_rooms_bsp()
        
        # 2. Connecter les salles
        self._connect_rooms()
        
        # 3. Placer le contenu
        self._populate_rooms()
        
        print(f"Donjon généré: {len(self.rooms)} salles, {len(self.corridors)} corridors")
    
    def _generate_rooms_bsp(self) -> None:
        """Génère les salles en utilisant Binary Space Partitioning."""
        # Commencer avec une grande zone
        initial_room = Room(5, 5, self.width - 10, self.height - 10, RoomType.CAVERN)
        areas = [initial_room]
        
        # Subdiviser récursivement
        for _ in range(6):  # Nombre de divisions
            new_areas = []
            for area in areas:
                if area.width > self.min_room_size * 2 + 4 and random.random() > 0.3:
                    # Diviser horizontalement
                    split_x = random.randint(
                        area.x + self.min_room_size + 2,
                        area.x + area.width - self.min_room_size - 2
                    )
                    
                    left = Room(area.x, area.y, split_x - area.x, area.height, RoomType.CAVERN)
                    right = Room(split_x, area.y, area.x + area.width - split_x, area.height, RoomType.CAVERN)
                    
                    new_areas.extend([left, right])
                elif area.height > self.min_room_size * 2 + 4 and random.random() > 0.3:
                    # Diviser verticalement
                    split_y = random.randint(
                        area.y + self.min_room_size + 2,
                        area.y + area.height - self.min_room_size - 2
                    )
                    
                    top = Room(area.x, area.y, area.width, split_y - area.y, RoomType.CAVERN)
                    bottom = Room(area.x, split_y, area.width, area.y + area.height - split_y, RoomType.CAVERN)
                    
                    new_areas.extend([top, bottom])
                else:
                    new_areas.append(area)
            
            areas = new_areas
        
        # Créer les vraies salles dans chaque zone
        for area in areas:
            # Réduire un peu pour créer des murs
            margin = random.randint(2, 4)
            room = Room(
                area.x + margin,
                area.y + margin,
                max(self.min_room_size, area.width - margin * 2),
                max(self.min_room_size, area.height - margin * 2),
                self._choose_room_type(area)
            )
            
            # Vérifier les collisions
            if not any(room.intersects(r, 3) for r in self.rooms):
                self.rooms.append(room)
        
        # Trier par position X pour connexion logique
        self.rooms.sort(key=lambda r: r.x)
        
        # Définir la première comme spawn
        if self.rooms:
            self.rooms[0].room_type = RoomType.SPAWN
            # Dernière comme boss room si assez grande
            large_rooms = [r for r in self.rooms if r.width > 15 and r.height > 12]
            if large_rooms:
                large_rooms[-1].room_type = RoomType.BOSS
    
    def _choose_room_type(self, area: Room) -> RoomType:
        """Choisit un type de salle selon la taille et position."""
        if area.width > 20 and area.height > 15:
            return random.choice([RoomType.CAVERN, RoomType.PIT])
        elif area.width > 12 and area.height > 8:
            return random.choice([RoomType.MINE, RoomType.PLATFORM])
        else:
            return RoomType.CORRIDOR
    
    def _connect_rooms(self) -> None:
        """Connecte les salles avec des corridors."""
        if len(self.rooms) < 2:
            return
        
        # Connecter chaque salle à la suivante
        for i in range(len(self.rooms) - 1):
            room1 = self.rooms[i]
            room2 = self.rooms[i + 1]
            
            # Créer corridor
            start = room1.get_center()
            end = room2.get_center()
            
            corridor = Corridor(start, end, width=2 + random.randint(0, 2))
            corridor.has_scaffolding = random.random() > 0.5
            self.corridors.append(corridor)
            
            # Marquer connexion
            room1.connections.append(room2)
            room2.connections.append(room1)
        
        # Ajouter quelques connexions additionnelles pour créer des loops
        for room in self.rooms:
            if len(room.connections) < 2 and random.random() > 0.7:
                # Trouver une salle proche non connectée
                nearby = [r for r in self.rooms if r != room and r not in room.connections]
                if nearby:
                    closest = min(nearby, key=lambda r: abs(r.x - room.x) + abs(r.y - room.y))
                    if abs(closest.x - room.x) + abs(closest.y - room.y) < 30:
                        corridor = Corridor(room.get_center(), closest.get_center(), width=2)
                        self.corridors.append(corridor)
                        room.connections.append(closest)
                        closest.connections.append(room)
    
    def _populate_rooms(self) -> None:
        """Remplit les salles avec des tuiles."""
        tiles = self.theme_tiles.get(self.theme, self.theme_tiles[EnvironmentTheme.CAVERN_ICE])
        
        # 1. Placer les salles
        for room in self.rooms:
            self._build_room(room, tiles)
        
        # 2. Placer les corridors
        for corridor in self.corridors:
            self._build_corridor(corridor, tiles)
        
        # 3. Ajouter des détails
        self._add_details(tiles)
    
    def _build_room(self, room: Room, tiles: Dict[str, List[int]]) -> None:
        """Construit une salle avec murs et sol."""
        # Sol et plafond
        for x in range(room.x, room.x + room.width):
            # Plafond (ligne supérieure)
            wall_idx = random.choice(tiles.get("wall_top", [0]))
            self.grid[x][room.y] = f"wall_{wall_idx}"
            
            # Sol (ligne inférieure)
            if room.room_type != RoomType.PIT or random.random() > 0.3:
                ground_idx = random.choice(tiles.get("ground", [128]))
                self.grid[x][room.y + room.height - 1] = f"ground_{ground_idx}"
                
                # Couches de sol supplémentaires
                for y in range(room.y + room.height - 3, room.y + room.height - 1):
                    if self.grid[x][y] == "air":
                        self.grid[x][y] = f"ground_{ground_idx}"
        
        # Murs latéraux
        for y in range(room.y, room.y + room.height):
            wall_idx = random.choice(tiles.get("wall_side", [64]))
            self.grid[room.x][y] = f"wall_{wall_idx}"
            self.grid[room.x + room.width - 1][y] = f"wall_{wall_idx}"
        
        # Contenu spécifique au type
        if room.room_type == RoomType.PLATFORM:
            # Plateformes flottantes
            for _ in range(3):
                px = random.randint(room.x + 3, room.x + room.width - 4)
                py = random.randint(room.y + 4, room.y + room.height - 4)
                pw = random.randint(3, 6)
                for i in range(pw):
                    if px + i < self.width:
                        plat_idx = random.choice(tiles.get("platform", [192]))
                        self.grid[px + i][py] = f"platform_{plat_idx}"
        
        elif room.room_type == RoomType.MINE:
            # Structures en bois (scaffolding)
            self._add_scaffolding(room, tiles)
        
        elif room.room_type == RoomType.PIT:
            # Trou au centre
            center_x = room.x + room.width // 2
            for x in range(center_x - 2, center_x + 3):
                for y in range(room.y + 2, room.y + room.height - 2):
                    self.grid[x][y] = "air"  # Trou vide
    
    def _build_corridor(self, corridor: Corridor, tiles: Dict[str, List[int]]) -> None:
        """Construit un corridor entre deux points."""
        x1, y1 = corridor.start
        x2, y2 = corridor.end
        
        # L-shape corridor
        mid_x = x2
        mid_y = y1
        
        # Premier segment (horizontal)
        start_x, end_x = min(x1, mid_x), max(x1, mid_x)
        for x in range(start_x, end_x + 1):
            for dy in range(-corridor.width // 2, corridor.width // 2 + 1):
                if 0 <= y1 + dy < self.height:
                    if self.grid[x][y1 + dy] == "air":
                        ground_idx = random.choice(tiles.get("ground", [128]))
                        self.grid[x][y1 + dy] = f"ground_{ground_idx}"
        
        # Second segment (vertical)
        start_y, end_y = min(y1, y2), max(y1, y2)
        for y in range(start_y, end_y + 1):
            for dx in range(-corridor.width // 2, corridor.width // 2 + 1):
                if 0 <= mid_x + dx < self.width:
                    if self.grid[mid_x + dx][y] == "air":
                        ground_idx = random.choice(tiles.get("ground", [128]))
                        self.grid[mid_x + dx][y] = f"ground_{ground_idx}"
        
        # Ajouter structures en bois si demandé
        if corridor.has_scaffolding:
            self._add_corridor_scaffolding(corridor, tiles)
    
    def _add_scaffolding(self, room: Room, tiles: Dict[str, List[int]]) -> None:
        """Ajoute des structures en bois dans une salle."""
        scaffold_indices = tiles.get("scaffold", [576, 577, 578, 579])
        
        # Piliers de bois
        for _ in range(2):
            px = random.randint(room.x + 3, room.x + room.width - 4)
            for y in range(room.y + 1, room.y + room.height - 1):
                if self.grid[px][y] == "air":
                    scaffold_idx = random.choice(scaffold_indices)
                    self.grid[px][y] = f"scaffold_{scaffold_idx}"
        
        # Plateformes en bois
        for _ in range(2):
            px = random.randint(room.x + 2, room.x + room.width - 5)
            py = random.randint(room.y + 3, room.y + room.height - 4)
            pw = random.randint(4, 8)
            
            for i in range(pw):
                if px + i < self.width and py < self.height:
                    if self.grid[px + i][py] == "air":
                        scaffold_idx = random.choice(scaffold_indices)
                        self.grid[px + i][py] = f"scaffold_{scaffold_idx}"
    
    def _add_corridor_scaffolding(self, corridor: Corridor, tiles: Dict[str, List[int]]) -> None:
        """Ajoute des structures en bois dans un corridor."""
        scaffold_indices = tiles.get("scaffold", [576, 577, 578, 579])
        
        # Points le long du corridor
        x1, y1 = corridor.start
        x2, y2 = corridor.end
        
        # Ajouter des étais au milieu
        mid_x = (x1 + x2) // 2
        if 0 <= mid_x < self.width:
            for y in range(min(y1, y2), max(y1, y2) + 1):
                if 0 <= y < self.height and self.grid[mid_x][y] == "air":
                    if random.random() > 0.5:
                        scaffold_idx = random.choice(scaffold_indices)
                        self.grid[mid_x][y] = f"scaffold_{scaffold_idx}"
    
    def _add_details(self, tiles: Dict[str, List[int]]) -> None:
        """Ajoute des détails décoratifs."""
        # Désactivé pour éviter les tuiles non solides qui remplacent le sol
        return
        
        decor_indices = tiles.get("decoration", [256, 257, 258, 259])
        
        for _ in range(100):  # 100 détails aléatoires
            x = random.randint(0, self.width - 1)
            y = random.randint(0, self.height - 1)
            
            # Placer seulement sur les murs ou sol
            if self.grid[x][y] not in ("air", None) and random.random() > 0.7:
                decor_idx = random.choice(decor_indices)
                # Créer une tuile de décor (non-solide)
                self.grid[x][y] = f"decoration_{decor_idx}"
    
    def apply_to_tilemap(self, tilemap) -> Tuple[int, int]:
        """Applique la génération à un tilemap existant."""
        spawn_point = (100, 300)  # Default
        
        for x in range(min(self.width, tilemap.width)):
            for y in range(min(self.height, tilemap.height)):
                tile_type = self.grid[x][y]
                if tile_type != "air":
                    tilemap.set_tile(x, y, tile_type)
        
        # Trouver le point de spawn (première salle)
        if self.rooms:
            spawn_room = self.rooms[0]
            spawn_x = (spawn_room.x + spawn_room.width // 2) * tilemap.TILE_SIZE
            spawn_y = (spawn_room.y + spawn_room.height - 2) * tilemap.TILE_SIZE
            spawn_point = (spawn_x, spawn_y)
        
        return spawn_point
    
    def get_spawn_position(self) -> Tuple[int, int]:
        """Retourne la position de spawn en pixels."""
        if self.rooms:
            room = self.rooms[0]
            return (
                (room.x + room.width // 2) * 32,
                (room.y + room.height - 2) * 32
            )
        return (100, 300)
    
    def get_boss_position(self) -> Optional[Tuple[int, int]]:
        """Retourne la position de la salle de boss."""
        boss_rooms = [r for r in self.rooms if r.room_type == RoomType.BOSS]
        if boss_rooms:
            room = boss_rooms[0]
            return (
                (room.x + room.width // 2) * 32,
                (room.y + room.height // 2) * 32
            )
        return None


# Fonctions utilitaires
def generate_dungeon(width: int = 120, height: int = 60, 
                     theme: EnvironmentTheme = EnvironmentTheme.CAVERN_ICE,
                     tilemap=None) -> DungeonGenerator:
    """Génère un donjon et l'applique optionnellement à un tilemap."""
    gen = DungeonGenerator(width, height)
    gen.generate(theme)
    
    if tilemap:
        gen.apply_to_tilemap(tilemap)
    
    return gen
