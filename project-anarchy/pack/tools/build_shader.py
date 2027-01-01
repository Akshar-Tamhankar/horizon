"""Adds waving plants and a brighter End and Nether to Shallows 0.3.52 by HellOwhatAs (MIT,
github.com/HellOwhatAs/Shallows).

    python3 build_shader.py Shallows-0.3.52.hshader OUT.hshader

The Overworld stays as it is but for the wind, options and defaults included. It gets its own id and name, so the
original can be installed beside it and the launcher doesn't replace this one with an update that has no wind."""
import hashlib, os, sys, zipfile
src, out = sys.argv[1:3]
assert hashlib.sha256(open(src, 'rb').read()).hexdigest() == '0806d45611c8583353ef088749f3f72dd0705c2eb6f53818eb821150592a79d0', 'not Shallows 0.3.52 from the registry'
z = zipfile.ZipFile(src); files = {n: z.read(n) for n in z.namelist()}
def once(s, a, b): assert s.count(a) == 1, a; return s.replace(a, b)
t = files['horizon-shaders.toml'].decode()
t = once(t, 'id = "shallows"\n', 'id = "shallows_wind"\n'); t = once(t, 'name = "Shallows"\nversion', 'name = "Shallows + Wind"\nversion')
t = once(t, 'version = "0.3.52"', 'version = "0.3.52-pa2"'); t = once(t, 'shared = ["air.wgsl"]', 'shared = ["air.wgsl", "dims.wgsl"]')
t = once(t, '[sky]\n', '[sky]\nend_sky = true\n')
t = once(t, 'authors = ["HellOwhatAs"]', 'authors = ["HellOwhatAs", "Project Anarchy (wind)"]')
t = once(t, 'and a faithful vanilla aesthetic."\n', 'and a faithful vanilla aesthetic. With waving plants and a brighter End and Nether."\n')
plants = '''"block/short_grass", "block/short_dry_grass", "block/tall_dry_grass", "block/fern", "block/bush", "block/firefly_bush",
    "block/dead_bush", "block/*_sapling", "block/dandelion", "block/poppy", "block/blue_orchid", "block/allium",
    "block/azure_bluet", "block/*_tulip", "block/oxeye_daisy", "block/cornflower", "block/lily_of_the_valley",
    "block/wither_rose", "block/torchflower", "block/closed_eyeblossom", "block/open_eyeblossom", "block/wheat_stage*",
    "block/carrots_stage*", "block/potatoes_stage*", "block/beetroots_stage*", "block/sweet_berry_bush_stage*"'''
tall = lambda h: ', '.join(f'"block/{n}_{h}"' for n in ('tall_grass', 'large_fern', 'lilac', 'rose_bush', 'peony', 'sunflower'))
t = once(t, '[[textures]]\nid = "sl_field"', f'''# What the wind moves: small plants, the lower and the upper half of tall ones, leaves.
[[materials]]
id = 10
sprites = [
    {plants},
]

[[materials]]
id = 11
sprites = [{tall('bottom')}]

[[materials]]
id = 12
sprites = [{tall('top')}, "block/sunflower_front", "block/sunflower_back"]

[[materials]]
id = 13
sprites = ["block/*_leaves"]

[vertex]
file = "sway.wgsl"

[[textures]]
id = "sl_field"''')
t = once(t, '"page:sky", "page:lighting"]', '"page:sky", "page:lighting", "page:wind", "page:dimensions"]')
t = once(t, '# The page hierarchy defines display order.', '''[[pages]]
id = "wind"
name = "Wind"
description = "Grass, flowers, crops and leaves move with the wind. Rain makes it stronger."
columns = 1
items = ["waving", "wind_strength"]

[[pages]]
id = "dimensions"
name = "End & Nether"
description = "Extra light in the dimensions without a sun. 0 is Minecraft's own light."
columns = 1
items = ["end_light", "nether_light"]

# The page hierarchy defines display order.''')
t = t.rstrip('\n') + '''

# Wind
[[options]]
id = "waving"
name = "Waving Plants"
description = "Moves grass, flowers, crops and leaves, and their shadows. Turn off for a few more frames per second."
type = "bool"
default = true

[[options]]
id = "wind_strength"
name = "Wind Strength"
description = "How far plants bend."
type = "float"
default = 1.0
min = 0.0
max = 2.0
step = 0.1

# End and Nether
[[options]]
id = "end_light"
name = "End Light"
description = "Extra light in the End, so the dragon, the pillars and endermen stand out."
type = "float"
default = 1.0
min = 0.0
max = 2.0
step = 0.1

[[options]]
id = "nether_light"
name = "Nether Light"
description = "Extra light in the Nether."
type = "float"
default = 1.0
min = 0.0
max = 2.0
step = 0.1
'''
def edit(name, *pairs):
    s = files[name].decode()
    for a, b in pairs: s = once(s, a, b)
    files[name] = s.encode()
edit('material.wgsl', ('''        return sl_vanilla_fog(vec4<f32>(sl_ore(original.rgb, input.albedo.rgb, input), original.a), input.position);''',
'''        var rgb = original.rgb;
        if input.emission <= 0.0 && input.fluid != 2u { rgb = pa_ambient(rgb, input.albedo.rgb * input.shaded_tint.rgb, input.normal, false); }
        return sl_vanilla_fog(vec4<f32>(sl_ore(rgb, input.albedo.rgb, input), original.a), input.position);'''))
edit('entity.wgsl', ('''    let c = vec4<f32>(rgb, input.albedo.a * input.tint.a);''',
'''    if frame.dimension != 0 && !input.full_light { rgb = pa_ambient(rgb, base, input.normal, input.kind == 0u); }
    let c = vec4<f32>(rgb, input.albedo.a * input.tint.a);'''))
edit('fog.wgsl', ('let f = vanilla_fog(p);', 'let f = pa_fog(p);'), ('return Surface(vec4<f32>(frame.fog_color, c.a));', 'return Surface(vec4<f32>(pa_fog_color(), c.a));'),
    ('let bg = pow(max(frame.fog_color, vec3<f32>(0.0)), power);', 'let bg = pow(max(pa_fog_color(), vec3<f32>(0.0)), power);'))
edit('sky.wgsl', ('    if frame.dimension != 0 ||', '''    if frame.dimension == 1 && frame.eye_in == 0u && frame.blindness <= 0.0 && frame.darkness <= 0.0 {
        return vec4<f32>(pa_end_sky(normalize(input.direction)), 1.0);
    }
    if frame.dimension != 0 ||'''))
files['horizon-shaders.toml'] = t.encode()
for n in ('sway.wgsl', 'dims.wgsl'): files[n] = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), n), 'rb').read()
files['README.md'] = b'''# Shallows + Wind

[Shallows](https://github.com/HellOwhatAs/Shallows) 0.3.52 by HellOwhatAs (MIT) with waving grass, plants and leaves
and a brighter End and Nether, made for the Project Anarchy pack. The changes are `sway.wgsl`, `dims.wgsl`, the places
that call them and their options.
Not made or endorsed by the author of Shallows. The original's own notes follow.

''' + files['README.md']
with zipfile.ZipFile(out, 'w') as o:
    for n in sorted(files):
        i = zipfile.ZipInfo(n, (1980, 1, 1, 0, 0, 0)); i.external_attr = 0o644 << 16; i.compress_type = zipfile.ZIP_DEFLATED; o.writestr(i, files[n])
print(out, hashlib.sha256(open(out, 'rb').read()).hexdigest())
