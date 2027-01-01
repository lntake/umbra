"""Additional session trial. Run as user with python -IB."""
import runpy,hashlib,json,os,re,shutil,subprocess as sp,sys,tempfile,tomllib
from pathlib import Path
browser_sync=False
greeter_sync=False
inherit=False
preset="standard"
keyboard_layout="us"
H=Path.home()
R=Path(__file__).resolve().parent
U=Path(os.environ.get('XDG_CONFIG_HOME') or H/'.config')/'umbriel'
REV='4089783a13cecc34d8b62f55747a00d8d26ed2fc'
def ensure(c,s):
    if not c:raise RuntimeError(s)
def source(p):
    return (R/p).read_bytes()
def digest(b):return hashlib.sha256(b).hexdigest()
def norm(k):return tuple(sorted({'super':'mod','control':'ctrl','return':'enter'}.get(i,i) for i in k.lower().split('+')))
def action(v):return v.get('action','') if isinstance(v,dict) else v
def enc(v):
    if isinstance(v,dict):return '{ '+', '.join(json.dumps(k)+' = '+enc(x) for k,x in v.items())+' }'
    return json.dumps(v,ensure_ascii=False)
def build(d):
    g=runpy.run_path(str(R/'guided.py'))
    cu=d/'config/umbriel';cn=d/'config/noctalia'
    for f in (cu,cn,d/'state/noctalia'):f.mkdir(parents=True)
    if not inherit or not (U/'config.toml').is_file():
        terminal='alacritty' if preset=='personal' else 'kitty'
        ensure(shutil.which(terminal) and shutil.which('luciole'),f'{preset} needs {terminal} and Luciole. Check installed commands.')
        text=source('umbriel/portable/config.toml').decode()
        text=text.replace('autostart = ["noctalia"]','autostart = ['+enc('env NOCTALIA_CONFIG_HOME="'+str(d/'config')+'" NOCTALIA_STATE_HOME="'+str(d/'state')+'" /usr/bin/noctalia')+']')
        ensure('NOCTALIA_STATE_HOME' in text,'Check portable autostart')
        target=f'bindings/{preset}.toml'
        text=text.replace('bindings/standard.toml',target)
        text+='\n[input.keyboard]\nlayout = '+enc(keyboard_layout)+'\n'
        keys=g['layout_bindings'](source('umbriel/portable/'+target).decode(),preset,keyboard_layout)
        if preset=='personal':
            (cu/'personal.py').write_bytes(source('umbriel/personal.py'))
            keys=keys.replace('${XDG_CONFIG_HOME:-$HOME/.config}/umbriel/personal.py',str(cu/'personal.py'))
            ensure('XDG_CONFIG_HOME' not in keys,'Review Personal helper paths')
        (cu/'config.toml').write_text(text)
        (cu/'bindings').mkdir()
        (cu/target).write_text(keys)
    else:
        try:
            copy_workstation(cu,d)
        except (RuntimeError, OSError, ValueError, KeyError, TypeError, AttributeError) as err:
            raise RuntimeError(f'Umbriel import failed ({err}). Rerun and decline settings import for a clean profile.') from err
    integrate(d,cu,cn,g)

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
        elif k not in sec[table]:
            # A cursor theme or size does not imply a focus preference.
            header=r'(?m)^[ \t]*\[input\.'+table+r'\][ \t]*(?:#[^\n]*)?$'
            text,count=re.subn(header,lambda m:m[0]+'\n'+k+' = '+enc(v),text)
            ensure(count==1,'Inspect input.'+table+' before generating profile')
            sec[table][k]=v
        elif sec[table][k]!=v:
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

def prerequisites():
    packages={'git':'git','make':'make','cc':'gcc','pkg-config':'pkgconf'}
    missing={pkg for tool,pkg in packages.items() if not shutil.which(tool)}
    try:import PIL.Image
    except ImportError:missing.add('python-pillow')
    for lib,pkg in [('wayland-client','wayland'),('wayland-egl','wayland'),('egl','libglvnd'),('glesv2','libglvnd'),('libpng','libpng')]:
        if not shutil.which('pkg-config') or sp.run(['pkg-config','--exists',lib]).returncode:
            missing.add(pkg)
    return sorted(missing)

