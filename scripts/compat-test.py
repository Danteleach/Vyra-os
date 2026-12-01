#!/usr/bin/env python3
"""VYRA COMPAT live-system test harness (directive 14, software tests).

Runs on the booted Vyra image (or a dev host): checks the manager itself —
detection on generated header fixtures, native-first catalogue lookup,
profile round-trip, report writing — and REPORTS engine install state
without failing on it (engines install on demand from Flathub).

Fixtures are header-only files (magic bytes + a minimal header). They are
NEVER executed; only `vyra-compat detect` reads them.

Usage: python3 /usr/share/vyra/compat-test.py [--keep-fixtures]
Exit 0 = all manager checks pass. Exit 1 = a manager check failed.
"""
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANAGER = Path("/usr/share/vyra/vyra-compat.py")
if not MANAGER.exists():
    MANAGER = HERE / "vyra-compat.py"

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

def make_fixtures(d):
    """Header-only fixtures. PE: MZ + e_lfanew -> PE sig + machine.
    Mach-O: magic + cputype. ELF: ident + e_machine. MSI: OLE magic."""
    f = {}
    # PE x86-64
    pe = bytearray(256)
    pe[0:2] = b"MZ"
    struct.pack_into("<I", pe, 0x3C, 0x80)
    pe[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", pe, 0x84, 0x8664)
    f["win64.exe"] = bytes(pe)
    # PE ARM64
    pe2 = bytearray(pe)
    struct.pack_into("<H", pe2, 0x84, 0xAA64)
    f["winarm64.exe"] = bytes(pe2)
    # PE i386
    pe3 = bytearray(pe)
    struct.pack_into("<H", pe3, 0x84, 0x14C)
    f["win32.exe"] = bytes(pe3)
    # Mach-O ARM64 (little-endian 64-bit: CF FA ED FE + cputype 0x0100000C)
    mo = bytearray(32)
    mo[0:4] = b"\xcf\xfa\xed\xfe"
    struct.pack_into("<I", mo, 4, 0x0100000C)
    f["macapp"] = bytes(mo)
    # Mach-O x86-64 (little-endian 64-bit + cputype 0x01000007)
    mo2 = bytearray(32)
    mo2[0:4] = b"\xcf\xfa\xed\xfe"
    struct.pack_into("<I", mo2, 4, 0x01000007)
    f["macintel"] = bytes(mo2)
    # ELF x86-64
    el = bytearray(64)
    el[0:4] = b"\x7fELF"
    el[4] = 2  # 64-bit
    struct.pack_into("<H", el, 18, 62)
    f["linuxbin"] = bytes(el)
    # AppImage (ELF + .AppImage suffix)
    f["tool.AppImage"] = bytes(el)
    # MSI (OLE compound document magic)
    f["setup.msi"] = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + bytes(64)
    # Unknown
    f["mystery.bin"] = b"\x00\x01\x02\x03not-an-executable"
    paths = {}
    for name, data in f.items():
        p = d / name
        p.write_bytes(data)
        paths[name] = p
    return paths

def main():
    print("VYRA COMPAT live-system test harness")
    print("manager: %s" % MANAGER)
    ok = True

    # [1] Manager runs and reports status as JSON.
    rc, out, err = run_mgr("status")
    try:
        st = json.loads(out)
        has_engines = isinstance(st.get("engines"), list) and len(st["engines"]) >= 6
    except Exception:
        st, has_engines = {}, False
    check("manager status returns JSON with 6 engines", rc == 0 and has_engines,
          err.strip()[:200] if rc != 0 else "")
    ok = ok and rc == 0 and has_engines
    if st:
        inst = [e["key"] for e in st["engines"] if e.get("installed")]
        info("engines installed on this system", ", ".join(inst) if inst else "none (on-demand)")
        info("Flathub remote", "configured" if st.get("flathub_remote") else "not configured")
        info("libfuse.so.2", "present" if st.get("libfuse_so_2_present") else "missing")
        info("Darling Flatpak on Flathub", "available" if st.get("darling_flatpak_available") else "NOT AVAILABLE (verified — fallback is the container build)")

    # [2] Detection fixtures.
    expected = {
        "win64.exe": ("Windows executable (PE)", "x86-64", "bottles"),
        "winarm64.exe": ("Windows executable (PE)", "ARM64", "bottles"),
        "win32.exe": ("Windows executable (PE)", "i386 (32-bit)", "bottles"),
        "macapp": ("macOS executable (Mach-O)", "ARM64", "darling"),
        "macintel": ("macOS executable (Mach-O)", "x86-64", "darling"),
        "linuxbin": ("Linux executable (ELF)", "x86-64", "native"),
        "tool.AppImage": ("Linux AppImage", "x86-64", "native"),
        "setup.msi": ("Windows installer package (MSI)", None, "bottles"),
        "mystery.bin": ("unknown", None, None),
    }
    with tempfile.TemporaryDirectory(prefix="vyra-compat-test-") as td:
        fixtures = make_fixtures(Path(td))
        for name, (want_type, want_arch, want_engine) in expected.items():
            rc, out, err = run_mgr("detect", str(fixtures[name]))
            try:
                got = json.loads(out)["detection"]
            except Exception:
                got = {}
            good = (got.get("type") == want_type
                    and (want_arch is None or got.get("arch") == want_arch)
                    and (want_engine is None or got.get("engine") == want_engine))
            check("detect %s -> %s" % (name, want_type), rc == 0 and good,
                  "got type=%r arch=%r engine=%r" % (got.get("type"), got.get("arch"), got.get("engine")) if not good else "")
            ok = ok and rc == 0 and good
        # [3] Native-first lookup: "firefox" must resolve to the catalogue.
        rc, out, err = run_mgr("detect", str(fixtures["linuxbin"]))
        try:
            route = json.loads(out)["routing"]
        except Exception:
            route = {}
        # The fixture is named linuxbin, so no catalogue hit is expected;
        # test the lookup directly with a firefox-named fixture instead.
        fox = Path(td) / "firefox"
        fox.write_bytes(fixtures["linuxbin"].read_bytes())
        rc, out, err = run_mgr("detect", str(fox))
        try:
            route = json.loads(out)["routing"]
            natives = route.get("native", [])
        except Exception:
            natives = []
        hit = any((n.get("app_id") or "") == "org.mozilla.firefox" for n in natives)
        check("native-first lookup finds Firefox in the catalogue", hit,
              "matches: %s" % [n.get("app_id") for n in natives])
        ok = ok and hit

        # [6] Darling routing: x86-64 Mach-O is unavailable without a staged
        # install (with the install hint); ARM64 is honestly refused; with a
        # staged Darling it routes to darling.
        rc, out, err = run_mgr("detect", str(fixtures["macintel"]))
        try:
            route = json.loads(out)["routing"]
        except Exception:
            route = {}
        check("Darling: x86-64 Mach-O without install -> unavailable + install hint",
              route.get("route") == "unavailable"
              and "vyra-compat install darling" in route.get("message", ""),
              "route=%r" % route.get("route"))
        ok = ok and route.get("route") == "unavailable"
        rc, out, err = run_mgr("detect", str(fixtures["macapp"]))
        try:
            route = json.loads(out)["routing"]
        except Exception:
            route = {}
        check("Darling: ARM64 Mach-O -> unavailable (x86-64 only)",
              route.get("route") == "unavailable"
              and "x86-64 only" in route.get("message", ""),
              "route=%r msg=%r" % (route.get("route"), route.get("message", "")))
        ok = ok and route.get("route") == "unavailable"
        staged = Path(td) / "fake-darling"
        (staged / "bin").mkdir(parents=True)
        fake = staged / "bin" / "darling"
        fake.write_text("#!/bin/sh\necho fake-darling\n")
        fake.chmod(0o755)
        rc, out, err = run_mgr("detect", str(fixtures["macintel"]),
                               env={"VYRA_DARLING_DIR": str(staged)})
        try:
            route = json.loads(out)["routing"]
        except Exception:
            route = {}
        check("Darling: x86-64 Mach-O with staged install -> route darling",
              route.get("route") == "darling", "route=%r" % route.get("route"))
        ok = ok and route.get("route") == "darling"

    # [7] Darling fallback builder dry-run: prints the container build plan
    # (podman + Fedora 45 deps + no kernel module) without executing it.
    setup = Path("/usr/share/vyra/vyra-darling-setup.sh")
    if not setup.exists():
        setup = HERE / "vyra-darling-setup.sh"
    if setup.exists():
        r = subprocess.run(["bash", str(setup), "build", "--dry-run"],
                           capture_output=True, text=True, timeout=60)
        plan = r.stdout
        good = (r.returncode == 0 and "podman build" in plan
                and "podman run" in plan and "cmake" in plan
                and "NO kernel module" in plan
                and "clang" in plan and "darlinghq/darling" in plan)
        check("darling setup --dry-run prints the container build plan", good,
              plan.strip().splitlines()[-1] if plan else "no output")
        ok = ok and good
    else:
        check("darling setup script present next to the manager", False,
              "missing: %s" % setup)
        ok = False

    # [4] Built-in self-test (config + profile round-trip).
    rc, out, err = run_mgr("test")
    check("manager self-test passes", rc == 0, out.strip().splitlines()[-1] if out else err[:200])
    ok = ok and rc == 0

    # [5] Report writes.
    rc, out, err = run_mgr("report")
    check("report writes JSON", rc == 0 and "Report written:" in out, err[:200] if rc != 0 else "")
    ok = ok and rc == 0 and "Report written:" in out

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
