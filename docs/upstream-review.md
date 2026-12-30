# Umbra upstream review

19 December 2026 · v0.3.0 development · Arch family

This is a decision record, not a deployment. Baseline evidence includes the
initial checkout archive, deployment and bindings patches, fish functions,
hardware script, Orbit portal and CLI tests, and live desktop reports through
the animation shortcut. The initial review used 6c4050e plus local
animation changes. Reconcile archived files with the actual branch before
removing anything. Shell observations cover Noctalia 5.8.0, Umbriel 1.1.0,
Luciole 1.2.0 and Orbit control API v1. Umbriel links track current upstream.
Confirm commands and schemas on the installed build.

## Decision record for future changes

Use this in existing documentation or a commit body. Keep it proportional.

- Behaviour and affected files
- Umbriel version, capability and evidence
- Noctalia version, capability and evidence
- Other provider and unmet requirement
- Native setting, adapter, retained fallback or retirement, with reason
- Verification, migration of user state, rollback and retest trigger

Do not paste serials, private paths, raw IPC dumps, plugin state or secrets.
A native feature with the same name may differ in behaviour. Test parity.

## Display, hardware and session

| Area | Decision and verification |
|---|---|
| Generic displays | Change the generic installer to allow automatic outputs. Current layout validation requires a nonempty output table. Keep strict validation for explicitly supplied profiles. Test a clean home with no profile, an explicit profile and an existing customized layout. Preserve live settings and recovery. |
| Hardware capture | Keep optional Linux inventory, redaction and profile comparison. Avoid boot-time scans or runtime decisions driven by old snapshots. Leave drivers, input, scaling and hotplug to Umbriel. Keep Radeon gaming diagnostics opt-in. |
| Output parser | Prefer Umbriel outputs JSON after verifying installed schema. Filter enabled connectors, whitelist fields, compare refresh in integer mHz and keep text compatibility until tests pass. Disabled and sleeping outputs differ. Never persist full output identity. |
| Output events | Test Umbriel IPC outputs subscriptions, reconnect and initial state. Ignore focus-only updates. Do not select wallpaper by pointer focus or XWayland primary. Display events do not prove a new Orbit PNG exists. |
| KDE import | Keep kscreen-doctor as an explicit migration option only. Avoid writing the tracked generic layout on ordinary installs. Preserve the existing KDE session, login manager, bootloader and EFI. |
| Workspaces, input and shortcuts | Use native Umbriel bindings, includes, window rules, startup and validation. Keep one definition per chord. Native cheatsheet is the baseline. Searchable community help stays optional with consent. Verify search, included files and descriptions before changing that choice. |
| Session startup | Check Umbriel session target and service lifecycle before adding autostart entries. Keep a single owner for each service. Test login, logout, watcher restart and unrelated sessions. |

