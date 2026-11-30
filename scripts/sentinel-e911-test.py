#!/usr/bin/env python3
"""
Vyra Sentinel — E911 address flow test harness.

Demonstrates the E911 address flow end-to-end in software, exactly as
specified in VYRA_SENTINEL_RESEARCH.md §7:

  Step A:  accept an address typed by the user (primary path) OR a
           coordinate (latitude/longitude) for reverse geocoding.
  Step B:  present the derived address and prompt for confirm/edit
           (including the unit detail — apartment/floor/suite — that no
           geocoder can know).
  Step C:  store the E911 address in e911-address.json (same directory
           as this script). Stores ONLY: street address, unit, date
           set/confirmed, and which service it is registered with.
           NEVER stores coordinates. The coordinate is used once, in
           memory, to derive the address, and is then gone.
  Step D:  generate the Stage 2 SMS text and the Stage 3 spoken message
           (including the address + confirmation date).
  Step E:  the "no address on file" case — messages say explicitly
           "no registered address on file" and never invent one.
  Step F:  change and clear — update the address (new confirmation
           date) and clear it (printing the plain-language warning).

SAFETY RULES (absolute):
  - NEVER place a live 911/112 call. NEVER use a real emergency number
    in a test. This harness sends no messages and places no calls — it
    only prints the text that WOULD be sent.
  - NEVER use a real or private address in a test. Use a well-known
    public landmark coordinate (e.g. the Empire State Building,
    40.7484, -73.9857) or a typed public address.
  - NEVER store coordinates. The privacy boundary from the research
    §7 is absolute: coordinate used once in memory, never written
    to disk, never logged.

DEPENDENCIES: Python standard library only. No third-party packages.

USAGE:
  python3 sentinel-e911-test.py set --address "350 5th Ave, New York, NY 10118, United States" [--unit "Apt 4B"] [--service "voip-provider"]
  python3 sentinel-e911-test.py set --lat 40.7484 --lon -73.9857 --consent-online-lookup [--unit "Apt 4B"] [--service "voip-provider"] [--confirm]
  python3 sentinel-e911-test.py show
  python3 sentinel-e911-test.py messages [--name "Test User"] [--detected "a health alert was triggered (test)"] [--callback "555-0100"]
  python3 sentinel-e911-test.py change --address "..." [--unit "..."]
  python3 sentinel-e911-test.py clear
  python3 sentinel-e911-test.py decline
"""

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import date

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STORE_PATH = os.path.join(SCRIPT_DIR, "e911-address.json")

NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"
# Identifies this as a Vyra Sentinel validation lookup, per Nominatim's
# usage policy (a proper User-Agent is required).
USER_AGENT = "Vyra-Sentinel-Test/0.1 (E911 address validation harness)"

NO_ADDRESS = "no registered address on file"

CLEAR_WARNING = (
    "WARNING: Without a registered emergency address, emergency services "
    "will have no address on file for you. If you call 911 over Wi-Fi or "
    "VoIP, dispatchers will only have your phone's live location, if "
    "available. Sentinel will fall back to phone GPS only and will say so "
    "in its messages."
)


def today_iso():
    return date.today().isoformat()


