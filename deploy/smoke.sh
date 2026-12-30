#!/bin/bash
set -euo pipefail
python3 deploy/test-login.py
touch /opt/aether/build-check
export AETHER_HOST=localhost PORT=3000
export AETHER_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_hex(24))')"
python3 -u live/hosted.py &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
url=http://127.0.0.1:3000
for attempt in {1..90}; do
    kill -0 "$pid"
    if curl -fs "$url/healthz" >/dev/null; then break; fi
    sleep 1
done
curl -fsS "$url/healthz"
test "$(curl -s -o /dev/null -w '%{http_code}' "$url/live/console/socket")" = 401
curl -fsS -u "aether:$AETHER_PASSWORD" "$url/live/" -o /dev/null
curl -fsS -u "aether:$AETHER_PASSWORD" -H 'Origin: https://localhost' -H 'X-Aether: console' -X POST "$url/live/console/boot"

python3 deploy/check-console.py
for attempt in {1..90}; do
    if test -e /run/aether/apps-tested; then python3 deploy/check-power.py; exit 0; fi
    sleep 1
done
exit 1
