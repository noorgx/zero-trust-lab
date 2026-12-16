#!/usr/bin/env bash
# Starts the "after" lab in order: network core and identity first, then Headscale users and
# pre-auth keys, then the tailnet devices. Idempotent.
set -euo pipefail
cd "$(dirname "$0")/.."
C="docker compose -f compose.after.yaml"
$C up -d --build router db payroll payroll-routes gitea keycloak pomerium pomerium-routes headscale wazuh loki alloy grafana aws-gw aws-api alice-desk attacker guest-phone
hs() { $C exec -T headscale headscale "$@"; }
for u in alice bob ivan; do hs users create "$u" >/dev/null 2>&1 || true; done
uid() { hs users list -o json | python -c "import json,sys; print(next(u['id'] for u in json.load(sys.stdin) if u['name']=='$1'))"; }
key() { hs preauthkeys create --user "$(uid "$1")" --reusable --expiration 24h ${2:+--tags "$2"} -o json | python -c "import json,sys; print(json.load(sys.stdin)['key'])"; }
key ivan tag:connector > headscale/keys/connector
key alice > headscale/keys/alice
key bob > headscale/keys/bob-byod
key ivan tag:managed > headscale/keys/fin-managed
$C up -d ts-gw alice-laptop bob-byod fin-laptop
echo "after lab up"
