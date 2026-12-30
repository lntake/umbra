#!/usr/bin/env bash
# Arch Linux guided setup and additional-session trial.
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
# Keep the guided fresh path behind desktop detection, including from SSH.
source ./desktop-route.sh
case ${1-install} in
    --status|--uninstall|--verify|--orbit)
        exec python -IB ./session.py "$@" ;;
    install|--plan)
        if (( $# > 1 )); then echo 'Use bash install.sh or bash install.sh --plan alone.' >&2; exit 2; fi ;;
    *) echo 'Usage: bash install.sh [--plan|--status ID|--uninstall ID|--verify [ID]|--orbit ID ACTION]' >&2; exit 2 ;;
esac
route=$(desktop_route) || { echo 'Desktop detection inconclusive. No changes.' >&2; exit 1; }
echo "Umbra installation route: $route"
if [[ $(systemd-detect-virt --vm 2>/dev/null) == vmware ]]; then
    echo 'VMware detected. Noctalia Greeter may exit repeatedly or the desktop may stay black.' >&2
    echo 'Take a VM snapshot before continuing. See docs/fresh-install.md for tested configurations.' >&2
    if [[ ${1-install} == install ]]; then
        answer=
        if [[ -t 0 ]]; then
            read -r -p 'Continue installing on VMware? [y/N] ' answer || answer=
        fi
        case ${answer,,} in
            y|yes) ;;
            *) echo 'Installation cancelled. No changes made.' >&2; exit 1 ;;
        esac
    fi
fi
if [[ $route == fresh && ${1:-} == --plan ]]; then exit 0; fi
if [[ $route == alongside ]]; then
    echo 'Additional session only. Existing packages, services and login manager are retained.'
    command -v python >/dev/null || { echo 'Additional session requires an existing Python installation.' >&2; exit 1; }
    exec python -IB ./session.py "$@"
fi
[[ $route == fresh ]] || exit 1
stage=preflight
target_changed=0
backup=
candidate=
armed=0
starting=0
config=/etc/greetd/config.toml
config_matches() {
    sudo test -f "$config" && sudo test ! -L "$config" && sudo cmp -s -- "$1" "$config"
}
request="$HOME/.local/state/umbra-orbit/greeter-request"
request_id=
source ./greeter-auth.sh
source ./keyring.sh
die() { printf 'Umbra: %s\n' "$*" >&2; exit 1; }
finish() {
    local rc=$?
    (( rc )) || return 0
    set +e
    if [[ -n $candidate ]]; then rm -f -- "$candidate"; fi
    printf 'Stopped during %s. No reboot requested.\n' "$stage" >&2
    if [[ -n $request_id && -f $request && ! -L $request ]] &&
       [[ $(stat -c '%d:%i:%z' -- "$request") == "$request_id" ]] &&
       cmp -s -- "$request" - <<< "$greeter_theme"; then
        rm -- "$request" || echo "Check pending request at $request" >&2
    fi
    undo_appearance_sync
    undo_keyring || echo "Check greetd PAM manually against $backup/pam.original" >&2
    if (( armed )); then
        printf 'Undoing graphical login. Original config in %s\n' "$backup" >&2
        if (( starting )); then sudo systemctl disable --now greetd.service; fi
        if config_matches "$backup/config.enabled"; then
            sudo cp -a -- "$backup/config.toml" "$backup/config.restore" &&
                sudo mv -T -- "$backup/config.restore" "$config" ||
                echo "Could not restore $config. Review $backup" >&2
        elif ! config_matches "$backup/config.toml"; then
            echo "Preserving unexpected $config. Compare with $backup/config.toml" >&2
        fi
        if (( target_changed )); then sudo systemctl set-default multi-user.target; fi
        if (( starting )); then sudo systemctl start getty@tty1.service; fi
    fi
}
trap finish EXIT
trap 'exit 130' INT TERM HUP
[[ $EUID != 0 && -f /etc/arch-release && -f desktop.py ]] ||
    die 'Run from a fresh Arch checkout as your regular user.'
