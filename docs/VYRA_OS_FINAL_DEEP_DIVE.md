# Vyra OS — Final Deep Dive: Comprehensive Checklist & Source Guide

**Date:** 2026-11-27
**Author:** Coby (Muse) — research + documentation only
**Status:** Research document. Nothing in this file is a build decision, and nothing here
claims an implementation exists unless the status column says VERIFIED.
**Companion docs (read these first for detail):**
- `../Vyra-OS-Master-Directive-SOURCE.md` — the master directive (end goal, §12 identity, §14 phases)
- `docs/COMPATIBILITY_AUDIT.md` + `docs/BUILD_CHANGE_REGISTER.md` — Compatibility Directive Priority 1 audit
- `docs/HIVE_PHASE1_DISCOVERY.md` — HIVE Phase 1 discovery
- `docs/VYRA_LINK_HEALTH_RESEARCH.md` — Vyra Link + health app research
- `docs/VYRA_SENTINEL_RESEARCH.md` + `docs/VYRA_SENTINEL_VALIDATION_PLAN.md` — Sentinel research + validation
- `docs/VYRA_RAM_EXPANSION_DESIGN.md` — RAM Expansion Phase 1 design
- `docs/ISO_SPLIT_PACKS.md` — ISO split design v2 (.vyrapack)
- `docs/INSTALL_DEEP_DIVE_2026-11-26.md` — live-ISO / Titanoboa / Anaconda research
- `../vyra-design/ONE_TO_ONE_REPLICA_PLAN.md` — 1:1 replica mapping + 13-stage installer tracker
- `docs/PHASE_2_REPORT_2026-11-24.md` — Phase 1/2 authoritative record

**How to read the status labels (used everywhere in §3):**
- **VERIFIED** — seen working in a boot test or a passing test run, with evidence on disk.
- **IMPLEMENTED** — code/config exists in the repo or image, but not yet verified in a boot test.
- **IN PROGRESS** — work is underway or partially landed.
- **DESIGN ONLY** — a written design/spec exists; no code in the image yet.
- **NOT STARTED** — named in a directive or plan; no design, no code.
- **BLOCKED** — cannot proceed until a stated dependency (hardware, owner decision, test) is resolved.

**How the sources in §5 were gathered:** every URL in §5 comes from a real web-search
result returned during this research pass (2026-11-27), from a repo named in the project
brief, or from a source already verified in prior Vyra OS research (noted as such).
Repo paths marked **†** are the projects' canonical GitHub locations as named in the
project brief or in the prior Vyra research docs — they were not re-fetched in this
pass; confirm the exact path before cloning. Where no verifiable link could be found for an area, §5 says so instead of
inventing one.

---

## 1. The end goal — what "Vyra OS as the final operating system" means

The master directive (Vyra-OS-Master-Directive-SOURCE.md) defines the end goal in one
sentence: **a real, bootable, installable Linux operating system — not a website that
resembles one.** Everything in the last 24 hours of work is a step toward that, and the
final OS is the sum of all of the following, working together on real hardware:

1. **A real OS core.** Fedora bootc (image-based, atomic) + KDE Plasma 6 / Wayland +
   systemd + NetworkManager + PipeWire + BlueZ + SELinux enforcing + Flatpak + Podman +
   Btrfs + LUKS2 + Gamescope + Qt6/QML. Release sequence 0.1 Foundation → 0.2 Desktop →
   0.3 Arena → 0.4 Link → 0.5 Unified → 0.8 Beta → 0.9 RC → 1.0 Stable.
2. **A Vyra identity, end to end.** Obsidian #050505 / Carbon #0F0F0F / Gold #DCAE43 /
   Light Gold #FFE49A / Platinum #E0E0E0 / Steel #888888; Bebas Neue/Antonio display,
   Inter/Host Grotesk UI, JetBrains Mono. Tagline "Built to Move Culture Forward";
   slogan "ONE CORE. TWO WORLDS. EVERY DEVICE." The OS must look like Vyra, not Fedora,
   from GRUB through Plymouth, SDDM, desktop, lock screen, installer, and Discover.
3. **A desktop that is a product, not a theme.** The 1:1 replica direction (owner,
   2026-11-26): the system must match the six labelled mood-board images as closely as
   possible — hero wallpaper, gold-ring boot screen, VYRA STORE, installer pre-flight
   checklist, VYRA ARENA, and the adaptive mood board (one core that changes layout and
   feature set by device class: Desktop / Tablet / Mobile / Handheld / Cloud / VFM Link /
   VFM Flash).
4. **A Store that is real.** VYRA STORE preloaded with ≥100 top apps from the top 10
   repositories (or open-source alternatives), duplicates removed, instant/quick install,
   top 10 per category starred with a trust certificate + featured ratings/comments, all
   other apps with ratings + comment sections. (Catalogue data exists: 120 apps. The app
   itself does not.)
5. **A game space that is real.** VYRA ARENA — a game launcher with library, friends,
   party, achievements, system status — backed by the Compatibility ecosystem
   (Wine/Proton/DXVK/VKD3D, Gamescope, MangoHud, controllers, input).
6. **A local mind.** Vyra HIVE — "the mind behind the system" — local offline
   intelligence (llama.cpp GGUF, OpenVINO, optional Ollama; offline RAG, persistent
   memory, local OpenAI-compatible API, dashboard, distributed HIVE). **Vyra** is the
   user-facing AI model that talks to the user via text and/or audio. HIVE powers Vyra.
7. **A connected body.** Vyra Link (IoT device linking, no API keys, no sign-ups) +
   the Health App (unified sensor view + "human intelligence safety check") + Vyra
   Sentinel (automated SOS/MAYDAY: alert user → contact emergency contact → contact
   emergency services, with a human cancel window; predictive health alerts weighed
   against the user's own baseline).
8. **Adaptive memory.** VYRA RAM EXPANSION — 2× physical RAM target by default
   (1×/2×/3× selectable in Settings → RAM Expansion), four tiers (RAM → ZRAM → SSD swap
   → HDD swap), ≥15% free-space floor, surviving restarts/updates/rollbacks; future
   VYRA RESOURCE INTELLIGENCE coordinating RAM, ZRAM, CPU, GPU memory, AI models,
   storage cache, and background processes.
9. **Universal compatibility.** VYRA COMPAT (Windows via Wine/Proton, macOS via Darling
   experimental, ARM64 via FEX/Box64), VYRA INPUT (controllers/keyboards/mice/remotes/
   accessibility), VYRA REMOTE, integrated with VYRA SHIELD.
10. **Security and recovery as features, not afterthoughts.** VYRA SHIELD (Verified
    Boot, self-healing, staged updates, SELinux policy, Secure Boot, TPM) + VYRA
    RESTORE (backup/rollback UI, Btrfs snapshots).
11. **A distribution model that fits the size.** The ISO split (Part 1 Stability ≤1.9 GB,
    Part 2 Performance ≤1.1 GB, Part 3 Aesthetics ≤1.0 GB; total 3.8–4.0 GB) delivered
    as `.vyrapack` tarballs applied via `podman build` of a derived image + `bootc
    switch`, with rollback. (The split is designed, not implemented; the size budget
    itself is still undecided — see §3.17.)
12. **Hardware certification.** Primary: HP Victus family (exact SKU still pending).
    Secondary: entry-level x86-64. Performance classes ENTRY / STANDARD / PERFORMANCE.
    ARM64/mobile is a stated future, not a current target.

**What "final" does NOT mean:** it does not mean every idea ever named is shipped in
1.0. It means the 1.0 release is a coherent, installable, bootable OS in which the
items above are either working, or explicitly deferred with a documented reason — and
nothing is claimed as working that has not been tested on real hardware or in a
recorded boot test.

---

## 2. Where Vyra OS stands — honest snapshot (2026-11-27, ~00:30 EST)

| Area | Status | Evidence |
|---|---|---|
| Foundation image (Fedora 45 bootc, Plasma 6.8.3, 1,347 packages) | **VERIFIED** (image exists, booted) | Phase 1 report; runs 11/22/23/24/25 passed CI |
| Live ISO via Titanoboa (Try + Install) | **VERIFIED** (boots to desktop) | Run 11/23/24 boot tests; run 25 passed, boot test pending |
| Vyra identity text (os-release, hostname, Welcome Center) | **VERIFIED** | Run 23/24 boot tests |
| Batch 01 branding (wallpaper, lock, SDDM, Plymouth theme files) | **IMPLEMENTED** (files in image; rendering partial) | Run 23/24: lock + SDDM pass; Plymouth theme does NOT render |
| Dark scheme (BreezeDark) | **IMPLEMENTED** (root cause found + fixed in Phase A4; boot test pending) | Phase A4, run 25 |
| Phase A4 UI (logo home button, black hero default, Fedora logos replaced, floating glass dock) | **IMPLEMENTED** (boot test pending) | Run 25 ISO built; download/boot test in progress |
| Wallpaper set (5 designs × dark/light × 4 sizes) | **VERIFIED** (in image + picker) | Run 24: 5 packages listed, catalogue.json 120 apps |
| Store catalogue data (120 apps) | **VERIFIED** (in image, valid JSON) | Run 24 Konsole check |
| VYRA STORE app (Qt/QML) | **NOT STARTED** | Concept mockup + interactive replica only |
| VYRA ARENA app | **NOT STARTED** | Concept mockup + interactive replica only |
| Installer pre-flight checklist app + 13-stage tracker | **DESIGN ONLY** | Spec in replica plan; no code |
| Anaconda installer (GUI window) | **BLOCKED / FAILING** | Backend runs, window never appears — 3 consistent TCG failures; needs real-hardware/KVM retest |
| VFM Link + VFM Flash | **NOT STARTED** | Design target only |
| HIVE (local AI) | **DESIGN ONLY** (Phase 1 discovery complete) | No AI packages in the image (0 matches) |
| Vyra Link + Health App | **DESIGN ONLY** (research complete) | No code |
| Sentinel | **DESIGN ONLY** (research + validation harness 11/11 pass) | Hardware tests BLOCKED (no GSM modem, no linked phone, no baseline data) |
| RAM Expansion | **DESIGN ONLY** (Phase 1 design complete) | No swap in the image today (package evidence) |
| Compatibility (Wine/Proton/DXVK/Darling/FEX) | **DESIGN ONLY** (Priority 1 audit complete) | None of it in the image |
| SHIELD / RESTORE | **NOT STARTED** | Names in docs only |
| ISO split + .vyrapack + packs repo | **DESIGN ONLY** | `vyra-os-packs` repo empty (0 commits); no vyra-pack tool |
| Hardware certification (Victus SKU) | **NOT STARTED** | SKU pending; only ENTRY class measured (this VM) |
| Size budget (3.02 GiB vs ≤1.9 GB) | **UNDECIDED** (owner decision pending) | Run 25 live ISO ~3.02 GiB |
| Mobile / AOSP / ARM64 | **NOT STARTED** | No code, no ARM64 build |

**The honest summary in one paragraph:** the foundation is real and boot-tested, the
visual identity is mostly wired in, and the wallpaper/catalogue data is verified in
the image. Everything that makes Vyra OS a *product* rather than a themed Fedora —
the Store app, the Arena app, the installer checklist, HIVE, Vyra Link, Sentinel,
RAM Expansion, Compatibility, SHIELD, RESTORE, the pack split, and hardware
certification — is at DESIGN ONLY or NOT STARTED. That is the gap this checklist exists
to close.

---

## 3. The comprehensive checklist

Each area follows the same five fields: **What it is / Why Vyra OS needs it /
Current status / Key unknowns / Expertise required.**

### 3.1 Desktop shell & Plasma theming (look-and-feel, KWin, SDDM, Plymouth, GRUB)

- **What it is:** the complete visual system from power-on to desktop: GRUB menu,
  Plymouth boot splash (theme + optional frame-sequence animation), SDDM login
  greeter, Plasma look-and-feel package (`org.vyra.desktop`), colour scheme, icon
  theme, cursor theme, KWin window decorations + effects (blur for the glass dock),
  wallpaper packages, lock screen, and the default panel/dock layout (`layout.js`).
- **Why Vyra OS needs it:** the owner's core direction — "Vyra must look like Vyra,
  not Fedora" — is judged here first. Phase A4 (logo home button, black hero default,
  Fedora logos replaced, floating glassmorphism dock, HarmonyOS elegance) is the
  current expression of it.
