# Orbit on fresh installations

## Snapshot storage

Orbit updates one PNG per connector in its cache. Umbra gives each new image
a distinct path so Noctalia refreshes the wallpaper. After a confirmed change,
Umbra normally keeps the current and previous image per connector under
`~/.local/state/umbra-orbit/`. Identical images reuse the same path.

Only verified `orbit-live-*.png` files for changed connectors are eligible for
cleanup. The default wallpaper, files referenced in Noctalia's settings, older
`orbit-<hash>.png` files and disconnected connectors are preserved. Cleanup
can be deferred if settings are unavailable or the session changes. There is
no hard size cap. Check total usage with `bash install.sh --doctor`.

## Wallpaper shortcuts

On a fresh installation with Orbit enabled, open settings with **Super + Ctrl + W**. Install a second favourite such as `PS3_Home.frag` alongside the bundled `wave.frag`. Close settings after applying your changes.

| Shortcut | Action |
| --- | --- |
| Super + Alt + Left / Right | Previous or next favourite |
| Super + Alt + W | Pick another favourite at random |
| Super + Alt + A | Pause or resume animation |
| Super + Ctrl + Alt + A | Switch between 30 and 60 FPS |

If nothing changes, run `python3 -IB ~/.local/libexec/umbra-orbit/portal.py list` and check for at least two entries marked `+`. The portal reads `orbit/favorites.txt` from the checkout. Resume animation and finish any pending edits before switching.

For a paused wallpaper or failed FPS change, run these checks from the checkout.

```sh
python3 -IB orbit/portal.py animation status
python3 -IB orbit/portal.py fps status
systemctl --user status orbit-wallpaper-engine.service
```

Check `~/.local/state/umbra-orbit/` for the saved static state and FPS records. Resolve pending edits before retrying. Use `python3 -IB orbit/portal.py animation on` to resume. Keep the saved state for recovery.

For an additional session, use the [alongside controls](session-integration.md) instead.

## Guided multi-monitor setup

Select animated wallpaper in the fresh installer. The installer uses its existing
pinned source checkout to build a second renderer under the user libexec
directory. Build failure leaves stock Orbit installed. The user service
runs a short launcher, which replaces itself with the selected renderer.
It uses the original renderer with one display, unsupported shaders, a changed
wave file, disabled scaling or unavailable geometry. No permanent shader
edits, second wallpaper service or machine-specific layout are required.

With multi-monitor scaling enabled, the bundled `wave.frag` and
`PS3_Home.frag` share a horizontal canvas across aligned displays. Orbit
feeds the same row dimensions to native and ShaderToy shaders. The launcher
leaves both shader files untouched. Displays above or below use another row.
After moving or reconnecting displays, restart the active renderer with
`systemctl --user try-restart orbit-wallpaper-engine.service` to recompute
geometry. Live rearrangement, mixed scaling, rotation and multi-display
power-saver transitions need hardware testing.

The multi-output path keeps Noctalia backgrounds mapped for static fallback.
It leaves the global wallpaper alone. First-login synchronization checks
the renderer invocation, mapped outputs and each assigned snapshot twice
before consuming the pending appearance request. A mismatch leaves it for
the next sync. Automatic mode enables Noctalia's own subsequent updates.

Verify on a fresh account with `umbriel outputs --json`, `umbriel layers`,
`~/.local/bin/orbit-wallpaper-control status --json` and
`noctalia msg config-get shell.greeter_sync.auto_sync`. Confirm a continuous
wave across each horizontal seam, a themed greeter after logout and the
same result after reboot. Test once-only and automatic modes separately.
If the request remains pending, check `journalctl --user -b -u umbra-orbit-sync.service`
and `~/.local/state/umbra-orbit/greeter-request`. After correcting the cause,
`systemctl --user start umbra-orbit-sync.service` retries a pending request.

The renderer and launcher must be upgraded together. A checkout update
alone does not rebuild the binary. Replace the legacy wave-rows drop-in
only after a successful build. Do not stack overrides.
For rollback on a **new guided install only**, run this from its checkout in
Fish. The target check protects the earlier standalone override.

