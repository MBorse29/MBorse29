#!/usr/bin/env python3
"""Draws every image card in the profile README as an SVG.

GitHub shows README images through <img>, which runs an SVG's own <style>
block but never scripts or outside requests. So the font, icons and photo are
embedded inside each SVG. The hero fades up once, and stays still for people
who turn motion off.

    pip install fonttools brotli
    python3 scripts/build_cards.py           # writes the cards into cards/
    STATIC=1 python3 scripts/build_cards.py  # no entrance motion

Photo: save a square JPG or PNG as assets/photo.jpg (or .png) and run the
script again. Without one, the hero card is shorter and has no portrait.

The look is a product page: black ground, big tight type, one blue gradient,
numbers set large with a few words under them.
"""
import base64
import json
import os
from html import escape
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS, OUT = ROOT / "assets", ROOT / "cards"
FONT = ASSETS / "fonts" / "inter-latin.woff2"
STATIC = os.environ.get("STATIC") == "1"

# ------------------------------------------------------------------ design tokens
BLACK, TILE, TILE_HI, LINE = "#000000", "#141416", "#1C1C1F", "#2A2A2E"
TEXT, BODY, MUTED = "#F5F5F7", "#A1A1A6", "#6E6E73"
BLUE = "#2997FF"
GRAD = [("0", "#7DD3FC"), ("0.5", "#2997FF"), ("1", "#6366F1")]
LIGHT_INK = "#1D1D1F"

W = 800


def b64(path):
    return base64.b64encode(Path(path).read_bytes()).decode()


FONT_CSS = (
    "@font-face{font-family:'IN';font-weight:400 800;"
    f"src:url(data:font/woff2;base64,{b64(FONT)}) format('woff2')}}"
)
CSS = """
@keyframes up{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
.t{font-family:'IN','Inter',-apple-system,'SF Pro Display','Segoe UI',sans-serif}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""

# ------------------------------------------------------------------ text metrics
_font = TTFont(FONT)
_upm = _font["head"].unitsPerEm
_cmap = _font.getBestCmap()
_adv = _font["hmtx"].metrics


def tw(s, size, track=0.0):
    """Width at the font's default weight, plus tracking (em) between letters."""
    units = sum(_adv[_cmap[ord(c)]][0] if ord(c) in _cmap else _upm * 0.6 for c in s)
    return units * size / _upm + track * size * max(len(s) - 1, 0)


def bw(s, size, track=0.0):  # bold runs about 6% wider than regular in Inter
    return tw(s, size, track) * 1.06


def fit(s, size, maxw, track=0.0, bold=False, floor=11):
    f = bw if bold else tw
    while f(s, size, track) > maxw and size > floor:
        size -= 0.5
    return size


ICONS = json.loads((ASSETS / "icons.json").read_text())


# ------------------------------------------------------------------ svg helpers
def grad_def(gid):
    stops = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in GRAD)
    return f'<linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="0">{stops}</linearGradient>'


def svg(w, h, body, title, defs=""):
    css = FONT_CSS + CSS + ("*{animation:none!important}" if STATIC else "")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" '
        f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>'
        f"<defs><style>{css}</style>{grad_def('g')}{defs}</defs>{body}</svg>"
    )


def text(x, y, s, size, fill=TEXT, weight=400, anchor="start", track=0.0):
    ls = f' letter-spacing="{track * size:.2f}"' if track else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" class="t" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}"{ls}>{escape(s)}</text>'
    )


def rise(inner, delay):
    return f'<g style="animation:up 1s cubic-bezier(.16,1,.3,1) {delay:.2f}s both">{inner}</g>'


def tile(x, y, w, h, rx=26, fill=TILE):
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}"/>'
            f'<rect x="{x + .5:.1f}" y="{y + .5:.1f}" width="{w - 1:.1f}" height="{h - 1:.1f}" rx="{rx}" '
            f'fill="none" stroke="#fff" stroke-opacity=".07"/>')


