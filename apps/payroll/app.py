"""Payroll, the sensitive internal app of the lab.

MODE=legacy (the "before" network): HTTP basic auth against a hard-coded account, the way many old
internal tools ship. MODE=zerotrust: every request must carry Pomerium's signed identity
(X-Pomerium-Jwt-Assertion), verified against Pomerium's JWKS: audience, expiry, signature. The app
does not trust the network it sits on. Finance group only."""

import base64
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import jwt
import psycopg

MODE = os.environ.get("MODE", "zerotrust")
DB = os.environ.get("DATABASE_URL", "postgresql://payroll:payroll@10.10.21.10:5432/payroll")
JWKS_URL = os.environ.get("JWKS_URL", "https://authenticate.zt.lab/.well-known/pomerium/jwks.json")
AUDIENCE = os.environ.get("AUDIENCE", "payroll.zt.lab")
CA = os.environ.get("CA_FILE", "/certs/ca.crt")
_jwks = None


def keys():
    global _jwks
    if _jwks is None:
        _jwks = jwt.PyJWKSet.from_dict(httpx.get(JWKS_URL, verify=CA, timeout=5).json())  # cached once fetched
    return _jwks


def identity(headers):
    if MODE == "legacy":
        auth = headers.get("Authorization", "")
        if auth.startswith("Basic ") and base64.b64decode(auth[6:]).decode() == "admin:admin":
            return {"email": "admin", "groups": ["finance"]}
        return None
    token = headers.get("X-Pomerium-Jwt-Assertion")
    if not token:
        return None
    try:
        kid = jwt.get_unverified_header(token).get("kid")
    except jwt.PyJWTError:
        return None
    key = next((k for k in keys().keys if k.key_id == kid), None)
    if key is None:
        return None
    try:
        return jwt.decode(token, key.key, algorithms=["ES256", "RS256"], audience=AUDIENCE)
    except jwt.PyJWTError:
        return None


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, extra=None):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            return self._send(200, {"ok": True, "mode": MODE})
        try:
            who = identity(self.headers)
        except (httpx.HTTPError, OSError, ValueError, jwt.PyJWKSetError) as e:
            # The signing keys could not be fetched: refuse (fail closed), say why.
            return self._send(503, {"error": "identity keys unavailable", "detail": type(e).__name__})
        if not who:
            return self._send(401, {"error": "not authenticated"}, {"WWW-Authenticate": 'Basic realm="payroll"'} if MODE == "legacy" else None)
        if "finance" not in (who.get("groups") or []):
            return self._send(403, {"error": "finance only", "user": who.get("email")})
        with psycopg.connect(DB, connect_timeout=3) as c:
            rows = c.execute("SELECT name, salary_eur FROM salaries ORDER BY name").fetchall()
        self._send(200, {"user": who.get("email"), "salaries": [{"name": n, "eur": s} for n, s in rows]})

    def log_message(self, fmt, *args):
        print(json.dumps({"app": "payroll", "client": self.client_address[0], "req": fmt % args}), flush=True)


ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()
