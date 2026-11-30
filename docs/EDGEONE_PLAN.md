# EdgeOne for VYRA HIVE 2.0 — Limitations, Viability & Execution Plan

**Date:** 2026-11-27 · **Owner authorization:** create the account/project with the same information we currently have, after researching the limitations; articulate plan + viability; then execute.
**Status:** RESEARCH DONE + PLAN WRITTEN. Execution of the account/project step is waiting on the owner (see §5) — see why below.

## 1. Which EdgeOne (important — there are two)

- **EdgeOne Makers (formerly EdgeOne Pages)** — `pages.edgeone.ai` — the serverless full-stack app platform: static sites + Edge Functions + Cloud Functions + KV + Blob + custom domains + free SSL + Git deploys. **This is the product the owner's app website uses** ("an app website with server backend functionality") and the product this plan uses.
- **EdgeOne CDN/security** (`edgeone.ai`) — the CDN + DDoS/WAF platform with Free/Personal/Basic/Standard/Enterprise plans. NOT used here. Its Free plan is a limited beta that needs a redemption code, and it is a different quota system. Do not confuse the two.

## 2. Free-tier limitations (researched 2026-11-27)

Sources: EdgeOne Makers free-edition quotas page (`pages.edgeone.ai/document/limits-and-quotas`), EdgeOne plan comparison (`edgeone.ai`), third-party write-ups of the Nov 2026 commercialization. Figures are the published free-edition limits, not permanent guarantees — Tencent says quotas may be adjusted after commercialization.

| Resource | Free-edition limit |
|---|---|
| Projects | 40 |
| Builds | 500/month → **300 build-minutes/month from Dec 12, 2026** (commercialization change) |
| Concurrent builds / build timeout | 1 / 20 minutes |
| Total project storage | 5 GB (all projects) |
| Files per project / max file | 20,000 / 25 MB |
| Edge Functions | 3,000,000 executions/month; 3,000,000 ms CPU time/month; code package 5 MB; request body 1 MB |
| Cloud Functions | 1,000,000 executions/month; **50,000 GB-s/month** (was 500,000 — reduced Dec 12, 2026); code package 128 MB; request body 6 MB; 500 concurrent |
| KV storage | 1 GB total (max ~10 namespaces); max value 1 MB per the quotas page |
| Blob storage | 1 GB; single value 25 MB |
| Built-in AI models | 500,000 tokens/month (not needed — HIVE AI is local-only) |
| Custom domains / SSL | 200 / free SSL |
| SLA / support / advanced security | No SLA; basic DDoS + basic WAF; basic logs only; OWASP WAF + full bot management are paid |

**Hard constraints that shape the design:**
- **No long-running server processes.** Everything is serverless request/response. There is no persistent WebSocket relay — the Collective directory must be **store-and-forward / polling** (device registers, looks up peers, polls a task mailbox), not a live broker.
- **No big files.** A 3 GB live ISO does not fit Blob (1 GB) or a project (5 GB total). OS images stay where they already are: GitHub artifacts / Internet Archive. EdgeOne hosts **metadata only** (TUF metadata, release manifests, small signed files).
- **Quotas move.** Commercialization launched Nov 9–11, 2026; adjusted quotas take effect Dec 12, 2026 for transition users, and Tencent reserves the right to adjust again. The design must tolerate quota changes and must have the LAN-only fallback (already in the directive).
- **No SLA, basic protection only.** This is a coordination layer, not a safety-critical dependency — the OS must work fully offline and LAN-only when EdgeOne is unreachable.

## 3. Viability verdict

**VIABLE for the coordination-only role. NOT viable as a compute platform or image host — by design, and that is the point.**

| HIVE 2.0 server-side need | Fits the free tier? | How |
|---|---|---|
| Collective directory / relay (D7) — device registration, peer lookup, task mailbox | **Yes** | Edge Function + KV namespace. Heartbeats and lookups are tiny JSON; 3M executions/month is far above a small fleet's needs. Poll-based, no persistent connections. |
| Sentinel Core report intake (D3) — sanitized issue reports | **Yes** | Cloud Function (1M exec/month, 6 MB body) + Blob (1 GB). Reports are small, infrequent JSON. |
| Signed update metadata (S8) — TUF metadata, release manifests | **Yes** | Static hosting / Blob. Metadata files are kilobytes. Full images stay off EdgeOne. |
| Cross-device model distribution | **No** | Models are gigabytes; they are never in the cloud. Local-only delivery (.vyrapack / on-demand / media) per decision D1. |
| Live compute offload / relay of AI tasks | **No** | Compute stays distributed on-device (the Collective). EdgeOne never runs a model. |

**What could break it:** a quota cut below current levels (mitigated by LAN fallback + tiny usage), or the fleet growing past 3M function calls/month (not plausible for the coordination layer at this scale — revisit if it ever happens).

## 4. Execution plan

