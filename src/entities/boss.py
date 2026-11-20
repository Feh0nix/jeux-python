"""
Système de Boss multi-phases avec patterns d'attaque.
"""
import pygame
from entities.creatures import load_frames
import math
import random
from typing import Tuple, Optional, List, Callable
from dataclasses import dataclass
from enum import Enum, auto

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from entities.entity import Entity
from entities.enemies import Enemy, EnemyState
from entities.animated_enemy import AnimatedSkeleton
from game.event_manager import EventManager, EventType
from game.visual_feedback import VisualFeedback, show_damage, show_enemy_death, shake_screen
from game.economy import EconomyManager, ResourceType


class BossPhase(Enum):
    """Phases de combat d'un boss."""
    PHASE_1 = auto()  # 100-66% PV
    PHASE_2 = auto()  # 66-33% PV
    PHASE_3 = auto()  # 33-0% PV
    ENRAGED = auto()  # Dernier souffle


@dataclass
class AttackPattern:
    """Définition d'un pattern d'attaque."""
    name: str
    cooldown: float
    range: float
    damage: int
    windup: float = 0.5  # Temps de préparation visible


class Projectile:
    """Projectile tiré par le boss."""
    
    def __init__(self, x: float, y: float, vx: float, vy: float, damage: int, color: Tuple[int, int, int] = (255, 100, 100)):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.damage = damage
        self.color = color
        self.active = True
        self.radius = 6
        self.lifetime = 3.0  # Secondes avant disparition
    
    def update(self, dt: float) -> None:
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.active = False
    
    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(self.x - self.radius, self.y - self.radius, 
                          self.radius * 2, self.radius * 2)
    
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int]) -> None:
        if not self.active:
            return
        draw_x = int(self.x - camera_offset[0])
        draw_y = int(self.y - camera_offset[1])
        pygame.draw.circle(surface, self.color, (draw_x, draw_y), self.radius)
        # Glow
        pygame.draw.circle(surface, (*self.color, 128), (draw_x, draw_y), self.radius + 3, 2)


