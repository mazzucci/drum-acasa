"""The route: where it starts, where it ends, and how to turn a photo or a map point into a distance along it."""
import json, math, os, urllib.request

LAB = os.environ.get('LAB', '/mnt/data/projects/drum-acasa/work/lab/full/')
UA = {'User-Agent': 'route-prototype/0.1'}
START = (26.01790, 44.97560)   # Ploiesti, the northern roundabout, where Strada Valeni becomes the DN1A
END = (25.94235, 45.45477)     # Cheia, on the DN1A in front of the monastery
LAT0 = 45.215
KX, KY = math.cos(math.radians(LAT0)) * 111320, 111132


def get(url, data=None, timeout=90, tries=6):
    import time
    for a in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA), timeout=timeout).read()
        except Exception as e:
            err = e
            time.sleep(3 * (a + 1))
    raise err


def coords():
    f = LAB + 'route.json'
    if not os.path.exists(f):
        os.makedirs(LAB, exist_ok=True)
        u = f'https://router.project-osrm.org/route/v1/driving/{START[0]},{START[1]};{END[0]},{END[1]}?overview=full&geometries=geojson&steps=true'
        open(f, 'wb').write(get(u))
    return json.load(open(f))['routes'][0]['geometry']['coordinates']


class Line:
    def __init__(self):
        self.c = coords()
        self.x = [(p[0] * KX, p[1] * KY) for p in self.c]
        self.s = [0]
        for a, b in zip(self.x, self.x[1:]):
            self.s.append(self.s[-1] + math.dist(a, b))
        self.length = self.s[-1]

    def at(self, d):
        import bisect
        i = min(max(bisect.bisect(self.s, d), 1), len(self.s) - 1)
        L = self.s[i] - self.s[i - 1] or 1
        f = (d - self.s[i - 1]) / L
        return [self.c[i - 1][k] + (self.c[i][k] - self.c[i - 1][k]) * f for k in (0, 1)]

    def project(self, lon, lat):
        """(distance from the line, distance along it), both in meters."""
        x, y = lon * KX, lat * KY
        best = (1e9, 0)
        for i in range(len(self.x) - 1):
            ax, ay = self.x[i]
            if abs(ax - x) > 900 or abs(ay - y) > 900:
                continue
            dx, dy = self.x[i + 1][0] - ax, self.x[i + 1][1] - ay
            q = dx * dx + dy * dy or 1e-9
            t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / q))
            e = math.hypot(ax + t * dx - x, ay + t * dy - y)
            if e < best[0]:
                best = (e, self.s[i] + t * (self.s[i + 1] - self.s[i]))
        return best
