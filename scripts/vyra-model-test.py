#!/usr/bin/env python3
"""Test harness for scripts/vyra-model-setup.sh.

Runs the setup script against fixture hardware reports and stubbed
`ollama` / `systemctl` / `curl` binaries — no Ollama install, no network,
no model download. Exit 0 = all pass.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "vyra-model-setup.sh"
MODEL_DIR = HERE / "vyra-model"
VERIFIED_TAGS = {"qwen3.5:0.8b", "qwen3.5:2b", "qwen3.5:4b", "qwen3.5:9b", "qwen3.5:27b"}
# Verified download-size ranges (GB) from the Ollama library, 2026-11-30.
SIZE_RANGES = {"qwen3.5:0.8b": (1.2, 1.3), "qwen3.5:4b": (3.3, 4.0),
               "qwen3.5:9b": (6.6, 7.6), "qwen3.5:27b": (17.0, 20.0)}

OLLAMA_STUB = """#!/usr/bin/env bash
# Stub ollama: state in $OLLAMA_STUB_STATE (models.txt, calls.log).
echo "ollama $*" >> "$OLLAMA_STUB_STATE/calls.log"
case "$1" in
  list)
    printf 'NAME\\tID\\tSIZE\\tMODIFIED\\n'
    [ -f "$OLLAMA_STUB_STATE/models.txt" ] && while read -r m; do
      printf '%s\\tdeadbeef\\t1.0 GB\\tjust now\\n' "$m"
    done < "$OLLAMA_STUB_STATE/models.txt"
    ;;
  pull) echo "$2" >> "$OLLAMA_STUB_STATE/models.txt" ;;
  create) cp "$4" "$OLLAMA_STUB_STATE/rendered-Modelfile"; echo "vyra" >> "$OLLAMA_STUB_STATE/models.txt" ;;
  show) grep -qx "vyra" "$OLLAMA_STUB_STATE/models.txt" ;;
  run) echo "Hello from Vyra (stub)." ;;
  --version) echo "ollama version 0.24.0 (stub)" ;;
