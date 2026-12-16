#!/bin/sh
# AWS side of the site-to-site tunnel (an EC2 instance in deploy/terraform). Routes the office
# server zone over WireGuard and forwards only to the internal API.
set -e
dev_aws=$(ip -o -4 addr show | awk '$4 ~ /^10\.20\.10\.254\// {print $2}')
# ip_forward is set by compose (sysctls); /proc is read-only here.
ip link add wg0 type wireguard
wg set wg0 listen-port 51820 private-key /wg/aws.key peer "$(cat /wg/office.pub)" endpoint 198.18.0.10:51820 allowed-ips 10.10.20.0/24,10.99.0.1/32 persistent-keepalive 25
ip addr add 10.99.0.2/24 dev wg0
ip link set wg0 up
ip route replace 10.10.20.0/24 dev wg0
nft -f - <<NFT
table inet aws {
  chain forward {
    type filter hook forward priority filter; policy drop;
    ct state established,related accept
    iifname "wg0" ip saddr 10.10.20.0/24 ip daddr 10.20.10.10 tcp dport 8443 accept
    oifname "wg0" ip saddr 10.20.10.0/24 ip daddr 10.10.20.10 tcp dport 3000 accept
    log prefix "AWS-DROP " drop
  }
  chain post { type nat hook postrouting priority srcnat; oifname "$dev_aws" masquerade; }
}
NFT
echo "aws gateway up"
exec sleep infinity
