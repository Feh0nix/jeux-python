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
from entities.ability_crystal import AbilityCrystal
from entities.boss import Boss
from world.tilemap import Tilemap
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
        
        # Créer le monde avec le système de tilesets du dossier map
        self.tilemap = Tilemap(100, 50)  # 100x50 tuiles de 32x32px
        
        # Charger le générateur et créer le niveau avec les vraies tuiles
        self.map_generator = get_map_generator()
        self.map_generator.load()
        self.map_generator.generate_level(self.tilemap, width=100, height=50)
        
        # Créer le joueur - position de départ cohérente
        start_x = 150
        start_y = 500  # Sur le sol
        self.player = Player(start_x, start_y)
        self.player.tilemap = self.tilemap  # Lier pour collisions
        
        # Créer la caméra
        map_w = self.tilemap.get_pixel_width()
        map_h = self.tilemap.get_pixel_height()
        self.camera = Camera(map_w, map_h)
        self.camera.set_target(start_x, start_y)
        
        # Créer des ennemis de test
        self.enemies = []
        enemy_positions = [
            (400, 400),
            (800, 350),
            (1200, 400),
            (1600, 300),
        ]
        
        for ex, ey in enemy_positions:
            enemy = Enemy(ex, ey)
            enemy.tilemap = self.tilemap
            enemy.set_target(self.player)
            self.enemies.append(enemy)
        
        # Créer un boss à droite de la map
        self.boss = Boss(2000, 400, boss_type="golem")
        self.boss.tilemap = self.tilemap
        self.boss.set_target(self.player)
        
        # Créer des cristaux d'abilités
        self.crystals = []
        self.visual_feedback = VisualFeedback()
        crystal_data = [
            (400, 200, "double_jump"),  # Accessible après une plateforme
            (600, 300, "dash"),         # Au sol
            (800, 150, "wall_jump"),    # En hauteur, nécessite sauts
        ]
        
        for cx, cy, ability in crystal_data:
            crystal = AbilityCrystal(cx, cy, ability)
            self.crystals.append(crystal)
        self.economy = EconomyManager()
        self.hud = HUD()
        self.zone_manager = ZoneManager()
        print(f"ExplorationState: {len(self.enemies)} ennemis, {len(self.crystals)} cristaux, map générée avec tilesets")
    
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
            if event.key == pygame.K_ESCAPE:
                self.engine.change_state(GameState.MENU)
            elif event.key == pygame.K_p:
                self.engine.push_state(GameState.PAUSE)
            elif event.key == pygame.K_r:
                # Reset position et revive si mort
                if self.player:
                    self.player.set_position(100, 300)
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
                
                # Collision ennemi-joueur = dégâts
                if self.player.alive and self.player.rect.colliderect(enemy.rect):
                    self.player.take_damage(enemy.damage)
                
                # Vérifier si attaque joueur touche l'ennemi
                if self.player.attacking:
                    attack_rect = self.player.get_attack_hitbox()
                    if attack_rect.colliderect(enemy.rect):
                        enemy.take_damage(self.player.attack_damage)
                        print(f"Ennemi touché! PV restants: {enemy.hp}")
        
        # Update boss
        if self.boss.active:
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
        
        # Dessiner cristaux
        for crystal in self.crystals:
            if crystal.active:
                crystal.draw(screen, offset)
        
        # Dessiner ennemis
        for enemy in self.enemies:
            if enemy.active:
                enemy.draw(screen, offset)
        
        # Dessiner boss (derrière le joueur mais visible)
        if self.boss.active:
            self.boss.draw(screen, offset)
        
        # Dessiner joueur
        if self.player:
            self.player.draw(screen, offset)
        
        # Dessiner effets visuels (particules, damage numbers, flash)
        self.visual_feedback.draw(screen, base_offset)
        
        # HUD avec le nouveau système
        self.hud.draw(screen, self.player, base_offset)
        
        # Game over overlay
        if not self.player.alive:
            self.hud.draw_game_over(screen)
        else:
            self.hud.draw_instructions(screen)
    
    def _draw_hud(self, screen: pygame.Surface) -> None:
        """Dessine l'interface en jeu (legacy, maintenant dans HUD)."""
        pass
    
    def _handle_player_death(self) -> None:
        """Gère la mort du joueur."""
        # La caméra reste fixe sur la position de mort
        print("Le joueur est mort!")
