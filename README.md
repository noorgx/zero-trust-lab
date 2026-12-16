# Zero trust network and secure remote access

Showcase lab. The office, its people and its data are fictional; everything runs locally in containers, and the AWS side is Terraform.

![Network zones](docs/diagrams/2-network-zones.png)

Turns a flat office network with a shared VPN into zero trust:

- **Segmentation**: 7 zones, default deny between them, every drop logged
- **SSO + MFA**: Keycloak with TOTP for everyone
- **Per-app access**: Pomerium identity-aware proxy; apps also verify the signed identity themselves
- **Remote access**: Headscale tailnet with per-user and per-device rules, replacing the shared WireGuard file
- **Hybrid**: site-to-site WireGuard to an AWS VPC, least privilege both ways
- **Monitoring**: Wazuh rules for drops, scans and attempts on sensitive zones; Loki and Grafana

The same pentest runs against both networks.

## Before and after: the pentest

Same tools, same scope (the lab's 18 addresses plus the attacker's subnet), same two positions: a compromised office desk, and a remote laptop.

| Vantage point | Hosts answering | Open services | Default credentials that worked | Sensitive services reachable |
|---|---|---|---|---|
| Office desk, **before** | 4 | 5 | payroll `admin:admin`, database `payroll:payroll` | database, payroll, admin panel, Git SSH |
| Remote via old VPN, **before** | 4 | 5 | payroll `admin:admin`, database `payroll:payroll` | database, payroll, admin panel, Git SSH |
| Office desk, **after** | 1 | 1 (the proxy) | none | none |
| Remote tailnet device, **after** | 0 | 0 | none | none |

The after-scans set off detection: Wazuh raised 364 scan alerts (20+ blocked connections from one source in 60 s), 1,953 alerts for the management zone and 394 for the database zone. All of them appear in Grafana.

![Grafana](docs/screenshots/06-grafana-zero-trust.png)

## Checks (after)

| Check | Result |
|---|---|
| Identity, browser-style through proxy and IdP | **10 of 10** |
| Network and device policy | **13 of 13** |
| Firewall policy `nft -c`, Headscale `policy check`, Terraform `validate` | pass |

Identity checks:
- no session means a redirect to SSO
- password and TOTP are both required, and a wrong code gets nothing
- engineers reach Git but get 403 on payroll
- finance reads payroll, and the app verified the token itself
- only IT admins reach Grafana
- app servers, the database and the IdP admin are unreachable from desks

Network and device checks:
- office servers reach the AWS API over the tunnel, and nothing comes back
- guest Wi-Fi is isolated
- Alice's laptop reaches Git and not payroll
- Bob's own laptop reaches nothing
- the managed finance laptop reaches payroll's port but gets 401 without an identity
- a forged unsigned token gets 401

## What testing found

- **Docker internal networks drop routed traffic** before it reaches the router, so zone networks are plain bridges with Docker NAT turned off. The only way out of a zone is the firewall.
- **nmap's `pgsql-brute` doesn't speak SCRAM-SHA-256** (the Postgres 14+ default), so it reported "no default credentials" while `payroll:payroll` worked. The pentest uses a SCRAM-capable checker.
- **Pomerium publishes no signing keys** without `signing_key`, so apps could not verify identity. Payroll now fails closed (503) instead of crashing when the keys are unavailable.
- **Python 3.13 rejects a CA without key usage extensions.** The lab CA now carries them.

## Screens

| | |
|---|---|
| ![SSO](docs/screenshots/01-sso-login.png) Keycloak sign-in through the proxy | ![MFA](docs/screenshots/02-mfa-totp.png) TOTP required |
| ![Git](docs/screenshots/03-gitea-after-sso.png) Git after SSO (engineering) | ![403](docs/screenshots/04-payroll-denied-engineering.png) Payroll denied to engineering |
| ![Payroll](docs/screenshots/05-payroll-finance.png) Payroll for finance: the app verified `bob@zt.lab` | ![Grafana](docs/screenshots/06-grafana-zero-trust.png) Drops, alerts, top sources |

Screens are taken by headless Chromium inside the users zone (`scripts/screenshots.sh`).

## Architecture

| | |
|---|---|
| ![Context](docs/diagrams/1-context.png) | ![Zones](docs/diagrams/2-network-zones.png) |
| ![Deployment](docs/diagrams/3-deployment.png) | ![Data flow](docs/diagrams/4-data-flow.png) |
| ![Sequence](docs/diagrams/5-sequence.png) | ![Use cases](docs/diagrams/6-use-cases.png) |
| ![Repository](docs/diagrams/7-repository.png) | ![Policy model](docs/diagrams/8-policy-model.png) |
| ![State machines](docs/diagrams/9-state-machines.png) | |

Decisions: `docs/adr/` (zones and default deny, identity-aware proxy, Headscale remote access, hybrid site-to-site).

## Run it

Needs Docker.

```bash
docker run --rm -v "$PWD/certs:/c" -w /c alpine:3.22 sh make.sh   # lab CA, server cert, signing key, WireGuard keys
docker compose -f compose.before.yaml up -d --build                 # flat network + shared VPN
docker compose -f compose.before.yaml exec attacker sh /pentest/scan.sh before-office
docker compose -f compose.before.yaml down
bash scripts/up-after.sh                                            # zones, IdP, proxy, tailnet, tunnel, logs
bash scripts/checks-after.sh && bash scripts/identity.sh
docker compose -f compose.after.yaml exec attacker sh /pentest/scan.sh after-office
python pentest/report.py                                            # pentest/results/findings.md
```

Grafana: http://127.0.0.1:3399. Lab-only passwords live in `keycloak/zt-realm.json`; they work only inside the lab.

## Production mapping

| Lab | Production |
|---|---|
| nftables router container | OPNsense or pfSense on the office edge; the same zone rules |
| Docker networks | VLANs on a managed switch, one per zone |
| Keycloak dev mode | Keycloak (HA, Postgres) or Authentik; TOTP or WebAuthn |
| Pomerium, Headscale | same, with real certificates and DNS |
| aws-gw container | EC2 gateway from `deploy/terraform` |

## Cost (AWS side, eu-west-1, list prices)

| Item | Per month |
|---|---|
| 6 interface VPC endpoints x 2 AZ | about $96 |
| Fargate API, 2 x 0.25 vCPU | about $18 |
| EC2 t4g.small gateway + Elastic IP | about $16 |
| Flow logs, CloudWatch | about $5 |
| **Total** | **about $135** |

Office side: an OPNsense box (one-time hardware) and a managed switch.

## Limits

- OPNsense and pfSense are replaced by an nftables container: same rules, but not the same product.
- Not deployed to AWS: Terraform validates; `apply` needs an account.
- CI is committed but has not run (GitHub Actions billing).
