"""Private Noctalia profile from selected settings and selected community plugins."""
import runpy,os,subprocess as sp,tomllib,shutil,json,tempfile
from pathlib import Path
H=Path.home()
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
fields={'shell.launcher':'layout width search_position default_view categories show_session_button show_icons show_app_origin_indicator compact app_grid colorize_icons show_app_actions position height rows columns icon_size',
'shell':'font_family font_size font_scale corner_radius_scale button_borders input_borders popup_borders card_borders show_close_buttons popup_shadows app_icon_color app_icon_source icon_theme',
'shell.panel':'borders opacity background_opacity shadow border_width corner_radius padding',
'shell.shadow':'alpha direction'}
def get(cfg,path):
    for k in path.split('.'):
        if not isinstance(cfg,dict):return None
        cfg=cfg.get(k)
    return cfg
def appearance(host,now):
    out={'widget.workspaces.hide_when_empty':True}
    for section,keys in fields.items():
        for key in keys.split():
            path=section+'.'+key
            value=get(host,path)
            if type(value) in (str,int,float,bool) and value!=get(now,path):
                out[path]=value
    return out
def media(host,now):
    lanes=('start','center','end')
    def kind(c,x):
        return c.get('widget',{}).get(x,{}).get('type',x)
    def layout(c):
        b=c['bar']['default']
        need(all(isinstance(b.get(k),list) and all(isinstance(x,str) for x in b[k]) for k in lanes),'Unsupported bar layout')
        return {k:list(b[k]) for k in lanes}
    a,b=layout(host),layout(now)
    def find(c,bar,t):
        hits=[(k,i,x) for k,row in bar.items() for i,x in enumerate(row) if kind(c,x)==t]
        need(len(hits)==1,'Expected one '+t+' in bar.default, found '+str(len(hits)))
        return hits[0]
    changes={}
    def copyopts(source,target,keys):
        orig=host.get('widget',{}).get(source,{})
        current=now.get('widget',{}).get(target,{})
        for k in keys:
            v=orig.get(k,{'peek':False,'hide_when_no_media':False,'max_length':220}.get(k) if target=='media' else None)
            if type(v) in (str,int,float,bool) and v!=current.get(k):
                changes['widget.'+target+'.'+k]=v
    mapping={}
    marks={'media','audio_visualizer'}
    # Stock Noctalia has media but may omit the visualizer entirely.
    if not any(kind(host,x)=='audio_visualizer' for row in a.values() for x in row):
        marks.remove('audio_visualizer')
    for t in sorted(marks):
        k,i,x=find(host,a,t)
        _,_,y=find(now,b,t)
        need(y==t,'Customized Wide widget. Preserved.')
        mapping[x]=y
        keys=('album_art_only rotate_album_art circular_album_art hide_album_art hide_artist artist_first glyph_position peek peek_delay_ms min_length max_length art_size title_scroll hide_when_no_media hide_when_idle' if t=='media' else 'style width height length bars bar_count bar_width spacing color hide_when_idle hide_when_silent mirrored').split()
        copyopts(x,y,keys)
    # Only import spacers immediately adjacent to the audio group.
    gaps=[]
    for k,row in a.items():
        for i,x in enumerate(row):
            if kind(host,x)=='spacer' and any(0<=j<len(row) and row[j] in mapping and mapping[row[j]] in marks for j in (i-1,i+1)):
                if host.get('widget',{}).get(x,{}).get('anchor'):continue
                need(x not in mapping,'Shared audio spacer requires review')
                y='wide_audio_gap_'+str(len(gaps))
                gaps.append(y)
                mapping[x]=y
                changes['widget.'+y+'.type']='spacer'
                copyopts(x,y,('expand','length'))
    for k,row in b.items():
        b[k]=[x for x in row if x not in ('media','audio_visualizer','umbra_media_gap')]
    for k,row in a.items():
        i=0
        while i<len(row):
            if row[i] not in mapping:
                i+=1
                continue
            start=i
            while i<len(row) and row[i] in mapping:i+=1
            block=[mapping[x] for x in row[start:i]]
            dest=b[k]
            if start==0:pos=0
            elif i==len(row):pos=len(dest)
            else:
                pos=None
                for direction,items in [(1,row[i:]),(-1,row[:start][::-1])]:
                    for x in items:
                        t=kind(host,x)
                        if t in marks or t=='spacer':continue
                        matches=[j for j,y in enumerate(dest) if kind(now,y)==t]
                        if len(matches)==1:
                            pos=matches[0]+int(direction<0)
                            break
                    if pos is not None:break
                need(pos is not None,'Ambiguous media position in '+k)
            dest[pos:pos]=block
            print('Placement:',k,'slot',pos+1,block)
    for k in lanes:
        if b[k]!=now['bar']['default'][k]:changes['bar.default.'+k]=b[k]
    return changes
