# VYRA HIVE 2.0 — Compiled Build List

## Execution system — read first (Nemo game-build methodology)

This list runs the same way Nemo runs a game build (PRD v4 execution system):

- **Build list is the single source of truth.** Every directive, addendum, and owner update goes on this list as an item with an ID and a status. Nothing is built that is not on the list.
- **Auto-complete the next tasks.** After every owner message, the next items in priority order are worked automatically — no per-item prompt needed.
- **Priority: stability, then performance, then aesthetics — lower-credit work first.** Stability items (the base, safety, reliability) always come before performance, and performance before aesthetics.
- **Base first, then layers.** Build the base first, then effects and layered improvements on top — never layers on a broken base.
- **The directive travels with the build.** The HIVE 2.0 directive + addendum travel with every build, the way a game directive travels with the HTML on every run.
- **Minimise credits, spend them on creation.** The cheapest path that does not sacrifice functionality or performance; the best workaround available when the direct path is blocked.
- **Verification is live or it does not count.** An item counts for nothing until it is verified working in a booted live ISO (the OS equivalent of live play). A config check, a syntax check, or an interface existing is not verification. A listed item marked done without live verification is a defect in this list.
- **Clean-room only.** No decompilation, no 1:1 copying of protected assets/code/characters/maps. Original work only.
- **Depict the vision 1:1.** Do not redact, alter, deviate from, or reject any part of the owner's directive; if a part cannot be built as written, say so plainly and propose the workaround — do not silently change it.

