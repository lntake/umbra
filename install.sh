#!/usr/bin/env bash
# Arch Linux guided setup and additional-session trial.
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
# Keep the guided fresh path behind desktop detection, including from SSH.
source ./desktop-route.sh
case ${1-install} in
    --doctor) shift; exec python3 -ISB ./doctor.py "$@" ;;
    --status|--uninstall|--verify|--orbit)
        exec python -IB ./session.py "$@" ;;
    install|--plan)
        if (( $# > 1 )); then echo 'Use bash install.sh or bash install.sh --plan alone.' >&2; exit 2; fi ;;
    *) echo 'Usage: bash install.sh [--doctor [ID]|--plan|--status ID|--uninstall ID|--verify [ID]|--orbit ID ACTION]' >&2; exit 2 ;;
esac
route=$(desktop_route) || { echo 'Desktop detection inconclusive. No changes.' >&2; exit 1; }
echo "Umbra installation route: $route"
# QXL may refuse EGL or flicker even with software rendering allowed.
for card in /sys/class/drm/card[0-9]*; do
    [[ ${card##*/} =~ ^card[0-9]+$ && -r $card/device/uevent ]] || continue
    if grep -qx 'DRIVER=qxl' "$card/device/uevent"; then
        echo 'QXL detected. Umbriel may fail to start or flicker. Prefer VirtIO-GPU in Proxmox.' >&2
        echo 'Software rendering can make animation CPU-intensive. Consider static wallpaper.' >&2
        break
    fi
done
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
    echo 'Additional session. Missing dependencies are offered separately. Your login manager stays in place.'
    if [[ ! -x /usr/bin/python ]]; then
        if [[ ${1:-install} == --plan ]]; then
            bash ./session-deps.sh plan bootstrap
            bash ./session-deps.sh plan standard
            echo 'Python is required to calculate the session ID.'
            exit 0
        fi
        (( EUID != 0 )) || { echo 'Run as your regular desktop user.'; exit 1; }
        bash ./session-deps.sh install bootstrap
        [[ -x /usr/bin/python ]] || exit 1
    fi
    exec /usr/bin/python -IB ./session.py "$@"
fi
[[ $route == fresh ]] || exit 1
stage=preflight
target_changed=0
src=
cleanup_source() {
    if [[ -n $src ]]; then
        rm -rf -- "$src" || echo "Check temporary Orbit source at $src" >&2
        src=
    fi
}
backup=
candidate=
armed=0
enabling=0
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
    cleanup_source
    if [[ -n $candidate ]]; then rm -f -- "$candidate"; fi
    printf 'Stopped during %s. No reboot requested.\n' "$stage" >&2
    if [[ -n $request_id && -f $request && ! -L $request ]] &&
       [[ $(stat -c '%d:%i:%z' -- "$request") == "$request_id" ]] &&
       cmp -s -- "$request" - <<< "$request_value"; then
        rm -- "$request" || echo "Check pending request at $request" >&2
    fi
    undo_appearance_sync
    undo_keyring || echo "Check greetd PAM manually against $backup/pam.original" >&2
    if (( armed )); then
        printf 'Undoing graphical login. Original config in %s\n' "$backup" >&2
        if (( enabling )); then sudo systemctl disable greetd.service; fi
        if config_matches "$backup/config.enabled"; then
            sudo cp -a -- "$backup/config.toml" "$backup/config.restore" &&
                sudo mv -T -- "$backup/config.restore" "$config" ||
                echo "Could not restore $config. Review $backup" >&2
        elif ! config_matches "$backup/config.toml"; then
            echo "Preserving unexpected $config. Compare with $backup/config.toml" >&2
        fi
        if (( target_changed )); then sudo systemctl set-default multi-user.target; fi
    fi
}
trap finish EXIT
trap 'exit 130' INT TERM HUP
[[ $EUID != 0 && -f /etc/arch-release && -f desktop.py ]] ||
    die 'Run from a fresh Arch checkout as your regular user.'
[[ -z ${DISPLAY:-}${WAYLAND_DISPLAY:-} ]] || die 'Leave the desktop before installing.'
[[ -t 0 ]] || die 'Run interactively from a text console or SSH.'
for cmd in sudo pacman systemctl loginctl git flock; do command -v "$cmd" >/dev/null || die "Missing $cmd"; done
# Share the per-user lock used by session.py and session_update.py.
runtime=/run/user/$UID
[[ -d $runtime && ! -L $runtime && -O $runtime ]] || die 'A user login session is required.'
exec {installer_fd}<"$runtime"
flock -n "$installer_fd" || die 'Another Umbra operation is running.'
[[ $(desktop_route) == fresh ]] || die 'Desktop state changed. Run --plan again.'
changes=$(git status --porcelain)
[[ -z $changes ]] || die 'Use a clean checkout before installation.'
[[ ${XDG_CONFIG_HOME:-$HOME/.config} == "$HOME/.config" && ${XDG_DATA_HOME:-$HOME/.local/share} == "$HOME/.local/share" && ${XDG_STATE_HOME:-$HOME/.local/state} == "$HOME/.local/state" ]] || die 'This trial uses standard XDG directories.'
[[ ! -e /etc/greetd/config.toml && ! -L /etc/greetd/config.toml ]] ||
    die 'Existing greetd configuration preserved. Use docs/portable-deployment.md.'
[[ ! -e "$HOME/.config/umbriel/config.toml" && ! -L "$HOME/.config/umbriel/config.toml" ]] ||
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
    local startup='Noctalia Greeter now and at boot' sync='Once, authenticated' key
    local -a enabled=() skipped=()
    local -A labels=([settings]='Umbriel Settings' [keys]='Umbriel Keybinds' [cat]=Cat
                     [todo]='To Do' [notes]='Sticky Notes' [send]='LocalSend Plus')
    if [[ $preset == personal ]]; then terminal=Alacritty; recognition=$ocr; fi
    if [[ $layout == se ]]; then keyboard_name=Swedish; fi
    if [[ $orbit == yes ]]; then wallpaper='Orbit, 30 FPS'; hook=$power; fi
    if [[ $greeter_theme == auto ]]; then sync='Automatic, persistent appearance permission'; fi
    local browser_label=${browser^}
    if [[ $browser == helium ]]; then browser_label=$helium_label; fi
    printf '\n===== Review installation =====\n'
    echo 'Fastfetch on terminal open (existing terminal configurations preserved)'
    if [[ $preset == personal && $profile != minimal ]]; then
        echo 'Personal terminal includes Fish, Starship, Eza, Bat and JetBrains Mono Nerd Font'
    fi
    printf '%-20s %s\n' Desktop "${profile^}" Shortcuts "${preset^}" Terminal "$terminal" \
        Keyboard "$keyboard_name" Browser "$browser_label" Wallpaper "$wallpaper" \
        'Power-saver hook' "$hook" OCR "$recognition" Startup "$startup" 'Greeter sync' "$sync" 'Credential store' "$keyring"
    if [[ $browser == helium ]]; then
        printf '%-20s %s\n' 'Helium colour sync' "$helium_sync"
    fi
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
    if [[ $widgets != none ]]; then
        echo 'After first login, stay online and allow 3–5 minutes for community plugins to install.'
        echo 'You can use the desktop meanwhile.'
        if [[ ,$widgets, == *,send,* ]]; then echo "LocalSend Plus may take longer to build."; fi
    fi
    echo 'Starting greetd at completion can end your tty1 session. Save work before continuing.'
    echo 'If tty1 is in use by another session, graphical login starts at the next boot.'
    echo 'Continuing runs a full system upgrade and installs the selected packages.'
    local reply
    read -r -p 'Proceed with these settings? [y/N] ' reply || return 1
    [[ ${reply,,} == y || ${reply,,} == yes ]]
}

echo 'Umbra • Fresh Arch • Full system upgrade using pacman defaults'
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
helium_entry() {
    local id
    for id in helium helium-browser; do
        if [[ -f /usr/share/applications/$id.desktop ]]; then
            echo "$id"
            return 0
        fi
    done
    return 1
}
helium_package=
helium_label=
if helium_entry >/dev/null; then
    helium_label='Helium (installed)'
elif pacman -Si cachyos/helium-browser-bin >/dev/null 2>&1; then
    helium_package=cachyos/helium-browser-bin
    helium_label="Helium ($helium_package)"
fi
browserdefault=1
options=(Firefox Chromium 'None • omit shortcuts')
if [[ -n $helium_label ]]; then
    options+=("$helium_label")
    if [[ $profile == personal ]]; then browserdefault=4; fi
elif [[ $profile == personal ]]; then
    echo 'Helium unavailable. Defaulting to Firefox.'
fi
b=$(choose 'Browser for both browser shortcuts' "$browserdefault" "${options[@]}")
browsers=(unused firefox chromium none helium)
browser=${browsers[b]}
browser_package=
case $browser in
    helium) browser_package=$helium_package ;;
    none) ;;
    *) browser_package=$browser ;;
