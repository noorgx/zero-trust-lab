"""Writes docs/diagrams/architecture.drawio (9 pages). Run: python scripts/generate_diagrams.py
Export: draw.io -x -f png -p <page, from 1> -o docs/diagrams/<n>.png docs/diagrams/architecture.drawio
"""

import pathlib
from xml.sax.saxutils import escape

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "diagrams" / "architecture.drawio"

# One color meaning on every page
OURS = "#1971C2"  # built in this repo
EXT = "#E8590C"  # outside systems and people's tools
DATA = "#2B8A3E"  # data stores, queues, caches
INFRA = "#495057"  # hosting, CI, network
RED = "#C92A2A"  # failure path
GREY = "#868E96"
FILL = {OURS: "#E7F5FF", EXT: "#FFF4E6", DATA: "#EBFBEE", INFRA: "#F1F3F5", RED: "#FFF5F5"}

# AWS architecture icon colors (official categories)
AWS_COMPUTE = "#ED7100"
AWS_DB = "#C925D1"
AWS_STORAGE = "#7AA116"
AWS_NET = "#8C4FFF"
AWS_SEC = "#DD344C"
AWS_MGMT = "#E7157B"
AWS_APP = "#E7157B"


class Page:
    def __init__(self, key, name, w=1500, h=900):
        self.key, self.name, self.w, self.h = key, name, w, h
        self.cells, self.n = [], 1

    def id(self):
        self.n += 1
        return f"{self.key}{self.n}"

    def add(self, style, value="", x=0, y=0, w=120, h=60, parent="1", edge=False, src=None, tgt=None, points=None):
        cid = self.id()
        a = f'id="{cid}" value="{escape(value, {chr(34): "&quot;"})}" style="{style}" parent="{parent}"'
        if edge:
            a += ' edge="1"' + (f' source="{src}"' if src else "") + (f' target="{tgt}"' if tgt else "")
            pts = ""
            if points:
                pts = '<Array as="points">' + "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points) + "</Array>"
            geo = f'<mxGeometry relative="1" as="geometry">{pts}</mxGeometry>'
        else:
            a += ' vertex="1"'
            geo = f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/>'
        self.cells.append(f"<mxCell {a}>{geo}</mxCell>")
        return cid

    def title(self, text, sub=""):
        self.add("text;html=1;fontSize=20;fontStyle=1;align=left;verticalAlign=middle;", text, 40, 16, 1000, 32)
        if sub:
            self.add(
                "text;html=1;fontSize=12;fontColor=#495057;align=left;verticalAlign=middle;", sub, 40, 46, 1300, 22
            )

    def box(self, label, x, y, w, h, color, bold=False, size=12):
        return self.add(
            f"rounded=1;arcSize=8;html=1;whiteSpace=wrap;fillColor={FILL.get(color, '#FFFFFF')};strokeColor={color};"
            f"strokeWidth=1.5;fontSize={size};{'fontStyle=1;' if bold else ''}",
            label,
            x,
            y,
            w,
            h,
        )

    def db(self, label, x, y, w=120, h=74, color=DATA):
        return self.add(
            f"shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=10;html=1;whiteSpace=wrap;fillColor={FILL[color]};"
            f"strokeColor={color};strokeWidth=1.5;fontSize=11;",
            label,
            x,
            y,
            w,
            h,
        )

    def queue(self, label, x, y, w=150, h=48):
        return self.add(
            f"shape=mxgraph.basic.layered_rect;dx=8;html=1;whiteSpace=wrap;fillColor={FILL[DATA]};strokeColor={DATA};"
            "strokeWidth=1.5;fontSize=11;",
            label,
            x,
            y,
            w,
            h,
        )

    def redis(self, label, x, y, size=54):
        # Official Redis logo shape from the draw.io "mscae" / "cisco" set is not stable; use the AWS ElastiCache icon.
        return self.aws("elasticache_for_redis", label, x, y, AWS_DB, size)

    def group(self, label, x, y, w, h, color, dashed=True):
        return self.add(
            f"rounded=1;arcSize=3;html=1;fillColor=none;{'dashed=1;' if dashed else ''}strokeColor={color};strokeWidth=2;"
            f"verticalAlign=top;align=left;spacingLeft=10;spacingTop=4;fontStyle=1;fontColor={color};fontSize=12;",
            label,
            x,
            y,
            w,
            h,
        )

    def aws_group(self, kind, label, x, y, w, h, stroke, dashed=False):
        icons = {
            "cloud": "group_aws_cloud_alt",
            "region": "group_region",
            "vpc": "group_vpc2",
            "public": "group_security_group",
            "private": "group_security_group",
            "az": None,
        }
        icon = icons.get(kind)
        style = (
            f"points=[];outlineConnect=0;html=1;whiteSpace=wrap;fontSize=12;fontStyle=1;container=1;collapsible=0;"
            f"recursiveResize=0;shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.{icon};strokeColor={stroke};fillColor=none;"
            f"verticalAlign=top;align=left;spacingLeft=30;fontColor={stroke};{'dashed=1;' if dashed else 'dashed=0;'}"
            if icon
            else f"rounded=0;html=1;fillColor=none;dashed=1;strokeColor={stroke};verticalAlign=top;align=center;fontColor={stroke};fontSize=12;fontStyle=1;"
        )
        return self.add(style, label, x, y, w, h)

    def aws(self, res, label, x, y, color, size=54):
        return self.add(
            f"sketch=0;outlineConnect=0;fontColor=#232F3E;gradientColor=none;fillColor={color};strokeColor=#ffffff;dashed=0;"
            f"verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=11;fontStyle=0;aspect=fixed;"
            f"shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.{res};labelBackgroundColor=#FFFFFF;",
            label,
            x,
            y,
            size,
            size,
        )

    def person(self, label, x, y):
        return self.add(
            "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;fontSize=12;"
            "strokeColor=#343A40;fillColor=#FFFFFF;",
            label,
            x,
            y,
            30,
            56,
        )

    def arrow(self, s, t, label="", color=GREY, dashed=False, points=None, both=False):
        return self.add(
            f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;strokeColor={color};strokeWidth=1.5;"
            f"fontSize=10;labelBackgroundColor=#FFFFFF;{'dashed=1;' if dashed else ''}{'startArrow=block;startFill=1;' if both else ''}",
            label,
            edge=True,
            src=s,
            tgt=t,
            points=points,
        )

    def line(self, s, t, label=""):
        return self.add(
            f"endArrow=none;html=1;strokeColor={GREY};fontSize=10;labelBackgroundColor=#FFFFFF;",
            label,
            edge=True,
            src=s,
            tgt=t,
        )

    def text(self, label, x, y, w=300, h=24, size=11, bold=False, color="#212529", align="left"):
        return self.add(
            f"text;html=1;whiteSpace=wrap;align={align};verticalAlign=middle;fontSize={size};fontColor={color};"
            f"{'fontStyle=1;' if bold else ''}",
            label,
            x,
            y,
            w,
            h,
        )

    def legend(self, x, y):
        self.text("Legend", x, y, 120, 20, 12, True)
        for i, (c, t) in enumerate(
            [
                (OURS, "Built in this repo"),
                (EXT, "Outside system / user tool"),
                (DATA, "Data store / queue / cache"),
                (INFRA, "Hosting / CI / network"),
                (RED, "Failure path"),
            ]
        ):
            self.add(
                f"rounded=1;html=1;fillColor={FILL[c]};strokeColor={c};strokeWidth=1.5;", "", x, y + 26 + i * 22, 16, 14
            )
            self.text(t, x + 24, y + 21 + i * 22, 190, 22, 11)

    def table(self, title, fields, x, y, color=DATA, w=240):
        h = 26 + 16 * len(fields)
        cid = self.add(
            f"swimlane;fontStyle=1;startSize=26;fillColor={FILL.get(color, '#fff')};strokeColor={color};html=1;fontSize=12;",
            title,
            x,
            y,
            w,
            h,
        )
        self.add(
            "text;html=1;align=left;verticalAlign=top;spacingLeft=6;fontSize=10;whiteSpace=wrap;",
            "<br>".join(fields),
            0,
            26,
            w,
            h - 26,
            parent=cid,
        )
        return cid

    def az(self, path, label, x, y, size=50):
        return self.add(
            f"image;aspect=fixed;html=1;points=[];align=center;fontSize=11;image=img/lib/azure2/{path}.svg;"
            "verticalLabelPosition=bottom;verticalAlign=top;labelBackgroundColor=#FFFFFF;",
            label,
            x,
            y,
            size,
            size,
        )

    def phone(self, label, x, y, color=OURS):
        return self.add(
            f"shape=mxgraph.android.phone2;strokeWidth=2;html=1;fillColor={FILL[color]};strokeColor={color};"
            "verticalLabelPosition=bottom;verticalAlign=top;fontSize=11;whiteSpace=wrap;",
            label,
            x,
            y,
            50,
            90,
        )

    def state(self, label, x, y, color=OURS, w=150, h=50):
        return self.add(
            f"rounded=1;arcSize=30;html=1;whiteSpace=wrap;fillColor={FILL[color]};strokeColor={color};fontSize=11;",
            label,
            x,
            y,
            w,
            h,
        )

    def dot(self, x, y):
        return self.add("ellipse;html=1;fillColor=#212529;strokeColor=none;", "", x, y, 20, 20)

    def xml(self):
        edges = [c for c in self.cells if 'edge="1"' in c]
        others = [c for c in self.cells if 'edge="1"' not in c]
        body = '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(edges + others)
        return (
            f'<diagram id="{self.key}" name="{escape(self.name)}"><mxGraphModel dx="{self.w}" dy="{self.h}" grid="1" gridSize="10" '
            f'guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.w}" '
            f'pageHeight="{self.h}" math="0" shadow="0"><root>{body}</root></mxGraphModel></diagram>'
        )


