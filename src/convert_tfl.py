#!/usr/bin/env python3
"""TfL Unified API timetables -> GTFS-like folder that build_network.py reads.

usage: convert_tfl.py raw/ gtfs_lu/

Modelling:
* A challenge station = one TfL stop id (940GZZLU... plus Nine Elms, Battersea Power Station): 272 of them.
* A network "parent" = (station, group of lines that share platforms there). Lines are grouped at a station when they
  share a neighbouring stop (e.g. Circle / H&C / Metropolitan through King's Cross), otherwise they are separate parents
  joined by an interchange transfer. coverage.json maps parent -> challenge station; visiting any parent counts.
* Platform letter N/S per parent = which side the train is heading to, found by 2-colouring the stop's neighbours so that
  every through train goes from one side to the other.
* Weekday = the 'Monday - Thursday' schedule (else 'Monday - Friday', else 'Mondays'). Hours < 4 are after midnight.
* Interchange times: same station, different line group 240 s; separate stations in one TfL hub (Bank/Monument,
  Paddington, Hammersmith, Edgware Road, ...) 360 s. build_network then applies XFER_FACTOR from config.
"""
import sys, os, json, glob, collections, math

raw, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
WEEKDAY = ('Monday - Thursday', 'Monday - Friday', 'Mondays', 'Friday')
if os.environ.get('SERVICE') == 'saturday':
    WEEKDAY = ('Saturday (also Good Friday)', 'Saturdays and Public Holidays', 'Saturday')   # Friday: after-midnight Night Tube trips dropped

info = {}                                   # stop id -> (name, lat, lon, hub)
for f in glob.glob(raw + '/seq_*.json') + glob.glob(raw + '/tt_*.json'):
    d = json.load(open(f))
    for s in d.get('stations', []) + d.get('stops', []):
        if 'lat' in s and s['id'] not in info:
            info[s['id']] = (s['name'].replace(' Underground Station', ''), s['lat'], s['lon'], s.get('topMostParentId') or s['id'])
    for sp in d.get('stopPointSequences', []):
        for s in sp['stopPoint']:
            info.setdefault(s['id'], (s['name'].replace(' Underground Station', ''), s['lat'], s['lon'], s.get('topMostParentId') or s['id']))

# ---- trips ---------------------------------------------------------------------
trips = []                                  # (line, [(stop, sec)])
for f in sorted(glob.glob(raw + '/tt_*.json')):
    line = os.path.basename(f).split('_')[1]
    d = json.load(open(f)); t = d.get('timetable') or {}
    origin = t.get('departureStopId')
    for r in t.get('routes', []):
        sch = next((s for name in WEEKDAY for s in r['schedules'] if s['name'] == name), None)
        if not sch:
            continue
        iv = {str(si['id']): si['intervals'] for si in r['stationIntervals']}
        for kj in sch['knownJourneys']:
            h, m = int(kj['hour']), int(kj['minute'])
            if h < 4:
                if sch['name'] == 'Friday' and h >= 1: continue      # Night Tube (Fri/Sat only); keep 00:xx end-of-day trains
                h += 24
            dep = h * 3600 + m * 60
            stops = [(origin, dep)]
            for x in iv.get(str(kj['intervalId']), []):
                t2 = dep + int(round(float(x['timeToArrival']) * 2)) * 30       # round to 30 s
                if t2 <= stops[-1][1]: t2 = stops[-1][1] + 30
                stops.append((x['stopId'], t2))
            if len(stops) >= 2:
                trips.append((line, stops))
# drop trips that are suffixes of other trips (the same train seen again from a later station). Times seen from different
# stations differ by up to a minute (departures are given to the minute, intervals separately), so match within 90 s.
seen = collections.defaultdict(list)
for i, (ln, s) in enumerate(trips):
    for k in range(len(s) - 1):
        seen[(ln, s[k][0], s[k + 1][0])].append((s[k][1], i, k))
keep = []
for i, (ln, s) in enumerate(trips):
    t0 = s[0][1]
    dup = any(j != i and k > 0 and abs(t - t0) <= 90 for t, j, k in seen[(ln, s[0][0], s[1][0])])
    if not dup: keep.append(i)
trips = [trips[i] for i in keep]
# exact duplicates
uniq = {}
for ln, s in trips: uniq[(ln, tuple(s))] = (ln, s)
trips = list(uniq.values())

# ---- parents: group lines sharing a neighbour at a station ----------------------
nb = collections.defaultdict(set)           # (stop, line) -> neighbour stops
for ln, s in trips:
    for (a, _), (b, _) in zip(s[:-1], s[1:]):
        nb[(a, ln)].add(b); nb[(b, ln)].add(a)
