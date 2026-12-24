"""Collects the open data for the whole route: street photos (KartaView, CC BY-SA 4.0) and map data (OpenStreetMap, ODbL)."""
import json, math, os, urllib.parse, concurrent.futures as cf
from route import LAB, Line, get

DRIVES = ('8795', '50422', '29511', '7644', '50416', '8028')
L = Line()
print('route', round(L.length / 1000, 2), 'km', flush=True)


def around(d):
    lon, lat = L.at(d)
    try:
        return json.loads(get(f'https://api.kartaview.org/2.0/photo/?lat={lat}&lng={lon}&radius=45&itemsPerPage=100', timeout=40))['result']['data'] or []
    except Exception as e:
        print('query', d, str(e)[:60], flush=True)
        return []


f = LAB + 'photos.json'
if not os.path.exists(f):
    A = {}
    with cf.ThreadPoolExecutor(3) as ex:
        for r in ex.map(around, range(0, int(L.length), 40)):
            for p in r:
                if str(p['sequenceId']) in DRIVES:
                    e, d = L.project(float(p['lng']), float(p['lat']))
                    A[p['id']] = dict(id=p['id'], seq=str(p['sequenceId']), i=int(p['sequenceIndex']), d=round(d, 1), off=round(e, 1), lat=p['lat'], lng=p['lng'], shot=p.get('shotDate'), url=p['imageLthUrl'], alt=p['imageProcUrl'])
    json.dump(sorted(A.values(), key=lambda p: p['d']), open(f, 'w'))
P = json.load(open(f))
la = [p[1] for p in L.c]
for part in range(4):
    lo = min(la) - .012 + part * (max(la) - min(la) + .024) / 4
    hi = lo + (max(la) - min(la) + .024) / 4
    lon = [p[0] for p in L.c if lo - .01 <= p[1] <= hi + .01]
    B = f'{lo:.4f},{min(lon) - .022:.4f},{hi:.4f},{max(lon) + .022:.4f}'
    Q = {'buildings': f'way["building"]({B});', 'roads': f'way["highway"]({B});', 'water': f'(way["natural"="water"]({B});relation["natural"="water"]({B});way["waterway"]({B}););',
         'land': f'(way["landuse"]({B});relation["landuse"="forest"]({B});way["natural"]({B});way["man_made"]({B});way["barrier"]({B});way["railway"]({B});way["power"]({B});node["power"~"tower|pole"]({B});node["amenity"]({B});node["tourism"]({B});node["shop"]({B});node["historic"]({B});node["highway"]({B});node["place"]({B});node["railway"]({B}););'}
    for k, q in Q.items():
        o = f'{LAB}osm-{k}-{part}.json'
        if os.path.exists(o):
            continue
        for a in range(10):
            u = ('https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter')[a % 2]
            try:
                b = get(u, urllib.parse.urlencode({'data': f'[out:json][timeout:150];{q}out tags geom;'}).encode(), timeout=200, tries=1)
                n = len(json.loads(b)['elements'])
                open(o, 'wb').write(b)
                print(k, part, n, flush=True)
                break
            except Exception as e:
                import time
                print(k, part, str(e)[:60], flush=True)
                time.sleep(15)


OLD = LAB + '../ph/'


def photo(p):
    o = f"{LAB}ph/{p['seq']}/{p['i']:05d}.jpg"
    if os.path.exists(o):
        return 1
    old = f"{OLD}{p['seq']}/{p['i']:05d}.jpg"
    if os.path.exists(old):
        os.link(old, o)
        return 1
    for u in (p['url'], p['alt']):
        try:
            b = get(u, tries=1, timeout=30)
            if len(b) > 5000:
                open(o, 'wb').write(b)
                return 1
        except Exception:
            pass
    return 0


for s in DRIVES:
    v = [p for p in P if p['seq'] == s]
    os.makedirs(f'{LAB}ph/{s}', exist_ok=True)
    with cf.ThreadPoolExecutor(3) as ex:
        n = sum(ex.map(photo, v))
    print('drive', s, n, 'of', len(v), 'from', v and v[0]['d'], 'to', v and v[-1]['d'], flush=True)

