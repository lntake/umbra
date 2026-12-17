#!/usr/bin/env python3
"""Per-launch Omasnap 1.27 capture adapter for Umbriel. No global PATH changes."""
import json, os, subprocess as sp, sys, shutil
from pathlib import Path

def query(name):
    return json.loads(sp.check_output(['umbriel',name,'--json'],timeout=2))

def workspace(value):
    name=str(value)
    tail=name.rsplit('-',1)[-1]
    return dict(id=int(tail) if tail.isdecimal() else 1,name=name)

def monitors(data):
    result=[]
    for i,o in enumerate(data):
        if not o['enabled'] or not o.get('powered',True): continue
        if o['transform']!='normal': raise ValueError('Rotated outputs unsupported')
        m=next(m for m in o['modes'] if m['current'])
        a=o.get('usable_area')
        pos=o['position']
        size=o['logical_size']
        reserved=[0]*4
        if a:
            left,top=a['x']-pos['x'],a['y']-pos['y']
            reserved=[left,top,size['width']-left-a['width'],size['height']-top-a['height']]
        result.append(dict(id=i,name=o['name'],description=o['description'],
            x=o['position']['x'],y=o['position']['y'],width=m['width'],height=m['height'],
            refreshRate=m['refresh_mhz']/1000,scale=o['scale'],transform=0,
            focused=o['focused'],disabled=False,dpmsStatus=True,reserved=reserved,
            activeWorkspace=workspace(o['active_workspace']),specialWorkspace=dict(id=0,name='')))
    if not any(o['focused'] for o in result): raise ValueError('No focused output')
    return result

def clients(outputs,windows):
    byname={o['name']:o for o in outputs}
    result=[]
    for i,w in enumerate(windows):
        o=byname.get(w['output'])
        if not o or not w['visible'] or w['minimized'] or w.get('tab_hidden'): continue
        app=w.get('app_id') or ''
        result.append(dict(address='0x'+str(w['id']).encode().hex(),pid=w.get('pid') or 0,monitor=o['id'],
            mapped=True,hidden=False,at=[w['x'],w['y']],size=[w['w'],w['h']],
            workspace=o['activeWorkspace'],floating=w['floating'],pinned=w.get('pinned',False),fullscreen=int(w['fullscreen']),
            focusHistoryID=0 if w['focused'] else i+1,initialClass=app,
            title=w.get('title') or '',**{'class':app}))
    return result

def main():
    name=Path(sys.argv[0]).name
    args=sys.argv[1:]
    if name=='omarchy-notification-send':
        if args and '--action' not in args and '--exec' not in args and shutil.which('notify-send'):
            return sp.call(['notify-send','-a','Omasnap','-t','4500','--','Omasnap',args[-1]])
        print('Omasnap:',*args,file=sys.stderr)
        return 0
    if name=='hyprctl':
        cmd=next((x for x in args if x!='-j'),'')
        # Only the static pin rule is handled. Never evaluate incoming Lua.
        if cmd=='eval' and len(args)==2 and args[1].startswith('hl.window_rule({ name = "omasnap-pins",') and '^omasnap-pin [0-9]+$' in args[1]:
            print('ok')
            return 0
        if cmd=='--batch' and len(args)==2:
            parts=args[1].split('; ')
            props=['border_size','rounding','no_shadow','no_blur','no_follow_mouse']
            if len(parts)==5 and all(v.startswith('dispatch hl.dsp.window.set_prop({ prop = "'+k+'"') for k,v in zip(props,parts)):
                print(*['ok']*5,sep=chr(10))
                return 0
        if cmd in ('dispatch','cursorpos','--batch','eval'):
            print('Omasnap adapter: unsupported',cmd,args[1][:220] if cmd=='dispatch' and len(args)>1 else '',file=sys.stderr)
            return 1
        if cmd not in ('monitors','clients','activewindow'): return 1
        outputs=monitors(query('outputs'))
        result=outputs
        if cmd!='monitors':
            result=clients(outputs,query('windows'))
            if cmd=='activewindow':
                result=next((w for w in result if w['focusHistoryID']==0),{})
        print(json.dumps(result))
        return 0
    d=str(Path(__file__).resolve().parent/'compat')
    for tool in ('hyprctl','omarchy-notification-send'):
        if not os.access(Path(d)/tool,os.X_OK):
            sys.exit('Missing persistent helper: '+tool)
    env=dict(os.environ,PATH=d+os.pathsep+os.environ['PATH'])
    if args==['--check']:
        for cmd in ('monitors','clients'):
            data=json.loads(sp.check_output(['hyprctl',cmd,'-j'],env=env))
            if cmd=='monitors':
                for m in data: print(m['name'],m['x'],m['y'],m['refreshRate'],'focused' if m['focused'] else '')
            else: print(len(data),'visible windows')
        return 0
    return sp.call(['/usr/bin/omasnap',*args],env=env)

if __name__=='__main__': sys.exit(main())
