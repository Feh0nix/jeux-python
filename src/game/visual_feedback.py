"""
Système de feedback visuel pour le combat.
Gère: damage numbers, screen shake, particules, flash effects.
"""
import pygame
import random
import math
from typing import List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class DamageNumber:
    """Nombre de dégâts flottant."""
    x: float
    y: float
    value: int
    color: Tuple[int, int, int]
    lifetime: float = 1.0
    max_lifetime: float = 1.0
    vy: float = -30.0  # Vitesse vers le haut
    
    def update(self, dt: float) -> bool:
        """Met à jour le nombre. Retourne False si expiré."""
        self.lifetime -= dt
        self.y += self.vy * dt
        return self.lifetime > 0
    
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)) -> None:
        """Dessine le nombre de dégâts."""
        alpha = int(255 * (self.lifetime / self.max_lifetime))
        # Créer font avec taille proportionnelle aux dégâts
        size = 20 + min(self.value // 10, 15)
        font = pygame.font.SysFont("arial", size, bold=True)
        
        text = font.render(str(self.value), True, self.color)
        # Appliquer alpha
        text.set_alpha(alpha)
        
        draw_x = int(self.x - camera_offset[0] - text.get_width() // 2)
        draw_y = int(self.y - camera_offset[1] - text.get_height() // 2)
        surface.blit(text, (draw_x, draw_y))


@dataclass
class Particle:
    """Particule simple (pour explosions, impacts)."""
    x: float
    y: float
    vx: float
    vy: float
    color: Tuple[int, int, int]
    size: int
    lifetime: float
    max_lifetime: float
    
    def update(self, dt: float) -> bool:
        """Met à jour la particule."""
        self.lifetime -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += 100 * dt  # Gravité légère
        return self.lifetime > 0
    
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)) -> None:
        """Dessine la particule."""
        alpha = int(255 * (self.lifetime / self.max_lifetime))
        size = max(1, int(self.size * (self.lifetime / self.max_lifetime)))
        
        # Surface temporaire pour l'alpha
        particle_surface = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
        color_with_alpha = (*self.color, alpha)
        pygame.draw.circle(particle_surface, color_with_alpha, (size, size), size)
        
        draw_x = int(self.x - camera_offset[0] - size)
        draw_y = int(self.y - camera_offset[1] - size)
        surface.blit(particle_surface, (draw_x, draw_y))


class ScreenShake:
    """Effet de tremblement d'écran."""
    
    def __init__(self):
        self.shake_amount = 0.0
        self.shake_decay = 5.0  # Réduction par seconde
        self.shake_duration = 0.0
    
    def add_shake(self, amount: float, duration: float = 0.3) -> None:
        """Ajoute du tremblement."""
        self.shake_amount = max(self.shake_amount, amount)
        self.shake_duration = max(self.shake_duration, duration)
    
    def update(self, dt: float) -> Tuple[int, int]:
        """Met à jour et retourne l'offset actuel."""
        if self.shake_duration > 0:
            self.shake_duration -= dt
            self.shake_amount = max(0, self.shake_amount - self.shake_decay * dt)
            
            # Calculer offset aléatoire
            offset_x = random.randint(-int(self.shake_amount), int(self.shake_amount))
            offset_y = random.randint(-int(self.shake_amount), int(self.shake_amount))
            return (offset_x, offset_y)
        
        self.shake_amount = 0
        return (0, 0)


class VisualFeedback:
    """
    Gestionnaire global de feedback visuel.
    Singleton pour accès depuis n'importe où.
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance
    
    def _init(self) -> None:
        """Initialisation (appelée une seule fois)."""
        self.damage_numbers: List[DamageNumber] = []
        self.particles: List[Particle] = []
        self.screen_shake = ScreenShake()
        self.flash_surface: Optional[pygame.Surface] = None
        self.flash_alpha = 0
        self.flash_color = (255, 0, 0)
    
    def spawn_damage_number(self, x: float, y: float, damage: int, 
                           is_player_hit: bool = False) -> None:
        """
        Crée un nombre de dégâts flottant.
        
        Args:
            x, y: Position en monde
            damage: Valeur des dégâts
            is_player_hit: True si le joueur prend des dégâts (couleur différente)
        """
        color = (255, 50, 50) if is_player_hit else (255, 200, 50)
        if damage >= 50:
            color = (255, 100, 100) if is_player_hit else (255, 255, 100)  # Gros dégâts = jaune vif
        
        self.damage_numbers.append(DamageNumber(x, y, damage, color))
    
    def spawn_impact_particles(self, x: float, y: float, 
                              color: Tuple[int, int, int] = (255, 200, 100),
                              count: int = 8) -> None:
        """
        Crée des particules d'impact.
        
        Args:
            x, y: Position centrale
            color: Couleur des particules
            count: Nombre de particules
        """
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(50, 150)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed - 50  # Légèrement vers le haut
            size = random.randint(3, 6)
            lifetime = random.uniform(0.3, 0.6)
            
            self.particles.append(Particle(x, y, vx, vy, color, size, lifetime, lifetime))
    
    def spawn_death_explosion(self, x: float, y: float, 
                             color: Tuple[int, int, int] = (255, 100, 50)) -> None:
        """Crée une explosion de particules pour la mort."""
        # Particules principales
        for _ in range(20):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(100, 250)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            size = random.randint(4, 10)
            lifetime = random.uniform(0.5, 1.0)
            
            self.particles.append(Particle(x, y, vx, vy, color, size, lifetime, lifetime))
        
        # Petites étincelles blanches
        for _ in range(10):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(80, 200)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            size = random.randint(2, 4)
            lifetime = random.uniform(0.3, 0.7)
            
            self.particles.append(Particle(x, y, vx, vy, (255, 255, 200), size, lifetime, lifetime))
    
    def trigger_screen_shake(self, amount: float = 8.0, duration: float = 0.3) -> None:
        """Déclenche un tremblement d'écran."""
        self.screen_shake.add_shake(amount, duration)
    
    def trigger_flash(self, color: Tuple[int, int, int] = (255, 0, 0), 
                     alpha: int = 100, duration: float = 0.1) -> None:
        """
        Déclenche un flash d'écran (effet de dégâts).
        
        Args:
            color: Couleur du flash
            alpha: Transparence (0-255)
            duration: Durée en secondes
        """
        self.flash_color = color
        self.flash_alpha = alpha
        self.flash_duration = duration
        self.flash_timer = duration
    
    def update(self, dt: float) -> Tuple[int, int]:
        """
        Met à jour tous les effets.
        
        Returns:
            Offset de screen shake à appliquer
        """
        # Update damage numbers
        self.damage_numbers = [dn for dn in self.damage_numbers if dn.update(dt)]
        
        # Update particles
        self.particles = [p for p in self.particles if p.update(dt)]
        
        # Update flash
        if hasattr(self, 'flash_timer') and self.flash_timer > 0:
            self.flash_timer -= dt
            self.flash_alpha = int(100 * (self.flash_timer / self.flash_duration)) if self.flash_duration > 0 else 0
        
        # Update screen shake
        return self.screen_shake.update(dt)
    
    def draw(self, surface: pygame.Surface, camera_offset: Tuple[int, int] = (0, 0)) -> None:
        """Dessine tous les effets visuels."""
        # Dessiner les particules d'abord (derrière)
        for particle in self.particles:
            particle.draw(surface, camera_offset)
        
        # Dessiner les nombres de dégâts
        for damage_number in self.damage_numbers:
            damage_number.draw(surface, camera_offset)
        
        # Dessiner le flash d'écran si actif
        if hasattr(self, 'flash_timer') and self.flash_timer > 0 and self.flash_alpha > 0:
            if self.flash_surface is None or self.flash_surface.get_size() != surface.get_size():
                self.flash_surface = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            
            self.flash_surface.fill((0, 0, 0, 0))  # Clear
            pygame.draw.rect(self.flash_surface, (*self.flash_color, self.flash_alpha), 
                           (0, 0, surface.get_width(), surface.get_height()))
            surface.blit(self.flash_surface, (0, 0))
    
    def clear(self) -> None:
        """Efface tous les effets."""
        self.damage_numbers.clear()
        self.particles.clear()
        self.screen_shake = ScreenShake()
        self.flash_alpha = 0


# Fonctions utilitaires pour faciliter l'usage
def show_damage(x: float, y: float, damage: int, is_player_hit: bool = False) -> None:
    """Affiche des dégâts à la position donnée."""
    feedback = VisualFeedback()
    feedback.spawn_damage_number(x, y, damage, is_player_hit)
    feedback.spawn_impact_particles(x, y, 
                                     color=(255, 50, 50) if is_player_hit else (255, 200, 100))

def show_enemy_death(x: float, y: float) -> None:
    """Affiche l'effet de mort d'un ennemi."""
    feedback = VisualFeedback()
    feedback.spawn_death_explosion(x, y)
    feedback.trigger_screen_shake(5.0, 0.2)

def shake_screen(amount: float = 8.0, duration: float = 0.3) -> None:
    """Déclenche un tremblement d'écran."""
    VisualFeedback().trigger_screen_shake(amount, duration)
