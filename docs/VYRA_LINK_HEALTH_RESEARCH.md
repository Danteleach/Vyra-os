# VYRA LINK + Vyra Health App — Research Report

**Status:** RESEARCH ONLY — no code written, no device tested, no health app built.
**Date:** 2026-11-26
**Owner direction (2026-11-26 23:57 EST):** Vyra Link is the underlying service behind IoT linking of devices, integrating them into a health app to be built that unifies sensors — requiring **no API keys and no sign-ups**. Find the best workaround using manufacturers' websites, forums, blogs, etc. The goal is a **"human intelligence safety check"** — monitoring the user's health/safety via sensors.

**Naming (owner, 2026-11-26 23:52 EST):** Vyra HIVE is "the mind behind the system" (the local intelligence infrastructure). **Vyra** is the AI model that interacts with the user via text and/or audio. Vyra Link is the **linking layer** — it connects devices and feeds data to the health app. HIVE is the intelligence that interprets the data. Vyra is what talks to the user. Keep the three distinct.

---

## 1. Executive summary — headline findings

1. **The no-API/no-signup goal is achievable, but only for a defined set of devices.** The local path exists and is proven: standard Bluetooth LE GATT health profiles, plus two mature open-source reverse-engineering projects (Gadgetbridge for watches/bands, openScale for scales). Those two projects plus the BLE standard services cover heart rate, steps, sleep, weight, blood pressure, SpO2 and temperature without any vendor cloud, account, or API key.
2. **The most popular devices are closed without a cloud account.** Fitbit (Google account, legacy API shut down 30 Oct 2026), Apple Watch (Apple Account + iPhone, no cloud API at all), Oura (account + paid membership), WHOOP (membership is the product), Withings (account; now a paid subscription for Apple Health sync for new users), and Samsung (partner approval + Samsung account) all require an account and/or a subscription. They cannot be used under the owner's constraint. This must be told to the user plainly — Vyra Link cannot promise to support them locally.
3. **Garmin is the one mainstream exception with a genuine local path.** A Garmin watch records heart rate, stress and sleep on the watch itself with no app and no account, stores FIT files retrievable over USB, and works with Gadgetbridge with no vendor app at all. It is the best mainstream watch for the no-signup goal.
4. **Fall detection is the biggest gap.** Reliable fall detection today lives only in Apple Watch, Pixel Watch, Samsung Galaxy Watch and Garmin (incident detection, outdoor activities only, contacts — not emergency services). No open watch has a proven fall detector. Vyra Link can build an accelerometer-based fall detector, but it would be new and unproven — it must never be presented as equivalent to the closed-ecosystem detectors.
5. **CGM (blood glucose) is locally readable but regulated and activation-locked.** Dexcom G7 has a documented local Bluetooth connection readable by xDrip+ without the cloud; FreeStyle Libre 3/3 Plus is readable locally by Juggluco/xDrip+ over BLE. But you must choose the third-party reader at sensor activation — you cannot run the official app and a local reader on the same sensor session — and the sensors themselves are regulated medical devices (prescription, or over-the-counter Stelo/Lingo/Libre Rio for adults 18+ not on insulin).
6. **The plumbing Vyra OS needs is already in the image.** BlueZ 5.88 is installed and `bluetooth.service` is enabled; Python 3.15 is present; PipeWire, NetworkManager, systemd and SQLite are all there. What is missing is everything Vyra-specific: no BLE GATT client library, no device drivers/profiles, no health data store, no health app. The work is a new service + app, not new plumbing.

---

## 2. The constraint and the method

**Hard constraint:** no API keys, no sign-ups, no vendor cloud accounts. The user must be able to buy a supported device, pair it, and see their data in the Vyra health app without creating any account anywhere.

**Method (owner-named):** manufacturers' websites, forums, blogs, open-source projects. That is what this report does. Every local path below is sourced from one of those: the Bluetooth SIG specifications, the Gadgetbridge and openScale projects and their wikis, the Home Assistant community (ESPHome/BLE), the CGM community (xDrip+/Juggluco/Nightscout), and vendor documentation.

**What "local" means here.** Data travels device → Vyra OS over Bluetooth, USB, or the local network, and is stored on the device. It never goes to a vendor server. There are two honest sub-cases:

- **Truly local, zero vendor contact.** Standard BLE GATT services, Bangle.js, PineTime, Pebble, Garmin (via Gadgetbridge/USB), generic BLE sensors, openScale scales. Nothing from the vendor is ever needed.
- **One-time vendor contact, then local forever.** Newer Amazfit/Mi Band/Zepp OS devices require a one-time auth key fetched through the vendor app (Zepp or Mi Fitness). After that single step, Gadgetbridge reads everything locally and the vendor app can be removed. This is a partial compromise: it needs the vendor app once (and usually an account to get the key). It is **not** zero-contact, and the report flags it as such. It is the only way to support the most popular budget bands.

---

## 3. How health/IoT devices can be read without official cloud APIs

### 3.1 Path A — Standard BLE GATT health profiles (the foundation)

The Bluetooth SIG defines standard health services. Any device that implements them can be read by any BLE client — no vendor SDK, no account, no key. This is the cleanest path and the one Vyra Link should build on first.

| Service | UUID | What it exposes | Typical devices |
|---|---|---|---|
| Heart Rate | `0x180D` | Live heart rate (bpm), R-R intervals (for HRV), sensor location | Polar H7/H9/H10, Wahoo TICKR, Garmin HRM straps, Coospo, most chest straps and armbands |
| Pulse Oximeter | `0x1822` | SpO2 (%), pulse rate | Generic fingertip pulse oximeters that advertise the PLXS profile |
| Blood Pressure | `0x1810` | Systolic, diastolic, mean arterial pressure (mmHg), pulse rate | Beurer BC54/BM54/BM64/BM81, Hartmann BPW26, Omron HEM-7361T (special pairing), Medisana BU 570/575/584 |
| Health Thermometer | `0x1809` | Body temperature | BLE thermometers implementing HTS |
| Weight Scale | `0x181D` | Weight, and body-composition values where the scale sends them | BLE scales implementing WSS |
| Battery | `0x180F` | Battery % | Nearly all BLE devices |
| Device Information | `0x180A` | Manufacturer, model, firmware | Nearly all BLE devices |

