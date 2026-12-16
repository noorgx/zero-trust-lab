"""Screenshots of the real flow from inside the users zone (headless Chromium in the lab):
Keycloak login, TOTP prompt, Gitea after SSO, Pomerium's 403, payroll with the verified user.
Run by scripts/screenshots.sh; writes /shots/*.png."""

import hashlib
import hmac
import struct
import time

from playwright.sync_api import sync_playwright


def totp(secret: str) -> str:
    mac = hmac.new(secret.encode(), struct.pack(">Q", int(time.time() // 30)), hashlib.sha1).digest()
    off = mac[-1] & 0x0F
    return f"{(struct.unpack('>I', mac[off:off + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"


with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--ignore-certificate-errors"])
    page = browser.new_page(viewport={"width": 1280, "height": 760})

    page.goto("https://gitea.zt.lab/")
    page.wait_for_selector("#username")
    page.screenshot(path="/shots/01-sso-login.png")
    page.fill("#username", "alice")
    page.fill("#password", "Alice-lab-only-2026")
    page.click("#kc-login")
    page.wait_for_selector("#otp")
    page.screenshot(path="/shots/02-mfa-totp.png")
    page.fill("#otp", totp("ALICETOTPSECRET1"))
    page.click("#kc-login")
    page.wait_for_url("https://gitea.zt.lab/**")
    page.wait_for_timeout(800)
    page.screenshot(path="/shots/03-gitea-after-sso.png")

    page.goto("https://payroll.zt.lab/")
    page.wait_for_timeout(800)
    page.screenshot(path="/shots/04-payroll-denied-engineering.png")

    bob = browser.new_page(viewport={"width": 1280, "height": 760})
    bob.goto("https://payroll.zt.lab/")
    bob.wait_for_selector("#username")
    bob.fill("#username", "bob")
    bob.fill("#password", "Bob-lab-only-2026")
    bob.click("#kc-login")
    bob.wait_for_selector("#otp")
    bob.fill("#otp", totp("BOBTOTPSECRET123"))
    bob.click("#kc-login")
    bob.wait_for_url("https://payroll.zt.lab/**")
    bob.wait_for_timeout(500)
    bob.screenshot(path="/shots/05-payroll-finance.png")
    browser.close()
print("screenshots written")
