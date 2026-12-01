#!/usr/bin/env python3
"""VYRA ARENA live-system test harness (build 29).

Runs on the booted Vyra image (or a dev host): checks the Arena launcher
itself — status JSON, library from compat profiles + arena game entries,
per-game profile round-trip, launch-command construction (dry-run only),
Game Mode on/off — and REPORTS Game Mode tool install state without
failing on it (gamemode/gamescope/mangohud are in the image from build
29; on a dev host they are usually absent, which is INFO, not failure).

No game is ever launched by this harness. Fixture games are header-only
files or /usr/bin/true; only the manager's dry-run path is exercised.

Usage: python3 /usr/share/vyra/arena-test.py [--keep-fixtures]
Exit 0 = all manager checks pass. Exit 1 = a manager check failed.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANAGER = Path("/usr/share/vyra/vyra-arena.py")
if not MANAGER.exists():
    MANAGER = HERE / "vyra-arena.py"

PASS, FAIL, INFO = "PASS", "FAIL", "INFO"
results = []

def check(name, ok, detail=""):
    results.append((name, PASS if ok else FAIL, detail))
    print("[%s] %s%s" % (PASS if ok else FAIL, name, (" — " + detail) if detail else ""))

def info(name, detail=""):
    results.append((name, INFO, detail))
    print("[INFO] %s%s" % (name, (" — " + detail) if detail else ""))

def run_mgr(*args, timeout=60, env=None):
    try:
        e = dict(os.environ)
        if env:
            e.update(env)
        r = subprocess.run([sys.executable, str(MANAGER), *args],
                           capture_output=True, text=True, timeout=timeout, env=e)
        return r.returncode, r.stdout, r.stderr
    except Exception as e:
        return 1, "", str(e)

def main():
    print("VYRA ARENA live-system test harness")
    print("manager: %s" % MANAGER)
    ok = True

    # [1] Manager runs and reports status as JSON.
    rc, out, err = run_mgr("status")
    try:
        st = json.loads(out)
        good = isinstance(st.get("tools"), dict) and "game_mode" in st
    except Exception:
        st, good = {}, False
    check("manager status returns JSON with tools + game_mode", rc == 0 and good,
          err.strip()[:200] if rc != 0 else "")
    ok = ok and rc == 0 and good
    if st:
        for name, t in st.get("tools", {}).items():
            info("tool %s" % name, "installed" if t.get("installed") else
                 "not installed (image/pack)")
        info("gamemode group", "member" if st.get("gamemode_group") else
             "not a member — " + (st.get("gamemode_group_fix") or ""))
        info("friends/party/achievements/cloud",
             "honestly reported as unavailable" if
             st.get("friends", "").startswith("not connected") else "CHECK")

    with tempfile.TemporaryDirectory(prefix="vyra-arena-test-") as td:
        home = Path(td) / "home"
        home.mkdir()
        env = {"HOME": str(home)}
        # Fixture compat profiles (a Bottles game + a native game) and
        # one arena game entry. None of these files is ever executed.
        cdir = home / ".local" / "share" / "vyra" / "compat" / "profiles"
        cdir.mkdir(parents=True)
        (cdir / "test-game.json").write_text(json.dumps({
            "name": "test-game", "file": "/tmp/never-run.exe",
            "engine": "bottles", "env": {},
            "created": "2026-11-30T00:00:00"}))
        (cdir / "native-game.json").write_text(json.dumps({
            "name": "native-game", "file": "/usr/bin/true",
            "engine": "native", "env": {},
            "created": "2026-11-30T00:00:00"}))
        # A concept title planted deliberately — it must NEVER surface.
        (cdir / "vanguard-chronicles.json").write_text(json.dumps({
            "name": "Vanguard: Chronicles", "file": "/tmp/never-run.exe",
            "engine": "bottles", "env": {},
            "created": "2026-11-30T00:00:00"}))

        # [2] Library picks up the real compat games, not the concept title.
        rc, out, err = run_mgr("library", env=env)
        try:
            lib = json.loads(out)
            names = [g["name"] for g in lib]
        except Exception:
            lib, names = [], []
        check("library lists the compat games", rc == 0 and
              "test-game" in names and "native-game" in names,
              "names=%r" % names)
        ok = ok and rc == 0 and "test-game" in names
        check("library never lists concept titles", rc == 0 and
              "Vanguard: Chronicles" not in names, "names=%r" % names)
        ok = ok and "Vanguard: Chronicles" not in names

        # [3] Featured resolves to a real game.
        rc, out, err = run_mgr("featured", env=env)
        try:
            feat = json.loads(out).get("featured")
        except Exception:
            feat = None
        check("featured is a real library game",
              feat is not None and feat["name"] in names,
              "featured=%r" % (feat or {}).get("name"))
        ok = ok and feat is not None and feat["name"] in names

        # [4] Per-game profile set + show round-trip.
        rc, out, err = run_mgr("profile", "set", "test-game",
                               "--gamescope", "on", "--width", "1280",
                               "--height", "800", "--fps", "60", env=env)
        rc2, out2, err2 = run_mgr("profile", "show", "test-game", env=env)
        try:
            prof = json.loads(out2)
            good = (prof.get("width") == 1280 and prof.get("height") == 800
                    and prof.get("fps_cap") == 60 and prof.get("gamescope") is True)
        except Exception:
            good = False
        check("profile set/show round-trip", rc == 0 and rc2 == 0 and good,
              out2.strip()[:200])
        ok = ok and rc == 0 and rc2 == 0 and good

        # [5] Game Mode on/off round-trip.
        rc, out, err = run_mgr("game-mode", "on", env=env)
        rc2, out2, err2 = run_mgr("game-mode", "status", env=env)
        try:
            mode_on = json.loads(out2).get("game_mode") is True
        except Exception:
            mode_on = False
        check("game-mode on sticks", rc == 0 and mode_on, out2.strip()[:120])
        ok = ok and rc == 0 and mode_on
        rc, out, err = run_mgr("game-mode", "off", env=env)
        rc2, out2, err2 = run_mgr("game-mode", "status", env=env)
        try:
            mode_off = json.loads(out2).get("game_mode") is False
        except Exception:
            mode_off = False
        check("game-mode off sticks", rc == 0 and mode_off, out2.strip()[:120])
        ok = ok and rc == 0 and mode_off

        # [6] Dry-run launch: the command is printed, nothing is executed,
        # and the gamescope flags follow the profile — when gamescope is
        # installed. When it is absent (dev host), the manager must say
        # so instead of wrapping in a tool that is not there.
        rc, out, err = run_mgr("play", "native-game", "--dry-run", env=env)
        check("play --dry-run prints a launch command without executing",
              rc == 0 and "Launching native-game" in out
              and "(dry run" in out, out.strip().splitlines()[-1] if out else err[:200])
        ok = ok and rc == 0 and "Launching native-game" in out
        rc, out, err = run_mgr("play", "test-game", "--dry-run", env=env)
        import shutil
        gs = shutil.which("gamescope")
        if gs:
            good_gs = "gamescope" in out and "-w 1280" in out and "-h 800" in out
            detail = out.strip().splitlines()[-1] if out else ""
        else:
            good_gs = ("gamescope requested but gamescope is not installed"
                       in err)
            detail = "gamescope absent on this host — warning expected: %r" % err[:120]
        check("dry-run launch wraps the game in gamescope per its profile",
              rc == 0 and good_gs, detail)
        ok = ok and rc == 0 and good_gs

        # [7] Unknown game is refused, not faked.
        rc, out, err = run_mgr("play", "Vanguard: Chronicles", "--dry-run", env=env)
        check("play refuses a game that is not in the library",
              rc != 0 and "Not in the library" in err, "rc=%d" % rc)
        ok = ok and rc != 0

        # [8] Arena game add + library pickup.
        rc, out, err = run_mgr("game", "add", "hand-added",
                               "/usr/bin/true", env=env)
        rc2, out2, err2 = run_mgr("library", env=env)
        try:
            names2 = [g["name"] for g in json.loads(out2)]
        except Exception:
            names2 = []
        check("game add appears in the library", rc == 0 and "hand-added" in names2,
              "names=%r" % names2)
        ok = ok and rc == 0 and "hand-added" in names2

    # [9] Built-in self-test passes.
    rc, out, err = run_mgr("test")
    check("manager self-test passes", rc == 0, out.strip().splitlines()[-1] if out else err[:200])
    ok = ok and rc == 0

    fails = [r for r in results if r[1] == FAIL]
    print("\n%d checks, %d failed, %d info"
          % (len(results), len(fails), len([r for r in results if r[1] == INFO])))
    if fails:
        for name, _, detail in fails:
            print("  FAILED: %s %s" % (name, detail))
    print("HARNESS: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
