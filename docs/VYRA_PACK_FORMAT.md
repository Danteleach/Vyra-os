# .vyrapack format & the Vyra Pack tool

Status: tool IMPLEMENTED 2026-11-30 (`scripts/vyra-pack.py`); verified locally
(create / verify / tamper-fail / list / apply `--dry-run`). Live apply and
`bootc rollback` still need a booted Vyra OS image (run 28+) — the tool
refuses a real apply anywhere else.

## Why packs exist

Vyra OS is a bootc system: `/usr` is read-only at runtime, so the supported
upgrade path is a **new derived image**, not a file-drop or `dnf install`.
A `.vyrapack` is how a part of the OS (performance set, aesthetics set, a
model bundle for HIVE 2.0) is delivered and applied. The design lives in
`docs/ISO_SPLIT_PACKS.md` ("Pack format and the apply mechanism"); this file
documents the tool that implements it.

## Format (v1)

A `.vyrapack` is a gzipped tarball containing:

- `vyra-pack.json` — manifest (first entry in the archive):
  `{ format_version, id, version, requires, base_image, files, next, created_utc }`
  - `requires`: the VyraOS version this pack applies to (e.g. `1.1`).
  - `base_image`: the local base image the derived build starts from
    (e.g. `localhost/vyra-os:1.1-core`).
  - `files`: one entry per packed file — `{ path, sha256, size_bytes }`.
  - `next`: `{ url, sha256 }` of the following part, or `null` (end of chain).
- `payload/` — RPMs (or a local dnf repo dir) and config/theme files.
- `Containerfile.pack` — builds the derived image, e.g.
  `FROM localhost/vyra-os:1.1-core`, then installs the payload. If the source
  dir has none, `create` generates a default one (installs any `*.rpm` in the
  payload, copies the rest).

## Tool usage

```sh
# Build a pack from a source dir (must contain payload/)
python3 scripts/vyra-pack.py create src/pack-performance \
  --id performance --version 1.1 --requires 1.1 \
  --next-url https://example.invalid/vyra-os-1.1-aesthetics.vyrapack \
  --next-sha256 <sha256-of-next-part> \
  -o vyra-os-1.1-performance.vyrapack

# Verify hashes + version requirement (exit 0 = PASS, 1 = FAIL)
python3 scripts/vyra-pack.py verify vyra-os-1.1-performance.vyrapack

# Show the manifest and contents
python3 scripts/vyra-pack.py list vyra-os-1.1-performance.vyrapack

# Preview the apply steps (verify first; never runs podman/bootc here)
python3 scripts/vyra-pack.py apply --dry-run vyra-os-1.1-performance.vyrapack
```

`verify` checks every listed file's SHA256 and size against the tarball
contents, rejects unlisted files, rejects unsafe tar paths (absolute or `..`),
and refuses when the pack's `requires` does not match the system version
(read from `/usr/share/vyra/VERSION`, else the repo `VERSION` file, else
`--system-version`). A pack that fails verify is never applied.

Apply on a booted Vyra system (operator runs these; the tool prints them):

1. `podman build -f Containerfile.pack -t localhost/vyra-os:<version>-<id> .`
   — from the base image already on disk, no re-download.
2. `bootc switch localhost/vyra-os:<version>-<id>`
3. Reboot. Rollback available via `bootc rollback` if it fails.
4. Read the manifest's `next` entry and offer to download the next part.
   Skipping a part is supported: a later part's `Containerfile.pack` builds
   from whichever base is present (core or an earlier part).

## Verification (local, 2026-11-30)

Fixture: a source dir with `payload/` holding two small files (a config file
and a placeholder RPM) plus a `Containerfile.pack`. Results:

- `create` → pack written, manifest lists 3 files, pack SHA256 printed.
- `verify` → PASS (hashes match, requires 1.1, system 1.1 OK).
- Tamper test → a pack rebuilt with a modified payload file but the original
  manifest → `verify` FAILs with the sha256 mismatch named. (Also:
  `--system-version 0.0.0` against a pack requiring 1.1 → FAIL.)
- `list` → manifest + 3 files shown.
- `apply --dry-run` → verify PASS, then the exact podman/bootc commands,
  the Containerfile contents, and the next-part offer printed; nothing executed.
- `apply` without `--dry-run` in this sandbox → REFUSED (no usable
  podman/bootc here), with a clear message.

## What is NOT done

- Live apply + `bootc rollback` on a booted image (needs run 28 or later).
- `scripts/build-packs.sh` (builds both pack tarballs + manifests + SHA256SUMS
  from the source tree, enforces per-part budgets) — still to write.
- GitHub workflow release-upload steps for `vyra-os-packs`.
- Signing: packs carry SHA256 only today. The signed-update design (cosign +
  TUF, build list D2/S8) will add signatures; do not treat a hash as a
  signature — a hash proves the pack is intact, not who made it.
