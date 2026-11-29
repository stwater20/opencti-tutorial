"""In-network HTTP fixtures with unique run IDs; no external requests or secrets.

Used by compose.feeds.yaml. No host port is published. The original serve.py
and its chapter example remain unchanged. Data and request history are in memory.
"""

import csv
import io
import json
import re
from datetime import datetime, timezone
from email.utils import format_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit


STARTED = datetime.now(timezone.utc)
EVENTS = []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Do not log headers or URLs containing credentials.
        pass

    def reply(self, status, mime, body):
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self):
        parsed = urlsplit(self.path)
        if parsed.path == "/health":
            self.reply(200, "application/json", '{"status":"ok"}')
            return
        parameters = parse_qs(parsed.query)
        run = parameters.get("run", [""])[0]
        if not re.fullmatch(r"[0-9a-f]{12}", run):
            self.reply(400, "application/json", '{"error":"12-hex run required"}')
            return
        if parsed.path == "/events":
            self.reply(200, "application/json", json.dumps([e for e in EVENTS if e["run"] == run]))
            return
        event = {"run": run, "path": parsed.path, "offset": parameters.get("offset", [None])[0],
                 "utc": datetime.now(timezone.utc).isoformat()}
        EVENTS.append(event)
        if parsed.path == "/csv":
            content = io.StringIO(newline="")
            writer = csv.writer(content)
            writer.writerow(["domain", "source_note"])
            for index in (1, 2):
                writer.writerow([f"csv-feed-{index}-{run}.example", f"SecTools Lab CSV HTTP row {index} / {run}"])
            self.reply(200, "text/csv", content.getvalue())
        elif parsed.path == "/json":
            raw = parameters.get("offset", ["0"])[0]
            try:
                offset = int(raw)
            except ValueError:
                self.reply(400, "application/json", '{"error":"integer offset required"}')
                return
            if offset < 0:
                self.reply(400, "application/json", '{"error":"nonnegative offset required"}')
                return
            items = [{"id": f"json-row-{i}", "domain": f"json-feed-{i}-{run}.example",
                      "note": f"SecTools Lab JSON HTTP row {i} / {run}"} for i in (1, 2)]
            self.reply(200, "application/json", json.dumps({
                "items": items[offset:offset + 1],
                "next": f"http://feed-fixture:8090/json?run={run}&offset={offset + 1}" if offset < 2 else None,
            }))
        elif parsed.path == "/rss":
            article = f"http://feed-fixture:8090/article?run={run}"
            rss = f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>SecTools Lab {run}</title>
<link>{article}</link><description>Local fictional feed</description>
<item><title>SecTools Lab RSS HTTP {run}</title>
<guid isPermaLink="false">sectools-rss-{run}</guid><link>{article}</link>
<pubDate>{format_datetime(STARTED)}</pubDate>
<description>rss-feed-{run}.example is fictional; its role is unknown.</description>
</item></channel></rss>'''
            self.reply(200, "application/rss+xml", rss)
        elif parsed.path == "/article":
            self.reply(200, "text/html", f"<h1>SecTools Lab {run}</h1><p>Fictional data; domain role unknown.</p>")
        else:
            self.reply(404, "application/json", '{"error":"fixture route not found"}')


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8090), Handler).serve_forever()
