"""
Entry point for the Interactive Hand-Tracking Gallery. Orchestrates the initialization,
the threaded webcam loop, physics updates, and the Pygame event processor.
"""

import os
import glob
import pygame
import sys
import random
from typing import List

# Import configuration
import config
from config import (
    DEFAULT_WIDTH,
    DEFAULT_HEIGHT,
    TARGET_FPS,
    KEY_EXIT,
    KEY_FULLSCREEN,
    KEY_TOGGLE_MIRROR,
    KEY_TOGGLE_BLUR,
    KEY_RESET_CARDS
)

from hand_tracker import HandTracker
from image_card import ImageCard
from physics import PhysicsEngine
from renderer import UIRenderer

def get_image_paths() -> List[str]:
    """
    Ensures that the image folder exists, scans it for PNG/JPG files,
    and returns a sorted list of absolute image paths.
    """
    project_dir = os.path.dirname(os.path.abspath(__file__))
    images_dir = os.path.join(project_dir, "images")
    
    # Automatically create the image directory if it does not exist
    if not os.path.exists(images_dir):
        os.makedirs(images_dir)
        print(f"[Info] Created missing images directory at: {images_dir}")
        
    # Search for common image file formats
    valid_extensions = ("*.png", "*.jpg", "*.jpeg", "*.bmp")
    image_paths = []
    for ext in valid_extensions:
        # Match case-insensitively on Windows
        image_paths.extend(glob.glob(os.path.join(images_dir, ext)))
        # Also support uppercase just in case
        image_paths.extend(glob.glob(os.path.join(images_dir, ext.upper())))
        
    # Deduplicate paths (e.g. from case-insensitive matches)
    image_paths = list(sorted(set(image_paths)))
    return image_paths

