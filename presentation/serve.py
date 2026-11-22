"""Local HTTP Server for 3D WebGL Spatial Briefing."""
import http.server
import os
import socketserver
import sys
from pathlib import Path

PORT = 8080
PRESENTATION_DIR = Path(__file__).resolve().parent


class CustomHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PRESENTATION_DIR), **kwargs)

    def end_headers(self):
        # Enable CORS and caching headers for modules and assets
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        super().end_headers()

    def guess_type(self, path):
        if str(path).endswith(".js"):
            return "application/javascript"
        if str(path).endswith(".json"):
            return "application/json"
        if str(path).endswith(".css"):
            return "text/css"
        return super().guess_type(path)


def serve(port: int = PORT) -> None:
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("0.0.0.0", port), CustomHandler) as httpd:
        print(f"[HTTP SERVER] Serving 3D Presentation on http://localhost:{port} (Root: {PRESENTATION_DIR})")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[HTTP SERVER] Shutting down.")


if __name__ == "__main__":
    p = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    serve(p)
