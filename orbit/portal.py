"""Umbra Orbit integration. Legacy and portable desktop support."""
from pathlib import Path
import os,sys,subprocess as sp,fcntl,json,re,hashlib,time,tomllib,shutil
home=Path.home()
base=Path(__file__).resolve().parent
repo=base.parent
cfg=Path(os.getenv('XDG_CONFIG_HOME') or home/'.config')
legacy_dir=home/'.local/libexec/umbra-legacy-orbit'
ctl=home/'.local/bin/orbit-wallpaper-control'
unit='orbit-wallpaper-engine.service'
color=cfg/'noctalia/umbra-accent.hex'
state=home/'.local/state/umbra-orbit'
state.mkdir(parents=True,exist_ok=True)
def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def run(*a):
    if a[:3] != ('noctalia', 'msg', 'wallpaper-get'):
        return sp.check_output(a,text=True,timeout=90).strip()
    # Read-only IPC can briefly fail while Noctalia starts. Never replay a write.
    for attempt in range(4):
        try:
            return sp.check_output(a, text=True, timeout=5, stderr=sp.PIPE).strip()
        except sp.CalledProcessError as error:
            reason = (error.stderr or '').strip()
            transient = ('Resource temporarily unavailable' in reason or
                         'noctalia is not running' in reason)
            if not transient or attempt == 3:
                print(reason, file=sys.stderr)
                raise
        except sp.TimeoutExpired:
            if attempt == 3:
                raise
        print(f'Noctalia wallpaper read pending, retry {attempt+1}/3', file=sys.stderr)
        time.sleep(0.5 * 2**attempt)
