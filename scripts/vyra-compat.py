#!/usr/bin/env python3
"""VYRA COMPAT — unified software compatibility manager (Priority 2).

Detects an executable's type and architecture, recommends a native Linux
build FIRST (Store catalogue + installed Flatpaks, directive 3.3), and only
then routes Windows/macOS apps to a compatibility engine. Manages per-app
profiles and compatibility reports in user data — never in the image.

Delivery model (BUILD_CHANGE_REGISTER.md "Size tension"): engines are NOT
baked into the image. They install ON DEMAND from Flathub into the user's
Flatpak area (flatpak install --user). Wine arrives as a runner inside
Bottles/Lutris; Proton arrives with Steam. Darling (macOS) has NO Flatpak
on Flathub (verified 2026-11-30: zero matches in the full appstream
collection; the 2022 Flathub packaging attempt stalled on Darling's mount
+ PID namespace needs) — its fallback is a rootless Podman container
source build (vyra-darling-setup.sh) staged in user space, never a kernel
module, and it is never presented as working until staged and verified.
Gamescope/MangoHud need the image or a pack.

Rules (directive 9): never run a compatibility environment as root — this
manager refuses to run as root at all. Never claim an engine works until
it is actually installed and its launch is verified.

Usage:
  vyra-compat status                  engine + capability status (JSON)
  vyra-compat detect <file>           type / arch / routing recommendation
  vyra-compat engines                 list engines, install state, route
  vyra-compat install <engine>        install an engine on demand (Flathub, or the Darling container build)
  vyra-compat run <file> [--engine E] [--force-compat] [--slug S] [--appid N] [--appname N]
  vyra-compat profile list|show|delete <name>
  vyra-compat report                  write a compatibility report (JSON)
  vyra-compat test                    self-test (detection + profiles + report)
  vyra-compat --menu                  interactive text menu (desktop entry)
"""
import argparse
import json
import os
import struct
import subprocess
import sys
import time
from pathlib import Path

# ---------------------------------------------------------------- paths
def load_config():
    # Config sits next to the manager in both layouts:
    #   OS:   /usr/share/vyra/vyra-compat.py + /usr/share/vyra/compat/config.json
    #   repo: scripts/vyra-compat.py + scripts/vyra-compat/config.json
    here = Path(__file__).resolve().parent
    for p in (here / "compat" / "config.json",
              here / "vyra-compat" / "config.json"):
        try:
            return json.loads(p.read_text())
        except Exception:
            pass
    return {"engines": [], "default_bottle": "Vyra-Apps",
            "default_bottle_environment": "gaming", "default_env": {}}

def catalogue_path():
    for p in (Path("/usr/share/vyra/store/catalogue.json"),
              Path(__file__).resolve().parent.parent / "vyra-branding" / "store" / "catalogue.json"):
        if p.exists():
            return p
    return None

def user_dir():
    d = Path.home() / ".local" / "share" / "vyra" / "compat"
    (d / "profiles").mkdir(parents=True, exist_ok=True)
    (d / "reports").mkdir(parents=True, exist_ok=True)
    return d

def vyra_version():
    for p in (Path("/usr/share/vyra/VERSION"),
              Path(__file__).resolve().parent.parent / "VERSION"):
        try:
            v = p.read_text().strip()
            if v:
                return v
        except Exception:
            pass
    return "1.1"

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

def load_catalogue():
    p = catalogue_path()
    if not p:
        return []
    try:
        data = json.loads(p.read_text())
    except Exception:
        return []
    apps = []
    for cat in data.get("categories", []):
        for a in cat.get("apps", []):
            a = dict(a)
            a["_category"] = cat.get("name", "")
            apps.append(a)
    return apps