def install_requirements(*args):
    result = sp.run(['/usr/bin/bash', R/'session-deps.sh', 'install', *args])
    ensure(result.returncode == 0, 'Dependency step stopped. No new session registered.')


def dependencies():
    missing=prerequisites()
    if missing:
        install_requirements('orbit', *missing)
        ensure(not prerequisites(),'Orbit prerequisites still missing')

def choose_orbit():
    if not confirm('Build private Orbit with horizontal spanning? May download pinned Orbit v0.2.0.',True):return False
    dependencies()
    return True

def add_autostart(text, command):
    starts = tomllib.loads(text)['general']['autostart'] + [command]
    text, count = re.subn(r'(?m)^([ \t]*autostart[ \t]*=[ \t]*)\[.*\][ \t]*$',
                          lambda m: m[1]+json.dumps(starts), text)
    ensure(count == 1, 'Unknown autostart format')
    return text

def integrate(d,cu,cn,g):
    cfg=cu/'config.toml'
    text=cfg.read_text()
    tag=' /usr/bin/noctalia'
    ensure(text.count(tag)==1,'Unknown shell autostart')
    text=text.replace(tag,' NOCTALIA_DATA_HOME='+str(d/'data')+tag)
    power=animated and bool(shutil.which('powerprofilesctl'))
    if animated:text=stage_orbit(d,cu,text,d,preset,extras,power)
    if browser_sync:
        text=add_autostart(text, '/usr/bin/python -IB '+str(d/'browser-accent/sync.py')+' login')
    cfg.write_text(text)
    enabled = runpy.run_path(str(R/'session_appearance.py'))['shell'](
        cn, cu, d, g, selected, inherit, power, greeter_sync)
    if 'keys' in enabled:
        path = cu/'bindings.toml'
        g['add_keybinds_panel'](path if path.exists() else cu/f'bindings/{preset}.toml', cfg)
    fallback(d,d)
    runpy.run_path(str(R/'session_theme.py'))['stage'](d,R,H,browser_sync)
    for f in cu.rglob('*.toml'):tomllib.loads(f.read_text())
    sp.run(['umbriel','config','validate','-c',cfg],check=True,timeout=20)
    print('PASS native configuration checks')

def stage_orbit(d,cu,text,target,preset,extras,power):
    worker=R/'orbit/session_orbit.py'
    o=runpy.run_path(str(worker))
    dest=d/'orbit'
    shaders=dest/'shaders';shaders.mkdir(parents=True)
    name=o['NAME']
    if extras:
        for x in (H/'.config'/name/'shaders').glob('*.frag'):
            if not x.is_symlink() and x.is_file() and x.name!='wave.frag' and re.fullmatch('[A-Za-z0-9_.-]+',x.name):
                shutil.copyfile(x,shaders/x.name)
    opts=[]
    seed=H/'.config'/name/'config'
    if seed.is_file():
        for line in seed.read_text().splitlines():
            if re.fullmatch(r'ORBIT_WALLPAPER_(PRIMARY|SECONDARY|ERROR|SURFACE|SPEED|PALETTE_STRENGTH|PEAK_BRIGHTNESS)=(#[A-Fa-f0-9]{6}|[0-9.]+)',line):opts.append(line)
    (dest/'seed').write_text('\n'.join(opts))
    if power:(dest/'power').touch()
    shutil.copyfile(worker,dest/worker.name)
    with tempfile.TemporaryDirectory(dir=d) as tmp:
        binary=o['build'](Path(tmp))
        shutil.copy2(binary,dest/name)
        shutil.copyfile(Path(tmp)/'wave.frag',shaders/'wave.frag')
    action='/usr/bin/python -IB '+str(target/'orbit'/worker.name)
    text=add_autostart(text, action+' login')
    binds=cu/'bindings.toml' if (cu/'bindings.toml').exists() else cu/f'bindings/{preset}.toml'
    used={norm(k) for k in tomllib.loads(binds.read_text())['keybinds']}
    used.update(norm(k) for k in tomllib.loads(text).get('keybinds',{}))
    actions={'Mod+Alt+A':'toggle','Mod+Ctrl+Alt+A':'fps'}
    if o['prepare_native'](dest,H):actions['Mod+Ctrl+W']='settings'
    count=len(list(shaders.glob('*.frag')))
    if count>2:actions['Mod+Ctrl+Alt+W']='favorite'
    if count>1:actions.update({'Mod+Alt+Left':'prev','Mod+Alt+Right':'next','Mod+Alt+W':'random'})
    with binds.open('a') as f:
        for chord,op in actions.items():
            if norm(chord) in used:print('Preserved existing binding',chord);continue
            print('\n'+enc(chord)+' = '+enc({'action':'spawn '+action+' '+op+' # Orbit '+op,'repeat':False}),file=f)
    return text

