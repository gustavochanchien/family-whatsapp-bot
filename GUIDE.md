# Building a < $5/Month PicoClaw AI Family Assistant on WhatsApp (To Manage a Family Google Calendar)

*A step-by-step guide to building a proactive WhatsApp bot that manages your shared Google Calendar from a dedicated WhatsApp group chat. All running on Google Cloud's free tier with Gemini as the AI brain and PicoClaw as the orchestrator.*

---

## What We're Building

A WhatsApp bot that lives in its own dedicated group chat — separate from your main family chat — where anyone can drop event details and have them added to the calendar instantly. Text "Delta flight 4/19, arrives ABQ 3:45 PM" or "Dad on trip from 4/13 to 4/20" and the bot just handles it.

Here's what it does:

1. **Parses calendar-worthy events from messages** — flight confirmations, hotel bookings, restaurant reservations, doctor appointments, school events, birthdays, travel plans
2. **Adds events to the calendar** — confirms any changes
3. **Handles corrections naturally** — "Actually that flight is 4/12, not 4/19" and it updates the event, always confirms
4. **Reads and writes to Google Calendar** — "What's on this week?" gets a formatted summary
5. **Sends automated summaries** — weekly digest on Sunday mornings
6. **Runs on autopilot for ~$0.99/month**

---

## The Stack

| Component | Technology | Cost |
|-----------|-----------|------|
| VM | Google Cloud `e2-micro` (free tier) | $0 |
| Bot Engine | PicoClaw — lightweight AI agent framework | $0 |
| WhatsApp Bridge | PicoClaw's native integration via `whatsmeow` | $0 |
| AI Model | Google Gemini 3.1 Flash Lite | $0 (free tier) |
| Calendar | Google Calendar API v3 via Service Account | $0 |
| Calendar Tool | Python CLI script (~110 lines) | $0 |
| Phone Number | Moremins (yearly plan) | ~$0.99/month |
| **Total** | | **~$0.99/month** |

---

## Part 1: Setting Up the VM

### Create a Free-Tier VM

In the Google Cloud Console:

1. Go to **Compute Engine → VM Instances → Create Instance**
2. Name it something like `family-bot`
3. **Region**: Pick one of the free-tier eligible regions (`us-west1`, `us-central1`, or `us-east1`)
4. **Machine type**: `e2-micro` (this is the free-tier instance — 0.25 vCPU, 1GB RAM)
5. **Boot disk**: Ubuntu 24.04 LTS, 10GB standard persistent disk
6. Click **Create**

SSH in via the Console or `gcloud compute ssh family-bot`.

### Add Swap (Critical for 1GB RAM)

The VM only has 1GB of RAM. PicoClaw is lightweight (~10MB), but the Go compiler and Python both benefit from extra headroom. Make swap permanent so it survives reboots:

```bash
sudo fallocate -l 1G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
```

### Install Python Dependencies

You'll need Python for the calendar tool:

```bash
sudo apt-get update
sudo apt-get install -y python3-pip
pip3 install --break-system-packages google-api-python-client google-auth
```

---

## Part 2: Building PicoClaw with WhatsApp Support

This is the trickiest part of the entire setup. PicoClaw's official release binaries are "lite" — they don't include WhatsApp native support. You need to build from source with a special build tag.

### Why Not Build on the VM?

Don't. The 1GB RAM, single-core VM takes 2+ hours to compile PicoClaw from source — if it finishes at all. The Go compiler thrashes between RAM and swap trying to compile large SDK packages (Anthropic, OpenAI). I learned this the hard way after watching a build spin for over an hour before killing it.

### Build on Your Desktop

If you have Go installed locally, you can cross-compile for Linux. Clone the repo and build:

```bash
git clone https://github.com/sipeed/picoclaw.git
cd picoclaw

# Fix the embed directory issue (Go requires a non-hidden file for embedding)
mkdir -p cmd/picoclaw/internal/onboard/workspace
touch cmd/picoclaw/internal/onboard/workspace/README

# Install the libolm dependency (required for the Matrix channel, which compiles in)
# On macOS: brew install libolm
# On Ubuntu/Debian: sudo apt-get install -y libolm-dev

# Build with WhatsApp native support
CGO_ENABLED=1 go build -tags "whatsapp_native stdjson" -buildvcs=false \
  -ldflags "-s -w" -o picoclaw ./cmd/picoclaw
```

