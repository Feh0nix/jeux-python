"""
IA défensive pour les bâtiments de défense (Tour, Canon).
Gère le ciblage automatique et les tirs.
"""
import pygame
import math
from typing import Optional, List, Tuple
from dataclasses import dataclass

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.base_manager import Building, BuildingType, BUILDING_STATS


@dataclass
class Projectile:
    """Projectile tiré par une défense."""
    x: float
    y: float
    target_x: float
    target_y: float
    speed: float = 400.0
    damage: int = 10
    splash_radius: float = 0.0  # 0 = pas de splash
    active: bool = True
    
    def update(self, dt: float) -> None:
        """Déplace le projectile vers sa cible."""
        if not self.active:
            return
        
        # Direction vers la cible
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = math.sqrt(dx * dx + dy * dy)
        
        if dist < 10:  # Atteint la cible
            self.active = False
            return
        
        # Normaliser et avancer
        self.x += (dx / dist) * self.speed * dt
        self.y += (dy / dist) * self.speed * dt
    
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int]) -> None:
        """Dessine le projectile."""
        if not self.active:
            return
        
        screen_x = int(self.x - camera_offset[0])
        screen_y = int(self.y - camera_offset[1])
        
        color = (255, 200, 50) if self.splash_radius > 0 else (255, 100, 50)
        pygame.draw.circle(surface, color, (screen_x, screen_y), 4)


class DefenseBuilding:
    """
    Wrapper pour un bâtiment défensif avec logique de tir.
    Gère le ciblage, cooldown, et création de projectiles.
    """
    
    def __init__(self, building: Building, cell_size: int = 32):
        self.building = building
        self.cell_size = cell_size
        
        # Position centrale du bâtiment en pixels
        self.center_x = (building.grid_x + building.width / 2) * cell_size
        self.center_y = (building.grid_y + building.height / 2) * cell_size
        
        # Stats de tir selon le type
        self._setup_stats()
        
        # État
        self.target: Optional[Tuple[float, float]] = None
        self.cooldown = 0.0
        self.projectiles: List[Projectile] = []
    
    def _setup_stats(self) -> None:
        """Configure les stats selon le type de bâtiment."""
        if self.building.building_type == BuildingType.TOWER:
            self.range = 150.0 + (self.building.level * 10)  # Portée augmente avec niveau
            self.damage = 15 + (self.building.level * 5)
            self.fire_rate = 1.0  # Tir par seconde
            self.splash_radius = 0.0
            self.projectile_speed = 500.0
        elif self.building.building_type == BuildingType.CANNON:
            self.range = 120.0 + (self.building.level * 8)
            self.damage = 25 + (self.building.level * 8)
            self.fire_rate = 0.5  # Plus lent
            self.splash_radius = 50.0  # Dégâts de zone
            self.projectile_speed = 350.0
        else:
            self.range = 0
            self.damage = 0
            self.fire_rate = 0
            self.splash_radius = 0
            self.projectile_speed = 0
    
    def can_fire(self) -> bool:
        """Vérifie si la défense peut tirer."""
        return self.cooldown <= 0 and self.building.active
    
    def find_target(self, enemies: List[Tuple[float, float, float]]) -> Optional[Tuple[float, float]]:
        """
        Trouve la cible la plus proche dans la portée.
        enemies: liste de (x, y, radius) pour chaque ennemi.
        """
        if not enemies:
            return None
        
        closest_dist = float('inf')
        closest_target = None
        
        for ex, ey, _ in enemies:
            dist = math.sqrt((ex - self.center_x) ** 2 + (ey - self.center_y) ** 2)
            if dist <= self.range and dist < closest_dist:
                closest_dist = dist
                closest_target = (ex, ey)
        
        return closest_target
    
    def fire(self, target: Tuple[float, float]) -> Projectile:
        """Tire un projectile vers la cible."""
        self.cooldown = 1.0 / self.fire_rate
        
        return Projectile(
            x=self.center_x,
            y=self.center_y,
            target_x=target[0],
            target_y=target[1],
            speed=self.projectile_speed,
            damage=self.damage,
            splash_radius=self.splash_radius
        )
    
    def update(self, dt: float, enemies: List[Tuple[float, float, float]]) -> List[Tuple[int, Tuple[float, float], float]]:
        """
        Met à jour la défense. Retourne une liste de dégâts infligés:
        [(damage, (x, y), splash_radius), ...]
        """
        if not self.building.active:
            return []
        
        damages = []
        
        # Cooldown
        if self.cooldown > 0:
            self.cooldown -= dt
        
        # Trouver et engager cible
        if self.can_fire():
            target = self.find_target(enemies)
            if target:
                proj = self.fire(target)
                self.projectiles.append(proj)
        
        # Mettre à jour les projectiles
        for proj in self.projectiles[:]:
            proj.update(dt)
            
            if not proj.active:
                # Projectile a atteint sa cible
                damages.append((proj.damage, (proj.target_x, proj.target_y), proj.splash_radius))
                self.projectiles.remove(proj)
        
        return damages
    
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int]) -> None:
        """Dessine la défense et ses projectiles."""
        # Dessiner la portée (debug)
        # screen_x = int(self.center_x - camera_offset[0])
        # screen_y = int(self.center_y - camera_offset[1])
        # pygame.draw.circle(surface, (50, 50, 50), (screen_x, screen_y), int(self.range), 1)
        
        # Dessiner les projectiles
        for proj in self.projectiles:
            proj.draw(surface, camera_offset)


class DefenseAI:
    """
    Gestionnaire de l'IA défensive de la base.
    Coordonne toutes les défenses pendant un raid.
    """
    
    def __init__(self, cell_size: int = 32):
        self.cell_size = cell_size
        self.defenses: List[DefenseBuilding] = []
        self.active = False
    
    def setup_from_base(self, buildings: List[Building]) -> None:
        """Configure les défenses à partir des bâtiments de la base."""
        self.defenses.clear()
        
        for building in buildings:
            if building.building_type in (BuildingType.TOWER, BuildingType.CANNON):
                if building.active:
                    self.defenses.append(DefenseBuilding(building, self.cell_size))
        
        print(f"Défenses actives: {len(self.defenses)}")
    
    def update(self, dt: float, enemies: List[Tuple[float, float, float]]) -> List[Tuple[int, Tuple[float, float], float]]:
        """
        Met à jour toutes les défenses.
        Retourne les dégâts infligés: [(damage, (x, y), splash_radius), ...]
        """
        if not self.active:
            return []
        
        all_damages = []
        for defense in self.defenses:
            damages = defense.update(dt, enemies)
            all_damages.extend(damages)
        
        return all_damages
    
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int]) -> None:
        """Dessine toutes les défenses et projectiles."""
        if not self.active:
            return
        
        for defense in self.defenses:
            defense.draw(surface, camera_offset)
    
    def start_defense(self, buildings: List[Building]) -> None:
        """Démarre le mode défense (raid en cours)."""
        self.setup_from_base(buildings)
        self.active = True
    
    def stop_defense(self) -> None:
        """Arrête le mode défense."""
        self.active = False
        self.defenses.clear()
