# Umbra fish commands

From the checkout, run `fish config/fish/install.fish` as your desktop user. The installer saves replaced files outside the repository. Open a new fish shell after installation. Run the installer again after pulling changes. It never replaces your entire fish configuration.

| Command | Result |
| --- | --- |
| `fav` | Toggle the active Orbit shader in your rotation and show a notification. |
| `fav list` | Show the rotation. The triangle identifies the active shader when listed. |
| `appids` | List application names, desktop ID stems and icon names. |
| `appids luciole` | Filter by name, ID, icon or StartupWMClass. Use the ID column for manual Noctalia dock pins. |

Both functions require fish and Python 3. The application search uses XDG application directories, including Flatpak exports when present in XDG_DATA_DIRS. A local desktop entry takes precedence over the same system ID. To investigate a blank dock icon check the Icon and StartupWMClass fields, then compare the latter with the running Umbriel app ID.

## Wallpaper rotation

Install Orbit and its control utility at `~/.local/bin/orbit-wallpaper-control`. Install libnotify for optional notify-send messages. Without it, fav still prints the result. Run check.fish from any directory to check the legacy package list. Super+Ctrl+Alt+W invokes fav if bound. Super+Alt+Left/Right cycles the rotation, Super+Alt+W picks a random entry, and Super+Ctrl+W opens the settings.

Keep at least two installed favourites for rotation. The list is `orbit/favorites.txt` inside the repository. Changes can make Git dirty and block desktop.py deploy. Inspect and commit intentional list changes separately. Shader downloads live under `~/.config/orbit-wallpaper-engine/shaders` and must be installed per machine.

## Laptop checklist

Keep the checkout at its final location. Inspect the laptop with `umbriel outputs` from stock Umbriel. The legacy watcher uses enabled connectors. See [legacy setup](portable-deployment.md#legacy-orbit). For standalone fav use, run `set -gx UMBRA_ORBIT_DIR "$PWD/orbit"` from the checkout before calling fav. Keep the existing session available during testing.

- Helium uses an existing policy helper and refresh hook from the local browser integration. Orbit requires separate installation. Check these dependencies before retiring local browser.
- Keep generated state, authentication tokens, backup directories and user credentials outside Git. Existing Git history may include paths specific to the workstation.
