"""
Configuration file containing global variables, settings, and physical parameters
for the Interactive Hand-Tracking Gallery.
"""

import pygame

# ==============================================================================
# WINDOW & PERFORMANCE SETTINGS
# ==============================================================================
DEFAULT_WIDTH = 1280
DEFAULT_HEIGHT = 720
TARGET_FPS = 60

# ==============================================================================
# WEBCAM & DETECTOR SETTINGS
# ==============================================================================
CAMERA_INDEX = 0          # Default camera index
CAMERA_WIDTH = 640        # Request resolution width from CV2
CAMERA_HEIGHT = 480       # Request resolution height from CV2
WEBCAM_MIRROR = True      # Mirror webcam image (intuitive for self-interaction)
BLUR_BACKGROUND = True    # Apply real-time blur to webcam background
DARK_MODE_ALPHA = 160     # Dim transparency overlay for the webcam feed (0-255)

# MediaPipe Hand Tracking parameters
MP_MAX_NUM_HANDS = 1
MP_MIN_DETECTION_CONFIDENCE = 0.5
MP_MIN_TRACKING_CONFIDENCE = 0.5

# ==============================================================================
# CORE PHYSICS & INTERACTION PARAMETERS
# ==============================================================================
# Physics constants that can be dynamically updated by sliders in real time
physics_settings = {
    # Hand landmark tracking low-pass filter alpha. Smaller = smoother but lags, Larger = faster but jitters.
    "smoothing_alpha": 0.15,
    
    # Force coefficient pulling cards towards the index finger cursor.
    "attraction_strength": 0.15,
    
    # Velocity friction coefficient (drag). Cards slow down when not pulled.
    "damping": 0.90,
    
    # Coefficient for the spring-like force when pulling.
    "spring_k": 0.08,
    
    # Repulsion force coefficient for card-to-card collisions.
    "collision_repulsion": 0.5,
    
    # Distance in pixels below which cards repel each other.
    "min_collision_dist": 220,
    
    # Scale increase factor when attracted/moving.
    "active_scale_factor": 1.15,
}

# Idle floating / drifting motion parameters
FLOAT_AMPLITUDE_X = 12.0  # Horizontal idle drift amplitude in pixels
FLOAT_AMPLITUDE_Y = 15.0  # Vertical idle drift amplitude in pixels
FLOAT_SPEED_X = 0.0015    # Speed factor for horizontal floating (sine frequency)
FLOAT_SPEED_Y = 0.0012    # Speed factor for vertical floating (sine frequency)
ROTATION_SPEED = 0.0005   # Idle rotation velocity factor

# Boundary containment spring force coefficient
BOUNDARY_MARGIN = 80      # Pixels from screen edges before bounce/containment force starts
BOUNDARY_FORCE = 0.3      # Strength of containment spring

# Hand presence/loss parameters
HAND_LOSS_TIMEOUT_FRAMES = 15  # Frames to wait before declaring tracking fully lost

# ==============================================================================
# VISUAL AESTHETICS & EFFECT SETTINGS
# ==============================================================================
ENABLE_SHADOWS = True     # Render soft drop shadows under cards
ENABLE_GLOW = True        # Render interactive neon outer glow borders
ENABLE_MOTION_BLUR = True # Render motion-blur trails for fast cards
MAX_SHADOW_OFFSET = 15     # Pixel offset of drop shadow (increases with card velocity/scale)
FADE_IN_SPEED = 5         # Opacity increment per frame during startup (0-255 scale)

# Curated, modern HSL-inspired palette for UI (represented in RGB)
COLOR_BG_DARK = (15, 15, 20)           # Very dark slate gray/blue
COLOR_GLOW_CURSOR = (0, 255, 200)      # Electric Mint Cyan
COLOR_GLOW_CARD_IDLE = (120, 80, 255)  # Neon Purple
COLOR_GLOW_CARD_ACTIVE = (255, 60, 140)# Hot Pink/Magenta
COLOR_SHADOW = (5, 5, 10)              # Soft dark shadow color
COLOR_TEXT_PRIMARY = (245, 245, 250)   # Crisp off-white
COLOR_TEXT_MUTED = (140, 145, 160)     # Muted grey
COLOR_SLIDER_TRACK = (40, 42, 54)      # Darker track background
COLOR_SLIDER_FILL = (0, 255, 200)      # Filled track color (Mint Cyan)
COLOR_SLIDER_KNOB = (255, 255, 255)    # Bright white knob

# ==============================================================================
# KEYBOARD SHORTCUTS
# ==============================================================================
KEY_EXIT = pygame.K_ESCAPE
KEY_FULLSCREEN = pygame.K_f
KEY_TOGGLE_MIRROR = pygame.K_m
KEY_TOGGLE_BLUR = pygame.K_b
KEY_RESET_CARDS = pygame.K_r
