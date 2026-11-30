# VYRA HIVE 2.0 — DEEP DIVE

**Date:** 2026-11-27
**Scope:** Research + documentation ONLY. No code was changed, nothing was pushed, no builds were triggered, no VM was run.
**Directives (the authority):** `~/workspace/vyra-os/VYRA-HIVE-2-Directive-SOURCE.md` (HIVE 2.0) and `~/workspace/vyra-os/VYRA-HIVE-2-ADDENDUM-SOURCE.md` (Vyra Voice + Owner-only Learning + Vyra Sentinel Core).
**Method:** Five parallel research threads (each with its own evidence report, all cited in §7), the two Phase 1 audits (`docs/HIVE_2_PHASE1_AUDIT.md`, `docs/HIVE_2_ADDENDUM_PHASE1_AUDIT.md`), the original HIVE Phase 1 discovery (`docs/HIVE_PHASE1_DISCOVERY.md`), the Sentinel / Link-Health / Compatibility / RAM Expansion research, and direct verification against the 1,347-package image list and the Fedora Bodhi API (2026-11-27).
**Status labels used throughout:** VERIFIED (evidence cited) · DESIGN ONLY (written, not built) · NOT STARTED · BLOCKED (owner decision/input) · UNVERIFIED (could not be confirmed — never presented as fact).

> **PARTIAL — CANCELLED MID-WRITE 2026-11-27 ~12:38 EST.** This dive was stopped by the owner to preserve usage (93% of the free weekly limit). Sections 1, 2, and 3.1–3.4 are written. MISSING: §3.5+ (Privacy gateway, Voice, Owner-only learning, Sentinel Core, Signed update pipeline, Settings + dashboard), §4 ordered implementation plan, §5 consolidated permissions list, §6 open blockers, §7 sources. The executive summary references §5/§6 — they do not exist in this file. Treat everything here as a partial draft, not a complete dive. The 10 corrections in §1 are evidenced and stand on their own; the rest of the plan still needs the missing sections (or the lean build list in `docs/HIVE_2_BUILD_LIST.md`, which is the working plan).

---

## 1. Executive summary

**What this dive found, in one page.**

Vyra HIVE 2.0 is a greenfield build on a solid foundation. There is no HIVE, no Vyra assistant, no Voice, no Sentinel Core, and no Collective in Vyra OS today — that was established by the original HIVE discovery (2026-11-26) and re-verified against the current image in both Phase 1 audits and in this dive (zero AI/ML packages in the 1,347-package list; no HIVE service, identity, sync, worker protocol, scheduler, privacy gateway, or dashboard anywhere in the repo). What exists is a bootable Fedora 45 bootc + KDE Plasma 6.8.3 base with the plumbing HIVE needs: systemd 262.1, NetworkManager, BlueZ, PipeWire, firewalld, SELinux enforcing, polkit, Podman, Flatpak, Btrfs+zstd, Python 3.15, SQLite, LMDB, upower, and an extendable hardware detector.

**The good news (verified):** the three AI runtimes the directive needs are all in Fedora 45 stable as official RPMs — `llama-cpp-b9840-1.fc45`, `ollama-0.24.0-3.fc45`, `openvino-2026.0.0-16.fc45` (Bodhi, re-verified 2026-11-27 by this dive). The STT engine is also a clean Fedora install — `whisper-cpp-1.8.3-4.fc45` (stable). No COPR, no third-party repo, and no source build is required for the engines themselves. A TTS fallback (eSpeak NG 1.52.0) and the full PipeWire audio stack are already in the image.

**The corrections — things the directives assume that are NOT viable as written.** These are the findings that change the plan, and each is evidenced in §3:

1. **TUF does not secure bootc image updates.** TUF secures file repositories; bootc images are OCI images verified by cosign/sigstore via `policy.json`. The correct architecture is cosign/sigstore for the OS image + TUF for a separate metadata layer (packs, manifests, release metadata). The 11-stage pipeline's canary/staged-rollout stages do not exist in bootc and must be built above it (tag promotion + a release-gate server). Automated patch generation is viable only as *candidate* generation with a mandatory human approval gate — never as an autonomous loop.
2. **Installer-time AI setup is not viable.** The Anaconda webui has no addon/spoke extension API (branding-only CSS/logos). Hardware-aware baseline-AI setup must be a **first-boot wizard app** — and it is premature regardless, because **no install has ever completed** (installer window never appeared in runs 11/23/24/25; run 27's boot test is in progress at the time of writing).
3. **GPU/NPU contribution cannot be bounded by systemd/cgroups.** No generic GPU cgroup controller exists (2022 RFC only). Only NVIDIA MPS v3/dmem provides kernel-enforced GPU memory limits (CUDA 13.4+, kernel ≥6.14, unverified on the Victus). GPU/NPU contribution must be allow-listed per verified mechanism, otherwise OFF — which is the directive's own fallback rule.
4. **The Fedora `llama-cpp` package may have no Vulkan backend.** Its file list shows `libggml-cpu` + `libggml-hip` only — no `libggml-vulkan.so`, despite a changelog entry claiming Vulkan support. If confirmed, the Victus (NVIDIA) gets **no GPU offload from the Fedora package** and runs CPU-only. This is the top verification item for Phase 2.
5. **Piper's home and license are disputed between the research passes.** Thread 2 reports the project moved to `OHF-Voice/piper1-gpl`, v1.8.0, **GPL-3.0**; the Addendum audit reports `rhasspy/piper`, MIT, `piper-tts` 1.6.0 on PyPI. Both agree on one thing: **there is no Piper TTS RPM in Fedora 45** (the Fedora `piper` package is a gaming-mouse configurator — a name collision; `dnf install piper` installs the mouse app). Piper must be vendored, PyPI-installed, COPR'd, or self-packaged, and its license must be verified directly before blessing.
6. **llama.cpp RPC is definitively unusable** (unauthenticated, unauthenticated RCE, CVSS 9.8, CVE-2026-34159) — the directive already forbids it; this dive confirms the ban is necessary, not cautious.
7. **Wake-word has only one open option, and it is thin.** Porcupine's free tier ended 2026-06-30 (enterprise-only, $6,000+/yr); Mycroft Precise is dead (last release 2019, Mycroft shut down 2023). openWakeWord is the only genuinely open engine — low maintenance, Python-only, pre-trained models CC BY-NC-SA (non-commercial), English-only, and no "Vyra" model exists (one must be trained).
8. **A cross-network Collective with no server does not exist.** mDNS is link-local only; WireGuard/mTLS provide no discovery; Tailscale's discovery *is* its hosted control plane. The owner must approve a directory/relay/coordinator server (VFM-run) or re-scope the Collective to LAN-only for v1. This is the single largest scope decision in the whole programme.
9. **"Unlimited mobile" and "home Wi-Fi" cannot be auto-detected.** NetworkManager's metered flag is often `unknown`/guessed. Eligibility must be user-designated (the user marks a network as home/unmetered), with the NM flag as a hint only. Default for unknown = metered, which means most new networks are ineligible until the user classifies them — a UX cost the owner must accept.
10. **The privacy gateway is a best-effort filter, not a guarantee.** Automated classification cannot guarantee separation (PII can be paraphrased, encoded, or embedded in prompts). The real control is architectural: default-local for anything touching Personal HIVE data, an allow-list of task types that may go cross-user, and a deny-list. Do not market the gateway as a proof.

**The recommended shape (for owner confirmation):** llama.cpp (Fedora RPM) as the primary runtime + Qwen3.5 as the default model family (Apache 2.0, ungated) in four tiers (T0 0.8B / T1 4B / T2 9B / T3 27B, all Q4_K_M); Piper (medium voice) + whisper.cpp (base/small) + Vosk small as streaming fallback + openWakeWord off by default + eSpeak NG retained as accessibility fallback, push-to-talk default; gRPC+mTLS or raw TLS+protobuf for the worker protocol (never llama.cpp RPC); Automerge as the Personal HIVE sync merge layer; cosign/sigstore for the image + TUF for the metadata layer; Betterleaks (offline) + a custom redactor for report sanitization; auditd + scoped AIDE + ostree fsck for on-device detection; OSV.dev + CISA KEV + NVD + Bodhi + GHSA for threat intel; a first-boot wizard (not installer-time) for hardware-aware AI setup; KCM/QML settings screens and a native Kirigami/QML dashboard, built only after their backends exist.

**The plan, in order:** Phase 1 (audit — done: the two audits + this deep dive) → Phase 2 Personal HIVE Foundation (local AI + identity + memory + first-boot wizard) → Phase 3 Collective Foundation (transport, auth, worker protocol, scheduler; same-user devices only) → Phase 4 Eligibility + Resource Protection → Phase 5 Privacy Gateway → Phase 6 Settings + Dashboard → Phase 7 Cross-User Collective (only after security/privacy tests pass) → Phase 8 Optimization + Expansion. Sentinel Core runs as a parallel track (device hardening → reporting → TUF metadata layer → patch pipeline) because its server side is independent of the Collective. No phase starts before the previous phase's acceptance tests pass, and no cross-user compute is enabled until its security, privacy, and resource-protection tests pass. The consolidated permissions list (§5) is what the owner is asked to approve all at once after this dive; implementation then proceeds one phase at a time.

**Top blockers (see §6):** (1) no install has ever completed — every installed-system feature is unproven until the installer works; (2) HP Victus exact SKU still pending — every GPU/NPU claim is unverified; (3) the directory/relay server decision (LAN-only vs cross-network Collective); (4) the trust anchor (per-owner CA vs single VFM root); (5) the delivery route (core image vs `.vyrapack` vs on-demand install) — models must not be baked into Part 1; (6) who holds the offline signing keys and who approves releases.

---

## 2. Current-state inventory (verified)

### 2.1 What exists today that each subsystem builds on

| Item | State | Evidence |
|---|---|---|
| Fedora 45 bootc base, kernel 7.3.4-300.fc45, Plasma 6.8.3, 1,347 packages | IMPLEMENTED | `Containerfile`; `artifacts/vyra-os-0.1.0-dev-packages.txt` (1,347 lines, re-counted in the HIVE 2.0 audit) |
| Live ISO (run 27): 3,243,985,267-byte zip (~3.02 GiB), ISO 3,243,984,896 bytes, sha256 `64bbe53e…`, bootable, volume `Vyra-OS-Live` | IMPLEMENTED | Run 27 record; ISO verified 2026-11-27 (zip size exact, `unzip -t` OK, ISO sha256 matches CHECKSUM) |
| Part 1 size: ~3.02 GB accepted (≤1.9 GB budget retired by owner decision 2026-11-27) | DECIDED | `docs/ISO_SPLIT_PACKS.md`; run 27 record |
| Version: pre-release 0.0.0 (run 27 ISO is still 0.1.0-dev; reset lands in run 28) | IMPLEMENTED | `VERSION` file; commits 922ca20d + 566b7271; `docs/VERSION_NAMING.md` |
| systemd 262.1, NetworkManager, BlueZ 5.88, firewalld, SELinux targeted 45.24 (enforcing), polkit + polkit-kde, upower, udisks2, tuned 2.28 | IMPLEMENTED | Package list; `Containerfile` enables NetworkManager, bluetooth, firewalld |
| PipeWire 1.6.11 + WirePlumber 0.5.19, kpipewire, soxr (resampling), ALSA | IMPLEMENTED | Package list; `Containerfile` lines 80–83 |
| Python 3.15, SQLite 3.54.1, LMDB 0.9.34 | IMPLEMENTED (libraries) | Package list — no numpy/scipy |
| Podman 6.2.0, Flatpak 1.19, bubblewrap 0.13.1, toolbox | IMPLEMENTED | Package list |
| Btrfs + zstd, btrfs-progs 7.1 | IMPLEMENTED | Package list |
| bootc atomic updates + rollback | IMPLEMENTED | Bootc base; `bootc rollback` exists |
| clevis 24 + clevis-luks + clevis-pin-tpm2, tpm2-tools 5.8, cryptsetup 2.8.8 (LUKS2), gnupg2, fedora-gpg-keys | IMPLEMENTED | Package list |
| fwupd 2.1.10 + UEFI capsule plugin | IMPLEMENTED | Package list (found by the Sentinel Core thread) |
| eSpeak NG 1.52.0 + speech-dispatcher 0.12.1 + qt6-qtspeech 6.11.2 (flite + speechd backends) + flite 2.2 | PRESENT, incidental | Package list — accessibility/Qt dependencies, not wired into any assistant |
| Avahi 0.9~rc2 + nss-mdns 0.15.1 | IMPLEMENTED | Package list — **but 0.9~rc2 is affected by CVE-2025-68468 (daemon crash; fixed in 0.9-rc3)** |
| protobuf3-c 1.5.2, zeromq 4.3.5 | PRESENT (libraries only) | Package list — no evidence they are used |
| openssh server 10.6p1 | PRESENT | Package list — not enabled as a service |
| `scripts/hardware-report.py` (CPU/RAM/GPU-PCI/disks, ENTRY/STANDARD/PERFORMANCE classes) | IMPLEMENTED (discovery only) | Repo file; shipped in-image at `/usr/share/vyra/hardware-report.py` |
| RAM Expansion design (status file `/var/lib/vyra/ram/status.json`, PSI, 1×/2×/3× multiplier, 2× default) | DESIGN ONLY | `docs/VYRA_RAM_EXPANSION_DESIGN.md` §8 — the interface HIVE's resource layer consumes; the engine itself is NOT STARTED |
| Personal Sentinel research + escalation flow (owner-approved 2026-11-27 00:18 EST) + E911 harness 11/11 passing | DESIGN + HARNESS | `docs/VYRA_SENTINEL_RESEARCH.md`, `docs/VYRA_SENTINEL_VALIDATION_PLAN.md`, `scripts/sentinel-e911-test.py` — GSM modem primary, phone relay secondary, VoIP E911 paid fallback; **never place a live 911 call in any test** |
| Vyra Link + Health App research (BLE GATT, Gadgetbridge, openScale; Garmin as the mainstream local path) | RESEARCH ONLY | `docs/VYRA_LINK_HEALTH_RESEARCH.md` — BlueZ 5.88 in image; no BLE GATT client lib, no device drivers, no health data store, no health app |
| E911 location rule (precise location only at install, only to derive the closest physical address, never stored as coordinates; all other location requests approximate only) | DECIDED (owner) | `docs/VYRA_SENTINEL_RESEARCH.md` §7; validation plan safety rules |
| CI pipeline (GitHub Actions, 3 jobs: container-build, qcow2-smoke, build-live-iso) | IMPLEMENTED | `.github/workflows/build.yml` |
| ISO split / `.vyrapack` design (2 repos; packs applied via podman build + `bootc switch`) | DESIGN ONLY | `docs/ISO_SPLIT_PACKS.md` — **the packs repo (`Danteleach/Vyra-os-packs`) is still empty (0 commits, verified via GitHub API in the HIVE 2.0 audit)**; no `vyra-pack` tool exists |
| VYRA STORE catalogue (120 apps, 10 categories × 12, 100 starred) | DATA ONLY | `vyra-branding/store/catalogue.json` — no AI/LLM app in the catalogue; the Store app itself is NOT STARTED; Flathub remote is NOT configured in the image |

### 2.2 What is NOT STARTED (nothing to build on — greenfield)

| Area | State |
|---|---|
| HIVE (any implementation) — runtime, model, service, identity, sync, worker protocol, coordinator, scheduler, privacy gateway, dashboard, local AI API | NOT STARTED (re-verified in both Phase 1 audits + this dive) |
| Vyra (the user-facing assistant) — any UI, chat, or voice interface | NOT STARTED |
| Vyra Voice — TTS engine for Vyra, STT engine, wake-word, push-to-talk, interruption, mic indicator/permissions, spoken notifications, proactive assistance | NOT STARTED (audio plumbing exists; no voice service) |
| Owner-only learning — Personal HIVE memory store, learning controls (inspect/correct/disable/delete/export/backup/restore) | NOT STARTED (presupposes Personal HIVE) |
| Vyra Sentinel Core — issue-reporting pipeline, sanitizer/secret scanner, patch-generation pipeline, TUF framework, intrusion detection, file-integrity monitoring, threat-intel feed, anti-theft, incident-response automation | NOT STARTED (device security defaults exist; no global machinery) |
| Signed update pipeline — cosign signing step, `policy.json` enforcement, TUF metadata layer, threshold signatures, staged rollout/canary, key rotation/revocation process | NOT STARTED (and cosign/`policy.json` state is UNVERIFIED — no signing step confirmed in the build record) |
| VYRA HIVE COLLECTIVE — transport, discovery beyond LAN mDNS, mutual auth, task protocol, scheduler, resource monitoring | NOT STARTED |
| Settings → Vyra HIVE / Vyra Voice / Personal Learning / Security & Privacy / Diagnostics / Updates | NOT STARTED (Plasma System Settings exists; no Vyra page exists in it) |
| HIVE Dashboard (Personal + Collective sections) | NOT STARTED |
| VYRA SHIELD / VYRA RESTORE / VYRA STORE app / VYRA ARENA / installer checklist app / VFM Link / VFM Flash | NOT STARTED (names/designs only) |
| Pack infrastructure (`vyra-os-packs` repo, `vyra-pack` tool) | NOT STARTED (repo empty) |
| No swap at all on an installed system (zram-generator present but `zram-generator-defaults` absent; no disk swap in the Anaconda profile) | VERIFIED (package evidence; runtime confirmation pending) — RAM Expansion must CREATE the swap configuration |
| No C/C++ toolchain in the image (no gcc, cmake, make, ninja, clang) | VERIFIED — any source-built component needs the toolchain added first |
| No `ffmpeg` binary (only `ffmpegthumbs`) | VERIFIED — Whisper audio pipelines must use PipeWire/GStreamer or add ffmpeg |
| No numpy/scipy, no vector/embedding library, no HTTP server framework beyond Python stdlib | VERIFIED |
| No auditd daemon (only `audit-libs`), no AIDE, no greenboot, no cosign/sigstore, no TUF, no secret scanner | VERIFIED ABSENT (Sentinel Core thread, package-list grep) |
| No WireGuard, Tailscale, syncthing, mosquitto, gRPC in the image | VERIFIED ABSENT |
| No NPU driver (firmware only: `intel-npu-firmware` in image; `intel-npu-driver-1.39.1-2.fc45` in Fedora testing) and no Level Zero runtime | VERIFIED — "hardware-aware model tiers" currently have no NPU tier to schedule onto |
| No thermal-management tooling (no thermald, no power-profiles-daemon) | VERIFIED ABSENT — Phase 4 thermal bounds have no tool to enforce them yet |
| No target hardware measured (HP Victus SKU pending; no physical GPU tested; only this VM + QEMU guests measured, both ENTRY class) | BLOCKED (owner to supply SKU) |

---

## 3. Per-subsystem deep dive

### 3.1 Personal HIVE — private intelligence

**Directive requirements (HIVE 2.0 §2A, §9, §10):** every user has an individual Personal HIVE identity containing personal conversations, user-approved memory, preferences, documents, files, projects, private knowledge, application context, automations, device relationships, and private recommendations. It may sync between the owner's explicitly authorized devices only; it must never automatically become available to another Vyra user or to the Collective. Personal applications (Health, Sentinel, Link, Home, communications, files, media, calendars, financial apps, AI memory, location/activity) remain inside Personal HIVE unless the owner authorizes a specific sharing action. Sync needs mutual authentication, encrypted sync, explicit pairing, revocation, recovery, per-resource permissions, versioned memory, conflict resolution, encrypted backup, local-network sync without cloud, and structured records + versioning (not plain file sync).

**Technologies evaluated (Thread 4, §5):**

| Technology | Verdict | Evidence |
|---|---|---|
| Automerge 3.5.0 (CRDT, Rust core + C bindings, full history) | **VIABLE** — best merge-layer fit for a native daemon | MIT; full history preserved; native (Rust) fits a system service |
| Yjs (CRDT) | VIABLE-WITH-CAVEATS | MIT; JS-first — wrong runtime shape for a native daemon |
| Loro (CRDT) | VIABLE-WITH-CAVEATS | MIT; Rust; youngest and fastest, but least mature |
| Syncthing 2.1.7 | **NOT-VIABLE as memory sync** (file sync, conflict *files*); VIABLE-WITH-CAVEATS for files only | Fedora 45 (verified); licence is a bundle, not MPL-only |
| CouchDB 3.5.3 / PouchDB | VIABLE-WITH-CAVEATS | Apache-2.0; document-level winner + app merge; heavy per-device (Erlang) |
| SQLite + operation log + vector clocks | VIABLE (fallback) | Reimplements merge + compaction from scratch |
| Plain file sync | NOT-VIABLE | The directive explicitly rejects it as a memory-sync system |

**The honest finding:** no off-the-shelf "versioned personal memory sync" exists. The sync system must still be built: CRDT merge layer + transport + pairing + ACLs + encrypted backup. Automerge is the recommended merge layer; Syncthing may carry *files* but never memory records.

**Recommended approach:** Personal HIVE identity + encrypted local store first (Phase 2, single device), with the store shaped after the Sentinel E911 harness precedent — a strict store shape, data minimization, a consent gate, and no coordinates/identifiers ever written to disk. Sync (Phase 2, desktop+laptop only) uses Automerge over the authenticated transport from §3.2, with explicit pairing and per-resource permissions. Phones/TVs/wearables are a later phase — per-class pairing UX is a design problem, not a solved protocol, and the per-device footprint on a TV/wearable is UNVERIFIED.

**Open questions:** sync conflict policy (CRDT auto-merge vs auto-merge + visible conflict record vs last-writer-wins with the loser preserved as a version; and deletions vs edits — delete-wins? edit-wins? tombstone + review?) — must be decided per record type; whether the memory store is per-user (`/home/<user>/.local/share/hive/memory/`, encrypted) vs system (`/var/lib/hive/`); recovery procedures (what happens when the owner loses all devices).

### 3.2 VYRA HIVE COLLECTIVE — distributed compute

**Directive requirements (HIVE 2.0 §2B, §4, §11, §12, §14):** a separate distributed computing domain coordinating eligible hardware. Node roles: Personal, Compute Contributor, Compute Coordinator, Specialist, Hybrid (a device may hold several). A 13-step distributed workflow (local receipt → local capability check → privacy gateway → scheduler → isolated temporary work units → execution → return → validation → assembly → release → audit log). Task decomposition where practical (parallel document processing on public/approved material, research subtasks, generic inference, image/video on non-personal authorized material, compilation/testing, simulations, embeddings for public knowledge, batch non-personal evaluation). Only distribute when it provides a meaningful benefit. Networked memory is NOT RAM — remote workers execute tasks; transfer only task inputs and results. Distributed inference across nodes is evaluated but is NOT a prerequisite for the first release. No experimental/insecure RPC as the cross-user protocol — a dedicated, authenticated, encrypted HIVE worker protocol. Security before execution: mutual auth, E2E encrypted transport, short-lived task authorization, per-task identity/permissions, sandboxed workers, strict segmentation, no remote shell, no arbitrary root commands, no filesystem access either way, signed updates, verified artifacts, quotas, rate limiting, replay protection, audit logging, revocation/key rotation. Public hotspots use authenticated encrypted outbound connections or a secure relay; never an unauthenticated compute port on the public internet. Offline/failure behaviour: network loss stops new remote assignments and cancels/recovers incomplete work safely; contributor crash reassigns recoverable work; coordinator failure continues local operation; compromised/revoked device is terminated and its credentials rejected.

**Technologies evaluated (Thread 4, §1–§3):**

| Technology | Verdict | Evidence |
|---|---|---|
| WireGuard (transport) | VIABLE-WITH-CAVEATS | In-kernel since Linux 5.6; Fedora 45 `wireguard-tools` 1.0.20260223-2.fc45; GPLv2; optional PSK. A tunnel only — no key distribution, discovery, NAT traversal, revocation, or per-task auth. Revocation = removing the `[Peer]` everywhere. |
| mTLS + private CA (OpenSSL / step-ca) | VIABLE-WITH-CAVEATS | Only option carrying per-device application identity usable for per-task authorisation. OpenSSL is system crypto; step-ca (Apache-2.0, v0.30.2) is the automation answer over raw OpenSSL, with short-lived certs (24–72 h) + CRL/OCSP. **A CA is a service with a root key, not a library** — per-owner CA vs single VFM root is an owner decision. step-ca Fedora availability: UNVERIFIED. |
| Tailscale (hosted) | VIABLE-WITH-CAVEATS | Client BSD-3-Clause open, control plane proprietary/hosted; NOT in Fedora repos (vendor repo/install script only); free tier 100 devices / 3 users per tailnet; coordination server sees metadata (device list/endpoints) but not traffic. Enrolment/discovery/revocation depend on it — conflicts with offline-first unless Headscale (BSD-3-Clause, self-hosted) replaces it, which makes VFM the operator. |
| Avahi / mDNS (discovery) | VIABLE-WITH-CAVEATS, LAN-only | Already in image, but unauthenticated by design (spoofing / first-answer-wins), link-local only, and the installed 0.9~rc2 is affected by **CVE-2025-68468** (daemon crash; fixed in 0.9-rc3). Treat every answer as an untrusted hint. |
| gRPC + mTLS (worker protocol) | VIABLE | Fedora 45: grpc 1.48.4-65.fc45, grpc-cpp, python3-grpcio, rust-tonic 0.14.5 — note 1.48 is old; API fit needs a Phase 3 spike. |
| Raw TLS + protobuf (worker protocol) | VIABLE | protobuf3-c already in image; lightest option; the team owns the framing. |
| ZeroMQ + CurveZMQ | VIABLE-WITH-CAVEATS | 4.3.5 in image, libsodium present, but plaintext/unauthenticated by default; CurveZMQ + ZAP allow-listing must be explicitly enabled — `allow_any` is a real footgun. |
| llama.cpp RPC | **NOT-VIABLE** | Upstream README: "fragile and insecure… All connections… are unauthenticated and unencrypted… Never run the RPC server on an open network." CVE-2026-34159 / GHSA-j8rj-fmpv-wcxw, CVSS 9.8, unauthenticated RCE via `deserialize_tensor()` buffer=0 bypass, fixed in b8492; SECURITY.md excludes RPC from scope ("Do not use the RPC backend"). |
| mosquitto / MQTT as worker protocol | NOT-VIABLE | Wrong shape; Fedora availability UNVERIFIED. |

**Recommended approach:** no winner is picked without the owner's trust-anchor decision (see §6 Q1–Q3). The honest shape is: **workers are outbound-only** (the worker initiates an outbound connection to the coordinator/relay; no inbound listener on a hotspot — this is forced by the directive's own two rules: "public hotspot is eligible" AND "never expose listening services on public networks"; a naive listen-and-accept implementation violates the second rule). Cross-network tasks go via a relay/coordinator; inbound listening is LAN-only, on the authenticated HIVE interface only. Protocol: gRPC+mTLS or raw TLS+protobuf (Phase 3 spike decides; both are viable, raw TLS+protobuf is lighter and uses what is already in the image). v1 task types are an explicit allow-list of decomposable, stateless tasks (embedding batch, document batch, compilation, generic inference with independent prompts). Single-model distributed inference is Phase 8 research, not v1.

