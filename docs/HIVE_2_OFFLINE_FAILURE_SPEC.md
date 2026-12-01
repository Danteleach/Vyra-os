# HIVE 2.0 — Offline / failure behavior spec (S10)

Status: SPEC DONE 2026-11-30. Implementation + live tests still NOT STARTED.
Nothing here is verified on a booted image; the test cases at the end (F1–F10)
are the verification contract for a live run.

## Principles (from the directive)

1. **Offline-first.** Local AI never depends on the cloud or the Collective.
   Losing the network, the directory, or every peer must never break the
   Personal HIVE.
2. **The main user always wins.** Under load, heat, low power, or low storage,
   the device's own work takes priority; donation stops first.
3. **Fail safe, never fail silent.** A failure is reported plainly, in the
   dashboard and (for user-facing work) in the UI. A partial result is
   labelled partial; a fallback answer is labelled a fallback. Never present
   a degraded result as the real thing.
4. **No silent data loss.** A task that cannot complete is handed back to its
   requester with a reason, not dropped. Foreign task packages and temp data
   are purged on withdrawal.

## Modes

- **Local-only** — Collective off, no network, or no peers. Personal HIVE
  fully functional; Collective features shown as unavailable with a plain
  reason (not hidden, not erroring).
- **Collective-active** — eligible (see `scripts/vyra-hive-eligibility.py`),
  registered, heartbeating.
- **Degraded** — some peers unreachable, directory slow, or a model missing.
  The device keeps working with what it has and says so.
- **Withdrawn** — the device has left the Collective cleanly (see below).

## Failure matrix

| # | Condition | Expected behavior | User-visible state |
|---|---|---|---|
| F1 | No network at all | Personal HIVE fully functional. Collective features disabled with a plain reason. Tasks queue locally; nothing is lost silently. | Dashboard: "Local only — no network" |
| F2 | Directory unreachable (EdgeOne down) | Retry with backoff (60 s, then 5 min, then 15 min). Try LAN-only discovery meanwhile. No error spam. | Dashboard: "Directory unreachable — retrying, local only" |
| F3 | Coordinator failure (the node coordinating a task dies) | The task is re-queued once or returned to the requester. Partial results are discarded or labelled partial — never presented as complete. | Requester sees "task returned: coordinator lost" |
| F4 | Node loss mid-task (heartbeat expires) | Directory drops the node after its TTL. Its in-flight task is re-assigned once; if it fails a second time it goes back to the requester with a reason. | Requester sees "task returned: node lost" |
| F5 | Model missing (tier model not downloaded) | Fall back to the next smaller INSTALLED tier. If no model is installed, AI features say so plainly and refuse — never fake an answer. Never auto-download over a metered link. | "Model unavailable — running without AI" or "using smaller model" |
| F6 | Disk full / low storage | Stop accepting new tasks, finish the current one, then withdraw. The 15% free-space rule (RAM Expansion §12) is never violated by HIVE. | "Withdrawn — low storage" |
| F7 | Power drops below threshold mid-task | Finish the current task only if it can complete within the remaining budget; otherwise withdraw cleanly and hand the task back. Never START a new task below the threshold. | "Withdrawn — low power" |
| F8 | Revocation (device removed / key revoked) | Stop donating immediately. Purge queued foreign tasks. Keep the owner's own data. The directory drops the record. | "Removed from Collective" |
| F9 | Thermal limit | Donation throttles to zero. Local AI continues, dropping to a smaller tier if needed. The main user always wins. | "Donation paused — cooling down" |
| F10 | Update / rollback failure | bootc rollback to the previous working image. HIVE state is per-device and survives the rollback. | Normal boot, previous version |

## Safe withdrawal protocol

1. Stop accepting new tasks (deregister from the directory first, so no new
   work is routed here).
2. Finish the current task if it can complete quickly, otherwise hand it back
   to its requester with a reason.
3. Purge foreign task packages and temp data (privacy gateway rule).
4. Confirm local-only mode in the dashboard.

## What this spec does NOT decide

- The exact backoff schedule beyond F2's first three steps (tune after live
  measurement).
- Whether a returned task is retried by the requester automatically or only
  on user action (needs an owner call when the scheduler, P3, is built).
- Key revocation mechanics (part of the signed pipeline, S8/D2) — F8 assumes
  a revocation signal exists and defines what the device does when it gets one.
