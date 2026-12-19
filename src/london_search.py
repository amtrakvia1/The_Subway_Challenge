#!/usr/bin/env python3
"""Long unattended London route search. Keeps JOBS solvers busy until the deadline; scores each route; keeps a leaderboard.
usage: london_search.py --hours 4 [--jobs N] [--secs 900] [--init route.txt ...]
Jobs: 70% on tab/s0 (no margin), 30% on tab/k4 (2 min margin on every change); start between 04:45 and 06:30.
Refine mode (--init): every job runs on tab/s0 and starts from one route picked at random from the --init files plus the
leaderboard's 5 best distinct on-time durations (so improvements compound without the pool filling with copies of one route).
rrt threshold T0 is random in {40, 80, 160} ticks (20-80 min of wandering above the best), reheats to T0/2, 120 s cycles:
small thresholds (10-40, 60 s cycles) never left the 18:02 basin in 6 jobs on 19 Dec.
Leaderboard (out/search/leaderboard.csv) is sorted by on-time duration. 'median' uses the NEW YORK delay model as a
stand-in until London delay data exists, so treat it as a rough robustness signal only."""
import argparse, os, json, time, random, subprocess, csv, shutil, glob
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument('--hours', type=float, default=4); ap.add_argument('--jobs', type=int, default=os.cpu_count() or 2)
ap.add_argument('--secs', type=int, default=900)
ap.add_argument('--init', nargs='*', default=[]); a = ap.parse_args()
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = 'out/search'; os.makedirs(OUT + '/runs', exist_ok=True); os.makedirs(OUT + '/top', exist_ok=True)
REC = 17 * 3600 + 46 * 60 + 48; LB = OUT + '/leaderboard.csv'
h = lambda s: '%d:%02d:%02d' % (s // 3600, s % 3600 // 60, s % 60)
F = ['file', 'tables', 'on_time', 'beats_record_by_min', 'median_nycmodel', 'start', 'start_station', 'end_station', 'end_time', 'on_time_s']
def log(*x):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + ' '.join(map(str, x)); print(line, flush=True); open(OUT + '/log.txt', 'a').write(line + '\n')
def board():
    return sorted(csv.DictReader(open(LB)), key=lambda r: int(r['on_time_s'])) if os.path.exists(LB) else []
def score(f, tab):
    d = int(subprocess.run(['./bin/sim', 'data', f, 'dur'], capture_output=True, text=True).stdout)
    mc = np.array([int(x) for x in subprocess.run(['./bin/sim', 'data', f, 'mc', '20', '7', '1.0'], capture_output=True, text=True).stdout.split()])
    mc = np.where(mc > 0, mc, 40 * 3600)
    subprocess.run(['python3', 'src/report.py', 'data', f, f[:-4]], capture_output=True)
    R = json.load(open(f[:-4] + '.json')); S = R['summary']; L = R['legs']
    if S['stations_visited'] != S['stations_total']: log('REJECT missing stations', f); return None
    hm = lambda t: '%02d:%02d' % (t % 86400 // 3600, t % 3600 // 60)
    row = dict(file=f, tables=tab, on_time=h(d), beats_record_by_min=round((REC - d) / 60, 1), median_nycmodel=h(int(np.median(mc))),
               start=hm(L[0]['t0']), start_station=L[0]['from'], end_station=L[-1]['to'], end_time=hm(L[-1]['t1']), on_time_s=d)
    new = not os.path.exists(LB)
    with open(LB, 'a', newline='') as fh:
        w = csv.DictWriter(fh, F)
        if new: w.writeheader()
        w.writerow(row)
    top = board()[:20]; keep = {os.path.basename(r['file']) for r in top}
    for o in glob.glob(OUT + '/top/*'):
        if os.path.basename(o).split('.')[0] + '.txt' not in keep: os.remove(o)
    for r in top:
        for ext in ('.txt', '.md'):
            src = r['file'][:-4] + ext
            if os.path.exists(src): shutil.copy(src, OUT + '/top/' + os.path.basename(src))
    return row
deadline = time.time() + a.hours * 3600; seed = int(time.time()) % 1000000; running = []
log('search start: %.1f h, %d jobs, %d s per job%s' % (a.hours, a.jobs, a.secs, ', refining from ' + ' '.join(a.init) if a.init else ''))
while True:
    while len(running) < a.jobs and time.time() + a.secs < deadline:
        seed += 1; f = '%s/runs/r%06d.txt' % (OUT, seed)
        if a.init:
            seen, pool = set(), []
            for r in board():
                if r['on_time_s'] not in seen and len(pool) < 5: seen.add(r['on_time_s']); pool.append(r['file'])
            tab = 'tab/s0'; init = random.choice(a.init + pool); T0 = random.choice([40, 80, 160]); cyc, Tr = '120', str(T0 // 2); T0 = str(T0)
            log('%s start from %s, T0 %s' % (os.path.basename(f), init, T0))
        else:
            tab = 'tab/s0' if random.random() < 0.7 else 'tab/k4'; init = 'static'; T0, cyc, Tr = '40', '60', '30'
        p = subprocess.Popen(['./bin/solve', 'data', tab, str(a.secs), str(seed), f, init, T0, '1', cyc, Tr, '-1', '0', '570', '780'],
                             env={**os.environ, 'ACCEPT': 'rrt', 'SHARED_TABLES': '1'}, stdout=subprocess.DEVNULL, stderr=open(f[:-4] + '.log', 'w'))
        running.append((p, f, tab))
    if not running: break
    time.sleep(10)
    for job in list(running):
        p, f, tab = job
        if p.poll() is None: continue
        running.remove(job)
        if os.path.exists(f):
            r = score(f, tab)
            if r: log('%s [%s] on time %s (record %+.1f min) | best so far %s' % (os.path.basename(f), tab, r['on_time'], -r['beats_record_by_min'], board()[0]['on_time']))
log('search end. leaderboard: ' + LB)
