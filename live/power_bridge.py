"""Forward desktop menu intents only. Execution requires browser confirmation."""
import asyncio
import os
from pathlib import Path
from aiohttp import web


class PowerBridge:
    def __init__(self, path="/run/aether-power.sock"):
        self.path = Path(path)
        self.listeners = {}

    async def listen(self, request):
        active = request.get("session_active")
        if not active:
            raise web.HTTPForbidden()
        if len(self.listeners) >= 48:
            raise web.HTTPTooManyRequests()
        future = asyncio.get_running_loop().create_future()
        self.listeners[future] = request
        try:
            done, _ = await asyncio.wait([future], timeout=10)
            if not active():
                raise web.HTTPUnauthorized()
            return web.json_response({"action": future.result()} if done else {})
        finally:
            self.listeners.pop(future, None)

    async def receive(self, reader, writer):
        try:
            message = await asyncio.wait_for(reader.readline(), 2)
            delivered = False
            if message in (b"halt\n", b"reboot\n", b"logout\n", b"switch\n"):
                for future, request in reversed(self.listeners.items()):
                    if (not future.done() and request["session_active"]()
                            and request.transport and not request.transport.is_closing()):
                        future.set_result(message.strip().decode())
                        delivered = True
                        break
            writer.write(b"OK" if delivered else b"NO")
            await writer.drain()
        except (TimeoutError, ValueError, ConnectionError):
            pass
        finally:
            writer.close()

    async def lifecycle(self, app):
        self.path.unlink(missing_ok=True)
        server = await asyncio.start_unix_server(self.receive, self.path, limit=32)
        self.path.chmod(0o600)
        os.chown(self.path, 1000, 1000)
        try:
            async with server:
                yield
        finally:
            self.path.unlink(missing_ok=True)