1. **Account / project (owner step — see §5).** Use the EXISTING EdgeOne account (the owner already has a deployed app website, so an account exists). Create a NEW EdgeOne Makers project inside it — e.g. `vyra-hive` — for the coordination layer. Do NOT create a second account with the same email (Tencent accounts are keyed by email/phone; a duplicate registration is expected to fail, and it would split billing/quotas).
2. **Scaffold (Muse).** In the new project: (a) Edge Function `vyra-directory` + KV namespace `vyra-hive-directory` (device register / heartbeat / lookup / task mailbox); (b) Cloud Function `vyra-intake` + Blob bucket `vyra-hive-reports` (sanitized report intake); (c) static hosting for signed TUF metadata + release manifests.
3. **Deploy + verify (Muse + owner sign-in).** Deploy the functions from the repo, then test from a local client: register a device, look it up, post a task, post a sanitized test report, fetch a signed manifest. Verify usage in the EdgeOne console stays inside the free tier.
4. **Wire into Vyra OS (implementation fractions, Phases 3/7).** The on-device client (in the image) talks to the EdgeOne endpoints; every call has a LAN-only fallback and an offline mode. No OS feature depends on EdgeOne being reachable.
5. **Ongoing.** Re-check quotas after the Dec 12, 2026 adjustment; monitor usage in the console; stay inside the free tier; if usage ever approaches a cap, throttle heartbeats before paying anything.

## 5. What execution needs from the owner (the account question)

I cannot create a Tencent Cloud / EdgeOne account on my own, and I will not invent the details one needs. Account creation requires: a **full email address** (I only hold a masked one), a **phone number for SMS verification** (I do not hold one), and a **password** (never in chat — Secure Vault only). I also cannot receive the SMS code.

The owner already has an EdgeOne app website, which means an account almost certainly already exists. So the real execution step is:

- **Option A (recommended):** use the existing account. I start a browser session to the EdgeOne console; the owner signs in (as usual — I prepare and drive, the owner signs in, verifies, and publishes); I create the new `vyra-hive` project and deploy the functions.
- **Option B (separate new account):** the owner supplies the full email + phone + a password via Secure Vault, and handles the SMS verification code when it arrives. Only if a separate account is genuinely wanted.

**Nothing is created until the owner picks A or B.** The research, the plan, and this document are the completed part; the account/project step is one owner decision away.

## 6. Owner direction 2026-11-27 ~15:23 EST (from screenshots of pages.edgeone.ai)

- **Profile/analytics fields are optional, not required for operation.** The contact info / industry fields Tencent asks for are for their analytics only. Do NOT chase phone verification or contact-info completion unless a specific service actually requires it. (Account created 2026-11-27 15:12:40 EST, ID on file in the project records, APPID on file in the project records; phone verification was quit by the owner and contact info did not save — both now deprioritized per this direction.)
- **Project type: Web Apps** ("Integrated full-stack application hosting") — the closest fit for the coordination layer (static hosting + Edge Functions + Cloud Functions + KV + Blob).
- **Deploy routes confirmed available:** Importing a Git Repository, Starting From a Template, EdgeOne CLI. The scaffold will be deployed via Git import or the CLI once written; create the project empty for now (no repo to import yet).
- **AI Agent / built-in AI models are OUT of scope — with one narrow exception.** The "AI Agent" solution ("out-of-the-box Agent dev platform") and the 500,000 free AI tokens are Tencent-hosted AI — HIVE AI stays local-only by design. EdgeOne is coordination only: directory, report intake, signed metadata. EXCEPTION (owner 2026-11-27 ~15:27 EST): Vyra may communicate with ALL of EdgeOne's AI models ONLY if an integration issue occurs or implementation is having issues — troubleshooting/diagnostics only, never for normal HIVE operation, user-facing AI, or compute.
- **Other confirmed features (not needed now, noted for later):** Vibe Coding infrastructure, Multi-Tenant Platforms, Agents Quick Start, Makers Skills, Guides / News / Topic Scenarios / Changelog, GitHub + Discord support.
- **PROJECT CREATED 2026-11-27 ~15:41 EST:** vyra-hive (ID makers-9iieppfqfosj, workspace makers-workspace Free plan, dashboard https://console.tencentcloud.com/edgeone/makers/zone-3xxxumoc23wb/makers-9iieppfqfosj/index). Route: minimal template, per owner choice — Paradigm Shift by HTML5 UP (html5up-paradigm-shift), the most minimal plain static HTML option in the 124-template gallery (only assets/, images/, config.js, index.html; no framework or build step). Code source: new private GitHub repo danteleach/vyra-hive (main, initial commit d17c6e0 "feat: init"). First deployment dppoyjusjmsq, Production, Success, 12s; live at https://vyra-hive.edgeone.dev (HTTP 200 verified). 0 Edge Functions / 0 Cloud Functions / 0 Agents — scaffold (vyra-directory Edge Function + KV, vyra-intake Cloud Function + Blob, signed metadata hosting) comes in the implementation fractions. NOTE: creating the project required installing the EdgeOne Makers GitHub App (installation 186619911) on danteleach with read/write access to administration, code and pull requests for ALL repositories — owner can limit/revoke in GitHub Settings > Applications.
