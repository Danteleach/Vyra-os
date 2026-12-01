# VYRA COMPAT — Implementation Record (Priority 2 + opt-in Priority 4)

**Date:** 2026-11-30. **Branch:** `visual-assets-batch-01`. **Directive:**
`VYRA-OS-Compatibility-Directive-SOURCE.md` (owner, 2026-11-26).
**Audit:** `docs/COMPATIBILITY_AUDIT.md` (Priority 1, complete 2026-11-26).
**Register:** `docs/BUILD_CHANGE_REGISTER.md` (updated this change).

## What was missing (confirmed, not assumed)

The Priority 1 audit found NO compatibility layer in the image: no Wine,
Proton, DXVK, VKD3D, Gamescope, MangoHud, Lutris, Bottles, Heroic, Steam,
Darling, FEX or Box64 in the 1,347-package image, and no VYRA COMPAT
manager of any kind. Everything the directive names was NOT STARTED.

## What this change implements

**Priority 2 — VYRA COMPAT management foundation (IMPLEMENTED):**

- `scripts/vyra-compat.py` — the manager CLI, shipped in-image at
  `/usr/share/vyra/vyra-compat.py`. Python 3, stdlib only. It:
  - Detects an executable's type and architecture from magic bytes
    (PE x86-64 / i386 / ARM64, MSI, Mach-O, ELF, AppImage, script) —
    never executes the file to detect it.
  - Recommends a native Linux build FIRST (directive §3.3): it searches
    the VYRA STORE catalogue (`/usr/share/vyra/store/catalogue.json`),
    installed Flatpaks, and PATH before routing anything to Wine/Proton.
    `run` refuses to use a compatibility layer when a native build exists
    unless `--force-compat` is given.
  - Manages per-app profiles (`~/.local/share/vyra/compat/profiles/`)
    and compatibility reports (`~/.local/share/vyra/compat/reports/`) —
    user data, never the immutable image (directive §11).
  - Refuses to run as root (directive §9: compat environments never run
    as root).
  - `status / detect / engines / install / run / profile / report / test /
    --menu` subcommands. `--menu` is the interactive text menu the
    desktop entry opens.
- `scripts/vyra-compat/config.json` — engine definitions (all five Flathub
  IDs verified 200 via the Flathub appstream API, 2026-11-30: Bottles
  `com.usebottles.bottles`, Lutris `net.lutris.Lutris`, Heroic
  `com.heroicgameslauncher.hgl`, Steam `com.valvesoftware.Steam`,
  ProtonUp-Qt `net.davidotek.pupgui2` — the last one confirms the
  register's "verify before adding" condition), default bottle
  (`Vyra-Apps`, gaming environment), default launch env
  (`DXVK_HUD=0`, `WINEDEBUG=-all`).
- `scripts/compat-test.py` — the live-system test harness (directive §14
  software tests): detection fixtures (header-only, never executed),
  native-first catalogue lookup, profile round-trip, report writing.
  Engine install state is REPORTED, not failed — engines install on
  demand. **Harness result on a dev host, 2026-11-30: 15 checks, 0 failed
  (3 info: no engines installed, Flathub remote absent off-image,
  libfuse.so.2 absent off-image).** The harness must be re-run on the
  booted run-28 image, where the remote and fuse-libs are present.
- `vyra-branding/applications/org.vyra.compat.desktop` — "Vyra
  Compatibility Center" launcher (Konsole + `vyra-compat.py --menu`).

**Opt-in Priority 4 (IMPLEMENTED as on-demand delivery):**

- Flathub remote configured in the image (`flatpak remote-add
  --if-not-exists flathub ...`, Containerfile, with a build guard). The
  Store catalogue is 109/120 Flathub apps; none was installable until a
  remote existed. A remote is config only — it does not grow the ISO.
- `fuse-libs` added to the image (Containerfile dnf). The image already
  shipped fuse3, but type-2 AppImages need libfuse.so.2; `fuse-libs` is
  in the Fedora 45 repo (verified against the F45 primary repodata,
  2026-11-30). Tiny (~100 KB).
- Engine launch paths, verified against upstream docs 2026-11-30:
  Bottles `flatpak run --command=bottles-cli com.usebottles.bottles run
  -b <bottle> -e <exe>` (bottle auto-created on first use, `--dxvk
  --vkd3d`, with fallback to plain creation); Lutris
  `lutris:rungame/<slug>` / `lutris:rungameid/<id>` for registered games;
  Steam `steam://rungameid/<id>`; Heroic `heroic://launch/<appName>`.
  Profile env vars reach the engine via `flatpak run --env=`.
  Caveats are reported, not hidden: Bottles runs sandboxed, so an .exe
  outside the user's home may not be visible to it (the manager prints
  the `flatpak override --filesystem=` fix); Lutris/Steam/Heroic launch
  games already registered in their libraries (the manager tells the
  user how to add them).

