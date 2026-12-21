# Sourced by the guided installer as the desktop user. Only packaged commands run as root.
greeter_added=0
greeter_user=$(id -un)
greeter_cli=/usr/bin/noctalia-greeter
enable_appearance_sync() {
    local policy=/usr/share/polkit-1/actions/org.noctalia.greeter.apply-appearance.policy
    local helper=/usr/bin/noctalia-greeter-apply-appearance f status
    [[ $greeter_user != root && $greeter_user != -* ]] || return 1
    for f in "$greeter_cli" "$helper" "$policy"; do
        [[ -f $f && ! -L $f && ! -w $f && $(stat -c %u "$f") == 0 &&
           $(pacman -Qqo "$f") == noctalia-greeter ]] || return 1
    done
    python -IB - "$policy" "$helper" <<'PY' || return 1
import sys,xml.etree.ElementTree as ET
policy, helper=sys.argv[1:]
actions=[a for a in ET.parse(policy).iter('action') if a.get('id')=='org.noctalia.greeter.sync-appearance']
if len(actions)!=1: sys.exit('Dedicated appearance sync action unavailable')
for suffix,value in [('path',helper),('argv1','--sync')]:
    key='org.freedesktop.policykit.exec.'+suffix
    if [n.text for n in actions[0].findall('annotate') if n.get('key')==key]!=[value]:
        sys.exit('Unexpected policy restriction: '+key)
PY
    status=$(sudo "$greeter_cli" passwordless-sync status "$greeter_user" 2>&1) || true
    case "$status" in
        "$greeter_user: not enabled by the noctalia-greeter managed rule"*)
            greeter_added=1
            sudo "$greeter_cli" passwordless-sync enable "$greeter_user" || return 1 ;;
        "$greeter_user: enabled by the noctalia-greeter managed rule"*)
            echo 'Preserving existing Noctalia appearance authorization.' ;;
        *) printf 'Cannot establish prior authorization. %s\n' "$status" >&2; return 1 ;;
    esac
}
undo_appearance_sync() {
    if (( greeter_added )); then
        sudo "$greeter_cli" passwordless-sync disable "$greeter_user" ||
            echo 'Check Noctalia passwordless-sync status. Cleanup failed.' >&2
    fi
}
