"""Write the 20 slide files in deck/slides/ (the visual design lives here).

Speaker notes are kept: each slide's <aside> is read from the existing file and
written back unchanged. After running this, run deck/build_deck.py for the PDF.

Design rules (so the deck reads as hand-made, not templated):
  - flat backgrounds with film grain; cream "paper" slides for tables and lists
  - sentence-case headlines in one colour; orange only on the four key slides
  - no boxes around text: hairline rules, real tables, bars drawn to scale
  - Earth renders only where the picture is the point
  - a few handwritten notes (Caveat) where a presenter would point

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
    "qr_demo.png": "a34e7e3c9f8ae33ba2a3e85e2965371d",
    "model_truck.png": "0017842c48f57393f1ecf898d7173776",
}

SANS = "'Hanken Grotesk', Arial, sans-serif"
NUM = "'Big Shoulders Display', 'Arial Narrow', sans-serif"
HAND = "'Caveat', 'Comic Sans MS', cursive"
MONO = "'IBM Plex Mono', 'Courier New', monospace"

DARK = dict(bg="#05070A", fg="#F3EFE7", mut="#A3A7AF", acc="#FF6A1F", rule="rgba(243,239,231,0.26)")
LIGHT = dict(bg="#EFEBE2", fg="#15171B", mut="#5B5E66", acc="#C8440A", rule="rgba(21,23,27,0.30)")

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
    return (f'<h2 style="font-family:{SANS};font-size:{size}px;font-weight:700;line-height:1.04;'
            f'letter-spacing:-{size * 0.028:.1f}px;{w}{c}{extra}">{text}</h2>')


def p(text, size=28, color=None, extra=""):
    c = f"color:{color};" if color else ""
    return f'<p style="font-size:{size}px;line-height:1.36;{c}{extra}">{text}</p>'


def num(text, size, color, extra=""):
    return (f'<p style="font-family:{NUM};font-size:{size}px;font-weight:800;line-height:0.9;'
            f'color:{color};{extra}">{text}</p>')


def note(text, left, top, rot=-3, size=46, color=DARK["acc"], width=420, align="left"):
    """A handwritten margin note."""
    return (f'<p style="{ABS};left:{left}px;top:{top}px;width:{width}px;text-align:{align};font-family:{HAND};'
            f'font-size:{size}px;font-weight:700;line-height:1.0;color:{color};transform:rotate({rot}deg)">{text}</p>')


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
    out += (f'<p style="{ABS};right:112px;bottom:46px;width:420px;text-align:right;font-size:20px;'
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


S = {}
D, L = DARK, LIGHT

# 1 ─ cover ───────────────────────────────────────────────────────────────────
S["cover"] = section("cover", D, full(
    "bg_horizon.jpg", "Earth's curved horizon seen from low orbit, with the thin blue atmosphere and stars above") +
    f'<h1 style="font-family:{NUM};font-size:250px;font-weight:800;line-height:0.84;letter-spacing:1px;'
    f'text-transform:uppercase">Orbital <span style="color:{D["acc"]}">Curbside</span></h1>'
    + p("The garbage truck for space.", 64, extra="font-weight:500;letter-spacing:-1px;margin-top:34px")
    + p("One spacecraft. Ten pickups per trip. Earth does the steering.", 32, D["mut"], "margin-top:14px")
    + f'<p style="{ABS};left:112px;top:84px;width:900px;font-size:24px;color:{D["mut"]}">'
      f'DECA Innovation Plan, 2026–27</p>'
    + f'<p style="{ABS};right:112px;top:84px;width:700px;text-align:right;font-size:24px;color:{D["mut"]}">'
      f'Brandon Graff</p>',
    pad="270px 112px 160px")

# 2 ─ title ───────────────────────────────────────────────────────────────────
S["title"] = section("title", D,
    img("model_truck.png", "3D concept model of the Orbital Curbside truck",
        f"{ABS};left:900px;top:0;width:1020px;height:1080px;object-fit:cover")
    + f'<div style="{ABS};left:900px;top:0;width:420px;height:1080px;'
      f'background:linear-gradient(90deg, {D["bg"]} 0%, rgba(5,7,10,0) 100%)"></div>'
    + col(
        p("Innovation Plan", 26, D["mut"])
        + f'<h1 style="font-family:{NUM};font-size:136px;font-weight:800;line-height:0.88;text-transform:uppercase;'
          f'margin-top:10px">Orbital <span style="color:{D["acc"]}">Curbside</span></h1>'
        + p("Cleaning up space junk ten pieces at a time, priced like a garbage route.", 34, extra="margin-top:26px")
        + row(
            f'<div style="width:170px;height:200px;border:2px dashed {D["mut"]};display:flex;align-items:center;'
            f'justify-content:center;flex:none"><p style="font-size:22px;color:{D["mut"]}">[headshot]</p></div>'
            + col(p("Brandon Graff", 46, extra="font-weight:700;letter-spacing:-1px")
                  + p("Founder &amp; Chief Executive Officer", 28, D["mut"])
                  + rule(D, "margin:22px 0 18px;width:520px")
                  + p("[School name]", 30)
                  + p("[Street address] · [City, State ZIP]", 24, D["mut"])
                  + p("[Presentation date]", 24, D["mut"])),
            "gap:36px;align-items:flex-start;margin-top:64px"),
        "width:800px")
    + foot(D, 2), extra="justify-content:center")

# 3 ─ contents ────────────────────────────────────────────────────────────────
_toc = [("I", "Overview", "The idea on one page", "4"),
        ("II", "Business Opportunity", "Space has a trash problem", "5"),
        ("III", "Customer Segments", "Who pays to clean it up", "8"),
        ("IV", "Unique Value Proposition", "One trip, ten pickups", "10"),
        ("V", "Solution", "How it works, proof and the money", "12"),
        ("VI", "Conclusion", "What we're asking for", "18"),
        ("VII", "Bibliography", "Our sources", "19"),
        ("VIII", "Appendix", "Assumptions behind the numbers", "20")]
S["contents"] = section("contents", L, row(
    col(h("Contents", 110), "width:560px;flex:none")
    + col("".join(
        row(f'<p style="width:96px;flex:none;font-family:{NUM};font-size:44px;font-weight:800;color:{L["acc"]}">{r}</p>'
            f'<p style="font-size:36px;font-weight:700;letter-spacing:-0.6px;flex:none">{a}</p>'
            f'<p style="font-size:26px;color:{L["mut"]};flex:none;margin-left:22px">{b}</p>'
            f'<div style="flex:1;border-bottom:3px dotted {L["rule"]};margin:0 18px 9px"></div>'
            f'<p style="font-family:{NUM};font-size:44px;font-weight:800;flex:none">{n}</p>',
            f'align-items:baseline;padding:21px 0;border-bottom:1px solid {L["rule"]}')
        for r, a, b, n in _toc), "flex:1"),
    "gap:40px;align-items:flex-start") + foot(L, 3, "Orbital Curbside"), extra="justify-content:center")

# 4 ─ overview ────────────────────────────────────────────────────────────────
def _ov(label, text, last=False):
    return row(p(label, 24, D["mut"], "width:200px;flex:none;padding-top:8px") + col(text, "flex:1"),
               f'padding:30px 0;border-top:1px solid {D["rule"]}')


S["overview"] = section("overview", D, row(
    col(h("Space has a trash problem. We're building the garbage truck.", 92), "width:740px;flex:none")
    + col(
        _ov("The problem", p("Dead satellites and old rocket parts are piling up around Earth, "
                             "and every crash makes more junk.", 32))
        + _ov("Our fix", p("One spacecraft picks up <b>10 pieces per trip</b>, like a garbage truck on its route.", 32))
        + _ov("Who pays", p("Space agencies first, then satellite companies and insurers. "
                            "A fixed fee per piece removed.", 32))
        + _ov("The price", row(
            num("$12.2M", 150, D["acc"], "flex:none")
            + p("per piece in our model, launch included.<br>Today: <b>$40–93M</b>.", 30),
            "gap:34px;align-items:flex-end")),
        "flex:1"),
    "gap:110px;align-items:center")
    + foot(D, 4, "Overview", "Price is our model's estimate (base assumptions, appendix)"),
    extra="justify-content:center")

# 5 ─ junk ────────────────────────────────────────────────────────────────────
def _stat(n, cap, t=D, size=104, color=None):
    return col(num(n, size, color or t["fg"]) + p(cap, 27, t["mut"], "margin-top:8px"),
               f'padding:20px 0;border-top:1px solid {t["rule"]}')


S["junk"] = section("junk", D, full(
    "bg_debris.jpg", "Earth from space surrounded by a dense swarm of dots, one for every tracked object in orbit",
    "linear-gradient(90deg, rgba(5,7,10,0.94) 0%, rgba(5,7,10,0.78) 34%, rgba(5,7,10,0) 58%)")
    + col(
        h("Earth is wrapped<br>in junk.", 90, width=760)
        + col(_stat("47,000", "objects big enough to track are circling Earth")
              + _stat("16,000", "of them still work. The rest is junk.")
              + _stat("27,000 km/h", "how fast they travel (about 17,000 mph)"), "margin-top:34px")
        + p("Picture a highway where two of every three cars are abandoned wrecks, still moving at full speed.",
            27, extra=f'font-style:italic;padding-top:20px;border-top:1px solid {D["rule"]}'),
        "width:640px")
    + note("every dot is a<br>real object", 800, 70, -4, 50, width=300).replace(
        "transform:", "text-shadow:0 0 14px #000,0 0 6px #000;transform:")
    + arrow((960, 172), (1010, 230), (1000, 300))
    + f'<p style="{ABS};right:112px;bottom:96px;width:520px;text-align:right;font-size:22px;color:{D["fg"]};'
      f'text-shadow:0 1px 8px #000">'
      f'<span style="color:#7FC4FF">blue: working</span> · <span style="color:{D["acc"]}">orange: junk</span></p>'
    + foot(D, 5, "Business opportunity",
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
    h("Not all junk is equal.<br>The big ones are the bombs.", 84)
    + row(
        col(
            _funnel("47,000", "tracked objects. More than half are small pieces from 500+ past breakups: "
                    "far too many, and too small, to grab one by one.",
                    f'font-size:132px;color:transparent;-webkit-text-stroke:2px {D["mut"]}')
            + _funnel("~500", "big dead rocket stages and satellites, mostly 1 to 9 tonnes. These are the bombs: "
                      "one crash in 2009 made about 2,200 new pieces.", f'font-size:132px;color:{D["fg"]}')
            + _funnel("50", "the worst of them. Removing just these would cut the risk of junk-making crashes "
                      "<b>about in half</b>.", f'font-size:190px;color:{D["acc"]}'),
            "width:1030px;flex:none")
        + col(
            p("How many is enough?", 36, extra="font-weight:700;letter-spacing:-0.6px")
            + _stages(5, "transparent", D["fg"]).replace('style="display:flex;', 'style="display:flex;margin-top:30px;')
            + p("<b>About 5 a year.</b> NASA's models: removing about 5 big objects a year could keep low orbit "
                "from getting worse.", 26, extra="margin-top:16px")
            + _stages(8, D["acc"], D["acc"]).replace('style="display:flex;', 'style="display:flex;margin-top:44px;')
            + p("<b>About 8 a year.</b> One reusable Orbital Curbside truck (our model).", 26,
                extra="margin-top:16px"),
            f'flex:1;padding:34px 0 0 56px;border-left:1px solid {D["rule"]}'),
        "gap:56px;margin-top:40px")
    + foot(D, 6, "Business opportunity",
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
    h("Cleaning up costs<br>$40–93 million per piece.", 88)
    + p("Every cleanup today is a custom mission for one or two objects. "
        "That's like hiring a whole garbage truck for every trash bag.", 32, L["mut"], "width:1240px;margin-top:22px")
    + row(
        col(f'<table style="width:100%;border-collapse:collapse"><tr><th style="{_TH}">Who paid</th>'
            f'<th style="{_TH};text-align:center">Pieces</th><th style="{_TH};text-align:right">Price</th></tr>'
            + _cost("Europe (ESA), 2020", "1", "€86M")
            + _cost("Japan (JAXA), 2024", "1", "≈$82M")
            + _cost("UK Space Agency, Oct 2026", "2", "≈$80M")
            + _cost("US Space Development Agency, 2026", "1 + options", "$52.5M")
            + "</table>", "width:900px;flex:none")
        + col(p("And the rules just got stricter", 30, extra="font-weight:700;padding-bottom:16px")
              + _rule_item("5 years", "New US rule: dead satellites must come down within 5 years.")
              + _rule_item("1 in 10", "Satellites allowed to fail at disposal. Some will always need a pickup.")
              + _rule_item("$1.1–1.6B", "Analysts' estimate of the debris market in 2025."),
              "flex:1"),
        "gap:110px;margin-top:54px;align-items:flex-start")
    + note("one or two pieces each!", 290, 900, -3, 46, L["acc"], 420, "right")
    + arrow((722, 926), (768, 926), (770, 886), L["acc"])
    + foot(L, 7, "Business opportunity",
           "ESA; Astroscale; UK Government; Starfish Space · FCC 22-74 (2022), FCC 26-47 (2026) · "
           "Mordor Intelligence, ResearchAndMarkets"),
    pad="84px 112px 120px")

# 8 ─ who pays ────────────────────────────────────────────────────────────────
def _seg(n, name, who, why, how, first=False):
    edge = "" if first else f'border-left:1px solid {L["rule"]};padding-left:48px;'
    lab = f'font-size:21px;font-weight:600;color:{L["mut"]};margin-top:22px'
    return col(
        row(num(n, 150, L["acc"]) + col(p(name, 42, extra="font-weight:700;letter-spacing:-0.8px;line-height:1.1")
                                        + p(who, 24, L["mut"], "margin-top:4px"), "padding-bottom:10px"),
            "gap:24px;align-items:flex-end")
        + f'<p style="{lab}">Why they care</p>' + p(why, 28)
        + f'<p style="{lab}">How they buy</p>' + p(how, 28),
        f'flex:1;{edge}padding-right:40px')


S["who-pays"] = section("who-pays", L,
    h("Who pays to take out the trash?", 88)
    + row(
        _seg("1", "Space agencies", "ESA · Japan · UK · US",
             "Their old rockets are up there, and they already pay for cleanup.",
             "Contracts, paid at milestones.", True)
        + _seg("2", "Satellite companies", "Iridium · OneWeb · Planet",
               "Must bring dead satellites down within 5 years. Some will fail.",
               "A fixed fee per satellite removed.")
        + _seg("3", "Insurers", "Space underwriters",
               "They pay out when satellites are lost or hit.",
               "Removal bundled with policies, once it's proven."),
        "margin-top:64px")
    + row(
        f'<p style="font-family:Georgia, serif;font-size:150px;line-height:0.8;color:{L["acc"]};flex:none">“</p>'
        + col(p("I expect the cost is really in the millions or tens of millions, at which price "
                "I know it doesn't make sense.", 34, extra="font-style:italic;line-height:1.3")
              + p("Matt Desch, CEO of Iridium (2019), on removing its dead satellites", 24, L["mut"],
                  "margin-top:8px")),
        f'gap:24px;margin-top:46px;padding-top:34px;border-top:2px solid {L["fg"]};align-items:flex-start')
    + note("pays first", 300, 190, -6, 48, L["acc"], 240)
    + arrow((292, 222), (220, 216), (178, 262), L["acc"])
    + foot(L, 8, "Customer segments", "Numbered by who pays first · Quote: C. Henry, SpaceNews, 30 Dec 2019"),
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


S["first-route"] = section("first-route", D, row(
    col(h("First route: 10 old rocket stages from the US, India and France.", 76)
        + row(_flag(4, "India", D["fg"], D["fg"]) + _flag(4, "France", "transparent", D["fg"])
              + _flag(2, "USA", D["acc"], D["acc"]), "gap:50px;margin-top:70px"),
        "width:820px;flex:none")
    + col(
        _why("Where the cheap rockets go", "Shared SpaceX launches drop satellites right in their orbit band, "
             "so our first pickup is 80 days after launch.")
        + _why("No permission problem", "Their owners' own space agencies already pay for cleanup.")
        + _why("The bigger prize, later", "142 Soviet-era SL-8 stages, a type on experts' list of the 50 most "
               "dangerous objects. Russia must agree, and getting there takes a year: about $13M each."),
        "flex:1"),
    "gap:120px;align-items:center")
    + foot(D, 9, "Customer segments",
           "Our analysis of the CelesTrak catalogue, 16 Oct 2026 · Outer Space Treaty (1967), Art. VIII"),
    extra="justify-content:center")

# 10 ─ one trip ───────────────────────────────────────────────────────────────
def _line(a, b, bold=False, size=25):
    w = "font-weight:600;" if bold else ""
    return row(f'<p style="flex:none">{a}</p><div style="flex:1;border-bottom:2px dotted rgba(21,23,27,0.45);'
               f'margin:0 8px 7px"></div><p style="flex:none">{b}</p>',
               f'font-family:{MONO};font-size:{size}px;{w}line-height:1.2;padding:5px 0;align-items:baseline')


_dash = '<div style="border-top:2px dashed rgba(21,23,27,0.55);margin:16px 0"></div>'
_zig = ", ".join(f"{100 - i * 100 / 30:.2f}% {'100%' if i % 2 == 0 else 'calc(100% - 16px)'}" for i in range(31))
_receipt = (
    f'<div style="{ABS};left:1196px;top:76px;width:590px;transform:rotate(2.4deg);background:#F1ECDF;'
    f'color:#15171B;padding:40px 42px 56px;clip-path:polygon(0 0, 100% 0, {_zig});'
    f'display:flex;flex-direction:column">'
    f'<p style="font-family:{MONO};font-size:31px;font-weight:600;text-align:center;letter-spacing:3px">'
    f'ORBITAL CURBSIDE</p>'
    f'<p style="font-family:{MONO};font-size:21px;text-align:center;margin-top:6px">'
    f'Route 01 · 10 pickups · 490 days</p>' + _dash
    + _line("Truck hardware", "$80.0M") + _line("Rocket kits x10", "$15.0M")
    + _line("Launch, 1,650 kg", "$12.5M") + _line("Xenon fuel, 198 kg", "$0.6M")
    + _line("Operations", "$6.7M") + _line("Insurance", "$7.4M") + _dash
    + _line("WHOLE TRIP", "$122.2M", True, 27) + _line("divided by", "10 pieces") + _dash
    + f'<p style="font-family:{MONO};font-size:22px;font-weight:600;letter-spacing:2px">PER PIECE</p>'
    + f'<p style="font-family:{NUM};font-size:168px;font-weight:800;line-height:0.86;margin-top:28px;color:{L["acc"]}">$12.2M</p>'
    + _dash
    + f'<p style="font-family:{MONO};font-size:21px;line-height:1.35">Today, per piece: $40–93M<br>'
      f'Model estimate, not a quote.</p></div>')


def _stops(n, color):
    dots = "".join(f'<div style="width:26px;height:26px;border-radius:13px;background:{color};flex:none"></div>'
                   + ("" if i == n - 1 else f'<div style="width:32px;height:4px;background:{color}"></div>')
                   for i in range(n))
    return row(dots, "align-items:center")


S["one-trip"] = section("one-trip", D,
    f'<h2 style="font-family:{SANS};font-size:168px;font-weight:700;line-height:0.96;letter-spacing:-6px">'
    f'One trip.<br><span style="color:{D["acc"]}">Ten pickups.</span></h2>'
    + col(
        row(col(p("Today", 24, D["mut"]) + p("One custom mission per piece", 30), "width:470px;flex:none")
            + _stops(1, D["mut"]), f'align-items:center;padding:26px 0;border-top:1px solid {D["rule"]}')
        + row(col(p("Orbital Curbside", 24, D["acc"]) + p("One truck, one route, ten stops", 30),
                  "width:470px;flex:none") + _stops(10, D["acc"]),
              f'align-items:center;padding:26px 0;border-top:1px solid {D["rule"]};'
              f'border-bottom:1px solid {D["rule"]}')
        + p("<b>Our promise:</b> space cleanup priced like a garbage route. A fixed fee per piece, "
            "paid when it's confirmed coming down.", 30, extra="margin-top:30px"),
        "width:960px;margin-top:60px")
    + _receipt
    + foot(D, 10, "Unique value proposition",
           "Our figure: model estimate with launch included, base assumptions (appendix) · Today's prices: slide 7"),
    pad="92px 112px 120px")

# 11 ─ secret ─────────────────────────────────────────────────────────────────
def _fuel(label, kg, width, color):
    return col(
        row(p(label, 26, D["mut"], "width:230px;flex:none")
            + f'<p style="font-family:{NUM};font-size:64px;font-weight:800;line-height:1;color:{color}">{kg}</p>'
            + p("of propellant", 24, D["mut"]), "gap:16px;align-items:baseline")
        + f'<div style="width:{width}px;height:30px;background:{color};margin-top:8px"></div>', "padding:14px 0")


S["secret"] = section("secret", D, full(
    "bg_lanes.jpg", "Earth from space with several tilted orbit rings around it",
    "linear-gradient(90deg, rgba(5,7,10,0.96) 0%, rgba(5,7,10,0.9) 40%, rgba(5,7,10,0) 62%)")
    + col(
        h("We don't chase the junk. We let Earth bring it to us.", 76)
        + p("<b>Every orbit slowly swings around Earth</b>, like the hand of a clock. Lower orbits swing faster, "
            "because Earth bulges at the equator.", 28, extra="margin-top:34px")
        + p("<b>So the truck parks a little higher or lower</b> than its next target and waits until the two "
            "line up, like clock hands meeting.", 28, extra="margin-top:18px")
        + col(_fuel("Turn with fuel", "1,094 kg", 720, D["fg"]) + _fuel("Wait a year", "19 kg", 13, D["acc"]),
              f'margin-top:34px;padding-top:14px;border-top:1px solid {D["rule"]}'),
        "width:730px")
    + note("about 58× less fuel", 300, 880, -3, 50, width=420)
    + arrow((292, 912), (210, 930), (146, 908))
    + foot(D, 11, "Unique value proposition",
           "Fuel to close a 19° gap between two orbits, our model · J2 nodal precession (Vallado, 2013)"),
    pad="84px 112px 120px")

# 12 ─ how it works ───────────────────────────────────────────────────────────
def _step(n, name, alt, title, text):
    return col(
        f'<div style="height:330px;overflow:hidden">'
        + img(name, alt, "width:100%;height:330px;object-fit:cover") + "</div>"
        + row(num(n, 110, D["acc"], "flex:none") + p(title, 38, extra="font-weight:700;letter-spacing:-0.8px"),
              "gap:18px;align-items:baseline;margin-top:22px")
        + p(text, 26, D["mut"], "margin-top:8px;padding-right:28px"), "flex:1")


S["how-it-works"] = section("how-it-works", D,
    h("Four steps, ten times per trip.", 88)
    + row(
        _step("1", "journey_deploy.jpg", "The truck separating from a rocket's upper stage above Earth",
              "Ride along", "The truck rides a shared SpaceX rocket, the cheapest seat to space.")
        + _step("2", "journey_climb.jpg", "The truck firing its electric engines above Earth",
                "Drift into line", "It climbs to the junk's height and waits for Earth to line up the next target.")
        + _step("3", "journey_latched.jpg", "The truck's robot arm holding an old rocket stage",
                "Grab and tag", "A robot arm holds the old rocket. The truck latches on a small rocket kit.")
        + _step("4", "journey_smoke.jpg", "An old rocket stage firing its attached kit and falling toward Earth",
                "Send it down", "The kit fires. The old rocket falls and burns up. The truck drives to the next stop."),
        "gap:6px;margin-top:50px")
    + note("then back to step 2, ten times", 980, 886, -2, 46, width=560)
    + arrow((970, 920), (800, 960), (690, 900))
    + foot(D, 12, "Solution", "Renders from our 3D concept model, sized by our math. Not a flight design."),
    pad="84px 112px 120px")

# 13 ─ truck ──────────────────────────────────────────────────────────────────
def _part(title, text):
    return col(p(title, 30, extra="font-weight:700") + p(text, 24, D["mut"]),
               f'padding:15px 0;border-top:1px solid {D["rule"]}')


def _seg_bar(pct, color, label):
    return col(f'<div style="height:30px;background:{color}"></div>' + p(label, 22, extra="margin-top:8px;white-space:nowrap"),
               f"width:{pct}%")


S["truck"] = section("truck", D, full(
    "truck_hero.jpg", "The Orbital Curbside truck above Earth: solar wings, a robot arm and a ring of rocket kits",
    "linear-gradient(90deg, rgba(5,7,10,0.96) 0%, rgba(5,7,10,0.9) 30%, rgba(5,7,10,0) 50%), "
    "linear-gradient(0deg, rgba(5,7,10,0.8) 0%, rgba(5,7,10,0) 30%)")
    + col(
        h("About as heavy as a car.", 96)
        + col(_part("Electric engines", "Run on xenon gas; about 5× more fuel-efficient than chemical rockets.")
              + _part("Robot arm", "Holds each old rocket steady while a kit is attached.")
              + _part("10 rocket kits", "One per pickup. Each sends one piece down to burn up.")
              + _part("Solar wings", "Turn sunlight into power for the engines."), "margin-top:30px")
        + row(num("1,650 kg", 96, D["fg"]) + p("at launch", 28, D["mut"]),
              f'gap:16px;align-items:baseline;margin-top:8px;padding-top:22px;border-top:1px solid {D["rule"]}')
        + row(_seg_bar(51.6, D["acc"], "Kits ×10 · 852 kg") + _seg_bar(36.4, D["fg"], "Truck · 600 kg")
              + _seg_bar(12, "#7FC4FF", "Xenon · 198 kg"), "gap:4px;margin-top:14px;width:780px"),
        "width:640px")
    + foot(D, 13, "Solution",
           "Concept sized from our model (first route). Not a flight design. Thruster class: Busek BHT-1500."),
    pad="76px 112px 120px")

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
             f'What JPL flew (fuel cost of each move, m/s)</text>'
             f'<text transform="translate(24,{y0 - side / 2}) rotate(-90)" text-anchor="middle" font-size="22" '
             f'fill="{D["fg"]}">Our model, m/s</text></svg>')
    return f'<div style="font-family:{SANS}">' + "".join(o) + "</div>"


S["proof"] = section("proof", D, row(
    col(h("Is the math right? We checked it against NASA.", 84)
        + p("In 2017, the European Space Agency held a contest to plan routes like ours. NASA's Jet Propulsion "
            "Laboratory (JPL) won and published every move.", 30, D["mut"], "margin-top:28px")
        + row(col(num("2.2%", 170, D["acc"])
                  + p("Our fuel totals vs JPL across all 113 of their moves", 26, extra="margin-top:12px"),
                  "flex:1")
              + col(num("0.06°", 170, D["fg"])
                    + p("Our orbit predictions vs the model used to track real satellites (SGP4)", 26,
                        extra="margin-top:12px"), f'flex:1;padding-left:40px;border-left:1px solid {D["rule"]}'),
              f'gap:40px;margin-top:50px;padding-top:40px;border-top:1px solid {D["rule"]}'),
        "width:880px;flex:none")
    + col(_scatter()
          + p("Each dot is one move from JPL's winning solution, recomputed by our model. "
              "113 moves; totals: ours 24.6 km/s, JPL 25.1 km/s.", 22, D["mut"], "margin-top:14px;width:720px"),
          "flex:none"),
    "gap:86px;align-items:center")
    + note("on the line =<br>perfect match", 1500, 590, -5, 44, width=300)
    + arrow((1520, 586), (1470, 540), (1478, 480))
    + foot(D, 14, "Solution",
           "Petropoulos et al. (2018), GTOC9 JPL results · Vallado et al. (2006), SGP4 · 0.30° on our first route"),
    extra="justify-content:center")

# 15 ─ demo ───────────────────────────────────────────────────────────────────
def _demo(n, cap, first=False):
    edge = "" if first else f'padding-left:26px;border-left:1px solid {D["rule"]};'
    return col(num(n, 92, D["fg"], "white-space:nowrap") + p(cap, 24, D["mut"], "margin-top:8px"),
               f"{edge}padding-right:26px")


S["demo"] = section("demo", D,
    img("journey_grip.jpg", "The truck holding an old rocket stage with its robot arm, solar wings spread",
        f"{ABS};left:0;top:0;width:1130px;height:1080px;object-fit:cover;object-position:42% 50%")
    + f'<div style="{ABS};left:830px;top:0;width:300px;height:1080px;'
      f'background:linear-gradient(90deg, rgba(5,7,10,0) 0%, {D["bg"]} 100%)"></div>'
    + col(
        p("Live demo", 26, D["acc"], "font-weight:600")
        + h("Watch one trip: 10 pickups, 16 months.", 76, extra="margin-top:10px")
        + row(_demo("10", "old stages removed", True) + _demo("490", "days, launch to last stop")
              + _demo("198 kg", "of xenon fuel"),
              f'margin-top:44px;padding-top:32px;border-top:1px solid {D["rule"]}')
        + p("Real orbits from the 16 Oct 2026 catalogue. Runs offline in a browser.", 27, extra="margin-top:34px"),
        "width:640px;margin-left:1056px")
    + foot(D, 15, "Solution", "Simulation: our route planner + SGP4 (satellite.js) · 3D truck: concept model"),
    extra="justify-content:center")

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


_hatch = (f'background:repeating-linear-gradient(135deg, {D["mut"]} 0 5px, rgba(163,167,175,0.18) 5px 14px);'
          f'border:2px solid {D["mut"]}')
S["economics"] = section("economics", D,
    f'<h2 style="font-family:{SANS};font-size:88px;font-weight:700;line-height:1.04;letter-spacing:-2.5px">'
    f'More pickups per trip, <span style="color:{D["acc"]}">lower price per piece.</span></h2>'
    + col(
        _bar("Today's missions", "public contracts, 1–2 pieces each", "$40–93M", 40, 93, _hatch, D["mut"])
        + _bar("Our truck, 1 pickup", "sanity check: matches today", "$97M", 0, 97,
               f'background:{D["mut"]}', D["mut"])
        + _bar("Our truck, 10 pickups", "our first route", "$12.2M", 0, 12.2, f'background:{D["acc"]}', D["acc"])
        + _bar("Reused truck", "new kits sent up; ~50 pickups over ~6 years", "$5.2M", 0, 5.2,
               "background:#7FC4FF", "#7FC4FF"),
        f'margin-top:44px;border-bottom:1px solid {D["rule"]}')
    + p("Cost per piece removed, launch included. 80% of 20,000 simulated cases land between $11.2M and $15.4M. "
        "<b>Biggest unknown:</b> what the truck itself costs ($50–115M).", 27, extra="margin-top:28px;width:1500px")
    + note("same truck, 8× cheaper per piece", 1010, 566, -3, 48, width=600)
    + arrow((1000, 600), (900, 610), (850, 590))
    + foot(D, 16, "Solution",
           "Our model; inputs from NASA OTPS (2023), SpaceX rideshare prices, Busek · assumptions in appendix"),
    pad="84px 112px 120px")

# 17 ─ risks and roadmap ──────────────────────────────────────────────────────
def _risk(name, text):
    return row(p(name, 36, extra="font-weight:700;letter-spacing:-0.6px;width:330px;flex:none") + p(text, 30,
               extra="flex:1"), f'gap:30px;align-items:baseline;padding:23px 0;border-top:1px solid {L["rule"]}')


def _when(year, text, now=False):
    dot = L["acc"] if now else L["bg"]
    return col(
        f'<div style="width:22px;height:22px;border-radius:11px;background:{dot};border:3px solid {L["fg"]};'
        f'margin-top:-13px"></div>'
        + num(year, 56, L["acc"] if now else L["fg"], "margin-top:16px")
        + p(text, 25, extra="margin-top:8px;padding-right:40px"), "flex:1")


S["risks-roadmap"] = section("risks-roadmap", L,
    h("What could stop us, and what we do about it.", 80)
    + col(
        _risk("Grabbing it", "Nobody has grabbed a tumbling old rocket yet. Japan plans to try in 2027–28; "
              "we'll partner with whoever proves it.")
        + _risk("Cost", "Truck and kit prices are estimates. I'm testing them with experts.")
        + _risk("Permission", "Every object belongs to its country. Our first route uses US, Indian and "
                "French stages.")
        + _risk("Falling pieces", "Heavy objects are steered to burn up over the open ocean."),
        "margin-top:36px")
    + row(_when("2026–27", "Talk to customers and experts; sharpen the model", True)
          + _when("2027–28", "Sign a partner for the arm and spacecraft")
          + _when("2028–29", "Small test trip: 2–3 pickups")
          + _when("2029+", "First 10-pickup truck"),
          f'margin-top:96px;border-top:3px solid {L["fg"]}')
    + note("we are here", 196, 636, -5, 46, L["acc"], 260)
    + arrow((190, 668), (146, 668), (130, 702), L["acc"])
    + foot(L, 17, "Solution",
           "Outer Space Treaty (1967), Art. VIII · Astroscale ADRAS-J2 · dates after 2027 are targets"),
    pad="80px 112px 120px")

# 18 ─ conclusion ─────────────────────────────────────────────────────────────
def _take(n, text):
    return row(num(n, 64, D["acc"], "width:60px;flex:none") + p(text, 32, extra="flex:1"),
               f'align-items:baseline;padding:16px 0;border-top:1px solid {D["rule"]}')


S["conclusion"] = section("conclusion", D, full(
    "bg_horizon.jpg", "Earth's curved horizon seen from low orbit, with the thin blue atmosphere and stars above")
    + f'<h2 style="font-family:{SANS};font-size:118px;font-weight:700;line-height:1;letter-spacing:-4px">'
      f'Let\'s take out <span style="color:{D["acc"]}">the space trash.</span></h2>'
    + row(
        col(_take("1", "We don't need to remove all the junk: taking out the worst 50 cuts the danger "
                  "about in half.")
            + _take("2", "Cleanup costs $40–93M per piece today. Our route: about $12M, launch included.")
            + _take("3", "Earth does the steering, and the math is checked against NASA JPL.")
            + col(p("The ask", 26, D["acc"], "font-weight:700")
                  + p("<b>[$__] in pre-seed funding for 12 months:</b> finish customer interviews, design the "
                      "rocket kit, and sign a test-trip partner.", 36, extra="line-height:1.28;margin-top:6px"),
                  f'margin-top:10px;padding-top:24px;border-top:3px solid {D["fg"]}'),
            "width:1240px;flex:none")
        + col(img("qr_demo.png", "QR code that opens the live route demo",
                  "width:270px;height:270px;border:14px solid #FFFFFF"), "flex:none;padding-top:20px"),
        "gap:110px;margin-top:44px;align-items:flex-start")
    + note("scan to fly<br>the route", 1500, 596, -4, 50, width=300, align="center")
    + foot(D, 18, "Conclusion"),
    pad="84px 112px 120px")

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
]


def _bib(items):
    return col("".join(f'<p style="font-size:21px;line-height:1.34;padding-left:30px;text-indent:-30px">{x}</p>'
                       for x in items), "flex:1;gap:13px")


S["bibliography"] = section("bibliography", L,
    h("Bibliography", 64)
    + row(_bib(_bib_l) + _bib(_bib_r), f'gap:70px;margin-top:30px;padding-top:28px;border-top:2px solid {L["fg"]}')
    + foot(L, 19, "Bibliography", "Full list with links: written paper, references [1]–[28]"),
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
        col(f'<table style="width:100%;border-collapse:collapse"><tr><th style="{_AH}">Input</th>'
            f'<th style="{_AH}">Low · base · high</th><th style="{_AH}">Source</th></tr>'
            + _in("Truck hardware", "$50 · 80 · 115M", "NASA OTPS (2023); base = assumption")
            + _in("Rocket kit, each", "$0.5 · 1.5 · 3.0M", "Assumption: no public price")
            + _in("Launch", "$7.0 · 7.5 · 15k/kg", "SpaceX rideshare to 550 km; truck climbs")
            + _in("Xenon", "$2.8 · 2.8 · 12k/kg", "Market reports (2024–26)")
            + _in("Operations", "$3 · 5 · 10M/yr", "Assumption")
            + _in("Insurance", "5 · 8 · 12%", "Assumption, of hardware + launch")
            + _in("Fuel margin", "10 · 10 · 25%", "Our JPL and SGP4 checks")
            + _in("Truck", "600 kg dry; Hall thrusters, Isp 1,710 s; 10 days per stop")
            + _in("Kits", "Solid motor, Isp 285 s; lowers orbit to 250 km; ≈85 kg each (first route)")
            + "</table>", "width:900px;flex:none")
        + col(p("What moves the price most", 34, extra="font-weight:700;letter-spacing:-0.6px")
              + p("Cost per piece if one input goes from low to high, others at base ($12.2M, the black line):",
                  23, L["mut"], "margin:6px 0 16px")
              + _tor("Truck hardware", 9.0, 16.0) + _tor("Kit price", 11.2, 13.7)
              + _tor("Launch price", 12.1, 13.6) + _tor("Operations", 12.0, 12.9)
              + _tor("Insurance", 11.9, 12.6) + _tor("Xenon price", 12.2, 12.4)
              + p("<b>Truck cost matters most.</b> Fuel barely matters.", 27,
                  extra=f'margin-top:20px;padding-top:18px;border-top:1px solid {L["rule"]}'),
              "flex:1"),
        f'gap:60px;margin-top:30px;padding-top:28px;border-top:2px solid {L["fg"]};align-items:flex-start')
    + foot(L, 20, "Appendix",
           "Base case: first route, 10 pickups, 490 days from launch, launch included. Sources in paper."),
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
