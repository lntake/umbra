for pkg in (cat (dirname (status filename))/packages.txt) pipewire wireplumber pipewire-pulse mesa vulkan-icd-loader
    pacman -Q $pkg 2>/dev/null; or echo "CHECK $pkg"
end
ls /usr/share/wayland-sessions/
locale charmap
systemctl --user is-active pipewire wireplumber pipewire-pulse
vulkaninfo --summary 2>/dev/null | grep -E 'deviceName|driverName'
if contains -- --radeon-gaming $argv
    for pkg in lib32-mesa vulkan-radeon lib32-vulkan-radeon lib32-vulkan-icd-loader
        pacman -Q $pkg 2>/dev/null; or echo "CHECK $pkg"
    end
end
