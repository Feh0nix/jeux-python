"""
Animated Player - Système de spritesheets pour le héros.
Charge et anime les sprites du dossier hero.
"""
import pygame
import os
from typing import Dict, List, Tuple, Optional
from enum import Enum, auto

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class PlayerAnimation(Enum):
    """États d'animation du joueur."""
    IDLE = auto()
    RUN = auto()
    JUMP = auto()
    FALL = auto()
    ATTACK = auto()
    ATTACK2 = auto()
    ATTACK_COMBO = auto()
    DASH = auto()
    ROLL = auto()
    HIT = auto()
    DEATH = auto()
    CROUCH = auto()
    CROUCH_WALK = auto()
    SLIDE = auto()
    WALL_CLIMB = auto()
    WALL_SLIDE = auto()
    WALL_HANG = auto()


class SpriteAnimation:
    """
    Gère une animation de spritesheet.
    Extrait les frames d'une image contenant plusieurs sprites.
    """
    
    def __init__(self, name: str, filepath: str, frame_width: int = 120, 
                 frame_height: int = 80, fps: int = 12, loop: bool = True):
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
    
    def load(self, scale: float = 1.0) -> bool:
        """Charge et découpe la spritesheet."""
        if self.loaded:
            return True
        
        self.scale = scale
        
        if not os.path.exists(self.filepath):
            print(f"Spritesheet non trouvée: {self.filepath}")
            return False
        
        try:
            spritesheet = pygame.image.load(self.filepath).convert_alpha()
            sheet_width = spritesheet.get_width()
            sheet_height = spritesheet.get_height()
            
            # Calculer nombre de frames
            cols = sheet_width // self.frame_width
            rows = sheet_height // self.frame_height
            self.frame_count = cols * rows
            
            # Extraire chaque frame
            for row in range(rows):
                for col in range(cols):
                    x = col * self.frame_width
                    y = row * self.frame_height
                    
                    frame = pygame.Surface((self.frame_width, self.frame_height), pygame.SRCALPHA)
                    frame.blit(spritesheet, (0, 0), (x, y, self.frame_width, self.frame_height))
                    
                    # Redimensionner si nécessaire
                    if scale != 1.0:
                        new_w = int(self.frame_width * scale)
                        new_h = int(self.frame_height * scale)
                        frame = pygame.transform.smoothscale(frame, (new_w, new_h))
                    
                    self.frames.append(frame)
            
            self.loaded = len(self.frames) > 0
            return self.loaded
            
        except Exception as e:
            print(f"Erreur chargement {self.filepath}: {e}")
            return False
    
    def update(self, dt: float) -> None:
        """Avance l'animation."""
        if not self.loaded or self.frame_count == 0:
            return
        
        self.frame_timer += dt
        if self.frame_timer >= self.frame_duration:
            self.frame_timer = 0.0
            
            if self.current_frame < self.frame_count - 1:
                self.current_frame += 1
            elif self.loop:
                self.current_frame = 0
    
    def get_current_frame(self) -> Optional[pygame.Surface]:
        """Retourne le frame actuel."""
        if not self.loaded or not self.frames:
            return None
        return self.frames[self.current_frame % len(self.frames)]
    
    def reset(self) -> None:
        """Réinitialise l'animation au début."""
        self.current_frame = 0
        self.frame_timer = 0.0
    
    def is_finished(self) -> bool:
        """Vérifie si l'animation (non-loop) est terminée."""
        return not self.loop and self.current_frame >= self.frame_count - 1


