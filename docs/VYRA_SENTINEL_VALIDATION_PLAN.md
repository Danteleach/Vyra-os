# VYRA SENTINEL — Validation Plan

**Status:** PLAN + PART 4 HARNESS COMPLETE. Parts 1–3 are documented and ready; they are blocked on hardware / data (see below). No live emergency call has been placed, and none will be placed in any validation step.
**Date:** 2026-11-27
**Research basis:** `VYRA_SENTINEL_RESEARCH.md` (§5 predictive thresholds, §6 escalation flow, §7 E911 location rule + location privacy policy, §8 FOSS build list).
**Owner approval (2026-11-27 00:18 EST):** escalation flow (§6) and contact-path priority — GSM modem primary, phone relay secondary, VoIP E911 as a paid optional fallback.

---

## SAFETY RULES — read first, they govern every part

These rules are absolute. They apply to every person running any step of this plan, on any machine, at any time.

1. **NEVER place a live 911 / 112 / 999 / 000 call.** No validation step dials a real emergency number. Ever.
2. **NEVER use a real emergency number in a test.** Every test uses a **test number the owner controls** (their own mobile, a second phone, or a test line) — never 911, 112, 999, or 000.
3. **NEVER use the owner's real address or any private address in a test.** The harness test uses well-known public landmarks only (Empire State Building, Apple Park). The owner's real address is entered only by the owner, on their own system, when they choose to.
4. **NEVER store coordinates.** The E911 address store holds only: street address, unit, date set/confirmed, and which service it is registered with. A coordinate is used once, in memory, to derive the address, and is then gone. There is no code path in the harness that writes a coordinate to disk.
5. **A test that would place a real emergency call is not a test — it is an incident.** If any step is about to dial an emergency number, stop immediately and report it.
6. **The phone-relay test uses the phone's SOS test flow / a test number, never a live 911 call.** If the phone offers no test mode, the relay is validated by confirming the trigger reaches the phone and the phone *would* dial — with the dial step disabled or pointed at the owner's test number.
7. **False-alarm responsibility:** an automated call to emergency services that turns out to be a false alarm can waste dispatcher time and, in some jurisdictions, attract a charge or penalty for repeated false alarms. That is why every validation step uses a test number the owner controls.

---

## Prerequisites and blockers — the whole plan at a glance

| Part | What it proves | Prerequisites | Status |
|---|---|---|---|
| **Part 1 — GSM modem SMS test** | Sentinel can reach a person (SMS + voice) via a local GSM modem | USB GSM modem (SIM800/SIM7600) + SIM with an active plan; gammu installed; a Vyra live system; a test number the owner controls | **BLOCKED — owner hardware.** This VM has no USB GSM modem, no serial/modem devices (`/dev/ttyUSB*`, `/dev/ttyACM*` absent), and gammu is not installed. Procedure is written and READY TO RUN when the hardware arrives. |
| **Part 2 — Phone-relay Emergency SOS test** | Sentinel can trigger the linked phone's native Emergency SOS (the free path to emergency services) | A linked Android phone (iOS cannot silently place a call — see §2.3); the phone present, charged, in coverage; a companion trigger path on the phone (not built yet); a test number | **BLOCKED — owner phone + companion path not built.** Procedure is written; the trigger path itself is a build step, not a test step. |
| **Part 3 — Predictive-threshold check** | The published thresholds fire correctly against the owner's own baseline | Vyra Link collecting baseline data (14–30 days per metric); the owner's own baseline data; a threshold-check script (to be written once data exists) | **BLOCKED — Vyra Link not built.** No baseline data exists yet. Thresholds and the check procedure are written below. |
| **Part 4 — E911 address flow** | The install-time location → confirmed address → Stage 2/3 messages chain works end-to-end, with the privacy boundary intact | Nothing (software only) | **COMPLETE — harness built and tested 2026-11-27.** See §4 and the test log (§5). |

---

## Part 1 — GSM modem SMS test

**Goal:** prove Sentinel can reach a named person — SMS and voice — from a Vyra live system through a local GSM modem, using only free/open-source software and the user's own SIM.

