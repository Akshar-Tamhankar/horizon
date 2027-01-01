#!/usr/bin/env python3
"""Farmer's Delight (vectorwing, MIT) -> Project Anarchy's cooking data and resource pack.
gen.py <upstream checkout> <vanilla resources root> <cooking.json out> <resourcepack out> <datapack out>
Run with -I. Reads data and assets only; runs nothing of the mod's."""
import itertools, json, os, re, shutil, struct, sys, zlib
from pathlib import Path
UP, VAN, OUT, RP, DP = map(Path, sys.argv[1:6])
GEN = UP/'src/generated/resources'; RES = UP/'src/main/resources'; JAVA = UP/'src/main/java/vectorwing/farmersdelight'
FD = 'farmersdelight:'
lang = json.loads((RES/'assets/farmersdelight/lang/en_us.json').read_text())
vitems = json.loads((VAN/'items.json').read_text())

# ---------------------------------------------------------------- items: id -> vanilla base item
BASE = dict(
 cabbage='melon_slice', tomato='apple', onion='poisonous_potato', cabbage_leaf='dried_kelp',
 rice='pumpkin_seeds', cabbage_seeds='melon_seeds', tomato_seeds='pumpkin_seeds', rice_panicle='rabbit_hide',
 fried_egg='cookie', tomato_sauce='beetroot_soup', wheat_dough='baked_potato', raw_pasta='baked_potato',
 pie_crust='pumpkin_pie', pumpkin_slice='melon_slice',
 minced_beef='beef', beef_patty='cooked_beef', chicken_cuts='chicken', cooked_chicken_cuts='cooked_chicken',
 bacon='porkchop', cooked_bacon='cooked_porkchop', cod_slice='cod', cooked_cod_slice='cooked_cod',
 salmon_slice='salmon', cooked_salmon_slice='cooked_salmon', mutton_chops='mutton',
 cooked_mutton_chops='cooked_mutton', ham='porkchop', smoked_ham='cooked_porkchop',
 apple_pie='pumpkin_pie', sweet_berry_cheesecake='pumpkin_pie', chocolate_pie='pumpkin_pie',
 cake_slice='pumpkin_pie', apple_pie_slice='pumpkin_pie', sweet_berry_cheesecake_slice='pumpkin_pie',
 chocolate_pie_slice='pumpkin_pie', pumpkin_pie_slice='pumpkin_pie',
 sweet_berry_cookie='cookie', honey_cookie='cookie', melon_popsicle='melon_slice',
 glow_berry_custard='honey_bottle', milk_bottle='honey_bottle', hot_cocoa='honey_bottle',
 apple_cider='honey_bottle', melon_juice='honey_bottle',
 barbecue_stick='cooked_beef', egg_sandwich='baked_potato', chicken_sandwich='cooked_chicken',
 hamburger='cooked_beef', bacon_sandwich='cooked_porkchop', mutton_wrap='cooked_mutton',
 dumplings='baked_potato', stuffed_potato='baked_potato', cabbage_rolls='dried_kelp',
 salmon_roll='cooked_salmon', cod_roll='cooked_cod', kelp_roll='dried_kelp', kelp_roll_slice='dried_kelp',
 fruit_salad='beetroot_soup', mixed_salad='beetroot_soup', nether_salad='beetroot_soup',
 cooked_rice='mushroom_stew', bone_broth='mushroom_stew', beef_stew='rabbit_stew', chicken_soup='mushroom_stew',
 vegetable_soup='beetroot_soup', fish_stew='rabbit_stew', fried_rice='mushroom_stew', pumpkin_soup='mushroom_stew',
 baked_cod_stew='rabbit_stew', noodle_soup='mushroom_stew', onion_soup='mushroom_stew',
 bacon_and_eggs='rabbit_stew', pasta_with_meatballs='rabbit_stew', pasta_with_mutton_chop='rabbit_stew',
 mushroom_rice='mushroom_stew', roasted_mutton_chops='rabbit_stew', vegetable_noodles='beetroot_soup',
 steak_and_potatoes='rabbit_stew', ratatouille='beetroot_soup', squid_ink_pasta='mushroom_stew',
 grilled_salmon='rabbit_stew',
 tree_bark='rabbit_hide', straw='rabbit_hide', canvas='rabbit_hide',
 flint_knife='stone_sword', iron_knife='iron_sword', golden_knife='golden_sword',
 diamond_knife='diamond_sword', netherite_knife='netherite_sword',
 cooking_pot='cauldron', stove='furnace', cutting_board='oak_pressure_plate', skillet='iron_shovel',
 # what grows wild
 wild_cabbages='fern', wild_onions='allium', wild_tomatoes='dead_bush', wild_carrots='short_grass', wild_potatoes='fern',
 wild_beetroots='dead_bush', wild_rice='tall_grass', sandy_shrub='dead_bush', brown_mushroom_colony='brown_mushroom',
 red_mushroom_colony='red_mushroom', rotten_tomato='snowball',
 # storage, soil and the table
 carrot_crate='barrel', potato_crate='barrel', beetroot_crate='barrel', cabbage_crate='barrel', tomato_crate='barrel', onion_crate='barrel',
 rice_bag='white_wool', rice_bale='hay_block', straw_bale='hay_block', rope='lead', rich_soil='dirt', organic_compost='coarse_dirt',
 wooden_basket='barrel', bamboo_basket='barrel', **{w+'_cabinet': 'barrel' for w in 'oak spruce birch jungle acacia dark_oak mangrove cherry bamboo crimson warped'.split()},
 roast_chicken_block='cake', stuffed_pumpkin_block='pumpkin', honey_glazed_ham_block='cake', shepherds_pie_block='cake', gleaming_salad_block='cake', rice_roll_medley_block='cake',
 dog_food='rabbit_stew', horse_feed='wheat', canvas_rug='white_carpet', tatami='hay_block', full_tatami_mat='yellow_carpet', half_tatami_mat='yellow_carpet',
 roast_chicken='rabbit_stew', stuffed_pumpkin='mushroom_stew', honey_glazed_ham='rabbit_stew', shepherds_pie='rabbit_stew', gleaming_salad='beetroot_soup',
)
MAPS = {k: json.loads((GEN/f'data/neoforge/data_maps/item/{k}.json').read_text()) for k in ('furnace_fuels', 'compostables')}
LAYERS = {0.3: 'low', 0.5: 'low_medium', 0.65: 'medium', 0.85: 'medium_high', 1.0: 'always_add_one'}  # this game's providers of the same chances
java_items = (JAVA/'common/registry/ModItems.java').read_text()
food_java = (JAVA/'common/FoodValues.java').read_text()
DUR = {k: int(v) for k, v in re.findall(r'int (\w+_DURATION) = (\d+);', food_java)}
FOODS = {}
for name, body in re.findall(r'FoodProperties (\w+) = (.*?);', food_java, re.S):
    if name == 'KELP_ROLL':
        assert 'new FoodProperties(12, 12, false, 2.4f' in body
        FOODS[name] = dict(nutrition=12, saturation=12.0, seconds=2.4, effects=[]); continue
    m = re.search(r'nutrition\((\d+)\)\.saturationModifier\(([\d.]+)[fF]\)', body)
    n, s = (int(m[1]), float(m[2])) if m else (0, 0.0)
    f = dict(nutrition=n, saturation=round(n*s*2, 4), seconds=0.8 if '.fast()' in body else 1.6, effects=[])
    if '.alwaysEdible()' in body: f['always'] = True
    for e, d, a, rest, p in re.findall(r'MobEffectInstance\(MobEffects\.(\w+), (\d+), (\d+)(, false, false)?\), ([\d.]+)F', body):
        e = {'MOVEMENT_SPEED': 'speed', 'CONFUSION': 'nausea'}.get(e, e.lower())
        f['effects'].append(dict(id='minecraft:'+e, duration=int(d), amplifier=int(a), show=not rest, probability=float(p)))
    m = re.search(r'nourishment\((\w+)\)', body)
    if m: f['nourishment'] = DUR[m[1]]
    FOODS[name] = f
