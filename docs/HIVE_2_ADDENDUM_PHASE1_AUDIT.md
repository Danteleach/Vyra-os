# VYRA HIVE 2.0 ADDENDUM — Phase 1 Audit

**Date:** 2026-11-27
**Addendum:** `~/workspace/vyra-os/VYRA-HIVE-2-ADDENDUM-SOURCE.md` (Master Execution Addendum — VYRA VOICE + PERSONAL LEARNING + GLOBAL SECURITY IMMUNITY, owner, VFM Studios)
**Parent directive:** `~/workspace/vyra-os/VYRA-HIVE-2-Directive-SOURCE.md` (VYRA HIVE 2.0 — Personal Intelligence, Distributed Compute & Privacy-Preserving Collective AI)
**Phase:** PHASE 1 — AUDIT (of the addendum's implementation)
**Status:** IMPLEMENTED (this document). Every finding below is a Phase 1 audit record, not an implementation.
**Scope:** Research + documentation only. No code was changed, nothing was pushed, no VM was touched, no models were downloaded.

## Naming — read this first, the names collide

The addendum introduces a third "Sentinel" and a second "Vyra" surface. Keep all four distinct or the audit (and the code) becomes unreadable:

| Name | What it is | Status |
|---|---|---|
| **HIVE** | "The mind behind the system" — the local intelligence infrastructure (HIVE CORE, HIVE BRAIN, inference engine, storage, knowledge, memory). Backend, not user-facing. | NOT STARTED (HIVE Phase 1 discovery, 2026-11-26) |
| **Vyra** | The AI model that interacts with the user via text and/or audio. The user-facing assistant. Powered by HIVE. The addendum gives Vyra a **voice** (§1) and **owner-only learning** (§2). | NOT STARTED |
| **Vyra Sentinel** (personal) | The **working hands** — the personal health and safety guardian: automated SOS / MAYDAY escalation (user → emergency contact → emergency services), predictive health alerts, E911 address. Research + validation plan complete; the service itself is NOT STARTED. | RESEARCH ONLY (`docs/VYRA_SENTINEL_RESEARCH.md`, `docs/VYRA_SENTINEL_VALIDATION_PLAN.md`) |
| **Vyra Sentinel Core** (global) | The **new** subsystem in this addendum (§3–§10): global security intelligence — sanitized issue reporting, automated patch generation + validation, TUF-style signed global update pipeline, IP protection, anti-theft, intrusion detection, incident response, global threat intel. Distinct from personal Vyra Sentinel. | NOT STARTED |

The addendum is explicit that Sentinel Core "is distinct from the user's personal health and safety guardian, Vyra Sentinel" (§3). This audit keeps them distinct everywhere and recommends distinct identifiers in code and UI from day one (e.g. `vyra-sentinel` vs `vyra-sentinel-core`; Settings labels "Sentinel" vs "Sentinel Core"). If the two ever share a name in a UI string, a log line, or a service name, that is a defect — a user who disables "Sentinel" reporting must never accidentally disable their personal health guardian, and a compromised-device revocation must never be confused with a health-alert cancellation.

Related names from the same project, for completeness: **Vyra Link** is the linking layer (health/IoT devices → health app; research only, not built); **Vyra Health** is the health app itself (not built); **Vyra Home** is the smart-home app (not built); **VYRA SHIELD** is the Compatibility Directive's security subsystem (NOT STARTED — see §3.5, it overlaps Sentinel Core and must be designed together, not in parallel).

## Headline findings

1. **Vyra Voice is NOT STARTED, but the audio plumbing it needs is already in the image.** PipeWire 1.6.11 + WirePlumber 0.5.19 are installed and are the correct audio stack. A basic TTS fallback already exists incidentally (espeak-ng 1.52.0, flite 2.2, speech-dispatcher 0.12.1, Qt Speech 6.11.2) — present as accessibility/Qt dependencies, not wired into any assistant. There is **no speech recognition at all** (0 matches for whisper/vosk/DeepSpeech/Sphinx/Kaldi/faster-whisper), **no wake-word engine**, **no mic indicator or permission model beyond Plasma's generic audio applet**, and **no voice service, voice UI, or spoken-notification bridge**.
2. **Piper — the addendum's named TTS candidate — has a name collision in Fedora that will bite.** The Fedora package named `piper` (0.8-16.fc45) is libratbag's **gaming-mouse configurator**, not the Piper TTS engine. There is **no Piper TTS RPM in Fedora 45**. Piper TTS (MIT, actively maintained, piper-tts 1.6.0 on PyPI, Jul 2026) must come via PyPI, a vendored binary, a COPR, or a self-packaged RPM. The jarvis project README already tells Fedora users to `dnf install piper` — which would install the mouse app. Any Vyra Voice install doc that says "dnf install piper" is wrong on arrival.
3. **whisper.cpp — the named STT candidate — is the one engine that is a clean Fedora install.** `whisper-cpp-1.8.3-4.fc45` is in Fedora 45 stable, MIT, actively maintained (Tom Rix, AMD; changelog 2026-07-27; Rawhide 1.9.3-3). One caveat: the F45 build **disabled the OpenVINO backend** ("Disable openvino to work around a ftbfs", 2026-07-27), so the OpenVINO STT path is not available from the F45 RPM.
4. **Owner-only learning is NOT STARTED, and it cannot start before HIVE 2.0 Phase 2.** There is no Personal HIVE, no identity system, no memory store, no learning control of any kind. The addendum's learning controls (inspect / correct / disable / delete / export / backup / restore) are controls *on* the Personal HIVE foundation — they presuppose it. The only implemented privacy-boundary precedent in the project is the Sentinel E911 harness (`scripts/sentinel-e911-test.py`, 11/11 checks pass): a strict store shape, data minimization, a consent gate, and no coordinates ever written to disk. That is the pattern the memory store should follow; it is not a memory system itself.
5. **Vyra Sentinel Core is NOT STARTED, and the "global" half of it has no home at all.** The device side has Fedora's security defaults (SELinux enforcing, firewalld, immutable `/usr`, LUKS2 available, TPM2 tooling, Flatpak sandboxing, GnuPG) — but **zero** of the addendum's global machinery exists: no issue-reporting pipeline, no sanitizer/secret scanner, no patch-generation pipeline, no TUF update framework, no intrusion detection, no file-integrity monitoring, no threat-intel feed, no anti-theft, no incident-response automation. And the server side — the report intake, the correlation service, the signing keys, the update repository — is not a device feature at all: there is no VFM server, no repo, and no hosting decision. The addendum describes a global system; only the device half can be built from this repo.
6. **The update mechanism the addendum wants (TUF, 11 release stages, staged rollout, canary) does not exist in any form.** What exists is bootc image updates: one CI-built image pushed to GHCR, applied atomically with `bootc switch`/`bootc rollback`. There is no signed update manifest, no threshold signature, no delegated signing role, no key rotation or revocation process, no deployment ring, no canary, no compatibility gating, no update deferral setting, and no configured image-signature verification. The 11-stage pipeline is a design, not a delta on an existing pipeline.
7. **The three boundaries (Personal HIVE / Vyra Collective / Vyra Sentinel Core) have no enforcement today.** SELinux, firewalld, polkit, and Flatpak sandboxing are generic OS mechanisms — none of them understands these three domains. The enforcement points (HIVE 2.0's privacy gateway for A↔B, the addendum's sanitizer for A→C) do not exist. Until they do, the boundaries are policy statements, not system properties.
8. **The top blocker is not in this addendum at all: no install has ever completed.** The installer GUI has failed 4 times consistently under TCG (backend runs, WebUI window never appears). Every installed-system feature in this addendum — the Voice service, the learning store, the Sentinel Core agents, the update client — is untestable on an installed system until the installer works. Run 27 (2026-11-27) is boot-testing an installer timeout fix; its result decides whether this blocker moves.

---

## 1. Vyra Voice as it stands

### 1.1 What audio/speech exists in the image

Verified by grep of `artifacts/vyra-os-0.1.0-dev-packages.txt` (the 1,347-package image list, 0.1.0-dev image) and the Containerfile:

| Item | Version in image | State | Evidence |
|---|---|---|---|
| PipeWire | `pipewire-1.6.11-1.fc45` (+ `pipewire-alsa`, `pipewire-pulseaudio`, `pipewire-jack-audio-connection-kit`, `pipewire-plugin-libcamera`) | IMPLEMENTED (plumbing) | Deliberately installed in the Containerfile (lines 80–83). The correct audio stack for Vyra Voice: capture for STT, playback for TTS, per-application streams. |
| WirePlumber | `wireplumber-0.5.19-1.fc45` | IMPLEMENTED (plumbing) | Containerfile line 83. Session/policy manager for PipeWire. |
| ALSA | `alsa-lib-1.2.16.1-2.fc45` | IMPLEMENTED (plumbing) | Base audio library. |
| PulseAudio compat | `pulseaudio-libs-17.0-11.fc45`, `pulseaudio-libs-glib2`, `pulseaudio-qt-qt6` | IMPLEMENTED (plumbing) | Compatibility libraries only; there is no PulseAudio server (PipeWire provides the PulseAudio interface). |
| kpipewire | `kpipewire-6.8.3-1.fc45` | IMPLEMENTED (plumbing) | Plasma's PipeWire integration (screen/audio capture for the desktop). |
| espeak-ng | `espeak-ng-1.52.0-4.fc45` | PRESENT, incidental | Formant (robotic) TTS, 100+ languages. Present as a dependency (accessibility / speech-dispatcher backend), not installed for Vyra. Not wired into any assistant. |
| flite | `flite-2.2-14.fc45` | PRESENT, incidental | Small formant TTS (Festival Lite). Same status as espeak-ng — a dependency, not a Vyra component. |
| speech-dispatcher | `speech-dispatcher-0.12.1-9.fc45` (+ `speech-dispatcher-espeak-ng`, `speech-dispatcher-libs`, `python3-speechd-0.12.1`) | PRESENT, incidental | The standard Linux TTS dispatch daemon with an espeak-ng module. Installed, but no speech-dispatcher service is enabled and nothing in the OS speaks through it. |
| Qt Speech | `qt6-qtspeech-6.11.2-1.fc45` (+ `qt6-qtspeech-flite`, `qt6-qtspeech-speechd`) | PRESENT, incidental | A Qt app could speak today via `QTextToSpeech` using the flite or speech-dispatcher backend — with a robotic voice. Nothing does. |
| soxr | `soxr-0.1.3-22.fc45` | PRESENT (plumbing) | Audio resampling library (useful for the 16 kHz audio Whisper expects). |
| ffmpeg (binary) | **ABSENT** | NOT STARTED | Only `ffmpegthumbs-26.08.3-1.fc45` (a thumbnailer) is present. Whisper pipelines commonly use ffmpeg to convert audio; Vyra Voice must either add ffmpeg or capture/convert audio through PipeWire/GStreamer directly. Do not assume ffmpeg is available. |

### 1.2 What does not exist (Voice)

| Item (addendum §1) | State | Evidence / note |
|---|---|---|
| Text-to-speech engine for Vyra | NOT STARTED | espeak-ng/flite exist as dependencies but are not a Vyra voice. No neural TTS (Piper) is installed. |
| Speech-to-text engine | NOT STARTED | **0 matches** for `piper\|whisper\|vosk\|faster-whisper\|openwakeword\|porcupine\|coqui\|mycroft\|ovos` in the 1,347-package list (the `piper` hits elsewhere are the mouse app — see §1.3). No STT of any kind. |
| Wake-word activation | NOT STARTED | No wake-word engine in the image; no Fedora-packaged wake-word engine exists (see §1.3). |
| Push-to-talk activation | NOT STARTED | No service, no keybinding, no UI. |
| Voice interruption / cancellation | NOT STARTED | No voice loop exists to interrupt. (The Sentinel escalation flow has a voice *cancel* concept — "I'm OK" — but that is a design in a research doc, not a voice system.) |
| Mic-active indicator / recording status | NOT STARTED (Vyra-specific) | Plasma's volume applet shows active audio streams generically. There is no Vyra mic indicator, no recording-status UI, no per-voice-session permission display. Phase 2 must verify exactly what Plasma 6.8 shows during mic capture and whether it is sufficient for the addendum's "visible microphone-active indicator" (§1.4) — do not assume it is. |
| Mic permissions / retention controls | NOT STARTED | No Vyra voice permission model. The generic Flatpak/portal permission path exists in Fedora by default but was not audited in detail here. |
| Spoken notifications / error explanations / troubleshooting / security alerts / summaries / task reports | NOT STARTED | Plasma notifications exist; nothing speaks them. No notification-to-speech bridge. |
| Accessibility narration (Vyra) | NOT STARTED | Orca/screen-reader accessibility is a Fedora/Plasma default, not a Vyra feature. The addendum's narration is Vyra speaking as the assistant, which does not exist. |
| Voice personality / default voice identity | NOT STARTED | No voice model chosen, no voice identity defined. The addendum's personality list (§1.2: intelligent, confident, calm, professional, warm, helpful, respectful, direct) is a specification, not an implementation. |
| Speaking speed / volume / voice settings | NOT STARTED | No Settings page (see §1.5). |
| Proactive assistance (§1.5) + notification levels (Critical only / Important / Normal / Quiet / Fully silent) | NOT STARTED | No proactive-assistance service, no notification-level system for voice. The *examples* in §1.5 (update ready, storage low, battery low pausing distributed computing, overheating throttling) depend on HIVE 2.0 subsystems (update system, RAM Expansion, Collective eligibility) that are themselves NOT STARTED. |
| Settings → Vyra → Voice (§11) | NOT STARTED | Plasma System Settings exists; no Vyra page exists in it. See §5.3 — the addendum's five "Settings → Vyra → …" pages and HIVE 2.0's "Settings → Vyra HIVE → Distributed Intelligence" page must be designed as one coherent tree, not two parallel ones. |
| Cloud voice processing (optional, separately authorized) | NOT STARTED — correctly | Local is the default per the addendum (§1.3). Nothing to build for the default path; the optional cloud path must remain unbuilt until explicitly authorized. |

### 1.3 Candidate engines — re-verified 2026-11-27

The addendum names Piper, eSpeak NG, Whisper-compatible implementations, and whisper.cpp, and requires each project's maintenance status, dependencies, and license to be verified before integration. Verified for this audit (search results cited in §8; package availability checked against packages.fedoraproject.org):

| Engine | Role | License | Maintenance (checked 2026-11-27) | Fedora 45 availability | Verdict for Vyra Voice |
|---|---|---|---|---|---|
| **Piper** (rhasspy/piper) — neural TTS | Primary TTS | MIT | **Active.** `piper-tts` 1.6.0 on PyPI (Jul 23, 2026). ~11,337 GitHub stars (enclavetools, verified Nov 24, 2026). Used by Home Assistant's voice stack, Platypush, XBMind, and the KDE `jarvis` assistant project. | **NO Fedora 45 RPM.** The Fedora package named `piper` (0.8-16.fc45) is **libratbag's gaming-mouse configurator** — a name collision. `dnf install piper` installs the mouse app. Piper TTS must come via PyPI (`pip install piper-tts`), a vendored binary release, a COPR, or a self-packaged RPM. | **Primary TTS candidate, with a packaging decision owed.** PyPI install needs `numpy` (not in the image) and a Python environment decision; a vendored binary needs a verified-download policy; an RPM needs the C++ toolchain (absent from the image — no gcc/cmake/make). Voice models are separate ONNX downloads (Hugging Face, ~15–60 MB per voice) — not in Fedora repos; each voice's license/provenance must be verified individually, same as HIVE models. |
| **eSpeak NG** — formant TTS | Lightweight fallback | GPL-3.0-or-later | **Active.** Last commit Nov 8, 2026 (AssemblyAI 2026 roundup); last push 2026-08-03 / updated 2026-09-22 per secondary listings. ~6.9k stars. The default voice for NVDA (Windows) and Orca (Linux). | **In the image already: `espeak-ng-1.52.0-4.fc45`.** Fedora 45 RPM, stable. | **Fallback only, as the addendum intends.** 100+ languages, sub-megabyte footprint, but formant/robotic quality — the addendum says "avoid robotic-sounding responses where practical" (§1.2), so eSpeak NG cannot be the Vyra voice identity. It is the correct fallback when Piper is unavailable and the correct engine for accessibility debug lines. |
| **whisper.cpp** (ggml-org/whisper.cpp) — STT | Primary STT | MIT | **Active.** Fedora 45 stable `whisper-cpp-1.8.3-4.fc45`, maintained by Tom Rix (AMD); changelog 2026-07-27; Rawhide 1.9.3-3; upstream latest 1.9.6 (Nov 2026). | **Yes — Fedora 45 stable RPM** (`whisper-cpp-1.8.3-4.fc45`, packages.fedoraproject.org). | **Primary STT candidate — the cleanest install in the whole voice stack.** One caveat: the F45 build **disabled the OpenVINO backend** ("Disable openvino to work around a ftbfs", 2026-07-27), so the OpenVINO STT path is not available from the F45 RPM. Models are GGML `.bin` files from Hugging Face (ggerganov/whisper.cpp) — not in Fedora repos; tiny ~75 MB / base ~142 MB / small ~466 MB (sizes from the HIVE Phase 1 discovery, estimates). Needs a verified-download policy. |
| **faster-whisper** — STT (alternative) | STT alternative | MIT | Active on PyPI (CTranslate2-based). | **No Fedora RPM** (PyPI-only). Needs numpy + CTranslate2. | **Alternative only.** whisper.cpp is the RPM path; faster-whisper is the fallback if whisper.cpp's accuracy/latency proves insufficient, and it costs a PyPI dependency chain. Do not evaluate both in parallel — pick whisper.cpp first, measure, then decide. |
| **openWakeWord** (dscripka) — wake-word | Wake-word | Apache-2.0 | Active on GitHub/PyPI. | **No Fedora RPM** (PyPI/GitHub only). | **Only FOSS wake-word candidate found.** No Fedora-packaged wake-word engine exists, so wake-word activation is the least-packaged piece of the voice stack. Porcupine (Picovoice) is proprietary and free-for-personal-use only — **excluded** by the addendum's FOSS requirement. Wake-word needs a PyPI/vendored component or a different activation design (push-to-talk first, wake-word later). |
| **flite** — formant TTS | (not named in the addendum) | BSD-like | In the image already (`flite-2.2-14.fc45`), as a Qt Speech backend. | Fedora 45 RPM, installed. | Incidental only. Lower quality than eSpeak NG and no reason to prefer it. Not a candidate. |

**Dependencies the voice stack needs that are NOT in the image:** `numpy` (Piper via PyPI, faster-whisper), `ffmpeg` (common Whisper audio-conversion path), a C/C++ toolchain (any source-built component: Piper from source, whisper.cpp custom build, openWakeWord from source — no gcc, no cmake, no make, no ninja, no clang in the image; see HIVE Phase 1 discovery §5.4). **Dependencies already present:** PipeWire/WirePlumber (capture + playback), soxr (resampling to 16 kHz), SQLite/LMDB (if voice transcripts are ever stored — they must follow Personal HIVE retention rules, §1.4).

**Voice-model size (planning figures, NOT verified in this project):** one Piper voice (medium quality) is on the order of 15–60 MB; a Whisper tiny model is ~75 MB, base ~142 MB, small ~466 MB. A starter voice set (one Piper voice + Whisper base) is roughly 0.2 GB. That is small against the ISO budget — but it must still not be baked into Part 1 without the delivery-route decision (pack vs on-demand install; see HIVE Phase 1 discovery §4.4 and §6 of this audit). The live session has no persistent model store (RAM-backed tmpfs), so Vyra Voice in live mode is demonstration-only, same as HIVE.

**Cross-reference — Sentinel's spoken messages:** the personal Vyra Sentinel research already specifies Piper as the voice for its Stage 2/3 spoken emergency messages (`VYRA_SENTINEL_RESEARCH.md` §3.2, §4.2; `scripts/sentinel-e911-test.py` line 231), and the validation plan's Part 1 step 1.7 marks the voice path as "the least certain part of the modem procedure". Vyra Voice and Sentinel's spoken messages share the same TTS engine — Piper is a shared dependency, not two separate ones. If Piper is not integrated, Sentinel's spoken emergency message has no voice either. The `Holler` project (FreeSWITCH + faster-whisper + Piper + gammu, Apache 2.0) is cited in the Sentinel research as a reference architecture for exactly this telephony+voice stack — a reference, not a dependency.

---

## 2. Owner-only learning as it stands

### 2.1 What exists: nothing to learn with, nothing to learn from

| Item (addendum §2) | State | Evidence / note |
|---|---|---|
| Personal HIVE identity | NOT STARTED | HIVE 2.0 Phase 2 is the foundation. No identity system, no per-user HIVE, no device enrollment, no sync. |
| Local baseline AI (the thing that learns) | NOT STARTED | No inference runtime, no model, no assistant (HIVE Phase 1 discovery §5.1). There is no Vyra to do the learning. |
| Personal memory store | NOT STARTED | No memory system. SQLite (`sqlite-libs-3.54.1`) and LMDB (`lmdb-libs-0.9.34`) are present as plumbing — embedded stores a memory system *could* be built on — but no schema, no records, no versioning, no conflict resolution, no encryption-at-rest design for memory. |
| Learning controls (inspect / correct / disable / delete / revise / export / backup / restore) | NOT STARTED | No memory, so no controls on it. The Settings page (Settings → Vyra → Personal Learning, §11) does not exist. |
| Learning from conversations / approved memories / preferences / documents / projects / workflows / app context / feedback / corrections | NOT STARTED | None of the input categories exist as data sources. There are no personal conversations (no assistant), no approved-memory mechanism, no workflow store, no application-context API. |
| Cross-user personalization (the thing that must NOT be built) | NOT STARTED — correctly | There is no sync path of any kind, so there is no cross-user personalization path to close. The negative requirement must be preserved as a design constraint: when Personal HIVE sync (HIVE 2.0 Phase 2) and the privacy gateway (HIVE 2.0 Phase 5) are built, they must be built so that a personalization path *cannot* be added by accident — the gateway's prohibited-content list (HIVE 2.0 §8) is the enforcement point, and the addendum's §2.2 list (personal memory, conversations, behavioral patterns, voice recordings, preferences, documents, health information) must be in it verbatim. |

### 2.2 What the learning architecture needs from HIVE 2.0 Phase 2 (dependency, not duplication)

The addendum's learning rules are controls on the HIVE 2.0 Personal HIVE foundation. They do not duplicate it:

- **Identity + enrollment** (HIVE 2.0 Phase 2): the learning environment is per-identity. Without an identity, "owner-only" has no meaning.
- **Private memory with versioning + conflict resolution** (HIVE 2.0 §10): the learning controls (inspect, correct, delete, revise, export, backup, restore) are operations on a versioned memory store. Ordinary file sync is explicitly not a substitute (HIVE 2.0 §10).
- **Per-resource sharing permissions** (HIVE 2.0 §10): "owner-approved documents / projects" (§2.1) are approval-gated resources. The approval mechanism is part of the Personal HIVE design, not a separate learning feature.
- **Privacy gateway** (HIVE 2.0 Phase 5): the enforcement point that keeps personal learning data out of the Collective and out of Sentinel Core reporting. The addendum's §2.2 prohibition list must be a gateway rule, not a comment in a doc.
- **Local-first operation** (HIVE 2.0 §14): learning must work offline and with the Collective disabled — the addendum's acceptance tests (§12) require local operation to continue when disconnected. That is a property of the Personal HIVE foundation, inherited by learning.

### 2.3 The one implemented precedent to copy

The Sentinel E911 harness (`scripts/sentinel-e911-test.py`, Part 4 of `VYRA_SENTINEL_VALIDATION_PLAN.md`, 11/11 checks pass, 2026-11-27) is the only implemented example in the project of a private-data store done the way the addendum requires:

- A **strict store shape** (`e911-address.json` holds only street_address, unit, date_set, date_confirmed, registered_with — nothing else).
- **Data minimization** (a coordinate is used once, in memory, to derive an address, and is then gone; no coordinate is ever written to disk).
- A **consent gate** (a coordinate lookup without `--consent-online-lookup` is refused, exit code 1).
- An **explicit no-data case** (both messages say "no registered address on file" rather than inventing one).
- A **decline path that never blocks** the primary flow (declining the install-time permission never blocks installation).

The Personal HIVE memory store should follow the same pattern: a declared schema, minimization by construction, a consent gate on every sensitive input, and an explicit empty state. This is a pattern to copy, not a memory system — the harness stores one address, not a learning memory.

---

## 3. Vyra Sentinel Core as it stands

### 3.1 Personal Sentinel vs Sentinel Core — the distinction, enforced in this audit

| | **Vyra Sentinel** (personal) | **Vyra Sentinel Core** (global, this addendum) |
|---|---|---|
| **Purpose** | Get help for *this user* in a health emergency | Protect the *ecosystem*: integrity, reliability, security of Vyra OS |
| **Data** | Personal health signals, baselines, emergency contacts, E911 address | Sanitized technical issue reports, public vulnerability info, verified fixes |
| **Direction** | Local detection → user → emergency contact → emergency services | Device → (sanitized) → global intake → analysis → candidate fix → signed update → all devices |
| **Owner approval** | Escalation flow + contact-path priority approved 2026-11-27 00:18 EST | Not yet presented for approval (this audit is Phase 1) |
| **Research** | Complete (`VYRA_SENTINEL_RESEARCH.md`); validation plan complete, Part 4 harness 11/11 pass | This audit (Phase 1). No prior research doc. |
| **Implementation** | NOT STARTED (service itself); Parts 1–3 of validation blocked on hardware / Vyra Link / baseline data | NOT STARTED (every component) |
| **Must never** | Send personal health data to another user's node or to the global system | Receive personal application content (§3: "The global subsystem must not receive personal application content") |

The two share a word and a trust boundary, and nothing else. A sanitized Sentinel Core report must never contain a Sentinel health signal, and a Sentinel health escalation must never depend on Sentinel Core availability (addendum §9: "Emergency and health-critical functions must not depend on the availability of the collective network" — the same applies to the global security system).

### 3.2 What security controls exist today (Fedora/bootc defaults — not a Vyra subsystem)

Verified by grep of the 1,347-package image list and the Containerfile:

| Control | Version in image | State | Note for Sentinel Core |
|---|---|---|---|
| SELinux (targeted policy, enforcing) | `selinux-policy-45.24-1`, `selinux-policy-targeted-45.24-1`, `libselinux-3.11-5` | IMPLEMENTED (default) | The confinement baseline. The live session carries `enforcing=0` on the kernel line (a Titanoboa/live quirk); the installed system is enforcing. Sentinel Core's sandboxing must work *within* SELinux — never disable it to make a worker run. |
| firewalld | `firewalld-2.5.2-1.fc45` | IMPLEMENTED, enabled | Containerfile enables `firewalld.service`. The enforcement point for "never open an unauthenticated compute port to the public internet" (§11 of HIVE 2.0, §7 of the addendum). No Sentinel Core firewall policy exists. |
| Immutable `/usr` + bootc atomic updates + rollback | `bootc-1.17.1-1.fc45`, `ostree-2026.4-1.fc45`, `rpm-ostree-2026.3-2.fc45` | IMPLEMENTED (default) | The recovery mechanism Sentinel Core's incident response (§8.4 step 10, "restore from a verified trusted state") would use. No Vyra-specific rollback UI exists. See §4. |
| LUKS2 full-disk encryption | `cryptsetup-2.8.8-1.fc45` | AVAILABLE, not enabled by default | The Anaconda profile creates no encrypted partition by default; LUKS2 is a Phase 7 / install-time decision requiring explicit user confirmation (`docs/SECURITY_AND_DISK_POLICY.md`). Addendum §8.1 wants LUKS "where supported" — the installer decision is still open. |
| TPM2 + Clevis (TPM-backed key protection) | `tpm2-tools-5.8-1.fc45`, `tpm2-tss-4.2.2`, `clevis-24-1.fc45`, `clevis-pin-tpm2-0.5.5`, `clevis-luks`, `clevis-dracut`, `luksmeta-11-1` | AVAILABLE, not configured | The tooling for TPM-sealed LUKS is present; no TPM policy, no sealed key, and no measured-boot configuration exists. "Vyra Verified Boot" (Secure Boot + TPM2-sealed LUKS + measured boot) is a flagship *idea* in `docs/ISO_SPLIT_PACKS.md`, not code. |
| Secure Boot chain | `shim-x64-16.1-7`, `grub2-efi-x64-2.12-83`, `mokutil-0.7.2-7`, `fwupd-efi-1.9-4` | PRESENT, not configured/verified | Fedora-signed shim/grub via `efi_dir=fedora`; the ISO is EFI-only. Secure Boot itself is **not configured or verified** in this project (Compatibility Audit §9). The addendum's "secure boot where hardware supports it" (§8.1) is a configuration + verification task, not a package install. |
| Flatpak sandboxing | `flatpak-1.19.0^really1.18.4-1.fc45` (+ `flatpak-selinux`, `flatpak-session-helper`), `bubblewrap-0.13.1-1.fc45` | IMPLEMENTED (base) | The app-sandboxing mechanism. The Flathub remote is NOT configured in the image (known gap — catalogue apps not yet installable), so Flatpak is present but not yet a distribution channel. |
| polkit (privilege authorization) | `polkit-127-5.fc45`, `polkit-kde-6.8.3`, `polkit-qt6-1`, `polkit-pkla-compat` | IMPLEMENTED (default) | The authorization mechanism for privileged actions (e.g. applying an update, revoking a device). No Vyra policy rules exist. |
| GnuPG + GPGME | `gnupg2-2.4.9-18.fc45`, `gpgme-2.0.1`, `gpgmepp-2.0.0`, `fedora-gpg-keys-45-1` | IMPLEMENTED (default) | RPM package verification (Fedora keys). No Vyra signing keys exist. |
| Firmware updates | `fwupd-2.1.10-1.fc45` (+ `fwupd-plugin-modem-manager`, `fwupd-plugin-uefi-capsule-data`) | IMPLEMENTED (default) | A firmware-update path exists; it is not part of the Vyra update pipeline and is not covered by any TUF design. |
| ModemManager (GSM modem plumbing) | `ModemManager-1.24.2-5.fc45` | IMPLEMENTED (plumbing) | The modem stack for Sentinel's SMS/voice path. `gammu` (the tool the validation plan's Part 1 uses) is **NOT** in the image and must be installed for the modem test. |
| OpenSSH server | `openssh-server-10.6p1-1.fc45` (+ `openssh-clients`) | INSTALLED, not enabled | The Containerfile enables only NetworkManager, bluetooth, and firewalld. sshd is installed but not enabled per the Containerfile — Phase 2 must verify it stays disabled by default on an installed system (a listening sshd is part of the attack surface the intrusion-detection section must account for). |
| NetworkManager + BlueZ | `NetworkManager-1.58.1-3.fc45`, `bluez-5.88-1.fc45` | IMPLEMENTED, enabled | Connectivity + Bluetooth. No VPN tooling was found in the package list (no wireguard-tools, tailscale, or openvpn) — the HIVE worker protocol's encrypted transport cannot assume a VPN exists. |

