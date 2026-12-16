#!/usr/bin/env bash
# Network and device checks in the "after" lab. Prints PASS/FAIL, writes pentest/results/network-checks.json.
set -uo pipefail
cd "$(dirname "$0")/.."
export MSYS_NO_PATHCONV=1
C="docker compose -f compose.after.yaml"
results=()
check() { # name expected(open|closed) actual
  local ok=false; [ "$2" = "$3" ] && ok=true
  echo "$([ $ok = true ] && echo PASS || echo FAIL) $1 (expected $2, got $3)"
  results+=("{\"check\":\"$1\",\"expected\":\"$2\",\"actual\":\"$3\",\"ok\":$ok}")
}
tcp() { # service ip port -> open|closed (busybox nc -z, 3 s)
  $C exec -T "$1" sh -c "nc -z -w 3 $2 $3" >/dev/null 2>&1 && echo open || echo closed
}
tsnc() { # tailnet device ip port
  $C exec -T "$1" sh -c "timeout 6 tailscale nc $2 $3 </dev/null" >/dev/null 2>&1 && echo open || echo closed
}
http() { # service url [header] -> status code
  $C exec -T "$1" sh -c "wget -S -q -O /dev/null ${3:+--header \"$3\"} $2 2>&1 | awk '/^ *HTTP\\//{print \$2; exit}'" 2>/dev/null
}

check "office servers -> AWS API over site-to-site WireGuard (8443)" open "$(tcp payroll-routes 10.20.10.10 8443)"
check "AWS API -> office payroll (not allowed back)" closed "$(tcp aws-api 10.10.20.20 8080)"
check "guest Wi-Fi -> office servers" closed "$(tcp guest-phone 10.10.20.10 3000)"
check "user desk -> database" closed "$(tcp alice-desk 10.10.21.10 5432)"
check "user desk -> management zone (Grafana)" closed "$(tcp alice-desk 10.10.99.40 3000)"
check "user desk -> proxy (443)" open "$(tcp alice-desk 10.10.50.10 443)"
check "alice laptop (engineering) -> Git over the tailnet" open "$(tsnc alice-laptop 10.10.20.10 3000)"
check "alice laptop -> payroll over the tailnet" closed "$(tsnc alice-laptop 10.10.20.20 8080)"
check "bob's own laptop -> Git" closed "$(tsnc bob-byod 10.10.20.10 3000)"
check "bob's own laptop -> payroll" closed "$(tsnc bob-byod 10.10.20.20 8080)"
check "managed finance laptop -> payroll port" open "$(tsnc fin-laptop 10.10.20.20 8080)"
forged="eyJhbGciOiJub25lIn0.eyJlbWFpbCI6Im1hbGxvcnkiLCJncm91cHMiOlsiZmluYW5jZSJdfQ."
check "payroll without an identity token" 401 "$(http payroll-routes http://127.0.0.1:8080/)"
check "payroll with a forged (unsigned) identity token" 401 "$(http payroll-routes http://127.0.0.1:8080/ "X-Pomerium-Jwt-Assertion: $forged")"

printf '[%s]\n' "$(IFS=,; echo "${results[*]}")" > pentest/results/network-checks.json
fails=$(grep -o '"ok":false' pentest/results/network-checks.json | wc -l)
echo "$(( ${#results[@]} - fails )) of ${#results[@]} checks passed"
