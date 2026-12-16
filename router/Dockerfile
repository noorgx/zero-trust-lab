# The office firewall: nftables between zones, WireGuard to the AWS site, ulogd2 shipping drops to
# Wazuh as syslog. Stand-in for OPNsense/pfSense in this container lab; the rules are the same
# zone policy (see router/policy.nft).
FROM alpine:3.22
RUN apk add --no-cache nftables wireguard-tools iproute2 ulogd ulogd-json busybox-extras tcpdump bind-tools
COPY policy.nft /etc/nftables/policy.nft
COPY ulogd.conf /etc/ulogd.conf
COPY start.sh /start.sh
RUN chmod +x /start.sh
CMD ["/start.sh"]
