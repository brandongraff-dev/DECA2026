"""Write the 20 slide files in deck/slides/ (the visual design lives here).

Speaker notes are kept: each slide's <aside> is read from the existing file and
written back unchanged. After running this, run deck/build_deck.py for the PDF.

Design rules (so the deck reads as hand-made, not templated):
  - flat black backgrounds with film grain; white slides for tables and lists
  - black, white and grey with yellow for us; shading is painted into the pictures (see baked())
  - no boxes around text: hairline rules, real tables, bars drawn to scale
  - Earth renders only where the picture is the point
  - a few short typed notes with arrows where a presenter would point

Run: .venv/bin/python deck/make_slides.py
"""
import json
import math
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent

IMG = {  # local asset -> uploaded-asset id used in the slide files (see build_deck.BLOBS)
    "bg_horizon.jpg": "9bb06939db0f6ad40069026aa4d628ff",
    "bg_debris.jpg": "2fcdc920e3eef9b2e61a9316b3def59d",
    "bg_lanes.jpg": "c98a1cf573b756f54463d09b34455832",
    "journey_deploy.jpg": "e48f27c9ce56b2289acbf9ad28754204",
    "journey_climb.jpg": "0ad6a98d6bfcf988c5f044a88f9de36e",
    "journey_latched.jpg": "849bb31310e5c29d81df36dfe0f59d13",
    "journey_smoke.jpg": "e5469e7698611e387c19c7541be6518f",
    "truck_hero.jpg": "0c6f103207ed312c367bd755e27c96ff",
    "journey_grip.jpg": "7db19cceb6252ff6e5fc7df2b49e1f03",
    "benchmark_jpl.png": "22f05438ce0cbbffd3c66adfeab7de52",
    "model_truck.png": "0017842c48f57393f1ecf898d7173776",
    "journey_closing.jpg": "local-journey-closing",
    "journey_reentry.jpg": "local-journey-reentry",
    "founder.jpg": "local-founder",
    "journey_launch.jpg": "local-journey_launch",
    "journey_driveon.jpg": "local-journey_driveon",
    "journey_deploy_big.jpg": "local-journey_deploy_big",
    "journey_climb_big.jpg": "local-journey_climb_big",
    "journey_burn.jpg": "local-journey-burn",
    "journey_latched_big.jpg": "local-journey-latched-big",
    "bg_cover.jpg": "local-bg-cover",
}

SANS = "'Barlow', Arial, sans-serif"  # DIN-style, close to the SpaceX house face
YELLOW = "#FFD21F"
PINK = "#FF5FA2"    # a second accent for today's prices; always a solid colour, never a see-through glow
NUM = "'Big Shoulders Display', 'Arial Narrow', sans-serif"
MONO = "'IBM Plex Mono', 'Courier New', monospace"

DARK = dict(bg="#000000", fg="#FFFFFF", mut="#9A9DA2", acc=YELLOW, rule="rgba(255,255,255,0.28)")
LIGHT = dict(bg="#F1F1EF", fg="#0B0B0C", mut="#5F6166", acc="#0B0B0C", rule="rgba(11,11,12,0.30)")

def baked(sid, name, x=None, y=None, crop=None):
    """Darken a picture toward black and save it as assets/baked_<sid>.jpg.

    The shading is painted into the picture itself. See-through gradient overlays are avoided on
    purpose: some PDF viewers draw them in pink. x and y are lists of (position 0..1, darkness 0..1),
    measured from the left and from the top; crop=(left, width) cuts a strip out of a 1920-wide picture.
    """
    import numpy as np
    from PIL import Image
    im = Image.open(HERE / "assets" / name).convert("RGB").resize((1920, 1080), Image.LANCZOS)
    if crop:
        im = im.crop((crop[0], 0, crop[0] + crop[1], 1080))
    a = np.asarray(im, dtype=np.float32)
    h, w = a.shape[:2]
    for stops, n, axis in ((x, w, 1), (y, h, 0)):
        if stops:
            k = 1 - np.interp(np.linspace(0, 1, n), [q[0] for q in stops], [q[1] for q in stops])
            a *= k[None, :, None] if axis == 1 else k[:, None, None]
    out = f"baked_{sid}.jpg"
    Image.fromarray(a.clip(0, 255).astype("uint8")).save(HERE / "assets" / out, quality=92)
    IMG[out] = f"local-baked-{sid}"
    return out


ABS = "position:absolute"  # build_deck's CSS keys on this exact spelling


def img(name, alt, style):
    return f'<img src="/_blob/{IMG[name]}" alt="{alt}" style="{style}">'


def full(name, alt, scrim=None):
    out = img(name, alt, f"{ABS};left:0;top:0;width:1920px;height:1080px;object-fit:cover")
    if scrim:
        out += f'<div style="{ABS};left:0;top:0;width:1920px;height:1080px;background:{scrim}"></div>'
    return out


def h(text, size=80, color=None, width=None, extra=""):
    w = f"width:{width}px;" if width else ""
    c = f"color:{color};" if color else ""
    size = round(size * 0.8)  # uppercase runs wider than sentence case
    return (f'<h2 style="font-family:{SANS};font-size:{size}px;font-weight:600;line-height:1.1;'
            f'letter-spacing:{size * 0.03:.1f}px;text-transform:uppercase;{w}{c}{extra}">{text}</h2>')


def p(text, size=28, color=None, extra=""):
    c = f"color:{color};" if color else ""
    return f'<p style="font-size:{size}px;line-height:1.36;{c}{extra}">{text}</p>'


def num(text, size, color, extra=""):
    return (f'<p style="font-family:{NUM};font-size:{size}px;font-weight:800;line-height:0.9;'
            f'color:{color};{extra}">{text}</p>')


def note(text, left, top, rot=-3, size=46, color=DARK["acc"], width=420, align="left"):
    """A short typed margin note. Typed on purpose: DECA's penalty checklist docks handwritten notes."""
    return (f'<p style="{ABS};left:{left}px;top:{top + 6}px;width:{width}px;text-align:{align};'
            f'font-size:{round(size * 0.62)}px;font-weight:600;font-style:italic;line-height:1.15;color:{color}">'
            f'{text}</p>')