def load_address():
    """Return the stored E911 address dict, or None if none is on file."""
    if not os.path.exists(STORE_PATH):
        return None
    try:
        with open(STORE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return None
    if not isinstance(data, dict) or not data.get("street_address"):
        return None
    return data


def save_address(street_address, unit, service):
    """Write the E911 address store.

    ONLY the allowlisted fields are written. Coordinates are NEVER
    written here — this function does not accept them at all, so there
    is no code path that can store them.
    """
    today = today_iso()
    record = {
        "street_address": street_address,
        "unit": unit or "",
        "date_set": today,
        "date_confirmed": today,
        "registered_with": service or "",
    }
    with open(STORE_PATH, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return record


def clear_address():
    """Remove the stored E911 address entirely and print the warning."""
    if os.path.exists(STORE_PATH):
        os.remove(STORE_PATH)
    print(CLEAR_WARNING)
    print("E911 address cleared. No address is on file.")
    return True


def reverse_geocode(lat, lon):
    """Reverse-geocode a coordinate via the Nominatim public API.

    Returns a street-address string, or None on failure.
    NOTE: this sends the coordinate to OpenStreetMap's servers. It must
    only be called when the user has explicitly consented to that one
    lookup (the --consent-online-lookup flag). See research §7.3.
    """
    params = urllib.parse.urlencode({
        "format": "jsonv2",
        "lat": lat,
        "lon": lon,
        "addressdetails": "1",
        "zoom": "18",
    })
    url = NOMINATIM_URL + "?" + params
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:  # network down, timeout, HTTP error, ...
        print("Reverse geocode failed: %s" % exc)
        print("The coordinate path is unavailable. Use the typed-address "
              "path instead (--address).")
        return None
    addr = payload.get("address") or {}
    # Build a structured street address from the components. Nominatim
    # returns the closest suitable mapped object; this is an
    # approximation, never a fact — the user must confirm it (Step B).
    parts = []
    house = addr.get("house_number", "")
    road = addr.get("road", "")
    if house and road:
        parts.append("%s %s" % (house, road))
    elif road:
        parts.append(road)
    for key in ("city", "town", "village", "municipality"):
        if addr.get(key):
            parts.append(addr[key])
            break
    if addr.get("state"):
        parts.append(addr["state"])
    if addr.get("postcode"):
        parts.append(addr["postcode"])
    if addr.get("country"):
        parts.append(addr["country"])
    if not parts:
        # Fall back to the display name Nominatim returned.
        return payload.get("display_name") or None
    return ", ".join(parts)


def prompt_confirm(address):
    """Interactive confirm/edit step (Step B).

    Shows the derived address and asks the user to confirm it, edit it,
    or add the unit detail. Returns (street_address, unit) or None if
    the user declines to confirm.
    """
    print("\nDerived address (from reverse geocoding — an approximation, "
          "not a fact):")
    print("  %s" % address)
    print("A reverse-geocoded address is a suggestion. You must confirm "
          "or correct it before it becomes the E911 address.")
    print("No geocoder can know the unit detail (apartment / floor / "
          "suite / room) — add it by hand if it applies.")
    answer = input("Confirm this address as-is? [Y/n] ").strip().lower()
    if answer in ("", "y", "yes"):
        unit = input("Unit detail (apartment/floor/suite/room) "
                     "[press Enter for none]: ").strip()
        return address, unit
    edit = input("Type the corrected address (or press Enter to abort): "
                 ).strip()
    if not edit:
        print("Address not confirmed. Nothing stored.")
        return None
    unit = input("Unit detail (apartment/floor/suite/room) "
                 "[press Enter for none]: ").strip()
    return edit, unit


def format_address(record):
    """Render the stored address for a message, with its unit if set."""
    base = record["street_address"]
    unit = record.get("unit", "")
    if unit:
        base = "%s, %s" % (base, unit)
    return "%s (registered address, confirmed %s)" % (
        base, record.get("date_confirmed", "unknown date"))


def stage2_sms(name, detected, record):
    """The Stage 2 SMS to the emergency contact (research §6.2)."""
    if record is None:
        location = NO_ADDRESS
    else:
        location = format_address(record)
    return (
        "%s — Vyra Sentinel alert. %s may need help. %s "
        "Last known location: %s. "
        "Reply 1 if you are on your way, 2 to cancel, or call %s now."
        % (name, name, detected, location, name)
    )


def stage3_spoken(name, detected, callback, record):
    """The Stage 3 spoken message to emergency services (§6.2).

    On a real call this message is spoken by local TTS (Piper) and
    repeated three times. This harness prints it once.
    """
    if record is None:
        location = NO_ADDRESS
    else:
        location = format_address(record)
    return (
        "This is an automated medical alert from Vyra Sentinel. "
        "%s may need emergency help. %s "
        "Address: %s. Callback number: %s. "
        "[This message is repeated three times on the call.]"
        % (name, detected, location, callback)
    )


def cmd_set(args):
    # --- Step A: obtain an address (typed = primary path) ---
    if args.address:
        address = args.address.strip()
        print("Address typed by the user (primary path — no coordinate "
              "ever leaves the device).")
    elif args.lat is not None and args.lon is not None:
        if not args.consent_online_lookup:
            print("ERROR: the coordinate path sends the coordinate to "
                  "OpenStreetMap's servers (Nominatim public API). "
                  "That requires your explicit consent for this one "
                  "lookup (research §7.3).")
            print("Re-run with --consent-online-lookup to allow it, or "
                  "use --address to type the address instead (the "
                  "primary path — no coordinate leaves the device).")
            return 1
        print("Explicit consent given for ONE Nominatim lookup. The "
              "coordinate is used once, in memory, to derive the "
              "address, and is then gone — it is never written to disk.")
        address = reverse_geocode(args.lat, args.lon)
        if address is None:
            return 1
    else:
        print("ERROR: give either --address (typed path) or --lat and "
              "--lon (coordinate path).")
        return 1

    # --- Step B: confirm / edit (including the unit detail) ---
    if args.confirm:
        # Non-interactive (automated test): accept as confirmed.
        unit = args.unit or ""
        print("\nDerived/typed address accepted as confirmed "
              "(--confirm flag, automated test):")
        print("  %s" % address)
        if unit:
            print("  Unit: %s" % unit)
    elif args.unit is not None or not sys.stdin.isatty():
        # Unit supplied on the command line, or non-interactive stdin:
        # accept the address with the supplied unit, no prompt.
        unit = args.unit or ""
        print("\nAddress accepted (unit supplied on the command line):")
        print("  %s" % address)
        if unit:
            print("  Unit: %s" % unit)
    else:
        result = prompt_confirm(address)
        if result is None:
            return 1
        address, unit = result

    # --- Step C: store (street address + unit + dates + service only) ---
    record = save_address(address, unit, args.service)
    print("\nE911 address stored in %s" % STORE_PATH)
    print("  Street address : %s" % record["street_address"])
    print("  Unit           : %s" % (record["unit"] or "(none)"))
    print("  Date set       : %s" % record["date_set"])
    print("  Date confirmed : %s" % record["date_confirmed"])
    print("  Registered with: %s" % (record["registered_with"] or "(none)"))
    print("No coordinates are stored. The coordinate (if one was used) "
          "was used once in memory and is gone.")
    return 0


def cmd_change(args):
    record = load_address()
    if record is None:
        print("No E911 address is currently on file. Use 'set' to add "
              "one first.")
        return 1
    if not args.address:
        print("ERROR: change requires --address (and optionally --unit).")
        return 1
    # A change re-confirms the address, so the confirmation date updates.
    new_record = save_address(args.address.strip(),
                              args.unit if args.unit is not None else record.get("unit", ""),
                              args.service if args.service else record.get("registered_with", ""))
    print("E911 address updated (new confirmation date: %s)."
          % new_record["date_confirmed"])
    print("  Street address : %s" % new_record["street_address"])
    print("  Unit           : %s" % (new_record["unit"] or "(none)"))
    print("NOTE: in the real system this change is also pushed to the "
          "registered provider at the same time — changing it only "
          "locally would leave the PSAP with the old address "
          "(research §7.6).")
    return 0


def cmd_show(args):
    record = load_address()
    if record is None:
        print("No E911 address is on file.")
        print("Sentinel setup warns: no E911 address is on file — enter "
              "an address manually, or decline and continue (declining "
              "never blocks installation).")
        return 0
    print("Stored E911 address (%s):" % STORE_PATH)
    print("  Street address : %s" % record["street_address"])
    print("  Unit           : %s" % (record["unit"] or "(none)"))
    print("  Date set       : %s" % record["date_set"])
    print("  Date confirmed : %s" % record["date_confirmed"])
    print("  Registered with: %s" % (record["registered_with"] or "(none)"))
    print("Stored fields are ONLY the address, unit, dates, and service. "
          "No coordinates are stored.")
    return 0


def cmd_messages(args):
    record = load_address()
    print("=== Stage 2 — SMS to the emergency contact ===")
    print(stage2_sms(args.name, args.detected, record))
    print()
    print("=== Stage 3 — spoken message to emergency services ===")
    print(stage3_spoken(args.name, args.detected, args.callback, record))
    print()
    if record is None:
        print("NOTE: no E911 address is on file, so both messages say "
              "\"%s\" explicitly. Sentinel never invents an address."
              % NO_ADDRESS)
    else:
        print("NOTE: both messages carry the address with its "
              "confirmation date, so the recipient can judge its "
              "freshness (research §7.5).")
    return 0


def cmd_clear(args):
    clear_address()
    return 0


def cmd_decline(args):
    print("Install-time precise-location permission DECLINED by the user.")
    print("Installation continues — declining never blocks installation "
          "and is never punished with a degraded install (research "
          "§7.4).")
    print("Sentinel setup warns: no E911 address is on file. The user "
          "is offered manual address entry later (Settings → Emergency "
          "/ Location).")
    print("No address stored. No coordinate stored.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Vyra Sentinel — E911 address flow test harness. "
                    "Software only: sends no messages, places no calls.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_set = sub.add_parser("set", help="Set the E911 address (typed or "
                           "reverse-geocoded).")
    p_set.add_argument("--address", help="Typed street address (primary "
                       "path).")
    p_set.add_argument("--lat", type=float, help="Latitude for reverse "
                       "geocoding.")
    p_set.add_argument("--lon", type=float, help="Longitude for reverse "
                       "geocoding.")
    p_set.add_argument("--consent-online-lookup", action="store_true",
                       help="Explicit consent to send the coordinate to "
                       "the Nominatim public API for ONE lookup.")
    p_set.add_argument("--unit", help="Unit detail: apartment / floor / "
                       "suite / room.")
    p_set.add_argument("--service", help="Service the address is "
                       "registered with (VoIP provider / carrier).")
    p_set.add_argument("--confirm", action="store_true",
                       help="Accept the address as confirmed without an "
                       "interactive prompt (automated test).")
    p_set.set_defaults(func=cmd_set)

    p_change = sub.add_parser("change", help="Change the stored E911 "
                              "address (updates the confirmation date).")
    p_change.add_argument("--address", required=True)
    p_change.add_argument("--unit", help="New unit detail (omit to keep "
                          "the existing unit).")
    p_change.add_argument("--service", help="New registered service.")
    p_change.set_defaults(func=cmd_change)

    p_show = sub.add_parser("show", help="Show the stored E911 address.")
    p_show.set_defaults(func=cmd_show)

    p_msg = sub.add_parser("messages", help="Print the Stage 2 SMS and "
                           "Stage 3 spoken message.")
    p_msg.add_argument("--name", default="Test User")
    p_msg.add_argument("--detected", default="a health alert was "
                       "triggered (test)")
    p_msg.add_argument("--callback", default="not set (test)")
    p_msg.set_defaults(func=cmd_messages)

    p_clear = sub.add_parser("clear", help="Clear the stored E911 "
                             "address (prints the warning).")
    p_clear.set_defaults(func=cmd_clear)

    p_decline = sub.add_parser("decline", help="Simulate declining the "
                               "install-time precise-location permission.")
    p_decline.set_defaults(func=cmd_decline)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
