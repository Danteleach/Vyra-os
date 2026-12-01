# HIVE 2.0 — S6 Privacy Gateway (design)

**Status:** DESIGN ONLY — 2026-11-30. Implementation NOT STARTED. Cross-user
compute stays forbidden until the gateway's acceptance tests pass (directive
Phase 5 gate, build list S6).
**Sources:** HIVE 2.0 directive Phase 5; HIVE 2.0 addendum (three boundaries);
partial deep dive correction #10; S10 offline/failure spec; P2 eligibility
checker; Sentinel E911 harness precedent.

## 1. What it is

The privacy gateway is the single choke point between the **Personal HIVE**
(the owner's private intelligence, on their own devices) and anything outside
it — the **Vyra Collective** (other owners' devices) and **Vyra Sentinel
Core** (global security intelligence). Nothing leaves a device except through
the gateway, and the gateway's default answer is **no**.

## 2. What it is not

- **Not a guarantee.** Correction #10 from the partial deep dive: a gateway
  cannot prove that no personal data ever leaks. It is best-effort. The real
  control is **default-local + allow-list**: data stays on the device unless
  the owner explicitly allowed that exact class of data to go to that exact
  destination.
- **Not encryption alone.** TLS/mTLS protects data in transit; it says
  nothing about what the data contains or who may read it at the other end.
  The gateway classifies content, it does not merely wrap it.
- **Not a substitute for the signed update pipeline (S8)** or for the
  eligibility checker (P2). Those are separate controls that the gateway
  consults, not replaces.

## 3. The three boundaries (identifiers from day one)

| Boundary | Identifier | What lives inside |
|---|---|---|
| Personal HIVE | `vyra-hive-personal` | Owner's memory, health, Sentinel (personal guardian), Link, Home, local model |
| Vyra Collective | `vyra-hive-collective` | Task packages, directory lookups, donated compute |
| Sentinel Core | `vyra-sentinel-core` | Sanitized issue reports, signed updates, threat intel |

The personal health guardian is `vyra-sentinel`; the global service is
`vyra-sentinel-core`. The two names must never be confused in code, UI, or
logs.

## 4. Data classes — what may cross, what never crosses

**Never crosses the gateway, under any setting:**
- Personal memory and owner-only learning data (S11).
- Health data, Sentinel alerts, and anything from Vyra Link / Health App.
- Credentials, keys, tokens, and anything the secret scanner flags.
- Precise location. (Precedent: the Sentinel E911 harness — precise location
  is requested only at install, only to derive the closest physical address
  for the E911 / Wi-Fi calling address, never stored as coordinates, never
  tracked.)
- Names, emails, phone numbers, addresses, coordinates, device IPs. (The
  directory scaffold already rejects these with a 400 and never stores them.)

**May cross, only with explicit per-class, per-destination opt-in:**
- A Collective task package: the task description, its inputs, and the
  resource budget — after sanitization (see §6).
- A sanitized issue report to Sentinel Core: kind (crash / security / update /
  performance), a summary of at most 500 characters, and a sanitized stack or
  log excerpt — after the secret scan passes (see §6).
- Aggregate, non-identifying telemetry the owner explicitly enables (none is
  enabled by default; the list of classes is fixed in the settings UI, not
  open-ended).

**Default for everything else:** stays local. An unknown data class is
treated as prohibited until the owner classifies it.

## 5. The allow-list

- One entry per (data class, destination) pair. No wildcard entries. No
  "allow all" toggle.
- Every entry is created by an explicit owner action in the settings UI
  (the KCM/QML settings from the addendum audit — not built yet). There is no
  silent opt-in, no pre-ticked box, no opt-in buried in an update.
- The master switch (directive: master OFF = no donating AND no consuming)
  disables the whole gateway at once. Individual entries cannot override the
  master switch.
- The allow-list is stored on-device, in the Personal HIVE, and is itself
  never sent anywhere.

## 6. How a crossing is checked (enforcement points)

1. **On-device egress check (the gateway itself).** Before any outbound
   send, the HIVE runtime classifies the payload against §4, checks the
   allow-list for the (class, destination) pair, and checks eligibility
   (P2 — power, network, opt-in, health, headroom). Any check failing means
   the send does not happen. The check runs in the runtime, not in the
   calling app, so an app cannot bypass it by calling the network directly
   for HIVE traffic.
2. **Task-package isolation.** A Collective task is packaged as a sealed
   unit: task description + sanitized inputs + budget. It carries no personal
   context, no memory, no file paths, no device identity beyond the ephemeral
   task ID. Temporary data created while running a task is deleted when the
   task ends (success, failure, or withdrawal). A task that arrives with
   prohibited content is rejected at the boundary and logged, never executed.
3. **Server-side validation (defense in depth).** The directory already
   rejects personal identifiers with a 400 and stores only device_id +
   capabilities + load. The intake already rejects credential field names as
   well as credential-shaped values. The gateway does not rely on this — it is
   a second net for the case where a client is compromised or buggy.

## 7. Failure modes (from the S10 spec)

- **Gateway down or unreachable:** local-only mode. Nothing is queued for
  later silent sending; a task that needed the Collective is returned to the
  requester or held for an explicit user decision (S10, open decision — the
  owner decides the default when P3 is built).
- **A send is denied:** the denial is written to the audit log and, for a
  user-initiated action, shown to the user. It is never retried silently.
- **A task arrives with prohibited content:** rejected at the boundary,
  logged, never executed.
- **The allow-list is missing or corrupt:** treated as empty (deny all).
  The owner is told, and the gateway does not guess.

## 8. Audit log

- Every crossing attempt is logged on-device: time, data class, destination,
  allow-list decision (allowed / denied / master-off), and the reason.
- The log is readable by the owner in the settings UI and exportable. It is
  never sent anywhere. Retention is an open decision (see §10); the default
  proposal is 90 days, then automatic deletion.
- The log records decisions, not payloads. Payload contents are never written
  to the log.

## 9. What stays local always (restated for the implementer)

Health, Sentinel (personal guardian), Vyra Link, Home, personal memory,
credentials, precise location, and the allow-list itself. Personal apps stay
inside the Personal HIVE (directive). If a future feature needs one of these
to cross, that is a new design decision and a new owner approval — not a
gateway configuration change.

## 10. Implementation order

1. Data-class registry + allow-list store (on-device, Personal HIVE).
2. On-device egress check in the HIVE runtime, wired to the P2 eligibility
   checker.
3. Task-package sanitizer + isolation (temp-data deletion on task end).
4. Audit log + settings UI (allow-list management, log view, export).
5. Acceptance tests: prohibited content rejected (including credential field
   names, personal identifiers, location), allow-list enforced per pair,
   master-off blocks everything, gateway-down fails to local-only, temp data
   deleted after a task. **Cross-user compute stays forbidden until these
   tests pass.**

## 11. Open decisions (owner)

- Audit-log retention (proposal: 90 days, then auto-delete).
- Allow-list UX wording and placement in the settings UI.
- Default for a task that cannot reach the Collective (auto-retry vs
  user action) — shared with S10, decided when P3 is built.
- Whether aggregate telemetry classes are offered at all, or the gateway
  ships with task packages + issue reports only.
