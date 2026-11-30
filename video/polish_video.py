"""Post-production for the demo video: no re-rendering of the 3D frames needed.

Takes the raw 2:35 screen render made by record_video.py and produces
  OrbitalCurbside_demo.mp4        the full video, with cinematic title/chapter/end cards (slow-zoom Earth plates),
                                  a caption telling you what to look at, a chapter progress bar, crossfades
  OrbitalCurbside_demo_slide.mp4  a ~70 s cut for the pitch deck's demo slide (under the 20 MB slide-clip limit)

    python video/record_video.py video/raw.mp4      # once, ~80 min, only if you need to re-render
    python video/polish_video.py video/raw.mp4      # ~2 min

Source-time map of the raw render (24 fps): intro 0-4 | cards 4-7, 18-21, 34-37, 61-64, 72-75 |
orbit sim 7-18 (all objects), 21-34 (Earth steers), 37-61 (the route), 64-72 (the money) |
3D journey 75-150 (chapters 7/7/12/13/15/13/8 s) | end 150-155.
"""
import json
import subprocess
import sys
import urllib.parse
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
VID = ROOT / "video"
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else VID / "raw.mp4"
OUTDIR = Path(sys.argv[2]) if len(sys.argv) > 2 else VID
TMP = Path(sys.argv[3]) if len(sys.argv) > 3 else VID / "_tmp"
TMP.mkdir(exist_ok=True)
ONLY = sys.argv[4] if len(sys.argv) > 4 else ""   # e.g. "slide" builds just the deck cut
W, H, FPS, XF = 1280, 720, 24, 0.5            # size, frame rate, crossfade length (s)
BG = ROOT / "figures" / "backgrounds"

# ------------------------------------------------------------------ the pieces
# kind "card": a title card over a slowly zooming Earth plate (bg = plate file), seconds = length
# kind "src":  part of the raw render (start s, length s)
CAPS = {   # caption text is what to LOOK AT; every number is already in the deck
    "all":   ("1 of 5 · What's up there", "<span>47,000</span> tracked objects. About two in three are junk."),
    "steer": ("2 of 5 · Earth does the steering", "Earth's bulge slowly swings every orbit around. Lower orbits swing faster."),
    "route": ("3 of 5 · One truck, ten stops", "It parks, lets Earth line the next stage up, then <span>hops over</span>."),
    "route2": ("The route", "One truck parks, lets Earth line the next stage up, then <span>hops over</span>."),
    "money": ("4 of 5 · The money", "<span>$12.2M</span> per piece, launch included, vs $40–93M today."),
    "launch":  ("Launch", "Rides along on a shared SpaceX rideshare launch."),
    "deploy":  ("Separate and unfold", "Springs off the rideshare and unfolds its solar wings."),
    "climb":   ("Climb and line up", "About <span>80 days</span> of gentle electric thrust to the first stop."),
    "approach": ("Meet the first stage", "An old Indian <span>PSLV</span> rocket stage, tumbling slowly."),
    "tag":     ("Tag it", "The arm grabs the stage, stops its spin, and latches on a <span>rocket kit</span>."),
    "deorbit": ("Send it down", "The kit fires. The old stage drops and <span>burns up</span>."),
    "driveon": ("Drive on", "Stop 1 of 10 done. The truck drives to the next one."),
}


def src(start, length, cap=None, cap_at=0.6, cap_len=None, chapters=None):
    # dur excludes the XF seconds that overlap the next piece, so the clip plays exactly start .. start+length of the raw render
    return dict(kind="src", start=start, dur=length - XF, cap=cap, cap_at=cap_at, cap_len=cap_len or length - cap_at - 1.0, chapters=chapters)


JOURNEY_CH = [("launch", 7), ("deploy", 7), ("climb", 12), ("approach", 13), ("tag", 15), ("deorbit", 13), ("driveon", 8)]


def journey_caps(start, selection=None):
    """Captions for the 3D journey: one per chapter, timed to the chapter's place in the raw render."""
    out, t = [], 0.0
    for key, d in JOURNEY_CH:
        out.append((key, t, d))
        t += d
    return out


