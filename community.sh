# The caller supplies choose() and an interactive terminal.
choose_widgets() {
    widgets=none
    local item key description consent
    echo 'Optional Noctalia community plugins. Skipping keeps a fully native bar.'
    echo 'Third-party plugins run as your user and can access files, run commands and use the network.'
    echo 'Noctalia fetches current versions, which may differ from reviewed versions.'
    echo 'Umbra offers no plugin support or warranty. Enable only plugins you trust at your own risk.'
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
        'send|LocalSend Plus • builds a network file transfer helper after login. Allow several minutes of CPU and memory use for the first Rust build. Starts hidden with manual approval. A LAN listener may still be reachable. Review firewall rules and avoid untrusted networks'
    do
        key=${item%%|*}
        description=${item#*|}
        consent=$(choose "$description" 2 Enable Skip)
        if [[ $consent == 1 ]]; then
            case "$key" in
                send)
                    packages+=(rust zenity wl-clipboard)
                    if [[ ${orbit:-no} != yes ]]; then packages+=(gcc make pkgconf); fi
                    ;;
            esac
            if [[ $widgets == none ]]; then widgets=$key; else widgets+=",$key"; fi
        fi
    done
    echo "Community selection: $widgets"
}