def lock(name, *, wait=False):
    f=(state/name).open('a')
    try:
        fcntl.flock(f,fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        raise
    return f
def session():
    return 'umbriel' in os.getenv('XDG_CURRENT_DESKTOP','').lower().split(':')
def helium(restore=False):
    if not restore and not session(): return
    import runpy
    browser = runpy.run_path(str(repo/'session_browser.py'))
    existing = browser['current']
    with lock('browser.lock'):
        old=state/'original.hex'
        current=existing()
        value=browser["rgb"]((old if restore else color).read_text())
        if not old.exists(): old.write_text(current)
        if current==value: return
        run(browser['writer'],value)
        require(existing()==value,'Check Helium policy helper')
        run('/usr/bin/bash',browser['refresh_hook'])
import random, tempfile
def api(*args):
    p=sp.run([ctl,*args],text=True,capture_output=True,timeout=120)
    try: data=json.loads(p.stdout)
    except ValueError: raise RuntimeError(p.stderr or p.stdout or 'Orbit did not return JSON')
    if p.returncode or not data.get('ok'):
        raise RuntimeError(str(data.get('error',data)))
    return data

def installed():
    names=api('shader','list-installed','--json')['shaders']
    require(all(isinstance(n,str) and Path(n).name==n and n.endswith('.frag') for n in names),'Unexpected shader list')
    return list(dict.fromkeys(['wave.frag']+sorted(names,key=str.casefold)))

def rotation(names):
    path=base/'favorites.txt'
    if not path.exists(): return names
    entries=[s.strip() for s in path.read_text().splitlines() if s.strip() and not s.strip().startswith('#')]
    return [s for s in dict.fromkeys(entries) if s in names]

def show():
    names=installed()
    active=rotation(names)
    print('Rotation (+), excluded (-)')
    for n in names: print('+' if n in active else '-',n)
    print('Order:',', '.join(active))

def cycle(step):
    with lock('cycle.lock'):
        require(not static_record.exists(), 'Resume animation first')
        names=installed()
        choices=rotation(names)
        d=api('config','get','--json')
        require(not d.get('pending_changes'),'Finish pending changes in Orbit settings first')
        key='ORBIT_WALLPAPER_SHADER'
        current=d['settings'][key]['value'] or 'wave.frag'
        if step is None:
            require(len(sys.argv)==3,'Usage: portal.py use wave.frag')
            selected=sys.argv[2]
            require(selected in names,'Unknown local shader: '+selected)
        else:
            require(len(choices)>=2,'Choose at least two shaders in orbit/favorites.txt')
            if step==0: selected=random.choice([n for n in choices if n!=current])
            elif current in choices: selected=choices[(choices.index(current)+step)%len(choices)]
            else: selected=choices[0 if step>0 else -1]
        print(current,'->',selected,flush=True)
        if current==selected: return
        staged=api('config','set',key,selected)
        require(staged.get('pending_changes')==[key],'Check pending settings in Orbit before applying')
        api('config','apply')
        status=api('status','--json')
        require(status['shader']['active']==selected and status['readiness']=='ready',str(status))
        print('Orbit ready:',selected)

FPS = 'ORBIT_WALLPAPER_TARGET_FPS'

def renderer_id():
    value = run('systemctl', '--user', 'show', unit, '-p', 'InvocationID', '--value')
    require(re.fullmatch('[0-9a-f]{32}', value) and int(value, 16), 'No renderer invocation')
    return value

def fps_snapshot():
    config = api('config', 'get', '--json')
    require(config.get('pending_changes') == [], 'Expected an empty pending_changes list')
    status = api('status', '--json')
    shader = status['shader']['active']
    require(status['readiness'] == 'ready' and isinstance(shader, str) and shader,
            'Orbit is not ready or has no active shader')
    return config['settings'][FPS]['value'], shader

def fps_notify(message):
    try:
        if shutil.which('notify-send'):
            sp.run(['notify-send', '-t', '2500', 'Umbra · Orbit', message], timeout=3)
    except (OSError, sp.TimeoutExpired):
        pass

def fps(action):
    cycling = action == 'cycle'
    with lock('cycle.lock'):
        require(not static_record.exists(), 'Resume animation first')
        before = renderer_id()
        original, shader = fps_snapshot()
        require(before == renderer_id(), 'Renderer changed during inspection')
        print('Configured FPS', original, 'active shader', shader, 'invocation', before, flush=True)
        if action == 'status':
            return
        require(action in ('30', '60', 'cycle'), 'Use fps status, fps cycle, fps 30 or fps 60')
        require(float(original) in (30, 60), 'Prototype only supports 30 and 60 FPS')
        if cycling:
            action = '30' if float(original) == 60 else '60'
        if float(original) == int(action):
            return
        record = state / f'fps-{time.time_ns()}.json'
        with record.open('x') as out:
            json.dump(dict(original=original, target=action, shader=shader, invocation=before), out)
            out.flush()
            os.fsync(out.fileno())
        print('Recovery record', record, flush=True)
        require(fps_snapshot() == (original, shader) and renderer_id() == before,
                'Orbit changed before staging')
        staged = api('config', 'set', FPS, action)
        require(staged.get('pending_changes') == [FPS], 'Inspect staged Orbit settings')
        pending = api('config', 'get', '--json')
        require(pending.get('pending_changes') == [FPS], 'Pending keys changed. Apply cancelled')
        api('config', 'apply')
        deadline = time.monotonic() + 75
        while True:
            try:
                after = renderer_id()
                require(after != before, 'Waiting for Orbit to restart')
                current, active = fps_snapshot()
                require(renderer_id() == after, 'Renderer changed during verification')
                break
            except (RuntimeError, sp.CalledProcessError) as error:
                if time.monotonic() >= deadline:
                    raise RuntimeError(f'Verification failed. Inspect Orbit settings. {error}') from error
                time.sleep(0.5)
        require(active == shader and float(current) == int(action),
                f'Unexpected shader or FPS after apply: {active}, {current}')
        print('Orbit ready', active, 'configured FPS', current)

    if cycling:
        fps_notify(f'Wallpaper target — {action} FPS')

def alacritty():
    path=cfg/'alacritty/alacritty.toml'
    require(path.is_file() and not path.is_symlink(),'Check Alacritty config path')
    src=path.read_text()
    doc=tomllib.loads(src)
    imports=doc.get('general',{}).get('import',doc.get('import',[]))
    for entry in imports:
        theme=Path(os.path.expandvars(entry)).expanduser()
        if not theme.is_absolute(): theme=path.parent/theme
        if 'noctalia' in str(theme).lower() and theme.is_file():
            colors=tomllib.loads(theme.read_text()).get('colors',{})
            if all(colors.get(k) for k in ('primary','normal','bright')): break
    else: raise RuntimeError('No complete Noctalia import yet. Check Settings > Templates > Alacritty. No change made.')
    new=re.sub(r'(?ms)^\[colors\.(?:primary|normal|bright)\][^\n]*\n.*?(?=^\[|\Z)','',src)
    expected=tomllib.loads(src)
    for k in ('primary','normal','bright'): expected['colors'].pop(k,None)
    require(tomllib.loads(new)==expected,'Unexpected change. No edits made.')
    if new==src: return print('No hardcoded palette remains')
    backup=state/('alacritty-'+str(time.time_ns())+'.toml')
    shutil.copy2(path,backup)
    print('Backup:',backup)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as t: t.write(new.encode())
    os.replace(t.name,path)

static_record = state / 'static.json'
INITIAL_COLOR = 'color:#241738'


def cold_wallpaper():
    # A fresh guided desktop has no Orbit PNG until its first animated login.
    if native_surface() and run('noctalia', 'msg', 'wallpaper-get').lower() == INITIAL_COLOR:
        return INITIAL_COLOR
    return wallpaper()


def global_wallpaper():
    value = run('noctalia', 'msg', 'config-get', 'wallpaper.enabled')
    require(value in ('true', 'false'), 'Unknown wallpaper state')
    return value == 'true'

surface_hook = cfg/'systemd/user'/f'{unit}.d'/'98-umbra-surfaces.conf'
surface_file = cfg/'noctalia/98-umbra-orbit-surface.toml'


def native_surface():
    return (surface_hook.is_symlink() and
            surface_hook.resolve() == base/'98-umbra-surfaces.conf')


def owned_surface():
    require(not surface_file.is_symlink(), 'Refusing symlink at Orbit surface path')
    if not surface_file.exists():
        return None
    data = surface_file.read_text()
    match = re.fullmatch(r'# Umbra Orbit surface\n\[wallpaper\.monitor\."([A-Za-z0-9_.-]+)"\]\nenabled = false\n', data)
    require(match, f'Unexpected file at {surface_file}. Inspect before continuing.')
    return match[1]


def release_surface():
    if owned_surface():
        surface_file.unlink()
        run('noctalia', 'msg', 'config-reload')


def mapped(connector, namespace):
    return any(row.split() == ['background', namespace, connector, 'yes']
               for row in run('umbriel', 'layers').splitlines())


def take_surface():
    names = portable_outputs()
    require(len(names) == 1, 'Native Orbit mode requires one output')
    name = names[0]
    # Renderer readiness can precede the compositor mapping the first frame.
    login_wait(lambda: mapped(name, 'orbit-wallpaper-engine'),
               f'Orbit background on {name}', seconds=3)
    require(wallpaper() == run('noctalia', 'msg', 'wallpaper-get', name),
            'Default and connector snapshots differ')
    current = owned_surface()
    require(current in (None, name), 'Output changed. Restore static mode first.')
    try:
        if not current:
            data = f'# Umbra Orbit surface\n[wallpaper.monitor."{name}"]\nenabled = false\n'
            with tempfile.TemporaryDirectory(dir=surface_file.parent) as folder:
                src = Path(folder)/'surface'
                src.write_text(data)
                os.link(src, surface_file)
            run('noctalia', 'msg', 'config-reload')
        require(run('noctalia', 'msg', 'config-get', f'wallpaper.monitor.{name}.enabled') == 'false',
                'Noctalia did not accept the monitor override')
        if not global_wallpaper():
            run('noctalia', 'msg', 'config-set', 'wallpaper.enabled', 'true')
        require(global_wallpaper() and mapped(name, 'orbit-wallpaper-engine')
                and not mapped(name, 'noctalia-wallpaper'), 'Check background layers')
    except Exception:
        release_surface()
        raise


def layer():
    enabled = global_wallpaper()
    return enabled and not (native_surface() and owned_surface())


def set_layer(enabled):
    if native_surface():
        if not enabled:
            take_surface()
            return
        release_surface()
        if not global_wallpaper():
            run('noctalia', 'msg', 'config-set', 'wallpaper.enabled', 'true')
        require(layer(), 'Native wallpaper unavailable')
        return
    run('noctalia', 'msg', 'config-set', 'wallpaper.enabled', str(enabled).lower())
    require(layer() == enabled, 'Wallpaper layer change unconfirmed')

def wallpaper(*connector):
    from PIL import Image
    path = Path(run('noctalia', 'msg', 'wallpaper-get', *connector))
    require(path.parent == state and not path.is_symlink(), 'Expected Umbra snapshot')
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    require(re.fullmatch(r'orbit-(?:live-[0-9a-f]{16}-)?'+digest+r'\.png', path.name),
            'Snapshot hash mismatch')
    with Image.open(path, formats=['PNG']) as png:
        png.load()
        require(png.convert('RGB').getbbox() and png.convert('RGBA').getchannel('A').getbbox(),
                'Empty or transparent snapshot')
    return str(path)

def ready_settings():
    status = api('status', '--json')
    outputs = status['outputs']
    require(status['readiness'] == 'ready' and
            outputs['active_surfaces'] == outputs['count'] > 0, 'Waiting for Orbit outputs')
    target, shader = fps_snapshot()
    return dict(fps=float(target), shader=shader)

def service_state():
    return run('systemctl', '--user', 'show', unit, '-p', 'ActiveState', '--value')

def save_static(record, automatic):
    if automatic:
        record['owner'] = 'power-saver'
    with tempfile.NamedTemporaryFile(dir=state, mode='w', delete=False) as out:
        json.dump(record, out)
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, static_record)

