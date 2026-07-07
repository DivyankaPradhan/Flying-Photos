"""
Handles Pygame window rendering, webcam background processing (optimized bokeh blur),
custom cursor effects, HUD text overlays, and interactive glassmorphic UI controls.
"""

import cv2
import numpy as np
import pygame
from typing import Tuple, Optional, List
import config
from config import (
    COLOR_BG_DARK,
    COLOR_GLOW_CURSOR,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_MUTED,
    COLOR_SLIDER_TRACK,
    COLOR_SLIDER_FILL,
    COLOR_SLIDER_KNOB,
    DARK_MODE_ALPHA,
    physics_settings
)
from utils import cv_frame_to_pygame_surface

class Slider:
    """
    A custom interactive slider with glassmorphic visuals and smooth knob dragging.
    Used for tuning physics and tracking parameters in real time.
    """
    def __init__(
        self, 
        x: int, 
        y: int, 
        w: int, 
        h: int, 
        min_val: float, 
        max_val: float, 
        initial_val: float, 
        label: str
    ) -> None:
        self.rect: pygame.Rect = pygame.Rect(x, y, w, h)
        self.min_val: float = min_val
        self.max_val: float = max_val
        self.value: float = initial_val
        self.label: str = label
        
        self.is_dragging: bool = False
        
        # Geometry constants
        self.track_height = 8
        self.knob_radius = 12
        
    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Updates the slider dragging state based on mouse inputs.
        Returns True if the value was modified.
        """
        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1: # Left click
                # Check collision with slider knob or track (with some padding)
                mouse_pos = event.pos
                knob_x = self.rect.x + int((self.value - self.min_val) / (self.max_val - self.min_val) * self.rect.width)
                knob_center = (knob_x, self.rect.centery)
                dist = np.hypot(mouse_pos[0] - knob_center[0], mouse_pos[1] - knob_center[1])
                
                # Check click on knob or clicking anywhere on track
                if dist <= self.knob_radius * 1.5 or self.rect.inflate(0, 10).collidepoint(mouse_pos):
                    self.is_dragging = True
                    self._update_value_from_pos(mouse_pos[0])
                    return True
                    
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                self.is_dragging = False
                
        elif event.type == pygame.MOUSEMOTION:
            if self.is_dragging:
                self._update_value_from_pos(event.pos[0])
                return True
                
        return False

    def _update_value_from_pos(self, mouse_x: int) -> None:
        """
        Calculates slider value based on mouse horizontal coordinate.
        """
        pct = (mouse_x - self.rect.x) / self.rect.width
        pct = max(0.0, min(1.0, pct))
        self.value = self.min_val + pct * (self.max_val - self.min_val)

    def draw(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        """
        Draws the slider using beautiful vector graphics.
        """
        # Draw slider label & current value
        label_surf = font.render(f"{self.label}: {self.value:.2f}", True, COLOR_TEXT_PRIMARY)
        screen.blit(label_surf, (self.rect.x, self.rect.y - 20))
        
        # Track rect
        track_rect = pygame.Rect(
            self.rect.x, 
            self.rect.centery - self.track_height // 2, 
            self.rect.width, 
            self.track_height
        )
        
        # Draw background track (rounded capsule)
        pygame.draw.rect(screen, COLOR_SLIDER_TRACK, track_rect, border_radius=4)
        
        # Fill track up to the current value
        knob_x = self.rect.x + int((self.value - self.min_val) / (self.max_val - self.min_val) * self.rect.width)
        fill_width = knob_x - self.rect.x
        if fill_width > 0:
            fill_rect = pygame.Rect(
                self.rect.x, 
                self.rect.centery - self.track_height // 2, 
                fill_width, 
                self.track_height
            )
            pygame.draw.rect(screen, COLOR_SLIDER_FILL, fill_rect, border_radius=4)
            
        # Draw glowing knob
        knob_center = (knob_x, self.rect.centery)
        # Glow ring around knob when dragging
        if self.is_dragging:
            pygame.draw.circle(screen, (*COLOR_SLIDER_FILL, 80), knob_center, self.knob_radius + 4)
        pygame.draw.circle(screen, COLOR_SLIDER_KNOB, knob_center, self.knob_radius)
        # Knob inner detail (mint color)
        pygame.draw.circle(screen, COLOR_SLIDER_FILL, knob_center, self.knob_radius - 6)


class UIRenderer:
    """
    Manages drawing operations for Pygame window frames, backdrops, sliders,
    custom pointer trails, and telemetry.
    """
    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        
        # Initialize fonts
        pygame.font.init()
        self.font_main = pygame.font.SysFont("Outfit", 20)
        self.font_title = pygame.font.SysFont("Outfit", 28, bold=True)
        # Fallback fonts
        if self.font_main.get_height() == 0:
            self.font_main = pygame.font.Font(None, 22)
        if self.font_title.get_height() == 0:
            self.font_title = pygame.font.Font(None, 30)

        # Initialize sliders (relative to window bottom-left side)
        self.sliders: List[Slider] = [
            Slider(40, self.height - 130, 240, 30, 0.02, 0.40, physics_settings["smoothing_alpha"], "Smoothing (Alpha)"),
            Slider(40, self.height - 70, 240, 30, 0.05, 0.35, physics_settings["attraction_strength"], "Attraction Force")
        ]
        
    def handle_resize(self, width: int, height: int) -> None:
        """
        Adjusts layout dimensions and updates sliders position upon window resize.
        """
        self.width = width
        self.height = height
        
        # Relocate sliders based on new height
        self.sliders[0].rect.y = self.height - 130
        self.sliders[1].rect.y = self.height - 70

    def handle_event(self, event: pygame.event.Event) -> None:
        """
        Passes events to UI widgets and updates config dictionary on modification.
        """
        for slider in self.sliders:
            if slider.handle_event(event):
                # Sync slider values back to the shared physics settings dictionary
                if slider.label.startswith("Smoothing"):
                    physics_settings["smoothing_alpha"] = slider.value
                elif slider.label.startswith("Attraction"):
                    physics_settings["attraction_strength"] = slider.value

    def draw_background(self, screen: pygame.Surface, cv_frame: Optional[np.ndarray]) -> None:
        """
        Renders the camera background feed or fallback dark space.
        If camera is present, applies an optimized low-overhead bokeh blur.
        """
        screen_w, screen_h = screen.get_size()
        
        if cv_frame is not None:
            # 1. Background Image Processing
            if config.BLUR_BACKGROUND:
                # Optimized Bokeh Blur Technique:
                # Downscale the high-res webcam frame to a tiny size (speed up CV processing)
                tiny_frame = cv2.resize(cv_frame, (160, 120), interpolation=cv2.INTER_LINEAR)
                # Apply cheap box/median filter blur on the smaller matrix
                blurred_tiny = cv2.blur(tiny_frame, (15, 15))
                # Convert tiny blurred frame to pygame surface
                tiny_surf = cv_frame_to_pygame_surface(blurred_tiny, 160, 120, mirror=config.WEBCAM_MIRROR)
                # Let Pygame upscale it smoothly to fullscreen (excellent performance, gorgeous output!)
                pygame.transform.scale(tiny_surf, (screen_w, screen_h), screen)
            else:
                # Draw standard mirrored webcam feed
                cam_surf = cv_frame_to_pygame_surface(cv_frame, screen_w, screen_h, mirror=config.WEBCAM_MIRROR)
                screen.blit(cam_surf, (0, 0))
                
            # 2. Apply dimming overlay for better card readability
            dim_overlay = pygame.Surface((screen_w, screen_h), pygame.SRCALPHA)
            dim_overlay.fill((15, 15, 22, DARK_MODE_ALPHA))
            screen.blit(dim_overlay, (0, 0))
        else:
            # Fallback beautiful digital dark canvas
            screen.fill(COLOR_BG_DARK)
            # Add simple aesthetic grid lines
            grid_spacing = 60
            for x in range(0, screen_w, grid_spacing):
                pygame.draw.line(screen, (30, 32, 44), (x, 0), (x, screen_h), 1)
            for y in range(0, screen_h, grid_spacing):
                pygame.draw.line(screen, (30, 32, 44), (0, y), (screen_w, y), 1)

    def draw_hud(self, screen: pygame.Surface, fps: float, hand_active: bool, camera_available: bool) -> None:
        """
        Draws glassmorphic information overlays, sliders, and keybinding cheat-sheets.
        """
        # --- Glassmorphic UI Panel Background (bottom left corner) ---
        panel_rect = pygame.Rect(20, self.height - 185, 280, 165)
        # 1. Panel drop shadow
        panel_shadow = pygame.Rect(panel_rect.x + 3, panel_rect.y + 3, panel_rect.width, panel_rect.height)
        pygame.draw.rect(screen, (5, 5, 8, 120), panel_shadow, border_radius=16)
        # 2. Panel body (semi-transparent slate)
        pygame.draw.rect(screen, (24, 25, 34, 190), panel_rect, border_radius=16)
        # 3. Glassmorphic white highlight border
        pygame.draw.rect(screen, (255, 255, 255, 30), panel_rect, width=1, border_radius=16)
        
        # --- Render Sliders ---
        for slider in self.sliders:
            slider.draw(screen, self.font_main)

        # --- Status Header (inside panel) ---
        status_text = "Hand Active" if hand_active else "Searching for Hand..."
        status_color = COLOR_GLOW_CURSOR if hand_active else COLOR_TEXT_MUTED
        status_surf = self.font_main.render(status_text, True, status_color)
        screen.blit(status_surf, (40, self.height - 170))

        # --- Performance telemetry info (top-right corner) ---
        info_panel = pygame.Surface((180, 75), pygame.SRCALPHA)
        info_panel.fill((20, 20, 28, 140))
        pygame.draw.rect(info_panel, (255, 255, 255, 20), (0, 0, 180, 75), width=1, border_radius=12)
        
        # Text rendering
        fps_surf = self.font_main.render(f"FPS: {int(fps)}", True, (0, 255, 150))
        control_mode = "Webcam Mode" if camera_available else "Mouse Fallback"
        mode_surf = self.font_main.render(control_mode, True, COLOR_TEXT_PRIMARY)
        
        info_panel.blit(fps_surf, (15, 12))
        info_panel.blit(mode_surf, (15, 40))
        screen.blit(info_panel, (self.width - 200, 20))

        # --- Keyboard Control Cheat-Sheet (bottom-right corner) ---
        help_panel = pygame.Surface((280, 115), pygame.SRCALPHA)
        help_panel.fill((20, 20, 28, 140))
        pygame.draw.rect(help_panel, (255, 255, 255, 20), (0, 0, 280, 115), width=1, border_radius=12)
        
        shortcuts = [
            "[ESC] Exit App",
            "[F]   Toggle Fullscreen",
            "[M]   Toggle Webcam Mirroring",
            "[B]   Toggle Background Blur",
            "[R]   Reset Cards Scatter"
        ]
        
        for idx, shortcut in enumerate(shortcuts):
            shortcut_surf = self.font_main.render(shortcut, True, COLOR_TEXT_MUTED)
            help_panel.blit(shortcut_surf, (15, 10 + idx * 20))
            
        screen.blit(help_panel, (self.width - 300, self.height - 135))

    def draw_cursor(self, screen: pygame.Surface, cursor_pos: Tuple[float, float], is_hand: bool) -> None:
        """
        Draws an organic, glowing cursor at the tracked pointer location.
        """
        cx, cy = int(cursor_pos[0]), int(cursor_pos[1])
        
        # Draw outer neon glowing ring
        glow_surf = pygame.Surface((60, 60), pygame.SRCALPHA)
        # Ring details (semi-transparent mint)
        pygame.draw.circle(glow_surf, (*COLOR_GLOW_CURSOR, 80), (30, 30), 22, width=3)
        pygame.draw.circle(glow_surf, (*COLOR_GLOW_CURSOR, 40), (30, 30), 27, width=2)
        screen.blit(glow_surf, (cx - 30, cy - 30))
        
        # Draw central cursor core (solid white)
        pygame.draw.circle(screen, (255, 255, 255), (cx, cy), 7)
        # Small inner dot (mint)
        pygame.draw.circle(screen, COLOR_GLOW_CURSOR, (cx, cy), 3)
        
        # Add index-finger locator text if in Hand tracking mode
        if is_hand:
            lbl_surf = self.font_main.render("FINGERTIP", True, COLOR_GLOW_CURSOR)
            screen.blit(lbl_surf, (cx + 15, cy - 8))
