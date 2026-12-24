"""Open rasters for the whole route, all resampled to one local grid in meters.

Tree heights: Meta and WRI canopy height map, CC BY 4.0. Elevation: Copernicus GLO-30.
Color and tree kind: Copernicus Sentinel-2 L2A, a July scene and a leafless one.
"""
import json, math, sys
import numpy as np, rasterio, mercantile
from rasterio.warp import reproject, Resampling, transform_bounds
from rasterio.transform import from_origin
from rasterio.windows import from_bounds
from route import LAB, Line, START, get

L = Line()
lon = [p[0] for p in L.c]; lat = [p[1] for p in L.c]
CRS = f'+proj=tmerc +lat_0=45.215 +lon_0=25.98 +k=1 +x_0=0 +y_0=0 +datum=WGS84 +units=m'
b = transform_bounds('EPSG:4326', CRS, min(lon) - .02, min(lat) - .016, max(lon) + .02, max(lat) + .016)
x0, y1 = math.floor(b[0] / 640) * 640, math.ceil(b[3] / 640) * 640
W, H = math.ceil((b[2] - x0) / 640) * 640, math.ceil((y1 - b[1]) / 640) * 640
json.dump(dict(crs=CRS, x0=x0, y1=y1, w=W, h=H), open(LAB + 'grid.json', 'w'))
print('area', W, H)


def warp(sources, res, how, dtype='float32', band=1, nodata=None, box=None):
    X0, Y1, w, h = box or (x0, y1, W, H)
    out = np.full((round(h / res), round(w / res)), np.nan, 'float32')
    T = from_origin(X0, Y1, res, res)
    with rasterio.Env(AWS_NO_SIGN_REQUEST='YES', GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MAX_RETRY=6, GDAL_HTTP_RETRY_DELAY=3):
        for s in sources:
            with rasterio.open(s) as r:
                bb = transform_bounds(CRS, r.crs, X0, Y1 - h, X0 + w, Y1)
                wn = from_bounds(*bb, r.transform).round_offsets().round_lengths().intersection(rasterio.windows.Window(0, 0, r.width, r.height))
                a = r.read(band, window=wn).astype('float32')
                if nodata is not None: a[a == nodata] = np.nan
                t = np.full_like(out, np.nan)
                reproject(a, t, src_transform=r.window_transform(wn), src_crs=r.crs, dst_transform=T, dst_crs=CRS, src_nodata=np.nan, dst_nodata=np.nan, resampling=how)
                out = np.where(np.isnan(out), t, out)
    return out


def dem(box, res):
    tiles = ['https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N%02d_00_E0%02d_00_DEM/Copernicus_DSM_COG_10_N%02d_00_E0%02d_00_DEM.tif' % (n, e, n, e) for n in (44, 45) for e in (25, 26)]
    ok = []
    for t in tiles:
        try:
            with rasterio.open(t) as r:
                bb = transform_bounds(CRS, r.crs, box[0], box[1] - box[3], box[0] + box[2], box[1])
                if bb[0] < r.bounds.right and bb[2] > r.bounds.left and bb[1] < r.bounds.top and bb[3] > r.bounds.bottom: ok.append(t)
        except Exception as e: print(t[-40:], e)
    return warp(ok, res, Resampling.bilinear, box=box)


def stac(when, cloud):
    q = json.dumps(dict(collections=['sentinel-2-l2a'], intersects=dict(type='MultiPoint', coordinates=[[25.98, 45.35], [26.01, 44.98]]), datetime=when, limit=60, query={'eo:cloud_cover': {'lt': cloud}})).encode()
    import urllib.request
    r = urllib.request.Request('https://earth-search.aws.element84.com/v1/search', data=q, headers={'Content-Type': 'application/json', 'User-Agent': 'route-prototype/0.1'})
    return sorted(json.load(urllib.request.urlopen(r, timeout=60))['features'], key=lambda f: f['properties']['eo:cloud_cover'])


what = sys.argv[1:] or ['dem', 'far', 'canopy', 'sat']
if 'dem' in what:
    a = dem((x0, y1, W, H), 10); np.save(LAB + 'dem10.npy', a); print('dem', a.shape, np.nanmin(a), np.nanmax(a), flush=True)
