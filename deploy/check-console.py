"""Check the same authenticated upgrade and RFB greeting as the web viewer."""
import asyncio
import os
from aiohttp import BasicAuth, ClientSession, WSMsgType


async def check():
    auth = BasicAuth("aether", os.environ["AETHER_PASSWORD"])
    async with ClientSession(auth=auth) as client:
        url = "http://127.0.0.1:3000/live/console/socket"
        async with client.ws_connect(url, origin="https://localhost") as ws:
            message = await ws.receive(timeout=5)
            assert message.type == WSMsgType.BINARY
            assert message.data.startswith(b"RFB "), "Missing desktop protocol greeting"
            print("WebSocket desktop handshake succeeded")


asyncio.run(check())
