# Vyra OS 0.1.0-dev — First-Run Walkthrough Plan

Prepared 2026-11-25 (evening, EST) at the owner's request in the Coby side chat
(2026-11-26T01:20:43Z): "record the first run of the OS? Complete a complete
walkthrough first of all it's features and settings menus. Open each app and
close them to see if they function."

Status at preparation time: run #8 built the ISO `vyra-os-0.1.0-dev-iso`
(3.2 GB, artifact expires Dec 2, 2026, 18:04 EST). The download was started
by the owner signing in himself in the live browser; landing here is
UNCONFIRMED. Nothing has been verified or boot-tested yet. This plan is the
checklist for once the ISO lands — it does not claim any result.

Timing (from Coby's reply, 2026-11-26T01:21:22Z): verify 5–10 min, first
boot 10–20 min in emulation (no hardware acceleration here), so roughly
30–60 min after the download finishes to have the ISO verified and booted
to the desktop. The full walkthrough takes hours in emulation — do it in
stages and hand over the record as it builds: Stage 1 first boot + desktop,
Stage 2 settings, Stage 3 apps. Screenshot at each step.

## How to record

- One row per item: PASS / FAIL / NOT PRESENT, plus a screenshot and one
  line of what was actually seen (not what was expected).
- "NOT PRESENT" is a valid result, not a failure, where the manifest says
  the app is not in 0.1 — see §4.
- Stop condition per stage: if the desktop never appears, record the last
  boot marker from the serial log and stop — do not keep re-running the
  same boot. If an app crashes on open, screenshot, close it, record it,
  move on.
- Tools already in the repo: `workspace/vyra-os/verify-iso.sh <iso>`
  (size, SHA256, ISO 9660 structure — bootability is NOT proven by this)
  and `workspace/vyra-os/boot-test-qemu.sh <iso>` (TCG, 4G RAM, 2 vCPU,
  serial log; 600s default, use 900+ for a full live boot).

## Stage 0 — Verify (before any boot)

- [ ] ISO file present, size ~3.2 GB
- [ ] `verify-iso.sh` passes (file type, size, SHA256, ISO 9660 readable)
- [ ] Record SHA256

## Stage 1 — First boot + desktop

- [ ] QEMU boots from the ISO, no kernel panic in the serial log
- [ ] Boot markers seen: "Linux version", "Reached target", "anaconda" /
      installer, "Vyra" (record which actually appear)
- [ ] Live environment / installer screen appears (screenshot)
- [ ] SDDM login screen appears (sddm 0.21.0 is in the image)
- [ ] Log in, Plasma 6.8.3 desktop appears (Wayland) — wallpaper, panel,
      application launcher (screenshot)
- [ ] Desktop is usable: open the launcher, move/resize a window, check
      the clock / system tray renders

## Stage 2 — Settings menus (open each, then close)

System Settings is in the image (`plasma-systemsettings` 6.8.3). Open each
section, confirm it renders and closes cleanly; record any section that
fails to open or shows an error. Expected sections to cover, as they exist
in Plasma 6.8 — record the actual list seen, don't force this list:

- [ ] Appearance (Global Theme, Plasma Style, Colours, Fonts — note: full
      Vyra look is Part 3 Aesthetics, NOT in 0.1; Fedora look-and-feel is
      what ships)
- [ ] Workspace Behaviour, Window Management, Shortcuts
- [ ] Network (NetworkManager — check Wi-Fi/Ethernet status shown; in
      QEMU with `-net none` expect no network, record that, don't fail it)
- [ ] Bluetooth (BlueZ present; expect no adapter in QEMU)
- [ ] Audio (PipeWire + WirePlumber present; check output device listed)
- [ ] Power Management (powerdevil present)
- [ ] Users, About this System (check it reports Fedora 45, Plasma 6.8.3)
- [ ] Firewall (firewalld present — check status shown)
- [ ] Firmware / updates area if present (fwupd present)

## Stage 3 — Apps: open each, confirm it functions, close it

Only the apps below are in the 0.1.0-dev image per the package list
(`artifacts/vyra-os-0.1.0-dev-packages.txt`, 1,347 packages) and the
Application Manifest. Check the launcher first and record the ACTUAL app
list — if an app below is missing from the launcher, record NOT PRESENT
rather than hunting for it.

- [ ] Dolphin 26.08.3 — opens, shows home folder, navigate to a folder, close
- [ ] Konsole 26.08.3 — opens, run a simple command (e.g. `ls`), close
- [ ] System Settings — covered in Stage 2
- [ ] Any other launcher app found — open, note what it is, close

## §4 — What is NOT in 0.1 (do not test for these, do not fail them)

Per `docs/APPLICATION_MANIFEST.md`, these are later phases — NOT INSTALLED
in 0.1.0-dev. Their absence is expected:

- Firefox, Thunderbird, LibreOffice, Okular
- GIMP, Krita, Inkscape, Kdenlive, Audacity, OBS, Blender, Ardour
- Steam, Heroic, Lutris, Gamescope, MangoHud, ProtonUp-Qt, Bottles
- All VFM apps (Notes, Calendar, Files, Control, Update, Restore, Shield,
  Store, Play, Link, Sync, Studio) and Arena
- Vyra Verified Boot, Vyra Game Space, customisation hub (flagship ideas,
  not built), Vyra Pack tool, Part 2 Performance / Part 3 Aesthetics packs

## Stage 4 — Hand-over record

- [ ] Per-stage PASS/FAIL/NOT PRESENT table with screenshots
- [ ] Serial/boot log saved
- [ ] One-line verdict per stage: what booted, what opened, what didn't
- [ ] Anything that failed, with the exact message seen — no guessing at
      cause until the log is read

## Sources

- Owner request: Coby side chat, 2026-11-26T01:20:43Z
- Timing: Coby reply, 2026-11-26T01:21:22Z
- ISO: run #8, `vyra-os-0.1.0-dev-iso`, 3.2 GB, expires Dec 2, 2026 18:04 EST
- App scope: `docs/APPLICATION_MANIFEST.md`,
  `artifacts/vyra-os-0.1.0-dev-packages.txt` (1,347 packages, plasma-desktop
  6.8.3, dolphin/konsole 26.08.3, sddm 0.21.0, plasma-systemsettings 6.8.3)
- Verify/boot tools: `workspace/vyra-os/verify-iso.sh`,
  `workspace/vyra-os/boot-test-qemu.sh`
