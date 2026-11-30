"""Render the short pitch clip: one pickup, start to finish, in about 16 seconds, as a loop.

    python video/record_pitch.py

Writes video/OrbitalCurbside_pitch.mp4 (plays on a loop inside slide 15 of the presenting copy of
the deck, see deck/build_present.py) and video/OrbitalCurbside_pitch.gif (drops into PowerPoint or
Google Slides). Silent, with captions on screen. The shots come from the cinematic cut of the 3D
model (model/index.html#cine); SHOTS below picks the moments and how fast each one plays.
Frames are rendered in headless Chromium with software WebGL by several workers, then encoded
with ffmpeg. About 10 minutes.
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
# (start, end) in seconds of the cinematic cut, and how long the shot lasts in the clip
SHOTS = [
    (18.3, 21.0, 2.0),    # over the truck's shoulder: there is the old rocket stage
    (29.0, 33.5, 2.5),    # the arm grabs it and the spin stops
    (33.9, 38.4, 3.0),    # close-up: a kit clips on
    (42.5, 48.0, 2.5),    # the truck backs off and the kit fires
    (49.0, 52.8, 2.0),    # weeks later it burns up
    (54.3, 62.0, 2.6),    # the other nine stops, counted
    (62.2, 63.9, 2.0),    # ten pickups, one trip, the price
]


def frame_times():
    out = []
    for a, b, d in SHOTS:
        n = round(d * FPS)
        out += [a + (b - a) * k / n for k in range(n)]
    return out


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
        times = frame_times(); n = len(times)
        for k in range(index, n, WORKERS):                       # every WORKERS-th frame
            out = frames_dir / f"f{k:05d}.jpg"
            if out.exists():
                continue
            page.evaluate(f"() => window.__setJourney({times[k]:.4f})")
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
    assert n == len(frame_times()), f"expected {len(frame_times())} frames, found {n}"
    src = ["-framerate", str(FPS), "-i", str(frames / "f%05d.jpg")]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *src,
                    "-c:v", "libx264", "-profile:v", "main", "-level", "4.0", "-pix_fmt", "yuv420p", "-crf", "20",
                    "-preset", "slow", "-movflags", "+faststart", str(out)], check=True)
    gif = out.with_suffix(".gif")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *src, "-filter_complex",
                    "fps=12,scale=800:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=200:stats_mode=diff[p];"
                    "[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle", "-loop", "0", str(gif)],
                   check=True)
    if "VIDEO_FRAMES" not in os.environ:
        shutil.rmtree(frames)
    print(f"wrote {out.name} ({n / FPS:.1f} s, {out.stat().st_size / 1e6:.1f} MB) and {gif.name} "
          f"({gif.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[1] == "--worker":
        worker(int(sys.argv[2]), Path(sys.argv[3]))
    else:
        main()
