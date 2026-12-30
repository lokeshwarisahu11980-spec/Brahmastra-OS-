"""Exercise the real authentication middleware against an isolated HTTP server."""
import asyncio
import secrets
import sys
from pathlib import Path
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'live'))
from identity import identity, secure_headers, COOKIE

async def test():
    password = secrets.token_urlsafe(28) + 'é'
    app = web.Application(middlewares=[identity(password, 'test.invalid')])
    app.on_response_prepare.append(secure_headers)
    async def protected(request):
        return web.Response(text="private")
    app.router.add_route('*','/{path:.*}',protected)
    async with TestClient(TestServer(app)) as c:
        assert 'Sign in' in await (await c.get('/')).text()
        assert (await c.get('/live/app.js')).status == 401
        headers = {'Origin':'https://test.invalid'}
        data = dict(username='aether',password=password)
        assert (await c.post('/login',data=data)).status == 403
        assert (await c.post("/login",headers={"Origin":"null"},data=data)).status == 403
        assert (await c.post("/login",headers={"Origin":"https://other.invalid"},data=data)).status == 403
        assert (await c.post('/login',headers=headers,data=dict(data,password='wrong'))).status == 401
        login = await c.post('/login',headers=headers,data=data,allow_redirects=False)
        assert login.status == 303
        cookie = login.cookies[COOKIE]
        assert cookie['secure'] and cookie['httponly'] and cookie['samesite']=='Strict'
        headers['Cookie'] = COOKIE+'='+cookie.value
        for _ in range(2):
            r = await c.get('/live/',headers=headers)
            assert await r.text()=='private' and r.headers['Cache-Control']=='no-store'
        assert (await c.post('/logout',headers=headers,allow_redirects=False)).status == 303
        assert (await c.get('/live/app.js',headers=headers)).status == 401
    print('PASS form login, origin, rejection, refresh and logout')
asyncio.run(test())