if 'far' in what:
    m = 16000; a = dem((x0 - m, y1 + m, W + 2 * m, H + 2 * m), 100); np.save(LAB + 'far100.npy', a); print('far', a.shape, np.nanmax(a), np.isnan(a).mean(), flush=True)
if 'canopy' in what:
    q = sorted({mercantile.quadkey(mercantile.tile(p[0], p[1], 9)) for p in L.c}); print(q)
    a = warp([f's3://dataforgood-fb-data/forests/v1/alsgedi_global_v6_float/chm/{k}.tif' for k in q], 1, Resampling.bilinear)
    np.save(LAB + 'canopy1.npy', np.clip(np.nan_to_num(a), 0, 60).astype('float16')); print('canopy', a.shape, np.isnan(a).mean(), flush=True)
if 'sat' in what:
    for name, spans in dict(summer=['2021-07-01T00:00:00Z/2021-08-20T00:00:00Z', '2022-07-01T00:00:00Z/2022-08-10T00:00:00Z', '2020-07-01T00:00:00Z/2020-08-20T00:00:00Z'], bare=['2021-11-01T00:00:00Z/2021-11-25T00:00:00Z', '2020-11-01T00:00:00Z/2020-11-28T00:00:00Z', '2022-11-01T00:00:00Z/2022-11-20T00:00:00Z', '2019-11-01T00:00:00Z/2019-11-28T00:00:00Z', '2023-10-30T00:00:00Z/2023-11-20T00:00:00Z', '2024-10-30T00:00:00Z/2024-11-20T00:00:00Z']).items():
        F = [f for s in spans for f in stac(s, 8)]
        F.sort(key=lambda f: f['properties']['eo:cloud_cover'])
        for f in F[:6]: print(name, f['id'], round(f['properties']['eo:cloud_cover'], 2), round(f['properties'].get('view:sun_elevation', 0)))
        day = {}
        for f in F: day.setdefault(f['id'].split('_')[2], []).append(f)
        best = min(day.values(), key=lambda v: max(f['properties']['eo:cloud_cover'] for f in v) - 50 * len({f['id'].split('_')[1] for f in v}))
        print('using', [f['id'] for f in best], flush=True)
        for band in ('red', 'green', 'blue', 'nir'):
            a = warp([f['assets'][band]['href'] for f in best], 10, Resampling.bilinear, nodata=0)
            np.save(f'{LAB}s2-{name}-{band}.npy', a); print(name, band, a.shape, np.isnan(a).mean(), np.nanmedian(a), flush=True)
if 'farcolor' in what:
    from PIL import Image
    m = 16000; box = (x0 - m, y1 + m, W + 2 * m, H + 2 * m)
    q = json.dumps(dict(collections=['sentinel-2-l2a'], bbox=[25.6, 44.75, 26.4, 45.65], datetime='2022-07-22T00:00:00Z/2022-07-22T23:59:59Z', limit=60)).encode()
    import urllib.request, os
    F = json.load(urllib.request.urlopen(urllib.request.Request('https://earth-search.aws.element84.com/v1/search', data=q, headers={'Content-Type': 'application/json', 'User-Agent': 'route-prototype/0.1'}), timeout=60))['features']
    F = [f for f in F if f['properties']['eo:cloud_cover'] < 30]; print([f['id'] for f in F])
    ch = [warp([f['assets'][c]['href'] for f in F], 100, Resampling.average, nodata=0, box=box) for c in ('red', 'green', 'blue')]
    a = np.dstack([np.clip((np.where(np.isnan(c), d, c) - o) / 2300, 0, 1) ** .72 for c, d, o in zip(ch, (300, 480, 260), (0, 60, 90))])
    out = os.path.join(os.path.dirname(__file__), '../public/route/'); os.makedirs(out, exist_ok=True)
    Image.fromarray((a * 255).astype('u1')).save(out + 'far-color.jpg', quality=90); print('far color', a.shape, float(np.isnan(ch[0]).mean()))
