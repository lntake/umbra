set -l src (dirname (status filename))/functions
set -l dest ~/.config/fish/functions
if set -q XDG_CONFIG_HOME; and test -n "$XDG_CONFIG_HOME"
    set dest "$XDG_CONFIG_HOME/fish/functions"
end
for n in fav appids
    fish -n "$src/$n.fish"; or exit 1
end
mkdir -p "$dest" ~/.local/state/umbra-backups; or exit 1
set -l backup (mktemp -d ~/.local/state/umbra-backups/fish.XXXXXXXX); or exit 1
echo "Backup directory $backup"
for n in fav appids
    set -l target "$dest/$n.fish"
    if test -f "$target"; and cmp -s "$target" "$src/$n.fish"
        continue
    end
    if test -e "$target"; or test -L "$target"
        cp -a "$target" "$backup/"; or exit 1
    end
    install -m 644 "$src/$n.fish" "$dest/.$n.fish.umbra"; or exit 1
    mv -T "$dest/.$n.fish.umbra" "$target"; or exit 1
end
