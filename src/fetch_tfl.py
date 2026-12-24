#!/usr/bin/env python3
"""Download stop sequences and timetables for all tube lines from the TfL Unified API (no key needed, slow-ish).
usage: fetch_tfl.py raw/          (set TFL_APP_KEY to use a registered key)"""
import sys, os, json, time, subprocess
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
KEY = os.environ.get('TFL_APP_KEY')
def get(path, fn):
    f = os.path.join(out, fn)
    if os.path.exists(f) and os.path.getsize(f) > 100:
        return json.load(open(f))
    url = 'https://api.tfl.gov.uk' + path + (('&' if '?' in path else '?') + 'app_key=' + KEY if KEY else '')
    for attempt in range(5):
        r = subprocess.run(['curl', '-s', '-m', '60', '-w', '\n%{http_code}', url], capture_output=True, text=True)
        body, code = r.stdout.rsplit('\n', 1)
        if code == '200':
            open(f, 'w').write(body); time.sleep(0.13 if KEY else 1.3); return json.loads(body)
        if code.startswith('4') and code != '429':          # not found / bad request: no such timetable, don't retry
            open(f, 'w').write('{}' + ' ' * 120); return None
        time.sleep(10 * (attempt + 1))
    print('FAILED', path, code); return None
lines = [l['id'] for l in get('/Line/Mode/tube', 'lines.json')]
if os.environ.get('LINES'): lines = [l for l in lines if l in os.environ['LINES'].split(',')]
for ln in lines:
    origins = set()
    for d in ('outbound', 'inbound'):
        seq = get(f'/Line/{ln}/Route/Sequence/{d}', f'seq_{ln}_{d}.json')
        if seq:
            for r in seq['orderedLineRoutes']:
                origins.add(r['naptanIds'][0])
    if os.environ.get('ALL_STATIONS'):        # every station, both directions: catches short workings (needs a key)
        stops = set()
        for d in ('outbound', 'inbound'):
            seq = get(f'/Line/{ln}/Route/Sequence/{d}', f'seq_{ln}_{d}.json')
            for r in (seq or {}).get('orderedLineRoutes', []): stops |= set(r['naptanIds'])
        for o in sorted(stops):
            for d in ('outbound', 'inbound'):
                get(f'/Line/{ln}/Timetable/{o}?direction={d}', f'tt_{ln}_{o}_{d}.json')
        print(ln, len(stops), 'stations', flush=True)
    else:
        for o in sorted(origins):
            get(f'/Line/{ln}/Timetable/{o}', f'tt_{ln}_{o}.json')
        print(ln, len(origins), 'origins', flush=True)