def fallback(d,target):
    cfg=d/'config/noctalia/config.toml'
    text=cfg.read_text()
    if tomllib.loads(text).get('wallpaper',{}).get('default',{}).get('path')!='color:#241738':return
    path=d/'umbra-fallback.png'
    with path.open('xb') as f:
        f.write(source('umbriel/portable/'+path.name))
    text,n=re.subn(r'(?m)^([ \t]*path[ \t]*=[ \t]*)"color:#241738"',lambda m:m[1]+enc(str(target/path.name)),text)
    ensure(n==1 and tomllib.loads(text)['wallpaper']['default']['path']==str(target/path.name),'Unexpected wallpaper configuration')
    cfg.write_text(text)

def retrofit():
    ensure(not present(drop),'Log out of Umbra and run from KDE.')
    ensure(P.resolve()==P and P.stat().st_uid==os.getuid() and not present(P/'orbit'),'Existing Orbit or unexpected profile')
    manifest=P/'manifest.json'
    m=json.loads(manifest.read_text())
    ensure(m['rev']==REV and m['slot']==ID,'Unknown profile')
    cu=Path('config/umbriel')
    cfg=cu/'config.toml'
    bindings=[x for x in [cu/'bindings.toml',cu/'bindings/personal.toml',cu/'bindings/standard.toml'] if (P/x).is_file()]
    ensure(len(bindings)==1,'Ambiguous bindings')
    bind=bindings[0]
    nc=Path('config/noctalia/config.toml')
    paths=[bind,nc,cfg,Path('manifest.json')]
    for x in paths:
        ensure((P/x).resolve()==P/x and (P/x).stat().st_uid==os.getuid(),'Unsafe path '+str(x))
    dependencies()
    with tempfile.TemporaryDirectory(dir=P.parent) as tmp:
        d=Path(tmp)
        originals={x:(P/x).read_bytes() for x in paths}
        ensure(json.loads(originals[Path('manifest.json')]) == m, 'Manifest changed during setup')
        for x,data in originals.items():
            (d/x).parent.mkdir(parents=True,exist_ok=True)
            (d/x).write_bytes(data)
        text=originals[cfg].decode()
        ensure('session_orbit.py' not in text,'Existing Orbit startup')
        shell=tomllib.loads((d/nc).read_text())
        power=bool(shutil.which('powerprofilesctl')) and 'hooks' not in shell
        if power:
            with (d/nc).open('a') as f:
                hook='/usr/bin/python -IB '+str(P/'orbit/session_orbit.py')+' power'
                print('\n[hooks]\npower_profile_changed = '+enc(hook),file=f)
        text=stage_orbit(d,d/cu,text,P,bind.stem,False,power)
        (d/cfg).write_text(text)
        fallback(d,P)
        for x in (cfg,nc,bind):tomllib.loads((d/x).read_text())
        updates=inventory(d)
        for k,v in updates.items():
            if k not in m['files'] or m['files'][k]==digest(originals.get(Path(k),b'')):
                m['files'][k]=v
        (d/'manifest.json').write_text(json.dumps(m))
        new=[Path('orbit')]
        if (d/'umbra-fallback.png').exists():new.append(Path('umbra-fallback.png'))
        ensure(all(not present(P/x) for x in new) and all((P/x).read_bytes()==data for x,data in originals.items()),'Profile changed during build')
        backup=Path(tempfile.mkdtemp(prefix='umbra-before-orbit-',dir=P.parent))
        print('Backup:',backup)
        recovery = runpy.run_path(str(R/'session_update.py'))
        recovery['backup_files'](backup, originals)
        attempted, added = {}, {}
        try:
            for x in new:
                ensure(not present(P/x), 'Existing Orbit path preserved')
                added[x] = (d/x).stat()
                (d/x).rename(P/x)
            for x in paths:
                recovery['replace_checked'](P/x, originals[x], (d/x).read_bytes(), attempted)
            env=dict(os.environ,**{'NOCTALIA_'+k.upper()+'_HOME':str(P/k) for k in ('config','data','state')})
            sp.run(['noctalia','config','validate',P/nc.parent],env=env,check=True,timeout=25)
            sp.run(['umbriel','config','validate','-c',P/cfg],check=True,timeout=20)
        except BaseException:
            recovery['undo_files'](attempted)
            for x, info in added.items():
                if present(P/x) and os.path.samestat(info, (P/x).lstat()):
                    (P/x).rename(backup/x)
            raise
    print('Private Orbit installed. Sign into',ID,'and check animation.')

