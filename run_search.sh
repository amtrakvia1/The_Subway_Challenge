#!/usr/bin/env bash
# London Tube Challenge: build from the bundled data, then search.  ./run_search.sh <hours> [jobs] [secs_per_job] [--init route.txt ...]
set -euo pipefail
cd "$(dirname "$0")"
HOURS=${1:-4}; JOBS=${2:-$(nproc)}; SECS=${3:-900}
mkdir -p bin data tab out
for t in tables solve sim; do
  if [ ! -x bin/$t ] || [ src/$t.cpp -nt bin/$t ]; then g++ -O3 -march=native -fopenmp -o bin/$t src/$t.cpp; fi
done
[ -d gtfs_lu2 ] || tar xzf gtfs_lu2.tar.gz
[ -f data/net.json ] || COVERAGE=gtfs_lu2/coverage.json BUS_EDGES=bus_edges.json python3 src/build_network.py gtfs_lu2 data
[ -f tab/s0_D.bin ] || ./bin/tables data 0 tab/s0
[ -f tab/k4_D.bin ] || ./bin/tables data 4 tab/k4
python3 src/london_search.py --hours "$HOURS" --jobs "$JOBS" --secs "$SECS" "${@:4}"
