"""
Le joueur/héros avec mouvements avancés.
"""
import pygame
from typing import Tuple

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from entities.entity import Entity
from entities.animated_player import AnimatedSpritePlayer, PlayerAnimation
from game.event_manager import EventManager, EventType
from game.visual_feedback import VisualFeedback, shake_screen
from config.settings import COLOR_WHITE


class Player(Entity):
    """
    Héros jouable avec mouvements Metroidvania:
    - Course, saut simple
    - Double saut (à débloquer)
    - Dash (à débloquer)
    - Wall jump/slide (à débloquer)
    """
    
    def __init__(self, x: float, y: float):
        super().__init__(x, y, width=24, height=32)
        
        # Vitesses (px/s)
        self.speed = 200.0
        self.jump_speed = -450.0
        
        # Capacités débloquées
        self.can_double_jump = False
        self.can_dash = False
        self.can_wall_jump = False
        
        # États de saut
        self.jump_count = 0
        self.max_jumps = 1
        
        # États de dash
        self.dashing = False
        self.dash_time = 0.0
        self.dash_duration = 0.15  # secondes
        self.dash_speed = 600.0
        self.dash_cooldown = 0.0
        self.dash_cooldown_max = 0.5
        
        # Attaque mêlée
        self.attacking = False
        self.attack_duration = 0.2  # secondes (durée de l'attaque)
        self.attack_timer = 0.0
        self.attack_cooldown = 0.0
        self.attack_cooldown_max = 0.4  # secondes entre attaques
        self.attack_range = 30  # pixels devant le joueur
        self.attack_damage = 25
        
        # Wall
        self.wall_sliding = False
        self.facing_right = True
        
        # Système de sprites animés
        self.sprite_player = AnimatedSpritePlayer(colour=1, use_outline=False, scale=1.2)
        
        # Ajuster la taille de hitbox pour matcher les sprites
        self.width = 30  # Hitbox plus petite que le sprite pour gameplay précis
        self.height = 40
        
        # Offset pour centrer la hitbox dans le sprite
        self.sprite_offset_y = -10  # Décaler le sprite vers le haut
        
        # Wall
        self.wall_sliding = False
        self.facing_right = True
        
        # Stats
        self.max_hp = 100
        self.hp = self.max_hp
        self.alive = True
        
        # Invincibilité après dégâts
        self.invincible = False
        self.invincible_timer = 0.0
        self.invincible_duration = 1.0  # secondes d'invincibilité
        self.blink_timer = 0.0
        self.blink_interval = 0.1  # clignotement
        
        # Events
        self.event_manager = EventManager()
    
    def handle_input(self, keys: pygame.key.ScancodeWrapper) -> None:
        """
        Gère les entrées clavier.
        Appelé chaque frame depuis l'état d'exploration.
        """
        if self.dashing:
            return  # Pas de contrôle pendant dash
        
        # Mouvement horizontal
        self.vx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_q]:
            self.vx = -self.speed
            self.facing_right = False
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.vx = self.speed
            self.facing_right = True
        
        # Saut
        if keys[pygame.K_SPACE] or keys[pygame.K_z] or keys[pygame.K_UP]:
            self._try_jump()
        
        # Dash
        if keys[pygame.K_LSHIFT] or keys[pygame.K_x]:
            self._try_dash()
        
        # Attaque
        if keys[pygame.K_c] or keys[pygame.K_j]:
            self._try_attack()
    
    def _try_jump(self) -> None:
        """Tente de sauter selon les capacités débloquées."""
        # Sol normal
        if self.on_ground:
            self.vy = self.jump_speed
            self.jump_count = 1
            self.on_ground = False
            self.event_manager.emit(EventType.PLAYER_JUMPED)
            return
        
        # Double saut
        if self.can_double_jump and self.jump_count < self.max_jumps:
            self.vy = self.jump_speed * 0.9
            self.jump_count += 1
            self.event_manager.emit(EventType.PLAYER_JUMPED)
            return
    
    def _try_dash(self) -> None:
        """Tente de dasher."""
        if not self.can_dash or self.dashing or self.dash_cooldown > 0:
            return
        
        self.dashing = True
        self.dash_time = self.dash_duration
        self.dash_cooldown = self.dash_cooldown_max
        
        # Vitesse dash dans direction regardée
        direction = 1 if self.facing_right else -1
        self.vx = self.dash_speed * direction
        self.vy = 0  # Pas de gravité pendant dash
    
    def _try_attack(self) -> None:
        """Tente d'attaquer."""
        if self.attacking or self.attack_cooldown > 0:
            return
        
        self.attacking = True
        self.attack_timer = self.attack_duration
        self.attack_cooldown = self.attack_cooldown_max
    
    def get_attack_hitbox(self) -> pygame.Rect:
        """Retourne la hitbox de l'attaque actuelle."""
        if not self.attacking:
            return pygame.Rect(0, 0, 0, 0)
        
        # Hitbox devant le joueur selon direction
        if self.facing_right:
            return pygame.Rect(
                self.rect.centerx,
                self.rect.top,
                self.attack_range,
                self.height
            )
        else:
            return pygame.Rect(
                self.rect.centerx - self.attack_range,
                self.rect.top,
                self.attack_range,
                self.height
            )
    
    def update(self, dt: float) -> None:
        """Mise à jour du joueur."""
        if not self.active:
            return
        
        # Dash
        if self.dashing:
            self.dash_time -= dt
            if self.dash_time <= 0:
                self.dashing = False
                self.vx *= 0.3  # Ralentir après dash
        
        # Cooldown dash
        if self.dash_cooldown > 0:
            self.dash_cooldown -= dt
        
        # Attaque
        if self.attacking:
            self.attack_timer -= dt
            if self.attack_timer <= 0:
                self.attacking = False
        
        if self.attack_cooldown > 0:
            self.attack_cooldown -= dt
        
        # Invincibilité
        if self.invincible:
            self.invincible_timer -= dt
            self.blink_timer -= dt
            if self.blink_timer <= 0:
                self.visible = not self.visible
                self.blink_timer = self.blink_interval
            
            if self.invincible_timer <= 0:
                self.invincible = False
                self.visible = True
        
        # Physique normale
        if not self.dashing:
            super().update(dt)
        else:
            # Pendant dash: pas de gravité, juste mouvement
            self.x += self.vx * dt
            self._update_rect()
        
        # Mise à jour animation
        self._update_animation()
        self.sprite_player.update(dt)
    
    def _update_animation(self) -> None:
        """Détermine et joue l'animation appropriée selon l'état."""
        if not self.alive:
            self.sprite_player.play(PlayerAnimation.DEATH)
            return
        
        if self.dashing:
            self.sprite_player.play(PlayerAnimation.DASH)
            return
        
        if self.attacking:
            # Priorité attaque
            self.sprite_player.play(PlayerAnimation.ATTACK)
            return
        
        # Déterminer selon mouvement
        if self.on_ground:
            if abs(self.vx) > 10:
                self.sprite_player.play(PlayerAnimation.RUN)
            # Sinon pas d'animation (pas de idle)
        else:
            # En l'air
            if self.vy < -50:
                self.sprite_player.play(PlayerAnimation.JUMP)
            elif self.vy > 50:
                self.sprite_player.play(PlayerAnimation.FALL)
            else:
                # Sommet du saut ou transition
                self.sprite_player.play(PlayerAnimation.JUMP)
        
        # Mise à jour direction
        self.sprite_player.set_facing(self.facing_right)
    
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)) -> None:
        """Dessine le joueur avec les sprites animés."""
        if not self.visible or not self.alive:
            return
        
        # Mettre à jour la position du sprite
        self.sprite_player.set_facing(self.facing_right)
        
        # Dessiner le sprite animé (centré sur la hitbox)
        self.sprite_player.draw(surface, self.x, self.y, camera_offset)
        
        # Dessiner l'attaque si active
        if self.attacking:
            attack_rect = self.get_attack_hitbox()
            # Convertir en coordonnées écran
            attack_screen = attack_rect.move(-camera_offset[0], -camera_offset[1])
            pygame.draw.rect(surface, (255, 255, 0), attack_screen, 2)  # Jaune
    
    def take_damage(self, amount: int) -> None:
        """Applique des dégâts avec invincibilité et feedback visuel."""
        if not self.alive or self.invincible:
            return
        
        self.hp -= amount
        self.event_manager.emit(EventType.PLAYER_DAMAGED, {"damage": amount, "hp": self.hp})
        
        # Feedback visuel
        feedback = VisualFeedback()
        # Screen shake fort pour dégâts joueur
        shake_screen(12.0, 0.4)
        # Flash rouge d'écran
        feedback.trigger_flash((255, 0, 0), 80, 0.3)
        # Nombre de dégâts flottant
        feedback.spawn_damage_number(self.x, self.y - self.height, amount, is_player_hit=True)
        # Particules d'impact
        feedback.spawn_impact_particles(self.x, self.y, (255, 50, 50), count=12)
        
        # Activer invincibilité
        self.invincible = True
        self.invincible_timer = self.invincible_duration
        self.blink_timer = self.blink_interval
        self.visible = True
        
        if self.hp <= 0:
            self.die()
    
    def die(self) -> None:
        """Mort du joueur."""
        self.hp = 0
        self.alive = False
        self.active = False
        self.visible = False
        self.event_manager.emit(EventType.PLAYER_DIED)
    
    def heal(self, amount: int) -> None:
        """Soigne le joueur."""
        self.hp = min(self.hp + amount, self.max_hp)
    
    def unlock_ability(self, ability: str) -> None:
        """Débloque une capacité (appelé par progression)."""
        if ability == "double_jump":
            self.can_double_jump = True
            self.max_jumps = 2
        elif ability == "dash":
            self.can_dash = True
        elif ability == "wall_jump":
            self.can_wall_jump = True
    
    def get_hp_percent(self) -> float:
        """Retourne les PV en pourcentage."""
        return self.hp / self.max_hp if self.max_hp > 0 else 0
