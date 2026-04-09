"""
État : Phase gestion de base (style Clash of Clans).
"""
import pygame
from typing import Optional

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.state import State
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT, COLOR_WHITE
from config.game_states import GameState
from game.base_manager import BaseManager, BuildingType, BUILDING_STATS
from game.economy import EconomyManager, ResourceType


class BaseState(State):
    """Phase de gestion de base."""
    
    def __init__(self, engine):
        super().__init__(engine)
        self.font: Optional[pygame.font.Font] = None
        self.font_small: Optional[pygame.font.Font] = None
        self.base_manager: Optional[BaseManager] = None
        self.economy: Optional[EconomyManager] = None
        
        # UI
        self.selected_building: Optional[BuildingType] = None
        self.show_building_menu = False
        
        # Camera pour la grille
        self.camera_x = 0
        self.camera_y = 0
    
    def enter(self) -> None:
        super().enter()
        self.font = pygame.font.SysFont("arial", 20)
        self.font_small = pygame.font.SysFont("arial", 16)
        self.base_manager = BaseManager()
        self.economy = EconomyManager()
        
        # Placer l'hôtel de ville gratuitement au centre
        self.base_manager.place_building(BuildingType.TOWN_HALL, 10, 10)
        
        print("BaseState: Mode gestion de base activé")
    
    def exit(self) -> None:
        print("BaseState: Sortie du mode base")
    
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.engine.change_state(GameState.MENU)
            elif event.key == pygame.K_TAB:
                # Retour à l'exploration
                self.engine.change_state(GameState.EXPLORATION)
            elif event.key == pygame.K_b:
                self.show_building_menu = not self.show_building_menu
            elif event.key == pygame.K_1:
                self.selected_building = BuildingType.GOLD_MINE
            elif event.key == pygame.K_2:
                self.selected_building = BuildingType.ENERGY_GENERATOR
            elif event.key == pygame.K_3:
                self.selected_building = BuildingType.COFFRE_FORT
            elif event.key == pygame.K_4:
                self.selected_building = BuildingType.TOWER
            elif event.key == pygame.K_5:
                self.selected_building = BuildingType.CANNON
            elif event.key == pygame.K_6:
                self.selected_building = BuildingType.WALL
            elif event.key == pygame.K_7:
                self.selected_building = BuildingType.TRAP
            elif event.key == pygame.K_8:
                self.selected_building = BuildingType.LABORATORY
            elif event.key == pygame.K_9:
                self.selected_building = BuildingType.BARRACKS
            elif event.key == pygame.K_u:
                # Améliorer le bâtiment sélectionné
                self._try_upgrade_selected()
        
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:  # Clic gauche
                self._handle_click(event.pos)
    
    def _handle_click(self, pos: Tuple[int, int]) -> None:
        """Gère un clic sur la grille."""
        if not self.base_manager:
            return
        
        # Convertir position écran en grille
        grid_x, grid_y = self.base_manager.grid.screen_to_grid(
            pos[0], pos[1], (self.camera_x, self.camera_y)
        )
        
        # Vérifier si clic sur bâtiment existant
        building = self.base_manager.grid.get_building_at(grid_x, grid_y)
        
        if building:
            # Sélectionner le bâtiment
            self.base_manager.grid.selected_cell = (grid_x, grid_y)
            self.selected_building = None  # Désélectionner le type à placer
            print(f"Bâtiment sélectionné: {building.stats.name} (Lv{building.level})")
        elif self.selected_building:
            # Vérifier les limitations de l'Hôtel de Ville
            if not self.base_manager.can_place_building_type(self.selected_building):
                print("Placement impossible: niveau d'Hôtel de Ville insuffisant")
                return
            
            # Placer un nouveau bâtiment
            success = self.base_manager.place_building(
                self.selected_building, grid_x, grid_y
            )
            if success:
                print(f"Bâtiment placé: {BUILDING_STATS[self.selected_building].name}")
            else:
                print("Placement impossible (ressources insuffisantes ou position occupée)")
    
    def _try_upgrade_selected(self) -> None:
        """Tente d'améliorer le bâtiment sélectionné."""
        if not self.base_manager or not self.base_manager.grid.selected_cell:
            return
        
        grid_x, grid_y = self.base_manager.grid.selected_cell
        building = self.base_manager.grid.get_building_at(grid_x, grid_y)
        
        if not building:
            return
        
        if building.try_upgrade(self.economy):
            print(f"{building.stats.name} amélioré au niveau {building.level}")
        else:
            gold_cost, energy_cost = building.get_upgrade_cost()
            print(f"Amélioration impossible. Coût: {gold_cost}★ {energy_cost}⚡")
    
    def update(self, dt: float) -> None:
        """Update de la base."""
        if self.base_manager:
            self.base_manager.update(dt)
        
        # Update hover
        if self.base_manager:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            grid_x, grid_y = self.base_manager.grid.screen_to_grid(
                mouse_x, mouse_y, (self.camera_x, self.camera_y)
            )
            self.base_manager.grid.hover_cell = (grid_x, grid_y)
    
    def draw(self, screen: pygame.Surface) -> None:
        """Dessine la base."""
        # Fond
        screen.fill((40, 50, 60))
        
        if not self.base_manager:
            return
        
        # Dessiner la grille et les bâtiments
        self.base_manager.grid.draw(screen, (self.camera_x, self.camera_y))
        
        # HUD
        self._draw_hud(screen)
        
        # Panneau d'info du bâtiment sélectionné
        self._draw_building_info_panel(screen)
        
        # Menu de construction
        if self.show_building_menu:
            self._draw_building_menu(screen)
    
    def _draw_hud(self, screen: pygame.Surface) -> None:
        """Dessine l'interface de la base."""
        # Fond semi-transparent en haut
        hud_bg = pygame.Surface((SCREEN_WIDTH, 80), pygame.SRCALPHA)
        hud_bg.fill((20, 20, 30, 200))
        screen.blit(hud_bg, (0, 0))
        
        # Titre
        title = self.font.render("MODE BASE - Gestion de la Citadelle", True, (255, 255, 255))
        screen.blit(title, (20, 10))
        
        # Ressources
        gold = self.economy.get_resource(ResourceType.GOLD)
        energy = self.economy.get_resource(ResourceType.ENERGY)
        
        gold_text = self.font.render(f"★ Or: {gold}", True, (255, 215, 0))
        screen.blit(gold_text, (20, 40))
        
        energy_text = self.font.render(f"⚡ Énergie: {energy}", True, (0, 200, 255))
        screen.blit(energy_text, (200, 40))
        
        # Production
        gold_rate, energy_rate = self.base_manager.get_production_info()
        prod_text = self.font_small.render(
            f"Production: +{gold_rate:.1f} or/sec | +{energy_rate:.1f} NRG/sec",
            True, (150, 150, 150)
        )
        screen.blit(prod_text, (20, 60))
        
        # Instructions
        instr = self.font_small.render(
            "TAB: Retour Exploration | B: Menu Bâtiments | Clic: Placer/Sélectionner | ESC: Menu",
            True, (200, 200, 200)
        )
        screen.blit(instr, (SCREEN_WIDTH // 2 - instr.get_width() // 2, SCREEN_HEIGHT - 30))
        
        # Bâtiment sélectionné
        if self.selected_building:
            stats = BUILDING_STATS[self.selected_building]
            sel_text = self.font.render(
                f"À placer: {stats.name} ({stats.cost_gold}★ {stats.cost_energy}⚡)",
                True, (0, 255, 100)
            )
            screen.blit(sel_text, (400, 40))
    
    def _draw_building_menu(self, screen: pygame.Surface) -> None:
        """Dessine le menu de sélection des bâtiments."""
        # Fond du menu
        menu_width = 320
        menu_height = 500
        menu_x = SCREEN_WIDTH // 2 - menu_width // 2
        menu_y = SCREEN_HEIGHT // 2 - menu_height // 2
        
        pygame.draw.rect(screen, (30, 30, 40), (menu_x, menu_y, menu_width, menu_height))
        pygame.draw.rect(screen, (100, 100, 100), (menu_x, menu_y, menu_width, menu_height), 2)
        
        # Titre
        title = self.font.render("MENU DE CONSTRUCTION", True, (255, 255, 255))
        screen.blit(title, (menu_x + 20, menu_y + 15))
        
        # Liste des bâtiments
        buildings = [
            (BuildingType.GOLD_MINE, "1", (255, 215, 0)),
            (BuildingType.ENERGY_GENERATOR, "2", (0, 200, 255)),
            (BuildingType.COFFRE_FORT, "3", (139, 90, 43)),
            (BuildingType.TOWER, "4", (150, 50, 50)),
            (BuildingType.CANNON, "5", (80, 80, 100)),
            (BuildingType.WALL, "6", (128, 128, 128)),
            (BuildingType.TRAP, "7", (60, 60, 80)),
            (BuildingType.LABORATORY, "8", (100, 50, 150)),
            (BuildingType.BARRACKS, "9", (100, 100, 150)),
        ]
        
        y = menu_y + 50
        for btype, key, color in buildings:
            stats = BUILDING_STATS[btype]
            
            # Highlight si sélectionné
            if self.selected_building == btype:
                pygame.draw.rect(screen, (50, 100, 50), (menu_x + 10, y - 5, menu_width - 20, 45))
            
            # Icône couleur
            pygame.draw.rect(screen, color, (menu_x + 20, y, 30, 30))
            
            # Nom et coût
            name_text = self.font.render(f"[{key}] {stats.name}", True, (255, 255, 255))
            screen.blit(name_text, (menu_x + 60, y))
            
            cost_text = self.font_small.render(
                f"★{stats.cost_gold} ⚡{stats.cost_energy} | {stats.width}x{stats.height}",
                True, (200, 200, 200)
            )
            screen.blit(cost_text, (menu_x + 60, y + 18))
            
            y += 50
        
        # Instructions fermeture
        close_text = self.font_small.render("Appuyez sur B pour fermer", True, (150, 150, 150))
        screen.blit(close_text, (menu_x + menu_width // 2 - close_text.get_width() // 2, menu_y + menu_height - 25))
    
    def _draw_building_info_panel(self, screen: pygame.Surface) -> None:
        """Dessine le panneau d'info du bâtiment sélectionné."""
        if not self.base_manager or not self.base_manager.grid.selected_cell:
            return
        
        grid_x, grid_y = self.base_manager.grid.selected_cell
        building = self.base_manager.grid.get_building_at(grid_x, grid_y)
        
        if not building:
            return
        
        # Panneau à droite
        panel_width = 200
        panel_height = 180
        panel_x = SCREEN_WIDTH - panel_width - 10
        panel_y = 90
        
        # Fond
        pygame.draw.rect(screen, (30, 30, 40), (panel_x, panel_y, panel_width, panel_height))
        pygame.draw.rect(screen, (100, 100, 100), (panel_x, panel_y, panel_width, panel_height), 2)
        
        # Nom du bâtiment
        name_text = self.font.render(building.stats.name, True, (255, 255, 255))
        screen.blit(name_text, (panel_x + 10, panel_y + 10))
        
        # Niveau
        level_text = self.font.render(f"Niveau {building.level}/{building.stats.max_level}", True, (200, 200, 100))
        screen.blit(level_text, (panel_x + 10, panel_y + 35))
        
        # Santé
        hp_text = self.font_small.render(f"PV: {building.health}/{building.max_health}", True, (100, 255, 100))
        screen.blit(hp_text, (panel_x + 10, panel_y + 60))
        
        # Barre de vie
        bar_width = panel_width - 20
        bar_height = 8
        hp_percent = building.health / building.max_health
        pygame.draw.rect(screen, (60, 0, 0), (panel_x + 10, panel_y + 80, bar_width, bar_height))
        pygame.draw.rect(screen, (0, 200, 0), (panel_x + 10, panel_y + 80, int(bar_width * hp_percent), bar_height))
        
        # Coût d'amélioration
        if building.level < building.stats.max_level:
            gold_cost, energy_cost = building.get_upgrade_cost()
            can_upgrade = building.can_upgrade(self.economy)
            color = (0, 255, 100) if can_upgrade else (255, 100, 100)
            
            upgrade_text = self.font_small.render(f"Amélioration:", True, (200, 200, 200))
            screen.blit(upgrade_text, (panel_x + 10, panel_y + 95))
            
            cost_text = self.font_small.render(f"★{gold_cost} ⚡{energy_cost}", True, color)
            screen.blit(cost_text, (panel_x + 10, panel_y + 115))
            
            # Touche U
            key_text = self.font_small.render("[U] Améliorer", True, color)
            screen.blit(key_text, (panel_x + 10, panel_y + 135))
        else:
            max_text = self.font_small.render("Niveau maximum atteint", True, (150, 150, 150))
            screen.blit(max_text, (panel_x + 10, panel_y + 95))
        
        # Description
        desc_text = self.font_small.render(building.stats.description[:25], True, (150, 150, 150))
        screen.blit(desc_text, (panel_x + 10, panel_y + panel_height - 25))
