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
        calendarId=CALENDAR_ID,
        timeMin=now.isoformat(),
        timeMax=end.isoformat(),
        singleEvents=True,
        orderBy="startTime"
    ).execute()
    items = events.get("items", [])
    if not items:
        print(f"No events in the next {days} days.")
        return
    for e in items:
        start = e["start"].get("dateTime", e["start"].get("date"))
        end_str = e["end"].get("dateTime", e["end"].get("date"))
        if "T" not in start:
            print(f"{start} to {end_str} (all day) — {e.get('summary', '(no title)')}")
        else:
            print(f"{start} — {e.get('summary', '(no title)')}")

def create_event(summary, start_time, end_time, description=""):
    service = get_service()
    # Detect all-day events: if no "T" in the time string, treat as date-only
    if "T" not in start_time:
        event = {
            "summary": summary,
            "description": description,
            "start": {"date": start_time},
            "end": {"date": end_time},
        }
    else:
        event = {
            "summary": summary,
            "description": description,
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
        calendarId=CALENDAR_ID,
        timeMin=now.isoformat(),
        timeMax=end.isoformat(),
        q=query,
        singleEvents=True,
        orderBy="startTime"
    ).execute()
    items = events.get("items", [])
    if not items:
        print(f"No events matching '{query}'.")
        return
    for e in items:
        start = e["start"].get("dateTime", e["start"].get("date"))
        print(f"{start} — {e.get('summary', '(no title)')} [ID: {e['id']}]")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: calendar_tool.py <list|create|delete|search> [args...]")
        print("  list [days]              — list events for next N days (default 7)")
        print("  create <summary> <start> <end> [description]")
        print("    Timed event:   create \"Dinner\" \"2026-04-01T18:00:00\" \"2026-04-01T20:00:00\"")
        print("    All-day event: create \"Trip\" \"2026-04-01\" \"2026-04-05\"")
        print("  delete <event_id>")
        print("  search <query> [days]")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "list":
        list_events(sys.argv[2] if len(sys.argv) > 2 else 7)
    elif cmd == "create":
        create_event(sys.argv[2], sys.argv[3], sys.argv[4],
                     sys.argv[5] if len(sys.argv) > 5 else "")
    elif cmd == "delete":
        delete_event(sys.argv[2])
    elif cmd == "search":
        search_events(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 30)
    else:
        print(f"Unknown command: {cmd}")