### 3.3 What does not exist (Sentinel Core, §3–§10)

Every item below was checked against the 1,347-package list and the repo. **0 matches** for `auditd|aide|rkhunter|clamav|fapolicyd|usbguard|fail2ban|lynis|osquery|wazuh|suricata|snort|tripwire|samhain` and **0 matches** for `tuf|sigstore|cosign|notary|in-toto` (the single `tuf` substring hit was `kf6-knewstuff`, a false positive).

| Item (addendum) | State |
|---|---|
| Local technical issue log (§4) | NOT STARTED. systemd journal exists (generic logging), but there is no Vyra issue log, no severity classification, no local event store for Sentinel Core. |
| Sanitizer / secret scanner (§4: data minimization + automatic secret detection before a report leaves the device) | NOT STARTED. No scanner, no redaction list, no "safe to share" determination. The E911 harness's consent gate + minimization pattern (§2.3) is the closest precedent and is not a scanner. |
| Report workflow (§4.1, 12 steps) | NOT STARTED. No detection-to-submission pipeline, no issue identifiers, no correlation, no candidate-fix step. |
| Global intelligence learning rule + knowledge base (§5, §9) | NOT STARTED. No knowledge base, no report labelling (confidence / evidence / severity / affected versions / reproducibility / verification / remediation), no CVE feed ingestion, no Fedora/kernel/upstream advisory ingestion. |
| Automated patch-generation pipeline (§6, 14 steps) | NOT STARTED. No isolated reproduction environment, no root-cause analysis, no candidate-remediation generator, no static-analysis / dependency / unit / integration / regression / security test gate, no rollback test, no signed candidate build. |
| "Unsafe" security/safety classification (§6.1) | NOT STARTED. No classification taxonomy exists. The addendum's rule — flag ambiguous behaviour for review rather than letting an AI impose subjective moral judgments, and no global kill switch for legitimate software merely because an AI labels it immoral — is a policy decision that needs the owner's review process defined before any automated blocking ships. |
| TUF-style signed update pipeline (§7) | NOT STARTED. See §4. |
| IP protection (§8.1: encryption at rest, secure boot, TPM keys, filesystem permissions, sandboxing, credential storage, access-control auditing, file-integrity monitoring, exfiltration detection, secure backups) | PARTIAL (plumbing only). Encryption at rest (LUKS2 available, not default), secure boot (chain present, not configured), TPM keys (tooling present, not configured), filesystem permissions (defaults), sandboxing (Flatpak/bubblewrap present), credential storage (no Vyra credential store — KWallet exists as a KDE default, not audited here). **File-integrity monitoring, access-control auditing, suspicious file-access detection, and exfiltration detection: NOT STARTED** (no AIDE, no auditd, no FIM of any kind). |
| Anti-theft / account recovery (§8.2: device registration, owner auth, trusted enrollment, lost-device revocation, remote session invalidation, recovery keys, optional remote lock/wipe, encrypted backup restore) | NOT STARTED. No device registry, no revocation list, no remote-command channel, no recovery-key management. Remote lock/wipe must require explicit owner authorization and must never trigger on AI suspicion alone (§8.2) — that rule needs an authorization design, not just a feature. |
| Intrusion detection (§8.3: privilege escalation, startup changes, unauthorized services, unusual connections, protected-file access, modified security settings, suspicious executables, repeated auth failures, unexpected update sources, exfiltration) | NOT STARTED. No IDS of any kind (no auditd, no AIDE, no fail2ban, no OSSEC/Wazuh, no Suricata). The only detection that exists is what systemd/SELinux log by default into the journal — unmonitored, unclassified, unalerted. |
| Incident response (§8.4, 10 steps) | NOT STARTED. No evidence preservation, no process isolation on suspicion, no credential protection flow, no owner alerting for security events, no compromised-credential revocation, no trusted-state restore beyond bootc rollback. |
| Global threat intelligence (§9: CVE, Fedora/kernel/upstream advisories, vendor notices, internal findings, with verification state) | NOT STARTED. No feed ingestion, no validation of feed provenance, no vulnerability records. |
| Dashboard / Settings (§11: Voice, Personal Learning, Security & Privacy, Diagnostics, Updates) | NOT STARTED. No page exists for any of them. |

