"""
Defines the ImageCard class representing a floating, physics-enabled image gallery card,
including optimized shadow, glow, and transformations rendering.
"""

import os
import random
import math
import pygame
from typing import Tuple, Optional
from config import (
    ENABLE_SHADOWS,
    ENABLE_GLOW,
    ENABLE_MOTION_BLUR,
    MAX_SHADOW_OFFSET,
    FADE_IN_SPEED,
    COLOR_GLOW_CARD_IDLE,
    COLOR_GLOW_CARD_ACTIVE
)
from utils import create_shadow_surface, create_glow_surface

class ImageCard:
    """
    A gallery card containing an image, its physics state, and methods to render
    itself with drop shadows, neon glow, scaling, rotation, and fade-in animations.
    """
    def __init__(self, image_path: str, index: int, screen_w: int, screen_h: int) -> None:
        self.image_path: str = image_path
        self.filename: str = os.path.basename(image_path)
        self.index: int = index
        
        # Load image with fallback to procedural generation
        self.original_image: pygame.Surface = self._load_image_with_fallback()
        self.orig_w, self.orig_h = self.original_image.get_size()
        
        # Target design size (e.g. max 220px on the longest side)
        target_max_side = 220
        aspect_ratio = self.orig_w / self.orig_h
        if self.orig_w > self.orig_h:
            card_w = target_max_side
            card_h = int(target_max_side / aspect_ratio)
        else:
            card_h = target_max_side
            card_w = int(target_max_side * aspect_ratio)
            
        # Scale original image to target base size
        self.original_image = pygame.transform.smoothscale(self.original_image, (card_w, card_h))
        self.width, self.height = card_w, card_h
        
        # Physics state
        # Place cards randomly on screen with a margin
        margin = 150
        self.pos: Tuple[float, float] = (
            float(random.randint(margin, screen_w - margin)),
            float(random.randint(margin, screen_h - margin))
        )
        self.vel: Tuple[float, float] = (0.0, 0.0)
        self.acc: Tuple[float, float] = (0.0, 0.0)
        
        # Idle drift properties
        self.anchor_pos: Tuple[float, float] = self.pos
        self.float_tick: float = random.uniform(0.0, 1000.0)
        self.seed_x: float = random.uniform(0.0, 2.0 * math.pi)
        self.seed_y: float = random.uniform(0.0, 2.0 * math.pi)
        
        # Scale and rotation properties
        self.base_scale: float = random.uniform(0.9, 1.1)
        self.scale: float = self.base_scale
        self.target_scale: float = self.base_scale
        
        self.idle_angle: float = random.uniform(-12.0, 12.0)
        self.angle: float = self.idle_angle
        self.target_angle: float = self.idle_angle
        
        # Opacity / Fade-in animation
        self.alpha: int = 0  # Start fully transparent
        
        # Rect for collision checking
        self.rect: pygame.Rect = pygame.Rect(
            self.pos[0] - self.width / 2,
            self.pos[1] - self.height / 2,
            self.width,
            self.height
        )
        
        # Pre-generate shadow and glow templates at base size (optimization)
        self.shadow_blur = 15
        self.shadow_template: pygame.Surface = create_shadow_surface(
            self.width, self.height, corner_radius=12, blur_radius=self.shadow_blur, opacity=160
        )
        
        self.glow_blur = 18
        self.glow_thickness = 4
        self.glow_idle_template: pygame.Surface = create_glow_surface(
            self.width, self.height, COLOR_GLOW_CARD_IDLE, 
            glow_thickness=self.glow_thickness, blur_radius=self.glow_blur, corner_radius=12
        )
        self.glow_active_template: pygame.Surface = create_glow_surface(
            self.width, self.height, COLOR_GLOW_CARD_ACTIVE, 
            glow_thickness=self.glow_thickness, blur_radius=self.glow_blur, corner_radius=12
        )
        
    def _load_image_with_fallback(self) -> pygame.Surface:
        """
        Loads the image from path. If loading fails, generates a premium gradient card.
        """
        if os.path.exists(self.image_path):
            try:
                # Load using pygame.image
                img = pygame.image.load(self.image_path).convert_alpha()
                return img
            except Exception as e:
                print(f"[Warning] Failed to load image {self.image_path}: {e}. Creating fallback.")
                
        # Fallback card generation
        fallback_w, fallback_h = 220, 220
        fallback_surf = pygame.Surface((fallback_w, fallback_h), pygame.SRCALPHA)
        
        # Procedurally generate a stylish gradient
        color_start = (random.randint(40, 80), random.randint(40, 80), random.randint(180, 240))
        color_end = (random.randint(140, 200), random.randint(30, 80), random.randint(140, 200))
        
        for y in range(fallback_h):
            ratio = y / fallback_h
            r = int(color_start[0] * (1.0 - ratio) + color_end[0] * ratio)
            g = int(color_start[1] * (1.0 - ratio) + color_end[1] * ratio)
            b = int(color_start[2] * (1.0 - ratio) + color_end[2] * ratio)
            pygame.draw.line(fallback_surf, (r, g, b), (0, y), (fallback_w, y))
            
        # Draw a beautiful glassmorphic inner border
        pygame.draw.rect(fallback_surf, (255, 255, 255, 60), (0, 0, fallback_w, fallback_h), width=2, border_radius=12)
        
        # Add stylish card labeling/index
        pygame.font.init()
        font = pygame.font.SysFont("Outfit", 26, bold=True)
        # Fallback to default system font if Outfit is unavailable
        if font is None or font.get_height() == 0:
            font = pygame.font.Font(None, 28)
            
        text_surf = font.render(f"IMG {self.index + 1}", True, (255, 255, 255))
        text_rect = text_surf.get_rect(center=(fallback_w // 2, fallback_h // 2))
        fallback_surf.blit(text_surf, text_rect)
        
        # Add filename label at bottom
        sub_font = pygame.font.SysFont("Outfit", 12)
        if sub_font is None or sub_font.get_height() == 0:
            sub_font = pygame.font.Font(None, 16)
        label_surf = sub_font.render(self.filename[:20], True, (255, 255, 255, 180))
        label_rect = label_surf.get_rect(center=(fallback_w // 2, fallback_h - 20))
        fallback_surf.blit(label_surf, label_rect)
        
        return fallback_surf

    def draw(self, screen: pygame.Surface, hand_active: bool, is_attracted: bool) -> None:
        """
        Draws the card along with its effects (shadow, glow) using double-precision rotozoom scaling.
        """
        # Handle fade-in opacity update
        if self.alpha < 255:
            self.alpha = min(255, self.alpha + FADE_IN_SPEED)

        # Update base Pygame rectangle representing current position & size
        # We need this for collision calculations
        self.rect.width = int(self.width * self.scale)
        self.rect.height = int(self.height * self.scale)
        self.rect.center = (int(self.pos[0]), int(self.pos[1]))

        # Calculate rotation and scale transformations combined via rotozoom (fully anti-aliased)
        # Note: pygame.transform.rotozoom uses filtering to prevent aliasing.
        transformed_image = pygame.transform.rotozoom(self.original_image, self.angle, self.scale)
        
        # Apply current alpha for fade-in
        if self.alpha < 255:
            transformed_image.set_alpha(self.alpha)
            
        dest_rect = transformed_image.get_rect(center=self.rect.center)

        # 1. Draw Drop Shadow (rendered first underneath)
        if ENABLE_SHADOWS:
            # Drop shadow offset increases slightly when card is lifted/scaled up
            vel_mag = math.hypot(self.vel[0], self.vel[1])
            offset_factor = min(1.0, vel_mag / 20.0 + (self.scale - self.base_scale) / 0.15)
            offset_x = int(MAX_SHADOW_OFFSET * (0.4 + 0.6 * offset_factor))
            offset_y = int(MAX_SHADOW_OFFSET * (0.5 + 0.5 * offset_factor))
            
            # Scale and rotate the shadow template
            transformed_shadow = pygame.transform.rotozoom(self.shadow_template, self.angle, self.scale)
            if self.alpha < 255:
                transformed_shadow.set_alpha(int(self.alpha * 0.8))
                
            shadow_dest = transformed_shadow.get_rect(
                center=(self.rect.center[0] + offset_x, self.rect.center[1] + offset_y)
            )
            screen.blit(transformed_shadow, shadow_dest)

        # 2. Draw Glowing Border (rendered between shadow and image)
        if ENABLE_GLOW:
            # Selection of active (pink) or idle (purple) glow based on attraction status
            glow_surf = self.glow_active_template if is_attracted else self.glow_idle_template
            
            transformed_glow = pygame.transform.rotozoom(glow_surf, self.angle, self.scale)
            
            # Subtle pulse to glow alpha
            pulse = math.sin(self.float_tick * 0.05) * 20
            target_glow_alpha = int(self.alpha * (0.85 if is_attracted else 0.5)) + int(pulse)
            target_glow_alpha = max(0, min(255, target_glow_alpha))
            
            transformed_glow.set_alpha(target_glow_alpha)
            
            glow_dest = transformed_glow.get_rect(center=self.rect.center)
            screen.blit(transformed_glow, glow_dest)

        # 3. Draw Motion Blur Trails (if enabled and velocity is high)
        if ENABLE_MOTION_BLUR:
            vel_mag = math.hypot(self.vel[0], self.vel[1])
            if vel_mag > 4.0:
                # Render 1 or 2 trailing ghost cards offset behind velocity vector
                trail_count = 2 if vel_mag > 9.0 else 1
                for i in range(1, trail_count + 1):
                    # Position offset gets larger with velocity
                    trail_offset = -0.4 * i
                    trail_pos_x = self.pos[0] + self.vel[0] * trail_offset
                    trail_pos_y = self.pos[1] + self.vel[1] * trail_offset
                    
                    # Create trail dest rect
                    trail_dest = transformed_image.get_rect(center=(int(trail_pos_x), int(trail_pos_y)))
                    
                    # Set faded transparency for the trail
                    trail_alpha = int(self.alpha * (0.35 / i))
                    transformed_image.set_alpha(trail_alpha)
                    
                    screen.blit(transformed_image, trail_dest)
                    
                # Restore original card alpha
                transformed_image.set_alpha(self.alpha)

        # 4. Draw Actual Image Card
        screen.blit(transformed_image, dest_rect)
        
    def get_distance_to(self, point: Tuple[float, float]) -> float:
        """
        Returns Euclidean distance from card center to a given target coordinate point.
        """
        return math.hypot(self.pos[0] - point[0], self.pos[1] - point[1])
