"""Additional session trial. Run as user with python -IB."""
import hashlib,json,os,re,shutil,socket,subprocess as sp,sys,tempfile,tomllib
from pathlib import Path
H=Path.home()
R=Path(__file__).resolve().parent
U=Path(os.environ.get('XDG_CONFIG_HOME') or H/'.config')/'umbriel'
REV='4089783a13cecc34d8b62f55747a00d8d26ed2fc'
def ensure(c,s):
    if not c:raise RuntimeError(s)
def source(p):
    return sp.check_output(['git','--no-replace-objects','-C',R,'show',REV+':'+p],timeout=10)
def digest(b):return hashlib.sha256(b).hexdigest()
def norm(k):return tuple(sorted({'super':'mod','control':'ctrl','return':'enter'}.get(i,i) for i in k.lower().split('+')))
def action(v):return v.get('action','') if isinstance(v,dict) else v
def enc(v):
    if isinstance(v,dict):return '{ '+', '.join(json.dumps(k)+' = '+enc(x) for k,x in v.items())+' }'
    return json.dumps(v,ensure_ascii=False)
def build(d):
    src=source('guided.py')
    ensure(digest(src)=='128bff80a6968eddbb0653eee8dd363d89d7d1cf05dd262a3f8c1332ab0b6554','Unrecognized checkpoint')
    g={'__name__':'guided'}
    exec(compile(src,'guided.py','exec'),g)
    cu=d/'config/umbriel';cn=d/'config/noctalia'
    for f in (cu,cn,d/'state/noctalia'):f.mkdir(parents=True)
    if not present(U/'config.toml'):
        ensure(shutil.which('kitty') and shutil.which('luciole'),'Standard session needs Kitty and Luciole. No packages changed.')
        text=source('umbriel/portable/config.toml').decode()
        text=text.replace('autostart = ["noctalia"]','autostart = ['+enc('env NOCTALIA_CONFIG_HOME="'+str(d/'config')+'" NOCTALIA_STATE_HOME="'+str(d/'state')+'" /usr/bin/noctalia')+']')
        ensure('NOCTALIA_STATE_HOME' in text,'Check portable autostart')
        (cu/'config.toml').write_text(text)
        (cu/'bindings').mkdir()
        (cu/'bindings/standard.toml').write_bytes(source('umbriel/portable/bindings/standard.toml'))
    else:
        copy_workstation(cu,d)
    make_shell(cn,cu,d,g)

