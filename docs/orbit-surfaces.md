# Native Orbit surfaces on a single output

Optional integration for a working portable login and snapshot sync setup on
Arch. No installer changes. Keep the workstation watcher and multi-output
systems on their existing policy. Keep automatic greeter sync off.

Keep global wallpaper support enabled for greeter sync. The monitor override lets Orbit draw the background while Noctalia keeps the image available for the lock screen. See [wallpaper settings](https://docs.noctalia.dev/noctalia/v5.8.0/desktop/wallpaper/) and [greeter sync](https://docs.noctalia.dev/greeter/sync/).

## Mapping and recovery

During automatic resume Orbit reported ready before Umbriel showed a
mapped Orbit background. Keep Noctalia visible while checking Umbriel
layers immediately and then every 0.5 seconds with a three-second retry
window. Slow IPC can extend elapsed time. On timeout automatic resume
retains the saved record and stops the renderer it started. Inspect layers
and the selected image before retrying the power command. Verify a manual
round trip and a saver round trip with only Orbit mapped after each resume.
For rollback use the removal procedure below.

## Enable on the portable host only

Use the existing portable setup, Pillow, systemd user services and default
XDG paths. Start animated with one known-good validated Orbit selection,
no existing monitor overrides and no competing wallpaper managers. Save
settings.toml privately and note the original lock path. Verify that
~/.local/libexec/umbra-orbit/portal.py points at this checkout. Reject an
existing 98-umbra-orbit-surface.toml or hook. From the repository in Fish

    set hook ~/.config/systemd/user/orbit-wallpaper-engine.service.d/98-umbra-surfaces.conf
    ln -sT (realpath orbit/98-umbra-surfaces.conf) "$hook"
    and systemctl --user daemon-reload
    and systemctl --user show orbit-wallpaper-engine.service -p ExecStopPost
    and python -IB orbit/portal.py sync-portable

Check the hook is loaded, global wallpaper is true, the active output has
only Orbit mapped and wallpaper-get agrees with its validated PNG. The sync
can skip unready snapshots. Keep the old lock path until those checks pass.
Only if replacing a personal lock path is intended, record its TOML value
and clear it with noctalia msg config-set lockscreen.wallpaper '""'.
Keep blurred_desktop false. Verify lock visually. For a deliberate system-wide
update with validated selections and a backup, run noctalia msg greeter-sync
manually. This also writes palette and layout. Never enable automatic sync
while evaluating. No Polkit changes or automatic privileged calls here.

Animation status reports effective native surface policy. False during
animation is expected even with the global setting true. Verify animation
off and on, automatic power saver and restoration, FPS restart, logout,
fresh login and renderer failure separately. On renderer exit ExecStopPost
removes the owned fragment and requests a reload without taking cycle.lock.
After restart the next valid sync reclaims the surface. If no snapshot event
arrives run sync-portable. No hardware hotplug policy, hung-renderer detection
or guaranteed recovery during shell IPC failure. A forced shutdown can leave
a stale fragment until login restores the native layer. Do not dock during
this pilot. The portal uses an atomic hard link on the config filesystem.

## Recovery and removal

Leave greeter auto-sync off. Return to static mode with animation off when
healthy. For failed transitions, preserve static.json and check the renderer.
Run the following with the hook still installed and the session responsive.

    python -IB orbit/portal.py release-surface
    and noctalia msg config-set wallpaper.enabled true
    and umbriel layers

Confirm the native wallpaper is visible. If IPC failed, check the generated
fragment in ~/.config/noctalia and reload with noctalia msg config-reload.
Never overwrite a foreign fragment. Restore the saved TOML lock value with
noctalia msg config-set lockscreen.wallpaper "$old" before returning to the
old policy. Remove only the exact opt-in link and reload systemd.

    if test (readlink "$hook") = (realpath orbit/98-umbra-surfaces.conf)
        unlink "$hook"
        and systemctl --user daemon-reload
    end

If a static record was created, resume with animation on when appropriate.
If Orbit is already mapped and no record exists, restore the previous
animated global setting with noctalia msg config-set wallpaper.enabled false.
Recheck animation status and layers. Keep the checkout in place while any service links still use it.
