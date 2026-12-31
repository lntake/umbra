# Changelog

## Unreleased

- Fetch selected Settings and Keybinds plugins for alongside profiles when no compatible local copy exists. Check plugin features and Umbriel launcher compatibility across updates.
- Detect more desktop and login manager packages, saved configurations and custom session directories before selecting a fresh installation.
- Offer missing alongside desktop packages through pacman before session registration. Keep the existing login manager.
- Explain first-login plugin timing and add optional app transparency guides.
- Keep all six Orbit shortcuts during guided installation so rotation works when a second favourite is installed.
- Group background apps in a detached Noctalia tray drawer with 75% background opacity.
- Align the bundled Orbit wave across adjacent displays on fresh installs. Keep separate rows independent and preserve the original renderer.
- Run the first Noctalia Greeter sync once every enabled display has a stable, validated Orbit snapshot.

- Offer CachyOS helium-browser-bin on fresh installs and preselect Helium for Personal when available. Default to synchronizing Helium colours with Noctalia when Helium is selected.
- Enable Noctalia Greeter on every fresh install. Start the packaged greetd service last, including from tty1. Schedule optional LocalSend setup at first desktop login.
- Reuse Fastfetch or Neofetch from a Fish greeting in Umbra terminal profiles.

## v0.3.0

Umbra v0.3.0 brings a guided installer to Arch Linux and a separate Wayland session for compatible existing desktops. Both use Umbriel, Noctalia and Luciole.

### Choose how to install

- **Fresh Arch** — review the desktop, shortcuts, keyboard layout, browser and plugins before approving a full system upgrade. Set up Noctalia Greeter or start directly from a local console. Eligible fresh greetd installs can unlock GNOME Keyring at password login.
- **Existing desktop** — add an isolated session with private Umbriel and Noctalia settings. Keep the existing login manager. Choose a clean profile or import supported settings. The original desktop stays available.

### Desktop changes

- Fastfetch opens with every fresh terminal preset, including Minimal. Themed Personal terminals include Fish, Starship, Eza, Bat and JetBrains Mono Nerd Font.

- Fresh themed installs with Personal shortcuts include Alacritty preferences and import Noctalia’s palette. Existing terminal settings are preserved.

- Choose Standard with Kitty or Personal with Alacritty. Select US or Swedish independently. Use Super+Shift+K to see shortcuts.
- Notifications and on-screen controls follow the focused display. Media volume and Now Playing overlays are off. The audio visualizer stays visible during quiet passages. New profiles use a 300 ms lock-screen fade.
- Orbit can start at login, switch between animated and static wallpaper and respond to power-saver mode. Fresh animated installs default to 30 FPS.
- Choose community plugins individually. LocalSend Plus builds its controller after setup, with visibility hidden and automatic acceptance disabled.

### Before installing or upgrading

Run `bash install.sh --plan` from the checkout. Check the route before making changes. Take a snapshot before a fresh trial. If an existing desktop reports `fresh`, stop.