pages = []


def msg(p, xs, a, b, label, y, color="#212529"):
    p.add(
        f"endArrow=block;endFill=1;html=1;strokeColor={color};fontSize=10;labelBackgroundColor=#FFFFFF;verticalAlign=bottom;fontColor={color};",
        label,
        edge=True,
    )
    p.cells[-1] = p.cells[-1].replace(
        '<mxGeometry relative="1" as="geometry"></mxGeometry>',
        f'<mxGeometry relative="1" as="geometry"><mxPoint x="{xs[a]}" y="{y}" as="sourcePoint"/><mxPoint x="{xs[b]}" y="{y}" as="targetPoint"/></mxGeometry>'
        if a != b
        # A call to itself: a short loop to the right of the lifeline.
        else f'<mxGeometry relative="1" as="geometry"><mxPoint x="{xs[a]}" y="{y - 8}" as="sourcePoint"/><mxPoint x="{xs[a]}" y="{y + 8}" as="targetPoint"/>'
        f'<Array as="points"><mxPoint x="{xs[a] + 40}" y="{y - 8}"/><mxPoint x="{xs[a] + 40}" y="{y + 8}"/></Array></mxGeometry>',
    )


def lifelines(p, cols, top=90, gap=270, x0=60, height=780):
    xs = []
    for i, (n, c) in enumerate(cols):
        x = x0 + i * gap
        xs.append(x + 90)
        p.box(f"<b>{n}</b>", x, top, 180, 40, c)
        p.add(
            f"line;strokeWidth=1;direction=south;html=1;dashed=1;strokeColor={GREY};", "", x + 89, top + 40, 2, height
        )
    return xs


