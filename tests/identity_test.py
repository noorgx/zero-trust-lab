"""Identity and per-app access in the "after" lab, driven like a browser from the users zone:
app -> Pomerium -> Keycloak (password + TOTP) -> back to the app. Writes /out/identity.json.

Run (scripts/identity.sh): python:3.13-alpine on zt-after_users with a route via the router."""

import hashlib
import hmac
import json
import re
import socket
import struct
import sys
import time
from html import unescape

import httpx

CA = "/certs/ca.crt"
USERS = {
    "alice": ("Alice-lab-only-2026", "ALICETOTPSECRET1"),
    "bob": ("Bob-lab-only-2026", "BOBTOTPSECRET123"),
    "ivan": ("Ivan-lab-only-2026", "IVANTOTPSECRET12"),
}
results: list[dict] = []


def check(name: str, ok: bool, detail: object = None) -> None:
    results.append({"check": name, "ok": bool(ok), "detail": detail})
    print(("PASS " if ok else "FAIL ") + name + (f": {detail}" if detail is not None else ""), flush=True)


def totp(secret: str, at: float | None = None) -> str:
    """Keycloak keeps the raw secret string; the HMAC key is its UTF-8 bytes (RFC 6238, SHA-1, 30 s)."""
    counter = int((at or time.time()) // 30)
    mac = hmac.new(secret.encode(), struct.pack(">Q", counter), hashlib.sha1).digest()
    off = mac[-1] & 0x0F
    return f"{(struct.unpack('>I', mac[off:off + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"


def form_action(html: str) -> str:
    m = re.search(r'<form[^>]+action="([^"]+)"', html)
    assert m, "no form on the page"
    return unescape(m.group(1))


def login(user: str, app: str, otp_override: str | None = None) -> httpx.Response:
    """Opens https://<app>.zt.lab/ in a fresh browser session and signs in. Returns the final response."""
    password, secret = USERS[user]
    c = httpx.Client(verify=CA, follow_redirects=True, timeout=20)
    r = c.get(f"https://{app}.zt.lab/")
    if "kc-form-login" not in r.text and "username" not in r.text:
        return r
    r = c.post(form_action(r.text), data={"username": user, "password": password, "credentialId": ""})
    if 'name="otp"' in r.text or "kc-otp-login-form" in r.text:
        r = c.post(form_action(r.text), data={"otp": otp_override or totp(secret), "login": "Sign In"})
    r.client = c  # keep the session for follow-up requests
    return r


def main() -> int:
    # 1. No session: the app is not served, the browser is sent to the IdP.
    r = httpx.get("https://gitea.zt.lab/", verify=CA, follow_redirects=True, timeout=20)
    check("no session: redirected to Keycloak login", "auth.zt.lab" in str(r.url) and "kc-form-login" in r.text, str(r.url).split("?")[0])

    # 2. Engineer: Git yes (after password + TOTP), payroll no.
    r = login("alice", "gitea")
    check("alice (engineering) reaches Git after password + TOTP", r.status_code == 200 and r.url.host == "gitea.zt.lab" and "Gitea" in r.text, r.status_code)
    p = r.client.get("https://payroll.zt.lab/")
    check("alice is denied payroll by the proxy (403)", p.status_code == 403, p.status_code)

    # 3. Finance: payroll yes; the app verified Pomerium's signed identity itself.
    r = login("bob", "payroll")
    body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    check("bob (finance) reads payroll; app verified the identity token", r.status_code == 200 and body.get("user") == "bob@zt.lab" and len(body.get("salaries", [])) == 3, {"status": r.status_code, "user": body.get("user")})
    g = r.client.get("https://grafana.zt.lab/")
    check("bob is denied the admin dashboards (403)", g.status_code == 403, g.status_code)

    # 4. MFA really required: right password, wrong code -> no access.
    r = login("bob", "payroll", otp_override="000000")
    check("wrong TOTP code: no access (stays on the Keycloak login)", r.url.host == "auth.zt.lab" and "salaries" not in r.text, str(r.url.host))

    # 5. IT admin: dashboards yes.
    r = login("ivan", "grafana")
    check("ivan (it-admins) reaches Grafana", r.status_code == 200 and "Grafana" in r.text, r.status_code)

    # 6. Network: the app servers are not reachable from desks, only the proxy is.
    for name, (ip, port) in {"payroll app": ("10.10.20.20", 8080), "database": ("10.10.21.10", 5432), "Keycloak admin": ("10.10.99.30", 8080)}.items():
        s = socket.socket()
        s.settimeout(3)
        try:
            s.connect((ip, port))
            reached = True
        except OSError:
            reached = False
        finally:
            s.close()
        check(f"{name} not reachable directly from the users zone", not reached)

    open("/out/identity.json", "w").write(json.dumps(results, indent=1))
    failed = [r for r in results if not r["ok"]]
    print(f"{len(results) - len(failed)} of {len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