TIERS = dict(flint=(131, 4.0, 1.0), iron=(250, 6.0, 2.0), golden=(32, 12.0, 0.0), diamond=(1561, 8.0, 3.0), netherite=(2031, 9.0, 4.0))
ITEMS = {}
for id, base in BASE.items():
    m = re.search(r'registerWithTab\("%s",(.*?)\);\n' % id, java_items, re.S); assert m, id
    decl = m[1]; it = dict(base='minecraft:'+base, key=None)
    for k in (f'item.farmersdelight.{id}', f'block.farmersdelight.{id}'):
        if k in lang: it['key'], it['name'] = k, lang[k]; break
    assert it['key'], id
    bowl, drink = 'bowlFoodItem' in decl, 'drinkItem()' in decl
    m = re.search(r'stacksTo\((\d+)\)', decl)
    it['max'] = 16 if bowl or drink else int(m[1]) if m else 1 if 'knife' in id else 64
    if bowl or 'craftRemainder(Items.BOWL)' in decl: it['remainder'] = 'minecraft:bowl'
    if drink or 'craftRemainder(Items.GLASS_BOTTLE)' in decl: it['remainder'] = 'minecraft:glass_bottle'
    m = re.search(r'FoodValues\.(\w+)', decl)
    if m: it['food'] = FOODS[m[1]]
    if drink or 'DrinkableItem' in decl: it['drink'] = True
    if id == 'melon_juice': it['action'] = 'heal'
    if id == 'milk_bottle': it['action'] = 'cure_any'
    if id == 'hot_cocoa': it['action'] = 'cure_harmful'
    if id == 'melon_popsicle': it['action'] = 'extinguish'
    f = MAPS['furnace_fuels']; burns = f['values'].get(FD+id) or (f['values']['#farmersdelight:cabinets/wooden'] if id.endswith('_cabinet') and FD+id not in f['remove'] else None)
    if burns: it['fuel'] = burns['burn_time']
    if (c := MAPS['compostables']['values'].get(FD+id)): it['compost'] = 'minecraft:compostable/'+LAYERS[c['chance']]
    t = 'tooltip.farmersdelight.'+('placeable_sneaking' if id == 'skillet' else 'placeable' if 'PlaceableItem' in decl else id)
    if id in ('dog_food', 'horse_feed'): t += '.when_feeding'
    if t in lang: it['tip'] = dict(key=t, text=lang[t])
    if id.endswith('_knife'):
        uses, speed, bonus = TIERS[id[:-6]]
        it['weapon'] = dict(durability=uses, damage=0.5+bonus, speed=-2.0, knockback=0.0, mining=speed, kind='knife')
    if id == 'skillet': it['weapon'] = dict(durability=250, damage=7.0, speed=-3.1, knockback=1.0, mining=1.0, kind='skillet')
    assert it['base'] in vitems, base
    ITEMS[FD+id] = it

# ---------------------------------------------------------------- tags
V = lambda *a: ['minecraft:'+x for x in a]
NEO = {  # NeoForge 21.1's own c: tags (vanilla members only)
 'c:bones': V('bone'), 'c:buckets/water': V('water_bucket'), 'c:crops/beetroot': V('beetroot'), 'c:crops/carrot': V('carrot'),
 'c:crops/potato': V('potato'), 'c:crops/wheat': V('wheat'), 'c:drinks/milk': V('milk_bucket'), 'c:eggs': ['#minecraft:eggs'],
 'c:foods/berry': V('sweet_berries', 'glow_berries'), 'c:foods/bread': V('bread'), 'c:foods/raw_fish': V('cod', 'salmon', 'tropical_fish', 'pufferfish'),
 'c:foods/cooked_pork': V('cooked_porkchop'), 'c:foods/vegetable': V('carrot', 'golden_carrot', 'potato', 'beetroot'),
 'c:foods/leafy_green': [], 'c:ingots/iron': V('iron_ingot'), 'c:mushrooms': V('red_mushroom', 'brown_mushroom'), 'c:tools/shear': V('shears'),
}
def tag(t, seen=()):
    ns, q = t.split(':'); out = []
    vals = list(NEO.get(t, []))
    for root in (GEN/'data', VAN/'data'):
        p = root/ns/'tags/item'/(q+'.json')
        if p.exists():
            vals += [v if isinstance(v, str) else v['id'] for v in json.loads(p.read_text())['values'] if isinstance(v, str) or v.get('required', True)]
    for v in vals:
        if v.startswith('#'):
            if v[1:] not in seen: out += tag(v[1:], seen+(t,))
        else: out.append(v)
    return list(dict.fromkeys(out))
class Skip(Exception): pass
def known(i): return i in ITEMS or i in vitems
def ingredient(v):
    if isinstance(v, list): vs = [x for e in v for x in ingredient(e)]
    elif 'children' in v: vs = [x for e in v['children'] for x in ingredient(e)]
    elif v.get('type') == 'neoforge:difference': gone = ingredient(v['subtracted']); vs = [x for x in ingredient(v['base']) if x not in gone]
    elif 'tag' in v: vs = tag(v['tag'])
    elif 'item' in v: vs = [v['item']]
    elif v.get('type') == 'farmersdelight:item_ability': vs = []
    else: raise Skip(json.dumps(v))
    return [x for x in dict.fromkeys(vs) if known(x)]
def ing(v):
    r = ingredient(v)
    if not r: raise Skip('nothing matches '+json.dumps(v)[:80])
    return r
def engine_ing(v):
    r = ing(v)
    return r if all(x in vitems for x in r) else {'type': 'farmersdelight:items', 'items': r}
def result(v):
    if v['id'] not in ITEMS and v['id'] not in vitems: raise Skip('result '+v['id'])
    return dict(id=v['id'], count=v.get('count', 1))
pot, cut, table, left_out = [], [], {}, {}
for p in sorted((GEN/'data/farmersdelight/recipe').rglob('*.json')):
    d = json.loads(p.read_text()); rid = FD+str(p.relative_to(GEN/'data/farmersdelight/recipe'))[:-5]
    try:
        t = d['type']
        if t == 'farmersdelight:cooking':
            r = dict(id=rid, ingredients=[ing(x) for x in d['ingredients']], result=result(d['result']), time=d.get('cookingtime', 200), xp=d.get('experience', 0.0))
            if 'container' in d: r['container'] = d['container']['id']
            pot.append(r)
        elif t == 'farmersdelight:cutting':
            res = []
            for x in d['result']:
                try: res.append(dict(result(x['item']), chance=x.get('chance', 1.0)))
                except Skip: left_out[rid+' -> '+x['item']['id']] = 'extra result left out'
            if not res: raise Skip('no result')
            cut.append(dict(id=rid, input=ing(d['ingredients']), tool=ing(d['tool']), result=res, **({'sound': d['sound']['sound_id']} if 'sound' in d else {})))
        elif t.startswith('minecraft:'):
            d = dict(d); r = result(d['result'] if isinstance(d['result'], dict) else {'id': d['result']})
            for k in ('ingredient', 'base', 'addition', 'template'):
                if k in d: d[k] = engine_ing(d[k])
            if 'ingredients' in d: d['ingredients'] = [engine_ing(x) for x in d['ingredients']]
            if 'key' in d: d['key'] = {k: engine_ing(v) for k, v in d['key'].items()}
            d['result'] = r; table[rid] = d
        elif t == 'farmersdelight:dough': table[rid] = {'type': 'minecraft:crafting_shapeless', 'category': 'misc', 'ingredients': [['minecraft:wheat'], ['minecraft:water_bucket']], 'result': {'id': FD+'wheat_dough', 'count': 1}}
        else: raise Skip('type '+t)
    except Skip as e: left_out[rid] = str(e)
