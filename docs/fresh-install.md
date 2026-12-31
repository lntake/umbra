# Fresh Arch installation

Run `bash install.sh` as the desktop user on a fresh Arch installation with sudo, Git and working networking. Back up important data and take a snapshot if available. This runs a full pacman upgrade with default package answers. Authentication is still required. Use the manual route in [Arch desktop](arch-desktop.md) for existing desktops or for stock-session testing.

Install from a local console, including tty1. Save your work before confirming. Umbra verifies graphical boot, finishes installation and starts the packaged greetd service as the final command. This can disconnect tty1. There is no automatic login or reboot. When installing from another terminal, Umbra defers activation until boot if tty1 is occupied or cannot be checked. Starting a greeter on tty1 does not close sessions on other terminals. Sign out of those separately.

Umbra has been tested in VMs but is not optimised for virtual hardware. From tty1, confirm the greeter appears without rebooting. Sign in to Umbriel with a password, log out, and verify the greeter returns with no accessible authenticated console on tty1. Test again after a normal reboot. Confirm `systemctl is-enabled greetd.service`, `systemctl is-active greetd.service` and `systemctl get-default` report enabled, active and graphical.target respectively. Repeat from tty2 with tty1 unoccupied.

Umbriel 1.1.0 provides start-umbriel and its session entry. Noctalia 5.8 starts from the portable configuration. Noctalia Greeter 1.7.3 supplies noctalia-greeter-session for greetd 0.10.3. The deployment CLI handles configuration only. This wrapper connects package installation, validation and native startup without a new session service. Existing display managers and configured greetd systems are outside its scope.

Check for a visible greeter, successful password login, the shell, Super+Enter, Super+Shift+K and a second login after reboot. Process checks alone cannot confirm rendering. If startup fails use Ctrl+Alt+F2 to inspect `sudo journalctl -b -u greetd.service --no-pager`. Once service activation begins, the installer cannot verify the greeter or automatically undo a failed start. It leaves packages and deployed desktop files installed.

Umbra compares the current greetd file with the saved original before replacing
it. If pre-handoff setup fails, it restores the original only when the file still matches
`config.enabled` in the printed backup. If the file changed or became a link,
inspect it and preserve any changes before attempting manual recovery.

For manual recovery from tty2 after this fresh greeter installation, use the actual printed backup directory in place of BACKUP. Disable only a service enabled by this trial.

    sudo systemctl disable --now greetd.service
    sudo cp -a BACKUP/config.toml /etc/greetd/config.toml
    sudo systemctl start getty@tty1.service