**How it works on Linux.** BlueZ is the Linux Bluetooth stack (already in Vyra OS, v5.88, service enabled). The standard Python BLE GATT client is **bleak** (MIT licence) — it talks to BlueZ over D-Bus, scans for devices advertising a service UUID, connects, and subscribes to notifications. A measurement device *pushes* a reading when a measurement completes (BP monitors, scales, thermometers, spot-check oximeters indicate a value; they cannot be polled). A heart-rate strap *streams* (~1 Hz notifications). Some devices require BLE bonding/pairing first (common for BP monitors and scales); that is a local Bluetooth pairing, not an account.

**Evidence.** The `labmcp-ble-health` project documents exactly this set of profiles and the bleak/BlueZ path (its own testing is simulated, not hardware-verified — see §9). The Android BLE guide confirms "almost every fitness band and chest strap on the market implements" the Heart Rate Service `0x180D`. The UBPM project documents the Blood Pressure Service `0x1810` working on Linux with Beurer, Hartmann and Omron monitors, including how to test a device with `bettercap`/`ble.enum` (if `0x1810` + `0x2A35` appear, the device should work).

### 3.2 Path B — Reverse-engineered protocols (Gadgetbridge, openScale)

Where a device uses a proprietary BLE protocol instead of the standard services, the open-source community has reverse-engineered many of them. Two projects matter:

**Gadgetbridge** (free and open source Android app; no internet permission — it physically cannot phone home).
- What it does: replaces the vendor's companion app for watches and bands. No account, no data to vendor servers. Data lands in a local SQLite database on the phone. It can also sync to Android's Health Connect (on-device store, §3.5).
- Supported families (per gadgetbridge.org, version 0.95.1 device pages): Pebble / Pebble Time / Pebble 2, Mi Band (1–10) and Amazfit / Zepp OS watches, Garmin (partially/mostly, model-dependent), Huawei/Honor (mostly supported), Bangle.js, PineTime (InfiniTime), Fossil Hybrid HR, HPlus, and more.
- What it reads: steps, distance, active time, heart rate (live and during sleep), sleep duration and stages (accuracy varies), stress, HRV (on supported devices), workouts/GPS tracks, alarms, notifications.
- **The auth-key caveat.** Newer Amazfit/Mi Band devices require a secret pairing key obtained from the official app first (Zepp or Mi Fitness). The Mi Band 3 / original Amazfit Bip were the last that did not need it. Zepp OS watches (including Zepp OS 3.5+) also need the key. Garmin and Huawei/Honor do **not** need the official app at all. Pebble, Bangle.js and PineTime never need any vendor contact.
- **What is lost without the vendor app.** Features that only exist because the maker runs a server (cloud sync, some weather/maps, firmware updates via the vendor). On-device data — steps, heart rate, sleep, stress — is kept.

**openScale** (GPLv3, Android; no account, no cloud, no ads).
- What it does: reads weight and body metrics (BMI, body fat, body water, muscle) from Bluetooth scales and stores everything locally. CSV import/export. Optional MQTT forwarding via a companion app.
- Supported scales: Beurer (BF700/710/800/105/720/600/850/950), Sanitas SBF70, Yunmai Mini/SE, Xiaomi Mi Scale v1/v2 and S200/S400, Medisana BS440/444, Omron, Digoo, Excelvan, Runtastic Libra, iHealth HS2S/HS3, and — in v3.1.4 (Oct 2026) — QardioBase, Hume Body Pod 2, Renpho Elis Solar, Fitdays, FITINDEX, Samsung Smart Scale, Wyze Scale, Redmond SkyBalance, and more.
- **Why it matters for Vyra Link:** openScale's scale drivers are the reference implementation for reading scales over BLE. Vyra Link does not need to re-derive them; it can port the protocol knowledge.

**Home Assistant community (ESPHome / BLE).** The Home Assistant ecosystem is the richest public record of local health-device integration:
- **BLE Scale Sync** (Home Assistant add-on): reads body-composition data over Bluetooth from 25+ popular smart scales (via a Raspberry Pi or ESP32 Bluetooth proxy in range), publishes over MQTT.
- **ESPHome BLE tracker for Medisana BU 570/575/584** blood pressure monitors: connects over BLE, parses systolic/diastolic/MAP/pulse/user/timestamp from the Blood Pressure Service, publishes to Home Assistant — no official app.
- **Medisana BP custom integration (bkbilly/medisanabp_ble):** a `local_push` integration — it does not poll; it reacts to BLE advertisements and pulls the reading when the monitor becomes active after a measurement.
- **Tuya BLE blood pressure monitors (AOJ-33B): a cautionary case.** Tuya deliberately excludes the "health"/medical category from third-party cloud API access (every call returns `1106 permission deny`), so the local key cannot be fetched through the normal developer route. The community workaround is extracting the local key from the Smart Life app's memory with Frida on a rooted emulator — a hack, not a supported path. **Vyra Link should not depend on Tuya health devices.**

### 3.3 Path C — Local Wi-Fi / LAN / MQTT

Some devices expose a local network endpoint. This is the smallest category for health devices, but it exists:
- **Juggluco** (CGM, §3.4) exposes a Nightscout-compatible HTTP endpoint on the phone (`http://phone:17580/api/v1/entries.json`).
- **Home Assistant's BLE Scale Sync** publishes scale data over **MQTT** on the local network — Vyra Link can subscribe to the same MQTT topics if the user already runs such a bridge, but it should not require Home Assistant.
- **ESPHome devices** (DIY sensors, e.g. air quality / temperature / humidity) publish over MQTT or the ESPHome native API on the LAN, no cloud.
- **What does not exist:** there is no general local HTTP API for Fitbit, Garmin, Withings, Oura or WHOOP. Their local story is BLE/USB (Garmin) or nothing (the rest).

