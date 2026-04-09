"""
Base Manager - Gestion de la base (style Clash of Clans).
Grille de placement, bâtiments, économie de base.
"""
import pygame
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum, auto

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.economy import EconomyManager, ResourceType


class BuildingType(Enum):
    """Types de bâtiments disponibles."""
    TOWN_HALL = "town_hall"      # Hôtel de ville
    GOLD_MINE = "gold_mine"      # Mine d'or
    ENERGY_GENERATOR = "energy_generator"  # Générateur d'énergie
    COFFRE_FORT = "coffre_fort"  # Stockage (CDC §3.2)
    TOWER = "tower"              # Tour de défense
    CANNON = "cannon"            # Canon à Bombes - splash (CDC §3.2)
    WALL = "wall"                # Mur de défense
    TRAP = "trap"                # Piège à Ressorts (CDC §3.2)
    LABORATORY = "laboratory"    # Laboratoire de recherche (CDC §3.2)
    BARRACKS = "barracks"        # Caserne


@dataclass
class BuildingStats:
    """Statistiques d'un bâtiment."""
    name: str
    width: int  # En cellules de grille
    height: int
    cost_gold: int
    cost_energy: int
    max_level: int
    health: int
    description: str = ""
    
    def get_upgrade_cost(self, current_level: int) -> Tuple[int, int]:
        """
        Calcule le coût d'amélioration au niveau suivant.
        Formule: coût_base * (1.5 ^ niveau_actuel)
        """
        if current_level >= self.max_level:
            return (0, 0)  # Niveau max atteint
        
        multiplier = 1.5 ** current_level
        gold_cost = int(self.cost_gold * multiplier)
        energy_cost = int(self.cost_energy * multiplier)
        return (gold_cost, energy_cost)


# Stats des bâtiments par type
BUILDING_STATS = {
    BuildingType.TOWN_HALL: BuildingStats(
        "Hôtel de Ville", 3, 3, 0, 0, 10, 1000,
        "Centre de votre base, détermine le niveau max"
    ),
    BuildingType.GOLD_MINE: BuildingStats(
        "Mine d'Or", 2, 2, 100, 0, 5, 200,
        "Génère de l'or passivement"
    ),
    BuildingType.ENERGY_GENERATOR: BuildingStats(
        "Générateur", 2, 2, 150, 0, 5, 200,
        "Produit de l'énergie"
    ),
    BuildingType.COFFRE_FORT: BuildingStats(
        "Coffre-Fort", 2, 2, 200, 0, 5, 300,
        "Augmente la capacité de stockage"
    ),
    BuildingType.TOWER: BuildingStats(
        "Tour de Tir", 2, 2, 200, 50, 10, 300,
        "Attaque automatique les ennemis"
    ),
    BuildingType.CANNON: BuildingStats(
        "Canon à Bombes", 3, 2, 350, 100, 8, 400,
        "Dégâts de zone (splash)"
    ),
    BuildingType.WALL: BuildingStats(
        "Mur", 1, 1, 50, 0, 10, 150,
        "Canalise les ennemis"
    ),
    BuildingType.TRAP: BuildingStats(
        "Piège à Ressorts", 1, 1, 150, 0, 5, 50,
        "Dégâts instantanés au passage"
    ),
    BuildingType.LABORATORY: BuildingStats(
        "Laboratoire", 3, 2, 400, 150, 5, 200,
        "Recherche de compétences héros"
    ),
    BuildingType.BARRACKS: BuildingStats(
        "Caserne", 3, 2, 300, 100, 5, 250,
        "Déploie des soldats défenseurs"
    ),
}


