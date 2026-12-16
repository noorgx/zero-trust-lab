# 1. Zones with default deny between them

Date: 2026-12-16 · Status: accepted

## Context
The old office is one flat subnet: every laptop can open the payroll database, the admin panels and every server's SSH. One phished laptop is a path to everything.

## Decision
Seven zones (VLANs in the office, Docker networks in the lab), one firewall between them, default drop:

| Zone | Subnet | May reach |
|---|---|---|
| users | 10.10.10.0/24 | the proxy (443), the internet (80/443) |
| guest | 10.10.30.0/24 | the internet only |
| dmz | 10.10.50.0/24 | app ports on named servers (proxy, remote-access connector) |
| servers | 10.10.20.0/24 | the AWS API over the tunnel (8443), the proxy's JWKS |
| data | 10.10.21.0/24 | nothing; only payroll may reach the database (5432) |
| mgmt | 10.10.99.0/24 | everything (admins); everyone may send logs here |
| aws (site 2) | 10.20.10.0/24 | office Git (3000) over the tunnel |

Every drop is logged (nftables NFLOG, ulogd2, syslog) and analyzed by Wazuh.

## Options considered
- OPNsense or pfSense (as in production): proven, GUI, but full VMs. The lab uses a Linux router container with the same rule model in `router/policy.nft`, so the policy is code and reviewable.
- Host firewalls only: no single place to read the policy, and a compromised host turns its own off.

## Consequences
- The database has exactly one allowed client. The pentest from a user desk finds 1 open service (the proxy) instead of 5.
