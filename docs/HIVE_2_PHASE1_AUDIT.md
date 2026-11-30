# VYRA HIVE 2.0 — Phase 1 Audit: Existing System Audit

**Status:** RESEARCH + DOCUMENTATION ONLY — no code, Containerfile, config, or build was modified; nothing was pushed; no VM was run.
**Date:** 2026-11-27
**Auditor:** Coby (subagent), for the VYRA HIVE 2.0 directive
**Directive (authority):** `~/workspace/vyra-os/VYRA-HIVE-2-Directive-SOURCE.md` — Phase 1, "Existing System Audit": inspect the current Vyra OS implementation and document bootc architecture, existing HIVE implementation, model runtimes, AI storage, system services, networking, resource management, existing security controls, existing settings interface. Do not overwrite working components.
**Baseline audited:** Vyra OS pre-release, run 27 live ISO (`vyra-os-0.1.0-dev`, GitHub run 46034191126, head `54ca0cd6`, SUCCEEDED 2026-11-27 ~11:50 EST). Repo HEAD at audit time is `922ca20d` (run-28 reset: pre-release version now **0.0.0**, single-source `VERSION` file; see `docs/VERSION_NAMING.md`). Branch: `visual-assets-batch-01`. The run 27 ISO is still 0.1.0-dev; the 0.0.0 reset lands in run 28, which is blocked on the owner pasting the updated `build.yml` via the GitHub web UI.
**Related audit:** the HIVE 2.0 Addendum (VYRA VOICE, owner-only learning, Vyra Sentinel Core) is audited separately in `docs/HIVE_2_ADDENDUM_PHASE1_AUDIT.md` and is out of scope here except where it touches the same components.

## How to read this audit

- **VERIFIED IN THIS AUDIT** — checked directly in a file, a package list, or a live package source during this audit (2026-11-27). Cited with file path + line number or package name.
- **ESTABLISHED BY EARLIER WORK** — taken from a cited earlier doc that verified it; not re-tested in this audit.
- **DESIGN ONLY** — written in a design/research doc; nothing built, nothing in the image.
- **UNVERIFIED** — claimed by a doc or assumed from defaults, with no test evidence; flagged as such.
- Nothing in this audit is marked VERIFIED without test or file evidence. The status table in §12 is the single source of truth for component status.

## 0. Headline verdict

**There is no HIVE in Vyra OS today.** No AI runtime, no model, no HIVE service, no HIVE identity, no sync, no worker protocol, no scheduler, no privacy gateway, no dashboard. That is not a failure — Phase 1 of the original HIVE directive (2026-11-26) already established it, and this audit re-verifies it against the current image: every AI/ML package grep returns zero, the Containerfile enables no HIVE service, and a repo-wide search for "hive" returns only documentation, build logs, and the rootfs tar (see §2).

What **does** exist is a solid foundation to build on: a bootable Fedora 45 bootc / KDE Plasma image (1,347 packages) with systemd 262.1, NetworkManager, BlueZ 5.88, PipeWire, firewalld, SELinux, polkit, Podman, Flatpak, Btrfs, Python 3.15, SQLite, LMDB, and upower. The three Fedora 45 AI runtimes the directive needs are all available as stable RPMs (llama.cpp, Ollama, OpenVINO — re-verified via Bodhi in this audit, §3), and the RAM Expansion design already specifies the status interface (`/var/lib/vyra/ram/status.json`) that HIVE 2.0's resource layer would consume.

What does **not** exist, and what Phases 2–8 must create from scratch: everything HIVE-specific. The biggest honest blockers are (a) the installer has **never completed an install** (4 consistent failures in runs 23–25; the webui-timeout root cause is fixed in the run-27 build but unverified in a boot test), so every installed-system feature — persistent Personal HIVE identity, on-disk model storage, per-device sync — is unproven on real installed hardware; (b) the NPU is firmware-only (no driver, no Level Zero runtime in the image), so "hardware-aware model tiers" currently have no NPU tier to schedule onto; (c) there is no thermal-management tooling (no thermald, no power-profiles-daemon) for the Phase 4 thermal bounds; and (d) there is no signed-update / mutual-auth / audit-logging infrastructure for the Collective's trust model (§11).

---

## 1. Bootc architecture as it stands

### 1.1 Image and build

| Item | State | Evidence |
|---|---|---|
| Base | Fedora 45 bootc, pinned by digest | `Vyra-Foundation/Containerfile` line 10 (comment: `quay.io/fedora/fedora-bootc:45`), line 22: `FROM quay.io/fedora/fedora-bootc:45@sha256:30c120e9b7ad3d7c94ae9ead413025f316775adf94f8d5fb3f9a62f808f0763a`; line 32 label: `org.opencontainers.image.description="Vyra bootc-based Linux foundation"`. Quay pin re-verified 2026-11-27 (manifest list `sha256:28d69968…`, amd64 child `sha256:30c120e9…`); Quay GCs unreferenced digests within ~a day, so re-verify at every build. |
| Image identity | `localhost/vyra-os:0.1.0-dev` (run 27); version now 0.0.0 at HEAD for run 28 | `docs/VERSION_NAMING.md`; HEAD `922ca20d`. |
| Kernel / desktop | Fedora 45, kernel 7.3.4-300.fc45, plasma-desktop 6.8.3 | ESTABLISHED BY EARLIER WORK — `docs/HIVE_PHASE1_DISCOVERY.md` §1, `docs/COMPATIBILITY_AUDIT.md`. |
| Package count | 1,347 | VERIFIED IN THIS AUDIT — `artifacts/vyra-os-0.1.0-dev-packages.txt` is 1,347 lines. |
| Build route | GitHub Actions, workflow "Vyra Foundation Build" (`.github/workflows/build.yml`, 3 jobs); live ISO via Titanoboa (anaconda-iso deprecated) | ESTABLISHED BY EARLIER WORK — `docs/ISO_SPLIT_PACKS.md`, `docs/VYRA_OS_FINAL_DEEP_DIVE.md`. |
| Size | Live ISO ~3.02 GiB (run 27: 3,243,985,267 bytes); Part 1 budget ≤1.9 GB retired by owner decision 2026-11-27 10:08 EST — ~3.02 GB accepted | ESTABLISHED BY EARLIER WORK — run 27 record; `docs/ISO_SPLIT_PACKS.md`. |
| Split design | 2 GitHub repos (vyra-os core, vyra-os-packs); packs are `.vyrapack` tarballs applied via podman build of a derived image + `bootc switch` (NOT dnf/file-drop — /usr is read-only); rollback included | DESIGN ONLY — `docs/ISO_SPLIT_PACKS.md`. **The packs repo (`Danteleach/Vyra-os-packs`) is still empty** (size 0, verified via GitHub API in this audit). No `.vyrapack` tooling exists yet. |

### 1.2 Deployment model (bootc / ostree)

Vyra OS is an image-based (bootc) system. The deployment properties that matter for HIVE 2.0:

- **`/usr` is read-only.** Nothing may be installed into the running system by dnf or by file-drop. New software arrives only as a new container image (or a derived image via `bootc switch`). Consequence for HIVE 2.0: models, runtimes, and HIVE services must be delivered as image layers or as `.vyrapack` derived images — never as a runtime download into `/usr`. This is a hard architectural constraint, not a preference.
- **`/etc` and `/var` persist across deployments.** systemd drop-ins are Vyra-owned `/etc` files (three-way merged across bootc updates — `Containerfile` line 302 comment). User data lives under `/var/home`; service state under `/var/lib`. Consequence: Personal HIVE identity, memory, model cache, and the RAM Expansion status file all belong under `/var` (see §4), and HIVE systemd units/drop-ins belong under `/etc`.
- **Rollback exists** (`bootc rollback` to the previous deployment). Consequence: a bad HIVE update must be rollback-safe — HIVE state in `/var` must be forward/backward compatible, or versioned, so a rollback does not strand the system with unreadable state. No such versioning exists today (nothing to version yet).
- **Updates are staged image switches**, not in-place package updates. Consequence: the directive's §11 "staged updates" and the addendum's TUF-style signed global update pipeline have no implementation yet (§8).
- **The live ISO is a live session.** Writes in a live boot go to a RAM overlay and are lost on reboot. Consequence: nothing HIVE does in a live session can be assumed persistent; Personal HIVE identity and memory must be created on the *installed* system, not in live mode.