def copy_workstation(cu,d):
    raw={n:(U/n).read_bytes() for n in ('config.toml','bindings.toml','outputs.toml')}
    cfg,bind,outputs=[tomllib.loads(b.decode()) for b in raw.values()]
    inc=cfg['include']
    ensure(set(inc['files'])=={'outputs.toml','bindings.toml'} and set(inc.get('optional',{}).get('files',[]))<={'noctalia.toml','noctalia-shaders.toml'},'Extra Umbriel includes require review')
    ensure(set(bind)=={'keybinds'} and not set(outputs)-{'general','output'},'Extra bindings or output sections require review')
    ensure(not set(outputs.get('general',{}))-{'xwayland_primary_output'},'Extra output startup settings')
    text=raw['config.toml'].decode()
    if 'keybinds' in cfg:
        ensure(not any(re.search(r'(?i)orbit|portal[.]py|\bfav\b',action(v)) for v in cfg['keybinds'].values()),'Orbit actions in main config need isolation')
    ensure(not any(k.startswith(('XDG_','NOCTALIA_')) for k in cfg.get('environment',{})),'Review session environment')
    def replace(name,value):
        nonlocal text
        text,n=re.subn(r'(?m)^([ \t]*'+re.escape(name)+r'[ \t]*=[ \t]*)[^\n]*$',lambda m:m[1]+enc(value),text)
        ensure(n==1,'Inspect '+name+' before generating profile')
    # No global XDG overrides. Only the Noctalia child gets the profile roots.
    start='env NOCTALIA_CONFIG_HOME="'+str(d/'config')+'" NOCTALIA_STATE_HOME="'+str(d/'state')+'" /usr/bin/noctalia'
    replace('autostart',[start])
    cfg['general']['autostart']=[start]
    for k,v in [('border_width',1),('corner_radius',10)]:
        if k in cfg.get('appearance',{}):
            replace(k,v);cfg['appearance'][k]=v
    for table,k,v in [('focus','follows_mouse','sloppy'),('cursor','follows_focus',True)]:
        sec=cfg.setdefault('input',{})
        if table not in sec:
            text+='\n[input.'+table+']\n'+k+' = '+enc(v)+'\n'
            sec[table]={k:v}
        elif sec[table].get(k)!=v:
            replace(k,v);sec[table][k]=v
    ensure(tomllib.loads(text)==cfg,'Unexpected compositor change')
    ensure(not re.search(r'(?i)umbra-orbit|orbit-wallpaper|/portal\.py|systemctl --user|\.config/umbriel/',text),'Review shared compositor references')
    (cu/'config.toml').write_text(text)
    (cu/'outputs.toml').write_bytes(raw['outputs.toml'])
    (cu/'personal.py').write_bytes(source('umbriel/personal.py'))
    keys={norm(k):v for k,v in cfg.get('keybinds',{}).items()}
    kept={};deferred=[];added=[];conflicts=[]
    for k,v in bind['keybinds'].items():
        a=action(v)
        if re.search(r'(?i)orbit|portal\.py|\bfav\b',a):
            deferred.append(k);continue
        if 'personal.py' in a:
            task=next((x for x in ('ocr','obsidian') if re.search(r'\b'+x+r'\b',a)),None)
            ensure(task,'Unknown personal action')
            a='spawn /usr/bin/python -IB "'+str(cu/'personal.py')+'" '+task
            v=dict(v,action=a) if isinstance(v,dict) else a
        ensure(norm(k) not in keys,'Duplicate shortcut '+k)
        keys[norm(k)]=v;kept[k]=v
    for profile in ('personal','standard'):
        prefs=tomllib.loads(source('umbriel/portable/bindings/'+profile+'.toml').decode())['keybinds']
        for k,v in prefs.items():
            a=action(v)
            if norm(k) in keys:
                if profile=='personal' and action(keys[norm(k)])!=a:conflicts.append(k)
                continue
            if a in {'column-focus-tab-previous','column-focus-tab-next','zoom-in','zoom-out','zoom-reset','window-cycle-primary-extent','window-cycle-primary-extent-back'} or (profile=='personal' and a.startswith(('spawn noctalia msg screenshot-','spawn noctalia msg color-pick'))):
                kept[k]=v;keys[norm(k)]=v;added.append(k)
    (cu/'bindings.toml').write_text('[keybinds]\n'+''.join(enc(k)+' = '+enc(v)+'\n' for k,v in kept.items()))
    print('Keep local actions:',conflicts,'Added:',added,'Orbit shortcuts held:',deferred)
    print('Outputs copied:',len(outputs.get('output',{})),'Total bindings:',len(keys))
    ensure(all((U/n).read_bytes()==v for n,v in raw.items()),'Host inputs changed during staging')

def make_shell(cn,cu,d,g):
    # Keep optional plugins inert until their read/write paths are established.
    preview=g['bar'](list(g['WIDGETS'])).split('[plugin_settings.')[0]
    (d/'approved-bar.candidate').write_text(preview)
    shell=g['bar']([])+'''
[lockscreen]
wallpaper = ""
blurred_desktop = false
[wallpaper]
enabled = true
[wallpaper.default]
path = "color:#241738"
[theme]
mode = "dark"
source = "wallpaper"
wallpaper_scheme = "m3-content"
[theme.templates]
builtin_ids = []
community_ids = []
enable_community_templates = false
[plugins]
enabled = []
'''
    (cn/'config.toml').write_text(shell)
    for p in [*cu.glob('*.toml'),cn/'config.toml',d/'approved-bar.candidate']:tomllib.loads(p.read_text())
    sp.run(['umbriel','config','validate','-c',cu/'config.toml'],check=True,timeout=15,stdout=sp.DEVNULL)
    print('PASS staged Umbriel native validation, TOML and input equality')
