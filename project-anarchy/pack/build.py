"""Builds Project-Anarchy.mrpack, a Horizon shared instance (launcher/src/import.rs): deterministic, from dl/ + lock.json."""
import hashlib,json,os,zipfile,io,struct,sys,re
B=os.path.dirname(os.path.abspath(__file__)); ACH=os.path.join(B,'panorama'); VERSION=sys.argv[1]; OUT=sys.argv[2]
SERVER=('Project Anarchy','woody-ebay.tun.ply.gg')
lock=json.load(open(B+'/lock.json'))
def put(z,name,data,store=False):
    i=zipfile.ZipInfo(name,(1980,1,1,0,0,0)); i.external_attr=0o644<<16
    i.compress_type=zipfile.ZIP_STORED if store else zipfile.ZIP_DEFLATED; z.writestr(i,data)
def nstr(s): s=s.encode(); return struct.pack('>H',len(s))+s
servers=b'\x0a\0\0\x09'+nstr('servers')+b'\x0a'+struct.pack('>i',1)+b'\x08'+nstr('name')+nstr(SERVER[0])+b'\x08'+nstr('ip')+nstr(SERVER[1])+b'\0\0'
rp=io.BytesIO()
with zipfile.ZipFile(rp,'w') as z:
    put(z,'pack.mcmeta',json.dumps({"pack":{"description":"Project Anarchy: title screen, fuller grass and leaves, cooking","pack_format":97,"min_format":[97,0],"max_format":[9999,0]}},indent=1))
    for n in range(6):
        p=f'assets/minecraft/textures/gui/title/background/panorama_{n}.png'; put(z,p,open(os.path.join(ACH,os.path.basename(p)),'rb').read(),True)
    put(z,'assets/minecraft/texts/splashes.txt','No rules. No resets.\nOres grow back\nLost souls welcome\nDon\'t look behind you\nBring a totem\nTrust nobody\nKeep digging\nAlso try the surface\n')
    # The updater can't switch a new resource pack on, so everything goes in the one players already have on.
    for part in ('foliage','farmersdelight','fruittrees','climate'):
        with zipfile.ZipFile(f'{B}/parts/{part}.zip') as p:
            for n in sorted(p.namelist()):
                if n=='pack.mcmeta' or n.endswith('/'): continue
                k=f'LICENSE-{part}' if n=='LICENSE' else n; assert k not in z.namelist(),k
                put(z,k,p.read(n),n.endswith(('.png','.ogg')))
def modid(f):
    t=zipfile.ZipFile(f'{B}/dl/{f}').read('horizon-mod.toml').decode(); return re.search(r'(?m)^id = "([a-z0-9_]+)"',t).group(1)
# Packs whose author lets mod packs include them but not re-host them: they come from the author's page on Modrinth,
# never from our files ("link" lines in pack.txt).
links=[l for l in lock if l['kind']=='resourcepack']; assert all(l['url'].startswith('https://cdn.modrinth.com/data/') for l in links)
for l in links:
    d=open(f'{B}/dl/{l["file"]}','rb').read(); assert (hashlib.sha1(d).hexdigest(),hashlib.sha512(d).hexdigest(),len(d))==(l['sha1'],l['sha512'],l['size']),l['id']
mods=[l for l in lock if l['kind']=='mod']; shaders=[l for l in lock if l['kind']=='shader']; shader=next(l for l in shaders if l.get('default'))
options='version:5141\nresourcePacks:'+json.dumps(['vanilla','file/ProjectAnarchy.zip']+['file/'+l['file'] for l in links],separators=(',',':'))+'\nrenderDistance:10\nsimulationDistance:6\nenableVsync:true\nmaxFps:260\nbiomeBlendRadius:1\nskipMultiplayerWarning:true\nonboardAccessibility:false\ntutorialStep:"none"\n'
graphics=f'pickedShaderPack:{shader["file"]}\n'
credits='# Project Anarchy pack: credits\n\nThe mods are unmodified, from Horizon\'s registry, each under its own licence. What we changed is listed below them.\n\n| Mod | Version | Licence | Source |\n|---|---|---|---|\n'+''.join(f'| {l["name"]} | {l["version"]} | {l["license"]} | {l["source"]} |\n' for l in lock)+open(f'{B}/parts/CREDITS.md').read()
open(os.path.join(os.path.dirname(OUT),'CREDITS.md'),'w').write(credits)
with zipfile.ZipFile(OUT,'w') as z:
    put(z,'modrinth.index.json',json.dumps({"formatVersion":1,"game":"minecraft","versionId":VERSION,"name":"Project Anarchy","summary":"Horizon, set up for the Project Anarchy server","files":[{"path":"resourcepacks/"+l["file"],"hashes":{"sha1":l["sha1"],"sha512":l["sha512"]},"env":{"client":"required","server":"unsupported"},"downloads":[l["url"]],"fileSize":l["size"]} for l in links],"dependencies":{"minecraft":"26.4.1"}},indent=1))
    o='overrides/'; put(z,o+'options.txt',options); put(z,o+'horizon-graphics.txt',graphics); put(z,o+'servers.dat',servers); put(z,o+'LICENSE-GPL-3.0.txt',open(f'{B}/parts/LICENSE-GPL-3.0.txt').read())
    put(z,o+'horizon-mods.txt',''.join(f'mod.{modid(l["file"])}:true\n' for l in mods))
    put(z,o+'resourcepacks/ProjectAnarchy.zip',rp.getvalue(),True); [put(z,o+'shaderpacks/'+l['file'],open(f'{B}/dl/{l["file"]}','rb').read(),True) for l in shaders]
    for l in mods: put(z,f'{o}horizon-mods/{modid(l["file"])}.hmod',open(f'{B}/dl/{l["file"]}','rb').read(),True)
print(OUT,os.path.getsize(OUT)//1024,'KB',[modid(l['file']) for l in mods])
