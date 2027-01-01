"""Private session renderer. See docs/session-integration.md."""
import os,sys,hashlib,subprocess as sp,time,tempfile,signal,fcntl,re,json,shutil,tomllib
from pathlib import Path
H=Path.home()
P=Path(__file__).resolve().parents[1]
C=P/'config/noctalia'
F=C/'zzzz-wide-orbit-live.toml'
NAME='orbit-wallpaper-engine'
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def cmd(*args):
    return sp.check_output(args,timeout=6,text=True).strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
REV='dfbf5e24a42b6bf2af586b8286e2648dbb2b7420'
def patch(text):
    def edit(pattern,after):
        nonlocal text
        text,n=re.subn(pattern,lambda m:m.group(0)+after,text)
        need(n==1,'Unexpected Orbit code: '+pattern)
    edit(r'struct output_head\s*\{','\n    int32_t logical_x, logical_y; bool have_position;')
    edit(r'struct output\s*\{','\n    bool have_logical_origin;')
    edit(r'static void output_head_position\s*\([^{};]*\)\s*\{',r"""
    struct output_head *pos = data;
    pos->logical_x = x;
    pos->logical_y = y;
    pos->have_position = true;
    fprintf(stderr, "session head %s at %d,%d\n", pos->name, x, y);
""")
    edit(r'static void output_geometry\s*\([^{};]*\)\s*\{',"""
    if (((struct output *)data)->have_logical_origin) return;
""")
    edit(r'if\s*\(head->name\[0\]\s*&&\s*item->name\[0\]\s*&&\s*strcmp\(head->name,\s*item->name\)\s*==\s*0\)\s*\{',r"""
                if (head->enabled && head->have_position) {
                    char key[180];
                    snprintf(key, sizeof key, "UMBRA_GEOMETRY_%s", item->name);
                    const char *layout = getenv(key);
                    int left, bottom, height, expected_x, expected_y;
                    if (!layout || sscanf(layout,"%d,%d,%d,%d,%d",
                        &left,&bottom,&height,&expected_x,&expected_y)!=5 ||
                        expected_x != head->logical_x || expected_y != head->logical_y) {
                        fprintf(stderr, "session canvas layout changed: %s\n",item->name);
                        exit(2);
                    }
                    int canvas_x = head->logical_x - left;
                    int canvas_y = bottom - head->logical_y - height;
                    if (!item->have_logical_origin || item->x != canvas_x ||
                        item->y != canvas_y)
                        fprintf(stderr, "session canvas %s at %d,%d\n",
                                item->name, canvas_x, canvas_y);
                    if (item->x != canvas_x || item->y != canvas_y) {
                        item->x = canvas_x;
                        item->y = canvas_y;
                        item->needs_recreate = true;
                        app->surfaces_need_reconcile = true;
                    }
                    item->have_logical_origin = true;
                }
""")
    return text
def find_source(root):
    for tool in ('git','make','cc'):
        need(shutil.which(tool),'Missing build tool '+tool)
    repo=None
    for p in (H/'orbit-v0.2.0',H/'Projects/orbit-wallpaper-engine',H/'orbit-wallpaper-engine',H/'.local/src/orbit-wallpaper-engine'):
        if (p/'.git').exists() and sp.run(['git','--no-replace-objects','-C',p,'cat-file','-e',REV+'^{commit}'],stderr=sp.DEVNULL).returncode==0:
            repo=p;break
    if repo is None:
        print('Fetching pinned Orbit source from GitHub into a temporary directory.',flush=True)
        repo=root/'source'
        sp.run(['git','clone','--quiet','--no-checkout','--depth=1','--branch','v0.2.0','https://github.com/CleanShirtUK/orbit-wallpaper-engine.git',repo],check=True,timeout=140,env=dict(os.environ,GIT_TERMINAL_PROMPT='0'))
    return repo