**Prerequisites (all must be true before starting):**
- A USB GSM modem (SIM800 / SIM7600 or equivalent) with a SIM that has an active mobile plan (SMS + voice).
- A Vyra live system (the run-24 or later live ISO booted on real hardware or in a VM with USB passthrough for the modem).
- `gammu` installed on the live system.
- A **test number the owner controls** (their own mobile, or a second phone). This is the number every test message/call goes to. **Never a real emergency number.**

**Procedure — READY TO RUN when the hardware arrives:**

### Step 1.1 — Install gammu
```bash
sudo dnf install -y gammu
gammu --version
```
**Pass:** `gammu --version` prints a version (any 1.x). **Fail:** the package is not available (check the Fedora repos / network).

### Step 1.2 — Detect the modem
```bash
lsusb
dmesg | tail -30
ls -l /dev/ttyUSB*
```
**Pass:** `lsusb` shows the modem (e.g. a SIMCom / Quectel device); `dmesg` shows it attaching as a USB serial device; a `/dev/ttyUSB*` node exists (typically `/dev/ttyUSB0` or `/dev/ttyUSB2` for the AT-command port). **Fail:** no modem appears — check the USB cable, the port, and USB passthrough (if in a VM).

### Step 1.3 — Configure gammu
Create `~/.gammurc` (or `/etc/gammurc` for a system-wide setup):
```ini
[gammu]
port = /dev/ttyUSB2
connection = at115200
```
(Use the AT-command port from Step 1.2 — on many SIM800/SIM7600 modems the AT port is the second or third `ttyUSB` node, not the first. If `gammu identify` fails, try each `ttyUSB` node in turn.)
```bash
gammu identify
```
**Pass:** `gammu identify` returns the modem manufacturer, model, and IMEI. **Fail:** "Error opening device" or a timeout — wrong port, wrong baud, or the modem is in use by another process (ModemManager may claim it; stop it with `sudo systemctl stop ModemManager` if it interferes).

### Step 1.4 — Check signal and SIM
```bash
gammu networkinfo
gammu getsecuritystatus
```
**Pass:** the modem reports a network (operator name) and a signal level, and the SIM status is "nothing to enter" (no PIN required) or the PIN was entered. **Fail:** "No network" — no coverage, no SIM, or a SIM with no plan.

### Step 1.5 — Send a test SMS to the owner's test number
```bash
echo "Vyra Sentinel test SMS — please ignore. This is a test of the emergency-contact channel." | gammu sendsms TEXT <OWNER-TEST-NUMBER>
```
**Pass:** gammu reports the SMS as sent, **and** the test phone receives it. **Fail:** gammu reports an error, or the phone does not receive the SMS within 2 minutes.

### Step 1.6 — Send the Stage 2 SMS text (exact format)
Using the exact Stage 2 wording from the research (§6.2), with the owner's name, a test trigger, and the test address:
```bash
echo "Test User — Vyra Sentinel alert. Test User may need help. Resting heart rate above baseline for three mornings (TEST). Last known location: [test address] (registered address, confirmed YYYY-MM-DD). Reply 1 if you are on your way, 2 to cancel, or call Test User now." | gammu sendsms TEXT <OWNER-TEST-NUMBER>
```
**Pass:** the test phone receives the full message, readable, with the address and confirmation date intact. **Fail:** the message is truncated (SMS length limits — a long Stage 2 message may need to be sent as a concatenated SMS; gammu handles this, but verify the whole text arrives), or the address/date is missing.

