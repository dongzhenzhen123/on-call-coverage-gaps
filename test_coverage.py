import json
from pathlib import Path
import unittest

from coverage import evaluate, handoff
from capacity import capacity


class CoverageTests(unittest.TestCase):
    def test_handoff_with_offsets_and_split_coverage(self):
        data = {"window": ["2026-12-16T22:00+08:00", "2026-12-17T00:00+08:00"],
                "backups": [["2026-12-16T09:10-05:00", "2026-12-16T09:35-05:00"],
                            ["2026-12-16T09:30-05:00", "2026-12-16T09:50-05:00"],
                            ["2026-12-16T15:50Z", "2026-12-16T17:00Z"]]}
        result = handoff(data, 30)
        self.assertEqual(result["shared_minutes"], 50)
        self.assertEqual(result["eligible_windows_utc"], [
            {"start": "2026-12-16T14:10:00+00:00", "end": "2026-12-16T14:50:00+00:00",
             "latest_start": "2026-12-16T14:20:00+00:00"}])
        self.assertEqual(handoff(data, 41)["eligible_windows_utc"], [])
        self.assertEqual(len(handoff(data, 40)["eligible_windows_utc"]), 1)
        self.assertEqual(handoff(dict(data, backups=[]), 1)["shared_minutes"], 0)
        for invalid in (0, -1, 1441, True):
            with self.assertRaises(ValueError):
                handoff(data, invalid)

    def test_sprint_capacity_and_fragmentation(self):
        schedule = json.loads(Path(__file__).with_name("sprint.json").read_text())
        result = capacity(schedule)
        self.assertEqual(result["available_minutes"], 240)
        self.assertEqual(result["reserved_minutes"], 240)
        self.assertEqual(result["whole_focus_blocks"], 1)
        self.assertEqual(len(result["available_utc"]), 3)
        schedule["shifts"] *= 2
        with self.assertRaises(ValueError):
            capacity(schedule)

    def test_capacity_across_clock_change_and_shift_boundary(self):
        data = {"shifts": [["2026-11-01T01:00-04:00", "2026-11-01T01:00-05:00"],
                           ["2026-11-01T01:00-05:00", "2026-11-01T02:00-05:00"]],
                "reserved": [], "focus_minutes": 90}
        self.assertEqual(capacity(data)["available_minutes"], 120)
        self.assertEqual(capacity(data)["whole_focus_blocks"], 0)
        data["reserved"] = [["2026-11-01T04:00Z", "2026-11-01T08:00Z"]]
        self.assertEqual(capacity(data)["available_minutes"], 0)
        data["focus_minutes"] = True
        with self.assertRaises(ValueError):
            capacity(data)

    def test_overlapping_backups_across_midnight(self):
        data = json.loads(Path(__file__).with_name("example.json").read_text())
        result = evaluate(data)
        self.assertEqual((result["window_minutes"], result["uncovered_minutes"]), (720, 240))
        self.assertEqual(result["uncovered_utc"], [
            ["2026-12-10T12:00:00+00:00", "2026-12-10T14:00:00+00:00"],
            ["2026-12-10T22:00:00+00:00", "2026-12-11T00:00:00+00:00"]])
        data["backups"].reverse()
        self.assertEqual(evaluate(data), result)

    def test_bounds_and_offsets(self):
        start, end = "2026-11-01T01:00:00-04:00", "2026-11-01T02:00:00-05:00"
        data = {"window": [start, end], "backups": []}
        self.assertEqual(evaluate(data)["uncovered_minutes"], 120)
        mid = "2026-11-01T06:00:00Z"
        data["backups"] = [["2026-11-01T00:00:00Z", mid], [mid, "2026-11-01T08:00:00Z"]]
        self.assertEqual(evaluate(data)["uncovered_utc"], [])
        data["backups"] = [[end, "2026-11-02T00:00:00Z"]]
        self.assertEqual(evaluate(data)["uncovered_minutes"], 120)

    def test_invalid_intervals(self):
        for row in [[], ["2026-11-01T00:00", "2026-11-02T00:00"],
                    ["2026-11-02T00:00Z", "2026-11-01T00:00Z"]]:
            with self.assertRaises(ValueError):
                evaluate({"window": row, "backups": []})


if __name__ == "__main__":
    unittest.main()