def build(root, repo=None):
    if repo is None:
        repo = find_source(root)
    def git(*args):
        return sp.check_output(['git','--no-replace-objects','-C',repo,*args],timeout=30)
    need(git('rev-parse',REV+'^{commit}').decode().strip()==REV,'Unexpected Orbit revision')
    paths=git('ls-tree','-r','--name-only',REV).decode().splitlines()
    waves=[p for p in paths if Path(p).name=='wave.frag']
    need(len(waves)==1 or 'wave.frag' in waves,'Cannot identify upstream wave.frag')
    wave=git('show',REV+':'+('wave.frag' if 'wave.frag' in waves else waves[0]))
    need(b'uniform vec2 u_resolution' in wave,'Unsupported upstream shader')
    (root/'wave.frag').write_bytes(wave)
    tmp=root/'build';tmp.mkdir()
    for name in git('ls-tree','--name-only',REV).decode().splitlines():
        if name=='Makefile' or name.endswith(('.c','.h')):
            need(Path(name).name==name,'Unexpected path')
            (tmp/name).write_bytes(git('show',REV+':'+name))
    src=tmp/'renderer.c'
    src.write_text(patch(src.read_text()))
    print('Building disposable Orbit v0.2.0 with output head positions.',flush=True)
    sp.run(['make',NAME],cwd=tmp,check=True,timeout=120)
    need((tmp/NAME).is_file(),'No renderer produced')
    return tmp/NAME

def outputs():
    names=sorted(x['name'] for x in json.loads(cmd('umbriel','outputs','--json')) if x['enabled'])
    need(0<len(names)==len(set(names))<=16 and all(re.fullmatch('[A-Za-z0-9_-][A-Za-z0-9_.-]*',n) for n in names),'Expected 1-16 distinct active connectors')
    return names
def layers():
    a,b=set(),set()
    for line in cmd('umbriel','layers').splitlines():
        row=line.split()
        if len(row)==4 and row[0]=='background' and row[3]=='yes':
            if row[1]==NAME:a.add(row[2])
            if row[1]=='noctalia-wallpaper':b.add(row[2])
    return a,b
def wait_for(check,msg,seconds=8):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        if check():return
        time.sleep(.25)
    raise RuntimeError(msg+' (Orbit, Noctalia): '+str(layers()))
def verify():
    need(os.getuid()!=0 and C.resolve()==C and C.stat().st_uid==os.getuid(),'Check session path')
    pid=cmd('systemctl','--user','show','umbriel.service','-p','MainPID','--value')
    need(os.fsencode(P/'config/umbriel/config.toml') in (Path('/proc')/pid/'cmdline').read_bytes().split(b'\0'),'Run inside session only')
    roots=[]
    for p in Path('/proc').glob('[0-9]*'):
        try:
            if p.stat().st_uid!=os.getuid():continue
            if (p/'comm').read_text().strip()=='noctalia':
                env=(p/'environ').read_bytes().split(b'\0')
                roots.append(all(os.fsencode('NOCTALIA_'+k.upper()+'_HOME='+str(P/k)) in env for k in ('config','data','state')))
            if (p/'exe').resolve().name==NAME: raise RuntimeError('Existing renderer preserved')
        except (FileNotFoundError,PermissionError,ProcessLookupError):pass
    need(roots==[True],'Cannot verify unique private shell')
    for u in ('umbra-orbit.service',NAME+'.service','umbra-orbit-login.service','umbra-orbit-sync.path'):
        need(cmd('systemctl','--user','show',u,'-p','ActiveState','--value')=='inactive','Existing Orbit service preserved')
def overlay(names):
    return ('# Umbra session Orbit live v1\n'+''.join('[wallpaper.monitor."'+n+'"]\nenabled = false\n' for n in names)).encode()
def restore():
    if not os.path.lexists(F):return
    need(F.is_file() and not F.is_symlink() and F.stat().st_uid==os.getuid(),'Foreign overlay')
    b=F.read_bytes()
    names=sorted(tomllib.loads(b.decode())['wallpaper']['monitor'])
    need(1<=len(names)<=16 and b==overlay(names),'Edited live override preserved')
    F.unlink()
    # Noctalia watches removal. Avoid IPC to a later login.