### 3.4 The Sentinel Core server side — no home, no decision

The addendum's global system has two halves: the device half (report, sanitize, submit, verify updates) and the global half (receive reports, correlate, analyze, generate and validate patches, sign releases, run the staged rollout, host the threat-intel knowledge base). **The global half has no home.** There is no VFM server, no repository, no hosting decision, and no funding/operations decision for it in the repo or in memory. The device half can be designed from this repo; the global half needs owner decisions (who hosts the intake, who holds the signing keys, who approves releases, who runs the canary ring) before any of §6–§7 can be implemented. This is the largest open item in the addendum after the installer blocker, and it is not a code task — it is an infrastructure + governance decision. Do not let a Phase 2 plan present the global pipeline as "built" when only the device-side client exists.

### 3.5 VYRA SHIELD overlap — design together, not in parallel

The Compatibility Directive's **VYRA SHIELD** (device permission controls, application-specific input permissions, restricted HID access, driver integrity checks, kernel module validation, executable isolation, security event logging, privilege separation, signed updates) is also **NOT STARTED** (`docs/BUILD_CHANGE_REGISTER.md`). SHIELD and Sentinel Core overlap substantially: sandboxing, permissions, event logging, signed updates, and executable isolation appear in both. Building them as two parallel security frameworks would create two permission systems, two event logs, and two update-signing stories. They must be designed as **one security architecture with two faces** (SHIELD = the device-local enforcement + UI; Sentinel Core = the global intelligence + update pipeline that consumes SHIELD's local signals). Flag for the parent: the SHIELD design and the Sentinel Core design should be merged at the architecture stage, before either is implemented.

