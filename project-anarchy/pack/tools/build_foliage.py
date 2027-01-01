"""Builds Foliage.zip: fuller grass and leaves, light enough for weak computers.

    python3 build_foliage.py UNPACKED_LUSH_FOLIAGE OUT.zip [BARE_PERCENT]

Grass: short blades on top of most grass blocks, in three sizes. The blades are drawn by this script. The way the
planes stand follows the models of Just Better Grass 1.0 by clorobored (MIT,
modrinth.com/resourcepack/just-better-grass); its textures are NOT used, they are cut from Minecraft's own.
The sprites are named wheat_stage_*: Horizon's shader packs pick what sways in the wind by sprite name, and all of
them know wheat's. With ambient occlusion on, the game lights upright faces from inside the solid block, which turns
the blades black, so it is off in these models.

Leaves: two crossed planes in each block, the leaf models of Lush Foliage 1.0.0 by cocosci (MIT,
modrinth.com/resourcepack/lush-foliage-vanilla), drawn with the game's own leaf textures. Nothing else of it is used."""
import io, json, random, sys, zipfile
from PIL import Image
lush, out = sys.argv[1:3]; bare = int(sys.argv[3]) if len(sys.argv) > 3 else 35
files = {}
def j(p, o): files[p] = json.dumps(o, separators=(',', ':')).encode()
def png(p, im): b = io.BytesIO(); im.save(b, 'PNG', optimize=True); files[p] = b.getvalue()
# size: rows of the clump, tallest blade, half width of the clump, blades, weight
SIZES = {'small': (8, 6, 10, 9, 45), 'medium': (16, 9, 11, 11, 40), 'full': (16, 15, 11, 14, 15)}
def clump(rows, tall, half, count, seed):
    """A clump of one pixel wide blades in greys, which the biome's colour tints. The foot is the last row."""
    r = random.Random(seed); im = Image.new('RGBA', (32, rows), (0, 0, 0, 0)); blades = []
    for k in range(count):
        x = 16 + (2 * (k + r.uniform(0.2, 0.8)) / count - 1) * half; off = (x - 16) / half
        blades.append((x, max(2, round(tall * (1 - 0.55 * off * off) * r.uniform(0.45, 1.0))), off * r.uniform(1.0, 4.0) * tall / 15 + r.uniform(-0.8, 0.8), r.randint(-26, 22)))
    for x, h, lean, shade in sorted(blades, key=lambda b: -b[1]):        # the short ones stand in front
        for i in range(h):
            v = 136 + round(56 * i / tall) + shade + r.randint(-9, 9) + (14 if i == h - 1 else 0)
            px = round(x + lean * (i / h) ** 1.6)
            if 0 <= px < 32: im.putpixel((px, rows - 1 - i), (v, v, v, 255))
            if i == 0 and r.random() < 0.3 and 0 <= px + 1 < 32: im.putpixel((px + 1, rows - 1), (v, v, v, 255))
    return im
def fringe():
    r = random.Random(5); im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for x in range(16):
        h = r.choice((0, 1, 1, 2))
        for i in range(h): v = 130 + 25 * i + r.randint(-8, 8); im.putpixel((x, 15 - i), (v, v, v, 255))
    return im
vanilla = lambda **k: {'model': 'minecraft:block/grass_block', **k}
variants = []; rot = (0, 90, 180, 270)
if bare: variants += [vanilla(y=y, weight=bare) if y else vanilla(weight=bare) for y in rot]
png('assets/minecraft/textures/block/grass_fringe.png', fringe())
for name, (rows, tall, half, count, weight) in SIZES.items():
    im = clump(rows, tall, half, count, 'project anarchy ' + name)
    im = im.resize((32, 32), Image.NEAREST)                           # whole multiples: the same pixels, a square sprite
    x0, _, x1, _ = im.getbbox()
    png(f'assets/minecraft/textures/block/wheat_stage_grass_{name}.png', im)
    top = next(y for y in range(32) if im.crop((0, y, 32, y + 1)).getbbox()) ; top -= top % (32 // rows)
    h = (32 - top) * rows / 32; uv = [x0 / 2, top / 2, x1 / 2, 16]; a, b = x0 - 8, x1 - 8
    f = {'uv': uv, 'texture': '#grass', 'tintindex': 0, 'cullface': 'up'}
    side = lambda d: {'uv': [0, 14, 16, 16], 'texture': '#fringe', 'tintindex': 0, 'cullface': d}
    for i, (r1, r2, dx) in enumerate(((-25, 15, 0), (37.5, 30, 3), (10, -20, -3))):
        els = [{'from': [8 + dx, 16, a], 'to': [8 + dx, 16 + h, b], 'shade': False, 'rotation': {'angle': r1, 'axis': 'y', 'origin': [8, 16, 8]}, 'faces': {'east': f, 'west': f}},
               {'from': [a, 16, 8 - dx], 'to': [b, 16 + h, 8 - dx], 'shade': False, 'rotation': {'angle': r2, 'axis': 'y', 'origin': [8, 16, 8]}, 'faces': {'north': f, 'south': f}},
               {'from': [0, 16, 0], 'to': [16, 18, 16], 'faces': {d: side(d) for d in ('north', 'east', 'south', 'west')}}]
        base = [{'from': [0, 0, 0], 'to': [16, 16, 16], 'faces': {'down': {'texture': '#bottom', 'cullface': 'down'}, 'up': {'texture': '#top', 'cullface': 'up', 'tintindex': 0}, **{d: {'texture': '#side', 'cullface': d} for d in ('north', 'south', 'west', 'east')}}},
                {'from': [0, 0, 0], 'to': [16, 16, 16], 'faces': {d: {'texture': '#overlay', 'tintindex': 0, 'cullface': d} for d in ('north', 'south', 'west', 'east')}}]
        m = f'grass_block_{name}_{i}'
        j(f'assets/minecraft/models/block/{m}.json', {'parent': 'minecraft:block/grass_block', 'ambientocclusion': False, 'textures': {'grass': f'minecraft:block/wheat_stage_grass_{name}', 'fringe': 'minecraft:block/grass_fringe'}, 'elements': base + els})
        w = round((100 - bare) * weight / 100 / 3)
        if w: variants += [{'model': f'minecraft:block/{m}', **({'y': y} if y else {}), 'weight': w} for y in rot]
j('assets/minecraft/blockstates/grass_block.json', {'variants': {'snowy=false': variants, 'snowy=true': {'model': 'minecraft:block/grass_block_snow'}}})
L = lush + '/assets/minecraft/models/block/'
for name, model in [('leaves', 'leaves_tinted')] + [(n + '_leaves', 'leaves_plain') for n in ('azalea', 'flowering_azalea', 'orange_poplar', 'red_poplar', 'yellow_poplar')]:
    m = json.load(open(f'{L}lush/{model}.json'))
    if name != 'leaves': m['textures']['all'] = f'minecraft:block/{name}'
    j(f'assets/minecraft/models/block/{name}.json', m)
j('pack.mcmeta', {'pack': {'description': 'Fuller grass and leaves', 'min_format': [97, 0], 'max_format': [9999, 0]}})
files['LICENSE'] = open(__file__.rsplit('/', 1)[0] + '/FOLIAGE_LICENSE', 'rb').read()
with zipfile.ZipFile(out, 'w') as z:
    for n in sorted(files):
        i = zipfile.ZipInfo(n, (1980, 1, 1, 0, 0, 0)); i.external_attr = 0o644 << 16; i.compress_type = zipfile.ZIP_DEFLATED; z.writestr(i, files[n])
print(out, len(files), 'files')
