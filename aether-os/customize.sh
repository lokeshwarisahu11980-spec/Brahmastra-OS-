#!/bin/bash
set -eu
src=$(dirname "$(realpath "$0")")
umask 022
cd root
conf=home/aether/.config
xf=$conf/xfce4/xfconf/xfce-perchannel-xml
mkdir -p "$xf" "$conf/gtk-3.0" "$conf/xfce4/panel" "$conf/autostart"
sed -e '/IconThemeName/s/"Adwaita"/"Papirus"/' -e '/name="ThemeName"/s/"Adwaita"/"Adwaita"/' -e 's/"Sans 10"/"Inter 10"/' etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml >"$xf/xsettings.xml"
cat >"$xf/xfwm4.xml" <<'XML'
<channel name="xfwm4" version="1.0"><property name="general" type="empty">
<property name="use_compositing" type="bool" value="true"/>
<property name="vblank_mode" type="string" value="auto"/>
<property name="wrap_windows" type="bool" value="false"/>
<property name="tile_on_move" type="bool" value="true"/>
<property name="theme" type="string" value="Aether"/>
<property name="button_layout" type="string" value="CHM|"/>
<property name="cycle_workspaces" type="bool" value="false"/>
<property name="workspace_count" type="int" value="3"/>
<property name="title_font" type="string" value="Inter Bold 10"/>
</property></channel>
XML
cat >"$xf/xfce4-desktop.xml" <<'XML'
<channel name="xfce4-desktop" version="1.0"><property name="desktop-icons" type="empty">
<property name="style" type="int" value="0"/>
</property></channel>
XML
cat >"$conf/autostart/aether.desktop" <<'DESK'
[Desktop Entry]
Type=Application
Name=Aether
Exec=/usr/local/bin/aether-start
DESK
install -m755 "$src/shell/start" usr/local/bin/aether-start
install -m644 "$src/shell/"*.py "$src/shell/style.css" "$src/installed.tsv" usr/local/share/aether/
install -d -m755 usr/local/share/aether/art
install -m644 "$src/shell/art/"* usr/local/share/aether/art/
ln -sf ../dunes.png usr/local/share/aether/art/dunes.png
install -m644 "$src/shell/art/alpine.png" usr/share/backgrounds/xfce/aether.png
printf 'Aether 0.4   /   Solstice\n' >etc/aether-release
printf '%s\n' '#!/bin/sh' 'exec gapplication action org.aether.Shell home' >usr/local/bin/aether
printf '%s\n' '#!/bin/sh' 'exec gapplication action org.aether.Shell tasks' >usr/local/bin/aether-tasks
printf '%s\n' '#!/bin/sh' 'exec /usr/bin/python3 /usr/local/share/aether/settings.py' >usr/local/bin/aether-settings
chmod 755 usr/local/bin/aether{,-settings,-tasks}
cat >usr/share/applications/aether-settings.desktop <<'DESK'
[Desktop Entry]
Type=Application
Name=Settings
Comment=Personalize your desktop and manage your device
Icon=/usr/local/share/aether/art/appSettings.svg
Exec=/usr/local/bin/aether-settings
StartupWMClass=Aether-settings
Categories=Settings;DesktopSettings;
Terminal=false
DESK
cat >usr/share/applications/aether-tasks.desktop <<'DESK'
[Desktop Entry]
Type=Application
Name=Task view
Comment=Arrange windows and switch desktops
Icon=/usr/local/share/aether/art/appPanelsTopLeft.svg
Exec=/usr/local/bin/aether-tasks
Categories=System;
Terminal=false
DESK
install -m644 "$src/shell/Guide.txt" usr/local/share/aether/Guide.txt
install -m644 "$src/shell/aether.svg" usr/share/icons/hicolor/scalable/apps/aether.svg
mkdir -p usr/share/pixmaps
install -m644 "$src/shell/aether.svg" usr/share/pixmaps/aether.svg
cat >usr/share/applications/aether.desktop <<'DESK'
[Desktop Entry]
Type=Application
Name=Aether Home
Comment=Search apps and open files
Icon=/usr/local/share/aether/aether.svg
Exec=/usr/local/bin/aether
Categories=System;
Terminal=false
DESK
install -m644 "$src/shell/aether.svg" usr/local/share/aether/aether.svg
cat >"$conf/gtk-3.0/settings.ini" <<'CONF'
[Settings]
gtk-theme-name=Adwaita
gtk-icon-theme-name=Papirus
gtk-font-name=Inter 10
gtk-enable-animations=true
gtk-decoration-layout=close,minimize,maximize:
CONF
cat >"$conf/user-dirs.dirs" <<'CONF'
XDG_DESKTOP_DIR="$HOME/Desktop"
XDG_DOWNLOAD_DIR="$HOME/Downloads"
XDG_DOCUMENTS_DIR="$HOME/Documents"
XDG_MUSIC_DIR="$HOME/Music"
XDG_PICTURES_DIR="$HOME/Pictures"
XDG_VIDEOS_DIR="$HOME/Videos"
CONF
# Configure a single fixed top bar and native launcher.
cat >"$xf/xfce4-panel.xml" <<'XML'
<channel name="xfce4-panel" version="1.0">
 <property name="configver" type="int" value="2"/>
 <property name="panels" type="array"><value type="int" value="1"/>
 <property name="dark-mode" type="bool" value="true"/>
 <property name="panel-1" type="empty">
 <property name="position" type="string" value="p=6;x=0;y=0"/>
 <property name="length" type="uint" value="100"/>
 <property name="position-locked" type="bool" value="true"/>
 <property name="icon-size" type="uint" value="20"/>
 <property name="size" type="uint" value="36"/>
 <property name="plugin-ids" type="array">
 <value type="int" value="1"/><value type="int" value="2"/><value type="int" value="3"/>
 <value type="int" value="4"/><value type="int" value="5"/><value type="int" value="6"/>
 <value type="int" value="7"/><value type="int" value="8"/><value type="int" value="9"/>
 <value type="int" value="10"/><value type="int" value="11"/>
 </property></property></property>
 <property name="plugins" type="empty">
 <property name="plugin-1" type="string" value="launcher"><property name="items" type="array"><value type="string" value="aether.desktop"/></property></property>
 <property name="plugin-2" type="string" value="whiskermenu"/>
 <property name="plugin-3" type="string" value="launcher"><property name="items" type="array"><value type="string" value="aether-tasks.desktop"/></property></property>
 <property name="plugin-4" type="string" value="launcher"><property name="items" type="array"><value type="string" value="aether-settings.desktop"/></property></property>
 <property name="plugin-5" type="string" value="separator"><property name="style" type="uint" value="0"/></property>
 <property name="plugin-6" type="string" value="tasklist"><property name="show-labels" type="bool" value="true"/></property>
 <property name="plugin-7" type="string" value="separator"><property name="expand" type="bool" value="true"/><property name="style" type="uint" value="0"/></property>
 <property name="plugin-8" type="string" value="systray"><property name="square-icons" type="bool" value="true"/></property>
 <property name="plugin-9" type="string" value="pulseaudio"/>
 <property name="plugin-10" type="string" value="clock"><property name="digital-layout" type="uint" value="3"/><property name="digital-time-format" type="string" value="%a %e %b   %H:%M"/></property>
 <property name="plugin-11" type="string" value="actions"/>
 </property></channel>