def inventory(d):
    files={}
    for p in d.rglob('*'):
        ensure(not p.is_symlink(),'Unexpected link')
        if p.is_file() and p!=d/'manifest.json':files[str(p.relative_to(d))]=digest(p.read_bytes())
    return files
LAUNCH=(R/'session-launch.sh').read_text()
ENTRY=(R/'umbra.desktop').read_text()
import fcntl
P=H/'.local/share/umbra-session'
L=Path('/usr/local/bin/umbra-session')
D=Path('/usr/share/wayland-sessions/umbra.desktop')
rt=Path('/run/user')/str(os.getuid())
drop=rt/'systemd/user/umbriel.service.d/98-umbra-session.conf'
lock=rt/'umbra-session.lock'
def artifacts():
    return {L:LAUNCH.replace('@HOME@',str(H)).replace('@UID@',str(os.getuid())).encode(),D:ENTRY.encode()}
def ctl(*a):
    return sp.check_output(['systemctl','--user',*a],text=True,timeout=12).strip()
def present(p):return os.path.lexists(p)
def own(p,b):
    return not p.is_symlink() and p.is_file() and p.stat().st_uid==0 and p.read_bytes()==b
def sudo(*args):
    sp.run(['/usr/bin/sudo','--',*args],check=True)
def register(p,b):
    ensure(not present(p),'Collision '+str(p))
    with tempfile.NamedTemporaryFile() as f:
        f.write(b);f.flush()
        t=sp.check_output(['/usr/bin/sudo','--','/usr/bin/mktemp',str(p.parent/'.umbra-XXXXXXXX')],text=True).strip()
        ensure(Path(t).parent==p.parent and Path(t).name.startswith('.umbra-'),'Bad temp file')
        try:
            sudo('/usr/bin/install','-o','root','-g','root','-m','0755' if p==L else '0644',f.name,t)
            sudo('/usr/bin/ln','-T',t,p)
        finally:sudo('/usr/bin/rm','--',t)
    ensure(own(p,b),'Installation integrity failed '+str(p))
def check():
    ensure(Path('/usr/share/wayland-sessions/umbriel.desktop').is_file(),'Packaged Umbriel session required. No packages changed.')
    ensure(digest(Path('/usr/bin/start-umbriel').read_bytes()).startswith('0283fe389e0c7f97'),'Recheck updated start-umbriel')
    ensure(not present(drop),'Runtime selector present')
    ensure(not present(lock),'Existing runtime lock preserved. Reboot before reinstalling.')
    ensure('argv[]=/usr/bin/umbriel ;' in ctl('show','umbriel.service','-p','ExecStart','--value'),'Nonstandard compositor ExecStart')
    ensure(not ctl('show','umbriel.service','-p','DropInPaths','--value'),'Existing service drop-ins need review')
    sp.run(['/usr/bin/python','-IS',R/'session_graph.py'],check=True)
    for f in ('/usr/bin/flock','/usr/bin/noctalia','/usr/bin/umbriel','/usr/bin/bash','/usr/bin/python'):
        ensure(os.access(f,os.X_OK),'Missing '+f)
    for p in artifacts():
        ensure(not present(p),'Existing file preserved: '+str(p))
        ensure(p.parent.resolve()==p.parent and p.parent.stat().st_uid==0 and not p.parent.stat().st_mode&0o022,'Review directory '+str(p.parent))
    sp.run(['/usr/bin/bash','-n'],input=artifacts()[L],check=True)
def install():
    check()
    ensure(not present(P),'Existing Umbra profile preserved')
    P.mkdir(mode=0o700,parents=True)
    created=[]
    try:
        build(P)
        (P/'session_graph.py').write_bytes((R/'session_graph.py').read_bytes())
        (P/'manifest.json').write_text(json.dumps(dict(rev=REV,files=inventory(P))))
        print('Registering only',L,'and',D,flush=True)
        for p,b in artifacts().items():
            register(p,b);created.append(p)
    except BaseException:
        for p in reversed(created):
            if own(p,artifacts()[p]):sudo('/usr/bin/rm','--',p)
        if not present(L) and not present(D):
            if (P/'manifest.json').is_file():clean()
            else:shutil.rmtree(P)
        raise
    print('PASS Umbra registered. Existing desktop and login manager not restarted.')
