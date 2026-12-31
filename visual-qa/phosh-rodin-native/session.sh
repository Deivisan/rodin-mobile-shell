#!/usr/bin/bash
set -euo pipefail
export DBUS_SYSTEM_BUS_ADDRESS="unix:path=/phosh-runtime/system-bus"
dbus-daemon --config-file=/phosh-bench/system-bus.conf --fork
dbus-update-activation-environment WAYLAND_DISPLAY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE
gsettings set org.gnome.desktop.background picture-uri 'file:///phosh-bench/arch-rodin-navy.png'
gsettings set org.gnome.desktop.background picture-uri-dark 'file:///phosh-bench/arch-rodin-navy.png'
gsettings set org.gnome.desktop.background picture-options 'zoom'
gsettings set org.gnome.desktop.screensaver picture-uri 'file:///phosh-bench/arch-rodin-navy.png'
gsettings set org.gnome.desktop.screensaver picture-options 'zoom'
gsettings set org.gnome.desktop.interface font-name 'Noto Sans 11'
gsettings set org.gnome.desktop.interface color-scheme 'prefer-dark'
gsettings set org.gnome.desktop.interface icon-theme 'Adwaita'
gsettings set org.gnome.desktop.input-sources sources "[('xkb', 'br')]"
gsettings set org.gnome.desktop.a11y.applications screen-keyboard-enabled true
mkdir -p "$HOME"/{Documents,Downloads,Music,Pictures,Videos}
cat > "$HOME/Documents/Notas-do-Rodin.txt" <<'EOS'
Rodin • sessão móvel
Arquivos fictícios criados para a demonstração.
EOS
phosh-osk-stevia > /phosh-results/stevia.log 2>&1 &
exec /usr/lib/phosh/phosh