### 3.4 Path D — USB / serial

- **Garmin watches** store FIT files retrievable over USB mass storage — the most reliable local path for a mainstream watch (no app, no account, no BLE pairing at all).
- **Omron USB blood-pressure monitors** (HEM-7131U, HEM-7322U) work over USB with a udev rule on Linux (documented by the UBPM project; use a USB 2.0 port).
- **USB serial health sensors** (DIY/ESP32, some clinical peripherals) expose data over USB serial — a niche but real path.
- **NFC** is used by FreeStyle Libre sensors for activation/scanning (Juggluco reads over NFC and BLE).

### 3.5 The on-device health stores (phone side)

These are not Vyra OS, but they define the data model Vyra Link should mirror, and they matter for the mobile side:

- **Android Health Connect (AOSP).** An on-device, encrypted database built into Android 14+ (app on Android 9–13). It is a *store and permissions system*, not a tracker and not a cloud service — Google states it does not use the cloud to store Health Connect data. Typed records: `HeartRateRecord`, `RestingHeartRateRecord`, `HeartRateVariabilityRmssdRecord`, `OxygenSaturationRecord`, `BloodPressureRecord`, `BloodGlucoseRecord`, `BodyTemperatureRecord`, `SleepSessionRecord`, `StepsRecord`, `WeightRecord`, `ExerciseSessionRecord`, and more. Samsung co-developed it; Garmin Connect writes to it (Android 14+). **Gadgetbridge can sync device data into Health Connect.** There is **no cloud or REST API** — only apps on the phone can read it, with the user's permission. For Vyra mobile (AOSP), Health Connect is the natural on-device hub. For Vyra desktop, Vyra Link should use the same record vocabulary in its own local store.
- **Apple HealthKit.** On-device only, no cloud API. Data is reachable only through an iOS app with the user's permission. Not usable from Vyra OS.

---

## 4. Brand-by-brand openness — what works without a cloud account

| Brand / family | Local path without any account? | How | Honest limit |
|---|---|---|---|
| **Generic BLE chest strap / armband** (Polar H10, Wahoo TICKR, Garmin HRM, Coospo) | **YES — fully local** | Standard HRS `0x180D` via bleak/BlueZ; live HR + R-R intervals (HRV) | Live HR only; no sleep/activity (a strap has no accelerometer store) |
| **Generic BLE pulse oximeter** | **YES — fully local** | Standard PLXS `0x1822` | Spot-check only; no continuous overnight SpO2 unless the device streams |
| **Generic BLE BP monitor** (Beurer, Hartmann, Medisana, Omron) | **YES — fully local** | Standard BLS `0x1810`; Omron needs a one-time pairing key (omblepy) | Only new measurements are sent; some devices mark readings as read and you can lose stored ones |
| **Generic BLE scale** (Beurer, Xiaomi, Yunmai, Medisana, etc.) | **YES — fully local** | Standard WSS `0x181D` or openScale drivers | Body-composition accuracy varies by scale; some need the vendor app once to create a user profile |
| **Pebble / Pebble Time 2** | **YES — fully local** | Gadgetbridge, highly supported, no vendor pairing | Older hardware; new Pebble Time 2 is ~$225 |
| **Bangle.js 2** | **YES — fully local** | Open firmware (Espruino JS), Gadgetbridge highly supported, no vendor pairing | No microphone; HR/sleep accuracy is hobbyist-grade; no fall detection; ~£83 |
| **PineTime (InfiniTime)** | **YES — fully local** | Open firmware, Gadgetbridge, no vendor pairing | HR on demand only; **no sleep tracking in InfiniTime**; no fall detection; ~$27–35 |
| **Garmin** (Venu, Forerunner, vivoactive, Instinct) | **YES — local path exists** | On-watch recording with no app/account; FIT files over USB; Gadgetbridge (mostly supported, no vendor app) | Incident detection is outdoor-activities only and texts contacts — it does **not** call emergency services; advanced metrics (training load, etc.) need Garmin Connect |
| **Huawei / Honor** | **YES — local path exists** | Gadgetbridge, mostly supported, no official app needed | Some features missing; support varies by model |
| **Amazfit / Zepp OS, Xiaomi Mi Band** | **PARTLY — one-time vendor contact** | Gadgetbridge, highly/mostly supported, **but** a secret auth key must be fetched through the Zepp/Mi Fitness app once | Needs the vendor app (and usually an account) once to get the key; after that, fully local. This is the compromise to disclose. |
| **Fitbit / Pixel Watch** | **NO** | Legacy Fitbit Web API shut down 30 Oct 2026; Google Health API needs a Google Cloud project + restricted-scope review + Google Account | Closed without a Google account. Cannot be supported under the constraint. |
| **Apple Watch** | **NO** | HealthKit is on-device only with no cloud API; requires an Apple Account + iPhone; no path from Linux | Closed for Vyra OS. Cannot be supported. |
| **Oura Ring** | **NO** | Account required; membership ($5.99/mo) gates most metrics and API access for Gen3+ | Closed without account + subscription. |
| **WHOOP** | **NO** | Membership is how the band is sold; API v2 exists but the band requires membership | Closed. (A community reverse-engineered BLE protocol exists, but the band itself requires membership, so it is not a viable no-signup path.) |
| **Withings** (scales, BP, sleep) | **NO** | Account required; Withings+ subscription ($99.50/yr) now required for Apple Health sync for new users; public API needs an account | Closed without an account. |
| **Samsung Galaxy Watch / Health** | **NO (mostly)** | On-device SDK needs partner approval; full function needs a Samsung account; writes partly to Health Connect | Not a viable no-signup path from Vyra OS. |
| **Dexcom G7 (CGM)** | **YES — local BLE, with caveats** | Documented local Bluetooth; xDrip+ reads directly without the cloud; Clarity CSV export | Regulated medical device; 10-day wear; 5-min readings; official Dexcom API v3 is OAuth2 cloud |
| **FreeStyle Libre 3 / 3 Plus (CGM)** | **YES — local BLE, with caveats** | Juggluco / xDrip+ read BLE directly, local SQLite, Nightscout HTTP endpoint on the phone | Must choose the third-party reader **at activation** (cannot run official app + local reader on the same sensor); LibreView CSV is only 15-min historic values |
| **Tuya BLE health devices** | **NO (do not depend on)** | Health category is excluded from Tuya's cloud API; local-key extraction requires Frida on a rooted emulator | Not a supported path. |

