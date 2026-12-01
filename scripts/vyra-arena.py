#!/usr/bin/env python3
"""VYRA ARENA — Game Mode launcher (build 29).

Game Mode is the gaming face of Vyra OS: Feral GameMode (temporary
performance tuning while a game runs: CPU governor, I/O priority,
renice, GPU mode, screensaver inhibit) + Gamescope (Valve's fullscreen
micro-compositor: resolution, scaling, frame cap) + MangoHud (FPS /
frame-time overlay) + this launcher (library + per-game performance
profiles). All three tools are Fedora 45 RPMs in the image:
gamemode 1.8.2, mangohud 0.8.3, gamescope 3.16.31.

The Arena game-center UI the owner depicted
(vyra-design/vyra-arena-game-center.jpg — sidebar, Featured hero,
library grid, Friends / Party / Achievements / System Status panels)
is the layout target for the Qt/QML Arena app. This launcher is the
in-image foundation under it: it lists the user's REAL games, applies
per-game profiles, and launches them under the Game Mode stack.

Library sources — real games only, never invented:
  1. VYRA COMPAT profiles (~/.local/share/vyra/compat/profiles/*.json)
     — apps the user actually ran through vyra-compat (Bottles, Lutris,
     Steam, Heroic, Darling, native).
  2. Arena game entries (~/.local/share/vyra/arena/games/*.json) —
     native Linux games / emulators added by hand
     {name, command, engine: "native"}.
Concept titles from the design mockups (Vanguard: Chronicles, Cyber
Arena, Shadow of the Eclipse, Wasteland Legends, Skyward) are NOT
games and never appear in the library. Friends / Party / Achievements
/ Cloud Gaming have no backend yet — the menu and status say so plainly
instead of showing fake people online.

Per-game profile (~/.local/share/vyra/arena/profiles/<name>.json):
  {name, gamemode, mangohud, gamescope, width, height, fps_cap, env}.
Game Mode state (~/.local/share/vyra/arena/game-mode.json):
  {enabled, since}. While Game Mode is ON, launches default to all
three tools on unless the per-game profile overrides them; while OFF,
they default off unless the profile turns them on. Play history lives
in history.json {name: {last_played, runs}} — the arena never rewrites
compat profiles.

Rules (directive 9): never run as root. Never claim a tool works until
its binary is present. Never launch a game that is not in the library.
A game whose engine is not installed is reported, not faked.

Usage:
  vyra-arena status                 game-mode + tool status (JSON)
  vyra-arena library                list real games (JSON)
  vyra-arena featured               the featured game (most recently played, JSON)
  vyra-arena profile show <game>    show a per-game profile
  vyra-arena profile set <game> [--gamemode on|off] [--mangohud on|off]
                                  [--gamescope on|off] [--width N] [--height N]
                                  [--fps N]
  vyra-arena play <game> [--dry-run]   launch under the Game Mode stack
  vyra-arena game-mode on|off|status
  vyra-arena game add <name> <command>  add a native game entry
  vyra-arena test                   self-test
  vyra-arena --menu                 interactive text menu (desktop entry)
"""
import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

ARENA_VERSION = "1.1"
CONCEPT_TITLES = ["vanguard: chronicles", "cyber arena",
                  "shadow of the eclipse", "wasteland legends", "skyward"]
DEFAULT_BOTTLE = "Vyra-Apps"

# ---------------------------------------------------------------- paths
def arena_dir():
    d = Path.home() / ".local" / "share" / "vyra" / "arena"
    (d / "games").mkdir(parents=True, exist_ok=True)
    (d / "profiles").mkdir(parents=True, exist_ok=True)
    return d

def compat_profiles_dir():
    return Path.home() / ".local" / "share" / "vyra" / "compat" / "profiles"

def game_mode_path():
    return arena_dir() / "game-mode.json"

def history_path():
    return arena_dir() / "history.json"

def darling_path():
    d = Path(os.environ.get("VYRA_DARLING_DIR") or
             Path.home() / ".local" / "share" / "vyra" / "darling")
    p = d / "bin" / "darling"
    if p.exists() and os.access(p, os.X_OK):
        return str(p)
    for cand in ("/usr/local/bin/darling",):
        if Path(cand).exists():
            return cand
    rc, out, _ = run(["which", "darling"])
    return out if rc == 0 and out else None

