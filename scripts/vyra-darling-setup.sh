#!/usr/bin/env bash
# VYRA DARLING SETUP — macOS compatibility fallback builder (Priority 6).
#
# There is NO Darling Flatpak on Flathub (verified 2026-11-30: the full
# Flathub appstream collection contains zero "darling" entries, and the
# appstream lookup for id "darling" 404s). A Darling Flatpak was attempted
# by the Darling team in 2022 (Flathub Discourse #2298, manifest
# org.darlinghq.Darling) and stalled: Darling needs mount + PID namespaces
# (overlayfs for its DPREFIX prefixes) that Flatpak does not grant, and it
# never landed on Flathub. The Darling team itself says running Darling
# inside Flatpak is a future goal, not a current one.
#
# THE FALLBACK (this script): build Darling from source inside a ROOTLESS
# Podman container (Fedora 45 base — the same base as Vyra OS, so the
# staged binaries link against the same library versions the host ships)
# and stage the install into user space (~/.local/share/vyra/darling).
# Rootless Podman grants the user namespaces Darling needs for its
# overlayfs mounts, without host root and without touching the immutable
# image. Nothing is baked into the OS image; the whole install is
# per-user, reversible (uninstall removes the stage dir + image), and
# the VYRA COMPAT manager (vyra-compat.py) drives it via
# `vyra-compat install darling`.
#
# Hard limits (Compatibility Directive 9 + the 2022-2023 upstream record):
# - NEVER runs as root (this script refuses root outright).
# - NEVER installs a kernel module. Upstream dropped the Linux kernel
#   module requirement in 2022 (Darling progress report Q2 2023), but the
#   DEB releases still ship darling-dkms and their notes say to install
#   both — the two sources disagree, so Vyra installs NEITHER: no
#   unverified kernel module on the host, ever. The staged Darling runs
#   without a module; the verified scope is CLI tools and `darling shell`.
#   GUI macOS apps are UNVERIFIED until a booted-image test says otherwise.
# - x86-64 ONLY. Upstream Darling supports 64-bit x86 Linux only; ARM64
#   Mach-O binaries are honestly refused by the manager (the ARM64 work
#   lives in the separate VibeDarling fork, which Vyra does not use).
# - No Apple licensing/DRM bypass: Darling is a clean-room reimplementation
#   (GPL-3.0, built on Apple's open-source Darwin code). It runs macOS
#   binaries the user already owns; it does not install macOS, Xcode, or
#   App Store apps, and it never presents macOS compatibility as complete.
#
# Build cost (docs.darlinghq.org): up to ~1 hour, minimum 4 GB RAM, and
# several GB of disk for the source + build tree. This script checks RAM
# and free disk before starting and refuses with a clear message if the
# machine cannot do the build. The build container image caches the
# dependency layer, so a re-run is faster than the first build.
#
# Usage:
#   vyra-darling-setup.sh status [--dry-run]     staged install state
#   vyra-darling-setup.sh build [--dry-run]      build + stage Darling
#   vyra-darling-setup.sh install [--dry-run]    build + verify
#   vyra-darling-setup.sh verify [--dry-run]     check a staged install
#   vyra-darling-setup.sh uninstall              remove stage dir + image
#
# Env overrides (tests): VYRA_DARLING_DIR, VYRA_DARLING_SRC,
# VYRA_DARLING_IMAGE, VYRA_DARLING_REPO.
set -u
VERSION="1.1"
REPO="${VYRA_DARLING_REPO:-https://github.com/darlinghq/darling.git}"
IMAGE="${VYRA_DARLING_IMAGE:-localhost/vyra-darling-build:fedora45}"
STAGE="${VYRA_DARLING_DIR:-$HOME/.local/share/vyra/darling}"
SRC_DIR="${VYRA_DARLING_SRC:-$HOME/.local/share/vyra/darling-src}"
DRY_RUN=0

