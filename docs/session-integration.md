# Try Umbra alongside your desktop

Run `bash install.sh --plan` as your normal user. On an existing desktop, check that it says `alongside`. Never use the fresh route here. The plan previews a new Standard profile without installing anything. Run `bash install.sh` from your original desktop.

## How Umbra detects a desktop

A graphical session, display manager, greetd configuration, existing Umbra profile or X11/Wayland session entry selects `alongside`. Umbra also checks common desktop configuration paths and installed packages, including GNOME, Plasma, Xfce, Cinnamon, MATE, LXQt, COSMIC and standalone window managers. A saved configuration or an installed but inactive login manager can select this route from a TTY. No detection list covers every custom setup. Check `bash install.sh --plan` first.

## Missing packages

Umbra checks for the packaged Umbriel launcher and session, Noctalia and flock. New profiles also check for Luciole, xdg-open and the selected terminal (Kitty or Alacritty). Imported profiles keep their application choices. If system Python is missing, the installer offers it separately before opening the menus.

Each offer defaults to **No**. Declining a required dependency stops setup before registration. With approval, Umbra previews the transaction and runs `pacman -S --needed` through sudo using your configured repositories. Review pacman’s prompts and decline any proposed removals or replacements. No repository refresh, full upgrade, login manager switch or audio setup is requested. If resolution fails or would update an installed package, update the system separately and try again. Packages stay installed even if a later check fails or you uninstall the session.

Selecting Settings adds a check for python-tomlkit and libnotify. Optional OCR and Orbit build tools remain separate. Alongside sessions use the systemd path tested with Umbriel 1.1 and Noctalia 5.8. At install and login the new launcher checks package ownership, shell syntax and the expected systemd start and shutdown commands. The service and isolation checks still apply. Existing sessions retain their own launcher until reinstalled.

## Session setup

The installer chooses Umbra, Umbra 2, etc. Keep the printed ID. Registration creates a launcher in /usr/local/bin, an entry under /usr/share/wayland-sessions and a private ~/.local/share/ID-session directory. The desktop entry is visible system-wide but only the installing account can use it. A temporary systemd user override selects one compositor profile while a login lock is held. Do not run two graphical logins under one account. Noctalia 5.8 gets private config, data and state roots. Other apps, home, IPC and plugin access still belong to the same user. This is configuration isolation, not a sandbox.

When Umbriel or Noctalia settings exist, one question covers both. Decline import for automatic displays and choose Standard (Kitty, Super+Alt+L cycles layouts) or Personal (Alacritty, Super+L cycles layouts). Both require Luciole. Select US or Swedish separately when starting with a new keyboard configuration. Imported Umbriel settings retain their keyboard layout. Standard is the default. Personal OCR needs grim, slurp, wl-copy and Tesseract with Swedish and English data. Your existing layout and shortcuts remain in the original session. Accept import only for a compatible layout with config.toml, bindings.toml and outputs.toml. Additional includes can contain startup commands. If import fails, rerun and decline it. Neither choice overwrites the original files.

Answering yes imports available settings. Umbra reads native configuration exports with credentials omitted, copies selected launcher, bar and media preferences and one local wallpaper. Plugins require consent. ID and version checks cannot authenticate code. Only copy trusted local plugins. Umbriel Settings and Umbriel Keybinds each have a separate recommended prompt. Enter accepts each offer, including a GitHub download if needed. The installer prefers compatible active local plugins, then uses Git to fetch the selected missing Settings or Keybinds directories from Noctalia’s community repository. Each copy is checked against the widget ID, required configuration hooks and installed Noctalia tools. New version numbers alone do not block installation. These checks do not establish trust. Private copies stay fixed until a new installation. Keybinds scans the private Umbriel file and its includes, even without Settings. Open the keyboard icon and search for Super+L to verify the selected preset. Super+Shift+K opens the native shortcut list. The helper targets the private profile. If a download fails or a plugin is incompatible, the installer warns and continues without that button. Check network access and try another session installation to retry. Open Outputs to adjust positioning and refresh rates. Use Try before Keep. No global theme templates or shared Orbit GUI are started.

Orbit uses wave.frag from the pinned renderer source. Missing build tools, Pillow and development libraries go through the Alongside package review. Declining that transaction cancels installation. Choose static at the Orbit prompt to skip the build. The default private wallpaper is a generated PNG. An imported image takes precedence.

To add animation to an existing static profile, sign out of Umbra and run `bash install.sh --orbit umbra install` from another desktop in this checkout. Substitute the profile ID. Keep the printed backup. The installer preserves existing hooks and adds automatic power switching when powerprofilesctl is available and the main config has no hooks table. For a failed validation the previous files are restored. To disable animation after login, use `bash install.sh --orbit umbra off`. Verify with `bash install.sh --verify umbra`.

The helper builds pinned CleanShirtUK/orbit-wallpaper-engine v0.2.0 in a temporary directory. The original renderer reported coincident origins on a staggered three-display setup. The patch uses output-management positions and converts top-origin coordinates to shader space. Wave and PS3_Home use one canvas per horizontal row, keeping a stacked screen centred. At least half the shorter height must overlap and horizontal spans must be disjoint. A single display keeps the supplied shader. Other shaders keep their own mapping. Recheck mixed DPI and rotation on hardware. After a layout change Noctalia may briefly show the static snapshot. The private worker waits for two matching layouts with static surfaces, then starts the renderer with new row geometry. After three retries within a minute it leaves the static fallback in place. Once the layout settles use `bash install.sh --orbit ID on` to retry. Check `bash install.sh --verify ID` after applying a layout and again after reverting it. Manual pause and power saver take precedence.

