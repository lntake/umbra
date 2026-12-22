# Umbra

A keyboard-driven Wayland desktop for Arch Linux. Bring the same shortcuts to your laptop and your workstation, and let each machine handle its own displays.

## What is Umbra?

Umbra brings [Umbriel](https://docs.noctalia.dev/umbriel/), [Noctalia](https://noctalia.dev/) and Luciole together with a set of keyboard shortcuts, desktop settings and optional animated wallpapers.

**Portable setup is in testing for v0.3.0.** [Try it in an Arch VM](#installation).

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

Umbra targets Arch Linux and Arch-based distributions. You bring a working system and install packages with your usual tools. Umbra configures your desktop account. It leaves your bootloader and login manager alone.

The portable setup works from this public repository. Choose optional [community widgets](docs/community.md) for shortcuts, desktop settings, tasks, notes, CPU activity, SSH and LocalSend. The Orbit power and wallpaper integration has been tested on a single laptop display. Multi-monitor testing is still ahead.

## Arrange your monitors

If you enabled the optional Umbriel Settings plugin, open it from the Noctalia bar and choose **Outputs**. Drag displays to match your desk. Select a display to change its resolution or refresh rate. Choose **Try**, then **Keep** if the layout looks right. If the bar shortcut is missing, run `noctalia msg panel-toggle 0rz0rz0rz/umbriel-settings:main`.

## Configuration

Start with **Standard** for Kitty and the default browser. Choose **Personal** for Alacritty, a preference for Helium and resize shortcuts suited to a Swedish keyboard.

Both presets use native TOML. Umbriel places displays automatically unless you keep an existing `outputs.toml` or supply a layout. You can change the shell’s appearance in Noctalia.

| Shortcut | Action |
| --- | --- |
| Super + Space | Open the launcher |
| Super + Enter | Open a terminal |
| Super + W | Close the focused window |
| Super + Shift + S | Capture and annotate a region |
| Super + Shift + K | Show keyboard shortcuts |

## Installation

For a fresh Arch VM, see the [guided installation](docs/fresh-install.md). Run `bash install.sh` after cloning for the guided route. The steps below describe the manual route.

> **Use a disposable VM for the first trial.** Take a snapshot before installing packages. File rollback only covers changes made by Umbra.

From a fresh Arch VM with Git installed, clone the portable branch into a directory you can keep. Keep it available for rollback and optional Orbit integration.

```sh
git clone --branch feature/portable-installation https://github.com/lntake/umbra.git
cd umbra
```

1. Follow the [Arch desktop guide](docs/arch-desktop.md) to install the packages and check the stock session.
2. Pick a [keyboard preset](docs/keyboard-presets.md). Log out of the graphical session and follow the [deployment and rollback guide](docs/portable-deployment.md) from a local TTY.
3. For animated wallpapers, complete the [optional Orbit setup](docs/orbit-fresh.md) after the desktop works.

See [additional Wayland sessions](docs/session-integration.md) for the alongside trial and removal instructions.
