"""TLS entry point for the dedicated single-origin edition."""
import base64
import hashlib
import re
import os
import ssl
from pathlib import Path
from aiohttp import web
from server import create_app

def build(host, token, secret, source):
    origin = "https://" + host
    app = create_app(origin, token, secret, host)
    html = source.read_text(encoding="utf-8")
    html = re.sub(r'<details><summary>Privacy and connections</summary>.*?</details>', '<details><summary>Privacy and connections</summary>Direct mode is unavailable here. The personal gateway sees your IP and torrent ID. Peers and the tracker can identify the relay. Tide blocks file uploads and uses temporary credentials. This does not guarantee anonymity. Only use trusted public torrents.</details>', html)
    replacements = [
        ('connect-src https: wss:', f'connect-src {origin} wss://{host}'),
        ('<div class=tabs>', '<div hidden>'),
        ('Relay only · Setup required', 'Relay only · Direct disabled'),
        ('<details id=settings>', '<details open id=settings>'),
        ('Set up a personal relay', 'Unlock personal relay'),
        ('type=url id=gateway', f'type=url id=gateway readonly value="{origin}"'),
        ('Tide <small class=version>2.0 beta', 'Tide <small class=version>Personal'),
        ('Enter only a Tide gateway key.', 'Enter your personal access key.'),
    ]
    for before, after in replacements:
        if html.count(before) != 1:
            raise ValueError(f'Client template mismatch for {before}')
        html = html.replace(before, after)
    # Keep defense in depth independent of the hidden mode controls.
    old = "function switchMode(value){"
    if html.count(old) != 1:
        raise ValueError("Missing mode guard")
    html = html.replace(old, old + "if(!value)return;")
    html = html.replace("Set up your gateway, or explicitly select Direct to use the previous connection options.", "Enter your personal access key first.")
    html = html.replace("if(restricted!==!!route)", "if(!route||!restricted||!peer)")
    scripts = re.findall('<script type=module>(.*?)</script>', html, re.S)
    if len(scripts) != 2 or 'if(!route||!restricted||!peer)' not in html:
        raise ValueError('Missing relay guard')
    hashes = ' '.join("'sha256-" + base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() + "'" for s in scripts)
    html = re.sub('script-src [^;]+;', 'script-src ' + hashes + ';', html)
    headers = {
        'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer',
        'Content-Security-Policy': "frame-ancestors 'none'; base-uri 'none'; object-src 'none'",
        'X-Content-Type-Options': 'nosniff', 'X-Frame-Options': 'DENY',
        'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
        'Strict-Transport-Security': 'max-age=2592000',
    }
    async def index(req):
        if req.host.split(':')[0] != host:
            raise web.HTTPForbidden()
        return web.Response(text=html, content_type='text/html', headers=headers)
    app.router.add_get('/', index)
    return app

if __name__ == '__main__':
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.minimum_version = ssl.TLSVersion.TLSv1_2
    tls.load_cert_chain('/etc/tide/fullchain.pem', '/etc/tide/privkey.pem')
    app = build(os.environ['TURN_HOST'], os.environ['TIDE_TOKEN'], os.environ['TURN_SECRET'],
                Path('/opt/tide/index.html'))
    web.run_app(app, host='0.0.0.0', port=443, ssl_context=tls, access_log=None)
