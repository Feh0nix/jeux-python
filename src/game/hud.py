"""
HUD (Heads-Up Display) - Interface en jeu.
Affiche: vie, ressources, mini-map, infos compactes.
"""
import pygame
from typing import Tuple, Optional, List

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.economy import EconomyManager, ResourceType, format_resource_name
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT


class HUD:
    """
    Interface en jeu complète et moderne.
    """
    
    def __init__(self):
        self.font_small = pygame.font.SysFont("arial", 16)
        self.font_medium = pygame.font.SysFont("arial", 20)
        self.font_large = pygame.font.SysFont("arial", 24, bold=True)
        self.economy = EconomyManager()
        
        # Cache pour éviter de recréer les surfaces chaque frame
        self._cache = {}
        self._cache_frame = 0
        
        # Dimensions
        self.bar_width = 200
        self.bar_height = 20
        self.padding = 10
        
        # Coins du HUD
        self.top_left = (self.padding, self.padding)
        self.top_right = (SCREEN_WIDTH - self.padding, self.padding)
    
    def draw(self, surface: pygame.Surface, player, camera_offset: Tuple[int, int] = (0, 0), *, show_position: bool = True) -> None:
        """Dessine le HUD complet."""
        if not player:
            return
        
        # Zone principale (coin supérieur gauche) - Vie et Ressources
        self._draw_main_panel(surface, player)
        
        # Mini affichage position (coin supérieur droit)
        if show_position:
            self._draw_position_display(surface, player, camera_offset)
        
        # Capacités débloquées (coin inférieur gauche)
        self._draw_abilities(surface, player)
    
    def _draw_main_panel(self, surface: pygame.Surface, player) -> None:
        """Dessine le panneau principal avec vie et ressources."""
        x, y = self.top_left
        panel_width = 220
        
        # Fond semi-transparent
        panel_height = 110
        panel_surface = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
        panel_surface.fill((20, 20, 30, 180))
        surface.blit(panel_surface, (x, y))
        
        # Bordure
        pygame.draw.rect(surface, (60, 60, 80), (x, y, panel_width, panel_height), 2)
        
        # === BARRE DE VIE ===
        bar_x = x + 10
        bar_y = y + 10
        
        # Fond de la barre
        pygame.draw.rect(surface, (80, 0, 0), 
                        (bar_x, bar_y, self.bar_width, self.bar_height))
        
        # Vie actuelle avec dégradé de couleur
        if player.alive:
            hp_percent = player.hp / player.max_hp
            hp_width = int(self.bar_width * hp_percent)
            
            # Couleur selon le pourcentage
            if hp_percent > 0.6:
                color = (0, 200, 100)  # Vert
            elif hp_percent > 0.3:
                color = (255, 200, 0)  # Jaune
            else:
                color = (200, 50, 50)  # Rouge
            
            pygame.draw.rect(surface, color, (bar_x, bar_y, hp_width, self.bar_height))
            
            # Effet brillant
            pygame.draw.rect(surface, 
                           (min(255, color[0] + 50), min(255, color[1] + 50), min(255, color[2] + 50)),
                           (bar_x, bar_y, hp_width, self.bar_height // 2))
        
        # Bordure de la barre
        pygame.draw.rect(surface, (200, 200, 200), 
                        (bar_x, bar_y, self.bar_width, self.bar_height), 2)
        
        # Texte PV
        hp_text = f"{player.hp}/{player.max_hp}"
        text = self.font_medium.render(hp_text, True, (255, 255, 255))
        text_x = bar_x + (self.bar_width - text.get_width()) // 2
        surface.blit(text, (text_x, bar_y + 1))
        
        # === RESSOURCES ===
        gold = self.economy.get_resource(ResourceType.GOLD)
        energy = self.economy.get_resource(ResourceType.ENERGY)
        
        # Or avec icône
        resource_y = bar_y + self.bar_height + 12
        self._draw_resource(surface, bar_x, resource_y, "★", (255, 215, 0), gold, "Or")
        
        # Énergie avec icône
        resource_y += 22
        self._draw_resource(surface, bar_x, resource_y, "⚡", (0, 200, 255), energy, "NRG")
    
    def _draw_resource(self, surface: pygame.Surface, x: int, y: int, 
                      icon: str, color: Tuple[int, int, int], 
                      value: int, label: str) -> None:
        """Dessine une ligne de ressource avec icône."""
        # Icône
        icon_surface = self.font_medium.render(icon, True, color)
        surface.blit(icon_surface, (x, y))
        
        # Valeur
        value_text = f"{value}"
        value_surface = self.font_medium.render(value_text, True, (255, 255, 255))
        surface.blit(value_surface, (x + 25, y))
        
        # Label petit
        label_surface = self.font_small.render(label, True, (150, 150, 150))
        surface.blit(label_surface, (x + 25 + value_surface.get_width() + 5, y + 3))
    
    def _draw_position_display(self, surface: pygame.Surface, player, 
                               camera_offset: Tuple[int, int]) -> None:
        """
        Mini affichage position/météo du jeu.
        Coin supérieur droit.
        """
        panel_width = 150
        panel_height = 60
        x = self.top_right[0] - panel_width
        y = self.top_right[1]
        
        # Fond
        panel_surface = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
        panel_surface.fill((20, 20, 30, 180))
        surface.blit(panel_surface, (x, y))
        
        # Bordure
        pygame.draw.rect(surface, (60, 60, 80), (x, y, panel_width, panel_height), 2)
        
        # Position
        pos_text = f"X:{int(player.x)} Y:{int(player.y)}"
        pos_surface = self.font_medium.render(pos_text, True, (200, 200, 200))
        surface.blit(pos_surface, (x + 10, y + 8))
        
        # Zone actuelle
        zone_text = self._get_zone_name(player.x)
        zone_surface = self.font_small.render(zone_text, True, (150, 150, 150))
        surface.blit(zone_surface, (x + 10, y + 32))
        
        # Icône zone
        zone_icon = self._get_zone_icon(player.x)
        icon_surface = self.font_medium.render(zone_icon, True, (200, 200, 150))
        surface.blit(icon_surface, (x + panel_width - 35, y + 15))
    
    def _get_zone_name(self, x: float) -> str:
        """Retourne le nom de la zone selon la position X."""
        if x < 200:
            return "Zone: Spawn"
        elif x < 400:
            return "Zone: Mines"
        elif x < 600:
            return "Zone: Forêt"
        elif x < 800:
            return "Zone: Ruines"
        else:
            return "Zone: Profondeurs"
    
    def _get_zone_icon(self, x: float) -> str:
        """Retourne l'icône de la zone."""
        if x < 200:
            return "🏠"
        elif x < 400:
            return "⛏"
        elif x < 600:
            return "🌲"
        elif x < 800:
            return "🏛"
        else:
            return "🔥"
    
    def _draw_abilities(self, surface: pygame.Surface, player) -> None:
        """Affiche les capacités débloquées en bas à gauche."""
        abilities = []
        if player.can_double_jump:
            abilities.append(("⇈", "Double Saut"))
        if player.can_dash:
            abilities.append(("→", "Dash"))
        if player.can_wall_jump:
            abilities.append(("↗", "Wall Jump"))
        
        if not abilities:
            return
        
        x = self.padding
        y = SCREEN_HEIGHT - 40
        
        for i, (icon, name) in enumerate(abilities):
            # Petite pastille
            circle_x = x + i * 35
            pygame.draw.circle(surface, (0, 150, 200), (circle_x + 12, y + 12), 12)
            
            # Icône
            icon_surface = self.font_small.render(icon, True, (255, 255, 255))
            surface.blit(icon_surface, (circle_x + 8, y + 6))
        
        # Tooltip si hover (simplifié)
        # Affichage du nom de la dernière capacité
        if abilities:
            tooltip = self.font_small.render(abilities[-1][1], True, (200, 200, 200))
            surface.blit(tooltip, (x, y + 28))
    
    def draw_game_over(self, surface: pygame.Surface) -> None:
        """Affiche l'écran de game over."""
        # Fond semi-transparent
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        surface.blit(overlay, (0, 0))
        
        # Texte principal
        text = self.font_large.render("GAME OVER", True, (255, 50, 50))
        x = (SCREEN_WIDTH - text.get_width()) // 2
        y = SCREEN_HEIGHT // 2 - 40
        surface.blit(text, (x, y))
        
        # Instructions
        sub = self.font_medium.render("Appuyez sur R pour recommencer", True, (200, 200, 200))
        x = (SCREEN_WIDTH - sub.get_width()) // 2
        surface.blit(sub, (x, y + 40))
    
    def draw_instructions(self, surface: pygame.Surface) -> None:
        """Affiche les instructions en bas."""
        lines = [
            "←→/QD: Déplacer | Espace: Sauter | C/J: Attaquer",
            "Échap / P: Pause | R: Reset"
        ]
        
        y = SCREEN_HEIGHT - 70
        for line in lines:
            text = self.font_small.render(line, True, (150, 150, 150))
            x = (SCREEN_WIDTH - text.get_width()) // 2
            surface.blit(text, (x, y))
            y += 18
