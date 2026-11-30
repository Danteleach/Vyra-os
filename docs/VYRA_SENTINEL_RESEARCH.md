# VYRA SENTINEL — Research Report

**Status:** RESEARCH ONLY — no code written, no device tested, no system built.
**Date:** 2026-11-27
**Owner direction (2026-11-27 00:04 EST):** Vyra Sentinel is the working hands of the Vyra Health App — an automated SOS / MAYDAY style digital contact system that alerts the user, then automatically contacts the emergency contact, then automatically contacts the required emergency services department. It requires **no human escalation** (it proceeds automatically) but **allows human intervention to stop it** from continuing. It must be **free and open source**. It includes **predictive health alerts** based on industry-leading research data weighed against the user's baseline.

**Additions (owner, 2026-11-27 00:08 and 00:09 EST):**
- **E911 location rule** — during OS installation, the installer requests the user's permission to allow their **precise location**. That location is used ONLY for location services — to approximate the closest physical address, and use that address as the **E911 address** (the registered address for Enhanced 911 emergency dispatch) or the default Wi-Fi calling address. It is **NOT used for tracking or any other purpose**. Researched in §7.
- **Location privacy rule** — most OTHER location requests get **approximate location only**. Precise location is the exception: requested only at install, only for the E911 / Wi-Fi calling address. Everything else (weather, timezone, nearby services, any other feature that wants location) gets approximate location only. This is the location privacy policy, also in §7.

**Naming (owner, 2026-11-26 23:52 EST):** Vyra HIVE is "the mind behind the system" (the local intelligence infrastructure). **Vyra** is the AI model that interacts with the user via text and/or audio (the voice). **Vyra Link** is the linking layer that connects health/IoT devices and feeds the health app (see `VYRA_LINK_HEALTH_RESEARCH.md`). **Vyra Sentinel** is the **working hands** — the system that gets help for the user in an emergency. Keep the four distinct: Link connects, HIVE thinks, Vyra speaks, Sentinel acts.

---

## 1. Executive summary — headline findings

