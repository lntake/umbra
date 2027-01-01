# Portable keyboard presets

See [portable deployment](portable-deployment.md) for automatic staging on a fresh account.
The manual alternative below is separate. Never layer presets on a working keybind table.

## Ownership and defaults

Umbriel 1.1.0 [keybinds](https://docs.noctalia.dev/umbriel/keybinds/)
and native includes handle selection. The installed example warns that an
explicit keybind table replaces built-ins. Ship complete editable presets.
Noctalia 5.8.0 [generates noctalia.toml](https://docs.noctalia.dev/noctalia/v5.8.0/templates/official/umbriel/)
and supplies shell IPC. Keep its file optional and untouched. Orbit v0.2.0
provides settings and control. The existing portal handles favourites, FPS
and animation. No additional manager, startup service or plugin is needed.

New profiles use native Dwindle tiling. Imported configurations retain their layout. To try tiling on the active workspace, run `umbriel msg workspace-set-layout dwindle`. Use `scrolling` in place of `dwindle` to return to scrolling. Earlier portable configurations differ from the new template and the deployment guard preserves them for manual review.

Standard is an Umbra adaptation of the upstream-style laptop layout.
It uses Kitty, Super+H/J/K/L directional focus, Super+Space for the launcher,
Super+M for maximize to edges and Super+Tab for scratchpad navigation.
Super+Shift+B uses the desktop default browser. No ChatGPT or plugin
shortcut is required. Personal uses Super+Space for the launcher, Super+E for Luciole and
Super+W to close. It drops Super+Alt+Space, Super+Shift+F and Super+Q.
Both Super+Shift+B and Super+Shift+Return launch the browser.
Personal uses Alacritty, Super+M to minimize, Super+Tab for the next
workspace and Super+L to cycle layouts. Standard cycles on Super+Alt+L.
Both offer Alt+Tab and Alt+Shift+Tab switching, Print for annotation,
Super+Ctrl+Tab for the last workspace and Super+O for pinning.
Use Super+Ctrl+Shift+arrows to move a window to another output and
Super+Alt+Shift+arrows to move the workspace. Test with adjacent outputs.
Super+R and Super+Shift+R cycle sizes. Super+wheel focuses the adjacent window. Super+Shift+wheel changes workspaces. Super+Ctrl+wheel zooms.

Standard selects workspace 10 with Super+0. Personal uses Super+Alt+0.
Both move a window there with Super+Shift+0. Choose the keyboard layout
separately when generating a new profile. US is the default.

| Preset | Layout | Increase | Decrease | Step |
| --- | --- | --- | --- | --- |
| Standard | US | Super+Equal | Super+Minus | 0.02 |
| Standard | Swedish | Super+Plus | Super+Minus | 0.02 |
| Personal | US | Super+Equal | Super+Minus | 0.05 |
| Personal | Swedish | Super+Plus | Super+0 | 0.05 |

Add Ctrl for the secondary extent. Wheel zoom and workspace 10 keep
their preset bindings. Guided setup and new alongside profiles adapt the
resize keys. Import retains the existing layout and resize shortcuts.
Raw portable templates still use Standard US and Personal Swedish.

Personal keeps silent transfers but omits numbered column selection,
direct session exit and app launchers inherited from the earlier workflow.
The separate Fish fav function
is user-owned. Only if installed and desired, add this to Personal's keybinds.

    "Mod+Ctrl+Alt+W" = { action = "spawn fish -c fav # favourite wallpaper", repeat = false }

Both use Super+Shift+K for native help, Super+E for Luciole and
Super+Ctrl+Left/Right for column tabs, even without Orbit.
If you select Umbriel Keybinds, the installer adds Super+Ctrl+K unless it’s already taken.
For an existing installation with the plugin enabled, add this under `[keybinds]` in your active bindings file if the shortcut is free.

```toml
"Mod+Ctrl+K" = { action = "spawn noctalia msg panel-toggle soul/umbriel-keybinds:panel # Umbriel Keybinds", repeat = false }
```

## Hardware media keys

Both presets use Noctalia 5.8.0 [media IPC](https://docs.noctalia.dev/noctalia/v5.8.0/ipc/media-and-ui/)
for the active MPRIS player. Personal previously used playerctl. The
Umbriel 1.1.0 bindings match Standard for playback and speaker volume,
including while locked. Personal keeps its existing microphone policy.
Test play/pause, next, previous, mute and volume with the intended player
selected in Noctalia before and after locking. With several players the
target may differ from playerctl. For unlocked-only control remove
allow_when_locked from those six entries and validate before activation.

## Test and install on a fresh account

Run from the checkout with Python 3.11+, Umbriel and Noctalia installed.
Use the normal desktop user. The tests validate temporary files only.

    python -IB tests/test_keyboard_presets.py --native

For a fresh default XDG configuration, stage a private copy in Fish.
This template covers startup and shortcuts only. Configure keyboard
locale, outputs and other desktop preferences separately before use.

    set stage (mktemp -d)
    and cp -R umbriel/portable/. "$stage/"
    and cp umbriel/personal.py "$stage/"
    and umbriel config validate -c "$stage/config.toml"

In the staged config keep bindings/standard.toml or change that single
required file to bindings/personal.toml. Never include both. Check app
choices before installation. Both use Luciole, wpctl, gio, xdg-settings
and a configured browser. Personal uses Python for optional OCR. See [capture tools](capture-tools.md)
for grim, slurp, Tesseract English/Swedish and wl-copy. Replace shortcuts
for unavailable applications or install the corresponding dependencies.

Both presets include the same six Orbit shortcuts by default through
include.optional. Switching the required preset keeps this shared include.
The shortcuts alone do not install or start Orbit. After setting up
[portable Orbit](orbit-portable.md), verify the installed portal and tools.

    test (realpath ~/.local/libexec/umbra-orbit/portal.py) = (realpath orbit/portal.py)
    and test -x ~/.local/bin/orbit-wallpaper-settings
    and test -x ~/.local/bin/orbit-wallpaper-control
    and python3 -IB orbit/portal.py list

Guided installs keep the complete Umbriel 1.1 binding file even with only
wave.frag installed. Noctalia 5.8 displays shortcuts and needs no changes.
The portal queries Orbit control API v1 on each switch and filters the
installed shaders against favorites.txt when present. Install PS3_Home.frag
with the default favourites and check for two + entries using the command
above. On older installations, back up ~/.config/umbriel/bindings/orbit.toml
and merge the missing shortcuts from umbriel/portable/bindings/orbit.toml.
Run `umbriel config validate` and restore the backup if validation fails.

Without Orbit, remove only `"bindings/orbit.toml"` from the optional
files array in staging. Keep noctalia.toml. With Orbit, ensure these
checks pass and at least two favourites are active. The six shortcuts are
Super+Alt+Left/Right for previous/next favourite, Super+Alt+W for
random, Super+Ctrl+W for settings, Super+Alt+A for animation and
Super+Ctrl+Alt+A for 30/60 FPS. Test while animated with no pending edits.
Restore the original shader and FPS. Do not load legacy bindings.toml or
orbit-bindings.toml alongside this preset.

For a new account only, reserve an absent directory before copying.
Stop on any error. An existing directory or symlink blocks installation.

    set target ~/.config/umbriel
    umbriel config validate -c "$stage/config.toml"
    and mkdir -p ~/.config
    and mkdir "$target"
    and cp -R "$stage/." "$target/"
    and umbriel config validate

For custom XDG paths use the actual configuration root instead.
After login test focus, tabs, help, launcher, media and brightness.
Verify all six Orbit actions if selected. Native validation cannot check
installed applications, plugin visibility or physical key behaviour.

## Switching and recovery

For installations made from this template, back up the entire directory
privately with cp -a before changes. Edit a separate copy, change only
the relevant include, review the diff and validate the copy with -c.
Preserve local edits and the generated Noctalia file. Replace only the
reviewed config.toml after confirming the original has not changed.
Validate again. To undo, restore the saved config after checking for
intervening edits. For an entirely new installation move the new directory
aside from another session before returning to defaults. Never overwrite
an existing configuration on upgrade. Recheck upstream defaults and
all four combinations when Umbriel or Noctalia changes.

## Pointer focus

Both portable presets use [Umbriel pointer and focus](https://docs.noctalia.dev/umbriel/pointer-and-focus/) settings. Moving onto a window gives it keyboard focus. Switching windows with a keyboard binding moves the pointer to the focused window. Opening a new window does not request a pointer warp. Noctalia 5.8 needs no hook. Existing customized configurations are preserved.

Validate with `python -IB tests/test_keyboard_presets.py --native`. With two tiled terminals, move between them without clicking and check which receives typing. Then switch focus with the keyboard and check the pointer position. Set `input.focus.follows_mouse` to `"off"` and `input.cursor.follows_focus` to `false` to restore the previous defaults.
