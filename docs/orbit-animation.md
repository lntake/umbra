# Static wallpaper prototype

Unreleased animation controls after the FPS checkpoint. Tested with simulated Orbit
API v1 and Noctalia responses. Manual service handoff tested on CachyOS with
Umbriel 1.1.0 and Noctalia 5.8.0. Requires the existing Orbit integration
and python-pillow for PNG decoding. Greeter integration is unchanged.

From the checkout apply the patch with git apply after git apply --check.
Run python -B tests/test_orbit_animation.py, python -B tests/test_orbit_fps.py
and python -B desktop.py validate. With Orbit active and Noctalia wallpaper
disabled, restart umbra-orbit.service with systemctl --user restart to load
the new watcher. Close Orbit settings and avoid concurrent wallpaper edits.

Use python -B orbit/portal.py animation followed by status, off, on or toggle.
Check off leaves the image visible on every screen and the renderer inactive.
Restart the watcher while static and check again. Use on to verify the renderer
returns with the saved shader and FPS before hiding the wallpaper. Verify
fps status. Noctalia IPC confirms settings only. Check actual visibility by eye.

This uses the existing shared Umbra PNG, including the current watcher's
primary snapshot assumption. Per-output overrides, hotplug and fresh login
are untested. The mode record in ~/.local/state/umbra-orbit/static.json
persists across watcher restarts. Avoid direct Orbit controls while static.
If resume fails, inspect the record and Orbit settings, resolve pending changes
and retry on. For manual recovery start orbit-wallpaper-engine.service with
systemctl --user start, verify orbit-wallpaper-control status --json reports
ready with all surfaces, then run noctalia msg config-set wallpaper.enabled false.
Move static.json aside if present and restart umbra-orbit.service. Check
animation status. Return to animated mode before git apply -R on this patch,
then restart the watcher again.

## Keyboard and watcher

Super+Alt+A runs animation toggle once per press. Optional libnotify
notifications report the confirmed state. Wait for completion before pressing
again. The watcher waits for cycle.lock during startup and snapshot sync.
Interactive commands still return immediately when busy.

For an existing customized session, back up ~/.config/umbriel/bindings.toml
and insert only the animation toggle entry from umbriel/bindings.toml in
[keybinds]. The checkout path follows the existing ~/Projects/umbra convention.
Validate with umbriel config validate. Restart umbra-orbit.service after
upgrading portal.py. Check both presses with animation status, then fps status.
For rollback return to animated mode first, restore the previous bindings
and portal, validate and restart the watcher. CLI off, watcher restart, on
and two toggles were verified on a three-output session at 60 FPS.
