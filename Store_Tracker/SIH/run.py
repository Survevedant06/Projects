"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Unified System Launcher (run.py)

Provides an integrated launcher that unifies all tasks:
1. Unified Master Platform (FastAPI + WebSockets + Live Vision + Shelf OOS + SQLite + LAN Alerts + Privacy Audit)
2. Live Edge Computer Vision Pipeline (OpenCV GUI + YOLO Tracking + Edge HUD)
3. Synthetic Shelf Out-of-Stock (OOS) Simulation Standalone
4. Automated Privacy & Air-Gap Compliance Audit
5. Model Optimization (Export to ONNX / FP16)
6. Hardened Master Pipeline Standalone
"""

import os
import sys
import time
import subprocess
import webbrowser
import argparse


BANNER = r"""
======================================================================
     ____  _____ _____ _    ___ _      ___ _   _ _____ _____ _     
    |  _ \| ____|_   _/ \  |_ _| |    |_ _| \ | |_   _| ____| |    
    | |_) |  _|   | |/ _ \  | || |     | ||  \| | | | |  _| | |    
    |  _ <| |___  | / ___ \ | || |___  | || |\  | | | | |___| |___ 
    |_| \_\_____| |_/_/   \_\___|_____|___|_| \_| |_| |_____|_____|
           EDGE INTELLIGENCE PLATFORM - SMART INDIA HACKATHON
