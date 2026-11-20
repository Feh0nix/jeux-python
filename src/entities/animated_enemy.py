"""
Animated Enemy - Système de spritesheets pour les ennemis (Skeleton).
Charge et anime les sprites du dossier Skeleton.
"""
import pygame
from pathlib import Path
import os
from typing import Dict, List, Tuple, Optional
from enum import Enum, auto

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class EnemyAnimation(Enum):
    """États d'animation des ennemis."""
    IDLE = auto()
    WALK = auto()
    ATTACK = auto()
    HIT = auto()
    DEAD = auto()
    REACT = auto()


class EnemySpriteAnimation:
    """
    Gère une animation de spritesheet pour ennemi.
    """
    
    def __init__(self, name: str, filepath: str, frame_width: int = 24, 
                 frame_height: int = 32, fps: int = 8, loop: bool = True):
        self.name = name
        self.filepath = filepath
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.fps = fps
        self.loop = loop
        
        self.frames: List[pygame.Surface] = []
        self.frame_count = 0
        self.current_frame = 0
        self.frame_timer = 0.0
        self.frame_duration = 1.0 / fps
        self.loaded = False
        self.scale = 1.0
        self.finished = False  # Pour animations non-loop
    
    def load(self, scale: float = 2.0) -> bool:
        """Charge et découpe la spritesheet."""
        if self.loaded:
            return True
        
        self.scale = scale
        
        if not os.path.exists(self.filepath):
            print(f"Spritesheet ennemi non trouvée: {self.filepath}")
            return False
        
        try:
            spritesheet = pygame.image.load(self.filepath).convert_alpha()
            sheet_width = spritesheet.get_width()
            sheet_height = spritesheet.get_height()
            
            # Calculer nombre de frames
            cols = max(1, sheet_width // self.frame_width)
            rows = max(1, sheet_height // self.frame_height)
            self.frame_count = cols * rows
            
            # Extraire chaque frame
            for row in range(rows):
                for col in range(cols):
                    x = col * self.frame_width
                    y = row * self.frame_height
                    
                    # Vérifier qu'on ne dépasse pas la spritesheet
                    if x + self.frame_width > sheet_width or y + self.frame_height > sheet_height:
                        continue
                    
                    frame = pygame.Surface((self.frame_width, self.frame_height), pygame.SRCALPHA)
                    frame.blit(spritesheet, (0, 0), (x, y, self.frame_width, self.frame_height))
                    
                    # Redimensionner avec scale (nearest neighbor) pour pixel art net
                    if scale != 1.0:
                        new_w = int(self.frame_width * scale)
                        new_h = int(self.frame_height * scale)
                        # Utiliser scale (nearest neighbor) au lieu de smoothscale pour pixel art
                        frame = pygame.transform.scale(frame, (new_w, new_h))
                    
                    self.frames.append(frame)
            
            self.loaded = len(self.frames) > 0
            if self.loaded:
                print(f"  {self.name}: {len(self.frames)} frames chargées")
            return self.loaded
            
        except Exception as e:
            print(f"Erreur chargement {self.filepath}: {e}")
            return False
    
    def update(self, dt: float) -> None:
        """Met à jour l'animation."""
        if not self.loaded or self.finished:
            return
        
        self.frame_timer += dt
        
        if self.frame_timer >= self.frame_duration:
            self.frame_timer = 0.0
            self.current_frame += 1
            
            if self.current_frame >= len(self.frames):
                if self.loop:
                    self.current_frame = 0
                else:
                    self.current_frame = len(self.frames) - 1
                    self.finished = True
    
    def get_current_frame(self) -> Optional[pygame.Surface]:
        """Retourne la frame actuelle."""
        if self.loaded and self.frames:
            return self.frames[self.current_frame]
        return None
    
    def reset(self) -> None:
        """Réinitialise l'animation."""
        self.current_frame = 0
        self.frame_timer = 0.0
        self.finished = False


class AnimatedSkeleton:
    """
    Gère les animations d'un squelette (ennemi de base ou boss).
    """
    
    def __init__(self, is_boss: bool = False, scale: float = 1.5):
        self.is_boss = is_boss
        self.scale = scale if not is_boss else 2.0  # Boss légèrement plus grand
        
        # Frame size pour skeleton (taille exacte des sprites)
        base_width = 22  # Taille réelle des sprites skeleton (pas 24)
        base_height = 32
        
        self.frame_width = int(base_width * self.scale)
        self.frame_height = int(base_height * self.scale)
        
        # Animations
        self.animations: Dict[EnemyAnimation, EnemySpriteAnimation] = {}
        self.current_animation: EnemyAnimation = EnemyAnimation.IDLE
        
        # Direction
        self.facing_right = True
        
        # Offset pour centrer le sprite
        self.offset_x = 0
        self.offset_y = -10  # Décalage vers le haut
        
        self.loaded = False
    
    def load(self) -> bool:
        """Charge toutes les animations."""
        skeleton_dir = Path(__file__).resolve().parents[2] / "Skeleton" / "Sprite Sheets"
        
        # Définir les animations à charger
        anim_config = {
            EnemyAnimation.IDLE: ("Skeleton Idle.png", 22, 32, 8, True),
            EnemyAnimation.WALK: ("Skeleton Walk.png", 22, 33, 10, True),
            EnemyAnimation.ATTACK: ("Skeleton Attack.png", 43, 37, 12, False),  # Non-loop
            EnemyAnimation.HIT: ("Skeleton Hit.png", 30, 32, 10, False),
            EnemyAnimation.DEAD: ("Skeleton Dead.png", 33, 32, 6, False),
            EnemyAnimation.REACT: ("Skeleton React.png", 22, 32, 6, False),
        }
        
        print(f"Chargement des sprites skeleton (boss={self.is_boss}, scale={self.scale:.1f})")
        
        for anim_type, (filename, width, height, fps, loop) in anim_config.items():
            filepath = os.path.join(skeleton_dir, filename)
            anim = EnemySpriteAnimation(
                name=anim_type.name,
                filepath=filepath,
                frame_width=width,
                frame_height=height,
                fps=fps,
                loop=loop
            )
            
            if anim.load(self.scale):
                self.animations[anim_type] = anim
        
        self.loaded = len(self.animations) > 0
        if self.loaded:
            print(f"AnimatedSkeleton: {len(self.animations)}/{len(anim_config)} animations chargées")
        
        return self.loaded
    
    def set_animation(self, animation: EnemyAnimation, force: bool = False) -> None:
        """Change l'animation active."""
        if animation == self.current_animation and not force:
            return
        
        if animation in self.animations:
            self.current_animation = animation
            self.animations[animation].reset()
    
    def update(self, dt: float, velocity_x: float = 0, is_attacking: bool = False, 
               is_hurt: bool = False, is_dead: bool = False) -> None:
        """Met à jour l'animation selon l'état."""
        if not self.loaded:
            return
        
        # Déterminer l'animation appropriée
        new_anim = None
        
        if is_dead:
            new_anim = EnemyAnimation.DEAD
        elif is_hurt:
            new_anim = EnemyAnimation.HIT
        elif is_attacking:
            new_anim = EnemyAnimation.ATTACK
        elif abs(velocity_x) > 10:
            new_anim = EnemyAnimation.WALK
        else:
            new_anim = EnemyAnimation.IDLE
        
        # Changer si nécessaire
        if new_anim and new_anim != self.current_animation:
            self.set_animation(new_anim)
        
        # Mettre à jour l'animation active
        if self.current_animation in self.animations:
            self.animations[self.current_animation].update(dt)
    
    def set_facing(self, facing_right: bool) -> None:
        """Définit la direction du sprite."""
        self.facing_right = facing_right
    
    def draw(self, surface: pygame.Surface, x: float, foot_y: float,
             camera_offset: Tuple[int, int] = (0, 0)) -> None:
        """Dessine le sprite animé."""
        if not self.loaded or self.current_animation not in self.animations:
            return
        
        anim = self.animations[self.current_animation]
        frame = anim.get_current_frame()
        
        if frame is None:
            return
        
        # Position à l'écran
        draw_x = int(x - frame.get_width() // 2 - camera_offset[0])
        draw_y = int(foot_y - frame.get_height() - camera_offset[1])
        
        # Flip selon direction
        if not self.facing_right:
            frame = pygame.transform.flip(frame, True, False)
        
        surface.blit(frame, (draw_x, draw_y))
    
    def get_sprite_rect(self, x: float, y: float) -> pygame.Rect:
        """Retourne le rectangle du sprite pour les collisions."""
        return pygame.Rect(
            x - self.frame_width // 2 + self.offset_x,
            y - self.frame_height // 2 + self.offset_y,
            self.frame_width,
            self.frame_height
        )


# Fonction utilitaire pour créer un skeleton
def create_skeleton_sprite(is_boss: bool = False) -> AnimatedSkeleton:
    """Crée et charge un sprite skeleton."""
    skeleton = AnimatedSkeleton(is_boss=is_boss)
    skeleton.load()
    return skeleton
