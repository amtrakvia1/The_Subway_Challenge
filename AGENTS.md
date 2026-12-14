# Instructions for coding agents: London Tube Challenge planner

Goal: a route through all 272 London Underground stations, stopping at each (passing through does NOT count), faster
than the Guinness record 17:46:48 (Robin Otter & Thomas Sheat, 10 Aug 2024), weekday, in person. Runs and scheduled
buses between stations are allowed; no taxis, bikes or private transport.

Read README.md first. The engine is the same as the NYC planner (branch route-planner of the_subway_challenge).

## Run
    pip install numpy pandas
    ./run_search.sh <hours> [jobs=nproc] [secs_per_job=900]
Builds from the bundled data (gtfs_lu2.tar.gz = TfL timetables converted; bus_edges.json = TfL journey-planner bus
times between 574 pairs of branch ends/junctions), then runs fresh searches until the deadline.
Results: out/search/leaderboard.csv sorted by on-time duration; best 20 routes + itineraries in out/search/top/.
The median_nycmodel column uses the NEW YORK delay model as a stand-in (no London delay data yet).

## Rules
* Travel rules live in src/tables.cpp, src/sim.cpp and tests/pycsa.py and must stay consistent.
* Don't loosen transfer times (src/config.py) or bus times to improve scores without saying so.
* Re-fetching data needs a TfL key in env TFL_APP_KEY (src/fetch_tfl.py with ALL_STATIONS=1, src/fetch_bus.py).
  Never commit the key.

## Report
Top 10 leaderboard rows, how many jobs ran, the best route's itinerary (.md) path, and whether any route beats 17:46:48.
