#!/usr/bin/env python3
"""
Subscribe a Google Calendar Service Account to a calendar and test access.

Prerequisites:
    pip3 install --break-system-packages google-api-python-client google-auth

Usage:
    python3 subscribe_calendar.py

Set CREDS_FILE and CALENDAR_ID in your .env file or environment.
"""
import os
import datetime
from google.oauth2 import service_account
from googleapiclient.discovery import build

CREDS_FILE = os.environ.get("CREDS_FILE", "google-calendar-credentials.json")
CALENDAR_ID = os.environ.get("CALENDAR_ID", "your-email@gmail.com")

creds = service_account.Credentials.from_service_account_file(
    CREDS_FILE, scopes=["https://www.googleapis.com/auth/calendar"]
)
service = build("calendar", "v3", credentials=creds)

# Subscribe the service account to the calendar
try:
    service.calendarList().insert(body={"id": CALENDAR_ID}).execute()
    print(f"Subscribed to calendar: {CALENDAR_ID}")
except Exception as e:
    if "Already Exists" in str(e):
        print(f"Already subscribed to: {CALENDAR_ID}")
    else:
        raise

# Test: list upcoming events
now = datetime.datetime.now(datetime.UTC).isoformat()
events = service.events().list(
    calendarId=CALENDAR_ID,
    timeMin=now,
    maxResults=5,
    singleEvents=True,
    orderBy="startTime"
).execute()

print(f"\nUpcoming events:")
for event in events.get("items", []):
    start = event["start"].get("dateTime", event["start"].get("date"))
    print(f"  {start} -- {event.get('summary', '(no title)')}")
if not events.get("items"):
    print("  (no upcoming events)")

print("\nCalendar access is working!")