import os,json,re,tomllib,runpy,shutil,subprocess as sp
from pathlib import Path
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
need=check
def wheel(binding,main):
    raw=[binding,main]
    docs=[tomllib.loads(x) for x in raw]
    keys=[d.get('keybinds',{}) for d in docs]
    need(set(docs[0])=={'keybinds'},'Unexpected bindings file')
    def norm(k):return tuple(sorted(k.lower().replace('super','mod').split('+')))
    def hits(k):return [(i,x) for i,t in enumerate(keys) for x in t if norm(x)==norm(k)]
    def action(v):return v.get('action') if isinstance(v,dict) else v
    def assign(k,act):
        found=hits(k)
        if not found:
            raw[0]+='\n"'+k+'" = "'+act+'"\n'
            keys[0][k]=act
        for i,x in found:
            v=keys[i][x]
            a=action(v)
            if a==act:continue
            need(a in ('workspace-previous','workspace-next','window-focus-left','window-focus-right'),'Preserved custom binding '+x)
            expected=tomllib.loads(raw[i])
            expected['keybinds'][x]=dict(v,action=act) if isinstance(v,dict) else act
            matches=[]
            for m in re.finditer(r"""(['"])("""+re.escape(a)+r""")\1""",raw[i]):
                candidate=raw[i][:m.start(2)]+act+raw[i][m.end(2):]
                if tomllib.loads(candidate)==expected:matches.append(candidate)
            need(len(matches)==1,'Cannot safely edit '+x)
            raw[i]=matches[0]
            keys[i][x]=expected['keybinds'][x]
            print(('bindings.toml','config.toml')[i],x,a,'->',act)
    for i,t in enumerate(keys):
        print(('bindings.toml','config.toml')[i],'wheel shortcuts:',[k for k in t if 'wheel' in k.lower()])
    used=set()
    for prefix,kind,acts in [('', 'windows',('window-focus-left','window-focus-right')),('Shift+','workspaces',('workspace-previous','workspace-next'))]:
        for mod in (prefix,'Alt+','Ctrl+Shift+','Alt+Shift+'):
            pair=['Mod+'+mod+'Wheel'+d for d in ('Up','Down')]
            if mod!=prefix and any(action(keys[i][x])!=act for k,act in zip(pair,acts) for i,x in hits(k)):continue
            if all(action(keys[i][x]) in (act,'workspace-next','workspace-previous','window-focus-left','window-focus-right') for k,act in zip(pair,acts) for i,x in hits(k)) and not any(norm(k) in used for k in pair):
                for k,act in zip(pair,acts):
                    assign(k,act)
                    used.add(norm(k))
                print(kind,'Super+'+mod+'Wheel')
                break
        else:raise RuntimeError('No free wheel pair for '+kind)
    need([tomllib.loads(x) for x in raw]==docs,'Unexpected binding change')
    return [x.encode() for x in raw]
def borders(raw):
    table=''
    found=[]
    def sub(m):
        key=m[1].strip().split('=')[0].strip().strip('"').strip("'")
        path=(table+'.'+key).strip('.')
        if 'border' not in path:return m[0]
        if path.endswith(('.focused','_focused','.active','_active')):role='primary'
        elif path.endswith(('.unfocused','_unfocused','.inactive','_inactive')):role='outline_variant'
        else:return m[0]
        found.append(path)
        return m[1]+'{{ colors.'+role+'.default.hex }}'+m[2]+m[3]
    lines=[]
    for l in raw.splitlines(True):
        if l.strip().startswith('['):table=l.strip().split(']')[0].strip('[')
        lines.append(re.sub(r"""^(\s*[\w.\-"']+\s*=\s*["'])#[a-fA-F0-9]{6}([a-fA-F0-9]{0,2})(["'])""",sub,l))
    print('Border keys:',found)
    check(any(x.endswith(('.focused','_focused','.active','_active')) for x in found),'Unrecognized focused border. Original preserved.')
    return ''.join(lines)