def row_plan(g):
    rows=[]
    for n in sorted(g,key=lambda n:(g[n][3],g[n][1],g[n][0],n)):
        x,y,w,h=g[n]
        need(all(type(z) is int for z in g[n]) and w>0 and h>0,'Invalid logical rectangle')
        def score(other):
            a,b,c,d=g[other]
            ov=min(y+h,b+d)-max(y,b)
            if min(x+w,a+c)>max(x,a) or 2*ov<min(h,d):return -1
            return ov/min(h,d)
        best,i=max(((min(map(score,row)),i) for i,row in enumerate(rows)),default=(-1,0))
        if best<0:rows.append([n])
        else:rows[i].append(n)
    out={}
    for row in rows:
        left=min(g[n][0] for n in row)
        right=max(g[n][0]+g[n][2] for n in row)
        top=min(g[n][1] for n in row)
        bottom=max(g[n][1]+g[n][3] for n in row)
        for n in row:
            x,y,w,h=g[n]
            out[n]=(x-left,bottom-y-h,w,h,right-left,bottom-top)
    return out

def row_shader(raw,g):
    plan=row_plan(g)
    if len(g)==1:return raw
    left=min(v[0] for v in g.values())
    bottom=max(y+h for x,y,w,h in g.values())
    lines=['    global = gl_FragCoord.xy / u_resolution;']
    for n,(x,y,w,h) in sorted(g.items()):
        u,v,_,_,rw,rh=plan[n]
        if (w,h)==(rw,rh):continue
        origin=(x-left,bottom-y-h)
        lines.append('    if (all(lessThan(abs(u_origin - vec2(%d.0, %d.0)), vec2(0.5)))) {'%origin)
        lines.append('        global = (vec2(%d.0, %d.0) + (gl_FragCoord.xy / u_resolution) * vec2(%d.0, %d.0)) / vec2(%d.0, %d.0);'%(u,v,w,h,rw,rh))
        lines.append('    }')
    pattern=r'(?m)^([ \t]*vec2\s+global\s*=\s*\(\s*u_origin\s*\+\s*gl_FragCoord\.xy\s*\)\s*/\s*u_canvas\s*;)'
    text,count=re.subn(pattern,lambda m:m[1]+'\n'+'\n'.join(lines),raw)
    need(count==1 and 'uniform vec2 u_resolution' in raw,'Unsupported wave file. Original preserved.')
    return text

def apply_rows(t,g):
    for folder in (t/'.config'/NAME/'shaders',t/'.local/share'/NAME):
        f=folder/'wave.frag'
        f.write_text(row_shader(f.read_text(),g))
    print('Wave rows (x, y, width, height, canvas width, canvas height):',row_plan(g),flush=True)

def settings(t):
    wave=shader_root()/'wave.frag'
    need(wave.is_file(),'Missing installed wave.frag')
    for rel in ('.config/'+NAME+'/shaders','.local/share/'+NAME,'.cache/'+NAME,'runtime','tmp'):
        (t/rel).mkdir(parents=True,mode=0o700)
    config=t/'.config'/NAME
    for d in (config/'shaders',t/'.local/share'/NAME):shutil.copyfile(wave,d/'wave.frag')
    prefs=options()
    if prefs['shader']!='wave.frag':shutil.copyfile(shader_root()/prefs['shader'],config/'shaders'/prefs['shader'])
    values={}
    for line in (D/'seed').read_text().splitlines():
        k,_,v=line.partition('=')
        k=k.strip().removeprefix('ORBIT_WALLPAPER_')
        v=v.strip().strip('"').strip("'")
        if k in ('PRIMARY','SECONDARY','ERROR','SURFACE') and re.fullmatch('#[a-fA-F0-9]{6}',v):values[k]=v
        if k in ('SPEED','RENDER_SCALE','PALETTE_STRENGTH','PEAK_BRIGHTNESS') and re.fullmatch(r'\d+(?:\.\d+)?',v):values[k]=v
    for k,v in native_config().items():
        if not k.endswith(('_FILE','_DIR','_PATH')) and k not in ('SERVICE','HELPER','DISABLE_SNAPSHOTS'):values[k]=v
    values.update(SHADER=prefs['shader'],START_HIDDEN='0',SKIP_INTRO='1',TARGET_FPS=str(prefs['fps']),SCALE_BETWEEN_MONITORS=values.get('SCALE_BETWEEN_MONITORS','1'),FOLLOW_SYSTEM_PALETTE='0')
    v={'ORBIT_WALLPAPER_'+k:x for k,x in values.items()}
    (config/'config').write_text(''.join(k+'='+x+'\n' for k,x in v.items()))
    if native_config():v.update(endpoints())
    sock=Path(os.environ['XDG_RUNTIME_DIR'])/os.environ['WAYLAND_DISPLAY']
    need(sock.is_socket() and sock.stat().st_uid==os.getuid(),'Check Wayland socket')
    return dict(v,HOME=str(t),PATH='/usr/bin:/bin',XDG_CONFIG_HOME=str(t/'.config'),XDG_DATA_HOME=str(t/'.local/share'),XDG_CACHE_HOME=str(t/'.cache'),XDG_STATE_HOME=str(t/'.local/state'),XDG_RUNTIME_DIR=str(t/'runtime'),WAYLAND_DISPLAY=str(sock),TMPDIR=str(t/'tmp'))
