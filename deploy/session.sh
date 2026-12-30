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