def template(app,base):
    def token(t):return '{{ colors.terminal_'+t+'.default.hex }}'
    names='black red green yellow blue magenta cyan white'.split()
    if app=='alacritty':
        lines=['[general]','live_config_reload = true','import = '+json.dumps([str(base)] if base else []),'[colors.primary]']
        for k in ['foreground','background']:lines.append(k+' = "'+token(k)+'"')
        for group in ('normal','bright'):
            lines.append('[colors.'+group+']')
            for k in names:lines.append(k+' = "'+token(group+'_'+k)+'"')
        lines+=['[colors.cursor]','cursor = "'+token('cursor')+'"','text = "'+token('cursor_text')+'"']
    else:
        lines=['include '+str(base)] if base else []
        lines+=[k+' '+token(k) for k in ('foreground','background','cursor')]
        for i,k in enumerate(names*2):lines.append('color'+str(i)+' '+token(('normal_' if i<8 else 'bright_')+k))
    return '\n'.join(lines)+'\n'
def binding(U,B,A):
    hits=[]
    for p in (U/'config.toml',B):
        raw=p.read_text()
        for k,v in tomllib.loads(raw).get('keybinds',{}).items():
            if k.lower().replace('super','mod').replace('enter','return')=='mod+return':
                a=v['action'] if isinstance(v,dict) else v
                hits.append((p,k,a))
    check(len(hits)==1,'Expected one Super+Enter shortcut')
    p,k,a=hits[0]
    m=re.fullmatch(r'spawn\s+(?:/usr/bin/)?(alacritty|kitty)(\s+#.*)?',a)
    check(m,'Custom Super+Enter command preserved. Need its terminal invocation.')
    app=m[1]
    raw=p.read_text()
    want=tomllib.loads(raw)
    v=want['keybinds'][k]
    action='spawn '+app+(' --config-file ' if app=='alacritty' else ' --config ')+str(A)+(m[2] or '')
    if isinstance(v,dict):v['action']=action
    else:want['keybinds'][k]=action
    choices=[]
    for x in re.finditer(re.escape(a),raw):
        data=raw[:x.start()]+action+raw[x.end():]
        if tomllib.loads(data)==want:choices.append(data)
    check(len(choices)==1,'Could not isolate terminal binding')
    return app,p,raw.encode(),choices[0].encode()

def stage(d,root,home,browser):
    u=d/'config/umbriel'
    n=d/'config/noctalia'
    c=u/'config.toml'
    b=u/'bindings.toml'
    if not b.exists():b=u/('bindings/personal.toml' if (u/'bindings/personal.toml').is_file() else 'bindings/standard.toml')
    keys,conf=wheel(b.read_text(),c.read_text())
    b.write_bytes(keys)
    c.write_bytes(conf)
    t=d/'terminal-theme'
    a=t/'palette.toml'
    frag='[dock]\nreserve_space = false\n'
    def add(key,src,dest):
        return f'\n[theme.templates.user.umbra_{key}]\ninput_path = {json.dumps(str(src))}\noutput_path = {json.dumps(str(dest))}\n'
    try:app,p,old,new=binding(u,b,a)
    except RuntimeError as err:print('Terminal preserved:',err)
    else:
        t.mkdir()
        bases=[home/'.config/alacritty/alacritty.toml',home/'.config/alacritty.toml',home/'.alacritty.toml'] if app=='alacritty' else [home/'.config/kitty/kitty.conf']
        base=next((x for x in bases if x.is_file()),None)
        (t/'source').write_text(template(app,base))
        a.write_text(('' if not base else '[general]\nimport = '+json.dumps([str(base)])+'\n') if app=='alacritty' else ('include '+str(base) if base else ''))
        p.write_bytes(new)
        frag+=add('terminal',t/'source',a)
    q=u/'noctalia.toml'
    if 'noctalia.toml' in tomllib.loads(c.read_text()).get('include',{}).get('optional',{}).get('files',[]):
        raw=q.read_text() if q.exists() else '[colors.border]\nfocused = "#d0bcffff"\nunfocused = "#888888ff"\n'
        check('{{' not in raw and '{%' not in raw,'Unexpected embedded template')
        try:src=borders(raw)
        except RuntimeError as e:print('Border theme preserved:',e)
        else:
            (d/'border.in').write_text(src)
            frag+=add('borders',d/'border.in',q)
    (n/'zzz-umbra-theme.toml').write_text(frag)
    if browser:
        r=d/'browser-accent';r.mkdir()
        script=r/'sync.py'
        shutil.copyfile(root/'session_browser.py',script)
        api=runpy.run_path(str(script))
        (r/'input').write_text('{{ colors.primary.default.hex }}\n')
        api['G'].write_text(api['fragment']())
    for path in n.glob('*.toml'):tomllib.loads(path.read_text())
    env=dict(os.environ,**{'NOCTALIA_'+k.upper()+'_HOME':str(d/k) for k in ('config','data','state')})
    sp.run(['noctalia','config','validate',n],env=env,check=True,timeout=25)