# ---------- 1. Context ----------
p = Page("ctx", "1 System context", 1450, 720)
p.title("System context (C4 level 1)", "An office and an AWS VPC moved from a flat network and a shared VPN to zero trust")
emp = p.person("Employee (office)", 60, 150)
rem = p.person("Employee (remote)", 60, 330)
adm = p.person("IT admin", 60, 510)
zt = p.box("<b>Zero trust network</b><br>zones + firewall, SSO + MFA,<br>identity-aware proxy, device-aware<br>remote access, site-to-site tunnel,<br>Wazuh + Loki", 420, 270, 360, 140, OURS)
apps = p.box("<b>Internal apps</b><br>Git, payroll + database", 900, 150, 280, 60, DATA)
aws = p.box("<b>AWS VPC</b><br>internal API", 900, 280, 280, 60, EXT)
atk = p.box("<b>Attacker</b><br>phished laptop, stolen VPN file", 900, 410, 280, 60, RED)
p.arrow(emp, zt, "browser")
p.arrow(rem, zt, "tailnet")
p.arrow(adm, zt, "mgmt zone")
p.arrow(zt, apps, "per request")
p.arrow(zt, aws, "WireGuard")
p.arrow(atk, zt, "blocked + logged", color=RED, dashed=True)
p.legend(1230, 560)
pages.append(p)

