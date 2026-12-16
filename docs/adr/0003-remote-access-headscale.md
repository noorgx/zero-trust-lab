# 3. Remote access: Headscale tailnet with per-user and per-device rules instead of a shared VPN

Date: 2026-12-16 · Status: accepted

## Context
The old VPN is one WireGuard config shared by everyone: whoever has the file is on the office subnet with full access, and leavers keep working keys.

## Decision
- Headscale (self-hosted Tailscale control server) with one identity per user and per device; keys are per device and revocable.
- ACLs combine people and devices: engineers reach Git (22, 3000) from their devices; payroll's port is reachable only from devices IT tagged as managed. Unmatched traffic is dropped.
- A connector in the DMZ advertises the server subnet; the firewall only lets the connector reach the app ports.
- Tagged devices carry no user, so a device rule never replaces the user check: payroll still requires the identity token.

## Consequences
- Tested: Alice's laptop reaches Git and not payroll; Bob's own laptop reaches nothing; the managed finance laptop reaches payroll's port and gets 401 without an identity.
- The pentest from a remote device finds nothing open, where the old VPN exposed the database and admin panels.
