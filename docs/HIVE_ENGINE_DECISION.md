# HIVE 2.0 — Engine decision (S5): Ollama + Qwen3.5

**Decided 2026-11-30, by owner delegation; confirmed by the owner the same
day** ("Use Ollama + Qwen3.5, and it's free end to end"). This is the S5
engine choice the build list was waiting on.

## The choice

- **Engine: Ollama 0.24.0-4.fc45 + ollama-vulkan** (Fedora 45 RPMs).
- **Base model: Qwen3.5** (Apache 2.0), tiers T0 0.8B / T1 4B / T2 9B /
  T3 27B, Q4_K_M — Ollama tags `qwen3.5:0.8b`, `qwen3.5:4b`, `qwen3.5:9b`,
  `qwen3.5:27b`.
- **Vyra = Qwen3.5 + `scripts/vyra-model/Modelfile.template`** (name, voice,
  rules). No training yet; a fine-tune on Vyra-specific data comes later,
  on top of this.

**Who does what (owner question 2026-11-30):** Ollama and Qwen are not
alternatives — they are two layers of one stack. **Qwen is the
intelligence: it reads the request and writes the answer. Ollama is the
engine: it loads Qwen, runs it on the GPU/CPU, and serves it over a
local API.** A request flows: user → Vyra HIVE → Ollama
(localhost:11434) → Qwen3.5 generates the answer → Ollama returns it →
HIVE shows it. If you mean "which one is the AI", it is Qwen; Ollama is
the program that runs it.

## Verified facts (2026-11-30, Fedora 45 Everything repodata + Ollama library)

- `ollama` 0.24.0-4.fc45 (metapackage), `ollama-base` 0.24.0-4.fc45 (150
  files: `/usr/bin/ollama`, per-microarch CPU libs, **`/usr/lib/systemd/system/ollama.service`**),
  `ollama-vulkan` 0.24.0-4.fc45 (2 files: **`/usr/lib/ollama/libggml-vulkan.so`**).
  Licenses: Apache-2.0 and other permissive licenses. $0.
- The service (read from the extracted RPM): `ExecStart=/usr/bin/ollama
  serve`, `User=ollama`, `Group=ollama`, `Restart=always`,
  `OLLAMA_HOST=127.0.0.1:11434` (localhost only — the HIVE talks to it on
  localhost; nothing is exposed to the network), `OLLAMA_IGPU_ENABLE=1`.