def shared_outputs():
    # Portable multi-output sync leaves the native backgrounds mapped.
    if native_surface() and layer():
        names = portable_outputs()
        if len(names) > 1:
            return names
    return []


def shared_snapshots(names, animated=False):
    for name in names:
        require(mapped(name, 'noctalia-wallpaper'), f'Missing wallpaper on {name}')
        if animated:
            require(mapped(name, 'orbit-wallpaper-engine'), f'Missing Orbit on {name}')
    snapshots = {name: wallpaper(name) for name in names}
    require(shared_outputs() == names, 'Display layout changed during animation switch')
    return snapshots


def current_snapshot(saved):
    if isinstance(saved['snapshot'], dict):
        return shared_snapshots(sorted(saved['snapshot']))
    return cold_wallpaper() if saved.get('cold') else wallpaper()


def freeze(automatic=False):
    require(not static_record.exists(), 'Already in static mode')
    names = shared_outputs()
    require(names or not layer(), 'Check animation status first')
    require(service_state() == 'active', 'Renderer must be running')
    original = ready_settings()
    snapshot = shared_snapshots(names, animated=True) if names else wallpaper()
    if names:
        require(ready_settings() == original and shared_snapshots(names, animated=True) == snapshot,
                'Wallpaper or renderer changed')
        save_static(dict(original=original, snapshot=snapshot), automatic)
        try:
            run('systemctl', '--user', 'stop', unit)
            require(service_state() == 'inactive' and shared_snapshots(names) == snapshot,
                    'Static mode unconfirmed')
        except Exception:
            run('systemctl', '--user', 'start', unit)
            login_wait(lambda: ready_settings() == original, 'renderer recovery')
            static_record.unlink()
            raise
        return
    delay = float(run('noctalia', 'msg', 'config-get', 'wallpaper.transition_duration'))
    require(0 <= delay <= 30000, 'Unexpected transition duration')
    save_static(dict(original=original, snapshot=snapshot), automatic)
    try:
        set_layer(True)
        time.sleep(delay / 1000 + 1)
        require(ready_settings() == original and layer() and wallpaper() == snapshot,
                'Wallpaper or renderer changed')
        if native_surface():
            names = portable_outputs()
            require(len(names) == 1 and mapped(names[0], 'noctalia-wallpaper'),
                    'No static wallpaper surface. Keeping Orbit running.')
        run('systemctl', '--user', 'stop', unit)
        require(service_state() == 'inactive' and layer(), 'Static mode unconfirmed')
    except Exception:
        print('Static switch failed. Attempting to restore animation.', file=sys.stderr)
        resume()
        raise

