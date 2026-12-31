# App transparency

[Back to Umbra](../../README.md)

Choose one app to start. Put it over a bright part of the wallpaper and check small text before turning the opacity down further. The installer leaves these changes to you.

| App | Suggested approach |
| --- | --- |
| [Discord and GoofCord](discord.md) | Use a transparent theme in GoofCord or fade an inactive Discord window |
| [TIDAL Hi-Fi](tidal.md) | Pair the built-in Transparent theme with window transparency |
| [Steam](steam.md) | Customise Friends with Millennium and Quick CSS |
| [Jellyfin Desktop](jellyfin.md) | Fade the inactive window and keep fullscreen playback opaque |
| [Kitty and Alacritty](terminals.md) | Adjust the terminal background while keeping text solid |

## Window rules

An app theme can leave text and artwork solid. Umbriel’s opacity setting fades **everything** in the window, including images and video. Use the rules below only when that trade-off suits you.

1. Open the app and run `umbriel windows` in a terminal. Find the app ID in the first column. Ignore the focus marker `*`. Check the actual ID even if the example looks right.
2. On a fresh profile, back up `~/.config/umbriel/config.toml` before editing. For an alongside session, use its private config instead. Run `bash install.sh --status ID` from the checkout and locate the config at `~/.local/share/ID-session/config/umbriel/config.toml`. If uncertain, leave the original desktop’s file alone.
3. Append the app’s entire `[[window_rule]]` block at the end of the active config. Replace the sample ID with yours. Keep the anchors and write literal dots as `[.]` because the match is a regular expression.
4. Run `umbriel config validate -c /path/to/config.toml` with that file’s actual path. If validation fails, remove the new block. After validation, sign out and back in if needed. Switch focus between the app and a terminal to compare.

To undo a rule, remove just its block and validate again. Avoid stacking multiple opacity rules on the same window. See [Umbriel window rules](https://docs.noctalia.dev/umbriel/window-rules/).