### 1.3 What survives a deployment — and what is unverified

| Survives | Does not survive |
|---|---|
| `/etc` (incl. systemd drop-ins, firewalld config, NetworkManager profiles) | `/usr` changes (read-only by design) |
| `/var` (incl. `/var/home`, `/var/lib`, `/var/swap`) | Live-session writes (RAM overlay, lost on reboot) |
| User data in home | Anything stored only in a container layer that is replaced |

**UNVERIFIED — the installer blocker.** All of the above is standard Fedora bootc behaviour. It has **never been demonstrated on Vyra OS**, because the installer has never completed an install: runs 23, 24, and 25 all failed to produce an installer window (4th consistent failure; backend runs, no webui process), and the run-27 build carries the timeout fix (webui-desktop 60 s → 600 s, `webui_web_engine = firefox`) that is **not yet boot-tested**. Until an install completes and a reboot into the installed system is observed, every claim about installed-system persistence — including Personal HIVE identity surviving an update — is an assumption resting on bootc defaults, not on Vyra evidence. Phase 2 must not assume installed-system behaviour until the installer is proven (see §11).

---

## 2. Existing HIVE implementation

**Plain answer: none exists.** There is no HIVE implementation in Vyra OS — no AI runtime, no model, no HIVE service, no HIVE identity, no sync, no worker protocol, no coordinator, no scheduler, no privacy gateway, no dashboard, no local AI API.

### 2.1 Evidence (verified in this audit)

1. **Package list — zero AI/ML packages.** Grep of `artifacts/vyra-os-0.1.0-dev-packages.txt` (1,347 packages) for `llama`, `ollama`, `gguf`, `openvino`, `onnx`, `pytorch`, `tensorflow`, `whisper` returns **zero matches**. The single "AI" hit in the original discovery was `liblastlog2` — a false positive (a login-accounting library, not AI). No model files, no inference engine, no tokenizer, no embedding library is in the image.
2. **Containerfile — no HIVE service.** The Containerfile (344 lines) enables the standard Fedora/KDE service set (`Containerfile` lines 69–99: NetworkManager, bluetooth, firewalld, sddm, sshd, avahi-daemon, libvirtd, cups, ModemManager, …). No `vyra-hive`, `vyra-ai`, `vyra-worker`, `vyra-sync`, `vyra-identity`, `vyra-scheduler`, or `vyra-gateway` unit exists or is enabled. No HIVE package is installed.
3. **Repo-wide search — docs only.** `grep -rli "hive"` across the repo (excluding `.git`/`.vfs`) returns only: `docs/` files (`HIVE_PHASE1_DISCOVERY.md`, `VYRA_LINK_HEALTH_RESEARCH.md`, `VYRA_SENTINEL_RESEARCH.md`, `VYRA_RAM_EXPANSION_DESIGN.md`, `VYRA_OS_FINAL_DEEP_DIVE.md`, `COMPATIBILITY_AUDIT.md`, `ISO_SPLIT_PACKS.md`, `PHASE_1_REPORT_2026-11-24.md`, `PHASE_2_REPORT_2026-11-24.md`, `KRUNNER_INVESTIGATION.md`), build logs under `artifacts/`, and the rootfs tar. The two `build.yml` hits are false positives ("archived", line 54; "Archive", line 250). **No source code, no service unit, no config file, no script implements any HIVE function.**
4. **Installer — no HIVE step.** `grep -i "hive|llama|ollama|model"` over `installer/Containerfile.live`, `iso_files/configure_iso.sh`, and `iso_files/vyra.conf` returns nothing. The installer has no hardware-detection step, no model-selection step, and no HIVE opt-in step — the directive's §3 installer requirements (§3: "installer offers recommended model based on hardware detection") have no implementation hook yet.

### 2.2 What the original Phase 1 discovery already established (2026-11-26)

`docs/HIVE_PHASE1_DISCOVERY.md` found the same result — zero AI in the image — and established the plumbing HIVE would build on: systemd, NetworkManager, BlueZ, Podman, Btrfs+zstd, SELinux enforcing, Python 3.15, SQLite + LMDB. This audit confirms that finding is **still true** at the run-27 baseline: nothing AI-related was added between the discovery and run 27 (the run-26/27 changes were the four defect fixes — installer timeout, plasmashell drop-in, KRunner timeout, Plymouth theme — plus the version reset; none touches AI).

### 2.3 Naming — three distinct things (owner, 2026-11-26 23:52 EST)

Do not conflate these; the directive and the research docs keep them separate:

| Name | Meaning |
|---|---|
| **Vyra HIVE** | "The mind behind the system" — the local intelligence infrastructure (Personal HIVE + Collective). |
| **Vyra** | The user-facing AI model that interacts with the user via text and/or audio. |
| **Vyra Sentinel** | "The working hands" — the personal health guardian (see `docs/VYRA_SENTINEL_RESEARCH.md`). Distinct from **Vyra Sentinel Core** (global security intelligence), which belongs to the HIVE 2.0 Addendum, not this directive. |
| **Vyra Link** | The connecting layer — links devices and feeds data to the health app (see `docs/VYRA_LINK_HEALTH_RESEARCH.md`). |

None of the four exists as running software today. All four are design/research only.

---

## 3. Model runtimes available in Fedora 45

Re-verified in this audit via the Bodhi updates API (`https://bodhi.fedoraproject.org/updates/?packages=<pkg>&releases=F45`), 2026-11-27. The Koji API check was attempted and returned an HTML error page, so Bodhi is the cited source; Koji was not usable.

| Runtime | Fedora 45 status (Bodhi, 2026-11-27) | In the Vyra image? | Notes |
|---|---|---|---|
| **llama.cpp** (`llama-cpp`) | **Stable** — `llama-cpp-b9840-1.fc45`, submitted 2026-07-03 | NO | Same version as the 2026-11-26 discovery. GGUF CPU inference. Subpackage contents and installed size UNVERIFIED. |
| **Ollama** (`ollama`) | **Stable** — `ollama-0.24.0-3.fc45`, submitted 2026-07-12 | NO | Same version as the discovery. Server-style local model API. Subpackage contents and installed size UNVERIFIED. |
| **OpenVINO** (`openvino`) | **Stable** — `openvino-2026.0.0-16.fc45`, type bugfix, submitted 2026-09-17 | NO | Same version as the discovery. NPU/GPU/CPU inference. Subpackage contents and installed size UNVERIFIED. |
| **OpenVINO 2026.4.1** (`openvino-2026.4.1-2.fc45` + `intel-npu-driver-1.39.1-2.fc45`) | **Testing** — submitted 2026-11-24 | NO | **New since the discovery.** A newer OpenVINO with the Intel NPU driver is in updates-testing. Do NOT depend on it until it reaches stable; do not pin a testing package into the image. |

### 3.1 What this does and does not establish

