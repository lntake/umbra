# Umbra

A keyboard-driven Wayland desktop for Arch Linux. Bring the same shortcuts to your laptop and your workstation, and let each machine handle its own displays.

## What is Umbra?

Umbra brings [Umbriel](https://docs.noctalia.dev/umbriel/), [Noctalia](https://noctalia.dev/) and Luciole together with a set of keyboard shortcuts, desktop settings and optional animated wallpapers.

[What’s new in v0.3.0](CHANGELOG.md#v030) · [Try Umbra in an Arch VM](#installation)

## Why Umbra?

Setting up a second desktop usually means choosing between copying a pile of machine-specific settings and starting over. Umbra separates the way you work from the hardware you work on.

- **Keep your workspace together.** Move a whole workspace to another screen, or tuck a terminal into the scratchpad and bring it back wherever you need it.
- **Learn one set of everyday shortcuts.** Both presets use the same keys to launch apps, browse files, annotate screenshots and look up shortcuts.
- **Keep your wallpaper when you pause the animation.** With Orbit, you can freeze the current scene and keep Noctalia’s matching colours. An optional power hook does this automatically in power-saver mode.

## What it includes

| Component | What you get |
| --- | --- |
| Umbriel | Tiling, stacking and scrolling layouts, workspace navigation and window management |
| Noctalia | Launcher, dock, notifications, clipboard history, screen lock and screenshot annotation |
| Luciole | A graphical file manager on Super + E |
| Umbra | Two keyboard presets, configuration checks, backups and file rollback |
| Orbit (optional) | Animated wallpapers, favourite switching and 30 or 60 FPS targets |

## Scope

Umbra targets Arch Linux and Arch-based distributions. The fresh Arch installer performs a full system upgrade and enables Noctalia Greeter at boot, then starts greetd as its last step. Save your work on tty1 before confirming. If another session occupies tty1 or its status is unknown, the greeter starts at the next boot. On eligible fresh greetd setups, optional GNOME Keyring integration changes greetd PAM to unlock the Login keyring at password sign-in. On existing desktops, the alongside route preserves installed packages and the login manager. It requires the supported Umbriel launcher and Noctalia. Both routes leave the bootloader alone.

The portable setup works from this public repository. Choose optional [community widgets](docs/community.md) for shortcuts, desktop settings, tasks, notes, CPU activity and LocalSend. We strongly recommend Umbriel Settings for monitor setup and Umbriel Keybinds for searching your shortcuts. Umbra enables scanning of included shortcut files. Orbit display recovery has been tested on a three-monitor CachyOS workstation.

Clean profiles start in Dwindle tiling. The first tiled window fills the available space and the next splits it. Cycle layouts with Super+Alt+L on Standard or Super+L on Personal.

## Trust and optional features

Umbra is an experimental hobby project provided as-is, without a support commitment. Community plugins run as your account, can access files and the network, and may change after review. Use them at your discretion. Umbra offers no warranty or support for third-party plugins. Skip them for a native bar.

LocalSend opens a network listener. Review your firewall before enabling it. SSH and firewall setup are left to you. Automatic greeter matching allows appearance updates from your active local account without another prompt. The login wallpaper is public and authentication stays enabled. See [installation and recovery](docs/fresh-install.md) and [optional machine-wide browser colour](docs/helium.md).

## Arrange your monitors

If you enabled the optional Umbriel Settings plugin, open it from the Noctalia bar and choose **Outputs**. Drag displays to match your desk. Select a display to change its resolution or refresh rate. Choose **Try**, then **Keep** if the layout looks right. If the bar shortcut is missing, run `noctalia msg panel-toggle 0rz0rz0rz/umbriel-settings:main`.

Fresh Orbit installs align the bundled wave across horizontal rows with multi-monitor scaling enabled. See [display setup and recovery](docs/orbit-fresh.md).

## Configuration

Start with **Standard** for Kitty and the default browser. Choose **Personal** for Alacritty and Helium when installed or available as `cachyos/helium-browser-bin`. Other fresh profiles default to Firefox. Choose US or Swedish separately. Review the selected settings and plugins before confirming the system upgrade.

Both presets use native TOML. Umbriel places displays automatically unless you keep an existing `outputs.toml` or supply a layout. You can change the shell’s appearance in Noctalia.

| Shortcut | Action |
| --- | --- |
| Super + Space | Open the launcher |
| Super + Enter | Open a terminal |
| Super + W | Close the focused window |
| Super + Shift + S | Capture and annotate a region |
| Super + Shift + K | Show keyboard shortcuts |

## Installation

**VMware guests** may see a black screen at login or after signing in. The installer defaults to cancelling. See [VMware test results](docs/fresh-install.md#vmware-guests).

Use a disposable Arch VM for the first trial. Take a snapshot before changing packages. Keep the checkout for rollback and optional Orbit integration.

```sh
git clone https://github.com/lntake/umbra.git
cd umbra
git --no-pager log -1 --oneline
bash install.sh --plan
```

Check the route before running `bash install.sh`. Read the [fresh Arch guide](docs/fresh-install.md) or the [alongside guide](docs/session-integration.md) first. If you see `fresh` on an existing desktop, stop.

### Manual setup

1. Follow the [Arch desktop guide](docs/arch-desktop.md) to install the packages and check the stock session.
2. Pick a [keyboard preset](docs/keyboard-presets.md). Log out of the graphical session and follow the [deployment and rollback guide](docs/portable-deployment.md) from a local TTY.
3. For animated wallpapers, complete the [optional Orbit setup](docs/orbit-fresh.md) after the desktop works.

See [additional Wayland sessions](docs/session-integration.md) for the alongside trial and removal instructions.

## License

Umbra’s original code, configuration and documentation are available under the [MIT License](LICENSE). You can use, modify, distribute or sell them. Keep the copyright and permission notices with copies or substantial portions.

Umbriel, Noctalia, Luciole, Orbit, community plugins and other third-party software retain their own licenses. Umbra is provided as is, without a commitment to support, maintenance or updates.

## Terminal startup

All fresh desktop choices include Fastfetch on normal terminal startup,
including Minimal. Existing terminal files are preserved. With Personal
shortcuts on Recommended or Personal, Alacritty runs Fish with a compact
Starship prompt, Eza listings, Bat for manual pages and a Nerd Font.
Kitty and Minimal use the login shell. SSH and direct commands stay unchanged.
Open a new terminal to verify one greeting. Use desktop rollback for new
configuration files. Package installation is separate. Alongside sessions
continue to use the host terminal setup.
