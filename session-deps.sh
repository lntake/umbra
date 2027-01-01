#!/usr/bin/env bash
# Alongside only. No database refresh, system upgrade or service activation.
set -euo pipefail
mode=${1:?}
profile=${2:?}
case $mode in plan|install) ;; *) exit 2 ;; esac
missing=()
need() {
    if ! command -v "$1" >/dev/null; then missing+=("$2"); fi
}
if [[ $profile == orbit ]]; then
    shift 2
    for package in "$@"; do
        case $package in
            git|make|gcc|pkgconf|python-pillow|wayland|libglvnd|libpng) missing+=("$package") ;;
            *) echo "Unexpected Orbit dependency" >&2; exit 2 ;;
        esac
    done
elif [[ $profile == bootstrap ]]; then
    [[ -x /usr/bin/python ]] || missing+=(python)
else
    if [[ ! -x /usr/bin/start-umbriel || ! -x /usr/bin/umbriel ||
          ! -f /usr/share/wayland-sessions/umbriel.desktop ]]; then
        missing+=(umbriel)
    fi
    [[ -x /usr/bin/noctalia ]] || missing+=(noctalia)
    need flock util-linux
    if [[ ${3:-} == settings ]]; then
        /usr/bin/python -IB -c 'import tomlkit' 2>/dev/null || missing+=(python-tomlkit)
        need notify-send libnotify
    fi
    case $profile in
        standard|personal)
            need luciole luciole
            need xdg-open xdg-utils
            if [[ $profile == personal ]]; then
                need alacritty alacritty
            else
                need kitty kitty
            fi ;;
        import) ;; # Keep the user's existing application choices.
        *) exit 2 ;;
    esac
fi
if (( ! ${#missing[@]} )); then exit 0; fi
printf 'Missing alongside requirements (%s): %s\n' "$profile" "${missing[*]}"
if [[ $mode == plan ]]; then exit 0; fi
echo 'Use your configured pacman repositories? No database refresh or full system upgrade.'
echo 'Review the transaction. Decline any removals or replacements. Installed packages remain after session removal.'
read -r -p 'Install the missing requirements? [y/N] ' answer || answer=
if [[ ${answer,,} != y && ${answer,,} != yes ]]; then
    echo 'Cancelled before installing these packages or registering a session.'
    exit 1
fi
if ! planned=$(/usr/bin/pacman -Sp --needed --print-format '%n' -- "${missing[@]}"); then
    echo 'Could not resolve packages. Check your repositories and update the system separately before retrying.' >&2
    exit 1
fi
installed=$(/usr/bin/pacman -Qq)
while read -r pkg; do
    [[ -n $pkg ]] || continue
    if grep -Fxq -- "$pkg" <<< "$installed"; then
        echo "Transaction would change installed package $pkg. Update your system separately and retry." >&2
        exit 1
    fi
done <<< "$planned"
if [[ -z $planned ]]; then
    echo 'Packages already installed but required files missing. Check the installation before retrying.' >&2
    exit 1
fi
umask 022
if ! /usr/bin/sudo -- /usr/bin/pacman -S --needed -- "${missing[@]}"; then
    echo 'Package installation cancelled or failed. Review the output above before retrying.' >&2
    exit 1
fi
if [[ " ${missing[*]} " == *' umbriel '* ]]; then
    /usr/bin/systemctl --user daemon-reload
fi
