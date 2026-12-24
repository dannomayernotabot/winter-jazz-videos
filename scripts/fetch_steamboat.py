"""Real downtown Steamboat Springs from Overture Maps: buildings, businesses, streets, land use."""
import json, os, sys
import pyarrow.fs as fs, pyarrow.dataset as ds, pyarrow.compute as pc
from concurrent.futures import ThreadPoolExecutor
from shapely import from_wkb
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'steamboat'); os.makedirs(OUT, exist_ok=True)
REL = 'overturemaps-us-west-2/release/2026-12-16.0'; BB = (-106.846, 40.474, -106.822, 40.494)
KEEP = dict(buildings=('theme=buildings/type=building', ['id', 'names', 'height', 'num_floors', 'class', 'subtype', 'roof_shape', 'facade_material', 'geometry']), places=('theme=places/type=place', ['id', 'names', 'basic_category', 'confidence', 'addresses', 'geometry']),
            roads=('theme=transportation/type=segment', ['id', 'names', 'subtype', 'class', 'geometry']), land=('theme=base/type=land_use', ['id', 'names', 'class', 'subtype', 'geometry']), addresses=('theme=addresses/type=address', ['id', 'number', 'street', 'unit', 'geometry']))
fs.initialize_s3(fs.S3LogLevel.Error)
def store():
    kw = {}; p = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
    if p: kw['proxy_options'] = p
    ca = '/root/.ccr/ca-bundle.crt'; os.path.exists(ca) and kw.update(tls_ca_file_path=ca); 
    try: return fs.S3FileSystem(anonymous=True, region='us-west-2', **kw)
    except TypeError: kw.pop('tls_ca_file_path', None); return fs.S3FileSystem(anonymous=True, region='us-west-2', **kw)
def run(k):
    path, cols = KEEP[k]; b = lambda n: pc.field('bbox', n); t = ds.dataset(f'{REL}/{path}', filesystem=store(), format='parquet').to_table(columns=cols, filter=(b('xmin') < BB[2]) & (b('xmax') > BB[0]) & (b('ymin') < BB[3]) & (b('ymax') > BB[1]))
    rows = t.to_pylist()
    for r in rows: r['geometry'] = from_wkb(r['geometry']).__geo_interface__; r['name'] = (r.pop('names', None) or {}).get('primary')
    json.dump(rows, open(f'{OUT}/{k}.json', 'w'), default=str); return k, len(rows)
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(run, sys.argv[1:] or KEEP): print(*r, flush=True)
