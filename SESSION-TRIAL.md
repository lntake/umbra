# Umbra session trial

This development patch targets guided checkpoint 4089783. Keep this checkout for removal. Use a regular desktop account.

Run `bash install.sh --plan` to print the detected route without installing. Run `bash install.sh` to follow that route. Existing session files, common desktop packages, login managers, selected configuration directories or a live graphical session select the additional-session route. This is a conservative heuristic. Check the plan on custom machines. No detected desktop continues into the existing fresh Arch installer, including its full system upgrade and greeter questions. Use that path only on a disposable clean installation with a recovery snapshot.

## Additional session

This trial reuses installed Python, Umbriel, Noctalia and a compatible packaged systemd launcher. It does not bootstrap missing dependencies. Unrecognized launcher versions or include layouts require review. The supported workstation shape uses bindings.toml and outputs.toml. Without an existing Umbriel config the Standard fallback requires Kitty and Luciole.

The session selector is visible system-wide but restricted to the installing account. The installer uses sudo to register /usr/local/bin/umbra-session and /usr/share/wayland-sessions/umbra.desktop. No existing login service is restarted. The user profile is ~/.local/share/umbra-session. The packaged launcher sees a temporary user runtime drop-in only during the Umbra login. Avoid simultaneous graphical sessions for the same account. Select the original desktop if login fails. A reboot clears a stale runtime drop-in.

Each launch checks for shared startup dependencies and already-running Orbit services. Only the Noctalia shell gets private config and state roots. Plugins, Orbit and template integrations are held back. Application data, caches and the user service manager remain shared.

## Removal

Check `bash install.sh --status`. Log out of Umbra and select the original desktop. Run `bash install.sh --uninstall` to remove registration and preserve changed profile data in the reported private directory. Alternatively use `bash install.sh --purge` and confirm PURGE to discard even changed content in the dedicated profile. Pick one removal mode. Purge does not delete prior archives or unrelated staging directories. Both modes refuse changed system registration files. Neither removes packages or reverses the fresh installer.

Run `python -IB test_session_route.py` for offline checks.