class Boss(Enemy):
    """
    Boss avec plusieurs phases et patterns d'attaque complexes.
    """
    
    def __init__(self, x: float, y: float, boss_type: str = "golem"):
        super().__init__(x, y, enemy_type="boss")
        self.boss_type = boss_type
        
        # Stats boss (augmentées)
        self.max_hp = 300
        self.hp = self.max_hp
        self.damage = 20
        self.speed = 60.0  # Plus lent qu'un ennemi normal
        
        # Remplacer le sprite par un skeleton boss (plus grand)
        self.sprite = AnimatedSkeleton(is_boss=True, scale=2.0)
        self.sprite.load()
        self.sprite_offset_y = -15  # Décalage pour le boss plus grand
        
        # Phase actuelle
        self.phase = BossPhase.PHASE_1
        self.phase_thresholds = {
            BossPhase.PHASE_1: 0.66,  # Passe à phase 2 à 66%
            BossPhase.PHASE_2: 0.33,  # Passe à phase 3 à 33%
            BossPhase.PHASE_3: 0.10,  # Enrage à 10%
        }
        
        # Patterns d'attaque par phase
        self.patterns: dict[BossPhase, List[AttackPattern]] = {
            BossPhase.PHASE_1: [
                AttackPattern("slam", 2.0, 60, 25, 0.6),
                AttackPattern("projectile", 3.0, 200, 15, 0.4),
            ],
            BossPhase.PHASE_2: [
                AttackPattern("slam", 1.5, 60, 30, 0.5),
                AttackPattern("projectile", 2.0, 200, 20, 0.3),
                AttackPattern("charge", 4.0, 150, 35, 0.8),
            ],
            BossPhase.PHASE_3: [
                AttackPattern("slam", 1.0, 70, 35, 0.4),
                AttackPattern("projectile", 1.5, 250, 25, 0.2),
                AttackPattern("charge", 2.5, 150, 40, 0.6),
                AttackPattern("aoe", 5.0, 100, 30, 1.0),
            ],
            BossPhase.ENRAGED: [
                AttackPattern("slam", 0.8, 80, 40, 0.3),
                AttackPattern("projectile", 1.0, 300, 30, 0.1),
                AttackPattern("charge", 1.5, 150, 50, 0.4),
            ],
        }
        
        self.alt_frames = ()
        self.visual_time = 0.0
        if boss_type == "moth":
            self.alt_frames = load_frames((24, 25, 26, 25))
            self.max_hp = self.hp = 340
            self.speed = 95
            for phase in BossPhase:
                self.patterns[phase] = [
                    AttackPattern("projectile", 1.8, 320, 16, 0.45),
                    AttackPattern("charge", 2.4, 220, 24, 0.6),
                ]
        elif boss_type == "sentinel":
            self.alt_frames = load_frames((21, 22, 23))
            self.max_hp = self.hp = 420
            self.damage = 25
            for phase in BossPhase:
                self.patterns[phase] = [
                    AttackPattern("slam", 1.5, 95, 30, 0.65),
                    AttackPattern("charge", 2.0, 280, 32, 0.7),
                    AttackPattern("aoe", 2.6, 135, 35, 0.9),
                ]

        # État d'attaque
        self.current_pattern: Optional[AttackPattern] = None
        self.attack_timer = 0.0
        self.windup_timer = 0.0
        self.is_winding_up = False
        self.pattern_index = 0
        
        # Projectiles actifs
        self.projectiles: List[Projectile] = []
        
        # Zone d'impact (pour telegraph)
        self.impact_zone: Optional[Tuple[float, float, float]] = None  # x, y, radius
        self.impact_timer = 0.0
        
        # Charge
        self.is_charging = False
        self.charge_target: Optional[Tuple[float, float]] = None
        self.charge_speed = 400.0
        self.charge_time_left = 0.0
        
        # Visuel
        self.color = (150, 50, 200)  # Violet (fallback)
        self.width = 72  # Plus gros que l'ennemi normal (48 * 1.5)
        self.height = 72
        self.rect = pygame.Rect(0, 0, self.width, self.height)
        self._update_rect()
    
    def _update_animation(self, dt: float) -> None:
        """Met à jour l'animation du boss skeleton."""
        is_attacking = self.is_winding_up or self.is_charging
        is_hurt = False  # Le boss n'a pas d'animation hurt spéciale
        is_dead = self.state == EnemyState.DEAD
        
        self.sprite.update(
            dt=dt,
            velocity_x=self.vx,
            is_attacking=is_attacking,
            is_hurt=is_hurt,
            is_dead=is_dead
        )
        self.sprite.set_facing(self.facing_right)
    
    def update(self, dt: float) -> None:
        """Update du boss avec IA avancée."""
        if not self.active or self.state == EnemyState.DEAD:
            return
        
        self.visual_time += dt
        if self.target is None or abs(self.target.x - self.x) > 360:
            self.is_winding_up = self.is_charging = False
            self.impact_zone = None
            self.projectiles.clear()
            self.vx = self.vy = 0
            super(Enemy, self).update(dt)
            self._update_animation(dt)
            return

        # Update projectiles
        for proj in self.projectiles:
            proj.update(dt)
        self.projectiles = [p for p in self.projectiles if p.active]
        
        # Vérifier collision projectiles-joueur
        if self.target:
            for proj in self.projectiles:
                if proj.active and proj.get_rect().colliderect(self.target.rect):
                    if hasattr(self.target, 'take_damage'):
                        self.target.take_damage(proj.damage)
                    proj.active = False
        
        # Vérifier changement de phase
        self._check_phase_transition()
        
        # Update timers
        if self.attack_timer > 0:
            self.attack_timer -= dt
        
        # Gestion windup (télégraphe d'attaque)
        if self.is_winding_up:
            self.windup_timer -= dt
            if self.windup_timer <= 0:
                self._execute_attack()
            self._update_animation(dt)
            return  # Immobile pendant windup
        
        # Gestion charge
        if self.is_charging:
            self._update_charge(dt)
            self._update_animation(dt)
            return
        
        # Sélection et exécution des patterns
        if self.attack_timer <= 0 and not self.is_winding_up:
            self._select_and_start_attack()
        
        # Mouvement de base (lent vers joueur)
        if not self.is_charging and not self.is_winding_up:
            self._do_slow_chase(dt)
        
        # Physique
        super(Enemy, self).update(dt)
        
        # Mettre à jour l'animation
        self._update_animation(dt)
        
        # Vérifier mort
        if self.hp <= 0:
            self.die()
    
    def _check_phase_transition(self) -> None:
        """Vérifie et applique les transitions de phase."""
        hp_percent = self.hp / self.max_hp
        
        old_phase = self.phase
        
        if hp_percent <= 0.10 and self.phase != BossPhase.ENRAGED:
            self.phase = BossPhase.ENRAGED
            self._on_phase_change(BossPhase.ENRAGED)
        elif hp_percent <= 0.33 and self.phase == BossPhase.PHASE_2:
            self.phase = BossPhase.PHASE_3
            self._on_phase_change(BossPhase.PHASE_3)
        elif hp_percent <= 0.66 and self.phase == BossPhase.PHASE_1:
            self.phase = BossPhase.PHASE_2
            self._on_phase_change(BossPhase.PHASE_2)
        
        if old_phase != self.phase:
            print(f"BOSS passe en {self.phase.name}!")
    
    def _on_phase_change(self, new_phase: BossPhase) -> None:
        """Appelé quand le boss change de phase."""
        # Flash visuel
        self.color = (255, 100, 100) if new_phase == BossPhase.ENRAGED else (255, 255, 255)
        self.image.fill(self.color)
        
        # Screen shake
        shake_screen(15.0, 0.5)
        
        # Reset pattern
        self.pattern_index = 0
        self.attack_timer = 1.0  # Délai avant prochaine attaque
        
        # Couleur originale après un moment
        def restore():
            colors = {
                BossPhase.PHASE_1: (150, 50, 200),
                BossPhase.PHASE_2: (200, 100, 50),
                BossPhase.PHASE_3: (200, 50, 50),
                BossPhase.ENRAGED: (255, 0, 0),
            }
            self.color = colors.get(new_phase, (150, 50, 200))
            self.image.fill(self.color)
    
    def _select_and_start_attack(self) -> None:
        """Sélectionne et démarre un pattern d'attaque."""
        patterns = self.patterns.get(self.phase, [])
        if not patterns:
            return
        
        # Rotation des patterns
        self.pattern_index = (self.pattern_index + 1) % len(patterns)
        self.current_pattern = patterns[self.pattern_index]
        
        # Démarrer windup (télégraphe)
        self.is_winding_up = True
        self.windup_timer = self.current_pattern.windup
        
        # Préparer zone d'impact selon le pattern
        if self.current_pattern.name in ("slam", "aoe"):
            if self.target:
                self.impact_zone = (self.target.x, self.target.y, self.current_pattern.range)
    
    def _execute_attack(self) -> None:
        """Exécute l'attaque après le windup."""
        if not self.current_pattern or not self.target:
            self.is_winding_up = False
            return
        
        pattern = self.current_pattern
        self.attack_timer = pattern.cooldown
        self.is_winding_up = False
        self.impact_zone = None
        
        # Exécuter selon le type
        if pattern.name == "slam":
            self._do_slam(pattern)
        elif pattern.name == "projectile":
            self._do_projectile(pattern)
        elif pattern.name == "charge":
            self._do_charge(pattern)
        elif pattern.name == "aoe":
            self._do_aoe(pattern)
    
    def _do_slam(self, pattern: AttackPattern) -> None:
        """Attaque au sol en zone."""
        if not self.target:
            return
        
        # Vérifier si joueur dans la zone
        dist = math.hypot(self.target.x - self.x, self.target.y - self.y)
        if dist <= pattern.range:
            if hasattr(self.target, 'take_damage'):
                self.target.take_damage(pattern.damage)
        
        # Effet visuel
        shake_screen(8.0, 0.3)
    
    def _do_projectile(self, pattern: AttackPattern) -> None:
        """Tire des projectiles vers le joueur."""
        if not self.target:
            return
        
        # Nombre de projectiles selon la phase
        count = 1 if self.phase == BossPhase.PHASE_1 else 3 if self.phase == BossPhase.PHASE_2 else 5
        
        for i in range(count):
            angle = math.atan2(self.target.y - self.y, self.target.x - self.x)
            # Spread pour les multi-projectiles
            if count > 1:
                spread = (i - count // 2) * 0.3
                angle += spread
            
            speed = 250.0
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            
            proj = Projectile(self.x, self.y - 20, vx, vy, pattern.damage)
            self.projectiles.append(proj)
    
    def _do_charge(self, pattern: AttackPattern) -> None:
        """Charge vers le joueur."""
        if not self.target:
            return
        
        self.is_charging = True
        self.charge_time_left = 0.7
        self.charge_target = (self.target.x, self.target.y)
        
        # Direction
        dx = self.target.x - self.x
        dy = self.target.y - self.y
        dist = math.hypot(dx, dy)
        if dist > 0:
            self.vx = (dx / dist) * self.charge_speed
            self.vy = (dy / dist) * self.charge_speed
    
    def _update_charge(self, dt: float) -> None:
        """Update pendant la charge."""
        self.charge_time_left -= dt
        self.move(dt)
        # Collision avec joueur = dégâts
        if self.target and self.rect.colliderect(self.target.rect):
            if hasattr(self.target, 'take_damage'):
                self.target.take_damage(self.current_pattern.damage if self.current_pattern else 30)
            self.is_charging = False
            self.vx = 0
            self.vy = 0
        
        # Arrêter après une distance ou collision mur
        if self.charge_target:
            dist_to_target = math.hypot(self.charge_target[0] - self.x, 
                                       self.charge_target[1] - self.y)
            if dist_to_target < 20 or self.vx == 0 or self.charge_time_left <= 0:
                self.is_charging = False
                self.vx = 0
                self.vy = 0
    
    def _do_aoe(self, pattern: AttackPattern) -> None:
        """Attaque en zone large autour du boss."""
        # Dégâts dans un rayon autour du boss
        if self.target:
            dist = math.hypot(self.target.x - self.x, self.target.y - self.y)
            if dist <= pattern.range:
                if hasattr(self.target, 'take_damage'):
                    self.target.take_damage(pattern.damage)
        
        # Effet visuel
        shake_screen(12.0, 0.4)
    
    def _do_slow_chase(self, dt: float) -> None:
        """Poursuite lente vers le joueur."""
        if not self.target:
            return
        
        dx = self.target.x - self.x
        if abs(dx) > 30:
            self.vx = self.speed if dx > 0 else -self.speed
            self.facing_right = dx > 0
        else:
            self.vx = 0
    
    def take_damage(self, amount: int) -> None:
        """Boss prend des dégâts avec réduction selon la phase."""
        # Réduction de dégâts en phase 3
        if self.phase == BossPhase.PHASE_3:
            amount = int(amount * 0.8)
        elif self.phase == BossPhase.ENRAGED:
            amount = int(amount * 0.5)
        
        super().take_damage(amount)
    
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)) -> None:
        """Dessine le boss avec son sprite skeleton animé."""
        if not self.visible or not self.active:
            return
        
        # Dessiner zone d'impact (télégraphe)
        if self.is_winding_up and self.impact_zone:
            ix, iy, ir = self.impact_zone
            draw_x = int(ix - camera_offset[0])
            draw_y = int(iy - camera_offset[1])
            alpha = int(128 * (self.windup_timer / self.current_pattern.windup)) if self.current_pattern else 128
            
            # Cercle de warning
            warning_surface = pygame.Surface((ir * 2, ir * 2), pygame.SRCALPHA)
            pygame.draw.circle(warning_surface, (255, 0, 0, alpha), (ir, ir), ir, 3)
            surface.blit(warning_surface, (draw_x - ir, draw_y - ir))
        
        # Dessiner projectiles
        for proj in self.projectiles:
            proj.draw(surface, camera_offset)
        
        # Dessiner le sprite skeleton animé
        if self.alt_frames:
            frame = self.alt_frames[int(self.visual_time * 8) % len(self.alt_frames)]
            frame = pygame.transform.scale_by(frame, 2)
            rect = frame.get_rect(midbottom=self.rect.midbottom)
            surface.blit(frame, rect.move(-camera_offset[0], -camera_offset[1]))
        else:
            self.sprite.draw(surface, self.rect.centerx, self.rect.bottom, camera_offset)
        
        # Barre de vie du boss (plus grande, visible même de loin)
        hp_percent = self.hp / self.max_hp
        bar_width = 80
        bar_height = 10
        bar_x = int(self.x - bar_width // 2 - camera_offset[0])
        bar_y = int(self.y - self.height // 2 - camera_offset[1]) - 25
        
        # Fond
        pygame.draw.rect(surface, (100, 0, 0), (bar_x, bar_y, bar_width, bar_height))
        
        # Vie avec couleur selon phase
        if hp_percent > 0.66:
            color = (0, 200, 100)  # Vert
        elif hp_percent > 0.33:
            color = (255, 200, 0)  # Jaune
        else:
            color = (255, 50, 50)  # Rouge
        
        pygame.draw.rect(surface, color, (bar_x, bar_y, int(bar_width * hp_percent), bar_height))
        pygame.draw.rect(surface, (255, 255, 255), (bar_x, bar_y, bar_width, bar_height), 1)
        
        # Indicateur de phase
        phase_text = self.phase.name.replace("PHASE_", "P")
        if self.phase == BossPhase.ENRAGED:
            phase_text = "ENRAGE"
        
        font = pygame.font.SysFont("arial", 12, bold=True)
        text = font.render(phase_text, True, color)
        surface.blit(text, (bar_x + bar_width // 2 - text.get_width() // 2, bar_y - 12))
