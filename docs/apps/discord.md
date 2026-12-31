# Discord and GoofCord

[All app guides](README.md)

## GoofCord with solid text

1. Open [GoofCord](https://github.com/Milkshiift/GoofCord) settings and enable window transparency. Quit the client completely, including its tray process, and reopen it.
2. In your client mod’s theme settings, enable a theme designed for transparent backgrounds, such as [Translucence](https://github.com/CapnKitten/BetterDiscord/tree/master/Themes/Translucence). Review third-party CSS and its imports before loading it. Disable conflicting themes first.
3. If the theme draws its own background image, disable it in the theme options. Check the message pane, channel list and pop-up menus against your wallpaper.

To revert, disable the theme, turn off window transparency and restart GoofCord.

## Discord or GoofCord without a theme

For a subtle fade while another app has focus, follow the [window rule steps](README.md#window-rules). This also works without a Discord client mod.

```toml
[[window_rule]]
match.app_id = "^discord$"
match.is_focused = false
opacity = 0.90
```

For the GoofCord Flatpak, try `"^io[.]github[.]milkshiift[.]GoofCord$"` if that matches the ID shown by `umbriel windows`. Return focus to the chat to see it at full opacity.
