# Optional Orbit power profiles

For the single-output portable login trial only. Umbriel 1.1.0 owns the
session target. Noctalia 5.8.0 [hooks](https://docs.noctalia.dev/noctalia/v5.8.0/automation/hooks/)
reported both internal and external power profile changes in a live probe.
Orbit v0.2.0 API v1 supplies renderer controls. No equivalent native profile
policy was identified. Keep power-profiles-daemon 0.30 in charge of profiles.
Use powerprofilesctl get after acquiring the existing lock and at login.
No new service or polling. Do not combine with the legacy watcher.

## Trial
Start with working portable login, a verified persistent Orbit PNG and no
pending edits. Record the original profile and wallpaper. Check that the
effective hooks.power_profile_changed list is empty after removing any test
probe. Preserve existing hooks. Run tests/test_orbit_animation.py with
python -IB. From the checkout use Fish

    set name 97-umbra-orbit-power.toml
    ln -sT (realpath orbit/$name) ~/.config/noctalia/$name
    noctalia msg config-get hooks.power_profile_changed
    python -B orbit/portal.py power

The exact symlink opts this host in. Check that the portable portal link
points to this checkout. The policy leaves configured FPS and scale alone.
For 30 FPS use python -B orbit/portal.py fps 30 while animated.

Power saver stops rendering with the existing static mechanism. A cold
saver login validates the selected image without starting the renderer.
It has no live shader or FPS baseline. On a first guided login the native
surface hook also accepts the initial `color:#241738`. The first return to
balanced or performance queues snapshot sync before the native surface is
hidden. Verify the default image with `noctalia msg wallpaper-get` and check
`umbriel layers` after the first valid PNG. On failure check the journal for
umbra-orbit-sync.service and retry `python -IB orbit/portal.py sync-portable`
when the renderer is ready. Balanced and performance resume only
a power-owned static.json. Manual animation off takes ownership even during
an automatic pause. Manual on resumes until another saver entry or login.
Absent profile data preserves static records and uses ordinary login otherwise.
After pending edits or a missing provider are resolved, retry the power command.
If the selected image changed, inspect it before manually resuming.

Verify balanced to saver to balanced using both Noctalia and powerprofilesctl.
Check animation status, visible wallpaper, FPS, unchanged shader and pending
keys. Repeat with manual off and verify it stays off. Test cold saver login,
rapid changes, suspend and AC transitions. Hook delivery across suspend and
config get while stopped require live checks.

## Undo
Return to the original profile. Verify the link destination with readlink
before removing only that link. Confirm the effective hook is gone.
If still automatically paused and animation is wanted, use
python -B orbit/portal.py animation on before reverting the code. Keep
manual static records. Never delete static.json to force recovery.

## Live power verification — 2026-12-20

Verified on single-display Arch Linux with Noctalia 5.8.0,
Umbriel 1.1.0, Orbit v0.2.0, power-profiles-daemon 0.30,
UPower 1.91.6 and systemd 262.2.

- Native and externally initiated profile events verified.
- Automatic suspension stops the renderer and preserves the snapshot.
- Automatic restoration retains the configured 30 FPS and shader.
- Manual static mode survives all three power profiles.
- Power-saver cold boot preserves static mode without renderer startup.
- Balanced profile restores animation after cold boot.
- Charger removal and reconnection preserved the renderer invocation.
- Balanced suspend and resume preserved the renderer invocation.
- All 49 Orbit and Helium regression tests passed.

Further testing remains for multiple displays, rapid live profile
changes and profile changes occurring during suspend.