- **Current status:**
  - **IMPLEMENTED:** Batch 01 wallpaper/lock/SDDM/Plymouth files; look-and-feel
    package; Phase A4 icon set (11 sizes + transparent master), layout.js floating
    dock, `ColorScheme=BreezeDark` fix (root cause of the light-desktop defect found
    2026-11-26), Fedora-logo replacement, black hero default.
  - **VERIFIED:** lock screen art (runs 23/24), SDDM D2 background in test-mode,
    wallpaper packages + picker (run 24), identity text.
  - **NOT VERIFIED / KNOWN DEFECTS:** Plymouth Vyra theme does not render (stock
    spinner; initramfs did not embed/use the theme — runs 23/24); Phase A4 dock/logo/
    dark desktop not yet boot-tested (run 25 pending); SDDM shows no "Vyra OS"
    wordmark and a stock avatar; transient "fedora" logo seen during SDDM test-mode;
    boot 2 of run 23 never rendered the desktop (nondeterministic startup race under
    TCG); GRUB background deferred (Titanoboa generates grub.cfg as fixed text —
    no background field; would need a Titanoboa fork).
- **Key unknowns:** (a) why the initramfs does not embed the Plymouth theme — is it
  a dracut config gap, a Titanoboa initramfs-regen gap, or a theme-file error? (b)
  whether `layout.js` runs at first login on a real install (fallback:
  `plasma-org.kde.plasma.desktop-appletsrc`); (c) whether the dock renders frosted
  (KWin blur) or solid; (d) the full custom Plasma theme/icons/cursors/fonts
  (Bebas Neue/Antonio/Inter/JetBrains Mono are NOT installed and NOT supplied);
  (e) whether the SDDM Breeze theme contains any Fedora logo (RPM never extracted);
  (f) the boot-animation frame sequence (~120 frames) and hero MP4/WebM from the
  visual-asset inventory are not built.
- **Expertise required:** KDE Plasma 6 / Qt6/QML development; KPackage look-and-feel
  format; KWin effects and blur; SDDM QML theming; Plymouth theme format + dracut/
  initramfs; GRUB theming; font packaging; SVG icon-theme authoring.

### 3.2 The installer — Anaconda GTK, the pre-flight checklist app, the 13-stage tracker

- **What it is:** three layers. (1) **Anaconda GTK (`liveinst`)** — the actual
  installer that partitions, installs packages, and configures the bootloader.
  (2) **The pre-flight checklist app** — a custom app that runs *before* Anaconda
  and checks system requirements, disk space, network, digital signature, file
  integrity, dependency resolution, and boot config. (3) **The 13-stage tracker** —
  every installation stage in the GUI, trackable stage-to-stage with a percentage
  plus an overall percentage, as a permanent part of the installation phase (owner
  requirement, 2026-11-26): pre-install stages 1–7 (System Requirements Check, Disk
  Space Verification, Network Connectivity, Digital Signature Verification, Integrity
  of Installation Files, Dependency Resolution, Boot Configuration Check) and install
  stages 8–13 (Partitioning & Formatting, Installing Packages, Configuring Bootloader,
  Writing System Configuration, Finalizing & Cleanup, Reboot / Complete).
- **Why Vyra OS needs it:** installation is the first real interaction a user has
  with the OS. The 1:1 replica's installer checklist screen is one of the six
  labelled images, and the stage tracker is an explicit owner requirement. A broken
  or invisible installer blocks the entire product.
- **Current status:**
  - **IMPLEMENTED:** Anaconda profile (`vyra.conf`, BTRFS, User spoke not hidden),
    CSS-only branding (`vyra.css`, Obsidian background, V-mark `.logo`), installer
    desktop label "Install Vyra OS", live hostname `vyra-live`.
  - **DESIGN ONLY:** the pre-flight checklist app and the 13-stage tracker (spec in
    `ONE_TO_ONE_REPLICA_PLAN.md`; the interactive replica shows the tracker, but the
    builder's capture showed per-stage percentages missing/truncated — owner to
    confirm).
  - **BLOCKED / FAILING:** the installer GUI window never appears — backend runs,
    `/tmp/anaconda.log` shows the Vyra profile loads, but no `webui-desktop` process
    and no window in ~15–17 min, three consistent failures under TCG. Needs retest
    on real hardware or with KVM before it can be called an image defect.
  - **VERIFIED (negative):** F45 Anaconda has no sidebar/topbar/logo pixmaps —
    Phase D is CSS-only (verified by extracting the anaconda-gui RPM).
- **Key unknowns:** (a) which installer UI actually runs under the live session
  (GTK vs WebUI) and why the window never appears; (b) how to surface Anaconda's
  internal stages 8–13 as percentages in a custom tracker (Anaconda's progress API
  vs parsing its logs vs a wrapper); (c) whether the pre-flight app should be a
  separate Qt/QML app launched before `liveinst`, or an Anaconda spoke; (d) how the
  tracker survives the reboot into the installed system (stages 8–13 happen inside
  Anaconda; the "Reboot / Complete" stage is post-install); (e) the Tuna KDE
  installer (`tuna-os/installer`) as a possible future alternative — young/unproven,
  re-evaluate once its KDE frontend is proven in a live ISO.
- **Expertise required:** Anaconda internals (profiles, spokes, `custom_stylesheet`,
  kickstart `%pre`/`%post`, `inst.profile`); GTK 4 / libadwaita; Qt6/QML app
  development; D-Bus service design (pre-flight app ↔ Anaconda); dracut/live boot;
  QEMU/KVM test methodology.

### 3.3 VYRA STORE — the app (Qt/QML, Flatpak/Flathub, the catalogue)

- **What it is:** a native Qt/QML store app skinned to the 1:1 replica's VYRA STORE
  screen (Featured banner, Popular Apps, Recommended, My Downloads, Recently
  Updated, Quick Shortcuts), reading the real catalogue, installing via Flatpak/
  Flathub and Fedora RPMs, with per-app ratings + comments, and the top 10 per
  category starred with a trust certificate + featured ratings/comments.
- **Why Vyra OS needs it:** the Store is one of the six 1:1 replica screens and a
  flagship differentiator — "preloaded with minimum 100 top apps" is an owner
  requirement. plasma-discover cannot be skinned into this layout, so it needs a
  new app.
- **Current status:**
  - **VERIFIED (data):** the catalogue — `vyra-design/vyra-store-catalogue.json`,
    120 apps, 10 categories × 12, 100 starred, 101 open source / 19 proprietary
    (each with a named open-source alternative), 10 repos (Flathub 109, Fedora RPM
    5, RPM Fusion Free 1, vendor repos 4) — is in the image at
    `/usr/share/vyra/store/catalogue.json` and was verified valid in the run-24
    boot test. Ratings/comments are placeholders, not fabricated.
  - **IMPLEMENTED (partial):** `plasma-discover` is installed in the image and
    opens; its featured list is fed by a repo-hosted `featured.json` via
    `featuredurlrc` — but the featured section never loaded in the boot test
    because the guest had no working HTTPS in this VM (mechanism configured,
    unverified on a real network).
  - **NOT STARTED:** the real Store app (Qt/QML). The replica's Store screen is a
    design prototype with working category filters and Install→Open buttons, not a
    real installer.
- **Key unknowns:** (a) the install backend — Flatpak D-Bus API vs `flatpak` CLI
  vs PackageKit, and how RPM installs are handled on a read-only `/usr` (bootc)
  system; (b) where ratings/comments live (local SQLite first, then a service?);
  (c) what the "trust certificate" is mechanically (a signed metadata field? a
  repo-hosted attestation?); (d) how the catalogue is updated without rebuilding
  the ISO (repo-hosted JSON vs `.vyrapack`); (e) the four vendor browser RPMs
  (Chrome, Edge, Vivaldi, Opera) were not individually re-verified; (f) Tor
  Browser installs via a launcher, not a plain package.
- **Expertise required:** Qt6/QML app development; Flatpak + Flathub AppStream
  metadata; PackageKit / libflatpak; Fedora RPM packaging; JSON API design;
  trust/attestation design (signatures, SBOMs).

### 3.4 VYRA ARENA — the game launcher app

- **What it is:** a native game launcher matching the 1:1 replica's VYRA ARENA
  screen: Featured game ("Vanguard: Chronicles" in the mockup — a concept title),
  My Library / Recent Games, Friends List (Online: 12), Party, Recent
  Achievements, System Status. Backed by the Compatibility ecosystem (§3.10) and
  Gamescope for the game session.
- **Why Vyra OS needs it:** Arena is the gaming face of the OS and one of the six
  1:1 screens; the master directive names Gamescope and a game space as core, and
  the owner's gaming empire (VFM Studios) makes this the most visible app.
- **Current status:** **NOT STARTED.** Concept mockup + interactive replica only.
  No Arena code exists. No games exist (the mockup's titles are concept titles).
  No friends/party/achievements backend exists. Gamescope, Steam, Heroic, Lutris,
  Bottles, Wine, Proton are all absent from the image (see §3.10).
- **Key unknowns:** (a) what Arena launches first — native Linux games, Steam,
  Heroic, or VFM's own games (Fear Is Near is the studio's flagship; how it is
  distributed is undecided); (b) whether Friends/Party/Achievements need a backend
  service (they do, if they are real — and building one is a whole project);
  (c) the session model — Gamescope embedded session vs nested on the Plasma
  desktop; (d) controller-first navigation for the Handheld device class.