Sources · [outputs](https://docs.noctalia.dev/umbriel/outputs/) · [IPC](https://docs.noctalia.dev/umbriel/ipc/) · [keybinds](https://docs.noctalia.dev/umbriel/keybinds/)

## Shell, applications and appearance

| Area | Decision and verification |
|---|---|
| Launcher, dock, bar, widgets, clipboard, notifications and session controls | Retain Noctalia components and IPC. Preserve personal choices. Do not build replacements. Compare media and microphone actions against existing playerctl and wpctl behaviour before reducing packages. |
| Colour picker | Native color-pick verified on Noctalia 5.8.0. |
| Screenshots | Use the verified Noctalia region editor and native IPC. Keep bilingual OCR separate. See [capture tools](capture-tools.md). |
| App launch and discovery | Keep Luciole and user-selected apps as choices. Check app-ID targeting and native focus-or-launch parity before changing the Obsidian helper. Keep appids as optional dock diagnostics only. Prefer the system default browser generically, with Helium opt-in. |
| Authentication | Use Noctalia's polkit agent in Umbriel. Verify one agent after fresh login. Preserve other sessions' agents. |
| Themes | Use built-in Alacritty, Luciole and Umbriel templates where supported. Treat removal of conflicting terminal colours as a backed-up migration only. Check native browser support before retaining any custom hook. Isolate the existing machine-wide Helium policy from generic deployment. |
| Preferences and plugins | Use Noctalia TOML fragments and built-in plugin management. GUI state wins. Keep curated private preferences separate. Test lists, missing widgets, plugin IDs and updates in a clean home. Review each community source before recommending it. Skip declined dependencies. Never copy raw settings.toml or manage the plugin cache. |

Sources · [configuration](https://docs.noctalia.dev/noctalia/v5.8.0/configuration/) · [IPC and picker](https://docs.noctalia.dev/noctalia/v5.8.0/ipc/media-and-ui/) · [screenshots](https://docs.noctalia.dev/noctalia/v5.8.0/desktop/screenshots/) · [plugins](https://docs.noctalia.dev/noctalia/v5.8.0/plugins/) · [templates](https://docs.noctalia.dev/noctalia/v5.8.0/theming/app-theming/) · [polkit](https://docs.noctalia.dev/noctalia/v5.8.0/getting-started/faq/)

## Orbit and power

| Area | Decision and verification |
|---|---|
| Static backgrounds | Noctalia owns per-output assignment, transitions, static rotation and palette generation. The global wallpaper-set call writes every connected output and default. Preserve existing per-monitor choices before using it. Test per-output restoration, unplug and stale files. |
| Animated backgrounds | Orbit owns rendering, shader catalog, settings, target FPS and its service. Use its upstream installer and control API. The optional Noctalia launcher opens settings. Recheck upstream features before adding a second controller. |
| Portal | Keep the verified 30/60 switch and static handoff while no equivalent full transaction is verified. Preserve pending settings, lock, snapshot validation, all-output readiness and recovery. Test fresh login while static and a failed renderer start. Current watcher restart testing does not cover login. |
| Watcher | Replace the fixed connector assumption first. Check for native snapshot notifications before changing polling. Retain the bridge until palette updates and static mode work together. Keep the last valid wallpaper during output changes and do not write when unchanged. |
| Favourites | Fish fav and portal both interpret favourites. Check Orbit support first. Otherwise share one parser and user-owned writable file outside Git, with a reversible import of existing entries. Static image rotation is a different operation. |
| ThinkPad power | Use existing UPower and power-profile services where available. Check shell hooks before writing automation. Keep any adapter limited to translating user preferences into Orbit actions. Test AC changes, missing providers, suspend, manual overrides and undocking. No battery thresholds chosen yet. |
| Lock and greeter | Prefer Noctalia lock and supported greeter sync on the intended ThinkPad only. Check requirements and authentication. Use validated wallpaper-only assets. Preserve the desktop login setup. Do not enable passwordless sync as a default. |

Sources · [Orbit](https://github.com/CleanShirtUK/orbit-wallpaper-engine) · [wallpaper](https://docs.noctalia.dev/noctalia/v5.8.0/desktop/wallpaper/) · [power](https://docs.noctalia.dev/noctalia/control-center/) · [lock and greeter](https://docs.noctalia.dev/noctalia/v5.8.0/lockscreen/)

## Deployment and release

Keep Umbra's cross-component validation, backups, owned-file manifest,
rollback and recovery tests. Delegate package installation to Arch tools and
service management to systemd. Avoid new package, plugin and synchronization
managers. Use optional presets and explicit host overrides. Test generic
installation without private files, a second deployment, upgrade and rollback.
Inspect the actual checkout for stale scripts, absolute paths and dependencies
before removal. Review private history separately before public release.

First trials in order are native colour picking, structured output discovery,
then automatic generic display configuration. Verify each separately and keep
the working desktop untouched during trials.

## 20 December 2026 · Arch laptop trial

This update supersedes earlier capture and browser recommendations. Native
Noctalia capture replaced Omasnap in 226a414. Keep OCR optional. Umbriel 1.1
managed the internal display without a monitor file. The legacy installer
still assumes a desktop layout. See [the stock route](arch-desktop.md).

Noctalia 5.8 handles palette generation, GTK CSS, terminal templates and
post-hooks. The GTK trial produced dark mode but no clear change to the
Helium tab strip. Chromium accepted BrowserThemeColor and refreshed a
manual change live. The [optional integration](helium.md) restricts the
privileged write to a single colour. Umbriel requires no additional binding,
daemon or browser policy privileges. Verify both ends after upgrades.

## 20 December 2026 · Orbit on PortCube

Stock Orbit v0.2.0 (dfbf5e2) compiles and renders on Umbriel 1.1.0 with
Intel Iris Xe. Its AMD-style gpu_busy_percent counter is absent on this
laptop. Keep the upstream governor, but do not assume energy management.
UPower and power-profiles-daemon are active; no additional power manager
is needed for the planned trial. Noctalia 5.8.0 exposes native wallpaper,
power-profile and greeter-sync commands; use these before adding glue.

The fixed cache directory, atomic PNG replacement, idle snapshot behaviour
and systemd path monitoring with a two-second settling interval were
verified on PortCube. See [portable Orbit trial](orbit-portable.md) for
the opt-in sync, dependencies, limits, acceptance tests and rollback.
Keep legacy watcher and GABECUBE configuration untouched until parity.

## Alongside import selection · 27 December 2026

Umbriel 1.1.0 uses the staged configuration and its includes. Noctalia 5.8.0
uses separate configuration, data and state roots. See the upstream links
above, umbriel/portable/config.toml and the validation calls in session.py
and session_appearance.py. Neither application's configuration selects which
host files Umbra copies. One prompt controls both imports. Declining uses the existing Standard
profile and the default Noctalia appearance. Keep the import checks and both native validators. Orbit and
package selection are unchanged.

Run python -IB tests/test_session_integration.py. On Arch, test an additional
optional include in a disposable host profile. Decline import, verify automatic
outputs and Standard shortcuts, then remove the session as documented in
session-integration.md. Confirm the original files are unchanged. Opting in
should reject the extra include before registration. Native validation and
login still require testing on the target versions.

## First-login usability · 27 December 2026

GABECUBE tested Umbriel 1.1.0 and Noctalia 5.8.0. Umbriel selects the preferred
mode on fresh [outputs](https://docs.noctalia.dev/umbriel/outputs/), which can
leave a 180 Hz display at 60 Hz. Keep hardware choices private. Offer the
existing Umbriel Settings widget separately with consent. Alongside still
requires a trusted local copy of 0.2.1. Minimal retains the native bar.
Reuse the native [launcher](https://docs.noctalia.dev/noctalia/v5.8.0/launcher/)
and media widget options. Noctalia owns presentation. Umbriel owns layout keys.
Use the existing shortcut presets and private helper paths. Check the launcher,
paused track, Outputs panel and layout key after login. Run the community,
session integration and first login tests. Use the existing removal procedure
for a private session or restore the deployment backup on a fresh setup.

The tested clean desktop started in Scrolling and left unused space.
Umbriel 1.1 owns window placement. Use its native [layout mode](https://docs.noctalia.dev/umbriel/layout/)
with Dwindle in the portable template. Noctalia needs no placement hook.
Test one and two ordinary tiled windows and cycle layouts on each preset.
Imported compositor files bypass this template.

## Private Orbit after display changes · 27 December 2026

GABECUBE, Umbriel 1.1.0, Noctalia 5.8.0 and Orbit v0.2.0. Umbriel
reports enabled logical output rectangles. Noctalia provides per-output
background control. The local adapter for Orbit dfbf5e24 uses startup
coordinates and generates the wave shader per row. Changing these inputs
requires regenerating the private canvas. A renderer exit alone does not
prove the layout changed. Compare the output rectangles, keep the same
session and worker, check static ownership and bound retries. Do not retry
unrelated crashes. See session-integration.md for the hardware check.
Use the private Orbit off command to remain static.

## Shortcut discovery and displays · 27 December 2026

Umbriel 1.1.0 loads custom shortcuts through includes. Noctalia 5.8.0
manages bar widgets and plugin preferences. The [Keybinds 1.7.1 settings](https://noctalia.dev/plugins/community/umbriel-keybinds)
default to no include scanning and may discover the original desktop when
the compositor uses a private configuration. Keep scan_includes enabled
and set config_path to the private config.toml for alongside sessions.
Use native discovery on fresh installs. No separate scanner is needed.
Verify using the keyboard button, search for the layout shortcut and open
Settings → Outputs. To opt out, decline either prompt or remove its widget
and disable the plugin. Minimal keeps the native bar.

GABECUBE user confirmed automatic Orbit recovery after moving a monitor
and restoring the stacked layout in Umbra 5. Mixed DPI remains unverified.

## Installer choices and legacy migration · 27 December 2026

Umbriel 1.1 owns automatic output placement and exposes enabled connectors with outputs --json. Orbit v0.2.0 names snapshots by connector. Legacy paths use systemd %h and a per-user link so the repository can live anywhere. Noctalia 5.8 owns plugin downloads, template rendering and greeter appearance sync. Keep the existing prompts and automatic matching default, explain the active local grant and retain one-time matching. Neither desktop requires remote login. Remove both SSH choices while preserving existing remote connections. The [LocalSend Plus catalogue](https://noctalia.dev/plugins/community/localsend-plus) describes the locked controller build. See community.md for remaining review work, helium.md for unprivileged alternatives and portable-deployment.md for migration and recovery.

## Deployment and recovery review · 27 December 2026

The [Arch Umbriel 1.1.0-2 package](https://archlinux.org/packages/extra/x86_64/umbriel/)
ships the expected start-umbriel launcher and user units. The launcher checks
the user manager with systemctl --user show-environment. Orbit and LocalSend
need that manager during setup. Umbra owns detection, registration, private
file selection, update records and file rollback. These decisions precede
compositor startup. Keep using native optional includes and validation.
Neither desktop component tracks which files the installer replaced.

[Noctalia 5.8.0-1](https://archlinux.org/packages/extra/x86_64/noctalia/)
validates a directory without loading saved GUI overrides. Its stock export
can include a media widget without an audio visualizer. Import that layout
without requiring both. Retain the compact launcher on clean profiles.
Private imports follow XDG_CONFIG_HOME for the optional compositor theme.
Keep Noctalia in charge of wallpaper and native power hooks. Orbit v0.2.0
cannot supply a snapshot until started. Reuse the initial guided colour,
the existing sync job and its PNG checks. Serialize private power events
with renderer changes and check the session again after waiting. Fish
diagnostics and optional notifications need no compositor changes.

From a clean checkout run `python -IB -m unittest discover -s tests`,
`python -IB test_session_route.py`, `python -IB tests/portable.py` and
`python -IB tests/test_keyboard_presets.py --native`. The tests need Git,
Python 3.11+, Pillow, Bash and Umbriel. See the fresh, alongside, portable
recovery and power guides for live checks and removal. Retest after any
launcher, configuration schema, plugin or renderer change. Native validation
does not exercise login, logout or rendering.

## Fresh plugin prompts

Umbra collects choices before Umbriel 1.1 or Noctalia 5.8 starts. Keep
Noctalia's plugin management and the existing defaults. Only the default
number varies between prompts. Run `python -IB tests/test_community.py`
to verify the menu order and selections before deployment.

## First-login diagnostics · 27 December 2026

Umbriel 1.1 owns session startup. Its session target can precede usable Noctalia IPC. Noctalia 5.8 provides notification-show and config-get. Probe wallpaper.enabled read-only with a short timeout within the existing readiness loop. A false value is a valid reply. Keep the existing layer check before changing surfaces. No writes are retried. Test with tests/test_orbit_login.py and tests/test_first_login.py. See community.md for build timing and upstream dependency review.

Orbit v0.2.0 logged the same fallback palette status every five seconds on the VM. The portable drop-in intentionally removes the Hyprland palette path. Do not change colours to silence a status message. The [systemd LogFilterPatterns option](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html#LogFilterPatterns=) only supports system services. Keep renderer diagnostics intact and request upstream logging on state changes. To inspect genuine errors without changing journal retention, run:

    journalctl --user -b -u orbit-wallpaper-engine.service --no-pager -o cat | grep -Fxv 'palette: following disabled; using configured fallback colours'

For rollback restore the prior checkout revision. New setup messaging applies to new installs. Existing linked portable helpers pick up the prior behavior at next login. No extra persistent units, plugin overrides or dependencies are added.

## Desktop preferences · 29 December 2026

Noctalia 5.8.0 owns the bar, lock effects and appearance sync. Umbriel
1.1.0 manages the session and outputs and needs no animation changes.
The live profile had twelve lock effects at 1500 ms and auto-sync off.
Native greeter sync on 1.7.3 wrote the palette and all three wallpapers.
Use the same lock defaults in both installers and set idle visibility in
the shared bar. Imported bars without a visualiser retain their layout.

Alongside installation offers automatic sync when noctalia-greeter is
available. Default No leaves the shared greeter alone. Yes publishes the
wallpaper before login on sync and relies on existing authorization.
No PAM or Polkit changes. Fresh installs retain their once/auto choice.

Existing profiles can use these commands inside the intended session.
Record previous values with noctalia msg config-get before changing them.

    noctalia msg config-set widget.audio_visualizer.show_when_idle true
    noctalia msg config-set lockscreen.transition '["fade"]'
    noctalia msg config-set lockscreen.transition_duration 300

Only for users who want to update the shared greeter, enable automatic
sync and publish the current appearance once.

    noctalia msg config-set shell.greeter_sync.auto_sync true
    noctalia msg greeter-sync

Check silent playback, lock and unlock, and the next normal login.
Verify automatic propagation after changing the theme. To undo, restore
the recorded values with config-set and sync from the original desktop
to replace shared images. Existing profiles are never rewritten by Git.

## Installer review and desktop defaults · 29 December 2026

The UmbraLab trial used Umbriel 1.1.0 and Noctalia 5.8.0. Umbriel owns
keyboard layout and keysym matching. The shell owns the media widget,
notification toasts and OSD kinds. See [Umbriel keybinds](https://docs.noctalia.dev/umbriel/keybinds/)
and the [Noctalia manual](https://docs.noctalia.dev/noctalia/).
Use native TOML. Umbra adapts only new binding templates and reviews its
own installer choices. No additional services or dependencies.

Check a fresh default and all-enabled review, cancellation, and both layouts
with each preset. Pause and resume playback and check focus on two displays
using new notifications and OSDs. Existing popups stay on their original
display. To undo, restore the previous settings or the pre-install VM snapshot.
Changing the checkout does not migrate installed profiles.

## Credential storage · 30 December 2026

[Noctalia Greeter](https://docs.noctalia.dev/greeter/troubleshooting/)
documents the optional PAM auth rule and session auto_start rule for
greetd. Umbriel 1.1.0 starts the desktop after authentication. No extra
compositor hook, daemon or password handling is needed. UmbraLab with
Noctalia Greeter 1.7.3, greetd 0.10.3 and libsecret 0.21.8.2 passed a manual
trial across two password logins. The Login collection was unlocked and a
disposable credential survived reboot and was cleared. Fresh Personal at 542b17d also passed
on UmbraLab with GNOME Keyring 1:51.1-1. After reboot, the Login collection
was locked before graphical login and unlocked after password sign-in. See the fresh guide for undo and checks.

## Installer recovery review · 30 December 2026

[Umbriel](https://docs.noctalia.dev/umbriel/) 1.1.0 validates compositor
configuration. [Noctalia](https://docs.noctalia.dev/greeter/sync/) 5.8.0
and its Greeter 1.7.3 handle appearance sync. Umbra owns the monitor import
boundary, deployment manifest and changes to greetd 0.10.3 configuration.
Check those files before writing or restoring them. Keep native validation
and user-owned monitor layouts. The pre-release tests in test_layout.py
and tests/portable.py cover missing metadata and later edits.

[systemd-run](https://man.archlinux.org/man/systemd-run.1.en) starts detached
services independently of the calling installer. Submit the selected LocalSend
job on first desktop login. Use Type=exec
to detect a failed executable launch. See tests/test_greeter_recovery.py for
simulated failure cases. Repeat a fresh greeter install on a disposable VM
after changing this sequence. See the [fresh guide](fresh-install.md) and
[rollback procedure](portable-deployment.md#recovery) to undo changes.

## v0.3.0 release scope · 30 December 2026

The release metadata covers Umbra’s own files. [Umbriel](https://docs.noctalia.dev/umbriel/)
1.1.0 continues to own the compositor and [Noctalia](https://docs.noctalia.dev/greeter/sync/)
5.8.0 and Greeter 1.7.3 continue to own appearance sync. Their licensing and
runtime behavior are unchanged. Orbit and community plugins are obtained
separately. Check the release diff against the audited installer before tagging.
Only LICENSE, README.md, CHANGELOG.md and this review should differ from that
tree. Reverting the release metadata commit changes no installed configuration.

The [LocalSend Plus catalog](https://noctalia.dev/plugins/community/localsend-plus)
still lists 1.5.1 and describes a locked Cargo build. A newer controller
lockfile could not be verified. Keep the opt-in choice and existing source
digest check. The [four dependency warnings](community.md#localsend-on-first-login)
remain open. The successful 184.6 second build and hidden restart on the
fresh Personal trial do not establish live network transfer behavior.

## Personal terminal · 30 December 2026

Umbriel 1.1.0 launches Alacritty. On the fresh cee70e3 trial Noctalia 5.8.0
wrote only the import before its palette appeared. Keep its template and
use [native Alacritty settings](https://alacritty.org/config-alacritty.html)
for font and window preferences. No colour overrides or new startup hooks.
See the fresh guide for verification and recovery. This follow-up changes
the installer beyond the earlier metadata-only commit.

## Terminal startup

Umbriel 1.1.0 launches the selected terminal. Noctalia 5.8.0 supplies the
palette. Use native [Kitty shell](https://sw.kovidgoyal.net/kitty/conf/) and
Alacritty terminal.shell settings for Fastfetch, and Fish --init-command
for the Personal prompt. No login shell changes or duplicate Fish greeting
files. Verify new windows and rollback as described in the fresh guide.

## Fresh console login and Fish greeting

The release baseline uses Umbriel 1.1.0 for the session and Noctalia Greeter
1.7.3 for login. Neither owns console arbitration. The greetd 0.10.3 setup
uses VT1. The [service](https://github.com/arush-sal/greetd/blob/master/greetd.service)
conflicts with getty on that VT. Follow the [Noctalia installation guide](https://docs.noctalia.dev/greeter/installation/)
using the packaged session wrapper. Split enable and start so boot checks
and rollback finish before systemd takes over tty1. Leave an unrelated
occupied console alone. The existing first-login request schedules optional
LocalSend. No new persistent services or SSH dependency. Test tty1, free tty2
and recovery as documented in fresh-install.md. Recheck installed units.
[CachyOS Fish](https://github.com/CachyOS/cachyos-fish-config/blob/main/cachyos-config.fish)
defines a Fastfetch greeting. Preserve it and skip the additional terminal
command. Restore the previous terminal profiles to undo the check.

## Fresh browser selection

The [CachyOS package](https://packages.cachyos.org/package/cachyos/x86_64/helium-browser-bin)
is available in the cachyos repository. Use pacman for discovery and installation.
Umbriel 1.1.0 already uses GIO launch commands and Noctalia 5.8.0 pins
desktop IDs. Reuse those interfaces for helium.desktop or helium-browser.desktop.
Recheck the installed desktop file on hardware. The existing optional Noctalia user
template and post-hook use Chromium BrowserThemeColor with dynamic refresh.
The CachyOS package listing matched the earlier 0.23.4.1-1 test version.
Preselect Enable for Helium colour sync and show the choice before final confirmation. Verify the policy
and two live updates using helium.md. No new daemon or alongside change. See fresh-install.md for verification.

## Fresh Orbit rows and first greeter sync

[Umbriel outputs](https://docs.noctalia.dev/umbriel/outputs/) provide the
logical layout. [Orbit v0.2.0](https://github.com/CleanShirtUK/orbit-wallpaper-engine/blob/v0.2.0/renderer.c)
accepts a shader path but ignores output-management positions. Reuse the
alongside correction and row planner unchanged. Retain the service and its
control endpoints. Retire the patch when upstream works on the same staggered
layout. [Noctalia Greeter](https://docs.noctalia.dev/greeter/sync/) owns
appearance synchronization. The 5.8.0 shell and 1.7.3 greeter are the
project baseline. Preserve validated per-monitor assignments on multiple
outputs. The standalone override passed a physical three-monitor cold boot
with Umbriel 1.1.0. Manual sync fixed the appearance there. The guided
build and automatic first sync still need a clean physical trial.
See orbit-fresh.md for checks, limitations and rollback.

### Tray drawer

Noctalia 5.8.0 owns the tray. Its native tray_widget_definition.cpp exposes
drawer, detached_panel and drawer_background_opacity (0–1) under widget.tray.
Umbriel 1.1.0 starts the shell and needs no compositor change. Use these
settings in the portable defaults and generated session configuration.
Check Top Bar → Widget List → Tray with a running tray app. The drawer
should float at 75% background opacity. Disable Detached Panel for an
inline drawer or disable Use Drawer Panel to show individual icons.
