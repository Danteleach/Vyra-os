#!/usr/bin/env bash
# vyra-model-setup — first-boot setup for Vyra, the on-device model.
#
# What it does: detect the hardware tier, pick the Qwen3.5 tag that fits the
# machine's VRAM (stepping DOWN when the card is small — the 9B model
# overflows a 6 GB card and spills to RAM), pull it over an unmetered
# connection (or build from a local GGUF with --gguf), create the `vyra`
# model from Modelfile.template, and verify it answers.
#
# Usage:
#   vyra-model-setup.sh select [--report FILE] [--config FILE] [--max-tier T0|T1|T2|T3]
#       Print the chosen tier/tag and why. No side effects. Default cap is
#       T1 (owner budget 2026-11-30: 5 GB engine+model + 1 GB learning
#       buffer); --max-tier changes it.
#   vyra-model-setup.sh setup [--gguf FILE] [--recreate] [--smoke] [--max-tier T0|T1|T2|T3]
#       Full flow: service -> pull/create -> verify. Idempotent.
#   vyra-model-setup.sh verify [--smoke]
#       Check `vyra` exists (and, with --smoke, answers a one-liner).
#   vyra-model-setup.sh status
#       Print engine + model state as JSON.
#
# Env overrides (for tests): VYRA_MODEL_DIR (tier-map.json + template),
# VYRA_HW_REPORT (hardware-report JSON to use instead of running the report),
# VYRA_HIVE_CONFIG (hive config JSON with network_profile).
# Needs: ollama (+ ollama-vulkan for GPU), python3, curl, systemctl.
# Refuses: downloading over a metered/unknown connection (unless --gguf),
# and running when the ollama binary is absent.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MODEL_DIR="${VYRA_MODEL_DIR:-$SCRIPT_DIR/vyra-model}"
[ -d "$MODEL_DIR" ] || MODEL_DIR="/usr/share/vyra/model"
TIER_MAP="$MODEL_DIR/tier-map.json"
TEMPLATE="$MODEL_DIR/Modelfile.template"
CONFIG="${VYRA_HIVE_CONFIG:-$HOME/.config/vyra/hive.json}"
[ -f "$CONFIG" ] || CONFIG="/etc/vyra/hive.conf"

die() { echo "vyra-model-setup: $*" >&2; exit "${2:-1}"; }

# --- JSON helpers (python3 is in the image) ---
py() { python3 -c "$1"; }

# hardware_report: {tier, vram_mb, ram_gb} from the hardware report JSON.
hardware_state() {
    local report="${VYRA_HW_REPORT:-}"
    if [ -z "$report" ]; then
        local hw_py="/usr/share/vyra/hardware-report.py"
        [ -x "$hw_py" ] || hw_py="$SCRIPT_DIR/hardware-report.py"
        if [ -x "$hw_py" ]; then
            report="$(mktemp)"
            "$hw_py" --json > "$report" 2>/dev/null || report=""
        fi
    fi
    if [ -n "$report" ] && [ -f "$report" ]; then
        py "
import json
r=json.load(open('$report'))
hint=(r.get('hive_model_tier_hint') or {}).get('recommended_tier','')
tier=hint.split(' ')[0] if hint else 'T1'
vram=r.get('gpu_vram') or []
vram_mb=max(vram) if vram else 0
ram_gb=(r.get('memory',{}) or {}).get('total_gb',0) or 0
if not ram_gb:
    # Fallback: /proc/meminfo MemTotal (kB -> GB).
    try:
        for line in open('/proc/meminfo'):
            if line.startswith('MemTotal:'):
                ram_gb=int(line.split()[1])//1024//1024
    except Exception:
        pass
print(json.dumps({'tier':tier,'vram_mb':vram_mb,'ram_gb':ram_gb}))
"
    else
        echo '{"tier":"T1","vram_mb":0,"ram_gb":0}'
    fi
}