- **Established:** all three candidate runtimes exist as stable Fedora 45 RPMs and can be added to the Containerfile in a future build. The directive's §2 runtime candidates (llama.cpp / GGUF, OpenVINO) are real, installable options; Ollama is a third stable option.
- **NOT established:** subpackage contents (which binaries, libraries, and model-server components each RPM actually ships), installed sizes (the size budget matters — Part 1 is ~3.02 GB and the directive requires models NOT to be baked into Part 1), hardware acceleration behaviour on the target hardware (no NPU driver in the image today, §7.3), or which runtime performs best on the entry-level secondary device. **No model is promised until tested** — the directive's §2 hardware-aware tiers (entry / mid / flagship) cannot be validated until the HP Victus SKU is supplied by the owner and the entry-level secondary device is identified (both still pending; see §11).
- **Model delivery is undecided.** The directive's §2/§5 question — models via `.vyrapack` vs on-demand install vs external media — is open. The size-budget half is decided (models must not be baked into Part 1); the delivery route is not. The packs repo is empty (§1.1), so no `.vyrapack` tooling exists to carry models yet.
- **No model has been selected.** The directive names no specific model, size, or quantisation. Any model choice is Phase 2 work, gated on hardware detection (which does not exist yet — `scripts/hardware-report.py` detects no NPU, VRAM, or instruction sets; see §7.3).

---

## 4. AI storage — where models and data would live

No AI storage exists today (there is nothing to store). This section records where it *would* live under the bootc architecture, and the constraints Phase 2 must respect.

### 4.1 Candidate locations

| Location | Persists across bootc deployments? | Persists across rollback? | Suitable for |
|---|---|---|---|
| `/var/home/<user>/.local/share/vyra/` (user home) | Yes (`/var` persists) | Yes | Personal HIVE memory, per-user model cache, owner-only learning data. Home is the natural place for per-owner data — the directive's privacy model ("Personal HIVE learns only from its owner") maps to per-user home storage. |
| `/var/lib/vyra/` (system state) | Yes | Yes | Shared HIVE state: RAM Expansion status (`/var/lib/vyra/ram/status.json` — already specified by the RAM design, §7.2), worker/scheduler state, Collective node identity (if device-level). |
| `/var/cache/vyra/models/` (model cache) | Yes, but cache semantics | Yes | Downloaded models (on-demand route). Must be evictable under disk pressure and must not be mistaken for system data. |
| `/usr` (the image) | N/A — read-only | N/A | **NOT suitable.** Models must not be baked into Part 1 (directive §2, size budget). A small *baseline* runtime (llama.cpp binary, OpenVINO libs) may live in the image as packages; model weights must not. |
| Live session (RAM overlay) | **No — lost on reboot** | N/A | Nothing persistent. A live-booted Personal HIVE would start empty every boot; do not design live-mode flows that assume stored identity or memory. |

### 4.2 Constraints Phase 2 must design for

1. **Live-session volatility.** Any HIVE feature demoed or tested in live mode cannot rely on persisted state. The installer blocker (§1.3) means installed-system storage behaviour is itself unproven — Phase 2's first storage test should be on an installed system, not a live boot.
2. **Disk-pressure interaction with RAM Expansion.** RAM Expansion (see §7.2) uses disk space for swap (Btrfs swap file) and competes with model storage for the same disk. The status file (`/var/lib/vyra/ram/status.json`) is the interface HIVE reads to know disk health and headroom — but the file does not exist yet (design only). Model download must check that interface (or its equivalent) before writing gigabytes to disk.
3. **Rollback compatibility.** Because `/var` survives a rollback but `/usr` reverts, a HIVE state format written by a newer image must be readable (or safely ignorable) by the older image after rollback. No versioning scheme exists yet; Phase 2 must define one for Personal HIVE memory and model metadata.
4. **Encryption at rest is not implemented.** The Link research proposes an encrypted SQLite store with a user key for health data; no equivalent exists for HIVE data. Whether Personal HIVE memory is encrypted at rest, and with what key management, is a Phase 2 design decision — it cannot be assumed from the current system (see §8).
5. **No quota or accounting exists** for user data growth. A model cache with no eviction policy will eventually fill the disk on a small entry-level device. Phase 2 must define cache limits tied to the hardware tier.

---

## 5. System services — what exists today, and what HIVE 2.0 would add

### 5.1 What exists (verified in this audit)

