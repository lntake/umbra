"""Migrate a logged-out Phase 1 profile, keeping its installed desktop entry."""
import os,sys,runpy,fcntl,tempfile,json,hashlib,shutil,tomllib,subprocess as sp,re
from pathlib import Path
R=Path(__file__).resolve().parent
H=Path.home()
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def put(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:f.write(data)
    os.replace(f.name,path)
def shortcut(raw,worker):
    target='spawn /usr/bin/python -IB '+str(worker)+' settings # Orbit settings'
    keys=tomllib.loads(raw)['keybinds']
    chord='Mod+Ctrl+W'
    found=[k for k in keys if sorted(k.lower().replace('super','mod').split('+'))==['ctrl','mod','w']]
    if found:
        need(len(found)==1,'Duplicate settings shortcut')
        old=keys[found[0]]
        need(isinstance(old,dict) and old.get('action')=='spawn /usr/bin/python -IB '+str(worker)+' menu # Orbit menu','Custom shortcut preserved')
        text=raw.replace(old['action'],target)
        old['action']=target
    else:
        keys[chord]=dict(action=target,repeat=False)
        text=raw+'\n"Mod+Ctrl+W" = { action = '+json.dumps(target)+', repeat = false }\n'
    need(tomllib.loads(text)=={'keybinds':keys},'Unexpected binding change')
    return text.encode()

def update(p,settings):
    m=p/'manifest.json'
    rec=json.loads(m.read_text())
    need(rec['slot']+'-session'==p.name,'Unrecognized session')
    c=p/'config/umbriel';n=p/'config/noctalia';d=p/'orbit'
    w=d/'session_orbit.py';b=c/'bindings.toml';browser=p/'browser-accent/sync.py'
    checkfiles=[w,b,m]+([browser] if browser.exists() else [])
    for f in checkfiles:
        need(f.is_file() and f.resolve()==f,'Check '+str(f))
        if f!=m:need(sha(f.read_bytes())==rec['files'][str(f.relative_to(p))],'Edited file preserved: '+str(f))
    need(not (browser.parent/'restore.json').exists(),'Browser restoration still pending. Leave the session normally first.')
    patch={b:shortcut(b.read_text(),w),w:(R/'orbit/session_orbit.py').read_bytes()}
    if browser.exists():
        api=runpy.run_path(str(R/'session_browser.py'))
        need(api['available'](),'Could not confirm the existing browser helper and refresh hook')
        patch[browser]=(R/'session_browser.py').read_bytes()
    target=n/'zzzz-umbra-tray.toml'
    need(not os.path.lexists(target),'Update already applied or tray fragment present')
    plugin=p/'data/noctalia/plugins/umbriel-settings'
    created=[d/'native']
    if settings:created.extend([plugin,p/'settings-data'])
    for f in created+[target]:
        need(not os.path.lexists(f) and f.resolve()==f,'Reserved path already in use: '+str(f))
    env=dict(os.environ,**{'NOCTALIA_'+k.upper()+'_HOME':str(p/k) for k in ('config','data','state')})
    a=runpy.run_path(str(R/'session_appearance.py'))
    before=a['export'](env)
    end=before['bar']['default']['end'][:]
    enabled=before.get('plugins',{}).get('enabled',[])[:]
    changes={'widget.tray.drawer':True,'widget.tray.detached_panel':True,'widget.tray.drawer_background_opacity':0.75,'widget.tray.peek':False,'widget.tray.pinned':[]}
    need('tray' in end,'Check custom tray widget location')
    backup=Path(tempfile.mkdtemp(dir=p.parent,prefix='umbra-before-native-'))
    print('Private backup:',backup)
    for f in checkfiles:shutil.copyfile(f,backup/f.name)
    try:
        worker=runpy.run_path(str(R/'orbit/session_orbit.py'))
        need(worker['prepare_native'](d,H),'Install the original Orbit settings files before updating')
        if settings:
            src=H/'.local/state/noctalia/plugins/materialized/community/umbriel-settings'
            meta=src/'plugin.toml'
            need(meta.resolve()==meta and meta.is_file() and sha(meta.read_bytes())=='d338f21e7ee87f6d47318afe8402b06c871781f24ef1a77d7e6be3a23c710dd2','Unknown Settings plugin revision')
            need(all(not f.is_symlink() and (f.is_file() or f.is_dir()) for f in src.rglob('*')),'Unexpected plugin file')
            ident='0rz0rz0rz/umbriel-settings'
            need(ident not in enabled and 'umbra_settings' not in end,'Settings already present')
            shutil.copytree(src,plugin)
            a['isolate_settings'](plugin,p)
            enabled.append(ident)
            end.insert(end.index('control-center') if 'control-center' in end else len(end),'umbra_settings')
            changes.update({'plugins.enabled':enabled,'widget.umbra_settings.type':ident+':settings','bar.default.end':end})
        for directory in created:
            for new_file in directory.rglob('*'):
                if new_file.is_file():
                    rec['files'][str(new_file.relative_to(p))]=sha(new_file.read_bytes())
        patch[target]=a['render'](changes).encode()
        for f,data in patch.items():
            put(f,data)
            rec['files'][str(f.relative_to(p))]=sha(data)
        sp.run(['umbriel','config','validate','-c',c/'config.toml'],check=True,timeout=20)
        sp.run(['noctalia','config','validate',n],env=env,check=True,timeout=30)
        after=a['export'](env)
        for k,v in changes.items():need(a['get'](after,k)==v,'Higher priority setting: '+k)
        put(m,json.dumps(rec).encode())
    except BaseException:
        for f in checkfiles:put(f,(backup/f.name).read_bytes())
        target.unlink(missing_ok=True)
        for f in created:
            if f.is_dir():shutil.rmtree(f)
        raise
    print('PASS native configuration validation. Select the same desktop at login.')
def main():
    os.umask(0o077)
    need(len(sys.argv)==2 and re.fullmatch('umbra-[0-9]+',sys.argv[1]) and os.getuid()!=0,'Specify your numbered session ID')
    p=H/'.local/share'/(sys.argv[1]+'-session')
    need(p.resolve()==p and p.stat().st_uid==os.getuid(),'Check profile owner')
    rt=Path('/run/user')/str(os.getuid())
    guard=os.open(rt,os.O_DIRECTORY)
    fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
    lock=os.open(rt/'umbra-session.lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    need(not os.path.lexists(rt/'systemd/user/umbriel.service.d/98-umbra-session.conf'),'Log out of Umbra first')
    ans=input('Add the existing community Umbriel Settings 0.2.1 widget? Runs third-party code as your user. [y/N] ').strip().lower()
    need(ans in ('','no','n','yes','y'),'Expected yes or no')
    update(p,ans in ('y','yes'))
if __name__=='__main__':
    try:main()
    except Exception as e:sys.exit('STOP: '+str(e))
