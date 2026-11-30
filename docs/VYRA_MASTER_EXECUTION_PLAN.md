# Vyra Master Execution Plan — Addresses, Services & Interlinks

**Date:** 2026-11-30. **Owner:** VFM Studios (Dante Leach). **Lead:** Muse AI (Coby).
**Scope:** VyraOS (the OS image), Vyra AI (the user-facing AI services),
Vyra Hive (Personal HIVE + Collective + Sentinel Core), and every backend
service that makes them work together.

## 0. Goal and hard constraints

- **Zero cost.** Every service in this plan is free-tier only. No payment
  method is on file anywhere (Tencent account: none; GitHub: free; Internet
  Archive: free), so exceeding a free quota degrades service but cannot
  produce a bill. No domain purchase, no paid database, no paid AI API,
  no server to rent. If a step needs money, it is out of scope until the
  owner explicitly approves it.
- **Max performance, minimal coding, minimal friction.** Use managed
  services for everything that is not Vyra's own code. No physical server
  to build (owner's goal). No heavy reliance on any one cloud: compute
  stays on-device (HIVE is local-only), the cloud holds coordination,
  metadata and distribution only.
- **Boundaries that stand:** HIVE inference runs on the user's own device,
  never on a cloud AI. EdgeOne's AI models are used ONLY for
  troubleshooting/diagnostics when an integration or implementation issue
  occurs (owner direction 2026-11-27). Torrent is for FILE DISTRIBUTION
  only (ISOs, packs, model files) — never for Collective compute, which
  is direct device-to-device via the directory.
- **Naming rule (owner, 2026-11-30):** EdgeOne project / URL names are
  always longer than 8 letters and shorter than 17 (9–16 characters).

## 1. Address inventory — the whole system needs 10 addresses

**8 public addresses** (6 exist, 2 to create) **+ 2 ops-only consoles.**

| # | Address | Purpose | Status | Cost |
|---|---|---|---|---|
| 1 | `https://<name>.edgeone.dev` (name 9–16 chars; proposed `vyra-landing`, 12) | Flagship VyraOS landing page (static HTML + one small backend function, §5) | TO CREATE — content ready (`workspace/vyra-os/vyra-landing/`, verified 2026-11-30); deploy = direct HTML upload in the EdgeOne console, pick the URL name, use the domain button for the live URL | $0 |
| 2 | `https://vyra-hive.edgeone.dev` | Vyra Hive coordination backend: Collective directory, Sentinel Core report intake, signed TUF metadata | EXISTS (project `makers-9iieppfqfosj`, Free plan; live since 2026-11-27; 0 functions yet — scaffold is Phase 3) | $0 |
| 3 | `https://github.com/Danteleach/Vyra-os` | Vyra OS source, CI (build.yml), release docs | EXISTS (public; branch `visual-assets-batch-01` is the working branch) | $0 |
| 4 | `https://github.com/Danteleach/Vyra-os-packs` | `.vyrapack` distribution (compat packs, model packs) | EXISTS (public, empty — 0 commits; seeded in Phase 4) | $0 |
| 5 | `https://github.com/danteleach/vyra-hive` | vyra-hive project source (auto-deploys to #2 on push) | EXISTS (private; main; initial commit `d17c6e0`) | $0 |
| 6 | `ghcr.io/danteleach/vyra-os:ci` | Built container image (CI pushes it; Titanoboa embeds it in the live ISO) | EXISTS (public image; CI) | $0 |
| 7 | `https://raw.githubusercontent.com/Danteleach/Vyra-os/<branch>/…` | Store catalogue (`vyra-branding/store/catalogue.json`) + Discover featured JSON — read by the OS at runtime | EXISTS (branch-pinned; re-pin to `main`/a tag at release) | $0 |
| 8 | `https://archive.org/details/<item>` (+ its auto-generated `.torrent` + magnet link) | Permanent ISO / pack / model distribution + torrent seeding | TO CREATE — owner creates a free Internet Archive account (Phase 2); the item is created on first upload; the torrent is auto-derived by IA (verify at first upload) | $0 |
| — | `https://pages.edgeone.ai/manage` | EdgeOne console (ops only, not public) | EXISTS | $0 |
| — | `https://console.tencentcloud.com` | Tencent Cloud console (ops only; project account — ID on file in the project records) | EXISTS | $0 |

**Not needed:** no custom domain (a `vyraos.com` would cost money and
adds nothing the deployment domains don't already do), no separate docs
site (docs live in the repos + on the landing page), no status-page
service (status is one Edge Function, §5).

## 2. Service inventory — four services, nothing else

| Service | What it does here | Free tier (verified) | What happens at the limit |
|---|---|---|---|
| **EdgeOne Makers / Pages** (Tencent) | Hosts #1 (landing) and #2 (Hive backend). Static hosting + Edge Functions + Cloud Functions + KV + Blob. | Free: 40 projects; builds 500/mo → **300 build-min/mo from Dec 12, 2026**; 1 concurrent build; 5 GB project storage; 20,000 files/project; Edge Functions 3M exec + 3M ms CPU/mo; Cloud Functions 1M exec + 50,000 GB-s/mo; KV 1 GB; Blob 1 GB. No SLA. (Full limits: `docs/EDGEONE_PLAN.md`.) | Builds/functions pause, nothing bills. Mitigation: static-first design (the landing page has no build step), tiny functions, KV values small. |
| **GitHub** (free) | Source (#3, #4, #5), CI builds (Actions), image registry (#6), artifact hosting (temporary). | Public repos: unlimited Actions minutes, free GHCR for public images, free artifacts (retention-limited — artifacts EXPIRE, which is why #8 is the permanent home). | Actions queue; artifacts expire (expected — never the permanent download). |
| **Internet Archive** (free) | Permanent file hosting (#8) + torrent seeding for ISOs/packs/models. | Free uploads with a free account; no hard per-item cap in practice for this scale (~3 GB ISO is ordinary there). | Upload review / rate limits on brand-new accounts; mitigated by uploading once per release, not per build. |
| **Torrent (P2P)** | Distribution of big files (§4). No service to run: IA is the seeder of record; downloaders seed each other. | $0. Uses IA's torrent + public trackers (the `.torrent` file carries them). | Slow if few seeders; mitigated by IA always seeding + the landing page asking downloaders to keep seeding. |

No database service, no VM, no container host, no paid DNS, no paid
email service (project mail is the project's free Gmail mailbox — address on file in the project records).

## 3. Interlink map — who calls whom

| From | To | What flows | When |
|---|---|---|---|
| Landing page (#1) | GitHub (#3) | "Follow development" link → repo | User clicks |
| Landing page (#1) | IA (#8) | Download button → ISO file; magnet link → torrent | User clicks (Phase 2) |
| Landing page (#1) | Hive backend (#2) | Status widget → Edge Function `/api/status` (version, latest release, Hive directory health) | Page load (cached, tiny) |
| Vyra OS image (installed/live) | GHCR (#6) | `bootc upgrade` pulls the new image | Update check |
| Vyra OS image | Hive backend (#2) | Collective directory: register / discover eligible devices; task mailbox (poll-based, no WebSocket — serverless can't hold one) | Only when the user opts into the Collective + is eligible |
| Vyra OS image | Hive backend (#2) | Sentinel Core: sanitized issue reports (secret-scanned) → intake | On a detected issue, with consent |
| Vyra OS image | GitHub raw (#7) | Store catalogue + Discover featured JSON | Store / Discover open |
| Vyra OS image | IA (#8) | Packs / model files via torrent or direct download | User installs a pack |
| vyra-hive repo (#5) | Hive backend (#2) | Push → auto-deploy (EdgeOne Git import) | Every push |
| Vyra-os repo (#3) | GHCR (#6) + artifacts | CI builds image → pushes to GHCR; ISO/qcow2 as artifacts (expiring) | Every run (run 28 next) |
| CI artifacts | IA (#8) | Release ISO copied to IA once per release (not per CI run) | Release only |
| Edge Functions (#2) | KV / Blob | Directory entries (KV `vyra-hive-directory`); sanitized reports (Blob `vyra-hive-reports`); signed TUF metadata (Blob/static) | On request |
| Landing backend (#1) | KV (same project) | Status values (latest version, release date) | On deploy / on request |

**Rule:** the OS never depends on any cloud service to boot or to run
local AI. If EdgeOne, GitHub or IA is down, the OS still boots, HIVE
still runs locally, and only the optional bits (Collective discovery,
Store catalogue refresh, update check) degrade. That is the
offline-first design, and it is also what keeps the free tiers small:
the cloud is coordination + distribution, never the computer.

## 4. Torrent P2P design — distribution only, zero cost

**Principle:** the ~3 GiB live ISO is too big to serve from a 5 GB
project quota and too big to re-download from an expiring GitHub
artifact. BitTorrent fixes both: the file is hosted once (Internet
Archive) and every downloader also uploads, so bandwidth scales with
users instead of with the bill (which is $0 either way).

- **Seeder of record:** Internet Archive. Uploading a file to an IA item
  auto-derives a `<item>_archive.torrent` + magnet link (verify at first
  upload — if IA ever stops deriving it, generate the `.torrent` locally
  with a free tool and upload it next to the file). IA seeds forever.
- **What gets torrented:** the release live ISO (primary), the qcow2
  (secondary), `.vyrapack` files (Part 2/3 packs), and large AI model
  packs when HIVE model delivery lands. Never CI artifacts (they expire)
  and never per-commit builds — one torrent per RELEASE only.
- **Where the links live:** the landing page (#1) download section
  (direct IA link + `.torrent` file + magnet link, side by side) and the
  Vyra-os repo README (same three links). The OS's own update path does
  NOT use torrent (bootc pulls from GHCR — torrent is for humans
  downloading ISOs/packs, not for the updater).
- **Seeding policy:** IA always seeds. The landing page asks downloaders
  to keep seeding after their download finishes (one line, no enforcement).
  No seedbox, no tracker to run, no account beyond the one free IA
  account. If IA is ever unavailable, GitHub artifacts are the fallback
  for the current release only.
- **Naming:** one IA item per release, e.g. `vyra-os-0-0-0-live-iso`
  (IA item names allow hyphens; keep them short and versioned). The
  `.torrent` and magnet are version-pinned — an old torrent keeps working
  for its old release; a new release gets a new torrent.

## 5. Per-system wiring — what each system is, in one paragraph each

**VyraOS (the image).** Fedora bootc 45 + Plasma, built by GitHub
Actions (#3 → #6), installed from the live ISO (#8). On the device it
talks to: GHCR for updates, the Hive backend (#2) only for Collective
discovery + Sentinel intake (both opt-in), GitHub raw (#7) for the Store
catalogue, IA (#8) for pack/model downloads. It works fully offline
without any of them.

**Vyra AI services (the web services for Vyra AI).** This is the
landing page's backend + the Hive coordination endpoints — NOT inference.
Two tiny backends, both serverless, both $0:
- Landing project (#1): one Edge Function, `GET /api/status`, reading
  the latest version + release date from KV (set at deploy time). It
  powers the landing page's status line ("Latest: VyraOS 0.0.0 — in
  development"). No user data, no AI call.
- Hive project (#2): `vyra-directory` Edge Function + KV namespace
  `vyra-hive-directory` (Collective register/discover + poll-based task
  mailbox) and `vyra-intake` Cloud Function + Blob bucket
  `vyra-hive-reports` (sanitized Sentinel Core reports). Signed TUF
  metadata is served as static files / Blob objects from the same
  project. No inference runs here — the HIVE brain stays on-device.
  (EdgeOne AI models: troubleshooting/diagnostics only, per the standing
  rule. If the owner ever wants a cloud AI endpoint, that is a new
  decision, not part of this plan.)

**Vyra Hive (Personal HIVE + Collective + Sentinel Core).** Personal
HIVE is entirely on-device (llama.cpp + local models; no address
needed). The Collective needs exactly one address — the directory (#2) —
because devices find each other through it and then talk directly.
Sentinel Core needs exactly one address — the intake (#2) — because
sanitized reports go there and signed updates come back from it (Blob).
Both ride the same vyra-hive project, so the Hive adds zero new
addresses beyond #2.

**VYRA STORE / ARENA / Link / Sentinel (on-device apps).** They read
data from #7 (catalogue) and #8 (packs) and report nothing to the cloud
except through the two Hive endpoints above. No per-app backend, no
per-app address.

## 6. Execution phases — minimal coding first

| Phase | Work | New code | Owner needed? |
|---|---|---|---|
| **0 — Exists** | Everything in §1 marked EXISTS. Nothing to do. | — | — |
| **1 — Landing page live** | Deploy `workspace/vyra-os/vyra-landing/` to EdgeOne by direct HTML upload (index.html + assets/, no build step). Pick the URL name (9–16 chars; proposed `vyra-landing`, 12). Use the domain button for the live URL. Add the one `/api/status` Edge Function + KV value (latest version). | ~40 lines (one function) | Pick the URL name |
| **2 — Permanent distribution** | Create the free IA account; upload the run-28 release ISO as the first IA item; verify the auto-torrent + magnet; put the three download links (direct / .torrent / magnet) on the landing page + repo README. | ~0 (links only) | Create the IA account (free) |
| **3 — Hive backend** | Scaffold `vyra-directory` (Edge Function + KV) and `vyra-intake` (Cloud Function + Blob) in the `danteleach/vyra-hive` repo; auto-deploys to #2 on push. Wire the OS client in the HIVE fractions (Package 2). | ~300 lines (two small functions + client calls) | — |
| **4 — Packs + signed metadata** | Seed `Vyra-os-packs` (walkthrough + first `.vyrapack` — the compat pack); publish signed TUF metadata from #2 (Blob/static). Wire the OS pack client. | Pack tool + metadata publisher (HIVE S8) | — |
| **5 — Release process + limits watch** | One checklist per release: build (run N) → artifacts → IA upload + torrent → landing status update → announce. Monthly check of the free-tier gauges (EdgeOne build-minutes, Blob/KV use, IA). | Checklist only | — |

**Order matters:** Phase 1 and 2 need no new backend code and unblock
the public presence. Phase 3 is the only real backend work and it is
two small functions. Nothing in this plan needs a framework, a
database, or a server process.

## 7. Owner-gated actions (the only things Muse cannot do alone)

- Pick the landing page URL name (9–16 chars) at deploy time.
- Create the free Internet Archive account (Phase 2).
- Paste `build.yml` for run 28 (still pending — remote build.yml is the
  old version as of 2026-11-30 ~16:34 EST; run 28's ISO is the first
  release candidate for Phase 2).
- HP Victus SKU + logo approval + Constitution/Charter (existing
  blockers; unchanged by this plan).

## 8. What is NOT needed

- No custom server, VPS, or seedbox. No paid DNS or domain. No paid
  database (KV + Blob cover it). No paid email (Gmail is free). No
  tracker to run (IA's torrent carries the trackers). No CDN to buy
  (EdgeOne's global edge is the CDN). No EdgeOne AI model in the
  user-facing path. No new GitHub org (personal repos suffice). No
  separate service per app — one Hive backend serves every app.

## 9. Free-tier limit watchlist (check monthly; all $0, all degrade-safe)

| Limit | Size | First risk | Mitigation |
|---|---|---|---|
| EdgeOne build-minutes | 300/mo from Dec 12, 2026 | Landing page rebuilds (none — no build step) + vyra-hive deploys | Deploy static; keep functions small; don't rebuild on every commit |
| EdgeOne project storage | 5 GB / project | Landing assets (~420 KB now) + Hive metadata | Tiny by design; ISOs never go here |
| EdgeOne Blob / KV | 1 GB each | Sentinel reports / directory entries | Reports are sanitized + small; directory entries are KBs |
| Edge Functions / Cloud Functions | 3M / 1M execs/mo | Status checks + directory polls | Poll intervals are minutes, not seconds; status is cached |
| GitHub artifacts | Expire (~90 days) | Treating an artifact as permanent | IA is the permanent home; artifacts are build intermediates only |
| Internet Archive | New-account upload review | First upload delayed | Upload once per release; keep the item public and well-described |

## 10. Status

| Item | Status |
|---|---|
| Address inventory (§1) | COMPLETE — 10 addresses (8 public + 2 ops); 6 public exist, 2 to create |
| Service inventory (§2) | COMPLETE — 4 services, all $0 |
| Interlink map (§3) | COMPLETE |
| Torrent design (§4) | COMPLETE (design; live after Phase 2 first upload) |
| Landing page content | IMPLEMENTED (workspace/vyra-os/vyra-landing/, verified 2026-11-30) |
| Landing page hosting (Phase 1) | NOT STARTED — deploy via direct upload once the owner picks the URL name |
| IA item + torrent (Phase 2) | NOT STARTED — needs the free IA account + run 28's ISO |
| Hive backend functions (Phase 3) | NOT STARTED — scaffold in the HIVE Package 2 fractions |
| Packs + signed metadata (Phase 4) | NOT STARTED |
| VYRA COMPAT foundation | IMPLEMENTED + PUSHED 2026-11-30 (commit `6cdfeb4c`, 5 files, remote-verified; live verification rides run 28) |
| Run 28 build | BLOCKED — owner must paste build.yml (remote still old as of 2026-11-30 ~16:34 EST) |

**Bottom line:** 10 addresses, 4 free services, ~350 lines of new backend
code total, $0. The public presence (landing + permanent downloads) is
two deploys away; the Hive backend is two small functions away; nothing
else needs building.
