# VYRA HIVE — Phase 1 Discovery Report

**Date:** 2026-11-26
**Directive:** `~/workspace/vyra-os/VYRA-HIVE-Directive-SOURCE.md` (Master Execution Directive — VYRA HIVE: Localized Offline Intelligence, Modular Storage & Multi-Model Orchestration Infrastructure)
**Phase:** PHASE 1 — DISCOVERY (of 10 phases)
**Status:** IMPLEMENTED (this document). Every finding below is a Phase 1 audit record, not an implementation.
**Scope:** Research + documentation only. No code was changed, nothing was pushed, no models were downloaded.

## Naming (owner clarification, 2026-11-26 23:52 EST)

Use this terminology throughout this report and all HIVE work:

- **HIVE** — "the mind behind the system." The underlying local intelligence infrastructure: HIVE CORE, HIVE BRAIN, HIVE CELLS, the inference engine, storage, knowledge, and memory. It is the backend mind. It is not user-facing.
- **Vyra** — the AI model that interacts with the user via text and/or audio. The user-facing AI: the voice/face the user talks to. It is powered by HIVE.

So **HIVE powers Vyra; Vyra is what the user interacts with.** Do not conflate the two. Where this report says "Vyra (the assistant)", it means the user-facing AI. Where it says "HIVE", it means the infrastructure.

## Headline findings

