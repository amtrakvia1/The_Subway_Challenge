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