# ---------- 2. Network zones (the main diagram) ----------
p = Page("zones", "2 Network zones", 1700, 1000)
p.title("Network zones and allowed flows (after)", "Default deny between zones; every arrow is an allow rule in router/policy.nft; everything else is dropped and logged")
z = {}
def zone(name, sub, x, y, w, h, color):
    z[name] = p.group(f"{name}  {sub}", x, y, w, h, color)
zone("users", "10.10.10.0/24", 40, 110, 360, 200, OURS)
zone("guest", "10.10.30.0/24", 40, 340, 360, 130, GREY)
zone("dmz", "10.10.50.0/24", 520, 110, 420, 360, EXT)
zone("servers", "10.10.20.0/24", 1060, 110, 300, 230, DATA)
zone("data", "10.10.21.0/24", 1060, 370, 300, 130, DATA)
zone("mgmt", "10.10.99.0/24", 520, 560, 840, 200, INFRA)
zone("aws", "10.20.10.0/24 (site 2)", 1420, 110, 260, 230, EXT)
desk = p.box("alice-desk .21", 70, 150, 140, 40, OURS)
atk = p.box("attacker .66", 230, 150, 140, 40, RED)
phone = p.box("guest phone .50", 70, 390, 140, 40, GREY)
fw = p.box("<b>Office firewall</b><br>nftables + WireGuard,<br>default drop", 410, 485, 160, 60, RED, size=11)
prx = p.box("<b>Pomerium</b> .10<br>identity-aware proxy :443", 550, 150, 360, 50, EXT)
hs = p.box("<b>Headscale</b> .20<br>tailnet control, ACLs", 550, 230, 360, 50, EXT)
tsg = p.box("<b>Connector</b> .30<br>advertises 10.10.20.0/24", 550, 310, 360, 50, EXT)
git = p.box("Gitea .10 :3000 :22", 1080, 150, 260, 40, DATA)
pay = p.box("Payroll .20 :8080<br>verifies identity token", 1080, 220, 260, 50, DATA)
db = p.box("PostgreSQL .10 :5432", 1080, 410, 260, 40, DATA)
kc = p.box("Keycloak .30<br>SSO + TOTP", 550, 610, 180, 50, INFRA)
wz = p.box("Wazuh .20<br>syslog, rules", 750, 610, 180, 50, INFRA)
lk = p.box("Loki + Alloy<br>.21 .22", 950, 610, 180, 50, INFRA)
gf = p.box("Grafana .40", 1150, 610, 180, 50, INFRA)
api = p.box("Internal API .10 :8443", 1440, 160, 220, 40, EXT)
awsgw = p.box("AWS gateway (WireGuard)", 1440, 260, 220, 40, EXT)
p.arrow(desk, prx, "443", color="#2B8A3E", points=[(140, 130), (730, 130)])
p.arrow(prx, git, "3000", color="#2B8A3E", points=[(1000, 175), (1000, 170)])
p.arrow(prx, pay, "8080", color="#2B8A3E", points=[(1010, 175), (1010, 245)])
p.arrow(tsg, git, "22, 3000", color="#2B8A3E", points=[(1030, 335), (1030, 180)])
p.arrow(pay, db, "5432 (only client)", color="#2B8A3E")
p.arrow(pay, prx, "JWKS 443", color="#2B8A3E", dashed=True, points=[(990, 260), (990, 190)])
p.arrow(prx, kc, "OIDC", color="#2B8A3E", points=[(530, 175), (530, 585), (640, 585)])
p.arrow(git, awsgw, "WireGuard", color="#2B8A3E", dashed=True, points=[(1390, 170), (1390, 280)])
p.arrow(awsgw, api, "8443 from servers only", color="#2B8A3E")
p.arrow(atk, db, "blocked + logged", color=RED, dashed=True, points=[(300, 520), (1210, 520)])
p.arrow(phone, git, "blocked", color=RED, dashed=True, points=[(140, 500), (1050, 500), (1050, 170)])
p.arrow(fw, wz, "drops (syslog)", dashed=True, points=[(490, 680), (840, 680)])
p.text("Green: allowed flows. Red dashed: attempts the pentest makes, now dropped and alerted.", 40, 790, 900, 24)
pages.append(p)