esac
exit 0
"""
SYSTEMCTL_STUB = """#!/usr/bin/env bash
echo "systemctl $*" >> "$OLLAMA_STUB_STATE/calls.log"
exit 0
"""
CURL_STUB = "#!/usr/bin/env bash\nexit 0\n"


def make_stubs(td):
    bindir = Path(td) / "bin"
    state = Path(td) / "state"
    bindir.mkdir()
    state.mkdir()
    (state / "models.txt").write_text("")
    (state / "calls.log").write_text("")
    for name, body in (("ollama", OLLAMA_STUB), ("systemctl", SYSTEMCTL_STUB), ("curl", CURL_STUB)):
        p = bindir / name
        p.write_text(body)
        p.chmod(0o755)
    env = dict(os.environ)
    env["PATH"] = str(bindir) + ":" + env["PATH"]
    env["OLLAMA_STUB_STATE"] = str(state)
    return env, state


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj))
    return str(path)


def run_script(env, *args):
    return subprocess.run([str(SCRIPT), *args], capture_output=True, text=True,
                          env=env, timeout=60)


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f" — {detail}" if detail and not ok else ""))
    return ok


def main():
    results = []

    # 1. tier-map.json is valid and every tag is a verified Ollama tag.
    tier_map = json.loads((MODEL_DIR / "tier-map.json").read_text())
    ok = True
    for tier, row in tier_map["tiers"].items():
        tag = row["ollama_tag"]
        if tag not in VERIFIED_TAGS:
            ok = False
        lo, hi = SIZE_RANGES.get(tag, (0, 999))
        if not (lo <= row["download_gb"] <= hi):
            ok = False
    results.append(check("tier-map: all tags verified, sizes in range", ok))

    # 2-10. select cases. Default cap is T1 (owner budget 2026-11-30: 5 GB
    # engine+model + 1 GB learning buffer); --max-tier changes it. The
    # original 20% cap (T0) is still available via --max-tier T0.
    # stepped_down means the final tier differs from the hardware tier
    # (by VRAM step-down or by the cap).
    tag_to_tier = {"qwen3.5:0.8b": "T0", "qwen3.5:4b": "T1", "qwen3.5:9b": "T2", "qwen3.5:27b": "T3"}
    select_cases = [
        ("select T1 + 8 GB VRAM -> 4b (default)", {"hive_model_tier_hint": {"recommended_tier": "T1 (4B)"},
         "gpu_vram": [8192], "memory": {"total_gb": 16}}, None, "qwen3.5:4b"),
        ("select T2 + 12 GB VRAM, default cap T1 -> 4b", {"hive_model_tier_hint": {"recommended_tier": "T2 (9B)"},
         "gpu_vram": [12288], "memory": {"total_gb": 16}}, None, "qwen3.5:4b"),
        ("select T3 + 8 GB VRAM -> steps down to 4b", {"hive_model_tier_hint": {"recommended_tier": "T3 (27B)"},
         "gpu_vram": [8192], "memory": {"total_gb": 32}}, None, "qwen3.5:4b"),
        ("select no GPU + 16 GB RAM -> 4b (CPU)", {"hive_model_tier_hint": {"recommended_tier": "T1 (4B)"},
         "gpu_vram": [], "memory": {"total_gb": 16}}, None, "qwen3.5:4b"),
        ("select no GPU + 4 GB RAM -> 0.8b (CPU)", {"hive_model_tier_hint": {"recommended_tier": "T0 (0.8B)"},
         "gpu_vram": [], "memory": {"total_gb": 4}}, None, "qwen3.5:0.8b"),
        ("select T1 + 8 GB VRAM, --max-tier T0 -> 0.8b (20% cap)", {"hive_model_tier_hint": {"recommended_tier": "T1 (4B)"},
         "gpu_vram": [8192], "memory": {"total_gb": 16}}, "T0", "qwen3.5:0.8b"),
        ("select T2 + 6 GB VRAM, --max-tier T1 -> steps down to 4b", {"hive_model_tier_hint": {"recommended_tier": "T2 (9B)"},
         "gpu_vram": [6144], "memory": {"total_gb": 16}}, "T1", "qwen3.5:4b"),
        ("select T2 + 12 GB VRAM, --max-tier T2 -> 9b", {"hive_model_tier_hint": {"recommended_tier": "T2 (9B)"},
         "gpu_vram": [12288], "memory": {"total_gb": 16}}, "T2", "qwen3.5:9b"),
        ("select T3 + 8 GB VRAM, --max-tier T3 -> steps down to 4b", {"hive_model_tier_hint": {"recommended_tier": "T3 (27B)"},
         "gpu_vram": [8192], "memory": {"total_gb": 32}}, "T3", "qwen3.5:4b"),
    ]
    for name, report, max_tier, want_tag in select_cases:
        with tempfile.TemporaryDirectory(prefix="vyra-model-") as td:
            env, _ = make_stubs(td)
            env["VYRA_MODEL_DIR"] = str(MODEL_DIR)
            env["VYRA_HW_REPORT"] = write_json(Path(td) / "hw.json", report)
            args = ["select"]
            if max_tier:
                args += ["--max-tier", max_tier]
            r = run_script(env, *args)
            try:
                sel = json.loads(r.stdout)
                want_stepdown = tag_to_tier[want_tag] != report["hive_model_tier_hint"]["recommended_tier"].split(" ")[0]
                ok = (r.returncode == 0 and sel["ollama_tag"] == want_tag
                      and sel["stepped_down"] == want_stepdown)
            except Exception:
                ok = False
            results.append(check(name, ok, r.stdout.strip()[:200] + r.stderr.strip()[:200]))

    # 8. setup refuses a metered download (exit 2, no pull, no create).
    with tempfile.TemporaryDirectory(prefix="vyra-model-") as td:
        env, state = make_stubs(td)
        env["VYRA_MODEL_DIR"] = str(MODEL_DIR)
        env["VYRA_HW_REPORT"] = write_json(Path(td) / "hw.json",
            {"hive_model_tier_hint": {"recommended_tier": "T1 (4B)"}, "gpu_vram": [8192], "memory": {"total_gb": 16}})
        env["VYRA_HIVE_CONFIG"] = write_json(Path(td) / "hive.json",
            {"master": True, "collective_opt_in": True, "network_profile": "metered"})
        r = run_script(env, "setup")
        log = (state / "calls.log").read_text()
        ok = (r.returncode == 2 and "ollama pull" not in log and "ollama create" not in log
              and "metered" in (r.stdout + r.stderr))
        results.append(check("setup refuses metered download (exit 2, no pull)", ok,
                             f"rc={r.returncode} log={log!r} out={r.stdout.strip()[:150]}"))

    # 9. setup on home-wifi pulls, creates, renders the Modelfile, verifies.
    with tempfile.TemporaryDirectory(prefix="vyra-model-") as td:
        env, state = make_stubs(td)
        env["VYRA_MODEL_DIR"] = str(MODEL_DIR)
        env["VYRA_HW_REPORT"] = write_json(Path(td) / "hw.json",
            {"hive_model_tier_hint": {"recommended_tier": "T1 (4B)"}, "gpu_vram": [8192], "memory": {"total_gb": 16}})
        env["VYRA_HIVE_CONFIG"] = write_json(Path(td) / "hive.json",
            {"master": True, "collective_opt_in": True, "network_profile": "home-wifi"})
        r = run_script(env, "setup")
        log = (state / "calls.log").read_text()
        rendered = (state / "rendered-Modelfile").read_text() if (state / "rendered-Modelfile").exists() else ""
        models = (state / "models.txt").read_text()
        ok = (r.returncode == 0 and "ollama pull qwen3.5:4b" in log
              and "ollama create vyra" in log and "FROM qwen3.5:4b" in rendered
              and "You are Vyra" in rendered and "vyra" in models
              and "Verified: model vyra exists." in r.stdout)
        results.append(check("setup home-wifi: pull 4b + create + verify", ok,
                             f"rc={r.returncode} log={log!r} out={r.stdout.strip()[:200]} err={r.stderr.strip()[:200]}"))

        # 10. Second setup is idempotent (no second pull or create).
        r2 = run_script(env, "setup")
        log2 = (state / "calls.log").read_text()
        ok = (r2.returncode == 0 and log2.count("ollama pull") == 1
              and log2.count("ollama create") == 1 and "already exists" in r2.stdout)
        results.append(check("second setup is idempotent (no re-pull/re-create)", ok,
                             f"rc={r2.returncode} out={r2.stdout.strip()[:200]}"))

    passed = sum(results)
    print(f"\n{passed}/{len(results)} checks passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