---

## 4. Update distribution as it stands

### 4.1 What exists: bootc image updates (whole-image, atomic, rollback)

| Item | State | Evidence |
|---|---|---|
| bootc atomic updates | IMPLEMENTED | `bootc-1.17.1-1.fc45`, `ostree-2026.4-1.fc45`, `rpm-ostree-2026.3-2.fc45`. `bootc switch` to a new image, `bootc rollback` to the previous deployment. |
| CI-built image | IMPLEMENTED | GitHub Actions `build.yml` (3 jobs: container-build, qcow2-smoke, build-live-iso), branch `visual-assets-batch-01`; image pushed to `ghcr.io/danteleach/vyra-os:ci`. |
| RPM package verification | IMPLEMENTED (Fedora) | RPMs are GPG-signed by Fedora (`fedora-gpg-keys-45-1`, `rpm-sign-libs-6.1.0`, `gpgme-2.0.1`). This verifies Fedora's packages, not Vyra's image. |
| Rollback on failure | IMPLEMENTED (mechanism) | bootc rollback is inherent. No Vyra rollback UI, no automatic health-check-triggered rollback, no "confirm successful startup" step (addendum §7.2 step 8) beyond bootc's own boot counting. |
| Firmware updates | IMPLEMENTED (default) | fwupd 2.1.10 — separate from the OS update pipeline. |