class AnimatedSpritePlayer:
    """
    Système de sprites animés pour le joueur.
    Gère toutes les animations et leur transition.
    """
    
    # Mapping des animations vers les fichiers
    ANIMATION_FILES = {
        PlayerAnimation.IDLE: "_Idle.png",
        PlayerAnimation.RUN: "_Run.png",
        PlayerAnimation.JUMP: "_Jump.png",
        PlayerAnimation.FALL: "_Fall.png",
        PlayerAnimation.ATTACK: "_Attack.png",
        PlayerAnimation.ATTACK2: "_Attack2.png",
        PlayerAnimation.ATTACK_COMBO: "_AttackCombo.png",
        PlayerAnimation.DASH: "_Dash.png",
        PlayerAnimation.ROLL: "_Roll.png",
        PlayerAnimation.HIT: "_Hit.png",
        PlayerAnimation.DEATH: "_Death.png",
        PlayerAnimation.CROUCH: "_Crouch.png",
        PlayerAnimation.CROUCH_WALK: "_CrouchWalk.png",
        PlayerAnimation.SLIDE: "_Slide.png",
        PlayerAnimation.WALL_CLIMB: "_WallClimb.png",
        PlayerAnimation.WALL_SLIDE: "_WallSlide.png",
        PlayerAnimation.WALL_HANG: "_WallHang.png",
    }
    
    # FPS par animation
    ANIMATION_FPS = {
        PlayerAnimation.IDLE: 10,
        PlayerAnimation.RUN: 14,
        PlayerAnimation.JUMP: 12,
        PlayerAnimation.FALL: 10,
        PlayerAnimation.ATTACK: 16,
        PlayerAnimation.ATTACK2: 16,
        PlayerAnimation.ATTACK_COMBO: 18,
        PlayerAnimation.DASH: 20,
        PlayerAnimation.ROLL: 16,
        PlayerAnimation.HIT: 12,
        PlayerAnimation.DEATH: 8,
        PlayerAnimation.CROUCH: 8,
        PlayerAnimation.CROUCH_WALK: 10,
        PlayerAnimation.SLIDE: 12,
        PlayerAnimation.WALL_CLIMB: 10,
        PlayerAnimation.WALL_SLIDE: 8,
        PlayerAnimation.WALL_HANG: 8,
    }
    
    # Animations qui ne loop pas
    ONE_SHOT_ANIMATIONS = {
        PlayerAnimation.ATTACK, PlayerAnimation.ATTACK2, PlayerAnimation.ATTACK_COMBO,
        PlayerAnimation.DASH, PlayerAnimation.ROLL, PlayerAnimation.HIT, PlayerAnimation.DEATH,
        PlayerAnimation.JUMP
    }
    
    def __init__(self, colour: int = 1, use_outline: bool = False, scale: float = 0.8):
        """
        Initialise le système d'animation.
        
        Args:
            colour: 1 ou 2 pour la couleur du héros
            use_outline: True pour utiliser la version avec contour
            scale: Échelle de redimensionnement des sprites
        """
        self.colour = colour
        self.use_outline = use_outline
        self.scale = scale
        
        # Base path
        outline_folder = "Outline" if use_outline else "NoOutline"
        self.base_path = f"hero/Colour{colour}/{outline_folder}/120x80_PNGSheets"
        
        # Animations chargées
        self.animations: Dict[PlayerAnimation, SpriteAnimation] = {}
        self.current_animation = PlayerAnimation.IDLE
        self.previous_animation = PlayerAnimation.IDLE
        
        # Direction (flip)
        self.facing_right = True
        
        # Hitbox offset (pour aligner le sprite avec la logique de collision)
        self.hitbox_offset_x = 0
        self.hitbox_offset_y = 0
        
        # Chargement
        self._load_animations()
    
    def _load_animations(self) -> None:
        """Charge toutes les animations disponibles."""
        for anim_type, filename in self.ANIMATION_FILES.items():
            filepath = os.path.join(self.base_path, filename)
            
            if os.path.exists(filepath):
                fps = self.ANIMATION_FPS.get(anim_type, 12)
                loop = anim_type not in self.ONE_SHOT_ANIMATIONS
                
                animation = SpriteAnimation(
                    name=anim_type.name,
                    filepath=filepath,
                    frame_width=120,
                    frame_height=80,
                    fps=fps,
                    loop=loop
                )
                animation.load(self.scale)
                self.animations[anim_type] = animation
            else:
                print(f"Animation manquante: {filepath}")
        
        print(f"AnimatedSpritePlayer: {len(self.animations)} animations chargées")
    
    def play(self, animation: PlayerAnimation, force: bool = False) -> None:
        """Change l'animation courante."""
        if animation == self.current_animation and not force:
            return
        
        if animation not in self.animations:
            return
        
        self.previous_animation = self.current_animation
        self.current_animation = animation
        self.animations[animation].reset()
    
    def update(self, dt: float) -> None:
        """Met à jour l'animation courante."""
        if self.current_animation in self.animations:
            anim = self.animations[self.current_animation]
            anim.update(dt)
            
            # Si animation one-shot terminée, revenir à idle
            if anim.is_finished() and not anim.loop:
                if self.current_animation in self.ONE_SHOT_ANIMATIONS:
                    self.play(PlayerAnimation.IDLE)
    
    def set_facing(self, facing_right: bool) -> None:
        """Change la direction du sprite."""
        self.facing_right = facing_right
    
    def get_current_frame(self) -> Optional[pygame.Surface]:
        """Retourne le frame actuel (flipé si nécessaire)."""
        if self.current_animation not in self.animations:
            return None
        
        frame = self.animations[self.current_animation].get_current_frame()
        if frame is None:
            return None
        
        if not self.facing_right:
            frame = pygame.transform.flip(frame, True, False)
        
        return frame
    
    def get_sprite_size(self) -> Tuple[int, int]:
        """Retourne la taille du sprite redimensionné."""
        w = int(120 * self.scale)
        h = int(80 * self.scale)
        return (w, h)
    
    def draw(self, surface: pygame.Surface, x: float, y: float, 
             camera_offset: Tuple[int, int] = (0, 0)) -> None:
        """Dessine le sprite à la position donnée."""
        frame = self.get_current_frame()
        if frame is None:
            return
        
        # Centrer le sprite sur la position
        sprite_w, sprite_h = self.get_sprite_size()
        draw_x = int(x - sprite_w // 2 - camera_offset[0] + self.hitbox_offset_x)
        draw_y = int(y - sprite_h // 2 - camera_offset[1] + self.hitbox_offset_y)
        
        surface.blit(frame, (draw_x, draw_y))


# Fonction utilitaire pour créer le joueur animé
def create_animated_player(colour: int = 1, use_outline: bool = False, 
                           scale: float = 0.8) -> AnimatedSpritePlayer:
    """Crée une instance de AnimatedSpritePlayer."""
    return AnimatedSpritePlayer(colour, use_outline, scale)
