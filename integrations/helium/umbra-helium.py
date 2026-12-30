#!/usr/bin/python -IS
"""Optional Umbra browser colour integration. Run as desktop user with python -IS.
install | prepare | check | remove. Requires Noctalia 5.8, Arch sudo and Python 3.11+.
Helium follows Chromium BrowserThemeColor on this host. Umbriel needs no changes.
Noctalia renders and dispatches the colour. Only the fixed writer needs root.
All compatible browser users are affected. No existing policy is migrated.
"""
from pathlib import Path
import os, re, subprocess as sp, sys, time, tomllib

HELPER = r'''#!/usr/bin/python -IS
# Umbra BrowserThemeColor v1
import os, re, sys, tempfile, fcntl, stat
from pathlib import Path
p = Path('/etc/chromium/policies/managed/umbra-helium.json')
if len(sys.argv) != 2 or not re.fullmatch('[a-fA-F0-9]{6}', sys.argv[1]):
    sys.exit('Expected six hex digits')
for d in reversed(p.parents):
    s = d.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid or s.st_mode & 0o022:
        sys.exit('Unsafe policy path')
fd = os.open(p.parent, os.O_DIRECTORY)
fcntl.flock(fd, fcntl.LOCK_EX)
data = '{"BrowserThemeColor":"#' + sys.argv[1].lower() + '"}\n'
if os.path.lexists(p):
    s = p.lstat()
    if not stat.S_ISREG(s.st_mode) or s.st_uid or s.st_mode & 0o022 or s.st_size > 64:
        sys.exit('Unexpected policy file')
    old = p.read_text()
    if old == data:
        sys.exit(0)
    if not re.fullmatch(r'\{"BrowserThemeColor":"#[a-f0-9]{6}"\}\n', old):
        sys.exit('Policy changed externally')
with tempfile.NamedTemporaryFile(dir=p.parent, prefix='.umbra-', delete=False) as t:
    tmp = Path(t.name)
try:
    tmp.write_text(data)
    tmp.chmod(0o644)
    os.replace(tmp, p)
finally:
    tmp.unlink(missing_ok=True)
'''
H = Path('/usr/local/bin/umbra-helium-color')
P = Path('/etc/chromium/policies/managed/umbra-helium.json')
S = Path('/etc/sudoers.d/99-umbra-helium')
C = Path(os.getenv('XDG_CONFIG_HOME') or Path.home()/'.config')/'noctalia'
F = C/'97-umbra-helium.toml'
T = C/'templates/umbra-helium.hex'
O = Path(os.getenv('XDG_CACHE_HOME') or Path.home()/'.cache')/'umbra/helium.hex'
token = '{{ colors.primary.default.hex_stripped }}'
fragment = '''[theme.templates.user.umbra_helium]
input_path = "$XDG_CONFIG_HOME/noctalia/templates/umbra-helium.hex"
output_path = "$XDG_CACHE_HOME/umbra/helium.hex"
post_hook = "/usr/bin/sudo -kn -- /usr/local/bin/umbra-helium-color '{{ colors.primary.default.hex_stripped }}'"
hook_async = false
'''
def require(ok, why):
    if not ok: raise RuntimeError(why)
def run(*a):
    sp.run(a, check=True, timeout=90)
def exists(p): return os.path.lexists(p)
def own(p, text):
    return not p.is_symlink() and p.is_file() and p.read_text()==text
def write(p, data, mode):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x') as out: out.write(data)
    p.chmod(mode)
def conflicts():
    for d in (P.parent,P.parent.parent/'recommended'):
        if d.is_dir():
            for f in d.glob('*.json'):
                if f!=P and 'BrowserThemeColor' in f.read_text():
                    raise RuntimeError('Existing BrowserThemeColor in '+str(f))
