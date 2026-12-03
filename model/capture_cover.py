"""Render the painted cover illustration (model/cover_art.html) to figures/backgrounds/bg_cover_art.jpg.

    python model/capture_backgrounds.py figures/backgrounds disc    # the globe it paints in
    python model/capture_cover.py
"""
import base64
import functools
import http.server
import io
import socketserver
import threading
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "backgrounds" / "bg_cover_art.jpg"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


httpd = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=httpd.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    pg.on("pageerror", lambda e: print("pageerror:", e))
    pg.goto(f"http://127.0.0.1:{httpd.server_address[1]}/model/cover_art.html")
    pg.wait_for_function("window.__ready === true", timeout=180000)
    data = pg.evaluate("document.getElementById('c').toDataURL('image/png')").split(",", 1)[1]
    b.close()
httpd.shutdown()
Image.open(io.BytesIO(base64.b64decode(data))).convert("RGB").resize((1920, 1080), Image.LANCZOS).save(OUT, quality=92)
print("wrote", OUT)