# Fedora 45 build dependencies, verbatim from docs.darlinghq.org
# ("Fedora 45, RHEL 9, CentOS Stream 9, and AlmaLinux 9"), 2026-11-30.
FEDORA45_DEPS="make cmake clang bison dbus-devel flex glibc-devel.i686 fuse-devel systemd-devel elfutils-libelf-devel cairo-devel freetype-devel.x86_64 freetype-devel.i686 libjpeg-turbo-devel.x86_64 libjpeg-turbo-devel.i686 fontconfig-devel.x86_64 fontconfig-devel.i686 libglvnd-devel.x86_64 libglvnd-devel.i686 mesa-libGL-devel.x86_64 mesa-libGL-devel.i686 mesa-libEGL-devel.x86_64 mesa-libEGL-devel.i686 mesa-libGLU-devel.x86_64 mesa-libGLU-devel.i686 libtiff-devel.x86_64 libtiff-devel.i686 libxml2-devel libbsd-devel git git-lfs libXcursor-devel libXrandr-devel giflib-devel pulseaudio-libs-devel libxkbfile-devel openssl-devel llvm llvm-devel libcap-devel libavcodec-free-devel libavformat-free-devel vulkan-loader-devel.x86_64 vulkan-loader-devel.i686 gawk xz libXi-devel"

