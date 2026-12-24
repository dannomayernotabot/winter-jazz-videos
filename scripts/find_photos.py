"""Finds freely licensed reference photos on Wikimedia Commons, one polite request at a time."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request as U
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'steamboat', 'ref', 'commons'); os.makedirs(OUT, exist_ok=True)
Q = sys.argv[1:] or ['Steamboat Springs Lincoln Avenue', 'Howelsen Hill', 'Steamboat Springs downtown winter', 'Steamboat Springs Colorado street', 'Howelsen Hill ski jump']
def get(u):
    for k in range(5):
        try: return U.urlopen(U.Request(u, headers={'User-Agent': 'reference-photo-finder/1.0 (non-commercial script)'}), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            w = int(e.headers.get('Retry-After') or 0) or 30 * (k + 1); print('429, waiting', w, flush=True)
            if w > 300: raise
            time.sleep(w + 1)
    raise SystemExit('still rate limited; stopping')
seen = {}
for q in Q:
    j = json.loads(get('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(dict(action='query', format='json', maxlag=5, generator='search', gsrnamespace=6, gsrlimit=30, gsrsearch=q + ' filetype:bitmap', prop='imageinfo', iiprop='url|extmetadata', iiurlwidth=1024))))
    for p in (j.get('query') or {}).get('pages', {}).values(): i = p['imageinfo'][0]; seen[p['title']] = dict(u=i['thumburl'], lic=i['extmetadata'].get('LicenseShortName', {}).get('value'))
    print(q, len(seen), flush=True); time.sleep(10)
json.dump(seen, open(f'{OUT}/index.json', 'w'), indent=1); print(*seen, sep='\n')