def geometry():
    g={}
    for o in json.loads(cmd('umbriel','outputs','--json')):
        if not o['enabled']:continue
        need(o['scale']>0,'Invalid output scale')
        p=o['position'];s=o['logical_size']
        g[o['name']]=(p['x'],p['y'],s['width'],s['height'])
    return g
def layout_env(g):
    left=min(x for x,y,w,h in g.values())
    bottom=max(y+h for x,y,w,h in g.values())
    return {'UMBRA_GEOMETRY_'+name:f'{left},{bottom},{h},{x},{y}' for name,(x,y,w,h) in g.items()}
A=P/'config/umbriel/config.toml'
D=P/'orbit'
SCRIPT=D/'session_orbit.py'
UNIT=P.name+'-orbit.service'
HOOK='/usr/bin/python -IB '+str(SCRIPT)+' login'
def check_session():
    need(os.getuid()!=0 and re.fullmatch('/home/[a-zA-Z0-9_-]+',str(H)) and all(p.resolve()==p for p in (P,D,C,A,SCRIPT)),'Unexpected path')
    need((P/'manifest.json').is_file() and A.stat().st_uid==os.getuid(),'session profile missing')
    pid=cmd('systemctl','--user','show','umbriel.service','-p','MainPID','--value')
    need(os.fsencode(A) in (Path('/proc')/pid/'cmdline').read_bytes().split(b'\0'),'Use Umbra session')
    return pid
def ready():
    need(SCRIPT.is_file() and (D/NAME).is_file(),'Missing Orbit files')
    files=json.loads((P/'manifest.json').read_text())['files']
    for path in (SCRIPT,D/NAME):
        need(sha(path)==files[str(path.relative_to(P))],'Changed Orbit helper or binary')
def stats():
    return cmd('systemctl','--user','show',UNIT,'-p','LoadState,ActiveState,MainPID,Transient,Description')
def owned():
    p=dict(x.split('=',1) for x in stats().splitlines() if '=' in x)
    if p.get('LoadState')=='not-found':return False
    need(p.get('Transient')=='yes' and p.get('Description')=='Umbra private Orbit v1','Foreign unit preserved')
    pid=p.get('MainPID','0')
    if pid!='0':
        need(os.fsencode(SCRIPT) in (Path('/proc')/pid/'cmdline').read_bytes().split(b'\0'),'Unexpected service process')
    return True
def stop():
    if owned():sp.run(['systemctl','--user','stop',UNIT],check=True,timeout=22)
    restore()
    wait_for(lambda:layers()==(set(),set(outputs())),'Static surfaces unconfirmed',10)
    print('PASS static session surfaces restored')