def resume():
    require(static_record.exists(), 'No Umbra static record')
    saved = json.loads(static_record.read_text())
    first_snapshot = saved.get('cold') and saved.get('snapshot') == INITIAL_COLOR
    if first_snapshot:
        require(native_surface() and layer() and cold_wallpaper() == INITIAL_COLOR,
                'Initial wallpaper changed. Check Noctalia before recovery.')
    run('systemctl', '--user', 'start', unit)
    deadline = time.monotonic() + 75
    while True:
        try:
            if saved.get('owner') == 'power-saver':
                require(login_ready(), 'Waiting for normal animation')
            current = ready_settings()
            break
        except RuntimeError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(1)
    # A cold saver login has no running renderer to sample.
    require((saved.get('cold') is True and saved['original'] is None) or
            current == saved['original'], 'Shader or FPS changed. Inspect Orbit before recovery')
    if first_snapshot:
        # Queue while holding cycle.lock. The sync job needs that lock to take
        # the surface after persisting and checking the first renderer PNG.
        run('systemctl', '--user', 'start', '--no-block', 'umbra-orbit-sync.service')
        static_record.unlink()
        return True
    names = shared_outputs()
    if names:
        login_wait(lambda: all(mapped(n, 'orbit-wallpaper-engine') for n in names),
                   'Orbit backgrounds on all displays', seconds=5)
        require(shared_outputs() == names, 'Display layout changed during resume')
        static_record.unlink()
        return True
    if layer():
        set_layer(False)
    static_record.unlink()
    return False

def animation(action):
    require(session(), 'Run in Umbriel')
    with lock('cycle.lock'):
        keep_wallpaper = False
        toggle = action == 'toggle'
        if toggle:
            action = 'on' if static_record.exists() else 'off'
        if action == 'off':
            if auto_static():
                saved = json.loads(static_record.read_text())
                saved.pop('owner')
                save_static(saved, False)
            else:
                freeze()
        elif action == 'on':
            keep_wallpaper = resume()
        else:
            require(action == 'status', 'Use animation status, off, on or toggle')
        observed = service_state(), layer(), static_record.exists()
        print('Renderer', observed[0], 'Noctalia wallpaper', observed[1],
              'static record', observed[2])
        if action != 'status':
            expected = ('inactive', True, True) if action == 'off' else ('active', keep_wallpaper, False)
            require(observed == expected, 'Unexpected animation state. Check animation status')
    if toggle:
        fps_notify('Wallpaper animation ' + action)

