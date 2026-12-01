#!/usr/bin/env python3
"""Vyra HIVE eligibility — can this device donate to / consume from the Collective?

Implements the HIVE 2.0 eligibility rules (directive §4 / build list P2) as a
pure checker: it reads power, network, opt-in, health and headroom state and
reports eligible/ineligible with reasons. It never changes system state.

Rules (exact, from the directive):
  power:   plugged in OR battery > 70% STRICTLY (exactly 70% does NOT qualify
           unless plugged in).
  network: user-DESIGNATED unmetered profile only — home Wi-Fi, public hotspot,
           or unlimited mobile. Metered is rejected by default. Unknown (or no
           designation) counts as metered. NetworkManager's metered flag is
           often unknown/guessed, so it is reported as a hint only, never a
           decision input (deep-dive correction 9).
  opt-in:  master switch ON and collective opt-in ON. Master OFF means no
           donating AND no consuming (symmetric participation).
  health:  1-minute load below the core count, and at least 2 GiB RAM
           available (the main user's reserve).
  headroom: from the hardware report (if given): T0 machines do not donate;
           T1+ donate within limits derived from free RAM.

Config (JSON, default ~/.config/vyra/hive.json, else /etc/vyra/hive.conf):
  {"master": true, "collective_opt_in": true,
   "network_profile": "home-wifi" | "public-hotspot" | "unlimited-mobile"
                      | "metered" | "unknown"}
Defaults (no config file): master OFF, opt-in OFF, network "unknown" — the
Collective is off by default and requires an explicit opt-in.

For testing, --sysfs-root and --proc-root redirect the /sys and /proc reads
to a fixture tree (see scripts/hive-eligibility-test.py).
Python 3 stdlib only. Safe to run as an ordinary user.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

UNMETERED_PROFILES = ("home-wifi", "public-hotspot", "unlimited-mobile")
RESERVE_RAM_MB = 2048


def read_int(path):
    try:
        return int(Path(path).read_text().strip())
    except Exception:
        return None


def load_config(path):
    if path:
        p = Path(path)
    else:
        p = Path.home() / ".config" / "vyra" / "hive.json"
        if not p.is_file():
            p = Path("/etc/vyra/hive.conf")
    try:
        cfg = json.loads(p.read_text())
        if isinstance(cfg, dict):
            return cfg
    except Exception:
        pass
    return {}


def check_power(sysfs_root):
    """Returns (ok, detail)."""
    ps = Path(sysfs_root) / "class" / "power_supply"
    plugged = False
    battery_pct = None
    if ps.is_dir():
        for ac in ps.glob("AC*"):
            if read_int(ac / "online") == 1:
                plugged = True
        for bat in ps.glob("BAT*"):
            cap = read_int(bat / "capacity")
            if cap is not None:
                battery_pct = cap
    if plugged:
        return True, {"plugged_in": True, "battery_pct": battery_pct, "rule": "plugged in"}
    if battery_pct is not None and battery_pct > 70:
        return True, {"plugged_in": False, "battery_pct": battery_pct, "rule": "battery > 70%"}
    if battery_pct is not None:
        return False, {"plugged_in": False, "battery_pct": battery_pct,
                       "rule": f"battery {battery_pct}% is not > 70% and not plugged in"}
    return False, {"plugged_in": False, "battery_pct": None,
                   "rule": "no AC adapter or battery state readable"}


def check_network(cfg):
    profile = cfg.get("network_profile", "unknown")
    if profile in UNMETERED_PROFILES:
        return True, {"profile": profile, "rule": "user-designated unmetered"}
    return False, {"profile": profile,
                   "rule": "metered or unknown — designate an unmetered profile (home-wifi / public-hotspot / unlimited-mobile) to qualify"}


def nm_metered_hint():
    """NetworkManager's view, as a hint only (often unknown/guessed)."""
    try:
        r = subprocess.run(["nmcli", "-t", "-f", "NAME,METERED", "connection", "show", "--active"],
                           capture_output=True, text=True, timeout=10)
        if r.returncode != 0:
            return None
        return [line for line in r.stdout.strip().splitlines() if line]
    except Exception:
        return None