# select_tag TIER VRAM_MB RAM_GB -> prints the chosen tier + tag + reasons (JSON).
# The owner's cap applies: never select above VYRA_MAX_TIER (default: the
# tier map's default_tier, T1 — the 4B, per the owner's 6 GB budget: 5 GB
# engine+model + 1 GB learning buffer). --max-tier changes it (T0 for the
# original 20% cap, T2/T3 for bigger).
select_tag() {
    local tier="$1" vram_mb="$2" ram_gb="$3"
    local max_tier="${VYRA_MAX_TIER:-$(python3 -c "import json; print(json.load(open('$TIER_MAP')).get('default_tier','T0'))")}"
    py "
import json
m=json.load(open('$TIER_MAP'))
tiers=m['tiers']
order=['T3','T2','T1','T0']
rank={'T0':0,'T1':1,'T2':2,'T3':3}
def vram_gb(t): return tiers[t]['vram_needed_gb']
vram=$vram_mb/1024.0
tier_in='$1'
max_tier='$max_tier'
tier=tier_in
reasons=[]
if vram>0:
    # Highest tier that fits the card; step down when VRAM is short.
    chosen=None
    for t in order:
        if vram>=vram_gb(t): chosen=t; break
    if chosen is None: chosen='T0'
    if chosen!=tier: reasons.append('tier %s needs %s GB VRAM, card has %.1f GB — stepped down to %s'%(tier,vram_gb(tier),vram,chosen))
    tier=chosen
else:
    # No GPU/VRAM: CPU path. T1 needs 8 GB RAM, else T0.
    tier='T1' if $ram_gb>=8 else 'T0'
    reasons.append('no GPU VRAM detected — CPU path, tier %s by RAM (%.1f GB)'%(tier,$ram_gb))
if rank[tier]>rank[max_tier]:
    reasons.append('capped at %s by owner setting (hardware would allow %s)'%(max_tier,tier))
    tier=max_tier
print(json.dumps({'tier':tier,'ollama_tag':tiers[tier]['ollama_tag'],'download_gb':tiers[tier]['download_gb'],'vram_mb':$vram_mb,'max_tier':max_tier,'stepped_down':tier!=tier_in,'reasons':reasons}))
"
}

network_profile() {
    if [ -f "$CONFIG" ]; then
        py "import json; print(json.load(open('$CONFIG')).get('network_profile','unknown'))" 2>/dev/null || echo unknown
    else
        echo unknown
    fi
}

ollama_running() {
    curl -fsS -m 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1
}

ensure_service() {
    if ! command -v systemctl >/dev/null; then
        die "systemctl not found — cannot start ollama.service"
    fi
    systemctl enable --now ollama.service >/dev/null 2>&1 || systemctl start ollama.service >/dev/null 2>&1 \
        || die "could not start ollama.service"
    local i=0
    while ! ollama_running; do
        i=$((i+1)); [ "$i" -ge 30 ] && die "ollama API did not answer on 127.0.0.1:11434 after 60s"
        sleep 2
    done
}

model_present() { ollama list 2>/dev/null | grep -q "^$1[[:space:]]"; }

render_modelfile() {
    local tag="$1" out="$2"
    sed "s|{{BASE_TAG}}|$tag|g" "$TEMPLATE" > "$out"
    grep -q "^FROM $tag$" "$out" || die "Modelfile render failed (no FROM $tag)"
}

cmd_select() {
    local report="" config=""
    while [ $# -gt 0 ]; do case "$1" in
        --report) report="$2"; shift 2;; --config) config="$2"; shift 2;;
        --max-tier) export VYRA_MAX_TIER="$2"; shift 2;; *) die "unknown flag: $1";; esac; done
    [ -n "$report" ] && export VYRA_HW_REPORT="$report"
    [ -n "$config" ] && export VYRA_HIVE_CONFIG="$config" CONFIG="$config"
    local st; st="$(hardware_state)"
    local tier vram ram
    tier="$(echo "$st" | py "import json,sys; print(json.load(sys.stdin)['tier'])")"
    vram="$(echo "$st" | py "import json,sys; print(json.load(sys.stdin)['vram_mb'])")"
    ram="$(echo "$st" | py "import json,sys; print(json.load(sys.stdin)['ram_gb'])")"
    select_tag "$tier" "$vram" "$ram"
}

