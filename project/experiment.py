"""Generate the agreed grids, run the C binary, verify and summarize each trial."""
import csv
import io
import json
import platform
import random
import statistics
import subprocess
import sys
from collections import defaultdict, deque
from pathlib import Path
from figures import charts, example, dashboard

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT/'data', ROOT/'results'
BIN = ROOT/'project/search.out'
ALGS = ('BFS', 'Dijkstra', 'AStar')
SIZES = (50, 100, 200)


def make_grid(n, kind, variant):
    grid = [list('.'*n) for _ in range(n)]
    if kind.startswith('random'):
        p = int(kind[6:])
        rng = random.Random(n*100000 + p*100 + variant)
        for row in grid:
            for j in range(n):
                if rng.randrange(100) < p:
                    row[j] = '#'
    if kind == 'detour':
        # Full-height barriers; successive openings alternate near bottom/top.
        for i in range(1, 4 + variant):
            col = i*n//(4+variant)
            gap = n-2 if i%2 else 1
            for r in range(n):
                if r != gap:
                    grid[r][col] = '#'
    grid[0][0] = grid[-1][-1] = '.'
    return [''.join(row) for row in grid]


def write_grid(path, grid):
    path.write_text(str(len(grid))+'\n'+'\n'.join(grid)+'\n', encoding='ascii')


def reference(grid):
    """Independent Python distance oracle, including the unreachable case."""
    n = len(grid)
    q = deque([(0, 0, 0)])
    seen = {(0, 0)}
    while q:
        r, c, d = q.popleft()
        if (r, c) == (n-1, n-1):
            return d
        for y,x in ((r+1,c),(r,c-1),(r-1,c),(r,c+1)):
            if 0<=y<n and 0<=x<n and grid[y][x]=='.' and (y,x) not in seen:
                q.append((y,x,d+1))
                seen.add((y,x))
    return -1


def run(gridfile, repeats, trace=None):
    cmd = [str(BIN), str(gridfile), str(repeats)]
    if trace:
        cmd.append(str(trace))
    return list(csv.DictReader(io.StringIO(subprocess.check_output(cmd, text=True))))


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def main():
    DATA.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    raw, groups, map_means = [], defaultdict(list), []
    for n in SIZES:
        for kind, count in [('open',1),('random20',10),('random35',10),('detour',3)]:
            for v in range(count):
                name = f'{kind}_{n}_{v:02d}'
                grid = make_grid(n,kind,v)
                file = DATA/(name+'.txt')
                write_grid(file,grid)
                expected = reference(grid)
                demo = n==50 and kind=='detour' and v==0
                rows = run(file,10,OUT/'demo' if demo else None)
                if len(rows)!=30:
                    raise RuntimeError(f'missing rows: {name}')
                for row in rows:
                    if int(row['length'])!=expected or int(row['reachable'])!=int(expected>=0):
                        raise RuntimeError(f'incorrect result: {name} {row}')
                    raw.append(dict(map_id=name,size=n,kind=kind,**row))
                for alg in ALGS:
                    vals=[r for r in rows if r['algorithm']==alg]
                    if {int(r['repeat']) for r in vals}!=set(range(1,11)) or len({r['expanded'] for r in vals})!=1:
                        raise RuntimeError(f'inconsistent repeats: {name} {alg}')
                    record=dict(map_id=name,size=n,kind=kind,algorithm=alg,reachable=int(expected>=0),
                                length=expected,expanded=int(vals[0]['expanded']),
                                time_ms=statistics.mean(float(r['time_ms']) for r in vals))
                    map_means.append(record)
                    groups[(n,kind,record['reachable'],alg)].append(record)
    summary=[]
    for (n,kind,reach,alg),records in groups.items():
        summary.append(dict(size=n,kind=kind,reachable=reach,algorithm=alg,maps=len(records),
            time_ms=statistics.mean(r['time_ms'] for r in records),
            expanded=statistics.mean(r['expanded'] for r in records)))
    write_csv(OUT/'trials.csv',raw)
    write_csv(OUT/'maps.csv',map_means)
    write_csv(OUT/'summary.csv',summary)
    (OUT/'environment.txt').write_text(f'{platform.platform()}\n{platform.machine()}\nPython {sys.version}\n',encoding='utf8')
    charts(OUT,summary)
    demo_rows=[r for r in map_means if r['map_id']=='detour_50_00']
    example(OUT,demo_rows)
    dashboard(OUT)
    print('Verified: 72 maps | 3 algorithms | 10 repeats | 2160 trials')
    print('Example: detour_50_00 (mean of 10 runs)')
    print('Algorithm     Length  Expanded   Mean (ms)')
    for r in demo_rows:
        print(f"{r['algorithm']:10} {r['length']:8} {r['expanded']:9} {r['time_ms']:11.5f}")
    print('Figures: results/report.html  |  Raw data: results/trials.csv')

if __name__=='__main__':
    main()