@dataclass
class Building:
    """Instance d'un bâtiment placé."""
    building_type: BuildingType
    grid_x: int
    grid_y: int
    level: int = 1
    health: int = 0
    max_health: int = 0
    active: bool = True
    
    def __post_init__(self):
        if self.health == 0:
            stats = BUILDING_STATS[self.building_type]
            self.health = stats.health
            self.max_health = stats.health
    
    @property
    def stats(self) -> BuildingStats:
        return BUILDING_STATS[self.building_type]
    
    @property
    def width(self) -> int:
        return self.stats.width
    
    @property
    def height(self) -> int:
        return self.stats.height
    
    def get_rect(self, cell_size: int = 32) -> pygame.Rect:
        """Retourne le rectangle en pixels."""
        return pygame.Rect(
            self.grid_x * cell_size,
            self.grid_y * cell_size,
            self.width * cell_size,
            self.height * cell_size
        )
    
    def upgrade(self) -> bool:
        """Améliore le bâtiment si possible (sans vérification des coûts)."""
        if self.level < self.stats.max_level:
            self.level += 1
            self.max_health = int(self.stats.health * (1 + (self.level - 1) * 0.2))
            self.health = self.max_health
            return True
        return False
    
    def can_upgrade(self, economy: 'EconomyManager') -> bool:
        """Vérifie si l'amélioration est possible (niveau et ressources)."""
        if self.level >= self.stats.max_level:
            return False
        
        gold_cost, energy_cost = self.get_upgrade_cost()
        return (economy.has_enough(ResourceType.GOLD, gold_cost) and
                economy.has_enough(ResourceType.ENERGY, energy_cost))
    
    def get_upgrade_cost(self) -> Tuple[int, int]:
        """Retourne le coût d'amélioration au niveau suivant."""
        return self.stats.get_upgrade_cost(self.level)
    
    def try_upgrade(self, economy: 'EconomyManager') -> bool:
        """Tente d'améliorer le bâtiment en payant le coût."""
        if not self.can_upgrade(economy):
            return False
        
        gold_cost, energy_cost = self.get_upgrade_cost()
        economy.remove_resource(ResourceType.GOLD, gold_cost)
        economy.remove_resource(ResourceType.ENERGY, energy_cost)
        
        return self.upgrade()
    
    def take_damage(self, damage: int) -> None:
        """Inflige des dégâts au bâtiment."""
        self.health -= damage
        if self.health <= 0:
            self.active = False
    
    def repair(self, amount: int) -> None:
        """Répare le bâtiment."""
        self.health = min(self.health + amount, self.max_health)


