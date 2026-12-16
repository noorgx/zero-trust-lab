"""Internal API in the AWS VPC; reachable only from office servers over the site-to-site tunnel."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"site": "aws-vpc", "service": "inventory-api", "from": self.client_address[0]}).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.end_headers()
        self.wfile.write(body)


HTTPServer(("0.0.0.0", 8443), H).serve_forever()