def frame(w, h, cid, inner, rx=32):
    """The black card that a full-bleed image sits in."""
    return (
        f'<clipPath id="{cid}"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>',
        f'<g clip-path="url(#{cid})"><rect width="{w}" height="{h}" fill="{BLACK}"/>{inner}</g>',
    )


def logo(name, x, y, size, fill=TEXT):
    if name in ICONS:
        k = size / 24
        return f'<path transform="translate({x:.1f} {y:.1f}) scale({k:.4f})" d="{ICONS[name]["path"]}" fill="{fill}"/>'
    # no logo for this tool: its initial in a soft rounded square
    return (f'<rect x="{x + 1:.1f}" y="{y + 1:.1f}" width="{size - 2}" height="{size - 2}" rx="{size * .28:.1f}" '
            f'fill="none" stroke="{fill}" stroke-opacity=".75" stroke-width="1.6"/>'
            + text(x + size / 2, y + size * .7, name[0].upper(), size * .52, fill, 700, "middle"))


LINE_ICONS = {
    "cart": "M3 4h2.5l2.2 11h10.6L20.5 7H7M9.5 19.5a1 1 0 1 0 0 .1M17 19.5a1 1 0 1 0 0 .1",
    "boxes": "M4 13h7v7H4zM13 13h7v7h-7zM8.5 4h7v7h-7z",
    "blocks": "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM16.5 13v7M13 16.5h7",
    "receipt": "M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6M9 16h3",
}


def line_icon(kind, x, y, size, color, sw=2):
    k = size / 24
    return (f'<path transform="translate({x:.1f} {y:.1f}) scale({k:.4f})" d="{LINE_ICONS[kind]}" fill="none" '
            f'stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" '
            f'vector-effect="non-scaling-stroke"/>')


def write(name, content):
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(content)
    print(f"  {name:24s} {len(content) / 1024:6.1f} KB")


# ------------------------------------------------------------------ hero
NAME = "Manoj Borse"
ROLE = "Senior Frontend Engineer"
TAGLINE = "Fast. Accessible. Built to scale."
META = "10+ years  ·  React  ·  TypeScript  ·  Pune, India"


def photo_path():
    for ext in ("jpg", "jpeg", "png"):
        p = ASSETS / f"photo.{ext}"
        if p.exists():
            return p
    return None


def hero():
    """With a photo: portrait on top. Without one: no empty circle, just the type."""
    p = photo_path()
    cx = W / 2
    top = 260 if p else 40          # how far the text block sits below the top
    H = 600 if p else 380
    cy, r = 150, 78
    defs = ('<radialGradient id="glow"><stop offset="0" stop-color="#2997FF" stop-opacity=".45"/>'
            '<stop offset=".55" stop-color="#6366F1" stop-opacity=".12"/>'
            '<stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>'
            f'<clipPath id="pc"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>')
    if p:
        mime = "image/png" if p.suffix == ".png" else "image/jpeg"
        portrait = (f'<circle cx="{cx}" cy="{cy}" r="190" fill="url(#glow)"/>'
                    f'<image x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" href="data:{mime};base64,{b64(p)}" '
                    f'preserveAspectRatio="xMidYMid slice" clip-path="url(#pc)"/>'
                    f'<circle cx="{cx}" cy="{cy}" r="{r + 6}" fill="none" stroke="url(#g)" stroke-width="2"/>')
        head = rise(portrait, .05)
    else:
        # a soft blue glow behind the name in place of the portrait
        head = f'<ellipse cx="{cx}" cy="{top + 40}" rx="360" ry="170" fill="url(#glow)" opacity=".8"/>'
    y = top
    body = (
        head
        + rise(text(cx, y + 74, NAME, fit(NAME, 76, W - 120, -0.03, True), TEXT, 700, "middle", -0.03), .15)
        + rise(text(cx, y + 130, ROLE, fit(ROLE, 38, W - 140, -0.02, True), "url(#g)", 600, "middle", -0.02), .25)
        + rise(text(cx, y + 190, TAGLINE, 26, BODY, 500, "middle", -0.01), .4)
        + rise(f'<rect x="{cx - 230}" y="{y + 236}" width="460" height="1" fill="{LINE}"/>'
               + text(cx, y + 278, META, 17, MUTED, 500, "middle", 0.01), .55)
    )
    fdefs, card = frame(W, H, "hc", body)
    return svg(W, H, card, f"{NAME}. {ROLE}. {TAGLINE} {META}.", defs=defs + fdefs)


