"""
Smart India Hackathon (SIH) - Edge Retail Intelligence Platform
Interactive Judge Demo Controller (demo_controller.py)

Allows the presenter to trigger live demo scenarios on cue during judge Q&A:
  [1] Normal Store Flow (Baseline)
  [2] Trigger Checkout Queue Bottleneck Surge (Alert Banner & Dwell Timer)
  [3] Deplete Aisle 1 Shelf (Triggers Immediate Out-of-Stock Alert)
  [4] Proactive Crowd Surge (+30 min Forecast Spike & Gate Recommendation)
  [5] Reset All Systems to Clean State
  [6] Run Live DPDP Act 2023 / GDPR Privacy Compliance Audit
"""

import sys
import time
import requests

BASE_URL = "http://localhost:8000"

def banner():
    print("\n" + "=" * 65)
    print("  SIH 2026: LIVE JUDGE DEMONSTRATION CONTROLLER")
    print("  On-Device Edge Retail Intelligence Platform")
    print("=" * 65)
    print("  [1] Normal Store Flow (Baseline)")
    print("  [2] Trigger Queue Bottleneck (Wait > 120s, Flash Alert Banner)")
    print("  [3] Trigger Shelf Depletion (Aisle 1 Stock-Out Alert)")
    print("  [4] Trigger Crowd Surge (Predictive +15m/+30m Horizon Spike)")
    print("  [5] Reset All Simulation Parameters to Baseline")
    print("  [6] Run On-Device Privacy & DPDP Act Compliance Audit")
    print("  [7] Export Last 24h Telemetry to CSV")
    print("  [Q] Exit")
    print("=" * 65)

def check_server():
    try:
        r = requests.get(f"{BASE_URL}/health", timeout=2.0)
        return r.status_code == 200
    except Exception:
        return False

def main():
    if not check_server():
        print(f"[ERROR] Cannot connect to server at {BASE_URL}.")
        print("[INFO] Start the server first with: python run.py --integrated (or start.bat)")
        sys.exit(1)

    print(f"[CONNECTED] Edge Platform is active at {BASE_URL}")

    while True:
        banner()
        choice = input("\nSelect Scenario [1-7 or Q]: ").strip().lower()

        if choice == "1":
            print("\n[SCENARIO 1] Setting baseline store flow...")
            requests.post(f"{BASE_URL}/api/simulation/reset")
            print("-> Baseline restored. Watch dashboard occupancy normalize.")

        elif choice == "2":
            print("\n[SCENARIO 2] Triggering Checkout Bottleneck Surge...")
            r = requests.post(f"{BASE_URL}/api/simulation/queue/surge")
            print(f"-> Queue surge triggered: {r.json().get('message', 'OK')}")
            print("-> Point judges to the Alert Banner and Queue List flashing RED!")

        elif choice == "3":
            print("\n[SCENARIO 3] Depleting Aisle 1 Shelf...")
            r = requests.post(f"{BASE_URL}/api/simulation/shelf/deplete")
            print(f"-> Shelf depleted: {r.json().get('message', 'OK')}")
            print("-> Point judges to the Shelf Grid: 'OUT_OF_STOCK' alert triggered.")

        elif choice == "4":
            print("\n[SCENARIO 4] Triggering Predictive Crowd Influx...")
            r = requests.post(f"{BASE_URL}/api/simulation/crowd/surge")
            print(f"-> Crowd influx active: {r.json().get('message', 'OK')}")
            print("-> Point judges to the Predictive Horizon (+15m / +30m forecasting).")

        elif choice == "5":
            print("\n[SCENARIO 5] Resetting all parameters...")
            r = requests.post(f"{BASE_URL}/api/simulation/reset")
            print(f"-> Reset complete: {r.json().get('message', 'OK')}")

        elif choice == "6":
            print("\n[SCENARIO 6] Running Live Privacy Compliance Audit...")
            from edge_profiler import run_privacy_audit
            audit = run_privacy_audit()
            print("\n--- OFFICIAL COMPLIANCE CERTIFICATE ---")
            print(f"Air-Gap Status     : {'COMPLIANT (Zero Outbound WAN Calls)' if audit['wan_leakage_free'] else 'NON-COMPLIANT'}")
            print(f"Video Storage Status: {'COMPLIANT (Zero Raw Frames Stored)' if audit['disk_storage_free'] else 'NON-COMPLIANT'}")
            print(f"DPDP Act 2023 S.4  : {'100% VERIFIED' if audit['audit_passed'] else 'FAILED'}")
            print("----------------------------------------\n")

        elif choice == "7":
            print("\n[SCENARIO 7] Exporting 24h Telemetry CSV...")
            r = requests.get(f"{BASE_URL}/api/telemetry/export")
            with open("demo_telemetry_export.csv", "wb") as f:
                f.write(r.content)
            print("-> Saved to demo_telemetry_export.csv")

        elif choice in ["q", "exit"]:
            print("Exiting controller. Good luck with the judges!")
            break
        else:
            print("[!] Invalid selection.")

if __name__ == "__main__":
    main()
