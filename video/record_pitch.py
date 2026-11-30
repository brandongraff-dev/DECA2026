"""Render the one-minute pitch video: the truck's journey as a cinematic cut (model/index.html#cine).

    python video/record_pitch.py [out.mp4]

No panels, big captions, silent on purpose (narrate it live). It is the clip embedded in the
presenting copy of the deck (deck/build_present.py). Frames are rendered in headless Chromium
with software WebGL by several workers at once, then encoded with ffmpeg. About 30-40 minutes.
"""
import base64
import functools
import http.server
import os
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W, H = 1280, 720
FPS = int(os.environ.get("VIDEO_FPS", 24))      # VIDEO_FPS=2 for a quick test
WORKERS = int(os.environ.get("VIDEO_WORKERS", 4))
WAIT_RENDER = "() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def worker(index: int, frames_dir: Path):
    from playwright.sync_api import sync_playwright
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "model")))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium",
                              args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                    "--ignore-gpu-blocklist"])
        page = b.new_page(viewport={"width": W, "height": H})
        cdp = page.context.new_cdp_session(page)
        page.goto(f"http://127.0.0.1:{httpd.server_address[1]}/index.html#cine")
        page.wait_for_function("window.__ready === true", timeout=120000)
        page.wait_for_timeout(1500)
        n = int(page.evaluate("window.__cineTotal()") * FPS)
        for k in range(index, n, WORKERS):                       # every WORKERS-th frame
            out = frames_dir / f"f{k:05d}.jpg"
            if out.exists():
                continue
            page.evaluate(f"() => window.__setJourney({k / FPS + 0.001})")
            page.evaluate(WAIT_RENDER)
            data = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 93})["data"]
            tmp = out.with_suffix(".part"); tmp.write_bytes(base64.b64decode(data)); tmp.rename(out)
            if (k // WORKERS) % 40 == 0:
                print(f"  worker {index}: frame {k}/{n}", flush=True)
        b.close()
    httpd.shutdown()


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "video" / "OrbitalCurbside_pitch.mp4"
    frames = Path(os.environ.get("VIDEO_FRAMES", tempfile.mkdtemp(prefix="pitch_frames_")))
    frames.mkdir(parents=True, exist_ok=True)
    procs = [subprocess.Popen([sys.executable, __file__, "--worker", str(i), str(frames)]) for i in range(WORKERS)]
    if any(p.wait() for p in procs):
        sys.exit("a render worker failed; run again with VIDEO_FRAMES=%s to resume" % frames)
    n = len(list(frames.glob("f*.jpg")))
    dur = n / FPS
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(frames / "f%05d.jpg"),
                    "-vf", f"fade=t=in:st=0:d=0.6,fade=t=out:st={dur - 0.8:.2f}:d=0.8",
                    "-c:v", "libx264", "-profile:v", "main", "-level", "4.0", "-pix_fmt", "yuv420p", "-crf", "21",
                    "-preset", "slow", "-movflags", "+faststart", str(out)], check=True)
    if "VIDEO_FRAMES" not in os.environ:
        shutil.rmtree(frames)
    print(f"wrote {out} ({n} frames, {dur:.0f} s, {out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[1] == "--worker":
        worker(int(sys.argv[2]), Path(sys.argv[3]))
    else:
        main()