def inventory(d):
    files={}
    for p in d.rglob('*'):
        ensure(not p.is_symlink(),'Unexpected link')
        ensure(p.is_file() or p.is_dir(), 'Unexpected special file')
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
def registration_mode(path, executable):
    mode = path.stat().st_mode
    required = 0o555 if executable else 0o444
    return not mode & 0o7022 and mode & required == required


def registered(p,b):
    if own(p,b):return True
    # Older sessions used the original checksum gate. Match their full contents.
    if p!=L:return False
    if b'# Check the packaged launcher' in b:
        legacy=b[:b.index(b'# Check the packaged launcher')]+b'[[ $(/usr/bin/sha256sum /usr/bin/start-umbriel) == 0283fe389e0c7f97* ]] || exit 1\n'+b[b.index(b'exec 9>>'):]
        if own(p,legacy):return True
        b=legacy
    start=b.find(b'if validation=$(')
    end=b.find(b'oldmask=$(umask)',start)
    if start<0 or end<0:return False
    prior=b[:start]+b'/usr/bin/umbriel config validate -c "$cfg" || exit 1\n'+b[end:]
    return own(p,prior) or own(p,prior.replace(b'/session_graph.py" >/dev/null\n',b'/session_graph.py"\n'))
def sudo(*args):
    sp.run(['/usr/bin/sudo','--',*args],check=True)
def register(p, b, published):
    ensure(not present(p),'Collision '+str(p))
    with tempfile.NamedTemporaryFile() as f:
        f.write(b);f.flush()
        t=sp.check_output(['/usr/bin/sudo','--','/usr/bin/mktemp',str(p.parent/'.umbra-XXXXXXXX')],text=True).strip()
        ensure(Path(t).parent==p.parent and Path(t).name.startswith('.umbra-'),'Bad temp file')
        try:
            sudo('/usr/bin/install','-o','root','-g','root','-m','0755' if p==L else '0644',f.name,t)
            # ln can succeed even if cleanup or the next check is interrupted.
            published[p] = os.stat(t)
            sudo('/usr/bin/ln','-T',t,p)
        finally:sudo('/usr/bin/rm','--',t)
    ensure(own(p,b),'Installation integrity failed '+str(p))
def check():
    ensure(Path('/usr/share/wayland-sessions/umbriel.desktop').is_file(),'Packaged Umbriel session required. Check installed packages.')
    sp.run(['/usr/bin/bash','-s','--','--check-launcher'],input=artifacts()[L],check=True)
    ensure(not present(drop),'Runtime selector present')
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
    published = {}
    try:
        build(P)
        (P/'session_graph.py').write_bytes((R/'session_graph.py').read_bytes())
        (P/'manifest.json').write_text(json.dumps(dict(rev=REV,slot=ID,files=inventory(P))))
        print('Registering only',L,'and',D,flush=True)
        for p,b in artifacts().items():
            register(p, b, published)
    except BaseException:
        for p, original in reversed(published.items()):
            if not present(p):
                continue
            if not os.path.samestat(original, p.lstat()) or not own(p, artifacts()[p]):
                print('Changed registration preserved:', p, file=sys.stderr)
                continue
            try:
                sudo('/usr/bin/rm', '--', p)
            except (OSError, sp.SubprocessError):
                print('Incomplete cleanup for', ID, 'at', p, 'Profile:', P, file=sys.stderr)
                break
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
    except (OSError,RuntimeError):same=False
    if not same:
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
    ensure(rec.get('slot') == ID and isinstance(rec.get('files'),dict), 'Invalid session manifest')
    ensure(rec['rev']==REV and 'config/umbriel/config.toml' in rec['files'],'Foreign session preserved')
    ensure(str(P) not in ctl('show','umbriel.service','-p','ExecStart','--value') or ctl('show','umbriel.service','-p','ActiveState','--value') in ('inactive','failed'),'Umbra active. Log out first')
    ensure(not present(drop),'Runtime selector still present. Log into another desktop before removing.')
    for p,b in artifacts().items():
        if present(p):ensure(registered(p,b),'Changed system file preserved: '+str(p))
    for p in (D,L):
        if present(p):
            ensure(registered(p,artifacts()[p]),'Registration changed during removal')
            sudo('/usr/bin/rm','--',p)
    if present(P):clean()
    print('Umbra registration removed. Existing sessions unchanged.')