- **Expertise required:** Qt6/QML app development; Gamescope session management;
  Steam/Heroic/Lutris integration; game-library metadata (IGDB/Steam APIs are
  third-party and need keys — the no-sign-up ethos complicates this); backend
  service design (if Friends/Party are real); controller navigation/UX.

### 3.5 VFM Link + VFM Flash

- **What it is:** two halves of the adaptive mood board. **VFM Link** — the device
  sync hub ("Sync. Share. Stay Connected."): the service that links the user's
  devices (phone, tablet, handheld, cloud session) to the OS. **VFM Flash** — the
  USB installer flow ("Install with Confidence."): the tool that writes Vyra OS to
  a USB stick and verifies it.
- **Why Vyra OS needs it:** both are named device classes on the mood board, and
  the 1:1 direction says the OS "dynamically changes with device screen size and
  functionality." Link is also the transport Vyra Link (health) and Sentinel
  (phone relay) depend on. Flash is how the OS actually reaches a user's machine.
- **Current status:** **NOT STARTED** (both). Design target only. No Link service,
  no Flash tool, no sync protocol, no USB-writer code.
- **Key unknowns:** (a) Link's transport — local network (mDNS/Avahi + TLS?) vs
  cloud relay (contradicts the offline ethos); (b) what Link syncs first (files?
  clipboard? notifications? health data for Sentinel?); (c) Flash's verification
  model (checksum + signature check before writing?); (d) whether Flash is a
  desktop app, a boot-menu option, or both; (e) the phone side — Android first
  (iOS cannot silently place a call — a hard platform limit already noted for
  Sentinel).
- **Expertise required:** Local-network service discovery (mDNS/Avahi); TLS and
  pairing/attestation; USB imaging (`dd`, `udisks2`, ISO verification); Android
  companion-app development; cross-device sync protocol design.

### 3.6 HIVE — local offline intelligence (runtime, models, RAG, dashboard, memory)

- **What it is:** HIVE CORE (the runtime/orchestrator), HIVE BRAIN (the model
  router), 12 HIVE CELLS (capability modules), plus offline knowledge/RAG,
  persistent memory, a local OpenAI-compatible API, a HIVE dashboard, and
  distributed HIVE over LAN. Primary backend llama.cpp (GGUF); OpenVINO for Intel;
  optional Ollama. Vyra — the user-facing AI model — runs on top of HIVE.
- **Why Vyra OS needs it:** HIVE is "the mind behind the system" and the
  single biggest differentiator in the directives: a fully offline AI that never
  needs the cloud. It is also the consumer of RAM Expansion (§3.9) and the
  producer of Sentinel's predictive alerts (§3.8).
- **Current status:** **DESIGN ONLY.** Phase 1 discovery complete
  (`docs/HIVE_PHASE1_DISCOVERY.md`). Implementation NOT STARTED. The 1,347-package
  image contains **zero** AI/ML packages (verified by grep: llama/ollama/gguf/
  openvino/onnx/pytorch/tensorflow/whisper/stable-diffusion — 0 matches; numpy/
  scipy/BLAS/CUDA/ROCm/OpenCL — none). The Store catalogue has no AI/LLM app.
  Backends are available as Fedora 45 RPMs (llama-cpp, ollama, openvino — verified
  via the Bodhi updates API), but exact subpackage contents and install sizes are
  UNVERIFIED.
- **Key unknowns:** (a) the delivery route + size-budget decision (a 1.5B Q4 model
  ~0.9 GB would push the ISO to ~3.9 GiB; a 7B ~4.5 GB past 7 GiB — models must
  NOT be baked into Part 1; routes are `.vyrapack`, on-demand install after first
  boot, or verified external media); (b) the first model choice (recommended:
  llama.cpp RPM + one small model, 1.5B Q4, on the installed system, models in
  `/home`, localhost-only API, CPU inference on ENTRY hardware first); (c) the
  Victus SKU (needed to validate GPU/NPU acceleration claims); (d) the model
  download policy (never auto-download without user approval) and per-model license
  verification (not all open-weight models are unrestricted open source);
  (e) HIVE is an installed-system feature, not a live-session feature (live root
  is a RAM-backed tmpfs overlay — no persistent model store); (f) the image has
  no C/C++ toolchain (no gcc/cmake/make/ninja/clang — only git-core and pkgconf),
  so source-built HIVE components need the toolchain added first; (g) GPU
  acceleration in the core image is Vulkan + OpenVINO, not CUDA (no proprietary
  NVIDIA driver, no CUDA toolkit — Part 2 opt-in by design).
- **Expertise required:** LLM inference engineering (llama.cpp, GGUF quantization,
  KV cache, context windows); RAG/vector databases (ChromaDB/Qdrant/pgvector);
  model licensing; systemd service design; Python + C/C++ build tooling; GPU/NPU
  acceleration (Vulkan, OpenVINO, CUDA/ROCm); voice (Whisper STT, Piper TTS);
  privacy/security (localhost-only APIs, sandboxing).

### 3.7 Vyra Link — IoT linking + the Health App (BLE, device protocols)

- **What it is:** the underlying service behind IoT linking of devices, integrating
  them into a Health App (to be built) that unifies sensors — requiring **no API
  keys and no sign-ups**. Two pillars: standard BLE GATT health profiles (Heart
  Rate `0x180D`, Blood Pressure `0x1810`, Pulse Oximeter `0x1822`, Weight Scale
  `0x181D`, Health Thermometer `0x1809`) read via bleak over BlueZ, and
  Gadgetbridge/openScale protocol knowledge (Pebble, Mi Band/Amazfit, Garmin,
  Huawei, Bangle.js, PineTime, Beurer/Xiaomi/Yunmai/Medisana/Omron scales).
- **Why Vyra OS needs it:** the Health App's "human intelligence safety check" is
  the sensor input for Sentinel (§3.8). Without linked devices there is no baseline,
  no predictive alert, and no escalation.
- **Current status:** **DESIGN ONLY.** Research complete
  (`docs/VYRA_LINK_HEALTH_RESEARCH.md`). No code. BlueZ 5.88 is already in the
  image with `bluetooth.service` enabled. No device was tested — every path is
  documented from specs/wikis/forums/blogs, not verified on Vyra OS.
- **Key unknowns:** (a) the priority device list — recommended: generic BLE chest
  strap (Polar H10 / Wahoo TICKR, live HR + R-R/HRV), Garmin watch (on-watch data
  + USB FIT + Gadgetbridge, no vendor app), generic BLE blood-pressure monitor;
  (b) the closed-device wall — Fitbit (Google account; legacy API shut down
  30 Oct 2026), Apple Watch (no cloud API, no path from Linux), Oura/WHOOP/
  Withings/Samsung (account/subscription/partner approval) cannot be supported
  under the no-API/no-sign-up constraint; (c) newer Amazfit/Mi Band need a
  one-time auth key fetched through the vendor app (one honest compromise);
  (d) Gadgetbridge is Android/Java — its watch/band protocols must be
  re-implemented against BlueZ/bleak using its source as reference, not copied;
  (e) fall detection is the biggest gap (no open watch has a proven fall
  detector); ECG is not available locally; CGM is locally readable but regulated
  and activation-locked.
- **Expertise required:** Bluetooth Low Energy / GATT protocol; BlueZ + bleak
  (Python); Gadgetbridge protocol internals; health-data standards (FIT files,
  HRV analysis); medical-device regulatory awareness (what is/is not a medical
  device); Qt/QML app development (Health App UI).

### 3.8 Vyra Sentinel — automated SOS/MAYDAY (emergency services, E911, GSM, phone relay)

- **What it is:** the working hands of the Health App. Escalation flow: Stage 0
  detect & confirm → Stage 1 alert the user (60 s cancel window, "I'm OK" on
  screen/by voice/by key) → Stage 2 contact the emergency contact (SMS + voice +
  optional Matrix, 60 s for them to confirm/cancel) → Stage 3 contact emergency
  services (phone relay → GSM modem → paid VoIP E911). Predictive health alerts
  from published, baseline-relative research (resting HR >2 SD above the person's
  own average for ≥3 of 5 days; HRV dropping 30–60% below a 30-day baseline;
  the raised-HR + falling-HRV + raised-respiratory-rate triad; SpO2 <90%
  clinical hypoxaemia). E911 location rule: install-time permission for precise
  location, used ONLY to derive the closest physical address as the E911/Wi-Fi
  calling address; all other location requests get approximate location only.
- **Why Vyra OS needs it:** Sentinel is the safety promise of the whole health
  stack — and the most safety-critical feature in the project. Getting it wrong
  (a false 911 call, a missed real emergency, a leaked location) is worse than
  not having it.
- **Current status:** **DESIGN ONLY** (research + validation plan complete;
  owner approved the escalation flow + contact-path priority on 2026-11-27).
  Validation harness 11/11 checks PASS (`scripts/sentinel-e911-test.py` — logic
  only: reverse geocode, address-only storage, consent gate, no-address case,
  decline path; test coordinate was a public landmark, test number fictional,
  never dialled). **BLOCKED:** GSM modem SMS test (this VM has no USB GSM modem,
  no serial/modem devices, gammu not installed — commands written, ready to run
  when the owner provides a modem + SIM + test number); phone-relay test
  (companion trigger path on the phone not built; Android first, iOS cannot
  silently place a call); predictive-threshold check (Vyra Link not built, no
  baseline data).
- **Key unknowns:** (a) the hard limit — a desktop has no cellular radio, so
  Sentinel **cannot call 911 for free from a desktop**; the only genuinely free
  path is relaying to a linked phone's native Emergency SOS; VoIP/SIP E911 is
  paid (~$0.75–$1.50/number/month + ~$75 for a 911 call from a number with no
  registered address); RapidSOS's NG911 Clearinghouse is free to PSAPs, not a
  free push API for a third-party OS; (b) E911 address staleness (the failure
  mode is an out-of-date address, not a missing one — re-confirmation on a
  likely move, once a year as backstop); (c) a desktop has no GPS — install-time
  precise location must come from the user typing the address (primary) or a
  linked phone's GPS via Vyra Link; (d) predictive alerts predict *illness*,
  not emergencies (positive predictive value only 4–9% in the cited COVID work)
  — they justify Tier 1/2 notice-and-check-in, never an automatic 911 call.
- **Expertise required:** Telephony (GSM modems, AT commands, gammu/smstools3,
  FreeSWITCH/Asterisk, SIP/VoIP E911); emergency-services regulation (FCC 47 CFR
  9.11/9.12, Kari's Law, RAY BAUM'S Act, NG911); geocoding (Nominatim) + address
  validation; health-signal statistics (baselines, SD thresholds, HRV); safety
  engineering (fail-safe design, cancel windows, "silence is not an emergency").