**Open questions:** trust anchor (per-owner CA vs single VFM root vs WireGuard static keys); will VFM run a directory/relay/coordinator server (hosting/bandwidth budget, operator, availability target) or is the Collective LAN-only for v1; is a third-party control plane (hosted Tailscale) acceptable; scheduler scope (central coordinator vs per-requester); revocation propagation promise (eventually-consistent — "revoked device loses access on next contact with the directory/CA" — is that acceptable, or is instant revocation required, which is currently unbuildable); v1 cross-user task allow-list.

### 3.3 Baseline AI + model tiers

**Directive requirements (HIVE 2.0 §3):** every installation includes a functional baseline AI. The installer must detect CPU/RAM/GPU/NPU/storage, identify supported acceleration, select a compatible baseline model, install the appropriate runtime, configure resource-conscious defaults, verify local inference works, register the device as an independent HIVE node, and allow local AI use without enrolling in distributed computing. Evaluate llama.cpp, GGUF models, OpenVINO, hardware-specific GPU/NPU backends, optional model-management integrations. Evaluate each model's license, redistribution, commercial-use permissions, hardware requirements, and provenance. Do not automatically install every model. Model tiers for low-resource / standard / AI workstations / high-performance nodes. The baseline must work offline, with collective disabled, with other nodes unavailable, with no internet, and with no supported accelerator.

