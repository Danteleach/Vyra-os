# VYRA RAM EXPANSION — Phase 1 Discovery + Design

**Date:** 2026-11-27
**Directive:** `~/workspace/vyra-os/VYRA-RAM-EXPANSION-Directive-SOURCE.md` (Master Execution Directive — VYRA RAM EXPANSION: Adaptive Physical-to-Virtual Memory Expansion, owner, VFM Studios, 2026-11-27 00:21 EST)
**Phase:** PHASE 1 — DISCOVERY + DESIGN (of the directive's implementation)
**Status:** DESIGN (this document). Every finding below is a Phase 1 audit/design record, not an implementation. Nothing in this document is built yet.
**Scope:** Research + documentation only. No code was changed, nothing was pushed, no VM was touched.

## Naming

- **VYRA RAM EXPANSION** — the subsystem. Adaptive physical-to-virtual memory expansion for Vyra OS.
- **The multiplier** — the user-facing virtual-RAM multiplier (1× / 2× / 3×), set in Settings → RAM Expansion. 2× is the default (directive §1 core requirement). The multiplier is the target for **disk-backed** virtual memory only; ZRAM is a separate tier with its own sizing and is never counted toward the multiplier target.
- **VYRA RESOURCE INTELLIGENCE** — the future broader feature (directive §12) that RAM Expansion becomes the first component of. Not built in this phase.

---

## 1. Headline findings

1. **Vyra OS today almost certainly has NO swap at all — no ZRAM and no disk swap.** The evidence is in the package list, not a guess: `zram-generator-1.2.1-6.fc45` IS in the 1,347-package image, but `zram-generator-defaults` is NOT. The defaults package is what ships `/usr/lib/systemd/zram-generator.conf` — the config file without which the generator creates no device at boot. The generator binary is present; the config that turns it on is absent. And the Anaconda profile (`iso_files/vyra.conf`) creates no swap partition or swap file — its default partitioning is `/`, `/home`, `/var`, all Btrfs, no swap. So an installed Vyra system boots with RAM only. **This is package-list evidence, not a runtime verification** — no booted Vyra system has been inspected for `/proc/swaps` in this audit. Phase 2 must confirm it on a live system (`cat /proc/swaps`, `zramctl`), but the package evidence is strong enough to design on: RAM Expansion must CREATE the swap configuration, not merely tune an existing one.
2. **The Fedora-native ZRAM path is `zram-generator` — and it is already in the image.** `zram-generator` (Rust, upstream `systemd/zram-generator`) is the Fedora-packaged generator; `systemd-zram-generator` is the same upstream binary under Debian/Ubuntu's packaging name — there is no separate `systemd-zram-generator` in Fedora. The right choice for Vyra is the already-present `zram-generator`, configured by a Vyra-owned config file. No new ZRAM package is needed.
3. **Btrfs is the binding constraint on disk swap, and it is solvable with one command.** Vyra installs Btrfs with `zstd:1` compression (Anaconda default). A Btrfs swap file must be NOCOW (also NODATASUM, no compression), preallocated (no holes), on a single-device filesystem with a single data profile, and in a subvolume that is never snapshotted. The correct tool is `btrfs filesystem mkswapfile` (btrfs-progs 7.1 is already in the image), which sets all of this in one step. The naive `fallocate` + `mkswap` recipe corrupts Btrfs swap files and must never be used. The swap file must live in a dedicated, never-snapshotted location under `/var` (see §4.3).
4. **bootc dictates where every piece lives, and the design respects it.** Code and units ship in the image (`/usr`, read-only at runtime); the policy config lives in `/etc` (writable, three-way merged across updates); the swap file and runtime state live in `/var` (writable, persists across deployments and rollbacks). The swap file is created at runtime by the service, never shipped in the image — because `/var` content baked into an image is only unpacked at install time and is never re-applied on later deployments. A swap file shipped in the image would silently vanish on the next deployment.
5. **The live session gets ZRAM only — never disk swap.** The live root is a squashfs with a RAM-backed tmpfs overlay. Writing a multi-gigabyte swap file into the live overlay would consume RAM to create fake RAM — the opposite of helpful — and the live session owns no persistent disk. ZRAM, by contrast, is purely in-RAM compression and is exactly what a live session wants. The allocation engine must detect live mode and skip disk provisioning entirely.
6. **The 2× target is a disk-swap target, and ZRAM must never be counted toward it.** The directive's own table (8 GB RAM → 16 GB virtual → 24 GB combined) is RAM + disk swap. ZRAM is a third quantity: a compressed device whose contents live IN RAM. Counting ZRAM's uncompressed size as "additional memory" double-counts the RAM it occupies. §6 defines the exact accounting formula the dashboard and HIVE must use.
7. **Everything the engine needs is already in the image except the engine itself.** `util-linux` (`mkswap`/`swapon`), `btrfs-progs` 7.1 (`mkswapfile`), `zram-generator`, `systemd` 262.1, `udisks2` (disk health via SMART/D-Bus), `nvme-cli`, `python3` 3.15 + `python3-dbus`, `polkit` + `polkit-kde` (privileged dashboard actions), `upower` are all present. Missing and needed only as options: `systemd-oomd` (not installed — the Fedora-native OOM guard, a Phase 2 evaluation) and `smartmontools` (not installed — not needed, `udisks2` covers SMART).
8. **HIVE integration is a read interface plus a pressure contract, not a rewrite.** HIVE BRAIN needs memory pressure, RAM/ZRAM/swap utilization, and a way to shed load (unload idle models, shrink context, pick smaller quantized models). RAM Expansion publishes a machine-readable status file HIVE reads; HIVE never manages swap itself. The two subsystems share the hardware detector (`hardware-report.py`, extended — not duplicated) and the same size-budget reality (models must not be baked into Part 1).
9. **The dashboard lives at Settings → RAM Expansion, with a 1×/2×/3× multiplier (owner direction, 2026-11-27 00:23 EST).** 2× is the default. The multiplier is the disk-swap target (multiplier × physical RAM), subject to the same storage protection rules. The multiplier and the four profiles are independent axes (size vs behaviour); a profile never silently changes the provisioned size.

---

## 2. Current state — what exists today

### 2.1 Memory/swap configuration in the image

| Item | State | Evidence |
|---|---|---|
| ZRAM generator binary | **PRESENT, likely INACTIVE** | `zram-generator-1.2.1-6.fc45.x86_64` in `artifacts/vyra-os-0.1.0-dev-packages.txt`. No `zram-generator-defaults` in the same list — the package that ships `/usr/lib/systemd/zram-generator.conf`. Without that config (or an `/etc` override), the generator creates no device at boot. |
| ZRAM device at boot | **LIKELY ABSENT** (package evidence; runtime UNVERIFIED) | See above. No `zram-generator.conf` is written by the Containerfile, and no `systemctl` enable of a zram unit exists. Phase 2 must confirm with `cat /proc/swaps` / `zramctl` on a booted system. |
| Disk swap (partition or file) | **ABSENT** | Anaconda profile `iso_files/vyra.conf` `[Storage]`: `default_scheme = BTRFS`, partitioning `/` (min 1 GiB, max 70 GiB), `/home` (min 500 MiB, free 50 GiB), `/var` (btrfs). No swap entry. No `mkswap`/`swapon` call in `configure_iso.sh` or the Containerfile. No `/etc/fstab` swap line is written anywhere in the repo. |
| Swap activation at boot | **NOTHING** | No `.swap` unit, no fstab entry, no service. A booted Vyra system has RAM only. |
| `swappiness` / VM tuning | **KERNEL DEFAULT** | No `sysctl` memory tuning anywhere in the repo. Fedora/kernel default `vm.swappiness=60` applies (not verified in-image; the kernel default). |
| OOM protection | **KERNEL OOM KILLER ONLY** | No `systemd-oomd`, no `earlyoom` in the package list. `systemd-oomd` is a Fedora subpackage of systemd and is available to add; it is NOT installed. |
| Btrfs tooling for swap files | **PRESENT** | `btrfs-progs-7.1-1.fc45` (ships `btrfs filesystem mkswapfile`, available since btrfs-progs 6.1). `util-linux-2.42.4` (`mkswap`, `swapon`/`swapoff`). `libblockdev-swap-3.6.0`. |
| Disk health tooling | **PRESENT (via udisks2 + nvme-cli)** | `udisks2-2.11.2` + `libudisks2` (SMART over D-Bus), `nvme-cli-2.16` (`nvme smart-log`), `hdparm-9.65`. `smartmontools` is NOT in the image and is NOT needed — `udisks2` covers SMART for both SATA and NVMe. |
| Storage-type detection | **PARTIAL (extend, don't duplicate)** | `scripts/hardware-report.py` reads `lsblk` TRAN + size and classifies storage (32 GB–1 TB) and performance (ENTRY/STANDARD/PERFORMANCE). It does NOT read `/sys/block/*/queue/rotational` (the SSD-vs-HDD signal), filesystem type, disk health, swap, or ZRAM state. RAM Expansion extends this script (see §4.5). |
| systemd / service hosting | **PRESENT** | `systemd-262.1-1.fc45`, `systemd-udev`. Services are enabled in the Containerfile the same way NetworkManager/bluetooth/firewalld already are. |
| Python + D-Bus + polkit (dashboard/service plumbing) | **PRESENT** | `python3-3.15.2`, `python3-dbus-1.5.1`, `polkit-127` + `polkit-kde-6.8.3` + `polkit-qt6`, `upower-1.91.5`. A privileged Settings action (e.g. changing the multiplier) can use the same polkit pattern Plasma already uses. |
| Kernel | **PRESENT, swap-capable** | `kernel-core-7.3.4-300.fc45`, `kernel-modules-core`. Btrfs swap files are supported since kernel 5.0; ZRAM is a standard kernel feature. No kernel change is needed. |

### 2.2 Filesystem layout the design must respect

| Path | State | RAM Expansion relevance |
|---|---|---|
| `/usr` | **Read-only at runtime** (bootc immutable image). | Engine code + systemd units ship here (baked into the image by the Containerfile). Nothing is written here at runtime. |
| `/etc` | **Writable, persists, three-way merged across updates.** | Policy config: `/etc/vyra/ram-expansion.conf` (multiplier, profile, enable/disable) and the ZRAM override `/etc/systemd/zram-generator.conf`. Local edits survive updates; image defaults update around them. |
| `/var` | **Writable, persists across deployments and rollbacks. Content baked into the image here is NOT re-applied on later deployments** (only unpacked at install). | Swap file home: `/var/swap/swapfile` (created at runtime by the service, never shipped in the image). Runtime state: `/var/lib/vyra/ram/` (last allocation, shortfall report, health log). |
| `/` (root subvolume) | Btrfs, `zstd:1` compression (Anaconda default). Max 70 GiB in the installer profile. | **Do NOT put the swap file on the root subvolume.** The Btrfs wiki explicitly discourages swap files on the root filesystem: balance/scrub skip block groups containing active swap extents, with amplified impact on the whole filesystem. |
| `/home` | Btrfs subvolume, min 500 MiB, free 50 GiB. | Not a swap location. User data only. |
| `/var` (subvolume) | Btrfs subvolume (Anaconda `default_partitioning`). | The swap file's home. It is its own subvolume, writable, never snapshotted by Vyra (no snapshot system exists; VYRA RESTORE is NOT STARTED). A dedicated child subvolume `/var/swap` is created so the swap file can never be caught by any future snapshot policy. |
| Live session root | Squashfs read-only + small tmpfs overlay; `/var/tmp` is a tmpfs mount (`size=50%` of RAM). | **No disk swap in live mode.** ZRAM only. The allocation engine detects live mode (kernel cmdline `rd.live.image` / `root=live:CDLABEL=`) and skips disk provisioning. |

### 2.3 What the ISO split design already says about memory

`docs/ISO_SPLIT_PACKS.md` (v2) already lists `zram-generator` as a Part 2 (Performance) 0.1 content item, alongside `tuned`, `tuned-ppd`, `irqbalance`, CPU governor / I/O scheduler configs, and `kernel-tools`. That was written when the core image was assumed to have no memory tuning. This audit shows `zram-generator` is already in the core image (via the fedora-bootc base) — so the Part 2 item is now "configure and manage it" (RAM Expansion), not "add the package". The RAM Expansion engine itself is small (scripts + units + config); it belongs in the core image, not a pack — it is a Stability (Part 1) concern, since a system with no swap at all is a stability gap. The dashboard (Qt/QML Settings page) is the larger piece and its delivery route (core vs pack) is a Phase 2 decision; it does not gate the engine.

### 2.4 HIVE context (from `docs/HIVE_PHASE1_DISCOVERY.md`)

- **No AI exists in the image yet.** HIVE and Vyra are both NOT STARTED. RAM Expansion must not assume HIVE is present; the HIVE integration is an interface HIVE will consume when it lands (see §8).
- **Models must not be baked into the Part 1 core image.** A single 1.5B Q4 model (~0.9 GB) would push the live ISO from ~3.0 GiB toward ~3.9 GiB; a 7B (~4.5 GB) past 7 GiB. RAM Expansion does not change that — swap is not a substitute for RAM for model loading (directive §6: "Never assume that adding swap makes an otherwise incompatible model practical to run"). A model that needs 4 GB of RAM will thrash on disk swap even if 16 GB of swap exists. RAM Expansion buys headroom for the desktop and for bursty workloads; it does not change which model fits a hardware class.
- **HIVE is an installed-system feature, not a live-session feature.** Same boundary as RAM Expansion's disk swap. The two subsystems agree: live = try the desktop; installed = the real system.
- **Extend `hardware-report.py`, do not duplicate it.** HIVE's discovery reached the same conclusion. RAM Expansion and HIVE share one detector.

---

## 3. Verified constraints (with sources)

### 3.1 Btrfs swap files — the rules (authoritative: Btrfs wiki)

Source: [Btrfs wiki — Swapfile](https://btrfs.readthedocs.io/en/latest/Swapfile.html) (read 2026-11-27).

A swap file on Btrfs is supported since kernel 5.0, with these hard limitations:

| Requirement | Rule | Consequence if violated |
|---|---|---|
| Filesystem | Must be **single device** | `swapon` fails (`Invalid argument`; kernel log: "swapfile must have single data profile"). Multi-device filesystems can only host a swap file if its extents happen to land on one device — not controllable by the user. The allocation engine must verify single-device before creating the file. |
| Data profile | Must have only a **single data profile** | Same failure as above. Anaconda's default single-disk Btrfs is single profile; verify at runtime, do not assume. |
| Subvolume | **Cannot be snapshotted** while it contains any active swap file | The swap file must live in a subvolume that is never snapshotted. A dedicated `/var/swap` subvolume satisfies this. |
| File | Must be **preallocated (no holes)** | `fallocate` on Btrfs can create preallocated extents the kernel rejects for swap. Do not use `fallocate` for a Btrfs swap file. |
| File | Must be **NODATACOW** (also NODATASUM, no compression) | COW + compression break the swap subsystem's assumption of stable block mappings. `chattr +C` must be set on an **empty** file before any data is written (NOCOW cannot be set on a file that already has content). |
| Whole-filesystem ops | **Balance and scrub skip** block groups containing active swap extents | Amplified impact: those block groups may also contain other files' extents, so balance may leave data unbalanced (early ENOSPC) and scrub may leave data unverified. The Btrfs wiki says swap files are "especially discouraged for root filesystem". This is why the swap file goes under `/var`, not `/`. |
| Hibernation | Needs a resume offset from `btrfs inspect-internal map-swapfile -r` | Hibernation is out of scope for Phase 1 (see §13, open question 1). Do not set a resume offset now. |

**The correct creation command** (btrfs-progs ≥ 6.1; the image has 7.1):

```
btrfs filesystem mkswapfile --size <SIZE> /var/swap/swapfile
swapon /var/swap/swapfile
```

`mkswapfile` sets NOCOW, disables compression, preallocates, and runs `mkswap` in one step. Activation at boot is via an `/etc/fstab` entry (`/var/swap/swapfile none swap defaults 0 0`) plus `swapon -a`, or a systemd `.swap` unit — see §4.4.

### 3.2 Fedora ZRAM — the defaults (verified)

Sources: [Fedora Discussion — "Optimize zram setup for high RAM systems"](https://discussion.fedoraproject.org/t/optimize-zram-setup-for-high-ram-systems/190868), [Fedora Discussion — "Make ALL of RAM be zram?"](https://discussion.fedoraproject.org/t/make-all-of-ram-be-zram/130286), [Fedora Change — SwapOnZRAM](https://fedoraproject.org/w/index.php?title=Changes/SwapOnZRAM&diff=prev&oldid=578006), [zram-generator upstream](https://github.com/systemd/zram-generator).

- Fedora ships two packages: `zram-generator` (the generator binary) and `zram-generator-defaults` (the default config `/usr/lib/systemd/zram-generator.conf`). The defaults file on Fedora reads:
  ```
  [zram0]
  zram-size = min(ram, 8192)
  ```
  i.e. a device as large as installed RAM, capped at 8 GiB. (The generator's own built-in default when no size is given is `min(ram / 2, 4096)`.) The compression algorithm in the shipped file is `lzo-rle` by comment, with `zstd` seen in some Fedora releases — the algorithm is a config choice, not a fixed default; Vyra sets `zstd` explicitly (see §4.2).
- Fedora's Anaconda does **not** create a swap partition/LV for default installations (Change page, component 3). Fedora's swap story is ZRAM-first, disk swap only if the user creates it. Vyra's RAM Expansion is therefore adding something Fedora deliberately leaves to the user — which is why it must be Vyra's own service, not a Fedora default.
- **Disabling:** an empty `/etc/systemd/zram-generator.conf` disables ZRAM (the `/etc` file wins over `/usr/lib`). Vyra's config lives in `/etc` and can be emptied by the user to disable ZRAM — the dashboard's disable path uses exactly this mechanism.
- **`zram-generator` vs `systemd-zram-generator`:** the same upstream project (`systemd/zram-generator`, Rust). Fedora packages it as `zram-generator`; Debian/Ubuntu package the same binary as `systemd-zram-generator`. There is no separate `systemd-zram-generator` package in Fedora, and no reason to add one. (A Bodhi query for both names returned no updates — inconclusive, since Bodhi lists updates, not base-release packages; the package-list evidence and the distro-naming sources above are the basis for this finding, not Bodhi.)
- **Config precedence:** `/usr/lib/systemd/zram-generator.conf` (image default) < `/etc/systemd/zram-generator.conf` (admin override) < drop-ins under `*.conf.d/`. Kernel cmdline `systemd.zram=0` disables generator devices; `systemd.zram=1` forces `zram0` with defaults.
- **How it activates:** the generator runs at boot and emits `systemd-zram-setup@zram0.service` (creates the device, sets size/algorithm, runs `mkswap`) and `dev-zram0.swap` (activates it). No manual service enablement is needed once a config file exists — the generator is what creates the units.
- **What a zram size means:** `zram-size` is the **uncompressed** capacity of the device. The RAM actually consumed is roughly size ÷ compression ratio (zstd typically ~2:1–3:1 on swappable pages, workload-dependent). A `zram-resident-limit` option caps the **compressed** resident RAM (`mem_limit`); `0` = unlimited. This is why ZRAM must be accounted separately (§6) — its "size" is not free memory.

### 3.3 bootc filesystem contract (verified)

Sources: [bootc — Filesystem](https://bootc.dev/bootc/bootc-filesystem.7.html), [bootc image configuration](https://lucaberton.com/blog/bootc-image-configuration-management-2026/), and the HIVE discovery §4.1 (same conclusion from the repo itself).

- `/usr` is the image: read-only at runtime, replaced wholesale on upgrade. Anything that must survive an update goes elsewhere.
- `/etc` is the machine, with a three-way merge on upgrade: the new image's default `/etc` is the base, the diff between current and previous `/etc` is applied on top. Local edits survive; image defaults update around them. (If a file is never touched locally, the image's new version applies.)
- `/var` is the machine, full stop: content persists across updates and is **not** part of the image. The trap is the reverse direction — changes made to `/var` **in a container image** are not automatically applied on subsequent deployments; only the initial image content unpacks at install. So a swap file must never be baked into the image under `/var`; it must be created at runtime by the service on the running system.
- Rollback (`bootc rollback`) swaps the bootloader entry back to the previous deployment. `/etc` and `/var` are shared across deployments, so the swap file and the policy config survive a rollback — the rolled-back deployment's service still finds them. The config format must therefore be forward/backward compatible across at least one deployment (a version field in the config, ignored-unknown-keys parsing).

### 3.4 Live session (verified from the repo)

- The live root is a squashfs mounted read-only with a small tmpfs overlay; `/var/tmp` is a tmpfs mount at 50% of RAM (`iso_files/configure_iso.sh`). The GRUB entries carry `root=live:CDLABEL=Vyra-OS-Live rd.live.image`.
- Consequence: disk swap provisioning in live mode would write a multi-GB file into a RAM-backed overlay — consuming the very RAM it pretends to add. It is never correct. ZRAM is correct in live mode (pure in-RAM compression; Fedora live images already do this).
- Detection: kernel cmdline contains `rd.live.image` (and `root=live:CDLABEL=`). The allocation engine checks this first and skips all disk provisioning in live mode.

### 3.5 What is NOT applicable

- **XFS:** the directive §5 asks to evaluate XFS-compatible swap-file requirements "if XFS is used". XFS is not used — Vyra installs Btrfs by default (`iso_files/vyra.conf` `default_scheme = BTRFS`). XFS needs no design work. If a user installs onto XFS manually, the engine detects the filesystem and uses the XFS path (`fallocate` + `mkswap` is valid on XFS) — the engine is filesystem-aware, but Btrfs is the designed and tested path.
- **Swap partitions:** the directive prefers swap files over repartitioning, and the standing rule is never repartition without explicit user authorization. The design uses swap **files** only. A pre-existing swap partition (e.g. from a dual-boot install) is detected and left alone, never resized or removed without confirmation.

---

## 4. Chosen implementation approach

### 4.1 Components (all Fedora-native, no new upstream)

| Component | Choice | Why |
|---|---|---|
| ZRAM | `zram-generator` 1.2.1 (already in the image) + a Vyra-owned config | Fedora-native, already installed, generator-based (no manual service). No new package. The config is Vyra's (see §4.2), not Fedora's defaults. |
| ZRAM defaults package | **Do NOT install `zram-generator-defaults`** | Its `/usr/lib` config would conflict with Vyra's own config and could be overwritten by a future `zram-generator-defaults` update. Vyra ships its own config file in the image at `/usr/lib/systemd/zram-generator.conf` (via the Containerfile) and manages the `/etc` override at runtime. One owner of the ZRAM config: Vyra. |
| Disk swap | Btrfs swap **file** via `btrfs filesystem mkswapfile` | The only Btrfs-correct creation path. No repartitioning, no new partition, no XFS path needed. `btrfs-progs` 7.1 is already in the image. |
| Swap activation | `/etc/fstab` entry + `swapon -a` at boot, managed by the allocation service | The Btrfs wiki's documented path; visible to standard tooling (`swapon -a`, `findmnt`, `systemctl`). The service ensures the file exists and is the right size **before** `swap.target`; fstab is the activation record, not the provisioning mechanism. (Alternative considered: a generated `.swap` unit. Rejected for Phase 1 — fstab is simpler, better understood, and the Btrfs wiki's own recommendation. A `.swap` unit remains an option if fstab proves awkward under bootc's `/etc` merge.) |
| Allocation engine | A small Python 3 service (`vyra-ram-expansion`), systemd unit `vyra-ram.service` | Python 3.15 is already in the image; the engine reuses the hardware detector rather than duplicating it. A oneshot service at boot (runs before `swap.target`) + a D-Bus-activated or timer-driven re-check is the shape; the exact unit graph is a Phase 2 detail. No daemon is needed — the engine runs at boot and on demand (multiplier/profile change), then exits. |
| Hardware detection | **Extend `scripts/hardware-report.py`, do not replace it** | It already reads RAM, disks, performance/storage classes, and ships in-image at `/usr/share/vyra/hardware-report.py`. RAM Expansion adds: `rotational` (SSD vs HDD), filesystem type, existing swap (partitions/files/ZRAM), ZRAM state, disk health (via udisks2), and free-space accounting. HIVE consumes the same extended report. |
| Disk health | `udisks2` (D-Bus) + `nvme-cli` | Both already in the image. `udisks2` gives SMART health for SATA and NVMe through one interface; `nvme-cli` is the fallback for NVMe detail. No `smartmontools` needed. |
| OOM protection | **Evaluate `systemd-oomd` in Phase 2; do not add it in Phase 1** | It is the Fedora-native OOM guard (a systemd subpackage), but it is not installed and its tuning interacts with the new swap layout. Phase 1 ships the swap tiers; Phase 2 evaluates oomd against the new layout with memory-pressure tests. Until then, the kernel OOM killer is the backstop (unchanged from today). |
| Dashboard | A Qt/QML Settings page at **Settings → RAM Expansion** | Plasma-native, polkit-gated for privileged actions. The page is a design spec in §9; the implementation is Phase 2. Delivery route (core image vs pack) is a Phase 2 decision. |

### 4.2 ZRAM configuration (Vyra-owned)

Shipped in the image at `/usr/lib/systemd/zram-generator.conf` (Containerfile COPY), and mirrored as the default the engine writes to `/etc/systemd/zram-generator.conf` when the user has no override:

```ini
# Vyra OS — ZRAM (Tier 2). Managed by VYRA RAM EXPANSION.
# Size is UNCOMPRESSED capacity; the RAM actually consumed is roughly
# size / compression ratio (zstd ~2:1-3:1 on swappable pages).
# This is NOT counted toward the 2x disk-swap target (see design §6).
[zram0]
zram-size = min(ram / 2, 8192)
compression-algorithm = zstd
swap-priority = 100
```

| RAM | ZRAM device (uncompressed) | Approx. RAM consumed when full |
|---|---|---|
| 4 GB | 2 GiB | ~0.7–1 GiB |
| 8 GB | 4 GiB | ~1.3–2 GiB |
| 16 GB | 8 GiB | ~2.7–4 GiB |
| 32 GB | 8 GiB (cap) | ~2.7–4 GiB |
| 64 GB | 8 GiB (cap) | ~2.7–4 GiB |

Why `min(ram / 2, 8192)` and not Fedora's `min(ram, 8192)`: on a small machine (4–8 GB, the ENTRY class), a ZRAM device as large as RAM risks the compressor consuming RAM the desktop needs. Half of RAM, capped at 8 GiB, is the generator's own upstream default shape and the conservative choice for a system that also provisions disk swap. The cap matters on large machines: a 64 GB machine does not need a 64 GiB ZRAM device when it has 128 GB of disk swap behind it. (This is a Phase 2 tuning knob, not a law — the value is a config, not code.)

`swap-priority = 100` makes the kernel drain ZRAM before any disk swap. Disk swap priorities are set lower and tiered (§4.4).

### 4.3 Disk swap file — location and shape

- **Path:** `/var/swap/swapfile` (single file; the engine manages exactly one disk swap file).
- **Subvolume:** a dedicated Btrfs subvolume mounted at `/var/swap`, created by the engine on first run if absent. This guarantees the swap file can never be caught by any snapshot policy (no snapshot system exists today, but the subvolume makes the guarantee structural, not conventional). If subvolume creation fails (e.g. `/var` is not Btrfs — a user-installed XFS `/var`), the engine falls back to a plain directory `/var/swap/` and records the fallback in its state file.
- **Creation:** `btrfs filesystem mkswapfile --size <SIZE> /var/swap/swapfile` (NOCOW + no compression + preallocated + `mkswap`, one step). Never `fallocate` on Btrfs.
- **Permissions:** `0600`, root-owned.
- **Activation record:** `/etc/fstab` line `/var/swap/swapfile none swap defaults,pri=<N> 0 0`. The `pri=` sets the tier priority (§4.4).
- **Preconditions the engine verifies before creating:** the filesystem holding `/var` is Btrfs, single-device, single data profile (checked via `btrfs filesystem show` / `btrfs filesystem df`); the target volume has enough free space after the 15% reserve (see §5); no swap file already exists at the path (if one does, verify its size/attributes and resize only if needed — see §5 step 8).
- **Non-Btrfs `/var`:** if `/var` is XFS or ext4, the engine uses that filesystem's correct path (`fallocate` + `mkswap` is valid on XFS/ext4) and records the filesystem in its state file. Btrfs is the designed and tested path; other filesystems are supported by detection, not by assumption.

### 4.4 Swap priorities (the tier order the kernel actually uses)

The kernel drains higher-priority swap first. RAM Expansion sets priorities so the drain order matches the four tiers:

| Tier | Device | Priority |
|---|---|---|
| Tier 2 — ZRAM | `/dev/zram0` | **100** |
| Tier 3 — SSD swap (NVMe) | `/var/swap/swapfile` on NVMe | **10** |
| Tier 3 — SSD swap (SATA SSD) | `/var/swap/swapfile` on SATA SSD | **5** |
| Tier 4 — HDD swap | `/var/swap/swapfile` on HDD | **1** |

Only one disk swap file exists at a time (on the best available device), so in practice only one of the three disk priorities is in use. The priorities matter when a machine has both a ZRAM device and a disk file, and when a machine's best device changes (e.g. an NVMe is added later — the engine re-evaluates at boot and can relocate the file, with confirmation if user data is involved; relocation is a Phase 2 behaviour, not Phase 1).

`vm.swappiness` stays at the kernel default (60) in Phase 1. Tuning swappiness per profile is a Phase 2 knob (§10); changing it without memory-pressure data would be guessing.

### 4.5 Where the pieces live (bootc layout)

| Piece | Path | Why there |
|---|---|---|
| Engine code | `/usr/libexec/vyra/vyra-ram-expansion` (Python, shipped in the image) | `/usr` is the image; code is versioned with the OS. |
| Systemd unit | `/usr/lib/systemd/system/vyra-ram.service` (shipped in the image, enabled by default) | Same pattern as NetworkManager/bluetooth/firewalld. Runs before `swap.target` at boot; re-runs on demand when the multiplier/profile changes. |
| ZRAM image default | `/usr/lib/systemd/zram-generator.conf` (shipped in the image) | The image default; the `/etc` override wins if present. |
| Policy config | `/etc/vyra/ram-expansion.conf` | Writable, three-way merged across updates. Holds: multiplier (1/2/3), profile, enabled/disabled, and a `config_version` field for forward/backward compatibility across rollbacks. |
| ZRAM admin override | `/etc/systemd/zram-generator.conf` (written by the engine only when the user changes ZRAM settings) | The standard override path; an empty file here disables ZRAM (the dashboard's disable path). |
| fstab entry | `/etc/fstab` (one line, managed by the engine) | The activation record. `/etc` merge preserves it across updates. |
| Swap file | `/var/swap/swapfile` (created at runtime) | `/var` persists across deployments; never shipped in the image (image `/var` content is not re-applied on later deployments). |
| Runtime state | `/var/lib/vyra/ram/status.json` + `/var/lib/vyra/ram/allocation.json` | Last allocation, actual provisioned size, shortfall, device, health, timestamps. HIVE reads `status.json` (§8). Survives reboots and rollbacks. |
| Hardware detector | `/usr/share/vyra/hardware-report.py` (extended) | Already shipped in-image; RAM Expansion extends it (rotational, filesystem, swap, ZRAM, health) rather than writing a second detector. |

### 4.6 What the engine must NOT do

- Never repartition, never format, never delete a partition. (Standing rule + directive §4.)
- Never write to `/usr` at runtime. (bootc.)
- Never place a swap file on the root subvolume, on `/home`, or on a removable device.
- Never provision disk swap in a live session. (Live = ZRAM only.)
- Never consume the last free space: the 15% reserve is a floor, not a suggestion (§5, §7).
- Never silently change the multiplier or the profile. Both are user/owner decisions; the engine applies what is configured and reports what it did.
- Never assume a device is an SSD because it is fast, or an HDD because it is large. Read `rotational` from sysfs.

---

## 5. Allocation algorithm

Runs at every boot (installed system only; live mode skips to step 2 and stops) and on demand when the multiplier or profile changes. All sizes in MiB internally; the dashboard displays GiB.

```
1. DETECT live mode.
   If kernel cmdline contains rd.live.image (or root=live:):
     → enable ZRAM only (the generator config already does this).
     → write status: { mode: "live", disk_swap: "not provisioned (live session)" }.
     → STOP. No disk provisioning, no fstab change.

2. DETECT physical RAM.
   Read MemTotal from /proc/meminfo. (No hardcoding; no assumptions.)
   R = physical RAM in MiB.

3. READ policy.
   multiplier M from /etc/vyra/ram-expansion.conf (1, 2, or 3; default 2).
   profile P from the same config (balanced | performance | ai-workstation | storage-saver; default balanced).
   If disabled by the user → deactivate disk swap (swapoff + remove fstab line, keep the file for now) and stop, reporting disabled.

4. CALCULATE the target.
   target_disk_swap = M × R.
   (ZRAM is NOT part of this number. See §6.)
   Examples (disk swap only):
     4 GB RAM  → 1x: 4 GiB | 2x: 8 GiB  | 3x: 12 GiB
     8 GB RAM  → 1x: 8 GiB | 2x: 16 GiB | 3x: 24 GiB
     16 GB RAM → 1x: 16 GiB | 2x: 32 GiB | 3x: 48 GiB
     32 GB RAM → 1x: 32 GiB | 2x: 64 GiB | 3x: 96 GiB
     64 GB RAM → 1x: 64 GiB | 2x: 128 GiB | 3x: 192 GiB

5. INSPECT storage.
   For each block device holding a candidate filesystem (in practice: the device
   holding /var, plus any other mounted writable filesystem):
     - type: rotational? (0 = SSD/NVMe, 1 = HDD) from /sys/block/<dev>/queue/rotational
     - transport: nvme / sata / usb / unknown from lsblk TRAN
     - filesystem: btrfs / xfs / ext4 / other (from findmnt)
     - free space and total size (from statvfs / df)
     - health: SMART status via udisks2 (and nvme smart-log for NVMe)
     - existing swap: partitions (from /proc/swaps + lsblk) and files (from /proc/swaps + the known path)
   Rank candidates: NVMe SSD > SATA SSD > HDD. Exclude: removable devices,
   the live-session overlay, any device whose health is CRITICAL.

6. RESERVE space.
   For the chosen volume:
     reserve_os   = space the OS needs to keep functioning (see below).
     reserve_free = 15% of the volume's total size (the directive's floor).
     available    = free_space - max(reserve_os, reserve_free) ... in practice:
     available    = free_space - reserve_free, and if that is negative, available = 0.
   The OS reserve is not a second subtraction on top of the 15% — the 15%
   floor IS the OS/user safety margin (it covers updates, logs, and user files).
   On the system volume the 15% floor applies; on a non-system volume chosen
   for swap, the same 15% floor applies to that volume.

7. COMPARE target vs available.
   If target <= available:
     provision = target. shortfall = 0.
   Else:
     provision = available (rounded down to whole MiB; minimum 256 MiB — below
     that, provision nothing and report "insufficient space").
     shortfall = target - provision.
     Record the shortfall in the status file and the journal; the dashboard
     shows it (§9). This is the directive's "provision the maximum safe
     amount and report the shortfall" path.

8. CREATE or RESIZE the swap file (only if needed).
   If no swap file exists at /var/swap/swapfile:
     - create the /var/swap subvolume if absent (Btrfs) and permitted;
     - create the file with btrfs filesystem mkswapfile --size <provision>;
     - chmod 0600; write/verify the /etc/fstab entry with the tier priority.
   If a swap file exists:
     - if its size == provision (within 1 MiB) and its attributes are correct
       (NOCOW, preallocated, correct priority): do nothing. (Avoid
       unnecessary repeated resizing — directive §4.)
     - if its size differs: swapoff, remove, recreate at the new size, swapon.
       Resizing is a deliberate, logged operation, not a silent boot-time
       rewrite. If the resize fails, keep the old file and report.
     - if its attributes are wrong (COW, holes, wrong filesystem): do not
       activate it; report and recreate.
   If a pre-existing swap PARTITION exists (not created by Vyra): leave it
   alone. It is activated by the system as usual and counted in "total
   active swap" (§6), but it is never resized or removed without explicit
   user confirmation.

9. ACTIVATE.
   swapon /var/swap/swapfile (or swapon -a for the fstab entry).
   Verify: the file appears in /proc/swaps with the expected size and priority.

10. VERIFY and REPORT.
    Read back /proc/swaps and /proc/meminfo; write
    /var/lib/vyra/ram/status.json with: RAM, multiplier, profile, target,
    provisioned, shortfall, device, filesystem, tier, priorities, health,
    and timestamps. Log a one-line summary to the journal.
    The dashboard reads this file (§9); HIVE reads it too (§8).

11. HEALTH WATCH (continuous, not just at boot).
    The engine re-checks disk health on a timer (Phase 2: a weekly timer, plus
    a check on every boot). If a device's SMART health becomes CRITICAL:
      → reduce disk-backed swap (swapoff the file, shrink to 0) and report;
      → never silently delete the file (it can be re-activated if the drive
        is replaced/repaired and health recovers).
    Write-activity monitoring (wear on SSDs) is a Phase 2 addition: the engine
    records swap-in/swap-out rates from /proc/vmstat and exposes them in the
    dashboard; it does not yet throttle on them.
```

### Worked examples (installed system, `/var` on a single NVMe, Btrfs)

| RAM | Multiplier | Target disk swap | Free on /var volume | 15% reserve | Available | Provisioned | Shortfall |
|---|---|---|---|---|---|---|---|
| 8 GB | 2× (default) | 16 GiB | 180 GiB (256 GB disk) | 38.4 GiB | 141.6 GiB | **16 GiB** | 0 |
| 8 GB | 3× | 24 GiB | 180 GiB | 38.4 GiB | 141.6 GiB | **24 GiB** | 0 |
| 8 GB | 2× | 16 GiB | 20 GiB (128 GB disk, mostly full) | 19.2 GiB | 0.8 GiB | **0.8 GiB** | 15.2 GiB |
| 4 GB | 2× | 8 GiB | 12 GiB (64 GB disk) | 9.6 GiB | 2.4 GiB | **2.4 GiB** | 5.6 GiB |
| 16 GB | 2× | 32 GiB | 90 GiB (256 GB disk) | 38.4 GiB | 51.6 GiB | **32 GiB** | 0 |
| 32 GB | 2× | 64 GiB | 400 GiB (1 TB disk) | 153.6 GiB | 246.4 GiB | **64 GiB** | 0 |
| 32 GB | 3× | 96 GiB | 400 GiB | 153.6 GiB | 246.4 GiB | **96 GiB** | 0 |

Note the 128 GB-disk row: a nearly-full 128 GB disk cannot meet a 16 GiB target once the 15% floor is respected. That is the shortfall path working as designed — the system provisions 0.8 GiB and tells the user, rather than filling the disk.

### Storage-class interaction (directive §5B / `hardware-report.py`)

| Storage class | RAM Expansion behaviour |
|---|---|
| 32 GB USB (live/recovery only) | Live mode: ZRAM only. No disk swap ever. |
| 32 GB internal (experimental) | Disk swap allowed but almost always shortfall: after the ~5 GB OS image and the 15% floor (~4.8 GiB), ~22 GiB is available — enough for a 2× target up to 8 GB RAM, not for more. Report the shortfall honestly. |
| 64 GB (limited) | 2× target usually fits for 4–8 GB RAM; 3× often shortfalls. Report. |
| 128 GB (entry) | 2× fits for 8–16 GB RAM; tight if the disk is mostly full. |
| 256 GB (recommended) | 2× and 3× fit for 8–32 GB RAM in normal use. |
| 512 GB–1 TB (gaming/creative) | 3× fits comfortably in normal use. |

---

## 6. Four tiers and the accounting formula (no double-counting)

### The tiers

| Tier | What it is | Where it lives | Speed | When the kernel uses it |
|---|---|---|---|---|
| **1 — Physical RAM** | Installed DDR memory | DIMMs | Fastest | Always first. Active apps and critical services stay here. |
| **2 — ZRAM** | Compressed block device in RAM | `/dev/zram0` (RAM-backed) | Very fast (CPU-bound, no disk I/O) | First swap target (priority 100). Cold pages compress here before touching disk. |
| **3 — SSD swap** | Disk-backed swap file on NVMe, then SATA SSD | `/var/swap/swapfile` | Fast (NVMe) / moderate (SATA) | After ZRAM fills (priority 10 NVMe / 5 SATA). |
| **4 — HDD swap** | Disk-backed swap file on HDD | `/var/swap/swapfile` | Slow; avoid hot pages here | Only when no SSD is available, or after SSD swap fills (priority 1). |

### The accounting formula (the rule that prevents double-counting)

Let:

- `R` = physical RAM (MiB, from `/proc/meminfo` MemTotal)
- `Z` = ZRAM device size, **uncompressed** capacity (MiB, from `zramctl` / `/sys/block/zram0/disksize`)
- `Z_res` = RAM actually consumed by ZRAM ≈ `Z / compression_ratio` (ratio from `zramctl`, typically ~2–3 with zstd; the engine reads the real ratio, never assumes one)
- `D` = disk-backed swap, provisioned size (MiB, from `/proc/swaps`)
- `M` = multiplier (1, 2, or 3); `target_D = M × R`

Definitions the dashboard and HIVE **must** use:

```
disk_virtual_memory (the multiplier target) = D
  target:  target_D = M × R
  actual:  D (provisioned; may be less than target — see shortfall)

total_swap (what the kernel reports) = Z + D
  This is what `free` and /proc/swaps sum to. It is NOT "additional memory".

combined_capacity (the directive's table) = R + D
  e.g. 8 GB RAM, 2× → R=8, D=16 → combined = 24 GB. Matches directive §1.

effective_headroom (what HIVE cares about) = R - Z_res + Z + D
  i.e. RAM, minus what ZRAM's compressed contents occupy, plus the
  uncompressed capacity ZRAM offers, plus disk swap. This is the honest
  "how much can I hold before the kernel OOMs" number — and it is an
  approximation, because the compression ratio varies with workload.
  HIVE uses it as a planning signal, never as a guarantee.
```

**What must never be reported:**

- `R + Z + D` as "total memory". That counts the RAM inside ZRAM twice (once as R, once as Z's contents). The dashboard must show ZRAM on its own line, labelled "compressed in-RAM — not additional capacity".
- `Z` as part of the multiplier target. The multiplier applies to **disk-backed** virtual memory only. If a user sets 2× on 8 GB RAM, the disk file is 16 GiB regardless of whether ZRAM is 4 GiB or 0.
- A "combined" number that silently includes ZRAM. If the dashboard shows a combined figure, it must be `R + D` (the directive's definition) with ZRAM listed separately.

### What `free` will show (so nobody is confused)

`free -h` reports `Swap: total = Z + D`. On an 8 GB machine at 2× with 4 GiB ZRAM, `free` shows ~20 GiB of swap. That is correct kernel accounting and it is **not** the "16 GiB virtual memory" the dashboard reports — the dashboard's number is `D` (disk only). The dashboard must explain the difference in one line, or users will think the multiplier is wrong.

---

## 7. Storage protection rules (as implemented)

| Directive rule | Implementation |
|---|---|
| Preserve ≥15% free on the system volume where practical | §5 step 6: `available = free - 15% of volume total`. The 15% is computed on the **volume's total size**, not on free space. If the volume is already below 15% free before provisioning, `available` is 0 and no swap file is created (or the existing one is left as-is and the shortfall is reported). "Where practical" covers the case where the volume is a non-system volume chosen for swap — the same 15% floor applies there. |
| Never allocate more than the filesystem can safely provide | Precondition checks (§4.3): single-device, single data profile, free-space accounting, and a minimum provision of 256 MiB (below that, provision nothing). |
| Do not overwrite existing user data | The engine only ever writes `/var/swap/swapfile` (its own path) and its own state/config files. It never writes into `/home` or user directories. It never deletes anything outside its own paths. |
| Never repartition without explicit user authorization | The design uses swap **files** only. No partitioning tool is invoked, ever. A pre-existing swap partition is left alone. |
| Avoid unnecessary repeated swap-file resizing | §5 step 8: if the existing file's size matches the provision within 1 MiB and its attributes are correct, do nothing. Resizing only happens when the target actually changed (RAM changed, multiplier changed, free space changed materially). |
| Monitor disk health and write activity | Health via `udisks2` SMART + `nvme-cli` at boot and on a weekly timer (Phase 2). Swap I/O rates from `/proc/vmstat` (`pswpin`/`pswpout`) are recorded in the status file and shown in the dashboard. Throttling on write activity is a Phase 2 addition, not Phase 1. |
| Reduce or disable disk-backed swap if storage health becomes critical | §5 step 11: SMART CRITICAL → `swapoff` the file, record it, report it in the dashboard. The file is kept (not deleted) so it can be re-activated if the drive is replaced or health recovers. The user is told, in the dashboard, that disk swap is off and why. |
| Prefer dedicated swap files over repartitioning when supported | The whole design. Swap files are the only mechanism. |

---

## 8. HIVE BRAIN integration

RAM Expansion and HIVE are separate subsystems with one narrow interface. RAM Expansion never manages models; HIVE never manages swap. The interface is a status file plus a pressure signal.

### What RAM Expansion publishes (for HIVE)

`/var/lib/vyra/ram/status.json` — written by the engine at every boot and on every allocation change, and refreshed on a short interval while the system runs (Phase 2: a timer, e.g. every 60 s, or on-demand when HIVE asks). Contents:

```json
{
  "version": 1,
  "timestamp": "2026-11-27T00:00:00Z",
  "ram_mib": 8192,
  "ram_available_mib": 5120,
  "multiplier": 2,
  "profile": "balanced",
  "target_disk_swap_mib": 16384,
  "disk_swap_mib": 16384,
  "disk_swap_shortfall_mib": 0,
  "disk_swap_device": "/dev/nvme0n1p3",
  "disk_swap_tier": "ssd-nvme",
  "zram_mib": 4096,
  "zram_used_mib": 1024,
  "zram_compression_ratio": 2.4,
  "total_swap_mib": 20480,
  "memory_pressure": {
    "some_avg10": 12.4,
    "full_avg10": 2.1,
    "some_avg60": 8.0,
    "full_avg60": 1.0
  },
  "swap_activity": { "pswpin_per_sec": 0.4, "pswpout_per_sec": 0.2 },
  "disk_health": { "device": "/dev/nvme0n1", "status": "ok" }
}
```

- `memory_pressure` comes from `/proc/pressure/memory` (PSI — Pressure Stall Information, available on kernel 7.3). `some` = at least one task stalled on memory; `full` = all non-idle tasks stalled. These are the numbers HIVE's memory policy keys on.
- `ram_available_mib` comes from `/proc/meminfo` MemAvailable.
- The file is world-readable (it contains no secrets) so HIVE BRAIN (running as a system service) and the dashboard (running as the user) can both read it without privilege escalation.

### What HIVE BRAIN does with it (directive §6)

| HIVE action | Trigger (from the status file) | Notes |
|---|---|---|
| Detect memory pressure | `memory_pressure.some_avg10` rising, or `ram_available_mib` falling below a threshold | HIVE reads PSI; it does not poll `/proc/meminfo` itself. |
| Monitor RAM / ZRAM / swap utilization | `ram_available_mib`, `zram_used_mib`, `disk_swap_mib` vs `total_swap_mib` | Straight reads. |
| Identify memory-intensive applications | HIVE's own process accounting (not RAM Expansion's job) | RAM Expansion reports system totals; per-process attribution is HIVE's. |
| Unload idle AI models | Sustained pressure (`some_avg60` above threshold) + idle model present | HIVE unloads its own models. RAM Expansion never touches HIVE processes. |
| Prioritize essential OS processes | HIVE lowers its own priority / sheds load; it does not re-nice system services | The OS's own priority is the kernel's job (and `systemd-oomd`'s, if added in Phase 2). |
| Reduce AI model context sizes | Pressure + a model with a large context loaded | HIVE-side decision; RAM Expansion only supplies the pressure signal. |
| Select smaller quantized models under pressure | Pressure at model-load time | HIVE checks `status.json` **before** loading a model and picks the largest model that fits the *available* headroom — using the `effective_headroom` formula (§6), not the raw RAM number. |
| Prevent avoidable OOM crashes | Pressure + HIVE shedding load early | RAM Expansion's contribution is early, accurate pressure data — not OOM policy. |

### The hard rule both subsystems share

**Swap does not make an incompatible model practical.** A 7B Q4 model (~4.5 GB) on an 8 GB ENTRY machine will thrash on disk swap even with 16 GB of swap provisioned, because inference touches its weights constantly and disk latency (even NVMe) is orders of magnitude slower than RAM. HIVE's model selection must use `effective_headroom` and the hardware class (ENTRY/STANDARD/PERFORMANCE), not the swap total. RAM Expansion buys headroom for the desktop, for bursty non-AI workloads, and for graceful degradation — it does not change which model fits a machine. (Same rule as the HIVE discovery §7.2.)

### What HIVE must not do

- HIVE must not create, resize, or delete swap files, and must not write `/etc/vyra/ram-expansion.conf`. Swap policy is RAM Expansion's; HIVE is a consumer of the status file.
- HIVE must not assume the status file exists (RAM Expansion could be disabled by the user). If the file is absent, HIVE falls back to reading `/proc/meminfo` directly and assumes no disk swap.

---

## 9. Dashboard — Settings → RAM Expansion

**Location (owner direction, 2026-11-27 00:23 EST):** the dashboard lives in the Settings menu under **"RAM Expansion"** — not a generic "Memory Management" section. Path: **Settings → RAM Expansion**.

The supplied reference image (a data-centre monitoring dashboard) is a style reference only: dense, dark, metric-forward, with a live status strip. The Vyra page follows the same spirit — Obsidian/Carbon surfaces, gold accents, live numbers — but with Vyra's own content (see below), not a copy of the reference layout.

### 9.1 What it displays

| Section | Fields |
|---|---|
| **Physical RAM** | Installed (GiB); currently used (GiB + %); available (GiB). Live values from `/proc/meminfo`. |
| **ZRAM (Tier 2)** | Device size (uncompressed GiB); used (GiB); compression ratio (live, from `zramctl`); RAM actually consumed by ZRAM (GiB). Labelled "compressed in-RAM — not additional capacity". |
| **Disk virtual memory (Tiers 3–4)** | Provisioned size (GiB); device + tier (NVMe / SATA SSD / HDD); priority; used (GiB). |
| **Total active swap** | `Z + D` (GiB) — labelled as the kernel's swap total, with a one-line note that it is not the same as the virtual-memory target. |
| **Target vs actual** | Target virtual memory (multiplier × RAM, GiB); actual provisioned (GiB); shortfall (GiB, with the reason — e.g. "15% free-space reserve" — when non-zero). |
| **Storage** | Volume, total size, free space, free-space % (with the 15% floor marked), filesystem type. |
| **Memory pressure** | PSI `some`/`full` avg10/avg60 (live); a simple gauge (Low / Moderate / High / Critical). |
| **Swap activity** | Swap-in/out rate (pages/s, from `/proc/vmstat`); a small history sparkline (Phase 2). |
| **Storage health** | Device SMART status (OK / Warning / Critical) + temperature where available (NVMe). |

### 9.2 Controls

| Control | Behaviour |
|---|---|
| **Virtual RAM multiplier** | A selector: **1× / 2× / 3×**. **2× is the default.** Changing it requires validation + confirmation (see below) and re-runs the allocation (§5). The selector shows the resulting disk-swap size for the current RAM before confirming (e.g. "2× of 8 GiB RAM = 16 GiB disk swap"). |
| **Automatic memory management** | On/off. On (default): the engine manages the swap file automatically at boot. Off: the engine stops provisioning/resizing (existing swap stays active until the user turns it off or reboots; the dashboard says so explicitly). |
| **Performance profile** | Balanced / Performance / AI Workstation / Storage Saver (§10). Balanced is the default. |
| **Memory diagnostics** | One-click run: re-detects RAM/disks/filesystem/health, re-runs the allocation in dry-run mode, and shows what would change. No changes are made. |
| **Swap maintenance** | Re-create the swap file (e.g. after a disk change); deactivate disk swap (swapoff + remove fstab line, keep the file); re-activate. Each action confirms first. |
| **Storage selection** | If more than one suitable device exists, let the user pick which device holds the swap file (default: the engine's ranked choice). Changing the device recreates the file on the new device (old file removed after the new one is verified active). |
| **Restore default configuration** | Resets multiplier to 2×, profile to Balanced, automatic management on, and re-runs the allocation. Confirms first. |

### 9.3 Validation and confirmation (directive §7)

- Changing the multiplier shows the new target size, the free space after provisioning, and whether a shortfall would occur — **before** the user confirms. If the new target cannot be met, the dialog says so ("3× needs 24 GiB; only 18 GiB is available after the 15% reserve — 18 GiB will be provisioned") and the user confirms the shortfall or cancels.
- No change is applied without confirmation. No change is applied silently in the background.
- Privileged actions (creating/resizing the swap file, writing fstab) go through polkit, the same way Plasma's existing privileged Settings actions do. The dashboard itself runs unprivileged and reads the status file.
- Every applied change is logged (journal + status file) with the old and new values, so a later "why is my swap 8 GiB?" has an answer.

---

## 10. Performance profiles and the multiplier

The multiplier and the profile are **independent axes**:

- The **multiplier** sets the **size** of the disk-backed swap (the provisioned target).
- The **profile** sets **how the tiers are used** (swappiness, ZRAM sizing, priorities, and HIVE's memory policy).

A profile never silently changes the provisioned size. If a profile's behaviour implies a different size, the dashboard **suggests** it and the user confirms the change (same validation as §9.3).

| Profile | What it changes | Multiplier interaction |
|---|---|---|
| **Balanced** (default) | Automatic: default ZRAM (`min(ram/2, 8192)`, zstd, priority 100); default swappiness (60); disk swap at the user's multiplier. | None. The multiplier is used as set. |
| **Performance** | Prioritizes RAM + fast SSD swap: ZRAM at the larger end of its range; swappiness lowered (prefer keeping pages in RAM/ZRAM over disk); if the swap file is on HDD, suggests moving it to SSD (if one exists) or warns. HIVE: prefers keeping the active model resident. | Suggests 2× (the default) if the user is on 1×; never forces it. |
| **AI Workstation** | Protects memory for local AI inference: reserves headroom for models — HIVE is told to treat a larger share of RAM as reserved (HIVE unloads idle models earlier and picks smaller contexts sooner); ZRAM kept modest so it does not eat model RAM; disk swap kept as the overflow, not the working set. | Suggests 2× or 3× if the user is on 1× (more overflow for bursty non-model workloads); never forces it. The profile does not change which model fits — that is HIVE's hardware-class decision (§8). |
| **Storage Saver** | Reduces disk-backed virtual memory **usage**: swappiness lowered for disk (prefer ZRAM, spill to disk only under real pressure); disk swap priority lowered relative to ZRAM. | **Suggests 1×** (the smallest provisioned size) and shows the space that would be freed — but the user must confirm the change. Storage Saver never shrinks the provisioned file on its own; it changes how aggressively the disk file is *used*. If the user keeps 2×/3×, Storage Saver still applies its usage behaviour to the larger file. |

In short: **size is the multiplier's job; behaviour is the profile's job.** The dashboard shows both, and any cross-suggestion is a suggestion, not a silent change.

---

## 11. VYRA RESOURCE INTELLIGENCE (directive §12) — the future

RAM Expansion is the first component of the broader VYRA RESOURCE INTELLIGENCE feature. The directive's recommendation is adopted: **keep the 2× target as the default policy, but make it a maximum target subject to available storage and actual workload needs** (which is exactly what the multiplier + shortfall logic already does — 1×/2×/3× is the user-facing form of that flexibility).

| RESOURCE INTELLIGENCE component | Status | Relationship to RAM Expansion |
|---|---|---|
| RAM allocation + virtual memory | **THIS SUBSYSTEM (Phase 1 design)** | The foundation: the detector, the status file, the pressure signal, and the Settings page are the plumbing the other components reuse. |
| ZRAM compression | **THIS SUBSYSTEM** | Tier 2, already designed here. |
| CPU scheduling | NOT STARTED | Future: a scheduler policy (e.g. `systemd` CPU weight / `tuned` profiles) driven by the same pressure signal. The `tuned`/`tuned-ppd` items already listed in the ISO split Part 2 design are the starting point. |
| GPU memory | NOT STARTED | Future: VRAM reporting + a policy for GPU-backed workloads (Arena, HIVE GPU offload). Needs VRAM detection, which `hardware-report.py` does not do yet. |
| AI model loading | NOT STARTED (HIVE) | HIVE consumes the pressure signal (§8). Resource Intelligence is the coordinator that lets HIVE, Arena, and the desktop negotiate memory instead of each grabbing it. |
| Storage caching | NOT STARTED | Future: page-cache policy and I/O scheduling driven by the same device ranking (NVMe > SATA > HDD) the swap allocator already computes. |
| Background processes | NOT STARTED | Future: background-task throttling under memory pressure (systemd resource control / `systemd-oomd` policy). |

Design rule for the future: every new component reads the same status file and the same detector, and no component manages another component's resource. RAM Expansion owns swap; HIVE owns models; a future CPU component owns scheduling. Coordination happens through the shared pressure signal, not through one component reaching into another's state.

---

## 12. Testing plan (directive §9 acceptance criteria, mapped to concrete tests)

All tests run on an **installed** system unless marked "live". No test risks user data: tests use a scratch disk / VM disk, never the owner's physical drives.

| # | Acceptance criterion (directive §9) | Concrete test | Where it runs |
|---|---|---|---|
| 1 | Correctly detects physical RAM | Boot a VM with 4 GB, 8 GB, and 16 GB RAM; compare the engine's detected RAM against `/proc/meminfo` MemTotal. Must match exactly. | QEMU TCG (4 GB guest exists) + a real machine for 16 GB. |
| 2 | Calculates the 2× target | For each RAM size × each multiplier (1×/2×/3×), check `target = M × R` in the status file. Table-driven, no manual arithmetic. | Any boot (scripted). |
| 3 | Creates the appropriate virtual-memory allocation | After first boot on a fresh install, check `/proc/swaps` shows the expected file at the expected size and priority, and the fstab line exists. | Installed system in QEMU (with a virtual disk) + a real machine. |
| 4 | Activates swap automatically at boot | Reboot; check `/proc/swaps` without any manual command. Repeat 3×. | Installed system in QEMU + a real machine. |
| 5 | Survives system updates | `bootc switch` to a new deployment (or a staged update); reboot; check the swap file, config, and fstab entry are intact and active. | Installed system with two deployments (needs a real or QEMU-installed system, not the live ISO). |
| 6 | Survives bootc deployments and rollbacks | After (5), `bootc rollback`; reboot; check the swap file and config are intact and active under the old deployment. | Same as (5). |
| 7 | Correctly identifies HDD vs SSD storage | Present a virtio-blk disk (rotational=0) and a virtual HDD (rotational=1, e.g. an IDE/SATA virtual disk); check the engine ranks the SSD first and reports the correct tier for each. Real HDD vs NVMe distinction needs a physical machine with both. | QEMU (partial) + a physical machine with an HDD and an NVMe (needs owner hardware). |
| 8 | Preserves existing files and partitions | Install on a disk with pre-existing user files in `/home` and a pre-existing swap partition; run the engine; verify no file is modified/deleted and the partition is untouched (checksum a sample of files before/after). | Installed system in QEMU. |
| 9 | Respects storage safety margins | Fill the test disk to <15% free, then run the engine; verify no swap file is created (or the existing one is left alone) and the shortfall is reported. Then free space and verify provisioning resumes. | Installed system in QEMU. |
| 10 | Reports insufficient storage accurately | Same setup as (9), with a target larger than available: verify the status file's `shortfall` equals `target - provisioned` exactly, and the dashboard shows the reason. | Installed system in QEMU. |
| 11 | Works without internet connectivity | Boot with networking disabled; verify the engine provisions swap and the dashboard loads (all local, no network calls). | Installed system in QEMU (no network). |
| 12 | Integrates with VYRA HIVE | **Cannot be tested until HIVE exists.** When HIVE CORE lands, verify it reads `status.json`, sheds load under induced pressure, and picks a smaller model when `effective_headroom` is low. Until then, verify the status file's schema is stable and documented. | Deferred to HIVE Phase 2+. |
| 13 | Does not double-count ZRAM | Check the dashboard's "virtual memory" number equals `D` (disk only) and its "total swap" equals `Z + D`, with ZRAM on a separate labelled line. Check HIVE's `effective_headroom` uses the §6 formula. Scripted assertion against the status file. | Any boot (scripted). |
| 14 | Does not cause uncontrolled disk consumption | Run the engine 10× in a row (simulating repeated boots); verify the swap file is created once and not grown on each run (size stable, one file, no duplicates). | Installed system in QEMU. |
| 15 | Recovers from failed swap activation | Corrupt the swap file (truncate it), then reboot; verify the engine detects the bad file, recreates it, activates it, and logs the recovery. Also test with the file deleted and with `/var/swap` missing. | Installed system in QEMU. |
| 16 | Live session: ZRAM only, no disk swap | Boot the live ISO; verify ZRAM is active (`/proc/swaps` shows zram0) and no disk swap file is created anywhere (check for `/var/swap/` — must not exist — and no fstab swap line). | Live ISO in QEMU (run-25 ISO or later). |
| 17 | Controlled memory-pressure test | Induce pressure in a VM (e.g. a memory-hog process in a cgroup with a limit, or `stress-ng --vm`), verify: PSI rises in the status file, ZRAM fills before disk swap (check `/proc/swaps` Used columns), the system stays responsive, and no user data is touched. **Never run a pressure test on the owner's physical machine without explicit approval.** | QEMU VM only. |

### What cannot be tested in this VM (honest limits)

- **Real NVMe vs SATA vs HDD ranking** — QEMU's virtio-blk presents as non-rotational; a real HDD's behaviour (slow spill, SMART warnings) cannot be reproduced. Needs a physical machine with a spinning disk.
- **Real SMART / disk-health paths** — QEMU virtual disks report no SMART data. The health-monitoring code path can only be exercised on physical hardware.
- **Real swap performance** (NVMe spill latency, HDD thrash) — TCG emulation is ~8–12× slower than hardware and its timing is meaningless for performance claims. Functional correctness only.
- **bootc update/rollback survival** — needs an installed system with two deployments; the live ISO cannot test it. A QEMU-installed system (install the ISO to a virtual disk, then stage a second deployment) is the way to test it.
- **HIVE integration** — HIVE does not exist yet.

---

## 13. Open questions / decisions needed from the owner

| # | Question | Recommendation | Why it matters |
|---|---|---|---|
| 1 | **Hibernation (suspend-to-disk): in scope?** The directive does not mention it. A 2×/3× swap file is large enough for hibernation on most machines, but hibernation also needs a resume offset (`btrfs inspect-internal map-swapfile -r`), a kernel cmdline `resume=`/`resume_offset=`, and initramfs support. | **Out of scope for Phase 1.** Ship RAM Expansion without hibernation; revisit as a separate decision once the swap tiers are proven. Do not set a resume offset now (a half-configured hibernation is worse than none). | Decides whether the engine writes resume offsets and whether the installer offers hibernation. |
| 2 | **Delivery route: core image or pack?** The engine is small (scripts + units); the dashboard is the larger piece. | **Engine in the core image (Part 1, Stability); dashboard delivery decided in Phase 2** (core if it stays small, pack if it grows). The engine does not gate on the dashboard — a headless engine with a working CLI is shippable before the Settings page lands. | Same gating decision as HIVE/Compat (pack-vs-core). Should be decided once, with those. |
| 3 | **Victus SKU (still pending).** Needed to validate NVMe detection, real swap behaviour, and SMART health paths on the primary target. | Owner to supply the exact SKU (as already requested for HIVE/Compat). | Without it, NVMe/HDD ranking and health monitoring are validated on QEMU + generic hardware only. |
| 4 | **First-boot vs install-time provisioning.** Should the swap file be created by Anaconda at install time, or by the engine at first boot? | **First boot (engine).** Simpler, survives the installer-GUI defect, works on already-installed systems, and keeps the installer from owning swap policy. The installer does nothing about swap. | Decides whether `configure_iso.sh` / `vyra.conf` gain any swap content (recommendation: none). |
| 5 | **Storage Saver: usage-only, or may it shrink the provisioned file?** (§10) The design says usage-only + a suggestion the user confirms. | **Usage-only (as designed).** A profile silently shrinking a file the user explicitly sized would violate the "manual changes must have validation and confirmation" rule. | Confirms the profile/multiplier independence rule. |
| 6 | **The 15% floor on very small disks.** On a 32 GB internal disk the 15% floor (~4.8 GiB) plus the OS image leaves ~22 GiB — workable. On a disk that is already >85% full before install, the engine provisions nothing. Is that acceptable, or should there be a minimum-swap override for tiny disks? | **Acceptable as designed** (provision nothing, report the shortfall). A minimum-swap override would violate the storage-protection rules. Flagging it here so the owner can disagree explicitly if they want a different trade-off. | Decides the behaviour on nearly-full small disks. |
| 7 | **Part 1 size budget (standing, undecided).** The live ISO is ~3.0 GiB against a ≤1.9 GiB budget. RAM Expansion adds almost nothing to the image (scripts + units + a Settings page), so it does not move the budget — but it also does not fix it. | No action from RAM Expansion. Noted so the budget decision is not mistaken for a RAM Expansion blocker. | Keeps the size decision where it belongs (owner, once, for all subsystems). |

---

## 14. Status table (directive §18 labels)

| Area | Status |
|---|---|
| This Phase 1 discovery + design | IMPLEMENTED |
| Current-state audit (no swap today) | IMPLEMENTED (package evidence; runtime confirmation pending in Phase 2) |
| Btrfs / Fedora / bootc constraint verification | IMPLEMENTED (sources cited in §3) |
| Allocation algorithm design | IMPLEMENTED (this document, §5) |
| Tier accounting formula (no double-counting) | IMPLEMENTED (§6) |
| HIVE integration interface | IMPLEMENTED (design only, §8; HIVE itself NOT STARTED) |
| Dashboard design (Settings → RAM Expansion, 1×/2×/3×) | IMPLEMENTED (design only, §9) |
| Profiles + multiplier interaction | IMPLEMENTED (§10) |
| VYRA RESOURCE INTELLIGENCE mapping | IMPLEMENTED (design only, §11) |
| Testing plan | IMPLEMENTED (§12) |
| Allocation engine (code) | NOT STARTED |
| ZRAM config in the image | NOT STARTED |
| Swap file provisioning on installed systems | NOT STARTED |
| Dashboard (code) | NOT STARTED |
| `hardware-report.py` extension | NOT STARTED |
| `systemd-oomd` evaluation | NOT STARTED (Phase 2) |
| Hibernation | NOT STARTED (owner decision, §13 Q1) |
| Live-session ZRAM verification | NOT STARTED (test 16, §12) |

---

## 15. Sources

- `~/workspace/vyra-os/VYRA-RAM-EXPANSION-Directive-SOURCE.md` (the directive, read in full).
- `Vyra-Foundation/Containerfile` (300 lines, read in full — package list, services, branding phases, no swap/ZRAM config).
- `Vyra-Foundation/artifacts/vyra-os-0.1.0-dev-packages.txt` (1,347 packages — grepped for zram/swap/systemd/btrfs/oom/smartmontools/nvme/udisks/python/polkit).
- `Vyra-Foundation/config/bootc-image-builder.toml` (qcow2 smoke-test only; user `vfm`; anaconda-iso retired).
- `Vyra-Foundation/installer/Containerfile.live`, `installer/iso.yaml`, `iso_files/configure_iso.sh`, `iso_files/vyra.conf` (live session, GRUB entries, Anaconda profile: Btrfs, `zstd:1`, no swap).
- `Vyra-Foundation/scripts/hardware-report.py` (performance/storage classes, detection scope — extend, don't duplicate).
- `Vyra-Foundation/docs/HIVE_PHASE1_DISCOVERY.md` (no AI in image; models not in Part 1; live-session limits; bootc layout; extend `hardware-report.py`).
- `Vyra-Foundation/docs/ISO_SPLIT_PACKS.md` (Part 2 already lists `zram-generator`; Part 1 budget ≤1.9 GiB, already exceeded; live-ISO tension).
- `Vyra-Foundation/docs/COMPATIBILITY_AUDIT.md` (kernel/drivers, input, Store — cross-referenced, not re-audited).
- Btrfs wiki — Swapfile: https://btrfs.readthedocs.io/en/latest/Swapfile.html (single-device, single data profile, no snapshot, NOCOW + preallocated, `btrfs filesystem mkswapfile`, balance/scrub impact, "especially discouraged for root filesystem").
- Fedora Discussion — "Optimize zram setup for high RAM systems": https://discussion.fedoraproject.org/t/optimize-zram-setup-for-high-ram-systems/190868 (Fedora default `zram-size = min(ram, 8192)`; `/usr/lib/systemd/zram-generator.conf` from `zram-generator-defaults`).
- Fedora Discussion — "Make ALL of RAM be zram?": https://discussion.fedoraproject.org/t/make-all-of-ram-be-zram/130286 (same defaults file; `compression_algorithm = zstd` seen in the file).
- Fedora Change — SwapOnZRAM: https://fedoraproject.org/w/index.php?title=Changes/SwapOnZRAM&diff=prev&oldid=578006 (three components: generator, default config, no swap partition; Anaconda creates no swap for default installs).
- zram-generator upstream: https://github.com/systemd/zram-generator (generator-based, config precedence, `zram-size` default `min(ram / 2, 4096)`, `zram-resident-limit`, `swap-priority`).
- bootc — Filesystem: https://bootc.dev/bootc/bootc-filesystem.7.html (`/usr` read-only image; `/etc` writable + three-way merge; `/var` writable + persists; image `/var` content not re-applied on later deployments).
- Owner direction 2026-11-27 00:23 EST: dashboard at Settings → RAM Expansion; multiplier 1×/2×/3×, 2× default (folded into §9–§10).