def compositor_args():
    pid = ctl('show', 'umbriel.service', '-p', 'MainPID', '--value')
    if not pid.isdigit() or int(pid) == 0:
        return []
    return (Path('/proc')/pid/'cmdline').read_bytes().split(b'\0')

def noctalia_environments():
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            if proc.stat().st_uid == os.getuid() and (proc/'comm').read_text().strip() == 'noctalia':
                fields = (proc/'environ').read_bytes().split(b'\0')
                yield dict(os.fsdecode(f).split('=', 1) for f in fields if b'=' in f)
        except (FileNotFoundError, ProcessLookupError):
            continue

def private_roots(env, profile):
    return all(env.get('NOCTALIA_'+k.upper()+'_HOME') == str(profile/k)
               for k in ('config','data','state'))

def status():
    for p, b in artifacts().items():
        result = 'different' if present(p) else 'absent'
        if registered(p, b):
            result = 'matches' if registration_mode(p, p == L) else 'check permissions'
        print(p, result)
    print('Profile:',P.is_dir(),'Runtime selection:',present(drop))
    args = compositor_args()
    if args:
        print('Umbra compositor profile active:',os.fsencode(P/'config/umbriel/config.toml') in args)
    try:
        for env in noctalia_environments():
            print('Noctalia private roots:', private_roots(env, P))
    except OSError as error:
        print('Cannot inspect Noctalia:', error)
    for name in ('umbra-orbit.service','orbit-wallpaper-engine.service'):
        print(name,ctl('show',name,'-p','SubState','--value'))
def choose_slot(title,slug):
    global L,D,P,LAUNCH,ENTRY,ID
    ensure(re.fullmatch(r'umbra(?:-[2-9]|-[1-9][0-9]+)?',slug),'Use a session ID such as umbra-2')
    ID=slug
    exe=slug+'-session'
    P=H/'.local/share'/exe
    L=Path('/usr/local/bin')/exe
    D=Path('/usr/share/wayland-sessions')/(slug+'.desktop')
    LAUNCH=(R/'session-launch.sh').read_text().replace('/.local/share/umbra-session/','/.local/share/'+exe+'/')
    ENTRY=(R/'umbra.desktop').read_text().replace('Name=Umbra','Name='+title).replace('/bin/umbra-session','/bin/'+exe)
    ensure(P.resolve()==P,'Unexpected session path')
def confirm(prompt,default=False):
    a=input(prompt+(' [Y/n] ' if default else ' [y/N] ')).strip().lower()
    ensure(a in ('','y','n','yes','no'),'Answer y or n')
    return default if not a else a in ('y','yes')
def choose_settings():
    if not ((U/'config.toml').is_file() or (U.parent/'noctalia').is_dir()):
        return False
    print('Your original desktop stays unchanged. Starting fresh uses automatic display placement.')
    return confirm('Import existing Umbriel and Noctalia settings instead of starting fresh?')

