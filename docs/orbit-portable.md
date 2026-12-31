# Manual Orbit snapshot sync

For a guided installation, use [Orbit on fresh installations](orbit-fresh.md). This guide covers an existing single-display installation with manual Orbit setup. It requires a working Noctalia wallpaper and the Orbit renderer. Keep a working static wallpaper available in case the renderer stops.

## Set up snapshot sync

Run in Umbriel with Orbit already active and visible. Do not use stage,
activate, detach or desktop.py deploy during this setup.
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
known-good static fallback.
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
enabled at login. Validate and start only the sync path and initial sync:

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
procedure, then daemon-reload. Restore your recorded native wallpaper selection,
scheme and layer if desired. Before logout while Orbit is not enabled at
login, make sure Noctalia's static layer is enabled with a known-good
wallpaper; otherwise the next login may have no visible wallpaper.
To fully return to the original static desktop, select your saved image, enable
wallpaper.enabled, and only then stop Orbit. No changes to the greeter.

## Start with Umbriel

Keep the renderer drop-in and sync links above. Only the login unit needs to be enabled under `umbriel-session.target`.

After setting up sync, verify the current Noctalia wallpaper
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
Remove the new unit link before moving the checkout.
