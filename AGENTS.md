# Umbra development instructions

## Check upstream before designing any change

Apply this to every Umbra change, including fixes, scripts, shortcuts, integration
work, deployment, host profiles, documentation and changes to existing features.
For each affected area, check both Umbriel and Noctalia first. Use the
[project review](docs/upstream-review.md) as the starting point.

1. State the required behaviour and who already owns it. Inspect the current
   checkout, installed versions, relevant native TOML, CLI help, IPC, events,
   templates and supported integrations. Check version-matched upstream docs
   or source. Check the actual provider too, such as Orbit, UPower or systemd.
2. Prefer native defaults, then native configuration, then documented interfaces.
   Compare existing solutions against the same UX, privacy, reliability, portability
   and recovery requirements. Community plugins require review and explicit consent.
3. Reuse an existing implementation where it fits. Write only the missing glue.
   Identify overlapping scripts, dependencies, state and services. Keep a working
   fallback until parity and migration are verified. No silent preference resets.
4. Record the decision with the change in its docs or commit body. Include both
   upstream findings, evidence and versions, the gap, the decision, and how to
   verify or undo it. For unaffected components a short reason suffices. Mark
   unknowns and test them before relying on them. Refresh the review when a
   decision changes, when upstream changes affect it, and before each release.

## Keep the desktop minimal

Use the upstream stack, configuration and reviewed integrations first. Outside
Orbit, add code only after documenting why existing options cannot do the job.
Keep Orbit adaptations small too. Test the stock session first on new hosts.
Preserve functioning services, shortcuts and display layouts. Keep personal
choices optional and avoid enabling third-party plugins without explicit consent.

## Reproducibility

Everything necessary to recreate the desktop must be documented in the repository.
Installation and recovery must never depend on historical conversations.

## Development requirements

- Update relevant documentation whenever functionality changes.
- Document dependencies, configuration files and installation procedures.
- Document keyboard shortcuts and command-line utilities.
- Provide verification and recovery instructions for significant changes.
- Prefer idempotent installation and deployment procedures.
- Preserve existing user configuration through backups.
- Validate configuration before deployment.
- Keep machine-specific configuration in the private umbra-hosts repository.
- Generic installations must work without private host profiles.
- Never commit credentials, private keys, tokens or authentication data.
- Avoid hardcoded usernames and machine-specific paths.
- Preserve existing bootloaders and display managers unless explicitly requested.
- Keep optional integrations independently installable.
- Record tested versions and compatibility limitations.
- Keep installation, upgrade and rollback documentation current.

## Release requirements

- Maintain a changelog.
- Verify deployment on supported hardware profiles.
- Document known limitations and breaking changes.
- Test clean installation before declaring a stable portable release.
