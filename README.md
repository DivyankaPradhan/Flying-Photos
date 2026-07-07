# Interactive Hand-Tracking Image Gallery

A complete, production-quality, and high-performance Python application that recreates an interactive image gallery where floating cards naturally follow the user's hand in real time using a webcam. 

Inspired by viral interactive hand-tracking social media videos, the application features smooth spring physics, card collision avoidance, screen boundaries bounce, real-time webcam bokeh background blur, glassmorphic UI controls, neon glows, drop shadows, and visual motion blur.

To maintain a buttery-smooth 60 FPS rendering rate in Pygame, OpenCV camera capture and MediaPipe Hand landmark inference run in a dedicated background thread, communicating thread-safely with the main render thread.

---

## Features

- **Real-Time Hand Tracking**: Uses MediaPipe Hands to track 21 landmarks of a single hand, using the index fingertip for interaction.
- **Double-Threaded Architecture**: Offloads video processing to a background thread, preventing camera stutters from slowing down the Pygame display.
- **Stable Filtering (EMA)**: Applies an Exponential Moving Average filter to raw hand coordinates to eliminate high-frequency tracking jitters.
- **Premium Physics Simulation**:
  - **Spring-like attraction**: Interactive cards are pulled toward the finger/cursor using Hooke's Law with linear damping (friction).
  - **Collision avoidance**: Cards exert repulsive forces on each other to prevent clustering or stacking.
  - **Idle floating**: Cards gently drift using phase-shifted sine and cosine waves when not attracted.
  - **Screen containment**: Boundary springs nudge cards gently back into view, with a soft bounce if they hit borders.
- **Mouse Fallback Control**: Automatically detects if a webcam is missing or if tracking is temporarily lost, transitioning seamlessly to mouse pointer control.
- **Rich Visual Aesthetics**:
  - **Webcam Bokeh Blur**: Real-time downsampled, box-blurred, and upscaled camera feed to highlight the foreground elements.
  - **Interactive Neon Glows**: Neon purple glows for idle cards and hot pink/magenta glows when attracted.
  - **Dynamic Drop Shadows**: Semi-transparent shadows underneath cards that offset dynamically based on scale and velocity.
  - **Motion Blur Trails**: Faded ghosting trails behind cards during high-speed movements.
  - **High-Quality Antialiasing**: Smooth transforms combined in a single optimized rotozoom pass.
- **Glassmorphic UI Overlay**: Real-time status indicators, keyboard cheat-sheet, FPS counter, and draggable sliders to adjust parameters in real time.

---

## Project Structure

```text
HandTrackingGallery/
│
├── main.py            # Entry point, initializes pygame and manages the main loop
├── hand_tracker.py    # Background thread managing CV2 captures and MediaPipe tracking
├── image_card.py      # Image Card class handling shadows, glows, trails, and image loading
├── physics.py         # Physics Engine for attraction, collisions, idle drift, and boundaries
├── renderer.py        # Graphics HUD, UI Sliders, cursor design, and background blur
├── config.py          # Central variables, colors, configurations, and keyboard mappings
├── utils.py           # EMA Filter, coord map, and OpenCV surface blur helpers
├── requirements.txt   # Package dependencies
├── README.md          # Project guide
└── images/            # Directory containing your PNG/JPG gallery cards (created automatically)
```

---

## Requirements & Setup

### Prerequisites
- Python 3.12+
- A working webcam (optional, fallback mouse mode is supported)

### Installation

1. Open your terminal in the project directory:
   ```bash
   cd C:\Users\hp\.gemini\antigravity\scratch\HandTrackingGallery
   ```

2. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   ```

3. Install the dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## Running the Application

1. Place some `.jpg` or `.png` files in the `images/` directory.
   *Note: If the directory is empty, the application will automatically generate 6 stylish procedural gradient cards to demonstrate all capabilities.*
2. Start the application:
   ```bash
   python main.py
   ```

---

## Interactive Controls

### Real-Time Sliders (Bottom-Left UI)
Click and drag the sliders with your mouse to adjust variables dynamically:
- **Smoothing (Alpha)**:
  - Lower values (e.g. 0.05) provide incredibly smooth, lag-filtered movement (ideal for high-jitter cameras).
  - Higher values (e.g. 0.35) offer lower latency, tracking raw movements precisely.
- **Attraction Force**:
  - Adjusts the magnetic attraction strength pulling cards towards your fingertip.

### Keyboard Shortcuts
- `ESC`: Close the application safely.
- `F`: Toggle between Resizable Window and Fullscreen mode.
- `M`: Toggle Webcam Mirroring (useful depending on your physical orientation).
- `B`: Toggle real-time Background Bokeh Blur (helpful on lower-end CPUs).
- `R`: Reset and scatter cards randomly across the screen with a beautiful fade-in.
