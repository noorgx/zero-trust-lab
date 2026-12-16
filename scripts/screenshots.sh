#!/usr/bin/env bash
# Headless Chromium inside the users zone: real SSO, MFA, proxy decisions -> docs/screenshots/.
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
mkdir -p docs/screenshots
docker run --rm --network zt-after_users --ip 10.10.10.32 --cap-add NET_ADMIN \
  --add-host auth.zt.lab:10.10.50.10 --add-host authenticate.zt.lab:10.10.50.10 --add-host gitea.zt.lab:10.10.50.10 \
  --add-host payroll.zt.lab:10.10.50.10 --add-host grafana.zt.lab:10.10.50.10 \
  -v "$PWD/tests:/tests:ro" -v "$PWD/docs/screenshots:/shots" \
  mcr.microsoft.com/playwright/python:v1.56.0-noble sh -c "ip route replace default via 10.10.10.254 2>/dev/null || (apt-get -qq update >/dev/null && apt-get -qq install -y iproute2 >/dev/null && ip route replace default via 10.10.10.254); pip install -q playwright==1.56.0 2>/dev/null; python /tests/screenshots.py"
