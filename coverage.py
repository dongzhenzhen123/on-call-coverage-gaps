"""Find UTC gaps in a quiet-hours window covered by zero or more accepted backup intervals."""
import argparse
from datetime import datetime, timedelta, timezone
import json


def instant(value):
    if not isinstance(value, str):
        raise ValueError("Timestamps must be strings with explicit UTC offsets")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.utcoffset() is None:
        raise ValueError("Supply an explicit UTC offset on every timestamp")
    return parsed.astimezone(timezone.utc)


def interval(row):
    if not isinstance(row, list) or len(row) != 2:
        raise ValueError("Each interval must be a pair of timestamps")
    start, end = map(instant, row)
    if start >= end:
        raise ValueError("Every end must follow its start")
    return start, end


def free_intervals(window, reservations):
    """Subtract sorted UTC reservations from a half-open time window."""
    start, end = window
    cursor = start
    gaps = []
    for a, b in reservations:
        if b <= cursor or a >= end:
            continue
        if a > cursor:
            gaps.append((cursor, a))
        cursor = min(end, b)
    if cursor < end:
        gaps.append((cursor, end))
    return gaps


def schedule(data):
    if not isinstance(data, dict) or not isinstance(data.get("backups"), list):
        raise ValueError("Expected a window and a backups array")
    window = interval(data.get("window"))
    gaps = free_intervals(window, sorted(interval(row) for row in data["backups"]))
    return window, gaps


def evaluate(data):
    """Return uncovered half-open intervals within the requested window."""
    (start, end), gaps = schedule(data)
    missing = sum((b - a).total_seconds() for a, b in gaps)
    return {"window_minutes": (end - start).total_seconds() / 60,
            "uncovered_minutes": missing / 60,
            "uncovered_utc": [[a.isoformat(), b.isoformat()] for a, b in gaps]}


def handoff(data, minutes):
    """Find continuous shared windows long enough for one handoff."""
    if type(minutes) is not int or not 1 <= minutes <= 1440:
        raise ValueError("Handoff duration must be a whole number from 1 to 1440 minutes")
    window, gaps = schedule(data)
    shared = free_intervals(window, gaps)
    required = timedelta(minutes=minutes)
    return {
        "required_minutes": minutes,
        "shared_minutes": sum((b - a for a, b in shared), timedelta()).total_seconds() / 60,
        "eligible_windows_utc": [
            {"start": a.isoformat(), "end": b.isoformat(), "latest_start": (b - required).isoformat()}
            for a, b in shared if b - a >= required
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("json_file", help="JSON file containing window and backups")
    parser.add_argument("--handoff-minutes", type=int,
                        help="Find shared windows for a handoff of this duration")
    args = parser.parse_args()
    try:
        with open(args.json_file, encoding="utf-8-sig") as source:
            data = json.load(source)
        result = evaluate(data) if args.handoff_minutes is None else handoff(data, args.handoff_minutes)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
