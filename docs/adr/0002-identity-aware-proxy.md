# 2. Apps reached through an identity-aware proxy, with MFA, and checked again by the app

Date: 2026-12-16 · Status: accepted

## Decision
- Keycloak is the IdP: users in groups (engineering, finance, it-admins); TOTP required for every user; brute-force protection on.
- Pomerium is the only door from desks to apps. Each route has a group policy, checked on every request, not once at login. Apps get a signed identity header.
- Apps do not trust the network: payroll verifies Pomerium's JWT (signature from the JWKS, audience, expiry) and the group itself. A request without a valid token gets 401 even from inside the server zone.

## Options considered
- Authentik: friendlier admin UI, fewer moving parts for small teams; Keycloak chosen for its realm import (the whole IdP setup is one JSON file in the repo) and wider use in enterprises.
- VPN plus app logins (the old model): network access implies reach to everything; every app has its own password store.

## Consequences
- Tested in a browser-style flow: password + TOTP; wrong code denied; engineers get Git but 403 on payroll; finance gets payroll; only IT admins get Grafana; a forged unsigned token is rejected by payroll.
