# Orbit FPS prototype

Unreleased change for the optional Orbit integration. Requires Python 3.11+,
Linux user systemd, the existing Orbit renderer unit and Orbit control API v1
at ~/.local/bin/orbit-wallpaper-control. No new packages, shortcuts, activation,
deployment or watcher restart. Existing shader shortcuts share cycle.lock.

Apply the patch from the repository root with git apply after git apply --check.
Run python -B tests/test_orbit_fps.py, then python -B orbit/portal.py fps status.
Tested with simulated responses under Python 3.12. Live results below.
Confirm the effective renderer.env does not override the target. Close Orbit
settings and avoid other control clients throughout. The lock only coordinates
portal clients. Another writer can race the final pending list check and apply.

From a ready 60 FPS baseline run python -B orbit/portal.py fps 30.
Confirm a visible wallpaper and unchanged shader, then run
python -B orbit/portal.py fps 60 and repeat the checks. Each change expects
config apply to restart the unit. A new invocation, ready status, unchanged
shader, empty pending list and configured target are checked. Actual frame
delivery is unmeasured. No automatic second restart or rollback.

On failure stop and inspect ~/.local/state/umbra-orbit/fps-*.json for the
original value and shader, plus Orbit settings and systemctl --user status
orbit-wallpaper-engine.service. Review pending edits individually before
continuing. Never apply or discard unrelated edits. Restore the recorded
target in Orbit settings if needed, restart the renderer with systemctl
--user restart orbit-wallpaper-engine.service if down, and verify status
and shader again. Restore the baseline before reversing the uncommitted
patch with git apply -R --check followed by git apply -R on the same file.

## Cycle command and live verification

The initial live compatibility check above is complete for Orbit API v1
under Umbriel 1.1.0 on CachyOS. Both 60 → 30 and 30 → 60 restarted the
renderer via config apply, retained wave.frag and left both services active.
Both recovery records matched the transitions. The wallpaper faded to black
and briefly appeared to speed up. Transition polish is deferred.

Run `python -B orbit/portal.py fps cycle` to alternate between 60 and 30.
Selection happens under the shader rotation lock. Custom targets are refused.

## Umbriel shortcut

Super+Ctrl+Alt+A runs the cycle command once per press with repeat disabled.
The optional libnotify package provides notify-send. A desktop notification
reports the verified target or a failure. Explicit numeric targets stay quiet.
Install the optional Orbit integration first. The binding assumes the existing
checkout at ~/Projects/umbra. When upgrading an independently customized
session, back up the live bindings.toml and copy only the fps cycle entry
from umbriel/bindings.toml into its [keybinds] table. Preserve other keys.
Run python -B desktop.py validate and umbriel config validate. Reload the
session configuration if needed. Press twice, waiting for readiness each
time, and verify fps status after each press. To undo, restore the original
target and remove only that entry or restore the backup, then validate again.
The CLI cycle returned to 60 with three output surfaces ready and no pending
changes. Keyboard activation and notification delivery require session testing.