### 3.9 RAM Expansion + VYRA RESOURCE INTELLIGENCE (ZRAM, Btrfs swap, PSI, systemd-oomd)

- **What it is:** adaptive physical-to-virtual memory expansion. Target virtual
  memory = 2× physical RAM by default (1×/2×/3× selectable in Settings → RAM
  Expansion). Four tiers: physical RAM → ZRAM → SSD swap (NVMe then SATA) →
  HDD swap (fallback). Storage protection: ≥15% free on the system volume, never
  repartition without approval, never consume all disk, provision the max safe
  amount + report the shortfall if 2× cannot be met. Persistent config, survives
  restarts/updates/bootc deployments/rollbacks. HIVE BRAIN integration (memory
  pressure → unload idle AI models, smaller quantized models). Future: VYRA
  RESOURCE INTELLIGENCE — coordinating RAM, virtual memory, ZRAM compression,
  CPU scheduling, GPU memory, AI model loading, storage caching, background
  processes.
- **Why Vyra OS needs it:** ENTRY-class machines (8 GB) are a supported target,
  and HIVE's models are memory-hungry. Without adaptive memory, the OS either
  wastes RAM or OOM-kills under load. The multiplier target applies to
  **disk-backed** swap only — ZRAM is a separate line (its "size" is uncompressed
  capacity whose contents live IN RAM); the design defines the accounting so
  `R + Z + D` is never reported as "total memory".
- **Current status:** **DESIGN ONLY.** Phase 1 discovery + design complete
  (`docs/VYRA_RAM_EXPANSION_DESIGN.md`, 669 lines). Implementation NOT STARTED.
  Vyra OS today almost certainly has **no swap at all** — `zram-generator-1.2.1`
  IS in the image but `zram-generator-defaults` is NOT (that package ships the
  config without which the generator creates no device), and the Anaconda profile
  creates no swap partition/file. This is package-list evidence, not runtime
  verification — Phase 2 must confirm with `cat /proc/swaps` on a booted system.
- **Key unknowns:** (a) hibernation — recommended out of scope for Phase 1, no
  resume offset set now; (b) delivery route — engine in core image recommended,
  dashboard route decided in Phase 2; (c) Victus SKU still pending (needed to
  validate NVMe ranking and SMART paths on the primary target); (d) first-boot
  provisioning recommended over install-time (undecided); (e) the 15% floor on
  nearly-full small disks — provision nothing and report; (f) real NVMe vs SATA
  vs HDD ranking, real SMART paths, and real swap performance cannot be tested
  in this VM (QEMU virtio-blk, no SMART data, TCG timing meaningless);
  (g) `systemd-oomd` is not installed (Phase 2 evaluation) and smartmontools is
  not needed (udisks2 already provides SMART health).
- **Expertise required:** Linux memory management (ZRAM, swap, PSI, cgroups v2);
  Btrfs internals (NOCOW swap files, `btrfs filesystem mkswapfile`, subvolume
  rules, snapshot interaction); systemd unit/service design; SELinux file
  contexts (`swapfile_t`); Python service development; Qt/QML Settings UI.

### 3.10 Compatibility — VYRA COMPAT (Wine/Proton/DXVK, Darling, FEX/Box64, controllers/input, udev, SDL)

- **What it is:** the universal software/hardware/peripheral compatibility ecosystem.
  **VYRA COMPAT:** Wine/Proton/DXVK/VKD3D-Proton/Bottles/Winetricks/Lutris/Heroic/
  Gamescope/MangoHud for Windows software and games. **VYRA MAC COMPAT:** Darling
  (experimental — never represent macOS compatibility as complete, never bypass
  Apple licensing/signing/DRM). **ARM64:** FEX / Box64 for x86-64 binaries on
  ARM64. **VYRA INPUT:** controllers, keyboards, mice, remotes, accessibility via
  evdev/libinput/SDL/BlueZ. **VYRA REMOTE:** remote play/control. All integrated
  with VYRA SHIELD.
- **Why Vyra OS needs it:** a new OS with no native app library is dead on arrival.
  Compatibility is how Vyra runs the software people already own — and it is the
  engine under VYRA ARENA (§3.4).
- **Current status:** **DESIGN ONLY.** Priority 1 audit complete
  (`docs/COMPATIBILITY_AUDIT.md`, `docs/BUILD_CHANGE_REGISTER.md`). Implementation
  NOT STARTED. **No Windows/macOS compatibility exists in the image** — Wine,
  Proton, DXVK, VKD3D, Gamescope, MangoHud, Lutris, Bottles, Heroic, Steam, Darling,
  FEX, Box64 are all absent. The input foundation IS present via Fedora/Plasma
  defaults (libinput, libevdev, SDL2/SDL3, BlueZ, PipeWire, kernel HID) — but
  udev rules, a controller mapping DB, a calibration tool, an input manager app,
  and device profiles are all missing.
- **Key unknowns:** (a) pack-vs-core — the full compat stack adds +2–4 GiB if baked
  into core (see §3.17); the pack-split design is the intended route but is not
  implemented; (b) Darling is not packaged for Fedora at all — it would need a
  source build and its compatibility is explicitly experimental; (c) ARM64 is
  NOT STARTED — the build pins an amd64-only base digest, with no ARM64 CI job,
  no ARM64 image, no FEX/Box64; (d) anti-cheat: most kernel-level anti-cheat
  (EAC/BattlEye) does not work under Proton on Linux — this bounds what Arena can
  honestly promise for multiplayer titles; (e) the audit's 18 deliverables all
  carry NOT STARTED / IN PROGRESS status labels and must never be reported
  VERIFIED without test evidence.
- **Expertise required:** Wine/Proton internals (prefixes, DXVK/VKD3D translation,
  umu-launcher runtime); Vulkan graphics; SDL3 gamepad API + controller mapping;
  udev rules + libinput; ARM64 emulation (FEX/Box64 internals); Darling/macOS
  ABI; Flatpak sandboxing of game launchers; performance profiling (MangoHud).

### 3.11 VYRA SHIELD — security (Secure Boot, TPM, SELinux policy, verified boot)

- **What it is:** the security subsystem. Vyra Verified Boot + self-healing +
  staged updates (the ArcaneOS-inspired flagship features, clean-room ideas
  only). Concretely: Secure Boot chain, TPM measured boot (UKI + composefs
  digest in PCRs, LUKS2 key sealed to PCR values), SELinux enforcing with a Vyra
  policy (including custom file contexts such as `swapfile_t`), signed OCI images
  (cosign/SBOM/attestations), and a self-healing story (bootc rollback + composefs
  fs-verity per-file verification).
- **Why Vyra OS needs it:** "Verified Boot" is a named flagship feature, and the
  master directive forbids disabling Secure Boot/TPM/encryption without
  documenting consequences and getting approval. A security subsystem that is only
  a name is a liability — especially once Sentinel holds health data and an E911
  address.
- **Current status:** **NOT STARTED** as an implementation. SHIELD appears only as
  a name in docs. What exists today is Fedora's defaults: SELinux enforcing,
  LUKS2 support in the installer profile, and bootc's built-in rollback. No UKI,
  no composefs sealed-image work, no TPM enrollment, no Vyra SELinux policy, no
  image signing pipeline. (Note: the bootc + composefs sealed-image path is now
  a real, documented Fedora capability — sealed Atomic Desktop test images exist —
  but Vyra has not adopted it.)
- **Key unknowns:** (a) signing keys — who holds them, where they live, and how
  the production signing key is protected (the Batch 01 directive explicitly
  forbids changing production signing keys without authorization); (b) whether
  Vyra adopts the Fedora sealed-image model (systemd-boot + UKI + composefs) or
  stays on GRUB; (c) the TPM story on the Victus (TPM 2.0 present? PCR banks?
  firmware behaviour?); (d) how self-healing is surfaced to the user (automatic
  rollback on failed boot? a SHIELD status screen?); (e) the SELinux policy
  surface for every new Vyra service (HIVE, Vyra Link, Sentinel, RAM Expansion,
  Store) — each needs its own domain or it runs unconfined.
- **Expertise required:** UEFI Secure Boot + key management; TPM 2.0 (PCR
  policies, `systemd-cryptenroll`, `systemd-pcrextend`); UKI (`systemd-ukify`,
  `systemd-boot`); composefs / fs-verity / ostree; SELinux policy authoring
  (`semanage`, `audit2allow` — used correctly, not blindly); OCI signing
  (cosign, Sigstore); incident-response thinking.

### 3.12 VYRA RESTORE — backup / rollback UI, Btrfs snapshots

- **What it is:** the user-facing recovery story: backup of user data, restore
  points, Btrfs snapshots, and the bootc deployment rollback — presented as one
  coherent "Restore" experience (not three separate tools the user has to discover).
- **Why Vyra OS needs it:** atomic updates are only half the promise; the other
  half is that a user can undo a bad update, a bad app install, or a bad config
  change without a terminal. It is also the safety net under every other subsystem
  (a bad HIVE model, a bad RAM Expansion allocation, a bad pack install).
- **Current status:** **NOT STARTED.** RESTORE appears only as a name in docs.
  What exists: Btrfs as the filesystem, bootc rollback (deployment switching),
  and the pack design's rollback step. No snapshot UI, no backup app, no restore
  points, no schedule, no "restore my files" flow.
- **Key unknowns:** (a) snapshot policy — automatic snapshots before each update?
  how many are kept, and where (snapshots consume disk that RAM Expansion also
  wants); (b) the swap-file interaction — the RAM Expansion swap file must live
  in a subvolume that is never snapshotted; (c) what "backup" means — local USB
  only, or also a linked device via VFM Link? (d) whether restore covers
  `/home`, `/etc`, or the whole system; (e) the UI — a Settings page, a boot-menu
  entry, or a dedicated app?
- **Expertise required:** Btrfs snapshots/subvolumes/quota; bootc deployment
  model; backup design (incremental, deduplication, encryption); Qt/QML UI;
  disaster-recovery testing methodology.

### 3.13 ISO split + packs (.vyrapack, bootc switch, distribution)

- **What it is:** the distribution design. Two repos (`vyra-os` core,
  `vyra-os-packs` packs + guide), total compressed 3.8–4.0 GB. Part 1 Stability
  core ISO ≤1.9 GB (boots/installs/runs alone), Part 2 Performance ≤1.1 GB,
  Part 3 Aesthetics ≤1.0 GB. Packs are `.vyrapack` tarballs applied via `podman
  build` of a derived image + `bootc switch` (NOT dnf/file-drop — `/usr` is
  read-only), with rollback included. Owner update 2026-11-26: splitting across
  up to 4 repos is authorized for the final flagship OS + install.
- **Why Vyra OS needs it:** the live ISO is already ~3.02 GiB and every new
  subsystem (HIVE models, compat stack, Store apps) makes it bigger. Without a
  pack system, Vyra either ships a bloated core or leaves flagship features out.
  The pack route is also the delivery mechanism HIVE and Compatibility both
  depend on.