def choose_plugins():
    selected=[]
    print('Optional third-party plugins run as your user and can access files, run commands and use the network.')
    print('Settings and Keybinds use compatible active local copies or download the current version from noctalia-dev/community-plugins on GitHub.')
    print('Umbra offers no plugin support or warranty. Enable only plugins you trust at your own risk.')
    print('Strongly recommended: Settings for displays and Keybinds for shortcut search.')
    if confirm('Enable Umbriel Settings for monitor placement and refresh rates? Requires python-tomlkit. May download the plugin.',True):
        selected.append('settings')
    if confirm('Enable Umbriel Keybinds to search custom shortcuts and included files? Caches shortcuts. May download the plugin.',True):
        selected.append('keys')
    if confirm('Copy other compatible, active local plugins you trust? Third-party code runs as your user.'):
        for k,name in [('cat','Cat'),('todo','To Do'),('notes','Sticky Notes')]:
            if confirm(name,True):selected.append(k)
        if confirm('LocalSend Plus with installed controller? Opens LAN listener, hidden with auto-accept off. Review firewall rules and avoid untrusted networks.'):selected.append('send')
    return selected

def desktop_variables(environments, profile, runtime):
    ensure(len(environments) == 1, 'Expected one Noctalia session. Run inside the selected desktop.')
    env = environments[0]
    ensure(private_roots(env, profile), 'Private roots mismatch')
    if runtime is None:
        return {}
    display = env.get('WAYLAND_DISPLAY', '')
    ensure(re.fullmatch(r'wayland-[0-9]+', display), 'Unexpected Wayland display')
    result = {'WAYLAND_DISPLAY': display}
    for key, path in [('WAYLAND_DISPLAY', runtime/display),
                      ('UMBRIEL_SOCKET', Path(env.get('UMBRIEL_SOCKET', '')))]:
        ensure(path.parent == runtime and path.name not in ('.', '..') and not path.is_symlink()
               and path.is_socket() and path.stat().st_uid == os.getuid(), 'Check desktop socket '+key)
    result['UMBRIEL_SOCKET'] = env['UMBRIEL_SOCKET']
    return result


def connect_desktop():
    ensure(present(drop) and os.fsencode(P/'config/umbriel/config.toml') in compositor_args(),
           'Select the requested session')
    environments = list(noctalia_environments())
    runtime = rt if os.getenv('SSH_CONNECTION') else None
    os.environ.update(desktop_variables(environments, P, runtime))


