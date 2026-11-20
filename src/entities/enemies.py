"""
Système d'ennemis avec comportements basiques.
"""
import pygame
import math
from typing import Tuple, Optional, List
from enum import Enum, auto

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from entities.entity import Entity
from game.event_manager import EventManager, EventType
from game.visual_feedback import VisualFeedback, show_damage, show_enemy_death, shake_screen
from game.economy import EconomyManager, ResourceType, get_drops_for_enemy
from entities.animated_enemy import AnimatedSkeleton, EnemyAnimation


class EnemyState(Enum):
    """États de comportement d'un ennemi."""
    IDLE = auto()       # Immobile
    PATROL = auto()     # Patrouille entre deux points
    CHASE = auto()      # Poursuit le joueur
    ATTACK = auto()     # Attaque le joueur
    HURT = auto()       # Subit des dégâts
    DEAD = auto()       # Mort


class Enemy(Entity):
    """
    Ennemi de base avec IA state machine.
    Comportement: patrouille → détecte joueur → poursuite → attaque
    """
    
    def __init__(self, x: float, y: float, enemy_type: str = "grunt"):
        super().__init__(x, y, width=24, height=32)
        
        self.enemy_type = enemy_type
        
        # Stats
        self.max_hp = 50
        self.hp = self.max_hp
        self.damage = 10
        self.speed = 80.0  # px/s (plus lent que le joueur)
        
        # IA
        self.state = EnemyState.PATROL
        self.state_timer = 0.0
        
        # Patrouille
        self.patrol_start = x - 100
        self.patrol_end = x + 100
        self.patrol_direction = 1  # 1 = droite, -1 = gauche
        
        self.chase_retry = 0.0
        self.encounter_limits = None
        # Détection
        self.vision_range = 200  # pixels
        self.attack_range = 40   # pixels
        self.target: Optional['Player'] = None  # Référence au joueur
        
        # Attaque
        self.attack_cooldown = 0.0
        self.attack_cooldown_max = 1.0
        self.attack_windup = 0.55
        self.attack_duration = 1.5
        self.attack_elapsed = 0.0
        
        # Visual
        self.color = (255, 100, 100)  # Rouge clair (fallback)
        self.facing_right = True
        
        # Sprite animé
        self.sprite = AnimatedSkeleton(is_boss=False, scale=2.0)
        self.sprite.load()
        self.sprite_offset_y = -10
        
        # Events
        self.event_manager = EventManager()
        
        # Debug sprite (fallback si pas de sprite)
        self.image = pygame.Surface((self.width, self.height))
        self.image.fill(self.color)
    
    def _update_animation(self, dt: float) -> None:
        """Met à jour l'animation du sprite skeleton."""
        is_attacking = self.state == EnemyState.ATTACK
        is_hurt = self.state == EnemyState.HURT
        is_dead = self.state == EnemyState.DEAD
        
        self.sprite.update(
            dt=dt,
            velocity_x=self.vx,
            is_attacking=is_attacking,
            is_hurt=is_hurt,
            is_dead=is_dead
        )
        self.sprite.set_facing(self.facing_right)
    
    def set_target(self, player: 'Player') -> None:
        """Définit la cible (joueur) à poursuivre."""
        self.target = player
    
    def update(self, dt: float) -> None:
        """Mise à jour de l'ennemi (IA)."""
        if not self.active or self.state == EnemyState.DEAD:
            return
        
        # Update cooldowns
        if self.attack_cooldown > 0:
            self.attack_cooldown -= dt
        
        self.chase_retry = max(0, self.chase_retry - dt)

        # Machine à états
        self._update_state(dt)
        
        # Physique
        super().update(dt)
        
        # Mettre à jour l'animation
        self._update_animation(dt)
        
        # Vérifier mort
        if self.hp <= 0:
            self.die()
    
    def _update_state(self, dt: float) -> None:
        """Met à jour le comportement selon l'état."""
        if not self.target:
            return
        
        if self.state == EnemyState.HURT:
            self.vx = 0
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.color = self._original_color
                self.image.fill(self.color)
                self.state = EnemyState.PATROL
            return

        if self.state == EnemyState.ATTACK:
            self._do_attack(dt)
            return

        distance = self._distance_to_target()
        if distance <= self.attack_range and self.attack_cooldown <= 0 and self._clear_strike():
            self.state = EnemyState.ATTACK
            self.attack_elapsed = 0
            self.facing_right = self.target.x >= self.x
            self.vx = 0
            if not self.gravity:
                self.vy = 0
        elif distance <= self.vision_range and self.chase_retry == 0:
            self.state = EnemyState.CHASE
            self._do_chase(dt)
        else:
            self.state = EnemyState.PATROL
            self._do_patrol(dt)

    def _safe_direction(self, direction: int) -> bool:
        if self.encounter_limits:
            left, right = self.encounter_limits
            if (direction < 0 and self.x <= left) or (direction > 0 and self.x >= right):
                return False
        if not self.tilemap:
            return True
        ahead = self.rect.move(direction * 4, 0)
        if any(tile.solid and (self.solid_platforms or not tile.one_way) and ahead.colliderect(tile.rect)
               for tile in self.tilemap.get_tiles_near(ahead)):
            return False
        if not self.on_ground or not self.gravity:
            return True
        foot = pygame.Rect(ahead.right - 1 if direction > 0 else ahead.left,
                           ahead.bottom, 1, 2)
        return any(tile.solid and foot.colliderect(tile.rect)
                   for tile in self.tilemap.get_tiles_near(foot))

    def _do_patrol(self, dt: float) -> None:
        direction = self.patrol_direction
        if self.x >= self.patrol_end:
            direction = -1
        elif self.x <= self.patrol_start:
            direction = 1
        if not self._safe_direction(direction):
            direction *= -1
        self.patrol_direction = direction
        self.facing_right = direction > 0
        self.vx = self.speed * 0.5 * direction if self._safe_direction(direction) else 0

    def _do_chase(self, dt: float) -> None:
        dx = self.target.x - self.x
        direction = 1 if dx > 0 else -1
        self.facing_right = direction > 0
        if abs(dx) <= 5:
            self.vx = 0
        elif self._safe_direction(direction):
            self.vx = self.speed * direction
        else:
            self.chase_retry = 1.25
            self.state = EnemyState.PATROL
            self.patrol_direction = -direction
            self._do_patrol(dt)

    def _clear_strike(self) -> bool:
        if not self.tilemap:
            return True
        space = self.rect.union(self.target.rect)
        return not any(
            tile.solid and not tile.one_way and tile.rect.clipline(self.rect.center, self.target.rect.center)
            for tile in self.tilemap.get_tiles_near(space)
        )

    def _do_attack(self, dt: float) -> None:
        previous = self.attack_elapsed
        self.attack_elapsed += dt
        if previous < self.attack_windup <= self.attack_elapsed:
            dx = self.target.x - self.x
            facing_target = abs(dx) < 5 or (dx > 0) == self.facing_right
            if facing_target and self._distance_to_target() <= self.attack_range + 8 and self._clear_strike():
                self.target.take_damage(self.damage)
        if self.attack_elapsed >= self.attack_duration:
            self.attack_cooldown = self.attack_cooldown_max
            self.state = EnemyState.CHASE

    def _distance_to_target(self) -> float:
        """Calcule la distance au joueur."""
        if not self.target:
            return float('inf')
        dx = self.target.x - self.x
        dy = self.target.y - self.y
        return math.sqrt(dx * dx + dy * dy)
    
    def take_damage(self, amount: int) -> None:
        """Subit des dégâts avec feedback visuel."""
        self.hp -= amount
        
        # Sauvegarder couleur originale
        if not hasattr(self, '_original_color'):
            self._original_color = self.color
        
        # Feedback visuel
        feedback = VisualFeedback()
        show_damage(self.x, self.y - self.height - 10, amount, is_player_hit=False)
        feedback.spawn_impact_particles(self.x, self.y, (255, 200, 100), count=8)
        shake_screen(4.0, 0.15)  # Léger shake pour feedback
        
        # Changement d'état visuel temporaire
        self.color = (255, 255, 255)  # Flash blanc
        self.image.fill(self.color)
        self.state = EnemyState.HURT
        self.state_timer = 0.2  # 200ms de flash
        
        if self.hp <= 0:
            self.die()
    
    def die(self) -> None:
        """Meurt avec effet visuel et drop de ressources."""
        # Effet de mort
        show_enemy_death(self.x, self.y)
        
        # Drop de ressources
        self._drop_resources()
        
        self.state = EnemyState.DEAD
        self.active = False
        self.event_manager.emit(EventType.ENEMY_KILLED, {"enemy_type": self.enemy_type})
    
    def _drop_resources(self) -> None:
        """Génère les drops de ressources et les ajoute au joueur."""
        import random
        economy = EconomyManager()
        drops = get_drops_for_enemy(self.enemy_type)
        
        for drop in drops:
            # Vérifier chance de drop
            if random.random() <= drop.chance:
                # Quantité aléatoire
                amount = random.randint(drop.min_amount, drop.max_amount)
                if amount > 0:
                    added = economy.add_resource(drop.resource_type, amount)
                    if added > 0:
                        print(f"+{added} {drop.resource_type.name}")
    
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)) -> None:
        """Dessine l'ennemi avec son sprite animé."""
        if not self.visible or not self.active:
            return
        
        # Dessiner le sprite animé
        self.sprite.draw(surface, self.rect.centerx, self.rect.bottom, camera_offset)
        
        # Barre de vie (petite barre au-dessus du sprite)
        hp_percent = self.hp / self.max_hp
        bar_width = 40
        bar_height = 4
        bar_x = int(self.x - bar_width // 2 - camera_offset[0])
        bar_y = int(self.y - self.height // 2 - camera_offset[1]) - 15
        
        # Fond barre (rouge)
        pygame.draw.rect(surface, (150, 0, 0), (bar_x, bar_y, bar_width, bar_height))
        # Vie actuelle (vert)
        pygame.draw.rect(surface, (0, 200, 0), (bar_x, bar_y, int(bar_width * hp_percent), bar_height))
        
        # Debug: zone de vision (si chase)
        # if self.state == EnemyState.CHASE:
        #     center = (int(self.x - camera_offset[0]), int(self.y - camera_offset[1]))
        #     pygame.draw.circle(surface, (255, 0, 0, 50), center, self.vision_range, 1)
