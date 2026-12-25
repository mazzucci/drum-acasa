"""Turns the open data into the files that the game loads (public/route/).

Game axes: x is east, y is up, z is south, all in meters from the grid's origin near the middle of the route.
"""
import collections, glob, json, math, os, sys
import numpy as np, pyproj, shapely
from PIL import Image
from scipy import ndimage as nd
from shapely.geometry import LineString, Polygon, Point
from shapely.strtree import STRtree
from scipy.spatial import cKDTree
from route import LAB, Line

OUT = os.path.join(os.path.dirname(__file__), '../public/route/')
os.makedirs(OUT, exist_ok=True)
G = json.load(open(LAB + 'grid.json'))
P = pyproj.Transformer.from_crs('EPSG:4326', G['crs'], always_xy=True)
X0, Y1, W, H = G['x0'], G['y1'], G['w'], G['h']
STEP, TILE = 4, 640
rnd = np.random.default_rng(1)


def xz(lon, lat):
    x, y = P.transform(lon, lat)
    return np.asarray(x), -np.asarray(y)


def sample(a, res, x, z):
    """Bilinear value of a north-up grid at game points."""
    return nd.map_coordinates(a, [(np.asarray(z) + Y1) / res - .5, (np.asarray(x) - X0) / res - .5], order=1, mode='nearest')


# ---- The road's line: resampled each meter, lightly smoothed, then each 4 m
L = Line()
x, z = xz(*np.array(L.c).T)
s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
k = np.r_[True, np.diff(s) > .01]
m = np.arange(0, s[-1], 1.)
x, z = (nd.gaussian_filter1d(np.interp(m, s[k], v[k]), 5, mode='nearest') for v in (x, z))
s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]
D = np.arange(0, s[-1], STEP)
rx, rz = np.interp(D, s, x), np.interp(D, s, z)
N = len(D)
scale = L.length / s[-1]           # photos are placed along the unsmoothed line
road = LineString(np.c_[rx, rz])
shapely.prepare(road)
wide = road.simplify(2).buffer(300)
core, core9, lane = road.buffer(6), road.buffer(9), road.buffer(2.9)
print('road', round(s[-1]), 'm', N, 'points', 'scale', round(scale, 4))

# ---- Bare ground: the radar elevation sees part of the canopy, so take that off
dem = np.load(LAB + 'dem10.npy')
can = np.load(LAB + 'canopy10.npy')
dem = np.where(np.isnan(dem), np.nanmedian(dem), dem)
can = np.nan_to_num(can)
dem = nd.gaussian_filter(dem - .75 * nd.gaussian_filter(can, 1.5), 1.6)
y = sample(dem, 10, rx, rz)
y = nd.gaussian_filter1d(y, 60 / STEP, mode='nearest')
for _ in range(4000):               # no real slope on this road is above 9 percent
    g = np.clip(np.diff(y), -.09 * STEP, .09 * STEP)
    e = np.diff(y) - g
    if abs(e).max() < .002: break
    y[:-1] += e / 2; y[1:] -= e / 2
y = nd.gaussian_filter1d(y, 3, mode='nearest')
print('height', y[0], y[-1], 'steepest', abs(np.diff(y)).max() / STEP)
tx, tz = np.gradient(rx), np.gradient(rz)
n = np.hypot(tx, tz); tx /= n; tz /= n
nx, nz = -tz, tx                    # to the right of the direction of travel

# ---- What stands beside the road, from the labeled photos
labels = sorted((json.load(open(f)) for f in glob.glob(LAB + 'labels/*.json')), key=lambda r: r['d'])
print('labels', len(labels))
at = np.array([r['d'] for r in labels]) / scale
idx = np.clip(np.searchsorted(at, D - 3) - 1, 0, len(labels) - 1)
fresh = (D - at[idx] < 75) & (D >= at[0])      # farther than that from a photo, only neutral values
side = {}
SLOPE = dict(steep_up=.75, up=.25, flat=0, down=-.25, steep_down=-.7)
VERGE = ['mown_grass', 'tall_grass_flowers', 'gravel', 'bare_earth', 'ditch', 'paved_sidewalk']
for q in ('left', 'right'):
    get = lambda f, z=0: np.array([f(labels[i][q]) if ok else z for i, ok in zip(idx, fresh)])
    side[q] = dict(
        verge=nd.gaussian_filter1d(np.clip(get(lambda r: r['verge_width_m'], 2.), .6, 7), 4),
        slope=nd.gaussian_filter1d(get(lambda r: SLOPE[r['terrain']]), 5),
        wall=np.clip(get(lambda r: r['retaining_wall_height_m']), 0, 5),
        kind=get(lambda r: VERGE.index(r['verge'])),
        known=nd.gaussian_filter1d(fresh.astype(float), 5))
