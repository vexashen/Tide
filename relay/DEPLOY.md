# Tide Personal · Debian 13 pilot

This package hosts a relay-only edition of Tide, the signaling gateway and coturn on one dedicated server. The personal edition has no direct mode. It is designed to replace your home IP with your VPS IP in peer and tracker connections. **This is not anonymity.** A dedicated IP can identify one customer across downloads. The operator, VPS provider, DNS provider and network observers may correlate activity. Your server can see your IP and torrent identifiers. The TLS certificate exposes the domain in public transparency logs.

## 1. Prepare a server

- Use a fresh Debian 13 VPS with systemd, root or sudo access and one directly assigned public IPv4. NAT-only hosting, a home server and GitHub Pages cannot run this installer. Check the provider's P2P terms and bandwidth charges. Set spending alerts.
- Point one DNS A record, for example tide.example.org, at the VPS. No CDN proxy, extra A records or AAAA records. Use a dedicated hostname.
- In the provider firewall keep your existing SSH access. Allow inbound TCP 80 for certificate validation and renewal, TCP 443 for Tide, TCP 5349 for TURN over TLS and UDP 49160–49259 for relayed packets. Permit outbound DNS, HTTPS, WebSockets and public UDP. Block egress to private, link-local, metadata and provider-internal destinations. The installer does not change firewall rules.
- Use only a server you control. Do not run this on a server with existing sites or coturn. Review relay/install.sh before running it. It installs Debian packages, masks the distribution's default coturn service, creates a group, installs two services and sets up Certbot renewal. No purchase or certificate request has been made for you.

## 2. Install

On the VPS, unpack the ZIP and change to the directory containing index.html. Alternatively, get the repository using the commands below. Replace tide.example.org with your hostname.

```bash
sudo apt-get update
sudo apt-get install -y git
git clone https://github.com/vexashen/Tide.git
cd Tide
sudo bash relay/install.sh tide.example.org
```

Answer Certbot's certificate prompts yourself. The installer validates DNS, checks the application, creates separate secrets and tests the two TLS listeners. If it stops, review the first error before retrying. It refuses to overwrite an existing deployment. Use a clean server snapshot for another attempt.

## 3. Connect the iPad

1. View the key privately in your SSH terminal with `sudo cat /etc/tide/access-key`. Store it in your password manager. Never share it, put it in a URL or enter it on GitHub Pages.
2. Open **your own** https://tide.example.org/ address in Safari. Confirm the hostname and a valid certificate. Add it to the Home Screen, then open the installed app.
3. Enter the key and tap **Check relay**. This verifies a TURN allocation only. If it fails, leave transfers stopped. The check reserves a session. Six outstanding sessions are allowed and expire after 30 minutes.
4. Test with a small, authorized public torrent with WebRTC peers. The client ignores supplied trackers and web seeds. It uses tracker.openwebtorrent.com through the gateway. Never add private magnets. Availability depends on this third-party tracker and compatible peers. Save to Files before leaving the app.

## 4. Verify and maintain

- Before relying on the relay, test from a second network with a peer and tracker you control. Verify that only the server addresses appear. Remove access to TURN and the gateway in turn and check that transfers fail without a direct connection. Do not assume a checkmark proves anonymity.
- Service status: `sudo systemctl status tide-web tide-turn certbot.timer`. Check certificate renewal with `sudo certbot renew --dry-run`. Renewal restarts the services and interrupts downloads. Keep Debian security updates current. Review provider logging and bandwidth regularly.
- Stop the relay with `sudo systemctl disable --now tide-web tide-turn`. Already saved files stay on the iPad. To start again use `sudo systemctl enable --now tide-turn tide-web`.
- Secrets live under /etc/tide. If a key leaks, stop both services. Generate a new 64-character hexadecimal key with `openssl rand -hex 32` and replace both /etc/tide/access-key and TIDE_TOKEN in /etc/tide/gateway.env, preserving root-only permissions. Rotate TURN_SECRET and static-auth-secret in /etc/tide/turn.conf together to invalidate issued TURN passwords. Restart both services.
- The server copy in /opt/tide does not auto-update when GitHub changes. Back up your server securely before upgrades.

## Test coverage

The gateway tests cover authorization, ticket replay, forwarding and the restricted page. A separate local Chromium test used a loopback-only test configuration and a temporary certificate with coturn. Two WebRTC connections exchanged 16,000 verified bytes over relay candidates. No public VPS, live swarm, external IP observation, real certificate issuance or physical iPad was tested.
