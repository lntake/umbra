# Steam

[All app guides](README.md)

This example targets the Friends list in native Linux Steam. It assumes you already use [Millennium](https://steambrew.app/), a third-party Steam modification. If you prefer to keep Steam stock, skip this guide. A broad compositor rule can also fade chat, video and overlay windows.

1. In Millennium, enable transparent Steam windows and select a compatible theme such as **Simply Dark**. Restart Steam using **Steam → Exit**.
2. Save a copy of your existing Quick CSS. On the native setup used here the file is `~/.config/millennium/quick.css`. If your installation uses a different path, use Millennium’s Quick CSS editor.
3. Append this block to the existing CSS and save it.

```css
/* Umbra Friends start */
.FriendsListContent {
    background: rgba(15, 15, 23, 0.80) !important;
}
.FriendsListContent .friend,
.FriendsListContent .friend * {
    text-shadow: 0 1px 2px rgba(0, 0, 0, 0.95) !important;
}
/* Umbra Friends end */
```

4. Reopen **Friends & Chat**. Restart Steam if needed. Change `0.80` to `0.90` for a darker panel or `0.75` for more wallpaper.

The Store, Library and chat panes have separate backgrounds. This small example leaves those alone. If Friends stays opaque, check the theme and transparent windows setting first. Steam updates can change CSS selectors.

**Undo** by removing the marked block, restoring the previous theme and transparency setting, then restarting Steam.
