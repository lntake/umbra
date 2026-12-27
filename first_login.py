"""UmbraLab first-login checks and one optional LocalSend build."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time
import tomllib

home = Path.home()
state = home/'.local/state/noctalia'
plugin = '0rgl/localsend-plus'
controller_hash = 'b1f7364ddc11169662faf0fb12ba8058bf4c2852163a4402f4be7e0612f82586'

def digest(root):
    h = hashlib.sha256()
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise SystemExit('Unexpected source link')
        if path.is_file():
            h.update(path.relative_to(root).as_posix().encode()+b'\0'+hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()

def wait(check, seconds, message):
    for _ in range(seconds):
        if check():
            return
        time.sleep(1)
    raise SystemExit(message)

def privacy():
    files = [p for d in (state, home/'.local/share/noctalia', home/'.config/noctalia')
             for p in d.rglob('auto_accept.json') if 'localsend-plus' in str(p)]
    if len(files) != 1:
        return False
    for name, value in [('auto_accept','off'), ('visibility','hidden')]:
        try:
            data = json.loads(files[0].with_name(name+'.json').read_text())
        except (FileNotFoundError, ValueError):
            return False
        if data.get('mode') != value or data.get('setting') != value:
            return False
    return True

def daemon():
    for path in Path('/proc').glob('[0-9]*/cmdline'):
        try:
            if path.stat().st_uid != os.getuid():
                continue
            args = path.read_bytes().split(b'\0')
        except OSError:
            continue
        if args[0].split(b'/')[-1] == b'localsend-controller' and b'daemon' in args:
            return all(k in args and args[args.index(k)+1] == v for k,v in
                       [(b'--auto-accept',b'off'),(b'--visibility',b'hidden')])
    return False

unit = 'umbra-localsend-setup.service'
progress = 'journalctl --user -b -u ' + unit

def notify(message):
    # A missing IPC endpoint must never abort setup or obscure the original error.
    print(message, flush=True)
    try:
        sp.run(['noctalia', 'msg', 'notification-show', 'Umbra · LocalSend', message],
               check=True, timeout=3, capture_output=True)
    except (OSError, sp.SubprocessError):
        print('Desktop notification unavailable. Continuing in the journal.', flush=True)

def setup_active():
    try:
        return sp.run(['systemctl', '--user', 'is-active', '--quiet', unit],
                      timeout=3, capture_output=True).returncode == 0
    except (OSError, sp.SubprocessError):
        return False

def build():
    print('Waiting for first login and LocalSend hidden/manual settings (up to 15 minutes).', flush=True)
    wait(privacy, 900, 'Hidden/manual settings pending. Build skipped.')
    roots = list((state/'plugins/materialized').glob('*/localsend-plus/plugin.toml'))
    if len(roots) != 1:
        raise SystemExit('Expected one LocalSend source')
    meta = tomllib.loads(roots[0].read_text())
    src = roots[0].parent/'controller'
    if (meta.get('id') != plugin or meta.get('version') != '1.5.1'
            or digest(src) != controller_hash or not privacy()):
        raise SystemExit('LocalSend source or settings changed. Review before building.')
    if (home/'.cargo/bin/localsend-controller').exists():
        raise SystemExit('Existing controller preserved')
    notify('Building the controller in the background. This can take several minutes. Stay signed in and keep using the desktop.')
    if not privacy():
        raise SystemExit('LocalSend settings changed before compilation. Build skipped.')
    started = time.monotonic()
    sp.run(['systemd-run','--user','--wait','--pipe','--collect','--setenv=CARGO_BUILD_JOBS=2',
            '/usr/bin/sh',str(src/'update.sh')],check=True)
    print(f'Build finished in {time.monotonic()-started:.1f}s. Checking controller startup.', flush=True)
    wait(daemon,60,'Controller startup unconfirmed')
    if not privacy():
        raise SystemExit('LocalSend settings changed during setup. Check visibility and automatic acceptance.')
    print('PASS LocalSend controller hidden, automatic acceptance off')

def setup():
    try:
        build()
    except (OSError, ValueError, SystemExit, sp.SubprocessError):
        notify('Setup incomplete. Check ' + progress)
        raise
    notify('Controller ready. Visibility is hidden and automatic acceptance is off.')

def values(key):
    raw = sp.check_output(['noctalia','msg','config-get',key],text=True,timeout=10).strip()
    try:
        return tomllib.loads('v='+raw)['v']
    except ValueError:
        return re.split(r'[\s,]+',raw)

def verify(config, enabled):
    recommended={'0rz0rz0rz/umbriel-settings':('Umbriel Settings','umbra_settings'),
                 'soul/umbriel-keybinds':('Umbriel Keybinds','umbra_keys')}
    missing=set(enabled)-set(values('plugins.enabled')) if enabled else set()
    absent=set()
    for ident,(label,widget) in recommended.items():
        if ident in missing:
            print(f'WARNING: {label} missing. Check Noctalia Plugins.',file=sys.stderr)
            missing.remove(ident)
            enabled=[k for k in enabled if k!=ident]
            absent.add(widget)
    if 'bar' in config:
        for part in ('start','center','end'):
            actual = values('bar.default.'+part)
            expected=config['bar']['default'][part]
            expected=[k for k in expected if k not in absent or k in actual]
            if actual != expected:
                raise SystemExit(f'Unexpected bar {part} {actual}')
            print(part, actual)
    if enabled:
        if missing:
            raise SystemExit('Missing plugins '+str(sorted(missing)))
        print('Enabled',enabled)
    if plugin in enabled:
        if not (privacy() and daemon()) and setup_active():
            print('LocalSend setup is still running. Follow progress with ' + progress + ' -f', flush=True)
        wait(lambda: privacy() and daemon(), 30,
             'LocalSend startup unconfirmed. Check ' + progress + ' and rerun verification after setup.')
    print('PASS session configuration')

if __name__ == '__main__':
    path = home/'.config/noctalia/96-umbra-desktop.toml'
    config = tomllib.loads(path.read_text()) if path.exists() else {}
    enabled = config.get('plugins',{}).get('enabled',[])
    if sys.argv[1:] == ['--build'] and plugin in enabled:
        setup()
    elif len(sys.argv) == 1:
        if not path.is_file():
            raise SystemExit('No guided bar configuration to verify. Minimal uses the native bar.')
        verify(config,enabled)
    else:
        raise SystemExit('LocalSend was not selected or invalid command')