def start(login=False):
    ready()
    if owned():
        need(layers()==(set(outputs()),set()),'Service starting or unhealthy. Check status.')
        print('session Orbit is already running');return
    if not login:verify()
    args=['systemd-run','--user','--collect','--unit='+UNIT,'--description=Umbra private Orbit v1',
          '--property=PartOf=umbriel.service','--property=After=umbriel.service',
          '--property=KillMode=mixed','--property=TimeoutStopSec=15s','--setenv=WAYLAND_DISPLAY='+os.environ['WAYLAND_DISPLAY'],
          '/usr/bin/python','-IB',str(SCRIPT),'worker']
    sp.run(args,check=True,timeout=12)
    if not login:
        try:
            targets=set(outputs())
            wait_for(lambda:layers()==(targets,set()) and F.is_file(),'Live handoff failed',32)
            time.sleep(1)
            need(owned() and layers()==(targets,set()),'Unstable renderer')
            print('PASS live session Orbit on',sorted(targets))
        except BaseException:
            sp.run(['journalctl','--user','-b','-u',UNIT,'-n','16','--no-pager'])
            stop()
            raise

def palette(t,names):
    # One stable snapshot per shader. No frame-by-frame theme changes.
    from PIL import Image
    target=D/('theme-'+options()['shader']+'.png')
    cache=t/'.cache'/NAME
    for name in sorted(names):
        src=cache/(name+'.png')
        if not src.is_file() or src.is_symlink():continue
        with Image.open(src) as im:
            im.load()
            thumb=im.convert('RGB').resize((24,16))
            if max(b for a,b in thumb.getextrema())<16:continue
            if not target.exists():
                with tempfile.NamedTemporaryFile(dir=D,delete=False) as f:im.save(f,format='PNG')
                os.replace(f.name,target)
        check_session()
        need(F.is_file() and layers()==(set(names),set()),'Layer ownership changed')
        cmd('noctalia','msg','wallpaper-set',str(target))
        need(cmd('noctalia','msg','wallpaper-get')==str(target),'Default wallpaper assignment unconfirmed')
        print('Private wallpaper assigned for palette',target.name,flush=True)
        return True
    return False

class LayoutChanged(RuntimeError):
    pass

def worker():
    ready()
    pid=check_session()
    restore()
    retries=[]
    while True:
        g=static_layout(pid)
        if options()['manual'] or saving():return
        ready()
        try:
            return render(pid,g)
        except LayoutChanged as exc:
            now=time.monotonic()
            retries=[t for t in retries if now-t<60]
            need(len(retries)<3,'Repeated display changes. Leaving static. Use Orbit on to retry.')
            retries.append(now)
            print('Rebuilding Orbit after display change:',exc,flush=True)

def static_layout(pid):
    previous=None
    for attempt in range(40):
        need(check_session()==pid,'Session changed')
        try:
            current=geometry()
            if current and layers()==(set(),set(current)):
                if current==previous:
                    verify()
                    need(set(outputs())==set(current),'Connectors changed')
                    need(not os.path.lexists(F),'Unexpected wallpaper override')
                    return current
                previous=current
            else:previous=None
        except (RuntimeError,sp.SubprocessError,OSError,ValueError):
            previous=None
        time.sleep(.4)
    raise RuntimeError('No stable static layout. Leaving static.')

