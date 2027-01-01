#!/bin/sh
set -eu
umask 077
cd "$HOME"
mkdir -p Desktop Documents Downloads Music Videos Pictures
if [ ! -e .aether-initialized ]; then
    cp -Rn /etc/aether-defaults/. .
    touch .aether-initialized
fi
export AETHER_CLOUD=1 XCURSOR_THEME=Aether-Aurora XCURSOR_SIZE=32
if [ ! -e .aether-cloud-05 ]; then
    cp -Rn /etc/aether-defaults/.config/. .config/
    touch .aether-cloud-05
fi
# Upgrade the previous stock GTK stylesheet while preserving custom themes.
gtk_css=.config/gtk-3.0/gtk.css
stock_gtk_css=/etc/aether-defaults/$gtk_css
if [ ! -L "$gtk_css" ] && [ -f "$gtk_css" ] && [ -f "$stock_gtk_css" ]; then
    previous_stock=4e56ccb80909c06cdd965e4e4c72a75f7b64cb7292f057ddfe61ad07fe02f453
    if printf '%s  %s\n' "$previous_stock" "$gtk_css" | sha256sum -c -s; then
        install -m644 "$stock_gtk_css" "$gtk_css"
    fi
fi
export DISPLAY=:1 XDG_RUNTIME_DIR=/run/aether XDG_CURRENT_DESKTOP=XFCE XDG_SESSION_TYPE=x11
export GSK_RENDERER=cairo GDK_DISABLE=gl,vulkan
Xvnc :1 -geometry 1280x800 -depth 24 -SecurityTypes None -rfbport -1 \
    -rfbunixpath /run/aether/vnc.sock -AlwaysShared -FrameRate 40 -nolisten tcp \
    -s 0 -dpms -AcceptCutText=0 -SendCutText=0 -SendPrimary=0 &
display_pid=$!
until xrandr --current >/dev/null 2>&1; do
    kill -0 "$display_pid"
    sleep 0.1
done
exec dbus-run-session -- sh -ec '
    xfsettingsd --no-daemon &
    xfwm4 --compositor=on &
    xfdesktop &
    thunar --daemon &
    if [ -f /opt/aether/build-check ]; then
        sh /opt/aether/deploy/apps.sh &
    fi
    exec aether-start
'