def arrow(p0, ctrl, p2, color=DARK["acc"], sw=4):
    """A hand-drawn-looking curved arrow in slide coordinates (1920x1080)."""
    (x0, y0), (cx, cy), (x2, y2) = p0, ctrl, p2
    a = math.atan2(y2 - cy, x2 - cx)
    head = " ".join(
        f"M{x2},{y2} L{x2 - 24 * math.cos(a + s):.0f},{y2 - 24 * math.sin(a + s):.0f}" for s in (0.5, -0.45))
    return (f'<svg viewBox="0 0 1920 1080" style="{ABS};left:0;top:0;width:1920px;height:1080px" aria-hidden="true">'
            f'<path d="M{x0},{y0} Q{cx},{cy} {x2},{y2} {head}" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def foot(t, page, label="", source=""):
    out = ""
    if source:
        out += (f'<p style="{ABS};left:112px;bottom:50px;width:1340px;font-size:18px;line-height:1.3;'
                f'color:{t["mut"]}">{source}</p>')
    out += (f'<p style="{ABS};right:112px;bottom:46px;width:760px;text-align:right;font-size:22px;'
            f'color:{t["mut"]}">{label}<span style="display:inline-block;width:18px"></span>'
            f'<span style="font-size:26px;font-weight:700;color:{t["fg"]}">{page}</span></p>')
    return out


def section(sid, t, body, pad="96px 112px 120px", extra=""):
    light = ' data-theme="light"' if t is LIGHT else ""
    return (f'<section id="{sid}" data-transition="fade"{light} style="background:{t["bg"]};color:{t["fg"]};'
            f'font-family:{SANS};padding:{pad};display:flex;flex-direction:column;{extra}">\n{body}\n')


def rule(t, extra=""):
    return f'<div style="height:1px;background:{t["rule"]};{extra}"></div>'


def col(inner, extra=""):
    return f'<div style="display:flex;flex-direction:column;{extra}">{inner}</div>'


def row(inner, extra=""):
    return f'<div style="display:flex;{extra}">{inner}</div>'


def tag(x, y, text, right=False):
    """A yellow dot and label on a picture, at x% / y% of the picture."""
    side = f"right:{100 - x}%;flex-direction:row-reverse" if right else f"left:{x}%"
    return (f'<div style="{ABS};{side};top:{y}%;display:flex;gap:8px;align-items:center;transform:translateY(-50%)">'
            f'<div style="width:12px;height:12px;border-radius:6px;background:{YELLOW};flex:none"></div>'
            f'<p style="font-size:21px;font-weight:700;color:{YELLOW};white-space:nowrap;'
            f'text-shadow:0 0 8px #000,0 0 3px #000">{text}</p></div>')


def pic(name, alt, w, tags=""):
    """A 16:9 picture w pixels wide, with labels on it."""
    return (f'<div style="position:relative;width:{w}px;height:{round(w * 9 / 16)}px;flex:none;overflow:hidden">'
            + img(name, alt, f"width:{w}px;height:{round(w * 9 / 16)}px") + tags + "</div>")


S = {}
D, L = DARK, LIGHT

# 1 ─ cover ───────────────────────────────────────────────────────────────────
def _corner(pos, text, align="left"):
    return (f'<p style="{ABS};{pos};width:620px;text-align:{align};font-size:20px;font-weight:600;letter-spacing:3px;'
            f'text-transform:uppercase;color:{D["fg"]};text-shadow:0 1px 10px rgba(0,0,0,0.7)">{text}</p>')


# One huge lowercase name across the cover painting (deck/assets/bg_cover.jpg), with small labels in the corners.
S["cover"] = section("cover", D, full(
    baked("cover", "bg_cover.jpg", x=[(0, 0.35), (0.3, 0.1), (0.5, 0), (1, 0)], y=[(0, 0), (0.55, 0), (1, 0.55)]),
    "Earth from space, wrapped in dots: every tracked object in orbit, from our own data")
    + f'<p style="{ABS};left:0;top:76px;width:660px;height:100px;border:2px solid #FFFFFF;border-left:0;'
      f'border-radius:0 50px 50px 0;padding:0 0 0 88px;line-height:96px;font-size:30px;font-weight:600;'
      f'font-style:italic">DECA Start-Up Business Plan 2026–27</p>'
    + f'<p style="{ABS};right:88px;top:92px;width:700px;text-align:right;font-size:34px;font-weight:700;'
      f'line-height:1.15;text-shadow:0 0 12px #000">Brandon Graff<br><span style="font-weight:500;font-size:26px">'
      f'Winter Park High School</span></p>'
    + note("every dot is a real object.<br>two out of three are trash.", 150, 400, -4, 50, width=460)
    + arrow((420, 490), (520, 520), (590, 600))
    + f'<h1 style="{ABS};left:88px;bottom:230px;width:1700px;font-family:{SANS};font-size:170px;font-weight:700;'
      f'font-style:italic;line-height:1;letter-spacing:-2px;text-transform:uppercase;white-space:nowrap;'
      f'text-shadow:0 4px 30px #000">Orbital Curbside</h1>'
    + f'<p style="{ABS};left:94px;bottom:160px;width:1400px;font-size:36px;font-weight:700;font-style:italic;'
      f'letter-spacing:5px;text-transform:uppercase;text-shadow:0 2px 14px #000">The garbage truck for space</p>',
    pad="0")

# 2 ─ title ───────────────────────────────────────────────────────────────────
S["title"] = section("title", D,
    img(baked("title", "model_truck.png", x=[(0, 1), (0.41, 0), (1, 0)], crop=(450, 1020)),
        "3D concept model of the Orbital Curbside truck", f"{ABS};left:900px;top:0;width:1020px;height:1080px")
    + col(
        p("Start-Up Business Plan", 26, D["mut"])
        + f'<h1 style="font-family:{SANS};font-size:112px;font-weight:500;line-height:1;letter-spacing:-3.5px;'
          f'white-space:nowrap;margin-top:6px">orbital <span style="color:{D["acc"]}">curbside</span></h1>'
        + p("We remove space trash (dead satellites and old rockets), ten pieces per trip.", 34, extra="margin-top:26px")
        + row(
            img("founder.jpg", "Brandon Graff", "width:190px;height:190px;object-fit:cover;flex:none")
            + col(p("Brandon Graff", 46, extra="font-weight:700;letter-spacing:-1px")
                  + p("Founder &amp; Chief Executive Officer", 28, D["mut"])
                  + rule(D, "margin:22px 0 18px;width:520px")
                  + p("Winter Park High School", 30)
                  + p("2100 Summerfield Road · Winter Park, FL 32792", 24, D["mut"])
                  + p("Florida DECA State Conference · [date]", 24, D["mut"])),
            "gap:36px;align-items:flex-start;margin-top:64px"),
        "width:800px")
    + foot(D, 2), extra="justify-content:center")

# 3 ─ contents ────────────────────────────────────────────────────────────────
_toc = [("I", "Overview &amp; Business Concept", "The idea on one slide", "4"),
        ("II", "Problem &amp; Business Opportunity", "Space is filling up with trash", "5"),
        ("III", "Customer Segments &amp; Channels", "Who pays, and how we reach them", "8"),
        ("IV", "Unique Value Proposition &amp; Competitive Advantage", "Ten pickups in one trip", "10"),
        ("V", "Solution", "How it works, and why it is realistic", "12"),
        ("VI", "Revenue &amp; Key Metrics", "Price, costs and profit", "16"),
        ("VII", "Conclusion &amp; Financial Request", "What we are asking for", "18"),
        ("VIII", "Bibliography", "Our sources", "19"),
        ("IX", "Appendix", "Assumptions behind the numbers", "20")]
S["contents"] = section("contents", L, row(
    col(h("Contents", 100), "width:420px;flex:none")
    + col("".join(
        row(f'<p style="width:96px;flex:none;font-family:{NUM};font-size:44px;font-weight:800;color:{L["acc"]}">{r}</p>'
            f'<p style="font-size:31px;font-weight:700;letter-spacing:-0.5px;flex:none">{a}</p>'
            f'<p style="font-size:22px;color:{L["mut"]};flex:none;margin-left:18px">{b}</p>'
            f'<div style="flex:1;border-bottom:3px dotted {L["rule"]};margin:0 18px 9px"></div>'
            f'<p style="font-family:{NUM};font-size:44px;font-weight:800;flex:none">{n}</p>',
            f'align-items:baseline;padding:16px 0;border-bottom:1px solid {L["rule"]}')
        for r, a, b, n in _toc), "flex:1"),
    "gap:40px;align-items:flex-start") + foot(L, 3, "Orbital Curbside"), extra="justify-content:center")

# 4 ─ overview ────────────────────────────────────────────────────────────────
def _ovpic(n, name, alt, caption, tags):
    return col(pic(name, alt, 548, tags)
               + row(num(n, 70, D["acc"], "flex:none") + p(caption, 30, extra="font-weight:600;line-height:1.2"),
                     "gap:16px;align-items:center;margin-top:14px"), "width:545px;flex:none")


def _fact(big, text, first=False):
    edge = "" if first else f'padding-left:36px;border-left:1px solid {D["rule"]};'
    return row(num(big, 76, D["fg"], "flex:none;white-space:nowrap") + p(text, 26, D["mut"]),
               f"gap:20px;align-items:center;flex:1;{edge}")


S["overview"] = section("overview", D,
    h("Space has a trash problem. We are the garbage truck.", 76)
    + p("<b>Space trash</b> is dead satellites and old rockets left circling Earth. We charge a fixed fee for each "
      "piece we remove. Here is how we remove one:",
        32, extra="margin-top:16px")
    + row(
        _ovpic("1", "journey_grip.jpg", "Our truck holding an old rocket with its robot arm",
               "Our truck grabs a piece of trash", tag(59, 38, "robot arm") + tag(80, 14, "old rocket", True)
               + tag(40, 66, "our truck", True))
        + _ovpic("2", "journey_latched_big.jpg", "A small rocket kit attached to the old rocket",
                 "It attaches a small rocket to it", tag(66, 31, "small rocket", True))
        + _ovpic("3", "journey_reentry.jpg", "The old rocket glowing as it falls into the air",
                 "The rocket pushes it down. It burns up.", tag(52, 37, "burning up")),
        "gap:26px;margin-top:40px")
    + row(_fact("10", "pieces of trash removed in one trip", True)
          + _fact("$15.3M", "our price per piece. Today it costs $40–93M.")
          + _fact("$31M", "profit per trip. First customers: space agencies."),
          f'margin-top:44px;padding-top:34px;border-top:1px solid {D["rule"]}')
    + foot(D, 4, "I · Overview &amp; Business Concept", "Price and profit are our own estimates. The assumptions behind them are in the appendix."),
    pad="60px 112px 130px", extra="justify-content:center")

# 5 ─ trash ────────────────────────────────────────────────────────────────────
def _stat(n, cap, t=D, size=104, color=None):
    return col(num(n, size, color or t["fg"]) + p(cap, 27, t["mut"], "margin-top:8px"),
               f'padding:20px 0;border-top:1px solid {t["rule"]}')


S["junk"] = section("junk", D, full(
    baked("junk", "bg_debris.jpg", x=[(0, 0.94), (0.34, 0.78), (0.58, 0), (1, 0)]),
    "Earth from space surrounded by a dense swarm of dots, one for every tracked object in orbit")
    + col(
        h("Earth is wrapped<br>in trash.", 90, width=760)
        + col(_stat("47,000", "tracked objects are circling Earth")
              + _stat("16,000", "of them still work. The rest is trash.")
              + _stat("27,000 km/h", "is how fast they travel in low orbit. A hit at that speed destroys a satellite."),
              "margin-top:34px")
        + p("<b>Why it matters:</b> weather forecasts, maps and internet all use satellites that fly through "
            "this trash.", 28, extra=f'padding-top:20px;border-top:1px solid {D["rule"]}'),
        "width:640px")
    + note("every dot is a<br>real object", 800, 70, -4, 50, width=300).replace(
        "transform:", "text-shadow:0 0 14px #000,0 0 6px #000;transform:")
    + arrow((960, 172), (1010, 230), (1000, 300))
    + f'<p style="{ABS};right:112px;bottom:96px;width:520px;text-align:right;font-size:22px;color:{D["fg"]};'
      f'text-shadow:0 1px 8px #000">'
      f'<span style="color:#7FC4FF">blue: working</span> · <span style="color:#FF8A3D">orange: trash</span></p>'
    + foot(D, 5, "II · Problem &amp; Business Opportunity",
           "ESA DISCOSweb statistics (Oct 2026) · CelesTrak catalogue, 16 Oct 2026 · "
           "speed = orbital speed at 400–1,000 km"),
    pad="84px 112px 120px")

# 6 ─ crashes ─────────────────────────────────────────────────────────────────
def _funnel(n, text, style):
    return row(f'<p style="font-family:{NUM};font-weight:800;line-height:0.9;width:400px;flex:none;{style}">{n}</p>'
               + p(text, 28, extra="flex:1"),
               f'gap:36px;align-items:center;padding:30px 0;border-top:1px solid {D["rule"]}')


def _stages(n, fill, border):
    return row("".join(
        f'<div style="width:34px;height:84px;border-radius:17px 17px 5px 5px;background:{fill};'
        f'border:3px solid {border}"></div>' for _ in range(n)), "gap:12px")


S["crashes"] = section("crashes", D,
    h("The big pieces are the real danger.", 84)
    + p("<b>The cause:</b> for decades, no rule made anyone bring old satellites and rockets back down. "
        "<b>Why now:</b> every crash makes more trash, so it keeps growing. The Space Station has already had to dodge "
        "trash 41 times.", 28,
        extra="margin-top:18px;width:1640px")
    + row(
        col(
            _funnel("47,000", "objects in orbit. Most of the trash is small broken pieces, too small to pick up.",
                    f'font-size:132px;color:transparent;-webkit-text-stroke:2px {D["mut"]}')
            + _funnel("~500", "are big dead satellites and old rockets. When one gets hit, it breaks into "
                      "thousands of new pieces.", f'font-size:132px;color:{D["fg"]}')
            + _funnel("50", "are the most dangerous. Removing them cuts the risk of new crashes "
                      "<b>about in half</b>.", f'font-size:190px;color:{D["acc"]}'),
            "width:1030px;flex:none")
        + col(
            p("How many is enough?", 36, extra="font-weight:700;letter-spacing:-0.6px")
            + _stages(5, "transparent", D["fg"]).replace('style="display:flex;', 'style="display:flex;margin-top:30px;')
            + p("<b>About 5 a year.</b> NASA's studies say removing about 5 big pieces a year could stop the "
                "problem from getting worse.", 26, extra="margin-top:16px")
            + _stages(7, D["acc"], D["acc"]).replace('style="display:flex;', 'style="display:flex;margin-top:44px;')
            + p("<b>7 to 8 a year.</b> What one of our trucks could remove. It starts with mid-size old rockets; "
                "the heaviest need a bigger truck later.", 26,
                extra="margin-top:16px"),
            f'flex:1;padding:34px 0 0 56px;border-left:1px solid {D["rule"]}'),
        "gap:56px;margin-top:26px")
    + foot(D, 6, "II · Problem &amp; Business Opportunity",
           "ESA Space Environment Report (2022; 2026) · McKnight, IAA memo; Top 50 update, IAC 2025 · "
           "CelesTrak 2009 collision · Liou &amp; Johnson, NASA (2009)"),
    pad="84px 112px 120px")

# 7 ─ cost today ──────────────────────────────────────────────────────────────
_TD = f'padding:19px 0;border-bottom:1px solid {L["rule"]};font-size:32px;line-height:1.2;vertical-align:baseline'
_TH = (f'padding:0 0 12px;border-bottom:2px solid {L["fg"]};font-size:21px;font-weight:600;'
       f'color:{L["mut"]};text-align:left')


def _cost(who, n, price):
    return (f'<tr><td style="{_TD}">{who}</td><td style="{_TD};text-align:center">{n}</td>'
            f'<td style="{_TD};text-align:right;font-family:{NUM};font-size:52px;font-weight:800">{price}</td></tr>')


def _rule_item(n, text):
    return row(f'<p style="font-family:{NUM};font-size:66px;font-weight:800;line-height:0.95;width:250px;flex:none;'
               f'color:{L["acc"]}">{n}</p>' + p(text, 26, extra="flex:1"),
               f'gap:20px;align-items:center;padding:20px 0;border-top:1px solid {L["rule"]}')


S["cost-today"] = section("cost-today", L,
    h('Cleaning up costs<br><span style="box-shadow:inset 0 -0.5em 0 #FF9CC4">'
      "$40–93 million</span> per piece.", 88)
    + p("Today each cleanup is a whole mission built to remove just one or two pieces.", 32, L["mut"], "width:1240px;margin-top:22px")
    + row(
        col(f'<table style="width:100%;border-collapse:collapse"><tr><th style="{_TH}">Who paid</th>'
            f'<th style="{_TH};text-align:center">Pieces</th><th style="{_TH};text-align:right">Total price</th></tr>'
            + _cost("Europe (ESA), 2020", "1", "€86M")
            + _cost("Japan (JAXA), 2024", "1", "≈$82M")
            + _cost("UK Space Agency, Oct 2026", "2", "≈$80M")
            + _cost("US Space Development Agency, 2026", "1", "$52.5M")
            + "</table>", "width:900px;flex:none")
        + col(p("And the rules just got stricter", 30, extra="font-weight:700;padding-bottom:16px")
              + _rule_item("5 years", "New US rule: dead satellites must come down within 5 years.")
              + _rule_item("1 in 10", "The rule accepts that up to 1 in 10 satellites will fail to come down. Those need a pickup.")
              + _rule_item("$1.1–1.6B", "The 2025 market for tracking and removing space trash. For scale: ~500 big pieces at our price is $7.6B."),
              "flex:1"),
        "gap:110px;margin-top:54px;align-items:flex-start")
    + note("one or two pieces each!", 290, 900, -3, 46, L["acc"], 420, "right")
    + arrow((722, 926), (768, 926), (770, 886), L["acc"])
    + foot(L, 7, "II · Problem &amp; Business Opportunity",
           "ESA; Astroscale; UK Government; Starfish Space · FCC 22-74 (2022), FCC 26-47 (2026) · "
           "Mordor Intelligence, ResearchAndMarkets"),
    pad="84px 112px 120px")

# 8 ─ who pays ────────────────────────────────────────────────────────────────
def _seg(n, name, who, why, how, fit, first=False):
    edge = "" if first else f'border-left:1px solid {L["rule"]};padding-left:48px;'
    lab = f'font-size:21px;font-weight:600;color:{L["mut"]};margin-top:22px'
    return col(
        row(num(n, 150, L["acc"]) + col(p(name, 42, extra="font-weight:700;letter-spacing:-0.8px;line-height:1.1")
                                        + p(who, 24, L["mut"], "margin-top:4px"), "padding-bottom:10px"),
            "gap:24px;align-items:flex-end")
        + f'<p style="{lab}">Why they care</p>' + p(why, 28)
        + f'<p style="{lab}">How they buy</p>' + p(how, 28)
        + f'<p style="{lab}">Why we fit</p>' + p(fit, 28),
        f'flex:1;{edge}padding-right:40px')


S["who-pays"] = section("who-pays", L,
    h("Who pays to take out the trash?", 80)
    + row(
        _seg("1", "Space agencies", "ESA · Japan · UK · US",
             "Their old rockets are up there, and several already pay for cleanup.",
             "Contracts, paid in steps as the work gets done.",
             "About $15M per piece by our estimate, against $40–93M today.", True)
        + _seg("2", "Satellite companies", "Later customers",
               "New rules: newer satellites must come down within 5 years. Some will fail.",
               "A fixed fee per satellite, once reuse lowers our price.",
               "One price per satellite, with no mission of their own to run.")
        + _seg("3", "Insurers", "Companies that insure satellites",
               "They pay out when satellites are lost or hit.",
               "Removal included in insurance policies, once it's proven to work.",
               "Fewer crashes mean fewer payouts."),
        "margin-top:40px")
    + row(num("4", 150, L["acc"], "flex:none")
          + col(p("space agencies have each signed a $52–93M contract since 2020 to remove just 1 or 2 pieces.", 36,
                  extra="font-weight:700;line-height:1.25")
                + p("They already buy cleanup. What they need is a lower price per piece.", 30, L["mut"],
                    "margin-top:8px")),
          f'gap:34px;margin-top:30px;padding-top:26px;border-top:2px solid {L["fg"]};align-items:center')
    + note("pays first", 300, 150, -6, 48, L["acc"], 240)
    + arrow((292, 182), (236, 176), (196, 214), L["acc"])
    + foot(L, 8, "III · Customer Segments &amp; Channels", "Numbered by who pays first · The four contracts are listed on slide 7"),
    pad="84px 112px 120px")

# 9 ─ first route ─────────────────────────────────────────────────────────────
def _flag(n, name, fill, border):
    return col(
        row("".join(f'<div style="width:50px;height:132px;border-radius:25px 25px 6px 6px;background:{fill};'
                    f'border:3px solid {border}"></div>' for _ in range(n)), "gap:14px")
        + row(num(str(n), 76, D["fg"]) + p(name, 30, D["mut"]), "gap:14px;align-items:baseline;margin-top:20px"))


def _why(title, text):
    return col(p(title, 34, extra="font-weight:700;letter-spacing:-0.6px") + p(text, 27, D["mut"], "margin-top:6px"),
               f'padding:28px 0;border-top:1px solid {D["rule"]}')


def _chan(n, title, text):
    return row(num(n, 70, D["acc"], "width:64px;flex:none")
               + col(p(title, 34, extra="font-weight:700;letter-spacing:-0.6px;line-height:1.15")
                     + p(text, 28, D["mut"], "margin-top:6px"), "flex:1"),
               f'gap:14px;align-items:flex-start;padding:26px 0;border-top:1px solid {D["rule"]}')


S["first-route"] = section("first-route", D, row(
    col(h("Our first route: 10 old rockets from India, France and the US.", 66)
        + p("<b>Who pays first:</b> the US and Europe's space agency (France is a member), for their own six "
            "rockets. Both already buy cleanups. From India we first ask only for permission, then offer the "
            "same price. Nobody has signed yet.", 27, extra="margin-top:20px")
        + row(_flag(4, "from India", D["fg"], D["fg"]) + _flag(4, "from France", "transparent", D["fg"])
              + _flag(2, "from the US", "#6E7176", "#6E7176"), "gap:50px;margin-top:40px")
        + p("<b>Next route:</b> 142 old Soviet rockets, among the most dangerous trash in orbit. "
            "That one needs Russia's permission.", 25, D["mut"], "margin-top:30px"),
        "width:800px;flex:none")
    + col(
        p("How we reach them", 38, extra="font-weight:700;letter-spacing:-0.6px;padding-bottom:20px")
        + _chan("1", "Bid on government cleanup contracts",
                "Europe, Japan, the UK and the US have each paid for a cleanup mission. We bid on the next ones.")
        + _chan("2", "Team up with a spacecraft builder",
                "A company that already sells to space agencies builds the truck and bids with us.")
        + _chan("3", "Sell direct to satellite companies",
                "Later: a fixed fee for each dead satellite, once reuse lowers our price."),
        "flex:1"),
    "gap:110px;align-items:center")
    + foot(D, 9, "III · Customer Segments &amp; Channels",
           "Our analysis of the CelesTrak catalogue, 16 Oct 2026 · Ownership: Outer Space Treaty (1967), Art. VIII · "
           "Past contracts: slide 7"),
    extra="justify-content:center")

# 10 ─ one trip ───────────────────────────────────────────────────────────────
def _line(a, b, bold=False):
    w = "font-weight:700;" if bold else ""
    c = D["fg"] if bold else D["mut"]
    return row(f'<p style="flex:1;color:{c}">{a}</p><p style="flex:none;color:{D["fg"]}">{b}</p>',
               f'font-size:27px;{w}line-height:1.2;padding:13px 0;border-top:1px solid {D["rule"]}')


_ledger = (
    f'<div style="{ABS};left:1240px;top:104px;width:568px;display:flex;flex-direction:column">'
    + p("What one trip costs us", 30, extra="font-weight:700;padding-bottom:14px")
    + _line("Building the truck", "$80.0M") + _line("10 small rocket kits", "$15.0M")
    + _line("The rocket ride to space", "$12.5M") + _line("Fuel", "$0.6M")
    + _line("Running the trip for 16 months", "$6.7M") + _line("Insurance", "$7.4M")
    + f'<div style="border-top:3px solid {D["fg"]}"></div>'
    + _line("One whole trip", "$122.2M", True).replace("border-top:1px solid", "border-top:0px solid")
    + _line("Shared by the pieces it removes", "÷ 10")
    + f'<div style="border-top:3px solid {D["fg"]};padding-top:44px">'
    + num("$12.2M", 200, D["acc"]) + p(f'is our cost per piece. We would charge about $15.3M. Today: <span style="color:{PINK}">$40–93M</span>.', 27, D["mut"], "margin-top:12px")
    + "</div></div>")


def _stops(n, color):
    dots = "".join(f'<div style="width:26px;height:26px;border-radius:13px;background:{color};flex:none"></div>'
                   + ("" if i == n - 1 else f'<div style="width:24px;height:4px;background:{color}"></div>')
                   for i in range(n))
    return row(dots, "align-items:center")


def _vs(who, what, price, ours=False):
    c = D["acc"] if ours else D["fg"]
    return row(col(p(who, 32, c, "font-weight:700;line-height:1.2") + p(what, 28, D["mut"], "margin-top:4px"), "flex:1")
               + num(price, 96, c, "flex:none;white-space:nowrap"),
               f'gap:24px;align-items:center;padding:28px 0;border-top:1px solid {D["rule"]}')


S["one-trip"] = section("one-trip", D,
    f'<h2 style="font-family:{SANS};font-size:104px;font-weight:600;line-height:1.02;letter-spacing:3px;'
    f'text-transform:uppercase">'
    f'One trip. <span style="color:{D["acc"]}">Ten pickups.</span></h2>'
    + row(
        col(p("Us and our competitors", 34, extra="font-weight:700;letter-spacing:-0.6px;padding-bottom:16px")
            + _vs("Astroscale · ClearSpace · Starfish Space", "Each mission removes 1 or 2 pieces", "$40–93M")
            + _vs("Orbital Curbside", "One mission removes 10 pieces", "$15.3M", True)
            + p("Price per piece removed. Theirs are real contracts; ours is our estimate.", 23, D["mut"],
                f'padding-top:16px;border-top:1px solid {D["rule"]}'),
            "width:800px;flex:none")
        + col(p("Why it is hard to beat", 34, extra="font-weight:700;letter-spacing:-0.6px;padding-bottom:16px")
              + _chan("1", "Designed for ten from the start",
                      "Contracts so far remove 1 or 2 pieces each. Ours removes 10.")
              + _chan("2", "Our cost keeps falling",
                      "Reusing the truck takes our cost from $12.2M to $5.2M per piece.")
              + _chan("3", "We sign whole routes",
                      "Once an agency signs a ten-piece route, a rival must win it away. Our planner for those "
                      "routes is built and matches a NASA lab within 2%."),
              "flex:1"),
        "gap:90px;margin-top:70px;align-items:flex-start")
    + foot(D, 10, "IV · Value Proposition &amp; Competitive Advantage",
           "Competitor prices: public contracts with ESA, JAXA, the UK Space Agency and the US Space Development "
           "Agency (slide 7)"),
    pad="84px 112px 120px")

# 11 ─ secret ─────────────────────────────────────────────────────────────────
def _fuel(label, kg, width, color):
    return col(
        row(p(label, 26, D["mut"], "width:230px;flex:none")
            + f'<p style="font-family:{NUM};font-size:64px;font-weight:800;line-height:1;color:{color}">{kg}</p>'
            + p("of fuel", 24, D["mut"]), "gap:16px;align-items:baseline")
        + f'<div style="width:{width}px;height:30px;background:{color};margin-top:8px"></div>', "padding:14px 0")


S["secret"] = section("secret", D, full(
    baked("secret", "bg_lanes.jpg", x=[(0, 0.96), (0.4, 0.9), (0.62, 0), (1, 0)]),
    "Earth from space with several tilted orbit rings around it")
    + col(
        h("We don't chase the trash. We wait for it to line up.", 76)
        + p("Every piece of trash circles Earth on its own path, called an <b>orbit</b>. These paths slowly "
            "drift on their own.", 28, extra="margin-top:30px")
        + p("<b>So the truck waits.</b> When two paths line up, it makes a short hop to the next piece. "
            "Waiting costs almost no fuel.", 28, extra="margin-top:16px")
        + p("Fuel to get from one piece of trash to the next:", 24, D["mut"], "margin-top:26px")
        + col(_fuel("Chasing it", "1,094 kg", 720, D["fg"]) + _fuel("Waiting a year", "19 kg", 13, D["acc"]),
              f'margin-top:10px;padding-top:6px;border-top:1px solid {D["rule"]}'),
        "width:730px")
    + note("about 58× less fuel", 300, 880, -3, 50, width=420)
    + arrow((292, 912), (210, 930), (146, 908))
    + foot(D, 11, "IV · Value Proposition &amp; Competitive Advantage",
           "An example with a wide 19° gap; on our first route the waits are 15 to 60 days · Why orbits drift: Earth is slightly wider at the equator (Vallado, 2013)"),
    pad="84px 112px 120px")

# 12 ─ how it works ───────────────────────────────────────────────────────────
def _how(n, name, alt, title, text, tags):
    return row(pic(name, alt, 520, tags)
               + col(num(n, 96, D["acc"]) + p(title, 36, extra="font-weight:700;line-height:1.15;margin-top:6px")
                     + p(text, 26, D["mut"], "margin-top:10px"), "flex:1"),
               "gap:28px;align-items:center;flex:1")


def _six(n, name, alt, title, text, tags):
    return col(pic(name, alt, 440, tags)
               + row(num(n, 64, D["acc"], "flex:none") + p(title, 30, extra="font-weight:700;line-height:1.15"),
                     "gap:14px;align-items:center;margin-top:10px")
               + p(text, 23, D["mut"], "margin-top:4px;line-height:1.3"), "width:540px;flex:none")


S["how-it-works"] = section("how-it-works", D,
    h("How a trip works, in six steps.", 76)
    + row(
        _six("1", "journey_launch.jpg", "Earth with a line showing the rocket's path up from California",
             "Ride a shared rocket", "A SpaceX rocket shared with other satellites.",
             tag(57, 30, "launch: California"))
        + _six("2", "journey_deploy_big.jpg", "Our truck leaving the rocket and opening its solar wings",
               "Open the solar wings", "The truck leaves the rocket and unfolds its wings.",
               tag(50, 30, "our truck"))
        + _six("3", "journey_closing.jpg", "Our truck approaching an old rocket above Earth",
               "Fly up to the trash", "It climbs for 80 days to reach the first old rocket.",
               tag(24, 68, "our truck") + tag(70, 20, "old rocket (the trash)", True)),
        "gap:38px;margin-top:30px")
    + row(
        _six("4", "journey_grip.jpg", "Our truck holding the old rocket with its robot arm",
             "The robot arm grabs it", "The arm holds the old rocket steady.",
             tag(59, 38, "robot arm") + tag(80, 14, "old rocket", True))
        + _six("5", "journey_latched_big.jpg", "A small rocket kit clipped onto the old rocket",
               "It attaches a small rocket", "The truck clips a small rocket, called a kit, onto the trash.",
               tag(66, 31, "small rocket (the kit)", True))
        + _six("6", "journey_burn.jpg", "The kit firing on the old rocket while the truck backs away",
               "The small rocket sends it down", "It burns up in the air. The truck moves to the next piece.",
               tag(46, 40, "kit firing", True) + tag(76, 70, "our truck", True)),
        "gap:38px;margin-top:22px")
    + foot(D, 12, "V · Solution", "Pictures from our own 3D model. Steps 4 to 6 repeat ten times in one trip."),
    pad="70px 112px 110px")

# 14 ─ proof ──────────────────────────────────────────────────────────────────
def _scatter():
    """Our fuel cost for each of JPL's 113 moves against what JPL flew, drawn from the benchmark results."""
    legs = json.loads((HERE.parent / "results" / "benchmark_jpl_legs.json").read_text())["legs"]
    W, x0, y0, side, top = 720, 96, 620, 600, 1000.0  # plot square: 600 px = 1,000 m/s
    k = side / top
    o = [f'<svg viewBox="0 0 {W} 700" style="width:{W}px;height:700px;display:block" role="img" '
         f'aria-label="Scatter chart: our model against JPL for 113 moves; the points lie along the diagonal">']
    for v in (0, 250, 500, 750, 1000):
        o.append(f'<line x1="{x0}" y1="{y0 - v * k}" x2="{x0 + side}" y2="{y0 - v * k}" stroke="{D["rule"]}"/>'
                 f'<text x="{x0 - 14}" y="{y0 - v * k + 7}" text-anchor="end" font-size="20" fill="{D["mut"]}">'
                 f'{v:,}</text>'
                 f'<text x="{x0 + v * k}" y="{y0 + 32}" text-anchor="middle" font-size="20" fill="{D["mut"]}">'
                 f'{v:,}</text>')
    o.append(f'<line x1="{x0}" y1="{y0}" x2="{x0 + side}" y2="{y0 - side}" stroke="{D["fg"]}" stroke-width="2"/>')
    for g in legs:
        o.append(f'<circle cx="{x0 + g["jpl_dv_ms"] * k:.1f}" cy="{y0 - g["our_dv_ms"] * k:.1f}" r="6" '
                 f'fill="{D["acc"]}" fill-opacity="0.85"/>')
    o.append(f'<text x="{x0 + side / 2}" y="{y0 + 70}" text-anchor="middle" font-size="22" fill="{D["fg"]}">'
             f'NASA\'s answer for each move</text>'
             f'<text transform="translate(24,{y0 - side / 2}) rotate(-90)" text-anchor="middle" font-size="22" '
             f'fill="{D["fg"]}">Our answer for the same move</text></svg>')
    return f'<div style="font-family:{SANS}">' + "".join(o) + "</div>"


def _check(label, text):
    return row(p(label, 24, D["acc"], "width:190px;flex:none;font-weight:700;padding-top:5px") + p(text, 31, extra="flex:1"),
               f'padding:20px 0;border-top:1px solid {D["rule"]}')


def _match(label, sub, value, width, color):
    return col(row(p(label, 30, extra="font-weight:700") + p(sub, 24, D["mut"]), "gap:16px;align-items:baseline")
               + row(f'<div style="width:{width}px;height:64px;background:{color};flex:none"></div>'
                     + num(value, 76, color, "margin-left:22px"), "align-items:center;margin-top:10px"),
               "padding:16px 0")


S["proof"] = section("proof", D,
    h("Is our fuel math right? It matches a NASA lab's within 2%.", 80)
    + row(
        col(_check("Why it matters", "Fuel sets how heavy the truck is and what a trip costs.")
            + _check("The test", "In a 2017 contest, a NASA lab planned a cleanup trip with 113 hops and "
                     "published the engine push needed for each one.")
            + _check("What we did", "We worked out the same 113 hops with our own math and compared."),
            "width:920px;flex:none")
        + col(p("Total engine push for all 113 hops (more push means more fuel)", 26, D["mut"], "padding-bottom:6px")
              + _match("NASA's answer", "the contest winner", "100%", 620, D["mut"])
              + _match("Our answer", "same hops, our math", "98%", 606, D["acc"])
              + p("<b>We are about 2% apart.</b> Ours runs slightly low, so we carry 10% spare fuel.", 30,
                  extra=f'margin-top:14px;padding-top:22px;border-top:3px solid {D["fg"]}'),
              "flex:1"),
        "gap:80px;margin-top:44px;align-items:flex-start")
    + foot(D, 13, "V · Solution",
           "NASA's Jet Propulsion Laboratory won ESA's 2017 route-planning contest (GTOC9) and published every hop "
           "(Petropoulos et al., 2018) · Totals: ours 24.57 km/s, NASA's 25.14 km/s"),
    pad="84px 112px 120px")

# 15 ─ one trip, day by day ───────────────────────────────────────────────────
ROCKETS = {"IRS-P2 R/B": "PSLV", "PSLV R/B": "PSLV", "THOR AGENA D R/B": "Thor Agena", "DELTA 1 R/B": "Delta",
           "ARIANE 5 R/B": "Ariane 5", "ARIANE 40 R/B": "Ariane 4", "ARIANE 1 R/B": "Ariane 1"}
OWNERS = {"IND": "India", "US": "USA", "FR": "France"}


def _trip():
    """The first route from the planner's results: (day of pickup, rocket, owner) for each stop."""
    res = HERE.parent / "results"
    r = json.loads((res / "truck_routes_2026.json").read_text())["B0_SSO_partner/electric"]
    climb = json.loads((res / "economics_summary.json").read_text())["base_route"]["insertion_days"]
    days = [climb] + [climb + g["depart_jd"] + g["T_days"] - r["start_jd"] for g in r["legs"]]
    stops = [(d, ROCKETS[t["name"]], OWNERS[t["owner"]]) for d, t in zip(days, r["targets"])]
    return climb, climb + r["duration_days"], stops


def _timeline():
    climb, total, stops = _trip()
    W = 1696
    x = lambda day: W * day / total
    o = [f'<div style="position:relative;width:{W}px;height:290px">'
         f'<div style="{ABS};left:0;top:142px;width:{x(climb):.0f}px;height:0;border-top:6px dashed {D["mut"]}"></div>'
         f'<div style="{ABS};left:{x(climb):.0f}px;top:142px;width:{W - x(climb):.0f}px;height:6px;background:{D["fg"]}">'
         f'</div>'
         f'<div style="{ABS};left:0;top:130px;width:4px;height:30px;background:{D["fg"]}"></div>'
         f'<p style="{ABS};left:0;top:172px;width:240px;font-size:24px;font-weight:600">Launch</p>'
         f'<p style="{ABS};left:0;top:203px;width:240px;font-size:21px;color:{D["mut"]}">day 0</p>'
         f'<p style="{ABS};left:0;top:92px;width:{x(climb) - 40:.0f}px;text-align:center;font-size:21px;'
         f'color:{D["mut"]}">{climb:.0f}-day climb</p>']
    for k, (day, rocket, owner) in enumerate(stops):
        cx, up = x(day), k % 2 == 0
        o.append(
            f'<div style="{ABS};left:{cx - 24:.0f}px;top:121px;width:48px;height:48px;border-radius:24px;'
            f'background:{D["acc"]};display:flex;align-items:center;justify-content:center">'
            f'<p style="font-family:{NUM};font-size:32px;font-weight:800;line-height:1;color:#000">{k + 1}</p></div>'
            f'<p style="{ABS};left:{min(cx - 90, W - 146):.0f}px;top:{38 if up else 182}px;width:180px;text-align:center;'
            f'font-size:24px;font-weight:600;line-height:1.2">{owner}</p>'
            f'<p style="{ABS};left:{min(cx - 90, W - 146):.0f}px;top:{69 if up else 213}px;width:180px;text-align:center;'
            f'font-size:21px;color:{D["mut"]}">day {day:.0f}</p>')
    return "".join(o) + "</div>"


def _demo(n, cap, first=False):
    edge = "" if first else f'padding-left:26px;border-left:1px solid {D["rule"]};'
    return col(num(n, 92, D["fg"], "white-space:nowrap") + p(cap, 24, D["mut"], "margin-top:8px"),
               f"{edge}padding-right:26px")


S["demo"] = section("demo", D,
    h("One trip: 10 pickups in 16 months.", 84)
    + row(_demo("10", "old rockets removed", True) + _demo("490", "days for the whole trip")
          + _demo("198 kg", "of fuel for the whole trip"),
          f'margin-top:40px;padding-top:30px;border-top:1px solid {D["rule"]};width:1100px')
    + col(p("Our first route: whose old rocket we pick up, and on which day", 30, extra="font-weight:700")
          + _timeline(),
          f'margin-top:56px;padding-top:30px;border-top:1px solid {D["rule"]}')
    + foot(D, 14, "V · Solution",
           "Route planned by our own software from the public satellite catalogue (CelesTrak, 16 Oct 2026). "
           "About 10 days at each stop."),
    pad="84px 112px 120px")

# 16 ─ economics ──────────────────────────────────────────────────────────────
PX = 9.6  # px per $1M: the bars are drawn to scale


def _bar(label, sub, value, start, end, style, vcolor):
    return row(
        col(p(label, 30, extra="font-weight:700;line-height:1.2") + p(sub, 22, D["mut"]), "width:440px;flex:none")
        + f'<div style="width:{start * PX:.0f}px;flex:none"></div>'
        + f'<div style="width:{(end - start) * PX:.0f}px;height:52px;flex:none;{style}"></div>'
        + f'<p style="font-family:{NUM};font-size:66px;font-weight:800;line-height:1;color:{vcolor};'
          f'margin-left:22px;flex:none">{value}</p>',
        f'align-items:center;padding:19px 0;border-top:1px solid {D["rule"]}')


_hatch = f'background:repeating-linear-gradient(135deg, {PINK} 0 5px, #3A1727 5px 14px);border:2px solid {PINK}'
S["economics"] = section("economics", D,
    f'<h2 style="font-family:{SANS};font-size:70px;font-weight:600;line-height:1.1;letter-spacing:2.1px;'
    f'text-transform:uppercase">'
    f'More pickups per trip,<br><span style="color:{D["acc"]}">lower cost per piece.</span></h2>'
    + col(
        p("Pricing: what it costs to remove one piece of trash", 26, D["mut"], "padding-bottom:14px")
        + _bar("Today's missions", "real contracts that remove 1 or 2 pieces", "$40–93M", 40, 93, _hatch, PINK)
        + _bar("Our truck, 1 pickup", "with one pickup we cost even more than today: sharing is the saving", "$97M", 0, 97,
               "background:#55575C", D["mut"])
        + _bar("Our truck, 10 pickups", "the same trip, with the cost shared by 10", "$12.2M", 0, 12.2,
               f'background:{D["acc"]}', D["acc"])
        + _bar("Our truck, used again", "we send up new kits: about 50 pickups in 6 years", "$5.2M", 0, 5.2,
               f'background:{D["acc"]}', D["acc"]),
        f'margin-top:30px;border-bottom:1px solid {D["rule"]}')
    + p("<b>Ten pickups share one truck, so each one costs less.</b> We would charge about $15.3M per piece. "
        "The biggest unknown is what the truck costs to build ($50–115M).", 28,
        extra="margin-top:24px;width:1500px")
    + foot(D, 16, "VI · Revenue &amp; Key Metrics",
           "Our own estimate, using prices from NASA (2023), SpaceX and Busek. The assumptions are in the appendix."),
    pad="84px 112px 120px")

# 17 ─ risks and roadmap ──────────────────────────────────────────────────────
def _risk(name, text):
    return row(p(name, 36, extra="font-weight:700;letter-spacing:-0.6px;width:330px;flex:none") + p(text, 30,
               extra="flex:1"), f'gap:30px;align-items:baseline;padding:23px 0;border-top:1px solid {L["rule"]}')


def _when(year, text, now=False):
    dot = YELLOW if now else L["bg"]
    return col(
        f'<div style="width:22px;height:22px;border-radius:11px;background:{dot};border:3px solid {L["fg"]};'
        f'margin-top:-13px"></div>'
        + num(year, 56, L["acc"] if now else L["fg"], "margin-top:16px")
        + p(text, 25, extra="margin-top:8px;padding-right:40px"), "flex:1")


S["risks-roadmap"] = section("risks-roadmap", L,
    h("What could stop us, and what we do about it.", 80)
    + col(
        _risk("Grabbing it", "Nobody has caught a spinning old rocket yet. We team up with a company that builds "
              "robot arms, and prove it on a small test trip before building the full truck.")
        + _risk("Cost", "Our truck and kit prices are estimates. I am checking them with people who build "
                "spacecraft.")
        + _risk("Permission", "Every piece of trash belongs to a country. We start where agencies already buy cleanups.")
        + _risk("Falling pieces", "The air drags it down within months and most of it burns up. We study what survives first."),
        "margin-top:36px")
    + row(_when("2026–27", "Talk to customers and experts; design the rocket kit", True)
          + _when("2027–28", "Sign a partner to build the arm and spacecraft")
          + _when("2028–29", "Small test trip: 2–3 pickups")
          + _when("2029+", "First 10-pickup truck"),
          f'margin-top:96px;border-top:3px solid {L["fg"]}')
    + note("we are here", 196, 636, -5, 46, L["acc"], 260)
    + arrow((190, 668), (146, 668), (130, 702), L["acc"])
    + foot(L, 15, "V · Solution",
           "Ownership: Outer Space Treaty (1967), Art. VIII · Dates after 2027 are targets"),
    pad="80px 112px 120px")

# 18 ─ conclusion ─────────────────────────────────────────────────────────────
def _take(n, text):
    return row(num(n, 64, D["acc"], "width:60px;flex:none") + p(text, 32, extra="flex:1"),
               f'align-items:baseline;padding:16px 0;border-top:1px solid {D["rule"]}')


def _use(amount, text):
    return row(num(amount, 54, D["fg"], "width:150px;flex:none") + p(text, 28, extra="flex:1"),
               f'align-items:baseline;padding:13px 0;border-top:1px solid {D["rule"]}')


S["conclusion"] = section("conclusion", D, full(
    "bg_horizon.jpg", "Earth's curved horizon seen from low orbit, with the thin blue atmosphere and stars above")
    + f'<h2 style="font-family:{SANS};font-size:88px;font-weight:600;line-height:1.1;letter-spacing:2.6px;'
      f'text-transform:uppercase">'
      f'Let\'s take out <span style="color:{D["acc"]}">the space trash.</span></h2>'
    + row(
        col(p("Three things to remember", 28, D["mut"], "padding-bottom:12px")
            + _take("1", "Space trash is dead satellites and old rockets. Removing just the worst 50 cuts the "
                    "danger about in half.")
            + _take("2", "Cleanup costs $40–93M per piece today. We charge about $15M and still earn $31M a trip.")
            + _take("3", "One truck makes ten pickups per trip, and our fuel math matches a NASA lab's within 2%."),
            "width:800px;flex:none")
        + col(p("Our ask, and what it delivers in 12 months", 28, D["acc"], "font-weight:700")
              + num("$750,000", 130, D["acc"], "margin-top:8px")
              + p("<b>for 10% of the company</b> (a $7.5M value). This is pre-seed funding, a startup's first "
                  "money, for the next 12 months.", 27, extra="margin:12px 0 18px")
              + _use("$400K", "A rocket kit design, a maker's price and a ground test")
              + _use("$200K", "A test-trip plan with a spacecraft partner")
              + _use("$150K", "A written letter of interest from a space agency")
              + p("<b>Who pays for the truck?</b> The customer, in steps, starting when the contract is signed. "
                  "We launch only when 10 pieces are signed.", 25, f'padding-top:14px;border-top:1px solid {D["rule"]}'),
              f'flex:1;padding-left:60px;border-left:1px solid {D["rule"]}'),
        "gap:60px;margin-top:40px;align-items:flex-start")
    + foot(D, 18, "VII · Conclusion &amp; Financial Request"),
    pad="70px 112px 120px")

# 17 ─ revenue and key metrics ────────────────────────────────────────────────
def _money(label, value, bold=False, color=None):
    c = color or D["fg"]
    w = "font-weight:700;" if bold else ""
    return row(f'<p style="flex:1;color:{c if bold else D["mut"]}">{label}</p><p style="flex:none;color:{c}">{value}</p>',
               f'font-size:{30 if bold else 26}px;{w}line-height:1.2;padding:{14 if bold else 9}px 0;'
               f'border-top:1px solid {D["rule"]}')


def _metric(value, name, why):
    return row(num(value, 70, D["acc"], "width:230px;flex:none;white-space:nowrap")
               + col(p(name, 29, extra="font-weight:700;line-height:1.2") + p(why, 23, D["mut"], "margin-top:2px"),
                     "flex:1"),
               f'gap:18px;align-items:center;padding:17px 0;border-top:1px solid {D["rule"]}')


S["revenue"] = section("revenue", D,
    h("How we make money.", 84)
    + p("We charge a fixed fee for each piece of trash we remove.", 32, D["mut"], "margin-top:10px")
    + row(
        col(p("One trip", 34, extra="font-weight:700;letter-spacing:-0.6px;padding-bottom:14px")
            + _money("Revenue: 10 signed pieces × $15.3M", "$153M", True)
            + _money("Building the truck", "$80.0M") + _money("10 small rocket kits", "$15.0M")
            + _money("The rocket ride to space", "$12.5M") + _money("Insurance", "$7.4M")
            + _money("Running the trip for 16 months", "$6.7M") + _money("Fuel", "$0.6M")
            + _money("Total cost", "$122M", True)
            + row(num("$31M", 130, D["acc"], "flex:none") + p("profit per trip (20% of revenue).<br>We break even at 8 of the 10 pickups.", 26),
                  f'gap:26px;align-items:center;padding-top:20px;border-top:3px solid {D["fg"]}'),
            "width:760px;flex:none")
        + col(p("The numbers we track", 34, extra="font-weight:700;letter-spacing:-0.6px;padding-bottom:14px")
              + _metric("$12.2M", "Cost per piece removed", "If this rises above our price, we lose money.")
              + _metric("10", "Pieces removed per trip", "More pickups share the cost of one truck.")
              + _metric("10", "Pieces signed before launch", "Today: 0 signed. We fly only when the route is under contract.")
              + _metric("$5.2M", "Cost per piece with a reused truck", "Reuse is where profit grows.")
              + p("<b>Biggest risks:</b> if the truck costs its high estimate ($115M), a piece costs $16.0M, more than "
                  "our price. A rocket of our own instead of a shared one adds $4–7M per piece. So we fix both "
                  "prices before we sign a customer.", 23,
                  extra=f'padding-top:16px;border-top:1px solid {D["rule"]}'),
              "flex:1"),
        "gap:90px;margin-top:34px;align-items:flex-start")
    + foot(D, 17, "VI · Revenue &amp; Key Metrics",
           "Our own estimates for the first route, rocket ride included. The assumptions are in the appendix."),
    pad="76px 112px 120px")

# 19 ─ bibliography ───────────────────────────────────────────────────────────
_bib_l = [
    "ESA Space Debris Office. <i>Space Environment Statistics</i> (DISCOSweb), Oct 2026; "
    "<i>Space Environment Report</i> 2022 and 2026.",
    "Kessler &amp; Cour-Palais (1978), <i>J. Geophys. Res.</i>, 83(A6). Liou, J.-C., &amp; Johnson, N. L. (2009), "
    "active debris removal in LEO, <i>Acta Astronautica</i>, 64.",
    "McKnight, D., et al. (2021). The 50 statistically-most-concerning derelict objects in LEO. "
    "<i>Acta Astronautica</i>, 181; Top 50 update, IAC 2025.",
    "CelesTrak. Iridium 33 / Cosmos 2251 collision (2009). celestrak.org/events/collision",
    "NASA Orbital Debris Program Office. <i>Orbital Debris Quarterly News</i>, 29(3): ISS debris avoidance "
    "maneuvers.",
    "FCC. FCC 22-74 (2022); FCC 26-47 (22 Jul 2026).",
    "ESA (2020); Astroscale (2024); UK Government (15 Oct 2026); Starfish Space (Jan 2026): removal contract "
    "announcements.",
    "Colvin, T. J., Karcz, J., &amp; Wusk, G. (2023). <i>Cost and Benefit Analysis of Orbital Debris "
    "Remediation</i>. NASA OTPS.",
    "Henry, C. (2019, Dec 30). Iridium would pay to deorbit its defunct satellites. <i>SpaceNews</i>.",
    "Mordor Intelligence; ResearchAndMarkets; The Business Research Company. Space debris market reports (2025).",
    "United Nations (1967). Outer Space Treaty, Article VIII.",
    "SpaceX rideshare prices (2026–27); Light Reading (16 Oct 2026); Spaceflight Now (24 Feb 2026).",
]
_bib_r = [
    "Izzo, D. (2017). GTOC9: The Kessler Run. ESA. doi:10.5281/zenodo.570193",
    "Petropoulos, A., et al. (2018). GTOC9: Results from the Jet Propulsion Laboratory. <i>Acta Futura</i>, 11.",
    "Di Carlo, M., Romero Martin, J. M., &amp; Vasile, M. (2017). Low-thrust active removal in LEO. "
    "<i>Adv. Space Res.</i>, 59(5).",
    "Iskender, O. B., Felicetti, L., et al. (2026). Drift-aware multi-target space tug logistics. "
    "arXiv:2607.22974.",
    "Barea, A., Urrutxua, H., &amp; Cadarso, L. (2020). Multi-target ADR selection and planning. "
    "<i>Acta Astronautica</i>.",
    "Borelli, G., &amp; Colombo, C. (2026). Space debris index for multi-purpose ADR. <i>Adv. Space Res.</i>, 77.",
    "Kelso, T. S. CelesTrak GP data and SATCAT (16 Oct 2026). McDowell, J. C. GCAT (15 Oct 2026).",
    "Vallado, D. A., et al. (2006). Revisiting Spacetrack Report #3 (SGP4). AIAA 2006-6753.",
    "Vallado, D. A. (2013). <i>Fundamentals of Astrodynamics and Applications</i> (4th ed.).",
    "Edelbaum, T. N. (1961). Propulsion requirements for controllable satellites. <i>ARS Journal</i>, 31(8).",
    "Busek Co. BHT-1500 Hall thruster datasheet (accessed Oct 2026).",
    "Earth imagery: NASA Visible Earth / Earth Observatory (Blue Marble, Black Marble, clouds). "
    "Renders: our own.",
    "Cover: our own render of every tracked object in orbit (CelesTrak, 16 Oct 2026).",
]


def _bib(items):
    return col("".join(f'<p style="font-size:21px;line-height:1.34;padding-left:30px;text-indent:-30px">{x}</p>'
                       for x in items), "flex:1;gap:13px")


S["bibliography"] = section("bibliography", L,
    h("Bibliography", 64)
    + row(_bib(_bib_l) + _bib(_bib_r), f'gap:70px;margin-top:30px;padding-top:28px;border-top:2px solid {L["fg"]}')
    + foot(L, 19, "VIII · Bibliography", ""),
    pad="70px 112px 110px")

# 20 ─ appendix ───────────────────────────────────────────────────────────────
_AD = f'padding:12px 14px 12px 0;border-bottom:1px solid {L["rule"]};font-size:24px;line-height:1.25'
_AH = (f'padding:0 14px 10px 0;border-bottom:2px solid {L["fg"]};font-size:19px;font-weight:600;'
       f'color:{L["mut"]};text-align:left')


def _in(a, b, c=None):
    if c is None:
        return f'<tr><td style="{_AD};font-weight:700">{a}</td><td colspan="2" style="{_AD}">{b}</td></tr>'
    return (f'<tr><td style="{_AD};font-weight:700">{a}</td><td style="{_AD};white-space:nowrap">{b}</td>'
            f'<td style="{_AD};color:{L["mut"]}">{c}</td></tr>')


TX0, TPX = 8.0, 46.0  # tornado axis: $8M at the left edge, 46 px per $1M


def _tor(label, lo, hi):
    return row(
        p(label, 23, extra="width:164px;flex:none;font-weight:600")
        + f'<div style="position:relative;height:40px;width:372px;flex:none">'
          f'<div style="{ABS};left:{(lo - TX0) * TPX:.0f}px;top:6px;width:{max((hi - lo) * TPX, 4):.0f}px;'
          f'height:28px;background:{L["acc"]}"></div>'
          f'<div style="{ABS};left:{(12.2 - TX0) * TPX:.0f}px;top:0;width:2px;height:40px;background:{L["fg"]}">'
          f'</div></div>'
        + p(f"${lo:.1f} – ${hi:.1f}M", 22, L["mut"], "flex:none;white-space:nowrap;margin-left:14px"),
        "align-items:center;padding:5px 0")


S["appendix"] = section("appendix", L,
    h("Assumptions behind the numbers", 64)
    + row(
        col(f'<table style="width:100%;border-collapse:collapse"><tr><th style="{_AH}">What it costs</th>'
            f'<th style="{_AH}">Low · our guess · high</th><th style="{_AH}">Source</th></tr>'
            + _in("Building the truck", "$50 · 80 · 115M", "NASA study (2023); middle value is our assumption")
            + _in("Each rocket kit", "$0.5 · 1.5 · 3.0M", "Our assumption: no public price exists")
            + _in("Rocket ride", "$7.0 · 7.5 · 15k per kg", "SpaceX shared-launch price; our size needs a custom quote")
            + _in("Fuel (xenon gas)", "$2.8 · 2.8 · 12k per kg", "Market reports (2024–26)")
            + _in("Running the trip", "$3 · 5 · 10M a year", "Our assumption")
            + _in("Insurance", "5 · 8 · 12%", "Our assumption, as a share of truck + launch")
            + _in("Spare fuel", "10 · 10 · 25%", "Sized from our checks against NASA")
            + _in("The truck", "600 kg empty; electric (Hall) engines; 10 days at each stop")
            + _in("The kits", "Solid rocket motor, 50 to 130 kg, sized to each old rocket; lowers it to 250 km so the air drags it down")
            + "</table>", "width:900px;flex:none")
        + col(p("What changes the price most", 34, extra="font-weight:700;letter-spacing:-0.6px")
              + p("Price per piece if one cost goes from its low to its high value and the rest stay the same. The black line is our $12.2M.",
                  23, L["mut"], "margin:6px 0 16px")
              + _tor("Truck cost", 9.0, 16.0) + _tor("Kit price", 11.2, 13.7)
              + _tor("Rocket ride", 12.1, 13.6) + _tor("Running it", 12.0, 12.9)
              + _tor("Insurance", 11.9, 12.6) + _tor("Fuel price", 12.2, 12.4)
              + p("<b>Truck cost matters most.</b> Fuel barely matters.", 27,
                  extra=f'margin-top:20px;padding-top:18px;border-top:1px solid {L["rule"]}'),
              "flex:1"),
        f'gap:60px;margin-top:30px;padding-top:28px;border-top:2px solid {L["fg"]};align-items:flex-start')
    + foot(L, 20, "IX · Appendix",
           "These numbers are for our first route: 10 pickups in 490 days, rocket ride included. Full sources are in the paper."),
    pad="70px 112px 110px")


def grain():
    """Film-grain tiles laid over every slide by build_deck.py."""
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(7)
    for name, level, amax in (("grain_dark.png", 255, 34), ("grain_light.png", 0, 30)):
        a = rng.integers(0, amax, (360, 360), dtype=np.uint8)
        rgba = np.dstack([np.full((360, 360, 3), level, np.uint8), a])
        Image.fromarray(rgba, "RGBA").save(HERE / "assets" / name, optimize=True)


def main():
    for sid, body in S.items():
        f = HERE / "slides" / f"{sid}.html"
        m = re.search(r"<aside>.*?</aside>", f.read_text(), re.S)
        f.write_text(body + (m.group(0) if m else "") + "\n</section>\n")
    grain()
    print("wrote", len(S), "slides")


if __name__ == "__main__":
    main()
