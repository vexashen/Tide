# Personal Tide relay · experimental

For the bundled single-server installation see [Tide Personal deployment](DEPLOY.md). The manual instructions below describe an alternative standalone gateway.

This is a self-hosted gateway for one trusted operator. It does not provide anonymity. There is no shared service or key built into Tide. GitHub Pages serves the client only.

## Traffic and trust

1. Tide sends a bearer key to your HTTPS gateway. The gateway issues a single-use tracker ticket and a temporary TURN username and password. Each session lasts up to 30 minutes. Use a fresh session after an interruption.
2. Tide tests a TURN allocation over TLS and requires relay-only ICE for each peer. It sends signaling to your WSS gateway, which opens a separate connection to tracker.openwebtorrent.com. The destination is fixed in server.py. Only use public torrents with this tracker.
3. Peer traffic goes through coturn. The gateway can observe IPs, torrent IDs and signaling. The tracker sees the gateway and relay addresses and torrent ID. Your operator and infrastructure providers can correlate activity. Hosting both processes on your iPad's home network may expose the same public IP.

## Setup for a private pilot

Use a separate server with a public IPv4 address, trusted TLS certificates and DNS for the gateway and TURN host. Budget for relay bandwidth. Never use an open, unauthenticated relay.

1. Install a supported [coturn](https://github.com/coturn/coturn) release. Configure a TLS listener on 5349, realm, certificate chain and private key. Set use-auth-secret and a strong static-auth-secret matching TURN_SECRET below. Disable plain client listeners, TCP peer relaying, multicast and loopback peers. Allow outbound UDP to public peers only. Block private, link-local, metadata-service, reserved and internal ranges including IPv6 at the firewall. Limit relay ports, allocations and bandwidth. Open the selected UDP relay range for peer traffic. The gateway itself needs outbound HTTPS/WSS.
2. Use Python 3.11+ and a dedicated unprivileged account. In this directory run the following.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install 'aiohttp>=3.14.5,<4'
python -m unittest -v
```

3. Set these environment variables using a protected service configuration outside the repository. Generate each secret separately with `openssl rand -hex 32`. Never commit credentials or paste them into chat.

| Variable | Value |
|---|---|
| TIDE_ORIGIN | Exact client origin, e.g. https://vexashen.github.io without a path. Prefer a dedicated origin because other projects on the same origin share its trust boundary. |
| TIDE_TOKEN | Random personal gateway access key. Only this key goes into Tide. |
| TURN_SECRET | Separate random coturn shared secret. Keep it server-side. |
| TURN_HOST | DNS hostname matching the TURN certificate, without scheme or port. |

4. Run `python server.py`. Use a single process because tickets live in memory. Put a TLS reverse proxy in front of 127.0.0.1:8787 on a dedicated HTTPS hostname. Forward /session and /tracker/* including WebSocket upgrades and Origin. Disable caching and access logs, redact paths and Authorization from diagnostics, rate-limit requests and restrict access. Do the same log review for coturn and your provider. The gateway disables aiohttp access logging but cannot guarantee zero logs elsewhere.
5. In Tide choose **Relay only → Set up a personal relay**. Enter the gateway HTTPS origin and TIDE_TOKEN. Tap **Check relay**. This tests TURN allocation only and reserves a ticket. At most six active or outstanding tickets are permitted. Restarting clears tickets but previously issued TURN credentials may still work until expiry.

## Verify before relying on it

Use a small public torrent you control. Check from an independent peer and tracker that only the server addresses appear. Confirm the selected local ICE candidate is relay, block TURN, then disconnect the gateway and verify no direct connection appears. Test on each target Safari release. The included local tests check gateway authorization, single-use tickets and bidirectional forwarding with an echo server. They do not prove external reachability or anonymity.
