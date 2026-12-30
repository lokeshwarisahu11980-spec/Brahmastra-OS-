"""Single-owner desktop service behind a TLS-terminating reverse proxy."""
import asyncio
from identity import identity, secure_headers
import logging
import os
from pathlib import Path
import signal
import struct
import time

from aiohttp import web
import server
from power_bridge import PowerBridge

LOG = logging.getLogger("aether")
RUN = Path("/run/aether")
SOCKET = RUN / "vnc.sock"
PASSWORD = os.environ.pop("AETHER_PASSWORD", "")
if len(PASSWORD) < 20:
    raise SystemExit("Set AETHER_PASSWORD to a private password of at least 20 characters")
PORT = int(os.environ.get("PORT", "3000"))
server.HOST = os.getenv("AETHER_HOST") or os.getenv("RAILWAY_PUBLIC_DOMAIN", "")
if not server.HOST or any(c in server.HOST for c in "/ \n"):
    raise SystemExit("Set AETHER_HOST to the public HTTPS hostname")
server.NATIVE = True
server.PORT = PORT
server.STATE = os.environ.get("RAILWAY_VOLUME_MOUNT_PATH")
RUN.mkdir(mode=0o700, exist_ok=True)
os.chown(RUN, 1000, 1000)
os.chown("/home/aether", 1000, 1000)
Path("/tmp/.X11-unix").mkdir(exist_ok=True)
os.chmod("/tmp/.X11-unix", 0o1777)


class Desktop(server.Machine):
    off = False

    async def ready(self):
        if not self.active or not SOCKET.is_socket():
            return False
        try:
            reader, writer = await asyncio.wait_for(asyncio.open_unix_connection(SOCKET), 2)
            try:
                greeting = await asyncio.wait_for(reader.readexactly(12), 2)
                if not greeting.startswith(b"RFB "):
                    return False
                writer.write(b"RFB 003.008\n")
                await writer.drain()
                count = (await asyncio.wait_for(reader.readexactly(1), 2))[0]
                if not count or 1 not in await asyncio.wait_for(reader.readexactly(count), 2):
                    return False
                writer.write(b"\x01")
                await writer.drain()
                if await asyncio.wait_for(reader.readexactly(4), 2) != b"\x00\x00\x00\x00":
                    return False
                writer.write(b"\x01")
                await writer.drain()
                header = await asyncio.wait_for(reader.readexactly(24), 2)
                name_length = struct.unpack(">I", header[20:24])[0]
                if name_length > 65536:
                    return False
                await asyncio.wait_for(reader.readexactly(name_length), 2)
            finally:
                writer.close()
            probe = await asyncio.create_subprocess_exec(
                "/sbin/su-exec", "aether", "xwininfo", "-display", ":1", "-root", "-tree",
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
                env={"PATH": os.defpath, "HOME": "/home/aether"})
            try:
                listing, _ = await asyncio.wait_for(probe.communicate(), 3)
                return b"Aether Dock" in listing
            except asyncio.TimeoutError:
                probe.kill()
                await probe.wait()
                return False
        except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError):
            return False

    async def stop(self):
        if self.proc:
            try:
                os.killpg(self.proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                await asyncio.wait_for(self.proc.wait(), timeout=5)
            except asyncio.TimeoutError:
                self.proc.kill()
                await self.proc.wait()
            await asyncio.sleep(0.5)
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            self.proc = None

    async def boot(self, restart=False):
        async with self.lock:
            self.off = False
            if self.active and not restart:
                return
            await self.stop()
            for path in (SOCKET, Path("/tmp/.X1-lock"), Path("/tmp/.X11-unix/X1")):
                path.unlink(missing_ok=True)
            LOG.info("Starting Aether desktop")
            self.started = time.monotonic()
            self.proc = await asyncio.create_subprocess_exec(
                "/sbin/su-exec", "aether", "/bin/sh", str(server.ROOT / "deploy/session.sh"),
                start_new_session=True,
                env={"HOME": "/home/aether", "USER": "aether", "LOGNAME": "aether",
                     "PATH": "/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin", "LANG": "C.UTF-8"})
            for _ in range(120):
                if not self.active:
                    break
                if await self.ready():
                    LOG.info("Aether dock and display are ready")
                    return
                await asyncio.sleep(0.5)
            await self.stop()
            raise RuntimeError("Aether desktop failed its startup probe")


desktop = Desktop()
desktop.socket = SOCKET
desktop.hosted = True
server.guest = desktop


authenticate = identity(PASSWORD, server.HOST)
del PASSWORD

bridge = PowerBridge()


async def power(request):
    if desktop.lock.locked():
        raise web.HTTPConflict(text="Desktop already changing state")
    if request.match_info["op"] != "shutdown":
        return await server.start(request)
    if not request.get("session_active"):
        raise web.HTTPForbidden()
    async with desktop.lock:
        for key in list(server.channels):
            server.close(key)
        await desktop.stop()
        desktop.off = True
        authenticate.revoke_all()
        LOG.info("Owner desktop stopped")
    response = web.Response(status=204)
    from identity import COOKIE
    response.set_cookie(COOKIE, "", max_age=0, secure=True, httponly=True, samesite="Strict")
    return response


async def health(request):
    if desktop.off:
        return web.json_response({"desktop":"off","version":"0.5-cloud",
            "revision":os.getenv("RAILWAY_GIT_COMMIT_SHA","")[:40]}, headers={"Cache-Control":"no-store"})
    ok = await desktop.ready()
    return web.json_response({"desktop": "ready" if ok else "unavailable", "version": "0.5-cloud", "revision": os.getenv("RAILWAY_GIT_COMMIT_SHA", "")[:40]},
                             status=200 if ok else 503, headers={"Cache-Control": "no-store"})


async def monitor(app):
    await desktop.boot()

    async def check():
        failures = 0
        while True:
            await asyncio.sleep(15)
            if desktop.lock.locked() or desktop.off:
                continue
            if await desktop.ready() or desktop.off or desktop.lock.locked():
                failures = 0
                continue
            failures += 1
            LOG.error("Desktop probe failed (%d/3)", failures)
            if failures >= 3:
                try:
                    await desktop.boot(restart=True)
                    failures = 0
                except Exception:
                    LOG.exception("Desktop recovery failed, requesting container restart")
                    os._exit(1)

    task = asyncio.create_task(check())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


logging.basicConfig(level=logging.INFO)
app = web.Application(middlewares=[authenticate, server.access], client_max_size=1024*1024)
app.on_response_prepare.append(secure_headers)
app.cleanup_ctx.extend([server.lifecycle, bridge.lifecycle, monitor])
app.router.add_get("/healthz", health)
app.add_routes([
    web.post('/live/console/{op:boot|restart|shutdown}', power),
    web.post('/live/console/actions', bridge.listen),
    web.get('/live/console/socket', server.websocket, allow_head=False),
    web.post('/live/console/open', server.open_http),
    web.post('/live/console/{op:read|write|close}', server.transport),
    web.get('/{path:.*}', server.files),
])
web.run_app(app, host="0.0.0.0", port=PORT, access_log=None, shutdown_timeout=5)
