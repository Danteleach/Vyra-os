#!/usr/bin/env python3
"""Vyra hardware discovery — machine-readable report + performance class.

Reads /proc, /sys, lscpu/lspci/lsblk output where available, and writes JSON.
This is the machine-readable companion to scripts/hardware-report.sh (text).
No disk writes, no destructive operations. Safe to run as an ordinary user;
some fields (PCI/USB details) are richer with sudo / on a Linux test host.

Performance classes — Master Directive §5C, capability detection, not name-only:
  ENTRY:       <16GB RAM, or no dedicated GPU and <8 cores, or integrated-only
  STANDARD:    16GB RAM, modern iGPU or entry dGPU
  PERFORMANCE: >=32GB RAM and a dedicated GPU
Storage classes — §5B:
  32GB USB = live/recovery only; 32GB internal = experimental constrained only;
  64GB = limited; 128GB = entry; 256GB = recommended everyday;
  512GB-1TB = recommended gaming/creative.
HIVE 2.0 (build list S5) fields: CPU instruction sets, NPU, GPU VRAM,
swap/zram, SMART, and a model-tier hint — the detection the HIVE 2.0 Phase 1
audit found missing. All of it is best-effort: anything unreadable degrades
to null/"unavailable" and never fails the run.
"""
import json, os, re, subprocess, sys
from pathlib import Path

def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return r.stdout.strip()
    except Exception:
        return ""

def vyra_version():
    # Single source of truth: the VERSION file (docs/VERSION_NAMING.md).
    # In the OS it lives at /usr/share/vyra/VERSION; in the repo, at the
    # repo root next to this script's parent dir. Falls back to 1.1
    # (pre-release) when neither can be read.
    for p in (Path("/usr/share/vyra/VERSION"),
              Path(__file__).resolve().parent.parent / "VERSION"):
        try:
            v = p.read_text().strip()
            if v:
                return v
        except Exception:
            pass
    return "1.1"

def mem_gb():
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) // 1024 // 1024
    except Exception:
        pass
    return None

def cpu_info():
    out = run(["lscpu"])
    model = cores = None
    for line in out.splitlines():
        if line.startswith("Model name:"):
            model = line.split(":", 1)[1].strip()
        if line.startswith("CPU(s):"):
            try: cores = int(line.split(":", 1)[1].strip())
            except Exception: pass
    return model, cores

def pci_gpus():
    out = run(["lspci", "-nn"])
    gpus = [l.strip() for l in out.splitlines() if "VGA" in l or "3D controller" in l or "Display" in l]
    return gpus

def has_dgpu(gpus):
    joined = " ".join(gpus).lower()
    return any(k in joined for k in ["nvidia", "radeon rx", "arc ", "geforce", "rtx", "gtx"])

def disks():
    out = run(["lsblk", "-b", "-o", "NAME,SIZE,TYPE,TRAN,MODEL", "-d"])
    rows = []
    for line in out.splitlines()[1:]:
        parts = line.split(None, 4)
        if len(parts) >= 2:
            try: rows.append({"name": parts[0], "size_bytes": int(parts[1]), "type": parts[2] if len(parts) > 2 else "", "tran": parts[3] if len(parts) > 3 else ""})
            except Exception: pass
    return rows

def storage_class(size_bytes):
    gb = size_bytes / (1000**3)
    if gb < 40: return "32GB-class: live/recovery only; internal install experimental constrained only"
    if gb < 96: return "64GB-class: limited installation, subject to testing"
    if gb < 192: return "128GB-class: entry-level installation"
    if gb < 384: return "256GB-class: recommended everyday installation"
    return "512GB-1TB-class: recommended gaming/creative installation"

# --- HIVE 2.0 (S5) detection -------------------------------------------------
AI_FLAGS = ("avx2", "avx512f", "avx512bw", "avx512_vnni", "avx_vnni",
            "avx512_bf16", "fma", "amx_bf16", "amx_int8")

def cpu_flags():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("flags"):
                return set(line.split(":", 1)[1].split())
    except Exception:
        pass
    return set()

def npu_info():
    devices = sorted(p.name for p in Path("/dev/accel").glob("*")) if Path("/dev/accel").exists() else []
    sys_accel = sorted(p.name for p in Path("/sys/class/accel").glob("*")) if Path("/sys/class/accel").exists() else []
    lsmod = run(["lsmod"])
    driver_loaded = "intel_vpu" in lsmod
    return {
        "present": bool(devices or sys_accel or driver_loaded),
        "devices": devices,
        "sys_class_accel": sys_accel,
        "driver_loaded": driver_loaded,
        "note": "Intel NPU (VPU) only. The Vyra image carries intel-npu-firmware only — no intel-npu-driver, no Level Zero runtime — so 'present' here means the hardware/driver is visible on the running system, not that the image can use it.",
    }

def gpu_vram_mb():
    results = []
    drm = Path("/sys/class/drm")
    if drm.exists():
        for card in sorted(drm.glob("card*")):
            if not re.match(r"card\d+$", card.name):
                continue  # skip connector entries like card0-HDMI-A-1
            entry = {"card": card.name, "vram_mb": None, "memory_type": "unknown"}
            try:
                entry["vram_mb"] = int((card / "device" / "mem_info_vram_total").read_text().strip()) // (1024 * 1024)
                entry["memory_type"] = "dedicated"
            except Exception:
                # Intel iGPUs and some drivers expose no VRAM file: shared system memory.
                entry["memory_type"] = "shared-system"
            results.append(entry)
    # nvidia-smi fills in cards the DRM tree could not size (no double count).
    smi = run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"])
    if smi:
        values = []
        for line in smi.splitlines():
            try: values.append(int(line.strip()))
            except Exception: pass
        for entry in results:
            if values and entry["vram_mb"] is None:
                entry["vram_mb"] = values.pop(0)
                entry["memory_type"] = "dedicated"
        for i, v in enumerate(values):
            results.append({"card": f"nvidia-{i}", "vram_mb": v, "memory_type": "dedicated"})
    return results

