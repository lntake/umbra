"""Fresh-install preferences. Called by desktop.py after package resolution."""
from pathlib import Path
import json
import tomllib

WIDGETS = {
    'cat': 'dotnetrob/cat:cat',
    'todo': 'nightwatch75/todo:todo',
    'notes': 'ahmedhossamdev/sticky-notes:bar',
    'keys': 'soul/umbriel-keybinds:bar',
    'settings': '0rz0rz0rz/umbriel-settings:settings',
    'send': '0rgl/localsend-plus:widget',
}
PLUGINS = {key: entry.split(':')[0] for key, entry in WIDGETS.items()}

def widget_names(choice):
    names = [] if choice == 'none' else choice.split(',')
    if len(set(names)) != len(names) or any(k not in PLUGINS for k in names):
        raise SystemExit('Invalid community widget selection')
    return names

SHELL_DEFAULTS = """[notification]
follow_focused_output = true

[osd]
follow_focused_output = true

[osd.kinds]
media = false
media_volume = false

[lockscreen]
wallpaper = ""
transition = ["fade"]
transition_duration = 300.0
"""

def bar(names, *, config_path=None):
    left = ['workspaces', 'clipboard']
    left += ['umbra_' + key for key in ('notes','todo','send','keys') if key in names]
    center = (['umbra_cat','spacer'] if 'cat' in names else []) + ['umbra_date', 'umbra_time_gap', 'clock']
    right = ['media','audio_visualizer','umbra_media_gap','tray','notifications','bluetooth','network','volume','brightness','battery','control-center','session']
    if 'settings' in names:
        right.insert(right.index('control-center'), 'umbra_settings')
    text = f'''[bar.default]
start = {json.dumps(left)}
center = {json.dumps(center)}
end = {json.dumps(right)}
margin_edge = 5
radius = 26
thickness = 28
background_opacity = 0.61
concave_edge_corners = false

[widget.audio_visualizer]
show_when_idle = true

[widget.umbra_media_gap]
type = "spacer"

[widget.umbra_time_gap]
type = "spacer"
anchor = true

[widget.umbra_date]
type = "clock"
format = "{{:%a %d %b}}"

[widget.media]
type = "media"
peek = false
album_art_only = false
hide_artist = false
hide_when_idle = true
max_length = 220
hide_when_no_media = true

[widget.bluetooth]
type = "bluetooth"
peek = true

[widget.network]
type = "network"
peek = true
'''
    for key in names:
        if key not in WIDGETS:
            continue
        text += f'\n[widget.umbra_{key}]\ntype = "{WIDGETS[key]}"\n'
        if key == 'todo':
            text += 'show_label = false\n'
    if 'keys' in names:
        text += '\n[plugin_settings."soul/umbriel-keybinds"]\nscan_includes = true\n'
        if config_path is not None:
            text+='config_path = '+json.dumps(str(config_path))+'\n'
    if 'send' in names:
        text += '\n[plugin_settings."0rgl/localsend-plus"]\nvisibility = "hidden"\nauto_accept = "off"\n'
    return text

def add_keybinds_panel(path, main):
    """Add the optional panel to the staged profile without taking over a chord."""
    def chord(key):
        return sorted({'super': 'mod', 'control': 'ctrl'}.get(k, k)
                      for k in key.lower().split('+'))
    shortcut = 'Mod+Ctrl+K'
    for file in (path, main):
        bindings = tomllib.loads(file.read_text()).get('keybinds', {})
        if any(chord(key) == chord(shortcut) for key in bindings):
            print('Preserved existing binding', shortcut)
            return
    with path.open('a') as out:
        print('\n"Mod+Ctrl+K" = { action = "spawn noctalia msg panel-toggle soul/umbriel-keybinds:panel # Umbriel Keybinds", repeat = false }', file=out)