esac
helium_sync=Skip
if [[ $browser == helium ]]; then
    echo 'Applies to compatible Chromium browsers system-wide.'
    echo 'Grants this account restricted passwordless sudo access to update the browser colour.'
    selection=$(choose 'Synchronize Helium colours with Noctalia?' 1 Enable Skip)
    if [[ $selection == 1 ]]; then helium_sync=Enable; fi
fi
orbit=no
power=no
ocr=no
if [[ $profile != minimal ]]; then
    w=$(choose 'Wallpaper • Orbit spans adjacent displays' 1 'Animated 30 FPS with power-saver hook' 'Animated 30 FPS without power hook' 'Static Noctalia')
    if [[ $w != 3 ]]; then orbit=yes; fi
    if [[ $w == 1 ]]; then power=yes; fi
fi
if [[ $preset == personal ]]; then
    use_ocr=$(choose 'Swedish and English screen OCR' 1 Install Skip)
    if [[ $use_ocr == 1 ]]; then ocr=yes; fi
fi
console_available() {
    local sessions id seat
    [[ $console != /dev/tty1 ]] || return 0
    sessions=$(loginctl list-sessions --no-legend --no-pager) || return 1
    while read -r id _; do
        [[ -n $id ]] || continue
        seat=$(loginctl show-session "$id" -p TTY --value) || return 1
        [[ $seat != tty1 && $seat != /dev/tty1 ]] || return 1
    done <<< "$sessions"
}
[[ ! -e $request && ! -L $request ]] || die "Existing greeter setup preserved at $request"
if [[ $orbit == no ]]; then
    path="$HOME/.local/libexec/umbra/greeter.py"
    [[ ! -e $path && ! -L $path ]] || die "Existing greeter helper preserved at $path"