# ---------- 3. Deployment ----------
p = Page("dep", "3 Deployment", 1500, 800)
p.title("Deployment: office site + AWS VPC (Terraform)", "Office firewall (OPNsense in production, nftables container in the lab) linked to an EC2 WireGuard gateway")
office = p.group("Office site", 40, 100, 600, 620, INFRA, dashed=False)
p.box("VLAN switch: users, guest, dmz, servers, data, mgmt", 70, 150, 540, 50, INFRA)
p.box("Firewall: zone policy, NFLOG, WireGuard peer", 70, 230, 540, 50, INFRA)
p.box("DMZ hosts: Pomerium, Headscale, connector", 70, 310, 540, 50, EXT)
p.box("Servers: Gitea, payroll; data: PostgreSQL", 70, 390, 540, 50, DATA)
p.box("Mgmt: Keycloak, Wazuh, Loki, Grafana", 70, 470, 540, 50, INFRA)
cloud = p.aws_group("cloud", "AWS account (eu-west-1)", 760, 100, 700, 620, "#232F3E")
vpc = p.aws_group("vpc", "VPC 10.20.0.0/16", 790, 150, 640, 540, "#8C4FFF")
p.aws("ec2", "WireGuard gateway<br>t4g.small, EIP,<br>UDP 51820 from office only", 830, 210, AWS_COMPUTE)
p.aws("fargate", "Internal API (Fargate)<br>private subnets, :8443<br>office servers only", 1070, 210, AWS_COMPUTE)
p.aws("endpoints", "VPC endpoints<br>(no internet route)", 830, 400, AWS_NET)
p.aws("vpc_flow_logs", "VPC flow logs<br>CloudWatch 90 days", 1070, 400, AWS_MGMT)
p.aws("systems_manager", "SSM: admin access,<br>WireGuard public key", 1290, 210, AWS_MGMT)
p.arrow(office, cloud, "site-to-site WireGuard", points=[(700, 400)])
pages.append(p)

# ---------- 4. Data flow ----------
p = Page("df", "4 Data flow", 1500, 700)
p.title("Data flow", "A finance user opens payroll from a desk; and where the evidence goes")
nodes = [("browser in users zone", EXT), ("firewall: users -> proxy:443 only", OURS), ("Pomerium: no session -><br>Keycloak login", OURS), ("Keycloak: password + TOTP", OURS), ("Pomerium: group finance?<br>signs identity JWT", OURS),
         ("payroll: verifies JWT<br>(JWKS, aud, exp, group)", OURS), ("PostgreSQL in data zone<br>(only payroll allowed)", DATA), ("router drops -> ulogd2 -> syslog", INFRA), ("Wazuh rules: drop, scan,<br>mgmt/data attempts", INFRA), ("Alloy -> Loki -> Grafana", INFRA)]
