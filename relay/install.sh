#!/usr/bin/env bash
# For a new, dedicated Debian 13 server. Review before running as root.
set -euo pipefail
cd "$(dirname "$0")"
die(){ echo "$*" >&2; exit 1; }
[[ $EUID == 0 ]] || die 'Run with sudo.'
. /etc/os-release
[[ $ID == debian && $VERSION_ID == 13 && -d /run/systemd/system ]] || die 'Requires Debian 13 with systemd.'
host=${1:-}
[[ $host =~ ^([a-z0-9][a-z0-9-]*\.)+[a-z]{2,}$ ]] || die 'Usage: sudo bash relay/install.sh tide.example.org'
for f in ../index.html personal.py server.py turn.conf.in test_server.py; do [[ -s $f ]] || die "Missing $f"; done
for path in /opt/tide /etc/tide /etc/systemd/system/tide*.service /etc/letsencrypt/live/"$host" /etc/letsencrypt/renewal-hooks/deploy/tide; do
  [[ ! -e $path ]] || die "Already exists: $path. Stop and inspect before continuing."
done
if dpkg-query -W -f='${Status}' coturn 2>/dev/null | grep -q 'ok installed'; then die 'Existing coturn installation. Use a fresh VPS.'; fi
apt-get update
apt-get install -y --no-install-recommends ca-certificates python3 python3-aiohttp openssl certbot iproute2 curl
[[ -z $(ss -H -ltn 'sport = :443 or sport = :80 or sport = :5349') ]] || die 'Port 80, 443 or 5349 in use.'
ip=$(python3 - "$host" <<'PY'
import ipaddress,socket,sys
entries=socket.getaddrinfo(sys.argv[1],443,type=socket.SOCK_STREAM)
ips={ipaddress.ip_address(e[4][0]) for e in entries}
if len(ips)!=1 or not all(i.version==4 and i.is_global and not i.is_multicast for i in ips):
    sys.exit('Use a single public A record without AAAA or CDN proxy.')
print(ips.pop())
PY
)
ip -o -4 addr show | awk '{split($4,a,"/");print a[1]}' | grep -Fxq "$ip" || die 'DNS must point to a public IPv4 assigned directly to the VPS.'
/usr/bin/python3 -m unittest -v test_server test_personal
/usr/bin/python3 - <<'PY'
from personal import build, Path
build('tide.example','x'*40,'y'*40,Path('../index.html'))
PY
echo "Requesting a TLS certificate for $host. Review the certificate authority prompts."
certbot certonly --standalone --cert-name "$host" -d "$host"
systemctl mask coturn.service
apt-get install -y --no-install-recommends coturn
systemctl is-active --quiet coturn.service && die 'Unexpected default coturn service running.'
umask 077
getent group tide-private >/dev/null && die 'Group tide-private already exists.'
groupadd --system tide-private
install -d -m 0750 -g tide-private /etc/tide
install -d -m 0755 /opt/tide
install -m 0644 personal.py server.py ../index.html /opt/tide/
openssl rand -hex 32 > /etc/tide/access-key
secret=$(openssl rand -hex 32)
printf 'TURN_HOST=%s\nTURN_SECRET=%s\nTIDE_TOKEN=%s\n' "$host" "$secret" "$(cat /etc/tide/access-key)" >/etc/tide/gateway.env
while IFS= read -r line; do
  line=${line//@IP@/$ip}
  line=${line//@HOST@/$host}
  printf '%s\n' "${line//@SECRET@/$secret}"
done <turn.conf.in >/etc/tide/turn.conf
unset secret
chgrp tide-private /etc/tide/turn.conf
chmod 0640 /etc/tide/turn.conf
hook=/etc/letsencrypt/renewal-hooks/deploy/tide
mkdir -p "$(dirname "$hook")"
cat > "$hook" <<'HOOK'
#!/bin/sh
set -eu
host=$(sed -n 's/^TURN_HOST=//p' /etc/tide/gateway.env)
[ "$RENEWED_LINEAGE" = "/etc/letsencrypt/live/$host" ] || exit 0
for f in fullchain.pem privkey.pem; do
  install -m 0640 -g tide-private "$RENEWED_LINEAGE/$f" "/etc/tide/$f.new"
  mv "/etc/tide/$f.new" "/etc/tide/$f"
done
if systemctl is-active --quiet tide-web.service; then
  systemctl restart tide-turn.service tide-web.service
fi
HOOK
chmod 0700 "$hook"
RENEWED_LINEAGE=/etc/letsencrypt/live/"$host" "$hook"
for service in tide-web tide-turn; do
  unit=/etc/systemd/system/$service.service
  cat > "$unit" <<'UNIT'
[Unit]
After=network-online.target
Wants=network-online.target
[Service]
DynamicUser=yes
SupplementaryGroups=tide-private
WorkingDirectory=/opt/tide
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
RestrictSUIDSGID=yes
ProtectKernelTunables=yes
ProtectControlGroups=yes
UMask=0077
LimitCORE=0
Restart=on-failure
RestartSec=5
UNIT
  if [[ $service == tide-web ]]; then
    cat >> "$unit" <<'WEB'
AmbientCapabilities=CAP_NET_BIND_SERVICE
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
EnvironmentFile=/etc/tide/gateway.env
ExecStart=/usr/bin/python3 -B /opt/tide/personal.py
WEB
  else
    cat >> "$unit" <<'TURN'
RuntimeDirectory=tide-turn
RestrictAddressFamilies=AF_INET AF_UNIX AF_NETLINK
CapabilityBoundingSet=
ExecStart=/usr/bin/turnserver -c /etc/tide/turn.conf
TURN
  fi
  printf '\n[Install]\nWantedBy=multi-user.target\n' >> "$unit"
  chmod 0644 "$unit"
done
systemctl daemon-reload
systemctl enable --now certbot.timer tide-turn.service tide-web.service
curl --noproxy '*' --retry 5 --retry-connrefused --retry-delay 2 -fsS "https://$host/" -o /dev/null
timeout 10 openssl s_client -connect "$host:5349" -servername "$host" -verify_hostname "$host" -verify_return_error </dev/null >/dev/null
echo "Open https://$host/ in Safari. View your key privately with sudo cat /etc/tide/access-key"
echo 'Tap Check relay before use. A successful installation does not guarantee anonymity.'
