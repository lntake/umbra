# Jellyfin Desktop

[All app guides](README.md)

For a media player, keep the picture opaque in fullscreen. This optional rule fades an unfocused, windowed [Jellyfin Desktop](https://github.com/jellyfin/jellyfin-desktop) client.

1. Follow the [window rule steps](README.md#window-rules). Replace the example ID with the one reported for your client. If you watch through a browser, skip this rule so you don’t fade unrelated tabs.
2. Append the block and validate the file.

```toml
[[window_rule]]
match.app_id = "^jellyfin-desktop$"
match.is_focused = false
match.is_fullscreen = false
opacity = 0.90
```

3. Open the library and focus another window. The library should fade slightly. Play a video fullscreen and focus a window on a second monitor if available. The picture should stay opaque.

Windowed video and subtitles also fade when you switch focus. If you often watch on a second screen in a window, remove the block and validate again. A library-only effect would require the client to distinguish browsing from playback. This rule cannot detect that state.