## Delivery-route decision (the size question)

The register's "Size tension" note said: do not start Priority 4 into the
core image until the owner picks packs / opt-in / accept a ~5–7 GiB Part 1.
This fraction implements the **opt-in** route: nothing is baked in, so the
core ISO stays ~3.02 GiB (plus ~100 KB of fuse-libs and a few KB of text).
Wine arrives as a Bottles/Lutris runner downloaded on demand into user
data; Proton arrives with Steam; DXVK/VKD3D arrive inside those runners.
That choice is reversible — the manager can gain a pack-install path later
if the owner picks packs, and no baked-in engine has to be removed.

Deliberately NOT in the image (the manager reports each honestly):
- System Wine RPM, Bottles/Lutris/Steam/Heroic binaries, ProtonUp-Qt.
- Gamescope / MangoHud — need the image or a pack.
- Darling — experimental, uninstalled, never presented as working
  (directive §3.2). A Mach-O file is detected and reported as
  "cannot run on Vyra OS today".
- `vkd3d` RPM — no native VKD3D use identified; it ships inside Proton.

## Files changed (this change)

- `Containerfile` — VYRA COMPAT RUN block (COPYs + dnf fuse-libs +
  Flathub remote + guards + syntax check).
- `scripts/vyra-compat.py` (new), `scripts/vyra-compat/config.json` (new),
  `scripts/compat-test.py` (new),
  `vyra-branding/applications/org.vyra.compat.desktop` (new).
- `docs/BUILD_CHANGE_REGISTER.md` — rows updated (see below).
- This file (local-only implementation record).

## Register rows updated

- §A manager / discovery / reporting+profiles: NOT STARTED → IMPLEMENTED
  (CLI + config; the Qt/QML Compatibility Center app is still NOT STARTED).
- §H Flathub remote: NOT STARTED → IMPLEMENTED.
- §H AppImage: NOT STARTED → IMPLEMENTED (fuse-libs; AppImage runs natively).
- §B ProtonUp-Qt: route CONFIRMED (Flathub `net.davidotek.pupgui2`, 200),
  delivered opt-in, not baked in.
- §B Wine / Bottles / Lutris / Heroic / Steam / Gamescope / MangoHud /
  DXVK / VKD3D as core-image installs: remain NOT STARTED — superseded by
  the opt-in delivery for this fraction, not by a baked-in install.
- §H ISO budget: the owner accepted ~3.02 GiB as Part 1 on 2026-11-27; this
  fraction adds ~nothing, so no new size decision was needed. The
  packs-vs-baked-in question stays open for any future baked-in engine.

## Status (directive §18 labels)

| Area | Status |
|---|---|
| VYRA COMPAT manager (CLI + config + profiles + reports) | IMPLEMENTED |
| Native-first discovery (catalogue + Flatpak + PATH) | IMPLEMENTED |
| Flathub remote in the image | IMPLEMENTED |
| AppImage runtime (fuse-libs) | IMPLEMENTED |
| On-demand engine install (Bottles/Lutris/Heroic/Steam/ProtonUp-Qt) | IMPLEMENTED |
| Engine launch paths (Bottles/Lutris/Steam/Heroic) | IMPLEMENTED (syntax verified; live-launch verification pending) |
| Compatibility Center Qt/QML app | NOT STARTED |
| Baked-in engines (Wine/Steam/Proton in the core image) | NOT STARTED (opt-in chosen; reversible) |
| Gamescope / MangoHud | NOT STARTED (image/pack) |
| VYRA MAC COMPAT (Darling) | IMPLEMENTED 2026-11-30 (manager + fallback build path; Flatpak route N/A — see below; live Darling run still UNVERIFIED) |
| VYRA INPUT (Priority 3) | NOT STARTED — next goal after this fraction |
| VYRA REMOTE / SHIELD / RESTORE / ARM64 | NOT STARTED |

## Darling (macOS) — added 2026-11-30 (owner order: integrate with a fallback, same execution as Windows, Flatpak distribution)

