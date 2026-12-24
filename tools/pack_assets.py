"""Packs the tree pictures (eight views side by side) and the ground textures for the web."""
import json, os, glob
from PIL import Image
R = os.path.join(os.path.dirname(__file__), '..'); W = R + '/work/'; O = R + '/public/art/'
os.makedirs(O, exist_ok=True)
FIR = {'fir_a': ('fir_tree_01a', 18.84, 19.22), 'fir_b': ('fir_tree_01b', 13.97, 14.25), 'fir_c': ('fir_tree_01c', 14.43, 14.95)}
S = json.load(open(W + 'codex/trees/out/sizes.json'))
src = {k: (f'{W}lab/assets/imp/{v[0]}', v[1], v[2]) for k, v in FIR.items()} | {k: (f'{W}codex/trees/out/{k}', v['height'], v['frame']) for k, v in S.items()}


def bleed(im):
    """Spreads the color under the transparent edge, so that no halo shows when the picture is filtered."""
    base = im.copy()
    for r in (2, 4, 8, 16, 32, 64):
        s = im.resize((max(1, im.width // r), max(1, im.height // r)), Image.Resampling.BOX).resize(im.size, Image.Resampling.BILINEAR)
        a = s.getchannel('A').point(lambda v: 255 if v > 2 else 0)
        under = Image.composite(s, base, a) if r == 2 else Image.composite(s, under, Image.composite(a, Image.new('L', im.size), under.getchannel('A').point(lambda v: 0 if v > 2 else 255)))
    under.putalpha(255)
    out = Image.composite(im, under, im.getchannel('A').point(lambda v: 255 if v > 200 else 0)).convert('RGBA')
    out.putalpha(im.getchannel('A'))
    return out


meta = {}
for k, (f, h, fr) in src.items():
    v = [Image.open(f'{f}_{i}.png').convert('RGBA') for i in range(8)]
    w, hh = v[0].size
    a = Image.new('RGBA', (w * 8, hh))
    for i, t in enumerate(v): a.paste(bleed(t.convert('RGBa').convert('RGBA')), (i * w, 0))
    a.save(f'{O}tree-{k}.webp', quality=84, method=6, exact=True); meta[k] = dict(height=h, frame=fr, w=w, h=hh)
import numpy as np
im = Image.open(O + 'tree-weeds_a.webp').convert('RGBA'); a = np.asarray(im).astype(float).copy()   # tall grass: a flower clump without its petals
a[..., 3] = np.where((np.minimum(a[..., 0], a[..., 2]) > a[..., 1] * .8) & (a[..., 3] > 30), 0, a[..., 3])
Image.fromarray(a.astype('u1')).save(O + 'tree-grass.webp', quality=84, exact=True); meta['grass'] = dict(meta['weeds_a'], height=.7)
json.dump(meta, open(O + 'trees.json', 'w'))
sky = np.asarray(Image.open(W + 'lab/assets/src/kloofendal_48d_partly_cloudy_puresky.jpg').convert('RGB').resize((4096, 2048), Image.Resampling.LANCZOS)).astype(float)
blue = np.clip((sky[..., 2] - sky[..., 0]) / 90, 0, 1)[..., None]                                  # the sky's own blue turned toward the summer azure of the photos, clouds untouched
Image.fromarray(np.clip(sky * (1 + blue * np.array([-.10, .13, .05])), 0, 255).astype('u1')).save(O + 'sky.webp', quality=88)
T = W + 'lab/assets/src/'
for n, f, px in (('asphalt', 'asphalt_04', 1024), ('grass', 'grass_path_3', 512), ('meadow', 'leafy_grass', 1024), ('forest', 'forrest_ground_01', 1024), ('gravel', 'gravel_floor_02', 512), ('rock', 'rocky_terrain_02', 512)):
    for m in ('diff', 'nor'):
        p = f'{T}{f}_{m}.jpg'
        if os.path.exists(p): Image.open(p).convert('RGB').resize((px, px), Image.Resampling.LANCZOS).save(f'{O}{n}-{m}.webp', quality=82)
print(sum(os.path.getsize(f) for f in glob.glob(O + '*')) / 1e6, 'MB', len(os.listdir(O)))