**Technologies evaluated (Thread 1; re-verified by this dive via Bodhi):**

| Technology | Verdict | Evidence |
|---|---|---|
| llama.cpp (Fedora package) | **VIABLE — primary runtime** | MIT; v1.0.0 (2026-11-13), v1.1.0 (2026-11-26); ~136k stars. Official Fedora 45 package `llama-cpp-b9840-1.fc45` (Bodhi stable, re-verified 2026-11-27), ships `llama-server`, `llama-cli`, `libggml-cpu` + `libggml-hip`. **Top verification item: the file list shows NO `libggml-vulkan.so`, no `libggml-cuda.so`, despite a changelog entry claiming Vulkan support. If Vulkan is truly absent, the Victus (NVIDIA) gets no GPU offload from the Fedora package — CPU-only.** CUDA can never come from Fedora (proprietary). |
| Ollama (Fedora package) | VIABLE-WITH-CAVEATS — model-management layer | MIT; official F45 package `ollama-0.24.0-3.fc45` (Bodhi stable) but **~4 months stale vs upstream 0.40.16**. Ships a systemd unit; subpackages `ollama-base` (CPU), `ollama-rocm`, `ollama-vulkan`. **Bootc hard problem: its default model store is `/usr/share/ollama/.ollama/models` — on read-only `/usr`. Fix is a systemd drop-in setting `OLLAMA_MODELS=/var/lib/ollama/models`; must be designed in, not the Fedora default.** Also set `OLLAMA_NO_CLOUD=1` (Ollama 0.30+ cloud features). Its MIT covers code only; each model carries its own licence (`ollama show --license`). |
| OpenVINO | VIABLE-WITH-CAVEATS — Intel-only secondary accelerator | Apache 2.0; F45 ships `openvino-2026.0.0-16.fc45` (Bodhi stable); `intel-npu-driver-1.39.1-2.fc45` + openvino 2026.4.1-2 in testing. Accelerates Intel CPU/iGPU/NPU only; AMD/NVIDIA get CPU at most. LLM use needs OpenVINO GenAI; its GGUF Reader is preview with limited topologies (SmolLM, Qwen2.5, Qwen3, Llama-3.1/3.2). Whether `openvino-genai` is packaged for F45 is UNVERIFIED (PyPI-only as far as found). |
| GGUF format | VIABLE | De-facto standard, v3, single self-contained memory-mappable file. |
| Generic "NPU backends" | **NOT-VIABLE as assumed** | No llama.cpp NPU backend for AMD Ryzen AI or Intel Core Ultra; only Snapdragon Hexagon (irrelevant) and an in-progress OpenVINO backend. Intel NPU only via OpenVINO. |

