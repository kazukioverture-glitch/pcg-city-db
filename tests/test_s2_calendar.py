import unittest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from collector.validate_snapshot import write_candidate
from datetime import datetime
from analysis.week_calendar import CALENDAR_ID, S2_CALENDAR_ID, week_period, week_for_event, week_event_ids, season_inputs
from analysis.weekly_delivery import latest_closed_week, generate, publish_current

class SeasonBoundaryTests(unittest.TestCase):
    def test_s2_week_period_and_boundary(self):
        self.assertEqual(tuple(map(str, week_period("W03", S2_CALENDAR_ID))), ("2026-12-14", "2026-12-20"))
        for day, week in [("2026-12-04", "W01"), ("2026-12-07", "W02"), ("2026-12-14", "W03"), ("2027-01-16", "W07")]:
            self.assertEqual(week_for_event(day, S2_CALENDAR_ID), week)
        for day in ["2026-11-30", "2026-12-03", "2027-01-17"]:
            with self.assertRaises(ValueError):
                week_for_event(day, S2_CALENDAR_ID)
        with self.assertRaises(ValueError):
            week_for_event("2026-12-14", CALENDAR_ID)
        with self.assertRaises(ValueError):
            week_period("W13", CALENDAR_ID)
        with self.assertRaises(ValueError):
            week_period("W08", S2_CALENDAR_ID)

    def test_mixed_feed_and_partial_weeks(self):
        days = ["2026-11-15", "2026-11-30", "2026-12-03", "2026-12-04", "2026-12-06", "2027-01-16", "2027-01-17"]
        city = {"season": "2027-S1", "events": [{"event_id": d, "date": d} for d in days]}
        ledger = {"records": [{"event_id": d, "event_date": d} for d in days]}
        c, l = season_inputs(city, ledger, S2_CALENDAR_ID)
        self.assertEqual([e["date"] for e in c["events"]], days[3:6])
        self.assertEqual([e["event_date"] for e in l["records"]], days[3:6])
        self.assertEqual(week_event_ids(city, "W01", S2_CALENDAR_ID), days[3:5])
        self.assertEqual(week_event_ids(city, "W07", S2_CALENDAR_ID), [days[5]])
        self.assertEqual(city["season"], "2027-S1")
        self.assertEqual(len(city["events"]), len(days))

    def test_real_delivery_scopes_current_and_trend_and_protects_raw(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = root / "data"
            data.mkdir()
            events = [{"event_id": str(i), "date": day, "category": "オープン",
                       "placements": [{"rank": 1, "deck_code": "a"}]}
                      for i, day in enumerate(["2026-11-15", "2026-12-10", "2026-12-14", "2026-12-21"])]
            city = {"season": "2027-S1", "updated_at": "2026-12-22T08:00:00+09:00", "events": events}
            decks = {"updated_at": city["updated_at"], "decks": {"a": {
                "total_cards": 60, "cards": [{"count": 60, "name": "基本草エネルギー", "card_id": "x", "section": "エネルギー"}]}}}
            write_candidate(data, city, decks)
            (data / "analysis").mkdir()
            for name in ("event_ledger", "deck_classifications"):
                (data / "analysis" / (name + ".json")).write_text(json.dumps({"records": []}))
            before = {p: p.read_bytes() for p in data.rglob("*.json")}
            def git(args, **kwargs):
                return "" if args[1] == "status" else "a"*40 + "\\n"
            with patch("analysis.weekly_delivery.subprocess.check_output", side_effect=git):
                output = generate(root, data / "analysis/weekly_deliveries", "W03",
                                  datetime.fromisoformat("2026-12-22T12:00:00+09:00"), S2_CALENDAR_ID)
            report = json.loads((output / "report.json").read_text())
            self.assertEqual(report["provenance"]["calendar_id"], S2_CALENDAR_ID)
            self.assertEqual(report["current_week"]["national"]["analysis"]["coverage"]["result_events"], 1)
            self.assertEqual(report["trend"]["national"]["previous_coverage"]["result_events"], 1)
            publish_current(root, output, S2_CALENDAR_ID)
            current = json.loads((output.parent.parent / "current.json").read_text())
            self.assertEqual(current["week_id"], "W03")
            self.assertEqual(current["calendar_id"], S2_CALENDAR_ID)
            self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_latest_closed_week_uses_jst_and_partial_final_week(self):
        self.assertEqual(latest_closed_week(datetime.fromisoformat("2026-12-22T12:00:00+09:00"), S2_CALENDAR_ID), "W03")
        self.assertEqual(latest_closed_week(datetime.fromisoformat("2027-01-19T12:00:00+09:00"), S2_CALENDAR_ID), "W07")
        with self.assertRaises(ValueError):
            latest_closed_week(datetime.fromisoformat("2027-01-26T12:00:00+09:00"), S2_CALENDAR_ID)

if __name__ == "__main__":
    unittest.main()
