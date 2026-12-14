# London Tube Challenge planner (first pass, 14 Dec 2026)

Target: 272 stations, record 17:46:48 (Robin Otter & Thomas Sheat, 10 Aug 2024). Must stop at every station
(passing through does not count), runs and scheduled public transport allowed, weekday attempt, in person.

Pipeline (engine copied from the NYC planner, same model and tools):
  python3 src/fetch_tfl.py raw/                     # TfL Unified API, no key (set TFL_APP_KEY to use one)
  python3 src/convert_tfl.py raw/ gtfs_lu/          # -> GTFS-like files + coverage.json (stop group -> station)
  COVERAGE=gtfs_lu/coverage.json python3 src/build_network.py gtfs_lu data
  ./bin/tables data 0 tab/s0 ; ./bin/tables data 4 tab/k4
  ACCEPT=rrt ./bin/solve data tab/s0 540 1 out.txt static 40 1 60 30 -1 0 570 780   # start 04:45-06:30
  python3 src/report.py data out.txt out

Model: a station may have several network stops, one per group of lines sharing platforms there (e.g. King's Cross:
sub-surface / Northern / Piccadilly / Victoria); visiting any of them counts (coverage.json, COVERAGE env in
build_network). Interchange 240 s within a station and 360 s between stations of one TfL hub, before XFER_FACTOR.

## Status (14 Dec, 02:00 ET)
* With the full timetable (every station, both directions, via the API key) and TfL journey-planner bus times between
  574 pairs of branch ends/junctions: best routes 18:16 and 18:22 if every train is on time (record 17:46:48),
  start Heathrow T5 ~06:00-06:30, finish Upminster ~00:20-00:45. 8-minute searches only.
* Data rebuild: TFL_APP_KEY=... ALL_STATIONS=1 python3 src/fetch_tfl.py raw_all ; python3 src/convert_tfl.py raw_all gtfs_lu2
  TFL_APP_KEY=... python3 src/fetch_bus.py data/net.json raw_bus bus_edges.json
  COVERAGE=gtfs_lu2/coverage.json BUS_EDGES=bus_edges.json python3 src/build_network.py gtfs_lu2 data
* Bus hops appear as "run" legs in reports (they include walking to the stop and the wait).

## Status (first pass, superseded)
* All 272 stations covered; 79 required pieces (NYC: 158); tables build in 5 s.
* Best so far ~24 h: the solver's time-independent estimate is ~19:13, which does not fit in the ~05:00-00:30 service
  day, so routes spill into the overnight closure. Riding each required piece once already takes ~13.2 h.
* Kensington Olympia: in this data, weekday trains only DEPART Olympia (05:49-07:20, 20:14, 20:40); none arrive.

## Next, in order
1. Full timetable (TfL key -> journey-planner-timetables.zip, TransXChange). The open API only gives trains from each
   line's main terminals: short workings and trains into Olympia are missing, so frequencies are understated.
2. Buses between branch ends (allowed; London record routes rely on them); not modelled yet.
3. London transfer calibration (e.g. Mile End Central/District is cross-platform but modelled as a 2-min change).
4. Long search (run_search-style driver from the NYC repo) once 1-3 are in.
