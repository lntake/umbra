# Umbra

A keyboard-driven Wayland desktop for Arch Linux. [Umbriel](https://docs.noctalia.dev/umbriel/) tiles the windows, [Noctalia](https://noctalia.dev/) handles the shell, and Luciole opens your files.

Move an entire workspace to another monitor, tuck a window into the scratchpad, or switch between tiling, stacking and scrolling. With Orbit installed, you can freeze the wallpaper on its current frame and keep the colours.

## First run

Start with `docs/arch-desktop.md`, then follow `docs/portable-deployment.md`. The portable setup is still in testing. Try it in a fresh account first.

Umbriel arranges your displays automatically unless you supply a layout. **Standard** uses Kitty. **Personal** switches to Alacritty and puts the resize shortcuts on keys that suit a Swedish keyboard.

| Keys | Both presets |
| --- | --- |
| Super + Space | Open the launcher |
| Super + Enter | Open a terminal |
| Super + E | Browse files |
| Super + W | Close the focused window |
| Super + Shift + S | Capture and annotate a region |
| Super + Shift + K | Show all shortcuts |

Both presets include Orbit shortcuts. They only work after the separate setup in `docs/orbit-fresh.md`. The wallpaper and power hooks have been tested on a single laptop display.