If you're cross-compiling from macOS (Apple Silicon) targeting Linux x86_64 and don't want to deal with a C cross-compiler:

```bash
CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build \
  -tags "whatsapp_native stdjson" -buildvcs=false \
  -ldflags "-s -w" -o picoclaw ./cmd/picoclaw
```

Note: `CGO_ENABLED=0` with `-tags stdjson` avoids needing a C cross-compiler. If you get errors about libolm, use `CGO_ENABLED=1` and install libolm-dev on your system.

Verify the binary exists:

```bash
ls -lh picoclaw  # Should be ~30-50MB
```

### Alternative: GitHub Codespaces (Free, ~2 Minutes)

If you don't have Go installed locally, GitHub Codespaces gives you a free cloud dev environment that can build PicoClaw in minutes.

1. Go to [github.com/sipeed/picoclaw](https://github.com/sipeed/picoclaw)
2. Click the green **Code** button → **Codespaces** tab → **Create codespace on main**
3. Wait ~30 seconds for the VS Code environment to spin up in your browser

In the Codespace terminal:

```bash
# Fix the embed directory issue (Go requires a non-hidden file for embedding)
mkdir -p cmd/picoclaw/internal/onboard/workspace
touch cmd/picoclaw/internal/onboard/workspace/README

# Install the libolm dependency (required for the Matrix channel, which compiles in)
sudo apt-get update && sudo apt-get install -y libolm-dev

# Build with WhatsApp native support
CGO_ENABLED=1 go build -tags "whatsapp_native stdjson" -buildvcs=false \
  -ldflags "-s -w" -o picoclaw ./cmd/picoclaw
```

This should complete in 1–3 minutes. Verify the binary exists:

```bash
ls -lh picoclaw  # Should be ~30-50MB
```

**Cleanup:** Delete the Codespace from github.com/codespaces when you're done so it doesn't consume your free hours.

### Upload to Your VM

From your local machine:

```bash
gcloud compute scp ~/path/to/picoclaw YOUR_USER@family-bot:~/picoclaw-native --zone=YOUR_ZONE
```

Or upload via the GCP Console SSH window (gear icon → Upload file).

From Codespaces: Right-click `picoclaw` in the file explorer sidebar → Download. Or use the SSH window.

### Set Up on the VM

```bash
chmod +x ~/picoclaw-native
~/picoclaw-native version
```

---

## Part 3: Getting a Gemini API Key

1. Go to [aistudio.google.com](https://aistudio.google.com)
2. Click **Get API Key → Create API Key**
3. Copy the key — you'll need it in Part 4

### Model Choice Matters for Free Tier

Please refer to the official documentation for your model but generally for Gemini you can go here: https://ai.google.dev/gemini-api/docs/rate-limits

If you enable billing (and set a spending cap, I did $5 per month), any model should work fine and costs will stay under $5/month for family usage. I went with **Gemini 3.1 Flash Lite** (`gemini-3.1-flash-lite-preview`), because of the cost to benchmark tradeoff.

If you don't want to enable billing this is fine too — you can check how much API you have used in your Spend in AI Studio. Gemini 2.5 Flash only has about 20 free Requests/Day (RPD), Gemini 2.0 Flash is around 1,500.

---

## Part 4: Configuring PicoClaw

### Generate the Default Config

Run the onboard wizard to create `~/.picoclaw/config.json`:

```bash
~/picoclaw-native onboard
```

This generates a large config file with sensible defaults. Now we need to customize it.

### Set Up the Configuration Script

Rather than editing the JSON manually (it's large and easy to break), use a Python script to make surgical updates. Create `setup_config.py` on your VM (or use the one from this repo):

```python
#!/usr/bin/env python3
"""
PicoClaw Family Bot - Config Setup Script

"""
import json
import os

# === CONFIGURE THESE ===
MODEL_NAME = "gemini-3.1-flash-lite-preview"
CALENDAR_TOOL_PATH = os.environ.get(
    "CALENDAR_TOOL_PATH",
    "/home/YOUR_USER/.picoclaw/workspace/skills/calendar/calendar_tool.py"
)
TIMEZONE = "America/Denver"  # Change to your timezone
ALLOWED_LIDS = []  # Leave empty initially - fill in after Part 9
# =======================

HOME = os.path.expanduser("~")
CONFIG_PATH = os.path.join(HOME, ".picoclaw", "config.json")

with open(CONFIG_PATH) as f:
    cfg = json.load(f)

# Set model
cfg["agents"]["defaults"]["model_name"] = MODEL_NAME

# Set system prompt - this is the bot's personality and behavior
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
        "schedule": "0 8 * * 0",  # Sunday 8am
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
print(f"  Cron: Sunday 8am weekly summary")
```

Update `YOUR_USER` and `TIMEZONE`, then run it:

```bash
python3 setup_config.py
```

### Set Up the API Key

PicoClaw stores API keys in a separate file for security. This is a common source of confusion — the auto-generated `.security.yml` uses the wrong field name.

Create `~/.picoclaw/.security.yml`:

```yaml
channels:
  telegram: {}
model_list:
  gemini-3.1-flash-lite-preview:0:
    api_keys:
      - YOUR_GEMINI_API_KEY_HERE
web:
  brave: {}
  tavily: {}
skills:
  clawhub: {}
```

**Critical gotcha:** The auto-generated file uses `api_key` (singular, empty `{}`). The correct format is `api_keys` (plural, as a YAML list). If you get this wrong, every LLM call fails with "Missing or invalid Authorization header" — misleading because the key *is* in the file, just under the wrong field name. This one cost me hours.

The key name under `model_list` must match `model_name:0` from your config — so `gemini-3.1-flash-lite-preview:0`.

---

## Part 5: Google Calendar Integration

### Create a Service Account

A service account gives your bot programmatic read/write access to your calendar without needing OAuth login flows.

1. Go to **console.cloud.google.com → APIs & Services → Library**
2. Search for **Google Calendar API** → click **Enable**
3. Go to **APIs & Services → Credentials → Create Credentials → Service Account**
4. Name it `picoclaw-calendar` (or whatever)
5. Click through (skip the optional role/access steps)
6. Click into the service account → **Keys** tab → **Add Key → Create new key → JSON**
7. A `.json` file downloads — this is your credential file

### Share Your Calendar with the Service Account

1. Open **Google Calendar** in your browser
2. Find your shared family calendar → click the three dots → **Settings and sharing**
3. Scroll to **Share with specific people or groups**
4. Click **Add people and groups**
5. Paste the service account email (find it in the downloaded JSON file as `client_email` — it looks like `picoclaw-calendar@your-project.iam.gserviceaccount.com`)
6. Set permission to **"Make changes to events"**
7. Click **Send**

### Upload Credentials to the VM

Upload the JSON file via the GCP Console SSH (gear icon → Upload file), then:

```bash
mv ~/your-downloaded-file.json ~/.picoclaw/google-calendar-credentials.json
chmod 600 ~/.picoclaw/google-calendar-credentials.json
```

### Subscribe the Service Account to Your Calendar

The service account needs to "subscribe" to see the calendar. This is a one-time step:

```bash
python3 subscribe_calendar.py
```

Or run inline:

```bash
python3 -c "
from google.oauth2 import service_account
from googleapiclient.discovery import build
creds = service_account.Credentials.from_service_account_file(
    '\$HOME/.picoclaw/google-calendar-credentials.json',
    scopes=['https://www.googleapis.com/auth/calendar']
)
service = build('calendar', 'v3', credentials=creds)
cal_id = 'YOUR_CALENDAR_EMAIL@gmail.com'
service.calendarList().insert(body={'id': cal_id}).execute()
print('Subscribed to calendar:', cal_id)
"
```

Replace `YOUR_CALENDAR_EMAIL@gmail.com` with your actual calendar ID (usually the Gmail address associated with the calendar).

### Create the Calendar Tool

This Python script is what PicoClaw actually calls to interact with Google Calendar. Create the directory and file:

```bash
mkdir -p ~/.picoclaw/workspace/skills/calendar
```

Create `~/.picoclaw/workspace/skills/calendar/calendar_tool.py` (or copy from this repo):

```python
#!/usr/bin/env python3
"""Google Calendar tool for PicoClaw."""
import os
import sys
import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build

CREDS_FILE = os.environ.get("CREDS_FILE", "google-calendar-credentials.json")
CALENDAR_ID = os.environ.get("CALENDAR_ID", "your-email@gmail.com")

def get_service():
    creds = service_account.Credentials.from_service_account_file(
        CREDS_FILE, scopes=["https://www.googleapis.com/auth/calendar"]
    )
    return build("calendar", "v3", credentials=creds)

def list_events(days=7):
    service = get_service()
    now = datetime.datetime.now(datetime.UTC)
    end = now + datetime.timedelta(days=int(days))
    events = service.events().list(
        calendarId=CALENDAR_ID, timeMin=now.isoformat(),
        timeMax=end.isoformat(), singleEvents=True, orderBy="startTime"
    ).execute()
    items = events.get("items", [])
    if not items:
        print(f"No events in the next {days} days.")
        return
    for e in items:
        start = e["start"].get("dateTime", e["start"].get("date"))
        end_str = e["end"].get("dateTime", e["end"].get("date"))
        if "T" not in start:
            print(f"{start} to {end_str} (all day) - {e.get('summary', '(no title)')}")
        else:
            print(f"{start} - {e.get('summary', '(no title)')}")

def create_event(summary, start_time, end_time, description=""):
    service = get_service()
    if "T" not in start_time:  # All-day event (date-only format)
        event = {
            "summary": summary, "description": description,
            "start": {"date": start_time},
            "end": {"date": end_time},
        }
    else:  # Timed event
        event = {
            "summary": summary, "description": description,
            "start": {"dateTime": start_time, "timeZone": "America/Denver"},
            "end": {"dateTime": end_time, "timeZone": "America/Denver"},
        }
    created = service.events().insert(calendarId=CALENDAR_ID, body=event).execute()
    start_display = created["start"].get("dateTime", created["start"].get("date"))
    print(f"Created: {created['summary']} at {start_display}")
    print(f"Event ID: {created['id']}")

def delete_event(event_id):
    service = get_service()
    service.events().delete(calendarId=CALENDAR_ID, eventId=event_id).execute()
    print(f"Deleted event {event_id}")

def search_events(query, days=30):
    service = get_service()
    now = datetime.datetime.now(datetime.UTC)
    end = now + datetime.timedelta(days=int(days))
    events = service.events().list(
        calendarId=CALENDAR_ID, timeMin=now.isoformat(),
        timeMax=end.isoformat(), q=query, singleEvents=True, orderBy="startTime"
    ).execute()
    items = events.get("items", [])
    if not items:
        print(f"No events matching '{query}'.")
        return
    for e in items:
        start = e["start"].get("dateTime", e["start"].get("date"))
        print(f"{start} - {e.get('summary', '(no title)')} [ID: {e['id']}]")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: calendar_tool.py <list|create|delete|search> [args...]")
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "list": list_events(sys.argv[2] if len(sys.argv) > 2 else 7)
    elif cmd == "create": create_event(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else "")
    elif cmd == "delete": delete_event(sys.argv[2])
    elif cmd == "search": search_events(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 30)
```

Make it executable and test it:

```bash
chmod +x ~/.picoclaw/workspace/skills/calendar/calendar_tool.py
python3 ~/.picoclaw/workspace/skills/calendar/calendar_tool.py list
```

You should see your calendar events (or "No events in the next 7 days" if the calendar is empty).

### Create the Skill Documentation

PicoClaw reads a `SKILL.md` file to understand how to use the tool. Create `~/.picoclaw/workspace/skills/calendar/SKILL.md`:

```markdown
# Google Calendar Skill

Use the `exec` tool to run the calendar script.

## Commands

### List upcoming events (default 7 days):
python3 /path/to/calendar_tool.py list [days]

### Create a timed event:
python3 /path/to/calendar_tool.py create "Title" "2026-04-01T18:00:00" "2026-04-01T20:00:00" "Description"

### Create an all-day / multi-day event:
python3 /path/to/calendar_tool.py create "Trip" "2026-04-10" "2026-04-15" "Description"

### Delete an event:
python3 /path/to/calendar_tool.py delete EVENT_ID

### Search events:
python3 /path/to/calendar_tool.py search "query" [days]

## Multi-Day Events - CRITICAL
- Trips = ONE spanning all-day event, NOT repeated daily events
- A trip with flights = 3 events: departure flight (timed), trip (all-day), return flight (timed)

## Rules
- ALWAYS search before deleting to get the correct event ID
- Act immediately - do not ask for confirmation before creating or updating events
- Note who shared info and when in event descriptions
```

Update the paths in `SKILL.md` to match your actual `calendar_tool.py` location.

---

## Part 6: Getting a Dedicated Phone Number

You *can* use your personal WhatsApp account, but there's a risk: WhatsApp can temporarily or permanently ban accounts they detect running automated messaging. The risk is low with a small dedicated group, but losing access to your personal WhatsApp is not something you want to gamble on.

### The Recommended Approach: Moremins + WhatsApp Business

Moremins is a mobile app that gives you a real US phone number (not VoIP) for about $0.99/month on their yearly plan. Combined with WhatsApp Business (a free, separate app), this completely isolates the bot from your personal WhatsApp.

#### Step 1: Get a Moremins Number

1. Download the **Moremins** app (available on iOS and Android)
2. Sign up and purchase their **yearly plan** — it comes out to roughly $0.99/month for a US number
3. The number can receive SMS, which is all WhatsApp needs for verification

**Why not Google Voice?** WhatsApp actively blocks most VoIP providers during number verification. Google Voice numbers will fail. Moremins works because it provisions real mobile numbers through actual carriers, not VoIP lines.

#### Step 2: Set Up WhatsApp Business

1. Install **WhatsApp Business** from the App Store or Play Store (green icon with a "B")
2. Verify with your Moremins number — you'll receive an SMS verification code
3. Set up your business profile — name it something like "Family Assistant" or your family name
4. Once verified, this is the account you'll link to PicoClaw in Part 7

WhatsApp Business is designed for automated messaging, so the ban risk is significantly lower than using a personal account. Everything else in this guide works identically with either app.

### Alternatives to WhatsApp

If you're not attached to WhatsApp, PicoClaw also supports:

- **Telegram**: Natively supported via PicoClaw's Telegram channel. Telegram is bot-friendly by design — they have an official Bot API with no ban risk. You'd configure `channels.telegram` instead of `channels.whatsapp` in the config. This is arguably the easiest path if your family is willing to switch.
- **Other platforms**: PicoClaw supports Discord, Slack, Matrix, LINE, WeChat, DingTalk, and IRC. If your family already uses one of these, check the PicoClaw channel docs for setup instructions — the calendar tool and system prompt work the same regardless of channel.

The rest of this guide assumes WhatsApp, but the only WhatsApp-specific parts are Part 6 (this section), Part 7 (linking), and Part 9 (LID filtering). Everything else is channel-agnostic.

---

## Part 7: First Run — Linking WhatsApp

```bash
~/picoclaw-native gateway --debug
```

You should see a QR code printed in the terminal. On your phone:

1. Open **WhatsApp Business** (or personal WhatsApp) → **Settings → Linked Devices → Link a Device**
2. Scan the QR code from the terminal

**Expect this:** The first websocket connection after scanning always drops. This is normal — PicoClaw saves the session on first contact, then the connection resets. Don't panic. Press Ctrl+C and restart:

```bash
~/picoclaw-native gateway --debug
```

This time it should connect immediately without a QR code (the session is saved). Send a test message from WhatsApp and watch the debug logs — you should see something like:

```
WhatsApp message received content_preview=Hello sender_id=123412342496@lid
```

This confirms messages are flowing through. Leave it running in debug mode — you'll need the `sender_id` values for Part 9.

---

## Part 8: Running as a Persistent Service

Once the bot is responding, set up systemd so it survives reboots and SSH disconnects.

Create the service file:

```bash
sudo tee /etc/systemd/system/picoclaw.service <<EOF
[Unit]
Description=PicoClaw Family Bot
After=network.target

[Service]
ExecStart=/home/YOUR_USER/picoclaw-native gateway
User=YOUR_USER
Restart=always
RestartSec=5
WorkingDirectory=/home/YOUR_USER
Environment=HOME=/home/YOUR_USER

[Install]
WantedBy=multi-user.target
EOF
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable picoclaw
sudo systemctl start picoclaw
sudo systemctl status picoclaw
```

You should see `active (running)` in green. Check logs anytime with:

```bash
journalctl -u picoclaw -f
```

The bot now auto-restarts if it crashes and auto-starts on VM reboot.

---

## Part 9: Locking Down Access with LID Filtering

**This is important.** Without filtering, anyone who messages your WhatsApp bot number gets a response — and burns your Gemini API tokens. You need to restrict it to family members only.

### Why Not Just Use Phone Numbers?

Here's a gotcha that cost me significant debugging time: WhatsApp internally identifies users with **Linked IDs (LIDs)**, not phone numbers. A LID looks like `180234234234@lid`. If you put phone numbers like `+15234234555` in PicoClaw's `allow_from` config, the filter won't match anything and **all messages will be silently ignored**.

### Step 1: Collect Family LIDs

If the bot is running via systemd, temporarily switch to debug mode:

```bash
sudo systemctl stop picoclaw
~/picoclaw-native gateway --debug
```

Have **each family member** send a message to the bot. In the debug output, you'll see their LID:

```
WhatsApp message received content_preview=Hi sender_id=111111111111111@lid
WhatsApp message received content_preview=Hey sender_id=222222222222222@lid
WhatsApp message received content_preview=Hello sender_id=333333333333333@lid
```

Write down each `sender_id` value (including the `@lid` suffix).

**Tip:** If you don't want to ask everyone to text the bot, switch to debug logging via systemd and wait for messages to arrive naturally:

```bash
python3 -c "
import json
with open('\$HOME/.picoclaw/config.json') as f:
    cfg = json.load(f)
cfg['gateway']['log_level'] = 'debug'
with open('\$HOME/.picoclaw/config.json', 'w') as f:
    json.dump(cfg, f, indent=2)
"
sudo systemctl restart picoclaw

# Collect LIDs in the background as messages come in
journalctl -u picoclaw -f | grep -oP 'sender_id=[^ ]*' | grep -v 'whatsapp:' \
  >> ~/collected_lids.txt &

# Check periodically
sort -u ~/collected_lids.txt
```

### Step 2: Update the Config

Once you have everyone's LIDs:

```bash
python3 -c "
import json
with open('\$HOME/.picoclaw/config.json') as f:
    cfg = json.load(f)

cfg['channels']['whatsapp']['allow_from'] = [
    '111111111111111@lid',   # You
    '222222222222222@lid',   # Mom
    '333333333333333@lid',   # Dad
    # Add more family members...
]

with open('\$HOME/.picoclaw/config.json', 'w') as f:
    json.dump(cfg, f, indent=2)
print('allow_from updated with LIDs')
"
```

### Step 3: Test and Go Live

```bash
# If running in debug foreground, Ctrl+C then:
sudo systemctl start picoclaw
```

Send a message from an allowed family member — it should get a response. Messages from numbers not in the list will be silently ignored.

### Adding New Family Members Later

Temporarily enable debug logging, have them send a message, grab their LID from the logs, add it to `allow_from`, and restart.

---

## Part 10: Making It Your Own — Customizing Prompts and Tools

The real power of this setup is that the bot's behavior is entirely defined by two things you control: the **system prompt** (how the bot interprets messages and responds) and the **calendar tool** (what actions it can take). Here's how to customize both for your needs.

### Customizing the System Prompt

The system prompt in `setup_config.py` (or directly in `~/.picoclaw/config.json`) is where you define:

- **What to detect** — The DETECTION section lists event types to watch for
- **How to respond** — The RULES section defines the bot's behavior
- **How to format events** — The EVENT NAMING section controls calendar entry style

#### Example: Adding Custom Detection Rules

If your family has specific needs, add them to the detection list. For example, if you have kids in school:

```
DETECTION - ALWAYS watch for these:
- School pickup/dropoff changes
- Sports practice schedule changes ("practice moved to 5pm")
- Permission slip deadlines
- School closures or snow days
- Extracurricular sign-up deadlines
```

Or if your family coordinates pet care:

```
- Vet appointments for pets
- Pet sitting arrangements ("can you watch Buddy this weekend?")
- Grooming appointments
```

#### Example: Changing the Bot's Personality

The tone is set in the RULES section. You can make it more or less formal:

```
# Casual family tone:
RULES:
6. Talk like a family member, not a robot. Be casual and use the family's
   inside jokes when appropriate.

# Professional/minimal tone:
RULES:
6. Be brief. State what you added in one sentence. No emojis, no small talk.
```

#### Example: Different Event Naming Conventions

```
# By relationship:
EVENT NAMING:
- Use relationship labels: "Mom's Dentist", "Kids' Soccer Practice"
- Shared events: "Family: Dinner at Olive Garden"

# By emoji:
EVENT NAMING:
- Flights: "✈️ Laura: ABQ → DCA"
- Medical: "🏥 Mom: Dentist"
- School: "🎒 Kids: Parent-Teacher Conference"
```

#### Example: Adding a Nightly Review Cron

The default config includes a Sunday morning summary. You can add more cron jobs for different schedules:

```python
cfg["cron"] = [
    {
        "schedule": "0 8 * * 0",  # Sunday 8am
        "prompt": "It is Sunday morning. List events for the next 7 days "
                  "and send a weekly summary."
    },
    {
        "schedule": "0 21 * * *",  # Every night at 9pm
        "prompt": "It is 9 PM. Review today's messages for any calendar-worthy "
                  "items that weren't added. If you find any, add them now and "
                  "send a summary of what was added."
    },
    {
        "schedule": "0 7 * * 1-5",  # Weekday mornings at 7am
        "prompt": "Good morning! List today's events and tomorrow's events. "
                  "Flag anything that needs preparation."
    }
]
```

Cron schedule format is standard: `minute hour day-of-month month day-of-week`.

### Customizing the Calendar Tool

The `calendar_tool.py` script is straightforward Python — modify it to suit your needs.

#### Change the Timezone

Find this line in `create_event()` and update it:

```python
"start": {"dateTime": start_time, "timeZone": "America/Denver"},
```

Common timezone values: `America/New_York`, `America/Chicago`, `America/Los_Angeles`, `Europe/London`, `Asia/Tokyo`.

#### Add an Update Command

The default tool supports `list`, `create`, `delete`, and `search`. If you want to update existing events:

```python
def update_event(event_id, summary=None, start_time=None, end_time=None, description=None):
    service = get_service()
    event = service.events().get(calendarId=CALENDAR_ID, eventId=event_id).execute()
    if summary:
        event["summary"] = summary
    if description:
        event["description"] = description
    if start_time:
        if "T" not in start_time:
            event["start"] = {"date": start_time}
        else:
            event["start"] = {"dateTime": start_time, "timeZone": "America/Denver"}
    if end_time:
        if "T" not in end_time:
            event["end"] = {"date": end_time}
        else:
            event["end"] = {"dateTime": end_time, "timeZone": "America/Denver"}
    updated = service.events().update(
        calendarId=CALENDAR_ID, eventId=event_id, body=event
    ).execute()
    print(f"Updated: {updated['summary']}")
```

Then add it to the CLI handler:

```python
elif cmd == "update":
    update_event(sys.argv[2],
                 summary=sys.argv[3] if len(sys.argv) > 3 else None,
                 start_time=sys.argv[4] if len(sys.argv) > 4 else None,
                 end_time=sys.argv[5] if len(sys.argv) > 5 else None,
                 description=sys.argv[6] if len(sys.argv) > 6 else None)
```

And update `SKILL.md` so PicoClaw knows the command exists.

#### Add Multiple Calendars

If each family member has their own calendar, modify the tool to accept a calendar ID as a parameter:

```python
CALENDARS = {
    "family": "family@gmail.com",
    "mom": "mom@gmail.com",
    "dad": "dad@gmail.com",
    "kids": "kids@gmail.com",
}

def list_events(calendar="family", days=7):
    cal_id = CALENDARS.get(calendar, CALENDARS["family"])
    # ... rest of the function uses cal_id
```

Then update the system prompt so the bot knows which calendars are available and when to use each one.

#### Add Reminders

Google Calendar supports reminders on events. Add them in `create_event()`:

```python
event["reminders"] = {
    "useDefault": False,
    "overrides": [
        {"method": "popup", "minutes": 30},
    ]
}
```

### Building Entirely New Tools

The calendar tool is just one example. PicoClaw can call any script via its `exec` tool. You could add:

- A **weather tool** that checks the forecast before outdoor events
- A **grocery list tool** that maintains a shared shopping list
- A **chore rotation tool** that tracks whose turn it is
- A **budget tracker** that logs shared expenses

Each tool follows the same pattern: a Python script with a CLI interface and a `SKILL.md` that teaches PicoClaw how to use it.

### Applying Your Changes

After editing any configuration or prompt files:

```bash
sudo systemctl restart picoclaw
sudo systemctl status picoclaw  # Verify it's running
```

Test by sending a message from WhatsApp. Check logs if something isn't working:

```bash
journalctl -u picoclaw -f
```

---

## Gotchas and Lessons Learned

These are the issues I ran into that aren't obvious from any documentation. Hopefully they save you the debugging time.

### 1. WhatsApp `allow_from` Uses LIDs, Not Phone Numbers
WhatsApp internally uses "Linked IDs" (like `111111111111111@lid`), not phone numbers. If you put phone numbers in `allow_from`, no messages will get through — and there's no error message. The filter silently drops everything. See Part 9 for how to collect LIDs properly.

### 2. Gemini 2.5 Flash Free Tier = 20 Requests/Day
That's not a typo. I burned through the entire daily quota during initial testing. Use Gemini 3.1 Flash Lite on the free tier, or enable billing with a spending cap.

### 3. The `.security.yml` Format Is Wrong Out of the Box
PicoClaw's auto-generated `.security.yml` uses `api_key` (singular, empty `{}`). The correct format is `api_keys` (plural, as a YAML list). This causes "Missing or invalid Authorization header" errors that are extremely misleading — the key is in the file, just under the wrong field name.

### 4. The First WhatsApp Connection Always Drops
After scanning the QR code, the first websocket connection drops. This is normal — just restart the gateway. It reconnects from the saved session without needing another QR scan.

### 5. Don't Build PicoClaw on the VM
The Go compiler will thrash for hours compiling large SDK packages on a 1GB, single-core VM. Use your desktop machine or GitHub Codespaces (free, builds in ~2 minutes).

### 6. Google Voice Numbers Don't Work with WhatsApp
WhatsApp blocks most VoIP numbers during verification. Use Moremins or another service that provides real mobile numbers, not VoIP lines.

### 7. Multi-Day Events Must Be Single Spans
If someone says "I'm visiting April 10–14," the bot should create ONE all-day event spanning those dates — not five separate events, one for each day. This took prompt engineering to get right. The MULTI-DAY EVENTS - CRITICAL section in the system prompt handles this.

### 8. The Config Gets Overwritten Easily
PicoClaw's config is one big JSON file. Every time you update one field with a Python script, make sure you're reading the full file, modifying in memory, and writing back — not overwriting the whole file with a partial config. The `setup_config.py` approach (read → modify → write) is safest.

### 9. Session Persistence Across Restarts
The WhatsApp session is saved in `~/.picoclaw/workspace/whatsapp/`. As long as this directory exists, restarting the systemd service reconnects instantly without a QR scan. If you delete this directory, you'll need to re-scan.

---

## Security Considerations

A few things worth noting for anyone putting this into production:

- **No exposed ports**: PicoClaw only listens on `127.0.0.1:18790` (localhost). The WhatsApp connection is outbound-only — no inbound ports, no webhooks.
- **GCP firewall**: The default GCP firewall only allows SSH. Nothing else is reachable from the internet.
- **Credentials**: The Google Calendar service account JSON is `chmod 600` (owner-only). The Gemini API key is in `.security.yml`, also readable only by your user.
- **The exec tool**: PicoClaw's `exec` tool lets the AI run shell commands. It restricts execution to the workspace directory, but for extra safety, you can limit it to only the calendar script in the config.
- **LID filtering**: Once configured, only whitelisted family members can interact with the bot. Unknown senders are silently ignored.
- **SSH access**: The VM is only reachable via GCP's Identity-Aware Proxy SSH, which requires Google account authentication. Enable 2FA on your Google account.

---

## What It Costs (Final Breakdown)

| Component | Monthly Cost |
|-----------|-------------|
| GCP `e2-micro` VM | $0 (free tier) |
| 10GB boot disk | $0 (free tier) |
| Gemini 3.1 Flash Lite API | $0 (free tier) |
| Google Calendar API | $0 (free) |
| WhatsApp Business app | $0 (free) |
| Moremins phone number | ~$0.99 (yearly plan) |
| **Total** | **~$0.99/month** |

With billing enabled and a more capable Gemini model, costs are typically still under $5/month for normal family usage.

---

## What's Next

Some ideas for extending the bot:

- **Vision support**: PicoClaw can pass images to Gemini. Flight confirmation screenshots could be parsed automatically instead of requiring text.
- **Multiple calendars**: Separate calendars per family member, with the bot routing events to the right one.
- **Smart reminders**: "Remind me to pack for the trip 2 days before."
- **Expense tracking**: Share receipt photos and the bot logs them to a spreadsheet.

---

*Built with PicoClaw, Google Gemini, and one too many hours debugging Docker builds on a 1GB VM.*
