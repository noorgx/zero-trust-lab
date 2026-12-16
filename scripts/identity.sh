#!/usr/bin/env bash
# Runs tests/identity_test.py from the users zone (route via the router, lab hostnames -> proxy).
set -euo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
docker build -q -t zt-identity tests >/dev/null
docker run --rm --network zt-after_users --ip 10.10.10.31 --cap-add NET_ADMIN \
  --add-host auth.zt.lab:10.10.50.10 --add-host authenticate.zt.lab:10.10.50.10 --add-host gitea.zt.lab:10.10.50.10 \
  --add-host payroll.zt.lab:10.10.50.10 --add-host grafana.zt.lab:10.10.50.10 \
  -v "$PWD/tests:/tests:ro" -v "$PWD/certs/ca.crt:/certs/ca.crt:ro" -v "$PWD/pentest/results:/out" \
  zt-identity sh -c "ip route replace default via 10.10.10.254 && python /tests/identity_test.py"
