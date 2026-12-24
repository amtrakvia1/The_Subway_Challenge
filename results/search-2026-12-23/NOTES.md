# 23-24 Dec 2026: making the weekday route survivable

Starting point: r655850 (17:45:00, results/search-2026-12-19) finishes on the last District train at 00:00, so 40 of its
trains cost a night if missed.

New solver options (src/solve.cpp): END_BY=HH:MM, LATE_W=w adds w ticks of cost per tick the route finishes after END_BY.
Table fix (src/tables.cpp): targeted margins (tables mode -2, SLACKMAP) now also apply to the first boarding of a segment.

| route | on time | start -> finish | Olympia | trains costing a night if missed |
|---|---|---|---|---|
| r655850 | 17:45 | 06:15 -> 00:00 | 07:20 | 40 |
| e_202 (END_BY=23:15) | 17:52 | 04:58 -> 22:50 | 07:20, 30 s spare | 10 (all before Olympia) |
| e_242 (+10 min margin at Olympia, koy_slack.bin) | 18:47 | 04:58 -> 23:45 | 06:11 | 20 |

Kensington Olympia decides the weekday route: trains only 05:49-07:20 and ~19:59-20:40. Missing the 07:20 and
re-planning everything after it finishes ~7 h late (the evening trains do not fit back into the day).
The record (10 Aug 2024) was set on a Saturday, when Olympia has trains all day -> next: Saturday timetable.

## Follow-up (24 Dec)
* Smaller Olympia margins, refining from e_202 with END_BY=23:15: 3 min (koy_slack_6) and 5 min (koy_slack_10) both
  end in overnight-wrap routes (24:06). On weekdays the 07:20 is reachable only by arriving at the last moment; a safe
  Olympia costs about an hour (e_242, 18:47).
* Saturday attempt blocked for now: on 24 Dec the TfL API serves the Christmas timetable (7 of 11 lines have only a
  special "Daily" schedule, no Saturday or weekday). Re-fetch after the holiday service ends (early January):
    TFL_APP_KEY=... ALL_STATIONS=1 python3 src/fetch_tfl.py raw_all     (LINES=a,b to split across processes)
    SERVICE=saturday python3 src/convert_tfl.py raw_all gtfs_sat
  Check first that the files' schedules include 'Saturday (also Good Friday)' / 'Saturdays and Public Holidays'.
  Keep a compressed copy of raw_all this time (the Dec 14 raw download was lost with a workspace reset).