### Step 1.7 — Place a test voice call (spoken message)
Using gammu to dial the test number, with the Stage 3 spoken message played by local TTS (Piper). This step needs a voice path (the modem's audio) and is the least certain part of the modem procedure — it is marked as such.
```bash
# Dial the test number (voice call). The spoken message is played
# through the modem's audio interface once the call connects.
gammu dialvoice <OWNER-TEST-NUMBER>
```
**Pass:** the test phone rings, the call connects, and the spoken message ("This is an automated medical alert from Vyra Sentinel…") is audible. **Fail:** the call does not connect, or there is no audio path. If the audio path cannot be made to work on the first attempt, record it as a **known gap** and do not mark the voice step passed — the SMS path (Steps 1.5–1.6) is the primary contact channel, and voice is secondary.

### Step 1.8 — Log the result
Record in the test log: modem model, SIM operator, signal level, the time each SMS was sent and received, whether the voice call connected, and any errors. The log is local only.

**What "Part 1 passed" means:** Steps 1.1–1.6 all pass. Step 1.7 passing is a bonus; if it fails, Part 1 is "passed with a voice gap" and the gap is recorded, not hidden.

---

## Part 2 — Phone-relay Emergency SOS test

**Goal:** prove Sentinel can trigger the linked phone's native Emergency SOS — the only genuinely free path to emergency services — using a test number, never a live 911 call.

**Prerequisites:**
- A linked smartphone, present, charged, and in cellular coverage, with Emergency SOS configured.
- A companion trigger path on the phone (see §2.2 — this is a build step, not yet built).
- A **test number the owner controls**. **Never a live 911 call.**

### 2.1 What the relay is

Sentinel (on the desktop) detects a Tier 3 trigger and, instead of dialling itself, sends a local trigger to the linked phone (local network / Bluetooth). The phone then uses **its own** native Emergency SOS — Apple Emergency SOS / Pixel Personal Safety — which places a real cellular 911/112 call with location (AML/ELS) and notifies contacts. The phone's certified emergency-calling stack does the calling; Sentinel only triggers it.

### 2.2 The companion trigger path (build step — NOT STARTED)

The trigger path on the phone does not exist yet and must be built before this part can run:

- **Android:** an app or background service that receives Sentinel's trigger (local network / Bluetooth) and then fires the native emergency flow. On Android, an app can place a call via the native dialer intent; a fully silent background emergency call is restricted, so the design must confirm what Android actually permits and whether a user confirmation is required at the phone end. This is an open implementation question — do not assume a silent trigger works until it is tested.
- **iOS:** a third-party app **cannot** place a call silently in the background. The phone-relay path on iOS requires the user to confirm on the phone. That is a hard platform limit, not a Sentinel bug — record it as such.

**The build step is:** write the companion trigger (Android first), document exactly what it can and cannot do silently, and only then run the test below.

### 2.3 Procedure (to run once the companion path exists)

1. Configure the phone's Emergency SOS to use the **owner's test number** as the emergency number for this test (or use the phone's built-in SOS test flow, if it offers one). Confirm in writing that the test number is set — do not proceed if the phone would dial 911.
2. On the Vyra live system, trigger a simulated Tier 3 event (a test trigger, not a real health event).
3. Confirm Sentinel sends the trigger to the phone (log the trigger on both ends).
4. Confirm the phone receives the trigger and starts its Emergency SOS flow **toward the test number**.
5. Confirm the test number receives the call (or the SOS notification), with the location attached.
6. Cancel the SOS on the phone (the user-confirmation / cancel path) and confirm the cancellation is logged.

**Pass:** the trigger reaches the phone, the phone starts its SOS flow toward the test number, and the test number is contacted. **Fail:** the trigger does not reach the phone, the phone does not start SOS, or the call goes to a real emergency number (if that happens, stop immediately and report it as an incident, not a test failure).

### 2.4 Honest limits (from the research)

- The relay depends on the phone being present, charged, and in coverage. If the phone is absent, the relay cannot work — the GSM modem (Part 1) is the fallback.
- On iOS, the user must confirm on the phone. Sentinel cannot silently trigger an iOS emergency call.
- AML/ELS location sharing is built into Android/iOS and fires when the OS dials an emergency number. It is not an open API a Linux desktop can invoke — the phone's own OS triggers it.

---

## Part 3 — Predictive-threshold check

**Goal:** confirm the published predictive-alert thresholds fire correctly against the owner's own baseline data — that a real sustained deviation triggers a Tier 1/2 alert, and that noise does not.

**Prerequisites (BLOCKED — none of these exist yet):**
- Vyra Link collecting baseline data from the owner's devices (heart rate, HRV, SpO2, sleep, activity). **Vyra Link is not built yet.**
- At least **14 days** of baseline data per metric (the literature's practical minimum), ideally **30 days** for a stable baseline.
- A threshold-check script that computes the owner's rolling baseline (mean + standard deviation per metric) and evaluates new readings against it. **Not written yet** — it is written once baseline data exists, because it needs the real data format.

### 3.1 The thresholds to confirm (from research §5)

| Metric | Baseline | Alert rule | Tier |
|---|---|---|---|
| Resting heart rate | Rolling 14–30 day mean + SD | **>2 SD above the person's own average, sustained for ≥3 mornings in 5 days** → alert. Practical trigger: a rise of **10+ bpm sustained over 2 mornings**. A single morning's rise is NOT an alert. | Tier 1 (notice) |
| HRV (RMSSD) | Rolling 30-day baseline | **30%+ below baseline, combined with a resting-HR rise** → alert. **HRV drop alone → no alert** (too noisy — falls with poor sleep, alcohol, overtraining, stress). | Tier 1 (notice) |
| Combined triad | Resting HR up + HRV down + respiratory rate up | All three moving together → strong evidence, alert. This is the pattern that flags infection days before symptoms (Mishra et al. 2020). | Tier 1 (notice) |
| SpO2 | Resting, sustained | **Below 92% sustained for several minutes while at rest** → check-in. **Below 90% sustained** → Tier 2 with a shorter window; if combined with no response, Tier 3. A single low reading during movement is NOT an alert (motion degrades wrist/finger oximetry). | Tier 2 (check-in) |
| Sleep | Person's own baseline | **Under 4 hours when the baseline is 7+ hours** → Tier 1 signal. Sleep *hours* are reliable; sleep *stages* are not accurately measured by consumer devices and must not be used as an alert input. | Tier 1 (notice) |
| Activity | Person's own daily normal | **Steps below 20% of normal daily activity** → safety signal. Combined with elevated resting HR + HRV drop → Tier 2. | Tier 2 (combined) |
| Fall / impact | — | **Impact + stillness** (not impact alone). Stillness after impact is the discriminator. No fall detector exists yet — experimental, unproven. | Tier 3 (when a detector exists) |

### 3.2 Procedure (to run once baseline data exists)

1. Compute the owner's rolling baseline (mean + SD) for each metric from the collected data.
2. Feed the threshold-check script a set of **known cases**: (a) a real sustained deviation from the owner's own history (if one exists), (b) a synthetic sustained deviation (resting HR +12 bpm for 3 mornings), (c) a single noisy reading (one morning +12 bpm, then back to normal), (d) an HRV drop alone with no HR rise.
3. Confirm: (a) and (b) trigger the expected tier; (c) and (d) do **not** trigger.
4. Confirm the low positive predictive value is respected in the output: every predictive alert is phrased as "something has changed — consider checking in with a clinician", never as a diagnosis.
5. Confirm the "no data" rule: a gap in data (device charging, unworn) produces **no alert**, only a "no data" note.

**Pass:** the sustained cases trigger, the noise cases do not, the wording is non-diagnostic, and gaps produce no alert. **Fail:** any noise case triggers, any sustained case does not, or any alert is phrased as a diagnosis.

### 3.3 Honest limits (from the research)

- The predictive alerts predict **illness onset** (infection), not a cardiac event, a stroke, or a fall. They justify a notice and a check-in, never an automatic 911 call on their own.
- The positive predictive value is low (4–9% in the JMIR 2024 study) — most single-signal alerts do not correspond to a confirmed infection. That is why predictive alerts are Tier 1/2 only.
- Consumer sensors cannot distinguish one pathogen from another, or an infection from overtraining, stress, alcohol, or poor sleep.
- The mortality associations (resting HR and death) are population-level risk markers, not individual predictions.

---

## Part 4 — E911 address flow (COMPLETE — harness tested 2026-11-27)

**Goal:** validate the install-time precise-location → confirmed address → Stage 2/3 messages chain end-to-end in software, with the privacy boundary intact. No live call, no real address, no coordinates stored.

**Harness:** `scripts/sentinel-e911-test.py` (Python standard library only — no third-party packages). It sends no messages and places no calls; it prints the text that *would* be sent.

### 4.1 The flow the harness demonstrates

```
Step A — Obtain an address
  (1) Typed address — the PRIMARY path. No coordinate ever leaves
      the device. This is the most reliable path.
  (2) Coordinate → reverse geocode (Nominatim public API, ONE lookup,
      only with the user's explicit --consent-online-lookup flag).
      The coordinate is used once, in memory, and is then gone.
        │
        ▼
Step B — Confirm / edit
  The derived address is shown to the user, who must confirm or
  correct it before it becomes the E911 address. The user adds the
  unit detail (apartment / floor / suite / room) by hand — no
  geocoder can know it, and the dispatchable-location rules require it.
        │
        ▼
Step C — Store
  e911-address.json holds ONLY: street_address, unit, date_set,
  date_confirmed, registered_with. No coordinates. Ever.
        │
        ▼
Step D — Messages
  Stage 2 SMS: "... Last known location: [address] (registered
  address, confirmed YYYY-MM-DD). Reply 1 if you are on your way,
  2 to cancel, or call [Name] now."
  Stage 3 spoken: "This is an automated medical alert from Vyra
  Sentinel. [Name] may need emergency help. [What was detected.]
  Address: [address] (registered address, confirmed YYYY-MM-DD).
  Callback number: [number]." (Repeated three times on the call.)
        │
        ▼
Step E — No address on file
  If no E911 address was ever set, both messages say explicitly
  "no registered address on file" and never invent one.
        │
        ▼
Step F — Change and clear
  Change: updates the address and the confirmation date (and, in the
  real system, pushes the change to the registered provider at the
  same time — changing it only locally would leave the PSAP with the
  old address).
  Clear: removes the address and prints the plain-language warning
  that emergency services will then have no address on file.
  Decline: declining the install-time precise-location permission
  never blocks installation.
```

### 4.2 Harness commands

```bash
# Typed address (primary path)
python3 scripts/sentinel-e911-test.py set --address "350 5th Ave, New York, NY 10118, United States" [--unit "Apt 4B"] [--service "voip-provider"]

# Coordinate path (requires explicit consent for the one online lookup)
python3 scripts/sentinel-e911-test.py set --lat 40.7484 --lon -73.9857 --consent-online-lookup [--unit "Apt 4B"] [--service "voip-provider"] [--confirm]

# Show the stored address
python3 scripts/sentinel-e911-test.py show

# Print the Stage 2 SMS and Stage 3 spoken message
python3 scripts/sentinel-e911-test.py messages [--name "Test User"] [--detected "..."] [--callback "555-0100"]

# Change the stored address (new confirmation date)
python3 scripts/sentinel-e911-test.py change --address "..." [--unit "..."]

# Clear the stored address (prints the warning)
python3 scripts/sentinel-e911-test.py clear

# Simulate declining the install-time precise-location permission
python3 scripts/sentinel-e911-test.py decline
```

### 4.3 Pass / fail criteria for Part 4

| Check | Pass criterion |
|---|---|
| Reverse geocode | A well-known public landmark coordinate returns a plausible street address (the correct building's address). |
| Store contents | `e911-address.json` contains ONLY street_address, unit, date_set, date_confirmed, registered_with. A grep for lat / lon / coordinate / the numeric coordinate finds nothing. |
| Stage 2 message | Includes the address AND its confirmation date. |
| Stage 3 message | Includes the address AND its confirmation date. |
| No-address case | Both messages say "no registered address on file" explicitly, and never invent an address. |
| Change | The new address + unit appear in both messages, with a new confirmation date. |
| Clear | The store is removed, the warning is printed, and the messages revert to the no-address case. |
| Consent gate | A coordinate lookup WITHOUT `--consent-online-lookup` is refused with an explanation (exit code 1). |
| Decline | Declining the install-time permission prints that installation continues and no address is stored. |
| Typed path | A typed address is stored with no coordinate involved at any point. |

### 4.4 What Part 4 does NOT prove

- It does not prove the installer UI (the permission prompt, the address confirmation screen) — that UI does not exist yet.
- It does not prove the provider registration (pushing the address to a VoIP provider / carrier) — no provider is involved in this test.
- It does not prove the re-confirmation triggers (new Wi-Fi network, new IP city, timezone change, annual prompt) — those are OS behaviours, not harness behaviours.
- It does not prove a self-hosted Nominatim instance (its size against the ISO budget is unverified — research §7.8).

---

## 5. Test log

### 2026-11-27 — Part 4 harness run (this VM, Python 3.12.3)

Test coordinate: **40.7484, -73.9857** — the Empire State Building, a well-known public landmark. No private or owner address was used. Test number for the message text: `555-0100` (a fictional test number, never dialled — the harness sends nothing).

| Step | Command / action | Result |
|---|---|---|
| 1 | `clear` (clean slate) | PASS — warning printed, no address on file. |
| 2 | `messages` with no address | PASS — both Stage 2 and Stage 3 say "no registered address on file". |
| 3 | `decline` | PASS — "Installation continues — declining never blocks installation"; no address stored. |
| 4 | `set --lat 40.7484 --lon -73.9857 --consent-online-lookup --service test-voip-provider --confirm` | PASS — Nominatim returned **"350 5th Avenue, New York, New York, 10118, United States"** (the Empire State Building's actual address). Stored with date_set = date_confirmed = 2026-11-27, registered_with = test-voip-provider. |
| 5 | `show` + `cat e911-address.json` + grep for coordinates | PASS — JSON holds only street_address, unit, date_set, date_confirmed, registered_with. Grep for `lat`, `lon`, `40.7484`, `-73.9857`, `coord` found **nothing**. |
| 6 | `messages` with address on file | PASS — Stage 2 SMS and Stage 3 spoken message both include the address **and** "(registered address, confirmed 2026-11-27)". |
| 7 | `change --address "350 5th Avenue, New York, NY 10118, United States" --unit "Test Unit 1A"` | PASS — address updated, unit added, new confirmation date. Note printed that the real system must also push the change to the provider. |
| 8 | `messages` after change | PASS — both messages show the new address **with** "Test Unit 1A" and the confirmation date. |
| 9 | Coordinate WITHOUT `--consent-online-lookup` | PASS — refused with an explanation, exit code 1. No lookup was performed. |
| 10 | `set --address "1 Apple Park Way, Cupertino, CA 95014, United States" --unit "Test Suite 200" --service test-voip-provider --confirm` | PASS — typed-address (primary) path works; no coordinate involved. |
| 11 | `clear` + `messages` | PASS — warning printed, store removed, both messages revert to "no registered address on file". Final state: `e911-address.json` does not exist (clean state, as intended). |

**Part 4 verdict: ALL 11 CHECKS PASS.** The E911 address flow works end-to-end in software: reverse geocode returns a correct address, the store holds no coordinates, the Stage 2/3 messages carry the address with its confirmation date, the no-address case is explicit, change and clear behave correctly, the consent gate refuses an unconsented lookup, and declining never blocks installation.

**Hardware reality confirmed during this run (2026-11-27):** this VM has no USB GSM modem, no serial/modem devices (`/dev/ttyUSB*`, `/dev/ttyACM*`, `/dev/ttyS*` all absent), `lsusb` is not installed, and gammu is not installed. Network access to Nominatim works (HTTP 200). Python 3.12.3 is available.

---

## 6. What is still blocked, and what unblocks it

| Blocker | Unblocked by | Owner action needed |
|---|---|---|
| Part 1 (GSM modem SMS) | A USB GSM modem + SIM | Provide (or buy) a SIM800/SIM7600 USB modem + a SIM with an active plan, and a test number the owner controls. |
| Part 2 (phone relay) | The companion trigger path on the phone + a linked phone | Approve building the Android companion trigger first; provide a linked Android phone for the test. |
| Part 3 (predictive thresholds) | Vyra Link collecting baseline data | Vyra Link must be built and must collect 14–30 days of the owner's baseline data first. |
| Part 4 follow-ups (installer UI, provider registration, re-confirmation triggers, self-hosted Nominatim sizing) | The installer + Settings work and a provider decision | Owner decisions: which VoIP E911 provider (if any), and whether to size a self-hosted Nominatim instance. |

## 7. Status

| Item | Status |
|---|---|
| This validation plan | COMPLETE |
| Part 1 — GSM modem SMS test | READY TO RUN (blocked on owner hardware) |
| Part 2 — Phone-relay Emergency SOS test | PROCEDURE WRITTEN (blocked on the companion trigger build + owner phone) |
| Part 3 — Predictive-threshold check | PROCEDURE WRITTEN (blocked on Vyra Link baseline data) |
| Part 4 — E911 address flow harness | COMPLETE — all 11 checks pass (2026-11-27) |
| E911 address harness | `scripts/sentinel-e911-test.py` (stdlib only, no pushes) |
| Vyra Sentinel service itself | NOT STARTED |
| Any live emergency call placed | NONE — and none will be placed in validation |
