"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Module: Resilient Stream Capture (stream_worker.py)

Solves Failure Mode #1: RTSP / Video Stream Dropping & Memory Leaks
- Threaded, non-blocking video consumer that decouples I/O from inference.
- Eliminates OpenCV internal buffer lag (always serves the freshest frame).
- Handles RTSP dropped packets with automatic exponential-backoff reconnection.
- Seamlessly rewinds local MP4 clips without re-instantiating cv2.VideoCapture.
- Supports HTTP MJPEG streams (e.g. IP Webcam on Android) via direct byte parsing.
"""

import cv2
import os
import sys
import time
import threading
import urllib.request
import numpy as np
from typing import Union, Tuple, Optional


def _is_http_source(source) -> bool:
    return isinstance(source, str) and (
        source.startswith("http://") or source.startswith("https://")
    )


class MJPEGStreamCapture:
    """
    Reads MJPEG-over-HTTP streams (e.g. IP Webcam Pro) by parsing
    multipart/x-mixed-replace directly from the byte stream.
    OpenCV VideoCapture on Windows cannot reliably handle these.
    """
    JPEG_SOI = b'\xff\xd8'
    JPEG_EOI = b'\xff\xd9'

    def __init__(self, url: str, timeout: float = 3.0):
        self.url = url
        self.timeout = timeout
        self._latest_frame: Optional[np.ndarray] = None
        self._frame_lock = threading.Lock()
        self._new_frame_event = threading.Event()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.is_connected = False
        self.total_frames_read = 0
        self._start_worker()

    def _start_worker(self):
        self._thread = threading.Thread(
            target=self._mjpeg_loop, name="MJPEGStreamThread", daemon=True
        )
        self._thread.start()

    def _mjpeg_loop(self):
        delay = 1.0
        while not self._stop_event.is_set():
            try:
                print(f"[STREAM] Connecting to MJPEG source: {self.url}...")
                req = urllib.request.urlopen(self.url, timeout=self.timeout)
                self.is_connected = True
                print("[STREAM] Successfully opened MJPEG stream.")
                delay = 1.0
                buf = b""
                while not self._stop_event.is_set():
                    chunk = req.read(4096)
                    if not chunk:
                        break
                    buf += chunk
                    while True:
                        start = buf.find(self.JPEG_SOI)
                        if start == -1:
                            buf = b""
                            break
                        end = buf.find(self.JPEG_EOI, start + 2)
                        if end == -1:
                            buf = buf[start:]
                            break
                        jpeg_bytes = buf[start:end + 2]
                        buf = buf[end + 2:]
                        arr = np.frombuffer(jpeg_bytes, dtype=np.uint8)
                        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                        if frame is not None:
                            self.total_frames_read += 1
                            with self._frame_lock:
                                self._latest_frame = frame
                            self._new_frame_event.set()
                req.close()
            except Exception as e:
                print(f"[STREAM WARN] MJPEG stream error: {e}. Reconnecting in {delay:.1f}s...")
                self.is_connected = False
            if not self._stop_event.is_set():
                time.sleep(delay)
                delay = min(16.0, delay * 2.0)

    def read(self, timeout: float = 1.0) -> Tuple[bool, Optional[np.ndarray]]:
        if not self._new_frame_event.wait(timeout=timeout):
            return False, None
        with self._frame_lock:
            if self._latest_frame is None:
                return False, None
            return True, self._latest_frame.copy()

    def release(self):
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self.is_connected = False
        print("[STREAM] MJPEG stream worker shut down cleanly.")

    def stop(self):
        self.release()

    def isOpened(self):
        return self.is_connected


class ResilientStreamCapture:
    """
    Asynchronous, fault-tolerant video capture worker.
    Auto-selects between MJPEGStreamCapture (for HTTP/IP Webcam sources)
    and OpenCV VideoCapture (for webcams, RTSP, local files).
    """
    def __init__(
        self,
        source: Union[int, str] = 0,
        loop_video: bool = True,
        max_reconnect_attempts: int = 10,
        reconnect_delay_base: float = 1.0,
        reconnect_delay_max: float = 16.0
    ):
        self.source = int(source) if isinstance(source, str) and source.isdigit() else source
        self.loop_video = loop_video
        self.is_file = isinstance(self.source, str) and not self.source.startswith("rtsp://") and not _is_http_source(self.source)
        self._use_mjpeg = _is_http_source(self.source)

        self.max_reconnect_attempts = max_reconnect_attempts
        self.reconnect_delay_base = reconnect_delay_base
        self.reconnect_delay_max = reconnect_delay_max

        self.cap: Optional[cv2.VideoCapture] = None
        self._mjpeg_worker: Optional[MJPEGStreamCapture] = None
        self._latest_frame: Optional[np.ndarray] = None
        self._frame_lock = threading.Lock()
        self._new_frame_event = threading.Event()

        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

        self.is_connected = False
        self.reconnect_count = 0
        self.total_frames_read = 0

        if self._use_mjpeg:
            # Delegate entirely to the native MJPEG reader — no OpenCV for HTTP
            self._mjpeg_worker = MJPEGStreamCapture(url=str(self.source))
        else:
            self._initialize_capture()
            self._start_worker()

    def _initialize_capture(self) -> bool:
        """Initializes or resets the underlying OpenCV VideoCapture with auto-fallback."""
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass

        print(f"[STREAM] Connecting to video source: {self.source}...")
        
        is_device_cam = isinstance(self.source, int) or (isinstance(self.source, str) and self.source.isdigit())
        if is_device_cam:
            cam_idx = int(self.source)
            if sys.platform.startswith("win"):
                # DirectShow (CAP_DSHOW) on Windows connects directly to laptop webcams without MSMF locks
                self.cap = cv2.VideoCapture(cam_idx, cv2.CAP_DSHOW)
                if not self.cap.isOpened():
                    self.cap = cv2.VideoCapture(cam_idx)
            else:
                self.cap = cv2.VideoCapture(cam_idx)

            if self.cap.isOpened():
                # Configure for smooth 30 FPS motion and ultra-low lag buffer
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                self.cap.set(cv2.CAP_PROP_FPS, 30)
                self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        else:
            self.cap = cv2.VideoCapture(self.source)
            # Optimize RTSP buffer size if applicable
            if isinstance(self.source, str) and self.source.startswith("rtsp://"):
                self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        if self.cap.isOpened():
            # Check if source can actually return a valid frame
            test_ok, test_frame = self.cap.read()
            if test_ok and test_frame is not None:
                self.is_connected = True
                self.reconnect_count = 0
                with self._frame_lock:
                    self._latest_frame = test_frame
                self._new_frame_event.set()
                print(f"[STREAM] Successfully opened video stream and verified active video frames.")
                return True
            else:
                # If physical webcam fails to read frames (e.g. no physical webcam connected), auto-fallback to demo_store.mp4
                if (self.source == 0 or str(self.source) == "0") and os.path.exists("demo_store.mp4"):
                    print("[STREAM AUTO-FALLBACK] Camera 0 opened but failed to grab frames (no physical webcam detected).")
                    print("[STREAM AUTO-FALLBACK] Auto-switching feed to 'demo_store.mp4' retail surveillance footage!")
                    self.source = "demo_store.mp4"
                    self.is_file = True
                    self.loop_video = True
                    return self._initialize_capture()

                self.is_connected = False
                print(f"[STREAM WARN] Video source {self.source} opened but cannot read frames.")
                return False
        else:
            # If camera 0 failed to open at all, auto-fallback to demo_store.mp4
            if (self.source == 0 or str(self.source) == "0") and os.path.exists("demo_store.mp4"):
                print("[STREAM AUTO-FALLBACK] Camera 0 not found. Auto-switching to 'demo_store.mp4'!")
                self.source = "demo_store.mp4"
                self.is_file = True
                self.loop_video = True
                return self._initialize_capture()

            self.is_connected = False
            print(f"[STREAM WARN] Failed to open video source: {self.source}")
            return False

    def _start_worker(self):
        """Spawns the background frame acquisition thread."""
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._capture_loop, name="StreamWorkerThread", daemon=True)
        self._thread.start()

    def _capture_loop(self):
        """Background thread continuously pulling frames to drain OS/camera buffers."""
        delay = self.reconnect_delay_base

        while not self._stop_event.is_set():
            if not self.is_connected or self.cap is None or not self.cap.isOpened():
                # If camera 0 failed repeatedly, fallback to demo_store.mp4
                if (self.source == 0 or str(self.source) == "0") and self.reconnect_count >= 1 and os.path.exists("demo_store.mp4"):
                    print("[STREAM AUTO-FALLBACK] Physical webcam disconnected/busy. Auto-switching to demo_store.mp4...")
                    self.source = "demo_store.mp4"
                    self.is_file = True
                    self.loop_video = True
                    self.reconnect_count = 0
                    if self._initialize_capture():
                        delay = self.reconnect_delay_base
                        continue

                # Exponential backoff reconnection
                print(f"[STREAM] Attempting reconnection in {delay:.1f}s (Attempt #{self.reconnect_count + 1})...")
                time.sleep(delay)
                delay = min(self.reconnect_delay_max, delay * 2.0)
                self.reconnect_count += 1

                if self._initialize_capture():
                    delay = self.reconnect_delay_base
                continue

            success, frame = self.cap.read()

            if success and frame is not None:
                delay = self.reconnect_delay_base  # Reset backoff on successful read
                self.total_frames_read += 1
                with self._frame_lock:
                    self._latest_frame = frame
                self._new_frame_event.set()
                # Frame pacing for smooth real-time video playback without CPU hogging
                if self.is_file:
                    time.sleep(0.033)
                else:
                    time.sleep(0.002)
            else:
                # End of stream or dropped connection
                if self.is_file and self.loop_video:
                    # Seamless file rewind without handle reallocation
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    time.sleep(0.01)
                    continue
                elif (self.source == 0 or str(self.source) == "0") and os.path.exists("demo_store.mp4"):
                    print("[STREAM AUTO-FALLBACK] Camera 0 frame read failed. Auto-switching to demo_store.mp4...")
                    self.source = "demo_store.mp4"
                    self.is_file = True
                    self.loop_video = True
                    self._initialize_capture()
                    continue
                else:
                    print("[STREAM WARN] Frame read failed. Triggering reconnect...")
                    self.is_connected = False
                    time.sleep(0.2)

        # Thread exit cleanup
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def read(self, timeout: float = 1.0) -> Tuple[bool, Optional[np.ndarray]]:
        """
        Retrieves the latest available frame without blocking inference.
        Returns: (success: bool, frame: np.ndarray)
        """
        # Delegate to MJPEG worker for HTTP sources (IP Webcam, etc.)
        if self._use_mjpeg and self._mjpeg_worker:
            return self._mjpeg_worker.read(timeout=timeout)

        # Wait until at least one frame is buffered
        if not self._new_frame_event.wait(timeout=timeout):
            return False, None

        with self._frame_lock:
            if self._latest_frame is None:
                return False, None
            # Return a fast shallow copy or view of the latest frame
            return True, self._latest_frame.copy()

    def release(self):
        """Gracefully halts the background thread and releases device descriptors."""
        if self._use_mjpeg and self._mjpeg_worker:
            self._mjpeg_worker.release()
            return

        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self.is_connected = False
        print("[STREAM] Stream worker shut down cleanly.")

    def stop(self):
        """Alias for release(). Stops the stream worker cleanly."""
        self.release()