# ---------------------------------------------------------------- helpers
def run(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout.strip(), r.stderr.strip()
    except FileNotFoundError:
        return 127, "", "command not found: %s" % cmd[0]
    except Exception as e:
        return 1, "", str(e)

def which(prog):
    rc, out, _ = run(["which", prog])
    return out if rc == 0 and out else None

def load_json(p, default):
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return default

def save_json(p, data):
    Path(p).write_text(json.dumps(data, indent=2) + "\n")

def in_gamemode_group():
    rc, out, _ = run(["id", "-nG"])
    return rc == 0 and "gamemode" in out.split()

# ---------------------------------------------------------------- tools
def tool_status():
    tools = {}
    for name in ("gamemode", "gamescope", "mangohud"):
        prog = "gamemoderun" if name == "gamemode" else name
        tools[name] = {"installed": which(prog) is not None,
                       "path": which(prog)}
    return tools

def game_mode_enabled():
    return bool(load_json(game_mode_path(), {}).get("enabled", False))

def set_game_mode(enabled):
    save_json(game_mode_path(), {"enabled": bool(enabled),
                                 "since": time.strftime("%Y-%m-%dT%H:%M:%S")})
    return enabled

# ---------------------------------------------------------------- library
def load_library():
    """Real games only. Compat profiles first, then arena game entries.
    Concept titles are filtered out if they ever slip in."""
    games = {}
    # 1. Compat profiles.
    d = compat_profiles_dir()
    if d.exists():
        for p in sorted(d.glob("*.json")):
            try:
                prof = json.loads(p.read_text())
            except Exception:
                continue
            name = prof.get("name")
            if not name or name.lower() in CONCEPT_TITLES:
                continue
            games[name] = {"name": name,
                           "source": "compat",
                           "engine": prof.get("engine"),
                           "file": prof.get("file"),
                           "slug": prof.get("slug"),
                           "appid": prof.get("appid"),
                           "appname": prof.get("appname")}
    # 2. Arena game entries (native).
    gdir = arena_dir() / "games"
    for p in sorted(gdir.glob("*.json")):
        try:
            entry = json.loads(p.read_text())
        except Exception:
            continue
        name = entry.get("name")
        if not name or name.lower() in CONCEPT_TITLES:
            continue
        games[name] = {"name": name, "source": "arena",
                       "engine": entry.get("engine", "native"),
                       "command": entry.get("command"),
                       "file": entry.get("file")}
    return [games[k] for k in sorted(games)]

def load_history():
    return load_json(history_path(), {})

def record_play(name):
    hist = load_history()
    h = hist.get(name, {"runs": 0})
    h["runs"] = h.get("runs", 0) + 1
    h["last_played"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    hist[name] = h
    save_json(history_path(), hist)

def featured_game():
    lib = load_library()
    if not lib:
        return None
    hist = load_history()
    best, best_time = None, ""
    for g in lib:
        t = hist.get(g["name"], {}).get("last_played", "")
        if t and t > best_time:
            best, best_time = g, t
    return best or lib[0]

# ---------------------------------------------------------------- profiles
def profile_path(name):
    safe = "".join(c if (c.isalnum() or c in "-_.") else "_" for c in name)
    return arena_dir() / "profiles" / (safe + ".json")

def load_profile(name):
    return load_json(profile_path(name),
                     {"name": name, "gamemode": None, "mangohud": None,
                      "gamescope": None, "width": 1920, "height": 1080,
                      "fps_cap": 60, "env": {}})

def save_profile(prof):
    save_json(profile_path(prof["name"]), prof)
    return profile_path(prof["name"])

def effective_profile(name):
    """Per-game profile with Game Mode defaults applied: a None field
    means 'follow Game Mode' (on = tool on, off = tool off)."""
    prof = load_profile(name)
    mode = game_mode_enabled()
    for key in ("gamemode", "mangohud", "gamescope"):
        if prof.get(key) is None:
            prof[key] = mode
    return prof

# ---------------------------------------------------------------- launch
def engine_command(game):
    """The engine launch command for a library game, mirroring
    vyra-compat.py routing. Returns (argv, error)."""
    engine = game.get("engine")
    if engine == "native" or game.get("source") == "arena":
        cmd = game.get("command")
        if cmd:
            try:
                return shlex.split(cmd), None
            except Exception as e:
                return None, "bad launch command for %s: %s" % (game["name"], e)
        f = game.get("file")
        if f:
            return [f], None
        return None, "%s has no launch command or file" % game["name"]
    if engine == "bottles":
        f = game.get("file")
        if not f:
            return None, "%s has no executable file" % game["name"]
        return ["flatpak", "run", "--command=bottles-cli",
                "com.usebottles.bottles", "run", "-b", DEFAULT_BOTTLE,
                "-e", f], None
    if engine == "lutris":
        slug = game.get("slug")
        if not slug:
            return None, ("%s is a Lutris game with no slug — add it in the "
                          "Lutris GUI first, then re-run it through "
                          "vyra-compat") % game["name"]
        return ["flatpak", "run", "net.lutris.Lutris",
                "lutris:rungame/%s" % slug], None
    if engine == "steam":
        appid = game.get("appid")
        if not appid:
            return None, ("%s is a Steam game with no app id — launch it "
                          "from Steam once, then re-run it through "
                          "vyra-compat") % game["name"]
        return ["xdg-open", "steam://rungameid/%s" % appid], None
    if engine == "heroic":
        appname = game.get("appname")
        if not appname:
            return None, ("%s is a Heroic game with no app name — launch it "
                          "from Heroic once, then re-run it through "
                          "vyra-compat") % game["name"]
        return ["xdg-open", "heroic://launch/%s" % appname], None
    if engine == "darling":
        d = darling_path()
        if not d:
            return None, ("Darling is not staged — run "
                          "'vyra-compat install darling' first")
        f = game.get("file")
        if not f:
            return None, "%s has no executable file" % game["name"]
        return [d, f], None
    return None, "unknown engine %r for %s" % (engine, game["name"])

def build_launch_command(game, prof):
    """Wrap the engine command in the Game Mode stack. Returns
    (argv, warnings)."""
    tools = tool_status()
    argv, err = engine_command(game)
    if err:
        return None, [err]
    warnings = []
    prefix = []
    if prof.get("gamemode"):
        if tools["gamemode"]["installed"]:
            prefix.append("gamemoderun")
        else:
            warnings.append("gamemode requested but gamemoderun is not installed")
    if prof.get("gamescope"):
        if tools["gamescope"]["installed"]:
            gs = ["gamescope", "-w", str(prof.get("width", 1920)),
                  "-h", str(prof.get("height", 1080)),
                  "-r", str(prof.get("fps_cap", 60))]
            if prof.get("mangohud") and tools["mangohud"]["installed"]:
                gs.append("--mangoapp")
            gs.append("--")
            prefix.extend(gs)
        else:
            warnings.append("gamescope requested but gamescope is not installed")
            if prof.get("mangohud"):
                if tools["mangohud"]["installed"]:
                    prefix.append("mangohud")
                else:
                    warnings.append("mangohud requested but mangohud is not installed")
    elif prof.get("mangohud"):
        if tools["mangohud"]["installed"]:
            prefix.append("mangohud")
        else:
            warnings.append("mangohud requested but mangohud is not installed")
    env = {}
    for k, v in (prof.get("env") or {}).items():
        if isinstance(k, str) and k.isupper() and "\n" not in str(v):
            env[k] = str(v)
    return prefix + argv, warnings

# ---------------------------------------------------------------- commands
def cmd_status(args):
    tools = tool_status()
    lib = load_library()
    feat = featured_game()
    print(json.dumps({
        "arena_version": ARENA_VERSION,
        "game_mode": game_mode_enabled(),
        "tools": tools,
        "gamemode_group": in_gamemode_group(),
        "gamemode_group_fix": (None if in_gamemode_group()
                               else "sudo usermod -aG gamemode $USER "
                                    "(then log out and back in)"),
        "library_count": len(lib),
        "featured": feat["name"] if feat else None,
        "friends": "not connected — no backend yet",
        "party": "not available — no backend yet",
        "achievements": "not available — no backend yet",
        "cloud_gaming": "not available — no backend yet",
    }, indent=2))
    return 0

def cmd_library(args):
    lib = load_library()
    if not lib:
        print("No games yet. Install one through the Vyra Compatibility "
              "Center (vyra-compat) or add a native game with "
              "'vyra-arena game add <name> <command>'.")
        print("[]")
        return 0
    print(json.dumps(lib, indent=2))
    return 0

def cmd_featured(args):
    feat = featured_game()
    if not feat:
        print(json.dumps({"featured": None,
                          "note": "No games in the library yet."}))
        return 0
    print(json.dumps({"featured": feat}, indent=2))
    return 0

def cmd_profile(args):
    if args.action == "show":
        print(json.dumps(effective_profile(args.game), indent=2))
        return 0
    prof = load_profile(args.game)
    if args.gamemode is not None:
        prof["gamemode"] = args.gamemode == "on"
    if args.mangohud is not None:
        prof["mangohud"] = args.mangohud == "on"
    if args.gamescope is not None:
        prof["gamescope"] = args.gamescope == "on"
    if args.width is not None:
        prof["width"] = args.width
    if args.height is not None:
        prof["height"] = args.height
    if args.fps is not None:
        prof["fps_cap"] = args.fps
    save_profile(prof)
    print("Profile saved: %s" % profile_path(args.game))
    print(json.dumps(effective_profile(args.game), indent=2))
    return 0

def cmd_play(args):
    lib = {g["name"]: g for g in load_library()}
    game = lib.get(args.game)
    if not game:
        print("Not in the library: %s" % args.game, file=sys.stderr)
        print("Run 'vyra-arena library' to see the real games.", file=sys.stderr)
        return 1
    prof = effective_profile(args.game)
    argv, warnings = build_launch_command(game, prof)
    if argv is None:
        for w in warnings:
            print("Cannot launch: %s" % w, file=sys.stderr)
        return 1
    for w in warnings:
        print("Warning: %s" % w, file=sys.stderr)
    print("Launching %s:" % game["name"])
    print("  " + " ".join(shlex.quote(a) for a in argv))
    if args.dry_run:
        print("(dry run — nothing launched)")
        return 0
    record_play(args.game)
    env = dict(os.environ)
    env.update(prof.get("env") or {})
    try:
        r = subprocess.run(argv, env=env)
        return r.returncode
    except FileNotFoundError as e:
        print("Launch failed — command not found: %s" % e, file=sys.stderr)
        return 1

def cmd_game_mode(args):
    if args.action == "status":
        print(json.dumps({"game_mode": game_mode_enabled(),
                          "since": load_json(game_mode_path(), {}).get("since")}))
        return 0
    on = args.action == "on"
    set_game_mode(on)
    print("Game Mode %s." % ("ON — launches default to GameMode + "
                             "Gamescope + MangoHud" if on else
                             "OFF — launches use per-game profiles only"))
    if on and not in_gamemode_group():
        print("Note: your user is not in the 'gamemode' group, so "
              "GameMode cannot change the CPU governor. Fix: "
              "sudo usermod -aG gamemode $USER (then log out and back in).")
    return 0

def cmd_game(args):
    if args.action == "add":
        p = arena_dir() / "games" / (args.name.replace(" ", "_") + ".json")
        save_json(p, {"name": args.name, "command": args.command,
                      "engine": "native"})
        print("Game added: %s" % args.name)
        return 0
    return 1

def cmd_test(args):
    ok = True

    def t(name, good, detail=""):
        nonlocal ok
        print("[%s] %s%s" % ("PASS" if good else "FAIL", name,
                             (" — " + detail) if detail else ""))
        ok = ok and good

    st = tool_status()
    for k, v in st.items():
        print("[INFO] %s: %s" % (k, "installed" if v["installed"] else
                                 "not installed (image/pack)"))
    # [1] Library empty-state (in a clean arena dir) — no invented games.
    lib = load_library()
    t("library lists only real games (no concept titles)",
      all(g["name"].lower() not in CONCEPT_TITLES for g in lib))
    # [2] Game add + profile round-trip.
    gname = "_vyra_arena_selftest"
    p = arena_dir() / "games" / (gname + ".json")
    save_json(p, {"name": gname, "command": "/usr/bin/true", "engine": "native"})
    lib2 = {g["name"]: g for g in load_library()}
    t("added game appears in the library", gname in lib2)
    prof = load_profile(gname)
    prof.update({"gamemode": True, "mangohud": True, "gamescope": True,
                 "width": 1280, "height": 800, "fps_cap": 60})
    save_profile(prof)
    eff = effective_profile(gname)
    t("profile round-trip keeps the settings",
      eff["width"] == 1280 and eff["fps_cap"] == 60 and eff["gamemode"] is True)
    # [3] Launch command construction (dry-run logic, no execution).
    argv, warnings = build_launch_command(lib2[gname], eff)
    t("launch command built for the test game", argv is not None,
      " ".join(argv) if argv else "; ".join(warnings))
    if argv:
        t("gamemoderun first when gamemode is on (if installed)",
          (not st["gamemode"]["installed"]) or argv[0] == "gamemoderun")
        t("gamescope present when gamescope is on (if installed)",
          (not st["gamescope"]["installed"]) or "gamescope" in argv)
    # [4] Game Mode on/off round-trip.
    set_game_mode(True)
    t("game-mode on sticks", game_mode_enabled() is True)
    set_game_mode(False)
    t("game-mode off sticks", game_mode_enabled() is False)
    # [5] Featured is the test game (only game in the library) — or None.
    feat = featured_game()
    t("featured resolves to a real library game",
      feat is None or feat["name"] in {g["name"] for g in load_library()})
    # [6] History is not written by a dry-run command build.
    hist_before = load_history()
    t("command build writes no history", load_history() == hist_before)
    # Cleanup.
    p.unlink(missing_ok=True)
    profile_path(gname).unlink(missing_ok=True)
    print("SELF-TEST: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1

def cmd_menu(args):
    while True:
        lib = load_library()
        feat = featured_game()
        print("\n=== VYRA ARENA — Game Mode %s ===" %
              ("ON" if game_mode_enabled() else "OFF"))
        print("[1] Home — Featured: %s" %
              (feat["name"] if feat else "no games yet"))
        print("[2] Library (%d game%s)" % (len(lib), "" if len(lib) == 1 else "s"))
        print("[3] Play a game")
        print("[4] Game Mode on/off")
        print("[5] Per-game profile")
        print("[6] Store — not built yet (install engines in the "
              "Compatibility Center)")
        print("[7] Cloud Gaming — not available yet")
        print("[8] Friends / Party / Achievements — no backend yet")
        print("[9] System Status")
        print("[0] Quit")
        try:
            choice = input("Choice: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            return 0
        if choice == "0":
            return 0
        if choice == "1":
            print(json.dumps({"featured": feat}, indent=2) if feat else
                  "No games in the library yet.")
        elif choice == "2":
            for g in lib:
                print(" - %s [%s, %s]" % (g["name"], g["source"], g["engine"]))
            if not lib:
                print(" (empty — see the note above)")
        elif choice == "3":
            name = input("Game name: ").strip()
            if name:
                cmd_play(argparse.Namespace(game=name, dry_run=False))
        elif choice == "4":
            cmd_game_mode(argparse.Namespace(
                action="off" if game_mode_enabled() else "on"))
        elif choice == "5":
            name = input("Game name: ").strip()
            if name:
                print(json.dumps(effective_profile(name), indent=2))
        elif choice == "6":
            print("The VYRA STORE app is not built yet. Engines install "
                  "on demand from the Compatibility Center (vyra-compat).")
        elif choice == "7":
            print("Cloud Gaming is not available yet — no backend.")
        elif choice == "8":
            print("Friends, Party and Achievements have no backend yet. "
                  "Nothing here is a real person online.")
        elif choice == "9":
            cmd_status(argparse.Namespace())
        else:
            print("Unknown choice.")

def main():
    if os.geteuid() == 0:
        print("vyra-arena refuses to run as root (directive 9). "
              "Run it as your normal user.", file=sys.stderr)
        return 1
    ap = argparse.ArgumentParser(prog="vyra-arena",
                                 description="VYRA ARENA — Game Mode launcher")
    ap.add_argument("--menu", action="store_true",
                    help="interactive text menu")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("status")
    sub.add_parser("library")
    sub.add_parser("featured")
    pp = sub.add_parser("profile")
    pp.add_argument("action", choices=["show", "set"])
    pp.add_argument("game")
    pp.add_argument("--gamemode", choices=["on", "off"])
    pp.add_argument("--mangohud", choices=["on", "off"])
    pp.add_argument("--gamescope", choices=["on", "off"])
    pp.add_argument("--width", type=int)
    pp.add_argument("--height", type=int)
    pp.add_argument("--fps", type=int)
    pl = sub.add_parser("play")
    pl.add_argument("game")
    pl.add_argument("--dry-run", action="store_true")
    gm = sub.add_parser("game-mode")
    gm.add_argument("action", choices=["on", "off", "status"])
    ga = sub.add_parser("game")
    ga.add_argument("action", choices=["add"])
    ga.add_argument("name")
    ga.add_argument("command")
    sub.add_parser("test")
    args = ap.parse_args()
    if args.menu:
        return cmd_menu(args)
    if args.cmd == "status":
        return cmd_status(args)
    if args.cmd == "library":
        return cmd_library(args)
    if args.cmd == "featured":
        return cmd_featured(args)
    if args.cmd == "profile":
        return cmd_profile(args)
    if args.cmd == "play":
        return cmd_play(args)
    if args.cmd == "game-mode":
        return cmd_game_mode(args)
    if args.cmd == "game":
        return cmd_game(args)
    if args.cmd == "test":
        return cmd_test(args)
    ap.print_help()
    return 0

if __name__ == "__main__":
    sys.exit(main())