def render(plan):
    lines=[]
    for group in sorted({p.rsplit('.',1)[0] for p in plan}):
        lines.append('['+group+']')
        for path,v in plan.items():
            parent,k=path.rsplit('.',1)
            if parent==group:lines.append(k+' = '+json.dumps(v,ensure_ascii=False,allow_nan=False))
    return '\n'.join(lines)+'\n'

def export(env):
    raw=sp.check_output(['noctalia','config','export','full','--credentials','omit'],env=env,timeout=30,stderr=sp.PIPE)
    return tomllib.loads(raw.decode())
COMMUNITY = 'https://github.com/noctalia-dev/community-plugins.git'
RECOMMENDED = ('settings','keys')

def compatible_plugin(root,ident,widget):
    try:
        if not (root/'plugin.toml').is_file():
            return False
        need(root.resolve()==root and all(not x.is_symlink() and (x.is_file() or x.is_dir())
                                         for x in root.rglob('*')), 'Review plugin links')
        meta=tomllib.loads((root/'plugin.toml').read_text())
        if meta.get('id')!=ident or not any(w.get('id')==widget for w in meta.get('widget',[])):
            return False
        if ident=='soul/umbriel-keybinds':
            options={opt['key'] for panel in meta.get('panel',[]) for opt in panel.get('setting',[])}
            if not {'config_path','scan_includes'} <= options:
                return False
        if ident=='0rz0rz0rz/umbriel-settings' and not any('gui-config-path' in f.read_text() for f in root.rglob('*.py')):
            return False
        sp.run(['noctalia','plugins','lint',root],check=True,timeout=30)
        # Lint alone accepts manifests targeting an unsupported plugin API.
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)
            cfg=path/'config/noctalia'
            cfg.mkdir(parents=True)
            (cfg/'config.toml').write_text('[plugins]\nenabled = '+json.dumps([ident])+'\n')
            dest=path/'data/noctalia/plugins'/root.name
            shutil.copytree(root,dest)
            env=dict(os.environ,**{'NOCTALIA_'+k+'_HOME':str(path/k.lower()) for k in ('CONFIG','DATA','STATE')})
            result=sp.run(['noctalia','config','validate',cfg],env=env,check=True,
                          capture_output=True,text=True,timeout=25)
            if 'ignoring plugin' in result.stderr+result.stdout:
                print('Noctalia ignored',ident)
                return False
    except (OSError,RuntimeError,ValueError,TypeError,KeyError,AttributeError,sp.SubprocessError) as err:
        print('Plugin compatibility check failed:',ident,err)
        return False
    print('Using',ident,meta.get('version','unknown version'))
    return True

def copy_plugin(root, target):
    # Publish only complete copies and never dereference a link added during copy.
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            stage = Path(tmp)/'plugin'
            shutil.copytree(root, stage, symlinks=True)
            need(not any(p.is_symlink() for p in stage.rglob('*')), 'Unexpected plugin link')
            stage.rename(target)
    except (OSError, RuntimeError) as err:
        print('WARNING: Skipping plugin', root.name, err)


