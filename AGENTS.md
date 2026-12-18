# Umbra development instructions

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