**Model licences (Thread 1 — the traps matter):** Qwen3/Qwen3.5 Apache 2.0 ungated (recommend **Qwen3.5**, not Qwen3 — current line, 0.8B–397B, vision-language, 262K context); Phi-4 MIT (official GGUF from Microsoft); Gemma 4 Apache 2.0 ungated **vs Gemma 3 custom gated Terms (version trap)**; Mistral 7B Apache 2.0 but other Mistral models are MNPL non-production **(family trap)**; Llama Community Licence — gated download, 700M MAU clause, "Built with Llama" UI attribution — poor default. Older Qwen2.5 sizes also vary (72B custom licence, 3B non-commercial). **Pre-baking weights into the ISO is a per-model licence question, not covered by any runtime's licence.**

**Proposed tiers (Thread 1; speeds are third-party measurements on other hardware — NOT Vyra hardware; must be re-benchmarked on the Victus):**

| Tier | Hardware | Model | File | Min RAM | Speed class |
|---|---|---|---|---|---|
| T0 Low-resource | ≤4 GB RAM, 2–4 cores | Qwen3.5-0.8B Q4_K_M | ~0.5 GB | 4 GB | ~15–27 tok/s on 4 cores (measured 27.2 tok/s) |
| T1 Standard (default) | 8 GB RAM, CPU-only | Qwen3.5-4B Q4_K_M | ~2.5 GB | 8 GB | 6–12 tok/s CPU (measured range) |
| T2 Workstation | 16–32 GB, 8–12 GB VRAM | Qwen3.5-9B Q4_K_M | ~5.6 GB | 16 GB | 30–60 tok/s GPU (measured 37 tok/s on L4); 2–5 tok/s CPU fallback |
| T3 High-performance | 32–64 GB+, 24 GB+ VRAM | Qwen3.5-27B Q4_K_M | ~17–20 GB | 32 GB | ~20 tok/s GPU-class (indicative only) |

