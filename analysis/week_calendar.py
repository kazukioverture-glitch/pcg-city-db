"""Season-safe Monday–Sunday City League calendars (JST event dates).

S1 compatibility names are retained. No saved snapshots or forecasts are
rewritten. Calendar periods are full weeks; event eligibility is season-bound.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

CALENDAR_ID = "2027-s1-mon-sun-v1"
S2_CALENDAR_ID = "2027-s2-mon-sun-v1"
SEASON_START = date(2026, 9, 26)
SEASON_END = date(2026, 11, 15)
W01_MONDAY = date(2026, 9, 21)

CALENDARS = {
    CALENDAR_ID: ("2027-S1", SEASON_START, SEASON_END, W01_MONDAY),
    S2_CALENDAR_ID: ("2027-S2", date(2026, 12, 4), date(2027, 1, 16), date(2026, 11, 30)),
}


def calendar_definition(calendar_id=CALENDAR_ID):
    try:
        return CALENDARS[calendar_id]
    except KeyError:
        raise ValueError(f"Unknown calendar: {calendar_id}") from None


def week_period(week_id: str, calendar_id=CALENDAR_ID) -> tuple[date, date]:
    """Return inclusive full-week bounds; reject weeks outside the season."""
    _, first, last, monday = calendar_definition(calendar_id)
    if not isinstance(week_id, str) or not re.fullmatch(r"W[0-9]{2}", week_id):
        raise ValueError("Week ID must be W01 through W99")
    number = int(week_id[1:])
    if number < 1:
        raise ValueError("Week number must be positive")
    start = monday + timedelta(weeks=number - 1)
    end = start + timedelta(days=6)
    if start > last or end < first:
        raise ValueError(f"Week outside {calendar_id}")
    return start, end


def week_for_event(day: date | str, calendar_id=CALENDAR_ID) -> str:
    """Return the season-relative week; reject all out-of-season dates."""
    _, first, last, monday = calendar_definition(calendar_id)
    if isinstance(day, str):
        day = date.fromisoformat(day)
    if not isinstance(day, date) or not first <= day <= last:
        raise ValueError(f"Event outside {calendar_id}")
    return f"W{(day - monday).days // 7 + 1:02d}"


def season_inputs(city, ledger, calendar_id=CALENDAR_ID):
    """Read-only date-scoped views of the mixed collector feed and ledger."""
    season, first, last, _ = calendar_definition(calendar_id)
    def in_season(row, key):
        value = row.get(key)
        return isinstance(value, str) and first <= date.fromisoformat(value) <= last
    events = [e for e in city.get("events", []) if in_season(e, "date")]
    records = [e for e in ledger.get("records", []) if in_season(e, "event_date")]
    return ({**city, "season": season, "season_start": first.isoformat(),
             "event_count": len(events),
             "placement_count": sum(len(e.get("placements", [])) for e in events),
             "events": events},
            {**ledger, "records": records})


def week_event_ids(city: dict, week_id: str, calendar_id=CALENDAR_ID) -> list[str]:
    """Use real event dates and season bounds, before category filtering."""
    start, end = week_period(week_id, calendar_id)
    _, first, last, _ = calendar_definition(calendar_id)
    start, end = max(start, first), min(end, last)
    rows = [e for e in city.get("events", [])
            if e.get("date") and start <= date.fromisoformat(e["date"]) <= end]
    ids = [e["event_id"] for e in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate event IDs in source")
    return sorted(ids)
