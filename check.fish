for pkg in (cat packages.txt) plasma-workspace pipewire wireplumber pipewire-pulse mesa lib32-mesa vulkan-radeon lib32-vulkan-radeon vulkan-icd-loader lib32-vulkan-icd-loader
    pacman -Q $pkg 2>/dev/null; or echo "CHECK $pkg"
end
ls /usr/share/wayland-sessions/
locale -a | grep -i sv_SE
systemctl --user is-active pipewire wireplumber pipewire-pulse
vulkaninfo --summary 2>/dev/null | grep -E 'deviceName|driverName'
