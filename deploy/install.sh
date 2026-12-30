#!/bin/bash
set -euo pipefail
adduser -D -u 1000 aether
mkdir -p /usr/local/bin /usr/local/share/aether /usr/share/backgrounds/xfce /etc/doas.d dist/os
cp aether-os/shell/aether.svg dist/os/
cp aether-os/dunes.png /usr/local/share/aether/
# Reuse the image's user preferences and launchers inside the Alpine container.
mkdir -p root/sbin
for dir in home usr etc bin var; do ln -s "/$dir" "root/$dir"; done
# Skip boot firmware, OpenRC and physical login configuration.
sed '/^# Ensure the fallback background/,/^install -m755 .*shell\/package/{ /^install -m755 .*shell\/package/!d; }' aether-os/customize.sh >aether-os/container-setup.sh
bash aether-os/container-setup.sh
sed -i '/^ aether-store &$/d' /usr/local/bin/aether-start
printf 'Aether live session\n' >/etc/aether-mode
printf 'permit nopass aether as root cmd /usr/local/bin/aether-package\n' >/etc/doas.d/doas.conf
chmod 600 /etc/doas.d/doas.conf
mkdir -p /etc/aether-defaults
cp -a /home/aether/. /etc/aether-defaults/
chown -R aether:aether /home/aether
apk info -v | sort > /usr/local/share/aether/installed.tsv
dbus-uuidgen --ensure=/etc/machine-id
command -v Xvnc
command -v xfwm4
command -v thunar
command -v gnome-calculator
command -v firefox-esr || command -v firefox
command -v mousepad
command -v ristretto
command -v xfce4-taskmanager
command -v xfce4-terminal
