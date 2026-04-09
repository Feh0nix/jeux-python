"""
Zone Manager - Gestion des zones et transitions.
Sauvegarde/restauration des positions entre zones.
"""

import pygame
from typing import Dict, Tuple, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum, auto
import json
import os

import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class ZoneType(Enum):
    """Types de zones du jeu."""

    SPAWN = "spawn"
    MINES = "mines"
    FOREST = "forest"
    RUINS = "ruins"
    DEPTHS = "depths"
    BOSS_ARENA = "boss_arena"


@dataclass
class Zone:
    """Définition d'une zone."""

    id: ZoneType
    name: str
    bounds: Tuple[int, int, int, int]  # x_min, x_max, y_min, y_max (en pixels)
    spawn_point: Tuple[int, int]  # Position de spawn par défaut
    color: Tuple[int, int, int] = (100, 100, 100)  # Couleur de fond
    difficulty: int = 1

    def contains(self, x: float, y: float) -> bool:
        """Vérifie si une position est dans la zone."""
        x_min, x_max, y_min, y_max = self.bounds
        return x_min <= x <= x_max and y_min <= y <= y_max


@dataclass
class Portal:
    """Portail de transition entre zones."""

    from_zone: ZoneType
    to_zone: ZoneType
    position: Tuple[int, int]  # Position du portail
    size: Tuple[int, int] = (32, 64)  # Taille de la zone de trigger
    cooldown: float = 1.0  # Cooldown entre téléportations

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            self.position[0], self.position[1], self.size[0], self.size[1]
        )

    def check_collision(self, player_rect: pygame.Rect) -> bool:
        return self.get_rect().colliderect(player_rect)