If the original default was multi-user.target, restore it with `sudo systemctl set-default multi-user.target`. See [file recovery](portable-deployment.md#recovery) for user configuration. Restore the VM snapshot for a full reset including packages.

## Review before installation

Each numbered menu marks its default. Check the keyboard layout, terminal,
startup method, greeter permissions and plugin lists in the final review.
Enter or N cancels before the Orbit download and full package upgrade.
Run the installer again to change a choice. Only Y or Yes proceeds.

New notifications and OSDs appear on the focused display. Now Playing and
Media Volume are off under OSD Kinds. Track notification toasts remain
independent. Change these settings in Noctalia under Notifications and OSD.

## Preflight and validation

Use `bash install.sh --plan` alone. An existing numbered session directory is
evidence of an alongside setup even if its desktop entry is missing. For Orbit
or LocalSend, check `systemctl --user show-environment >/dev/null` from the
installing account. A missing user manager stops setup before package changes.
Review existing greeter request and helper files if reported. On failure,
the installer drops its pending first-login theme request if unchanged.
Deployed desktop files and their helper remain in place.

The guided stage calls both `umbriel config validate` and
`noctalia config validate` on temporary configuration before writing it.
Warnings about selected plugins can occur before first login. Verify their
panels after download. Repeating the identical guided desktop.py deployment
preserves the backup pointer. This does not make the entire package and
greeter installer repeatable. A guided static profile omits the Orbit include.

## Guided desktop trial on UmbraLab

Choose Minimal for the base shell. Recommended and Personal add native bar and dock settings, dark wallpaper colours, and Noctalia templates for the terminal, Luciole and Umbriel. Personal preselects Alacritty and Personal shortcuts. Both presets offer US (default) or Swedish independently. Keyboard layout applies to Umbriel only. The greeter keeps the system layout. Choose Firefox, Chromium, Helium when available, or no browser. Personal defaults to Helium when its desktop entry is installed or `pacman -Si cachyos/helium-browser-bin` succeeds. Otherwise the default is Firefox. The installer uses the existing package transaction and never adds repositories or builds AUR packages. Helium shortcuts use GIO to launch the same desktop entry selected for MIME associations and dock pins. Selecting Helium defaults [system-wide colour sync](helium.md) to Enable. Choose Skip to leave browser policy and sudoers untouched. Verify both shortcuts and `xdg-mime query default x-scheme-handler/https`. To switch back, install Firefox and set it as the default in desktop settings, then update both shortcut bindings and the dock. The installer asks xdg-mime to register the browser. OCR is available with Personal shortcuts. No private files or automatic login are included. See [optional community widgets](community.md).

Select static to keep Noctalia wallpaper handling. Animated mode clones Orbit v0.2.0 at the reviewed commit and uses its standalone installer without starting a renderer over SSH. See docs/orbit-fresh.md for dependencies, version and recovery. The guided installer uses the native single-output surface hook or [horizontal wave rows](orbit-fresh.md) on multiple displays. Greeter sync checks each enabled display and preserves the global wallpaper on multi-monitor setups. Noctalia keeps its wallpaper until the existing sync service can validate the first snapshot. The user login unit starts with Umbriel. Power mode adds the Noctalia profile hook and power-profiles-daemon. No battery thresholds are set. Only wave.frag is bundled, so only settings, animation and FPS controls are installed. No extra shaders are fetched.

Keep this checkout in place. The VM trial is for a fresh account only. The desktop.py rollback command covers staged desktop files only. It cannot undo package upgrades, browser associations, Orbit files, systemd links or greeter changes. Restore the original snapshot before repeating a partially completed installation. Never run this on a working desktop.

After signing in, check the selected terminal, browser and keyboard layout. Check the user journal for umbra-orbit-login.service and umbra-orbit-sync.service. Confirm one active background, a persistent PNG, and successful static/animated switching. A VirtIO GPU node does not guarantee acceleration. A powered desktop VM may lack power profiles. Never infer successful animation from a running service alone.

## First sign-in

Allow 3–5 minutes after first login for selected community plugins to download and install. Keep the network connected. Some builds may take longer.
Keep using the desktop while they download. If you chose LocalSend Plus,
stay signed in during the first Rust build. On a four-vCPU test VM the
build took about three minutes and peaked at 1.7 GiB. Actual times vary.
Noctalia notifications are best effort. Follow the setup journal with
`journalctl --user -b -fu umbra-localsend-setup.service`. Ctrl+C stops
following the journal and leaves setup running. A completed transient unit
can disappear from systemctl. On first desktop login the existing greeter
request schedules the selected LocalSend build. It waits up to 15 minutes
for the plugin settings. If scheduling fails or that wait expires, sign in,
check the journal and confirm setup is inactive and no controller is installed.
Then run `python -IB first_login.py --build` from the checkout as the desktop
user. See [verification](community.md#localsend-on-first-login).


Umbra applies its theme after the first desktop sign-in. Both modes request a static wallpaper, palette and display layout for the next login. These are visible to other users. The lock screen inherits the desktop wallpaper independently and does not capture windows. A dark purple background is used until Orbit supplies a validated snapshot, or permanently for static installations unless changed.

1. Match desktop automatically (recommended). After the initial request, Noctalia 5.8 handles subsequent wallpaper, colour, mode and font changes using shell.greeter_sync.auto_sync. The installer enables the packaged Noctalia Greeter appearance-only rule for the installing account. This is persistent and permits programs in that active local session to update the shared greeter appearance without another prompt. It does not enable automatic sign-in.
2. Apply Umbra theme once. Only the initial update is requested. Later changes still affect the desktop and lock screen.

Umbriel launches the static first-login check. Orbit uses its existing sync job. Both require global wallpaper support. Approve only expected authentication prompts. Only the automatic choice requests a managed permission. Appearance sync leaves PAM alone. Choosing automatic keyring unlock separately changes greetd PAM. A submitted request is consumed even if declined. Search Noctalia settings for Auto-Sync Greeter to change the selection later. Verify after logout. Existing greeter state is backed up alongside the greetd configuration. Restore the VM snapshot for full recovery.

## Remote access

Umbra leaves SSH setup to the administrator. It offers no server or SSH Launcher installation, never enables or disables sshd and leaves existing access in place. A full Arch upgrade may still update installed packages. Use a local console or an already configured SSH connection. If you enable remote access separately, restrict it to trusted networks with your firewall and verify authentication settings.

## Appearance authorization and recovery

Noctalia 5.8 owns automatic sync. Umbriel only starts the session. Greeter 1.7.3 and Polkit 128 on UmbraLab passed checks for the active desktop, SSH and an unrelated program. The installer checks the packaged action ID, helper path and --sync argument before using the upstream command. It stops on an unknown prior state. Failed installation attempts remove only a newly requested grant. One-time mode preserves any pre-existing authorization.

To return to prompted sync, run the following as the desktop user. This does not reset the last applied appearance.

    sudo noctalia-greeter passwordless-sync disable "$(id -un)"
    sudo noctalia-greeter passwordless-sync status "$(id -un)"

To also stop future sync requests, turn off Auto-Sync Greeter in Noctalia's Lock Screen settings. Review [upstream authorization](https://docs.noctalia.dev/greeter/sync/) before deploying on a shared machine.

## First-login checks

Umbriel 1.1 session readiness can precede a successful Noctalia 5.8 wallpaper read. The UmbraLab journal showed an initial temporary read error on Virtual-1 followed by successful event-driven syncs. Retry only transient wallpaper queries up to three times. Writes and permanent errors still fail immediately. Check the login unit after reboot as a later path event can succeed independently.

Arch lists python-gobject as optional for power-profiles-daemon. The selected power integration uses powerprofilesctl and therefore requires that binding. Verify with powerprofilesctl get without changing the selected profile.

## VMware guests

On VMware Workstation with 3D acceleration enabled, Noctalia Greeter 1.7.3 presented its first frame, then exited with a DMA-BUF handle close error and a Wayland protocol error. This repeated on Arch Linux 7.3.11 (standard and Zen) and 6.18.71 LTS with Mesa 26.3.3 and wlroots 0.20.3. A software-rendered greeter allowed login on Zen, but the Umbriel 1.1.0 session still had a black screen and no visible Noctalia 5.8.0 bar. A [proposed vmwgfx fix](https://lkml.rescloud.iu.edu/2609.2/05383.html) describes a matching failure. We have not verified the fix on this guest.

For a first trial, QEMU/KVM with VirtIO graphics worked in our Arch VM. If testing VMware, take a snapshot and keep console access. Run `bash install.sh --plan` to preview the route. When `systemd-detect-virt --vm` reports `vmware`, both installation routes require an interactive y or yes. Enter or noninteractive input cancels before installation. This check covers VMware guests regardless of graphics adapter. It leaves rendering settings unchanged and does not block status, verification, Orbit controls or removal.

## Optional GNOME Keyring

Fresh Noctalia Greeter installs offer GNOME Keyring and libsecret when
the installer finds no existing provider, keyring storage or PAM setup.
The recommended choice adds two optional rules to /etc/pam.d/greetd.
Password login unlocks the user's matching Login keyring. Applications
in the session can request its secrets. Choose Skip to manage this yourself.
Alongside installs leave credentials alone. Existing
wallets are never migrated. This does not synchronize password changes.

The review lists the choice before package installation. The installer
checks the packaged greetd rules before editing them. On an unexpected
configuration it stops without replacing PAM. Packages may remain installed.
The greeter backup contains pam.original and pam.enabled when configured.
After a failed installation Umbra restores PAM only if it still matches
the installed copy. For manual rollback, set B to the printed greeter
backup directory and run the following from a separate working session.

    sudo cmp "$B/pam.enabled" /etc/pam.d/greetd && sudo cp -a "$B/pam.original" /etc/pam.d/greetd

Keep the backup and keyring data. After a password login, check for
`b false` before using a secret-consuming application.

    busctl --user get-property org.freedesktop.secrets /org/freedesktop/secrets/collection/login org.freedesktop.Secret.Collection Locked

An existing keyring with a different password may still prompt.

## Personal terminal

On fresh Recommended and Personal desktops with Personal shortcuts, Umbra
seeds Alacritty with 9 pt JetBrains Mono Nerd Font, 80% opacity, dynamic padding and live
reload. Existing TOML configurations are preserved. Minimal keeps native defaults.
Noctalia generates the palette separately at `~/.config/alacritty/themes/noctalia.toml`.
If Alacritty opened before that file existed, open a new window to check the colours.
The seeded file participates in normal desktop rollback.

## Terminal startup

Fish profiles check the active fish_greeting function for a direct Fastfetch or Neofetch command. Check one banner in a new terminal with and without CachyOS Fish defaults. Arbitrary scripts and wrappers are outside this check.

All fresh desktop choices include Fastfetch on normal terminal startup,
including Minimal. Existing terminal files are preserved. With Personal
shortcuts on Recommended or Personal, Alacritty runs Fish with a compact
Starship prompt, Eza listings, Bat for manual pages and a Nerd Font.
Kitty and Minimal use the login shell. SSH and direct commands stay unchanged.
Open a new terminal to verify one greeting. Use desktop rollback for new
configuration files. Package installation is separate. Alongside sessions
continue to use the host terminal setup.
