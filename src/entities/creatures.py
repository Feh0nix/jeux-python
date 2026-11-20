"""Variantes de sbires utilisant le pack Pixel Platformer de Kenney."""
from functools import lru_cache
from math import sin
from pathlib import Path

import pygame

from entities.enemies import Enemy, EnemyState


@lru_cache(maxsize=6)
def load_frames(indices: tuple[int, ...]) -> tuple[pygame.Surface, ...]:
    path = Path(__file__).resolve().parents[2] / "assets" / "kenney" / "characters.png"
    sheet = pygame.image.load(path).convert_alpha()
    frames = []
    for index in indices:
        tile = sheet.subsurface((index % 9 * 24, index // 9 * 24, 24, 24))
        visible = tile.subsurface(tile.get_bounding_rect())
        frames.append(pygame.transform.scale_by(visible, 2))
    return tuple(frames)


class Creature(Enemy):
    def __init__(self, x: float, y: float, kind: str):
        super().__init__(x, y)
        self.kind = kind
        frames = {"bat": (24, 25, 26, 25), "crawler": (15, 16),
                  "wisp": (18, 19), "hopper": (13, 14)}
        self.frames = load_frames(frames[kind])
        self.flying = kind in ("bat", "wisp")
        self.animation_time = 0.0
        self.attack_windup = 0.32 if self.flying else 0.44
        self.attack_duration = self.attack_windup + 0.25
        self.flight_y = y
        if self.flying:
            self.gravity = 0
            self.speed = 130
            self.hp = self.max_hp = 25
            self.rect.size = (34, 24)
        else:
            self.speed = 45
            self.hp = self.max_hp = 75
            self.damage = 15
            self.rect.size = (32, 36)
        if kind == "hopper":
            self.speed = 105
            self.hp = self.max_hp = 40
            self.damage = 12
        self._update_rect()

    def _update_animation(self, dt: float) -> None:
        self.animation_time += dt

    def _steer_altitude(self, target_y: float) -> None:
        self.vy = max(-110, min(110, (target_y - self.y) * 4))

    def _do_patrol(self, dt: float) -> None:
        super()._do_patrol(dt)
        if self.flying:
            self._steer_altitude(self.flight_y + sin(self.animation_time * 4) * 14)

    def _do_chase(self, dt: float) -> None:
        if self.flying:
            dx = self.target.x - self.x
            direction = 1 if dx > 0 else -1
            self.facing_right = direction > 0
            clear = self._safe_direction(direction)
            self.vx = self.speed * direction if abs(dx) > 5 and clear else 0
            if not clear or abs(dx) > 75:
                self._steer_altitude(self.flight_y - 20)
            else:
                self._steer_altitude(min(self.target.y, self.flight_y + 106))
            return

        super()._do_chase(dt)
        if self.kind == "hopper" and self.state == EnemyState.CHASE and self.on_ground:
            self.vy = -330
            self.on_ground = False

    def draw(self, surface: pygame.Surface, camera_offset=(0, 0)) -> None:
        if not self.visible or not self.active:
            return
        fps = 12 if self.kind == "bat" else 5
        frame = self.frames[int(self.animation_time * fps) % len(self.frames)]
        center = self.rect.midbottom
        if self.state == EnemyState.ATTACK:
            direction = 1 if self.facing_right else -1
            if self.attack_elapsed < self.attack_windup:
                frame = pygame.transform.scale(frame, (frame.get_width() + 6, frame.get_height() - 6))
                frame.fill((255, 189, 123, 255), special_flags=pygame.BLEND_RGBA_MULT)
                center = (center[0] - 4 * direction, center[1])
                pygame.draw.circle(surface, (255, 191, 104),
                                   (self.rect.centerx - camera_offset[0], self.rect.top - 12 - camera_offset[1]), 4)
            else:
                recovery = 1 - (self.attack_elapsed - self.attack_windup) / 0.25
                center = (center[0] + int(11 * recovery) * direction, center[1])
                frame = pygame.transform.scale(frame, (frame.get_width() + 8, frame.get_height()))
        rect = frame.get_rect(midbottom=center)
        surface.blit(frame, rect.move(-camera_offset[0], -camera_offset[1]))
