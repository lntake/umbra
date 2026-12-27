# The caller supplies choose() and an interactive terminal.
choose_widgets() {
    widgets=none
    local item key description consent
    echo 'Optional Noctalia community plugins. Skipping keeps a fully native bar.'
    echo 'These run third-party code as your user. Noctalia fetches current versions and manages updates.'
    consent=$(choose 'Umbriel Settings (strongly recommended) • GUI for monitor layout and refresh rates. Can edit compositor and app defaults. Installs python-tomlkit and libnotify.' 1 Enable Skip)
    if [[ $consent == 1 ]]; then
        widgets=settings
        packages+=(python-tomlkit libnotify)
    fi
    consent=$(choose 'Umbriel Keybinds (strongly recommended) • Search shortcuts, including custom bindings. Reads included files and caches shortcuts locally.' 1 Enable Skip)
    if [[ $consent == 1 ]]; then
        if [[ $widgets == none ]]; then widgets=keys; else widgets+=,keys; fi
    fi
    for item in \
        'cat|Cat • animated CPU indicator using a bundled font' \
        'todo|To Do • local task list and reminders, reads and writes a JSON file' \
        'notes|Sticky Notes • local notes, background service and clickable web links' \
        'ssh|SSH Launcher • /ssh reads trusted SSH aliases and launches connections, installs the OpenSSH client package' \
        'send|LocalSend Plus • installs Rust build tools and builds a network file transfer helper after login. Starts hidden, approval required'
    do
        key=${item%%|*}
        description=${item#*|}
        consent=$(choose "$description" 1 Skip Enable)
        if [[ $consent == 2 ]]; then
            case "$key" in
                send)
                    packages+=(rust zenity wl-clipboard)
                    if [[ ${orbit:-no} != yes ]]; then packages+=(gcc make pkgconf); fi
                    ;;
                ssh) packages+=(openssh) ;;
            esac
            if [[ $widgets == none ]]; then widgets=$key; else widgets+=",$key"; fi
        fi
    done
    echo "Community selection: $widgets"
}
