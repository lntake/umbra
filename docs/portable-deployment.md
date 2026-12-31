# Portable configuration and rollback

Use an ordinary user in an isolated Arch VM after the [stock session](arch-desktop.md)
works. Requires Python 3.11+, Git, Umbriel and Noctalia. Use a clean public checkout.
No system packages, login manager, plugins or user services are installed or started.
Use the [Arch package list](arch-packages.txt) for Standard and add Alacritty for Personal.
The historical packages.txt is a workstation list. See [preset dependencies](keyboard-presets.md)
for Kitty, Alacritty, browser setup, wpctl and optional OCR. The six shared shortcuts
require [Orbit and its portal](orbit-fresh.md) to work. Installing shortcuts alone
does not provision the renderer. Keep the existing watcher and portable trial separate.

## Review and test

[Umbriel includes](https://docs.noctalia.dev/umbriel/configuration/) and
[outputs](https://docs.noctalia.dev/umbriel/outputs/) own layout discovery.
Umbriel 1.1.0 (Arch 1.1.0-2) accepted a missing optional layout and an explicit
panel, and rejected malformed TOML and a missing required preset in isolated validation.
Unmatched outputs normally use preferred modes and automatic placement. Connectors
without a preferred mode or identity may require explicit enablement. Parsing
does not test physical outputs, hotplug or nonpreferred refresh rates.
[Noctalia 5.8](https://docs.noctalia.dev/noctalia/v5.8.0/templates/official/umbriel/)
owns noctalia.toml and preserves existing optional includes. Leave it user-owned.
Orbit v0.2.0 lifecycle and power management are independent of file selection.

    python -IB tests/test_portable_cli.py
    python -IB tests/test_keyboard_presets.py --native
    python -B desktop.py validate
    python -B desktop.py validate --preset personal
    python -B desktop.py validate --monitors /absolute/path/to/layout.toml

Validate checks a fresh template, ignoring the destination. Deploy additionally
stages existing local outputs.toml and noctalia.toml when present. Use self-contained
layout files. Only connector tables under `[output]` and an optional
`general.xwayland_primary_output` are accepted in a monitor import.
The explicit profile must be a regular non-symlink containing a nonempty output
table and a valid primary reference if supplied. Paths resolve from the calling directory.

## Disposable account only

From a TTY outside the session, choose one command after validation.

    python -B desktop.py deploy
    python -B desktop.py deploy --preset personal
    python -B desktop.py deploy --monitors /absolute/path/to/layout.toml

Options can be combined. Standard is the fresh default. An exact previously installed
template retains its preset. Explicit selection switches the required include, leaving
unused files alone. Both presets stage shared Orbit bindings. Personal also stages
personal.py. Both install tracked top-level Noctalia fragments including the polkit
agent. Check for an existing agent before login. No GUI state is edited.

An existing outputs.toml remains in use unless explicitly replaced by --monitors.
With no file, none is created. Existing unrecognized main configs, conflicting
managed files and unexpected symlinks stop deployment. Review these manually.
Identical files and matching Noctalia links stay outside the new backup.
Unchanged runs retain the previous rollback point. Run umbriel config validate
after installation and verify the actual session in the VM.

## Recovery

Do not edit files or run simultaneous operations during deployment. A caught
write or validation failure attempts to revert completed writes and restore the
previous latest pointer. After successful automatic recovery do not run rollback
again. A hard stop can leave a partial installation. Before retrying, inspect the
printed backup and latest under XDG_STATE_HOME/umbra-backups (default
~/.local/state/umbra-backups). Save subsequent edits separately. If latest matches
the interrupted or unwanted deployment, run from the same user and XDG paths:

    python -B desktop.py rollback

This restores overwritten contents and removes files that were absent before
that deployment. Empty directories can remain. New backups record deployed
file hashes in deployed.json. A later content edit stops the entire rollback
before it writes. Save the edited file outside the managed directories and
retry. Missing files and already restored contents are accepted to allow
recovery from an interruption. Without deployed hashes, rollback only accepts missing files or
contents matching the saved originals. Move other files aside first. If the
manifest is missing but deployed hashes remain, recover the original manifest
or restore the saved files manually. Keep the backup intact. Recovery does not restore metadata. No full desktop migration is implied.
Use --legacy only for the historical workstation validate/deploy route, which
overwrites managed files. The default legacy outputs file delegates placement to Umbriel. Deployment keeps a local regular outputs.toml unless you supply --monitors or replace the checkout default with a captured layout. The separate capture command rewrites tracked outputs. Keep captures private.

## Legacy Orbit

These steps apply only to a workstation already using the legacy Orbit watcher with its external browser integration. Portable and alongside installs have independent launchers. Leave the working checkout in place during trials. Before updating a live legacy checkout, save its revision, configuration, units and private monitor layout. If your only layout is in the old repository, copy it outside Git before updating. Use the private file with --monitors when validating and deploying.

From the final checkout, run `python -IB orbit/portal.py stage` to check link destinations. Review any conflicts. From the original Umbriel session with its existing renderer and browser helper, run `python -IB orbit/portal.py activate` before using the updated shortcuts. This adds a stable link at `~/.local/libexec/umbra-legacy-orbit` and restarts the watcher. Existing links pointing to another checkout block activation. Keep that checkout in place or detach from it first. Reload Noctalia after activation and check the watcher journal, wallpaper, colour and shortcuts. Rerun the Fish installer if using fav.

The legacy snapshot uses the enabled connector named in UMBRA_ORBIT_OUTPUT, then the configured XWayland primary when no override is set, otherwise the first enabled connector in sorted order. Set the override consistently for the watcher and desktop shortcuts. Check the selection after unplugging a monitor.

To undo, run `python -IB orbit/portal.py detach` from the active checkout before moving it. Restore the earlier checkout and saved configuration and reactivate the previous integration. File rollback alone does not manage watcher links.
