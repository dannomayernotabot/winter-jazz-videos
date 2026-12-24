"""Real Steamboat map data in street coordinates: s = metres along Lincoln Avenue heading southeast (towards Mt. Werner)
from 11th Street, d = metres to the right of the centreline (+ = southwest, odd numbers, river side)."""
import json, math, os, re
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'steamboat')
LAT, LON = 40.4866, -106.8354; KX = 111320 * math.cos(math.radians(LAT)); KY = 111132
P0 = (-106.8402267, 40.4894447); P1 = (-106.8303332, 40.4835838)            # two points on the straight centreline
en = lambda p: ((p[0] - P0[0]) * KX, (p[1] - P0[1]) * KY)
L = math.hypot(*en(P1)); T = (en(P1)[0] / L, en(P1)[1] / L); N = (T[1], -T[0])  # right-hand normal when heading along T
def sd(p): e = en(p); return e[0] * T[0] + e[1] * T[1], e[0] * N[0] + e[1] * N[1]
def lonlat(s, d): x, y = s * T[0] + d * N[0], s * T[1] + d * N[1]; return P0[0] + x / KX, P0[1] + y / KY
load = lambda n: json.load(open(f'{B}/{n}.json'))
def rings(g): return [g['coordinates'][0]] if g['type'] == 'Polygon' else [p[0] for p in g['coordinates']] if g['type'] == 'MultiPolygon' else []
if __name__ == '__main__':
    print('length', round(L), 'heading', round(math.degrees(math.atan2(T[0], T[1])), 1))
    for r in load('roads'):
        n = r.get('name') or ''; g = r['geometry']
        if g['type'] != 'LineString': continue
        q = [sd(p) for p in g['coordinates']]
        if re.search(r'(\d+th|Yampa|Oak) Street|Howelsen|Lincoln', n) and any(-80 < s < 1100 and abs(d) < 45 for s, d in q): print('ROAD', n, [(round(s), round(d)) for s, d in (q[0], q[-1])])
    pl = [(sd(p['geometry']['coordinates']), p) for p in load('places')]
    for side in (-1, 1):
        print('=== ', 'LEFT even NE' if side < 0 else 'RIGHT odd SW'); rows = []
        for b in load('buildings'):
            for r in rings(b['geometry']):
                q = [sd(p) for p in r]; f = min(side * d for s, d in q)
                if 8 < f < 48 and all(side * d > 0 for s, d in q):
                    e = [s for s, d in q if side * d < f + 4]; rows.append((min(e), max(e), f, max(side * d for s, d in q), b.get('height'), b.get('num_floors'), b.get('name'), q))
        for r in sorted(rows, key=lambda r: r[0]):
            if -90 < r[0] < 1000:
                nm = sorted({(a.get('freeform') or '').split(' ')[0] + ':' + (p['name'] or '')[:16] for (s, d), p in pl for a in (p['addresses'] or [{}]) if 'incoln' in (a.get('freeform') or '') and r[0] - 1 < s < r[1] + 1 and side * d > 0 and r[2] - 6 < side * d < r[3] + 3})
                print(f'{r[0]:6.1f}-{r[1]:6.1f} w{r[1]-r[0]:5.1f} set{r[2]:5.1f} dep{r[3]-r[2]:5.1f} h{r[4] or 0:5.1f}', r[6] or '', '|', '; '.join(nm)[:150])
