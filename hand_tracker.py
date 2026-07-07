"""
Encapsulates MediaPipe Hand Tracking and OpenCV webcam capture, running inside a
background thread for stutter-free 60 FPS Pygame rendering. Implements EMA smoothing.
"""

import cv2
import mediapipe as mp
import numpy as np
import threading
import time
from typing import Tuple, Optional
from config import (
    CAMERA_INDEX,
    CAMERA_WIDTH,
    CAMERA_HEIGHT,
    MP_MAX_NUM_HANDS,
    MP_MIN_DETECTION_CONFIDENCE,
    MP_MIN_TRACKING_CONFIDENCE,
    HAND_LOSS_TIMEOUT_FRAMES,
    physics_settings
)
from utils import EMAFilter, map_camera_to_screen

class HandTracker:
    """
    Spawns a webcam capture and MediaPipe processing thread. Smoothes raw tracking
    landmarks using a low-pass Exponential Moving Average filter, and supports
    webcam mirroring, tracking loss decay, and safe thread shutdown.
    """
    def __init__(self) -> None:
        self.running: bool = False
        self.thread: Optional[threading.Thread] = None
        self.lock: threading.Lock = threading.Lock()
        
        # Shared thread-safe variables
        self.latest_frame: Optional[np.ndarray] = None
        self.raw_index_pos: Tuple[float, float] = (0.5, 0.5)
        self.smoothed_index_pos: Tuple[float, float] = (0.5, 0.5)
        self.hand_detected: bool = False
        
        # Camera availability flag
        self.camera_available: bool = True
        
        # MediaPipe initialization parameters
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=MP_MAX_NUM_HANDS,
            model_complexity=1,
            min_detection_confidence=MP_MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=MP_MIN_TRACKING_CONFIDENCE
        )
        
        # Jitter filter
        self.ema_filter = EMAFilter(alpha=physics_settings["smoothing_alpha"])
        self.loss_frame_counter: int = 0
        
        # Setup OpenCV Capture device
        self.cap = cv2.VideoCapture(CAMERA_INDEX)
        # Attempt to request custom camera resolution for better visual details
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
        
        if not self.cap.isOpened():
            print(f"[Warning] Unable to open webcam index {CAMERA_INDEX}. Falling back to mouse controls.")
            self.camera_available = False

    def start(self) -> None:
        """
        Starts the background processing thread if webcam is available.
        """
        if not self.camera_available:
            return
            
        self.running = True
        self.thread = threading.Thread(target=self._process_loop, daemon=True)
        self.thread.start()
        print("[Info] Background hand tracking thread successfully started.")

    def _process_loop(self) -> None:
        """
        Background thread target loop. Captures frames from OpenCV, runs them through
        MediaPipe, extracts tracking landmarks, and stores results thread-safely.
        """
        while self.running:
            success, frame = self.cap.read()
            if not success or frame is None:
                # Slight sleep before retry if frame failed to read
                time.sleep(0.01)
                continue
                
            # OpenCV frame comes in BGR format, MediaPipe requires RGB
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Run MediaPipe hand tracking inference
            results = self.hands.process(frame_rgb)
            
            detected = False
            raw_pos = (0.5, 0.5)
            
            if results.multi_hand_landmarks:
                # We only track the first detected hand
                hand_landmarks = results.multi_hand_landmarks[0]
                
                # Extract Index Fingertip (Landmark #8)
                index_tip = hand_landmarks.landmark[self.mp_hands.HandLandmark.INDEX_FINGER_TIP]
                raw_pos = (index_tip.x, index_tip.y)
                detected = True
                
            # Update shared states safely with a lock
            with self.lock:
                # Save raw frame for background display (store raw BGR format for CV2 resizing/rendering)
                self.latest_frame = frame.copy()
                
                # Update alpha dynamically from config inside the loop
                self.ema_filter.alpha = physics_settings["smoothing_alpha"]
                
                if detected:
                    self.loss_frame_counter = 0
                    self.raw_index_pos = raw_pos
                    # Apply EMA smoothing filter
                    self.smoothed_index_pos = self.ema_filter.update(raw_pos)
                    self.hand_detected = True
                else:
                    self.loss_frame_counter += 1
                    # Gracefully handle temporary tracking loss to prevent sudden snapping
                    if self.loss_frame_counter > HAND_LOSS_TIMEOUT_FRAMES:
                        self.hand_detected = False
                        self.ema_filter.reset()
                        
            # Prevent thread from hogging CPU core entirely
            time.sleep(0.002)

    def get_state(self, screen_w: int, screen_h: int, mirror: bool = True) -> Tuple[bool, Tuple[float, float], Optional[np.ndarray]]:
        """
        Thread-safe getter for the current hand detection status, smoothed fingertip
        screen coordinates, and latest camera frame.
        """
        with self.lock:
            detected = self.hand_detected
            norm_pos = self.smoothed_index_pos
            frame = self.latest_frame.copy() if self.latest_frame is not None else None
            
        if detected:
            # Map normalized coordinates (0.0 to 1.0) to screen pixel coordinates
            screen_pos = map_camera_to_screen(norm_pos[0], norm_pos[1], screen_w, screen_h, mirror)
            return True, screen_pos, frame
            
        return False, (0.0, 0.0), frame

    def stop(self) -> None:
        """
        Gracefully stops the background thread and releases system camera resources.
        """
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=1.0)
            
        if self.cap.isOpened():
            self.cap.release()
            
        self.hands.close()
        print("[Info] Background hand tracking thread stopped. Resources released.")
