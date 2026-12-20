# Portable Orbit snapshot sync (trial)

For new disposable accounts start with [fresh Orbit provisioning](orbit-fresh.md). The following is the historical manual trial.

Optional, manual trial for an already-working Umbriel session. This does not
replace the existing GABECUBE watcher, change desktop.py deployment, install
Orbit, manage login, select a shader, change wallpaper layer or theme mode,
modify Helium, or implement automatic power management yet.

## Evidence and choices

Test baseline: Umbra fcc7e9c, Orbit v0.2.0 (dfbf5e2), Umbriel 1.1.0,
Noctalia 5.8.0, systemd 262.2 on Arch/PortCube. Orbit's upstream installer
with --frontend standalone --no-steam-hooks --no-start succeeded. Use the
existing validated local renderer drop-in, with snapshots enabled, system
palette following disabled and start-hidden disabled. The native Noctalia
plugin invokes Hyprland; the upstream standalone desktop entry works without
it. Quickshell's Qt mismatch and an upstream settings QML warning were
observed, but shader changes succeeded. The Orbit status API reports the
unit's palette defaults, not necessarily its effective environment; trust
the renderer log for this setting.

Umbriel exposes structured enabled connector names via outputs --json.
Noctalia exposes wallpaper-get [connector], wallpaper-set [connector] PATH
and native wallpaper palette generation. The single-display manual test
produced matching Noctalia and Helium colours; Helium visibly followed
palette changes after about 5–6 seconds. No browser workaround is needed.

Orbit atomically replaces HOME/.cache/orbit-wallpaper-engine/CONNECTOR.png.
The v0.2.0 source hardcodes this snapshot directory and does not expose
snapshot notifications or a separate configurable snapshot directory.
The events FIFO is for command responses; do not attach another reader.
Normal animation did not change the PNG over the observed idle interval.
Persistent file-specific systemd path monitoring detected two replacements.
Directory monitoring was quiet at idle but hit systemd's service start limit
during shader changes. An ExecStartPre sleep of two seconds coalesced the
tested burst into two successful runs without disabling rate limiting.

Keep a path unit plus a oneshot only; no resident Python watcher or new
dependency beyond the existing optional python-pillow snapshot decoder.
Use the existing portal's lock and static-mode record. Sync only while the
renderer reports ready with all surfaces during intro or normal animation; skip if
stopped or static. A missing, invalid or transparent PNG leaves existing
wallpapers intact. Validate PNG and persist content-addressed copies under
~/.local/state/umbra-orbit, never give Noctalia a mutable cache image.
Deduplicate by checking the stored content and Noctalia's actual selection.
No focus-based selection. On one enabled output set the default/all-output
wallpaper to preserve the existing palette path and static-mode format.
For multiple enabled outputs the code uses native connector-specific IPC
and leaves the default unchanged. Shared palette selection with multiple
outputs has not been verified. This trial is for a single-display host only.

## PortCube trial installation

Run in Umbriel with Orbit already active and visible. Do not use stage,
activate, detach or desktop.py deploy on the working trial host.
Ensure the old umbra-orbit.service is inactive/not installed. Never start
both sync mechanisms. Install the optional dependency on an updated Arch
system:

    sudo pacman -S --needed python-pillow

Run from the root of the Umbra checkout:

    python -IB tests/test_orbit_sync.py
    python -IB tests/test_orbit_fps.py
    python -IB tests/test_orbit_animation.py
    python -IB tests/test_helium.py

Record the current wallpaper path, scheme and wallpaper.enabled, and back
up any user-owned image before changing its selection. Verify you have a
known-good static fallback (e.g. the shipped Noctalia wallpaper on PortCube).
First run the sync explicitly and check the new persistent path and colours:

    python -B orbit/portal.py sync-portable
    noctalia msg wallpaper-get
    noctalia msg color-scheme-get

The command does not switch the renderer or theme. Use wallpaper m3-content
if that is your existing choice; do not set it automatically in sync.

For native monitoring, link only these three new paths (Fish example).
Abort if any destination exists, including dangling links; inspect it
rather than overwriting. The libexec link is checkout-location independent
when installed from the desired checkout; units use systemd's %h specifier.

    set units "$HOME/.config/systemd/user"
    set lib "$HOME/.local/libexec/umbra-orbit"
    mkdir -p "$units" "$lib"
    ln -sT (realpath orbit/portal.py) "$lib/portal.py"
    and ln -sT (realpath orbit/umbra-orbit-sync.service) "$units/umbra-orbit-sync.service"
    and ln -sT (realpath orbit/umbra-orbit-sync.path) "$units/umbra-orbit-sync.path"

If XDG_CONFIG_HOME is customized, use its systemd/user directory instead.
Orbit's cache is still fixed to HOME/.cache in v0.2.0. If a link operation
fails, stop and inspect before continuing. These units are intentionally not
enabled at login. Validate and start only the trial path and initial sync:

    systemctl --user daemon-reload
    systemd-analyze --user verify umbra-orbit-sync.path umbra-orbit-sync.service
    systemctl --user start umbra-orbit-sync.path
    systemctl --user start umbra-orbit-sync.service

Verify the path remains active, the service finishes successfully, and that
the renderer remains active and ready. Apply a different installed Orbit
shader, wait for the intro to finish, check the persistent wallpaper path
changed and observe Noctalia and (if installed) Helium colours. Repeat back
to the original shader; then wait at idle and check the journal:

    systemctl --user status umbra-orbit-sync.path --no-pager
    journalctl --user -u umbra-orbit-sync.service -n 40 --no-pager
    noctalia msg wallpaper-get
    python -IS integrations/helium/umbra-helium.py check

No repeated wallpaper assignments should occur with unchanged contents.
If an event is missed, run the sync explicitly and inspect the journal
before restarting/resetting units. Don't disable systemd rate limits.