# ------------------------------------------------------------------ buttons
def li_mark(x, y, fill="#fff", ink=BLUE):
    return (f'<rect x="{x}" y="{y}" width="22" height="22" rx="5" fill="{fill}"/>'
            + text(x + 11, y + 16.5, "in", 14, ink, 800, "middle"))


def pill(label, primary, icon):
    size, bh = 18, 50
    bwid = 26 + 22 + 12 + bw(label, size) + 28
    bg = (f'<rect width="{bwid:.0f}" height="{bh}" rx="{bh / 2}" fill="{BLUE}"/>' if primary else
          f'<rect x=".75" y=".75" width="{bwid - 1.5:.0f}" height="{bh - 1.5}" rx="{bh / 2}" fill="{TILE}" '
          f'stroke="#fff" stroke-opacity=".18" stroke-width="1.5"/>')
    body = bg + icon(26, 14) + text(60, 31.5, label, size, "#fff" if primary else TEXT, 600)
    return svg(bwid, bh, body, label)


BUTTONS = [
    ("linkedin", "Connect on LinkedIn", True, lambda x, y: li_mark(x, y)),
    ("github", "Browse my repos", False, lambda x, y: logo("github", x, y, 22, TEXT)),
]


# ------------------------------------------------------------------ section headers
HEADERS = [
    ("highlights", "Highlights.", "A few numbers from ten years of shipping."),
    ("work", "Selected work.", "Products people use every day."),
    ("journey", "The journey.", "Three companies. One craft."),
    ("toolkit", "The toolkit.", "What I reach for to ship."),
]


def header(title, sub, mode):
    H = 112
    ink, soft = (TEXT, BODY) if mode == "dark" else (LIGHT_INK, "#6E6E73")
    body = text(0, 54, title, 46, ink, 700, track=-0.03) + text(1, 94, sub, 21, soft, 500, track=-0.005)
    return svg(W, H, body, f"{title} {sub}")


# ------------------------------------------------------------------ highlights bento
def stat(x, y, w, h, big, label, sub, big_size, label_size=19):
    pad = 32
    bs = fit(big, big_size, w - 2 * pad, -0.04, True, 30)
    ly = y + h - pad - 28
    return (
        tile(x, y, w, h)
        + text(x + pad - bs * .04, y + pad + bs * .78, big, bs, "url(#g)", 800, track=-0.04)
        + text(x + pad, ly, label, fit(label, label_size, w - 2 * pad, -0.01, True), TEXT, 600, track=-0.01)
        + text(x + pad, ly + 28, sub, fit(sub, 16, w - 2 * pad), BODY, 500)
    )


def highlights():
    g = 16
    h1, h2 = 260, 220
    wide = round((W - g) * 0.6)
    narrow = W - g - wide
    third = (W - 2 * g) / 3
    body = (
        stat(0, 0, wide, h1, "35%", "Better Core Web Vitals", "Pattern's e-commerce storefronts", 124, 22)
        + stat(wide + g, 0, narrow, h1, "10+", "Years shipping React", "E-commerce, SaaS, enterprise", 100)
        + stat(0, h1 + g, third, h2, "AA", "WCAG 2.1 accessible", "Key shopping flows", 84)
        + stat(third + g, h1 + g, third, h2, "3", "Products, one library", "A shared React UI kit", 84)
        + stat(2 * (third + g), h1 + g, third, h2, "3+", "Engineers mentored", "Reviews and standards", 84)
    )
    return svg(W, h1 + g + h2, body,
               "Highlights: 35% better Core Web Vitals on Pattern's storefronts; 10+ years shipping React; "
               "WCAG 2.1 AA accessibility; 3 products on one component library; 3+ engineers mentored.")


