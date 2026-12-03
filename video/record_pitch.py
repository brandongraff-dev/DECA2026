"""Render the pitch clip: one trip in ten short steps, from launch to the tenth stop.

    python video/record_pitch.py

Writes, in video/:
  OrbitalCurbside_pitch.mp4    the clip (about 40 s, silent, captions on screen)
  OrbitalCurbside_pitch.json   where each step ends, so the deck can stop there and wait for you
  OrbitalCurbside_pitch.gif    a short loop of the pickup itself, for PowerPoint or Google Slides

In the presenting copy of the deck (deck/build_present.py) the clip sits on slide 15 and plays one
step per press of Next. The shots come from the cinematic cut of the 3D model
(model/index.html#cine); STEPS below picks the moments and how fast each one plays.
Frames are rendered in headless Chromium with software WebGL by several workers, then encoded
with ffmpeg. About 20 minutes.
"""
import base64
import functools
import json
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
# Each step: a name, then its shots as (start, end) in seconds of the cinematic cut plus how long
# the shot lasts in the clip. The clip stops on the last frame of every step.
STEPS = [
    ("Launch", [(0.4, 4.97, 4.0)]),
    ("Unfold", [(5.2, 10.97, 4.6)]),
    ("Climb", [(11.2, 17.97, 4.2)]),
    ("Meet stop 1", [(18.3, 21.0, 2.4), (22.5, 27.9, 3.2)]),
    ("Grab it", [(28.6, 33.5, 3.8)]),
    ("Clip on a kit", [(33.9, 38.4, 4.6)]),
    ("Fire the kit", [(42.3, 48.2, 4.0)]),
    ("It burns up", [(48.6, 52.9, 3.4)]),
    ("Drive on", [(54.3, 62.0, 4.4)]),
    ("Ten pickups", [(62.2, 63.95, 1.8)]),
]
GIF_STEPS = range(3, 10)                         # the gif loops the pickup itself


def frame_times():
    """Cine time of every frame, and the frame number just past the end of each step."""
    times, ends = [], []
    for _, shots in STEPS:
        for a, b, d in shots:
            n = round(d * FPS)
            times += [a + (b - a) * k / (n - 1) for k in range(n)]
        ends.append(len(times))
    return times, ends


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
        times, _ = frame_times(); n = len(times)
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
    times, ends = frame_times()
    n = len(list(frames.glob("f*.jpg")))
    assert n == len(times), f"expected {len(times)} frames, found {n}"
    src = ["-framerate", str(FPS), "-i", str(frames / "f%05d.jpg")]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *src, "-g", str(FPS // 2),
                    "-c:v", "libx264", "-profile:v", "main", "-level", "4.0", "-pix_fmt", "yuv420p", "-crf", "20",
                    "-preset", "slow", "-movflags", "+faststart", str(out)], check=True)
    out.with_suffix(".json").write_text(json.dumps(
        {"fps": FPS, "steps": [{"name": name, "end": e / FPS} for (name, _), e in zip(STEPS, ends)]}, indent=1) + "\n")
    gif = out.with_suffix(".gif")
    a, b = ends[GIF_STEPS[0] - 1], ends[GIF_STEPS[-1]]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-start_number", str(a),
                    "-i", str(frames / "f%05d.jpg"), "-frames:v", str(b - a), "-filter_complex",
                    "setpts=PTS/1.6,fps=10,scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=200:stats_mode=diff[p];"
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