1. **There is no AI in Vyra OS today. HIVE is NOT STARTED and Vyra (the assistant) is NOT STARTED.** The 1,347-package image contains **zero** AI/ML packages (no llama.cpp, no Ollama, no OpenVINO, no numpy, no CUDA, no ROCm). The 120-app VYRA STORE catalogue contains **no** AI/LLM app. There is no desktop assistant, no local model, no embeddings, no vector store, no local AI API. HIVE is a greenfield subsystem to be built on top of a working desktop OS — not an upgrade of an existing AI feature.
2. **The backends HIVE needs are available as Fedora 45 RPMs — verified.** `llama-cpp` (b9840-1.fc45, stable), `ollama` (0.24.0-3.fc45, stable), and `openvino` (2026.0.0-16.fc45, stable) are all in Fedora 45 stable (verified via Bodhi, 2026-11-26). HIVE can install its inference engines with `dnf` — no source build, no COPR, no third-party repo is required for the engines themselves. (Exact subpackage contents and install sizes are UNVERIFIED — Phase 2 must confirm them with `dnf repoquery`.)
3. **The image has no C/C++ toolchain.** No gcc, no cmake, no make, no ninja, no clang. If any HIVE component ever needs to be built from source inside the image, the toolchain must be added first. This is not a blocker for the RPM engines above, but it is a constraint on any source-built component (e.g. a custom llama.cpp build or a Darling-style experiment — see the Compatibility Audit).
4. **GPU acceleration in the core image is Vulkan and OpenVINO, not CUDA.** The image ships Mesa Vulkan drivers and Intel NPU firmware, but no proprietary NVIDIA driver and no CUDA toolkit. The proprietary NVIDIA driver is a Part 2 opt-in by design (see `docs/ISO_SPLIT_PACKS.md`). llama.cpp's Vulkan backend and OpenVINO (Intel iGPU/NPU) are the realistic GPU paths in the core image. CUDA is a longer path that needs the proprietary driver plus NVIDIA's repo. Whether any GPU acceleration actually works on the target hardware is UNVERIFIED — the exact HP Victus SKU is still pending and untested.
5. **The live ISO is already ~3.0 GiB against a ≤1.9 GiB Part 1 budget that is still undecided — and HIVE models are multi-GB.** Even a single small quantized model (1.5B Q4 ≈ 0.9 GB) would push the ISO further over budget if baked into the core image. HIVE's models, knowledge packs, and runtime **must not** be baked into the Part 1 core image. The realistic routes are the `.vyrapack` mechanism or on-demand install after first boot (see §4 and §9). This is the same size-tension conclusion the Compatibility Audit reached for Wine/Proton/Darling, and it applies with equal force to HIVE.
6. **HIVE is an installed-system feature, not a live-session feature.** The live session's root is a RAM-backed tmpfs overlay; there is no persistent writable model store in live mode. Models, knowledge indexes, and memory can only persist on an installed system (`/home` or `/var`) or on external storage. The live ISO can *demonstrate* Vyra only if a model is present on external media — it cannot ship one in the ISO without blowing the size budget.
7. **The OS already provides most of what HIVE needs as plumbing.** systemd (service hosting), Python 3.15 (orchestration), SQLite + LMDB (embedded storage for memory/knowledge), PipeWire (audio for Vyra's voice), NetworkManager (connectivity detection for offline mode), Podman (container isolation option), Btrfs + zstd (storage), bootc atomic updates + rollback (recovery), SELinux enforcing + firewalld (security baseline), and `scripts/hardware-report.py` (hardware detection HIVE can extend). HIVE's work is the intelligence layer itself, not the plumbing.

---

## 1. Existing Vyra OS architecture

### 1.1 What the OS is today

| Item | State | Evidence |
|---|---|---|
| Base | IMPLEMENTED | Fedora bootc 45, pinned amd64 digest `sha256:85555c52…` (Containerfile). Fedora Linux 45, kernel `7.3.4-300.fc45.x86_64` (Fedora-signed; no kernel swap, keeps the Secure Boot chain intact). |
| Image | IMPLEMENTED | `localhost/vyra-os:0.1.0-dev`, 4,970,953,819 bytes (~4.97 GB), **1,347 packages** (`artifacts/vyra-os-0.1.0-dev-packages.txt`). plasma-desktop 6.8.3. |
| Desktop | IMPLEMENTED | KDE Plasma 6.8 (plasma-desktop, plasma-workspace, plasma-workspace-wayland), SDDM (`vyra` theme, Phase C), Dolphin, Konsole, plasma-discover 6.8.3. Wayland session. |
| Look-and-feel | IMPLEMENTED | `org.vyra.desktop` look-and-feel (`vyra-branding/plasma/look-and-feel/org.vyra.desktop/`): BreezeDark defaults (Phase A4 corrected the colour-scheme key to `ColorScheme`), floating glass dock layout (`contents/layouts/org.kde.plasma.desktop-layout.js`, Phase A4 — not yet boot-tested; run #25 builds it). |
| Wallpapers | VERIFIED (in image) | Batch 01 hero (Vyra) + 5 designs (Flow, Summit, Prism, Orbit, Ring) as KDE wallpaper packages in `/usr/share/wallpapers/` (verified in run-24 boot test: all 5 present). |
| Identity | IMPLEMENTED | os-release NAME="Vyra OS", ID=vyra, ID_LIKE="fedora" (VERSION_ID=45 kept for dnf `$releasever`), live hostname `vyra-live`, "Install Vyra OS" desktop label. Verified in run-23/24 boot tests. |
| Live ISO | IMPLEMENTED | Titanoboa live ISO, volume `Vyra-OS-Live`, EFI-only, bootable. Run #24: ISO 3,223,527,424 bytes (~3.0 GiB); qcow2 2,653,058,427 bytes (~2.53 GiB). Boot-tested to a working Plasma desktop (runs 11/23/24). |
| Installer | IMPLEMENTED (partial) | Anaconda GTK (`liveinst`), profile `vyra` (`iso_files/vyra.conf`), embedded offline payload (nested `podman pull`). **Installer GUI FAIL is a known defect** (3rd consistent failure under TCG — backend runs, WebUI window never appears; needs real-hardware/KVM retest before calling it an image defect). |
| Build pipeline | IMPLEMENTED | GitHub Actions `build.yml` (3 jobs: container-build, qcow2-smoke, build-live-iso), branch `visual-assets-batch-01`, repos `Danteleach/Vyra-os` + `Danteleach/Vyra-os-packs` (packs repo **empty — 0 commits**). CI is the build route; in-VM podman build is blocked in this sandbox. |
| Mobile / ARM64 / handheld | NOT STARTED | Desktop x86-64 only. Adaptive device behaviour is a design target in the mood board, NOT implemented (`vyra-design/ONE_TO_ONE_REPLICA_PLAN.md`). No ARM64 build, no AOSP integration, no mobile shell. (Cross-reference: Compatibility Audit §2/§4.) |
| VYRA STORE app | NOT STARTED | Catalogue JSON only (`vyra-branding/store/catalogue.json`, 120 apps, 10 categories). `plasma-discover` is the only store UI. The real Store app does not exist. |
| VYRA ARENA, installer checklist, VFM Link / VFM Flash | NOT STARTED | Concept mockups / replica only. No real apps. |
| VYRA SHIELD | NOT STARTED | No subsystem. Only Fedora/bootc defaults (SELinux enforcing, firewalld, immutable `/usr`, LUKS2 available). (Cross-reference: Compatibility Audit §9.) |
| VYRA RESTORE | NOT STARTED | No subsystem. Only bootc atomic rollback (inherent). (Cross-reference: Compatibility Audit §10.) |
| VFM/44 services | NOT STARTED | No implementation in the repo. (Cross-reference: Compatibility Audit §11.) |

### 1.2 What this gives HIVE to build on

HIVE does not need to build an OS. It needs to add an intelligence layer to a working Fedora/KDE desktop. The pieces HIVE inherits:

- A bootable, installable, updateable (bootc) base with atomic rollback — HIVE can be delivered as a derived image / pack and rolled back if it fails.
- A Plasma desktop with a look-and-feel system HIVE's dashboard can plug into (the HIVE dashboard is a Phase 9 UI; the shell for it does not exist yet, but the theming/identity system does).
- A package manager (dnf5) and the Fedora 45 repos, which contain HIVE's inference engines (see §5).
- The VYRA STORE catalogue as the future distribution channel for HIVE models/packs (the catalogue has no AI apps yet — that is a content gap, not an infrastructure gap).

### 1.3 What HIVE must not duplicate

- Do not build a second desktop, a second package manager, or a second update system. HIVE is a subsystem of Vyra OS, delivered through the existing bootc / pack / Store mechanisms.
- Do not build a second hardware-detection system from scratch — extend `scripts/hardware-report.py` (§2).
- Do not build a second connectivity stack — use NetworkManager for offline detection (§3, §6).

---

## 2. Hardware assumptions

### 2.1 Targets (Master Directive §5)

| Target | State |
|---|---|
| HP Victus (primary) | **UNTESTED. Exact SKU still pending from the owner.** No Victus hardware has been booted or measured. Family-level statements ("Victus has an NVIDIA dGPU") are not a substitute for the exact SKU — the GPU, CPU, RAM, and NPU vary by Victus configuration. |
| Entry-level x86-64 (secondary) | **UNTESTED.** Defined only as "i3/equivalent, 8GB" in the hardware matrix. No entry-level machine has been booted or measured. |
| ARM64 desktop / ARM64 mobile / handheld | **NOT STARTED.** No ARM64 build exists, no ARM64 CI job, no mobile shell. The HIVE directive lists these as platform targets, but the current OS is x86-64 desktop only. |

### 2.2 Performance classes (Master Directive §5C, capability detection, not name-only)

From `scripts/hardware-report.py` (the machine-readable detector; shipped in-image at `/usr/share/vyra/hardware-report.py`):

| Class | Rule (as coded) | HIVE implication |
|---|---|---|
| ENTRY | <16 GB RAM, **or** no dGPU and <8 cores, **or** integrated-only | CPU-only inference. Small quantized models only (see §7). The only hardware actually measured in this project (this VM: 7.7 GB RAM, 4 vCPU, no dGPU) is ENTRY. |
| STANDARD | 16 GB RAM, modern iGPU or entry dGPU | CPU inference comfortable; a mid-size model (3B Q4) fits; iGPU acceleration via Vulkan/OpenVINO possible if the hardware supports it. |
| PERFORMANCE | ≥32 GB RAM **and** a dedicated GPU | Large models (7B Q4) fit; GPU offload is the expectation. No PERFORMANCE machine has been measured in this project. |

The detector reads `/proc/meminfo`, `lscpu`, `lspci`, and `lsblk`. It detects CPU model/cores, RAM, GPU presence (by PCI string match for nvidia/radeon rx/arc/geforce/rtx/gtx), and disk sizes. It does **not** detect: NPU presence, GPU VRAM, CPU instruction sets (AVX2/AVX-512/AMX), Vulkan compute capability, or storage health. HIVE's resource management (directive §8) needs those — the detector must be extended in Phase 2, not replaced.

### 2.3 Storage classes (Master Directive §5B)

| Class | Meaning |
|---|---|
| 32 GB USB | Live/recovery only |
| 32 GB internal | Experimental, constrained only |
| 64 GB | Limited installation |
| 128 GB | Entry-level installation |
| 256 GB | Recommended everyday installation |
| 512 GB–1 TB | Recommended gaming/creative |

For HIVE: a 128 GB entry disk leaves ~100 GB+ free after the ~5 GB OS image — enough for several models. A 64 GB disk is tight once models are added (a single 7B model is ~4–5 GB; a small model set + knowledge packs could be 5–10 GB). A 32 GB internal disk is **not viable** for HIVE with any real model set. This must be reflected in the HIVE hardware requirements (Phase 2).

### 2.4 What is actually detected vs assumed

- **Detected (and shipped):** `hardware-report.py` + `hardware-report.sh` — CPU, RAM, GPU (PCI string), disks, performance class, storage class. Runs as an ordinary user; richer with sudo. It is discovery only, explicitly "not a certification".
- **Assumed, not detected:** the Victus dGPU (SKU pending), NPU presence, GPU VRAM, CPU vector extensions, storage health, and every mobile/handheld property.
- **Measured hardware in this project:** only this build/test VM (ENTRY, 7.7 GB RAM, 4 vCPU, no dGPU) and the QEMU TCG guests (4 GB RAM, 2 vCPU, virtio-gpu). No physical Victus, no physical entry-level machine, no physical GPU has been tested.

---

## 3. Boot process

### 3.1 Boot order (live ISO, verified in runs 11/23/24)

```
GRUB 2.12 (EFI-only; El Torito platform 0xEF, no BIOS entry)
  ├─ "Try Vyra OS" (default, timeout 10s)
  │    linux /images/pxeboot/vmlinuz quiet rhgb root=live:CDLABEL=Vyra-OS-Live
  │         enforcing=0 rd.live.image
  └─ "Install Vyra OS"
       same kernel line + vyra.start-installer=1
  ↓
Kernel 7.3.4-300.fc45.x86_64 (Fedora-signed)
  ↓
initramfs (dracut, regenerated by configure_iso.sh with dmsquash-live)
  → mounts the squashfs as the live root
  ↓
Plymouth (theme "vyra" is SET in the image, but the Vyra theme does NOT render
  in runs 23/24 — stock spinner shows; known initramfs defect)
  ↓
systemd → livesys.service / livesys-late.service
  → creates liveuser ("Live System User"), sets hostname vyra-live,
  → SDDM autologin (KDE livesys session, livesys_session=kde)
  ↓
SDDM (theme "vyra", D2 background) → Plasma Wayland session (liveuser, no password)
  ↓
KDE autostart: /etc/xdg/autostart/vyra-start-installer.desktop
  → runs /usr/share/vyra/vyra-start-installer.sh
  → launches `liveinst` ONLY if vyra.start-installer=1 is on the kernel line;
     otherwise exits immediately and nothing starts.
```

### 3.2 Services enabled at boot (what starts, and what does not)

| Service | State | Source |
|---|---|---|
| NetworkManager.service | enabled | Containerfile |
| bluetooth.service | enabled | Containerfile |
| firewalld.service | enabled | Containerfile |
| livesys.service, livesys-late.service | enabled | `iso_files/configure_iso.sh` (live session only) |
| var-tmp.mount (tmpfs, size=50% RAM) | enabled | `iso_files/configure_iso.sh` (live session only) |
| systemd-firstboot (timezone UTC) | run once | `iso_files/configure_iso.sh` |
| HIVE CORE (any HIVE service) | **NOT STARTED** | No HIVE unit exists. No HIVE autostart entry exists. |

SELinux is enforcing (the GRUB line carries `enforcing=0` for the **live** session only — the installed system is enforcing; the live-session `enforcing=0` is a Titanoboa/live quirk, not a policy decision).

### 3.3 Where HIVE CORE hooks in

HIVE CORE is a system service, so it hooks into systemd — the same place NetworkManager/bluetooth/firewalld are enabled in the Containerfile. The natural shape (Phase 2 design, not yet built):

- A `hive-core.service` (systemd unit) in the core image or a HIVE pack, enabled by default, starting after `network.target` (so it can detect connectivity) but **not** requiring network (offline-first: it must start and serve local inference with no network).
- It must start after the graphical session is not required — HIVE CORE is a system service, not a desktop autostart app. The desktop assistant (Vyra) is the client; it talks to HIVE CORE over the local API (directive §9), so Vyra's UI can start/stop independently of HIVE CORE.
- Failure recovery (directive §2A): if HIVE CORE fails to start, the desktop must still boot and work — HIVE is an extension, not a boot dependency. Never make the desktop depend on HIVE CORE.

**Open question for Phase 2:** whether HIVE CORE ships in the core image (grows the ISO) or as a `.vyrapack` / Store install (keeps the core lean). See §4 and §9 — this is the same decision point as the Compatibility Directive's pack-vs-core question, and it should be decided once for both.

---

## 4. Storage layout

### 4.1 Bootc image layout (installed system)

| Path | State | HIVE relevance |
|---|---|---|
| `/usr` | **Read-only** (bootc immutable image). | HIVE's binaries and system files live here only if baked into the image. Runtime data, models, and indexes must **not** go here. |
| `/etc` | Mutable (writable, persists across updates). | HIVE system configuration (`/etc/hive/` or similar) — small config only. |
| `/var` | Mutable (writable, persists). | System-level HIVE state: `/var/lib/hive/` is the natural home for system-wide models/indexes if HIVE is a system service. |
| `/home` | Mutable (writable, user-owned, persists). | Per-user HIVE data: user models, conversation memory, knowledge indexes. The natural home for Vyra's persistent memory (directive §7). |
| `/boot/efi` | EFI vendor dir `EFI/fedora/` (Fedora-signed shim/grub; `efi_dir` stays `fedora`). | Not HIVE-relevant. |

### 4.2 Installer storage defaults (`iso_files/vyra.conf`, Anaconda profile `vyra`)

- Default scheme: **BTRFS**, compression `zstd:1`.
- Partitioning: `/` (min 1 GiB, max 70 GiB), `/home` (min 500 MiB, free 50 GiB), `/var` (btrfs).
- LUKS2 is available via `cryptsetup` but partitioning/encryption choices are Phase 7 work and must require explicit user confirmation (see `config/bootc-image-builder.toml` and `docs/SECURITY_AND_DISK_POLICY.md`).

Btrfs + zstd compression helps HIVE: model files and knowledge indexes compress modestly (quantized GGUF models are already high-entropy and compress poorly — do not count on compression for model storage; it helps text/knowledge indexes more).

### 4.3 Live session storage (the constraint that matters most for HIVE)

- The live root is a **squashfs mounted read-only, with a small tmpfs overlay** for writable paths. The live session's writable space is RAM-backed.
- `/var/tmp` is a tmpfs mount (`size=50%` of RAM, `nr_inodes=1m`) — created so the ostree install has room. On the 4 GB QEMU test guest, that is ~2 GB.
- **Consequence:** there is no persistent writable model store in a live session. A model loaded in live mode consumes RAM and vanishes on reboot. HIVE cannot be a live-session feature with models shipped in the ISO (see §4.4). On an installed system, models persist in `/home` or `/var`.

### 4.4 Size tension — the binding constraint on HIVE

| Item | Size |
|---|---|
| Core image (uncompressed rootfs) | 4,970,953,819 bytes (~4.97 GB) |
| Live ISO, run #24 (extracted) | 3,223,527,424 bytes (~3.0 GiB) |
| Live ISO artifact (zip, run #24) | 3,223,527,795 bytes |
| qcow2, run #24 | 2,653,058,427 bytes (~2.53 GiB) |
| Part 1 budget (ISO_SPLIT_PACKS.md v2) | **≤1.9 GiB — already exceeded by ~1.1 GiB, and still undecided by the owner** |

The live ISO is a live desktop ISO: it embeds the squashfs of the whole image **plus** the install payload again in container storage (embedded/offline install). That duplication is why a ~5 GB image becomes a ~3 GiB ISO. The ≤1.9 GiB Part 1 budget is **not achievable for a live ISO as written** (see `docs/ISO_SPLIT_PACKS.md`, "Live-ISO tension").

**HIVE model sizes (approximate published GGUF Q4_K_M sizes — estimates, NOT verified in this project):**

| Model (example) | Approx. size (Q4_K_M) | Fits |
|---|---|---|
| Qwen2.5-0.5B-Instruct | ~0.35 GB | ENTRY |
| Qwen2.5-1.5B-Instruct | ~0.9 GB | ENTRY |
| Gemma-2-2B-it | ~1.6 GB | ENTRY/STANDARD |
| Qwen2.5-3B-Instruct | ~1.9 GB | STANDARD |
| Qwen2.5-7B-Instruct / Mistral-7B-Instruct | ~4.1–4.7 GB | PERFORMANCE (16 GB+ RAM) |
| Embedding model (e.g. nomic-embed-text) | ~0.14 GB | any |
| Whisper tiny / base (speech recognition) | ~0.07 / ~0.14 GB | any |
| Whisper small | ~0.47 GB | any |

A single 1.5B model (~0.9 GB) baked into the core image would push the live ISO from ~3.0 GiB to ~3.9 GiB. A 7B model (~4.5 GB) would push it past 7 GiB. **HIVE's models must not be baked into the Part 1 core image.** The realistic routes (Phase 2 decision):

1. **`.vyrapack` (preferred by the split design):** HIVE ships as a Part 2/Part 3 pack (or its own pack), applied post-install via `podman build` + `bootc switch`. Requires the packs repo (`Danteleach/Vyra-os-packs`, currently **empty — 0 commits**) and the `vyra-pack` tool (not built yet).
2. **On-demand install after first boot:** HIVE runtime + models install from the VYRA STORE / Fedora repos on the installed system. The core stays lean; the user picks a model for their hardware class. Requires the Store app (not built yet) or a plain dnf/Flatpak path.
3. **External media:** models ship on verified USB media and are installed offline (the directive §4 requires offline installation from verified media). This is the offline-first route and works even with no network.

Do not start Phase 2 (HIVE CORE) in the core image until the owner picks one of these — the same gating the Compatibility Audit applies to Wine/Proton/Darling. The size decision is BLOCKED on the owner.

### 4.5 Where HIVE data should live (Phase 2 decision, recommended shape)

| Data | Recommended home | Why |
|---|---|---|
| HIVE CORE binaries / service units | Image (`/usr`) if in core; pack if via `.vyrapack` | Immutable, versioned with the OS. |
| Model files (GGUF) | `/home/<user>/.local/share/hive/models/` (per-user) or `/var/lib/hive/models/` (system) | Mutable, survives updates, user-owned. Models are large and user-chosen — they belong in persistent user/system data, never in `/usr`. |
| Knowledge indexes (vectors + full-text) | Same as models (per-user or system) | Same reasoning; indexes are derived data and can be rebuilt. |
| Persistent memory (Vyra's memory, directive §7) | `/home/<user>/.local/share/hive/memory/` (per-user, encrypted) | User-owned, private, exportable/deletable by the user. Must be encrypted (directive §7, §10). |
| External / removable storage | Discovered at runtime, never assumed present | Directive §5: never assume an external drive is permanently connected. |
| Live session | **Nowhere persistent** | RAM-backed tmpfs only; HIVE in live mode is demonstration-only, with models on external media if at all. |

---

## 5. Existing AI integrations

### 5.1 Headline: there are none

**No AI/ML capability exists in Vyra OS today.** This is the single most important Phase 1 finding. Specifically:

| Item | State | Evidence |
|---|---|---|
| Inference runtime (llama.cpp / Ollama / OpenVINO) | **NOT STARTED** | **0** matches for `llama\|ollama\|gguf\|openvino\|onnx\|pytorch\|tensorflow\|whisper\|stable-diffusion` in the 1,347-package image list (`artifacts/vyra-os-0.1.0-dev-packages.txt`). None of these is in the Containerfile. |
| ML libraries (numpy / scipy / BLAS) | **NOT STARTED** | No `numpy`, `scipy`, `openblas`, `blas`, `lapack`, `opencl`, `cuda`, or `rocm` in the image list. |
| GPU compute (CUDA / ROCm / OpenCL) | **NOT STARTED** | No CUDA, no ROCm, no OpenCL in the image. (Mesa Vulkan is present — see §7 — but no AI compute stack uses it yet.) |
| Local model / model registry / model catalog | **NOT STARTED** | No model file, no registry, no catalog anywhere in the repo or image. |
| Embeddings / vector store / knowledge index | **NOT STARTED** | No vector store, no embedding model, no index. `sqlite-libs` and `lmdb-libs` are present (embedded DBs HIVE can use), but no knowledge system is built on them. |
| Local AI API / OpenAI-compatible endpoint | **NOT STARTED** | No local API server, no localhost AI endpoint. |
| Desktop assistant — **Vyra (the user-facing AI)** | **NOT STARTED** | No assistant app, no chat UI, no voice interface. Plasma has no built-in AI assistant. There is nothing for the user to talk to yet. |
| Persistent memory / conversation history | **NOT STARTED** | No memory system. (The project's own agent memory lives outside the OS, in the assistant's workspace — that is not an OS feature.) |
| Speech (STT/TTS) | **PARTIAL (incidental only)** | `espeak-ng-1.52.0-4.fc45` is in the image (a basic text-to-speech synthesizer, present as a dependency — likely accessibility). It is not wired into any assistant and is not a HIVE component. No speech-recognition (Whisper) is present. No `ffmpeg` binary is in the image (only `ffmpegthumbs`, a thumbnailer). |
| AI apps in the VYRA STORE catalogue | **NOT STARTED** | The 120-app catalogue (10 categories) contains **no** AI/LLM app. The 8 keyword hits from a naive scan (Thunderbird, Discord, Kontact, Krita, Pinta, MyPaint, Podman Desktop, Tux Paint) are false positives — substring matches on "ai" in "Paint" and similar, not AI apps. No AI category exists. |
| Offline mode / connectivity-loss handling | **NOT STARTED** | No offline-mode detection or switching. NetworkManager is present (see §6) but nothing uses it to switch AI providers. |

### 5.2 What IS available in Fedora 45 (verified — the good news for Phase 2)

The directive's preferred backends are all in the **Fedora 45 stable repos** (verified via the Bodhi updates API, 2026-11-26):

| Backend | Fedora 45 status | Latest stable seen |
|---|---|---|
| `llama-cpp` | **Stable, in F45** | `llama-cpp-b9840-1.fc45` (also b9781, b9672) |
| `ollama` | **Stable, in F45** | `ollama-0.24.0-3.fc45` (also 0.24.0-1, 0.23.4-2) |
| `openvino` | **Stable, in F45** | `openvino-2026.0.0-16.fc45` (also 2026.0.0-15); `intel-npu-driver-1.39.1-2.fc45` is in testing |

So HIVE can install its inference engines with `dnf` — no source build, no COPR, no third-party repo is required for the engines themselves.

**Caveats (UNVERIFIED — Phase 2 must confirm):**
- The exact subpackage layout (does `llama-cpp` ship `llama-server`? which binaries and libraries? what is the installed size?) was not verified — the RPMs were not downloaded or inspected in Phase 1.
- The earlier `mdapi` (apps.fedoraproject.org) check returned nothing for all three packages; that service appears unreliable/deprecated. Bodhi is the authoritative source used here.
- Model files themselves are **not** in Fedora repos — they come from model hubs (Hugging Face, etc.) or verified media, and must be downloaded/installed under a user-approved policy (directive §4: never automatically download models without user-approved download policies).

### 5.3 What the image does have that HIVE can use (plumbing, not AI)

| Item | Version in image | HIVE use |
|---|---|---|
| Python 3 | `python3-3.15.2-1.fc45` | Orchestration / HIVE BRAIN glue. Present as a dependency of Plasma/dnf, not installed deliberately for AI. No numpy/scipy — add only if needed. |
| SQLite | `sqlite-libs-3.54.1-2.fc45` | Embedded store for HIVE memory / knowledge metadata. |
| LMDB | `lmdb-libs-0.9.34-3.fc45` | Embedded key-value store (fast, mmap-based) — an option for the vector/metadata store. |
| PipeWire + WirePlumber | `pipewire-1.6.11-1.fc45` | Audio capture/playback for Vyra's voice (STT/TTS). |
| espeak-ng | `espeak-ng-1.52.0-4.fc45` | Basic TTS fallback (low quality; a real voice needs a neural TTS model in Phase 6). |
| Intel oneVPL runtime | `intel-vpl-gpu-rt-26.3.4-1.fc45`, `libvpl-2.17.0-2.fc45` | Intel GPU video processing runtime. Not AI inference, but evidence the Intel GPU media stack is present. |
| Intel NPU firmware | `intel-npu-firmware-20261019-1.fc45` | NPU firmware is in the image (from `linux-firmware`). The NPU *driver* (`intel-npu-driver`) is in F45 testing. NPU use depends on the CPU having an NPU — UNVERIFIED for the Victus (SKU pending). |
| GPU firmware | `amd-gpu-firmware`, `intel-gpu-firmware`, `nvidia-gpu-firmware` (all 20261019) | Firmware blobs so the OS boots on AMD/Intel/NVIDIA hardware. Firmware is not a driver and not a compute stack. |
| Mesa + Vulkan | `mesa-dri-drivers-26.2.7`, `mesa-vulkan-drivers-26.2.7`, `vulkan-loader-1.4.350`, `vulkan-tools-1.4.350`, `glx-utils` | The GPU compute path HIVE can actually use in the core image (llama.cpp Vulkan backend). See §7. |

### 5.4 What is missing that Phase 2 will need to add

- A C/C++ toolchain is **absent** (no gcc, no cmake, no make, no ninja, no clang — only `git-core` and `pkgconf`). Any HIVE component built from source inside the image needs the toolchain added first. (Not needed for the RPM engines in §5.2.)
- No `ffmpeg` binary (only `ffmpegthumbs`). Speech pipelines that need ffmpeg will need it added.
- No vector/embedding library, no HTTP server framework beyond what Python's stdlib provides (no `python3-aiohttp`/`flask`/`fastapi` in the image list — Phase 2 must confirm what the local API will be built on).

---

## 6. Existing services that HIVE would use or replace

| Service | State in image | HIVE relationship |
|---|---|---|
| systemd 262.1 | IMPLEMENTED | **Use.** HIVE CORE is a systemd service (see §3.3). Do not build a second service manager. |
| NetworkManager (+wifi, +bluetooth) | IMPLEMENTED, enabled | **Use.** Connectivity detection for offline mode (directive §11): HIVE asks NetworkManager whether the network is up, and switches to local inference when it is not. Do not build a second network stack. |
| BlueZ | IMPLEMENTED, enabled | **Use (Phase 8).** Bluetooth is the transport for distributed-HIVE device discovery over a local network. Not needed for Phase 2–7. |
| PipeWire / WirePlumber | IMPLEMENTED | **Use.** Audio for Vyra's voice. Do not build a second audio stack. |
| firewalld | IMPLEMENTED, enabled | **Use.** HIVE's local API must be localhost-only by default (directive §13: do not expose local inference endpoints to public networks). The firewall is the enforcement point. |
| Podman 6.2.0 | IMPLEMENTED | **Option.** Container isolation for inference processes is one way to satisfy the sandboxing requirement (directive §10). But the directive wants native systemd services first; Podman is a fallback/option, not the default. Do not make HIVE depend on Podman. |
| Flatpak + plasma-discover | IMPLEMENTED (base) | **Use for distribution (option).** HIVE or its models could be distributed as Flatpaks via the Store. The Store app itself is NOT STARTED, so this route needs the Store first. |
| `scripts/hardware-report.py` | IMPLEMENTED (discovery only) | **Extend, do not duplicate.** HIVE's resource management (§8 of the directive) needs NPU, VRAM, CPU instruction sets, and storage health — extend this script rather than writing a second detector. |
| bootc (atomic updates + rollback) | IMPLEMENTED | **Use.** HIVE delivered as a derived image/pack inherits atomic rollback. A failed HIVE update boots back to the last good deployment. |
| SELinux (enforcing) + firewalld | IMPLEMENTED | **Use.** The security baseline HIVE builds on. Do not disable SELinux to make HIVE work (directive §10, and the project's standing rule). HIVE's sandboxing must work *within* SELinux. |
| VYRA SHIELD | **NOT STARTED** | **Gap.** HIVE's security architecture (directive §10 — sandboxing, authorization, audit logging) is specified to integrate with VYRA SHIELD, but SHIELD does not exist yet. Phase 7 (HIVE security) and the SHIELD build are interdependent; neither can integrate with the other until one exists. Flag for Phase 2 planning. |
| VYRA RESTORE | **NOT STARTED** | **Gap.** HIVE's recovery (directive §2A — failure recovery; §10 — recovery mechanisms) is specified to integrate with VYRA RESTORE, but RESTORE does not exist yet. bootc rollback is the only recovery mechanism that exists today. |
| VYRA STORE (app) | **NOT STARTED** | **Gap.** The Store is the intended channel for HIVE models/packs, but the app does not exist. Until it does, HIVE distribution is dnf/pack/media only. |
| Desktop assistant (Vyra) | **NOT STARTED** | **Gap.** Vyra is the user-facing AI; there is no assistant UI to integrate HIVE into yet. Phase 9 (HIVE dashboard + system-wide integrations) depends on Vyra existing. |

**Duplication risks to avoid in Phase 2:**
- A second hardware detector (extend `hardware-report.py` instead).
- A second service manager or a second network/connectivity stack.
- A second app store or model-distribution channel (use the Store/pack route once it exists; until then, dnf + verified media).
- A second security framework (build HIVE's sandboxing on SELinux + systemd hardening, and design it so VYRA SHIELD can adopt it later — do not invent a parallel permission system).

---

## 7. Resource reality check

### 7.1 The baseline (what the OS itself needs)

- The core image is ~4.97 GB on disk (uncompressed rootfs). The live ISO is ~3.0 GiB.
- The QEMU boot tests run the Plasma desktop in **4 GB RAM** (TCG, `-m 4096 -smp 2`). The desktop works in 4 GB, so the OS + Plasma + base services fit in roughly ~2 GB, leaving ~2 GB free on a 4 GB machine — too little for any real model alongside the desktop.
- This build/test VM is **7.7 GB RAM, 4 vCPU, no dGPU** (ENTRY class). That is the only hardware actually measured in this project.

### 7.2 What inference needs (feasibility assessment — estimates, NOT a model selection)

llama.cpp CPU inference needs, roughly: model size in RAM + a KV cache for context (a 4k context is on the order of 0.2–0.5 GB for a small model, more for larger models) + the OS/desktop (~2 GB). These are order-of-magnitude figures for planning, not benchmarks — **no model has been run in this project and no inference performance has been measured.**

| Hardware class | RAM | Realistic first model (Q4_K_M) | Why |
|---|---|---|---|
| ENTRY (8 GB, iGPU/CPU only) | 8 GB | **Qwen2.5-0.5B (~0.35 GB) or 1.5B (~0.9 GB)** | Leaves room for the desktop + context. A 3B (~1.9 GB) is possible with care; a 7B (~4.5 GB) leaves almost no headroom on 8 GB and risks swapping. |
| STANDARD (16 GB, modern iGPU/entry dGPU) | 16 GB | **Qwen2.5-3B (~1.9 GB)**, or a 7B with a modest context | Comfortable. iGPU offload via Vulkan/OpenVINO is possible if the hardware supports it. |
| PERFORMANCE (≥32 GB + dGPU) | ≥32 GB | **Qwen2.5-7B / Mistral-7B (~4.1–4.7 GB)**, larger with headroom | The only class where a 7B+ model plus a large context plus creative/specialist models is comfortable. |

**Do not promise any specific model works until it is tested** (Phase 10 validation). The first model choice is a Phase 2 decision, and it must be validated on the actual target hardware (which is currently UNTESTED).

### 7.3 GPU acceleration — what is realistically available in the core image

| Path | Availability in the core image | Notes |
|---|---|---|
| **Vulkan (llama.cpp Vulkan backend)** | **Available.** `mesa-vulkan-drivers-26.2.7` + `vulkan-loader-1.4.350` are in the image. | The most realistic GPU path in the core image. Works on AMD, Intel, and NVIDIA (via Mesa) GPUs that expose Vulkan. Performance and correctness are **UNVERIFIED** — needs testing on the Victus. The Vulkan backend is slower than CUDA for large models but is the only GPU path that does not need a proprietary driver. |
| **OpenVINO (Intel CPU / iGPU / NPU)** | **Available as an F45 RPM** (`openvino-2026.0.0-16.fc45`, stable). Not installed in the image. | The Intel path. NPU firmware is in the image; `intel-npu-driver` is in F45 testing. Whether the Victus CPU has an NPU is UNVERIFIED (SKU pending). |
| **CUDA (NVIDIA)** | **NOT available in the core image.** No proprietary NVIDIA driver, no CUDA toolkit. | Requires the proprietary NVIDIA driver (a Part 2 opt-in by design) **plus** NVIDIA's CUDA repo (CUDA is not in Fedora repos). This is the longest path and is not a core-image option. |
| **ROCm (AMD)** | **NOT available.** ROCm is not packaged in Fedora. | AMD GPU compute would need AMD's repo. Vulkan is the AMD path in the core image. |
| **CPU (llama.cpp, no GPU)** | **Available.** llama.cpp is an F45 RPM; CPU inference needs only the CPU. | The guaranteed fallback (directive §3, §8: CPU fallback). Every class can run CPU inference; speed depends on cores and vector extensions (AVX2/AVX-512 — not yet detected; see §2.2). |

**Bottom line:** the guaranteed inference path on every target is **CPU via llama.cpp**. GPU acceleration is an optimization, not a requirement, and the only GPU path that works in the core image without a proprietary driver is Vulkan (and OpenVINO on Intel). Any claim that a specific GPU accelerates HIVE is UNVERIFIED until tested on the actual Victus SKU.

### 7.4 The live session cannot run HIVE meaningfully

The live session's writable space is RAM-backed tmpfs (see §4.3). Loading a model in live mode consumes RAM that the desktop also needs, and the model vanishes on reboot. On the 4 GB QEMU guest, there is no room for a model alongside the desktop. **HIVE is an installed-system feature.** The live ISO's role is to try the desktop and install — not to run Vyra.

### 7.5 What HIVE adds to the resource picture (order of magnitude, UNVERIFIED)

| Component | Rough added size / cost | Notes |
|---|---|---|
| llama.cpp (RPM) | Tens of MB (binaries + libs) — estimate, UNVERIFIED | Small. The engine is not the size problem; the models are. |
| Ollama (RPM) | Single binary, on the order of a few hundred MB — estimate, UNVERIFIED | Bundles its own llama.cpp. Only needed if Ollama is chosen for model management/dev workflows (directive §3: optional). |
| OpenVINO (RPM) | On the order of several hundred MB to ~1 GB with plugins — estimate, UNVERIFIED | Only needed on Intel hardware. |
| One small model (1.5B Q4) | ~0.9 GB | The minimum useful Vyra. |
| A starter model set (1.5B chat + embedding + Whisper base) | ~1.2 GB | A realistic minimum HIVE footprint. |
| A full starter set (3B chat + embedding + Whisper small + a vision model) | ~3–5 GB | Vision models are the largest single addition. |
| Knowledge packs (docs, embeddings, indexes) | Depends on content; text indexes compress well | Must be versioned and integrity-checked (directive §6). |

These figures must be measured in Phase 2 (`dnf repoquery` for the RPMs, actual GGUF file sizes for the models). Do not budget on them.

---

## 8. HIVE readiness — what the OS provides vs the gaps

### 8.1 What the OS already provides (HIVE can build on this)

- Bootable, installable, updateable (bootc) Fedora 45 + KDE Plasma 6.8 base, with atomic rollback.
- systemd, Python 3.15, SQLite, LMDB, PipeWire, NetworkManager, BlueZ, Podman, Btrfs+zstd, SELinux enforcing, firewalld.
- `hardware-report.py` (extendable hardware detection).
- Fedora 45 repos containing llama.cpp, Ollama, and OpenVINO (verified stable).
- The VYRA STORE catalogue data (120 apps) as the future distribution channel.
- The ISO split / `.vyrapack` design (for delivering HIVE as a pack — though the packs repo and the `vyra-pack` tool are not built yet).
- A verified CI pipeline (GitHub Actions, 3 jobs) that builds the image and the live ISO.

### 8.2 Top gaps (what does not exist)

1. **No inference runtime, no model, no assistant.** HIVE and Vyra are both NOT STARTED. This is greenfield work.
2. **No pack infrastructure.** The packs repo is empty and the `vyra-pack` tool is not built, so the preferred delivery route for HIVE (a pack) does not exist yet.
3. **No VYRA SHIELD / VYRA RESTORE.** HIVE's security and recovery integrations have no counterpart to integrate with.
4. **No Store app.** The distribution channel for models/packs does not exist as an app.
5. **No toolchain in the image.** Any source-built HIVE component needs gcc/cmake/make added.
6. **No target hardware measured.** The Victus SKU is pending and untested; no GPU acceleration has been verified on any real hardware.
7. **No size-budget decision.** The Part 1 budget (≤1.9 GiB) is already exceeded and undecided; HIVE's delivery route depends on that decision.

---

## 9. Phase 2 prerequisites — what must be decided or in place before HIVE CORE

| # | Prerequisite | Owner / Phase 2 decision | Status |
|---|---|---|---|
| 1 | **Delivery route for HIVE** — core image, `.vyrapack`, or on-demand install after first boot? | Owner decision (same decision point as the Compatibility Directive's pack-vs-core question; decide once for both). | **BLOCKED on the owner** (tied to the Part 1 size-budget decision, which is also undecided). |
| 2 | **Part 1 size budget** — accept ~3.0 GiB (or larger with HIVE), or slim the core? | Owner decision. | **BLOCKED on the owner.** |
| 3 | **First model choice** — which model family and size for the first Vyra (e.g. Qwen2.5-1.5B Q4 for ENTRY, or 3B for STANDARD)? Must be validated on real hardware, not just chosen. | Phase 2 decision (with owner input on the quality/size trade-off). | NOT STARTED. |
| 4 | **Model storage location** — `/home/<user>/.local/share/hive/` (per-user) vs `/var/lib/hive/` (system), plus external-media discovery. | Phase 2 design decision. | NOT STARTED. |
| 5 | **Inference engine choice for Phase 2** — llama.cpp (RPM) as primary (directive §3 prioritizes it); Ollama optional for model management/dev workflows; OpenVINO for Intel. Confirm subpackage contents and install sizes with `dnf repoquery`. | Phase 2 verification. | NOT STARTED (availability verified in §5.2; contents UNVERIFIED). |
| 6 | **Hardware baseline** — the exact HP Victus SKU (owner to supply) and at least one physical test machine, so GPU/NPU claims can be verified instead of assumed. | Owner to supply the SKU; Phase 2/10 to test. | **BLOCKED on the owner (SKU pending).** |
| 7 | **HIVE CORE service shape** — systemd unit(s), localhost-only API, SELinux policy, and the failure mode (desktop must boot and work if HIVE CORE fails). | Phase 2 design. | NOT STARTED. |
| 8 | **Model download policy** — user-approved download policies (directive §4: never automatically download models without approval). The policy UI/flow must exist before any model is fetched. | Phase 2 design (with owner input). | NOT STARTED. |
| 9 | **Pack infrastructure (if route 1 is chosen)** — seed `Danteleach/Vyra-os-packs` and build the `vyra-pack` tool. | Phase 2 (shared with the Compatibility Directive's Priority 2). | NOT STARTED (packs repo empty). |
| 10 | **License verification process** — each model family's license must be verified individually (directive §4: do not describe all open-weight models as unrestricted open-source). | Phase 2 process. | NOT STARTED. |

**Recommended Phase 2 order (given the above):** (a) get the owner's delivery-route + size-budget decisions; (b) confirm the RPM contents/sizes with `dnf repoquery`; (c) build HIVE CORE as a systemd service with the llama.cpp RPM and a single small model (1.5B Q4) on the installed system, with models in `/home` and the API localhost-only; (d) validate CPU inference on ENTRY hardware first (the only hardware actually available), then GPU paths once the Victus SKU is known. Do not attempt the full 12-cell HIVE, the knowledge system, or the distributed HIVE until HIVE CORE + one working Vyra is proven offline.

---

## 10. Status table (directive §18 labels)

| Deliverable / area | Status |
|---|---|
| This Phase 1 discovery report | IMPLEMENTED |
| HIVE CORE (service manager, registry, runtime abstraction) | NOT STARTED |
| HIVE BRAIN (orchestration, intent, tool calling) | NOT STARTED |
| HIVE CELLS (12 specialist modules) | NOT STARTED |
| Inference engine (llama.cpp / Ollama / OpenVINO in the image) | NOT STARTED (availability in Fedora 45 repos: VERIFIED) |
| Model catalog / model files | NOT STARTED |
| HIVE storage architecture | NOT STARTED |
| Offline knowledge system (RAG) | NOT STARTED |
| Persistent memory (Vyra's memory) | NOT STARTED |
| Local AI API (localhost endpoints) | NOT STARTED |
| Security architecture (sandboxing, authorization, audit) | NOT STARTED (SELinux + firewalld baseline exists; VYRA SHIELD does not) |
| Offline-first operating mode | NOT STARTED |
| Vyra (the user-facing assistant) | NOT STARTED |
| HIVE dashboard | NOT STARTED |
| Distributed HIVE | NOT STARTED |
| Delivery route + Part 1 size budget | **BLOCKED (owner decision)** |
| Victus SKU / physical hardware verification | **BLOCKED (owner to supply SKU)** |
| Automated testing / validation (Phase 10) | NOT STARTED |

No item above is reported as VERIFIED without evidence. Where this report says VERIFIED, the evidence is cited (package-list grep, Bodhi API, boot-test records, repo files).

---

## 11. Sources used for this audit

- `~/workspace/vyra-os/VYRA-HIVE-Directive-SOURCE.md` (the directive, read in full).
- `Vyra-Foundation/Containerfile` (package list, services enabled, branding phases A–E, A4).
- `Vyra-Foundation/artifacts/vyra-os-0.1.0-dev-packages.txt` (1,347-package image list — grepped for AI/ML/GPU/toolchain packages).
- `Vyra-Foundation/docs/COMPATIBILITY_AUDIT.md` (parallel Compatibility Directive audit — cross-referenced for kernel, drivers, SHIELD/RESTORE, Store, mobile/AOSP; not re-audited here).
- `Vyra-Foundation/docs/BUILD_CHANGE_REGISTER.md` (size-tension section — the +2–4 GiB compat estimate and the pack-vs-core options).
- `Vyra-Foundation/docs/ISO_SPLIT_PACKS.md` (size budget, pack format, Part 1 live-ISO tension, NVIDIA driver as Part 2 opt-in).
- `Vyra-Foundation/docs/HARDWARE_MATRIX.md` (both targets UNTESTED; exact Victus SKU pending).
- `Vyra-Foundation/docs/DEPENDENCIES.md`, `docs/APPLICATION_MANIFEST.md` (in-image packages; VFM apps NOT BUILT).
- `Vyra-Foundation/docs/PHASE_1_REPORT_2026-11-24.md` (image 4,970,953,819 bytes, 1,347 packages; build host ENTRY).
- `Vyra-Foundation/docs/PHASE_2_REPORT_2026-11-24.md` (Titanoboa live ISO, Anaconda, run #9 plan).
- `Vyra-Foundation/docs/SECURITY_AND_DISK_POLICY.md` (disk safety, SELinux, no credentials in images).
- `Vyra-Foundation/scripts/hardware-report.py` (performance/storage classes, detection scope).
- `Vyra-Foundation/installer/Containerfile.live`, `installer/iso.yaml`, `iso_files/configure_iso.sh`, `iso_files/vyra.conf` (live session, GRUB entries, Anaconda profile, Btrfs layout, autostart).
- `Vyra-Foundation/config/bootc-image-builder.toml` (user `vfm`, qcow2-only; anaconda-iso retired).
- `Vyra-Foundation/vyra-branding/store/catalogue.json` (120 apps, 10 categories — checked for AI apps; none found).
- `Vyra-Foundation/vyra-design/ONE_TO_ONE_REPLICA_PLAN.md` (adaptive/mobile behaviour NOT implemented; 0.1 is desktop x86-64 only).
- `.github/workflows/build.yml` (3 jobs: container-build, qcow2-smoke, build-live-iso).
- Fedora Bodhi API, 2026-11-26 (llama-cpp, ollama, openvino in Fedora 45 stable — verified).
- Run records: run #11/#23/#24 live ISOs and boot tests (GRUB, Plymouth, SDDM, Plasma, liveuser, installer GUI defect) — from the project record, not re-run in this audit.
- `live-iso-run24/Vyra-OS-Live.iso` on disk (3,223,527,424 bytes).

## 12. Notes and open items for the parent agent

- The `mdapi` service (apps.fedoraproject.org) returned nothing for llama-cpp, ollama, and openvino — it appears unreliable/deprecated. Bodhi is the authoritative source used for the Fedora 45 availability finding. If the parent re-checks, use Bodhi or `dnf repoquery`, not mdapi.
- The run-24 live ISO byte count in the parent's summary (3,223,527,795) is the **artifact zip** size; the extracted ISO on disk is 3,223,527,424 bytes. Both are ~3.0 GiB. This report cites the extracted ISO size.
- The Compatibility Audit (running in parallel) found the same size-tension conclusion for Wine/Proton/Darling. The two audits agree: the pack route is the only one that keeps Part 1 shippable. The HIVE delivery decision and the Compat delivery decision should be made together, once, by the owner.
- No models were downloaded and no inference was run in this audit. Every model-size and performance figure in §4.4 and §7 is an estimate labelled as such.