| Service / component | Version | Evidence |
|---|---|---|
| systemd (PID 1, service manager, cgroups) | 262.1 | `artifacts/vyra-os-0.1.0-dev-packages.txt`: `systemd-262.1-1.fc45.x86_64`, `systemd-libs`, `systemd-pam`, `systemd-resolved`, `systemd-shared`. |
| NetworkManager | 1.58.1 | ESTABLISHED BY EARLIER WORK — `docs/HIVE_PHASE1_DISCOVERY.md` §7; package list has 7 `NetworkManager*` entries. Enabled in Containerfile. |
| BlueZ (Bluetooth) | 5.88 | ESTABLISHED BY EARLIER WORK — discovery §7; Link research §7 (Containerfile lines 69–74, 99: `bluez`, `NetworkManager-bluetooth`, `bluetooth.service` enabled). Package list has 2 `bluez*` entries. |
| PipeWire (audio) | 1.6.11 | ESTABLISHED BY EARLIER WORK — discovery §7. Package list has 7 `pipewire*` entries. (Relevant to VYRA VOICE in the addendum, not to this directive's Phase 1.) |
| firewalld | 2.5.2 | ESTABLISHED BY EARLIER WORK — discovery §7. Package list has 2 `firewalld*` entries. Enabled in Containerfile. |
| SELinux (enforcing) | policy present | ESTABLISHED BY EARLIER WORK — discovery §7 ("SELinux enforcing"); package list has 2 `selinux-policy*` entries. See §8 for the caveat. |
| polkit (privilege control) | 127 | ESTABLISHED BY EARLIER WORK — discovery §7. Package list has 5 `polkit*` entries. |
| Podman (containers) | 6.2.0 | ESTABLISHED BY EARLIER WORK — discovery §7. Package list has 2 `podman*` entries. (Podman is the `.vyrapack` apply mechanism per `docs/ISO_SPLIT_PACKS.md`.) |
| Flatpak (+ Flathub remote NOT configured) | 1.19.0 | ESTABLISHED BY EARLIER WORK — discovery §7; Compatibility Audit. Package list has 3 `flatpak*` entries. |
| bubblewrap (sandboxing primitive) | present | Package list has 1 `bubblewrap` entry. Available; unused by any Vyra service today. |
| Avahi (mDNS) | present | Package list has 3 `avahi*` entries; `avahi-daemon` enabled in Containerfile. (Useful for Collective discovery — see §6.) |
| udisks2 / nvme-cli / btrfs-progs | present | Package list: `udisks2` 1, `nvme-cli` 1, `btrfs-progs` 7.1 (established by discovery). Disk-health plumbing exists; no Vyra service consumes it yet. |
| SQLite / LMDB | present | Package list: `sqlite` 1, `lmdb` 1. Local-store primitives exist; no HIVE store uses them yet. |
| Python | 3.15 | ESTABLISHED BY EARLIER WORK — discovery §7. Package list has 45 `python3-*` entries. The natural implementation language for HIVE services (the Link research proposes Python + bleak; the Sentinel validation harness is Python). No `bleak` in the image today. |
| upower (power/battery reporting) | 1.91.5 | VERIFIED IN THIS AUDIT — `upower-1.91.5-1.fc45.x86_64`. Relevant to the Collective eligibility rule (battery >70% / plugged in) — the *reporting* exists; the *eligibility decision* does not. |
| ModemManager / sshd / libvirtd / cups | present, enabled | Containerfile lines 69–99. ModemManager is relevant to the Sentinel GSM path; sshd is a remote-access surface to note in the security review (§8). |

**Enabled at boot** (Containerfile lines 69–99): NetworkManager, bluetooth, firewalld, sddm, sshd, avahi-daemon, libvirtd, cups, ModemManager, and the standard KDE/plasma services. **No Vyra service of any kind is enabled** — there is no `vyra-*` unit in the image.

### 5.2 What HIVE 2.0 would add (all NOT STARTED)

The directive's Phases 2–7 name services that do not exist in any form:

| HIVE 2.0 service (directive) | Purpose | Status |
|---|---|---|
| Personal HIVE identity service | Per-owner identity; the trust anchor for "learns only from its owner" and for sync between the owner's authorised devices | NOT STARTED — no identity scheme, no key material, no device registry |
| Personal HIVE local AI service | Runs the baseline model on-device (llama.cpp / OpenVINO); localhost-only API | NOT STARTED — no runtime installed (§3), no model (§3), no API |
| Sync service | Syncs Personal HIVE state only between the owner's authorised devices | NOT STARTED — no protocol, no transport, no conflict resolution |
| Collective worker service | Executes donated compute tasks under resource limits | NOT STARTED |
| Collective coordinator / scheduler | Assigns tasks, tracks eligibility, enforces limits | NOT STARTED |
| Privacy gateway | The boundary between Personal HIVE and the Collective; guarantees personal data never leaves Personal HIVE | NOT STARTED — this is the single most safety-critical new component; it has no design yet beyond the directive's boundary statement |
| Dashboard / settings service | Settings → Vyra HIVE → Distributed Intelligence screen + status | NOT STARTED — see §9 |
| Vyra Link service | BLE GATT health-device linking (feeds the health app and HIVE) | NOT STARTED — design/research only (`docs/VYRA_LINK_HEALTH_RESEARCH.md` §7) |
| Vyra Sentinel (personal health guardian) | Tier 1/2/3 safety check + escalation | NOT STARTED — research + validation plan only (`docs/VYRA_SENTINEL_RESEARCH.md`, `docs/VYRA_SENTINEL_VALIDATION_PLAN.md`); service itself NOT STARTED |

**Dependency note:** the privacy gateway must exist *before* any Collective traffic is enabled (directive §6, §11; Phase 5 precedes Phase 7 cross-user work). The gateway cannot be retrofitted after worker/coordinator code is written — it is a Phase 2/5 design constraint, not a Phase 7 add-on.

---

## 6. Networking — what exists, and what the Collective needs that does not exist

### 6.1 What exists

| Capability | State | Evidence |
|---|---|---|
| NetworkManager (Wi-Fi, Ethernet, connection profiles) | Present, enabled | §5.1. |
| firewalld (host firewall, zones) | Present, enabled | §5.1. No HIVE-specific rules exist. |
| Avahi / mDNS (local discovery primitive) | Present, enabled | §5.1. Available for LAN peer discovery; unused by any Vyra service. |
| BlueZ (Bluetooth) | Present, enabled | §5.1. Used by Vyra Link (future), not by the Collective. |
| IPv4/IPv6, DNS via systemd-resolved | Present | `systemd-resolved` in package list. |
| Podman networking (for `.vyrapack` apply) | Present | §5.1. |

### 6.2 What the Collective needs that does NOT exist

The directive's Collective is distributed compute across eligible Vyra devices. None of the following exists in the image or in any design doc beyond the directive's own statements:

| Requirement (directive) | Status | Notes |
|---|---|---|
| **Mutual authentication** (device proves it is an authorised Vyra device; peer proves the same) | NOT STARTED | No PKI, no device certificates, no identity scheme. The Personal HIVE identity service (§5.2) is the prerequisite. Without it, any "Collective" traffic is unauthenticated by design. |
| **Encrypted transport** between nodes | NOT STARTED | No TLS configuration, no WireGuard, no Tailscale in the image (package-list greps for `wireguard` and `tailscale` return zero). The transport (TLS? WireGuard? Noise?) is undecided. |
| **Peer discovery** (finding other eligible Vyra devices) | NOT STARTED | Avahi/mDNS exists as a primitive (§6.1) but no discovery protocol, no presence announcement, and no NAT-traversal/relay design exists. LAN-only discovery is the only path with existing plumbing; internet-wide discovery has no design at all. |
| **Relay / NAT traversal** (devices behind home routers) | NOT STARTED | No relay, no STUN/TURN-equivalent, no design. This is a major open question for Phase 3 — most home devices sit behind NAT. |
| **Network-type detection for eligibility** (home Wi-Fi / public hotspot / unlimited mobile / designated unmetered vs metered) | NOT STARTED | NetworkManager knows the connection type and metered flag, but no Vyra code reads it, and there is no user-facing "designated unmetered" list. The eligibility rule cannot be evaluated today. |
| **Per-task accounting / abuse control** (who ran what, how much, revocation) | NOT STARTED | No audit log, no quota ledger, no revocation list (see §8). |
| **Firewall rules for Collective traffic** | NOT STARTED | firewalld is present but no service definition or port exists for HIVE traffic. |

### 6.3 Honest scope limit

The Collective's networking is the least-designed part of HIVE 2.0. The directive states the *properties* it must have (privacy-separated, opt-in, eligibility-gated, symmetric participation) but no transport, discovery, or trust design exists. Phase 3 (Collective foundation) cannot begin as a build until Phase 2 answers: transport protocol, identity/mutual-auth scheme, discovery scope (LAN-only first?), and relay strategy. **Single-device testing first** (directive Phase 3) is the correct order — the Collective must be proven on one device (worker + scheduler + gateway, loopback-only) before any two devices talk to each other.

---

## 7. Resource management — what exists vs what Phase 4 needs

### 7.1 What exists

| Mechanism | State | Evidence |
|---|---|---|
| systemd resource controls (CPUWeight, CPUQuota, MemoryMax, IOWeight, tasks) | **Available, unused by any Vyra service** | systemd 262.1 ships these directives; they are a systemd feature, not a separate package (package-list grep for `cgroup` returns zero, as expected — cgroups come with systemd/the kernel). No Vyra unit sets them today. |
| zram-generator (compressed RAM) | **Installed, unconfigured** | VERIFIED IN THIS AUDIT — `zram-generator-1.2.1-6.fc45.x86_64` in the package list. No Vyra zram config exists (the RAM Expansion design proposes adding one). |
| Btrfs (filesystem with compression, subvolumes, `mkswapfile`) | Present | `btrfs-progs` 7.1 (established by discovery). The RAM Expansion design relies on `btrfs filesystem mkswapfile`. |
| upower (battery / plugged-in state) | Present | §5.1. The raw signal for the power eligibility rule exists. |
| nvme-cli / udisks2 / SMART plumbing | Present | §5.1. Disk-health signals exist; no Vyra consumer. |
| PSI (pressure stall information) | Kernel feature; **not inventoried in this audit** | The RAM design proposes PSI memory pressure as the HIVE interface signal. Whether `/proc/pressure/` is readable and what it reports on the target hardware was not checked in this audit — verify in Phase 2. |

### 7.2 RAM Expansion design — the resource-management design HIVE 2.0 builds on

`docs/VYRA_RAM_EXPANSION_DESIGN.md` (2026-11-27) is **DESIGN ONLY — nothing built**. Its relevant decisions:

- **Engine in the core image** (not a pack): Btrfs swap file at `/var/swap/swapfile` via `btrfs filesystem mkswapfile`, plus ZRAM via the existing `zram-generator` + a Vyra config.
- **Dashboard:** Settings → RAM Expansion; multiplier 1×/2×/3×, **2× default** (owner, 2026-11-27 00:23 EST).
- **HIVE interface (the key part for this audit):** a status file at **`/var/lib/vyra/ram/status.json`** reporting PSI memory pressure, RAM/ZRAM/swap usage, and disk health. This is the interface HIVE 2.0's resource layer would consume to decide eligibility and to throttle workers. **The file does not exist yet** — no writer, no reader, no schema validation. Phase 2 must build the writer (RAM Expansion engine) before, or alongside, the HIVE reader.
- **Current state it replaces:** no swap exists in the image today; zram-generator is present but has no defaults config; Anaconda creates no swap. There is **no systemd-oomd** in the image (package-list grep returns zero), so there is no userspace OOM killer to protect the system if a runaway worker exhausts memory — Phase 4 must address this (oomd, a memory reserve, or both).
- **Open questions (7, design §13):** hibernation scope, delivery route, first-boot vs install-time enablement, the 15%-floor on nearly-full small disks, and others — **unanswered by the owner**. Phase 4 cannot be finalised until these are answered.

### 7.3 What Phase 4 needs that does not exist

| Requirement (directive §4 / Phase 4) | Status | Notes |
|---|---|---|
| CPUWeight / CPUQuota / MemoryMax on HIVE worker units ("main user always wins") | NOT STARTED | Mechanism available (§7.1); no HIVE units exist to apply it to. Values must be hardware-tier-aware. |
| Memory reserve (guaranteed RAM for the foreground user) | NOT STARTED | No reserve is configured; no oomd (§7.2). |
| GPU scheduling / bounds | NOT STARTED | Mesa Vulkan drivers present (`mesa-vulkan-drivers-26.2.7-1.fc45`, `vulkan-loader-1.4.350.0-2.fc45` — verified in this audit), but no GPU scheduling, no VRAM accounting, no per-process GPU limit exists. **Hardware detection does not report VRAM** (see below). |
| NPU scheduling / bounds | NOT STARTED — **and the NPU is not usable yet** | `intel-npu-firmware-20261019-1.fc45` is in the image (verified in this audit), but there is **no `intel-npu-driver`** and **no Level Zero runtime** (package-list greps return zero). Firmware without a driver means no software can address the NPU. The newer OpenVINO + NPU driver pair is in Bodhi testing (§3) — a possible future route, not a current capability. "Hardware-aware model tiers" cannot include an NPU tier until the driver lands and is tested. |
| Thermal bounds | NOT STARTED — **and no thermal tooling exists** | Package-list grep for `thermald`, `power-profiles-daemon`, `tlp`, `powertop` returns **zero**. Only `upower-1.91.5` (battery/power reporting) is present. There is no daemon to read temperatures, no fan/power policy, and no thermal throttle signal for HIVE to consume. Phase 4 must add thermal sensing before it can enforce thermal bounds. |
| Foreground priority (foreground app wins over background HIVE work) | NOT STARTED | No mechanism exists. systemd CPUWeight can prioritise, but "foreground" is a desktop-session concept — no integration with the Plasma session exists. |
| Hardware detection for model tiers | NOT STARTED | `scripts/hardware-report.py` **detects none of**: NPU, VRAM, CPU instruction sets, swap, zram, disk health/SMART (verified by grep in this audit). The installer has no hardware-detection step (§2.1). Tier selection ("recommended model based on hardware detection", directive §3) has no input data. |
| Eligibility evaluation (power AND network AND opt-in AND healthy AND headroom) | NOT STARTED | The raw signals partly exist (upower for power; NetworkManager for network type) but no evaluator combines them, no "healthy" definition is implemented, and no headroom measurement exists (depends on the RAM status file, §7.2). The exact rule — plugged in OR battery **>70% strictly** (exactly 70% does NOT qualify unless plugged in) — is specified in the directive but implemented nowhere. |

---

## 8. Existing security controls — and the gaps for directive §11

### 8.1 What exists

| Control | State | Evidence |
|---|---|---|
| SELinux (enforcing) | Present; **enforcing state established by earlier work, not re-verified in this audit** | `docs/HIVE_PHASE1_DISCOVERY.md` §7; 2 `selinux-policy*` packages in the list. No Vyra-specific SELinux policy exists for HIVE services (none exist to confine). The enforcing claim should be re-verified on a booted system in Phase 2 — a package-list grep proves the policy is installed, not that the system boots enforcing. |
| firewalld (host firewall) | Present, enabled | §5.1. Default zone policy is Fedora's; no HIVE rules. |
| polkit (privilege control) | 127, present | §5.1. No Vyra polkit rules exist. |
| cryptsetup / LUKS plumbing | Present | VERIFIED IN THIS AUDIT — 2 `cryptsetup*` entries. Disk-encryption *capability* exists; whether the installer offers encryption, and whether installed Vyra systems are encrypted, is UNVERIFIED (installer never completed). |
| TPM / Clevis plumbing | Present | VERIFIED IN THIS AUDIT — 3 `tpm*` entries, 5 `clevis*` entries. TPM-based unlock *capability* exists; no Vyra use of it exists. |
| GPG / signing primitives | Present | VERIFIED IN THIS AUDIT — 3 `gpg*` entries, 5 entries matching `sign*`. Primitives only; no Vyra signing pipeline. |
| Flatpak + bubblewrap (app sandboxing primitives) | Present | §5.1. Available for sandboxing future HIVE-adjacent apps; unused by any Vyra service today. |
| sshd enabled | Present, enabled | Containerfile lines 69–99. **Note:** an enabled SSH daemon is a remote-access surface. Its configuration (password vs key-only auth, root login) was not reviewed in this audit and should be reviewed in Phase 2 — a Collective node with SSH open and weak auth would undermine the trust model. |

### 8.2 Gaps for directive §11 (mutual auth, sandboxing, audit logging, revocation)

None of the following exists. Each is a Phase 2–5 design/build item, not a configuration tweak:

| Requirement | Status | Notes |
|---|---|---|
| **Mutual authentication** between Collective nodes | NOT STARTED | See §6.2. No identity, no certificates. |
| **Signed updates / signed global update pipeline** (TUF-style, 11 release stages + emergency process) | NOT STARTED | This belongs to the **addendum's Vyra Sentinel Core**, audited separately — but the *base* capability (signed container images, verified boot) does not exist either. The bootc image is pinned by digest (Containerfile line 22), which is integrity-pinning, not a signed-update pipeline. "Vyra Verified Boot" (ArcaneOS-inspired) is a design direction, not an implementation. |
| **Sandboxing of Collective workers** (a malicious or buggy donated task must not read personal data or escape) | NOT STARTED | bubblewrap exists as a primitive; no worker sandbox design exists. The privacy gateway (§5.2) is the architectural control; sandboxing is the enforcement mechanism. Both are missing. |
| **Audit logging** (who ran what, on which device, when; tamper-evident) | NOT STARTED | systemd-journal exists as a logging primitive, but no HIVE audit-log schema, no forwarding, and no tamper-evidence design exists. |
| **Revocation** (revoke a compromised device / identity / model) | NOT STARTED | No revocation list, no key-rotation procedure, no kill-switch for the Collective. The directive's master OFF switch ("master OFF = no donating AND no consuming") is a *local* control; it is not a *global* revocation mechanism. |
| **Secret scanning / sanitised issue reports** | NOT STARTED | Addendum scope (Sentinel Core); no implementation. |
| **Anti-theft / intrusion detection / incident response** | NOT STARTED | Addendum scope (Sentinel Core); no implementation. |
| **Personal-data boundary enforcement** (technical guarantee that personal data never leaves Personal HIVE) | NOT STARTED | This is the privacy gateway (§5.2). Today the boundary is a *statement in the directive*, not a mechanism. Until the gateway exists, the guarantee cannot be tested — and the directive correctly forbids cross-user compute until security/privacy tests pass. |

### 8.3 Security posture summary

The OS has a reasonable Fedora-default security posture (SELinux, firewalld, polkit, encryption primitives) and **no HIVE-specific security at all** — which is the correct state for Phase 1, since there is no HIVE to secure. The risk is not today's posture; it is the gap between today's posture and what the Collective requires. Phases 2–5 must close that gap *before* Phase 7 enables cross-user compute. The directive's ordering (privacy gateway in Phase 5, cross-user in Phase 7, no cross-user compute until tests pass) is the right order and must be held.

---

## 9. Existing settings interface — what Settings exposes today vs what HIVE 2.0 needs

### 9.1 What exists

- **Plasma System Settings** (`systemsettings`) ships with the KDE Plasma desktop in the image (plasma-desktop 6.8.3). It was observed working in the run-25 boot test (Settings opened and showed BreezeDark active — `first-run/WALKTHROUGH.md`, "Live ISO — run #25"). It exposes the standard Plasma categories (Appearance, Workspace, Network, Hardware, etc.). No Vyra-specific settings page exists.
- **No Vyra settings exist at all.** There is no Settings → Vyra section, no HIVE page, no RAM Expansion page (the RAM design specifies Settings → RAM Expansion, but it is design only), no Sentinel page, no Link page.
- **What the desktop does expose that HIVE could reuse:** KDE Bluetooth settings (pairing — the only device-pairing UI today), NetworkManager's connection editor (Wi-Fi profiles, metered flag), and the standard user-accounts page (per-user identity — a possible anchor for Personal HIVE identity, unexamined).

### 9.2 What HIVE 2.0 needs (directive §7) — all NOT STARTED

The directive specifies a **Settings → Vyra HIVE → Distributed Intelligence** screen. Nothing about it exists — no QML page, no KCM (KDE Config Module), no backend service to read/write, no settings schema. The screen must, per the directive, expose at minimum:

| Required control / display | Status |
|---|---|
| Master on/off switch (OFF = no donating AND no consuming; ON = eligible participation under limits) | NOT STARTED — and the switch has no backend to control (no worker, no scheduler) |
| Opt-in state (explicit user opt-in, separate from master switch) | NOT STARTED |
| Eligibility display (power, network, health, headroom — each with its current value and pass/fail) | NOT STARTED — the evaluator does not exist (§7.3); the display would have nothing to read |
| Resource limits (CPU/memory/GPU/NPU bounds, thermal) | NOT STARTED — the limits do not exist (§7.3) |
| Privacy boundary status (what Personal HIVE holds, what the Collective can see — which must be "nothing personal") | NOT STARTED — the gateway does not exist (§5.2) |
| Contribution / consumption accounting (what this device donated, what it consumed) | NOT STARTED — no accounting (§6.2) |
| Model selection (recommended model for this hardware tier; installer offers it at install time) | NOT STARTED — no hardware detection (§7.3), no model selected (§3), no installer step (§2.1) |
| Per-device authorisation (which of the owner's devices are authorised for Personal HIVE sync) | NOT STARTED — no identity service (§5.2) |

**Design note for Phase 6:** the settings screen is the user's only control over the Collective. Its honesty matters more than its polish: it must show the *evaluated* eligibility (with reasons), not a static "on" state, and it must make the symmetric-participation rule visible (master OFF disables both directions). A settings page built before the evaluator and the gateway exist would be a mockup, not a control — Phase 6 depends on Phases 2–5 being real.

---

## 10. What HIVE 2.0 Phase 2 would build on, and what is NOT STARTED

### 10.1 What Phase 2 builds on (the usable foundation)

| Foundation piece | Why it matters for Phase 2 |
|---|---|
| Fedora 45 bootc image, pinned, reproducible via GitHub Actions | Phase 2 adds runtime packages (llama.cpp and/or Ollama and/or OpenVINO) to the Containerfile and a HIVE service to `/etc` — the delivery path already works. |
| systemd 262.1 + cgroup controls | The resource-protection mechanism (CPUWeight/CPUQuota/MemoryMax) is already in the init system; Phase 2/4 only needs units that use it. |
| Python 3.15 + SQLite + LMDB | The implementation stack for the first HIVE services; no new language runtime needed. |
| Btrfs + `/var` persistence model | The storage layout for Personal HIVE state and model cache (§4). |
| NetworkManager + firewalld + Avahi | The networking primitives; LAN discovery has a starting point (Avahi). |
| BlueZ 5.88 + PipeWire | The device/audio plumbing that Vyra Link and VYRA VOICE (addendum) build on — not Phase 2's core, but present. |
| RAM Expansion design + `status.json` interface spec | The resource-state contract HIVE will consume — **but it is design only**; Phase 2 must build the writer first or accept a stub. |
| Research base (this audit's grounding docs) | HIVE Phase 1 discovery, Link + Health research, Sentinel research + validation plan, RAM Expansion design, Compatibility Audit, Build Change Register — the design knowledge exists; the code does not. |
| The held-package / explicit-approval discipline | Each HIVE package needs its own explicit go naming that package (standing owner rule). Phase 2 must be proposed as named packages, not as one blanket build. |

### 10.2 What is NOT STARTED (explicit — nothing below exists in any form)

- Personal HIVE identity (no scheme, no keys, no device registry)
- Local AI on any device (no runtime installed, no model selected, no inference tested)
- Personal HIVE sync between the owner's devices (no protocol, no transport)
- Collective worker protocol (no task format, no execution sandbox)
- Collective coordinator / scheduler (no assignment, no eligibility evaluator)
- Privacy gateway (no boundary mechanism)
- Dashboard / Settings → Vyra HIVE → Distributed Intelligence screen
- Model delivery route (`.vyrapack` vs on-demand vs external media — undecided; packs repo empty)
- Hardware detection for model tiers (installer step + `hardware-report.py` gaps)
- Thermal management (no daemon, no sensors wired to HIVE)
- Mutual auth / encrypted Collective transport / peer discovery / relay
- Signed-update pipeline, audit logging, revocation
- Vyra Link service, Vyra Health app, Vyra Sentinel service (personal apps the directive requires HIVE to isolate — all research/design only)
- RAM Expansion engine (design only — the status file HIVE would read does not exist)

**In short:** Phase 2 starts from a healthy general-purpose OS with zero HIVE-specific implementation. That is the correct Phase 1 outcome — the audit's job was to establish it honestly, and it has.

---

## 11. Risks and blockers for Phases 2–8

Ordered by severity. Items marked **BLOCKER** stop the named phase until resolved; **RISK** means the phase can proceed with mitigation.

### 11.1 Blockers

1. **BLOCKER — The installer has never completed an install.** Runs 23, 24, 25: installer window never appeared (backend runs, no webui process). The webui-timeout root cause is documented (`docs/INSTALLER_WEBUI_INVESTIGATION.md`) and the fix (60 s → 600 s + `webui_web_engine = firefox`) is in the run-27 build, but it is **not yet boot-tested** (run-27 boot test in progress at audit time). *Impact:* every installed-system feature — Personal HIVE identity, on-disk model storage, per-device sync, RAM Expansion on an installed system — is unproven. No HIVE feature that assumes an installed system may be declared working until an install completes and the installed system boots. Phase 2's first milestone should be gated on a successful install, not on a live-boot demo.
2. **BLOCKER — No hardware identity for the target devices.** The HP Victus SKU is still pending from the owner (gates Victus certification, HIVE GPU/NPU claims, RAM Expansion NVMe/SMART validation), and the entry-level secondary device is unidentified. *Impact:* "hardware-aware model tiers" cannot be defined, no model can be selected, and no performance claim can be made. Phase 2 must not select a model until the hardware is known.
3. **BLOCKER — No privacy gateway design.** The gateway is the control that makes the Collective safe. It has no design beyond the directive's boundary statement. *Impact:* Phase 7 (cross-user compute) cannot start until the gateway is designed, built, and tested (Phase 5). Any schedule that puts cross-user work before the gateway is unsafe by the directive's own rules.
4. **BLOCKER — No identity / mutual-auth scheme.** Without device identity there is no authenticated Collective, no authorised-device sync, and no revocation. *Impact:* Phases 3 and 7 cannot move beyond loopback-only single-device testing until identity exists.
5. **BLOCKER — Model delivery route undecided + packs repo empty.** Models cannot ship until the route (`.vyrapack` vs on-demand vs external media) is decided and the packs repo has tooling. *Impact:* Phase 2 can install a runtime and test with a throwaway model, but cannot deliver a model to a user.

### 11.2 Risks

6. **RISK — NPU tier is aspirational.** Firmware is present; driver and Level Zero runtime are not; the OpenVINO+NPU-driver update is in Bodhi testing. If the driver does not reach stable or does not work on the Victus hardware, the NPU tier collapses to CPU/GPU. Mitigation: design tiers so the NPU is an accelerator, never a requirement; baseline must run on CPU.
7. **RISK — Thermal bounds have no sensor path.** No thermald, no power-profiles-daemon, no wired temperature source for HIVE. Mitigation: Phase 4 must add thermal sensing (even a minimal sysfs/hwmon reader) before claiming thermal bounds.
8. **RISK — Live-session vs installed-system confusion.** Demos in live mode will show an empty Personal HIVE every boot. Mitigation: label live-mode HIVE behaviour explicitly; never present a live-boot demo as installed behaviour.
9. **RISK — Size creep.** The baseline runtime + a model cache can push the installed footprint well past the ~3.02 GB Part 1 size. The directive forbids baking models into Part 1, but the *runtime* (OpenVINO in particular) is large and its installed size is unverified. Mitigation: measure each candidate runtime's installed size in a test build before committing to it.
10. **RISK — Single-device testing discipline.** The directive requires single-device testing first (Phase 3) and forbids cross-user compute until security/privacy tests pass. The risk is schedule pressure compressing that order. Mitigation: hold the Phase 7 gate as an explicit owner decision, with the gateway + security/privacy test results as the evidence pack.
11. **RISK — TCG vs real hardware.** All boot tests to date are QEMU TCG (no KVM). The plasmashell race, the installer timeout, and the KRunner timeout were all TCG-amplified. HIVE timing, eligibility, and thermal behaviour measured under TCG may not transfer to hardware. Mitigation: validate HIVE resource behaviour on real hardware (the Victus, once its SKU is known) before making performance claims.
12. **RISK — Scope confusion with the addendum.** VYRA VOICE, owner-only learning, and Vyra Sentinel Core are a separate audit and separate phases. Mixing their scope into HIVE 2.0 Phase 2 (e.g. building voice before the local AI service exists) would repeat the base-first violation the owner has corrected before. Mitigation: keep the addendum's phases behind HIVE 2.0's Phase 2 (local AI must exist before voice can use it).
13. **RISK — Open owner questions.** Seven RAM Expansion design questions (§13 of the design doc), the HIVE Phase 2 delivery route, the logo approval, and the installer-percentage confirmation are all unanswered. None blocks Phase 2's first step (runtime + loopback local AI), but the RAM questions block the `status.json` contract that HIVE's resource layer depends on.

---

## 12. Status table — every HIVE 2.0 component

Labels: **NOT STARTED** (nothing exists) · **DESIGN ONLY** (written in a doc; nothing built) · **IMPLEMENTED** (built, in the image or repo) · **VERIFIED** (tested with recorded evidence). Nothing below is VERIFIED without evidence; the evidence column states what the label rests on.

| # | Component (directive phase) | Status | Evidence |
|---|---|---|---|
| 1 | Bootc image-based OS (foundation) | **VERIFIED** | Run 27 live ISO built and SUCCEEDED (run 46034191126, head `54ca0cd6`, ~3.02 GiB); run-25 boot test: live desktop PASS in boot 3. |
| 2 | Fedora 45 bootc base, pinned | **IMPLEMENTED** | Containerfile lines 10, 22, 32; Quay pin re-verified 2026-11-27. |
| 3 | Rollback / staged updates (bootc) | **IMPLEMENTED** (mechanism) / **UNVERIFIED** (on Vyra) | bootc mechanism is inherent; never exercised on an installed Vyra system (installer blocker, §11.1). |
| 4 | Personal HIVE — private intelligence (Phase 2) | **NOT STARTED** | No service, no identity, no runtime, no model (§2). |
| 5 | Baseline local AI on every installation (Phase 2) | **NOT STARTED** | Zero AI/ML packages in the 1,347-package list (§2.1). Runtimes available as stable RPMs (§3) — availability is not implementation. |
| 6 | Hardware-aware model tiers (Phase 2) | **NOT STARTED** | No hardware detection (§7.3); Victus SKU pending; no model selected (§3). |
| 7 | Model runtimes — llama.cpp / Ollama / OpenVINO (Phase 2) | **DESIGN ONLY** (candidates named) | Bodhi stable RPMs verified in this audit (§3); none installed. Subpackage contents/sizes UNVERIFIED. |
| 8 | Model storage + delivery (Phase 2) | **NOT STARTED** | No model, no cache, no delivery route decided; packs repo empty (§1.1, §4). Storage *locations* identified in §4 (analysis, not implementation). |
| 9 | Installer hardware detection + model selection (Phase 2/§3) | **NOT STARTED** | No installer step (§2.1); `hardware-report.py` detects no NPU/VRAM/instruction sets (§7.3). |
| 10 | Personal HIVE identity + authorised-device sync (Phases 2–3) | **NOT STARTED** | No identity scheme, no sync protocol (§5.2, §6.2). |
| 11 | Collective foundation — worker + coordinator + scheduler, single-device first (Phase 3) | **NOT STARTED** | No services (§5.2). systemd/cgroup primitives exist (foundation, not implementation). |
| 12 | Eligibility evaluation — power (>70% strict / plugged in) AND network AND opt-in AND healthy AND headroom (Phase 4) | **NOT STARTED** | Raw signals partly exist (upower, NetworkManager); no evaluator, no "healthy"/"headroom" implementation (§7.3). |
| 13 | Resource protection — CPUWeight/CPUQuota, memory reserve, GPU/NPU bounds, thermal, foreground priority (Phase 4) | **NOT STARTED** | Mechanisms partly exist (systemd controls, zram-generator installed); no HIVE units, no reserve, no GPU/NPU scheduling, no thermal tooling (§7). |
| 14 | RAM Expansion engine + `/var/lib/vyra/ram/status.json` (Phase 4 dependency) | **DESIGN ONLY** | `docs/VYRA_RAM_EXPANSION_DESIGN.md`; no swap, no zram config, no status file today (§7.2). 7 open questions unanswered. |
| 15 | Privacy gateway — Personal HIVE ↔ Collective boundary (Phase 5) | **NOT STARTED** | Boundary stated in the directive only; no design, no mechanism (§5.2, §8.2). |
| 16 | Settings → Vyra HIVE → Distributed Intelligence screen + dashboard (Phase 6) | **NOT STARTED** | No QML/KCM, no backend, no schema (§9). Plasma System Settings itself is present and working (run-25 boot test). |
| 17 | Cross-user compute (Phase 7) | **NOT STARTED** — **forbidden until Phase 5 tests pass** | No transport, no discovery, no mutual auth (§6.2). Directive gate applies. |
| 18 | Optimisation / hardening (Phase 8) | **NOT STARTED** | Nothing to optimise yet. |
| 19 | Mutual auth + encrypted Collective transport (Phase 3/§11) | **NOT STARTED** | No WireGuard/Tailscale; no TLS config; no PKI (§6.2, §8.2). |
| 20 | Peer discovery + relay / NAT traversal (Phase 3) | **NOT STARTED** | Avahi present as a primitive only (§6.1). No protocol, no relay design. |
| 21 | Audit logging + revocation (Phase 5/§11) | **NOT STARTED** | No schema, no ledger, no revocation mechanism (§8.2). |
| 22 | Signed updates (Vyra Verified Boot direction) | **NOT STARTED** | Image pinned by digest only (Containerfile line 22); no signed-update pipeline (§8.2). |
| 23 | Vyra Link service + health app (personal apps HIVE must isolate) | **NOT STARTED** | Research only — `docs/VYRA_LINK_HEALTH_RESEARCH.md` §7, §10. BlueZ 5.88 + Python 3.15 present (plumbing). No `bleak`, no service, no app. |
| 24 | Vyra Sentinel — personal health guardian (personal app HIVE must isolate) | **NOT STARTED** | Research + validation plan only — `docs/VYRA_SENTINEL_RESEARCH.md`, `docs/VYRA_SENTINEL_VALIDATION_PLAN.md` (11 harness checks PASS; service NOT STARTED). GSM/phone-relay validation blocked on owner hardware. |
| 25 | Vyra Health app (personal app) | **NOT STARTED** | Research only (§23). No app built. |
| 26 | Vyra (user-facing AI model, text/audio) | **NOT STARTED** | No model, no runtime (§2, §3). Voice (VYRA VOICE) is addendum scope, audited separately. |
| 27 | Master on/off switch — symmetric participation (Phases 2–6) | **NOT STARTED** | No switch, no backend to control (§9.2). Rule specified in the directive; implemented nowhere. |

### 12.1 Count

- **VERIFIED:** 1 (the bootc OS foundation itself)
- **IMPLEMENTED (mechanism only):** 2 (base image pin; rollback mechanism — the latter unexercised on Vyra)
- **DESIGN ONLY:** 2 (model-runtime candidates; RAM Expansion design)
- **NOT STARTED:** 22

That count is the audit in one line: the foundation is real, the HIVE is not started, and the design knowledge for the first steps exists.

---

## Appendix A — Evidence index (what was checked in this audit)

**Files read:**
- `~/workspace/vyra-os/VYRA-HIVE-2-Directive-SOURCE.md` (directive, authority)
- `~/workspace/vyra-os/Vyra-Foundation/docs/HIVE_PHASE1_DISCOVERY.md`
- `~/workspace/vyra-os/Vyra-Foundation/docs/COMPATIBILITY_AUDIT.md` (partial — capped read; relied on cited sections)
- `~/workspace/vyra-os/Vyra-Foundation/docs/BUILD_CHANGE_REGISTER.md` (partial — capped read)
- `~/workspace/vyra-os/Vyra-Foundation/docs/VYRA_RAM_EXPANSION_DESIGN.md`
- `~/workspace/vyra-os/Vyra-Foundation/docs/VYRA_SENTINEL_RESEARCH.md` (partial — capped read at 50 KB; executive summary, escalation flow, E911 rules, and status captured)
- `~/workspace/vyra-os/Vyra-Foundation/docs/VYRA_LINK_HEALTH_RESEARCH.md` (full)
- `~/workspace/vyra-os/Vyra-Foundation/docs/VERSION_NAMING.md` (full)
- `~/workspace/vyra-os/Vyra-Foundation/Containerfile` (lines 1–100 read directly; line counts and markers verified by grep: 344 lines total)
- `~/workspace/vyra-os/Vyra-Foundation/docs/VYRA_OS_FINAL_DEEP_DIVE.md` (partial — capped read)

**Package list greps (this audit, `artifacts/vyra-os-0.1.0-dev-packages.txt`, 1,347 lines):**
- AI/ML: `llama|ollama|gguf|openvino|onnx|pytorch|tensorflow|whisper` → 0 matches.
- Resource/security: `systemd-oomd` 0, `wireguard` 0, `tailscale` 0, `firewalld` 2, `polkit` 5, `flatpak` 3, `selinux-policy` 2, `cgroup` 0 (expected — cgroups ship with systemd/kernel), `zram` 1 (`zram-generator-1.2.1-6.fc45`), `intel-npu` 1 (firmware only, `intel-npu-firmware-20261019-1.fc45`), `level-zero` 0, `vulkan` 2 + `mesa-vulkan` 1, `bubblewrap` 1, `podman` 2, `sqlite` 1, `lmdb` 1, `python3-*` 45, `bluez` 2, `pipewire` 7, `NetworkManager` 7, `avahi` 3, `udisks2` 1, `nvme` 1, `btrfs` 1, `cryptsetup` 2, `gpg` 3, `sign*` 5, `tpm` 3, `clevis` 5.
- Thermal/power: `thermald|power-profiles|tlp|powertop` → 0; `upower` → `upower-1.91.5-1.fc45`.
- systemd: `systemd-262.1-1.fc45`.

**Live sources (this audit, 2026-11-27):**
- Bodhi API, Fedora 45: `llama-cpp-b9840-1.fc45` stable; `ollama-0.24.0-3.fc45` stable; `openvino-2026.0.0-16.fc45` stable (bugfix); `openvino-2026.4.1-2.fc45` + `intel-npu-driver-1.39.1-2.fc45` in testing (submitted 2026-11-24). Koji API returned an HTML error page and was not usable — Bodhi is the cited source.
- GitHub API: branch `visual-assets-batch-01` head `922ca20d` (run-28 version reset); `Danteleach/Vyra-os-packs` size 0 (empty).

**Code greps (this audit):**
- `grep -rli "hive"` (repo, excluding `.git`/`.vfs`) → docs only + build logs + rootfs tar; `build.yml` hits are false positives ("archived" line 54, "Archive" line 250).
- `grep -i "hive|llama|ollama|model"` over `installer/Containerfile.live`, `iso_files/configure_iso.sh`, `iso_files/vyra.conf` → no matches.
- `grep -n "npu|vram|avx|instruction|rotational|filesystem|swap|zram|health|smart"` in `scripts/hardware-report.py` → no matches.

## Appendix B — Open questions for the owner (carried from the directive and prior work)

1. **Model delivery route** (directive §2/§5): `.vyrapack` vs on-demand install vs external media — undecided. Blocks model shipping (§11.1).
2. **RAM Expansion design §13** — 7 open questions (hibernation scope, delivery route, first-boot vs install-time, 15%-floor on nearly-full small disks, etc.) — unanswered. Blocks the `status.json` contract.
3. **HP Victus SKU** — pending. Gates hardware tiers, NPU/GPU claims, NVMe/SMART validation (§11.1).
4. **Entry-level secondary device identity** — pending. Gates the entry tier.
5. **VFM/Vyra support URL** for os-release HOME_URL / BUG_REPORT_URL — owner to supply; do not invent.
6. **Logo approval** (gold-V draft, presented 2026-11-26) — unanswered; do not set the GitHub profile picture without explicit approval. (OS use of the logo is separately directed and implemented in Phase A4.)
7. **Installer percentages confirmation** — owner to confirm whether per-stage percentages show in the replica's installer screen.

## Appendix C — What this audit did not do

- No code, Containerfile, config, or build was modified. No push, no build trigger, no VM run.
- No hardware was tested. No runtime was installed. No model was downloaded or run.
- SELinux "enforcing" is cited from the 2026-11-26 discovery, not re-verified on a booted system.
- PSI availability, `/proc/pressure` readability, and the exact sshd configuration were not checked — flagged for Phase 2.
- The Compatibility Audit and Build Change Register reads were capped by the reader; only their cited sections were relied on.
- The Sentinel research read was capped at 50 KB; its executive summary, escalation flow, E911 rules, and status table were captured, but later sections were not re-read in this audit.

---

*End of audit. Phase 1 complete: the existing system is documented, the HIVE is confirmed NOT STARTED, and the foundation Phase 2 would build on is identified with evidence. Next step is the owner's go on Phase 2 scope — proposed as named packages, each requiring its own explicit approval.*