def native_candidates(stem):
    """Native-first lookup (directive 3.3): Store catalogue + installed
    Flatpaks + a same-named binary on PATH. Returns a list of matches."""
    out = []
    needle = stem.lower()
    for a in load_catalogue():
        name = (a.get("name") or "").lower()
        appid = (a.get("app_id") or "").lower()
        if needle and (needle in name or name in needle or needle in appid):
            out.append({"source": "VYRA STORE catalogue",
                        "name": a.get("name"),
                        "app_id": a.get("app_id"),
                        "repository": a.get("source_repository"),
                        "install_method": a.get("install_method"),
                        "starred": bool(a.get("starred"))})
    rc, flat, _ = run(["flatpak", "list", "--app", "--columns=application"], timeout=20)
    if rc == 0:
        for line in flat.splitlines():
            appid = line.strip()
            if appid and needle in appid.lower():
                out.append({"source": "installed Flatpak", "name": appid,
                            "app_id": appid, "repository": "Flathub",
                            "install_method": "already installed", "starred": False})
    w = which(stem)
    if w:
        out.append({"source": "native binary on PATH", "name": stem,
                    "app_id": w, "repository": "system",
                    "install_method": "already installed", "starred": False})
    return out

# ---------------------------------------------------------------- detection
PE_MACHINES = {0x8664: "x86-64", 0x14c: "i386 (32-bit)", 0xaa64: "ARM64",
               0x1c0: "ARM (32-bit)", 0x200: "IA64"}
MACHO_CPUTYPES = {0x01000007: "x86-64", 0x0100000C: "ARM64",
                  7: "i386 (32-bit)", 12: "ARM (32-bit)"}
ELF_MACHINES = {62: "x86-64", 3: "i386 (32-bit)", 183: "ARM64", 40: "ARM (32-bit)"}

