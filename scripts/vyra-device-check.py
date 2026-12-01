#!/usr/bin/env python3
"""VYRA device compatibility check (build 29).

Reads a device profile (vyra-devices/*.json) and reports, per component,
what mainline Linux already proves and what Vyra OS itself has or has
not done. It never claims Vyra boots on a device unless a Vyra image
has actually booted on it.

Usage:
  vyra-device-check.py list
  vyra-device-check.py check <device-id>   (e.g. retroid-pocket-5)
  vyra-device-check.py check --all
Exit 0 = every profile read is valid JSON with the required fields.
Exit 1 = a profile is missing or invalid.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEVICE_DIRS = [Path("/usr/share/vyra/devices"),
               HERE.parent / "vyra-devices",
               HERE / "vyra-devices"]

REQUIRED = ["device", "soc", "cpu", "gpu", "ram", "storage", "display",
            "vyra_status"]

def find_devices():
    for d in DEVICE_DIRS:
        if d.exists():
            return sorted(d.glob("*.json"))
    return []

def load(p):
    return json.loads(p.read_text())

def check_one(p):
    try:
        prof = load(p)
    except Exception as e:
        print("[FAIL] %s — not valid JSON: %s" % (p.name, e))
        return False
    missing = [k for k in REQUIRED if k not in prof]
    if missing:
        print("[FAIL] %s — missing fields: %s" % (p.name, ", ".join(missing)))
        return False
    vs = prof["vyra_status"]
    print("=== %s ===" % prof["device"])
    print("SoC: %s | GPU: %s | RAM: %s | Display: %s" %
          (prof["soc"], prof["gpu"], prof["ram"], prof["display"]))
    print("Vyra status: %s — %s" %
          (vs.get("status"), vs.get("reason", "")))
    mainline = prof.get("component_status_under_mainline_linux", {})
    if mainline:
        working = [k for k, v in mainline.items()
                   if str(v).lower().startswith("working")]
        unverified = [k for k, v in mainline.items()
                      if "UNVERIFIED" in str(v)]
        print("Mainline Linux: %d components working, %d unverified"
              % (len(working), len(unverified)))
        for k, v in mainline.items():
            print("  %-18s %s" % (k, v))
    print("[PASS] %s — profile valid" % p.name)
    return True

def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("list", "check"):
        print(__doc__)
        return 1
    if sys.argv[1] == "list":
        for p in find_devices():
            try:
                print("%s — %s" % (p.stem, load(p)["device"]))
            except Exception as e:
                print("%s — INVALID (%s)" % (p.stem, e))
        return 0
    ok = True
    if len(sys.argv) >= 3 and sys.argv[2] == "--all":
        for p in find_devices():
            ok = check_one(p) and ok
        print("DEVICE CHECK: %s" % ("PASS" if ok else "FAIL"))
        return 0 if ok else 1
    if len(sys.argv) < 3:
        print("usage: vyra-device-check.py check <device-id>", file=sys.stderr)
        return 1
    want = sys.argv[2]
    for p in find_devices():
        if p.stem == want:
            good = check_one(p)
            print("DEVICE CHECK: %s" % ("PASS" if good else "FAIL"))
            return 0 if good else 1
    print("No device profile: %s" % want, file=sys.stderr)
    return 1

if __name__ == "__main__":
    sys.exit(main())