ids = []
for i, (lbl, c) in enumerate(nodes):
    ids.append(p.box(lbl, 40 + (i % 5) * 285, 140 if i < 5 else 380, 200, 70, c))
for a, b, lbl in [(0, 1, ""), (1, 2, ""), (2, 3, ""), (3, 4, "OIDC code"), (4, 5, "X-Pomerium-Jwt-Assertion"), (5, 6, "5432"), (7, 8, "514/udp"), (8, 9, "alerts.json")]:
    p.arrow(ids[a], ids[b], lbl)
pages.append(p)

# ---------- 5. Sequence ----------
p = Page("seq", "5 Sequence: access with MFA", 1600, 900)
p.title("Sequence: bob opens payroll; alice tries; an attacker tries (failure paths in red)", "")
cols = [("Browser", EXT), ("Firewall", INFRA), ("Pomerium", OURS), ("Keycloak", OURS), ("Payroll", DATA), ("Wazuh", INFRA)]
xs = lifelines(p, cols, gap=250, height=780)
y = 160
for a, b, t, c in [
    (0, 1, "GET https://payroll.zt.lab (to proxy :443)", "#212529"),
    (1, 2, "allowed: users -> proxy:443", "#212529"),
    (2, 0, "no session: redirect to Keycloak", "#212529"),
    (0, 3, "password, then TOTP code", "#212529"),
    (3, 0, "wrong code: try again, no session", RED),
    (3, 2, "code -> tokens (groups: finance)", "#212529"),
    (2, 4, "request + signed identity JWT", "#212529"),
    (4, 2, "200 salaries (JWT verified, finance)", "#212529"),
    (0, 2, "alice (engineering) -> payroll", RED),
    (2, 0, "403 by policy", RED),
    (0, 1, "attacker -> 10.10.21.10:5432 directly", RED),
    (1, 5, "dropped + logged; 20 in 60 s: scan alert", RED),
]:
    msg(p, xs, a, b, t, y, c)
    y += 55
pages.append(p)

# ---------- 6. Use cases ----------
p = Page("uc", "6 Use cases", 1300, 760)
p.title("Use cases", "")
p.group("Zero trust network", 330, 90, 620, 630, OURS, dashed=False)
u1 = p.person("Employee", 120, 220)
u2 = p.person("IT admin", 1080, 300)
u3 = p.person("Attacker", 120, 520)
ucs = ["Sign in once with MFA", "Open the apps my group may use", "Work from home without a shared VPN", "Enroll a managed device", "Change who may reach what (policy as code)", "Watch blocked flows and alerts", "Scan the network", "Reuse a stolen VPN file or default password"]
uid = [p.add("ellipse;html=1;whiteSpace=wrap;fillColor=#E7F5FF;strokeColor=#1971C2;fontSize=11;", t, 470, 115 + i * 74, 300, 50) for i, t in enumerate(ucs)]
for a, i in [(u1, 0), (u1, 1), (u1, 2), (u2, 3), (u2, 4), (u2, 5), (u3, 6), (u3, 7)]:
    p.line(a, uid[i])
pages.append(p)

# ---------- 7. Modules ----------
p = Page("mod", "7 Repository", 1500, 700)
p.title("Repository layout", "Everything is code: policy, identity, remote access, logs, tests")
mods = [("router/", "policy.nft (zone rules), start.sh,<br>ulogd2 -> syslog"), ("keycloak/ + pomerium/", "realm (users, groups, TOTP, clients),<br>routes and group policies"), ("headscale/", "config, ACL policy (users + device tags)"),
        ("logs/", "Wazuh decoder + rules, Alloy, Grafana<br>datasource and dashboard"), ("pentest/ + tests/", "scan.sh (nmap), creds.py (SCRAM),<br>report.py; identity_test.py"), ("deploy/terraform/", "AWS VPC, WireGuard EC2, Fargate API,<br>endpoints, flow logs")]