def watcher_start():
    with lock('cycle.lock', wait=True):
        if static_record.exists():
            saved = json.loads(static_record.read_text())
            if layer() and current_snapshot(saved) == saved['snapshot']:
                return
            resume()
        else:
            run('systemctl','--user','start',unit)

def sync(*, wait=False):
    with lock('cycle.lock', wait=wait):
        if not static_record.exists():
            sync_image()

def legacy_image():
    names = portable_outputs()
    require(names, 'No active Umbriel output')
    preferred = os.getenv('UMBRA_ORBIT_OUTPUT')
    if not preferred:
        layout = cfg/'umbriel/outputs.toml'
        if layout.is_file():
            preferred = tomllib.loads(layout.read_text()).get('general', {}).get('xwayland_primary_output')
    connector = preferred if preferred in names else names[0]
    return home/'.cache/orbit-wallpaper-engine'/(connector+'.png')

def sync_image():
    source = legacy_image()
    require(not source.is_symlink() and source.is_file(), 'Expected regular Orbit snapshot')
    data = source.read_bytes()
    require(data.startswith(b'\x89PNG\r\n\x1a\n') and len(data)>25000,'Orbit snapshot missing or likely black')
    target = store_snapshot(data)
    target.touch()
    print(run('noctalia','msg','wallpaper-set',target),flush=True)
    snapshots = [p for p in state.glob('orbit-*.png')
                 if re.fullmatch(r'orbit-[0-9a-f]{16}[.]png', p.name)
                 and not p.is_symlink() and p.is_file() and p != target]
    for path in sorted(snapshots, key=lambda p:p.stat().st_mtime_ns, reverse=True)[5:]:
        if hashlib.sha256(path.read_bytes()).hexdigest()[:16] == path.stem[6:]:
            path.unlink(missing_ok=True)


def portable_outputs():
    """Use connector names, never focus, for snapshot selection."""
    outputs = json.loads(run('umbriel', 'outputs', '--json'))
    require(isinstance(outputs, list), 'Unexpected Umbriel output list')
    names = []
    for output in outputs:
        if output['enabled'] is True:
            name = output['name']
            require(isinstance(name, str) and re.fullmatch(r'[A-Za-z0-9_.-]+', name)
                    and name not in ('.', '..'), 'Invalid output connector')
            names.append(name)
    require(len(names) == len(set(names)), 'Duplicate output connectors')
    return sorted(names)


def portable_snapshot(connector):
    """Validate immutable bytes from Orbit's atomically replaced PNG."""
    from io import BytesIO
    from PIL import Image

    # Orbit v0.2.0 uses HOME/.cache even with a custom XDG_CACHE_HOME.
    source = home / '.cache/orbit-wallpaper-engine' / (connector + '.png')
    require(source.is_file() and not source.is_symlink(),
            f'Missing regular snapshot for {connector}')
    data = source.read_bytes()
    with Image.open(BytesIO(data), formats=['PNG']) as png:
        png.verify()
    with Image.open(BytesIO(data), formats=['PNG']) as png:
        png.load()
        require(png.convert('RGB').getbbox() and
                png.convert('RGBA').getchannel('A').getbbox(),
                f'Empty or transparent snapshot for {connector}')
    return data


def live_prefix(connector):
    return 'orbit-live-' + hashlib.sha256(connector.encode()).hexdigest()[:16] + '-'


def prune_snapshots(targets, previous):
    # A disconnected monitor can still have an explicit assignment in settings.toml.
    root = os.getenv('NOCTALIA_STATE_HOME') or os.getenv('XDG_STATE_HOME') or home/'.local/state'
    settings = (Path(root)/'noctalia/settings.toml').read_text()
    if 'wallpaper' not in tomllib.loads(settings) or state.resolve() != state:
        return
    keep = set(targets.values()) | set(previous.values())
    keep.add(Path(run('noctalia', 'msg', 'wallpaper-get')))
    for name in previous:
        prefix = live_prefix(name)
        for path in state.glob(prefix+'*.png'):
            if path in keep or path.name in settings or path.is_symlink() or not path.is_file():
                continue
            digest = path.stem[len(prefix):]
            if (re.fullmatch('[0-9a-f]{16}', digest) and path.stat().st_uid == os.getuid()
                    and hashlib.sha256(path.read_bytes()).hexdigest()[:16] == digest):
                path.unlink()


def store_snapshot(data, prefix='orbit-'):
    target = state / (prefix + hashlib.sha256(data).hexdigest()[:16] + '.png')
    if target.exists() or target.is_symlink():
        require(not target.is_symlink() and target.is_file() and target.read_bytes() == data,
                f'Unexpected existing snapshot: {target}')
    else:
        with tempfile.NamedTemporaryFile(dir=state, delete=False) as out:
            temporary = Path(out.name)
            try:
                out.write(data)
                out.flush()
                os.fsync(out.fileno())
                os.replace(temporary, target)
            finally:
                temporary.unlink(missing_ok=True)
    return target


