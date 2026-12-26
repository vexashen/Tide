# Tide

A touch-friendly WebTorrent client for iPad Safari. The entire app runs in the browser from a single HTML file. No build step or download server is required.

## Use on iPad

1. Open the published site in Safari. To install it, choose **Share → Add to Home Screen**.
2. Paste a v1 magnet link and tap **Add**, or choose **Open .torrent** and select a file from Files.
3. Keep Tide open. Tap **Save** for each completed file and check Safari’s Downloads folder in Files.
4. Tap **Remove** to stop sharing and release temporary data.

Reloading or closing Tide loses unsaved transfers. Large files can exceed browser memory, especially during export. Start with a small download.

## Publish on GitHub Pages

Commit index.html and .nojekyll at the repository root on main. In **Settings → Pages**, choose **Deploy from a branch**, select **main** and **/ (root)**, then save. Open the URL shown under Pages once deployment completes.

The expected project URL is https://vexashen.github.io/Tide/. Treat the page as public unless access controls are configured. Never commit private torrents or credentials.

## Connectivity and privacy

Browser peers use WebRTC. A torrent with only traditional TCP or UDP peers can stall even when a tracker reports seeders. Use a torrent with WebRTC peers or a compatible HTTPS web seed that permits cross-origin requests. If a magnet stalls while fetching metadata, try its original .torrent file.

Transfers run on your device. Trackers, peers and web seeds may see your IP address and torrent identifiers. Tide uses public WebSocket trackers for public torrents and shares pieces while connected, including after completion. Only transfer material you have permission to share.

## Development

Run `python3 -m http.server 8000` from this folder and open http://localhost:8000/ on the same computer. The UI and transfer logic are in index.html. The first module embeds [WebTorrent 2.5.19](https://github.com/webtorrent/webtorrent/tree/v2.5.19) with its MIT notice. The second module handles the interface.

To smoke-test, add a small authorized torrent with a browser-compatible web seed, save the completed file, compare it with the original, then remove the transfer.