def check_health(proc_root):
    try:
        load1 = float(Path(proc_root, "loadavg").read_text().split()[0])
    except Exception:
        load1 = None
    cores = os.cpu_count() or 1
    mem_avail_mb = None
    try:
        for line in Path(proc_root, "meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                mem_avail_mb = int(line.split()[1]) // 1024
    except Exception:
        pass
    ok = True
    reasons = []
    if load1 is not None and load1 >= cores:
        ok = False
        reasons.append(f"1-min load {load1} >= {cores} cores")
    if mem_avail_mb is not None and mem_avail_mb < RESERVE_RAM_MB:
        ok = False
        reasons.append(f"only {mem_avail_mb} MB RAM available (reserve is {RESERVE_RAM_MB} MB)")
    return ok, {"load_1min": load1, "cores": cores, "mem_available_mb": mem_avail_mb,
                "rule": "; ".join(reasons) if reasons else "load below core count, reserve RAM available"}


def donation_limits(report, mem_avail_mb):
    """How much this device may donate, from its model tier + free RAM."""
    tier = None
    if report:
        tier = (report.get("hive_model_tier_hint") or {}).get("recommended_tier", "")
    if tier and tier.startswith("T0"):
        return {"may_donate": False, "max_concurrent_tasks": 0, "max_ram_mb": 0,
                "rule": "T0 tier: too small to donate (consume-only)"}
    free = mem_avail_mb if mem_avail_mb is not None else 0
    budget = max(0, (free - RESERVE_RAM_MB) // 2)
    return {"may_donate": budget > 0, "max_concurrent_tasks": 2 if budget > 0 else 0,
            "max_ram_mb": budget,
            "rule": f"half of RAM above the {RESERVE_RAM_MB} MB reserve"}


def evaluate(sysfs_root="/sys", proc_root="/proc", config_path=None, report_path=None):
    cfg = load_config(config_path)
    report = None
    if report_path:
        try:
            report = json.loads(Path(report_path).read_text())
        except Exception:
            report = None
    checks = {}
    reasons = []

    master = bool(cfg.get("master", False))
    opt_in = bool(cfg.get("collective_opt_in", False))
    checks["opt_in"] = {"master": master, "collective_opt_in": opt_in,
                        "rule": "master switch and collective opt-in must both be ON"}
    if not master:
        reasons.append("master switch is OFF (no donating and no consuming)")
    elif not opt_in:
        reasons.append("collective opt-in is OFF")

    power_ok, power = check_power(sysfs_root)
    checks["power"] = power
    if not power_ok:
        reasons.append("power: " + power["rule"])

    net_ok, net = check_network(cfg)
    checks["network"] = net
    if not net_ok:
        reasons.append("network: " + net["rule"])
    hint = nm_metered_hint()
    if hint is not None:
        checks["network"]["nm_hint"] = hint

    health_ok, health = check_health(proc_root)
    checks["health"] = health
    if not health_ok:
        reasons.append("health: " + health["rule"])

    limits = donation_limits(report, health["mem_available_mb"])
    checks["headroom"] = limits
    if not limits["may_donate"]:
        reasons.append("headroom: " + limits["rule"])

    eligible = not reasons
    return {
        "eligible": eligible,
        "reasons": reasons,
        "checks": checks,
        "donation_limits": limits,
    }


def main():
    ap = argparse.ArgumentParser(prog="vyra-hive-eligibility",
                                 description="Check whether this device may join the VYRA HIVE Collective.")
    ap.add_argument("--config", help="Hive config JSON (default ~/.config/vyra/hive.json, else /etc/vyra/hive.conf)")
    ap.add_argument("--report", help="Hardware report JSON from scripts/hardware-report.py (for the tier hint)")
    ap.add_argument("--sysfs-root", default="/sys", help="For tests: fake /sys tree")
    ap.add_argument("--proc-root", default="/proc", help="For tests: fake /proc tree")
    ap.add_argument("--json", action="store_true", help="Print only the JSON result")
    args = ap.parse_args()
    result = evaluate(args.sysfs_root, args.proc_root, args.config, args.report)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("ELIGIBLE" if result["eligible"] else "NOT ELIGIBLE")
        for r in result["reasons"]:
            print(f"  - {r}")
        print(json.dumps(result["checks"], indent=2))
    return 0 if result["eligible"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
