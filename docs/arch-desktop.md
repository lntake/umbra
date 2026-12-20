# Stock Arch desktop and optional Umbra settings

The original trial used targeted edits. Test [portable deployment](portable-deployment.md)
on a disposable account first. Preserve existing sessions and login management.

## First session

Start from bootable Arch with a regular user, sudo, firmware and working
networking. Keep boot, storage, display management and any existing desktop.
For a disposable x86_64 Arch VM with no existing audio session manager, use
[the Standard package list](arch-packages.txt). From a public checkout root,
first inspect the resolution with current sync databases. The second command
upgrades the system and installs packages. Take a VM snapshot before it.
Both commands work in Bash and Fish. A machine without Git can use the
same list copied from the repository before cloning.

    pacman -Sp --needed --print-format '%n' $(cat docs/arch-packages.txt)
    sudo pacman -Syu --needed $(cat docs/arch-packages.txt)

Run the following checks as the desktop user. Investigate missing commands
before deploying. Check for one active session manager and one polkit agent.

    pacman -Q git python umbriel noctalia luciole kitty xdg-utils wireplumber
    command -v start-umbriel umbriel noctalia luciole kitty python git wpctl gio xdg-settings
    python -B desktop.py validate
    python -IB tests/test_portable_cli.py

From the user's TTY run `start-umbriel` with the packaged configuration.
Super+Enter opens Kitty. If needed, start `noctalia --daemon` once there.
Test Luciole, the panel and native output discovery. Exit the session.
Do not copy the packaged config into the target account or enable templates
that write a user config before [portable deployment](portable-deployment.md).
Deployment protects unknown configs and installs its own Noctalia autostart.
If the stock session creates a conflict, keep it and use a separate fresh
account. After deployment verify a fresh login, lock, suspend and resume.
For Personal add Alacritty with `sudo pacman -Syu --needed alacritty` before
selecting the preset. Keep Kitty available for the stock session.

## What the package list covers

On 20 December 2026 pacman 7.1 resolved base plus the following targets
against Arch core and extra for x86_64 using an empty local database.
These are full transaction counts including base, not download sizes or
stable version pins. No packages were installed in this simulation.

| Targets in addition to base | Packages | Finding |
| --- | ---: | --- |
| umbriel noctalia luciole kitty | 310 | Missing xdg-utils and wireplumber |
| Same with alacritty replacing kitty | 303 | Also missing Python |
| Standard package list | 312 | Includes the deployment tools and both missing commands |
| Standard plus alacritty | 313 | Supports both terminal choices |

Umbriel 1.1.0-2 pulls in XWayland and xdg-desktop-portal-umbriel.
The packaged portal preferences select Luciole for file selection and GTK
as fallback. Luciole 1.2.0-1 pulls in GVfs and GLib supplies gio.
Noctalia 5.8.0-1 requires polkit and libwireplumber. The latter does not
supply wpctl. Both presets use wpctl for mic mute and xdg-settings for
browser lookup. Keep Git and Python explicit for deployment even when
another package pulls them in. See the Arch metadata for
[Umbriel](https://archlinux.org/packages/extra/x86_64/umbriel/),
[Noctalia](https://archlinux.org/packages/extra/x86_64/noctalia/) and
[Luciole](https://archlinux.org/packages/extra/x86_64/luciole/).

The list leaves browser selection to the user. Verify `xdg-settings get
default-web-browser` returns an installed desktop entry under
/usr/share/applications for the current browser bindings. Test both launch
keys. A user-local desktop entry may require manual binding changes.
For the optional GTK portal fallback add xdg-desktop-portal-gtk. For SMB
add gvfs-smb. See [OCR](capture-tools.md) and [Orbit](orbit-fresh.md)
for independent options. The legacy packages.txt and check.fish cover
workstation tools and are not portable prerequisites.

## Optional graphical login

Only on a clean host without another display manager, install greetd and
noctalia-greeter. Confirm /usr/bin/noctalia-greeter-session and the Umbriel
session entry exist. Back up /etc/greetd/config.toml. Under default_session
set command to "/usr/bin/noctalia-greeter-session" and user to "greeter".
Preserve the VT. Check graphical.target and enable greetd for next boot.
Keep TTY access. If login fails restore the backup on another VT and disable
greetd if newly enabled. Never replace a working display manager by default.

## Conditional packages

The trial selected PipeWire and Bluetooth in archinstall. The Standard
transaction includes PipeWire and WirePlumber. Check existing providers
first. For ALSA and PulseAudio applications evaluate pipewire-alsa and
pipewire-pulse. Check hardware-specific sof-firmware separately.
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