def guard_session():
    # Create the same lock as the launcher even before the first login.
    guard = os.open(lock, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        import stat
        info = os.fstat(guard)
        ensure(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid(), 'Unexpected session lock')
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BaseException:
        os.close(guard)
        raise
    return guard


def main():
    global keyboard_layout,preset,selected,animated,inherit,extras,browser_sync,greeter_sync
    os.umask(0o077)
    ensure(os.getuid()!=0 and re.fullmatch('/home/[a-zA-Z0-9_-]+',str(H)) and H.stat().st_uid==os.getuid(),'Use a regular desktop account')
    args=sys.argv[1:] or ['install']
    mode=args[0].removeprefix('--')
    ensure(mode in ('install','plan','status','uninstall','verify','orbit'),'Use --plan, --status ID, --verify ID, --orbit ID ACTION or --uninstall ID')
    if mode!='plan':
        ensure(rt.is_dir() and rt.stat().st_uid==os.getuid(),'Run inside your local desktop session')
        fd=os.open(rt,os.O_DIRECTORY)
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if mode in ('install', 'uninstall') or (mode == 'orbit' and args[2:] == ['install']):
        guard = guard_session()  # Hold through registration, rollback or removal until process exit.
    if mode in ('plan','install'):
        ensure(len(args)==1,'Unexpected installation arguments')
        title,slug=runpy.run_path(str(R/'session_slots.py'))['slots'](H)
        choose_slot(title,slug)
        print('Alongside:',title,'ID',slug,flush=True)
        print('New paths:',P,L,D,sep='\n')
        if mode=='plan':
            print('Preview for a new Standard profile. Personal uses Alacritty instead of Kitty.')
            sp.run(['/usr/bin/bash',R/'session-deps.sh','plan','standard'],check=True)
            return
        ensure(not present(drop),'Install from original Umbriel or another non-Umbra session')
        sp.run([sys.executable,'-IB',R/'test_session_route.py'],check=True)
        inherit=choose_settings()
        if not inherit or not (U/'config.toml').is_file():
            preset='personal' if confirm('Use Personal shortcuts (Alacritty, Super+L for layouts)? No selects Standard (Kitty, Super+Alt+L).') else 'standard'
            keyboard_layout='se' if confirm('Use Swedish keyboard layout? No selects US.') else 'us'
        selected=choose_plugins()
        if runpy.run_path(str(R/'session_browser.py'))['available']():
            browser_sync=confirm('Sync Helium via existing local browser helper? Affects compatible browsers machine-wide until normal logout.')
        else:print('Skipping Helium. No compatible local browser policy setup.')
        if shutil.which('noctalia-greeter'):
            greeter_sync=confirm('Auto-sync this profile to the shared Noctalia Greeter? Wallpaper visible before login. Requires existing sync authorization or authentication.')
        animated=choose_orbit()
        extras=animated and confirm('Copy additional local shaders for cycling?')
        profile='import' if inherit and (U/'config.toml').is_file() else preset
        options=['settings'] if 'settings' in selected else []
        install_requirements(profile, *options)
        print('Checking the session. Packages are kept even if registration fails.')
        install()
        print('Select',title,'at normal login. ID:',slug)
        return
    if mode=='verify' and len(args)==1:
        cmd = compositor_args()
        ensure(cmd, 'Log into the new session first')
        found=[f.parent.name.removesuffix('-session') for f in (H/'.local/share').glob('umbra*-session/manifest.json') if os.fsencode(f.parent/'config/umbriel/config.toml') in cmd]
        ensure(len(found)==1,'Cannot identify the running profile')
        args.append(found[0])
    ensure(len(args)==((4 if len(args)>2 and args[2]=='use' else 3) if mode=='orbit' else 2),'Specify session ID, e.g. --status umbra-2')
    slug=args[1]
    choose_slot('Umbra' if slug=='umbra' else 'Umbra '+slug.split('-')[-1],slug)
    if mode=='status':return status()
    f=P/'manifest.json'
    ensure(f.is_file() and not f.is_symlink() and json.loads(f.read_text()).get('slot')==ID,'Not an installation managed by this installer')
    if mode=='uninstall':
        ensure(not (P/'browser-accent/restore.json').exists(),'Browser colour restoration pending. Run python -IB '+str(P/'browser-accent/sync.py')+' restore after logout')
        return uninstall()
    ensure(all(registered(p,b) for p,b in artifacts().items()),'Changed registration')
    if mode=='orbit' and args[2]=='install':return retrofit()
    if mode == 'verify' or (mode == 'orbit' and os.getenv('SSH_CONNECTION')):
        connect_desktop()
    if mode=='verify':
        status()
        for u in ('umbra-orbit.service','orbit-wallpaper-engine.service','umbra-orbit-login.service','umbra-orbit-sync.path'):
            ensure(ctl('show',u,'-p','ActiveState','--value')=='inactive','Original Orbit unit active')
        ensure((P/'session_graph.py').read_bytes()==(R/'session_graph.py').read_bytes(),'Graph copy changed')
        sp.run([sys.executable,'-ISB',P/'session_graph.py'],check=True)
        for out in json.loads(sp.check_output(['umbriel','outputs','--json'],timeout=10)):
            if out.get('enabled'):print(out['name'],out.get('position'),out.get('logical_size'))
        print('PASS profile isolation',ID)
        if (P/'config/noctalia/zzz-umbra-theme.toml').exists():
            runpy.run_path(str(R/'session_theme.py'))['verify'](P,R)
        if not (P/"orbit").is_dir():
            wallpaper=sp.check_output(["noctalia","msg","wallpaper-get"],text=True,timeout=10).strip()
            ensure(wallpaper.startswith("color:") or Path(wallpaper).is_file(),"Check static wallpaper assignment")
            print("Static wallpaper assignment:",wallpaper)
            return
    ensure((P/'orbit/session_orbit.py').is_file(),'No private Orbit installation for '+ID+'. This is a static profile.')
    op='status' if mode=='verify' else args[2]
    ensure(op in ('list','favorite','settings','use','status','toggle','fps','prev','next','random','on','off'),'Unknown action')
    if op=='use':op='use:'+args[3]
    sp.run([sys.executable,'-IB',P/'orbit/session_orbit.py',op],check=True)
if __name__=='__main__':
    try:main()
    except BlockingIOError:sys.exit('Umbra: session or installer busy. Log out of Umbra before changing its profile.')
    except Exception as e:sys.exit('Umbra: '+str(e))
