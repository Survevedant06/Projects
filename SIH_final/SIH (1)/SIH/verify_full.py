"""
Script to verify all simulation POST endpoints, video feed, and intelligence payloads.
"""
import urllib.request
import json
import time

base = 'http://localhost:8000'

# 1. Test POST simulation endpoints
sim_endpoints = [
    ('/api/simulation/demand/increase?multiplier=2.0', 'Demand Increase'),
    ('/api/simulation/crowd/surge?delta=15', 'Crowd Surge'),
    ('/api/simulation/queue/surge?delta=5', 'Queue Surge'),
    ('/api/simulation/shelf/deplete', 'Shelf Deplete'),
    ('/api/simulation/counter/open3', 'Open Counter 3'),
    ('/api/simulation/shelf/reset', 'Shelf Reset'),
    ('/api/simulation/reset', 'Simulation Reset'),
]

for ep, name in sim_endpoints:
    req = urllib.request.Request(f'{base}{ep}', method='POST')
    with urllib.request.urlopen(req, timeout=5) as res:
        data = json.loads(res.read().decode())
        print(f"PASS [POST]: {name} -> {res.status} | {data.get('status', 'ok')}")

# 2. Test Recommendation Acknowledge
req = urllib.request.Request(f'{base}/api/recommendations/rec_queue_open_c3/acknowledge', method='POST')
with urllib.request.urlopen(req, timeout=5) as res:
    data = json.loads(res.read().decode())
    print(f"PASS [POST]: Acknowledge Rec -> {res.status} | {data}")

# 3. Test Video Feed Header (read first 512 bytes of infinite multipart stream)
req = urllib.request.Request(f'{base}/video-feed')
res = urllib.request.urlopen(req, timeout=5)
content_type = res.headers.get('Content-Type', '')
chunk = res.read(512)
res.close()
print(f"PASS [GET]: Video Feed Stream -> 200 | Content-Type: {content_type} | Received {len(chunk)} bytes", flush=True)

# 4. Check Intelligence Payload
with urllib.request.urlopen(f'{base}/api/dashboard/intelligence', timeout=5) as res:
    intel = json.loads(res.read().decode())
    print("\nPASS [GET]: Dashboard Intelligence Snapshot:", flush=True)
    print(f"  Store Status: {intel.get('store_status')}", flush=True)
    print(f"  Risks: {intel.get('risks')}", flush=True)
    print(f"  Primary Recommendation: {intel.get('primary_recommendation', {}).get('action')}", flush=True)
    print(f"  Active Recommendations Count: {len(intel.get('active_recommendations', []))}", flush=True)
    print(f"  Queue Forecasting Risk: {intel.get('queue_forecasting', {}).get('queue_risk')}", flush=True)
    print(f"  Crowd Prediction Risk: {intel.get('crowd_prediction', {}).get('crowd_risk')}", flush=True)