def portable_ready():
    status = api('status', '--json')
    outputs = status['outputs']
    return (status['renderer']['state'] == 'active' and
            status['readiness'] == 'ready' and status['animation'] in ('intro', 'normal') and
            outputs['active_surfaces'] == outputs['count'] > 0)


def legacy_watcher_inactive():
    result = sp.run(['systemctl', '--user', 'is-active', '--quiet', 'umbra-orbit.service'],
                    timeout=10)
    return result.returncode in (3, 4)


def login_wait(probe, description, seconds=30):
    deadline = time.monotonic() + seconds
    last_error = None
    while True:
        try:
            if probe():
                return
        except (OSError, ValueError, RuntimeError, sp.SubprocessError) as error:
            last_error = error
        if time.monotonic() >= deadline:
            detail = f' ({last_error})' if last_error else ''
            raise RuntimeError('Timed out waiting for ' + description + detail)
        time.sleep(0.5)


def login_ready():
    status = api('status', '--json')
    outputs = status['outputs']
    return (status['renderer']['state'] == 'active' and
            status['readiness'] == 'ready' and status['animation'] == 'normal'
            and outputs['active_surfaces'] == outputs['count'] > 0)


def auto_static():
    return (static_record.exists() and
            json.loads(static_record.read_text()).get('owner') == 'power-saver')


def profile():
    link = cfg / 'noctalia/97-umbra-orbit-power.toml'
    if not link.is_symlink() or link.resolve() != base / link.name:
        return None
    try:
        value = sp.check_output(['powerprofilesctl', 'get'], text=True, timeout=4).strip()
        if value in ('power-saver', 'balanced', 'performance'):
            return value
    except (OSError, sp.SubprocessError):
        pass
    print('Power profile unavailable. Keeping existing preference.', file=sys.stderr)
    return None


def resume_auto():
    saved = json.loads(static_record.read_text())
    current = current_snapshot(saved)
    require(current == saved['snapshot'],
            'Wallpaper changed. Inspect before manual resume.')
    require(api('config', 'get', '--json').get('pending_changes') == [],
            'Finish pending Orbit edits before automatic resume')
    inactive = service_state() == 'inactive'
    try:
        return resume()
    except Exception:
        if inactive and layer() and service_state() == 'active':
            run('systemctl', '--user', 'stop', unit)
        raise


def power():
    require(session() and legacy_watcher_inactive(), 'Expected portable Umbriel session')
    with lock('cycle.lock', wait=True):
        # Re-read after locking. Events can queue during a wallpaper transition.
        current = profile()
        if current == 'power-saver':
            if not static_record.exists() and service_state() == 'active':
                freeze(automatic=True)
        elif current and auto_static():
            resume_auto()


def shell_ready():
    # Probe only the read needed for login. Keep normal commands and writes unchanged.
    try:
        value = sp.check_output(['noctalia', 'msg', 'config-get', 'wallpaper.enabled'],
                                stderr=sp.PIPE, text=True, timeout=3).strip()
    except sp.CalledProcessError as error:
        reason = (error.stderr or '').strip()
        if 'noctalia is not running' in reason or 'Resource temporarily unavailable' in reason:
            return False
        raise RuntimeError('Noctalia login probe failed: ' + (reason or str(error))) from error
    if value not in ('true', 'false'):
        raise RuntimeError('Unexpected Noctalia wallpaper.enabled response: ' + repr(value))
    return True


def login():
    require(session(), 'Run in Umbriel')
    require(legacy_watcher_inactive(), 'Legacy watcher active')
    login_wait(lambda: run('systemctl', '--user', 'is-active',
                           'umbriel-session.target') == 'active', 'Umbriel session')
    login_wait(shell_ready, 'Noctalia IPC (config-get wallpaper.enabled)')
    with lock('cycle.lock', wait=True):
        current = profile()
        if current == 'power-saver' and not static_record.exists() and service_state() == 'active':
            freeze(automatic=True)
            return
        if not layer():
            set_layer(True)
        if current == 'power-saver' and not static_record.exists():
            require(service_state() == 'inactive', 'Check renderer state')
            save_static(dict(original=None, cold=True, snapshot=cold_wallpaper()), True)
        if current in ('balanced', 'performance') and auto_static():
            if resume_auto():
                print('Orbit login ready, native wallpaper retained', flush=True)
                return
        elif static_record.exists():
            print('Static mode preserved')
            return
        else:
            try:
                run('systemctl', '--user', 'start', unit)
                login_wait(login_ready, 'visible Orbit surfaces')
                # A fresh account has no validated snapshot yet. Native sync
                # takes the surface after persisting and confirming the PNG.
                if not native_surface() or owned_surface():
                    set_layer(False)
            except Exception:
                print('Orbit startup failed. Restoring Noctalia wallpaper.', file=sys.stderr)
                set_layer(True)
                raise
    print('Orbit login ready', flush=True)
    # A sync failure must leave a healthy renderer alone.
    run('systemctl', '--user', 'start', 'umbra-orbit-sync.service')


