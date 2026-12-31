# TIDAL Hi-Fi

[All app guides](README.md)

In [TIDAL Hi-Fi](https://github.com/Mastermindzh/tidal-hifi), the window and the theme each control part of the effect.

1. Open the desktop client’s settings. Under **Window**, enable **Window transparency**.
2. Find **Theme files → Current theme** and select **Transparent**.
3. Quit the client completely and reopen it. The wallpaper should show through the main view while the side panels retain a dark tint.

If you see a solid background, check both settings and temporarily disable any custom CSS. Builds without the [Transparent theme](https://github.com/Mastermindzh/tidal-hifi/blob/master/src/themes/Transparent.scss) can use the [window rule approach](README.md#window-rules) with the app ID `tidal-hifi` if it matches your installation. Use the [Discord example](discord.md) as a starting point.

**Undo** by choosing **Tidal - Default**, disabling **Window transparency** and restarting. Try this if maximising the window stops working correctly.