---

## 5. Health sensor categories to unify

The health app should present one timeline and one dashboard across these categories. For each: what it is, why it matters for the safety check, and the local source.

| # | Category | What it measures | Why it matters for the safety check | Local source |
|---|---|---|---|---|
| 1 | **Heart rate — live** | Current bpm, streamed ~1 Hz | Live exertion, tachycardia/bradycardia events | BLE HRS `0x180D` (strap/armband/watch via Gadgetbridge) |
| 2 | **Resting heart rate** | Lowest sustained HR, typically overnight/awake-rest | A rising resting HR over days is an early warning signal (illness, overtraining, stress) | Watch/band via Gadgetbridge (overnight HR series); strap (resting reading) |
| 3 | **Heart rate variability (HRV)** | R-R interval variation (RMSSD) | Recovery, stress, autonomic balance; a sharp HRV drop is a useful trend signal | BLE HRS R-R intervals (strap); Garmin / Amazfit via Gadgetbridge (where the device reports it) |
| 4 | **ECG** | Single-lead electrical tracing | Arrhythmia screening (AFib) — **informational only, not diagnostic** | Apple Watch / Samsung / Withings (all closed); **no open local ECG source found** — mark as NOT AVAILABLE locally |
| 5 | **Blood oxygen (SpO2)** | % oxygen saturation | A sustained SpO2 drop is a respiratory warning; overnight dips can indicate sleep apnoea (informational) | BLE PLXS `0x1822` (spot-check oximeter); some watches report overnight SpO2 via Gadgetbridge |
| 6 | **Blood pressure** | Systolic / diastolic / MAP (mmHg) + pulse | Hypertension is the most actionable chronic signal; a very high reading warrants prompt attention | BLE BLS `0x1810` (Beurer/Hartmann/Medisana/Omron); USB Omron |
| 7 | **Sleep** | Duration, stages (light/deep/REM where available), quality score, wake times | Short/fragmented sleep degrades every other signal; a sudden change is a warning | Watch/band via Gadgetbridge (sleep hours reliable; stage accuracy varies — Gadgetbridge notes sleep cycles are "not accurately discovered" on Mi Band/Amazfit, but the HR pattern shows sleep well); Garmin on-watch sleep |
| 8 | **Steps / activity / distance / calories** | Steps, distance, active minutes, calories | Activity collapse (a normally active person suddenly inactive) is a strong safety signal; also confirms the device is being worn | Watch/band via Gadgetbridge; Garmin FIT files; phone pedometer (mobile) |
| 9 | **Body temperature** | °C/°F | Fever detection; a sustained elevation is an illness signal | BLE HTS `0x1809` (thermometer); some watches report skin temperature (informational, not core temp) |
| 10 | **Fall / impact** | Hard-fall event (accelerometer + gyroscope signature: rapid motion → impact → stillness) | The highest-stakes safety event — a fall with no movement after is the primary emergency trigger | **Gap — see §6.4.** No open watch has a proven fall detector. Apple/Pixel/Samsung/Garmin have it but are closed or limited. Vyra Link can implement accelerometer-based detection as new work (unproven). |
| 11 | **Stress** | Derived score from HRV + activity (vendor algorithm) | Sustained high stress correlates with poor sleep and elevated resting HR | Garmin (on-watch stress) via Gadgetbridge; Amazfit via Gadgetbridge (where reported). Stress is a *derived* score, not a raw sensor — label it as such. |
| 12 | **Weight / body composition** | Weight, BMI, body fat %, body water %, muscle % | Slow trend signal (rapid unexplained weight change); also confirms scale use | BLE WSS `0x181D` or openScale drivers; MQTT from a BLE Scale Sync bridge |
| 13 | **Blood glucose (CGM)** | Interstitial glucose (mg/dL), sampled every 1–5 min | Hypoglycaemia/hyperglycaemia alerts are time-critical for people with diabetes | Dexcom G7 via xDrip+ (local BLE); Libre 3/3 Plus via Juggluco/xDrip+ (local BLE + local HTTP). **Regulated — see §5.1.** |
| 14 | **Environmental** | Air quality (PM2.5/CO2/VOC), temperature, humidity | Poor air / heat can explain symptoms and affect sleep; relevant to a home safety check | ESPHome / DIY sensors over MQTT on the LAN; generic BLE environmental sensors (standard Environmental Sensing Service `0x181A`) |

### 5.1 Blood glucose — the regulatory reality (read this before promising anything)

CGM sensors are regulated medical devices. Dexcom G7 and FreeStyle Libre 3/3 Plus are prescription devices in most markets; the over-the-counter versions are Dexcom **Stelo**, Abbott **Lingo** and **Libre Rio** (adults 18+, not on insulin). The local read path is real (xDrip+ / Juggluco over BLE, local SQLite, Nightscout-compatible HTTP on the phone), but:
- The reader must be chosen **at sensor activation** — you cannot run the official app and a local reader on the same sensor session.
- Glucose data must never be used to dose insulin or make treatment decisions from the Vyra health app. The app displays the data and can alert on thresholds the *user* sets; it does not diagnose or recommend treatment.
- For the safety check, glucose is an **opt-in, user-configured** category, not a default. It is only relevant to people who already use a CGM.

