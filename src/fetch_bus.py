#!/usr/bin/env python3
"""Bus (+walk) journey times between pairs of branch ends / junctions, from the TfL journey planner (needs TFL_APP_KEY).
Times include waiting for the bus from the requested departure time. Writes bus_edges.json: [[stopA, stopB, seconds], ...]
usage: fetch_bus.py data/net.json raw_bus/ bus_edges.json"""
import sys, os, json, math, itertools, subprocess, time, datetime, statistics
net, out, res = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
KEY = os.environ['TFL_APP_KEY']; DATE = '20261215'; TIMES = ('0730', '1230', '1800')
st = json.load(open(net))['stations']
seen, pts = set(), []
for i, s in enumerate(st):
    if s['portal'] and s['true'] not in seen: seen.add(s['true']); pts.append(i)
def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (st[a]['lat'], st[a]['lon'], st[b]['lat'], st[b]['lon']))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))
central = lambda i: abs(st[i]['lat'] - 51.51) + abs(st[i]['lon'] + 0.12) <= 0.06
pairs = [(a, b) for a, b in itertools.combinations(pts, 2) if 1.0 <= km(a, b) <= 6.0 and not (central(a) and central(b))]
edges = []
SH = os.environ.get('SHARD')
for n, (a, b) in enumerate(pairs):
    if SH and n % int(SH.split('/')[1]) != int(SH.split('/')[0]): continue
    durs = []
    for T in TIMES:
        f = f"{out}/{st[a]['id']}_{st[b]['id']}_{T}.json"
        if not os.path.exists(f):
            url = (f"https://api.tfl.gov.uk/Journey/JourneyResults/{st[a]['lat']},{st[a]['lon']}/to/{st[b]['lat']},{st[b]['lon']}"
                   f"?mode=bus,walking&date={DATE}&time={T}&timeIs=Departing&journeyPreference=leasttime&app_key={KEY}")
            r = subprocess.run(['curl', '-s', '-m', '40', url], capture_output=True, text=True).stdout
            try:
                js = json.loads(r).get('journeys', [])
            except Exception:
                js = []
            best = None
            for j in js:
                arr = datetime.datetime.fromisoformat(j['arrivalDateTime'])
                req = datetime.datetime.strptime(DATE + T, '%Y%m%d%H%M')
                sec = int((arr - req).total_seconds())
                if best is None or sec < best: best = sec
            json.dump({'sec': best}, open(f, 'w')); time.sleep(0.12)
        v = json.load(open(f))['sec']
        if v: durs.append(v)
    if durs: edges.append([st[a]['id'], st[b]['id'], int(statistics.median(durs))])
    if n % 50 == 0: print(n, '/', len(pairs), flush=True)
json.dump(edges, open(res, 'w'))
print(len(edges), 'bus edges written to', res)
