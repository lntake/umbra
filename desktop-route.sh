# Sourced before any fresh-install changes. No Python required on clean Arch.
desktop_route() {
    local dir f packages dm pkg
    local -a roots
    case ${XDG_SESSION_TYPE:-} in x11|wayland) echo alongside; return ;; esac
    case ${XDG_SESSION_DESKTOP:-${DESKTOP_SESSION:-}} in
        ''|tty|console|none) ;;
        *) echo alongside; return ;;
    esac
    if [[ -n ${DISPLAY:-}${WAYLAND_DISPLAY:-}${XDG_CURRENT_DESKTOP:-} ||
          -L /etc/systemd/system/display-manager.service || -e /etc/systemd/system/display-manager.service ||
          -e /etc/greetd/config.toml || -L /etc/greetd/config.toml ]]; then
        echo alongside; return
    fi
    for f in "$HOME"/.local/share/umbra{,-[0-9]*}-session; do
        if [[ -e $f || -L $f ]]; then echo alongside; return; fi
    done
    IFS=: read -r -a roots <<< "${XDG_DATA_DIRS:-}"
    for dir in /usr/{local/,}share "${XDG_DATA_HOME:-$HOME/.local/share}" "${roots[@]}"; do
        [[ $dir == /* ]] || continue
        for f in "$dir"/{wayland-sessions,xsessions}/*.desktop; do
            if [[ -f $f || -L $f ]]; then echo alongside; return; fi
        done
    done
    dir=${XDG_CONFIG_HOME:-$HOME/.config}
    for f in "$dir"/{umbriel,noctalia,hypr,sway,niri,plasma-workspace,kwinrc,plasmashellrc,plasma-org.kde.plasma.desktop-appletsrc,xfce4} \
             "$dir"/{gnome-session,gnome-shell,cinnamon,mate-session,lxqt,lxsession,cosmic,budgie-desktop,deepin,xfce4-session} \
             "$dir"/{i3,bspwm,awesome,qtile,openbox,labwc,river,wayfire.ini,swayfx,xmonad,herbstluftwm} \
             "$HOME"/{.xinitrc,.xsession,.i3,.xmonad,.fluxbox,.icewm,.cinnamon,.local/share/gnome-shell}; do
        if [[ -e $f || -L $f ]]; then echo alongside; return; fi
    done
    packages=$(pacman -Qq) || return 1
    while IFS= read -r pkg; do
        case ${pkg%-git} in
            plasma-workspace|gnome-shell|gnome-session|xfce4-session|cinnamon|mate-session-manager|lxqt-session|cosmic-session|\
            budgie-desktop|lxsession|pantheon-session|deepin-session|enlightenment|\
            i3-wm|openbox|sway|swayfx|hyprland|niri|umbriel|noctalia|awesome|bspwm|qtile|xmonad|\
            labwc|wayfire|river|dwm|dwl|icewm|fluxbox|herbstluftwm|\
            sddm|lightdm|gdm|greetd|ly|plasma-login-manager)
                echo alongside; return ;;
        esac
    done <<< "$packages"
    dm=$(systemctl show display-manager.service -p LoadState --value) || [[ $dm == not-found ]] || return 1
    if [[ $dm == not-found ]]; then echo fresh; else echo alongside; fi
}
