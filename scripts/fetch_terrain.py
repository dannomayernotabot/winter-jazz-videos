"""Real relief and winter ground cover around Steamboat: AWS elevation tiles, a cloud-free snow-season Sentinel-2 scene, mapped ski runs."""
import io, json, math, os, sys, urllib.request as U, numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'steamboat')
get = lambda u: U.urlopen(U.Request(u, headers={'User-Agent': 'terrain-fetch/1.0'}), timeout=60).read()
def tiles(z, bb, name):
    """Terrarium elevation mosaic for lon/lat box bb -> npz with heights and web-mercator pixel origin."""
    n = 2 ** z; X = lambda lo: (lo + 180) / 360 * n; Y = lambda la: (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * n
    x0, x1, y0, y1 = int(X(bb[0])), int(X(bb[2])), int(Y(bb[3])), int(Y(bb[1])); H = np.zeros(((y1 - y0 + 1) * 256, (x1 - x0 + 1) * 256), 'f4')
    def one(t): a = np.asarray(Image.open(io.BytesIO(get(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{t[0]}/{t[1]}.png'))).convert('RGB'), 'f4'); return t, a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    with ThreadPoolExecutor(6) as ex:
        for (x, y), h in ex.map(one, [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]): H[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = h
    np.savez_compressed(f'{OUT}/{name}.npz', h=H, z=z, x0=x0, y0=y0); print(name, H.shape, H.min(), H.max(), flush=True)
def scene():
    """Clearest snow-season Sentinel-2 pass: ranks by cloud cover, reads only our window from the cloud-optimised files."""
    import rasterio, re; from rasterio.warp import transform_bounds; from rasterio.windows import from_bounds
    R = 'https://sentinel-cogs.s3.us-west-2.amazonaws.com/'; ids = []
    for ym in ('2024/1', '2024/2', '2025/1', '2025/2', '2026/1', '2026/2'): ids += [p for p in re.findall(r'<Prefix>([^<]+)</Prefix>', get(f'{R}?list-type=2&delimiter=/&prefix=sentinel-s2-l2a-cogs/13/T/CE/{ym}/').decode()) if 'L2A' in p]
    def cc(p):
        try: j = json.loads(get(R + p + p.split('/')[-2] + '.json')); q = j['properties']; return q.get('eo:cloud_cover', 100), q.get('s2:nodata_pixel_percentage', 0), p
        except Exception as e: return 101, 0, p
    with ThreadPoolExecutor(6) as ex: L = sorted(ex.map(cc, ids))
    print(L[:8]); bb = (-106.90, 40.41, -106.68, 40.53)
    for c, nd, p in L[:12]:
        with rasterio.open(R + p + 'TCI.tif') as d:
            w = from_bounds(*transform_bounds('EPSG:4326', d.crs, *bb), d.transform).round_offsets().round_lengths(); a = d.read(window=w); print(p, c, a.shape, (a.max(0) == 0).mean(), a.mean(), flush=True)
            if (a.max(0) == 0).mean() < .01: np.savez_compressed(f'{OUT}/s2.npz', rgb=np.moveaxis(a, 0, -1), t=np.array(d.window_transform(w))[:6], epsg=d.crs.to_epsg()); Image.fromarray(np.moveaxis(a, 0, -1)).save(f'{OUT}/s2.png'); return
if __name__ == '__main__':
    tiles(13, (-106.95, 40.39, -106.68, 40.55), 'dem_far'); tiles(15, (-106.86, 40.465, -106.81, 40.50), 'dem_near'); scene()