```fish
set drop ~/.config/systemd/user/orbit-wallpaper-engine.service.d/96-umbra-rows.conf
test -L "$drop"
and test (readlink -f "$drop") = (realpath orbit/portable/96-umbra-rows.conf)
and unlink "$drop"
and systemctl --user daemon-reload
and systemctl --user try-restart orbit-wallpaper-engine.service
```

This leaves the original renderer and snapshots in place. Restore the link
to the same checkout and reload the user manager to re-enable row handling.
Remove this drop-in before deleting its launcher or moving the checkout.

## Manual single-output VM trial

Use a disposable Arch account after [portable deployment](portable-deployment.md)
and a working Umbriel login. Take a VM snapshot. Use default HOME-relative
XDG paths, the default Orbit prefix, one display, a working Noctalia wallpaper
and no existing Orbit files, units, overrides, hooks or pending settings.
Never run this recipe on a working installation. Keep the public Umbra
checkout at its final location. No private checkout is involved.

## Upstream and build

[Orbit v0.2.0](https://github.com/CleanShirtUK/orbit-wallpaper-engine/tree/v0.2.0)
owns the renderer, settings UI, service and user config. Its install.sh
calls daemon-reload even with --no-start. Its service targets Hyprland and
disables snapshots. Umbriel 1.1.0 provides umbriel-session.target.
Noctalia 5.8.0 provides wallpaper IPC and power hooks. Keep the existing
login helper and path unit. The portable 95 drop-in adds session membership
and ordering and unsets snapshot suppression and the Hyprland palette file.
It leaves the upstream EnvironmentFile and cleanup intact. Do not use the
workstation orbit/95-umbra.conf or enable the renderer directly.

Run these blocks in **Bash** from the public Umbra checkout as the desktop
user. Verify the [packaged session](arch-desktop.md) first. Check out the
upstream release into a new directory and review install.sh before running it.

    sudo pacman -Syu --needed gcc make pkgconf wayland mesa libglvnd libpng quickshell python-pillow
    git clone --branch v0.2.0 --depth 1 https://github.com/CleanShirtUK/orbit-wallpaper-engine.git "$HOME/orbit-v0.2.0"
    git -C "$HOME/orbit-v0.2.0" rev-parse HEAD

The reviewed release is dfbf5e24a42b6bf2af586b8286e2648dbb2b7420. Stop on mismatch. Run the compatibility
probe inside Umbriel. Require working Quickshell and supported Wayland
globals before testing the graphical session.

    bash "$HOME/orbit-v0.2.0/install.sh" --check --frontend standalone --no-steam-hooks --no-start
    bash "$HOME/orbit-v0.2.0/install.sh" --frontend standalone --no-steam-hooks --no-start

## Stage once, with services stopped

The release ships wave.frag in the data directory but selects basewarpfbm.frag
in its example config. Give Orbit a local copy of the bundled shader. Seed
30 FPS and skip the intro in its ordinary config so later settings remain
editable. Only the exact pristine upstream files are eligible. This isolated
subshell stops on conflicts. On partial failure restore the snapshot.

```bash
(
set -eu
src="$HOME/orbit-v0.2.0"
set -eu
o="$HOME/.config/orbit-wallpaper-engine"
u="$HOME/.config/systemd/user"
d="$u/orbit-wallpaper-engine.service.d"
lib="$HOME/.local/libexec/umbra-orbit"
test -x "$HOME/.local/bin/orbit-wallpaper-engine"
test -x "$HOME/.local/bin/orbit-wallpaper-settings"
test -x "$HOME/.local/bin/orbit-wallpaper-control"
cmp "$src/orbit-wallpaper-engine.service" "$u/orbit-wallpaper-engine.service"
cmp "$src/orbit-wallpaper-engine.conf" "$o/config"
test ! -L "$o/config"
test ! -e "$HOME/.local/state/umbra-orbit/static.json"
test ! -L "$HOME/.local/state/umbra-orbit/static.json"
for f in "$d" "$lib" "$u"/umbra-orbit* "$o/shaders/wave.frag" "$o/config.before-umbra"; do
    if test -e "$f" || test -L "$f"; then echo "Review $f"; exit 1; fi
done
mkdir -p "$d" "$lib"
cp "$o/config" "$o/config.before-umbra"
cp "$HOME/.local/share/orbit-wallpaper-engine/wave.frag" "$o/shaders/wave.frag"
sed -i -e 's/^ORBIT_WALLPAPER_SHADER=.*/ORBIT_WALLPAPER_SHADER=wave.frag/' \
       -e 's/^ORBIT_WALLPAPER_SKIP_INTRO=0$/ORBIT_WALLPAPER_SKIP_INTRO=1/' "$o/config"
printf '\nORBIT_WALLPAPER_TARGET_FPS=30\n' >> "$o/config"
ln -sT "$PWD/orbit/portable/95-umbra.conf" "$d/95-umbra.conf"
ln -sT "$PWD/orbit/portal.py" "$lib/portal.py"
for f in umbra-orbit-login.service umbra-orbit-sync.service umbra-orbit-sync.path; do
    ln -sT "$PWD/orbit/$f" "$u/$f"
done
)
```

Check the output before any activation. Expect wave.frag, TARGET_FPS 30,
SKIP_INTRO 1, START_HIDDEN 0, FOLLOW_SYSTEM_PALETTE 0 and no pending keys.
The single bundled shader cannot rotate. Previous, next and random need
two installed entries matching orbit/favorites.txt. No shaders are downloaded.

    ~/.local/bin/orbit-wallpaper-control config get --json
    ~/.local/bin/orbit-wallpaper-control shader list-installed --json
    systemctl --user daemon-reload
    systemd-analyze --user verify orbit-wallpaper-engine.service umbra-orbit-login.service umbra-orbit-sync.service umbra-orbit-sync.path

## Separate live checkpoint in the VM

Save the original wallpaper and settings. With one active output, no
overrides and a known-good static fallback, use the existing
[native surface instructions](orbit-surfaces.md) for the exact 98 hook.
Use Fish for the linked document or the Bash equivalent below.
For an initial manual renderer test start orbit-wallpaper-engine.service
in Umbriel and confirm readiness before the surface trial.

    systemctl --user start orbit-wallpaper-engine.service
    ~/.local/bin/orbit-wallpaper-control status --json

Require readiness ready and one active surface. Then run once from the checkout.

    ln -sT "$PWD/orbit/98-umbra-surfaces.conf" "$HOME/.config/systemd/user/orbit-wallpaper-engine.service.d/98-umbra-surfaces.conf"
    systemctl --user daemon-reload
    systemctl --user show orbit-wallpaper-engine.service -p ExecStopPost
    python -IB orbit/portal.py sync-portable
    umbriel layers
    noctalia msg wallpaper-get

Confirm global wallpaper remains enabled with only Orbit mapped and a
readable persistent PNG before continuing. Stop on any
failure. Do not activate the historical watcher or repeat the link steps in
the [manual snapshot setup](orbit-portable.md). After the surface test, verify
login in this VM before enabling it for later sessions.

    systemctl --user start umbra-orbit-login.service
    systemctl --user --no-pager status umbra-orbit-login.service umbra-orbit-sync.path
    journalctl --user --no-pager -b -u umbra-orbit-login.service -n 40
    umbriel layers
    noctalia msg wallpaper-get

Require successful helper exit, Orbit login ready, a visible wallpaper,
one mapped background and a persistent readable PNG. Only then enable
`systemctl --user enable umbra-orbit-login.service` and test a fresh login.
The [power hook](orbit-power.md) is a later opt-in. Leave greeter sync off.

## Undo

For this disposable VM restore the pre-install snapshot. For diagnosis
before rollback, follow [surface removal](orbit-surfaces.md) while the
renderer is responsive. Preserve static.json. Disable only a newly enabled
login helper, stop login, sync path, sync service and renderer, and verify
Noctalia is visible. Remove only links created above after checking their
targets and reload the user manager. config.before-umbra contains the
pristine upstream config. Preserve any subsequent edits before restoring it.
Removing links alone leaves upstream software installed.