def admin(action):
    import stat, tempfile, fcntl
    uid=int(os.environ['SUDO_UID'])
    require(uid>0,'Run from a regular account')
    rule=f'#{uid} ALL=(root) NOPASSWD: NOSETENV: {H} ^[a-fA-F0-9]{{6}}$\n'
    for p in (H,S,P):
        for d in reversed(p.parents):
            if not exists(d): d.mkdir(mode=0o755)
            s=d.lstat()
            require(stat.S_ISDIR(s.st_mode) and not s.st_uid and not s.st_mode&0o022,'Unsafe directory '+str(d))
    fd=os.open(P.parent,os.O_DIRECTORY)
    fcntl.flock(fd,fcntl.LOCK_EX)
    if action=='_remove':
        require(own(H,HELPER) and own(S,rule),'Unexpected installation or account. Leaving files intact.')
        if exists(P):
            require(not P.is_symlink() and P.is_file() and re.fullmatch(r'\{"BrowserThemeColor":"#[a-f0-9]{6}"\}\n',P.read_text()),'Policy changed externally')
        S.unlink()
        H.unlink()
        P.unlink(missing_ok=True)
        return
    conflicts()
    for p in (H,S,P): require(not exists(p),'Already exists: '+str(p))
    run('/usr/bin/visudo','-cq')
    with tempfile.TemporaryDirectory(dir=S.parent,prefix='.umbra-') as tmp:
        a=Path(tmp)/'rule'
        write(a,rule,0o440)
        run('/usr/bin/visudo','-cqf',a)
        try:
            write(H,HELPER,0o755)
            os.replace(a,S)
            run('/usr/bin/visudo','-cq')
        except BaseException:
            S.unlink(missing_ok=True)
            H.unlink(missing_ok=True)
            raise
def root(action):
    run('/usr/bin/sudo','--','/usr/bin/python','-IS',Path(__file__).resolve(),action)
def msg(command): run('noctalia','msg',command)
def check():
    conflicts()
    require(own(F,fragment) and own(T,token+'\n'),'Unexpected Noctalia fragment or template')
    for _ in range(40):
        if O.is_file() and P.is_file():
            color=O.read_text().strip().lower()
            if re.fullmatch('[a-f0-9]{6}',color) and P.read_text()=='{"BrowserThemeColor":"#'+color+'"}\n':
                print('Noctalia and Chromium policy match: #'+color)
                return
        time.sleep(.25)
    raise RuntimeError('No matching rendered colour and policy. Check Noctalia hooks and sudoers.')
def main(action):
    if os.getuid()==0:
        require(action in ('_install','_remove'),'Run without sudo')
        admin(action)
        return
    if action=='check': return check()
    if action=='remove':
        require(own(F,fragment) and own(T,token+'\n'),'Local files changed. Review before removal.')
        root('_remove')
        F.unlink()
        T.unlink()
        if O.is_file() and not O.is_symlink() and re.fullmatch('[a-fA-F0-9]{6}',O.read_text().strip()): O.unlink()
        msg('config-reload')
        print('Removed Umbra browser theme integration.')
        return
    require(action in ('install','prepare'),'Usage: python -IS umbra-helium.py install | prepare | check | remove')
    live = action == 'install'
    tomllib.loads(fragment)
    if own(F,fragment) and own(T,token+'\n'):
        if live: return check()
        raise RuntimeError('Existing integration preserved. Run check after login.')
    for p in (F,T,O,H,P): require(not exists(p),'Already exists: '+str(p))
    conflicts()
    if live: msg('theme-mode-get')
    print('Machine-wide Chromium colour. This account may set six hex digits via sudo without a password.',flush=True)
    root('_install')
    created=[]
    try:
        # -k ignores cached credentials, so the hook must work without interactive sudo.
        for p,data in ((T,token+'\n'),(F,fragment)):
            write(p,data,0o600)
            created.append(p)
        if not live:
            print('Noctalia will render the browser colour at first desktop login.')
            return
        msg('config-reload')
        msg('templates-apply')
        check()
    except BaseException:
        for p in reversed(created): p.unlink(missing_ok=True)
        root('_remove')
        if O.is_file() and not O.is_symlink(): O.unlink()
        if live: msg('config-reload')
        raise
if __name__=='__main__':
    try: main(sys.argv[1] if len(sys.argv)==2 else '')
    except Exception as e: sys.exit('Umbra: '+str(e))
