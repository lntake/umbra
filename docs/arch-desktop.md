# Stock Arch desktop and optional Umbra settings

The v0.3.0 laptop trial used native packages and targeted edits. It did
not exercise desktop.py deploy. That command still stages a workstation
outputs.toml by default. Keep it away from working desktops until reviewed.

## First session

Start from bootable Arch with a regular user, sudo, firmware and working
networking. Keep boot, storage, display management and any existing desktop.
For a fresh install use `sudo pacman -Syu --needed umbriel noctalia luciole kitty`.
Run `start-umbriel` from the user's TTY. Super+Enter opens Kitty.
If necessary, start the shell once with `noctalia --daemon`.
For a new user copy /usr/share/umbriel/config.toml to
~/.config/umbriel/config.toml only if absent. Add "noctalia" once to the
existing general.autostart list. Keep other commands. Leave display discovery
to Umbriel. Test modes, external displays, lid behaviour and resume separately.

Only on a clean host without another display manager, install greetd and
noctalia-greeter. Confirm /usr/bin/noctalia-greeter-session and the Umbriel
session entry exist. Back up /etc/greetd/config.toml. Under default_session
set command to "/usr/bin/noctalia-greeter-session" and user to "greeter".
Preserve the VT. Check graphical.target and enable greetd for next boot.
Keep TTY access. If login fails restore the backup on another VT and disable
greetd if newly enabled. Never replace a working display manager by default.

## Conditional packages

The trial selected PipeWire and Bluetooth in archinstall. Clean dependency
closure remains untested. Check existing providers first. For audio evaluate
pipewire-alsa, pipewire-pulse, wireplumber and hardware-specific sof-firmware.
For Bluetooth use bluez, bluez-utils and bluetooth.service. For power profiles
use power-profiles-daemon and UPower where appropriate. Avoid conflicting
providers. Keep one polkit agent. Verify audio, mic, brightness, trackpad,
battery, sleep, lock, login and Wi-Fi with Ethernet unplugged.

Keep working NetworkManager installations. On an existing networkd/resolved
host with DHCP profiles, iwd can manage wireless association. Verify that
networkd owns the interfaces before retiring duplicate DHCP clients.
Retain connectivity and a recovery path when changing network services.

## Appearance and shortcuts

Back up user config and GUI state first. Start with stock keybinds. Merge
individual entries in [keybinds] once, checking collisions. For a missing
microphone key after confirming KEY_MICMUTE, use:

```toml
"XF86AudioMicMute" = { action = "spawn wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle", repeat = false }
```

Test the candidate with `umbriel config validate -c PATH` before replacing
the file, then run `umbriel config validate`. Keep the old file for recovery.
Use 1 px borders and 0.60 drag opacity if desired. Oxygen_Zion needs
oxygen-cursors. Keep laptop brightness and native Noctalia media bindings.

Noctalia loads ~/.config/noctalia/*.toml in order. GUI state in
~/.local/state/noctalia/settings.toml wins. Later arrays replace earlier
ones. Prefer the native GUI for palette and plugin selections. Use
`noctalia msg config-get plugins.enabled` to check intent, then test panels
after export. Enable only reviewed plugins with consent. Skip their widget
IDs when disabled. To revert, disable only new fragments and reload with
`noctalia msg config-reload`. Preserve notes and user settings.

## Optional terminal

With kitty, fish, ttf-meslo-nerd and fastfetch installed, enable the Kitty
template in Noctalia. Copy examples/arch/kitty.conf to ~/.config/kitty/umbra.conf
if absent and add `include umbra.conf` once after the Noctalia theme include
in kitty.conf. Copy examples/arch/fastfetch.fish into ~/.config/fish/conf.d/
if desired. Start a fresh Kitty and use `fish_config prompt save scales`
after backing up any custom prompt. This leaves the login shell unchanged.
Restore the previous prompt and remove only the added files and include to undo.

Use wallpaper m3-content and the btop, kitty, luciole, umbriel, gtk3 and gtk4
templates as desired. GTK uses adw-gtk-theme. Verify generated CSS and dark
mode separately. See [optional browser theming](helium.md).
On upgrades compare packaged config changes before merging, revalidate, and
repeat shortcut and fresh-login checks. Never replace working user files wholesale.

Trial versions were Umbriel 1.1.0, Noctalia 5.8.0, Luciole 1.2.0,
Noctalia Greeter 1.7.3 and greetd 0.10.3. See [Umbriel](https://docs.noctalia.dev/umbriel/),
[Greeter](https://docs.noctalia.dev/greeter/installation/) and
[Noctalia](https://docs.noctalia.dev/noctalia/).