def verify(d,root):
    def get(key):return sp.check_output(['noctalia','msg','config-get',key],text=True,timeout=8).strip()
    check(get('dock.reserve_space')=='false','Dock is reserving space')
    print('PASS dock overlay setting')
    lock=get('lockscreen.wallpaper')
    print('Lockscreen wallpaper:', 'inherit' if lock in ('','""',"''") else 'override')
    u=d/'config/umbriel'
    for f in (u/'config.toml',u/'bindings.toml',u/'bindings/standard.toml',u/'bindings/personal.toml'):
        if not f.exists():continue
        for key,v in tomllib.loads(f.read_text()).get('keybinds',{}).items():
            if 'wheel' in key.lower():
                a=v.get('action') if isinstance(v,dict) else v
                print(key,a if a.startswith(('window-focus','workspace-','zoom-')) else 'custom')
    a=d/'terminal-theme/palette.toml'
    if a.exists():
        check(a.read_text().count('#')>=18 and '{{' not in a.read_text(),'Terminal palette not rendered yet')
        print('PASS terminal palette rendered')
    if (d/'border.in').exists():
        q=(u/'noctalia.toml').read_text()
        print('Border colours:',tomllib.loads(q).get('colors',{}).get('border',{}))
    if (d/'browser-accent/sync.py').exists():
        sp.run([os.sys.executable,'-IB',d/'browser-accent/sync.py','status'],check=True)
    enabled=tomllib.loads((d/'config/noctalia/config.toml').read_text())['plugins']['enabled']
    extension=d/'config/noctalia/zzzz-umbra-tray.toml'
    if extension.exists():enabled=tomllib.loads(extension.read_text()).get('plugins',{}).get('enabled',enabled)
    print('Tray drawer:',get('widget.tray.drawer'))
    if '0rz0rz0rz/umbriel-settings' in enabled:
        selected=d/'settings-data/umbriel-settings/gui-config-path'
        check(selected.read_text().strip()==str(u/'config.toml'),'Unexpected Settings target')
        print('Settings selection:',selected.read_text().strip())
    if 'soul/umbriel-keybinds' in enabled:
        prefs=tomllib.loads((d/'config/noctalia/config.toml').read_text())['plugin_settings']['soul/umbriel-keybinds']
        check(prefs.get('scan_includes') is True and prefs.get('config_path')==str(u/'config.toml'),'Check Keybinds include scanning and private config path')
        print('Keybinds configured to scan:',prefs['config_path'])
    print('Configured plugins:',enabled)
    if '0rgl/localsend-plus' in enabled:
        api=runpy.run_path(str(root/'first_login.py'))
        check(api['daemon'](),'LocalSend hidden/off daemon flags not confirmed')
        print('PASS LocalSend controller flags')
