import json,sys,hashlib,urllib.request,os,zipfile
idx,out=sys.argv[1:3]; ids=sys.argv[3:]
d=json.load(open(idx)); P={p['id']:p for p in d['projects']}; lock=[]
for i in ids:
    p=P[i]; v=max(p['versions'],key=lambda v:v['published']); f=v['file']; dst=os.path.join(out,f['name'])
    assert f['url'].startswith('https://github.com/')
    b=urllib.request.urlopen(f['url'],timeout=60).read()
    h=hashlib.sha256(b).hexdigest(); assert h==f['sha256'] and len(b)==f['size'],i
    open(dst,'wb').write(b)
    z=zipfile.ZipFile(dst); names=z.namelist()
    man=[n for n in names if n.endswith(('horizon-mod.toml','horizon-shaders.toml'))]
    print('OK',i,v['version'],f['name'],len(b), 'native' if any('[native]' in z.read(m).decode() for m in man) else 'sandboxed', man)
    lock.append(dict(id=i,name=p['name'],kind=p['kind'],version=v['version'],license=p['license'],source=p['source'],file=f['name'],url=f['url'],sha256=h,game=v['game']))
json.dump(lock,open(os.path.join(os.path.dirname(out),'lock.json'),'w'),indent=1)
