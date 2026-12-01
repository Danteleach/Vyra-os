# Vyra model — what "our own AI model" is, and how it is delivered

## The decision (owner-delegated 2026-11-30)

**Engine: Ollama 0.24.0-4.fc45 + ollama-vulkan. Base model: Qwen3.5
(Apache 2.0). Vyra = Qwen3.5 + the Modelfile identity in this directory.**

Full reasoning in `docs/HIVE_ENGINE_DECISION.md`. The short version:

- Training a model from scratch is not viable for us (thousands of
  GPU-hours and trillions of tokens for even a 1B model). The industry norm
  — and the only $0 route — is open weights + adaptation.
- Ollama is the only Vulkan route in Fedora 45 (llama-cpp ships cpu+hip
  only, verified from the repo metadata), so it is the only engine that
  uses the Victus's NVIDIA GPU. It is also a Fedora RPM, ships a systemd
  service (localhost-only, user `ollama`, auto-restart), and manages models
  with `pull` / `create` / `list`.
- "Our own model" means: the open base + Vyra's identity (Modelfile) +
  Vyra's delivery (`.vyrapack` recipe + first-boot setup). A fine-tune on
  Vyra-specific data comes later, on top of this — it does not block it.

## Files

- `tier-map.json` — tier -> Ollama tag + download size + VRAM needed.
  Single source of truth for tier selection (setup script + tests read it).
- `Modelfile.template` — Vyra's identity. `{{BASE_TAG}}` is rendered by the
  setup script for the selected tier.
- `../vyra-model-setup.sh` — first-boot wizard backend: detects the tier,
  steps down when VRAM is short, refuses metered downloads, pulls the base
  model, creates `vyra`, verifies it.

## Delivery (the workaround)

The weights are NOT in the image and NOT in any pack — a 4B model is
3.3–4.0 GB and a 27B is 17–20 GB. What ships is the recipe:

1. Image: Ollama engine + this directory + the setup script.
2. First boot (unmetered connection only): the wizard runs the setup script,
   which pulls the right tier and creates `vyra`. DEFAULT TIER 2026-11-30
   (owner budget: 5 GB engine+model + 1 GB learning buffer, 6 GB total):
   T1 (`qwen3.5:4b`). The original 20% cap (T0, `qwen3.5:0.8b`) is an
   opt-in via `--max-tier T0`; T2/T3 via `--max-tier T2|T3`.
3. External media: `vyra-model-setup.sh setup --gguf <file>` builds `vyra`
   from a local GGUF instead of pulling — the offline route.
4. Later: the same files become a `.vyrapack` (build-packs.sh, not yet
   written) so a model update ships like any other pack.

## What is NOT verified

No live Ollama run has happened yet — Ollama is not installed in this
sandbox and no Vyra image has booted with it. The setup script is
logic-tested with stubbed `ollama`/`systemctl`/`curl` (see
`scripts/vyra-model-test.py`, 10/10 pass). Live verification needs run 28+.
