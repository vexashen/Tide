# Tide 2.0 beta

**[Deploy Tide Personal on a dedicated Debian 13 VPS](relay/DEPLOY.md)** · Includes a relay-only client, TLS setup and a private access key. The server and domain are supplied by you.

A touch-friendly WebTorrent client for iPad Safari. [Open Tide](https://vexashen.github.io/Tide/). The browser client is one HTML file with no build step.

**Relay only is the default.** It blocks transfers until a [personal gateway and TURN server](relay/README.md) are configured. No shared relay is supplied. Choose **Direct** and accept the IP warning to use Tide without a server. This beta does not guarantee anonymity.

## Use on iPad

1. Open the published site in Safari. To install it, choose **Share → Add to Home Screen**.
2. Configure a relay or opt into Direct. Paste a v1 magnet link and tap **Review**, or choose **Open .torrent** and select a file from Files.
3. In relay mode, confirm **Start through relay** for a public torrent. In Direct mode, choose **Use HTTPS** when available, or **Allow peers** if you accept the IP exposure. Cancel to leave without contacting the transfer sources.
4. Keep Tide open. Tap **Save** for each completed file and check Safari’s Downloads folder in Files.
5. Tap **Remove** to release temporary data, or **Clear all** to discard all transfers.

Reloading or closing Tide loses unsaved transfers. Large files can exceed browser memory, especially during export. Start with a small download.

## Publish on GitHub Pages

Commit index.html and .nojekyll at the repository root on main. In **Settings → Pages**, choose **Deploy from a branch**, select **main** and **/ (root)**, then save. Open the URL shown under Pages once deployment completes.

The expected project URL is https://vexashen.github.io/Tide/. Treat the page as public unless access controls are configured. Never commit private torrents or credentials.

## Connectivity and privacy

Browser peers use WebRTC. A torrent with only traditional TCP or UDP peers can stall even when a tracker reports seeders. Use a torrent with WebRTC peers or a compatible HTTPS web seed that permits cross-origin requests. If a magnet stalls while fetching metadata, try its original .torrent file.

## Privacy and security

Tide parses the input locally and waits for your choice before starting network discovery. In relay mode, a successful TURN check is required, the supplied trackers and web seeds are ignored, and peer connections require relay candidates. Closing the tracker gateway stops an active relay transfer. Your gateway can see your IP and torrent ID. A public tracker is involved, so never use a private magnet in this mode.

**Direct mode** exposes your IP. Its two options are listed below.

- **HTTPS** uses one web seed without connecting to trackers or WebRTC peers. The server sees your IP and requested URL. Requests omit credentials and reject redirects.
- **Allow peers** uses one WSS tracker and disables web seeds. Public torrents without a compatible tracker offer tracker.openwebtorrent.com as a fallback. Magnets may not identify private torrents, so use the original .torrent for private sources. The tracker sees your IP and info hash. Peers can see your IP. WebRTC may contact Google and Twilio STUN servers.
- Both modes use a new client per transfer and keep pieces in memory. Tide rejects incoming file and metadata requests and disconnects on completion. Protocol traffic still leaves your device. Download-only behavior can limit peer availability or conflict with tracker rules.
- Only use trusted sources and files you have permission to download. A matching torrent hash does not establish that a file is safe. The host can log visits. Clearing transfers does not erase browser history, remote logs or saved files.

Only HTTPS and WSS sources on standard ports with DNS names are offered. The page restricts script execution to hashed modules. When changing a module, regenerate its SHA-256 CSP hash. The embedded engine has local changes to reject uploads, keep pieces in memory, and restrict web seed requests. Reapply and test these changes before upgrading.

## Development

Run `python3 -m http.server 8000` from this folder and open http://localhost:8000/ on the same computer. The UI and transfer logic are in index.html. The first module embeds [WebTorrent 2.5.19](https://github.com/webtorrent/webtorrent/tree/v2.5.19) with its MIT notice. The second module handles the interface.

To smoke-test, select Direct and add a small authorized torrent with a browser-compatible web seed, save the completed file, compare it with the original, then remove the transfer.
