"""Serve the existing Aether site and an interactive, private desktop."""
import asyncio
import contextlib
import logging
import os
from pathlib import Path
import secrets
import shutil
import stat
import tempfile
import time

from aiohttp import web, WSMsgType

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
LOCAL = ROOT / "scratch/os/tools/usr"
WORK = Path(os.getenv("AETHER_RUNTIME_DIR", ROOT / "scratch/console"))
STATE = os.getenv("AETHER_STATE_DIR")
MANAGED = os.getenv("AETHER_MANAGED") == "1"
STAGE = ROOT / "scratch/os"
NATIVE = (os.getenv("AETHER_BACKEND") != "vm" and shutil.which("bwrap") is not None
          and (STAGE / "native/usr/bin/Xvnc").is_file()
          and (STAGE / "root/usr/local/bin/aether-start").is_file()
          and (STAGE / "mirror").is_dir())
PORT = int(os.getenv("AETHER_PORT", "3000"))
HOST = os.getenv("AETHER_HOST", os.getenv("CODEX_PREVIEW_HOST", ""))
LOG = logging.getLogger("aether")
if MANAGED and (not HOST or not NATIVE or not STATE):
    raise RuntimeError("Managed mode needs AETHER_HOST, a staged native desktop and AETHER_STATE_DIR.")
WORK.mkdir(mode=0o700, parents=True, exist_ok=True)


class Machine:
    """One guest per personal preview. Only a restricted link to the read-only package mirror."""
    def __init__(self):
        self.lock = asyncio.Lock()
        self.proc = None
        self.started = 0.0
        self.directory = None
        self.socket = WORK / "vnc.sock"

    @property
    def active(self):
        return self.proc is not None and self.proc.returncode is None

    async def stop(self):
        if self.active:
            self.proc.terminate()
            try:
                await asyncio.wait_for(self.proc.wait(), 5)
            except TimeoutError:
                self.proc.kill()
                await self.proc.wait()

        if self.directory:
            shutil.rmtree(self.directory)
            self.directory = None

    def vm_command(self, env):
        qemu = 'qemu-system-x86_64'
        cmd = [shutil.which(qemu) or qemu]
        if (LOCAL / 'bin' / qemu).exists():
            cmd = [str(LOCAL / 'bin' / qemu), '-L', str(LOCAL/'share/qemu'),
                   '-L', str(LOCAL/'share/seabios')]
            env['LD_LIBRARY_PATH'] = str(LOCAL / 'lib/x86_64-linux-gnu')
        cmd += [
            '-machine', 'pc', '-accel', 'tcg,thread=multi', '-cpu', 'max',
            '-m', '4096', '-smp', '3', '-name', 'Aether Solstice',
            '-vga', 'std', '-device', 'usb-ehci', '-device', 'usb-tablet',
            '-display', 'none', '-vnc', f'unix:{self.socket},share=force-shared',
            '-monitor', 'none', '-serial', 'none', '-smbios', 'type=1,product=AetherPreview',
            '-nic', 'user,model=e1000,restrict=on,guestfwd=tcp:10.0.2.100:80-cmd:' + str(ROOT/'live/mirror.py'),
            '-no-reboot', '-boot', 'd', '-cdrom', str(DIST / 'os/Aether.iso')
        ]
        return cmd

    async def boot(self, restart=False):
        async with self.lock:
            if restart or not self.active:
                await self.stop()
                env = {'PATH': os.defpath, 'LANG': 'C.UTF-8', 'HOME': str(WORK)}
                if NATIVE:
                    self.directory = Path(tempfile.mkdtemp(dir=WORK, prefix="display-"))
                    self.socket = self.directory / "vnc.sock"
                    cmd = ['/bin/sh', str(ROOT/'live/native.sh'), str(self.directory)]
                    if STATE:
                        env["AETHER_STATE_DIR"] = STATE
                else:
                    self.socket.unlink(missing_ok=True)
                    cmd = self.vm_command(env)
                log_file = (WORK/('desktop.log' if NATIVE else 'emulator.log'))
                with (contextlib.nullcontext(None) if MANAGED else log_file.open('w')) as log:
                    self.proc = await asyncio.create_subprocess_exec(
                        *cmd, cwd=WORK, env=env, stdin=asyncio.subprocess.DEVNULL,
                        stdout=log, stderr=log)
                self.started = time.monotonic()
            for _ in range(240 if not MANAGED else 1200):
                if not self.active:
                    break
                if not self.socket.is_symlink() and self.socket.is_socket():
                    return
                await asyncio.sleep(.05)
            raise web.HTTPServiceUnavailable(text="Unable to start the guest.")

    async def console(self):
        if not self.active:
            raise web.HTTPServiceUnavailable()
        try:
            if not NATIVE:
                return await asyncio.open_unix_connection(self.socket)
            # Pin the inode before connecting. A guest must never redirect a
            # connection to another socket on the host via a symlink or rename.
            fd = os.open(self.socket, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC)
            try:
                if not stat.S_ISSOCK(os.fstat(fd).st_mode):
                    raise web.HTTPServiceUnavailable()
                return await asyncio.open_unix_connection(f'/proc/self/fd/{fd}')
            finally:
                os.close(fd)
        except OSError:
            raise web.HTTPServiceUnavailable()