### 4.2 What does not exist (addendum §7)

| Item | State | Note |
|---|---|---|
| TUF or equivalent update-security framework | NOT STARTED | No `python3-tuf`, no `python3-securesystemslib`, no `python3-cryptography` in the image (only `python3-requests-2.34.2`). PyPI has `tuf` 7.0.1 (Sep 2, 2026, Apache-2.0 & MIT, CNCF graduated); **no Fedora 45 RPM was found** in search (checked 2026-11-27 — needs a `dnf repoquery` confirmation in Phase 2, but the package list and the search both come back empty). TUF would be a PyPI install or a self-packaged RPM. |
| Signed update manifests / artifact hashes / version validation / expiration checks | NOT STARTED | The CI build produces an ISO + a CHECKSUM file (sha256 of the ISO) as a build artifact. That is a build artifact hash, not a signed update manifest — it is not signed, has no expiration, no version validation, and no role metadata. |
| Trusted root metadata / delegated signing roles / threshold signatures | NOT STARTED | No Vyra signing keys exist at all. The only keys in the system are Fedora's RPM keys. "Keep high-trust signing keys offline" (§7) presupposes keys that do not exist and a key ceremony that has never happened. |
| Key rotation / key revocation / repository compromise recovery | NOT STARTED | No process, no tooling, no test. |
| Rollback protection (preventing an old update silently replacing a newer trusted release) | NOT STARTED | bootc rollback goes *backwards* by design (to the previous deployment); that is recovery, not rollback protection. The addendum's rollback protection is the opposite direction — preventing a downgrade attack — and it does not exist. |
| Update provenance / release audit logs | NOT STARTED | CI run logs exist (GitHub Actions, browser-only, 403 via API) but are build logs, not a release audit log with provenance. |
| Container image signature verification | NOT STARTED | No sigstore/cosign/notary in the image (0 matches); no configured verification that the GHCR image is the one CI built. The update path today trusts the registry + TLS, not a signature. |
| Staged rollout (11 stages, §7.1) | NOT STARTED | There is no deployment ring of any kind. The only "rollout" is: CI builds one image → the owner downloads one ISO. No canary devices, no limited production deployment, no monitoring-and-verification stage, no staged halt. The 11 stages are a process design, not a delta. |
| Emergency release process (§7.1) | NOT STARTED | No expedited path with multiple authorized security approvals exists. The only fast path today is "push to the branch and wait ~15 minutes for CI" — which has no security approval step at all. |
| Device update behavior (§7.2: verify metadata/signatures/hashes, confirm compatibility, preserve user data, confirm startup, report sanitized results, roll back if necessary) | NOT STARTED (as a client) | bootc does the apply + rollback mechanics. The verify-before-install, compatibility-confirm, and sanitized-result-report steps do not exist as a client. "Do not allow an update to overwrite personal files or private HIVE data" (§7.2) is currently true by construction (bootc does not touch `/home`), not by a check. |
| Update deferral settings / automatic security updates / verified release history / rollback status UI (§11, Update settings) | NOT STARTED | No Settings page, no update client UI. |