def clean():
    ensure(P.is_dir() and not P.is_symlink(),'Unexpected profile')
    f=P/'manifest.json'
    ensure(f.is_file() and not f.is_symlink(),'Unknown profile')
    m=json.loads(f.read_text())
    ensure(m['rev']==REV and 'config/umbriel/config.toml' in m['files'],'Foreign profile')
    try:same=inventory(P)==m['files']
    except RuntimeError:same=False
    if not same and sys.argv[1:] == ['purge']:
        ensure(not any(p.is_mount() or p.is_symlink() for p in P.rglob('*')),'Unexpected mount or link. Profile preserved.')
        shutil.rmtree(P)
        print('Purged private session files.')
    elif not same:
        d=Path(tempfile.mkdtemp(prefix='umbra-saved-',dir=P.parent))
        P.rename(d/'profile')
        print('Changed profile or session data saved privately at',d/'profile')
    else:
        for n in m['files']:(P/n).unlink()
        f.unlink()
        for p in sorted(P.rglob('*'),key=lambda x:len(x.parts),reverse=True):p.rmdir()
        P.rmdir()
def uninstall():
    marker=P/'manifest.json'
    ensure(P.is_dir() and not P.is_symlink() and marker.is_file() and not marker.is_symlink(),'No owned session manifest. Nothing removed.')
    rec=json.loads(marker.read_text())
    ensure(rec['rev']==REV and 'config/umbriel/config.toml' in rec['files'],'Foreign session preserved')
    if sys.argv[1:] == ['purge']:
        print('This deletes the private Umbra session profile including changed settings:',P)
        ensure(input('Type PURGE to continue: ')=='PURGE','Cancelled')

    if present(lock):
        with lock.open('r') as f:
            try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise RuntimeError('Log out of Umbra first')
    ensure(str(P) not in ctl('show','umbriel.service','-p','ExecStart','--value') or ctl('show','umbriel.service','-p','ActiveState','--value') in ('inactive','failed'),'Umbra active. Log out first')
    ensure(not present(drop),'Runtime selector still present. Reboot into Plasma before removing.')
    for p,b in artifacts().items():
        if present(p):ensure(own(p,b),'Changed system file preserved: '+str(p))
    for p in (D,L):
        if present(p):sudo('/usr/bin/rm','--',p)
    if present(P):clean()
    if lock.is_file() and not lock.is_symlink() and lock.stat().st_size==0:lock.unlink()
    print('Umbra registration removed. Existing sessions unchanged.')
def status():
    for p,b in artifacts().items():print(p,'matches' if own(p,b) else 'different' if present(p) else 'absent')
    print('Profile:',P.is_dir(),'Runtime selection:',present(drop))
    pid=ctl('show','umbriel.service','-p','MainPID','--value')
    if pid.isdigit() and int(pid)>0:
        args=(Path('/proc')/pid/'cmdline').read_bytes().split(b'\0')
        print('Umbra compositor profile active:',os.fsencode(P/'config/umbriel/config.toml') in args)
    for p in Path('/proc').glob('[0-9]*'):
        try:
            if p.stat().st_uid==os.getuid() and (p/'comm').read_text().strip()=='noctalia':
                env=(p/'environ').read_bytes().split(b'\0')
                print('Noctalia private roots:',all(os.fsencode('NOCTALIA_'+k.upper()+'_HOME='+str(P/k)) in env for k in ('config','state')))
        except OSError:pass
    for name in ('umbra-orbit.service','orbit-wallpaper-engine.service'):
        print(name,ctl('show',name,'-p','SubState','--value'))
def main():
    ensure(os.getuid()!=0,'Run as your desktop user')
    ensure(re.fullmatch('/home/[a-zA-Z0-9_-]+',str(H)) and P.resolve()==P and H.stat().st_uid==os.getuid(),'Review home path')
    ensure(len(sys.argv)==2 and sys.argv[1] in ('install','status','uninstall','purge'),'Use install, status or uninstall')
    os.umask(0o077)
    {'install':install,'status':status,'uninstall':uninstall,'purge':uninstall}[sys.argv[1]]()
if __name__=='__main__':
    try:main()
    except Exception as e:sys.exit('Umbra: '+str(e))