# RecipeManager order: by id.
loot = {}
for p in sorted((GEN/'data/farmersdelight/loot_modifiers').glob('add_loot_*.json')):
    d = json.loads(p.read_text()); target = next(c['loot_table_id'] for c in d['conditions'] if 'loot_table_id' in c)
    t = json.loads((GEN/'data/farmersdelight/loot_table'/(d['table'].split(':')[1]+'.json')).read_text()); pools = []
    for pool in t['pools']:
        es = []
        for e in pool['entries']:
            fn = {f['function']: f for f in e.get('functions', [])}
            c = fn.get('minecraft:set_count', {}).get('count', 1); dm = fn.get('minecraft:set_damage', {}).get('damage')
            lo, hi = (c['min'], c['max']) if isinstance(c, dict) else (c, c)
            en = dict(weight=e.get('weight', 1), min=int(lo), max=int(hi))
            if e['type'] == 'minecraft:item' and known(e['name']): en['id'] = e['name']
            elif e['type'] == 'minecraft:item': left_out['loot '+target+' '+e['name']] = 'item not ported'
            if dm: en['damage'] = [dm['min'], dm['max']] if isinstance(dm, dict) else [dm, dm]
            if set(fn) - {'minecraft:set_count', 'minecraft:set_damage'}: left_out['loot '+target+' '+e['name']+' enchantments'] = ','.join(set(fn))
            es.append(en)
        r = pool['rolls']; pools.append(dict(rolls=[int(r['min']), int(r['max'])] if isinstance(r, dict) else [int(r), int(r)], entries=es))
    loot[target] = pools
# Mob drops: the knife's scavenging and the zombies' and illagers' onions.
mobs = []
for p in sorted((GEN/'data/farmersdelight/loot_modifiers').glob('*.json')):
    if not p.name.startswith(('scavenging_', 'add_onion_')) or p.stem == 'scavenging_pumpkin': continue
    d = json.loads(p.read_text()); assert d['type'] == 'farmersdelight:add_item' and known(d['item']), p
    m = dict(item=d['item'], mobs=[], knife=False, player=False)
    def walk(c):
        k = c['condition'].split(':')[1]
        if k == 'any_of': [walk(t) for t in c['terms']]
        elif k == 'killed_by_player': m['player'] = True
        elif k == 'random_chance_with_enchanted_bonus':
            assert c['enchantment'] == 'minecraft:looting'; e = c['enchanted_chance']
            m['chance'] = [c['unenchanted_chance'], e['base'], e['per_level_above_first']]
        elif c['entity'] == 'attacker': assert c['predicate'] == {'equipment': {'mainhand': {'items': '#farmersdelight:tools/knives'}}}; m['knife'] = True
        elif 'type' in c['predicate']: m['mobs'].append(c['predicate']['type'])
        elif 'flags' in c['predicate']: m['burning'] = c['predicate']['flags']['is_on_fire']
        else: raise AssertionError(c)
    for c in d['conditions']: walk(c)
    mobs.append(m)
OUT.parent.mkdir(parents=True, exist_ok=True)
data = dict(items=ITEMS, pot=pot, cutting=cut, recipes=table, loot=loot, mobs=mobs)
used = {r['result']['id'] for r in pot} | {x['id'] for r in cut for x in r['result']} | {r['result']['id'] for r in table.values()}
OUT.write_text(json.dumps(data, indent=0, sort_keys=True, ensure_ascii=False)+'\n')
print(len(ITEMS), 'items', len(pot), 'pot', len(cut), 'cutting', len(table), 'table recipes', len(loot), 'loot tables')
print('not made by any recipe:', sorted(set(ITEMS)-used))
print('left out:'); [print('  ', k, '|', v) for k, v in left_out.items()]

