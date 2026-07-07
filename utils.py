"""
Utility functions and helper classes for coordinate mapping, mathematical filtering,
and advanced real-time Pygame surface effects (blur, drop shadows, glow).
"""

import cv2
import numpy as np
import pygame
from typing import Tuple, Optional

class EMAFilter:
    """
    Exponential Moving Average (EMA) filter for 2D coordinates.
    Used to smooth tracking data and eliminate high-frequency jitter.
    """
    def __init__(self, alpha: float = 0.15) -> None:
        self.alpha: float = alpha
        self.current_val: Optional[Tuple[float, float]] = None

    def update(self, val: Tuple[float, float]) -> Tuple[float, float]:
        """
        Updates the filter with a new raw measurement and returns the smoothed value.
        """
        if self.current_val is None:
            self.current_val = val
        else:
            self.current_val = (
                self.alpha * val[0] + (1.0 - self.alpha) * self.current_val[0],
                self.alpha * val[1] + (1.0 - self.alpha) * self.current_val[1],
            )
        return self.current_val

    def reset(self) -> None:
        """
        Resets the filter state (e.g. when tracking is lost).
        """
        self.current_val = None


def map_camera_to_screen(
    norm_x: float, 
    norm_y: float, 
    screen_w: int, 
    screen_h: int, 
    mirror: bool = True
) -> Tuple[float, float]:
    """
    Maps normalized coordinates (0.0 to 1.0 from MediaPipe) to screen coordinates,
    handling webcam mirroring if enabled.
    """
    if mirror:
        norm_x = 1.0 - norm_x
        
    return norm_x * screen_w, norm_y * screen_h


def blur_surface(surface: pygame.Surface, radius: int) -> pygame.Surface:
    """
    Applies a fast, high-quality Gaussian blur to a Pygame Surface using OpenCV.
    Maintains transparency (alpha channel) perfectly.
    """
    if radius <= 0:
        return surface

    width, height = surface.get_size()
    
    # 1. Convert Pygame surface to raw RGBA buffer
    surface_bytes = pygame.image.tobytes(surface, "RGBA")
    
    # 2. Re-create as NumPy array (height, width, 4 channels)
    raw_array = np.frombuffer(surface_bytes, dtype=np.uint8)
    img = raw_array.reshape((height, width, 4))
    
    # 3. Apply OpenCV Gaussian Blur
    # Kernel size must be positive and odd
    ksize = radius * 2 + 1
    blurred_img = cv2.GaussianBlur(img, (ksize, ksize), 0)
    
    # 4. Convert back to Pygame Surface
    blurred_surface = pygame.image.frombytes(
        blurred_img.tobytes(), (width, height), "RGBA"
    )
    return blurred_surface


def create_shadow_surface(
    width: int, 
    height: int, 
    corner_radius: int = 15, 
    blur_radius: int = 15,
    opacity: int = 140
) -> pygame.Surface:
    """
    Generates a soft, premium drop-shadow surface that matches a rounded card.
    The returned surface is larger than the card to accommodate the blur spread.
    """
    # Padding ensures the blur doesn't get clipped at the edges
    padding = blur_radius * 2
    surf_w = width + padding * 2
    surf_h = height + padding * 2
    
    # Create transparent canvas
    shadow_canvas = pygame.Surface((surf_w, surf_h), pygame.SRCALPHA)
    
    # Draw dark shadow shape in the center
    shadow_rect = pygame.Rect(padding, padding, width, height)
    shadow_color = (0, 0, 0, opacity)
    
    pygame.draw.rect(
        shadow_canvas, 
        shadow_color, 
        shadow_rect, 
        border_radius=corner_radius
    )
    
    # Blur it to make it soft
    return blur_surface(shadow_canvas, blur_radius)


def create_glow_surface(
    width: int, 
    height: int, 
    color: Tuple[int, int, int], 
    glow_thickness: int = 4, 
    blur_radius: int = 20, 
    corner_radius: int = 15
) -> pygame.Surface:
    """
    Generates a beautiful outer glowing border for the card.
    Perfect for making active/attracted cards pop with dynamic neon colors.
    """
    padding = blur_radius * 2
    surf_w = width + padding * 2
    surf_h = height + padding * 2
    
    # Create transparent canvas
    glow_canvas = pygame.Surface((surf_w, surf_h), pygame.SRCALPHA)
    
    # Draw a thick outline that will become the glow
    glow_rect = pygame.Rect(padding, padding, width, height)
    
    # Draw filled rectangle first, then we can mask or just draw a thick border
    # A thick border creates a hollow glow around the outer edges
    pygame.draw.rect(
        glow_canvas, 
        (*color, 255), 
        glow_rect, 
        width=glow_thickness, 
        border_radius=corner_radius
    )
    
    # Blur to create the soft radiating neon light
    return blur_surface(glow_canvas, blur_radius)


def cv_frame_to_pygame_surface(
    frame: np.ndarray, 
    target_w: int, 
    target_h: int, 
    mirror: bool = True
) -> pygame.Surface:
    """
    Converts an OpenCV BGR frame to a Pygame RGB surface, resized and mirrored.
    """
    # OpenCV uses BGR, Pygame uses RGB
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    if mirror:
        frame_rgb = cv2.flip(frame_rgb, 1)
        
    # Resize frame to target dimensions using bilinear interpolation
    frame_resized = cv2.resize(frame_rgb, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
    
    # Convert numpy array to pygame surface
    surface = pygame.surfarray.make_surface(np.transpose(frame_resized, (1, 0, 2)))
    return surface