def request_greeter(static=False, *, targets=None, invocation=None):
    """Submit one initial request. Noctalia owns any subsequent updates."""
    ticket = state/'greeter-request'
    if ticket.is_symlink() or not ticket.is_file():
        return
    mode = ticket.read_text().strip()
    if mode in ('auto:send', 'once:send') and session():
        # Schedule in the desktop session so closing the installer cannot interrupt the job.
        mode = mode.split(':')[0]
        ticket.write_text(mode + '\n')
        try:
            sp.run(['systemd-run', '--user', '--collect', '--property=Type=exec',
                    '--unit=umbra-localsend-setup', '--working-directory='+str(repo),
                    '/usr/bin/python', '-uIB', 'first_login.py', '--build'], check=True)
        except (OSError, sp.CalledProcessError):
            print('LocalSend scheduling failed. See docs/fresh-install.md for recovery.', flush=True)
    if mode not in ('auto', 'once'):
        return
    if static:
        login_wait(lambda: session() and global_wallpaper() and
                   run('noctalia','msg','wallpaper-get').lower() == 'color:#241738',
                   'Umbra static wallpaper')
    def ready():
        if static:
            return session() and global_wallpaper() and run('noctalia','msg','wallpaper-get').lower() == 'color:#241738'
        names = portable_outputs()
        if targets is not None and names != sorted(targets):
            return False
        if len(names) > 1:
            # sync_portable has validated these per-output PNGs. The global
            # wallpaper is deliberately left alone on multi-display desktops.
            return (bool(targets) and session() and native_surface()
                    and global_wallpaper() and not static_record.exists()
                    and invocation == renderer_id() and portable_ready()
                    and all(mapped(n, 'orbit-wallpaper-engine') and
                            run('noctalia', 'msg', 'wallpaper-get', n) == str(targets[n])
                            for n in names))
        return (session() and len(names) == 1 and native_surface()
                and owned_surface() == names[0] and global_wallpaper()
                and not static_record.exists() and mapped(names[0], 'orbit-wallpaper-engine')
                and wallpaper() == run('noctalia', 'msg', 'wallpaper-get', names[0]))
    if not ready():
        return
    check_default = not static and (targets is None or len(targets) == 1)
    first = wallpaper() if check_default else None
    time.sleep(2)
    if not ready() or (check_default and first != wallpaper()):
        return
    # Consume before launching so cancellation cannot create a prompt loop.
    ticket.unlink()
    print('Requesting one Noctalia greeter sync', flush=True)
    run('noctalia', 'msg', 'greeter-sync')
    if mode == 'auto':
        run('noctalia','msg','config-set','shell.greeter_sync.auto_sync','true')
        require(run('noctalia','msg','config-get','shell.greeter_sync.auto_sync') == 'true',
                'Check Noctalia Auto-Sync Greeter setting')


def sync_portable():
    """Optional event-driven sync; do not start Orbit or change layer/theme."""
    require(session(), 'Run in Umbriel')
    require(legacy_watcher_inactive(), 'Do not run alongside the legacy Orbit watcher')
    with lock('cycle.lock', wait=True):
        if static_record.exists() or service_state() != 'active':
            return
        if not portable_ready():
            return
        before = renderer_id()
        names = portable_outputs()
        if not names:
            return

        # Validate all enabled outputs before modifying any Noctalia settings.
        # Missing or temporarily invalid images leave the existing wallpaper alone.
        try:
            images = {name: portable_snapshot(name) for name in names}
        except (OSError, RuntimeError) as error:
            print(f'Portable sync skipped: {error}', file=sys.stderr)
            return
        if (not portable_ready() or renderer_id() != before
                or portable_outputs() != names):
            return

        previous = {}
        targets = {}
        for name, data in images.items():
            target = targets[name] = store_snapshot(data, live_prefix(name))
            current = run('noctalia', 'msg', 'wallpaper-get', name)
            if len(names) == 1:
                # Match legacy static mode and establish the default palette.
                # On multiple displays do not overwrite the global default.
                default = run('noctalia', 'msg', 'wallpaper-get')
                if current == str(target) and default == str(target):
                    continue
                args = ('wallpaper-set', str(target))
            else:
                if current == str(target):
                    continue
                args = ('wallpaper-set', name, str(target))
            previous[name] = Path(current)
            run('noctalia', 'msg', *args)
            require(run('noctalia', 'msg', 'wallpaper-get', name) == str(target),
                    f'Wallpaper assignment not confirmed for {name}')
            if len(names) == 1:
                require(run('noctalia', 'msg', 'wallpaper-get') == str(target),
                        'Default wallpaper assignment not confirmed')
            print(f'Orbit snapshot synchronized: {name} -> {target}', flush=True)

        if native_surface() and len(names) == 1 and not static_record.exists():
            if not owned_surface() and renderer_id() == before and portable_ready():
                take_surface()

        try:
            if previous and renderer_id() == before and portable_outputs() == names:
                prune_snapshots(targets, previous)
        except (OSError, ValueError, RuntimeError, sp.SubprocessError) as error:
            print(f'Snapshot cleanup skipped: {error}', file=sys.stderr)

    try:
        request_greeter(targets=targets, invocation=before)
    except Exception as error:
        print(f'Greeter sync unconfirmed: {error}', file=sys.stderr)


