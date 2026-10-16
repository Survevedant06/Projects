"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Module: Occlusion-Resistant Queue Dwell Stabilizer (tracker_stabilizer.py)

Solves Failure Mode #2: Track-ID Fragment Churn & Dwell Timer Resets
- Preserves customer dwell timers during temporary visual occlusions in dense queues.
- When ByteTrack drops an ID and reassigns a new one, this stabilizer uses
  temporal-spatial proximity matching to re-link the original queue entry time.
"""

import math
import time
from typing import Dict, List, Tuple, Optional, Any


class TrackStabilizer:
    """
    Stabilizes object tracking across ID swaps and brief occlusions in retail checkout queues.
    """
    def __init__(
        self,
        max_lost_sec: float = 2.5,
        reassociate_dist_px: float = 80.0
    ):
        """
        Args:
            max_lost_sec: Duration (seconds) to remember a lost track's dwell time.
            reassociate_dist_px: Maximum Euclidean distance (pixels) to consider
                                 a new ID as the same person who was temporarily occluded.
        """
        self.max_lost_sec = max_lost_sec
        self.reassociate_dist_px = reassociate_dist_px

        # Active queue tracks: { stabilized_id: { "entry_time": float, "last_seen": float, "last_pos": (x, y), "native_id": int } }
        self.active_dwells: Dict[int, Dict[str, Any]] = {}

        # Recently lost tracks holding zone memory: { stabilized_id: { "entry_time": float, "lost_time": float, "last_pos": (x, y) } }
        self.lost_cache: Dict[int, Dict[str, Any]] = {}

        # Native ByteTrack ID -> Stabilized Master ID
        self.native_to_stabilized: Dict[int, int] = {}
        self._next_stabilized_id = 1000

    def _euclidean_distance(self, p1: Tuple[int, int], p2: Tuple[int, int]) -> float:
        return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)

    def update(
        self,
        current_native_tracks: List[Tuple[int, Tuple[int, int]]],
        current_time: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Processes all person detections currently inside the checkout polygon.

        Args:
            current_native_tracks: List of (native_track_id, (foot_x, foot_y))
            current_time: Optional epoch timestamp (defaults to time.time())

        Returns:
            Dict containing:
            - queue_count: int
            - max_wait_time_sec: float
            - avg_wait_time_sec: float
            - members: List[Dict] with stabilized dwell information
        """
        now = current_time or time.time()
        seen_stabilized_ids = set()

        for native_id, foot_pos in current_native_tracks:
            stabilized_id = None
            is_recovered = False

            # Case 1: Native ID already mapped to a stabilized ID
            if native_id in self.native_to_stabilized:
                stabilized_id = self.native_to_stabilized[native_id]

            # Case 2: New/unseen native ID - check for spatial recovery against lost cache
            if stabilized_id is None or stabilized_id not in self.active_dwells:
                best_match_id = None
                best_dist = float("inf")

                for lost_id, lost_info in list(self.lost_cache.items()):
                    dist = self._euclidean_distance(foot_pos, lost_info["last_pos"])
                    if dist <= self.reassociate_dist_px and dist < best_dist:
                        best_dist = dist
                        best_match_id = lost_id

                if best_match_id is not None:
                    # Successfully re-associated after occlusion!
                    stabilized_id = best_match_id
                    lost_record = self.lost_cache.pop(best_match_id)
                    entry_time = lost_record["entry_time"]
                    is_recovered = True
                else:
                    # Genuine new arrival in queue
                    self._next_stabilized_id += 1
                    stabilized_id = self._next_stabilized_id
                    entry_time = now

                self.native_to_stabilized[native_id] = stabilized_id
                self.active_dwells[stabilized_id] = {
                    "entry_time": entry_time,
                    "last_seen": now,
                    "last_pos": foot_pos,
                    "native_id": native_id,
                    "is_recovered": is_recovered
                }
            else:
                # Update existing active dwell
                self.active_dwells[stabilized_id]["last_seen"] = now
                self.active_dwells[stabilized_id]["last_pos"] = foot_pos
                self.active_dwells[stabilized_id]["native_id"] = native_id

            seen_stabilized_ids.add(stabilized_id)

        # Move tracks not seen in this frame to lost_cache
        active_ids = list(self.active_dwells.keys())
        for stab_id in active_ids:
            if stab_id not in seen_stabilized_ids:
                record = self.active_dwells.pop(stab_id)
                self.lost_cache[stab_id] = {
                    "entry_time": record["entry_time"],
                    "lost_time": now,
                    "last_pos": record["last_pos"]
                }

        # Expire stale tracks from lost_cache (left queue completely)
        for lost_id, lost_info in list(self.lost_cache.items()):
            if now - lost_info["lost_time"] > self.max_lost_sec:
                del self.lost_cache[lost_id]

        # Cleanup native ID mappings for dead stabilized IDs
        valid_stabilized = set(self.active_dwells.keys()).union(self.lost_cache.keys())
        self.native_to_stabilized = {
            nid: sid for nid, sid in self.native_to_stabilized.items()
            if sid in valid_stabilized
        }

        # Calculate finalized queue metrics
        members = []
        dwell_list = []

        for stab_id, data in self.active_dwells.items():
            dwell_sec = round(max(0.0, now - data["entry_time"]), 1)
            dwell_list.append(dwell_sec)
            members.append({
                "stabilized_id": stab_id,
                "native_id": data["native_id"],
                "wait_time_sec": dwell_sec,
                "foot_pos": data["last_pos"],
                "is_recovered": data.get("is_recovered", False)
            })

        queue_count = len(members)
        max_wait = max(dwell_list) if dwell_list else 0.0
        avg_wait = round(sum(dwell_list) / len(dwell_list), 1) if dwell_list else 0.0

        return {
            "queue_count": queue_count,
            "max_wait_time_sec": max_wait,
            "avg_wait_time_sec": avg_wait,
            "members": members
        }