class ZoneManager:
    """
    Gestionnaire de zones singleton.
    Gère les transitions, sauvegardes de position, et état des zones.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        """Initialisation."""
        self.zones: Dict[ZoneType, Zone] = {}
        self.portals: Dict[Tuple[ZoneType, ZoneType], Portal] = {}
        self.current_zone: Optional[ZoneType] = None

        # Sauvegardes de position par zone
        self.saved_positions: Dict[ZoneType, Tuple[float, float]] = {}

        # Callbacks pour les transitions
        self.on_zone_enter: Optional[Callable[[ZoneType], None]] = None
        self.on_zone_exit: Optional[Callable[[ZoneType], None]] = None

        # Timer pour éviter spam de transitions
        self.transition_cooldown = 0.0
        self.last_portal_used: Optional[Portal] = None

        # Initialiser les zones par défaut
        self._init_default_zones()

    def _init_default_zones(self):
        """Crée les zones par défaut du jeu."""
        self.zones = {
            ZoneType.SPAWN: Zone(
                ZoneType.SPAWN,
                "Zone de Spawn",
                (0, 400, 0, 600),
                (100, 300),
                (50, 80, 120),
                1,
            ),
            ZoneType.MINES: Zone(
                ZoneType.MINES,
                "Mines de Cristal",
                (400, 800, 0, 600),
                (500, 300),
                (80, 60, 40),
                2,
            ),
            ZoneType.FOREST: Zone(
                ZoneType.FOREST,
                "Forêt Mécanique",
                (800, 1200, 0, 600),
                (900, 300),
                (40, 100, 60),
                3,
            ),
            ZoneType.RUINS: Zone(
                ZoneType.RUINS,
                "Ruines Anciennes",
                (1200, 1600, 0, 600),
                (1300, 300),
                (100, 80, 60),
                4,
            ),
            ZoneType.DEPTHS: Zone(
                ZoneType.DEPTHS,
                "Profondeurs",
                (1600, 2000, 0, 600),
                (1700, 300),
                (20, 20, 40),
                5,
            ),
            ZoneType.BOSS_ARENA: Zone(
                ZoneType.BOSS_ARENA,
                "Arène du Boss",
                (2000, 2400, 0, 600),
                (2100, 300),
                (150, 50, 50),
                10,
            ),
        }

        # Créer les portails entre zones adjacentes
        self._create_portals()

    def _create_portals(self):
        """Crée les portails entre zones."""
        portal_data = [
            # (from, to, position)
            (ZoneType.SPAWN, ZoneType.MINES, (380, 280)),
            (ZoneType.MINES, ZoneType.FOREST, (780, 280)),
            (ZoneType.FOREST, ZoneType.RUINS, (1180, 280)),
            (ZoneType.RUINS, ZoneType.DEPTHS, (1580, 280)),
            (ZoneType.DEPTHS, ZoneType.BOSS_ARENA, (1980, 280)),
        ]

        for from_zone, to_zone, pos in portal_data:
            portal = Portal(from_zone, to_zone, pos)
            self.portals[(from_zone, to_zone)] = portal
            # Portail retour
            back_pos = (pos[0] + 40, pos[1])
            self.portals[(to_zone, from_zone)] = Portal(to_zone, from_zone, back_pos)

    def get_current_zone(self) -> Optional[Zone]:
        """Retourne la zone actuelle."""
        if self.current_zone:
            return self.zones.get(self.current_zone)
        return None

    def get_zone_at(self, x: float, y: float) -> Optional[Zone]:
        """Trouve la zone contenant une position."""
        for zone in self.zones.values():
            if zone.contains(x, y):
                return zone
        return None

    def update(
        self, dt: float, player_x: float, player_y: float, player_rect: pygame.Rect
    ) -> Optional[ZoneType]:
        """
        Update le zone manager.
        Vérifie les changements de zone et retourne la nouvelle zone si changement.
        """
        if self.transition_cooldown > 0:
            self.transition_cooldown -= dt

        # Vérifier si joueur dans une nouvelle zone
        zone = self.get_zone_at(player_x, player_y)
        if zone and zone.id != self.current_zone:
            # Sauvegarder position dans l'ancienne zone
            if self.current_zone:
                self.saved_positions[self.current_zone] = (player_x, player_y)

            # Changer de zone
            old_zone = self.current_zone
            self.current_zone = zone.id

            # Callbacks
            if self.on_zone_exit and old_zone:
                self.on_zone_exit(old_zone)
            if self.on_zone_enter:
                self.on_zone_enter(self.current_zone)

            print(f"Zone changee: {old_zone} -> {self.current_zone}")
            return self.current_zone

        # Vérifier collision avec portails
        if self.transition_cooldown <= 0:
            for portal in self.portals.values():
                if portal.check_collision(player_rect):
                    if portal.from_zone == self.current_zone:
                        # Téléportation!
                        self._trigger_transition(portal)
                        return portal.to_zone

        return None

    def _trigger_transition(self, portal: Portal) -> None:
        """Déclenche une transition via portail."""
        self.transition_cooldown = portal.cooldown
        self.last_portal_used = portal

        # Sauvegarder position actuelle
        if self.current_zone:
            # On ne sauvegarde pas exactement car on va être téléporté
            pass

        print(f"Portail active: {portal.from_zone} -> {portal.to_zone}")

    def get_spawn_position(self, zone_id: Optional[ZoneType] = None) -> Tuple[int, int]:
        """
        Retourne la position de spawn pour une zone.
        Si position sauvegardée existe, la retourne, sinon spawn par défaut.
        """
        target_zone = zone_id or self.current_zone
        if not target_zone:
            return (100, 300)

        # Vérifier si position sauvegardée
        if target_zone in self.saved_positions:
            x, y = self.saved_positions[target_zone]
            # Retourner près du point d'entrée, pas exactement la sortie
            return (int(x - 50), int(y))

        # Sinon spawn par défaut
        zone = self.zones.get(target_zone)
        if zone:
            return zone.spawn_point

        return (100, 300)

    def save_position(self, zone_id: ZoneType, x: float, y: float) -> None:
        """Sauvegarde manuellement une position."""
        self.saved_positions[zone_id] = (x, y)

    def get_zone_name(self, zone_id: Optional[ZoneType] = None) -> str:
        """Retourne le nom affichable d'une zone."""
        target = zone_id or self.current_zone
        if target and target in self.zones:
            return self.zones[target].name
        return "Inconnu"

    def get_zone_info(self) -> str:
        """Retourne une info textuelle sur la zone actuelle."""
        zone = self.get_current_zone()
        if not zone:
            return "Zone: Inconnue"

        return f"{zone.name} (Difficulté: {zone.difficulty})"

    def reset(self) -> None:
        """Réinitialise toutes les sauvegardes."""
        self.saved_positions.clear()
        self.current_zone = None
        self.transition_cooldown = 0.0

    def save_to_file(self, filepath: str) -> None:
        """Sauvegarde les positions dans un fichier JSON."""
        data = {
            "saved_positions": {
                zone.value: {"x": x, "y": y}
                for zone, (x, y) in self.saved_positions.items()
            },
            "current_zone": self.current_zone.value if self.current_zone else None,
        }
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)

    def load_from_file(self, filepath: str) -> bool:
        """Charge les positions depuis un fichier JSON."""
        if not os.path.exists(filepath):
            return False

        try:
            with open(filepath, "r") as f:
                data = json.load(f)

            # Restaurer positions
            self.saved_positions = {
                ZoneType(zone_id): (pos["x"], pos["y"])
                for zone_id, pos in data.get("saved_positions", {}).items()
            }

            # Restaurer zone courante
            current = data.get("current_zone")
            if current:
                self.current_zone = ZoneType(current)

            return True
        except Exception as e:
            print(f"Erreur chargement zones: {e}")
            return False


# Fonctions utilitaires
def get_zone_manager() -> ZoneManager:
    """Retourne l'instance singleton du ZoneManager."""
    return ZoneManager()
