"""Find UTC gaps in a quiet-hours window covered by zero or more accepted backup intervals."""
import argparse
from datetime import datetime, timezone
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


def evaluate(data):
    """Return uncovered half-open intervals within the requested window."""
    if not isinstance(data, dict) or not isinstance(data.get("backups"), list):
        raise ValueError("Expected a window and a backups array")
    start, end = interval(data.get("window"))
    gaps = free_intervals((start, end), sorted(interval(row) for row in data["backups"]))
    missing = sum((b - a).total_seconds() for a, b in gaps)
    return {"window_minutes": (end - start).total_seconds() / 60,
            "uncovered_minutes": missing / 60,
            "uncovered_utc": [[a.isoformat(), b.isoformat()] for a, b in gaps]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("json_file", help="JSON file containing window and backups")
    args = parser.parse_args()
    try:
        with open(args.json_file, encoding="utf-8-sig") as source:
            result = evaluate(json.load(source))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