---

## 6. The "human intelligence safety check" — definition

### 6.1 What it is

A **wellbeing and safety monitor, not a medical device.** It watches the sensor stream that Vyra Link collects, learns the person's *own* baseline over days/weeks, and raises attention when something is out of character. It does not diagnose, does not prescribe, and does not replace a clinician or an emergency service. It is HIVE (the mind) interpreting the data, and Vyra (the AI) telling the user what it noticed, in plain language.

The word "human" in the name is deliberate: the check is about the *person*, not the machine — and the final escalation is always to a human (the user, then a named emergency contact), never to an automated decision.

### 6.2 How it works — three tiers

**Tier 1 — Notice (local, on-device, no action needed).**
HIVE compares the latest readings to the person's own baseline (a rolling 14–30 day personal baseline, not a population average). Examples:
- Resting heart rate 10+ bpm above the person's baseline for 2 consecutive mornings.
- Sleep under 4 hours when the person's baseline is 7+ hours.
- SpO2 dipping below the person's normal overnight range.
- Steps below 20% of the person's normal daily activity.
- A single high blood-pressure reading (informational — BP varies; one reading is not an emergency).
Vyra mentions it conversationally ("Your resting heart rate has been higher than usual the last two mornings — are you feeling alright?"). No alarm, no contact.

**Tier 2 — Check in (local, on-device, needs the user).**
A stronger or combined signal. Examples:
- Resting HR elevated **and** sleep sharply reduced **and** HRV dropped, together.
- SpO2 below 90% sustained for several minutes while at rest.
- No activity at all for an unusually long period during normally active hours (and the device is confirmed worn/charged — see §6.3).
- A blood-pressure reading in a range the user has pre-set as "tell me" (the user sets their own threshold, ideally with their clinician).
Vyra asks the user directly and waits for a response ("Are you okay?"). If the user responds, the check resolves. If the user does not respond within a user-set window, it escalates to Tier 3.

**Tier 3 — Escalate to a human (needs a person, not just the machine).**
- A fall/impact event followed by no movement (see §6.4).
- No response to a Tier 2 check-in within the user-set window.
- A glucose reading below/above the user's own alert thresholds (CGM users only).
Escalation is to the **user-configured emergency contact(s)** — a named person, by the channel the user configured (a message/call relayed through a linked phone, or a loud on-device alarm). Vyra OS on a desktop has **no cellular radio**, so it cannot place an emergency call itself. The honest architecture is: the desktop detects and alerts locally, and relays to a linked phone/watch that can call. The actual emergency call must come from a device with cellular service. **Do not promise that Vyra OS can call emergency services from a desktop.**

### 6.3 The "is the device even on?" rule (avoiding false alarms)

The most common failure of a safety monitor is alerting on missing data. Vyra Link must distinguish:
- **Device not worn / not charged / out of range** → no data, no alert. Show "no data — device not connected" rather than treating silence as an emergency.
- **Device worn and connected, but no activity** → this is a real signal (Tier 1/2 depending on duration and time of day).
- **Device worn, connected, and reporting a fall/impact** → Tier 3.
Battery level (BLE Battery Service `0x180F`) and connection state are part of every safety decision. **Never fabricate a battery level or a capability** — if the device does not report it, show "unknown".

### 6.4 Fall detection — the honest gap

There is **no open, proven fall detector** available to Vyra Link today:
- Apple Watch, Pixel Watch and Samsung Galaxy Watch have fall detection that can call emergency services (after a stillness check and countdown), but they are closed ecosystems (account + phone + cellular) and cannot be read by Vyra OS.
- Garmin's incident detection works only for certain outdoor activities and texts/emails emergency contacts — it does **not** call emergency services.
- Bangle.js, PineTime and Pebble have accelerometers but no fall-detection feature.
- **What Vyra Link can do:** implement its own accelerometer-based fall detector (the published signature is rapid motion change → impact → stillness, then a user-confirmation window before escalation). This is new, unproven work. It must be labelled **experimental** and must never be presented as equivalent to Apple/Pixel/Samsung fall detection. It also requires a device that streams accelerometer data continuously (Bangle.js can; most bands do not expose raw accelerometer over BLE).
- **Interim honest position:** until a proven local fall detector exists, the safety check covers Tier 1/2 (vitals, sleep, activity, SpO2, BP) and relies on the user's own watch/phone for fall detection if they have one. Do not claim fall detection until it is built and tested.

### 6.5 The regulatory line

- The Vyra health app is a **wellness / wellbeing** application, not a medical device. It is not FDA-cleared (or CE-marked as a medical device) and must not be presented as one.
- It does not diagnose, treat, or recommend treatment. It displays data and notices changes against the person's own baseline.
- Any threshold the user sets for alerts should ideally be discussed with their clinician. The app should say this in plain language.
- Glucose data is displayed only; it is never used to recommend insulin or treatment.
- ECG is **not available** locally (no open local ECG source was found) — do not list it as a feature until a local source exists.
- If the owner later wants a certified medical feature, that is a separate regulatory project, not a software update.

---

## 7. Vyra Link architecture (proposed)

Vyra Link is the **linking layer**. It is not the intelligence (that is HIVE) and not the voice (that is Vyra). Its job is: discover devices, speak their local protocol, normalise the data into one common sensor model, store it locally, and hand it to the health app and to HIVE.