- **Current status:** **DESIGN ONLY** (`docs/ISO_SPLIT_PACKS.md` v2). NOT
  implemented. `vyra-os-packs` repo is empty (0 commits). No `vyra-pack` tool
  exists. No pack has been built, applied, or rolled back. GitHub Releases cap
  files at 2 GiB — a live ISO cannot be a release asset; distribution is
  artifacts (7-day expiry) or Internet Archive today.
- **Key unknowns:** (a) the Part 1 size decision (§3.17) gates the whole split;
  (b) the `.vyrapack` format — tarball contents, manifest schema, signature/
  verification, versioning; (c) the `vyra-pack` tool's UX (CLI first? GUI?);
  (d) how packs compose (can Part 2 and Part 3 both apply? in what order?);
  (e) offline distribution — the owner wants it "free and easy to maintain or
  download offline"; (f) what happens when a pack's base image is superseded by
  a core update (rebase story).
- **Expertise required:** OCI image layering + `podman build`; bootc switch/
  rollback semantics; tarball/manifest format design; code signing + verification;
  release engineering; GitHub Actions artifact/release management.

### 3.14 Hardware certification (HP Victus SKU, entry-level, ARM64/mobile)

- **What it is:** proving Vyra OS works on the hardware it claims to support:
  primary HP Victus family, secondary entry-level x86-64, performance classes
  ENTRY / STANDARD / PERFORMANCE, storage classes (32 GB USB live/recovery only;
  32 GB internal experimental; 64 GB limited; 128 GB entry; 256 GB recommended;
  512 GB–1 TB gaming/creative). Plus the stated future: ARM64 and mobile/AOSP.
- **Why Vyra OS needs it:** the master directive forbids claiming untested
  hardware/software is certified. Every subsystem's claims (HIVE GPU/NPU,
  RAM Expansion NVMe ranking, Compatibility physical validation) depend on
  measured hardware, not on this VM.
- **Current status:** **NOT STARTED.** The exact HP Victus SKU is still pending
  from the owner (do not wait for it — but it gates certification). Only ENTRY
  class has been measured — and that was this VM (7.7 GB RAM, 4 vCPU, no dGPU),
  which is discovery only, NOT Victus, NOT certification. ARM64/mobile: NOT
  STARTED — no ARM64 build, no AOSP code, no mobile build. `docs/HARDWARE_MATRIX.md`
  lists both targets as UNTESTED.
- **Key unknowns:** (a) the Victus SKU (CPU/GPU/NPU, NVMe vs SATA, Wi-Fi chip,
  TPM); (b) Wi-Fi/network from the desktop and Firefox launch were never tested
  even in the VM boot tests; (c) the installer has never completed an install
  anywhere (VM or hardware); (d) real-hardware/KVM retest is required before the
  installer-window failure can be called an image defect; (e) display/GPU
  behaviour on NVIDIA vs AMD vs Intel (the Victus line ships all three across
  SKUs).
- **Expertise required:** Hardware qualification methodology; Linux driver stack
  (amdgpu/i915/nouveau/NVIDIA proprietary); Wi-Fi firmware (iwlwifi/ath11k/
  rtw89); NVMe/SMART tooling; QEMU/KVM + real-hardware test harnesses; AOSP
  build system (for the mobile future).

### 3.15 VFM Link / Flash — see §3.5

(Covered above as its own area. Listed here so the checklist is complete in one
scan: VFM Link + VFM Flash are NOT STARTED.)

### 3.16 Adaptive device behaviour (Desktop / Tablet / Mobile / Handheld / Cloud)

- **What it is:** the mood board's core promise — one core, with layout and
  feature set adapting to device class: Desktop = full VYRA OS DESKTOP; Mobile =
  VYRA MOBILE compact shell; Tablet = VYRA TABLET; Handheld/Gaming = VYRA ARENA
  first; Cloud = cloud session view; VFM Link = device sync hub; VFM Flash = USB
  installer flow.
- **Why Vyra OS needs it:** it is the 1:1 replica direction itself ("the mood
  board is how the OS should dynamically change with device screen size and
  functionality") and the slogan made literal — "ONE CORE. TWO WORLDS. EVERY
  DEVICE."
- **Current status:** **DESIGN ONLY.** The interactive replica (artifact
  `vyra-os-ui-ux-design` v2) has a working device switcher (Desktop/Tablet/
  Mobile/Handheld) as a design prototype. The real OS is desktop x86-64 only.
  Adaptive behaviour is a design target, NOT implemented. No mobile shell, no
  tablet layout, no handheld-first session, no cloud session view.
- **Key unknowns:** (a) whether "Mobile" means a phone build of Vyra (AOSP —
  a separate OS effort) or a responsive shell on the same core; (b) how the
  device class is detected (form factor? screen size? explicit user choice?);
  (c) whether Arena-first on Handheld means a Gamescope session replacing the
  Plasma desktop; (d) what "Cloud" is — a remote desktop session, or a
  streamed Vyra instance?
- **Expertise required:** Responsive/adaptive UI design (Qt Quick Layouts,
  Kirigami); Gamescope session management; AOSP (if Mobile is a real build);
  cloud desktop / remote session protocols (RDP/waypipe/SPICE).

### 3.17 The size budget — 3.02 GiB vs ≤1.9 GB

- **What it is:** the open owner decision. The Part 1 Stability core ISO budget
  is ≤1.9 GB. The live ISO was ~2.62 GiB (run 11), ~2.94 GiB (runs 22/23),
  ~3.07 GiB (run 24), **~3.02 GiB (run 25)** — roughly 1.1 GB over budget.
  The growth drivers so far: plasma-discover + plymouth plugins + sddm-breeze
  (~0.3 GiB), the wallpaper set + masters (~80 MB in the image via the wholesale
  `COPY vyra-branding`), and the icon set.
- **Why Vyra OS needs a decision:** the budget gates HIVE Phase 2 and the
  Compatibility pack-vs-core question. Every subsystem's delivery route (core vs
  pack vs on-demand) depends on the answer. Deciding once, for all of them, is
  the point.
- **Current status:** **UNDECIDED.** Asked 2026-11-26 ~08:54 EST with an options
  widget; still unanswered. Options given: (A) accept ~2.8 GB as Part 1;
  (B) trim back to ≤1.9 GB; (C) redefine the split (Part 1 = ~2.8 GB live ISO,
  rebalance Parts 2–3 against the 3.8–4.0 GB total). The 4-repo authorization
  may bear on this but does not by itself answer it.
- **Key unknowns:** (a) what "size" is being budgeted — the live ISO file, the
  installed system, or both; (b) whether the 3.8–4.0 GB total still holds if
  Part 1 grows; (c) how much of the growth is the wholesale `COPY vyra-branding`
  (everything under `vyra-branding/` lands in the image, including 80 MB of
  wallpapers and the pack sources); (d) the trim candidates if (B) is chosen
  (no trim analysis has been done yet).