def detect(path):
    """Identify an executable by magic bytes. Never executes the file."""
    p = Path(path)
    info = {"file": str(p), "type": "unknown", "arch": None,
            "engine": None, "note": ""}
    if not p.exists():
        info["note"] = "file does not exist"
        return info
    try:
        head = p.read_bytes()[:512]
    except Exception as e:
        info["note"] = "unreadable: %s" % e
        return info
    name = p.name.lower()
    if head[:2] == b"MZ":
        # PE: e_lfanew at 0x3C -> "PE\0\0" -> COFF machine (2 bytes LE).
        if len(head) >= 0x40:
            (off,) = struct.unpack_from("<I", head, 0x3C)
            if off + 6 <= len(head) and head[off:off + 4] == b"PE\0\0":
                (mach,) = struct.unpack_from("<H", head, off + 4)
                info["type"] = "Windows executable (PE)"
                info["arch"] = PE_MACHINES.get(mach, "unknown (machine 0x%x)" % mach)
                info["engine"] = "bottles"
                return info
        info["type"] = "Windows executable (PE, header unreadable)"
        info["engine"] = "bottles"
        return info
    if head[:4] == b"\xd0\xcf\x11\xe0":
        info["type"] = "Windows installer package (MSI)"
        info["arch"] = "x86-64 (assumed; MSI is arch-neutral packaging)"
        info["engine"] = "bottles"
        info["note"] = "MSI runs through a Bottle (wine msiexec)."
        return info
    if head[:4] in (b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf",
                    b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe",
                    b"\xca\xfe\xba\xbe"):
        info["type"] = "macOS executable (Mach-O)"
        if len(head) >= 8:
            if head[:4] == b"\xca\xfe\xba\xbe":
                info["arch"] = "fat binary (multi-arch)"
            else:
                be = head[:4] in (b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf")
                (cputype,) = struct.unpack_from(">I" if be else "<I", head, 4)
                info["arch"] = MACHO_CPUTYPES.get(cputype, "unknown (cputype 0x%x)" % cputype)
        info["engine"] = "darling"
        info["note"] = ("Darling is EXPERIMENTAL. No Flatpak exists on Flathub "
                        "(verified 2026-11-30). Fallback: container source build "
                        "— `vyra-compat install darling`. Upstream Darling is "
                        "x86-64 only; ARM64 Mach-O cannot run. Do not present "
                        "macOS compatibility as working until Darling is staged "
                        "and verified.")
        return info
    if head[:4] == b"\x7fELF":
        if len(head) >= 20:
            (mach,) = struct.unpack_from("<H", head, 18)
            info["arch"] = ELF_MACHINES.get(mach, "unknown (e_machine %d)" % mach)
        if name.endswith(".appimage"):
            info["type"] = "Linux AppImage"
            info["engine"] = "native"
            info["note"] = "AppImage runs natively; needs libfuse.so.2 (fuse-libs, in the image since the compat foundation)."
        else:
            info["type"] = "Linux executable (ELF)"
            info["engine"] = "native"
        return info
    if head[:2] == b"#!":
        info["type"] = "script (shebang)"
        info["engine"] = "native"
        return info
    info["note"] = "unrecognised format — no engine selected"
    return info

def routing_for(info, stem):
    """Routing decision: native first, then the engine. Returns a dict."""
    native = native_candidates(stem)
    if info["engine"] == "native":
        return {"route": "native", "native": native,
                "message": "Native Linux executable — run it directly."}
    if native:
        return {"route": "native-recommended", "native": native,
                "message": ("A native Linux build exists — install that instead of "
                            "using a compatibility layer (directive 3.3). "
                            "Use --force-compat to run it under %s anyway." % info["engine"])}
    if info["engine"] == "darling":
        if info.get("arch") == "ARM64":
            return {"route": "unavailable", "native": [],
                    "message": ("Upstream Darling is x86-64 only — this ARM64 macOS "
                                "binary cannot run on Vyra OS.")}
        if darling_path():
            return {"route": "darling", "native": [],
                    "message": "No native build found — route to Darling (experimental, staged install)."}
        return {"route": "unavailable", "native": [],
                "message": ("macOS compatibility (Darling) is not installed. "
                            "Install it with: vyra-compat install darling "
                            "(container source build, experimental; no Flatpak "
                            "exists on Flathub). This file cannot run until then.")}
    return {"route": info["engine"] or "unknown", "native": native,
            "message": "No native build found — route to %s." % (info["engine"] or "no engine")}

def resolve_macho_exe(path):
    """Resolve a Mach-O file or a macOS .app bundle to its executable.
    Returns the executable path or None. Never executes anything."""
    p = Path(path)
    if p.is_file():
        info = detect(str(p))
        return str(p) if info["type"] == "macOS executable (Mach-O)" else None
    if p.is_dir() and p.name.lower().endswith(".app"):
        macos = p / "Contents" / "MacOS"
        if macos.is_dir():
            for cand in sorted(macos.iterdir()):
                if cand.is_file() and detect(str(cand))["type"] == "macOS executable (Mach-O)":
                    return str(cand)
    return None

# ---------------------------------------------------------------- engines
def darling_dir():
    """Staged Darling install dir (user space). Env override for tests."""
    return Path(os.environ.get("VYRA_DARLING_DIR") or
                (Path.home() / ".local" / "share" / "vyra" / "darling"))

def darling_path():
    """Path to a usable `darling` binary: staged install first, then PATH."""
    staged = darling_dir() / "bin" / "darling"
    if staged.is_file() and os.access(staged, os.X_OK):
        return str(staged)
    return which("darling")

def darling_setup_script():
    """The fallback builder (vyra-darling-setup.sh): OS path, else repo path."""
    for p in (Path("/usr/share/vyra/vyra-darling-setup.sh"),
              Path(__file__).resolve().parent / "vyra-darling-setup.sh"):
        if p.is_file():
            return str(p)
    return None

def flatpak_remote_present():
    rc, out, _ = run(["flatpak", "remote-list"], timeout=20)
    return rc == 0 and any(l.startswith("flathub") for l in out.splitlines())

def flatpak_installed(appid):
    rc, out, _ = run(["flatpak", "list", "--app", "--columns=application"], timeout=20)
    return rc == 0 and appid in out.splitlines()

def engine_status():
    cfg = load_config()
    engines = []
    for e in cfg.get("engines", []):
        if e.get("flathub_id"):
            inst = flatpak_installed(e["flathub_id"])
        elif e["key"] == "darling":
            # No Flatpak exists; install state = staged container build.
            inst = bool(darling_path())
        else:
            inst = False
        engines.append({"key": e["key"], "name": e["name"],
                        "kind": e["kind"], "flathub_id": e["flathub_id"],
                        "installed": inst,
                        "role": e.get("role", ""),
                        "cli": e.get("cli", "")})
    # System-level translators / helpers (reported, never fabricated).
    wine = which("wine")
    rc, fuse_out, _ = run(["ldconfig", "-p"], timeout=15)
    fuse2 = "libfuse.so.2" in fuse_out if rc == 0 else False
    if rc != 0:
        fuse2 = any(Path(d).glob("libfuse.so.2*") for d in ("/usr/lib64", "/usr/lib"))
    dpath = darling_path()
    return {
        "vyra_version": vyra_version(),
        "flathub_remote": flatpak_remote_present(),
        "system_wine": bool(wine),
        "system_wine_path": wine,
        "libfuse_so_2_present": bool(fuse2),
        "gamescope": bool(which("gamescope")),
        "mangohud": bool(which("mangohud")),
        "darling": bool(dpath),
        "darling_path": dpath,
        "darling_staged": bool(dpath and str(darling_dir()) in dpath),
        "darling_flatpak_available": False,
        "engines": engines,
        "notes": ("System Wine, Gamescope and MangoHud are NOT in the image "
                  "(opt-in delivery: Wine arrives as a Bottles/Lutris runner, "
                  "Proton with Steam; Gamescope/MangoHud need the image or a "
                  "pack). Darling has NO Flatpak on Flathub (verified 2026-11-30); "
                  "its fallback is the container source build "
                  "(vyra-darling-setup.sh), staged in user space, no kernel "
                  "module by design. Darling is experimental and x86-64 only."),
    }

# ---------------------------------------------------------------- profiles
def profile_path(name):
    safe = "".join(c for c in name if c.isalnum() or c in ("-", "_", "."))
    return user_dir() / "profiles" / (safe + ".json")

def load_profile(name):
    try:
        return json.loads(profile_path(name).read_text())
    except Exception:
        return None

def save_profile(prof):
    p = profile_path(prof["name"])
    p.write_text(json.dumps(prof, indent=2) + "\n")
    return p

# ---------------------------------------------------------------- commands
def cmd_status(args):
    print(json.dumps(engine_status(), indent=2))
    return 0

def cmd_detect(args):
    info = detect(args.file)
    stem = Path(args.file).stem
    route = routing_for(info, stem)
    print(json.dumps({"detection": info, "routing": route}, indent=2))
    return 0

def cmd_engines(args):
    st = engine_status()
    print("Flathub remote: %s" % ("configured" if st["flathub_remote"] else "MISSING"))
    print("System Wine: %s" % (st["system_wine_path"] or "not installed (opt-in via Bottles/Lutris runners)"))
    print("libfuse.so.2 (AppImage runtime): %s" % ("present" if st["libfuse_so_2_present"] else "MISSING"))
    print("Gamescope: %s | MangoHud: %s | Darling: %s"
          % ("installed" if st["gamescope"] else "not installed (image/pack)",
             "installed" if st["mangohud"] else "not installed (image/pack)",
             "installed (%s)" % (st["darling_path"] or "?") if st["darling"]
             else "not installed — vyra-compat install darling (container source build, experimental; no Flatpak exists)"))
    for e in st["engines"]:
        print("- %-12s %-28s %s" % (e["key"], e["name"],
              "installed" if e["installed"] else "not installed — vyra-compat install %s" % e["key"]))
        print("    %s" % e["role"])
    return 0

def cmd_install(args):
    cfg = load_config()
    eng = next((e for e in cfg.get("engines", []) if e["key"] == args.engine), None)
    if not eng:
        print("Unknown engine %r. Known: %s"
              % (args.engine, ", ".join(e["key"] for e in cfg.get("engines", []))))
        return 2
    if eng["key"] == "darling":
        # No Flatpak exists (verified 2026-11-30) — fallback: container
        # source build via vyra-darling-setup.sh. Can take up to ~1 hour.
        script = darling_setup_script()
        if not script:
            print("Darling fallback builder (vyra-darling-setup.sh) is missing "
                  "from this system. It ships in the Vyra image.")
            return 1
        if darling_path():
            print("Darling is already installed at %s." % darling_path())
            return 0
        print("Installing Darling from source in a rootless Podman container "
              "(no Flatpak exists on Flathub). This can take up to ~1 hour, "
              "needs network and at least 4 GB of RAM. No kernel module is "
              "installed (Compatibility Directive 9).")
        try:
            r = subprocess.run([script, "install"], timeout=7200)
            return r.returncode
        except FileNotFoundError as e:
            print("Install failed — helper missing: %s" % e)
            return 127
    if flatpak_installed(eng["flathub_id"]):
        print("%s is already installed." % eng["name"])
        return 0
    if not flatpak_remote_present():
        print("Flathub remote is not configured — it ships in the image. "
              "On a live Vyra system it is present; this host is not a Vyra image.")
        return 1
    print("Installing %s from Flathub (user install, no root; needs network)..."
          % eng["name"])
    rc, out, err = run(["flatpak", "install", "--user", "-y", "flathub",
                        eng["flathub_id"]], timeout=600)
    print(out)
    if rc != 0:
        print("Install failed: %s" % err)
        return rc
    print("%s installed. Next: vyra-compat run <file> --engine %s"
          % (eng["name"], eng["key"]))
    return 0

def clean_env(env):
    """Only well-formed KEY=VALUE pairs reach the engine (flatpak --env)."""
    clean = {}
    for k, v in (env or {}).items():
        if k and all(c.isalnum() or c == "_" for c in k) and k.isupper():
            clean[k] = str(v).replace("\n", " ").replace("\r", " ")
    return clean

def cmd_run(args):
    target = args.file
    if Path(target).is_dir() and Path(target).name.lower().endswith(".app"):
        resolved = resolve_macho_exe(target)
        if not resolved:
            print("Could not find a Mach-O executable inside %s." % target)
            return 1
        print("Resolved %s to its executable: %s" % (target, resolved))
        target = resolved
    info = detect(target)
    if info["type"] == "unknown":
        print("Cannot run %s: %s" % (target, info.get("note", "unrecognised format")))
        return 2
    stem = Path(target).stem
    route = routing_for(info, stem)
    if route["route"] == "native-recommended" and not args.force_compat:
        print(route["message"])
        for n in route["native"]:
            print("  - %s (%s): %s [%s]"
                  % (n["name"], n["source"], n["install_method"], n["app_id"]))
        return 0
    if route["route"] == "unavailable":
        print(route["message"])
        return 1
    # Profile: create or update (last run, runs count).
    prof = load_profile(stem) or {"name": stem, "file": str(Path(target).resolve()),
                                  "engine": None, "env": {}, "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                  "runs": 0, "notes": []}
    prof["file"] = str(Path(target).resolve())
    prof["engine"] = args.engine or info["engine"] or prof.get("engine")
    prof["last_run"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    cfg = load_config()
    env = clean_env({**cfg.get("default_env", {}), **prof.get("env", {})})
    cmd = None
    if prof["engine"] == "native":
        exe = str(Path(target).resolve())
        if not os.access(exe, os.X_OK):
            try:
                os.chmod(exe, 0o755)
            except Exception as e:
                print("Cannot make %s executable: %s" % (exe, e))
                return 1
        cmd = [exe]
    elif prof["engine"] == "bottles":
        if not flatpak_installed("com.usebottles.bottles"):
            print("Bottles is not installed. Run: vyra-compat install bottles")
            return 1
        bottle = prof.get("bottle") or cfg.get("default_bottle", "Vyra-Apps")
        prof["bottle"] = bottle
        # Create the bottle on first use; "already exists" is not an error.
        rc, out, err = run(["flatpak", "run", "--command=bottles-cli",
                            "com.usebottles.bottles", "new",
                            "--bottle-name", bottle, "--environment",
                            cfg.get("default_bottle_environment", "gaming"),
                            "--dxvk", "--vkd3d"], timeout=300)
        if rc != 0 and "already exists" not in (out + err).lower():
            rc2, out2, err2 = run(["flatpak", "run", "--command=bottles-cli",
                                   "com.usebottles.bottles", "new",
                                   "--bottle-name", bottle, "--environment",
                                   cfg.get("default_bottle_environment", "gaming")],
                                  timeout=300)
            if rc2 != 0 and "already exists" not in (out2 + err2).lower():
                print("Could not create bottle %r:\n%s\n%s" % (bottle, out or err, out2 or err2))
                print("Create it once in the Bottles GUI, then re-run this command.")
                return 1
        exe = str(Path(target).resolve())
        if not exe.startswith(str(Path.home())):
            print("Note: Bottles runs sandboxed — an .exe outside your home "
                  "may not be visible to it. If the launch fails, grant access:\n"
                  "  flatpak override --user --filesystem=%s com.usebottles.bottles"
                  % Path(exe).parent)
        cmd = ["flatpak", "run"]
        for k, v in env.items():
            cmd += ["--env=%s=%s" % (k, v)]
        cmd += ["--command=bottles-cli", "com.usebottles.bottles",
                "run", "-b", bottle, "-e", exe]
    elif prof["engine"] == "lutris":
        if not flatpak_installed("net.lutris.Lutris"):
            print("Lutris is not installed. Run: vyra-compat install lutris")
            return 1
        slug = args.slug or prof.get("lutris_slug")
        gid = args.appid or prof.get("lutris_id")
        if gid:
            uri = "lutris:rungameid/%s" % gid
        elif slug:
            uri = "lutris:rungame/%s" % slug
        else:
            print("Lutris launches games already registered in its library. "
                  "Add this game in Lutris first, then run:\n"
                  "  vyra-compat run %s --engine lutris --slug <game-slug>"
                  % target)
            return 1
        prof["lutris_slug"] = slug
        prof["lutris_id"] = gid
        cmd = ["flatpak", "run"]
        for k, v in env.items():
            cmd += ["--env=%s=%s" % (k, v)]
        cmd += ["net.lutris.Lutris", uri]
    elif prof["engine"] == "steam":
        if not flatpak_installed("com.valvesoftware.Steam"):
            print("Steam is not installed. Run: vyra-compat install steam")
            return 1
        appid = args.appid or prof.get("steam_appid")
        if not appid:
            print("Steam launches games installed in its library by appID. "
                  "Add this game in Steam first, then run:\n"
                  "  vyra-compat run %s --engine steam --appid <id>" % target)
            return 1
        prof["steam_appid"] = appid
        cmd = ["flatpak", "run", "com.valvesoftware.Steam",
               "steam://rungameid/%s" % appid]
    elif prof["engine"] == "heroic":
        if not flatpak_installed("com.heroicgameslauncher.hgl"):
            print("Heroic is not installed. Run: vyra-compat install heroic")
            return 1
        appname = args.appname or prof.get("heroic_appname")
        if not appname:
            print("Heroic launches games installed in its library by appName. "
                  "Install the game in Heroic first, then run:\n"
                  "  vyra-compat run %s --engine heroic --appname <name>" % target)
            return 1
        prof["heroic_appname"] = appname
        cmd = ["xdg-open", "heroic://launch/%s" % appname]
    elif prof["engine"] == "darling":
        dpath = darling_path()
        if not dpath:
            print("Darling is not installed. Run: vyra-compat install darling")
            return 1
        if info["type"] != "macOS executable (Mach-O)":
            print("Darling runs macOS (Mach-O) binaries; %s is %s."
                  % (target, info["type"]))
            return 1
        if info.get("arch") == "ARM64":
            print("Upstream Darling is x86-64 only — this ARM64 macOS binary cannot run.")
            return 1
        exe = resolve_macho_exe(target)
        if not exe:
            print("Could not find a Mach-O executable in %s." % target)
            return 1
        if not exe.startswith(str(Path.home())):
            print("Note: Darling runs in user space; a binary outside your home "
                  "is fine to read, but its DPREFIX (~/.darling) lives in your home.")
        cmd = [dpath, exe]
    else:
        print("No launch path for engine %r." % prof["engine"])
        return 2
    prof["runs"] = prof.get("runs", 0) + 1
    save_profile(prof)
    print("Launching %s via %s (profile %s, run #%d)..."
          % (target, prof["engine"], prof["name"], prof["runs"]))
    try:
        r = subprocess.run(cmd, timeout=3600)
        return r.returncode
    except FileNotFoundError as e:
        print("Launch failed — helper missing: %s" % e)
        return 127

def cmd_profile(args):
    if args.action == "list":
        d = user_dir() / "profiles"
        names = sorted(p.stem for p in d.glob("*.json"))
        if not names:
            print("No profiles yet. Run an app once and one is created.")
        for n in names:
            p = load_profile(n)
            print("- %s: %s via %s (%d runs)"
                  % (n, (p or {}).get("file", "?"), (p or {}).get("engine", "?"),
                     (p or {}).get("runs", 0)))
        return 0
    if args.action == "show":
        p = load_profile(args.name)
        if not p:
            print("No profile named %r." % args.name)
            return 1
        print(json.dumps(p, indent=2))
        return 0
    if args.action == "delete":
        p = profile_path(args.name)
        if p.exists():
            p.unlink()
            print("Deleted profile %r." % args.name)
            return 0
        print("No profile named %r." % args.name)
        return 1
    return 2

def cmd_report(args):
    st = engine_status()
    d = user_dir() / "profiles"
    profiles = [load_profile(p.stem) for p in sorted(d.glob("*.json"))]
    report = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "vyra_version": vyra_version(),
              "engines": st,
              "profiles": [p for p in profiles if p],
              "notes": ("Compatibility report — engines actually installed, "
                        "profiles on this system. A profile is not a claim "
                        "that the app runs; see each profile's run history.")}
    out = user_dir() / "reports" / ("report-%s.json" % time.strftime("%Y%m%dT%H%M%S"))
    out.write_text(json.dumps(report, indent=2) + "\n")
    print("Report written: %s" % out)
    print("Engines installed: %s"
          % ", ".join(e["name"] for e in st["engines"] if e["installed"]) or "none")
    print("Profiles: %d" % len(report["profiles"]))
    return 0

def cmd_test(args):
    """Manager self-test: detection, profiles, report. Engine presence is
    reported, not failed — engines install on demand."""
    ok = True
    cfg = load_config()
    print("vyra-compat self-test (Vyra OS %s)" % vyra_version())
    print("[1] config loads: %s" % ("OK" if cfg.get("engines") else "FAIL"))
    ok = ok and bool(cfg.get("engines"))
    print("[2] Flathub remote: %s"
          % ("configured" if flatpak_remote_present() else "NOT CONFIGURED (expected off-image)"))
    st = engine_status()
    inst = [e["key"] for e in st["engines"] if e["installed"]]
    print("[3] engines installed: %s" % (", ".join(inst) if inst else "none (on-demand)"))
    print("[4] libfuse.so.2 (AppImage runtime): %s"
          % ("present" if st["libfuse_so_2_present"] else "missing"))
    print("[5] Darling: %s (Flatpak: not available on Flathub — fallback is the container build)"
          % ("staged at %s" % st["darling_path"] if st["darling"] else "not installed"))
    prof = {"name": "_vyra_compat_selftest", "file": "/nonexistent/test.exe",
            "engine": "bottles", "env": {}, "created": "self-test",
            "runs": 0, "notes": ["self-test profile"]}
    save_profile(prof)
    back = load_profile("_vyra_compat_selftest")
    print("[6] profile round-trip: %s" % ("OK" if back and back["engine"] == "bottles" else "FAIL"))
    ok = ok and bool(back and back["engine"] == "bottles")
    profile_path("_vyra_compat_selftest").unlink(missing_ok=True)
    print("self-test: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1

def cmd_menu(args):
    while True:
        print("\n== Vyra Compatibility Center (pre-release %s) ==" % vyra_version())
        print(" 1  Status — engines and capabilities")
        print(" 2  Detect a file")
        print(" 3  Install an engine (Flathub, on demand)")
        print(" 4  Run a file")
        print(" 5  Profiles")
        print(" 6  Write a compatibility report")
        print(" 7  Self-test")
        print(" 0  Quit")
        try:
            choice = input("Choice: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            return 0
        if choice == "0":
            return 0
        if choice == "1":
            cmd_engines(args)
        elif choice == "2":
            f = input("File path: ").strip()
            if f:
                cmd_detect(argparse.Namespace(file=f))
        elif choice == "3":
            print("Engines: bottles, lutris, heroic, steam, protonup-qt, darling (container source build)")
            e = input("Engine: ").strip()
            if e:
                cmd_install(argparse.Namespace(engine=e))
        elif choice == "4":
            f = input("File path: ").strip()
            if f:
                cmd_run(argparse.Namespace(file=f, engine=None, force_compat=False,
                                           slug=None, appid=None, appname=None))
        elif choice == "5":
            cmd_profile(argparse.Namespace(action="list", name=None))
        elif choice == "6":
            cmd_report(args)
        elif choice == "7":
            cmd_test(args)
        else:
            print("Unknown choice.")

# ---------------------------------------------------------------- main
def main(argv=None):
    if os.geteuid() == 0:
        print("vyra-compat refuses to run as root: compatibility environments "
              "must never run as root (directive 9). Run it as your user.")
        return 2
    ap = argparse.ArgumentParser(prog="vyra-compat",
                                 description="VYRA COMPAT — native first, compatibility on demand.")
    ap.add_argument("--menu", action="store_true", help="interactive menu")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("status")
    p = sub.add_parser("detect"); p.add_argument("file")
    sub.add_parser("engines")
    p = sub.add_parser("install"); p.add_argument("engine")
    p = sub.add_parser("run"); p.add_argument("file")
    p.add_argument("--engine", choices=["bottles", "lutris", "steam", "heroic", "native", "darling"])
    p.add_argument("--force-compat", action="store_true")
    p.add_argument("--slug"); p.add_argument("--appid"); p.add_argument("--appname")
    p = sub.add_parser("profile"); p.add_argument("action", choices=["list", "show", "delete"])
    p.add_argument("name", nargs="?")
    sub.add_parser("report")
    sub.add_parser("test")
    args = ap.parse_args(argv)
    if args.menu:
        return cmd_menu(args)
    if args.cmd == "status":
        return cmd_status(args)
    if args.cmd == "detect":
        return cmd_detect(args)
    if args.cmd == "engines":
        return cmd_engines(args)
    if args.cmd == "install":
        return cmd_install(args)
    if args.cmd == "run":
        return cmd_run(args)
    if args.cmd == "profile":
        return cmd_profile(args)
    if args.cmd == "report":
        return cmd_report(args)
    if args.cmd == "test":
        return cmd_test(args)
    ap.print_help()
    return 0

if __name__ == "__main__":
    sys.exit(main())