guest = Machine()


async def desktop_ready():
    if not guest.active:
        return False
    try:
        async with asyncio.timeout(3):
            reader, writer = await guest.console()
            try:
                return (await reader.readexactly(12)).startswith(b"RFB ")
            finally:
                writer.close()
    except (OSError, EOFError, TimeoutError, web.HTTPServiceUnavailable):
        return False


async def health(_request):
    ready = await desktop_ready()
    return web.json_response({"desktop": "ready" if ready else "unavailable"},
                             status=200 if ready else 503,
                             headers={"Cache-Control": "no-store"})


async def supervise():
    failures = 0
    while True:
        try:
            await guest.boot(restart=failures >= 3)
            if await desktop_ready():
                failures = 0
            else:
                failures += 1
                LOG.warning("Desktop readiness check failed (%s)", failures)
        except (OSError, web.HTTPServiceUnavailable):
            failures += 1
            LOG.exception("Desktop failed to start")
        await asyncio.sleep(10)


@web.middleware
async def access(request, handler):
    # The Cloud preview itself authenticates the owner. Reject attempts to
    # control the console from other sites, including cross-origin WebSockets.
    if request.path.startswith('/live/console/'):
        if request.headers.get('Sec-Fetch-Site', 'same-origin') != 'same-origin':
            raise web.HTTPForbidden()
        origin = request.headers.get('Origin')
        allowed = {f'http://127.0.0.1:{PORT}', f'http://localhost:{PORT}'}
        if HOST:
            allowed.add('https://' + HOST)
        if origin and origin not in allowed:
            raise web.HTTPForbidden()
        if request.method == 'POST' and request.headers.get('X-Aether') != 'console':
            raise web.HTTPForbidden()
        if request.method == 'GET' and not origin:
            raise web.HTTPForbidden()
    answer = await handler(request)
    if request.path.startswith('/live/') and not answer.prepared:
        answer.headers['Cache-Control'] = 'no-store'
        answer.headers['X-Content-Type-Options'] = 'nosniff'
        answer.headers['Referrer-Policy'] = 'no-referrer'
    return answer


async def start(request):
    await guest.boot(restart=request.match_info['op'] == 'restart')
    return web.json_response({'hosted': hasattr(guest,'hosted'), 'native': NATIVE, 'persistent': bool(STATE),
                              'uptime': int(time.monotonic() - guest.started)})