def render(pid,g):
    names=sorted(g)
    targets=set(names)
    need(check_session()==pid,'Session changed')
    need(cmd('noctalia','msg','config-get','wallpaper.enabled')=='true','Global wallpaper disabled')
    with tempfile.TemporaryDirectory(dir=D,prefix='runtime-') as path:
        t=Path(path)
        env=settings(t);env.update(layout_env(g))
        if options()['shader']=='wave.frag' and env['ORBIT_WALLPAPER_SCALE_BETWEEN_MONITORS'] not in ('0','false'):apply_rows(t,g)
        src=t/'surfaces.toml';src.write_bytes(overlay(names))
        private=dict(os.environ,**{'NOCTALIA_'+k.upper()+'_HOME':str(P/k) for k in ('config','data','state')})
        sp.run(['noctalia','config','validate',src],env=private,check=True,timeout=10)
        child=sp.Popen([D/NAME],env=env,cwd=t)
        try:
            def active():
                code=child.poll()
                if code is not None:
                    if code==2:time.sleep(.4)  # let Umbriel publish the new output state
                    if geometry()!=g:
                        raise LayoutChanged(f'renderer exit {code}, checking display layout')
                    raise RuntimeError(f'Orbit exited with status {code}')
                mapped=layers()[0]
                if mapped!=targets and geometry()!=g:
                    raise LayoutChanged('outputs changed during handoff')
                return mapped==targets
            wait_for(active,'Not all surfaces mapped',12)
            need(check_session()==pid,'Changed session')
            if geometry()!=g:raise LayoutChanged('outputs changed during startup')
            os.link(src,F)
            cmd('noctalia','msg','config-reload')
            wait_for(lambda:active() and not layers()[1],'Layer handoff failed')
            print('Ready: session Orbit, active',names,flush=True)
            tries=0
            while child.poll() is None:
                if tries<6:
                    tries+=1
                    try:
                        if palette(t,names):tries=6
                    except Exception as exc:print('Palette sync:',exc,flush=True)
                    if tries==6:print('Palette attempt complete',flush=True)
                try:child.wait(timeout=10)
                except sp.TimeoutExpired:
                    need(F.exists() and F.samefile(src),'Wallpaper override changed')
                    if geometry()!=g:raise LayoutChanged('outputs changed while rendering')
            active()  # classify a renderer exit even when wait() returned normally
        finally:
            if F.exists() and F.samefile(src) and F.read_bytes()==overlay(names):
                F.unlink()
                try:
                    if check_session()==pid:cmd('noctalia','msg','config-reload')
                    # stop() checks static surfaces. The native adapter needs a fast restart.
                except Exception:pass
            if child.poll() is None:
                child.terminate()
                try:child.wait(timeout=4)
                except sp.TimeoutExpired:child.kill();child.wait()
def choices():
    return sorted(p.name for p in shader_root().glob('*.frag') if p.is_file() and not p.is_symlink() and re.fullmatch(r'[A-Za-z0-9_.-]+\.frag',p.name))
def options():
    f=D/'options.json'
    data=json.loads(f.read_text()) if f.exists() else dict(shader='wave.frag',fps=30,manual=False)
    conf=native_config()
    if conf:
        data['shader']=conf.get('SHADER') or 'wave.frag'
        data['fps']=float(conf.get('TARGET_FPS',30))
    need(1<=data['fps']<=240 and data['shader'] in choices() and type(data['manual'])==bool,'Invalid Orbit selection')
    return data
def write(data):
    if native_config():
        cfg=native_paths(D)[1]/'config'
        lines=[l for l in cfg.read_text().splitlines() if not l.startswith(('ORBIT_WALLPAPER_SHADER=','ORBIT_WALLPAPER_TARGET_FPS='))]
        lines.extend(['ORBIT_WALLPAPER_SHADER='+data['shader'],'ORBIT_WALLPAPER_TARGET_FPS='+str(data['fps'])])
        with tempfile.NamedTemporaryFile(dir=cfg.parent,delete=False,mode='w') as f:f.write('\n'.join(lines)+'\n')
        os.replace(f.name,cfg)
    with tempfile.NamedTemporaryFile(dir=D,delete=False,mode='w') as f:json.dump(data,f)
    os.replace(f.name,D/'options.json')
def saving():
    if not (D/'power').exists():return False
    try:return cmd('powerprofilesctl','get')=='power-saver'
    except (OSError,sp.SubprocessError):return False
def rotation(names):
    f=D/'favorites.txt'
    if not f.exists():return list(names)
    return list(dict.fromkeys(x for x in f.read_text().splitlines() if x in names))

def favorite(name,names):
    selected=rotation(names)
    if name in selected:selected.remove(name)
    else:selected.append(name)
    need(len(selected)>=2,'Keep at least two shaders in rotation')
    with tempfile.NamedTemporaryFile(dir=D,delete=False,mode='w') as f:f.write(''.join(x+'\n' for x in selected))
    os.replace(f.name,D/'favorites.txt')
    msg=('Included ' if name in selected else 'Excluded ')+name
    print(msg)
    if shutil.which('notify-send'):sp.run(['notify-send','Orbit',msg],timeout=4)