**Owner:** VFM Studios. **Directives:** `~/workspace/vyra-os/VYRA-HIVE-2-Directive-SOURCE.md` + `~/workspace/vyra-os/VYRA-HIVE-2-ADDENDUM-SOURCE.md` (both 2026-11-27).
**Pacing cycle 1:** 2026-11-27 → 2026-12-28 (31 days). **NO DEADLINE — this is an ongoing evolution.** The 31-day window is only how task + credit usage is distributed; it rolls forward into the next cycle when it ends. The list never closes: items complete fractionally, new updates keep arriving, and each cycle ends with a release build rather than a finish line.
**Dynamic adjustment (owner, 2026-11-27 ~12:44 EST):** the fractions adjust to the credits actually available. Before each fraction, available usage is checked; if the owner starts another project or usage goes elsewhere, the HIVE 2.0 fractions shrink automatically (fewer items per session, docs-only fractions, heavy builds deferred) to fit what remains. The release-build reserve is a floor — it is never spent on other work. If credits run low, implementation pauses and only docs/planning continue until the next reset, rather than hitting 100%.
**Usage note:** user is at 93% of the free weekly limit (no subscription); weekly limit resets Nov 30 4:01 PM EST. Heavy implementation fractions start after the reset. Reserve is held for each cycle's release build.
**Rule:** an item is DONE only when built + tested live (never merely because its interface exists). New updates from the owner are added to this list and slotted by priority tier + dependency, when best available — not blindly appended at the end.
**Statuses (game-build vocabulary):** DONE (built + live-verified), IN PROGRESS, NOT STARTED, BLOCKED (owner), NEEDS REVIEW (built but not yet live-verified, or needs the owner's input), AWAITING ASSETS (waiting on something the owner must supply).

## STABILITY

| ID | Item | Status | Evidence / note |
|---|---|---|---|
| S1 | Phase 1 audit — HIVE 2.0 | DONE | `docs/HIVE_2_PHASE1_AUDIT.md`, 474 lines, 2026-11-27 |
| S2 | Phase 1 audit — Addendum (Voice, Learning, Sentinel Core) | DONE | `docs/HIVE_2_ADDENDUM_PHASE1_AUDIT.md`, 408 lines, 2026-11-27 |
| S3 | Run-27 boot test — installer window, shell startup ×3, KRunner, Plymouth, Phase A4 re-verification; screenshot every new screen transition | IN PROGRESS | Subagent running; ISO verified (sha256 64bbe53e…) |
| S4 | Run 28 — 1.1 build: owner pastes build.yml → trigger → boot test | BLOCKED (owner) | Paste file `workspace/vyra-os/build.yml` (sha256 41379f1b, 254 lines) |
| S5 | Personal HIVE foundation — identity, baseline local AI, private memory, app boundaries, device enrollment, local sync, recovery | IN PROGRESS | Directive Phase 2. Partial-dive correction: installer-time AI setup is NOT viable (Anaconda webui has no addon API) — hardware-aware setup must be a first-boot wizard app, not an installer step. 2026-11-30: hardware detection DONE — scripts/hardware-report.py now reports CPU instruction sets, NPU, GPU VRAM, swap/zram, SMART + a model-tier hint (verified locally: py_compile OK, T0 hint on the sandbox). First-boot wizard, baseline AI packaging, memory, boundaries, enrollment, sync, recovery still NOT STARTED. 2026-11-30: deep-dive correction #4 VERIFIED — Fedora llama-cpp b9840-2.fc45 ships cpu+hip only, no Vulkan (F45 filelists metadata); Victus is CPU-only via llama.cpp unless AMD dGPU; Vulkan route is ollama-vulkan (libggml-vulkan.so verified). 2026-11-30: ENGINE CHOICE DECIDED + CONFIRMED by owner — Ollama 0.24.0-4.fc45 + ollama-vulkan, Qwen3.5 tiers (docs/HIVE_ENGINE_DECISION.md); baseline AI packaging DONE — Containerfile installs the engine, scripts/vyra-model-setup.sh + scripts/vyra-model/ (Modelfile.template, tier-map.json) ship in the image, setup logic 12/12 tests pass (scripts/vyra-model-test.py). 2026-11-30: OWNER CAP — default tier was T0 (qwen3.5:0.8b, ~20% of a full model: 0.8B params = 20% of 4B, 1.2–1.3 GB download ≈ 19% of the 9B default); bigger tiers were opt-ins via --max-tier. 2026-11-30: BUDGET EXPANDED + DEFAULT LIFTED (owner): 5 GB engine+model + 1 GB learning buffer on top (6 GB total, confirmed reading) — default tier is now T1 (qwen3.5:4b, 3.3–4.0 GB, fits with ~0.9 GB spare); T0 stays available via --max-tier T0. Setup logic 13/13 tests pass (scripts/vyra-model-test.py). Live run needs run 28+. First-boot wizard app, memory, boundaries, enrollment, sync, recovery still NOT STARTED. |
| S6 | Privacy gateway — classify, reject prohibited content, isolate task packages, audit log, delete temp data | IN PROGRESS | Design doc DONE 2026-11-30 (docs/HIVE_2_PRIVACY_GATEWAY.md: three boundaries, data classes, allow-list, egress check, task isolation, audit log, failure modes); implementation NOT STARTED. Directive Phase 5; cross-user compute forbidden until its tests pass. Partial-dive correction: the gateway is best-effort, not a guarantee — default-local + allow-list is the real control |
| S7 | Sentinel Core reporting — local issue log, sanitization, secret scan, provenance + confidence labels, consent gate | NOT STARTED | Addendum §4–§5 |
| S8 | Signed update pipeline — TUF metadata, signing, threshold signatures, 11 release stages, staged rollout, rollback, key revocation | NOT STARTED | Addendum §7; needs decision D2. Partial-dive correction: TUF does NOT secure bootc images — cosign/sigstore for the image + TUF for the metadata layer |
| S9 | Security controls — intrusion detection, file-integrity monitoring, incident response, IP protection, anti-theft | NOT STARTED | Addendum §8 |
| S10 | Offline / failure behavior — local AI continues, safe withdrawal, coordinator failure, node loss, revocation | IN PROGRESS | Directive §14. Spec DONE 2026-11-30 (docs/HIVE_2_OFFLINE_FAILURE_SPEC.md: principles, failure matrix F1–F10, safe-withdrawal protocol); implementation + live tests still NOT STARTED. |
| S11 | Owner-only learning controls — inspect / correct / disable / delete / export / backup / restore memory | NOT STARTED | Addendum §2; depends on S5 |

## PERFORMANCE

| ID | Item | Status | Evidence / note |
|---|---|---|---|
| P1 | Collective foundation — node registration, discovery, mutual auth, worker protocol, coordinator, scheduler, resource monitoring | NOT STARTED | Directive Phase 3; same-user devices first. 2026-11-30: directory + intake scaffold code written + tested locally (workspace/vyra-os/vyra-hive/: edge-functions/api/directory.js, cloud-functions/api/intake.js, 10/10 node tests pass); push + deploy BLOCKED on GitHub App access to private danteleach/vyra-hive. |
| P2 | Eligibility + resource protection — power (plugged in OR battery >70% strictly) + network rules, CPU/mem/GPU/NPU bounds, thermal, foreground priority | NOT STARTED | Directive Phases 4–5. 2026-11-30: eligibility checker DONE (scripts/vyra-hive-eligibility.py + scripts/hive-eligibility-test.py, 12/12 checks pass incl. the exact-70% battery edge; network is user-designated, unknown counts as metered, NM flag is a hint only); CPU/mem bounds via donation limits, thermal + foreground priority + GPU/NPU bounds still NOT STARTED. |
| P3 | Distributed scheduler + task decomposition — prioritization, timeout, retry, withdrawal, result validation | NOT STARTED | Directive §12 |
| P4 | Voice engines — Piper TTS + whisper.cpp STT, offline, low latency | NOT STARTED | Addendum §1.3; needs decision D4 (Piper has no Fedora RPM) |
| P5 | Optimization + expansion — heterogeneous inference, GPU/NPU scheduling, parallel execution, public knowledge indexing | NOT STARTED | Directive Phase 8 |

## AESTHETICS

| ID | Item | Status | Evidence / note |
|---|---|---|---|
| A1 | Settings → Vyra HIVE → Distributed Intelligence (master toggle + all controls) | NOT STARTED | Directive Phases 6–7 |
| A2 | HIVE dashboard — Personal + Collective sections, local vs distributed indicators | NOT STARTED | Directive §13 |
| A3 | Voice settings + personality — Settings → Vyra → Voice, proactive alerts, notification levels | NOT STARTED | Addendum §1, §11 |
| A4 | Security / diagnostics / updates settings — Settings → Vyra → Security & Privacy / Diagnostics / Updates | NOT STARTED | Addendum §11 |
| A5 | Voice UX polish — natural phrasing, interruption / cancellation, speed / volume / voice selection | NOT STARTED | Addendum §1.2, §1.5 |

## OWNER DECISIONS (gate items — asked all at once, from the audits)

| ID | Decision | Blocks |
|---|---|---|
| D1 | Model delivery route — .vyrapack (RECOMMENDED, dive) / on-demand download / external media. Tooling DONE 2026-11-30: scripts/vyra-pack.py + docs/VYRA_PACK_FORMAT.md (create/verify/list/apply --dry-run, verified locally incl. tamper-fail); live apply + rollback still need a booted image. | S5, P4 |
| D2 | TUF architecture — signed bootc images / signed packs / hybrid | S8 |
| D3 | Sentinel Core global side — report intake host, signing keys, update repo, governance | S7, S8 |
| D4 | Piper TTS delivery — PyPI / vendored binary / COPR / self-packaged RPM | P4 |
| D5 | HP Victus SKU | S5 (model selection), P2 |
| D6 | Logo approval (GitHub profile picture) — pre-existing, separate | — |
| D7 | Collective directory / relay server — VFM-run server vs LAN-only v1 (largest scope decision; partial dive: mDNS is link-local only, WireGuard/mTLS give no discovery, Tailscale discovery is its hosted control plane) | P1, P3 |

**EdgeOne (owner, 2026-11-27 ~13:18 EST):** the owner has an EdgeOne app website (Tencent Cloud) with server backend functionality, offered for the HIVE 2.0 server-side tasks. Direction: EdgeOne edge functions as the lightweight directory/relay (D7) and report-intake + signed-metadata host (D3) — coordination only, not compute. The goal is NO physical server and NO heavy cloud reliance: compute stays distributed on-device, the cloud piece is only discovery, intake, and signed metadata, with LAN-only as the fallback when EdgeOne is unreachable. Free tier (owner ~13:20 EST): free and easy to set up, BUT has limitations — the design must stay within the free tier's limits. RESEARCH + PLAN DONE 2026-11-27 ~13:2x EST (docs/EDGEONE_PLAN.md): product is EdgeOne Makers/Pages (NOT the EdgeOne CDN plan); free limits — 40 projects, builds 500/mo → 300 build-min/month from Dec 12 2026, Edge Functions 3M exec + 3M ms CPU/mo (5 MB code, 1 MB body), Cloud Functions 1M exec + 50,000 GB-s/mo (was 500,000), KV 1 GB, Blob 1 GB, project storage 5 GB, no SLA, quotas may change. VIABLE for coordination-only (directory/registry + task mailbox, report intake, signed metadata); NOT viable for OS images (3 GB ISO > Blob 1 GB) or persistent relay (serverless request/response only — poll-based store-and-forward). ACCOUNT CREATED 2026-11-27 15:12:40 EST (Option B, separate account, account ID, APPID and project mailbox on file in the project records). PROJECT CREATED 2026-11-27 ~15:41 EST: vyra-hive (ID makers-9iieppfqfosj, workspace makers-workspace Free plan), template Paradigm Shift by HTML5 UP (minimal static HTML), private GitHub repo danteleach/vyra-hive (main, commit d17c6e0), first deployment dppoyjusjmsq Success, live at https://vyra-hive.edgeone.dev (HTTP 200 verified). 0 Edge Functions / 0 Cloud Functions / 0 Agents — scaffold comes in the implementation fractions. NOTE: creating the project required installing the EdgeOne Makers GitHub App (installation 186619911) on danteleach with read/write access to administration, code and pull requests for ALL repositories — owner can limit/revoke in GitHub Settings > Applications.

**Partial deep dive (2026-11-27):** `docs/HIVE_2_DEEP_DIVE.md` (195 lines, 38,423 bytes, marked PARTIAL — cancelled to save usage; §3.5+, §4, §5, §6, §7 missing). Its 10 corrections are recorded in the items above and in MEMORY.md.

## 31-day pacing (guide, not a promise — fits when best available)

- **Days 1–3 (Nov 27–29):** docs only. Audits DONE, build list DONE, permissions ask. No heavy builds. Usage stays minimal (already 93%).
- **Nov 30:** weekly usage limit resets (4:01 PM EST) — capacity replenishes inside the window.
- **Days 4–10:** S3 + S4 complete (run-27 verdict, run-28 build + boot test) — the final-build reserve.
- **Days 11–20:** S5–S7 + S11 (Personal HIVE foundation, privacy gateway, reporting, learning controls) — Package 1.
- **Days 21–26:** P1–P3 + S8–S10 (Collective, protection, signed updates, failure behavior) — Package 2.
- **Days 27–31:** P4–P5 + A1–A5 (Voice engines, optimization, all UI) — Package 3; then the cycle's release build + notify owner when ready for testing. The evolution continues into the next 31-day cycle — there is no finish line.
- New owner updates slot into the list by tier + dependency when best available; each cycle ends with a release build, and the work rolls forward.