def main() -> None:
    """
    Main program setup and execution loop.
    """
    # 1. Initialize Pygame
    pygame.init()
    pygame.mixer.quit()  # Disable mixer if not needed to prevent audio delay issues
    
    # Configure main screen window
    screen_w = DEFAULT_WIDTH
    screen_h = DEFAULT_HEIGHT
    screen = pygame.display.set_mode((screen_w, screen_h), pygame.RESIZABLE)
    pygame.display.set_caption("Interactive Hand-Tracking Image Gallery")
    
    clock = pygame.time.Clock()
    
    # 2. Initialize Core Modules
    ui_renderer = UIRenderer(screen_w, screen_h)
    
    print("[Info] Initializing hand tracker...")
    tracker = HandTracker()
    tracker.start()
    
    # 3. Load Images & Create Gallery Cards
    img_paths = get_image_paths()
    print(f"[Info] Found {len(img_paths)} images in the images folder.")
    
    cards: List[ImageCard] = []
    
    # If no images, we will generate 6 procedural fallback cards for demonstration
    if len(img_paths) == 0:
        print("[Info] No images found. Generating 6 stylish procedural cards.")
        for idx in range(6):
            cards.append(ImageCard(f"procedural_card_{idx}.jpg", idx, screen_w, screen_h))
    else:
        for idx, path in enumerate(img_paths):
            cards.append(ImageCard(path, idx, screen_w, screen_h))
            
    is_fullscreen = False
    
    # 4. Main Event & Render Loop
    running = True
    while running:
        # Calculate delta time factor (dt = 1.0 at 60 FPS)
        # Prevents speed-ups/slow-downs when framerate varies
        raw_dt = clock.tick(TARGET_FPS)
        dt = raw_dt * 60.0 / 1000.0
        
        # Clamp dt to prevent massive physics jumps on lag spikes
        dt = min(2.0, dt)
        
        # --- Event Handling ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                
            elif event.type == pygame.VIDEORESIZE:
                if not is_fullscreen:
                    screen_w, screen_h = event.w, event.h
                    screen = pygame.display.set_mode((screen_w, screen_h), pygame.RESIZABLE)
                    ui_renderer.handle_resize(screen_w, screen_h)
                    
            elif event.type == pygame.KEYDOWN:
                if event.key == KEY_EXIT:
                    running = False
                    
                elif event.key == KEY_FULLSCREEN:
                    is_fullscreen = not is_fullscreen
                    if is_fullscreen:
                        # Enter full screen mode matching desktop size
                        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                        # Fetch the actual fullscreen resolution
                        screen_w, screen_h = screen.get_size()
                    else:
                        # Return to resizable windowed mode
                        screen_w = DEFAULT_WIDTH
                        screen_h = DEFAULT_HEIGHT
                        screen = pygame.display.set_mode((screen_w, screen_h), pygame.RESIZABLE)
                    ui_renderer.handle_resize(screen_w, screen_h)
                    
                elif event.key == KEY_TOGGLE_MIRROR:
                    config.WEBCAM_MIRROR = not config.WEBCAM_MIRROR
                    print(f"[Settings] Webcam Mirroring: {config.WEBCAM_MIRROR}")
                    
                elif event.key == KEY_TOGGLE_BLUR:
                    config.BLUR_BACKGROUND = not config.BLUR_BACKGROUND
                    print(f"[Settings] Background Blur: {config.BLUR_BACKGROUND}")
                    
                elif event.key == KEY_RESET_CARDS:
                    print("[Info] Resetting card positions...")
                    for idx, card in enumerate(cards):
                        margin = 150
                        # Scatter cards to new random coordinates
                        card.pos = (
                            float(random.randint(margin, screen_w - margin)),
                            float(random.randint(margin, screen_h - margin))
                        )
                        card.vel = (0.0, 0.0)
                        card.acc = (0.0, 0.0)
                        card.anchor_pos = card.pos
                        card.scale = card.base_scale
                        card.angle = card.idle_angle
                        card.alpha = 0  # Trigger smooth fade-in
                        
            # Pass clicks and motion events to the UI overlays
            ui_renderer.handle_event(event)

        # --- Tracking State Processing ---
        hand_detected, hand_pos, raw_frame = tracker.get_state(screen_w, screen_h, config.WEBCAM_MIRROR)
        
        # Determine tracking focus target
        if hand_detected:
            # Follow index finger coordinates
            target_pos = hand_pos
            hand_active = True
            is_hand_cursor = True
        else:
            # Fallback to mouse pointer if hand is not tracked
            mouse_x, mouse_y = pygame.mouse.get_pos()
            target_pos = (float(mouse_x), float(mouse_y))
            # Hand active remains True for mouse interaction (pulls cards to mouse cursor)
            # Only attract when mouse is inside window boundary
            hand_active = pygame.mouse.get_focused()
            is_hand_cursor = False

        # --- Physics Update ---
        PhysicsEngine.apply_physics(cards, target_pos, hand_active, screen_w, screen_h, dt)

        # --- Render Stage ---
        # 1. Background Feed
        ui_renderer.draw_background(screen, raw_frame)
        
        # 2. Draw Gallery Cards (Sorted by distance to camera so active/attracted cards sit on top)
        # This prevents cards under the finger from being hidden behind background cards
        sorted_cards = sorted(cards, key=lambda c: c.get_distance_to(target_pos), reverse=True)
        
        for card in sorted_cards:
            # An image card is active if target is active and finger is within magnetic attraction radius
            is_attracted = hand_active and (card.get_distance_to(target_pos) < 450.0)
            card.draw(screen, hand_active, is_attracted)

        # 3. Draw Telemetry & Glass UI Overlays
        fps = clock.get_fps()
        ui_renderer.draw_hud(screen, fps, hand_detected, tracker.camera_available)

        # 4. Draw pointer glow cursor
        if hand_active:
            ui_renderer.draw_cursor(screen, target_pos, is_hand_cursor)

        # Swap framebuffers
        pygame.display.flip()

    # --- Clean Exit ---
    print("[Info] Application shutting down. Releasing threads...")
    tracker.stop()
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
