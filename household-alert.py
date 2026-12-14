#!/usr/bin/env python3
import html
import subprocess
from http.server import (
    BaseHTTPRequestHandler,
    ThreadingHTTPServer,
)
from urllib.parse import parse_qs, quote, urlparse
from pathlib import Path
from datetime import datetime

TEMPLATE = Path(__file__).parent / "alert.html"


class Handler(BaseHTTPRequestHandler):
    def send_page(self, status=""):
        page = TEMPLATE.read_text(encoding="utf-8")
        body = page.replace(
            "<!--STATUS-->", status
        ).encode()
        self.send_response(200)
        self.send_header(
            "Content-Type", "text/html; charset=utf-8"
        )
        self.send_header(
            "Content-Length", str(len(body))
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        query = parse_qs(urlparse(self.path).query)
        stamp = query.get("sent", [None])[0]
        if stamp:
            status = f'<p class="ok">Alert sent at {html.escape(stamp)}.</p>'
        else:
            status = ""
        self.send_page(status)

    def do_POST(self):
        length = min(
            int(
                self.headers.get("Content-Length", 0)
            ),
            2048,
        )
        data = parse_qs(
            self.rfile.read(length).decode(
                errors="replace"
            )
        )
        msg = data.get("msg", [""])[0].strip()[:256]

        if not msg:
            msg = "Household alert system activated."

        subprocess.run(
            [
                "notify-send",
                "-u",
                "critical",
                "Household Alert",
                "--",
                html.escape(msg),
            ]
        )

        stamp = datetime.now().strftime(
            "%-I:%M:%S %p"
        )

        # Redirect so refreshing the page
        # doesn't resend the message
        self.send_response(303)
        self.send_header(
            "Location", "/?sent=" + quote(stamp)
        )
        self.end_headers()

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(
    ("0.0.0.0", 8765), Handler
)
try:
    server.serve_forever()
except KeyboardInterrupt:
    pass
finally:
    server.server_close()