FULL = [
    dict(kind="card", dur=4.5, bg="bg_horizon", eye="DECA Innovation Plan · Demo", title="Orbital <span>Curbside</span>",
         sub="The garbage truck for space. One spacecraft, ten pickups per trip, and Earth does the steering.",
         foot="Real orbits from the public catalogue (CelesTrak, 16 Oct 2026). Truck: concept design sized by our model, not a flight design."),
    dict(kind="card", dur=3, bg="bg_debris", eye="Chapter 1", step=1, title="What's up <span>there</span>",
         sub="Every tracked object in low orbit, from this October's catalogue."),
    src(7, 11, "all"),
    dict(kind="card", dur=3, bg="bg_lanes", eye="Chapter 2", step=2, title="Earth does the <span>steering</span>",
         sub="Earth's bulge slowly swings every orbit around. Lower orbits swing faster."),
    src(21, 13, "steer"),
    dict(kind="card", dur=3, bg="bg_globe", eye="Chapter 3", step=3, title="One truck, <span>ten stops</span>",
         sub="Our first route: 10 old rocket stages from the US, India and France."),
    src(37, 24, "route", cap_len=22),
    dict(kind="card", dur=3, bg="bg_night", eye="Chapter 4", step=4, title="The <span>money</span>",
         sub="Same job, two ways: one mission per piece, or one truck for ten."),
    src(64, 8, "money", cap_len=6.5),
    dict(kind="card", dur=3, bg="bg_limb", eye="Chapter 5", step=5, title="Up close: <span>one pickup</span>",
         sub="Launch, climb, grab an old rocket stage, attach a kit, send it down to burn up."),
    src(75, 75, chapters=journey_caps(75)),
    dict(kind="card", dur=6, bg="bg_horizon", eye="Orbital Curbside", title="$12.2M <span>per piece</span>",
         sub="vs $40–93M for one custom mission per piece today. Our model's estimate, launch included.",
         stats=[["10", "old stages removed", 0], ["490", "days, launch to last stop", 0], ["198 kg", "of xenon fuel", 0]], statsTop=470, qr=True,
         foot="Sources and assumptions: see the pitch deck bibliography and appendix."),
]

SLIDE = [   # ~70 s: the route, then the best of the 3D journey
    dict(kind="card", dur=3.5, bg="bg_horizon", eye="Live demo", title="One trip: <span>10 pickups</span>", top=250,
         sub="Real orbits. Real catalogue. 16 months."),
    src(37, 24, "route2", cap_len=22),
    src(89, 6, chapters=[("climb", 0, 6)]),
    src(101, 6, chapters=[("approach", 0, 6)]),
    src(114, 15, chapters=[("tag", 0, 15)]),
    src(131, 8, chapters=[("deorbit", 0, 8)]),
    src(142, 6, chapters=[("driveon", 0, 6)]),
    dict(kind="card", dur=5, bg="bg_horizon", eye="Orbital Curbside", title="$12.2M <span>per piece</span>", top=250,
         sub="vs $40–93M today. Launch included.", foot="Our model's estimate: see the appendix."),
]


# ------------------------------------------------------------------ overlays rendered in Chromium
def render_overlays(pieces, page):
    def shot(html, hash_, out):
        page.goto("about:blank")      # a hash-only change would not re-run the page script
        page.goto(f"{(VID / html).as_uri()}#" + urllib.parse.quote(json.dumps(hash_)))
        page.wait_for_function("window.__ready === true")
        page.wait_for_timeout(250)
        page.screenshot(path=str(out), omit_background=True)

    for i, p in enumerate(pieces):
        if p["kind"] == "card":
            args = {k: p[k] for k in ("eye", "title", "sub", "foot", "step", "stats", "statsTop", "qr", "top") if k in p}
            p["png"] = TMP / f"card_{p['title'][:12].replace(' ', '_').replace('<', '').replace('>', '').replace('/', '')}_{i}.png"
            shot("card2.html", args, p["png"])
            # downsize/crop the Earth plate for the zoom
            im = Image.open(BG / f"{p['bg']}.jpg").convert("RGB")
            p["bgfile"] = TMP / f"{p['bg']}_wide.jpg"
            im.resize((3200, 1800), Image.LANCZOS).save(p["bgfile"], quality=92)
        else:
            caps = []
            if p["cap"]:
                eye, t = CAPS[p["cap"]]
                caps.append((eye, t, p["cap_at"], p["cap_at"] + p["cap_len"]))
            for key, rel, d in (p["chapters"] or []):
                eye, t = CAPS[key]
                caps.append((eye, t, rel + 0.7, rel + d - 0.6))
            p["caps"] = []
            for j, (eye, t, a, b) in enumerate(caps):
                f = TMP / f"cap_{i}_{j}.png"
                shot("caption.html", {"eye": eye, "t": t}, f)
                p["caps"].append((f, a, b))


