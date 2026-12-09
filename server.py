"""Servidor local de demonstração. Não expor publicamente."""
import json
import os
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def reply(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/health":
            return self.reply(200, {
                "status": "ok",
                "aurora_configured": bool(os.getenv("AURORA_URL")),
            })
        return super().do_GET()

    def do_POST(self):
        if self.path != "/api/interpret":
            return self.reply(404, {"error": "Not found"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8192:
                return self.reply(400, {"error": "Invalid request size"})
            data = json.loads(self.rfile.read(size))
            query = data.get("text", "")
            if not isinstance(query, str) or not 0 < len(query) <= 2000:
                return self.reply(400, {"error": "Invalid text"})
            url = os.getenv("AURORA_URL")
            if not url:
                return self.reply(503, {"error": "Aurora not configured"})
            key = os.getenv("AURORA_KEY")
            headers = {"Content-Type": "application/json"}
            if key:
                headers["Authorization"] = "Bearer " + key
            payload = json.dumps({
                "message": "Extraia critérios imobiliários em JSON. Texto: " + query
            }).encode("utf-8")
            request = urllib.request.Request(
                url, data=payload, headers=headers, method="POST"
            )
            with urllib.request.urlopen(request, timeout=20) as response:
                result = json.loads(response.read(65536))
            return self.reply(200, {"result": result})
        except (ValueError, TypeError, json.JSONDecodeError):
            return self.reply(400, {"error": "Invalid request"})
        except Exception:
            return self.reply(502, {"error": "Unable to process request"})


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    print(f"Demo: http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
