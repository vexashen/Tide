import base64
import hashlib
import re
import unittest
from pathlib import Path
from aiohttp.test_utils import TestClient, TestServer
from personal import build


class PersonalTest(unittest.IsolatedAsyncioTestCase):
    async def test_locked_page(self):
        host = "tide.example"
        source = Path(__file__).resolve().parents[1] / "index.html"
        app = build(host, "a"*40, "b"*40, source)
        async with TestClient(TestServer(app)) as client:
            response = await client.get("/", headers={"Host": host})
            html = await response.text()
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers['Cache-Control'], 'no-store')
            self.assertIn("connect-src https://tide.example wss://tide.example;", html)
            self.assertIn("if(!route||!restricted||!peer)", html)
            self.assertIn("switchMode(value){if(!value)return;", html)
            self.assertNotIn("a"*40, html)
            self.assertNotIn("b"*40, html)
            for block in re.findall('<script type=module>(.*?)</script>', html, re.S):
                self.assertIn(base64.b64encode(hashlib.sha256(block.encode()).digest()).decode(), html)
            for path in ("/access-key", "/gateway.env", "/server.py"):
                self.assertEqual((await client.get(path)).status, 404)
