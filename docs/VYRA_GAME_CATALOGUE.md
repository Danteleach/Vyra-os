# VYRA GAME CATALOGUE

**File:** `vyra-branding/store/games-catalogue.json` (installed in the image at
`/usr/share/vyra/store/games-catalogue.json`)
**Built by:** `scripts/build-games-catalogue.py` (re-runnable; source of truth is
the Flathub appstream collection)
**Version:** 1.0 — 2026-11-30

## Structure (owner, 2026-11-30)

Same as the app store catalogue: **10 categories, 12 games each, 120 games
total. The top 10 games in each category are starred (100 starred)** — they get
a special star, a trust certificate, and featured ratings/comments. The other
2 games per category get ratings and a comment section only. Ratings and
comments are placeholders (`null` / empty) until real Store data exists.

| Category | Games | Starred |
|---|---|---|
| Action & Arcade | 12 | 10 |
| Adventure | 12 | 10 |
| Strategy | 12 | 10 |
| Role-Playing | 12 | 10 |
| Simulation | 12 | 10 |
| Racing & Sports | 12 | 10 |
| Puzzle & Logic | 12 | 10 |
| Shooters | 12 | 10 |
| Platformers | 12 | 10 |
| Board, Card & Family | 12 | 10 |

## Install rule (owner, 2026-11-30)

**Flatpak by default — one-click instant install from the Store.** Every entry
is `source_repository: Flathub`, `install_method: Flatpak (Flathub)`. No game
needs a manual build, a repo hop, or a command line. The Flathub remote is
already configured in the image (VYRA COMPAT, build 28).

## What counts as a game here

- **Open source only.** Every entry's licence was read from Flathub's
  appstream metadata and mapped to `Open source (<licence>)`. Proprietary and
  non-commercial (NC/ND) licences are excluded.
- **Fully playable out of the box.** No game needs commercial data files.
  Engines and players that need another game's data are EXCLUDED, even when
  they sit in the app store's Games category: OpenMW (Morrowind), GZDoom /
  UZDoom (Doom WADs), OpenRCT2, CorsixTH, VCMI, fheroes2, ioquake3, Dhewm 3,
  Yamagi Quake II, DevilutionX, Crispy/Chocolate Doom, Quakespasm, Hexen II,
  RBDOOM-3-BFG, Return to Castle Wolfenstein, Q-Zandronum, Doomsday,
  OpenJKDF2, The Force Engine, Exult, Commander Genius, GemRB, EasyRPG
  Player, OpenMadoola, Odamex, ScummVM, AMC Squad, doukutsu-rs, Zelda3
  (needs the original ROM), and the Thrive launcher (downloads the game on
  first run).
- **No launchers, frontends, mod tools, or service clients.** Heroic, Lutris,
  RetroArch, Prism Launcher, Steam, itch, Moonlight, ProtonPlus, and the
  Minecraft / Roblox / GeForce NOW clients stay in the app store's Games
  category (or out of the catalogues entirely) — they are tools, not games.
- **No duplicate clients** of the same game (FreeCiv Qt only, SRB2Kart only).
- **Starred = the 10 most prominent games in the category** (well-known titles
  first, then alphabetical). The ranking is the builder's judgement by
  prominence; the owner can re-rank. The 2 unstarred games per category are
  real, verified games — they simply are not in the top 10.

## Verification (2026-11-30)

- Source: the full Flathub appstream collection (`dl.flathub.org/repo/
  appstream/x86_64/appstream.xml.gz`, 800 game components), filtered to
  589 open-source, non-tool games.
- Every one of the 120 picked IDs was checked against the Flathub appstream
  API and returned 200 with its name, summary, and licence. Zero failures.
- The app store's Games category keeps its own 12 entries (launchers included);
  7 of its games also appear here (0 A.D., SuperTuxKart, OpenTTD, Luanti,
  Endless Sky, Battle for Wesnoth, plus GZDoom which is engine-only here and
  therefore NOT in the game catalogue). Luanti uses its current Flathub ID
  `org.luanti.luanti` (the app store still lists the old `net.minetest.Minetest`).

## What is NOT verified yet

- No game has been installed or launched from the catalogue on a booted Vyra
  image yet. The run-29 boot test must install at least one starred game per
  category from the Store/Flatpak and launch it.
- Ratings, comments, and featured comments are placeholders. The Store app
  (not built yet) fills them from real data.
