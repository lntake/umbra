# Portable configuration trial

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
layout files. Relative nested includes outside the staged files can fail validation.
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
that deployment. Empty directories can remain. Recovery is file-based and does
not restore metadata or protect later edits. No full desktop migration is implied.
Use --legacy only for the historical workstation validate/deploy route, which
overwrites managed files. The separate capture command rewrites tracked outputs.