## Undo or pause

Stop the path first and wait for or stop its service; this leaves Orbit
running and the current wallpaper selection intact:

    systemctl --user stop umbra-orbit-sync.path
    systemctl --user stop umbra-orbit-sync.service

Inspect the three symlinks above and remove only the ones created by this
trial, then daemon-reload. Restore your recorded native wallpaper selection,
scheme and layer if desired. Before logout while Orbit is not enabled at
login, make sure Noctalia's static layer is enabled with a known-good
wallpaper; otherwise the next login may have no visible wallpaper. On
PortCube the original path was /usr/share/noctalia/assets/noctalia-wallpaper.png.
To fully return to the original static desktop, set that image, enable
wallpaper.enabled, and only then stop Orbit. No changes to the greeter.

## Limitations and next steps

The new sync tests use mock IPC and real PNGs. The packaged units and actual
automatic palette changes still require PortCube acceptance testing.
The existing static transaction assumes a shared snapshot; do not test it
with per-monitor overrides or on the old workstation until migrated.
Storage pruning is deliberately deferred because Noctalia can retain paths
for disconnected monitors. The trial leaves older content-addressed PNGs
in place and never deletes existing preferences. Orbit may not emit a
fresh PNG on hotplug, and old cache files may survive a start; no automatic
renderer restart or freshness guarantee is provided yet. Inspect output
changes before enabling this trial on docked/multi-monitor setups.
Concurrent direct Orbit GUI writes are not protected by the portal lock.
Native per-output IPC is not transactional across connectors.
Multi-output palette policy, fresh-login recovery, manual FPS/static
parity, battery policy and lock/greeter assets remain separate milestones.

Recheck the native interfaces, Orbit's live-apply roadmap and snapshot
events if versions change. Rotate the power policy only after the actual
renderer and Noctalia handoff have been verified.


## Intro latency trial

The first PortCube shader change triggered sync at 09:06:10 and 09:06:16.
Only the second pass assigned a wallpaper, at 09:06:18. Orbit v0.2.0
reported a 4.529 s intro. The first skip reason was not logged.
Allow a ready renderer during intro so Umbriel output discovery and
Noctalia wallpaper assignment can overlap the transition. Keep the 2 s
burst delay and PNG checks. No change to Orbit timing or browser policy.
A valid cached PNG can still be stale. Compare the selected PNG with
the final cache after each change and check the palette visually.

For a linked trial the next oneshot loads the updated portal automatically.
Test both directions with journalctl --user -o short-precise -u
umbra-orbit-sync.service and -u orbit-wallpaper-engine.service. Check
for an earlier assignment, no duplicate assignment of identical bytes
and an active path unit. Reverse just this incremental patch with
git apply -R after checking it with git apply -R --check to restore the
normal-only guard.

## Optional Umbriel login trial after fc1a1c0

This supersedes the manual-login limitation above for the single-output trial.
PortCube's Umbriel 1.1.0 target exposes the Wayland environment and pulls
in neither renderer nor path. Noctalia 5.8.0 is a compositor autostart app
without a service. Orbit v0.2.0 has a Hyprland install target. Keep the
existing renderer drop-in and the sync links above. Only the new login unit
is enabled under umbriel-session.target. Explicit After=umbriel-session.target
orders process creation after the compositor session. On a cold boot with
systemd 262.2 the desktop guard failed 178 ms before the target was reached.
Waiting inside Python cannot refresh an inherited desktop environment.
Keep the guard and the separate readiness check for Noctalia IPC.
For existing linked units run systemctl --user daemon-reload after verification.
Check journalctl --user -b -o short-monotonic for target activation before
helper startup and then Orbit login ready in animated mode. A manual retry
does not verify cold startup. To revert the ordering change remove the new
After line from the login unit and reload the user manager.
The renderer retains its After=umbriel-session.target ordering. The helper
exits after startup. RemainAfterExit records completion without a daemon.

With the previous trial installed, verify the current Noctalia wallpaper
is a working local image and save its path and wallpaper.enabled value.
Run python -IB tests/test_orbit_login.py from the checkout. Use Fish:

    set loginunit (realpath orbit/umbra-orbit-login.service)
    systemd-analyze --user verify "$loginunit"
    and systemctl --user enable "$loginunit"

Check that the target Wants includes the login unit. Do not enable the
renderer separately. Log out and back in with no static record. Check
animation status, the path and the login journal. Repeat after animation
off, confirm the renderer stays inactive and the static image is visible,
then use animation on. Check logout and unrelated sessions separately.
The helper preserves static.json and enables the selected static wallpaper
while waiting for Orbit. It hides that layer only after normal animation
and all reported surfaces are ready. Sync failure leaves Orbit running.
The fallback requires responsive Noctalia and a usable selected wallpaper.
It cannot recover a later renderer crash. A failed login unit can be retried
with systemctl --user restart umbra-orbit-login.service after fixing the cause.

To undo, enable the static layer with noctalia msg config-set wallpaper.enabled
true and check visibility with Orbit stopped. Disable the login unit with
systemctl --user disable --now umbra-orbit-login.service. Stop the sync path
and service as described above. Restore the selected image if needed.
Remove the new unit link before reversing the incremental patch.

### Single-display login verification — 2026-12-20

Verified on Arch Linux with Umbriel 1.1.0, Noctalia 5.8.0,
Orbit v0.2.0 and systemd 262.2.

- Animated cold boot reached renderer readiness with one active surface.
- Static cold boot preserved the wallpaper record and stopped renderer.
- Animation restoration recovered the previous shader and FPS.
- All 41 Orbit and Helium regression tests passed.
- Multi-display login, logout cleanup and live failure recovery remain unverified.
