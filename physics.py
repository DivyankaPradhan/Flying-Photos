"""
Physics engine responsible for spring-based hand attraction, card collisions,
screen boundary containment, and idle floating/drifting animations.
"""

import math
import random
import numpy as np
from typing import List, Tuple
from config import (
    physics_settings,
    FLOAT_AMPLITUDE_X,
    FLOAT_AMPLITUDE_Y,
    FLOAT_SPEED_X,
    FLOAT_SPEED_Y,
    ROTATION_SPEED,
    BOUNDARY_MARGIN,
    BOUNDARY_FORCE
)

class PhysicsEngine:
    """
    Manages physical forces, velocities, collisions, and animations for a set of image cards.
    """
    @staticmethod
    def apply_physics(
        cards: List, 
        target_pos: Tuple[float, float], 
        hand_active: bool, 
        screen_w: int, 
        screen_h: int,
        dt: float = 1.0
    ) -> None:
        """
        Updates the positions, velocities, rotations, and scales of all cards
        based on attraction, collisions, boundaries, and idle floating.
        
        Args:
            cards: List of ImageCard objects.
            target_pos: (x, y) coordinates of the tracking target (e.g. index fingertip or mouse).
            hand_active: True if the hand/mouse is currently active and tracking.
            screen_w: Screen width.
            screen_h: Screen height.
            dt: Delta time factor (defaults to 1.0 for consistent frame-rate-independent stepping).
        """
        # Fetch current dynamic settings
        k = physics_settings["spring_k"]
        c = physics_settings["damping"]
        attr_strength = physics_settings["attraction_strength"]
        active_scale = physics_settings["active_scale_factor"]
        repulsion_strength = physics_settings["collision_repulsion"]
        min_collision_dist = physics_settings["min_collision_dist"]

        target_v = np.array(target_pos, dtype=np.float32)

        # 1. Update individual card forces (Attraction, Idle Drift, Boundaries)
        for card in cards:
            pos = np.array(card.pos, dtype=np.float32)
            vel = np.array(card.vel, dtype=np.float32)
            acc = np.zeros(2, dtype=np.float32)

            # Calculate distance to target
            dist_vec = target_v - pos
            dist = np.linalg.norm(dist_vec)

            # --- Hand Attraction ---
            is_attracted = False
            if hand_active:
                # We define an attraction radius or let it pull from anywhere with a falloff.
                # Standard spring force: pull force increases with distance.
                # We use a soft falloff so distant cards aren't violently jerked, or simple linear.
                # A good magnetic effect: attraction force is proportional to distance up to a limit.
                # We'll use a soft threshold: cards closer than 400px get pulled strongly, others get pulled gently.
                attraction_radius = 450.0
                if dist < attraction_radius:
                    is_attracted = True
                    # Spring acceleration: F = -k * dx
                    # Normalizing the spring force
                    spring_force = k * dist_vec
                    acc += spring_force * attr_strength
                    
                    # Smoothly scale up the card when active/near finger
                    scale_intensity = 1.0 - (dist / attraction_radius) # 0 to 1
                    target_scale = card.base_scale * (1.0 + (active_scale - 1.0) * scale_intensity)
                    card.target_scale = target_scale
                    
                    # Add subtle rotation towards index finger (lean in direction of motion)
                    target_angle = math.atan2(dist_vec[1], dist_vec[0]) * 5.0  # Subtle tilt
                    card.target_angle = target_angle
                else:
                    card.target_scale = card.base_scale
                    card.target_angle = card.idle_angle

            if not is_attracted:
                card.target_scale = card.base_scale
                card.target_angle = card.idle_angle

            # --- Idle Drift (Soft floating wave) ---
            # Create a smooth organic float using sine/cosine on time ticks
            ticks = card.float_tick
            card.float_tick += dt
            
            idle_dx = math.sin(ticks * FLOAT_SPEED_X + card.seed_x) * FLOAT_AMPLITUDE_X
            idle_dy = math.cos(ticks * FLOAT_SPEED_Y + card.seed_y) * FLOAT_AMPLITUDE_Y
            
            # Blend idle drift into target position
            idle_target = np.array([card.anchor_pos[0] + idle_dx, card.anchor_pos[1] + idle_dy], dtype=np.float32)
            
            if not is_attracted:
                # If not attracted, card spring-returns to its floating idle anchor
                return_vec = idle_target - pos
                acc += return_vec * 0.02 # Gentle return spring force
                
                # Slow slow idle self-rotation
                card.angle += ROTATION_SPEED * math.sin(ticks * 0.01) * dt

            # --- Screen Boundary Containment ---
            # Apply soft boundary forces if the card wanders too close to edges
            card_half_w = card.rect.width / 2
            card_half_h = card.rect.height / 2
            
            # Left boundary
            if pos[0] < BOUNDARY_MARGIN + card_half_w:
                acc[0] += BOUNDARY_FORCE * ((BOUNDARY_MARGIN + card_half_w) - pos[0])
            # Right boundary
            elif pos[0] > screen_w - BOUNDARY_MARGIN - card_half_w:
                acc[0] -= BOUNDARY_FORCE * (pos[0] - (screen_w - BOUNDARY_MARGIN - card_half_w))
                
            # Top boundary
            if pos[1] < BOUNDARY_MARGIN + card_half_h:
                acc[1] += BOUNDARY_FORCE * ((BOUNDARY_MARGIN + card_half_h) - pos[1])
            # Bottom boundary
            elif pos[1] > screen_h - BOUNDARY_MARGIN - card_half_h:
                acc[1] -= BOUNDARY_FORCE * (pos[1] - (screen_h - BOUNDARY_MARGIN - card_half_h))

            # Store computed acceleration
            card.acc = acc

        # 2. Card-to-Card Collisions (Repulsion)
        # Compare every card with every other card to apply separation forces
        for i in range(len(cards)):
            card_i = cards[i]
            pos_i = np.array(card_i.pos, dtype=np.float32)
            
            for j in range(i + 1, len(cards)):
                card_j = cards[j]
                pos_j = np.array(card_j.pos, dtype=np.float32)
                
                diff = pos_i - pos_j
                dist = np.linalg.norm(diff)
                
                # Prevent divide by zero if stacked exactly
                if dist == 0:
                    diff = np.array([random.uniform(-1, 1), random.uniform(-1, 1)], dtype=np.float32)
                    dist = np.linalg.norm(diff)
                    
                if dist < min_collision_dist:
                    # Calculate overlap percentage
                    overlap_ratio = 1.0 - (dist / min_collision_dist)
                    
                    # Push force is stronger when cards are closer
                    repel_force = (diff / dist) * overlap_ratio * repulsion_strength * 12.0
                    
                    # Apply push to both cards in opposite directions
                    card_i.acc += repel_force
                    card_j.acc -= repel_force

        # 3. Integrate Velocity & Position (Euler-Cromer)
        for card in cards:
            vel = np.array(card.vel, dtype=np.float32)
            pos = np.array(card.pos, dtype=np.float32)
            
            # v = v + a * dt
            vel += card.acc * dt
            
            # Apply friction damping
            vel *= c
            
            # p = p + v * dt
            pos += vel * dt
            
            card.vel = (vel[0], vel[1])
            card.pos = (pos[0], pos[1])
            
            # Smooth scale interpolation (easing)
            card.scale += (card.target_scale - card.scale) * 0.1 * dt
            
            # Smooth rotation interpolation towards target angle
            angle_diff = card.target_angle - card.angle
            card.angle += angle_diff * 0.05 * dt
            
            # If not attracted, slowly update the anchor position towards current position 
            # to make sure the drift is relative to its resting zone.
            if not hand_active:
                card.anchor_pos = (
                    card.anchor_pos[0] + (card.pos[0] - card.anchor_pos[0]) * 0.005 * dt,
                    card.anchor_pos[1] + (card.pos[1] - card.anchor_pos[1]) * 0.005 * dt,
                )
            else:
                # When hand is active, drift anchors slowly adapt to drag positions
                card.anchor_pos = (
                    card.anchor_pos[0] + (card.pos[0] - card.anchor_pos[0]) * 0.01 * dt,
                    card.anchor_pos[1] + (card.pos[1] - card.anchor_pos[1]) * 0.01 * dt,
                )

            # Hard boundaries clamp to screen space (bounce with loss of velocity)
            card_half_w = card.rect.width / 2
            card_half_h = card.rect.height / 2
            bounce = 0.4  # bounce elasticity
            
            if card.pos[0] < card_half_w:
                card.pos = (card_half_w, card.pos[1])
                card.vel = (-card.vel[0] * bounce, card.vel[1])
            elif card.pos[0] > screen_w - card_half_w:
                card.pos = (screen_w - card_half_w, card.pos[1])
                card.vel = (-card.vel[0] * bounce, card.vel[1])
                
            if card.pos[1] < card_half_h:
                card.pos = (card.pos[0], card_half_h)
                card.vel = (card.vel[0], -card.vel[1] * bounce)
            elif card.pos[1] > screen_h - card_half_h:
                card.pos = (card.pos[0], screen_h - card_half_h)
                card.vel = (card.vel[0], -card.vel[1] * bounce)