# ------------------------------------------------------------------ the ffmpeg graph
def build(pieces, out, crf, cap):
    inputs, fg, labels = [], [], []

    def nin():                      # index of the next -i input (inputs holds ffmpeg args, not files)
        return inputs.count("-i")

    n = len(pieces)
    for i, p in enumerate(pieces):
        d = p["dur"] + (XF if i < n - 1 else 0)          # each clip runs XF longer so the crossfade has frames to blend
        if p["kind"] == "card":
            frames = int(round(d * FPS))
            a = nin(); inputs += ["-i", str(p["bgfile"])]
            b = nin(); inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", str(p["png"])]
            fg.append(f"[{a}:v]zoompan=z='1+0.06*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},format=yuv420p[z{i}]")
            fg.append(f"[{b}:v]format=rgba,fade=in:st=0.25:d=0.7:alpha=1[t{i}]")
            fg.append(f"[z{i}][t{i}]overlay=0:0:format=auto,format=yuv420p,setsar=1,fps={FPS},settb=AVTB,setpts=PTS-STARTPTS[c{i}]")
        else:
            a = nin(); inputs += ["-ss", f"{p['start']:.3f}", "-t", f"{d:.3f}", "-i", str(SRC)]
            fg.append(f"[{a}:v]scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS},format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[c{i}]")
        labels.append(f"c{i}")
    # crossfade chain
    starts = [0.0]
    cur = "c0"
    acc = pieces[0]["dur"]
    for i in range(1, n):
        fg.append(f"[{cur}][c{i}]xfade=transition=fade:duration={XF}:offset={acc:.3f}[x{i}]")
        starts.append(acc)
        cur = f"x{i}"
        acc += pieces[i]["dur"]
    total = acc
    # captions + progress bar
    for i, p in enumerate(pieces):
        for (f, a, b) in p.get("caps", []):
            s, e = starts[i] + a, starts[i] + b          # a, b are seconds into the raw clip
            k = nin(); inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{e - s:.2f}", "-i", str(f)]
            fg.append(f"[{k}:v]format=rgba,fade=in:st=0:d=0.45:alpha=1,fade=out:st={e - s - 0.45:.2f}:d=0.45:alpha=1,setpts=PTS+{s:.3f}/TB[k{k}]")
            fg.append(f"[{cur}][k{k}]overlay=0:0:eof_action=pass:format=auto[o{k}]")
            cur = f"o{k}"
    bar = TMP / "bar.png"
    Image.new("RGBA", (W, 5), (255, 122, 46, 255)).save(bar)
    kb = nin(); inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{total:.2f}", "-i", str(bar)]
    fg.append(f"[{cur}]drawbox=x=0:y={H - 5}:w={W}:h=5:color=white@0.14:t=fill[g0]")
    fg.append(f"[g0][{kb}:v]overlay=x='-{W}+{W}*t/{total:.3f}':y={H - 5}:format=auto[g1]")
    fg.append(f"[g1]fade=in:st=0:d=0.6,fade=out:st={total - 0.9:.2f}:d=0.9,unsharp=5:5:0.35:3:3:0.0,format=yuv420p[v]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-stats", *inputs, "-filter_complex", ";".join(fg), "-map", "[v]",
           "-c:v", "libx264", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p", "-crf", str(crf), "-maxrate", cap, "-bufsize", str(int(cap[:-1]) * 2) + "k", "-preset", "medium",
           "-movflags", "+faststart", "-an", str(out)]
    print(f"building {out.name}: {total:.1f} s, {n} pieces", flush=True)
    subprocess.run(cmd, check=True)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    page = b.new_page(viewport={"width": W, "height": H})
    for name, pieces, crf, cap in (("OrbitalCurbside_demo.mp4", FULL, 27, "1500k"), ("OrbitalCurbside_demo_slide.mp4", SLIDE, 26, "1900k")):
        if ONLY and ONLY not in name:
            continue
        render_overlays(pieces, page)
        build(pieces, OUTDIR / name, crf, cap)
    b.close()
for f in OUTDIR.glob("OrbitalCurbside_demo*.mp4"):
    print(f.name, round(f.stat().st_size / 1e6, 1), "MB")
