"""Measure project time and contiguous focus blocks after on-call work and recovery."""
import argparse
from datetime import timedelta
import json

from coverage import free_intervals, interval


def capacity(schedule):
    if not isinstance(schedule, dict):
        raise ValueError("Supply a JSON object")
    for key in ("shifts", "reserved"):
        if not isinstance(schedule.get(key), list):
            raise ValueError(f"{key} must be a list of start/end pairs")
    minutes = schedule.get("focus_minutes")
    if type(minutes) is not int or minutes <= 0 or minutes > 1_440:
        raise ValueError("focus_minutes must be a whole number from 1 to 1440")
    shifts = sorted(interval(row) for row in schedule["shifts"])
    if any(previous[1] > current[0] for previous, current in zip(shifts, shifts[1:])):
        raise ValueError("Use non-overlapping shifts for one person's schedule")
    reserved = sorted(interval(row) for row in schedule["reserved"])
    gaps = [gap for shift in shifts for gap in free_intervals(shift, reserved)]
    paid = sum((end - start for start, end in shifts), timedelta())
    durations = [end - start for start, end in gaps]
    available = sum(durations, timedelta())
    return {
        "scheduled_minutes": paid.total_seconds() / 60,
        "reserved_minutes": (paid - available).total_seconds() / 60,
        "available_minutes": available.total_seconds() / 60,
        "whole_focus_blocks": sum(duration // timedelta(minutes=minutes) for duration in durations),
        "available_utc": [[start.isoformat(), end.isoformat()] for start, end in gaps],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("json_file", help="A schedule with shifts, reserved and focus_minutes")
    args = parser.parse_args()
    try:
        with open(args.json_file, encoding="utf-8-sig") as source:
            print(json.dumps(capacity(json.load(source)), indent=2))
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")
