"""Single-owner authentication. The browser never receives a Railway credential."""
import asyncio
import hashlib
import hmac
import secrets
import time
from collections import deque
from pathlib import Path
from aiohttp import BasicAuth, web
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

COOKIE = "__Host-aether"
TTL = 8 * 3600
FORM = Path(__file__).with_name("signin.html").read_text()
HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "same-origin",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Content-Security-Policy": "default-src 'self'; base-uri 'none'; object-src 'none'; frame-ancestors 'none'; form-action 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; worker-src 'self' blob:",
}


async def secure_headers(request, response):
    response.headers.update(HEADERS)
    if request.headers.get("X-Forwarded-Proto") == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000"


def identity(password, host):
    hasher = PasswordHasher(time_cost=2, memory_cost=32768, parallelism=1)
    verifier = hasher.hash(password)
    # Basic API clients use a keyed digest to avoid a memory-heavy KDF per poll.
    key = secrets.token_bytes(32)
    digest = hmac.digest(key, password.encode(), hashlib.sha256)
    del password
    attempts = deque()
    sessions = {}
    lock = asyncio.Lock()

    def page(message="", status=200):
        return web.Response(text=FORM.replace("{{error}}", message), status=status, content_type="text/html")

    @web.middleware
    async def authenticate(request, handler):
        if request.path == "/healthz":
            return await handler(request)
        now = time.monotonic()
        for token, expiry in list(sessions.items()):
            if now >= expiry:
                sessions.pop(token, None)
        token = request.cookies.get(COOKIE, "")
        signin = request.path == "/login"
        if request.path in ("/login", "/logout"):
            if request.method == "GET" and signin:
                if request.query.get("switch"):
                    return web.Response(text=FORM.replace('value="aether"', '').replace(
                        "{{error}}", "This desktop accepts only its configured owner."), content_type="text/html")
                return page()
            if request.content_length and request.content_length > 16384:
                raise web.HTTPRequestEntityTooLarge(max_size=16384, actual_size=request.content_length)
            if request.method != "POST" or request.headers.get("Origin") != "https://" + host:
                raise web.HTTPForbidden()
            if not signin:
                sessions.pop(token, None)
                response = web.HTTPSeeOther("/login?switch=1" if request.query.get("switch") else "/login")
                response.set_cookie(COOKIE, "", max_age=0, secure=True, httponly=True, samesite="Strict")
                raise response
        authorized = token in sessions
        if signin or (not authorized and "Authorization" in request.headers):
            while attempts and attempts[0] < now - 60:
                attempts.popleft()
            if len(attempts) >= 12:
                return page("Too many attempts. Please wait one minute.", 429)
            marker = time.monotonic()
            attempts.append(marker)
            if signin:
                if request.content_type != "application/x-www-form-urlencoded":
                    raise web.HTTPBadRequest()
                fields = await request.post()
                async with lock:
                    try:
                        valid = await asyncio.to_thread(hasher.verify, verifier, fields.get("password", ""))
                    except VerifyMismatchError:
                        valid = False
                authorized = valid and fields.get("username") == "aether"
            else:
                try:
                    auth = BasicAuth.decode(request.headers["Authorization"], encoding="utf-8")
                    authorized = hmac.compare_digest(hmac.digest(key, auth.password.encode(), hashlib.sha256), digest) and auth.login == "aether"
                except (ValueError, UnicodeError):
                    authorized = False
            if not authorized:
                return page("Incorrect username or password.", 401)
            if marker in attempts:
                attempts.remove(marker)
            if signin:
                sessions.pop(token, None)
                if len(sessions) >= 24:
                    sessions.pop(next(iter(sessions)))
                token = secrets.token_urlsafe(32)
                sessions[token] = now + TTL
                response = web.HTTPSeeOther("/live/")
                response.set_cookie(COOKIE, token, secure=True, httponly=True, samesite="Strict", max_age=TTL)
                raise response
        if not authorized:
            if request.path in ("/", "/live", "/live/") and request.method == "GET":
                return page()
            raise web.HTTPUnauthorized()
        if request.path == "/":
            raise web.HTTPFound("/live/")
        if token in sessions:
            request["session_active"] = lambda: sessions.get(token, 0) > time.monotonic()
        return await handler(request)
    authenticate.revoke_all = sessions.clear
    return authenticate
