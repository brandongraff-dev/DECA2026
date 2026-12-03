"""Build a standalone copy of the pitch deck from deck/slides/*.html.

Outputs (in deck/):
  OrbitalCurbside_deck.html   all 20 slides, local images (fonts from Google Fonts if online)
  OrbitalCurbside_deck.pdf    1920x1080 pages, fonts embedded (works offline; bring on USB)
  speaker_notes.md            the word-for-word script for every slide

The slide design is written by deck/make_slides.py; run that first if you change the design.
Run: .venv/bin/python deck/build_deck.py
"""
import html
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent

# uploaded-asset id -> local file in deck/assets
BLOBS = {
    "22f05438ce0cbbffd3c66adfeab7de52": "benchmark_jpl.png",
    "301cfd22b385c2d7442a83cd2d463336": "problem_close.png",
    "57ea65aa645e772d65ad33cf6ff14895": "population.png",
    "59188352adb4a89141f5a37a44906225": "truck.png",
    "79154d65dd812c00d603007ed476b5bc": "belt.png",
    "a34e7e3c9f8ae33ba2a3e85e2965371d": "qr_demo.png",
    "a9b1630e2b13f2f52cadfa6c58727b48": "wait_vs_burn.png",
    "d8ebdef4c8b76418695354a601dad630": "truck_close.png",
    "dae0be946fe8ed361c01fc941ae1154f": "scaling.png",
    "ec3c3bfbb793325e6406c39c8a7d2686": "tornado.png",
    "a25cc5bdef8c6866880709bb1cf5b4c8": "model_tag.png",
    "0017842c48f57393f1ecf898d7173776": "model_truck.png",
    "067fb47714ecee436d438a0d0491d9a5": "model_reentry.png",
    "83f72b75855657a5c62e110f07020266": "scaling.png",
    "3c397a80a1dd28979d356efa63369396": "tornado.png",
    "9bb06939db0f6ad40069026aa4d628ff": "bg_horizon.jpg",
    "95c94fb048f564a93d205bfdb2567a35": "bg_night.jpg",
    "955145882e7c133388a4eab6a5e867bb": "bg_globe.jpg",
    "2fcdc920e3eef9b2e61a9316b3def59d": "bg_debris.jpg",
    "c98a1cf573b756f54463d09b34455832": "bg_lanes.jpg",
    "c5e32a1d0fd60ef05c11aa509fb58585": "bg_limb.jpg",
    "e48f27c9ce56b2289acbf9ad28754204": "journey_deploy.jpg",
    "0ad6a98d6bfcf988c5f044a88f9de36e": "journey_climb.jpg",
    "849bb31310e5c29d81df36dfe0f59d13": "journey_latched.jpg",
    "e5469e7698611e387c19c7541be6518f": "journey_smoke.jpg",
    "0c6f103207ed312c367bd755e27c96ff": "truck_hero.jpg",
    "7db19cceb6252ff6e5fc7df2b49e1f03": "journey_grip.jpg",
    "local-journey-closing": "journey_closing.jpg",     # added locally (never uploaded to the old Slides artifact)
    "local-journey-reentry": "journey_reentry.jpg",
    "local-founder": "founder.jpg",
    "local-journey_launch": "journey_launch.jpg",
    "local-journey_driveon": "journey_driveon.jpg",
    "local-journey_deploy_big": "journey_deploy_big.jpg",
    "local-journey_climb_big": "journey_climb_big.jpg",
    "local-journey-burn": "journey_burn.jpg",
    "local-journey-latched-big": "journey_latched_big.jpg",
    "local-bg-cover": "bg_cover.jpg",
    "local-baked-cover": "baked_cover.jpg",
    "local-baked-title": "baked_title.jpg",
    "local-baked-junk": "baked_junk.jpg",
    "local-baked-secret": "baked_secret.jpg",
    "local-baked-truck": "baked_truck.jpg",
}

CSS = """
@page { size: 1920px 1080px; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { background: #000000; }
section { position: relative; width: 1920px; height: 1080px; overflow: hidden; page-break-after: always; break-after: page; }
section aside { display: none; }
section > :not([style*="position:absolute"]) { position: relative; }
img { display: block; }
table { width: 100%; border-collapse: collapse; }
th { text-align: left; font-weight: 600; padding: 14px 18px; border-bottom: 2px solid currentColor; }
td { padding: 14px 18px; vertical-align: top; border-bottom: 1px solid rgba(128,128,128,0.25); line-height: 1.3; }
u { text-decoration-color: #E8620C; text-decoration-thickness: 4px; text-underline-offset: 8px; }
section::after { content: ""; position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; pointer-events: none;
  background: url(assets/grain_dark.png); }
section[data-theme="light"]::after { background: url(assets/grain_light.png); }
"""


def main():
    deck = json.loads((HERE / "deck.json").read_text())
    faces = "".join(f'<link rel="stylesheet" href="{f["href"]}">' for f in deck["faces"].values())
    sections, notes = [], [f"# {deck['title']}: speaker notes\n",
                           "Word-for-word scripts. Text in [brackets] is a stage cue, not spoken. "
                           "\"Q&A backup\" lines are for judge questions.\n"]
    for i, sid in enumerate(deck["order"], 1):
        s = (HERE / "slides" / f"{sid}.html").read_text()
        for blob, name in BLOBS.items():
            s = s.replace(f"/_blob/{blob}", f"assets/{name}")
        assert "/_blob/" not in s, f"unmapped image on slide {sid}"
        sections.append(s)
        m = re.search(r"<aside>(.*?)</aside>", s, re.S)
        notes.append(f"\n## Slide {i}: {sid}\n\n{html.unescape(m.group(1)).strip() if m else '(no notes)'}\n")
    out = HERE / "OrbitalCurbside_deck.html"
    out.write_text(f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>{deck['title']}</title>"
                   f"{faces}<style>{CSS}</style></head><body>{''.join(sections)}</body></html>")
    (HERE / "speaker_notes.md").write_text("".join(notes))

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto(out.as_uri(), wait_until="networkidle")
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(500)
        pg.pdf(path=str(HERE / "OrbitalCurbside_deck.pdf"), width="1920px", height="1080px",
               print_background=True, prefer_css_page_size=True)
        b.close()
    print("built", out.name, "+ pdf +", len(deck["order"]), "slides of notes")


if __name__ == "__main__":
    main()
