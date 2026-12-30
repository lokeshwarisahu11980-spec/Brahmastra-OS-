#!/bin/bash
# Apply to a staged root, never to the build host.
set -eu
src=$(dirname "$(realpath "$0")")
cd "${1:?supply the staged Alpine root}"
conf=home/aether/.config
xf=$conf/xfce4/xfconf/xfce-perchannel-xml
install -Dm755 "$src/config/aether-calculator" usr/local/bin/aether-calculator
ln -sfn aether-calculator usr/local/bin/gnome-calculator
install -m644 "$src/shell/"*.py "$src/shell/style.css" usr/local/share/aether/
install -m644 "$src/shell/files-icons.json" usr/local/share/aether/
install -m644 "$src/shell/Guide.txt" usr/local/share/aether/
install -m755 "$src/config/aether-files" usr/local/bin/aether-files
install -m644 "$src/config/aether-files.desktop" usr/share/applications/aether-files.desktop
printf "[Default Applications]\ninode/directory=aether-files.desktop\n" > "$conf/mimeapps.list"
install -m755 "$src/shell/start" usr/local/bin/aether-start
install -Dm644 "$src/config/gtk3.css" "$conf/gtk-3.0/gtk.css"
install -Dm644 "$src/config/gtk4.css" "$conf/gtk-4.0/gtk.css"
sed -i 's|name="DecorationLayout" type="string" value="[^"]*"|name="DecorationLayout" type="string" value="close,minimize,maximize:"|' "$xf/xsettings.xml"
sed -i '/name="placement_ratio"/d; /name="tile_on_move"/a <property name="placement_ratio" type="int" value="100"/>' "$xf/xfwm4.xml"
apps=usr/share/applications
sed -i 's|^Exec=.*|Exec=/usr/local/bin/aether-calculator|' "$apps/org.gnome.Calculator.desktop"
# Match the vector icons shown in the dock, Home, and file chooser.
for pair in org.gnome.Calculator:Calculator thunar:FolderClosed org.xfce.mousepad:SquarePen org.xfce.ristretto:Image xfce4-terminal:Terminal; do
    sed -i "0,/^Icon=/{s|^Icon=.*|Icon=/usr/local/share/aether/art/app${pair#*:}.svg|;}" "$apps/${pair%:*}.desktop"
done
# Stage initial preferences. Users can change them via each app's preferences.
cat >"$xf/thunar.xml" <<'XML'
<channel name="thunar" version="1.0">
  <property name="last-window-width" type="int" value="884"/>
  <property name="last-window-height" type="int" value="566"/>
  <property name="last-separator-position" type="int" value="192"/>
  <property name="misc-single-click" type="bool" value="false"/>
  <property name="shortcuts-icon-size" type="string" value="THUNAR_ICON_SIZE_24"/>
  <property name="last-icon-view-zoom-level" type="string" value="THUNAR_ZOOM_LEVEL_100_PERCENT"/>
</channel>
XML
cat >"$xf/xfce4-terminal.xml" <<'XML'
<channel name="xfce4-terminal" version="1.0">
  <property name="color-foreground" type="string" value="#eef2ff"/>
  <property name="color-background" type="string" value="#19213a"/>
  <property name="color-cursor" type="string" value="#89eed9"/>
  <property name="color-use-theme" type="bool" value="false"/>
  <property name="font-name" type="string" value="DejaVu Sans Mono 11"/>
  <property name="misc-default-geometry" type="string" value="82x24"/>
</channel>
XML