1. **The escalation pattern is proven and standard.** Every major SOS system follows the same shape Sentinel should copy: alert the user loudly, give a short countdown to cancel, then act automatically. Apple (10 s alert + 30 s countdown for crash; ~1 min no-movement for fall), Pixel (60 s timer), Garmin (15 s), Samsung (60 s). Sentinel's flow is not novel — it is the same pattern, applied to health-sensor triggers instead of only falls and crashes.
2. **Contacting the emergency contact can be free and open source.** SMS and voice to a named person can be sent from a local system with FOSS components (FreeSWITCH/Asterisk + a SIP trunk, or a GSM modem with the user's own SIM, or Matrix/XMPP). The software is free; the *transport* (a SIM/carrier plan or a SIP trunk) is not free, but it is the user's existing phone service, not a new subscription.
3. **Automatically contacting emergency services (911/112) is the hard limit, and it cannot be done for free from a desktop.** A Linux desktop has no cellular radio. The paths that exist are: (a) relay to a linked smartphone and trigger the phone's native Emergency SOS / native dialer — this is the only genuinely free path, and it works because the phone, not the desktop, places the call; (b) a local GSM modem with a SIM — the call is a real cellular call, but the modem is hardware the user buys and the SIM needs a carrier (in the US a phone can call 911 without an active plan, but that is a property of the cellular network, not something Vyra provides); (c) a VoIP/SIP provider with E911 — this is a paid product (roughly $0.75–$1.50 per emergency-enabled number per month, plus steep charges for a 911 call from a number with no registered address). RapidSOS's NG911 Clearinghouse is free to *public-safety agencies*, not a free push API for a third-party OS. AML/ELS location sharing is built into Android/iOS and fires when the OS dials an emergency number — it is not an open API a Linux desktop can invoke. **Do not promise that Vyra Sentinel can call 911 for free from a desktop.** The honest design is: Sentinel escalates to the emergency contact for free, and reaches emergency services by relaying to the linked phone (free) or, as an optional paid path, a VoIP E911 trunk.
4. **Predictive health alerts are real, published, and baseline-relative — but they predict illness, not emergencies.** The strongest evidence is for infection onset: a resting heart rate rising more than 2 standard deviations above the person's own average for 3 of 5 days (Quer et al. 2020, 92,457 adults), HRV dropping 30–60% below a 30-day baseline, and the combination of raised resting HR + falling HRV + raised respiratory rate flagging infection days before symptoms (Mishra et al. 2020; WHOOP PLOS ONE 2020; JMIR 2024 prospective validation: 90% of PCR-confirmed COVID detected, but positive predictive value only 4–9% — most alerts are not a confirmed infection). SpO2 below 90% is clinical hypoxaemia and below 92% was highly predictive of hospital admission in a community study. These signals justify Tier 1/2 "notice and check-in" alerts. They do **not** justify an automatic 911 call on their own — a predictive alert is not an emergency, and an automatic emergency-services call on a predictive signal would be a false-alarm machine.
5. **Fall detection is the biggest gap, again.** The reliable fall detectors live in Apple Watch, Pixel Watch, Samsung Galaxy Watch and Garmin — all closed, and Garmin's only texts contacts. No open watch has a proven fall detector. Sentinel can build an accelerometer-based detector (rapid motion → impact → stillness), but it is new and unproven and must be labelled experimental. Until it exists and is tested, Sentinel's Tier 3 triggers are: a fall/impact event (when a detector exists), no response to a Tier 2 check-in, or a user-set glucose threshold.
6. **The regulatory line is the same as the health app's.** Sentinel is a wellbeing/escalation assistant, not a medical device, not a certified emergency system, and not a replacement for calling emergency services directly. It does not diagnose. It does not replace a PERS/monitoring-centre service (which costs $20–$55/month precisely because a trained human answers).
7. **The E911 address is the missing piece of the emergency-services path — and the location rules are now set.** A VoIP / Wi-Fi-calling 911 call cannot be routed to the right dispatch centre without a registered physical address: under FCC rules (47 CFR 9.11) an interconnected VoIP provider must obtain the customer's physical location before service starts and must offer a way to update it. The owner's rule is that the installer asks permission for a precise location once, at install, and uses it only to derive the closest physical address as the E911 / Wi-Fi calling address — never for tracking. Every other location request in the OS gets approximate location only (the Android 12 model: coarse ≈3 km vs precise ≈50 m). That address is what Sentinel speaks in its Stage 3 emergency call and texts in Stage 2 — and it is only as good as its last update: if the user moves and does not update it, responders go to the wrong address. A desktop has no GPS, so the install-time precise location must come from the user's own entry or a linked phone, not from the desktop's sensors. Full research in §7.

---

## 2. Existing SOS / MAYDAY systems — how they actually work

### 2.1 Comparison table

| System | Trigger | User alert + cancel window | Who is contacted, and how | Calls emergency services? | Needs |
|---|---|---|---|---|---|
| **Apple Emergency SOS** (iPhone / Watch) | Manual (hold side button) or automatic (Crash Detection, Fall Detection) | Crash: 10 s alert, then 30 s countdown with loud alarm. Fall: tap + alarm; auto-call if no movement for ~1 min. Cancel: tap End Call / "I'm OK" / press Digital Crown then Close. | Emergency services by voice call; then emergency contacts get a text with location (and location updates if you move). | **Yes** — direct voice call to the local number (911 / 112 / 999 / 000 by location). | Cellular or Wi-Fi (Watch); iPhone 14+ can use satellite. |
| **Pixel Personal Safety** (Android) | Manual (power button ×5) or automatic (Car Crash Detection) | Emergency SOS: 5 s countdown, then auto-call. Car crash: 60 s timer; say "Cancel" or slide "I'm OK" to stop; slide "Call 911" to call at once. Safety Check: 60 s countdown if you miss a scheduled check-in. | Emergency services by voice call (with an automated message + location via Android Emergency Location Service); emergency contacts get location + battery via Emergency Sharing. | **Yes** — voice call, plus an automated spoken message with location. | A SIM (crash detection requires one); location + activity + microphone permissions. |
| **Garmin Incident Detection / Assistance** | Automatic (incident during a recorded outdoor GPS activity) or manual (hold button) | 15 s countdown on current watches (30 s on Edge bike computers and older watches). Cancel on the watch/phone. | Emergency contacts only — automated **text + email** with name, LiveTrack link and GPS location. Up to 3 contacts. | **No.** Garmin states: "The Garmin Connect app does not contact emergency services on your behalf." (inReach models are the exception — see below.) | Paired phone with mobile data + Garmin Connect app running; phone must be carried. |
| **Samsung Galaxy Watch SOS / Hard fall detection** | Manual or automatic (hard fall) | Fall: 60 s alert window (vibration + max-volume alarm); cancel or swipe to send SOS at once. Can be set to call the emergency number automatically after 5 s. | Emergency contacts get an SOS message with GPS location + medical info; optionally the selected emergency number is called. Location updates every 30 min for 24 h after an SOS. | **Yes, if configured** — calls the selected emergency number (911/112). | Paired Android phone via Galaxy Wearable app; at least one emergency contact. |
| **Garmin inReach SOS** | Manual (SOS button on inReach-capable device) | User-triggered; no countdown (it is a deliberate press). | **Garmin Response** — a 24/7 international emergency coordination centre — which then contacts local responders. Two-way text with the centre. | **Yes, via the centre** — the centre dispatches local emergency services. | inReach-capable device + an **active inReach subscription** (paid) + satellite/cellular coverage. |
| **PERS / medical alert** (ADT, Medical Alert, etc.) | Manual (pendant/wristband button) or automatic (fall-detection pendant, +$10–11/mo) | The operator speaks to you through the base unit; you can tell them it was a false alarm. If you cannot communicate, they dispatch anyway. | A **trained operator** at a 24/7 monitoring centre, who assesses and dispatches EMS and/or notifies your contacts. | **Yes, via the operator** — the centre calls emergency services for you. | A base station + pendant; **$20–$55/month** monitoring fee; fall detection is a paid add-on. |

### 2.2 What the comparison teaches Sentinel

- **Every system has a countdown and a cancel.** The cancel window is 5 s (Pixel SOS), 15 s (Garmin), 30 s (Apple crash, after a 10 s alert), or 60 s (Pixel crash, Samsung fall). Sentinel should use a 60 s user window — the longest common window — because its triggers are health signals, not only impacts, and a false escalation to emergency services is worse than a 60 s delay.
- **Only systems with a cellular radio call emergency services directly.** Apple Watch (cellular), Pixel (SIM), Samsung (via phone), PERS (cellular base unit). Garmin — which has no cellular radio on most watches — can only text contacts. **This is the exact constraint Vyra OS faces on a desktop: no cellular radio, so no direct 911 call.** Garmin is the closest model for Sentinel's architecture (detect locally, message contacts, rely on the phone for the call).
- **The "contact" step and the "emergency services" step are separate, and the contact step comes first in practice.** Apple texts contacts *after* the emergency call ends. Garmin and Samsung message contacts *instead of* or *alongside* calling. Sentinel's owner-directed order — user, then emergency contact, then emergency services — matches the Garmin/Samsung pattern and is the right order for a health-triggered system, because the emergency contact can intervene (confirm, cancel, or call themselves) before the services step.
- **Location is always part of the message.** Every system sends GPS location with the alert. Sentinel must include location (from the desktop's configured address and/or the linked phone's GPS) in every contact and services message. A desktop has no GPS, so the location must come from the user's configured home address and, when available, the linked phone.
- **PERS is the only system with a human in the loop — and that is what you pay for.** The $20–$55/month buys a trained operator who makes a judgement call. Sentinel is explicitly free and open source, so it has no operator. That is a real capability gap to state honestly: Sentinel escalates to a *named person* (the emergency contact), not to a trained responder. The emergency contact is the human in the loop.

### 2.3 Sources for this section

- Apple Emergency SOS / Crash Detection / Fall Detection: https://www.simplymac.com/apple-watch/emergency-sos-apple-watch ; https://www.asurion.com/connect/tech-tips/emergency-sos-apple-watch/ ; https://www.macworld.com/article/2239434/how-to-tweak-your-emergency-sos-settings-to-match-your-intent.html ; https://www.rd.com/article/hidden-iphone-feature-car-crash/
- Garmin Incident Detection / Assistance: https://www.garmin.com/en-AU/blog/how-garmin-helps-you-run-with-peace-of-mind/ ; https://www8.garmin.com/manuals/webhelp/GUID-9D99A9D4-467A-4F1A-A0EA-023184FEA3DD/EN-US/GUID-64F677A5-03E0-453F-BFE3-E1B93D6FA3FC.html ; https://the5krunner.com/garmin-features/safety/incident-detection/ ; https://vitalitywatches.com/blogs/news/garmin-fall-detection
- Pixel Personal Safety / Car Crash Detection: https://support.google.com/pixelphone/answer/7055029 ; https://store.google.com/us/magazine/car-crash-detection ; https://www.androidpolice.com/pixel-personal-safety-app-explainer/ ; https://thedroidguy.com/pixel-car-crash-detection-1291998
- Samsung Galaxy Watch SOS / fall detection: https://www.samsung.com/us/support/answer/ANS10002904/ ; https://www.Slashgear.com/1754232/samsung-galaxy-watch-fall-detection-how-use/ ; https://techwiser.com/how-to-enable-fall-detection-on-samsung-galaxy-watch/
- PERS / medical alert: https://www.consumeraffairs.com/medical-alert-systems/medical-alert.html ; https://www.consumeraffairs.com/medical-alert-systems/adt.html ; https://www.unaliwear.com/senior-safety-101/medical-alert-systems-guide/ ; https://grandfolk.com/service/medical-alerts/ ; https://www.consumervoice.org/top-medical-alerts

---

## 3. Automated emergency contact — how to reach a named person, free and open source

The emergency contact is a *named person* the user configures (a family member, friend, carer). Reaching them automatically is the part of Sentinel that **can** be free and open source. The channels, in order of reliability for a non-technical contact:

### 3.1 SMS — the most reliable channel for a non-technical contact

A text message reaches any phone, needs no app on the recipient's side, and works when the recipient has no data. Three FOSS ways to send one:

| Path | How it works | What it needs | Truly free? |
|---|---|---|---|
| **Local GSM modem** (e.g. SIM800 / SIM7600 USB modem) | A USB cellular modem with a SIM, driven by **gammu** (GPLv2) or **smstools3** (GPLv2). Sentinel sends AT commands; the modem sends a real SMS over the cellular network. | A USB GSM modem (~$10–30 hardware) + a SIM. In the US a phone/modem can send SMS only with an active plan; 911 voice is the exception, not SMS. | **Software free; transport is the user's existing mobile plan.** No new subscription if the user already has a SIM. This is the only path where the *sending* is fully under the user's control. |
| **SIP/VoIP provider with SMS** (e.g. Twilio, Telnyx, Flowroute) | Sentinel (via FreeSWITCH/Asterisk or a simple HTTP call) asks the provider to send the SMS. | A provider account + a phone number + per-message charges (typically a few cents per SMS). | **No — paid.** The software is FOSS; the SMS itself is a paid carrier service. |
| **Matrix / XMPP message** | Sentinel posts to a Matrix room (Synapse, Apache 2.0) or sends an XMPP message. The contact reads it in Element/Conversations. | The contact must have the app installed and a Matrix/XMPP account. | **Software free**, but it only reaches contacts who already use Matrix/XMPP. It is not a substitute for SMS to a non-technical contact. |

**Recommendation:** SMS via a local GSM modem is the primary contact channel (it is the only one that reaches any phone with no app and no new account), with Matrix/XMPP as an optional second channel for contacts who use them. A VoIP-provider SMS is a fallback if the user has no modem — but it is paid, so it must be labelled as such.

### 3.2 Voice call to the emergency contact

A spoken automated message ("This is Vyra Sentinel. [Name] may need help. …") can be placed by:

- **FreeSWITCH** (MPL 1.1) or **Asterisk** (GPLv2) as the softswitch, with a SIP trunk to a provider (paid, per-minute) **or** a GSM modem (the modem places a real cellular voice call using the user's SIM — free apart from the user's plan).
- **Local text-to-speech** for the message: **Piper** (MIT) is a fast local neural TTS that runs on CPU. The message is generated locally, not by a cloud TTS service.
- **Local speech-to-text** if the contact speaks back: **faster-whisper** / **Whisper.cpp** (MIT) run locally. This lets the contact say "I'm on my way" or "cancel" and have Sentinel understand it — but a simple DTMF keypress ("press 1 to confirm, press 2 to cancel") is more reliable and needs no STT.

**Recommendation:** voice call via the GSM modem (same modem as SMS) with a pre-recorded/locally-synthesised message and DTMF confirmation. This is the same hardware as the SMS path, so one modem covers both channels.

### 3.3 Push / messaging apps (Matrix, Signal, XMPP)

- **Matrix** (Synapse server, Apache 2.0; Element client): self-hostable, has a real API, and can reach any contact who uses Matrix. Good as a second channel.
- **XMPP**: federated, open, many clients. Same caveat — the contact must use it.
- **Signal**: **not viable for automated sending.** Signal has no public bot/API for sending messages programmatically, and its terms do not permit automated bulk messaging. Do not plan a Signal channel.
- **WhatsApp**: proprietary, needs a business API account, paid. Not FOSS. Do not plan it as the free path.

**Recommendation:** offer Matrix as an opt-in second channel. Do not rely on it as the primary channel — SMS is the primary channel because it needs nothing on the recipient's side.

### 3.4 What is realistic on a Linux desktop with no cellular radio

The Vyra Link research established that a desktop has no cellular radio. So the desktop itself cannot send an SMS or place a cellular call. The realistic architectures are:

1. **USB GSM modem attached to the desktop** — the desktop gains a cellular radio through the modem. This is the cleanest self-contained path: the modem is a peripheral, like a keyboard. It needs a SIM (the user's own mobile plan or a cheap IoT SIM).
2. **Relay to a linked smartphone** — Sentinel sends a local-network message (or a Bluetooth message) to the user's phone, and the phone sends the SMS / places the call using its own radio and plan. This needs a small companion path on the phone (an app or a background service that can send SMS on request — on Android this is possible with the SEND_SMS permission; on iOS it is not possible for a third-party app to send SMS silently). This is free, but it depends on the phone being present, charged, and in range.
3. **VoIP/SIP trunk** — needs internet and a paid provider account. Not free.

**Recommendation:** design for (1) the GSM modem as the primary path and (2) the phone relay as the secondary path. Both are free apart from the user's existing mobile plan. Document that the phone-relay path is Android-only for silent SMS (iOS does not allow a third-party app to send SMS in the background).

---

## 4. Automated emergency services contact — the hardest part (be brutally honest)

### 4.1 What the emergency-services system actually is

- **911 (US/Canada), 112 (EU), 999 (UK), 000 (Australia)** are the numbers that route to a Public Safety Answering Point (PSAP) — a staffed dispatch centre. The call is a *voice call* on the telephone network. The dispatcher is a human. There is no general "emergency services API" that a third-party system can call for free.
- **NG911 (Next Generation 911)** is the US move from circuit-switched landline infrastructure to an IP-based system (NENA i3 architecture). It will eventually accept text, images and video, but it is a PSAP-side upgrade, not a new way for a device to place a call. A device still places a *call*; NG911 changes what the PSAP can receive.
- **RapidSOS NG911 Clearinghouse** is an IP-based data pipe that delivers a caller's location (and, in some integrations, health data) into the PSAP's existing software. It is **free to authorised 911 centres** (public-safety agencies). It is **not** a free push API for a third-party operating system. Apple (iOS 12+) and Google (Android ELS) integrate with it through partnerships. A new OS cannot simply push data into it without an integration agreement. Do not present RapidSOS as a free path for Sentinel.
- **AML (Advanced Mobile Location)** and **ELS (Android Emergency Location Service)** are the mechanisms by which a *phone* shares its location when it dials an emergency number. They are built into Android and iOS, triggered by the OS dialling an emergency number, and they send location to the PSAP (via the carrier or the RapidSOS clearinghouse). They are **not open APIs** a Linux desktop can invoke. The desktop cannot trigger AML/ELS; only the phone's own OS can, when the phone itself places the emergency call.
- **Text-to-911** exists in the US, but only where the local PSAP has deployed it. It is not universal. A text to 911 from a PSAP that does not support it will fail. Sentinel must not assume text-to-911 works everywhere.

### 4.2 The paths that exist, and what they actually cost

| Path | How it works | Free? | What it needs | Honest assessment |
|---|---|---|---|---|
| **A. Relay to the linked smartphone (native Emergency SOS)** | Sentinel alerts the linked phone (local network / Bluetooth). The phone triggers its own native Emergency SOS — the same mechanism as Apple Emergency SOS / Pixel Personal Safety — which places a real cellular 911/112 call with location (AML/ELS) and notifies contacts. | **Yes — free.** The call uses the phone's existing cellular plan, which the user already pays for. No new service. | A linked smartphone (Android or iPhone) that is present, charged, in coverage, and has Emergency SOS configured. A companion path on the phone to receive Sentinel's trigger (on Android, an app/service can place the call via the native dialer intent; on iOS, a third-party app cannot place a call silently — the user must confirm). | **This is the only genuinely free path to emergency services.** It is also the most reliable, because it uses the phone's own certified emergency-calling stack (including AML/ELS location). Its limit is that it depends on the phone being present and, on iOS, on the user confirming. |
| **B. Local GSM modem with a SIM** | A USB GSM modem (SIM800/SIM7600) attached to the desktop places a real cellular voice call to 911/112, playing a pre-recorded or TTS message with the user's name, address and the nature of the emergency. | **Software free; the call itself is free in the US** (in the US, a mobile device can call 911 without an active service plan — this is an FCC requirement on carriers, not something Vyra provides). Outside the US, rules vary; most countries allow emergency calls from a phone without a SIM, but a modem still needs a SIM to register on the network in many places. | A USB GSM modem (~$10–30) + a SIM. A local TTS voice (Piper) to speak the message. A registered callback number if the dispatcher needs to call back (a modem with a SIM has a number; a SIM-less modem may not). | **The best self-contained path.** The desktop gains its own cellular radio. The limit is hardware (the user must buy and attach a modem) and the fact that a dispatcher who needs to call back needs a number that reaches the user — the modem's number, or the user's phone. A spoken automated message to a dispatcher is also less effective than a live human voice; the message must be short, clear, and repeat. |
| **C. VoIP/SIP provider with E911** | Sentinel (FreeSWITCH/Asterisk) places a SIP call to 911 through a provider that offers E911 (Twilio, Telnyx, Flowroute, Bandwidth, Vonage). The provider routes the call to the correct PSAP and attaches the registered dispatchable location (Kari's Law / RAY BAUM'S Act require a validated street address + floor/suite/room). | **No — paid.** Indicative pricing from published rate cards (Aug 2026): Twilio ~$0.75 per emergency-enabled number per month, plus ~$75 for a 911 call from a number with no registered address. Flowroute ~$1.50 per month per E911-enabled telephone number. These are provider charges, not government fines. | A provider account, a phone number, a registered dispatchable location (the user's home address), and internet connectivity. The user must keep the registered address current — if they move and do not update it, the PSAP gets the wrong address. | **The only path that works from a desktop with no cellular hardware and no phone present.** But it is a paid subscription, it needs internet (which may be down in an emergency), and the location is a *registered address*, not live GPS. It is the fallback path, not the free path. It must be labelled as a paid optional component. |
| **D. RapidSOS / NG911 data push** | Sentinel pushes location + health data into the RapidSOS NG911 Clearinghouse, which delivers it to the PSAP. | **No — not available to a third-party OS without an integration agreement.** The clearinghouse is free to PSAPs; the device-side integration is a partnership. | An integration agreement with RapidSOS and a PSAP that uses the clearinghouse. | **Not a viable path for Sentinel as an independent open-source project.** Do not plan on it. Note it as a future possibility if Vyra OS ever partners with a public-safety data provider. |
| **E. A monitoring centre (PERS model)** | Sentinel contacts a staffed 24/7 monitoring centre, whose operator assesses and dispatches EMS. | **No — $20–$55/month.** | A monitoring-centre subscription. | **Not free, so it is out of scope for Sentinel's free/open-source requirement.** It is the model Sentinel is *replacing* with automation + the emergency contact. State it as the paid alternative, not as a Sentinel component. |

### 4.3 What information can be sent automatically

- **Voice call (any path):** a short spoken message — the user's name, that this is an automated medical alert from Vyra Sentinel, the nature of the emergency (fall detected / no response to a health check / SpO2 below threshold), the user's address, and a callback number. The message should repeat (e.g. three times) and the dispatcher should be able to press a key or speak to stay on the line. Keep it under ~30 seconds per repetition.
- **Location:** from the phone's GPS (path A, via AML/ELS — the most accurate), from the modem's cell-tower location (path B, coarse), or from the registered dispatchable address (path C, a fixed address, not live GPS). A desktop has no GPS, so Sentinel's own location is the user's configured home address — the E911 address set at install under the owner's E911 location rule (§7) — unless a linked phone provides live GPS.
- **Medical info:** the user's pre-configured medical info (conditions, allergies, medications, blood type, emergency contacts) — the same fields Apple, Pixel and Samsung let the user enter. This is user-entered, stored locally, and read aloud / sent with the alert. It is not pulled from a health record.
- **What cannot be sent:** a live data feed to the PSAP (that is what RapidSOS does, and it is not available to Sentinel), a text message to 911 (only where the PSAP supports text-to-911), or a guarantee that the dispatcher will act on an automated call (a dispatcher may treat an automated call with no live voice as a lower priority or a possible false alarm — this is a real operational risk to state).

### 4.4 The international picture

- **112** is the single European emergency number (works in all EU member states, and from any phone even without a SIM in most countries). **999** is the UK number (112 also works in the UK). **000** is Australia. **911** is US/Canada. Sentinel must dial the correct number for the user's configured country, and the user must be able to change it.
- Emergency-calling rules (whether a SIM-less call works, whether location is shared) vary by country. The US FCC requires carriers to connect 911 calls even from phones without an active plan. The EU's AML is deployed in many member states. Do not assume US rules apply everywhere.
- The VoIP E911 path (C) is US-centric; equivalent emergency-calling obligations for VoIP exist in the EU (the European Electronic Communications Code requires access to emergency services from VoIP), but the provider and pricing picture differs by country. Treat path C as US-first and verify per country before promising it elsewhere.

### 4.5 The honest bottom line on emergency services

**Vyra Sentinel cannot call emergency services for free from a desktop, on its own.** That is the single most important honest statement in this report. The free paths both depend on a device that already has a cellular radio and a plan — the user's linked smartphone (path A) or a USB GSM modem with a SIM (path B). The paid path (C) is VoIP E911, which costs roughly $1–2/month plus per-call charges and needs internet. Any design, document or message that says "Sentinel calls 911 for free" without naming the phone or the modem is misleading. The correct statement is: **"Sentinel alerts you, then your emergency contact, then — through your linked phone or a cellular modem — emergency services."**

### 4.6 Sources for this section

- NG911 / RapidSOS / AML: https://www.route-fifty.com/management/2018/06/ng911-are-we-there-yet/298566/ ; https://www.smithsonianmag.com/innovation/harvard-students-app-could-bring-911-into-the-future-180955339/ ; http://RVA.Gov/index.php/mayors-office/news/richmond911-using-new-service-help-locate-911-calls-mobile-devices ; https://crtc.gc.ca/public/cisc/es/ESCO0576a.pdf
- VoIP E911 / Kari's Law / RAY BAUM'S Act / pricing: https://docs.fcc.gov/public/attachments/DA-20-431A1_Rcd.pdf ; https://www.telecomauditguide.com/enterprise-e911-compliance-checklist ; https://www.syntaqx.com/books/hosting-and-cloud/telecom-duties ; https://support.bcmone.com/flowroute-support/docs/how-do-karis-law-and-ray-baums-act-affect-voip-providers
- Pixel Emergency Location Service: https://support.google.com/pixelphone/answer/7055029

---

## 5. Predictive health alerts — industry-leading research data weighed against the user's baseline

### 5.1 The principle: the baseline is personal, not a population number

The single most important finding in the wearable-health literature is that **a person's own baseline matters more than a population range**. A resting heart rate of 62 bpm is inside the textbook "normal" 60–100 bpm range — but if that person's own resting rate normally sits at 48 bpm, a rise to 62 means their body is working substantially harder than usual. Fourteen nights of a person's own data makes the population range irrelevant. This is the principle Sentinel's predictive alerts must follow: **every threshold is a deviation from the person's own rolling baseline, not a fixed population cut-off.**

**How to establish a baseline:** a rolling 14–30 day personal baseline for each metric (resting heart rate, HRV, respiratory rate, SpO2, sleep duration, activity). The wearable literature uses 14 nights as a practical minimum and 30 days for a stable baseline. The baseline is a mean and a standard deviation for each metric, computed from the person's own data. A new reading is compared to that baseline in standard deviations, not in absolute units.

**How to detect a meaningful deviation without false alarms:** use the published threshold that has been validated in the literature — a rise of **more than 2 standard deviations above the person's own average, sustained for at least 3 readings in 5 days** (Quer et al. 2020). A single high reading is noise; a sustained deviation is a signal. Combine metrics: a single metric moving is weak evidence; three metrics moving together (resting HR up + HRV down + respiratory rate up) is strong evidence. This is the "triad" pattern the research supports.

### 5.2 Resting heart rate — the strongest single signal

| Finding | Source |
|---|---|
| Median weekly fluctuation in resting heart rate is only **~3 bpm** in a large wearable cohort — so a rise of 10+ bpm is genuinely unusual. | Quer et al. 2020, *PLOS ONE* — 92,457 adults, median 320 days of wear. |
| An "unusual episode" is a rise of **>2 SD above the person's own average, for ≥3 readings in 5 days**. 20% of people had at least one week with a swing of ≥10 bpm. | Quer et al. 2020. |
| In 81% of confirmed COVID-19 cases, smartwatch data (heart rate, steps, sleep) changed; **63% could have been flagged before symptoms**, with a median lead time of **4 days** and a median resting-HR rise of **7 bpm** at onset. A real-time algorithm detected 62.5% of cases on or before symptom onset. | Mishra et al. 2020, *Nature Biomedical Engineering* — 5,262 smartwatch users. |
| Adding the share of people with a raised resting heart rate and longer sleep improved flu-like-illness prediction in all five US states studied; final models correlated **0.84–0.97** with CDC figures. | Radin et al. 2020, *Lancet Digital Health* — 47,249 Fitbit users. |
| Respiration rate and heart rate are typically raised by illness while HRV falls. | Natarajan et al. 2020, *npj Digital Medicine* — 2,745 people with COVID-19. |
| After COVID-19, resting heart rate took on average **79 days** to return to baseline; **13.7%** stayed >5 bpm above baseline for over 133 days. | Radin et al. 2021, *JAMA Network Open*. |
| Each +10 bpm of resting heart rate is associated with ~9–17% higher all-cause mortality (pooled across 87 studies, ~17% per 10 bpm; an earlier 46-study analysis of ~1.2M people put it at ~9%). People above 80 bpm had ~45% higher mortality than the lowest group. A rise of >15 bpm over ~a decade was associated with higher mortality than a steady rate. | Meta-analyses summarised in Healthspanner (2026); Hamill PhD thesis, University of Glasgow (2016): +5 bpm baseline HR → 7.9% higher all-cause death and 8.0% higher cardiovascular death; +5 bpm time-updated HR → 12.8% and 10.9% respectively. |
| Each +1 bpm of resting heart rate was associated with a 4% greater adjusted relative risk of incident heart failure. | MESA (Multi-Ethnic Study of Atherosclerosis), *JACC* 2014. |

**What this means for Sentinel:** resting heart rate is the single most useful predictive metric. The alert rule is: **resting HR >2 SD above the person's 14–30 day baseline, sustained for ≥3 mornings in 5 days → Tier 1 notice.** A rise of 10+ bpm sustained over 2 mornings is the practical Tier 1 trigger the Vyra Link research already proposed. A single morning's rise is not an alert.

### 5.3 Heart rate variability (HRV) — the earliest mover

| Finding | Source |
|---|---|
| HRV falls when the body fights an infection (sympathetic dominance, parasympathetic withdrawal). A drop in HRV against the person's own baseline indicates the body is working rather than recovering. | WHOOP research summary; Parpa et al. 2025, *Scientific Reports*. |
| An algorithm using intraindividual (own-baseline) changes in nighttime respiratory rate identified **20% of COVID-19 positive individuals in the 2 days before symptoms** and **80% by the third day of symptoms**. | WHOOP / CQUniversity, *PLOS ONE*, 10 Dec 2020 — 271 members. |
| A 2024 prospective validation in 470 healthcare workers wearing consumer wearables detected **90% of PCR-confirmed COVID-19 cases and 79% of respiratory virus infections**, with alerts within 8 days before a positive test, at a false-positive rate of 2% per prediction day. **But the positive predictive value was only 4–9%** — most alerts do not correspond to a confirmed infection. Wearables cannot distinguish one pathogen from another, or an infection from any other source of physiological stress. | *JMIR Formative Research*, 2024. |
| LnRMSSD was significantly lower **2 days and 1 day before** a positive COVID-19 test, and during the first 4 days after. RMSSD was significantly lower during the first 4 days after a positive test, while resting HR was significantly higher on days 1–2 after. | Parpa et al. 2025, *Scientific Reports* — 7 elite female soccer players, 30+ days of baseline. |
| Meta-analysis: HRV reduction is associated with COVID-19 onset and worsening. The decrease in SDNN was 3.25 ms and in RMSSD was 1.24 ms versus healthy individuals. Low HRV is associated with onset, worsening, and mortality. | *J Med Internet Res* 2023;25:e47112 — systematic review + meta-analysis. |
| The "pre-illness dip": in an oncoming infection, HRV typically plummets **30–60% below the rolling 30-day baseline**, while resting HR and respiratory rate climb and skin temperature rises. This pattern gives up to **~24 hours' warning before a fever spikes**. A single metric moving is weak; the triad (HRV down + RHR up + temperature up) is the signal. | Sleep Data / wearable research summaries (2026). |

**What this means for Sentinel:** HRV is the earliest-moving signal, but it is also the noisiest — it falls with poor sleep, alcohol, overtraining and stress, not only illness. The alert rule is: **HRV (RMSSD) 30%+ below the person's 30-day baseline, combined with a resting-HR rise, → Tier 1 notice. HRV drop alone → no alert (too noisy).** The low positive predictive value (4–9% in the JMIR 2024 study) is the reason Sentinel's predictive alerts are Tier 1/2 (notice and check-in), never Tier 3 (automatic emergency-services contact). A predictive alert is not an emergency.

### 5.4 Blood oxygen (SpO2) — the hard threshold

| Finding | Source |
|---|---|
| Normal SpO2 at sea level is **95–100%**. Below 95% is below normal and warrants attention. **Below 90% is clinical hypoxaemia** and requires medical evaluation. Below 90%, the oxygen–haemoglobin curve steepens dramatically, so further decline can be precipitous. | Standard clinical ranges; Adarna (2026) summary of the dissociation curve. |
| A reduction in SpO2 to **≤92% was highly predictive of hospital admission** in a community COVID-19 study. Mean maximum reduction was 2.8%; 22% of participants dropped to ≤94%, and the three who dropped to ≤92% were all admitted. | Prospective open-label community oximetry study, UK GP practice, May–Nov 2020 (medRxiv). |
| An **O2Sat threshold of 91%** alerted for intervention in a skilled-nursing-facility study. Continuous wearable oximetry captured hypoxic events below 91% **nine times as often** as routine intermittent pulse oximetry. In the patient who died, wide SpO2 fluctuations (65–95%) were visible two weeks before death and were not caught by spot checks. | Feasibility study, SNFs, NCT04548895 (medRxiv). |
| Wearable finger-worn pulse oximeters detected hypoxaemia (SaO2 <90%) with **sensitivity ≥0.87 and specificity ≥0.80**, comparable to a hospital pulse oximeter — but motion degrades accuracy (RMSE >4% during tapping/rubbing/using a tablet). | *J Med Internet Res* 2022;24(2):e28890 — diagnostic accuracy study, 33 participants. |

**What this means for Sentinel:** SpO2 has the clearest hard threshold of any metric. The alert rule is: **SpO2 below 92% sustained for several minutes while at rest → Tier 2 check-in. SpO2 below 90% sustained → Tier 2 with a shorter window, and if combined with no response, Tier 3.** A single low reading during movement is not an alert (motion degrades wrist/finger oximetry). SpO2 is the one predictive metric that can justify a Tier 2 escalation on its own, because the clinical threshold is sharp and the consequence of missing it is high.

### 5.5 Fall detection — the accelerometer signature

The published fall signature is consistent across Apple, Samsung, Garmin and the research literature: **rapid downward motion / change in velocity → sharp impact (high acceleration spike) → stillness (no movement after impact).** The algorithm must distinguish this from vigorous daily movement (running up stairs, flopping onto a couch, jumping). Apple, Samsung and Garmin all use a stillness check after the impact, then a countdown, then escalation. The open-source fall-detection work (Edge Impulse + TensorFlow Lite on a microcontroller; the FallGaurd app) uses the same threshold-based heuristic with a grace period.

**What this means for Sentinel:** the fall trigger is **impact + stillness**, not impact alone. The stillness window is the discriminator. Sentinel's fall detector (when built) must implement impact detection + a stillness check + a user-confirmation window before any escalation. Until a local fall detector is built and tested, Sentinel has no fall trigger — this is the gap the Vyra Link research already identified, and it remains open.

### 5.6 Sleep + activity combined signals

- **Sleep:** short/fragmented sleep degrades every other signal. A sudden change (sleep under 4 hours when the baseline is 7+ hours) is a Tier 1 signal. Sleep *hours* are reliable from a watch/band; sleep *stages* are not accurately measured by consumer devices and should not be used as an alert input.
- **Activity collapse:** a normally active person suddenly inactive (steps below 20% of their normal daily activity) is a strong safety signal — and it also confirms the device is being worn. Combined with an elevated resting HR and a HRV drop, it is a Tier 2 signal.
- **Combined signals are the rule:** no single metric triggers Tier 2 on its own except sustained SpO2 <90% and a confirmed fall. Everything else requires a combination or a sustained deviation. This is how Sentinel avoids the false-alarm problem that the JMIR 2024 study quantified (positive predictive value 4–9% for single-signal infection alerts).

### 5.7 What consumer sensors can and cannot predict (honest limits)

- **They can:** flag that something is changing in the body days before symptoms (infection onset), track recovery, and catch a sustained SpO2 drop or a fall. The evidence for infection-onset detection is the strongest in the literature.
- **They cannot:** diagnose a specific illness, distinguish one pathogen from another, distinguish infection from overtraining/stress/alcohol/poor sleep, or predict a cardiac event in a specific individual. The mortality associations (resting HR and death) are population-level risk markers, not individual predictions.
- **They must not:** be presented as a medical device, a diagnostic tool, or a substitute for a clinician. Every predictive alert must be phrased as "something has changed — consider checking in with a clinician", not as a diagnosis.

### 5.8 Sources for this section

- Resting heart rate: https://healthspanner.org/foundations/resting-heart-rate/ ; https://theses.gla.ac.uk/7830/ ; https://www.escapethematrix.app/guides/why-is-my-resting-heart-rate-going-up/ ; https://www.longevitybenchmark.com/wearables/why-is-my-resting-heart-rate-increasing/ ; http://scholars.houstonmethodist.org/en/publications/resting-heart-rate-as-predictor-for-left-ventricular-dysfunction-/
- HRV: https://www.whoop.com/us/en/thelocker/can-wearables-detect-illness-early/ ; https://knowledge.lancashire.ac.uk/id/eprint/56269/1/56269%20Parpa%20et%20al.%20VOR.pdf ; https://sleepdataco.com/metrics/hrv-heart-rate/predicting-fever-hrv-dip/ ; https://www.jmir.org/2023/1/e47112/
- SpO2: https://www.medrxiv.org/node/500303 ; https://www.medrxiv.org/cgi/content/short/2021.01.03.21249168 ; https://lacuna.dev.tiptreesystems.com/pdf/art_ab488e01b0f94f02a65a1aa643ebd531 ; https://adarna.us/articles/spo2

---

## 6. The escalation flow + cancellation (the core design)

### 6.1 Design principles

1. **The user is always told first, and always gets a chance to stop it.** No escalation step happens without the user having been alerted and given a cancel window.
2. **The emergency contact is the human in the loop.** Because Sentinel has no monitoring centre, the named emergency contact is the person who makes a judgement call. They can confirm, cancel, or call emergency services themselves.
3. **Predictive alerts never call emergency services directly.** A predictive alert (resting HR up, HRV down, SpO2 drifting) is Tier 1/2 only. Only a confirmed acute event (fall + stillness, no response to a check-in, or a user-set critical threshold such as glucose) reaches Tier 3, and Tier 3 still gives the user and the contact a chance to stop it.
4. **Silence is not an emergency.** If the device is off, unworn, out of range, or out of battery, that is "no data", never an alert. Every escalation requires positive evidence (a reading, an impact, a missed check-in while the device is confirmed worn and connected).
5. **Every step is logged locally.** The escalation, the cancellations, and the outcomes are written to a local audit log (in HIVE's audit log) so the user can review what happened and why.

### 6.2 The proposed flow

```
TRIGGER
  (a predictive alert from HIVE — e.g. resting HR >2 SD above baseline
   for 3 mornings, or HRV down 30%+ with RHR up, or SpO2 <92% sustained;
   OR a fall/impact event; OR a user-set critical threshold, e.g. glucose)
        │
        ▼
STAGE 0 — DETECT & CONFIRM (local, seconds)
  HIVE confirms the signal is real, not a single noisy reading:
  - sustained deviation (≥3 readings in 5 days for RHR; minutes for SpO2)
  - device confirmed worn + connected + charged (not "no data")
  - if the signal does not confirm, log it and stop — no alert.
        │
        ▼
STAGE 1 — ALERT THE USER (60-second cancel window)
  Vyra (voice + on-screen) tells the user plainly what was noticed:
  "Your resting heart rate has been higher than usual for three mornings,
   and your oxygen was below 92% for several minutes. Are you okay?"
  - A loud, clear on-screen alert + a spoken message + (if configured) a
    sound/vibration on the linked watch/phone.
  - The user can stop it at any time in this window by:
    • tapping/clicking "I'm OK" on screen, OR
    • saying "I'm OK" / "Cancel" to Vyra (voice), OR
    • pressing a configured key/button.
  - If the user responds "I'm OK" → the escalation stops, the event is
    logged, and (if it was a Tier 2 signal) Vyra notes it and watches for
    recurrence. No contact is messaged. No services are called.
  - If the user does not respond within 60 seconds → go to Stage 2.
  (60 s is the longest common cancel window in the researched systems:
   Pixel crash 60 s, Samsung fall 60 s. Apple crash is 10 s + 30 s;
   Garmin is 15 s. Sentinel uses 60 s because its triggers include
   health signals, where a false escalation is costly.)
        │
        ▼
STAGE 2 — CONTACT THE EMERGENCY CONTACT (60-second window for them)
  Sentinel sends, automatically, to the user's configured emergency
  contact(s) — in this order, all at once:
  1. SMS (via the GSM modem, or via the linked phone relay) with:
     "[Name] — Vyra Sentinel alert. [Name] may need help. [What was
     detected, in plain language.] Last known location: [address / GPS].
     Reply 1 if you are on your way, 2 to cancel, or call [Name] now."
  2. A voice call (via the GSM modem / phone relay) with the same message
     spoken by local TTS (Piper), offering DTMF: "Press 1 to confirm you
     are on your way. Press 2 to cancel this alert."
  3. Optionally, a Matrix/XMPP message to the same contact if configured.
  - The contact has 60 seconds from the message/call to respond.
  - If the contact replies "1" / presses 1 / calls the user → the
    escalation pauses (the contact is handling it) and Sentinel tells the
    user "Your emergency contact has been notified and is on their way."
    It does NOT proceed to Stage 3 unless the contact asks it to, or
    unless a further no-response window elapses with no contact action.
  - If the contact replies "2" / presses 2 (cancel) → the escalation
    stops entirely, the event is logged, and the user is told.
  - If the contact does not respond within 60 seconds → go to Stage 3.
  - If the contact's phone is unreachable (SMS undelivered, call unanswered),
    Sentinel logs that and still proceeds to Stage 3 after the window —
    the contact being unreachable is itself a reason to escalate, not a
    reason to stop.
        │
        ▼
STAGE 3 — CONTACT EMERGENCY SERVICES (the last step)
  Only reached if the user did not respond in Stage 1 AND the emergency
  contact did not respond (or could not be reached) in Stage 2.
  Sentinel places the call by the configured path, in this priority order:
  1. Linked smartphone native Emergency SOS (free, preferred) — Sentinel
     triggers the phone's own Emergency SOS, which places a real cellular
     911/112 call with location (AML/ELS) and notifies contacts.
  2. GSM modem (free apart from the user's plan) — the modem dials the
     configured emergency number and plays a short spoken message, repeated
     three times: "This is an automated medical alert from Vyra Sentinel.
     [Name] may need emergency help. [What was detected.] Address:
     [address]. Callback number: [number]." The dispatcher can stay on
     the line; the message repeats until the call ends.
  3. VoIP/SIP E911 trunk (paid, optional) — only if the user has
     configured and paid for it. Same spoken message; the registered
     dispatchable address is sent with the call (the E911 address from
     §7 — the provider requires it before service starts, and it must
     be kept current).
  - During the services call, Sentinel keeps trying to reach the user
    (on-screen + voice) so that if the user becomes responsive they can
    speak to the dispatcher directly or cancel.
  - After the call, Sentinel sends a final message to the emergency
    contact: "Emergency services have been contacted for [Name]. Last
    known location: [address / GPS]."
  - The entire escalation (trigger, Stage 1 outcome, Stage 2 outcome,
    Stage 3 call) is written to the local audit log.
```

**Where the address in the messages comes from:** the "[address / GPS]" in the Stage 2 SMS and the "Address: [address]" in the Stage 3 spoken message is the **E911 address** set at install under the owner's E911 location rule (§7) — the registered dispatchable address. If a linked phone is present and provides live GPS, the live location is used instead and the registered address is the fallback. If no E911 address was ever set, Sentinel says so in the message ("no registered address on file") and the dispatcher must rely on the phone/carrier location. Sentinel never invents an address.

### 6.3 Timings summary

| Stage | What happens | Cancel window | Who can stop it |
|---|---|---|---|
| Stage 0 — Detect & confirm | HIVE confirms a sustained, real signal | — (no alert yet) | — (nothing to stop; a non-confirming signal is logged and dropped) |
| Stage 1 — Alert the user | Vyra tells the user (screen + voice) | **60 seconds** | The user ("I'm OK" on screen / by voice / by key) |
| Stage 2 — Contact the emergency contact | SMS + voice call + optional Matrix/XMPP to the contact | **60 seconds** | The emergency contact (reply "2" / press 2 / call the user) |
| Stage 3 — Contact emergency services | Call via phone relay / GSM modem / VoIP E911 | The user can still speak to the dispatcher or cancel during the call | The user (by speaking) or the dispatcher (who can close the call) |

Total time from trigger to an emergency-services call, if nobody responds: ~2 minutes (60 s + 60 s) plus the call setup time. This is deliberately slower than a manual SOS (which is instant) because Sentinel's triggers include predictive health signals, where a false alarm to emergency services is a serious harm. The 2-minute total is comparable to the researched systems' automatic paths (Apple crash: 10 s + 30 s = 40 s; Pixel crash: 60 s; Samsung fall: 60 s) with an extra contact step, which is the owner's directed order.

### 6.4 What happens if the user is unresponsive at each stage

- **Stage 1, user unresponsive:** proceed to Stage 2 (contact the emergency contact). Unresponsiveness at this stage is *expected* — it is the reason the system exists.
- **Stage 2, contact unresponsive:** proceed to Stage 3 (emergency services). The contact being unreachable is a reason to escalate, not to stop.
- **Stage 3, user becomes responsive during the call:** the user can speak to the dispatcher directly, or tell Sentinel to cancel (which ends the automated message but leaves the call connected so the dispatcher can confirm with the user — Sentinel never hangs up on a dispatcher).

### 6.5 "No data" handling

- Device off / unworn / out of range / out of battery → **no data, no alert.** Sentinel shows "no data — device not connected" and does not escalate. This is a hard rule.
- A *gap* in data (e.g. the watch was charging overnight) is not a signal. Only data that is actually present can trigger an alert.
- Battery level (BLE Battery Service `0x180F`) and connection state are part of every safety decision. If the device does not report a value, show "unknown" — never fabricate it.

### 6.6 The regulatory / safety line

- Sentinel is a **wellbeing and escalation assistant**, not a medical device, not a certified emergency system, and not a replacement for calling emergency services directly. It is not FDA-cleared or CE-marked as a medical device and must not be presented as one.
- It does not diagnose, treat, or recommend treatment. Its predictive alerts are phrased as "something has changed — consider checking in with a clinician", not as a diagnosis.
- It does not replace a PERS/monitoring-centre service. A PERS has a trained human operator; Sentinel has an automated escalation to a named person. That difference must be stated to the user.
- **False-alarm responsibility:** an automated call to emergency services that turns out to be a false alarm can waste dispatcher time and, in some jurisdictions, attract a charge or a penalty for repeated false alarms. Sentinel's design (two cancel windows, sustained-signal confirmation, no predictive alert reaching Stage 3 on its own) is specifically to minimise this. The user must be told, in the setup flow, that false alarms are possible and that they should cancel promptly if they are fine.
- **Liability and testing:** Sentinel must be tested in a way that does not place real emergency calls. Testing must use a test number / a simulated PSAP, never a live 911/112 call. The setup flow must include a clearly-labelled test mode.

---

## 7. E911 location rule + location privacy policy

*Owner additions 2026-11-27 00:08 and 00:09 EST. This section is the research basis for both rules: the install-time precise-location permission that produces the E911 address, and the approximate-by-default policy for everything else.*

### 7.1 The two rules, as the owner stated them

- **E911 location rule:** during OS installation, the installer requests the user's permission to allow their **precise location**. That location is used ONLY for location services — to approximate the closest physical address, and use that address as the **E911 address** (the registered address for Enhanced 911 emergency dispatch) or the default Wi-Fi calling address. It is **NOT used for tracking or any other purpose.**
- **Location privacy rule:** most OTHER location requests get **approximate location only**. Precise location is the exception: requested only at install, only for the E911 / Wi-Fi calling address. Everything else (weather, timezone, nearby services, any other feature that wants location) gets approximate location only.

### 7.2 How E911 addresses work — and why a VoIP / Wi-Fi-calling system needs one

A traditional landline is tied to a fixed physical address, so the dispatcher always knows where the call comes from. A mobile phone is located by the network (cell towers, then GPS). An internet call has neither: a VoIP or Wi-Fi call can originate from anywhere, so the network cannot tell where the caller is. The industry's answer is a **registered address** — a physical street address the user supplies in advance, which the provider attaches to the call.

- **The legal requirement (US).** Under FCC rules, an interconnected VoIP provider must supply E911 service as a condition of providing service (47 CFR 9.11). Before activating a new customer, the provider **must obtain the physical location at which the service will first be used** — the Registered Location — and must provide the customer one or more methods of updating it, including at least one option that uses only the equipment needed to access the service (47 CFR 9.11(a)(4)). With every 911 call the provider must transmit the caller's number (ANI) and the Registered Location to the PSAP that serves that location, and the Registered Location must be available to the PSAP from the automatic location information (ALI) database (47 CFR 9.11(a)(2)).
- **Dispatchable location.** For fixed services, and for non-fixed services where technically feasible, the provider must supply an **automated dispatchable location** with each 911 call (47 CFR 9.12). A dispatchable location is a validated street address **plus** the additional information a responder needs to find the caller inside a building — floor, suite, room (this is the Kari's Law / RAY BAUM'S Act requirement). A street address alone is not enough for a multi-unit building; the unit detail matters, and no geocoder can supply it (see §7.3).
- **Wi-Fi calling is the same mechanism.** When a user enables Wi-Fi calling, the carrier requires an E911 address — the primary street address where the service will be used. T-Mobile's terms, for example, state that the user must provide the primary street address when first enabling Wi-Fi Calling, that T-Mobile may transmit the E911 Registered Address to the 911 Communications Center that answers the call, and that the user agrees to update the address if they plan to use Wi-Fi Calling at a different location. If a cellular connection is available, the phone should try the 911 call over cellular first (better location accuracy); the registered address is what the dispatcher sees when the call goes over Wi-Fi.
- **The failure mode is staleness, not absence.** The registered address **does not auto-update**. If the user registered a home address, travelled to a hotel, and called 911 over the hotel Wi-Fi, the dispatcher would see the home address by default. This is the single most dangerous property of the whole mechanism, and it is why §7.6 (re-confirmation) exists. A stale E911 address is worse than no address in one specific way: it sends responders to a definite wrong place with confidence, instead of to an unknown place.
- **International note.** The registered-address model is US-centric (FCC rules). In the EU, the European Electronic Communications Code requires access to emergency services and emergency caller location, and AML (Advanced Mobile Location) is deployed in many member states — the phone's live location is the primary mechanism there, and a registered address is a fallback, not the norm. The VoIP E911 path (§4.2, path C) is US-first; verify per country before promising it elsewhere. Sentinel's phone-relay path (live AML/ELS location from the phone) is the mechanism that works internationally; the registered address is the fixed fallback for the VoIP path and for the spoken message.

### 7.3 From a precise location to the closest physical address (reverse geocoding)

A precise location is a pair of coordinates (latitude/longitude). An E911 address is a street address. Turning the first into the second is **reverse geocoding**, and it is an approximation, not a measurement:

- **How it works.** A reverse geocoder takes a coordinate and returns the address of the nearest suitable mapped object. The standard open-source tool is **Nominatim** (GPLv3+, built on OpenStreetMap data, ODbL 1.0). Its own documentation is explicit: the reverse API "does not exactly compute the address for the coordinate it receives. It works by finding the closest suitable OSM object and returning its address information." In dense areas the closest object can belong to a completely different street, and small unnamed paths are not in the index at all.
- **What this means for Sentinel.** A reverse-geocoded address is a *suggestion*, never a fact. The installer must show the derived address to the user and require them to **confirm or correct it** before it becomes the E911 address. It must never be silently accepted. The user must also be able to add the unit detail (apartment, floor, suite, room) by hand — reverse geocoding cannot know it, and the dispatchable-location rules require it.
- **The privacy cost of an online geocoder.** The public Nominatim service (nominatim.openstreetmap.org) is rate-limited to about 1 request per second and its usage policy forbids bulk or periodic geocoding — but the deeper issue for Sentinel is privacy: using it means sending the user's precise coordinate to OpenStreetMap's servers. That contradicts the spirit of the owner's rule (the location is not for tracking or any other purpose) unless the user explicitly consents to that one lookup. The preferred paths, in order: (1) the user types the address directly (no coordinate ever leaves the device — and this is the most reliable path anyway); (2) a **self-hosted** Nominatim instance with a regional OpenStreetMap extract (the data and the lookup stay on the device — but a regional extract import is large and its size against the ISO budget is unverified; see §7.8); (3) the public Nominatim API for a single one-off lookup, only with explicit consent and a plain-language explanation of what is sent. Path (1) should be the default the installer offers first.
- **The honest gap: a desktop has no GPS.** This is the most important limit in this section. A desktop computer cannot sense a precise location on its own — it has no GPS receiver. So where does the install-time "precise location" actually come from? The realistic sources are: (a) the user typing their address (primary — most reliable, no sensor needed); (b) a **linked phone's GPS**, supplied once via Vyra Link (the phone has the GPS; the desktop does not — this path is not built yet); (c) Wi-Fi positioning (inferring location from nearby access points) — but there is **no verified free/open path** for this: Mozilla Location Service has shut down, and Google's Geolocation API is proprietary and needs an API key; (d) IP geolocation, which is **coarse** (city-level) and is approximate location, not precise — it cannot produce an E911 street address. So the install-time precise-location permission is, in practice, a **consent record plus a phone-assisted or user-entered path** — not a sensor reading on the desktop. The installer must be honest about this: it asks permission, then offers the user the address (typed, or suggested from the phone) to confirm. It must not pretend the desktop "knows" where it is.

### 7.4 The privacy boundary — what is stored, what is not, who receives it

The owner's rule draws a hard line: the precise location is used for one purpose and nothing else. The boundary, as a design:

| Item | Rule |
|---|---|
| **The coordinate itself** | Used **once, in memory**, to derive the address (or not used at all, if the user types the address). It is **not written to disk, not written to any log, and not sent anywhere** except to a geocoding service if the user explicitly consents to an online lookup (path (3) above). After the address is confirmed, the coordinate is gone. |
| **What IS stored** | The **street address** (house number, street, city, state/province, postal code, country) + optional unit (apartment/floor/suite/room) + the date it was set/confirmed + which service it is registered with (the VoIP provider / the Wi-Fi-calling carrier). That is the entire stored artifact. |
| **What is NOT stored** | No coordinates. No location history. No record of where the user has been. No tracking log. |
| **Who receives the address** | Only two recipients, ever: (1) the **E911 provider** (the VoIP provider / the carrier), at registration and at each update — because the provider is legally required to hold it; (2) the **PSAP/dispatcher**, at the moment of an emergency call, via the provider (VoIP path) or in Sentinel's spoken message. Never advertisers, never analytics, never Vyra/VFM servers, never any other app. |
| **Storage protection** | The address is personal data. It sits behind the system's full-disk encryption (LUKS2) and, once HIVE exists, inside HIVE's encrypted personal storage. It is never in a world-readable file. |
| **Declining** | If the user declines the install-time precise-location permission, **installation still completes**. Sentinel setup then warns plainly that no E911 address is on file and offers to enter an address manually later. Declining must never block installation and must never be punished with a degraded install. |
| **Audit** | Every *use* of the precise location (the one install-time read) and every change to the stored address is written to the local audit log (who/what/when — the user, the installer, the purpose). The audit log records that the address was set or changed; it does not record coordinates. |

### 7.5 How the E911 address fits into the Sentinel escalation flow

The address is the location payload of the escalation. It is used at exactly two points in the flow (§6.2):

- **Stage 2 — the emergency contact.** The SMS to the contact includes "Last known location: [E911 address]" — and, if a linked phone is present and provides live GPS, the live location is used instead and the registered address is given as the fallback ("Last known location: [live GPS] — registered home address: [E911 address]"). The contact needs a place to go to; the address is what they get.
- **Stage 3 — emergency services.** The spoken message includes "Address: [E911 address]". On the VoIP/SIP E911 path (path C), the provider also sends the registered dispatchable address with the call itself — that is the mechanism the FCC rules exist for. On the phone-relay path (path A), the phone's AML/ELS live location takes precedence and the registered address is the fallback the dispatcher hears in the spoken message. On the GSM-modem path (path B), the spoken message is the only location the dispatcher gets, so the registered address is the whole location payload.
- **If no E911 address was ever set** (the user declined at install and never entered one), Sentinel says so explicitly in both messages ("no registered address on file") and the dispatcher must rely on the phone/carrier location. Sentinel never invents an address, and it never sends a stale address without saying when it was last confirmed — the Stage 2/3 messages should include the confirmation date ("registered address, confirmed 2026-11-27") so the contact and the dispatcher can judge its freshness.
- **A predictive alert never uses the address.** Tier 1/2 alerts (resting HR up, HRV down, SpO2 drifting) are notices to the user only. The address is involved only when an escalation reaches Stage 2 or Stage 3 — that is, only when a human (the contact) or emergency services are being asked to go somewhere.

### 7.6 Re-confirmation, change, and revocation — should the address be re-confirmed, and how

**Short answer: yes — at install, again when a move is likely, and once a year; changeable at any time; revocable with a warning.** The FCC rules themselves require providers to give users a way to update the Registered Location "at will and in a timely manner" (47 CFR 9.11(a)(4)), and to identify when the service is being used from a different location than the Registered Location and then either prompt for a new one or update it (47 CFR 9.12). The OS-side design that satisfies this:

1. **At install (initial).** The installer requests the precise-location permission, derives or receives the address, shows it to the user, and the user confirms or corrects it (including the unit detail). This is the initial registration.
2. **On a likely move (re-prompt).** The system watches for signals that the user may have moved, and re-prompts: "Are you still at [address]?" The signals are **approximate-location only** (which the privacy policy allows): a new primary Wi-Fi network, a new public-IP city, or a timezone change. None of these requires precise location. A "yes" confirms the address (and updates its confirmation date); a "no" opens the address editor. A move signal is a prompt, never a silent update — the address is never changed without the user confirming.
3. **Annually (periodic re-confirmation).** Once a year, Sentinel/Settings asks the user to confirm the emergency address is still correct — a single plain-language prompt, dismissible, with the current address shown. This is the backstop for moves the system did not detect (e.g. the user moved and kept the same laptop and Wi-Fi network name).
4. **Changeable at any time.** The user can change the address in **Settings → Emergency / Location** and in the Sentinel setup flow. The change is pushed to the registered provider (the VoIP provider / carrier) at the same time — changing it only locally, without updating the provider, would leave the PSAP with the old address, which is the exact failure the rules exist to prevent. The OS should show the registration state ("registered with [provider], confirmed [date]") so the user can see it took effect.
5. **Revocable, with a warning.** The user can clear the address (revoke it) from the same Settings page. Clearing shows a plain-language warning: "Without a registered emergency address, emergency services will have no address on file for you. If you call 911 over Wi-Fi or VoIP, dispatchers will only have your phone's live location, if available." After revocation, Sentinel falls back to phone GPS only and says so in its messages (§7.5). Revocation is a real choice the user is allowed to make — the system must not make it hard — but it must be an *informed* choice.
6. **Per service, not per device.** The address is registered with a *provider and a number*, not with the OS. If the user changes VoIP provider or carrier, the address must be re-registered with the new provider, and the OS should prompt for that when it detects a new telephony service being configured. An address registered with the old provider does not carry over.

### 7.7 The location privacy policy — precise is the exception, approximate is the default

The second owner rule turns the E911 exception into a system-wide policy. The model is Android 12's, which is the closest proven implementation of exactly this distinction:

- **Two tiers, defined.** Android 12 (API 31) and later let the user grant an app **approximate** location (`ACCESS_COARSE_LOCATION`) or **precise** location (`ACCESS_FINE_LOCATION`). Approximate is an estimate accurate to about 3 square kilometres; precise is usually within about 50 metres, sometimes a few metres. The system dialog offers "Precise" or "Approximate", and the user can change the choice at any time in Settings. Google's guidance is that apps should request only approximate when that is sufficient — and most use cases are. Vyra OS should adopt the same two tiers, with the same magnitudes, as its location model.
- **The policy.** Approximate location is the **default for every app and service** — weather, timezone, nearby services, search, any feature that wants location. Precise location is granted only to an **allowlisted purpose**, and the only allowlisted precise purpose in Vyra OS is the **E911 / Wi-Fi calling address setup** (the installer flow and the Settings emergency page). Nothing else gets precise, no matter what it asks for.
- **How the boundary is enforced.** A system-level **location broker** (a single service that all location requests go through) enforces it:
  - Every location request carries the caller's identity and a declared purpose. The broker checks the purpose against the allowlist.
  - A request for precise location from a non-allowlisted caller is **automatically downgraded to approximate** — the caller gets a coarse location and is told so. (This mirrors Android's user choice, but enforced by the system rather than left to each app's goodwill.)
  - Precise access is **one-shot, never background and never continuous**. The E911 setup reads a precise location once; there is no ongoing precise-location feed for anything to subscribe to.
  - Every precise-location access is **audit-logged** (who, when, for what purpose) and visible to the user in Settings, so the one exception is inspectable.
  - The installer flow is the **only** place precise location is requested at install time, and only once. No app installed later can re-request precise location for a different purpose.
- **What approximate is good for.** Weather (city-level forecast), timezone (city/region), nearby services (neighbourhood-level results), and the move-detection signals in §7.6 (new Wi-Fi network, new IP city, timezone change) all work on approximate location. None of them needs a street address, and none of them gets one.
- **What this does not do.** The policy does not stop the *user* from sharing a precise location deliberately (e.g. pasting coordinates into a message, or sharing live location with a contact from the phone). It stops *apps and services* from obtaining precise location silently or by default. The distinction is between the user choosing to share and a system taking it.

### 7.8 What is unverified / honest limits

- **No implementation exists.** There is no location broker, no installer permission prompt, no E911 address store, and no reverse geocoder in Vyra OS today. Everything in this section is a design, not a built feature.
- **The desktop cannot locate itself.** Stated in §7.3, but worth repeating as the central limit: a desktop has no GPS. The install-time precise location depends on the user typing an address or on a linked phone's GPS — and the phone-assisted path (Vyra Link) is not built. If neither is available, the installer can only offer a typed address.
- **Reverse geocoding is approximate.** The closest mapped object is not always the right address, and in areas with sparse OpenStreetMap coverage there may be no usable address at all. The user-confirmation step is not a nicety; it is the mechanism that makes the address trustworthy.
- **Self-hosted geocoding is unsized.** A self-hosted Nominatim instance needs a regional OpenStreetMap extract and a PostgreSQL/PostGIS database; the import size and runtime cost against the ISO budget have not been measured. The public API is the fallback, and it sends the coordinate to a third party.
- **Provider address validation is unverified.** VoIP E911 providers validate the registered address against a reference database before accepting it. An address the user types (or a geocoder returns) may be rejected as unvalidated, and the installer must handle that — show the rejection, let the user fix the address, and not block installation over it. No provider's validation behaviour has been tested from Vyra OS.
- **The registered address is a home address.** It is correct only when the emergency happens at home. Away from home, it is wrong unless a linked phone supplies live GPS. The Stage 2/3 messages must always carry the confirmation date (§7.5) so the recipient can judge freshness.
- **The rules are US-shaped.** The registered-address mechanism is an FCC construct. In the EU and elsewhere, the phone-relay path with live AML location is the primary mechanism, and the registered address is a fallback. Do not present the E911 address as the worldwide answer.

### 7.9 Sources for this section

- FCC rules, 47 CFR 9.11 (E911 service; Registered Location requirement): https://www.govinfo.gov/content/pkg/CFR-2025-title47-vol1/xhtml/CFR-2025-title47-vol1-sec9-11.html
- FCC rules, 47 CFR 9.12 (access to 911/E911; automated dispatchable location for fixed and non-fixed services): https://www.govinfo.gov/content/pkg/CFR-2021-title47-vol1/pdf/CFR-2021-title47-vol1-sec9-12.pdf
- FCC VoIP and 911 obligations (registered location, mandatory 911, user acknowledgement): https://www.vail.gov/government/vail911/public-information/emergency-notifications/voip
- Wi-Fi calling and the E911 address (T-Mobile): https://www.t-mobile.com/home-internet/the-signal/isp/wifi-calling ; https://www.t-mobile.com/responsibility/consumer-info/safety/9-1-1?INTNAV=fNav%3APublicsafety911
- Wi-Fi calling E911 address — update process and the stale-address risk: https://thedroidguy.com/tmobile-wifi-calling-emergency-address-1291846 ; https://signalsolved.com/guides/wifi-calling-when-it-saves-you/ ; https://cellt.net/guides/wifi-calling
- Android approximate vs precise location (Android 12+, ACCESS_COARSE_LOCATION / ACCESS_FINE_LOCATION, ~3 km vs ~50 m): https://developer.android.com/develop/sensors-and-location/location/permissions/runtime?authuser=8
- Nominatim reverse geocoding (how it works — nearest object, not an exact computation; usage policy): https://nominatim.org/release-docs/develop/api/Reverse/ ; http://wiki.openstreetmap.org/wiki/Nominatim

---

## 8. Free and open-source components — the build list

| Component | What it provides for Sentinel | Licence | Notes |
|---|---|---|---|
| **FreeSWITCH** | SIP softswitch — call routing, media processing, voice calls to a contact or to a SIP trunk. | MPL 1.1 | The most scalable open-source softswitch; native WebRTC support. Chosen over Asterisk for a new build because it is modular. |
| **Asterisk** | PBX / softswitch — the alternative to FreeSWITCH. | GPLv2 | Mature, well-documented; monolithic. Either is viable; pick one, not both. |
| **Linphone / liblinphone** | SIP client library — for a lightweight SIP path without a full softswitch. | GPLv3 | Useful if Sentinel only needs to place outbound calls, not run a PBX. |
| **gammu** | GSM modem control — send SMS and place voice calls through a USB GSM modem (SIM800/SIM7600) via AT commands. | GPLv2 | The primary SMS/voice path for the emergency contact and for the GSM-modem emergency-services path. |
| **smstools3** | SMS gateway via a GSM modem — an alternative to gammu for SMS. | GPLv2 | Either gammu or smstools3; pick one. |
| **Kannel** | SMS/WAP gateway (SMPP) — for sending SMS via an SMPP provider or gateway. | Open source (BSD-style) | Relevant only if using an SMPP SMS provider (paid). Not needed for the modem path. |
| **Jasmin** | Full SMS gateway (SMPP + HTTP + routing). | Apache 2.0 | Only if a full SMS broker is needed. Overkill for Sentinel's single-recipient SMS. |
| **smpplib** | SMPP 3.4 client (Python) — for talking to an SMS gateway. | Apache 2.0 | Only for the SMPP path. |
| **bleak** | Python BLE GATT client over BlueZ — reads the health sensors (heart rate, SpO2, BP, weight, temperature). | MIT | Already the planned Vyra Link dependency. Sentinel consumes Vyra Link's data; it does not talk BLE directly. |
| **Matrix / Synapse** | Self-hosted messaging — an optional second channel to the emergency contact. | Apache 2.0 | Opt-in only; the contact must use Matrix. |
| **XMPP** (e.g. Prosody, Conversations) | Federated messaging — same role as Matrix. | Various (open source) | Opt-in only. |
| **Piper** | Local neural text-to-speech — speaks the alert and the emergency-services message on CPU, no cloud. | MIT | The voice of Sentinel's spoken messages. |
| **faster-whisper / Whisper.cpp** | Local speech-to-text — lets the user or the contact speak a response ("I'm OK", "Cancel"). | MIT | Optional; DTMF keypresses are more reliable for the contact's response. |
| **Holler** | Open-source, self-hosted telecom stack for AI agents — FreeSWITCH + faster-whisper + Piper + SMS via SMPP or GSM modem (gammu/kannel), Apache 2.0. A reference architecture for exactly Sentinel's telephony layer. | Apache 2.0 | Not a dependency — a reference. It proves the FOSS telephony stack for an AI agent is a solved pattern. |
| **FallGaurd** | Open-source fall-detection + SOS app — accelerometer/gyroscope monitoring, a grace period with a loud alarm and countdown, then an automated SOS SMS with GPS to pre-configured contacts. | Open source (GitHub) | A reference for the fall-detection + countdown + SMS pattern. Note: it is a hackathon project, not a validated medical system. |
| **Edge Impulse** | Tool for training a fall-detection model (TensorFlow Lite) from accelerometer data and deploying it to a microcontroller. | Free tier; not fully FOSS | A tool for building a fall detector, not a FOSS component of Sentinel. Listed because it is the practical path to a local fall model. |
| **Python + systemd** | Sentinel itself — a Python service with systemd units, timers and the local audit log. | (Sentinel's own code) | The on-device logic. No new runtime needed; Python 3.15 and systemd are already in the Vyra image. |

**What is NOT on the build list (and why):** Twilio / Telnyx / Flowroute / Bandwidth (proprietary, paid — they are the *transport* for the optional VoIP E911 path, not FOSS components); Signal (no public API for automated sending); WhatsApp (proprietary, paid business API); RapidSOS (partnership-only, not a FOSS component); any PERS/monitoring-centre service (paid subscription).

### Sources for this section

- FreeSWITCH / Asterisk / Linphone: https://www.fosshunter.com/tools/freeswitch (FreeSWITCH, MPL 1.1, 5,330 stars)
- Holler (open-source agentic telecom stack): https://github.com/paulblack-ai/holler/blob/HEAD/CLAUDE.md
- FallGaurd (open-source fall detection + SOS): https://lablab.build/ai-hackathons/ibm-bob-2-hackathon/one-man-army/fallgaurd
- SIM800 + Raspberry Pi emergency calling system: https://community.element14.com/products/raspberry-pi/raspberrypi_projects/b/blog/posts/building-an-emergency-calling-system-with-sim800-and-raspberry-pi-4-with-ivr-system
- Edge Impulse + Blues Wireless fall detection: https://www.hackster.io/naveenbskumar/fall-detection-system-with-edge-impulse-and-blues-wireless-a4dbba

---

## 9. Honest limits — what Sentinel cannot do (for free)

1. **It cannot call emergency services for free from a desktop, on its own.** It needs the linked phone (free) or a GSM modem with a SIM (hardware + plan) or a paid VoIP E911 trunk. Any claim otherwise is misleading.
2. **It cannot push location/health data into a PSAP's system.** RapidSOS/NG911 data push is a partnership, not an open API. The PSAP gets what a voice call conveys (the spoken message + the location the carrier/phone provides).
3. **It cannot guarantee a dispatcher will act on an automated call.** A dispatcher may treat a call with no live voice as a possible false alarm. The spoken message must be short, clear, and repeated, and the user should be able to speak if they become responsive.
4. **It cannot detect a fall reliably today.** No open, proven fall detector exists. Sentinel's fall trigger is future work (experimental) until a local detector is built and tested.
5. **It cannot predict a specific emergency.** The predictive alerts predict *illness onset* (infection), not a cardiac event, a stroke, or a fall. They justify a notice and a check-in, never an automatic 911 call on their own.
6. **It cannot replace a human responder.** A PERS monitoring centre has a trained operator who makes judgement calls. Sentinel escalates to a named person (the emergency contact). If that person does not answer, the system proceeds to emergency services — but it does so without a human having assessed the situation.
7. **It cannot work if the phone/modem is absent, off, or out of coverage.** The contact and services steps depend on a radio (cellular) that the desktop does not have. If neither the phone nor the modem is available, Sentinel can only alert the user locally (on-screen + voice) and log the event.
8. **It cannot be tested against live emergency services.** Testing must use a test number or a simulated PSAP. A test that places a real 911/112 call is not acceptable.
9. **No component in this report was tested on Vyra OS.** Every path is documented from specifications, project wikis, forums and vendor docs — not verified on a live Vyra system. The first validation is to send a test SMS via a GSM modem from a Vyra live system, and to trigger a linked phone's native Emergency SOS from Sentinel, before any real deployment.
10. **The E911 address is only as good as its last update, and a desktop cannot locate itself.** The registered address is a fixed home address. If the user moves, travels, or has the emergency away from home, the registered address is wrong unless a linked phone supplies live GPS. A desktop has no GPS, so it cannot generate a precise location on its own — the install-time location comes from the user's typed address or a linked phone. The installer must make this clear, and the address must be re-confirmable (§7.6).

---

## 10. Recommended next step (for the owner)

Approve the escalation flow (§6) and the contact-path priority (GSM modem primary, phone relay secondary, VoIP E911 as a paid optional fallback), then authorise a first validation that proves the foundation without placing a real emergency call:

1. **Attach a USB GSM modem to a Vyra live system and send a test SMS** to a configured number via gammu — proving Sentinel can reach a person.
2. **Trigger a linked Android phone's native Emergency SOS from Sentinel** (local-network trigger → phone places the call) — proving the free path to emergency services works, using a test number / the phone's SOS test flow, never a live 911 call.
3. **Confirm the predictive-alert thresholds** (resting HR >2 SD above a 14–30 day baseline for ≥3 mornings; HRV down 30%+ with RHR up; SpO2 <92% sustained) against the owner's own baseline data, once Vyra Link is collecting it.
4. **Validate the E911 address flow end-to-end (no live call).** Run the install-time precise-location prompt, derive the closest physical address by reverse geocoding, have the user confirm/edit it (including the unit detail), store it as the E911 address, then confirm it appears in the Stage 2 test SMS and the Stage 3 spoken test message — with its confirmation date. Also confirm the user can change it in Settings and clear it (with the warning shown), and that declining the install-time permission does not block installation.

That single validation round proves the three things Sentinel depends on — reaching a person, reaching emergency services through the phone, and carrying a correct, confirmed address — before any fall-detector or dashboard work begins.

---

## 11. Status

| Item | Status |
|---|---|
| This research report | COMPLETE (research only) |
| Vyra Sentinel service | NOT STARTED |
| Escalation flow design | PROPOSED (§6) — needs owner approval |
| GSM modem SMS/voice path | NOT STARTED — first validation step |
| Phone-relay Emergency SOS path | NOT STARTED — first validation step |
| VoIP E911 path (paid, optional) | NOT STARTED — needs owner decision on the paid component |
| Predictive-alert thresholds | PROPOSED (§5) — needs baseline data from Vyra Link |
| Local fall detector | NOT STARTED — experimental, unproven |
| Dashboard / health-app integration | NOT STARTED — the health app itself is not built yet |
| Hardware validation (modem + phone relay) | NOT STARTED — the first test to run |
| E911 address + location privacy policy | PROPOSED (§7) — needs owner approval |
| E911 address validation (install prompt → reverse geocode → test SMS) | NOT STARTED |