class BaseGrid:
    """
    Grille de placement pour la base.
    Vue isométrique ou grille 2D classique.
    """
    
    def __init__(self, width: int = 20, height: int = 20, cell_size: int = 32):
        self.width = width
        self.height = height
        self.cell_size = cell_size
        
        # Grille: None = vide, Building = occupé
        self.grid: List[List[Optional[Building]]] = [
            [None for _ in range(height)] for _ in range(width)
        ]
        
        # Bâtiments placés
        self.buildings: List[Building] = []
        
        # Sélection
        self.selected_cell: Optional[Tuple[int, int]] = None
        self.hover_cell: Optional[Tuple[int, int]] = None
        
        # Mode placement
        self.placement_mode = False
        self.selected_building_type: Optional[BuildingType] = None
    
    def is_valid_position(self, grid_x: int, grid_y: int, 
                          building_width: int = 1, building_height: int = 1) -> bool:
        """Vérifie si une position est valide pour placement."""
        # Hors limites
        if grid_x < 0 or grid_y < 0:
            return False
        if grid_x + building_width > self.width:
            return False
        if grid_y + building_height > self.height:
            return False
        
        # Vérifier collision avec autres bâtiments
        for dx in range(building_width):
            for dy in range(building_height):
                if self.grid[grid_x + dx][grid_y + dy] is not None:
                    return False
        
        return True
    
    def place_building(self, building_type: BuildingType, 
                       grid_x: int, grid_y: int) -> Optional[Building]:
        """
        Place un bâtiment à la position donnée.
        Retourne le bâtiment créé ou None si impossible.
        """
        stats = BUILDING_STATS[building_type]
        
        # Vérifier position valide
        if not self.is_valid_position(grid_x, grid_y, stats.width, stats.height):
            return None
        
        # Vérifier ressources
        economy = EconomyManager()
        if not economy.has_enough(ResourceType.GOLD, stats.cost_gold):
            return None
        if not economy.has_enough(ResourceType.ENERGY, stats.cost_energy):
            return None
        
        # Payer
        economy.remove_resource(ResourceType.GOLD, stats.cost_gold)
        economy.remove_resource(ResourceType.ENERGY, stats.cost_energy)
        
        # Créer bâtiment
        building = Building(building_type, grid_x, grid_y)
        
        # Placer sur la grille
        for dx in range(stats.width):
            for dy in range(stats.height):
                self.grid[grid_x + dx][grid_y + dy] = building
        
        self.buildings.append(building)
        print(f"Bâtiment placé: {stats.name} en ({grid_x}, {grid_y})")
        
        return building
    
    def remove_building(self, grid_x: int, grid_y: int) -> bool:
        """Supprime un bâtiment à la position donnée."""
        building = self.grid[grid_x][grid_y]
        if building is None:
            return False
        
        # Marquer comme inactif
        building.active = False
        
        # Libérer la grille
        for x in range(self.width):
            for y in range(self.height):
                if self.grid[x][y] == building:
                    self.grid[x][y] = None
        
        # Retirer de la liste
        if building in self.buildings:
            self.buildings.remove(building)
        
        print(f"Bâtiment supprimé: {building.stats.name}")
        return True
    
    def get_building_at(self, grid_x: int, grid_y: int) -> Optional[Building]:
        """Retourne le bâtiment à une position grille."""
        if 0 <= grid_x < self.width and 0 <= grid_y < self.height:
            return self.grid[grid_x][grid_y]
        return None
    
    def screen_to_grid(self, screen_x: int, screen_y: int, 
                       camera_offset: Tuple[int, int] = (0, 0)) -> Tuple[int, int]:
        """Convertit coordonnées écran en coordonnées grille."""
        world_x = screen_x + camera_offset[0]
        world_y = screen_y + camera_offset[1]
        
        grid_x = world_x // self.cell_size
        grid_y = world_y // self.cell_size
        
        return (grid_x, grid_y)
    
    def grid_to_screen(self, grid_x: int, grid_y: int,
                       camera_offset: Tuple[int, int] = (0, 0)) -> Tuple[int, int]:
        """Convertit coordonnées grille en coordonnées écran."""
        screen_x = grid_x * self.cell_size - camera_offset[0]
        screen_y = grid_y * self.cell_size - camera_offset[1]
        return (screen_x, screen_y)
    
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)) -> None:
        """Dessine la grille et les bâtiments."""
        # Dessiner la grille
        for x in range(self.width + 1):
            start_pos = self.grid_to_screen(x, 0, camera_offset)
            end_pos = self.grid_to_screen(x, self.height, camera_offset)
            pygame.draw.line(surface, (60, 60, 60), start_pos, end_pos, 1)
        
        for y in range(self.height + 1):
            start_pos = self.grid_to_screen(0, y, camera_offset)
            end_pos = self.grid_to_screen(self.width, y, camera_offset)
            pygame.draw.line(surface, (60, 60, 60), start_pos, end_pos, 1)
        
        # Dessiner les bâtiments
        for building in self.buildings:
            if building.active:
                self._draw_building(surface, building, camera_offset)
        
        # Dessiner highlight de survol
        if self.hover_cell:
            self._draw_highlight(surface, self.hover_cell, camera_offset, (100, 200, 100, 100))
        
        # Dessiner sélection
        if self.selected_cell:
            self._draw_highlight(surface, self.selected_cell, camera_offset, (200, 200, 100, 150))
    
    def _draw_building(self, surface: pygame.Surface, building: Building,
                       camera_offset: Tuple[int, int]) -> None:
        """Dessine un bâtiment."""
        rect = building.get_rect(self.cell_size)
        screen_rect = rect.move(-camera_offset[0], -camera_offset[1])
        
        # Couleur selon type
        colors = {
            BuildingType.TOWN_HALL: (200, 150, 50),    # Or
            BuildingType.GOLD_MINE: (255, 215, 0),     # Or brillant
            BuildingType.ENERGY_GENERATOR: (0, 200, 255),  # Bleu énergie
            BuildingType.COFFRE_FORT: (139, 90, 43),   # Brun cuir
            BuildingType.TOWER: (150, 50, 50),       # Rouge foncé
            BuildingType.CANNON: (80, 80, 100),      # Gris acier
            BuildingType.WALL: (128, 128, 128),      # Gris
            BuildingType.TRAP: (60, 60, 80),         # Gris foncé (caché)
            BuildingType.LABORATORY: (100, 50, 150), # Violet
            BuildingType.BARRACKS: (100, 100, 150),   # Bleu foncé
        }
        
        color = colors.get(building.building_type, (150, 150, 150))
        
        # Fond
        pygame.draw.rect(surface, color, screen_rect)
        
        # Bordure
        pygame.draw.rect(surface, (50, 50, 50), screen_rect, 2)
        
        # Highlight haut (effet 3D simple)
        highlight_rect = screen_rect.copy()
        highlight_rect.height = 4
        pygame.draw.rect(surface, 
                        (min(255, color[0] + 40), min(255, color[1] + 40), min(255, color[2] + 40)),
                        highlight_rect)
        
        # Nom
        font = pygame.font.SysFont("arial", 12)
        name_text = font.render(building.stats.name[:8], True, (255, 255, 255))
        text_x = screen_rect.centerx - name_text.get_width() // 2
        text_y = screen_rect.centery - name_text.get_height() // 2
        surface.blit(name_text, (text_x, text_y))
        
        # Niveau (coin supérieur droit)
        level_text = font.render(f"Lv{building.level}", True, (255, 255, 200))
        surface.blit(level_text, (screen_rect.right - 20, screen_rect.top + 2))
        
        # Barre de vie si endommagé
        if building.health < building.max_health:
            bar_width = screen_rect.width - 4
            bar_height = 4
            bar_x = screen_rect.left + 2
            bar_y = screen_rect.bottom - 6
            
            hp_percent = building.health / building.max_health
            pygame.draw.rect(surface, (100, 0, 0), (bar_x, bar_y, bar_width, bar_height))
            pygame.draw.rect(surface, (0, 200, 0), (bar_x, bar_y, int(bar_width * hp_percent), bar_height))
    
    def _draw_highlight(self, surface: pygame.Surface, cell: Tuple[int, int],
                        camera_offset: Tuple[int, int], color: Tuple[int, ...]) -> None:
        """Dessine un highlight sur une cellule."""
        screen_pos = self.grid_to_screen(cell[0], cell[1], camera_offset)
        rect = pygame.Rect(screen_pos[0], screen_pos[1], self.cell_size, self.cell_size)
        
        # Surface semi-transparente
        highlight = pygame.Surface((self.cell_size, self.cell_size), pygame.SRCALPHA)
        highlight.fill(color)
        surface.blit(highlight, rect)
        
        # Bordure
        pygame.draw.rect(surface, color[:3], rect, 2)


