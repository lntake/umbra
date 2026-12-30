"""Private Noctalia profile from selected settings and reviewed local plugins."""
import runpy,os,subprocess as sp,tomllib,shutil,json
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
    keys=[]
    for k in selected:
        ident=g['PLUGINS'][k]
        name=ident.split('/')[-1]
        if ident not in active:
            print('Skipped inactive:',ident);continue
        roots=[H/'.local/state/noctalia/plugins/materialized/community'/name,H/'.local/share/noctalia/plugins'/name]
        roots=[r for r in roots if (r/'plugin.toml').is_file()]
        if len(roots)!=1:
            print('No unambiguous local copy:',ident);continue
        root=roots[0]
        need(root.resolve()==root and all(not x.is_symlink() and (x.is_file() or x.is_dir()) for x in root.rglob('*')),'Review plugin links')
        meta=tomllib.loads((root/'plugin.toml').read_text())
        version={'keys':'1.7.1','todo':'1.3.0','cat':'1.4.0','notes':'1.4.1','send':'1.5.1','settings':'0.2.1'}[k]
        if meta.get('id')!=ident or meta.get('version')!=version:
            print('Skipped unreviewed version:',ident);continue
        if k=='send':
            api=runpy.run_path(str(Path(__file__).with_name('first_login.py')))
            if api['digest'](root/'controller')!=api['controller_hash']:
                print('Skipped LocalSend Plus: unknown controller source');continue
            paths=[Path(shutil.which('localsend-controller') or '/nonexistent'),H/'.cargo/bin/localsend-controller',H/'.local/bin/localsend-controller']
            if not any(x.is_file() and os.access(x,os.X_OK) for x in paths):
                print('Skipped LocalSend Plus: existing controller required');continue
        shutil.copytree(root,d/'data/noctalia/plugins'/name)
        if k=='settings':
            isolate_settings(d/'data/noctalia/plugins'/name,d)
        keys.append(k)
    if 'settings' in selected:
        if 'settings' in keys:
            print('Open Umbriel Settings → Outputs to arrange monitors and select refresh rates. Use Try before Keep.')
        else:
            print('WARNING: No Umbriel Settings button. Continuing without graphical monitor controls. Check the original session for an active, reviewed Umbriel Settings 0.2.1 copy.')
    if 'keys' in selected and 'keys' not in keys:
        print('WARNING: No Keybinds button. Check the original session for an active Umbriel Keybinds 1.7.1 copy. Super+Shift+K opens the native shortcut list.')
    print('Local plugins:',keys)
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
