"""Build the presenting copy of the deck: one HTML file that needs no internet and no installs.

    python deck/build_present.py

Writes deck/OrbitalCurbside_present.html with every slide, image and font inside the file. The
pitch clip (video/OrbitalCurbside_pitch.mp4) is inside too, on the demo slide. It plays one step per
press of Next and holds the last frame of each step until you press again (A plays it straight
through, S skips it). Open the file in Chrome or Edge, press F for full screen, and use the arrow
keys or a clicker.

The PDF from build_deck.py is still the copy to upload: a PDF cannot play video.
"""
import base64
import json
import pathlib
import re
import urllib.request

from build_deck import BLOBS, CSS, HERE

VIDEO = HERE.parent / "video" / "OrbitalCurbside_pitch.mp4"
VIDEO_SLIDE = "demo"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
MIME = {".jpg": "image/jpeg", ".png": "image/png"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read()


def data_uri(path):
    return f"data:{MIME[path.suffix]};base64,{base64.b64encode(path.read_bytes()).decode()}"


def fonts_css(deck):
    """The deck's web fonts with every font file inlined, so the page works offline."""
    out = []
    for face in deck["faces"].values():
        css = get(face["href"]).decode()
        css = re.sub(r"url\((https://[^)]+\.woff2)\)",
                     lambda m: f"url(data:font/woff2;base64,{base64.b64encode(get(m.group(1))).decode()})", css)
        out.append(css)
    return "\n".join(out)


PLAYER_CSS = """
html, body { height: 100%; overflow: hidden; background: #000; }
#stage { position: fixed; left: 50%; top: 50%; width: 1920px; height: 1080px; transform-origin: 0 0; }
section { position: absolute; left: 0; top: 0; visibility: hidden; }
section.on { visibility: visible; }
#film { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; background: #000;
  z-index: 5; display: none; }
#film.on { display: block; }
#ticks { position: absolute; right: 112px; bottom: 56px; z-index: 6; display: none; gap: 8px; }
#ticks.on { display: flex; }
#ticks i { width: 34px; height: 5px; background: rgba(255,255,255,0.3); }
#ticks i.done { background: #FFD21F; }
#hint { position: absolute; right: 112px; top: 60px; z-index: 4; font: 600 22px 'Barlow', Arial, sans-serif;
  letter-spacing: 1px; color: #FFD21F; display: none; }
#hint.on { display: block; }
body.idle { cursor: none; }
"""

# On the clip slide, Next plays one step of the clip and then holds its last frame until Next is
# pressed again, so the presenter decides when each part plays and can talk over the still frame.
PLAYER_JS = """
const slides = [...document.querySelectorAll('section')], stage = document.getElementById('stage');
const film = document.getElementById('film'), ticks = document.getElementById('ticks'), hint = document.getElementById('hint');
const VIDEO_AT = slides.findIndex((s) => s.id === '%(slide)s');
const CLIP = %(clip)s;                    // {fps, steps: [{name, end}]}
const ENDS = CLIP.steps.map((s) => s.end - 0.5 / CLIP.fps);     // stop on the last frame of each step
let at = 0, filmOk = false, step = 0, target = null, straight = false;
function fit() {
  const k = Math.min(innerWidth / 1920, innerHeight / 1080);
  stage.style.transform = `scale(${k}) translate(-50%%, -50%%)`;
}
function paint() {
  const live = at === VIDEO_AT && filmOk;
  film.classList.toggle('on', live && step > 0);
  ticks.classList.toggle('on', live && step > 0);
  hint.classList.toggle('on', live && step === 0);
  [...ticks.children].forEach((t, k) => t.classList.toggle('done', k < step));
}
function hold(time) { film.pause(); target = null; straight = false; film.currentTime = time; }
function watch() {                        // stop exactly where the current step ends
  if (target !== null && film.currentTime >= target) { const t = target; hold(t); }
  requestAnimationFrame(watch);
}
function playStep() {                     // play the next step, then wait
  film.currentTime = step === 0 ? 0 : ENDS[step - 1];
  step += 1; target = ENDS[step - 1]; paint();
  film.play().catch(() => { filmOk = false; step = 0; paint(); });
}
function show(n) {
  at = Math.max(0, Math.min(slides.length - 1, n));
  slides.forEach((s, k) => s.classList.toggle('on', k === at));
  film.pause(); target = null; straight = false; step = 0; paint();
  history.replaceState(null, '', '#' + (at + 1));
}
function next() {
  if (at !== VIDEO_AT || !filmOk) return show(at + 1);
  if (target !== null) return hold(straight ? ENDS[ENDS.length - 1] : target);   // pressed mid-step: jump to its end
  if (step < ENDS.length) return playStep();
  show(at + 1);
}
function prev() {
  if (at !== VIDEO_AT || !filmOk || step === 0) return show(at - 1);
  step -= 1;
  if (step === 0) { film.pause(); target = null; } else hold(ENDS[step - 1]);
  paint();
}
addEventListener('keydown', (e) => {
  if (['ArrowRight', 'ArrowDown', 'PageDown', ' ', 'Enter'].includes(e.key)) { e.preventDefault(); next(); }
  else if (['ArrowLeft', 'ArrowUp', 'PageUp', 'Backspace'].includes(e.key)) { e.preventDefault(); prev(); }
  else if (e.key === 'Home') show(0);
  else if (e.key === 'End') show(slides.length - 1);
  else if (e.key === 'p' || e.key === 'P') { if (film.classList.contains('on') && target !== null) film.paused ? film.play() : film.pause(); }
  else if (e.key === 'a' || e.key === 'A') {       // play the whole clip straight through, no stops
    if (at === VIDEO_AT && filmOk) { film.currentTime = 0; step = ENDS.length; straight = true; target = ENDS[step - 1]; paint(); film.play(); }
  }
  else if (e.key === 's' || e.key === 'S') { if (at === VIDEO_AT) show(at + 1); }   // skip the clip
  else if (e.key === 'f' || e.key === 'F') { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen(); }
});
addEventListener('click', next);
addEventListener('resize', fit);
let idle; addEventListener('mousemove', () => { document.body.classList.remove('idle'); clearTimeout(idle); idle = setTimeout(() => document.body.classList.add('idle'), 2000); });
film.addEventListener('error', () => { filmOk = false; paint(); });   // then the still slide shows
const b64 = document.getElementById('filmData');
if (b64) {                              // the clip travels inside this file; hand it to the player as a blob
  const bin = atob(b64.textContent.trim()), buf = new Uint8Array(bin.length);
  for (let k = 0; k < bin.length; k++) buf[k] = bin.charCodeAt(k);
  film.src = URL.createObjectURL(new Blob([buf], { type: 'video/mp4' }));
  filmOk = true;
  ticks.innerHTML = ENDS.map(() => '<i></i>').join('');
}
fit(); show((parseInt(location.hash.slice(1), 10) || 1) - 1); watch();
"""


def main():
    deck = json.loads((HERE / "deck.json").read_text())
    sections = []
    for sid in deck["order"]:
        s = (HERE / "slides" / f"{sid}.html").read_text()
        for blob, name in BLOBS.items():
            if f"/_blob/{blob}" in s:
                s = s.replace(f"/_blob/{blob}", data_uri(HERE / "assets" / name))
        sections.append(re.sub(r"<aside>.*?</aside>", "", s, flags=re.S))
    css = CSS
    for name in ("grain_dark.png", "grain_light.png"):
        css = css.replace(f"url(assets/{name})", f"url({data_uri(HERE / 'assets' / name)})")
    has_video = VIDEO.exists() and VIDEO.with_suffix(".json").exists()
    clip = VIDEO.with_suffix(".json").read_text() if has_video else '{"fps": 24, "steps": []}'
    film = (f'<script id="filmData" type="application/octet-stream">{base64.b64encode(VIDEO.read_bytes()).decode()}'
            f'</script>') if has_video else ""
    out = HERE / "OrbitalCurbside_present.html"
    out.write_text(
        f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>{deck['title']}</title>"
        f"<style>{fonts_css(deck)}{css}{PLAYER_CSS}</style></head><body><div id='stage'>{''.join(sections)}"
        f"<video id='film' muted playsinline preload='auto'></video><div id='ticks'></div>"
        f"<p id='hint'>NEXT: PLAY THE TRIP, STEP BY STEP</p></div>{film}"
        f"<script>{PLAYER_JS % {'slide': VIDEO_SLIDE, 'clip': clip}}</script></body></html>")
    print(f"built {out.name}: {len(sections)} slides, video {'inside' if has_video else 'MISSING'}, "
          f"{out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
