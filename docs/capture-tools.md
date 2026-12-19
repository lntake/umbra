# Capture tools

Umbriel 1.1.0 owns the shortcuts. Noctalia 5.8.0 exposes color-pick,
screenshot-region and screenshot-annotate in noctalia msg --help. Use those
by default. Omasnap remains optional for smart capture, overlay and pins.

| Shortcut | Native | Omasnap |
| --- | --- | --- |
| Super+Alt+P | Noctalia hex picker | Noctalia hex picker |
| Super+Shift+S | Region | Smart capture |
| Alt+Shift+S | Annotate | Overlay editor |

Keep existing Print, all-monitor, OCR and pin rules. No global PATH changes.
No additional picker package is required.

Run python -B desktop.py deploy as the desktop user from a clean checkout.
Answer the screenshot prompt or pass --screenshots native or --screenshots
omasnap. Existing Omasnap bindings default to yes, new installations to no.
Unattended runs use the same defaults. The installed bindings carry the choice.
For personal provisioning on a new host explicitly pass --screenshots omasnap.
Use validate --screenshots omasnap to check the generated configuration.

No packages are installed or removed. Omasnap requires /usr/bin/omasnap,
the executable adapter in scripts/omasnap and its two compatibility links.
Keep the checkout accessible. Missing dependencies during selection result in
native bindings. Re-select Omasnap after installing dependencies.

For a customized desktop run the following from the checkout.

    python -B desktop.py capture-tools --screenshots omasnap

This updates only three recognized live bindings, validates with Umbriel and
prints a separate backup directory. Use --screenshots native for compatibility
failures. Missing binary or adapter at launch uses native capture. Cancellation
or editor errors do not launch a second capture. Restore bindings.toml from
the printed backup to the Umbriel config directory and validate to undo a
targeted change. Full deploy uses the normal desktop.py rollback manifest.

Run tests/test_capture_tools.py, tests/test_layout.py and tests/portable.py
with Python 3.11+. Verify the picked hex on the clipboard, cancellation,
both capture keys and a pinned capture. Check native mode and return to the
preferred provider. Simulated tests do not verify Wayland UI.

[Noctalia IPC](https://docs.noctalia.dev/noctalia/v5.8.0/ipc/media-and-ui/)
and [Umbriel bindings](https://docs.noctalia.dev/umbriel/keybinds/).