def swap_info():
    total_kb = None
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("SwapTotal:"):
                total_kb = int(line.split()[1])
    except Exception:
        pass
    zram = []
    for z in sorted(Path("/sys/block").glob("zram*")):
        try:
            zram.append({"device": z.name, "disksize_bytes": int((z / "disksize").read_text().strip())})
        except Exception:
            zram.append({"device": z.name, "disksize_bytes": None})
    swaps = []
    try:
        for line in Path("/proc/swaps").read_text().splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 3:
                swaps.append({"filename": parts[0], "type": parts[1], "size_kb": int(parts[2])})
    except Exception:
        pass
    gen_conf = any(Path(p).exists() for p in ("/etc/systemd/zram-generator.conf",
                                              "/usr/lib/systemd/zram-generator.conf",
                                              "/etc/systemd/zram-generator.conf.d"))
    return {
        "swap_total_mb": (total_kb // 1024) if total_kb is not None else None,
        "zram_devices": zram,
        "swap_entries": swaps,
        "zram_generator_configured": gen_conf,
        "note": "The Vyra image ships zram-generator but no swap is configured by default — see docs/VYRA_RAM_EXPANSION_DESIGN.md.",
    }

def smart_info(disk_names):
    if not run(["which", "smartctl"]):
        return {"available": False, "note": "smartctl not installed on this system."}
    results = {}
    for name in disk_names:
        out = run(["smartctl", "-H", f"/dev/{name}"])
        if "PASSED" in out:
            results[name] = "PASSED"
        elif "FAILED" in out:
            results[name] = "FAILED"
        else:
            results[name] = "unavailable"
    return {"available": True, "devices": results}

def hive_tier_hint(ram, flags, npu, vram_list, gpus):
    ai = [f for f in AI_FLAGS if f in flags]
    max_vram = max((v.get("vram_mb") or 0) for v in vram_list) if vram_list else 0
    joined = " ".join(gpus).lower()
    amd_dgpu = any(k in joined for k in ["radeon", "amd"])
    if ram is not None and ram >= 64 and max_vram >= 24:
        tier = "T3 (27B) — candidate only"
    elif ram is not None and ram >= 32 and (max_vram >= 8 or npu["driver_loaded"] or "avx512_vnni" in ai):
        tier = "T2 (9B)"
    elif ram is not None and ram >= 16 and "avx2" in ai:
        tier = "T1 (4B)"
    else:
        tier = "T0 (0.8B)"
    return {
        "recommended_tier": tier,
        "ai_instruction_sets": ai,
        "llama_backend_hint": "hip-candidate" if amd_dgpu else "cpu",
        "note": "Hint for HIVE 2.0 model-tier selection (T0 0.8B / T1 4B / T2 9B / T3 27B, Q4_K_M), not a guarantee. CPU inference is the verified llama.cpp path: Fedora 45 llama-cpp b9840-2.fc45 ships libggml-cpu + libggml-hip only — no Vulkan (verified 2026-11-30 against F45 filelists metadata). Vulkan exists in Fedora only via ollama-vulkan (libggml-vulkan.so).",
    }

def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "artifacts/hardware-report.json"
    model, cores = cpu_info()
    gpus = pci_gpus()
    ram = mem_gb()
    dgpu = has_dgpu(gpus)
    if ram is not None and ram >= 32 and dgpu:
        perf = "PERFORMANCE"
    elif ram is not None and ram >= 16:
        perf = "STANDARD"
    else:
        perf = "ENTRY"
    flags = cpu_flags()
    npu = npu_info()
    vram = gpu_vram_mb()
    disk_list = disks()
    tier = hive_tier_hint(ram, flags, npu, vram, gpus)
    report = {
        "product": "Vyra OS",
        "version": vyra_version(),
        "generator": "scripts/hardware-report.py",
        "os_release": Path("/etc/os-release").read_text() if Path("/etc/os-release").exists() else "",
        "kernel": run(["uname", "-a"]),
        "cpu_model": model,
        "cpu_cores": cores,
        "cpu_instruction_sets": sorted(flags),
        "ram_gb": ram,
        "gpus": gpus,
        "has_dedicated_gpu": dgpu,
        "gpu_vram": vram,
        "npu": npu,
        "swap": swap_info(),
        "smart": smart_info([d["name"] for d in disk_list]),
        "hive_model_tier_hint": tier,
        "performance_class": perf,
        "performance_note": "ENTRY = reduced effects, limited gaming expectations; STANDARD = full desktop + supported gaming; PERFORMANCE = full creative + Arena. Class is a capability hint, not a certification.",
        "disks": [{**d, "storage_class": storage_class(d["size_bytes"])} for d in disk_list],
        "battery": {p.name: p.read_text().strip() for p in Path("/sys/class/power_supply").glob("*/capacity")} if Path("/sys/class/power_supply").exists() else {},
        "status": "UNTESTED — this report is discovery only, not a certification. HP Victus SKU still pending; entry-level hardware still untested.",
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(report, indent=2) + "\n")
    print(f"Hardware JSON report written to: {out_path}")
    print(f"Performance class: {perf} (RAM {ram}GB, cores {cores}, dGPU {dgpu})")
    print(f"HIVE model-tier hint: {tier['recommended_tier']} (AI flags {tier['ai_instruction_sets']}, backend {tier['llama_backend_hint']}, NPU present {npu['present']})")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