[[ -z ${DISPLAY:-}${WAYLAND_DISPLAY:-} ]] || die 'Leave the desktop before installing.'
[[ -t 0 ]] || die 'Run interactively from SSH or a text console.'
for cmd in sudo pacman systemctl loginctl git; do command -v "$cmd" >/dev/null || die "Missing $cmd"; done
changes=$(git status --porcelain)
[[ -z $changes ]] || die 'Use a clean checkout before installation.'
[[ ${XDG_CONFIG_HOME:-$HOME/.config} == "$HOME/.config" && ${XDG_DATA_HOME:-$HOME/.local/share} == "$HOME/.local/share" && ${XDG_STATE_HOME:-$HOME/.local/state} == "$HOME/.local/state" ]] || die 'This trial uses standard XDG directories.'
[[ ! -e /etc/greetd/config.toml && ! -L /etc/greetd/config.toml ]] ||
    die 'Existing greetd configuration preserved. Use docs/portable-deployment.md.'
[[ ! -e ${XDG_CONFIG_HOME:-$HOME/.config}/umbriel/config.toml ]] ||
    die 'Existing desktop detected. Use docs/portable-deployment.md.'
check_login() {
    local dm
    dm=$(systemctl show display-manager.service -p LoadState --value) || [[ $dm == not-found ]] || die "Cannot inspect display manager."
    [[ $dm == not-found && ! -L /etc/systemd/system/display-manager.service ]] ||
        die 'Existing login manager preserved. Use docs/portable-deployment.md.'
    if systemctl is-active --quiet greetd.service || systemctl is-active --quiet display-manager.service; then die 'greetd is already running.'; fi
}
check_login
console=$(tty)
choose() {
    local prompt=$1 default=$2 answer
    shift 2
    printf '%s\n' "$prompt" >&2
    local i=1 item
    for item in "$@"; do
        if (( i == default )); then item+=" (default)"; fi
        printf '  %s  %s\n' "$i" "$item" >&2
        ((i+=1))
    done
    while true; do
        read -rp "Choice [$default]: " answer || return 1
        answer=${answer:-$default}
        if [[ $answer =~ ^[1-9]$ ]] && ((answer <= $#)); then echo "$answer"; return; fi
        echo 'Choose a listed number.' >&2
    done
}
review_install() {
    local terminal=Kitty keyboard_name=US wallpaper=Static hook='Not offered' recognition='Not offered'
    local startup='Direct launch, text login at boot' sync='Not offered' key
    local -a enabled=() skipped=()
    local -A labels=([settings]='Umbriel Settings' [keys]='Umbriel Keybinds' [cat]=Cat
                     [todo]='To Do' [notes]='Sticky Notes' [send]='LocalSend Plus')
    if [[ $preset == personal ]]; then terminal=Alacritty; recognition=$ocr; fi
    if [[ $layout == se ]]; then keyboard_name=Swedish; fi
    if [[ $orbit == yes ]]; then wallpaper='Orbit, 30 FPS'; hook=$power; fi
    if [[ $mode == greeter ]]; then
        startup='Noctalia Greeter now and at boot'
        sync='Once, authenticated'
        if [[ $greeter_theme == auto ]]; then sync='Automatic, persistent appearance permission'; fi
    fi
    printf '\n===== Review installation =====\n'
    echo 'Fastfetch on terminal open (existing terminal configurations preserved)'
    if [[ $preset == personal && $profile != minimal ]]; then
        echo 'Personal terminal includes Fish, Starship, Eza, Bat and JetBrains Mono Nerd Font'
    fi
    printf '%-20s %s\n' Desktop "${profile^}" Shortcuts "${preset^}" Terminal "$terminal" \
        Keyboard "$keyboard_name" Browser "${browser^}" Wallpaper "$wallpaper" \
        'Power-saver hook' "$hook" OCR "$recognition" Startup "$startup" 'Greeter sync' "$sync" 'Credential store' "$keyring"
    if [[ $profile == minimal ]]; then
        echo 'Community plugins and Orbit were not offered on Minimal.'
    else
        for key in settings keys cat todo notes send; do
            if [[ ,$widgets, == *,"$key",* ]]; then
                enabled+=("${labels[$key]}")
            else
                skipped+=("${labels[$key]}")
            fi
        done
        printf '\nEnabled plugins\n'
        printf '  %s\n' "${enabled[@]:-None}"
        printf 'Skipped plugins\n'
        printf '  %s\n' "${skipped[@]:-None}"
    fi
    echo 'Continuing runs a full system upgrade and installs the selected packages.'
    local reply
    read -r -p 'Proceed with these settings? [y/N] ' reply || return 1
    [[ ${reply,,} == y || ${reply,,} == yes ]]
}

echo 'Umbra • Fresh Arch VM • Full system upgrade using pacman defaults'
profile=$(choose 'Desktop' 2 'Minimal — base shell' 'Recommended — themed desktop and Orbit' 'Personal — themed desktop, Personal shortcuts and Alacritty preselected')
profiles=(unused minimal recommended personal)
profile=${profiles[profile]}
keydefault=1
if [[ $profile == personal ]]; then keydefault=2; fi
k=$(choose 'Shortcuts and terminal' "$keydefault" 'Standard • Kitty' 'Personal • Alacritty')
preset=standard
if [[ $k == 2 ]]; then preset=personal; fi
layout=us
keyboard=$(choose 'Desktop keyboard layout' 1 'US' 'Swedish')
if [[ $keyboard == 2 ]]; then layout=se; fi
browserdefault=1
if command -v helium >/dev/null && [[ -f /usr/share/applications/helium.desktop ]]; then
    if [[ $profile == personal ]]; then browserdefault=4; fi
    b=$(choose 'Browser for both browser shortcuts' "$browserdefault" Firefox Chromium 'None • omit shortcuts' 'Helium (installed)')
else
    if [[ $profile == personal ]]; then echo 'Helium unavailable. Defaulting to Firefox.'; fi
    b=$(choose 'Browser for both browser shortcuts' 1 Firefox Chromium 'None • omit shortcuts')
fi
browsers=(unused firefox chromium none helium)
browser=${browsers[b]}
orbit=no
power=no
ocr=no
if [[ $profile != minimal ]]; then
    w=$(choose 'Wallpaper • Orbit requires a single display' 1 'Animated 30 FPS with power-saver hook' 'Animated 30 FPS without power hook' 'Static Noctalia')
    if [[ $w != 3 ]]; then orbit=yes; fi
    if [[ $w == 1 ]]; then power=yes; fi
fi
if [[ $preset == personal ]]; then
    use_ocr=$(choose 'Swedish and English screen OCR' 1 Install Skip)
    if [[ $use_ocr == 1 ]]; then ocr=yes; fi
fi
choices="$profile:$layout:$browser:$orbit:$ocr"
mode=greeter
if [[ $console =~ ^/dev/tty[0-9]+$ && -z ${SSH_CONNECTION:-} ]]; then
    default=1
    if [[ $console == /dev/tty1 ]]; then default=2; fi
    startup=$(choose 'Startup' "$default" 'Noctalia Greeter now and at boot (run from tty2 or SSH)' 'Start the desktop now, keep text login at boot')
    if [[ $startup == 2 ]]; then mode=direct; fi
else
    echo 'SSH detected. Checking whether the VM console is available for graphical login.'
fi
free_console() {
    local sessions id seat busy action
    while true; do
        busy=no
        sessions=$(loginctl list-sessions --no-legend --no-pager)
        while read -r id _; do
            [[ -n $id ]] || continue
            seat=$(loginctl show-session "$id" -p TTY --value)
            if [[ $seat == tty1 || $seat == /dev/tty1 ]]; then busy=yes; fi
        done <<< "$sessions"
        [[ $busy == yes ]] || return 0
        echo 'A user is logged in on tty1. Save work and log out there. Leave the login prompt open.'
        read -rp 'Press Enter here to check again or q to cancel: ' action
        [[ $action != [qQ] ]] || die 'Cancelled by user.'
    done
}
greeter_theme=no
if [[ $mode == greeter ]]; then
    [[ ! -e $request && ! -L $request ]] || die "Existing greeter setup preserved at $request"
    if [[ $orbit == no ]]; then
        path="$HOME/.local/libexec/umbra/greeter.py"
        [[ ! -e $path && ! -L $path ]] || die "Existing greeter helper preserved at $path"
    fi
fi
mapfile -t packages < docs/arch-packages.txt
packages+=(fastfetch)
if [[ $preset == personal ]]; then
    packages+=(alacritty)
    if [[ $profile != minimal ]]; then
        packages+=(fish starship eza bat less ttf-jetbrains-mono-nerd)
    fi
fi
if [[ $mode == greeter ]]; then
    [[ $console != /dev/tty1 ]] || die 'Use SSH or tty2 for the greeter, or choose 2 here.'
    free_console
    target=$(systemctl get-default)
    [[ $target == graphical.target || $target == multi-user.target ]] ||
        die 'Custom boot target preserved. See docs/fresh-install.md.'
    packages+=(greetd noctalia-greeter procps-ng)
    echo 'Umbra applies the greeter theme after your first desktop sign-in.'
    echo 'The wallpaper, palette and display layout will be visible on the system login screen.'
    echo "Option 1 persistently authorizes $greeter_user to sync appearance without further prompts from an active local session. Login still requires authentication. The wallpaper is visible before sign-in."
    echo 'Login still requires authentication. Option 2 requests one authenticated sync and grants no new permission.'
    selection=$(choose 'Greeter appearance' 1 'Match desktop automatically (recommended)' 'Apply Umbra theme once')
    greeter_theme=auto
    if [[ $selection == 2 ]]; then greeter_theme=once; fi
    choose_keyring
fi
widgets=none
if [[ $profile != minimal ]]; then
    source ./community.sh
    choose_widgets
    if [[ ,$widgets, == *,send,* ]]; then
        for path in "$HOME"/{.cargo,.local}/bin/localsend-controller "$HOME"/.local/state/noctalia "$HOME"/.local/share/noctalia; do
            [[ ! -e $path && ! -L $path ]] || die "Existing LocalSend or Noctalia state preserved at $path"
        done
        if command -v localsend-controller >/dev/null; then die 'Existing controller preserved.'; fi
    fi
fi
if ! review_install; then
    echo 'Cancelled before package changes.'
    exit 0
fi
choices="$choices:$greeter_theme:$widgets"
if [[ $browser != none && $browser != helium ]]; then packages+=("$browser"); fi
if [[ $ocr == yes ]]; then packages+=(slurp grim tesseract tesseract-data-eng tesseract-data-swe wl-clipboard); fi
if [[ $power == yes ]]; then packages+=(power-profiles-daemon upower python-gobject); fi
if [[ $orbit == yes || ,$widgets, == *,send,* ]]; then
    stage='user service preflight'
    systemctl --user show-environment >/dev/null ||
        die 'A systemd user session is required for Orbit or LocalSend. Sign in directly or skip these options.'
fi
if [[ $orbit == yes ]]; then
    packages+=(base-devel pkgconf wayland mesa libglvnd libpng quickshell python-pillow)
    for path in "$HOME"/.local/bin/orbit-wallpaper-* "$HOME"/.config/systemd/user/{orbit-wallpaper*,umbra-orbit*} "$HOME"/.config/noctalia/9{7,8}-umbra* "$HOME/.local/libexec/umbra-orbit" "$HOME/.local/state/umbra-orbit" "$HOME/.config/orbit-wallpaper-engine" "$HOME/.local/share/orbit-wallpaper-engine" "$HOME/.cache/orbit-wallpaper-engine"; do
        [[ ! -e $path && ! -L $path ]] || die "Existing Orbit files: $path"
    done
    stage='Orbit upstream verification'
    src=$(mktemp -d)
    GIT_TERMINAL_PROMPT=0 git clone --depth 1 --branch v0.2.0 https://github.com/CleanShirtUK/orbit-wallpaper-engine.git "$src"
    [[ $(git -C "$src" rev-parse HEAD) == dfbf5e24a42b6bf2af586b8286e2648dbb2b7420 ]] || die 'Orbit release mismatch.'
fi
stage='package installation'
sudo pacman -Syu --needed --noconfirm -- "${packages[@]}"
stage='session checks'
if [[ $install_keyring == yes ]]; then systemctl --user daemon-reload; fi
if [[ $power == yes ]]; then
    python -IB -c 'from gi.repository import Gio, GLib'
    powerprofilesctl --help >/dev/null
fi
for cmd in python umbriel start-umbriel noctalia luciole kitty wpctl xdg-settings; do
    command -v "$cmd" >/dev/null || die "Missing $cmd after installation."
done
if [[ $mode == greeter ]]; then
    check_login
    [[ -x /usr/bin/noctalia-greeter-session ]] || die 'Missing Noctalia greeter launcher.'
    id greeter >/dev/null
    grep -Eiq '^Exec=.*umbriel' /usr/share/wayland-sessions/*.desktop ||
        die 'Missing Umbriel login entry.'
fi
stage='desktop deployment'
python -IB desktop.py validate --preset "$preset" --guided "$choices"
if [[ $orbit == yes ]]; then
    stage='Orbit standalone installation'
    bash "$src/install.sh" --check --frontend standalone --no-steam-hooks --no-start
    bash "$src/install.sh" --frontend standalone --no-steam-hooks --no-start
    (
        set -eu
        o="$HOME/.config/orbit-wallpaper-engine"
        u="$HOME/.config/systemd/user"
        d="$u/orbit-wallpaper-engine.service.d"
        lib="$HOME/.local/libexec/umbra-orbit"
        test -x "$HOME/.local/bin/orbit-wallpaper-engine"
        test -x "$HOME/.local/bin/orbit-wallpaper-settings"
        test -x "$HOME/.local/bin/orbit-wallpaper-control"
        cmp "$src/orbit-wallpaper-engine.service" "$u/orbit-wallpaper-engine.service"
        cmp "$src/orbit-wallpaper-engine.conf" "$o/config"
        test ! -L "$o/config"
        test ! -e "$HOME/.local/state/umbra-orbit/static.json"
        test ! -L "$HOME/.local/state/umbra-orbit/static.json"
        for f in "$d" "$lib" "$u"/umbra-orbit* "$o/shaders/wave.frag" "$o/config.before-umbra"; do
            if test -e "$f" || test -L "$f"; then echo "Review $f"; exit 1; fi
        done
        mkdir -p "$d" "$lib"
        cp "$o/config" "$o/config.before-umbra"
        cp "$HOME/.local/share/orbit-wallpaper-engine/wave.frag" "$o/shaders/wave.frag"
        sed -i -e 's/^ORBIT_WALLPAPER_SHADER=.*/ORBIT_WALLPAPER_SHADER=wave.frag/' \
               -e 's/^ORBIT_WALLPAPER_SKIP_INTRO=0$/ORBIT_WALLPAPER_SKIP_INTRO=1/' "$o/config"
        printf '\nORBIT_WALLPAPER_TARGET_FPS=30\n' >> "$o/config"
        ln -sT "$PWD/orbit/portable/95-umbra.conf" "$d/95-umbra.conf"
        ln -sT "$PWD/orbit/portal.py" "$lib/portal.py"
        for f in umbra-orbit-login.service umbra-orbit-sync.service umbra-orbit-sync.path; do
            ln -sT "$PWD/orbit/$f" "$u/$f"
        done
        ln -sT "$PWD/orbit/98-umbra-surfaces.conf" "$d/98-umbra-surfaces.conf"
        systemctl --user daemon-reload
        systemd-analyze --user verify orbit-wallpaper-engine.service umbra-orbit-login.service umbra-orbit-sync.service umbra-orbit-sync.path
    )
fi
stage='desktop deployment'
python -IB desktop.py deploy --preset "$preset" --guided "$choices"
if [[ $browser != none ]]; then
    for kind in text/html x-scheme-handler/http x-scheme-handler/https; do
        xdg-mime default "$browser.desktop" "$kind" || echo "Check browser association for $kind" >&2
    done
fi
if [[ $power == yes ]]; then
    ln -sT "$PWD/orbit/97-umbra-orbit-power.toml" "$HOME/.config/noctalia/97-umbra-orbit-power.toml"
fi
if [[ $orbit == yes ]]; then systemctl --user enable umbra-orbit-login.service; fi
umbriel config validate
if [[ ,$widgets, == *,settings,* ]]; then
    echo 'After login, open Umbriel Settings on the bar and choose Outputs to arrange monitors or change resolution and refresh rate. Use Try before keeping changes.'
fi
if [[ $widgets != none ]]; then
    echo 'First login needs internet access to download community plugins.'
    echo 'Some widgets may appear together after a delay. You can use the desktop meanwhile.'
fi
start_localsend() {
    [[ ,$widgets, == *,send,* ]] || return 0
    if systemd-run --user --collect --property=Type=exec --unit=umbra-localsend-setup --working-directory="$PWD" /usr/bin/python -uIB first_login.py --build; then
        echo 'LocalSend builds once in the background. Stay signed in until it finishes.'
        echo 'Follow progress in a terminal with journalctl --user -b -fu umbra-localsend-setup.service'
    else
        echo 'LocalSend setup was not scheduled. Check the user journal and see docs/fresh-install.md for recovery.' >&2
    fi
}
if [[ $mode == direct ]]; then
    start_localsend
    stage='local startup'
    echo 'Opening Umbriel. Super+Shift+K shows shortcuts. Run start-umbriel after future text logins.'
    exec start-umbriel
fi
stage='greeter configuration'
free_console
check_login
sudo -v
backup=$(sudo mktemp -d /etc/greetd/umbra-backup.XXXXXXXX)
sudo cp -a /etc/greetd/config.toml "$backup/config.toml"
echo "Greeter backup: $backup"
candidate=$(mktemp)
python -IB - "$candidate" <<'PY'
import tomllib,sys,subprocess
from pathlib import Path
src=Path('/etc/greetd/config.toml')
if src.is_symlink(): sys.exit('Refusing linked configuration')
cfg=tomllib.loads(subprocess.check_output(['sudo','cat',str(src)],text=True))
if (set(cfg)!={'terminal','default_session'} or cfg['terminal']!={'vt':1}
    or set(cfg['default_session'])!={'command','user'}
    or cfg['default_session']['user']!='greeter'):
    sys.exit('Unexpected greetd defaults. Original retained.')
text='''[terminal]
vt = 1

[default_session]
command = "/usr/bin/noctalia-greeter-session"
user = "greeter"
'''
tomllib.loads(text)
Path(sys.argv[1]).write_text(text)
PY
if [[ $mode == greeter ]]; then
    if sudo test -d /var/lib/noctalia-greeter; then
        sudo cp -a /var/lib/noctalia-greeter "$backup/"
    fi
    mkdir -p "$HOME/.local/state/umbra-orbit"
    if [[ $orbit == no ]]; then
        mkdir -p "$HOME/.local/libexec/umbra"
        ln -sT "$PWD/orbit/portal.py" "$HOME/.local/libexec/umbra/greeter.py"
    fi
    ( set -C; echo "$greeter_theme" > "$request" )
    request_id=$(stat -c '%d:%i:%z' -- "$request")
fi
if [[ $greeter_theme == auto ]]; then
    stage='constrained greeter appearance authorization'
    enable_appearance_sync || die 'Cannot verify or enable the packaged sync permission.'
fi
if [[ $install_keyring == yes ]]; then
    stage='greetd keyring integration'
    enable_keyring || die 'Cannot safely configure greetd PAM. Review the greeter backup.'
fi
stage='greetd configuration'
sudo install -m 0644 -o root -g root "$candidate" "$backup/config.enabled"
rm -f -- "$candidate"
candidate=
sudo cp -a -- "$backup/config.enabled" "$backup/config.next"
config_matches "$backup/config.toml" || die "Configuration changed. Review $config and $backup"
armed=1
sudo mv -T -- "$backup/config.next" "$config"
stage='graphical login'
if [[ $target == multi-user.target ]]; then
    sudo systemctl set-default graphical.target
    target_changed=1
fi
starting=1
sudo systemctl enable --now greetd.service
for i in {1..15}; do
    if systemctl is-active --quiet greetd.service && pgrep -u greeter -f 'noctalia-greeter' >/dev/null; then
        sleep 3
        if systemctl is-active --quiet greetd.service && pgrep -u greeter -f 'noctalia-greeter' >/dev/null; then
            armed=0
            start_localsend
            echo 'Greeter process running. Open the machine console and sign in to Umbriel.'
            echo 'Super+Enter opens a terminal. Super+Shift+K shows shortcuts.'
            exit 0
        fi
    fi
    sleep 1
done
sudo journalctl -b -u greetd.service -n 25 --no-pager || true
die 'Could not confirm Noctalia Greeter startup.'
