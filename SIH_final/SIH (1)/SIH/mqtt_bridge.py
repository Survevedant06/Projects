"""
SIH 2026 — Edge Retail Intelligence Platform
Module: mqtt_bridge.py — MQTT Multi-Node Edge Federation Bridge

Subscribes to a local MQTT broker and re-broadcasts telemetry from multiple
edge nodes through the existing FastAPI WebSocket channel, enabling a
federated multi-store / multi-camera demo for judges.

Usage:
    python mqtt_bridge.py [--host localhost] [--port 1883] [--topic sih/retail/#]

Requires: paho-mqtt>=1.6.0, pip install paho-mqtt
"""

import json
import time
import argparse
import threading
import asyncio
import logging
from typing import Dict, Any, Optional

logging.basicConfig(level=logging.INFO, format="[MQTT] %(asctime)s %(message)s")
logger = logging.getLogger(__name__)

# ── Optional import guard ──────────────────────────────────────────────────────
try:
    import paho.mqtt.client as mqtt
    PAHO_AVAILABLE = True
except ImportError:
    PAHO_AVAILABLE = False
    logger.error("paho-mqtt not installed. Run: pip install paho-mqtt>=1.6.0")

# ── Aggregated node registry ───────────────────────────────────────────────────
_node_registry: Dict[str, Dict[str, Any]] = {}
_registry_lock = threading.Lock()


def on_connect(client, userdata, flags, rc):
    topic = userdata["topic"]
    if rc == 0:
        logger.info(f"Connected to MQTT broker. Subscribing to '{topic}'")
        client.subscribe(topic)
    else:
        logger.error(f"MQTT connect failed with code {rc}")


def on_message(client, userdata, msg):
    """Handle incoming telemetry from any edge node."""
    try:
        payload: Dict[str, Any] = json.loads(msg.payload.decode("utf-8"))
        node_id = payload.get("node_id", msg.topic.split("/")[-1])

        with _registry_lock:
            _node_registry[node_id] = {
                "last_seen": time.time(),
                "topic": msg.topic,
                "data": payload,
            }

        logger.info(f"[{node_id}] Occupancy={payload.get('total_store_occupancy', '?')} "
                    f"Queue={payload.get('queue_count', '?')}")

    except json.JSONDecodeError as e:
        logger.warning(f"Invalid JSON on topic {msg.topic}: {e}")
    except Exception as e:
        logger.error(f"Error processing message: {e}")


def get_aggregated_telemetry() -> Dict[str, Any]:
    """
    Aggregate all live node payloads into a single federated view.
    Summaries: total occupancy, max queue wait, total queue count.
    """
    with _registry_lock:
        now = time.time()
        live_nodes = {
            nid: info
            for nid, info in _node_registry.items()
            if now - info["last_seen"] < 10.0  # 10s staleness window
        }

    if not live_nodes:
        return {
            "event": "mqtt_federated_update",
            "node_count": 0,
            "nodes": [],
            "total_store_occupancy": 0,
            "queue_count": 0,
            "max_wait_time_sec": 0.0,
        }

    nodes_list = []
    total_occupancy = 0
    total_queue = 0
    max_wait = 0.0

    for node_id, info in live_nodes.items():
        d = info["data"]
        occ = d.get("total_store_occupancy", 0)
        q = d.get("queue_count", 0)
        w = d.get("max_wait_time_sec", 0.0)
        total_occupancy += occ
        total_queue += q
        max_wait = max(max_wait, w)
        nodes_list.append({
            "node_id": node_id,
            "occupancy": occ,
            "queue": q,
            "max_wait": w,
            "last_seen_sec": round(now - info["last_seen"], 1),
        })

    return {
        "event": "mqtt_federated_update",
        "node_count": len(live_nodes),
        "nodes": nodes_list,
        "total_store_occupancy": total_occupancy,
        "queue_count": total_queue,
        "max_wait_time_sec": round(max_wait, 2),
    }


def run_bridge(host: str = "localhost", port: int = 1883, topic: str = "sih/retail/#"):
    """Start the MQTT subscriber loop (blocking)."""
    if not PAHO_AVAILABLE:
        logger.error("Cannot start bridge: paho-mqtt not installed.")
        return

    client = mqtt.Client(userdata={"topic": topic})
    client.on_connect = on_connect
    client.on_message = on_message

    try:
        client.connect(host, port, keepalive=60)
        logger.info(f"MQTT bridge starting — broker={host}:{port} topic={topic}")
        client.loop_forever()
    except Exception as e:
        logger.error(f"MQTT bridge error: {e}")


def run_federation_reporter(interval_sec: float = 2.0):
    """Periodically print aggregated federation stats (for CLI monitoring)."""
    while True:
        agg = get_aggregated_telemetry()
        print(
            f"\n[FEDERATION] Nodes={agg['node_count']} "
            f"TotalOccupancy={agg['total_store_occupancy']} "
            f"TotalQueue={agg['queue_count']} "
            f"MaxWait={agg['max_wait_time_sec']}s"
        )
        time.sleep(interval_sec)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="SIH MQTT Edge Federation Bridge")
    parser.add_argument("--host", default="localhost", help="MQTT broker host")
    parser.add_argument("--port", type=int, default=1883, help="MQTT broker port")
    parser.add_argument("--topic", default="sih/retail/#", help="MQTT subscription topic")
    args = parser.parse_args()

    # Run reporter in background thread
    reporter_thread = threading.Thread(
        target=run_federation_reporter, daemon=True
    )
    reporter_thread.start()

    # Run MQTT bridge (blocking)
    run_bridge(host=args.host, port=args.port, topic=args.topic)
