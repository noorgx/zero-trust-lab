#!/bin/sh
# Rename interfaces to zone names by their address, bring up WireGuard to AWS, load the policy,
# start ulogd2 (drops -> syslog -> Wazuh at 10.10.99.20).
set -e
for pair in 10.10.10.254:users 10.10.20.254:servers 10.10.21.254:data 10.10.30.254:guest 10.10.50.254:dmz 10.10.99.254:mgmt 198.18.0.10:wan; do
  addr=${pair%%:*}; zone=${pair#*:}
  dev=$(ip -o -4 addr show | awk -v a="$addr" '$4 ~ "^"a"/" {print $2}')
  [ -n "$dev" ] && [ "$dev" != "$zone" ] && ip link set "$dev" down && ip link set "$dev" name "$zone" && ip link set "$zone" up
done
# ip_forward is set by compose (sysctls); /proc is read-only here.
# Internet for the lab goes out via the wan network's Docker gateway.
ip route replace default via 198.18.0.1 dev wan
if [ -f /wg/office.key ]; then
  ip link add wg0 type wireguard
  wg set wg0 listen-port 51820 private-key /wg/office.key peer "$(cat /wg/aws.pub)" endpoint 198.18.0.20:51820 allowed-ips 10.20.10.0/24,10.99.0.2/32 persistent-keepalive 25
  ip addr add 10.99.0.1/24 dev wg0
  ip link set wg0 up
  ip route replace 10.20.10.0/24 dev wg0
fi
nft -f /etc/nftables/policy.nft
# syslog to Wazuh
syslogd -n -R 10.10.99.20:514 -L &
ulogd -d
echo "router up: $(nft list ruleset | grep -c accept) allow rules"
# Drops reach stdout (docker logs -> Loki) through syslogd's local copy.
touch /var/log/messages
exec tail -F /var/log/messages