- `llama-cpp` b9840-2.fc45 ships libggml-base + libggml-cpu + libggml-hip
  ONLY — no Vulkan, no CUDA (correction #4, verified from filelists).
  So **Ollama is the only Vulkan route in Fedora 45**, and therefore the
  only engine that uses the Victus's NVIDIA GPU.
- Qwen3.5 in the Ollama library: 0.8b 1.2–1.3 GB, 2b 2.7–3.1 GB,
  4b 3.3–4.0 GB, 9b 6.6–7.6 GB (default), 27b 17–20 GB, 35b 22 GB,
  122b 81 GB. 256K context, text + images, tools + thinking, 201
  languages, Apache 2.0. Released February 2026.
- The 9B model overflows a 6 GB laptop GPU and spills to system RAM
  (verified in the field: a 6 GB card runs the 4B at ~52 tok/s while the
  9B crawls). The setup script therefore steps DOWN a tier when VRAM is
  short — tier selection is by measured VRAM, never assumed.

## Why Ollama beats llama.cpp here

| | Ollama + ollama-vulkan | llama.cpp (Fedora RPM) |
|---|---|---|
| GPU on Victus (NVIDIA) | Yes — Vulkan | No — CPU-only (HIP is AMD-only) |
| Packaging friction | Fedora RPM, stable | Fedora RPM, stable (a tie) |
| Model management | `ollama pull` / `create` / `list`, pinned tags | Manual GGUF files + server flags |
| Service | Ships `ollama.service` (auto-restart, dedicated user) | None — you write and run the server yourself |
| API for the HIVE | HTTP on localhost:11434 | llama-server HTTP (you run it) |
| Reversibility | Same GGUF files work in either engine | Same GGUF files work in either engine |

The tie-breaker is the GPU: on the Victus, CPU-only inference wastes the
hardware the machine was bought for. Everything else is a bonus.

## Why not train a model from scratch

Plainly: it is not viable for us, and no comparable product does it.

- Scale: Chinchilla-optimal training needs ~20 tokens per parameter at a
  minimum (modern practice uses far more). Even a 0.8B model means
  16B+ tokens of clean, curated text — and thousands of GPU-hours.
- On a single consumer GPU that is months of continuous training. On a
  rented cluster it is thousands of dollars. Data curation alone is a
  project of its own.
- The industry norm is open weights + adaptation: take a permissively
  licensed base, give it your identity (system prompt / Modelfile), and
  fine-tune later on your own data if you need to. That is what "build an
  AI model of our own" means in practice, and it costs $0.

## The workaround (how it functions as intended)

The weights are NOT in the image and NOT in any pack — a 4B model is
3.3–4.0 GB and a 27B is 17–20 GB; baking one in would blow the ISO and
the pack budgets. What ships is the recipe:

1. **Image:** Ollama engine + `scripts/vyra-model/` + the setup script
   (`scripts/vyra-model-setup.sh`).
2. **First boot (unmetered connection only):** the first-boot wizard runs
   the setup script. It detects the tier (hardware report), steps down if
   VRAM is short, pulls the right tag once, creates `vyra` from the
   Modelfile, and verifies it answers.
3. **External media:** `vyra-model-setup.sh setup --gguf <file>` builds
   `vyra` from a local GGUF instead of pulling — the offline route, and
   the D1 external-media delivery option.
4. **Later:** the same files become a `.vyrapack` (build-packs.sh, not yet
   written) so a model update ships like any other pack. The pack carries
   the recipe; the weights still download once.

Guards in the script: refuses a download over a metered/unknown
connection (unless `--gguf`); refuses to run without the ollama binary;
idempotent (a second run skips the pull and the create); `--smoke`
verifies with a real one-line prompt.

## The Hive backend, free, end to end

Two halves, both $0, no payment method on file anywhere:

- **Cloud coordination** (directory, report intake, signed metadata):
  EdgeOne Makers free tier. Scaffold written and tested locally
  (`workspace/vyra-os/vyra-hive/`, 10/10 node tests pass); push + deploy
  wait on the GitHub App access for the private vyra-hive repo.
- **Local AI** (the engine + the model): Ollama + Qwen3.5, Apache 2.0.
  Implemented in this change; logic-tested 10/10 with stubbed binaries
  (`scripts/vyra-model-test.py`).

## The 20% cap (owner, 2026-11-30) — superseded as the default

The owner first asked for approximately 20% of a full model. That mapped
to the **T0 tier, `qwen3.5:0.8b`** (0.8B params = 20% of 4B; 1.2–1.3 GB
download ≈ 19% of the 9B default), and it was the default for one
evening. It is now an **opt-in** (`--max-tier T0`), not the default —
see the 5 GB budget below.

- 0.8B parameters is exactly 20% of the 4B model's parameters.
- The 1.2–1.3 GB download is ~19% of the 9B default's 6.6–7.6 GB
  (verified on the Ollama tags page, 72 tags, 2026-12-01).
- 0.8b is the smallest dense Qwen3.5 published. There is no smaller
  quant for it: the 1.0 GB `q8_0` variant exists but costs MORE VRAM
  (8-bit weights), so it is not used.

Enforcement: `scripts/vyra-model/tier-map.json` sets
`"default_tier": "T1"`, and `vyra-model-setup.sh` never selects above
`VYRA_MAX_TIER` (default T1). The 20% tier stays available as an
opt-in: `vyra-model-setup.sh setup --max-tier T0` (0.8B);
`--max-tier T2` (9B), `--max-tier T3` (27B) for bigger.

Tradeoff, stated plainly: the 0.8B is fine for short, structured
assistant work — settings help, simple questions, short answers. It is
noticeably weaker than the 4B at long reasoning, coding, and multi-step
tasks. If Vyra starts giving thin or confused answers on harder work,
the fix is `--max-tier T1`, not a different engine.

## The 4 GB budget (owner, 2026-11-30)

The owner asked what Ollama + Qwen combination fits in 4 GB total.
Engine size verified from Fedora 45 primary.xml + the RPM itself:
`ollama-base` 0.24.0-4.fc45 installs **46.8 MB** (the binary is 41.2 MB —
Fedora builds it against system libraries, unlike the ~1 GB official
static tarball) and `ollama-vulkan` installs **52.1 MB**. Engine total
**~0.1 GB**, so the 4 GB budget is effectively the model download:

| Model | Download | Engine + model | Fits 4 GB? |
|---|---|---|---|
| `qwen3.5:0.8b` (T0, current default) | 1.2–1.3 GB | ~1.3–1.4 GB | Yes, ~2.6 GB spare |
| `qwen3.5:2b` | 2.7–3.1 GB | ~2.8–3.2 GB | **Yes — the largest that fits safely** |
| `qwen3.5:4b` (T1) | 3.3–4.0 GB | ~3.4–4.1 GB | **No — only fits at the low end of its range; exceeds at 4.0 GB** |
| `qwen3.5:9b` (T2) | 6.6–7.6 GB | ~6.7–7.7 GB | No |

Runtime memory (separate from disk): the 2B's weights file is 1.18 GiB
(Q4_K_M) and it runs on a 4 GB card; the 0.8B's is 497 MiB. The 4 GB
budget above is disk space; if the machine also has only 4 GB of RAM,
the 0.8B/2B still run (weights + context fit), the 4B would not.

Capability, measured: there is no single percentage — it depends on the
job. MetriLLM averages (different benchmark sets per model, so
directional): 0.8B 50/100, 4B 70/100, 9B 75/100 — the 0.8B scores about
two-thirds of the bigger models' general average. On Qwen's own card the
4B keeps 89–98% of the 9B (MMLU-Pro 79.1 vs 82.5, GPQA 76.2 vs 81.7,
IFEval 89.8 vs 91.5, LongBench v2 50.0 vs 55.2). On one narrow
vision/labeling task the gap is far bigger (0.8B ~25–30% of the 4B/9B
scores). By size the 0.8B is 20% of the 4B's parameters and 9% of the
9B's; the 2B is 50% of the 4B's and 22% of the 9B's. Default stays T0
until the owner lifts the cap to the 2B.

## The 5 GB expansion + 1 GB learning buffer (owner, 2026-11-30) — CONFIRMED READING

The owner expanded the budget to 5 GB max with a 1 GB buffer reserved
for local AI learning from the user (owner-only learning, S11 — still
NOT STARTED; this is a budget, not a build). **Confirmed 2026-11-30:
the 1 GB sits ON TOP of the 5 GB (6 GB total)**, so the model budget is
5 GB and the **default tier is now T1, `qwen3.5:4b`** (3.3–4.0 GB
download + ~0.1 GB engine = 3.4–4.1 GB, fits with ~0.9 GB to spare).
The 9B (6.6–7.6 GB) still does not fit. The other reading (1 GB inside
the 5 GB) would have kept the 2B as the max — it was not chosen.

The 1 GB learning reserve is generous for what it has to hold: owner
memory as text is kilobytes to megabytes, an embeddings store for a
large memory is hundreds of MB at most, and a LoRA fine-tune adapter is
tens of MB. It is not a constraint on learning — it is headroom.

## What is NOT verified

- **No live Ollama run has happened.** Ollama is not installed in this
  sandbox and no Vyra image has booted with it. The setup script is
  logic-tested only (stubs). Live verification needs run 28+: boot, run
  the setup, pull a tier, create `vyra`, run a smoke prompt on the GPU.
- The Victus GPU VRAM is still unknown (SKU pending from the owner) —
  the tier the Victus actually gets is decided at first boot by measured
  VRAM, not by this document.
- A fine-tune is NOT part of this decision. The Modelfile identity is the
  adaptation for now.