log() { printf '%s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

check_root() {
    if [ "$(id -u)" -eq 0 ]; then
        die "vyra-darling-setup refuses to run as root: compatibility environments must never run as root (Compatibility Directive 9). Run it as your user."
    fi
}

check_host() {
    command -v podman >/dev/null 2>&1 || die "podman is not installed. Podman ships in the Vyra OS image; this host is not a Vyra image."
    local mem_kb
    mem_kb="$(awk '/^MemTotal:/ {print $2}' /proc/meminfo 2>/dev/null || echo 0)"
    if [ "$mem_kb" -lt 4194304 ]; then
        die "Darling needs a minimum of 4 GB of RAM to build (docs.darlinghq.org); this host has $((mem_kb / 1024)) MB. Build refused."
    fi
    local free_kb
    free_kb="$(df -k --output=avail "$HOME" 2>/dev/null | tail -1 | tr -d ' ')"
    if [ -n "$free_kb" ] && [ "$free_kb" -lt 10485760 ]; then
        die "Darling needs at least 10 GB free disk for the source + build tree; $HOME has $((free_kb / 1024)) MB free. Build refused."
    fi
}

build_containerfile() {
    # Written to a temp dir at build time; the dependency layer is cached
    # by podman, so re-runs skip the dnf step.
    cat <<EOF
FROM fedora:45
RUN dnf install -y $FEDORA45_DEPS \\
    && dnf clean all \\
    && git lfs install --system
EOF
}

do_status() {
    local bin="$STAGE/bin/darling"
    if [ -x "$bin" ]; then
        log "Darling: STAGED at $STAGE"
        [ -f "$STAGE/BUILD_INFO" ] && cat "$STAGE/BUILD_INFO"
        log "Run it: $bin <macOS binary>   (or: vyra-compat run <file>)"
        log "Shell:  $bin shell   (uname inside should say Darwin)"
        return 0
    fi
    if command -v darling >/dev/null 2>&1; then
        log "Darling: installed on PATH at $(command -v darling) (not a Vyra staged install)"
        return 0
    fi
    log "Darling: NOT INSTALLED."
    log "Install: vyra-compat install darling"
    log "  (container source build, experimental; no Flatpak exists on Flathub)"
    return 1
}

do_build() {
    # Dry-run executes nothing, so it skips the host checks and prints the
    # plan instead — this is what the test harness verifies off-image.
    if [ "$DRY_RUN" -eq 1 ]; then
        log "[dry-run] would run:"
        log "  podman build -t $IMAGE -f <tmp>/Containerfile <tmp>"
        log "  podman run --rm --userns=auto -v $SRC_DIR:/src -v $STAGE:/stage $IMAGE bash -c '... clone, cmake, make, make install DESTDIR=/stage ...'"
        log "[dry-run] source: $REPO (git clone --recursive)"
        log "[dry-run] build deps (Fedora 45, docs.darlinghq.org): $FEDORA45_DEPS"
        log "[dry-run] stage dir: $STAGE"
        log "[dry-run] NO kernel module is installed (Compatibility Directive 9)."
        return 0
    fi
    check_root
    check_host
    local tmp
    tmp="$(mktemp -d /tmp/vyra-darling-build.XXXXXX)"
    trap 'rm -rf "$tmp"' EXIT
    build_containerfile > "$tmp/Containerfile"
    log "Building Darling build image (dependencies cached on re-runs)..."
    podman build -t "$IMAGE" -f "$tmp/Containerfile" "$tmp" \
        || die "podman build failed. Check the output above; the container needs network to fetch Fedora 45 packages."
    mkdir -p "$SRC_DIR" "$STAGE"
    log "Cloning Darling source (this is a large clone with submodules)..."
    log "Building inside the container — this can take up to ~1 hour. Progress is printed by the build."
    podman run --rm --userns=auto \
        -v "$SRC_DIR:/src" -v "$STAGE:/stage" "$IMAGE" bash -c '
set -e
if [ ! -d /src/darling/.git ]; then
    git clone --recursive "'"$REPO"'" /src/darling
fi
cd /src/darling
git log -1 --format="%H %ci" > /stage/SOURCE_COMMIT 2>/dev/null || true
mkdir -p build && cd build
cmake ..
make -j"$(nproc)"
make install DESTDIR=/stage
' || die "Darling build failed inside the container. See the output above."
    {
        echo "built: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
        echo "repo: $REPO"
        [ -f "$STAGE/SOURCE_COMMIT" ] && echo "source_commit: $(cat "$STAGE/SOURCE_COMMIT")"
        echo "image: $IMAGE"
        echo "kernel_module: NOT INSTALLED (by design, Compatibility Directive 9)"
    } > "$STAGE/BUILD_INFO"
    log "Darling staged at $STAGE"
    do_verify
}

do_verify() {
    local bin="$STAGE/bin/darling"
    if [ ! -x "$bin" ]; then
        log "Darling: NOT STAGED at $STAGE (no executable $bin)"
        return 1
    fi
    local missing
    missing="$(ldd "$bin" 2>/dev/null | grep 'not found' || true)"
    if [ -n "$missing" ]; then
        log "Darling staged, but libraries are missing on this host:"
        log "$missing"
        log "The build container is Fedora 45, matching the Vyra base — a missing library means this host is not a Vyra image or its libraries differ."
        return 1
    fi
    log "Darling: STAGED and libraries resolve ($bin)."
    [ -f "$STAGE/BUILD_INFO" ] && cat "$STAGE/BUILD_INFO"
    log "Live smoke test (do this on the booted image, not here):"
    log "  $bin shell     then inside: uname   (should say Darwin)"
    log "GUI macOS apps are UNVERIFIED until a booted-image test says otherwise."
    return 0
}

do_uninstall() {
    check_root
    if [ "$DRY_RUN" -eq 1 ]; then
        log "[dry-run] would remove: $STAGE, $SRC_DIR, image $IMAGE"
        return 0
    fi
    rm -rf "$STAGE" "$SRC_DIR"
    podman rmi "$IMAGE" >/dev/null 2>&1 || true
    log "Darling removed (stage dir, source dir, build image)."
    return 0
}

usage() {
    echo "Usage: $0 {status|build|install|verify|uninstall} [--dry-run]"
    echo "  status    staged install state"
    echo "  build     build + stage Darling (container source build, up to ~1h)"
    echo "  install   build + verify"
    echo "  verify    check a staged install (binary + libraries)"
    echo "  uninstall remove the staged install, source and build image"
    exit 2
}

CMD="${1:-}"
shift || true
while [ $# -gt 0 ]; do
    case "$1" in
        --dry-run) DRY_RUN=1 ;;
        *) usage ;;
    esac
    shift
done

case "$CMD" in
    status) do_status ;;
    build) do_build ;;
    install) do_build ;;
    verify) do_verify ;;
    uninstall) do_uninstall ;;
    *) usage ;;
esac
