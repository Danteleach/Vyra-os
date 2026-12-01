# VYRA APP STRATEGY

**Standing rule (owner, 2026-11-30):** when we design apps or games for
VyraOS, basic applications are **web-based apps built with our current
methods**, and premium, dedicated software for creatives and enthusiasts is
**Linux-based apps designed to only work with VyraOS**.

## Basic applications — web-based

- Built the way we already build: single self-contained HTML files (inline
  CSS, no build step), deployed on EdgeOne Pages — the same method as the
  VyraOS landing page, the Elysium portal, and the VYRA ARENA game-center
  replica.
- For everyday, basic tools: the Store front end, the Arena game-center UI,
  settings panels, dashboards, documentation, and simple utilities.
- Web apps run anywhere the OS can show a page, cost nothing to host, and
  need no install. They are the default for anything that does not need
  deep system access.
- The interactive HTML replica of a native app is the design reference for
  that app — the replica comes first, the native app follows it.

## Premium software — native Linux, VyraOS-only

- Built as native Linux apps (Qt/QML first — the OS is KDE Plasma/Qt6) that
  are **designed to only work with VyraOS**: they depend on Vyra services,
  Vyra paths, and the Vyra identity, and are not ported to other distros.
- For dedicated software for creatives and enthusiasts: the VYRA ARENA
  game-center app (the Qt/QML app behind the replica), the VYRA COMPAT
  Compatibility Center, the VYRA STORE app, the HIVE local-AI experience,
  VYRA INPUT, and any pro creative tool we ship.
- These apps ship in the image or as `.vyrapack` packs (see
  `docs/VYRA_PACK_FORMAT.md`), never as web pages. They get the deep system
  access web apps cannot have: GameMode/Gamescope/MangoHud control, Flatpak
  management, device and input access, local AI (Ollama + Qwen3.5), and the
  HIVE.
- VyraOS-only is a design choice, not a technical accident: the premium
  software is part of what makes VyraOS itself worth running. It is never
  silently re-targeted at generic Linux.

## How the two layers meet

- A web app may be the front end for a native service (for example, the
  Arena replica's panels read the Arena launcher's real library through the
  native layer when it exists).
- The game catalogue (`vyra-branding/store/games-catalogue.json`) and the app
  catalogue (`vyra-branding/store/catalogue.json`) are data both layers read:
  the Store (native, premium) installs from them, and a web Store front end
  can display them.
- When in doubt: if the user can do it in a browser tab, build it web. If it
  needs the OS, build it native and VyraOS-only.