for i, (n_, d) in enumerate(mods):
    p.box(f"<b>{n_}</b><br>{d}", 60 + (i % 3) * 460, 130 + (i // 3) * 150, 420, 100, OURS)
p.box("<b>compose.before.yaml</b>: flat network + shared VPN", 60, 470, 640, 60, RED)
p.box("<b>compose.after.yaml</b>: zones, proxy, tailnet, tunnel, logs", 760, 470, 640, 60, "#2B8A3E")
pages.append(p)

# ---------- 8. Policy model ----------
p = Page("erd", "8 Policy model", 1500, 720)
p.title("Policy model (who may reach what)", "Three layers decide every access; all three are in the repo")
a = p.table("Keycloak realm", ["users: alice, bob, ivan", "groups: engineering, finance, it-admins", "credentials: password + TOTP", "clients: pomerium, headscale"], 60, 120, w=300)
b = p.table("Pomerium routes", ["from: gitea.zt.lab -> engineering", "from: payroll.zt.lab -> finance", "from: grafana.zt.lab -> it-admins", "pass_identity_headers: signed JWT"], 460, 120, w=320)
c = p.table("Headscale ACL", ["group:engineering -> 10.10.20.10:22,3000", "tag:managed -> 10.10.20.20:8080", "autoApprovers: connector routes"], 880, 120, w=330)
d = p.table("Firewall zone rules", ["users -> proxy:443", "proxy, connector -> app ports", "payroll -> db:5432", "servers <-> aws:8443 / 3000", "default: log + drop"], 460, 380, w=320)
e = p.table("App check (payroll)", ["JWT signature (JWKS)", "audience payroll.zt.lab", "expiry", "group finance"], 880, 380, w=330)
p.arrow(b, a, "groups claim")
p.arrow(c, a, "users (OIDC optional)", points=[(1045, 90), (210, 90)])
p.arrow(e, b, "JWT from")
pages.append(p)

# ---------- 9. State machines ----------
p = Page("sm", "9 State machines", 1500, 680)
p.title("A user session (top) and a remote device (bottom)", "")
d0 = p.dot(40, 165)
an = p.state("anonymous", 90, 150)
pw = p.state("password ok", 300, 150)
mf = p.state("MFA ok: session (8 h)", 510, 150, DATA)
al = p.state("allowed (per route,<br>per request)", 760, 90, DATA)
dn = p.state("denied 403", 760, 220, RED)
p.arrow(d0, an, "")
p.arrow(an, pw, "password")
p.arrow(pw, mf, "TOTP")
p.arrow(pw, an, "wrong code", color=RED, dashed=True, points=[(375, 260), (165, 260)])
p.arrow(mf, al, "group matches")
p.arrow(mf, dn, "group does not")
p.arrow(mf, an, "8 h or logout", dashed=True, points=[(585, 60), (165, 60)])
e0 = p.dot(40, 465)
un = p.state("unknown device", 90, 450)
en = p.state("enrolled (per-device key)", 320, 450, DATA)
tg = p.state("tagged managed by IT", 580, 390, DATA)
rv = p.state("revoked (key expired<br>or removed)", 580, 520, RED)
p.arrow(e0, un, "")
p.arrow(un, en, "pre-auth key / OIDC")
p.arrow(en, tg, "IT tags it")
p.arrow(en, rv, "leaver, lost laptop", color=RED)
p.arrow(tg, rv, "", color=RED)
pages.append(p)

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text('<mxfile host="generate_diagrams.py">' + "".join(pg.xml() for pg in pages) + "</mxfile>\n", encoding="utf-8")
print(f"{OUT}: {len(pages)} pages")