def fetch_recommended(dest,missing):
    """Check out only the requested directories, as the desktop user."""
    print('Fetching selected community plugins:', *missing, flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        def git(*args):
            sp.run(['git','-C',tmp,*args],check=True,timeout=180,
                   env=dict(os.environ,GIT_TERMINAL_PROMPT='0'))
        try:
            git('init','-q')
            git('remote','add','origin',COMMUNITY)
            git('fetch','-q','--no-tags','--depth=1','--filter=blob:none','origin','main')
        except (OSError,sp.SubprocessError) as err:
            print('WARNING: Cannot download community plugins:',err)
            return
        for name,(ident,widget) in missing.items():
            try:
                git('checkout','-q','FETCH_HEAD','--',name)
            except (OSError, sp.SubprocessError) as err:
                print('WARNING: Cannot fetch',name,err)
                continue
            root=Path(tmp)/name
            if compatible_plugin(root,ident,widget):
                copy_plugin(root, dest/name)

def shell(cn,cu,d,g,selected,inherit,power,greeter_sync=False):
    cfg=cu/'config.toml'
    src=Path(os.environ.get('XDG_CONFIG_HOME') or H/'.config')/'umbriel/noctalia.toml'
    opt=tomllib.loads(cfg.read_text()).get('include',{}).get('optional',{}).get('files',[])
    if inherit and 'noctalia.toml' in opt and src.is_file():
        theme=tomllib.loads(src.read_text())
        need(not set(theme)&{'general','include','environment','keybinds','rules'},'Unexpected theme contents')
        shutil.copyfile(src,cu/'noctalia.toml')
    (d/'data/noctalia/plugins').mkdir(parents=True)
    env=dict(os.environ)
    for k in ('config','data','state'):
        env.pop('NOCTALIA_'+k.upper()+'_HOME',None)
    host=export(env) if inherit or selected else {}
    active=host.get('plugins',{}).get('enabled',[])
    dest=d/'data/noctalia/plugins'
    keys=[]
    missing={}
    for k in selected:
        ident=g['PLUGINS'][k]
        name=ident.split('/')[-1]
        roots=[H/'.local/state/noctalia/plugins/materialized/community'/name,H/'.local/share/noctalia/plugins'/name]
        roots=[r for r in roots if (r/'plugin.toml').is_file()] if ident in active else []
        widget=g['WIDGETS'][k].split(':')[-1]
        if len(roots)!=1 or not compatible_plugin(roots[0],ident,widget):
            if k in RECOMMENDED:
                missing[name]=(ident,widget)
            else:
                print('Skipped unavailable or incompatible local plugin:',ident)
            continue
        root=roots[0]
        if k=='send':
            api=runpy.run_path(str(Path(__file__).with_name('first_login.py')))
            try:
                trusted = api['digest'](root/'controller') == api['controller_hash']
            except (OSError, SystemExit):
                trusted = False
            if not trusted:
                print('Skipped LocalSend Plus: unknown controller source');continue
            paths=[Path(shutil.which('localsend-controller') or '/nonexistent'),H/'.cargo/bin/localsend-controller',H/'.local/bin/localsend-controller']
            if not any(x.is_file() and os.access(x,os.X_OK) for x in paths):
                print('Skipped LocalSend Plus: existing controller required');continue
        copy_plugin(root, dest/name)
    if missing:
        fetch_recommended(dest,missing)
    for k in selected:
        name=g['PLUGINS'][k].split('/')[-1]
        if (dest/name/'plugin.toml').is_file():
            keys.append(k)
        elif k in RECOMMENDED:
            print('WARNING: No compatible copy of',name,'available. Continuing without its button.')
    if 'settings' in keys:
        try:
            isolate_settings(dest/'umbriel-settings',d)
        except (OSError,RuntimeError,SyntaxError,ValueError,IndexError) as err:
            print('WARNING: Cannot isolate Settings. Skipping it to protect the host profile:',err)
            keys.remove('settings')
            shutil.rmtree(dest/'umbriel-settings')
        else:
            print('Open Umbriel Settings → Outputs to arrange monitors and select refresh rates. Use Try before Keep.')
    print('Private plugins:',keys)
    paths=[]
    for root in (H/'.local/state/umbra-orbit',H/'.cache/orbit-wallpaper-engine'):
        paths.extend(x for x in root.glob('*.png') if x.is_file() and not x.is_symlink())
    for item in [host.get('wallpaper',{}).get('default',{}),*host.get('wallpaper',{}).get('monitor',{}).values()]:
        if isinstance(item,dict) and isinstance(item.get('path'),str):
            p=Path(item['path']).expanduser()
            if p.is_absolute() and p.is_file() and p.suffix.lower() in ('.png','.jpg','.jpeg','.webp'):paths.append(p)

    wallpaper='color:#241738'
    if inherit and paths:
        pic=max(paths,key=lambda p:p.stat().st_mtime_ns)
        target=d/('wallpaper'+pic.suffix.lower())
        shutil.copyfile(pic,target)
        need(target.stat().st_size>0,'Empty snapshot')
        wallpaper=str(target)
    bar=g['bar'](keys,config_path=cfg)
    if not inherit:
        bar+=(Path(__file__).parent/'noctalia/90-launcher.toml').read_text()
    need('umbra_time_gap' in bar,'Expected anchored bar')
    shell=bar+'\n'+g['SHELL_DEFAULTS']+'[wallpaper]\nenabled = true\n[wallpaper.default]\npath = '+json.dumps(wallpaper)+'''
[theme]
mode = "dark"
source = "wallpaper"
wallpaper_scheme = "m3-content"
[theme.templates]
builtin_ids = []
community_ids = []
enable_community_templates = false
[plugins]
auto_update = "none"
enabled = '''+json.dumps([g['PLUGINS'][k] for k in keys])+'\n'
    if power:
        shell+="\n[hooks]\npower_profile_changed = "+json.dumps('/usr/bin/python -IB '+str(d/'orbit/session_orbit.py')+' power')+"\n"
    if greeter_sync:
        shell+="\n[shell.greeter_sync]\nauto_sync = true\n"
    tomllib.loads(shell)
    (cn/'config.toml').write_text(shell)
    env=dict(os.environ,**{'NOCTALIA_'+k.upper()+'_HOME':str(d/k) for k in ('config','state','data')})
    sp.run(['noctalia','config','validate',cn],env=env,check=True,timeout=25)

    changes={'widget.workspaces.hide_when_empty':True,'widget.tray.drawer':True,'widget.tray.detached_panel':True,'widget.tray.drawer_background_opacity':0.75,'widget.tray.peek':False,'widget.tray.pinned':[]}
    if inherit:
        now=export(env)
        changes.update(appearance(host,now))
        try:changes.update(media(host,now))
        except (RuntimeError,KeyError,TypeError) as e:print('Using guided media order:',e)
    (cn/'zz-session.toml').write_text(render(changes))
    sp.run(['noctalia','config','validate',cn],env=env,check=True,timeout=25)
    merged=export(env)
    need(all(get(merged,k)==v for k,v in changes.items()),'Noctalia did not accept all appearance settings')
    return keys

def isolate_settings(root,d):
    # Scope only the copied helper. Noctalia and launched applications retain their XDG roots.
    import ast
    dirs={'XDG_DATA_HOME':d/'settings-data','XDG_CONFIG_HOME':d/'config','XDG_STATE_HOME':d/'state'}
    state=dirs['XDG_DATA_HOME']/'umbriel-settings'
    state.mkdir(parents=True,mode=0o700)
    (state/'gui-config-path').write_text(str(d/'config/umbriel/config.toml')+'\n')
    seen=False
    for p in root.rglob('*.py'):
        raw=p.read_text()
        if 'gui-config-path' in raw:seen=True
        if not any(k in raw for k in ('gui-config-path','XDG_DATA_HOME','XDG_CONFIG_HOME','XDG_STATE_HOME')):continue
        tree=ast.parse(raw)
        ix=0
        for node in tree.body:
            if isinstance(node,ast.ImportFrom) and node.module=='__future__' or isinstance(node,ast.Expr) and isinstance(node.value,ast.Constant):
                ix=node.end_lineno
            else:break
        lines=raw.splitlines(True)
        if ix==0:ix=tree.body[0].lineno-1
        lines[ix:ix]=['import os as _profile_os\n','_profile_os.environ.update('+repr({k:str(v) for k,v in dirs.items()})+')\n']
        src=''.join(lines)
        compile(src,str(p),'exec')
        p.write_text(src)
    need(seen,'Installed settings helper layout unknown. Original configuration preserved.')
