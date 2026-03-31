# Google Calendar Skill

Use the `exec` tool to run the calendar script.

## Commands

### List upcoming events (next N days, default 7):
```
python3 /home/YOUR_USER/.picoclaw/workspace/skills/calendar/calendar_tool.py list [days]
```

### Create a timed event:
```
python3 /home/YOUR_USER/.picoclaw/workspace/skills/calendar/calendar_tool.py create "MOM: Dentist" "2026-04-01T14:00:00" "2026-04-01T15:00:00" "Dr. Smith, noted by Dad on Mar 30"
```

### Create an all-day / multi-day event:
```
python3 /home/YOUR_USER/.picoclaw/workspace/skills/calendar/calendar_tool.py create "MOM: Trip to Washington DC" "2026-04-10" "2026-04-15" "Staying at hotel, noted by Mom on Mar 30"
```
Use date-only format (no T or time) for all-day events. The end date is exclusive (April 15 means the last day is April 14).

### Delete an event:
```
python3 /home/YOUR_USER/.picoclaw/workspace/skills/calendar/calendar_tool.py delete EVENT_ID
```

### Search for events:
```
python3 /home/YOUR_USER/.picoclaw/workspace/skills/calendar/calendar_tool.py search "query" [days]
```

## Multi-Day Events — CRITICAL
- Trips and vacations = ONE all-day event spanning the full date range
- NEVER repeat the same event on each individual day
- A trip with flights = 3 events: departure flight (timed), trip (all-day spanning), return flight (timed)
- Example: Mom's DC trip April 10-14 with flights:
  1. "MOM: United UA1234: ABQ -> DCA" — timed event on April 10
  2. "MOM: Trip to Washington DC" — all-day April 10 to April 15 (end exclusive)
  3. "MOM: United UA5678: DCA -> ABQ" — timed event on April 14

## Event Naming
- Put person's name first in caps: "MOM: Trip to DC", "DAD & SIS: Trip to Nicaragua"
- Family-wide events need no prefix: "Family Dinner at Olive Garden"
- Tentative: "MOM: TENTATIVE: Trip to Portland"

## Rules
- ALWAYS search before deleting to get the correct event ID
- Act immediately - do not ask for confirmation before creating or updating events
- Note who shared info and when in event descriptions