class BaseManager:
    """
    Gestionnaire principal de la base.
    Singleton pour accès global.
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance
    
    def _init(self):
        """Initialisation."""
        self.grid = BaseGrid(width=24, height=24, cell_size=32)
        self.economy = EconomyManager()
        
        # Statistiques de production
        self.gold_production_rate = 0.0  # Or par seconde
        self.energy_production_rate = 0.0  # Énergie par seconde
        
        # Timer
        self.production_timer = 0.0
        
        # Limitations par niveau d'Hôtel de Ville (CDC §5.2)
        self.town_hall_level_limits = {
            # (niveau_min_hdv, bâtiments_max)
            1: 5,
            2: 5,
            3: 10,
            4: 10,
            5: 16,
            6: 16,
            7: 22,
            8: 22,
            9: 30,
            10: 30,
        }
        
        # Bâtiments débloqués par niveau HdV
        self.building_unlocks = {
            # Niveau HdV: liste des bâtiments disponibles
            1: [BuildingType.GOLD_MINE, BuildingType.ENERGY_GENERATOR, 
                BuildingType.TOWER, BuildingType.WALL],
            2: [BuildingType.GOLD_MINE, BuildingType.ENERGY_GENERATOR,
                BuildingType.TOWER, BuildingType.WALL],
            3: [BuildingType.GOLD_MINE, BuildingType.ENERGY_GENERATOR,
                BuildingType.COFFRE_FORT, BuildingType.TOWER, BuildingType.CANNON,
                BuildingType.WALL, BuildingType.BARRACKS, BuildingType.LABORATORY],
            4: [BuildingType.GOLD_MINE, BuildingType.ENERGY_GENERATOR,
                BuildingType.COFFRE_FORT, BuildingType.TOWER, BuildingType.CANNON,
                BuildingType.WALL, BuildingType.BARRACKS, BuildingType.LABORATORY],
            5: [BuildingType.GOLD_MINE, BuildingType.ENERGY_GENERATOR,
                BuildingType.COFFRE_FORT, BuildingType.TOWER, BuildingType.CANNON,
                BuildingType.WALL, BuildingType.TRAP, BuildingType.BARRACKS, 
                BuildingType.LABORATORY],
        }
    
    def get_town_hall(self) -> Optional[Building]:
        """Retourne l'Hôtel de Ville de la base."""
        for building in self.grid.buildings:
            if building.building_type == BuildingType.TOWN_HALL and building.active:
                return building
        return None
    
    def get_town_hall_level(self) -> int:
        """Retourne le niveau de l'Hôtel de Ville."""
        th = self.get_town_hall()
        return th.level if th else 1
    
    def get_max_buildings(self) -> int:
        """Retourne le nombre max de bâtiments selon le niveau HdV."""
        th_level = self.get_town_hall_level()
        return self.town_hall_level_limits.get(th_level, 5)
    
    def can_place_building_type(self, building_type: BuildingType) -> bool:
        """Vérifie si le type de bâtiment est débloqué selon le niveau HdV."""
        if building_type == BuildingType.TOWN_HALL:
            return True  # HdV toujours plaçable (une seule)
        
        th_level = self.get_town_hall_level()
        unlocked = self.building_unlocks.get(th_level, self.building_unlocks[1])
        return building_type in unlocked
    
    def can_place_building(self) -> bool:
        """Vérifie si on peut encore placer des bâtiments (limite atteinte?)."""
        max_buildings = self.get_max_buildings()
        current_count = len([b for b in self.grid.buildings 
                           if b.active and b.building_type != BuildingType.TOWN_HALL])
        return current_count < max_buildings
    
    def update(self, dt: float) -> None:
        """Update la base (production de ressources)."""
        self.production_timer += dt
        
        # Calculer production
        self._calculate_production()
        
        # Produire toutes les secondes
        if self.production_timer >= 1.0:
            self._produce_resources()
            self.production_timer = 0.0
    
    def _calculate_production(self) -> None:
        """Calcule les taux de production basés sur les bâtiments."""
        gold_rate = 0.0
        energy_rate = 0.0
        
        for building in self.grid.buildings:
            if not building.active:
                continue
            
            if building.building_type == BuildingType.GOLD_MINE:
                # 10 or par niveau par minute → converti en or/sec
                gold_rate += (10 * building.level) / 60.0
            
            elif building.building_type == BuildingType.ENERGY_GENERATOR:
                # 5 énergie par niveau par minute
                energy_rate += (5 * building.level) / 60.0
        
        self.gold_production_rate = gold_rate
        self.energy_production_rate = energy_rate
    
    def _produce_resources(self) -> None:
        """Produit les ressources."""
        if self.gold_production_rate > 0:
            self.economy.add_resource(ResourceType.GOLD, int(self.gold_production_rate))
        
        if self.energy_production_rate > 0:
            self.economy.add_resource(ResourceType.ENERGY, int(self.energy_production_rate))
    
    def place_building(self, building_type: BuildingType, grid_x: int, grid_y: int) -> bool:
        """Place un bâtiment avec vérification des limitations HdV."""
        # Vérifier si le type est débloqué
        if not self.can_place_building_type(building_type):
            print(f"Bâtiment {building_type.value} non débloqué (HdV niveau {self.get_town_hall_level()})")
            return False
        
        # Vérifier la limite de bâtiments
        if not self.can_place_building() and building_type != BuildingType.TOWN_HALL:
            print(f"Limite de bâtiments atteinte ({self.get_max_buildings()})")
            return False
        
        building = self.grid.place_building(building_type, grid_x, grid_y)
        return building is not None
    
    def get_production_info(self) -> Tuple[float, float]:
        """Retourne (or/sec, énergie/sec)."""
        return (self.gold_production_rate, self.energy_production_rate)


# Fonctions utilitaires
def get_base_manager() -> BaseManager:
    """Retourne l'instance singleton."""
    return BaseManager()
