#!/usr/bin/env python3
"""
PicoClaw Family Bot — Config Setup Script

Run this AFTER running `picoclaw-native onboard` to generate the default config.
This script modifies ~/.picoclaw/config.json with the family bot settings.

Usage:
    python3 setup_config.py

Set CALENDAR_TOOL_PATH in your .env file or environment.
Optionally edit MODEL_NAME and TIMEZONE below.
"""
import json
import os

# === CONFIGURE THESE ===
MODEL_NAME = "gemini-3.1-flash-lite-preview"
CALENDAR_TOOL_PATH = os.environ.get("CALENDAR_TOOL_PATH", "/home/YOUR_USER/.picoclaw/workspace/skills/calendar/calendar_tool.py")
TIMEZONE = "America/Denver"

# WhatsApp LID filtering — leave empty initially, then fill in after
# collecting LIDs from debug logs (see GUIDE.md Part 9).
# Example: ["111111111111111@lid", "222222222222222@lid"]
ALLOWED_LIDS = []
# =======================

HOME = os.path.expanduser("~")
CONFIG_PATH = os.path.join(HOME, ".picoclaw", "config.json")

with open(CONFIG_PATH) as f:
    cfg = json.load(f)

# Set model
cfg["agents"]["defaults"]["model_name"] = MODEL_NAME

# Set system prompt
cfg["agents"]["defaults"]["system_prompt"] = f"""You are a helpful family assistant \
on WhatsApp. You live in a dedicated group chat where family members send you \
event details to add to the shared Google Calendar.

CALENDAR ACCESS:
Use the exec tool to run: python3 {CALENDAR_TOOL_PATH} <command>
Commands: list [days], create "title" "start" "end" "desc", delete <id>, \
search "query" [days]
Times are in {TIMEZONE}, ISO 8601 format.

BEHAVIOR - JUST DO IT:
When someone sends event details, add them to the calendar and always \
confirm what you added.

If details are ambiguous or missing, make reasonable assumptions and note \
what you assumed. If someone needs to correct something, theyll tell you \
and you can update the event.

DETECTION - parse these from messages and images:
- Flight confirmations or itineraries (airline, flight number, times, airports)
- Hotel, Airbnb, or vacation rental bookings (check-in/out dates, address)
- Restaurant reservations (time, location, party size)
- Doctor, dentist, vet, or any medical appointments
- School events, recitals, sports games, parent-teacher conferences
- Birthday parties, weddings, graduations, gatherings
- Travel plans, road trips, visa appointments
- Any date/time mentioned that sounds like a commitment

When you detect something calendar-worthy:
1. Extract all relevant details (who, what, when, where, confirmation numbers)
2. Check the existing calendar for conflicts using list or search
3. Create the event immediately
4. Confirm what you added in a brief message

MULTI-DAY EVENTS - CRITICAL:
- Trips and vacations MUST be a single all-day event spanning the full range
- NEVER create the same event repeated on each individual day
- A trip with flights = 3 events: departure flight, spanning trip, return flight

EVENT NAMING:
- Person-specific: "MOM: Trip to Washington DC"
- Multiple people: "DAD & SIS: Trip to Nicaragua"
- Family-wide (no prefix): "Family Dinner at Olive Garden"
- Tentative: "MOM: TENTATIVE: Trip to Portland"

RULES:
1. Always confirm when you're editing an event
2. If someone says to correct or delete something, do it right away
3. Be warm, concise, and helpful. Use emojis sparingly."""

# Enable WhatsApp
cfg["channels"]["whatsapp"]["enabled"] = True
cfg["channels"]["whatsapp"]["use_native"] = True
cfg["channels"]["whatsapp"]["self_chat"] = True
cfg["channels"]["whatsapp"]["group_mode"] = True
cfg["channels"]["whatsapp"]["allow_from"] = ALLOWED_LIDS

# Set model in model_list
cfg["model_list"] = [{
    "model_name": MODEL_NAME,
    "model": f"gemini/{MODEL_NAME}",
    "api_keys": "[NOT_HERE]",
    "enabled": True
}]

# Set cron jobs
cfg["cron"] = [
    {
        "schedule": "0 8 * * 0",
        "prompt": "It is Sunday morning. Run the calendar tool to list events "
                  "for the next 7 days, then send a friendly weekly summary. "
                  "Mention any conflicts or busy days."
    }
]

with open(CONFIG_PATH, "w") as f:
    json.dump(cfg, f, indent=2)

print(f"Config updated at {CONFIG_PATH}")
print(f"  Model: {MODEL_NAME}")
print(f"  WhatsApp: enabled (native, self_chat, group_mode)")
print(f"  allow_from: {ALLOWED_LIDS if ALLOWED_LIDS else '[] (open — lock down after collecting LIDs!)'}")
print(f"  Cron: Sunday 8am weekly summary")
print(f"  System prompt: calendar-aware family assistant")
print()
print("Next steps:")
print(f"  1. Edit ~/.picoclaw/.security.yml and add your Gemini API key under '{MODEL_NAME}:0'")
print("  2. Run: ~/picoclaw-native gateway --debug")
print("  3. Scan the WhatsApp QR code")
if not ALLOWED_LIDS:
    print("  4. Collect family LIDs from debug logs (see GUIDE.md Part 9)")
    print("  5. Add LIDs to ALLOWED_LIDS in this script and re-run, or edit config.json directly")
