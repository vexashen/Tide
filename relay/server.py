"""Tide personal relay. Run on loopback behind a TLS reverse proxy."""
import asyncio
import base64
import hashlib
import hmac
import os
import re
import secrets
import time

from aiohttp import ClientSession, WSMsgType, web

UPSTREAM = "wss://tracker.openwebtorrent.com"
TTL = 1800


def create_app(origin, token, secret, turn_host):
    if len(token) < 32 or len(secret) < 32 or token == secret:
        raise ValueError("Provide two distinct random secrets of at least 32 characters")
    if not re.fullmatch(r"https://[a-z0-9.-]+", origin) or not re.fullmatch(r"[a-z0-9.-]+", turn_host):
        raise ValueError("Expected HTTPS origin and TURN DNS hostname")
    tickets = {}
    active = set()
    cors = {"Access-Control-Allow-Origin": origin, "Cache-Control": "no-store",
            "Access-Control-Allow-Methods": "POST", "Access-Control-Allow-Headers": "Authorization"}

    async def session(req):
        if req.headers.get("Origin") != origin:
            raise web.HTTPForbidden()
        if req.method == "OPTIONS":
            return web.Response(headers=cors)
        auth = req.headers.get("Authorization", "").encode()
        if not hmac.compare_digest(auth, ("Bearer " + token).encode()):
            raise web.HTTPUnauthorized(headers=cors)
        now = int(time.time())
        for key in list(tickets):
            if tickets[key] <= now:
                del tickets[key]
        if len(tickets) + len(active) >= 6:
            raise web.HTTPTooManyRequests(headers=cors)
        ticket = secrets.token_urlsafe(32)
        tickets[ticket] = now + TTL
        user = f"{now + TTL}:{secrets.token_hex(12)}"
        password = base64.b64encode(hmac.digest(secret.encode(), user.encode(), hashlib.sha1)).decode()
        return web.json_response({"ticket": ticket, "host": turn_host, "username": user,
                                  "credential": password, "ttl": TTL}, headers=cors)

    async def forward(src, dst):
        async for message in src:
            if message.type != WSMsgType.TEXT:
                return
            await dst.send_str(message.data)

    async def tracker(req):
        if req.headers.get("Origin") != origin:
            raise web.HTTPForbidden()
        ticket = req.match_info["ticket"]
        expiry = tickets.pop(ticket, 0)
        if expiry <= time.time():
            raise web.HTTPForbidden()
        active.add(ticket)
        ws = web.WebSocketResponse(max_msg_size=262144, heartbeat=25, compress=False)
        tasks = []
        try:
            await ws.prepare(req)
            async with asyncio.timeout(expiry - time.time()), ClientSession() as session:
                async with session.ws_connect(UPSTREAM, max_msg_size=262144, heartbeat=25) as peer:
                    tasks = [asyncio.create_task(forward(ws, peer)), asyncio.create_task(forward(peer, ws))]
                    await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        except Exception:
            # URLs contain single-use tickets. Never log request context.
            pass
        finally:
            active.discard(ticket)
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            await ws.close()
        return ws

    app = web.Application(client_max_size=1024)
    app.router.add_options("/session", session)
    app.router.add_post("/session", session)
    app.router.add_get("/tracker/{ticket}", tracker)
    return app


if __name__ == "__main__":
    app = create_app(*(os.environ[k] for k in ("TIDE_ORIGIN", "TIDE_TOKEN", "TURN_SECRET", "TURN_HOST")))
    web.run_app(app, host="127.0.0.1", port=8787, access_log=None)