def watch():
    require(session(),'Only launch from Umbriel')
    with lock('watch.lock'):
        watcher_start()
        last=None
        while True:
            try:
                if static_record.exists():
                    last = None
                    time.sleep(2)
                    continue
                image=legacy_image()
                stamp=(image,image.stat().st_mtime_ns)
                if stamp!=last:
                    time.sleep(1)
                    if stamp!=(legacy_image(),image.stat().st_mtime_ns): continue
                    sync(wait=True)
                    last=stamp
            except Exception as e:
                print(e,file=sys.stderr,flush=True)
                time.sleep(5)
            time.sleep(1)
def stage():
    # The legacy units and shortcuts already ship in their final form.
    # Older versions rewrote tracked files with the current checkout path.
    for src, dst in links():
        require(src.exists() and (not os.path.lexists(dst) or dst.resolve()==src),'Inspect '+str(dst))
    print('Legacy Orbit paths checked.')

def links():
    return [(base,legacy_dir),(base/'95-umbra.conf',cfg/'systemd/user'/f'{unit}.d/95-umbra.conf'),(base/'95-umbra.toml',cfg/'noctalia/95-umbra.toml'),(base/'umbra-orbit.service',cfg/'systemd/user/umbra-orbit.service')]
def activate():
    require(session(),'Run in Umbriel')
    stage()
    for src,dst in links():
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists(): dst.symlink_to(src)
    run('systemctl','--user','daemon-reload')
    run('systemctl','--user','restart','umbra-orbit.service')
def detach():
    sp.run(['systemctl','--user','stop','umbra-orbit.service'])
    for src,dst in links():
        if dst.is_symlink() and dst.resolve()==src: dst.unlink()
    run('systemctl','--user','daemon-reload')
    if (state/'original.hex').exists(): helium(True)
if __name__=='__main__':
    try:
        if len(sys.argv)<2:
            sys.exit('Specify an Orbit action, e.g. animation status or fps status')
        cmd=sys.argv[1]
        if cmd == 'static-greeter':
            request_greeter(static=True)
            sys.exit(0)
        if cmd == 'release-surface':
            require(native_surface(), 'Missing native surface hook')
            release_surface()
            sys.exit(0)
        if cmd == 'power':
            power()
            sys.exit(0)
        if cmd == 'login':
            login()
            sys.exit(0)
        if cmd == 'animation':
            require(len(sys.argv) == 3, 'Use animation status, off, on or toggle')
            animation(sys.argv[2])
            sys.exit(0)
        if cmd == 'fps':
            require(len(sys.argv) == 3, 'Use fps status, fps cycle, fps 30 or fps 60')
            fps(sys.argv[2])
            sys.exit(0)
        {'stage':stage,'activate':activate,'detach':detach,'sync':sync,'sync-portable':sync_portable,'watch':watch,'helium':helium,
         'list':show,'use':lambda:cycle(None),'random':lambda:cycle(0),'alacritty':alacritty,'next':lambda:cycle(1),'prev':lambda:cycle(-1)}[cmd]()
    except BlockingIOError:
        if sys.argv[1:] == ['animation', 'toggle']:
            fps_notify('Orbit busy. Retry when idle.')
        if sys.argv[1] in ('animation', 'watch', 'login', 'prev', 'next', 'random', 'use'):
            sys.exit('Orbit busy. Retry when idle.')
        if sys.argv[1] == 'fps':
            if sys.argv[2:] == ['cycle']:
                fps_notify('Orbit busy. Retry when idle.')
            sys.exit('Orbit busy. Retry when idle.')
    except Exception as e:
        print(e,file=sys.stderr)
        if sys.argv[1:] == ['animation', 'toggle']:
            fps_notify('Animation switch unverified. Check animation status.')
        if sys.argv[1:] == ['fps', 'cycle']:
            fps_notify('FPS switch unverified. Check Orbit settings.')
        if shutil.which('notify-send') and sys.argv[1] in ('next','prev','random'):
            sp.run(['notify-send','Umbra',str(e)[:200]])
        sys.exit(1)