fi
mapfile -t packages < docs/arch-packages.txt
# The manual package list also supports Umbriel's stock Kitty shortcut.
terminal=kitty
packages+=(fastfetch)
if [[ $preset == personal ]]; then
    terminal=alacritty
    for i in "${!packages[@]}"; do
        if [[ ${packages[i]} == kitty ]]; then packages[i]=$terminal; fi
    done
    if [[ $profile != minimal ]]; then
        packages+=(fish starship eza bat less ttf-jetbrains-mono-nerd)
    fi
fi
target=$(systemctl get-default)
[[ $target == graphical.target || $target == multi-user.target ]] ||
    die 'Custom boot target preserved. See docs/fresh-install.md.'
packages+=(greetd noctalia-greeter)
echo 'Umbra applies the greeter theme after your first desktop sign-in.'
echo 'The wallpaper, palette and display layout will be visible on the system login screen.'
echo "Option 1 persistently authorizes $greeter_user to sync appearance without further prompts from an active local session. Login still requires authentication. The wallpaper is visible before sign-in."
echo 'Login still requires authentication. Option 2 requests one authenticated sync and grants no new permission.'
selection=$(choose 'Greeter appearance' 1 'Match desktop automatically (recommended)' 'Apply Umbra theme once')
greeter_theme=auto
if [[ $selection == 2 ]]; then greeter_theme=once; fi
choose_keyring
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
if [[ -n $browser_package ]]; then packages+=("$browser_package"); fi
if [[ $ocr == yes ]]; then packages+=(slurp grim tesseract tesseract-data-eng tesseract-data-swe wl-clipboard); fi
if [[ $power == yes ]]; then packages+=(power-profiles-daemon python-gobject); fi
if [[ $orbit == yes || ,$widgets, == *,send,* ]]; then
    stage='user service preflight'
    systemctl --user show-environment >/dev/null ||
        die 'A systemd user session is required for Orbit or LocalSend. Sign in directly or skip these options.'
fi
if [[ $orbit == yes ]]; then
    packages+=(gcc make pkgconf wayland mesa libglvnd libpng quickshell python-pillow)
    for path in "$HOME"/.local/bin/orbit-wallpaper-* "$HOME"/.config/systemd/user/{orbit-wallpaper*,umbra-orbit*} "$HOME"/.config/noctalia/9{7,8}-umbra* "$HOME/.local/libexec/umbra-orbit" "$HOME/.local/state/umbra-orbit" "$HOME/.config/orbit-wallpaper-engine" "$HOME/.local/share/orbit-wallpaper-engine" "$HOME/.cache/orbit-wallpaper-engine"; do
        [[ ! -e $path && ! -L $path ]] || die "Existing Orbit files: $path"
    done
    stage='Orbit upstream verification'
    src=$(mktemp -d -t umbra-orbit.XXXXXXXX)
    GIT_TERMINAL_PROMPT=0 git clone --depth 1 --branch v0.2.0 https://github.com/CleanShirtUK/orbit-wallpaper-engine.git "$src"
    [[ $(git -C "$src" rev-parse HEAD) == dfbf5e24a42b6bf2af586b8286e2648dbb2b7420 ]] || die 'Orbit release mismatch.'
