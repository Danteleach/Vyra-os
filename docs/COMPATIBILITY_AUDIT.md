# Vyra OS — Compatibility Audit (Priority 1)

**Directive:** `VYRA-OS-Compatibility-Directive-SOURCE.md` — "Universal Software, Hardware & Peripheral Compatibility Ecosystem" (owner, VFM Studios, 2026-11-26).
**Audit date:** 2026-11-26 (run #24 build, branch `visual-assets-batch-01`, commit `6bc9184` + Phase A4 push `1a4097a`).
**Scope:** Priority 1 of the directive (§2) — audit the existing Vyra OS architecture and preserve all existing functionality. Research + documentation only; no code was changed for this audit.
**Status labels used:** NOT STARTED / IN PROGRESS / IMPLEMENTED / TESTING / VERIFIED / BLOCKED / DEFERRED (directive §18).

## Headline findings

1. **The desktop foundation is real and boot-tested.** Fedora bootc 45 + KDE Plasma 6.8.3, live ISO via Titanoboa. Run #24 PASSED (all 3 CI jobs); the live ISO is 3,223,527,795 bytes (~3.07 GiB). The run-24 boot test is still in progress at audit time; interim results (wallpapers in image PASS, identity PASS) are noted below and marked interim.
2. **Everything the directive names as a subsystem — VYRA SHIELD, VYRA RESTORE, VFM/44 services, AOSP/mobile, VYRA COMPAT, VYRA INPUT, VYRA REMOTE — is NOT STARTED as an implementation.** SHIELD and RESTORE appear only as names in `docs/APPLICATION_MANIFEST.md` ("Phases 3–6 — NOT BUILT") and `docs/ISO_SPLIT_PACKS.md` (flagship ideas). There is no AOSP code, no mobile build, and no ARM64 build anywhere in the repo.
3. **The input foundation is already present via Fedora/Plasma defaults** (libinput, libevdev, SDL2/SDL3, BlueZ, PipeWire, kernel HID). What is missing is everything Vyra-specific: no udev rules, no controller mapping database, no calibration tool, no input manager app, no device profiles.
4. **No Windows/macOS compatibility exists in the image.** Wine, Proton, DXVK, VKD3D, Gamescope, MangoHud, Lutris, Bottles, Heroic, Steam, Darling, FEX, Box64 are all absent from the 1,347-package image. Fedora 45 ships most of the Windows stack as RPMs (see §9); Heroic/Steam/Proton come via Flathub; Darling is not packaged for Fedora at all.
5. **The ISO size budget is already broken and the compat stack will make it much worse.** Run-24 live ISO is ~3.07 GiB against a ≤1.9 GiB Part 1 budget the owner has not yet decided. The full compat stack (Wine + Bottles + Steam/Proton + Darling) adds an estimated +2–4 GiB if baked into the core image. The pack-split design (the intended mitigation) is not implemented and the `vyra-os-packs` repo is empty (0 commits, verified via API 2026-11-26).
6. **ARM64 is NOT STARTED.** The build pins an amd64-only base digest; there is no ARM64 CI job, no ARM64 image, and no FEX/Box64. Every platform target beyond x86-64 desktop is a design target only.

---

## 1. Existing Vyra Desktop architecture — IMPLEMENTED (partial) / TESTING

| Item | State | Evidence |
|---|---|---|
| Fedora bootc 45 base | IMPLEMENTED | `Containerfile` FROM `quay.io/fedora/fedora-bootc:45@sha256:85555c52…` (amd64 child digest; manifest-list `f3afa8b1…`). Quay GCs unreferenced digests within ~a day — re-verify at every build (run #10 failed on this). |
| KDE Plasma 6.8.3 / Wayland | IMPLEMENTED | `plasma-desktop-6.8.3-1.fc45`, `plasma-workspace-6.8.3-1.fc45`, `plasma-workspace-wayland` in the image package list (1,347 packages). Boot-tested to a live desktop (runs 11, 23, 24). |
| SDDM login | IMPLEMENTED | `sddm` + `sddm-breeze`; forked to the `vyra` theme with the D2 background (`vyra-branding/sddm/`). Run-23 SDDM test-mode PASS (legible, no wordmark, stock avatar). |
| Dolphin / Konsole | IMPLEMENTED | `dolphin-26.08.3`, `konsole-26.08.3` in image. Verified in live sessions (run 11 Dolphin; run 24 Konsole). |
| Live ISO via Titanoboa | IMPLEMENTED | `ublue-os/titanoboa@5c457c3d` (pinned), `installer/Containerfile.live` (payload image), `installer/iso.yaml` (label `Vyra-OS-Live`, "Try Vyra OS" + "Install Vyra OS" GRUB entries). Run #24 PASSED 2026-11-26 ~22:21 EST. |
| Installer (Anaconda GTK) | IMPLEMENTED (partial) / TESTING | `anaconda-live` in the payload (`iso_files/configure_iso.sh`); profile `vyra` (`iso_files/vyra.conf`, BTRFS, `os_id=vyra`, `efi_dir=fedora`). **Known defect:** the installer GUI window never appears under QEMU TCG (3rd consistent failure, runs 11/23/24) — backend runs, WebUI window never appears. Needs retest on real hardware/KVM before calling it an image defect. |
| Plymouth boot splash | IMPLEMENTED (partial) | Vyra two-step theme installed + `Theme=vyra` set (`vyra-branding/batch-01/vyra.plymouth`, D1 logo). **Known defect:** the stock spinner renders, not the Vyra theme — the live initramfs did not embed/use it (runs 23/24). |
| Dark colour scheme | IN PROGRESS | **Root cause found 2026-11-26 (Phase A4):** Phase A2 set `--key Name BreezeDark`, but `Name` is not the colour-scheme key — Plasma reads `ColorScheme` under `[General]`. Corrected in place (`ColorScheme=BreezeDark` + breeze-dark icons) and in the look-and-feel `defaults`. **Not yet boot-tested** (the fix lands in the next build after run 24). Runs 23/24 rendered light Breeze + the light wallpaper. |
| Floating glass dock | IN PROGRESS | `vyra-branding/plasma/look-and-feel/org.vyra.desktop/contents/layouts/org.kde.plasma.desktop-layout.js` (Phase A4, pushed `1a4097a`): single centered floating bottom panel (`floating=true`, `lengthMode=fit`, `opacity=translucent`), Kickoff icon `vyra`, pinned Dolphin/Firefox/Konsole/Discover, tray, clock. **Not yet boot-tested.** Whether the layout.js runs at first login and whether KWin blur renders frosted (vs solid) are open. |
| Wallpaper packages | VERIFIED (in image) | `Vyra` (Batch 01 hero, dark + light) + `Vyra-Flow`, `Vyra-Summit`, `Vyra-Prism`, `Vyra-Orbit`, `Vyra-Ring` (5 designs × dark/light × 3 sizes). Run-24 boot test (interim): `ls /usr/share/wallpapers/` shows all six; `Vyra-Flow/contents/` has `images/`, `images_dark/`, `screenshot.png`. **Default wallpaper is the LIGHT variant** (the dark-scheme defect); Phase A4 pins the black hero by direct path in layout.js (not yet boot-tested). |
| VYRA STORE catalogue data | IMPLEMENTED (data only) | `vyra-branding/store/catalogue.json` (120 apps, 10 categories × 12, 100 starred, 101 open source / 19 proprietary, 10 repos: Flathub 109, Fedora RPM 5, RPM Fusion Free 1, vendor repos 4). Installed at `/usr/share/vyra/store/catalogue.json` (Phase A3). **No Store app exists** — the catalogue is data for a future Qt/QML app. Ratings/comments are placeholders (null/empty). |
| VYRA ARENA | NOT STARTED | Concept mockup only (`vyra-design/mood-board/04_vyra_arena.jpg`, `ONE_TO_ONE_REPLICA_PLAN.md` label 4). No app, no launcher, no games (shown titles are concept). |
| Installer pre-flight checklist | NOT STARTED | Concept mockup only (`03_installer_checklist.jpg`, label 3). Anaconda has no checklist screen; a custom pre-flight app is required. The 13-stage tracker (owner requirement, installation phase, per-stage percentages) is specified in the replica plan, not implemented. |
| VFM Link / VFM Flash | NOT STARTED | Named in the mood-board adaptive rule (label 5) only. No code, no design beyond the label. |

## 2. Existing Vyra Mobile architecture — NOT STARTED

**There is no mobile build, no mobile image, and no AOSP integration in the repo.** This is stated plainly because the directive's platform targets (ARM64 Mobile, handhelds) could be misread as existing work.

What exists:
- A **design target** in `vyra-design/ONE_TO_ONE_REPLICA_PLAN.md` label 5: "Mobile = VYRA MOBILE compact shell. Tablet = VYRA TABLET. Handheld = VYRA ARENA first." The plan states explicitly: "The 0.1 base is desktop x86-64 only; mobile / tablet / handheld are design targets until a build for those form factors exists." KDE Plasma desktop "does not natively do phone/tablet/handheld adaptive shells."
- An **interactive prototype** (artifact `vyra-os-ui-ux-design`, v2) with a device switcher (Desktop / Tablet / Mobile / Handheld) that reflows the mockup layout. This is a web prototype, not an OS build.
- Mood-board reference images (`vyra-design/mood-board/`, `vyra-design/ui-ux-set/`).

What does not exist:
- No AOSP source, no Android build config, no mobile kernel, no mobile image, no ARM64 build of any kind.
- No `Android InputManager` / `InputDevice` / USB Host / Bluetooth HID integration (these are Android-framework APIs; there is no Android system to integrate them into).
- No handheld device support, no handheld CI job.

**Implication:** Priority 7 (FEX/Box64/ARM64) and §12 (mobile implementation) cannot start from an existing mobile base. They start from zero, and the desktop x86-64 build is the only foundation. Any mobile work needs an explicit owner decision on the mobile base (AOSP vs a Linux mobile shell) before implementation.

## 3. Current Fedora bootc image configuration — IMPLEMENTED

| Item | State | Evidence |
|---|---|---|
| Containerfile | IMPLEMENTED | 300 lines, 14 RUN blocks (all pass `bash -n`, per Phase A4 verification). Base + 3 dnf RUNs (desktop, networking/audio, hardware tooling) + Phase A/A2/A3/A4 (branding, dark scheme, wallpapers + catalogue, UI identity) + Phase B (Plymouth) + Phase C (SDDM) + Phase D (os-release) + Phase E (Discover). |
| bootc-image-builder config | IMPLEMENTED | `config/bootc-image-builder.toml` — qcow2 smoke-test only; creates user `vfm` (wheel); BTRFS rootfs. The anaconda-iso path it once served is RETIRED (deprecated upstream, builder frozen 2026-06-18). |
| GitHub Actions build.yml | IMPLEMENTED | 254 lines, 3 jobs: `container-build` (podman build + push to GHCR `ghcr.io/danteleach/vyra-os:ci`), `qcow2-smoke` (osbuild/bootc-image-builder-action, qcow2, BTRFS), `build-live-iso` (Titanoboa). Triggers: push to `main`, PR, `workflow_dispatch`. Workflow files can only be edited by the owner via the GitHub web UI (API 403). Run #24 PASSED 2026-11-26 ~22:21 EST (~19 min). |
| Installer payload | IMPLEMENTED | `installer/Containerfile.live` (FROM the core image; runs `configure_iso.sh`, nested `podman pull` embeds the core image for OFFLINE install, dracut regen with `dmsquash-live`). `iso_files/configure_iso.sh` (7887 bytes) installs Anaconda + livesys + Plymouth, sets hostname `vyra-live`, installer label "Install Vyra OS", icon `vyra`, Anaconda profile + vyra.css, GRUB autostart for `vyra.start-installer=1`. |
| ISO config | IMPLEMENTED | `installer/iso.yaml` — label `Vyra-OS-Live`, GRUB timeout 10, "Try Vyra OS" (default) + "Install Vyra OS". EFI-only (El Torito platform 0xEF, no BIOS entry). |
| Image size | VERIFIED | Run-24 live ISO 3,223,527,795 bytes (~3.07 GiB); qcow2 2,653,058,427 bytes (~2.53 GiB). Artifacts expire 2026-12-04. Run 23 was ~2.94 GiB; the +~130 MB is the wallpaper set + masters in the image. |
| Part 1 budget | BLOCKED (owner decision) | Part 1 Stability core ISO budget is ≤1.9 GB (ISO SPLIT DESIGN v2, owner 2026-11-24). The live ISO is ~3.07 GiB — ~1.17 GiB over. The owner has not answered the size question (asked 2026-11-26 ~08:54 EST; options: accept ~2.8–3.1 GB, trim to ≤1.9 GB, or redefine the split). The 4-repo authorization (owner 2026-11-26) raises the split cap but does not answer the Part 1 budget. |

## 4. Existing AOSP integration — NOT STARTED

Zero references to AOSP, Android, or mobile in the repo (verified by grep across all text files, 2026-11-26). No AOSP source, no Android build, no device tree, no vendor blobs, no mobile kernel. The only "mobile" content is the design prototype and mood-board labels (§2). **Do not treat the 1:1 replica artifact's Mobile/Tablet/Handheld switcher as a mobile OS.**

## 5. Current Linux kernel and device configuration — IMPLEMENTED (base)

| Item | State | Evidence |
|---|---|---|
| Kernel | IMPLEMENTED | Stock Fedora kernel `7.3.4-300.fc45.x86_64` (`kernel`, `kernel-core`, `kernel-modules`, `kernel-modules-core`, `kernel-tools` in the 1,347-package image list). Fedora-signed; no kernel swap (deliberate — keeps Secure Boot chain intact). Boot-tested (runs 11/23/24). |
| HID / input drivers | IMPLEMENTED (base) / UNVERIFIED (specifics) | The stock Fedora `kernel-modules` package ships the standard input drivers. The exact module list (xpad, hid-playstation, hid-nintendo, hid-generic, joydev) was **not** confirmed against the kernel-modules file list in this audit — marked UNVERIFIED. No out-of-tree drivers are installed, and none should be installed automatically (directive §4.3). |
| udev rules | NOT STARTED | No custom udev rules in the repo or image. Device handling is entirely Fedora/Plasma defaults. |
| libinput / evdev | IMPLEMENTED | `libinput-1.32.0-1.fc45`, `libevdev-1.13.7-1.fc45` in the image. Wayland session uses libinput natively. |
| SDL | IMPLEMENTED | `SDL3-3.4.20-1.fc45`, `sdl2-compat-2.32.74-1.fc45` in the image. SDL2 proper is via the compat package; no SDL GameController mapping database is shipped. |
| Vulkan / Mesa | IMPLEMENTED | `mesa-dri-drivers-26.2.7`, `mesa-vulkan-drivers-26.2.7`, `vulkan-loader-1.4.350`, `vulkan-tools-1.4.350`, `glx-utils` in the image. |
| Graphics | IMPLEMENTED (base) | Mesa DRI + Vulkan. No proprietary GPU drivers. HP Victus dGPU is UNTESTED (exact SKU pending). |

## 6. Podman and Containerfile configurations — IMPLEMENTED

| Item | State | Evidence |
|---|---|---|
| Podman in image | IMPLEMENTED | `podman-6.2.0-1.fc45` in the image. Used by the payload build (nested `podman pull` embeds the install image for offline install). |
| Containerfile | IMPLEMENTED | See §3. Uses dnf5, bind-mounted sandbox CA (removed in the same RUN; no layer keeps it). `.containerignore` excludes `.git`, `.vfs`, `artifacts`, ISOs, qcow2, logs. |
| In-VM podman build | BLOCKED (sandbox) | Plain `podman build` layer-commit is broken in this sandbox; `podman run` is blocked (crun/netavark "Operation not permitted"). The Containerfile builds on a real Fedora host and in GitHub Actions CI (proven), not here. CI is the build route. |
| bootc | IMPLEMENTED | `/usr/lib/bootc/` present in the image (Phase 1 verified). Atomic updates + rollback are inherent to bootc (`bootc switch`, `bootc rollback`). No Vyra-specific rollback UI exists. |

## 7. Existing GitHub Actions and CI/CD pipelines — IMPLEMENTED

See §3 (build.yml). Repos: `Danteleach/Vyra-os` (public, `main` + `visual-assets-batch-01`) and `Danteleach/Vyra-os-packs` (public, **empty — 0 commits, size 0, verified via API 2026-11-26**). The packs repo is the intended home of the ISO split packs; it has no content and no pack tooling. No ARM64 CI job exists. Run logs are not retrievable via the API without admin rights (403); read them in the signed-in browser.

## 8. Existing graphical interface and navigation — IMPLEMENTED (partial) / IN PROGRESS

| Item | State | Evidence |
|---|---|---|
| Plasma desktop + look-and-feel | IMPLEMENTED | `org.vyra.desktop` look-and-feel (`vyra-branding/plasma/look-and-feel/org.vyra.desktop/`): `metadata.json`, `contents/defaults` (BreezeDark sections, Phase A4), `contents/layouts/org.kde.plasma.desktop-layout.js` (floating glass dock, Phase A4 — not yet boot-tested). Default via `/etc/xdg/kdeglobals` (`LookAndFeelPackage=org.vyra.desktop`). |
| Floating glass dock | IN PROGRESS | Layout.js only (see §1). Not yet verified in a live session. |
| Wallpaper packages | VERIFIED (in image) | See §1. |
| Lock screen | VERIFIED | SDDM `vyra` theme + `kscreenlockerrc` pointing at the 03 lock art. Run-23/24 lock screens PASS (03 art, live clock/date). |
| VYRA STORE app | NOT STARTED | Catalogue JSON only (§1). `plasma-discover` 6.8.3 is installed and is the only store UI. Discover featured list is configured (`featuredurlrc` → repo-hosted JSON) but **never loaded in a boot test** (guest has no working HTTPS in this VM — mechanism configured, unverified on a real network). |
| VYRA ARENA | NOT STARTED | See §1. |
| Installer checklist / stage tracker | NOT STARTED | See §1. |
| VFM Link / VFM Flash | NOT STARTED | See §1. |
| Icons / logo | IMPLEMENTED (Phase A4) | Vyra gold-V icon set, 11 sizes (16–512) + transparent 1024 master (`vyra-branding/icons/`), installed into hicolor under `vyra`, `fedora-logo-icon`, `org.fedoraproject.AnacondaInstaller`, `start-here`, `anaconda`. Pushed `1a4097a` (text) + `e2bd11a` (12 icon PNGs, uploaded via browser and API-verified 2026-11-26 ~23:45 EST — all 12 files present in `vyra-branding/icons/` with matching sizes). The logo mark itself is a draft; the owner has not yet approved it for the GitHub profile picture (a separate decision). |
| Fonts | NOT STARTED | Bebas Neue / Antonio / Inter / JetBrains Mono are specified in the brand tokens but are NOT installed and NOT supplied. Native UI text falls back to system fonts. |

## 9. Existing VYRA SHIELD implementation — NOT STARTED

**No VYRA SHIELD subsystem exists.** The only mentions are:
- `docs/APPLICATION_MANIFEST.md:20` — "VFM apps (… Restore, Shield, …): Phases 3–6 — NOT BUILT".
- `docs/ISO_SPLIT_PACKS.md` — "Vyra Verified Boot" and "self-healing" as flagship *ideas* (ArcaneOS-inspired, clean-room): Secure Boot + TPM2-sealed LUKS + measured boot with a visible integrity check; staged updates. These are design notes, not code.

What security **does** exist (Fedora/bootc defaults, not a Vyra subsystem):
- SELinux enforcing (`selinux-policy-targeted-45.24-1.fc45` in image; the Containerfile explicitly keeps it enabled).
- `firewalld-2.5.2` enabled.
- bootc immutable `/usr` (image-based, atomic updates + rollback).
- LUKS2 via `cryptsetup-2.8.8` (available; LUKS2 partitioning choices are Phase 7 work, must require explicit user confirmation).
- `fwupd-2.1.10` (firmware updates).
- No Secure Boot / TPM feature is disabled by the scaffold. Secure Boot itself is not configured/verified in this project (the ISO is EFI-only; the shim/grub are Fedora-signed via `efi_dir=fedora`).

**Gap for §9 of the directive:** device permission controls, application-specific input permissions, restricted HID access, driver integrity checks, kernel module validation, executable isolation, security event logging, privilege separation, and signed updates are all NOT STARTED. The directive's "do not disable SELinux / do not install unsigned kernel modules automatically / do not run compat environments as root" constraints are compatible with the existing defaults, but they are constraints, not an implemented SHIELD.

## 10. Existing VYRA RESTORE implementation — NOT STARTED

**No VYRA RESTORE subsystem exists.** The only mention is `docs/APPLICATION_MANIFEST.md:20` ("Restore … Phases 3–6 — NOT BUILT").

What recovery **does** exist (inherent, not a Vyra product):
- bootc rollback (`bootc switch` / `bootc rollback`) — atomic image-based updates with rollback to the previous deployment. This is the mechanism the ISO split design relies on ("rollback included" for packs).
- BTRFS (`btrfs-progs-7.1-1.fc45`) with `zstd:1` compression in the Anaconda profile — but no BTRFS snapshot schedule or snapshot-based restore is configured.
- No restore app, no application-environment backup/recovery, no controller-profile backup, no system-recovery UI.

**Gap for §15F:** application environments, controller profiles, and failed-compat-update recovery are all NOT STARTED.

## 11. Existing VFM/44 services — NOT STARTED

No Base44 integration, no VFM service, and no "Command Center" exists in the OS or the repo. The only references are names, not implementations: `README.md:24` lists "Base44 Command Center" as a future phase gate; `docs/PHASE_1_REPORT_2026-11-24.md` mentions "VFM/44 OS" only as the project's old name (rename note); `vyra-design/ONE_TO_ONE_REPLICA_PLAN.md` and `vyra-design/mood-board/README.md` name "VFM Link" (device sync hub) and "VFM Flash" (USB installer flow) as design-target features with no code. The Master Directive's rule is "Base44 Command Center only *after* a bootable system exists" — the system is now bootable, but no Command Center has been built. This is out of scope for the compatibility work except as a consumer of the compatibility/inventory data.

## 12. Existing hardware detection functionality — IMPLEMENTED (discovery only)

| Item | State | Evidence |
|---|---|---|
| hardware-report.py / .sh | IMPLEMENTED | `scripts/hardware-report.py` + `scripts/hardware-report.sh`, shipped in-image at `/usr/share/vyra/hardware-report.{sh,py}` (Containerfile). Reads `/proc`, `/sys`, `lscpu`/`lspci`/`lsblk`; writes JSON; classifies performance (ENTRY / STANDARD / PERFORMANCE) and storage (32GB–1TB classes). Discovery only — explicitly "not a certification". |
| Hardware matrix | IMPLEMENTED (empty) | `docs/HARDWARE_MATRIX.md` — HP Victus (exact SKU pending) and entry-level i3 are both UNTESTED across every column (CPU, GPU, Wi-Fi, audio, suspend/resume, Arena). No device has been certified. |
| Physical device validation | NOT STARTED | No physical controller, keyboard, mouse, remote, or peripheral has been tested against the image. The run-11/23/24 boot tests used a QEMU virtio-gpu + usb-tablet (emulated). An emulated controller test is not a physical compatibility test (directive §14). |
| Controller detection | NOT STARTED (Vyra-specific) | The kernel + udev detect HID devices natively; there is no Vyra controller database, no mapping, no calibration, and no device-profile persistence. |

## 13. Existing application installation infrastructure — IMPLEMENTED (partial)

| Item | State | Evidence |
|---|---|---|
| dnf / RPM | IMPLEMENTED | dnf5 in image; Fedora 45 repos. `$releasever` depends on `VERSION_ID=45` (deliberately kept in os-release). |
| Flatpak | IMPLEMENTED (partial) | `flatpak-1.19.0` + `flatpak-selinux` in image. **Flathub remote is NOT configured in the image** (no `flatpak remote-add` in the Containerfile or `configure_iso.sh`) — the Store catalogue is 109/120 Flathub apps, so the catalogue's apps are not installable until a remote is added. This is a gap to close in Priority 2. |
| AppImage | NOT STARTED | No AppImage support configured (no `appimaged`, no FUSE tooling in the image). AppImages need FUSE; not verified on the image. |
| plasma-discover | IMPLEMENTED | `plasma-discover-6.8.3` installed; `featuredurlrc` → repo-hosted `featured.json`. Featured list never loaded in a boot test (no HTTPS in the VM). Discover cannot be skinned into the VYRA STORE layout — a new Qt/QML Store app is required (replica plan label 2). |
| Store catalogue | IMPLEMENTED (data only) | See §1. 120 apps, verified against Flathub API + Fedora package source API (2026-11-26). Vendor browser RPMs (Chrome/Edge/Vivaldi/Opera) were not individually re-verified. |
| Wine / Proton / compat | NOT STARTED | None in the image (see §14). |

## 14. Existing networking and Bluetooth services — IMPLEMENTED (base)

| Item | State | Evidence |
|---|---|---|
| NetworkManager | IMPLEMENTED | `NetworkManager-1.58.1-3.fc45` + `NetworkManager-wifi`, `NetworkManager-bluetooth`, `NetworkManager-tui`. Enabled via `systemctl enable NetworkManager.service`. |
| BlueZ | IMPLEMENTED | `bluez-5.88-1.fc45` + `bluez-libs`, `NetworkManager-bluetooth`. Enabled via `systemctl enable bluetooth.service`. No controller-specific Bluetooth profiles; pairing is via KDE's Bluetooth settings only. |
| PipeWire / WirePlumber | IMPLEMENTED | `pipewire-1.6.11` (+alsa, +pulseaudio, +jack), `wireplumber-0.5.19`. Audio for Bluetooth headsets is via the standard PipeWire Bluetooth support. |
| firewalld | IMPLEMENTED | `firewalld-2.5.2`, enabled. |
| Wi-Fi / network in live session | UNVERIFIED | Wi-Fi/network from the desktop was not exercised in the boot tests (guest has no working HTTPS in this VM). The services are installed and enabled; live-session networking is unverified. |

## 15. Existing input-device handling — IMPLEMENTED (base, Fedora/Plasma defaults)

| Item | State | Evidence |
|---|---|---|
| libinput / evdev | IMPLEMENTED | §5. Wayland session uses libinput natively; no custom configuration. |
| SDL | IMPLEMENTED | §5. SDL3 + sdl2-compat. No GameController mapping database shipped. |
| Kernel HID / joystick | IMPLEMENTED (base) / UNVERIFIED (specifics) | Stock Fedora kernel-modules; specific controller drivers (xpad, hid-playstation, hid-nintendo) not confirmed against the file list (see §5). |
| udev rules | NOT STARTED | None. |
| Controller mapping / calibration | NOT STARTED | No mapping engine, no calibration tool, no per-game profiles, no profile persistence. |
| Keyboard / mouse config | IMPLEMENTED (Plasma defaults) | KDE System Settings (keyboard layouts, mouse sensitivity, etc.) — stock Plasma, no Vyra customization. No macro profiles, no DPI/polling-rate controls beyond what Plasma exposes. |
| Remote controls / HDMI-CEC / IR | NOT STARTED | No remote-control support, no CEC library, no IR receiver handling. |
| Accessibility input | NOT STARTED (Vyra-specific) | Stock Plasma/KDE accessibility only (no Vyra accessibility device support). KDE's built-in accessibility is present by default; it was not tested. |
| Drawing tablets / styluses | NOT STARTED (Vyra-specific) | No tablet configuration beyond what libinput/Plasma does by default. Not tested. |

## 16. Windows / macOS compatibility — availability in Fedora 45 (verified 2026-11-26)

Checked against `src.fedoraproject.org` (Fedora RPM exists = 200) and the Flathub appstream API (200). This determines the install route for each item in directive §3.

| Component | Fedora 45 RPM | Flathub | RPM Fusion / other | In the Vyra image? |
|---|---|---|---|---|
| Wine Stable (`wine`) | YES (200) | — | — | NO |
| Winetricks (`winetricks`) | YES (200) | — | — | NO |
| Bottles | YES (200) | YES `com.usebottles.bottles` (200) | — | NO |
| Lutris | YES (200) | YES `net.lutris.Lutris` (200) | — | NO |
| Heroic Games Launcher | NO (404) | YES `com.heroicgameslauncher.hgl` (200) | — | NO |
| Gamescope (`gamescope`) | YES (200) | — | — | NO |
| MangoHud (`mangohud`) | YES (200) | — | — | NO |
| DXVK | NO (404) | — | Ships inside Proton/Steam; `dxvk-native` IS in Fedora (200) for native builds | NO |
| VKD3D-Proton (`vkd3d`) | YES (200) | — | VKD3D-Proton itself ships inside Proton/Steam | NO |
| Steam | NO (404) | YES `com.valvesoftware.Steam` (200) | RPM Fusion nonfree (repo reachable; steam is the standard RPM Fusion package) | NO |
| Proton | NO (404) | — | Ships inside Steam (Flathub or RPM Fusion) | NO |
| ProtonUp-Qt | NO (404) | — | — | NO |
| Darling | NO (404) | NO | No Fedora package; build from source only; experimental | NO |
| FEX (`fex`) | YES (200) | — | — | NO |
| Box64 (`box64`) | YES (200) | — | — | NO |
| Box86 (`box86`) | NO (404) | — | — | NO |
| Cider | NO | NO | Cider is a macOS application, not a Linux compatibility layer — its role on Linux is unclear; treat as DEFERRED pending investigation, not as a Linux compat component. | NO |

**Reading:** the Windows stack is mostly one `dnf install` away (Wine, Bottles, Lutris, Gamescope, MangoHud, VKD3D, Winetricks are Fedora RPMs); Heroic and Steam/Proton come via Flathub (which needs the remote configured first, §13). Darling is the outlier: no Fedora package, source-only, experimental, and its macOS GUI support on Linux is limited — it must be isolated and labelled experimental, per directive §3.2. Proton is not a standalone package; it arrives with Steam.

## 17. What is NOT in the repo (summary)

**Mobile / AOSP:** no AOSP source, no Android build, no mobile kernel, no mobile image, no ARM64 build, no ARM64 CI job, no handheld support. Only design targets + a web prototype. (See §2.)

**VYRA SHIELD:** no code, no config, no service, no UI. Only the name in two docs. The security present is Fedora/bootc defaults (SELinux enforcing, firewalld, immutable `/usr`, LUKS2 available, fwupd). (See §9.)

**VYRA RESTORE:** no code, no app, no UI. Only the name in one doc. The recovery present is bootc's inherent rollback + BTRFS (no snapshot schedule). (See §10.)

**VFM/44 services:** nothing. No Base44 integration, no Command Center, no VFM service. (See §11.)

**Compat stack:** no Wine, Proton, DXVK, VKD3D, Gamescope, MangoHud, Lutris, Bottles, Heroic, Steam, Darling, FEX, Box64 in the image or the repo. (See §14/§16.)

**Input management:** no udev rules, no controller database, no mapping engine, no calibration tool, no input manager app, no device profiles, no remote-control support, no HDMI-CEC/IR handling. (See §15.)

**Store / Arena apps:** catalogue JSON only; no Store app, no Arena app, no installer checklist app, no VFM Link/Flash. (See §1/§8.)

## 18. Audit status table (directive §18 labels)

| Area | Status |
|---|---|
| Desktop foundation (Fedora bootc 45 + Plasma 6.8.3) | VERIFIED (boot-tested, runs 11/23/24) |
| Live ISO (Titanoboa) + installer (Anaconda GTK) | TESTING (ISO builds + boots; installer GUI window never appears under TCG — retest on hardware/KVM) |
| Dark scheme / black wallpaper default | IN PROGRESS (root cause found + fixed in Phase A4; not yet boot-tested) |
| Floating glass dock | IN PROGRESS (layout.js written; not yet boot-tested) |
| Plymouth Vyra theme | TESTING (installed + set; does not render — initramfs defect) |
| SDDM Vyra theme | VERIFIED (test-mode PASS; wordmark gap open) |
| Wallpaper packages + Store catalogue data | VERIFIED (in run-24 image) |
| VYRA STORE app / VYRA ARENA / installer checklist | NOT STARTED |
| VYRA COMPAT (Wine/Proton/etc.) | NOT STARTED |
| VYRA MAC COMPAT (Darling) | NOT STARTED |
| VYRA INPUT / VYRA REMOTE / input manager | NOT STARTED |
| VYRA SHIELD | NOT STARTED |
| VYRA RESTORE | NOT STARTED |
| VFM/44 services | NOT STARTED |
| Mobile / AOSP / ARM64 | NOT STARTED |
| Hardware detection (discovery) | IMPLEMENTED (discovery only; no certification) |
| Physical device validation | NOT STARTED |
| ISO split / packs repo | NOT STARTED (`vyra-os-packs` empty) |

## 19. Sources used for this audit

- `Containerfile` (300 lines, read in full), `config/bootc-image-builder.toml`, `.github/workflows/build.yml` (254 lines, read in full), `installer/Containerfile.live`, `installer/iso.yaml`, `iso_files/configure_iso.sh`, `iso_files/vyra.conf`.
- `artifacts/vyra-os-0.1.0-dev-packages.txt` (1,347 packages — the authoritative in-image package list for Phase 1; run-24 adds plymouth plugins, sddm-breeze, plasma-discover, kf6-kconfig).
- `docs/APPLICATION_MANIFEST.md`, `docs/DEPENDENCIES.md`, `docs/HARDWARE_MATRIX.md`, `docs/ISO_SPLIT_PACKS.md`, `docs/PHASE_1_REPORT_2026-11-24.md`, `docs/PHASE_2_REPORT_2026-11-24.md`, `docs/INSTALL_DEEP_DIVE_2026-11-26.md` (referenced).
- `vyra-design/ONE_TO_ONE_REPLICA_PLAN.md`, `vyra-design/VYRA_UI_IDENTITY_DESIGN.md`, `vyra-branding/store/catalogue.json` (120 apps).
- `scripts/hardware-report.py`, `scripts/hardware-report.sh`.
- GitHub API (2026-11-26): run #24 status + artifacts; `vyra-os-packs` empty (409 "Git Repository is empty").
- `src.fedoraproject.org` API + Flathub appstream API (2026-11-26) for §16.
- Run-24 boot test: IN PROGRESS at audit time; interim findings (wallpapers in image, identity PASS, Plymouth stock spinner, light theme, KRunner transient failure) are from the live test and will be finalised in `first-run/WALKTHROUGH.md`. Nothing in this audit claims a run-24 boot-test pass.
