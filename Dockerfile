FROM node:22-alpine AS viewer
WORKDIR /src
COPY package*.json ./
RUN npm ci --ignore-scripts
COPY live ./live
COPY Inter-LICENSE Lucide-LICENSE ./
RUN node live/build.cjs

FROM alpine:3.22 AS desktop
RUN apk add --no-cache bash doas su-exec tini python3 py3-argon2-cffi ffmpegthumbnailer poppler-utils py3-aiohttp py3-gobject3 py3-cairo py3-psutil \
    dbus-x11 xfce4 xfce4-terminal xfce4-taskmanager xfce4-notifyd tigervnc xrandr xwininfo \
    mousepad ristretto firefox-esr gnome-calculator gvfs evince file-roller pulseaudio-utils \
    font-inter font-noto font-noto-emoji papirus-icon-theme adwaita-icon-theme tzdata \
    mesa-dri-gallium mesa-gl libwnck3 ca-certificates curl
WORKDIR /opt/aether
COPY aether-os ./aether-os
COPY live ./live
COPY deploy ./deploy
COPY --from=viewer /src/dist/live ./dist/live
RUN bash deploy/install.sh && python3 -m compileall -q live /usr/local/share/aether
FROM desktop AS check
RUN bash deploy/smoke.sh && touch /passed
FROM desktop
COPY --from=check /passed /opt/aether/build-tested
ENV PORT=3000
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=6s --start-period=90s --retries=3 CMD curl -fsS "http://127.0.0.1:$PORT/healthz" || exit 1
ENTRYPOINT ["/sbin/tini","-g","--","python3","-u","live/hosted.py"]
