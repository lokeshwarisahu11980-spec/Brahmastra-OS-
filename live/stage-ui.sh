#!/bin/bash
# Prepare a new upper source layer without changing a running overlay's files.
set -eu
base=$(dirname "$(realpath "$0")")
cd "$base/../scratch/os"
next=$(mktemp -d ui.XXXXXXXX)
mkdir -p "$next"/{usr/local/{bin,share/aether},usr/share/applications,home/aether/.config}
cp -a root/home/aether/.config/xfce4 "$next/home/aether/.config/"
# Virtual displays have no physical vblank source.
sed -i '/name="vblank_mode"/s/value="auto"/value="off"/' "$next/home/aether/.config/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml"
for app in org.gnome.Calculator thunar org.xfce.mousepad org.xfce.ristretto xfce4-terminal; do
    cp "root/usr/share/applications/$app.desktop" "$next/usr/share/applications/"
done
bash "$base/../aether-os/configure-ui.sh" "$next"
install -m755 "$base/../aether-os/shell/package" "$next/usr/local/bin/aether-package"
ln -s "$next" "$next.current"
mv -Tf "$next.current" ui-current