Rule: ~0.61 GB per billion parameters at Q4_K_M. Q4_K_M sizes (measured file listings): 0.8B ~0.5 GB; 2B ~1.2 GB; 4B 2.5 GB; 8B 5.0 GB; 9B ~5.6 GB; 14B 9.0 GB; 27B ~17 GB; 32B ~19.8 GB; 70B ~43 GB.

**ISO math (the binding constraint):** the current live ISO is ~3.02 GiB. Shipping the smallest model (0.8B) adds ~0.5–1.3 GB; a 4B model roughly doubles the ISO. Auto-installing everything is impossible (one-per-family set ≈ 80 GB; Qwen3.5-397B alone is 209 GB). Models must not be baked into Part 1. The delivery route (core image vs `.vyrapack` vs on-demand install after first boot vs verified external media) is an owner decision — and it interacts with the offline-install acceptance test: shipping T0 in the ISO vs downloading T1 on first boot changes both the ISO size and whether an offline install can have a working Vyra.

**What must NOT be auto-installed:** all models; ≥14B models on standard hardware (16 GB RAM needed, swap-thrash risk — and swap does not make an incompatible model practical: a 7B Q4 model on an 8 GB ENTRY machine thrashes on disk swap because inference touches its weights constantly); GPU-dependent models on CPU-only hardware; all quantisations of one model (one Q4_K_M only); gated models (Llama, Gemma 3) via unattended install; any model whose licence hasn't been cleared for redistribution; the ROCm stack on non-AMD hardware (one report: Fedora Ollama pulls 27 packages incl. 2.4 GB ROCm — attribution ambiguous, needs verification).

