# Orbit on a fresh single-output VM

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

    sudo pacman -Syu --needed base-devel pkgconf wayland mesa libglvnd libpng quickshell python-pillow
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
the [earlier sync trial](orbit-portable.md). After the surface test, verify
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
