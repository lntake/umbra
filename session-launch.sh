#!/usr/bin/bash
# Umbra additional isolated session v1
set -eu
[[ $UID == @UID@ && $HOME == @HOME@ && $XDG_RUNTIME_DIR == /run/user/$UID ]] || exit 1
cfg=@HOME@/.local/share/umbra-session/config/umbriel/config.toml
rt=$XDG_RUNTIME_DIR
lock=$rt/umbra-session.lock
drop=$rt/systemd/user/umbriel.service.d/98-umbra-session.conf
ctl() { /usr/bin/systemctl --user "$@"; }
# Check the packaged launcher at installation and at login.
launcher=/usr/bin/start-umbriel
if [[ ! -x $launcher || ! -f $launcher || -L $launcher ]] ||
   [[ $(/usr/bin/stat -c %u "$launcher") != 0 || -w $launcher ]] ||
   ! /usr/bin/pacman -Qqo "$launcher" >/dev/null ||
   ! /usr/bin/sh -n "$launcher" ||
   ! /usr/bin/grep -Eq '^[[:space:]]*systemctl --user --wait start umbriel[.]service([[:space:]]|$)' "$launcher" ||
   ! /usr/bin/grep -Eq '^[[:space:]]*systemctl --user start .*umbriel-shutdown[.]target' "$launcher"; then
    echo 'Umbra needs the packaged systemd start-umbriel launcher.' >&2
    exit 1
fi
if [[ ${1:-} == --check-launcher ]]; then exit 0; fi
exec 9>>"$lock"
/usr/bin/flock -n 9 || exit 1
[[ $(ctl show umbriel.service -p ActiveState --value) =~ ^(inactive|failed)$ ]] || exit 1
[[ ! -e $drop && ! -L $drop ]] || exit 1
[[ $(ctl show umbriel.service -p DropInPaths --value) == '' ]] || exit 1
/usr/bin/python -IS "$HOME/.local/share/umbra-session/session_graph.py" >/dev/null
for unit in umbra-orbit.service umbra-orbit-login.service umbra-orbit-sync.path orbit-wallpaper-engine.service; do
    if ctl is-active --quiet "$unit"; then exit 1; fi
done
if validation=$(/usr/bin/umbriel config validate -c "$cfg" 2>&1); then
    if [[ -n $validation && $validation != "config: ok ($cfg)" ]]; then
        printf '%s\n' "$validation" >&2
    fi
else
    printf '%s\n' "$validation" >&2
    exit 1
fi
oldmask=$(umask)
umask 077
mkdir -p "$(dirname "$drop")"
tmp=$(mktemp "$rt/umbra-unit.XXXXXXXX")
cleanup() {
    if [[ "$tmp" -ef "$drop" && ! -L $drop ]]; then
        rm -- "$drop"
        ctl daemon-reload
    fi
    rm -f -- "$tmp"
}
trap cleanup EXIT
trap 'exit 1' HUP TERM INT
cat > "$tmp" <<UNIT
[Service]
ExecStart=
ExecStart=/usr/bin/bash -c 'if /usr/bin/flock -n $lock /usr/bin/true; then exec /usr/bin/umbriel; else exec /usr/bin/umbriel -c $cfg; fi'
UNIT
ln -T "$tmp" "$drop"
ctl daemon-reload
[[ $(ctl show umbriel.service -p ExecStart --value) == *"$cfg"* ]] || exit 1
umask "$oldmask"
/usr/bin/start-umbriel 9>&- &
child=$!
trap 'kill -TERM "$child" 2>/dev/null || true; wait "$child" || true; exit 1' HUP TERM INT
wait "$child"