**Recommended approach:** llama.cpp (Fedora RPM) as the primary runtime, Qwen3.5 as the default model family, T1 (4B) as the default tier with T0 as the low-resource fallback. Ollama only as an optional model-management layer (not the default runtime) — and only with the `OLLAMA_MODELS` relocation and `OLLAMA_NO_CLOUD=1` designed in. OpenVINO only on Intel hardware. First decision needed in Phase 2: confirm the RPM contents/sizes with `dnf repoquery` (especially the Vulkan backend question) and validate CPU inference on ENTRY hardware first (the only hardware actually available), then GPU paths once the Victus SKU is known.

**Open questions:** bless Qwen3.5 as default? Ship a model in the ISO or download on first boot? Storage budget for models? Ollama vs plain llama.cpp + Vyra model manager? Accept Fedora's ~4-month runtime lag or carry upstream binaries? Minimum hardware floor (T0 needs 4 GB RAM)? Legal sign-off before pre-baking weights?

### 3.4 Eligibility + resource protection

**Directive requirements (HIVE 2.0 §5, §6):** eligibility EXACT — power (plugged in OR battery strictly >70%; exactly 70% does NOT qualify unless plugged in; if the battery falls to ≤70% on battery power: stop accepting new tasks, gracefully suspend/cancel active tasks, release resources, notify the scheduler) AND network (home Wi-Fi / public hotspot / unlimited mobile / designated unmetered; metered rejected by default; unknown/metered: no contribution, no large model/dataset downloads, no large task payloads; public hotspots need authenticated encrypted outbound connections, no listening compute services) AND user opt-in AND system healthy AND resource headroom. Combined rule: `POWER_ELIGIBLE AND NETWORK_ELIGIBLE AND USER_OPTED_IN AND SYSTEM_HEALTHY AND RESOURCE_HEADROOM_AVAILABLE`; if any becomes false, immediate safe withdrawal. Resource protection — main user always wins: dynamic resource manager monitoring CPU, RAM, memory pressure, GPU, GPU memory, NPU, disk, network, battery, thermal, foreground activity, responsiveness. CPU via systemd/cgroups v2 (CPUWeight, CPUQuota, I/OWeight); RAM only genuinely available, safely reservable, with a configurable memory reserve and conservative defaults; memory contributed to a remote task is temporary and must never become permanent shared memory, expand another device's local memory, be written into another user's storage, persist after completion, or interfere with local memory management. GPU/NPU: spare capacity only, never monopolize a foreground accelerator; if safe scheduling cannot be guaranteed, do not contribute it. Storage: temporary scratch only, per-task quotas, automatic cleanup, no unrestricted filesystem access, no permanent personal-data caching, no model/dataset downloads without authorization. Thermal/responsiveness: pause/throttle on thermal limits, inadequate cooling, unresponsiveness, rising memory pressure, eligibility failure, or a high-priority owner workload.