async def websocket(request):
    ws = web.WebSocketResponse(heartbeat=15, compress=False, max_msg_size=1024*1024)
    if not ws.can_prepare(request).ok:
        raise web.HTTPBadRequest()
    reader, writer = await guest.console()
    await ws.prepare(request)

    async def downstream():
        while data := await reader.read(128 * 1024):
            await ws.send_bytes(data)

    async def upstream():
        async for msg in ws:
            if msg.type != WSMsgType.BINARY:
                break
            writer.write(msg.data)
            await writer.drain()

    async def expiry():
        while request["session_active"]():
            await asyncio.sleep(2)
    tasks = [asyncio.create_task(f()) for f in (upstream, downstream)]
    if "session_active" in request:
        tasks.append(asyncio.create_task(expiry()))
    try:
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        writer.close()
        await ws.close()
    return ws


# A separate HTTP transport keeps the same desktop usable on mobile networks
# and preview proxies that don't forward the WebSocket upgrade.
class Channel:
    def __init__(self, reader, writer):
        self.reader, self.writer = reader, writer
        self.touch()

    def touch(self):
        self.used = time.monotonic()


channels = {}


def close(key):
    channel = channels.pop(key, None)
    if channel:
        channel.writer.close()


async def open_http(request):
    if len(channels) >= 12:
        close(min(channels, key=lambda k: channels[k].used))
    key = secrets.token_urlsafe(24)
    channels[key] = Channel(*await guest.console())
    return web.json_response({'id': key})


async def transport(request):
    op = request.match_info['op']
    key = request.headers.get('X-Session')
    ch = channels.get(key)
    if not ch:
        raise web.HTTPGone()
    ch.touch()
    try:
        if op == 'close':
            close(key)
        elif op == 'write':
            ch.writer.write(await request.read())
            await ch.writer.drain()
        elif op == 'read':
            try:
                first = await asyncio.wait_for(ch.reader.read(512*1024), 7)
            except TimeoutError:
                return web.Response(status=204)
            if not first:
                close(key)
                raise web.HTTPGone()
            # Coalesce partitions of large screen updates into one response.
            chunks = [first]
            size = len(first)
            while size >= 4096 and size < 768*1024:
                try:
                    part = await asyncio.wait_for(ch.reader.read(256*1024), .005)
                except TimeoutError:
                    break
                if not part:
                    break
                size += len(part)
                chunks.append(part)
            return web.Response(body=b''.join(chunks), content_type='application/octet-stream')
    except (OSError, RuntimeError):
        close(key)
        raise web.HTTPGone()
    return web.Response(status=204)


async def lifecycle(app):
    async def reap():
        while True:
            await asyncio.sleep(10)
            for key, ch in list(channels.items()):
                if time.monotonic() - ch.used > 35:
                    close(key)
    worker = asyncio.create_task(reap())
    supervisor = asyncio.create_task(supervise()) if MANAGED else None
    yield
    workers = [worker, supervisor] if supervisor else [worker]
    for task in workers:
        task.cancel()
    await asyncio.gather(*workers, return_exceptions=True)
    for key in list(channels):
        close(key)
    await guest.stop()


async def files(request):
    path = (DIST / request.match_info['path']).resolve()
    if path.is_dir():
        if not request.path.endswith('/'):
            raise web.HTTPFound(request.path + '/')
        path = (path / 'index.html').resolve()
    if not path.is_relative_to(DIST) or not path.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(path)


app = web.Application(middlewares=[access], client_max_size=1024*1024)
app.cleanup_ctx.append(lifecycle)
app.add_routes([
    web.get('/healthz', health),
    web.post('/live/console/{op:boot|restart}', start),
    web.get('/live/console/socket', websocket, allow_head=False),
    web.post('/live/console/open', open_http),
    web.post('/live/console/{op:read|write|close}', transport),
    web.get('/{path:.*}', files),
])

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    web.run_app(app, host='127.0.0.1' if MANAGED else '0.0.0.0',
                port=PORT, access_log=None, shutdown_timeout=4)