cmd_setup() {
    local gguf="" recreate=0 smoke=0
    while [ $# -gt 0 ]; do case "$1" in
        --gguf) gguf="$2"; shift 2;; --recreate) recreate=1; shift;; --smoke) smoke=1; shift;;
        --max-tier) export VYRA_MAX_TIER="$2"; shift 2;; *) die "unknown flag: $1";; esac; done
    command -v ollama >/dev/null || die "ollama is not installed (dnf install ollama ollama-vulkan)"
    [ -f "$TIER_MAP" ] || die "tier map missing: $TIER_MAP"
    [ -f "$TEMPLATE" ] || die "Modelfile template missing: $TEMPLATE"
    local sel tag
    sel="$(cmd_select)"
    tag="$(echo "$sel" | py "import json,sys; print(json.load(sys.stdin)['ollama_tag'])")"
    echo "Vyra model: $tag ($(echo "$sel" | py "import json,sys; print(json.load(sys.stdin)['tier'])"))"
    ensure_service
    if [ -n "$gguf" ]; then
        [ -f "$gguf" ] || die "no such GGUF file: $gguf"
        echo "Building vyra from local GGUF (no download): $gguf"
        local mf; mf="$(mktemp)"
        render_modelfile "$tag" "$mf"
        # Point the template at the local file instead of the registry tag.
        sed -i "s|^FROM .*|FROM $gguf|" "$mf"
        ollama create vyra -f "$mf"
        rm -f "$mf"
    else
        local profile; profile="$(network_profile)"
        case "$profile" in
            home-wifi|public-hotspot|unlimited-mobile) ;;
            *) die "network profile is '$profile' — refusing a $(echo "$sel" | py "import json,sys; print(json.load(sys.stdin)['download_gb'])") GB download over a metered/unknown connection. Designate an unmetered profile, or pass --gguf <file> for external media." 2;;
        esac
        if model_present "$tag"; then
            echo "Base model $tag already present — skipping pull."
        else
            echo "Pulling $tag (this is a one-time download)..."
            ollama pull "$tag"
        fi
        if model_present "vyra" && [ "$recreate" -eq 0 ]; then
            echo "Model vyra already exists — skipping create (use --recreate to rebuild)."
        else
            local mf; mf="$(mktemp)"
            render_modelfile "$tag" "$mf"
            ollama create vyra -f "$mf"
            rm -f "$mf"
        fi
    fi
    cmd_verify $smoke
}

cmd_verify() {
    local smoke="${1:-0}"
    model_present "vyra" || die "verification failed: model vyra is not in 'ollama list'"
    ollama show vyra >/dev/null 2>&1 || die "verification failed: 'ollama show vyra' errored"
    echo "Verified: model vyra exists."
    if [ "$smoke" -eq 1 ]; then
        echo "Smoke test: asking vyra one question..."
        local out
        out="$(timeout 300 ollama run vyra "Say hello in one sentence." 2>/dev/null || true)"
        [ -n "$out" ] || die "smoke test failed: vyra gave no answer"
        echo "vyra: $out"
    fi
}

cmd_status() {
    local eng="missing" models="[]"
    if command -v ollama >/dev/null; then
        eng="$(ollama --version 2>/dev/null || echo present)"
        models="$(ollama list 2>/dev/null | tail -n +2 | awk '{print $1}' | python3 -c "import json,sys; print(json.dumps([l.strip() for l in sys.stdin if l.strip()]))" 2>/dev/null || echo '[]')"
    fi
    local sel="{}"; sel="$(cmd_select 2>/dev/null || echo '{}')"
    py "import json; print(json.dumps({'engine':'''$eng''','models':$models,'selected':$sel}))"
}

case "${1:-setup}" in
    select) shift; cmd_select "$@" ;;
    setup) shift; cmd_setup "$@" ;;
    verify) shift; [ "${1:-}" = "--smoke" ] && cmd_verify 1 || cmd_verify 0 ;;
    status) shift; cmd_status "$@" ;;
    *) die "usage: $0 {select|setup|verify|status} [--gguf FILE] [--recreate] [--smoke]" ;;
esac
