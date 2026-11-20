"""
État : Phase exploration Metroidvania.
Intègre: player, tilemap, camera, entités.
"""
import pygame
from typing import Optional

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.state import State
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT, COLOR_GRAY, COLOR_WHITE
from config.game_states import GameState
from game.event_manager import EventManager, EventType
from game.visual_feedback import VisualFeedback
from game.economy import EconomyManager
from game.hud import HUD
from entities.player import Player
from entities.enemies import Enemy
from entities.creatures import Creature
from entities.ability_crystal import AbilityCrystal
from entities.boss import Boss
from world.tilemap import Tilemap
from world.levels import LEVELS
from world.camera import Camera
from world.zone_manager import ZoneManager, ZoneType
from world.tileset_loader import MapGenerator, get_map_generator


class ExplorationState(State):
    """Phase de jeu Metroidvania."""
    
    def __init__(self, engine):
        super().__init__(engine)
        self.font: Optional[pygame.font.Font] = None
        self.event_manager = EventManager()
        # Références aux systèmes (initialisés dans enter)
        self.tilemap = None
        self.player = None
        self.camera = None
        self.map_generator: Optional[MapGenerator] = None
        self.entities = []
        self.shake_offset = (0, 0)  # Screen shake offset
    
    def enter(self) -> None:
        super().enter()
        self.font = pygame.font.SysFont("arial", 20)
        
        self.player = Player(0, 0)
        self.economy = EconomyManager()
        self.hud = HUD()
        self._load_level(0)

    def _load_level(self, index: int) -> None:
        self.level_index = index
        self.level = LEVELS[index]
        self.tilemap = Tilemap(self.level.width, 50)
        self.map_generator = get_map_generator(self.level.theme)
        self.map_generator.generate_level(self.tilemap, self.level.width, self.tilemap.height, self.level)

        ground_top = self.map_generator.GROUND_ROW * self.tilemap.TILE_SIZE
        self.spawn_position = (150, ground_top - self.player.rect.height // 2)
        self.player.set_position(*self.spawn_position)
        self.player.vx = self.player.vy = 0
        self.player.dashing = self.player.attacking = False
        self.player.jump_count = 0
        self.player.visible = True
        self.player.on_ground = True
        self.player.tilemap = self.tilemap
        self.shake_offset = (0, 0)

        # Créer la caméra
        map_w = self.tilemap.get_pixel_width()
        map_h = self.tilemap.get_pixel_height()
        self.camera = Camera(map_w, map_h)
        self.camera.set_target(*self.spawn_position)
        self.camera.x, self.camera.y = self.spawn_position
        self.camera.update(0)
        
        tile_size = self.tilemap.TILE_SIZE
        self.enemies = []
        for column, kind in self.level.enemies:
            x = (column + 0.5) * tile_size
            if index >= 3:
                x = self._find_encounter_center(x, ground_top)
            if kind == "skeleton":
                enemy = Enemy(x, ground_top)
            else:
                enemy = Creature(x, ground_top - (124 if kind in ("bat", "wisp") else 0), kind)
            if kind not in ("bat", "wisp"):
                enemy.set_position(x, ground_top - enemy.rect.height // 2)
            enemy.patrol_start = enemy.x - 56
            enemy.patrol_end = enemy.x + 56
            if index >= 2:
                enemy.solid_platforms = True
                radius = 24 if index >= 3 else 48
                enemy.encounter_limits = (x - radius, x + radius)
                enemy.patrol_start, enemy.patrol_end = x - radius, x + radius
            enemy.tilemap = self.tilemap
            enemy.set_target(self.player)
            self.enemies.append(enemy)

        self.boss = None
        if self.level.boss_column is not None:
            self.boss = Boss((self.level.boss_column + 0.5) * tile_size, ground_top, boss_type=self.level.boss_kind)
            self.boss.set_position(self.boss.x, ground_top - self.boss.rect.height // 2)
            self.boss.tilemap = self.tilemap
            self.boss.set_target(self.player)

        self.crystals = []
        self.visual_feedback = VisualFeedback()
        for column, ability in self.level.crystals:
            crystal = AbilityCrystal((column + 0.5) * tile_size, ground_top - 20, ability)
            self.crystals.append(crystal)
        self.zone_manager = ZoneManager()
        print(f"ExplorationState: {len(self.enemies)} ennemis, {len(self.crystals)} cristaux, map générée avec tilesets")
    
    def _find_encounter_center(self, preferred_x: float, ground_top: int) -> int:
        """Trouve une zone libre pour le corps et les images d'attaque du sbire."""
        size = self.tilemap.TILE_SIZE
        limit = (self.level.boss_column - 4 if self.level.boss_column is not None
                 else self.level.width - 4)
        centers = (column * size + size // 2 for column in range(6, limit))
        for x in sorted(centers, key=lambda center: abs(center - preferred_x)):
            if any(abs(enemy.x - x) < 96 for enemy in self.enemies):
                continue
            space = pygame.Rect(x - 76, ground_top - 185, 152, 185)
            if any(tile.solid and space.colliderect(tile.rect)
                   for tile in self.tilemap.get_tiles_near(space)):
                continue
            floor = self.tilemap.get_tiles_near(pygame.Rect(space.left, ground_top, space.width, 1))
            support = {tile.x for tile in floor if tile.solid and tile.rect.top == ground_top}
            if all(column in support for column in range(space.left // size, (space.right - 1) // size + 1)):
                return x
        raise ValueError(f"Aucun emplacement libre pour un sbire dans {self.level.name}")

    def exit(self) -> None:
        """Sauvegarde l'état de l'exploration."""
        print("ExplorationState: Sauvegarde monde")
    
    def pause(self) -> None:
        """Pause de l'exploration (menu pause)."""
        pass
    
    def resume(self) -> None:
        """Reprise de l'exploration."""
        pass
    
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_p):
                self.engine.push_state(GameState.PAUSE)
            elif event.key == pygame.K_r:
                # Reset position et revive si mort
                if self.player:
                    self.player.set_position(*self.spawn_position)
                    self.player.vx = 0
                    self.player.vy = 0
                    if not self.player.alive:
                        self.player.alive = True
                        self.player.active = True
                        self.player.visible = True
                        self.player.hp = self.player.max_hp
                        self.player.invincible = True
                        self.player.invincible_timer = 1.0
            elif event.key == pygame.K_b:
                # Aller en mode Base
                self.engine.change_state(GameState.BASE)
    
    def update(self, dt: float) -> None:
        """Mise à jour du gameplay."""
        if not self.player or not self.tilemap or not self.camera:
            return
        
        # Vérifier mort joueur
        if not self.player.alive:
            self._handle_player_death()
            return
        
        # Update feedback visuel (screen shake)
        self.shake_offset = self.visual_feedback.update(dt)
        
        keys = pygame.key.get_pressed()
        self.player.handle_input(keys)
        
        # Update joueur
        self.player.update(dt)
        
        # Update caméra (suit le joueur)
        self.camera.set_target(self.player.x, self.player.y)
        self.camera.update(dt)
        
        # Update ennemis, dégâts au joueur, et attaques
        for enemy in self.enemies:
            if enemy.active:
                enemy.update(dt)
                
                # Vérifier si attaque joueur touche l'ennemi
                if self.player.attacking:
                    attack_rect = self.player.get_attack_hitbox()
                    if attack_rect.colliderect(enemy.rect):
                        enemy.take_damage(self.player.attack_damage)
                        print(f"Ennemi touché! PV restants: {enemy.hp}")
        
        # Update boss
        if self.boss and self.boss.active:
            self.boss.update(dt)
            if self.player.alive:
                # Collision boss-joueur
                if self.player.rect.colliderect(self.boss.rect):
                    self.player.take_damage(self.boss.damage)
                
                # Attaque joueur sur boss
                if self.player.attacking:
                    attack_rect = self.player.get_attack_hitbox()
                    if attack_rect.colliderect(self.boss.rect):
                        self.boss.take_damage(self.player.attack_damage)
                        print(f"BOSS touché! Phase: {self.boss.phase.name}, PV: {self.boss.hp}")
        
        # Update cristaux et vérifier collecte
        for crystal in self.crystals:
            crystal.update(dt)
            if crystal.check_collision(self.player.rect):
                crystal.collect(self.player)
        
        exit_x = (self.level.width - 3) * self.tilemap.TILE_SIZE
        boss_defeated = self.boss is None or self.boss.hp <= 0
        if self.player.alive and boss_defeated and self.player.x >= exit_x and self.level_index + 1 < len(LEVELS):
            self._load_level(self.level_index + 1)
            return

        # Update zone manager (changements de zone et portails)
        new_zone = self.zone_manager.update(dt, self.player.x, self.player.y, self.player.rect)
        if new_zone:
            print(f"Entrée dans: {self.zone_manager.get_zone_name()}")
        
        # Sauvegarder position courante
        if self.zone_manager.current_zone:
            self.zone_manager.save_position(
                self.zone_manager.current_zone, 
                self.player.x, 
                self.player.y
            )
    
    def draw(self, screen: pygame.Surface) -> None:
        """Rendu du monde avec effets visuels."""
        if not self.camera or not self.tilemap:
            return
        
        # Offset caméra + screen shake
        base_offset = self.camera.get_offset()
        offset = (base_offset[0] + self.shake_offset[0], base_offset[1] + self.shake_offset[1])
        
        # 1. Dessiner les couches de fond (parallax)
        if self.map_generator:
            self.map_generator.draw_background(screen, base_offset[0], base_offset[1])
        else:
            # Fond de secours
            screen.fill((20, 20, 40))
        
        # 2. Dessiner tilemap avec le tileset loader pour les images
        self.tilemap.draw(screen, offset, self.map_generator)
        
        boss_names = {"golem": "Golem", "moth": "Phalène de givre", "sentinel": "Sentinelle des braises"}
        if self.boss and self.boss.hp > 0:
            exit_label = boss_names[self.boss.boss_type] + " • Passage verrouillé"
        elif self.level_index + 1 < len(LEVELS):
            exit_label = "Zone suivante  >"
        else:
            exit_label = "Campagne terminée"
            banner = self.font.render(exit_label, True, COLOR_WHITE)
            panel = banner.get_rect(center=(screen.get_width() // 2, 90)).inflate(36, 20)
            pygame.draw.rect(screen, (38, 29, 36), panel, border_radius=6)
            screen.blit(banner, banner.get_rect(center=panel.center))
        sign_column = self.level.width - (8 if self.boss is None else 19)
        signs = [(5, self.level.name), (sign_column, exit_label)]
        if self.boss and self.boss.hp <= 0 and self.level_index + 1 < len(LEVELS):
            signs.append((self.level.width - 7, "Sortie  >"))
        for column, label in signs:
            sign = self.font.render(label, True, COLOR_WHITE)
            pos = self.camera.world_to_screen(column * self.tilemap.TILE_SIZE,
                                              self.map_generator.GROUND_ROW * self.tilemap.TILE_SIZE - 84)
            panel = sign.get_rect(topleft=pos).inflate(16, 8)
            pygame.draw.rect(screen, (38, 29, 36), panel, border_radius=4)
            screen.blit(sign, pos)

        # Dessiner cristaux
        for crystal in self.crystals:
            if crystal.active:
                crystal.draw(screen, offset)
        
        # Dessiner ennemis
        for enemy in self.enemies:
            if enemy.active:
                enemy.draw(screen, offset)
                if self.level_index >= 2 and isinstance(enemy, Creature):
                    marker = (enemy.rect.centerx - offset[0], enemy.rect.top - offset[1] - 13)
                    pygame.draw.circle(screen, (22, 18, 28), marker, 6)
                    pygame.draw.circle(screen, (255, 207, 117), marker, 3)
        
        # Dessiner boss (derrière le joueur mais visible)
        if self.boss and self.boss.active:
            self.boss.draw(screen, offset)
        
        # Dessiner joueur
        if self.player:
            self.player.draw(screen, offset)
        
        # Dessiner effets visuels (particules, damage numbers, flash)
        self.visual_feedback.draw(screen, base_offset)
        
        # HUD avec le nouveau système
        self.hud.draw(screen, self.player, base_offset, show_position=False)
        
        # Game over overlay
        if not self.player.alive:
            self.hud.draw_game_over(screen)
        else:
            self.hud.draw_instructions(screen)
            title = self.font.render(
                f"{self.level_index + 1}/{len(LEVELS)}   {self.level.name}", True, COLOR_WHITE
            )
            screen.blit(title, (screen.get_width() - title.get_width() - 18, 18))
    
    def _draw_hud(self, screen: pygame.Surface) -> None:
        """Dessine l'interface en jeu (legacy, maintenant dans HUD)."""
        pass
    
    def _handle_player_death(self) -> None:
        """Gère la mort du joueur."""
        # La caméra reste fixe sur la position de mort
        print("Le joueur est mort!")