```
  Devices (BLE / USB / LAN)
        │  BLE GATT · proprietary BLE · USB serial · local HTTP/MQTT
        ▼
  ┌─────────────────────────────────────────────────────┐
  │ VYRA LINK  (systemd service, Python + bleak/BlueZ) │
  │                                                     │
  │  Discovery    BLE scan · USB · mDNS/LAN             │
  │  Adapters     standard-GATT · Gadgetbridge-protocol │
  │               openScale-protocol · local-HTTP/MQTT  │
  │  Normaliser   one sensor model (Health Connect       │
  │               record vocabulary) · per-device state │
  │  Store        local SQLite (encrypted) · per-user   │
  │  API          localhost-only (loopback)              │
  └─────────────────────────────────────────────────────┘
        │                │                  │
        ▼                ▼                  ▼
   Health app        HIVE (mind)        Vyra (voice)
   (Qt/QML UI)    interprets data,   talks to the user,
   timeline +     runs safety check   asks "are you okay?",
   dashboard      rules, trends      escalates to contact
```

**Components:**

1. **Discovery.** BLE scan filtered by health service UUIDs (`0x180D`, `0x1810`, `0x181D`, `0x1822`, `0x1809`) plus known device names (Gadgetbridge-supported families). USB enumeration for serial devices. Optional LAN/mDNS for MQTT/HTTP bridges. Pairing is local Bluetooth bonding (BlueZ) — no account.
2. **Protocol adapters (one per device family).**
   - `standard-gatt` — the BLE SIG profiles (§3.1). The first and most important adapter.
   - `gadgetbridge` — the reverse-engineered watch/band protocols (Mi Band/Amazfit, Garmin, Huawei, Pebble, Bangle.js, PineTime). This is a port of protocol knowledge, not a fork of the Android app. Note: Gadgetbridge is Android/Java; Vyra Link is Linux/Python — the protocols must be re-implemented against BlueZ/bleak, using Gadgetbridge's source as the reference.
   - `openscale` — the scale protocols (Beurer, Xiaomi, etc.), ported from openScale's drivers.
   - `local-http` / `local-mqtt` — for bridges (BLE Scale Sync, Juggluco's Nightscout endpoint, ESPHome sensors).
3. **Normaliser + store.** Every reading becomes a typed record in a local, encrypted SQLite store, using the **Health Connect record vocabulary** (`HeartRateRecord`, `BloodPressureRecord`, `SleepSessionRecord`, `StepsRecord`, `WeightRecord`, `OxygenSaturationRecord`, etc.) so the model is standard and the mobile (AOSP) side can share it. One record per measurement, with source device, timestamp, and unit. No data leaves the device.
4. **Local API (loopback only).** Authenticated localhost endpoints for the health app and HIVE — the same pattern as the HIVE local AI API (HIVE Phase 1 discovery). Never exposed to the network by default.
5. **Health app (Qt/QML, Obsidian/Lux-Acoustica).** Timeline, dashboard, per-metric trends, device list (with battery, connection state, driver, capabilities, last sync), and the safety-check status. Follows the Vyra visual identity. It is a *viewer* and a *configurator* (thresholds, emergency contacts, which devices are linked) — the intelligence lives in HIVE, not in the app.
6. **Safety check engine (in HIVE).** The Tier 1/2/3 rules from §6.2 run in HIVE, not in Vyra Link. Vyra Link supplies the data; HIVE decides what it means; Vyra tells the user.

**Relation to existing Vyra OS pieces (verified against the repo):**
- **BlueZ 5.88 + NetworkManager-bluetooth** are already in the image and `bluetooth.service` is enabled (Containerfile lines 69–74, 99). Vyra Link builds on BlueZ; it does not replace it. Pairing today is via KDE's Bluetooth settings only; Vyra Link adds health-device discovery/pairing.
- **Python 3.15** is in the image (HIVE Phase 1 discovery). Vyra Link is a Python service; it needs `bleak` added (and its D-Bus dependency) — `bleak` is not in the image today.
- **VYRA INPUT** (Compatibility Directive) is the *general* peripheral subsystem (controllers, keyboards, mice, remotes). Vyra Link is the *health/IoT* subsystem. They share BlueZ and the device-discovery layer but are separate services with separate device classes. Do not merge them; do not duplicate BlueZ handling.
- **HIVE** is the mind that interprets sensor data. Vyra Link does not do inference; it delivers clean, timestamped data to HIVE.
- **VYRA SHIELD / VYRA RESTORE** do not exist yet (Compatibility Audit). Health data is sensitive; when SHIELD exists, Vyra Link's store and API must integrate with it (permission controls, encrypted storage). Until then, the store is encrypted at rest with a user key and the API is loopback-only.
- **The health app does not exist yet.** This research is the plan; the app is a later build.

---

## 8. The best workaround — synthesis (the owner's ask)

### 8.1 The single best practical approach

**Build Vyra Link on two pillars, in this order:**

**Pillar 1 — Standard BLE GATT (build first).** Implement the `standard-gatt` adapter with bleak/BlueZ for the five BLE SIG health profiles (Heart Rate `0x180D`, Blood Pressure `0x1810`, Pulse Oximeter `0x1822`, Weight Scale `0x181D`, Health Thermometer `0x1809`) plus Battery `0x180F`. This alone gives live heart rate (any chest strap), SpO2 (generic oximeter), blood pressure (Beurer/Hartmann/Medisana/Omron), weight (any WSS scale) and temperature — with **zero vendor contact, zero account, zero key, for any device that implements the standard**. It is the only path that is fully clean under the constraint, and it is the foundation everything else stands on.

**Pillar 2 — Port Gadgetbridge + openScale protocol knowledge (build second).** Re-implement the watch/band protocols (starting with Garmin, then Amazfit/Mi Band, then Huawei) and the scale protocols (starting with Xiaomi/Beurer) as Vyra Link adapters, using Gadgetbridge's and openScale's open-source code as the reference. This is what unlocks sleep, steps, stress, HRV and continuous heart rate from a wrist device — the data the safety check most needs. Accept the one honest compromise: newer Amazfit/Mi Band need a one-time auth key from the vendor app. Prefer Garmin and Huawei (no vendor app needed) and the open watches (Pebble/Bangle.js/PineTime, never any vendor contact) in the recommended device list, and disclose the Amazfit/Mi Band key step wherever it appears.

**Do not build:** a cloud API integration, a vendor OAuth flow, or a "sync with Fitbit/Apple/Oura" feature. Those violate the constraint by design. If the user already owns a closed device, the honest answer is that Vyra Link cannot read it locally — see §8.3.

### 8.2 Prioritised device list (what to support first)

| Priority | Device / family | What it gives | Why first | Local path |
|---|---|---|---|---|
| 1 | **Generic BLE chest strap** (Polar H10, Wahoo TICKR, Garmin HRM) | Live HR, R-R intervals (HRV) | Cheapest, most reliable, fully standard, zero vendor contact | Standard HRS `0x180D` |
| 2 | **Garmin watch** (Venu / Forerunner / vivoactive) | HR, HRV, stress, sleep, steps, GPS activity | Best mainstream watch for no-signup; on-watch data + USB FIT + Gadgetbridge, no vendor app | Gadgetbridge + USB FIT |
| 3 | **Generic BLE blood-pressure monitor** (Beurer BM54/BM64, Hartmann BPW26, Medisana BU 575) | Systolic/diastolic/MAP + pulse | The most actionable chronic signal; standard profile | Standard BLS `0x1810` |
| 4 | **Generic BLE scale** (Xiaomi Mi Scale 2, Beurer BF700, Yunmai) | Weight, BMI, body fat/water/muscle | Cheap, standard or openScale driver, no account | Standard WSS `0x181D` / openScale |
| 5 | **Generic BLE pulse oximeter** | SpO2 + pulse | Cheap, standard profile, spot-check | Standard PLXS `0x1822` |
| 6 | **Amazfit Bip 6 / Xiaomi Smart Band 10** | HR, sleep, steps, stress | Best-value budget band; huge installed base | Gadgetbridge — **one-time auth key via vendor app** (disclose) |
| 7 | **Bangle.js 2** | HR, steps, GPS, accelerometer, open apps | Fully open; the only watch Vyra can *program* for custom safety features (e.g. a fall-detection experiment) | Gadgetbridge / open firmware, no vendor contact |
| 8 | **PineTime (InfiniTime)** | Steps, HR on demand | Cheapest open watch (~$27) | Gadgetbridge, no vendor contact — but no sleep tracking, HR on demand only |
| 9 | **Dexcom G7 / Libre 3 Plus (CGM)** | Glucose every 1–5 min | Time-critical for people with diabetes | xDrip+ / Juggluco local BLE — **opt-in, activation-locked, regulated** |
| 10 | **ESPHome / DIY environmental sensor** | Air quality, temperature, humidity | Home safety context; fully local | MQTT on the LAN |

### 8.3 What to tell the user about the devices that will NOT work

Be direct. This is the honest message for the health app's device page:

> "Vyra Link reads your health data directly from your device, with no account and no cloud. That works with devices that speak the open Bluetooth health standards, and with watches and scales supported by the open-source Gadgetbridge and openScale projects. It does **not** work with Fitbit, Apple Watch, Oura, WHOOP, Withings or Samsung Health — those devices send your data through the maker's cloud and require an account (and usually a subscription) to access it. If you already own one of those, Vyra Link cannot read it locally. The watches that work best with Vyra Link are Garmin, Amazfit, Xiaomi, Huawei, Pebble, Bangle.js and PineTime, plus any standard Bluetooth heart-rate strap, blood-pressure monitor, pulse oximeter or smart scale."

### 8.4 Honest limits (what this research does NOT establish)

- **No device was tested.** Every local path above is sourced from documentation, project wikis, forums and blogs — not from a Vyra OS test. The first real validation is to pair a Polar H10 strap and a Beurer BP monitor to a Vyra live system over BlueZ/bleak and confirm readings land in the store. Until that test, the paths are *documented*, not *verified*.
- **Gadgetbridge is Android/Java; Vyra Link is Linux/Python.** The protocols must be re-implemented. That is real engineering work, not a copy. The protocol knowledge is open; the code is not directly reusable.
- **Sleep-stage accuracy on Gadgetbridge is limited.** Gadgetbridge itself notes sleep cycles are "not accurately discovered" on Mi Band/Amazfit; sleep *hours* are reliable and the heart-rate pattern shows sleep well. Do not promise clinical sleep staging.
- **Fall detection is not available locally today.** See §6.4. Do not list it as a feature until it is built and tested.
- **ECG is not available locally.** No open local ECG source was found.
- **The Amazfit/Mi Band auth key is a real friction point.** It needs the vendor app once. Some users will not want to do it. Prefer Garmin/Huawei/open watches in the recommended list.
- **CGM is regulated and activation-locked.** See §5.1.
- **Desktop has no cellular.** Emergency calling cannot come from Vyra OS on a desktop; it must relay to a linked phone/watch. See §6.2 Tier 3.
- **Battery and capability must never be fabricated.** If a device does not report a value, show "unknown".

---

## 9. Sources

**Bluetooth SIG standard profiles (the foundation)**
- Bluetooth SIG, Heart Rate Service 1.0 (`0x180D`) and Heart Rate Measurement `0x2A37` — via the Dofek BLE heart-rate doc and the Android BLE guide.
- Bluetooth SIG, Pulse Oximeter Service `0x1822` (PLXS 1.0.1), Blood Pressure Service `0x1810` (BLS 1.1.1), Health Thermometer `0x1809` (HTS 1.0), Weight Scale `0x181D` (WSS 1.0.1) — via `labmcp-ble-health` (PyPI) and the UBPM project.

**Open-source projects**
- Gadgetbridge — https://gadgetbridge.org/ (device pages, FAQ "What is the best device?"); source mirror https://git.kb-one.de/kaybee/Gadgetbridge. No internet permission; local SQLite; Health Connect sync (PR #5346). Device support per v0.95.1.
- openScale — https://github.com/oliexdev/openScale (GPLv3; supported scales list; v3.1.4, Oct 2026). FAQ: https://github.com/oliexdev/openScale/wiki/Frequently-Asked-Questions-(FAQ)
- bleak (Python BLE GATT client, MIT) — https://pypi.org/project/bleak/ (Linux BlueZ ≥ 5.43).
- `labmcp-ble-health` (BLE health sensors via bleak) — https://pypi.org/project/labmcp-ble-health/0.1.1/ (note: tested against a simulated backend, not hardware).
- UBPM (Universal Blood Pressure Monitor, Linux) — https://code.linux-kumpel.de/gerald/ubpm/wiki/Plugins (Beurer/Hartmann/Omron BLE + USB; omblepy pairing).
- xDrip+ / Juggluco / Nightscout (CGM local reads) — via https://www.woolfsoftware.bio/blog/cgm-without-prescription/ and https://www.woolfsoftware.bio/blog/cgm-for-runners/ ; Juggluco — https://juggluco.en.softonic.com/android

**Home Assistant community (local-first health integration)**
- ESPHome BLE tracker for Medisana BU 570/575/584 blood pressure monitor — https://community.home-assistant.io/t/esphome-bluetooth-tracker-for-medisana-bu-570-575-584-blood-pressure-monitor/967208
- BLE Scale Sync / health projects — https://www.howtogeek.com/home-assistant-projects-to-try-this-weekend-31-jul-2-aug/
- Medisana BP custom integration (bkbilly/medisanabp_ble) and Tuya AOJ-33B thread — https://community.home-assistant.io/t/how-to-build-a-bluetooth-custom-component/911414/1 and https://community.home-assistant.io/t/aoj-33b-tuya-bluetooth-blood-pressure-monitor/621761/1

**Wearable openness / cloud reality**
- Gadgetbridge best-device guide — https://computingforgeeks.com/best-smartwatch-gadgetbridge/
- Sleep tracker privacy (2026) — https://vucense.com/tech-reviews/wearables/sleep-tracker-privacy-2026/ (Oura/WHOOP/Garmin/Apple/Fitbit/Withings account + subscription table; Kevin Boone Garmin Venu 3 no-app account)
- Wearable APIs compared (Nov 2026) — https://developers.anpheros.com/guides/wearable-apis (who has a public API, who needs approval, who has none)
- Consumer wearables data-access tracker — https://www.dr34m.life/autotopic/consumer-wearables (Garmin Personal API Oct 2026; Fitbit legacy API shutdown 30 Oct 2026; Withings+ subscription for Apple Health sync)
- Wearable API integration (cloud vs on-device) — https://www.wearable-integrations.com/wearable-api-integration/

**On-device health stores**
- Health Connect (AOSP) — https://support.google.com/android/answer/13770320 and https://gadgetbridge.org/basics/integrations/health-connect/ ; https://developers.anpheros.com/guides/health-connect-fhir
- Syntropy Health (local aggregator reference) — https://health.syntropylabs.io/ (note: it uses vendor cloud APIs for Oura/WHOOP/Fitbit, so it is a *reference architecture*, not a no-signup solution)

**Open watches**
- Bangle.js 2 / PineTime / programmable smartwatches — https://notes.nicolasdeville.com/interests/programmable-smartwatch/ and https://www.itechfaqs.com/cheap-smartwatch-hacking-which-watches-can-actually-run-your-own-code/
- Wearables surveillance / going fully local — https://ironclad-network.com/blog/your-wrist-is-snitching-wearables-surveillance-biometrics

**Fall detection**
- Smartwatch fall detection for seniors (Apple/Samsung/Google/Garmin) — https://www.agingsteady.com/smartwatch-fall-detection-for-seniors and https://smartwatchestrends.com/best-smartwatches-with-fall-detection/ and https://www.itechguides.com/best-smartwatches-for-fall-detection-and-emergency-sos/

**Vyra OS repo (verified locally, 2026-11-26)**
- `Vyra-Foundation/Containerfile` lines 69–74, 99: `bluez`, `NetworkManager-bluetooth`, `bluetooth.service` enabled; PipeWire present.
- `Vyra-Foundation/docs/COMPATIBILITY_AUDIT.md` §3, §14: input foundation present (libinput, libevdev, SDL2/SDL3, BlueZ, PipeWire, kernel HID); BlueZ 5.88-1.fc45; VYRA SHIELD / VYRA RESTORE / VYRA COMPAT / VYRA INPUT / VYRA REMOTE all NOT STARTED.
- `Vyra-Foundation/docs/HIVE_PHASE1_DISCOVERY.md` §7: Python 3.15, SQLite + LMDB, systemd, NetworkManager, BlueZ, Podman, Btrfs+zstd, SELinux enforcing — the plumbing HIVE (and Vyra Link) build on. No AI/ML packages in the image.

---

## 10. Status and next steps

| Item | Status |
|---|---|
| This research report | COMPLETE (research only) |
| Vyra Link service | NOT STARTED |
| Health app | NOT STARTED |
| BLE GATT adapter (standard profiles) | NOT STARTED — first build step |
| Gadgetbridge protocol port | NOT STARTED — second build step |
| openScale protocol port | NOT STARTED — second build step |
| Safety-check engine (in HIVE) | NOT STARTED — depends on Vyra Link data |
| Fall detection (local) | NOT STARTED — experimental, unproven |
| Hardware validation (pair a real strap + BP monitor to Vyra OS) | NOT STARTED — the first test to run |

**Recommended next step (for the owner):** approve the two-pillar approach (§8.1) and the prioritised device list (§8.2), then authorise a first hardware validation: pair a Polar H10 chest strap and a Beurer blood-pressure monitor to a Vyra live system over BlueZ/bleak and confirm live heart rate and a BP reading land in a local store. That single test proves the foundation before any watch-protocol porting begins.
