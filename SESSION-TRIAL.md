# Additional Wayland sessions

Use the [alongside installation and recovery guide](docs/session-integration.md)
from this checkout. The retired standalone download had different commands.
Run `bash install.sh --plan` first and confirm the route is `alongside`.
Keep the printed ID for verification and removal.

### Login diagnostics

The Umbra launcher checks dependencies before starting Umbriel 1.1.0 or
Noctalia 5.8.0. Neither controls this console output. Only the graph
check’s stdout is suppressed during login. Errors still reach stderr and
stop startup. Run bash install.sh --verify umbra in the active profile to
see the full report. Previously installed launchers remain supported and
keep printing notices until updated. Restoring the original launcher
restores the messages. No compositor or greeter changes are required.
