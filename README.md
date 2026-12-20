# Umbra

Start with [stock Arch](docs/arch-desktop.md) and [portable deployment](docs/portable-deployment.md).
Fresh deployments use Standard, automatic outputs and shared Orbit shortcuts.
Personal is optional. No private repository is needed. Use a disposable account for testing.

## Legacy workstation reference

The following workstation instructions require explicit `--legacy` for validate and deploy.
Keep them away from existing customized desktops. The legacy configuration sets
British English, Swedish input, personal bindings and watcher startup.

**First time tiling? Press Super+K for shortcuts.** Super+Shift+K opens the native cheatsheet. See [Shortcuts](#shortcuts).

Run from the repository root as your desktop user. The Git repository holds the source of truth. Deployment manages Umbriel files and committed top-level Noctalia TOML fragments. No system configuration, package, greeter, bootloader, Plasma settings or Hyprland files are changed by desktop.py.

## Choose a display layout

Review umbriel/outputs.toml before deployment. Legacy mode uses that
tracked file. If it describes another machine, supply a separate regular
file with Umbriel [output."connector"] tables. No private repository is
required. See docs/hardware-capture.md for inventory and live comparison.
A detected.toml inventory cannot be used as a monitor layout.

From fish, set layout to your own file and run the same option on every
deployment. Paths are relative to the calling directory. For the bundled
layout omit --monitors and its value from both commands.

    set layout ~/Projects/umbra-hosts/hosts/example/monitors.toml
    python -B desktop.py validate --legacy --monitors "$layout"

The installer stages managed files in a temporary directory for external
validation. Optional local includes outside the managed set are excluded.
Validation checks configuration syntax and primary references. It does
not verify connected hardware. Check positions, scale, refresh and primary
before continuing. With Umbriel running, compare the live layout using
python -B scripts/capture_hardware.py --check-monitors "$layout".

The legacy python desktop.py capture command requires Plasma and
kscreen-doctor and rewrites tracked umbriel/outputs.toml. Use it only
for intentional updates to that file. Keep personal profiles private.

## Setup

Review packages on a fully updated system. Verify the session language
against locale -a and the keyboard layout separately. No specific locale
is enforced by desktop.py. The installer does not change either setting.

    pacman -Sp --needed (cat packages.txt)
    sudo pacman -S --needed (cat packages.txt)
    fish check.fish

Kitty is for stock Umbriel's Super+Return. The deployed binding uses Alacritty. Stock session may initially use US input. Log out and choose Umbriel in PlasmaLogin. Skip optional global theming or greeter setup. No reboot required.

## Inside Umbriel

    cd ~/Projects/umbra
    python desktop.py deploy --legacy --monitors "$layout"

Log out and back into Umbriel for startup and language changes. If stock settings don't offer a terminal, open Alacritty from the launcher. If needed deploy from KDE instead. Confirm with:

    locale
    umbriel outputs
    umbriel config validate
    fish check.fish

Settings saved in Noctalia's GUI can override 90-launcher.toml values. Inspect ~/.local/state/noctalia/settings.toml if needed. Noctalia settings apply wherever you run Noctalia. LANG and LANGUAGE are published to the user manager during the managed session. An inherited LC_ALL overrides LANG. Avoid running multiple simultaneous graphical sessions for the same user.

## Shortcuts

Super+K opens the native cheatsheet by default. Super+Shift+K always opens
the native sheet with this preset. Look in both umbriel/config.toml and
umbriel/bindings.toml. Try Super+Return for a terminal, Super+E for files,
Super+arrow to focus and Super+Shift+arrow to swap windows.

### Optional searchable shortcuts

With explicit community plugin consent enable soul/umbriel-keybinds in
Noctalia, turn on scan_includes in its settings and refresh the panel.
Noctalia 5.8.0, Umbriel 1.1.0 and plugin 1.7.1 were used for the search test.
Check the panel first with this command.

    noctalia msg panel-toggle soul/umbriel-keybinds:panel

For this option replace the existing Mod+K value in the active [keybinds]
table with "spawn noctalia msg panel-toggle soul/umbriel-keybinds:panel".
Leave Mod+Shift+K in bindings.toml. Restore "cheatsheet-toggle" for Mod+K
before disabling the plugin. Run umbriel config validate after changes.
Deployment currently replaces local overrides with the repository defaults.

Search for screenshot, file manager or wallpaper. Brief comments inside
spawn strings are searchable. Keep them at the end of shell commands.
Test the action itself as well as search. This panel covers configured
Umbriel shortcuts and does not index every application's internal keys.

### Common bindings
Super+Space and Super+Alt+Space open the same searchable grid. Super+Ctrl+Space opens Control Center. Super+Escape opens the power menu. Super+Ctrl+Escape requests compositor logout. Super+Ctrl+L locks. Super+Comma opens settings.
Super+Return opens Alacritty. Super+Shift+F opens Luciole without changing KDE's default file associations. Super+Shift+B starts Helium or tries the system browser desktop file.
Super+W/Q closes, T floats, J flips split, L cycles layouts, F toggles fullscreen, Ctrl+Super+F toggles windowed fullscreen and Alt+Super+F maximizes. O pins, M minimizes floating windows. Super+S toggles scratchpad, Super+Alt+S moves a window in or out.
Super+arrows focus across screens. Add Shift to swap within a layout, Shift+Ctrl to move a window between screens or Shift+Alt to move the workspace. Super+1–0 selects one of ten spaces per output. Add Shift to move a window and Alt+Shift to send silently. Tab cycles, Shift+Tab reverses and Ctrl+Tab goes back, all with Super.
Super+Shift+Escape toggles shortcut passthrough for the focused game. Press again to recover shortcuts. Print opens screenshot annotation.
This maps core Omarchy actions. Pinning, grouping, resizing and maximization follow Umbriel semantics. No destructive close-all, synthetic clipboard keys, Omarchy scripts, Quake console or complete web-app collection.

## Gaming

Start Steam or Battle.net normally. Test WoW at native resolution on the intended monitor and confirm the XWayland primary in outputs.toml. Compare fullscreen and borderless before adding wrappers. The portal handles screen sharing. Keep KDE's portal. Check Mesa, RADV and both Vulkan loader architectures with fish check.fish --radeon-gaming. A missing package may have an alternative provider on CachyOS. Do not remove working drivers. No forced SDL, Wine, Proton or Gamescope variables.

## Noctalia and authentication

Install polkit from packages.txt. Noctalia provides the graphical agent.
Commit top-level noctalia/*.toml files before deploying. Defaults include
90-launcher, 92-dock, 93-icons and 94-polkit. Orbit remains optional.
Exact links to the corresponding Noctalia source are left live and excluded
from rollback. Git changes affect these links immediately. Other destination
links block deployment. Removing a source does not prune previously copied files.

Validate and deploy as your user with the same layout selection each time.
Log back in and test pkexec /usr/bin/id and Shelly. Expect uid=0 after
authorization. If no prompt appears, check systemctl status polkit and
Noctalia Privacy & Security. GUI settings in the Noctalia state directory
override defaults. Keep only one agent active. No KDE agent is required.
Reported working on CachyOS with Noctalia 5.8.0 and polkit 128 via GUI.
The installer requires Python 3.11+, Git and Umbriel. Run python -B tests/test_layout.py
for simulated external layout deployment and recovery. Confirm with real
Umbriel before deploying. Clean Arch laptop installation is unverified.
Run python tests/portable.py for isolated filesystem tests with simulated
locale and compositor checks. Verify real hardware separately before release.
If deployment fails after printing a backup, inspect the error and roll back
before retrying. Only the latest backup is selected automatically.

## Updates and recovery

Edit the repository, inspect git diff, commit, then repeat deployment with the same layout selection. Local changes to destination files will be backed up and overwritten. Keep this repo private if adding personal configuration. Backups reside in ~/.local/state/umbra-backups by default.

    cd ~/Projects/umbra
    python desktop.py rollback

Rollback follows the latest backup manifest. It restores overwritten files and removes files created by that deployment, including subsequent local edits. Save any edits first. Legacy backups restore only saved files, leaving other paths alone. It leaves packages and Noctalia's GUI state intact. Run from Plasma or a TTY, then log back in. For a known Git version, restore the desired files with git restore --source=<commit> -- umbriel noctalia, inspect, commit and deploy.

## References

https://omarchy.org/manual/hotkeys/
https://docs.noctalia.dev/umbriel/configuration/
https://docs.noctalia.dev/umbriel/actions/
https://docs.noctalia.dev/noctalia/compositor-settings/umbriel/
https://docs.noctalia.dev/noctalia/v5.8.0/launcher/
https://wiki.archlinux.org/title/Vulkan

## Stock Arch and optional browser colours

For a fresh desktop use [the stock Arch route](docs/arch-desktop.md).
Only explicit legacy mode defaults to the workstation layout.
Review the [optional Helium policy](docs/helium.md) before enabling it.

For the optional PortCube Orbit trial, see [portable snapshot synchronization](docs/orbit-portable.md). Install python-pillow for the existing animation tests and portable sync; it is not required for the base desktop.
