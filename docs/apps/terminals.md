# Kitty and Alacritty

[All app guides](README.md)

Back up your active terminal config. Edit the existing setting if present. Keep the current terminal open while you test a new one.

## Kitty · Standard preset

In `~/.config/kitty/kitty.conf`, set the background opacity.

```conf
background_opacity 0.85
```

## Alacritty · Personal preset

In `~/.config/alacritty/alacritty.toml`, adjust `opacity` under the existing `[window]` heading. Add the heading only if it is missing.

```toml
[window]
opacity = 0.85
```

Start a new terminal process. The default background should show the wallpaper while text stays solid. Full-screen terminal apps may paint their own backgrounds. For a solid terminal, set the value to `1.0`. To undo the edit, restore the previous value or remove the setting you added.

[Kitty configuration](https://sw.kovidgoyal.net/kitty/conf/#opt-kitty.background_opacity) · [Alacritty configuration](https://alacritty.org/config-alacritty.html)
