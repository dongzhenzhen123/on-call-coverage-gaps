# On-call coverage gaps

Find uncovered minutes and the exact handoff times in a quiet-hours window. The input is a JSON file with a window and any number of confirmed backup intervals. No names or employee records are needed. Python 3.8+ runs the tool offline using its standard library.

```sh
python coverage.py example.json
python -m unittest -v test_coverage
```

The example quiet period starts at 20:00 and ends at 08:00 the following day. Two backups cover 22:00–03:00 and 02:00–06:00. Their one-hour overlap counts once. The remaining gaps are **20:00–22:00 and 06:00–08:00**, or 240 of the window's 720 minutes.

Every interval is a pair of ISO timestamps with explicit UTC offsets. Use the offset in effect at each endpoint, especially on daylight-saving transition nights. The program sorts, clips and merges the proposed intervals and returns half-open uncovered intervals in UTC. An empty backups array means the entire window is uncovered. An inverted or zero-length input interval raises an error. Presence on a calendar alone cannot establish that a backup accepted the handoff.

For a single backup and a copyable handoff message, use the [after-hours coverage gap calculator](https://burnoutpatternguide.com/resources/practical-guides/after-hours-on-call-backup-coverage-gap-calculator.html). MIT licensed.

## Sprint planning after on-call

Run `python capacity.py sprint.json` for one person's schedule. Put paid work intervals in `shifts` and incident follow-up, handoffs, meetings and agreed recovery intervals in `reserved`. Include only time genuinely unavailable for planned work. The program counts overlapping reservations once and clips them to each shift.

In the example, four of eight hours remain. The free intervals last 60, 60 and 120 minutes, so just one 90-minute focus block fits. Adjacent shifts have separate focus budgets. The timestamps carry explicit offsets so daylight-saving changes use elapsed time. The [sprint capacity worksheet](https://burnoutpatternguide.com/resources/practical-guides/software-engineer-on-call-recovery-time-sprint-capacity-worksheet.html) also works from totals when the calendar intervals are unknown.

## Schedule a handoff across time zones

Run `python coverage.py example.json --handoff-minutes 30`. Set `window` to one team's availability and `backups` to the intervals when someone from the receiving team is available. Each timestamp may use its own local UTC offset. The report gives total overlap and the earliest and latest possible start of a continuous 30-minute handoff. With the bundled example there are 480 shared minutes, from 14:00 to 22:00 UTC. The latest start is 21:30 UTC.

Adjacent intervals assume the receiving team can rotate people during the meeting. To require one specific person throughout, supply only that person's intervals. For a quick two-shift estimate, use the [cross-time-zone handoff planner](https://burnoutpatternguide.com/resources/practical-guides/cross-timezone-handoff-overlap-schedule-planner.html).