### 4.3 The design question the audit will not answer

bootc updates replace the **whole image**; the addendum's patch pipeline produces **per-fix candidate remediations** with staged rollout. These are different update models, and the audit does not pick one:

- **Option A (TUF-secured bootc images):** the patch pipeline's output is a new derived image; TUF metadata signs the image digest; the device verifies TUF metadata, then `bootc switch`. The 11 stages still apply (the "patch" is an image), but per-fix granularity is lost — every fix ships as a full image.
- **Option B (TUF-secured packs):** the patch pipeline's output is a `.vyrapack` (the existing split design); TUF metadata signs the pack; the device verifies and applies the pack. Per-fix granularity is kept, but the pack infrastructure does not exist yet (packs repo empty, `vyra-pack` tool not built) and a pack is a derived-image rebuild, not a hot patch.
- **Option C (hybrid):** security fixes that need the whole image go via Option A; app-level fixes go via Option B or the Store.

Which option (or combination) is the right one is a **Phase 2 architecture decision**, not a Phase 1 finding. What Phase 1 establishes is that **none of the three exists** and that the decision must be made before the pipeline is built — building the patch generator before the distribution model is chosen would generate patches with nowhere to go.

---

## 5. The three-boundary trust model vs the current system

### 5.1 The boundaries as specified (addendum §10)

| Boundary | Domain | May contain | May never contain / may never go to |
|---|---|---|---|
| **A. Personal HIVE** | Only the owner + explicitly authorized personal devices | Conversations, approved memory, preferences, documents, projects, knowledge, app context, automations, device relationships, recommendations, health data, voice recordings, transcripts | Another Vyra user; the global distributed compute network; Sentinel Core (except sanitized technical reports with no personal content) |
| **B. Vyra Collective** | Eligible temporary compute tasks + approved non-personal platform knowledge | Approved non-personal task instructions, generic inference workloads, hardware capability descriptions, available capacity, non-personal performance measurements, public knowledge, verified compatibility info, aggregate improvements | Any personal content (the full HIVE 2.0 §2B prohibition list + addendum §2.2 list) |
| **C. Vyra Sentinel Core** | Sanitized issue reporting, verified security intelligence, candidate fixes, signed global updates | Sanitized technical reports, public vulnerability info, verified advisories, reproducible test results, approved fixes, signed manifests | Personal application content of any kind; encryption keys; personal files, photos, location, credentials |

### 5.2 What enforces the boundaries today: nothing that understands them

| Enforcement mechanism | Exists? | What it actually enforces |
|---|---|---|
| SELinux (targeted, enforcing) | Yes (default) | Process confinement by SELinux type. It does not know what a Personal HIVE is. A confined process can still read any file its type permits. |
| firewalld | Yes (enabled) | Network port policy. It does not know which domain a connection belongs to. |
| polkit | Yes (default) | Privilege authorization for actions. No Vyra policy rules exist. |
| Flatpak sandboxing (bubblewrap) | Yes (base) | Per-app filesystem/network/device permissions. No Vyra app exists to sandbox yet. |
| LUKS2 (disk encryption) | Available, not default | At-rest encryption for the whole disk. It does not separate domains on a running system. |
| Privacy gateway (HIVE 2.0 Phase 5) | **No** | The specified enforcement point for A↔B. Does not exist. |
| Sanitizer / secret scanner (addendum §4) | **No** | The specified enforcement point for A→C. Does not exist. |
| Device identity / mutual auth / revocation (HIVE 2.0 §11, addendum §10) | **No** | The specified enforcement for "a compromised device must not read another user's Personal HIVE / modify another device / publish unauthorized patches / change global policy / obtain signing keys / disable protections". None of it exists. |
| Audit logging for boundary crossings | **No** | systemd journal only (generic, unmonitored). No boundary-crossing audit log. |

**Bottom line:** today the three boundaries are policy statements in two directives. The system has no component that could violate them *or* enforce them, because the domains themselves do not exist yet. That is the correct state for Phase 1 — but it means the boundaries must be built as **enforcement**, not documented as **intentions**. A design that relies on each component "remembering" not to cross a boundary will fail the addendum's acceptance tests (§12: "Private recordings are not transmitted to unrelated devices", "Another user's memory never enters the owner's Personal HIVE", "A compromised node cannot modify another node"). The enforcement points (gateway, sanitizer, device identity, signed manifests) must be built before the data flows they guard are enabled — in that order.

### 5.3 Settings + dashboard: two trees that must become one

The addendum (§11) adds five Settings pages — Voice, Personal Learning, Security & Privacy, Diagnostics, Updates — under "Settings → Vyra → …". HIVE 2.0 (§7, §13) adds "Settings → Vyra HIVE → Distributed Intelligence" and a HIVE dashboard (Personal HIVE + Collective sections). **Neither tree exists.** Plasma System Settings exists; no Vyra page exists in it. When both are built, they must be one coherent tree (one "Vyra" section with HIVE, Voice, Learning, Security, Diagnostics, and Updates as siblings — or one HIVE section containing them), not two parallel settings hierarchies with overlapping names ("Security & Privacy" vs the HIVE dashboard's "Security status"; "Diagnostics" vs the HIVE dashboard's "Recent contribution history"). The IA decision is a Phase 2 design item; the audit's finding is that the two directives' settings lists overlap and must be reconciled before either is built.

---

## 6. Risks and blockers

### 6.1 Blockers (in order of severity)

| # | Blocker | What it blocks | Unblocked by |
|---|---|---|---|
| 1 | **No install has ever completed.** Installer GUI failed 4× consistently under TCG (backend runs, WebUI window never appears). | Every installed-system feature in this addendum: the Voice service, the learning store, Sentinel Core agents, the update client, the Settings pages. None can be tested on an installed system. | Run 27's installer timeout fix (boot test in progress 2026-11-27); if the fix fails, a real-hardware/KVM retest before calling it an image defect. |
| 2 | **No Personal HIVE foundation (HIVE 2.0 Phase 2).** No identity, no memory, no local AI. | Owner-only learning (§2) entirely; Vyra Voice's conversational side (Voice without Vyra is a TTS/STT demo, not an assistant); proactive assistance (§1.5), which needs HIVE subsystems to observe. | HIVE 2.0 Phase 2 implementation + validation. |
| 3 | **No global infrastructure or governance for Sentinel Core.** No report intake, no signing keys, no key ceremony, no release approver, no canary ring, no hosting decision. | The entire global half of Sentinel Core (§6–§7, §9): patch generation, signing, staged rollout, threat intel. The device half can be designed; the global half cannot be built from this repo alone. | Owner decisions: hosting, key holders, release approvers, canary device pool. |
| 4 | **No update distribution model chosen** (whole-image TUF vs pack TUF vs hybrid, §4.3). | The patch pipeline's output has nowhere to go. Building the generator before the distribution model is chosen generates patches with no delivery path. | Phase 2 architecture decision. |
| 5 | **No size-budget / delivery-route decision for voice + security components.** | Whether Piper/whisper.cpp/voice models ship in the core image, a `.vyrapack`, or on-demand install. The live ISO is ~3.02 GiB (run 27, accepted as Part 1 on 2026-11-27); voice models are small (~0.2 GB starter set) but the principle (nothing multi-hundred-MB baked into Part 1 without a decision) is the same as HIVE's. | Owner decision (same decision point as HIVE's delivery route; decide once). |
| 6 | **No target hardware measured.** HP Victus SKU still pending; no GPU/NPU verified on real hardware. | Voice latency/quality claims (Piper CPU speed, Whisper real-time factor, GPU/NPU acceleration for STT/TTS) and any "works on Victus" statement. | Owner supplies the SKU; Phase 2/validation tests on real hardware. |
| 7 | **No C++ toolchain in the image.** | Any source-built voice/security component (Piper from source, whisper.cpp custom build, openWakeWord, a TUF client from source). | Add gcc/cmake/make to the image (a deliberate image change, with size cost) or use RPM/PyPI/vendored binaries only. |
| 8 | **Piper name collision** (`dnf install piper` = gaming-mouse app). | Any install doc, script, or CI step that installs Piper by name. A concrete footgun, not a theoretical one — at least one project's README already gets it wrong. | Name the package explicitly in every doc/script (`piper-tts` via PyPI, or a vendored binary, or a self-packaged RPM under a distinct name). |