def layout_bindings(text, preset, layout):
    # Only adjust new templates. Never rewrite an imported key table.
    if preset == 'personal' and layout == 'us':
        pairs = (('plus', 'Equal'), ('0', 'Minus'))
    elif preset == 'standard' and layout == 'se':
        pairs = (('Equal', 'plus'),)
    else:
        return text
    for prefix in ('Mod+', 'Mod+Ctrl+'):
        for old, new in pairs:
            key = f'"{prefix}{old}" = "window-modify-'
            if text.count(key) != 1 or f'"{prefix}{new}"' in text:
                raise ValueError('Check resize bindings for '+prefix+new)
            text = text.replace(key, f'"{prefix}{new}" = "window-modify-')
    return text

def configure(stage, selected, preset, choices):
    profile, layout, browser, orbit, ocr, *options = choices.split(':')
    mode = options[0] if options else 'no'
    names = widget_names(options[1] if len(options)>1 else 'none')
    if profile == 'minimal' and names:
        raise SystemExit('Minimal uses the native shell')
    if len(options)>2 or mode not in ('no','auto','once'):
        raise SystemExit('Invalid login preference')
    if (profile not in ('minimal','recommended','personal') or layout not in ('us','se')
        or browser not in ('firefox','chromium','none','helium','helium-browser') or orbit not in ('yes','no')
        or ocr not in ('yes','no')):
        raise SystemExit('Invalid fresh installation choices')
    main = stage/'umbriel/config.toml'
    if mode != 'no' and orbit == 'no':
        startup = 'autostart = ["noctalia"]'
        helper = 'python3 -IB "$HOME/.local/libexec/umbra/greeter.py" static-greeter'
        if main.read_text().count(startup) != 1:
            raise SystemExit("Review portable startup")
        main.write_text(main.read_text().replace(startup, 'autostart = '+json.dumps(['noctalia',helper])))
    auth = 'noctalia/95-umbra-appearance.toml'
    selected[auth] = stage/auth
    (stage/auth).write_text(SHELL_DEFAULTS + """blurred_desktop = false

[wallpaper]
enabled = true

[wallpaper.default]
path = "color:#241738"

[theme]
mode = "dark"
source = "wallpaper"
wallpaper_scheme = "m3-content"
""")
    with main.open('a') as f:
        print(f'\n[input.keyboard]\nlayout = "{layout}"', file=f)
        if profile != 'minimal':
            print('\n[appearance]\nborder_width = 1\ncorner_radius = 10',file=f)
    keys = stage/f'umbriel/bindings/{preset}.toml'
    rows = layout_bindings(keys.read_text(), preset, layout).splitlines()
    if ocr == 'no':
        rows = [r for r in rows if 'personal.py" ocr' not in r]
    if browser == 'none':
        rows = [r for r in rows if 'xdg-settings get default-web-browser' not in r]
    else:
        launch = browser
        if browser in ('helium', 'helium-browser'):
            launch = f'gio launch /usr/share/applications/{browser}.desktop'
        rows=[r.split(' = ')[0] + f' = "spawn {launch}"' if 'xdg-settings get default-web-browser' in r else r for r in rows]
    keys.write_text('\n'.join(rows)+'\n')
    if 'keys' in names:
        add_keybinds_panel(keys, main)
    orbit_keys = 'umbriel/bindings/orbit.toml'
    if orbit == 'no':
        main.write_text(main.read_text().replace('"bindings/orbit.toml", ', ''))
        del selected[orbit_keys]
        (stage/orbit_keys).unlink()
    if profile != 'minimal':
        terminal='Alacritty' if preset=='personal' else 'kitty'
        pins=[terminal]
        for app in ('luciole',browser):
            if app=='none': continue
            hits=[p.stem for p in Path('/usr/share/applications').glob('*.desktop')
                  if p.stem.lower().split('.')[-1]==app]
            if hits: pins.append(sorted(hits)[0])
        name='noctalia/96-umbra-desktop.toml'
        path=stage/name
        selected[name]=path
        path.write_text(f'''[dock]
pinned = {json.dumps(pins)}

{bar(names)}
[theme.templates]
builtin_ids = ["{terminal.lower()}", "luciole", "umbriel"]
''')
        if names:
            enabled = [PLUGINS[k] for k in names]
            with path.open('a') as f:
                print('\n[plugins]\nenabled = '+json.dumps(enabled),file=f)
    for file in stage.rglob('*.toml'):
        tomllib.loads(file.read_text())
