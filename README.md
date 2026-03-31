# PicoClaw Family Bot — WhatsApp + Google Calendar

See the Medium Article detailing installation: [Medium.com](https://medium.com/@gustavo.chanchien/a-budget-picoclaw-whatsapp-bot-to-manage-my-family-calendar-40d5b5e83e99)

A WhatsApp family assistant that manages your shared Google Calendar. Lives in a dedicated group chat where family members drop event details — flights, appointments, travel plans — and the bot adds them to the calendar immediately. Runs on Google Cloud's free tier for under $1/month.

## What It Does

- **Instant calendar updates** — Send event details and the bot adds them right away, no extra steps
- **Handles corrections** — "Actually that flight is 4/12, not 4/19" and it updates the event
- **Calendar queries** — "What's on this week?" gets a formatted summary
- **Weekly summaries** — Sunday 8am automatic calendar digest
- **Family-only access** — Locked down via WhatsApp LID filtering so strangers can't burn your tokens

## Architecture

```
WhatsApp ↔ PicoClaw (Go binary) ↔ Gemini API
                ↓
        exec tool → calendar_tool.py → Google Calendar API
```

## Quick Start

See [GUIDE.md](GUIDE.md) for the full step-by-step walkthrough, or [MEDIUM.md](MEDIUM.md) for the blog post version.

**TL;DR:**
1. Spin up a GCP `e2-micro` VM (free tier)
2. Build PicoClaw with `-tags whatsapp_native` (use your desktop or Codespaces, not the VM)
3. Get a Gemini API key from aistudio.google.com
4. Create a Google Calendar Service Account and share your calendar
5. Configure PicoClaw with `setup_config.py`
6. Get a dedicated phone number via Moremins + WhatsApp Business (recommended)
7. Link WhatsApp by scanning the QR code
8. Set up systemd for persistence
9. Collect family WhatsApp LIDs and lock down access

## Files

```
├── GUIDE.md                  # Full step-by-step setup guide
├── MEDIUM.md                 # Blog post version
├── README.md                 # This file
├── setup_config.py           # Configures PicoClaw after `onboard`
├── subscribe_calendar.py     # Subscribes service account to your calendar
├── picoclaw.service          # systemd service file
├── .env.example              # Template for environment variables
├── security.yml.example      # Template for ~/.picoclaw/.security.yml
└── skills/
    └── calendar/
        ├── calendar_tool.py  # Google Calendar Python script
        └── SKILL.md          # PicoClaw skill instructions
```

## Setup Checklist

- [ ] GCP VM created (`e2-micro`, free tier)
- [ ] Swap added (1GB — important for 1GB RAM VM)
- [ ] PicoClaw binary built with `whatsapp_native` tag
- [ ] Gemini API key obtained
- [ ] Google Calendar API enabled
- [ ] Service Account created + JSON key downloaded
- [ ] Calendar shared with service account email
- [ ] `calendar_tool.py` tested (`python3 calendar_tool.py list`)
- [ ] PicoClaw config updated (`python3 setup_config.py`)
- [ ] `.security.yml` configured with API key
- [ ] Moremins number + WhatsApp Business set up (recommended)
- [ ] WhatsApp linked (QR code scanned)
- [ ] Family LIDs collected and added to `allow_from` (see Part 9 in GUIDE.md)
- [ ] systemd service enabled

## Cost

| Component | Monthly Cost |
|-----------|-------------|
| GCP `e2-micro` VM | $0 (free tier) |
| Gemini 3.1 Flash Lite API | $0 (free tier) |
| Google Calendar API | $0 |
| WhatsApp Business | $0 |
| Moremins phone number | ~$0.99 (yearly plan) |
| **Total** | **~$0.99/month** |

With billing enabled and a more capable Gemini model, costs are typically still under $5/month.

## Gotchas

- **Don't build on the VM** — use your desktop or Codespaces
- **Use Gemini 3.1 Flash Lite on free tier** — some models have very low free-tier limits
- **Use WhatsApp LIDs in `allow_from`, not phone numbers** — WhatsApp uses internal Linked IDs, not phone numbers (see Part 9)
- **Use WhatsApp Business + Moremins** — protects your personal account from ban risk
- **`.security.yml` uses `api_keys` (plural)** — the auto-generated file gets this wrong and causes "Missing Authorization Header" errors
- **Google Voice numbers don't work** — WhatsApp blocks most VoIP numbers

## License

MIT