### 6.2 Risks (things that will go wrong if built in the wrong order)

- **Building the patch generator before the validator.** The addendum is explicit (§6): "AI-generated patches must never be trusted merely because the AI generated them." A generator without the 11-stage validation + signing pipeline is a machine that produces untrusted code with no gate. Build the validator and the signing path first, or at least in the same phase — never the generator alone.
- **Building the global pipeline before the sanitizer.** If report submission exists before secret scanning does, the first report that contains a credential or a personal file is a privacy incident, not a bug. The sanitizer (§4) must land before the submission path is enabled.
- **Building voice before the mic-permission model.** A voice assistant that can listen without a visible indicator, a retention policy, and a push-to-talk/wake-word gate is a surveillance device, not an assistant. The addendum's §1.4 controls must ship with the first voice build, not after it.
- **Building cross-user anything before device identity + revocation.** The addendum's §10 compromised-device rules are unenforceable without device identity, mutual auth, and a revocation list. HIVE 2.0 Phase 7 has the same rule ("only after security and privacy tests pass, introduce controlled cross-user participation"). The addendum inherits it: no global patch distribution, no cross-user compute, until the identity + signing + validation stack exists and passes its tests.
- **Confusing the two Sentinels in code or UI.** See the naming table at the top. A shared service name, a shared Settings toggle, or a shared log file between personal Sentinel and Sentinel Core is a defect with safety consequences (disabling one disables the other; revoking one revokes the other).
- **Treating the E911 / emergency-call path as testable in the normal way.** The Sentinel validation plan's safety rules govern all voice work too: **never place a live 911/112/999/000 call; never use a real emergency number in a test; never use the owner's real address in a test.** Voice testing of spoken emergency messages must use test numbers and public-landmark addresses only, exactly as Part 4 of the validation plan does.
- **Presenting software anti-theft as physical theft prevention.** The addendum says it (§8.2): "Do not represent software-based anti-theft features as guaranteed physical theft prevention." A remote lock/wipe is a deterrent and a recovery aid, not a guarantee.
- **The "unsafe" classification (§6.1) becoming a moral filter.** The addendum forbids a global kill switch for legitimate software "merely because an AI model labels something immoral" and requires authorized review for high-impact policy changes. The classification taxonomy and the review process must be defined and owner-approved before any automated blocking ships — otherwise the first false positive is a policy incident, not a bug.

---

## 7. Status table (addendum components)

Status labels: **NOT STARTED** (nothing exists), **DESIGN ONLY** (specified in a directive/research doc, no code), **IMPLEMENTED** (built, not yet tested), **VERIFIED** (built + tested with evidence). Nothing below is VERIFIED — no addendum component has been built or tested.

### 7.1 Vyra Voice (addendum §1, §11)

| Component | Status | Evidence |
|---|---|---|
| PipeWire + WirePlumber audio plumbing | IMPLEMENTED | `pipewire-1.6.11`, `wireplumber-0.5.19` in the image; Containerfile lines 80–83. |
| TTS fallback (espeak-ng / flite / speech-dispatcher / Qt Speech) | IMPLEMENTED (incidental) | `espeak-ng-1.52.0`, `flite-2.2`, `speech-dispatcher-0.12.1`, `qt6-qtspeech-6.11.2` in the image. Present as dependencies; not wired into any assistant. |
| Piper neural TTS | NOT STARTED | 0 matches in the image. No Fedora 45 RPM (name collision — see §1.3). PyPI `piper-tts` 1.6.0 active. |
| eSpeak NG as Vyra fallback | DESIGN ONLY | In the image; specified as the fallback in the addendum (§1.3). Not wired into Vyra. |
| whisper.cpp STT | NOT STARTED | 0 matches in the image. Fedora 45 stable RPM `whisper-cpp-1.8.3-4.fc45` verified available. |
| faster-whisper STT (alternative) | NOT STARTED | 0 matches in the image. PyPI-only; not evaluated. |
| Wake-word activation (openWakeWord) | NOT STARTED | 0 matches in the image. No Fedora RPM. |
| Push-to-talk activation | NOT STARTED | No service, keybinding, or UI. |
| Voice interruption / cancellation | NOT STARTED | No voice loop exists. |
| Mic indicator / recording status / permissions / retention | NOT STARTED | No Vyra-specific indicator or permission model. |
| Spoken notifications / errors / troubleshooting / alerts / summaries / task reports | NOT STARTED | No notification-to-speech bridge. |
| Voice personality / default voice identity | DESIGN ONLY | Personality specified in addendum §1.2. No voice model chosen. |
| Speaking speed / volume / voice settings | NOT STARTED | No Settings page. |
| Proactive assistance + notification levels | NOT STARTED | Depends on HIVE 2.0 subsystems that are also NOT STARTED. |
| Settings → Vyra → Voice | NOT STARTED | No page. |
| Cloud voice (optional, separately authorized) | NOT STARTED — correctly | Must remain unbuilt until explicitly authorized. |

### 7.2 Owner-only learning (addendum §2, §11)

| Component | Status | Evidence |
|---|---|---|
| Personal HIVE identity | NOT STARTED | HIVE 2.0 Phase 2 dependency. |
| Local baseline AI (the learner) | NOT STARTED | No runtime, no model, no assistant. |
| Personal memory store (versioned, conflict-aware) | NOT STARTED | SQLite/LMDB plumbing present; no schema, no store. |
| Learning controls (inspect / correct / disable / delete / revise / export / backup / restore) | NOT STARTED | No memory to control. |
| Learning input categories (conversations, approved memories, preferences, documents, projects, workflows, app context, feedback, corrections) | NOT STARTED | None of the input sources exist. |
| No-cross-user-personalization enforcement | DESIGN ONLY | Specified in addendum §2.2 + HIVE 2.0 §8 (privacy gateway). Gateway does not exist. |
| Settings → Vyra → Personal Learning | NOT STARTED | No page. |

### 7.3 Vyra Sentinel Core (addendum §3–§10, §11)

| Component | Status | Evidence |
|---|---|---|
| SELinux enforcing + firewalld + immutable `/usr` + bootc rollback (security baseline) | IMPLEMENTED | Fedora/bootc defaults in the image; see §3.2. |
| LUKS2 / TPM2 / Secure Boot chain (tooling) | IMPLEMENTED (tooling) / NOT CONFIGURED | `cryptsetup-2.8.8`, `tpm2-tools-5.8`, `clevis`, `shim-x64-16.1`, `mokutil` in the image. No LUKS default, no TPM policy, no Secure Boot verification. |
| Flatpak sandboxing + polkit + GnuPG | IMPLEMENTED (base) | `flatpak-1.19`, `bubblewrap-0.13`, `polkit-127`, `gnupg2-2.4.9` in the image. No Vyra policy rules. |
| Local technical issue log | NOT STARTED | systemd journal only (generic). |
| Sanitizer / secret scanner | NOT STARTED | No scanner. E911 harness is a pattern, not a scanner. |
| Report workflow (§4.1, 12 steps) | NOT STARTED | No pipeline. |
| Global intelligence learning rule + knowledge base (§5) | NOT STARTED | No knowledge base, no report labelling. |
| Patch-generation pipeline (§6, 14 steps) | NOT STARTED | No reproduction env, no generator, no test gates. |
| "Unsafe" classification (§6.1) | NOT STARTED | No taxonomy; review process undefined. |
| TUF-style signed update pipeline (§7) | NOT STARTED | No TUF, no keys, no manifests, no roles, no rotation/revocation. See §4. |
| 11-stage release process (§7.1) | NOT STARTED | No deployment ring, no canary, no staged halt. |
| Emergency release process (§7.1) | NOT STARTED | No expedited approval path. |
| Device update client (§7.2) | NOT STARTED | bootc mechanics exist; verify/compatibility/report steps do not. |
| IP protection (§8.1) | PARTIAL (plumbing) | Encryption/sandboxing/credential tooling present; FIM, access-control auditing, exfiltration detection NOT STARTED (no AIDE/auditd). |
| Anti-theft / account recovery (§8.2) | NOT STARTED | No registry, revocation, remote lock/wipe. |
| Intrusion detection (§8.3) | NOT STARTED | No IDS of any kind (0 matches for auditd/AIDE/fail2ban/OSSEC/Wazuh/Suricata). |
| Incident response (§8.4) | NOT STARTED | No automation; bootc rollback is the only restore. |
| Global threat intelligence (§9) | NOT STARTED | No feed ingestion, no validation, no records. |
| Sentinel Core server side (intake, correlation, signing, rollout, knowledge base) | NOT STARTED | No server, repo, or hosting decision. |
| VYRA SHIELD (overlapping subsystem) | NOT STARTED | `docs/BUILD_CHANGE_REGISTER.md` — must be designed together with Sentinel Core (§3.5). |
| Settings → Vyra → Security & Privacy / Diagnostics / Updates | NOT STARTED | No pages. |

