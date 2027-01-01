"""Writes pack.txt, the list players' updaters follow, from a built pack, and the files it names to OUT.

Resource packs in lock.json become "link" lines: players get them from Modrinth, and they are not in OUT.

    python3 manifest.py VERSION Project-Anarchy.mrpack OUT

Upload OUT/* to the project-anarchy-files release BEFORE pushing pack.txt: a player's update starts with it."""
import hashlib, json, os, re, sys, zipfile
version, pack, out = sys.argv[1:4]
paths = re.compile(r'(horizon-mods/[a-z0-9_]+\.hmod|resourcepacks/[\w-]+(\.[\w-]+)*\.zip|shaderpacks/[\w-]+(\.[\w-]+)*\.hshader)', re.A)
assert re.fullmatch(r'\d+\.\d+\.\d+', version)
os.makedirs(out, exist_ok=True)
lines = []
with zipfile.ZipFile(pack) as z:
    for name in sorted(z.namelist()):
        path = name.removeprefix('overrides/')
        if not paths.fullmatch(path): continue
        data = z.read(name); sha = hashlib.sha256(data).hexdigest()
        lines.append(f'file {sha} {path}\n')
        with open(os.path.join(out, f'{sha}-{os.path.basename(path)}'), 'wb') as f: f.write(data)
assert lines
link = re.compile(r'resourcepacks/[\w-]+(\.[\w-]+)*\.zip https://cdn\.modrinth\.com/data/[A-Za-z0-9]+/versions/[A-Za-z0-9]+/[A-Za-z0-9._%+-]+', re.A)
for l in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lock.json'))):
    if l['kind'] != 'resourcepack': continue
    entry = f"resourcepacks/{l['file']} {l['url']}"; assert link.fullmatch(entry), entry
    lines.append(f"link {l['sha256']} {entry}\n")
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pack.txt'), 'w', newline='\n') as f:
    f.write(f'project-anarchy-pack 1\nversion {version}\n' + ''.join(lines) + 'end\n')
print(version, len(lines), 'files')