**Technologies evaluated (Thread 4, §6; RAM Expansion design §8):**

| Control | Verdict | Evidence |
|---|---|---|
| systemd 262 CPU/RAM/IO controls (CPUWeight, CPUQuota, MemoryHigh, MemoryMax, IOWeight, PSI `/proc/pressure/*`, per-cgroup `*.pressure`, DynamicUser, PrivateTmp, ProtectSystem=strict, ProtectHome, NoNewPrivileges, SystemCallFilter) | **VIABLE** | Verified in systemd docs for systemd 262. Caveats: `MemoryPressure` is a PSI *signal*, not a unit setting; SCHED_IDLE can starve a worker (use dynamic suspend, not static idle); logind IdleHint is DE-dependent and Plasma 6.7's rule is UNVERIFIED. |
| RAM Expansion status interface (`/var/lib/vyra/ram/status.json` — RAM, ZRAM/swap, PSI `some`/`full` avg10/avg60, swap activity, disk health) | DESIGN ONLY (the interface HIVE consumes) | `docs/VYRA_RAM_EXPANSION_DESIGN.md` §8. HIVE reads PSI; it never manages swap. The hard rule both share: **swap does not make an incompatible model practical** — model selection uses `effective_headroom` and the hardware class, not the swap total. |
| thermald | VIABLE-WITH-CAVEATS | Fedora package 2.5.12, but Intel-focused and throttles the CPU, not a worker. No thermal tooling is in the image today. |
| GPU/NPU bounding via systemd/cgroups | **NOT-VIABLE** | No generic GPU cgroup controller exists (2022 RFC only); only NVIDIA MPS v3/dmem (CUDA 13.4+, kernel ≥6.14) provides kernel-enforced GPU memory limits, and it does not partition memory bandwidth. dmem enablement + Victus driver version UNVERIFIED. |
| NetworkManager metered flag for eligibility | NOT-VIABLE as the sole signal | The flag is often `unknown`/guessed (`connection.metered: unknown`, guessed `u 4` = GUESS_NO). "Unlimited mobile" cannot be auto-detected from APN/SIM. |

**Recommended approach:** eligibility is a hard-gate chain (power + network + opt-in + health + headroom), evaluated by a resource manager service that consumes the RAM Expansion status file (PSI + MemAvailable) and upower/NetworkManager state. CPU/RAM/IO bounding uses systemd unit properties on the worker service (slice with CPUWeight/CPUQuota/MemoryMax/IOWeight + sandboxing properties). GPU/NPU contribution is **OFF by default on all hardware** until a per-vendor enforcement mechanism is verified, with NVIDIA+MPS v3 as the first candidate — or a cooperative (non-enforced) GPU mode with a warning, if the owner explicitly accepts that. Network eligibility is **user-designated**: the user marks a network as home/unmetered (the system remembers SSID/BSSID); NetworkManager's flag is a hint only. Default for unknown = metered.

**Open questions:** resource defaults per RAM class (proposed tiers for owner approval, to be validated in Phase 4: 4 GB — worker OFF by default? or CPU-only, ≤512 MB, ≤25% CPU?; 8 GB — ≤1 GB, ≤50% CPU?; 16 GB+ — ≤2–4 GB, ≤50–75% CPU?); GPU/NPU allow-list vs deny-by-default; "unlimited mobile"/"home Wi-Fi" user-assertion UX (a per-network "this is my home / unmetered" prompt on first connect); whether low-RAM devices contribute at all.
