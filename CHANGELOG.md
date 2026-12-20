# Changelog

## Unreleased
- Add the portable Orbit renderer drop-in and single-display VM provisioning steps for standalone Orbit v0.2.0.
- Document the Arch package resolution for both presets and keep the stock session test separate from portable configuration installation.
- Change validate and deploy to portable defaults. Use --legacy for workstation files. Add preset selection, optional outputs, conflict checks and recovery. See [deployment](docs/portable-deployment.md).
- Extend Standard navigation and output controls, simplify Personal and add Swedish resizing, zoom and size cycling. See [presets](docs/keyboard-presets.md).
- Align Personal playback and speaker keys with Standard through Noctalia, including while locked.
- Add [portable keyboard presets](docs/keyboard-presets.md) with Standard selected by default and Orbit shortcuts included in both Standard and Personal.
- Wait for Umbriel to map Orbit before suppressing the native wallpaper on the single-output trial.
- Add opt-in single-output Orbit background ownership and exit cleanup. See [native surfaces](docs/orbit-surfaces.md).
- Add optional Noctalia power profile handling for portable Orbit. See docs/orbit-power.md.
- Order optional Orbit login recovery after the Umbriel session target for the portable Orbit trial. See docs/orbit-portable.md.

- Add optional event-driven Orbit snapshot sync trial, with native output discovery, validated persistent PNGs and systemd path units. Preserve the legacy watcher. See [portable Orbit](docs/orbit-portable.md).


- Added optional Noctalia browser colour integration, offline tests and removal instructions.
- Documented the stock Arch desktop trial, optional terminal examples and the workstation display limitation.


- Use Noctalia for screenshots, annotation and colour picking. Remove Omasnap integration and its deployment prompt. See [Capture tools](docs/capture-tools.md).

- Added Static wallpaper mode with Super+Alt+A, optional notifications and watcher restart support. See [Orbit animation](docs/orbit-animation.md).

- Added Orbit 30/60 FPS cycling with Super+Ctrl+Alt+A, optional notifications and recovery records. See [Orbit FPS](docs/orbit-fps.md).

- Add searchable spawn descriptions and Super+Shift+K for native shortcut help. Document the optional community panel.

- Support explicit --monitors for validation and deployment. Drop the Swedish locale gate and move Radeon gaming checks behind --radeon-gaming.

- Add Linux hardware inventory, optional Umbriel display checks and create-only private detected.toml generation.
- Deploy Noctalia fragments including dock, icons and native polkit authentication. Preserve matching links and scope rollback to each deployment.