### 7.4 The addendum's own deliverables (addendum §13, §17 of HIVE 2.0)

| Deliverable | Status |
|---|---|
| This Phase 1 audit | IMPLEMENTED |
| Updated architecture (HIVE 2.0 + addendum) | DESIGN ONLY (this audit + the HIVE 2.0 Phase 1 audit, running in parallel) |
| Voice subsystem | NOT STARTED |
| Personal learning controls | NOT STARTED |
| Global reporting pipeline | NOT STARTED |
| Security intelligence subsystem (Sentinel Core) | NOT STARTED |
| Signed update architecture (TUF) | NOT STARTED |
| Dashboard and settings (Voice / Learning / Security / Diagnostics / Updates) | NOT STARTED |
| Security test suite | NOT STARTED (personal Sentinel validation plan Parts 1–3 are procedures, not a Sentinel Core suite) |
| Recovery documentation | NOT STARTED (bootc rollback is the only documented recovery) |
| Build report / verified completion ledger | NOT STARTED |

---

## 8. Sources used for this audit

- `~/workspace/vyra-os/VYRA-HIVE-2-ADDENDUM-SOURCE.md` (the addendum, read in full — the authority).
- `~/workspace/vyra-os/VYRA-HIVE-2-Directive-SOURCE.md` (HIVE 2.0 — read in full; the foundation the addendum builds on).
- `Vyra-Foundation/docs/HIVE_PHASE1_DISCOVERY.md` (2026-11-26 — zero AI in the image; Fedora 45 RPM availability of llama.cpp/Ollama/OpenVINO; size tension; no toolchain; live-session limits).
- `Vyra-Foundation/docs/VYRA_SENTINEL_RESEARCH.md` (personal Sentinel — escalation flow, Piper as the spoken-message voice, GSM modem / phone relay / VoIP E911 paths, Holler reference architecture, predictive thresholds).
- `Vyra-Foundation/docs/VYRA_SENTINEL_VALIDATION_PLAN.md` (Parts 1–4; Part 4 E911 harness 11/11 pass, 2026-11-27; safety rules: never place a live emergency call, never use a real emergency number or the owner's real address in a test).
- `Vyra-Foundation/docs/VYRA_LINK_HEALTH_RESEARCH.md` (Vyra Link + Health App — BLE GATT, Gadgetbridge/openScale, BlueZ 5.88, no-API/no-signup constraint; the personal applications the addendum isolates).
- `Vyra-Foundation/docs/COMPATIBILITY_AUDIT.md` (bootc/rollback, Secure Boot unconfigured, SHIELD/RESTORE NOT STARTED, packs repo empty, size budget).
- `Vyra-Foundation/docs/BUILD_CHANGE_REGISTER.md` (rollback procedure, SHIELD/RESTORE NOT STARTED, pack mechanism NOT STARTED).
- `Vyra-Foundation/docs/VYRA_RAM_EXPANSION_DESIGN.md` (2026-11-27 — no swap in the image, zram-generator present without defaults, bootc storage rules, HIVE read-interface + pressure contract).
- `Vyra-Foundation/docs/VYRA_OS_FINAL_DEEP_DIVE.md` (mentions voice — Whisper STT, Piper TTS — as a future item; design only).
- `Vyra-Foundation/Containerfile` (deliberate installs: PipeWire/WirePlumber lines 80–83; enabled services NetworkManager/bluetooth/firewalld only, lines 108–110; `do not disable SELinux or firewall defaults`, line 107).
- `Vyra-Foundation/artifacts/vyra-os-0.1.0-dev-packages.txt` (1,347-package image list — grepped for piper/espeak/whisper/speech/pulseaudio/pipewire, selinux/firewalld/tpm/luks/auditd/aide/rkhunter/clamav/fapolicyd/usbguard/fail2ban, tuf/sigstore/cosign, gammu/modemmanager/bluez, python3-cryptography/securesystemslib/tuf/requests, fwupd/shim/mokutil).
- `Vyra-Foundation/scripts/sentinel-e911-test.py` (the implemented privacy-boundary precedent: strict store shape, consent gate, no coordinates).
- Web verification, 2026-11-27: packages.fedoraproject.org — `whisper-cpp` 1.8.3-4.fc45 in Fedora 45 stable; `piper` 0.8-16.fc45 is libratbag's gaming-mouse configurator (not Piper TTS); PyPI `piper-tts` 1.6.0 (Jul 23, 2026); PyPI `tuf` 7.0.1 (Sep 2, 2026); eSpeak NG GPL-3.0-or-later, active in 2026 (last commit Nov 8, 2026 per AssemblyAI's 2026 roundup; last push 2026-08-03 per whipscribe); Piper ~11,337 stars, MIT (enclavetools, verified Nov 24, 2026).
- Run records: run #27 live ISO (3,243,984,896 bytes, ~3.02 GiB, sha256-verified) and its boot test (in progress at audit time); installer GUI defect (4 consistent failures under TCG); version reset to pre-release 0.0.0 for run 28 (commit 922ca20d) — the reset does not change any finding in this audit (the audited image is 0.1.0-dev; the version string is not a component).

## 9. Notes and open items for the parent agent

- The HIVE 2.0 Phase 1 audit (`docs/HIVE_2_PHASE1_AUDIT.md`) is being written in parallel by a sibling subagent; it was not present when this audit was written. The two audits should be read together — this one covers Voice, owner-only learning, and Sentinel Core; that one covers the Personal HIVE / Collective foundation. If they disagree on a shared dependency (delivery route, size budget, settings IA), the disagreement is a real open item, not a typo.
- The `mdapi` service (apps.fedoraproject.org) was unreliable in the HIVE Phase 1 discovery; this audit used packages.fedoraproject.org and PyPI directly instead. If the parent re-checks a package, use those, or `dnf repoquery` on a Fedora 45 host.
- The Piper name collision deserves a line in every future install doc: **"Fedora's `piper` package is a mouse configurator. Piper TTS is `piper-tts` on PyPI."** The jarvis README's `dnf install piper` line is the proof that this mistake is already being made in the wild.
- The whisper.cpp F45 OpenVINO-backend disable ("Disable openvino to work around a ftbfs", 2026-07-27) is a small finding with a real consequence: if Vyra Voice ever wants OpenVINO-accelerated STT on Intel, it cannot use the F45 RPM as-is — it needs a rebuilt RPM or a different STT path. Worth one line in the Phase 2 plan.
- The openssh-server package is installed but not enabled (Containerfile enables only NetworkManager, bluetooth, firewalld). Phase 2 should verify it stays disabled on an installed system; an enabled sshd would be part of the attack surface the intrusion-detection work must cover.
- No models were downloaded and no inference or speech was run in this audit. Every model-size and performance figure is a planning estimate labelled as such, or a cited published size.
- The addendum's §6.1 "unsafe" classification and the "no global kill switch" rule are policy decisions, not engineering tasks. They need the owner's review-process decision before any automated blocking ships — otherwise the first false positive is a policy incident.