# ------------------------------------------------------------------ work grid
WORK = [
    dict(icon="cart", title="Storefronts", where="Pattern",
         line="Direct-to-consumer e-commerce.", stat="35% better Web Vitals", stack="React · TypeScript · Webpack"),
    dict(icon="boxes", title="Warehouse ops", where="Pattern",
         line="Pick, pack and batch tracking.", stat="Faster order fulfilment", stack="React · TypeScript · REST"),
    dict(icon="blocks", title="Design system", where="DB Xento",
         line="One UI kit for three products.", stat="Storybook, typed, tested", stack="React · TypeScript · Storybook"),
    dict(icon="receipt", title="Offline POS", where="Paragyte",
         line="Billing that works offline.", stat="QR scans and printed receipts", stack="React · PouchDB · CouchDB"),
]


def work():
    g, pad = 16, 32
    cw, ch = (W - g) / 2, 300
    body = []
    for k, p in enumerate(WORK):
        x, y = (k % 2) * (cw + g), (k // 2) * (ch + g)
        icon = (f'<rect x="{x + pad:.1f}" y="{y + pad}" width="56" height="56" rx="16" fill="url(#g)"/>'
                + line_icon(p["icon"], x + pad + 14, y + pad + 14, 28, "#fff", 2.2))
        body.append(
            tile(x, y, cw, ch) + icon
            + text(x + cw - pad, y + pad + 33, p["where"], 15, MUTED, 600, "end")
            + text(x + pad, y + 148, p["title"], fit(p["title"], 34, cw - 2 * pad, -0.03, True), TEXT, 700, track=-0.03)
            + text(x + pad, y + 182, p["line"], fit(p["line"], 18, cw - 2 * pad), BODY, 500)
            + text(x + pad, y + 214, p["stat"], fit(p["stat"], 18, cw - 2 * pad, 0, True), BLUE, 600)
            + f'<rect x="{x + pad:.1f}" y="{y + ch - 64}" width="{cw - 2 * pad:.1f}" height="1" fill="{LINE}"/>'
            + text(x + pad, y + ch - 30, p["stack"], fit(p["stack"], 15, cw - 2 * pad), MUTED, 500)
        )
    alt = "; ".join(f"{p['title']} at {p['where']}: {p['line']} {p['stat']}" for p in WORK)
    return svg(W, 2 * ch + g, "".join(body), "Selected work. " + alt)


# ------------------------------------------------------------------ journey
JOBS = [
    ("2022 – 2026", "Senior Software Engineer", "Pattern"),
    ("2018 – 2022", "JavaScript Developer", "DB Xento Systems (now Entrata)"),
    ("2016 – 2018", "Software Engineer", "Paragyte Technologies"),
]
SCHOOL = [
    ("2016", "PG Diploma, Advanced Computing", "CDAC, IACSD Pune"),
    ("2011 – 2015", "B.E., Computer Engineering", "Savitribai Phule Pune University"),
]


def journey():
    pad, row = 44, 92
    dx, tx = 214, 246
    body, dots, y = [], [], pad
    for k, (years, role, org) in enumerate(JOBS + SCHOOL):
        if k == len(JOBS):
            y += 4
            body.append(f'<rect x="{pad}" y="{y}" width="{W - 2 * pad}" height="1" fill="{LINE}"/>'
                        + text(pad, y + 40, "EDUCATION", 13, MUTED, 600, track=0.12))
            y += 64
        first = k == 0
        cy = y + 22
        dots.append(cy)
        body.append(
            text(pad, y + 28, years, 17, MUTED, 500)
            + (f'<circle cx="{dx}" cy="{cy}" r="8" fill="url(#g)"/>' if first else
               f'<circle cx="{dx}" cy="{cy}" r="5.5" fill="{TILE}" stroke="#4A4A50" stroke-width="1.5"/>')
            + text(tx, y + 30, role, fit(role, 26, W - tx - pad, -0.02, True), TEXT, 700, track=-0.02)
            + text(tx, y + 60, org, fit(org, 18, W - tx - pad), BLUE if k < len(JOBS) else BODY, 500)
        )
        y += row
    H = y - row + 70 + pad
    j, e = dots[:len(JOBS)], dots[len(JOBS):]
    rail = "".join(f'<rect x="{dx - .75}" y="{d[0]}" width="1.5" height="{d[-1] - d[0]}" fill="{LINE}"/>' for d in (j, e))
    return svg(W, H, tile(0, 0, W, H, rx=32) + rail + "".join(body),
               "The journey: " + "; ".join(f"{r}, {o}, {yr}" for yr, r, o in JOBS + SCHOOL))


# ------------------------------------------------------------------ toolkit grid
TOOLS = [
    ("react", "React"), ("typescript", "TypeScript"), ("nextdotjs", "Next.js"), ("javascript", "JavaScript"),
    ("html5", "HTML5"), ("css", "CSS"), ("sass", "Sass"),
    ("redux", "Redux Toolkit"), ("reduxsaga", "Redux-Saga"), ("reactquery", "React Query"), ("zustand", "Zustand"),
    ("tailwindcss", "Tailwind CSS"), ("styledcomponents", "Styled Comp."), ("mui", "Material UI"),
    ("jest", "Jest"), ("testinglibrary", "Testing Lib."), ("storybook", "Storybook"), ("webpack", "Webpack"),
    ("vite", "Vite"), ("pnpm", "pnpm"), ("eslint", "ESLint"),
    ("githubactions", "GH Actions"), ("nodedotjs", "Node.js"), ("express", "Express"), ("couchdb", "CouchDB"),
    ("githubcopilot", "Copilot"), ("cursor", "Cursor"), ("prettier", "Prettier"),
]


def toolkit():
    cols, g, ch = 7, 10, 108
    cw = (W - (cols - 1) * g) / cols
    body = []
    for k, (ic, label) in enumerate(TOOLS):
        x, y = (k % cols) * (cw + g), (k // cols) * (ch + g)
        body.append(
            tile(x, y, cw, ch, rx=20)
            + logo(ic, x + cw / 2 - 15, y + 24, 30, TEXT)
            + text(x + cw / 2, y + 86, label, fit(label, 14, cw - 24, 0, True, 11), BODY, 600, "middle")
        )
    rows = (len(TOOLS) + cols - 1) // cols
    return svg(W, rows * ch + (rows - 1) * g, "".join(body), "The toolkit: " + ", ".join(l for _, l in TOOLS))


# ------------------------------------------------------------------ footer
def footer():
    H, cx = 330, W / 2
    head = "Let's build something great."
    sub = "Based in Pune, India. Available to join right away."
    cta = "Message me on LinkedIn"
    bwid = 28 + 22 + 12 + bw(cta, 18) + 30
    bx = cx - bwid / 2
    btn = (f'<rect x="{bx:.1f}" y="212" width="{bwid:.0f}" height="52" rx="26" fill="{BLUE}"/>'
           + li_mark(bx + 28, 227) + text(bx + 62, 244.5, cta, 18, "#fff", 600))
    defs = ('<radialGradient id="fg" cx=".5" cy="1.05" r=".75"><stop offset="0" stop-color="#2997FF" stop-opacity=".32"/>'
            '<stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>')
    body = (
        f'<rect width="{W}" height="{H}" fill="url(#fg)"/>'
        + text(cx, 110, head, fit(head, 46, W - 100, -0.03, True), TEXT, 700, "middle", -0.03)
        + text(cx, 158, sub, fit(sub, 21, W - 120), BODY, 500, "middle")
        + btn
    )
    fdefs, card = frame(W, H, "fc", body)
    return svg(W, H, card, f"{head} {sub} {cta}.", defs=defs + fdefs)


def main():
    write("hero-v2.svg", hero())
    for key, label, primary, icon in BUTTONS:
        write(f"btn-{key}.svg", pill(label, primary, icon))
    for key, title, sub in HEADERS:
        for mode in ("light", "dark"):
            write(f"h-{key}-{mode}.svg", header(title, sub, mode))
    write("highlights.svg", highlights())
    write("work.svg", work())
    write("journey.svg", journey())
    write("toolkit.svg", toolkit())
    write("footer.svg", footer())


if __name__ == "__main__":
    main()