width = nd.gaussian_filter1d(np.clip([labels[i]['road_width_m'] if ok else 7 for i, ok in zip(idx, fresh)], 6.2, 7.6), 12)


def runs(on, d0=0.):
    """Intervals [from, to] in meters where a list of names is not None, with short gaps closed."""
    out = []
    for i, v in enumerate(on):
        if v is None: continue
        if out and out[-1][0] == v and D[i] - out[-1][2] <= 14: out[-1][2] = float(D[i])
        else: out.append([v, float(D[i]), float(D[i])])
    return [[v, round(a), round(b + STEP)] for v, a, b in out if b - a >= 8]


furniture, poles, signs, land = [], [], [], []
for q, sg in (('left', -1), ('right', 1)):
    bar, fen, pol = [None] * N, [None] * N, [None] * N
    for i in range(N):
        if not fresh[i]: continue
        r = labels[idx[i]][q]; o = D[i] - at[idx[i]]
        if r['barrier'] != 'none' and r['barrier_from_m'] - 2 <= o <= max(r['barrier_to_m'], r['barrier_from_m'] + 8) + (6 if r['barrier_to_m'] >= 44 else 2): bar[i] = r['barrier']
        if r['fence'] != 'none': fen[i] = r['fence']
        if r['poles'] != 'none': pol[i] = r['poles']
    walls = ['wall' if h >= .5 else None for h in side[q]['wall']]
    for kind, R in (('barrier', runs(bar)), ('fence', runs(fen)), ('wall', runs(walls))):
        for v, a, b in R:
            h = float(np.median(side[q]['wall'][int(a // STEP):max(int(b // STEP), int(a // STEP) + 1)])) if kind == 'wall' else 0
            furniture.append([kind, v, sg, a, b] + ([round(h, 1)] if h else []))
    for v, a, b in runs(pol):
        poles += [[v, sg, round(float(d), 1)] for d in np.arange(a, b, 38.)]
seen = []
for r, d in zip(labels, at):
    for g in r['signs']:
        w = round(float(d + np.clip(g['distance_m'], 4, 60)))
        if g['kind'] in ('other', 'direction') and not g['text']: continue
        if any(o[0] == g['kind'] and o[1] == g['side'] and abs(o[2] - w) < (16 if 'chevron' in o[0] else 55) for o in seen): continue
        seen.append([g['kind'], g['side'], w])
        signs.append([g['kind'], -1 if g['side'] == 'left' else 1, w, g['text'][:60]])
    if r['landmark']: land.append([round(float(d)), r['landmark'][:60]])
print('furniture', collections.Counter((f[0], f[1]) for f in furniture)); print('poles', len(poles), 'signs', collections.Counter(g[0] for g in signs))

LINES = dict(none=0, solid=1, dashed=2, double=3)
SURF = dict(dark_smooth=0, gray_worn=1, cracked=2, patched=3)
col = lambda f, z: np.array([f(labels[i]) if ok else z for i, ok in zip(idx, fresh)])


def steady(a, w=9):
    """Drops flickers: each value becomes the most common one around it."""
    k = max(a) + 1
    return np.argmax([nd.uniform_filter1d((a == v).astype(float), w, mode='nearest') for v in range(k)], axis=0)


flags = np.c_[steady(col(lambda r: LINES[r['center_line']], 2)), steady(col(lambda r: LINES[r['edge_line_left']], 1)), steady(col(lambda r: LINES[r['edge_line_right']], 1)),
              steady(col(lambda r: SURF[r['surface']], 1)), steady(side['left']['kind']), steady(side['right']['kind']), col(lambda r: int(r['on_bridge']), 0), np.zeros(N)].astype('u1')
flt = np.c_[rx, y, rz, width] + 0.
for q in ('left', 'right'): flt = np.c_[flt, side[q]['verge'], side[q]['slope'], side[q]['wall'], side[q]['known']]
flt.astype('<f4').tofile(OUT + 'road.bin'); flags.tofile(OUT + 'road-flags.bin')

# ---- Terrain tiles near the road, with satellite color
near = nd.distance_transform_edt(~nd.binary_dilation(np.histogram2d(-rz, rx, bins=[np.arange(Y1 - H, Y1 + 1, 20), np.arange(X0, X0 + W + 1, 20)])[0][::-1] > 0)) * 20
s2 = {n: {b: np.nan_to_num(np.load(f'{LAB}s2-{n}-{b}.npy')) for b in ('red', 'green', 'blue', 'nir')} for n in ('summer', 'bare')}
rgb = np.dstack([np.clip((s2['summer'][b] - o) / 2300, 0, 1) ** .72 for b, o in (('red', 0), ('green', 60), ('blue', 90))])
index, heights, px = [], [], 66
PX = px
tiles = [(i, j) for j in range(H // TILE) for i in range(W // TILE) if near[j * 32:(j + 1) * 32, i * 32:(i + 1) * 32].min() < 1000]
per = 16
pages = [Image.new('RGB', (per * px, per * px)) for _ in range(math.ceil(len(tiles) / per ** 2))]
for t, (i, j) in enumerate(tiles):
    ax, az = X0 + i * TILE, -Y1 + j * TILE
    gx, gz = np.meshgrid(ax + np.arange(33) * 20, az + np.arange(33) * 20)
    heights.append(np.round(sample(dem, 10, gx, gz) * 10).astype('<u2'))
    cx, cz = np.meshgrid(ax + (np.arange(px) - .5) * 10, az + (np.arange(px) - .5) * 10)
    c = np.dstack([sample(rgb[..., b], 10, cx, cz) for b in range(3)])
    pages[t // per ** 2].paste(Image.fromarray((c * 255).astype('u1')), (t % per ** 2 % per * px, t % per ** 2 // per * px))
    index.append([ax, az])
np.array(heights).tofile(OUT + 'terrain.bin')
for i, p in enumerate(pages): p.save(f'{OUT}ground-{i}.jpg', quality=90)
print('tiles', len(tiles))
far = np.load(LAB + 'far100.npy')[::2, ::2]
np.round(far * 10).astype('<u2').tofile(OUT + 'far.bin')

# ---- Buildings, side roads and water from the map
E = {k: {} for k in ('buildings', 'roads', 'water', 'land')}
for f in glob.glob(LAB + 'osm-*-*.json'):
    for e in json.load(open(f))['elements']: E[os.path.basename(f).split('-')[1]][(e['type'], e['id'])] = e


def line(e):
    g = [(p['lon'], p['lat']) for p in e.get('geometry', []) if p]
    return np.c_[xz(*np.array(g).T)] if len(g) > 1 else None


kd = cKDTree(np.c_[rx, rz])


def where(px, pz):
    """(meters along the road, signed offset: right is positive)"""
    r, i = kd.query((px, pz))
    return float(D[i]), math.copysign(r, (px - rx[i]) * nx[i] + (pz - rz[i]) * nz[i])


houses = []
for r, d in zip(labels, at):
    for q, sg in (('left', -1), ('right', 1)):
        for h in r[q]['houses']: houses.append((d + h['distance_m'], sg * (3.5 + h['setback_m']), h))
hd = np.array([[h[0], h[1]] for h in houses]) if houses else np.zeros((0, 2))
bl, foot = [], []
for e in E['buildings'].values():
    g = line(e)
    if g is None or len(g) < 4: continue
    p = Polygon(g).buffer(0)
    if p.is_empty or p.area < 9: continue
    c = p.centroid; d, o = where(c.x, c.y)
    if abs(o) > 420: continue
    if abs(o) < 5.5: continue
    q = np.array(p.minimum_rotated_rectangle.exterior.coords)[:4]
    a, b = q[1] - q[0], q[2] - q[1]
    if np.hypot(*a) < np.hypot(*b): a, b = b, a
    size = np.array([np.hypot(*a), np.hypot(*b)]); ang = math.atan2(a[1], a[0])
    if p.area < .72 * size[0] * size[1]: size[1] = max(p.area / size[0], 5)     # an L or a yard: its box would be far too big
    for _ in range(14):                 # and no building may reach the road
        u, v = np.meshgrid(np.linspace(-.5, .5, 25) * (size[0] + 1.2), np.linspace(-.5, .5, 25) * (size[1] + 1.2))
        r, k = kd.query(np.c_[(c.x + u * math.cos(ang) - v * math.sin(ang)).ravel(), (c.y + u * math.sin(ang) + v * math.cos(ang)).ravel()])
        if (r - width[k] / 2).min() > 1.6: break
        size *= .88
    else: continue
    h = None
    if len(hd):
        dist = np.hypot((hd[:, 0] - d) / 1.6, hd[:, 1] - o) + 1e3 * (np.sign(hd[:, 1]) != np.sign(o))
        k = dist.argmin()
        if dist[k] < 16: h = houses[k][2]
    t = e['tags']; kind = t.get('building')
    r = dict(k=h['kind'] if h else '', w=h['wall'] if h else '', r=h['roof'] if h else '', s=h['storeys'] if h else 0)
    if kind == 'church' or t.get('amenity') == 'place_of_worship': r['k'] = 'church'
    if kind == 'apartments': r['k'] = 'apartment_block'
    foot.append(p)
    bl.append([round(c.x, 1), round(c.y, 1), round(float(size[0]), 1), round(float(size[1]), 1), round(ang, 3), round(d), round(o), r['k'], r['w'], r['r'], r['s'], t.get('name', '')])
print('buildings', len(bl), 'with photo facts', sum(b[8] != '' for b in bl))
WIDE = dict(primary=7, secondary=6.5, tertiary=5.5, unclassified=4.5, residential=4.2, living_street=3.8, service=3.4, track=2.6)
sr = []
for e in E['roads'].values():
    t = e['tags']; w = WIDE.get(t['highway'].replace('_link', '')); g = line(e)
    if not w or g is None: continue
    if kd.query(g[::max(1, len(g) // 40)])[0].min() > 300: continue
    l = LineString(g)
    if core.contains(l.interpolate(.5, normalized=True)) and core9.contains(l): continue
    l = l.intersection(wide).difference(core9 if t.get('ref', '').startswith('DN1') else lane).simplify(.4)     # side roads begin at the edge of the asphalt
    for q in getattr(l, 'geoms', [l]):
        if q.length > 6: sr.append([w, 1 if t.get('surface', '') in ('asphalt', 'paved', 'concrete') or t['highway'] in ('primary', 'secondary', 'tertiary') else 0, [round(float(v), 1) for v in np.array(q.coords).ravel()], round(road.project(q.centroid))])
wt = []
for e in E['water'].values():
    t = e['tags']
    if t.get('natural') == 'water':
        gs = [e] if e['type'] == 'way' else [m for m in e.get('members', []) if m.get('role') == 'outer' and m.get('geometry')]
        for q in gs:
            g = line(q)
            if g is None or len(g) < 4 or LineString(g).distance(road) > 1000: continue
            p = Polygon(g).buffer(0).simplify(1.5)
            for r in getattr(p, 'geoms', [p]):
                if r.area > 150: wt.append(['area', round(float(np.median(sample(dem, 10, *np.array(r.exterior.coords).T))), 1), t.get('water', ''), [round(float(v), 1) for v in np.array(r.exterior.coords).ravel()], round(road.project(r.centroid))])
    elif t.get('waterway') in ('river', 'stream'):
        g = line(e)
        if g is None or LineString(g).distance(road) > 400: continue
        l = LineString(g).intersection(wide).simplify(1)
        for q in getattr(l, 'geoms', [l]):
            if q.length > 20: wt.append([t['waterway'], 9 if t['waterway'] == 'river' else 2, '', [round(float(v), 1) for v in np.array(q.coords).ravel()], round(road.project(q.centroid))])
rails = []
for e in E['land'].values():
    if e['tags'].get('railway') in ('rail', 'disused', 'abandoned') and (g := line(e)) is not None and LineString(g).distance(road) < 250: rails.append([round(float(v), 1) for v in np.array(LineString(g).intersection(wide).simplify(.5).coords).ravel()] if LineString(g).intersection(wide).geom_type == 'LineString' else [])
places = []
for e in E['land'].values():
    t = e.get('tags', {})
    if e['type'] == 'node' and 'name' in t:
        px, pz = map(float, xz(e['lon'], e['lat'])); d, o = where(px, pz)
        if t.get('place') in ('city', 'town', 'village') and abs(o) < 1500: places.append([round(d), t['name'], t['place']])
        elif abs(o) < 120 and any(k in t for k in ('amenity', 'tourism', 'shop', 'historic')): land.append([round(d), t['name']])
towers = []
for e in E['land'].values():
    if e['type'] == 'way' and e['tags'].get('power') == 'line' and (g := line(e)) is not None:
        for a, b in zip(g, g[1:]):
            (d, o), (d2, o2) = where(*a), where(*b)
            if min(abs(o), abs(o2)) < 700: towers.append([round(float(v), 1) for v in (*a, *b)] + [round(d)])
print('power spans', len(towers))
places.sort(); print('side roads', len(sr), 'water', len(wt), 'rails', len(rails)); print('places', places)

# ---- Trees: the tops in the 1 m canopy map, spruce where the leafless scene is still green
canopy = np.load(LAB + 'canopy1.npy', mmap_mode='r')
ndvi = (s2['bare']['nir'] - s2['bare']['red']) / (s2['bare']['nir'] + s2['bare']['red'] + 1)
ndvi = nd.gaussian_filter(ndvi, .8)
river = STRtree([LineString(np.array(w[3]).reshape(-1, 2)) for w in wt if w[0] == 'river'] or [LineString([(0, 0), (1, 1)])])
built = STRtree(foot)
sec = collections.defaultdict(list); total = collections.Counter()
SP = ['spruce', 'spruce_open', 'beech', 'birch', 'alder', 'walnut', 'plum', 'bush']
for i, j in tiles:
    a = np.asarray(canopy[j * TILE:(j + 1) * TILE, i * TILE:(i + 1) * TILE], 'f4')
    if a.max() < 2: continue
    dn = nd.zoom(near[j * 32:(j + 1) * 32, i * 32:(i + 1) * 32], 20, order=1)
    crown = nd.maximum_filter(a, 7)
    for lo, hi, gap in ((0, 80, 4), (80, 220, 5.5), (220, 800, 9)):
        # a jittered grid where the map shows crowns: closed forest fills up, and a lone tree gets one or two trunks
        k = int(TILE / gap); cc = (np.stack(np.meshgrid(np.arange(k), np.arange(k), indexing='ij'), -1).reshape(-1, 2) + .15 + .7 * rnd.random((k * k, 2))) * gap
        v = a[cc[:, 0].astype(int), cc[:, 1].astype(int)]; hgt = crown[cc[:, 0].astype(int), cc[:, 1].astype(int)]; e = dn[cc[:, 0].astype(int), cc[:, 1].astype(int)]
        keep = (hgt > 2.5) & (v > .72 * hgt) & (e >= lo) & (e < hi)
        c, hgt = cc[keep], hgt[keep] * (.86 + .22 * rnd.random(keep.sum()))
        if not len(c): continue
        hgt = np.where(hgt > 7, 7 + (hgt - 7) * 1.42, hgt)     # the map runs low on tall trees; the photos show 20 to 28 m
        qx, qz = X0 + i * TILE + c[:, 1] + .5, -Y1 + j * TILE + c[:, 0] + .5
        pts = shapely.points(qx, qz)
        ev = sample(ndvi, 10, qx, qz); dense = sample(can, 10, qx, qz) > 7
        db = np.full(len(pts), 999.); k = built.query_nearest(pts, max_distance=45, return_distance=True, all_matches=False); db[k[0][0]] = k[1]
        dr = np.full(len(pts), 999.); k = river.query_nearest(pts, max_distance=45, return_distance=True, all_matches=False); dr[k[0][0]] = k[1]
        o, k = kd.query(np.c_[qx, qz]); d = D[k]
        half = width[np.clip((d / STEP).astype(int), 0, N - 1)] / 2
        r = rnd.random(len(pts))
        sp = np.where(ev > .62 + .2 * r, np.where(dense, 0, 1), np.where((dr < 40) & (r < .75), 4, np.where(db < 40, np.where(hgt < 6, 6, 5), np.where(r < .1, 3, 2))))
        sp = np.where((hgt < 4) & (sp > 1) & (sp != 6), 7, sp)
        ok = (o > half + 1.3) & (db > 1.5)
        for q in np.nonzero(ok)[0]: sec[int(d[q] // 1000)].append((qx[q], qz[q], hgt[q], sp[q])); total[SP[sp[q]]] += 1
# the edge of the forest, as the photos show it: trees and bushes right behind the verge
FOREST = dict(spruce_forest=[0, 0, 1], beech_forest=[2, 2, 3], mixed_forest=[0, 2, 2], riverside_trees=[4, 4, 3])
for q, sg in (('left', -1), ('right', 1)):
    for i in range(N):
        if not fresh[i]: continue
        r = labels[idx[i]][q]; near_edge = r['tree_edge_distance_m']; half = width[i] / 2
        e = half + max(min(near_edge, 12), side[q]['verge'][i], 1.6)
        def put(o, sp, h):
            px, pz = rx[i] + nx[i] * o * sg + rnd.normal(0, 1), rz[i] + nz[i] * o * sg + rnd.normal(0, 1)
            if kd.query((px, pz))[0] < half + 1.4 or built.query_nearest(Point(px, pz), max_distance=2.5).size: return
            sec[int(D[i] // 1000)].append((px, pz, h, sp)); total['edge'] += 1
        falls = r['terrain'] in ('down', 'steep_down')         # below the road only low growth, so the view stays open
        if r['beyond'] in FOREST and near_edge < 13 and not falls:
            tall = float(np.clip(7 + (sample(can, 10, [rx[i] + nx[i] * 18 * sg], [rz[i] + nz[i] * 18 * sg])[0] - 5) * 1.5, 12, 26))
            if rnd.random() < .7: put(e + rnd.random() * 4, FOREST[r['beyond']][rnd.integers(3)], tall * (.75 + .4 * rnd.random()))
            if rnd.random() < .5: put(e + 3 + rnd.random() * 7, FOREST[r['beyond']][rnd.integers(3)], tall * (.8 + .4 * rnd.random()))
        if r['beyond'] in FOREST or r['beyond'] in ('bushes', 'riverside_trees', 'garden'):
            if rnd.random() < (.75 if r['beyond'] != 'garden' else .3): put(half + max(side[q]['verge'][i], 1.6) + .8 + rnd.random() * 2, 7, (.9 if falls else 1.4) + (1.2 if falls else 2.2) * rnd.random())
origins = {}
for q, v in sorted(sec.items()):
    a = np.array(v); o = np.round(a[:, :2].mean(0))
    rec = np.zeros(len(a), dtype=[('x', '<i2'), ('z', '<i2'), ('h', 'u1'), ('s', 'u1')])
    rec['x'], rec['z'] = np.round((a[:, 0] - o[0]) * 10), np.round((a[:, 1] - o[1]) * 10); rec['h'] = np.clip(a[:, 2] * 5, 0, 255); rec['s'] = a[:, 3]
    assert abs((a[:, :2] - o) * 10).max() < 32767
    rec.tofile(f'{OUT}trees-{q:02d}.bin'); origins[q] = [int(o[0]), int(o[1]), len(a)]
print('trees', sum(total.values()), total)

json.dump(dict(step=STEP, tile=TILE, points=N, length=round(float(D[-1])), tiles=index, pages=len(pages), page=per, px=PX, far=dict(x0=X0 - 16000, z0=-Y1 - 16000, res=200, w=far.shape[1], h=far.shape[0]),
               trees=origins, species=SP, furniture=furniture, poles=poles, signs=signs, landmarks=sorted(land), places=places, buildings=bl, sideRoads=sr, water=wt, rails=[r for r in rails if len(r) > 3], power=towers),
          open(OUT + 'route.json', 'w'), allow_nan=False, ensure_ascii=False, separators=(',', ':'))
print({f: round(os.path.getsize(OUT + f) / 1e6, 2) for f in sorted(os.listdir(OUT)) if 'trees' not in f}, 'trees MB', round(sum(os.path.getsize(f) for f in glob.glob(OUT + 'trees-*')) / 1e6, 2))
