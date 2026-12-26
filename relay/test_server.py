import unittest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from aiohttp.client_exceptions import WSServerHandshakeError
import server


class GatewayTest(unittest.IsolatedAsyncioTestCase):
    async def test_access_and_forwarding(self):
        async def echo(request):
            socket = web.WebSocketResponse()
            await socket.prepare(request)
            async for msg in socket:
                await socket.send_str(msg.data)
            return socket

        upstream = web.Application()
        upstream.router.add_get("/", echo)
        async with TestServer(upstream) as target:
            original = server.UPSTREAM
            self.addCleanup(setattr, server, "UPSTREAM", original)
            server.UPSTREAM = str(target.make_url("/").with_scheme("ws"))
            origin = "https://tide.example"
            key = "a" * 40
            app = server.create_app(origin, key, "b" * 40, "turn.example")
            async with TestClient(TestServer(app)) as client:
                headers = {"Origin": origin}
                self.assertEqual((await client.post("/session")).status, 403)
                self.assertEqual((await client.post("/session", headers=headers)).status, 401)
                self.assertEqual((await client.options("/session", headers=headers)).status, 200)
                response = await client.post("/session", headers={**headers, "Authorization": "Bearer " + key})
                session = await response.json()
                self.assertEqual(response.headers["Cache-Control"], "no-store")
                self.assertEqual(session["host"], "turn.example")
                path = "/tracker/" + session["ticket"]
                async with client.ws_connect(path, headers=headers) as ws:
                    await ws.send_str("hello")
                    self.assertEqual(await ws.receive_str(timeout=3), "hello")
                    with self.assertRaises(WSServerHandshakeError):
                        await client.ws_connect(path, headers=headers)
