# Fresh greetd only. Keep both PAM snapshots in the root-owned greeter backup.
keyring='Not offered'
install_keyring=no
pam_pending=0
pam_file=/etc/pam.d/greetd

keyring_available() {
    local installed providers
    installed=$(pacman -Qq) || return 1
    if grep -Eq '^(gnome-keyring|kwallet|kwallet-pam|kwallet5|oo7|keepassxc|pass-secret-service|gopass-secret-service)$' <<<"$installed"; then return 1; fi
    providers=$(busctl --user --no-pager list) || return 1
    if grep -Eq '^org\.freedesktop\.secrets([[:space:]]|$)' <<<"$providers"; then return 1; fi
    [[ ! -e $HOME/.local/share/keyrings && ! -L $HOME/.local/share/keyrings &&
       ! -e $HOME/.local/share/kwalletd && ! -L $HOME/.local/share/kwalletd &&
       ! -e $pam_file && ! -L $pam_file ]] || return 1
    clean_login_stack
}

clean_login_stack() {
    local rc=0
    grep -Eq '^[[:space:]]*[^#[:space:]].*pam_(gnome_keyring|kwallet|oo7)' /etc/pam.d/{system-local-login,system-login,system-auth} || rc=$?
    [[ $rc == 1 ]]
}

choose_keyring() {
    if ! keyring_available; then
        keyring='Preserve existing setup'
        echo 'Credential provider, PAM or session state already configured or unavailable. Skipping keyring setup.'
        return
    fi
    echo 'GNOME Keyring stores application secrets. Password login through greetd unlocks the matching Login keyring for each user.'
    local choice
    choice=$(choose 'GNOME Keyring and automatic unlock' 1 'Enable (recommended)' Skip)
    keyring=Skipped
    if [[ $choice == 1 ]]; then
        install_keyring=yes
        keyring='GNOME Keyring, automatic unlock'
        packages+=(gnome-keyring libsecret)
    fi
}

enable_keyring() {
    local rules
    [[ -f /usr/lib/security/pam_gnome_keyring.so && -f $pam_file && ! -L $pam_file &&
       $(stat -c '%u:%h' "$pam_file") == 0:1 && ! -w $pam_file &&
       $(pacman -Qqo "$pam_file") == greetd ]] || return 1
    clean_login_stack || return 1
    rules=$(awk '/^[[:space:]]*#/ || !NF {next} {$1=$1; print}' "$pam_file") || return 1
    [[ $rules == 'auth required pam_securetty.so
auth requisite pam_nologin.so
auth include system-local-login
account include system-local-login
session include system-local-login' ]] || return 1

    sudo cp -a -- "$pam_file" "$backup/pam.original" || return 1
    sudo cp -a -- "$backup/pam.original" "$backup/pam.enabled" || return 1
    sudo sed -i '
        /^[[:space:]]*auth[[:space:]]/ {
            /system-local-login[[:space:]]*$/a auth       optional     pam_gnome_keyring.so
        }
        /^[[:space:]]*session[[:space:]]/ {
            /system-local-login[[:space:]]*$/a session    optional     pam_gnome_keyring.so auto_start
        }
    ' "$backup/pam.enabled" || return 1
    [[ $(sudo grep -c 'pam_gnome_keyring.so' "$backup/pam.enabled") == 2 ]] || return 1
    sudo cp -a -- "$backup/pam.enabled" "$backup/pam.new" || return 1
    sudo cmp -s -- "$backup/pam.original" "$pam_file" || return 1
    pam_pending=1
    sudo mv -T -- "$backup/pam.new" "$pam_file" || return 1
    sudo cmp -s -- "$backup/pam.enabled" "$pam_file"
}

undo_keyring() {
    (( pam_pending )) || return 0
    [[ -f $pam_file && ! -L $pam_file ]] || return 1
    sudo cmp -s -- "$backup/pam.enabled" "$pam_file" &&
        sudo cp -a -- "$backup/pam.original" "$backup/pam.restore" &&
        sudo mv -T -- "$backup/pam.restore" "$pam_file"
}