XML
cat >"$conf/xfce4/panel/whiskermenu-2.rc" <<'CONF'
button-title=Apps
button-icon=view-app-grid-symbolic
show-button-title=true
show-button-icon=false
CONF
sed -i -e 's@xfce4-popup-applicationsmenu@xfce4-popup-whiskermenu@g' etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml
# Ensure the fallback background matches the first login, including on new displays.
if [ ! -L usr/share/backgrounds/xfce/xfce-x.svg ]; then
 mv usr/share/backgrounds/xfce/{xfce-x.svg,xfce-classic.svg}
 ln -s aether.png usr/share/backgrounds/xfce/xfce-x.svg
fi
chmod u+r bin/bbsuid
chmod 644 var/cache/fontconfig/*cache*
# The LTS kernel initializes UTC from rtc0 before starting OpenRC.
# Do not wait for a second RTC interrupt under firmware emulation.
printf 'clock="UTC"\nclock_hctosys="NO"\nclock_systohc="NO"\n' >etc/conf.d/hwclock
printf 'Aether 0.4   /   Solstice    ·    Alpine Linux 3.22\nKernel \\r on \\m (\\l)\n\n' >etc/issue
printf 'Welcome to Aether. Read /usr/local/share/aether/Guide.txt for the desktop guide.\n' >etc/motd
# Let the Aether shell own the menu bar and reserve its screen space.
sed -e '/name="Client2_Command"/,/name="Client2_PerScreen"/d' \
    -e 's/Client3_/Client2_/g;s/Client4_/Client3_/g;s/name="Count" type="int" value="5"/name="Count" type="int" value="4"/' \
    etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-session.xml | sed '/<property name="general" type="empty">/a\    <property name="SaveOnExit" type="bool" value="false"/>' > "$xf/xfce4-session.xml"
install -m755 "$src/shell/package" usr/local/bin/aether-package
install -m644 "$src/shell/catalog" usr/local/share/aether/catalog
printf 'http://10.0.2.100/main\nhttp://10.0.2.100/community\n' >etc/aether-mirror
printf 'permit :wheel\n' >etc/doas.d/doas.conf
install -m755 "$src/config/aether-init" sbin/aether-init
printf '%s\n' '#!/bin/sh' 'exec /usr/bin/python3 /usr/local/share/aether/store.py' >usr/local/bin/aether-store
chmod 755 usr/local/bin/aether-store
cat >usr/share/applications/aether-store.desktop <<'DESK'
[Desktop Entry]
Type=Application
Name=App Store
Comment=Discover, install and manage software
Icon=/usr/local/share/aether/art/appStore.svg
Exec=/usr/local/bin/aether-store
StartupWMClass=Aether-store
Categories=System;PackageManager;
DESK
# Use one set of window controls for applications decorated by Xfwm.
install -d usr/share/themes/Aether/xfwm4
cp -a "$src/config/xfwm4/." usr/share/themes/Aether/xfwm4/
chmod -R a+rX usr/share/themes/Aether
printf '%s\n' '#!/bin/sh' 'exec /usr/bin/python3 /usr/local/share/aether/power.py' >usr/local/bin/aether-power
chmod 755 usr/local/bin/aether-power
install -d usr/share/icons/Aether-Aurora
cp -a "$src/config/cursors/." usr/share/icons/Aether-Aurora/
chmod -R a+rX usr/share/icons/Aether-Aurora
sed -i '/gtk-enable-animations=true/a gtk-cursor-theme-name=Aether-Aurora\ngtk-cursor-theme-size=32' "$conf/gtk-3.0/settings.ini"
sed -i 's/name="CursorThemeName" type="string" value=""/name="CursorThemeName" type="string" value="Aether-Aurora"/;s/name="CursorThemeSize" type="int" value="0"/name="CursorThemeSize" type="int" value="32"/' "$xf/xsettings.xml"

printf '%s\n' '#!/bin/sh' 'exec /usr/bin/python3 /usr/local/share/aether/activity.py' >usr/local/bin/aether-activity
chmod 755 usr/local/bin/aether-activity
cat >usr/share/applications/aether-activity.desktop <<'DESK'
[Desktop Entry]
Type=Application
Name=Task Manager
Comment=View running processes and performance
Icon=/usr/local/share/aether/art/appActivity.svg
Exec=/usr/local/bin/aether-activity
StartupWMClass=Aether-activity
Categories=System;Monitor;
DESK
install -m755 "$src/config/aether-zram" etc/init.d/aether-zram
ln -sfn /etc/init.d/aether-zram etc/runlevels/default/aether-zram
bash "$src/configure-ui.sh" "$PWD"
