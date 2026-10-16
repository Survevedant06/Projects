"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Module: generate_demo_video.py

Generates a realistic, dynamic retail store surveillance video (demo_store.mp4).
Uses SimulatedStoreWorld:
- Animated moving figures with footsteps, shadows, and carts.
- Green/orange computer vision bounding boxes with confidence and dwell timers.
- Cashier 01, checkout queue polygon, and Aisle 1 shelf display.
- Shelf pick events with AI Brand Catch alerts.
- Smooth 30 FPS playback ensuring flawless 100% offline demonstration for judges.
"""

import cv2
import numpy as np
import time
import os
from simulated_store import SimulatedStoreWorld

WIDTH = 1280
HEIGHT = 720
FPS = 30
DURATION_SEC = 45  # 45 seconds of continuous retail activity
TOTAL_FRAMES = FPS * DURATION_SEC
OUTPUT_FILE = "demo_store.mp4"

print(f"[VIDEO GEN] Generating {TOTAL_FRAMES} frames ({DURATION_SEC}s @ {FPS}fps) -> {OUTPUT_FILE}...")

# Initialize video writer with mp4v (falls back to XVID/avi if needed)
fourcc = cv2.VideoWriter_fourcc(*"mp4v")
out = cv2.VideoWriter(OUTPUT_FILE, fourcc, FPS, (WIDTH, HEIGHT))

if not out.isOpened():
    OUTPUT_FILE = "demo_store.avi"
    fourcc = cv2.VideoWriter_fourcc(*"XVID")
    out = cv2.VideoWriter(OUTPUT_FILE, fourcc, FPS, (WIDTH, HEIGHT))

sim_world = SimulatedStoreWorld()
dt = 1.0 / FPS

for frame_idx in range(TOTAL_FRAMES):
    # Advance store simulation
    frame, telemetry = sim_world.update_and_render(dt=dt)

    # Add simulated crowd surge at frame 300 (~10s) and open counter at frame 750 (~25s)
    if frame_idx == 300:
        sim_world.inject_surge(delta=4)
        print(f"  -> Frame {frame_idx}: Injected crowd surge (+4 shoppers)")
    elif frame_idx == 600:
        sim_world.inject_queue_surge(delta=3)
        print(f"  -> Frame {frame_idx}: Injected checkout queue surge (+3 customers)")
    elif frame_idx == 850:
        sim_world.open_counter_3()
        print(f"  -> Frame {frame_idx}: Cashier 02 opened to relieve queue load")

    # Write frame to video
    out.write(frame)

    if (frame_idx + 1) % 150 == 0:
        pct = int(((frame_idx + 1) / TOTAL_FRAMES) * 100)
        print(f"  Progress: {pct}% ({frame_idx + 1}/{TOTAL_FRAMES} frames rendered)")

out.release()
print(f"[VIDEO GEN] Successfully rendered {TOTAL_FRAMES} frames to {OUTPUT_FILE} ({os.path.getsize(OUTPUT_FILE)} bytes)!")