Login starts a transient service tied to Umbriel. The default is 30 FPS. Where available, powerprofilesctl and the native profile hook select static on power saver. Use bash install.sh --orbit ID with one action from status, on, off, toggle, fps, next, prev or random. Extra shaders are optional. Super+Alt+A toggles animation and Super+Ctrl+Alt+A cycles FPS where free.

Log in normally and run `bash install.sh --verify`. Check motion, media, applications and shortcuts.

## Remove an alongside session

Log out of Umbra and sign back into your original desktop. From the checkout you used to install it, replace `ID` with the printed session ID (for example, `umbra-2`).

```sh
bash install.sh --status ID
```

Check the paths and make sure the session is inactive. If the ID is correct, remove the extra session.

```sh
bash install.sh --uninstall ID
```

The uninstaller checks the session manifest and registration files. It saves a modified profile in a private `umbra-saved-*` directory and prints the path. Your original desktop stays installed.

For a fresh installation, follow the [fresh Arch recovery instructions](fresh-install.md) instead. File rollback leaves installed packages in place.

## Troubleshoot login

Run `bash install.sh --verify ID` from the active Umbra session, replacing `ID` with the printed session ID. This shows the startup checks normally hidden at login. Older launchers can print successful checks on the way in.

If login stops during validation, run `umbriel config validate -c ~/.local/share/ID-session/config/umbriel/config.toml` from your original desktop. Replace `ID` in the path too. Fix any errors in that private profile before trying again.

## Shortcuts and appearance

Umbriel 1.1 owns window focus and workspace actions. Both config files are checked to retain zoom and avoid conflicts. Super+wheel focuses left/right, Super+Shift+wheel changes workspace and Super+Ctrl+wheel zooms when bound. Custom conflicts may use Alt variants printed by the installer. Noctalia 5.8 uses dock.reserve_space=false. Test Super+D with tiled windows and check lockscreen wallpaper by locking after a shader change.

This session uses Noctalia templates for terminal and border colours. The built-in Umbriel template normally targets shared XDG configuration. The profile uses a private optional include instead. Super+Enter passes a private config to a recognized Alacritty or Kitty command. Unrecognized commands remain unchanged. Other application launch routes can still use the host palette. Luciole colour integration remains pending because its native target is also shared. Orbit snapshot sync needs python-pillow. After changing shader allow up to a minute for the initial snapshot.

Helium is optional only with the existing local browser wrapper, browser hook and Chromium policy. The policy is machine-wide. A transient service restores the previous colour at normal logout if no other colour replaced ours. A crash can leave the policy changed. Inspect status after returning to the original desktop. Uninstallation refuses to discard pending recovery data and prints the recovery command. Avoid simultaneous graphical logins.

LocalSend Plus requires the original active plugin, matching controller source and an installed controller. Its network listener is opt-in. The profile requests hidden visibility and automatic acceptance off. Verify daemon flags and test an actual LAN transfer separately. No app data or controller credentials are imported from the original session. Umbriel Settings uses a private helper environment and the upstream gui-config-path selection.

Orbit v0.2.0's standalone settings frontend manages the shared service. Super+Ctrl+W launches the installed upstream settings app with the private control service, configuration and catalogue. With three or more shaders Super+Ctrl+Alt+W toggles membership while keeping two in rotation. All eligible shaders participate initially. Use --orbit ID list, --orbit ID use PS3_Home.frag or --orbit ID favorite. Super+Alt+Left/Right cycles the rotation and Super+Alt+W picks randomly. No package is installed by these controls.

## Shared greeter

Private shell settings still target the same Noctalia Greeter. On a machine
where the sessions have different wallpapers, one session can replace the
other session’s greeter appearance. To keep one theme, turn off Auto-Sync
Greeter in the other session only. Sign in to the preferred session, confirm
auto-sync is enabled and run `noctalia msg greeter-sync`. Check the result at
logout. Re-enable auto-sync in both sessions to let either one update it.

## Native desktop update

Only for a logged-out numbered Phase 1 profile that still has the old Orbit menu shortcut, run `python -IB session_update.py umbra-3` from the original desktop. Substitute the actual ID. This is a one-time migration. Current installations already contain these changes. Use --verify after selecting that entry again. The updater does not change registration. It saves the previous files in a private sibling directory and rolls back if validation fails. Keep the backup until live verification. To undo while logged out, restore the backed-up bindings.toml to config/umbriel, session_orbit.py to orbit, sync.py (when present) to browser-accent and manifest.json to the profile root. Move the new orbit/native, config/noctalia/zzzz-umbra-tray.toml and, if installed by this update, settings-data and data/noctalia/plugins/umbriel-settings outside the profile. Preserve any newly downloaded shaders.

Noctalia 5.8 tray.drawer combines the icons. The 0.2.1 Settings widget uses the selected private compositor config via gui-config-path and private XDG locations in its copied Python helper only. Verify the path in Home before saving. Keep the original plugin untouched. See https://docs.noctalia.dev/noctalia/v5.8.0/bar/widgets/tray/ and https://noctalia.dev/plugins/community/umbriel-settings .

Orbit v0.2.0 exposes service and file overrides through its control adapter. The new shortcut launches a profile-local copy of the upstream settings launcher, QML, adapter and shader helper. The private config supplies shader selection and rendering parameters to the worker. Use Super+Ctrl+W while animation is active. Verify catalogue, download, apply, shortcuts and logout on hardware. Check that the ordinary desktop renderer remains stopped. The existing browser policy writer and matching Helium refresh hook remain external dependencies. Discovery requires one matching installed system writer and its corresponding user hook.