par = {}
for stop in {k[0] for k in nb}:
    lines = sorted(l for (s, l) in nb if s == stop)
    grp = {l: l for l in lines}
    def find(x):
        while grp[x] != x: x = grp[x]
        return x
    for i, a in enumerate(lines):
        for b in lines[i + 1:]:
            if nb[(stop, a)] & nb[(stop, b)]: grp[find(a)] = find(b)
    roots = sorted({find(l) for l in lines})
    for l in lines:
        par[(stop, l)] = stop[-6:] + ('' if len(roots) == 1 else '_' + str(roots.index(find(l))))
pid = lambda stop, ln: par[(stop, ln)]

# ---- platform sides by 2-colouring through moves ---------------------------------
opp = collections.defaultdict(set)          # parent -> {(W, Y)} neighbours that must be on opposite sides
pn = collections.defaultdict(set)
for ln, s in trips:
    P = [pid(x, ln) for x, _ in s]
    for k in range(len(P)):
        if k > 0: pn[P[k]].add(P[k - 1])
        if k + 1 < len(P): pn[P[k]].add(P[k + 1])
        if 0 < k < len(P) - 1 and P[k - 1] != P[k + 1]: opp[P[k]].add((P[k - 1], P[k + 1]))
side = {}
conflicts = 0
for p, ns in pn.items():
    col = {}
    adj = collections.defaultdict(set)
    for a, b in opp[p]: adj[a].add(b); adj[b].add(a)
    for n0 in sorted(ns):
        if n0 in col: continue
        col[n0] = 0; stack = [n0]
        while stack:
            x = stack.pop()
            for y in adj[x]:
                if y not in col: col[y] = 1 - col[x]; stack.append(y)
                elif col[y] == col[x]: conflicts += 1
    side[p] = col

# ---- write GTFS-like files -------------------------------------------------------
parents = sorted({pid(x, ln) for ln, s in trips for x, _ in s})
p2stop = {}
for ln, s in trips:
    for x, _ in s: p2stop[pid(x, ln)] = x
with open(out + '/stops.txt', 'w') as f:
    f.write('stop_id,stop_name,stop_lat,stop_lon,location_type,parent_station\n')
    for p in parents:
        n, la, lo, _ = info[p2stop[p]]
        lines = sorted(l for (x, l), q in par.items() if q == p)
        label = n if p.find('_') < 0 else '%s (%s)' % (n, '/'.join(lines))
        label = label.replace(',', ' ')
        f.write(f'{p},{label},{la},{lo},1,\n')
        for L in 'NS': f.write(f'{p}{L},{label},{la},{lo},,{p}\n')
fmt = lambda t: '%02d:%02d:%02d' % (t // 3600, t % 3600 // 60, t % 60)
with open(out + '/trips.txt', 'w') as ft, open(out + '/stop_times.txt', 'w') as fs:
    ft.write('route_id,trip_id,service_id,trip_headsign,direction_id,shape_id\n')
    fs.write('trip_id,stop_id,arrival_time,departure_time,stop_sequence\n')
    for i, (ln, s) in enumerate(trips):
        tid = f'{ln}_{i}'
        ft.write(f'{ln},{tid},Weekday,,0,\n')
        P = [pid(x, ln) for x, _ in s]
        for k, ((x, t), p) in enumerate(zip(s, P)):
            if k + 1 < len(P): letter = 'NS'[side[p].get(P[k + 1], 0)]
            else: letter = 'NS'[1 - side[p].get(P[k - 1], 0)]
            fs.write(f'{tid},{p}{letter},{fmt(t)},{fmt(t)},{k + 1}\n')
with open(out + '/transfers.txt', 'w') as f:
    f.write('from_stop_id,to_stop_id,transfer_type,min_transfer_time\n')
    for a in parents:
        for b in parents:
            if a == b: continue
            sa, sb = p2stop[a], p2stop[b]
            if sa == sb: f.write(f'{a},{b},2,240\n')
            elif info[sa][3] == info[sb][3] and info[sa][3].startswith('HUB'): f.write(f'{a},{b},2,360\n')
open(out + '/routes.txt', 'w').write('route_id\n' + '\n'.join(sorted({l for l, _ in trips})) + '\n')
open(out + '/calendar.txt', 'w').write('service_id\nWeekday\n')
json.dump({p: p2stop[p] for p in parents}, open(out + '/coverage.json', 'w'))
json.dump({s: info[s][0] for s in set(p2stop.values())}, open(out + '/station_names.json', 'w'))
print(f'trips {len(trips)}  parents {len(parents)}  challenge stations {len(set(p2stop.values()))}  side conflicts {conflicts}')
print('split stations:', sorted({info[p2stop[p]][0] for p in parents if "_" in p})[:40])