# ---------------------------------------------------------------- resource pack
def png_read(b):
    assert b[:8] == b'\x89PNG\r\n\x1a\n'; at, idat, pal, trns = 8, b'', None, b''
    while at < len(b):
        n, t = struct.unpack('>I4s', b[at:at+8]); c = b[at+8:at+8+n]; at += 12+n
        if t == b'IHDR': w, h, depth, ct, _, _, il = struct.unpack('>IIBBBBB', c)
        elif t == b'PLTE': pal = c
        elif t == b'tRNS': trns = c
        elif t == b'IDAT': idat += c
    assert il == 0; ch = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ct]; raw = zlib.decompress(idat); bpp = max(1, ch*depth//8); stride = (w*ch*depth+7)//8
    prev = bytearray(stride); px = []
    for y in range(h):
        f = raw[y*(stride+1)]; line = bytearray(raw[y*(stride+1)+1:(y+1)*(stride+1)])
        for i in range(stride):
            a = line[i-bpp] if i >= bpp else 0; u = prev[i]; c = prev[i-bpp] if i >= bpp else 0
            if f == 1: line[i] = (line[i]+a) & 255
            elif f == 2: line[i] = (line[i]+u) & 255
            elif f == 3: line[i] = (line[i]+(a+u)//2) & 255
            elif f == 4:
                e = a+u-c; pa, pb, pc = abs(e-a), abs(e-u), abs(e-c)
                line[i] = (line[i]+(a if pa <= pb and pa <= pc else u if pb <= pc else c)) & 255
        prev = line; vals = []
        if depth == 8: vals = list(line)
        elif depth < 8:
            for i in range(w*ch): vals.append((line[i*depth//8] >> (8-depth-(i*depth) % 8)) & ((1 << depth)-1))
        else: vals = list(line[::2])
        for x in range(w):
            v = vals[x*ch:(x+1)*ch]
            if ct == 3: i = v[0]; px.append((*pal[i*3:i*3+3], trns[i] if i < len(trns) else 255))
            elif ct == 0: g = v[0]*255//((1 << min(depth, 8))-1); px.append((g, g, g, 255))
            elif ct == 4: px.append((v[0],)*3+(v[1],))
            elif ct == 2: px.append((*v, 255))
            else: px.append(tuple(v))
    return w, h, px
def png_write(w, h, px):
    raw = b''.join(b'\0'+b''.join(bytes(p) for p in px[y*w:(y+1)*w]) for y in range(h))
    ck = lambda t, c: struct.pack('>I', len(c))+t+c+struct.pack('>I', zlib.crc32(t+c))
    return b'\x89PNG\r\n\x1a\n'+ck(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))+ck(b'IDAT', zlib.compress(raw, 9))+ck(b'IEND', b'')
if RP.exists(): shutil.rmtree(RP)
A = RP/'assets/farmersdelight'
def put(path, v):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(v) if isinstance(v, bytes) else path.write_text(json.dumps(v, indent=1, ensure_ascii=False)+'\n')
VT = VAN/'assets/minecraft/textures'
def tex(name): return (RES/'assets/farmersdelight/textures'/(name+'.png'))
def overlay(name, vanilla):
    """The mod's texture without the pixels that are the game's own (`vanilla`), for a layer over it; None if it can't be one."""
    w, h, a = png_read(tex(name).read_bytes()); vw, vh, b = png_read((VT/(vanilla+'.png')).read_bytes())
    if (w, h) != (vw, vh) or any(p[3] == 0 and q[3] > 0 for p, q in zip(a, b)): return None
    same = sum(p == q and p[3] > 0 for p, q in zip(a, b)); px = [(0, 0, 0, 0) if p == q or p[3] == 0 else p for p, q in zip(a, b)]
    return same, png_write(w, h, px)
MIXED = {}  # item textures partly drawn from a game texture (the 26.4.1 Horizon port's list)
for n in 'baked_cod_stew beef_stew bone_broth chicken_soup cooked_rice fish_stew fried_rice fruit_salad nether_salad pumpkin_soup tomato_sauce'.split(): MIXED[n] = 'item/bowl'
def item_textures(id):
    """layers of the flat item model"""
    if id in MIXED:
        o = overlay('item/'+id, MIXED[id])
        if o: put(A/f'textures/item/{id}.png', o[1]); print('  layered', id, 'game pixels left out:', o[0]); return {'layer0': 'minecraft:'+MIXED[id], 'layer1': FD+'item/'+id}
        print('  NOT layered', id)
    shutil.copy(tex('item/'+id), (A/f'textures/item/{id}.png'))
    return {'layer0': FD+'item/'+id}
(A/'textures/item').mkdir(parents=True); (A/'textures/block').mkdir(parents=True)
for f in sorted((RES/'assets/farmersdelight/lang').glob('*.json')):
    d = json.loads(f.read_text()); ok = {v['key'] for v in ITEMS.values()} | {v['tip']['key'] for v in ITEMS.values() if 'tip' in v}
    d = {k: v for k, v in d.items() if k in ok or k == 'effect.farmersdelight.nourishment'}
    if d: put(A/'lang'/f.name, d)
def model(rel):
    for r in (RES, GEN):
        p = r/'assets/farmersdelight/models'/(rel+'.json')
        if p.exists(): return {k: v for k, v in json.loads(p.read_text()).items() if k != 'overrides'}
used_blocks = set()
def add_model(rel):
    """a model of the mod's, its parents and its textures, as they are"""
    if (A/f'models/{rel}.json').exists(): return FD+rel
    m = model(rel); assert m, rel
    if (l := layered(rel)): put(A/f'models/{rel}.json', l); return FD+rel
    put(A/f'models/{rel}.json', {k: v for k, v in m.items() if k != 'render_type'})
    for t in m.get('textures', {}).values():
        t = t if isinstance(t, str) else t['sprite']
        if t.startswith(FD): used_blocks.add(t[len(FD):])
    p = m.get('parent', '')
    if p.startswith(FD): add_model(p[len(FD):])
    return FD+rel
# Block textures partly drawn from a game texture with its own colours (the 26.4.1 Horizon port's list): what is the
# game's is left out of them, and drawn from the player's own game under them.
DRAWN_ON = {'block/bamboo_cabinet_side': 'block/bamboo_trapdoor', 'block/crimson_cabinet_front': 'block/crimson_trapdoor', 'block/organic_compost_stage0': 'block/podzol_top',
            'block/stuffed_pumpkin_bottom': 'block/pumpkin_top', **{f'block/bamboo_basket_{s}': 'block/scaffolding_top' for s in ('bottom', 'side', 'top')}}
DRAWN_ON = {k: v for k, v in DRAWN_ON.items() if (o := overlay(k, v)) and o[0] >= 16}
def vanilla_model(rel): return json.loads((VAN/f'assets/minecraft/models/{rel}.json').read_text())
def layered(rel):
    """a model that uses such a texture: its cuboids once with the game's texture, and once with the mod's over it"""
    m, textures, elements, rest = model(rel), {}, None, {}
    while m:
        textures = {**m.get('textures', {}), **textures}; elements = elements or m.get('elements')
        rest = {**{k: v for k, v in m.items() if k in ('display', 'gui_light', 'ambientocclusion')}, **rest}
        p = m.get('parent', '')
        if 'builtin' in p or 'item/' in p and not p.startswith(FD): return None
        m = model(p[len(FD):]) if p.startswith(FD) else vanilla_model(p.split(':')[-1]) if p and p.split(':')[-1] not in ('block/block',) else None
    def of(t):
        for _ in range(9):
            if not t.startswith('#'): return t
            t = textures.get(t[1:], '#')
        return ''
    def base(t): t = of(t); return DRAWN_ON.get(t[len(FD):]) if t.startswith(FD) else None
    if not elements or not any(base('#'+k) for k in textures if isinstance(textures[k], str)): return None
    out = []
    for e in elements:
        under = {d: {**f, 'texture': 'minecraft:'+base(f['texture'])} for d, f in e['faces'].items() if base(f['texture'])}
        plain = {d: {**f, 'texture': of(f['texture'])} for d, f in e['faces'].items()}
        out.append({**e, 'faces': {**plain, **under}})
        if under: out.append({**e, 'faces': {d: plain[d] for d in under}})
    names = {}
    for e in out:
        for f in e['faces'].values(): f['texture'] = '#'+names.setdefault(f['texture'], f't{len(names)}')
    for t in names:
        if t.startswith(FD) and t[len(FD):] in DRAWN_ON:
            t = t[len(FD):]; o = overlay(t, DRAWN_ON[t]); q = A/f'textures/{t}.png'; q.parent.mkdir(parents=True, exist_ok=True)
            if o: q.write_bytes(o[1]); print('  layered', t, 'game pixels left out:', o[0])
            else: print('  NOT layered', t); used_blocks.add(t)
        elif t.startswith(FD): used_blocks.add(t[len(FD):])
    return {'parent': 'minecraft:block/block', **rest, 'textures': {'particle': of('#particle') if 'particle' in textures else next(iter(names)), **{v: k for k, v in names.items()}}, 'elements': out}
def textures_in():
    """copies the textures the models added so far use"""
    for t in sorted(used_blocks):
        p = tex(t); q = A/f'textures/{t}.png'
        if q.exists(): continue
        q.parent.mkdir(parents=True, exist_ok=True); shutil.copy(p, q)
        if (m := Path(str(p)+'.mcmeta')).exists(): shutil.copy(m, Path(str(q)+'.mcmeta'))
def block_model(name):
    m = model('block/'+name); put(A/f'models/block/{name}.json', m)
    for t in m.get('textures', {}).values():
        if t.startswith(FD): used_blocks.add(t[len(FD):])
for n in ('cooking_pot', 'cooking_pot_tray', 'cooking_pot_handle', 'skillet', 'skillet_tray', 'cutting_board'): block_model(n)
# The stove's brick texture is the game's: a cube of it with the mod's own pixels over it.
def cube(name, front, top):
    faces = lambda f, t, s, b: {'north': {'texture': f}, 'south': {'texture': s}, 'east': {'texture': s}, 'west': {'texture': s}, 'up': {'texture': t}, 'down': {'texture': b}}
    put(A/f'models/block/{name}.json', {'parent': 'minecraft:block/block', 'textures': {'particle': 'minecraft:block/bricks', 'bricks': 'minecraft:block/bricks', **{k: FD+'block/'+v for k, v in dict(front=front, side='stove_side', top=top, bottom='stove_bottom').items()}},
        'elements': [{'from': [0, 0, 0], 'to': [16, 16, 16], 'faces': faces('#bricks' if front == 'stove_front' else '#front', '#top', '#bricks', '#bottom')}]
        + [{'from': [0, 0, 0], 'to': [16, 16, 16], 'faces': {k: v for k, v in faces('#front', '#top', '#side', '#bottom').items() if k in ('south', 'east', 'west') or (k == 'north' and front == 'stove_front')}}]})
cube('stove', 'stove_front', 'stove_top'); cube('stove_on', 'stove_front_on', 'stove_top_on')
for n in ('stove_front', 'stove_side'):
    same, b = overlay('block/'+n, 'block/bricks'); put(A/f'textures/block/{n}.png', b); print('  layered', n, 'game pixels left out:', same)
used_blocks |= {'block/'+n for n in ('stove_bottom', 'stove_front_on', 'stove_top', 'stove_top_on')}
for t in used_blocks:
    p = tex(t); (A/f'textures/{t}.png').parent.mkdir(parents=True, exist_ok=True); shutil.copy(p, A/f'textures/{t}.png')
    if (m := Path(str(p)+'.mcmeta')).exists(): shutil.copy(m, A/f'textures/{t}.png.mcmeta')
# Every item: the vanilla base's model definition picks ours by custom_model_data, and falls back to the game's own.
SHOWN = {}  # base -> [(string, model)]
for id, it in ITEMS.items():
    n = id[len(FD):]
    if n in ('cooking_pot', 'stove'): SHOWN.setdefault(it['base'], []).append((id, FD+'block/'+n)); continue
    m = model('item/'+n)
    if not tex('item/'+n).exists() and n not in ('skillet', 'cutting_board'):
        SHOWN.setdefault(it['base'], []).append((id, add_model('item/'+n))); textures_in(); continue
    if n in ('skillet', 'cutting_board'):
        put(A/f'models/item/{n}.json', m)
        for t in m.get('textures', {}).values():
            if t.startswith(FD) and not (A/f'textures/{t[len(FD):]}.png').exists(): shutil.copy(tex(t[len(FD):]), A/f'textures/{t[len(FD):]}.png')
    else:
        tx = item_textures(n); parent = (m or {}).get('parent', 'minecraft:item/generated')
        m = dict(m or {}, parent='minecraft:item/'+parent.split('/')[-1] if parent.split('/')[-1] in ('generated', 'handheld') else parent)
        if parent.startswith(FD):
            pm = model(parent[len(FD):]); put(A/f'models/{parent[len(FD):]}.json', pm)
        m['textures'] = tx if len(m.get('textures', {})) <= 1 else m['textures']
        put(A/f'models/item/{n}.json', m)
    SHOWN.setdefault(it['base'], []).append((id, FD+'item/'+n))
# What the server's displays show for a placed block (not items a player holds).
for base, s, mod in (('minecraft:cauldron', 'cooking_pot_tray', 'cooking_pot_tray'), ('minecraft:cauldron', 'cooking_pot_handle', 'cooking_pot_handle'), ('minecraft:furnace', 'stove_on', 'stove_on'),
                     ('minecraft:polished_blackstone_pressure_plate', 'placed_skillet', 'skillet'), ('minecraft:polished_blackstone_pressure_plate', 'placed_skillet_tray', 'skillet_tray'), ('minecraft:oak_pressure_plate', 'placed_cutting_board', 'cutting_board')):
    SHOWN.setdefault(base, []).append((FD+s, FD+'block/'+mod))
def variants_of(block):
    p = next(q for q in (GEN/f'assets/farmersdelight/blockstates/{block}.json', RES/f'assets/farmersdelight/blockstates/{block}.json') if q.exists()); return json.loads(p.read_text())['variants']
def looks(block, **want):
    """the model of the state of `block` that has the properties `want`"""
    for k, v in variants_of(block).items():
        if dict(x.split('=') for x in k.split(',') if x).items() >= want.items(): v = v[0] if isinstance(v, list) else v; return v
    raise KeyError((block, want))
for n in [i[len(FD):] for i in ITEMS]:
    show = lambda base, s, **want: SHOWN.setdefault('minecraft:'+base, []).append((FD+s, add_model(looks(n, **want)['model'][len(FD):])))
    if n.endswith('_cabinet'):
        for o in ('false', 'true'): show('barrel', 'placed_'+n+('_open' if o == 'true' else ''), facing='north', open=o)
    elif n.endswith('_basket'):
        # The mouth is shut a little way in: the barrel under it would show there.
        rel = 'block/placed_'+n; m = json.loads((A/f"models/{add_model('block/'+n)[len(FD):]}.json").read_text())
        m = {k: v for k, v in m.items()}; el = m.get('elements') or model('block/template_basket')['elements']
        m['textures'] = {**m.get('textures', {}), 'inside': FD+f'block/{n}_bottom'}
        m['elements'] = el+[{'from': [2, 15.9, 2], 'to': [14, 16, 14], 'faces': {'up': {'uv': [2, 2, 14, 14], 'texture': '#inside'}}}]
        put(A/f'models/{rel}.json', m); SHOWN.setdefault('minecraft:barrel', []).append((FD+'placed_'+n, FD+rel))
    elif n.endswith('_block'):
        last = 8 if 'medley' in n else 4
        for k in range(0 if 'pumpkin' not in n else 1, last+1): show('cake', n+(f'_stage{last-k}' if k else '_leftovers'), facing='north', servings=str(k))
    elif n in ('apple_pie', 'sweet_berry_cheesecake', 'chocolate_pie'):
        for k in range(4): show('pumpkin_pie', n+(f'_slice{k}' if k else '_whole'), facing='north', bites=str(k))
textures_in()
for base, cases in SHOWN.items():
    n = base.split(':')[1]; vanilla = json.loads((VAN/f'assets/minecraft/items/{n}.json').read_text())
    assert vanilla['model']['type'] == 'minecraft:model', (base, vanilla)
    put(RP/f'assets/minecraft/items/{n}.json', {**{k: v for k, v in vanilla.items() if k != 'model'}, 'model': {'type': 'minecraft:select', 'property': 'minecraft:custom_model_data', 'index': 0,
        'cases': [{'when': s, 'model': {'type': 'minecraft:model', 'model': m}} for s, m in cases], 'fallback': vanilla['model']}})
# The blocks: vanilla states no world holds otherwise (horizon-world's level/cooking_blocks.rs has the numbering).
STRINGS, PROPAGULES = {}, {}
for block, first, ages in (('onions', 0, [0, 0, 1, 1, 2, 2, 2, 3]), ('cabbages', 8, range(8)), ('budding_tomatoes', 16, range(4)), ('tomatoes', 20, range(4)), ('tomatoes_on_rope', 24, range(4)),
                           ('brown_mushroom_colony', 32, range(4)), ('red_mushroom_colony', 36, range(4))):
    for age, stage in enumerate(ages): STRINGS[first+age] = f'{block}_stage{stage}'
MATS = {40: looks('canvas_rug'), **{41+i: looks('half_tatami_mat', facing=f) for i, f in enumerate(('north', 'south', 'west', 'east'))},
        **{45+i+4*h: looks('full_tatami_mat', facing=f, part=('foot', 'head')[h]) for i, f in enumerate(('north', 'south', 'west', 'east')) for h in (0, 1)}}
STRINGS.update({28: 'wild_cabbages', 29: 'wild_tomatoes', 30: 'wild_beetroots', 31: 'sandy_shrub'})
for age in range(4): PROPAGULES[True, 0, age] = f'rice_stage{age}'; PROPAGULES[False, 0, age] = f'rice_panicles_stage{age}'
PROPAGULES.update({(True, 1, 1): 'rice_supporting', (True, 1, 0): 'wild_rice_bottom', (False, 1, 0): 'wild_rice_top',
                   (False, 1, 1): 'wild_onions', (False, 1, 2): 'wild_carrots', (False, 1, 3): 'wild_potatoes'})
B = ('false', 'true')
strings = {tuple(sorted(k.split(','))): v for k, v in json.loads((VAN/'assets/minecraft/blockstates/tripwire.json').read_text())['variants'].items()}
variants = {}; n_ours = 0
for i in range(128):
    n = i & 31; attached, disarmed = B[i >> 5 & 1], B[i >> 6 & 1]
    p = dict(attached=attached, east=B[n >> 3 & 1], north=B[n >> 2 & 1], south=B[n >> 1 & 1], west=B[n & 1])
    look = strings[tuple(sorted(f'{k}={v}' for k, v in p.items()))]
    if disarmed == 'true' and (m := MATS.get(n + 32*(attached == 'true'))): look = {**m, 'model': add_model(m['model'][len(FD):])}
    if disarmed == 'true' and (n + 32*(attached == 'true')) in STRINGS: look = {'model': add_model('block/'+STRINGS[n + 32*(attached == 'true')])}; n_ours += 1
    variants[','.join(f'{k}={v}' for k, v in sorted(dict(p, disarmed=disarmed, powered=B[n >> 4 & 1]).items()))] = look
assert n_ours == len(STRINGS); put(RP/'assets/minecraft/blockstates/tripwire.json', {'variants': variants})
vanilla = json.loads((VAN/'assets/minecraft/blockstates/mangrove_propagule.json').read_text())['variants']; variants = {}
for hanging in B:
    for age in range(5):
        look = vanilla[f'age={age},hanging={hanging}']
        if hanging == 'true' or age == 4: variants[f'age={age},hanging={hanging}'] = look; continue
        for stage in range(2):
            for wet in B:
                ours = PROPAGULES.get((wet == 'true', stage, age))
                variants[f'age={age},hanging=false,stage={stage},waterlogged={wet}'] = {'model': add_model('block/'+ours)} if ours else look
put(RP/'assets/minecraft/blockstates/mangrove_propagule.json', {'variants': variants})
# Whole cubes: double slabs "in water".
CUBES = {'oak': 'carrot_crate', 'spruce': 'potato_crate', 'mangrove': 'beetroot_crate', 'jungle': 'cabbage_crate', 'acacia': 'tomato_crate', 'birch': 'onion_crate', 'white_wool': 'rice_bag'}
FACINGS = ('down', 'up', 'north', 'south', 'west', 'east')
CUBES = {k: looks(v) for k, v in CUBES.items()}
CUBES.update({k: looks('rice_bale', facing=f) for f, k in zip(FACINGS, ('yellow_wool', 'bamboo', 'bamboo_mosaic', 'sandstone', 'cut_sandstone', 'smooth_sandstone'))})
CUBES.update({k: looks('straw_bale', axis=a) for a, k in zip('xyz', ('end_stone_brick', 'yellow_concrete', 'sulfur'))})
CUBES.update({k: looks('organic_compost', composting=str(i)) for i, k in enumerate(('mud_brick', 'granite', 'polished_granite', 'brown_concrete', 'red_sandstone', 'cut_red_sandstone', 'smooth_red_sandstone', 'brick'))})
CUBES.update({k: looks('tatami', facing=FACINGS[i % 6], paired=B[i >= 6]) for i, k in enumerate(('light_gray_wool', 'lime_wool', 'green_wool', 'brown_wool', 'orange_wool', 'gray_wool', 'pink_wool', 'cyan_wool', 'light_blue_wool', 'magenta_wool', 'purple_wool', 'blue_wool'))})
def ours(look): return {**look, 'model': add_model(look['model'][len(FD):])}
for slab, look in CUBES.items():
    v = json.loads((VAN/f'assets/minecraft/blockstates/{slab}_slab.json').read_text())['variants']; assert set(v) == {'type=bottom', 'type=double', 'type=top'}, slab
    put(RP/f'assets/minecraft/blockstates/{slab}_slab.json', {'variants': {'type=bottom': v['type=bottom'], 'type=top': v['type=top'], 'type=double,waterlogged=false': v['type=double'], 'type=double,waterlogged=true': ours(look)}})
# Soil, rope, and what pots and pies stand in: nothing to see but their display.
v = json.loads((VAN/'assets/minecraft/blockstates/mycelium.json').read_text())['variants']; assert set(v) == {'snowy=false', 'snowy=true'}
put(RP/'assets/minecraft/blockstates/mycelium.json', {'variants': {'snowy=false': v['snowy=false'], 'snowy=true': [ours(l) for l in variants_of('rich_soil')['']]}})
v = json.loads((VAN/'assets/minecraft/blockstates/farmland.json').read_text())['variants']; at = lambda m: v[f'moisture={m}']
put(RP/'assets/minecraft/blockstates/farmland.json', {'variants': {f'moisture={m}': ours(looks('rich_soil_farmland', moisture='7' if m == 6 else '0')) if m in (5, 6) else at(m) for m in range(8)}})
v = json.loads((VAN/'assets/minecraft/blockstates/cave_vines.json').read_text())['variants']; assert set(v) == {'berries=false', 'berries=true'}
put(A/'models/block/hanging_rope.json', {'ambientocclusion': False, 'textures': model('block/rope_post')['textures'], 'elements': model('block/rope_post')['elements']}); [used_blocks.add(t[len(FD):]) for t in model('block/rope_post')['textures'].values() if t.startswith(FD)]
put(RP/'assets/minecraft/blockstates/cave_vines.json', {'variants': {f'age={a},berries={b}': {'model': FD+'block/hanging_rope'} if (a, b) == (0, 'false') else v['berries='+b] for a in range(26) for b in B}})
put(A/'models/block/unseen.json', {'textures': {'particle': 'minecraft:block/oak_planks'}}); unseen = {'model': FD+'block/unseen'}
v = json.loads((VAN/'assets/minecraft/blockstates/chorus_plant.json').read_text())
sides = FACINGS; OR = lambda *w: {'OR': [dict(x) for x in w]}
parts = [{**p, 'when': p['when']} for p in v['multipart']]
lone = {s: 'false' for s in sides}
def joined(when):
    """a part of the plant's look, but not where nothing is joined: there our own model stands"""
    if when.get(next(iter(when))) == 'true': return [{**when}]
    k = next(iter(when)); return [{**when, s: 'true'} for s in sides if s != k]
put(RP/'assets/minecraft/blockstates/chorus_plant.json', {'multipart': [{'apply': unseen, 'when': lone}] + [{'apply': p['apply'], 'when': {'OR': joined(p['when'])}} for p in parts]})
v = json.loads((VAN/'assets/minecraft/blockstates/iron_trapdoor.json').read_text())['variants']; out = {}
for k, look in v.items():
    if k != 'facing=north,half=bottom,open=false': out[k] = look
    else: out[k+',powered=false'] = look; out[k+',powered=true'] = unseen
assert len(out) == len(v)+1; put(RP/'assets/minecraft/blockstates/iron_trapdoor.json', {'variants': out})
textures_in()
# The sounds the server plays by name; the mod's other sounds are the game's own, which the server names itself.
snd = json.loads((GEN/'assets/farmersdelight/sounds.json').read_text()); keep = {}
for k in ('block.cooking_pot.boil', 'block.cooking_pot.boil_soup', 'block.cutting_board.knife_cut', 'block.skillet.add_food', 'block.skillet.sizzle'):
    keep[k] = snd[k]
    for s in snd[k]['sounds']:
        n = (s if isinstance(s, str) else s['name']).split(':')[1]; p = A/f'sounds/{n}.ogg'; p.parent.mkdir(parents=True, exist_ok=True); shutil.copy(RES/f'assets/farmersdelight/sounds/{n}.ogg', p)
put(A/'sounds.json', keep)
for f in (A/'lang').glob('*.json'):
    full = json.loads((RES/'assets/farmersdelight/lang'/f.name).read_text()); d = json.loads(f.read_text())
    d.update({k: v for k, v in full.items() if k in {s['subtitle'] for s in keep.values() if 'subtitle' in s} or k.startswith(('container.farmersdelight.', 'tooltip.farmersdelight.placeable', 'block.farmersdelight.feast', 'block.farmersdelight.rice.', 'tooltip.farmersdelight.cooking_pot', 'block.farmersdelight.cutting_board', 'block.farmersdelight.skillet', 'effect.farmersdelight.nourishment'))}); put(f, d)
# Nourishment is shown to clients as Luck (horizon-client's lan/hub.rs), which survival has no other source of.
q = RP/'assets/minecraft/textures/mob_effect/luck.png'; q.parent.mkdir(parents=True, exist_ok=True); shutil.copy(RES/'assets/farmersdelight/textures/mob_effect/nourishment.png', q)
for f in sorted((RES/'assets/farmersdelight/lang').glob('*.json')):
    full = json.loads(f.read_text()); g = A/'lang'/f.name; d = json.loads(g.read_text()) if g.exists() else {}
    d.update({k: v for k, v in full.items() if k.startswith(('advancements.farmersdelight.', 'item.farmersdelight.skillet.'))}); put(g, d)
    if 'effect.farmersdelight.nourishment' in full: put(RP/'assets/minecraft/lang'/f.name, {'effect.minecraft.luck': full['effect.farmersdelight.nourishment']})
shutil.copy(UP/'LICENSE', RP/'LICENSE-farmersdelight.txt')
put(RP/'pack.mcmeta', {'pack': {'description': "Farmer's Delight's looks for the server's cooking (MIT, vectorwing)", 'pack_format': 97, 'min_format': [97, 0], 'max_format': [9999, 0]}})
missing = [str(m) for f in A.rglob('models/**/*.json') for m in json.loads(f.read_text()).get('textures', {}).values() if m.startswith(FD) and not (A/f'textures/{m[len(FD):]}.png').exists()]
print('missing textures:', missing); print(sum(1 for _ in RP.rglob('*') if _.is_file()), 'pack files')

# ---------------------------------------------------------------- the world data pack: what grows wild
if DP.exists(): shutil.rmtree(DP)
W = DP/'data/farmersdelight'
def state(name, props=None): return {'id': 'minecraft:'+name, **({'properties': props} if props else {})}
def string(n): return state('tripwire', dict(attached=B[n >= 32], disarmed='true', powered=B[n >> 4 & 1], east=B[n >> 3 & 1], north=B[n >> 2 & 1], south=B[n >> 1 & 1], west=B[n & 1]))
def propagule(wet, stage, age): return state('mangrove_propagule', dict(hanging='false', waterlogged=B[wet], stage=str(stage), age=str(age)))
GROUND = {'dirt': '#minecraft:substrate_overworld', 'sand': '#minecraft:sand'}  # 1.21's #dirt is 26.3's #substrate_overworld
def offset(xz, y): return {'type': 'minecraft:offset', **{a: {'type': 'minecraft:trapezoid', 'min': -n, 'max': n, 'plateau': 0} for a, n in (('x', xz), ('y', y), ('z', xz))}}
air = {'type': 'minecraft:matching_blocks', 'blocks': 'minecraft:air'}
def below(blocks): return {'type': 'minecraft:matching_block_tag', 'tag': blocks[1:], 'offset': [0, -1, 0]} if isinstance(blocks, str) and blocks.startswith('#') else {'type': 'minecraft:matching_blocks', 'blocks': blocks, 'offset': [0, -1, 0]}
def on(blocks): return {'type': 'minecraft:any_of', 'predicates': [below(b) for b in blocks]} if isinstance(blocks, list) else below(blocks)
def pred(*p): return {'type': 'minecraft:block_predicate_filter', 'predicate': {'type': 'minecraft:all_of', 'predicates': list(p)}}
def tries(n, xz, y, provider, where): return {'feature': {'type': 'minecraft:simple_block', 'to_place': provider}, 'placement': [{'type': 'minecraft:count', 'count': n}, offset(xz, y), where]}
def patch(name, rarity, passes, heightmap='MOTION_BLOCKING'):
    old = json.loads((GEN/f'data/farmersdelight/worldgen/placed_feature/{name}.json').read_text())['placement']
    assert old[0]['chance'] == rarity and old[2]['heightmap'] == 'MOTION_BLOCKING'
    put(W/f'worldgen/feature/{name}.json', {'type': 'minecraft:overlay', 'features': passes})
    put(W/f'worldgen/placed_feature/{name}.json', {'feature': FD+name, 'placement': [{'type': 'minecraft:rarity_filter', 'chance': rarity}, {'type': 'minecraft:in_square'}, {'type': 'minecraft:heightmap', 'heightmap': heightmap}, {'type': 'minecraft:biome'}]})
def wild(crop, rarity, ours, beside, ground, floor=None):
    """WildCropFeature: 64 tries each for the floor, the crop (within 4) and what grows beside it (within 6)."""
    c = json.loads((GEN/f'data/farmersdelight/worldgen/configured_feature/patch_{crop}.json').read_text())['config']
    assert c.get('tries', 64) == 64 and c.get('xz_spread', 6) == 6 and c.get('y_spread', 3) == 3, c
    w = pred(air, on(ground)); passes = []
    if floor: passes.append(tries(64, 6, 3, floor, pred({'type': 'minecraft:replaceable', 'offset': [0, 1, 0]}, {'type': 'minecraft:matching_block_tag', 'tag': ground[1:]})))
    patch('patch_'+crop, rarity, passes+[tries(64, 4, 3, ours, w), tries(64, 6, 3, beside, w)])
shrub = string(31); DIRT, SAND = GROUND['dirt'], GROUND['sand']
wild('wild_cabbages', 30, string(28), shrub, SAND); wild('wild_beetroots', 30, string(30), shrub, SAND)
wild('wild_carrots', 120, propagule(False, 1, 2), state('short_grass'), DIRT, state('coarse_dirt'))
wild('wild_onions', 120, propagule(False, 1, 1), state('allium'), DIRT)
wild('wild_potatoes', 100, propagule(False, 1, 3), state('fern'), DIRT)
wild('wild_tomatoes', 100, string(29), state('dead_bush'), [DIRT, SAND])
for i, c in enumerate(('brown', 'red')):
    m = f'{c}_mushroom'
    wild(m+'_colony', 15, {'type': 'minecraft:weighted', 'entries': [{'data': string(32+4*i+a), 'weight': 1} for a in range(4)]}, state(m), 'minecraft:mycelium')
# WildRiceFeature: 96 tries within 7 of the water's floor, where the water is one deep.
half = lambda provider, up: {'feature': {'type': 'minecraft:block_column', 'direction': 'up', 'allowed_placement': {'type': 'minecraft:true'}, 'prioritize_tip': False, 'layers': [{'height': 1, 'provider': provider}]}, 'placement': [{'type': 'minecraft:offset', 'x': 0, 'y': up, 'z': 0}]}
patch('patch_wild_rice', 20, [{'feature': {'type': 'minecraft:overlay', 'features': [half(propagule(True, 1, 0), 0), half(propagule(False, 1, 0), 1)]}, 'placement': [{'type': 'minecraft:count', 'count': 96}, offset(7, 3),
    pred({'type': 'minecraft:matching_blocks', 'blocks': 'minecraft:water'}, {'type': 'minecraft:matching_blocks', 'blocks': 'minecraft:air', 'offset': [0, 1, 0]}, on([DIRT, SAND]))]}], 'OCEAN_FLOOR')
for p in sorted((GEN/'data/farmersdelight/neoforge/biome_modifier').glob('*.json')): put(W/'neoforge/biome_modifier'/p.name, json.loads(p.read_text()))
# NeoForge 21.1's own biome tags that the modifiers name.
M = lambda *a: {'values': ['minecraft:'+x for x in a]}
C = {'is_mushroom': M('mushroom_fields'), 'is_cave': M('lush_caves', 'dripstone_caves', 'deep_dark'), 'is_underground': {'values': ['#c:is_cave']}, 'is_beach': {'values': ['#minecraft:is_beach']},
     'is_wet': {'values': ['#c:is_wet/overworld']}, 'is_wet/overworld': M('swamp', 'mangrove_swamp', 'jungle', 'bamboo_jungle', 'sparse_jungle', 'beach', 'lush_caves', 'dripstone_caves'),
     'is_dry/overworld': M('desert', 'badlands', 'wooded_badlands', 'eroded_badlands', 'savanna', 'savanna_plateau', 'windswept_savanna'), 'is_cold': {'values': ['#c:is_cold/overworld']},
     'is_cold/overworld': M('taiga', 'old_growth_pine_taiga', 'old_growth_spruce_taiga', 'windswept_hills', 'windswept_gravelly_hills', 'windswept_forest', 'snowy_plains', 'ice_spikes', 'grove', 'snowy_slopes', 'jagged_peaks', 'frozen_peaks', 'stony_shore', 'snowy_beach', 'snowy_taiga', 'frozen_river', 'cold_ocean', 'frozen_ocean', 'deep_cold_ocean', 'deep_frozen_ocean')}
for t, v in C.items(): put(DP/f'data/c/tags/worldgen/biome/{t}.json', v)
put(DP/'pack.mcmeta', {'pack': {'min_format': 121, 'max_format': 121, 'description': "Farmer's Delight's wild crops and rice (vectorwing, MIT)"}})
shutil.copy(UP/'LICENSE', DP/'LICENSE-farmersdelight.txt')
print(sum(1 for _ in DP.rglob('*') if _.is_file()), 'data pack files')

# Advancements: an item of the mod is a vanilla one with its id in custom_data; what no vanilla trigger sees the server grants itself.
PLANTED = {'cabbages': 'cabbage_seeds', 'onions': 'onion', 'budding_tomatoes': 'tomato_seeds', 'rice': 'rice'}
OWN = {'eat_nourishing_food', 'harvest_ropelogged_tomato', 'hit_raider_with_rotten_tomato', 'use_cutting_board', 'use_skillet'}  # game/anarchy/cooking.rs, `cooking_advance`
def item_pred(i): return {'items': ITEMS[i]['base'], 'components': {'minecraft:custom_data': {'farmersdelight:id': i}}} if i in ITEMS else {'items': i}
def text(k): return {'translate': k, 'fallback': lang[k]}
n_adv = 0
for p in sorted((GEN/'data/farmersdelight/advancement/main').glob('*.json')):
    d = json.loads(p.read_text()); d.pop('neoforge:conditions', None); disp = d['display']; crit = {}; gone = []
    for name, c in d['criteria'].items():
        con = c.get('conditions', {}); t = c['trigger']
        if p.stem in OWN: c = {'trigger': 'minecraft:impossible'}
        elif t == 'minecraft:inventory_changed' and 'items' in con: assert len(con['items']) == 1; c = {'trigger': t, 'conditions': {'items': [item_pred(con['items'][0]['items'])]}}
        elif t == 'minecraft:consume_item':
            if con['item']['items'].startswith(FD) and con['item']['items'] not in ITEMS: gone.append(name); continue
            c = {'trigger': t, 'conditions': {'item': item_pred(con['item']['items'])}}
        elif t == 'minecraft:placed_block':
            b = con['location'][0]['block']
            if b.startswith(FD):
                i = FD+PLANTED.get(b[len(FD):], b[len(FD):]); assert i in ITEMS, b
                c = {'trigger': t, 'conditions': {'location': [{'condition': 'minecraft:match_tool', 'predicate': item_pred(i)}]}}
        else: assert t == 'minecraft:inventory_changed', (p, t)
        crit[name] = c
    if gone: print('advancement', p.stem, 'without', gone)
    d['criteria'] = crit; d['requirements'] = [q for q in ([x for x in req if x not in gone] for req in d.get('requirements', [[k] for k in crit])) if q]
    icon = disp['icon']['id']; disp['icon'] = {'id': ITEMS[icon]['base'], 'components': {'minecraft:custom_data': {'farmersdelight:id': icon}, 'minecraft:custom_model_data': {'strings': [icon]}}} if icon in ITEMS else {'id': icon}
    for k in ('title', 'description'): disp[k] = text(disp[k]['translate'])
    if 'background' in disp: disp['background'] = 'minecraft:block/bricks'
    put(W/'advancement/main'/p.name, d); n_adv += 1
print(n_adv, 'advancements')

# Recipe discovery: the advancements that put a recipe in the book, for those the server has.
n_rec = 0
for p in sorted((GEN/'data/farmersdelight/advancement/recipes').rglob('*.json')):
    d = json.loads(p.read_text()); rec = [r for r in d.get('rewards', {}).get('recipes', []) if r in table]
    if not rec: continue
    d.pop('neoforge:conditions', None); crit = {}
    for name, c in d['criteria'].items():
        if c['trigger'] == 'minecraft:recipe_unlocked': crit[name] = c; continue
        assert c['trigger'] == 'minecraft:inventory_changed', p
        def options(want):
            """one predicate for the vanilla items of a choice, one for each of the mod's"""
            ids = [x for w in (want if isinstance(want, list) else [want]) for x in (tag(w[1:]) if w.startswith('#') else [w]) if known(x)]; plain = [x for x in ids if x not in ITEMS]
            return ([{'items': plain}] if plain else [])+[item_pred(x) for x in ids if x in ITEMS]
        for i, held in enumerate(itertools.product(*(options(q['items']) for q in c['conditions']['items']))):
            crit[name+(f'_{i}' if i else '')] = {'trigger': c['trigger'], 'conditions': {'items': list(held)}}
    d['criteria'] = crit; d['requirements'] = [list(crit)]; d['rewards'] = {'recipes': rec}
    put(W/'advancement/recipes'/p.name, d); n_rec += 1
print(n_rec, 'recipes to discover of', len(table), '; without one:', sorted(set(table)-{r for q in (W/'advancement/recipes').glob('*.json') for r in json.loads(q.read_text())['rewards']['recipes']}))
for q in (DP, RP): shutil.copy(Path(__file__).parent.parent/'CREDITS.md', q/'CREDITS-farmersdelight.md') if (Path(__file__).parent.parent/'CREDITS.md').exists() else None
