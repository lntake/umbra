# Sourced before any fresh-install changes. No Python required on clean Arch.
desktop_route() {
    local dir f packages dm
    if [[ -n ${DISPLAY:-}${WAYLAND_DISPLAY:-}${XDG_CURRENT_DESKTOP:-} ||
          -L /etc/systemd/system/display-manager.service || -e /etc/systemd/system/display-manager.service ||
          -e /etc/greetd/config.toml || -L /etc/greetd/config.toml ]]; then
        echo alongside; return
    fi
    for f in "$HOME"/.local/share/umbra{,-[0-9]*}-session; do
        if [[ -e $f || -L $f ]]; then echo alongside; return; fi
    done
    for dir in /usr/{local/,}share/{wayland-sessions,xsessions} "${XDG_DATA_HOME:-$HOME/.local/share}"/{wayland-sessions,xsessions}; do
        for f in "$dir"/*.desktop; do
            if [[ -f $f || -L $f ]]; then echo alongside; return; fi
        done
    done
    for f in "${XDG_CONFIG_HOME:-$HOME/.config}"/{umbriel,noctalia,hypr,sway,niri,plasma-workspace,kwinrc,xfce4} "$HOME/.xinitrc"; do
        if [[ -e $f || -L $f ]]; then echo alongside; return; fi
    done
    packages=$(pacman -Qq) || return 1
    if grep -Eq '^(plasma-workspace|gnome-shell|xfce4-session|cinnamon|mate-session-manager|lxqt-session|cosmic-session|i3-wm|openbox|sway|hyprland|niri|umbriel|noctalia)$' <<< "$packages"; then
        echo alongside; return
    fi
    dm=$(systemctl show display-manager.service -p LoadState --value) || [[ $dm == not-found ]] || return 1
    if [[ $dm == not-found ]]; then echo fresh; else echo alongside; fi
}