- **Expertise required:** Image-size analysis (`podman history`, layer
  inspection, `dnf` package sizing); release engineering; product decision-making
  (this one is the owner's call, not a technical derivation).

### 3.18 Release engineering, updates & the Base44 Command Center

- **What it is:** the machinery around the OS: CI (GitHub Actions build.yml —
  3 jobs, verified good at 254 lines), staged updates, the update channel
  (how a user gets from 0.1 to 0.2), release notes, and the Base44 Command Center
  (the owner's game-dev command center — explicitly gated to *after* a bootable
  system exists).
- **Why Vyra OS needs it:** a bootable system with no update path is a dead end.
  Staged updates are a named flagship feature (ArcaneOS inspiration), and the
  whole project runs on CI — the build pipeline IS the release process.
- **Current status:** **IN PROGRESS.** CI works (runs 11/22/23/24/25 all passed;
  run 25 ~14–19 min). Quay digests must be re-verified at every build (Quay GCs
  pins within ~a day — runs #1 and #10 both failed on GC'd digests). The workflow
  file can only be edited by the owner via the GitHub web UI (API 403). The
  branch head is `visual-assets-batch-01` (remote head `e2bd11a`); nothing is on
  `main` from this work and there is no PR. No staged-update mechanism exists
  beyond `bootc upgrade`. No release notes process. Base44 Command Center: NOT
  STARTED (correctly — it is gated).
- **Key unknowns:** (a) when the `visual-assets-batch-01` branch merges to `main`
  (and whether the merge triggers a build — `push` to `main` does); (b) the
  update-channel design (registry tags? signed digests? staged rollout?);
  (c) how a user on 0.1 gets to 0.2 (plain `bootc upgrade` vs a Vyra updater);
  (d) the release cadence for 0.2–1.0.
- **Expertise required:** GitHub Actions / CI design; OCI registry management;
  bootc update semantics; release management; technical writing (release notes).

---

## 4. The five biggest gaps (where Vyra OS is vs the final OS)

Ranked by how much they block the end goal, not by how interesting they are.

1. **Nothing is installed yet — the installer has never completed.** The installer
   GUI window has failed to appear three times under TCG, and no install has ever
   been performed on any hardware. Until an install completes and the installed
   system boots, every "installed system" feature (HIVE, RAM Expansion disk swap,
   SHIELD, RESTORE, the Store's RPM path) is untestable by definition. **First
   move:** retest the installer on real hardware or with KVM, then complete one
   install end to end.
2. **The product apps do not exist.** VYRA STORE, VYRA ARENA, the installer
   pre-flight checklist, VFM Link, VFM Flash, the Health App, and the HIVE
   dashboard are all concept mockups or interactive replicas. The catalogue data
   is real and verified — the apps that read it are not. These are the screens
   the owner judged the OS by in the 1:1 direction. **First move:** pick one app
   (Store, because its data already exists) and build it as a real Qt/QML app
   against the real catalogue.
3. **No AI, no compatibility, no security subsystem — only designs.** HIVE,
   Compatibility, SHIELD, and RESTORE are all DESIGN ONLY or NOT STARTED, and
   together they are most of what makes Vyra OS different from Fedora. The
   research is unusually thorough (audits, discovery docs, validation harnesses),
   which is a genuine asset — but research is not implementation. **First move:**
   decide the size budget (§3.17), because it determines whether HIVE models and
   the compat stack ship in core, in packs, or on demand — and that decision
   gates all three.
4. **The size budget is undecided and already broken.** ~3.02 GiB vs ≤1.9 GB,
   with HIVE (+0.9–4.5 GB of models) and Compatibility (+2–4 GiB) still to come.
   Every subsystem plan currently assumes a delivery route that depends on this
   decision. **First move:** the owner's call — accept, trim, or redefine.
5. **No certified hardware.** The Victus SKU is pending, only ENTRY class has been
   measured (and that was this VM), Wi-Fi and Firefox were never tested even in
   the VM, and ARM64/mobile is untouched. The OS cannot be called 1.0 until it
   has booted and been used on the machine it is built for. **First move:** get
   the Victus SKU, then run the installer + desktop + Wi-Fi + HIVE CPU-inference
   checks on it.

---

## 5. Sources — organized by checklist area

Every link below was returned by a real web search during this research pass
(2026-11-27), named in the project brief, or verified in prior Vyra OS research
(noted as such). Links marked **†** are canonical GitHub locations named in the
project brief — confirm the exact path before cloning. No link here was invented.

### 5.1 Foundation — bootc, image mode, Titanoboa, Universal Blue

**GitHub**
- `ublue-os/titanoboa` † — turns a bootc container into a live desktop ISO.
  (Project-verified: its `action.yml`/`main.sh` at pinned SHA
  `5c457c3d0518bd17e754be0fd98a60d29d26abb4` were read during the install deep
  dive; inputs are only `image-ref` and `iso-dest`; it ships no installer.)
- `bootc-dev/bootc` † — the bootc project itself (OCI image as the OS).
- `osbuild/bootc-image-builder` † — the action used in run #8 (superseded by
  Titanoboa for the live ISO, but the canonical image builder).

**Text & docs**
- Fedora bootc documentation — https://docs.fedoraproject.org/en-US/bootc/
- Fedora bootc getting started — https://docs.fedoraproject.org/en-US/bootc/getting-started/
- bootc.dev conference-talk roundup (DevConf.CZ + Flock 2026, incl. sealed UKI/
  composefs and `dnf rebuild` talks) — https://bootc.dev/blog/2026-jul-07-conference-talks-devconf-flock-2026/
- Universal Blue (the Bazzite/Bluefin model Vyra follows) — https://universal-blue.org/
- FOSDEM 2025 — "Bootable Containers and Image Mode: Transforming Linux OS
  Management with Bootc" — https://archive.fosdem.org/2025/schedule/event/fosdem-2025-4513-bootable-containers-and-image-mode-transforming-linux-os-management-with-bootc/
- Fedora Magazine — "Sealed Fedora Atomic Desktop bootable container images"
  (systemd-boot + UKI + composefs + fs-verity; the SHIELD path) —
  https://fedoramagazine.org/sealed-atomic-desktops-test-images/
- "bootc (Bootable Containers)" — bootc + composefs + UKI measured boot + TPM
  LUKS sealing explained — http://fduthilleul.eu/security/bootc/
- "Immutable Linux with bootc & composefs: 2026 Fleet Guide" —
  https://www.ecn-apps.com/pages/articles/immutable-linux-bootc-composefs-fleet-guide-2026.html
- Fedora Magazine — "Fedora Linux 41 is here!" (image-mode/bootc introduction) —
  https://fedoramagazine.org/announcing-fedora-linux-41/
- "Bootc on Linux in 2026: Image-Mode RHEL and Fedora for Immutable Servers"
  (Linux Secure Ops tutorials) — https://linuxsecureops.com/category/tutorials

**YouTube**
- "Flock 2026 Fedora BOOTC: Building And Operating Image Based Systems"
  (Gursewak Mangat, Flock to Fedora 2026, Prague) —
  https://www.youtube.com/watch?v=ylzzk9bHtWg
- "Fedora bootc: GitOps for Noobs" (Ben Breard, Fedora channel — GitHub Actions
  automation for bootc images) — https://www.youtube.com/watch?v=5ZN_7NDvavY
- "The Next Generation of Linux with bootc" — Fedora Project Podcast ep. 36
  (audio; live demo linked inside) — https://fedoraproject.fireside.fm/36
  (demo video: https://www.youtube.com/watch?v=buY3keP97Jc)
- "A homelab that patches itself every night with Fedora bootc" (short) —
  https://www.youtube.com/shorts/BpW3qQ0eYDg

**Downloads**
- Fedora bootc base images (quay.io/fedora/fedora-bootc:45 — digest must be
  re-verified at every build; Quay GCs pins within ~a day).
- The Vyra OS repo itself: `Danteleach/Vyra-os` (branch
  `visual-assets-batch-01`, head `e2bd11a` at time of writing).

### 5.2 Desktop shell & Plasma theming (KDE, SDDM, Plymouth, GRUB)

**GitHub / code**
- KDE Plasma source lives on invent.kde.org (`plasma-workspace`,
  `plasma-desktop`, `kwin`, `sddm`) — named resource; no deep link verified
  in this pass.
- `codewithevilxd/lainux-cyber-theme` — a complete KDE Plasma 6 theme done
  end-to-end (colour scheme, desktop theme, splash, SDDM, Plymouth, OLED
  #050505 background) — the closest worked example to what Vyra's full theme
  needs to be. Site: https://www.getlainux.in/lainux-cyber-theme
  (repo path from that page: `github.com/codewithevilxd/lainux-cyber-theme`).
- `shakibmolla/aerothemeplasma` — Plasma components incl. KWin effects,
  decorations, and Fedora KDE build dependencies (useful dependency list) —
  https://gitgud.io/shakibmolla/aerothemeplasma/-/commit/971da0554bf8a2de698aa984ba4a44ae7ba269af
- `thelinuxcast/scripts` — `plasma-theme-installer.py`: installs Plasma 6
  themes/SDDM/Plymouth from store.kde.org, with the OCS content-type map
  (global theme 622/722, SDDM 101/207, Plymouth 215) —
  https://forgejo.thelinuxcast.org/thelinuxcast/scripts/src/branch/master/plasma-theme-installer.py

**Text & docs**
- Gentoo KDE wiki (Plasma 6.6/6.7/6.8 versions, USE flags incl. `sddm`,
  `plymouth`, `grub`, `flatpak`) —
  https://wiki.gentoo.org/index.php?title=KDE/pl&diff=1457134&oldid=1456447
- Lainux Cyber theme install guide — SDDM + Plymouth install steps incl.
  `plymouth-set-default-theme -R` and the initramfs rebuild, which is exactly
  the step Vyra's Plymouth fix needs to verify —
  https://www.getlainux.in/lainux-cyber-theme

**YouTube** (all verified as existing search results; all are user-level
customization walkthroughs — useful for the *look*, not for the packaging;
the packaging knowledge is in the repos/docs above)
- "HOW TO CUSTOMIZE KDE PLASMA 6 LOOK LIKE MACOS ON FEDORA 40 KDE"
  (Linux Scoop — themes, Kvantum, SDDM + Plymouth install, macOS layout) —
  https://www.youtube.com/watch?v=tYIGBGyLGRs
- "Customizing KDE Plasma 6 | Beautiful Sweet Violet Theme" (Kvantum, Panel
  Colorizer, launcher icon change) — https://www.youtube.com/watch?v=dsTzQS8PFUw
- "TRANSFORM KDE PLASMA 6.6 LOOK LIKE MACOS ON CACHYOS" (dock, global menu,
  window effects) — https://www.youtube.com/watch?v=IybrdYGncPw
- "KDE Plasma Customization for Beginners" (no-terminal changes: cursors,
  window styles, widgets, start menu, taskbar) —
  https://www.youtube.com/watch?v=u9Otce910qM
- "DEMO: AUTO CUSTOM KDE PLASMA 6.4 LOOK LIKE MACOS ON FEDORA 42, KDE NEON,
  MANJARO 25 KDE, OPENSUSE" — https://www.youtube.com/watch?v=ex-TAKD4C9U
- "Tutorial — How to Make KDE Plasma 6 Elegant and Professional — Fedora 42 +
  Plasma 6.4" (Odysee) —
  https://odysee.com/@linuxscoop:1/tutorial-how-to-make-kde-plasma-6:1
- "KDE PLASMA 6.7 LOOK LIKE MACOS IN MINUTES" (Odysee) —
  https://odysee.com/@linuxscoop:1/kde-plasma-6.7-look-like-macos-in:0

**Gap:** no verified deep link to the KDE developer documentation
(develop.kde.org) for look-and-feel package authoring was returned in this
pass — search for it directly before writing the full theme. The same applies
to a Plymouth theme-authoring reference beyond the Lainux guide above.

### 5.3 Installer (Anaconda, kickstart, pre-flight, tracker)

**GitHub**
- `rhinstaller/anaconda` † — the Anaconda installer source (profiles, spokes,
  `custom_stylesheet`, GTK UI).
- `tuna-os/installer` † — the KDE installer (young/unproven; re-evaluate once
  its KDE frontend is proven in a live ISO).
- `calamares/calamares` † — the Calamares installer (the alternative-installer
  reference; not currently used by Vyra).

**Text & docs**
- Anaconda boot options (incl. `inst.profile`, `inst.ks`, `inst.geoloc`) —
  https://anaconda-installer.readthedocs.io/en/latest/user-guide/boot-options.html
- Fedora wiki — "Anaconda/ExtendingKickstart" (extending the install
  environment; `%pre`/`%post`) —
  https://fedoraproject.org/w/index.php?title=Anaconda/ExtendingKickstart&oldid=923
- Fedora Discussion — kickstart + Ansible automation walkthrough (generating
  `anaconda-ks.cfg`, OEMDRV) —
  https://discussion.fedoraproject.org/t/trying-to-speed-up-fedora-installation-and-configuration-a-journey-towards-automation-with-kickstart-and-ansible/97022

**Gap:** no verified video or doc was found in this pass that shows how to
surface Anaconda's internal install stages as percentages to a custom tracker
UI. That is a research task in itself (Anaconda's progress API / DBus / log
parsing) — do not assume it exists until it is found in the Anaconda source.

### 5.4 VYRA STORE (Flatpak, Flathub, AppStream)

**GitHub**
- `flatpak/flatpak` † — the Flatpak runtime (libflatpak is the API the Store
  app should use, not shelling out to the CLI).
- `flathub/flathub` † — the Flathub repository.

**Text & docs**
- Flathub MetaInfo guidelines (AppStream metadata, validation with
  `flatpak-builder-lint`) —
  https://docs.flathub.org/docs/for-app-authors/metainfo-guidelines
- Flathub API — `GET https://flathub.org/api/v2/appstream/{app_id}` returns
  AppStream metadata, releases, screenshots, no API key (verified live
  21 Aug 2026 in the source) —
  https://bytetools.bytevancer.com/public-apis/development/flathub-api
- `flatpak-metadata(5)` man page (metadata file format: `[Application]`,
  `[Context]`, permissions) —
  https://man.archlinux.org/man/flatpak-metadata.5.en.raw

**Gap:** no verified video on building a custom software-centre UI on
libflatpak was found in this pass. The Discover source (`plasma-discover`,
invent.kde.org) is the closest working reference — read it before designing
the Store's backend.

### 5.5 Games & Arena (Gamescope, Steam, Heroic, Lutris, Bottles)

**GitHub**
- `ValveSoftware/gamescope` — the SteamOS session compositing window manager;
  the micro-compositor for the Arena game session (nested or embedded, FSR/NIS
  upscaling, frame limiting) — https://github.com/ValveSoftware/gamescope
- `Heroic-Games-Launcher/HeroicGamesLauncher` † — Epic/GOG/Amazon client
  (GPL-3.0, Electron/React/TS, Flathub `com.heroicgameslauncher.hgl`).
- `lutris/lutris` † — universal game manager, community install scripts.
- `usebottles/bottles` † — sandboxed Wine prefix manager (Soda/ProtoSoda
  runners, umu integration since v66).

**Text & docs**
- "umu, Wine and Proton: understanding compatibility tools and choosing
  Bottles runners" — the execution chain (Wine → Proton → umu → manager),
  current as of Oct 2026 —
  https://shangshui0302.github.io/en/writing/umu-wine-proton-runners/
- "Lutris vs Heroic vs Bottles on Linux" (Nov 2026; versions Lutris 0.5.22,
  Heroic 2.22.4, Bottles 67.6; umu now default in all three) —
  https://sumguy.com/lutris-vs-heroic-vs-bottles/
- "Running Games on Linux: A Comprehensive Guide" (Wine, DXVK, VKD3D,
  Proton, Steam Play, Heroic, Lutris, Bottles, ProtonDB) —
  https://linuxvox.com/blog/running-games-on-linux/
- "Best apps for Linux gaming in 2026 (we tested 8)" — tested on clean
  Fedora 41 with a current AMD GPU; Steam, Lutris, Heroic, Bottles,
  ProtonUp-Qt compared —
  https://de.unstore.io/discover/best-apps-for-linux-gaming-desktop/

**Gap:** no verified video specifically about building a custom game launcher
on Gamescope was found in this pass. The gamescope README (linked above) is
the primary source.

### 5.6 Compatibility — Wine/Proton/DXVK, Darling, FEX/Box64

**GitHub**
- `ValveSoftware/Proton` † — Valve's Wine-based compatibility layer.
- `doitsujin/dxvk` † — Direct3D 8/9/10/11 → Vulkan.
- `HansKristian-Work/vkd3d-proton` † — Direct3D 12 → Vulkan.
- `darlinghq/darling` † — Darwin/macOS translation layer for Linux
  (GPLv3, WIP — Emulation General Wiki lists it as active but not
  recommended). Project site: https://www.darlinghq.org
- `FEX-Emu/FEX` † — x86/x86-64 on ARM64 Linux (MIT). Site: https://fex-emu.com
- `ptitSeb/box64` † (and `box86`) — x86-64 Linux programs on ARM64/RISC-V/
  LoongArch (MIT). Site: https://box86.org
- `Open-Wine-Components/umu-launcher` † — the runtime that lets non-Steam
  launchers run Proton like Steam does.

**Text & docs**
- Emulation General Wiki — "Compatibility layers" (Wine 11.0, Darling git,
  Box86/Box64 v0.3.8/v0.4.2, FEX git, with licences and status) —
  https://emulation.gametechwiki.com/index.php?title=Compatibility_layers&curid=1945&diff=152313&oldid=149072
- "Best Game Compatibility Layers in 2026" (Inferse) —
  https://www.inferse.com/best/game-compatibility-layers/
- "Best Game Compatibility Layers in 2026" (iTechFAQs) —
  https://www.itechfaqs.com/best/game-compatibility-layers/
- "Best Game Compatibility Layers in 2026" (MEFMobile) —
  https://mefmobile.org/best/game-compatibility-layers/
- Darling fork notes (VibeDarling — AI-assisted development, Homebrew casks,
  ARM64 + x86_64) — https://shadowgraph.io/VibeDarling/darling

### 5.7 HIVE — local AI (llama.cpp, Ollama, OpenVINO, RAG, dashboards)

**GitHub**
- `ggml-org/llama.cpp` — the inference engine (118k+ stars, 450+
  contributors; `llama-server` on :8080 with an OpenAI-compatible `/v1` API;
  GGUF quants; CPU/CUDA/ROCm/Vulkan/Metal backends). The HIVE primary backend.
- `ollama/ollama` † — the user-friendly wrapper over llama.cpp
  (optional HIVE backend; `ollama serve` on :11434).
- `open-webui/open-webui` — extensible self-hosted AI platform, offline
  capable, built-in RAG (9 vector DBs: ChromaDB, PGVector, Qdrant, Milvus,
  Elasticsearch, OpenSearch, Pinecone, S3Vector, Oracle 23ai), MCP/MCPO/
  OpenAPI tools, native desktop app with built-in llama.cpp engine —
  https://github.com/open-webui/open-webui
- `Osmantic/ODS` — a one-command local-AI server stack (Ollama/Open WebUI/
  n8n/ComfyUI/dashboard/RAG/voice) — a reference for how HIVE's pieces fit
  together, not a dependency — https://github.com/Osmantic/ODS

**Text & docs**
- "What Is llama.cpp? Run GGUF Models Locally" (explainx.ai, updated
  Oct 2026; `llama-cli` vs `llama-server`, install paths, vs Ollama/vLLM) —
  https://explainx.ai/blog/what-is-llama-cpp-run-models-locally-2026
- "Run Local AI with llama.cpp" (madebyagents — specs, backends, GGUF) —
  https://www.madebyagents.com/inference-engines/llamacpp
- "llama.cpp Quickstart with CLI and Server" (dev.to — brew/winget, prebuilt
  binaries, CMake + CUDA build, GGUF picking) —
  https://dev.to/rosgluk/llamacpp-quickstart-with-cli-and-server-bfl
- "Running LLMs on Your Laptop Without a $10K GPU" (dev.to — Ollama +
  llama.cpp + quantization, practical) —
  https://dev.to/thousand_miles_ai/running-llms-on-your-laptop-without-a-10k-gpu-3a30
- "How to Run LLMs Locally When Cloud AI Gets Too Invasive" (dev.to —
  hardware reality check: 7B ≈ 8 GB, 13B ≈ 16 GB; Ollama API; llama.cpp
  direct) —
  https://dev.to/alanwest/how-to-run-llms-locally-when-cloud-ai-gets-too-invasive-59p5
- "Run LLMs Locally in November 2026" (Jason Ead — the memory math nobody
  shows: model file + KV cache; Ollama v0.40.15, LM Studio 0.4.28,
  llama.cpp b12189, vLLM v0.33.0; model-size table by VRAM) —
  https://aiblog.jasonead.com/blog/2026/11/15/run-llms-locally-november-2026/
- "How to Run LLMs Locally: Ollama, llama.cpp, and Hardware Requirements"
  (tcal.net) — https://www.tcal.net/blog/local-llm-setup-guide/

**YouTube**
- "Meta's Open-Source Muse Glimmer Is INSANE — AI You Can Run Locally"
  (Useful AI Hacks — installing a 30B model locally, Ollama vs llama.cpp
  build failures and fixes, context-window tuning; a good cautionary
  example of how fast "latest model" support moves) —
  https://www.youtube.com/watch?v=4-hLudCpGOE

**Downloads**
- GGUF models: Hugging Face (GGUF model hub — named resource; no deep link
  verified in this pass). Model licences must be checked per model.
- Fedora 45 RPMs (verified via Bodhi in Phase 1): `llama-cpp`,
  `ollama`, `openvino` — exact subpackage contents/sizes UNVERIFIED.

### 5.8 Vyra Link + Health App (BLE, Gadgetbridge, wearables)

**GitHub / code**
- `Freeyourgadget/Gadgetbridge` (Codeberg) — the no-cloud companion app
  (AGPLv3): Pebble, Mi Band/Amazfit, Garmin, Huawei, Bangle.js, PineTime.
  The protocol reference Vyra Link must re-implement against BlueZ/bleak.
  Site: https://gadgetbridge.org — supported-device list:
  https://gadgetbridge.org/gadgets/ (named; not re-fetched in this pass).
- `Tubbles/pinetime-hacks` — `doc/research-gadgetbridge.md`: Gadgetbridge
  0.82.0 BLE Intent API, PineTime/InfiniTime services, MTU and GATT-cache
  lessons — https://github.com/tubbles/pinetime-hacks/blob/HEAD/doc/research-gadgetbridge.md

**Text & docs**
- Gadgetbridge on F-Droid (v2026.11.1; "without the vendor's closed source
  application and without the need to create an account") —
  https://f-droid.org/packages/nodomain.freeyourgadget.gadgetbridge/?ref=voidnull.es
- "Gadgetbridge Review: Private Health & Fitness in 2026" (PrivacyTools.io) —
  https://privacytools.io/app/gadgetbridge
- "Syncing wearables to a self-hosted store: Gadgetbridge and friends"
  (Big Iron, 2026-06-29 — the self-hosted pipeline: local storage → export →
  sync → dashboard; honest constraints: Android-only, device support gates
  everything) —
  https://www.bigiron.cc/guides/syncing-wearables-to-a-self-hosted-store-gadgetbridge-and-friends
- "Solution for Capturing Data from Wearable Devices" (XoveTIC 2023 paper —
  Mi Band via Gadgetbridge vs Google Fit; the pairing-key problem for Mi
  Band 5/7) —
  https://pdfs.semanticscholar.org/e4d0/ff80d363ce81fa8b3103c819eaa181e24d71.pdf
- "Gadgetbridge is an open-source replacement for the Android app of Pebble,
  Mi Band, Amazfit, and other smart bands" (XDA, 2019 — still the clearest
  plain-language explainer) —
  https://www.xda-developers.com/gadgetbridge-open-source-replacement-app-pebble-mi-band-amazfit/

**Gap:** no verified link to the `bleak` Python library docs or the Bluetooth
SIG GATT service specifications was returned in this pass — both are needed
before writing Vyra Link's BLE code (bleak is MIT/Python over BlueZ; the
standard service UUIDs are in the Vyra Link research doc).

### 5.9 Sentinel (emergency services, E911, GSM, phone relay)

**Text & docs (law — the authoritative layer)**
- FCC — "911 and E911 Services" (E911 Phase I/II, Kari's Law, RAY BAUM'S
  Act, 47 C.F.R. Part 9) — https://www.fcc.gov/general/9-1-1-and-e9-1-1-services
- Federal Register, Vol. 84 No. 234 (5 Dec 2019) — FCC Report and Order
  implementing Kari's Law and RAY BAUM'S Act; "dispatchable location" defined
  as the street address + room/floor/suite —
  https://www.govinfo.gov/content/pkg/FR-2019-12-05/html/2019-20137.htm
- Bandwidth — "Guide to E911 Regulations" (Kari's Law requirements, RAY
  BAUM'S Act phases: fixed VoIP 6 Jan 2021, non-fixed VoIP 6 Jan 2022) —
  https://www.bandwidth.com/resources/bandwidths-guide-to-e911-regulations/
- Cisco — "Next-Generation 911 (NG911) | Kari's Law" (911 Act, E911, NG911,
  MLTS obligations) —
  https://www.cisco.com/c/en/us/products/unified-communications/next-gen-karis-law.html

**Prior Vyra research (in-repo, read these before any new work)**
- `docs/VYRA_SENTINEL_RESEARCH.md` (§6 escalation flow, §8 FOSS build list:
  FreeSWITCH/Asterisk, Linphone, gammu/smstools3, bleak, Matrix/Synapse,
  Piper TTS, faster-whisper/Whisper.cpp, Holler, FallGaurd; §7 E911 location
  rule + privacy policy).
- `docs/VYRA_SENTINEL_VALIDATION_PLAN.md` + `scripts/sentinel-e911-test.py`
  (11/11 harness pass).

**Gap:** no verified video, GSM-modem tutorial, or RapidSOS/NG911 developer
doc was returned in this pass. The GSM-modem test path (gammu + a USB modem
+ SIM + test number) is documented in the validation plan; the phone-relay
path needs the companion app (§3.5) first.

### 5.10 RAM Expansion + Resource Intelligence (ZRAM, Btrfs swap, PSI, oomd)

**GitHub**
- `systemd/zram-generator` † — the generator that creates zram devices from
  `/etc/systemd/zram-generator.conf` (the package already in the Vyra image
  is `zram-generator-1.2.1`; the missing piece is `zram-generator-defaults`,
  which ships the config).

**Text & docs**
- Fedora Discussion — "Setup hibernation on Fedora Atomic Desktops" (the
  complete Btrfs swapfile recipe: `btrfs subvolume create /var/swap`,
  `btrfs filesystem mkswapfile --size 40g --uuid clear`, fstab `pri=0`,
  **SELinux `swapfile_t` labelling** — the step most guides miss) —
  https://discussion.fedoraproject.org/t/setup-hibernation-on-fedora-atomic-desktops/121534
- Fedora Discussion — "I don't like zram on SSD" (Fedora's SwapOnZRAM
  rationale; zram + disk swap coexisting) —
  https://discussion.fedoraproject.org/t/i-dont-like-zram-on-ssd/24789
- "Swap, swapfiles, and zram" (freberg.guru — Btrfs NOCOW warning, `btrfs
  filesystem mkswapfile` vs `fallocate`, zram setup) —
  https://guides.freberg.guru/guides/general/swap-swapfiles-and-zram
- "Setting Up Swap Space: zram, Swapfiles & Partitions" (lissot.net —
  `systemd-zram-generator` config, Btrfs swapfile, fstab priorities) —
  https://lissot.net/partition/partition-08.html
- LinuxDoc — "Partition mini-HOWTO: GPT, EFI partition, swap, LVM and
  LUKS2" (updated Nov 2026; `mkswap --file` on util-linux 2.41+, Btrfs
  swapfile rules, `zram-generator-defaults`) —
  https://www.linuxdoc.org/HOWTO/mini/Partition.html
- "Linux PSI: The Pressure Metrics Load Average Wishes It Were" (SumGuy —
  `/proc/pressure/{cpu,memory,io}`, `some` vs `full`, avg10/60/300) —
  https://sumguy.com/psi-memory-pressure-monitoring/
- PSI notes (laveeshb/linux-kernel-internals — triggers, `poll()`/epoll,
  per-cgroup pressure) —
  https://github.com/laveeshb/linux-kernel-internals/blob/HEAD/docs/mm/psi.md
- "systemd-oomd — PSI-driven userspace OOM killing and its config traps"
  (Hivebook wiki — requirements, `ManagedOOMSwap`/`ManagedOOMMemoryPressure`,
  candidate-selection rules) —
  https://www.hivebook.wiki/wiki/systemd-oomd-psi-driven-userspace-oom-killing-and-its-config-traps
- `systemd-oomd.service(8)` man page —
  https://Man.archlinux.org/man/systemd-oomd.service.8.en.txt

**Prior Vyra research (in-repo):** `docs/VYRA_RAM_EXPANSION_DESIGN.md`
(§§1–15: accounting formula, Btrfs constraints, bootc placement, HIVE
interface, dashboard spec, 7 open questions).

### 5.11 SHIELD (Secure Boot, TPM, UKI, SELinux) + RESTORE

**Text & docs**
- Fedora Magazine — sealed Atomic Desktop test images (systemd-boot + UKI +
  composefs + fs-verity; passwordless TPM disk unlock) —
  https://fedoramagazine.org/sealed-atomic-desktops-test-images/
- "Fedora 41+: Verified and Measured Boot with UKI, Full Disk Encryption
  and TPM-based unlocking" (gist — `systemd-pcrextend` in F45,
  `systemd-ukify`, `sbsigntools`, `systemd-cryptenroll`, PCR11 policy) —
  https://gist.github.com/jasker5183/433f818f26a3f82b5b452d58dfa64ec7
- "Unified Kernel Image and Measured Boot Hardening" (systemshardening.com —
  BootHole, UKI as a single signed PE, TPM2 LUKS sealing, adversary models) —
  https://www.systemshardening.com/articles/linux/uki-secure-boot-hardening/
- "bootc (Bootable Containers)" — UKI measured boot + composefs digest in
  the kernel command line + TPM PCR sealing chain —
  http://fduthilleul.eu/security/bootc/
- "Immutable Linux with bootc & composefs: 2026 Fleet Guide" (fs-verity,
  UKI TPM2, rollback times) —
  https://www.ecn-apps.com/pages/articles/immutable-linux-bootc-composefs-fleet-guide-2026.html

**Gap:** no verified SELinux-policy authoring tutorial or Btrfs-snapshot UI
reference was returned in this pass. Both are needed before SHIELD/RESTORE
design work starts (SELinux policy for the new Vyra services; snapshot
policy + UI). The Fedora hibernation thread (§5.10) is currently the only
in-hand source for the `swapfile_t` labelling pattern.

### 5.12 ISO split, packs, distribution, release engineering

**Prior Vyra research (in-repo — these are the primary sources; no better
external source was found in this pass)**
- `docs/ISO_SPLIT_PACKS.md` (v2 design: 2 repos, Part 1/2/3 budgets,
  `.vyrapack` via `podman build` + `bootc switch`).
- `docs/INSTALL_DEEP_DIVE_2026-11-26.md` (§9 YouTube addendum, §10 Dakota
  verification, Titanoboa pinning).
- `docs/BUILD_CHANGE_REGISTER.md` (the running register of build changes).

**Gap:** no external `.vyrapack`-equivalent format or image-based-OS pack
system was found in this pass. The closest analogues are Universal Blue's
image layering and Fedora's bootc switch model (§5.1) — the pack format
itself is a Vyra invention and needs its own design doc before any code.

### 5.13 Hardware (Victus, entry-level, ARM64/mobile)

**Gap:** no Victus-specific Linux resource was verified in this pass, and none
should be cited until the exact SKU is known. General resources worth reading
once the SKU lands: the HP support pages for that SKU (drivers/firmware),
the Linux Hardware database (linux-hardware.org — named resource, not
re-fetched), and the Fedora Hardware Matrix in-repo
(`docs/HARDWARE_MATRIX.md`, both targets UNTESTED). For ARM64/mobile, the
FEX/Box64 and Darling sources in §5.6 are the starting point; no AOSP build
guide was verified in this pass.

---

## 6. Honest limits — what could not be verified

1. **No video was watched in full.** YouTube entries above are verified as
   existing search results (title, channel context, URL). Their exact contents,
   quality, and current accuracy were not watched end to end. Treat them as
   leads, not as vetted tutorials.
2. **Repo paths marked † were not re-fetched.** They are the canonical GitHub
   locations of projects named in the brief. Confirm each path before cloning.
3. **Several areas returned no verifiable source in this pass** and are flagged
   as Gaps above rather than filled with invented links: KDE developer docs
   (look-and-feel authoring), a Plymouth theme-authoring reference, the
   Anaconda progress API for the 13-stage tracker, a libflatpak Store-UI
   reference, a Gamescope custom-launcher reference, bleak docs + Bluetooth
   SIG GATT specs, GSM-modem/NG911 developer docs, SELinux policy authoring,
   a Btrfs-snapshot UI reference, any `.vyrapack` analogue, and any
   Victus-SKU-specific Linux resource.
4. **Search results are a snapshot.** Several sources are dated 2026 and
   describe fast-moving projects (llama.cpp build numbers, Bottles/Lutris/
   Heroic versions, Fedora 45 package versions). Re-check versions at the time
   of use; do not treat a November 2026 version number as current.
5. **Nothing in this document was tested.** It is research + documentation
   only, per the task. No code was written, no Containerfile changed, no push
   made, no VM touched. Statuses in §2/§3 come from the project's own docs
   and boot-test records, not from new testing in this pass.
6. **The run-25 boot test was still in progress when this was written.**
   Phase A4's dock/logo/dark-desktop claims are IMPLEMENTED, not VERIFIED.
   If the run-25 boot test changes any status in §2/§3, this document should
   be updated to match — it is a snapshot of 2026-11-27 ~00:30 EST.

---

## Appendix A — Suggested sequence (research order, not a build order)

The order below follows dependency, not enthusiasm. Each step unblocks the
next; skipping ahead repeats the pattern of the last 24 hours (designs piling
up ahead of the thing they depend on).

1. **Decide the size budget** (§3.17) — one owner call, gates HIVE + Compat
   delivery routes.
2. **Finish the installer** (§3.2) — real-hardware/KVM retest, then one
   completed install. Until this works, installed-system features cannot be
   tested at all.
3. **Verify Phase A4 in the run-25 boot test** (§3.1) — dock, logo button,
   dark desktop, no Fedora "f". Close the Plymouth initramfs defect.
4. **Build the Store app** (§3.3) — its data already exists and is verified.
5. **Get the Victus SKU + certify ENTRY/STANDARD on real hardware** (§3.14).
6. **HIVE Phase 2** (§3.6) — first model on the installed system, CPU
   inference, localhost-only API.
7. **RAM Expansion Phase 2** (§3.9) — engine + dashboard, on the installed
   system (needs §2's install to exist).
8. **Compatibility Phase 2** (§3.10) — Wine/Proton in a pack (needs §1's
   budget decision + §3.13's pack tool).
9. **Vyra Link + Sentinel hardware tests** (§3.7, §3.8) — needs a modem, a
   SIM, a linked phone, and 14–30 days of baseline data.
10. **SHIELD + RESTORE** (§3.11, §3.12) — needs the signing-key decision and
    the SELinux policy surface of every service above.
11. **Arena, VFM Link/Flash, adaptive device behaviour** (§3.4, §3.5, §3.16)
    — the visible product, built on the layers above.
12. **ISO split + packs implementation** (§3.13) — the distribution that
    carries all of it.

*End of deep dive.*