- **Migration** — `desktop.py validate` and `deploy` now default to portable profiles. Use `--legacy` for the old workstation workflow. Read the migration guide before updating legacy Orbit links. Existing profiles keep their settings.
- **Recovery** — monitor imports accept display settings only. Rollback preserves unverified edits when backup metadata is missing. Greeter setup checks the saved configuration before replacing or restoring it. Package upgrades remain installed after file rollback.
- **Permissions** — the installer leaves SSH and firewall configuration to you. Automatic greeter sync grants ongoing permission to update the shared login appearance. Optional plugins run as your account. LocalSend can listen on the network even when hidden. The reviewed optional controller still uses four yanked dependency versions. See the [dependency review](docs/community.md#localsend-on-first-login) before enabling it.
- **Limitations** — fresh Orbit setup targets one display. The separate session route has been tested with three. VMware guests can encounter a blank greeter or desktop. Start with a disposable QEMU/KVM guest if possible.

[Fresh installation](docs/fresh-install.md) · [Alongside installation](docs/session-integration.md) · [Migration and recovery](docs/portable-deployment.md) · [Plugin permissions](docs/community.md)

Umbra’s original files are available under the MIT License. Third-party projects retain their own licenses. Umbra is provided as is, without a commitment to support or maintenance.

## Earlier development log

The entries below preserve the original development history across milestones. The release summary above describes the current behavior.

- Limit monitor imports to display settings. Preserve unverified files during rollback when backup metadata is missing.
- Check greetd configuration before replacement and recovery. Schedule optional LocalSend setup after greeter checks or just before direct launch.
- Offer GNOME Keyring automatic unlock on fresh greetd installations, with a PAM backup and recovery on startup failure.
- Mark default choices and review fresh installation settings and plugin selections before the download and system upgrade. Require explicit confirmation.
- Choose US or Swedish independently of shortcuts. Adjust resize keys for the chosen layout in newly generated profiles.
- Hide idle media while keeping the visualiser visible. Follow focus for notifications and OSDs and disable Now Playing and Media Volume OSDs.
- Hide only the expected successful Umbriel validation message during alongside login. Keep warnings and failures visible.
- Quiet successful dependency checks during alongside login. Errors still stop startup. Existing launchers remain valid for verification and removal.
- Keep the audio visualiser visible when idle and use a 300 ms lock/unlock fade on new guided and alongside profiles. Offer shared Noctalia Greeter sync separately during alongside installation.
- Warn before fresh and alongside installs on VMware. Require explicit confirmation and keep planning and recovery available.
- Explain first-login widget delays and show LocalSend build and verification progress. Keep transient Noctalia readiness failures quiet during Orbit startup and report persistent errors.
- Keep Enable first and Skip second for all fresh-install plugin prompts. Enter retains the recommended defaults.
- Remove SSH provisioning and SSH Launcher selection. Preserve existing SSH access. Explain plugin, LocalSend and greeter permissions.
- Use automatic legacy display placement, preserve private layouts and resolve Orbit through a per-user link. Existing legacy users should read the migration notes in docs/portable-deployment.md before upgrading.
- Check installer arguments, numbered profiles, user services and greeter file conflicts before fresh package changes. Cancel the pending theme request if greeter startup fails. Validate guided Noctalia settings and support identical guided redeployment.
- Check new backups for later edits before rollback. Correct private upgrade file records, cursor and media imports, optional Orbit selection and diagnostics.
- Handle a first login on power saver before Orbit has a PNG. Queue private power changes behind renderer operations.
- Correct the standalone trial instructions, missing bar verification and optional Fish notification handling.
- Recommend Umbriel Settings and Keybinds independently. Point shortcut search at the private profile and scan included bindings.
- Recover private Orbit after monitor rearrangement. Retry a failed animation with a single toggle when power saver is off.
- Start clean Standard and Personal workspaces in Dwindle tiling. Preserve imported layout choices.
- Offer Umbriel Settings separately and let clean alongside users choose Standard or Personal. Use a compact Simple launcher and show track and artist without hovering. Recognize empty lock wallpaper output in verification.
- Offer one choice between a fresh Standard profile and importing existing Umbriel and Noctalia settings. Keep custom Umbriel includes in the original session.
- Restore upstream Orbit settings for private sessions, group tray icons and support the native Umbriel Settings widget.
- Consolidate private colour templates, dock and wheel preferences, optional existing browser policy sync, LocalSend Plus and session Orbit controls.
- Add a numbered alongside session trial with private Noctalia settings and optional row-based Orbit animation. See docs/session-integration.md.
- Offer searchable shortcuts, Umbriel Settings, and optional LocalSend Plus with a hidden receiver. Reorder the bar, compact To Do and add native audio and Bluetooth widgets.
- Add a compact bar with date and time and individual opt-in choices for Cat, To Do and Sticky Notes.
- Use the packaged appearance-only authorization for automatic greeter matching. One-time matching grants no new permission.
- Theme the lock screen and greeter on guided installs with automatic or one-time matching.
- Add a fresh Arch installation trial with preset selection and immediate graphical startup. See [fresh installation](docs/fresh-install.md).
- Add the portable Orbit renderer drop-in and single-display VM provisioning steps for standalone Orbit v0.2.0.
- Document the Arch package resolution for both presets and keep the stock session test separate from portable configuration installation.
- Change validate and deploy to portable defaults. Use --legacy for workstation files. Add preset selection, optional outputs, conflict checks and recovery. See [deployment](docs/portable-deployment.md).
- Extend Standard navigation and output controls, simplify Personal and add Swedish resizing, zoom and size cycling. See [presets](docs/keyboard-presets.md).
- Align Personal playback and speaker keys with Standard through Noctalia, including while locked.
- Add [portable keyboard presets](docs/keyboard-presets.md) with Standard selected by default and Orbit shortcuts included in both Standard and Personal.
- Wait for Umbriel to map Orbit before suppressing the native wallpaper on the single-output trial.
- Add opt-in single-output Orbit background ownership and exit cleanup. See [native surfaces](docs/orbit-surfaces.md).
- Add optional Noctalia power profile handling for portable Orbit. See docs/orbit-power.md.
- Order optional Orbit login recovery after the Umbriel session target for the portable Orbit trial. See docs/orbit-portable.md.

- Add optional event-driven Orbit snapshot sync trial, with native output discovery, validated persistent PNGs and systemd path units. Preserve the legacy watcher. See [portable Orbit](docs/orbit-portable.md).


- Added optional Noctalia browser colour integration, offline tests and removal instructions.
- Documented the stock Arch desktop trial, optional terminal examples and the workstation display limitation.


- Use Noctalia for screenshots, annotation and colour picking. Remove Omasnap integration and its deployment prompt. See [Capture tools](docs/capture-tools.md).

- Added Static wallpaper mode with Super+Alt+A, optional notifications and watcher restart support. See [Orbit animation](docs/orbit-animation.md).

- Added Orbit 30/60 FPS cycling with Super+Ctrl+Alt+A, optional notifications and recovery records. See [Orbit FPS](docs/orbit-fps.md).

- Add searchable spawn descriptions and Super+Shift+K for native shortcut help. Document the optional community panel.

- Support explicit --monitors for validation and deployment. Drop the Swedish locale gate and move Radeon gaming checks behind --radeon-gaming.

- Add Linux hardware inventory, optional Umbriel display checks and create-only private detected.toml generation.
- Deploy Noctalia fragments including dock, icons and native polkit authentication. Preserve matching links and scope rollback to each deployment.