======================================================================
"""


def check_dependencies():
    """Verify that required packages are installed, and auto-install if missing."""
    missing = []
    for pkg in ["cv2", "ultralytics", "fastapi", "uvicorn", "psutil"]:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    if missing:
        print(f"\n[!] Required packages missing: {missing}")
        print("[INFO] Installing required dependencies into virtual environment now...")
        print("[INFO] This happens once and will take ~1-2 minutes. Please wait...\n")
        try:
            cmd = [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"]
            result = subprocess.run(cmd)
            if result.returncode == 0:
                print("\n[SUCCESS] All dependencies installed successfully!\n")
                return True
            else:
                print("\n[ERROR] Installation encountered an issue. Try running: pip install -r requirements.txt\n")
                return False
        except Exception as e:
            print(f"[ERROR] Auto-install failed: {e}")
            return False
    return True


def launch_unified(source="0", mock=False, display=False, port=8000, open_browser=True):
    """
    Launches the Unified Master Platform integrating:
    - FastAPI + WebSocket Server
    - YOLOv8 Person Tracking & Dwell Stabilizer
    - Canny Edge-Density Shelf Monitor
    - Hardware Benchmarking (FPS, Latency, CPU, RAM)
    - SQLite WAL Persistence
    - Live MJPEG Browser Video Stream
    - Interactive Dashboard with 1-Click Privacy Audit & Shelf Sim
    """
    # Auto-resolve camera 0 if not connected to avoid grey standby frame
    if str(source) in ("0", "") and os.path.exists("demo_store.mp4"):
        try:
            import cv2
            test_cap = cv2.VideoCapture(0, cv2.CAP_DSHOW) if os.name == "nt" else cv2.VideoCapture(0)
            ok, _ = test_cap.read() if test_cap.isOpened() else (False, None)
            test_cap.release()
            if ok:
                print("\n[LAUNCH AUTO-DETECT] Physical device camera (laptop webcam 0) detected and verified!")
                source = "0"
            else:
                print("\n[LAUNCH AUTO-DETECT] Physical webcam 0 not detected.")
                print("[LAUNCH AUTO-DETECT] Auto-routing source to 'demo_store.mp4' retail surveillance footage.")
                source = "demo_store.mp4"
        except Exception:
            source = "demo_store.mp4"

    print(f"\n[LAUNCH] Starting Unified Edge Retail Platform on http://localhost:{port}...")
    print(f"[CONFIG] Source Feed: {source} | Display Window: {display} | Mock Mode: {mock}")
    url = f"http://localhost:{port}/dashboard-preview"

    if open_browser:
        import threading
        def _open():
            time.sleep(2.0)
            print(f"[BROWSER] Opening Mission Control Dashboard at {url}")
            webbrowser.open(url)
        threading.Thread(target=_open, daemon=True).start()

    cmd = [
        sys.executable, "server.py",
        "--port", str(port),
        "--source", str(source)
    ]
    if mock:
        cmd.append("--mock")
    if display:
        cmd.append("--display")

    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\n[INFO] Unified platform stopped by user.")


def launch_vision_pipeline(source="0", model="yolov8n.pt", loop=True):
    """Launches the OpenCV + YOLOv8 edge vision processing window."""
    print(f"\n[LAUNCH] Starting Edge Vision Pipeline on source: {source}...")
    cmd = [sys.executable, "main.py", "--source", str(source), "--model", model]
    if loop:
        cmd.append("--loop")

    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\n[INFO] Vision pipeline stopped.")


def launch_shelf_test():
    """Launches the synthetic shelf depletion simulation."""
    print("\n[LAUNCH] Starting Shelf OOS Depletion Simulator...")
    cmd = [sys.executable, "test_shelf_monitor.py"]
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\n[INFO] Simulation stopped.")


def launch_privacy_audit():
    """Executes the automated privacy and air-gap test."""
    from edge_profiler import run_privacy_audit
    run_privacy_audit()


def interactive_menu():
    print(BANNER)
    print("Select a mode to run:\n")
    print("  [1] Launch Unified Master Platform (RECOMMENDED - ALL TASKS INTEGRATED)")
    print("      -> Runs FastAPI + WebSockets + Live Vision + Shelf OOS +")
    print("         SQLite Storage + LAN Alerts + Opens Mission Control in Browser")
    print("  [2] Run Live Edge Vision Pipeline Only (OpenCV Desktop GUI)")
    print("      -> Runs webcam or surveillance video in desktop window")
    print("  [3] Run Synthetic Shelf Out-of-Stock (OOS) Simulation Standalone")
    print("      -> Demonstrates automatic product depletion, debouncing & alerts")
    print("  [4] Run Automated Privacy & Air-Gap Compliance Audit Standalone")
    print("      -> Proves zero cloud egress & zero raw video storage for judges")
    print("  [5] Optimize YOLOv8 Model to ONNX (Double Edge FPS)")
    print("  [6] Launch Hardened Master Pipeline Standalone (SQLite WAL & LAN Alerts)")
    print("  [q] Quit\n")

    choice = input("Enter choice (1-6 or q) [default: 1]: ").strip() or "1"

    if choice == "1":
        print("\n--- Unified Platform Options ---")
        feed_in = input("Select feed: [0] Live Camera (default), [S] Synthetic Shelf Sim, [M] Mock, or video path [default: 0]: ").strip()
        
        feed = "0"
        mock = False
        if feed_in.lower() in ["s", "sim", "synthetic"]:
            feed = "synthetic"
        elif feed_in.lower() in ["m", "mock"]:
            feed = "mock"
            mock = True
        elif feed_in:
            feed = feed_in

        disp_in = input("Open desktop OpenCV window alongside browser? (y/N) [default: N]: ").strip().lower()
        show_disp = (disp_in == "y")

        launch_unified(source=feed, mock=mock, display=show_disp)

    elif choice == "2":
        src = input("Enter camera index (0) or path to .mp4 video [default: 0]: ").strip() or "0"
        launch_vision_pipeline(source=src)

    elif choice == "3":
        launch_shelf_test()

    elif choice == "4":
        launch_privacy_audit()

    elif choice == "5":
        cmd = [sys.executable, "main.py", "--export-onnx"]
        subprocess.run(cmd)

    elif choice == "6":
        src = input("Enter camera index (0), RTSP URL, or video file [default: 0]: ").strip() or "0"
        cmd = [sys.executable, "main_pipeline.py", "--source", src]
        try:
            subprocess.run(cmd)
        except KeyboardInterrupt:
            print("\n[INFO] Hardened pipeline stopped.")

    elif choice.lower() in ["q", "exit"]:
        print("Goodbye!")
        sys.exit(0)
    else:
        print("[ERROR] Invalid choice.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SIH Edge Retail Intelligence Launcher")
    parser.add_argument("--integrated", action="store_true", help="Launch the unified integrated platform directly")
    parser.add_argument("--server", action="store_true", help="Launch server directly")
    parser.add_argument("--vision", action="store_true", help="Launch edge vision pipeline directly")
    parser.add_argument("--source", type=str, default="0", help="Camera index, 'synthetic', or video file")
    parser.add_argument("--mock", action="store_true", help="Run with mock telemetry")
    parser.add_argument("--display", action="store_true", help="Show OpenCV desktop window")
    parser.add_argument("--audit", action="store_true", help="Run privacy compliance audit")
    parser.add_argument("--shelf-test", action="store_true", help="Run synthetic shelf test")

    args = parser.parse_args()

    check_dependencies()

    if args.integrated or args.server:
        launch_unified(source=args.source, mock=args.mock, display=args.display)
    elif args.vision:
        launch_vision_pipeline(source=args.source)
    elif args.audit:
        launch_privacy_audit()
    elif args.shelf_test:
        launch_shelf_test()
    else:
        interactive_menu()
