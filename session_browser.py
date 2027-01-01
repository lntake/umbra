import os,sys,subprocess as sp,json,re,time
from pathlib import Path
H=Path.home()
P=Path(__file__).resolve().parents[1]
U=P/'config/umbriel'
N=P/'config/noctalia'
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def cmd(*a):return sp.check_output(a,text=True,timeout=15).strip()
def guard():
    check(P.resolve()==P and P.stat().st_uid==os.getuid() and os.getuid()!=0,'Check profile')
    pid=cmd('systemctl','--user','show','umbriel.service','-p','MainPID','--value')
    check(os.fsencode(U/'config.toml') in (Path('/proc')/pid/'cmdline').read_bytes().split(b'\0'),'Select the matching Umbra profile')
    roots=[]
    for p in Path('/proc').glob('[0-9]*'):
        try:
            if p.stat().st_uid==os.getuid() and (p/'comm').read_text().strip()=='noctalia':
                env=(p/'environ').read_bytes().split(b'\0')
                roots.append(all(os.fsencode('NOCTALIA_'+k.upper()+'_HOME='+str(P/k)) in env for k in ('config','data','state')))
        except (FileNotFoundError,ProcessLookupError):pass
    check(roots==[True],"Cannot confirm private Noctalia")
import signal,fcntl
R=P/'browser-accent'
S=R/'sync.py'
O=R/'primary.hex'
B=R/'restore.json'
G=N/'zzz-umbra-browser.toml'
def browser_paths(home):
    # Reuse the installed colour writer and its matching local refresh hook.
    missing=Path('/nonexistent/disabled-browser-hook')
    suffix='-theme-set-browser-policy'
    writers=[x for x in Path('/usr/bin').glob('*'+suffix) if x.is_file() and x.stat().st_uid==0 and not x.stat().st_mode&0o022]
    if len(writers)!=1:return missing,missing
    writer=writers[0]
    prefix=writer.name[:-len(suffix)]
    if not re.fullmatch('[a-zA-Z0-9_-]+',prefix):return missing,missing
    script=home/'.local/libexec/umbra/helium-browser'
    if script.is_file():return writer,script
    # Keep the existing external refresh hook working during migration.
    script=home/'Projects'/(prefix+'-cachyos')/'config'/prefix/'hooks/theme-set.d/helium-browser'
    return writer,script
writer,refresh_hook=browser_paths(H)
J=Path('/etc/chromium/policies/managed/color.json')

UNIT=P.name+'-browser-accent.service'
def rgb(x):
    v=x.strip().lower().removeprefix('#')
    check(re.fullmatch('[a-f0-9]{6}',v),'Invalid browser colour')
    return v
def current():return rgb(json.loads(J.read_text())['BrowserThemeColor'])
def change(v):
    sp.run([writer,rgb(v)],check=True,timeout=6,stdin=sp.DEVNULL)
    check(current()==v,'Policy update not confirmed')
    try:sp.run(['/usr/bin/bash',refresh_hook],timeout=5,check=True,stdin=sp.DEVNULL)
    except Exception as e:print('Browser refresh hook:',e,flush=True)
def sync(undo=False):
    with (R/'lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        if not undo:guard()
        now=current()
        saved=json.loads(B.read_text()) if B.exists() else None
        if saved and now!=saved['last']:
            print('External policy change preserved',flush=True)
            if undo:B.unlink()
            return
        if undo:
            if saved:
                if now!=saved['original']:change(saved['original'])
                B.unlink()
            return
        v=rgb(O.read_text())
        if v==now:return
        original=saved['original'] if saved else now
        tmp=R/'restore.tmp'
        tmp.write_text(json.dumps(dict(original=original,last=v)))
        os.replace(tmp,B)
        try:change(v)
        except Exception:
            if current()==now:
                if saved:B.write_text(json.dumps(saved))
                else:B.unlink()
            raise
        print('Browser policy #'+v,flush=True)
def watch():
    import threading
    stop=threading.Event()
    signal.signal(signal.SIGTERM,lambda *_:stop.set())
    try:
        guard()
        (R/'ready').write_text(str(os.getpid()))
        stop.wait()
    finally:
        (R/'ready').unlink(missing_ok=True)
        sync(True)
def owned():
    p=cmd('systemctl','--user','show',UNIT,'-p','MainPID','--value')
    if p=='0':return False
    check(p.isdigit() and os.fsencode(S) in (Path('/proc')/p/'cmdline').read_bytes().split(b'\0'),'Foreign service')
    return (R/'ready').exists() and (R/'ready').read_text()==p
def apply():
    guard()
    with (R/'start.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        if not G.is_file():return
        guard()
        if not owned():
            sp.run(['systemd-run','--user','--collect','--unit='+UNIT,'--property=PartOf=umbriel.service','--property=After=umbriel.service','--property=TimeoutStopSec=30s','/usr/bin/python','-IB',S,'watch'],check=True,timeout=10)
            for _ in range(40):
                time.sleep(.1)
                if owned():break
            else:raise RuntimeError('No browser restoration service')
        check(owned(),'Service unavailable')
        sync()
def fragment():
    return ('[theme.templates.user.umbra_browser]\ninput_path = '+json.dumps(str(R/'input'))+'\noutput_path = '+json.dumps(str(O))+'\npost_hook = '+json.dumps('/usr/bin/python -IB '+str(S)+' apply')+'\nhook_async = true\n')

def available():
    try:
        current()
        return writer.is_file() and writer.stat().st_uid==0 and not writer.stat().st_mode&0o022 and refresh_hook.is_file() and J.is_file()
    except Exception:return False

if __name__=='__main__':
    os.umask(0o077)
    for p in (G,R,S,B,O):check(p.resolve()==p,'Unexpected link')
    if sys.argv[1:]==['watch']:watch()
    elif sys.argv[1:]==['login']:
        for _ in range(60):
            try:
                guard()
                if O.is_file() and G.read_text()==fragment():break
            except (RuntimeError,OSError,sp.SubprocessError):pass
            time.sleep(.5)
        else:sys.exit('Private browser theme unavailable')
        apply()
    elif sys.argv[1:]==['apply'] and G.is_file() and G.read_text()==fragment():apply()
    elif sys.argv[1:]==['status']:
        guard()
        check(owned() and current()==rgb(O.read_text()),'Browser colour or restoration service mismatch')
        print('Browser policy matches private primary',current())
    elif sys.argv[1:]==['restore']:
        check(not owned(),'Log out of this session before recovery')
        sync(True)
    else:sys.exit('Unknown browser action')