**The Flatpak route does not exist.** Verified 2026-11-30 before writing
any code: the full Flathub appstream collection contains zero "darling"
entries, and the appstream lookup for id `darling` 404s. A Darling Flatpak
was attempted by the Darling team in 2022 (Flathub Discourse #2298,
manifest `org.darlinghq.Darling`, runtime 21.08) and stalled: Darling needs
mount + PID namespaces (overlayfs for its DPREFIX prefixes) that Flatpak
does not grant, and it never landed on Flathub. The Darling team says
running Darling inside Flatpak is a future goal. No Fedora 45 package
either (src.fedoraproject.org/rpms/darling 404). So the Flatpak
distribution the owner asked for cannot be used — the fallback below is
the distribution route, not a consolation prize: rootless Podman grants
exactly the user namespaces Flatpak cannot.

**Fallback design (mirrors the Windows execution):**
- `scripts/vyra-darling-setup.sh` — `status | build | install | verify |
  uninstall`, plus `--dry-run`. Rootless Podman container, Fedora 45 base
  (same base as Vyra OS, so staged binaries link against the same library
  versions the host ships), exact Fedora 45 build deps from
  docs.darlinghq.org, `git clone --recursive darlinghq/darling`, cmake +
  make, `make install DESTDIR=~/.local/share/vyra/darling`. Refuses root
  (directive §9). Checks ≥4 GB RAM (docs minimum) and ≥10 GB free disk
  before starting. Build takes up to ~1 hour; the dep layer is cached.
- **No kernel module, ever.** Upstream dropped the Linux kernel module
  requirement in 2022 (Darling progress report Q2 2023), but the DEB
  releases still ship darling-dkms and their notes say to install both —
  the sources disagree, so Vyra installs neither (directive §9: no
  unverified kernel modules). The staged Darling runs without a module;
  verified scope is CLI tools and `darling shell`. GUI macOS apps are
  UNVERIFIED.
- **x86-64 only.** Upstream Darling supports 64-bit x86 Linux only; the
  manager honestly refuses ARM64 Mach-O (the ARM64 work lives in the
  separate VibeDarling fork, which Vyra does not use).
- **Manager changes** (`scripts/vyra-compat.py` + `config.json`): `darling`
  is a sixth engine (flathub_id null, install_method container-build);
  `vyra-compat install darling` runs the fallback builder; `detect` routes
  Mach-O x86-64 to darling when staged, otherwise "unavailable" with the
  install hint; ARM64 is refused; `run` resolves .app bundles to their
  Contents/MacOS executable and launches `darling <exe>`; `status`/`engines`
  report staged state + `darling_flatpak_available: false`.
- **Verification (dev host, as user `nobody`, 2026-11-30): harness 21/21
  PASS** (was 15/15) — new checks: x86-64 Mach-O without install →
  unavailable + install hint; ARM64 → unavailable (x86-64 only); x86-64
  with a fake staged Darling → route darling; setup `--dry-run` prints the
  container build plan (podman + Fedora 45 deps + "NO kernel module").
  End-to-end `run` against the fake staged binary launches it. A REAL
  Darling build was NOT run here (up to ~1h, needs network + podman) and
  no macOS app has been launched — that is run-29 boot-test work.
- **This lands in run 29, NOT run 28** (run 28 was triggered before this
  work). The run-28 5-minute test will exercise the Windows manager, not
  Darling.

## What is NOT verified yet

- Nothing here has run on the Vyra image yet. The manager + harness are
  verified on a dev host only (21/21 harness checks, 2026-11-30). Live
  verification needs run 28: boot the image, run `compat-test.py`, install Bottles
  from Flathub, launch a real .exe, and record the result. Run 28 started
  2026-11-30 21:33 EST (run 46562012997); the 5-minute boot test runs when
  it finishes. Darling's live verification (real container build + a CLI
  macOS binary + `darling shell`) needs run 29, which will include this
  Darling integration.
- No physical controller or game has been tested (Priority 3/9 work).
- The Bottles `--dxvk --vkd3d` bottle-creation flags are documented in a
  Nov 2026 source; if they fail on the live image the manager falls back
  to plain creation and reports it.

## Next

1. Run 28 (started 2026-11-30 21:33 EST) → boot test → `compat-test.py` on the
   live image → install Bottles → launch a real Windows .exe → record.
2. Run 29 → Darling live verification: `vyra-compat install darling`
   (container build, up to ~1h) → `darling shell` smoke test → run a CLI
   macOS binary → attempt a GUI app and document the result honestly.
3. Priority 3 — VYRA INPUT base (udev rules, SDL gamecontrollerdb,
   device detection/classification; the 15-screen manager app after that).
4. Qt/QML Compatibility Center app (replaces the Konsole menu as the
   launcher UI).
5. Priority 5 VYRA REMOTE, Priority 7 ARM64/FEX/Box64, Priority 9 physical validation.
