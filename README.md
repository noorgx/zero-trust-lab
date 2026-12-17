# Zero trust network and secure remote access: segmentation, SSO + MFA, tailnet

Showcase lab. The office, its people and its data are fictional; everything runs locally in containers, and the AWS side is Terraform. Turns a flat office network with a shared VPN into zero trust.

- **Segmentation**: 7 zones, default deny between them, every drop logged
- **SSO + MFA**: Keycloak with TOTP for everyone
- **Per-app access**: Pomerium identity-aware proxy; apps also verify the signed identity themselves
- **Remote access**: Headscale tailnet with per-user and per-device rules, replacing the shared WireGuard file
- **Hybrid**: site-to-site WireGuard to an AWS VPC, least privilege both ways
- **Monitoring**: Wazuh rules for drops, scans and attempts on sensitive zones; Loki and Grafana

The same pentest runs against both networks.

![Grafana](docs/screenshots/06-grafana-zero-trust.png)

## Results

Before and after: the pentest.

Same tools, same scope (the lab's 18 addresses plus the attacker's subnet), same two positions: a compromised office desk, and a remote laptop.

| Vantage point | Hosts answering | Open services | Default credentials that worked | Sensitive services reachable |
|---|---|---|---|---|
| Office desk, **before** | 4 | 5 | payroll `admin:admin`, database `payroll:payroll` | database, payroll, admin panel, Git SSH |
| Remote via old VPN, **before** | 4 | 5 | payroll `admin:admin`, database `payroll:payroll` | database, payroll, admin panel, Git SSH |
| Office desk, **after** | 1 | 1 (the proxy) | none | none |
| Remote tailnet device, **after** | 0 | 0 | none | none |

The after-scans set off detection: Wazuh raised 364 scan alerts (20+ blocked connections from one source in 60 s), 1,953 alerts for the management zone and 394 for the database zone. All of them appear in Grafana.

Checks (after):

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

## How it works

Production mapping:

| Lab | Production |
|---|---|
| nftables router container | OPNsense or pfSense on the office edge; the same zone rules |
| Docker networks | VLANs on a managed switch, one per zone |
| Keycloak dev mode | Keycloak (HA, Postgres) or Authentik; TOTP or WebAuthn |
| Pomerium, Headscale | same, with real certificates and DNS |
| aws-gw container | EC2 gateway from `deploy/terraform` |

## Screenshots

Screens are taken by headless Chromium inside the users zone (`scripts/screenshots.sh`).

<!-- gallery:screenshots:start -->
6 screenshots from local runs (showcase, not client data).

<table>
<tr><td width="50%" valign="top"><a href="docs/screenshots/01-sso-login.png"><img src="docs/screenshots/01-sso-login.png" alt="Keycloak sign-in through the proxy"></a><br><sub>Keycloak sign-in through the proxy</sub></td><td width="50%" valign="top"><a href="docs/screenshots/02-mfa-totp.png"><img src="docs/screenshots/02-mfa-totp.png" alt="TOTP required"></a><br><sub>TOTP required</sub></td></tr>
<tr><td width="50%" valign="top"><a href="docs/screenshots/03-gitea-after-sso.png"><img src="docs/screenshots/03-gitea-after-sso.png" alt="Git after SSO (engineering)"></a><br><sub>Git after SSO (engineering)</sub></td><td width="50%" valign="top"><a href="docs/screenshots/04-payroll-denied-engineering.png"><img src="docs/screenshots/04-payroll-denied-engineering.png" alt="Payroll denied to engineering"></a><br><sub>Payroll denied to engineering</sub></td></tr>
<tr><td width="50%" valign="top"><a href="docs/screenshots/05-payroll-finance.png"><img src="docs/screenshots/05-payroll-finance.png" alt="Payroll for finance: the app verified bob@zt.lab"></a><br><sub>Payroll for finance: the app verified bob@zt.lab</sub></td><td width="50%" valign="top"><a href="docs/screenshots/06-grafana-zero-trust.png"><img src="docs/screenshots/06-grafana-zero-trust.png" alt="Drops, alerts, top sources"></a><br><sub>Drops, alerts, top sources</sub></td></tr>
</table>
<!-- gallery:screenshots:end -->

## Architecture

<!-- gallery:architecture:start -->
Nine draw.io diagrams; source in `docs/diagrams/architecture.drawio`. Click for full size.

<table>
<tr><td width="33%" valign="top"><a href="docs/diagrams/1-context.png"><img src="docs/diagrams/1-context.png" alt="1. System context"></a><br><sub>1. System context</sub></td><td width="33%" valign="top"><a href="docs/diagrams/2-containers.png"><img src="docs/diagrams/2-containers.png" alt="2. Network zones"></a><br><sub>2. Network zones</sub></td><td width="33%" valign="top"><a href="docs/diagrams/3-deployment.png"><img src="docs/diagrams/3-deployment.png" alt="3. Deployment"></a><br><sub>3. Deployment</sub></td></tr>
<tr><td width="33%" valign="top"><a href="docs/diagrams/4-data-flow.png"><img src="docs/diagrams/4-data-flow.png" alt="4. Data flow"></a><br><sub>4. Data flow</sub></td><td width="33%" valign="top"><a href="docs/diagrams/5-sequence.png"><img src="docs/diagrams/5-sequence.png" alt="5. Sequence: access with MFA"></a><br><sub>5. Sequence: access with MFA</sub></td><td width="33%" valign="top"><a href="docs/diagrams/6-use-cases.png"><img src="docs/diagrams/6-use-cases.png" alt="6. Use cases"></a><br><sub>6. Use cases</sub></td></tr>
<tr><td width="33%" valign="top"><a href="docs/diagrams/7-modules.png"><img src="docs/diagrams/7-modules.png" alt="7. Repository"></a><br><sub>7. Repository</sub></td><td width="33%" valign="top"><a href="docs/diagrams/8-data-model.png"><img src="docs/diagrams/8-data-model.png" alt="8. Policy model"></a><br><sub>8. Policy model</sub></td><td width="33%" valign="top"><a href="docs/diagrams/9-state-machines.png"><img src="docs/diagrams/9-state-machines.png" alt="9. State machines"></a><br><sub>9. State machines</sub></td></tr>
</table>
<!-- gallery:architecture:end -->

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

## Cloud version

Terraform for the AWS side (`deploy/terraform`, validates; not applied). Cost, AWS side, eu-west-1, list prices:

| Item | Per month |
|---|---|
| 6 interface VPC endpoints x 2 AZ | about $96 |
| Fargate API, 2 x 0.25 vCPU | about $18 |
| EC2 t4g.small gateway + Elastic IP | about $16 |
| Flow logs, CloudWatch | about $5 |
| **Total** | **about $135** |

Office side: an OPNsense box (one-time hardware) and a managed switch.

## Decisions

<!-- gallery:decisions:start -->
- [1. Zones with default deny between them](docs/adr/0001-zones-and-default-deny.md)
- [2. Apps reached through an identity-aware proxy, with MFA, and checked again by the app](docs/adr/0002-identity-aware-proxy.md)
- [3. Remote access: Headscale tailnet with per-user and per-device rules instead of a shared VPN](docs/adr/0003-remote-access-headscale.md)
- [4. Office to AWS over site-to-site WireGuard, least privilege both ways](docs/adr/0004-hybrid-site-to-site.md)
<!-- gallery:decisions:end -->

## Limits

- OPNsense and pfSense are replaced by an nftables container: same rules, but not the same product.
- Not deployed to AWS: Terraform validates; `apply` needs an account.
- CI is committed but has not run (GitHub Actions billing).
