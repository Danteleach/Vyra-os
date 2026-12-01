#!/usr/bin/env python3
"""Test harness for scripts/vyra-hive-eligibility.py.

Builds fake /sys and /proc trees in /tmp and runs the eligibility scenarios
from the directive, including the exact-70% battery edge (70% unplugged does
NOT qualify; 71% does). No system state is read or changed. Exit 0 = all pass.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "vyra-hive-eligibility.py"


def make_tree(root, *, plugged, battery, load1, mem_avail_mb, cores_hint=None):
    sysfs = Path(root) / "sys" / "class" / "power_supply"
    proc = Path(root) / "proc"
    sysfs.mkdir(parents=True)
    proc.mkdir(parents=True)
    ac = sysfs / "AC0"
    ac.mkdir()
    (ac / "online").write_text("1" if plugged else "0")
    if battery is not None:
        bat = sysfs / "BAT0"
        bat.mkdir()
        (bat / "capacity").write_text(str(battery))
    (proc / "loadavg").write_text(f"{load1} 0.50 0.25 1/100 1\n")
    (proc / "meminfo").write_text(
        f"MemTotal:       16384000 kB\nMemAvailable:   {mem_avail_mb * 1024} kB\n")
    return sysfs.parent.parent, proc


def run_case(name, *, plugged, battery, load1, mem_avail_mb, config, report=None, expect):
    with tempfile.TemporaryDirectory(prefix="vyra-elig-") as td:
        sys_root, proc_root = make_tree(td, plugged=plugged, battery=battery,
                                        load1=load1, mem_avail_mb=mem_avail_mb)
        cfg_path = Path(td) / "hive.json"
        cfg_path.write_text(json.dumps(config))
        report_path = None
        if report is not None:
            report_path = Path(td) / "hw.json"
            report_path.write_text(json.dumps(report))
        cmd = [sys.executable, str(SCRIPT), "--sysfs-root", str(Path(td) / "sys"),
               "--proc-root", str(Path(td) / "proc"), "--config", str(cfg_path),
               "--json"]
        if report_path:
            cmd += ["--report", str(report_path)]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        result = json.loads(r.stdout)
        ok = result["eligible"] == expect
        print(f"{'PASS' if ok else 'FAIL'}  {name}: eligible={result['eligible']} (expected {expect})"
              + ("" if ok else f"  reasons={result['reasons']}"))
        return ok


def main():
    base_cfg = {"master": True, "collective_opt_in": True, "network_profile": "home-wifi"}
    t1_report = {"hive_model_tier_hint": {"recommended_tier": "T1 (4B)"}}
    t0_report = {"hive_model_tier_hint": {"recommended_tier": "T0 (0.8B)"}}
    cases = [
        ("master off -> ineligible",
         dict(plugged=True, battery=100, load1=0.2, mem_avail_mb=8000,
              config={**base_cfg, "master": False}, expect=False)),
        ("opt-in off -> ineligible",
         dict(plugged=True, battery=100, load1=0.2, mem_avail_mb=8000,
              config={**base_cfg, "collective_opt_in": False}, expect=False)),
        ("plugged in + home-wifi + healthy + T1 -> eligible",
         dict(plugged=True, battery=100, load1=0.2, mem_avail_mb=8000,
              config=base_cfg, report=t1_report, expect=True)),
        ("battery 65% unplugged -> ineligible",
         dict(plugged=False, battery=65, load1=0.2, mem_avail_mb=8000,
              config=base_cfg, report=t1_report, expect=False)),
        ("battery exactly 70% unplugged -> ineligible (strict rule)",
         dict(plugged=False, battery=70, load1=0.2, mem_avail_mb=8000,
              config=base_cfg, report=t1_report, expect=False)),
        ("battery 71% unplugged -> eligible",
         dict(plugged=False, battery=71, load1=0.2, mem_avail_mb=8000,
              config=base_cfg, report=t1_report, expect=True)),
        ("metered network -> ineligible",
         dict(plugged=True, battery=100, load1=0.2, mem_avail_mb=8000,
              config={**base_cfg, "network_profile": "metered"}, report=t1_report, expect=False)),
        ("unknown network -> ineligible (counts as metered)",
         dict(plugged=True, battery=100, load1=0.2, mem_avail_mb=8000,
              config={**base_cfg, "network_profile": "unknown"}, report=t1_report, expect=False)),
        ("high load -> ineligible",
         dict(plugged=True, battery=100, load1=99.0, mem_avail_mb=8000,
              config=base_cfg, report=t1_report, expect=False)),
        ("low free RAM -> ineligible",
         dict(plugged=True, battery=100, load1=0.2, mem_avail_mb=512,
              config=base_cfg, report=t1_report, expect=False)),
        ("T0 tier -> ineligible (too small to donate)",
         dict(plugged=True, battery=100, load1=0.2, mem_avail_mb=8000,
              config=base_cfg, report=t0_report, expect=False)),
        ("no config file at all -> ineligible (off by default)",
         dict(plugged=True, battery=100, load1=0.2, mem_avail_mb=8000,
              config=None, expect=False)),
    ]
    results = []
    for name, kw in cases:
        if kw["config"] is None:
            # No config: point at a path that does not exist.
            with tempfile.TemporaryDirectory(prefix="vyra-elig-") as td:
                sys_root, proc_root = make_tree(td, plugged=kw["plugged"], battery=kw["battery"],
                                                load1=kw["load1"], mem_avail_mb=kw["mem_avail_mb"])
                r = subprocess.run([sys.executable, str(SCRIPT), "--sysfs-root", str(Path(td) / "sys"),
                                    "--proc-root", str(Path(td) / "proc"),
                                    "--config", str(Path(td) / "no-such.json"), "--json"],
                                   capture_output=True, text=True, timeout=30)
                result = json.loads(r.stdout)
                ok = result["eligible"] == kw["expect"]
                print(f"{'PASS' if ok else 'FAIL'}  {name}: eligible={result['eligible']} (expected {kw['expect']})")
                results.append(ok)
        else:
            results.append(run_case(name, **kw))
    passed = sum(results)
    print(f"\n{passed}/{len(results)} checks passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
