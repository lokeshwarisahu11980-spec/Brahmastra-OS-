"""Run only against the isolated Docker build desktop."""
import asyncio
import os
from pathlib import Path
from aiohttp import ClientSession, DummyCookieJar

BASE = "http://127.0.0.1:3000"
HEADERS = {"Origin": "https://localhost", "X-Aether": "console"}


async def check():
    assert Path("/opt/aether/build-check").exists()
    Path("/opt/aether/build-check").unlink()
    marker = Path("/home/aether/Documents/power-test")
    marker.write_text("preserved")
    async with ClientSession(BASE, headers=HEADERS, cookie_jar=DummyCookieJar()) as client:
        async def login():
            result = await client.post("/login", allow_redirects=False,
                data={"username":"aether", "password":os.environ["AETHER_PASSWORD"]})
            assert result.status == 303
            client.headers["Cookie"] = "__Host-aether=" + result.cookies["__Host-aether"].value

        async def intent(action):
            pending = asyncio.ensure_future(client.post("/live/console/actions"))
            for _ in range(20):
                await asyncio.sleep(.05)
                reader, writer = await asyncio.open_unix_connection("/run/aether-power.sock")
                writer.write((action+"\n").encode())
                answer = await reader.read(16)
                writer.close()
                if answer == b"OK":
                    break
            assert await (await pending).json() == {"action":action}

        async def post(action, status=200):
            result = await client.post("/live/console/"+action)
            assert result.status == status, (action, result.status)
            await result.read()

        await login()
        for _ in range(2):
            for action in ("logout", "switch"):
                await intent(action)
                url = "/logout" + ("?switch=1" if action == "switch" else "")
                result = await client.post(url, allow_redirects=False)
                assert result.status == 303
                await post("boot", 401)
                await login()
            await intent("reboot")
            await post("restart")
            assert (await (await client.get("/healthz")).json())["desktop"] == "ready"
            await intent("halt")
            await post("shutdown", 204)
            await post("boot", 401)
            assert (await (await client.get("/healthz")).json())["desktop"] == "off"
            await login()
            await post("boot")
            assert marker.read_text() == "preserved"
    print("PASS two power cycles, session revocation and saved file persistence")


asyncio.run(check())