fi
# gio launches the selected Helium desktop entry.
if [[ $browser == helium ]]; then packages+=(glib2); fi
stage='package installation'
sudo pacman -Syu --needed --noconfirm -- "${packages[@]}"
stage='session checks'
if [[ $browser == helium ]]; then
    browser=$(helium_entry) || die 'Missing Helium desktop entry after package installation.'
    command -v gio >/dev/null || die 'Missing gio for Helium shortcuts.'
fi
choices="$profile:$layout:$browser:$orbit:$ocr:$greeter_theme:$widgets"
if [[ $install_keyring == yes ]]; then systemctl --user daemon-reload; fi
if [[ $power == yes ]]; then
    powerprofilesctl --help >/dev/null
fi
for cmd in python umbriel start-umbriel noctalia luciole "$terminal" wpctl xdg-settings; do
    command -v "$cmd" >/dev/null || die "Missing $cmd after installation."
done
check_login
[[ -x /usr/bin/noctalia-greeter-session ]] || die 'Missing Noctalia greeter launcher.'
id greeter >/dev/null
grep -Eiq '^Exec=.*umbriel' /usr/share/wayland-sessions/*.desktop ||
    die 'Missing Umbriel login entry.'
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
        if python -IB orbit/fresh_rows.py build "$src"; then
            ln -sT "$PWD/orbit/fresh_rows.py" "$lib/fresh_rows.py"
            ln -sT "$PWD/orbit/portable/96-umbra-rows.conf" "$d/96-umbra-rows.conf"
        else
            echo 'Multi-display correction unavailable. Keeping the stock Orbit renderer.' >&2
        fi
        for f in umbra-orbit-login.service umbra-orbit-sync.service umbra-orbit-sync.path; do
            ln -sT "$PWD/orbit/$f" "$u/$f"
        done
        ln -sT "$PWD/orbit/98-umbra-surfaces.conf" "$d/98-umbra-surfaces.conf"
        systemctl --user daemon-reload
        systemd-analyze --user verify orbit-wallpaper-engine.service umbra-orbit-login.service umbra-orbit-sync.service umbra-orbit-sync.path
    )
    cleanup_source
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
stage='greeter configuration'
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
if sudo test -d /var/lib/noctalia-greeter; then
    sudo cp -a /var/lib/noctalia-greeter "$backup/"
fi
mkdir -p "$HOME/.local/state/umbra-orbit"
if [[ $orbit == no ]]; then
    mkdir -p "$HOME/.local/libexec/umbra"
    ln -sT "$PWD/orbit/portal.py" "$HOME/.local/libexec/umbra/greeter.py"
fi
request_value=$greeter_theme
if [[ ,$widgets, == *,send,* ]]; then request_value+=:send; fi
( set -C; echo "$request_value" > "$request" )
request_id=$(stat -c '%d:%i:%z' -- "$request")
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
enabling=1
sudo systemctl enable greetd.service
systemctl is-enabled --quiet greetd.service || die 'Could not verify greeter enablement.'
[[ $(systemctl get-default) == graphical.target ]] || die 'Could not verify graphical boot.'
config_matches "$backup/config.enabled" || die "Configuration changed. Review $config and $backup"

# Starting greetd can disconnect this terminal. Finish all writes and
# disarm rollback before handing VT1 to the packaged service.
armed=0
trap - EXIT INT TERM HUP
if [[ $helium_sync == Enable ]]; then
    if ! python -IS integrations/helium/umbra-helium.py prepare; then
        echo 'Optional browser colour setup failed. See docs/helium.md. Continuing to graphical login.' >&2
    fi
fi
if ! console_available; then
    echo 'Installation complete. Cannot confirm tty1 is available. Preserving the session and enabling graphical login for next boot.'
    exit 0
fi
echo 'Installation complete. Starting Noctalia Greeter. Sign in to Umbriel.'
sudo systemctl start greetd.service