def native_paths(d):
    home=d/'native'
    return home,home/'.config'/NAME,home/'.cache'/NAME,home/'.local/bin'

def prepare_native(d,home):
    base,c,cache,binpath=native_paths(d)
    source=home/'.local'
    tools=['orbit-wallpaper-settings','orbit-wallpaper-control','orbit-wallpaper-helper']
    resources=['settings/WallpaperSettings.qml','settings/StandaloneSettings.qml','wave.frag','shader-blacklist.json']
    files=[Path('bin')/x for x in tools]+[Path('share')/NAME/x for x in resources]
    missing=[str(x) for x in files if not (source/x).is_file()]
    if missing:
        print('Missing upstream Orbit files:',missing)
        return False
    adapter=(source/'bin'/tools[1]).read_text()
    need(all('ORBIT_WALLPAPER_'+k in adapter for k in ('SERVICE','CONFIG_DIR','CONTROL_FILE','STATUS_FILE','EVENTS_FILE','CONTROL_STATE_FILE')),'Orbit adapter lacks private targeting')
    need(not base.exists(),'Native directory already exists')
    for f in files:
        dest=base/'.local'/f
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source/f,dest)
    cache.mkdir(parents=True)
    c.mkdir(parents=True)
    shutil.copytree(d/'shaders',c/'shaders')
    prefs=json.loads((d/'options.json').read_text()) if (d/'options.json').is_file() else {}
    (c/'config').write_text((d/'seed').read_text().rstrip()+'\nORBIT_WALLPAPER_SHADER='+prefs.get('shader','wave.frag')+'\nORBIT_WALLPAPER_TARGET_FPS='+str(prefs.get('fps',30))+'\nORBIT_WALLPAPER_SCALE_BETWEEN_MONITORS=1\n')
    return True

def endpoints():
    base,c,cache,binpath=native_paths(D)
    return {'ORBIT_WALLPAPER_'+k+'_FILE':str(cache/k.lower()) for k in ('CONTROL','STATUS','EVENTS')}

def gui_env():
    base,c,cache,binpath=native_paths(D)
    env={k:v for k,v in os.environ.items() if not k.startswith('ORBIT_WALLPAPER_')}
    env.update(HOME=str(base),XDG_CONFIG_HOME=str(base/'.config'),XDG_CACHE_HOME=str(base/'.cache'),XDG_DATA_HOME=str(base/'.local/share'),XDG_STATE_HOME=str(base/'.local/state'),PATH=str(binpath)+':/usr/bin:/bin',
        ORBIT_WALLPAPER_SERVICE=UNIT,ORBIT_WALLPAPER_CONFIG_DIR=str(c),ORBIT_WALLPAPER_CONFIG_FILE=str(c/'config'),
        ORBIT_WALLPAPER_HELPER=str(binpath/('orbit-wallpaper-helper')),ORBIT_WALLPAPER_CONTROL_STATE_FILE=str(cache/'control-api-state.json'))
    env.update(endpoints())
    return env

def frontend():
    ready()
    base,c,cache,binpath=native_paths(D)
    need(owned() and (cache/'control').is_fifo(),'Start the private animation or log back into this profile first')
    env=gui_env()
    report=json.loads(sp.check_output([binpath/('orbit-wallpaper-control'),'status','--json'],env=env,timeout=8))
    need(report.get('ok') and report.get('renderer',{}).get('service')==UNIT,'Unexpected Orbit control target')
    app=binpath/('orbit-wallpaper-settings')
    print('Opening upstream settings for',UNIT,flush=True)
    os.execve(app,[str(app)],env)

