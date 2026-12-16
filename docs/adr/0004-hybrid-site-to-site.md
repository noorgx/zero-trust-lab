# 4. Office to AWS over site-to-site WireGuard, least privilege both ways

Date: 2026-12-16 · Status: accepted

## Decision
- One WireGuard tunnel between the office firewall and a gateway in the AWS VPC (EC2 with source/destination check off, key generated on the instance, public key in SSM).
- Allowed flows only: office servers to the internal API on 8443; AWS to office Git on 3000. Both ends enforce it (office nftables, AWS gateway nftables and the API's security group).
- The AWS private subnets have no internet route; AWS services through VPC endpoints; VPC flow logs to CloudWatch for the same log pipeline.

## Options considered
- AWS Site-to-Site VPN (IPsec): managed, but about $36 a month per connection plus data, and IPsec on the office side.
- Tailscale for site-to-site: simpler keys, but one more control plane in the data path for server traffic.
