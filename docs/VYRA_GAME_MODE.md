# VYRA Game Mode + VYRA ARENA — implementation record (build 29)

Game Mode is the gaming face of Vyra OS. It landed in build 29 as the
in-image foundation under the Arena game center the owner depicted
(`vyra-design/vyra-arena-game-center.jpg`).

## What Game Mode is

Three Fedora 45 tools, all in Fedora's own repos (no RPM Fusion needed),
plus the Arena launcher:

| Tool | Fedora 45 version (verified Nov 2026) | Job |
|---|---|---|
| GameMode (`gamemode`, Feral Interactive) | 1.8.2-5.fc45 (x86_64 + i686) | Temporary performance tuning while a game runs: CPU governor, I/O priority, process renice, GPU mode, screensaver inhibit. A game requests it via `gamemoderun`. |
| Gamescope (`gamescope`, Valve) | 3.16.31-1.fc45 (x86_64) | Fullscreen micro-compositor: forced resolution, scaling, frame cap. The game runs inside it. |
| MangoHud (`mangohud`) | 0.8.3~rc1-4.fc45 (x86_64 + i686) | FPS / frame-time / CPU / GPU / temperature overlay, with CSV logging. Under Gamescope it runs as `--mangoapp`, not as a separate prefix. |

The 32-bit builds matter because older games are 32-bit processes that
need a matching overlay library (Fedora gaming guide, Nov 2026 run).

## The Arena launcher (`scripts/vyra-arena.py`)

Python 3 stdlib only, same conventions as `vyra-compat.py` (refuses
root, JSON in user data, `--menu`, self-test). It is the first real
Arena code: before build 29, VYRA ARENA was a concept mockup only
(`vyra-design/mood-board/04_vyra_arena.jpg`, replica label 4).

- **Library — real games only.** Two sources: VYRA COMPAT profiles
  (`~/.local/share/vyra/compat/profiles/*.json`) and Arena game entries
  (`~/.local/share/vyra/arena/games/*.json`, added with
  `vyra-arena game add <name> <command>`). Concept titles from the
  design mockups (Vanguard: Chronicles, Cyber Arena, Shadow of the
  Eclipse, Wasteland Legends, Skyward) are filtered out if they ever
  slip into a profile — the harness plants one deliberately and checks
  it never surfaces.
- **Featured** = the most recently played real game (from
  `history.json`); the first library game if nothing has been played;
  none if the library is empty.
- **Per-game profiles** (`~/.local/share/vyra/arena/profiles/<name>.json`):
  `{gamemode, mangohud, gamescope, width, height, fps_cap, env}`.
  A `null` field means "follow Game Mode".
- **Game Mode state** (`game-mode.json`): while ON, launches default to
  all three tools on; while OFF they default off unless the per-game
  profile turns them on.
- **Launch construction** (verified end-to-end with stub tools):
  `gamemoderun gamescope -w 1280 -h 800 -r 60 --mangoapp -- <game>`.
  A tool that is not installed is reported as a warning, never faked
  into the command. A game whose engine is not installed (e.g. a Lutris
  game with no slug, a Steam game with no app id) is refused with the
  fix, not launched.
- **The `gamemode` group.** GameMode's polkit rule lets group members
  change the CPU governor without a password prompt. The live user is
  not in the group by default — the launcher reports it and prints the
  fix (`sudo usermod -aG gamemode $USER`, then log out and back in).
  The image cannot add the live user to the group at build time (the
  live user does not exist in the image); the first-boot / installer
  step must do it.
- **Friends / Party / Achievements / Cloud Gaming: no backend yet.**
  `status` and the menu report them as unavailable. Nothing here is a
  real person online.

Desktop entry: `vyra-branding/applications/org.vyra.arena.desktop`
("VYRA ARENA", `konsole -e /usr/share/vyra/vyra-arena.py --menu`).

## Verification (build 29, dev host, user `nobody`)

- `arena-test.py`: **17 checks, 0 failed, 5 info — HARNESS PASS.**
  Covers status JSON, library from fixture compat profiles, the
  concept-title filter, featured, profile round-trip, Game Mode on/off,
  dry-run launch, refusal of unknown games, `game add`, and the
  built-in self-test.
- End-to-end wrap check with stub `gamemoderun` / `gamescope` /
  `mangohud` on PATH: the dry-run command is exactly
  `gamemoderun gamescope -w 1280 -h 800 -r 60 --mangoapp -- /usr/bin/true`.
- `vyra-device-check.py check retroid-pocket-5`: PASS (see
  `docs/RETROID_POCKET_5.md`).

## What is NOT verified yet

- No game has been launched under Game Mode on a booted Vyra image
  (the harness is dry-run only; the tools are in the image from build
  29). Run 29's boot test must launch a real game and confirm the
  overlay + governor change.
- The Qt/QML Arena app that renders the owner's depiction (sidebar,
  Featured hero, library grid, Friends / Party / Achievements panels)
  is NOT built — the interactive HTML replica is the design reference
  for it. The depiction's friends, party and achievements are concept
  data; the replica labels them as such.
- Game Mode on the Retroid Pocket 5 (ARM64) is untested — there is no
  ARM64 Vyra image yet (see `docs/RETROID_POCKET_5.md`).

## Size

Verified 2026-11-30 from the Fedora 45 repodata (release + updates repos,
streamed and parsed — the two backgrounded verification runs were interrupted
by a runtime restart and re-run to completion): the five Game Mode packages
the Containerfile installs total **24,344,032 bytes installed (~23.2 MiB)**,
not the +~60 MB estimated in the register.

| Package | Version (highest across base + updates) | Installed |
|---|---|---|
| gamemode.x86_64 | 1.8.2-5.fc45 | 306,072 B |
| gamemode.i686 | 1.8.2-5.fc45 | 303,580 B |
| mangohud.x86_64 | 0.8.3~rc1-4.fc45 | 9,474,392 B |
| mangohud.i686 | 0.8.3~rc1-4.fc45 | 10,042,793 B |
| gamescope.x86_64 | 3.16.31-1.fc45 (updates repo; release repo has 3.16.29) | 4,217,195 B |

That is the packages themselves; their dependencies add more on top, so the
final image-size delta still comes from the run-29 build log. The core ISO
was ~3.02 GiB at run 27 and the owner accepted that as Part 1.