def native_config():
    cfg=native_paths(D)[1]/'config'
    if not cfg.is_file():return {}
    pairs={}
    for line in cfg.read_text().splitlines():
        key,sep,v=line.partition('=')
        if sep and re.fullmatch('ORBIT_WALLPAPER_[A-Z0-9_]+',key):
            pairs[key.removeprefix('ORBIT_WALLPAPER_')]=v.strip().strip('"').strip("'")
    return pairs

def shader_root():
    c=native_paths(D)[1]
    return c/'shaders' if (c/'config').exists() else D/'shaders'

def select(data,op,names):
    d=dict(data)
    if op.startswith('use:'):
        need(op[4:] in names,'Shader not installed')
        d['shader']=op[4:]
    elif op=='toggle':d['manual']=not d['manual']
    elif op in ('on','off'):d['manual']=op=='off'
    elif op=='fps':d['fps']=60 if d['fps']==30 else 30
    elif op in ('next','prev','random'):
        need(len(names)>1,'No additional installed shaders')
        if op=='random':
            import secrets
            d['shader']=secrets.choice([x for x in names if x!=d['shader']])
        elif d['shader'] not in names:d['shader']=names[0 if op=='next' else -1]
        else:d['shader']=names[(names.index(d['shader'])+(1 if op=='next' else -1))%len(names)]
    else:need(op in ('login','power'),'Unknown action')
    return d
def dispatch(mode):
    ready()
    old=options()
    if mode=='status':
        live=not old['manual'] and not saving()
        targets=set(outputs())
        print(stats(),layers(),old,'power saver:',saving())
        need(owned()==live and layers()==((targets,set()) if live else (set(),targets)),'Wallpaper ownership mismatch')
        print('PASS wallpaper layers')
        if live and native_config():
            env=gui_env()
            result=json.loads(sp.check_output([native_paths(D)[3]/'orbit-wallpaper-control','status','--json'],env=env,timeout=10))
            need(result.get('renderer',{}).get('service')==UNIT and result.get('readiness')=='ready','Check private native Orbit endpoint')
            print('PASS upstream control target',UNIT)
        return
    names=choices()
    if mode=='list':
        for n in names:print('*' if n==old['shader'] else ' ', '+' if n in rotation(names) else '-', n)
        return
    if mode=='favorite':return favorite(old['shader'],names)
    new=select(old,mode,rotation(names) if mode in ('next','prev','random') else names)
    if mode=='login':
        if not owned():restore()
        if not new['manual'] and not saving():start(True)
        return
    was=owned()
    if mode=='toggle' and not was and not old['manual'] and not saving():
        # A failed renderer already left static surfaces. One press retries.
        new=old
    if not was and F.exists():restore()
    live=not new['manual'] and not saving()
    restart=old['shader']!=new['shader'] or old['fps']!=new['fps']
    if old!=new:write(new)
    try:
        if was and (not live or restart):
            stop()
            wait_for(lambda:not owned(),'Unit still stopping',8)
        if live and (not was or restart):start()
    except Exception:
        if old!=new:write(old)
        if was and not owned() and not saving():start()
        raise
    print(new,'animated' if live else 'static')
    if mode!='power' and shutil.which('notify-send'):
        sp.run(['notify-send','Orbit',f"{new['shader']} · {new['fps']} FPS" if live else 'Static'],timeout=5,check=False)
def main():
    os.umask(0o077)
    need(len(sys.argv)==2,'Specify one Orbit action')
    check_session()
    if sys.argv[1]=='worker':
        signal.signal(signal.SIGTERM,lambda *_:sys.exit(0))
        return worker()
    if sys.argv[1]=='settings':return frontend()
    mode=sys.argv[1]
    if not mode:return
    check_session()
    lock=os.open(P,os.O_DIRECTORY)
    try:
        # A profile event can arrive during a renderer restart. Re-read the
        # current profile after the preceding operation finishes.
        flags=fcntl.LOCK_EX if mode=='power' else fcntl.LOCK_EX|fcntl.LOCK_NB
        fcntl.flock(lock,flags)
        if mode=='power':check_session()
        dispatch(mode)
    finally:os.close(lock)
if __name__=='__main__':
    try:main()
    except Exception as e:sys.exit('Orbit: '+str(e))
